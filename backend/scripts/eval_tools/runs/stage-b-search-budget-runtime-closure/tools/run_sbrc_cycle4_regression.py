# -*- coding: utf-8 -*-
"""SBRC Cycle 4 — clean-tree historical freeze (11/11), cache identity verify, targeted SBRC/CICESQ/docs suites and the full
development geometry sweep with exactly the 11 Candidate-166 deselections. Emits AUTOMATED_GEOMETRY_AND_FULL_REGRESSION_VALIDATION.json.
"""
from __future__ import annotations

from datetime import datetime, timezone
import importlib.util
import os
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import sbrc_common as C  # noqa: E402

OUT = C.RUN_DIR / "AUTOMATED_GEOMETRY_AND_FULL_REGRESSION_VALIDATION.json"
TARGETED = [
    "tests/geometry/test_docs_information_architecture.py",
    "tests/geometry/test_sbrc_stage_b_controller.py",
    "tests/geometry/test_sbrc_acceptance_gates_negative.py",
    "tests/geometry/test_cicesq_educational_quality_and_output_policy.py",
    "tests/geometry/test_cicesq_consolidation_and_capability.py",
    "tests/geometry/test_cicesq_runtime_protocol.py",
    "tests/geometry/test_cicesq_acceptance_gates_negative.py",
]
BASELINE_CICESQ = {"passed": 13960, "skipped": 6, "deselected": 14, "xfailed": 13}


def _cicesq_reg():
    spec = importlib.util.spec_from_file_location("cicesq_reg", (Path(__file__).resolve().parents[6] / "backend/scripts/eval_tools/runs/construction-intelligence-consolidation-educational-simulation-qualification/tools/run_cicesq_cycle4_regression.py"))
    m = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(m)
    return m


def main() -> int:
    R = _cicesq_reg()
    env = dict(os.environ)
    for k in ("PYTHONDONTWRITEBYTECODE", "AXO_DYNAMIC_CONSTRUCTION_MODE"):
        env.pop(k, None)
    env.update({"ALLOW_LIVE_AI": "0", "ALGOSIM_DISABLE_DOTENV": "1", "GEMINI_API_KEY": ""})
    rc, out, _ = R._run(["git", "status", "--short", "backend/app", "frontend"], cwd=C.REPO_ROOT, env=env)
    assert rc == 0 and not out.strip(), f"dirty product tree: {out}"
    rc_hf, out_hf, dt_hf = R._run([sys.executable, "scripts/run_historical_freeze_verification.py"], cwd=C.BACKEND_DIR, env=env)
    print(f"[1/4] historical freeze rc={rc_hf} {dt_hf}s :: {out_hf.splitlines()[-1] if out_hf else ''}", flush=True)
    rc_ci, out_ci, dt_ci = R._run([sys.executable, "scripts/lock_cache_identity.py", "--verify"], cwd=C.BACKEND_DIR, env=env)
    print(f"[2/4] cache identity rc={rc_ci} {dt_ci}s :: {out_ci[-200:]}", flush=True)
    rc_tg, out_tg, dt_tg = R._run([sys.executable, "-m", "pytest", "-c", "pytest.ini", "-q", "-p", "no:cacheprovider", *TARGETED], cwd=C.BACKEND_DIR, env=env)
    tg = R._parse_pytest_summary(out_tg)
    print(f"[3/4] targeted rc={rc_tg} {dt_tg}s :: {tg['summary_line']}", flush=True)
    cmd = [sys.executable, "-m", "pytest", "-c", "pytest.ini", "-q", "-p", "no:cacheprovider", "tests/geometry"]
    for n in R.CANDIDATE_166_DESELECT_11:
        cmd += ["--deselect", n]
    rc_sw, out_sw, dt_sw = R._run(cmd, cwd=C.BACKEND_DIR, env=env)
    sw = R._parse_pytest_summary(out_sw)
    print(f"[4/4] full sweep rc={rc_sw} {dt_sw}s :: {sw['summary_line']}", flush=True)
    failures = [ln.strip() for ln in out_sw.splitlines() if ln.startswith(("FAILED", "ERROR"))]
    head = subprocess.run(["git", "rev-parse", "HEAD"], cwd=str(C.REPO_ROOT), capture_output=True, text=True, check=True).stdout.strip()
    hf_ok = rc_hf == 0 and "all_passed=True" in out_hf
    doc = {
        "schema_version": "sbrc-automated-geometry-and-full-regression-validation/1",
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "commit_sha": head,
        "environment": {"PYTHONDONTWRITEBYTECODE": "cleared", "AXO_DYNAMIC_CONSTRUCTION_MODE": "cleared", "ALLOW_LIVE_AI": "0"},
        "product_working_tree_clean": True,
        "historical_freeze": {"passed": 11 if hf_ok else None, "total": 11, "all_passed": hf_ok, "exit_code": rc_hf, "duration_s": dt_hf,
                              "tail": [ln for ln in out_hf.splitlines()[-3:] if not any(t in ln for t in C.FORBIDDEN_PATH_TOKENS)]},
        "cache_identity": {"verified": rc_ci == 0 and "166" in out_ci, "exit_code": rc_ci, "duration_s": dt_ci},
        "targeted_suites": {"suites": TARGETED, "passed_all": rc_tg == 0 and tg["failed"] == 0 and tg["errors"] == 0, "exit_code": rc_tg, "duration_s": dt_tg, **tg},
        "full_sweep": {"command": "pytest -c pytest.ini -q tests/geometry + exactly the 11 Candidate-166 deselections", "deselected_nodes": R.CANDIDATE_166_DESELECT_11,
                       "deselections_exactly_candidate166": len(R.CANDIDATE_166_DESELECT_11) == 11, "exit_code": rc_sw, "duration_s": dt_sw, **sw,
                       "failures": failures[:50], "cicesq_baseline_for_reference": BASELINE_CICESQ},
    }
    doc["verdict"] = "FULL_DEVELOPMENT_GEOMETRY_REGRESSION_PASS" if (rc_sw == 0 and sw["failed"] == 0 and sw["errors"] == 0 and hf_ok and doc["cache_identity"]["verified"] and doc["targeted_suites"]["passed_all"]) else "REGRESSION_FAILED"
    C.write_json(OUT, doc)
    print(f"REGRESSION verdict={doc['verdict']}", flush=True)
    return 0 if doc["verdict"].endswith("PASS") else 1


if __name__ == "__main__":
    raise SystemExit(main())
