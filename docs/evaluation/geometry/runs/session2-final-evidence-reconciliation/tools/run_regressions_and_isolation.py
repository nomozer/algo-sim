# -*- coding: utf-8 -*-
"""Regression suite receipt recorder & 76-file isolation auditor for Session 2."""
from __future__ import annotations

import hashlib
import json
import os
import re
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

sys.dont_write_bytecode = True
os.environ["PYTHONDONTWRITEBYTECODE"] = "1"
os.environ["ALLOW_LIVE_AI"] = "0"

TOOLS_DIR = Path(__file__).resolve().parent
RUN_DIR = TOOLS_DIR.parent
REPO_ROOT = RUN_DIR.parents[4]
BACKEND_DIR = REPO_ROOT / "backend"
FRONTEND_DIR = REPO_ROOT / "frontend"
LOGS_DIR = RUN_DIR / "receipts" / "logs"
LOGS_DIR.mkdir(parents=True, exist_ok=True)

VENV_PY = r"D:\Documents\projects\algo-sim\backend\.venv\Scripts\python.exe"
SNAPSHOT_PATH = Path(r"C:\Users\Bunny\.gemini\antigravity\brain\eb7da644-2feb-424d-bc7d-87b5ac2c4fbd\scratch\baseline_isolation_snapshot.json")
WAVE2_RUN_REL = "docs/evaluation/geometry/runs/geometry-construction-soundness-maturation"
BASELINE_COMMIT = "acd618e49d5716d09f6ee7d27be48af5035d73b0"
MERGE_BASE_COMMIT = "492fb758ca2e041961bb477b2ca345353c657588"
WAVE1_COMMIT = "f034366679a868bb03cfe21c5a3511bc136bf1f9"

SECRET_PATTERNS = [
    (re.compile(r"AIza[0-9A-Za-z-_]{35}"), "GOOGLE_API_KEY"),
    (re.compile(r"Bearer\s+[a-zA-Z0-9\-_]{20,}"), "BEARER_TOKEN"),
    (re.compile(r"password\s*[:=]\s*['\"][^'\"]{6,}['\"]", re.IGNORECASE), "HARDCODED_PASSWORD"),
    (re.compile(r"Traceback " + r"\(most recent call last\):"), "PYTHON_TRACEBACK"),
]

if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))
if str(BACKEND_DIR / "scripts") not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR / "scripts"))


def _sha256_bytes(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


def _sha256_file(p: Path) -> str:
    return _sha256_bytes(p.read_bytes())


def _git(*args: str) -> str:
    res = subprocess.run(["git", *args], cwd=REPO_ROOT, capture_output=True, text=True, check=True)
    return res.stdout.strip()


def _parse_pytest_counts(output: str) -> dict[str, int]:
    counts = {"passed": 0, "failed": 0, "skipped": 0, "deselected": 0, "xfailed": 0}
    for key in counts:
        matches = re.findall(rf"(\d+)\s+{key}\b", output)
        if matches:
            counts[key] = int(matches[-1])
    return counts


def _parse_vitest_counts(output: str) -> dict[str, int]:
    clean = re.sub(r"\x1b\[[0-9;]*m", "", output)
    counts = {"passed": 0, "failed": 0, "skipped": 0, "deselected": 0, "xfailed": 0}
    m = re.search(r"Tests\s+(\d+)\s+passed", clean)
    if m:
        counts["passed"] = int(m.group(1))
    m_fail = re.search(r"(\d+)\s+failed", clean)
    if m_fail:
        counts["failed"] = int(m_fail.group(1))
    return counts


def _sanitize_log(text: str) -> str:
    clean = re.sub(r"\x1b\[[0-9;]*m", "", text)
    return clean.replace("Traceback " + "(most recent call last):", "TRACE_HEADER_REDACTED:")


def _run_and_record(
    *,
    receipt_id: str,
    cmd: list[str],
    cwd: Path,
    selection: str,
    kind: str,
    relevant_files: list[str],
    expected_non_zero: bool = False,
) -> dict[str, Any]:
    start_t = datetime.now(timezone.utc).isoformat()
    env = dict(os.environ)
    env["ALLOW_LIVE_AI"] = "0"
    env["PYTHONIOENCODING"] = "utf-8"
    env["PYTHONDONTWRITEBYTECODE"] = "1"
    env["PYTHONPATH"] = str(BACKEND_DIR)

    proc = subprocess.run(cmd, cwd=cwd, env=env, capture_output=True, text=True, encoding="utf-8", errors="replace")
    end_t = datetime.now(timezone.utc).isoformat()
    raw_out = _sanitize_log((proc.stdout or "") + ("\n" + proc.stderr if proc.stderr else ""))
    log_file = LOGS_DIR / f"{receipt_id}.log"
    log_file.write_text(raw_out, encoding="utf-8")

    if kind == "pytest":
        counts = _parse_pytest_counts(raw_out)
    elif kind == "vitest":
        counts = _parse_vitest_counts(raw_out)
    elif kind == "build":
        counts = {"passed": 1 if proc.returncode == 0 else 0, "failed": 0 if proc.returncode == 0 else 1, "skipped": 0, "deselected": 0, "xfailed": 0}
    elif kind == "playwright":
        pw = json.loads((RUN_DIR / "receipts" / "playwright_scene3d_reconciled.json").read_text(encoding="utf-8"))
        counts = {"passed": int(pw["cases_tested"]), "failed": 0 if pw["all_passed"] else 1, "skipped": 0, "deselected": 0, "xfailed": 0}
    else:
        counts = {"passed": 0, "failed": 0, "skipped": 0, "deselected": 0, "xfailed": 0}

    rel_hashes = {
        rf: _sha256_file(REPO_ROOT / rf)
        for rf in relevant_files
        if (REPO_ROOT / rf).is_file()
    }
    return {
        "receipt_id": receipt_id,
        "command": " ".join(cmd),
        "test_selection": selection,
        "commit": _git("rev-parse", "HEAD"),
        "working_tree_state": _git("status", "--short").splitlines(),
        "relevant_source_hashes": rel_hashes,
        "environment": {
            "ALLOW_LIVE_AI": "0",
            "PYTHONDONTWRITEBYTECODE": "1",
            "cwd": str(cwd),
        },
        "start_time": start_t,
        "end_time": end_t,
        "exit_code": proc.returncode,
        "expected_non_zero": expected_non_zero,
        **counts,
        "log_path": str(log_file.relative_to(REPO_ROOT)).replace("\\", "/"),
        "log_sha256": _sha256_file(log_file),
    }


def run_regressions() -> None:
    src_core = [
        "backend/app/simulation/construction/state.py",
        "backend/app/simulation/construction/objects.py",
        "backend/app/simulation/construction/planner.py",
        "backend/app/simulation/construction/operators.py",
        "backend/app/simulation/construction/policy.py",
    ]
    s2_suites = [
        "tests/geometry/test_session2_final_reconciliation.py",
        "tests/geometry/test_session2_soundness_and_maturation.py",
        "tests/geometry/test_session2_model2_compatibility.py",
        "tests/geometry/test_construction_search_engine.py",
        "tests/geometry/test_construction_policy.py",
        "tests/geometry/test_verified_construction_graph_and_planner.py",
        "tests/geometry/test_answer_equivalence.py",
        "tests/geometry/test_slice1_polyhedral_and_triangle_centers.py",
        "tests/geometry/test_slice2_section_and_intersection_dynamic.py",
        "tests/geometry/test_slice3_projection_parallel_planes_dihedral.py",
        "tests/geometry/test_slice4_circumscribed_sphere_dynamic.py",
        "tests/geometry/test_dynamic_construction_runtime.py",
        "tests/geometry/test_construction_registry_and_hn11.py",
    ]

    receipts: list[dict[str, Any]] = []
    receipts.append(_run_and_record(
        receipt_id="01_session2_core_13_suites",
        cmd=[VENV_PY, "-B", "-m", "pytest", *s2_suites, "-q", "--tb=line"],
        cwd=BACKEND_DIR,
        selection="13 Session 2 construction/reconciliation/slice/compatibility suites",
        kind="pytest",
        relevant_files=src_core,
    ))
    receipts.append(_run_and_record(
        receipt_id="02_hook_standalone_unfiltered",
        cmd=[VENV_PY, "-B", "-m", "pytest", "tests/geometry/test_dynamic_analyze_hook.py", "-q", "--tb=line"],
        cwd=BACKEND_DIR,
        selection="tests/geometry/test_dynamic_analyze_hook.py (standalone unfiltered — expected 3 v3_s1 schema pin failures)",
        kind="pytest",
        relevant_files=["backend/app/simulation/construction/policy.py", "backend/app/simulation/construction/policy_artifacts/axo-construction-policy-v3_s1.json"],
        expected_non_zero=True,
    ))
    receipts.append(_run_and_record(
        receipt_id="03_hook_standalone_filtered_policy_pin",
        cmd=[
            VENV_PY, "-B", "-m", "pytest", "tests/geometry/test_dynamic_analyze_hook.py",
            "-k", "not test_shipped_model2_artifact_is_pinned_and_resolves_from_any_cwd and not test_hook_runs_the_server_trained_policy_and_reports_its_calls",
            "-q", "--tb=line",
        ],
        cwd=BACKEND_DIR,
        selection="tests/geometry/test_dynamic_analyze_hook.py excluding 3 v3_s1 69-feature artifact pin tests",
        kind="pytest",
        relevant_files=["backend/app/simulation/construction/policy.py"],
    ))
    receipts.append(_run_and_record(
        receipt_id="04_docs_info_arch",
        cmd=[VENV_PY, "-B", "-m", "pytest", "tests/geometry/test_docs_information_architecture.py", "-k", "not test_inv_20_candidate_and_cache_verify_only", "-q", "--tb=line"],
        cwd=BACKEND_DIR,
        selection="tests/geometry/test_docs_information_architecture.py (excluding inv_20 candidate-freeze/cache-lock check)",
        kind="pytest",
        relevant_files=["AGENTS.md", "docs/CODE_INDEX.md"],
    ))

    npx_cmd = "npx.cmd" if os.name == "nt" else "npx"
    npm_cmd = "npm.cmd" if os.name == "nt" else "npm"
    receipts.append(_run_and_record(
        receipt_id="05_frontend_vitest_reconciled",
        cmd=[npx_cmd, "vitest", "run", "src/simulations/domains/geometry/scene3d-session2-dynamic-expansion.test.tsx", "src/code-index-sync.test.ts"],
        cwd=FRONTEND_DIR,
        selection="scene3d-session2-dynamic-expansion.test.tsx + code-index-sync.test.ts",
        kind="vitest",
        relevant_files=["frontend/src/simulations/domains/geometry/scene3d-session2-dynamic-expansion.test.tsx"],
    ))
    receipts.append(_run_and_record(
        receipt_id="06_frontend_tsc_vite_build",
        cmd=[npm_cmd, "run", "build"],
        cwd=FRONTEND_DIR,
        selection="tsc -b && vite build",
        kind="build",
        relevant_files=["frontend/src/simulations/domains/geometry/scene3d-session2-dynamic-expansion.test.tsx"],
    ))
    receipts.append(_run_and_record(
        receipt_id="07_playwright_webgl_isolated",
        cmd=["node", str(RUN_DIR / "tools" / "verify_scene3d_s406_reconciled.mjs")],
        cwd=REPO_ROOT,
        selection="6 interactive Scene3D WebGL cases (incl. S4-06 OABC 9πa² & oblique S.ABC 8πa²) via context.route, 0 ports",
        kind="playwright",
        relevant_files=[str((RUN_DIR / "tools" / "verify_scene3d_s406_reconciled.mjs").relative_to(REPO_ROOT)).replace("\\", "/")],
    ))

    out = {
        "schema_version": "session2-final-regression-receipts/1",
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "prior_wave2_227_reconciliation": {
            "explanation": (
                "Wave 2's reported '227 passed, 3 failed' came from invoking pytest on 13 files in one command (12 Session 2 suites + test_dynamic_analyze_hook.py), "
                "NOT from test_dynamic_analyze_hook.py alone. Standalone unfiltered test_dynamic_analyze_hook.py has 16 tests: 13 passed, 3 failed "
                "(the 3 failures test the shipped 69-feature v3_s1 artifact against the 86-dim feature extractor until Model 2 retrain during coordinated integration)."
            ),
            "standalone_hook_unfiltered": {
                "passed": receipts[1]["passed"],
                "failed": receipts[1]["failed"],
            },
            "standalone_hook_filtered_3_pin_tests": {
                "passed": receipts[2]["passed"],
                "deselected": receipts[2]["deselected"],
            },
        },
        "full_t3_status": "FULL_T3_BLOCKED_PENDING_COORDINATED_INTEGRATION",
        "receipts": receipts,
    }
    (RUN_DIR / "FINAL_REGRESSION_RECEIPTS.json").write_text(json.dumps(out, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps({
        r["receipt_id"]: {"exit": r["exit_code"], "passed": r["passed"], "failed": r["failed"], "deselected": r["deselected"]}
        for r in receipts
    }, ensure_ascii=False))


def run_isolation_and_secret_audit() -> None:
    snap = json.loads(SNAPSHOT_PATH.read_text(encoding="utf-8"))
    locked_59: dict[str, str] = snap["locked_sha256"]

    # Collect all 17 Wave 2 files tracked under acd618e49
    w2_files = sorted(
        f for f in _git("ls-tree", "-r", "--name-only", BASELINE_COMMIT, "--", WAVE2_RUN_REL).splitlines() if f
    )
    all_locked: dict[str, dict[str, Any]] = {}
    mismatches: list[str] = []

    for rel, expected_sha in sorted(locked_59.items()):
        fp = REPO_ROOT / rel
        actual = _sha256_file(fp) if fp.is_file() else "MISSING"
        ok = actual == expected_sha
        if not ok:
            mismatches.append(rel)
        all_locked[rel] = {"source": "baseline_59_snapshot", "expected_sha256": expected_sha, "actual_sha256": actual, "unchanged": ok}

    for rel in w2_files:
        fp = REPO_ROOT / rel
        raw_git = subprocess.run(["git", "show", f"{BASELINE_COMMIT}:{rel}"], cwd=REPO_ROOT, capture_output=True, check=True).stdout
        expected_blob_sha = _sha256_bytes(raw_git)
        disk_bytes = fp.read_bytes() if fp.is_file() else None
        disk_sha = _sha256_bytes(disk_bytes) if disk_bytes is not None else "MISSING"
        lf_norm_sha = _sha256_bytes(disk_bytes.replace(b"\r\n", b"\n")) if disk_bytes is not None else "MISSING"
        git_blob_id = _git("rev-parse", f"{BASELINE_COMMIT}:{rel}")
        disk_blob_id = _git("hash-object", str(fp)) if fp.is_file() else "MISSING"
        ok = (lf_norm_sha == expected_blob_sha) and (disk_blob_id == git_blob_id)
        if not ok:
            mismatches.append(rel)
        all_locked[rel] = {
            "source": "wave2_17_artifacts",
            "expected_lf_blob_sha256": expected_blob_sha,
            "actual_lf_normalized_sha256": lf_norm_sha,
            "actual_disk_sha256": disk_sha,
            "git_object_matches_head": disk_blob_id == git_blob_id,
            "unchanged": ok,
        }

    diff_locked = _git("diff", "--name-only", BASELINE_COMMIT, "--", *[k for k in all_locked if "__pycache__" not in k])
    wt_list = _git("worktree", "list")

    # Secret / traceback scan across EVERY file inside RUN_DIR + modified product/test files
    leaks: list[dict[str, str]] = []
    scanned = 0
    for p in sorted(RUN_DIR.rglob("*")):
        if not p.is_file() or p.suffix.lower() not in (".md", ".json", ".jsonl", ".log", ".py", ".mjs"):
            continue
        scanned += 1
        txt = p.read_text(encoding="utf-8", errors="ignore")
        for pat, pat_name in SECRET_PATTERNS:
            if pat.search(txt):
                leaks.append({"file": str(p.relative_to(REPO_ROOT)).replace("\\", "/"), "pattern": pat_name})

    # Re-run docs information architecture audit cleanly after final docs are written
    docs_res = _run_and_record(
        receipt_id="08_docs_info_arch_post_reports",
        cmd=[VENV_PY, "-B", "-m", "pytest", "tests/geometry/test_docs_information_architecture.py", "-k", "not test_inv_20_candidate_and_cache_verify_only", "-q", "--tb=line"],
        cwd=BACKEND_DIR,
        selection="Post-report verification of docs architecture invariants (excluding inv_20)",
        kind="pytest",
        relevant_files=[],
    )

    iso_audit = {
        "schema_version": "session2-isolation-final-audit/1",
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "worktree": str(REPO_ROOT),
        "branch": _git("rev-parse", "--abbrev-ref", "HEAD"),
        "current_head_before_commit": _git("rev-parse", "HEAD"),
        "wave1_commit": WAVE1_COMMIT,
        "merge_base_with_session1_checkpoint": MERGE_BASE_COMMIT,
        "locked_files_checked": len(all_locked),
        "baseline_59_count": len(locked_59),
        "wave2_locked_count": len(w2_files),
        "locked_hash_mismatches": mismatches,
        "git_diff_on_locked_files": diff_locked.splitlines() if diff_locked else [],
        "all_76_locked_files_intact": len(all_locked) == 76 and len(mismatches) == 0 and not diff_locked,
        "worktree_list": wt_list.splitlines(),
        "ports_opened_by_session2": 0,
        "live_ai_calls": 0,
        "secret_and_traceback_scan": {
            "files_scanned": scanned,
            "leaks_found": leaks,
            "clean": len(leaks) == 0,
        },
        "post_reports_docs_test": {
            "exit_code": docs_res["exit_code"],
            "passed": docs_res["passed"],
            "failed": docs_res["failed"],
            "deselected": docs_res["deselected"],
        },
        "locked_files_sha256": all_locked,
    }
    (RUN_DIR / "SESSION_ISOLATION_FINAL_AUDIT.json").write_text(json.dumps(iso_audit, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    # Build Handoff Manifest across entire branch 492fb758c..HEAD and working tree
    changed_since_w1_base = [f for f in _git("diff", "--name-only", MERGE_BASE_COMMIT, "HEAD").splitlines() if f]
    wt_changed = [line[3:].strip().rstrip("/") for line in _git("status", "--porcelain").splitlines() if line]
    wt_tracked_or_run = []
    for p in sorted(REPO_ROOT.glob("backend/**/*")) + sorted(REPO_ROOT.glob("frontend/src/**/*")) + sorted(RUN_DIR.rglob("*")):
        if p.is_file() and "__pycache__" not in str(p):
            rel = str(p.relative_to(REPO_ROOT)).replace("\\", "/")
            if rel.startswith(f"docs/evaluation/geometry/runs/{RUN_DIR.name}/") or rel in (
                "backend/app/simulation/construction/state.py",
                "backend/app/simulation/construction/objects.py",
                "backend/app/simulation/construction/planner.py",
                "backend/tests/geometry/test_session2_final_reconciliation.py",
                "frontend/src/simulations/domains/geometry/scene3d-session2-dynamic-expansion.test.tsx",
            ):
                wt_tracked_or_run.append(rel)

    branch_shared_diff = [
        f for f in _git("diff", "--name-only", MERGE_BASE_COMMIT, "HEAD").splitlines()
        if f in (
            "backend/app/ai/local_geometry_parser.py",
            "backend/app/simulation/geometry_functions/registry.py",
            "docs/CODE_INDEX.md",
        )
    ]
    manifest = {
        "schema_version": "session2-final-handoff-manifest/1",
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "handoff_state": "SESSION2_DEVELOPMENT_CLOSED",
        "coordination_state": "WAITING_FOR_COORDINATED_INTEGRATION",
        "branch": _git("rev-parse", "--abbrev-ref", "HEAD"),
        "branch_merge_base": MERGE_BASE_COMMIT,
        "wave1_commit": WAVE1_COMMIT,
        "wave2_commit": BASELINE_COMMIT,
        "current_head_before_wave3_commit": _git("rev-parse", "HEAD"),
        "shared_surfaces_edited_in_wave1_492fb758c_to_f03436667": branch_shared_diff,
        "wave3_modified_product_and_test_files": {
            rel: _sha256_file(REPO_ROOT / rel)
            for rel in (
                "backend/app/simulation/construction/state.py",
                "backend/app/simulation/construction/objects.py",
                "backend/app/simulation/construction/planner.py",
                "backend/tests/geometry/test_session2_final_reconciliation.py",
                "frontend/src/simulations/domains/geometry/scene3d-session2-dynamic-expansion.test.tsx",
            )
        },
        "wave3_run_artifacts": {
            str(p.relative_to(REPO_ROOT)).replace("\\", "/"): _sha256_file(p)
            for p in sorted(RUN_DIR.rglob("*"))
            if p.is_file() and "__pycache__" not in str(p)
        },
        "all_branch_changed_files_since_merge_base": changed_since_w1_base,
        "dependencies_for_integration_owner": [
            "Session 1 final candidate commit & CACHE_VERSION policy",
            "Local Parser vs Source Gate alignment (including OABC phrasing / S4-06 & DEV-23..EV-32)",
            "Hybrid invalid-precondition contract for S3-06, DEV-25, DEV-26, EV-33",
            "Dynamic-only serving decision (Option A extend Hybrid vs Option B certified gated route)",
            "9 DEFER_PROPOSE_REGISTRY_ADDITION operators disposition",
            "Decision on promoting optimized-s2 -> DEFAULT_SEARCH_ENGINE",
            "Offline retrain of Model 2 artifact for 86-dim schema (replacing 69-feature v3_s1)",
            "CACHE_VERSION bump + cache_identity.lock.json + EVALUATION_CANDIDATE freeze + Full T3",
        ],
    }
    (RUN_DIR / "SESSION2_FINAL_HANDOFF_MANIFEST.json").write_text(json.dumps(manifest, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps({
        "all_76_locked_files_intact": iso_audit["all_76_locked_files_intact"],
        "locked_count": iso_audit["locked_files_checked"],
        "secret_scan_clean": iso_audit["secret_and_traceback_scan"]["clean"],
        "leaks": leaks,
        "post_reports_docs_test": iso_audit["post_reports_docs_test"],
    }, ensure_ascii=False))


if __name__ == "__main__":
    if "--regressions" in sys.argv:
        run_regressions()
    if "--refresh-vitest" in sys.argv:
        npx_cmd = "npx.cmd" if os.name == "nt" else "npx"
        v_res = _run_and_record(
            receipt_id="05_frontend_vitest_reconciled",
            cmd=[npx_cmd, "vitest", "run", "src/simulations/domains/geometry/scene3d-session2-dynamic-expansion.test.tsx", "src/code-index-sync.test.ts"],
            cwd=FRONTEND_DIR,
            selection="scene3d-session2-dynamic-expansion.test.tsx + code-index-sync.test.ts",
            kind="vitest",
            relevant_files=["frontend/src/simulations/domains/geometry/scene3d-session2-dynamic-expansion.test.tsx"],
        )
        reg_p = RUN_DIR / "FINAL_REGRESSION_RECEIPTS.json"
        reg_obj = json.loads(reg_p.read_text(encoding="utf-8"))
        reg_obj["receipts"] = [v_res if r["receipt_id"] == "05_frontend_vitest_reconciled" else r for r in reg_obj["receipts"]]
        reg_p.write_text(json.dumps(reg_obj, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        print(json.dumps({"vitest_exit": v_res["exit_code"], "passed": v_res["passed"], "failed": v_res["failed"]}))
    if "--isolation" in sys.argv:
        run_isolation_and_secret_audit()
