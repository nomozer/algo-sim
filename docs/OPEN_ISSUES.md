# OPEN_ISSUES.md — Danh Mục Vấn Đề Kỹ Thuật & Giới Hạn Đang Mở

> Danh sách vấn đề mở thực tế và giới hạn đã xác nhận của AlgoSim (`WT-MAIN` / `main`). Nội dung lịch sử đã đóng từ các giai đoạn phát triển trước được lưu nguyên vẹn trong lịch sử Git; không duy trì nhật ký dồn dài thừa tại đây.

---

## 1. Trạng Thái Đợt Hoàn Thiện Hệ Thống (`live-construction-integrity-c176`, Candidate `176`)

- **Đã đóng ở Candidate `176` (Product `15933b8bc` / Freeze `209ae2f35`, `CACHE_VERSION = 176`):**
  - Chân nhân chứng vuông góc chỉ tựa trên đoạn đã dựng ở bước trước (`quantity_annotations._gan_chung_chi_vuong_goc_hinh_chieu`); tia góc nhị diện dừng ở điểm có tên gần nhất; tiêu đề bước ghi rõ góc được dựng (`angleConstructionQuantitiesAt`); highlight bước không trỏ vào `superseded_math_helper` chưa vẽ.
  - Ba lỗi hiển thị phát hiện khi duyệt từng bước lượt live (frontend, `15933b8bc`, test nền đỏ): **R1** bước "Dựng đường thẳng …" không còn ẩn chính đường chỉ-để-đo của nó (`measurementOnlyLinesAt`); **V1** cạnh đề cho dùng lại làm nhân chứng không tô màu nhân chứng trước `min_step` (`isPerpendicularWitnessRoleGated`); **S1** đường tròn lớn của bước dựng nền mặt cầu không bị coi là thiết diện nên bán kính tham chiếu còn hiện ở bước nêu tên nó.
  - Tách phụ thuộc `docs/`: `132` fixture runtime ở `tests/fixtures/geometry/`, đầu ra script ra `<storage_root>/evidence/script-runs/`, đầu vào đăng ký trước (manifest L6, công cụ wave-2) khôi phục byte-exact (`efe5b8e3b`).
- **Mở ở Candidate `176` — lỗi nội dung backend phục vụ (sửa cần bump `CACHE_VERSION` ⇒ Candidate `177`, ngoài phạm vi C176; bằng chứng `<storage_root>/evidence/live-construction-integrity-c176/visual-review/final_sheet_review.md`):**
  - **W4 — đường tròn lớn mặt cầu ngoại tiếp lệch bán kính dưới metric không đồng nhất:** `educational_presentation.py::compute_sphere_great_circle_normal` (cũng dùng ở `presentation_adapter.py`) trả vectơ G-trực giao trong khi hợp đồng Scene3D coi `normal` là **đối vectơ** mặt phẳng (`metric.plane_covector`, `scene3d-chart.ts` ánh xạ bằng T⁻ᵀ). Quét chính xác: `15/27` đường tròn lớn sai (mọi cầu ngoại tiếp có Gram ≠ I: `FRESH_C172_04`, `FRESH_C173_04`, `FRESH_C176_DEV_10`, `FRESH_C176_HO_08`, `LA_07`, mỗi bài `3` cách); điểm đầu bán kính lệch mặt phẳng đường tròn tới `1.88` đơn vị hiển thị.
  - **D4 — lộ kích thước khung dựng ở bài thiếu dữ kiện:** `LA_21_NEG_MISSING_DIM` (đề không cho cạnh) hiện "Dựng hình vuông ABCD cạnh 5." (`_format_base_given_phrase` lấy độ dài khung khi đề không có số). Có từ C175.
  - **L1 — đường cao bị retire giữa bài nhiều mục tiêu:** bài cầu nội tiếp + thể tích (`LA_17`–`LA_20`): `seg_S_O` nhận `hide_after_step 2` (`retired_after_goal_group`), nhãn "SO = …" còn lại mồ côi. Có từ C175.
  - **D1 — lời bước nêu đường chéo chưa vẽ:** tâm đáy "giao điểm hai đường chéo"/"trung điểm O của đường chéo UW" khi các đường chéo không có trong cảnh (`_describe_interior_base_foot`, `presentation_adapter.py`; `13` bài).
  - **W1/W2/W3 — thiếu dấu `⊥` do thiếu `perpendicular_witness`:** chứng chỉ dùng ba điểm thẳng hàng `in_pl_ids[:3]` (`FRESH_C173_02`, `DEV_01`, `DEV_15`); đoạn khoảng cách tâm cầu tới mặt phẳng cắt (`FRESH_C173_11`, `C174_SPHERE_SECANT`, `FRESH_C175_02`); đoạn `auxiliary_perpendicular_witness` (`DEV_08`, `LA_12`, `LA_16`).
  - **D3:** `DEV_15` dựng lại trung điểm đã có (J ≡ I), chip "I ≡ J" vẽ hai lần (ca duy nhất trong kho).
- **Mở — hiển thị/frontend & câu hỏi Owner:** dòng cuối banner thông báo `LA_21` bị cắt; màu "đường được xét" chưa gác theo bước (cobalt từ bước đầu: `C174_LINE_PLANE_ANGLE`, `LA_02`, `LA_06`, `LA_13`, `LA_14`, mẫu khoảng cách/đường chéo nhau); khoảng trống nhân chứng khi cách phụ dùng lại cạnh đề (`C174_PRISM_SKEW`/`FRESH_C175_07` cách 2); đường cao lăng trụ xiên thiếu `⊥` ở chân (`FRESH_C173_08`, `DEV_06`); đổi nhãn khi chuyển cách (`FRESH_C173_12`, `FRESH_C175_04`); "số đo" trong "Tính số đo góc nhị diện" bị hiểu là yêu cầu đơn vị (dựng động `SKIPPED`).
- **Mở — kho đánh giá:** khoảng `10` script ngoài cổng (đã chuyển hướng đầu ra) vẫn đọc đầu vào đăng ký trước qua hằng số suy từ `RUN_DIR` (`docs-decoupling/redirected_script_input_reads_scan.txt`); không cổng nào dùng, nhiều script chạm holdout ⇒ chờ Owner. Gate E Docker Linux `4c/4G` vẫn BLOCKED (pipe Docker Engine không khả dụng).

---

## 2. Giới Hạn Nghiên Cứu, Hạ Tầng & Phát Hành Mở (Chờ Điều Kiện Bên Ngoài / Owner)

1. **`INDEPENDENT_H1_VALIDATION = NOT_MEASURED` (`BLOCKED_MISSING_EXTERNAL_H1_CORPUS_AND_PROTOCOL_PRECONDITIONS`):**
   - Bộ `94` mẫu VMMU giữ niêm phong (`opened = 0`); chưa mở `H-1C` bên ngoài trước khi có tập đề độc lập và phê duyệt của Owner. Bảo toàn nguyên vẹn tag `research-candidate-168`.
2. **`CONTINUAL_LEARNING_EFFECTIVENESS_NOT_ESTABLISHED` (`AXO_VACL_MODE = "off"`):**
   - `Rel98` và `v5_shipped` giữ nguyên; chưa có dữ liệu lớp học thực tế để bật học trực tuyến; `3` template C21 đã cập nhật tương thích `tree_hash = f77d2c6b082af7b0` (Candidate `176`) trong `tests/fixtures/geometry/runs/hybrid-master-backend-replacement/` (giữ `PENDING_OWNER_DECISION` / `paid_project_confirmed = false`).
3. **`PRODUCTION_DEPLOYMENT_VERIFIED = NO` (`BACKEND_DEPLOYMENT_PENDING = true`):**
   - Đã kiểm chứng frontend Vercel (`https://hoclieu.tech`), chưa triển khai backend VPS, PostgreSQL 16 managed, Nginx/TLS hay đẩy nhánh `main` lên remote.
4. **Docker Linux `4c/4G` Gate E (Docker Engine Pipe Unavailable):**
   - `docker info` trả `failed to connect to the docker API at npipe:////./pipe/dockerDesktopLinuxEngine` trên máy Windows cục bộ. Không được nâng quyền trái phép; Gate E của Candidate `176` (như C174–C175) chưa thể thực thi cục bộ.
5. **Biên Năng Lực Toán Học & NLU Đã Khai Báo (`TEXT_ONLY_LOCAL_MODEL1`):**
   - Nhận dạng ảnh OCR phát triển độc lập ngoài phạm vi hiện tại (từ chối fail-closed HTTP `503 LOCAL_ONLY_CLOUD_VISION_DISABLED` đối với ảnh trong `local-only-scoped`; `.docx` và `.pdf` có lớp văn bản hoạt động bình thường).
   - `RequestContract` (`semantic_program/route.py::verify_and_compile`) giữ vai trò tương thích nội bộ (`COMPATIBILITY_REQUIRED`, `LEGACY_FULLY_RETIRED = NO`).
   - Giới hạn miền tất định đã ghi nhận: `max_depth = 8`, góc nhị diện có hướng tù `(90°, 180°]` từ chối fail-closed `UNSUPPORTED_CAPABILITY` (`_kiem_nhi_dien_khong_tu`), một số bài tứ diện/cầu/nón/Oxyz ngoài cấu hình hoặc thiếu kích thước bắt buộc từ chối fail-closed có kiểm soát (`FRESH_C172_05`, `C174_CONE_AXIAL`, `C174_OXYZ_LINE_PLANE`, `FRESH_C175_08..12`) thay vì đoán đáp số.
6. **Thư Mục / Tệp Lịch Sử Khóa ACL Hệ Thống (`17` dirs + `4` `.pyc` + `fixtures-hybrid-preview-v174`):**
   - Các thư mục/tệp lịch sử khóa ACL Windows (`WinError 5`) dưới `docs/evaluation/geometry/runs/` (`17` thư mục rỗng và `4` `.pyc` cũ trong allowlist `audit_docs_information_architecture.py`, cùng thư mục di sản `fixtures-hybrid-preview-v174` đã sao lưu sang `<storage_root>/archive/docs-restructure-c175/`) được giữ nguyên, tuyệt đối không chạy `takeown` hay nới ACL.
