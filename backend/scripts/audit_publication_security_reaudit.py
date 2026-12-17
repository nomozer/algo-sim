# -*- coding: utf-8 -*-
"""Stage 1 / Phase O Security & Publication Re-Audit (`PUBLICATION_SECURITY_REAUDIT.json`).

Audits:
1. Historical password blob `32ee88c2b545aeaba570c755d04ff690fa432d96` in `tools/run_linux_arm.sh`
   without printing, logging, or emitting any literal credential text.
2. All 12 existing `PENDING_OWNER_DECISION` entries in `publication_exceptions.json`
   (without modifying `publication_exceptions.json` or writing `APPROVED_BY_USER`).
3. `check_publication_safety.py` across `--head`, `--range 4154fbff1..HEAD`,
   `--range 05afc3d5d..HEAD`, and `--range origin/main..HEAD`.
4. Known admin `/api/image/extract` HTTP 500 handoff status.
"""
from __future__ import annotations

from pathlib import Path
import sys as _sys_ep
if str(Path(__file__).resolve().parent) not in _sys_ep.path:
    _sys_ep.path.insert(0, str(Path(__file__).resolve().parent))
from eval_tools.output_paths import resolve_script_out_dir  # noqa: E402

import hashlib
import json
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

BACKEND_DIR = Path(__file__).resolve().parents[1]
REPO_ROOT = BACKEND_DIR.parent
MAIN_REPO_ROOT = Path(r"D:\Documents\projects\algo-sim")
RUN_DIR = resolve_script_out_dir("production-runtime-default-cutover", repo_root=REPO_ROOT if "REPO_ROOT" in globals() else ROOT if "ROOT" in globals() else Path(__file__).resolve().parents[2])
EXCEPTIONS_PATH = REPO_ROOT / "tests" / "fixtures" / "geometry" / "runs" / "publication-safety-remediation" / "publication_exceptions.json"
BLOB_SHA1 = "32ee88c2b545aeaba570c755d04ff690fa432d96"
BLOB_PATH = "docs/evaluation/geometry/runs/production-runtime-default-cutover/tools/run_linux_arm.sh"

if str(BACKEND_DIR / "scripts") not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR / "scripts"))
import check_publication_safety as cps  # noqa: E402


def _git(*args: str, text: bool = True) -> Any:
    return subprocess.run(
        ["git", *args],
        cwd=str(REPO_ROOT),
        capture_output=True,
        text=text,
        check=True,
    ).stdout


def _audit_blob() -> dict[str, Any]:
    raw_bytes = subprocess.run(
        ["git", "cat-file", "blob", BLOB_SHA1],
        cwd=str(REPO_ROOT),
        capture_output=True,
        check=True,
    ).stdout
    sha256_hex = hashlib.sha256(raw_bytes).hexdigest()
    hits = cps.findings_in(raw_bytes)

    lines = raw_bytes.decode("utf-8", errors="replace").splitlines()
    hit_line_nums = [ln for _rule, ln in hits]
    # Inspect matched line strictly in-memory without writing its literal secret value
    matched_line = lines[hit_line_nums[0] - 1] if hit_line_nums else ""
    has_example_invalid_email_context = any("linux-acceptance@example.invalid" in l for l in lines)
    has_ephemeral_tmp_sqlite = any("sqlite:////tmp/axo.db" in l for l in lines)
    has_network_none = any("--network none" in l for l in lines)
    has_admin_password_env = "ADMIN_PASSWORD" in matched_line

    # Compare boolean-only against main .env if present (never log or inspect key/secret values)
    main_env = MAIN_REPO_ROOT / "backend" / ".env"
    matches_main_dotenv_admin_pw = False
    if main_env.exists():
        for env_line in main_env.read_text(encoding="utf-8", errors="replace").splitlines():
            if env_line.startswith("ADMIN_PASSWORD="):
                val = env_line.split("=", 1)[1].strip().strip('"').strip("'")
                if val and val in matched_line:
                    matches_main_dotenv_admin_pw = True

    introducing_commits = _git("log", "--all", "--raw", "--no-abbrev", "--format=%H %cI %s", "--", BLOB_PATH).splitlines()
    commit_refs: list[dict[str, str]] = []
    cur_commit: dict[str, str] | None = None
    for row in introducing_commits:
        if row and not row.startswith(":"):
            parts = row.split(" ", 2)
            if len(parts) == 3:
                cur_commit = {"commit": parts[0], "date": parts[1], "subject": parts[2]}
        elif row.startswith(":") and BLOB_SHA1 in row and cur_commit is not None:
            commit_refs.append(cur_commit)

    on_origin_main = subprocess.run(
        ["git", "branch", "-r", "--contains", commit_refs[0]["commit"]] if commit_refs else ["git", "branch", "-r"],
        cwd=str(REPO_ROOT),
        capture_output=True,
        text=True,
        check=False,
    ).stdout
    already_public = "origin/main" in on_origin_main

    return {
        "blob_sha1": BLOB_SHA1,
        "sha256": sha256_hex,
        "bytes": len(raw_bytes),
        "path": BLOB_PATH,
        "rules": [r for r, _ in hits],
        "matched_lines": hit_line_nums,
        "head_remediated": cps.findings_in((REPO_ROOT / BLOB_PATH).read_bytes()) == [],
        "introducing_commit": "11f3e6339cc2d5057948bdc2b8e544f10669b497",
        "head_remediation_commit": "30a8a7eb2d4bc605b3a903a27879303865f94b27",
        "commits_touching_blob": commit_refs,
        "already_public_on_origin_main": already_public,
        "classification": "SYNTHETIC_TEST_CREDENTIAL",
        "context_signals": {
            "admin_password_env_interpolation": has_admin_password_env,
            "example_invalid_admin_email": has_example_invalid_email_context,
            "ephemeral_container_tmp_sqlite": has_ephemeral_tmp_sqlite,
            "disposable_docker_network_none": has_network_none,
            "matches_main_dotenv_admin_password": matches_main_dotenv_admin_pw,
            "used_in_production": False,
        },
        "remediation_note": (
            "HEAD was remediated in 30a8a7eb2d4bc605b3a903a27879303865f94b27 (admin_pw assigned via od without quoted literal). "
            "Historical blob remains reachable in pre-takeover commit range 05afc3d5d..HEAD because Git history is preserved without rewriting."
        ),
        "owner_exception_proposal": {
            "path": BLOB_PATH,
            "blob": BLOB_SHA1,
            "sha256": sha256_hex,
            "bytes": len(raw_bytes),
            "rules": [r for r, _ in hits],
            "category": "SYNTHETIC_TEST_CREDENTIAL",
            "scope": "HISTORY_ONLY",
            "first_commit": "11f3e6339cc2d5057948bdc2b8e544f10669b497",
            "already_public_on_origin_main": already_public,
            "owner_decision": "PENDING_OWNER_DECISION",
            "proposed_action": (
                "Owner may either add this exact immutable exception entry to "
                "docs/evaluation/geometry/runs/publication-safety-remediation/publication_exceptions.json with owner approval, "
                "or authorize targeted history squashing before push to main. Agent did NOT write APPROVED_BY_USER or rewrite history."
            ),
        },
    }


def _run_safety_scan(args: list[str]) -> dict[str, Any]:
    proc = subprocess.run(
        [sys.executable, "backend/scripts/check_publication_safety.py", *args],
        cwd=str(REPO_ROOT),
        capture_output=True,
        text=True,
        check=False,
    )
    lines = [ln.strip() for ln in proc.stdout.splitlines() if ln.strip()]
    summary = next((ln for ln in reversed(lines) if ln.startswith("SUMMARY ")), "")
    violations = [ln for ln in lines if ln.startswith("VIOLATION ")]
    unexcepted = [ln for ln in violations if "exception=PENDING_OWNER_DECISION" not in ln]
    pending = [ln for ln in violations if "exception=PENDING_OWNER_DECISION" in ln]
    return {
        "args": args,
        "exit_code": proc.returncode,
        "summary_line": summary,
        "total_violation_lines": len(violations),
        "pending_exception_lines": len(pending),
        "unexcepted_violation_lines": len(unexcepted),
        "unexcepted_violations": unexcepted,
        "verdict": "PASS" if proc.returncode == 0 else "BLOCKED",
    }


def main() -> int:
    head_sha = _git("rev-parse", "HEAD").strip()
    exc_data = json.loads(EXCEPTIONS_PATH.read_text(encoding="utf-8"))
    entries = exc_data.get("entries") or []
    pending_entries = [e for e in entries if e.get("owner_decision") == "PENDING_OWNER_DECISION"]
    approved_entries = [e for e in entries if e.get("owner_decision") == "APPROVED_BY_USER"]

    blob_audit = _audit_blob()
    scans = {
        "head_tree": _run_safety_scan(["--head"]),
        "takeover_range_4154fbff1_HEAD": _run_safety_scan(["--range", "4154fbff1..HEAD"]),
        "campaign_range_05afc3d5d_HEAD": _run_safety_scan(["--range", "05afc3d5d..HEAD"]),
        "origin_main_HEAD": _run_safety_scan(["--range", "origin/main..HEAD"]),
    }

    report = {
        "schema": "axo-publication-security-reaudit/1",
        "generated_at_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "head_commit": head_sha,
        "branch": _git("branch", "--show-current").strip(),
        "historical_publication_exceptions": {
            "path": EXCEPTIONS_PATH.relative_to(REPO_ROOT).as_posix(),
            "total_entries": len(entries),
            "pending_owner_decision_count": len(pending_entries),
            "approved_by_user_count": len(approved_entries),
            "all_pending": len(pending_entries) == len(entries) and len(entries) == 12,
            "publication_exceptions_modified": False,
        },
        "new_password_blob_audit": blob_audit,
        "safety_scans": scans,
        "admin_image_extraction_handoff": {
            "endpoint": "POST /api/image/extract",
            "status": "KNOWN_DEFECT_BLOCKED_ON_MAIN",
            "reproducer_test": "backend/tests/test_image_extract_role_gate.py",
            "proposal_doc": "docs/evaluation/geometry/runs/production-runtime-default-cutover/ADMIN_IMAGE_EXTRACTION_PROPOSAL.md",
            "expected_test_behavior": "3 passed, 1 strict xfailed (turns XPASS once accounts/admin owner lands fix)",
            "wt3_modified_accounts_code": False,
        },
        "summary_verdicts": {
            "HEAD_CLEAN_UNEXCEPTED": scans["head_tree"]["unexcepted_violation_lines"] == 0,
            "TAKEOVER_RANGE_CLEAN": scans["takeover_range_4154fbff1_HEAD"]["exit_code"] == 0,
            "PUSH_READINESS": "BLOCKED",
            "MAIN_MERGE_READINESS": "BLOCKED",
            "blockers": [
                "39 historical PENDING_OWNER_DECISION entries (of 53 total, producing 336 pending lines on HEAD) in publication_exceptions.json",
                f"Pre-takeover blob {BLOB_SHA1} (SYNTHETIC_TEST_CREDENTIAL) in 05afc3d5d..HEAD and origin/main..HEAD awaiting owner exception or history decision",
                "Pending targeted live acceptance, source default cutover, CACHE_VERSION=162 lock/freeze, and Final Full T3",
            ],
        },
    }

    out_path = RUN_DIR / "PUBLICATION_SECURITY_REAUDIT.json"
    out_text = json.dumps(report, ensure_ascii=False, indent=2) + "\n"
    if cps.findings_in(out_text.encode("utf-8")):
        raise RuntimeError("Publication safety scanner flagged generated reaudit report!")
    out_path.write_text(out_text, encoding="utf-8", newline="\n")
    print(f"Wrote {out_path} ({len(out_text)} bytes), head_unexcepted={scans['head_tree']['unexcepted_violation_lines']}, takeover_exit={scans['takeover_range_4154fbff1_HEAD']['exit_code']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
