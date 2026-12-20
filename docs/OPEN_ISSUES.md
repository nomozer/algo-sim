# OPEN_ISSUES.md — Danh Mục Vấn Đề Kỹ Thuật & Giới Hạn Đang Mở

> Danh sách tập trung **chỉ các vấn đề thực sự đang mở, giới hạn năng lực đã xác nhận và điều kiện phát hành ngoài phạm vi kỹ thuật cục bộ** của AlgoSim (`main`). Các hạng mục đã đóng được lưu đầy đủ trong lịch sử Git, [`../CHANGELOG.md`](../CHANGELOG.md), [`CURRENT_STATE.md`](CURRENT_STATE.md) và [`evaluation/results.md`](evaluation/results.md); không tích lũy nhật ký đã đóng tại đây.

---

## 1. Vấn Đề Kỹ Thuật Đang Mở (Nhỏ / Không Chặn Nghiệm Thu Sản Phẩm Cục Bộ)

### ISSUE-ARCH-MULTIPLAN-LABELS — Đặt tên điểm phụ & nhân chứng ở phương án phụ
- Khi chuyển giữa các cách dựng khác nhau của cùng một bài, cùng tên điểm phụ (ví dụ `M`) có thể chỉ đối tượng khác nhau (`FRESH_C173_12`, `FRESH_C175_04`); một số phương án phụ dùng lại cạnh đề còn khoảng trống nhân chứng cục bộ (`C174_PRISM_SKEW` / `FRESH_C175_07` cách 2).

### ISSUE-EVAL-FROZEN-CANDIDATE-IDENTITY — Kiểm thử danh tính Candidate `177` đóng băng
- Các kiểm thử khóa danh tính nghiên cứu Candidate `177` (`test_schema_khong_troi`, kiểm tra `tree_hash` / `product_commit_sha` cũ) phản ánh ranh giới đóng băng nghiên cứu `C177` và giữ nguyên không chỉnh sửa; chỉ cập nhật khi Owner phê duyệt đợt đóng băng Candidate mới.

### ISSUE-EVAL-VACL-STEP-EDITOR — Ràng buộc cổng VACL & kiểm tra phụ thuộc khi giáo viên sửa bước
- Bộ đánh giá VACL ngoại tuyến (`VACL_MODE = off`) giữ champion `v5_shipped` (`Rel98`); cổng đánh giá đa cách chưa khử trùng đẳng cấu như tuyến live (`S2_14_regsq44_angle_SA_ABCD` — sửa tiêu chí cổng cần quyết định Owner).
- Trình sửa bước giáo viên (`step_editor`) đã tính lại thành công khi sửa bước mặt phẳng trung trực sau khi gỡ đối tượng đường tròn lớn phụ (`test_gaclq_s11_five_edit_categories_end_to_end` PASS, `VERIFIED_EQUIVALENT_ALTERNATIVE`), và tiếp tục từ chối đúng `MISSING_DEPENDENCY` khi xóa/sửa bước sinh điểm cần chiếu.

### ISSUE-EVAL-READER-CAPABILITY-BOUNDARY — Biên năng lực đọc đề & tập nghiệm chính xác (`10` ca `FAIL_CLOSED_ON_SERVABLE`)
- Từ chối đúng: `FRESH_C172_01` (đề không định nghĩa điểm `O` trong `[M, GH, O]`), `FRESH_C176_HO_03` (`EXACT_DOMAIN_EXCEEDED`: `arctan 3` không chính xác theo độ).
- Phụ thuộc Model 1 (`AxoV9`, không huấn luyện lại theo nguyên tắc bảo toàn nghiên cứu): `FRESH_C176_DEV_14` (`AMBIGUOUS_FACT`), một số mẫu nón/trụ/cầu-ngược chưa có luật parser tất định (`FRESH_C176_DEV_11`, `DEV_12`, `DEV_13`, `FRESH_C177_HO_07`).
  - Ngoài phạm vi đóng hiện hành (fail-closed có kiểm soát, không xấp xỉ số thực):
    - Trường hợp đòi biểu đồ Euclid ngoài metric (`FRESH_C172_05`), mặt phẳng `Oxyz` chỉ cho bằng phương trình không qua 3 điểm (`C174_OXYZ_LINE_PLANE`, tương tự `2/11` bài mẫu `Oxyz` trong thư viện vẫn `valid = True` qua hợp đồng hiển thị 3D thống nhất).
    - Mặt phẳng cắt trụ vuông góc trục không nêu vị trí cắt (`BRIDGE_UNSUPPORTED_CURVED`), mặt cầu độc lập tiếp xúc mặt phẳng 1 ký tự `(P)` (`OUT_OF_SCOPE`, hiện hỗ trợ tiếp diện trên khối đa diện 3 điểm), và yêu cầu chỉ `"Dựng mặt cầu ngoại tiếp..."` không có tỉ lệ cạnh/chiều cao (`QUESTION_CONTEXT_UNSUPPORTED`).
    - Thiết diện khối trụ có nửa dây vô tỉ (`√(R² − d²) ∉ ℚ` → `CURVED_SECTION_OUTSIDE_V1_CLOSURE`), mặt cầu nội tiếp có tỉ số trung đoạn/bán kính nội tiếp đáy vô tỉ (`SM/OM ∉ ℚ` → `EXACT_DOMAIN_EXCEEDED`), góc nhị diện có hướng tù `(90°, 180°]` (`UNSUPPORTED_CAPABILITY`), độ sâu tìm kiếm `max_depth = 8`, mệnh đề điều kiện `"Nếu mặt phẳng … thì …"`.
    - OCR ảnh bài toán phát triển độc lập ngoài phạm vi v1.0.0 (`503 LOCAL_ONLY_CLOUD_VISION_DISABLED` với ảnh trong `local-only-scoped`; `.docx`/`.pdf` có lớp văn bản hoạt động bình thường).

### ISSUE-OPS-WINDOWS-ACL-LEGACY-DIRS — Thư mục/tệp lịch sử khóa ACL Windows (`WinError 5`)
- `17` thư mục rỗng và `4` `.pyc` cũ dưới `docs/evaluation/geometry/runs/` (cùng thư mục di sản `fixtures-hybrid-preview-v174` đã sao lưu sang `<storage_root>/archive/docs-restructure-c175/`) bị khóa ACL Windows ở cấp hệ điều hành (và `backend/.tmp/pytest-05045731f8a046b9ba317bc970ecca11/`), được allowlist nguyên trạng trong `audit_docs_information_architecture.py`; không chạy `takeown` hay nới ACL trái phép.

---

## 2. Điều Kiện Nghiên Cứu, Hạ Tầng & Phát Hành (Chờ Điều Kiện Bên Ngoài / Quyết Định Owner)

### ISSUE-RESEARCH-H1-SEALED — Kiểm định độc lập `H-1` (`NOT_MEASURED`)
- Tập `94` mẫu VMMU giữ niêm phong tuyệt đối (`opened = 0`); chưa mở `H-1C` bên ngoài trước khi có tập đề độc lập và phê duyệt của Owner. Bảo toàn nguyên vẹn tag `research-candidate-168`, `C168`, `C177`, `SS1`/`SS2`, `RQ1`/`RQ2`.

### ISSUE-RESEARCH-LEARNING-EFFECTIVENESS — Xác nhận hiệu quả học tập trên lớp
- Nghiệm thu kỹ thuật (hình học, phụ thuộc, hiển thị 3D, lịch sử, hồi quy) không đồng nghĩa xác nhận hiệu quả học tập; đánh giá hiệu quả sư phạm cần thực nghiệm độc lập với giáo viên và học sinh.
- `VACL_MODE = "off"` (`CONTINUAL_LEARNING_EFFECTIVENESS_NOT_ESTABLISHED`); `3` template C21 trong `tests/fixtures/geometry/integration/hybrid-backend-replacement/` giữ `PENDING_OWNER_DECISION`.

### ISSUE-OPS-DOCKER-GATE-E — Cổng Docker Linux `4c/4G` (`Gate E`)
- **PostgreSQL 16 thực (`Gate C`) đã đóng đạt `22/22 PASS`** trên máy cục bộ qua nhị phân PostgreSQL 16 cô lập (`.superpowers/pgsql16`, `alembic upgrade head` tới `d3f8b2a1c6e4`, `alembic check` sạch, restart durability và concurrency).
- Chỉ còn **Gate E Docker Linux `4c/4G`** ở trạng thái `BLOCKED` do dịch vụ Windows `com.docker.service` đang ở trạng thái `Stopped`/`Manual` (`open //./pipe/dockerDesktopLinuxEngine: The system cannot find the file specified`); cần chạy trên máy chủ có Docker daemon Linux (hoặc Owner bật Docker Desktop với quyền Admin) để đóng hoàn toàn Gate E trước khi gắn tag phát hành.

### ISSUE-OPS-PRODUCTION-DEPLOY — Triển khai Production Backend & Phát hành `v1.0.0`
- `PRODUCTION_DEPLOYMENT_VERIFIED = NO` (`BACKEND_DEPLOYMENT_PENDING = true`): đã kiểm chứng frontend Vercel (`https://hoclieu.tech`), nhưng chưa triển khai backend VPS, PostgreSQL 16 managed, Nginx/TLS, và chưa push/merge/tag `v1.0.0` trước khi Owner nghiệm thu.
- Ghi nhận quản trị kho: hai cây lịch sử `runs/` dưới `tests/fixtures/geometry/` và `backend/scripts/eval_tools/` đã được giải thể hoàn toàn và khóa tái xuất hiện trong `test_repository_structure_guards.py`; `tests/fixtures/geometry/` hiện giữ **`1,850`** tệp fixture được tổ chức theo miền chức năng phục vụ kiểm thử/tái lập nghiên cứu và dẫn chứng luận văn (`DEMO_SPOT_CHECK.json`, `stability-6.7.2`, corpus đóng băng); không di chuyển hay xóa tài sản nghiên cứu khi chưa có quyết định Owner. `RequestContract` (`semantic_program/route.py::verify_and_compile`) giữ tương thích nội bộ (`COMPATIBILITY_REQUIRED`).
