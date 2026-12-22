# OPEN_ISSUES.md — Danh Mục Vấn Đề Kỹ Thuật & Giới Hạn Đang Mở

> Chỉ chứa **các vấn đề thực sự đang mở, giới hạn năng lực đã xác nhận và điều kiện phát hành ngoài phạm vi kỹ thuật cục bộ** của AlgoSim (`main`). Lịch sử các hạng mục đã đóng nằm trong Git, [`reference/changelog.md`](reference/changelog.md), [`CURRENT_STATE.md`](CURRENT_STATE.md) và [`evaluation/results.md`](evaluation/results.md).

---

## 1. Vấn Đề Kỹ Thuật Đang Mở (Nhỏ / Không Chặn Nghiệm Thu Sản Phẩm Cục Bộ)

### ISSUE-EVAL-FROZEN-CANDIDATE-IDENTITY — Kiểm thử danh tính Candidate `177` đóng băng
- `6` kiểm thử thuần so sánh `HEAD == C177` (`tree_hash` / `product_commit_sha` / `CACHE_VERSION = 180` / `test_schema_khong_troi`) đã được tách sạch khỏi `pytest` mặc định qua marker `@pytest.mark.candidate_freeze` (`backend/pytest.ini`) và tích hợp chạy trực tiếp trên commit đóng băng thật `db8a9d873` trong `backend/scripts/run_historical_freeze_verification.py` (`100%` PASS). Toàn bộ kiểm thử chống giả mạo và kiểm thử sản phẩm sống vẫn chạy trong `pytest` mặc định (`15,545` PASS + `22` PG16 = `15,567` PASS, `0` failed). Chỉ cập nhật manifest `EVALUATION_CANDIDATE.json` khi Owner phê duyệt đợt đóng băng Candidate mới.

### ISSUE-EVAL-VACL-STEP-EDITOR — Vận hành VACL có kiểm soát (`isolated_test`) & chưa xác nhận hiệu quả nghiên cứu học liên tục
- `VACL_MODE` mặc định đã được kích hoạt có kiểm soát ở chế độ `"isolated_test"` (`off` là kill-switch không ghi đĩa; giá trị lạ fail-closed về `"off"`): phản hồi giáo viên qua `/api/simulation/steps/edit` và `/api/simulation/vacl/feedback/b7b-edit` được kiểm chứng server-side, chỉ cách ly khi hai giáo viên sửa ngược nhau (`CONFLICT_QUARANTINED`), giữ cả hai khi họ chọn hai cách dựng khác nhau cùng đúng, chặn xóa bước còn phụ thuộc (`422 MISSING_DEPENDENCY`), loại trừ bước sửa thuần diễn đạt (`PHRASING_ONLY_EQUIVALENT`), trích xuất 98D thật, huấn luyện và đối sánh Champion-vs-Challenger trên tập đa họ độc lập, kèm rollback nguyên tử (`POST /api/simulation/vacl/rollback`) — đồng thời bảo toàn nguyên vẹn `v5_shipped` đang phục vụ, `Rel98` đóng băng và `H-1` niêm phong.
- Phân tách rõ 5 trạng thái: **đã kích hoạt (`isolated_test`)** và **tiếp nhận phản hồi thành công** đã được chứng minh; **chưa đạt cải thiện định lượng đủ cổng promote trên dữ liệu giáo viên thực quy mô lớn**, **chưa promote vào runtime production**, và **hiệu quả nghiên cứu học liên tục vẫn ở trạng thái `CONTINUAL_LEARNING_EFFECTIVENESS_NOT_ESTABLISHED`**.

### ISSUE-EVAL-READER-CAPABILITY-BOUNDARY — Biên năng lực đọc đề, toán tử & tập nghiệm chính xác (`7` ca còn lại)
- Kiểm toán nguyên nhân gốc xác nhận `0/7` ca `FAIL_CLOSED_ON_SERVABLE` còn lại là lỗi trong năng lực đã hỗ trợ:
  - Từ chối đúng (thiếu dữ kiện / vô tỉ / ngoài metric): `FRESH_C172_01` (không định nghĩa `O` trong `[M, GH, O]`), `FRESH_C176_HO_03` (`arctan 3` vô tỉ theo độ), `FRESH_C172_05` (ngoài metric).
  - Ngoài phạm vi bộ toán tử / cầu nối hiện hành (fail-closed có kiểm soát): `FRESH_C176_DEV_14` (chu vi thiết diện `ask_section_perimeter`), `FRESH_C176_DEV_13` (điểm `K` chưa xác định vị trí kết hợp tiếp diện mặt cầu trừu tượng), `FRESH_C177_HO_07` (bài toán ngược `section_radius → distance`), mặt phẳng `Oxyz` chỉ cho bằng phương trình không qua 3 điểm (`C174_OXYZ_LINE_PLANE`), mặt phẳng cắt trụ vuông góc trục không nêu vị trí, tiếp diện mặt cầu độc lập với mặt phẳng 1 ký tự `(P)`, yêu cầu chỉ `"Dựng mặt cầu ngoại tiếp..."` thiếu tỉ lệ kích thước, thiết diện trụ có nửa dây vô tỉ (`√(R² − d²) ∉ ℚ`), mặt cầu nội tiếp có `SM/OM ∉ ℚ`, góc nhị diện có hướng tù `(90°, 180°]`, `max_depth = 8`, mệnh đề điều kiện `"Nếu … thì …"`, và OCR ảnh (tách ngoài v1.0.0; `.docx`/`.pdf` lớp văn bản hoạt động bình thường).

### ISSUE-OPS-WINDOWS-ACL-LEGACY-DIRS — Thư mục/tệp lịch sử khóa ACL Windows (`WinError 5`)
- Dưới `docs/evaluation/geometry/runs/` (ngoài `hybrid-independent-h1/` có `3` tệp tracked được bảo toàn), còn `18` thư mục run cũ trên đĩa chứa `27` thư mục lá rỗng, `4` `.pyc` cũ (`composite-geometry`, `goal-directed-function-discovery`, `hybrid-semantic-grounding-reliability`, `sphere-sample-source-authority`) và `42` tệp JSON preview v174 untracked/gitignored trong `system-finalization/fixtures-hybrid-preview-v174/` (cộng `backend/.tmp/pytest-05045731f8a046b9ba317bc970ecca11/` ngoài `docs/`). Toàn bộ có `0` tệp tracked trong Git và `0` caller trong code/test, nhưng bị khóa xóa (`WinError 5`) do chủ sở hữu NTFS là `<host>\CodexSandboxOffline` trong khi phiên người dùng thường chỉ thừa kế `BUILTIN\Users: (RX,W)` (thiếu quyền `Delete`/`Modify`).
- `backend/scripts/audit_docs_information_architecture.py` báo cáo trung thực tách biệt: vệ sinh Git (`valid = True`) vs trạng thái đĩa thực (`filesystem_clean = False` kèm trường `acl_locked_leftovers`), không dùng allowlist để che giấu tàn dư hệ điều hành và không chạy `takeown`. Cần Owner xóa sạch các thư mục khóa nêu trên bằng PowerShell quyền Administrator (`BUILTIN\Administrators` có `FullControl`) sau đó gỡ allowlist ACL tương ứng.

---

## 2. Điều Kiện Nghiên Cứu, Pháp Lý, Hạ Tầng & Phát Hành (Chờ Điều Kiện Bên Ngoài / Quyết Định Owner)

### ISSUE-OPS-THIRD-PARTY-LICENSE-AUDIT — Giấy phép `LICENSE`, `pymupdf` (AGPL-3.0), Bản quyền ngữ liệu SGK & `3` Module Test-Coupled
- Kho chưa tạo tệp `LICENSE` tự động do cần quyết định Owner trên 2 ràng buộc pháp lý đã kiểm toán đầy đủ:
  1. **`pymupdf` `1.28.2` (`Dual Licensed: AGPL-3.0 / Artifex Commercial`):** dùng trong `backend/app/ingestion/document_reader.py` (`extract_pdf_structured`: `fitz.open`, `page.rect`, `get_text("blocks")`, `get_images`, `get_drawings`; `render_pdf_page_normalized`: `get_pixmap`) cùng `evaluate_unified_input_corpus.py` và 2 bài test. Các thư viện backend còn lại gồm `psycopg2-binary 2.9.13` (`LGPL with exceptions`, copyleft yếu, tương thích khi dùng nguyên trạng), `certifi` (`MPL-2.0`, copyleft yếu cấp tệp), còn lại và toàn bộ `frontend/package.json` (`pdfjs-dist` Apache-2.0, `react`/`three`/`zustand` MIT) đều permissive. Lưu ý kỹ thuật: thay `pymupdf` sang permissive cần đồng thời một thư viện đọc chữ/layout/đồ họa (`pypdf`/`pdfplumber`) và một thư viện raster (`pypdfium2` Apache-2.0/BSD) vì `pypdf` không có `get_drawings()` và `get_pixmap()`.
  2. **Ngữ liệu đề bài SGK Toán 11–12** trong `docs/evaluation/` thuộc bản quyền NXB Giáo dục Việt Nam — bắt buộc tách ngoài mọi giấy phép mã nguồn mở.
  - **3 phương án trình Owner chọn:** (A) Phát hành mã nguồn theo **AGPL-3.0** + tách riêng điều khoản dữ liệu SGK; (B) Mua **giấy phép thương mại Artifex** cho PyMuPDF + chọn giấy phép mã độc quyền/MIT/Apache-2.0 + tách dữ liệu SGK; (C) Phê duyệt lộ trình thay `pymupdf` bằng `pypdf` + `pypdfium2` trước phát hành để dùng giấy phép permissive (**MIT / Apache-2.0**) + tách dữ liệu SGK.
- **`3` module zero-prod-caller còn giữ lại có chứng cứ (không tự xóa để tránh làm yếu kiểm thử):**
  - `frontend/src/simulations/domains/geometry/scene3d-representation-consistency.ts` (`1,826` dòng): oracle kiểm tra tính nhất quán biểu diễn dành riêng cho kiểm thử, được import bởi `4` bộ Vitest (`geometry-rendering-integrity`, `plane-and-section-invariants`, `plane-and-section-presentation-policy`, `step-continuity-and-scene-invariants`).
  - `backend/app/simulation/semantic_program/section_provenance.py` (`246` dòng): kiểm chứng hợp đồng provenance `polygon3 → section`, được import bởi `backend/tests/geometry/scene3d_test_helper.py` và `test_section_provenance_normalization.py`.
  - `frontend/src/components/HistoryView.tsx` (`334` dòng): không mount trực tiếp trên `App.tsx` nhưng đang được kiểm thử bởi `3` bộ kiểm thử bảo mật/điều hướng (`navigation-account-and-history.test.tsx`, `workspace-secondary-views.test.tsx`, `product-security-reliability-hardening.test.tsx`); giữ ổn định trừ khi Owner phê duyệt gỡ thành phần `#view-history` và chuyển các bài test sang luồng lịch sử hợp nhất.

### ISSUE-RESEARCH-H1-SEALED — Kiểm định độc lập `H-1` (`NOT_MEASURED`)
- Tập `94` mẫu VMMU giữ niêm phong tuyệt đối (`opened = 0`); bảo toàn nguyên vẹn `research-candidate-168`, `C168`–`C177`, `SS1`/`SS2`, `RQ1`/`RQ2`.

### ISSUE-RESEARCH-LEARNING-EFFECTIVENESS — Đánh giá hiệu quả học tập trên lớp & nghiên cứu học liên tục
- Nghiệm thu kỹ thuật không đồng nghĩa xác nhận hiệu quả học tập trên lớp hay hiệu quả nghiên cứu của học liên tục (`CONTINUAL_LEARNING_EFFECTIVENESS_NOT_ESTABLISHED` ngay cả khi `VACL_MODE = "isolated_test"` đã được kích hoạt có kiểm soát); `3` template C21 trong `backend/tests/fixtures/integration/hybrid-backend-replacement/` giữ `PENDING_OWNER_DECISION`.

### ISSUE-OPS-DOCKER-GATE-E — Cổng Docker Linux `4c/4G` (`Gate E`)
- **PostgreSQL 16 thực (`Gate C`)** đạt **`22/22 PASS`** (`293.93 s`, Alembic `d3f8b2a1c6e4`) trực tiếp dưới cấu hình mới `VACL_MODE = "isolated_test"` (tái xác minh `2/2 PASS` PG16 step-editor sau bản siết chặt `b74a81eaf`).
- **Docker Linux `4c/4G` (`Gate E`)** ở trạng thái **`BLOCKED`** do dịch vụ Windows `com.docker.service` ở trạng thái `Stopped` (`StartType: Manual`, `0` tiến trình Docker, pipe `dockerDesktopLinuxEngine` không tồn tại); không giả lập từ PG16 cục bộ; cần Owner bật Docker Desktop trước khi gắn tag `v1.0.0`.

### ISSUE-OPS-PRODUCTION-DEPLOY — Triển khai Production Backend & Phát hành `v1.0.0`
- `PRODUCTION_DEPLOYMENT_VERIFIED = NO` (`BACKEND_DEPLOYMENT_PENDING = true`): frontend Vercel đã kiểm chứng (`https://hoclieu.tech`), nhưng chưa triển khai backend VPS/PostgreSQL 16/Nginx-TLS và chưa `push`/`merge`/`tag` `v1.0.0`. Thư mục cục bộ ngoài Git `.superpowers/` (~`45.7 GB`, đang chứa nhị phân `pgsql16`) giữ nguyên theo quản trị máy cá nhân.
