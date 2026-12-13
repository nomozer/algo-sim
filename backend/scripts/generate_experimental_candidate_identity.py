"""Generate EXPERIMENTAL_CANDIDATE_IDENTITY.json without mutating EVALUATION_CANDIDATE.json.

Verifies historical Candidate 166 integrity, asserts simulation & frozen artifacts
remain untouched relative to Candidate 166 commit, and records the active
experimental development fingerprint for Session 1 Model 1 work (Phase 4+).
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import subprocess
import sys
import tempfile
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[2]
BACKEND = ROOT / "backend"
if str(BACKEND) not in sys.path:
    sys.path.insert(0, str(BACKEND))

from app.ai.local_slm_runtime import (  # noqa: E402
    ACTIVE_MODEL_STATE_FILENAME,
    SS1_DEV_CONFIG_DEFAULT_PATH,
    compute_model1_semantic_fingerprint,
    effective_model1_semantic_config,
    load_ss1_dev_runtime_config,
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
    / "model1-capability-closure-reliability-coordinated-integration"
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
    v10r_spec = resolve_local_slm_model_spec("v10r")
    v7_spec = resolve_local_slm_model_spec("qwen3-0.6b-axo-v7-q4_k_m")
    state_path = resolve_local_slm_cache_dir() / ACTIVE_MODEL_STATE_FILENAME
    active_state_raw = None
    active_state_sha256 = None
    if state_path.is_file():
        active_state_raw = read_active_local_slm_model_key()
        active_state_sha256 = hashlib.sha256(state_path.read_bytes()).hexdigest()
    dev_preset = load_ss1_dev_runtime_config()

    return {
        "schema": "axo-experimental-candidate-identity/2",
        "generated_at_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "status": "DEVELOPMENT_PENDING_COORDINATED_FREEZE",
        "coordinated_freeze_note": (
            "Coordinated release freeze is intentionally deferred until Owner Review "
            "after Phase 4 evaluation and SS1/SS2 integration coordination; frozen EVALUATION_CANDIDATE.json (Candidate 166) remains preserved."
        ),
        "cache_version": live["cache_version"],
        "spec_version_ir": live["spec_version_ir"],
        "head_commit": live["commit"],
        "head_commit_short": live["commit_ngan"],
        "phase3_baseline_commit": "eddee88bdc4b2c96c8a0561d2cdab9b37349c644",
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
        "configuration_layers": {
            "repository_code_default": {"model_key": "qwen3-0.6b-q4_k_m", "runtime_profile": "b2"},
            "shared_active_model_pointer": {
                "active_model_key": active_state_raw,
                "active_model_json_sha256": active_state_sha256,
                "untouched": True,
            },
            "ss1_development_runtime_configuration": {
                "config_file": str(SS1_DEV_CONFIG_DEFAULT_PATH.relative_to(ROOT)).replace("\\", "/"),
                "preset": dev_preset.get("preset_name"),
                "model_key": dev_preset.get("model_key"),
                "runtime_profile": dev_preset.get("runtime_profile"),
                "wire_format": dev_preset.get("wire_format"),
            },
            "selected_experimental_configuration": effective_model1_semantic_config(force_rehash=True),
            "future_integrated_production_default": "PENDING_OWNER_REVIEW_AND_SS1_SS2_INTEGRATION",
        },
        "boundary_preservation_checks": {
            "evaluation_candidate_untouched_vs_head": bool(hist.get("provenance_matches_head")),
            "backend_simulation_untouched_vs_c166": (len(sim_diffs) == 0 and len(sim_untracked) == 0),
            "frontend_untouched_vs_c166": (len(frontend_diffs) == 0),
            "active_model_key": active_state_raw,
            "active_model_json_sha256": active_state_sha256,
            "axov10r_sha256": v10r_spec.sha256,
            "axov9_sha256": v9_spec.sha256,
            "axov7_sha256": v7_spec.sha256,
        },
        "semantic_environment": {
            "semantic_environment_hash": semantic_environment_hash(),
            "model1_semantic_fingerprint": compute_model1_semantic_fingerprint(force_recompute=True),
            "effective_model1_semantic_config": effective_model1_semantic_config(force_rehash=True),
            "components": semantic_environment_fingerprint(),
        },
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--dry-run", action="store_true", help="build payload without writing output file")
    mode.add_argument("--write", action="store_true", help="atomically write experimental identity JSON")
    parser.add_argument("--output", type=Path, default=DEFAULT_OUT_PATH, help="target output path")
    args = parser.parse_args(argv)

    payload = build_experimental_identity()
    b = payload["boundary_preservation_checks"]
    if args.write:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        tmp_path: Path | None = None
        try:
            with tempfile.NamedTemporaryFile(
                mode="w",
                encoding="utf-8",
                newline="\n",
                dir=args.output.parent,
                prefix=f".{args.output.name}.",
                suffix=".tmp",
                delete=False,
            ) as handle:
                tmp_path = Path(handle.name)
                handle.write(json.dumps(payload, indent=2, ensure_ascii=False) + "\n")
                handle.flush()
                os.fsync(handle.fileno())
            os.replace(tmp_path, args.output)
        except Exception:
            if tmp_path is not None:
                tmp_path.unlink(missing_ok=True)
            raise
    prefix = "[EXP CANDIDATE DRY-RUN]" if args.dry_run else "[EXP CANDIDATE]"
    print(
        f"{prefix} status={payload['status']} c166={payload['historical_candidate_166']['verdict']} "
        f"sim_untouched={b['backend_simulation_untouched_vs_c166']} "
        f"eval_cand_untouched={b['evaluation_candidate_untouched_vs_head']} "
        f"changed_files={len(payload['current_working_measured_system']['changed_paths_vs_c166'])}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
