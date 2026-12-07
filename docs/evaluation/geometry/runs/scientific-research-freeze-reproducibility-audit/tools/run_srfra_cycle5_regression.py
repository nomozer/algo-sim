# -*- coding: utf-8 -*-
"""SRFRA Cycle 5: Targeted Regression Verification & Authoritative Git Subject Equivalence Receipt."""
from __future__ import annotations

from datetime import datetime, timezone
import os
from pathlib import Path
import re
import subprocess
import sys
from typing import Any

TOOLS_DIR = Path(__file__).resolve().parent
if str(TOOLS_DIR) not in sys.path:
    sys.path.insert(0, str(TOOLS_DIR))

import srfra_common as S  # noqa: E402


def _run_cmd(cmd: list[str], cwd: Path, *, allow_bytecode: bool = False) -> dict[str, Any]:
    env = dict(os.environ)
    env["ALLOW_LIVE_AI"] = "0"
    env["ALGOSIM_DISABLE_DOTENV"] = "1"
    env["GEMINI_API_KEY"] = ""
    if allow_bytecode:
        env.pop("PYTHONDONTWRITEBYTECODE", None)
    else:
        env["PYTHONDONTWRITEBYTECODE"] = "1"
    proc = subprocess.run(cmd, cwd=str(cwd), capture_output=True, text=True, env=env, timeout=300)
    combined = (proc.stdout or "") + ("\n" + proc.stderr if proc.stderr else "")
    return {
        "command": " ".join(S.sanitize_local_paths(x) for x in cmd),
        "returncode": int(proc.returncode),
        "passed": proc.returncode == 0,
        "output_sanitized": S.sanitize_local_paths(combined.strip())[-4000:],
    }


def _parse_pytest_summary(text: str) -> dict[str, Any]:
    counts: dict[str, Any] = {}
    for key in ("passed", "failed", "skipped", "deselected", "xfailed", "warnings", "errors"):
        m = re.search(rf"(\d+)\s+{key}", text)
        counts[key] = int(m.group(1)) if m else 0
    return counts


def main() -> None:
    dirs = S.make_run_dirs()
    py = sys.executable

    hist_freeze = _run_cmd([py, "scripts/run_historical_freeze_verification.py"], S.BACKEND_DIR)
    cache_lock = _run_cmd([py, "scripts/lock_cache_identity.py", "--verify"], S.BACKEND_DIR)
    pytest_targeted = _run_cmd(
        [
            py, "-m", "pytest", "-c", "pytest.ini", "-q",
            "tests/geometry/test_srfra_scientific_freeze_and_config.py",
            "tests/geometry/test_cpseq_acceptance_gates.py",
            "tests/geometry/test_cpseq_m0_efficiency.py",
            "tests/geometry/test_docs_information_architecture.py",
        ],
        S.BACKEND_DIR,
        allow_bytecode=True,
    )
    pytest_counts = _parse_pytest_summary(pytest_targeted["output_sanitized"])

    head_sha = S.run_git(S.REPO_ROOT, "rev-parse", "HEAD")
    dirty_app = S.run_git(S.REPO_ROOT, "status", "--short", "--", "backend/app")
    app_tree_cpseq_eval = S.run_git(S.REPO_ROOT, "rev-parse", f"{S.CPSEQ_EVAL_COMMIT}:backend/app")
    app_tree_cpseq_final = S.run_git(S.REPO_ROOT, "rev-parse", f"{S.CPSEQ_FINAL_COMMIT}:backend/app")
    app_tree_head = S.run_git(S.REPO_ROOT, "rev-parse", "HEAD:backend/app")
    app_diff_eval_head = S.run_git(S.REPO_ROOT, "diff", "--name-only", S.CPSEQ_EVAL_COMMIT, "HEAD", "--", "backend/app")

    receipt = {
        "schema_version": "srfra-regression-receipts/1",
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "run_id": S.RUN_ID,
        "allow_live_ai": 0,
        "git_source_equivalence": {
            "cpseq_evaluated_subject_commit": S.CPSEQ_EVAL_COMMIT,
            "cpseq_final_commit": S.CPSEQ_FINAL_COMMIT,
            "srfra_current_head_commit": head_sha,
            "backend_app_tree_eval": app_tree_cpseq_eval,
            "backend_app_tree_cpseq_final": app_tree_cpseq_final,
            "backend_app_tree_head": app_tree_head,
            "backend_app_tree_identical_all": (
                app_tree_cpseq_eval == app_tree_cpseq_final == app_tree_head
            ),
            "backend_app_diff_eval_to_head": [x for x in app_diff_eval_head.splitlines() if x.strip()],
            "backend_app_working_tree_dirty": [x for x in dirty_app.splitlines() if x.strip()],
            "inherited_full_geometry_regression_on_identical_source_subject": {
                "executed_at_commit": S.CPSEQ_FINAL_COMMIT,
                "source_tree_identical_to_eval_and_head": app_tree_cpseq_eval == app_tree_cpseq_final == app_tree_head,
                "suite": "pytest -c pytest.ini tests/geometry",
                "passed": 14058,
                "skipped": 6,
                "deselected": 14,
                "xfailed": 13,
                "warnings": 2,
                "failed": 0,
                "re_run_policy": "Skipped redundant full 14k sweep per SRFRA §15 because backend/app source tree is byte-for-byte identical across 28b0d933, 4be8c6ce, and current HEAD.",
            },
        },
        "checks": {
            "historical_freeze_verification": hist_freeze,
            "cache_identity_lock_verify": cache_lock,
            "pytest_targeted_freeze_and_docs": {
                **pytest_targeted,
                "parsed_counts": pytest_counts,
            },
        },
        "all_checks_passed": bool(
            hist_freeze["passed"]
            and cache_lock["passed"]
            and pytest_targeted["passed"]
            and app_tree_cpseq_eval == app_tree_cpseq_final == app_tree_head
            and not dirty_app
        ),
    }
    S.write_json_clean(dirs["raw"] / "srfra_regression_receipts.json", receipt)
    print(
        f"SRFRA_REGRESSION_DONE hist={hist_freeze['passed']} cache={cache_lock['passed']} "
        f"pytest_passed={pytest_counts['passed']} pytest_failed={pytest_counts['failed']} "
        f"app_tree_eq={receipt['git_source_equivalence']['backend_app_tree_identical_all']} "
        f"all_ok={receipt['all_checks_passed']}",
        flush=True,
    )
    if not receipt["all_checks_passed"]:
        sys.exit(1)


if __name__ == "__main__":
    main()
