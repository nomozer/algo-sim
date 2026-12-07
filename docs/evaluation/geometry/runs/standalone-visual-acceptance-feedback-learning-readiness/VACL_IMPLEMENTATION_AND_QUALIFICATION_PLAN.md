# Verified Autonomous Continual Learning (`VACL`) — Implementation & Qualification Plan

- **Status:** Design & Qualification Specification Ready (`OWNER_VACL_IMPLEMENTATION_APPROVAL_PENDING`)
- **Constraint:** Tuyệt đối không chứa luồng duyệt tay từng mẫu bởi Admin hay nút bấm huấn luyện thủ công trong vận hành bình thường; tách biệt tuyệt đối nhánh nghiên cứu `Rel98` bất biến khỏi checkpoint production tiến hóa.

## 1. Target End-to-End Architecture (§8)

```text
[Teacher Step Edit / Verified Student Proposal]
   |
   v  (Fail-closed server verification — HTTP 422 on invalid)
[Symbolic Auto-Verification Gate: L0-L4 + Continuity + Equivalence]
   |-- Invalid / Broken Dep / Unverified --> REJECTED (Feedback discarded from training)
   v
[Auto-Deduplication, Group Key (`problem_group_key`), PII Scrub & Contradiction Quarantine]
   |-- Conflicting intent signature on same text --> CONFLICT_QUARANTINED (excluded cleanly)
   v
[Dual-Stream Verified Signal Router]
   +--> Stream A (SS1 Model 1): Source Grounding / TypedFactNext /2 r2 extraction corrections
   +--> Stream B (SS2 Model 2): B7b Step-Edit Interop Adapter + Counterfactual 98D (preferred, detour) pair extractor
   v  (NO per-item Admin approval; automatic ELIGIBLE persistence)
[Autonomous Learning Scheduler (Volume >= N_min new groups OR Novelty SLA + DB Lock + Resume)]
   v
[Isolated Shadow Candidate Trainer (Pure-Python Adam / deterministic seed, holdout69/H-1 strictly excluded)]
   v
[Automated Offline Qualification Gate (Parity + Regression + Non-Degradation + Latency/WorkUnits SLA)]
   |-- FAIL --> Archive rejected candidate, keep active checkpoint untouched, alert engineering
   v  PASS
[Dynamic Model Registry + Dual Cache Isolation (`:m2:<sha8>:wu<N>:proj<V>`) -> Shadow / Canary Traffic Gate]
   |-- Runtime Anomaly (fallback_reason != None / p95 latency regression / error spike) --> AUTOMATIC ROLLBACK -> v5_prod_previous
   v  PASS
[Atomic Active Pointer Promotion (Research `Rel98` artifact remains 100% immutable)]
```

## 2. Symbolic Auto-Verification Gate & Zero Per-Feedback Admin Approval (§8.1)

- **Xóa bỏ nút thắt duyệt tay từng mẫu:** Thay thế nhánh bắt buộc `actor.role == 'admin'` ở `step_edit_router.py:1110` bằng cổng xác minh ký hiệu tự động (deterministic oracle):
  1. Bước sửa phải vượt qua `parse_vietnamese_construction_step`, tái dựng DAG không chu trình, `verify_rebuilt_geometry` (`passed=True`, `valid=True`, `exact_arithmetic=True`), và `validate_construction_continuity` (`passed=True`).
  2. **Kiểm tra tương đương mục tiêu (`goal_equivalence`):** phân loại tự động giữa *cách dựng tương đương tối ưu hơn/thay thế* (`EQUIVALENT_ALTERNATIVE`) vs *biến đổi hợp lệ làm đổi đề/phi chính tắc* (ví dụ đổi tỉ số trung điểm `1/2` -> `3/4` chỉ đưa vào training khi kèm ngữ cảnh mới).
  3. **Kiểm tra trùng lặp & cách ly mâu thuẫn (`CONFLICT_QUARANTINED`):** kế thừa từ `feedback_dataset.py:241-267`, nhưng thực thi ngay lúc ingest với `problem_group_key` chuẩn hóa nhằm cấm rò rỉ paraphrase giữa train/val/test và chặn vĩnh viễn mọi hash nằm trong tập locked `holdout69` / `H-1`.
  4. **Đề xuất của Học sinh (nếu bật về sau):** Học sinh không được sửa trực tiếp workspace công khai; mọi đề xuất từ học sinh đi qua hộp thư kiểm định ký hiệu bất đồng bộ hoàn toàn fail-closed và phải đạt tối thiểu sự đồng thuận của ≥ 2 nguồn độc lập hoặc bộ chứng minh tương đương hình học trước khi vào pool huấn luyện.

## 3. Tách Biệt Tuyệt Đối Model 1 (SS1) vs Model 2 (SS2) & Cầu Nối 98D (§8.2)

- **Model 1 (`SS1`):** Chỉ học từ dữ liệu gán nhãn/sửa lỗi hiểu đề tiếng Việt → `TypedFactNext /2` (`r2`), thuộc sở hữu SS1. Không trộn bước sửa văn bản của `step_editor.py` vào trọng số Model 2.
- **Model 2 (`SS2`):** Chỉ cập nhật ranker 98D từ **cặp preference có cấu trúc** `(candidate_features_98d_preferred, candidate_features_98d_detour, cost_to_go_delta)`.
- **Yêu cầu tiên quyết (Cycle 2 empirical blocker):**
  1. Cập nhật `presentation_adapter.py` để mỗi đối tượng `B7b` xuất đầy đủ `step_id`, `origin` tương thích với `step_editor.py` nhằm xóa lỗi `422 MISSING_DEPENDENCY` trên các đỉnh khởi tạo (`S`, đáy).
  2. Khi giáo viên sửa bước thành công, chạy nền *counterfactual trajectory extractor* trên `DynamicConstructionPlanner` để trích xuất đúng vector 98 chiều (`construction-policy-features/1`) cho hành động được chọn vs hành động thay thế, tạo bản ghi 13 trường chuẩn `verified_corrective_lifecycle.py`.

## 4. Scheduler Tự Động, Single-Job Lock, Crash Recovery & Registry (§8.3–§8.4)

- **Trigger tự động (Zero Manual Training Button):** Scheduler định kỳ kiểm tra hàng đợi mỗi `6h` (hoặc khi tích lũy đủ `>= 25` `problem_group_key` hợp lệ mới chưa dùng). Khóa job duy nhất bằng PostgreSQL advisory lock / SQLite atomic lease.
- **Crash recovery:** Mọi batch ghi nhận checkpoint bất biến `(dataset_sha256, stage)` trước khi train; nếu tiến trình sập giữa chừng, worker khởi động lại tự động đọc lease hết hạn và tiếp tục hoặc dọn sạch thư mục nháp mà không hỏng production pointer.
- **Immutable Research vs Production Model Registry:**
  - Cố định mãi mãi `unified_rel98_consolidated` (`sha256=efc30dde...`) làm **Research Reference Baseline** dùng cho bài báo/tái lập khoa học.
  - Tách cấu hình runtime khỏi dict tĩnh `MODEL2_POLICY_PROFILES` sang JSON/DB Registry có `active_pointer`, `shadow_pointer`, `rollback_pointer`, mỗi bản ghi kèm `file_sha256`, `feature_schema`, `operator_contract_hash` (`be5d09cbf387319c`), và `trained_dataset_sha256`.
  - **Cache Isolation:** Khóa cache Route D buộc phải gắn thêm suffix `:m2-<sha8>:wu<work_units>:d<max_depth>:proj<student_proj_ver>` để tránh serve nhầm kết quả cũ khi con trỏ active thay đổi hoặc khi switch shadow/rollback.

## 5. Automated Promotion Gate & Automatic Rollback (§8.4)

| Cổng | Điều kiện PASS bắt buộc | Hành động nếu FAIL |
| :--- | :--- | :--- |
| **Gate Q1 (Leak & Schema)** | `0` trùng `holdout69`/`H-1`, `feature_dim == 98`, `operator_contract_hash == be5d09cbf387319c` | Hủy ứng viên trước khi vào benchmark |
| **Gate Q2 (Offline Benchmark)** | `M0+Model2_cand` ≥ `B7b_Rel98` trên tập regression chuẩn (`0` ca suy thoái trên `val40`/`185` workloads, `p95` không vượt `+5%`) | Giữ nguyên active pointer hiện hành |
| **Gate Q3 (Shadow Traffic)** | Chạy ngầm `>= 200` phiên live (0 ảnh hưởng tới học sinh), `0` lỗi L0-L4, `0` silent fallback (`fallback_reason=None`) | Hủy thăng cấp canary |
| **Gate Q4 (Canary & Auto-Rollback)** | Cửa sổ canary theo dõi tự động `error_rate`, `fallback_rate`, `p95_wall_clock_ms` trong `24h` | Tự động chuyển `active_pointer -> rollback_pointer` ngay tức thì và phát cảnh báo cho Owner |

## 6. Cross-System Ownership Matrix (§9)

| Domain | Primary Owner | Supporting | Target VACL Deliverable |
| :--- | :--- | :--- | :--- |
| Model 1 (SS1): Vietnamese -> TypedFactNext /2 r2 Extraction | `SS1` | `SHARED_CORE` | Grounded Source Gate / extraction corrections feed SS1 training corpus under strict holdout exclusion and schema checks. |
| Model 2 (SS2) Scene3D <-> Step Editor Dependency Bridge | `SS2` | `SHARED_CORE` | presentation_adapter emits explicit vertex/derived origin, step_id, and computational_depends compatible with step_editor.py. |
| Symbolic L0-L4 Auto-Verification, Conflict Quarantine & Trust Tiering | `SHARED_CORE` | `SS2, BACKEND` | Automatic promotion to TRAINING_ELIGIBLE / ELIGIBLE inside backend once L0-L4 + equivalence + dedup + quarantine pass; zero per-feedback admin gate. |
| Model 2 98D Pairwise State/Candidate Preference Extraction | `SS2` | `BACKEND, SHARED_CORE` | Counterfactual B7b planner trace around verified user edit emits valid 98D (preferred_action, valid_detour_action) preference groups matching policy.py schema v1/v2. |
| Scheduled Autonomous Batch Retraining, Single-Job Lock & Crash Recovery | `BACKEND` | `SS2` | Background scheduler triggered by verified novel group threshold + time SLA, protected by DB advisory lock and resumable stage checkpoints. |
| Mutable Production Model Registry vs Immutable Research Rel98 Lineage | `COORDINATED_INTEGRATION` | `SS2, BACKEND` | Versioned registry (active, shadow, rollback_prev) completely isolated from frozen researchRel98 artifact. |
| Automated Offline Benchmark Gate, Shadow Canary, Telemetry & Auto-Rollback | `RELEASE_QUALIFICATION` | `BACKEND, SS2` | Candidate must clear zero-regression offline gate + shadow KPI parity before atomic pointer switch; auto-reverts to rollback_prev on fallback/latency regression. |
| Student Feedback Submission, HTTP Projection & Dynamic Cache Key Isolation | `FRONTEND` | `BACKEND, SS2, COORDINATED_INTEGRATION` | Authenticated proposal queue + HTTP projection wiring + cache key suffix embedding model_sha256, work_units, budget & projection_version. |
