# OPERATIONS.md — Vận hành: cơ sở dữ liệu, migration, dependency

Tài liệu này gom các chính sách vận hành chi tiết (PostgreSQL backup/restore, Alembic, admin CLI, biến môi trường nâng cao). Hướng dẫn tổng quan cài đặt cục bộ, lưu trữ an toàn liên kết và triển khai production xem tại [`development/setup.md`](development/setup.md), [`development/storage.md`](development/storage.md) và [`deployment/production.md`](deployment/production.md). Nếu tài liệu mâu thuẫn với code/test: **code/test thắng** — sửa tài liệu.

## Vòng lặp sửa code — ĐỪNG chạy full suite sau mỗi lần sửa

Full suite là cổng **trước khi commit**, không phải phản hồi khi đang nghĩ. Chạy
nó sau mỗi lần sửa thì mỗi lần sửa mất hàng chục giây và mạch làm việc đứt —
đây là lỗi thói quen, không phải giới hạn của kho mã.

```bash
# --- FRONTEND: watch, chỉ chạy lại file liên quan (~1s) ---
cd frontend && npx vitest                       # để chạy nền, sửa tới đâu đỏ tới đó
cd frontend && npx vitest related src/simulations/domains/geometry/scene3d-view.tsx
cd frontend && npx vitest run -t "<tên test>"   # lọc theo tên

# --- BACKEND: chỉ chạy cái vừa đỏ ---
cd backend && .venv/Scripts/python.exe -m pytest -q -x --lf
cd backend && .venv/Scripts/python.exe -m pytest -q tests/geometry/test_geometry_kernel.py

# --- CỔNG TRƯỚC COMMIT (chỗ DUY NHẤT cần full) ---
cd backend && .venv/Scripts/python.exe -m pytest -q
cd frontend && npx vitest run && npm run build
```

Bộ chọn theo tác động (T0, W8) trả lời "sửa file này thì phải chạy gì":

```bash
cd frontend && node scripts/impact.mjs --files src/styles/global.css
```

⚠️ Script trình duyệt (`certify-*.mjs`, `audit-*.mjs`) **không** thuộc vòng lặp
này — mỗi lượt vài phút và cần Chrome. Chạy khi cần **bằng chứng**, không chạy
để lấy phản hồi. Ở giai đoạn Tin học, việc chúng hỏi mà vitest không hỏi được có cổng offline
tương ứng (`simulations/experience-gate.test.ts`, đã gỡ); ở miền hình học, phần thuần tính toán của
bộ đo trình duyệt có test node riêng (`frontend/scripts/compiler-scene-replay-lib.node-test.mjs`).

## "Sửa rồi mà nó vẫn nhận bản cũ" — BỐN tầng, bốn cách gỡ

Triệu chứng: sửa mã hoặc prompt, gửi lại đề, nhận **y nguyên kết quả cũ**. Không
lỗi, không cảnh báo. Bốn thứ khác nhau có thể đang giữ bản cũ, và **restart chỉ
gỡ được hai**.

| | Tầng | Giữ gì | Sửa gì thì dính | Gỡ bằng |
|---|---|---|---|---|
| ① | uvicorn **không** `--reload` | module Python đã import | mọi sửa `backend/app/**` | `docker compose restart backend`, hoặc `DEV_RELOAD=1` |
| ② | `gemini._skill_cache` | nội dung `skills/*.md` | sửa prompt | như ① |
| ③ | **cache exact** (Postgres) | envelope theo *(text đề chuẩn hoá + `CACHE_VERSION`)* | sửa mã/prompt mà không bump | `scripts/cache_clear.py`, hoặc bump |
| ④ | history `localStorage` (FE) | envelope đã xem | — | mở phiên MỚI, đừng mở lại phiên cũ |

**① là tầng nặng nhất và cũng lặng nhất.** `docker-compose.yml` mount
`./backend/app:/app/app` nên file trên đĩa luôn mới — dễ tưởng là đã ăn. Nhưng
uvicorn giữ module đã import trong bộ nhớ, nên sửa mã **không có tác dụng gì**
cho tới khi khởi động lại tiến trình.

```bash
DEV_RELOAD=1 docker compose up -d --build backend   # --build: CMD nằm TRONG image
```

`--build` là bắt buộc ở lần đầu: `CMD` được nướng vào image, nên `up -d` không
kèm `--build` sẽ dựng lại container từ image cũ và cờ không có tác dụng. Xác
nhận bằng log — phải thấy `Started reloader process … using WatchFiles`; thấy
`Started server process [1]` là **chưa** bật.

`WATCHFILES_FORCE_POLLING=1` đi kèm và **bắt buộc** cho bind mount từ host
Windows: inotify không lan qua ranh giới ấy, nên thiếu nó thì `--reload` bật mà
không bao giờ nạp lại — đổi một lỗi im lặng lấy một lỗi im lặng khác.

⚠️ **Polling có giá, và nó không nhỏ.** Đo được 2026-08-25 trên máy này: với
`DEV_RELOAD=1` đang chạy, một lượt `pytest` đầy đủ **không xong trong 10 phút**;
tắt đi thì **27,7 giây**. Polling quét cả cây `/app/app` qua ranh giới
Windows↔container, và nó tranh I/O với mọi thứ khác. Nên bật khi đang sửa vòng
lặp ngắn, **tắt trước khi chạy suite hay chạy lượt đo**:

```bash
docker compose up -d backend        # DEV_RELOAD mặc định 0 — polling tắt
```

**③ là tầng lừa người nhất**: restart xong, mã mới đã chạy, gửi lại **đúng đề
cũ** vẫn nhận kết quả cũ — vì khoá cache không dính dáng gì tới mã nguồn.

```bash
docker compose exec backend python scripts/cache_clear.py --liet-ke
docker compose exec backend python scripts/cache_clear.py --de "<đề>"
docker compose exec backend python scripts/cache_clear.py --cu    # mọi row khác CACHE_VERSION
```

Chạy **trong** container: `DATABASE_URL` trỏ `db:5432`, tên ấy chỉ phân giải
được trong mạng compose (chạy từ host sẽ lặng lẽ đụng SQLite, không phải DB
thật). `scripts/` được mount chỉ-đọc riêng cho việc này.

⚠️ `CACHE_VERSION` vẫn là **đường chính thức** để vô hiệu hoá cache khi đổi
prompt hoặc chính sách định tuyến — bump là một tuyên bố về hợp đồng, đọc được
trong lịch sử. `cache_clear.py` dành cho việc khác: thử đi thử lại một đề trong
lúc đang sửa, nơi bump số cho mỗi lần lưu file là vô nghĩa.

## Vòng phát triển backend — MỘT lệnh, và nó biết khi nào phải build lại

Tầng ① ở trên trả lời *"mã mới có chạy chưa"*. Câu còn lại đắt hơn và trước
2026-09-15 không có gì trả lời: **lúc nào PHẢI build lại image?** Đã cháy thật —
`pillow` được thêm vào `requirements.txt`, không ai build lại, và backend chết
với `ModuleNotFoundError: No module named 'PIL'` trong khi `backend/app` (bind
mount) vẫn mới tinh. Git HEAD không trả lời được câu ấy: commit tài liệu làm HEAD
đổi mà image không cần đụng, còn sửa `requirements.txt` chưa commit thì HEAD im.

```bash
backend/.venv/Scripts/python.exe backend/scripts/dev_backend.py up      # LỆNH CHUẨN
backend/.venv/Scripts/python.exe backend/scripts/dev_backend.py check   # chỉ đọc, MỘT quyết định
backend/.venv/Scripts/python.exe backend/scripts/dev_backend.py status  # danh tính image ↔ nguồn
```

`up` = check → (build backend nếu ĐẦU VÀO IMAGE đổi) → dựng lại container backend
với `docker-compose.dev.yml` (`DEV_RELOAD=1`) → chờ healthcheck. Không `--build`
thừa, không đụng service `db`, không `down`, không xoá volume, không thử lại khi
build hỏng.

**Thẩm quyền là `Dockerfile` + `.dockerignore` + khối `backend` của compose**, đọc
bằng máy chứ không phải danh sách viết tay:

| Sửa gì | Lớp | Launcher làm gì |
|---|---|---|
| `backend/app/**/*.py` | `SOURCE_HOT_RELOAD` | không gì cả — uvicorn `--reload` nạp lại |
| `requirements.txt` · `Dockerfile` · `.dockerignore` · `alembic/**` | `IMAGE_REBUILD_REQUIRED` | build **riêng** backend một lần, rồi dựng lại container |
| `docker-compose*.yml` · `backend/.env` | `CONTAINER_RECREATE_REQUIRED` | dựng lại container backend |
| file mới trong `alembic/versions/` (hoặc DB lệch head) | `MIGRATION_APPROVAL_REQUIRED` | **DỪNG trước build/start** |
| `docs/**` · `frontend/**` · `backend/tests/**` | `NO_ACTION` | không gì cả |

`backend/app` **không** nằm trong dấu vân tay rebuild vì bind mount che nó: mã ấy
đến từ đĩa host lúc chạy, không từ image. Xem danh sách đầy đủ bằng
`dev_backend.py fingerprint --files` (hiện 10 file), và phân loại cây làm việc
hiện tại bằng `dev_backend.py classify`.

⚠️ **Cổng migration KHÔNG tự mở.** `CMD` của image chạy `alembic upgrade head` lúc
khởi động, nên start một container trên image có revision mới là đủ để schema đổi
**âm thầm**. Launcher từ chối build/start khi DB khác head nguồn; duyệt migration
là việc của người, và sao lưu trước (`pg_dump -Fc`) là bước đầu tiên.

⚠️ `--reload` chỉ theo dõi `*.py`. Sửa `app/ai/skills/*.md` vẫn cần
`docker compose restart backend` (xem ② ở trên).

Container backend nay có **healthcheck** gọi `GET /api/health` bằng Python của
chính image (không `curl`): `docker compose ps` phân biệt được *đang chạy* với
*phục vụ được*.

## Cơ sở dữ liệu & migration

### Runtime mặc định & kiểm thử cục bộ

Runtime mặc định dùng `HYBRID_ROUTE_MODE=local-only-scoped` (`0` external cloud call). Đường dẫn cache Model 1 SLM giải quyết tự động theo thứ tự ưu tiên khả chuyển trong `resolve_local_slm_cache_dir()` (`AXO_LOCAL_SLM_DIR` / `AXO_SLM_CACHE_DIR` → kho chia sẻ nếu có → `~/.cache/axo-slm`); đường dẫn kho lưu trữ chuẩn giải quyết qua `AXO_STORAGE_ROOT` (test harness `backend/tests/conftest.py` tự cung cấp mặc định khả chuyển khi biến chưa đặt). Cấu hình opt-in nâng cao (`P11`, `Rel98`, `AXO_VACL_MODE`) xem ở cuối file.

**PostgreSQL 16** chạy trong Docker (service `db`, dữ liệu bền trong volume
`pgdata`). Bảng: `simulation_cache` (cache envelope đã validate),
`simulation_patterns`, `reuse_metrics` — toàn dữ liệu server tự sinh, tái tạo
được. Code dùng SQLAlchemy nên chạy backend ngoài Docker mà không đặt
`DATABASE_URL` sẽ tự rơi về SQLite:

```bash
cd backend && python -m venv .venv && .venv/Scripts/pip install -r requirements-dev.txt
.venv/Scripts/python -m uvicorn app.main:app --port 8000
```

**`pytest` KHÔNG chạy trên `backend/algosim.db`.** `conftest.py` trỏ
`DATABASE_URL` sang một file tạm đặt tên theo PID, nên mỗi lượt pytest có DB
riêng và DB dev của bạn không bao giờ bị test ghi vào. Hệ quả cần biết: dữ liệu
test **không** hiện ra trong `algosim.db`. Đặt `DATABASE_URL` tường minh thì
lượt đó thắng — `setdefault`, không gán đè. Khoá bởi
`tests/test_db_ownership.py`.

⚠️ **Suite treo mà không có test nào chậm?** Đếm tiến trình pytest trước khi đi
tìm test có lỗi:

```powershell
Get-CimInstance Win32_Process -Filter "Name='python.exe'" | Select ProcessId,CommandLine
```

Đo được 2026-08-25: một lượt full treo quá 600 giây (lượt trước đó 27 giây) khi
có **bốn** tiến trình pytest cùng chạy từ hai phiên làm việc song song. CPU gần
bằng không — chờ khoá. Bản vá DB riêng ở trên gỡ nguyên nhân *đã xác định được*
là tranh file SQLite; **chưa** đo được rằng chạy song song nay đã hoàn toàn an
toàn, vì lượt đo lại bị chính vòng lặp chờ bận của người đo làm nhiễu. Còn một
nghi phạm chưa chứng minh: `_windows_fixed_socketpair` trong `conftest.py` gọi
`connect()`/`accept()` **không đặt timeout**, nên dưới áp lực cổng ephemeral nó
có thể chờ vô hạn. Chưa dựng lại được một ca hỏng ổn định ⇒ chưa vá (sửa mù một
treo không tái hiện được là cách đẻ ra lỗi thứ hai).

**Migration (Alembic) & Cổng an toàn dữ liệu (`DB-SAFETY-CLOSURE`).** Trên DB bền (Postgres), schema tiến hoá qua Alembic — container tự chạy cổng kiểm tra `python alembic/migration_preflight.py --startup` rồi mới chạy `alembic upgrade head` (và `env.py` tiếp tục khóa kiểm tra trước mọi `upgrade`/`downgrade` trực tuyến):
- Mọi thao tác phá hủy (`op.drop_table`, `op.drop_column`, `DROP TABLE`, `TRUNCATE`, `DELETE FROM`) **bị chặn tuyệt đối lúc khởi động** (`ALGOSIM_STARTUP_MODE=1` -> exit `23`).
- DB có dữ liệu sẵn nhưng chưa có bảng/bản ghi `alembic_version` (`UNSTAMPED_EXISTING_DATABASE`) **bị từ chối nâng cấp tự động** để tránh lệch hoặc ghi đè schema ngoài kiểm soát — bắt buộc sao lưu + kiểm chứng restore độc lập trước khi xử lý thủ công.
- Revision `f8a2c41d9e05` giữ nguyên trạng 5 bảng Classroom cũ (`classrooms`, `class_memberships`, `assignments`, `practice_sessions`, `classroom_sessions`) nếu đã tồn tại, và `env.py` loại trừ 5 bảng di sản này khỏi phép so `alembic check`.
Khi đổi model trong `app/persistence/`:

```bash
cd backend
.venv/Scripts/alembic revision --autogenerate -m "mô tả thay đổi"   # sinh migration
.venv/Scripts/alembic upgrade head                                   # áp dụng
```

**Quyền sở hữu schema (DB-HARDEN-2).** Hai dialect là *lựa chọn thay thế* theo
môi trường, không phải bản sao ghi song song:

| | SQLite | PostgreSQL |
|---|---|---|
| Vai trò | test offline, dev nhanh, DB ephemeral | DB triển khai BỀN |
| Tạo/tiến hoá schema | `create_all()` được phép (lưới an toàn) | **CHỈ Alembic** (`alembic upgrade head`) |
| Runtime `create_all()` | có | **không** — thiếu schema phải hỏng thật, không tự vá |

Quyết định dựa trên **dialect metadata thật** (`engine.dialect.name`), không
string-check URL. `init_db()` là no-op trên Postgres — Alembic là nguồn tiến hoá
schema DUY NHẤT (bất biến #19 trong `ARCHITECTURE_MAP.md`).

**Kiểm tra (offline, không cần Docker):**

```bash
cd backend
.venv/Scripts/python -m pytest tests/test_migration_drift.py   # cổng chống trôi: model ↔ head migration
```

Cổng này cũng chạy trong suite mặc định `pytest` — đổi model mà quên tạo
migration là test ĐỎ. (Tương đương `alembic check`, chạy trên SQLite tạm.)

**Smoke Postgres thật (opt-in, cần Docker):** driver `psycopg2-binary` đã nằm
trong `requirements.txt` và được `requirements-dev.txt` kế thừa qua `-r`, nên
setup dev chuẩn (`pip install -r requirements-dev.txt`) đã đủ — không cần cài tay.

```bash
cd backend
.venv/Scripts/python -m pytest -m postgres   # spin container throwaway (KHÔNG đụng pgdata), migrate+ghi/đọc+restart+alembic check
```

> Lần ĐẦU chuyển một volume Postgres cũ (tạo bằng `create_all`, chưa có
> `alembic_version`) sang Alembic có HAI đường AN TOÀN:
> **(A)** dữ liệu bỏ được (chỉ là cache) → `docker compose down -v` rồi rebuild
> cho volume mới sạch; **(B)** muốn giữ dữ liệu → `alembic stamp head` **chỉ khi**
> operator đã xác nhận schema hiện có KHỚP head migration. Tuyệt đối **không**
> tự động stamp một DB lạ — làm vậy sẽ giấu drift.

## Quyền sở hữu dependency (Python)

Hệ dependency **duy nhất** là pip + hai file requirements (không dùng
Poetry/uv/pipenv, không pyproject/lockfile). Mỗi dep khai **đúng một chỗ**:

| Manifest | Vai trò (nguồn chân lý) | Ai dùng |
|---|---|---|
| `backend/requirements.txt` | **runtime** — mọi dep chạy app (gồm `psycopg2-binary`) | `Dockerfile`, lệnh chạy app |
| `backend/requirements-dev.txt` | **dev/test** — kế thừa runtime qua `-r requirements.txt`, chỉ thêm tool test (`pytest`) | setup standalone `pip install -r requirements-dev.txt` |

**Luật cho người/agent đóng góp:** **Không** tạo file manifest hay lockfile
dependency mới theo kiểu tùy tiện. Trước khi thêm dep, **kiểm chính sách hiện có**
và dùng lại nguồn chân lý sẵn có (runtime → `requirements.txt`; chỉ-test →
`requirements-dev.txt`). Không nhân bản cùng một dep qua nhiều manifest. Dep chỉ
cần cho một lần kiểm thủ công thì **đừng commit** trừ khi nó thành workflow bền.

## Triển khai Frontend trên Vercel (`hoclieu.tech`)

- Cấu hình triển khai chính thức đặt duy nhất tại [`frontend/vercel.json`](../frontend/vercel.json) (Root Directory trên Vercel là `frontend`). Vercel **chỉ** chạy Frontend SPA (React, TypeScript, Vite, Landing, Workspace, Library, Admin UI, Scene3D trên trình duyệt) — không triển khai FastAPI hay database trên Vercel.
- Mỗi lần build frontend tạo thêm `dist/build-provenance.json` (dev server phục vụ tại `/build-provenance.json`, `Cache-Control: public, max-age=0, must-revalidate` trong `vercel.json`) mang `git_sha`, `branch`, `cache_version`, `app_version`, `built_at_utc` để đối chiếu trực tiếp bản đang phục vụ trên `https://hoclieu.tech/build-provenance.json`. Kiểm chứng hygiene + CI chạy tự động qua `.github/workflows/ci.yml`.
- Hướng dẫn cấu hình Dashboard, SPA rewrite loại trừ `/api/*` & `/assets/*`, cache, security headers, điều tra lỗi 404 và rollback xem tại [`docs/architecture/VERCEL_FRONTEND_DEPLOYMENT_RUNBOOK.md`](architecture/VERCEL_FRONTEND_DEPLOYMENT_RUNBOOK.md).

## Triển khai Backend & PostgreSQL trên VPS riêng (Production Runbook)

> **Trạng thái hiện tại:** `BACKEND_DEPLOYMENT_PENDING` (chỉ áp dụng khi Owner triển khai VPS Ubuntu/Linux và cấu hình DNS/TLS thật; không tự tạo VPS hay sửa DNS tự động).  
> **Integrated Backend Release / Code Candidate:** hỗ trợ hardening Auth/Cookie/CORS/DB (bao gồm fail-closed PostgreSQL `DATABASE_URL` và HTTPS non-loopback `ALGOSIM_PUBLIC_APP_URL` khi `ALGOSIM_ENV=production`) + xác thực Reverse Proxy peer & CSRF middleware. (`CACHE_VERSION` hiện hành đọc từ runtime `app/main.py`.)

1. **Yêu cầu Linux runtime:** Ubuntu 22.04 LTS hoặc 24.04 LTS (`x86_64`), Python 3.12 (nếu chạy ngoài Docker) và bộ thư viện hệ thống chuẩn cho PyMuPDF/Pillow trong image `python:3.12-slim`. Lưu ý kỹ thuật: gói `llama-server.exe` nghiên cứu hiện là bản Windows-only; nếu bật Local SLM trên VPS Linux, phải biên dịch hoặc cung cấp `llama-server` Linux (`x86_64`) riêng.
2. **Yêu cầu Docker & Docker Compose:** Docker Engine >= 24 và Docker Compose v2 plugin (`docker compose version`); không dùng `docker-compose` v1.
3. **Tài nguyên CPU / RAM / Disk:** Phân biệt rạch ròi theo môi trường đo thực tế — (a) **Windows local (live server):** backend idle ~103 MiB RAM, served 1 ca offline ~110 MiB (`llama.cpp` 0.6B GGUF nạp model ~973–1,044 MiB RSS); (b) **Docker local (isolated test):** kiểm chứng trực tiếp bằng build image (`python:3.12-slim`, ~451.5 MiB) + PostgreSQL 16 + Alembic 8 revisions (`ExitCode=0`, healthcheck healthy sau ~6s); (c) **Linux VPS:** chưa đo thực tế trên hạ tầng đích (`NOT_MEASURED`), khuyến nghị đo tải thực tế trên VPS trước khi chốt cấu hình tối thiểu cho GGUF + Postgres + Nginx.
4. **Build & Khởi động Backend (production):** dùng `backend/Dockerfile` (`DEV_RELOAD=0`, `ALGOSIM_STARTUP_MODE=1`, 1 worker `uvicorn app.main:app --host 0.0.0.0 --port 8000`) với build command:
   ```bash
   docker build -t algosim-backend:473cb68de \
     --build-arg GIT_SHA=473cb68ded13d35f413032e9c45aea36960928ea \
     --build-arg BUILD_TIME=$(date -u +%Y-%m-%dT%H:%M:%SZ) ./backend
   ```
   Giữ `HYBRID_ROUTE_MODE=local-only-scoped` làm mặc định trong runtime nội địa (`gemini.py` & `GEMINI_API_KEY` đã ngừng sử dụng ở runtime từ Candidate 165; `HYBRID_ROUTE_MODE=live` trả `503 INVALID_HYBRID_ROUTE_MODE`). Lưu ý CVE build-time tool `pip 25.0.1` trong image gốc `python:3.12-slim` không được nạp lúc runtime (0 CVE trên cả 34 runtime packages), khuyến nghị quét OS image (`trivy`/`docker scout`) trong pipeline CI/VPS khi triển khai.
5. **Thiết lập PostgreSQL 16 nội bộ:** dùng service `db` (`postgres:16-alpine`) chỉ kết nối trên bridge network nội bộ Compose hoặc bind `127.0.0.1`; **tuyệt đối không** publish port `5432` ra Internet (`0.0.0.0:5432` bị cấm). Đặt mật khẩu mạnh trong tệp env bảo mật trên VPS (không dùng mật khẩu dev mặc định). Chuỗi `postgres://` / `postgresql://` được chuẩn hoá tự động sang `postgresql+psycopg2://` tại `backend/app/persistence/db.py`; khuyến nghị gắn `?connect_timeout=3` vào `DATABASE_URL` để `/api/health` trả `503` nhanh khi DB gián đoạn thay vì chờ timeout TCP mặc định (~8s).
6. **Persistent Volumes:** gắn volume bền `pgdata:/var/lib/postgresql/data` và thư mục backup ngoài container (`/var/backups/algosim`, quyền sở hữu hạn chế).
7. **Cung cấp Model Artifact (GGUF, nếu bật route `local-slm` / Model 2):** lưu tệp `.gguf` trên đĩa host/volume chỉ-đọc ở thư mục ngoài kho Git, xác minh checksum SHA-256 trước khi gắn biến môi trường model path (`LOCAL_SLM_MODEL_PATH`, `AXO_MODEL2_POLICY_*`).
8. **Biến môi trường production:** khởi tạo `/etc/algosim/backend.env` (hoặc tệp `.env` phân quyền `0600`) tham chiếu từ [`backend/.env.example`](../backend/.env.example) (`ALGOSIM_ENV=production`, `DATABASE_URL=postgresql+psycopg2://...` bắt buộc, `ALGOSIM_PUBLIC_APP_URL=https://hoclieu.tech` HTTPS non-loopback bắt buộc, `ALGOSIM_OTP_SECRET`, `EMAIL_ENABLED=true`, `RESEND_API_KEY`, `EMAIL_FROM` đã xác thực DNS Resend, `TRUST_PROXY_HEADERS=1`, và `CORS_ALLOW_ORIGINS` nếu có nhiều origin như apex + `www`). Không commit tệp env thật vào Git.
9. **Quy trình Migration (Alembic):** trước khi `up -d` trên DB có sẵn dữ liệu, sao lưu `pg_dump -Fc`. Container tự chạy `python alembic/migration_preflight.py --startup && alembic upgrade head` (`ALGOSIM_STARTUP_MODE=1` chặn `DROP TABLE`/`DROP COLUMN`/`TRUNCATE`/`DELETE FROM` và chặn `UNSTAMPED_EXISTING_DATABASE`). Không tự chạy `alembic stamp` trên DB chưa kiểm tra.
10. **Quyền Non-root trong Container:** [`backend/Dockerfile`](../backend/Dockerfile) tạo và chuyển sang user `app`, đặt `ENV HOME=/tmp` (thư mục `/tmp` cho phép ghi file tạm bởi Python/Pillow/PyMuPDF), mount `./backend/scripts:/app/scripts:ro` khi dùng Compose; không dùng container `privileged`.
11. **Reverse Proxy (Nginx) & Ranh giới tin cậy `UVICORN_FORWARDED_ALLOW_IPS`:**
    - Trên VPS dùng Docker Compose override: **chỉ** publish backend ở `127.0.0.1:8000:8000` (không mở `8000` ra public) và thêm `restart: unless-stopped`.
    - Nếu Nginx chạy trực tiếp trên host VPS (`proxy_pass http://127.0.0.1:8000`), giữ `UVICORN_FORWARDED_ALLOW_IPS=127.0.0.1` và `TRUST_PROXY_HEADERS=1`; ứng dụng chỉ tin `X-Forwarded-For` / `X-Forwarded-Proto` khi peer TCP trực tiếp nằm trong `UVICORN_FORWARDED_ALLOW_IPS` và chọn IP hop ngoài cùng bên phải không thuộc dải proxy tin cậy (chặn giả mạo `X-Forwarded-For` chèn từ client). Nginx vẫn phải ghi đè `proxy_set_header X-Forwarded-Proto $scheme; proxy_set_header X-Forwarded-For $remote_addr;` (hoặc `$proxy_add_x_forwarded_for`).
    - Nếu Nginx chạy trong một container Compose riêng giao tiếp qua Docker bridge network, peer IP mà uvicorn nhìn thấy là IP của container/bridge Nginx chứ **không** phải `127.0.0.1`; khi đó phải đặt `UVICORN_FORWARDED_ALLOW_IPS=<IP-hoặc-subnet-bridge-nội-bộ-Nginx>` (tuyệt đối không đặt `*` nếu cổng backend còn mở ra ngoài).
12. **Chứng chỉ HTTPS / TLS:** cấp chứng chỉ Let's Encrypt qua Certbot cho subdomain API (ví dụ `api.hoclieu.tech`) với auto-renew systemd timer và chuyển hướng HTTP `:80` → HTTPS `:443`, bật `Strict-Transport-Security`.
13. **Cấu hình DNS / Subdomain:** tạo bản ghi `A` (hoặc `AAAA`) cho subdomain đề xuất `api.hoclieu.tech` trỏ về IP công khai của VPS khi triển khai; không giả định DNS đã trỏ trước khi VPS sẵn sàng.
14. **CORS:** đặt `CORS_ALLOW_ORIGINS=https://hoclieu.tech,https://www.hoclieu.tech` (`allow_credentials=True`). Tuyệt đối không đặt wildcard `*` khi cho phép gửi cookie phiên.
15. **Cookie & Phiên đăng nhập (`hoclieu.tech` ↔ `api.hoclieu.tech`):** hai tên miền này là **cross-origin nhưng same-site** (cùng site `hoclieu.tech`, cùng HTTPS). Với `COOKIE_SECURE=1`, `HttpOnly=True`, `COOKIE_SAMESITE=lax`, trình duyệt vẫn gửi cookie phiên `algosim_session` cho `fetch(..., { credentials: "include" })` từ `https://hoclieu.tech` tới `https://api.hoclieu.tech`. Không chuyển session token sang `localStorage`.
16. **Bảo vệ CSRF:** lớp bảo vệ kép gồm `SameSite=Lax` + CORS allowlist tường minh + middleware kiểm tra `Origin` / `Referer` / `Sec-Fetch-Site` trên mọi phương thức ghi trạng thái `/api/*` (trừ `/api/preview/hybrid` vốn có cổng từ chối mọi `Origin` riêng); mọi `Origin` lạ hoặc `null` hoặc `Sec-Fetch-Site: cross-site` bị chặn `403`. Không tắt cookie `HttpOnly`/`SameSite`.
17. **Rate Limiting:** lớp ứng dụng chặn brute-force đăng nhập/đăng ký/khôi phục mật khẩu (`AUTH_RATE_LIMIT_MAX_ATTEMPTS=15`, `AUTH_RATE_LIMIT_IP_MAX_ATTEMPTS=240`, cửa sổ `60s`, trả `429` + `Retry-After`, tự đẩy các bucket cũ nhất khi chạm ngưỡng `_AUTH_RATE_MAX_BUCKETS=4096`); đăng nhập thành công hoàn trả 1 slot bucket IP chung để tránh khóa nhầm cả lớp học dùng chung NAT trường học. **Giới hạn kiến trúc:** bộ đếm nằm trong bộ nhớ tiến trình (`per-worker`) — chỉ dùng **1 worker Uvicorn** hoặc gắn thêm store dùng chung / `limit_req_zone` ở Nginx trước khi mở rộng đa worker.
18. **Health vs Readiness (tránh restart loop):** phân tách `/api/diagnostics/runtime` (liveness — không phụ thuộc DB, luôn trả `200` khi tiến trình sống) và `/api/health` (readiness — kiểm tra DB, trả `503 {"ok": false, "dbConnected": false}` khi mất kết nối DB mà không lộ traceback/connection string). Trên VPS/orchestrator, gắn liveness probe vào `/api/diagnostics/runtime` và readiness probe vào `/api/health` để mất kết nối DB thoáng qua không gây vòng lặp restart container.
19. **Logging:** thu log stdout/stderr của Nginx và container backend qua `journald` / Docker json-file với giới hạn xoay vòng (`max-size: 50m`, `max-file: 5`); không in mật khẩu thô, JWT/session token, API key hoặc traceback xuống response HTTP.
20. **Sao lưu & Khôi phục DB:** lên lịch `docker compose exec -T db pg_dump -U algosim -d algosim -Fc > /var/backups/algosim/algosim_$(date +%F_%H%M).dump`, đồng bộ bản sao mã hóa ra ngoài VPS, và diễn tập `pg_restore` vào DB thử nghiệm định kỳ trước mọi lần nâng cấp lớn.
21. **Khởi động lại (Restart):** dùng `docker compose up -d` (với `DEV_RELOAD=0` ở production) hoặc `docker compose restart backend` khi cập nhật config/prompt; không bật `--reload` trên VPS.
22. **Rollback:** giữ tag image ổn định trước đó; nếu gặp lỗi runtime không kèm migration phá hủy, chạy lại image tag cũ hoặc `git revert <commit>` (chỉ tiến tới trên `main`). Nếu có thay đổi schema, khôi phục bản `pg_dump -Fc` đã kiểm chứng trước khi quay lại code cũ.
23. **Firewall VPS (`ufw` / nftables):** chỉ mở `22/tcp` (khuyến nghị giới hạn IP SSH/key-only), `80/tcp`, `443/tcp`; chặn hoàn toàn `5432/tcp` và `8000/tcp` từ bên ngoài.
24. **Kết nối từ Vercel Frontend:** không hardcode `localhost` hay origin giả vào `frontend/vercel.json`. Khi `https://api.hoclieu.tech` đã hoạt động và đóng gói frontend/API base hoặc rewrite phù hợp: lưu ý nếu đi qua Vercel External Rewrite `/api/:path*` có trần nền tảng **120s timeout** và **4.5 MB request body**, còn gọi trực tiếp `https://api.hoclieu.tech` qua CORS + same-site cookie tránh được trần 4.5 MB/120s này khi tải ảnh/PDF bài toán lớn.
25. **Smoke test trên VPS sau triển khai:**
    ```bash
    curl -sS -i https://api.hoclieu.tech/api/diagnostics/runtime
    curl -sS -i https://api.hoclieu.tech/api/health
    curl -sS -i -X OPTIONS https://api.hoclieu.tech/api/auth/login -H "Origin: https://hoclieu.tech" -H "Access-Control-Request-Method: POST"
    curl -sS -i -X POST https://api.hoclieu.tech/api/auth/logout -H "Origin: https://evil.example"   # phải trả 403 (CSRF guard)
    # Kiểm tra đăng nhập sai lặp lại trả 429 + Retry-After, cookie trả HttpOnly; Secure; SameSite=Lax, và x-content-type-options: nosniff
    ```

## Tài khoản Admin, email giao dịch & khôi phục mật khẩu

> Run `authentication-account-recovery` (2026-11-28). Không lệnh nào dưới đây tự chạy khi backend khởi động.

### Admin duy nhất

- Backend **không bao giờ** tự tạo hay tự đổi mật khẩu Admin. Điền `ADMIN_PASSWORD` vào `backend/.env` không tạo tài khoản; công cụ duy nhất là `scripts/manage_admin.py`, chạy trên **đúng CSDL mà backend đang dùng**.
- Đăng nhập Admin: `ADMIN_USERNAME` (mặc định `admin`) hoặc email của tài khoản Admin — cả hai là cùng một bản ghi `role = "admin"`. `ADMIN_EMAIL` lệch email đã lưu không còn khoá đăng nhập bằng tên khi chỉ có một Admin; nhiều Admin ⇒ đăng nhập bằng tên bị từ chối (fail-closed).
- Admin không dùng "Quên mật khẩu" công khai (phản hồi vẫn trung tính); khôi phục bằng `manage_admin.py --apply` trên máy chủ. Các endpoint `/api/admin/users` (POST/PATCH/DELETE) chặn tạo thêm, nâng cấp, hạ cấp, khóa, bật `mustChangePassword` hoặc xóa tài khoản `admin` duy nhất (`403`/`400`); `_record_audit_log` lưu `time_ts` theo giây epoch 32-bit vừa chuẩn `INTEGER` trên PostgreSQL, và `_ensure_admin_tables` chỉ chạy `create_all` trên SQLite.

| Môi trường | Kiểm tra (chỉ đọc) | Tạo lần đầu / đồng bộ mật khẩu |
|---|---|---|
| Docker Compose (local) | `docker compose exec backend python scripts/manage_admin.py --check` | `docker compose exec backend python scripts/manage_admin.py --apply --create-if-missing` |
| Chạy trực tiếp trên Windows (không `DATABASE_URL`) | `backend\.venv\Scripts\python.exe backend\scripts\manage_admin.py --check` | `... manage_admin.py --apply --create-if-missing` (ghi vào SQLite `backend/algosim.db`) |
| VPS (PostgreSQL) | như Docker Compose, trong thư mục triển khai | như Docker Compose |

`--check` in `databaseTarget` (không kèm mật khẩu), `alembicRevision`, `adminCount`, email đã che và `diagnosis`. Đổi `backend/.env` thì phải **tạo lại** container (`docker compose up -d --force-recreate backend`) — `docker compose start`/khởi động lại Docker Desktop giữ nguyên biến môi trường cũ của container.

### Email giao dịch (Resend)

- Biến: `EMAIL_PROVIDER=resend`, `RESEND_API_KEY` (bí mật, chỉ trong `.env` của máy chủ), `EMAIL_FROM="Axo <noreply@mail.hoclieu.tech>"`, `EMAIL_ENABLED`, `EMAIL_VERIFICATION_TOKEN_TTL_MINUTES=1440`, `PASSWORD_RESET_TOKEN_TTL_MINUTES=15`, `ALGOSIM_PUBLIC_APP_URL` (liên kết trong thư luôn dựng từ biến này, không từ Host header). Mẫu: [`backend/.env.example`](../backend/.env.example).
- Thiếu cấu hình ⇒ không khả dụng một cách trung thực: `GET /api/auth/recovery-status` trả `false`, đăng ký vẫn thành công (`verification.status = "unavailable"`), không giả vờ đã gửi.
- Hợp đồng chẩn đoán mail & dự phòng dung lượng: `emailReadiness` giữ nguyên hợp đồng `5` khóa (`provider`, `enabled`, `senderDomain`, `available`, `issues`), đồng thời `/api/admin/overview` và `scripts/email_smoke_test.py --check` bổ sung `emailDiagnostics` (`warnings`, `publicAppUrl`, `publicAppUrlConfigured`, `otpSecretConfigured`, `resendApiKeyPresent`); gửi mail qua Resend đặt chỗ quota nguyên tử trước (`_reserve_volume_slot`) và chỉ hoàn tác slot + thu hồi token (`is_definite_non_delivery`) khi nhà cung cấp chắc chắn từ chối trước khi phát (`EMAIL_NOT_CONFIGURED`, `EMAIL_VOLUME_LIMIT`, `PROVIDER_RATE_LIMITED`, `PROVIDER_HTTP_400/401/403/404/422`). Các lỗi mơ hồ trên đường truyền (`PROVIDER_TIMEOUT`, `PROVIDER_NETWORK_ERROR`, `TRANSPORT_EXCEPTION`, `PROVIDER_HTTP_5xx`) **giữ nguyên** slot quota và giữ token hiệu lực để tránh phát vượt trần hoặc vô hiệu hóa liên kết đã đi trên đường truyền.
- Kiểm tra: `python scripts/email_smoke_test.py --check` (`available: false` trả exit code `1` đúng hợp đồng khi `EMAIL_ENABLED=false`) · gửi một thư thử (chủ động, chỉ khi có phê duyệt Owner + recipient + cap): `--send --to <địa chỉ>` · trạng thái giao: `--status <email-id>`. Kết quả `accepted` nghĩa là Resend đã nhận yêu cầu (`deliveryVerified: false`), không phải người nhận đã nhận thư. Với API key chỉ có quyền `Sending access` (tối thiểu đặc quyền), `--status` trả trạng thái `unsupported_by_key_scope` (`SENDING_ACCESS_KEY_ONLY`, exit `0`) và hướng dẫn kiểm tra `Delivered`/`Bounced` trên Resend Dashboard (không nâng khóa lên `Full access`).
- **Giới hạn & lưu ý đa worker:** khoảng chờ 60 giây giữa hai thư cùng mục đích cho một tài khoản (lưu trong CSDL); `EMAIL_MAX_PER_RECIPIENT_PER_HOUR=5` (`1..50`), `EMAIL_MAX_PER_HOUR=100` (`1..10000`), và trần trượt 24 giờ toàn cục `EMAIL_MAX_PER_DAY=100` (`1..100000`, `_DAY_WINDOW_S=86400.0`); giới hạn tốc độ endpoint xác thực dùng `AUTH_RATE_LIMIT_*`. **Giới hạn kiến trúc:** `_RECIPIENT_SENDS`, `_GLOBAL_SENDS` và `_GLOBAL_DAILY_SENDS` giữ bằng `_VOLUME_LOCK` trong RAM tiến trình — chính xác với cấu hình **1 worker Uvicorn**; khi mở rộng đa worker bắt buộc đồng bộ quota qua PostgreSQL hoặc Redis.

### Giám sát CSDL, Hạ tầng & Cấu hình Admin

- Tab Tổng quan Admin (`GET /api/admin/overview` → thẻ `#admin-overview-db-panel`) chạy probe `SELECT 1` độc lập theo session đang bind (`caller.db.get_bind().dialect.name`), đo độ trễ thực (`select1LatencyMs`), tra cứu động head Alembic qua `ScriptDirectory` (`_resolve_alembic_script_head()` — không hardcode revision; hiện tại `a4d7e2b9c5f1`, trả `alembicHead` và `alembicUpToDate`), báo cáo `dbPoolSupported` (`false` trên SQLite để hiển thị `Không áp dụng pool (SQLite)`, `true` trên PostgreSQL kèm `dbPool`), trả `None` (`null` / `—` trên UI) thay vì `0` giả khi không truy vấn được bảng đếm (`totalHistoryEntries`, `cachedProblemsCount`, `totalSavedSimulations`, `totalSharedSimulations`, `totalActiveSessions`), cùng `emailDiagnostics` và `localOcrAvailable`.
- Cài đặt hệ thống lưu bền qua `PUT /api/admin/settings` (`studentDailyLimit`, `teacherDailyLimit`, `guestTrialLimit`, `allowNewRegistrations`, `maintenanceMode`). Khi `maintenanceMode=true`, mọi luồng phân tích/thư viện/chia sẻ/đăng nhập/đăng ký công khai bị chặn `503` (Admin giữ quyền đăng nhập để mở lại; `/api/health` và `/api/auth/me` phản ánh `maintenanceMode`, `#composer-server-status-notice` hiển thị banner bảo trì). Khi `allowNewRegistrations=false`, `POST /api/auth/register` công khai trả `403`, Admin tạo thủ công qua `POST /api/admin/users` vẫn `200`. `PATCH /api/admin/users/{id}` (`AdminUpdateUserBody`) xác thực chặt `422` (`dailyLimit`/`customDailyLimit`: `1..1000`, `tokenCap`: `1000..10000000`, `bonusQuotaToday`: `0..500`, chặn `bool`/kiểu sai, reset theo ngày UTC).

### Migration `b6d2f0a8c4e1` và CSDL Docker cũ

- `b6d2f0a8c4e1` chỉ **thêm** `auth_tokens`, `email_verifications`; Dockerfile chạy `migration_preflight.py --startup && alembic upgrade head` khi khởi động. Trên SQLite cục bộ, backend tự tạo hai bảng còn thiếu; trên PostgreSQL schema thuộc về Alembic.
- CSDL Postgres tạo bởi image cũ (trước khi có preflight) có thể đứng ở `a1c7e4b90d52` trong khi runtime đã tự tạo các bảng quản trị của `d5f9b82c3a14`/`e437149641fa` ⇒ preflight chặn (`PARTIAL_MIGRATION_PRE_EXISTING_OBJECT`). Quy trình hoà giải đã thử trên bản sao schema (xem báo cáo run), luôn **sao lưu trước**:
  ```powershell
  docker compose stop backend
  docker compose build backend
  docker compose exec -T db pg_dump -U algosim -d algosim -Fc > algosim_backup.dump
  docker compose run --rm --no-deps backend python -m alembic upgrade a1c7e4b90d52:c4e8a91b2f03 --sql | docker compose exec -T db psql -U algosim -d algosim -v ON_ERROR_STOP=1
  docker compose run --rm --no-deps backend python -m alembic stamp --purge e437149641fa
  docker compose up -d --build --force-recreate backend
  ```
  Bước `stamp --purge` vẫn đi qua cổng preflight (kiểm tra schema khớp tuyệt đối với `e437149641fa`) — nếu báo `INVALID_STAMP_SCHEMA_MISMATCH` thì dừng lại và đối chiếu, không ép.

### Khôi phục sao lưu PostgreSQL an toàn (Rollback `pg_restore` trên Windows & Linux)

- **Tuyệt đối không** pipe tệp nhị phân `pg_dump -Fc` qua PowerShell (`Get-Content -Raw -Encoding Byte ... | docker compose exec -T db pg_restore ...`): đường ống byte của PowerShell trên Windows có thể làm hỏng tệp nhị phân hoặc không tương thích giữa Windows PowerShell 5.1 và PowerShell 7.
- Luôn sao chép trực tiếp tệp `.dump` vào container bằng `docker compose cp`, đối chiếu mã băm SHA-256 trước khi nạp, và lưu ý rằng `pg_restore --clean --if-exists` **không** tự xóa các bảng mới được migration thêm sau thời điểm tạo bản sao lưu (ví dụ `auth_tokens`, `email_verifications`) trừ khi khôi phục vào một CSDL sạch vừa tạo lại:
  ```powershell
  # 1. Dừng backend để tránh ghi đồng thời
  docker compose stop backend

  # 2. Sao chép bản sao lưu vào container db và xác minh nguyên vẹn SHA-256
  $backup = "<backup_dir>\algosim_backup_YYYYMMDD_HHMMSS.dump"
  $hostHash = (Get-FileHash $backup -Algorithm SHA256).Hash.ToLower()
  docker compose cp $backup db:/tmp/algosim_restore.dump
  docker compose exec -T db sha256sum /tmp/algosim_restore.dump
  # Xác nhận mã băm trong container khớp chính xác $hostHash trước khi tiếp tục!

  # 3. Khôi phục vào CSDL sạch (bảo đảm không sót bảng mới từ migration sau thời điểm sao lưu)
  docker compose exec -T db psql -U algosim -d postgres -v ON_ERROR_STOP=1 -c "SELECT pg_terminate_backend(pid) FROM pg_stat_activity WHERE datname = 'algosim' AND pid <> pg_backend_pid();"
  docker compose exec -T db psql -U algosim -d postgres -v ON_ERROR_STOP=1 -c "DROP DATABASE algosim; CREATE DATABASE algosim OWNER algosim;"
  docker compose exec -T db pg_restore -U algosim -d algosim --no-owner --no-privileges /tmp/algosim_restore.dump

  # 4. Xóa tệp tạm trong container
  docker compose exec -T db rm -f /tmp/algosim_restore.dump
  ```

## Danh mục biến môi trường nâng cao, nghiên cứu & quy trình đổi thương hiệu / tên miền

[`backend/.env.example`](../backend/.env.example) và [`frontend/.env.example`](../frontend/.env.example) chỉ giữ nhóm biến triển khai cốt lõi; các mặc định ổn định, tùy chọn vận hành nâng cao và cấu hình nghiên cứu vẫn giữ đầy đủ cơ chế override runtime tại code và [`docker-compose.yml`](../docker-compose.yml):

### 1. Biến vận hành, bảo mật, tuning & SMTP tương thích ngược (Backend)

| Nhóm | Biến & mặc định / hành vi |
|---|---|
| **Môi trường & fail-closed** | `ALGOSIM_ENV` (`development`; đặt `production`/`prod` để tắt `/docs`, khóa `/api/diagnostics/runtime`, bắt buộc `DATABASE_URL` PostgreSQL non-SQLite, bắt buộc `ALGOSIM_PUBLIC_APP_URL` dùng `https://` non-loopback và chặn CORS wildcard `*`), `ENABLE_API_DOCS` (`0`), `EXPOSE_RUNTIME_DIAGNOSTICS` (`0`), `ALGOSIM_DIAGNOSTICS_TOKEN`, `ALGOSIM_OTP_SECRET` (fallback `APP_SESSION_SECRET`). |
| **CSDL & Pool (PostgreSQL)** | `DATABASE_URL`, `DB_POOL_RECYCLE` (`1800`), `DB_POOL_SIZE` (`10`), `DB_MAX_OVERFLOW` (`20`), `ALGOSIM_DISABLE_DOTENV` (`1` để bỏ qua `.env` trong CLI/test). |
| **Rate limit, OTP & Thư viện** | `AUTH_RATE_LIMIT_MAX_ATTEMPTS` (`15`), `AUTH_RATE_LIMIT_WINDOW_SECONDS` (`60`), `AUTH_RATE_LIMIT_IP_MAX_ATTEMPTS` (`240`), `AUTH_REGISTER_IP_MAX_ATTEMPTS`, `AUTH_RECOVERY_IP_MAX_ATTEMPTS`, `EMAIL_VERIFICATION_TOKEN_TTL_MINUTES` (`1440`), `PASSWORD_RESET_TOKEN_TTL_MINUTES` (`15`), `ACCOUNT_ACTIVATION_TOKEN_TTL_MINUTES`, `PASSWORD_RESET_OTP_TTL_MINUTES`, `PASSWORD_RESET_GRANT_TTL_MINUTES`, `EMAIL_VERIFICATION_OTP_TTL_MINUTES`, `OTP_MAX_ATTEMPTS`, `OTP_MAX_WINDOW_ATTEMPTS`, `PERSONAL_LIBRARY_MAX_ITEMS`. |
| **Email (Resend & SMTP cũ)** | `EMAIL_PROVIDER` (`resend`, tự suy `smtp` nếu có `ALGOSIM_SMTP_HOST`), `EMAIL_FROM` (độc lập với domain web, bắt buộc hợp lệ khi bật mail), `EMAIL_MAX_PER_RECIPIENT_PER_HOUR` (`5`), `EMAIL_MAX_PER_HOUR` (`100`), `EMAIL_MAX_PER_DAY` (`100`), `EMAIL_PUBLIC_MAX_PER_HOUR`, `EMAIL_PUBLIC_MAX_PER_DAY`, và nhóm SMTP tương thích ngược: `ALGOSIM_SMTP_HOST`, `ALGOSIM_SMTP_PORT` (`587`), `ALGOSIM_SMTP_USER`, `ALGOSIM_SMTP_PASSWORD`, `ALGOSIM_SMTP_FROM`, `ALGOSIM_SMTP_STARTTLS` (`1`), `ALGOSIM_SMTP_SSL` (`0`). |
| **Tải lên, OCR & Worker** | `ALGOSIM_INGESTION_MAX_CONCURRENCY`, `INGESTION_ADMISSION_TIMEOUT_S`, `INGESTION_EXECUTION_TIMEOUT_S`, `LOCAL_OCR_PYTHON`, `LOCAL_OCR_TESSDATA`, `LOCAL_OCR_TIMEOUT_S`, `WEB_CONCURRENCY`, `UVICORN_WORKERS`, `GUNICORN_CMD_ARGS` (giới hạn 1 worker vì quota mail và rate-limit giữ trong RAM). |
| **Thương hiệu hiển thị tùy chọn** | `APP_BRAND_NAME` (mặc định `Axo` qua `backend/app/branding.py`), `APP_BRAND_SLUG` (mặc định `axo`, dùng cho `User-Agent`, `admin@<slug>.edu.vn` và tên tệp xuất CSV). Không đụng tên kỹ thuật tương thích (`algosim_session`, `ALGOSIM_*`, `X-Axo-Client-Session`, bảng CSDL). |

### 2. Cấu hình nghiên cứu (bảo toàn 100% — xem thêm `docker-compose.yml`)

- **Tuyến & model nội địa (`local-native` / Candidate 165):** `HYBRID_ROUTE_MODE` (`local-only-scoped`), `HYBRID_REPLAY_CORPUS`, `HYBRID_ROUTE_D_PREVIEW`, `HYBRID_ROUTE_D_PREVIEW_TOKEN`, `ALLOW_LIVE_AI` (`0`), `LOCAL_SLM_MODEL` (`v9-active`), `LOCAL_SLM_*`, `SEMANTIC_TELEMETRY` (`0`), `AXO_PIPELINE_PROFILE`.
- **Dynamic Construction & Model 2 Policy (đồng bộ với `docker-compose.yml`):**
  - `AXO_DYNAMIC_CONSTRUCTION_MODE` (`experimental`)
  - `AXO_CONSTRUCTION_SEARCH_ENGINE` (`optimized`)
  - `AXO_CONSTRUCTION_EXECUTION` (`process`)
  - `AXO_MODEL2_ADVISOR_MODE` (`trained_policy`)
  - `AXO_MODEL2_POLICY_PATH` (`app/simulation/construction/policy_artifacts/axo-construction-policy-v5.json`)
  - `AXO_MODEL2_POLICY_SHA256` (`bd190eae346bbe7b3064447f5288822a0c9d4e7c43820bdbcaf4a2da3f479abb`)
  - `AXO_MODEL2_POLICY_FIRST_PLAN_ONLY` (`1`)
  - `AXO_MODEL2_POLICY_STALL_EXPANSIONS` (`24`)
  - `AXO_MODEL2_POLICY_SHARE_OPERATOR_RESULTS` (`1`)
  - `AXO_CONSTRUCTION_ROUTES` (`off`)
  - Cùng `AXO_CONSTRUCTION_DEADLINE_MS`, `AXO_CONSTRUCTION_MAX_ACTIVE_SEARCHES`, `AXO_MODEL2_POLICY_BETA`, `AXO_MODEL2_POLICY_WARMUP_EXPANSIONS`, `AXO_MODEL2_POLICY_RESTART`, `AXO_NEEDLE3_*`.

### 3. Quy trình đổi tên miền & thương hiệu hiển thị

1. **Đổi tên miền (`VITE_PUBLIC_SITE_URL` + `ALGOSIM_PUBLIC_APP_URL`):**
   - Đặt `VITE_PUBLIC_SITE_URL=https://<ten-mien-moi>` trong `frontend/.env.production` (hoặc biến môi trường Vercel) và chạy `npm --prefix frontend run og:generate` để tái tạo `frontend/public/og-image.png` cùng khóa đồng bộ `frontend/scripts/og-image.lock.json` với tên miền mới ở góc dưới trái, rồi chạy `npm --prefix frontend run build` (`vite.config.ts` / `npm --prefix frontend run og:check` kiểm tra khớp `og-image.png` trước khi đóng gói và từ chối fail-closed nếu ảnh lệch tên miền/thương hiệu/logo hoặc URL dùng `http://`, `localhost`, host preview). *(Giới hạn có chủ đích: tái tạo `og-image.png` thực hiện qua lệnh nhẹ `og:generate` trước build bằng `playwright` sẵn có thay vì nhúng headless browser vào mỗi lần `vite build`.)*
   - Trên backend đặt `ALGOSIM_PUBLIC_APP_URL=https://<ten-mien-moi>` (và `CORS_ALLOW_ORIGINS` chỉ khi cần nhiều origin web), giữ `EMAIL_FROM` theo tên miền đã xác thực DNS trên Resend.
   - Ngoài mã nguồn cần cập nhật DNS (`A`/`CNAME`), Vercel Custom Domains + TLS, Nginx `server_name` + TLS, và kiểm tra `vercel.json` `connect-src` / `COOKIE_SAMESITE` nếu tách origin API.
2. **Đổi thương hiệu hiển thị (`frontend/src/brand.json` + `APP_BRAND_NAME`/`APP_BRAND_SLUG`):**
   - Cập nhật `frontend/src/brand.json` (tên, `slug`, tagline, mô tả SEO, màu nhấn, đường dẫn logo SVG), thay asset biểu tượng (`public/favicon.svg`, `favicon-*.png`), chạy lại `npm --prefix frontend run og:generate && npm --prefix frontend run build`.
   - Trên backend đặt `APP_BRAND_NAME` và `APP_BRAND_SLUG` (hoặc cập nhật `DEFAULT_BRAND_NAME` / `DEFAULT_BRAND_SLUG` trong `backend/app/branding.py`). Các định danh kỹ thuật và khóa lưu trữ (`algosim_session`, `algosim.*`, `ALGOSIM_*`, `X-Axo-*`, `.axo-*`) được giữ nguyên để không làm hỏng phiên/lịch sử/hợp đồng hiện có.
