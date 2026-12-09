# Yêu cầu Bàn giao Nhánh Product Security (`feat/product-security-hardening`)

- **Run:** `final-acceptance-readiness-security-handoff` (`AXO_FINAL_ACCEPTANCE_READINESS_SECURITY_HANDOFF`)
- **Trạng thái hiện tại:** `NOT_YET_HANDED_OFF_UNCOMMITTED_WIP`
- **Nhánh nguồn Product Security:** `feat/product-security-hardening` (`126af3a21063ce30faea4d6ecb0ccee453680d07`, hiện vẫn trỏ trùng `main`; chưa có commit bàn giao mới trong lịch sử Git mà `WT-SFI` đọc được)
- **Nhánh tiếp nhận tích hợp:** `feat/simulation-first-integration` tại `<worktree_sfi>`
  - C167 đóng băng lịch sử: `27c6bfad7ff474237c5a882a885b6194b8b370d6` (product `6686bf69c401adb44f23ec095872d20d897b2bd6`)
  - Mã sản phẩm hiện hành trên `WT-SFI` (sau 5 bản vá đọc-hiển thị/bảo mật): `5a1797f314ad3fa9139d91440e79117134b30c27` (cụ thể là commit `9f9c95593df2ba5de0cfc3d166b44cb3fee8d2a6` + `5a1797f314ad3fa9139d91440e79117134b30c27`)

---

## 1. Phạm vi ranh giới khi bàn giao

Nhánh `WT-SFI` giữ nguyên cam kết không xâm nhập vào `<worktree_ss1>` hay các thay đổi uncommitted WIP của Product Security, không commit hộ, không reset hoặc stash thay đổi bên ngoài.

Để hợp nhất an toàn vào nhánh tích hợp, phiên sở hữu `feat/product-security-hardening` cần bàn giao theo đúng quy chuẩn dưới đây:

1. **Commit hoặc tag bàn giao hợp lệ trong Git history:** cung cấp đúng SHA commit đã kiểm định trên `feat/product-security-hardening` (cùng SHA merge-base từ `126af3a21063ce30faea4d6ecb0ccee453680d07`) để `WT-SFI` kiểm tra diff và đối chiếu xung đột có kiểm soát trước khi tích hợp.
2. **Bảng phạm vi thay đổi (File Scope & Symbol Inventory):** liệt kê rõ các module đã sửa thuộc các bề mặt sau (nếu có):
   - Auth, session lifecycle (`algosim_session`), CSRF `_csrf_request_allowed`, PBKDF2/password policy & `must_change_password`
   - RBAC (`ADMIN`, `TEACHER`, `STUDENT`, guest) & `UsageReservation` / D2 cache-hit (`backend/app/accounts/router.py`, `backend/app/main.py`)
   - Cô lập cache/history/personal-library/shared links (`/s/<id>`)
   - Quyền & cô lập Teacher Step Editor + VACL eligibility
   - Giới hạn kích thước/loại tải lên DOCX/PDF/ảnh, Fail-Closed error handling, và secrets/config hardening (`.env.example` / Settings)
3. **Bằng chứng kiểm thử tương ứng:** gửi kết quả pytest bảo mật mới nhất ngay trên commit bàn giao (nêu rõ số passed/skipped/deselected, không cần chạy lại toàn bộ hình học trừ phi đụng `response_projection.py`, `main.py`, hoặc `accounts/router.py`).
4. **Tác động schema / migration / cấu hình:** nêu rõ mọi Alembic migration mới, biến môi trường bắt buộc trong production (khác mặc định dev/offline), header CORS/CSRF, và tác động lên PostgreSQL 16.
5. **Bất biến tích hợp bắt buộc bảo toàn sau khi ghép với `5a1797f31`:**
   - Giữ nguyên cơ chế `must_change_password=bool(user.must_change_password)` trong `resolve_analysis_replay_access` (`backend/app/accounts/router.py`) để không làm rò kết quả cache replay ở chế độ `D2` khi tài khoản bị buộc đổi mật khẩu.
   - Giữ nguyên `CACHE_VERSION = "167"` (hoặc phối hợp chốt bumping lên `168` cùng lúc trong phiên tích hợp cuối khi Owner phê duyệt đóng băng lại).
   - Không làm thay đổi chữ ký/contract của `project_student_facing_construction_bundle` (`backend/app/ai/response_projection.py`), `Scene3D`, hay hành vi Model 1 (`p11-r2-mixed-q5_k_m`) / Model 2 (`Rel98` / `optimized`).
   - Không mở hoặc chạm tập kiểm định độc lập `H-1`.

## 2. Thành phần cần tái kiểm chuẩn sau khi tích hợp Product Security

Ngay sau khi cherry-pick hoặc merge có kiểm soát snapshot bàn giao vào `WT-SFI`, cần chạy tối thiểu:

- Bộ kiểm thử bảo mật mới từ Product Security + `backend/tests/test_d2_db_session_and_cache_opt.py` + `test_simulation_sharing.py` + `test_student_ready_contracts.py` (kiểm chứng `60/60`+)
- `PostgreSQL 16` integration suite (`pytest -m postgres`, kiểm chứng `21/21`)
- Docker Linux `4c/4G --network none` P11 workload (nếu có sửa `main.py` / config / runtime dependencies)
- Live Chromium E2E trên các luồng auth/RBAC/upload/share/Step Editor
- Authoritative Full T3 gate (`frontend/scripts/full-gate.mjs`) trên commit ứng viên cuối nếu Owner quyết định đóng băng mới trước khi mở `H-1`.
