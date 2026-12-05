# Integrated Product Release Report (`integrated-product-release`)

- **Ngày:** `2026-12-05`
- **Baseline `origin/main` trước phát hành:** `8ce1866a1` (`geometry-thumbnail-library-refinement`)
- **Worktree phát hành sạch (cô lập):** `C:\tmp\algo-sim-rc2` (`release/integrated-product-release`)
- **Trạng thái tổng hợp:** `INTEGRATED_PRODUCT_RELEASE_COMPLETED` · `FRONTEND_RELEASED` · `PRODUCT_BACKEND_SOURCE_RELEASED` · `PERSONAL_PREVIEW_ROLLOUT_DEFERRED_BY_OWNER`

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
- `RESEND_LIVE_VERIFICATION_NOT_RUN` — Kiểm chứng email thực hiện qua kênh giả lập & outbox JSONL (`EMAIL_ENABLED=false`, bảo toàn `1/4` quota Resend).
- `PHYSICAL_DEVICE_VERIFICATION — NOT RUN` — Camera & mobile kiểm chứng bằng Playwright emulation.
- `DEFERRED_BY_OWNER — BACKEND_RESEARCH_IN_PROGRESS` — Chưa deploy production backend (`hoclieu.tech/api/*` hiện trả `404`).
- `P24 — NOT EXECUTED` — `algo-sim-db-1` giữ nguyên.
- **PostgreSQL 16 (`-m postgres`)**: Docker Desktop chưa chạy trong phiên hiện tại nên chưa chạy lại trực tiếp trên container PG16 trong lượt RC2 (`test_simulation_sharing_postgres.py` được đưa vào repo từ chiến dịch trước).
