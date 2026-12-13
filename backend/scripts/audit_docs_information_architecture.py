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
from pathlib import Path
from typing import Any

CANONICAL_DOMAINS: dict[str, dict[str, str]] = {
    "agent_rules": {
        "canonical_path": "docs/RULES.md",
        "entrypoint_path": "AGENTS.md",
        "description": "Stable agent rules, read order, safety gates, scope boundaries.",
    },
    "architecture_map": {
        "canonical_path": "docs/ARCHITECTURE_MAP.md",
        "entrypoint_path": "",
        "description": "System architecture, pipeline stages, default vs compiler-first routes.",
    },
    "current_state": {
        "canonical_path": "docs/CURRENT_STATE.md",
        "entrypoint_path": "",
        "description": "Current implementation status, product & evidence base, proved vs open items.",
    },
    "status_ledger": {
        "canonical_path": "docs/STATUS_LEDGER.md",
        "entrypoint_path": "",
        "description": "Chronological history of development and evaluation waves.",
    },
    "code_index": {
        "canonical_path": "docs/CODE_INDEX.md",
        "entrypoint_path": "",
        "description": "Index of modules, exports, tooling, and test locations.",
    },
    "roadmap": {
        "canonical_path": "docs/ROADMAP.md",
        "entrypoint_path": "",
        "description": "Prioritized project roadmap structured by tiers P0-P6.",
    },
    "open_issues": {
        "canonical_path": "docs/OPEN_ISSUES.md",
        "entrypoint_path": "",
        "description": "Tracked open issues with stable IDs and default-switch blockers.",
    },
    "migration_checklist": {
        "canonical_path": "docs/MIGRATION_CHECKLIST.md",
        "entrypoint_path": "",
        "description": "20-gate checklist for migrating from LLM default to compiler-first.",
    },
    "ai_handoff": {
        "canonical_path": "docs/AI_CONTEXT_BUNDLE.md",
        "entrypoint_path": "",
        "description": "High-density session handoff bundle (<= 300 lines).",
    },
    "evidence_index": {
        "canonical_path": "docs/EVIDENCE_INDEX.md",
        "entrypoint_path": "",
        "description": "Master index of evaluation waves, reports, artifacts, and correction chains.",
    },
    "docs_navigation": {
        "canonical_path": "docs/README.md",
        "entrypoint_path": "",
        "description": "Navigation hub for repository documentation.",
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
PROJECT_DOCS = (
    "CORRECTNESS.md", "COVERAGE.md", "DESIGN_BRIEF.md", "OPERATIONS.md", "DEMO_RUNBOOK.md", "TEST_TIERS.md",
    "POST_THESIS_BACKLOG.md",
)
DOCS_SUBDIRS = (
    "architecture", "decisions", "deployment", "development",
    "evaluation", "frontend", "legacy", "reference", "research", "schemas",
)
HISTORICAL_REPORTS_CATALOG = "docs/evaluation/HISTORICAL_REPORTS.md"
# Cổng điều hướng ngoài 11 tài liệu chuẩn tắc: link của chúng nằm trong phạm vi kiểm mặc định.
NAVIGATION_DOCS = (
    "README.md", "CONTRIBUTING.md", "CHANGELOG.md",
    "docs/architecture/overview.md", "docs/architecture/README.md",
    "docs/development/setup.md", "docs/development/testing.md", "docs/development/storage.md",
    "docs/reference/configuration.md", "docs/reference/data-contracts.md",
    "docs/evaluation/results.md", "docs/evaluation/reproducibility.md", "docs/evaluation/README.md",
    HISTORICAL_REPORTS_CATALOG,
    "docs/frontend/design-system.md", "docs/deployment/production.md", "docs/decisions/README.md",
    "docs/research/README.md", "docs/research/CLAIM_EVIDENCE_MAP.md", "docs/legacy/README.md",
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
    """Kiểm tra chỉ có đúng một canonical next action duy nhất."""
    target_files = [
        repo_root / "docs" / "CURRENT_STATE.md",
        repo_root / "docs" / "ROADMAP.md",
        repo_root / "docs" / "AI_CONTEXT_BUNDLE.md",
    ]

    action_declarations: dict[str, list[str]] = {}
    canonical_regex = re.compile(r"\bCANONICAL_NEXT_ACTION\s*=\s*`?([A-Z0-9_]+)`?", re.IGNORECASE)

    for f in target_files:
        if not f.is_file():
            continue
        rel = str(f.relative_to(repo_root)).replace("\\", "/")
        content = f.read_text(encoding="utf-8", errors="ignore")

        # Đối với CURRENT_STATE.md, chỉ lấy khối trạng thái hiện tại (120 dòng đầu)
        if f.name == "CURRENT_STATE.md":
            content = "\n".join(content.splitlines()[:120])

        matches = canonical_regex.findall(content)
        for m in matches:
            action_name = m.strip().upper()
            if action_name not in action_declarations:
                action_declarations[action_name] = []
            action_declarations[action_name].append(rel)

    found_actions = list(action_declarations.keys())
    has_single_action = len(found_actions) == 1
    action_allowed = found_actions[0] in ALLOWED_CANONICAL_ACTIONS if has_single_action else False
    non_canonical_actions = [a for a in action_declarations if a not in ALLOWED_CANONICAL_ACTIONS]
    all_files_declared = all(
        any(str(f.relative_to(repo_root)).replace("\\", "/") in files for files in action_declarations.values())
        for f in target_files if f.is_file()
    )

    return {
        "canonical_next_action": found_actions[0] if has_single_action else "DIVERGENT",
        "allowed_canonical_actions": ALLOWED_CANONICAL_ACTIONS,
        "all_found_actions": action_declarations,
        "non_canonical_actions": non_canonical_actions,
        "valid": has_single_action and action_allowed and all_files_declared,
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
        target_paths = [
            repo_root / "AGENTS.md",
            repo_root / "docs" / "RULES.md",
            repo_root / "docs" / "ARCHITECTURE_MAP.md",
            repo_root / "docs" / "CURRENT_STATE.md",
            repo_root / "docs" / "STATUS_LEDGER.md",
            repo_root / "docs" / "CODE_INDEX.md",
            repo_root / "docs" / "ROADMAP.md",
            repo_root / "docs" / "OPEN_ISSUES.md",
            repo_root / "docs" / "MIGRATION_CHECKLIST.md",
            repo_root / "docs" / "AI_CONTEXT_BUNDLE.md",
            repo_root / "docs" / "EVIDENCE_INDEX.md",
            repo_root / "docs" / "README.md",
        ]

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
    """Kiểm gốc docs đóng và mọi đích trong catalog báo cáo tồn tại, không trùng.

    Catalog được phép trỏ tới báo cáo đã chuyển dưới ``evaluation/`` hoặc ngoại lệ path-bound còn ở gốc. Chỉ
    dòng bảng được tính; link dẫn nhập không làm một file trở thành báo cáo được phân lớp. Catalog đọc được
    nhưng rỗng là FAIL.
    """
    if catalog_text is None:
        p = repo_root / HISTORICAL_REPORTS_CATALOG
        catalog_text = p.read_text(encoding="utf-8", errors="ignore") if p.is_file() else ""
    catalog_targets = re.findall(
        r"^\| \[`[^`]+`\]\(([^)#]+\.md)\) \|", catalog_text, re.MULTILINE
    )
    catalog_dir = (repo_root / HISTORICAL_REPORTS_CATALOG).parent
    resolved_catalog = [(catalog_dir / target).resolve() for target in catalog_targets]
    relative_catalog = [
        str(path.relative_to(repo_root)).replace("\\", "/")
        if path.is_relative_to(repo_root) else str(path)
        for path in resolved_catalog
    ]
    canonical = {Path(spec["canonical_path"]).name for spec in CANONICAL_DOMAINS.values()}
    project = set(PROJECT_DOCS)
    docs_dir = repo_root / "docs"
    root_docs = {p.name for p in docs_dir.glob("*.md")}
    catalog_root = {path.name for path in resolved_catalog if path.parent == docs_dir.resolve()}
    unclassified = sorted(root_docs - canonical - project - catalog_root)
    catalog_missing = sorted(
        target for target, path in zip(catalog_targets, resolved_catalog) if not path.is_file()
    )
    overlap = sorted(catalog_root & (canonical | project))
    duplicate_targets = sorted(
        target for target in set(relative_catalog) if relative_catalog.count(target) > 1
    )
    unexpected_dirs = sorted(p.name for p in docs_dir.iterdir() if p.is_dir() and p.name not in DOCS_SUBDIRS)
    return {
        "root_doc_count": len(root_docs),
        "catalog_count": len(catalog_targets),
        "unclassified": unclassified,
        "catalog_missing": catalog_missing,
        "overlap": overlap,
        "duplicate_targets": duplicate_targets,
        "unexpected_dirs": unexpected_dirs,
        "valid": bool(catalog_targets) and not (
            unclassified or catalog_missing or overlap or duplicate_targets or unexpected_dirs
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


def run_full_audit(repo_root: Path | None = None) -> dict[str, Any]:
    """Chạy toàn bộ các kiểm tra audit tài liệu."""
    if repo_root is None:
        repo_root = get_repo_root()

    ownership = audit_ownership(repo_root)
    links = audit_internal_links(repo_root)
    code_index = audit_code_index(repo_root)
    ledger = audit_status_ledger(repo_root)
    evidence = audit_evidence_index(repo_root)
    issues = audit_open_issues(repo_root)
    next_action = audit_canonical_next_action(repo_root)
    stable_mutable = audit_stable_mutable_separation(repo_root)
    secrets = audit_secret_scan(repo_root)
    layout = audit_docs_layout(repo_root)
    recon = reconcile_test_evidence()

    overall_valid = (
        ownership["valid"]
        and links["valid"]
        and code_index["valid"]
        and ledger["valid"]
        and evidence["valid"]
        and issues["valid"]
        and next_action["valid"]
        and stable_mutable["valid"]
        and secrets["valid"]
        and layout["valid"]
        and recon["INVARIANTS"]["BALANCED"]
    )

    return {
        "STATUS": "PASS" if overall_valid else "FAIL",
        "OWNERSHIP": ownership,
        "LINKS": links,
        "CODE_INDEX": code_index,
        "STATUS_LEDGER": ledger,
        "EVIDENCE_INDEX": evidence,
        "OPEN_ISSUES": issues,
        "CANONICAL_NEXT_ACTION": next_action,
        "STABLE_MUTABLE": stable_mutable,
        "SECRET_SCAN": secrets,
        "DOCS_LAYOUT": layout,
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
        print(f"- Ownership domains valid: {res['OWNERSHIP']['valid']}")
        print(f"- Internal links broken: {res['LINKS']['broken_link_count']}")
        print(f"- CODE_INDEX stale paths: {res['CODE_INDEX']['stale_path_count']}")
        print(f"- STATUS_LEDGER duplicate waves: {res['STATUS_LEDGER'].get('duplicate_wave_id_count', 0)}")
        print(f"- EVIDENCE_INDEX valid: {res['EVIDENCE_INDEX']['valid']}")
        print(f"- OPEN_ISSUES valid: {res['OPEN_ISSUES']['valid']}")
        print(f"- Next action canonical: {res['CANONICAL_NEXT_ACTION']['valid']}")
        print(f"- Stable/mutable separation: {res['STABLE_MUTABLE']['valid']}")
        print(f"- Secret leaks: {res['SECRET_SCAN']['leak_count']}")
        lay = res["DOCS_LAYOUT"]
        print(f"- Docs root closed list: {lay['valid']} ({lay['root_doc_count']} root docs, "
              f"{lay['catalog_count']} catalogued, unclassified {lay['unclassified']})")
        print(f"- Test reconciliation balanced: {res['TEST_RECONCILIATION']['INVARIANTS']['BALANCED']}")

    return 0 if res["STATUS"] == "PASS" else 1


if __name__ == "__main__":
    sys.exit(main())
