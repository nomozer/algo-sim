# Product Functional Completion & Frontend Optimization — Owner Acceptance Report (H4)

- **Campaign:** `product-functional-completion`
- **Phase:** `integrated-product-release` (Closed after Owner Approval `H4` + Integrated Release)
- **Date:** `2026-12-07`
- **Base Commit (`WT-MAIN` & local `main` untouched):** `fe18bab40e1afb2d577e203c98b5f9a421ee5ebe`
- **Release Commit & Remote `origin/main`:** **`e2fdfa03c5eae2cb605d2a8fc252afc9351a37b2`** (tích hợp chung với `interactive-geometry-exploration`, 84 files allowlist; Vercel production `https://hoclieu.tech` đã xác minh phục vụ **`index-DTPQ2WsH.js`** `498,343 B`, `x-vercel-id: hkg1::m7kwj-1796615054966-c53f68ee1cc2`; PostgreSQL 16.6 tái kiểm `21/21 PASS` trên candidate tích hợp).
- **External AI / Live Resend Calls:** `0` (`ALLOW_LIVE_AI=0`, `HYBRID_ROUTE_MODE=staging-replay`, `EMAIL_ENABLED=false`)

## Trạng thái tổng thể (Status Tokens)

- **`PRODUCT_FUNCTIONAL_COMPLETION_SOURCE_RELEASED`**
- **`INTEGRATED_FRONTEND_RELEASE_VERIFIED`**
- `ADMIN_FUNCTIONAL_COMPLETION_VERIFIED`
- `ACCOUNT_LIFECYCLE_VERIFIED`
- `FRONTEND_OPTIMIZATION_VERIFIED`
- `POSTGRESQL_16_VERIFIED` (`21/21 PASS` re-verified on integrated candidate)
- `RESEND_LIVE_UNVERIFIED`
- `DEFERRED_BY_OWNER — BACKEND_RESEARCH_IN_PROGRESS` (`SS2`)
- `P24 — NOT EXECUTED`
- `BACKEND_DEPLOYMENT_PENDING` (chưa triển khai backend production)

---

## 1. Ma trận bao phủ chức năng sản phẩm (Coverage Matrix)

| Hạng mục / Bề mặt | Trạng thái trước | Hành vi hiện tại đã xác minh | Nguồn / Kiểm chứng chính |
|---|---|---|---|
| Admin Overview — Kết nối CSDL *(trước là `Chờ kết nối`)* | Placeholder `Chờ kết nối` | `GET /api/admin/overview` chạy probe độc lập `SELECT 1`, đọc `caller.db.get_bind().dialect.name` và đo độ trễ thực (`select1LatencyMs`, vd `0.19 ms`–`0.27 ms`). Mất DB trả `Mất kết nối` và giá trị đếm `None` (`—` / `Không có dữ liệu`) thay cho `0` giả | `backend/app/accounts/router.py`, `AdminWorkspaceView.tsx`, `admin-db-panel.png`, `admin-db-unavailable.png` |
| Admin Overview — Lược đồ Alembic & Pool *(trước là `Chờ kết nối`)* | Placeholder `Chờ kết nối` | Tra cứu động head Alembic qua `ScriptDirectory` (`_resolve_alembic_script_head()` → `a4d7e2b9c5f1`, `alembicHead`, `alembicUpToDate`), báo `dbPoolSupported`: SQLite hiển thị `Không áp dụng pool (SQLite)`, PostgreSQL trả `dbPool` thực | `backend/app/accounts/router.py`, `AdminWorkspaceView.tsx`, `test_product_completion_postgres.py` |
| Admin Overview — Kho dữ liệu học tập *(trước là `Chờ kết nối`)* | Placeholder `Chờ kết nối` | Hiển thị số đếm thực từ CSDL (`cachedProblemsCount`, `totalSavedSimulations`, `totalSharedSimulations`, `totalHistoryEntries`, `totalActiveSessions`) và chuyển sang `—` khi bảng lỗi thay vì giả `0` | `backend/app/accounts/router.py`, `test_product_completion_admin.py` |
| Admin Overview — Email & OCR cục bộ *(trước là `Chờ kết nối`)* | Placeholder `Chờ kết nối` | Hợp đồng `emailReadiness` 5 khóa + `emailDiagnostics` (`warnings`, `publicAppUrlConfigured`, `otpSecretConfigured`, `resendApiKeyPresent`) + probe `localOcrAvailable` thực | `backend/app/accounts/{mailer.py,router.py}`, `AdminWorkspaceView.tsx`, `admin-settings-service.png` |
| Admin Overview — 4 KPI Tổng quan & Hàng chờ Giáo viên | Đã có một phần | Tổng tài khoản theo vai trò, yêu cầu giáo viên chờ duyệt, lượt phân tích hôm nay / 7 ngày, trạng thái hệ thống (`Chế độ kiểm thử` / `Bảo trì` / `Chuẩn`) | `admin-overview.png`, `AdminWorkspaceView.tsx` |
| Admin Cài đặt hệ thống (`PUT /api/admin/settings`) | Thiếu enforce | Lưu bền & thực thi `studentDailyLimit`, `teacherDailyLimit`, `guestTrialLimit` (`0..20`), `allowNewRegistrations` (`403` công khai, Admin tạo `200`), `maintenanceMode` (`503` user thường trên auth/analysis/library/shares; Admin mở lại bình thường; `/api/health` & `/api/auth/me` phản ánh `maintenanceMode`) | `backend/app/accounts/router.py`, `backend/app/main.py`, `ProblemInput.tsx`, `test_product_completion_admin.py`, `e2e_matrix` |
| Admin Tài khoản & Hạn mức (`PATCH /api/admin/users/:id`) | Chưa siết validation / bonus | `AdminUpdateUserBody` kiểm chặt `422` (chặn `bool`/kiểu sai, `dailyLimit`/`customDailyLimit`: `1..1000`, `tokenCap`: `1000..10000000`, `bonusQuotaToday`: `0..500` tự reset theo ngày UTC), sửa hồ sơ inline, tạo user, bulk CSV & kích hoạt theo lô | `backend/app/accounts/router.py`, `AdminWorkspaceView.tsx`, `admin-accounts.png`, `test_product_completion_admin.py` |
| Admin Nhật ký quản trị & Thống kê (`#admin-audit-logs`, Thống kê) | Thiếu tìm kiếm/lọc & race guard | Bổ sung tìm kiếm, lọc mức độ/thao tác, phân trang, `AbortController` chống race khi chuyển nhanh tab | `AdminWorkspaceView.tsx`, `admin-audit-logs.png`, `perf_after_final` |
| Resend & Vòng đời tài khoản (Đăng ký, Đăng nhập, OTP, Khôi phục MK) | Chưa có trần ngày & phân biệt lỗi dây chuyền | Bổ sung `EMAIL_MAX_PER_DAY` (trượt 24h), `is_definite_non_delivery` (chỉ hoàn slot + thu hồi token khi chắc chắn chưa phát `PROVIDER_RATE_LIMITED`/`400/401/403/404/422`; giữ slot & token khi `PROVIDER_TIMEOUT`/`NETWORK`/`TRANSPORT_EXCEPTION`/`5xx`), `MAX_PASSWORD_LENGTH`, anti-enumeration, lock bản ghi | `backend/app/accounts/{mailer.py,passwords.py,router.py,service.py}`, `email-unconfigured.png`, `test_product_completion_auth_resend.py`, `test_auth_account_recovery.py`, `test_auth_otp_security.py` |
| Khôi phục phiên, Lưu nháp, Trạng thái Backend trên Workspace | Rơi nháp khi đóng tab / cache health kẹt / `/history` đóng sidebar | `flushDraftText` trên `beforeunload`/`visibilitychange`/unmount, xóa cache `/api/health` ngay khi `!res.ok` + `resetHealthCache()` khi auth đổi, tự mở rộng sidebar `/history`, hiển thị `#composer-server-status-notice` (offline & bảo trì) | `history.ts`, `llm/client.ts`, `auth.ts`, `ProblemInput.tsx`, `LeftSidebar.tsx`, `product-completion-reliability.test.ts`, `workspace-backend-unavailable.png` |
| Shared Viewer `/s/:shareId` & Tương tác Workspace 3D | Chunk `/s/:id` kéo thừa, hover raycast tái cấp phát | Preload `LazySharedSimulationView` trên `/s/:shareId`, tách `scene3d-validate.ts` khỏi `scene3d-model.ts`/`chart.ts`/`metadata.ts`, tái sử dụng `THREE.Raycaster`/`Vector2` + `cancelHoverRaf()` + guard `ev.buttons !== 0` | `App.tsx`, `scene3d-validate.ts`, `scene3d-view.tsx`, `shared-viewer.png`, `profile_shared_workspace.json` |
| Adaptive Illustration Display (`svg-illustration/2@2.1`) | Đã đóng ở chiến dịch trước | Giữ nguyên vẹn `0` WebGL trên Library, `CACHE_VERSION = "166"`, `11` SVG mẫu và các module SS2/SLM nghiên cứu | `illustration-mode.test.tsx`, `library-saved-illustration.test.tsx`, `library-view-illustration-integration.test.tsx`, `e2e_matrix` |

---

## 2. Xác minh Admin, Resend & Vòng đời Tài khoản (Security & Concurrency)

- **Admin Overview & CSDL thực:** Probe `SELECT 1` dùng `caller.db.get_bind().dialect.name` độc lập; head Alembic giải động qua `ScriptDirectory` (`a4d7e2b9c5f1`); SQLite đặt `dbPoolSupported=false`; lỗi đọc bảng đếm trả `None` (không hiển thị `0` giả).
- **Maintenance Mode & Registration Toggle:** Đã kiểm chứng end-to-end cả backend (`pytest`) lẫn UI Playwright (`e2e_matrix`): bật `maintenanceMode=true` trả `503` cho học sinh trên đăng nhập/tài nguyên, Admin vẫn thao tác và tắt lại `200`, composer hiển thị banner bảo trì; tắt `allowNewRegistrations=false` chặn `/api/auth/register` (`403`) trong khi `POST /api/admin/users` vẫn tạo được (`200`).
- **Quota & Concurrency Email (`mailer.py`):**
  - `_reserve_volume_slot` kiểm tra đồng thời 3 cửa sổ trượt (`EMAIL_MAX_PER_RECIPIENT_PER_HOUR=5`, `EMAIL_MAX_PER_HOUR=200`, `EMAIL_MAX_PER_DAY=100` trượt `86400s`) dưới `_VOLUME_LOCK`, được kiểm thử đồng thời đa luồng trong `test_product_completion_auth_resend.py`.
  - `_release_volume_slot` chỉ hoàn slot và thu hồi token khi `is_definite_non_delivery(result)` là `True` (`unavailable`, `throttled`, `PROVIDER_RATE_LIMITED`, `PROVIDER_HTTP_400/401/403/404/422`). Các lỗi đường truyền mơ hồ (`PROVIDER_TIMEOUT`, `PROVIDER_NETWORK_ERROR`, `TRANSPORT_EXCEPTION`, `PROVIDER_HTTP_5xx`) **giữ nguyên slot và token**.
  - **Giới hạn kiến trúc đa worker (Multi-worker caveat):** Bộ đếm `_RECIPIENT_SENDS`, `_GLOBAL_SENDS` và `_GLOBAL_DAILY_SENDS` lưu trong bộ nhớ tiến trình (`RAM`, `per-worker`). Cấu hình 1 worker Uvicorn đảm bảo chính xác tuyệt đối; triển khai đa worker yêu cầu bộ đếm dùng chung PostgreSQL/Redis.
- **Resend Live Verification:** `backend/scripts/email_smoke_test.py --check` (`EMAIL_ENABLED=false`, `ALGOSIM_DISABLE_DOTENV=1`) chạy an toàn ở chế độ chỉ đọc và trả JSON `available: false` (`issues: ["EMAIL_DISABLED", "RESEND_API_KEY_MISSING", "EMAIL_FROM_INVALID"]`, exit code `1` đúng hợp đồng `out.get("available")`). Không thực hiện `--send` (`0` thư thật gửi ra ngoài): **`RESEND_LIVE_VERIFICATION_NOT_RUN`** (`BLOCKED_PENDING_OWNER_RECIPIENT_AND_CAP`).
- **Account Lifecycle:** Đăng ký, đăng nhập, đăng xuất, xác minh email / OTP, quên mật khẩu, giới hạn độ dài mật khẩu (`MAX_PASSWORD_LENGTH`), chống dò tài khoản (`anti-enumeration`), khôi phục nháp và phiên sau auth (`post-auth-restoration.ts`), và cô lập dữ liệu chéo tài khoản đều đã vượt qua cả SQLite và PostgreSQL 16.6.

---

## 3. Kiểm chứng PostgreSQL 16.6 (`21 / 21` PASS)

Thực thi bằng PostgreSQL 16.6 (`ALGOSIM_PG16_BIN`, `pytest -q -m postgres`): **`21 passed, 16001 deselected, 0 failed, 0 skipped` trong `274.06s` (`0:04:34`)**.

1. `tests/geometry/test_step_editor_integration_closure.py::test_step_edit_postgres_migration_handoff_live_container`
2. `tests/geometry/test_step_editor_integration_closure.py::test_postgres_real_step_editor_end_to_end_persistence_restart_and_rollback`
3. `tests/test_database_safety_closure.py::test_b4_postgres16_full_matrix_and_mid_migration_atomic_rollback`
4. `tests/test_owner_scope_resolution.py::test_option_b_postgres16_20_table_legacy_retention_and_step_edit_isolation`
5. `tests/test_personal_library_concurrency_pg.py::test_ac5_headers_solid_family_inference_and_cross_account_isolation`
6. `tests/test_personal_library_concurrency_pg.py::test_ac5_controlled_save_vs_revoke_race_and_admin_teacher_delete_at_rest_scrub`
7. `tests/test_personal_library_concurrency_pg.py::test_ac5_save_unsave_vs_lru_delete_and_rename_reopen_races`
8. `tests/test_personal_library_concurrency_pg.py::test_ac5_capacity_99_100_101_duplicate_retry_and_admin_delete_race`
9. `tests/test_personal_library_concurrency_pg.py::test_af3_new_dp2_history_delete_concurrency_matrix`
10. `tests/test_postgres_axo_history_migration.py::test_axo_migrations_and_history_api_on_postgres`
11. `tests/test_postgres_integration.py::test_postgres_migrate_persist_reconnect`
12. `tests/test_postgres_integration.py::test_postgres_admin_audit_log_32bit_and_schema_guard`
13. `tests/test_postgres_integration.py::test_postgres_upgrade_rehearsal_c7e3a1f9d2b4_to_sharing`
14. `tests/test_pre_merge_release_acceptance.py::test_gate_a2_postgres16_drift_and_partial_migration_guards`
15. `tests/test_pre_merge_risk_closure.py::test_p0_postgres16_stamp_drift_and_schema_catalog_parity`
16. `tests/test_product_completion_postgres.py::test_pg16_library_illustrations_batch_and_idor`
17. `tests/test_product_completion_postgres.py::test_pg16_account_recovery_for_update_concurrency_and_parity`
18. `tests/test_product_completion_postgres.py::test_pg16_admin_overview_db_probe_settings_and_user_quota`
19. `tests/test_simulation_sharing_postgres.py::test_pg16_concurrent_share_create_deduplicates_single_active_row`
20. `tests/test_simulation_sharing_postgres.py::test_pg16_camera_pose_3dp_normalization_and_intentional_revision_fork`
21. `tests/test_simulation_sharing_postgres.py::test_pg16_account_isolation_and_status_codes_200_404_410`

---

## 4. Tối ưu hóa & Đo lường Hiệu năng Frontend (Before vs After Final)

### A. Kích thước Asset Production (`frontend/dist/assets`)

| Asset / Chunk | Before Raw | Mid (Pre-Headroom) Raw | After Final Raw (Gzip) | So với Before |
|---|---|---|---|---|
| `entry.js` (`index-_ccpHBKX.js`) | `557,159 B` | `559,603 B` | **`498,343 B`** (`141,506 B` gz) | **`-58,816 B` (`-10.56%`), dư `64,857 B` dưới trần `563,200 B` (550 KiB)** |
| `entry.css` (`index-stTgvIIg.css`) | `67,982 B` | `67,982 B` | `67,982 B` (`11,601 B` gz) | `0 B` |
| `load-app-styles-DBRLgrfE.css` | `428,710 B` | `403,663 B` | **`403,663 B`** (`63,193 B` gz) | **`-25,047 B`** |
| `ProblemInput-CjkVpPsY.js` | `128,719 B` | `124,040 B` | **`119,530 B`** (`35,403 B` gz) | **`-9,189 B`** |
| `LeftSidebar-ChmEJdSO.js` | `44,443 B` | `41,707 B` | **`41,707 B`** (`11,510 B` gz) | **`-2,736 B`** |
| `SimulationWorkspace-Cjv8FnnS.js` | `845,875 B` | `844,701 B` | `845,076 B` (`257,276 B` gz) | `-799 B` |
| `vendor-three-DHULwKLh.js` | `568,241 B` | — | `568,241 B` (`142,621 B` gz) | Lazy theo Workspace/Share |
| `SharedSimulationView-ryOHU7ej.js` | — | — | `2,749 B` (`1,423 B` gz) | Preload sớm trên `/s/:shareId` |
| `offline-catalog-DS6Rl-5j.js` / `PhotoProblemDialog-DYIvvVyv.js` | Gộp | `5,972 B` / `5,510 B` | `5,972 B` / `5,510 B` | Tách tải lười hoàn toàn |

> Đã xác minh trên bundle `dist/`: `scene3d-model.ts`, `scene3d-chart.ts` và `scene3d-metadata.ts` không còn có mặt trong `index-_ccpHBKX.js`, chỉ giữ `scene3d-validate.ts` thuần nhẹ.

### B. Kết quả tải Route (Desktop Cold/Warm & Mobile 4x CPU / Slow 4G)

| Route / Nhóm | Before JS / Ready (Cold) | After Final JS / Ready (Cold) | Ghi chú |
|---|---|---|---|
| Desktop `/` Landing | `557,159 B` / `1,501.97 ms` (`FCP 540 ms`) | **`498,343 B`** / `1,454.42 ms` (`FCP 496 ms`, Warm `1,052.15 ms` / `FCP 136 ms`) | `-58,816 B`, `0` Long Tasks, `0` errors |
| Desktop `/app` Workspace | `741,714 B` / `1,410.77 ms` (`FCP 512 ms`, `ltTotal 63 ms`) | **`673,837 B`** / `1,363.01 ms` (`FCP 476 ms`, `ltTotal 0 ms`, Warm `1,029.88 ms`) | **`-67,877 B` (`-9.2%`)**, `0` Long Tasks, `0` WebGL |
| Desktop `/library` | `986,307 B` / `1,134.14 ms` / `webgl=0` | `987,211 B` / `1,154.73 ms` / `webgl=0` | `0` WebGL, `0` errors |
| Desktop `/history` | `741,714 B` / `1,148.08 ms` | **`673,837 B`** / `1,077.78 ms` (`FCP 100 ms`) | `-67,877 B` |
| Desktop Auth (`/login`, `/forgot-password`, `/verify-email`, `/register`) | `607,152 B` / `1,301–1,322 ms` | **`548,700 B`** / `1,270–1,317 ms` | `-58,452 B` (`-9.6%`) |
| Desktop `/admin` | `733,607 B` / `1,047.30 ms` | **`690,360 B`** / `1,301.78 ms` (`FCP 84 ms`) | `-43,247 B` |
| Desktop `/s/:shareId` | `3,002,285 B` JS (`17` reqs) / `1,988.79 ms` (`LCP 1,620 ms`) | **`2,239,586 B` JS (`16` reqs)** / `1,904.40 ms` (`LCP 1,544 ms`, Warm `1,366.06 ms` / `LCP 1,012 ms`) | **`-762,699 B` (`-25.4%`) JS** |
| Mobile 4x `/s/:shareId` (single / 3-run median) | `12,668.08 ms` (`FCP 2,348 ms`, `LCP 11,148 ms`) | **`10,461.61 ms`** single / **`10,592.84 ms`** 3-run median (`FCP 2,240 ms`, `LCP 9,364 ms`) | Cải thiện `~2.1–2.2s`; `0` errors |
| Nhập 25 ký tự liên tục | `total 627.39 ms`, `avgKey 12.47 ms`, `maxKey 63.57 ms` | **`total 427.78 ms`**, **`avgKey 4.33 ms`**, **`maxKey 7.31 ms`** | **`-88.5%` spike**, `0` Long Tasks |
| Chuyển tab Library `Đã lưu` | `91.98 ms` (`0` WebGL) | **`43.65 ms`** (`0` WebGL) | `-52.5%` |

### C. Phân rã 3 lần chạy `/s/:shareId` (Mobile 4x CPU / Slow 4G — Median)

1. Tải HTML + entry `index-_ccpHBKX.js` (`498.6 kB` transfer) → `domContentLoaded`: **`2,035.1 ms`**, `FCP`: **`2,240 ms`**.
2. Gọi `GET /api/shares/:shareId`: `apiShareRespMs` **`2,721.2 ms`** → hoàn tất giải mã JSON (`apiShareJsonDoneMs`): **`3,568.5 ms`**.
3. Tải song song `SimulationWorkspace-Cjv8FnnS.js` (`845.4 kB`) + `vendor-three-DHULwKLh.js` (`568.5 kB`) mất `~4.8–5.4s` trên Slow 4G → khởi tạo WebGL (`webglCreatedMs`): **`9,259.5 ms`** → khung hình 3D đầu (`first3dFrameMs`): **`10,457.7 ms`** (`LCP`: **`9,364 ms`**, `readyMedian`: **`10,592.84 ms`**, `memoryUsed`: `20.69 MB`, `longTaskTotal`: `2,537 ms`).
   - *Quy kết bottleneck trung thực:* trên Slow 4G, nút thắt chính còn lại nằm ở thời gian tải & parse gói Three.js + `SimulationWorkspace` (`~1.41 MB` raw); tách thêm lõi 3D nặng ngoài đường quan trọng được ghi nhận cho tối ưu tiếp theo nếu cần hạ tiếp dưới 5s trên Slow 4G.

### D. Baseline Độ trễ Tương tác Workspace (Tách biệt `input → visible frame` trong trang vs Playwright CDP)

Đo qua probe `requestAnimationFrame` gắn trực tiếp lên `canvas` / `window` / `document` trên `/s/:shareId` (`1440×900`):
- **Hover sweep (16 điểm):** `inPageVisibleFrameMs median = 18.1 ms` (`hoverHitObserved: true`, `hoverClearedOnLeave: true`, `hoverClearAfterDrag: true`)
- **Camera rotate drag (kéo quỹ đạo):** `median = 33.1 ms` (mẫu `15.4–41.3 ms`)
- **Zoom wheel:** `median = 27.2 ms`
- **Playback toggle:** `median = 36.9 ms`
- **Tool popover open/close (`#btn-display-pop`):** `median = 31.45 ms`
- **Viewport resize (`1440↔1024`):** `median = 63.8 ms`
- **Tap object center:** `median = 378.9 ms` *(gồm cập nhật đồng bộ bảng chi tiết/quan hệ và re-render chọn)*
- **Step prev/next (4 bước):** `median = 392.2 ms` (`overflowPx: 0`)

---

## 5. Tổng hợp Kiểm thử Hồi quy, E2E Đa trình duyệt & Thẩm định Ảnh chụp

- **Frontend Production Build (`tsc -b && vite build`):** `PASS` (`exit 0`, `dist/assets/index-_ccpHBKX.js` = `498,343 B`, `gzip = 141,506 B`).
- **Full Frontend Vitest:** **`216 / 216` files PASSED, `2,460 / 2,460` tests PASSED** (`0` failed, `0` skipped, `153.32s`).
- **Illustration Mode Vitest:** **`3 / 3` files PASSED, `32 / 32` tests PASSED** (`0` WebGL on Library, `6.37s`).
- **Backend 18 SQLite Suites (`-m "not postgres"`):** **`218 passed, 3 deselected, 0 failed, 0 skipped`** (`555.36s`).
- **PostgreSQL 16.6 (`pytest -q -m postgres`):** **`21 passed, 16001 deselected, 0 failed, 0 skipped`** (`274.06s`).
- **Email Smoke Check (`backend/scripts/email_smoke_test.py --check`, `EMAIL_ENABLED=false`):** chạy an toàn chế độ chỉ đọc (`available: false`, exit `1` đúng hợp đồng khi tắt mail, `0` live Resend calls).
- **Playwright E2E Matrix (3 browsers × 7 viewports × 8 routes + luồng trạng thái):**
  - Browsers: `chromium`, `firefox`, `webkit`
  - Viewports (`7`): `1440x900`, `1366x768`, `1024x768`, `768x1024`, `390x844`, `320x568`, `844x390`
  - Routes (`8`): `/`, `/login`, `/forgot-password`, `/register`, `/app`, `/library`, `/s/<shareId>`, `/admin`
  - Tổng cộng **`168` ô ma trận: `FAILURES: 0`, `MAX_OVERFLOW: 0 px`, `pageErrors: 0`**, bao gồm luồng Admin Maintenance Mode (`503` học sinh → bật banner composer → Admin tắt lại `200`), Admin DB unavailable fallback (`—`), Recovery unavailable banner, Library `16` SVG & `0` WebGL canvas, và `/history` mở sẵn sidebar.
- **Danh mục 15 ảnh chụp ưu tiên đã kiểm thị giác trực tiếp (không tràn ngang, đúng bảng màu Notion nhẹ, tiếng Việt rõ ràng):**
  1. `admin-overview.png` · 2. `admin-db-panel.png` · 3. `admin-settings-service.png` · 4. `admin-settings-quotas.png` · 5. `admin-accounts.png` · 6. `admin-audit-logs.png` · 7. `admin-db-unavailable.png` · 8. `email-unconfigured.png` · 9. `workspace-backend-unavailable.png` · 10. `shared-viewer.png` · 11. `mobile-390-landing.png` · 12. `mobile-390-workspace.png` · 13. `mobile-320-workspace.png` · 14. `ipad-768-admin.png` · 15. `ipad-768-shared.png`.
- **Dọn dẹp máy chủ đánh giá & DB tạm:** Đã tắt cả 2 daemon (`:8000` & `:3000`), xóa `pfc_eval.sqlite3` qua `pfc_db_helper.py cleanup`, xác nhận `PORTS_LISTENING=0` và `EVAL_DB_EXISTS=False`.

---

## 6. Định hướng UX Tương lai & Danh sách Tệp Phát hành (Release Allowlist)

- **Future UX Preservation (`interactive-geometry-exploration`):** Đã ghi nhận vào [`docs/ROADMAP.md`](../../../ROADMAP.md) §8 với trạng thái `DEFERRED_BY_OWNER — BACKEND_RESEARCH_IN_PROGRESS` (Direct Manipulation, Smart Object Picking đa phương thức touch/mouse/pen, kéo giữ ràng buộc Exact Kernel qua SS2, gợi ý ngữ cảnh ngắn, giữ tooltip hiện tại, tạm hoãn bỏ thẻ bên phải, giữ nguyên thanh công cụ 3D).
- **Release Allowlist (chỉ trong `wt-product-completion`, nhánh `feat/product-functional-completion`):**
  - **Backend app & script (`7`):** `backend/app/accounts/{email_templates.py,mailer.py,passwords.py,router.py,service.py}`, `backend/app/main.py`, `backend/scripts/email_smoke_test.py`.
  - **Backend tests (`17` — `14` sửa + `3` mới):** `backend/tests/{test_product_completion_admin.py,test_product_completion_auth_resend.py,test_product_completion_postgres.py,test_account_lifecycle_regression.py,test_admin_notifications_and_activation.py,test_auth_otp_security.py,test_library_illustrations.py,test_owner_scope_resolution.py,test_personal_library.py,test_personal_library_concurrency_pg.py,test_postgres_integration.py,test_pre_merge_release_acceptance.py,test_pre_merge_risk_closure.py,test_route_trace_json_safe.py,test_simulation_sharing.py,test_simulation_sharing_postgres.py}`, `backend/tests/geometry/test_step_editor_integration_closure.py`.
  - **Frontend source & tests (`34` — `31` sửa + `3` mới):** `frontend/src/{App.tsx,components/AccountSettingsModal.tsx,components/AdminWorkspaceView.tsx,components/AuthPageView.tsx,components/AxoScrollbar.tsx,components/LeftSidebar.tsx,components/LibraryView.tsx,components/ProblemInput.tsx,components/SessionCard.tsx,components/SimulationWorkspace.tsx,components/TopNav.tsx,components/VerificationCodeInput.tsx,components/WorkspaceTabBar.tsx,components/auth-account-recovery.test.tsx,components/icons.tsx,components/landing/LandingHowItWorks.tsx,components/landing/landing-geometry-data.ts,components/landing/useLandingReveal.ts,data/sample-catalog-meta.ts,data/sample-loader.ts,llm/client.ts,simulations/domains/geometry/scene3d-metadata.ts,simulations/domains/geometry/scene3d-model.ts,simulations/domains/geometry/scene3d-validate.ts,simulations/domains/geometry/scene3d-view.tsx,simulations/domains/semantic/index.ts,state/auth.ts,state/construction-step-edits.ts,state/history.ts,state/post-auth-restoration.ts,state/product-completion-reliability.test.ts,state/sharing.ts,state/store.ts,styles/global.css}`.
  - **Docs & Evidence (`8`):** `docs/{CLASSROOM_AUTH_CONTRACT.md,CODE_INDEX.md,EVIDENCE_INDEX.md,OPERATIONS.md,ROADMAP.md}`, `docs/architecture/VERCEL_FRONTEND_DEPLOYMENT_RUNBOOK.md`, `docs/evaluation/geometry/runs/product-functional-completion/{REPORT.md,run.json}`.

---

## 7. Hạn chế còn lại (Honest Remaining Limitations)

1. **`RESEND_LIVE_VERIFICATION_NOT_RUN` (`BLOCKED_PENDING_OWNER_RECIPIENT_AND_CAP`):** Cần địa chỉ người nhận thật và trần lượt gửi do Owner chỉ định nếu muốn thực hiện smoke send qua Resend ngoài kiểm thử tự động/chẩn đoán read-only.
2. **Multi-worker Quota Counters:** Giới hạn `EMAIL_MAX_PER_HOUR` / `EMAIL_MAX_PER_DAY` / `EMAIL_MAX_PER_RECIPIENT_PER_HOUR` và rate-limit auth dùng bộ đếm RAM theo tiến trình; chỉ chạy 1 worker Uvicorn trên VPS hoặc nâng cấp lên store dùng chung khi scale đa worker.
3. **Mobile Slow 4G `/s/:shareId` (~10.5s):** Dù đã cắt `-762,699 B` (`-25.4%`) tải JS và preload sớm chunk Viewer, tổng gói Three.js + Workspace (`~1.41 MB` raw) vẫn mất ~5s tải mạng trên Slow 4G.
4. **Interactive Geometry Exploration:** Thuộc wave tương lai (`DEFERRED_BY_OWNER — BACKEND_RESEARCH_IN_PROGRESS`), phụ thuộc hoàn thiện hợp đồng **SS2**.
