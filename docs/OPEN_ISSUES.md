# OPEN_ISSUES.md — Danh Mục Vấn Đề Đang Mở & Phân Loại Phát Hành (`v1.0.0`)

> Chỉ chứa **các vấn đề thực sự đang mở, giới hạn đã xác nhận và điều kiện phát hành ngoài phạm vi kỹ thuật cục bộ** của AlgoSim (`chore/system-consolidation-release`, Final Product RC `28ef96dfa`), phân nhóm rõ theo `RELEASE_BLOCKER` / `ACCEPTABLE_KNOWN_LIMITATION` / `POST_V1_BACKLOG`. Các hạng mục đã đóng trên RC `28ef96dfa` (`80efc0ae9` chuẩn hóa định danh `algosim`, `b5b5e843f` sửa dấu góc vuông đầu mút `n03`/tooltip đường thẳng, `b6889e7d5` sửa lời báo lỗi §5 & trạng thái Admin §6, `29910e5f1` dọn khóa ngoại 5 bảng classroom cũ trong `_delete_user_records()`, `28ef96dfa` chuẩn hóa `depends_caller()` `scope="function"` khắc phục lỗi commit sau phản hồi trên FastAPI `0.165.2`/Uvicorn/PG16, **Docker Linux `4c/4G` Gate E `14/14 PASS`**, và đồng bộ máy chủ `:8000` lên RC `28ef96dfa` bằng bản sao cô lập) được ghi tại [`reference/changelog.md`](reference/changelog.md), [`CURRENT_STATE.md`](CURRENT_STATE.md) và [`evaluation/results.md`](evaluation/results.md).

---

## 1. `RELEASE_BLOCKER` — Chặn Phát Hành Công Khai `v1.0.0` (Chỉ Còn Mục Ngoài / Cần Owner)

### ISSUE-OPS-PRODUCTION-DEPLOY — Bảo Vệ GitHub `main` / Vercel Auto-Deploy & Hạ Tầng Production
- `PRODUCTION_DEPLOYMENT_VERIFIED = NO` (`BACKEND_DEPLOYMENT_PENDING = true`). *(Docker Linux `4c/4G` Gate E trên `algosim-backend:28ef96dfa` đã **ĐẠT `14/14`** và đã đóng — [`evaluation/results.md`](evaluation/results.md).)*
- **Bảo vệ nhánh `main` & auto-deploy Vercel trước khi push `origin/main`:** Kiểm tra thực tế xác nhận kho `nomozer/algo-sim` đang ở trạng thái công khai (`private: false`, `license: null`), nhánh `main` chưa bật bảo vệ (`protected: false`), và `https://hoclieu.tech/build-provenance.json` hiện đang phục vụ `origin/main` `4ad07ee63` (`cache_version = "169"`, `/api/health → 404` do `frontend/vercel.json` chưa có rewrite `/api/*`). `frontend/vercel.json` không khóa `git.deploymentEnabled`/`ignoreCommand` và CI không có job deploy riêng — Vercel triển khai `https://hoclieu.tech` trực tiếp khi push `origin/main`. Bắt buộc bật bảo vệ nhánh `main` / xác nhận cấu hình Vercel trước khi Owner cho phép push ([`deployment/production.md`](deployment/production.md) §4).
- **Hạ tầng & nghiệm thu staging còn thiếu:** máy chủ Linux (4 vCPU / 4 GB), DNS (`api.hoclieu.tech`), chứng chỉ TLS, đích sao lưu ngoài máy chủ, bộ secret production, kiểm tra thực tế địa chỉ IP khách sau lớp rewrite `/api/*` của Vercel để rate-limit không gộp cả trang, xác nhận `VACL_MODE = off` khi mở server, nâng `frontend/package.json` `0.1.0 → 1.0.0`, merge/push/tag `v1.0.0`.

### ISSUE-OPS-THIRD-PARTY-LICENSE-AUDIT — Giấy Phép Gốc `LICENSE` & Bản Quyền Ngữ Liệu SGK
- `pymupdf` (AGPL-3.0) đã được loại bỏ hoàn toàn khỏi `backend/app/`, `backend/requirements.txt` và image production (thay bằng `pypdfium2` Apache-2.0/BSD-3-Clause từ `1049db214`; chỉ còn trong `requirements-dev.txt` để sinh PDF kiểm thử).
- Còn hai quyết định bắt buộc của Owner trước khi mở kho/phát hành công khai:
  1. Chọn và thêm tệp **`LICENSE`** gốc (hiện `LICENSE` chưa tồn tại; `license: null` trên GitHub; không thư viện runtime nào ép AGPL).
  2. Tách/xác minh quyền công bố **ngữ liệu đề bài SGK Toán 11–12** (bản quyền NXB Giáo dục Việt Nam) trong `docs/evaluation/` khỏi giấy phép mã nguồn mở.
- *Lưu ý:* đây là phân tích kỹ thuật, không phải tư vấn pháp lý.

### ISSUE-OPS-CREDENTIAL-REVOCATION-AND-DEV-DB — Thu Hồi Khóa Đám Mây Cũ & Quản Trị `backend/algosim.db`
- **Thu hồi khóa cũ (máy quét PASS ≠ khóa đã bị thu hồi):** `check_publication_safety.py` đạt `0` vi phạm trên cả `--head` (`1,835` file) và `--range 4ad07ee63..HEAD` (`4,128` blob, `282` commit), nhưng `.secrets/lecture-ai-501210-74c8077e09f6.json` và các khóa dịch vụ AI cũ trong `backend/.env` cục bộ (đều nằm ngoài Git) bắt buộc phải được Owner thu hồi trực tiếp trên bảng điều khiển nhà cung cấp trước khi phát hành.
- **CSDL dev cục bộ `backend/algosim.db`:** được giữ nguyên tuyệt đối không sửa đổi (`49` tài khoản gồm `46` tài khoản kiểm thử `@algosim.test` + `3` tài khoản khác, `0` admin — `ADMIN_NOT_CREATED`, chưa đóng dấu Alembic `alembicRevision = null`). Lỗi xóa tài khoản bị chặn khóa ngoại 5 bảng classroom cũ trong `_delete_user_records()` đã được khắc phục nguyên tử ở `29910e5f1` (đã kiểm chứng trên SQLite, PG 16.6 và Docker Linux Gate E); chỉ còn quyết định của Owner về việc dọn `46` tài khoản `@algosim.test` trên tệp `backend/algosim.db` cục bộ (bản sao lưu xác minh toàn vẹn sẵn tại `<storage_root>/archive/algosim-local-sqlite-20261225.db`, [`development/storage.md`](development/storage.md) §5).

---

## 2. `ACCEPTABLE_KNOWN_LIMITATION` — Giới Hạn Đã Xác Nhận (Không Chặn Nghiệm Thu Cục Bộ)

### ISSUE-EVAL-FROZEN-CANDIDATE-IDENTITY — Kiểm Thử Danh Tính Candidate `177` Đóng Băng
- `6` kiểm thử thuần so sánh `HEAD == C177` (`tree_hash` / `product_commit_sha` / `CACHE_VERSION = 180` / `test_schema_khong_troi`) tách sạch qua `@pytest.mark.candidate_freeze` (`backend/pytest.ini`) và chạy trực tiếp trên snapshot đóng băng thật `db8a9d873` trong `run_historical_freeze_verification.py` (`100%` PASS trên `b6889e7d5`). Chỉ cập nhật `EVALUATION_CANDIDATE.json` khi Owner phê duyệt đợt đóng băng mới.

### ISSUE-EVAL-VACL-STEP-EDITOR — VACL Chạy Có Kiểm Soát (`isolated_test`); Hiệu Quả Học Liên Tục Chưa Xác Nhận
- Năm trạng thái tách bạch: **đã kích hoạt** — có (`isolated_test` mặc định trong mã; `docker-compose.prod.yml` đặt `off`) · **tiếp nhận phản hồi** — có · **cải thiện có kiểm soát** — `7/7` hình thử trên `a6d0192dc`, chưa vượt cổng sản phẩm (`min_pref_groups = 10`) · **promote (cô lập / production)** — chưa / chưa · **hiệu quả nghiên cứu** — `CONTINUAL_LEARNING_EFFECTIVENESS_NOT_ESTABLISHED`. Khảo sát `48,047` lượt sửa bước (`11,890` chấp nhận + `36,157` từ chối, `0` phát biểu sai) chứng minh tính toàn vẹn hình học, không chứng minh hiệu quả học tập.
- Giới hạn đã biết của trình sửa bước & kho phản hồi: sửa bước nằm trước thiết diện trực tiếp/nhân chứng khối tròn xoay hoặc điểm ngoài mặt/đường đã đặt tên bị từ chối bằng `UNSUPPORTED_DOWNSTREAM_RECOMPUTE`; bản sửa tạo góc vuông mới không tự thêm dấu vuông góc mới (dấu cũ sai được gỡ); chưa hỗ trợ bằng chữ việc đổi thứ tự bước, xóa thẳng bước, nối nhiều đoạn trong một câu, bỏ-đặt điểm cùng lúc hay "trực tâm"; duyệt phản hồi/chạy chu kỳ mới có qua API; đổi `ALGOSIM_VACL_SECRET` làm rút phần phản hồi không còn khớp chữ ký người gửi.

### ISSUE-EVAL-CONSTRUCTION-STEP-LIMITS — Giới Hạn Hiển Thị & Cách Diễn Đạt Chuỗi Bước Dựng
Đáp số và hình học của các dạng sau đều đúng (lỗi dấu góc vuông đầu mút `n03` và tooltip đường thẳng đã được khắc phục tổng quát ở `b5b5e843f`); phần còn lại là giới hạn trình bày/cách viết đã biết:
- Tên mặt phẳng phụ do phép dựng sinh có thể theo thứ tự điểm dựng (`(DAK)`, `(BCO)`). Góc cho sẵn hiển thị ở bảng thông số, chưa ghi trên hình; bước tia phân giác giải thích hai góc bằng nhau bằng lời, chưa vẽ cung bằng nhau.
- Góc nhìn đầu tiên của `115` phương án kiểm thử có `35` phương án chứa hai đoạn lệch dưới `12°` (chủ yếu hai cạnh bên chóp lục giác `SB`/`SF` `4,7°`) và `3` phương án nhỏ hơn `42%` khung do chừa chỗ cho đường song song bước sau; xoay hình thấy rõ, tọa độ chính xác. Ở vài hình nhỏ nhãn độ dài có thể sát vạch bằng nhau hoặc hai ô góc vuông chung đỉnh sát nhau.
- Khoảng cách từ điểm đến cạnh của khối chưa tô màu "đang xét" lên cạnh khối; hai cách viết `"chiều cao SO = 3, với O là tâm của đáy"` và `"Một hình chóp tứ giác đều có tên S.MNPQ, …"` bị từ chối `UNGROUNDED_VALUE` (viết `"Cho hình chóp tứ giác đều S.MNPQ …"` chạy bình thường); `"khoảng cách từ tâm của đáy đến …"` không đặt tên tâm bị từ chối.

### ISSUE-EVAL-READER-CAPABILITY-BOUNDARY — Biên Năng Lực Đọc Đề, Toán Tử & Tập Nghiệm Chính Xác (`7` Ca Còn Lại)
- Kiểm toán gốc xác nhận `0/7` ca `FAIL_CLOSED_ON_SERVABLE` là lỗi trong năng lực đã hỗ trợ:
  - Từ chối đúng (thiếu dữ kiện / vô tỉ / ngoài metric): `FRESH_C172_01`, `FRESH_C176_HO_03` (`arctan 3`), `FRESH_C172_05`.
  - Ngoài phạm vi bộ toán tử / cầu nối hiện hành (fail-closed có kiểm soát): `FRESH_C176_DEV_14` (chu vi thiết diện), `FRESH_C176_DEV_13` (tiếp diện mặt cầu điểm `K` chưa cố định), `FRESH_C177_HO_07` (bài toán ngược `section_radius → distance`), mặt phẳng `Oxyz` chỉ cho phương trình không qua 3 điểm (`C174_OXYZ_LINE_PLANE`), mặt phẳng cắt trụ vuông góc trục không nêu vị trí, tiếp diện mặt cầu 1 ký tự `(P)`, yêu cầu chỉ `"Dựng mặt cầu ngoại tiếp..."` thiếu tỉ lệ kích thước, thiết diện trụ có `√(R² − d²) ∉ ℚ`, mặt cầu nội tiếp `SM/OM ∉ ℚ`, góc nhị diện có hướng tù `(90°, 180°]`, mệnh đề `"Nếu … thì …"`, hình nón gọi tên đỉnh/tâm đáy riêng trong câu quan hệ (`CURVED_RELATION_UNSUPPORTED`), nón cho đường sinh kèm diện tích (`BRIDGE_UNSUPPORTED_CURVED`), giao tuyến `(SAC) ∩ (SBD)` thiếu kích thước (`MISSING_DIMENSION`), câu trung điểm gộp (`AMBIGUOUS_FACT`), và OCR ảnh (tách ngoài `v1.0.0`).

### ISSUE-OPS-OLD-STORAGE-COPIES — Bản Sao Lưu Ngoài Thiết Bị & Ghi Nhận Sự Cố Cũ (`NOT_RECOVERABLE`)
- Toàn bộ tài sản chia sẻ nằm gọn trong `<storage_root>` (`22.134 GiB`, rev `19`). `20/20` Git bundle đã kiểm toàn vẹn (`0` hỏng), gồm **`8` bundle nghiên cứu lớn (`24.221 GB`)** trong `.superpowers/archives/`: giữ nguyên cho tới khi Owner chép sang thiết bị khác và kiểm khôi phục (ổ `C:` và `D:` cùng nằm trên `Disk 0`).
- Docker giữ volume `0b7ce6185fc0…` (CSDL `algosim` có tài khoản thật) và `algo-sim_pgdata`; không tự xóa.
- **Ghi nhận trung thực `NOT_RECOVERABLE`:** tệp `a-edge.json` của `fa65f9fce` bị ghi đè ngày `2026-12-25` (`0` bản sao, chỉ còn log `a.txt`); sự cố xóa `41` CSDL thử nghiệm trước đây không có gói khôi phục (`RECOVERY_EVIDENCE = NONE`). Các thư mục khóa quyền ACL trên máy (`5` thư mục `.superpowers`, `%TEMP%\algosim-pg16-*`/`algosim-test-*`) giữ nguyên, không tự nâng quyền Admin ([`development/storage.md`](development/storage.md) §5).

---

## 3. `POST_V1_BACKLOG` — Đánh Giá Khoa Học Độc Lập & Tối Ưu Sau `v1.0.0`

### ISSUE-RESEARCH-H1-SEALED — Kiểm Định Độc Lập `H-1` (`NOT_MEASURED`)
- Tập `94` mẫu VMMU giữ niêm phong tuyệt đối (`opened = 0`); bảo toàn nguyên vẹn `research-candidate-168`, `C168`–`C177`, `SS1`/`SS2`, `RQ1`/`RQ2`.

### ISSUE-RESEARCH-LEARNING-EFFECTIVENESS — Hiệu Quả Học Tập Trên Lớp & Nghiên Cứu Học Liên Tục
- Nghiệm thu kỹ thuật `28ef96dfa` không thay thế đánh giá hiệu quả học tập trên lớp hay hiệu quả học liên tục (`CONTINUAL_LEARNING_EFFECTIVENESS_NOT_ESTABLISHED`); `3` template C21 trong `backend/tests/fixtures/integration/hybrid-backend-replacement/` giữ `PENDING_OWNER_DECISION`.

### ISSUE-OPS-POST-V1-CLEANUP — Dọn Cầu Tương Thích `v1.1.0`, Đổi Slug Repo & Tối Ưu Lịch Sử
- Gỡ cầu tương thích biến `AXO_*` (`backend/app/__init__.py::adopt_renamed_settings` và test tương ứng) tại `v1.1.0` sau khi môi trường chuyển hết sang tên chuẩn.
- Đổi slug kho GitHub `nomozer/algo-sim` → `nomozer/algosim` (nếu Owner chọn) và cập nhật remote.
- Cân nhắc trả danh sách tóm tắt nhẹ cho `GET /api/history` (`30` bài hiện nặng `2.58–2.69 MiB` JSON, API p50 `143.7 ms` / UI p50 `496.6 ms` trên RC `b6889e7d5`) và tích hợp pipeline OCR ảnh độc lập sau `v1.0.0`.
