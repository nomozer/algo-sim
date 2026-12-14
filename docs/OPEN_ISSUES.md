# OPEN_ISSUES.md — Danh Mục Vấn Đề Kỹ Thuật & Giới Hạn Đang Mở

> Danh sách vấn đề mở thực tế và giới hạn đã xác nhận của AlgoSim (`WT-MAIN` / `main`). Nội dung lịch sử đã đóng từ các giai đoạn phát triển trước được lưu nguyên vẹn trong lịch sử Git; không duy trì nhật ký dồn dài thừa tại đây.

---

## 1. Trạng Thái Đợt Hoàn Thiện Hệ Thống (`system-finalization`, Candidate `170`)

- **Đã đóng ở Candidate `170` (`3241b9628` / `172a35e8a`):**
  - Thống nhất hợp đồng trình bày ngữ nghĩa `Scene3D` ↔ `2D Illustration` (`CACHE_VERSION = "170"`), bao gồm biến đổi toạ độ khung `scene3d-chart.ts::veKhongGian` cho `base_right_angles`, `equal_segment_marks` và `plane_directions`, xuất `41` fixture `fixtures-hybrid-preview-v170`, và gỡ phụ thuộc ngược trong `presentation_adapter.py`.
  - Hợp nhất cây tài liệu sống dưới `docs/` (`36,385` tệp / `4.51 GiB` ở `ddf319c79` → gọn còn cấu trúc chức năng hiện hành với kiểm tra `audit_docs_information_architecture.py` và `graphify-out/`).
  - Vượt qua Full Gate A (`FULL_PRODUCT_GATE_PASS`), L6 (`211/211`), PG16 (`22/22`), `370/370` + `54/54` non-dev audit, và nghiệm thu trực quan + toán học live (`16/16` cảnh live, `22/22` bài mẫu, `UNSEEN_01..06`).

---

## 2. Giới Hạn Nghiên Cứu, Hạ Tầng & Phát Hành Mở (Chờ Điều Kiện Bên Ngoài / Owner)

1. **`INDEPENDENT_H1_VALIDATION = NOT_MEASURED` (`BLOCKED_MISSING_EXTERNAL_H1_CORPUS_AND_PROTOCOL_PRECONDITIONS`):**
   - Bộ `94` mẫu VMMU giữ niêm phong (`opened = 0`); chưa mở `H-1C` bên ngoài trước khi có tập đề độc lập và phê duyệt của Owner. Bảo toàn nguyên vẹn tag `research-candidate-168`.
2. **`CONTINUAL_LEARNING_EFFECTIVENESS_NOT_ESTABLISHED` (`AXO_VACL_MODE = "off"`):**
   - `Rel98` và `v5_shipped` giữ nguyên; chưa có dữ liệu lớp học thực tế để bật học trực tuyến; giữ nguyên `3` template C21 ở trạng thái `PENDING_OWNER_DECISION` / `paid_project_confirmed = false`.
3. **`PRODUCTION_DEPLOYMENT_VERIFIED = NO` (`BACKEND_DEPLOYMENT_PENDING = true`):**
   - Đã kiểm chứng frontend Vercel (`https://hoclieu.tech`), chưa triển khai backend VPS, PostgreSQL 16 managed, Nginx/TLS hay đẩy nhánh `main` lên remote.
4. **Docker Linux `4c/4G` Gate E (`com.docker.service` Stopped):**
   - Trên máy Windows cục bộ dịch vụ `com.docker.service` đang tắt (cần quyền Administrator để khởi chạy Docker Desktop); giữ trạng thái trung thực trong báo cáo kiểm chuẩn cho tới khi Docker khả dụng.
5. **Biên Năng Lực Toán Học & NLU Đã Khai Báo (`TEXT_ONLY_LOCAL_MODEL1`):**
   - Nhận dạng ảnh OCR phát triển độc lập ngoài phạm vi hiện tại (từ chối fail-closed HTTP `503 LOCAL_ONLY_CLOUD_VISION_DISABLED` đối với ảnh trong `local-only-scoped`; `.docx` và `.pdf` có lớp văn bản hoạt động bình thường).
   - `RequestContract` (`semantic_program/route.py::verify_and_compile`) giữ vai trò tương thích nội bộ (`COMPATIBILITY_REQUIRED`, `LEGACY_FULLY_RETIRED = NO`).
   - Giới hạn miền tất định đã ghi nhận: `max_depth = 8`, góc nhị diện có hướng tù `(90°, 180°]` từ chối `UNSUPPORTED_OPERATOR`, và câu OOD tự do trên SLM `AxoV9 0.6B` từ chối fail-closed thay vì đoán đáp số.
6. **Thư Mục Rỗng Khóa ACL Hệ Thống (`3` dirs dưới `docs/evaluation/geometry/runs/`):**
   - `hybrid-go-main/verification`, `hybrid-preview-contract-hardening-go-main/verification`, `hybrid-route-d-preview-go-main/verification` là thư mục trống bị khóa ACL Windows; giữ nguyên tuyệt đối không chạy `takeown` hay nới ACL.
