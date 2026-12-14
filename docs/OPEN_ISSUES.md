# OPEN_ISSUES.md — Danh Mục Vấn Đề Kỹ Thuật & Giới Hạn Đang Mở

> Danh sách vấn đề mở thực tế và giới hạn đã xác nhận của AlgoSim (`WT-MAIN` / `main`). Nội dung lịch sử đã đóng từ các giai đoạn phát triển trước được lưu nguyên vẹn trong lịch sử Git; không duy trì nhật ký dồn dài thừa tại đây.

---

## 1. Trạng Thái Đợt Hoàn Thiện Hệ Thống (`final-quality-acceptance`, Candidate `172`)

- **Đã đóng ở Candidate `172` (`0e7aa5ce3` / `014616191`):**
  - Giải quyết tận gốc `6` nhóm nguyên nhân hệ thống (`1A`–`1F`): chọn cặp tia nhị diện đồng chiếu Exact Kernel thay `dih_tip_*`, nhãn đa giác đáy `4+` đỉnh `(ABCD)` và tâm đường tròn ngoại tiếp đường chéo đáy hình chữ nhật, nguồn gốc tâm đáy `O` và phụ đề tái sử dụng hình chiếu, bảo toàn `AUXILIARY_PLANE` trên mặt khối, dấu vuông góc kép `common_perpendicular` + kẹp tia mang cạnh, và ổn định `sphereFormationProgress` khi nhảy nhiều bước tới bước cuối (xuất `41` fixture `fixtures-hybrid-preview-v172`).
  - Hợp nhất tài liệu sống kiến trúc vào [`architecture/overview.md`](architecture/overview.md) và dọn an toàn `2,555` tệp lịch sử dư thừa (`342.3 MiB` giảm trên `docs/`) không chạm `test_inv_18`, `fi13`, `research-candidate-168` hay `0` junction.
  - Vượt qua Gate A (`FULL_PRODUCT_GATE_PASS`: `16,790` pytest, `227` files / `2,537` Vitest), Gate B L6 (`211/211` + `14`), Gate C PG16 (`22/22`), `370/370` + `54/54` non-dev audit, latency `170/170` (`6,386.2 ms`), live acceptance (`20/20` + `LA_21` + `5/5`, `22/22` bài mẫu `emptySub=0`, `6/10` + `2/2` `FRESH_C172_*` phục vụ/từ chối sạch `0` sai, `27/27` `verify_live_math_c172.py`) và kiểm tra trực quan PNG trung gian + cuối.
  - Kế thừa nguyên vẹn các sửa lỗi đã đóng từ Candidate `171` (`26d3850ed` / `d3d0ed6d8`) và Candidate `170` (`3241b9628` / `172a35e8a`).

---

## 2. Giới Hạn Nghiên Cứu, Hạ Tầng & Phát Hành Mở (Chờ Điều Kiện Bên Ngoài / Owner)

1. **`INDEPENDENT_H1_VALIDATION = NOT_MEASURED` (`BLOCKED_MISSING_EXTERNAL_H1_CORPUS_AND_PROTOCOL_PRECONDITIONS`):**
   - Bộ `94` mẫu VMMU giữ niêm phong (`opened = 0`); chưa mở `H-1C` bên ngoài trước khi có tập đề độc lập và phê duyệt của Owner. Bảo toàn nguyên vẹn tag `research-candidate-168`.
2. **`CONTINUAL_LEARNING_EFFECTIVENESS_NOT_ESTABLISHED` (`AXO_VACL_MODE = "off"`):**
   - `Rel98` và `v5_shipped` giữ nguyên; chưa có dữ liệu lớp học thực tế để bật học trực tuyến; giữ nguyên `3` template C21 ở `refresh_c172/` (`PENDING_OWNER_DECISION` / `paid_project_confirmed = false`).
3. **`PRODUCTION_DEPLOYMENT_VERIFIED = NO` (`BACKEND_DEPLOYMENT_PENDING = true`):**
   - Đã kiểm chứng frontend Vercel (`https://hoclieu.tech`), chưa triển khai backend VPS, PostgreSQL 16 managed, Nginx/TLS hay đẩy nhánh `main` lên remote.
4. **Docker Linux `4c/4G` Gate E (`com.docker.service` Stopped):**
   - Trên máy Windows cục bộ dịch vụ `com.docker.service` đang tắt (cần quyền Administrator để khởi chạy Docker Desktop); giữ trạng thái trung thực trong báo cáo kiểm chuẩn cho tới khi Docker khả dụng.
5. **Biên Năng Lực Toán Học & NLU Đã Khai Báo (`TEXT_ONLY_LOCAL_MODEL1`):**
   - Nhận dạng ảnh OCR phát triển độc lập ngoài phạm vi hiện tại (từ chối fail-closed HTTP `503 LOCAL_ONLY_CLOUD_VISION_DISABLED` đối với ảnh trong `local-only-scoped`; `.docx` và `.pdf` có lớp văn bản hoạt động bình thường).
   - `RequestContract` (`semantic_program/route.py::verify_and_compile`) giữ vai trò tương thích nội bộ (`COMPATIBILITY_REQUIRED`, `LEGACY_FULLY_RETIRED = NO`).
   - Giới hạn miền tất định đã ghi nhận: `max_depth = 8`, góc nhị diện có hướng tù `(90°, 180°]` từ chối `UNSUPPORTED_OPERATOR`, khối đều tam giác không đều cạnh ở metric nghiêng trả `METRIC_REQUIRES_EUCLIDEAN_CHART`, và câu thiếu điểm rõ tên mặt cắt trụ/nón trên SLM `AxoV9 0.6B` từ chối fail-closed (`UNDERDETERMINED_POINT` / `AMBIGUOUS_REFERENCE`) thay vì đoán đáp số.
6. **Thư Mục / Tệp Lịch Sử Khóa ACL Hệ Thống (`3` dirs + `3` `.pyc` dưới `docs/evaluation/geometry/runs/`):**
   - `hybrid-go-main/verification`, `hybrid-preview-contract-hardening-go-main/verification`, `hybrid-route-d-preview-go-main/verification` (cùng `3` tệp `oracle.cpython-312.pyc` cũ) bị khóa ACL Windows (`WinError 5`); giữ nguyên tuyệt đối không chạy `takeown` hay nới ACL.
