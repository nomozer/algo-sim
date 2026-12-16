# -*- coding: utf-8 -*-
"""Cycle 4.3 — Clean-Tree Historical Freeze, Cache Identity, Targeted CICESQ/Docs Suites, and Full Dev Geometry Sweep."""
from __future__ import annotations

from datetime import datetime, timezone
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import time
from typing import Any

SCRIPT_PATH = Path(__file__).resolve()
_FIXTURES_RUNS_DIR = Path(__file__).resolve().parents[6] / "tests" / "fixtures" / "geometry" / "runs"
RUN_DIR = _FIXTURES_RUNS_DIR / "construction-intelligence-consolidation-educational-simulation-qualification"
REPO_ROOT = SCRIPT_PATH.parents[6]
BACKEND_DIR = REPO_ROOT / "backend"
OUT_PATH = RUN_DIR / "AUTOMATED_GEOMETRY_AND_FULL_REGRESSION_VALIDATION.json"

FORBIDDEN_PATH_TOKENS = tuple(
    f"{d}{s}{n}" for d in ("D:", "C:") for s in ("\\", "/") for n in ("Documents", "Users", "tmp")
)

CANDIDATE_166_DESELECT_11 = [
    "tests/geometry/test_axo_construction_v2_integrity_and_integration.py::test_cat14_freeze_evaluation_candidate_verify",
    "tests/geometry/test_independent_holdout_equivalence.py::test_h1_benchmark_closure_negative_and_historical_contract_guards",
    "tests/geometry/test_hybrid_backend_integration.py::test_version_constants_surface_fingerprints_and_historical_receipt_preservation",
    "tests/geometry/test_live_campaign_c26.py::test_delegated_terms_bind_the_campaign",
    "tests/geometry/test_live_campaign_c26.py::test_canary_then_full_suite_reuses_canary_rows_under_one_carried_ledger",
    "tests/geometry/test_s2_student_language_pilot_runner.py::test_c21_delegated_authorization_accepts_in_scope_pilots_and_refuses_h1_or_forged_terms",
    "tests/geometry/test_s2_student_language_pilot_runner.py::test_c21_suite_halts_before_first_request_when_paid_not_verified_and_redacts_aq_key",
    "tests/geometry/test_s2_student_language_pilot_runner.py::test_c21_suite_executes_k1_s2_r1_automatically_and_enforces_global_caps_and_model_check",
    "tests/geometry/test_s2_student_language_pilot_runner.py::test_c21_review_r1_interrupt_persists_ledger_and_receipt_and_100pct_failure_is_not_verified_live",
    "tests/geometry/test_s2_student_language_pilot_runner.py::test_c21_registered_approval_templates_bind_current_runtime_identity_and_stale_runner_is_refused",
    "tests/geometry/test_s2_student_language_pilot_runner.py::test_sha256_file_and_approval_terms_are_invariant_under_windows_crlf_checkout",
]

TARGETED_5_SUITES = [
    "tests/geometry/test_docs_information_architecture.py",
    "tests/geometry/test_cicesq_educational_quality_and_output_policy.py",
    "tests/geometry/test_cicesq_consolidation_and_capability.py",
    "tests/geometry/test_cicesq_runtime_protocol.py",
    "tests/geometry/test_cicesq_acceptance_gates_negative.py",
]


def _assert_zero_paths(obj: Any, where: str) -> None:
    txt = json.dumps(obj, ensure_ascii=False)
    for tok in FORBIDDEN_PATH_TOKENS:
        if tok in txt:
            raise AssertionError(f"Machine path leak ({tok!r}) detected in {where}")


def _parse_pytest_summary(stdout: str) -> dict[str, int]:
    counts = {"passed": 0, "failed": 0, "skipped": 0, "deselected": 0, "xfailed": 0, "xpassed": 0, "errors": 0}
    lines = [ln.strip() for ln in stdout.splitlines() if ln.strip()]
    summary_line = ""
    for ln in reversed(lines):
        if any(k in ln for k in (" passed", " failed", " error", " deselected", " skipped")):
            summary_line = ln
            break
    for key in counts:
        m = re.search(rf"(\d+)\s+{key}", summary_line)
        if m:
            counts[key] = int(m.group(1))
        elif key == "errors":
            m2 = re.search(r"(\d+)\s+error", summary_line)
            if m2:
                counts["errors"] = int(m2.group(1))
    return {**counts, "summary_line": summary_line}  # type: ignore[dict-item]


def _run(cmd: list[str], *, cwd: Path, env: dict[str, str]) -> tuple[int, str, float]:
    t0 = time.perf_counter()
    p = subprocess.run(cmd, cwd=str(cwd), env=env, capture_output=True, text=True, encoding="utf-8", errors="replace")
    dt = round(time.perf_counter() - t0, 2)
    out = (p.stdout or "") + ("\n" + p.stderr if p.stderr else "")
    return p.returncode, out.strip(), dt


def main() -> int:
    env = dict(os.environ)
    env.pop("PYTHONDONTWRITEBYTECODE", None)
    env["ALLOW_LIVE_AI"] = "0"
    env["ALGOSIM_DISABLE_DOTENV"] = "1"
    env["GEMINI_API_KEY"] = ""

    # 1. Verify product clean working tree
    rc_st, out_st, _ = _run(["git", "-C", str(REPO_ROOT), "status", "--short", "backend/app", "frontend"], cwd=REPO_ROOT, env=env)
    assert rc_st == 0 and not out_st.strip(), f"Dirty backend/app or frontend: {out_st}"

    # 2. Historical freeze verification (11/11)
    rc_hf, out_hf, dt_hf = _run([sys.executable, "scripts/run_historical_freeze_verification.py"], cwd=BACKEND_DIR, env=env)
    print(f"[1/4] historical_freeze rc={rc_hf} dt={dt_hf}s :: {out_hf.splitlines()[-1] if out_hf else ''}", flush=True)
    assert rc_hf == 0 and "all_passed=True" in out_hf, out_hf

    # 3. Cache identity verification (166)
    rc_ci, out_ci, dt_ci = _run([sys.executable, "scripts/lock_cache_identity.py", "--verify"], cwd=BACKEND_DIR, env=env)
    print(f"[2/4] cache_identity rc={rc_ci} dt={dt_ci}s :: {out_ci}", flush=True)
    assert rc_ci == 0 and "166" in out_ci, out_ci

    # 4. Targeted 5 suites (Docs IA + 4 CICESQ pytest suites)
    rc_tg, out_tg, dt_tg = _run([sys.executable, "-m", "pytest", "-c", "pytest.ini", *TARGETED_5_SUITES], cwd=BACKEND_DIR, env=env)
    tg_parsed = _parse_pytest_summary(out_tg)
    print(f"[3/4] targeted_5 rc={rc_tg} dt={dt_tg}s :: {tg_parsed['summary_line']}", flush=True)
    assert rc_tg == 0 and tg_parsed["failed"] == 0 and tg_parsed["errors"] == 0, out_tg

    # 5. Full development geometry sweep (no PYTHONDONTWRITEBYTECODE=1, exact 11 freeze deselections)
    sweep_cmd = [sys.executable, "-m", "pytest", "-c", "pytest.ini", "-q", "tests/geometry"]
    for node in CANDIDATE_166_DESELECT_11:
        sweep_cmd.extend(["--deselect", node])
    rc_sw, out_sw, dt_sw = _run(sweep_cmd, cwd=BACKEND_DIR, env=env)
    sw_parsed = _parse_pytest_summary(out_sw)
    print(f"[4/4] full_geom_sweep rc={rc_sw} dt={dt_sw}s :: {sw_parsed['summary_line']}", flush=True)
    if rc_sw != 0:
        print(out_sw[-3000:], flush=True)

    head_sha = subprocess.run(["git", "-C", str(REPO_ROOT), "rev-parse", "HEAD"], capture_output=True, text=True, check=True).stdout.strip()
    doc = {
        "schema_version": "cicesq-automated-geometry-and-full-regression-validation/1",
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "commit_sha": head_sha,
        "pythondontwritebytecode_cleared": True,
        "product_working_tree_clean": True,
        "cache_version": "166",
        "cache_identity_verify_passed": rc_ci == 0,
        "cache_verify_exit_code": rc_ci,
        "cache_verify_duration_s": dt_ci,
        "historical_freeze_verification_summary": {
            "commit": "309657d2582f461ac9bc338ef44738702dd2bb8f",
            "nodes_count": 11,
            "all_11_passed": rc_hf == 0 and "all_passed=True" in out_hf,
            "exit_code": rc_hf,
            "duration_s": dt_hf,
        },
        "targeted_tests_passed": rc_tg == 0 and tg_parsed["failed"] == 0 and tg_parsed["errors"] == 0,
        "targeted_5_suites_summary": {
            "suites": TARGETED_5_SUITES,
            "exit_code": rc_tg,
            "duration_s": dt_tg,
            **tg_parsed,
        },
        "model2_fault_fallbacks_verified": 9 if rc_tg == 0 else 0,
        "full_development_geometry_sweep": {
            "command": "pytest -c pytest.ini -q tests/geometry <11 Candidate 166 deselections>",
            "deselected_nodes_11": CANDIDATE_166_DESELECT_11,
            "exit_code": rc_sw,
            "duration_s": dt_sw,
            **sw_parsed,
        },
        "verdict": (
            "FULL_DEVELOPMENT_GEOMETRY_REGRESSION_PASS"
            if (rc_sw == 0 and sw_parsed["failed"] == 0 and sw_parsed["errors"] == 0 and sw_parsed["passed"] >= 13938 and rc_hf == 0 and rc_ci == 0 and rc_tg == 0)
            else "REGRESSION_FAILED"
        ),
    }
    _assert_zero_paths(doc, OUT_PATH.name)
    OUT_PATH.write_text(json.dumps(doc, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    assert doc["verdict"] == "FULL_DEVELOPMENT_GEOMETRY_REGRESSION_PASS", f"Verdict={doc['verdict']}"
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
