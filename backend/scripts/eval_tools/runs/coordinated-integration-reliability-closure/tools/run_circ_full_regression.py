# -*- coding: utf-8 -*-
"""Run single authoritative CIRC full development geometry regression sweep."""
from __future__ import annotations

import json
import pathlib
from pathlib import Path
import re
import subprocess
import sys
import time
from datetime import datetime, timezone
from typing import Any

REPO_ROOT = pathlib.Path(__file__).resolve().parents[6]
RUN_DIR = REPO_ROOT / "tests" / "fixtures" / "geometry" / "runs" / "coordinated-integration-reliability-closure"
TOOLS_DIR = (Path(__file__).resolve().parents[6] / "backend/scripts/eval_tools/runs/coordinated-integration-reliability-closure/tools")
CICESQ_TOOLS = REPO_ROOT / "backend" / "scripts" / "eval_tools" / "runs" / "construction-intelligence-consolidation-educational-simulation-qualification" / "tools"

sys.path.insert(0, str(REPO_ROOT / "backend"))
sys.path.insert(0, str(TOOLS_DIR))
sys.path.insert(0, str(CICESQ_TOOLS))

import circ_common as C  # noqa: E402
from run_cicesq_cycle4_regression import CANDIDATE_166_DESELECT_11  # noqa: E402

TARGETED_TESTS = [
    "tests/geometry/test_docs_information_architecture.py",
    "tests/geometry/test_sbrc_stage_b_controller.py",
    "tests/geometry/test_sbrc_acceptance_gates_negative.py",
    "tests/geometry/test_cicesq_runtime_protocol.py",
    "tests/geometry/test_cicesq_consolidation_and_capability.py",
    "tests/geometry/test_cicesq_educational_quality_and_output_policy.py",
    "tests/geometry/test_cicesq_acceptance_gates_negative.py",
    "tests/geometry/test_circ_line_relation_domain.py",
    "tests/geometry/test_circ_policy_call_budget.py",
    "tests/geometry/test_circ_ss1_compatibility_hooks.py",
    "tests/geometry/test_circ_cow_state_invariance.py",
    "tests/geometry/test_circ_acceptance_gates.py",
]


def _run(cmd: list[str], cwd: pathlib.Path) -> tuple[int, str, float]:
    t0 = time.perf_counter()
    proc = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True, encoding="utf-8", errors="replace")
    dt = round(time.perf_counter() - t0, 3)
    out = (proc.stdout or "") + ("\n" + proc.stderr if proc.stderr else "")
    return proc.returncode, out.strip(), dt


def _parse_pytest_summary(out: str) -> dict[str, int]:
    counts = {"passed": 0, "failed": 0, "errors": 0, "skipped": 0, "xfailed": 0, "xpassed": 0, "deselected": 0}
    tail = "\n".join(out.splitlines()[-12:])
    for key in counts:
        m = re.search(rf"(\d+)\s+{key}", tail)
        if m:
            counts[key] = int(m.group(1))
        elif key == "errors":
            m_err = re.search(r"(\d+)\s+error", tail)
            if m_err:
                counts[key] = int(m_err.group(1))
    return counts


def main() -> int:
    py = sys.executable
    backend_dir = REPO_ROOT / "backend"

    # Verify locked code & clean product tree.
    dirty_product = subprocess.check_output(
        ["git", "status", "--porcelain", "--", "backend/app", "backend/cache_identity.lock.json"],
        cwd=REPO_ROOT,
        text=True,
    ).strip()
    assert dirty_product == "", f"Product files are dirty before regression: {dirty_product}"

    lock_doc = json.loads((RUN_DIR / "manifests" / "CIRC_CANDIDATE_LOCK.json").read_text(encoding="utf-8"))
    for rel, expected_sha in lock_doc["locked_file_sha256"].items():
        actual = C.sha256_file(REPO_ROOT / rel)
        assert actual == expected_sha, f"Locked file hash mismatch on {rel}"

    # 1. Historical freeze 11/11
    rc_hf, out_hf, dt_hf = _run([py, "scripts/run_historical_freeze_verification.py"], backend_dir)
    hf_total = 11
    m_all = re.search(r"all_passed=(True|False)", out_hf)
    m_cnt = re.search(r"(\d+)\s+passed", out_hf)
    if m_cnt:
        hf_passed = int(m_cnt.group(1))
    elif m_all and m_all.group(1) == "True" and rc_hf == 0:
        hf_passed = 11
    else:
        hf_passed = out_hf.count("PASS")
    hf_ok = rc_hf == 0 and hf_total == 11 and hf_passed == 11
    print(f"[regression] historical_freeze rc={rc_hf} passed={hf_passed}/{hf_total} ({dt_hf}s)", flush=True)

    # 2. Cache identity lock verification
    rc_ci, out_ci, dt_ci = _run([py, "scripts/lock_cache_identity.py", "--verify"], backend_dir)
    ci_ok = rc_ci == 0
    print(f"[regression] lock_cache_identity rc={rc_ci} ({dt_ci}s)", flush=True)

    # 3. Targeted suites
    rc_ts, out_ts, dt_ts = _run(
        [py, "-m", "pytest", "-c", "pytest.ini", "-q", "-p", "no:cacheprovider", *TARGETED_TESTS],
        backend_dir,
    )
    ts_counts = _parse_pytest_summary(out_ts)
    ts_ok = rc_ts == 0 and ts_counts["failed"] == 0 and ts_counts["errors"] == 0 and ts_counts["passed"] > 0
    print(f"[regression] targeted_suites rc={rc_ts} counts={ts_counts} ({dt_ts}s)", flush=True)

    # 4. Full tests/geometry sweep with exact Candidate-166 11 deselections
    deselect_args: list[str] = []
    for node in CANDIDATE_166_DESELECT_11:
        deselect_args.extend(["--deselect", node])
    rc_sw, out_sw, dt_sw = _run(
        [py, "-m", "pytest", "-c", "pytest.ini", "-q", "-p", "no:cacheprovider", "tests/geometry", *deselect_args],
        backend_dir,
    )
    sw_counts = _parse_pytest_summary(out_sw)
    sw_ok = (
        rc_sw == 0
        and sw_counts["failed"] == 0
        and sw_counts["errors"] == 0
        and sw_counts["passed"] > 0
        and sw_counts["deselected"] == 14
        and len(CANDIDATE_166_DESELECT_11) == 11
    )
    print(f"[regression] full_sweep rc={rc_sw} counts={sw_counts} ({dt_sw}s)", flush=True)

    all_pass = hf_ok and ci_ok and ts_ok and sw_ok
    head = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=REPO_ROOT, text=True).strip()
    doc: dict[str, Any] = {
        "schema": "circ-automated-geometry-and-full-regression-validation/1",
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "locked_source_commit": lock_doc["locked_source_commit"],
        "regression_run_commit": head,
        "historical_freeze": {
            "command": "python scripts/run_historical_freeze_verification.py",
            "exit_code": rc_hf,
            "duration_s": dt_hf,
            "passed": hf_passed,
            "total": hf_total,
            "all_passed": hf_ok,
            "tail": [ln for ln in out_hf.splitlines() if ln.strip()][-5:],
        },
        "cache_identity": {
            "command": "python scripts/lock_cache_identity.py --verify",
            "exit_code": rc_ci,
            "duration_s": dt_ci,
            "verified": ci_ok,
        },
        "targeted_suites": {
            "files": TARGETED_TESTS,
            "exit_code": rc_ts,
            "duration_s": dt_ts,
            "passed_all": ts_ok,
            **ts_counts,
        },
        "full_sweep": {
            "command": "pytest -c pytest.ini -q -p no:cacheprovider tests/geometry + 11 Candidate-166 deselections",
            "deselected_nodes": CANDIDATE_166_DESELECT_11,
            "deselections_exactly_candidate166": len(CANDIDATE_166_DESELECT_11) == 11,
            "exit_code": rc_sw,
            "duration_s": dt_sw,
            **sw_counts,
            "failure_tail": [] if sw_ok else out_sw.splitlines()[-40:],
        },
        "verdict": "FULL_DEVELOPMENT_GEOMETRY_REGRESSION_PASS" if all_pass else "REGRESSION_FAILED",
        "all_checks_pass": all_pass,
    }
    C.assert_zero_paths(doc, "AUTOMATED_GEOMETRY_AND_FULL_REGRESSION_VALIDATION")
    out_path = RUN_DIR / "AUTOMATED_GEOMETRY_AND_FULL_REGRESSION_VALIDATION.json"
    C.write_json(out_path, doc)
    print(f"VERDICT: {doc['verdict']} -> {out_path}", flush=True)
    return 0 if all_pass else 1


if __name__ == "__main__":
    raise SystemExit(main())
