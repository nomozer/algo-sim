# Hướng Dẫn Kiểm Duyệt Trực Quan Dành Cho Owner (`OWNER_VISUAL_REVIEW_GUIDE.md`)

- **Campaign:** `Construction Reasoning & Pedagogical Fidelity` (`CRPF`)
- **Run ID:** `construction-reasoning-pedagogical-fidelity`
- **Trạng thái:** `SESSION2_CONSTRUCTION_REASONING_AND_PEDAGOGICAL_FIDELITY_REVIEW` · `OWNER_VISUAL_REVIEW_PENDING` · `OWNER_INTEGRATION_APPROVAL_PENDING` · `UI_REDESIGN_DEFERRED_TO_INTEGRATION`

## 1. 6 Bảng Tổng Hợp (Contact Sheets) Cần Xem Trước

1. [`contact_sheets/before_after_provenance_cone_cyl_s219.png`](contact_sheets/before_after_provenance_cone_cyl_s219.png) — Đối chiếu Before (UCPFSQ) vs After cho xuất xứ điểm trên Hình nón (`CPSEQ_CURVED_CONE_1`), Hình trụ (`CPSEQ_CURVED_CYL_1`), và vết thiết diện song song tuần tự (`S2_19`).
2. [`contact_sheets/proof_sphere_formation_4beats_all3.png`](contact_sheets/proof_sphere_formation_4beats_all3.png) — Bằng chứng Workstream G2 (4 nhịp hình thành mặt cầu trong 1 bước: `p=0.10` chỉ tâm -> `p=0.38` +bán kính -> `p=0.74` +mặt cầu đang dệt -> `p=1.00` hoàn chỉnh) trên `SEC_SPHERE_AT_DIST`, `P75_47_mg_rtri`, và `CPSEQ_CURVED_CONE_1`.
3. [`contact_sheets/proof_reasoning_3perp_dihedral_multiplan_editor.png`](contact_sheets/proof_reasoning_3perp_dihedral_multiplan_editor.png) — Bằng chứng 3 đường vuông góc (`P75_01`, `CRPF_GEN_09` chân phụ `M` nội tại cạnh `BC`), tia nhị diện định hướng (`P75_17`: `tia FT`, `tia FE`), chuyển phương án (`P75_07`), drawer giải thích (`CGVIS_REF_S2`), ẩn/hiện hình phụ đảo ngược (`chop-mat-cau-ngoai-tiep`), và Step Editor giáo viên.
4. [`contact_sheets/overview_21_ucpfsq_generated.png`](contact_sheets/overview_21_ucpfsq_generated.png) — Toàn cảnh `21/21` ca sinh tự động UCPFSQ (`20/20` rubric, `0` lỗi WebGL/console).
5. [`contact_sheets/overview_12_generalization.png`](contact_sheets/overview_12_generalization.png) — Toàn cảnh `12/12` ca tổng quát hóa độc lập đổi tên đỉnh / đổi tỉ lệ / biến thể cấu trúc (`20/20` rubric, không hardcode).
6. [`contact_sheets/overview_22_official_samples.png`](contact_sheets/overview_22_official_samples.png) — Toàn cảnh `22/22` bài mẫu Axo chính thức.

## 2. Ảnh Từng Bước Độ Phân Giải Cao Trọng Tâm

- **Xuất xứ điểm hình nón (`CPSEQ_CURVED_CONE_1`):** [`proof_cone_s0_base.png`](screenshots/proof_cone_s0_base.png) -> [`proof_cone_s2_solid.png`](screenshots/proof_cone_s2_solid.png) -> [`proof_cone_s3_abc_after_cone.png`](screenshots/proof_cone_s3_abc_after_cone.png) -> [`proof_cone_s5_csec_mnk.png`](screenshots/proof_cone_s5_csec_mnk.png).
- **Xuất xứ điểm & dây cung hình trụ (`CPSEQ_CURVED_CYL_1`):** [`proof_cyl_s2_solid.png`](screenshots/proof_cyl_s2_solid.png) -> [`proof_cyl_s3_d_after_solid.png`](screenshots/proof_cyl_s3_d_after_solid.png) -> [`proof_cyl_s4_abc_pl.png`](screenshots/proof_cyl_s4_abc_pl.png) -> [`proof_cyl_s6_chord_perp_oh.png`](screenshots/proof_cyl_s6_chord_perp_oh.png).
- **Vết song song tuần tự (`S2_19`):** [`proof_s219_s4_pl_alpha.png`](screenshots/proof_s219_s4_pl_alpha.png) -> [`proof_s219_s5_trace_mh.png`](screenshots/proof_s219_s5_trace_mh.png) -> [`proof_s219_s6_trace_hk.png`](screenshots/proof_s219_s6_trace_hk.png) -> [`proof_s219_s7_trace_ki.png`](screenshots/proof_s219_s7_trace_ki.png).
- **3 đường vuông góc chân nội tại (`CRPF_GEN_09` `S.ABC`):** [`proof_gen09_s3_interior_foot_m.png`](screenshots/proof_gen09_s3_interior_foot_m.png) -> [`proof_gen09_s4_ah_perp_sm.png`](screenshots/proof_gen09_s4_ah_perp_sm.png).
- **Mặt cầu 4 nhịp thực thi (G2):** [`sphere_P75_47_mg_rtri_b1_p010.png`](screenshots/sphere_P75_47_mg_rtri_b1_p010.png) .. [`sphere_P75_47_mg_rtri_b4_p100.png`](screenshots/sphere_P75_47_mg_rtri_b4_p100.png) & [`sphere_SEC_SPHERE_AT_DIST_b2_p038.png`](screenshots/sphere_SEC_SPHERE_AT_DIST_b2_p038.png).

## 3. Ranh Giới Giữ Nguyên Trước Khi Phê Duyệt Tích Hợp

- Không thiết kế lại UI; giữ nguyên layout, màu sắc, typography và switcher gọn.
- Không tạo Candidate 167, không merge `main`, không push/deploy; giữ nguyên `Rel98` và `AXO_VACL_MODE = 'off'`.
