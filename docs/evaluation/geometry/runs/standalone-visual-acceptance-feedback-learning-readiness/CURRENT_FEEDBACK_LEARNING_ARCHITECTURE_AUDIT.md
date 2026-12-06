# Current Feedback & Continual Learning Architecture Audit (`SVAF`)

- **Run ID:** `standalone-visual-acceptance-feedback-learning-readiness`
- **Baseline Frozen App Tree:** `38432de48f5cc07d807b57775e4b65928a67c39e` (verified against `fcd900f85f817c17b99a629d345577b142f0bced`)
- **Inventory Tally (22 capabilities):** `IMPLEMENTED_AND_VERIFIED=9`, `PARTIALLY_IMPLEMENTED=5`, `MANUAL_WORKFLOW_ONLY=4`, `NOT_IMPLEMENTED=3`, `IMPLEMENTED_BUT_NOT_VERIFIED=1`

## 1. Key Architectural Finding: Two Separate Worlds

Kiểm toán toàn bộ mã nguồn thực tế (từ giao diện người dùng đến database và script huấn luyện) xác nhận hệ thống hiện tại đang tồn tại **hai thế giới tách rời nhau**:

1. **Thế giới 1 — Runtime Step Editor & Bảng Feedback Văn Bản (`MODEL_NOT_TRAINED`):**
   - Khi Giáo viên sửa một bước dựng hình tiếng Việt qua `InlineConstructionStepEditor` -> `POST /api/simulation/steps/edit`, server (`step_editor.py` + `step_edit_router.py`) phân tích cú pháp tất định, dựng lại đồ thị phụ thuộc, kiểm chứng hình học (`verify_rebuilt_geometry`) và tính liên tục (`validate_construction_continuity`), sau đó lưu `StepEditSessionRecord`, `StepEditRevisionRecord`, và `VerifiedStepFeedbackRecord`.
   - Tuy nhiên, mọi bản ghi phản hồi hợp lệ mặc định bị khóa ở `dataset_eligibility = "INELIGIBLE"` (`user_acceptance_status = "GEOMETRY_VERIFIED"`). Để chuyển thành `TRAINING_ELIGIBLE / ELIGIBLE`, `step_edit_router.py:1110` bắt buộc **Quản trị viên (`admin`) gọi thủ công** `POST /api/simulation/feedback/{id}/approve` với `promote_to_training=True` (Giáo viên bị chặn `403`, Học sinh bị chặn `403` toàn bộ).
   - Phía giao diện đã build (`<MAIN_FRONTEND>/dist`) hoàn toàn **không có consumer** nào gọi `approveVerifiedStepFeedback` hay `GET /api/simulation/feedback/status` (`has_feedback_approve_consumer = false`).
   - Adapter dự đoán ý định bước sửa cục bộ là `UntrainedLocalStepIntentAdapter` với hằng số cứng `MODEL_STATUS = "MODEL_NOT_TRAINED"` (chỉ bọc rule regex baseline `24/24` = `1.0` trên benchmark cố định, chưa có mô hình học máy được huấn luyện từ phản hồi).

2. **Thế giới 2 — Model 2 98D Pairwise Ranking & Retraining Scripts Offline:**
   - Bộ lập kế hoạch `B7b_CPSEQ_Rel98` (`optimized-s2-cpseq-stage-b-progress` + `unified_rel98_consolidated`, `sha256=efc30dde...`) sử dụng mạng tuyến tính 98 chiều (`construction-policy-features/1`) để xếp hạng ứng viên phép dựng.
   - Quy trình huấn luyện (`backend/scripts/construction_policy_pipeline.py`) và smoke lifecycle (`backend/scripts/verified_corrective_lifecycle.py`) chỉ chạy bằng **CLI thủ công offline**. Không có scheduler, không có khóa job đơn, không có bảng Model Registry động (`MODEL2_POLICY_PROFILES` là dict tĩnh trong `policy.py`), không có canary/shadow gate và không có tự động rollback.
   - Thực nghiệm `DRY_RUN` smoke xác nhận bộ huấn luyện offline hoạt động sạch trong thư mục tạm (`initial_loss=0.554492` -> `final_loss=0.000701`, `rollback_v5_ok=True`, `rel98_immutable_verified=True`), **nhưng `VerifiedStepFeedbackRecord` hiện tại không lưu vector 98 chiều hay cặp preference (preferred vs detour) nên không thể trực tiếp nạp vào Model 2.**

## 2. Empirical `B7b_CPSEQ_Rel98` Scene3D Interoperability Finding

- Trong Cycle 2, thử nghiệm gửi trực tiếp Scene3D xuất bởi `B7b_CPSEQ_Rel98` (`presentation_adapter.py`) vào `POST /api/simulation/steps/edit` trên `2/2` bài (`P75_01_dpp_rect_pyr`, `P75_57_deep_ratio_dpl`) đều trả **HTTP 422 `MISSING_DEPENDENCY`** (`"Không thể xác định trung điểm vì chưa xác định được điểm S."`).
- **Nguyên nhân gốc:** `presentation_adapter.py` nhóm các đỉnh khởi tạo vào bước khối ban đầu (`step_0`, sử dụng `created_ids`/`focus_ids`, `origin` khác chuẩn semantic-program), nên bộ dựng đồ thị phụ thuộc của `step_editor.py` không nhận diện được đỉnh `S` là điểm tự do/có sẵn để cho phép sửa bước. Ngược lại, trên các mẫu semantic-program chuẩn (`chop-thiet-dien-ba-diem`, `chop-mat-cau-ngoai-tiep`), Step Editor đạt **`10/10` kịch bản backend + `4/4` bước UI Live**. Do đó, cần một lớp cầu nối lược đồ Scene3D/dependency trước khi học sinh/giáo viên có thể sửa trực tiếp trên mọi kết quả B7b.

## 3. Reconstructed 7-Stage Current Workflow

| Stage | Bước | Hành vi thực tế trong code | Nút thắt đối với VACL |
| :---: | :--- | :--- | :--- |
| 1 | User Edit | Teacher/Admin edits single Vietnamese step in InlineConstructionStepEditor -> POST /api/simulation/steps/edit. Students blocked 403. | No student feedback submission path; no operator/operand structured editor. |
| 2 | Server Verification | execute_step_edit parses step, rebuilds DAG dependencies, verifies exact geometry & continuity, and commits Scene3D or rolls back 422. | Operates on semantic Scene3D schema only; does not emit Model 2 98D state/candidate preference pairs. |
| 3 | Feedback Persistence | Automatically records VerifiedStepFeedbackRecord with GEOMETRY_VERIFIED or REJECTED and dataset_eligibility='INELIGIBLE'. | Requires separate admin step to become ELIGIBLE; mixes Step Parser text schema with Model 2 ranking terminology. |
| 4 | Eligibility / Admin Approval | Manual POST /api/simulation/feedback/{id}/approve with promote_to_training=True (hard-blocked 403 for teachers; Admin required). No UI button wired. | CRITICAL BOTTLENECK: Violates VACL §2.1 rule against mandatory per-feedback admin approval. |
| 5 | Dataset Export | Offline helper export_step_feedback_dataset(db) deduplicates & quarantines conflicts, returning splits JSON while stating MODEL_STATUS='MODEL_NOT_TRAINED'. | Disconnected from backend/scripts/verified_corrective_lifecycle.py (Model 2 98D) and construction_policy_pipeline.py. |
| 6 | Training Trigger | Manual CLI invocation of backend/scripts/construction_policy_pipeline.py only. | NO automatic scheduler, novelty/volume threshold, single-job lock, or crash recovery. |
| 7 | Candidate Evaluation & Promotion | Manual offline eval & manual PR edit to policy.py::MODEL2_POLICY_PROFILES / env vars. | NO automated promotion gate, NO shadow canary, NO runtime registry, NO automatic rollback. |

## 4. Full 22-Capability Reality Inventory

| ID | Năng lực | Trạng thái thực tế | Owner | Ghi chú xác minh |
| :--- | :--- | :--- | :--- | :--- |
| `CAP_01_CONSTRUCTION_PLANNER` | Construction Planner (M0 + DynamicSearch) | `IMPLEMENTED_AND_VERIFIED` | `SS2` | Frozen CPSEQ engine optimized-s2-cpseq-stage-b-progress (W128, O1/O2, CoW) verified via SRFRA & CGVIS. |
| `CAP_02_EXACT_KERNEL` | Exact Kernel (Fraction, Radical, Gram Metric) | `IMPLEMENTED_AND_VERIFIED` | `SHARED_CORE` | Authoritative geometric computation engine; unchanged. |
| `CAP_03_CONSTRUCTION_GRAPH` | Construction Graph (ConstructionProofGraph) | `IMPLEMENTED_AND_VERIFIED` | `SS2` | DAG of exact construction nodes and goal witnesses. |
| `CAP_04_PRESENTATION_GRAPH` | Presentation Graph (PresentationStepGraph + Continuity) | `IMPLEMENTED_AND_VERIFIED` | `SS2` | Maps proof graphs into progressive learner steps and strips protected answers via student-construction-bundle/1. |
| `CAP_05_SCENE3D` | Scene3D Emission & Three.js Renderer | `IMPLEMENTED_AND_VERIFIED` | `SHARED_CORE + FRONTEND` | Renders Scene3D objects, formation steps, auxiliary highlights, camera & orbit controls. |
| `CAP_06_MULTIPLAN_PRESENTATION` | Multi-Plan Bundle & UI Switcher | `PARTIALLY_IMPLEMENTED` | `COORDINATED_INTEGRATION` | Backend produces multiplan bundle cleanly; SimulationWorkspace expects envelope.alternative_plans while backend integration.py emits dynamic_construction.bundle — wiring adapter not yet connected in /api/analyze consumer. |
| `CAP_07_STEP_EDITOR` | Step Editor (Inline Vietnamese Text Edit UI & Parser) | `PARTIALLY_IMPLEMENTED` | `SHARED_CORE + FRONTEND` | Supports inline text edit, run & cancel on non-readout/non-axial steps. Does NOT support structured operator/operand picker, insert step, delete step, reorder step, or multi-step undo stack. |
| `CAP_08_STEP_EXECUTION` | Step Execution & Exact Verification | `IMPLEMENTED_AND_VERIFIED` | `SHARED_CORE` | Closed deterministic execution with verify_rebuilt_geometry and validate_construction_continuity; zero LLM calls. |
| `CAP_09_DEPENDENCY_RECOMPUTATION` | Dependency Graph & Transitive Re-execution | `IMPLEMENTED_AND_VERIFIED` | `SHARED_CORE` | Detects cycles, recomputes transitive consumers, and rolls back atomically if any downstream step fails. |
| `CAP_10_TEACHER_FEEDBACK` | Teacher Feedback Submission & Approval | `PARTIALLY_IMPLEMENTED` | `SHARED_CORE + FRONTEND` | Backend auto-persists VerifiedStepFeedbackRecord on step edit and allows Teacher USER_APPROVED transition, but Teacher gets 403 on promote_to_training=True and NO UI component invokes approveVerifiedStepFeedback. |
| `CAP_11_STUDENT_FEEDBACK` | Student Feedback Submission | `NOT_IMPLEMENTED` | `MAIN + COORDINATED_INTEGRATION` | Fail-closed HTTP 403 for students on /api/simulation/steps/edit and /feedback/*; no separate student feedback endpoint exists. |
| `CAP_12_FEEDBACK_PERSISTENCE` | Feedback & Revision Persistence (SQLAlchemy) | `IMPLEMENTED_AND_VERIFIED` | `SHARED_CORE / MAIN` | Stores StepEditSessionRecord, StepEditRevisionRecord, and VerifiedStepFeedbackRecord. Gap: stores Vietnamese step strings rather than Model 2 98D state/candidate preference pairs. |
| `CAP_13_FEEDBACK_VERIFICATION` | Server-Side Geometric Feedback Verification | `IMPLEMENTED_AND_VERIFIED` | `SHARED_CORE` | Requires passed, valid, exact_arithmetic, continuity.passed, and committed status before GEOMETRY_VERIFIED; blocks approving failed geometry (422). |
| `CAP_14_FEEDBACK_REVIEW` | Feedback Review UI & Status Inspection | `PARTIALLY_IMPLEMENTED` | `MAIN + FRONTEND` | Backend GET /api/simulation/feedback/status exists; zero UI views in AdminWorkspaceView or Workspace call it. |
| `CAP_15_ADMIN_TRAINING_APPROVAL` | Admin Manual Training-Eligibility Approval Gate | `MANUAL_WORKFLOW_ONLY` | `MAIN / SHARED_CORE` | Explicitly requires actor.role == 'admin' per item to flip USER_APPROVED -> TRAINING_ELIGIBLE / ELIGIBLE (conflicts with VACL requirement against per-item admin approval). |
| `CAP_16_TRAINING_DATA_EXPORT` | Training Data Export & Conflict Quarantine | `PARTIALLY_IMPLEMENTED` | `SS2 + SHARED_CORE` | World-1 exports step-text intents (`MODEL_NOT_TRAINED`, no Model 2 98D preference pairs); World-2 offline script validates 13-field Model 2 records + PII/holdout filters without runtime ingestion bridge. |
| `CAP_17_MODEL2_TRAINING` | Model 2 Continual Training Pipeline | `MANUAL_WORKFLOW_ONLY` | `SS2` | Pure-Python Adam listwise softmax trainer works offline via CLI; zero automatic trigger, scheduler, queue, single-job lock, or crash recovery in runtime. |
| `CAP_18_CANDIDATE_EVALUATION` | Model Candidate Automated Evaluation | `MANUAL_WORKFLOW_ONLY` | `SS2` | Offline CLI evaluation exists (`construction_policy_pipeline.py`); zero automated shadow/independent promotion evaluation pipeline. |
| `CAP_19_MODEL_REGISTRY` | Dynamic Model Registry & Lineage Store | `NOT_IMPLEMENTED` | `COORDINATED_INTEGRATION` | Hardcoded dict MODEL2_POLICY_PROFILES in Python source; no mutable versioned registry distinguishing research Rel98 from evolving production checkpoints. |
| `CAP_20_ACTIVE_MODEL_SWITCHING` | Controlled Active Model Switching | `MANUAL_WORKFLOW_ONLY` | `MAIN + SS2` | Controlled solely by process environment variables (AXO_MODEL2_POLICY_PROFILE / PATH / SHA256); requires deploy/restart. |
| `CAP_21_CACHE_IDENTITY` | Route D & Dynamic Construction Cache Identity | `IMPLEMENTED_BUT_NOT_VERIFIED` | `COORDINATED_INTEGRATION` | Hashes Model 2 artifact identity into :dyn:<12hex>, while ROUTE_D_CACHE_POLICY module global and unhashed work_units create subtle drift risks on live pointer swap unless hardened. |
| `CAP_22_MODEL_ROLLBACK` | Automated Production Model Rollback | `NOT_IMPLEMENTED` | `COORDINATED_INTEGRATION` | Only offline smoke script verifies loading previous V5 JSON; zero production health watcher or automatic pointer rollback exists. |
