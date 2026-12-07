# Bàn Giao Tích Hợp Phối Hợp SS2 (`COORDINATED_INTEGRATION_HANDOFF.md`)

**Ngày tạo:** `2026-12-06T11:43:56.405477+00:00` · **Worktree:** `WT-01` (`feat/geometry-model2-development`, gốc `696838f6…`) · **Trạng thái dừng:** `SESSION2_EDUCATIONAL_CONSTRUCTION_QUALITY_AND_CONTINUAL_LEARNING_QUALIFICATION_REVIEW` (`OWNER_INTEGRATION_APPROVAL_PENDING`).

## 1. Phạm Vi Đã Hoàn Thiện Trong SS2
- **Chất lượng dựng hình sư phạm (`educational_presentation.py`, `graph.py`, `presentation_adapter.py`):**
  - Phân rã khởi tạo tuần tự cho chóp/tứ diện, lăng trụ/hộp/lập phương, nón, trụ, cầu (`CONSTRUCT_BASE` -> `CONSTRUCT_HEIGHT` chỉ khi `chart_metric` chứng minh vuông góc -> `CONSTRUCT_LATERAL_BOUNDARY` / `CONSTRUCT_TRANSLATED_FACE` -> `CLOSE_SOLID`); **`0/21`** ca lộ khối tại Bước 0 (trước cải tiến: `21/21`).
  - Bảo toàn mặt phẳng nguồn tường minh (`pl_Q` hiển thị rõ trên `CGVIS_REF_C3_CONE_AXIAL_AND_VOL`), phát `geometry_progress` tuần tự từng cạnh giao tuyến (`closed=false -> closed=true`), thay lời thoại INIT/GOAL chung chung bằng mô tả bám sát hình học thực tế, khử sạch token nội bộ (`circ_sec`, `csolid_main`, `solid_main`, `sph_main`, `S_ax`, `Op`).
  - Nghiệm thu trực quan Headless Chromium (0 port mở trên `<MAIN_FRONTEND_DIST>`): **`27/27`** WebGL healthy (`242` PNG + `6` contact sheet), `0` console/page error, `0` rò rỉ đáp số/ID máy.
- **Step Editor & Hard Teacher/Admin RBAC (`vacl/schema.py`, `edit_bridge.py`, `curator.py`, `preference_bridge.py`):**
  - Khóa toàn bộ bước dựng khối ban đầu (`INITIAL_STEP_NOT_EDITABLE`) và bước quan sát/đọc kết quả (`READOUT_STEP_NOT_EDITABLE`), giữ mở các bước suy diễn/thiết diện trung gian (`5/5` ca đa họ đạt).
  - Giới hạn tuyệt đối `AUTHORIZED_TRAINING_ROLES = {'teacher', 'admin'}` (`STUDENT_TRAINING_ALLOWED = False`); **`15/15`** kịch bản tấn công đối kháng bị chặn sạch ở cả `edit_bridge`, `preference_bridge` và `curator` (`0` bản ghi lọt DB); tài khoản `admin` vẫn đi qua đủ xác minh toán học L0–L4 (`admin_math_bypass = false`).
- **Khắc phục lỗi tín hiệu VACL & hiệu chỉnh tiền đăng ký (`vacl/trainer.py`, `vacl/orchestrator.py`):**
  - Sửa sụp đổ toán tử đơn + va chạm `state_sig` (`goal_aware_state_signature`) + khôi phục cân bằng replay `Rel98` (`preserve_rel98_replay_balance=True`, `306` nhóm / `788` cặp).

## 2. Hợp Đồng Phối Hợp SS1 + SS2 Cho Ranh Giới `highlight_geometry` / `MISSING_GOAL`
- **Giữ nguyên hành vi hiện tại tại `bridge.py`:** Câu đề chỉ yêu cầu dựng/mô tả hình không kèm mục tiêu tính toán/thiết diện tường minh (tiêu biểu `P10V-tetrahedron-midpoint_construction-6`) tiếp tục trả `BRIDGE_REFUSED (BRIDGE_MISSING_GOAL)` (khớp test ghim `test_cicesq_consolidation_and_capability.py:217`).
- **Định tuyến khi tích hợp `MAIN + SS1 + SS2`:** SS1 chuẩn hóa hoặc trích mục tiêu hình học tường minh (`construct_section`, `distance_*`, `volume`, …) khi đề có câu hỏi cụ thể; các yêu cầu vẽ thuần túy không có mục tiêu đo không ép SS2 bịa mục tiêu ngầm.

## 3. Hạng Mục Cần Phối Hợp Khi Tích Hợp `MAIN + SS1` (Không Làm Độc Lập Tại SS2)
- **Không sửa `WT-MAIN`, `WT-03`, `CACHE_VERSION` (`166`), không tạo Candidate `167`, không merge/push:** Mọi tích hợp vào `POST /api/analyze` (kết nối `project_student_facing_construction_bundle` để đóng `HTTP_STUDENT_ANSWER_DISCLOSURE_RELEASE_BLOCKER`, nối session entitlement thật của `Teacher`/`Admin` vào `TrustedActorContext`, truyền `build_effective_vacl_cache_identity`, dẫn lỗi `MODEL1` sang SS1) thực hiện cùng Wave tích hợp phối hợp dưới phê duyệt Owner.
- **Lịch sử test tham chiếu cây cũ:** Hai kiểm thử audit lịch sử (`test_srfra_scientific_freeze_and_config.py::test_b2_baseline_tree_and_frozen_invariants` và `test_svaf_visual_and_vacl_audit.py::test_svaf_reproduce_verify_and_frozen_baseline`) chủ đích ghim hash cây `backend/app` của `CPSEQ` (`28b0d933…`); do đó chúng báo lệch hash cây sau khi `VACL` và `ECQ` sửa `backend/app`.
