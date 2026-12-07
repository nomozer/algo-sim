# Hướng Dẫn Kiểm Duyệt Trực Quan Dành Cho Owner (`OWNER_VISUAL_REVIEW_GUIDE.md`)

## 1. Tóm Tắt Nhanh Trước Khi Xem Ảnh
- **Số ca kiểm chứng trực quan bằng Headless Chromium (0 port mở):** `27` (`21` ca chấp nhận SS2 + `6` bài mẫu chính thức Axo để đối chiếu trực tiếp).
- **Tổng số ảnh chụp từng bước (`step_00..step_final`):** `242` PNG (`WebGL healthy = 27/27`, `0` console error, `0` page error, `0` rò rỉ đáp số / ID máy).
- **Điểm Rubric 10 tiêu chí (tối đa 20):** Trước cải tiến trung bình **`14.14/20`** (chuẩn hóa cùng bộ đo; thô Cycle 0 là `12.76/20` — `21/21` lộ toàn khối ngay bước 0, `4/21` lộ ID máy `circ_sec`/`csolid_main`, `CGVIS_REF_C3` thiếu mặt phẳng `(Q)`) -> Sau cải tiến đạt **`20.0/20`** (`21/21` ca dựng tuần tự từ đáy, `0` lộ khối sớm, `0` ID máy, `(Q)` hiển thị đầy đủ).

## 2. 5 Bảng So Sánh Trực Quan Trước – Sau (`contact_sheets/`)
1. **Hình chóp (`P75_01_dpp_rect_pyr`):** [`contact_sheets/before_after_pyramid.png`](contact_sheets/before_after_pyramid.png)
   - Trước: Toàn bộ khối chóp lộ ngay bước 0 với câu mẫu chung chung.
   - Sau: Dựng đáy `EFGH` -> dựng đường cao `KE` (khi `chart_metric` chứng minh vuông góc) -> nối các cạnh bên -> khép khối `K.EFGH` -> bước dựng hình chiếu -> bước `OBSERVATION` tách riêng.
2. **Thiết diện đa diện (`P75_29_sec_cube_construct`):** [`contact_sheets/before_after_section.png`](contact_sheets/before_after_section.png)
   - Sau: Tách mặt cắt `(mp_target)` -> các điểm tựa `N, Q, M'` -> từng đoạn giao tuyến tuần tự (`closed=false`) -> khép kín đa giác thiết diện (`closed=true`) -> bước `OBSERVATION`.
3. **Hình nón & mặt phẳng qua trục `(Q)` (`CGVIS_REF_C3_CONE_AXIAL_AND_VOL`):** [`contact_sheets/before_after_cone_CGVIS_REF_C3.png`](contact_sheets/before_after_cone_CGVIS_REF_C3.png)
   - Sau: Tâm & đường tròn đáy `(O)` -> đỉnh & trục `SO` -> mặt xung quanh `Hình nón` -> hiển thị rõ mặt phẳng `(Q)` theo giả thiết -> bước quan sát thể tích.
4. **Hình trụ (`CPSEQ_CURVED_CYL_1`):** [`contact_sheets/before_after_cylinder_CPSEQ_CYL1.png`](contact_sheets/before_after_cylinder_CPSEQ_CYL1.png)
   - Sau: Đáy dưới `(O)` -> trục & đáy trên `(O')` -> mặt xung quanh `Hình trụ` -> mặt cắt và `Thiết diện` (không còn `csolid_main`, `circ_sec`, `Op`).
5. **Mặt cầu & mặt phẳng cắt (`SEC_SPHERE_AT_DIST`):** [`contact_sheets/before_after_sphere_SEC_SPHERE.png`](contact_sheets/before_after_sphere_SEC_SPHERE.png)
   - Sau: Tâm mặt cầu -> `Mặt cầu (S)` -> mặt phẳng `(P)` -> `Đường tròn giao tuyến (C)` (không còn `sph_main`, `pl_P`, `circ_sec`).
6. **Toàn cảnh 21 ca chấp nhận:** [`contact_sheets/overview_all_21_acceptance_cases.png`](contact_sheets/overview_all_21_acceptance_cases.png)

## 3. Cây Thư Mục Ảnh Chi Tiết (`screenshots/<case_id>/step_XX.png`)
- Toàn bộ chuỗi ảnh từng bước kèm mã SHA-256 được lập chỉ mục tại [`SCREENSHOT_MANIFEST.json`](SCREENSHOT_MANIFEST.json).
- Toàn bộ điểm rubric từng tiêu chí được lưu tại [`EDUCATIONAL_CONSTRUCTION_QUALITY_REPORT.json`](EDUCATIONAL_CONSTRUCTION_QUALITY_REPORT.json).
- Chú ý ranh giới trung thực: Ca `P10V-tetrahedron-midpoint_construction-6` giữ nguyên trạng thái từ chối `BRIDGE_REFUSED (MISSING_GOAL)` vì thiếu mục tiêu hình học tường minh trong câu đề.
