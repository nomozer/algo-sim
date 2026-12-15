# OPEN_ISSUES.md — Danh Mục Vấn Đề Kỹ Thuật & Giới Hạn Đang Mở

> Danh sách vấn đề mở thực tế và giới hạn đã xác nhận của AlgoSim (`WT-MAIN` / `main`). Nội dung lịch sử đã đóng từ các giai đoạn phát triển trước được lưu nguyên vẹn trong lịch sử Git; không duy trì nhật ký dồn dài thừa tại đây.

---

## 1. Trạng Thái Đợt Hoàn Thiện Hệ Thống (`construction-presentation-consolidation`, Candidate `173`)

- **Candidate `174` đang kiểm chuẩn.** Các bài dương bị từ chối trong lượt live với AxoV9 cần được phân loại theo cổng nguồn, parser, ràng buộc metric và khả năng trích xuất trên bản cuối. Kết quả `FRESH_C174` và kiểm tra mọi phương án dựng vẫn thuộc phạm vi nghiệm thu sản phẩm. [Kết quả kiểm chuẩn](evaluation/results.md)
- **Đã đóng ở Candidate `173` (`660bd9458` / `4418a28d0`):**
  - Hợp nhất và sửa tận gốc lớp lỗi trình bày & phụ thuộc trình tự dựng: dấu nhị diện đối dấu tại chân nội đoạn bản lề (`±u`), lọc `curved_solid` gốc trong `collect_solid_boundary_plane_keys` để khối con dẫn xuất không làm gắn nhầm mặt cắt `CUTTING_PLANE` là `SOLID_FACE`, chỉ giữ `goal_witness` qua mục tiêu vô hướng thực sự thụ động (thoái lui khi mục tiêu sau dựng điểm chiếu `point3` dẫn xuất), sắp xếp thứ tự phụ thuộc giả thiết trước bước đường cao, parity vòng đời học sinh trong `response_projection.py`, và kiểm thử `(MNP)` / thiết diện đồng nhất trên `phase-b-views.test.tsx` (xuất `41/41` fixture `fixtures-hybrid-preview-v173`).
  - Dọn an toàn `2,760` tệp lịch sử dư thừa dưới `docs/` (`6,774` tệp / `343.30 MiB` -> `4,053` tệp / `290.03 MiB` cùng với `fixtures-hybrid-preview-v173`, `0` junction) và cập nhật hook quản trị `.claude/hooks/`.
  - Vượt qua Gate A (`FULL_PRODUCT_GATE_PASS`: `16,769` pytest, `227` files / `2,538` Vitest, build `5.8 s`, demo `5/5 + 1/1`, crash `6/6`, tổng `3,142.3 s`), Gate B L6 (`211/211` + `14`), Gate C PG16 (`22/22`), `370/370` + `54/54` non-dev audit, latency `170/170` (`6,263.61 ms`), live acceptance (`20/20` + `LA_21` + `5/5`, `22/22` bài mẫu `emptySub=0`, `FRESH_C172` `6/10` + `2/2`, `FRESH_C173` `7/12` + `2/2` với `0` HTTP 500, `34/34` `verify_live_math_c173.py`) và kiểm tra trực quan PNG trước/sau.
  - Kế thừa nguyên vẹn các sửa lỗi đã đóng từ Candidate `172` (`0e7aa5ce3` / `014616191`), `171` (`26d3850ed` / `d3d0ed6d8`) và `170` (`3241b9628` / `172a35e8a`).

---

## 2. Giới Hạn Nghiên Cứu, Hạ Tầng & Phát Hành Mở (Chờ Điều Kiện Bên Ngoài / Owner)

1. **`INDEPENDENT_H1_VALIDATION = NOT_MEASURED` (`BLOCKED_MISSING_EXTERNAL_H1_CORPUS_AND_PROTOCOL_PRECONDITIONS`):**
   - Bộ `94` mẫu VMMU giữ niêm phong (`opened = 0`); chưa mở `H-1C` bên ngoài trước khi có tập đề độc lập và phê duyệt của Owner. Bảo toàn nguyên vẹn tag `research-candidate-168`.
2. **`CONTINUAL_LEARNING_EFFECTIVENESS_NOT_ESTABLISHED` (`AXO_VACL_MODE = "off"`):**
   - `Rel98` và `v5_shipped` giữ nguyên; chưa có dữ liệu lớp học thực tế để bật học trực tuyến; giữ nguyên `3` template C21 đã cập nhật ngoài Git ở `<storage_root>/evidence/construction-presentation-consolidation-c173/pending_template_refresh_r2/` (`PENDING_OWNER_DECISION` / `paid_project_confirmed = false`).
3. **`PRODUCTION_DEPLOYMENT_VERIFIED = NO` (`BACKEND_DEPLOYMENT_PENDING = true`):**
   - Đã kiểm chứng frontend Vercel (`https://hoclieu.tech`), chưa triển khai backend VPS, PostgreSQL 16 managed, Nginx/TLS hay đẩy nhánh `main` lên remote.
4. **Docker Linux `4c/4G` Gate E (`com.docker.service` Stopped):**
   - `Start-Service` trả `Cannot open 'com.docker.service' service on computer '.'` trên máy Windows cục bộ. Docker CLI không kết nối được với daemon. Gate E của C174 chưa có kết quả.
5. **Biên Năng Lực Toán Học & NLU Đã Khai Báo (`TEXT_ONLY_LOCAL_MODEL1`):**
   - Nhận dạng ảnh OCR phát triển độc lập ngoài phạm vi hiện tại (từ chối fail-closed HTTP `503 LOCAL_ONLY_CLOUD_VISION_DISABLED` đối với ảnh trong `local-only-scoped`; `.docx` và `.pdf` có lớp văn bản hoạt động bình thường).
   - `RequestContract` (`semantic_program/route.py::verify_and_compile`) giữ vai trò tương thích nội bộ (`COMPATIBILITY_REQUIRED`, `LEGACY_FULLY_RETIRED = NO`).
   - Giới hạn miền tất định đã ghi nhận: `max_depth = 8`, góc nhị diện có hướng tù `(90°, 180°]` từ chối `UNSUPPORTED_OPERATOR`, khối đều tam giác không đều cạnh ở metric nghiêng trả `METRIC_REQUIRES_EUCLIDEAN_CHART`, và câu thiếu điểm rõ tên mặt cắt trụ/nón trên SLM `AxoV9 0.6B` từ chối fail-closed (`UNDERDETERMINED_POINT` / `AMBIGUOUS_REFERENCE`) thay vì đoán đáp số.
6. **Thư Mục / Tệp Lịch Sử Khóa ACL Hệ Thống (`3` dirs + `3` `.pyc` dưới `docs/evaluation/geometry/runs/`):**
   - `hybrid-go-main/verification`, `hybrid-preview-contract-hardening-go-main/verification`, `hybrid-route-d-preview-go-main/verification` (cùng `3` tệp `oracle.cpython-312.pyc` cũ) bị khóa ACL Windows (`WinError 5`); giữ nguyên tuyệt đối không chạy `takeown` hay nới ACL.
