# GCRPQ — Owner Visual Review Guide

**Run ID:** `generalized-construction-reliability-pedagogical-qualification`  
**Chromium Evidence:** Zero-port headless Chromium WebGL on fresh `<WT01>/frontend/dist` (`69/69` WebGL healthy, `0` console errors, `0` page errors, `0` DOM `"Kết luận mục tiêu"`, `5` contact sheets, `29` curated screenshots). See [`SCREENSHOT_MANIFEST.json`](SCREENSHOT_MANIFEST.json).

---

## 1. Contact Sheets (Overview & Before/After Comparisons)

1. **[`before_after_gcrpq_root_cause_fixes.png`](contact_sheets/before_after_gcrpq_root_cause_fixes.png)**
   - **Row 1 (CRPF BEFORE) vs Row 2 (GCRPQ AFTER):**
     - `CPSEQ_CURVED_CYL_1`: eliminates orphan point `D` and spurious `5a`/`8a` labels; shows dimensionless `bán kính 5`, `OO' = 8`, right angle `OH ⊥ (ABC)`.
     - `CPSEQ_CURVED_CONE_1`: removes spurious units, attaches bisector witness (`tâm I` on `SO` with `IS` radius), removes `"Kết luận mục tiêu"`.
     - `S2_17`: renders clean dihedral rays (`tia MA'`, `tia MA` inside `(A'BC)` and `(ABC)`) and folded goal step.
     - `P75_01`: folds goal onto Step 5 without any yellow summary box or `"Kết luận mục tiêu"`.
   - **Row 3 (1-Shot Blind Showcase):** `GCRPQ_BLIND_01` (pure numeric, zero `a`), `GCRPQ_BLIND_02` (`cm` unit preserved), `GCRPQ_BLIND_05` (blind numeric prism dihedral), and **`GCRPQ_BLIND_09` (honest visual capture of clean cylinder + unfolded 2nd-goal observation step)**.
2. **[`overview_14_blind_positive.png`](contact_sheets/overview_14_blind_positive.png)** — All 14 positive preregistered blind cases rendered cleanly (`14/14` non-blank WebGL).
3. **[`overview_33_regression.png`](contact_sheets/overview_33_regression.png)** — All 33 regression & generalization cases.
4. **[`overview_22_official_samples.png`](contact_sheets/overview_22_official_samples.png)** — All 22 official Axo samples (`0` `"Kết luận mục tiêu"` labels).
5. **[`proof_blind_reversibility_and_teacher_safety.png`](contact_sheets/proof_blind_reversibility_and_teacher_safety.png)** — Demonstrates orphan exclusion on `CRPF_GEN_07` (zero `Z`), bisector & dihedral steps (`Cone`, `Blind 05`, `Blind 11`), backward pixel-exact auxiliary restoration (`P75_47_mg_rtri`, `chop-mat-cau-ngoai-tiep`: `diff_restored = 0.0`), multi-plan switching (`P75_07`: `Cách 2/3`), and live Teacher step editing.

---

## 2. Key Curated Screenshots Inspected Visually

- **Cylinder Fix (Before vs After):** [`gcrpq_01_cyl_final_no_orphan_no_a.png`](screenshots/gcrpq_01_cyl_final_no_orphan_no_a.png) · [`gcrpq_02_gen07_cyl_final_no_z.png`](screenshots/gcrpq_02_gen07_cyl_final_no_z.png) — verify zero orphan `D`/`Z` labels and clean numeric values `5`, `8`.
- **Circumsphere & Dihedral Witnesses:** [`gcrpq_03_cone_circumsphere_final.png`](screenshots/gcrpq_03_cone_circumsphere_final.png) · [`gcrpq_04_s2_17_dihedral_final.png`](screenshots/gcrpq_04_s2_17_dihedral_final.png) · [`gcrpq_08_blind_05_prism_dihedral_num.png`](screenshots/gcrpq_08_blind_05_prism_dihedral_num.png) — verify bisector witness and ray prose (`tia`). Note: while step prose uses `tia MA'`/`tia MA`, auxiliary ray pills `d`, `d'` remain visible in `ĐỐI TƯỢNG TẠI BƯỚC NÀY`.
- **Folded Trailing Goal (Single-Goal) vs Honest Multi-Goal Blind Gap:** [`gcrpq_05_p75_01_folded_final.png`](screenshots/gcrpq_05_p75_01_folded_final.png) · [`gcrpq_06_blind_01_rect_pyr_num.png`](screenshots/gcrpq_06_blind_01_rect_pyr_num.png) vs [`gcrpq_10_blind_09_cyl_unfolded_step.png`](screenshots/gcrpq_10_blind_09_cyl_unfolded_step.png) (Step 7 remains an unfolded `OBSERVATION` step after Step 6 absorbed the first goal).
- **Reversible Auxiliary Hiding & Plan Switching:** [`proof_p75_47_pre_sphere.png`](screenshots/proof_p75_47_pre_sphere.png) -> [`proof_p75_47_sphere_settled_aux_hidden.png`](screenshots/proof_p75_47_sphere_settled_aux_hidden.png) -> [`proof_p75_47_restored.png`](screenshots/proof_p75_47_restored.png) (`diff_restored = 0.0`); [`proof_p75_07_plan2_switched.png`](screenshots/proof_p75_07_plan2_switched.png).
- **Live Teacher Premise Isolation:** [`proof_teacher_equivalent_committed.png`](screenshots/proof_teacher_equivalent_committed.png) (`SM/SA=1/2` commits cleanly) -> [`proof_teacher_premise_mutation.png`](screenshots/proof_teacher_premise_mutation.png) (`SM/SA=1/4` triggers backend `PREMISE_MUTATING_EXPLORATORY` / DB `INELIGIBLE_PREMISE_MUTATED` while frontend preserves original midpoint scene) -> [`proof_teacher_invalid_rejected.png`](screenshots/proof_teacher_invalid_rejected.png).
