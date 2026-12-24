# -*- coding: utf-8 -*-
"""Audit living documentation ownership, links, layout, hygiene and evidence reconciliation."""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import subprocess
import sys
from collections import Counter
from pathlib import Path
from typing import Any

CANONICAL_DOMAINS: dict[str, dict[str, str]] = {
    "agent_rules": {
        "canonical_path": "docs/RULES.md",
        "entrypoint_path": "AGENTS.md",
        "description": "Stable agent rules, read order, scope guard, Graphify workflow, and permanent engineering rules.",
    },
    "architecture_overview": {
        "canonical_path": "docs/architecture/overview.md",
        "entrypoint_path": "docs/architecture/README.md",
        "description": "Hybrid /4 runtime pipeline, layer ownership, dependency flow, and core enforced invariants.",
    },
    "development_setup": {
        "canonical_path": "docs/development/setup.md",
        "entrypoint_path": "",
        "description": "Local Windows/Linux setup and Docker Compose development guide.",
    },
    "development_testing": {
        "canonical_path": "docs/development/testing.md",
        "entrypoint_path": "",
        "description": "Four test tiers (T0-T3), impact selection rules, capture hygiene, and reusability policy.",
    },
    "development_storage": {
        "canonical_path": "docs/development/storage.md",
        "entrypoint_path": "",
        "description": "Storage governance and 11-step NTFS-junction-safe cleanup protocol.",
    },
    "reference_configuration": {
        "canonical_path": "docs/reference/configuration.md",
        "entrypoint_path": "",
        "description": "Effective release defaults, env vars, Docker/Alembic/pg_restore runbook, and Model 1/2 config.",
    },
    "reference_contracts": {
        "canonical_path": "docs/reference/data-contracts.md",
        "entrypoint_path": "",
        "description": "TypedFactNext /2, Hybrid /4, HTTP REST endpoints, and frontend build provenance.",
    },
    "frontend_design_system": {
        "canonical_path": "docs/frontend/design-system.md",
        "entrypoint_path": "",
        "description": "Unified Website UI tokens, Scene3D & 2D visual language, Single-Stroke Priority, Oxyz, and UX rules.",
    },
    "deployment_production": {
        "canonical_path": "docs/deployment/production.md",
        "entrypoint_path": "",
        "description": "Vercel frontend deployment and backend/PostgreSQL 16 production prerequisites.",
    },
    "evaluation_results": {
        "canonical_path": "docs/evaluation/results.md",
        "entrypoint_path": "docs/evaluation/README.md",
        "description": "Separated evaluation metrics, reconciled 424/370 denominators, gates, and live E2E metrics.",
    },
    "evaluation_reproducibility": {
        "canonical_path": "docs/evaluation/reproducibility.md",
        "entrypoint_path": "",
        "description": "Candidate identity table (C168/C169/C170), sync-locked registry counts, and verify commands.",
    },
    "open_issues": {
        "canonical_path": "docs/OPEN_ISSUES.md",
        "entrypoint_path": "",
        "description": "Active technical issues, acknowledged capability limits, and closure conditions.",
    },
    "docs_navigation": {
        "canonical_path": "docs/README.md",
        "entrypoint_path": "README.md",
        "description": "Root & docs living navigation hubs.",
    },
}

# Living docs own current next actions directly (`LIVING_DOCS_OWNED`); no legacy campaign action allowlist.
_LEGACY_PHASE0_NEXT_ACTION_MARKER = "PRIMITIVE_COMPILER_SECOND_FAMILY_SELECTION_AND_PREREGISTRATION"

# Gốc docs/ là danh sách ĐÓNG = tài liệu chuẩn tắc + tài liệu dự án + các ngoại lệ path-bound được catalog.
# Báo cáo lịch sử còn lại nằm ở evaluation; báo cáo của wave mới nằm trong thư mục run.
PROJECT_DOCS: tuple[str, ...] = ("CURRENT_STATE.md",)
DOCS_SUBDIRS = (
    "architecture", "deployment", "development",
    "evaluation", "frontend", "reference", "schemas",
)
HISTORICAL_REPORTS_CATALOG = "docs/README.md"
NAVIGATION_DOCS = (
    "README.md", ".github/CONTRIBUTING.md", ".github/SECURITY.md", "docs/reference/changelog.md",
    "docs/CURRENT_STATE.md",
    "docs/architecture/overview.md", "docs/architecture/README.md",
    "docs/development/setup.md", "docs/development/testing.md", "docs/development/storage.md",
    "docs/reference/configuration.md", "docs/reference/data-contracts.md",
    "docs/evaluation/results.md", "docs/evaluation/reproducibility.md", "docs/evaluation/README.md",
    "docs/frontend/design-system.md", "docs/deployment/production.md",
)


def get_repo_root() -> Path:
    """Trả về root của git repository."""
    curr = Path(__file__).resolve()
    for p in [curr] + list(curr.parents):
        if (p / ".git").exists():
            return p
    return Path.cwd()


def audit_ownership(repo_root: Path) -> dict[str, Any]:
    """Audit tính duy nhất của canonical owner cho 11 domain."""
    results: dict[str, Any] = {
        "domains_total": len(CANONICAL_DOMAINS),
        "domains": {},
        "missing_canonical_files": [],
        "duplicate_owners_found": [],
        "valid": True,
    }

    claimed_owners: dict[str, str] = {}

    for domain_name, spec in CANONICAL_DOMAINS.items():
        c_rel = spec["canonical_path"]
        c_path = repo_root / c_rel
        exists = c_path.is_file()

        domain_entry = {
            "canonical_path": c_rel,
            "entrypoint_path": spec["entrypoint_path"],
            "exists": exists,
            "description": spec["description"],
        }
        results["domains"][domain_name] = domain_entry

        if not exists:
            results["missing_canonical_files"].append(c_rel)
            results["valid"] = False

        if c_rel in claimed_owners:
            results["duplicate_owners_found"].append(f"{c_rel} claimed by {claimed_owners[c_rel]} and {domain_name}")
            results["valid"] = False
        else:
            claimed_owners[c_rel] = domain_name

        if spec["entrypoint_path"]:
            ep_path = repo_root / spec["entrypoint_path"]
            if not ep_path.is_file():
                results["missing_canonical_files"].append(spec["entrypoint_path"])
                results["valid"] = False

    return results


def audit_internal_links(repo_root: Path, file_paths: list[Path] | None = None) -> dict[str, Any]:
    """Kiểm tra tính toàn vẹn của liên kết nội bộ trong các file Markdown canonical."""
    if file_paths is None:
        file_paths = [repo_root / spec["canonical_path"] for spec in CANONICAL_DOMAINS.values()]
        file_paths.append(repo_root / "AGENTS.md")
        file_paths += [repo_root / p for p in NAVIGATION_DOCS]

    broken_links: list[dict[str, str]] = []
    total_links = 0
    link_pattern = re.compile(r"\[([^\]]+)\]\(([^)]+)\)")

    for f_path in file_paths:
        if not f_path.is_file():
            continue
        try:
            content = f_path.read_text(encoding="utf-8", errors="ignore")
        except Exception:
            continue

        for m in link_pattern.finditer(content):
            target = m.group(2).strip()
            if target.startswith(("http://", "https://", "mailto:", "#", "javascript:")):
                continue

            if target.startswith("file:///"):
                target = target[8:]

            total_links += 1
            target_path_str = target.split("#")[0]
            if not target_path_str:
                continue

            resolved = (f_path.parent / target_path_str).resolve()
            if not resolved.exists():
                resolved_root = (repo_root / target_path_str).resolve()
                if not resolved_root.exists():
                    broken_links.append({
                        "source_file": str(f_path.relative_to(repo_root)).replace("\\", "/"),
                        "link_text": m.group(1),
                        "target": target,
                        "attempted_path": str(resolved),
                    })

    return {
        "total_links_checked": total_links,
        "broken_link_count": len(broken_links),
        "broken_links": broken_links,
        "valid": len(broken_links) == 0,
    }


def audit_open_issues(repo_root: Path, open_issues_rel: str = "docs/OPEN_ISSUES.md") -> dict[str, Any]:
    """Audit tính duy nhất của Issue ID và cấu trúc trong OPEN_ISSUES.md."""
    issues_path = repo_root / open_issues_rel
    if not issues_path.is_file():
        return {"valid": False, "error": f"{open_issues_rel} not found"}

    content = issues_path.read_text(encoding="utf-8", errors="ignore")
    issue_pattern = re.compile(r"### (ISSUE-[A-Z0-9\-]+)")
    issue_ids = issue_pattern.findall(content)

    duplicate_issue_ids = [i for i in set(issue_ids) if issue_ids.count(i) > 1]

    valid_format_regex = re.compile(r"^ISSUE-(ARCH|EVAL|DOCS|OPS|RESEARCH)-[A-Z0-9\-]+$")
    invalid_format_ids = [i for i in issue_ids if not valid_format_regex.match(i)]

    return {
        "issue_count": len(issue_ids),
        "duplicate_issue_ids": duplicate_issue_ids,
        "duplicate_issue_id_count": len(duplicate_issue_ids),
        "invalid_format_ids": invalid_format_ids,
        "valid": len(duplicate_issue_ids) == 0 and len(invalid_format_ids) == 0,
    }


def audit_canonical_next_action(repo_root: Path) -> dict[str, Any]:
    """Verify stable rules do not diverge on mutable CANONICAL_NEXT_ACTION tags."""
    target_files = [
        repo_root / "docs" / "OPEN_ISSUES.md",
        repo_root / "docs" / "evaluation" / "results.md",
    ]
    action_declarations: dict[str, list[str]] = {}
    canonical_regex = re.compile(r"\bCANONICAL_NEXT_ACTION\s*=\s*`?([A-Z0-9_]+)`?", re.IGNORECASE)
    for f in target_files:
        if not f.is_file():
            continue
        rel = str(f.relative_to(repo_root)).replace("\\", "/")
        content = f.read_text(encoding="utf-8", errors="ignore")
        for m in canonical_regex.findall(content):
            action_name = m.strip().upper()
            action_declarations.setdefault(action_name, []).append(rel)

    found_actions = list(action_declarations.keys())
    if not found_actions:
        return {
            "canonical_next_action": "LIVING_DOCS_OWNED",
            "all_found_actions": {},
            "non_canonical_actions": [],
            "valid": True,
        }
    return {
        "canonical_next_action": "LEGACY_DECLARATION_FORBIDDEN",
        "all_found_actions": action_declarations,
        "non_canonical_actions": found_actions,
        "valid": False,
    }


def audit_stable_mutable_separation(repo_root: Path) -> dict[str, Any]:
    """Kiểm tra phân định nghiêm ngặt giữa stable rules và mutable state."""
    stable_files = [repo_root / "AGENTS.md", repo_root / "docs" / "RULES.md"]
    violations: list[str] = []

    full_sha_regex = re.compile(r"\b[0-9a-f]{40}\b")
    candidate_hash = "077dbc6b7bf6f62f7d07838696f5bcf71c74d3210ae65fbfc36683ee19e42bc1"
    favicon_str = "favicon.svg"

    for sf in stable_files:
        if not sf.is_file():
            continue
        rel = str(sf.relative_to(repo_root)).replace("\\", "/")
        content = sf.read_text(encoding="utf-8", errors="ignore")

        for m in full_sha_regex.finditer(content):
            violations.append(f"{rel} contains full commit SHA: {m.group(0)}")

        if candidate_hash in content:
            violations.append(f"{rel} contains mutable candidate hash: {candidate_hash}")

        if re.search(r"\bfavicon\b", content, re.IGNORECASE):
            violations.append(f"{rel} contains mutable favicon reference")

        if re.search(r"\b\d{4}\s+passed\b", content):
            violations.append(f"{rel} contains mutable test count")

        if _LEGACY_PHASE0_NEXT_ACTION_MARKER in content:
            violations.append(f"{rel} contains mutable current next action")

    # Kiểm tra CURRENT_STATE.md không tự ghi SHA commit của chính nó
    cs_file = repo_root / "docs" / "CURRENT_STATE.md"
    if cs_file.is_file():
        cs_content = cs_file.read_text(encoding="utf-8", errors="ignore")
        if "DOCUMENTATION_COMMIT_ROLE = SELF" not in cs_content and "DOCUMENTATION_COMMIT_ROLE" in cs_content:
            violations.append("docs/CURRENT_STATE.md missing DOCUMENTATION_COMMIT_ROLE = SELF")

    return {
        "violation_count": len(violations),
        "violations": violations,
        "valid": len(violations) == 0,
    }


def audit_secret_scan(repo_root: Path, target_paths: list[Path] | None = None) -> dict[str, Any]:
    """Quét secret, API key, bearer tokens, tracebacks trong tài liệu."""
    if target_paths is None:
        target_paths = sorted(
            {
                repo_root / spec["canonical_path"]
                for spec in CANONICAL_DOMAINS.values()
            }
            | {repo_root / p for p in NAVIGATION_DOCS}
            | {repo_root / "AGENTS.md"}
        )

    secret_patterns = [
        (re.compile(r"AIza[0-9A-Za-z-_]{35}"), "GOOGLE_API_KEY"),
        (re.compile(r"Bearer\s+[a-zA-Z0-9\-_]{20,}"), "BEARER_TOKEN"),
        (re.compile(r"password\s*[:=]\s*['\"][^'\"]{6,}['\"]", re.IGNORECASE), "HARDCODED_PASSWORD"),
        (re.compile(r"Traceback \(most recent call last\):"), "PYTHON_TRACEBACK"),
    ]

    leaks: list[dict[str, str]] = []
    scanned_files = 0

    for p in target_paths:
        if not p.is_file():
            continue
        scanned_files += 1
        rel = str(p.relative_to(repo_root)).replace("\\", "/")
        content = p.read_text(encoding="utf-8", errors="ignore")
        for pat, pat_name in secret_patterns:
            if pat.search(content):
                leaks.append({"file": rel, "pattern": pat_name})

    return {
        "scanned_file_count": scanned_files,
        "leak_count": len(leaks),
        "leaks": leaks,
        "valid": len(leaks) == 0,
    }


def audit_docs_layout(repo_root: Path, catalog_text: str | None = None) -> dict[str, Any]:
    """Enforce closed docs/ root file set and closed subdir taxonomy."""
    if catalog_text is None:
        p = repo_root / HISTORICAL_REPORTS_CATALOG
        catalog_text = p.read_text(encoding="utf-8", errors="ignore") if p.is_file() else ""
    ownership_rows = [line for line in catalog_text.splitlines() if line.startswith("| **")]
    catalog_targets = re.findall(r"\[`[^`]+`\]\(([^)#]+\.md)\)", "\n".join(ownership_rows))
    catalog_dir = (repo_root / HISTORICAL_REPORTS_CATALOG).parent
    resolved_catalog = [(catalog_dir / target).resolve() for target in catalog_targets]
    relative_catalog = [
        str(path.relative_to(repo_root)).replace("\\", "/")
        if path.is_relative_to(repo_root) else str(path)
        for path in resolved_catalog
    ]
    docs_dir = repo_root / "docs"
    canonical = {
        Path(spec["canonical_path"]).name
        for spec in CANONICAL_DOMAINS.values()
        if Path(spec["canonical_path"]).parent.name == "docs"
    }
    project = set(PROJECT_DOCS)
    root_docs = {p.name for p in docs_dir.glob("*.md")}
    unclassified = sorted(root_docs - canonical - project)
    missing_root = sorted((canonical | project) - root_docs)
    catalog_missing = sorted(
        target for target, path in zip(catalog_targets, resolved_catalog) if not path.is_file()
    )
    duplicate_targets = sorted(path for path, count in Counter(relative_catalog).items() if count > 1)
    unexpected_dirs = sorted(p.name for p in docs_dir.iterdir() if p.is_dir() and p.name not in DOCS_SUBDIRS)
    return {
        "root_doc_count": len(root_docs),
        "catalog_count": len(catalog_targets),
        "unclassified": unclassified,
        "missing_root": missing_root,
        "catalog_missing": catalog_missing,
        "overlap": [],
        "duplicate_targets": duplicate_targets,
        "unexpected_dirs": unexpected_dirs,
        "valid": bool(catalog_targets) and not (
            unclassified or missing_root or catalog_missing or unexpected_dirs or duplicate_targets
        ),
    }


_HYGIENE_ACL_LOCKED_PYC: frozenset[str] = frozenset(
    {
        "docs/evaluation/geometry/runs/composite-geometry/__pycache__/oracle.cpython-312.pyc",
        "docs/evaluation/geometry/runs/goal-directed-function-discovery/__pycache__/oracle.cpython-312.pyc",
        "docs/evaluation/geometry/runs/hybrid-semantic-grounding-reliability/__pycache__/oracle.cpython-312.pyc",
        "docs/evaluation/geometry/runs/sphere-sample-source-authority/__pycache__/oracle_scalar_radius.cpython-312.pyc",
    }
)

# Đã logging WinError 5 không dùng takeown: 27 thư mục khóa ACL dưới docs/evaluation/geometry/runs/
_HYGIENE_ACL_LOCKED_EMPTY_DIRS: frozenset[str] = frozenset(
    {
        "docs/evaluation/geometry/runs/20260927-cross-family-scene3d-product-semantic-repair/inputs/fixtures",
        "docs/evaluation/geometry/runs/20260927-cross-family-scene3d-product-semantic-repair/logs",
        "docs/evaluation/geometry/runs/20260928-cross-family-hidden-line-occlusion-oracle-and-formation-repair/inputs",
        "docs/evaluation/geometry/runs/axo-ui-consistency/images",
        "docs/evaluation/geometry/runs/composite-geometry/results/baseline-gold",
        "docs/evaluation/geometry/runs/composite-geometry/results/bh2a",
        "docs/evaluation/geometry/runs/composite-geometry/results/candidate-gold",
        "docs/evaluation/geometry/runs/composite-geometry/results/source-gates",
        "docs/evaluation/geometry/runs/composite-geometry/verification",
        "docs/evaluation/geometry/runs/generalized-goal-entry/baseline",
        "docs/evaluation/geometry/runs/generalized-goal-entry/results",
        "docs/evaluation/geometry/runs/generalized-goal-entry/visual/browser-attempt1",
        "docs/evaluation/geometry/runs/goal-directed-planner-generalization-audit",
        "docs/evaluation/geometry/runs/group-a-integration-readiness",
        "docs/evaluation/geometry/runs/group-a-main-integration",
        "docs/evaluation/geometry/runs/hybrid-go-main/verification",
        "docs/evaluation/geometry/runs/hybrid-main-integration/verification",
        "docs/evaluation/geometry/runs/hybrid-preview-contract-hardening-go-main/verification",
        "docs/evaluation/geometry/runs/hybrid-v2-wave3-main-integration/tools",
        "docs/evaluation/geometry/runs/hybrid-v2-wave3-main-integration/verification/post-cleanup",
        "docs/evaluation/geometry/runs/source-bound-result-planning",
        "docs/evaluation/geometry/runs/two-line-plane-section/benchmark",
        "docs/evaluation/geometry/runs/two-line-plane-section/cache",
        "docs/evaluation/geometry/runs/two-line-plane-section/development",
        "docs/evaluation/geometry/runs/two-line-plane-section/heldout",
        "docs/evaluation/geometry/runs/two-line-plane-section/verification",
        "docs/evaluation/geometry/runs/two-line-plane-section/visual/swiftshader",
    }
)

# Chỉ giữ hybrid-independent-h1 và 18 thư mục chứa tàn dư khóa ACL Windows từ các wave trước
_HYGIENE_ALLOWED_RUN_DIRS: frozenset[str] = frozenset(
    {
        "20260927-cross-family-scene3d-product-semantic-repair",
        "20260928-cross-family-hidden-line-occlusion-oracle-and-formation-repair",
        "axo-ui-consistency",
        "composite-geometry",
        "generalized-goal-entry",
        "goal-directed-function-discovery",
        "goal-directed-planner-generalization-audit",
        "group-a-integration-readiness",
        "group-a-main-integration",
        "hybrid-go-main",
        "hybrid-independent-h1",
        "hybrid-main-integration",
        "hybrid-preview-contract-hardening-go-main",
        "hybrid-semantic-grounding-reliability",
        "hybrid-v2-wave3-main-integration",
        "source-bound-result-planning",
        "sphere-sample-source-authority",
        "system-finalization",
        "two-line-plane-section",
    }
)

_HYGIENE_ALLOWED_LARGE_RUN_FILES: frozenset[str] = frozenset()

_HYGIENE_ALLOWED_REPORT_ARTIFACTS: frozenset[str] = frozenset()

# Trần kích thước / số lượng tệp dưới `docs/` (nền sau tách `docs/research/` = 143 tệp trên đĩa / 2,660,640 B gồm 97 tracked + 46 tệp khóa ACL Windows, +12 tệp / ~440 KiB headroom)
_HYGIENE_MAX_DOCS_FILES: int = 155
_HYGIENE_MAX_DOCS_BYTES: int = 3_100_000


def audit_docs_hygiene(
    repo_root: Path,
    *,
    max_docs_files: int | None = None,
    max_docs_bytes: int | None = None,
) -> dict[str, Any]:
    """Chặn phình tài liệu, .pyc lạc, thư mục rỗng, vượt trần số tệp/dung lượng và báo cáo/run blob mới dưới `docs/`.

    Phân tách rõ giữa tính hợp lệ của kho Git được theo dõi (`valid` = không phát sinh rác mới)
    và trạng thái sạch thực sự trên filesystem (`filesystem_clean` = không còn tàn dư khóa ACL Windows).
    """
    docs_dir = repo_root / "docs"
    runs_dir = docs_dir / "evaluation" / "geometry" / "runs"

    eff_max_files = _HYGIENE_MAX_DOCS_FILES if max_docs_files is None else max_docs_files
    eff_max_bytes = _HYGIENE_MAX_DOCS_BYTES if max_docs_bytes is None else max_docs_bytes

    tracked_docs: set[str] = set()
    tr = subprocess.run(
        ["git", "-C", str(repo_root), "ls-files", "docs/"],
        capture_output=True, text=True, check=False,
    )
    if tr.returncode == 0:
        tracked_docs = {ln.strip().replace("\\", "/") for ln in tr.stdout.splitlines() if ln.strip()}

    total_docs_files = 0
    total_docs_bytes = 0
    tracked_docs_files = 0
    unexpected_pyc: list[str] = []
    unexpected_empty_dirs: list[str] = []
    unexpected_run_dirs: list[str] = []
    unexpected_large_run_files: list[str] = []
    unexpected_report_artifacts: list[str] = []

    acl_locked_run_dirs_present: list[str] = []
    acl_locked_empty_dirs_present: list[str] = []
    acl_locked_pyc_present: list[str] = []
    acl_locked_ignored_files_present: list[str] = []

    if runs_dir.is_dir():
        try:
            for entry in os.scandir(runs_dir):
                if not entry.is_dir(follow_symlinks=False):
                    continue
                if entry.name not in _HYGIENE_ALLOWED_RUN_DIRS:
                    unexpected_run_dirs.append(entry.name)
                elif entry.name != "hybrid-independent-h1":
                    acl_locked_run_dirs_present.append(f"docs/evaluation/geometry/runs/{entry.name}")
        except PermissionError:
            pass

    def walk_tree(cur: Path) -> None:
        nonlocal total_docs_files, total_docs_bytes, tracked_docs_files
        try:
            entries = list(os.scandir(cur))
        except PermissionError:
            return
        if cur != docs_dir and not entries:
            rel_dir = cur.relative_to(repo_root).as_posix()
            if rel_dir in _HYGIENE_ACL_LOCKED_EMPTY_DIRS:
                acl_locked_empty_dirs_present.append(rel_dir)
            else:
                unexpected_empty_dirs.append(rel_dir)
            return
        for ent in entries:
            ep = Path(ent.path)
            if ent.is_dir(follow_symlinks=False):
                walk_tree(ep)
            elif ent.is_file(follow_symlinks=False):
                rel = ep.relative_to(repo_root).as_posix()
                total_docs_files += 1
                if rel in tracked_docs:
                    tracked_docs_files += 1
                elif rel in _HYGIENE_ACL_LOCKED_PYC:
                    acl_locked_pyc_present.append(rel)
                elif rel.startswith("docs/evaluation/geometry/runs/") and not rel.startswith(
                    "docs/evaluation/geometry/runs/hybrid-independent-h1/"
                ):
                    acl_locked_ignored_files_present.append(rel)
                try:
                    sz = ep.stat(follow_symlinks=False).st_size
                except PermissionError:
                    if ep.suffix == ".pyc" and rel not in _HYGIENE_ACL_LOCKED_PYC:
                        unexpected_pyc.append(rel)
                    continue
                total_docs_bytes += sz
                if ep.suffix == ".pyc" and rel not in _HYGIENE_ACL_LOCKED_PYC:
                    unexpected_pyc.append(rel)
                if rel.startswith("docs/evaluation/geometry/runs/") and sz > 1_048_576:
                    if rel not in _HYGIENE_ALLOWED_LARGE_RUN_FILES:
                        unexpected_large_run_files.append(rel)
                if ent.name.startswith("REPORT") or ent.name.startswith("HANDOFF") or ent.name in (
                    "run.json",
                    "BROWSER_EVIDENCE.json",
                ):
                    if rel not in _HYGIENE_ALLOWED_REPORT_ARTIFACTS:
                        unexpected_report_artifacts.append(rel)

    if docs_dir.is_dir():
        walk_tree(docs_dir)

    acl_locked_leftovers = {
        "run_dirs_count": len(acl_locked_run_dirs_present),
        "empty_dirs_count": len(acl_locked_empty_dirs_present),
        "pyc_files_count": len(acl_locked_pyc_present),
        "ignored_files_count": len(acl_locked_ignored_files_present),
        "total_items_present": (
            len(acl_locked_empty_dirs_present)
            + len(acl_locked_pyc_present)
            + len(acl_locked_ignored_files_present)
        ),
        "run_dirs": sorted(acl_locked_run_dirs_present),
        "empty_dirs": sorted(acl_locked_empty_dirs_present),
        "pyc_files": sorted(acl_locked_pyc_present),
        "ignored_files": sorted(acl_locked_ignored_files_present),
    }
    filesystem_clean = (
        acl_locked_leftovers["run_dirs_count"] == 0
        and acl_locked_leftovers["total_items_present"] == 0
    )

    exceeds_file_ceiling = total_docs_files > eff_max_files
    exceeds_byte_ceiling = total_docs_bytes > eff_max_bytes
    valid = (
        len(unexpected_pyc) == 0
        and len(unexpected_empty_dirs) == 0
        and len(unexpected_run_dirs) == 0
        and len(unexpected_large_run_files) == 0
        and len(unexpected_report_artifacts) == 0
        and not exceeds_file_ceiling
        and not exceeds_byte_ceiling
    )
    return {
        "valid": valid,
        "filesystem_clean": filesystem_clean,
        "tracked_docs_files": tracked_docs_files,
        "total_docs_files": total_docs_files,
        "total_docs_bytes": total_docs_bytes,
        "max_docs_files": eff_max_files,
        "max_docs_bytes": eff_max_bytes,
        "exceeds_file_ceiling": exceeds_file_ceiling,
        "exceeds_byte_ceiling": exceeds_byte_ceiling,
        "unexpected_pyc": sorted(unexpected_pyc),
        "unexpected_empty_dirs": sorted(unexpected_empty_dirs),
        "unexpected_run_dirs": sorted(unexpected_run_dirs),
        "unexpected_large_run_files": sorted(unexpected_large_run_files),
        "unexpected_report_artifacts": sorted(unexpected_report_artifacts),
        "acl_locked_leftovers": acl_locked_leftovers,
    }


def audit_workspace_resources(repo_root: Path) -> dict[str, Any]:
    """Tàn dư và dung lượng mà `docs/development/storage.md §4` buộc báo cáo sau mỗi nhiệm vụ.

    Chỉ báo cáo: đây là trạng thái của máy, không phải của commit, nên không làm audit đỏ."""
    import shutil

    stray = [n for n in ("algosim.db", "node_modules", ".pytest_cache", "test-results") if (repo_root / n).exists()]
    listing = subprocess.run(
        ["git", "worktree", "list", "--porcelain"], cwd=repo_root, capture_output=True, text=True, encoding="utf-8"
    ).stdout
    registered = {Path(ln[9:]).resolve() for ln in listing.splitlines() if ln.startswith("worktree ")}
    for home in (repo_root / ".superpowers" / "worktrees", repo_root / ".worktrees"):
        if home.is_dir():
            stray += [p.relative_to(repo_root).as_posix() for p in home.iterdir() if p.resolve() not in registered]
    return {
        "clean": not stray and "\nprunable" not in listing,
        "stray": sorted(stray),
        "registered_worktrees": len(registered),
        "prunable_worktrees": listing.count("\nprunable"),
        "free_gb": round(shutil.disk_usage(repo_root).free / 1024**3, 1),
    }


_DECOUPLING_ALLOWED_PREFIXES: tuple[str, ...] = (
    "docs/evaluation/geometry/holdout",
    "docs/evaluation/geometry/HOLDOUT_PROTOCOL.md",
    "docs/evaluation/geometry/runs/hybrid-independent-h1",
    "docs/evaluation/geometry/photo-problem-to-scene/model-variance-evidence-provenance-repair",
)

_DECOUPLING_SKIP_FILES: frozenset[str] = frozenset(
    {
        "backend/tests/geometry/test_docs_information_architecture.py",
        # Negative blocklist guard asserting retired docs/evaluation paths do NOT exist.
        "backend/tests/test_repository_structure_guards.py",
    }
)


def _python_docstring_linenos(src: str) -> set[int]:
    import ast

    doc_lines: set[int] = set()
    try:
        tree = ast.parse(src)
    except SyntaxError:
        return doc_lines
    for node in ast.walk(tree):
        if isinstance(node, (ast.Module, ast.ClassDef, ast.FunctionDef, ast.AsyncFunctionDef)) and node.body:
            first = node.body[0]
            if isinstance(first, ast.Expr) and isinstance(first.value, ast.Constant) and isinstance(first.value.value, str):
                end_ln = getattr(first, "end_lineno", first.lineno) or first.lineno
                for ln in range(first.lineno, end_ln + 1):
                    doc_lines.add(ln)
    return doc_lines


def audit_runtime_docs_decoupling(repo_root: Path) -> dict[str, Any]:
    """Chặn mã sản phẩm và kiểm thử đọc/import fixture từ `docs/evaluation/geometry/runs/` hay probe cũ ngoài allowlist bảo vệ."""
    violations: list[dict[str, Any]] = []
    scanned = 0
    allowed_roots_only = {
        "docs/evaluation/geometry",
        "docs/evaluation/geometry/holdout",
        "docs/evaluation/geometry/HOLDOUT_PROTOCOL.md",
    }
    # `backend/*.py` too: top-level test helpers (geometry_regression_fixtures.py) are imported by tests (C176 takeover).
    for area in ("backend/app", "backend/tests", "frontend/src", "backend"):
        base = repo_root / area
        if not base.is_dir():
            continue
        for fp in sorted(base.glob("*.py") if area == "backend" else base.rglob("*")):
            if not fp.is_file() or fp.suffix.lower() not in {".py", ".ts", ".tsx", ".js", ".mjs", ".cjs"}:
                continue
            if "node_modules" in fp.parts or "__pycache__" in fp.parts:
                continue
            rel = fp.relative_to(repo_root).as_posix()
            if rel in _DECOUPLING_SKIP_FILES:
                continue
            scanned += 1
            txt = fp.read_text(encoding="utf-8", errors="ignore")
            doc_lines = _python_docstring_linenos(txt) if fp.suffix.lower() == ".py" else set()
            lines = txt.splitlines()
            for idx, line in enumerate(lines, 1):
                if idx in doc_lines:
                    continue
                stripped = line.strip()
                if stripped.startswith(("#", "//", "*")):
                    continue
                for m in re.finditer(r"docs/evaluation/geometry(?:/[A-Za-z0-9_.\-]+)*", line):
                    hit = m.group(0)
                    if hit in allowed_roots_only:
                        continue
                    if any(hit == p or hit.startswith(p + "/") for p in _DECOUPLING_ALLOWED_PREFIXES):
                        continue
                    ctx_win = "\n".join(lines[max(0, idx - 3):min(len(lines), idx + 2)])
                    if "git" in ctx_win and ("show" in ctx_win or "ls-tree" in ctx_win):
                        continue
                    violations.append({"file": rel, "line": idx, "path": hit})
                if '"runs"' in line or "'runs'" in line:
                    ctx_win = "\n".join(lines[max(0, idx - 4):min(len(lines), idx + 2)])
                    if all(tok in ctx_win for tok in ("docs", "evaluation", "geometry", "runs")):
                        if any(tok in ctx_win for tok in ("hybrid-independent-h1", "git", "show")):
                            continue
                        violations.append({"file": rel, "line": idx, "path": "split-path:docs/evaluation/geometry/runs"})

    return {
        "valid": len(violations) == 0,
        "scanned_files": scanned,
        "violation_count": len(violations),
        "violations": violations,
    }


#: Tệp nguồn niêm phong mà chính script có nhiệm vụ cập nhật — không phải kết quả của một lượt chạy.
_SCRIPT_WRITES_SOURCE: frozenset[str] = frozenset(
    {"backend/scripts/export_semantic_program_schema.py", "backend/scripts/ingest_holdout_batch.py", "backend/scripts/seal_geometry_holdout.py"}
)
_TRACKED_OUTPUT_AREAS = ("fixtures", "docs")


def _py_script_path_faults(src: str, repo_root: Path) -> list[tuple[int, str]]:
    import ast

    def segments(node: ast.AST) -> list[str | None]:
        if isinstance(node, ast.BinOp) and isinstance(node.op, ast.Div):
            return segments(node.left) + segments(node.right)
        if isinstance(node, ast.Constant) and isinstance(node.value, str):
            return [s for s in node.value.split("/") if s]
        return [None]

    def names(node: ast.AST) -> set[str]:
        return {n.id for n in ast.walk(node) if isinstance(n, ast.Name)}

    tree = ast.parse(src)
    faults: list[tuple[int, str]] = []
    nested: set[int] = set()
    for node in ast.walk(tree):
        if not (isinstance(node, ast.BinOp) and isinstance(node.op, ast.Div)) or id(node) in nested:
            continue
        nested |= {id(n) for n in ast.walk(node)}
        segs = segments(node)
        if "docs" not in segs:
            continue
        tail = segs[segs.index("docs"):]
        rel = "/".join(tail[: tail.index(None)] if None in tail else tail)
        run = re.match(r"docs/evaluation/geometry/runs/([^/]+)", rel)
        if (run and run.group(1) != "hybrid-independent-h1") or not (repo_root / rel).exists():
            faults.append((node.lineno, f"retired path {rel}"))

    tracked: set[str] = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Assign) and isinstance(node.targets[0], ast.Name) and isinstance(node.value, (ast.BinOp, ast.Call)):
            used = names(node.value)
            segs = {s for n in ast.walk(node.value) if isinstance(n, ast.Constant) and isinstance(n.value, str) for s in n.value.split("/")}
            if "resolve_script_out_dir" not in used and (segs & set(_TRACKED_OUTPUT_AREAS) or used & tracked):
                tracked.add(node.targets[0].id)
    for node in ast.walk(tree):
        target: ast.AST | None = None
        if isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute) and node.func.attr in {"write_text", "write_bytes", "mkdir"}:
            target = node.func.value
        elif isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and "write" in node.func.id and node.args:
            target = node.args[0]
        elif isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute) and node.func.attr == "add_argument":
            option = node.args[0].value if node.args and isinstance(node.args[0], ast.Constant) else ""
            if "out" in str(option):
                target = next((k.value for k in node.keywords if k.arg == "default"), None)
        if target is not None and names(target) & tracked:
            faults.append((target.lineno, f"writes into the checkout via {sorted(names(target) & tracked)[0]}"))
    return faults


def _js_script_path_faults(src: str) -> list[tuple[int, str]]:
    tracked: set[str] = set()
    for m in re.finditer(r"^(?:export )?const (\w+) = (.*?);\s*$", src, re.M | re.S):
        expr = m.group(2)
        if "=>" in expr or "readFileSync" in expr or "readdirSync" in expr:
            continue
        if re.search(r'["\'/](?:%s)["\'/]' % "|".join(_TRACKED_OUTPUT_AREAS), expr) or tracked & set(re.findall(r"\w+", expr)):
            tracked.add(m.group(1))
    faults = []
    for m in re.finditer(r"(?:writeFileSync|mkdirSync|\.screenshot)\(([^;\n]*)", src):
        hit = tracked & set(re.findall(r"\w+", m.group(1)))
        if hit:
            faults.append((src.count("\n", 0, m.start()) + 1, f"writes into the checkout via {sorted(hit)[0]}"))
    return faults


def audit_script_outputs(repo_root: Path) -> dict[str, Any]:
    """Script không trỏ tới `docs/` đã gỡ và không ghi kết quả vào `docs/` hay fixture được track.

    Kết quả đi qua `eval_tools/output_paths.py` (Python) hoặc `scripts/evidence.mjs::scriptRunDir` (Node)."""
    violations: list[dict[str, Any]] = []
    scanned = 0
    for area, suffix in (("backend/scripts", ".py"), ("frontend/scripts", ".mjs")):
        for fp in sorted((repo_root / area).rglob(f"*{suffix}")):
            rel = fp.relative_to(repo_root).as_posix()
            if "node_modules" in fp.parts or fp.name.endswith(".node-test.mjs"):
                continue
            scanned += 1
            src = fp.read_text(encoding="utf-8-sig")
            for line, why in _py_script_path_faults(src, repo_root) if suffix == ".py" else _js_script_path_faults(src):
                if rel in _SCRIPT_WRITES_SOURCE and why.startswith("writes"):
                    continue
                violations.append({"file": rel, "line": line, "why": why})
    return {"valid": not violations, "scanned_files": scanned, "violations": violations}


#: Gốc đường dẫn đã di chuyển/hợp nhất: tham chiếu tới chúng trong tài liệu sống phải còn trỏ đúng (trừ tham chiếu lịch sử `<sha>:...`).
MIGRATED_PATH_ROOTS = (
    "docs/evaluation/geometry/",
    "docs/research/",
    "backend/tests/fixtures/",
    "frontend/tests/fixtures/",
    "tests/fixtures/",
    "backend/scripts/eval_tools/",
)
#: Tài liệu sống được quét (báo cáo lịch sử dưới `docs/evaluation/geometry/` là bất biến, không quét).
LIVING_DOC_GLOBS = (
    "AGENTS.md", "docs/*.md", "docs/architecture/*", "docs/reference/*", "docs/development/*",
    "docs/frontend/*", "docs/deployment/*", "docs/evaluation/*.md",
)


def audit_living_doc_path_refs(repo_root: Path, file_paths: list[Path] | None = None) -> dict[str, Any]:
    """Đường dẫn (kể cả trong backtick, không chỉ link Markdown) tới các gốc đã di chuyển phải tồn tại.

    `<sha>:đường/dẫn` là tham chiếu lịch sử git — hợp lệ khi đối tượng có trong commit ấy."""
    if file_paths is None:
        file_paths = sorted({p for g in LIVING_DOC_GLOBS for p in repo_root.glob(g) if p.is_file()})
    roots = "|".join(re.escape(r) for r in MIGRATED_PATH_ROOTS)
    pattern = re.compile(rf"(?<![A-Za-z0-9_/\-])(?:(?P<sha>[0-9a-f]{{7,40}}):)?(?P<path>(?:{roots})[A-Za-z0-9_./\-]*)")
    dangling: list[dict[str, str]] = []
    checked = 0
    for f_path in file_paths:
        try:
            content = f_path.read_text(encoding="utf-8", errors="ignore")
        except OSError:
            continue
        for m in pattern.finditer(content):
            ref = m.group("path").rstrip(".,;:)")
            if any(ch in ref for ch in "*<{"):
                continue
            checked += 1
            if m.group("sha"):
                ok = subprocess.run(
                    ["git", "-C", str(repo_root), "cat-file", "-e", f"{m.group('sha')}:{ref.rstrip('/')}"],
                    capture_output=True, check=False,
                ).returncode == 0
            else:
                ok = (repo_root / ref).exists()
            if not ok:
                src = f_path.relative_to(repo_root) if f_path.is_relative_to(repo_root) else f_path
                dangling.append({
                    "source_file": str(src).replace("\\", "/"),
                    "ref": (m.group("sha") + ":" if m.group("sha") else "") + ref,
                })
    return {"refs_checked": checked, "dangling_count": len(dangling), "dangling": dangling, "valid": not dangling}


def run_full_audit(repo_root: Path | None = None) -> dict[str, Any]:
    """Chạy toàn bộ các kiểm tra audit tài liệu sống."""
    if repo_root is None:
        repo_root = get_repo_root()

    ownership = audit_ownership(repo_root)
    links = audit_internal_links(repo_root)
    issues = audit_open_issues(repo_root)
    next_action = audit_canonical_next_action(repo_root)
    stable_mutable = audit_stable_mutable_separation(repo_root)
    secrets = audit_secret_scan(repo_root)
    layout = audit_docs_layout(repo_root)
    hygiene = audit_docs_hygiene(repo_root)
    decoupling = audit_runtime_docs_decoupling(repo_root)
    path_refs = audit_living_doc_path_refs(repo_root)
    script_outputs = audit_script_outputs(repo_root)

    overall_valid = (
        ownership["valid"]
        and links["valid"]
        and issues["valid"]
        and next_action["valid"]
        and stable_mutable["valid"]
        and secrets["valid"]
        and layout["valid"]
        and hygiene["valid"]
        and decoupling["valid"]
        and path_refs["valid"]
        and script_outputs["valid"]
    )

    return {
        "STATUS": "PASS" if overall_valid else "FAIL",
        "OWNERSHIP": ownership,
        "LINKS": links,
        "OPEN_ISSUES": issues,
        "CANONICAL_NEXT_ACTION": next_action,
        "STABLE_MUTABLE": stable_mutable,
        "SECRET_SCAN": secrets,
        "DOCS_LAYOUT": layout,
        "DOCS_HYGIENE": hygiene,
        "WORKSPACE_RESOURCES": audit_workspace_resources(repo_root),
        "RUNTIME_DOCS_DECOUPLING": decoupling,
        "LIVING_DOC_PATH_REFS": path_refs,
        "SCRIPT_OUTPUTS": script_outputs,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Audit Docs Information Architecture")
    parser.add_argument("--json", action="store_true", help="Xuất kết quả định dạng JSON")
    args = parser.parse_args()

    repo_root = get_repo_root()
    res = run_full_audit(repo_root)

    if args.json:
        print(json.dumps(res, indent=2, ensure_ascii=False))
    else:
        print(f"=== DOCS INFORMATION ARCHITECTURE AUDIT: {res['STATUS']} ===")
        print(f"- Ownership domains valid: {res['OWNERSHIP']['valid']} ({res['OWNERSHIP']['domains_total']} domains)")
        print(f"- Internal links broken: {res['LINKS']['broken_link_count']}")
        print(f"- OPEN_ISSUES valid: {res['OPEN_ISSUES']['valid']}")
        print(f"- Next action canonical: {res['CANONICAL_NEXT_ACTION']['valid']}")
        print(f"- Stable/mutable separation: {res['STABLE_MUTABLE']['valid']}")
        print(f"- Secret leaks: {res['SECRET_SCAN']['leak_count']}")
        lay = res["DOCS_LAYOUT"]
        print(f"- Docs root closed list: {lay['valid']} ({lay['root_doc_count']} root docs, "
              f"{lay['catalog_count']} catalogued, unclassified {lay['unclassified']})")
        hyg = res["DOCS_HYGIENE"]
        acl = hyg["acl_locked_leftovers"]
        print(
            f"- Docs tracked hygiene (no new bloat): {hyg['valid']} "
            f"({hyg['tracked_docs_files']} tracked / {hyg['total_docs_files']} on-disk)"
        )
        print(
            f"- Docs filesystem clean (OS ACL leftovers): {hyg['filesystem_clean']} "
            f"(run_dirs={acl['run_dirs_count']}, empty_dirs={acl['empty_dirs_count']}, "
            f"pyc={acl['pyc_files_count']}, ignored_files={acl['ignored_files_count']})"
        )
        wr = res["WORKSPACE_RESOURCES"]
        print(f"- Workspace resources clean: {wr['clean']} (free {wr['free_gb']} GB, worktrees {wr['registered_worktrees']}, "
              f"stray {wr['stray']})")
        print(f"- Runtime docs decoupling: {res['RUNTIME_DOCS_DECOUPLING']['valid']}")
        print(f"- Living doc path refs: {res['LIVING_DOC_PATH_REFS']['valid']} ({res['LIVING_DOC_PATH_REFS']['refs_checked']} checked)")
        so = res["SCRIPT_OUTPUTS"]
        print(f"- Script outputs stay outside the checkout: {so['valid']} ({so['scanned_files']} scripts)")
        for v in so["violations"]:
            print(f"    {v['file']}:{v['line']} {v['why']}")

    return 0 if res["STATUS"] == "PASS" else 1


if __name__ == "__main__":
    sys.exit(main())
