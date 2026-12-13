# Hướng Dẫn Kiểm Duyệt Trực Quan Dành Cho Owner (`OWNER_VISUAL_REVIEW_GUIDE.md`)

- **Bản dựng giao diện đã kiểm thử:** `<WT01_FRONTEND_DIST>` (`zero_ports_opened = true`, Headless Chromium SwiftShader).
- **Phạm vi render trực quan thực tế:** `21` ca sinh tự động + `22` bài mẫu chính thức = **`43/43` WebGL healthy**, `0` console/page error trên 43 ca Student, `0` hộp vàng `#dock-goal-summary`, `0` bút sửa phía học sinh.

## 1. 5 Bảng Tổng Quan & Bằng Chứng Trực Quan (`contact_sheets/`)
1. **Toàn cảnh 21 ca sinh tự động (`20.00/20` rubric):** [`contact_sheets/overview_21_generated_cases.png`](contact_sheets/overview_21_generated_cases.png)
2. **Toàn cảnh 22 bài mẫu chính thức Axo:** [`contact_sheets/overview_22_official_samples.png`](contact_sheets/overview_22_official_samples.png)
3. **Chóp đứng thẳng, đáy mở & nhãn chuẩn `K.EFGH`:** [`contact_sheets/proof_upright_pyramids_and_camera.png`](contact_sheets/proof_upright_pyramids_and_camera.png)
4. **Mặt cầu đơn bước + ẩn/khôi phục phụ trợ thuận nghịch:** [`contact_sheets/proof_sphere_and_reversible_hiding.png`](contact_sheets/proof_sphere_and_reversible_hiding.png)
5. **Hình nón `(Q)` tam giác `SAB`, thiết diện `MH`, bộ chuyển cách `Cách 1/N` & Step Editor Giáo viên:** [`contact_sheets/proof_sections_cone_switcher_and_editor.png`](contact_sheets/proof_sections_cone_switcher_and_editor.png)

## 2. Danh Mục Bằng Chứng Chi Tiết (`screenshots/`) — Các Điểm Owner Cần Kiểm
- **Đề mục đúng đỉnh `K.EFGH` & góc nhìn mở đáy:** [`screenshots/proof_02_p75_31_k_efgh.png`](screenshots/proof_02_p75_31_k_efgh.png) (0 còn nhãn `S.ABCD` lệch đỉnh).
- **Mặt cầu đứng riêng 1 bước + tam giác vuông `OHM`:** [`screenshots/proof_07_sphere_standalone_mid.png`](screenshots/proof_07_sphere_standalone_mid.png) · [`screenshots/proof_08_sphere_standalone_final.png`](screenshots/proof_08_sphere_standalone_final.png) · [`screenshots/proof_09_sec_sphere_ohm_witness.png`](screenshots/proof_09_sec_sphere_ohm_witness.png).
- **Ẩn & khôi phục thuận nghịch mặt phẳng phụ (Bài mẫu `chop-mat-cau-ngoai-tiep`):** [`screenshots/proof_10_sample_circ_step14_shown.png`](screenshots/proof_10_sample_circ_step14_shown.png) -> [`screenshots/proof_11_sample_circ_step15_hidden.png`](screenshots/proof_11_sample_circ_step15_hidden.png) -> [`screenshots/proof_12_sample_circ_step14_restored.png`](screenshots/proof_12_sample_circ_step14_restored.png) (`restored_exact_hash=true`, `diff=0`).
- **Ẩn & khôi phục thuận nghịch mặt phẳng phụ (Ca sinh `P75_47_mg_rtri`):** [`screenshots/proof_13_p75_47_step8_shown.png`](screenshots/proof_13_p75_47_step8_shown.png) -> [`screenshots/proof_15_p75_47_step9_hidden.png`](screenshots/proof_15_p75_47_step9_hidden.png) -> [`screenshots/proof_16_p75_47_step8_restored.png`](screenshots/proof_16_p75_47_step8_restored.png) (`restored_exact_hash=true`, `diff=0`).
- **Hình nón mặt phẳng đại diện `(Q)` & tam giác cân `SAB` + ngăn giải thích chọn lọc:** [`screenshots/proof_17_cone_axial_q_collapsed.png`](screenshots/proof_17_cone_axial_q_collapsed.png) · [`screenshots/proof_18_cone_axial_q_expanded.png`](screenshots/proof_18_cone_axial_q_expanded.png).
- **Thiết diện giao tuyến song song `MH` & khép kín `JKMH` (`D.JKLP`):** [`screenshots/proof_19_s2_step7_parallel_mh.png`](screenshots/proof_19_s2_step7_parallel_mh.png) · [`screenshots/proof_20_s2_step7_explained.png`](screenshots/proof_20_s2_step7_explained.png) · [`screenshots/proof_21_s2_step9_closed_jkmh.png`](screenshots/proof_21_s2_step9_closed_jkmh.png).
- **Bộ chuyển cách gọn inline (`‹ Cách 1/3 ›`) & responsive mobile `390×844`:** [`screenshots/proof_22_switcher_desktop_default.png`](screenshots/proof_22_switcher_desktop_default.png) · [`screenshots/proof_23_switcher_desktop_hover.png`](screenshots/proof_23_switcher_desktop_hover.png) (`delta_width=0`) · [`screenshots/proof_24_switcher_desktop_plan2.png`](screenshots/proof_24_switcher_desktop_plan2.png) · [`screenshots/proof_25_switcher_mobile.png`](screenshots/proof_25_switcher_mobile.png).
- **Teacher Step Editor trên giao diện thật:** [`screenshots/proof_26_teacher_editor_ready.png`](screenshots/proof_26_teacher_editor_ready.png) · [`screenshots/proof_27_teacher_editor_valid.png`](screenshots/proof_27_teacher_editor_valid.png) · [`screenshots/proof_28_teacher_editor_invalid.png`](screenshots/proof_28_teacher_editor_invalid.png).

## 3. Ranh Giới Trung Thực Ghi Nhận
- `P10V-tetrahedron-midpoint_construction-6` giữ nguyên trạng thái `BRIDGE_REFUSED (MISSING_GOAL)` (đề thiếu mục tiêu tính toán/thiết diện).
- Phán quyết VACL vẫn là `CONTINUAL_LEARNING_EFFECTIVENESS_NOT_ESTABLISHED`; `Rel98` và `AXO_VACL_MODE = 'off'` giữ nguyên.
