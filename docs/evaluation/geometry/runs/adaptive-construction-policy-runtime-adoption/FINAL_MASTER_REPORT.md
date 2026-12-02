# Báo Cáo Tổng Kết Chiến Dịch: Adaptive Construction Policy & Runtime Adoption

- **Wave ID:** `SESSION2_ADAPTIVE_CONSTRUCTION_POLICY_RUNTIME_ADOPTION`
- **Run ID:** `adaptive-construction-policy-runtime-adoption`
- **Trạng thái kết thúc:** `SESSION2_ADAPTIVE_POLICY_RUNTIME_ADOPTION_REVIEW`
- **Nhánh / Worktree Session 2:** `feat/geometry-model2-development` (`D:\Documents\projects\algo-sim\.superpowers\worktrees\geometry-model2-development`)
- **Commit nền & Commit code/test trước bộ hồ sơ:**
  - Kế thừa: `981aa629a342fa711f8beebe43c7922327edd3ba` (`closed-loop-construction-policy-intelligence`) · Candidate 166 `2864d1fb58693e8dac55649ab5af25cd405be6ff` (`MAIN`, bất biến)
  - Commits 1–4 trên `feat/geometry-model2-development`: `47d47b5a5` (Cycle 0), `6ac9b28cb` (Cycle 1), `489e489f5` (Cycle 2), `264d9a9cac7f0014e41732d6186f589cfd217bab` (Cycle 3)
- **Ngưỡng nhận thức bắt buộc:**
  - `BEST_FOUND_UNDER_DEFINED_BUDGET`
  - `EXTERNAL_PEDAGOGICAL_VALIDATION=NOT_MEASURED`
  - `INDEPENDENT_H1_VALIDATION=NOT_MEASURED`
  - `PRODUCTION_DEPLOYMENT_VERIFIED=NO`

---

## 1. Tóm Tắt Điều Hành & Ba Phán Quyết Tiếp Nhận (§15.M7 / M8)

Chiến dịch thực hiện 4 chu kỳ khép kín (**Cycle 0 → Cycle 3**) nhằm khép hồi quy hậu Plan 1, kiểm chứng độc lập trên dữ liệu mới tách rời hoàn toàn (`ad_fresh_splits.json`), tối ưu đường biên dịch/gói kết quả và phân định rạch ròi ba quyết định tiếp nhận:

| Quyết định | Phán quyết chính thức | Bằng chứng cốt lõi |
|---|---|---|
| **1. Option B Deterministic Planner Upgrade (độc lập)** | **`DETERMINISTIC_PLANNER_UPGRADE_NOT_READY`** | Bảo toàn `1248/1248` cặp single-goal (`0` vi phạm), nhưng chạy **độc lập** cùng `M0`/`V5` gây tăng mở rộng trên multi-goal: `Multi_goal_cohort +14`, `Prospective_75 +18`, `ms_final_eval +18/+16`, `P75_46_mg_cuboid +20/+29` (`13` tăng / `32` giảm / `142` hòa trên `187` ca multi-goal duy nhất vs `V5`). |
| **2. Model 2 Controller Upgrade (`Option C` + `Domain Guard`)** | **`SELECTIVE_ADOPTION_READY`** (opt-in) · `CURRENT_ADAPTIVE_V5_REMAINS_PREFERRED` (mặc định) | Khép triệt để `P75_70_m0_regtri_vol` từ `1 -> 3` plans với `0/0` calls hậu Plan 1 (thay vì `0/130` của guide-all); đạt `0` plan loss trên `15/15` pool arms và toàn bộ 7 cohort dev/historical-diag; bật Domain Guard fail-closed (`9/9` kịch bản F2). Còn `PRODUCT_RUNTIME_WIRING_PENDING` & `IDLE_HOST_RUNTIME_CONFIRMATION_PENDING`. |
| **3. Model Artifact Adoption (`arm_id` & runtime mặc định)** | **`SELECTIVE_ADOPTION_READY`** (khuyến nghị opt-in: **`Arm_C_MS_V1_scoped_OptionB`**, dự phòng **`Arm_D_93d_scoped_OptionB_cap8`**) · **`CURRENT_ADAPTIVE_V5_REMAINS_PREFERRED`** (mặc định) | Cả `Arm_C` (`MS_V1` 83d) và `Arm_D` (`Arm6_DomainAware` 93d, cap8) đạt `0` wrong-served, `10/10` từ chối đúng ca âm/ngoài miền, `90/90` `ad_fresh_representative`, `42/42` `ad_fresh_hard`, `35/35` `ad_fresh_structural_holdout`, `75/75` & `144/144` plans `Prospective_75` (`P75_70=3`), giảm sâu mở rộng (`ad_fresh_hard`: `Arm_C -33.85%` mp1 / `-47.85%` mp3; `Arm_D -23.08%` mp1 / `-31.64%` mp3; `ad_fresh_representative mp1`: `Arm_D -15.82%` với `25W/65T/0L, p=0.000000`). Chưa thay `V5` mặc định vì tải nền `SS1` (`max CPU 94.0% > 15%`), cận trên `CI95` p95 trên `Prospective_75 mp=3` (`1.1175` / `1.1653 > 1.05`) và `PRODUCT_RUNTIME_WIRING_PENDING`. |

**Tất cả Artifact Token hợp lệ:** `POST_FIRST_PLAN_REGRESSION_CLOSED`, `MULTIPLAN_PRESERVATION_VERIFIED`, `GOAL_SCOPED_GUIDANCE_GAIN_VERIFIED`, `DOMAIN_GUARD_VERIFIED`, `NO_ADDITIONAL_TRAINING_REQUIRED_FOR_CURRENT_CANDIDATE`, `PRODUCT_RUNTIME_WIRING_PENDING`, `IDLE_HOST_RUNTIME_CONFIRMATION_PENDING`, `RUNTIME_NON_INFERIORITY_INCONCLUSIVE`, `SELECTIVE_ADOPTION_READY`, `CURRENT_ADAPTIVE_V5_REMAINS_PREFERRED`.

---

## 2. Kết Quả Chi Tiết Theo 4 Chu Kỳ (Cycle 0 → Cycle 3)

### 2.1 Cycle 0 — Tái lập & Đánh giá Option B ([`DETERMINISTIC_PLANNER_UPGRADE_EVALUATION.json`](./DETERMINISTIC_PLANNER_UPGRADE_EVALUATION.json))
- **Comparator historical reproduction:** `6/6` kiểm tra khớp bit-exact trong [`cycle0_comparator_repro_receipt.json`](./receipts/cycle0_comparator_repro_receipt.json).
- **Phase B4 telemetry:** tách biệt `before_p1` và `after_p1` trong [`planner.py`](../../../../../backend/app/simulation/construction/planner.py).
- **Option B standalone ablation:** `1248/1248` cặp single-goal giữ `0` vi phạm bất biến; trên multi-goal (`187` ca duy nhất vs `V5`), `32` ca giảm, `142` hòa, `13` tăng; tổng tăng trên `Multi_goal_cohort (+14)`, `Prospective_75 (+18)`, `ms_final_eval (+18/+16)`, `P75_46_mg_cuboid (+20/+29)` ⇒ phán quyết độc lập: `DETERMINISTIC_PLANNER_UPGRADE_NOT_READY`.

### 2.2 Cycle 1 — Option C & Khép Lỗi Multi-Plan ([`MULTIPLAN_REGRESSION_CLOSURE.json`](./MULTIPLAN_REGRESSION_CLOSURE.json), [`MODEL2_CANDIDATE_SELECTION.json`](./MODEL2_CANDIDATE_SELECTION.json))
- **Root-cause `P75_70_m0_regtri_vol`:** Guide-all legacy gọi `0` lần trước Plan 1 nhưng **`130` lần sau Plan 1** (`0/130`), làm lệch thứ tự nhánh và chạm giới hạn `cand=600`, rớt từ `3` xuống `1` phương án.
- **Khép lỗi với Option C (`goal_scoped_first_plan_only=True`, `rekey_frontier_on_stop=True`):** `P75_70_m0_regtri_vol` khôi phục đúng `3/3` plans (`18a³√2`) ở `e1=2, e=165, c=534` với **`0/0` calls hậu Plan 1** (nhận nhãn `SWITCH_TO_M0_AFTER_FIRST_PLAN`).
- **Tối giản có bằng chứng:** `15/15` pool arms đạt `0` plan losses trên toàn 7 cohort dev/hist-diag; `rekey_frontier_on_stop=True` thắng chặt `False`; `stage_aware_d3_needed = false` nên không chế thêm controller phức tạp hơn.
- **Lựa chọn trên dev:** `#1 Arm_C_MS_V1_scoped_OptionB` (`359/360`, `666 pl`, `8566 exp`) và `#3 Arm_D_scoped_OptionB_cap8` (`359/360`, `664 pl`, `8401 exp`) vượt trội `Arm_A_V5_shipped` (`357/360`, `634 pl`, `10121 exp`) và đối chứng `Arm_A_V5_optC_ctrl` (`357/360`, `662 pl`, `8624 exp`).

### 2.3 Cycle 2 — Độ Phủ Miền, Học Có Điều Kiện & Tối Ưu Thực Thi ([`DOMAIN_COVERAGE_AND_TARGETED_LEARNING_REPORT.json`](./DOMAIN_COVERAGE_AND_TARGETED_LEARNING_REPORT.json), [`PRODUCT_PATH_PARITY_AND_BUNDLE_EFFICIENCY.json`](./PRODUCT_PATH_PARITY_AND_BUNDLE_EFFICIENCY.json))
- **Domain matrix & guard (F1–F7):** Phủ `33` toán tử và `29` goal + `unsupported_goal`; `all_f2_assertions_passed=true` trên 9 kịch bản Domain Guard (`permissive_legacy`, `safe_fallback`, `selective_normalized`); F4 `cl_dev_ext` đạt `46/46`; F5 conflict symmetry trên `S2P_F3_regular_tri_prism_04_00` có `diffs=0` và giảm `-58.5%` exp (`212 -> 88`) trên 12 thực thể live; F6/F7 chốt `NO_ADDITIONAL_TRAINING_REQUIRED_FOR_CURRENT_CANDIDATE` nên bảo toàn nguyên vẹn byte các checkpoint lịch sử.
- **Product-path parity & bundle efficiency (G/H/I/J):**
  - **H1 parity:** `zero_diff_verified=true` (`360/360` dev + `80/80` cross-check).
  - **H2 payload breakdown:** Historical wrapper trung bình `95055.1 B` vs bare bundle `63218.1 B` (chênh ~`23 KB` trường `scene3d` trùng lặp ở wrapper); trên `ad_fresh_representative mp=3`: `mean_bare_bundle_bytes ≈ 63747–63932 B` vs `mean_product_wrapper_bytes ≈ 85558–85747 B`. Lưu ý mức dung lượng không chênh lệch giữa các arm (`< 20 B`).
  - **G3 construction quality:** `24/296` phụ trợ tái sử dụng (`8.11%`), `0` plan trùng lặp trên `105` ca MG.
  - **H5 cache:** Cách ly đạt, `CACHE_VERSION="166"` bất biến.
  - **Option D (`compile_single_verified_plan_payload`):** đạt `90/90` parity nội bộ, thời gian batch first-plan nội bộ `2163.48 ms` (chưa mở external streaming).
  - **J1–J5:** `J1=8/8`, `J2` chứng chỉ căn thức chính xác `2a²√34` với sai số kiểm số học `1.735e-18`, `J3=lfa_nf_04..09`, `J4` nguồn trích xuất `30/30 + 6/6 + 2/2`.

### 2.4 Cycle 3 — Benchmark Độc Lập Mới Tách Rời & Kiểm Chứng Tự Động

- **Fresh splits độc lập ([`fresh_splits_manifest.json`](./manifests/fresh_splits_manifest.json)):** `D:\tmp\axo-session2-adaptive-adoption\splits\ad_fresh_splits.json` (`sha256: 834f3abbcbf02a194d5e4914ee6e718ff09e55f1c9a1198285faffd132fa2fa3`): `ad_fresh_representative=100` (`90` pos + `7` neg + `3` unsup), `ad_fresh_hard=42` (`7×6`), `ad_fresh_structural_holdout=35` (`9+9+9+8`), với **`0` trùng lặp** (ID / signature chính xác / signature chuẩn hóa) với 12 tập lịch sử (`1491` IDs, `731` exact-sig, `422` norm-sig).
- **Bảng Tổng Hợp Benchmark Đối Chứng Matched-Evaluation (`raw_per_case_sha256: f3694e909439baa316460862a7aa7ef1f1b553485162d76325d3d70b0bd4a3cd`, 5 vòng xen kẽ, 3 vòng bundle):**

| Cohort & Mode | Arm | Solved / Refused / WS | Plans | Exp (b1 / tot) | Calls (b1/a1) | p50 ms (b1 / full) | p95 ms (b1 / full) & `r95 [CI95]` vs V5 | Paired Exp vs V5 (W/T/L, p) |
|---|---|---|---|---|---|---|---|---|
| **ad_fresh_rep (`mp=1`)** | `M0_diagnostic` | 90/90 · 10/10 · 0 | 90 | 762 / 762 | 0 (0/0) | 13.68 / 13.72 | 51.12 / 51.14 | — |
| | `Arm_A_V5_shipped` | 90/90 · 10/10 · 0 | 90 | 558 / 558 | 455 (455/0) | 14.99 / 15.05 | 36.62 / 36.65 | — |
| | `Arm_A_V5_optC_ctrl` | 90/90 · 10/10 · 0 | 90 | 583 / 583 | 106 (106/0) | 14.28 / 14.34 | 35.82 / 35.93 (`0.965 [0.8565, 1.0109]`) | +4.55% (0/77/13, p=0.000244) |
| | **`Arm_C_MS_V1_scoped_OptionB`** | 90/90 · 10/10 · 0 | 90 | **514 / 514** | 100 (100/0) | 14.26 / 14.31 | **25.36 / 25.41** (`0.7283 [0.5763, 0.9625]`) | **-8.00% solved** (16/61/13, p=0.711) |
| | **`Arm_D_93d_scoped_OptionB_cap8`** | 90/90 · 10/10 · 0 | 90 | **471 / 471** | 104 (104/0) | 14.31 / 14.35 | **24.11 / 24.16** (`0.7095 [0.5576, 0.9257]`) | **-15.82% solved** (25/65/0, p=0.000000) |
| **ad_fresh_rep (`mp=3`)** | `M0_diagnostic` | 90/90 · 10/10 · 0 | 185 | 762 / 1195 | 0 (0/0) | 14.04 / 23.98 | 59.44 / 84.07 | — |
| | `Arm_A_V5_shipped` | 90/90 · 10/10 · 0 | 185 | 558 / 1195 | 455 (455/0) | 15.40 / 26.30 | 35.41 / 92.91 | — |
| | `Arm_A_V5_optC_ctrl` | 90/90 · 10/10 · 0 | 185 | 583 / 1165 | 126 (106/20) | 14.38 / 24.37 | 34.34 / 87.30 (`0.8699 [0.8026, 1.0341]`) | -2.53% tot (5/85/0, p=0.0625) |
| | **`Arm_C_MS_V1_scoped_OptionB`** | 90/90 · 10/10 · 0 | 185 | **514 / 1120** | 105 (100/5) | 14.53 / 25.48 | **27.57 / 80.09** (`0.7921 [0.6691, 0.9794]`) | -6.32% tot (5/85/0, p=0.0625) |
| | **`Arm_D_93d_scoped_OptionB_cap8`** | 90/90 · 10/10 · 0 | 185 | **471 / 1100** | 109 (104/5) | 13.92 / 25.42 | **25.05 / 77.07** (`0.7620 [0.6397, 0.9719]`) | **-8.00% tot** (10/80/0, p=0.001953) |
| **ad_fresh_hard (`mp=1`)** | `M0_diagnostic` | 42/42 · 0/0 · 0 | 42 | 612 / 612 | 0 (0/0) | 24.43 / 24.48 | 64.55 / 64.61 | — |
| | `Arm_A_V5_shipped` | 42/42 · 0/0 · 0 | 42 | 390 / 390 | 348 (348/0) | 25.43 / 25.51 | 59.76 / 59.81 | — |
| | `Arm_A_V5_optC_ctrl` | 42/42 · 0/0 · 0 | 42 | 420 / 420 | 132 (132/0) | 19.82 / 19.88 | 47.06 / 47.09 (`0.7875 [0.6883, 1.1258]`) | +7.69% (12/24/6, p=0.238) |
| | **`Arm_C_MS_V1_scoped_OptionB`** | 42/42 · 0/0 · 0 | 42 | **258 / 258** | 102 (102/0) | 23.74 / 23.80 | **31.39 / 31.44** (`0.5253 [0.4546, 0.7690]`) | **-33.85%** (30/12/0, p=0.000000) |
| | **`Arm_D_93d_scoped_OptionB_cap8`** | 42/42 · 0/0 · 0 | 42 | **300 / 300** | 114 (114/0) | 22.78 / 22.83 | 42.62 / 42.67 (`0.7133 [0.6548, 0.8733]`) | **-23.08%** (24/18/0, p=0.000000) |
| **ad_fresh_hard (`mp=3`)** | `M0_diagnostic` | 42/42 · 0/0 · 0 | 126 | 612 / 1518 | 0 (0/0) | 26.25 / 60.94 | 66.70 / 179.97 | — |
| | `Arm_A_V5_shipped` | 42/42 · 0/0 · 0 | 126 | 390 / 1536 | 348 (348/0) | 26.46 / 63.77 | 60.26 / 184.10 | — |
| | `Arm_A_V5_optC_ctrl` | 42/42 · 0/0 · 0 | 126 | 420 / 936 | 216 (132/84) | 21.14 / 60.15 | 47.87 / 123.47 (`0.6707 [0.5394, 0.7903]`) | -39.06% (18/24/0, p=0.000008) |
| | **`Arm_C_MS_V1_scoped_OptionB`** | 42/42 · 0/0 · 0 | 126 | **258 / 801** | 191 (102/89) | 24.82 / 59.28 | **33.51 / 122.38** (`0.6647 [0.4784, 0.7780]`) | **-47.85%** (24/18/0, p=0.000000) |
| | **`Arm_D_93d_scoped_OptionB_cap8`** | 42/42 · 0/0 · 0 | 126 | **300 / 1050** | 186 (114/72) | 24.87 / 60.43 | 44.00 / 145.71 (`0.7915 [0.6760, 0.9242]`) | **-31.64%** (24/18/0, p=0.000000) |
| **ad_fresh_struct (`mp=1`/`3`)** | All 5 arms | 35/35 · 0/0 · 0 | 35 | 129 / 129 | V5=94, OptC/C/D=**0** | ~7.3–7.95 | `Arm_D` ~14.16/13.83 (~8-10% faster) | 0.0% (0/35/0, p=1.0) |
| **Prospective_75 (`mp=1`)** | `Arm_A_V5_shipped` | 75/75 · 0/0 · 0 | 75 | 392 / 392 | 250 (250/0) | 11.60 / 11.66 | 42.25 / 42.30 | — |
| | `Arm_A_V5_optC_ctrl` | 75/75 · 0/0 · 0 | 75 | 389 / 389 | 35 (35/0) | 11.14 / 11.20 | 37.39 / 37.43 (`0.8848 [0.6317, 1.0209]`) | -0.77% (5/67/3, p=0.727) |
| | **`Arm_C_MS_V1_scoped_OptionB`** | 75/75 · 0/0 · 0 | 75 | **293 / 293** | 20 (20/0) | 11.22 / 11.24 | 40.18 / 40.25 (`0.9508 [0.5278, 1.1965]`) | -25.26% (9/63/3, p=0.146) |
| | **`Arm_D_93d_scoped_OptionB_cap8`** | 75/75 · 0/0 · 0 | 75 | **296 / 296** | 18 (18/0) | 11.20 / 11.27 | 39.83 / 39.88 (`0.9427 [0.6317, 1.2105]`) | -24.49% (8/64/3, p=0.227) |
| **Prospective_75 (`mp=3`)** | `Arm_A_V5_shipped` | 75/75 · 0/0 · 0 | **144** | 392 / 1732 | 250 (250/0) | 11.88 / 29.99 | 45.96 / 423.88 | — |
| | `Arm_A_V5_optC_ctrl` | 75/75 · 0/0 · 0 | **144** | 389 / 1748 | 116 (35/81) | 10.88 / 30.57 | 35.75 / 438.32 (`full 1.0341 [0.7324, 1.1406]`) | +0.92% (1/73/1, p=1.0) |
| | `Arm_C_MS_V1_scoped_OptionB` | 75/75 · 0/0 · 0 | **144** | 293 / 1784 | 42 (20/22) | 11.11 / 30.91 | 36.12 / 463.18 (`p1 0.7859`, **`full 1.0927 [0.7487, 1.1175]`**) | +3.00% (2/72/1, p=1.0) |
| | `Arm_D_93d_scoped_OptionB_cap8` | 75/75 · 0/0 · 0 | **144** | 296 / 1784 | 31 (18/13) | 10.95 / 30.31 | 34.40 / 464.45 (`p1 0.7486`, **`full 1.0957 [0.6913, 1.1653]`**) | +3.00% (2/72/1, p=1.0) |

- **Complete Bundle Compile (`mp=3`, 3 rounds, 0 trùng plan):**
  - `ad_fresh_representative` (`90` ca / `185` plans): `V5_shipped` `p50=49.051 ms`, `p95=146.24 ms`; `V5_optC` `45.910 / 131.183 ms` (`0.8970 [0.8695, 0.9911]`); **`Arm_C`** **`45.519 / 118.609 ms`** (`0.8111 [0.7450, 1.0098]`); **`Arm_D`** **`47.295 / 118.958 ms`** (`0.8134 [0.7421, 0.9703]`).
  - `Prospective_75` (`75` ca / `144` plans): `V5_shipped` `p50=52.324 ms`, `p95=442.182 ms`; `Arm_C` `52.728 / 470.834 ms` (`e2e_p95_ratio=1.0648 [0.7246, 1.0886]`); `Arm_D` `53.108 / 479.842 ms` (`1.0852 [0.6241, 1.1495]`).
- **Isolated Subprocess Probes (`ad_fresh_representative mp=3`):**
  - `M0`: load `0.001 ms`, RSS `96.67 MB`, search `3085.35 ms` (`59.961 pl/s`), bundle `4082.09 ms`.
  - `V5`: load `4.456 ms`, RSS `96.66 MB`, search `3572.72 ms` (`51.781 pl/s`), bundle `5227.69 ms`.
  - `Arm_C` (`MS_V1`): load `1.751 ms`, RSS `96.28 MB`, search `2891.79 ms` (`63.974 pl/s`), bundle `4210.92 ms`, max cache `topo=3, goal=1`.
  - `Arm_D` (`93d cap8`): load `2.395 ms`, RSS `96.67 MB`, search `2730.48 ms` (`67.754 pl/s`), bundle `3965.60 ms`, max cache `topo=3, goal=1`.
- **Product Engine Parity (`product_engine_parity_mp3`, `SEARCH_ENGINES["optimized"]`):** Cả 5 arm đều khớp chính xác số phương án trên đường engine sản phẩm (`185/185` trên `ad_fresh_representative`, `142/142` trên `Prospective_75`, `0` wrong-served, `0` plan loss so với `M0`/`V5`).
- **Kiểm chứng Tự Động ([`AUTOMATED_GEOMETRY_VALIDATION.json`](./AUTOMATED_GEOMETRY_VALIDATION.json)):**
  - `smoke=22/22`, `prop_base=222/222`, `prop_c3=36/36`, `meta_base=140/140`, `meta_c3=16/16`, `mutation=22/22 (kill_score=1.0)`, `historical=701 [665+12+24] & vi138 [114/115+23/23, 184/184]`, `scene3d_historical_211=211/211`, `Prospective_75=75/75 & 144/144 (P75_70=3)`, `S2_48=34+14`, `Bridged_D144=82+6`.
  - Pytest suites trong AGV: `campaign_new=91`, `session2_construction=1138`, `v2_integrity=17 (+1 desel)`, `non_freeze=50`, `router_hybrid_cache=71`, `docs_arch=64`; cùng suite độc lập `test_adaptive_policy_runtime_adoption.py` (`15 passed`), `freeze_exit=0`, `cache_exit=0`.

---

## 3. Phần I — Giải Đáp 8 Câu Hỏi Nghiên Cứu Khoa Học (§17)

Phân định rành mạch 5 lớp bằng chứng: **[Proof]** (chứng chỉ Exact Kernel & `0 wrong_served`), **[Preference]** (trọng số tuyến tính Model 2 & logit), **[Trace]** ([`scientific_adaptive_adoption_traces.json`](./traces/scientific_adaptive_adoption_traces.json)), **[Counterfactual]** (ablation đối chứng), và **[Quality Proxy]** (số bước, tỷ lệ tái sử dụng phụ trợ, chống trùng).

1. **Vì sao một learned policy có chất lượng ranking tốt vẫn có thể tạo search regression?**
   - *[Counterfactual + Trace]* Trên `P75_70_m0_regtri_vol`, policy tốt trên ranking vẫn gọi lặp lại `130` lần **sau Plan 1** (`Ctrl_MS_V1_guide_all`), làm nhiễu ưu tiên mở rộng trong hàng đợi tìm đa phương án, chạm trần `cand=600` ở trạng thái chưa giải hết biến thể và rớt từ `3` xuống `1` phương án (`167` vs `165` exp). Ranking cục bộ đúng cho đường đi đầu không đồng nghĩa tối ưu cho bao phủ nhiều phương án dưới ngân sách hữu hạn.
2. **Sự phối hợp giữa symbolic goal-directed search và learned action preference ảnh hưởng thế nào đến quá trình sinh chuỗi dựng?**
   - *[Proof + Trace]* Kernel ký hiệu quyết định tập phép dựng hợp lệ và xác minh chứng chỉ hình học (do đó mọi arm đều đạt `0 wrong_served`, `10/10` từ chối chuẩn xác ca `AD_REP` âm/ngoài miền); Model 2 chỉ đóng vai trò xếp hạng mềm giữa `>= 2` nhánh hợp lệ, cắt mở rộng dư thừa (`AD_HARD_MG_PR4_SKEWVOL_00`: `M0=21 -> Arm_C=7` exp tới Plan 1, tổng `90 -> 19` exp; `272 -> 36` cand).
3. **Khi nào learned guidance có ích trước và sau phương án đầu tiên?**
   - *[Trace + Counterfactual]* **Trước Plan 1:** cực kỳ hiệu quả trên bài toán nhiều rẽ nhánh phức tạp (`ad_fresh_hard mp=1`: `Arm_C` giảm `-33.85%`, `p95` `59.76 -> 31.39 ms`; `ad_fresh_representative mp=1`: `Arm_D` giảm `-15.82%`). **Sau Plan 1:** trên bài **single-goal**, gọi tiếp gần như vô ích thậm chí hại (`P75_70` từ `3 -> 1`), nên Option C dừng hẳn (`0` call sau Plan 1 trên `P75_70`, `AD_REP_CMPLX_DIH_00`).
4. **Goal-scoped guidance có cải thiện hiệu quả multi-plan không?**
   - *[Counterfactual + Trace]* Có, nhờ cho phép policy định hướng có giới hạn ngay khi mục tiêu chưa hoàn tất đồng thời chặn nhiễu ở biến thể single-goal. Bằng chứng trực tiếp: trên `ad_fresh_hard mp=3`, `Arm_C` giảm **`-47.85%`** mở rộng (`1536 -> 801`), `p95` `184.10 -> 122.38 ms`; trên `ad_fresh_representative mp=3`, `Arm_D` giảm `-8.00%` mở rộng (`1187 -> 1092` trên ca giải được, `10W/80T/0L, p=0.001953`) trong khi giữ nguyên `185/185` plans và `144/144` plans `Prospective_75`.
5. **Domain-aware representation có cải thiện generalization không?**
   - *[Trace + Ablation]* `Arm6_DomainAware_93d` (`Arm_D`) với `10` chiều ngữ nghĩa miền giúp tổng quát tốt hơn trên phân phối tổng hợp `ad_fresh_representative` (`mp1 -15.82%`, `0` losses `25W/65T/0L`; `mp3 -8.00%`, `10W/80T/0L`), đồng thời `Domain Guard` skip an toàn các trạng thái ngoài miền (`AD_REP_H1_SEC_00`: `1` skip `out_of_trained_domain`, `e=2`, giữ nguyên kết quả `8a`) thay vì ép dự đoán sai. Trên `ad_fresh_hard` rất sâu đa mục tiêu, `MS_V1` (`Arm_C`) lại nhỉnh hơn (`-47.85%` vs `-31.64%` mp3).
6. **Có cần Model 2 tham gia mọi quyết định hình học không?**
   - *[Trace]* Không. Phần lớn bước tìm là quyết định đơn nhánh (`below_min_valid_children`) hoặc kết thúc 1 bước (`immediate_1step_goal_solved`) hoặc sau Plan 1 single-goal. Trên `ad_fresh_structural_holdout` (35 ca), Option C + gate đã bỏ qua toàn bộ **`86/86`** lời gọi (`0` policy calls so với `94` của `V5`), đạt `p95` nhanh hơn ~8–10% với cùng `129` exp; trên `ad_fresh_representative mp=1`, tổng calls giảm từ `455` xuống `100` (`Arm_C`) / `104` (`Arm_D`).
7. **Learned policy thực sự đóng góp bao nhiêu so với deterministic improvements?**
   - *[Counterfactual]* So sánh trực tiếp `Arm_C` / `Arm_D` với đối chứng `Arm_A_V5_optC_ctrl` (cùng bật chính xác Option C controller nhưng giữ trọng số cũ / không dùng bản học `MS_V1`/`93d`):
     - `ad_fresh_representative mp=1`: `Arm_A_V5_optC_ctrl` = `583` (`575` solved, tệ hơn V5 `+4.55%`), trong khi `Arm_C` = **`514` (`-69` learned delta)** và `Arm_D` = **`471` (`-112` learned delta)**!
     - `ad_fresh_representative mp=3`: `Arm_C` đạt **`-45`**, `Arm_D` đạt **`-65`** learned delta so với `optC_ctrl`.
     - `ad_fresh_hard mp=1`: `optC_ctrl` = `420`, còn `Arm_C` = **`258` (`-162` learned delta)**, `Arm_D` = **`300` (`-120` learned delta)**.
     - `ad_fresh_hard mp=3`: `Arm_C` đạt **`-135`** learned delta so với `optC_ctrl` (`801` vs `936`).
     - `Prospective_75 mp=1`: `Arm_C` đạt **`-96`**, `Arm_D` đạt **`-93`** learned delta (`293/296` vs `389`).
8. **Chi phí inference có được bù đắp bằng lợi ích tìm kiếm và construction runtime không?**
   - *[Trace + Probe]* Trong isolated subprocess probe trên `ad_fresh_representative mp=3`: load `V5` `4.456 ms` vs `Arm_C` `1.751 ms` & `Arm_D` `2.395 ms`; **tổng search wall-time** giảm từ `3572.72 ms` (`V5`, `51.781 pl/s`) xuống `2891.79 ms` (`Arm_C`, `63.974 pl/s`) và `2730.48 ms` (`Arm_D`, **`67.754 pl/s`**), **complete bundle wall-time** giảm từ `5227.69 ms` xuống `4210.92 ms` (`Arm_C`) và `3965.60 ms` (`Arm_D`). Trong benchmark ghép round trên `ad_fresh_representative mp=3` complete bundle, `p95` giảm từ `146.24 ms` xuống `118.61 ms` (`Arm_C`) / `118.96 ms` (`Arm_D`). Trên `Prospective_75 mp=3` dưới tải nền CPU `94%`, chi phí inference tuy nhỏ (`~32–34 ms` tổng 75 ca) vẫn chưa đủ tạo lợi thế tail `p95` trước nhiễu hệ điều hành (`full p95 ratio = 1.0927 / 1.0957`), nên Gate M4 còn `INCONCLUSIVE` chờ máy nhàn rỗi.

**9 Lớp Scientific Traces (`traces/scientific_adaptive_adoption_traces.json`):**
1. *Single-goal success:* `AD_REP_SIMPLE_RPYR_00` (`1001a³/3`, `e1=3, pc=0/0, sk=2`).
2. *Complex single-goal alternatives:* `AD_REP_CMPLX_DIH_00` (`90°`, `3` plans, `Arm_C pc=1/0, sk=3` vs `V5 pc=5/0`).
3. *Multi-goal prerequisite reuse:* `AD_REP_MG_DIH_VOL_00` (`90°`, `3` plans, `Arm_D e=20, c=26` vs `M0/V5 e=35, c=53`).
4. *Policy-assisted search:* `AD_HARD_MG_PR4_SKEWVOL_00` (`899a√1802/1802`, `3` plans, `Arm_C e1=7, e=19, c=36` vs `M0 e1=21, e=90, c=272` & `V5 e=90, c=275`).
5. *Policy-skip decisions:* `AD_REP_CMPLX_DIH_00` (`Arm_C`, dừng sau P1) và `AD_HARD_MG_PR4_SKEWVOL_00` (`Arm_D cap8`, `pc=3/0, sk=15`).
6. *Out-of-domain fallback:* `AD_REP_H1_SEC_00` (`8a`, skip `out_of_trained_domain=1`); `AD_REP_MIXED_INTDP_00` (`119a√2/26`, safe & selective normalized); `AD_HARD_MG_PR4_SKEWVOL_00` tight-budget M0 fallback (`SEARCH_RESOURCE_LIMIT`).
7. *Post-first-plan regression closure:* `P75_70_m0_regtri_vol` (`18a³√2`, `Ctrl` 1 plan vs `Arm_C/Arm_D` khôi phục `3/3` plans với `0/0` calls hậu Plan 1).
8. *Negative results:* `Option B standalone` (`13/187` ca MG tăng) & counterfactual `AD_HARD_MG_PR3_DISTVOL_00` (`31a`, `3` plans, cả V5/C/D hòa `e1=4, e=10, c=12`).
9. *Independent structural generalization:* `AD_SH_SHEAR_PR_00` (Gram metric lệch `299a√21794/3846`, `e=3, c=2`, `Arm_C/D 0/0` calls).

---

## 4. Phần II — Trả Lời 40 Câu Hỏi Nghiệm Thu Cuối Chiến Dịch (§21: `Q1`–`Q40`)

### Nhóm A: Planner (`Q1`–`Q4`)
- **Q1. Option B có lợi ích độc lập không?** Có lợi cho một phần bài toán (`32/187` ca multi-goal giảm mở rộng khi so với V5, ví dụ `ms_dev_F8_regular_square_pyramid_005 -26 exp`), nhưng lợi ích không đồng đều.
- **Q2. Có gây regression single-goal hoặc multi-goal không?** Single-goal: **Không** (`1248/1248` cặp `0` vi phạm). Multi-goal: **Có**, gây hồi quy mở rộng khi chạy độc lập trên `Multi_goal_cohort +14`, `Prospective_75 +18`, `ms_final_eval +18/+16`, `P75_46_mg_cuboid +20/+29` (`13/187` ca tăng).
- **Q3. Có đủ điều kiện tích hợp Option B riêng không?** **Không** (`DETERMINISTIC_PLANNER_UPGRADE_NOT_READY`). Chỉ đạt lợi ích an toàn khi ghép cặp cùng `Option C` controller.
- **Q4. Có bảo toàn dynamic construction không?** **Có.** Toán tử dựng động, chứng chỉ chính xác, kiểm tra Smoke `22/22`, Property `222+36`, Metamorphic `140+16`, Mutation `22/22` đều PASS với `0 wrong_served`.

### Nhóm B: Model 2 Intelligence (`Q5`–`Q11`)
- **Q5. Goal-count-scoped guidance có khép lỗi `P75_70` không?** **Có.** `P75_70_m0_regtri_vol` trở về `3/3` plans (`18a³√2`) ở `e=165, c=534` với `0/0` calls hậu Plan 1.
- **Q6. Có cần stage-aware controller phức tạp hơn không?** **Không** (`stage_aware_d3_needed = false`). `Option C` (`goal_scoped_first_plan_only` + `rekey_frontier_on_stop=True` + `post_first_plan_max_calls`) đã đạt `0` plan loss across `15/15` pool arms.
- **Q7. Model 2 có còn gọi quá nhiều sau Plan 1 không?** **Không.** Trước đây `Ctrl` gọi `0/130` trên `P75_70`; với Option C trên `ad_fresh_representative mp=3`, calls hậu Plan 1 chỉ còn `5` trên 90 ca (`Arm_C: 100/5`, `Arm_D: 104/5`), và trên `Prospective_75 mp=3` giảm từ `81` (`optC_ctrl`) xuống `22` (`Arm_C`) và `13` (`Arm_D`).
- **Q8. Những quyết định nào cần tiếp tục learned guidance?** Các nút rẽ nhánh có `>= 2` toán tử ứng viên hợp lệ (`cand_ops >= min_candidates=2`), đặc biệt trước Plan 1 hoặc trong mục tiêu con còn dở trên bài hình học đa mục tiêu/khó (`ad_fresh_hard`).
- **Q9. Những quyết định nào nên chuyển về M0?** Trạng thái có `< 2` nhánh hợp lệ (`below_min_valid_children`), mục tiêu giải ngay 1 bước (`immediate_1step_goal_solved`), sau Plan 1 của bài single-goal (`goal_scoped_first_plan_only`), hoặc nút ngoài miền huấn luyện (`out_of_trained_domain`).
- **Q10. MS-V1 hay 93d phù hợp hơn khi dùng cùng controller?** Tùy ưu tiên workload nhưng **`Arm_C` (`MS_V1`)** là khuyến nghị opt-in chính (đứng `#1` dev, vượt trội mạnh trên bài khó `-33.85% / -47.85%` mp1/mp3 và `p95` thấp hơn trên hard); **`Arm_D` (`93d cap8`)** mạnh hơn trên `ad_fresh_representative mp=1` (`-15.82%`, `0` losses) và tốc độ probe cao nhất (`67.754 pl/s`).
- **Q11. Learned contribution thực tế là bao nhiêu?** Rõ rệt khi tách khỏi Option C (`optC_ctrl`): trên `ad_fresh_representative mp=1` giảm `-69` (`Arm_C`) / `-112` (`Arm_D`) exp; trên `ad_fresh_hard mp=1` giảm `-162` (`Arm_C`) / `-120` (`Arm_D`) exp; trên `ad_fresh_hard mp=3` `Arm_C` giảm `-135` exp; trên `Prospective_75 mp=1` giảm `-96` (`Arm_C`) / `-93` (`Arm_D`) exp.

### Nhóm C: Learning (`Q12`–`Q16`)
- **Q12. Có cần huấn luyện thêm không?** **Không** (`NO_ADDITIONAL_TRAINING_REQUIRED_FOR_CURRENT_CANDIDATE`, mục F6/F7).
- **Q13. Những miền nào còn thiếu meaningful decision coverage?** Các trạng thái hiếm / ngoài phân phối cốt lõi đã được phủ ánh xạ trong `DOMAIN_COVERAGE_AND_TARGETED_LEARNING_REPORT.json` (`33` ops, `29` goals), nổi bật là một số trạng thái hiếm kiểu `H1_SEC` / `curved` bị Domain Guard đánh dấu `out_of_trained_domain` thay vì ép học từ ít mẫu nhiễu.
- **Q14. Domain guard có xử lý đúng mixed-domain states không?** **Có.** `9/9` assertions F2 (`all_f2_assertions_passed=true`) xác nhận cả `safe_fallback` và `selective_normalized` xử lý an toàn trên `AD_REP_MIXED_INTDP_00` (`GOAL_VERIFIED`, `119a√2/26`).
- **Q15. Remaining feature conflict có ảnh hưởng thực tế không?** **Không ảnh hưởng.** Kiểm chứng F5 trên `S2P_F3_regular_tri_prism_04_00` cho `diffs=0` và giảm `-58.5%` exp (`212 -> 88`) trên 12 thực thể live.
- **Q16. Nếu có training, gain có vượt data-matched control không?** Không chạy vòng train mới vì F6/F7 kết luận không cần train thêm (`NOT_APPLICABLE_NO_RETRAIN`, giữ nguyên checkpoint đã đóng băng trong `closed-loop-construction-policy-intelligence`).

### Nhóm D: Performance (`Q17`–`Q25`)
- **Q17. First verified plan latency thay đổi thế nào?** Cải thiện đồng loạt trên `ad_fresh_representative` (`p95`: `V5 36.62 ms -> Arm_C 25.36 ms / Arm_D 24.11 ms` ở mp1; `35.41 -> 27.57 / 25.05 ms` ở mp3), `ad_fresh_hard` (`p95`: `59.76 -> 31.39 / 42.62 ms`), `Prospective_75 mp=3` (`p95` trước Plan 1: `45.96 -> 36.12 / 34.40 ms`).
- **Q18. Full multi-plan latency thay đổi thế nào?** Trên `ad_fresh_representative mp=3` giảm từ `92.91 ms` xuống `80.09 ms` (`Arm_C`) / `77.07 ms` (`Arm_D`); trên `ad_fresh_hard mp=3` giảm từ `184.10 ms` xuống `122.38 ms` / `145.71 ms`. Riêng trên `Prospective_75 mp=3` dưới tải nền CPU `94%`, `p95` ở `463.18 / 464.45 ms` so với `423.88 ms` (`V5`).
- **Q19. Complete construction bundle latency thay đổi thế nào?** Trên `ad_fresh_representative mp=3`, `p95` giảm từ `146.24 ms` (`V5`) xuống **`118.61 ms`** (`Arm_C`, ratio `0.8111`) và **`118.96 ms`** (`Arm_D`, ratio `0.8134 [0.7421, 0.9703]`); trên `Prospective_75 mp=3`, `p50 ~52.7–53.1 ms` vs `52.32 ms`, `p95 ~470.8–479.8 ms` vs `442.18 ms`.
- **Q20. Search expansions và candidate evaluations thay đổi thế nào?** Giảm mạnh trên bài khó (`ad_fresh_hard`: `1536 exp / 3648 cand` ở V5 → **`801 exp / 1395 cand`** ở `Arm_C`, **`1050 exp / 2046 cand`** ở `Arm_D`) và trên `ad_fresh_representative` (`Arm_D`: `558 -> 471` mp1; `1195 -> 1100` mp3).
- **Q21. Policy calls trước/sau Plan 1 thay đổi thế nào?** Trên `ad_fresh_representative mp=3`: `V5 = 455 (455/0)` → `Arm_C = 105 (100/5)` (skip `383`), `Arm_D = 109 (104/5)` (skip `369`). Trên `ad_fresh_structural_holdout`: `94 -> 0` (skip `86`).
- **Q22. CPU/RAM/throughput thay đổi thế nào?** Isolated probes (`ad_fresh_representative mp=3`): Peak RSS ổn định `~96.28–96.67 MB` (không rò rỉ bộ nhớ, cache `topo<=3, goal<=1`), throughput tăng từ **`51.781 pl/s`** (`V5`) lên **`63.974 pl/s`** (`Arm_C`) và **`67.754 pl/s`** (`Arm_D`).
- **Q23. Payload chênh lệch có làm benchmark không tương đương không?** **Không.** Dung lượng trung bình giữa các arm gần như đồng nhất (`mean_bare_bundle_bytes` `63747–63932 B` trên `ad_fresh_rep`, `52813.3–52813.5 B` trên `Prospective_75`; `mean_product_wrapper_bytes` chênh ~22–23 KB đồng đều cho mọi arm do lặp top-level `scene3d`, không thiên lệch giữa các arm).
- **Q24. Idle-host confirmation đã đạt chưa?** **Chưa.** CPU tải nền max `94.0%`, mean `60.2%`, min `40.0%` và phát hiện `llama-server.exe` của SS1 (`idle_host_qualified=false`, yêu cầu `<= 15.0%`).
- **Q25. Có đủ bằng chứng runtime non-inferiority không?** **Chưa kết luận (`RUNTIME_NON_INFERIORITY_INCONCLUSIVE`)** do tải nền không đạt chuẩn idle-host và cận trên `CI95` của `Prospective_75 mp=3` (`1.1175` / `1.1653`) vượt margin `1.05`.

### Nhóm E: Correctness (`Q26`–`Q31`)
- **Q26. Có wrong-served hoặc false acceptance mới không?** **Không (`0` wrong_served, `0` false refusals)** across toàn bộ cohorts đối chứng và bộ kiểm thử.
- **Q27. `Prospective_75` có bảo toàn `144` verified plans theo contract không?** **Có (`144/144` across cả 5 arms, `75/75` solved, `P75_70 == 3`).**
- **Q28. Có per-case plan loss trên corpus khác không?** **Không (`0` plan loss** trên `ad_fresh_representative` `185/185`, `ad_fresh_hard` `126/126`, `ad_fresh_structural_holdout` `35/35`, `15/15` pool arms trên 7 dev/hist-diag cohorts, và historical `701` + `vi138` `184/184`).
- **Q29. Construction quality có được bảo toàn không?** **Có.** `G3` reuse `24/296` aux (`8.11%`), `0` plan trùng lặp trong `105` MG và toàn bộ complete bundle; `scene3d_historical_211 = 211/211`.
- **Q30. `H1/H2/H3` và exact radical witnesses có còn đúng không?** **Có.** `H1/H2/H3` kiểm toán qua `J3` (`lfa_nf_04..09`), và `J2` chứng minh căn thức `2a²√34` với sai số đối chiếu số học `1.735e-18`.
- **Q31. Source provenance có được bảo toàn không?** **Có.** `J4` đạt `30/30 + 6/6 + 2/2` provenance chính xác và `0` vi phạm ở cổng Source Gate.

### Nhóm F: Adoption (`Q32`–`Q40`)
- **Q32. Có nên tích hợp deterministic upgrade riêng không?** **Không** (`DETERMINISTIC_PLANNER_UPGRADE_NOT_READY`).
- **Q33. Có nên thay controller của V5 không?** **Có thể kích hoạt dạng opt-in** (`SELECTIVE_ADOPTION_READY`), chưa thay mặc định trước khi hoàn tất `PRODUCT_RUNTIME_WIRING_PENDING` và idle-host confirmation.
- **Q34. Có đủ evidence selective adoption của `MS-V1` hoặc `93d` không?** **Có (`SELECTIVE_ADOPTION_READY`)** — khuyến nghị chính opt-in là **`Arm_C_MS_V1_scoped_OptionB`** (`MS_V1`), kèm phương án phụ **`Arm_D_93d_scoped_OptionB_cap8`**.
- **Q35. Có đủ evidence đề xuất thay V5 mặc định không?** **Không (`CURRENT_ADAPTIVE_V5_REMAINS_PREFERRED`)** vì còn 3 blockers tại `Q38`.
- **Q36. Shared contracts nào cần phối hợp?** Nối opt-in trong [`integration.py`](../../../../../backend/app/simulation/construction/integration.py), đồng bộ `CACHE_VERSION`/`cache_identity.lock.json` nếu thay đổi envelope phục vụ, tinh gọn trường `scene3d` trùng ~23 KB trên wrapper với `backend/app/ai/**` + `frontend/**`, và kết nối streaming cho Option D khi sẵn sàng.
- **Q37. First-plan delivery đã sẵn sàng ở mức internal contract chưa?** **Có.** `compile_single_verified_plan_payload` tại [`presentation_adapter.py`](../../../../../backend/app/simulation/construction/presentation_adapter.py) đạt `90/90` parity nội bộ (`2163.48 ms` batch first-plan), sẵn sàng ở mức nội bộ nhưng chưa bật external streaming.
- **Q38. Những blocker nào còn tồn tại?** (1) `IDLE_HOST_RUNTIME_CONFIRMATION_PENDING` (max CPU `94.0%`, phát hiện `SS1 llama-server`), (2) `RUNTIME_NON_INFERIORITY_INCONCLUSIVE` (`Prospective_75 mp=3` `CI95` cận trên `> 1.05`), (3) `PRODUCT_RUNTIME_WIRING_PENDING`.
- **Q39. Model 1, SS1 và Candidate 166 có được bảo toàn không?** **Có hoàn toàn:** `MAIN` (`2864d1fb58693e8dac55649ab5af25cd405be6ff`), `SS1`, `backend/app/ai/**`, `registry.py`, `integration.py`, `CACHE_VERSION="166"`, `EVALUATION_CANDIDATE.json`, và các artifact lịch sử `V5/V6/MS_V1/Arm6_93d` giữ nguyên từng byte.
- **Q40. Phiên bản nào nên được đề xuất cho integration checkpoint tiếp theo?** Giữ **`Arm_A_V5_shipped`** làm mặc định an toàn hiện tại; đóng gói **`Arm_C_MS_V1_scoped_OptionB`** (kèm tùy chọn **`Arm_D_93d_scoped_OptionB_cap8`**) làm ứng viên **selective opt-in** cho cửa sổ tích hợp phối hợp tiếp theo sau khi xác nhận lại Gate M4 trên máy nhàn rỗi (`CPU <= 15%`).

---

*Hồ sơ liên quan:* [MODEL2_ADOPTION_DECISION.json](./MODEL2_ADOPTION_DECISION.json) · [MATCHED_RUNTIME_AND_MULTIPLAN_PERFORMANCE.json](./MATCHED_RUNTIME_AND_MULTIPLAN_PERFORMANCE.json) · [AUTOMATED_GEOMETRY_VALIDATION.json](./AUTOMATED_GEOMETRY_VALIDATION.json) · [SESSION2_INTEGRATION_HANDOFF.md](./SESSION2_INTEGRATION_HANDOFF.md) · [scientific_adaptive_adoption_traces.json](./traces/scientific_adaptive_adoption_traces.json).
