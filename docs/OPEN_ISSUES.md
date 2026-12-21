# OPEN_ISSUES.md — Danh Mục Vấn Đề Kỹ Thuật & Giới Hạn Đang Mở

> Danh sách tập trung **chỉ các vấn đề thực sự đang mở, giới hạn năng lực đã xác nhận và điều kiện phát hành ngoài phạm vi kỹ thuật cục bộ** của AlgoSim (`main`). Các hạng mục đã đóng được lưu đầy đủ trong lịch sử Git, [`../CHANGELOG.md`](../CHANGELOG.md), [`CURRENT_STATE.md`](CURRENT_STATE.md) và [`evaluation/results.md`](evaluation/results.md); không tích lũy nhật ký đã đóng tại đây.

---

## 1. Vấn Đề Kỹ Thuật Đang Mở (Nhỏ / Không Chặn Nghiệm Thu Sản Phẩm Cục Bộ)

### ISSUE-EVAL-FROZEN-CANDIDATE-IDENTITY — Kiểm thử danh tính Candidate `177` đóng băng
- Các kiểm thử khóa danh tính nghiên cứu Candidate `177` (`test_schema_khong_troi`, kiểm tra `tree_hash` / `product_commit_sha` / `CACHE_VERSION = 180` cũ, gồm `16` kiểm thử sau khi sửa `test_inv_05` so sánh `locked_cache_version >= cache_version`) phản ánh ranh giới đóng băng nghiên cứu `C177` và giữ nguyên không chỉnh sửa; chỉ cập nhật khi Owner phê duyệt đợt đóng băng Candidate mới. Tính toàn vẹn trên commit đóng băng lịch sử tiếp tục xác minh `100%` PASS qua `backend/scripts/run_historical_freeze_verification.py`.

### ISSUE-EVAL-VACL-STEP-EDITOR — Ràng buộc cổng VACL & kiểm tra phụ thuộc khi giáo viên sửa bước
- Bộ đánh giá VACL ngoại tuyến (`VACL_MODE = off`) giữ nguyên champion `v5_shipped` (`Rel98`); trùng lặp phương án đẳng cấu đã được khử thống nhất ở tầng lập kế hoạch (`planner.py`, gồm `S2_14_regsq44_angle_SA_ABCD`).
- Trình sửa bước giáo viên (`step_editor`) đã tính lại thành công khi sửa bước mặt phẳng trung trực (`test_gaclq_s11_five_edit_categories_end_to_end` PASS, `VERIFIED_EQUIVALENT_ALTERNATIVE`), và tiếp tục từ chối đúng `MISSING_DEPENDENCY` khi xóa/sửa bước sinh điểm cần chiếu.

### ISSUE-EVAL-READER-CAPABILITY-BOUNDARY — Biên năng lực đọc đề, bộ toán tử & tập nghiệm chính xác (`7` ca `FAIL_CLOSED_ON_SERVABLE` còn lại)
- Đã đóng thêm `3` ca phục vụ tất định trong đợt ổn định phát hành (`FRESH_C176_DEV_11`, `FRESH_C176_DEV_12`, `C174_CONE_AXIAL`) cùng ca tổng quát mặt cầu có tên `(S)`/`(Σ)` và đường tròn giao tuyến đặt tên `(C)`; kiểm toán nguyên nhân gốc cho thấy `0/7` ca còn lại là lỗi trong năng lực đã hỗ trợ:
  - Từ chối đúng (thiếu dữ kiện / vô tỉ / ngoài metric): `FRESH_C172_01` (đề không định nghĩa điểm `O` trong `[M, GH, O]`), `FRESH_C176_HO_03` (`EXACT_DOMAIN_EXCEEDED`: `arctan 3` không chính xác theo độ), `FRESH_C172_05` (đòi biểu đồ Euclid ngoài metric).
  - Ranh giới bộ toán tử / registry & cầu nối (không quy kết máy móc cho riêng Model 1 `AxoV9`): `FRESH_C176_DEV_14` (chưa hỗ trợ mục tiêu chu vi thiết diện `ask_section_perimeter`), `FRESH_C176_DEV_13` (điểm `K` chưa xác định vị trí kết hợp tiếp diện mặt cầu trừu tượng), `FRESH_C177_HO_07` (chưa hỗ trợ bài toán ngược `section_radius → distance`).
  - Ngoài phạm vi đóng hiện hành (fail-closed có kiểm soát, không xấp xỉ số thực):
    - Mặt phẳng `Oxyz` chỉ cho bằng phương trình không qua 3 điểm (`C174_OXYZ_LINE_PLANE`, tương tự `2/11` bài mẫu `Oxyz` trong thư viện vẫn `valid = True` qua hợp đồng hiển thị 3D thống nhất).
    - Mặt phẳng cắt trụ vuông góc trục không nêu vị trí cắt (`BRIDGE_UNSUPPORTED_CURVED`), mặt cầu độc lập tiếp xúc mặt phẳng 1 ký tự `(P)` (`OUT_OF_SCOPE`, hiện hỗ trợ tiếp diện trên khối đa diện 3 điểm), và yêu cầu chỉ `"Dựng mặt cầu ngoại tiếp..."` không có tỉ lệ cạnh/chiều cao (`QUESTION_CONTEXT_UNSUPPORTED`).
    - Thiết diện khối trụ có nửa dây vô tỉ (`√(R² − d²) ∉ ℚ` → `CURVED_SECTION_OUTSIDE_V1_CLOSURE`), mặt cầu nội tiếp có tỉ số trung đoạn/bán kính nội tiếp đáy vô tỉ (`SM/OM ∉ ℚ` → `EXACT_DOMAIN_EXCEEDED`), góc nhị diện có hướng tù `(90°, 180°]` (`UNSUPPORTED_CAPABILITY`), độ sâu tìm kiếm `max_depth = 8`, mệnh đề điều kiện `"Nếu mặt phẳng … thì …"`.
    - OCR ảnh bài toán phát triển độc lập ngoài phạm vi v1.0.0 (`503 LOCAL_ONLY_CLOUD_VISION_DISABLED` với ảnh trong `local-only-scoped`; `.docx`/`.pdf` có lớp văn bản hoạt động bình thường).

### ISSUE-OPS-WINDOWS-ACL-LEGACY-DIRS — Thư mục/tệp lịch sử khóa ACL Windows (`WinError 5`)
- `17` thư mục rỗng và `4` `.pyc` cũ dưới `docs/evaluation/geometry/runs/` (cùng bản sao di sản đã lưu trữ tại `<storage_root>/archive/docs-restructure-c175/`) bị khóa ACL Windows ở cấp hệ điều hành (và `backend/.tmp/pytest-05045731f8a046b9ba317bc970ecca11/`), được allowlist nguyên trạng trong `audit_docs_information_architecture.py`; không chạy `takeown` hay nới ACL trái phép.

---

## 2. Điều Kiện Nghiên Cứu, Hạ Tầng & Phát Hành (Chờ Điều Kiện Bên Ngoài / Quyết Định Owner)

### ISSUE-RESEARCH-H1-SEALED — Kiểm định độc lập `H-1` (`NOT_MEASURED`)
- Tập `94` mẫu VMMU giữ niêm phong tuyệt đối (`opened = 0`); chưa mở `H-1C` bên ngoài trước khi có tập đề độc lập và phê duyệt của Owner. Bảo toàn nguyên vẹn tag `research-candidate-168`, `C168`, `C177`, `SS1`/`SS2`, `RQ1`/`RQ2`.

### ISSUE-RESEARCH-LEARNING-EFFECTIVENESS — Xác nhận hiệu quả học tập trên lớp
- Nghiệm thu kỹ thuật (hình học, phụ thuộc, hiển thị 3D, lịch sử, hồi quy) không đồng nghĩa xác nhận hiệu quả học tập; đánh giá hiệu quả sư phạm cần thực nghiệm độc lập với giáo viên và học sinh.
- `VACL_MODE = "off"` (`CONTINUAL_LEARNING_EFFECTIVENESS_NOT_ESTABLISHED`); `3` template C21 trong `tests/fixtures/geometry/integration/hybrid-backend-replacement/` giữ `PENDING_OWNER_DECISION`.

### ISSUE-OPS-DOCKER-GATE-E — Cổng Docker Linux `4c/4G` (`Gate E`)
- **PostgreSQL 16 thực (`Gate C`) đã chạy lại và đạt `22/22 PASS` trực tiếp trên mốc mã nguồn sản phẩm cuối `51bbc7438`** qua nhị phân PostgreSQL 16 cô lập (`.superpowers/pgsql16`, `alembic upgrade head` tới `d3f8b2a1c6e4`, `alembic check` sạch, restart durability và concurrency).
- Chỉ còn **Gate E Docker Linux `4c/4G`** ở trạng thái **`BLOCKED`** do dịch vụ Windows `com.docker.service` đang dừng (`failed to connect to the docker API at npipe:////./pipe/dockerDesktopLinuxEngine: The system cannot find the file specified`); không giả lập. Hành động cần Owner thực hiện với quyền Admin trước khi gắn tag `v1.0.0`: bật Docker Desktop hoặc chạy `Start-Service com.docker.service`, sau đó chạy cổng Docker Linux `4c/4G`.

### ISSUE-OPS-PRODUCTION-DEPLOY — Triển khai Production Backend & Phát hành `v1.0.0`
- `PRODUCTION_DEPLOYMENT_VERIFIED = NO` (`BACKEND_DEPLOYMENT_PENDING = true`): đã kiểm chứng frontend Vercel (`https://hoclieu.tech`), nhưng chưa triển khai backend VPS, PostgreSQL 16 managed, Nginx/TLS, và chưa push/merge/tag `v1.0.0` trước khi Owner nghiệm thu.
- Ghi nhận quản trị kho: hai cây lịch sử `runs/` dưới `tests/fixtures/geometry/` và `backend/scripts/eval_tools/` đã bị giải thể và khóa tái xuất hiện trong `test_repository_structure_guards.py`; kho hiện còn **`3,059`** tệp tracked (`tests/fixtures/geometry/` **`1,250`** tệp sau khi gỡ `474` tệp fixture zero-caller trong đợt hợp nhất nguyên nhân gốc và `126` bản sao preview trùng ở `494716418`, bảo toàn `100%` gói `preview/`, CIC-D1 và bằng chứng nghiên cứu/luận văn); `backend/scripts/eval_tools/` gồm **`106`** công cụ `.py` dùng chung `common_io.py`; `RequestContract` (`semantic_program/route.py::verify_and_compile`) giữ tương thích nội bộ (`COMPATIBILITY_REQUIRED`). Các thành phần cần phê duyệt Owner trước khi dọn tiếp: `backend/experimental/construction_planner/` (`14` tệp gắn `CANDIDATE_V2_FREEZE_SHA256`) và thư mục cục bộ ngoài Git `.superpowers/` (~`45.7 GB`, đang chứa nhị phân `pgsql16`).
