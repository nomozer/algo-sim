# -*- coding: utf-8 -*-
"""Structural regressions the repository has actually had, each locked once.

- A test module defining the same test twice runs only the last copy (two such pairs were found in C177).
- Script output dirs collapsed to the generic `geometry` bucket when the docs decoupling split
  `"docs"/"evaluation"/"geometry"/"runs"/<run>` on the wrong component.
- Code removed at the Hybrid cutover must not come back through an import.
- New active files are named by function, not by the campaign that wrote them (`docs/evaluation/RUN_NAMING.md`).
"""
from __future__ import annotations

import ast
import collections
import hashlib
import re
import subprocess
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
BACKEND = REPO / "backend"


def _working_files(*prefixes: str) -> list[str]:
    out = subprocess.run(
        ["git", "-C", str(REPO), "ls-files", "-z", "--cached", "--others", "--exclude-standard", *prefixes],
        capture_output=True, check=True,
    ).stdout
    return [
        p for p in out.decode("utf-8").split("\0")
        if p and (REPO / p).is_file()
    ]


def _shadowed(tree: ast.Module) -> list[str]:
    found = []

    def scan(body, where):
        names = collections.Counter(
            n.name for n in body if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef))
        )
        found.extend(f"{where}.{k}" for k, v in names.items() if v > 1)
        for n in body:
            if isinstance(n, ast.ClassDef):
                scan(n.body, n.name)

    scan(tree.body, "<module>")
    return found


def test_no_test_definition_is_shadowed_by_a_later_one():
    bad = {}
    for rel in _working_files("backend/tests"):
        if rel.endswith(".py") and Path(rel).name.startswith("test_"):
            hits = _shadowed(ast.parse((REPO / rel).read_text(encoding="utf-8")))
            if hits:
                bad[rel] = hits
    assert bad == {}


def test_shadow_detector_sees_a_duplicate():
    assert _shadowed(ast.parse("def test_a(): pass\ndef test_a(): assert 0\nclass K:\n    def t(self): pass\n    def t(self): pass\n")) == [
        "<module>.test_a", "K.t"
    ]


def _script_run_names() -> dict[str, list[str]]:
    names = {}
    for rel in _working_files("backend/scripts"):
        if not rel.endswith(".py"):
            continue
        for node in ast.walk(ast.parse((REPO / rel).read_text(encoding="utf-8"))):
            if isinstance(node, ast.Call) and getattr(node.func, "id", None) in ("resolve_script_out_dir", "resolve_script_input"):
                arg = node.args[0] if node.args else None
                if isinstance(arg, ast.Constant):
                    names.setdefault(rel, []).append(arg.value)
                elif isinstance(arg, ast.JoinedStr) and all(isinstance(v, ast.Constant) for v in arg.values):
                    names.setdefault(rel, []).append("".join(v.value for v in arg.values))
    return names


def test_script_outputs_go_to_their_own_run_dir():
    names = _script_run_names()
    assert names, "no resolve_script_out_dir call found: the scan is broken"
    # A run name is a functional multi-word name of its own; a bare directory level ("geometry") collapses runs together.
    bad = {rel: ns for rel, ns in names.items() if any("/" in n or not re.search(r"[-_]", n) for n in ns)}
    assert bad == {}


_REMOVED_MODULES = (
    "app.catalog",
    "app.families",
    "app.validation",
    "app.evaluation",
    "app.simulation.dsl",
    "app.simulation.geometry_compiler",
    "app.ai.pipeline",
    "app.ai.adapter3_simulation",
    "app.ai.gemini",
    "google.genai",
    "google.generativeai",
)

# Decommissioned cloud/Gemini/legacy scripts & dead helpers verified zero-caller and deleted;
# must never be re-introduced into the active repository.
_RETIRED_OBSOLETE_PATHS = (
    "backend/scripts/measure_model2_p2_linux_l.py",
    "backend/scripts/profile_http_latency_stages.py",
    "backend/scripts/verify_dynamic_construction_default_acceptance.py",
    "backend/scripts/audit_gemini_dependencies_v9.py",
    "backend/scripts/verify_local_first_routing_acceptance.py",
    "backend/scripts/provider_health_gate.py",
    "backend/scripts/build_targeted_live_acceptance_manifest.py",
    "backend/scripts/run_targeted_live_product_acceptance.py",
    "backend/scripts/run_slm_v9_regressions.py",
    "backend/scripts/verify_offline_network_isolation_v9.py",
    "backend/scripts/analyze_ip3_results.py",
    "backend/scripts/audit_c60_root_cause_and_gold_intervention_v9.py",
    "backend/scripts/audit_dynamic_construction_coverage.py",
    "backend/scripts/audit_planner_generalization.py",
    "backend/scripts/benchmark_model1_inference_optimization.py",
    "backend/scripts/build_ip3_corpus.py",
    "backend/scripts/build_slm_v6_holdout.py",
    "backend/scripts/evaluate_slm_v7_campaign.py",
    "backend/scripts/measure_geometry_capability_expansion.py",
    "backend/scripts/reconcile_slm_v8_historical_evaluations.py",
    "backend/scripts/run_ip3_evaluation.py",
    "backend/scripts/run_slm_v6_regressions.py",
    "backend/tests/grammar_card_identity.py",
    "backend/tests/fixtures/synthesis_repair_trace_v1_c02_redacted.json",
    "frontend/scripts/geometry-library-expansion-visual.html",
    "frontend/scripts/geometry-library-expansion-visual.tsx",
    "frontend/scripts/verify-offline-browser-acceptance.mjs",
    # System-stabilization §8 cleanup (57 verified zero-caller / broken-input obsolete scripts)
    "backend/scripts/accepted_output_quality.py",
    "backend/scripts/audit_angle_semantics.py",
    "backend/scripts/audit_domain_graph.py",
    "backend/scripts/audit_existing_construction_architecture.py",
    "backend/scripts/audit_slm_v8_failures_and_capabilities.py",
    "backend/scripts/audit_step_math_validation.py",
    "backend/scripts/build_generic_tier_a_contact_sheet.py",
    "backend/scripts/build_geometry_demo_artifact.py",
    "backend/scripts/build_slm_v10_curated_dataset.py",
    "backend/scripts/build_slm_v11_curated_dataset.py",
    "backend/scripts/curved_ergonomics_metrics.py",
    "backend/scripts/evaluate_p2_and_p3_residual_v9.py",
    "backend/scripts/evaluate_slm_v8_unseen_corpora.py",
    "backend/scripts/export_result_binding_scenes.py",
    "backend/scripts/faultcheck_display_names.py",
    "backend/scripts/faultcheck_response_contract.py",
    "backend/scripts/fresh_probe_cases.py",
    "backend/scripts/make_human_copy_packet.py",
    "backend/scripts/name_contract_probe_cases.py",
    "backend/scripts/name_slot_classifier.py",
    "backend/scripts/register_oblique_ellipse_e2e_rerun.py",
    "backend/scripts/replay_translation_intent.py",
    "backend/scripts/reproduce_local_text_failures.py",
    "backend/scripts/rescore_oblique_ellipse_after_axis_scale.py",
    "backend/scripts/run_slm_v8_regressions.py",
    "backend/scripts/score_curved_end_to_end.py",
    "backend/scripts/score_display_names.py",
    "backend/scripts/score_ip3_complete_fact_attribution.py",
    "backend/scripts/score_mini_stability.py",
    "backend/scripts/score_minimal_card_confirmation.py",
    "backend/scripts/score_nonconvex_polyhedron_run.py",
    "backend/scripts/score_oblique_ellipse_final_rerun.py",
    "backend/scripts/score_postfix_confirmation.py",
    "backend/scripts/train_and_export_slm_v10.py",
    "backend/scripts/train_and_export_slm_v10r.py",
    "backend/scripts/verify_baseline_v2_expressibility.py",
    "backend/scripts/verify_geometry_library_expansion.py",
    "frontend/scripts/accept-landing-cutover-and-admin.mjs",
    "frontend/scripts/accept-product-scope.mjs",
    "frontend/scripts/b3-distance-browser-e2e.mjs",
    "frontend/scripts/capture-release-demo.mjs",
    "frontend/scripts/certify-scene3d-visual-fidelity.mjs",
    "frontend/scripts/check-browser-branding.mjs",
    "frontend/scripts/check-mobile-layout.mjs",
    "frontend/scripts/demo-geometry-interaction.mjs",
    "frontend/scripts/diagnose-refusal-flake.mjs",
    "frontend/scripts/faultcheck-refusal-surface.mjs",
    "frontend/scripts/flake-repeat.mjs",
    "frontend/scripts/goal-entry-browser-check.mjs",
    "frontend/scripts/hybrid-section-visual-serve.mjs",
    "frontend/scripts/replay-cuboid-cube-browser.mjs",
    "frontend/scripts/rescore-section-roles.mjs",
    "frontend/scripts/result-binding-visual-check.mjs",
    "frontend/scripts/scene3d-acceptance-report.mjs",
    "frontend/scripts/scene3d-motion-probe.mjs",
    "frontend/scripts/section-role-browser-probe.mjs",
    "frontend/scripts/verify-point-projection.mjs",
    # Repository consolidation §3 cleanup (verified zero-caller obsolete scripts, fixtures & unreferenced pilot dumps)
    "backend/scripts/audit_geometry_domain_coverage.py",
    "backend/scripts/audit_geometry_keepset.py",
    "backend/scripts/audit_phase_m_publication_safety.py",
    "backend/scripts/audit_proof_integrity_and_invariance_v2.py",
    "backend/scripts/audit_publication_security_reaudit.py",
    "backend/scripts/audit_session2_planner_and_registry.py",
    "backend/scripts/build_amocl_fresh_holdout.py",
    "backend/scripts/build_dcp_fresh_compositional_corpus.py",
    "backend/scripts/build_model1_phase4_holdout.py",
    "backend/scripts/build_photo_problem_corpus.py",
    "backend/scripts/build_sgcci_final_structural_holdout.py",
    "backend/scripts/build_slm_v7_blind_holdout.py",
    "backend/scripts/clean_baseline_cases.py",
    "backend/scripts/clean_baseline_v2_cases.py",
    "backend/scripts/construction_production_hardening.py",
    "backend/scripts/construction_search_benchmark.py",
    "backend/scripts/construction_worker_benchmark.py",
    "backend/scripts/diagnose_offline_to_closed_loop_gap.py",
    "backend/scripts/evaluate_closed_loop_geometry_quality.py",
    "backend/scripts/evaluate_model1_phase2_runtime.py",
    "backend/scripts/evaluate_model1_phase3_runtime.py",
    "backend/scripts/evaluate_model1_phase4_runtime.py",
    "backend/scripts/evaluate_phase_i_runtime_and_concurrency.py",
    "backend/scripts/evaluate_phase_k_artifact_readiness.py",
    "backend/scripts/export_adaptive_adoption_traces.py",
    "backend/scripts/export_closed_loop_scientific_traces.py",
    "backend/scripts/export_multistep_scientific_traces.py",
    "backend/scripts/extract_construction_scientific_traces.py",
    "backend/scripts/finalize_holdout_intake.py",
    "backend/scripts/generalization_matrix_cases.py",
    "backend/scripts/generate_phase_l_scientific_traces.py",
    "backend/scripts/harvest_holdout_candidates.py",
    "backend/scripts/holdout_coverage_matrix.py",
    "backend/scripts/live_retry_apparatus.py",
    "backend/scripts/measure_composite_geometry.py",
    "backend/scripts/measure_goal_composition.py",
    "backend/scripts/measure_goal_directed_composition.py",
    "backend/scripts/measure_goal_entry.py",
    "backend/scripts/measure_hybrid_compiler_benchmark.py",
    "backend/scripts/measure_source_gate_hardening.py",
    "backend/scripts/measure_two_line_plane_sections.py",
    "backend/scripts/model2_controller_confirmatory.py",
    "backend/scripts/model2_controller_diagnostics.py",
    "backend/scripts/paired_ab_evaluator.py",
    "backend/scripts/phase_c_ip3_exposed_diagnostic.py",
    "backend/scripts/prepare_step_feedback_dataset.py",
    "backend/scripts/reanalyze_matrix_offline.py",
    "backend/scripts/replay_first_binding.py",
    "backend/scripts/replay_nested_operand_history.py",
    "backend/scripts/replay_point_coordinate_invariant.py",
    "backend/scripts/report_holdout_readiness.py",
    "backend/scripts/reproduce_v5_v6_latency.py",
    "backend/scripts/run_adaptive_automated_validation.py",
    "backend/scripts/run_adaptive_cycle2_domain_and_learning.py",
    "backend/scripts/run_adaptive_cycle2_runtime_and_geometry.py",
    "backend/scripts/run_adaptive_matched_eval.py",
    "backend/scripts/run_agci_cycle0_audit_and_corpus.py",
    "backend/scripts/run_agci_cycle3_4_eval_and_package.py",
    "backend/scripts/run_amocl_cycle0_reconciliation_and_diagnosis.py",
    "backend/scripts/run_amocl_cycle3_quality_reuse_and_runtime.py",
    "backend/scripts/run_amocl_cycle4_fresh_eval_and_consolidate.py",
    "backend/scripts/run_closed_loop_automated_validation.py",
    "backend/scripts/run_closed_loop_matched_eval.py",
    "backend/scripts/run_cross_session_compatibility.py",
    "backend/scripts/run_dcp_cycle0_methodology_and_diagnosis.py",
    "backend/scripts/run_dcp_cycle1_geometry_and_deep_m0.py",
    "backend/scripts/run_dcp_cycle3_quality_and_runtime.py",
    "backend/scripts/run_dcp_cycle4_fresh_eval_and_consolidate.py",
    "backend/scripts/run_gce_cycle1_capability_closure.py",
    "backend/scripts/run_gce_cycle2_combined_and_transfer.py",
    "backend/scripts/run_gce_cycle3_search_quality_and_runtime.py",
    "backend/scripts/run_gce_cycle4_final_eval_and_consolidate.py",
    "backend/scripts/run_holdout_data_pipeline.py",
    "backend/scripts/run_holdout_ingest_chain.py",
    "backend/scripts/run_model1_phase4_corrective_lifecycle.py",
    "backend/scripts/run_model2_qualification_agv.py",
    "backend/scripts/run_model2_qualification_cycle0_1.py",
    "backend/scripts/run_model2_runtime_qualification.py",
    "backend/scripts/run_multistep_automated_validation.py",
    "backend/scripts/run_policy_planner_integration_ablation.py",
    "backend/scripts/run_session2_acceptance.py",
    "backend/scripts/run_sgcci_cycle0_reconciliation_and_setup.py",
    "backend/scripts/run_sgcci_cycle1_representation_and_confidence.py",
    "backend/scripts/run_sgcci_cycle3_m0_reuse_and_runtime.py",
    "backend/scripts/run_sgcci_cycle4_final_eval_and_consolidate.py",
    "backend/scripts/run_sgcci_phase_b_rel98_confirmatory.py",
    "backend/scripts/run_slm_v7_regressions.py",
    "backend/scripts/run_text_to_functions_fixtures.py",
    "backend/scripts/scene3d_world_oracles.py",
    "backend/scripts/score_holdout_official.py",
    "backend/scripts/translation_probe_cases.py",
    "backend/scripts/validate_human_copy_packet.py",
    "backend/scripts/verify_amocl_archive.py",
    "backend/scripts/verify_baseline_expressibility.py",
    "backend/scripts/verify_cicesq_archive.py",
    "backend/scripts/verify_circ_archive.py",
    "backend/scripts/verify_gce_archive.py",
    "backend/scripts/verify_sbrc_archive.py",
    "backend/scripts/verify_sgcci_archive.py",
    "frontend/scripts/check-adapter4-browser.mjs",
    "docs/evaluation/semantic-benchmark/pilot-results-2/sealed_cases.json",
    "docs/evaluation/semantic-benchmark/pilot-results-2/sealed_summary.json",
    "docs/evaluation/semantic-benchmark/pilot-results-3/sealed_cases.json",
    "docs/evaluation/semantic-benchmark/pilot-results-3/sealed_summary.json",
    "backend/scripts/eval_tools/runs/geometry-construction-soundness-maturation/tools/evaluate_soundness_maturation.py",
    "tests/fixtures/geometry/probes/geometry-demo/envelope.json",
    # Technical debt closure §3: dismantled legacy campaign `runs/` trees & verified zero-caller artifacts
    "backend/scripts/audit_geometry_capability.py",
    "tests/fixtures/geometry/probes/clean-baseline-v1/SEAL.json",
    "tests/fixtures/geometry/runs/hybrid-v2-after-main-integration/full-t3/receipt.json",
    # Release-readiness §4 reusability consolidation: broken 0-caller eval_tools, dead campaign scripts, duplicate preview bundles, proposed-v2 draft
    "backend/scripts/eval_tools/geometry/unnamed-regular-pyramid-grounding/diagnostics/probe.py",
    "backend/scripts/eval_tools/geometry/whole-solid-grounding/diagnostics/probe.py",
    "backend/scripts/eval_tools/geometry/whole-solid-reader/diagnostics/probe.py",
    "backend/scripts/eval_tools/geometry/whole-solid-reader/diagnostics/probe_c1_equivalence.py",
    "backend/scripts/eval_tools/parsing/semantic-grounding-reliability/unseen/build.py",
    "backend/scripts/eval_tools/planning/planner-premerge-review/tools/regression.py",
    "backend/scripts/eval_tools/presentation/pedagogical-construction/final-review/runner.py",
    "backend/scripts/eval_tools/presentation/pedagogical-construction/tools/regression.py",
    "backend/scripts/eval_tools/presentation/pedagogical-construction/pre-freeze-review/probes.py",
    "backend/scripts/eval_tools/parsing/ratio-projection-language-grounding/unified-solid-scope/review/baseline.py",
    "backend/scripts/eval_tools/parsing/ratio-projection-language-grounding/unified-solid-scope/review/probes.py",
    "backend/scripts/eval_tools/parsing/ratio-projection-language-grounding/unified-solid-scope-closure/pre-freeze-review/mutate.py",
    "backend/scripts/eval_tools/parsing/ratio-projection-language-grounding/unified-solid-scope-closure/tools/gates.py",
    "backend/scripts/phase9_model2_research.py",
    "backend/scripts/run_gce_cycle0_intake_and_audit.py",
    "backend/scripts/probe_model1_phase4_capability_matrix.py",
    "backend/scripts/probe_model1_phase3_capability_matrix.py",
    "backend/scripts/build_model1_phase3_holdout.py",
    "backend/scripts/run_sgcci_cycle2_structural_and_diversity_learning.py",
    "backend/scripts/run_amocl_cycle2_multiobjective_learning.py",
    "backend/scripts/run_amocl_cycle1_stage_aware_and_m0.py",
    "backend/scripts/run_dcp_cycle2_multigoal_and_learning.py",
    "backend/scripts/verify_ss1_ss2_cross_compatibility.py",
    "backend/scripts/reconcile_closed_loop_historical_evidence.py",
    "backend/scripts/verify_adaptive_adoption_baseline.py",
    "frontend/scripts/section-role-oracle-v2.mjs",
    "frontend/scripts/section-role-oracle-v2.node-test.mjs",
    "tests/fixtures/geometry/integration/system-finalization/fixtures-hybrid-preview-v175/manifest.json",
    "tests/fixtures/geometry/integration/hybrid-preview-contract/fixtures-adapter-2/manifest.json",
    "tests/fixtures/geometry/integration/system-finalization/fixtures-hybrid-preview-v174/manifest.json",
)


def _imported_modules(tree: ast.Module) -> set[str]:
    mods = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            mods.update(a.name for a in node.names)
        elif isinstance(node, ast.ImportFrom) and node.module and not node.level:
            mods.add(node.module)
            mods.update(f"{node.module}.{a.name}" for a in node.names)
    return mods


def _imports_removed(mods: set[str]) -> list[str]:
    return sorted(m for m in mods if any(m == r or m.startswith(r + ".") for r in _REMOVED_MODULES))


def test_removed_modules_are_not_imported_again():
    bad = {}
    for rel in _working_files("backend/app", "backend/tests", "backend/scripts"):
        if rel.endswith(".py"):
            hits = _imports_removed(_imported_modules(ast.parse((REPO / rel).read_text(encoding="utf-8"))))
            if hits:
                bad[rel] = hits
    assert bad == {}
    assert not any((BACKEND / m.replace(".", "/")).with_suffix(".py").exists() for m in _REMOVED_MODULES)


def test_removed_import_detector_sees_both_import_forms():
    assert _imports_removed(_imported_modules(ast.parse("from app.ai import pipeline\nimport app.catalog\nimport google.genai\n"))) == [
        "app.ai.pipeline", "app.catalog", "google.genai"
    ]


def test_retired_obsolete_paths_do_not_reappear():
    reappeared = [rel for rel in _RETIRED_OBSOLETE_PATHS if (REPO / rel).exists()]
    assert reappeared == [], f"Retired obsolete paths reappeared: {reappeared}"


def test_legacy_runs_trees_are_dismantled_and_do_not_reappear():
    """Campaign-based `runs/` directory trees must stay dismantled in active `main` (`docs/evaluation/RUN_NAMING.md`)."""
    forbidden_dirs = (
        "tests/fixtures/geometry/runs",
        "backend/scripts/eval_tools/runs",
        "tests/fixtures/geometry/probes/clean-baseline-v1",
        "tests/fixtures/geometry/integration/system-finalization/fixtures-hybrid-preview-v175",
        "tests/fixtures/geometry/integration/hybrid-preview-contract/fixtures-adapter-2",
        "tests/fixtures/geometry/integration/system-finalization/fixtures-hybrid-preview-v174",
    )
    present = [rel for rel in forbidden_dirs if (REPO / rel).exists()]
    assert present == [], f"Legacy campaign runs/obsolete/duplicate trees reappeared: {present}"


_FORBIDDEN_ARCHIVE_DIR_NAMES = frozenset({"runs", "archive", "old", "legacy", "deprecated", "backup", "scratch"})
# Frozen historical research evidence folders under active code/test/fixture trees (shrink-only allowlist).
# (`docs/` is governed separately by `audit_docs_information_architecture.py`.)
_FROZEN_ARCHIVE_DIRS_ALLOWLIST = frozenset(
    {
        "tests/fixtures/geometry/integration/final-quality-qualification/archive",
        "tests/fixtures/geometry/integration/local-first-cutover-acceptance/archive",
        "tests/fixtures/geometry/integration/release-freeze-gate/archive",
        "tests/fixtures/geometry/integration/release-gate-closure/archive",
    }
)


def test_no_forbidden_campaign_or_archive_directories_outside_frozen_allowlist():
    """No new `runs/`, `archive/`, `old/`, `legacy/`, `deprecated/`, `backup/`, or `scratch/` directories in active trees."""
    found: set[str] = set()
    for rel in _working_files("backend", "frontend", "tests"):
        parts = Path(rel).parts[:-1]
        for idx, part in enumerate(parts):
            if part.lower() in _FORBIDDEN_ARCHIVE_DIR_NAMES:
                found.add("/".join(parts[: idx + 1]))
    assert found - _FROZEN_ARCHIVE_DIRS_ALLOWLIST == set(), (
        f"New forbidden runs/archive/legacy directories detected: {sorted(found - _FROZEN_ARCHIVE_DIRS_ALLOWLIST)}"
    )
    assert _FROZEN_ARCHIVE_DIRS_ALLOWLIST - found == set(), (
        f"A frozen archive directory was removed; shrink _FROZEN_ARCHIVE_DIRS_ALLOWLIST: {sorted(_FROZEN_ARCHIVE_DIRS_ALLOWLIST - found)}"
    )


def test_no_duplicate_preview_fixture_bundles_under_integration():
    """Canonical preview bundles live under `tests/fixtures/geometry/preview/`; no byte-identical copy may exist elsewhere."""
    canonical_manifests: dict[str, str] = {}
    for rel in _working_files("tests/fixtures/geometry/preview"):
        if Path(rel).name == "manifest.json":
            digest = hashlib.sha256((REPO / rel).read_bytes()).hexdigest()
            canonical_manifests[digest] = rel
    assert canonical_manifests, "No canonical preview manifest.json found under tests/fixtures/geometry/preview/"
    dups: list[tuple[str, str]] = []
    for rel in _working_files("tests/fixtures/geometry"):
        if rel.startswith("tests/fixtures/geometry/preview/") or Path(rel).name != "manifest.json":
            continue
        digest = hashlib.sha256((REPO / rel).read_bytes()).hexdigest()
        if digest in canonical_manifests:
            dups.append((rel, canonical_manifests[digest]))
    assert dups == [], f"Byte-identical duplicate preview bundles found outside preview/: {dups}"


# Shrink-only frozen historical fixture filenames matching `_CAMPAIGN_CODE` under `tests/fixtures/`.
_FROZEN_CAMPAIGN_CODED_FIXTURES = frozenset(
    {
        "tests/fixtures/geometry/integration/coordinated-integration-reliability/cycle4/fixtures/ss1_phase7_compatibility_fixtures.json",
        "tests/fixtures/geometry/integration/hybrid-backend-replacement/wave3-phase-d.json",
        "tests/fixtures/geometry/integration/hybrid-backend-replacement/wave3-phase-e.json",
        "tests/fixtures/geometry/integration/hybrid-backend-replacement/wave3-phase-f.json",
        "tests/fixtures/geometry/integration/hybrid-backend-replacement/wave3-phase-g.json",
        "tests/fixtures/geometry/integration/hybrid-backend-replacement/wave3-phase-h.json",
        "tests/fixtures/geometry/integration/hybrid-backend-replacement/wave3-phase-i.json",
        "tests/fixtures/geometry/integration/hybrid-backend-replacement/wave3-phase-j.json",
        "tests/fixtures/geometry/integration/hybrid-backend-replacement/wave3-phase-k.json",
        "tests/fixtures/geometry/integration/hybrid-backend-replacement/wave3-phase-l.json",
        "tests/fixtures/geometry/integration/hybrid-backend-replacement/wave3-phase-l2.json",
        "tests/fixtures/geometry/integration/hybrid-backend-replacement/wave3-phase-m.json",
        "tests/fixtures/geometry/integration/hybrid-backend-replacement/wave3-phase-n.json",
        "tests/fixtures/geometry/integration/hybrid-backend-replacement/wave3-phase-n2.json",
        "tests/fixtures/geometry/integration/hybrid-backend-replacement/wave3-phase-n3.json",
        "tests/fixtures/geometry/integration/hybrid-backend-replacement/wave3-phase-n4.json",
        "tests/fixtures/geometry/integration/hybrid-backend-replacement/wave3-phase-o.json",
        "tests/fixtures/geometry/integration/hybrid-backend-replacement/wave3-phase-p.json",
        "tests/fixtures/geometry/integration/hybrid-backend-replacement/wave3-phase-p2.json",
        "tests/fixtures/geometry/integration/hybrid-backend-replacement/wave3-phase-q.json",
        "tests/fixtures/geometry/integration/hybrid-backend-replacement/wave3-phase-r.json",
        "tests/fixtures/geometry/integration/hybrid-backend-replacement/wave3-phase-s.json",
        "tests/fixtures/geometry/integration/hybrid-backend-replacement/wave3-phase-s2.json",
        "tests/fixtures/geometry/integration/hybrid-backend-replacement/wave3-task2.json",
        "tests/fixtures/geometry/parsing/hybrid-contract/verification/evaluation/session1-family-replay.json",
        "tests/fixtures/geometry/parsing/hybrid-contract/verification/evaluation/session3-evaluation-full.json",
        "tests/fixtures/geometry/parsing/hybrid-contract/verification/evaluation/session3-evaluation-summary.json",
        "tests/fixtures/geometry/parsing/model1-capability-closure/inputs/model1_phase4_internal_holdout.json",
        "tests/fixtures/geometry/parsing/model1-capability-closure/inputs/model1_phase4_internal_holdout.lock.json",
        "tests/fixtures/geometry/parsing/ratio-projection-language-grounding/closed-input-contract/cic-d1-contract-recovery/target-grammar-identity-recovery/f7-narrow-recovery/final-review/wave3-replay.json",
        "tests/fixtures/geometry/parsing/ratio-projection-language-grounding/closed-input-contract/cic-d1-contract-recovery/target-grammar-identity-recovery/f7-narrow-recovery/wave3-post-feedback-regression.json",
        "tests/fixtures/geometry/presentation/educational-simulation-qualification/fixtures/ss1_phase6_62_served_payloads.json",
        "tests/fixtures/geometry/presentation/educational-simulation-qualification/runtime_receipts/cycle3_12milestone_profiling_and_replay_cache_audit.json",
        "tests/fixtures/geometry/rendering/standalone-visual-acceptance/raw/svaf_cycle2_step_editor_backend.json",
        "tests/fixtures/geometry/rendering/standalone-visual-acceptance/raw/svaf_cycle2_step_editor_browser.json",
        "tests/fixtures/geometry/research/independent-vietnamese-geometry-holdout/inputs/holdout-wave3.json",
        "tests/fixtures/geometry/solids/regular-square-pyramid-base/diagnostics/cache_proof_corpus_w01.json",
        "tests/fixtures/geometry/solids/regular-square-pyramid-base/diagnostics/cache_proof_corpus_w01_r2.json",
    }
)


def test_fixtures_do_not_introduce_new_campaign_coded_filenames():
    """New fixtures must be named by domain/function, never by campaign/candidate/cycle codes."""
    fixture_files = _working_files("tests/fixtures")
    coded = {rel for rel in fixture_files if _CAMPAIGN_CODE.search(Path(rel).name)}
    assert coded - _FROZEN_CAMPAIGN_CODED_FIXTURES == set(), (
        f"New campaign-coded fixture files detected: {sorted(coded - _FROZEN_CAMPAIGN_CODED_FIXTURES)}"
    )
    assert _FROZEN_CAMPAIGN_CODED_FIXTURES - set(fixture_files) == set(), (
        f"A frozen campaign-coded fixture was removed; shrink _FROZEN_CAMPAIGN_CODED_FIXTURES: {sorted(_FROZEN_CAMPAIGN_CODED_FIXTURES - set(fixture_files))}"
    )


# A campaign code in an active file name: candidate/session/phase/wave/cycle/version numbers, `w07`, `c176`, `v943`, `phase-b-`.
_CAMPAIGN_CODE = re.compile(r"(candidate_?1\d{2}|session\d|phase[\d_]|phase-[a-z]-|wave\d|cycle\d|[_-]w\d{2}[_.-]|_c1\d{2}[_.]|^v9\d+[-_]|-v1\d-)")
# Grandfathered: research apparatus whose name is cited by sealed receipts of its campaign, and the cache invalidation
# tests named after the CACHE_VERSION they introduced (cited from the version history in `backend/app/main.py`).
# Shrink only: a file that is renamed or deleted must leave this list.
_GRANDFATHERED = frozenset(
    {f"backend/tests/test_cache_candidate_{v}_invalidation.py" for v in range(162, 170)}
    | {
        f"backend/scripts/{n}.py"
        for n in (
            "evaluate_phase_f_model2_adoption",
            "evaluate_phase_g_goal_sensitivity_and_scene3d",
            "evaluate_session2_construction",
            "run_adaptive_cycle0_repro_and_option_b", "run_adaptive_cycle1_guidance_and_selection",
            "run_agci_cycle1_symbolic_and_quality",
            "run_agci_cycle2_representation_and_learning",
            "run_model1_phase2_comparative_eval",
            "run_model1_phase3_comparative_eval", "run_model1_phase4_comparative_eval",
            "run_phase_d_model1_ablation",
        )
    }
)


def test_active_files_are_named_by_function_not_campaign():
    active_files = _working_files("backend/tests", "backend/scripts", "frontend/src", "frontend/scripts")
    coded = {rel for rel in active_files if _CAMPAIGN_CODE.search(Path(rel).name)}
    assert coded - _GRANDFATHERED == set(), "name new files by what they do (docs/evaluation/RUN_NAMING.md)"
    assert _GRANDFATHERED - set(active_files) == set(), "a grandfathered file was renamed or deleted: drop it from the list"


def test_campaign_code_pattern_matches_the_shapes_it_names():
    for name in ("test_cache_candidate_177_invalidation.py", "test_session3_x.py", "run_phase7a.py", "x_w07_y.py",
                 "scene3d-session2-a.test.tsx", "test_c177_fix.py", "run_cycle5.py"):
        assert _CAMPAIGN_CODE.search(name), name
    for name in ("test_cache_policy_invalidation.py", "scene3d-view.tsx", "test_model1_grammar_and_runtime_profile.py"):
        assert not _CAMPAIGN_CODE.search(name), name
