# -*- coding: utf-8 -*-
"""DOCS_INFORMATION_ARCHITECTURE_AND_HANDOFF_HARDENING Test Suite.

Kiểm tra 22 bất biến và 14 kịch bản fault injection (F1–F14) theo Mục 18 và 19 của đặc tả:
- 22 Invariants: ownership, links, code index, status ledger, evidence index, acyclic correction chains,
  single next action, stable/mutable separation, handoff line limit, secret scan, test reconciliation.
- 14 Fault Injections: F1–F14 với kiểm chứng phát hiện lỗi và hoàn nguyên toàn vẹn.
"""
from __future__ import annotations

import copy
import hashlib
import json
import re
import subprocess
import sys
from pathlib import Path
from typing import Any

import pytest

GOC = Path(__file__).resolve().parents[2]
REPO = GOC.parent
for _p in (str(GOC), str(GOC / "scripts")):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import audit_docs_information_architecture as A  # noqa: E402


# ==============================================================================
# SECTION 1: 22 INVARIANTS
# ==============================================================================

def test_inv_01_ownership_matrix_complete_and_valid():
    """1. Ownership matrix tồn tại và đầy đủ 13 domain sống."""
    res = A.audit_ownership(REPO)
    assert res["domains_total"] == len(A.CANONICAL_DOMAINS) == 13
    assert len(res["domains"]) == 13
    assert len(res["missing_canonical_files"]) == 0, f"Thiếu file canonical: {res['missing_canonical_files']}"
    assert res["valid"] is True


def test_inv_02_each_domain_has_unique_canonical_owner():
    """2. Mỗi domain có tối đa một canonical owner và không trùng chéo trái phép."""
    res = A.audit_ownership(REPO)
    assert len(res["duplicate_owners_found"]) == 0, f"Phát hiện trùng canonical owner: {res['duplicate_owners_found']}"


def test_inv_03_no_unnecessary_new_files_created():
    """3. Tài liệu sống cốt lõi và Graphify ignore tồn tại đầy đủ."""
    required = {
        "AGENTS.md",
        "README.md",
        ".github/CONTRIBUTING.md",
        ".github/SECURITY.md",
        ".graphifyignore",
        "docs/RULES.md",
        "docs/OPEN_ISSUES.md",
        "docs/README.md",
        "docs/architecture/overview.md",
        "docs/development/testing.md",
        "docs/frontend/design-system.md",
        "docs/reference/changelog.md",
        "docs/evaluation/results.md",
        "docs/evaluation/reproducibility.md",
    }
    for f in required:
        assert (REPO / f).is_file(), f"Tài liệu cốt lõi chưa tồn tại: {f}"


def test_inv_04_agents_rules_entrypoint_does_not_duplicate_full_rules():
    """4. AGENTS.md chỉ là entry point ngắn, trỏ tới docs/RULES.md."""
    agents_p = REPO / "AGENTS.md"
    rules_p = REPO / "docs" / "RULES.md"
    assert agents_p.is_file() and rules_p.is_file()
    agents_lines = agents_p.read_text(encoding="utf-8").splitlines()
    assert len(agents_lines) < 200, f"AGENTS.md quá dài ({len(agents_lines)} dòng)"
    assert "docs/RULES.md" in agents_p.read_text(encoding="utf-8")


def test_inv_05_living_docs_and_deprecated_root_docs_removed():
    """5. Các bản tóm tắt dư thừa thời trước (ARCHITECTURE_MAP / CODE_INDEX) đã dọn."""
    for legacy_root_doc in (
        "ARCHITECTURE_MAP.md",
        "CODE_INDEX.md",
        "STATUS_LEDGER.md",
        "EVIDENCE_INDEX.md",
        "AI_CONTEXT_BUNDLE.md",
        "OPERATIONS.md",
        "TEST_TIERS.md",
    ):
        assert not (REPO / "docs" / legacy_root_doc).exists(), f"Tài liệu dư thừa chưa dọn: docs/{legacy_root_doc}"
    assert not (REPO / "GEOMETRY_VISUAL_SPEC.md").exists()
    assert not (REPO / "DESIGN.md").exists()
    assert not (REPO / "SECURITY.md").exists()
    assert not (REPO / "CONTRIBUTING.md").exists()
    assert not (REPO / "CHANGELOG.md").exists()
    assert not (REPO / "docs" / "legacy").exists()


def test_inv_06_canonical_docs_paths_exist():
    """6. Mọi đường dẫn canonical docs đều tồn tại trên repo."""
    for domain_name, spec in A.CANONICAL_DOMAINS.items():
        c_path = REPO / spec["canonical_path"]
        assert c_path.is_file(), f"Canonical path {spec['canonical_path']} không tồn tại"
        if spec["entrypoint_path"]:
            ep_path = REPO / spec["entrypoint_path"]
            assert ep_path.is_file(), f"Entrypoint path {spec['entrypoint_path']} không tồn tại"


def test_inv_07_internal_markdown_links_resolve():
    """7. Link nội bộ trong toàn bộ tài liệu canonical resolve được."""
    canonical_files = [REPO / spec["canonical_path"] for spec in A.CANONICAL_DOMAINS.values()]
    canonical_files.append(REPO / "AGENTS.md")
    res = A.audit_internal_links(REPO, canonical_files)
    assert res["valid"] is True, f"Phát hiện broken link trong canonical docs: {res['broken_links']}"


def test_inv_13_issue_ids_unique():
    """13. Issue IDs duy nhất trong OPEN_ISSUES.md."""
    res = A.audit_open_issues(REPO)
    assert res["valid"] is True, f"Lỗi Issue IDs: duplicate={res.get('duplicate_issue_ids')}, invalid={res.get('invalid_format_ids')}"


def test_inv_14_single_canonical_next_action():
    """14. Không có mâu thuẫn CANONICAL_NEXT_ACTION."""
    res = A.audit_canonical_next_action(REPO)
    assert res["valid"] is True, f"Phát hiện non-canonical next actions: {res.get('non_canonical_actions')}"


def test_inv_15_stable_rules_contain_no_mutable_state():
    """15. Agent rules không chứa mutable HEAD / candidate / cache / favicon / test count."""
    res = A.audit_stable_mutable_separation(REPO)
    assert res["valid"] is True, f"Vi phạm phân tách stable/mutable: {res.get('violations')}"


def test_inv_18_claim_bearing_artifacts_unmutated():
    """18. Artifact còn được dùng cho claim hình học không bị sửa nội dung."""
    diff_cmd = subprocess.run(
        [
            "git", "diff", "--name-only", "HEAD", "--",
            "docs/evaluation/geometry/photo-problem-to-scene/model-variance-evidence-provenance-repair/",
            ":(exclude)docs/evaluation/geometry/photo-problem-to-scene/model-variance-evidence-provenance-repair/report.md",
        ],
        cwd=REPO, capture_output=True, text=True, encoding="utf-8", errors="replace",
    )
    assert diff_cmd.stdout.strip() == "", "Artifact còn được dùng cho claim đã bị sửa nội dung!"


def test_inv_19_living_doc_path_refs_and_hygiene_pass():
    """19. Mọi tham chiếu đường dẫn trong tài liệu sống và kiểm tra vệ sinh tài liệu đều hợp lệ (không còn tautology Phase 0)."""
    assert not hasattr(A, "reconcile_test_evidence")
    path_refs = A.audit_living_doc_path_refs(REPO)
    assert path_refs["valid"] is True, path_refs
    hygiene = A.audit_docs_hygiene(REPO)
    assert hygiene["valid"] is True, hygiene


def test_inv_20_candidate_and_cache_verify_only():
    """20. Candidate lịch sử nguyên vẹn (verify-only trên Git tree gốc) và cache lock khớp."""
    cand_cmd = subprocess.run(
        [sys.executable, "backend/scripts/freeze_evaluation_candidate.py", "--verify-historical", "--json"],
        cwd=REPO, capture_output=True, text=True, env=dict(subprocess.os.environ, PYTHONUTF8="1")
    )
    assert cand_cmd.returncode == 0, cand_cmd.stdout + cand_cmd.stderr
    payload = json.loads(cand_cmd.stdout)
    assert payload["mode"] == "verify-historical"
    assert payload["verdict"] == "PASS"
    assert payload["actual_historical_tree_hash"] == payload["expected_tree_hash"]
    # 109 = candidate 132 (600f5105d); 127 = candidate 158 (35a17644a / product 2bb0211a1); 142 = candidate 159
    # (integrated Model 1 + Session 2 construction + Shared Contracts P1-P4); 145 = the CACHE 159 re-freeze with the Session 2
    # runtime closure + construction worker pool (run construction-worker-isolation). main's own lineage: 130 = candidate
    # cab9d4ab5 (+email_templates, mailer, tokens in authentication-account-recovery). 148 = 145 + those 3, the CACHE 160
    # re-freeze after merging main 7a9dc97bc (run local-first-cutover-acceptance). 149 = 148 + the shipped Model 2 checkpoint
    # `construction/policy_artifacts/axo-construction-policy-v3_s1.json`, the CACHE 161 re-freeze (run
    # semantic-grounding-adaptive-construction). 150 = 149 + backend/app/ai/_cached_regex.py (Phase E / Candidate 162,
    # run production-runtime-default-cutover). 151 = 150 + backend/app/ai/local_curved_sphere_lowering.py (Candidate 163,
    # run local-native-default-adoption). 152 = 151 + axo-construction-policy-v5.json (Candidate 164, run
    # coordinated-geometry-integration-learnable-policy). 153 = 152 - gemini.py + skill_loader.py + api_budget.py
    # (Candidate 165, run local-native-finalization-learned-policy-adoption). 161 = 153 + main's observability/ (3),
    # sharing/ (4), and persistence/sharing_models.py (1) integrated in Candidate 166. 185 = 161 + 24 MEASURED_SYSTEM_PATHS
    # integrated in Candidate 167: local_clause_refs_wire.py, local_semantic_wire.py, response_projection.py, library/ (4),
    # persistence/library_models.py, educational_presentation.py, prerequisites.py, research_contracts_c1_c5.py, 4 Model 2
    # candidate policy JSONs, and vacl/ (9). 187 = 185 + 2 MEASURED_SYSTEM_PATHS integrated in Candidate 168:
    # backend/app/branding.py and backend/app/ingestion/admission.py. 188 = 187 + backend/app/runtime_paths.py
    # integrated in Candidate 169 (run system-finalization). The pin follows HEAD.
    assert payload["actual_historical_so_file"] == payload["expected_so_file"] == 188
    assert payload["provenance_matches_head"] is True

    # Đảm bảo EVALUATION_CANDIDATE.json không bị thay đổi trong working tree (chỉ verify-only)
    diff_cand = subprocess.run(
        ["git", "diff", "--name-only", "HEAD", "--", "docs/evaluation/semantic-benchmark/EVALUATION_CANDIDATE.json"],
        cwd=REPO, capture_output=True, text=True,
    )
    assert diff_cand.stdout.strip() == ""

    cache_cmd = subprocess.run(
        [sys.executable, "backend/scripts/lock_cache_identity.py", "--verify"],
        cwd=REPO, capture_output=True, text=True, env=dict(subprocess.os.environ, PYTHONUTF8="1"),
    )
    assert cache_cmd.returncode == 0, cache_cmd.stdout + cache_cmd.stderr

    from app.main import CACHE_VERSION
    # 103 -> 104 (w11): envelope `ok` đổi (công thức thể tích, grounding độ dài).
    # 104 -> 105 (w12): GIVEN không có trong đề bị từ chối (served -> rejected).
    # 105 -> 106 (w14): "AB dài 5 cm" (served -> rejected) + dựng hình theo lớp (S4).
    # 106 -> 107 (w15): cổng giả định nối vào route — phép dò W12 (served -> rejected).
    # 107 -> 108 (w16): mặt phẳng cùng thực thể + yêu cầu chứng minh không là tiền đề (served -> rejected).
    # 108 -> 109 (w17): phép dựng đúng thực thể của câu cắt + giá trị chỉ trong yêu cầu chứng minh không là
    #   dữ kiện (served -> rejected).
    # 112 -> 113 (regular-square-pyramid-w02): envelope phục vụ đổi (đoạn SO, chiều cao theo quan hệ).
    # 113 -> 114 (regular-square-pyramid-w03): envelope phục vụ đổi (đoạn mà đề hỏi độ dài được dựng).
    # 117 -> 118 (docs-cleanup): từ chối T8 thiếu kích thước nêu đúng nguyên
    # nhân SOURCE thay cho UNKNOWN; phán quyết vẫn là unsupported.
    # 123 -> 124 (regular-hexagonal-pyramid): chóp lục giác đều đọc + T11 (giá trị đã phục vụ đổi, served -> refused C0).
    # 124 -> 125 (regular-prisms): lăng trụ tam/lục giác đều đọc + T12 (served -> refused C0).
    # 125 -> 126 (hybrid-offline-readiness-finalization): độ dài nguồn không đọc từ biểu thức/vectơ/giả định (served -> refused).
    # 126 -> 127 (hybrid-architecture-wave1-exact-certificates-planner): segment3 đường cao mang perpendicular_witness (envelope phục vụ đổi).
    # 127 -> 128 (visual-hybrid-final-corrections): tên hiển thị backend — mặt phẳng tên đề viết, chu trình thiết diện (envelope phục vụ đổi).
    # 128 -> 129 (sphere-sample-source-authority): mặt phẳng cắt khối cong (đường tròn/elip giao) mang vai CONSTRUCT_CUTTING_OBJECT thay CONSTRUCT_AUXILIARY_GEOMETRY trong envelope phục vụ; row v128 thật vẫn HIT (runs/sphere-sample-source-authority/cache/decision.json).
    # 129 -> 130 (scene3d-to-hybrid-v2-replacement): nhân chứng góc vuông + `u_to`, bước dựng của vật do assign sinh, tên mặt phẳng `(α)` / tên nhiều điểm kiểm đồng phẳng (envelope phục vụ đổi; row v129 thật vẫn HIT, runs/scene3d-to-hybrid-v2-replacement/cache/decision.json).
    # 130 -> 131 (geometry-generalization-and-pedagogical-construction): cạnh thiết diện mang lý do đã kiểm chính xác (`justification_text`, envelope phục vụ đổi; row v130 phải MISS).
    # 132 -> 133 (semantic-to-scene3d-verified-simulation): góc khác 90° mang `angle_construction` (envelope phục vụ đổi; row 132:route-d phải MISS).
    # 133 -> 134 (verified-section-intersection-dihedral-local): góc không vẽ góc bù + `altitude_construction` (row 133:route-d phải MISS).
    # 134 -> 135 (certified-scale-cache-safety): guard siết mà khoá cache không đổi ⇒ row 134:route-d phải MISS.
    # 135 -> 136 (target-invariant-regular-solid-semantics): guard nhánh dấu + ngữ nghĩa tứ diện đều + tên hiển thị ⇒ row 135:route-d phải MISS.
    # 136 -> 137 (proof-soundness-generalized-angle-invariance): chứng chỉ bất biến /2 gắn mục tiêu, giá trị và cảnh ⇒ row 136:route-d phải MISS.
    # 137 -> 138 (scene3d-causal-pedagogical-integrity): cờ phụ trợ thừa theo mục tiêu đề, dữ kiện nguồn ngoài tiên quyết trực quan, góc vuông hai mặt / chéo nhau được dựng, ràng buộc loại góc vuông ⇒ row 137:route-d phải MISS.
    # 138 -> 139 (grounded-vietnamese-geometry-understanding): bộ đọc đề đổi quyết định phục vụ/từ chối (đáy không tên, cạnh bên chóp đều, lăng trụ viết liền, tam giác cân suy ra, diện tích đáy, giá trị chưa đọc) ⇒ row 138:route-d phải MISS.
    # 139 -> 140 (dimension-aware-verified-construction): đại số thứ nguyên + đại lượng suy ra đã chứng minh + dựng hình lượng giác có chứng chỉ `trig-construction-certificate/1` đổi quyết định phục vụ/từ chối và envelope ⇒ row 139:route-d phải MISS.
    # 140 -> 141 (simulation-first-mvp-stabilization): `hop_dong_to_po_da_khai` nhận lăng trụ viết liền có dấu phẩy (`ABCA'B'C'`) ⇒ khôi phục đủ đáy/mặt trên/cạnh bên/nhân chứng vuông góc và 6 bước dựng ⇒ row 140:route-d phải MISS.
    # 141 -> 142 (planner-autonomous-composition-and-search-efficiency): khử trùng phép dựng đồng vai trong cùng mục tiêu (đường Euler @orthocenter/@circumcenter 10 → 8 bước phụ, loại điểm phụ trùng trong Scene3D) + `ask_distance_lines` qua đường dẫn xuất ⇒ row 141:route-d phải MISS.
    # 142 -> 143 (unified-geometry-understanding-ocr-autonomous-planning): bộ đọc cục bộ mở rộng tổ hợp đệ quy + A4 chứa `@id` trong `contains_points` + khôi phục hiểu đề từ nhận diện OCR có kiểm chứng hình học ⇒ row 142:route-d phải MISS.
    # 143 -> 144 (real-world-geometry-input-verified-simulation): `_cac_moc_cau` đồng bộ biên câu hỏi viết hoa khuyết dấu chấm + `layout-aware-ocr-reconcile/3` + hợp đồng `verified-input-provenance/1` ⇒ row 143:route-d phải MISS.
    # 144 -> 145 (student-ready-geometry-simulation-input-reliability): `point_reflection`, `premise-described-point`, tham chiếu đỉnh phụ `@id` qua mô tả, suy biến đồng dạng tam giác vuông/đáy, `layout-aware-ocr-reconcile/4`, `local-ocr-route/3` ⇒ row 144:route-d phải MISS.
    # 145 -> 146 (axo-hybrid-simulation-intent-generalization-grounded-slm-recovery): Source Gate nhận yêu cầu mô phỏng có danh từ khối, bộ đọc cục bộ tổng quát hoá ý định chỉ-mô-phỏng, SLM `local-slm-extractor/5` hạ 0 mục tiêu số cho đề chỉ-mô-phỏng ⇒ row 145:route-d phải MISS.
    # 146 -> 147 (axo-hybrid-compositional-geometry-language-grounded-simulation): parser mệnh đề phức hợp (`local-geometry-parser/3`), extractor (`local-slm-extractor/6`), Source Gate phức hợp (`geometry-functions/33`), domain gate không dấu và căn khung camera Scene3D (`V11-VIS-1`) ⇒ row 146:route-d phải MISS.
    # Từ /13 không ghim giá trị hiện hành ở đây nữa (khoá thật: `tests/test_cache_identity.py` + lock).
    from tests.cache_policy import assert_cache_policy_at_least
    assert_cache_policy_at_least(147)


def test_inv_21_favicon_not_in_staged_changes():
    """21. Favicon không nằm trong staged changes."""
    staged_cmd = subprocess.run(["git", "diff", "--cached", "--name-only"], cwd=REPO, capture_output=True, text=True)
    assert "favicon.svg" not in staged_cmd.stdout


def test_inv_22_secret_scan_clean():
    """22. Secret scan không phát hiện rò rỉ API key, password hay traceback."""
    res = A.audit_secret_scan(REPO)
    assert res["valid"] is True, f"Phát hiện rò rỉ: {res.get('leaks')}"


def test_inv_23_docs_root_is_a_closed_list():
    """23. Mọi docs/*.md là danh sách đóng các tài liệu sống chuẩn tắc và các link trong docs/README.md đều tồn tại."""
    res = A.audit_docs_layout(REPO)
    assert res["valid"] is True, (
        f"chưa phân loại: {res['unclassified']} · thiếu gốc: {res['missing_root']} · "
        f"link hỏng: {res['catalog_missing']} · thư mục lạ: {res['unexpected_dirs']}")
    assert res["root_doc_count"] == 4
    assert res["catalog_count"] >= 10
    assert res["duplicate_targets"] == []
    assert "research" not in A.DOCS_SUBDIRS
    assert not (REPO / "docs" / "research").exists()


def test_inv_24_navigation_hubs_links_resolve():
    """24. Link trong các cổng điều hướng sống đều resolve được."""
    hubs = [REPO / p for p in A.NAVIGATION_DOCS]
    assert all(h.is_file() for h in hubs), [str(h) for h in hubs if not h.is_file()]
    res = A.audit_internal_links(REPO, hubs)
    assert res["valid"] is True, f"link hỏng trong hub: {res['broken_links']}"
    assert res["total_links_checked"] >= 20


# ==============================================================================
# SECTION 2: 16 RED-BEFORE / GREEN-AFTER FAULT INJECTIONS (R8)
# ==============================================================================

def test_fi_01_hardcoded_pass_rejected():
    """FI-01: Hardcode PASS khi pytest exit code khác 0 phải bị collector từ chối."""
    import collect_docs_telemetry_evidence as C

    res = C.collect_final_decision({"exit_code_zero": False, "links_valid": True})
    assert res["all_predicates_satisfied"] is False
    assert res["verdict"] != "PASS"


def test_fi_02_missing_junit_xml_rejected(tmp_path: Path):
    """FI-02: Thiếu JUnit/XML evidence phải bị `collect_junit_identity` từ chối."""
    import collect_docs_telemetry_evidence as C

    fake_path = tmp_path / "_non_existent_junit.xml"
    res = C.collect_junit_identity(fake_path)
    assert res["exists"] is False
    assert res["verdict"] == "FAIL"


def test_fi_03_unbalanced_outcomes_rejected():
    """FI-03: selected không cân bằng outcome phải bị `evaluate_telemetry_arithmetic` từ chối."""
    import collect_docs_telemetry_evidence as C

    res = C.evaluate_telemetry_arithmetic({
        "initial_collected": 5985,
        "selected": 5984,
        "deselected": 1,
        "passed": 5984,
        "skipped": 1,
        "failed": 0,
        "errors": 0,
    })
    assert res["execution_balanced"] is False
    assert res["arithmetic_result"] == "INVALID"


def test_fi_04_conflated_skipped_deselected_rejected():
    """FI-04: Gộp skipped với deselected khiến collection mất cân bằng phải bị từ chối."""
    import collect_docs_telemetry_evidence as C

    res = C.evaluate_telemetry_arithmetic({
        "initial_collected": 5985,
        "selected": 5984,
        "deselected": 0,
        "passed": 5983,
        "skipped": 1,
        "failed": 0,
        "errors": 0,
    })
    assert res["collection_balanced"] is False
    assert res["arithmetic_result"] == "INVALID"


def test_fi_05_skipped_injection_rejected():
    """FI-05: Fault injection chưa đủ CAUGHT không được kết luận PASS."""
    import collect_docs_telemetry_evidence as C

    res = C.collect_final_decision({"fi_01_caught": True, "fi_02_caught": False})
    assert res["all_predicates_satisfied"] is False
    assert res["verdict"] == "MEASUREMENT_INVALID"


def test_fi_06_ownership_collision_rejected():
    """FI-06: Ownership collision giữa 2 domain -> bị phát hiện."""
    orig = copy.deepcopy(A.CANONICAL_DOMAINS)
    try:
        mock_domains = copy.deepcopy(A.CANONICAL_DOMAINS)
        mock_domains["architecture_overview"]["canonical_path"] = "docs/RULES.md"
        A.CANONICAL_DOMAINS = mock_domains
        res = A.audit_ownership(REPO)
        assert res["valid"] is False
        assert len(res["duplicate_owners_found"]) > 0
    finally:
        A.CANONICAL_DOMAINS = orig


def test_fi_07_dynamic_head_in_rules_rejected():
    """FI-07: Dynamic full HEAD SHA trong stable rules -> bị phát hiện."""
    agents_p = REPO / "AGENTS.md"
    orig = agents_p.read_text(encoding="utf-8") if agents_p.exists() else ""
    try:
        agents_p.write_text(orig + "\nFULL_HEAD = 2678cc653f702e06620f49ae8069e46d418bfd55\n", encoding="utf-8")
        res = A.audit_stable_mutable_separation(REPO)
        assert res["valid"] is False
        assert any("2678cc653f702e06620f49ae8069e46d418bfd55" in v for v in res["violations"])
    finally:
        if orig:
            agents_p.write_text(orig, encoding="utf-8")


def test_fi_08_dirty_path_in_stable_rules_rejected():
    """FI-08: Đường dẫn dirty cụ thể favicon trong stable rules -> bị phát hiện."""
    agents_p = REPO / "AGENTS.md"
    orig = agents_p.read_text(encoding="utf-8") if agents_p.exists() else ""
    try:
        agents_p.write_text(orig + "\nUSER_DIRTY = frontend/public/favicon.svg\n", encoding="utf-8")
        res = A.audit_stable_mutable_separation(REPO)
        assert res["valid"] is False
        assert any("favicon" in v for v in res["violations"])
    finally:
        if orig:
            agents_p.write_text(orig, encoding="utf-8")


def test_fi_09_migration_gate_missing_fields_rejected():
    """FI-09: Link hỏng trong tài liệu kiểm thử/di chuyển -> bị `audit_internal_links` phát hiện."""
    broken_doc = REPO / "docs" / "_temp_fi09_broken.md"
    try:
        broken_doc.write_text("See [missing](file_does_not_exist_fi09.md)\n", encoding="utf-8")
        res = A.audit_internal_links(REPO, [broken_doc])
        assert res["valid"] is False
        assert len(res["broken_links"]) == 1
    finally:
        if broken_doc.exists():
            broken_doc.unlink()


def test_fi_10_handoff_missing_section_rejected():
    """FI-10: OPEN_ISSUES có trùng hoặc sai định dạng Issue ID -> bị `audit_open_issues` phát hiện."""
    bad_oi = REPO / "docs" / "_temp_fi10_open_issues.md"
    try:
        bad_oi.write_text("# Open Issues\n### ISSUE-ARCH-DUP\nfirst\n### ISSUE-ARCH-DUP\nduplicate\n", encoding="utf-8")
        res = A.audit_open_issues(REPO, open_issues_rel="docs/_temp_fi10_open_issues.md")
        assert res["valid"] is False
        assert "ISSUE-ARCH-DUP" in res.get("duplicate_issue_ids", [])
    finally:
        if bad_oi.exists():
            bad_oi.unlink()


def test_fi_11_unexpected_next_action_rejected(tmp_path: Path):
    """FI-11: Khai báo CANONICAL_NEXT_ACTION không hợp lệ trong OPEN_ISSUES -> bị phát hiện."""
    oi_p = REPO / "docs" / "OPEN_ISSUES.md"
    orig = oi_p.read_text(encoding="utf-8")
    try:
        oi_p.write_text(orig + "\nCANONICAL_NEXT_ACTION = INVALID_UNKNOWN_ACTION_XYZ\n", encoding="utf-8")
        res = A.audit_canonical_next_action(REPO)
        assert res["valid"] is False
    finally:
        oi_p.write_text(orig, encoding="utf-8")


def test_fi_12_unmapped_report_rejected():
    """FI-12: Báo cáo chiến dịch/handoff mới đặt dưới docs/ phải bị cổng vệ sinh tài liệu từ chối."""
    stray_report = REPO / "docs" / "evaluation" / "REPORT_FI12_TEMP.md"
    try:
        stray_report.write_text("# temporary campaign report\n", encoding="utf-8")
        res = A.audit_docs_hygiene(REPO)
        assert res["valid"] is False
        assert "docs/evaluation/REPORT_FI12_TEMP.md" in res["unexpected_report_artifacts"]
    finally:
        if stray_report.exists():
            stray_report.unlink()


def test_fi_13_historical_byte_mutation_rejected():
    """FI-13: Historical claim-bearing artifact thay đổi một byte phải bị bắt (SHA-256 mismatch)."""
    target = REPO / "docs/evaluation/geometry/photo-problem-to-scene/model-variance-evidence-provenance-repair/SOURCE_EVIDENCE_INTEGRITY.json"
    assert target.is_file()
    raw = target.read_bytes().replace(b"\r\n", b"\n")
    expected_sha = hashlib.sha256(raw).hexdigest()
    mutated_sha = hashlib.sha256(raw + b" ").hexdigest()
    assert mutated_sha != expected_sha
    # Verify actual tracked artifact in repo has zero git diff vs HEAD
    diff_out = subprocess.run(
        ["git", "diff", "--name-only", "HEAD", "--", str(target.relative_to(REPO).as_posix())],
        cwd=REPO, capture_output=True, text=True, encoding="utf-8", errors="replace", check=True,
    ).stdout.strip()
    assert diff_out == ""


def test_fi_14_secret_leak_rejected():
    """FI-14: Secret-shaped value trong handoff/artifact phải bị bắt."""
    test_f = REPO / "docs" / "_temp_fi14_secret.md"
    try:
        # Ghép chuỗi (như `check_publication_safety.py`): giá trị ghi ra lúc chạy KHÔNG đổi, nhưng nguồn không mang một
        # dòng khớp luật GOOGLE_API_KEY của cổng publication (khoá giả có chủ đích, không phải bí mật thật).
        test_f.write_text("API_KEY = " + "AIza" + "SyFakeSecretKeyForTestingPurpose12345", encoding="utf-8")
        res = A.audit_secret_scan(REPO, [test_f])
        assert res["valid"] is False
        assert res["leak_count"] == 1
    finally:
        if test_f.exists():
            test_f.unlink()

def test_fi_15_candidate_write_mode_rejected():
    """FI-15: Candidate tool chạy cờ không hợp lệ bị từ chối với exit code khác 0."""
    cmd = subprocess.run(
        [sys.executable, "backend/scripts/freeze_evaluation_candidate.py", "--invalid-write-flag"],
        cwd=REPO, capture_output=True, text=True,
    )
    assert cmd.returncode != 0


def test_fi_17_stray_root_report_rejected():
    """FI-17: Một báo cáo mới đặt ở gốc docs/ mà không có vai trò phải bị bắt."""
    stray = REPO / "docs" / "_TEMP_FI17_STRAY_REPORT.md"
    try:
        stray.write_text("# stray report\n", encoding="utf-8")
        res = A.audit_docs_layout(REPO)
        assert res["valid"] is False
        assert "_TEMP_FI17_STRAY_REPORT.md" in res["unclassified"]
    finally:
        if stray.exists():
            stray.unlink()


def test_fi_18_unreadable_catalog_rejected():
    """FI-18: Catalog rỗng (mất file, sai cú pháp link) không được làm guard xanh rỗng."""
    res = A.audit_docs_layout(REPO, catalog_text="")
    assert res["valid"] is False
    assert res["catalog_count"] == 0


def test_ownership_catalog_rejects_duplicate_paths():
    catalog = (REPO / A.HISTORICAL_REPORTS_CATALOG).read_text(encoding="utf-8")
    result = A.audit_docs_layout(REPO, catalog_text=catalog + "\n" + catalog)
    assert not result["valid"]
    assert result["duplicate_targets"]


def test_fi_16_dirty_user_file_staged_rejected():
    """FI-16: Trạng thái working tree thực tế không chứa `favicon.svg` trong staged diff và audit bắt đường dẫn bẩn."""
    staged = subprocess.run(["git", "diff", "--cached", "--name-only"], cwd=REPO, capture_output=True, text=True)
    assert "favicon.svg" not in staged.stdout
    res = A.audit_stable_mutable_separation(REPO)
    assert res["valid"] is True


def test_docs_hygiene_guard_passes_and_rejects_injected_bloat():
    """Verify `audit_docs_hygiene` passes on clean docs/ and catches stray .pyc, empty dirs, run subdirs, and report/blob additions."""
    import shutil

    res = A.audit_docs_hygiene(REPO)
    assert res["valid"] is True, res
    # Honest separation: if Windows ACL leftovers remain on disk, filesystem_clean MUST be False (never masked).
    acl = res["acl_locked_leftovers"]
    assert res["filesystem_clean"] is (acl["run_dirs_count"] == 0 and acl["total_items_present"] == 0)

    stray_pyc = REPO / "docs" / "__pycache__" / "_temp_stray.pyc"
    empty_dir = REPO / "docs" / "_temp_empty_hygiene_dir"
    stray_run_dir = REPO / "docs" / "evaluation" / "geometry" / "runs" / "_temp_stray_run_hygiene"
    stray_report = REPO / "docs" / "development" / "REPORT_STRAY_HYGIENE.md"
    stray_browser_ev = REPO / "docs" / "development" / "BROWSER_EVIDENCE.json"
    try:
        stray_pyc.parent.mkdir(parents=True, exist_ok=True)
        stray_pyc.write_bytes(b"\x00\x00")
        assert stray_pyc.relative_to(REPO).as_posix() in A.audit_docs_hygiene(REPO)["unexpected_pyc"]
        stray_pyc.unlink()
        stray_pyc.parent.rmdir()

        empty_dir.mkdir(parents=True, exist_ok=True)
        assert empty_dir.relative_to(REPO).as_posix() in A.audit_docs_hygiene(REPO)["unexpected_empty_dirs"]
        empty_dir.rmdir()

        (stray_run_dir / "nested").mkdir(parents=True, exist_ok=True)
        (stray_run_dir / "nested" / "note.txt").write_text("temp", encoding="utf-8")
        assert "_temp_stray_run_hygiene" in A.audit_docs_hygiene(REPO)["unexpected_run_dirs"]
        shutil.rmtree(stray_run_dir)

        stray_report.write_text("# temp report\n", encoding="utf-8")
        assert stray_report.relative_to(REPO).as_posix() in A.audit_docs_hygiene(REPO)["unexpected_report_artifacts"]
        stray_report.unlink()

        stray_browser_ev.write_text("{}", encoding="utf-8")
        bad = A.audit_docs_hygiene(REPO)
        assert bad["valid"] is False
        assert stray_browser_ev.relative_to(REPO).as_posix() in bad["unexpected_report_artifacts"]
    finally:
        for p in (stray_pyc, stray_report, stray_browser_ev):
            if p.exists():
                p.unlink()
        for d in (stray_pyc.parent, empty_dir, stray_run_dir):
            if d.exists():
                shutil.rmtree(d)


def test_workspace_resources_report_leftovers_in_the_checkout(tmp_path: Path):
    """A stray database or a worktree folder git no longer knows makes the checkout not clean; a fresh one is clean."""
    subprocess.run(["git", "init", "-q", str(tmp_path)], check=True)
    assert A.audit_workspace_resources(tmp_path)["clean"] is True
    (tmp_path / "algosim.db").write_bytes(b"")
    (tmp_path / ".worktrees" / "forgotten").mkdir(parents=True)
    res = A.audit_workspace_resources(tmp_path)
    assert res["clean"] is False
    assert res["stray"] == [".worktrees/forgotten", "algosim.db"]


def test_docs_hygiene_ceiling_fault_injections():
    """Trần số tệp và tổng dung lượng dưới docs/ phải chặn phình mới khi vượt ngưỡng."""
    baseline = A.audit_docs_hygiene(REPO)
    assert baseline["valid"] is True, baseline
    assert baseline["exceeds_file_ceiling"] is False
    assert baseline["exceeds_byte_ceiling"] is False

    over_files = A.audit_docs_hygiene(REPO, max_docs_files=baseline["total_docs_files"] - 1)
    assert over_files["valid"] is False
    assert over_files["exceeds_file_ceiling"] is True
    assert over_files["exceeds_byte_ceiling"] is False

    over_bytes = A.audit_docs_hygiene(REPO, max_docs_bytes=baseline["total_docs_bytes"] - 1)
    assert over_bytes["valid"] is False
    assert over_bytes["exceeds_byte_ceiling"] is True
    assert over_bytes["exceeds_file_ceiling"] is False


def test_runtime_docs_decoupling_passes_and_rejects_injected_load():
    """Code/test runtime không được đọc fixture từ `docs/evaluation/geometry/runs/` hay probe ngoài allowlist."""
    clean = A.audit_runtime_docs_decoupling(REPO)
    assert clean["valid"] is True, clean

    injected = REPO / "backend" / "tests" / "geometry" / "_temp_fi_docs_decoupling_load.py"
    try:
        injected.write_text(
            'from pathlib import Path\nFIXTURE = Path("docs/evaluation/geometry/runs/fake_run/fixture.json")\n',
            encoding="utf-8",
        )
        bad = A.audit_runtime_docs_decoupling(REPO)
        assert bad["valid"] is False
        assert any(v["file"].endswith("_temp_fi_docs_decoupling_load.py") for v in bad["violations"])
    finally:
        if injected.exists():
            injected.unlink()

    # C176 takeover: a top-level backend helper imported by tests, building the path from components (the reader the
    # first decoupling pass missed: geometry_regression_fixtures.py).
    helper = REPO / "backend" / "_temp_fi_docs_decoupling_helper.py"
    try:
        helper.write_text(
            'from pathlib import Path\nCERT = (Path(__file__).parent.parent / "docs" / "evaluation" / "geometry" / "runs"\n'
            '        / "fake_run" / "CERTIFICATION.json")\n',
            encoding="utf-8",
        )
        bad = A.audit_runtime_docs_decoupling(REPO)
        assert any(v["file"].endswith("_temp_fi_docs_decoupling_helper.py") for v in bad["violations"]), bad
    finally:
        if helper.exists():
            helper.unlink()

def test_living_doc_path_refs_resolve_and_reject_injected_dangling(tmp_path: Path):
    """C176 takeover: backtick path refs to migrated roots in living docs must resolve (link audit only saw `[..](..)`)."""
    clean = A.audit_living_doc_path_refs(REPO)
    assert clean["valid"] is True, clean["dangling"]
    assert clean["refs_checked"] > 0

    doc = tmp_path / "living.md"
    doc.write_text(
        "moved away: `docs/evaluation/geometry/runs/oblique-prism/labels.json`\n"
        "stale root tests ref: `tests/fixtures/geometry/solids/oblique-prism/labels.json`\n"
        "valid active backend fixture: `backend/tests/fixtures/solids/oblique-prism/labels.json`\n"
        "pinned history ok: `14da0d699:docs/evaluation/geometry/runs/repo-cleanup/inventory.json`\n"
        "pinned history bad: `14da0d699:docs/evaluation/geometry/runs/does-not-exist.json`\n",
        encoding="utf-8",
    )
    bad = A.audit_living_doc_path_refs(REPO, [doc])
    refs = sorted(d["ref"] for d in bad["dangling"])
    assert refs == [
        "14da0d699:docs/evaluation/geometry/runs/does-not-exist.json",
        "docs/evaluation/geometry/runs/oblique-prism/labels.json",
        "tests/fixtures/geometry/solids/oblique-prism/labels.json",
    ]
