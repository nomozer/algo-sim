# BÁO CÁO TỔNG KẾT CHIẾN DỊCH SESSION 2 — CLOSED-LOOP CONSTRUCTION POLICY INTELLIGENCE

- **Chủ đề khoa học (Việt / Anh):**
  - *Tiếng Việt:* “Phương pháp tự động sinh chuỗi bước dựng hình không gian 3D dựa trên lập kế hoạch hướng mục tiêu và kiến trúc Neuro-Symbolic.”
  - *Tiếng Anh:* “Automatic Generation of 3D Geometric Construction Sequences Using Goal-Directed Neuro-Symbolic Planning.”
- **Run ID:** `closed-loop-construction-policy-intelligence`
- **Nhánh / Worktree:** `feat/geometry-model2-development` (`.superpowers/worktrees/geometry-model2-development`)
- **Ancestry:** `06bc48a7c79767918788e34971f69ed08cd2805c` (kế thừa `learnable-multi-step-construction-intelligence` và Candidate 166 `EVALUATION_CANDIDATE.json`, `CACHE_VERSION = "166"`)
- **Ràng buộc thực thi:** `ALLOW_LIVE_AI = "0"` (`0` API Gemini/LLM call), không chạm `MAIN`, `SS1` (`AxoV9`), `backend/app/ai/**`, `registry.py`, `frontend/**`.
- **Phán quyết chấp nhận chính thức:** **`KEEP_ARM_C_RUNTIME_ADAPTIVE_V5_AS_SHIPPED_DEFAULT`** (kèm khuyến nghị tách Option B deterministic upgrade & giả thuyết Option C goal-count-scoped cho chu kỳ sau).
- **Giới hạn nhận thức luận bắt buộc:** `BEST_FOUND_UNDER_DEFINED_BUDGET` · `EXTERNAL_PEDAGOGICAL_VALIDATION = NOT_MEASURED` · `INDEPENDENT_H1_VALIDATION = NOT_MEASURED` · `PRODUCTION_DEPLOYMENT_VERIFIED = NO`.

---

## 1. Tóm Tắt Điều Hành & Chốt Bằng Chứng Lịch Sử (Cycle 0)

Chiến dịch mở ra để giải quyết nghịch lý cốt lõi của chiến dịch trước: `Adaptive_MS_V1` đạt `99.08%` OOF Top-1 (và `L3` đạt `31/32 = 96.875%` OOF Hard Top-1), giảm sâu số bước mở rộng ở `max_plans=1` (`-25%.. -40%`), **nhưng lại thoái lui `+2.29%..+5.02%` tổng mở rộng dưới `max_plans=3` trên các tập đối chứng lịch sử**.

Kiểm toán Cycle 0 tại [`HISTORICAL_EVIDENCE_RECONCILIATION.json`](HISTORICAL_EVIDENCE_RECONCILIATION.json) và [`receipts/preregistration_identity_correction_receipt.json`](receipts/preregistration_identity_correction_receipt.json) chốt 6 đính chính:
1. **`31/32` thuộc `L3_Counterfactual_Pairwise_Base` (`0655fcb46f3d...`)**, không phải `MS-V1` (`L5`, `30/32 = 93.75%`, `e0c2a816fc2bcbbb6a20d38ddd2d30634bcf53dc6c15bdd665b608426d4db294`).
2. **Vì sao `L5` thay `L3`:** Code lựa chọn tại `backend/scripts/train_and_ablate_multistep_policy.py:1081-1084` chỉ đưa `L5` và `L6` vào candidate pool (loại `L3`/`L4`), trong đó `L5` hơn `L6` 1 expansion ở `ms_dev mp=3` (`3897` vs `3898`).
3. **Preregistration Identity:** File `preregistered_acceptance_gates.json` lịch sử ghi chuỗi 62 ký tự gõ lỗi (`e0c2a816fc2bcbbb89fc...bc2f`) thay cho 64-hex thật của `MS-V1` và không truyền `expected_sha256` khi nạp; trạng thái lịch sử là `PREREGISTERED_CHECKPOINT_IDENTITY_NOT_FULLY_VERIFIED`.
4. **3 Exposed Geometry Signatures (`MSEVAL_H1_OBL`, `MSEVAL_H1_GC`, `MSEVAL_H1_TAN_AMB`):** Bỏ cả 3 hoặc 5 ca `c3_eval` khỏi `ms_final_eval` (`105 -> 102 -> 100`) vẫn giữ nguyên hoàn toàn thứ hạng và mức giảm (`104/105 -> 100/100`; `V5=513` vs `MS-V1=346`, không có state-action supervision overlap).
5. **79 Censored Preference Pairs:** `79/79` hợp lệ như ưu thế search-effort tương đối có chặn dưới ngân sách `M0` (`rem_expansions <= 16` vs nhánh hết `220` evals), `0/79` hợp lệ như ưu thế chi phí toán học toàn cục (`math_cost=None`).
6. **Per-Cohort Counters Bug:** `run_model2_multistep_eval.py:276-281` fallback `first_plan_ms == full_ms` do `planner.py` cũ chưa phát milestone Plan 1, và lines `653-670` copy tổng `calls`/`skips`/`fused_ms`/`gate_ms` từ tập mẹ sang cohort dẫn xuất. Đã sửa dứt điểm bằng counter từng ca trong mọi script mới và milestone trực tiếp trong `planner.py`.

---

## 2. Chẩn Đoán Khoảng Trống Offline-to-Closed-Loop (Cycle 1)

Từ [`OFFLINE_TO_CLOSED_LOOP_GAP_REPORT.md`](OFFLINE_TO_CLOSED_LOOP_GAP_REPORT.md), [`traces/paired_divergence_traces.json`](traces/paired_divergence_traces.json) và [`receipts/counterfactual_interventions.json`](receipts/counterfactual_interventions.json):

1. **Nguyên nhân #1 của thoái lui `max_plans=3` (`15/16` ca loss):** Tại `planner.py:2640`, điều kiện `focus_single_unmet = len(active_goals) >= 2 and not cur.pending and not collected_solutions` **tắt ngay khi Plan 1 vừa xong**. Vì `MS-V1` tìm Plan 1 quá sớm (`12` vs `92` exp trên `P75_47_mg_rtri`, `19` vs `146` trên `ms_final_eval_MG_F13_regular_hex_pyramid_006`), các nút nông chưa mở bị thả toàn bộ mục tiêu chưa thỏa mãn cùng lúc và cạn `max_candidate_operators=600` (`173` exp vs `96`; `194` exp & tụt `2 -> 1` plan!). Can thiệp đơn công tắc `preserve_multigoal_focus_across_plans=True` đã đảo ngược trực tiếp các ca này (`173 -> 96`, `73 -> 63`, `194 [1 pl] -> 152 [2 pl]`, `58 -> 45`).
2. **Nguyên nhân #2 ở `max_plans=1` (`8/11` ca loss):** `multistep_adaptive_gate` đặt `m0_ambiguity_margin = 0.25`. Khi chênh lệch `cost_hint` giữa các toán tử khác loại (vd: `intersect_line_plane` `0.8` vs `project_point_to_plane`/`line_through_points` `1.2`, hiệu `0.4 > 0.25`) vượt ngưỡng hẹp này, gate nhảy `m0_clear_winner` và tắt hẳn policy (`P75_11_alp_cuboid`: `0` call, `12` exp thay vì `4` exp ở ungated).
3. **Nguyên nhân #3 ở Calibration & Tích luỹ `path_nll` (`3/11` ca loss):** Linear `MS-V1` có logits trải dài `[-37.34, +23.67]` (so với `tanh` `[-15.33, +13.29]` của `V5`), sinh penalty NLL tới `17.66` và cộng dồn qua độ sâu (`policy_accum`), làm biến dạng thứ tự frontier toàn cục so với các nút được gate bỏ qua (chịu offset `0.0`).
4. **Kiểm toán phủ miền biểu diễn ([`GEOMETRY_DOMAIN_COVERAGE_MATRIX.json`](GEOMETRY_DOMAIN_COVERAGE_MATRIX.json)):** Trong `33` Construction Operators, `28` từng xuất hiện trong verified trajectories, `13` có nhánh lựa chọn trong `ms_dev` (nhưng chỉ **`12` toán tử** đạt đủ mức phủ tin cậy trong miền huấn luyện `MS-V1`); trong `29` goal kinds triển khai, `17` có đánh giá policy, còn `MS-V1 (83d)` chỉ phủ **`9` goal kinds** trực tiếp (58/141 đặc trưng bị tỉa do variance=0 trên `ms_dev`, gồm toàn bộ `H1/H2/H3`, chứng tỏ `zero variance on ms_dev` KHÔNG đồng nghĩa vô dụng).

---

## 3. Cải Tiến Policy–Planner, Huấn Luyện On-Policy & Kiểm Định Hình Học (Cycles 2–3 + Step 4)

### 3.1 Tích hợp & Ablation `Policy x Planner` (26 Arms — [`POLICY_PLANNER_INTEGRATION_ABLATION.json`](POLICY_PLANNER_INTEGRATION_ABLATION.json))
- **`ms_dev (123)` ở `mp=1`:** `M0_legacy = 121/123 (1326 exp)` · `V5_legacy = 121/123 (882 exp)` · `MSV1_legacy = 123/123 (433 exp)` · `MSV1_ung_local_nll_b075 = 123/123 (402 exp, 35W/88T/0L)` · **`Selected (MSV1_local_cal15_focus_guideall) = 123/123 (425 exp, 33W/86T/4L, 46 calls)`**.
- **`ms_dev (123)` ở `mp=3`:** `V5_legacy = 121/123 (199 pl, 4178 exp)` · `V5_local_cal15_guideall = 121/123 (211 pl, 3303 exp)` · `MSV1_legacy = 123/123 (201 pl, 4073 exp)` · **`Selected = 123/123 (217 pl, 3150 exp, -24.6% vs V5)`**.
- **`Multi_goal_cohort (57)` ở `mp=3`:** `V5_legacy = 57/57 (112 pl, 1718 exp)` · `V5_local_cal15_guideall = 117 pl (1541 exp)` · `MSV1_legacy = 112 pl (1752 exp)` · `MSV1_ung_cumul = 1794 exp` · **`Selected = 57/57 (119 pl [+7], fp=326 [-43.2%], tot=1375 [-20.0%], ops 5113->2890, 14W/41T/2L)`**.
- **Kết quả âm tính ở Priority Mode:** `bounded_local_margin` (chặn trên `tanh < 1.0`) thoái lui nặng (`ms_dev mp=1: 1021` vs `402`), `rank_offset` (`1290`), `tie_break_only` (`1324`), chứng minh search **cần độ lớn NLL cục bộ lớn hơn `1.0`** để đẩy dứt khoát các nhánh kém có `cost + h` gần nhau xuống sau; lỗi chỉ nằm ở **tích luỹ xuyên tầng** (`local_offset_only=True` khắc phục sạch).

### 3.2 Thu thập On-Policy (`264` nhóm) & Huấn luyện có Đối chứng ([`ON_POLICY_VERIFIED_EXPERIENCE_REPORT.json`](ON_POLICY_VERIFIED_EXPERIENCE_REPORT.json), [`MODEL2_CLOSED_LOOP_LEARNING_RESULTS.json`](MODEL2_CLOSED_LOOP_LEARNING_RESULTS.json))
- Thu thập `264` nhóm verified (`109` gốc + `148` nhóm mới + **`7` trạng thái M0-unvisited** do `MS_V1_LocalUngated` đi tới trên `cl_dev_ext` & `v6_dev_slice`; `dataset_sha256: 53f2f892748b67fcfbe9fccd043a474a203e3c2a6ffdc3b5f74372bde52f284b`).
- **D6 Data-Matched (`k=10` cặp thêm):** `Arm3_DataMatched_OnPolicy_83d` đạt **`32/32` OOF Hard Top-1 (`0.9817` overall)** và `ms_dev mp=3 = 3091` (vượt `Arm2_DataMatched_AddM0_83d`: `29/32`, `0.9358`, `3115`), **nhưng trade-off** sang `dev_mg_pool` (`389/799` vs `347/775` của `Arm2`).
- **Kiến trúc & Biểu diễn (`F4–F6`):** `DomainAware 93d` (`Arm6`, keeping rare domain features, `sha256: 1c11896dff4ec722280f39a39b80080742073810a4d364d67d1cb60751ff1f9f`) vượt `Full 141d` (`Arm7`: `dev_mg mp1 286 vs 300`, `mp3 730 vs 731`) và vượt xa **`Arm8_MLP16_DomainAware`** (`ms_dev mp1: 853 vs 423`, `solved: 121 vs 123` — xác nhận kiến trúc **Linear thắng MLP-16**). Kiểm định vertex-renaming invariance đạt `20/20`, `max_abs_diff = 0.0`.
- **G6 Correction Control:** **Kết quả âm tính (`NO_REPRODUCIBLE_CORRECTION_SPECIFIC_GAIN`)** — `Arm9_CorrectionControl_DA` (thêm `46` correction pairs) tăng exp ở cả `mp=1` (`790` vs `749`) lẫn `mp=3` (`4271` vs `4253`).

### 3.3 Chất Lượng Hình Học, Profiling Pha & Đường Product ([`GEOMETRY_AND_CONSTRUCTION_QUALITY_REPORT.md`](GEOMETRY_AND_CONSTRUCTION_QUALITY_REPORT.md), [`receipts/geometry_quality_and_product_path_receipt.json`](receipts/geometry_quality_and_product_path_receipt.json))
- **`H1/H2/H3` & `exact_radical_witness`:** `8/8` probe bảo toàn tuyệt đối; `H2_CONE_APEX_IRR_CHORD` trả `2a²√34` với `render="non_visual"`, `vertices=[]`, `l4_strict_replay_passed=True`, sai số float chỉ cho hiển thị `1.735e-18`. `lfa_nf_04..09` từ chối sạch (`MISSING_PRECONDITION`), `lfa_nf_10..11` giải `3a/2`.
- **Provenance & Scene3D 211 Plans:** `30/30` adversarial cũ + `6/6` phản ví dụ mới bị chặn (`UNSAFE_CANONICAL_PROVENANCE`); `211/211` plans (`185` `vietnamese_138` + `26` smoke/property) đạt **`L1=L2=L4=L6=211/211`**, `0` unused aux, `0` duplicate, `0` machine ID leak, `0` step-0 premature leak, `0` multi-plan switch failure (`77` alternative variants).
- **Exclusive Phase Profiling (`ms_dev[:36], mp=3`):** `Selected_MS_V1_Integrated` giảm unprofiled wall **`2989.69 ms` (`V5`) -> `1807.16 ms` (`-39.6%`)**, tổng chi phí `policy_gate + policy_score` chỉ `82.25 ms` (tiết kiệm `~346 ms` riêng tại `candidate_gen_ms`: `991.13 -> 644.46 ms`).
- **Đường Product (`20` ca Vietnamese frozen `TypedFacts`, `mp=3`):** `bridge_plus_Selected_MS_V1_Integrated` đạt `20/20` (`41` plans), **`internal_first_plan_ms = 383.47 ms`** (nhanh gấp `~5.8x` so với `product_route_off = 2237.53 ms`), `internal_full_search_ms = 877.8 ms`, payload trung bình `71,678.1 bytes`, Model 1 local parse tách riêng `2.12 ms`.

---

## 4. Kết Quả Đánh Giá Độc Lập Trên Tập Fresh Khóa Cứng & Đối Chứng Tổng Hợp (Cycle 4)

Các tập fresh được tạo bằng exact kernel `M0` trước đánh giá, `0` trùng lặp chữ ký với toàn bộ kho lịch sử và `cl_dev_ext`/`onpolicy`:
- `cl_fresh_final_eval`: `100` ca (`90` pos, `6` neg, `4` unsupported, `26` multi-goal, SHA-256 split: `8d3232562791a4857a4fd2b928b3013a21697fa363cc9fc485ecc930e778cc74`)
- `cl_fresh_hard_diagnostic`: `42` ca (`34` multi-goal, SHA-256: `369cb2c45ba08b717fc044facfef29ae0ebce499df0859d54d756980811aaf31`)
- `cl_fresh_structural_holdout`: `35` ca (`14` multi-goal, SHA-256: `bcf0275f2332cf088a8d830266308d05f5bf7d76817e69b1d9a75c79119a719c`)
- **Tổng hợp kết quả 5 vòng luân phiên** ([`MATCHED_FIRST_AND_MULTIPLAN_PERFORMANCE.json`](MATCHED_FIRST_AND_MULTIPLAN_PERFORMANCE.json), raw SHA-256 `b73ff63d75effd5657008c37e0619d8d2f6ddaba48e6840c3e6bf7f0c670d30e`):

| Cohort & Budget | Arm | Solved / Refused / WS | Plans | First-Plan Exp | Total Exp | FP p50 / p95 (ms) | Full p50 / p95 (ms) | Calls / Skips |
|---|---|---|---:|---:|---:|---:|---:|---:|
| **`cl_fresh_final` (100) `mp=1`** | `M0_legacy` / `M0_opt` | 90/90 · 10/10 · 0 | 90 | 554 | 554 | 8.23 / 31.67 | 8.37 / 31.93 | 0 / 0 |
| | `Arm_C_V5` | 90/90 · 10/10 · 0 | 90 | 477 | 477 | 8.84 / 29.09 | 9.02 / 29.29 | 356 / 17 |
| | `Selected_MS_V1_Int` | 90/90 · 10/10 · 0 | 90 | **448** (`-6.13%`) | 448 | 8.41 / 25.68 | 8.61 / 25.90 | 97 / 221 |
| | `DomainAware_93d_Int` | 90/90 · 10/10 · 0 | 90 | **423** (`-11.32%`) | 423 | 8.07 / 24.04 | 8.19 / 24.37 | 81 / 224 |
| **`cl_fresh_final` (100) `mp=3`** | `M0_legacy` | 90/90 · 10/10 · 0 | 178 | 554 | 953 | 9.58 / 32.33 | 15.34 / 68.82 | 0 / 0 |
| | `Arm_C_V5` | 90/90 · 10/10 · 0 | 178 | 477 | 968 | 10.21 / 29.99 | 15.06 / 70.74 | 356 / 17 |
| | `Selected_MS_V1_Int` | 90/90 · 10/10 · 0 | 178 | 448 | **771** (`-20.44%`) | 9.43 / 29.85 | 17.53 / **65.61** | 102 / 355 |
| | `DomainAware_93d_Int` | 90/90 · 10/10 · 0 | 178 | **423** | **776** | 10.05 / 28.77 | 17.55 / 65.97 | 95 / 378 |
| **`cl_fresh_hard` (42) `mp=1`** | `M0_opt` | 42/42 · 0/0 · 0 | 42 | 549 | 549 | 25.23 / 66.85 | 25.42 / 67.68 | 0 / 0 |
| | `Arm_C_V5` | 42/42 · 0/0 · 0 | 42 | 365 | 365 | 24.51 / 53.10 | 24.83 / 53.34 | 314 / 0 |
| | `Selected_MS_V1_Int` | 42/42 · 0/0 · 0 | 42 | 365 (`0.0%` vs V5) | 365 | 24.92 / 45.59 | 25.12 / 45.98 | 117 / 159 |
| | `DomainAware_93d_Int` | 42/42 · 0/0 · 0 | 42 | **303** (`-16.99%`) | 303 | 23.35 / **41.61** | 23.57 / 41.90 | 99 / 141 |
| **`cl_fresh_hard` (42) `mp=3`** | `Arm_C_V5` | 42/42 | 99 | 365 | 1021 | 21.77 / 55.76 | 52.78 / 131.10 | 314 / 0 |
| | `Selected_MS_V1_Int` | 42/42 | 99 | 365 | **624** (`-38.88%`) | 22.59 / **40.17** | 50.24 / **74.17** | 136 / 266 |
| | `DomainAware_93d_Int` | 42/42 | 99 | **303** | 653 | 20.82 / 38.29 | 48.84 / 87.71 | 150 / 286 |
| **`cl_fresh_struct_hold` (35) `mp=3`** | `Arm_C_V5` | 35/35 | 73 | 205 | 503 | 18.35 / 35.74 | 32.16 / 105.44 | 165 / 5 |
| | `Selected_MS_V1_Int` | 35/35 | 73 | 204 | 372 | 19.12 / 33.07 | 32.25 / 77.34 | 67 / 161 |
| | `DomainAware_93d_Int` | 35/35 | 73 | **186** | **360** | 17.70 / **30.20** | 29.49 / **76.09** | 57 / 168 |
| **`Multi_goal_cohort` (57) `mp=3`** | `Arm_C_V5` | 57/57 | 112 | 574 | 1718 | 22.43 / 66.83 | 44.75 / 558.37 | 344 / 1 |
| | `Selected_MS_V1_Int` | 57/57 | **119** | 326 (`-43.2%`) | 1375 | 20.95 / 43.86 | 44.09 / **369.45** | 369 / 529 |
| | `DomainAware_93d_Int` | 57/57 | **119** | **316** (`-45.0%`) | **1345** | 20.13 / **43.08** | 43.98 / 397.85 | 310 / 489 |
| **`ms_final_eval` (105) `mp=3`** | `Arm_C_V5` | 104/105 | 179 | 522 | 2493 | 11.43 / 52.75 | 26.81 / **470.33** | 292 / 5 |
| | `Selected_MS_V1_Int` | 104/105 | **182** | **351** | 2412 | 10.50 / 35.06 | 26.55 / **569.45** (`1.21x`) | 748 / 890 |
| | `DomainAware_93d_Int` | 104/105 | **186** | 356 | **2336** | 11.00 / 32.90 | 25.72 / 507.71 | 528 / 873 |
| **`Prospective_75` (75) `mp=3`** | `Arm_C_V5` | 75/75 | **144** | 392 | **1732** | 11.59 / 41.47 | 30.84 / **377.49** | 250 / 0 |
| | `Selected_MS_V1_Int` | 75/75 | **142 (-2)** | **293** | 1826 | 10.83 / **33.37** | 29.93 / **502.63** (`1.33x`) | 346 / 873 |
| | `DomainAware_93d_Int` | 75/75 | **144** | 296 | 1809 | 10.80 / 35.74 | 29.89 / 459.91 | 257 / 914 |

**Đo tài nguyên subprocess cô lập (`cl_fresh_final_eval`, `mp=3`) & Compile Bundle Scene3D:**
- `Arm_C_V5`: `wall=2961.05 ms`, `cpu=2890.62 ms`, `peak_rss=70.81 MB`, `load=4.966 ms`, `artifact=35804 B`, `60.11 plans/sec`; bundle e2e `sum=5360.43 ms` (`p95=153.36 ms`).
- `Selected_MS_V1_Integrated`: `wall=2616.10 ms`, `cpu=2609.38 ms`, `peak_rss=70.50 MB`, `load=1.866 ms`, `artifact=9862 B`, `68.04 plans/sec`, `max_cache_entries=(topo=9, goal=2)`; bundle e2e `sum=5918.20 ms` (`p95=151.16 ms`).
- `DomainAware_93d_Integrated`: `wall=2530.45 ms`, `cpu=2500.00 ms`, `peak_rss=70.66 MB`, `load=1.053 ms`, `artifact=12043 B`, `70.34 plans/sec`; bundle e2e `sum=5098.14 ms` (`p95=124.32 ms`, nhanh nhất trong tất cả arms).
- **Cảnh báo host:** `host_pre cpu_load_pct = 48%`, `host_post cpu_load_pct = 76%` với 11 tiến trình Python đồng thời (`host_idle_confirmed = False`).

---

## 5. Kiểm Chứng Hồi Quy & Tự Động (`AUTOMATED_GEOMETRY_VALIDATION.json`)

- **14 Test Hồi Quy Mới** ([`test_closed_loop_policy_intelligence.py`](../../../../../backend/tests/geometry/test_closed_loop_policy_intelligence.py)): **`14 passed` (`0 failed`)**.
- **Portable + Cycle 3/4 AGV Harness:** `smoke = 22/22`, `property_base = 222/222`, `property_cycle3 = 36/36`, `metamorphic_base = 140/140`, `metamorphic_cycle3 = 16/16`, `mutation_22 = 22/22 (kill_score = 1.0)`, `structured_701 = 665/665 valid + 36/36 refused (0 mismatches)`, `vietnamese_138 = 114/115 + 23/23` (`1` known `AUD-S05` parser boundary gap, `184/184` independent proof checks), `Scene3D = 26/26`.
- **Session 2 Non-Overlapping Cohorts (`M0` / `V5` / `Selected`):** `Prospective_75 = 75/75`, `S2_48 = 34/34 + 14/14`, `Bridged_D144_DC_and_LFA12 = 82/82 + 6/6` (`wrong_served = 0`).
- **Toàn bộ Pytest Regression Suites (`0` fail, `0` skip):** `campaign_new_and_core_construction = 76 passed`, `session2_construction_and_geometry_suites = 1118 passed`, `v2_integrity_pre_integration = 16 passed` (bỏ `test_cat14` & pre-commit `test_cat16`), `non_freeze_and_publication_safety = 50 passed`, `router_hybrid_and_cache = 71 passed`, `docs_information_architecture = 64 passed`.

---

## 6. Trả Lời 10 Câu Hỏi Phương Pháp Khoa Học (`§17` Phase O)

1. **Từ goal và geometric state, hệ thống xác định phép dựng cần thiết như thế nào?**
   Symbolic Goal-Directed Candidate Generator (`_generate_candidates`) phân tích các `GoalSpec` chưa được chứng kiến trong `cur.relations` (ví dụ `distance_point_plane`, `distance_skew_lines`, `angle_plane_plane`, `inscribed_sphere_radius`, `curved_section_area`), nối các toán tử dựng trong 33 Construction Operators vào các thực thể hiện có trong `state.objects`, chuẩn hoá bằng canonical geometric keys (`canonical_point_key`, `canonical_line_key`, `canonical_plane_key`) để tái sử dụng vật có sẵn và tạo danh sách ứng viên hợp lệ kèm `cost_hint` và `state_heuristic`.
2. **Model 2 học từ kết quả nhiều bước bằng cơ chế nào?**
   Thay vì phân loại bước đơn hoặc bắt chước trực giác tĩnh, Model 2 học một hàm điểm tuyến tính $\text{score}(s, a)$ trên cặp ưu tiên phản thực (verified counterfactual rollouts từ `M0` và on-policy states), trong đó nhánh thắng là nhánh đạt `GOAL_VERIFIED` nhiều bước với ít expansion/chi phí hơn nhánh thua (gồm cả `CENSORED_EFFORT_BOUND_DOMINANCE` khi nhánh kia chạm trần ngân sách hoặc `PROVEN_DEAD_END`), tối ưu bằng effort-weighted pairwise ranking / softmax NLL. Mọi nhãn đều được kiểm chứng xác thực bằng `L0–L4` Exact Kernel (`Fraction`/`Radical`), hoàn toàn không phải heuristic tự bịa.
3. **Learned policy ảnh hưởng actual search frontier như thế nào?**
   `PolicyGuide` tuyệt đối **không được thêm, xoá hay sửa trạng thái**; nó chỉ cộng offset $\Delta(s, a) \ge 0$ vào khóa ưu tiên `(priority, ...)` của best-first queue. Trong chế độ cũ (`local_offset_only=False`), $\Delta$ bị cộng dồn thành `policy_accum` xuyên nhiều tầng độ sâu; sau sửa chữa (`local_offset_only=True`), offset chỉ xếp hạng các nhánh anh em cùng nút cha và cộng cục bộ vào `h + cost` ở hàng đợi mà không trừng phạt các nút sâu hơn suốt phần còn lại của cây tìm kiếm.
4. **Vì sao offline ranking tốt chưa chắc làm closed-loop search tốt hơn?**
   Ba cơ chế thực nghiệm đã chứng minh trực tiếp (xem [`OFFLINE_TO_CLOSED_LOOP_GAP_REPORT.md`](OFFLINE_TO_CLOSED_LOOP_GAP_REPORT.md)): (i) *Search-policy coupling* (`focus_single_unmet` tắt khi tìm Plan 1 quá sớm dẫn đến nổ frontier sau Plan 1); (ii) *Gate mismatch* (`0.25` bỏ qua toàn bộ các trạng thái có chênh `cost_hint` giữa 2 toán tử khác loại); (iii) *Frontier priority scale distortion* (logits biên độ rộng `[-37, +24]` tích luỹ xuyên tầng và làm nút bị gate skip có offset `0.0` chen trước nút được chấm điểm cao nhưng biên không tuyệt đối).
5. **Policy-generated experiences có cải thiện quyết định trong các trajectory mới không?**
   **Kết quả có điều kiện (chưa nhất quán toàn diện):** Tập `264` nhóm chứa `7` trạng thái M0-unvisited giúp `Arm3_DataMatched_OnPolicy_83d` vượt `Arm2_AddM0_83d` trên OOF Hard (`32/32` vs `29/32`) và `ms_dev mp=3` (`3091` vs `3115`), đồng thời `DomainAware_93d_Integrated` (huấn luyện trên `264` nhóm + `93d`) đạt `303 vs 365` (`-17.0%`) trên `cl_fresh_hard_diagnostic mp=1` và `423 vs 477` trên `cl_fresh_final mp=1`. Tuy nhiên trên `dev_mg_pool`, `Arm3` kém `Arm2` (`389/799` vs `347/775`), nên ở chiến dịch này vẫn ghi nhận `ON_POLICY_EXPERIENCE_NO_REPRODUCIBLE_GAIN` cho đến khi kiểm chứng độc lập bản scoped mới.
6. **Learned policy và symbolic Planner cần phối hợp như thế nào?**
   Planner symbolic là trọng tài toán học duy nhất (`_generate_candidates`, tái sử dụng canonical key, `focus_single_unmet`, kiểm chứng `L0–L4`, fallback `M0`), còn policy chỉ là bộ định hướng có cổng gác: (a) giữ `preserve_multigoal_focus_across_plans=True` cho mọi bài multi-goal; (b) chạy `calibrated_adaptive_gate(1.5)` + `skip_single_candidate`; (c) bật `enforce_trained_domain_guard` cho miền ngoài; và (d) **bắt buộc tách `first_plan_only=(len(goals)==1)`** để tránh `130–719` policy calls vô ích sau Plan 1 trên các bài đơn mục tiêu đối xứng (như `P75_70_m0_regtri_vol`).
7. **Những lợi ích nào thực sự đến từ learning?**
   Khi giữ cố định hoàn toàn bộ tích hợp `local_offset_only + cal15 + focus_preserve + guideall`, nâng trọng số từ `V5` sang `MS-V1` (hay `Arm6 93d`) giảm `ms_dev mp=1` từ `901 -> 425`, `ms_dev mp=3` từ `3303 -> 3150`, `Multi_goal_cohort mp=3` từ `1541 -> 1375` (`117 -> 119` plans), và trên `cl_fresh_hard_diagnostic mp=1`, `DomainAware_93d` hạ từ `549 (M0_opt)` và `365 (V5)` xuống `303` (`-17.0%` vs V5).
8. **Những lợi ích nào đến từ deterministic optimization?**
   Riêng việc giữ `preserve_multigoal_focus_across_plans=True`, sửa `calibrated_adaptive_gate + local_offset_only` khi áp cả lên `V5` (`V5_local_cal15_guideall`) đã giảm `ms_dev mp=3` từ `4178 -> 3303` (`+12` plans) và `Multi_goal_cohort mp=3` từ `1718 -> 1541` (`+5` plans), còn riêng `M0_opt` giảm `P75_47_mg_rtri` và `dev_mg_pool` (`899 -> 840`) mà không cần bất kỳ tham số học nào.
9. **Khả năng tổng quát hóa đạt đến đâu?**
   Model Linear `83d`/`93d` với bất biến đổi tên đỉnh (`max_abs_diff = 0.0`) tổng quát tốt sang 3 tập fresh zero-overlap gồm các thông số cạnh mới, lăng trụ xiên/hình thang (`cl_fresh_structural_holdout`, `35/35`, giảm tới `-28.4%` tổng exp ở `Arm6`), nhưng **không tổng quát sang miền chưa huấn luyện (`H1/H2/H3`)** — nơi cần `enforce_trained_domain_guard` đưa an toàn về `M0`.
10. **Chi phí inference có xứng đáng với lợi ích tìm kiếm không?**
    Có **nếu kiểm soát được hậu Plan 1**. Trong profiling `ms_dev[:36] mp=3`, `Selected` tốn chỉ `82.25 ms` cho gate+score nhưng tiết kiệm `~1182 ms` wall time so với `V5` (`1807.16 ms` vs `2989.69 ms`). Ngược lại, trên ca đơn mục tiêu `mp=3` khi `first_plan_only=False` làm `policy_calls` vọt lên `748` (`ms_final_eval`) hoặc `130` trên `P75_70`, chi phí gọi policy không những vượt lợi ích mà còn làm xấu `p95` (`1.21x–1.33x`), khẳng định `Keep V5` cho tới khi kiểm chứng bản `first_plan_only=(len(goals)==1)`.

---

## 7. Trả Lời Đầy Đủ 50 Câu Hỏi Nghiệm Thu Cuối (`§21 Q1..Q50`)

### A. Evidence Integrity (`Q1..Q6`)
- **Q1. Kết quả `31/32` thuộc training arm nào?** Thuộc **`L3_Counterfactual_Pairwise_Base`** (`repro sha256: 0655fcb4...`, `96.875%` OOF Hard Top-1), **không** thuộc `MS-V1` (`L5`, `30/32 = 93.75%`).
- **Q2. Vì sao checkpoint L5 được chọn thay L3?** Do `train_and_ablate_multistep_policy.py:1081-1084` chỉ xét pool `[L5, L6]` và `L5` thắng `L6` 1 expansion (`3897` vs `3898`) trên `ms_dev mp=3`.
- **Q3. Checkpoint preregistration identity đã được xác minh chưa?** Trên artifact lịch sử là **Chưa đầy đủ** (`PREREGISTERED_CHECKPOINT_IDENTITY_NOT_FULLY_VERIFIED`, vì manifest cũ ghi 62 ký tự `e0c2...bc2f` và `eval` không kiểm hash; đã ghi receipt sửa không phá hủy). Ở chiến dịch này, cả 4 artifact trong `manifests/preregistered_acceptance_gates.json` đều đã khóa 64-hex đầy đủ trước bước fresh eval (`d176adf7...ceb4`).
- **Q4. Ba exposed geometry signatures ảnh hưởng kết luận thế nào?** Hầu như **không làm đổi kết luận chính** (`105->102->100` ca vẫn giữ `100/100` ở `V5/V6/MS-V1`, `ms_final mp=1`: `V5=513` vs `MS-V1=346`, `0` state-action leakage). Dù vậy chiến dịch này dựng mới 177 ca fresh `0%` trùng lặp signature.
- **Q5. 79 censored preference pairs có đủ căn cứ không?** Có **một phần theo nghĩa hẹp**: `79/79` chứng minh ưu thế search-effort tương đối dưới ngân sách tiếp tục `220` evals (`valid_as_bounded_continuation_search_effort_dominance=79`), **không** chứng minh ưu thế toán học toàn cục (`valid_as_global_mathematical_cost_dominance=0`).
- **Q6. Per-cohort counters đã được sửa đúng chưa?** **Đã sửa triệt để**: `planner.py` trực tiếp phát `first_plan_*` & `plan_milestones`, còn `reconcile`, `ablation`, `learning`, `matched_eval` đều khởi tạo `PolicyGuide` mới theo từng ca và cộng đúng theo từng cohort riêng biệt.

### B. Closed-Loop Intelligence (`Q7..Q14`)
- **Q7. Vì sao offline ranking tốt chưa giúp MS-V1 vượt V5?** Do `focus_single_unmet` tắt sau Plan 1, gate `0.25` bỏ lỡ nhiều điểm phân nhánh khác loại toán tử, và `policy_accum` tích luỹ NLL lệch thang tuyến tính `[-37, +24]` làm rối ưu tiên toàn frontier.
- **Q8. Những first-divergence states quan trọng là gì?** Điển hình là các nút sau Plan 1 trên `P75_47_mg_rtri` (`173` vs `96` exp), `MS_SH_F25_oblique_rect_prism_01` (`73` vs `71` -> `31` exp), `ms_final_eval_MG_F13_regular_hex_pyramid_006` (`194 [1 pl]` vs `152 [2 pl]`), và các nút cross-operator step 0 ở `P75_11_alp_cuboid` (`12` vs `4` exp) & `ms_final_eval_F19_..._004` (`7` vs `3` exp).
- **Q9. Có vấn đề score calibration hoặc frontier ordering không?** **Có**: Linear `MS-V1` biến thiên gấp đôi `tanh` MLP `V5`, và cộng dồn NLL làm nút sâu cộng `policy_accum` lớn thua nút bị gate skip (`offset=0.0`). Sửa bằng `local_offset_only=True` đạt hiệu quả ngay lập tức; `bounded_local_margin` (`tanh < 1.0`) thất bại (`1021` vs `402`).
- **Q10. Objective mismatch có được xác minh không?** **Có**: `M0` list order & cross-depth frontier ordering khiến `100%` OOF Top-1 (`wt=0.4`, `441` exp) vẫn có thể thua `427` exp; các mục tiêu tìm kiếm nhiều bước phải cân bằng giữa thứ tự anh em và độ sâu frontier.
- **Q11. Learned score thực sự ảnh hưởng search như thế nào?** Chỉ qua `offsets_for_candidates` điều chỉnh thứ tự mở rộng nút trên hàng đợi ưu tiên; toàn bộ tập trạng thái sinh ra và chứng chỉ `L0–L4` đều do kernel hình học xác thực quyết định.
- **Q12. Adaptive gate bỏ qua những decision states nào?** `below_min_valid_children` (`k < 2`), `single_candidate`, `immediate_1step_goal_solved`, `m0_clear_winner` (chênh lệch heuristic >= margin `1.5`), `stall_limit`, `post_first_plan`, và `out_of_trained_domain`.
- **Q13. Những root causes nào đã được sửa?** Đã sửa: (1) `preserve_multigoal_focus_across_plans=True`; (2) `local_offset_only=True`; (3) `calibrated_adaptive_gate(1.5)`; (4) `enforce_trained_domain_guard` đúng trên pruned 83d; (5) telemetry `first_plan_*` & `plan_milestones`; (6) cách ly cache theo từng `PolicyGuide`.
- **Q14. Search expansions có giảm trên independent workloads không?** **Có ở `cl_fresh_final` (`-6.13%` `mp=1`, `-20.44%` `mp=3`) và `cl_fresh_hard` `mp=3` (`-38.88%`)**, nhưng ở `cl_fresh_hard` `mp=1` `Selected` chỉ hòa `V5` (`365` vs `365`, trong khi comparator `DomainAware_93d` đạt `303`, `-16.99%`), và ở `Prospective_75 mp=3` `Selected` tăng nhẹ `1732 -> 1826` (`142 < 144` plans).

### C. Learning (`Q15..Q22`)
- **Q15. Policy-generated states khác M0-generated states thế nào?** Bộ thu thập `264` nhóm tìm thấy **`7` trạng thái verified mà M0 không hề thăm** (`MS_V1_LocalUngated` mở ra `10` cặp SA hợp lệ mới trên các bài hard/oblique).
- **Q16. On-policy experience có tạo gain so với data-matched control không?** Trên D6 (`k=10` cặp thêm), `Arm3_OnPolicy` thắng `Arm2_AddM0` ở OOF Hard (`32/32` vs `29/32`) và `ms_dev mp=3` (`3091` vs `3115`), nhưng thua trên `dev_mg_pool` (`389/799` vs `347/775`); do vậy kết luận trung thực vẫn là **`ON_POLICY_EXPERIENCE_NO_REPRODUCIBLE_GAIN`**.
- **Q17. Counterfactual supervision nào hiệu quả nhất?** Counterfactual effort-aligned pairwise ranking (chấp nhận cả `CENSORED_EFFORT_BOUND_DOMINANCE` và nhánh dead-end từ rollout `M0` + on-policy), nhưng trên `dev` bộ trọng số gốc `MS-V1` + controller mới ổn định hơn khi retrain hẹp trên `264` nhóm (`Arm5` tệ hơn ở `ms_dev mp=3`: `3520` vs `3163`).
- **Q18. Có cần state-value learning không?** **Chưa cần thiết ở hiện tại**: `CALIBRATED_LOCAL_ACTION_NLL_PLUS_M0_HEURISTIC_SUFFICES_ON_DEV`; nhãn continuous search-effort thưa và không cải thiện quyết định hơn NLL + `h_sym`.
- **Q19. Correction learning có lợi ích riêng không?** **Không (`NO_REPRODUCIBLE_CORRECTION_SPECIFIC_GAIN`)**: thêm `46` cặp correction ở `Arm9` làm tăng expansion ở cả `mp=1` (`790` vs `749`) và `mp=3` (`4271` vs `4253`).
- **Q20. Có cần thay architecture Linear không?** **Không**: `Arm8_MLP16_DomainAware` thoái lui nặng ở closed-loop (`ms_dev mp=1`: `853` exp, `121/123` solved vs Linear `Arm6`: `423` exp, `123/123` solved) dù OOF offline cao hơn (`0.9633` vs `0.8807`).
- **Q21. Có xảy ra forgetting không?** Có mức **forgetting nhẹ ở chuyển mục tiêu đơn/đa** khi tăng trọng số on-policy (`Arm3` tối ưu `ms_dev mp=3` xuống `3091` nhưng làm tăng `dev_mg_pool` lên `389/799`), nhấn mạnh cần bảo toàn đa dạng mẫu huấn luyện.
- **Q22. Generalization cải thiện đến đâu?** Controller + `MS-V1`/`DomainAware_93d` bảo toàn `100%` `35/35` ca `cl_fresh_structural_holdout` (mặt phẳng/lăng trụ xiên, Gram metric) với `Arm6` giảm `-28.4%` tổng exp (`360` vs `503`), nhưng vẫn cần domain guard để thoái lui về `M0` ở `H1/H2/H3`.

### D. Geometry & Representation (`Q23..Q30`)
- **Q23. Bao nhiêu trong 33 operators có meaningful decision coverage?** **`13/33`** có nhánh xếp hạng thực sự trong `ms_dev` (trong đó `12` toán tử có độ phủ học tin cậy trong `MS-V1`), còn `28/33` xuất hiện trong verified trajectories.
- **Q24. Bao nhiêu trong 29 goal kinds có verified policy evaluation?** **`17/29`** có đánh giá dưới chính sách học (nhưng `MS-V1 83d` chỉ thấy `9/29` trong lúc train), và `27/29` được kiểm chứng trong các tập eval.
- **Q25. 83 chiều có đủ cho các rare domains không?** **Không đủ** cho các miền hiếm (`H1/H2/H3`, hình thang/trụ đặc biệt): `58/141` đặc trưng đã bị tỉa khỏi `83d`, khiến mọi toán tử hiếm có vector trọng số rỗng và chỉ nhận bias chung từ loại mục tiêu/trạng thái (`[-19.14, -8.09]`). `93d` (`Arm6`) giữ các đặc trưng miền có xuất hiện trong tập `264` nhóm nhưng `H1/H2` vẫn không đủ mẫu quyết định.
- **Q26. Những miền nào phải sử dụng deterministic fallback?** Các ca có cả goal và toàn bộ candidate ops nằm ngoài miền huấn luyện (`H1` sphere-plane, `H2` curved solid, `H3` insphere trong `83d`), ca `single_candidate`, ca hết budget (`GUIDED_SEARCH_EXHAUSTED_BUDGET`), và ca lỗi trọng số đều lùi an toàn về `M0`.
- **Q27. Có thêm meaningful feature collisions không?** Trong `264` nhóm, có `205` cặp trùng vector giữa cả `83d`, `93d` và `141d` — gồm `134` cặp đối xứng hợp lệ, `70` cặp trùng chi phí, và đúng **`1` cặp conflict outcome (`S2P_F3_regular_tri_prism_04_00`)** do hoán vị `point`/`plane` đối xứng; `Bayes Top-1 ceiling = 0.9375`.
- **Q28. H1/H2/H3 có được bảo toàn không?** **Có (`8/8` probes `100%`)** ở cả `M0`, `V5`, `Adaptive_MS_V1` và `Selected_MS_V1_Integrated`; `lfa_nf_10..11` giải đúng `3a/2`, `lfa_nf_04..09` từ chối đúng `MISSING_PRECONDITION`.
- **Q29. Exact radical witnesses có còn đúng không?** **Có**: `H2_CONE_APEX_IRR_CHORD` giải chính xác `2a²√34` (`render="non_visual"`, `vertices=[]`, `l4_strict_replay_passed=True`, sai số preview float `1.735e-18`).
- **Q30. Multi-goal reuse có thực sự cải thiện trên common solved cases không?** **Có rõ rệt**: trên `52/53` ca common-solved `dev_mg_pool`, tổng mở rộng `mp=3` giảm từ `1158 (V5)` -> `834 (M0_opt)` -> **`727 (Selected)`**; trên `Multi_goal_cohort (57)` (`57/57` common solved), `first_plan_exp` giảm `574 -> 326` (`-43.2%`), tổng exp giảm `1718 -> 1375` (`-20.0%`), số plan tăng `112 -> 119`.

### E. Performance (`Q31..Q39`)
- **Q31. First-plan latency thay đổi thế nào?** Điểm ước lượng median `fp_p95` của `Selected` thấp hơn hoặc gần bằng `V5` trên 5/6 cohort (`cl_fresh_final`: `25.68 vs 29.09 ms`, `cl_fresh_hard`: `45.59 vs 53.10 ms`, `Multi_goal`: `41.73 vs 64.03 ms`, `Prospective_75`: `34.41 vs 39.55 ms`, `ms_final`: `36.29 vs 50.37 ms`), ngoại trừ `cl_fresh_structural_holdout` nhỉnh nhẹ `35.45 vs 33.56 ms` (`1.056x`).
- **Q32. Full multi-plan latency thay đổi thế nào?** Giảm rất mạnh trên các tập fresh và multi-goal (`cl_fresh_hard mp=3`: `74.17 vs 131.10 ms`; `cl_fresh_struct mp=3`: `77.34 vs 105.44 ms`; `Multi_goal mp=3`: `369.45 vs 558.37 ms`), nhưng **tăng xấu hơn `+10%` trên `ms_final_eval mp=3` (`569.45 vs 470.33 ms`, `1.214x`) và `Prospective_75 mp=3` (`502.63 vs 377.49 ms`, `1.332x`)** do `first_plan_only=False` gọi thừa sau Plan 1.
- **Q33. V5/V6/MS-V1 khác nhau thế nào dưới `max_plans=3`?** `V5` dừng gọi policy sau Plan 1 nên chậm ở Plan 1 nhưng ổn định tổng `mp=3` trên đơn mục tiêu; `V6`/`MS-V1` bản cũ dính multi-goal cliff (`exp=1849`/`1794`, `p95=178 ms` trên `cl_fresh_final`); `Selected` thắng `mp=3` multi-goal và fresh nhưng chưa siết hậu Plan 1 đơn mục tiêu; `DomainAware_93d` đạt bundle e2e nhanh nhất (`5098 ms` vs `V5 5360 ms`).
- **Q34. Policy overhead giảm có đi kèm search-effort gain không?** Ở `cl_fresh_final mp=1` (`calls: 356 -> 97`, `exp: 477 -> 448`) và `Multi_goal mp=3` (`p95` giảm `33.8%`), câu trả lời là **Có**; ở `ms_final mp=3` khi calls tăng `29 -> 748`, overhead phá vỡ lợi ích (`1.214x p95`).
- **Q35. Throughput thay đổi thế nào?** Trong probe cô lập `cl_fresh_final mp=3`, `Selected` đạt **`68.04 plans/sec` (`38.23 cases/sec`)**, `DomainAware_93d` đạt **`70.34 plans/sec` (`39.52 cases/sec`)**, đều vượt `Arm_C_V5` (`60.11 plans/sec`, `33.77 cases/sec`).
- **Q36. CPU/RAM thay đổi thế nào?** `peak_rss` của mọi arm đều tương đương nhau quanh **`70.24–71.05 MB`** (`Selected=70.50 MB` vs `V5=70.81 MB`), artifact nhẹ hơn `3.6x` (`9,862 B` vs `35,804 B`), `process_cpu_time_ms` trên probe cô lập giảm (`2609.38 ms` vs `V5 2890.62 ms`).
- **Q37. Benchmark có được thực hiện trong điều kiện host phù hợp không?** **Chưa đạt điều kiện host rảnh chuẩn**: dù đã chạy 1 warmup + 5 vòng xen kẽ luân phiên và đo median/probe cô lập, tải CPU nền đạt `48% -> 76%` với 11 process Python khác (`IDLE_HOST_RUNTIME_CONFIRMATION_PENDING`).
- **Q38. Product-like construction path có lợi ích gì?** Trên `20` đề tiếng Việt (`mp=3`), đường nối `bridge_plus_Selected_MS_V1_Integrated` giảm thời gian sinh Plan 1 nội bộ xuống **`383.47 ms`** (vs `2237.53 ms` `route_off` và `3394.53 ms` `route_trained_policy`) và payload từ `95.1 KB` xuống `71.7 KB`, mở đường streaming Plan 1.
- **Q39. Learned policy có xứng đáng với overhead không?** **Xứng đáng về mặt thuật toán trên miền phức tạp/multi-goal (`-17%..-43%` exp với chỉ `~2 ms` mỗi ca)** nếu đi cùng rule tắt hậu Plan 1 cho bài đơn mục tiêu (`first_plan_only=(len(goals)==1)`), nhưng bản cố định `first_plan_only=False` **chưa xứng đáng để thay default `V5`**.

### F. Correctness & Integration (`Q40..Q50`)
- **Q40. Historical geometry coverage có được bảo toàn không?** **Có**: `Prospective_75=75/75`, `S2_48=34/34+14/14`, `Bridged_D144=82/82+6/6`, `701=665/665+36/36`, `Vi138=114/115+23/23` (`AUD-S05` parser boundary cũ), `211/211` Scene3D plans.
- **Q41. Có wrong-served hoặc false acceptance mới không?** **Không (`wrong_served = 0` tuyệt đối trên mọi tập và mọi chế độ)**.
- **Q42. Multi-plan quality có bị suy giảm không?** Về mặt hình học/Scene3D (`211/211 L1..L6`, `0` switch failure, `0` duplicate signature): **Không**. Về mặt hoàn thiện số lượng plan tối đa: **Có suy giảm trên `1` ca (`P75_70_m0_regtri_vol`: `3 -> 1` plan ở `Selected`)**, nên `M1` chặn không cho thông qua mặc định.
- **Q43. Source Gate có được bảo toàn không?** **Có**: không chạm `registry.kiem_nguon`, `O4` hybrid negative + parser boundary + `36` provenance checks pass `100%`.
- **Q44. Model 1 và SS1 có được bảo toàn không?** **Có**: `AxoV9` (`73f1484b...cc35`) và toàn bộ `backend/app/ai/**` + SS1 worktree không hề bị chỉnh sửa.
- **Q45. Candidate 166 và historical artifacts có nguyên vẹn không?** **Có**: `EVALUATION_CANDIDATE.json`, `cache_identity.lock.json`, `V5`, `V6`, `MS-V1` và các thư mục run/archive lịch sử giữ nguyên 100% byte.
- **Q46. Shared contracts nào cần phối hợp?** `integration.py`, `EVALUATION_CANDIDATE.json` (tái đóng băng khi tích hợp Option B/C), `docs/CURRENT_STATE.md`, `docs/EVIDENCE_INDEX.md`, và benchmark host rảnh.
- **Q47. Có đủ evidence để selective adoption không?** **Chưa cho cấu hình khóa hiện tại** (`P75_70` tụt `142 < 144`, `ms_final p95` `1.214x`, host không rảnh); chỉ đề xuất Option B (deterministic multi-goal focus) hoặc thử nghiệm tiếp Option C (`first_plan_only=(len(goals)==1)`).
- **Q48. Có đủ evidence để thay V5 mặc định không?** **Không (`KEEP_ARM_C_RUNTIME_ADAPTIVE_V5_AS_SHIPPED_DEFAULT`)**.
- **Q49. Những đóng góp nào là learned contributions?** Trọng số `MS-V1`/`DomainAware_93d` xếp hạng cục bộ trong `PolicyGuide` (giảm `549 -> 303` trên `cl_fresh_hard` khi đã cố định controller; giảm `1541 -> 1375`/`1345` trên `Multi_goal_cohort`), và phát hiện 7 trạng thái verified on-policy.
- **Q50. Những vấn đề nào vẫn chưa đủ bằng chứng?** (1) Hiệu năng p95 trên **host rảnh thực sự (`IDLE_HOST_RUNTIME_CONFIRMATION_PENDING`)**; (2) Kiểm định độc lập cho phiên bản **goal-count-scoped** `first_plan_only=(len(goals)==1)` + `Arm6_93d`; (3) Lợi ích sư phạm ngoài phòng lab (`EXTERNAL_PEDAGOGICAL_VALIDATION=NOT_MEASURED`); (4) Kiểm định H1 end-to-end tiếng Việt (`INDEPENDENT_H1_VALIDATION=NOT_MEASURED`) và triển khai production (`PRODUCTION_DEPLOYMENT_VERIFIED=NO`).
