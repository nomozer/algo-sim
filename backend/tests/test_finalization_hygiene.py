"""Portability, hygiene, and configuration sync tests added during system finalization."""
from __future__ import annotations

import importlib.util
import json
import py_compile
import re
import sys
from pathlib import Path

import pytest

BACKEND_ROOT = Path(__file__).resolve().parents[1]
REPO_ROOT = BACKEND_ROOT.parent

# Construct regex without embedding a literal local username in source.
_PERSONAL_USER_NAME = "Bu" + "nny"
_PERSONAL_HOME_RE = re.compile(
    rf"[A-Za-z]:[/\\]+Users[/\\]+{_PERSONAL_USER_NAME}(?:[/\\]|$)",
    re.IGNORECASE,
)

_CLEANED_SCRIPTS = (
    "audit_pooled_nondev_l4_and_negatives.py",
    "benchmark_model2_advisors.py",
    "benchmark_model2_fair_comparison.py",
    "benchmark_planner_latency.py",
    "benchmark_slm_v9_runtime_and_ablation.py",
    "build_and_evaluate_slm_v9_unseen.py",
    "build_gce_fresh_cross_domain_corpus.py",
    "evaluate_slm_quantization_val.py",
    "export_and_verify_slm_gguf.py",
    "score_independent_holdout_equivalence.py",
    "train_and_export_slm_v9.py",
    "train_local_slm_lora.py",
)

_LOCAL_WORKTREE_OR_TMP_RE = re.compile(
    r"\.superpowers[/\\]+worktrees|[A-Za-z]:[/\\]+tmp[/\\]",
    re.IGNORECASE,
)


def _load_holdout_scorer():
    script_path = BACKEND_ROOT / "scripts" / "score_independent_holdout_equivalence.py"
    spec = importlib.util.spec_from_file_location("score_independent_holdout_equivalence", script_path)
    assert spec is not None and spec.loader is not None
    mod = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = mod
    spec.loader.exec_module(mod)
    return mod


def test_candidate_summary_derives_commit_from_manifest(tmp_path: Path) -> None:
    scorer = _load_holdout_scorer()

    real_summary = scorer._candidate_summary(REPO_ROOT)
    cand_json = json.loads(
        (REPO_ROOT / "docs" / "evaluation" / "semantic-benchmark" / "EVALUATION_CANDIDATE.json").read_text(
            encoding="utf-8"
        )
    )
    expected_real = str(
        cand_json.get("formal_freeze_commit_sha")
        or cand_json.get("commit_ngan")
        or cand_json.get("commit")
        or cand_json.get("product_commit_sha")
        or ""
    )
    assert real_summary["frozen_candidate_commit"] == expected_real
    assert real_summary["frozen_candidate_commit"] != "180db769"

    fake_eval_dir = tmp_path / "docs" / "evaluation" / "semantic-benchmark"
    fake_eval_dir.mkdir(parents=True)
    (fake_eval_dir / "EVALUATION_CANDIDATE.json").write_text(
        json.dumps(
            {
                "candidate_id": "test-cand-999",
                "cache_version": "999",
                "formal_freeze_commit_sha": "deadbeef1234567890",
                "product_commit_sha": "cafe1234",
                "measured_system": {"tree_hash": "a" * 64, "so_file": 1},
            }
        ),
        encoding="utf-8",
    )
    synthetic_summary = scorer._candidate_summary(tmp_path)
    assert synthetic_summary["frozen_candidate_commit"] == "deadbeef1234567890"
    assert synthetic_summary["cache_version"] == "999"


def test_no_personal_home_paths_in_product_and_active_scripts() -> None:
    scan_roots = (
        BACKEND_ROOT / "app",
        BACKEND_ROOT / "scripts",
        BACKEND_ROOT / "tests",
        REPO_ROOT / "frontend" / "src",
        REPO_ROOT / "frontend" / "scripts",
    )
    scan_files = [
        p
        for root in scan_roots
        for p in root.rglob("*")
        if p.is_file() and p.suffix.lower() in {".py", ".ts", ".tsx", ".js", ".jsx", ".mjs"}
    ]
    scan_files.append(REPO_ROOT / "frontend" / "vite.config.ts")

    offenders: list[str] = []
    for path in scan_files:
        text = path.read_text(encoding="utf-8", errors="ignore")
        if _PERSONAL_HOME_RE.search(text):
            offenders.append(str(path.relative_to(REPO_ROOT)))
    assert not offenders, f"Personal home path literal found in: {offenders}"


def test_frontend_fallback_cache_version_matches_backend() -> None:
    main_py = (BACKEND_ROOT / "app" / "main.py").read_text(encoding="utf-8")
    vite_ts = (REPO_ROOT / "frontend" / "vite.config.ts").read_text(encoding="utf-8")
    m_be = re.search(r'^CACHE_VERSION\s*=\s*["\']([^"\']+)["\']', main_py, re.MULTILINE)
    m_fe = re.search(r'FALLBACK_CACHE_VERSION\s*=\s*["\']([^"\']+)["\']', vite_ts)
    assert m_be and m_fe
    assert m_fe.group(1) == m_be.group(1)


@pytest.mark.parametrize("script_name", _CLEANED_SCRIPTS)
def test_cleaned_backend_scripts_compile(script_name: str, tmp_path: Path) -> None:
    script_path = BACKEND_ROOT / "scripts" / script_name
    assert script_path.exists(), f"Missing script: {script_path}"
    py_compile.compile(str(script_path), cfile=str(tmp_path / f"{script_name}.pyc"), doraise=True)


def test_no_local_worktree_or_drive_tmp_paths_in_active_code_and_eval_tools() -> None:
    """Product code, frontend src, and `eval_tools` must never hardcode `.superpowers/worktrees/` or `D:/tmp/`."""
    scan_roots = (
        BACKEND_ROOT / "app",
        BACKEND_ROOT / "scripts" / "eval_tools",
        BACKEND_ROOT / "tests",
        REPO_ROOT / "frontend" / "src",
        REPO_ROOT / "frontend" / "scripts",
    )
    # Explicit shrink-only exemptions: sanitizer/URL-decoding negative tests and the documented browser-runner Windows fallback.
    exempt_rel = {
        "backend/tests/test_finalization_hygiene.py",
        "backend/tests/test_deployment_security.py",
        "backend/tests/geometry/test_csisv_acceptance_gates.py",
        "backend/tests/geometry/test_model1_runtime_budget_and_bounded_recovery.py",
        "frontend/scripts/browser-runner.mjs",
        "frontend/scripts/browser-runner.node-test.mjs",
        "frontend/scripts/full-gate.mjs",
        "frontend/scripts/full-gate.node-test.mjs",
    }
    offenders: list[str] = []
    for root in scan_roots:
        for path in root.rglob("*"):
            if not path.is_file() or path.suffix.lower() not in {".py", ".ts", ".tsx", ".js", ".jsx", ".mjs"}:
                continue
            rel = path.relative_to(REPO_ROOT).as_posix()
            if rel in exempt_rel:
                continue
            text = path.read_text(encoding="utf-8", errors="ignore")
            if _LOCAL_WORKTREE_OR_TMP_RE.search(text):
                offenders.append(rel)
    assert not offenders, f"Hardcoded local worktree or drive-tmp path found in: {sorted(offenders)}"
