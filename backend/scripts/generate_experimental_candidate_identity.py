"""Generate EXPERIMENTAL_CANDIDATE_IDENTITY.json without mutating EVALUATION_CANDIDATE.json.

Verifies historical Candidate 166 integrity, asserts simulation & frozen artifacts
remain untouched relative to Candidate 166 commit, and records the active
development fingerprint for Phase 2 Model 1 work.
"""

from __future__ import annotations

import hashlib
import json
import os
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[2]
BACKEND = ROOT / "backend"
if str(BACKEND) not in sys.path:
    sys.path.insert(0, str(BACKEND))

from app.ai.local_slm_runtime import (  # noqa: E402
    ACTIVE_MODEL_STATE_FILENAME,
    compute_model1_semantic_fingerprint,
    effective_model1_semantic_config,
    read_active_local_slm_model_key,
    resolve_local_slm_cache_dir,
    resolve_local_slm_model_spec,
)
from app.runtime_identity import semantic_environment_fingerprint, semantic_environment_hash  # noqa: E402
from scripts.freeze_evaluation_candidate import (  # noqa: E402
    MEASURED_SYSTEM_PATHS,
    OUT as DEFAULT_CANDIDATE_PATH,
    build as build_candidate_snapshot,
    verify_historical_candidate,
)

DEFAULT_OUT_PATH = (
    ROOT
    / "docs"
    / "evaluation"
    / "geometry"
    / "runs"
    / "model1-generalization-corrective-runtime-optimization"
    / "EXPERIMENTAL_CANDIDATE_IDENTITY.json"
)


def _git_lines(*args: str) -> list[str]:
    proc = subprocess.run(
        ["git", *args],
        cwd=ROOT,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        check=False,
    )
    if proc.returncode != 0:
        return []
    return [line.strip() for line in proc.stdout.splitlines() if line.strip()]


def build_experimental_identity() -> dict[str, Any]:
    hist = verify_historical_candidate(DEFAULT_CANDIDATE_PATH)
    recorded_commit = str(hist.get("recorded_commit") or "")
    live = build_candidate_snapshot()

    changed_since_c166 = _git_lines("diff", "--name-only", recorded_commit, "--", *MEASURED_SYSTEM_PATHS)
    untracked_measured = [
        p
        for p in _git_lines("ls-files", "--others", "--exclude-standard", "--", *MEASURED_SYSTEM_PATHS)
    ]
    sim_diffs = _git_lines("diff", "--name-only", recorded_commit, "--", "backend/app/simulation")
    sim_untracked = _git_lines("ls-files", "--others", "--exclude-standard", "--", "backend/app/simulation")
    frontend_diffs = _git_lines("diff", "--name-only", recorded_commit, "--", "frontend")

    v9_spec = resolve_local_slm_model_spec("qwen3-0.6b-axo-v9-q4_k_m")
    v7_spec = resolve_local_slm_model_spec("qwen3-0.6b-axo-v7-q4_k_m")
    state_path = resolve_local_slm_cache_dir() / ACTIVE_MODEL_STATE_FILENAME
    active_state_raw = None
    if state_path.is_file():
        active_state_raw = read_active_local_slm_model_key()

    return {
        "schema": "axo-experimental-candidate-identity/1",
        "generated_at_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "status": "DEVELOPMENT_PENDING_COORDINATED_FREEZE",
        "coordinated_freeze_note": (
            "Coordinated release freeze is intentionally deferred until Owner Review "
            "after Phase 2 evaluation; frozen EVALUATION_CANDIDATE.json remains preserved."
        ),
        "cache_version": live["cache_version"],
        "spec_version_ir": live["spec_version_ir"],
        "head_commit": live["commit"],
        "head_commit_short": live["commit_ngan"],
        "historical_candidate_166": {
            "manifest_path": str(DEFAULT_CANDIDATE_PATH.relative_to(ROOT)).replace("\\", "/"),
            "verdict": hist.get("verdict"),
            "recorded_commit": recorded_commit,
            "product_commit_sha": hist.get("checks", {}).get("product_commit_sha"),
            "provenance_matches_head": hist.get("provenance_matches_head"),
            "expected_so_file": hist.get("expected_so_file"),
            "actual_historical_so_file": hist.get("actual_historical_so_file"),
            "expected_tree_hash": hist.get("expected_tree_hash"),
            "actual_historical_tree_hash": hist.get("actual_historical_tree_hash"),
            "scope_disclaimer": hist.get("scope_disclaimer"),
        },
        "current_working_measured_system": {
            "so_file": live["measured_system"]["so_file"],
            "tree_hash": live["measured_system"]["tree_hash"],
            "changed_paths_vs_c166": sorted(set(changed_since_c166 + untracked_measured)),
        },
        "boundary_preservation_checks": {
            "evaluation_candidate_untouched_vs_head": bool(hist.get("provenance_matches_head")),
            "backend_simulation_untouched_vs_c166": (len(sim_diffs) == 0 and len(sim_untracked) == 0),
            "frontend_untouched_vs_c166": (len(frontend_diffs) == 0),
            "active_model_key": active_state_raw,
            "axov9_sha256": v9_spec.sha256,
            "axov7_sha256": v7_spec.sha256,
        },
        "semantic_environment": {
            "semantic_environment_hash": semantic_environment_hash(),
            "model1_semantic_fingerprint": compute_model1_semantic_fingerprint(force_recompute=True),
            "effective_model1_semantic_config": effective_model1_semantic_config(),
            "components": semantic_environment_fingerprint(),
        },
    }


def main(argv: list[str] | None = None) -> int:
    out_path = Path(argv[0]) if argv else DEFAULT_OUT_PATH
    out_path.parent.mkdir(parents=True, exist_ok=True)
    payload = build_experimental_identity()
    out_path.write_text(json.dumps(payload, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    b = payload["boundary_preservation_checks"]
    print(
        f"[EXP CANDIDATE] status={payload['status']} c166={payload['historical_candidate_166']['verdict']} "
        f"sim_untouched={b['backend_simulation_untouched_vs_c166']} "
        f"eval_cand_untouched={b['evaluation_candidate_untouched_vs_head']} "
        f"changed_files={len(payload['current_working_measured_system']['changed_paths_vs_c166'])}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
