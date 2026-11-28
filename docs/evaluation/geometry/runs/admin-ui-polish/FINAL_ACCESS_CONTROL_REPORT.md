# Phase C.1 — Model 2 Access Control & Final Release Closure Report

> **Nhiệm vụ:** `admin-ui-polish` — **Phase C.1 (Model 2 Access Control & Final Release Closure)**
> **Nhánh làm việc:** `main` cục bộ (`origin/main` giữ nguyên tại `d482ae988c6fdbdb359c4328dba5210a663a228e`, chưa push)
> **Ngày hoàn thành:** 2026-11-28
> **Môi trường kiểm chứng:** Frontend preview `http://localhost:3000` · Backend preview `http://127.0.0.1:8000` (`polish-backend` @ `468b81575`) · PostgreSQL 16 cô lập (`polish-pg` / `admin_polish_db`) · Container thật `algo-sim-db-1` & `algo-sim-backend-1` giữ nguyên trạng `Exited (0)` (0 thao tác ghi).

---

## 1. Tóm tắt Kết luận & Trạng thái Chính thức (§22)

### Trạng thái Đạt được trong Phase C.1
- **`MODEL2_ACCESS_CONTROL_VERIFIED`** — Đã đóng triệt để lỗ hổng phân quyền trên cả Backend (toàn bộ 5 endpoint `/api/simulation/*`) lẫn Frontend (`SimulationWorkspace.tsx` + `auth.ts`), kiểm chứng bằng TDD RED → GREEN, 11 suite backend, 2 suite frontend và Playwright trực tiếp trên PostgreSQL 16 thật (9 viewports, 13 ảnh, bao gồm thu hồi quyền & đăng xuất ngay trong lúc mở editor).
- **`DESIGN_FREEZE_PRESERVED`** — **0 byte** thay đổi trên `frontend/src/styles/global.css`, màu sắc, font, kích thước nút, padding, margin, animation, Landing Hero/Footer, Auth và Admin Console. Với tài khoản đủ quyền (`Admin`, `Teacher` hợp lệ), nút bút chì giữ nguyên kích thước `24px × 24px` (`top: 6px; right: 6px`) và trải nghiệm chỉnh sửa gốc 100%.
- **`LOCAL_ISOLATED_PREVIEW_VERIFIED`** — `polish-backend` đã rebuild từ mã Phase C.1 (`468b81575`), kết nối `polish-pg` (Alembic `c7e3a1f9d2b4`, `CACHE_VERSION 158`), mọi kiểm thử trực tiếp và dọn dữ liệu tạm đều hoàn tất (`users = 15`, `step_edit_sessions = 0`, `step_edit_feedback = 0`).
- **`OFFLINE_REGRESSION_PASS`** — Backend rời nhau 3 phân vùng: **`15,317 passed, 0 failed`** (`13,248` geometry + `2,060` non-geometry + `9` real PostgreSQL 16); Frontend: `tsc -b` **PASS**, `npm run build` **PASS** (tách chunk lazy xác minh `dist/index.html` không nạp sẵn `vendor-three`/`SimulationWorkspace`/`AdminWorkspaceView`/`pdf`), Vitest **`197/197` files (`2,340/2,340` tests) PASS**, `npm audit --omit=dev` = **`0 vulnerabilities`**; Local Geometry Smoke = **`2/2 SERVED`** (`miss -> hit`, `0` cuộc gọi AI ngoài).
- **`LOCAL_GIT_INTEGRATION_CLEAN`** — Toàn bộ thay đổi được quản lý bằng các commit tường minh theo allowlist trên `main` cục bộ (`bdae69438`, `468b81575`, `c3a8961f5`, `b913dd0af`, cộng commit chứng cứ này), `check_publication_safety.py --range origin/main..HEAD` = **`0 violations PASS`**, không rewrite lịch sử, không đụng 4 worktree song song hay `post-merge-cleanup-closure/`.
- **`READY_FOR_OWNER_V16_AND_BACKEND_PERF`** — Sẵn sàng bàn giao để Owner nghiệm thu V16, quyết định các hạng mục trong [`OWNER_DECISIONS_PENDING.md`](file:///d:/Documents/projects/algo-sim/docs/evaluation/geometry/runs/admin-ui-polish/OWNER_DECISIONS_PENDING.md) và chuyển sang pha **Backend Performance Optimization** theo [`BACKEND_PERFORMANCE_BASELINE_PLAN.md`](file:///d:/Documents/projects/algo-sim/docs/evaluation/geometry/runs/admin-ui-polish/BACKEND_PERFORMANCE_BASELINE_PLAN.md).

### Trạng thái Còn Chờ Owner (Giữ Trung thực Tuyệt đối)
- **`V16_PENDING_OWNER_APPROVAL`**
- **`REAL_DB_ACTIVATION_PENDING_OWNER_APPROVAL`** (`algo-sim-db-1` & `algo-sim-backend-1` giữ nguyên trạng)
- **`REAL_RESEND_SMOKE_PENDING_OWNER_APPROVAL`**
- **`BACKEND_DEPLOYMENT_PENDING`** (`https://hoclieu.tech/api/health` hiện trả `404`)
- **`PUBLICATION_SAFETY_HISTORICAL_96_PENDING_OWNER_DECISION`** (`--head` = `96` ngoại lệ có sẵn trên `origin/main`, `0` bí mật thật/PII)
- **`LIVE_EVALUATION_PENDING_AUTHORIZATION`** (3 template C21 đã refresh về `468b81575`, chưa chạy live có phí)
- **`MAIN_PUSH_HELD_PENDING_OWNER_APPROVAL`** (`origin/main` chưa push)

*(Không tuyên bố `ADMIN_UI_COMPLETE`, `PRODUCTION_READY`, `MAIN_PUSH_COMPLETE`, `FULL_MODEL2_TRAINING_READY`, hay `V16 = PASS`.)*

---

## 2. Phân tích Nguyên nhân Gốc (P0 Root Cause Analysis)

Kiểm toán toàn bộ mã nguồn Step Editor / Model 2 phát hiện **3 lỗ hổng gốc nghiêm trọng**:

1. **Backend thiếu hoàn toàn xác thực & phân quyền (`backend/app/simulation/step_edit_router.py`):**
   - Tất cả 5 endpoint (`POST /api/simulation/steps/edit`, `POST /api/simulation/steps/cancel`, `GET /api/simulation/sessions/{session_id}/state`, `POST /api/simulation/feedback/{feedback_id}/approve`, `GET /api/simulation/feedback/status`) dùng `_resolve_owner_scope(...)` với fallback xuống header `X-Axo-Client-Session` hoặc `client:anonymous-default`.
   - Hệ quả: Khách vãng lai, Học sinh, Giáo viên chờ duyệt, tài khoản bị khóa, tài khoản chờ kích hoạt hoặc phiên hết hạn đều có thể gửi yêu cầu sửa bước dựng, đọc/ghi `step_edit_*` và thậm chí gọi `POST /api/simulation/feedback/{id}/approve` với mặc định `promote_to_training=True` để tự duyệt mẫu vào tập `TRAINING_ELIGIBLE`!
2. **Thiếu cờ quyền năng do máy chủ suy diễn & fallback vai trò lạ (`backend/app/accounts/policy.py`, `backend/app/accounts/router.py`):**
   - `/api/auth/me` không xuất trường `entitlement.canEditConstructionSteps`.
   - `Caller.role` ở `accounts/router.py` có fallback mặc định chuỗi vai trò không hợp lệ thành `Role.TEACHER` — vi phạm nguyên tắc fail-closed nếu dữ liệu DB bị sai lệch.
3. **Frontend hiển thị nút bút chì & gọi API trạng thái không kiểm quyền (`frontend/src/components/SimulationWorkspace.tsx`):**
   - `<StepEditPencilButton>` được render vô điều kiện cho mọi đối tượng (kể cả khi `auth` chưa resolve, Guest, Student, tài khoản bị khóa/chờ duyệt).
   - `useEffect` gọi `fetchStepEditSessionState` vô điều kiện khi mở mô phỏng.

---

## 3. Kiến trúc Phân quyền & Quản trị Dữ liệu Model 2 (P1–P4)

| Tầng | Tệp triển khai | Cơ chế fail-closed |
|---|---|---|
| **Policy Single Source of Truth** | [`backend/app/accounts/policy.py`](file:///d:/Documents/projects/algo-sim/backend/app/accounts/policy.py) | `can_edit_construction_steps(role, account_status=...)` chỉ trả `True` khi `role ∈ {"admin", "teacher"}` (đối sánh chính xác) **và** `account_status ∉ {"suspended", "pending_activation", "pending_teacher"}`. |
| **Auth Entitlement Surface** | [`backend/app/accounts/router.py`](file:///d:/Documents/projects/algo-sim/backend/app/accounts/router.py) | `_me_payload` tính `entitlement.canEditConstructionSteps` từ `caller.user.role` thô (bỏ qua fallback `Caller.role`) và `UserAccountMeta.status`, trả về trong `/api/auth/me`, `/api/auth/login`, `/api/auth/register`. |
| **Backend Route Guard & Model 2 Governance** | [`backend/app/simulation/step_edit_router.py`](file:///d:/Documents/projects/algo-sim/backend/app/simulation/step_edit_router.py) | `_require_step_editor_actor(db, algosim_session)` bắt buộc trên cả 5 endpoint (kiểm tra lại bên trong `_get_session_lock` cho `POST /steps/edit` chống race condition thu hồi quyền): `401` cho Guest/phiên hết hạn; `403` cho Student / Pending Teacher / Suspended / Pending Activation / vai trò lạ. `owner_scope` chỉ lấy từ `f"user:{user.id}"` (bỏ qua `X-Axo-Client-Session` và mọi payload client). Trên `POST /feedback/{id}/approve`: `promote_to_training` mặc định `False`; Giáo viên chỉ được xác nhận (`USER_APPROVED`/`INELIGIBLE`) hoặc từ chối (`REJECTED`) bản ghi của chính mình và bị chặn `403` nếu truyền `promote_to_training=True`; **chỉ Admin** được kiểm duyệt chéo và nâng mẫu đã kiểm chứng lên `TRAINING_ELIGIBLE`/`ELIGIBLE`. |
| **Frontend State & Workspace Gate** | [`frontend/src/state/auth.ts`](file:///d:/Documents/projects/algo-sim/frontend/src/state/auth.ts), [`frontend/src/components/SimulationWorkspace.tsx`](file:///d:/Documents/projects/algo-sim/frontend/src/components/SimulationWorkspace.tsx) | Selector thuần `canEditConstructionSteps(state)` mặc định `false` (khi đang tải auth ⇒ 0 nhấp nháy). Khi `!canEditSteps`: không render `<StepEditPencilButton>`, không render `<InlineConstructionStepEditor>`, không gọi `fetchStepEditSessionState` (0 lỗi 401/403 nền trong console), hủy chỉnh sửa đang chạy ngay khi đăng xuất/thu hồi quyền, tự gọi `useAuthStore.getState().refresh()` và đóng editor khi gặp HTTP `401`/`403`. |

**Ranh giới Model 2 / Dynamic Construction / Step Editor:**
- Step Editor production sử dụng **bộ phân tích tiếng Việt xác định + Exact Kernel (`Fraction`, `Radical`, Gram metric) + 7 bất biến liên tục**, `0` cuộc gọi LLM, `0` tiêu hao quota, **không có auto-training trực tuyến**.
- `backend/experimental/construction_planner/` nằm cô lập hoàn toàn sau cờ `AXO_DYNAMIC_CONSTRUCTION_MODE` (mặc định **`"off"`**, đã kiểm chứng bởi test tự động), không mount trên production FastAPI.
- `feedback_dataset.py` báo cáo trung thực `MODEL_STATUS = "MODEL_NOT_TRAINED"`, loại trùng lặp, cách ly mâu thuẫn (`quarantine`), tách tập chống rò rỉ theo `problem_group_key`, và **0 PII** (không xuất email/tên hiển thị) trong dataset xuất ra.

Chi tiết đầy đủ: [`MODEL2_ACCESS_MATRIX.json`](file:///d:/Documents/projects/algo-sim/docs/evaluation/geometry/runs/admin-ui-polish/MODEL2_ACCESS_MATRIX.json), [`MODEL2_SECURITY_RECEIPT.json`](file:///d:/Documents/projects/algo-sim/docs/evaluation/geometry/runs/admin-ui-polish/MODEL2_SECURITY_RECEIPT.json), [`MODEL2_TRAINING_GOVERNANCE_RECEIPT.json`](file:///d:/Documents/projects/algo-sim/docs/evaluation/geometry/runs/admin-ui-polish/MODEL2_TRAINING_GOVERNANCE_RECEIPT.json).

---

## 4. Bằng chứng Kiểm thử TDD (RED → GREEN), Playwright & Hồi quy (P5, P6, P10)

### 4.1. TDD RED → GREEN
- **RED (trước khi sửa mã nguồn):**
  - [`backend/tests/test_model2_access_control.py`](file:///d:/Documents/projects/algo-sim/backend/tests/test_model2_access_control.py): **6 failed** (tài khoản bị khóa nhận `200 OK` trên `POST /api/simulation/steps/edit`, thiếu `canEditConstructionSteps` và `can_edit_construction_steps`).
  - [`frontend/src/components/model2-access-control.test.tsx`](file:///d:/Documents/projects/algo-sim/frontend/src/components/model2-access-control.test.tsx): **5 failed** (Học sinh / Giáo viên bị hạ quyền vẫn render `.step-edit-pencil-btn`).
- **GREEN (sau khi sửa mã nguồn & cập nhật 10 test backend cũ + 1 test frontend cũ dùng phiên Giáo viên/Admin thật):**
  - `test_model2_access_control.py`: **6 passed** · 11 suite Step Editor / RBAC backend: **108 passed (non-PG)** + **PG16 passed** · Auth + Lifecycle: **55 passed**.
  - `model2-access-control.test.tsx` (5/5) + `construction-step-editor.test.tsx` (26/26): **31 passed**.

### 4.2. Playwright Trực tiếp trên Chromium + `polish-backend` + PostgreSQL 16 (9 Viewports, 13 Ảnh)
- Receipt máy: [`model2_playwright_acceptance.json`](file:///d:/Documents/projects/algo-sim/docs/evaluation/geometry/runs/admin-ui-polish/model2_playwright_acceptance.json) (`overall_status: "PASS"`).
- **9 viewports × 2 vai trò (`teacher`, `student`) = 18/18 PASS** (`1920×1080`, `1440×900`, `1366×768`, `1280×720`, `1024×768`, `768×1024`, `390×844`, `360×800`, `320×700`): `overflowX = 0`, `consoleErrorCount = 0`, `pageErrorCount = 0`, `unexpectedAuthNoiseCount = 0`, nút bút chì giữ đúng `24px × 24px` (`top: 6px; right: 6px`) cho Giáo viên/Admin và `0` phần tử cho Học sinh/Khách/Pending/Locked/Revoked.
- **13 ảnh nghiệm thu lưu tại `screenshots/model2_access/`** (đã kiểm tra trực quan toàn bộ 13/13):
  1. [`01_workspace_admin_pencil_and_editor_1440x900.png`](file:///d:/Documents/projects/algo-sim/docs/evaluation/geometry/runs/admin-ui-polish/screenshots/model2_access/01_workspace_admin_pencil_and_editor_1440x900.png)
  2. [`02_workspace_teacher_pencil_and_editor_1440x900.png`](file:///d:/Documents/projects/algo-sim/docs/evaluation/geometry/runs/admin-ui-polish/screenshots/model2_access/02_workspace_teacher_pencil_and_editor_1440x900.png) *(đã lưu vào PostgreSQL 16 & reload bền vững)*
  3. [`03_workspace_student_no_pencil_1440x900.png`](file:///d:/Documents/projects/algo-sim/docs/evaluation/geometry/runs/admin-ui-polish/screenshots/model2_access/03_workspace_student_no_pencil_1440x900.png)
  4. [`04_workspace_guest_no_pencil_1440x900.png`](file:///d:/Documents/projects/algo-sim/docs/evaluation/geometry/runs/admin-ui-polish/screenshots/model2_access/04_workspace_guest_no_pencil_1440x900.png)
  5. [`05_workspace_pending_teacher_no_pencil_1440x900.png`](file:///d:/Documents/projects/algo-sim/docs/evaluation/geometry/runs/admin-ui-polish/screenshots/model2_access/05_workspace_pending_teacher_no_pencil_1440x900.png)
  6. [`06_workspace_revoked_teacher_no_pencil_1440x900.png`](file:///d:/Documents/projects/algo-sim/docs/evaluation/geometry/runs/admin-ui-polish/screenshots/model2_access/06_workspace_revoked_teacher_no_pencil_1440x900.png) *(Admin hạ quyền trực tiếp khi editor đang mở → `403`, editor tự đóng, bút chì biến mất, mô phỏng còn nguyên)*
  7. [`07_mobile_teacher_390x844.png`](file:///d:/Documents/projects/algo-sim/docs/evaluation/geometry/runs/admin-ui-polish/screenshots/model2_access/07_mobile_teacher_390x844.png)
  8. [`08_mobile_student_390x844.png`](file:///d:/Documents/projects/algo-sim/docs/evaluation/geometry/runs/admin-ui-polish/screenshots/model2_access/08_mobile_student_390x844.png)
  9. [`09_landing_hero_preservation_1440x900.png`](file:///d:/Documents/projects/algo-sim/docs/evaluation/geometry/runs/admin-ui-polish/screenshots/model2_access/09_landing_hero_preservation_1440x900.png)
  10. [`10_landing_footer_preservation_1440x900.png`](file:///d:/Documents/projects/algo-sim/docs/evaluation/geometry/runs/admin-ui-polish/screenshots/model2_access/10_landing_footer_preservation_1440x900.png)
  11. [`11_auth_login_preservation_1440x900.png`](file:///d:/Documents/projects/algo-sim/docs/evaluation/geometry/runs/admin-ui-polish/screenshots/model2_access/11_auth_login_preservation_1440x900.png)
  12. [`12_workspace_preservation_1280x720.png`](file:///d:/Documents/projects/algo-sim/docs/evaluation/geometry/runs/admin-ui-polish/screenshots/model2_access/12_workspace_preservation_1280x720.png)
  13. [`13_admin_panel_preservation_1440x900.png`](file:///d:/Documents/projects/algo-sim/docs/evaluation/geometry/runs/admin-ui-polish/screenshots/model2_access/13_admin_panel_preservation_1440x900.png)

### 4.3. Hồi quy Toàn phần & Local Geometry Smoke
- Chi tiết số đếm không trùng lặp tại [`final_regression_receipt.json`](file:///d:/Documents/projects/algo-sim/docs/evaluation/geometry/runs/admin-ui-polish/final_regression_receipt.json):
  - **Backend Partition 1 (`tests/geometry/`):** `13,248 passed, 0 failed, 6 skipped, 3 deselected, 12 xfailed`
  - **Backend Partition 2 (`tests/ --ignore=tests/geometry`):** `2,060 passed, 0 failed, 2 skipped, 7 deselected`
  - **Backend Partition 3 (`-m postgres`, PostgreSQL 16 thật):** `9 passed, 0 failed`
  - **Tổng Backend rời nhau:** **`15,317 passed, 0 failed`**
  - **Frontend:** `npx tsc -b` **PASS** · `npm run build` **PASS** (xác minh `dist/index.html` không nạp sẵn `vendor-three`/`SimulationWorkspace`/`AdminWorkspaceView`/`pdf`) · `npx vitest run` **`197/197` files (`2,340/2,340` tests) PASS** · `npm audit --omit=dev` **`0 vulnerabilities`**
  - **Local Geometry Smoke (`local-first`, `ALLOW_LIVE_AI=0`, `0` gọi AI ngoài):**
    - Chóp `S.ABCD` đáy vuông cạnh `a`, `SA = a√3`: `HTTP 200 -> 200`, `miss -> hit`, `735.53 ms -> 37.65 ms`, `SERVED`, `√3/3 · a^3`, `12` objects / `5` events.
    - Chóp tứ giác đều cạnh đáy `4`, cạnh bên `6`: `HTTP 200 -> 200`, `miss -> hit`, `128.58 ms -> 35.10 ms`, `SERVED`, `32√7/3`, `13` objects / `6` events.

---

## 5. Bảng Cổng Kiểm định Toàn diện (`G01–G22`, `V16` & Cổng Owner)

| Cổng | Hạng mục | Trạng thái | Bằng chứng xác minh |
|---|---|---|---|
| **G01** | Baseline & cô lập nhánh/worktree | **PASS** | `main` cục bộ sạch, 4 `.superpowers/worktrees/*` và `post-merge-cleanup-closure/` nguyên vẹn |
| **G02** | Bảo toàn thiết kế (Absolute Design Freeze) | **PASS** | `0` thay đổi trong `global.css`, Landing, Auth, Admin; 5 ảnh bảo toàn (`09–13`) xác nhận |
| **G03** | Kiểm toán nguyên nhân gốc Model 2 / Step Editor | **PASS** | Đã xác định và đóng 3 lỗ hổng gốc (`RC-AUTHZ-BACKEND-01`, `02`, `03`) |
| **G04** | Chính sách RBAC thuần & cờ `canEditConstructionSteps` | **PASS** | `policy.py::can_edit_construction_steps`, `router.py::_me_payload` bỏ qua fallback `Caller.role` |
| **G05** | Chặn 401/403 phía Backend trên toàn bộ 5 API `/api/simulation/*` | **PASS** | `step_edit_router.py::_require_step_editor_actor` + kiểm tra lại trong lock |
| **G06** | Chống IDOR / Mass Assignment / giả mạo `X-Axo-Client-Session` | **PASS** | `owner_scope = f"user:{user.id}"` lấy từ DB session, kiểm chứng bằng TDD + Playwright |
| **G07** | Chặn UI Frontend fail-closed & 0 nhấp nháy khi tải auth | **PASS** | `auth.ts::canEditConstructionSteps` + `SimulationWorkspace.tsx` (`0` noise 401/403 nền) |
| **G08** | Thu hồi quyền & đăng xuất ngay trong lúc mở editor | **PASS** | Playwright trực tiếp trên PG16: `403`/`401` → tự refresh auth, đóng editor, gỡ nút bút chì |
| **G09** | Ranh giới quản trị dữ liệu Model 2 & 0 PII | **PASS** | `GEOMETRY_VERIFIED/INELIGIBLE` mặc định, Teacher bị `403` khi promote, chỉ Admin promote, `0` PII |
| **G10** | Cô lập `AXO_DYNAMIC_CONSTRUCTION_MODE = off` & `MODEL_NOT_TRAINED` | **PASS** | Kiểm chứng tự động trong `test_model2_access_control.py` & `MODEL2_TRAINING_GOVERNANCE_RECEIPT.json` |
| **G11** | TDD RED → GREEN cho cả Backend và Frontend | **PASS** | Backend `6 failed → 6 passed`; Frontend `5 failed → 5 passed`; toàn bộ test cũ cập nhật auth thật |
| **G12** | Playwright 9 viewports × 2 vai trò + 13 ảnh nghiệm thu | **PASS** | `18/18` viewport-role checks PASS, `13/13` ảnh đã kiểm trực quan, `0` overflowX, `0` pageErrors |
| **G13** | Bảo toàn Phase C lifecycle fix (`61c37cb00`) | **PASS** | `test_account_lifecycle_regression.py` + `test_auth_api.py` = `55/55 PASS` |
| **G14** | Tài liệu hóa quyết định Owner chờ chốt (P7/P8/P11/P13) | **PASS** | [`OWNER_DECISIONS_PENDING.md`](file:///d:/Documents/projects/algo-sim/docs/evaluation/geometry/runs/admin-ui-polish/OWNER_DECISIONS_PENDING.md) |
| **G15** | Integrated Research Candidate & Freeze Governance | **PASS** | Commit `c3a8961f5` (`468b81575`, `130` files, `CACHE_VERSION 158`), `lock_cache_identity`, `freeze --verify`, `freeze --verify-historical` đều **PASS** |
| **G16** | Full Frontend Build, Bundle Isolation, Vitest & Audit | **PASS** | `tsc -b`, `vite build` (lazy chunk isolation), `197/197` Vitest (`2,340/2,340`), `0` vulnerabilities |
| **G17** | Full Backend Disjoint Regression (SQLite + Real PG16) | **PASS** | `13,248` + `2,060` + `9` = **`15,317 passed, 0 failed`** |
| **G18** | Local Geometry Pipeline Smoke (0 External AI Calls) | **PASS** | `2/2` bài chóp `HTTP 200 SERVED`, `miss -> hit`, `0` cuộc gọi AI ngoài |
| **G19** | An toàn công bố cho toàn bộ thay đổi mới (`origin/main..HEAD`) | **PASS** | `check_publication_safety.py --range origin/main..HEAD` = **`0 violations PASS`** |
| **G20** | Bảo toàn DB thật `algo-sim-db-1` & dọn sạch preview `polish-pg` | **PASS** | `algo-sim-db-1` `Exited (0)` untouched; `polish-pg` sạch (`15` users, `0` residue) |
| **G21** | Cập nhật kế hoạch chuyển pha Backend Performance (§19) | **PASS** | [`BACKEND_PERFORMANCE_BASELINE_PLAN.md`](file:///d:/Documents/projects/algo-sim/docs/evaluation/geometry/runs/admin-ui-polish/BACKEND_PERFORMANCE_BASELINE_PLAN.md) bổ sung Model 1/Model 2/Dynamic Construction/FE vs BE/Outcome rates |
| **G22** | Quản lý Git sạch trên local `main` (không push `origin/main`) | **PASS** | Commit allowlist sạch, 0 rewrite lịch sử, `origin/main` giữ nguyên |
| **V16** | Owner Visual & Functional Acceptance | **PENDING_OWNER_APPROVAL** | Chờ Owner duyệt trực tiếp |
| **OWN-1** | Kích hoạt DB thật (`algo-sim-db-1`), Admin thật, Resend thật | **PENDING_OWNER_APPROVAL** | Runbook tại `LOCAL_RUNTIME_ACTIVATION_RUNBOOK.md` & `OWNER_DECISIONS_PENDING.md` |
| **OWN-2** | 96 ngoại lệ lịch sử `--head` (`publication_exceptions.json`) | **PENDING_OWNER_DECISION** | 96 mục có sẵn trên `origin/main` (0 bí mật thật/PII) |
| **OWN-3** | Triển khai Backend Production cho `https://hoclieu.tech` | **BACKEND_DEPLOYMENT_PENDING** | `/api/health` hiện 404; 13 hạng mục chuẩn bị tại `OWNER_DECISIONS_PENDING.md §5` |
| **OWN-4** | Đánh giá nghiên cứu Live (`K-1`, `R-1`, `S-2`) | **LIVE_EVALUATION_PENDING_AUTHORIZATION** | 3 template đã làm mới theo `468b81575` |
| **OWN-5** | Đẩy mã lên `origin/main` (`git push origin main`) | **HOLD_PENDING_OWNER_APPROVAL** | Chỉ push sau khi V16 + kế hoạch deploy Backend + phê duyệt Owner |
