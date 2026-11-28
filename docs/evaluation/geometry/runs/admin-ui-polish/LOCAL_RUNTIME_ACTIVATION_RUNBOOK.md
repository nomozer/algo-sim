# Phase C — Local Runtime Activation & Safe Migration Runbook

> **Phạm vi:** Dành riêng cho Owner chủ động thực thi trên môi trường Docker Compose cục bộ thật (`algo-sim-db-1`, `algo-sim-backend-1`, `backend/.env`) **sau khi phê duyệt Phase B / V16**.  
> **Trạng thái hiện hành (tất cả chưa chạy trong Phase B):**
> - `LOCAL_DATABASE_MIGRATION_PENDING_OWNER_APPROVAL`
> - `LOCAL_ADMIN_SETUP_PENDING_OWNER_ACTION`
> - `REAL_EMAIL_RUNTIME_RECREATION_AND_SMOKE_PENDING_OWNER_ACTION`
> - `LEGACY_EMAIL_VERIFICATION_POLICY_PENDING_OWNER_DECISION`
> - `BACKEND_DEPLOYMENT_PENDING`
>
> **Cảnh báo an toàn:** Không dán API key, `ADMIN_PASSWORD`, `RESEND_API_KEY`, `DATABASE_URL` hay session cookie vào nhật ký hoặc Git. Trên Windows PowerShell **tuyệt đối không** dùng toán tử pipe nhị phân (`>` hoặc `|`) cho `pg_dump -Fc` / `pg_restore`; luôn dùng `-f /tmp/...` bên trong container + `docker compose cp` + đối chiếu SHA-256.

---

## Bước 1. Kiểm tra Docker Compose và trạng thái `.env` (chỉ đọc)

1. Kiểm tra container hiện có (xác nhận không chạy nhầm preview `polish-backend` chiếm cổng `8000` khi bật stack thật):
   ```powershell
   docker ps -a --format "table {{.Names}}\t{{.Status}}\t{{.Ports}}"
   ```
   *(Nếu `polish-backend` đang giữ cổng `8000`, dừng riêng container preview trước khi bật `algo-sim-backend-1`: `docker stop polish-backend polish-pg` — không xóa `algo-sim-db-1` hay volume `pgdata`.)*
2. Kiểm tra nhanh các khóa cấu hình bắt buộc trong `backend/.env` (chỉ kiểm tra có/không, không in giá trị bí mật):
   - Đã xác nhận hiện diện tại thời điểm Phase B: `GEMINI_API_KEY`, `ADMIN_USERNAME`, `ADMIN_PASSWORD`, `EMAIL_PROVIDER=resend`, `RESEND_API_KEY`, `EMAIL_FROM`, `EMAIL_ENABLED=true`, `EMAIL_VERIFICATION_TOKEN_TTL_MINUTES`, `PASSWORD_RESET_TOKEN_TTL_MINUTES`, `ALGOSIM_PUBLIC_APP_URL`.
   - Khuyến nghị kiểm tra `ALGOSIM_PUBLIC_APP_URL=http://localhost:3000` (cho local) hoặc domain thật khi lên VPS, và không có khoảng trắng dư cuối dòng.

---

## Bước 2. Khởi động DB thật & Sao lưu PostgreSQL an toàn (không dùng PowerShell binary pipe)

```powershell
# 1. Chỉ bật service db (chưa bật backend để tránh auto-migration trước khi backup)
docker compose up -d db
docker compose exec -T db pg_isready -U algosim -d algosim

# 2. Tạo bản sao lưu định dạng custom (-Fc) TRONG container, kiểm SHA-256 và sao chép ra host
$stamp = Get-Date -Format "yyyyMMdd_HHmmss"
$backupDir = "C:\Users\Bunny\algosim_backups"
New-Item -ItemType Directory -Force -Path $backupDir | Out-Null
$hostDump = Join-Path $backupDir "algosim_pre_c7_$stamp.dump"

docker compose exec -T db pg_dump -U algosim -d algosim -Fc -f /tmp/algosim_pre_c7.dump
$contHash = (docker compose exec -T db sha256sum /tmp/algosim_pre_c7.dump).Split(" ")[0].Trim().ToLower()
docker compose cp db:/tmp/algosim_pre_c7.dump $hostDump
$hostHash = (Get-FileHash $hostDump -Algorithm SHA256).Hash.ToLower()
docker compose exec -T db rm -f /tmp/algosim_pre_c7.dump

if ($contHash -ne $hostHash) { throw "BACKUP SHA256 MISMATCH! STOP IMMEDIATELY." }
Write-Host "Backup verified OK: $hostDump ($hostHash)"
```

---

## Bước 3. Build image backend mới & Kiểm tra Migration Preflight

```powershell
# Build image backend chứa revision c7e3a1f9d2b4
docker compose build backend

# Kiểm tra revision hiện tại của DB thật và chạy preflight ở chế độ chỉ đọc
docker compose exec -T db psql -U algosim -d algosim -c "SELECT version_num FROM alembic_version;"
docker compose run --rm --no-deps backend python alembic/migration_preflight.py --startup --json
```

### Xử lý theo kết quả Preflight:
- **Trường hợp A — `allowed: true` (`SAFE_NO_DESTRUCTIVE_OPERATIONS`):** Tiến thẳng sang Bước 4.
- **Trường hợp B — DB bị kẹt `PARTIAL_MIGRATION_PRE_EXISTING_OBJECT` ở `a1c7e4b90d52`** (đã diễn tập thành công trong [`pg_migration_rehearsal_receipt.json`](pg_migration_rehearsal_receipt.json)):
  1. **Chỉ chạy khi preflight xác nhận schema parity** — tuyệt đối không ép `stamp` bỏ qua lỗi schema drift:
     ```powershell
     # Áp dụng phần SQL c4e8a91b2f03 nếu thiếu bảng learning_history_entries, sau đó stamp parity-verified:
     docker compose run --rm --no-deps backend python -m alembic stamp --purge e437149641fa
     # Kiểm tra lại preflight bắt buộc trả exit 0 trước khi upgrade:
     docker compose run --rm --no-deps backend python alembic/migration_preflight.py --startup --json
     ```
  2. Nếu preflight vẫn báo `INVALID_STAMP_SCHEMA_MISMATCH` hoặc `SCHEMA_DRIFT_DETECTED`: **DỪNG NGAY**, không tự ép `stamp`, đối chiếu bảng thiếu/dư từ JSON output.

---

## Bước 4. Nâng cấp chuỗi migration lên head `c7e3a1f9d2b4` & Recreate Backend

```powershell
# Nâng cấp chuỗi migration tới head duy nhất c7e3a1f9d2b4
docker compose run --rm --no-deps backend python -m alembic upgrade head
docker compose run --rm --no-deps backend python -m alembic check
# Kỳ vọng: "No new upgrade operations detected."

# Tạo lại container backend (BẮT BUỘC --force-recreate để nạp biến môi trường mới trong backend/.env)
docker compose up -d --force-recreate backend

# Chờ và xác minh /api/health
curl.exe -sS http://127.0.0.1:8000/api/health
```

---

## Bước 5. Đối soát / Khởi tạo Tài khoản Quản trị viên duy nhất

```powershell
# 1. Kiểm tra chỉ đọc (không in mật khẩu)
docker compose exec -T backend python scripts/manage_admin.py --check

# 2. Chỉ chạy khi cần khởi tạo lần đầu hoặc đồng bộ mật khẩu Admin theo backend/.env:
docker compose exec -T backend python scripts/manage_admin.py --apply --create-if-missing
```

---

## Bước 6. Xác minh Resend Runtime Readiness & Smoke Test Email Thật

```powershell
# 1. Kiểm tra sẵn sàng Resend bên trong container thật (không gửi thư)
docker compose exec -T backend python scripts/email_smoke_test.py --check
# Kỳ vọng: emailAvailable = true, provider = resend

# 2. Gửi 1 thư thử chủ động tới hộp thư thuộc sở hữu của Owner
docker compose exec -T backend python scripts/email_smoke_test.py --send --to "<email-cua-owner>"
```

**Xác minh giao thư thực tế (không đánh đồng `provider accepted` với `delivered`):**
1. Mở hộp thư `<email-cua-owner>` và xác nhận thư đến thật (hoặc kiểm tra trạng thái `Delivered` trên Resend Dashboard; lưu ý khóa `Sending access` trả `SENDING_ACCESS_KEY_ONLY` khi gọi `--status` là hành vi an toàn tối thiểu đặc quyền).
2. Thực hiện 3 luồng đầu-cuối thật trên `http://localhost:3000`:
   - **Xác minh email:** Đăng ký 1 tài khoản thử bằng email thật → nhận thư `/verify-email?token=...` → mở trang và nhấn xác minh (`POST /api/auth/verify-email`) → xác nhận badge chuyển `Đã xác minh email`.
   - **Khôi phục mật khẩu:** Dùng `/forgot` cho tài khoản thử → nhận thư `/reset?reset_token=...` → đặt mật khẩu mới → kiểm tra phiên cũ bị đăng xuất và đăng nhập bằng mật khẩu mới thành công.
   - **Kích hoạt tài khoản nhập từ Admin:** Tạo/nhập 1 tài khoản thử không đặt mật khẩu → nhấn `Gửi lời mời kích hoạt` → nhận thư `/activate?token=...` (xác nhận thư không chứa mật khẩu tạm) → mở trang kích hoạt và đặt mật khẩu lần đầu → kiểm tra tài khoản chuyển `Hoạt động` + `Đã xác minh email` và liên kết cũ bị từ chối nếu dùng lại.

---

## Bước 7. Chính Sách Rollback & Khôi Phục An Toàn

> **Nguyên tắc:** Không mặc định dùng `alembic downgrade` để rollback khi CSDL đã phát sinh dữ liệu sản xuất mới (`admin_notification_states`, metadata kích hoạt). Khi cần hoàn nguyên nguyên trạng trước nâng cấp, khôi phục trực tiếp từ tệp `.dump` đã kiểm chứng SHA-256 ở Bước 2 vào một CSDL sạch:

```powershell
# 1. Dừng backend
docker compose stop backend

# 2. Chép bản sao lưu đã xác minh vào container db và đối chiếu lại SHA-256
$backup = "C:\Users\Bunny\algosim_backups\<ten_file_backup>.dump"
$hostHash = (Get-FileHash $backup -Algorithm SHA256).Hash.ToLower()
docker compose cp $backup db:/tmp/algosim_restore.dump
$contHash = (docker compose exec -T db sha256sum /tmp/algosim_restore.dump).Split(" ")[0].Trim().ToLower()
if ($contHash -ne $hostHash) { throw "RESTORE SHA256 MISMATCH!" }

# 3. Tạo lại CSDL sạch (tránh sót bảng mới như admin_notification_states) và nạp pg_restore
docker compose exec -T db psql -U algosim -d postgres -v ON_ERROR_STOP=1 -c "SELECT pg_terminate_backend(pid) FROM pg_stat_activity WHERE datname = 'algosim' AND pid <> pg_backend_pid();"
docker compose exec -T db psql -U algosim -d postgres -v ON_ERROR_STOP=1 -c "DROP DATABASE algosim; CREATE DATABASE algosim OWNER algosim;"
docker compose exec -T db pg_restore -U algosim -d algosim --no-owner --no-privileges /tmp/algosim_restore.dump
docker compose exec -T db rm -f /tmp/algosim_restore.dump

# 4. Quay lại image backend phiên bản trước (hoặc git revert tiến tới) rồi khởi động lại
docker compose up -d backend
```
