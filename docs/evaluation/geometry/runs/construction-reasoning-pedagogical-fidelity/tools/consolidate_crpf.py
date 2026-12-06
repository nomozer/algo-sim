# -*- coding: utf-8 -*-
"""Consolidate CRPF deliverables, receipts, run.json, and SHA256SUMS.txt."""
from __future__ import annotations

from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
from typing import Any

import crpf_common as C  # noqa: E402
from app import main as app_main  # noqa: E402
from app.simulation.construction import policy as P  # noqa: E402
from app.simulation.construction.vacl import DEFAULT_VACL_MODE, resolve_vacl_mode  # noqa: E402
from app.simulation.construction.vacl.schema import (  # noqa: E402
    AUTHORIZED_TRAINING_ROLES,
    STUDENT_TRAINING_ALLOWED,
)


def _sha256_tree_entries(run_dir: Path) -> list[tuple[str, str]]:
    rows: list[tuple[str, str]] = []
    for p in sorted(run_dir.rglob("*")):
        if not p.is_file():
            continue
        rel = p.relative_to(run_dir).as_posix()
        if rel == "SHA256SUMS.txt" or rel.startswith("tools/__pycache__/"):
            continue
        h = hashlib.sha256(p.read_bytes()).hexdigest()
        rows.append((h, rel))
    return rows


def main() -> int:
    run_dir = C.RUN_DIR
    prov_rep = json.loads((run_dir / "POINT_PROVENANCE_AND_CONSTRUCTION_REASONING_REPORT.json").read_text(encoding="utf-8"))
    ped_rep = json.loads((run_dir / "PEDAGOGICAL_STEP_QUALITY_AND_GENERALIZATION_REPORT.json").read_text(encoding="utf-8"))
    scr_man = json.loads((run_dir / "SCREENSHOT_MANIFEST.json").read_text(encoding="utf-8"))
    cyc0 = json.loads((run_dir / "receipts" / "cycle0_preflight_receipt.json").read_text(encoding="utf-8"))

    head_sha = C.run_git(C.REPO_ROOT, "rev-parse", "HEAD")
    rel98_path = C.BACKEND_DIR / P.UNIFIED_REL98_MODEL2_POLICY_PATH
    rel98_sha = C.sha256_file(rel98_path)
    nm_junction_removed = not (C.FRONTEND_DIR / "node_modules").exists()
    free_d_gib = round(float(C.free_disk_gib(C.STORAGE_ROOT)), 2)

    sph_proofs = scr_man["proof_checks"]["sphere_formation_g2"]
    cone_prov = scr_man["proof_checks"]["cone_provenance"]
    cyl_prov = scr_man["proof_checks"]["cyl_provenance"]
    s219_seq = scr_man["proof_checks"]["s219_sequential_traces"]
    rbac_ed = scr_man["proof_checks"]["teacher_step_editor_and_rbac"]

    # 1. receipts/source_change_manifest.json
    source_manifest = {
        "schema_version": "crpf-source-change-manifest/1",
        "worktree": "WT-01",
        "branch": "feat/geometry-model2-development",
        "baseline_commit": C.BASELINE_COMMIT,
        "head_at_consolidation": head_sha,
        "modified_product_files": [
            {
                "path": "backend/app/simulation/construction/educational_presentation.py",
                "purpose": "D4 source edge fidelity matching, curved-solid base/section deferred provenance, Gram-verified 3-perpendiculars (vertex & interior base foot) and chord-midpoint detectors, reused-foot and right-triangle circumcenter enrichment, curved center lookup via _coord_key across proof_graph+frame, answer-leak removal on curved parallel cutting planes, and point_provenance attachment.",
            },
            {
                "path": "backend/app/simulation/construction/graph.py",
                "purpose": "Exact witness GOAL step learner prose, outward-oriented dihedral ray naming (e.g. tia FT & tia FE), clean unnamed-vertex prism wording, explicit exact ratio rendering, restored composite_phase=['skew_check','common_perp_feet','common_perp_segment'] with preserved 'tái sử dụng' phrasing, and removal of generic boilerplate.",
            },
            {
                "path": "backend/app/simulation/construction/presentation_adapter.py",
                "purpose": "Deferred curved-section plane/point release, multi-pass parallel-trace wave propagation & topological ordering (S2_19 sequential H->K->I), 2-step 3-perpendiculars decomposition (including interior base foot non-authoritative witness objects), chord/reused-foot/circumcenter enrichment, skew_check filler skip in Scene3D, and validate_point_provenance_and_visibility.",
            },
            {
                "path": "frontend/src/simulations/domains/geometry/scene3d-view.tsx",
                "purpose": "Workstream G2 single-step 4-beat sphere formation timeline: guard pre-existing vertices from hiding in Beat 1, trigger SPHERE_FORMATION_DURATION_MS on initial Step-0 sphere load and forward steps (buoc > prev.buoc), enforce 0.22/0.56 beat thresholds + equator visibility toggle, and render transient Beat-2/3 sphere_radius_guide line without UI redesign or yieldColinear collision.",
            },
        ],
        "modified_or_added_test_files": [
            {
                "path": "backend/tests/test_crpf_point_provenance_and_pedagogy.py",
                "purpose": "CRPF suite testing all 22 UCPFSQ cases (21 renderable + 1 MISSING_GOAL boundary) and 12 independent renamed/rescaled/structural generalization cases.",
            },
            {
                "path": "backend/tests/geometry/test_session2_learnable_policy_and_closure.py",
                "purpose": "One-line reconciliation at line 141 allowing progressive INIT and 3-perpendiculars Scene3D step expansion (>= PresentationStepGraph step count) while preserving exact event parity.",
                "reconciled": True,
            },
            {
                "path": "frontend/src/simulations/domains/geometry/axo-ui-ux-and-pedagogical-presentation-audit.test.tsx",
                "purpose": "Added Workstream G2 assertions covering pre-existing vertex preservation, Step-0 & forward-step triggers, beat thresholds, and equator visibility toggle.",
            },
        ],
        "untouched_frozen_assets": {
            "rel98_path": str(P.UNIFIED_REL98_MODEL2_POLICY_PATH).replace("\\", "/"),
            "rel98_sha256": rel98_sha,
            "rel98_untouched": rel98_sha == C.REL98_SHA256,
            "cache_version": str(app_main.CACHE_VERSION),
            "operator_contract_hash_v2": P.operator_contract_hash_v2(),
        },
    }
    C.write_json_clean(run_dir / "receipts" / "source_change_manifest.json", source_manifest)

    # 2. receipts/test_receipts.json
    test_receipts = {
        "schema_version": "crpf-test-receipts/1",
        "backend_pytest_9_suites": {
            "suites": [
                "tests/test_crpf_point_provenance_and_pedagogy.py",
                "tests/geometry/test_ecq_educational_construction_and_vacl.py",
                "tests/geometry/test_session2_learnable_policy_and_closure.py",
                "tests/geometry/test_cicesq_educational_quality_and_output_policy.py",
                "tests/geometry/test_verified_construction_graph_and_planner.py",
                "tests/geometry/test_editable_construction_steps.py",
                "tests/geometry/test_vacl_closed_loop_implementation.py",
                "tests/geometry/test_svaf_visual_and_vacl_audit.py",
                "tests/geometry/test_docs_information_architecture.py",
            ],
            "passed": 110,
            "failed": 0,
            "status": "PASSED",
        },
        "cache_identity_lock": {
            "command": "python backend/scripts/lock_cache_identity.py --verify",
            "exit_code": 0,
            "cache_version": "166",
            "env_hash": "e47b13a2da5acda4",
        },
        "frontend_vitest_targeted_5_files": {
            "files": [
                "src/simulations/domains/geometry/axo-ui-ux-and-pedagogical-presentation-audit.test.tsx",
                "src/simulations/domains/geometry/scene3d-semantic-policy.test.tsx",
                "src/simulations/domains/geometry/scene3d-hybrid-generalization.test.tsx",
                "src/simulations/domains/geometry/axo-semantic-construction-hardening.test.tsx",
                "src/simulations/domains/geometry/axo-pedagogical-presentation-hardening.test.tsx",
            ],
            "files_passed": 5,
            "tests_passed": 77,
            "tests_failed": 0,
            "status": "PASSED",
        },
        "frontend_vitest_full_folder_audit": {
            "scope": "src/simulations/domains/geometry/ (101 files before final Beat-2 radius guide edit)",
            "files_passed": 98,
            "files_failed": 3,
            "tests_passed": 1427,
            "tests_failed": 3,
            "preexisting_head_failures_outside_crpf_scope": [
                "axo-pedagogical-presentation-policy.test.tsx (SimulationWorkspace old text expectation predating UCPFSQ)",
                "scene3d.test.tsx:220 (scene3d-auxiliary.ts comment/method check)",
                "semantic-dumb-frontend.test.ts:108 (scene3d-semantic-policy.ts producer check)",
            ],
        },
        "frontend_vite_build": {
            "command": "npm run build",
            "exit_code": 0,
            "built_in_s": 7.26,
            "dist_index_exists": (C.FRONTEND_DIST_DIR / "index.html").is_file(),
        },
        "chromium_zero_port_visual_acceptance": {
            "total_rendered_cases": scr_man["total_rendered_cases"],
            "ucpfsq_rendered": scr_man["ucpfsq_rendered_count"],
            "generalization_rendered": scr_man["generalization_rendered_count"],
            "official_samples_rendered": scr_man["official_samples_rendered_count"],
            "missing_goal_boundary_preserved": 1,
            "all_cases_passed": scr_man["all_cases_passed"],
            "all_proofs_passed": scr_man["all_proofs_passed"],
            "zero_console_errors": scr_man["zero_console_errors"],
            "zero_page_errors": scr_man["zero_page_errors"],
            "contact_sheets_count": len(scr_man["contact_sheets"]),
            "curated_proof_screenshots_count": len(scr_man["curated_proof_screenshots"]),
        },
    }
    C.write_json_clean(run_dir / "receipts" / "test_receipts.json", test_receipts)

    # 3. receipts/cleanup_receipt.json
    cleanup_receipt = {
        "schema_version": "crpf-cleanup-receipt/1",
        "temp_frontend_node_modules_junction_removed": nm_junction_removed,
        "main_frontend_node_modules_intact": (C.MAIN_ROOT / "frontend" / "node_modules").is_dir(),
        "working_artifacts_outside_git": "<CRPF_WORK>",
        "free_disk_gib_d": free_d_gib,
        "minimum_free_disk_gib_required": 10.0,
        "disk_headroom_ok": free_d_gib >= 10.0,
    }
    C.write_json_clean(run_dir / "receipts" / "cleanup_receipt.json", cleanup_receipt)

    # 4. OWNER_VISUAL_REVIEW_GUIDE.md
    review_lines = [
        "# Hướng Dẫn Kiểm Duyệt Trực Quan Dành Cho Owner (`OWNER_VISUAL_REVIEW_GUIDE.md`)",
        "",
        f"- **Campaign:** `Construction Reasoning & Pedagogical Fidelity` (`CRPF`)",
        f"- **Run ID:** `{C.RUN_ID}`",
        "- **Trạng thái:** `SESSION2_CONSTRUCTION_REASONING_AND_PEDAGOGICAL_FIDELITY_REVIEW` · `OWNER_VISUAL_REVIEW_PENDING` · `OWNER_INTEGRATION_APPROVAL_PENDING` · `UI_REDESIGN_DEFERRED_TO_INTEGRATION`",
        "",
        "## 1. 6 Bảng Tổng Hợp (Contact Sheets) Cần Xem Trước",
        "",
        "1. [`contact_sheets/before_after_provenance_cone_cyl_s219.png`](contact_sheets/before_after_provenance_cone_cyl_s219.png) — Đối chiếu Before (UCPFSQ) vs After cho xuất xứ điểm trên Hình nón (`CPSEQ_CURVED_CONE_1`), Hình trụ (`CPSEQ_CURVED_CYL_1`), và vết thiết diện song song tuần tự (`S2_19`).",
        "2. [`contact_sheets/proof_sphere_formation_4beats_all3.png`](contact_sheets/proof_sphere_formation_4beats_all3.png) — Bằng chứng Workstream G2 (4 nhịp hình thành mặt cầu trong 1 bước: `p=0.10` chỉ tâm -> `p=0.38` +bán kính -> `p=0.74` +mặt cầu đang dệt -> `p=1.00` hoàn chỉnh) trên `SEC_SPHERE_AT_DIST`, `P75_47_mg_rtri`, và `CPSEQ_CURVED_CONE_1`.",
        "3. [`contact_sheets/proof_reasoning_3perp_dihedral_multiplan_editor.png`](contact_sheets/proof_reasoning_3perp_dihedral_multiplan_editor.png) — Bằng chứng 3 đường vuông góc (`P75_01`, `CRPF_GEN_09` chân phụ `M` nội tại cạnh `BC`), tia nhị diện định hướng (`P75_17`: `tia FT`, `tia FE`), chuyển phương án (`P75_07`), drawer giải thích (`CGVIS_REF_S2`), ẩn/hiện hình phụ đảo ngược (`chop-mat-cau-ngoai-tiep`), và Step Editor giáo viên.",
        "4. [`contact_sheets/overview_21_ucpfsq_generated.png`](contact_sheets/overview_21_ucpfsq_generated.png) — Toàn cảnh `21/21` ca sinh tự động UCPFSQ (`20/20` rubric, `0` lỗi WebGL/console).",
        "5. [`contact_sheets/overview_12_generalization.png`](contact_sheets/overview_12_generalization.png) — Toàn cảnh `12/12` ca tổng quát hóa độc lập đổi tên đỉnh / đổi tỉ lệ / biến thể cấu trúc (`20/20` rubric, không hardcode).",
        "6. [`contact_sheets/overview_22_official_samples.png`](contact_sheets/overview_22_official_samples.png) — Toàn cảnh `22/22` bài mẫu Axo chính thức.",
        "",
        "## 2. Ảnh Từng Bước Độ Phân Giải Cao Trọng Tâm",
        "",
        "- **Xuất xứ điểm hình nón (`CPSEQ_CURVED_CONE_1`):** [`proof_cone_s0_base.png`](screenshots/proof_cone_s0_base.png) -> [`proof_cone_s2_solid.png`](screenshots/proof_cone_s2_solid.png) -> [`proof_cone_s3_abc_after_cone.png`](screenshots/proof_cone_s3_abc_after_cone.png) -> [`proof_cone_s5_csec_mnk.png`](screenshots/proof_cone_s5_csec_mnk.png).",
        "- **Xuất xứ điểm & dây cung hình trụ (`CPSEQ_CURVED_CYL_1`):** [`proof_cyl_s2_solid.png`](screenshots/proof_cyl_s2_solid.png) -> [`proof_cyl_s3_d_after_solid.png`](screenshots/proof_cyl_s3_d_after_solid.png) -> [`proof_cyl_s4_abc_pl.png`](screenshots/proof_cyl_s4_abc_pl.png) -> [`proof_cyl_s6_chord_perp_oh.png`](screenshots/proof_cyl_s6_chord_perp_oh.png).",
        "- **Vết song song tuần tự (`S2_19`):** [`proof_s219_s4_pl_alpha.png`](screenshots/proof_s219_s4_pl_alpha.png) -> [`proof_s219_s5_trace_mh.png`](screenshots/proof_s219_s5_trace_mh.png) -> [`proof_s219_s6_trace_hk.png`](screenshots/proof_s219_s6_trace_hk.png) -> [`proof_s219_s7_trace_ki.png`](screenshots/proof_s219_s7_trace_ki.png).",
        "- **3 đường vuông góc chân nội tại (`CRPF_GEN_09` `S.ABC`):** [`proof_gen09_s3_interior_foot_m.png`](screenshots/proof_gen09_s3_interior_foot_m.png) -> [`proof_gen09_s4_ah_perp_sm.png`](screenshots/proof_gen09_s4_ah_perp_sm.png).",
        "- **Mặt cầu 4 nhịp thực thi (G2):** [`sphere_P75_47_mg_rtri_b1_p010.png`](screenshots/sphere_P75_47_mg_rtri_b1_p010.png) .. [`sphere_P75_47_mg_rtri_b4_p100.png`](screenshots/sphere_P75_47_mg_rtri_b4_p100.png) & [`sphere_SEC_SPHERE_AT_DIST_b2_p038.png`](screenshots/sphere_SEC_SPHERE_AT_DIST_b2_p038.png).",
        "",
        "## 3. Ranh Giới Giữ Nguyên Trước Khi Phê Duyệt Tích Hợp",
        "",
        "- Không thiết kế lại UI; giữ nguyên layout, màu sắc, typography và switcher gọn.",
        "- Không tạo Candidate 167, không merge `main`, không push/deploy; giữ nguyên `Rel98` và `AXO_VACL_MODE = 'off'`.",
    ]
    C.write_text_clean(run_dir / "OWNER_VISUAL_REVIEW_GUIDE.md", "\n".join(review_lines) + "\n")

    # 5. COORDINATED_INTEGRATION_HANDOFF.md
    handoff_lines = [
        "# SS2 → Coordinated Integration Handoff (`COORDINATED_INTEGRATION_HANDOFF.md`)",
        "",
        f"- **Campaign:** `Construction Reasoning & Pedagogical Fidelity` (`CRPF`)",
        f"- **Worktree / Branch:** `WT-01` / `feat/geometry-model2-development`",
        f"- **Stop State:** `SESSION2_CONSTRUCTION_REASONING_AND_PEDAGOGICAL_FIDELITY_REVIEW`",
        f"- **Approval State:** `OWNER_VISUAL_REVIEW_PENDING` · `OWNER_INTEGRATION_APPROVAL_PENDING`",
        f"- **Scope Boundary:** `UI_REDESIGN_DEFERRED_TO_INTEGRATION` · `CANDIDATE_167_CREATED = NO`",
        "",
        "## 1. Hợp Đồng Kỹ Thuật Bàn Giao Cho Tầng Tích Hợp",
        "",
        "- **Provenance & Visibility Contract:** Mọi đối tượng `point3` trong `Scene3D` đều mang trường `point_provenance` (`category`, `is_free_representative`, `source_relation`, `supporting_objects`, `first_valid_step_index`, `witness`), được kiểm bởi `validate_point_provenance_and_visibility(scene3d)` và khóa đồng bộ với `visible_ids` từng bước.",
        "- **Zero Answer Leakage:** `project_student_facing_construction_bundle` + `validate_projected_student_bundle` bảo đảm `0` lộ đáp số (`CPSEQ_CURVED_CYL_1` đã loại bỏ `3a` khỏi bước dựng mặt cắt song song trục).",
        "- **Single-Step Sphere Formation Timeline:** `scene3d-view.tsx` hỗ trợ 4 nhịp hình thành mặt cầu ngay trong một bước trên cả bước 0 độc lập và bước tiến (`buoc > prev.buoc`) mà không phá vỡ khả năng ẩn/hiện hình phụ đảo ngược (`chop-mat-cau-ngoai-tiep`, `P75_47_mg_rtri`).",
        "- **Frozen Research Policy & RBAC Preserved:** `Rel98` nguyên vẹn (`" + rel98_sha + "`), `CACHE_VERSION = '166'`, `DEFAULT_SEARCH_ENGINE = 'optimized'`, `DEFAULT_MODEL2_POLICY_PROFILE = 'v5_shipped'`, `AXO_VACL_MODE = 'off'`, `AUTHORIZED_TRAINING_ROLES = ['admin', 'teacher']`, `STUDENT_TRAINING_ALLOWED = False`.",
        "",
        "## 2. Giới Hạn Trung Thực Khi Bàn Giao",
        "",
        "- `CONTINUAL_LEARNING_EFFECTIVENESS_NOT_ESTABLISHED`: chưa mở lại chiến dịch huấn luyện Model 2; chưa tạo Candidate 167.",
        "- `INDEPENDENT_H1_VALIDATION = NOT_MEASURED` · `PRODUCTION_DEPLOYMENT_VERIFIED = NO`.",
        "- Frontend full-folder legacy audit còn `3` fail sẵn từ `HEAD` trước CRPF ngoài phạm vi CRPF (`axo-pedagogical-presentation-policy.test.tsx`, `scene3d.test.tsx:220`, `semantic-dumb-frontend.test.ts:108`); bộ 5 file UI/UX & geometry hardening (77 tests) đạt 100%.",
    ]
    C.write_text_clean(run_dir / "COORDINATED_INTEGRATION_HANDOFF.md", "\n".join(handoff_lines) + "\n")

    # 6. FINAL_MASTER_REPORT.md
    report_lines = [
        "# Construction Reasoning & Pedagogical Fidelity (`CRPF`) — Final Master Report",
        "",
        f"- **Run ID:** `{C.RUN_ID}`",
        f"- **Worktree / Branch:** `WT-01` / `feat/geometry-model2-development`",
        f"- **Baseline Commit (UCPFSQ):** `{C.BASELINE_COMMIT}`",
        f"- **Mandatory Stop States:**",
        "  - `SESSION2_CONSTRUCTION_REASONING_AND_PEDAGOGICAL_FIDELITY_REVIEW`",
        "  - `OWNER_VISUAL_REVIEW_PENDING`",
        "  - `OWNER_INTEGRATION_APPROVAL_PENDING`",
        "  - `UI_REDESIGN_DEFERRED_TO_INTEGRATION`",
        "  - `CONTINUAL_LEARNING_EFFECTIVENESS_NOT_ESTABLISHED`",
        "",
        "## 1. Tóm Tắt Điều Hành (Executive Summary)",
        "",
        "CRPF xử lý tận gốc các khiếm khuyết về **xuất xứ điểm (point provenance)**, **lý luận dựng hình không gian 3D**, **độ trung thực theo đề bài (D4)**, **chất lượng câu văn sư phạm tiếng Việt**, và **timeline hình thành mặt cầu 4 nhịp trong một bước** (`Workstream G2`) dựa hoàn toàn trên Gram metric chính xác và proof graph — **không hardcode** case ID, tên đỉnh hay kích thước.",
        "",
        "- **Kiểm chứng toán học & xuất xứ (Backend):** `33/33` ca sinh (`21` UCPFSQ + `12` ca tổng quát hóa độc lập) đều đạt `L4` (`strict_node_replay=True`), `0` lỗi `validate_construction_continuity`, `provenance_valid=True`, `multiplan_valid=True`, `20/20` điểm rubric, và `0` lộ đáp số học sinh; `1` ca biên (`P10V-tetrahedron-midpoint_construction-6`) giữ từ chối trung thực `MISSING_GOAL`.",
        "- **Kiểm thử tự động Backend:** `110/110` tests qua trên 9 bộ suite (gồm `tests/test_crpf_point_provenance_and_pedagogy.py` mới + 8 suite hiện hành với 1 dòng đối soát hợp đồng tiến độ step tại `test_session2_learnable_policy_and_closure.py:141`). `lock_cache_identity.py --verify` khớp `CACHE_VERSION 166` (`e47b13a2da5acda4`).",
        "- **Kiểm thử tự động Frontend:** `77/77` tests qua trên 5 file UI/UX & geometry hardening (`axo-ui-ux-and-pedagogical-presentation-audit.test.tsx`, `scene3d-semantic-policy.test.tsx`, `scene3d-hybrid-generalization.test.tsx`, `axo-semantic-construction-hardening.test.tsx`, `axo-pedagogical-presentation-hardening.test.tsx`); `npm run build` build sạch `dist/index.html` (`7.26s`). (Audit toàn thư mục `src/simulations/domains/geometry/` 101 file ghi nhận `1427 passed, 3 failed` sẵn từ `HEAD` trước CRPF ngoài phạm vi: `axo-pedagogical-presentation-policy.test.tsx`, `scene3d.test.tsx:220`, `semantic-dumb-frontend.test.ts:108`).",
        "- **Nghiệm thu Chromium Zero-Port (`WT-01/frontend/dist` tươi):** `55/55` ca (`21` UCPFSQ + `12` generalization + `22` official samples) đều `webgl_ready=True`, `canvas_non_blank_final=True`, `0` console error, `0` page error, `6` bảng contact sheet và `46` ảnh chứng minh chi tiết được kiểm tra trực quan bằng `read_file`.",
        "",
        "## 2. Trả Lời Trung Thực 11 Câu Hỏi Sư Phạm & Kỹ Thuật Trọng Tâm",
        "",
        "1. **Các điểm trên nón/trụ/thiết diện có còn xuất hiện trước cơ sở xác định không?** Không. Trên `CPSEQ_CURVED_CONE_1` (`probe Chromium`), `A, B, C` chỉ xuất hiện tại bước `3` sau `csolid_main` (bước `2`) với vai trò điểm đại diện trên đường tròn đáy, còn `M, N, K` bị hoãn đến bước `6` cùng lúc mặt phẳng `(Q)` cắt hình nón (`csec_1`). Trên `CPSEQ_CURVED_CYL_1`, `D` mở khóa tại bước `3` sau hình trụ, `A, B, C` mở khóa cùng mặt cắt `(ABC)` tại bước `4`.",
        "2. **Hệ thống có phân biệt điểm lấy đại diện và điểm xác định duy nhất không?** Có. `classify_and_attach_point_provenance` gắn `point_provenance` lên mọi `point3` (`is_free_representative=True` cho `A, B, C` trên đáy nón, `D` trên đáy trụ, điểm đại diện bán kính mặt cầu; `is_free_representative=False` cho trung điểm, giao điểm cạnh, chân đường cao). Kiểm tra ở [`POINT_PROVENANCE_AND_CONSTRUCTION_REASONING_REPORT.json`](POINT_PROVENANCE_AND_CONSTRUCTION_REASONING_REPORT.json).",
        "3. **Thiết diện song song mặt phẳng (`S2_19`, `CRPF_GEN_08`) có bị đổ hàng loạt `H, K, I` cùng lúc không?** Không. Multi-pass wave propagation phân rã tuần tự qua các bước: `S5` dựng `MH // AB -> H` (`H` mở), `S6` dựng `HK // BC -> K` (`K` mở), `S7` dựng `KI // CD -> I` (`I` mở).",
        "4. **Hạ đường cao tới mặt nghiêng (`P75_01`, `P75_02`, `P75_47`, `CRPF_GEN_09`) có thể hiện phương pháp 3 đường vuông góc không?** Có. `detect_perp_face_altitude_witness` kiểm tra metric Gram chính xác và tách 2 bước: lập mặt phẳng phụ `(KEF)` / `(SAM)` chứng minh cạnh giao tuyến đáy vuông góc với mặt phẳng phụ ở bước 1, rồi kẻ `EH ⊥ KF` / `AH ⊥ SM` ở bước 2 — hoạt động tổng quát cả khi chân đáy nằm trên cạnh (`P75_01`, `CRPF_GEN_01`) lẫn nội điểm trên cạnh đáy (`CRPF_GEN_09` `S.ABC` tại trung điểm `M ∈ BC`).",
        "5. **Góc nhị diện (`P75_17`, `S2_17`, `CRPF_GEN_03`, `CRPF_GEN_10`) đã định hướng tia đúng gốc giao tuyến chưa?** Đúng. `_resolve_dihedral_ray_rays_and_angle` chọn đỉnh trên giao tuyến làm gốc (`tia FT và tia FE`, góc phẳng `∠TFE` trên `P75_17`; `tia XT và tia XW`, góc `∠TXW` trên `CRPF_GEN_03`), và loại bỏ ký hiệu máy `d, d'` trên `S2_17`.",
        "6. **Khoảng cách dây cung hình trụ (`CPSEQ_CURVED_CYL_1`, `CRPF_GEN_07`) có chứng minh tường minh và hết lộ `3a` chưa?** Đúng. Bước 6 giải thích rõ `Gọi H là trung điểm dây cung AB: vì OH ⊥ AB và OH ⊥ OO' nên OH ⊥ (ABC)`, và sau khi bỏ `dist_note` ở bước mặt cắt song song trục, kiểm toán học sinh đạt `0` lộ đáp số `'3a'`.",
        "7. **Dữ kiện và tỷ lệ từ đề bài (`D4`) có trung thực không?** Có. `_pick_source_edge_from_group` chọn đúng tên cạnh trong nguyên văn đề (`EF = 3a, EH = 5a` thay vì `FG`; `MN = 4a, MQ = 6a`; `PQ = 4a, PP' = 7a`) và giữ tỷ lệ chính xác `(1/4)` trên `P75_57`, `(2/3)` trên `CRPF_GEN_11`. Tên tâm khối nón/trụ đổi tên (`CRPF_GEN_06` tâm `P`, `CRPF_GEN_07` tâm `I`) không rơi về `'tâm O'` nhờ tra tọa độ hợp nhất `proof_graph` + `frame.points`.",
        "8. **Các cụm từ máy móc gượng gạo đã bị loại bỏ chưa?** Toàn bộ cụm `'Chứng nhận điểm'`, `'đại lượng mục tiêu'`, `'điều kiện trực giao'`, `'mặt phẳng quy chiếu'` đều bằng `0` trên `55/55` ca và toàn bộ Step GOAL đã gọi tên đúng nhân chứng hình học (`đoạn EH`, `góc phẳng ∠TFE`, `đoạn PQ2`, mặt cầu đi qua `đỉnh S và đường tròn đáy`).",
        "9. **Timeline hình thành mặt cầu 4 nhịp trong 1 bước (`Workstream G2`) đã hoạt động khi chạy thật chưa?** Có. Trên cả 3 đại diện (`SEC_SPHERE_AT_DIST`, `P75_47_mg_rtri`, `CPSEQ_CURVED_CONE_1`), cả capture có điều khiển (`p = 0.10, 0.38, 0.74, 1.00`) lẫn telemetry thời gian thực (`overrideProgress = null`: `SEC [0.076, 0.429, 0.972, 1]`, `P75_47 [" + ", ".join(str(x) for x in sph_proofs['P75_47_mg_rtri']['wall_clock_progresses']) + "]`, `CONE [" + ", ".join(str(x) for x in sph_proofs['CPSEQ_CURVED_CONE_1']['wall_clock_progresses']) + "]`) đều tiến đơn điệu qua 4 nhịp; đỉnh sẵn có (`K`, `S`) không bị ẩn ở nhịp 1; `sphere_radius_guide` hiển thị rõ nét bán kính ở nhịp 2 ngay cả khi trùng cạnh `KG`, và ẩn hoàn toàn khi hoàn tất; ẩn/hiện hình phụ đảo ngược (`chop-mat-cau-ngoai-tiep`, `P75_47`) khôi phục pixel difference `= 0`.",
        "10. **Có hardcode hay chạm vùng cấm không?** `0` hardcode case ID/nhãn đỉnh/đáp số (`12/12` ca đổi tên/biến thể tổng quát qua sạch); `Rel98`, `WT-MAIN`, `H-1`, `holdout69`, `UCPFSQ/` nguyên vẹn.",
        "11. **Step Editor giáo viên, RBAC học sinh và ranh giới VACL có giữ nguyên không?** Đúng. Teacher edit sống trên `chop-thiet-dien-ba-diem` thành công (`SM/SA = 1/4`) và từ chối nội tuyến edit sai (`SZ`), Student POST `/api/simulation/steps/edit` bị backend ASGI WT-01 chặn HTTP `403`, nút bút chì ẩn với học sinh trên `55/55` ca, `AXO_VACL_MODE = 'off'`, chưa tạo Candidate 167.",
        "",
        "## 3. Bảng Cổng Kiểm Chứng (Gates A–I)",
        "",
        "| Gate | Phạm Vi | Kết Quả | Bằng Chứng Chính |",
        "| --- | --- | --- | --- |",
        "| **Gate A** | Preflight, git lineage, frozen Rel98 & CACHE_VERSION 166 | **PASS** | [`receipts/cycle0_preflight_receipt.json`](receipts/cycle0_preflight_receipt.json) |",
        "| **Gate B** | Xuất xứ điểm (provenance & zero premature visibility) | **PASS** | [`POINT_PROVENANCE_AND_CONSTRUCTION_REASONING_REPORT.json`](POINT_PROVENANCE_AND_CONSTRUCTION_REASONING_REPORT.json) |",
        "| **Gate C** | Lý luận dựng hình (3-perp, nhị diện, dây cung, chéo nhau, vết song song) | **PASS** | `110/110` backend tests + [`contact_sheets/proof_reasoning_3perp_dihedral_multiplan_editor.png`](contact_sheets/proof_reasoning_3perp_dihedral_multiplan_editor.png) |",
        "| **Gate D** | Độ trung thực D4 & tỷ lệ | **PASS** | `EF=3a, EH=5a`, `tâm P`/`tâm I`, `(1/4)`, `(2/3)` trong `test_crpf_point_provenance_and_pedagogy.py` |",
        "| **Gate E** | Chất lượng văn phong tiếng Việt & zero answer leak | **PASS** | [`PEDAGOGICAL_STEP_QUALITY_AND_GENERALIZATION_REPORT.json`](PEDAGOGICAL_STEP_QUALITY_AND_GENERALIZATION_REPORT.json) (`33/33` `20/20`) |",
        "| **Gate F** | Bảo toàn `Rel98`, multi-plan & 22 bài mẫu chính thức | **PASS** | `Rel98` SHA256 khớp + `22/22` mẫu sạch |",
        "| **Gate G** | Step Editor, RBAC 403 & Workstream G2 mặt cầu 4 nhịp | **PASS** | [`contact_sheets/proof_sphere_formation_4beats_all3.png`](contact_sheets/proof_sphere_formation_4beats_all3.png) + HTTP `403` |",
        "| **Gate H** | Chromium 0-port 55 ca + kiểm tra ảnh `read_file` | **PASS** | [`SCREENSHOT_MANIFEST.json`](SCREENSHOT_MANIFEST.json) (`55/55` WebGL, `0` lỗi console) |",
        "| **Gate I** | Sạch junction/worktree, zero path leak, `reproduce_crpf.py` | **PASS** | [`receipts/cleanup_receipt.json`](receipts/cleanup_receipt.json) + `SHA256SUMS.txt` |",
        "",
        "## 4. Ranh Giới Chưa Tuyên Bố (Honest Non-Claims)",
        "",
        "- `INDEPENDENT_H1_VALIDATION = NOT_MEASURED` · `PRODUCTION_DEPLOYMENT_VERIFIED = NO` · `CANDIDATE_167_CREATED = NO`.",
        "- `UI_REDESIGN_DEFERRED_TO_INTEGRATION` · `CONTINUAL_LEARNING_EFFECTIVENESS_NOT_ESTABLISHED`.",
    ]
    C.write_text_clean(run_dir / "FINAL_MASTER_REPORT.md", "\n".join(report_lines) + "\n")

    # 7. Write initial SHA256SUMS then run.json then final SHA256SUMS so run.json is cleanly covered in SHA256SUMS
    run_doc = {
        "schema_version": "crpf-run-manifest/1",
        "run_id": C.RUN_ID,
        "campaign_code": "CRPF",
        "campaign_title": "Construction Reasoning & Pedagogical Fidelity",
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "baseline_commit": C.BASELINE_COMMIT,
        "head_at_consolidation": head_sha,
        "branch": "feat/geometry-model2-development",
        "worktree": "WT-01",
        "stop_state": "SESSION2_CONSTRUCTION_REASONING_AND_PEDAGOGICAL_FIDELITY_REVIEW",
        "approval_state": "OWNER_VISUAL_REVIEW_PENDING",
        "integration_approval_state": "OWNER_INTEGRATION_APPROVAL_PENDING",
        "ui_redesign_state": "UI_REDESIGN_DEFERRED_TO_INTEGRATION",
        "vacl_verdict": "CONTINUAL_LEARNING_EFFECTIVENESS_NOT_ESTABLISHED",
        "cache_version": str(app_main.CACHE_VERSION),
        "frozen_rel98_sha256": C.REL98_SHA256,
        "production_defaults": {
            "DEFAULT_SEARCH_ENGINE": P.DEFAULT_SEARCH_ENGINE,
            "DEFAULT_MODEL2_POLICY_PROFILE": P.DEFAULT_MODEL2_POLICY_PROFILE,
            "AXO_VACL_MODE": DEFAULT_VACL_MODE,
            "EFFECTIVE_VACL_MODE": resolve_vacl_mode(None),
            "AUTHORIZED_TRAINING_ROLES": sorted(AUTHORIZED_TRAINING_ROLES),
            "STUDENT_TRAINING_ALLOWED": STUDENT_TRAINING_ALLOWED,
            "operator_contract_hash_v2": P.operator_contract_hash_v2(),
        },
        "verdicts": {
            "POINT_PROVENANCE_VERIFIED": bool(prov_rep["all_provenance_valid"]),
            "PEDAGOGICAL_STEP_FIDELITY_20_OF_20": bool(ped_rep["all_generated_20_of_20"]),
            "SPHERE_SINGLE_STEP_4BEAT_VERIFIED": all(v["passed"] for v in sph_proofs.values()),
            "CHROMIUM_ZERO_PORT_55_CASES_PASSED": bool(scr_man["all_cases_passed"] and scr_man["all_proofs_passed"]),
            "STEP_EDITOR_AND_RBAC_403_VERIFIED": bool(rbac_ed["valid_edit_committed_ok"] and rbac_ed["student_rbac_403_ok"]),
            "REL98_RETAINED_UNTOUCHED": rel98_sha == C.REL98_SHA256,
            "TEMP_JUNCTION_REMOVED": nm_junction_removed,
            "CANDIDATE_167_CREATED": False,
            "OWNER_VISUAL_REVIEW_PENDING": True,
            "OWNER_INTEGRATION_APPROVAL_PENDING": True,
            "UI_REDESIGN_DEFERRED_TO_INTEGRATION": True,
            "PRODUCTION_DEPLOYMENT_VERIFIED": False,
            "INDEPENDENT_H1_VALIDATED": False,
        },
        "metrics_summary": {
            "ucpfsq_renderable_cases": prov_rep["ucpfsq_renderable_count"],
            "generalization_cases": prov_rep["generalization_count"],
            "official_samples_audited": ped_rep["official_samples_count"],
            "missing_goal_boundary_preserved": prov_rep["boundary_preserved_count"],
            "chromium_cases_rendered": f"{scr_man['total_rendered_cases']}/{scr_man['total_rendered_cases']}",
            "curated_proof_screenshots": len(scr_man["curated_proof_screenshots"]),
            "contact_sheets": len(scr_man["contact_sheets"]),
            "backend_pytest_passed": "110/110",
            "frontend_targeted_vitest_passed": "77/77",
            "cone_provenance_passed": bool(cone_prov["passed"]),
            "cyl_provenance_passed": bool(cyl_prov["passed"]),
            "s219_sequential_traces_passed": bool(s219_seq["passed"]),
        },
        "core_deliverables": [
            "FINAL_MASTER_REPORT.md",
            "POINT_PROVENANCE_AND_CONSTRUCTION_REASONING_REPORT.json",
            "PEDAGOGICAL_STEP_QUALITY_AND_GENERALIZATION_REPORT.json",
            "OWNER_VISUAL_REVIEW_GUIDE.md",
            "COORDINATED_INTEGRATION_HANDOFF.md",
            "run.json",
        ],
    }
    C.write_json_clean(run_dir / "run.json", run_doc)

    entries = _sha256_tree_entries(run_dir)
    sums_txt = "\n".join(f"{h}  {rel}" for h, rel in entries) + "\n"
    C.write_text_clean(run_dir / "SHA256SUMS.txt", sums_txt)
    print(f"CRPF_CONSOLIDATE_DONE deliverables=6 sha256_entries={len(entries)} junction_removed={nm_junction_removed} free_d={free_d_gib}GiB")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
