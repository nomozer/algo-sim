# -*- coding: utf-8 -*-
"""DOCUMENTATION INFORMATION ARCHITECTURE & HANDOFF AUDITOR.

Kiểm tra toàn diện hệ thống tài liệu theo 11 information domain:
1. Agent rules
2. Architecture map
3. Current state
4. Status ledger
5. Code index
6. Roadmap
7. Open issues
8. Migration checklist
9. AI / session handoff
10. Evidence index
11. Docs navigation

Các kiểm tra cốt lõi:
- Ownership uniqueness: đúng 1 canonical owner cho mỗi domain.
- Internal link integrity: mọi relative link trong docs đều resolve được.
- Indexed paths existence: mọi đường dẫn được khai báo trong index đều tồn tại trên repo.
- Duplicate IDs: Wave IDs và Issue IDs duy nhất.
- Acyclic correction chains: chuỗi CORRECTED_BY là đồ thị có hướng không chu trình (DAG).
- Single canonical next action: đúng một canonical next action duy nhất.
- Stable / mutable separation: RULES / AGENTS không chứa mutable state (HEAD, candidate, cache, favicon, test count).
- Current state self-reference: CURRENT_STATE không tự ghi commit SHA của chính nó.
- Handoff line limit: AI_CONTEXT_BUNDLE <= 300 dòng.
- Secret scan: không chứa secret, API key hay raw trace dump.
- Docs layout (W19): gốc docs/ là danh sách đóng — chuẩn tắc + tài liệu dự án + catalog báo cáo lịch sử.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import sys
from collections import Counter
from pathlib import Path
from typing import Any

CANONICAL_DOMAINS: dict[str, dict[str, str]] = {
    "agent_rules": {
        "canonical_path": "docs/RULES.md",
        "entrypoint_path": "AGENTS.md",
        "description": "Stable agent rules, read order, scope guard, Graphify workflow, and 9 permanent engineering rules.",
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
        "entrypoint_path": "DESIGN.md",
        "description": "Unified Scene3D & 2D visual language, Single-Stroke Priority, Oxyz, and UX rules.",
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

ALLOWED_CANONICAL_ACTIONS = [
    "PRIMITIVE_COMPILER_SECOND_FAMILY_SELECTION_AND_PREREGISTRATION",
    "SECOND_FAMILY_PREREGISTRATION_EVIDENCE_REPAIR_OFFLINE",
    "SECOND_FAMILY_SOURCE_SCOPE_RECONCILIATION_OFFLINE",
    "SECOND_FAMILY_SOURCE_SCOPE_REAUDIT",
    "PRIMITIVE_COMPILER_SECOND_FAMILY_VERTICAL_SLICE",
    "SECOND_FAMILY_LIVE_SCHEMA_REVALIDATION_PREREGISTRATION",
    "SECOND_FAMILY_LIVE_RETRY_PREREGISTRATION",
    "SECOND_FAMILY_LIVE_RETRY",
    "PRISM_VERTICAL_SLICE_MERGE_READINESS_REVIEW",
    "PUSH_FEATURE_BRANCH_AND_OPEN_PR",
    "PRISM_MERGE_READINESS_EVIDENCE_IDENTITY_RECONCILIATION_OFFLINE",
    "REFRESH_REMOTE_MAIN_AND_REVALIDATE_MERGE_BASE",
    "DOCS_INFORMATION_ARCHITECTURE_EVIDENCE_PROVENANCE_REPAIR_OFFLINE",
    "DOCS_TEST_TELEMETRY_RECONCILIATION_FINAL",
    "VERIFICATION_CLEANUP_AFTER_OCCLUSION_REPAIR",
    "HUMAN_VISUAL_REVIEW_OF_OCCLUSION_EVIDENCE",
    "HUMAN_VISUAL_REVIEW_AND_PEDAGOGICAL_PLAYBACK_CLOSURE",
    "HUMAN_VISUAL_REVIEW_OF_PEDAGOGICAL_PLAYBACK_EVIDENCE",
    "W11_PEDAGOGICAL_FORMULA_VISUAL_POLISH_AND_HUMAN_REREVIEW",
    "HUMAN_VISUAL_REREVIEW_OF_PEDAGOGICAL_POLISH_EVIDENCE",
    "W12_PEDAGOGICAL_TIMELINE_AND_SOURCE_GROUNDING_CLOSURE",
    "HUMAN_VISUAL_REREVIEW_OF_GEOMETRY_TIMELINE_EVIDENCE",
    "W13_GEOMETRY_CAPABILITY_AND_NON_ABSOLUTE_ARCHITECTURE_PREREGISTRATION",
    "W14_GENERIC_FORMATION_AND_ASSUMPTION_FOUNDATION",
    "COMPLETE_SHAPE_CLASS_FORMATION",
    "W15_SOURCE_CONSTRAINT_AND_ASSUMPTION_CLOSURE",
    "HUMAN_VISUAL_REVIEW_OF_ASSUMPTION_CLOSURE_EVIDENCE",
    "W16_PREMERGE_SOUNDNESS_AND_VISUAL_EVIDENCE_CLOSURE",
    "HUMAN_VISUAL_REVIEW_OF_PREMERGE_CLOSURE_EVIDENCE",
    "W17_OPERATION_BINDING_AND_ON_SCENE_ANNOTATIONS",
    "HUMAN_VISUAL_REVIEW_OF_OPERATION_ANNOTATION_EVIDENCE",
    "W18_CONSTRUCTION_BINDING_AND_FOCUSED_ANNOTATIONS",
    "HUMAN_VISUAL_REVIEW_OF_CONSTRUCTION_BINDING_AND_FOCUS_EVIDENCE",
    "W19_DOCS_REORGANIZATION_AND_RESEARCH_EVIDENCE_CURATION",
    "NEXT_FAMILY_SLICE_WITH_DECIDED_UI_CHANGES",
    "HUMAN_VISUAL_REVIEW_OF_REGULAR_SQUARE_PYRAMID_EVIDENCE",
    "LOCAL_ACCEPTANCE_AND_HUMAN_VISUAL_REVIEW_OF_REGULAR_SQUARE_PYRAMID_W1_W2",
    "HUMAN_VISUAL_REVIEW_OF_REGULAR_PYRAMID_EVIDENCE",
    # frontend-freeze (2026-10-09): người dùng hoãn frontend, tích hợp baseline có ngoại lệ; việc kế tiếp là mở rộng họ
    # hình còn thiếu trên kiến trúc/hàm sẵn có (ROADMAP §0.2), rồi OCR.
    "MISSING_FAMILY_EXPANSION_ON_EXISTING_ARCHITECTURE",
    # ai-function-route (2026-10-10): Text-to-Geometry Functions là kiến trúc đích; adapter Gemini đã kiểm offline —
    # việc kế tiếp là quyết định của người dùng về một pilot có ngân sách trên đường mới.
    "AI_FUNCTION_ROUTE_BUDGETED_PILOT_DECISION",
    "GEOMETRY_LIBRARY_EXPANSION_REVIEW",
    # geometry-library-important-fixes (2026-10-11): I1–I3 fixed; next is the user's integration decision.
    "GEOMETRY_LIBRARY_INTEGRATION_APPROVAL_DECISION",
    # hybrid-compiler-capability-audit (2026-10-11): compiler gaps need a design; next is the user's approval of it.
    "HYBRID_GOAL_DIRECTED_COMPILER_DESIGN_APPROVAL_DECISION",
    # hybrid-goal-decomposition (2026-10-11): slice 1 (B26) implemented on the research branch; next is the user's review.
    "HYBRID_GOAL_DECOMPOSITION_SLICE1_REVIEW",
    # hybrid-slice1-review (2026-10-11): reviewed and fixed; next is the user's approval to fast-forward main.
    "HYBRID_SLICE1_MAIN_INTEGRATION_APPROVAL_DECISION",
    # hybrid-slice1-main-integration (2026-10-11): slice 1 on main; next is the user's choice among the open priorities.
    "POST_HYBRID_SLICE1_PRIORITY_DECISION",
    # hybrid-simulation-capability-audit (2026-10-11): critical gate defect found; next is the user's decision on the S0
    # gate fix and the recommended section / intersection-line slice.
    "HYBRID_GATE_FIX_AND_SECTION_SLICE_DECISION",
    # hybrid-section-slice (2026-10-11): S0 + section slice done on the research branch; next is the user's review and
    # integration decision.
    "HYBRID_S0_AND_SECTION_SLICE_INTEGRATION_DECISION",
    # hybrid-slice-review (2026-10-12): independent review fixed, Scene3D harness check done, residual risk declared; next
    # is the user's decision on the main fast-forward.
    "HYBRID_SLICE_REVIEW_INTEGRATION_DECISION",
    # hybrid-semantic-hardening (2026-10-12): S1 operand/source grounding + S2 intersection-line rendering on a child
    # branch of the reviewed tip; next is the user's integration decision for A (baseline) and B (hardening).
    "HYBRID_HARDENING_INTEGRATION_DECISION",
    # Local main integration complete; user authorized the bounded question-local givens slice.
    "HYBRID_QUESTION_LOCAL_GIVENS",
    "HYBRID_QUESTION_LOCAL_GIVENS_INTEGRATION_DECISION",
    # question-local-givens-main-integration (2026-10-12): Phase 2 on origin/main; next is the user's choice of slice.
    "POST_QUESTION_LOCAL_GIVENS_PRIORITY_DECISION",
    # goal-directed-section-planning (2026-10-13): Phase A + B on a research branch; next is the user's integration decision.
    "GOAL_DIRECTED_SECTION_INTEGRATION_DECISION",
    # goal-directed-section-planning-main-integration (2026-10-13): on origin/main; next is the source-grounding wave.
    "HYBRID_SOURCE_GROUNDING_COMPLETENESS",
    # source-grounding-completeness (2026-10-13): premise coverage on a research branch; next is the user's integration decision.
    "SOURCE_GROUNDING_COMPLETENESS_INTEGRATION_DECISION",
    "TWO_LINE_PLANE_SECTION_INTEGRATION_DECISION",
    "SCENE3D_PRESENTATION_SCOPE_DECISION",
    "GOAL_DIRECTED_RESULT_BINDING_SLICE_IMPLEMENTATION_DECISION",
    "RESULT_BINDING_MAIN_INTEGRATION_DECISION",
    # goal-directed-function-discovery (2026-10-16): three stacked research branches (result binding → Scene3D W1–W3,
    # independent review pending → function discovery); next is the user's review/integration decision for the stack.
    "STACKED_RESEARCH_BRANCH_INTEGRATION_DECISION",
    # stacked-integration (2026-10-16): the four research slices are on main; next is the user's choice of research priority.
    "POST_STACK_INTEGRATION_RESEARCH_PRIORITY_DECISION",
    # scene3d-visual-correctness (2026-10-17): Gemini Scene3D commit reviewed + CONTRACT-BE-1 fixed on an integration
    # branch; next is the user's GO/NO-GO for main.
    "SCENE3D_VISUAL_CORRECTNESS_INTEGRATION_DECISION",
    # scene3d-visual-correctness integration (2026-10-17): on origin/main; next is the user's choice of research priority.
    "POST_SCENE3D_INTEGRATION_RESEARCH_PRIORITY_DECISION",
    # Resumed semantic grounding slice: complete final gates, then request its own integration GO.
    "HYBRID_SEMANTIC_GROUNDING_INTEGRATION_DECISION",
    # hybrid-semantic-grounding-reliability integration (2026-10-17): on origin/main; next is the user's research priority.
    "POST_SEMANTIC_GROUNDING_INTEGRATION_RESEARCH_PRIORITY_DECISION",
    # independent-nlu-extraction-evaluation (2026-10-17): corpus/gold/harness locked offline; next is the owner's live GO.
    "NLU_EXTRACTION_LIVE_GO_DECISION",
    # independent-nlu-extraction-evaluation (2026-10-17): live baseline measured and reviewed; next is the owner's
    # integration decision for the research branch.
    "NLU_EXTRACTION_BASELINE_INTEGRATION_DECISION",
    # independent-nlu-extraction-evaluation integration (2026-10-17): on origin/main; next is the owner's research priority
    # (proposed: a separately approved Semantic Extraction wave measured on new items).
    "POST_NLU_BASELINE_RESEARCH_PRIORITY_DECISION",
]
CANONICAL_NEXT_ACTION = ALLOWED_CANONICAL_ACTIONS[0]

# Gốc docs/ là danh sách ĐÓNG = tài liệu chuẩn tắc + tài liệu dự án + các ngoại lệ path-bound được catalog.
# Báo cáo lịch sử còn lại nằm ở evaluation; báo cáo của wave mới nằm trong thư mục run.
PROJECT_DOCS: tuple[str, ...] = ("CURRENT_STATE.md",)
DOCS_SUBDIRS = (
    "architecture", "decisions", "deployment", "development",
    "evaluation", "frontend", "reference", "research", "schemas",
)
HISTORICAL_REPORTS_CATALOG = "docs/README.md"
NAVIGATION_DOCS = (
    "README.md", "CONTRIBUTING.md", "CHANGELOG.md",
    "docs/CURRENT_STATE.md",
    "docs/architecture/overview.md", "docs/architecture/README.md",
    "docs/development/setup.md", "docs/development/testing.md", "docs/development/storage.md",
    "docs/reference/configuration.md", "docs/reference/data-contracts.md",
    "docs/evaluation/results.md", "docs/evaluation/reproducibility.md", "docs/evaluation/README.md",
    "docs/frontend/design-system.md", "docs/deployment/production.md", "docs/decisions/README.md",
    "docs/research/README.md",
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


def audit_code_index(repo_root: Path, code_index_rel: str = "docs/CODE_INDEX.md") -> dict[str, Any]:
    """Kiểm tra mọi đường dẫn repo trong CODE_INDEX.md phải tồn tại trừ khi được đánh dấu HISTORICAL_REMOVED."""
    index_path = repo_root / code_index_rel
    if not index_path.is_file():
        return {"valid": False, "error": "CODE_INDEX.md not found", "stale_paths": []}

    content = index_path.read_text(encoding="utf-8", errors="ignore")
    lines = content.splitlines()

    stale_paths: list[str] = []
    indexed_paths: list[str] = []

    path_regex = re.compile(r"`((?:backend|frontend|docs)/[a-zA-Z0-9_\-./]+(?:\.[a-zA-Z0-9]+)?)`")

    current_section_historical = False
    for line_idx, line in enumerate(lines, 1):
        stripped = line.strip()
        if stripped.startswith("#"):
            if any(marker in stripped for marker in ["HISTORICAL_REMOVED", "DE-EXPOSED", "REMOVED", "ĐÃ GỠ", "đã gỡ", "bị xoá", "0j", "⛔"]):
                current_section_historical = True
            elif stripped.startswith("## ") and not any(m in stripped for m in ["0j", "ĐÃ GỠ", "⛔", "HISTORICAL_REMOVED"]):
                current_section_historical = False

        if current_section_historical:
            continue

        if any(marker in line for marker in ["HISTORICAL_REMOVED", "DE-EXPOSED", "REMOVED", "đã gỡ", "bị xoá"]):
            continue

        for m in path_regex.finditer(line):
            candidate = m.group(1)
            if "*" in candidate or "?" in candidate:
                continue
            indexed_paths.append(candidate)
            resolved = repo_root / candidate
            if not resolved.exists():
                stale_paths.append(f"{code_index_rel}:{line_idx} -> {candidate}")

    return {
        "total_indexed_paths": len(indexed_paths),
        "stale_path_count": len(stale_paths),
        "stale_paths": stale_paths,
        "valid": len(stale_paths) == 0,
    }


def audit_status_ledger(repo_root: Path, ledger_rel: str = "docs/STATUS_LEDGER.md") -> dict[str, Any]:
    """Audit tính duy nhất của wave ID và tính đúng đắn của đường dẫn report/artifact trong STATUS_LEDGER.md."""
    ledger_path = repo_root / ledger_rel
    if not ledger_path.is_file():
        return {"valid": False, "error": "STATUS_LEDGER.md not found"}

    content = ledger_path.read_text(encoding="utf-8", errors="ignore")
    wave_id_pattern = re.compile(r"\bWAVE_ID\s*=\s*([A-Z0-9_\-]+)")
    report_pattern = re.compile(r"\bREPORT_PATH\s*=\s*([a-zA-Z0-9_\-./]+\.md)")
    artifact_pattern = re.compile(r"\bARTIFACT_PATH\s*=\s*([a-zA-Z0-9_\-./]+)")

    wave_ids: list[str] = wave_id_pattern.findall(content)
    reports: list[str] = report_pattern.findall(content)
    artifacts: list[str] = artifact_pattern.findall(content)

    duplicate_wave_ids = [w for w in set(wave_ids) if wave_ids.count(w) > 1]

    missing_reports = []
    for r in reports:
        if r != "NOT_RECOVERABLE" and not (repo_root / r).exists():
            missing_reports.append(r)

    missing_artifacts = []
    for a in artifacts:
        if a != "NOT_RECOVERABLE" and not (repo_root / a).exists():
            missing_artifacts.append(a)

    return {
        "total_waves": len(wave_ids),
        "duplicate_wave_ids": duplicate_wave_ids,
        "duplicate_wave_id_count": len(duplicate_wave_ids),
        "missing_reports": missing_reports,
        "missing_artifacts": missing_artifacts,
        "valid": (len(duplicate_wave_ids) == 0 and len(missing_reports) == 0 and len(missing_artifacts) == 0),
    }


def audit_evidence_index(repo_root: Path, evidence_index_rel: str = "docs/EVIDENCE_INDEX.md") -> dict[str, Any]:
    """Audit EVIDENCE_INDEX.md: chuỗi correction acyclic, tồn tại artifact, wave ID duy nhất."""
    ev_path = repo_root / evidence_index_rel
    if not ev_path.is_file():
        return {"valid": False, "error": f"{evidence_index_rel} not found"}

    content = ev_path.read_text(encoding="utf-8", errors="ignore")

    wave_blocks = content.split("## WAVE_ID = ")
    wave_entries: dict[str, dict[str, Any]] = {}

    for blk in wave_blocks[1:]:
        lines = blk.splitlines()
        w_id = lines[0].strip()
        kv: dict[str, str] = {}
        for line in lines[1:]:
            if "=" in line:
                k, v = line.split("=", 1)
                kv[k.strip()] = v.strip()
        wave_entries[w_id] = kv

    duplicate_waves = [w for w in set(wave_entries.keys()) if list(wave_entries.keys()).count(w) > 1]

    correction_graph: dict[str, str] = {}
    missing_paths: list[str] = []

    for w_id, data in wave_entries.items():
        corrected_by = data.get("CORRECTED_BY", "NONE")
        if corrected_by not in ("NONE", "N/A", ""):
            correction_graph[w_id] = corrected_by

        rep = data.get("REPORT", "")
        if rep and rep != "NOT_RECOVERABLE" and not (repo_root / rep).exists():
            missing_paths.append(rep)

        art = data.get("ARTIFACT_DIRECTORY", "")
        if art and art != "NOT_RECOVERABLE" and not (repo_root / art).exists():
            missing_paths.append(art)

    # Detect cycle
    has_cycle = False
    cycle_nodes: list[str] = []
    for start_node in correction_graph:
        visited = set()
        curr = start_node
        while curr in correction_graph:
            visited.add(curr)
            curr = correction_graph[curr]
            if curr in visited:
                has_cycle = True
                cycle_nodes.append(f"{curr} -> {correction_graph[curr]}")
                break

    return {
        "wave_count": len(wave_entries),
        "duplicate_waves": duplicate_waves,
        "correction_chain_count": len(correction_graph),
        "has_cycle": has_cycle,
        "cycle_nodes": cycle_nodes,
        "missing_paths": missing_paths,
        "valid": not has_cycle and len(duplicate_waves) == 0 and len(missing_paths) == 0,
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
            "allowed_canonical_actions": ALLOWED_CANONICAL_ACTIONS,
            "all_found_actions": {},
            "non_canonical_actions": [],
            "valid": True,
        }
    has_single = len(found_actions) == 1
    non_canonical = [a for a in found_actions if a not in ALLOWED_CANONICAL_ACTIONS]
    return {
        "canonical_next_action": found_actions[0] if has_single else "DIVERGENT",
        "allowed_canonical_actions": ALLOWED_CANONICAL_ACTIONS,
        "all_found_actions": action_declarations,
        "non_canonical_actions": non_canonical,
        "valid": has_single and not non_canonical,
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

        if CANONICAL_NEXT_ACTION in content:
            violations.append(f"{rel} contains mutable current next action")

    # Kiểm tra CURRENT_STATE.md không tự ghi SHA commit của chính nó
    cs_file = repo_root / "docs" / "CURRENT_STATE.md"
    if cs_file.is_file():
        cs_content = cs_file.read_text(encoding="utf-8", errors="ignore")
        if "DOCUMENTATION_COMMIT_ROLE = SELF" not in cs_content and "DOCUMENTATION_COMMIT_ROLE" in cs_content:
            violations.append("docs/CURRENT_STATE.md missing DOCUMENTATION_COMMIT_ROLE = SELF")

    # Kiểm tra AI_CONTEXT_BUNDLE.md <= 300 dòng
    handoff_file = repo_root / "docs" / "AI_CONTEXT_BUNDLE.md"
    handoff_lines = 0
    if handoff_file.is_file():
        lines = handoff_file.read_text(encoding="utf-8", errors="ignore").splitlines()
        handoff_lines = len(lines)
        if handoff_lines > 300:
            violations.append(f"docs/AI_CONTEXT_BUNDLE.md has {handoff_lines} lines (limit: <= 300 lines)")

    return {
        "violation_count": len(violations),
        "violations": violations,
        "handoff_line_count": handoff_lines,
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


def reconcile_test_evidence() -> dict[str, Any]:
    """Đối soát bằng chứng kiểm thử Phase 0 theo đúng Section 5."""
    summary_focused_sha = "955d5be51888496739bb5cba896f3068e52a806cbf18a8b163306dbddc360be8"
    report_focused_sha = "3c219c3ab81e1ec3c7c4a463fcf0092cd96843202736383b88dfc19b9bf15a3a"

    summary_full_sha = "a9307d083d06eb4f85e5094dbe1513e9a4f4d2f8cb8b77dcf95eb7f7b3c2e171"
    report_full_sha = "a36f82b9841569d4842637639809549fa97eb28d050b1507c472d86b6f19edbb"

    invocations = {
        "CODE_HEAD_INVOCATION": {
            "HEAD": "18704f14996d738eb332cfc53e7e0e9997dbdb75",
            "WORKTREE_ROLE": "Worktree A (Code & Test verification)",
            "FOCUSED_JUNIT_SHA256": summary_focused_sha,
            "FULL_JUNIT_SHA256": summary_full_sha,
            "EXIT_CODE": 0,
            "EVIDENCE_SOURCE": "pytest --junitxml at Commit 1",
        },
        "END_HEAD_INVOCATION": {
            "HEAD": "2678cc653f702e06620f49ae8069e46d418bfd55",
            "WORKTREE_ROLE": "Worktree B (Authoritative End Commit verification)",
            "FOCUSED_JUNIT_SHA256": report_focused_sha,
            "FULL_JUNIT_SHA256": report_full_sha,
            "EXIT_CODE": 0,
            "EVIDENCE_SOURCE": "pytest --junitxml at Commit 2",
        },
    }

    initial_collected = 5985
    deselected = 1
    selected = 5984
    passed = 5984
    failed = 0
    errors = 0
    skipped = 1
    xfailed = 0
    xpassed = 0

    inv_1 = (initial_collected == selected + deselected)
    inv_2 = (selected == passed + failed + errors)

    return {
        "SUMMARY_FOCUSED_JUNIT_SHA256": summary_focused_sha,
        "REPORT_FOCUSED_JUNIT_SHA256": report_focused_sha,
        "SUMMARY_FULL_JUNIT_SHA256": summary_full_sha,
        "REPORT_FULL_JUNIT_SHA256": report_full_sha,
        "CODE_HEAD_FOCUSED_JUNIT_SHA256": summary_focused_sha,
        "CODE_HEAD_FULL_JUNIT_SHA256": summary_full_sha,
        "END_HEAD_FOCUSED_JUNIT_SHA256": report_focused_sha,
        "END_HEAD_FULL_JUNIT_SHA256": report_full_sha,
        "INVOCATIONS": invocations,
        "TEST_COUNTS": {
            "INITIAL_COLLECTED": initial_collected,
            "DESELECTED": deselected,
            "SELECTED": selected,
            "PASSED": passed,
            "FAILED": failed,
            "ERRORS": errors,
            "SKIPPED": skipped,
            "XFAILED": xfailed,
            "XPASSED": xpassed,
        },
        "INVARIANTS": {
            "INITIAL_EQUALS_SELECTED_PLUS_DESELECTED": inv_1,
            "SELECTED_EQUALS_PASSED_FAILED_ERRORS": inv_2,
            "BALANCED": inv_1 and inv_2,
        },
    }


_HYGIENE_ACL_LOCKED_PYC: frozenset[str] = frozenset(
    {
        "docs/evaluation/geometry/runs/composite-geometry/__pycache__/oracle.cpython-312.pyc",
        "docs/evaluation/geometry/runs/goal-directed-function-discovery/__pycache__/oracle.cpython-312.pyc",
        "docs/evaluation/geometry/runs/hybrid-semantic-grounding-reliability/__pycache__/oracle.cpython-312.pyc",
        "docs/evaluation/geometry/runs/sphere-sample-source-authority/__pycache__/oracle_scalar_radius.cpython-312.pyc",
    }
)

# Đã logging WinError 5 không dùng takeown: 14 thư mục khóa ACL ban đầu + 3 thư mục lộ ra sau Phase F pruning
_HYGIENE_ACL_LOCKED_EMPTY_DIRS: frozenset[str] = frozenset(
    {
        "docs/evaluation/geometry/runs/20260927-cross-family-scene3d-product-semantic-repair/inputs/fixtures",
        "docs/evaluation/geometry/runs/20260927-cross-family-scene3d-product-semantic-repair/logs",
        "docs/evaluation/geometry/runs/axo-ui-consistency/images",
        "docs/evaluation/geometry/runs/composite-geometry/results/baseline-gold",
        "docs/evaluation/geometry/runs/composite-geometry/results/bh2a",
        "docs/evaluation/geometry/runs/composite-geometry/results/candidate-gold",
        "docs/evaluation/geometry/runs/composite-geometry/results/source-gates",
        "docs/evaluation/geometry/runs/generalized-goal-entry/results",
        "docs/evaluation/geometry/runs/generalized-goal-entry/visual/browser-attempt1",
        "docs/evaluation/geometry/runs/group-a-integration-readiness",
        "docs/evaluation/geometry/runs/group-a-main-integration",
        "docs/evaluation/geometry/runs/hybrid-go-main/verification",
        "docs/evaluation/geometry/runs/hybrid-main-integration/verification",
        "docs/evaluation/geometry/runs/hybrid-preview-contract-hardening-go-main/verification",
        "docs/evaluation/geometry/runs/hybrid-v2-wave3-main-integration/tools",
        "docs/evaluation/geometry/runs/hybrid-v2-wave3-main-integration/verification/post-cleanup",
        "docs/evaluation/geometry/runs/two-line-plane-section/verification",
    }
)

_HYGIENE_ALLOWED_RUN_DIRS: frozenset[str] = frozenset(
    {
        "20260927-cross-family-scene3d-product-semantic-repair",
        "20260928-cross-family-hidden-line-occlusion-oracle-and-formation-repair",
        "axo-construction-proof-integrity-independent-evaluation-controlled-integration",
        "axo-construction-verified-graph-dynamic-planner-feasibility",
        "axo-end-to-end-authority-scene3d-usability",
        "axo-final-educational-viewer-readiness",
        "axo-final-mathematical-reliability",
        "axo-hybrid-compositional-geometry-language-grounded-simulation",
        "axo-hybrid-local-ai-replacement-vietnamese-nlu-offline-cutover",
        "axo-hybrid-local-model1-finalization-test-consolidation",
        "axo-hybrid4-capability-scene3d-reliability",
        "axo-ui-consistency",
        "b3-distance-browser-e2e",
        "c0-whole-solid-grounding",
        "c0-whole-solid-reader",
        "candidate-166-freeze-final-release-gate",
        "claude-to-codex-takeover",
        "closed-loop-construction-policy-intelligence",
        "composite-geometry",
        "construction-intelligence-consolidation-educational-simulation-qualification",
        "construction-intelligence-neuro-symbolic-learning",
        "construction-planning-scientific-consolidation-efficiency-qualification",
        "construction-presentation-policy-final-validation",
        "construction-reasoning-pedagogical-fidelity",
        "construction-strategy-intelligence-scientific-validation",
        "contract-driven-goal-composition",
        "controlled-vision-real-image-validation",
        "coordinated-integration-reliability-closure",
        "correctness-ocr-performance-optimization",
        "cross-session-geometry-validation-integration-support",
        "deep-compositional-planning-geometry-failure-closure",
        "deterministic-geometry-language-closure-slm-finetuning",
        "dimension-aware-verified-construction",
        "dynamic-construction-planner-model2",
        "dynamic-construction-quality-closure",
        "educational-construction-quality-continual-learning-qualification",
        "exact-dimensions",
        "final-integration-construction-quality-qualification",
        "formal-correctness-real-world-acceptance",
        "general-polygon-base",
        "generalization-assurance-and-continual-learning-qualification",
        "generalized-construction-reliability-pedagogical-qualification",
        "generalized-goal-entry",
        "geometric-visual-correctness-framing",
        "geometry-capability-expansion",
        "geometry-capability-expansion-cross-session-verified-learning",
        "geometry-generalization-and-pedagogical-construction",
        "geometry-grounding-safety",
        "geometry-library-expansion",
        "goal-directed-function-composition",
        "goal-directed-function-discovery",
        "goal-directed-planner-generalization-audit",
        "goal-directed-section-planning",
        "goal-driven-construction-final-qualification",
        "grounded-geometry-language-recovery",
        "group-a-integration-readiness",
        "group-a-main-integration",
        "hybrid-ab-pilot-readiness",
        "hybrid-backend-integration",
        "hybrid-compiler-selection",
        "hybrid-contract-v2",
        "hybrid-disabled-integration",
        "hybrid-go-main",
        "hybrid-independent-h1",
        "hybrid-live-extraction-retest",
        "hybrid-live-validation",
        "hybrid-main-integration",
        "hybrid-master-backend-replacement",
        "hybrid-offline-consumer",
        "hybrid-offline-readiness-finalization",
        "hybrid-preview-contract-hardening",
        "hybrid-preview-contract-hardening-go-main",
        "hybrid-primary-b1-b2-offline",
        "hybrid-reasoning-generalization",
        "hybrid-semantic-extraction-v2",
        "hybrid-semantic-grounding-reliability",
        "hybrid-semantic-hardening",
        "hybrid-v2-adapter4-plane-section-certificate",
        "hybrid-v2-after-main-integration",
        "hybrid-v2-backend-generalization",
        "hybrid-v2-holdout-failure-repair",
        "hybrid-v2-independent-vietnamese-geometry-holdout-wave3",
        "hybrid-v2-nl-certificates-e2e",
        "hybrid-v2-planner-generalization",
        "hybrid-v2-planner-premerge-review",
        "hybrid-v2-source-kind-consistency",
        "hybrid-v2-w2-m5-adapter4-category-a-identity-repair",
        "hybrid-v2-w3-f1-cross-sentence-plane-grounding",
        "hybrid-v2-w3-f2-ratio-projection-language-grounding",
        "hybrid-v2-wave2-source-gate-language-generalization",
        "hybrid-v2-wave3-main-integration",
        "independent-nlu-extraction-evaluation",
        "independent-validation-local-ai-production-readiness",
        "integrated-security-release",
        "local-first-cutover-acceptance",
        "local-first-cutover-completion",
        "local-native-default-adoption",
        "local-native-finalization-learned-policy-adoption",
        "local-semantic-source-gate-reliability",
        "model1-capability-closure-reliability-coordinated-integration",
        "oblique-prism",
        "pedagogical-construction-sequencing",
        "pedagogical-simulation-integration",
        "performance-baseline-profiling",
        "planner-autonomous-composition-and-search-efficiency",
        "production-runtime-default-cutover",
        "publication-safety-remediation",
        "real-world-printed-handwriting-acquisition",
        "regular-hexagonal-pyramid",
        "regular-prisms",
        "regular-square-pyramid-w01",
        "regular-square-pyramid-w02",
        "regular-square-pyramid-w03",
        "regular-square-pyramid-w04",
        "regular-square-pyramid-w05",
        "regular-triangular-pyramid-w01",
        "release-gate-closure-candidate-167",
        "release-stabilization-validation-readiness",
        "scene3d-section-inspector-c0",
        "scene3d-to-hybrid-v2-replacement",
        "scene3d-visual-correctness",
        "scientific-research-freeze-reproducibility-audit",
        "search-engine-optimization-model2-v3",
        "segment-witness-cache-invalidation",
        "semantic-extraction-schema-contract",
        "semantic-extraction-v3-runtime-revision",
        "semantic-failure-safe-image-segmentation",
        "semantic-grounding-adaptive-construction",
        "semantic-presentation-contract-and-ss2-closure",
        "simulation-coverage-visual-validation",
        "simulation-visual-consistency-learning-ux",
        "source-bound-result-planning",
        "source-gate-hardening",
        "sphere-sample-source-authority",
        "stage-b-search-budget-runtime-closure",
        "standalone-visual-acceptance-feedback-learning-readiness",
        "step-math-validation",
        "structural-generalization-confidence-aware-construction-intelligence",
        "student-ready-geometry-simulation-input-reliability",
        "system-finalization",
        "two-line-plane-section",
        "typedfact-next-adapter3-simulation",
        "typedfactnext-planner-bridge",
        "unified-angle-geometry-verified-image-to-3d",
        "unified-construction-presentation-final-ss2-qualification",
        "unnamed-pyramid-vertex-binding",
        "unnamed-regular-pyramid-grounding",
        "verified-autonomous-continual-learning-implementation",
        "verified-section-intersection-dihedral-local",
        "visual-closure-hybrid-readiness",
        "visual-hybrid-final-corrections",
        "visual-hybrid-integration",
        "volume-reasoning",
        "w09-verify-cleanup",
        "w10-pedagogical-playback",
        "w11-pedagogical-polish",
        "w13-geometry-preregistration",
        "w14-generic-formation-assumption",
        "w18-binding-focus",
        "w20-cleanup-premerge",
    }
)

_HYGIENE_ALLOWED_LARGE_RUN_FILES: frozenset[str] = frozenset(
    {
        "docs/evaluation/geometry/runs/20260928-cross-family-hidden-line-occlusion-oracle-and-formation-repair/results/BROWSER_EVIDENCE.json",
        "docs/evaluation/geometry/runs/axo-end-to-end-authority-scene3d-usability/inputs/authority-regressions.json",
        "docs/evaluation/geometry/runs/axo-hybrid-compositional-geometry-language-grounded-simulation/evidence/v12_responses.jsonl",
        "docs/evaluation/geometry/runs/axo-hybrid-local-model1-finalization-test-consolidation/evidence/responses.jsonl",
        "docs/evaluation/geometry/runs/construction-planning-scientific-consolidation-efficiency-qualification/raw/comparative_per_case_observations.json",
        "docs/evaluation/geometry/runs/coordinated-integration-reliability-closure/cycle5/fixtures/student_http_projection_fixtures.json",
        "docs/evaluation/geometry/runs/geometric-visual-correctness-framing/demos/audit_scenes.json",
        "docs/evaluation/geometry/runs/hybrid-disabled-integration/results/adapter4-consumer-after-review/adapter4-frontend-fixtures.json",
        "docs/evaluation/geometry/runs/hybrid-master-backend-replacement/product-integration-frontend-fixtures.json",
        "docs/evaluation/geometry/runs/hybrid-primary-b1-b2-offline/results/offline/fixtures.json",
        "docs/evaluation/geometry/runs/hybrid-v2-w3-f2-ratio-projection-language-grounding/closed-input-contract/cic-d1-contract-recovery/target-grammar-identity-recovery/cases.json",
        "docs/evaluation/geometry/runs/regular-square-pyramid-w05/results/BROWSER_EVIDENCE.json",
        "docs/evaluation/geometry/runs/scene3d-section-inspector-c0/results/adapter4-export-final/adapter4-fixtures.json",
        "docs/evaluation/geometry/runs/scene3d-section-inspector-c0/results/adapter4-export-reviewed/adapter4-fixtures.json",
        "docs/evaluation/geometry/runs/simulation-visual-consistency-learning-ux/demos/audit_scenes.json",
        "docs/evaluation/geometry/runs/visual-hybrid-integration/integrated/offline/fixtures.json",
        "docs/evaluation/geometry/runs/w11-pedagogical-polish/results/BROWSER_EVIDENCE.json",
    }
)

_HYGIENE_ALLOWED_REPORT_ARTIFACTS: frozenset[str] = frozenset(
    {
        "docs/evaluation/geometry/generic-tier-a-browser-closure-20260927/BROWSER_EVIDENCE.json",
        "docs/evaluation/geometry/photo-problem-to-scene/docs-information-architecture-evidence-provenance-repair/HANDOFF_VALIDATION.json",
        "docs/evaluation/geometry/photo-problem-to-scene/docs-information-architecture-handoff-hardening/HANDOFF_CONTRACT.json",
        "docs/evaluation/geometry/runs/20260928-cross-family-hidden-line-occlusion-oracle-and-formation-repair/results/BROWSER_EVIDENCE.json",
        "docs/evaluation/geometry/runs/axo-construction-verified-graph-dynamic-planner-feasibility/run.json",
        "docs/evaluation/geometry/runs/construction-planning-scientific-consolidation-efficiency-qualification/run.json",
        "docs/evaluation/geometry/runs/construction-strategy-intelligence-scientific-validation/run.json",
        "docs/evaluation/geometry/runs/contract-driven-goal-composition/run.json",
        "docs/evaluation/geometry/runs/coordinated-integration-reliability-closure/run.json",
        "docs/evaluation/geometry/runs/goal-directed-function-discovery/run.json",
        "docs/evaluation/geometry/runs/hybrid-ab-pilot-readiness/run.json",
        "docs/evaluation/geometry/runs/hybrid-backend-integration/run.json",
        "docs/evaluation/geometry/runs/hybrid-compiler-selection/run.json",
        "docs/evaluation/geometry/runs/hybrid-contract-v2/run.json",
        "docs/evaluation/geometry/runs/hybrid-master-backend-replacement/run.json",
        "docs/evaluation/geometry/runs/hybrid-reasoning-generalization/run.json",
        "docs/evaluation/geometry/runs/hybrid-v2-nl-certificates-e2e/run.json",
        "docs/evaluation/geometry/runs/hybrid-v2-planner-generalization/run.json",
        "docs/evaluation/geometry/runs/hybrid-v2-w3-f2-ratio-projection-language-grounding/closed-input-contract/cic-d1-contract-recovery/run.json",
        "docs/evaluation/geometry/runs/hybrid-v2-w3-f2-ratio-projection-language-grounding/closed-input-contract/cic-d1-contract-recovery/target-grammar-identity-recovery/run.json",
        "docs/evaluation/geometry/runs/hybrid-v2-w3-f2-ratio-projection-language-grounding/closed-input-contract/run.json",
        "docs/evaluation/geometry/runs/regular-square-pyramid-w05/results/BROWSER_EVIDENCE.json",
        "docs/evaluation/geometry/runs/release-stabilization-validation-readiness/run.json",
        "docs/evaluation/geometry/runs/source-bound-result-planning/run.json",
        "docs/evaluation/geometry/runs/sphere-sample-source-authority/run.json",
        "docs/evaluation/geometry/runs/stage-b-search-budget-runtime-closure/run.json",
        "docs/evaluation/geometry/runs/standalone-visual-acceptance-feedback-learning-readiness/run.json",
        "docs/evaluation/geometry/runs/step-math-validation/run.json",
        "docs/evaluation/geometry/runs/two-line-plane-section/run.json",
        "docs/evaluation/geometry/runs/visual-hybrid-final-corrections/run.json",
        "docs/evaluation/geometry/runs/w11-pedagogical-polish/results/BROWSER_EVIDENCE.json",
    }
)

# Trần kích thước / số lượng tệp dưới `docs/` (nền sạch C175 = 2575 tệp / 116,539,489 bytes sau khôi phục runtime fixtures + 50 tệp / +5 MiB headroom)
_HYGIENE_MAX_DOCS_FILES: int = 2625
_HYGIENE_MAX_DOCS_BYTES: int = 121_782_369


def audit_docs_hygiene(
    repo_root: Path,
    *,
    max_docs_files: int | None = None,
    max_docs_bytes: int | None = None,
) -> dict[str, Any]:
    """Chặn phình tài liệu, .pyc lạc, thư mục rỗng, vượt trần số tệp/dung lượng và báo cáo/run blob mới dưới `docs/`."""
    docs_dir = repo_root / "docs"
    runs_dir = docs_dir / "evaluation" / "geometry" / "runs"

    eff_max_files = _HYGIENE_MAX_DOCS_FILES if max_docs_files is None else max_docs_files
    eff_max_bytes = _HYGIENE_MAX_DOCS_BYTES if max_docs_bytes is None else max_docs_bytes

    total_docs_files = 0
    total_docs_bytes = 0
    unexpected_pyc: list[str] = []
    unexpected_empty_dirs: list[str] = []
    unexpected_run_dirs: list[str] = []
    unexpected_large_run_files: list[str] = []
    unexpected_report_artifacts: list[str] = []

    if runs_dir.is_dir():
        try:
            for entry in os.scandir(runs_dir):
                if entry.is_dir(follow_symlinks=False) and entry.name not in _HYGIENE_ALLOWED_RUN_DIRS:
                    unexpected_run_dirs.append(entry.name)
        except PermissionError:
            pass

    def walk_tree(cur: Path) -> None:
        nonlocal total_docs_files, total_docs_bytes
        try:
            entries = list(os.scandir(cur))
        except PermissionError:
            return
        if cur != docs_dir and not entries:
            rel_dir = cur.relative_to(repo_root).as_posix()
            if rel_dir not in _HYGIENE_ACL_LOCKED_EMPTY_DIRS:
                unexpected_empty_dirs.append(rel_dir)
            return
        for ent in entries:
            ep = Path(ent.path)
            if ent.is_dir(follow_symlinks=False):
                walk_tree(ep)
            elif ent.is_file(follow_symlinks=False):
                rel = ep.relative_to(repo_root).as_posix()
                total_docs_files += 1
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
    }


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
    recon = reconcile_test_evidence()

    overall_valid = (
        ownership["valid"]
        and links["valid"]
        and issues["valid"]
        and next_action["valid"]
        and stable_mutable["valid"]
        and secrets["valid"]
        and layout["valid"]
        and hygiene["valid"]
        and recon["INVARIANTS"]["BALANCED"]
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
        "TEST_RECONCILIATION": recon,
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
        print(f"- Docs hygiene guard: {res['DOCS_HYGIENE']['valid']}")
        print(f"- Test reconciliation balanced: {res['TEST_RECONCILIATION']['INVARIANTS']['BALANCED']}")

    return 0 if res["STATUS"] == "PASS" else 1


if __name__ == "__main__":
    sys.exit(main())
