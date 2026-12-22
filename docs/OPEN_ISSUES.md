# OPEN_ISSUES.md — Danh Mục Vấn Đề Kỹ Thuật & Giới Hạn Đang Mở

> Chỉ chứa **các vấn đề thực sự đang mở, giới hạn năng lực đã xác nhận và điều kiện phát hành ngoài phạm vi kỹ thuật cục bộ** của AlgoSim (`main`). Lịch sử các hạng mục đã đóng nằm trong Git, [`reference/changelog.md`](reference/changelog.md), [`CURRENT_STATE.md`](CURRENT_STATE.md) và [`evaluation/results.md`](evaluation/results.md).

---

## 1. Vấn Đề Kỹ Thuật Đang Mở (Nhỏ / Không Chặn Nghiệm Thu Sản Phẩm Cục Bộ)

### ISSUE-EVAL-FROZEN-CANDIDATE-IDENTITY — Kiểm thử danh tính Candidate `177` đóng băng
- `6` kiểm thử thuần so sánh `HEAD == C177` (`tree_hash` / `product_commit_sha` / `CACHE_VERSION = 180` / `test_schema_khong_troi`) đã được tách sạch khỏi `pytest` mặc định qua marker `@pytest.mark.candidate_freeze` (`backend/pytest.ini`) và tích hợp chạy trực tiếp trên commit đóng băng thật `db8a9d873` trong `backend/scripts/run_historical_freeze_verification.py` (`100%` PASS). Toàn bộ kiểm thử chống giả mạo và kiểm thử sản phẩm sống vẫn chạy trong `pytest` mặc định (`15,628` PASS, `0` failed; PG16 `22/22 PASS`). Chỉ cập nhật manifest `EVALUATION_CANDIDATE.json` khi Owner phê duyệt đợt đóng băng Candidate mới.

### ISSUE-EVAL-VACL-STEP-EDITOR — VACL chạy có kiểm soát (`isolated_test`); hiệu quả học liên tục chưa được xác nhận
- Năm trạng thái, không gộp: **đã kích hoạt** — có (`isolated_test` mặc định, `off` là kill-switch không đọc/ghi đĩa) · **tiếp nhận phản hồi** — có · **cải thiện định lượng đã kiểm chứng** — chưa (chu kỳ đo gần nhất bị từ chối, giữ nguyên champion) · **promote vào kho cách ly / vào production** — chưa / chưa · **hiệu quả nghiên cứu** — `CONTINUAL_LEARNING_EFFECTIVENESS_NOT_ESTABLISHED`. Không có đường promote tự động; `v5_shipped`, `Rel98` và `H-1` không bị chạm.
- Giới hạn đã biết của việc sửa bước dựng:
  - Sửa một bước nằm **trước** thiết diện của bài dựng trực tiếp (hoặc trước nhân chứng của mặt cầu nội tiếp, nón, trụ) bị từ chối có kiểm soát bằng `UNSUPPORTED_DOWNSTREAM_RECOMPUTE`: trình sửa chưa dựng lại được các vết mặt phía sau.
  - Bản sửa tạo ra một quan hệ vuông góc **mới** thì hình không tự thêm ký hiệu góc vuông; ký hiệu cũ không còn đúng thì được gỡ.
- Giới hạn đã biết của kho phản hồi: rút lại phản hồi là vĩnh viễn; bản sửa đã bị thay thế vẫn tính vào hạn mức ngày của giáo viên cho tới chu kỳ sau; đổi `ALGOSIM_VACL_SECRET` làm một phần phản hồi không còn đối chiếu được người gửi và bị rút.

### ISSUE-EVAL-READER-CAPABILITY-BOUNDARY — Biên năng lực đọc đề, toán tử & tập nghiệm chính xác (`7` ca còn lại)
- Kiểm toán nguyên nhân gốc xác nhận `0/7` ca `FAIL_CLOSED_ON_SERVABLE` còn lại là lỗi trong năng lực đã hỗ trợ:
  - Từ chối đúng (thiếu dữ kiện / vô tỉ / ngoài metric): `FRESH_C172_01` (không định nghĩa `O` trong `[M, GH, O]`), `FRESH_C176_HO_03` (`arctan 3` vô tỉ theo độ), `FRESH_C172_05` (ngoài metric).
  - Ngoài phạm vi bộ toán tử / cầu nối hiện hành (fail-closed có kiểm soát): `FRESH_C176_DEV_14` (chu vi thiết diện `ask_section_perimeter`), `FRESH_C176_DEV_13` (điểm `K` chưa xác định vị trí kết hợp tiếp diện mặt cầu trừu tượng), `FRESH_C177_HO_07` (bài toán ngược `section_radius → distance`), mặt phẳng `Oxyz` chỉ cho bằng phương trình không qua 3 điểm (`C174_OXYZ_LINE_PLANE`), mặt phẳng cắt trụ vuông góc trục không nêu vị trí, tiếp diện mặt cầu độc lập với mặt phẳng 1 ký tự `(P)`, yêu cầu chỉ `"Dựng mặt cầu ngoại tiếp..."` thiếu tỉ lệ kích thước, thiết diện trụ có nửa dây vô tỉ (`√(R² − d²) ∉ ℚ`), mặt cầu nội tiếp có `SM/OM ∉ ℚ`, góc nhị diện có hướng tù `(90°, 180°]`, `max_depth = 8`, mệnh đề điều kiện `"Nếu … thì …"`, hình nón gọi tên đỉnh và tâm đáy riêng trong câu quan hệ (`CURVED_RELATION_UNSUPPORTED`), nón cho đường sinh kèm diện tích (`BRIDGE_UNSUPPORTED_CURVED`), giao tuyến `(SAC) ∩ (SBD)` không cho kích thước (`MISSING_DIMENSION`), `SD ∩ (MNP)` khi `M, N, P` khai bằng một câu trung điểm gộp (`AMBIGUOUS_FACT`), và OCR ảnh (tách ngoài v1.0.0; `.docx`/`.pdf` lớp văn bản hoạt động bình thường).

### ISSUE-OPS-WINDOWS-ACL-LEGACY-DIRS — Thư mục lịch sử khóa ACL Windows, cần Owner chạy một lệnh
- Còn `18` thư mục run cũ dưới `docs/evaluation/geometry/runs/` (`27` thư mục lá rỗng, `4` tệp `.pyc`, `42` tệp JSON preview v174) và `backend/.tmp/pytest-05045731f8a046b9ba317bc970ecca11/`. Chúng không được Git theo dõi, không mã nào đọc, và cả `42` tệp JSON khôi phục được từ lịch sử Git. Chủ sở hữu NTFS là tài khoản sandbox `CodexSandboxOffline`, nên phiên người dùng thường không xóa được (`WinError 5`).
- **Việc Owner cần làm:** mở PowerShell bằng quyền Administrator và chạy một lần `<storage_root>\governance\remove-acl-leftovers.ps1`. Script chỉ xóa đúng danh sách trên, không đổi quyền diện rộng và không chạm `hybrid-independent-h1/`. Sau đó gỡ allowlist tương ứng trong `backend/scripts/audit_docs_information_architecture.py` và dòng `.gitignore` cuối cùng còn che `fixtures-hybrid-preview-v174/`.
- Cho tới lúc đó `audit_docs_information_architecture.py` báo đúng thực tế: Git sạch, `filesystem_clean = False`.

---

## 2. Điều Kiện Nghiên Cứu, Pháp Lý, Hạ Tầng & Phát Hành (Chờ Điều Kiện Bên Ngoài / Quyết Định Owner)

### ISSUE-OPS-THIRD-PARTY-LICENSE-AUDIT — Giấy phép `LICENSE`, `pymupdf` (AGPL-3.0), Bản quyền ngữ liệu SGK & `8` Module Test-Coupled
- Kho chưa tạo tệp `LICENSE` tự động do cần quyết định Owner trên 2 ràng buộc pháp lý đã kiểm toán đầy đủ:
  1. **`pymupdf` `1.28.2` (`Dual Licensed: AGPL-3.0 / Artifex Commercial`):** dùng trong `backend/app/ingestion/document_reader.py` (`extract_pdf_structured`: `fitz.open`, `page.rect`, `get_text("blocks")`, `get_images`, `get_drawings`; `render_pdf_page_normalized`: `get_pixmap`) cùng `evaluate_unified_input_corpus.py` và 2 bài test. Các thư viện backend còn lại gồm `psycopg2-binary 2.9.13` (`LGPL with exceptions`, copyleft yếu, tương thích khi dùng nguyên trạng), `certifi` (`MPL-2.0`, copyleft yếu cấp tệp), còn lại và toàn bộ `frontend/package.json` (`pdfjs-dist` Apache-2.0, `react`/`three`/`zustand` MIT) đều permissive. Lưu ý kỹ thuật: thay `pymupdf` sang permissive cần đồng thời một thư viện đọc chữ/layout/đồ họa (`pypdf`/`pdfplumber`) và một thư viện raster (`pypdfium2` Apache-2.0/BSD) vì `pypdf` không có `get_drawings()` và `get_pixmap()`.
  2. **Ngữ liệu đề bài SGK Toán 11–12** trong `docs/evaluation/` thuộc bản quyền NXB Giáo dục Việt Nam — bắt buộc tách ngoài mọi giấy phép mã nguồn mở.
  - **3 phương án trình Owner chọn:** (A) Phát hành mã nguồn theo **AGPL-3.0** + tách riêng điều khoản dữ liệu SGK; (B) Mua **giấy phép thương mại Artifex** cho PyMuPDF + chọn giấy phép mã độc quyền/MIT/Apache-2.0 + tách dữ liệu SGK; (C) Phê duyệt lộ trình thay `pymupdf` bằng `pypdf` + `pypdfium2` trước phát hành để dùng giấy phép permissive (**MIT / Apache-2.0**) + tách dữ liệu SGK.
- **`8` module không có caller trong sản phẩm, giữ lại có lý do** (gỡ chúng là mất kiểm thử hoặc mất hợp đồng đang khóa):
  - Oracle và hợp đồng chỉ kiểm thử đọc: `scene3d-representation-consistency.ts` (`4` bộ Vitest), `semantic_program/section_provenance.py`, `visual_obligations.py`, `product_capability.py` (ma trận năng lực sản phẩm), `scene_symbol_enrichment.py` (script dựng bài mẫu), `vacl/orchestrator.py` (vòng lặp VACL trong kiểm thử).
  - Giao diện không còn gắn vào `App.tsx` nhưng được kiểm thử bảo mật/điều hướng dùng: `HistoryView.tsx`, `AuthGate.tsx` (chỉ chuyển tiếp `AuthGateModal`). Owner quyết định khi muốn gỡ hẳn `#view-history`.

### ISSUE-RESEARCH-H1-SEALED — Kiểm định độc lập `H-1` (`NOT_MEASURED`)
- Tập `94` mẫu VMMU giữ niêm phong tuyệt đối (`opened = 0`); bảo toàn nguyên vẹn `research-candidate-168`, `C168`–`C177`, `SS1`/`SS2`, `RQ1`/`RQ2`.

### ISSUE-RESEARCH-LEARNING-EFFECTIVENESS — Đánh giá hiệu quả học tập trên lớp & nghiên cứu học liên tục
- Nghiệm thu kỹ thuật không đồng nghĩa xác nhận hiệu quả học tập trên lớp hay hiệu quả nghiên cứu của học liên tục (`CONTINUAL_LEARNING_EFFECTIVENESS_NOT_ESTABLISHED` ngay cả khi `VACL_MODE = "isolated_test"` đã được kích hoạt có kiểm soát); `3` template C21 trong `backend/tests/fixtures/integration/hybrid-backend-replacement/` giữ `PENDING_OWNER_DECISION`.

### ISSUE-OPS-OLD-STORAGE-COPIES — Bản sao lưu trữ cũ ngoài `<storage_root>`
- Dữ liệu đã chuyển hết về một `<storage_root>` và đối chiếu checksum; ứng dụng, script và kiểm thử chỉ dùng gốc mới. Bản nguồn cũ của Model 1, junction trỏ tới nó và vỏ thư mục lưu trữ cũ **vẫn còn trên đĩa**, ghi trong `<storage_root>/storage-manifest.json` (`deletion_permission: DENY`). Gỡ chúng là quyết định của Owner.

### ISSUE-OPS-PRODUCTION-DEPLOY — Triển khai backend production và phát hành `v1.0.0`
- `PRODUCTION_DEPLOYMENT_VERIFIED = NO` (`BACKEND_DEPLOYMENT_PENDING = true`). Stack Linux đã đạt Gate E trên Docker cục bộ (4 CPU / 4 GB), nhưng chưa có máy chủ, DNS, chứng chỉ hay nơi giữ bản sao lưu. Trình tự nằm ở [`deployment/production.md`](deployment/production.md).
- Cần kiểm tra trên hạ tầng thật: địa chỉ IP của khách sau lớp rewrite của Vercel (giới hạn theo địa chỉ có thể gộp cả trang), và các lệnh sao lưu/khôi phục đúng như ghi trong runbook (quy trình đã diễn tập trên một image trước đó; các lệnh nguyên văn thì chưa).
- `backend/requirements.txt` không ghim phiên bản, nên hai lần build image có thể khác nhau; hiện runbook khóa bằng tên image theo commit. Ghim phiên bản trước lần build production đầu tiên.
- Chưa `push`, `merge`, `tag` hay phát hành. Thư mục cục bộ `.superpowers/` (~`45.7 GB`) nằm ngoài Git và thuộc quyền Owner.
