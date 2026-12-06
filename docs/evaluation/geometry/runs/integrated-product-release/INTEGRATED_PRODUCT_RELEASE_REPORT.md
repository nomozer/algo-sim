# Integrated Product Release Report (`integrated-product-release`)

- **Ngày:** `2026-12-05` (Đóng chiến dịch & hoàn thiện Account Recovery: `2026-12-06`)
- **Baseline `origin/main` trước phát hành:** `8ce1866a1` (`geometry-thumbnail-library-refinement`; closure bổ sung trên `9d8dfa04a`)
- **Worktree phát hành sạch (cô lập):** `C:\tmp\algo-sim-rc2` (`2026-12-05`) · `C:\tmp\algo-sim-ipr-closure` (`2026-12-06`)
- **Trạng thái tổng hợp:** `INTEGRATED_PRODUCT_RELEASE_CLOSED` · `ACCOUNT_RECOVERY_RELEASED` · `FRONTEND_RELEASED` · `PRODUCT_BACKEND_SOURCE_RELEASED` · `RESEND_IMPLEMENTATION_VERIFIED` · `RESEND_MOCK_INTEGRATION_VERIFIED` · `RESEND_LIVE_VERIFICATION_NOT_RUN` · `POSTGRESQL_16_VERIFICATION_NOT_RUN` · `PERSONAL_PREVIEW_ROLLOUT_DEFERRED_BY_OWNER`

## 1. Phạm vi & Hòa giải

Chiến dịch hợp nhất các thay đổi sản phẩm còn tồn đọng từ `simulation-sharing-export`, `product-functional-closure`, `mobile-experience-refinement` và `integrated-product-completion` lên nền `8ce1866a1`, đồng thời bảo toàn nguyên vẹn kết quả đã phát hành của `geometry-thumbnail-library-refinement` (`11/11` `.svg` bài mẫu, Thư viện 2 tab `Bài mẫu`/`Đã lưu`, Share Dialog tinh giản `0` WebGL không Revoke UI, không `#lib-tab-shared`) và loại bỏ hoàn toàn Nhóm B `3d-capture/4`.

Chi tiết từng hạng mục xem [PRODUCT_COMPLETION_MATRIX.md](PRODUCT_COMPLETION_MATRIX.md).

## 2. Chuỗi Commit Phát Hành

- `653d5f373` — `fix(backend): harden auth, resend rollback, guest trial, admin validation, and diagnostics access`
- `c28f85e21` — `feat(library,sharing): support DP-2 hidden resave, share dedup revisions, and owner lock`
- `b71942e10` — `feat(mobile,landing): refine bottom composer, compact camera sheet, split upload menu, and landing spacing`
- `59b9bebb0` — `feat(frontend): finalize auth, admin CSV safety, workspace continuity, DP-2 reload, and 2-tab library reconciliation`

## 3. Tóm tắt Kiểm chứng trên Bản Cô lập (`C:\tmp\algo-sim-rc2`)

- **TypeScript & Production Build:** `tsc -p tsconfig.app.json --noEmit` (`0`), `tsc -b` (`0`), `vite build` (`143 modules`, `DIST_SVG_COUNT=11`, `DIST_WEBP_COUNT=0`, `LEAK_COUNT=0`), `npm audit --omit=dev` (`0 vulnerabilities`).
- **Full Frontend Vitest:** `212/212` files (`2421/2421` tests passed, `0` failed, `120.75s`) — gồm `sample-thumbnail-assets.test.ts` (`2/2`), `simulation-sharing.test.tsx`, `personal-library.test.tsx`, `mobile-experience-refinement.test.tsx`, `auth-account-recovery.test.tsx`, `navigation-account-and-history.test.tsx`, `admin-functional-refinement.test.tsx`.
- **Backend Product & Security Pytest (SQLite):** `12` files `188/188` passed (`649.73s`) — gồm `test_account_lifecycle_regression.py`, `test_auth_account_recovery.py`, `test_auth_api.py`, `test_auth_otp_security.py`, `test_guest_trial.py`, `test_personal_library.py`, `test_route_trace_json_safe.py`, `test_simulation_sharing.py`, `test_v28_admin_account.py`, `test_admin_bulk_actions.py`, `test_admin_notifications_and_activation.py`, `test_deployment_security.py`.
- **Candidate 166 / Cache Identity / Publication Gate Tests:** `31/31` passed (`17.10s`).
- **Cross-Browser & Responsive Playwright E2E trên `dist/` + Backend SQLite Tạm (`0` Live Resend / `0` Live AI):**
  - `Chromium`, `Firefox`, `WebKit`: Landing hero `0px` overflow, Library `?tab=shared` ép về `Bài mẫu` (2 tab `lib-tab-samples`, `lib-tab-saved`), `11/11` `.svg` `complete && naturalWidth > 0`, `/s/:shareId` read-only + `noindex, nofollow`, `0` `/api/analyze`, `0` pageErrors.
  - Auth + Resend Mock Outbox: Đăng ký → OTP xác minh 6 chữ số → vào app; Quên mật khẩu → OTP reset → đặt mật khẩu mới → thu hồi phiên cũ & đăng nhập lại.
  - DP-2 + Simplified Share: Xóa Lịch sử → reload → mở lại từ `Đã lưu` → reload không hồi sinh Lịch sử; Share Dialog `0` ảnh WebGL, `0` Revoke, cấp liên kết `/s/...` cho khách, đăng xuất từ `/library` giữ nguyên `/library`.
  - Admin & Diagnostics: `/api/diagnostics/semantic` chặn khách (`401`), Admin trả `bat: false` fail-closed.
  - Responsive (`1440`, `1280`, `768`, `390`, `320`, `568x320`): `0px` overflow, composer `center` trên Desktop/Laptop và `bottom` trên Mobile/iPad.
- **Documentation & Governance Gates:** `audit_docs_information_architecture.py` PASS (`0` broken links, `0` stale paths), `lock_cache_identity.py --verify` PASS (`CACHE_VERSION 166`), `check_publication_safety.py --range origin/main..HEAD` PASS.

## 4. Giới hạn & Hạng mục Trì hoãn Trung thực

- `PERSONAL_PREVIEW_ROLLOUT_DEFERRED_BY_OWNER` — Nhóm B (`3d-capture/4`) không gộp vào `main`.
- `RESEND_LIVE_VERIFICATION_NOT_RUN` — Kiểm chứng email thực hiện qua kiểm tra tiền cấu hình (`--check`) & outbox JSONL cô lập (`EMAIL_ENABLED=false`, bảo toàn `1/4` quota Resend).
- `POSTGRESQL_16_VERIFICATION_NOT_RUN` — Docker Desktop chưa chạy trên máy kiểm chứng nên chưa chạy lại `-m postgres`; tiếp tục là điều kiện tiên quyết trước khi triển khai production backend.
- `PHYSICAL_DEVICE_VERIFICATION — NOT RUN` — Camera & mobile kiểm chứng bằng Playwright emulation (`Pixel 7` + Desktop/iPad/Mobile viewports).
- `DEFERRED_BY_OWNER — BACKEND_RESEARCH_IN_PROGRESS` — Chưa deploy production backend (`hoclieu.tech/api/*` hiện trả `404`).
- `P24 — NOT EXECUTED` — `algo-sim-db-1` giữ nguyên.

### Danh mục Commit Phát Hành Đã Hợp Nhất

- **Baseline `2026-12-05`:** `653d5f373`, `c28f85e21`, `b71942e10`, `59b9bebb0`, `9d8dfa04a` (giữ nguyên làm lịch sử).
- `3f0b679de` — `chore(assets): stabilize sample SVG line endings`
- `a44a74519` — `fix(auth): finalize account recovery availability and submission guards`

## 5. Hoàn thiện Account Recovery & Đóng Chiến dịch (`2026-12-06`, từ `9d8dfa04a`)

### 5.1. Nguyên nhân gốc trên Production
- Liên kết `#btn-login-to-forgot` (`Quên mật khẩu?`) và `#btn-auth-gate-forgot` đã hiển thị bình thường trên `https://hoclieu.tech/login` ở cả Desktop, iPad và Mobile.
- Tuy nhiên route chuẩn hoá cũ dùng `/forgot` (trong khi đường dẫn công bố là `/forgot-password`), và do backend production đang tạm hoãn (`hoclieu.tech/api/*` trả `404`), `fetchRecoveryStatus()` trước đây gộp lỗi `404`/mạng thành `{ emailRecoveryAvailable: false }` khiến UI hiện thông báo dễ gây hiểu nhầm như chưa bật tính năng gửi email.

### 5.2. Tinh giản UI & Ổn định Frontend/Backend
- **Giao diện được Owner phê duyệt & tinh giản trạng thái `backend_unreachable`:** Giữ nguyên bố cục Login, Quên mật khẩu, OTP, Tạo mật khẩu mới, email mẫu xác minh/khôi phục và responsive Desktop/iPad/Mobile; tại trạng thái `backend_unreachable`, chỉ hiển thị tiêu đề `Quên mật khẩu?`, thông báo gọn không lặp `"Dịch vụ khôi phục mật khẩu hiện chưa khả dụng. Vui lòng thử lại sau."` và nút `Quay về Đăng nhập` (không lộ `SMTP`/HTTP status/raw error).
- **Hợp đồng trạng thái & Chống race Frontend (`auth.ts`, `AxoErrorExperience.tsx`, `AuthPageView.tsx`):** Chuẩn hoá `canonicalPathForView("forgot") === "/forgot-password"` (vẫn hỗ trợ `/forgot`), `fetchRecoveryStatus()` có `AbortSignal` + timeout 10s và kiểm tra schema boolean nghiêm ngặt (fail-closed về `backend_unreachable` với HTTP `404`/`503`/mạng/timeout/JSON sai định dạng); bổ sung khoá đồng bộ `forgotSendingRef`, `forgotOtpBusyRef`, `resetSendingRef`, `mountedRef`, `forgotSessionGenRef`, `recoveryActionAbortRef` và đảm bảo `useAuthStore.busy` luôn giải phóng sau lỗi.
- **Khoá đồng thời Backend trên SQLite (`backend/app/accounts/router.py`):** Bổ sung `_user_recovery_lock` (PostgreSQL giữ `SELECT ... FOR UPDATE`, SQLite dùng RLock theo `user_id` kèm `db.rollback()` kết thúc snapshot đọc trước lock và `commit()` bên trong lock) cho `forgot_password`, `verify_recovery_code`, `reset_password`, `verify_email` OTP và `resend_verification_email`, kèm `TestRecoveryConcurrency` (4 luồng đồng thời với `ThreadPoolExecutor` + `Barrier`).

### 5.3. SVG Line Ending & Fingerprint Hygiene (`3f0b679de`)
- `HEAD` Git blob của cả 11 `.svg` trong `frontend/public/assets/library/samples/` đều dùng `LF`, nhưng Windows `core.autocrlf = true` trước đây khiến 2 tệp checkout ra `CRLF`. Đã thêm quy tắc `frontend/public/assets/library/samples/*.svg text eol=lf` trong `.gitattributes`, cập nhật 2 hash tương ứng về hash blob LF gốc trong `sample-thumbnail-assets.test.ts` kèm kiểm tra không chứa byte `0x0d` (`CR`), không đổi bất kỳ nội dung hình học nào, và xác minh checkout mới trên Windows ra `i/lf w/lf` cho toàn bộ 11/11 SVG.

### 5.4. Kết quả Kiểm chứng Cô lập trên Candidate Cuối (`a44a74519`)
- **Frontend (`C:\tmp\algo-sim-ipr-closure\frontend`):** `tsc -p tsconfig.app.json --noEmit` (`0`), `tsc -b` (`0`), `vite build` (`0`, `143 modules`, `6.62s`, entry `/assets/index-TxtYnWcG.js`, `DIST_SVG_COUNT=11`, `DIST_WEBP_COUNT=0`, `LEAK_COUNT=0`), **Full Vitest `212/212` files (`2422/2422` tests PASS, `0` failed, `162.27s`)**.
- **Backend (`C:\tmp\algo-sim-ipr-closure\backend`):** 6 tệp trọng tâm (`test_account_lifecycle_regression.py`, `test_auth_account_recovery.py`, `test_auth_api.py`, `test_auth_otp_security.py`, `test_publication_safety_gate.py`, `test_deployment_security.py`): **`140 passed, 2 warnings` (`263.58s`)**; cả 2 warning đều là deprecation nội bộ của thư viện `fastapi.testclient` / `starlette.testclient` (`httpx` và `anyio.abc.BlockingPortal`), không ảnh hưởng chức năng hay bảo mật sản phẩm.
- **Resend Preflight & Mock Outbox:** `scripts/email_smoke_test.py --check --env-file ...` đạt (`provider=resend`, `enabled=true`, `available=true`, `senderDomain=mail.hoclieu.tech`, `issues=[]`, `0` thư thật gửi đi, quota `1/4` bảo toàn); Playwright E2E chạy qua outbox giả lập cô lập (`EMAIL_ENABLED=0`, `ALLOW_LIVE_AI=0`).
- **Playwright E2E & Smoke (`Chromium`, `Firefox`, `WebKit` + `Pixel 7` mobile):** Login `#btn-login-to-forgot`, `/forgot-password`, legacy `/forgot`, chống nhấn đúp (`emailDelta=1`) & Enter+click, OTP sai/hết hạn, cooldown gửi lại, đặt lại mật khẩu, thu hồi phiên cũ, từ chối mật khẩu cũ & đăng nhập mật khẩu mới, `backend_unreachable` (`404` không trùng chữ), `email_disabled` (`200 false`), race khi rời trang, Landing `0px` overflow, Library 2 tab + `11/11` `.svg`, Share Dialog `0` `<canvas>` / `0` `.webp`, Composer mobile split menu — tất cả PASS (`0` page/console errors).
- **Governance & An toàn phát hành:** `lock_cache_identity.py --verify` (`CACHE_VERSION 166`) PASS, `freeze_evaluation_candidate.py --verify-historical` PASS, `audit_docs_information_architecture.py` PASS (`0` broken links, `0` secrets), `code-index-sync.test.ts` (`3/3`) PASS, `check_publication_safety.py --range origin/main..HEAD` PASS.
- **Đối chiếu 4 worktree nghiên cứu (`storage-manifest.json`):** `WT-01` (`geometry-model2-development` @ `864cbe26d`) và `WT-03` (`model1-development-optimization` @ `c1151b4d7`) đang ACTIVE nguyên vẹn; `WT-02` và `WT-04` đã RETIRED bởi chủ sở hữu. Kiểm chứng Vercel live cho `/assets/index-TxtYnWcG.js` được thực hiện sau bước push `main`.
