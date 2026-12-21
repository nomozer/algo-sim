# OPEN_ISSUES.md — Danh Mục Vấn Đề Kỹ Thuật & Giới Hạn Đang Mở

> Chỉ chứa **các vấn đề thực sự đang mở, giới hạn năng lực đã xác nhận và điều kiện phát hành ngoài phạm vi kỹ thuật cục bộ** của AlgoSim (`main`). Lịch sử các hạng mục đã đóng nằm trong Git, [`reference/changelog.md`](reference/changelog.md), [`CURRENT_STATE.md`](CURRENT_STATE.md) và [`evaluation/results.md`](evaluation/results.md).

---

## 1. Vấn Đề Kỹ Thuật Đang Mở (Nhỏ / Không Chặn Nghiệm Thu Sản Phẩm Cục Bộ)

### ISSUE-EVAL-FROZEN-CANDIDATE-IDENTITY — Kiểm thử danh tính Candidate `177` đóng băng
- `6` kiểm thử thuần so sánh `HEAD == C177` (`tree_hash` / `product_commit_sha` / `CACHE_VERSION = 180` / `test_schema_khong_troi`) đã được tách sạch khỏi `pytest` mặc định qua marker `@pytest.mark.candidate_freeze` (`backend/pytest.ini`) và tích hợp chạy trực tiếp trên commit đóng băng thật `db8a9d873` trong `backend/scripts/run_historical_freeze_verification.py` (`100%` PASS). Toàn bộ kiểm thử chống giả mạo và kiểm thử sản phẩm sống vẫn chạy trong `pytest` mặc định (`15,545` PASS + `22` PG16 = `15,567` PASS, `0` failed). Chỉ cập nhật manifest `EVALUATION_CANDIDATE.json` khi Owner phê duyệt đợt đóng băng Candidate mới.

### ISSUE-EVAL-VACL-STEP-EDITOR — Cổng VACL ngoại tuyến & ràng buộc phụ thuộc sửa bước
- `VACL_MODE` giữ `"off"` với champion `v5_shipped` (`Rel98`); `step_editor` tính lại thành công khi sửa bước mặt phẳng trung trực (`VERIFIED_EQUIVALENT_ALTERNATIVE`) và từ chối đúng `MISSING_DEPENDENCY` khi xóa/sửa bước sinh điểm cần chiếu.

### ISSUE-EVAL-READER-CAPABILITY-BOUNDARY — Biên năng lực đọc đề, toán tử & tập nghiệm chính xác (`7` ca còn lại)
- Kiểm toán nguyên nhân gốc xác nhận `0/7` ca `FAIL_CLOSED_ON_SERVABLE` còn lại là lỗi trong năng lực đã hỗ trợ:
  - Từ chối đúng (thiếu dữ kiện / vô tỉ / ngoài metric): `FRESH_C172_01` (không định nghĩa `O` trong `[M, GH, O]`), `FRESH_C176_HO_03` (`arctan 3` vô tỉ theo độ), `FRESH_C172_05` (ngoài metric).
  - Ngoài phạm vi bộ toán tử / cầu nối hiện hành (fail-closed có kiểm soát): `FRESH_C176_DEV_14` (chu vi thiết diện `ask_section_perimeter`), `FRESH_C176_DEV_13` (điểm `K` chưa xác định vị trí kết hợp tiếp diện mặt cầu trừu tượng), `FRESH_C177_HO_07` (bài toán ngược `section_radius → distance`), mặt phẳng `Oxyz` chỉ cho bằng phương trình không qua 3 điểm (`C174_OXYZ_LINE_PLANE`), mặt phẳng cắt trụ vuông góc trục không nêu vị trí, tiếp diện mặt cầu độc lập với mặt phẳng 1 ký tự `(P)`, yêu cầu chỉ `"Dựng mặt cầu ngoại tiếp..."` thiếu tỉ lệ kích thước, thiết diện trụ có nửa dây vô tỉ (`√(R² − d²) ∉ ℚ`), mặt cầu nội tiếp có `SM/OM ∉ ℚ`, góc nhị diện có hướng tù `(90°, 180°]`, `max_depth = 8`, mệnh đề điều kiện `"Nếu … thì …"`, và OCR ảnh (tách ngoài v1.0.0; `.docx`/`.pdf` lớp văn bản hoạt động bình thường).

### ISSUE-OPS-WINDOWS-ACL-LEGACY-DIRS — Thư mục/tệp lịch sử khóa ACL Windows (`WinError 5`)
- `27` thư mục rỗng, `4` `.pyc` cũ và `fixtures-hybrid-preview-v174/` dưới `docs/evaluation/geometry/runs/` (cùng `backend/.tmp/pytest-05045731f8a046b9ba317bc970ecca11/`) bị khóa ACL cấp hệ điều hành Windows; `42` tệp JSON không còn người đọc trong `fixtures-hybrid-preview-v174/` đã được gỡ khỏi Git index (`git rm --cached` + `.gitignore`) và giữ allowlist nguyên trạng trên đĩa trong `audit_docs_information_architecture.py` (không chạy `takeown` hay nới ACL).

---

## 2. Điều Kiện Nghiên Cứu, Pháp Lý, Hạ Tầng & Phát Hành (Chờ Điều Kiện Bên Ngoài / Quyết Định Owner)

### ISSUE-OPS-THIRD-PARTY-LICENSE-AUDIT — Giấy phép `LICENSE`, `pymupdf` (AGPL-3.0) & Bản quyền ngữ liệu SGK
- Kho chưa tạo tệp `LICENSE` tự động do cần quyết định Owner trên 2 ràng buộc thực tế: (1) `pymupdf` `1.28.2` (chỉ dùng tại `backend/app/ingestion/document_reader.py`) mang giấy phép **AGPL-3.0 / Artifex Commercial** (không tương thích phát hành độc quyền/permissive thuần trừ khi tuân thủ AGPL, mua giấy phép thương mại, hoặc thay bằng `pypdf` + `pypdfium2`); (2) đề bài hình học SGK Toán 11–12 trong `docs/evaluation/` thuộc bản quyền NXB Giáo dục Việt Nam và phải tách ngoài giấy phép mã nguồn mở. Trong `7` module zero-prod-caller trước đây, `4` module dead hoàn toàn (`simulation-document-export.ts` kèm `pdf-lib`/`@pdf-lib/fontkit`, `local_semantic_wire.py`, `research_contracts_c1_c5.py`, `purpose_analysis.py`) đã được xóa thực sự tại `3e0cdedf7`; `3` module còn lại gắn với các suite kiểm thử đang chạy (`HistoryView.tsx`, `scene3d-representation-consistency.ts`, `section_provenance.py`) giữ ổn định chờ quyết định Owner nếu muốn tháo bỏ.

### ISSUE-RESEARCH-H1-SEALED — Kiểm định độc lập `H-1` (`NOT_MEASURED`)
- Tập `94` mẫu VMMU giữ niêm phong tuyệt đối (`opened = 0`); bảo toàn nguyên vẹn `research-candidate-168`, `C168`–`C177`, `SS1`/`SS2`, `RQ1`/`RQ2`.

### ISSUE-RESEARCH-LEARNING-EFFECTIVENESS — Đánh giá hiệu quả học tập trên lớp
- Nghiệm thu kỹ thuật không đồng nghĩa xác nhận hiệu quả học tập; `VACL_MODE = "off"` (`CONTINUAL_LEARNING_EFFECTIVENESS_NOT_ESTABLISHED`); `3` template C21 trong `backend/tests/fixtures/integration/hybrid-backend-replacement/` giữ `PENDING_OWNER_DECISION`.

### ISSUE-OPS-DOCKER-GATE-E — Cổng Docker Linux `4c/4G` (`Gate E`)
- **PostgreSQL 16 thực (`Gate C`)** đạt **`22/22 PASS`** (`301.73 s`) trực tiếp trên `3dea17c21` / `848f2bd7a` (Alembic `d3f8b2a1c6e4`).
- **Docker Linux `4c/4G` (`Gate E`)** ở trạng thái **`BLOCKED`** do dịch vụ Windows `com.docker.service` đang dừng (`dockerDesktopLinuxEngine` không sẵn sàng); cần Owner bật Docker Desktop trước khi gắn tag `v1.0.0`.

### ISSUE-OPS-PRODUCTION-DEPLOY — Triển khai Production Backend & Phát hành `v1.0.0`
- `PRODUCTION_DEPLOYMENT_VERIFIED = NO` (`BACKEND_DEPLOYMENT_PENDING = true`): frontend Vercel đã kiểm chứng (`https://hoclieu.tech`), nhưng chưa triển khai backend VPS/PostgreSQL 16/Nginx-TLS và chưa `push`/`merge`/`tag` `v1.0.0`. Thư mục cục bộ ngoài Git `.superpowers/` (~`45.7 GB`, đang chứa nhị phân `pgsql16`) giữ nguyên theo quản trị máy cá nhân.
