# COORDINATED_INTEGRATION_HANDOFF.md — Bàn giao SS2 -> SS1 + MAIN

- **Worktree & Branch:** `<WT01>` (`feat/geometry-model2-development`)
- **Campaign:** `semantic-presentation-contract-and-ss2-closure` (`AXO_SS2_SPCSC`)
- **Baseline:** `b5264a06d2025daea6de729a692cb099381152b2`
- **Closure Verdict:** **`SS2_PRESENTATION_CLOSURE_BLOCKED`**
- **Stop State:** **`SESSION2_SEMANTIC_PRESENTATION_CONTRACT_AND_CLOSURE_REVIEW`**

## 1. Bất biến nghiên cứu & cấu hình được bảo toàn

- `CACHE_VERSION = "166"` (`lock_cache_identity.py --verify` = exit `0`).
- `Rel98` (`axo-construction-policy-v5.json`) SHA-256 `efc30dde0009fd618a536361a2aa4e28602f3fa5d58461e28a0a2338fdf92580` và `weights_sha256` `3417fb2678a680d945e5b121e6b9a0455e6a63832c73aaff55b46b8d2a4b6bca` không thay đổi.
- `operator_contract_hash_v2 = be5d09cbf387319c`, `DEFAULT_SEARCH_ENGINE = "optimized"`, `DEFAULT_MODEL2_POLICY_PROFILE = "v5_shipped"` giữ nguyên.
- `AXO_VACL_MODE = "off"`, `STUDENT_TRAINING_ALLOWED = False`, `AUTHORIZED_TRAINING_ROLES = {"admin", "teacher"}` giữ nguyên; không tạo `CANDIDATE_167` và không chạy huấn luyện mới (`CONTINUAL_LEARNING_EFFECTIVENESS_NOT_ESTABLISHED`).

## 2. Hợp đồng trình bày SS2 đã thống nhất (`semantic-presentation-contract/1`)

1. **Backend (`backend/app/simulation/construction/`):**
   - `graph.py`: bảo toàn tên mặt phẳng gốc (`(β)`, `(γ)`, `(P)`, `(Q)`), tên hiển thị đỉnh/đối tượng theo đề, và chuẩn hóa dấu chấm cuối câu step ở `_finalize_step_sentence` (đóng cả ca `cs_rect` mà không đụng tới `planner.py` đã đóng băng); tách `equidistant_check` Beat 3 khỏi `solid_main`.
   - `educational_presentation.py`: tách vai trò tâm đường tròn vs điểm nằm trên đường tròn (`classify_circle_section_points`), bảo toàn chứng cứ hai tia góc nhị diện / góc hai mặt phẳng kể cả trường hợp góc đáy tù (`build_plane_angle_witness`), chặn phát sinh số đo tọa độ nội suy trên input tổng hợp không văn xuôi, mở rộng bộ kiểm định `validate_student_presentation_output` (`19` checks + `7` semantic contract checks).
   - `presentation_adapter.py`: đính kèm `semantic_presentation_contract/1`, bảo toàn `retired_ids` qua `enrich_construction_continuity`, không ghi đè `objects` khi có explicit `op.construct_dihedral_linear_angle`, lọc `solid` khỏi highlight cục bộ, và thay kiểm tra trùng chuỗi đơn giản bằng `_build_answer_leak_scanner` dựa trên xuất xứ mệnh đề (`origin="given"` thật từ `problem_text` + lát cắt ngữ nghĩa cục bộ + chặn giả mạo `origin="given"`).
2. **Frontend (`frontend/src/simulations/domains/geometry/` & `frontend/src/state/`):**
   - `scene3d-auxiliary.ts`: loại `curved_solid` và `quantity` khỏi mở rộng phụ thuộc `activeIds`.
   - `scene3d-semantic-policy.ts`: thực thi `visibility_lifecycle.hide_after_step` và `retired_ids` trực tiếp cho mặt cắt/phụ trợ, giữ `pedagogical_subtitle` rỗng thay vì chèn câu filler mặc định, không lấy `solid` làm highlight chính ở bước cục bộ, và không tua ngược `geometryTimeline` ở bước `HIGHLIGHT`/`READOUT`.
   - `scene3d-view.tsx`: đồng bộ ẩn/hiện nhãn `.geo3d-nhan-mp` theo trạng thái hiển thị của mặt phẳng nguồn.
   - `construction-step-edits.ts`: tách biệt `PREMISE_MUTATING_EXPLORATORY` với thông báo cô lập tiếng Việt rõ ràng và giữ nguyên bản chuẩn ở client.

## 3. Blocker cần Owner quyết định trước tích hợp `SS1 + MAIN`

1. **Blocker chính (`Gate L = FAIL`, `INTERNAL_QUALIFICATION_NOT_PASSED`):** Ca `SPCSC_IQ_05_PYR_TRUE_OBTUSE_DIHEDRAL` yêu cầu tính góc nhị diện có hướng `[E, PU, V] = 120°` bằng `goal_kind = "dihedral_angle"`. Trong kiến trúc đóng băng hiện tại (`operators.py::ALL_GOAL_KINDS`, `bridge.py:1222`, `planner.py:3184`), planner xây dựng chỉ hỗ trợ `angle_plane_plane` (`[0°, 90°]`); `dihedral_angle` hiện mới là fact/registry ở `geometry_functions/`, chưa phải `GoalSpec` trong `construction/planner.py`.
   - **Lựa chọn cho Owner:** (a) Giữ phạm vi SS2 hiện tại ở mức góc giữa hai mặt phẳng `[0°, 90°]` (`angle_plane_plane`), coi nhị diện tù có hướng độc lập là ngoài phạm vi `ALL_GOAL_KINDS` hoặc đợi một chiến dịch mở rộng operator có kiểm soát hậu tích hợp; hoặc (b) phê duyệt mở rộng toán tử tìm kiếm cho `dihedral_angle` trong chiến dịch riêng kế tiếp.
2. **Blocker phụ ở script eval (`run_spcsc_eval.py`):** 2 biến thể metamorphic nón (`meta_cone_unit_a`, `meta_cone_unit_cm_scaled2`) trong `_run_metamorphic_suite` bị `KeyError: 'points'` do viết nhầm khóa spec inline (`center`/`apex` thay vì schema `curved_frame_v1`). Để tôn trọng luật khóa nguồn hậu kiểm định 1-shot, script này chưa được sửa lại sau chạy.
3. **Các điểm tích hợp liên tầng còn giữ nguyên từ các wave trước:**
   - Nối `project_student_facing_construction_bundle` ở tầng HTTP `/api/analyze` (`MAIN`) để đóng `HTTP_STUDENT_ANSWER_DISCLOSURE_RELEASE_BLOCKER`.
   - Nối `TrustedActorContext` thật và `build_effective_vacl_cache_identity` với hệ tài khoản/RBAC ở `MAIN`.
   - Thống nhất UX chính thức cho phản hồi sửa bước sai giả thiết & thiết kế UI tổng thể (`UI_REDESIGN_DEFERRED_TO_INTEGRATION`).
   - Chạy kiểm định trên môi trường Linux + PostgreSQL thật + đo `INDEPENDENT_H1_VALIDATION`.
