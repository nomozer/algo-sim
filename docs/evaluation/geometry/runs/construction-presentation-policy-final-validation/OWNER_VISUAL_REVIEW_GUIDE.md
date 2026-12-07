# CPPFV — Owner Visual Review Guide

**Run ID:** `construction-presentation-policy-final-validation`  
**Chromium Acceptance Summary:** `86/86` renderable envelopes (`22` official samples + `33` regression + `14` diagnostic + `17` internal holdout) rendered WebGL healthy on fresh zero-port `<WT01>/frontend/dist`, with `0` console errors, `0` page errors, `0` DOM `"Kết luận mục tiêu"`, `0` student edit pencils, `0` `#dock-goal-summary`, `10/10` behavioral proofs passed, and **`19` curated PNGs (`6.308 MiB < 20 MiB`)** inspected visually via `read_file`. See [`SCREENSHOT_MANIFEST.json`](SCREENSHOT_MANIFEST.json).

---

## 1. Generalized Auxiliary Lifecycle & Reversibility (All 4 Geometry Families)

1. **[`01_lifecycle_pyramid_3goal_sheet.png`](visual/01_lifecycle_pyramid_3goal_sheet.png)** — `CPPFV_IH_13_PYR_3GOAL_FULL`: before `q1` helper (Step 2) -> active `EH ⊥ KF` & plane `(KFG)` (Step 4) -> settled circumsphere `(S)` centered at `M` with `H`/`EH`/`(KFG)` retired (Step 10) -> backward scrub back to Step 4 (`H_E` restored cleanly, `canvas_diff_backward_vs_direct = 0`).
2. **[`02_lifecycle_cylinder_cutting_sheet.png`](visual/02_lifecycle_cylinder_cutting_sheet.png)** — `CPPFV_IH_11_CYL_3GOAL`: closed cylinder in `cm` (Step 2) -> active cutting plane `(PQR)` + chord midpoint helper `HK` (Step 4) -> `(PQR)` and `HK` retired on observation Step 6 leaving the rectangular section clean -> backward scrub restores `(PQR)` & `HK` (`canvas_diff_backward = 0`).
3. **[`03_lifecycle_cone_circ_sec_sheet.png`](visual/03_lifecycle_cone_circ_sec_sheet.png)** — `CPPFV_IH_10_CONE_MG_CIRCUM_SEC`: before circumsphere helpers (Step 3) -> active bisector `IN` & generatrix helpers (Step 4) -> switched to circular section goal `q2` on Step 6 with circumsphere bisector/generatrix helpers retired -> restored on scrub back to Step 4 (`diff_back = 0`).
4. **[`04_lifecycle_cone_parallel_sec_sheet.png`](visual/04_lifecycle_cone_parallel_sec_sheet.png)** — `CPPFV_IH_17_CONE_SIMILAR_MG`: closed cone (Step 2) -> active cutting plane `(P) ∥ đáy` (Step 3) -> Step 5 section & similar cone with `(P)` quad retired -> restored on Step 3 (`diff_back = 0`).
5. **[`13_reversibility_random_jump_autoplay_proof.png`](visual/13_reversibility_random_jump_autoplay_proof.png)** — Full forward -> autoplay/pause (`Bước 1/12 -> Bước 2/12`) -> random jump to Step 10 -> backward scrub to Step 4 matrix on `CPPFV_IH_13_PYR_3GOAL_FULL`.

---

## 2. Dihedral Perpendicular Witnesses & Multi-Goal / Multi-Plan Isolation

6. **[`05_dihedral_s2_17_prism_hires.png`](visual/05_dihedral_s2_17_prism_hires.png)** — `S2_17_prism_eqtri23_dihedral_ApBC_ABC` Step 4 (high-res `1280x800`): finite rays `MA', MA` with perpendicular markers at midpoint `M` on `BC`, planes `(A'BC)` and `(ABC)`, **zero `(α)/d/d'` overlap**.
7. **[`06_dihedral_ih05_prism_hires.png`](visual/06_dihedral_ih05_prism_hires.png)** — `CPPFV_IH_05_PRISM_DIHEDRAL` Step 4 (high-res `1280x800`): holdout triangular prism dihedral rays `HM', HM` with `H` right-angle witness, zero `(α)/d/d'` overlap.
8. **[`07_dihedral_ih16_obtuse_pyr_hires.png`](visual/07_dihedral_ih16_obtuse_pyr_hires.png)** — `CPPFV_IH_16_PYR_DIHEDRAL_OBTUSE` Step 4 (high-res `1280x800`): rhombus pyramid `[(SAB),(SDA)]`.
9. **[`08_multigoal_multiplan_cuboid_sheet.png`](visual/08_multigoal_multiplan_cuboid_sheet.png)** — `CPPFV_IH_14_CUBOID_3GOAL`: Goal 1 (`MP'`), Goal 2 (`MP` projection on `(MNPQ)`), Goal 3 (`MM'` with `q2` helpers retired), and multi-plan switch to `Cách 2/3` (`Cách 1/3 -> 2/3 -> 1/3` deterministic `diff = 0`).

---

## 3. Three-Tier Copy, Official Sample Parity & Teacher/Student RBAC

10. **[`09_3tier_language_collapsed_vs_expanded_sheet.png`](visual/09_3tier_language_collapsed_vs_expanded_sheet.png)** — `CPPFV_IH_04_PYR_CIRCUM_RTRI`: Step 5 simple midpoint omits `"Xem giải thích"` cleanly; Step 6 bisector plane `(α)` displays Cấp 1 + Cấp 2 + expanded Cấp 3 drawer (`"Thu gọn"`).
11. **[`10_3tier_language_ih08_ratio_sec_expanded.png`](visual/10_3tier_language_ih08_ratio_sec_expanded.png)** — `CPPFV_IH_08_PYR_RATIO_SEC` high-res expanded Cấp 3 theorem explanation (`"Hai mặt phẳng song song bị cắt bởi một mặt phẳng thứ ba..."`).
12. **[`11_sample_vs_generated_dihedral_parity_sheet.png`](visual/11_sample_vs_generated_dihedral_parity_sheet.png)** — Side-by-side Official Sample (`goc-nhi-dien-hai-mat-phang`) vs Generated Holdout (`CPPFV_IH_03_PYR_DIHEDRAL_ACUTE`).
13. **[`12_sample_vs_generated_circumsphere_parity_sheet.png`](visual/12_sample_vs_generated_circumsphere_parity_sheet.png)** — Side-by-side Official Sample (`chop-mat-cau-ngoai-tiep`, settled) vs Generated Holdout (`CPPFV_IH_04_PYR_CIRCUM_RTRI`, settled).
14. **[`14_teacher_editor_equiv_committed_hires.png`](visual/14_teacher_editor_equiv_committed_hires.png)** — Live Teacher Step Editor equivalent edit `SM/SA = 1/2` (`GEOMETRY_VERIFIED`) committed cleanly.
15. **[`15_teacher_premise_mutation_isolated_hires.png`](visual/15_teacher_premise_mutation_isolated_hires.png)** — Live Teacher premise mutation `SM/SA = 1/4` isolated from canonical geometry and marked `INELIGIBLE_PREMISE_MUTATED` in DB.
16. **[`16_teacher_invalid_rejected_hires.png`](visual/16_teacher_invalid_rejected_hires.png)** — Live Teacher invalid edit `SM/SZ = 1/2` rejected inline with HTTP `422` alert (Student UI hides `.step-edit-pencil-btn` in `01`–`13` & API enforces HTTP `403`).

---

## 4. Internal Holdout Final-Step Overview Galleries

17. **[`17_holdout_gallery_part1_sheet.png`](visual/17_holdout_gallery_part1_sheet.png)** — `CPPFV_IH_01` through `CPPFV_IH_06`
18. **[`18_holdout_gallery_part2_sheet.png`](visual/18_holdout_gallery_part2_sheet.png)** — `CPPFV_IH_07` through `CPPFV_IH_12` (note `IH_09` skew multiplan shows zero leaked target answer in Student UI)
19. **[`19_holdout_gallery_part3_sheet.png`](visual/19_holdout_gallery_part3_sheet.png)** — `CPPFV_IH_13` through `CPPFV_IH_17` + `S2_17`

---

## 5. Honest Owner Review Notes

- **Fallback Badge Subtitles:** When backend `pedagogical_subtitle` is `None` (simple construction steps), `scene3d-semantic-policy.ts` still renders a generic gray/teal badge sentence (`"Dựng đối tượng từ các điểm và cạnh đã xác định ở các bước trước."` / `"Tiếp tục dựng từ hình đã có ở bước trước."`), visible on `IH_04` Step 6/9, `IH_13` Step 11/12, `IH_14` Steps 4/8 & 7/8.
- **Plane Label Badge `(P)` on `IH_17` Step 6/6:** The purple cutting-plane quad `(P)` retires properly, while its corner badge `(P)` stays lightly rendered beside the circular section.
- **Plane Reference on `IH_16` Step 5/5:** Subtitle states `"SA ⊥ (BAC) nên BA ⊥ SA."` (geometrically equivalent to `(ABCD)`).
- Subjective approval of Vietnamese wording elegance, layout readability, and visual clarity remains **`OWNER_VISUAL_REVIEW_PENDING`**.
