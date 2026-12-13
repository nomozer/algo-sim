# Danh sách Kiểm tra Sẵn sàng Triển khai Production (`PRODUCTION_READINESS_CHECKLIST.md`)

- **Trạng thái hiện hành:** `PRODUCTION_DEPLOYMENT_VERIFIED = NO`
- **Kết luận cổng:** Candidate **168** (`0d1251598`, product `fae8aa4c3`) đã tích hợp **Product Security**, hợp nhất UI `main` (`64cd61b9c`) và đạt **5/5** cổng kiểm định kỹ thuật cục bộ. Tuy nhiên hệ thống **CHƯA được xác minh triển khai thực địa** do các cổng vận hành VPS / Vercel / TLS / merge `main` vẫn đang chờ quyết định Owner.

## 1. Hạng mục kỹ thuật & bảo mật đã kiểm chứng cục bộ trên Candidate 168 (`0d1251598`)

| Hạng mục | Bằng chứng trên Candidate 168 | Kết quả |
|---|---|---|
| **Tích hợp Product Security (`b49cfc8b9` / `d1fc601af` + `266efa91f`)** | Full T3 + Chromium Flow 6–8 + Docker Linux + PG16 `22/22` | Đã tích hợp đầy đủ: bounded ingestion `admission.py`, `branding.py`, `client-state-owner.ts`, RBAC, CSRF cross-origin `403`, `must_change_password` `401`/`403`/UI reset, F-11 `/api/diagnostics/runtime` gate (`EXPOSE_RUNTIME_DIAGNOSTICS=0` -> `403` non-admin / `200` admin), `D2` role-demotion strips answers |
| **Runtime container Linux `4c/4G` offline** | Docker `--cpus=4 --memory=4g --memory-swap=4g --network=none`, `--build-arg GIT_SHA=0d1251598...`, `ubuntu-x64` (`llama-b12470`) + `p11-r2-mixed-q5_k_m` | `LINUX_4C4G_P11_PASS` (`34.39s`), peak `1,133.58 MiB`, `oom=0`, `oom_kill=0`, `remaining_child_procs=[]`, `7/7` Teacher (`P13A-PAR-08` `cos²=3/4` via `LOCAL_SLM_GROUNDED`) + `3/3` parallel Student (`ATTACHED`) |
| **PostgreSQL 16 + Alembic Schema & Persistence** | `pytest -m postgres -v` (`tests/test_postgres_integration.py` + security PG tests) | `22/22 PASS` (`231.31s`), `PG_PROCS = 0` |
| **Production Frontend Bundle & Unit Tests** | Full T3 (`full-gate.mjs`) | `227/227` Vitest (`2,530/2,530`), `tsc -b` `0` lỗi, `vite build` `5.16s` (`dist_index_sha256 = 3b814271...`) |
| **Phạm vi Nhập Tài liệu & Ảnh (`TEXT_ONLY_LOCAL_MODEL1`)** | Live Chromium Flow 6 + Docker Linux | `.docx` & `.pdf` (text layer): `ready` -> `SERVED` (`vlm_calls=0`); `.png`: fail-closed `503 LOCAL_ONLY_CLOUD_VISION_DISABLED` |
| **An toàn Chia sẻ Công khai & Step Editor** | Chromium Flow 8 + L6 | `/s/<id>` không lộ đáp số (`share_answer_leaked=false`), Student sửa bước `403`, Teacher sửa bước `committed` & bền vững sau reload |

## 2. Các cổng vận hành thực địa còn mở (`NOT_VERIFIED`)

1. **[BLOCKER-PROD-01] Hạ tầng VPS / Container Registry & Cấu hình Production (`.env` / Bí mật):** chưa kiểm chứng trên VPS thực tế các biến `ALGOSIM_ENV=production`, `DATABASE_URL` PostgreSQL managed, `SECRET_KEY`, `ALGOSIM_DIAGNOSTICS_TOKEN` (>= 16 ký tự) hoặc `EXPOSE_RUNTIME_DIAGNOSTICS=0`, `ALLOWED_ORIGINS` CORS/CSRF, TLS/HTTPS reverse proxy, giới hạn kích thước upload, và sao lưu DB PostgreSQL tự động.
2. **[BLOCKER-PROD-02] Triển khai Frontend Vercel & Cross-Origin Proxy:** chưa thực hiện smoke test thực địa giữa domain production trên Vercel (`VITE_PUBLIC_SITE_URL`, `frontend/vercel.json`) và API VPS thật (cookie `SameSite`/`Secure`, proxy `/api/*`, header `X-Robots-Tag`, cache invalidation khi đổi `CACHE_VERSION = "168"`).
3. **[BLOCKER-PROD-03] Provisioning POSIX `llama.cpp` trong Image/Volume Sản phẩm:** vẫn bắt buộc giải nén trực tiếp archive Linux gốc (`llama-b12470-bin-ubuntu-x64.tar.gz`) trong môi trường Linux / bước build image để giữ đủ symlink ELF `.so`/`.so.1` (không copy thư mục đã giải nén trên NTFS).
4. **[BLOCKER-PROD-04] Quy trình Merge `main`, Push Remote & Smoke Check:** chưa được Owner cho phép merge `feat/simulation-first-integration` vào `main`, push remote, hay triển khai thực địa; OCR hình ảnh độc lập giữ nguyên ngoài phạm vi phát hành hiện tại (`TEXT_ONLY_LOCAL_MODEL1`) cho tới chiến dịch riêng.

## 3. Quy trình tiếp theo (khi Owner phê duyệt)

1. Phê duyệt đóng gói Candidate `168` (`0d1251598` + commit tài liệu) -> cho phép merge vào `main` và push theo quy trình phát hành của Owner.
2. Build container production từ `backend/Dockerfile` (`GIT_SHA`, `BUILD_TIME`), mount archive Linux `llama.cpp` native `.tar.gz`, kích hoạt PostgreSQL 16 + Alembic `upgrade head`, xác minh `/api/health`, `/api/diagnostics/runtime` (bị khóa `403` cho non-admin khi `EXPOSE_RUNTIME_DIAGNOSTICS=0`), upload `.docx`/`.pdf` và fail-closed ảnh `503`, HTTPS/CORS và backup DB trước khi mở truy cập người dùng thật.
