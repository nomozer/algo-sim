# -*- coding: utf-8 -*-
"""Map historical pre-decoupling/campaign paths to functional domain locations.

Frozen research manifests and older git commits reference paths under
`docs/evaluation/geometry/runs/<run>/...` or `tests/fixtures/geometry/runs/<run>/...`.
Active fixtures and evaluation tools live under functional domains in
`tests/fixtures/geometry/<domain>/<topic>/` and `backend/scripts/eval_tools/<domain>/<topic>/`.
"""
from __future__ import annotations

import subprocess
from pathlib import Path

# Historical run slug -> functional fixture path relative to `tests/fixtures/geometry/`
LEGACY_FIXTURE_RUN_MAP: dict[str, str] = {
    '20260928-cross-family-hidden-line-occlusion-oracle-and-formation-repair': 'rendering/cross-family-hidden-line-occlusion',
    'axo-construction-proof-integrity-independent-evaluation-controlled-integration': 'planning/proof-integrity-v2',
    'axo-construction-verified-graph-dynamic-planner-feasibility': 'planning/verified-graph-feasibility',
    'axo-end-to-end-authority-scene3d-usability': 'rendering/scene3d-usability',
    'axo-final-educational-viewer-readiness': 'presentation/educational-viewer-readiness',
    'axo-final-mathematical-reliability': 'solids/mathematical-reliability',
    'axo-hybrid-compositional-geometry-language-grounded-simulation': 'research/compositional-language-grounded-simulation',
    'axo-hybrid-local-model1-finalization-test-consolidation': 'research/local-model1-acceptance',
    'axo-hybrid4-capability-scene3d-reliability': 'rendering/scene3d-reliability',
    'b3-distance-browser-e2e': 'solids/distance-browser-e2e',
    'c0-whole-solid-grounding': 'solids/whole-solid-grounding',
    'c0-whole-solid-reader': 'solids/whole-solid-reader',
    'candidate-166-freeze-final-release-gate': 'integration/release-freeze-gate',
    'closed-loop-construction-policy-intelligence': 'planning/closed-loop-policy',
    'composite-geometry': 'solids/composite-geometry',
    'construction-intelligence': 'planning/construction-intelligence',
    'construction-intelligence-consolidation-educational-simulation-qualification': 'presentation/educational-simulation-qualification',
    'construction-planning-scientific-consolidation-efficiency-qualification': 'planning/planning-efficiency-qualification',
    'construction-presentation-policy-final-validation': 'presentation/presentation-policy-validation',
    'construction-strategy-intelligence-scientific-validation': 'planning/strategy-intelligence-validation',
    'contract-driven-goal-composition': 'planning/contract-goal-composition',
    'controlled-vision-real-image-validation': 'parsing/vision-real-image-validation',
    'coordinated-integration-reliability-closure': 'integration/coordinated-integration-reliability',
    'correctness-ocr-performance-optimization': 'parsing/ocr-performance-optimization',
    'cross-session-geometry-validation-integration-support': 'integration/cross-session-validation',
    'deep-compositional-planning-geometry-failure-closure': 'planning/deep-compositional-planning',
    'dimension-aware-verified-construction': 'solids/dimension-aware-construction',
    'dynamic-construction-planner-model2': 'planning/dynamic-planner-model2',
    'exact-dimensions': 'solids/exact-dimensions',
    'final-integration-construction-quality-qualification': 'integration/final-quality-qualification',
    'formal-correctness-real-world-acceptance': 'integration/formal-correctness-acceptance',
    'general-polygon-base': 'solids/general-polygon-base',
    'generalization-assurance-and-continual-learning-qualification': 'research/generalization-continual-learning',
    'generalized-construction-reliability-pedagogical-qualification': 'presentation/pedagogical-qualification',
    'generalized-goal-entry': 'planning/generalized-goal-entry',
    'geometric-visual-correctness-framing': 'rendering/visual-correctness-framing',
    'geometry-capability-expansion': 'solids/capability-expansion',
    'geometry-capability-expansion-cross-session-verified-learning': 'planning/cross-session-verified-learning',
    'geometry-generalization-and-pedagogical-construction': 'presentation/pedagogical-construction',
    'geometry-grounding-safety': 'solids/grounding-safety',
    'geometry-library-expansion': 'solids/library-expansion',
    'goal-directed-function-composition': 'planning/goal-function-composition',
    'goal-directed-function-discovery': 'planning/goal-function-discovery',
    'goal-directed-planner-generalization-audit': 'planning/planner-generalization-audit',
    'goal-directed-section-planning': 'planning/goal-section-planning',
    'goal-driven-construction-final-qualification': 'planning/goal-construction-qualification',
    'grounded-geometry-language-recovery': 'parsing/grounded-language-recovery',
    'hybrid-ab-pilot-readiness': 'integration/hybrid-ab-pilot',
    'hybrid-backend-integration': 'integration/hybrid-backend-integration',
    'hybrid-compiler-selection': 'planning/compiler-selection',
    'hybrid-contract-v2': 'parsing/hybrid-contract',
    'hybrid-disabled-integration': 'integration/hybrid-disabled-integration',
    'hybrid-live-extraction-retest': 'parsing/live-extraction-retest',
    'hybrid-live-validation': 'parsing/live-extraction-validation',
    'hybrid-master-backend-replacement': 'integration/hybrid-backend-replacement',
    'hybrid-offline-consumer': 'integration/hybrid-offline-consumer',
    'hybrid-offline-readiness-finalization': 'integration/hybrid-offline-readiness',
    'hybrid-preview-contract-hardening': 'integration/hybrid-preview-contract',
    'hybrid-primary-b1-b2-offline': 'integration/hybrid-primary-offline',
    'hybrid-reasoning-generalization': 'planning/reasoning-generalization',
    'hybrid-semantic-extraction-v2': 'parsing/semantic-extraction-v2',
    'hybrid-semantic-grounding-reliability': 'parsing/semantic-grounding-reliability',
    'hybrid-semantic-hardening': 'parsing/semantic-hardening',
    'hybrid-v2-adapter4-plane-section-certificate': 'integration/adapter4-plane-section-certificate',
    'hybrid-v2-backend-generalization': 'integration/backend-generalization',
    'hybrid-v2-holdout-failure-repair': 'research/holdout-failure-repair',
    'hybrid-v2-independent-vietnamese-geometry-holdout-wave3': 'research/independent-vietnamese-geometry-holdout',
    'hybrid-v2-nl-certificates-e2e': 'parsing/nl-certificates-e2e',
    'hybrid-v2-planner-generalization': 'planning/planner-generalization',
    'hybrid-v2-source-kind-consistency': 'parsing/source-kind-consistency',
    'hybrid-v2-w2-m5-adapter4-category-a-identity-repair': 'integration/adapter4-category-a-identity',
    'hybrid-v2-w3-f1-cross-sentence-plane-grounding': 'parsing/cross-sentence-plane-grounding',
    'hybrid-v2-w3-f2-ratio-projection-language-grounding': 'parsing/ratio-projection-language-grounding',
    'hybrid-v2-wave2-source-gate-language-generalization': 'parsing/source-gate-language-generalization',
    'independent-nlu-extraction-evaluation': 'parsing/independent-nlu-evaluation',
    'integrated-security-release': 'integration/integrated-security-release',
    'learnable-multi-step-construction-intelligence': 'planning/multistep-construction-intelligence',
    'local-first-cutover-acceptance': 'integration/local-first-cutover-acceptance',
    'local-first-cutover-completion': 'integration/local-first-cutover-completion',
    'local-native-default-adoption': 'integration/local-native-default-adoption',
    'local-native-finalization-learned-policy-adoption': 'integration/local-native-policy-adoption',
    'local-semantic-source-gate-reliability': 'parsing/local-source-gate-reliability',
    'model1-capability-closure-reliability-coordinated-integration': 'parsing/model1-capability-closure',
    'oblique-prism': 'solids/oblique-prism',
    'pedagogical-construction-sequencing': 'presentation/construction-sequencing',
    'pedagogical-simulation-integration': 'presentation/simulation-integration',
    'performance-baseline-profiling': 'integration/performance-baseline-profiling',
    'production-runtime-default-cutover': 'integration/production-runtime-cutover',
    'publication-safety-remediation': 'integration/publication-safety-remediation',
    'real-world-printed-handwriting-acquisition': 'parsing/printed-handwriting-acquisition',
    'regular-hexagonal-pyramid': 'solids/regular-hexagonal-pyramid',
    'regular-prisms': 'solids/regular-prisms',
    'regular-square-pyramid-w01': 'solids/regular-square-pyramid-base',
    'regular-square-pyramid-w02': 'solids/regular-square-pyramid-metric',
    'regular-square-pyramid-w03': 'solids/regular-square-pyramid-section',
    'regular-square-pyramid-w04': 'solids/regular-square-pyramid-occlusion',
    'regular-square-pyramid-w05': 'solids/regular-square-pyramid-focus',
    'regular-triangular-pyramid-w01': 'solids/regular-triangular-pyramid',
    'release-gate-closure-candidate-167': 'integration/release-gate-closure',
    'release-stabilization-validation-readiness': 'integration/release-stabilization-readiness',
    'scene3d-section-inspector-c0': 'rendering/scene3d-section-inspector',
    'scene3d-to-hybrid-v2-replacement': 'rendering/scene3d-hybrid-replacement',
    'scene3d-visual-correctness': 'rendering/scene3d-visual-correctness',
    'search-engine-optimization-model2-v3': 'planning/search-engine-model2',
    'segment-witness-cache-invalidation': 'integration/segment-witness-cache',
    'semantic-extraction-schema-contract': 'parsing/semantic-extraction-schema-contract',
    'semantic-extraction-v3-runtime-revision': 'parsing/semantic-extraction-runtime-revision',
    'semantic-grounding-adaptive-construction': 'planning/adaptive-construction',
    'semantic-presentation-contract-and-ss2-closure': 'presentation/semantic-presentation-contract',
    'simulation-coverage-visual-validation': 'rendering/coverage-visual-validation',
    'simulation-visual-consistency-learning-ux': 'presentation/visual-consistency-ux',
    'source-bound-result-planning': 'planning/source-bound-result-planning',
    'source-gate-hardening': 'parsing/source-gate-hardening',
    'sphere-sample-source-authority': 'solids/sphere-source-authority',
    'stage-b-search-budget-runtime-closure': 'planning/search-budget-runtime',
    'standalone-visual-acceptance-feedback-learning-readiness': 'rendering/standalone-visual-acceptance',
    'step-math-validation': 'solids/step-math-validation',
    'structural-generalization-confidence-aware-construction-intelligence': 'planning/structural-generalization-confidence',
    'student-ready-geometry-simulation-input-reliability': 'parsing/student-input-reliability',
    'system-finalization': 'integration/system-finalization',
    'two-line-plane-section': 'solids/two-line-plane-section',
    'typedfact-next-adapter3-simulation': 'integration/typedfact-simulation',
    'unified-angle-geometry-verified-image-to-3d': 'solids/unified-angle-geometry',
    'unnamed-pyramid-vertex-binding': 'solids/unnamed-pyramid-vertex-binding',
    'unnamed-regular-pyramid-grounding': 'solids/unnamed-regular-pyramid-grounding',
    'verified-section-intersection-dihedral-local': 'solids/verified-section-dihedral',
    'visual-closure-hybrid-readiness': 'rendering/visual-closure-readiness',
    'visual-hybrid-final-corrections': 'rendering/visual-final-corrections',
    'visual-hybrid-integration': 'rendering/visual-integration',
    'volume-reasoning': 'solids/volume-reasoning',
    'w09-verify-cleanup': 'presentation/occlusion-verify-cleanup',
    'w10-pedagogical-playback': 'presentation/pedagogical-playback',
    'w11-pedagogical-polish': 'presentation/pedagogical-polish',
    'w13-geometry-preregistration': 'solids/geometry-preregistration',
    'w14-generic-formation-assumption': 'solids/generic-formation-assumption',
    'w18-binding-focus': 'presentation/construction-binding-focus',
    'w20-cleanup-premerge': 'integration/docs-curation-premerge',
}

# Historical run slug -> functional eval tool path relative to `backend/scripts/eval_tools/`
LEGACY_EVAL_RUN_MAP: dict[str, str] = {
    'axo-final-mathematical-reliability': 'geometry/mathematical-reliability',
    'axo-hybrid-compositional-geometry-language-grounded-simulation': 'research/compositional-language-grounded',
    'axo-hybrid-local-model1-finalization-test-consolidation': 'research/local-model1-acceptance',
    'c0-whole-solid-grounding': 'geometry/whole-solid-grounding',
    'c0-whole-solid-reader': 'geometry/whole-solid-reader',
    'composite-geometry': 'geometry/composite-geometry',
    'construction-intelligence-consolidation-educational-simulation-qualification': 'integration/cicesq',
    'construction-intelligence-neuro-symbolic-learning': 'research/cinsl',
    'construction-planning-scientific-consolidation-efficiency-qualification': 'planning/cpseq',
    'construction-presentation-policy-final-validation': 'presentation/cppfv',
    'construction-reasoning-pedagogical-fidelity': 'presentation/crpf',
    'construction-strategy-intelligence-scientific-validation': 'planning/csisv',
    'contract-driven-goal-composition': 'planning/contract-goal-composition',
    'coordinated-integration-reliability-closure': 'integration/circ',
    'cross-session-geometry-validation-integration-support': 'integration/cgvis',
    'dynamic-construction-quality-closure': 'planning/dynamic-quality-closure',
    'educational-construction-quality-continual-learning-qualification': 'presentation/ecq',
    'exact-dimensions': 'geometry/exact-dimensions',
    'general-polygon-base': 'geometry/general-polygon-base',
    'generalization-assurance-and-continual-learning-qualification': 'research/gaclq',
    'generalized-construction-reliability-pedagogical-qualification': 'presentation/gcrpq',
    'generalized-goal-entry': 'planning/generalized-goal-entry',
    'geometry-capability-expansion': 'geometry/capability-expansion',
    'geometry-generalization-and-pedagogical-construction': 'presentation/pedagogical-construction',
    'geometry-grounding-safety': 'geometry/grounding-safety',
    'goal-directed-function-composition': 'planning/goal-function-composition',
    'goal-directed-function-discovery': 'planning/goal-function-discovery',
    'hybrid-contract-v2': 'parsing/hybrid-contract',
    'hybrid-master-backend-replacement': 'geometry/solid-probes',
    'hybrid-offline-readiness-finalization': 'integration/hybrid-offline-readiness',
    'hybrid-reasoning-generalization': 'planning/reasoning-generalization',
    'hybrid-semantic-extraction-v2': 'parsing/semantic-extraction-v2',
    'hybrid-semantic-grounding-reliability': 'parsing/semantic-grounding-reliability',
    'hybrid-v2-adapter4-plane-section-certificate': 'integration/adapter4-plane-section-certificate',
    'hybrid-v2-after-main-integration': 'integration/t3-smoke',
    'hybrid-v2-holdout-failure-repair': 'research/holdout-failure-repair',
    'hybrid-v2-independent-vietnamese-geometry-holdout-wave3': 'research/independent-vietnamese-geometry-holdout',
    'hybrid-v2-planner-generalization': 'planning/planner-generalization',
    'hybrid-v2-planner-premerge-review': 'planning/planner-premerge-review',
    'hybrid-v2-source-kind-consistency': 'parsing/source-kind-consistency',
    'hybrid-v2-w3-f2-ratio-projection-language-grounding': 'parsing/ratio-projection-language-grounding',
    'hybrid-v2-wave2-source-gate-language-generalization': 'parsing/source-gate-language-generalization',
    'oblique-prism': 'geometry/oblique-prism',
    'planner-autonomous-composition-and-search-efficiency': 'planning/autonomous-composition',
    'regular-hexagonal-pyramid': 'geometry/regular-hexagonal-pyramid',
    'regular-prisms': 'geometry/regular-prisms',
    'release-stabilization-validation-readiness': 'integration/release-stabilization-readiness',
    'scientific-research-freeze-reproducibility-audit': 'research/srfra',
    'semantic-extraction-schema-contract': 'parsing/semantic-extraction-schema-contract',
    'semantic-extraction-v3-runtime-revision': 'parsing/semantic-extraction-runtime-revision',
    'semantic-failure-safe-image-segmentation': 'parsing/semantic-image-segmentation',
    'sphere-sample-source-authority': 'geometry/sphere-source-authority',
    'stage-b-search-budget-runtime-closure': 'planning/sbrc',
    'standalone-visual-acceptance-feedback-learning-readiness': 'presentation/svaf',
    'step-math-validation': 'geometry/step-math-validation',
    'unified-construction-presentation-final-ss2-qualification': 'presentation/ucp',
    'unnamed-pyramid-vertex-binding': 'geometry/unnamed-pyramid-vertex-binding',
    'unnamed-regular-pyramid-grounding': 'geometry/unnamed-regular-pyramid-grounding',
    'verified-autonomous-continual-learning-implementation': 'research/vacl',
    'verified-section-intersection-dihedral-local': 'geometry/verified-section-dihedral',
    'volume-reasoning': 'geometry/volume-reasoning',
}

# Renamed campaign-coded eval tool filenames (old -> new functional filename)
LEGACY_EVAL_FILENAME_MAP: dict[str, str] = {
    'evaluate_holdout_wave3.py': 'evaluate_holdout_geometry.py',
    'oracle_holdout_wave3.py': 'oracle_holdout_geometry.py',
    'run_cicesq_cycle2_consolidation.py': 'cicesq_consolidation.py',
    'run_cicesq_cycle3_profiling.py': 'cicesq_profiling.py',
    'run_cicesq_cycle3_runtime_docker.py': 'cicesq_runtime_docker.py',
    'run_cicesq_cycle3_runtime_win32.py': 'cicesq_runtime_win32.py',
    'run_cpseq_cycle2_model2.py': 'cpseq_model2_cases.py',
    'run_csisv_cycle2_model2_research.py': 'csisv_model2_research.py',
    'run_sbrc_cycle0_diagnosis.py': 'sbrc_diagnosis.py',
    'run_sbrc_cycle12_ablation.py': 'sbrc_ablation.py',
    'run_svaf_cycle1_visual_acceptance.py': 'svaf_visual_acceptance.py',
}

_REV_FIXTURE_MAP: dict[str, str] = {v: k for k, v in LEGACY_FIXTURE_RUN_MAP.items()}
_REV_EVAL_MAP: dict[str, str] = {v: k for k, v in LEGACY_EVAL_RUN_MAP.items()}
_REV_EVAL_FILENAME_MAP: dict[str, str] = {v: k for k, v in LEGACY_EVAL_FILENAME_MAP.items()}


def legacy_docs_path(rel: str) -> str | None:
    """Return the historical `docs/evaluation/geometry/...` path for a moved fixture or tool."""
    rel = rel.replace("\\", "/")
    if rel.startswith("backend/tests/fixtures/"):
        rest = rel[len("backend/tests/fixtures/"):]
        if rest.startswith("probes/"):
            return "docs/evaluation/geometry/" + rest[len("probes/"):]
        if rest.startswith("runs/"):
            return "docs/evaluation/geometry/runs/" + rest[len("runs/"):]
        parts = rest.split("/", 2)
        if len(parts) >= 2:
            key = f"{parts[0]}/{parts[1]}"
            if key in _REV_FIXTURE_MAP:
                tail = "/" + parts[2] if len(parts) == 3 else ""
                return f"docs/evaluation/geometry/runs/{_REV_FIXTURE_MAP[key]}{tail}"
    if rel.startswith("tests/fixtures/geometry/probes/"):
        return "docs/evaluation/geometry/" + rel[len("tests/fixtures/geometry/probes/"):]
    if rel.startswith("tests/fixtures/geometry/runs/"):
        return "docs/evaluation/geometry/runs/" + rel[len("tests/fixtures/geometry/runs/"):]
    if rel.startswith("tests/fixtures/geometry/"):
        rest = rel[len("tests/fixtures/geometry/"):]
        parts = rest.split("/", 2)
        if len(parts) >= 2:
            key = f"{parts[0]}/{parts[1]}"
            if key in _REV_FIXTURE_MAP:
                tail = "/" + parts[2] if len(parts) == 3 else ""
                return f"docs/evaluation/geometry/runs/{_REV_FIXTURE_MAP[key]}{tail}"
    if rel.startswith("backend/scripts/eval_tools/"):
        rest = rel[len("backend/scripts/eval_tools/"):]
        parts = rest.split("/", 2)
        if len(parts) >= 2:
            key = f"{parts[0]}/{parts[1]}"
            if key in _REV_EVAL_MAP:
                tail_parts = parts[2].split("/") if len(parts) == 3 else []
                if tail_parts and tail_parts[-1] in _REV_EVAL_FILENAME_MAP:
                    tail_parts[-1] = _REV_EVAL_FILENAME_MAP[tail_parts[-1]]
                tail = "/" + "/".join(tail_parts) if tail_parts else ""
                return f"docs/evaluation/geometry/runs/{_REV_EVAL_MAP[key]}{tail}"
    return None


def current_path(repo_root: Path, rel: str) -> Path:
    """Resolve a historical path (such as in a frozen manifest) to its current functional location."""
    rel = rel.replace("\\", "/")
    p = repo_root / rel
    if p.exists():
        return p
    for prefix in ("docs/evaluation/geometry/runs/", "tests/fixtures/geometry/runs/", "backend/scripts/eval_tools/runs/"):
        if rel.startswith(prefix):
            rest = rel[len(prefix):]
            parts = rest.split("/", 1)
            run_slug = parts[0]
            tail = parts[1] if len(parts) == 2 else ""
            if run_slug in LEGACY_FIXTURE_RUN_MAP:
                for base in (repo_root / "backend" / "tests" / "fixtures", repo_root / "frontend" / "tests" / "fixtures"):
                    cand = base / LEGACY_FIXTURE_RUN_MAP[run_slug] / tail
                    if cand.exists():
                        return cand
            if run_slug in LEGACY_EVAL_RUN_MAP:
                tail_parts = tail.split("/") if tail else []
                if tail_parts and tail_parts[-1] in LEGACY_EVAL_FILENAME_MAP:
                    tail_parts[-1] = LEGACY_EVAL_FILENAME_MAP[tail_parts[-1]]
                cand = repo_root / "backend" / "scripts" / "eval_tools" / LEGACY_EVAL_RUN_MAP[run_slug] / "/".join(tail_parts)
                if cand.exists():
                    return cand
            return p
    if rel.startswith("docs/evaluation/geometry/") and not rel.startswith("docs/evaluation/geometry/runs/"):
        for base in (repo_root / "backend" / "tests" / "fixtures", repo_root / "frontend" / "tests" / "fixtures"):
            cand = base / "probes" / rel[len("docs/evaluation/geometry/"):]
            if cand.exists():
                return cand
    return p


def git_show_at(repo_root: Path, revision: str, rel: str) -> bytes:
    """`git show revision:rel`, falling back to the pre-decoupling docs/ path in older trees."""
    rel = rel.replace("\\", "/")
    res = subprocess.run(["git", "-C", str(repo_root), "show", f"{revision}:{rel}"], capture_output=True, check=False)
    if res.returncode == 0:
        return res.stdout
    old = legacy_docs_path(rel)
    if old is None:
        raise subprocess.CalledProcessError(res.returncode, res.args, res.stdout, res.stderr)
    return subprocess.run(["git", "-C", str(repo_root), "show", f"{revision}:{old}"],
                          capture_output=True, check=True).stdout


if __name__ == "__main__":
    assert legacy_docs_path("tests/fixtures/geometry/probes/a/b.json") == "docs/evaluation/geometry/a/b.json"
    assert legacy_docs_path("tests/fixtures/geometry/research/local-model1-acceptance/ACCEPTANCE_MANIFEST.json") == "docs/evaluation/geometry/runs/axo-hybrid-local-model1-finalization-test-consolidation/ACCEPTANCE_MANIFEST.json"
    assert legacy_docs_path("backend/scripts/eval_tools/research/local-model1-acceptance/holdout/build_holdout_manifest.py") == "docs/evaluation/geometry/runs/axo-hybrid-local-model1-finalization-test-consolidation/holdout/build_holdout_manifest.py"
    assert legacy_docs_path("backend/app/main.py") is None
    print("ok")
