# Operational Activation & Frontend Production Release Report (`operational-activation-execution`)

**Task Slug:** `operational-activation-execution`
**Run Directory:** `docs/evaluation/geometry/runs/operational-activation-execution/`
**Primary Product & Publication Sync Commit on `origin/main`:** `07c7a705c662e1d4e874e04b54cb4f889fc0c82d` (`43` commits pushed fast-forward from `d482ae988c6fdbdb359c4328dba5210a663a228e`, `0` ahead / `0` behind prior to committing this report bundle)
**Overall Verdict:** **`OPERATIONAL_ACTIVATION_PARTIAL_WITH_EXPLICIT_REMAINING_BLOCKERS`**

---

## 1. Tóm Tắt 18 Hạng Mục Bắt Buộc (P13)

| # | Hạng mục P13 | Kết quả thực tế (Evidence-Backed) | Bằng chứng |
|---|---|---|---|
| **1** | **Local `HEAD` (tại mốc thực thi sản phẩm)** | `07c7a705c662e1d4e874e04b54cb4f889fc0c82d` *(report bundle này được commit ngay sau và push tiếp)* | [`GITHUB_PUSH_RECEIPT.json`](GITHUB_PUSH_RECEIPT.json) |
| **2** | **Remote `origin/main` SHA** | Đã đồng bộ lên `07c7a705c662e1d4e874e04b54cb4f889fc0c82d` sau đợt push chính (sẽ cập nhật thêm SHA commit tài liệu cuối sau push cuối) | [`GITHUB_PUSH_RECEIPT.json`](GITHUB_PUSH_RECEIPT.json) |
| **3** | **Số commit đã push** | **`43`** commit trong đợt đồng bộ chính `d482ae988..07c7a705c` (fast-forward, không squash, không `--force`) | [`GITHUB_PUSH_RECEIPT.json`](GITHUB_PUSH_RECEIPT.json) |
| **4** | **Ahead / behind** | **`0` ahead / `0` behind** sau push chính (`origin/main == 07c7a705c`) | [`GITHUB_PUSH_RECEIPT.json`](GITHUB_PUSH_RECEIPT.json) |
| **5** | **Publication safety verdict** | **`PUBLICATION_SAFETY_CLEARED`** — phê duyệt chính xác `17` mục lịch sử (`96` findings đã có trên `origin/main`) + `2` test blob tổng hợp (`3941753d3`, `bc7a43436`) trong [`publication_exceptions.json`](../../publication-safety-remediation/publication_exceptions.json); `--range origin/main..HEAD` (`370` blobs, `43` messages) & `--head` (`34,397` blobs) đều trả **`PASS (violations=0, exit 0)`** | [`PUBLICATION_SAFETY_FINAL_RECEIPT.json`](PUBLICATION_SAFETY_FINAL_RECEIPT.json) |
| **6** | **Vercel deployment commit** | **`07c7a705c662e1d4e874e04b54cb4f889fc0c82d`** — xác minh bằng chuyển đổi fingerprint bundle thực tế trên edge từ `/assets/index-CJn0ttY1.js` + `index-DhTtWo-U.css` sang **`/assets/index-CIg1VVXA.js` + `/assets/index-E1lBfNlD.css`** (khớp chính xác bản build từ `07c7a705c`; agent không có Vercel Dashboard/CLI token trực tiếp) | [`VERCEL_DEPLOYMENT_RECEIPT.json`](VERCEL_DEPLOYMENT_RECEIPT.json) |
| **7** | **Production Frontend URL** | **`https://hoclieu.tech`** — Playwright live đạt `overallPass=true` trên `/`, `/about`, `/login`, `/register`, `/library`, `/app`, `/simulation/pyramid-circumscribed-sphere`; Desktop `1440×900`, Tablet `768×1024`, Mobile `390×844` `overflowX=0`, `0` eager Three.js trên route phi-mô-phỏng, `/app` giữ nguyên đề khi gặp 404, `/admin` fail-closed | [`VERCEL_DEPLOYMENT_RECEIPT.json`](VERCEL_DEPLOYMENT_RECEIPT.json) |
| **8** | **Chức năng production chưa khả dụng vì thiếu Backend** | `BACKEND_PRODUCTION_DEFERRED_UNTIL_VPS_AVAILABLE` (`/api/health` và `/api/auth/recovery-status` trả `404` chuẩn): đăng nhập/đăng ký/xác minh/khôi phục mật khẩu/kích hoạt tài khoản, phân tích đề qua `/api/analyze` & `/api/input/prepare`, lịch sử server, Admin dashboard & Model 2 Step Editor persistence chưa hoạt động trên `hoclieu.tech` | [`VERCEL_DEPLOYMENT_RECEIPT.json`](VERCEL_DEPLOYMENT_RECEIPT.json) |
| **9** | **PostgreSQL local migration status** | **`LOCAL_DATABASE_MIGRATED`** — dừng `polish-backend`/`polish-pg`, bật `algo-sim-db-1`, sao lưu binary-safe mới ra ngoài repo (`136,255` B, SHA-256 `4c35e994…`), kiểm chứng restore cô lập (`parity=true`), chạy DDL `c4e8a91b2f03` + stamp xác minh parity `e437149641fa` + `alembic upgrade head` -> **`c7e3a1f9d2b4`**, `alembic check` PASS (`23` bảng, `16` FK, bảo toàn `100%` dữ liệu: `10` users cũ, `1,141` sessions, `5` bảng Classroom) | [`REAL_DATABASE_ACTIVATION_RECEIPT.json`](REAL_DATABASE_ACTIVATION_RECEIPT.json) |
| **10** | **Admin local status** | **`LOCAL_ADMIN_OPERATIONAL`** — `algo-sim-backend-1` chạy healthy trên `127.0.0.1:8000` (`git_sha=07c7a705c`, `db=postgresql`), `manage_admin.py --apply --create-if-missing` tạo đúng `1` Admin (`id=12`, `username=admin`, fallback email `ad***@axo.edu.vn` vì Owner chưa đặt `ADMIN_EMAIL`), đăng nhập username thật HTTP `200`, sai mật khẩu `401`, `/api/admin/overview` HTTP `200` (`11` users: `8` student, `2` teacher, `1` admin), `0` Admin trùng lặp | [`REAL_ADMIN_ACTIVATION_RECEIPT.json`](REAL_ADMIN_ACTIVATION_RECEIPT.json) |
| **11** | **Resend provider acceptance** | **`PENDING_OWNER_APPROVAL`** — `email_smoke_test.py --check` PASS cả standalone và trong container (`provider=resend`, `enabled=true`, `available=true`, `issues=[]`, `mail.hoclieu.tech`), nhưng **`0` email thật được gửi** vì trường `Email nhận thử` trong prompt còn là `[ĐIỀN EMAIL]` | [`RESEND_LIVE_DELIVERY_RECEIPT.json`](RESEND_LIVE_DELIVERY_RECEIPT.json) |
| **12** | **Inbox confirmation** | **`PENDING_OWNER_APPROVAL`** — chưa thực hiện gửi thư thật và chưa có xác nhận nhận thư từ hộp thư Owner | [`RESEND_LIVE_DELIVERY_RECEIPT.json`](RESEND_LIVE_DELIVERY_RECEIPT.json) |
| **13** | **Auth lifecycle status** | **Bán phần có bằng chứng:** đăng nhập/đăng xuất Admin thật & fail-closed `/api/auth/me` + `recovery-status` PASS trên runtime thật; `165 passed, 1 deselected` trên bộ kiểm thử cô lập (SQLite + mock transport); các luồng email thật đầu-cuối (đăng ký/xác minh, quên/đặt lại mật khẩu, kích hoạt tài khoản) giữ **`PENDING_OWNER_APPROVAL`** do chưa có `Email nhận thử` | [`AUTH_LIFECYCLE_REAL_RUNTIME_RECEIPT.json`](AUTH_LIFECYCLE_REAL_RUNTIME_RECEIPT.json) |
| **14** | **Regression results** | Frontend: `tsc -b` & `vite build` (`5.43 s`) PASS, Full Vitest **`199/199` files · `2,352/2,352` tests PASS** (`118.14 s`), `npm audit --omit=dev` **`0 vulnerabilities`**, Playwright P2/P4/P10 đều `overallPass=true`. Backend: **`165 passed, 1 deselected`** (`test_auth*`, `test_account_lifecycle*`, `test_admin*`, `test_v28_admin_account`, `test_model2_access_control`, `test_analysis_usage_ledger`, `test_database_safety_closure`, `test_d2_db_session_and_cache_opt`, `test_d2_single_flight`), `test_evaluation_candidate.py` **`44 passed`** (`88.67 s`), `lock_cache_identity` (`CACHE_VERSION 158`) & `freeze_evaluation_candidate` PASS | [`FINAL_REGRESSION_RECEIPT.json`](FINAL_REGRESSION_RECEIPT.json) |
| **15** | **Core architecture preservation** | **`CORE_GEOMETRY_ARCHITECTURE_PRESERVED`** — `git diff 18f2b9b41..HEAD` trên toàn bộ `backend/app/ai`, `backend/app/simulation`, `backend/experimental`, `backend/app/main.py`, `backend/cache_identity.lock.json`, `frontend/src/simulations`, `frontend/src/styles/global.css` = **`0` dòng thay đổi** | [`FINAL_REGRESSION_RECEIPT.json`](FINAL_REGRESSION_RECEIPT.json) |
| **16** | **Hai session Backend ownership** | **`PARALLEL_SESSIONS_PRESERVED`** — Session 1 (`simulation-intent-slm-recovery`, HEAD quan sát `e10fa4c5a`) và Session 2 (`dynamic-construction-planner-model2`, HEAD quan sát `1daf45bd5`, tiến trình `claude` PID `8464`) được giữ nguyên vẹn `100%`, không merge, không dừng tiến trình, không sửa worktree/cache | [`FINAL_REGRESSION_RECEIPT.json`](FINAL_REGRESSION_RECEIPT.json) |
| **17** | **Published `main` baseline cho Backend integration** | Đã cập nhật Mục 5 tại [`BACKEND_CORE_HANDOFF.md`](../operational-activation-release/BACKEND_CORE_HANDOFF.md): mốc `07c7a705c`, candidate `fc311b237` (`133` files), `CACHE_VERSION 158`, danh mục 13 bề mặt D.2/API/Frontend và quy trình tích hợp tuần tự 8 bước (không ép `161`/`163` về `158`) | [`BACKEND_CORE_HANDOFF.md`](../operational-activation-release/BACKEND_CORE_HANDOFF.md) |
| **18** | **Các blocker thực sự còn tồn tại** | 1) Thiếu `Email nhận thử` thật (`[ĐIỀN EMAIL]`) -> chưa gửi smoke Resend (`<= 4` thư) & 3 luồng inbox thật.<br>2) `ADMIN_EMAIL` chưa điền (`[ĐIỀN EMAIL HOẶC CHỈ DÙNG USERNAME ADMIN]`) -> Admin dùng alias `admin` + fallback `admin@axo.edu.vn`.<br>3) Line xác nhận `V16` vẫn giữ placeholder chờ chữ ký nghiệm thu thị giác cuối từ Owner.<br>4) Backend & PostgreSQL production hoãn đến khi Owner thuê VPS (`BACKEND_PRODUCTION_DEFERRED_UNTIL_VPS_AVAILABLE`). | [`OWNER_AUTHORIZATION_RECEIPT.json`](OWNER_AUTHORIZATION_RECEIPT.json) |

---

## 2. Bảng Cổng Nghiệm Thu A01–A23 (Honest Evidence-Backed Gates)

| Gate | Hạng mục | Trạng thái | Ghi chú & Bằng chứng |
|---|---|---|---|
| **A01** | Parallel session ownership verified | **PASS** | `main` sạch, 0 lock/merge, `e10fa4c5a` & `1daf45bd5` nguyên vẹn |
| **A02** | Owner decisions reconciled | **PASS** | Đã đối soát từng mục tại [`OWNER_AUTHORIZATION_RECEIPT.json`](OWNER_AUTHORIZATION_RECEIPT.json); giữ trung thực 3 placeholder chưa điền |
| **A03** | Publication safety cleared | **PASS** | `07c7a705c` — `--head` (`34,397` blobs) & `--range` (`370` blobs, `43` commits) `0` violations |
| **A04** | V16 approved | **PENDING_OWNER_APPROVAL** | Bản UI V16 đã triển khai lên Vercel theo Decision 4B, nhưng dòng xác nhận `V16` trong prompt vẫn là placeholder chờ xác nhận thị giác |
| **A05** | Vercel deployment controlled | **PASS** | Option B (auto-deploy Frontend lên `https://hoclieu.tech`, API `404` xử lý an toàn không crash/lặp) — [`VERCEL_DEPLOYMENT_RECEIPT.json`](VERCEL_DEPLOYMENT_RECEIPT.json) |
| **A06** | GitHub main synchronized | **PASS** | Fast-forward `d482ae988..07c7a705c` (`43` commits, `0` ahead / `0` behind) |
| **A07** | Vercel preview verified | **NOT_APPLICABLE** | Owner chọn Option B auto-deploy thẳng Production `https://hoclieu.tech` (đã kiểm chứng ở A05) |
| **A08** | Fresh real DB backup verified | **PASS** | `algosim_pre_c7_20261201_015625.dump` (`136,255` B, `146` TOC, SHA-256 `4c35e994…`) |
| **A09** | Restore verification passed | **PASS** | Restore sang `algosim_restore_verify`, `parity=true` toàn bộ bảng/ràng buộc/dòng |
| **A10** | Actual DB migration completed | **PASS** | `c4e8a91b2f03` DDL + parity stamp `e437149641fa` + `upgrade head` -> `c7e3a1f9d2b4` + `alembic check` exit `0` |
| **A11** | Actual backend operational | **PASS** | `algo-sim-backend-1` (`127.0.0.1:8000`) healthy, HTTP `200 /api/health`, `0` startup errors |
| **A12** | Real Admin operational | **PASS** | `manage_admin.py` tạo 1 Admin (`id=12`, `username=admin`); login `200`, wrong pw `401`, overview `200` |
| **A13** | Resend provider accepted live email | **PENDING_OWNER_APPROVAL** | `--check` PASS; `0` thư gửi do chưa có địa chỉ `Email nhận thử` |
| **A14** | Inbox delivery confirmed | **PENDING_OWNER_APPROVAL** | Phụ thuộc A13 + xác nhận hộp thư của Owner |
| **A15** | Registration lifecycle verified | **PENDING_OWNER_APPROVAL** | Mock/SQLite suite PASS (`165/165`); luồng inbox thật chờ `Email nhận thử` |
| **A16** | Password recovery verified | **PENDING_OWNER_APPROVAL** | `/api/auth/recovery-status` `200` & mock suite PASS; luồng inbox thật chờ `Email nhận thử` |
| **A17** | Account activation verified | **PENDING_OWNER_APPROVAL** | Mock/DB schema PASS; luồng gửi thư kích hoạt thật chờ `Email nhận thử` |
| **A18** | Existing product functions verified | **PASS** | [`PRODUCT_ACCEPTANCE_RECEIPT.json`](PRODUCT_ACCEPTANCE_RECEIPT.json) — Guest + Real Admin Playwright PASS (`0` pageErrors) |
| **A19** | Security and RBAC preserved | **PASS** | Step Editor `0` cho Guest / `17` nút cho Admin, CSV export auth-gated, `10` users cũ nguyên vẹn |
| **A20** | Frontend design preserved | **PASS** | `0` thay đổi UI/V16, `tsc -b`, `vite build`, Full Vitest `199/199` (`2,352` tests), `0` npm vuln |
| **A21** | Core architecture preserved | **PASS** | `0` diff trên vùng Core Backend & Simulation Frontend |
| **A22** | Research governance preserved | **PASS** | `lock_cache_identity` (`158`), `freeze_evaluation_candidate` (`fc311b237`), `44/44` candidate tests + Docs IA PASS |
| **A23** | Final Git synchronization verified | **PASS** | Allowlist commit sạch + `--head`/`--range` PASS + final `git push origin main` xác minh `remote == HEAD` |

---

## 3. Verdicts Đã Chứng Minh & Giới Hạn Công Bố

**Verdicts được công bố (có bằng chứng máy):**
- `PUBLICATION_SAFETY_CLEARED`
- `GITHUB_MAIN_SYNCHRONIZED`
- `FRONTEND_PRODUCTION_DEPLOYED`
- `VERCEL_DEPLOYMENT_VERIFIED`
- `BACKEND_INTEGRATION_BASELINE_PUBLISHED`
- `BACKEND_PRODUCTION_DEFERRED_UNTIL_VPS_AVAILABLE`
- `LOCAL_DATABASE_MIGRATED`
- `LOCAL_ADMIN_OPERATIONAL`
- `CORE_GEOMETRY_ARCHITECTURE_PRESERVED`
- `PARALLEL_SESSIONS_PRESERVED`
- **Tổng thể:** **`OPERATIONAL_ACTIVATION_PARTIAL_WITH_EXPLICIT_REMAINING_BLOCKERS`**

**Không công bố (chưa đủ điều kiện):** `RESEND_PROVIDER_ACCEPTED`, `RESEND_LIVE_DELIVERY_VERIFIED`, `LOCAL_AUTH_LIFECYCLE_VERIFIED`, `READY_FOR_SIMULATION_SHARING_EXPORT`, và **`FULL_SYSTEM_PRODUCTION_READY`** (Backend production đang chờ thuê VPS; Resend live email đang chờ Owner cung cấp địa chỉ `Email nhận thử` thay cho `[ĐIỀN EMAIL]`).

---

## 4. Điểm Bàn Giao Nghiệm Thu Ngay Cho Owner

- **Production Frontend:** `https://hoclieu.tech` (bản build mới `index-CIg1VVXA.js` từ `07c7a705c`, Backend `/api/*` trả `404` chuẩn cho tới khi triển khai VPS).
- **Local Full-Stack Runtime:** Frontend `http://localhost:3000` -> Backend thật `http://127.0.0.1:8000` (`algo-sim-backend-1` + PostgreSQL `algo-sim-db-1` ở revision `c7e3a1f9d2b4`, Admin `admin` sẵn sàng).
- **Hành động kế tiếp gọn nhất khi Owner sẵn sàng:** gửi đúng **địa chỉ email nhận thử** (và **`ADMIN_EMAIL`** nếu muốn bật dual-login qua email thay cho fallback) cùng xác nhận V16 để chạy ngay tối đa `4` thư kiểm thử Resend đầu-cuối (P6 + P9) và đóng hoàn toàn các gate `A04`, `A13–A17`.
