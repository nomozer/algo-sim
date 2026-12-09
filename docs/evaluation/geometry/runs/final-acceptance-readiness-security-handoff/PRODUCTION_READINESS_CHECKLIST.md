# Danh sách Kiểm tra Sẵn sàng Triển khai Production (`PRODUCTION_READINESS_CHECKLIST.md`)

- **Trạng thái hiện hành:** `PRODUCTION_DEPLOYMENT_VERIFIED = NO`
- **Kết luận cổng:** Đạt kiểm định kỹ thuật cục bộ trên `5a1797f31`, nhưng **CHƯA đủ điều kiện phát hành production** do còn phụ thuộc bàn giao Product Security và các bước vận hành thực địa bên ngoài sandbox cục bộ.

## 1. Hạng mục kỹ thuật đã kiểm chứng cục bộ

| Hạng mục | Bằng chứng trên `9f9c95593` / `5a1797f31` | Kết quả |
|---|---|---|
| **Runtime container Linux 4c/4G offline** | Docker `--cpus=4 --memory=4g --memory-swap=4g --network=none`, `--build-arg CACHE_VERSION=167`, `ubuntu-x64` (`llama-b12470`) + `p11-r2-mixed-q5_k_m` | `LINUX_4C4G_P11_PASS`, peak `1105.77 MiB`, `oom=0`, `oom_kill=0`, `remaining_child_procs=[]` |
| **PostgreSQL 16 + Alembic Schema & Persistence** | `pytest -m postgres` (`tests/test_postgres_integration.py`) | `21/21 PASS`, `PG_PROCS = 0` |
| **Xây dựng Production Frontend Bundle** | `tsc -b` + `vite build` ra thư mục cô lập | `0` lỗi TypeScript, build `5.34s` |
| **Upload Tài liệu & Fail-Closed Vision** | Live Chromium + Backend (`local-only-scoped`) | `.docx` & `.pdf` (text layer): `SERVED` (`vlm_calls=0`); `.png`: fail-closed `503 LOCAL_ONLY_CLOUD_VISION_DISABLED` |
| **RBAC, Step Editor & Replay Security (`D2`)** | `test_d2_db_session_and_cache_opt.py` + `60/60` D2/Auth/Projection + Chromium Flow 7 | Học sinh POST sửa bước -> HTTP `403`; Giáo viên thấy `answers` & sửa bước `committed`, giữ bền vững qua `reload()` và `GET /api/simulation/sessions/{id}/state`; `must_change_password` chặn replay cache `D2` |
| **An toàn Chia sẻ Công khai & Ẩn Đáp số** | Chromium Flow 6 + `13`-suite presentation (`111 passed`) | Liên kết công khai `/s/<id>` không lộ đáp số, tiêu đề dễ đọc (`"Hình chóp S.ABCD — Khoảng cách từ A đến (SBD)"`), nhãn bước hợp lệ |

## 2. Các cổng vận hành / VPS / Vercel còn mở (`NOT_VERIFIED`)

1. **[BLOCKER-PROD-01] Bàn giao & Tích hợp Product Security:** chưa có commit bàn giao từ `feat/product-security-hardening` (`126af3a2... == main`). Mọi triển khai public trước khi tích hợp Product Security đều **KHÔNG được phép**.
2. **[BLOCKER-PROD-02] Hạ tầng VPS / Container Registry & Bảo mật Bí mật Thực địa:** chưa kiểm chứng cấu hình `.env` thực tế trên VPS (`DATABASE_URL` production, `SECRET_KEY` / signing keys, `GEMINI_API_KEY`, `ALLOW_LIVE_AI`, `ALLOWED_ORIGINS` CORS/CSRF, giới hạn kích thước body reverse proxy, HTTPS TLS termination, sao lưu PostgreSQL).
3. **[BLOCKER-PROD-03] Triển khai Frontend Vercel & Cross-Origin Proxy Check:** chưa thực hiện smoke test giữa frontend triển khai trên domain Vercel/production với backend VPS thật (cookie `SameSite`/`Secure`, proxy API `/api/*`, nén Brotli/Gzip, kiểm tra cache CDN khi đổi `CACHE_VERSION`).
4. **[BLOCKER-PROD-04] Bảo quản Runtime POSIX `llama.cpp` trong Image/Volume Sản phẩm:** xác nhận thực tế từ phiên kiểm thử Docker cho thấy bản giải nén Windows NTFS thiếu 10 symlink `.so`/`.so.1` ELF (`libllama.so.1`, `libggml.so.1`, v.v.); khi triển khai container Linux thật phải provisioning từ archive `.tar.gz` gốc (`llama-b12470-bin-ubuntu-x64.tar.gz`) ngay trong môi trường Linux hoặc bước build image.
5. **[BLOCKER-PROD-05] Git Merge `main`, Push Remote & Smoke Verification:** chưa được Owner cho phép merge `feat/simulation-first-integration` vào `main`, push remote, hay thực hiện deploy verify.

## 3. Khuyến nghị bước triển khai tiếp theo (chỉ sau khi Owner phê duyệt)

1. Tiếp nhận và hợp nhất nhánh Product Security -> chạy lại Full T3 + PG16 + Docker Linux + Chromium E2E trên ứng viên hợp nhất (`C168`).
2. Thực hiện merge vào `main` theo quyết định của Owner, build image production kèm archive Linux `llama.cpp` native `.tar.gz`, kiểm tra `/api/health`, migration Alembic, SSL/CORS, OCR upload (ở cấu hình dự kiến `live` nếu bật Gemini Vision hoặc `local-only` fail-closed), và backup DB tự động trước khi mở người dùng thật.
