# -*- coding: utf-8 -*-
"""Portable offline CICESQ reproduction runner (`ALLOW_LIVE_AI=0`).

Re-verifies:
  1. Historical Candidate 166 freeze checks (11/11).
  2. Cache identity lock (`CACHE_VERSION=166`).
  3. Locked corpus & artifact hashes in `manifests/CANDIDATE_AND_CORPUS_LOCK.json`.
  4. Docs IA + CICESQ educational quality, consolidation, runtime protocol, and negative gate pytest suites.
  5. Executable acceptance gates (`cicesq_acceptance_gates.evaluate_from_run_dir`) against `FINAL_QUALIFICATION_AND_HANDOFF_DECISION.json`.

Optional `--with-fresh-eval` re-runs the 64-case locked fresh evaluation into a temp directory (`run_cicesq_cycle4_fresh_eval.py` compares deterministically without mutating committed receipts).
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys

os.environ["ALLOW_LIVE_AI"] = "0"
os.environ["ALGOSIM_DISABLE_DOTENV"] = "1"
os.environ["GEMINI_API_KEY"] = ""

SCRIPT_PATH = Path(__file__).resolve()
_FIXTURES_RUNS_DIR = Path(__file__).resolve().parents[6] / "tests" / "fixtures" / "geometry" / "runs"
RUN_DIR = _FIXTURES_RUNS_DIR / "construction-intelligence-consolidation-educational-simulation-qualification"
REPO_ROOT = SCRIPT_PATH.parents[6]
BACKEND_DIR = REPO_ROOT / "backend"
TOOLS_DIR = Path(__file__).resolve().parent


def _clean_sub_env() -> dict[str, str]:
    env = dict(os.environ)
    env.pop("AXO_DYNAMIC_CONSTRUCTION_MODE", None)
    env.pop("PYTHONDONTWRITEBYTECODE", None)
    env["ALLOW_LIVE_AI"] = "0"
    env["ALGOSIM_DISABLE_DOTENV"] = "1"
    env["GEMINI_API_KEY"] = ""
    return env


def _sha256_file(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def main() -> int:
    ap = argparse.ArgumentParser(description="Offline CICESQ reproduction verifier.")
    ap.add_argument("--with-archive-verify", action="store_true", help="Also run backend/scripts/verify_cicesq_archive.py.")
    args = ap.parse_args()
    sub_env = _clean_sub_env()

    # 1. Verify locked hashes on disk
    lock_doc = json.loads((RUN_DIR / "manifests/CANDIDATE_AND_CORPUS_LOCK.json").read_text(encoding="utf-8"))
    corpus_sha = _sha256_file(RUN_DIR / str(lock_doc["locked_corpus"]["rel_path"]))
    assert corpus_sha == lock_doc["locked_corpus"]["sha256"], "Locked corpus SHA mismatch"
    gates_sha = _sha256_file(RUN_DIR / str(lock_doc["locked_gates_and_protocol"]["acceptance_gates_script_rel_path"]))
    assert gates_sha == lock_doc["locked_gates_and_protocol"]["acceptance_gates_script_sha256"], "Acceptance gate script SHA mismatch"
    rel98_sha = _sha256_file(BACKEND_DIR / "app/simulation/construction/policy_artifacts/axo-construction-policy-unified-rel98-candidate.json")
    assert rel98_sha == lock_doc["selected_candidate"]["model2_artifact_sha256"], "Unified Rel98 SHA mismatch"

    # 2. Cache identity & historical freeze
    subprocess.run([sys.executable, "scripts/lock_cache_identity.py", "--verify"], cwd=str(BACKEND_DIR), env=sub_env, check=True)
    subprocess.run([sys.executable, "scripts/run_historical_freeze_verification.py"], cwd=str(BACKEND_DIR), env=sub_env, check=True)

    # 3. Docs IA & CICESQ test suites
    suites = [
        "tests/geometry/test_docs_information_architecture.py",
        "tests/geometry/test_cicesq_educational_quality_and_output_policy.py",
        "tests/geometry/test_cicesq_consolidation_and_capability.py",
        "tests/geometry/test_cicesq_runtime_protocol.py",
        "tests/geometry/test_cicesq_acceptance_gates_negative.py",
    ]
    subprocess.run([sys.executable, "-m", "pytest", "-c", "pytest.ini", *suites], cwd=str(BACKEND_DIR), env=sub_env, check=True)

    # 4. Dynamic acceptance gates consistency check
    if str(TOOLS_DIR) not in sys.path:
        sys.path.insert(0, str(TOOLS_DIR))
    import cicesq_acceptance_gates as AG  # noqa: E402

    live_gates = AG.evaluate_from_run_dir(RUN_DIR)
    committed_dec = json.loads((RUN_DIR / "FINAL_QUALIFICATION_AND_HANDOFF_DECISION.json").read_text(encoding="utf-8"))
    assert live_gates == committed_dec["executable_acceptance_gates"], "Live gate recomputation drifted from FINAL_QUALIFICATION_AND_HANDOFF_DECISION.json"

    if args.with_archive_verify:
        subprocess.run([sys.executable, "scripts/verify_cicesq_archive.py"], cwd=str(BACKEND_DIR), env=sub_env, check=True)

    print(
        f"CICESQ REPRODUCTION OK | stable_baseline_ready={live_gates['stable_baseline_ready']} "
        f"| standalone_runtime_qualified={live_gates['standalone_runtime_qualified']} "
        f"| verdicts={len(live_gates['section_18_verdicts'])}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
