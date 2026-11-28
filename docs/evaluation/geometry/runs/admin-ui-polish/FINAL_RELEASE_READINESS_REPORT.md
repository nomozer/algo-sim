# Phase B — Final Acceptance, Git Integration & Release Readiness Report

- **Task Slug:** `admin-ui-polish`
- **Branch:** `main` (commit trực tiếp trên `main`, không tạo branch/worktree/PR mới, không rewrite lịch sử)
- **Baseline trước Phase B:** `HEAD == origin/main == d482ae988c6fdbdb359c4328dba5210a663a228e`
- **Product Source Commit SHA:** `6d44c62ca9c76b17c3cbdcf965790a7b01ca71fd`
- **Integrated Research Candidate Governance Commit SHA:** `4d4a7e2a80d4a92472bc6903206604e10bbb48f2`
- **Evidence Commit Role:** `SELF` *(báo cáo và receipt không tự tham chiếu SHA commit của chính nó)*
- **Target Verdicts (chỉ gán đúng trạng thái đã chứng minh):**
  - `FINAL_DESIGN_PRESERVATION_VERIFIED`: **PASS**
  - `ADMIN_AUTH_SECURITY_REVIEW_COMPLETE`: **PASS**
  - `FINAL_REGRESSION_VERIFIED`: **PASS** (`196/196` / `2,335` Frontend + `15,285` unique Backend + `0` prod vulnerabilities + Playwright `overallPass: true`)
  - `GIT_INTEGRATION_LOCAL_COMPLETE`: **PASS** (5 product/governance commits đã xác minh + Commit 6 evidence)
  - `INTEGRATED_RESEARCH_CANDIDATE_REGISTERED`: **PASS** (`4d4a7e2a8`, `tree_hash = 6184f7a70fa91692…`, `CACHE_VERSION = 158`, `core_evaluation_changed = []`)
  - `RELEASE_COMPATIBILITY_VERIFIED`: **BLOCKED (`GIT_LOCAL_COMMITTED_PUSH_BLOCKED_DEPLOYMENT_COMPATIBILITY`)** — `https://hoclieu.tech` đang là static Vercel SPA với `/api/*` trả `404 NOT_FOUND` (`BACKEND_DEPLOYMENT_PENDING`), đồng thời `V16 = PENDING_OWNER_APPROVAL`
  - `MAIN_PUSH_COMPLETE`: **BLOCKED (`GIT_LOCAL_COMMITTED_PUSH_BLOCKED_DEPLOYMENT_COMPATIBILITY`)** — giữ an toàn toàn bộ commit trên local `main`, chưa push `origin/main`
  - `LOCAL_RUNTIME_ACTIVATION_READY`: **PASS (Runbook Ready; Execution Pending Owner Action)** — xem [`LOCAL_RUNTIME_ACTIVATION_RUNBOOK.md`](LOCAL_RUNTIME_ACTIVATION_RUNBOOK.md)
- **Policy & Operational Statuses (bảo toàn trung thực, không tự phát hành `PRODUCTION_READY`, `BACKEND_PERFORMANCE_COMPLETE` hay `FULL_GEMINI_REPLACEMENT_COMPLETE`):**
  - `V16 = PENDING_OWNER_APPROVAL`
  - `LEGACY_EMAIL_VERIFICATION_POLICY_PENDING_OWNER_DECISION`
  - `LOCAL_DATABASE_MIGRATION_PENDING_OWNER_APPROVAL`
  - `LOCAL_ADMIN_SETUP_PENDING_OWNER_ACTION`
  - `REAL_EMAIL_RUNTIME_RECREATION_AND_SMOKE_PENDING_OWNER_ACTION`
  - `BACKEND_DEPLOYMENT_PENDING`
  - `LIVE_EVALUATION_PENDING_AUTHORIZATION`

---

## 1. Trạng Thái Git Ban Đầu và Cuối

| Hạng mục | Trước Phase B | Sau Phase B (Local `main`) |
|---|---|---|
| Branch | `main` | `main` |
| `HEAD` | `d482ae988c6fdbdb359c4328dba5210a663a228e` | Commit 5 governance `4d4a7e2a80d4a92472bc6903206604e10bbb48f2` + Commit 6 evidence (`SELF`) |
| `origin/main` | `d482ae988c6fdbdb359c4328dba5210a663a228e` (`git fetch origin --prune`: `0` ahead / `0` behind) | `d482ae988c6fdbdb359c4328dba5210a663a228e` (**chưa push** do cổng tương thích & V16) |
| Locks / Rebase / Merge | `MERGE_HEAD=False`, `REBASE_HEAD=False`, `CHERRY_PICK_HEAD=False`, `index.lock=False` | Sạch hoàn toàn, `0` history rewrite |
| Vùng mã sản phẩm (`backend/app`, `backend/alembic`, `backend/tests`, `frontend`, `docs/CODE_INDEX.md`) | `32` tracked modified + `4` untracked | **`""` (sạch 100% — toàn bộ đã vào Commits 1–4)** |

---

## 2. Quyền Sở Hữu Thay Đổi & Phân Tách Phiên Song Song

- **Thuộc sở hữu `admin-ui-polish` (đã kiểm toán và commit có kiểm soát):** `40` tệp mã/test/index (Commits 1–4) + `10` tệp quản trị candidate (Commit 5) + bộ bằng chứng chuẩn hóa cuối cùng (Commit 6).
- **Ngoài phạm vi / thuộc phiên khác — TUYỆT ĐỐI KHÔNG CHẠM, KHÔNG STAGE, KHÔNG XÓA:**
  - `docs/evaluation/geometry/runs/post-merge-cleanup-closure/` (báo cáo dọn dẹp cũ `2026-11-20`, `main_commit: bc6ff5e33`).
  - `4` worktree của các phiên song song dưới `.superpowers/worktrees/` (`dynamic-construction-planner-model2`, `local-first-geometry-understanding`, `model1-text-capability-performance`, `simulation-intent-slm-recovery` — phát hiện tiến trình Python đang chạy `check_publication_safety.py` bên trong `simulation-intent-slm-recovery`, tách biệt hoàn toàn khỏi `main`).
  - Container/CSDL thật của Owner (`algo-sim-db-1`, `algo-sim-backend-1`, volume `pgdata`, `backend/.env`, `backend/algosim.db`).
- **Artifacts dung lượng lớn loại trừ khỏi Git theo §12 (giữ nguyên trên đĩa cục bộ để Owner xem khi cần):**
  - `hero_auth_motion/auth_route_transitions_trace.zip` (`6.56 MB`) — trong khi video chuyển động nhẹ `hero_auth_motion/auth_route_transitions.webm` (`888.4 kB`) **được commit** để lưu bằng chứng chuyển động.
  - `14` thư mục ảnh chụp trung gian của các vòng trước (`~16 MB`) — chỉ commit `3` bộ ảnh nghiệm thu cuối cùng (`before_hero_auth`, `after_hero_auth`, `after_alignment`, tổng `2.61 MB`) và các receipt/báo cáo chuẩn hóa.

---

## 3. Kiểm Toán Toàn Bộ Thay Đổi Tích Lũy Theo Nhóm Chức Năng (§5)

Quét tự động toàn bộ `40` tệp nguồn/test xác nhận: `0` `console.log`/`debugger`, `0` bí mật/API key thật, `0` mock/fixture lọt vào runtime thật, `0` `@keyframes` trùng lặp, `0` dependency mới (`npm audit --omit=dev` = `0` lỗ hổng).

| Nhóm Commit | Đường dẫn tệp | Chức năng & Nguồn gốc | Phụ thuộc chính | Kiểm thử | Rủi ro |
|---|---|---|---|---|---|
| **Commit 1** (`2414e6c8b`) | `backend/alembic/versions/c7e3a1f9d2b4_admin_notifications_and_activation_meta.py` | Migration cộng thêm `admin_notification_states` & 3 cột activation/epoch trên `user_account_meta` | `b6d2f0a8c4e1`, `classroom_models.py` | PG16 full-chain + partial + `alembic check` PASS | Thấp (chỉ cộng thêm, không phá hủy) |
| **Commit 1** | `backend/app/persistence/classroom_models.py` | ORM `AdminNotificationState` + 3 cột `UserAccountMeta` | `c7e3a1f9d2b4` | `test_migration_drift.py`, `test_database_safety_closure.py` | Thấp |
| **Commit 1** | `backend/app/accounts/{email_templates,mailer,tokens}.py` | Mẫu thư kích hoạt (không chứa mật khẩu tạm), purpose `account_activation` (TTL 72h), atomic consume | `router.py` | `test_admin_notifications_and_activation.py`, `test_auth_account_recovery.py` | Trung bình (security-critical, đã audit) |
| **Commit 1** | `backend/app/accounts/router.py` | API thông báo bền vững, bulk lock/unlock/delete/quota/activation, `/auth/activate`, bảo vệ Admin duy nhất & lock→unlock `pending_activation` | `classroom_models.py`, `tokens.py`, `mailer.py` | `109` targeted + `2,035` non-geometry + PG16 concurrency | Trung bình (đã vá 2 lỗ hổng biên ở Phase B) |
| **Commit 1** | `backend/tests/{test_admin_bulk_actions,test_admin_notifications_and_activation,test_auth_account_recovery,test_database_safety_closure,test_postgres_axo_history_migration,test_pre_merge_release_acceptance,test_pre_merge_risk_closure}.py` + `geometry/test_step_editor_integration_closure.py` | Phủ hồi quy bảo mật, bulk transaction, PG16 concurrency & cập nhật mốc head `c7e3a1f9d2b4` (`23` bảng) | `router.py`, `c7e3a1f9d2b4` | Toàn bộ PASS (`0` failed) | Thấp |
| **Commit 2** (`d769094d9`) | `frontend/src/styles/tokens.css`, `GeometricIllustrations.tsx`, `LandingHeroV14.tsx`, `LandingFooter.tsx`, `landing.css`, `landing-footer-layout.test.tsx`, `landing-hero-visual-lifecycle.test.tsx`, `docs/CODE_INDEX.md` | 4 motion tokens chuẩn, thư viện SVG hình học trực giao dùng chung (`2.20 kB` gzip), 3 hình phụ bất đối xứng cho Hero & Footer | Không phụ thuộc WebGL/Three.js | Vitest + Playwright 9 viewports + 4 zoom + bundle isolation PASS | Rất thấp |
| **Commit 3** (`99983ff1c`) | `frontend/src/state/{auth,store}.ts`, `App.tsx`, `AxoErrorExperience.tsx`, `AuthPageView.tsx`, `shell-base.css`, `global.css`, `auth-account-recovery.test.tsx` | Route `/activate`, kích hoạt/xác minh/khôi phục email, logo icon-only `36/32px`, minh họa 3 khối Đăng ký, sửa CLS gốc (`0.0000`), đồng bộ hover link & chuyển tiếp thẻ `200ms` | `tokens.css`, `GeometricIllustrations.tsx`, API Auth | Vitest + Playwright motion video/trace + production CLS `0.0000` | Thấp (scoped CSS `.auth-standalone-shell`) |
| **Commit 4** (`6d44c62ca`) | `frontend/src/components/{AdminWorkspaceView,LeftSidebar,TopNav,HistoryView,ProblemInput}.tsx` + 5 tệp test (`admin-functional-refinement`, `LeftSidebar.v9_2`, `header-sidebar-icon-alignment`, `phase-b-views`, `class-coverage`) | Ổn định Admin UI (modal, toast, filter, checkbox, bulk menu, notification bell, Import Wizard, System Settings, `aria-current="page"` trên Admin Sidebar) | `global.css`, `state/auth.ts`, `state/store.ts`, API Admin | Vitest `196/196` + Playwright Final Acceptance `overallPass: true` | Thấp |
| **Commit 5** (`4d4a7e2a8`) | `EVALUATION_CANDIDATE.json`, 3 pending C21 templates, `prior-EVALUATION_CANDIDATE-9385d4965.json`, `pending_template_refresh.json`, `candidate_lineage.json`, `logs/prior-*.template.json` | Đăng ký Integrated Research Candidate chính thức bằng công cụ chuẩn | Commit 4 `6d44c62ca` | `freeze --verify`, `--verify-historical`, `lock_cache_identity`, `214` governance tests PASS | Rất thấp |

---

## 4. Các Lỗi Thực Sự Phát Hiện và Xử Lý Trong Phase B

1. **Điều tra điểm nghi vấn `preserve_admin_accounts_1440.png` (§4 — Admin Sidebar Active State):**
   - **Chẩn đoán bằng pixel & live Chromium (`systematic-debugging`):** Đo pixel ảnh cũ cho thấy `Tổng quan = rgb(242, 248, 253)` và `Tài khoản = rgb(243, 248, 254)` — đúng điểm nội suy 50% của `transition: background-color 0.12s ease` giữa `#e6f1fc` `(230, 241, 252)` và `#ffffff` `(255, 255, 255)` do script chụp trước không chờ `>120ms` sau `click()`. Khi di chuyển con trỏ khỏi Sidebar và đợi transition kết thúc (`260ms`), **chỉ duy nhất 1 mục có `.is-active` và nền `rgb(230, 241, 252)`** trên cả 4 tab (`overview`, `accounts`, `analytics`, `audit`), hover mục không chọn chỉ đổi sang nền xám trung tính `rgb(246, 245, 244)`.
   - **Cải thiện tối thiểu không đổi 1 pixel thiết kế:** Bổ sung `aria-current={adminTab === "..." ? "page" : undefined}` lên đúng 4 nút `.admin-sb-item` trong [`AdminWorkspaceView.tsx`](../../../../frontend/src/components/AdminWorkspaceView.tsx) và chụp lại [`preserve_admin_accounts_1440.png`](screenshots/after_hero_auth/preserve_admin_accounts_1440.png) ở trạng thái ổn định.
2. **Lỗ hổng bảo vệ Admin duy nhất (`security-audit` — `backend/app/accounts/router.py:2476`):**
   - **Phát hiện:** `PATCH /api/admin/users/{user_id}` trước đó chỉ chặn `status="suspended"` đối với Admin duy nhất, chưa chặn `status="pending_activation"` hoặc `status="pending_teacher"`. Nếu bị gọi với `pending_activation`, Admin duy nhất sẽ mất phiên ngay tại `get_caller`, bị chặn `403` ở `/auth/login` và bị từ chối ở `/auth/activate` (tự khóa vĩnh viễn).
   - **Khắc phục:** Chặn mọi chuyển trạng thái `("suspended", "pending_activation", "pending_teacher")` trên Admin duy nhất (`HTTP 400`), đồng thời thu hồi phiên (`_revoke_user_sessions`) khi chuyển tài khoản thường sang `pending_activation`.
3. **Lỗ hổng bỏ qua bước kích hoạt email qua vòng khóa→mở khóa (`security-audit` — `backend/app/accounts/router.py:2465 & :2688`):**
   - **Phát hiện:** Khi mở khóa (`isSuspended: false` đơn lẻ hoặc `POST /api/admin/users/bulk` với `action="unlock"`) một tài khoản nhập CSV đang có `must_change_password=True`, hệ thống trước đó đặt thẳng `status="active"`/`"verified"`, vô tình bỏ qua bắt buộc kích hoạt qua liên kết email.
   - **Khắc phục:** Khôi phục về `"pending_activation"` khi `u.must_change_password` vẫn là `True`; khóa cứng cả 2 bản vá bằng test mới `test_sole_admin_status_protection_and_unlock_preserves_pending_activation` trong [`test_admin_notifications_and_activation.py`](../../../../backend/tests/test_admin_notifications_and_activation.py).
4. **3 test hợp đồng mốc Alembic head cũ bị phát hiện khi chạy full Backend regression (§8):**
   - Cập nhật mốc head từ `b6d2f0a8c4e1` → `c7e3a1f9d2b4` (và `22 → 23` / `17 → 18` bảng do thêm `admin_notification_states`) tại `test_pre_merge_release_acceptance.py`, `test_pre_merge_risk_closure.py`, `geometry/test_step_editor_integration_closure.py`, và `test_postgres_axo_history_migration.py`.

---

## 5. Kết Quả Hồi Quy Toàn Phần Frontend & Backend (§8 — Không Đếm Trùng)

Chi tiết máy đọc được lưu tại [`final_regression_receipt.json`](final_regression_receipt.json):

| Hạng mục | Nguồn kết quả | Lệnh / Phạm vi | Kết quả thực đo | Trạng thái |
|---|---|---|---|---|
| Frontend TypeScript + Build | **Chạy mới Phase B** | `npx tsc -b && npm run build` | `0` lỗi, `5.04s`, `vendor-three` (`568.24 kB`) cô lập 100% | **PASS** |
| Frontend Full Vitest | **Chạy mới Phase B** | `npx vitest run --testTimeout=15000` | **`196/196` files, `2,335/2,335` tests PASS** (`105.37s`) | **PASS** |
| Frontend Prod Security Audit | **Chạy mới Phase B** | `npm audit --omit=dev --json` | `0` vulnerabilities trên `12` prod dependencies | **PASS** |
| Backend Targeted Auth/Admin/Migration | **Chạy mới Phase B** *(tập con P2)* | `7` tệp Auth/Admin/Bulk/Safety/Drift | `109` passed, `0` failed (`98.85s`) | **PASS** |
| Backend Partition 2 (Non-Geometry) | **Chạy mới Phase B** | `pytest -q tests/ --ignore=tests/geometry` + rerun `pre_merge` (`12`) & `candidate` | **`2,035` unique passed, `0` failed** (`2` skipped, `7` deselected) | **PASS** |
| Backend Partition 1 (Geometry) | **Chạy mới Phase B** | `pytest -q tests/geometry/` + rerun `step_editor` (`9`) & 4 file governance (`214` tổng) | **`13,248` unique passed, `0` failed** (`6` skipped, `3` deselected, `12` xfailed) | **PASS** |
| Backend Opt-in PostgreSQL 16 | **Chạy mới Phase B** | `pytest -q -m postgres tests/test_postgres_integration.py` | **`2` passed, `0` failed** (`18.60s`) | **PASS** |
| **Tổng Backend duy nhất** | **Chạy mới Phase B** | Partition 1 + Partition 2 + Postgres opt-in | **`15,285` passed, `0` failed** | **PASS** |
| Playwright Final Acceptance | **Chạy mới Phase B** | [`phase_b_playwright_acceptance.json`](phase_b_playwright_acceptance.json) | `overallPass: true`, `9/9` viewports `0px` overflow, `0` console/page errors, F5 notification persistence PASS, Admin Sidebar `aria-current="page"` PASS | **PASS** |
| Motion Video, Trace & Prod CLS | **Kế thừa Phase A (còn nguyên hiệu lực)** | [`hero_auth_after_diagnostics.json`](hero_auth_after_diagnostics.json) + [`auth_route_transitions.webm`](hero_auth_motion/auth_route_transitions.webm) | `overallPass: true`, `6/6` contracts PASS, CLS `/login` `0.0000` (cold & afterNav), `/register` `0.0000`, `/login 390` `0.0001` | **PASS** |

---

## 6. Diễn Tập PostgreSQL 16 Full-Chain, Partial Migration & Safe Backup/Restore (§10)

Thực thi trên 3 CSDL dùng một lần (`rehearsal_pb_clean`, `rehearsal_pb_partial`, `rehearsal_pb_restored`) bên trong container cô lập `polish-pg` — **không chạm CSDL thật `algo-sim-db-1` hay `admin_polish_db`** ([`pg_migration_rehearsal_receipt.json`](pg_migration_rehearsal_receipt.json)):

- **Chuỗi migration & Single Head:** `10` revisions tuyến tính từ `<base> → 72095b7dd318 → … → b6d2f0a8c4e1 → c7e3a1f9d2b4 (head)` (`singleHead: true`).
- **Clean Full-Chain Upgrade:** `migration_preflight.py --startup` exit `0` → `alembic upgrade head` (`c7e3a1f9d2b4`) → `alembic check`: `"No new upgrade operations detected."`.
- **Partial-Migration Rehearsal (mô phỏng trạng thái CSDL Docker cũ bị kẹt ở `a1c7e4b90d52`):**
  - Preflight chặn an toàn (`exit 23`, giữ nguyên 5 bảng Classroom di sản).
  - Sau đối soát parity (`stamp --purge e437149641fa` exit `0`), preflight trả `exit 0` và nâng cấp mượt qua `9c4d8e2b7a10 → f8a2c41d9e05 → b6d2f0a8c4e1 → c7e3a1f9d2b4`.
  - Xác nhận khóa ngoại `admin_notification_states_admin_user_id_fkey` (`ON DELETE CASCADE`, `confdeltype='c'`), chỉ mục `ix_admin_notif_states_admin_dismissed`, và 3 cột `activation_invite_sent_at`, `activation_invite_status`, `teacher_request_epoch`.
- **Safe Backup & Restore (không dùng PowerShell binary pipe):**
  - `pg_dump -Fc -f /tmp/rehearsal_pb.dump` trong container (`80,360 B`) → `docker cp` ra host → đối chiếu 3 mã băm SHA-256 khớp tuyệt đối (`209bcd322f929bd2…`) → `DROP/CREATE DATABASE` sạch → `pg_restore --no-owner --no-privileges` → dấu vân tay dữ liệu trước/sau khớp 100% (`c4b041d8bad0566a…`) + `alembic check` sạch.
- **Kế thừa xác minh đồng thời PG16:** `pg_bulk_transaction_receipts_c7.json` (`5/5` PASS) + `4`-luồng upsert thông báo (`0` lỗi) + `4`-luồng tiêu thụ token kích hoạt (`1` winner duy nhất).

---

## 7. Kiểm Toán Bảo Mật (§6) & Chính Sách Email Tài Khoản Cũ (§7)

### A. Kiểm toán bảo mật Auth, Admin & Secrets (`ADMIN_AUTH_SECURITY_REVIEW_COMPLETE = PASS`)
- **Authentication:** Tất cả các hành động tiêu thụ token (`/api/auth/verify-email`, `/api/auth/reset-password`, `/api/auth/activate`) đều là **POST-only** (truy cập GET trả `405`, không tiêu thụ token); kiểm tra độ mạnh mật khẩu TRƯỚC khi tiêu thụ token; token lưu SHA-256 trong CSDL, cô lập mục đích (`email_verification`, `password_reset`, `account_activation`), giới hạn TTL, tiêu thụ nguyên tử single-use; rate limit trên mọi endpoint công khai; thông báo trung tính chống account enumeration trên `/login` & `/forgot-password`; đổi/đặt lại mật khẩu và kích hoạt đều thu hồi phiên cũ; tài khoản `suspended` và `pending_activation` bị chặn đồng nhất ở `get_caller`, `/auth/login`, `/auth/forgot-password`, `/auth/reset-password` và `check_analyze_quota_and_maintenance`; không gửi mật khẩu qua email và không in token/mật khẩu ra log.
- **Admin:** Mọi endpoint quản trị kiểm `caller.require_admin()` (`401`/`403`); bảo vệ Admin duy nhất trước tạo thêm, nâng/hạ quyền, khóa, chuyển sang `pending_activation`/`pending_teacher`, bật `mustChangePassword`, bulk actions và xóa; thao tác hàng loạt giới hạn tối đa `50`, khóa hàng theo thứ tự `ORDER BY id FOR UPDATE` trên Postgres, rollback toàn transaction khi lỗi FK (`409`); xuất CSV thoát công thức (`=`, `+`, `-`, `@`, `\t`, `\r`) qua `_csv_safe_cell` và `Cache-Control: no-store`; `admin_notification_states` tách biệt hoàn toàn trạng thái đọc/ẩn của thông báo với danh sách hồ sơ chờ duyệt giáo viên.
- **Secrets & Publication Safety:** Toàn bộ 5 commit đã quét `0` secret hits (`0` `.env`, `0` Resend/Gemini key, `0` mật khẩu thật, `0` cookie/token). Ghi nhận nền lịch sử: `check_publication_safety.py --head` báo `96` ngoại lệ `PENDING_OWNER_DECISION` đã tồn tại từ các run nghiên cứu cũ trước Phase B (`0` vi phạm mới do `admin-ui-polish`).

### B. Chính sách xác minh email tài khoản cũ (`LEGACY_EMAIL_VERIFICATION_POLICY_PENDING_OWNER_DECISION`)
- **Đề xuất chính sách trình Owner phê duyệt:**
  1. Tài khoản đăng ký mới phải xác minh quyền sở hữu email theo chính sách được duyệt.
  2. Tài khoản nhập từ CSV/Excel phải hoàn tất `/activate` trước khi đăng nhập (đã thực thi chặt ở backend/frontend).
  3. Tài khoản cũ chưa xác minh chỉ hiển thị nhắc xác minh, **không** tự đánh dấu đã xác minh và **không** tự động khóa hàng loạt.
  4. Không gửi lại email xác minh ở mọi lần đăng nhập cho tài khoản đã xác minh (đã thực thi: trả `status="verified"`).
  5. Admin giữ cơ chế provisioning/recovery riêng qua `manage_admin.py` (đã thực thi: trả `not_applicable`).
- **Điểm chưa thống nhất thực tế được ghi nhận trung thực (không tự ý đổi policy trước quyết định Owner):** Trong `backend/app/accounts/router.py` (`login()` dòng 1147), khi `EMAIL_ENABLED=true`, nếu một tài khoản cũ chưa xác minh đăng nhập và chưa có token xác minh còn hạn (hết cooldown), backend hiện **tự động xếp hàng gửi 1 thư xác minh** thay vì chỉ trả lời nhắc và chờ người dùng chủ động nhấn "Gửi lại". Tài khoản cũ vẫn đăng nhập bình thường (không hard-block). Đề nghị Owner chốt ở Phase C xem có giữ hành vi tự gửi 1 lần khi chưa có token còn hạn hay chuyển sang chỉ gửi khi người dùng nhấn nút.

---

## 8. Trạng Thái V16 — Owner Visual Acceptance (§13)

- **Trạng thái hiện hành:** **`V16 = PENDING_OWNER_APPROVAL`** (không tự gán `PASS`).
- **Phân tách 3 mức độ xác minh:**
  1. **Kiểm thử kỹ thuật tự động:** **PASS** (`phase_b_playwright_acceptance.json`, `hero_auth_after_diagnostics.json`, `196/196` Vitest).
  2. **Kiểm tra trực quan ảnh & video bởi Agent:** **PASS** (đã rà soát toàn bộ ảnh Hero/Footer/Auth/Admin bao gồm ảnh [`preserve_admin_accounts_1440.png`](screenshots/after_hero_auth/preserve_admin_accounts_1440.png) đã chụp lại sau khi hết transition `120ms` + video [`auth_route_transitions.webm`](hero_auth_motion/auth_route_transitions.webm)).
  3. **Nghiệm thu trực tiếp của Owner:** **PENDING** — chờ Owner xác nhận trực tiếp trên `http://localhost:3000/`.

---

## 9. Phả Hệ Integrated Research Candidate (§11)

Chi tiết đầy đủ tại [`candidate_lineage.json`](candidate_lineage.json) và [`pending_template_refresh.json`](pending_template_refresh.json):
- **Parent Integrated Candidate:** `9385d496597e309aa355ac60342115c6c6dc3491` (governance `daf84640a`, archived tại [`prior-EVALUATION_CANDIDATE-9385d4965.json`](prior-EVALUATION_CANDIDATE-9385d4965.json), `sha256 = 178bbc817b11e6c2…`).
- **Historical Benchmark Attribution Anchor:** `4978ac01f3240d08ae259d532edcc83c2c5af5e4` (**không** sao chép điểm benchmark lịch sử sang candidate mới; **không** tuyên bố Local SLM đã thay thế hoàn toàn Gemini).
- **Candidate mới đăng ký chính thức (Commit 5 `4d4a7e2a8`):**
  - Source & Product Commit: `6d44c62ca9c76b17c3cbdcf965790a7b01ca71fd` (`cay_lam_viec_sach = true`)
  - Manifest SHA-256: `bc176eec5e89b0c08e221e358225a016a1c034b1601e15558db2c63523f6a7cf`
  - Measured Tree Hash: `6184f7a70fa91692d1602ed81f439ad64862c08ab7da11c4ba55e3dd9e4f27d5` (`130` files)
  - Core Evaluation Impact: **`core_evaluation_changed = []`** (chỉ đổi `5` tệp trong `backend/app/accounts/*` và `backend/app/persistence/classroom_models.py`; giữ nguyên tuyệt đối `CACHE_VERSION 158`, Local Parser, SLM Model 1, Planner, Registry, Exact Kernel, Geometry Engine, Dynamic Construction Planner, Harness, Scorer, Gold datasets và Hybrid runtime default).
  - Kiểm chứng: `lock_cache_identity.py --verify` PASS · `freeze_evaluation_candidate.py --verify` PASS · `--verify-historical` PASS (cả bản hiện tại lẫn `prior-9385d4965`) · 3 mẫu C21 pending giữ nguyên `owner_decision = "PENDING_OWNER_DECISION"`, `paid_project_confirmed = false` · `214/214` test governance PASS.

---

## 10. Danh Sách Commit SHA Trên Local `main` (§12)

Lưu máy đọc tại [`GIT_INTEGRATION_RECEIPT.json`](GIT_INTEGRATION_RECEIPT.json):
1. `2414e6c8b2cf49e86dcde16e53405c8d6d986e42` — `feat(backend): finalize admin notifications, bulk operations, and account activation` (`14` files)
2. `d769094d95c1cc442c1d03bf5d1a54a818de673a` — `feat(landing): add asymmetric hero and footer geometry and shared motion tokens` (`8` files)
3. `99983ff1c5563321460be64e91f6377a37ba5fd6` — `feat(auth): finalize account activation, email verification, icon-only shell, and motion` (`8` files)
4. `6d44c62ca9c76b17c3cbdcf965790a7b01ca71fd` — `fix(ui): stabilize admin interactions, shared modal/toast system, and responsive layouts` (`10` files)
5. `4d4a7e2a80d4a92472bc6903206604e10bbb48f2` — `chore(research): register integrated evaluation candidate for admin-ui-polish` (`10` files)
6. Commit 6 (`SELF`) — `docs(evidence): record Phase B release readiness report, receipts, and Phase C runbook`

---

## 11. Trạng Thái Push `origin/main` & Lý Do Chưa Push (§14)

- **Trạng thái:** **`GIT_LOCAL_COMMITTED_PUSH_BLOCKED_DEPLOYMENT_COMPATIBILITY`** (`0` commit được push lên `origin/main`, toàn bộ commit nằm an toàn trên local `main`).
- **2 lý do chặn khách quan ([`release_compatibility_receipt.json`](release_compatibility_receipt.json)):**
  1. `V16 = PENDING_OWNER_APPROVAL` — chưa có xác nhận nghiệm thu thị giác chính thức của Owner.
  2. Push `main` sẽ tự động kích hoạt Vercel production deploy trên `https://hoclieu.tech`, trong khi backend production vẫn là `BACKEND_DEPLOYMENT_PENDING` (`/api/*` trên `hoclieu.tech` trả `HTTP 404 X-Vercel-Error: NOT_FOUND`) và CSDL thật cục bộ chưa migrate lên `c7e3a1f9d2b4`.

---

## 12. Trạng Thái Production Deployment

- **Frontend (`https://hoclieu.tech`, Vercel):** `/`, `/login`, `/activate`, `/admin` trả `HTTP 200 text/html` từ bản deploy trước (`44e7b3a2a`); **chưa deploy** các commit Phase B.
- **Backend Production:** `BACKEND_DEPLOYMENT_PENDING` (`/api/health`, `/api/auth/recovery-status`, `/api/admin/overview` trên `https://hoclieu.tech` trả `HTTP 404 NOT_FOUND`).

---

## 13. Trạng Thái CSDL Thật và Resend (Chỉ Đọc, Không In Secrets)

- **Container thật của Owner:** `algo-sim-db-1` và `algo-sim-backend-1` giữ nguyên trạng thái dừng (`Exited`), **không** chạm volume `pgdata`, **không** chạy migration thật.
- **Tệp `backend/.env` (chỉ kiểm tra hiện diện khóa):** Tồn tại; đã có `GEMINI_API_KEY`, `ADMIN_USERNAME`, `ADMIN_PASSWORD`, `EMAIL_PROVIDER=resend`, `RESEND_API_KEY`, `EMAIL_FROM`, `EMAIL_ENABLED=true`, `EMAIL_VERIFICATION_TOKEN_TTL_MINUTES`, `PASSWORD_RESET_TOKEN_TTL_MINUTES`, `ALGOSIM_PUBLIC_APP_URL`.
- **Trạng thái vận hành giữ nguyên pending:** `LOCAL_DATABASE_MIGRATION_PENDING_OWNER_APPROVAL`, `LOCAL_ADMIN_SETUP_PENDING_OWNER_ACTION`, `REAL_EMAIL_RUNTIME_RECREATION_AND_SMOKE_PENDING_OWNER_ACTION`.

---

## 14. Blocker Còn Tồn Đọng & Chuẩn Bị Giai Đoạn Backend Performance (§16)

### A. Các quyết định/hành động cần từ Owner
1. Nghiệm thu trực tiếp trên localhost và xác nhận **`V16 = PASS`**.
2. Quyết định chính sách **`LEGACY_EMAIL_VERIFICATION_POLICY_PENDING_OWNER_DECISION`** (nhắc bị động vs tự gửi 1 lần khi chưa có token còn hạn).
3. Cho phép thực thi Phase C (`LOCAL_RUNTIME_ACTIVATION_RUNBOOK.md`) trên CSDL/Resend thật, và quyết định thứ tự push `origin/main` (chấp nhận push static-SPA lên Vercel khi `BACKEND_DEPLOYMENT_PENDING`, hay chờ triển khai VPS backend ở `c7e3a1f9d2b4` trước).

### B. Kế hoạch đo lường Backend Performance Phase (chỉ lập kế hoạch — chưa tối ưu, chưa chuyển Rust, chưa gọi AI trả phí)
Sau khi đóng hoàn chỉnh Phase C và phát hành, bước đầu tiên của Backend Performance Phase là **profiling có bằng chứng** (chỉ tái kiến trúc hoặc cân nhắc ngôn ngữ hệ thống khi flamegraph/profiling chứng minh rõ điểm nghẽn):
- **Tầng phân tách cần gắn đồng hồ đo (`p50`, `p95`, throughput, CPU/RAM, cold vs warm, concurrent requests):**
  1. Vietnamese text normalization
  2. Local Parser
  3. Typed Facts extraction (`TypedFactNext /2`)
  4. Local SLM inference (`llama.cpp` GGUF cold/warm RSS & token latency)
  5. Planner (`/26`) & Registry lookup (`/33`)
  6. Exact Kernel (`/24`, `Fraction`/`Radical` Gram metric)
  7. Scene3D serialization & construction continuity
  8. Cache hit/miss (`CACHE_VERSION 158`)
  9. PostgreSQL query latency & N+1 audit (`admin_overview`, history, auth)
  10. Authentication/session/rate-limit overhead & API end-to-end latency.

---

## 15. Hướng Dẫn Phase C — Local Runtime Activation & Kỹ Năng Đã Dùng

- **Runbook thực thi chi tiết từng lệnh (backup an toàn trong container, kiểm SHA-256, xử lý partial migration, recreate backend, đối soát Admin, smoke test Resend & xác minh delivered thực tế, rollback an toàn):** xem [`LOCAL_RUNTIME_ACTIVATION_RUNBOOK.md`](LOCAL_RUNTIME_ACTIVATION_RUNBOOK.md).
- **Danh sách Skill thực sự đã cài và sử dụng trong Phase B:**
  - `using-superpowers`: kiểm soát phạm vi Phase B và thứ tự đọc tài liệu (`AGENTS.md`, `RULES.md`, `OPERATIONS.md`, `FREEZE_VERIFICATION_CONTRACT.md`).
  - `systematic-debugging`: chứng minh bằng pixel RGB + live Chromium rằng `preserve_admin_accounts_1440.png` cũ bị chụp đúng ~60ms giữa transition `120ms`, không phải lỗi hai mục active.
  - `security-audit`: kiểm toán toàn bộ diff `router.py`/`tokens.py`/`email_templates.py`, phát hiện và vá 2 lỗ hổng thực tế (bảo vệ Admin duy nhất trước `pending_activation`/`pending_teacher`, ngăn vượt bước kích hoạt qua chu kỳ lock→unlock) cùng `npm audit --omit=dev` (`0` CVE) và quét secrets (`0` hits).
  - `playwright`: xác minh live toàn bộ tương tác Admin/Landing, F5 notification persistence, 9 viewports và chụp lại `preserve_admin_accounts_1440.png` ổn định.
  - `verification-before-completion`: chạy mới toàn bộ `196/196` Frontend Vitest, `15,285` unique Backend tests, PG16 full-chain + backup/restore rehearsal, `lock_cache_identity`, và `freeze_evaluation_candidate --verify/--verify-historical`.
  - `ponytail`: tránh refactor thừa, giữ bản vá tối giản nhất ở đúng ranh giới lỗi và không nhồi `22 MB` artifact trung gian/trace zip vào Git.

---

## 16. URL Localhost Nghiệm Thu & Trạng Thái Runtime Cuối Cùng

- **Frontend Vite preview (cổng duy nhất, đang chạy `HTTP 200`):**
  - `http://localhost:3000/` (Landing Hero 3 hình phụ + Carousel + Footer)
  - `http://localhost:3000/login` (Đăng nhập + hiệu ứng hover liên kết giống Footer)
  - `http://localhost:3000/register` (Đăng ký + 3 khối minh họa + chuyển tiếp thẻ `200ms`)
  - `http://localhost:3000/forgot`, `http://localhost:3000/reset`, `http://localhost:3000/verify-email`, `http://localhost:3000/activate`
  - `http://localhost:3000/admin` (Admin UI đóng băng + `aria-current="page"`)
- **Lưu ý trung thực về Backend Preview (`127.0.0.1:8000`):** Trong lúc chạy bộ kiểm thử Backend, tiến trình máy chủ nền có một lần restart và Docker Desktop sau đó ngưng phản hồi pipe (`npipe:////./pipe/dockerDesktopLinuxEngine`), nên container `polish-backend` hiện đang tạm ngưng (toàn bộ diễn tập PG16, `test_postgres_integration.py` và Playwright Final Acceptance đều đã hoàn tất PASS trước thời điểm pipe ngắt). Khi Owner mở lại Docker Desktop, chạy `docker start polish-pg polish-backend` (không chạm `algo-sim-db-1`) để kiểm thử đầy đủ đăng nhập/Admin trên `http://localhost:3000/admin` trước khi chốt **V16**.
