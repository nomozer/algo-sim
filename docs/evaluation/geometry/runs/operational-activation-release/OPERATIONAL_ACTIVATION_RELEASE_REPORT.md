# Operational Activation & Controlled Release Report (`operational-activation-release`)

**Task Slug:** `operational-activation-release`
**Run Directory:** `docs/evaluation/geometry/runs/operational-activation-release/`
**Branch:** `main` (`5b1ebeddb`, `+40` commits ahead of `origin/main` `d482ae988` at campaign start — **NOT pushed**)
**Protected Core Architecture:** **0 files modified** (`backend/app/ai/`, `backend/app/simulation/`, `backend/experimental/`, `backend/app/main.py`, `backend/cache_identity.lock.json`, `frontend/src/simulations/`, `frontend/src/styles/global.css`)
**Phase D.2 Closure Verdict:** **`PHASE_D2_COMPLETE_WITH_DOCUMENTED_LIMITATIONS`**
**Overall Operational Verdict:** **`OPERATIONAL_ACTIVATION_PARTIAL_WITH_OWNER_BLOCKERS`**

---

## 1. Tóm tắt Điều hành (Executive Summary)

Chiến dịch `operational-activation-release` đã chấm dứt phạm vi phát triển Backend lõi của session hiện tại, bàn giao đầy đủ kết quả và giới hạn Phase D.2 cho hai session Backend song song, bảo vệ an toàn tuyệt đối hai worktree đang hoạt động, hoàn tất toàn bộ chuẩn bị/diễn tập vận hành không phá hủy (publication safety forensics, release compatibility, read-only PG16 real-DB clone backup/restore/migration rehearsal, Resend readiness audit, auth/RBAC/lifecycle backend regression, live Playwright viewport/bundle audit và full frontend regression), đồng thời giữ nguyên 100% các cổng phê duyệt thuộc thẩm quyền Owner mà không tự giả lập hay vượt rào.

---

## 2. Bảo vệ Phiên Song Song & Bàn Giao Backend Lõi (P0–P2)

- **Kiểm tra Git & tiến trình (`PARALLEL_SESSION_OWNERSHIP_RECEIPT.json`):** `main` sạch trên file tracked, `0` lock/rebase/merge; ghi nhận tiến trình agent `claude` (`PID 8464`) và worktree `dynamic-construction-planner-model2` (`feat/geometry-capability-expansion`, vừa tiến từ `eb020ee9d -> b1ccecd70`, `CACHE_VERSION 161`, `1` thay đổi chưa commit) cùng `simulation-intent-slm-recovery` (`feat/axo-coordinated-hybrid-integration`, `0ce3514a3`, `CACHE_VERSION 163`, `34` thay đổi chưa commit) đang hoạt động thực tế. Tuyệt đối **0** chỉnh sửa lên bất kỳ worktree hay module lõi nào.
- **Đóng Phase D.2 & Bàn giao ([`BACKEND_CORE_HANDOFF.md`](BACKEND_CORE_HANDOFF.md)):** Đóng chính thức `targeted-runtime-optimization` với verdict **`PHASE_D2_COMPLETE_WITH_DOCUMENTED_LIMITATIONS`**, liệt kê đầy đủ `12` commit D.2, bề mặt tích hợp `main.py` / `registry.py` / `local_geometry_parser.py` / `CACHE_VERSION` (`158` trên `main` vs `161`/`163` trên nhánh song song), bộ regression cần giữ, và các giới hạn bàn giao sang D.3 (Model 1 grounding ceiling, `INSUFFICIENT_SUCCESSFUL_WORKLOAD`, CPU latency `3.79 s`, GPU chưa cấp phát binary, GIL single-worker `c=4..16`, distributed single-flight/rate-limit, Dynamic Planner).

---

## 3. Publication Safety, GitHub & Tương thích Vercel (P3, P5, P6)

- **Phân tích 2 blob mới trong `origin/main..HEAD` ([`PUBLICATION_SAFETY_DISPOSITION.json`](PUBLICATION_SAFETY_DISPOSITION.json)):**
  - `backend/tests/test_d2_db_session_and_cache_opt.py` (`blob=e54d592fab8848a9df9a715c7e459328cfce3385`, line `46`, commit `3941753d3`, `HARDCODED_PASSWORD`)
  - `backend/tests/test_d2_single_flight.py` (`blob=326ec938d885667ce01f7063187e7ce55bb1a4ce`, line `211`, commit `bc7a43436`, `HARDCODED_PASSWORD`)
  - Đã xác minh programmatically: cả 2 đều là fixture tổng hợp thuần unit-test (`matches_backend_env_secret=false`, không dùng ngoài test, đã làm sạch tiến tới ở `fc311b237` nên `HEAD` = `0` vi phạm mới). Đã lập template ngoại lệ sẵn (vẫn để `PENDING_OWNER_DECISION`), không rewrite lịch sử Git.
- **Phân loại 96 phát hiện lịch sử `--head`:** `1` `SYNTHETIC_SECRET` (`BEARER_TOKEN` trong `SECRET_SCAN.json`) + `95` `PY_TRACEBACK` trên `16` log kiểm thử cũ (`100%` đã tồn tại sẵn trên `origin/main`, `0` credential thật, `0` PII). `publication_exceptions.json` không bị tự ý sửa.
- **Tương thích Production (`RELEASE_COMPATIBILITY_RECEIPT.json` & `GIT_SYNCHRONIZATION_RECEIPT.json`):**
  - `https://hoclieu.tech/` trả `HTTP 200 HTML` (bản build cũ `/assets/index-CJn0ttY1.js` từ `origin/main`), trong khi `https://hoclieu.tech/api/health` và `/api/auth/recovery-status` trả `HTTP 404 X-Vercel-Error: NOT_FOUND` (`BACKEND_DEPLOYMENT_PENDING`).
  - Push `main` sẽ tự kích hoạt Vercel deploy frontend mới khi backend production chưa online. Do đó **giữ `pushed = false` (`BLOCKED`)** chờ Owner xử lý đồng bộ publication disposition, V16, và tách deploy Vercel / deploy backend trước.

---

## 4. Khám Phá PostgreSQL Thật & Diễn Tập Backup/Restore/Migration Cô Lập (P7–P10)

Sử dụng container cô lập `ops-pg-clone-rehearsal` (`127.0.0.1:47439`) gắn `algo-sim_pgdata` ở chế độ **chỉ đọc tuyệt đối `:ro`** (đối chiếu checkpoint trước & sau đều nguyên vẹn `0/227A060`, `algo-sim-db-1` giữ `Exited (0)`):

- **Hiện trạng DB thật `algosim` (`DATABASE_BACKUP_RESTORE_RECEIPT.json`):** PostgreSQL `16.16`, **`16` bảng** (`users = 10` [8 student, 2 teacher, **0 admin**], `user_account_meta = 0`, `auth_sessions = 1141`, `classrooms = 1`, `assignments = 1`, `class_memberships = 2`, `practice_sessions = 1`, `simulation_cache = 4`, `simulation_patterns = 9`), Revision **`a1c7e4b90d52`**, **chưa có** `learning_history_entries` & `email_verifications`, nhưng đã tồn tại 5 bảng `admin_analysis_telemetry`, `admin_audit_logs`, `admin_system_settings`, `analysis_usage_ledger`, `user_account_meta`.
- **Diễn tập Backup & Restore (`DATABASE_BACKUP_RESTORE_RECEIPT.json`):** `pg_dump -Fc` trong container (`136,255` B, `146` mục TOC) -> `docker cp` -> khớp SHA-256 `769f07a4e196c666…` -> `pg_restore` vào `algosim_restored`: **`100%` khớp cấu trúc, khóa ngoại (`12`) và toàn bộ số dòng**.
- **Diễn tập Đường Nâng cấp Chính xác (`DATABASE_MIGRATION_RECEIPT.json`):**
  - Preflight ban đầu báo `exit 23 PARTIAL_MIGRATION_PRE_EXISTING_OBJECT` và `alembic upgrade c4e8a91b2f03` bị `env.py` chặn `SCHEMA_DRIFT_DETECTED`.
  - Diễn tập thành công chuỗi chuẩn xác: áp dụng DDL của `c4e8a91b2f03` (`learning_history_entries` + 2 index) trong 1 transaction -> `alembic stamp --purge e437149641fa` (xác nhận parity) -> `migration_preflight.py --startup --json` **`exit 0` (`SAFE_NO_DESTRUCTIVE_OPERATIONS`)** -> `alembic upgrade head` -> `c7e3a1f9d2b4` -> `alembic check` = **`No new upgrade operations detected.`** (`23` bảng, `16` FK, bảo toàn `100%` dòng dữ liệu và 5 bảng Classroom cũ).
- **Admin thật (`ADMIN_ACTIVATION_RECEIPT.json`):** `manage_admin.py --check` trên clone thật (cả trước & sau diễn tập) báo `adminCount = 0`, `diagnosis = ADMIN_NOT_CREATED`, `configuredUsername = admin`, `envAdminPasswordPresent = true`, `configuredEmailEnv = null` (chưa đặt `ADMIN_EMAIL` trong `backend/.env`). Thực thi thật vẫn giữ **`PENDING_OWNER_APPROVAL`**.

---

## 5. Sẵn sàng Resend & Cổng Kiểm Thử Email Thật (P11–P12)

- **Kiểm tra cấu hình (`RESEND_CONFIGURATION_RECEIPT.json`):** `email_smoke_test.py --check` trả `exit 0`, `provider = "resend"`, `enabled = true`, `available = true`, `issues = []`, `senderDomain = "mail.hoclieu.tech"`, `publicAppUrl = "http://localhost:3000"`, `resendApiKeyPresent = true`; khóa `RESEND_API_KEY` không lộ trong frontend hay `.env.example`. (`polish-backend` cố ý giữ `EMAIL_ENABLED=false` để cô lập preview.)
- **Gửi thử thật (`LIVE_EMAIL_SMOKE_RECEIPT.json`):** **`0` email thật được gửi**; trạng thái `O15 = PENDING_OWNER_APPROVAL` và `O16 = PENDING_OWNER_APPROVAL` cho đến khi Owner chỉ định người nhận được phép và cho phép tái tạo `algo-sim-backend-1`.

---

## 6. Xác thực, RBAC, Frontend & Bảo toàn Nghiên cứu (P13–P22)

- **Backend Application Regression (`AUTH_LIFECYCLE_ACCEPTANCE_RECEIPT.json`, `SECURITY_RBAC_RECEIPT.json`):**
  - Suite A (SQLite): **`225 passed, 1 deselected`** (`test_auth_api`, `test_auth_account_recovery`, `test_account_lifecycle_regression`, `test_admin_bulk_actions`, `test_admin_notifications_and_activation`, `test_v28_admin_account`, `test_model2_access_control`, `test_analysis_usage_ledger`, `test_analyze_idempotency`, `test_d2_db_session_and_cache_opt`, `test_d2_single_flight`, `test_database_safety_closure`, `test_hybrid_route_d_cache_and_rollback`, `test_api`).
  - Suite B1 (Security / History / Drift / Release contracts): **`67 passed, 3 deselected`**.
  - Suite B2 (Isolated PG16 `-m postgres`): **`4 passed, 23 deselected`**.
  - Kiểm toán đủ 7 vai trò (`Guest`, `Student`, `Pending Teacher`, `Active Teacher`, `Pending Activation`, `Suspended`, `Admin`), CSRF origin guard, CORS, rate limiting, token atomic single-use, và policy Model 2 (`AXO_DYNAMIC_CONSTRUCTION_MODE = "off"`, `MODEL_STATUS = "MODEL_NOT_TRAINED"`).
- **Frontend Audit & Regression (`FRONTEND_REGRESSION_RECEIPT.json`, `EXISTING_FEATURE_AUDIT.json`):**
  - `npx tsc -b && npm run build`: **PASS (`5.56 s`)**, `dist/index.html` `0` eager Three.js.
  - Full Vitest: **`199/199` files · `2,352/2,352` tests PASS** · `npm audit --omit=dev`: **`0` vulnerabilities**.
  - Live Playwright trên `http://localhost:3000`: **`5/5` route phi-mô-phỏng `0` eager Three.js runtime bundles**, **`12/12` viewport checks PASS** (gồm `320×700`, `844×390`, `390×844`, `360×800`, `768×1024`, `1440×900` trên Simulation, `/library`, `/app`, `overflowX = 0`, `overlapPx = 0`, `CLS = 0`, **`0` WebGL canvas remounts** across resizes, unauthenticated `/admin` fail-closed). *(Ghi nhận trung thực: re-login Admin trực tiếp trên container preview không chạy vì mật khẩu preview cô lập không lưu trong `backend/.env`.)*
  - Kiểm kê P17 (`EXISTING_FEATURE_AUDIT.json`): `0` `REGRESSION_FOUND`; các luồng email thật (`Verify Email`, `Forgot Password`, `Reset Password`, `Activate Account`) được phân loại trung thực là `CONFIGURATION_REQUIRED` trên stack thật (PASS ở mock/preview), và backend `hoclieu.tech/api/*` là `BACKEND_CONTRACT_BLOCKED`.
- **Research & Cache Governance (`RESEARCH_PRESERVATION_RECEIPT.json`):** `lock_cache_identity.py --verify` PASS (`CACHE_VERSION 158`), `freeze_evaluation_candidate.py --verify` & `--verify-historical` PASS (`fc311b237`, `133` files), governance & Docs IA pytests **`86/86` PASS**, `0` diff trên vùng Backend lõi.

---

## 7. Bảng Cổng Nghiệm Thu O01–O25 (Final Acceptance Gates)

| Gate | Hạng mục | Trạng thái | Bằng chứng / Ghi chú |
|---|---|---|---|
| **O01** | Repository ownership verified | **PASS** | [`PARALLEL_SESSION_OWNERSHIP_RECEIPT.json`](PARALLEL_SESSION_OWNERSHIP_RECEIPT.json) |
| **O02** | Parallel sessions protected | **PASS** | `4` worktrees (2 live `b1ccecd70` & `0ce3514a3`) nguyên vẹn 100% |
| **O03** | Core architecture unchanged | **PASS** | `git diff 5b1ebeddb..HEAD -- backend/app/ai backend/app/simulation backend/experimental backend/cache_identity.lock.json` rỗng |
| **O04** | Backend handoff completed | **PASS** | [`BACKEND_CORE_HANDOFF.md`](BACKEND_CORE_HANDOFF.md) (`PHASE_D2_COMPLETE_WITH_DOCUMENTED_LIMITATIONS`) |
| **O05** | Publication findings classified | **PASS** | [`PUBLICATION_SAFETY_DISPOSITION.json`](PUBLICATION_SAFETY_DISPOSITION.json) (2 test blobs + 96 historical blobs) |
| **O06** | Publication dispositions approved | **PENDING_OWNER_APPROVAL** | 2 blob mới + 96 lịch sử chưa được Owner ký `APPROVED_BY_USER` |
| **O07** | Frontend acceptance verified | **PENDING_OWNER_APPROVAL** | Kỹ thuật Playwright/Vitest PASS ([`FRONTEND_REGRESSION_RECEIPT.json`](FRONTEND_REGRESSION_RECEIPT.json)); V16 chờ Owner duyệt |
| **O08** | Release compatibility verified | **PASS** | [`RELEASE_COMPATIBILITY_RECEIPT.json`](RELEASE_COMPATIBILITY_RECEIPT.json) (xác định `https://hoclieu.tech/api/health` -> `404 BACKEND_DEPLOYMENT_PENDING`) |
| **O09** | GitHub main synchronized | **BLOCKED** | [`GIT_SYNCHRONIZATION_RECEIPT.json`](GIT_SYNCHRONIZATION_RECEIPT.json) (`pushed: false`; bị chặn bởi O06, O07, O08 & chờ lệnh Owner) |
| **O10** | Database target verified | **PASS** | `algo-sim-db-1` / `algo-sim_pgdata` xác minh trên clone `:ro` (`a1c7e4b90d52`, `16` bảng, `10` users) |
| **O11** | Backup and restore verified | **PENDING_OWNER_APPROVAL** | Diễn tập trên clone `:ro` PASS (`136,255` B, SHA-256 match); backup trực tiếp trước migrate chờ Owner |
| **O12** | Actual migration verified | **PENDING_OWNER_APPROVAL** | Diễn tập lộ trình `c4e8a91b2f03` + stamp `e437149641fa` + `upgrade head` -> `c7e3a1f9d2b4` + `alembic check` PASS; DB thật chưa migrate |
| **O13** | Admin account operational | **PENDING_OWNER_APPROVAL** | Real DB `adminCount = 0` (`ADMIN_NOT_CREATED`); preview Admin & test suites PASS |
| **O14** | Resend configuration valid | **PASS** | [`RESEND_CONFIGURATION_RECEIPT.json`](RESEND_CONFIGURATION_RECEIPT.json) (`--check` exit `0`, `mail.hoclieu.tech`) |
| **O15** | Live email provider accepted | **PENDING_OWNER_APPROVAL** | [`LIVE_EMAIL_SMOKE_RECEIPT.json`](LIVE_EMAIL_SMOKE_RECEIPT.json) (`0` email đã gửi; chờ Owner cấp recipient & duyệt `--send`) |
| **O16** | Inbox delivery confirmed | **PENDING_OWNER_APPROVAL** | Phụ thuộc O15 + Owner xác nhận inbox |
| **O17** | Registration lifecycle verified | **PENDING_OWNER_APPROVAL** | Mock/Backend suites PASS (`225/225`); end-to-end real inbox chờ O12/O15/O16 + P16 policy Owner |
| **O18** | Password recovery verified | **PENDING_OWNER_APPROVAL** | Mock/Backend suites PASS; end-to-end real inbox chờ O12/O15/O16 |
| **O19** | Account activation verified | **PENDING_OWNER_APPROVAL** | Mock/PG16 suites PASS; end-to-end real inbox chờ O12/O15/O16 |
| **O20** | Admin functions verified | **PASS** | [`AUTH_LIFECYCLE_ACCEPTANCE_RECEIPT.json`](AUTH_LIFECYCLE_ACCEPTANCE_RECEIPT.json) & [`EXISTING_FEATURE_AUDIT.json`](EXISTING_FEATURE_AUDIT.json) (API/UI/PG/CSV/notifications PASS; live DB cần O12) |
| **O21** | Existing feature audit completed | **PASS** | [`EXISTING_FEATURE_AUDIT.json`](EXISTING_FEATURE_AUDIT.json) |
| **O22** | RBAC/security preserved | **PASS** | [`SECURITY_RBAC_RECEIPT.json`](SECURITY_RBAC_RECEIPT.json) (7 vai trò, CSRF/CORS, Model 2 policy) |
| **O23** | Frontend regression passed | **PASS** | `tsc -b`, `vite build`, `199/199` Vitest (`2,352` tests), Playwright 12/12, `0` npm vuln |
| **O24** | Research governance preserved | **PASS** | [`RESEARCH_PRESERVATION_RECEIPT.json`](RESEARCH_PRESERVATION_RECEIPT.json) (`CACHE_VERSION 158`, `fc311b237`, `86/86` governance/IA PASS) |
| **O25** | Final Git state verified | **PASS** | Allowlist commits sạch trên `main` cục bộ, `0` secret, `check_publication_safety --head` không thêm lỗi mới |

---

## 8. Final Verdicts (Chỉ Công Bố Trạng Thái Có Bằng Chứng)

- **`BACKEND_CORE_HANDOFF_COMPLETE`**
- **`PARALLEL_SESSION_ISOLATION_PRESERVED`**
- **`CORE_GEOMETRY_ARCHITECTURE_PRESERVED`**
- **`EXISTING_PRODUCT_FUNCTIONS_VERIFIED`** *(trong phạm vi mock/preview & mã nguồn; chức năng email thật giữ `CONFIGURATION_REQUIRED`)*
- **`DESIGN_FREEZE_PRESERVED`**
- **`RESEARCH_CANDIDATE_PRESERVED`**
- **Tổng thể chiến dịch:** **`OPERATIONAL_ACTIVATION_PARTIAL_WITH_OWNER_BLOCKERS`**

*(Không tự tuyên bố `PUBLICATION_SAFETY_CLEARED`, `GITHUB_MAIN_SYNCHRONIZED`, `LOCAL_DATABASE_ACTIVATED`, `ADMIN_ACCOUNT_OPERATIONAL`, `RESEND_LIVE_EMAIL_VERIFIED`, `EMAIL_DELIVERY_CONFIRMED`, hay `READY_FOR_PRODUCT_FEATURE_DEVELOPMENT` cho tới khi Owner xử lý checklist tại [`OWNER_APPROVAL_CHECKLIST.md`](OWNER_APPROVAL_CHECKLIST.md).)*
