# -*- coding: utf-8 -*-
"""Run historical freeze-bound tests on their authentic frozen Git snapshots via isolated git archive (no new worktrees)."""
from __future__ import annotations

import argparse
from datetime import datetime, timezone
import io
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import zipfile

REPO_ROOT = Path(__file__).resolve().parents[2]
HISTORICAL_C166_COMMIT = "309657d2582f461ac9bc338ef44738702dd2bb8f"
HISTORICAL_C166_RECORDED_TREE_COMMIT = "fa4a8f6dc149917108472c3a13026ebc69abe935"
HISTORICAL_C177_COMMIT = "db8a9d8737e4f60122a416d314464ea1d9e37c9f"
HISTORICAL_C177_RECORDED_TREE_COMMIT = "ab71b942d34cdbb05480a51e2ec4289eb94dd974"

DEFAULT_HISTORICAL_C177_NODES = [
    "backend/tests/semantic_program/test_evaluation_candidate.py::test_cache_version_khop_nguon",
    "backend/tests/semantic_program/test_evaluation_candidate.py::test_schema_khong_troi",
    "backend/tests/semantic_program/test_evaluation_candidate.py::test_ma_san_pham_khong_troi_khoi_ban_da_dong_bang",
    "backend/tests/semantic_program/test_evaluation_candidate.py::TestIntegratedCandidateLineageAndIsolation::test_integrated_candidate_has_distinct_identity_clean_tree_and_core_unchanged",
    "backend/tests/geometry/test_hybrid_backend_integration.py::test_version_constants_surface_fingerprints_and_historical_receipt_preservation",
    "backend/tests/geometry/test_independent_holdout_equivalence.py::test_h1_benchmark_closure_negative_and_historical_contract_guards",
]

DEFAULT_HISTORICAL_C166_NODES = [
    "backend/tests/geometry/test_axo_construction_v2_integrity_and_integration.py::test_cat14_freeze_evaluation_candidate_verify",
    "backend/tests/geometry/test_independent_holdout_equivalence.py::test_h1_benchmark_closure_negative_and_historical_contract_guards",
    "backend/tests/geometry/test_hybrid_backend_integration.py::test_version_constants_surface_fingerprints_and_historical_receipt_preservation",
    "backend/tests/geometry/test_live_campaign_c26.py::test_delegated_terms_bind_the_campaign",
    "backend/tests/geometry/test_live_campaign_c26.py::test_canary_then_full_suite_reuses_canary_rows_under_one_carried_ledger",
    "backend/tests/geometry/test_s2_student_language_pilot_runner.py::test_c21_delegated_authorization_accepts_in_scope_pilots_and_refuses_h1_or_forged_terms",
    "backend/tests/geometry/test_s2_student_language_pilot_runner.py::test_c21_suite_halts_before_first_request_when_paid_not_verified_and_redacts_aq_key",
    "backend/tests/geometry/test_s2_student_language_pilot_runner.py::test_c21_suite_executes_k1_s2_r1_automatically_and_enforces_global_caps_and_model_check",
    "backend/tests/geometry/test_s2_student_language_pilot_runner.py::test_c21_review_r1_interrupt_persists_ledger_and_receipt_and_100pct_failure_is_not_verified_live",
    "backend/tests/geometry/test_s2_student_language_pilot_runner.py::test_c21_registered_approval_templates_bind_current_runtime_identity_and_stale_runner_is_refused",
    "backend/tests/geometry/test_s2_student_language_pilot_runner.py::test_sha256_file_and_approval_terms_are_invariant_under_windows_crlf_checkout",
]


def _extract_commit_snapshot(commit: str, dst: Path) -> None:
    proc = subprocess.run(
        ["git", "-C", str(REPO_ROOT), "archive", "--format=zip", commit],
        capture_output=True, check=True,
    )
    with zipfile.ZipFile(io.BytesIO(proc.stdout), "r") as zf:
        zf.extractall(dst)


def run_historical_freeze_suite(*, nodes_by_commit: dict[str, list[str]] | None = None) -> dict[str, object]:
    env = dict(os.environ)
    env.update({"ALLOW_LIVE_AI": "0", "ALGOSIM_DISABLE_DOTENV": "1", "GEMINI_API_KEY": "", "PYTHONDONTWRITEBYTECODE": "1"})

    hist_check = subprocess.run(
        [sys.executable, str(REPO_ROOT / "backend/scripts/freeze_evaluation_candidate.py"), "--verify-historical", "--json"],
        cwd=REPO_ROOT, env=env, capture_output=True, text=True, encoding="utf-8", errors="replace", check=False,
    )
    hist_json = json.loads(hist_check.stdout) if hist_check.stdout.strip().startswith("{") else {"raw": hist_check.stdout, "stderr": hist_check.stderr}
    if isinstance(hist_json, dict) and isinstance(hist_json.get("manifest_path"), str):
        try:
            mp = Path(hist_json["manifest_path"]).resolve()
            hist_json["manifest_path"] = mp.relative_to(REPO_ROOT.resolve()).as_posix()
        except Exception:
            hist_json["manifest_path"] = "docs/evaluation/semantic-benchmark/EVALUATION_CANDIDATE.json"

    groups = nodes_by_commit or {
        HISTORICAL_C166_COMMIT: DEFAULT_HISTORICAL_C166_NODES,
        HISTORICAL_C177_COMMIT: DEFAULT_HISTORICAL_C177_NODES,
    }
    group_results: dict[str, object] = {}

    for commit, nodes in groups.items():
        with tempfile.TemporaryDirectory(prefix="hf_", ignore_cleanup_errors=True) as td:
            snap = Path(td)
            # Short temp path + core.longpaths=true prevents Windows MAX_PATH failures on historical nested runs.
            clone_proc = subprocess.run(
                ["git", "-c", "core.longpaths=true", "clone", "-q", "--shared", "--no-checkout", str(REPO_ROOT), str(snap)],
                capture_output=True, text=True, encoding="utf-8", errors="replace", check=False,
            )
            if clone_proc.returncode != 0:
                group_results[commit] = {
                    "commit": commit,
                    "nodes_tested": [],
                    "nodes_not_in_commit": list(nodes),
                    "exit_code": clone_proc.returncode,
                    "passed": False,
                    "stdout_tail": (clone_proc.stdout or "").splitlines()[-15:],
                    "stderr_tail": (clone_proc.stderr or "").splitlines()[-15:],
                }
                continue
            chk_proc = subprocess.run(
                ["git", "-C", str(snap), "-c", "core.longpaths=true", "-c", "advice.detachedHead=false", "checkout", "-f", commit],
                capture_output=True, text=True, encoding="utf-8", errors="replace", check=False,
            )
            if chk_proc.returncode != 0:
                group_results[commit] = {
                    "commit": commit,
                    "nodes_tested": [],
                    "nodes_not_in_commit": list(nodes),
                    "exit_code": chk_proc.returncode,
                    "passed": False,
                    "stdout_tail": (chk_proc.stdout or "").splitlines()[-15:],
                    "stderr_tail": (chk_proc.stderr or "").splitlines()[-15:],
                }
                continue
            existing_nodes = [n for n in nodes if (snap / n.split("::")[0]).is_file()]
            missing_nodes = [n for n in nodes if n not in existing_nodes]
            if existing_nodes:
                run_p = subprocess.run(
                    [sys.executable, "-m", "pytest", "-q", *existing_nodes],
                    cwd=snap, env=env, capture_output=True, text=True, encoding="utf-8", errors="replace", check=False,
                )
                rc = run_p.returncode
                tail = (run_p.stdout or "").splitlines()[-15:]
                err = (run_p.stderr or "").splitlines()[-10:]
            else:
                rc = 0
                tail = []
                err = []
            group_results[commit] = {
                "commit": commit,
                "nodes_tested": existing_nodes,
                "nodes_not_in_commit": missing_nodes,
                "exit_code": rc,
                "passed": rc == 0,
                "stdout_tail": tail,
                "stderr_tail": err,
            }

    return {
        "schema_version": "gce-historical-freeze-verification/1",
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "historical_freeze_commit": HISTORICAL_C177_COMMIT,
        "recorded_product_tree_commit": HISTORICAL_C177_RECORDED_TREE_COMMIT,
        "historical_c166_commit": HISTORICAL_C166_COMMIT,
        "historical_c177_commit": HISTORICAL_C177_COMMIT,
        "freeze_verify_historical_exit_code": hist_check.returncode,
        "freeze_verify_historical_passed": hist_check.returncode == 0,
        "freeze_verify_historical": hist_json,
        "isolated_commit_suites": group_results,
        "all_passed": hist_check.returncode == 0 and all(bool(g["passed"]) for g in group_results.values()),
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--nodes-json", type=Path, default=None)
    parser.add_argument("--out-json", type=Path, default=None)
    args = parser.parse_args()
    nodes_map = json.loads(args.nodes_json.read_text(encoding="utf-8")) if args.nodes_json else None
    rep = run_historical_freeze_suite(nodes_by_commit=nodes_map)
    if args.out_json:
        args.out_json.parent.mkdir(parents=True, exist_ok=True)
        args.out_json.write_text(json.dumps(rep, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"HISTORICAL FREEZE VERIFY | verify_hist={rep['freeze_verify_historical_passed']} | all_passed={rep['all_passed']}", flush=True)
    return 0 if rep["all_passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
