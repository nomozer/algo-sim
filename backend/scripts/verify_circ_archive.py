# -*- coding: utf-8 -*-
"""Clean-room archive builder & verifier for CIRC (H1 staging + H2 final archive)."""
from __future__ import annotations

import argparse
import hashlib
import json
import pathlib
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import zipfile
from datetime import datetime, timezone
from typing import Any

REPO_ROOT = pathlib.Path(__file__).resolve().parents[2]
RUN_REL = pathlib.Path("tests/fixtures/geometry/runs/coordinated-integration-reliability-closure")
RUN_DIR = REPO_ROOT / RUN_REL
_SP_ROOT = REPO_ROOT.parents[1] if (REPO_ROOT.parent.name == "worktrees" and REPO_ROOT.parents[1].name == ".superpowers") else (REPO_ROOT / ".superpowers")
DEFAULT_ARCHIVE_DIR = _SP_ROOT / "archives" / "session2-coordinated-integration-reliability-closure"

FORBIDDEN_PATH_TOKENS = tuple(
    prefix + suffix
    for prefix in ("D:", "C:")
    for suffix in ("\\Documents", "/Documents", "\\Users", "/Users", "\\tmp", "/tmp")
)

REQUIRED_DELIVERABLES = [
    "BASELINE_AND_OWNERSHIP_RECEIPT.json",
    "SBRC_EVIDENCE_RECONCILIATION.json",
    "REPOSITORY_CONFLICT_AND_OWNERSHIP_MATRIX.json",
    "M0_DOMAIN_VALIDATION_AND_RELIABILITY_REPORT.json",
    "MODEL2_OPERATIONAL_DETERMINISM_REPORT.json",
    "GC_ALLOCATION_AND_RUNTIME_DIAGNOSIS.json",
    "FINAL_STANDALONE_RUNTIME_QUALIFICATION.json",
    "SS1_SS2_COMPATIBILITY_AND_FAILURE_ATTRIBUTION.json",
    "SHARED_CONTRACT_C1_C5_INTEGRATION_SPECIFICATION.md",
    "CACHE_IDENTITY_AND_COMPATIBILITY_MIGRATION_PLAN.md",
    "STUDENT_HTTP_OUTPUT_INTEGRATION_SPECIFICATION.md",
    "COORDINATED_INTEGRATION_EXECUTION_PLAN.md",
    "INTEGRATED_QUALIFICATION_PROTOCOL.json",
    "AUTOMATED_GEOMETRY_AND_FULL_REGRESSION_VALIDATION.json",
    "SS2_STABLE_CANDIDATE_MANIFEST.json",
    "FINAL_READINESS_AND_OWNER_APPROVAL_GATE.json",
    "FINAL_MASTER_REPORT.md",
    "run.json",
    "SHA256SUMS.txt",
    "manifests/CIRC_CANDIDATE_LOCK.json",
    "manifests/FRESH_ADVERSARIAL_CORPUS_MANIFEST.json",
    "preregistered/CIRC_PROTOCOL.json",
    "preregistered/CIRC_RUNTIME_CONFIRMATORY_PROTOCOL.json",
    "inputs/fresh_adversarial_reliability_corpus.json",
    "cycle3/cow_identity_and_alloc_receipt.json",
    "cycle3/confirmatory_linux_4c4g.json",
    "cycle3/confirmatory_windows.json",
    "cycle5/fixtures/student_http_projection_fixtures.json",
    "cycle6/FRESH_ADVERSARIAL_RELIABILITY_RESULTS.json",
]

CLEAN_ROOM_TESTS = [
    "tests/geometry/test_docs_information_architecture.py",
    "tests/geometry/test_circ_line_relation_domain.py",
    "tests/geometry/test_circ_policy_call_budget.py",
    "tests/geometry/test_circ_ss1_compatibility_hooks.py",
    "tests/geometry/test_circ_cow_state_invariance.py",
    "tests/geometry/test_circ_acceptance_gates.py",
]


def _sha256(path: pathlib.Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def _parse_sha256sums(path: pathlib.Path) -> dict[str, str]:
    entries: dict[str, str] = {}
    for raw in path.read_text(encoding="utf-8").splitlines():
        line = raw.strip()
        if not line:
            continue
        digest, rel = line.split(None, 1)
        rel = rel.lstrip("*").strip().replace("\\", "/")
        entries[rel] = digest.lower()
    return entries


def _verify_sums_dir(
    base_dir: pathlib.Path,
    sums_path: pathlib.Path,
    *,
    reference_raw_dir: pathlib.Path | None = None,
) -> dict[str, Any]:
    expected = _parse_sha256sums(sums_path)
    missing: list[str] = []
    mismatched: list[str] = []
    crlf_only: list[str] = []
    verified = 0
    for rel, digest in expected.items():
        fp = base_dir / rel
        if not fp.exists():
            missing.append(rel)
            continue
        if _sha256(fp) == digest:
            verified += 1
        elif reference_raw_dir is not None and fp.suffix.lower() in {".json", ".md", ".py", ".txt", ".yaml", ".yml"}:
            ref_fp = reference_raw_dir / rel
            b_cur = fp.read_bytes().replace(b"\r\n", b"\n")
            b_ref = ref_fp.read_bytes().replace(b"\r\n", b"\n")
            if hashlib.sha256(b_cur).hexdigest() == hashlib.sha256(b_ref).hexdigest():
                crlf_only.append(rel)
                verified += 1
            else:
                mismatched.append(rel)
        else:
            mismatched.append(rel)
    return {
        "entries": len(expected),
        "verified": verified,
        "missing": missing,
        "mismatched": mismatched,
        "crlf_only": crlf_only,
    }


def _scan_leaks(run_dir: pathlib.Path, extra_paths: list[pathlib.Path]) -> list[str]:
    leaks: list[str] = []
    files = [
        p
        for p in sorted(run_dir.rglob("*"))
        if p.is_file() and "__pycache__" not in p.parts and p.suffix.lower() in {".json", ".md", ".py", ".txt"}
    ]
    files.extend(extra_paths)
    for fp in files:
        if not fp.exists():
            continue
        txt = fp.read_text(encoding="utf-8", errors="ignore")
        for tok in FORBIDDEN_PATH_TOKENS:
            if tok in txt:
                leaks.append(f"{fp.name}:{tok}")
                break
    return leaks


def _build_archive(archive_dir: pathlib.Path, head_sha: str) -> None:
    if archive_dir.exists():
        shutil.rmtree(archive_dir)
    archive_dir.mkdir(parents=True, exist_ok=True)
    # Check >= 10 GiB free on target drive before writing heavy bundle.
    free_bytes = shutil.disk_usage(archive_dir).free
    if free_bytes < 10 * (1024**3):
        raise RuntimeError(f"Insufficient disk space ({free_bytes / (1024**3):.2f} GiB < 10 GiB) on {archive_dir.anchor}")

    bundle_path = archive_dir / "repo.bundle"
    ref_args = ["HEAD"]
    sym_ref = subprocess.run(["git", "symbolic-ref", "-q", "HEAD"], cwd=REPO_ROOT, capture_output=True, text=True)
    if sym_ref.returncode == 0 and sym_ref.stdout.strip():
        ref_args.append(sym_ref.stdout.strip())
    subprocess.run(
        ["git", "bundle", "create", str(bundle_path), *ref_args],
        cwd=REPO_ROOT,
        check=True,
        capture_output=True,
        text=True,
    )

    run_copy = archive_dir / "run_dir"
    shutil.copytree(RUN_DIR, run_copy, ignore=shutil.ignore_patterns("__pycache__", "*.pyc"))

    zip_path = archive_dir / "run_artifacts.zip"
    with zipfile.ZipFile(zip_path, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        for p in sorted(RUN_DIR.rglob("*")):
            if p.is_file() and "__pycache__" not in p.parts and not p.name.endswith(".pyc"):
                arc = p.relative_to(RUN_DIR).as_posix()
                zf.write(p, arcname=arc)

    ckpt_dir = archive_dir / "checkpoints"
    ckpt_dir.mkdir(parents=True, exist_ok=True)
    rel98_src = REPO_ROOT / "backend" / "app" / "simulation" / "construction" / "policy_artifacts" / "axo-construction-policy-unified-rel98-candidate.json"
    shutil.copy2(rel98_src, ckpt_dir / rel98_src.name)

    scr_dir = archive_dir / "scripts"
    scr_dir.mkdir(parents=True, exist_ok=True)
    for rel_scr in ("backend/scripts/verify_circ_archive.py", "backend/scripts/lock_cache_identity.py"):
        shutil.copy2(REPO_ROOT / rel_scr, scr_dir / pathlib.Path(rel_scr).name)

    # Write archive-level SHA256SUMS.txt over all archive contents.
    lines: list[str] = []
    for p in sorted(archive_dir.rglob("*")):
        if p.is_file() and p.name not in ("SHA256SUMS.txt", "ARCHIVE_VERIFICATION_REPORT.json"):
            rel = p.relative_to(archive_dir).as_posix()
            lines.append(f"{_sha256(p)}  {rel}")
    (archive_dir / "SHA256SUMS.txt").write_text("\n".join(lines) + "\n", encoding="utf-8")


def _verify_archive(archive_dir: pathlib.Path, *, allow_dirty: bool, expected_head: str | None) -> dict[str, Any]:
    deliverables_missing = [rel for rel in REQUIRED_DELIVERABLES if not (RUN_DIR / rel).exists()]
    arch_sums = _verify_sums_dir(archive_dir, archive_dir / "SHA256SUMS.txt")
    run_sums = _verify_sums_dir(RUN_DIR, RUN_DIR / "SHA256SUMS.txt")

    extra_scan = [REPO_ROOT / "backend" / "scripts" / "verify_circ_archive.py"] + [
        REPO_ROOT / "backend" / "tests" / "geometry" / fn
        for fn in (
            "test_circ_line_relation_domain.py",
            "test_circ_policy_call_budget.py",
            "test_circ_ss1_compatibility_hooks.py",
            "test_circ_cow_state_invariance.py",
            "test_circ_acceptance_gates.py",
        )
    ]
    leaks = _scan_leaks(RUN_DIR, extra_scan)

    # Clean-room extraction + test execution in temporary directory.
    with tempfile.TemporaryDirectory(prefix="cr_") as td:
        td_path = pathlib.Path(td)
        clone_dir = td_path / "r"
        subprocess.run(
            ["git", "clone", "-c", "core.longpaths=true", str(archive_dir / "repo.bundle"), str(clone_dir)],
            check=True,
            capture_output=True,
            text=True,
        )
        # Ensure working tree exists cleanly even if cloned from a single-ref HEAD bundle
        if not (clone_dir / "backend").exists():
            subprocess.run(
                ["git", "fetch", str(archive_dir / "repo.bundle"), "HEAD"],
                cwd=clone_dir,
                check=True,
                capture_output=True,
                text=True,
            )
            subprocess.run(
                ["git", "-c", "core.longpaths=true", "checkout", "-B", "circ-cleanroom", "FETCH_HEAD"],
                cwd=clone_dir,
                check=True,
                capture_output=True,
                text=True,
            )
        cloned_head = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=clone_dir, text=True).strip()
        unzip_dir = td_path / "unzipped"
        with zipfile.ZipFile(archive_dir / "run_artifacts.zip", "r") as zf:
            zf.extractall(unzip_dir)
        unzip_sums = _verify_sums_dir(unzip_dir, unzip_dir / "SHA256SUMS.txt")
        cloned_run_sums = _verify_sums_dir(clone_dir / RUN_REL, clone_dir / RUN_REL / "SHA256SUMS.txt", reference_raw_dir=RUN_DIR)

        cr_backend = clone_dir / "backend"
        lock_res = subprocess.run(
            [sys.executable, "scripts/lock_cache_identity.py", "--verify"],
            cwd=cr_backend,
            capture_output=True,
            text=True,
        )
        pt_res = subprocess.run(
            [sys.executable, "-m", "pytest", "-c", "pytest.ini", "-q", "-p", "no:cacheprovider", *CLEAN_ROOM_TESTS],
            cwd=cr_backend,
            capture_output=True,
            text=True,
        )

    all_passed = (
        not deliverables_missing
        and not arch_sums["missing"]
        and not arch_sums["mismatched"]
        and not run_sums["missing"]
        and not run_sums["mismatched"]
        and not unzip_sums["missing"]
        and not unzip_sums["mismatched"]
        and not cloned_run_sums["missing"]
        and not cloned_run_sums["mismatched"]
        and (expected_head is None or cloned_head == expected_head)
        and len(leaks) == 0
        and lock_res.returncode == 0
        and pt_res.returncode == 0
    )
    report = {
        "schema": "circ-archive-clean-room-receipt/1",
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "head_sha": cloned_head,
        "allow_dirty": allow_dirty,
        "deliverables_missing": deliverables_missing,
        "checksum_counts": {
            "archive_entries": arch_sums["entries"],
            "run_dir_entries": run_sums["entries"],
            "unzip_entries": unzip_sums["entries"],
            "cloned_run_dir_entries": cloned_run_sums["entries"],
        },
        "mismatches": {
            "archive_missing": arch_sums["missing"],
            "archive_mismatched": arch_sums["mismatched"],
            "run_dir_missing": run_sums["missing"],
            "run_dir_mismatched": run_sums["mismatched"],
            "unzip_missing": unzip_sums["missing"],
            "unzip_mismatched": unzip_sums["mismatched"],
            "cloned_run_missing": cloned_run_sums["missing"],
            "cloned_run_mismatched": cloned_run_sums["mismatched"],
            "cloned_run_crlf_only_count": len(cloned_run_sums.get("crlf_only") or []),
            "path_leaks": leaks,
        },
        "clean_room_checks": {
            "lock_cache_identity_exit_code": lock_res.returncode,
            "clean_room_pytest_exit_code": pt_res.returncode,
            "clean_room_pytest_tail": pt_res.stdout.splitlines()[-3:] if pt_res.stdout else [],
        },
        "all_checks_passed": all_passed,
    }
    (archive_dir / "ARCHIVE_VERIFICATION_REPORT.json").write_text(
        json.dumps(report, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )
    return report


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--allow-dirty", action="store_true")
    ap.add_argument("--verify-only", action="store_true")
    ap.add_argument("--staging-dir", type=str, default=None)
    ap.add_argument("--write-receipt", action="store_true")
    args = ap.parse_args()

    dirty = subprocess.check_output(["git", "status", "--porcelain"], cwd=REPO_ROOT, text=True).strip()
    if dirty and not args.allow_dirty and not args.verify_only:
        raise RuntimeError(f"Working tree is dirty (use --allow-dirty or commit first):\n{dirty}")

    head_sha = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=REPO_ROOT, text=True).strip()
    archive_dir = pathlib.Path(args.staging_dir) if args.staging_dir else DEFAULT_ARCHIVE_DIR

    if not args.verify_only:
        _build_archive(archive_dir, head_sha)
    report = _verify_archive(archive_dir, allow_dirty=args.allow_dirty, expected_head=head_sha if not args.verify_only else None)

    if args.write_receipt:
        receipt_path = RUN_DIR / "ARCHIVE_CLEAN_ROOM_RECEIPT.json"
        receipt_path.write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        print(f"WROTE receipt {receipt_path}", flush=True)

    print(
        f"ARCHIVE_VERIFY all_checks_passed={report['all_checks_passed']} "
        f"archive_entries={report['checksum_counts']['archive_entries']} "
        f"run_dir_entries={report['checksum_counts']['run_dir_entries']}",
        flush=True,
    )
    return 0 if report["all_checks_passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
