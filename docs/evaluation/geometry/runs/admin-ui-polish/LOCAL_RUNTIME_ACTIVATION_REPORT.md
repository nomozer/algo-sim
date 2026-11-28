# Phase C — Local Runtime Activation & Controlled Release Report (`admin-ui-polish`)

> **Nhánh làm việc:** `main` · **Run Directory:** [`docs/evaluation/geometry/runs/admin-ui-polish/`](file:///d:/Documents/projects/algo-sim/docs/evaluation/geometry/runs/admin-ui-polish)
> **Trạng thái nghiệm thu thị giác Owner (V16):** `PENDING_OWNER_APPROVAL` (tuyệt đối không tự phê duyệt).
> **Trạng thái tích hợp Remote (`origin/main`):** `HOLD_MAIN_PUSH` (giữ local `main`, chưa push `origin/main`).
> **Trạng thái kích hoạt DB/Admin/Email thật:** `PENDING_OWNER_APPROVAL` (DB thật `algo-sim-db-1`/`algo-sim_pgdata`, `backend/.env`, Resend thật và Vercel đều **không bị thay đổi**).

---

## 1. Tóm tắt điều hành (Executive Summary)

Phase C đã hoàn tất toàn bộ các hạng mục kỹ thuật, sửa lỗi gốc, kiểm chứng độc lập và chuẩn bị vận hành nằm trong quyền tự chủ an toàn, đồng thời tôn trọng tuyệt đối mọi cổng phê duyệt của Owner:

- **P0 — Khôi phục môi trường preview Docker cô lập & Build lại `polish-backend` sạch:** Khởi động ổn định Docker Engine `29.9.2`, chạy `polish-pg` (`PostgreSQL 16`, `admin_polish_db`), build lại ảnh `algo-sim-backend:polish-preview` từ commit đã ký số `61c37cb00` (`image_id = sha256:fcd6e284…`), xác minh `GET http://127.0.0.1:8000/api/health` (`HTTP 200`, `db = postgresql`, `alembic_revision = c7e3a1f9d2b4`) cùng frontend Vite `http://localhost:3000/` (`HTTP 200`). Hai container thật của Owner (`algo-sim-db-1`, `algo-sim-backend-1`) giữ nguyên trạng thái `Exited (0)` chưa chạm tới.
- **P1 — Sửa triệt để lỗi vòng đời tài khoản (TDD RED → GREEN, 0 migration):** Tách rạch ròi tài khoản nhập chờ kích hoạt (`pending_activation`, neo theo `UserAccountMeta.activation_invite_status ∈ {"not_sent", "accepted", "failed"}`) khỏi tài khoản đang hoạt động bị buộc đổi mật khẩu (`mustChangePassword = True`), đồng thời chặn vượt rào kích hoạt trực tiếp qua `PATCH status="active"|"verified"` bằng `HTTP 409`. Xác minh `19/19` bài kiểm thử vòng đời + xác thực PASS và xác minh thực tế trên PostgreSQL 16 (`polish-backend`).
- **P2 — Kiểm toán chính sách xác minh email:** Giữ nguyên trạng thái `LEGACY_EMAIL_VERIFICATION_POLICY_PENDING_OWNER_DECISION` (không tự ý đổi hành vi trước quyết định Owner); chỉ rõ chính xác điểm chênh lệch giữa mã hiện tại (`router.py:1124-1147` tự xếp hàng gửi lại khi token 24h cũ hết hạn) với đề xuất 6 nhóm của Owner.
- **P3 — Hoàn tất kiểm chứng xác thực & Cài đặt tài khoản (mock transport):** Xác minh đầy đủ ma trận đăng nhập 10 trường hợp, đăng ký → xác minh → đăng nhập, quên/đặt lại mật khẩu (link + nhập mã thủ công, trung tính, hết hạn/sai/đã dùng, kiểm mật khẩu trước khi tiêu thụ token), kích hoạt tài khoản nhập, và Cài đặt tài khoản (`PATCH /api/auth/profile` + `POST /api/auth/password` + bền vững + RBAC).
- **P5 — An toàn xuất bản Git & Tương thích Vercel:** Phân loại đầy đủ toàn bộ `96` ngoại lệ lịch sử trong `check_publication_safety.py --head` (`1` fixture regex giả trong `SECRET_SCAN.json` + `95` khung traceback trong `16` log pytest lịch sử — **100% đã công khai sẵn trên `origin/main`**, `0` bí mật thật, `0` PII, **`0` vi phạm mới từ `admin-ui-polish`** khi quét `--range origin/main..HEAD`). Giữ nguyên chưa push `origin/main` vì còn `V16 = PENDING_OWNER_APPROVAL` và `https://hoclieu.tech/api/*` trả `404` (`BACKEND_DEPLOYMENT_PENDING`).
- **P13–P14 — Bảo toàn nghiên cứu & Hồi quy toàn diện:** Làm mới `EVALUATION_CANDIDATE.json` (`130` file, `tree_hash = 56828c704f11c5e7…`, `CACHE_VERSION = 158`, `core_evaluation_changed = []`), xác minh pipeline hình học cục bộ chạy thật trên 2 bài chóp (`HTTP 200`, `SERVED`, `LOCAL_DETERMINISTIC_PARSER`, đáp số chính xác `√3/3 · a^3` và `32√7/3`, `Scene3D` đầy đủ, cache `miss → hit`, `0` gọi AI ngoài), và chạy mới toàn bộ hồi quy: **Backend `15,311 passed / 0 failed`** (`13,248` geometry + `2,054` non-geometry + `9` PostgreSQL 16 thật) và **Frontend `196/196` file (`2,335/2,335` tests) + `tsc -b` + `vite build` + `npm audit --omit=dev` (`0 vulnerabilities`)**.
- **P15 — Kế hoạch Baseline Hiệu năng Backend:** Đã lập đầy đủ [`BACKEND_PERFORMANCE_BASELINE_PLAN.md`](file:///d:/Documents/projects/algo-sim/docs/evaluation/geometry/runs/admin-ui-polish/BACKEND_PERFORMANCE_BASELINE_PLAN.md) cho 15 công đoạn pipeline (không viết lại Rust, không tối ưu sớm, `0` lượt Gemini trả phí).

---

## 2. Xác minh trạng thái khởi đầu & Bảo toàn Thiết kế (Absolute Design Freeze)

- **Baseline đầu phiên Phase C:** `main` tại `7c0d5eee2` (`6` commit trước `origin/main` `d482ae988c6fdbdb359c4328dba5210a663a228e`), cây làm việc sạch trên mọi file tracked, 0 khóa Git (`.git/index.lock` / `MERGE_HEAD` / `REBASE_HEAD`).
- **Bảo toàn Thiết kế Tuyệt đối (§3):** **0** dòng CSS, layout, cấu trúc visual, icon hay animation của Frontend bị sửa trong Phase C. Toàn bộ kết quả thị giác Phase B (`VISUAL_POLISH_REVIEW_REPORT.md`, `phase_b_playwright_acceptance.json`) được bảo toàn nguyên vẹn.
- **Cô lập phiên song song:** Không chạm vào thư mục `docs/evaluation/geometry/runs/post-merge-cleanup-closure/` hay 4 worktree trong `.superpowers/worktrees/*`.

---

## 3. Khôi phục Docker Preview & Nguồn gốc Runtime (P0)

- **Nguyên nhân gốc mất kết nối Docker đầu phiên:** Chạy `Docker Desktop.exe` trong shell non-daemon khiến Windows Job Object đóng tiến trình nền `com.docker.backend.exe` ngay khi lệnh kết thúc. Khởi chạy qua daemon giữ handle đã đưa Docker Engine `29.9.2` hoạt động ổn định suốt toàn phiên.
- **Tái tạo ảnh preview sạch:** Build `algo-sim-backend:polish-preview` từ commit `61c37cb00b79a6ea9dac851bffdcf8edd0dc15e2` gắn vào `polish-pg` (`127.0.0.1:47432`, DB `admin_polish_db`, Alembic head `c7e3a1f9d2b4`):
  - `image_id`: `sha256:fcd6e284d70fe9149fe2d7b060a34c88074d0e959c804e87e78ebcd3cf47abed`
  - `requirements_sha256`: `8565b6bfbe8ae553a64c32183dcf7b74e1a3c974ebaac32c6c91425ceb9cafa6`
  - `backend_app_and_alembic_sha256`: `1cf91131767ca2db52fc10b1b89549a0c70de98b83be98f96d75bf7ecf7e14a2`
  - `GET http://127.0.0.1:8000/api/health` → `HTTP 200`, `ok=true`, `db="postgresql"`, `CACHE_VERSION="158"`, `ALLOW_LIVE_AI="0"`, `EMAIL_ENABLED="false"`.
  - Chi tiết đầy đủ tại [`runtime_provenance_receipt.json`](file:///d:/Documents/projects/algo-sim/docs/evaluation/geometry/runs/admin-ui-polish/runtime_provenance_receipt.json).

---

## 4. Sửa lỗi gốc vòng đời tài khoản (P1 — TDD & Ma trận 9 trường hợp)

- **Nguyên nhân gốc:** Trong Phase B, `admin_update_user` và `admin_bulk_users` (`backend/app/accounts/router.py`) dùng `u.must_change_password` để suy ra `"pending_activation"` khi mở khóa, làm lẫn lộn tài khoản đang hoạt động bị buộc đổi mật khẩu với tài khoản nhập chưa kích hoạt.
- **Bằng chứng TDD RED trước khi sửa:** Chạy [`backend/tests/test_account_lifecycle_regression.py`](file:///d:/Documents/projects/algo-sim/backend/tests/test_account_lifecycle_regression.py) trước khi sửa `router.py` cho đúng `6 failed, 9 passed` (gãy ở Case 2, Case 3 legacy-NULL, Case 5b trên cả đơn lẻ lẫn hàng loạt).
- **Giải pháp tối thiểu, 0 migration (`61c37cb00`):**
  1. Thêm `_PENDING_ACTIVATION_INVITE_STATES = frozenset({"not_sent", "accepted", "failed"})` và hàm dùng chung `_unlock_restored_status(user, meta_row)` tại [`backend/app/accounts/router.py`](file:///d:/Documents/projects/algo-sim/backend/app/accounts/router.py) (áp dụng nhất quán ở `_user_public`, `admin_update_user`, `admin_bulk_users`).
  2. `admin_create_user` ghi tường minh `activation_invite_status = "not_sent"` khi tạo `pending_activation`.
  3. `_preserve_pending_activation_before_lock` tự điền `"not_sent"` cho bản ghi cũ có `activation_invite_status = NULL` trước khi ghi `"suspended"`.
  4. Chặn trực tiếp `PATCH /api/admin/users/{id}` truyền `status="active"|"verified"` trên tài khoản nhập chưa kích hoạt bằng `HTTP 409`.
- **Ma trận 9 trường hợp (đơn lẻ & hàng loạt — `19/19 PASS` + xác minh trực tiếp trên `polish-pg`):**
  - Case 1 (Active → lock → unlock): `PASS`
  - Case 2 (Active + `mustChangePassword=True` → lock → unlock): `PASS` (giữ nguyên `active` + `mustChangePassword=True`, đăng nhập `200`, xác minh cả đơn lẻ & hàng loạt trên SQLite và PostgreSQL 16!)
  - Case 3 (Imported `pending_activation` `not_sent` & legacy `NULL` → lock → unlock): `PASS`
  - Case 4 (Imported `pending_activation` đã mời → lock chặn kích hoạt `400` → unlock về `pending_activation` + `accepted`): `PASS`
  - Case 5 (Imported → kích hoạt → lock/unlock & kích hoạt → `mustChangePassword=True` → lock/unlock): `PASS`
  - Case 6 (`pending_teacher` → lock → unlock): `PASS_WITH_SCHEMA_OPTION_NOTED` — không bao giờ tự thăng quyền Giáo viên (`role` giữ `"student"`), mở khóa về `"active"`. **Đánh giá schema (§6):** Không tồn tại cột `pre_suspension_status` hiện hữu và `teacher_request_epoch >= 1` không phân biệt được giữa đang chờ duyệt với đã từng bị từ chối/đã duyệt; do đó không tự ý thêm migration ngoài phê duyệt. Nếu Owner muốn `pending_teacher → lock → unlock` khôi phục đúng `"pending_teacher"`, phương án tối giản là bổ sung 1 cột nullable `user_account_meta.pre_suspension_status VARCHAR(32) NULL` trong một migration được Owner duyệt.
  - Case 7 (Verified teacher → lock → unlock): `PASS` (`verified`)
  - Case 8 (Admin duy nhất chống khóa/đổi trạng thái/hạ quyền/xóa/bulk/kích hoạt): `PASS`
  - Case 9 (Chặn vượt rào kích hoạt bằng `PATCH status="active"|"verified"`): `PASS` (`HTTP 409`)
- Biên bản máy: [`ACCOUNT_LIFECYCLE_REGRESSION_RECEIPT.json`](file:///d:/Documents/projects/algo-sim/docs/evaluation/geometry/runs/admin-ui-polish/ACCOUNT_LIFECYCLE_REGRESSION_RECEIPT.json).

---

## 5. Kiểm toán chính sách Xác minh Email (P2)

- **Trạng thái chính sách:** `LEGACY_EMAIL_VERIFICATION_POLICY_PENDING_OWNER_DECISION` (giữ nguyên hành vi hiện hành, không tự ý đổi chính sách trước khi Owner phê duyệt).
- **Đối chiếu 6 nhóm trong đề xuất của Owner với mã hiện tại (`backend/app/accounts/router.py:1111-1157`):**
  1. Admin (`not_applicable`, không gửi thư): **Khớp**.
  2. Tài khoản đã xác minh (`verified`, không gửi lại): **Khớp**.
  3. Tài khoản chưa xác minh khi kênh email tắt (`unavailable`): **Khớp**.
  4. Tài khoản chưa xác minh đang có token còn hạn hoặc trong cooldown 60s (`pending`, không spam): **Khớp**.
  5. **Điểm chênh lệch cần Owner quyết định:** Khi token xác minh cũ đã hết hạn (>24h), mã hiện tại kiểm `AuthToken.expires_at > now` nên lần đăng nhập tiếp theo **tự xếp lịch gửi thêm 1 thư mới** (đang được khóa bởi `test_auth_account_recovery.py:564-590`). Đề xuất của Owner yêu cầu chỉ tự gửi duy nhất ở lần đăng nhập đủ điều kiện đầu tiên và không tự gửi lại chỉ vì token hết hạn (chỉ gửi lại khi người dùng chủ động nhấn nút "Gửi lại email xác minh"). Nếu Owner chốt phương án mới, phạm vi sửa chỉ gồm bỏ điều kiện `AuthToken.expires_at > now` thành kiểm tra tồn tại bất kỳ bản ghi `PURPOSE_EMAIL_VERIFICATION` nào trước đó + cập nhật 1 bài test tương ứng.
- **Kiểm toán bảo mật kênh xác minh/khôi phục:**
  - Chống dò tài khoản (enumeration): Login trả 1 câu `401` duy nhất; Forgot Password trả 1 câu trung tính `RECOVERY_NEUTRAL_MESSAGE` cho cả Admin, email không tồn tại và email hợp lệ.
  - Chống dội thư (email bombing): Cooldown `60s` lưu DB (`_EMAIL_COOLDOWN`), giới hạn theo người nhận/giờ (`EMAIL_MAX_PER_RECIPIENT_PER_HOUR`), rate limit theo IP & định danh (`15/60s`).
  - Chống race condition: `consume_token` dùng `UPDATE ... WHERE consumed_at IS NULL AND revoked_at IS NULL` nguyên tử (đã kiểm chứng 8 luồng song song chỉ đúng 1 thắng).
  - Bảo vệ token: Lưu duy nhất SHA-256 hash trong `auth_tokens`; `0` token thô trong DB, log hoặc response API.

---

## 6. Nghiệm thu Xác thực & Cài đặt Tài khoản Toàn phần (P3 — Mock Transport)

Toàn bộ luồng xác thực được kiểm chứng xanh (`19/19` trong `test_account_lifecycle_regression.py` + `113/113` tổng hợp trên 6 bộ test auth/admin):
- **Đăng ký → Xác minh → Đăng nhập:** Đăng ký Học sinh/Giáo viên (cần `teacherCode`), gửi thư `verify_email` qua mock outbox, `GET /api/auth/verify-email` bị từ chối `405`, `POST` xác minh 1 lần thành công và đánh dấu `emailVerified = true`.
- **Ma trận Đăng nhập 10 trường hợp:** Email hợp lệ, username Admin (`admin`/`ADMIN`), sai mật khẩu (`401`), email chưa xác minh (`200` + `emailVerified=false`), tài khoản bị khóa (`403`), tài khoản `pending_activation` (`403` kể cả biết mật khẩu), tài khoản hoạt động `mustChangePassword=True` (`200`), Admin (`not_applicable`), Học sinh (`403` trên `/api/admin/*`), Giáo viên (`403` trên `/api/admin/*`).
- **Quên & Đặt lại mật khẩu:** Phản hồi trung tính, liên kết `/reset?reset_token=...` dựng từ `ALGOSIM_PUBLIC_APP_URL` cố định (bỏ qua `Host`/`X-Forwarded-Host`), hỗ trợ gửi mã thủ công, từ chối mã sai/hết hạn/đã dùng (`400`), kiểm chính sách mật khẩu TRƯỚC khi đốt token, thu hồi toàn bộ phiên cũ, mật khẩu cũ hết tác dụng (`401`), mật khẩu mới đăng nhập thành công (`200`).
- **Kích hoạt tài khoản nhập:** Mời đơn lẻ & hàng loạt, `POST /api/auth/activate` kiểm mật khẩu trước khi đốt token, cô lập mục đích token, khóa chặn kích hoạt, tự đánh dấu `emailVerified=true`.
- **Cài đặt tài khoản:** `PATCH /api/auth/profile` (chặn `401` khi chưa đăng nhập, chặn tên rỗng `400`, cập nhật tên/trường/lớp bền vững qua F5 & phiên thứ hai) và `POST /api/auth/password` (kiểm mật khẩu hiện tại, giữ phiên hiện tại, đăng xuất phiên khác, mật khẩu mới hoạt động).

---

## 7. Mức độ sẵn sàng Nghiệm thu Thị giác V16 trên Localhost (P4)

- **Trạng thái V16:** `PENDING_OWNER_APPROVAL` (Owner chưa xác nhận trực tiếp trên trình duyệt; agent không tự duyệt).
- **Sẵn sàng kỹ thuật tại thời điểm báo cáo:**
  - Frontend Preview: `http://localhost:3000/` (`HTTP 200`, Vite daemon đang chạy).
  - Backend Preview cô lập: `http://127.0.0.1:8000/api/health` (`HTTP 200`, `polish-backend` chạy đúng commit `61c37cb00` trên PostgreSQL 16 `admin_polish_db`).
  - Playwright Smoke trực tiếp trên stack vừa build lại: `/`, `/login`, `/register`, `/forgot`, `/activate`, `/admin` (1440px & 390px) đều `overflowX = 0`, `pageErrors = 0`, `activeNavCount = 1`, không phát sinh lỗi ngoài ý muốn.

---

## 8. An toàn Git, Phân loại 96 Ngoại lệ Xuất bản & Tương thích Vercel (P5)

- **Lịch sử nhánh `main` cục bộ:** Giữ nguyên toàn vẹn 6 commit Phase B + thêm 3 commit Phase C sạch (`61c37cb00`, `ddda1c2bd`, `f3167645d`) và commit bằng chứng Phase C cuối cùng; **0 lần rewrite lịch sử**, **0 file ngoài allowlist**.
- **Quét an toàn xuất bản phần thay đổi mới (`--range origin/main..HEAD`):** `0 violations` (`PASS`).
- **Phân loại đủ 96 phát hiện trong `check_publication_safety.py --head` (trên `34,202` blob):**
  - **Nhóm 1 — Fixture chuỗi giả / kiểm thử bộ che (`1` phát hiện, luật `BEARER_TOKEN`):** [`docs/evaluation/geometry/photo-problem-to-scene/docker-backend-dev-auto-refresh/SECRET_SCAN.json`](file:///d:/Documents/projects/algo-sim/docs/evaluation/geometry/photo-problem-to-scene/docker-backend-dev-auto-refresh/SECRET_SCAN.json) — báo cáo xác minh `SECRET_LEAKS: 0` liệt kê 4 chuỗi giả từ `test_dev_backend_launcher.py`. Đã công khai trên `origin/main` từ `2026-09-16`.
  - **Nhóm 2 — Khung traceback Python trong log kiểm thử lịch sử (`95` phát hiện, luật `PY_TRACEBACK`, `16` file):** 16 file log trong `docs/evaluation/geometry/runs/{classroom-band-fit, cuboid-final-review, exact-dimensions, regular-square-pyramid-w01 (x2), regular-square-pyramid-w03 (x2), regular-triangular-pyramid-w01, shared-ask-grammar-safety (x2), w15-assumption-closure, w16-premerge-closure, w17-operation-annotations (x2), w18-binding-focus, w20-cleanup-premerge}`. **100% đã công khai trên `origin/main`** (tháng 10/2026) và đã đăng ký `PENDING_OWNER_DECISION` trong `publication_exceptions.json`.
  - **Nhóm 3–7 (Thông tin đăng nhập thật / PII / API key thật / Dương tính giả khác / Chưa phân loại):** `0` phát hiện.
  - **Cam kết tuân thủ:** Không sửa `publication_exceptions.json`, không ghi `APPROVED_BY_USER`.
- **Tương thích Vercel (`https://hoclieu.tech`):** SPA trả `200`, nhưng `/api/*` trả `404` (`X-Vercel-Error: NOT_FOUND` → `BACKEND_DEPLOYMENT_PENDING`). Đẩy `origin/main` sẽ kích hoạt build frontend mới gọi 6 endpoint Admin/Activation mới trong khi backend production chưa online.
- **Quyết định Remote Push:** **GIỮ CHƯA PUSH (`HOLD_MAIN_PUSH`)** cho đến khi Owner hoàn tất V16, thống nhất xử lý tương thích deploy backend và cấp phép push tường minh.
- Biên bản máy: [`GIT_RELEASE_RECEIPT.json`](file:///d:/Documents/projects/algo-sim/docs/evaluation/geometry/runs/admin-ui-polish/GIT_RELEASE_RECEIPT.json) và [`release_compatibility_receipt.json`](file:///d:/Documents/projects/algo-sim/docs/evaluation/geometry/runs/admin-ui-polish/release_compatibility_receipt.json).

---

## 9. Kiểm tra Tiền điều kiện CSDL PostgreSQL Thật (P6 — Chỉ đọc)

- **Trạng thái container thật của Owner:** `algo-sim-db-1` (`postgres:16-alpine`, volume `algo-sim_pgdata`) và `algo-sim-backend-1` giữ nguyên trạng thái `Exited (0)` — **tuyệt đối không bật, không ghi, không di trú** trước khi Owner phê duyệt P7–P8.
- **Cấu hình cục bộ đã đối chiếu chỉ đọc (che toàn bộ bí mật):**
  - `alembic heads`: duy nhất 1 head `c7e3a1f9d2b4 (head)`.
  - `backend/.env`: tồn tại; có `GEMINI_API_KEY` (set), `ADMIN_USERNAME=admin`, `ADMIN_PASSWORD` (set), `EMAIL_PROVIDER=resend`, `RESEND_API_KEY` (set), `EMAIL_FROM` (set), `EMAIL_ENABLED=true`, `ALGOSIM_PUBLIC_APP_URL=http://localhost:3000`.
  - **Lưu ý vận hành quan trọng cho Owner:** `backend/.env` hiện **không** đặt `DATABASE_URL` (được tiêm bởi `docker-compose.yml` trong container) và **chưa** đặt `ADMIN_EMAIL`. Do đó khi chạy `manage_admin.py --check`, cần chạy bên trong container `docker compose exec backend ...` hoặc truyền tường minh `--database-url`, và kiểm tra xem bản ghi Admin trong `algo-sim_pgdata` đã có email hay chưa trước khi `--apply`.

---

## 10. Sao lưu & Diễn tập Khôi phục CSDL Thật (P7)

- **Trạng thái:** `PENDING_OWNER_APPROVAL` (chưa thực thi trên `algo-sim-db-1` / `algo-sim_pgdata`).
- **Phân định rạch ròi:** Diễn tập migration/rollback PostgreSQL 16 trước đó (`pg_migration_rehearsal_receipt.json`) là trên container cô lập — **không** thay thế cho `pg_dump` + xác minh SHA-256 + restore drill trên `algo-sim_pgdata` thật.
- Biên bản máy: [`DATABASE_BACKUP_VERIFICATION_RECEIPT.json`](file:///d:/Documents/projects/algo-sim/docs/evaluation/geometry/runs/admin-ui-polish/DATABASE_BACKUP_VERIFICATION_RECEIPT.json).

---

## 11. Di trú CSDL Thật (`alembic upgrade head`, P8)

- **Trạng thái:** `PENDING_OWNER_APPROVAL` (`algo-sim-db-1` chưa di trú).
- **Bằng chứng sẵn sàng trên PG16 cô lập:** `alembic upgrade head` → `c7e3a1f9d2b4` + `alembic check` PASS sạch trên cả `polish-pg` và bài kiểm thử `pytest -m postgres` (`9/9 passed`, giữ nguyên toàn vẹn 5 bảng Classroom cũ cùng 18 bảng hoạt động = 23 bảng).
- Biên bản máy: [`LOCAL_MIGRATION_RECEIPT.json`](file:///d:/Documents/projects/algo-sim/docs/evaluation/geometry/runs/admin-ui-polish/LOCAL_MIGRATION_RECEIPT.json).

---

## 12. Kích hoạt Backend Cục bộ Thật (P9)

- **Trạng thái:** `PENDING_OWNER_APPROVAL` đối với stack thật (`algo-sim-backend-1` + `algo-sim-db-1`); `PASS` đối với preview cô lập (`polish-backend` + `polish-pg` trên `127.0.0.1:8000`).

---

## 13. Khởi tạo / Đồng bộ Admin Duy nhất (P10)

- **Trạng thái trên DB thật:** `PENDING_OWNER_APPROVAL` (`manage_admin.py --apply` chưa chạy trên `algo-sim-db-1`).
- **Trạng thái trên preview cô lập:** Admin duy nhất hoạt động đầy đủ trên `polish-backend` (`admin` + email), toàn bộ biện pháp chống khóa/hạ quyền/xóa đã kiểm chứng PASS.
- Biên bản máy: [`ADMIN_PROVISIONING_RECEIPT.json`](file:///d:/Documents/projects/algo-sim/docs/evaluation/geometry/runs/admin-ui-polish/ADMIN_PROVISIONING_RECEIPT.json).

---

## 14. Kiểm chứng Cấu hình Resend & Thư Thử Thật (P11)

- **Kiểm tra cấu hình chỉ đọc (`python backend/scripts/email_smoke_test.py --check`, exit `0`):**
  - `provider = "resend"`, `enabled = true`, `available = true`, `issues = []`, `senderDomain = "mail.hoclieu.tech"`, `publicAppUrl = "http://localhost:3000"`, `resendApiKeyPresent = true`.
- **Gửi thư thật (`--send`):** `PENDING_OWNER_APPROVAL` (**0** thư thật được gửi trong Phase C; chờ Owner chỉ định địa chỉ nhận và phê duyệt).
- Biên bản máy: [`REAL_EMAIL_SMOKE_RECEIPT.json`](file:///d:/Documents/projects/algo-sim/docs/evaluation/geometry/runs/admin-ui-polish/REAL_EMAIL_SMOKE_RECEIPT.json).

---

## 15. Xác minh Vận hành Quản trị Thực tế (P12 — Trên Preview PostgreSQL Cô lập)

Xác minh trực tiếp qua HTTP + Playwright trên `polish-backend` (`61c37cb00`) + `polish-pg` (`admin_polish_db`):
- `GET /api/admin/overview` trả đúng `totalUsers = 15`, `pendingTeacherCount = 2`, `unreadNotifications = 2`, `auditLogs = 4` (không N+1).
- Case 2 (Active + `mustChangePassword=True` → lock → unlock đơn lẻ & hàng loạt) giữ đúng `status = "active"` & `mustChangePassword = true` trên PostgreSQL 16 thật.
- Case 9 (PATCH trực tiếp `status="active"` trên `pending_activation`) bị chặn `HTTP 409`.
- Toàn bộ bản ghi kiểm thử tạm đã dọn sạch sau kiểm tra để giữ nguyên dữ liệu mẫu preview cho Owner nghiệm thu V16.

---

## 16. Bảo toàn Lõi Hình học, Ứng viên Nghiên cứu & Local Geometry Smoke Test (P13)

- **Làm mới Ứng viên Nghiên cứu Tích hợp (`ddda1c2bd`):**
  - Lưu trữ bản cũ Phase B tại [`prior-EVALUATION_CANDIDATE-6d44c62ca.json`](file:///d:/Documents/projects/algo-sim/docs/evaluation/geometry/runs/admin-ui-polish/prior-EVALUATION_CANDIDATE-6d44c62ca.json).
  - Đóng băng lại [`EVALUATION_CANDIDATE.json`](file:///d:/Documents/projects/algo-sim/docs/evaluation/semantic-benchmark/EVALUATION_CANDIDATE.json) trong bản clone thưa sạch tại `61c37cb00`: `so_file = 130`, `cay_lam_viec_sach = true`, `measured_system.tree_hash = 56828c704f11c5e779cf26114b9131410963d32f9bb2d0f6d35d27b1137e0165`, `CACHE_VERSION = 158`, `core_evaluation_changed = []`, chỉ thay đổi `backend/app/accounts/router.py`.
  - Làm mới 3 template C21 đang `PENDING_OWNER_DECISION` (`paid_project_confirmed = false`) ghi biên bản riêng tại [`phase_c_candidate_refresh/pending_template_refresh.json`](file:///d:/Documents/projects/algo-sim/docs/evaluation/geometry/runs/admin-ui-polish/phase_c_candidate_refresh/pending_template_refresh.json) (giữ nguyên bản đông cứng Phase B), cập nhật [`candidate_lineage.json`](file:///d:/Documents/projects/algo-sim/docs/evaluation/geometry/runs/admin-ui-polish/candidate_lineage.json).
  - Xác minh: `lock_cache_identity.py --verify` **PASS**, `freeze_evaluation_candidate.py --verify` **PASS**, `--verify-historical` **PASS**.
- **Local Geometry Pipeline Smoke Test (thực thi thật qua `POST /api/analyze`, `HYBRID_ROUTE_MODE=local-first`, `ALLOW_LIVE_AI=0`, `0` gọi AI ngoài, bật network guard):**
  1. **Bài chóp biểu tượng (`a`):** *"Cho hình chóp S.ABCD có đáy ABCD là hình vuông cạnh a, SA vuông góc với mặt phẳng (ABCD) và SA = a√3. Tính thể tích khối chóp S.ABCD."*
     - `HTTP 200`, `route_d.status = SERVED`, `extraction_mode = LOCAL_DETERMINISTIC_PARSER`, `answer_exact = √3/3 · a^3` (`dim=3`), `Scene3D = 12 objects / 5 events`, `cache: miss (984.71 ms) → hit (61.38 ms)`.
  2. **Bài chóp tứ giác đều số cụ thể:** *"Cho hình chóp tứ giác đều S.ABCD có cạnh đáy bằng 4 và cạnh bên bằng 6. Tính thể tích khối chóp S.ABCD."*
     - `HTTP 200`, `route_d.status = SERVED`, `extraction_mode = LOCAL_DETERMINISTIC_PARSER`, `answer_exact = 32√7/3`, `Scene3D = 13 objects / 6 events`, `cache: miss (184.73 ms) → hit (55.31 ms)`.
- **Phân định trung thực:** Không kế thừa điểm benchmark lịch sử `4978ac01f` cho ứng viên mới, không tuyên bố `FULL_GEMINI_REPLACEMENT_COMPLETE`.

---

## 17. Hồi quy Toàn diện Backend & Frontend (P14 — Không đếm trùng)

| Phân vùng kiểm thử (Chạy mới ở Phase C) | Kết quả | Ghi chú kỹ thuật |
|---|---|---|
| Backend Partition 1 (`tests/geometry/`) | **13,248 passed**, 6 skipped, 12 xfailed, **0 failed** | `test_14_weak_device_performance…` (`p50 < 50ms`) gãy 1 lần do chạy song song 4 suite cùng lúc; chạy lại trên CPU rảnh **PASS** (`16.85s`). |
| Backend Partition 2 (`tests/ --ignore=tests/geometry`) | **2,054 passed**, 2 skipped, **0 failed** | Gồm toàn bộ 19 test vòng đời P1/P3 và các test auth/admin/API. |
| Backend Real PostgreSQL 16 (`-m postgres`) | **9 passed**, **0 failed** | Phát hiện & sửa kỳ vọng bảng `22 → 23` trong `test_owner_scope_resolution.py:456` (`f3167645d`) do bảng mới `admin_notification_states`. |
| **Tổng Backend duy nhất (không đếm trùng)** | **15,311 passed, 0 failed** | Không cộng dồn các lần chạy mục tiêu (19 / 113 tests). |
| Frontend `tsc -b` + `npm run build` | **PASS** (`10.23s`) | `0` lỗi TypeScript/Vite. |
| Frontend `vitest run` | **196/196 files · 2,335/2,335 tests passed, 0 failed** | 2 test timeout 5000ms khi tranh chấp CPU đều PASS sạch trên CPU rảnh (`step-continuity` `4554ms`). |
| Frontend `npm audit --omit=dev` | **PASS (`0 vulnerabilities`)** | Không lỗ hổng phụ thuộc production. |

Biên bản máy: [`final_regression_receipt.json`](file:///d:/Documents/projects/algo-sim/docs/evaluation/geometry/runs/admin-ui-polish/final_regression_receipt.json).

---

## 18. Chuẩn bị Pha Tiếp Theo — Backend Performance Optimization (P15)

Đã lập kế hoạch baseline hoàn chỉnh tại [`BACKEND_PERFORMANCE_BASELINE_PLAN.md`](file:///d:/Documents/projects/algo-sim/docs/evaluation/geometry/runs/admin-ui-polish/BACKEND_PERFORMANCE_BASELINE_PLAN.md), bao phủ:
- Toàn bộ 15 công đoạn `S01–S15` từ HTTP Ingress/CSRF/Usage Ledger tới Local Parser, Source Gate, FactGraph/Planner, Exact Kernel, Adapter `/4`, Scene3D và Cache/Telemetry.
- Đo `cold vs warm`, `cached vs uncached`, `p50/p95/p99`, `RPS`, CPU/RSS, concurrency `1/4/8/16`, SQL query budget trên cả SQLite & PostgreSQL 16, và bất biến độ chính xác toán học 100%.
- Cô lập hoàn toàn độ trễ nội bộ khỏi độ trễ AI ngoài (`0` gọi Gemini trả phí), không viết lại Rust, không tối ưu sớm trước khi có số đo `cProfile`.

---

## 19. Bảng Cổng Nghiệm Thu (Acceptance Gates G01–G22)

| Gate | Hạng mục kiểm chứng | Trạng thái | Bằng chứng / Ghi chú |
|---|---|---|---|
| **G01** | Bảo toàn Thiết kế Tuyệt đối (§3) | **PASS** | 0 thay đổi CSS/layout/motion frontend |
| **G02** | Khôi phục Docker preview cô lập (`polish-pg` + `polish-backend`) | **PASS** | `RUNTIME_PROVENANCE_RECEIPT.json` (`61c37cb00`, HTTP 200) |
| **G03** | TDD RED → GREEN sửa lỗi vòng đời lock/unlock (P1) | **PASS** | 6 RED → 19/19 GREEN (`61c37cb00`) |
| **G04** | Ma trận 9 trường hợp vòng đời (đơn lẻ & hàng loạt) | **PASS** | `ACCOUNT_LIFECYCLE_REGRESSION_RECEIPT.json` (Case 6 ghi rõ tùy chọn schema) |
| **G05** | Không cho vượt activation gate bằng mọi API | **PASS** | Case 4 (`400` khi khóa) + Case 9 (`409` trên PATCH trực tiếp) |
| **G06** | Kiểm toán chính sách Email Verification (P2) | **PASS (POLICY PENDING OWNER)** | `LEGACY_EMAIL_VERIFICATION_POLICY_PENDING_OWNER_DECISION`; chỉ rõ điểm lệch hết hạn token |
| **G07** | Kiểm thử toàn diện Xác thực & Cài đặt tài khoản (P3, mock) | **PASS** | Ma trận đăng nhập 10 ca + Quên/Đặt lại + Kích hoạt + Profile/Password |
| **G08** | V16 Owner Visual Acceptance trên localhost (P4) | **PENDING_OWNER_APPROVAL** | Preview `localhost:3000` + `127.0.0.1:8000` đã sẵn sàng; chờ Owner duyệt |
| **G09** | Phân loại đủ 96 ngoại lệ `check_publication_safety --head` (P5) | **PASS** | `GIT_RELEASE_RECEIPT.json` (`1` synthetic fixture + `95` log traceback cũ trên `origin/main`; `0` lỗi mới) |
| **G10** | Kiểm tra tương thích phát hành & Vercel (`hoclieu.tech`) | **PASS (HOLD PUSH)** | `RELEASE_COMPATIBILITY_RECEIPT.json` (`BACKEND_DEPLOYMENT_PENDING`) |
| **G11** | Kiểm tra tiền điều kiện PostgreSQL thật chỉ đọc (P6) | **PASS (READ-ONLY)** | `algo-sim-db-1` giữ nguyên chưa chạm; đối chiếu `alembic heads` & khóa `.env` che bí mật |
| **G12** | Sao lưu & Restore Drill DB thật (P7) | **PENDING_OWNER_APPROVAL** | `DATABASE_BACKUP_VERIFICATION_RECEIPT.json` |
| **G13** | Di trú Alembic trên DB thật `algo-sim-db-1` (P8) | **PENDING_OWNER_APPROVAL** | `LOCAL_MIGRATION_RECEIPT.json` (PG16 cô lập PASS `c7e3a1f9d2b4`) |
| **G14** | Kích hoạt stack backend cục bộ thật `algo-sim-backend-1` (P9) | **PENDING_OWNER_APPROVAL** | Chờ sau P7–P8; preview cô lập `polish-backend` đã PASS |
| **G15** | Chạy `manage_admin.py --apply` trên DB thật (P10) | **PENDING_OWNER_APPROVAL** | `ADMIN_PROVISIONING_RECEIPT.json` |
| **G16** | Kiểm tra cấu hình Resend chỉ đọc (`--check`) & Thư thử thật (P11) | **CONFIG PASS / SEND PENDING_OWNER_APPROVAL** | `--check` PASS (`mail.hoclieu.tech`); `0` thư thật đã gửi |
| **G17** | Xác minh vận hành Admin runtime trên PostgreSQL (P12) | **PASS (ISOLATED PREVIEW)** | Live Playwright + API trên `polish-backend` / `polish-pg` |
| **G18** | Bảo toàn lõi hình học & Local Geometry Smoke Test (P13) | **PASS** | 2 bài chóp `HTTP 200 SERVED`, đáp số chính xác, `0` gọi AI ngoài |
| **G19** | Làm mới `EVALUATION_CANDIDATE.json` & `candidate_lineage.json` | **PASS** | `ddda1c2bd`, `130` file, `CACHE_VERSION 158`, `core_evaluation_changed=[]` |
| **G20** | Hồi quy toàn diện Backend (`15,311`) & Frontend (`2,335`) (P14) | **PASS** | `FINAL_REGRESSION_RECEIPT.json` (`0 failed`, `0 vulnerabilities`) |
| **G21** | Kế hoạch Backend Performance Baseline (P15) | **PASS** | `BACKEND_PERFORMANCE_BASELINE_PLAN.md` (15 công đoạn, 0 tối ưu sớm) |
| **G22** | Push `origin/main` có kiểm soát (P5) | **HOLD (PENDING OWNER)** | Chờ V16 + tương thích deploy backend + lệnh push từ Owner |

---

## 20. Danh mục Sản phẩm & Biên bản (Artifacts & Receipts)

Toàn bộ được tập trung tại [`docs/evaluation/geometry/runs/admin-ui-polish/`](file:///d:/Documents/projects/algo-sim/docs/evaluation/geometry/runs/admin-ui-polish):
1. [`LOCAL_RUNTIME_ACTIVATION_REPORT.md`](file:///d:/Documents/projects/algo-sim/docs/evaluation/geometry/runs/admin-ui-polish/LOCAL_RUNTIME_ACTIVATION_REPORT.md) (báo cáo này)
2. [`ACCOUNT_LIFECYCLE_REGRESSION_RECEIPT.json`](file:///d:/Documents/projects/algo-sim/docs/evaluation/geometry/runs/admin-ui-polish/ACCOUNT_LIFECYCLE_REGRESSION_RECEIPT.json)
3. [`runtime_provenance_receipt.json`](file:///d:/Documents/projects/algo-sim/docs/evaluation/geometry/runs/admin-ui-polish/runtime_provenance_receipt.json)
4. [`DATABASE_BACKUP_VERIFICATION_RECEIPT.json`](file:///d:/Documents/projects/algo-sim/docs/evaluation/geometry/runs/admin-ui-polish/DATABASE_BACKUP_VERIFICATION_RECEIPT.json)
5. [`LOCAL_MIGRATION_RECEIPT.json`](file:///d:/Documents/projects/algo-sim/docs/evaluation/geometry/runs/admin-ui-polish/LOCAL_MIGRATION_RECEIPT.json)
6. [`ADMIN_PROVISIONING_RECEIPT.json`](file:///d:/Documents/projects/algo-sim/docs/evaluation/geometry/runs/admin-ui-polish/ADMIN_PROVISIONING_RECEIPT.json)
7. [`REAL_EMAIL_SMOKE_RECEIPT.json`](file:///d:/Documents/projects/algo-sim/docs/evaluation/geometry/runs/admin-ui-polish/REAL_EMAIL_SMOKE_RECEIPT.json)
8. [`release_compatibility_receipt.json`](file:///d:/Documents/projects/algo-sim/docs/evaluation/geometry/runs/admin-ui-polish/release_compatibility_receipt.json)
9. [`final_regression_receipt.json`](file:///d:/Documents/projects/algo-sim/docs/evaluation/geometry/runs/admin-ui-polish/final_regression_receipt.json)
10. [`GIT_RELEASE_RECEIPT.json`](file:///d:/Documents/projects/algo-sim/docs/evaluation/geometry/runs/admin-ui-polish/GIT_RELEASE_RECEIPT.json)
11. [`BACKEND_PERFORMANCE_BASELINE_PLAN.md`](file:///d:/Documents/projects/algo-sim/docs/evaluation/geometry/runs/admin-ui-polish/BACKEND_PERFORMANCE_BASELINE_PLAN.md)
12. [`candidate_lineage.json`](file:///d:/Documents/projects/algo-sim/docs/evaluation/geometry/runs/admin-ui-polish/candidate_lineage.json) + [`prior-EVALUATION_CANDIDATE-6d44c62ca.json`](file:///d:/Documents/projects/algo-sim/docs/evaluation/geometry/runs/admin-ui-polish/prior-EVALUATION_CANDIDATE-6d44c62ca.json) + [`phase_c_candidate_refresh/pending_template_refresh.json`](file:///d:/Documents/projects/algo-sim/docs/evaluation/geometry/runs/admin-ui-polish/phase_c_candidate_refresh/pending_template_refresh.json)

---

## 21. Danh sách Quyết định Cần Owner Phê Duyệt để Khép Hẳn Các Cổng Còn Lại

1. **Nghiệm thu thị giác V16 (P4):** Owner kiểm tra thực tế trên `http://localhost:3000/` (đang nối vào `polish-backend` commit `61c37cb00`) và xác nhận `V16 = PASS` (hoặc liệt kê chỉnh sửa nếu có).
2. **Kích hoạt CSDL thật, Admin thật & Email thật (P7–P11):**
   - Duyệt chạy `pg_dump` + restore drill rồi `alembic upgrade head` (`c7e3a1f9d2b4`) trên `algo-sim-db-1` (`algo-sim_pgdata`).
   - Duyệt chạy `manage_admin.py --check` / `--apply` trên DB thật (và xác nhận `ADMIN_EMAIL` nếu chưa có).
   - Duyệt gửi 1 thư thử thật qua Resend (`email_smoke_test.py --send --to <địa_chỉ_của_Owner>`).
3. **Chính sách sản phẩm tùy chọn (P1 Case 6 & P2):**
   - **P2 (Email Verification Policy):** Chốt giữ cơ chế tự gửi lại khi token 24h hết hạn hay chuyển sang chỉ tự gửi 1 lần đầu + người dùng chủ động nhấn "Gửi lại"?
   - **P1 Case 6 (`pending_teacher` lock→unlock):** Chấp nhận mở khóa về `active` (0 migration) hay muốn thêm cột `pre_suspension_status` trong một migration riêng?
4. **Phát hành lên `origin/main` & 96 ngoại lệ lịch sử (P5):**
   - Xác nhận kế hoạch deploy backend cho `https://hoclieu.tech` (hoặc đồng ý push frontend trong khi backend production chưa deploy) và cấp phép `git push origin main`.
   - Quyết định riêng về `96` mục lịch sử trên `origin/main` trong `publication_exceptions.json` (chỉ Owner được ghi `APPROVED_BY_USER`).

---

## 22. Phán quyết Trung thực Cuối cùng (Final Verdicts)

- `P0_ISOLATED_PREVIEW_RUNTIME`: **PASS** (`polish-backend` `61c37cb00` + `polish-pg` + Vite `localhost:3000`)
- `P1_ACCOUNT_LIFECYCLE_LOCK_UNLOCK_FIX`: **PASS** (`61c37cb00`, 0 migration, `19/19` + live PG16)
- `P2_EMAIL_VERIFICATION_POLICY`: **LEGACY_EMAIL_VERIFICATION_POLICY_PENDING_OWNER_DECISION**
- `P3_AUTH_AND_ACCOUNT_SETTINGS_MOCK_ACCEPTANCE`: **PASS**
- `P4_V16_OWNER_VISUAL_ACCEPTANCE`: **PENDING_OWNER_APPROVAL**
- `P5_MAIN_PUSH`: **HOLD_PENDING_V16_BACKEND_COMPATIBILITY_AND_OWNER_APPROVAL** (chưa tuyên bố `MAIN_PUSH_COMPLETE`)
- `P6_P11_REAL_LOCAL_RUNTIME_ACTIVATION`: **PENDING_OWNER_APPROVAL** (chưa tuyên bố `LOCAL_RUNTIME_ACTIVATION_COMPLETE`, `LOCAL_DATABASE_MIGRATION_COMPLETE`, `LOCAL_ADMIN_PROVISIONING_COMPLETE`, hay `REAL_EMAIL_SMOKE_VERIFIED`)
- `P13_GEOMETRY_AND_RESEARCH_PRESERVATION`: **PASS** (`CACHE_VERSION 158`, `core_evaluation_changed=[]`, local smoke `2/2 SERVED`, `0` gọi AI ngoài; không tuyên bố `FULL_GEMINI_REPLACEMENT_COMPLETE`)
- `P14_FULL_REGRESSION`: **PASS** (Backend `15,311 passed / 0 failed`, Frontend `2,335 passed / 0 failed`, `0` prod audit vulnerabilities)
- `P15_BACKEND_PERFORMANCE_BASELINE_PLAN`: **PASS** (sẵn sàng chuyển pha đo baseline ngay khi Owner phê duyệt)
- `PRODUCTION_READY`: **NO** (`BACKEND_DEPLOYMENT_PENDING` trên `https://hoclieu.tech`)
