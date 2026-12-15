# OPEN_ISSUES.md — Danh Mục Vấn Đề Kỹ Thuật & Giới Hạn Đang Mở

> Danh sách vấn đề mở thực tế và giới hạn đã xác nhận của AlgoSim (`WT-MAIN` / `main`). Nội dung lịch sử đã đóng từ các giai đoạn phát triển trước được lưu nguyên vẹn trong lịch sử Git; không duy trì nhật ký dồn dài thừa tại đây.

---

## 1. Trạng Thái Đợt Hoàn Thiện Hệ Thống (`construction-quality-closure-c174`, Candidate `174`)

- **Đã đóng ở Candidate `174` (`d3a067465` / Freeze `8922d89a1`):**
  - Hợp nhất trình bày 3D/2D & kiểm soát hiển thị học sinh (`SimulationWorkspace.tsx`, `scene3d-semantic-policy.ts`, `illustration-renderer.ts`, `response_projection.py`, `construction_continuity.py`), đồng bộ 11 mục công khai trong `backend/app/library/catalog.py` khớp 1:1 với `sample-catalog-meta.ts` (`goc-nhi-dien-hai-mat-phang` `step_count=8`).
  - Khắc phục nguyên nhân gốc diễn đạt tiếng Việt trong `registry.py` và `local_geometry_parser.py` (`mọi cạnh đều bằng` / `tất cả các cạnh [đều] bằng`, `ngoại tiếp/nội tiếp của`, `Xác định tâm <P> của đáy <BASE>`) giúp `FRESH_C173_12`, `C174_PYRAMID_CENTER_HEIGHT` và đề paraphrase mới `SERVED`; bổ sung chốt fail-closed `_kiem_nhi_dien_khong_tu` trong `engine.py` từ chối nhị diện tù `(90°, 180°]` bằng `UNSUPPORTED_CAPABILITY`.
  - Dọn `264` tệp không có caller (`144.27 MiB`) + `65` thư mục rỗng dưới `docs/` (`0` test ID bị mất, `16,833 -> 16,833`), bổ sung chốt `audit_docs_hygiene`, làm mới Graphify (`graphify-out/`).
  - Vượt qua Gate A (`FULL_PRODUCT_GATE_PASS`: `16,811` pytest, `227` files / `2,545` Vitest, build `4.85 s`, demo `5/5 + 1/1`, crash `6/6`, tổng `3,401.6 s`), Gate B L6 (`211/211` `L1=L2=L4=L6`, `29/29` policy tests), Gate C PG16 (`22/22`), `370/370` + `54/54` non-dev audit, latency `170/170` (`6,218.68 ms`), Gate D live Playwright (`22/22` bài mẫu 3D+2D, `26` LA, `12` `FRESH_C172`, `14` `FRESH_C173`, `9` `FRESH_C174`, `2/2` paraphrase mới, RBAC `403/200/422`) và kiểm tra PNG trực tiếp (`read_file`).
- **Tồn đọng / Mở ở Candidate `174`:** Gate E Docker Linux `4c/4G` chưa chạy được do pipe Docker Engine không khả dụng trên máy Windows; `9` mẫu `internal_fixture` ghi nhận HTTP `404` tùy chọn trên metadata client khi mở URL công khai (nhưng không lỗi render `3D+2D`); mục tiêu paraphrase `G.HIJ` bước 9–10 vẫn còn chuỗi mô tả mặt phẳng ghép dài (không sai hình học/không lộ đáp số). [Kết quả kiểm chuẩn](evaluation/results.md)

---

## 2. Giới Hạn Nghiên Cứu, Hạ Tầng & Phát Hành Mở (Chờ Điều Kiện Bên Ngoài / Owner)

1. **`INDEPENDENT_H1_VALIDATION = NOT_MEASURED` (`BLOCKED_MISSING_EXTERNAL_H1_CORPUS_AND_PROTOCOL_PRECONDITIONS`):**
   - Bộ `94` mẫu VMMU giữ niêm phong (`opened = 0`); chưa mở `H-1C` bên ngoài trước khi có tập đề độc lập và phê duyệt của Owner. Bảo toàn nguyên vẹn tag `research-candidate-168`.
2. **`CONTINUAL_LEARNING_EFFECTIVENESS_NOT_ESTABLISHED` (`AXO_VACL_MODE = "off"`):**
   - `Rel98` và `v5_shipped` giữ nguyên; chưa có dữ liệu lớp học thực tế để bật học trực tuyến; giữ nguyên `3` template C21 đã cập nhật ngoài Git ở `<storage_root>/evidence/construction-quality-closure-c174/template-refresh-c174-v2/` (`PENDING_OWNER_DECISION` / `paid_project_confirmed = false`).
3. **`PRODUCTION_DEPLOYMENT_VERIFIED = NO` (`BACKEND_DEPLOYMENT_PENDING = true`):**
   - Đã kiểm chứng frontend Vercel (`https://hoclieu.tech`), chưa triển khai backend VPS, PostgreSQL 16 managed, Nginx/TLS hay đẩy nhánh `main` lên remote.
4. **Docker Linux `4c/4G` Gate E (Docker Engine Pipe Unavailable):**
   - `docker info` trả `failed to connect to the docker API at npipe:////./pipe/dockerDesktopLinuxEngine` trên máy Windows cục bộ. Không được nâng quyền trái phép; Gate E của C174 chưa thể thực thi cục bộ.
5. **Biên Năng Lực Toán Học & NLU Đã Khai Báo (`TEXT_ONLY_LOCAL_MODEL1`):**
   - Nhận dạng ảnh OCR phát triển độc lập ngoài phạm vi hiện tại (từ chối fail-closed HTTP `503 LOCAL_ONLY_CLOUD_VISION_DISABLED` đối với ảnh trong `local-only-scoped`; `.docx` và `.pdf` có lớp văn bản hoạt động bình thường).
   - `RequestContract` (`semantic_program/route.py::verify_and_compile`) giữ vai trò tương thích nội bộ (`COMPATIBILITY_REQUIRED`, `LEGACY_FULLY_RETIRED = NO`).
   - Giới hạn miền tất định đã ghi nhận: `max_depth = 8`, góc nhị diện có hướng tù `(90°, 180°]` từ chối fail-closed `UNSUPPORTED_CAPABILITY` (`_kiem_nhi_dien_khong_tu`), khối tứ diện đều chưa hạ Euclid ở một số đường dẫn (`FRESH_C172_05` trả `METRIC_REQUIRES_EUCLIDEAN_CHART`), một số bài nón/cầu/Oxyz không nằm trong phạm vi rút gọn (`C174_CONE_AXIAL` `BRIDGE_UNSUPPORTED_CURVED`, `C174_SPHERE_SECANT` `OUT_OF_SCOPE`, `C174_OXYZ_LINE_PLANE` `status=unsupported`), và câu thiếu điểm rõ tên mặt cắt trụ/nón trên SLM `AxoV9 0.6B` từ chối fail-closed (`UNDERDETERMINED_POINT` / `AMBIGUOUS_REFERENCE`) thay vì đoán đáp số.
6. **Thư Mục / Tệp Lịch Sử Khóa ACL Hệ Thống (`14` dirs + `4` `.pyc` trong allowlist `audit_docs_hygiene`):**
   - Các thư mục/tệp lịch sử khóa ACL Windows (`WinError 5`) dưới `docs/evaluation/geometry/runs/` (như `hybrid-go-main/verification`, `hybrid-preview-contract-hardening-go-main/verification`, `hybrid-route-d-preview-go-main/verification` và `4` tệp `.pyc` cũ) được giữ nguyên theo allowlist trong `audit_docs_information_architecture.py`, tuyệt đối không chạy `takeown` hay nới ACL.
