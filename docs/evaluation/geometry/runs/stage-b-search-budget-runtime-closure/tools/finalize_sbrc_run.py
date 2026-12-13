# -*- coding: utf-8 -*-
"""SBRC — finalize the run directory: run.json, __pycache__ removal, machine-path scan, SHA256SUMS.txt (excluding itself)."""
from __future__ import annotations

from datetime import datetime, timezone
import json
import shutil
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import sbrc_common as C  # noqa: E402

R = C.RUN_DIR
DELIVERABLES = [
    "FINAL_MASTER_REPORT.md", "BASELINE_AND_OWNERSHIP_RECEIPT.json", "CICESQ_EVIDENCE_RECONCILIATION.json", "STAGE_B_ROOT_CAUSE_DIAGNOSIS.json",
    "ADAPTIVE_CONTINUATION_SEARCH_REPORT.md", "MODEL2_STAGE_B_COORDINATION_ABLATION.json", "CONSTRUCTION_STRATEGY_PRESERVATION_REPORT.json",
    "MATCHED_WINDOWS_LINUX_RUNTIME_QUALIFICATION.json", "FRESH_CONTINUATION_QUALIFICATION.json", "EDUCATIONAL_SIMULATION_AND_OUTPUT_POLICY_REGRESSION.json",
    "AUTOMATED_GEOMETRY_AND_FULL_REGRESSION_VALIDATION.json", "SS2_STABLE_CANDIDATE_MANIFEST.json", "SS2_COORDINATED_INTEGRATION_HANDOFF.md",
    "FINAL_QUALIFICATION_AND_HANDOFF_DECISION.json", "run.json",
    "manifests/SBRC_CANDIDATE_LOCK.json", "manifests/FRESH_CONTINUATION_CORPUS_MANIFEST.json", "inputs/fresh_continuation_corpus.json",
    "preregistered/SBRC_PROTOCOL.json", "preregistered/SBRC_PROTOCOL_AMENDMENT_1.json", "preregistered/SBRC_PROTOCOL_AMENDMENT_2.json", "preregistered/SBRC_RUNTIME_PROTOCOL.json",
    "raw/cycle0_stage_b_profile_185_mp3.json", "raw/cycle0_focus_case_deep_dive.json", "raw/cycle12_controller_ablation_summary.json", "raw/cycle12_controller_ablation_per_case.json",
    "raw/fresh_continuation_per_case.json", "raw/historical_correctness_pass.json", "raw/runtime_linux_4c4g.json", "raw/runtime_windows.json",
    "traces/fresh_stage_ab_traces.json", "traces/fresh_internal_exact_traces.json", "traces/fresh_student_facing_traces_no_answers.json",
    "tools/reproduce_sbrc.py", "tools/sbrc_acceptance_gates.py",
]


def git(*a: str) -> str:
    return subprocess.run(["git", *a], cwd=str(C.REPO_ROOT), capture_output=True, text=True, check=True).stdout.strip()


def main() -> int:
    for p in list(R.rglob("__pycache__")):
        shutil.rmtree(p, ignore_errors=True)
    dec = json.loads((R / "FINAL_QUALIFICATION_AND_HANDOFF_DECISION.json").read_text(encoding="utf-8"))
    lock = json.loads((R / "manifests/SBRC_CANDIDATE_LOCK.json").read_text(encoding="utf-8"))
    commits = [ln for ln in git("log", "--format=%H %s", "75c119da8ce0715f7ed32ec55688a88c76203af7..HEAD").splitlines()]
    deliverables = list(DELIVERABLES)
    if (R / "ARCHIVE_CLEAN_ROOM_RECEIPT.json").is_file():
        deliverables.append("ARCHIVE_CLEAN_ROOM_RECEIPT.json")
    run = {
        "schema_version": "evaluation-run/1", "run_id": "stage-b-search-budget-runtime-closure",
        "campaign": "Stage-B Search Budget & Runtime Closure (SBRC)", "session": "Session 2 - Geometry & Model 2 Development",
        "branch": "feat/geometry-model2-development", "previous_campaign": "construction-intelligence-consolidation-educational-simulation-qualification",
        "previous_handoff_commit": "75c119da8ce0715f7ed32ec55688a88c76203af7", "locked_source_commit": lock["source_commit_sha"],
        "commits_in_campaign_before_finalize": commits,
        "finalized_at_utc": datetime.now(timezone.utc).isoformat(),
        "stop_state": "SESSION2_STAGE_B_SEARCH_BUDGET_AND_RUNTIME_CLOSURE_REVIEW",
        "verdicts": dec["verdicts"], "flags": dec["flags"],
        "deliverables": deliverables,
        "evidence_index_registration": "not registered in docs/EVIDENCE_INDEX.md (SS2 standalone; catalog pinned by docs IA tests) - same policy as CICESQ",
        "llm_calls": 0, "allow_live_ai": "0",
    }
    C.write_json(R / "run.json", run)
    missing = [d for d in deliverables if not (R / d).is_file()]
    assert not missing, f"missing deliverables: {missing}"
    leaks = []
    scan = [p for p in R.rglob("*") if p.is_file()] + [C.REPO_ROOT / "backend/scripts/verify_sbrc_archive.py", C.REPO_ROOT / "backend/tests/geometry/test_sbrc_acceptance_gates_negative.py", C.REPO_ROOT / "backend/tests/geometry/test_sbrc_stage_b_controller.py"]
    for p in scan:
        if p.name == "SHA256SUMS.txt":
            continue
        txt = p.read_text(encoding="utf-8", errors="replace")
        leaks += [f"{p.name}:{t}" for t in C.FORBIDDEN_PATH_TOKENS if t in txt]
    assert not leaks, f"machine path tokens: {leaks}"
    lines = [f"{C.sha256_file(p)}  {p.relative_to(R).as_posix()}" for p in sorted(R.rglob("*")) if p.is_file() and p.name != "SHA256SUMS.txt"]
    (R / "SHA256SUMS.txt").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"FINALIZED | files={len(lines)} verdicts={len(dec['verdicts'])}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
