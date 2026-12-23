# OPEN_ISSUES.md — Danh Mục Vấn Đề Kỹ Thuật & Giới Hạn Đang Mở

> Chỉ chứa **các vấn đề thực sự đang mở, giới hạn năng lực đã xác nhận và điều kiện phát hành ngoài phạm vi kỹ thuật cục bộ** của AlgoSim (`main`). Lịch sử các hạng mục đã đóng nằm trong Git, [`reference/changelog.md`](reference/changelog.md), [`CURRENT_STATE.md`](CURRENT_STATE.md) và [`evaluation/results.md`](evaluation/results.md).

---

## 1. Vấn Đề Kỹ Thuật Đang Mở (Nhỏ / Không Chặn Nghiệm Thu Sản Phẩm Cục Bộ)

### ISSUE-EVAL-FROZEN-CANDIDATE-IDENTITY — Kiểm thử danh tính Candidate `177` đóng băng
- `6` kiểm thử thuần so sánh `HEAD == C177` (`tree_hash` / `product_commit_sha` / `CACHE_VERSION = 180` / `test_schema_khong_troi`) đã được tách sạch khỏi `pytest` mặc định qua marker `@pytest.mark.candidate_freeze` (`backend/pytest.ini`) và tích hợp chạy trực tiếp trên commit đóng băng thật `db8a9d873` trong `backend/scripts/run_historical_freeze_verification.py` (`100%` PASS). Toàn bộ kiểm thử chống giả mạo và kiểm thử sản phẩm sống vẫn chạy trong `pytest` mặc định (`15,721` PASS, `0` failed; PG16 `22/22 PASS`). Chỉ cập nhật manifest `EVALUATION_CANDIDATE.json` khi Owner phê duyệt đợt đóng băng Candidate mới.

### ISSUE-EVAL-VACL-STEP-EDITOR — VACL chạy có kiểm soát (`isolated_test`); hiệu quả học liên tục chưa được xác nhận
- Năm trạng thái, không gộp: **đã kích hoạt** — có (`isolated_test` mặc định, `off` là kill-switch không đọc/ghi đĩa) · **tiếp nhận phản hồi** — có · **cải thiện được kiểm chứng** — mới ở phép đo có kiểm soát: ứng viên học từ các hình khác chọn đúng bước của giáo viên trên `7/7` hình chưa gặp; cổng của sản phẩm chưa chấp nhận vì chưa đủ bài học để chấm, nên champion được giữ nguyên · **promote vào kho cách ly / vào production** — chưa / chưa · **hiệu quả nghiên cứu** — `CONTINUAL_LEARNING_EFFECTIVENESS_NOT_ESTABLISHED`. Không có đường promote tự động; `v5_shipped`, `Rel98` và `H-1` không bị chạm.
- Giới hạn đã biết của việc sửa bước dựng:
  - Sửa một bước nằm **trước** thiết diện của bài dựng trực tiếp (hoặc trước nhân chứng của mặt cầu nội tiếp, nón, trụ) bị từ chối có kiểm soát bằng `UNSUPPORTED_DOWNSTREAM_RECOMPUTE`: trình sửa chưa dựng lại được các vết mặt phía sau.
  - Bản sửa tạo ra một quan hệ vuông góc **mới** thì hình không tự thêm ký hiệu góc vuông; ký hiệu cũ không còn đúng thì được gỡ.
  - Chưa hiểu bằng chữ: đổi thứ tự bước, xóa thẳng một bước (chỉ có "Báo bước dư"), nối nhiều đoạn trong một câu ("nối AM và BM"), vừa bỏ điểm cũ vừa đặt điểm mới, và "trực tâm". Các câu này bị từ chối với lý do, không đoán.
- Giới hạn đã biết của việc học:
  - Model 2 chỉ xếp hạng các phép dựng tại một trạng thái tìm kiếm. Thứ tự các phương án đưa cho học sinh do khóa tất định của Planner quyết định, nên một ứng viên tốt hơn chưa làm đổi thứ tự ấy.
  - Bài học là cặp vector đặc trưng; đề đổi tên hoặc đổi tỉ lệ cho cùng một bài học. Muốn đủ `10` bài học giữ lại để chấm (`min_pref_groups`) cần nhiều lượt sửa khác nhau thật sự, nên hiện chưa thể kết luận về cải thiện.
  - Bước giáo viên thêm nằm ngoài các phép Planner tự đề xuất thì được lưu mà không huấn luyện (`PLANNER_ADMISSION_GAP`, `NO_NEW_CONSTRUCTION`).
  - Duyệt phản hồi, xem trạng thái và chạy chu kỳ chỉ có qua API, chưa có màn hình.
- Giới hạn đã biết của kho phản hồi: rút lại phản hồi là vĩnh viễn; bản sửa đã bị thay thế vẫn tính vào hạn mức ngày của giáo viên cho tới chu kỳ sau; đổi `ALGOSIM_VACL_SECRET` làm một phần phản hồi không còn đối chiếu được người gửi và bị rút.

### ISSUE-EVAL-CONSTRUCTION-STEP-LIMITS — Giới hạn đã biết của chuỗi bước dựng
Đáp số và hình của các dạng dưới đây đúng; phần còn thiếu là lời dựng chi tiết.
- Bước "Hạ … ⊥ (…)" chưa chỉ ra chân đường cao khi cần dời điểm theo đường song song, điều Planner chưa làm: khoảng cách từ B đến (SCD) khi AB ∥ CD và SA ⊥ đáy; giữa SC và BD trong hình chóp đáy vuông; giữa AB và SC trong hình chóp tứ giác đều; giữa hai mặt phẳng song song (AB'D') và (BC'D) của hình lập phương. Phương án như vậy chỉ được đưa ra khi không còn phương án nào xác định được chân.
- Một quan hệ vuông góc được giải thích khi nó suy ra từ góc vuông của đáy, đường cao, tam giác cân, đường song song hoặc một bước trước đó. Quan hệ chỉ đúng nhờ tính đối xứng (chẳng hạn hai mặt bên của hình chóp đều) thì được nêu mà chưa có lý do.
- Thiết diện của hình chóp đều cắt bởi mặt phẳng qua trung điểm các cạnh có thể chỉ có một lời giải, không có phương án thứ hai để so sánh.
- Vài điểm phụ xuất hiện mà lời kể chưa giới thiệu: điểm Q′ trong thiết diện, trục Δ của hình chóp, đường song song dựng thêm khi góc giữa hai đường bằng 90°.
- Cách viết tên chưa thống nhất ở vài bước: DC′ và C′D, mặt (A′B′C) và (A′B′CD), tiêu đề "Chứng minh B′D ⊥ …" trong khi chứng minh cho B′H, "tứ diện S.ABC" ở đề hỏi khối chóp S.ABC.
- Dữ kiện phụ của đáy (hình thang vuông, độ dài đường chéo, mặt bên vuông góc đáy) không phải lúc nào cũng được nhắc lại ở bước dựng đáy.
- Mặt phẳng phụ có thể mang tên theo thứ tự điểm dựng, như (BAM), (DAK).
- Góc cho sẵn hiện ở bảng thông số, không ghi trên hình.
- Tâm đáy chỉ được nhắc ngay trong câu hỏi ("khoảng cách từ tâm O của đáy đến …") thì bị từ chối; viết "Gọi O là tâm của đáy" thành câu riêng thì giải được.
- `11` dạng đề trong bộ kiểm tra bị từ chối có kiểm soát: hình nón và hình trụ gọi tên đỉnh, tâm đáy (`2`); hình nón hỏi hai đại lượng trong một câu; mặt phẳng song song đáy cắt hình nón; mặt cầu cho bằng tâm và một điểm; mặt cầu tiếp xúc (ABC) tại A (`2`); mặt cầu bị cắt bởi mặt phẳng cách tâm một khoảng cho trước; và ba đề tọa độ `Oxyz`.

### ISSUE-OPS-GUEST-REFRESH-QUOTA — Khách có thể giải thêm bài qua đường làm mới lịch sử
- `POST /api/history/refresh-local` làm mới bản ghi cũ lưu trong trình duyệt của khách mà không trừ lượt thử. Máy chủ không có gì để đối chiếu bản ghi ấy, nên một khách cố ý gọi thẳng API với đề mới vẫn được giải. Giao diện không tạo ra lời gọi như vậy.
- Thiệt hại có giới hạn: chỉ tốn CPU cục bộ, không gọi dịch vụ trả phí, và bị giới hạn theo địa chỉ. Muốn đóng hẳn thì phải trừ lượt hoặc bỏ việc làm mới cho khách; đó là quyết định sản phẩm của Owner.

### ISSUE-EVAL-READER-CAPABILITY-BOUNDARY — Biên năng lực đọc đề, toán tử & tập nghiệm chính xác (`7` ca còn lại)
- Kiểm toán nguyên nhân gốc xác nhận `0/7` ca `FAIL_CLOSED_ON_SERVABLE` còn lại là lỗi trong năng lực đã hỗ trợ:
  - Từ chối đúng (thiếu dữ kiện / vô tỉ / ngoài metric): `FRESH_C172_01` (không định nghĩa `O` trong `[M, GH, O]`), `FRESH_C176_HO_03` (`arctan 3` vô tỉ theo độ), `FRESH_C172_05` (ngoài metric).
  - Ngoài phạm vi bộ toán tử / cầu nối hiện hành (fail-closed có kiểm soát): `FRESH_C176_DEV_14` (chu vi thiết diện `ask_section_perimeter`), `FRESH_C176_DEV_13` (điểm `K` chưa xác định vị trí kết hợp tiếp diện mặt cầu trừu tượng), `FRESH_C177_HO_07` (bài toán ngược `section_radius → distance`), mặt phẳng `Oxyz` chỉ cho bằng phương trình không qua 3 điểm (`C174_OXYZ_LINE_PLANE`), mặt phẳng cắt trụ vuông góc trục không nêu vị trí, tiếp diện mặt cầu độc lập với mặt phẳng 1 ký tự `(P)`, yêu cầu chỉ `"Dựng mặt cầu ngoại tiếp..."` thiếu tỉ lệ kích thước, thiết diện trụ có nửa dây vô tỉ (`√(R² − d²) ∉ ℚ`), mặt cầu nội tiếp có `SM/OM ∉ ℚ`, góc nhị diện có hướng tù `(90°, 180°]`, mệnh đề điều kiện `"Nếu … thì …"`, hình nón gọi tên đỉnh và tâm đáy riêng trong câu quan hệ (`CURVED_RELATION_UNSUPPORTED`), nón cho đường sinh kèm diện tích (`BRIDGE_UNSUPPORTED_CURVED`), giao tuyến `(SAC) ∩ (SBD)` không cho kích thước (`MISSING_DIMENSION`), `SD ∩ (MNP)` khi `M, N, P` khai bằng một câu trung điểm gộp (`AMBIGUOUS_FACT`), và OCR ảnh (tách ngoài v1.0.0; `.docx`/`.pdf` lớp văn bản hoạt động bình thường).

### ISSUE-OPS-WINDOWS-ACL-LEGACY-DIRS — Thư mục lịch sử khóa ACL Windows, cần Owner chạy một lệnh
- Còn `18` thư mục run cũ dưới `docs/evaluation/geometry/runs/` (`27` thư mục lá rỗng, `4` tệp `.pyc`, `42` tệp JSON preview v174) và `backend/.tmp/pytest-05045731f8a046b9ba317bc970ecca11/`. Chúng không được Git theo dõi, không mã nào đọc, và cả `42` tệp JSON khôi phục được từ lịch sử Git. Chủ sở hữu NTFS là tài khoản sandbox `CodexSandboxOffline`, nên phiên người dùng thường không xóa được (`WinError 5`).
- **Việc Owner cần làm:** mở PowerShell bằng quyền Administrator và chạy `<storage_root>\governance\remove-acl-leftovers.ps1`. Lượt đầu xóa các thư mục run và liệt kê nội dung thư mục pytest, nơi không tài khoản thường nào đọc được; xem danh sách rồi chạy lại với `-PytestFolderReviewed`. Script chỉ xóa đúng danh sách trên, không đổi quyền diện rộng và không chạm `hybrid-independent-h1/`. Sau đó gỡ allowlist tương ứng trong `backend/scripts/audit_docs_information_architecture.py` và dòng `.gitignore` cuối cùng còn che `fixtures-hybrid-preview-v174/`.
- Cho tới lúc đó `audit_docs_information_architecture.py` báo đúng thực tế: Git sạch, `filesystem_clean = False`.

---

## 2. Điều Kiện Nghiên Cứu, Pháp Lý, Hạ Tầng & Phát Hành (Chờ Điều Kiện Bên Ngoài / Quyết Định Owner)

### ISSUE-OPS-THIRD-PARTY-LICENSE-AUDIT — Giấy phép `LICENSE`, `pymupdf` (AGPL-3.0) & Bản quyền ngữ liệu SGK
- Kho chưa tạo tệp `LICENSE` tự động do cần quyết định Owner trên 2 ràng buộc pháp lý đã kiểm toán đầy đủ:
  1. **`pymupdf` `1.28.2` (`Dual Licensed: AGPL-3.0 / Artifex Commercial`):** dùng trong `backend/app/ingestion/document_reader.py` (`extract_pdf_structured`: `fitz.open`, `page.rect`, `get_text("blocks")`, `get_images`, `get_drawings`; `render_pdf_page_normalized`: `get_pixmap`) cùng `evaluate_unified_input_corpus.py` và 2 bài test. Các thư viện backend còn lại gồm `psycopg2-binary 2.9.13` (`LGPL with exceptions`, copyleft yếu, tương thích khi dùng nguyên trạng), `certifi` (`MPL-2.0`, copyleft yếu cấp tệp), còn lại và toàn bộ `frontend/package.json` (`pdfjs-dist` Apache-2.0, `react`/`three`/`zustand` MIT) đều permissive. Lưu ý kỹ thuật: thay `pymupdf` sang permissive cần đồng thời một thư viện đọc chữ/layout/đồ họa (`pypdf`/`pdfplumber`) và một thư viện raster (`pypdfium2` Apache-2.0/BSD) vì `pypdf` không có `get_drawings()` và `get_pixmap()`.
  2. **Ngữ liệu đề bài SGK Toán 11–12** trong `docs/evaluation/` thuộc bản quyền NXB Giáo dục Việt Nam — bắt buộc tách ngoài mọi giấy phép mã nguồn mở.
  - **3 phương án trình Owner chọn:** (A) Phát hành mã nguồn theo **AGPL-3.0** + tách riêng điều khoản dữ liệu SGK; (B) Mua **giấy phép thương mại Artifex** cho PyMuPDF + chọn giấy phép mã độc quyền/MIT/Apache-2.0 + tách dữ liệu SGK; (C) Phê duyệt lộ trình thay `pymupdf` bằng `pypdf` + `pypdfium2` trước phát hành để dùng giấy phép permissive (**MIT / Apache-2.0**) + tách dữ liệu SGK.
- **Module không có nơi gọi trong sản phẩm** đã được phân loại xong; chỉ còn một module giữ lại: `backend/app/simulation/product_capability.py` là sổ khai báo năng lực đã đo bằng chứng (đổi trạng thái một họ hình phải kèm phép đo), do kiểm thử khóa. Oracle nằm trong `__tests__/`, công cụ dựng bài mẫu nằm trong `backend/scripts/`; giao diện 3D cũ, `#view-history` cũ, bộ điều phối VACL thứ hai và các cổng không còn chạy đã gỡ (xem [`reference/changelog.md`](reference/changelog.md)).

### ISSUE-RESEARCH-H1-SEALED — Kiểm định độc lập `H-1` (`NOT_MEASURED`)
- Tập `94` mẫu VMMU giữ niêm phong tuyệt đối (`opened = 0`); bảo toàn nguyên vẹn `research-candidate-168`, `C168`–`C177`, `SS1`/`SS2`, `RQ1`/`RQ2`.

### ISSUE-RESEARCH-LEARNING-EFFECTIVENESS — Đánh giá hiệu quả học tập trên lớp & nghiên cứu học liên tục
- Nghiệm thu kỹ thuật không đồng nghĩa xác nhận hiệu quả học tập trên lớp hay hiệu quả nghiên cứu của học liên tục (`CONTINUAL_LEARNING_EFFECTIVENESS_NOT_ESTABLISHED` ngay cả khi `VACL_MODE = "isolated_test"` đã được kích hoạt có kiểm soát); `3` template C21 trong `backend/tests/fixtures/integration/hybrid-backend-replacement/` giữ `PENDING_OWNER_DECISION`.

### ISSUE-OPS-OLD-STORAGE-COPIES — Bản sao lưu trữ cũ ngoài `<storage_root>`
- Dữ liệu đã chuyển hết về một `<storage_root>`; ứng dụng, script và kiểm thử chỉ dùng gốc mới, không tiến trình nào còn mở bản cũ. Các bản cũ dưới đây **vẫn còn trên đĩa** (`deletion_permission: DENY` trong `<storage_root>/storage-manifest.json`); gỡ chúng là quyết định của Owner. Đường dẫn chính xác nằm trong manifest và `<storage_root>/evidence/system-consolidation-release/old-storage-copies/sha256-comparison.json`:

| Đối tượng | Dung lượng | Đối chiếu SHA-256 ngày 2026-12-24 |
|---|---:|---|
| Thư mục nguồn cũ của Model 1 (trên `C:`) | `17.1 GB` | Cả `620` tệp model và dữ liệu có bản trùng trong kho mới. Phần không có: `1,156` tệp nhật ký máy chủ (`15 MB`) và hai môi trường Python cài lại được (`4.6 GB`). |
| Junction cũ của Model 1 (trong `%LOCALAPPDATA%`) | `0` | Chỉ là junction trỏ tới thư mục trên; gỡ junction trước, không xóa xuyên qua nó. |
| Vỏ của gốc lưu trữ cũ (trên `D:`) | `0.16 GB` | Chỉ còn `temp/` gồm tệp thử và một môi trường Python cũ, cùng các thư mục rỗng. |

- `.superpowers/` (khoảng `44 GB`, ngoài Git): bản lưu trữ `22.7 GB`, ba worktree nghiên cứu còn đăng ký với Git và phần còn lại của worktree cũ `16.5 GB`, workspace `2.5 GB`, sao lưu `1.3 GB`, còn lại dưới `1 GB`. Chưa xóa gì; ba worktree phải gỡ bằng `git worktree remove`.
- Docker: volume `0b7ce6185fc0…` giữ một cơ sở dữ liệu `algosim` cũ có tài khoản người dùng thật; đã giữ nguyên. Tệp đĩa ảo của Docker chiếm `21.6 GB` trên `C:` cho khoảng `2.2 GB` dữ liệu; muốn thu lại phải nén bằng quyền Administrator khi Docker đã tắt.

### ISSUE-OPS-PRODUCTION-DEPLOY — Triển khai backend production và phát hành `v1.0.0`
- `PRODUCTION_DEPLOYMENT_VERIFIED = NO` (`BACKEND_DEPLOYMENT_PENDING = true`). Stack Linux đã đạt Gate E trên Docker cục bộ (4 CPU / 4 GB), nhưng chưa có máy chủ, DNS, chứng chỉ hay nơi giữ bản sao lưu. Trình tự nằm ở [`deployment/production.md`](deployment/production.md).
- Cần kiểm tra trên hạ tầng thật: địa chỉ IP của khách sau lớp rewrite của Vercel (giới hạn theo địa chỉ có thể gộp cả trang). Các lệnh sao lưu, khôi phục và quản trị trong runbook đã chạy nguyên văn trên image cuối với dữ liệu thử.
- Chưa `push`, `merge`, `tag` hay phát hành. Số phiên bản trong `frontend/package.json` vẫn là `0.1.0`; nâng lên `1.0.0` khi phát hành.
