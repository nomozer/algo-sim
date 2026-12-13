# Bàn Giao Tích Hợp Phối Hợp SS2 (`COORDINATED_INTEGRATION_HANDOFF.md`)

- **Ngày tạo:** `2026-12-06T14:01:12.795965+00:00` · **Worktree:** `WT-01` (`feat/geometry-model2-development`) · **Commit nền gốc:** `c1183d7f1702e94335301cfefe5799164103ae9c` · **CPSEQ:** `28b0d933a92c3d0a899826cdff7d6ab0ae5faf54`
- **Trạng thái dừng:** `SESSION2_UNIFIED_CONSTRUCTION_PRESENTATION_AND_FINAL_QUALIFICATION_REVIEW` (`OWNER_VISUAL_REVIEW_PENDING = true`, `OWNER_INTEGRATION_APPROVAL_PENDING = true`)

## 1. Danh Sách Tệp Thay Đổi Trong SS2 (Allowlist Tích Hợp)
- **Backend SS2 (`educational_presentation`, `graph`, `presentation_adapter`, `construction_continuity`, `vacl/`):**
  - `backend/app/simulation/construction/educational_presentation.py` (chọn `(Q)` đại diện + `SAB` ở hình nón; gộp bước đơn mặt cầu kèm `sph_main__radius` + `sph_main__ref_pt`; khớp tâm mặt cầu chính xác).
  - `backend/app/simulation/construction/graph.py` (sửa lỗi chính tả tia góc nhị diện).
  - `backend/app/simulation/construction/presentation_adapter.py` (khớp đúng đỉnh đáy khép chóp thẳng đứng hết nghiêng; gộp `CLOSE_SECTION` với `kq_goal` không tạo bước dư; nhân chứng `OH` + `M/HM/OM`; giao tuyến song song `MH`; gắn `pedagogical_subtitle` & `justification_text` chọn lọc).
  - `backend/app/simulation/geometry_functions/construction_continuity.py` (ưu tiên `pedagogical_subtitle`, loại bỏ toàn bộ mẫu câu continuity kỹ thuật).
  - `backend/app/simulation/construction/vacl/{schema.py,edit_bridge.py,curator.py,preference_bridge.py,trainer.py}` (bổ sung trường tường minh `diagnostic_storage_eligible`, `negative_validation_eligible`, `preference_training_eligible`; chặn sửa bước `CLOSE_SECTION` có `readout_ids`; thêm `optimizer_mode='proximal_anchored'` tùy chọn giữ nguyên mặc định `'adam'` bit-exact với `Rel98`).
- **Frontend (`WT-01/frontend/src/`):**
  - `frontend/src/components/{ConstructionPlanSwitcher.tsx,SimulationWorkspace.tsx}`, `frontend/src/styles/global.css` (bỏ hẳn hộp vàng `#dock-goal-summary`; thay switcher bằng `‹ Cách 1/N ›` inline trong `.dock-sec-head`, zero layout shift desktop, luôn hiện nút chạm >=24px trên mobile; đồng bộ `fitToken` & `activeEditSessionId`).
  - `frontend/src/simulations/domains/geometry/{scene3d-model.ts,scene3d-semantic-policy.ts,scene3d-view.tsx,scene3d-auxiliary.ts,scene3d-camera.ts,Scene3DExplorer.tsx}` (nhận `pedagogical_subtitle`; hiển thị `Xem giải thích` chọn lọc không dump metadata; hoạt ảnh đơn bước mọi `ball`; ẩn/khôi phục thuận nghịch mặt phẳng phụ ngoại tiếp bằng `toVec3`; bảo vệ góc nhìn mở đáy tối thiểu `sin(20°)`).

## 2. Ranh Giới Bảo Toàn & Đối Soát Đóng Băng Lịch Sử
- **CPSEQ Baseline Reconciliation:** [`receipts/historical_baseline_reconciliation.json`](receipts/historical_baseline_reconciliation.json) — 2 test lịch sử (`backend/tests/geometry/test_srfra_scientific_freeze_and_config.py::test_b2_baseline_tree_and_frozen_invariants, backend/tests/geometry/test_svaf_visual_and_vacl_audit.py::test_svaf_reproduce_verify_and_frozen_baseline`) đã được đối soát giữ nguyên kiểm tra tổ tiên CPSEQ (`28b0d933a92c3d0a899826cdff7d6ab0ae5faf54`), cây `backend/app` đóng băng `38432de48f5cc07d807b57775e4b65928a67c39e`, `Rel98` `efc30dde0009fd618a536361a2aa4e28602f3fa5d58461e28a0a2338fdf92580`, `CACHE_VERSION = '166'`, và allowlist SS2 mà không bỏ qua test hay sửa gói `SVAF/`.
- **Mặc định sản phẩm bất biến:** `DEFAULT_SEARCH_ENGINE = 'optimized'`, `DEFAULT_MODEL2_POLICY_PROFILE = 'v5_shipped'`, `AXO_VACL_MODE = 'off'`, `CACHE_VERSION = '166'`, `operator_contract_hash_v2() = 'be5d09cbf387319c'`.

## 3. Hạng Mục Chờ Tích Hợp Liên Phiên (`MAIN + SS1 + SS2`)
- `CONTINUAL_LEARNING_EFFECTIVENESS_NOT_ESTABLISHED`: giữ `Rel98` nguyên bản làm chuẩn nghiên cứu đóng băng và giữ `AXO_VACL_MODE = 'off'`. Cần dữ liệu sửa lỗi giáo viên thực tế tại lớp học trên phân bố ca mà `Rel98` chưa giải trước khi bật học liên tục.
- `HTTP_STUDENT_ANSWER_DISCLOSURE_RELEASE_BLOCKER` trên `POST /api/analyze` (`MAIN`), gắn `TrustedActorContext` với phiên Teacher/Admin thật, `build_effective_vacl_cache_identity`, `PRODUCTION_DEPLOYMENT_VERIFIED = false`, `INDEPENDENT_H1_VALIDATED = false`.
