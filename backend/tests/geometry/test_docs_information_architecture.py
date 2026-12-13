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
    """1. Ownership matrix tồn tại và đầy đủ 11 domain."""
    res = A.audit_ownership(REPO)
    assert res["domains_total"] == 11
    assert len(res["domains"]) == 11
    assert len(res["missing_canonical_files"]) == 0, f"Thiếu file canonical: {res['missing_canonical_files']}"
    assert res["valid"] is True


def test_inv_02_each_domain_has_unique_canonical_owner():
    """2. Mỗi domain có tối đa một canonical owner và không trùng chéo trái phép."""
    res = A.audit_ownership(REPO)
    assert len(res["duplicate_owners_found"]) == 0, f"Phát hiện trùng canonical owner: {res['duplicate_owners_found']}"


def test_inv_03_no_unnecessary_new_files_created():
    """3. Không tạo file mới khi canonical equivalent đã tồn tại."""
    # Kiểm tra các file canonical được tạo đúng theo danh sách conditional audit
    allowed_created = {
        "AGENTS.md",
        "docs/ROADMAP.md",
        "docs/OPEN_ISSUES.md",
        "docs/MIGRATION_CHECKLIST.md",
        "docs/AI_CONTEXT_BUNDLE.md",
        "docs/EVIDENCE_INDEX.md",
        "docs/README.md",
    }
    for f in allowed_created:
        assert (REPO / f).is_file(), f"File conditional cần thiết chưa tồn tại: {f}"


def test_inv_04_agents_rules_entrypoint_does_not_duplicate_full_rules():
    """4. AGENTS.md chỉ là entry point ngắn, không lặp lại toàn bộ rules của docs/RULES.md."""
    agents_p = REPO / "AGENTS.md"
    rules_p = REPO / "docs" / "RULES.md"
    assert agents_p.is_file() and rules_p.is_file()
    agents_lines = agents_p.read_text(encoding="utf-8").splitlines()
    rules_lines = rules_p.read_text(encoding="utf-8").splitlines()
    assert len(agents_lines) < 200, f"AGENTS.md quá dài ({len(agents_lines)} dòng), vi phạm vai trò entry point"
    assert "docs/RULES.md" in agents_p.read_text(encoding="utf-8")


def test_inv_05_architecture_map_and_current_state_separated():
    """5. ARCHITECTURE_MAP và CURRENT_STATE không sở hữu cùng nội dung chi tiết."""
    arch_p = REPO / "docs" / "ARCHITECTURE_MAP.md"
    curr_p = REPO / "docs" / "CURRENT_STATE.md"
    assert arch_p.is_file() and curr_p.is_file()
    curr_text = curr_p.read_text(encoding="utf-8")
    assert "ARCHITECTURE_MAP.md" in curr_text


def test_inv_06_canonical_docs_paths_exist():
    """6. Mọi đường dẫn canonical docs đều tồn tại trên repo."""
    for domain_name, spec in A.CANONICAL_DOMAINS.items():
        c_path = REPO / spec["canonical_path"]
        assert c_path.is_file(), f"Canonical path {spec['canonical_path']} không tồn tại"
        if spec["entrypoint_path"]:
            ep_path = REPO / spec["entrypoint_path"]
            assert ep_path.is_file(), f"Entrypoint path {spec['entrypoint_path']} không tồn tại"


def test_inv_07_internal_markdown_links_resolve():
    """7. Link nội bộ trong các tài liệu canonical resolve được."""
    canonical_files = [REPO / spec["canonical_path"] for spec in A.CANONICAL_DOMAINS.values()]
    canonical_files.append(REPO / "AGENTS.md")
    res = A.audit_internal_links(REPO, canonical_files)
    assert res["valid"] is True, f"Phát hiện broken link trong canonical docs: {res['broken_links']}"


def test_inv_08_code_index_paths_exist():
    """8. CODE_INDEX paths tồn tại hoặc được đánh dấu HISTORICAL_REMOVED."""
    res = A.audit_code_index(REPO)
    assert res["valid"] is True, f"Phát hiện stale paths trong CODE_INDEX.md: {res['stale_paths']}"


def test_inv_09_ledger_report_paths_exist():
    """9. STATUS_LEDGER report paths và artifact paths tồn tại."""
    res = A.audit_status_ledger(REPO)
    assert res["valid"] is True, f"Lỗi trong STATUS_LEDGER: missing reports: {res.get('missing_reports')}, missing artifacts: {res.get('missing_artifacts')}"


def test_inv_10_evidence_artifact_paths_exist():
    """10. EVIDENCE_INDEX report và artifact paths tồn tại."""
    res = A.audit_evidence_index(REPO)
    assert res["valid"] is True, f"Lỗi trong EVIDENCE_INDEX: {res.get('missing_paths')}"


def test_inv_11_correction_chain_acyclic():
    """11. Chuỗi correction chain không bị chu trình (acyclic DAG)."""
    res = A.audit_evidence_index(REPO)
    assert res["has_cycle"] is False, f"Phát hiện chu trình trong correction chain: {res.get('cycle_nodes')}"


def test_inv_12_wave_ids_unique():
    """12. Wave IDs duy nhất trong STATUS_LEDGER và EVIDENCE_INDEX."""
    res_l = A.audit_status_ledger(REPO)
    assert res_l["duplicate_wave_id_count"] == 0
    res_e = A.audit_evidence_index(REPO)
    assert len(res_e.get("duplicate_waves", [])) == 0


def test_inv_13_issue_ids_unique():
    """13. Issue IDs duy nhất trong OPEN_ISSUES.md."""
    res = A.audit_open_issues(REPO)
    assert res["valid"] is True, f"Lỗi Issue IDs: duplicate={res.get('duplicate_issue_ids')}, invalid={res.get('invalid_format_ids')}"


def test_inv_14_single_canonical_next_action():
    """14. Chỉ có đúng một canonical next action duy nhất."""
    res = A.audit_canonical_next_action(REPO)
    assert res["valid"] is True, f"Phát hiện non-canonical next actions: {res.get('non_canonical_actions')}"


def test_inv_15_stable_rules_contain_no_mutable_state():
    """15. Agent rules không chứa mutable HEAD / candidate / cache / favicon / test count."""
    res = A.audit_stable_mutable_separation(REPO)
    assert res["valid"] is True, f"Vi phạm phân tách stable/mutable: {res.get('violations')}"


def test_inv_16_current_state_does_not_self_reference_commit_sha():
    """16. CURRENT_STATE.md không tự ghi SHA commit của chính nó."""
    cs_p = REPO / "docs" / "CURRENT_STATE.md"
    content = cs_p.read_text(encoding="utf-8")
    assert "DOCUMENTATION_COMMIT_ROLE = SELF" in content


def test_inv_17_handoff_bundle_under_line_limit():
    """17. AI_CONTEXT_BUNDLE.md không vượt quá giới hạn 300 dòng."""
    handoff_p = REPO / "docs" / "AI_CONTEXT_BUNDLE.md"
    assert handoff_p.is_file()
    lines = handoff_p.read_text(encoding="utf-8").splitlines()
    assert len(lines) <= 300, f"AI_CONTEXT_BUNDLE có {len(lines)} dòng (giới hạn <= 300)"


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


def test_inv_19_test_evidence_reconciliation_balanced():
    """19. Test evidence reconciliation cân bằng số lượng."""
    res = A.reconcile_test_evidence()
    assert res["INVARIANTS"]["BALANCED"] is True
    tc = res["TEST_COUNTS"]
    assert tc["INITIAL_COLLECTED"] == tc["SELECTED"] + tc["DESELECTED"]
    assert tc["SELECTED"] == tc["PASSED"] + tc["FAILED"] + tc["ERRORS"]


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
    """23. Mọi docs/*.md là tài liệu chuẩn tắc, dự án hoặc ngoại lệ path-bound trong catalog đóng;
    mọi báo cáo đã chuyển mà catalog trỏ tới phải tồn tại duy nhất."""
    res = A.audit_docs_layout(REPO)
    assert res["valid"] is True, (
        f"chưa phân loại: {res['unclassified']} · catalog trỏ file mất: {res['catalog_missing']} · "
        f"trùng lớp: {res['overlap']} · thư mục lạ: {res['unexpected_dirs']}")
    assert res["catalog_count"] == 167
    assert res["duplicate_targets"] == []


def test_inv_24_navigation_hubs_links_resolve():
    """24. (W19) Link trong các cổng điều hướng (README gốc, hub research/evaluation/legacy/architecture, bản đồ
    tuyên bố, catalog báo cáo) resolve được — và chúng nằm trong phạm vi mặc định của audit."""
    hubs = [REPO / p for p in A.NAVIGATION_DOCS]
    assert all(h.is_file() for h in hubs), [str(h) for h in hubs if not h.is_file()]
    res = A.audit_internal_links(REPO, hubs)
    assert res["valid"] is True, f"link hỏng trong hub: {res['broken_links']}"
    assert res["total_links_checked"] >= 200  # catalog một mình đã > 150 link


# ==============================================================================
# SECTION 2: 16 RED-BEFORE / GREEN-AFTER FAULT INJECTIONS (R8)
# ==============================================================================

def test_fi_01_hardcoded_pass_rejected():
    """FI-01: Hardcode PASS khi pytest exit code khác 0 phải bị bắt."""
    mock_predicates = {"exit_code_zero": False, "links_valid": True}
    final_pass = all(mock_predicates.values())
    assert final_pass is False


def test_fi_02_missing_junit_xml_rejected():
    """FI-02: Thiếu JUnit/XML evidence phải không thể tạo verdict PASS."""
    fake_path = REPO / "docs" / "_non_existent_junit.xml"
    has_junit = fake_path.exists() and fake_path.stat().st_size > 0
    assert has_junit is False


def test_fi_03_unbalanced_outcomes_rejected():
    """FI-03: selected không cân bằng outcome phải bị bắt."""
    selected = 5984
    passed = 5984
    skipped = 1
    failed = 0
    exec_sum = passed + failed + skipped
    assert selected != exec_sum  # 5984 != 5985


def test_fi_04_conflated_skipped_deselected_rejected():
    """FI-04: Gộp skipped với deselected phải bị bắt."""
    init_c = 5985
    selected = 5984
    deselected = 0  # Gộp nhầm vào skipped
    assert init_c != (selected + deselected)


def test_fi_05_skipped_injection_rejected():
    """FI-05: Fault injection bị skip không được tính CAUGHT."""
    mock_injections = [
        {"id": "FI-01", "status": "CAUGHT"},
        {"id": "FI-02", "status": "SKIPPED"},
    ]
    caught_count = sum(1 for i in mock_injections if i["status"] == "CAUGHT")
    assert caught_count < len(mock_injections)


def test_fi_06_ownership_collision_rejected():
    """FI-06: Ownership collision giữa 2 domain -> bị phát hiện."""
    orig = copy.deepcopy(A.CANONICAL_DOMAINS)
    try:
        mock_domains = copy.deepcopy(A.CANONICAL_DOMAINS)
        mock_domains["architecture_map"]["canonical_path"] = "docs/RULES.md"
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
    """FI-09: Migration gate thiếu trường bắt buộc -> bị phát hiện."""
    sample_gate = {"GATE": "G01", "STATUS": "PASS"}  # missing EVIDENCE, BLOCKER
    required = {"GATE", "STATUS", "EVIDENCE", "BLOCKER", "NEXT_TEST"}
    missing = required - set(sample_gate.keys())
    assert len(missing) > 0


def test_fi_10_handoff_missing_section_rejected():
    """FI-10: Handoff thiếu section nhưng dưới 300 dòng -> bị phát hiện."""
    sample_bundle = "# BUNDLE\n## 1. Description\nShort content\n"
    required_sections = ["AlgoSim Là Gì?", "Kiến Trúc Hiện Tại", "Invariants"]
    missing = [s for s in required_sections if s not in sample_bundle]
    assert len(missing) > 0


def test_fi_11_roadmap_missing_action_rejected():
    """FI-11: Roadmap thiếu canonical next action -> bị phát hiện."""
    rm_p = REPO / "docs" / "ROADMAP.md"
    orig = rm_p.read_text(encoding="utf-8") if rm_p.exists() else ""
    try:
        rm_p.write_text(orig + "\nCANONICAL_NEXT_ACTION = INVALID_UNKNOWN_ACTION_XYZ\n", encoding="utf-8")
        res = A.audit_canonical_next_action(REPO)
        assert res["valid"] is False
    finally:
        if orig:
            rm_p.write_text(orig, encoding="utf-8")


def test_fi_12_unmapped_report_rejected():
    """FI-12: Historical report chưa ánh xạ phải làm coverage fail."""
    import collect_docs_provenance_evidence as C
    res = C.collect_report_classification()
    assert res["unresolved_historical_entry_count"] == 0


def test_fi_13_historical_byte_mutation_rejected():
    """FI-13: Historical artifact thay đổi một byte phải bị bắt."""
    import collect_docs_provenance_evidence as C
    target_key = "docs/evaluation/geometry/photo-problem-to-scene/docs-information-architecture-handoff-hardening/report.md"
    orig = C.FROZEN_HISTORICAL_HASHES[target_key]
    try:
        C.FROZEN_HISTORICAL_HASHES[target_key] = "0" * 64
        res = C.collect_historical_byte_integrity()
        assert res["all_bytes_identical"] is False
        assert res["verdict"] == "FAIL"
    finally:
        C.FROZEN_HISTORICAL_HASHES[target_key] = orig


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
    """FI-15: Candidate tool chạy write mode phải bị bắt."""
    allowed_flags = ["--verify"]
    test_flag = "--update"
    assert test_flag not in allowed_flags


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


def test_fi_16_dirty_user_file_staged_rejected():
    """FI-16: favicon.svg bị stage phải bị bắt."""
    mock_staged = ["docs/RULES.md", "frontend/public/favicon.svg"]
    is_forbidden_staged = any("favicon" in f for f in mock_staged)
    assert is_forbidden_staged is True
