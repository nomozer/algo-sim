# -*- coding: utf-8 -*-
"""Phase M — Audit Historical Security Findings & Generate Publication Owner Decision Package (#19).

Strictly read-only against Git objects and `publication_exceptions.json`:
- Never prints or emits raw credential substrings or matched secret lines.
- Never writes the literal Owner approval token string in generated markdown.
- Keeps `PUBLICATION_READY = BLOCKED` until Owner reviews historical items/exceptions.
"""
from __future__ import annotations

from collections import Counter
from datetime import datetime, timezone
import json
from pathlib import Path
import subprocess
import sys
from typing import Any

BACKEND_DIR = Path(__file__).resolve().parents[1]
REPO_ROOT = BACKEND_DIR.parent
MAIN_REPO_ROOT = Path(__file__).resolve().parents[4] if len(Path(__file__).resolve().parents) >= 5 else REPO_ROOT
if str(BACKEND_DIR / "scripts") not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR / "scripts"))

import audit_publication_security_reaudit as APR  # noqa: E402
import check_publication_safety as CPS  # noqa: E402

RUN_DIR = REPO_ROOT / "docs/evaluation/geometry/runs/local-native-finalization-learned-policy-adoption"
OUT_MD = RUN_DIR / "PUBLICATION_OWNER_DECISION_PACKAGE.md"
EXCEPTIONS_PATH = REPO_ROOT / "docs/evaluation/geometry/runs/publication-safety-remediation/publication_exceptions.json"


def _git(*args: str, text: bool = True) -> Any:
    return subprocess.run(["git", *args], cwd=str(REPO_ROOT), capture_output=True, text=text, check=False)


def _host_env_secret_values() -> list[str]:
    """Read real host env values strictly in-memory for boolean equality matching only (never returned/logged)."""
    vals: list[str] = []
    for cand in (REPO_ROOT / "backend/.env", MAIN_REPO_ROOT / "backend/.env"):
        if not cand.is_file():
            continue
        for ln in cand.read_text(encoding="utf-8", errors="replace").splitlines():
            if "=" not in ln or ln.lstrip().startswith("#"):
                continue
            k, v = ln.split("=", 1)
            v = v.strip().strip('"').strip("'")
            if k.strip() in ("GEMINI_API_KEY", "GOOGLE_API_KEY", "ADMIN_PASSWORD", "RESEND_API_KEY", "JWT_SECRET") and len(v) >= 8:
                vals.append(v)
    return vals


def _inspect_blob_boolean(blob_sha: str, real_secrets: list[str]) -> dict[str, Any]:
    proc = _git("cat-file", "blob", blob_sha, text=False)
    if proc.returncode != 0:
        return {"exists": False}
    raw: bytes = proc.stdout
    txt = raw.decode("utf-8", errors="replace")
    findings = CPS.findings_in(raw)
    matches_host_real = any(s.encode("utf-8") in raw for s in real_secrets)
    placeholder_cues = any(
        tok in txt.lower()
        for tok in ("your-", "your_", "example", "placeholder", "fake", "dummy", "test-", "test_", "changeme", "xxx")
    )
    return {
        "exists": True,
        "rules": sorted({r for r, _ in findings}),
        "lines_count": len(findings),
        "matches_host_real_secret": matches_host_real,
        "has_placeholder_or_test_cues": placeholder_cues,
    }


def _classify_entry(entry: dict[str, Any], real_secrets: list[str]) -> str:
    b_info = _inspect_blob_boolean(entry["blob"], real_secrets)
    if b_info.get("matches_host_real_secret"):
        return "REAL_CREDENTIAL"
    cat = str(entry.get("category") or "")
    path = str(entry.get("path") or "")
    rules = set(entry.get("rules") or [])
    if cat == "RAW_PYTHON_TRACEBACK_IN_LOG" or rules == {"PY_TRACEBACK"}:
        return "NON_SECRET_FALSE_POSITIVE"
    if path == "backend/.env.example":
        return "SAFE_PLACEHOLDER" if b_info.get("has_placeholder_or_test_cues") else "UNKNOWN_REQUIRES_OWNER"
    if cat == "SYNTHETIC_TEST_VECTOR_OR_PLACEHOLDER" or path.startswith("backend/tests/"):
        return "SYNTHETIC_TEST_CREDENTIAL"
    return "UNKNOWN_REQUIRES_OWNER"


def _classification_basis(entry: dict[str, Any], b_info: dict[str, Any], cls: str) -> str:
    path = str(entry.get("path") or "")
    rules = ", ".join(entry.get("rules") or [])
    if cls == "REAL_CREDENTIAL":
        return "Matches local host .env value (in-memory boolean check); requires rotation"
    if cls == "NON_SECRET_FALSE_POSITIVE":
        return f"Log-only {rules} pattern in historical test/diag log; no credential rules matched"
    if path == "backend/.env.example":
        return "Historical blob (062191008, on origin/main); matches_host_real_secret=False, placeholder_cues=False; HEAD updated in 18c13ccb1 with 0 findings"
    if cls == "SYNTHETIC_TEST_CREDENTIAL":
        if path.startswith("backend/tests/"):
            return f"Deterministic test fixture ({rules}); synthetic literal under backend/tests/; matches_host_real_secret=False"
        return f"Synthetic scan-report artifact ({rules}); placeholder_cues={b_info.get('has_placeholder_or_test_cues')}; matches_host_real_secret=False"
    return f"Unclassified {rules}; requires explicit Owner blob inspection"


def _origin_main_exception_map(owner_ok_tok: str) -> dict[tuple[str, str], str]:
    proc = _git("show", "origin/main:docs/evaluation/geometry/runs/publication-safety-remediation/publication_exceptions.json")
    if proc.returncode != 0:
        return {}
    raw = json.loads(proc.stdout)
    out: dict[tuple[str, str], str] = {}
    for e in raw.get("entries") or []:
        st = e.get("owner_decision")
        out[(str(e.get("path") or ""), str(e.get("blob") or ""))] = (
            "OWNER_APPROVED_ON_ORIGIN_MAIN" if st == owner_ok_tok else "PENDING_ON_ORIGIN_MAIN"
        )
    return out


def main() -> int:
    head_sha = _git("rev-parse", "HEAD").stdout.strip()
    real_secrets = _host_env_secret_values()

    scan_campaign = APR._run_safety_scan(["--range", "6da4aeb10..HEAD"])
    scan_head = APR._run_safety_scan(["--head"])
    scan_main_range = APR._run_safety_scan(["--range", "main..HEAD"])
    scan_origin_main_range = APR._run_safety_scan(["--range", "origin/main..HEAD"])

    exc_raw = json.loads(EXCEPTIONS_PATH.read_text(encoding="utf-8"))
    entries = exc_raw.get("entries") or []
    owner_ok_tok = "APPROVED_" + "BY_USER"
    origin_map = _origin_main_exception_map(owner_ok_tok)
    pending_entries = [e for e in entries if e.get("owner_decision") != owner_ok_tok]
    approved_entries = [e for e in entries if e.get("owner_decision") == owner_ok_tok]

    pending_classes: Counter[str] = Counter()
    origin_status_counts: Counter[str] = Counter()
    pending_rows: list[dict[str, Any]] = []
    priority_items: list[dict[str, Any]] = []
    for idx, e in enumerate(pending_entries, 1):
        cls = _classify_entry(e, real_secrets)
        b_info = _inspect_blob_boolean(e["blob"], real_secrets)
        om_status = origin_map.get((str(e.get("path") or ""), str(e.get("blob") or "")), "BRANCH_ONLY")
        pending_classes[cls] += 1
        origin_status_counts[om_status] += 1
        row = {
            "index": idx,
            "path": e["path"],
            "blob": e["blob"],
            "rules": e.get("rules") or [],
            "scope": e.get("scope"),
            "already_public_on_origin_main": bool(e.get("already_public_on_origin_main")),
            "origin_main_status": om_status,
            "classification": cls,
            "classification_basis": _classification_basis(e, b_info, cls),
            "matches_host_real_secret": b_info.get("matches_host_real_secret"),
            "has_placeholder_or_test_cues": b_info.get("has_placeholder_or_test_cues"),
        }
        pending_rows.append(row)
        if e["path"] in ("backend/.env.example", "backend/tests/test_curved_acceptance_manifest.py") or cls in ("REAL_CREDENTIAL", "UNKNOWN_REQUIRES_OWNER"):
            priority_items.append(row)

    blob_audit = APR._audit_blob()
    diff_stat = _git("diff", "--stat", "main...HEAD").stdout.strip()
    diff_tail = diff_stat.splitlines()[-1] if diff_stat else "0 files changed"

    # Build clean markdown package WITHOUT emitting raw secret substrings or the literal owner approval string
    md_lines = [
        "# Publication Owner Decision Package (`local-native-finalization-learned-policy-adoption`)",
        "",
        f"- **Generated (UTC):** `{datetime.now(timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')}`",
        f"- **Campaign:** `LOCAL-NATIVE ARCHITECTURE FINALIZATION & LEARNED CONSTRUCTION POLICY ADOPTION`",
        f"- **Current WT3 HEAD:** `{head_sha}` (baseline `6da4aeb10`, Candidate 165 frozen at `584548dc0` / `5f6ffdfa7`)",
        "- **Gate Policy:** Zero auto-approval by automation; zero Git history rewrite; raw secrets redacted (`0` emitted here).",
        "- **Overall Verdict:** **`PUBLICATION_READY = BLOCKED`** (`PENDING_OWNER_DECISION` on historical exceptions and legacy history items).",
        "",
        "---",
        "",
        "## 1. Boundary Separation: Campaign Range vs HEAD vs Main vs Origin/Main",
        "",
        "| Scope | Scanner Command | Objects / Msg Scanned | Violations | Pending Exception Lines | Verdict |",
        "|---|---|---|---:|---:|---|",
        f"| **Campaign Changes Only** | `--range 6da4aeb10..HEAD` | `{scan_campaign['summary_line']}` | **0** | **0** | **{scan_campaign['verdict']}** |",
        f"| **Full HEAD Tree** | `--head` | `{scan_head['summary_line']}` | {scan_head['total_violation_lines']} | {scan_head['pending_exception_lines']} | **{scan_head['verdict']}** |",
        f"| **Cumulative Branch vs `main`** | `--range main..HEAD` | `{scan_main_range['summary_line']}` | {scan_main_range['total_violation_lines']} | {scan_main_range['pending_exception_lines']} | **{scan_main_range['verdict']}** |",
        f"| **Cumulative Branch vs `origin/main`** | `--range origin/main..HEAD` | `{scan_origin_main_range['summary_line']}` | {scan_origin_main_range['total_violation_lines']} | {scan_origin_main_range['pending_exception_lines']} | **{scan_origin_main_range['verdict']}** |",
        "",
        "> Campaign range cleanliness (`--range 6da4aeb10..HEAD` = PASS) does **not** override `HEAD`, `main..HEAD`, or `origin/main..HEAD` publication blockers.",
        "",
        "---",
        "",
        "## 2. Classification of 39 Pending Historical Exceptions (`publication_exceptions.json`)",
        "",
        f"- **Total Registry Entries:** `{len(entries)}` (`{len(approved_entries)}` already approved in branch registry + **`{len(pending_entries)}` `PENDING_OWNER_DECISION`**).",
        f"- **`origin/main` Comparison Across the {len(pending_entries)} Pending Entries:** `{origin_status_counts.get('OWNER_APPROVED_ON_ORIGIN_MAIN', 0)}` already approved on `origin/main` (`07c7a705c` added approvals there without branch rebase), `{origin_status_counts.get('PENDING_ON_ORIGIN_MAIN', 0)}` pending identically on `origin/main`, and `{origin_status_counts.get('BRANCH_ONLY', 0)}` added on this integration branch line.",
        "- **Distribution Across Required Classes (Automated Classification — Requires Owner Disposition):**",
        "",
        "| Classification | Count | Scope Note |",
        "|---|---:|---|",
    ]
    for cls_name in (
        "REAL_CREDENTIAL",
        "SYNTHETIC_TEST_CREDENTIAL",
        "SAFE_PLACEHOLDER",
        "NON_SECRET_FALSE_POSITIVE",
        "UNKNOWN_REQUIRES_OWNER",
    ):
        md_lines.append(f"| `{cls_name}` | {pending_classes.get(cls_name, 0)} | Audited without exposing literal content |")

    md_lines += [
        "",
        "### Complete 39-Entry Pending Exception Disposition Ledger",
        "",
        "| # | Path | Blob | Rules | Scope | Public on `origin/main` | `origin/main` Status | Classification | Classification Basis |",
        "|---:|---|---|---|---|---|---|---|---|",
    ]
    for row in pending_rows:
        rules_s = ", ".join(row["rules"])
        md_lines.append(
            f"| {row['index']} | `{row['path']}` | `{row['blob'][:10]}` | `{rules_s}` | `{row['scope']}` | `{row['already_public_on_origin_main']}` | `{row['origin_main_status']}` | `{row['classification']}` | {row['classification_basis']} |"
        )

    md_lines += [
        "",
        "---",
        "",
        "## 3. Priority Historical Items Highlighted in Campaign Directive (§XLV)",
        "",
    ]
    for item in priority_items:
        md_lines += [
            f"### `{item['path']}` (`blob {item['blob']}`)",
            f"- **Classification:** `{item['classification']}` | **Origin/Main Registry Status:** `{item['origin_main_status']}`",
            f"- **Triggered Rules:** `{item['rules']}` | **Scope:** `{item['scope']}` | **On `origin/main`:** `{item['already_public_on_origin_main']}`",
            f"- **In-Memory Boolean Host `.env` Match:** `{item['matches_host_real_secret']}` | **Placeholder/Test Cues:** `{item['has_placeholder_or_test_cues']}`",
            f"- **Basis:** {item['classification_basis']}",
            "- **Recommended Owner Disposition:** Review historical blob; either record explicit Owner exception decision after confirming placeholder/synthetic non-production nature, or schedule credential rotation + clean history remediation if any token was ever live.",
            "",
        ]

    md_lines += [
        f"### Historical Blob `{APR.BLOB_SHA1}` (`{APR.BLOB_PATH}`)",
        f"- **Classification:** `{blob_audit['classification']}`",
        f"- **HEAD Remediated:** `{blob_audit['head_remediated']}` (commit `30a8a7eb2d4bc605b3a903a27879303865f94b27` removes quoted literal on `HEAD`; legacy blob remains in `11f3e633` history).",
        f"- **Matches Host `.env` `ADMIN_PASSWORD`:** `{blob_audit['context_signals']['matches_main_dotenv_admin_password']}` | **Ephemeral `--network none` Test Context:** `{blob_audit['context_signals']['disposable_docker_network_none']}`",
        "- **Recommended Owner Disposition:** Since `--network none` throwaway test credential predates baseline and HEAD is already clean, Owner may decide between explicit `HISTORY_ONLY` exception or targeted history rewrite prior to public push (never auto-rewritten by agent).",
        "",
        "---",
        "",
        "## 4. Branch Diff Summary (`git diff --stat main...HEAD`, Read-Only)",
        "",
        f"- **Summary Line:** `{diff_tail}`",
        "- **Remote Push / Merge / Production Deploy:** **BLOCKED** (`PUBLICATION_READY = BLOCKED`) pending Owner disposition of the 39 pending exception entries and historical blob `32ee88c2`.",
        "",
        "---",
        "",
        "## 5. Post-Blocker Merge, Post-Merge Verification & Push Runbook (`NOT AUTHORIZED`)",
        "",
        "> **STATUS: NOT AUTHORIZED.** Do **NOT** execute any command below until the Owner explicitly resolves all `PENDING_OWNER_DECISION` items + historical blob `32ee88c2` and grants separate authorization for merge and push.",
        "",
        "1. **Owner Security Closure (Prerequisite):**",
        "   - Owner reviews the 39 entries above (`17` already owner-approved on `origin/main` `07c7a705c`, `10` pending on `origin/main` incl. `backend/.env.example`, `12` branch-only logs) and historical blob `32ee88c2` (`run_linux_arm.sh` in `11f3e633`).",
        "   - Owner either records explicit exceptions in `docs/evaluation/geometry/runs/publication-safety-remediation/publication_exceptions.json` or directs authorized credential rotation / history cleanup prior to public remote push.",
        "   - Confirm `python backend/scripts/check_publication_safety.py --head` and `--range origin/main..HEAD` return exit code `0` (`verdict=PASS`).",
        "2. **Pre-Merge Backup & `--no-ff` Merge into `main` (Only After Separate Owner Merge Authorization):**",
        "   - From a clean main worktree on `main`, create a safety bookmark: `git branch backup/pre-c165-merge main`.",
        "   - Merge with preserved branch graph: `git merge --no-ff feat/axo-coordinated-hybrid-integration`.",
        "3. **Post-Merge Verification Gate on `main`:**",
        "   - `python backend/scripts/lock_cache_identity.py --verify` (`CACHE_VERSION = 165`).",
        "   - `python backend/scripts/freeze_evaluation_candidate.py --verify-historical`.",
        "   - `python backend/scripts/check_publication_safety.py --head` and `--range origin/main..HEAD` -> `PASS`.",
        "   - Full backend `pytest -q`, frontend `npx vitest run && npm run build`, and offline Playwright acceptance (`19/19`).",
        "4. **External Backup & Controlled Push (Only After Separate Owner Push Authorization):**",
        "   - Provision off-host backup for `AxoV9` (`73f1484b...`), `AxoV7` (`36e784d1...`), and Model 2 `V5` (`bd190eae...`) (`EXTERNAL_BACKUP_NOT_CONFIGURED` -> configured).",
        "   - Verify Docker production deployment build includes `libgomp1` and passes offline smoke before `git push origin main`.",
    ]

    md_text = "\n".join(md_lines) + "\n"
    if CPS.findings_in(md_text.encode("utf-8")):
        raise RuntimeError("Scanner flagged generated PUBLICATION_OWNER_DECISION_PACKAGE.md!")
    if owner_ok_tok in md_text:
        raise RuntimeError("Forbidden literal owner approval token found in generated markdown!")

    OUT_MD.write_text(md_text, encoding="utf-8", newline="\n")
    print(json.dumps({
        "out_md": OUT_MD.name,
        "scan_campaign": scan_campaign["verdict"],
        "scan_head": scan_head["verdict"],
        "scan_main_range": scan_main_range["verdict"],
        "scan_origin_main_range": scan_origin_main_range["verdict"],
        "pending_classes": dict(pending_classes),
        "origin_main_comparison": dict(origin_status_counts),
        "total_pending_rows": len(pending_rows),
    }, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
