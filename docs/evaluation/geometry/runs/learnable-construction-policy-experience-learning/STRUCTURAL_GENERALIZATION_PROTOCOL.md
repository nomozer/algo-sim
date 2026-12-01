# Structural Generalization Protocol (Model 2 Experience Learning)

**Frozen Subject Commit:** `b1ccecd70110267b97b54c3dd386a2977572286b`  
**Split Manifest SHA-256:** `c0ef83a3b380005f7d8e5e8dc66e535617c86a408aefa3567e07088b6001465c`  
**Leakage Verdict:** `ZERO_LEAKAGE_VERIFIED` (`0` shared `problem_id`, `0` shared `structural_group`, `0` shared `solid_instance`, `0` shared `state_sig`, `0` overlap with the 138 Vietnamese benchmark problems)

---

## 1. Evaluation Track Separation

- **`STRUCTURED_PLANNER_EVALUATION`:** Structured solid + Gram metric + `GoalSpec` frames (`701` problems across `24` families, `96` positive structural groups, `2605` multi-candidate decision states, `10383` experience records).
- **`VIETNAMESE_TEXT_TO_PRODUCT_EVALUATION`:** Frozen `138`-case historical/audit Vietnamese text benchmark (`114` solved positives + `23` negatives + `AUD-S05` parser gap), evaluated independently after final freeze without entering training.

---

## 2. Three Frozen Generalization Protocols

1. **Protocol A — In-Distribution Structural Holdout (`train_a` / `val_a` / `final_test_protocol_a`):**
   - Grouped atomically by `solid_instance` and cohort-tagged `structural_group` across 21 families (`F1..F16, F18..F21, F24`), ensuring the same underlying solid configuration never appears in two splits even under different goals.
   - `train_a`: `327` problems, `47` structural groups, `700` rankable states.
   - `val_a`: `120` problems, `17` structural groups, `235` rankable states (used strictly for hyperparameter/architecture selection & R2 error mining).
   - `final_test_protocol_a`: `140` held-out problems (`>= 100`), `20` held-out structural groups, `263` rankable states (untouched until Round 4).

2. **Protocol B — Unseen Structural Families (`final_test_protocol_b`):**
   - Holds out 3 entire geometric families unseen in `train_a`/`val_a`: `['F17_right_trapezoid_pyramid_perp_edge', 'F22_oblique_gram_tetrahedron', 'F23_midpoint_height_square_pyramid']`.
   - `90` problems, `12` structural groups, `122` rankable states (untouched until Round 4).

3. **Protocol C — Leave-One-Goal-Family-Out (Supported Goals Only):**
   - 4 folds over `train_a + val_a` holding out supported goal families (`distance_skew_lines`, `circumscribed_sphere_radius`, `angle_plane_plane`, `section_area`). Unsupported symbolic goals are excluded from blame per Phase H.

---

## 3. Pre-Registered Anti-Cheat Rules

- Final test sets (`final_test_protocol_a`, `final_test_protocol_b`) are NEVER queried for hyperparameter tuning, feature engineering, error mining, or Round-2 correction creation.
- Single-candidate states (`1397`) are excluded from ranking accuracy/MRR/loss denominators.
- `VALID_UNEXPLORED` (`2057`) and `BUDGET_EXHAUSTED` (`145`) are never converted into negative labels.
