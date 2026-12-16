# OPEN_ISSUES.md — Danh Mục Vấn Đề Kỹ Thuật & Giới Hạn Đang Mở

> Danh sách vấn đề mở thực tế và giới hạn đã xác nhận của AlgoSim (`WT-MAIN` / `main`). Nội dung lịch sử đã đóng từ các giai đoạn phát triển trước được lưu nguyên vẹn trong lịch sử Git; không duy trì nhật ký dồn dài thừa tại đây.

---

## 1. Trạng Thái Đợt Hoàn Thiện Hệ Thống (`construction-integrity-closure-c175`, Candidate `175`)

- **Đã đóng ở Candidate `175` (`a6672a35c` / Fixtures `ce7a6521f` / Freeze `6381ef782`):**
  - Toàn vẹn chuỗi bước dựng & đồ thị phụ thuộc (`graph.py`, `state.py`, `educational_presentation.py`, `presentation_adapter.py`): sửa phân loại chóp lục giác đều `S.ABCDEF`, loại tâm đáy `O` khỏi đỉnh mặt cầu ngoại tiếp, khử lộ độ dài dẫn xuất chưa cho trên `GIVEN`/`INIT`, chuẩn hóa thứ tự đáy → tâm → đường cao → đỉnh (không trùng `ln_S_O`), bổ sung đường cao lăng trụ xiên có độ dài grounded, đồng bộ `perpendicular_witness` nội tiếp tới `base_poly_*`/`plane3`, thêm `_collect_foot_prereqs` cho chân đường cao đáy và chặn gộp nhân quả tại `MEASURE_GOAL`.
  - Hợp nhất trình bày 3D/2D & chú thích có chọn lọc (`display_names.py`, `source_entities.py`, `scene3d-semantic-policy.ts`, `illustration-renderer.ts`): loại bỏ nhãn `«...»`/danh từ ghép thô khỏi tên học sinh (giữ `giao tuyến (P) ∩ (β)` sạch không ngoặc kép máy), thu gọn nút `"Xem giải thích"` xuống `13/165` bước (`given=0`, `constructed=0`, `derived=12`, `auxiliary=1`), xác nhận `0` nhãn máy móc, `0` lỗi đồng bộ 3D/2D và `0/177` lỗi dấu góc vuông trên `22/22` bài mẫu chuẩn.
  - Tổng quát hóa NLU & biên fail-closed (`local_curved_sphere_lowering.py`, `local_geometry_parser.py`, `registry.py`): phục hồi `SERVED` với `answers=None` ở chế độ học sinh cho `FRESH_C172_06`, `FRESH_C173_09`, `FRESH_C173_11`, `C174_SPHERE_SECANT` và bộ paraphrase mới `FRESH_C175_01..07` (`7/7` `SERVED`, `5/5` kiểm soát từ chối sạch).
  - Tái cấu trúc `docs/` an toàn liên kết & chốt trần: lưu trữ `1,417` tệp thừa (`41.67 MiB`) sang `<storage_root>/archive/docs-restructure-c175/`, khôi phục đầy đủ `132` runtime fixture có kiểm SHA-256 (`0` test ID bị mất: `16,857 -> 16,857` pytest, `2,546 -> 2,546` Vitest), hạ ròng từ `3,863` tệp (`150.81 MiB`) xuống `2,575` tệp (`111.14 MiB`, giảm ròng `1,288` tệp / `39.67 MiB`), thiết lập trần `_HYGIENE_MAX_DOCS_FILES=2625` / `_HYGIENE_MAX_DOCS_BYTES=121_782_369` kèm test fault-injection.
  - Vượt qua Gate A (`FULL_PRODUCT_GATE_PASS`: `16,835` pytest passed / `10` skipped / `35` deselected / `13` xfailed, `227` files / `2,546` Vitest, build `5.83 s`, demo `5/5 + 1/1`, crash `6/6`, tổng `3,117.5 s`), Gate B L6 (`211/211` `L1=L4=L6`, `j1=8/8`, `j4=30/30+6/6+2/2`), Gate C PG16 (`22/22`, `237.03 s`), `370/370` + `54/54` non-dev audit, latency `170/170` (`6,351.07 ms`), `check_publication_safety.py --head` (`PASS`, `4258` scanned), `audit_docs_information_architecture.py` (`PASS`), Gate D kiểm tra từng bước Playwright 3D+2D (`22/22` mẫu × `165` bước = `330` PNG, `73` đề live, RBAC `403/200/422`) và duyệt ảnh trực tiếp (`37` ảnh/contact sheet đại diện `356` ảnh chụp).
- **Tồn đọng / Mở ở Candidate `175`:** Gate E Docker Linux `4c/4G` chưa chạy được do pipe Docker Engine không khả dụng trên máy Windows; `6` mẫu thử nghiệm (`mat-cheo-sac`, `the-tich-chop`, `cau-the-tich`, `cau-cat-mat-phang`, `tru-truc-xien`, `non-thiet-dien-truc`) vẫn ghi nhận `HTTP 404` tùy chọn trên metadata client khi mở URL công khai (`targeted_patch_qa.json` ghi nhận `0` errors và `22/22` tiến trình bước đơn điệu `1..M`, `0` `pageerror`s); vài hình nón 2D trước bước hiện mặt nón chỉ hiển thị trục tham chiếu trước khi kín hình (hành vi pre-existing). [Kết quả kiểm chuẩn](evaluation/results.md)

---

## 2. Giới Hạn Nghiên Cứu, Hạ Tầng & Phát Hành Mở (Chờ Điều Kiện Bên Ngoài / Owner)

1. **`INDEPENDENT_H1_VALIDATION = NOT_MEASURED` (`BLOCKED_MISSING_EXTERNAL_H1_CORPUS_AND_PROTOCOL_PRECONDITIONS`):**
   - Bộ `94` mẫu VMMU giữ niêm phong (`opened = 0`); chưa mở `H-1C` bên ngoài trước khi có tập đề độc lập và phê duyệt của Owner. Bảo toàn nguyên vẹn tag `research-candidate-168`.
2. **`CONTINUAL_LEARNING_EFFECTIVENESS_NOT_ESTABLISHED` (`AXO_VACL_MODE = "off"`):**
   - `Rel98` và `v5_shipped` giữ nguyên; chưa có dữ liệu lớp học thực tế để bật học trực tuyến; `3` template C21 đã cập nhật tương thích `tree_hash = 87c0fca8712d8c4e` trong `docs/evaluation/geometry/runs/hybrid-master-backend-replacement/` (giữ `PENDING_OWNER_DECISION` / `paid_project_confirmed = false`).
3. **`PRODUCTION_DEPLOYMENT_VERIFIED = NO` (`BACKEND_DEPLOYMENT_PENDING = true`):**
   - Đã kiểm chứng frontend Vercel (`https://hoclieu.tech`), chưa triển khai backend VPS, PostgreSQL 16 managed, Nginx/TLS hay đẩy nhánh `main` lên remote.
4. **Docker Linux `4c/4G` Gate E (Docker Engine Pipe Unavailable):**
   - `docker info` trả `failed to connect to the docker API at npipe:////./pipe/dockerDesktopLinuxEngine` trên máy Windows cục bộ. Không được nâng quyền trái phép; Gate E của C174 chưa thể thực thi cục bộ.
5. **Biên Năng Lực Toán Học & NLU Đã Khai Báo (`TEXT_ONLY_LOCAL_MODEL1`):**
   - Nhận dạng ảnh OCR phát triển độc lập ngoài phạm vi hiện tại (từ chối fail-closed HTTP `503 LOCAL_ONLY_CLOUD_VISION_DISABLED` đối với ảnh trong `local-only-scoped`; `.docx` và `.pdf` có lớp văn bản hoạt động bình thường).
   - `RequestContract` (`semantic_program/route.py::verify_and_compile`) giữ vai trò tương thích nội bộ (`COMPATIBILITY_REQUIRED`, `LEGACY_FULLY_RETIRED = NO`).
   - Giới hạn miền tất định đã ghi nhận: `max_depth = 8`, góc nhị diện có hướng tù `(90°, 180°]` từ chối fail-closed `UNSUPPORTED_CAPABILITY` (`_kiem_nhi_dien_khong_tu`), một số bài tứ diện/cầu/nón/Oxyz ngoài cấu hình hoặc thiếu kích thước bắt buộc từ chối fail-closed có kiểm soát (`FRESH_C172_05`, `C174_CONE_AXIAL`, `C174_OXYZ_LINE_PLANE`, `FRESH_C175_08..12`) thay vì đoán đáp số.
6. **Thư Mục / Tệp Lịch Sử Khóa ACL Hệ Thống (`17` dirs + `4` `.pyc` + `fixtures-hybrid-preview-v174`):**
   - Các thư mục/tệp lịch sử khóa ACL Windows (`WinError 5`) dưới `docs/evaluation/geometry/runs/` (`17` thư mục rỗng và `4` `.pyc` cũ trong allowlist `audit_docs_information_architecture.py`, cùng thư mục di sản `fixtures-hybrid-preview-v174` đã sao lưu sang `<storage_root>/archive/docs-restructure-c175/`) được giữ nguyên, tuyệt đối không chạy `takeown` hay nới ACL.
