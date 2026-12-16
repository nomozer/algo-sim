# -*- coding: utf-8 -*-
"""CPSEQ Cycle 5 Regression Verification Runner.

Runs historical freeze (11/11), cache identity (166), targeted CPSEQ/CSISV/docs IA tests,
and full tests/geometry sweep (CANDIDATE_166_DESELECT_11), saving raw/regression_receipts.json.
"""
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

import cpseq_common as C  # noqa: E402

CICESQ_TOOLS = (Path(__file__).resolve().parents[6] / "backend/scripts/eval_tools/runs/construction-intelligence-consolidation-educational-simulation-qualification/tools")
if str(CICESQ_TOOLS) not in sys.path:
    sys.path.insert(0, str(CICESQ_TOOLS))
import run_cicesq_cycle4_regression as C4  # noqa: E402


def _sanitize_text(txt: str) -> str:
    txt = txt.replace(str(C.REPO_ROOT), "<REPO_ROOT>").replace(str(C.REPO_ROOT).replace("\\", "/"), "<REPO_ROOT>")
    for tok in C.FORBIDDEN_PATH_TOKENS:
        txt = txt.replace(tok, "<LOCAL_PATH>/")
    return txt


def _run_cmd(cmd: list[str], *, cwd: Path, env: dict[str, str], label: str) -> dict[str, Any]:
    p = subprocess.run(cmd, cwd=str(cwd), env=env, capture_output=True, text=True, encoding="utf-8", errors="replace")
    raw_out = ((p.stdout or "") + ("\n" + p.stderr if p.stderr else "")).strip()
    clean_out = _sanitize_text(raw_out)
    lines = clean_out.splitlines()
    return {
        "label": label,
        "command": " ".join(cmd[1:]) if len(cmd) > 1 else "python",
        "rc": p.returncode,
        "summary_tail": lines[-10:] if lines else [],
        "output_head": lines[:15] if lines else [],
    }


def main() -> None:
    dirs = C.make_run_dirs()
    env = dict(os.environ)
    env["ALLOW_LIVE_AI"] = "0"
    env["ALGOSIM_DISABLE_DOTENV"] = "1"
    env["GEMINI_API_KEY"] = ""
    env.pop("PYTHONDONTWRITEBYTECODE", None)

    hf = _run_cmd([sys.executable, "scripts/run_historical_freeze_verification.py"], cwd=C.BACKEND_DIR, env=env, label="historical_freeze_11")
    print(f"[1/4] historical_freeze rc={hf['rc']} tail={hf['summary_tail'][-1] if hf['summary_tail'] else ''}", flush=True)
    assert hf["rc"] == 0 and any("all_passed=True" in ln for ln in hf["summary_tail"]), hf

    ci = _run_cmd([sys.executable, "scripts/lock_cache_identity.py", "--verify"], cwd=C.BACKEND_DIR, env=env, label="cache_identity_166")
    print(f"[2/4] cache_identity rc={ci['rc']} tail={ci['summary_tail'][-1] if ci['summary_tail'] else ''}", flush=True)
    assert ci["rc"] == 0 and any("166" in ln for ln in ci["summary_tail"]), ci

    targeted_cmd = [
        sys.executable, "-m", "pytest", "-c", "pytest.ini", "-q",
        "tests/geometry/test_docs_information_architecture.py",
        "tests/geometry/test_cpseq_m0_efficiency.py",
        "tests/geometry/test_cpseq_acceptance_gates.py",
        "tests/geometry/test_csisv_m0_strategy_and_equivalence.py",
        "tests/geometry/test_csisv_acceptance_gates.py",
    ]
    tg = _run_cmd(targeted_cmd, cwd=C.BACKEND_DIR, env=env, label="targeted_cpseq_csisv_docs_ia")
    tg_parsed = C4._parse_pytest_summary("\n".join(tg["summary_tail"]))
    tg["parsed_summary"] = tg_parsed
    print(f"[3/4] targeted rc={tg['rc']} summary={tg_parsed.get('summary_line')}", flush=True)
    assert tg["rc"] == 0 and tg_parsed.get("failed", 1) == 0 and tg_parsed.get("errors", 1) == 0, tg

    sweep_cmd = [sys.executable, "-m", "pytest", "-c", "pytest.ini", "-q", "tests/geometry"]
    for node in C4.CANDIDATE_166_DESELECT_11:
        sweep_cmd.extend(["--deselect", node])
    sw = _run_cmd(sweep_cmd, cwd=C.BACKEND_DIR, env=env, label="full_tests_geometry_candidate166_deselect11")
    sw_parsed = C4._parse_pytest_summary("\n".join(sw["summary_tail"]))
    sw["parsed_summary"] = sw_parsed
    sw["deselected_nodes"] = list(C4.CANDIDATE_166_DESELECT_11)
    print(f"[4/4] full_geom_sweep rc={sw['rc']} summary={sw_parsed.get('summary_line')}", flush=True)
    assert sw["rc"] == 0 and sw_parsed.get("failed", 1) == 0 and sw_parsed.get("errors", 1) == 0, sw

    doc = {
        "schema_version": "cpseq-regression-receipts/1",
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "historical_freeze": hf,
        "cache_identity": ci,
        "targeted_tests": tg,
        "full_geometry_sweep": sw,
        "all_regression_gates_passed": True,
    }
    C.write_json_clean(dirs["raw"] / "regression_receipts.json", doc)
    print("CYCLE5_REGRESSION_COMPLETE all_passed=True", flush=True)


if __name__ == "__main__":
    main()
