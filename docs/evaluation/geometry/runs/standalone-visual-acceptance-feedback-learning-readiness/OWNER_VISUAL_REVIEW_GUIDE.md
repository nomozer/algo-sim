# Owner Visual Review & Decision Guide (`SVAF`)

- **Run Directory:** `docs/evaluation/geometry/runs/standalone-visual-acceptance-feedback-learning-readiness/`
- **Preview Mode:** Zero-port Playwright against built `<MAIN_FRONTEND>/dist` with real frozen `WT-01 B7b_CPSEQ_Rel98` student-safe bundles (live `http://localhost:3000` preview remains **`OWNER_VISUAL_REVIEW_PENDING`**).
- **Screenshots Captured:** `21` PNG files (`cycle1=17`, `cycle2=4`, `2.501 MiB` total).

## 1. Honest Visual Findings & UI Defects Observed on Real Screenshots

1. **Nét vẽ 3D, tương tác & bảo vệ đáp số đạt chất lượng tốt:** Toàn bộ `18/18` ca renderable dựng hình WebGL không trắng (`nonBlank=true`), `0` lộ đáp số trong DOM, ẩn hoàn toàn nút bút chì ở vai trò Học sinh, hỗ trợ xoay/zoom và chuyển đổi nhiều phương án (`Cách 1 / Cách 2 / Cách 3` trên `9/9` ca đa phương án), mobile `768x1024` đạt `0px` tràn ngang (`2/2`).
2. **Cần hoàn thiện nhãn nội bộ trên một số ca cong/trụ:**
   - Trên `svaf_13_CGVIS_REF_C3_CONE_AXIAL_AND_VOL.png`, đỉnh nón hiển thị hậu tố nội bộ `S_ax` (`Hình nón S_ax.O`).
   - Trên `svaf_14_CPSEQ_CURVED_CYL_1.png`, tooltip thiết diện hiển thị ID nội bộ `csec_1` và tâm đáy trên hiện `Op` thay vì `O'`.
   - Trên `svaf_15_SEC_SPHERE_AT_DIST.png`, đề bài ghi `(P)` nhưng mặt phẳng dựng hiển thị ký hiệu fallback `(\alpha)`.
3. **Huy hiệu trạng thái mục tiêu khi dùng envelope fallback:** Trong `svaf_01` / `svaf_06` / `svaf_10`, góc dưới bảng phải hiện badge vàng `"MỤC TIÊU BÀI TOÁN: Chưa đủ kết quả mục tiêu"` do `generic.semantic_program` fallback không mang chứng chỉ `route_d_simulation`. Đồng thời `<MAIN_FRONTEND>/dist` chưa có consumer đọc `dynamic_construction` / `student_projection_version`, nên khi tích hợp phải nối đúng `/api/analyze` -> `project_student_facing_construction_bundle`.
4. **Hành vi UX chuyển phương án & Step Editor:** Đổi `Cách 2` rồi quay lại `Cách 1` đưa con trỏ về `Bước 1`. Trên Step Editor, nút bút chì `.step-edit-pencil-btn` ẩn bằng `pointer-events: none` cho tới khi rê chuột/focus; reload URL `/simulation/<id>` khôi phục chuẩn trạng thái sửa từ SQLite backend (`same_session_id_across_reload=true`), còn nhập lại cùng đề từ trang chủ tạo tab/session mới (`history-<uuid>`).
5. **Chưa hỗ trợ sửa bước trực tiếp trên Scene3D của `B7b`:** Thử nghiệm thực tế trả `422 MISSING_DEPENDENCY` (`Chưa xác định được điểm S`).

## 2. Screenshot Review Checklist

| # | Cycle | Case / Scenario | File | Size (KiB) |
| :---: | :--- | :--- | :--- | :---: |
| 1 | `cycle1` | `P75_67_m0_cuboid_vol` | `screenshots/svaf_01_P75_67_m0_cuboid_vol.png` | 106.2 |
| 2 | `cycle1` | `CGVIS_REF_S1_TETRA_PARAPHRASE_VOL` | `screenshots/svaf_02_CGVIS_REF_S1_TETRA_PARAPHRASE_VOL.png` | 103.1 |
| 3 | `cycle1` | `P75_31_proj_sq_foot` | `screenshots/svaf_03_P75_31_proj_sq_foot.png` | 115.8 |
| 4 | `cycle1` | `P75_01_dpp_rect_pyr` | `screenshots/svaf_04_P75_01_dpp_rect_pyr.png` | 123.6 |
| 5 | `cycle1` | `P75_12_alp_rtri_pyr` | `screenshots/svaf_05_P75_12_alp_rtri_pyr.png` | 119.9 |
| 6 | `cycle1` | `P75_17_dih_sq_pyr` | `screenshots/svaf_06_P75_17_dih_sq_pyr.png` | 134.5 |
| 7 | `cycle1` | `P75_07_skew_sq_pyr` | `screenshots/svaf_07_P75_07_skew_sq_pyr.png` | 120.9 |
| 8 | `cycle1` | `P7_D04` | `screenshots/svaf_08_P7_D04.png` | 118.6 |
| 9 | `cycle1` | `P75_57_deep_ratio_dpl` | `screenshots/svaf_09_P75_57_deep_ratio_dpl.png` | 120.6 |
| 10 | `cycle1` | `P75_29_sec_cube_construct` | `screenshots/svaf_10_P75_29_sec_cube_construct.png` | 149.2 |
| 11 | `cycle1` | `P75_02_dpp_rtri_pyr` | `screenshots/svaf_11_P75_02_dpp_rtri_pyr.png` | 117.1 |
| 12 | `cycle1` | `P75_47_mg_rtri` | `screenshots/svaf_12_P75_47_mg_rtri.png` | 186.8 |
| 13 | `cycle1` | `CGVIS_REF_C3_CONE_AXIAL_AND_VOL` | `screenshots/svaf_13_CGVIS_REF_C3_CONE_AXIAL_AND_VOL.png` | 94.0 |
| 14 | `cycle1` | `CPSEQ_CURVED_CYL_1` | `screenshots/svaf_14_CPSEQ_CURVED_CYL_1.png` | 143.3 |
| 15 | `cycle1` | `SEC_SPHERE_AT_DIST` | `screenshots/svaf_15_SEC_SPHERE_AT_DIST.png` | 144.8 |
| 16 | `cycle1` | `P75_41_sph_cuboid_r` | `screenshots/svaf_16_P75_41_sph_cuboid_r.png` | 119.3 |
| 17 | `cycle1` | `CPSEQ_HOSTED_SPH_1` | `screenshots/svaf_17_CPSEQ_HOSTED_SPH_1.png` | 121.2 |
| 18 | `cycle2` | `STEP_EDIT_INITIAL` | `screenshots/svaf_c2_01_teacher_step_editor_ready.png` | 114.0 |
| 19 | `cycle2` | `STEP_EDIT_VALID` | `screenshots/svaf_c2_02_valid_edit_committed.png` | 104.2 |
| 20 | `cycle2` | `STEP_EDIT_INVALID` | `screenshots/svaf_c2_03_invalid_edit_rejected.png` | 99.9 |
| 21 | `cycle2` | `STEP_EDIT_RELOAD` | `screenshots/svaf_c2_04_reload_persistence_recovered.png` | 103.8 |

## 3. Open Owner Decisions Required Before Next Action

1. **`OWNER_VISUAL_REVIEW_PENDING`:** Owner nghiệm thu trực quan các ảnh chụp trên (và phiên `localhost:3000` live khi có mặt Owner), xác nhận chấp nhận hay yêu cầu xử lý nhãn nội bộ (`S_ax`, `Op`, `csec_1`, `(\alpha)`).
2. **`OWNER_VACL_IMPLEMENTATION_APPROVAL_PENDING`:** Phê duyệt kế hoạch triển khai VACL (`VACL_IMPLEMENTATION_AND_QUALIFICATION_PLAN.md`) trong phối hợp liên tầng (bỏ duyệt tay từng mẫu, bổ sung adapter Scene3D <-> Step Editor và cặp preference 98D, Registry tách `Rel98`).
3. **`OWNER_INTEGRATION_APPROVAL_PENDING`:** Chấp thuận mở cửa sổ tích hợp SS1 + SS2 + Backend + Frontend (bao gồm đóng `HTTP_STUDENT_ANSWER_DISCLOSURE_RELEASE_BLOCKER` với `dynamic_construction` + `student_projection_version`).
