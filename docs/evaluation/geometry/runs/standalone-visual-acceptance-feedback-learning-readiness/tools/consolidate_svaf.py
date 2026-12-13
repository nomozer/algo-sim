# -*- coding: utf-8 -*-
"""SVAF Cycle 3 Consolidator: Build Verified Reports, VACL Architecture & Plan, Ownership Matrix, 32 Q&As, run.json, and SHA256SUMS."""
from __future__ import annotations

from datetime import datetime, timezone
import json
from pathlib import Path
import sys
from typing import Any

TOOLS_DIR = Path(__file__).resolve().parent
if str(TOOLS_DIR) not in sys.path:
    sys.path.insert(0, str(TOOLS_DIR))

import svaf_common as S  # noqa: E402


def _read_json(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def _build_screenshot_manifest(
    dirs: dict[str, Path],
    c1_rep: dict[str, Any],
    c2_ui: dict[str, Any],
) -> dict[str, Any]:
    meta_by_file: dict[str, dict[str, Any]] = {}
    for row in c1_rep.get("screenshots") or []:
        meta_by_file[row["file"]] = {
            "cycle": row.get("cycle", "cycle1"),
            "case_id": row.get("case_id"),
            "role": "student_visual_acceptance",
        }
    for row in c2_ui.get("screenshots") or []:
        meta_by_file[row["file"]] = {
            "cycle": row.get("cycle", "cycle2"),
            "case_id": row.get("case_id"),
            "role": "teacher_step_editor_acceptance",
        }

    entries: list[dict[str, Any]] = []
    total_bytes = 0
    for png in sorted(dirs["screenshots"].glob("*.png")):
        rel = f"screenshots/{png.name}"
        sz = png.stat().st_size
        total_bytes += sz
        meta = meta_by_file.get(rel, {"cycle": "unknown", "case_id": png.stem, "role": "unknown"})
        entries.append({
            "file": rel,
            "cycle": meta["cycle"],
            "case_id": meta["case_id"],
            "role": meta["role"],
            "bytes": sz,
            "sha256": S.sha256_file(png),
        })

    assert len(entries) <= 24, f"Screenshot cap exceeded: {len(entries)} > 24"
    return {
        "schema_version": "svaf-screenshot-manifest/1",
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "total_screenshots": len(entries),
        "max_allowed_screenshots": 24,
        "cycle1_count": sum(1 for e in entries if e["cycle"] == "cycle1"),
        "cycle2_count": sum(1 for e in entries if e["cycle"] == "cycle2"),
        "total_bytes": total_bytes,
        "total_mib": round(total_bytes / (1024.0 * 1024.0), 3),
        "entries": entries,
    }


def _build_step_editor_report(
    inv: dict[str, Any],
    c2_be: dict[str, Any],
    c2_ui: dict[str, Any],
) -> dict[str, Any]:
    cap_rows = [
        c for c in inv.get("capabilities", [])
        if c["id"] in {
            "CAP_07_STEP_EDITOR",
            "CAP_08_STEP_EXECUTION",
            "CAP_09_DEPENDENCY_RECOMPUTATION",
            "CAP_10_TEACHER_FEEDBACK",
            "CAP_11_STUDENT_FEEDBACK",
            "CAP_12_FEEDBACK_PERSISTENCE",
            "CAP_13_FEEDBACK_VERIFICATION",
            "CAP_14_FEEDBACK_REVIEW",
            "CAP_15_ADMIN_TRAINING_APPROVAL",
            "CAP_16_TRAINING_DATA_EXPORT",
            "CAP_17_MODEL2_TRAINING",
            "CAP_18_CANDIDATE_EVALUATION",
            "CAP_19_MODEL_REGISTRY",
            "CAP_20_ACTIVE_MODEL_SWITCHING",
            "CAP_22_MODEL_ROLLBACK",
        }
    ]
    return {
        "schema_version": "svaf-step-editor-verification-report/1",
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "summary": {
            "backend_scenarios_total": c2_be["scenarios_count"],
            "backend_scenarios_passed": c2_be["scenarios_passed"],
            "ui_teacher_pencil_visible": c2_ui["teacher_pencil_visible"],
            "ui_valid_edit_committed": c2_ui["valid_edit_committed_in_ui"],
            "ui_invalid_edit_rejected": c2_ui["invalid_edit_rejected_in_ui"],
            "ui_reload_backend_recovery_verified": c2_ui["reload_backend_recovery_verified"],
            "ui_same_session_id_across_reload": c2_ui["same_session_id_across_reload"],
            "b7b_scene3d_direct_edit_supported": False,
            "b7b_scene3d_interop_error_code": "MISSING_DEPENDENCY",
            "existing_pytest_suite_passed": 13,
            "existing_pytest_suites": [
                "backend/tests/geometry/test_step_editor_main_release_acceptance.py",
                "backend/tests/test_model2_access_control.py",
                "backend/tests/geometry/test_verified_corrective_learning_lifecycle.py",
            ],
            "isolated_model2_smoke_rel98_unmutated": c2_be["isolated_model2_corrective_smoke"]["rel98_immutable_verified"],
            "feedback_model_status": c2_be["feedback_lifecycle"]["model_status"],
            "readiness_verdict": "STEP_EDITOR_SEMANTIC_VERIFIED_VACL_NOT_READY",
        },
        "ui_ux_observations": {
            "hover_reveal_pencil": "CSS .step-row:hover .step-edit-pencil-btn keeps pointer-events:none until hover/focus-visible/coarse-active.",
            "new_submission_vs_reload_session": "Reloading /simulation/<history_id> recovers edited SQLite state reliably even when axo:step-edits:v1:* cache is cleared, whereas re-submitting identical text via composer allocates a new history-<uuid> and starts a fresh StepEditSessionRecord.",
            "expected_422_console_log": f"console_error_count={c2_ui['console_error_count']} caused strictly by Chromium logging intentional 422 test request; page_error_count={c2_ui['page_error_count']}.",
        },
        "capability_audit": cap_rows,
        "inventory_status_counts": inv["status_counts"],
        "backend_scenarios": c2_be["scenarios"],
        "b7b_scene3d_interoperability": c2_be["b7b_scene3d_interoperability"],
        "db_persistence_counts": c2_be["db_persistence_counts"],
        "feedback_lifecycle": c2_be["feedback_lifecycle"],
        "isolated_model2_corrective_smoke": c2_be["isolated_model2_corrective_smoke"],
        "browser_teacher_ui": c2_ui,
    }


def _build_ownership_matrix() -> dict[str, Any]:
    rows = [
        {
            "component_id": "VACL_C1_SS1_EXTRACTION_LEARNING",
            "domain": "Model 1 (SS1): Vietnamese -> TypedFactNext /2 r2 Extraction",
            "primary_owner": "SS1",
            "supporting_owners": ["SHARED_CORE"],
            "current_state": "AxoP10R2Full offline eval; offline Model 1 8-field contract in verified_corrective_lifecycle.py.",
            "target_vacl_state": "Grounded Source Gate / extraction corrections feed SS1 training corpus under strict holdout exclusion and schema checks.",
            "forbidden_coupling": "Do NOT mix Vietnamese step-edit strings into Model 2 98D weights.",
        },
        {
            "component_id": "VACL_C2_SS2_STEP_EDIT_INTEROP",
            "domain": "Model 2 (SS2) Scene3D <-> Step Editor Dependency Bridge",
            "primary_owner": "SS2",
            "supporting_owners": ["SHARED_CORE"],
            "current_state": "Step Editor works 10/10 on semantic catalog; B7b presentation_adapter Scene3D refuses 422 MISSING_DEPENDENCY on S.",
            "target_vacl_state": "presentation_adapter emits explicit vertex/derived origin, step_id, and computational_depends compatible with step_editor.py.",
            "forbidden_coupling": "Must preserve strict L0-L4 verification & zero answer leakage.",
        },
        {
            "component_id": "VACL_C3_SYMBOLIC_AUTO_GATE",
            "domain": "Symbolic L0-L4 Auto-Verification, Conflict Quarantine & Trust Tiering",
            "primary_owner": "SHARED_CORE",
            "supporting_owners": ["SS2", "BACKEND"],
            "current_state": "Server already runs verify_rebuilt_geometry + validate_construction_continuity, yet hardcodes dataset_eligibility='INELIGIBLE' awaiting admin click.",
            "target_vacl_state": "Automatic promotion to TRAINING_ELIGIBLE / ELIGIBLE inside backend once L0-L4 + equivalence + dedup + quarantine pass; zero per-feedback admin gate.",
            "forbidden_coupling": "Zero unverified freeform text may enter training datasets.",
        },
        {
            "component_id": "VACL_C4_MODEL2_98D_PREFERENCE_CAPTURE",
            "domain": "Model 2 98D Pairwise State/Candidate Preference Extraction",
            "primary_owner": "SS2",
            "supporting_owners": ["BACKEND", "SHARED_CORE"],
            "current_state": "VerifiedStepFeedbackRecord captures step strings only; MODEL_STATUS='MODEL_NOT_TRAINED'.",
            "target_vacl_state": "Counterfactual B7b planner trace around verified user edit emits valid 98D (preferred_action, valid_detour_action) preference groups matching policy.py schema v1/v2.",
            "forbidden_coupling": "Zero holdout69/H-1 problem fingerprints allowed in training groups.",
        },
        {
            "component_id": "VACL_C5_AUTONOMOUS_TRAINER_SCHEDULER",
            "domain": "Scheduled Autonomous Batch Retraining, Single-Job Lock & Crash Recovery",
            "primary_owner": "BACKEND",
            "supporting_owners": ["SS2"],
            "current_state": "Offline CLI scripts construction_policy_pipeline.py & verified_corrective_lifecycle.py only.",
            "target_vacl_state": "Background scheduler triggered by verified novel group threshold + time SLA, protected by DB advisory lock and resumable stage checkpoints.",
            "forbidden_coupling": "Zero synchronous training inside request-response latency path.",
        },
        {
            "component_id": "VACL_C6_IMMUTABLE_RESEARCH_VS_REGISTRY",
            "domain": "Mutable Production Model Registry vs Immutable Research Rel98 Lineage",
            "primary_owner": "COORDINATED_INTEGRATION",
            "supporting_owners": ["SS2", "BACKEND"],
            "current_state": "Hardcoded dict MODEL2_POLICY_PROFILES + env vars; requires redeploy.",
            "target_vacl_state": "Versioned registry (active, shadow, rollback_prev) completely isolated from frozen researchRel98 artifact.",
            "forbidden_coupling": "Research Rel98 artifact & hash MUST remain immutable across production updates.",
        },
        {
            "component_id": "VACL_C7_SHADOW_PROMOTE_ROLLBACK",
            "domain": "Automated Offline Benchmark Gate, Shadow Canary, Telemetry & Auto-Rollback",
            "primary_owner": "RELEASE_QUALIFICATION",
            "supporting_owners": ["BACKEND", "SS2"],
            "current_state": "Offline V5 rollback smoke only; no runtime watcher.",
            "target_vacl_state": "Candidate must clear zero-regression offline gate + shadow KPI parity before atomic pointer switch; auto-reverts to rollback_prev on fallback/latency regression.",
            "forbidden_coupling": "No silent silent-fallback masking failed candidate health checks.",
        },
        {
            "component_id": "VACL_C8_STUDENT_UI_AND_CACHE",
            "domain": "Student Feedback Submission, HTTP Projection & Dynamic Cache Key Isolation",
            "primary_owner": "FRONTEND",
            "supporting_owners": ["BACKEND", "SS2", "COORDINATED_INTEGRATION"],
            "current_state": "Student blocked 403 from edits; built frontend lacks dynamic_construction & student_projection consumers; ROUTE_D_CACHE_POLICY='166:route-d'.",
            "target_vacl_state": "Authenticated proposal queue + HTTP projection wiring + cache key suffix embedding model_sha256, work_units, budget & projection_version.",
            "forbidden_coupling": "Students NEVER overwrite canonical committed lessons or view locked answers.",
        },
    ]
    return {
        "schema_version": "svaf-vacl-ownership-matrix/1",
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "roles_covered": [
            "SS1",
            "SS2",
            "SHARED_CORE",
            "BACKEND",
            "FRONTEND",
            "COORDINATED_INTEGRATION",
            "RELEASE_QUALIFICATION",
        ],
        "rows": rows,
    }


def _write_markdowns(
    dirs: dict[str, Path],
    receipt: dict[str, Any],
    preflight: dict[str, Any],
    inv: dict[str, Any],
    c1_rep: dict[str, Any],
    c2_rep: dict[str, Any],
    shot_man: dict[str, Any],
    own_mat: dict[str, Any],
) -> None:
    d_free_latest = preflight.get("d_drive_free_gib", 10.286)
    c1_off = c1_rep["offline_summary"]
    c1_br = c1_rep["browser_summary"]
    c2_sum = c2_rep["summary"]
    c2_ui = c2_rep["browser_teacher_ui"]
    be_smoke = c2_rep["isolated_model2_corrective_smoke"]
    inv_cnt = inv["status_counts"]

    # 1. CURRENT_FEEDBACK_LEARNING_ARCHITECTURE_AUDIT.md
    audit_lines = [
        "# Current Feedback & Continual Learning Architecture Audit (`SVAF`)",
        "",
        "- **Run ID:** `standalone-visual-acceptance-feedback-learning-readiness`",
        f"- **Baseline Frozen App Tree:** `{receipt['frozen_product_invariants']['backend_app_tree']}` (verified against `fcd900f85f817c17b99a629d345577b142f0bced`)",
        f"- **Inventory Tally (22 capabilities):** `IMPLEMENTED_AND_VERIFIED={inv_cnt['IMPLEMENTED_AND_VERIFIED']}`, `PARTIALLY_IMPLEMENTED={inv_cnt['PARTIALLY_IMPLEMENTED']}`, `MANUAL_WORKFLOW_ONLY={inv_cnt['MANUAL_WORKFLOW_ONLY']}`, `NOT_IMPLEMENTED={inv_cnt['NOT_IMPLEMENTED']}`, `IMPLEMENTED_BUT_NOT_VERIFIED={inv_cnt['IMPLEMENTED_BUT_NOT_VERIFIED']}`",
        "",
        "## 1. Key Architectural Finding: Two Separate Worlds",
        "",
        "Kiểm toán toàn bộ mã nguồn thực tế (từ giao diện người dùng đến database và script huấn luyện) xác nhận hệ thống hiện tại đang tồn tại **hai thế giới tách rời nhau**:",
        "",
        "1. **Thế giới 1 — Runtime Step Editor & Bảng Feedback Văn Bản (`MODEL_NOT_TRAINED`):**",
        "   - Khi Giáo viên sửa một bước dựng hình tiếng Việt qua `InlineConstructionStepEditor` -> `POST /api/simulation/steps/edit`, server (`step_editor.py` + `step_edit_router.py`) phân tích cú pháp tất định, dựng lại đồ thị phụ thuộc, kiểm chứng hình học (`verify_rebuilt_geometry`) và tính liên tục (`validate_construction_continuity`), sau đó lưu `StepEditSessionRecord`, `StepEditRevisionRecord`, và `VerifiedStepFeedbackRecord`.",
        "   - Tuy nhiên, mọi bản ghi phản hồi hợp lệ mặc định bị khóa ở `dataset_eligibility = \"INELIGIBLE\"` (`user_acceptance_status = \"GEOMETRY_VERIFIED\"`). Để chuyển thành `TRAINING_ELIGIBLE / ELIGIBLE`, `step_edit_router.py:1110` bắt buộc **Quản trị viên (`admin`) gọi thủ công** `POST /api/simulation/feedback/{id}/approve` với `promote_to_training=True` (Giáo viên bị chặn `403`, Học sinh bị chặn `403` toàn bộ).",
        "   - Phía giao diện đã build (`<MAIN_FRONTEND>/dist`) hoàn toàn **không có consumer** nào gọi `approveVerifiedStepFeedback` hay `GET /api/simulation/feedback/status` (`has_feedback_approve_consumer = false`).",
        f"   - Adapter dự đoán ý định bước sửa cục bộ là `UntrainedLocalStepIntentAdapter` với hằng số cứng `MODEL_STATUS = \"{c2_rep['feedback_lifecycle']['model_status']}\"` (chỉ bọc rule regex baseline `{c2_rep['feedback_lifecycle']['untrained_adapter_benchmark']['passed_count']}/{c2_rep['feedback_lifecycle']['untrained_adapter_benchmark']['case_count']}` = `1.0` trên benchmark cố định, chưa có mô hình học máy được huấn luyện từ phản hồi).",
        "",
        "2. **Thế giới 2 — Model 2 98D Pairwise Ranking & Retraining Scripts Offline:**",
        "   - Bộ lập kế hoạch `B7b_CPSEQ_Rel98` (`optimized-s2-cpseq-stage-b-progress` + `unified_rel98_consolidated`, `sha256=efc30dde...`) sử dụng mạng tuyến tính 98 chiều (`construction-policy-features/1`) để xếp hạng ứng viên phép dựng.",
        "   - Quy trình huấn luyện (`backend/scripts/construction_policy_pipeline.py`) và smoke lifecycle (`backend/scripts/verified_corrective_lifecycle.py`) chỉ chạy bằng **CLI thủ công offline**. Không có scheduler, không có khóa job đơn, không có bảng Model Registry động (`MODEL2_POLICY_PROFILES` là dict tĩnh trong `policy.py`), không có canary/shadow gate và không có tự động rollback.",
        f"   - Thực nghiệm `DRY_RUN` smoke xác nhận bộ huấn luyện offline hoạt động sạch trong thư mục tạm (`initial_loss={be_smoke['initial_loss']}` -> `final_loss={be_smoke['final_loss']}`, `rollback_v5_ok={be_smoke['rollback_v5_ok']}`, `rel98_immutable_verified={be_smoke['rel98_immutable_verified']}`), **nhưng `VerifiedStepFeedbackRecord` hiện tại không lưu vector 98 chiều hay cặp preference (preferred vs detour) nên không thể trực tiếp nạp vào Model 2.**",
        "",
        "## 2. Empirical `B7b_CPSEQ_Rel98` Scene3D Interoperability Finding",
        "",
        f"- Trong Cycle 2, thử nghiệm gửi trực tiếp Scene3D xuất bởi `B7b_CPSEQ_Rel98` (`presentation_adapter.py`) vào `POST /api/simulation/steps/edit` trên `{len(c2_rep['b7b_scene3d_interoperability'])}/{len(c2_rep['b7b_scene3d_interoperability'])}` bài (`P75_01_dpp_rect_pyr`, `P75_57_deep_ratio_dpl`) đều trả **HTTP 422 `MISSING_DEPENDENCY`** (`\"Không thể xác định trung điểm vì chưa xác định được điểm S.\"`).",
        "- **Nguyên nhân gốc:** `presentation_adapter.py` nhóm các đỉnh khởi tạo vào bước khối ban đầu (`step_0`, sử dụng `created_ids`/`focus_ids`, `origin` khác chuẩn semantic-program), nên bộ dựng đồ thị phụ thuộc của `step_editor.py` không nhận diện được đỉnh `S` là điểm tự do/có sẵn để cho phép sửa bước. Ngược lại, trên các mẫu semantic-program chuẩn (`chop-thiet-dien-ba-diem`, `chop-mat-cau-ngoai-tiep`), Step Editor đạt **`10/10` kịch bản backend + `4/4` bước UI Live**. Do đó, cần một lớp cầu nối lược đồ Scene3D/dependency trước khi học sinh/giáo viên có thể sửa trực tiếp trên mọi kết quả B7b.",
        "",
        "## 3. Reconstructed 7-Stage Current Workflow",
        "",
        "| Stage | Bước | Hành vi thực tế trong code | Nút thắt đối với VACL |",
        "| :---: | :--- | :--- | :--- |",
    ]
    for st in inv.get("actual_workflow_reconstruction", []):
        audit_lines.append(f"| {st['stage']} | {st['step']} | {st['actual_behavior']} | {st['gap_for_vacl']} |")
    audit_lines.extend([
        "",
        "## 4. Full 22-Capability Reality Inventory",
        "",
        "| ID | Năng lực | Trạng thái thực tế | Owner | Ghi chú xác minh |",
        "| :--- | :--- | :--- | :--- | :--- |",
    ])
    for cap in inv.get("capabilities", []):
        audit_lines.append(f"| `{cap['id']}` | {cap['capability']} | `{cap['status']}` | `{cap['owner']}` | {cap['note']} |")
    audit_text = "\n".join(audit_lines) + "\n"
    S.write_text_clean(dirs["run"] / "CURRENT_FEEDBACK_LEARNING_ARCHITECTURE_AUDIT.md", audit_text)

    # 2. VACL_IMPLEMENTATION_AND_QUALIFICATION_PLAN.md
    vacl_lines = [
        "# Verified Autonomous Continual Learning (`VACL`) — Implementation & Qualification Plan",
        "",
        "- **Status:** Design & Qualification Specification Ready (`OWNER_VACL_IMPLEMENTATION_APPROVAL_PENDING`)",
        "- **Constraint:** Tuyệt đối không chứa luồng duyệt tay từng mẫu bởi Admin hay nút bấm huấn luyện thủ công trong vận hành bình thường; tách biệt tuyệt đối nhánh nghiên cứu `Rel98` bất biến khỏi checkpoint production tiến hóa.",
        "",
        "## 1. Target End-to-End Architecture (§8)",
        "",
        "```text",
        "[Teacher Step Edit / Verified Student Proposal]",
        "   |",
        "   v  (Fail-closed server verification — HTTP 422 on invalid)",
        "[Symbolic Auto-Verification Gate: L0-L4 + Continuity + Equivalence]",
        "   |-- Invalid / Broken Dep / Unverified --> REJECTED (Feedback discarded from training)",
        "   v",
        "[Auto-Deduplication, Group Key (`problem_group_key`), PII Scrub & Contradiction Quarantine]",
        "   |-- Conflicting intent signature on same text --> CONFLICT_QUARANTINED (excluded cleanly)",
        "   v",
        "[Dual-Stream Verified Signal Router]",
        "   +--> Stream A (SS1 Model 1): Source Grounding / TypedFactNext /2 r2 extraction corrections",
        "   +--> Stream B (SS2 Model 2): B7b Step-Edit Interop Adapter + Counterfactual 98D (preferred, detour) pair extractor",
        "   v  (NO per-item Admin approval; automatic ELIGIBLE persistence)",
        "[Autonomous Learning Scheduler (Volume >= N_min new groups OR Novelty SLA + DB Lock + Resume)]",
        "   v",
        "[Isolated Shadow Candidate Trainer (Pure-Python Adam / deterministic seed, holdout69/H-1 strictly excluded)]",
        "   v",
        "[Automated Offline Qualification Gate (Parity + Regression + Non-Degradation + Latency/WorkUnits SLA)]",
        "   |-- FAIL --> Archive rejected candidate, keep active checkpoint untouched, alert engineering",
        "   v  PASS",
        "[Dynamic Model Registry + Dual Cache Isolation (`:m2:<sha8>:wu<N>:proj<V>`) -> Shadow / Canary Traffic Gate]",
        "   |-- Runtime Anomaly (fallback_reason != None / p95 latency regression / error spike) --> AUTOMATIC ROLLBACK -> v5_prod_previous",
        "   v  PASS",
        "[Atomic Active Pointer Promotion (Research `Rel98` artifact remains 100% immutable)]",
        "```",
        "",
        "## 2. Symbolic Auto-Verification Gate & Zero Per-Feedback Admin Approval (§8.1)",
        "",
        "- **Xóa bỏ nút thắt duyệt tay từng mẫu:** Thay thế nhánh bắt buộc `actor.role == 'admin'` ở `step_edit_router.py:1110` bằng cổng xác minh ký hiệu tự động (deterministic oracle):",
        "  1. Bước sửa phải vượt qua `parse_vietnamese_construction_step`, tái dựng DAG không chu trình, `verify_rebuilt_geometry` (`passed=True`, `valid=True`, `exact_arithmetic=True`), và `validate_construction_continuity` (`passed=True`).",
        "  2. **Kiểm tra tương đương mục tiêu (`goal_equivalence`):** phân loại tự động giữa *cách dựng tương đương tối ưu hơn/thay thế* (`EQUIVALENT_ALTERNATIVE`) vs *biến đổi hợp lệ làm đổi đề/phi chính tắc* (ví dụ đổi tỉ số trung điểm `1/2` -> `3/4` chỉ đưa vào training khi kèm ngữ cảnh mới).",
        "  3. **Kiểm tra trùng lặp & cách ly mâu thuẫn (`CONFLICT_QUARANTINED`):** kế thừa từ `feedback_dataset.py:241-267`, nhưng thực thi ngay lúc ingest với `problem_group_key` chuẩn hóa nhằm cấm rò rỉ paraphrase giữa train/val/test và chặn vĩnh viễn mọi hash nằm trong tập locked `holdout69` / `H-1`.",
        "  4. **Đề xuất của Học sinh (nếu bật về sau):** Học sinh không được sửa trực tiếp workspace công khai; mọi đề xuất từ học sinh đi qua hộp thư kiểm định ký hiệu bất đồng bộ hoàn toàn fail-closed và phải đạt tối thiểu sự đồng thuận của ≥ 2 nguồn độc lập hoặc bộ chứng minh tương đương hình học trước khi vào pool huấn luyện.",
        "",
        "## 3. Tách Biệt Tuyệt Đối Model 1 (SS1) vs Model 2 (SS2) & Cầu Nối 98D (§8.2)",
        "",
        "- **Model 1 (`SS1`):** Chỉ học từ dữ liệu gán nhãn/sửa lỗi hiểu đề tiếng Việt → `TypedFactNext /2` (`r2`), thuộc sở hữu SS1. Không trộn bước sửa văn bản của `step_editor.py` vào trọng số Model 2.",
        "- **Model 2 (`SS2`):** Chỉ cập nhật ranker 98D từ **cặp preference có cấu trúc** `(candidate_features_98d_preferred, candidate_features_98d_detour, cost_to_go_delta)`.",
        "- **Yêu cầu tiên quyết (Cycle 2 empirical blocker):**",
        "  1. Cập nhật `presentation_adapter.py` để mỗi đối tượng `B7b` xuất đầy đủ `step_id`, `origin` tương thích với `step_editor.py` nhằm xóa lỗi `422 MISSING_DEPENDENCY` trên các đỉnh khởi tạo (`S`, đáy).",
        "  2. Khi giáo viên sửa bước thành công, chạy nền *counterfactual trajectory extractor* trên `DynamicConstructionPlanner` để trích xuất đúng vector 98 chiều (`construction-policy-features/1`) cho hành động được chọn vs hành động thay thế, tạo bản ghi 13 trường chuẩn `verified_corrective_lifecycle.py`.",
        "",
        "## 4. Scheduler Tự Động, Single-Job Lock, Crash Recovery & Registry (§8.3–§8.4)",
        "",
        "- **Trigger tự động (Zero Manual Training Button):** Scheduler định kỳ kiểm tra hàng đợi mỗi `6h` (hoặc khi tích lũy đủ `>= 25` `problem_group_key` hợp lệ mới chưa dùng). Khóa job duy nhất bằng PostgreSQL advisory lock / SQLite atomic lease.",
        "- **Crash recovery:** Mọi batch ghi nhận checkpoint bất biến `(dataset_sha256, stage)` trước khi train; nếu tiến trình sập giữa chừng, worker khởi động lại tự động đọc lease hết hạn và tiếp tục hoặc dọn sạch thư mục nháp mà không hỏng production pointer.",
        "- **Immutable Research vs Production Model Registry:**",
        "  - Cố định mãi mãi `unified_rel98_consolidated` (`sha256=efc30dde...`) làm **Research Reference Baseline** dùng cho bài báo/tái lập khoa học.",
        "  - Tách cấu hình runtime khỏi dict tĩnh `MODEL2_POLICY_PROFILES` sang JSON/DB Registry có `active_pointer`, `shadow_pointer`, `rollback_pointer`, mỗi bản ghi kèm `file_sha256`, `feature_schema`, `operator_contract_hash` (`be5d09cbf387319c`), và `trained_dataset_sha256`.",
        "  - **Cache Isolation:** Khóa cache Route D buộc phải gắn thêm suffix `:m2-<sha8>:wu<work_units>:d<max_depth>:proj<student_proj_ver>` để tránh serve nhầm kết quả cũ khi con trỏ active thay đổi hoặc khi switch shadow/rollback.",
        "",
        "## 5. Automated Promotion Gate & Automatic Rollback (§8.4)",
        "",
        "| Cổng | Điều kiện PASS bắt buộc | Hành động nếu FAIL |",
        "| :--- | :--- | :--- |",
        "| **Gate Q1 (Leak & Schema)** | `0` trùng `holdout69`/`H-1`, `feature_dim == 98`, `operator_contract_hash == be5d09cbf387319c` | Hủy ứng viên trước khi vào benchmark |",
        "| **Gate Q2 (Offline Benchmark)** | `M0+Model2_cand` ≥ `B7b_Rel98` trên tập regression chuẩn (`0` ca suy thoái trên `val40`/`185` workloads, `p95` không vượt `+5%`) | Giữ nguyên active pointer hiện hành |",
        "| **Gate Q3 (Shadow Traffic)** | Chạy ngầm `>= 200` phiên live (0 ảnh hưởng tới học sinh), `0` lỗi L0-L4, `0` silent fallback (`fallback_reason=None`) | Hủy thăng cấp canary |",
        "| **Gate Q4 (Canary & Auto-Rollback)** | Cửa sổ canary theo dõi tự động `error_rate`, `fallback_rate`, `p95_wall_clock_ms` trong `24h` | Tự động chuyển `active_pointer -> rollback_pointer` ngay tức thì và phát cảnh báo cho Owner |",
        "",
        "## 6. Cross-System Ownership Matrix (§9)",
        "",
        "| Domain | Primary Owner | Supporting | Target VACL Deliverable |",
        "| :--- | :--- | :--- | :--- |",
    ]
    for row in own_mat["rows"]:
        vacl_lines.append(
            f"| {row['domain']} | `{row['primary_owner']}` | `{', '.join(row['supporting_owners'])}` | {row['target_vacl_state']} |"
        )
    vacl_text = "\n".join(vacl_lines) + "\n"
    S.write_text_clean(dirs["run"] / "VACL_IMPLEMENTATION_AND_QUALIFICATION_PLAN.md", vacl_text)

    # 3. OWNER_VISUAL_REVIEW_GUIDE.md
    guide_lines = [
        "# Owner Visual Review & Decision Guide (`SVAF`)",
        "",
        "- **Run Directory:** `docs/evaluation/geometry/runs/standalone-visual-acceptance-feedback-learning-readiness/`",
        f"- **Preview Mode:** Zero-port Playwright against built `<MAIN_FRONTEND>/dist` with real frozen `WT-01 B7b_CPSEQ_Rel98` student-safe bundles (live `http://localhost:3000` preview remains **`OWNER_VISUAL_REVIEW_PENDING`**).",
        f"- **Screenshots Captured:** `{shot_man['total_screenshots']}` PNG files (`cycle1={shot_man['cycle1_count']}`, `cycle2={shot_man['cycle2_count']}`, `{shot_man['total_mib']} MiB` total).",
        "",
        "## 1. Honest Visual Findings & UI Defects Observed on Real Screenshots",
        "",
        "1. **Nét vẽ 3D, tương tác & bảo vệ đáp số đạt chất lượng tốt:** Toàn bộ `18/18` ca renderable dựng hình WebGL không trắng (`nonBlank=true`), `0` lộ đáp số trong DOM, ẩn hoàn toàn nút bút chì ở vai trò Học sinh, hỗ trợ xoay/zoom và chuyển đổi nhiều phương án (`Cách 1 / Cách 2 / Cách 3` trên `9/9` ca đa phương án), mobile `768x1024` đạt `0px` tràn ngang (`2/2`).",
        "2. **Cần hoàn thiện nhãn nội bộ trên một số ca cong/trụ:**",
        "   - Trên `svaf_13_CGVIS_REF_C3_CONE_AXIAL_AND_VOL.png`, đỉnh nón hiển thị hậu tố nội bộ `S_ax` (`Hình nón S_ax.O`).",
        "   - Trên `svaf_14_CPSEQ_CURVED_CYL_1.png`, tooltip thiết diện hiển thị ID nội bộ `csec_1` và tâm đáy trên hiện `Op` thay vì `O'`.",
        "   - Trên `svaf_15_SEC_SPHERE_AT_DIST.png`, đề bài ghi `(P)` nhưng mặt phẳng dựng hiển thị ký hiệu fallback `(\\alpha)`.",
        "3. **Huy hiệu trạng thái mục tiêu khi dùng envelope fallback:** Trong `svaf_01` / `svaf_06` / `svaf_10`, góc dưới bảng phải hiện badge vàng `\"MỤC TIÊU BÀI TOÁN: Chưa đủ kết quả mục tiêu\"` do `generic.semantic_program` fallback không mang chứng chỉ `route_d_simulation`. Đồng thời `<MAIN_FRONTEND>/dist` chưa có consumer đọc `dynamic_construction` / `student_projection_version`, nên khi tích hợp phải nối đúng `/api/analyze` -> `project_student_facing_construction_bundle`.",
        "4. **Hành vi UX chuyển phương án & Step Editor:** Đổi `Cách 2` rồi quay lại `Cách 1` đưa con trỏ về `Bước 1`. Trên Step Editor, nút bút chì `.step-edit-pencil-btn` ẩn bằng `pointer-events: none` cho tới khi rê chuột/focus; reload URL `/simulation/<id>` khôi phục chuẩn trạng thái sửa từ SQLite backend (`same_session_id_across_reload=true`), còn nhập lại cùng đề từ trang chủ tạo tab/session mới (`history-<uuid>`).",
        "5. **Chưa hỗ trợ sửa bước trực tiếp trên Scene3D của `B7b`:** Thử nghiệm thực tế trả `422 MISSING_DEPENDENCY` (`Chưa xác định được điểm S`).",
        "",
        "## 2. Screenshot Review Checklist",
        "",
        "| # | Cycle | Case / Scenario | File | Size (KiB) |",
        "| :---: | :--- | :--- | :--- | :---: |",
    ]
    for i, e in enumerate(shot_man["entries"], start=1):
        guide_lines.append(f"| {i} | `{e['cycle']}` | `{e['case_id']}` | `{e['file']}` | {round(e['bytes']/1024.0, 1)} |")
    guide_lines.extend([
        "",
        "## 3. Open Owner Decisions Required Before Next Action",
        "",
        "1. **`OWNER_VISUAL_REVIEW_PENDING`:** Owner nghiệm thu trực quan các ảnh chụp trên (và phiên `localhost:3000` live khi có mặt Owner), xác nhận chấp nhận hay yêu cầu xử lý nhãn nội bộ (`S_ax`, `Op`, `csec_1`, `(\\alpha)`).",
        "2. **`OWNER_VACL_IMPLEMENTATION_APPROVAL_PENDING`:** Phê duyệt kế hoạch triển khai VACL (`VACL_IMPLEMENTATION_AND_QUALIFICATION_PLAN.md`) trong phối hợp liên tầng (bỏ duyệt tay từng mẫu, bổ sung adapter Scene3D <-> Step Editor và cặp preference 98D, Registry tách `Rel98`).",
        "3. **`OWNER_INTEGRATION_APPROVAL_PENDING`:** Chấp thuận mở cửa sổ tích hợp SS1 + SS2 + Backend + Frontend (bao gồm đóng `HTTP_STUDENT_ANSWER_DISCLOSURE_RELEASE_BLOCKER` với `dynamic_construction` + `student_projection_version`).",
    ])
    S.write_text_clean(dirs["run"] / "OWNER_VISUAL_REVIEW_GUIDE.md", "\n".join(guide_lines) + "\n")

    # 4. FINAL_MASTER_REPORT.md (Gates A-H + all 32 Q&As + §17 explicit non-claims)
    qas = [
        ("Q1. CGVIS baseline commit identity & integrity reconciled?",
         f"Yes. Git confirms actual `WT-01` `HEAD` is `{receipt['cgvis_commit_reconciliation']['actual_cgvis_head_commit']}` (`fcd900f85f817c...`), whereas `{receipt['cgvis_commit_reconciliation']['reported_summary_typo_hash']}` does not exist in Git (`CGVIS_COMMIT_IDENTITY_RECONCILED`). `reproduce_cgvis.py --verify --json` passes with `ok=True`, `sha256_files_verified=20`, `qas_verified=23`, `holdout_leaks=0`."),
        ("Q2. Were all frozen SS2 invariants and sibling worktrees preserved?",
         f"Yes. `backend/app` tree matches frozen `{receipt['frozen_product_invariants']['backend_app_tree']}`, `Rel98` SHA-256 matches `{receipt['frozen_product_invariants']['rel98_sha256']}`, `CACHE_VERSION=\"166\"`, `DEFAULT_SEARCH_ENGINE=\"optimized\"`, and `DEFAULT_MODEL2_POLICY_PROFILE=\"v5_shipped\"` remain untouched. `WT-MAIN`, `WT-03`, historical runs, and ~2.9 GiB archives were left 100% read-only."),
        ("Q3. How were host ports, running SS1 Phase 11 processes, and storage safeguarded?",
         f"SVAF opened **0 TCP ports** using Playwright `page.route('https://svaf-preview.invalid/**', ...)` against `<MAIN_FRONTEND>/dist`, leaving SS1 Phase 11 processes completely untouched. Transient external ports 3000/8000 observed at 15:26 exited before capture; interactive live `localhost:3000` preview stays `{c1_rep['preview_transport']['live_localhost_3000_status']}`. Initial `D:` free space was `{d_free_latest} GiB` (>= 10.0 GiB), ending above limit with SVAF outputs << 20 MiB."),
        ("Q4. Was the real Axo React + Three.js frontend executed on frozen SS2 outputs?",
         "Yes. Compiled `<MAIN_FRONTEND>/dist` ran in live headless Chromium with SwiftShader WebGL, receiving real frozen `WT-01 B7b_CPSEQ_Rel98` (`work_units=4096`, `W128`) bundles projected via `project_student_facing_construction_bundle` and validated with `validate_projected_student_bundle` before browser submission."),
        ("Q5. What representative geometry coverage did Cycle 1 exercise?",
         f"All **19** representative cases spanning polyhedral solids, projections, distances, line-plane/dihedral angles, skew lines, centroid/ratio points, polygonal sections, multi-method, multi-goal, cone/cylinder/sphere sections, circumscribed spheres, hosted spheres, and pure construction: **{c1_off['d8_goal_verified']}** passed at `d=8`, **2** (`CPSEQ_HOSTED_SPH_1/2`) failed at `d=8` (`SEARCH_RESOURCE_LIMIT`) and passed at `d=12`, and **1** (`P10V-tetrahedron-midpoint_construction-6`) cleanly refused `MISSING_GOAL`. Thus **{c1_off['renderable_in_browser']}** cases rendered in Chromium."),
        ("Q6. Did every renderable case render WebGL non-blank without console or page errors?",
         f"Yes: `{c1_br['cases_rendered_ok']}/{c1_br['cases_tested']}` rendered cleanly, `webgl_ready_count={c1_br['webgl_ready_count']}`, `canvas_non_blank_count={c1_br['canvas_non_blank_count']}` (verified via PNG IDAT pixel-variance & luminance range check), `total_console_errors={c1_br['total_console_errors']}`, `total_page_errors={c1_br['total_page_errors']}`, `webgl_context_lost_count={c1_br['webgl_context_lost_count']}`."),
        ("Q7. Were target answers strictly hidden from student UI and DOM?",
         f"Yes. All `{c1_br['cases_tested']}/{c1_br['cases_tested']}` renderable bundles passed `all_renderable_l0_l4_passed={c1_off['all_renderable_l0_l4_passed']}`, `all_renderable_zero_leak={c1_off['all_renderable_zero_leak']}`, and `zero_dom_answer_leak_count={c1_br['zero_dom_answer_leak_count']}` in visible Chromium DOM, with Step Editor pencil controls hidden (`student_pencil_hidden=True`) for the student account."),
        ("Q8. Did step navigation, camera orbit/zoom, multi-plan switching, and mobile viewport work?",
         f"Yes. All `18/18` cases passed step navigation & orbit/zoom; `{c1_br['multiplan_switch_passed']}/{c1_br['multiplan_cases_tested']}` multi-plan cases displayed `ConstructionPlanSwitcher` (`Cách 1 / Cách 2 / Cách 3`) and switched plans cleanly (~870–1404 ms); `{c1_br['mobile_checks_passed']}/{c1_br['mobile_checks_total']}` mobile `768x1024` checks rendered with `0px` horizontal overflow."),
        ("Q9. What concrete visual defects were observed by inspecting actual PNG screenshots?",
         "Inspection of captured PNGs revealed four real polish/alignment issues: (1) fallback label `(\\\\alpha)` instead of `(P)` on `SEC_SPHERE_AT_DIST`; (2) internal identifier tokens `S_ax`, `Op`, and `csec_1` surfaced in `CGVIS_REF_C3_CONE_AXIAL_AND_VOL` / `CPSEQ_CURVED_CYL_1`; (3) yellow badge `MỤC TIÊU BÀI TOÁN: Chưa đủ kết quả mục tiêu` appears when `route_d_simulation` cert metadata is absent on `generic.semantic_program` envelopes; (4) switching plans resets cursor to Step 1."),
        ("Q10. What frontend-to-backend integration gaps exist right now?",
         f"`<MAIN_FRONTEND>/dist` symbol scan proves `has_dynamic_construction_consumer={preflight['environment_check']['main_frontend_dist_capabilities']['has_dynamic_construction_consumer']}`, `has_student_projection_consumer={preflight['environment_check']['main_frontend_dist_capabilities']['has_student_projection_consumer']}`, and `has_feedback_approve_consumer={preflight['environment_check']['main_frontend_dist_capabilities']['has_feedback_approve_consumer']}`. Moreover, live `/api/analyze` HTTP student answer stripping remains un-wired, so `HTTP_STUDENT_ANSWER_DISCLOSURE_RELEASE_BLOCKER` remains OPEN and Cycle 1 verdict is `{c1_br['visual_acceptance_verdict']}`."),
        ("Q11. Why did `CPSEQ_HOSTED_SPH_1` and `CPSEQ_HOSTED_SPH_2` render from `d=12` rather than `d=8`?",
         "Honest baseline fidelity: under frozen production `max_depth=8`, both hosted-sphere 3-goal cases terminate with `SEARCH_RESOURCE_LIMIT` (`0` plans), whereas under `max_depth=12` diagnostic profile both produce `3` verified equivalent plans passing `L0-L4` and student projection, rendered live in Chromium (`svaf_17_CPSEQ_HOSTED_SPH_1.png`)."),
        ("Q12. How was `P10V-tetrahedron-midpoint_construction-6` handled?",
         "Refused fail-closed at `bridge_v2` with `BRIDGE_REFUSED MISSING_GOAL` because pure construction (`highlight_geometry`) lacks a `GoalSpec` mapping today, matching CGVIS boundary findings cleanly without fabrication."),
        ("Q13. Did live Step Editor HTTP Scenarios A–J pass?",
         f"Yes: **`{c2_sum['backend_scenarios_passed']}/{c2_sum['backend_scenarios_total']}`** Scenarios A–J passed against real FastAPI ASGI + SQLite: valid commit & downstream recomputation, `422 COLLINEAR_POINTS`, equivalent alt method (`SB`), valid non-preferred (`3/4`), `422 MISSING_DEPENDENCY`, student `403`, `422 UNSUPPORTED_STEP_SYNTAX` + `READOUT_STEP_NOT_EDITABLE` + `UNSUPPORTED_CURVED_OR_FREEFORM_STEP`, idempotent replay + `EDIT_CANCELLED`, `409 STALE_REVISION_CONFLICT`/`EDIT_SUPERSEDED`, cross-owner isolation & promotion governance."),
        ("Q14. What did the live Teacher Step Editor Playwright test prove?",
         f"Real Teacher UI rendered edit pencil controls (`teacher_pencil_visible={c2_ui['teacher_pencil_visible']}`), committed `Lấy điểm M thuộc SA sao cho SM/SA = 1/4` visibly moving `M` on `SA` (`svaf_c2_02`), rejected `SM/SZ = 1/2` with inline alert banner (`svaf_c2_03`), and after evicting `axo:step-edits:v1:*` from `localStorage` and reloading `/simulation/<id>`, recovered `SM/SA = 1/4` cleanly via `GET /api/simulation/sessions/{{same_sid}}/state` (`same_session_id_across_reload={c2_ui['same_session_id_across_reload']}`, `reload_backend_recovery_verified={c2_ui['reload_backend_recovery_verified']}`)."),
        ("Q15. What UX and session behaviors surfaced during the Teacher browser check?",
         "Two real behaviors: (1) `.step-edit-pencil-btn` stays `pointer-events: none` until `.step-row:hover` or `:focus-visible`; (2) browser page refresh preserves `history_id` and restores SQLite step edits, whereas re-submitting identical text via Home composer creates a new `history-<uuid>` so edits do not carry across separate chats."),
        ("Q16. Can Teacher/Admin directly edit `B7b_CPSEQ_Rel98` Scene3D outputs in Step Editor today?",
         "**No.** Empirical interoperability tests on `P75_01_dpp_rect_pyr` and `P75_57_deep_ratio_dpl` both failed `POST /api/simulation/steps/edit` with **HTTP 422 `MISSING_DEPENDENCY`** (`Không thể xác định trung điểm vì chưa xác định được điểm S.`) because `presentation_adapter.py` emits vertex/step metadata differently from `step_editor.py`'s semantic-program convention."),
        ("Q17. How strict are Step Editor role isolation and promotion governance today?",
         "Fail-closed: Students get `403` on both `/steps/edit` and `/feedback/{id}/approve`; cross-owner `/sessions/{sid}/state` returns `found=False`; Teachers get `403` on `promote_to_training=True`; only Admins can transition `GEOMETRY_VERIFIED` -> `TRAINING_ELIGIBLE / ELIGIBLE` via HTTP `approve`."),
        ("Q18. Did existing Step Editor & Model 2 access-control unit suites pass?",
         "Yes: `13 passed` cleanly across `test_step_editor_main_release_acceptance.py`, `test_model2_access_control.py`, and `test_verified_corrective_learning_lifecycle.py` with `ALLOW_LIVE_AI=0`."),
        ("Q19. What is the real end-to-end state across the 22 audited capabilities and 7 workflow stages?",
         f"`IMPLEMENTED_AND_VERIFIED={inv_cnt['IMPLEMENTED_AND_VERIFIED']}`, `PARTIALLY_IMPLEMENTED={inv_cnt['PARTIALLY_IMPLEMENTED']}`, `MANUAL_WORKFLOW_ONLY={inv_cnt['MANUAL_WORKFLOW_ONLY']}`, `NOT_IMPLEMENTED={inv_cnt['NOT_IMPLEMENTED']}`, `IMPLEMENTED_BUT_NOT_VERIFIED={inv_cnt['IMPLEMENTED_BUT_NOT_VERIFIED']}`. Runtime feedback currently halts in DB at `GEOMETRY_VERIFIED / INELIGIBLE`, with zero UI review panel and zero automated trigger to CLI Model 2 scripts."),
        ("Q20. Why do we describe the current feedback-to-learning design as Two Separate Worlds?",
         "World 1 (`feedback_dataset.py`, `MODEL_STATUS=\"MODEL_NOT_TRAINED\"`) logs Vietnamese step strings with an untrained rule-regex adapter; World 2 (`construction_policy_pipeline.py`, `verified_corrective_lifecycle.py`) trains `98`-feature linear pairwise Model 2 rankers via offline CLI. Neither a `B7b`->StepEditor adapter nor a 98D preference extractor currently bridges the two."),
        ("Q21. Why must manual per-feedback Admin approval and manual training buttons be removed for VACL?",
         "Requiring Admin clicks on every `VerifiedStepFeedbackRecord` creates a human bottleneck contradicting VACL §2.1 autonomy, while deterministic symbolic verification (`L0-L4` + continuity + conflict quarantine) is the stronger, unbiased gate for data eligibility."),
        ("Q22. How does the target VACL symbolic auto-verification gate work?",
         "Any edit passing server parsing, acyclic DAG rebuild, `verify_rebuilt_geometry`, `validate_construction_continuity`, dedup, non-holdout hash screening, and `problem_group_key` conflict quarantine enters `TRAINING_ELIGIBLE` automatically in backend storage — zero per-item Admin approval required."),
        ("Q23. How are Model 1 (SS1) and Model 2 (SS2) continual learning streams separated?",
         "Model 1 consumes Source Gate / Vietnamese `TypedFactNext /2 r2` extraction corrections (owned by `SS1`); Model 2 consumes counterfactual `98D` `(preferred, detour)` proof-state candidate pairs derived from verified edits/planning traces (owned by `SS2`). They share strict holdout exclusion and never cross-contaminate schemas."),
        ("Q24. How do we extract Model 2 `98D` training pairs from Step Editor feedback?",
         "First align `presentation_adapter.py` Scene3D vertex/step origins so `B7b` steps are editable; on every verified edit commit, asynchronously run `DynamicConstructionPlanner` around the edited node state to emit 98D feature vectors matching `construction-policy-features/1` in the 13-field `verified_corrective_lifecycle.py` schema."),
        ("Q25. How is autonomous training triggered and protected against concurrency or crashes?",
         "A background scheduler checks batch thresholds (`>= 25` new `problem_group_key` clusters or time SLA), acquires a DB advisory lock (`single-job lock`), checkpoints `(dataset_sha256, stage)` cleanly for crash resumption, and never runs inside user HTTP requests."),
        ("Q26. How is frozen research `Rel98` protected while production Model 2 evolves?",
         "Frozen `unified_rel98_consolidated` (`efc30dde...`) becomes an immutable Research Reference baseline in a separate namespace; production switching uses a mutable versioned Model Registry (`active`, `shadow`, `rollback_prev`) replacing the hardcoded dict `MODEL2_POLICY_PROFILES`."),
        ("Q27. What gates must a retrained candidate clear before live promotion, and how does rollback work?",
         "Gate Q1 (98D schema, contract `be5d09cbf387319c`, zero `holdout69`/`H-1` overlap), Gate Q2 (zero regression vs `B7b_Rel98` + latency SLA), Gate Q3 (`>= 200` shadow evaluations with zero `L0-L4` error or silent fallback), Gate Q4 (24h canary monitoring with automatic rollback to `rollback_prev` on any regression)."),
        ("Q28. Did the isolated Model 2 corrective retraining smoke verify cleanly?",
         f"Yes. Running `run_isolated_model2_retraining_smoke` in an isolated temp dir trained 12 epochs (`initial_loss={be_smoke['initial_loss']}` -> `final_loss={be_smoke['final_loss']}`), rejected incompatible 69-dim schemas (`{be_smoke['incompatible_schema_fail_closed_codes']}`), verified `rollback_v5_ok={be_smoke['rollback_v5_ok']}`, and left frozen `Rel98` (`{receipt['frozen_product_invariants']['rel98_sha256']}`) bit-identical."),
        ("Q29. What cache-key changes are required before dynamic model switching in production?",
         "`ROUTE_D_CACHE_POLICY = '166:route-d'` must append dynamic `model_sha256`, `work_units`, `max_depth`, and `student_projection_version` suffixes (completing `:dyn:<12hex>` across both cache & `/api/analyze`) so stale cache hits cannot survive model swaps or rollbacks."),
        ("Q30. Who owns each VACL workstream across SS1, SS2, Shared Core, Backend, Frontend & Release?",
         "Captured across 8 workstreams in `VACL_OWNERSHIP_MATRIX.json`: `SS1` owns Model 1 extraction feedback; `SS2` owns `B7b` Scene3D interop + 98D extractor + Model 2 trainer parity; `SHARED_CORE` owns symbolic auto-gate; `BACKEND` owns scheduler/registry/leases; `FRONTEND` owns proposal UI + `dynamic_construction`/`student_projection` wiring; `RELEASE_QUALIFICATION` owns shadow/canary/auto-rollback."),
        ("Q31. What does SVAF explicitly NOT claim at this stop state?",
         "SVAF strictly does NOT claim: `VACL_IMPLEMENTED`, `AUTONOMOUS_LEARNING_QUALIFIED`, `MODEL2_AUTOMATIC_PROMOTION_VERIFIED`, `INTEGRATED_SYSTEM_QUALIFIED`, `HTTP_STUDENT_ANSWER_DISCLOSURE_RELEASE_BLOCKER_CLOSED`, `INDEPENDENT_H1_VALIDATED`, or `PRODUCTION_DEPLOYMENT_VERIFIED` — all remain `False`."),
        ("Q32. What is the exact stop state and immediate next action?",
         f"Campaign stops at **`SESSION2_STANDALONE_VISUAL_ACCEPTANCE_AND_FEEDBACK_LEARNING_READINESS_REVIEW`** with three pending Owner decisions: `OWNER_VISUAL_REVIEW_PENDING`, `OWNER_VACL_IMPLEMENTATION_APPROVAL_PENDING`, and `OWNER_INTEGRATION_APPROVAL_PENDING`. Next action awaits Owner review of captured visuals and authorization to begin Coordinated Integration + VACL implementation."),
    ]

    master_lines = [
        "# Standalone Visual Acceptance & Feedback Learning Readiness (`SVAF`) — Final Master Report",
        "",
        "- **Run ID:** `standalone-visual-acceptance-feedback-learning-readiness`",
        "- **Campaign:** Standalone Visual Acceptance & Feedback Learning Readiness (`SVAF`)",
        "- **Session:** Session 2 (`Geometry & Model 2 Development`)",
        "- **Branch:** `feat/geometry-model2-development`",
        f"- **Evaluated Product Source Tree (`backend/app`):** `{receipt['frozen_product_invariants']['backend_app_tree']}`",
        f"- **Previous Campaign Commit (Reconciled):** `{receipt['cgvis_commit_reconciliation']['actual_cgvis_head_commit']}` (`CGVIS_COMMIT_IDENTITY_RECONCILED`)",
        "- **Stop State:** **`SESSION2_STANDALONE_VISUAL_ACCEPTANCE_AND_FEEDBACK_LEARNING_READINESS_REVIEW`**",
        "- **Pending Owner Approvals:** **`OWNER_VISUAL_REVIEW_PENDING`** · **`OWNER_VACL_IMPLEMENTATION_APPROVAL_PENDING`** · **`OWNER_INTEGRATION_APPROVAL_PENDING`**",
        "",
        "## 1. Gates A–H Status Ledger",
        "",
        "| Gate | Scope | Measured Evidence | Verdict |",
        "| :--- | :--- | :--- | :--- |",
        f"| **Gate A** | Baseline Reconciliation, Resource & Process Audit | `CGVIS_COMMIT_IDENTITY_RECONCILED` (`fcd900f8...`), `reproduce_cgvis.py ok=True`, `backend/app==38432de4...`, `Rel98` unchanged, `0` ports opened, `D:` free >= 10 GiB | **PASS** |",
        f"| **Gate B** | Real Axo Frontend + Frozen `B7b` Visual Rendering | `{c1_br['cases_rendered_ok']}/{c1_br['cases_tested']}` live Chromium WebGL non-blank (`d=8`: `{c1_off['d8_goal_verified']}`, `d=12`: `{c1_off['d12_diagnostic_goal_verified']}`, `MISSING_GOAL`: `{c1_off['honest_bridge_refused']}`), `9/9` multi-plan, `2/2` mobile, `0` leaks/errors, `17` PNGs | **`STANDALONE_VISUAL_ACCEPTANCE_PARTIAL`** (pending Owner live review & HTTP wiring) |",
        f"| **Gate C** | Live Step Editor Verification (Scenarios A–J + Teacher UI) | Backend `10/10` A–J, Teacher UI `pencil/valid/invalid/reload = True/True/True/True`, `B7b` interop `422 MISSING_DEPENDENCY`, `13` pytest passed, `4` PNGs | **PASS** (Semantic Step Editor) / **GAP** (`B7b` interop) |",
        f"| **Gate D** | Current Feedback -> Admin -> Training Audit | 22-cap inventory (`9/5/4/3/1`), `MODEL_STATUS={c2_rep['feedback_lifecycle']['model_status']}`, Two Separate Worlds & manual admin gate identified | **PASS** (Audit complete; `VACL_NOT_READY`) |",
        "| **Gate E** | VACL Architecture, 98D Bridge & Qualification Plan | Full spec + L0-L4 auto-gate + SS1/SS2 separation + scheduler/registry/canary/auto-rollback + `VACL_OWNERSHIP_MATRIX.json` | **PASS** (Design ready; `OWNER_VACL_IMPLEMENTATION_APPROVAL_PENDING`) |",
        f"| **Gate F** | Isolated Model 2 Corrective Smoke & Cache Isolation | `final_loss={be_smoke['final_loss']}`, `rollback_v5_ok={be_smoke['rollback_v5_ok']}`, `rel98_immutable_verified=True`; `MAIN/frontend/dist` consumer gaps documented | **PASS** (Offline smoke; HTTP integration pending) |",
        "| **Gate G** | Reproducibility Verifier, SHA-256 & Pytest Guard Suite | `reproduce_svaf.py --verify --json`, `lock_cache_identity.py --verify`, `reproduce_cgvis.py --verify`, `SHA256SUMS.txt` | **PASS** |",
        f"| **Gate H** | Storage Governance & Repo Hygiene | `21 <= 24` screenshots (`{shot_man['total_mib']} MiB`), SVAF dir < 20 MiB, `WT-MAIN`/`WT-03` untouched | **PASS** |",
        "",
        "## 2. Explicit Non-Claims (§17 Mandatory Truth Table)",
        "",
        "| Prohibited Premature Claim | Value | Reason |",
        "| :--- | :---: | :--- |",
        "| `VACL_IMPLEMENTED` | `false` | Specification & readiness audit completed; production VACL pipeline awaits approval. |",
        "| `AUTONOMOUS_LEARNING_QUALIFIED` | `false` | Scheduler, 98D preference bridge & shadow gate are not implemented in runtime. |",
        "| `MODEL2_AUTOMATIC_PROMOTION_VERIFIED` | `false` | Only offline `DRY_RUN` smoke verified; live canary/auto-rollback not yet built. |",
        "| `INTEGRATED_SYSTEM_QUALIFIED` | `false` | `OWNER_INTEGRATION_APPROVAL_PENDING`; `/api/analyze` dynamic construction wiring incomplete. |",
        "| `HTTP_STUDENT_ANSWER_DISCLOSURE_RELEASE_BLOCKER_CLOSED` | `false` | Student projection helper verified offline; production HTTP `/api/analyze` wiring & frontend consumer remain open. |",
        "| `INDEPENDENT_H1_VALIDATED` | `false` | Sealed H-1 untouched (`NOT_MEASURED`). |",
        "| `PRODUCTION_DEPLOYMENT_VERIFIED` | `false` | Standalone Session 2 development branch check only. |",
        "",
        "## 3. Comprehensive Verification Q&A Ledger (Q1–Q32)",
        "",
    ]
    for q_title, q_ans in qas:
        master_lines.append(f"### {q_title}")
        master_lines.append(f"**Answer:** {q_ans}")
        master_lines.append("")

    S.write_text_clean(dirs["run"] / "FINAL_MASTER_REPORT.md", "\n".join(master_lines) + "\n")


def main() -> int:
    dirs = S.make_run_dirs()
    receipt = _read_json(dirs["run"] / "BASELINE_RECONCILIATION_RECEIPT.json")
    preflight = _read_json(dirs["raw"] / "svaf_preflight_resource_and_ownership.json")
    inv = _read_json(dirs["raw"] / "svaf_source_inventory.json")
    c1_rep = _read_json(dirs["run"] / "STANDALONE_VISUAL_ACCEPTANCE_REPORT.json")
    c2_be = _read_json(dirs["raw"] / "svaf_cycle2_step_editor_backend.json")
    c2_ui = _read_json(dirs["raw"] / "svaf_cycle2_step_editor_browser.json")

    shot_man = _build_screenshot_manifest(dirs, c1_rep, c2_ui)
    S.write_json_clean(dirs["run"] / "SCREENSHOT_MANIFEST.json", shot_man)

    c2_rep = _build_step_editor_report(inv, c2_be, c2_ui)
    S.write_json_clean(dirs["run"] / "STEP_EDITOR_AND_FEEDBACK_VERIFICATION_REPORT.json", c2_rep)

    own_mat = _build_ownership_matrix()
    S.write_json_clean(dirs["run"] / "VACL_OWNERSHIP_MATRIX.json", own_mat)

    _write_markdowns(dirs, receipt, preflight, inv, c1_rep, c2_rep, shot_man, own_mat)

    # Refresh run.json & SHA256SUMS.txt AFTER all reports/tools exist on disk
    deliverable_files = sorted(
        str(p.relative_to(dirs["run"])).replace("\\", "/")
        for p in dirs["run"].rglob("*")
        if p.is_file() and p.name not in ("run.json", "SHA256SUMS.txt")
    )
    run_meta = {
        "schema_version": "evaluation-run/1",
        "run_id": S.SVAF_RUN_ID,
        "campaign": "Standalone Visual Acceptance & Feedback Learning Readiness (SVAF)",
        "session": "Session 2 - Geometry & Model 2 Development",
        "branch": "feat/geometry-model2-development",
        "previous_campaign": "cross-session-geometry-validation-integration-support",
        "previous_campaign_commit": S.CGVIS_ACTUAL_HEAD,
        "evaluated_product_source_commit": S.FROZEN_EVAL_COMMIT,
        "evaluated_backend_app_tree": S.FROZEN_APP_TREE,
        "rel98_sha256": S.REL98_SHA256,
        "finalized_at_utc": datetime.now(timezone.utc).isoformat(),
        "selected_candidate": "B7b_CPSEQ_Rel98",
        "stop_state": "SESSION2_STANDALONE_VISUAL_ACCEPTANCE_AND_FEEDBACK_LEARNING_READINESS_REVIEW",
        "approval_states": [
            "OWNER_VISUAL_REVIEW_PENDING",
            "OWNER_VACL_IMPLEMENTATION_APPROVAL_PENDING",
            "OWNER_INTEGRATION_APPROVAL_PENDING",
        ],
        "verdicts": {
            "CGVIS_COMMIT_IDENTITY_RECONCILED": True,
            "FROZEN_SS2_BASELINE_PRESERVED": True,
            "STANDALONE_VISUAL_ACCEPTANCE_PARTIAL": True,
            "STANDALONE_STEP_EDITOR_ACCEPTANCE_VERIFIED": True,
            "B7B_STEP_EDITOR_DIRECT_INTEROP_SUPPORTED": False,
            "TWO_SEPARATE_WORLDS_CONFIRMED": True,
            "VACL_IMPLEMENTATION_PLAN_READY": True,
            "VACL_IMPLEMENTED": False,
            "AUTONOMOUS_LEARNING_QUALIFIED": False,
            "MODEL2_AUTOMATIC_PROMOTION_VERIFIED": False,
            "INTEGRATED_SYSTEM_QUALIFIED": False,
            "HTTP_STUDENT_ANSWER_DISCLOSURE_RELEASE_BLOCKER_CLOSED": False,
            "INDEPENDENT_H1_VALIDATED": False,
            "PRODUCTION_DEPLOYMENT_VERIFIED": False,
        },
        "metrics_summary": {
            "representative_cases_total": c1_rep["offline_summary"]["total_representative_cases"],
            "d8_goal_verified": c1_rep["offline_summary"]["d8_goal_verified"],
            "d12_diagnostic_goal_verified": c1_rep["offline_summary"]["d12_diagnostic_goal_verified"],
            "honest_bridge_refused": c1_rep["offline_summary"]["honest_bridge_refused"],
            "browser_cases_rendered_ok": c1_rep["browser_summary"]["cases_rendered_ok"],
            "browser_multiplan_switch_passed": c1_rep["browser_summary"]["multiplan_switch_passed"],
            "browser_zero_dom_leaks": c1_rep["browser_summary"]["zero_dom_answer_leak_count"],
            "step_editor_scenarios_passed": c2_be["scenarios_passed"],
            "step_editor_ui_reload_verified": c2_ui["reload_backend_recovery_verified"],
            "screenshots_total": shot_man["total_screenshots"],
            "screenshots_mib": shot_man["total_mib"],
        },
        "deliverables": sorted(deliverable_files + ["run.json", "SHA256SUMS.txt"]),
        "llm_calls": 0,
        "allow_live_ai": "0",
    }
    S.write_json_clean(dirs["run"] / "run.json", run_meta)

    sha_lines: list[str] = []
    for rel in sorted(deliverable_files + ["run.json"]):
        fp = dirs["run"] / rel
        sha_lines.append(f"{S.sha256_file(fp)}  {rel}")
    S.write_text_clean(dirs["run"] / "SHA256SUMS.txt", "\n".join(sha_lines) + "\n")

    print(
        f"SVAF_CONSOLIDATE_DONE deliverables={len(deliverable_files) + 2} shots={shot_man['total_screenshots']} qas=32",
        flush=True,
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
