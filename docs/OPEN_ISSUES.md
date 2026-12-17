# OPEN_ISSUES.md — Danh Mục Vấn Đề Kỹ Thuật & Giới Hạn Đang Mở

> Danh sách vấn đề mở thực tế và giới hạn đã xác nhận của AlgoSim (`WT-MAIN` / `main`). Nội dung lịch sử đã đóng từ các giai đoạn phát triển trước được lưu nguyên vẹn trong lịch sử Git; không duy trì nhật ký dồn dài thừa tại đây.

---

## 1. Trạng Thái Đợt Toàn Vẹn Hệ Thống (`system-integrity-consolidation-c177`, Candidate `177`)

- **Đã đóng ở Candidate `177` (Freeze `db8a9d873`, Product `ab71b942d`, `CACHE_VERSION = 180`; bằng chứng `<storage_root>/evidence/system-integrity-consolidation-c177/CHECKPOINT.md`):**
  - **W4** đường tròn lớn dùng đối vectơ (`rad_vec × axis`; `axis_normal` qua `chart.covector`) + bất biến runtime `circle3_membership_issues` (fatal). **D4** tiêu đề đáy chỉ nêu dữ kiện đề cho, không lộ kích thước khung. **L1** đường cao/cấu trúc khối không bị retire bởi mục tiêu sau. **D1** lời bước chỉ nêu đoạn đã vẽ (`_ensure_segments`). **W1–W3** mọi chân vuông góc có `perpendicular_witness` chính xác (`plane_spanning_triple`, chứng chỉ theo vectơ chỉ phương). **D3** điểm/đoạn đã có được dùng lại, không dựng lại.
  - Màu "đường được xét" chỉ từ bước vai trò xuất hiện (`isStudiedSpatialLineOrSegment(…, visibleAtStep)`); `LA_21` một thông báo sân khấu, camera tránh `#stage-notes`; nút giải thích chỉ ở bước có lập luận (bỏ tiên đề liên thuộc, bằng chứng chỉ trong bước của nó); trục Δ và mặt trung trực có dấu `⊥`; điểm giao ngoài tam giác mặt cắt có đường dẫn đồng phẳng; mặt phẳng không đặt tên theo ba điểm thẳng hàng; thể tích lăng trụ xiên phục vụ bằng dựng động (không còn fallback tĩnh); lời bước không nêu điểm chưa vẽ (lục giác đều).
  - Ký hiệu `⊥`: một dấu cho mỗi (chân, quan hệ) qua một bộ chọn `chonDauChungNhan` (dựng + vá từng khung); cạnh tự do xoay theo góc nhìn (`xoayCanhTuDo`, không gọi máy chủ) — `HO_09` hết đoạn thừa qua O, `HO_01`/`DEV_14`/khối lập phương hết dấu đôi (`180 → 0` khung trên `88` trace live).
  - Cổng xoay `scene3d-orbit-gate.mjs` chết im lặng từ 2026-12-09 (bản dựng thiếu `VITE_ENABLE_TEST_HOOKS`) — sửa, dừng to `DIST_KHONG_CO_MOC_DO`; hai ghim `oracle_source` cũ được ghim lại. Đầu vào script đọc từ thư mục đầu ra: `resolve_script_input` (fixture đóng băng trước) cho `17` hằng số ở `15` script; tên run đầu ra khôi phục ở `16` script; guard `test_repository_structure_guards.py`.
- **Mở — năng lực đọc đề (đổi bề mặt trích xuất ⇒ đo lại):**
  - `FRESH_C177_DEV_03`: thứ tự mục tiêu ghép trong văn phạm cong của Source Gate ⇒ từ chối trên ca phục vụ được.
  - `FRESH_C177_DEV_08`, `FRESH_C177_HO_07`, `FRESH_C176_DEV_13`: mặt phẳng cho bằng khoảng cách tới tâm cầu / bán kính thiết diện ⇒ `NOT_ASKED_IN_SOURCE` / `OUT_OF_SCOPE`.
  - `FRESH_C173_03`: "số đo" trong "Tính số đo góc nhị diện" bị chính sách đơn vị hiểu là yêu cầu đơn vị ⇒ dựng động `SKIPPED`, phục vụ tĩnh.
- **Mở — hiển thị:** khoảng trống nhân chứng khi cách phụ dùng lại cạnh đề (`C174_PRISM_SKEW` / `FRESH_C175_07` cách 2); đổi nhãn khi chuyển cách (`FRESH_C173_12`, `FRESH_C175_04`); bài mẫu vẫn sinh bằng builder `semantic_program` cũ (`build_advanced_geometry_samples.py`): chính sách vẽ dùng chung nhưng chuỗi bước thì không (lời cũ "(5 đỉnh, 5 mặt)", "Dựng BD." lặp).
- **Mở — kho & cổng:** `12` script trình duyệt khác đọc `__ALGO_SIM_STORE__` vẫn cần bản dựng `VITE_ENABLE_TEST_HOOKS=1` (chưa sửa từng cái); script nghiên cứu có đầu vào đã bị xoá ở đợt dọn trước không chạy được tại HEAD (holdout nghiên cứu — chờ Owner, không khôi phục); độ trễ planner/adapter tăng (`total_wall 6,386 → 7,901 ms`, p95 planner `72 → 86 ms`) do thêm chứng chỉ và bước — đáp số không đổi; Gate E Docker Linux `4c/4G` vẫn BLOCKED (daemon không chạy).

---

## 2. Giới Hạn Nghiên Cứu, Hạ Tầng & Phát Hành Mở (Chờ Điều Kiện Bên Ngoài / Owner)

1. **`INDEPENDENT_H1_VALIDATION = NOT_MEASURED` (`BLOCKED_MISSING_EXTERNAL_H1_CORPUS_AND_PROTOCOL_PRECONDITIONS`):**
   - Bộ `94` mẫu VMMU giữ niêm phong (`opened = 0`); chưa mở `H-1C` bên ngoài trước khi có tập đề độc lập và phê duyệt của Owner. Bảo toàn nguyên vẹn tag `research-candidate-168`.
2. **`CONTINUAL_LEARNING_EFFECTIVENESS_NOT_ESTABLISHED` (`AXO_VACL_MODE = "off"`):**
   - `Rel98` và `v5_shipped` giữ nguyên; chưa có dữ liệu lớp học thực tế để bật học trực tuyến; `3` template C21 đã cập nhật tương thích `tree_hash = f35e00d7ffb23e71` (Candidate `177`) trong `tests/fixtures/geometry/runs/hybrid-master-backend-replacement/` (giữ `PENDING_OWNER_DECISION` / `paid_project_confirmed = false`).
3. **`PRODUCTION_DEPLOYMENT_VERIFIED = NO` (`BACKEND_DEPLOYMENT_PENDING = true`):**
   - Đã kiểm chứng frontend Vercel (`https://hoclieu.tech`), chưa triển khai backend VPS, PostgreSQL 16 managed, Nginx/TLS hay đẩy nhánh `main` lên remote.
4. **Docker Linux `4c/4G` Gate E (Docker Engine Pipe Unavailable):**
   - `docker info` trả `failed to connect to the docker API at npipe:////./pipe/dockerDesktopLinuxEngine` trên máy Windows cục bộ. Không được nâng quyền trái phép; Gate E của Candidate `177` (như C174–C176) chưa thể thực thi cục bộ.
5. **Biên Năng Lực Toán Học & NLU Đã Khai Báo (`TEXT_ONLY_LOCAL_MODEL1`):**
   - Nhận dạng ảnh OCR phát triển độc lập ngoài phạm vi hiện tại (từ chối fail-closed HTTP `503 LOCAL_ONLY_CLOUD_VISION_DISABLED` đối với ảnh trong `local-only-scoped`; `.docx` và `.pdf` có lớp văn bản hoạt động bình thường).
   - `RequestContract` (`semantic_program/route.py::verify_and_compile`) giữ vai trò tương thích nội bộ (`COMPATIBILITY_REQUIRED`, `LEGACY_FULLY_RETIRED = NO`).
   - Giới hạn miền tất định đã ghi nhận: `max_depth = 8`, góc nhị diện có hướng tù `(90°, 180°]` từ chối fail-closed `UNSUPPORTED_CAPABILITY` (`_kiem_nhi_dien_khong_tu`), một số bài tứ diện/cầu/nón/Oxyz ngoài cấu hình hoặc thiếu kích thước bắt buộc từ chối fail-closed có kiểm soát (`FRESH_C172_05`, `C174_CONE_AXIAL`, `C174_OXYZ_LINE_PLANE`, `FRESH_C175_08..12`) thay vì đoán đáp số.
6. **Thư Mục / Tệp Lịch Sử Khóa ACL Hệ Thống (`17` dirs + `4` `.pyc` + `fixtures-hybrid-preview-v174`):**
   - Các thư mục/tệp lịch sử khóa ACL Windows (`WinError 5`) dưới `docs/evaluation/geometry/runs/` (`17` thư mục rỗng và `4` `.pyc` cũ trong allowlist `audit_docs_information_architecture.py`, cùng thư mục di sản `fixtures-hybrid-preview-v174` đã sao lưu sang `<storage_root>/archive/docs-restructure-c175/`) được giữ nguyên, tuyệt đối không chạy `takeown` hay nới ACL.
