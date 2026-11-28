# Owner Decisions Pending — Phase C.1 Closure (`admin-ui-polish`)

> **Tài liệu tổng hợp toàn bộ các quyết định và cổng vận hành thuộc quyền chủ sở hữu (Owner).**
> **Nguyên tắc:** Agent **không bao giờ** tự ký `APPROVED_BY_USER`, không chạm DB thật `algo-sim-db-1`, không gửi email thật, không sửa `docs/evaluation/publication_exceptions.json`, không thay đổi cấu hình Vercel/production và không `git push origin main` khi chưa có xác nhận rõ ràng của Owner.
> **Cập nhật:** 2026-11-28 (Phase C.1 — `admin-ui-polish`).

---

## 1. Chính sách Nghiệp vụ Tài khoản (P7)

| # | Hạng mục quyết định | Trạng thái hiện tại trong mã nguồn | Lựa chọn cần Owner chốt |
|---|---|---|---|
| **D1** | **Email Verification Policy** (Đăng ký tự do `/api/auth/register`) | Luồng đăng ký hiện cho phép kích hoạt/xác minh email qua mã/liên kết khi `EMAIL_ENABLED=true`, và vẫn hỗ trợ sử dụng ngay trong cấu hình không bật email (`EMAIL_ENABLED=false`, preview cục bộ). | Chọn **1 trong 2** chính sách cho production: **(A) `AUTO_VERIFY`** (tài khoản đăng ký dùng được ngay, xác minh email tùy chọn) hoặc **(B) `REQUIRED_EMAIL_VERIFICATION`** (chặn sử dụng đầy đủ cho đến khi xác minh email thật). |
| **D2** | **Pending Teacher Lock / Unlock Semantics** | Phase C (`61c37cb00`) đã tách bạch `pending_activation` vs `mustChangePassword` và bảo toàn trạng thái `pending_activation` qua chu kỳ khóa/mở khóa (`suspended`). Tuy nhiên khi khóa rồi mở khóa một tài khoản `pending_teacher` (`role=student, status=pending_teacher`), chính sách hiện giữ vai trò `student` và trạng thái `active` sau mở khóa nếu không lưu riêng cờ chờ duyệt GV. | Chốt liệu khi Admin mở khóa một tài khoản từng ở `pending_teacher` thì: **(A)** trở về `student/active` (cần gửi lại yêu cầu GV nếu muốn), hay **(B)** giữ lại trạng thái `pending_teacher` (sẽ cần cột/trạng thái phụ riêng ở vòng sau). |

---

## 2. Kích hoạt Môi trường Cục bộ Thật (P8 — Thực thi theo Runbook có Kiểm soát)

Các container thật hiện vẫn ở trạng thái nguyên vẹn **chưa bị chạm**:
- `algo-sim-db-1`: `Exited (0)` — **0** lệnh ghi, **0** migration đã chạy trên `algo-sim_pgdata`.
- `algo-sim-backend-1`: `Exited (0)` — chưa khởi động lại.
- `backend/.env`: chưa sửa đổi.

Khi Owner quyết định kích hoạt môi trường cục bộ thật, thực hiện đúng thứ tự trong [`LOCAL_RUNTIME_ACTIVATION_RUNBOOK.md`](file:///d:/Documents/projects/algo-sim/docs/evaluation/geometry/runs/admin-ui-polish/LOCAL_RUNTIME_ACTIVATION_RUNBOOK.md):
1. **Sao lưu bắt buộc** `algo-sim-db-1` (`pg_dump` trước khi nâng cấp schema) và lưu tệp backup ngoài kho Git.
2. **Chạy `alembic upgrade head`** lên revision `c7e3a1f9d2b4` (1 head duy nhất; thêm `admin_notification_states`, bảo toàn 100% 5 bảng Classroom legacy).
3. **Provisioning tài khoản Admin thật** (`admin@hoclieu.tech`) bằng công cụ chuẩn của dự án với mật khẩu mạnh do Owner nhập trực tiếp (không lưu vào repo/log).
4. **Cấu hình Resend thật** (`EMAIL_ENABLED=true`, `RESEND_API_KEY`, `RESEND_FROM`, `ALGOSIM_PUBLIC_APP_URL`) và gửi **1 email smoke test thật** tới hộp thư do Owner chỉ định để xác minh SPF/DKIM/DMARC, link kích hoạt, link đặt lại mật khẩu và xác minh email.

---

## 3. Cổng An toàn Công bố (`check_publication_safety.py`, P11)

- **`--range origin/main..HEAD` (mọi thay đổi của `admin-ui-polish`):** **`0 violations` — PASS**.
- **`--head` (toàn lịch sử kho):** **`96 findings`** đều đã tồn tại sẵn trên `origin/main` trước chiến dịch `admin-ui-polish`, nằm trong `docs/evaluation/publication_exceptions.json` với `owner_decision: "PENDING_OWNER_DECISION"` (0 mật khẩu thật, 0 API key thật, 0 PII):
  - `1` mẫu synthetic regex `BEARER_TOKEN` trong `docs/evaluation/geometry/photo-problem-to-scene/docker-backend-dev-auto-refresh/SECRET_SCAN.json`.
  - `95` dòng `PY_TRACEBACK` trong `16` tệp log đánh giá lịch sử thuộc `docs/evaluation/geometry/runs/*`.
- **Cần Owner quyết định:** Xem xét từng mục trong `docs/evaluation/publication_exceptions.json` để ký chấp nhận ngoại lệ lịch sử hoặc lên kế hoạch làm sạch lịch sử riêng (agent không tự ghi `APPROVED_BY_USER`).

---

## 4. Ủy quyền Đánh giá Nghiên cứu Live (P9 / C21)

- Candidate tích hợp mới nhất tại `468b81575` (`EVALUATION_CANDIDATE.json`, `130` files, `CACHE_VERSION 158`, `measured_system.tree_hash = 9e0e66deed927273...`) đã được đăng ký và làm mới 3 mẫu template `PENDING_OWNER_DECISION` (`K-1`, `R-1`, `S-2`) tại `phase_c1_candidate_refresh/pending_template_refresh.json`.
- **Lưu ý trung thực:** `backend/app/simulation/step_edit_router.py` nằm trong tiền tố `backend/app/simulation/` nên `core_evaluation_changed` ghi nhận đúng `["backend/app/simulation/step_edit_router.py"]` dù chỉ bổ sung tầng HTTP RBAC/governance (không sửa solver/planner/registry/exact kernel/AI extraction). Không tái sử dụng điểm benchmark của mốc lịch sử `4978ac01f`; mọi đánh giá live có trả phí đều đang ở trạng thái `LIVE_EVALUATION_PENDING_AUTHORIZATION`.

---

## 5. Kế hoạch Triển khai Backend Production cho `https://hoclieu.tech` (P13)

Kiểm tra trực tiếp xác nhận:
- `https://hoclieu.tech/` trả `HTTP 200` (SPA tĩnh trên Vercel).
- `https://hoclieu.tech/api/health` trả `HTTP 404` (`X-Vercel-Error: NOT_FOUND`) ⇒ **`BACKEND_DEPLOYMENT_PENDING`**.

Trước khi công bố production đầy đủ, cần hoàn tất đủ **13 hạng mục hạ tầng Backend**:

| # | Hạng mục | Yêu cầu kỹ thuật cụ thể |
|---|---|---|
| **1** | **FastAPI Service** | Triển khai container `algo-sim-backend` (Python 3.12, **đơn worker** `UVICORN_WORKERS=1` để giữ an toàn khóa phiên step-editor, hoặc chuẩn hóa lock phân tán trước khi bật multi-worker). |
| **2** | **PostgreSQL Managed / Dedicated** | PostgreSQL 16 với Alembic tại head `c7e3a1f9d2b4`, kiểm tra `alembic check` = 0 drift, connection pool ổn định (`pool_pre_ping=True`). |
| **3** | **Local SLM vs Gemini Runtime** | Chốt chế độ runtime production: `HYBRID_ROUTE_MODE=live` với `GEMINI_API_KEY` + `ALLOW_LIVE_AI=1` (có trần ngân sách), hoặc provisioning artifact Local SLM `qwen3-0.6b-axo-v9-q4_k_m` trên máy chủ có đủ RAM/CPU; không tuyên bố Local SLM thay thế hoàn toàn Gemini. |
| **4** | **Reverse Proxy** | Nginx / Caddy / Cloud Load Balancer chuyển tiếp `/api/*` sang FastAPI với header `X-Forwarded-For`, `X-Forwarded-Proto`, giới hạn body size và timeout phù hợp cho `/api/analyze`. |
| **5** | **HTTPS / TLS** | Chứng chỉ TLS tự động gia hạn (Let's Encrypt / Managed TLS) cho cả frontend và API origin; buộc redirect HTTP → HTTPS. |
| **6** | **API Domain & Routing** | Chọn 1 trong 2 kiến trúc: **(a)** Rewrite `/api/*` ngay trên `https://hoclieu.tech/api/*` (cùng origin — tối ưu nhất cho cookie `SameSite=Lax`), hoặc **(b)** subdomain riêng `https://api.hoclieu.tech` (cần cấu hình `SameSite=None; Secure` + domain cookie `.hoclieu.tech`). |
| **7** | **CORS Policy** | Khóa chặt danh sách `CORS_ALLOW_ORIGINS` về đúng `https://hoclieu.tech` (tuyệt đối không dùng `*` khi bật `allow_credentials=True`). |
| **8** | **Cookies & CSRF** | Đặt `COOKIE_SECURE=1`, `HttpOnly=true`, `SameSite=Lax` (cùng origin) hoặc `SameSite=None; Secure` (cross-subdomain), khớp `UVICORN_FORWARDED_ALLOW_IPS` với IP proxy thật. |
| **9** | **Email Origin & Resend** | Đặt `EMAIL_ENABLED=true`, `ALGOSIM_PUBLIC_APP_URL=https://hoclieu.tech`, domain gửi đã xác thực DNS (SPF/DKIM/DMARC) trên Resend. |
| **10** | **Secrets Management** | Lưu `DATABASE_URL`, `GEMINI_API_KEY`, `RESEND_API_KEY`, `ADMIN_PASSWORD` trong Secret Manager / biến môi trường runtime của nền tảng deploy; tuyệt đối không commit vào Git. |
| **11** | **Backup & Restore** | Lịch `pg_dump` tự động hằng ngày (mã hóa, lưu ngoài máy chủ DB) và kiểm thử phục hồi định kỳ trước mọi lần migrate. |
| **12** | **Health Monitoring & Alerts** | Giám sát `GET /api/health` (`ok=true`, `dbConnected=true`, `cache_version=158`, `git_sha`), tỷ lệ lỗi HTTP `5xx`, độ trễ `/api/analyze` và dung lượng đĩa PostgreSQL. |
| **13** | **Rollback & Thứ tự Deploy** | **Bắt buộc deploy theo đúng thứ tự:** (1) Sao lưu DB → (2) Deploy Backend + chạy `alembic upgrade head` → (3) Xác minh `GET https://hoclieu.tech/api/health` trả `200` + kiểm tra `/api/auth/me` & `401` trên `/api/simulation/*` → (4) Sau khi Backend sẵn sàng mới đẩy `origin/main` để Vercel deploy Frontend. Rollback chuẩn: giữ DB backup + lùi container image backend / revert commit tiến tới (không force-push). |

---

## 6. Cổng Nghiệm thu Thị giác & Phát hành Git

| Cổng | Trạng thái hiện tại | Hành động cần Owner |
|---|---|---|
| **V16 (Owner Visual & Functional Acceptance)** | `PENDING_OWNER_APPROVAL` | Duyệt trực quan `http://localhost:3000` (hoặc 13 ảnh chụp tại `screenshots/model2_access/` + ảnh Phase B) và xác nhận chấp nhận thiết kế/phân quyền. |
| **Push `origin/main`** | `HOLD_PENDING_OWNER_APPROVAL` (`15+` commits local trên `main`, chưa push) | Chỉ cho phép `git push origin main` sau khi V16 đạt, đã có kế hoạch/thời điểm deploy Backend cho `hoclieu.tech`, và Owner phê duyệt xử lý 96 ngoại lệ lịch sử `--head`. |
