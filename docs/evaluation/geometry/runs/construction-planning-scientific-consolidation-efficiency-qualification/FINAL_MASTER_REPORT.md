# Final Master Report — Construction Planning Scientific Consolidation & Efficiency Qualification (`CPSEQ`)

- **Run ID:** `construction-planning-scientific-consolidation-efficiency-qualification`

- **Branch / Commit Verified at Consolidation:** `feat/geometry-model2-development` (`28b0d933a92c3d0a899826cdff7d6ab0ae5faf54`)

- **Selected Research Candidate:** **`B7b_CPSEQ_Rel98`** (`optimized-s2-cpseq-stage-b-progress` + frozen `unified_rel98_consolidated`, SHA-256 `efc30dde0009fd618a536361a2aa4e28602f3fa5d58461e28a0a2338fdf92580`)

- **Stop State:** `SESSION2_CONSTRUCTION_PLANNING_SCIENTIFIC_CONSOLIDATION_AND_EFFICIENCY_QUALIFICATION_REVIEW`

- **Approval State:** `OWNER_INTEGRATION_APPROVAL_PENDING`


## 1. Executive Synthesis

Chiến dịch `CPSEQ` đã chỉnh lý hoàn chỉnh bằng chứng `CSISV` (`30/30` SHA, cô lập rõ `W128` chỉ tác động Stage-B), khắc phục triệt để điểm nghẽn CPU heuristic/target resolution bằng `O1 ExactTargetKeyCache` + `O2 CompiledStrategyGoalContext` với **parity bit-identical 100%** trên `8672` cặp kiểm tra và `10/10` tổ hợp kho-nhánh (`CORRECTED_COMPARATIVE_AND_ABLATION_RESULTS.json`), mở rộng kiểm định đa mục tiêu (`14/14` dev + `4/4` fail-closed + `13/13` `wl185`), thực hiện kiểm toán `Model 2` không tuần hoàn (`70/73` = `0.9589`) và chứng minh **giữ nguyên `Frozen Rel98` (`hidden=0`)** thay vì huấn luyện thêm, xác minh `36/37 (0.973)` trên bộ tương đương phương pháp mới (`0` trùng CSISV, `0` false splits/merges), đạt **`50/50` solved / `50/50` analytic exact / `6/6` fail-closed / `56/56` H6 invariant / 100% L0–L4 uncached & student zero-leak** trên bộ confirmatory khóa trước `56` case (`12` regime, `0/11` overlap), đồng thời vượt qua toàn bộ kiểm tra hồi quy (`historical_freeze 11/11`, `cache_identity 166`, targeted tests, và toàn bộ `tests/geometry` với `--deselect` `CANDIDATE_166_DESELECT_11`).


## 2. Trả Lời 40 Câu Hỏi Nghiệm Thu Cuối (Mục 19)


### Scientific Integrity (Câu 1–5)

**1. CSISV C5/C6 có bị trùng contrast không?**
Không bị trùng logic đối với B5 vs B4 nhưng **CSISV C5 (`B5_StrategyAware_M0` vs `B4`) và C6 (`B5_StrategyAware_Rel98` vs `B4b`)** đã trộn đồng thời việc bật `strategy_aware` lẫn thiếu cô lập rõ vai trò của `W128`; trong CPSEQ (`CSISV_SCIENTIFIC_EVIDENCE_RECONCILIATION.json`), bảng contrast hợp nhất 8 cặp F3 (`CORRECTED_COMPARATIVE_AND_ABLATION_RESULTS.json`) tách riêng từng nhân tố: heuristic (`B7 vs B4b_M0`), Model 2 trên cùng M0 (`B7b vs B7`, `B5b vs B5`, `B4b vs B4`), `O1+O2` (`B7 vs B5`), và `W128` (`ON vs OFF`).

**2. Đóng góp riêng của W128 là gì?**
`W128` (`stage_b_progress_window = 128`) **bằng 0 hoàn toàn trên Stage-A** (`stage_a_fp_bit_identical = True`, 0 wins / 0 losses trên cả 5 kho trong `CSISV_SCIENTIFIC_EVIDENCE_RECONCILIATION.json`), và **chỉ tác động lên Stage-B**: giảm `tot_mean` trên tập khó `development_185` từ `28.7544` xuống `22.4327` (W/T/L = `7/164/0`, Wilcoxon `p = 0.000488281`) và trên `Fresh38_planner` từ `113.0714` xuống `73.4286` (W/T/L = `10/18/0`, Wilcoxon `p = 0.00195312`, `r_rb = -1.0`), bảo toàn 100% số phương án và chữ ký phương pháp V2.

**3. Fresh-64 và Fresh-38 khác phạm vi đánh giá vì sao?**
`CSISV_SCIENTIFIC_EVIDENCE_RECONCILIATION.json` (`a3_historical_corpus_scope_reconciliation`) xác nhận: `Fresh-64` có `64` spec đầu vào nhưng `6` bài negative/unsupported bị cổng phạm vi từ chối nên phạm vi planner dương tính gồm **`58` bài** (`52` solved); `Fresh-38` gồm `38` case đầy đủ nhưng chỉ **`31` bài** ở tầng planner không bị lọc bởi bridge/negative (`28` solved). Nhầm lẫn nếu so `52/64` thay vì `52/58` đã được chỉnh lý triệt để.

**4. Fresh-48 lock và independent references có hợp lệ không?**
`CSISV_SCIENTIFIC_EVIDENCE_RECONCILIATION.json` (`a1` & `a4`) xác nhận `30/30` hash trong `SHA256SUMS.txt` của CSISV khớp byte-for-byte, `Fresh-48` giữ `42/42` dương tính + `6/6` âm tính (`48` case), tuy nhiên bộ chuẩn tương đương 28 cặp của CSISV tự mang nhãn nội bộ (`INTERNAL_MATHEMATICAL_ADJUDICATION`), không phải bình duyệt chuyên gia bên ngoài. Do đó CPSEQ khóa thêm bộ `56` case (`12` regime, `0/11` trùng lặp trên 14 kho) tại `CPSEQ_CANDIDATE_LOCK.json` và bộ `37` cặp tương đương mới hoàn toàn tách biệt (`0` trùng CSISV).

**5. Các statistical claims nào cần sửa?**
Có `4` điểm chỉnh lý bắt buộc (`a5_statistical_reconciliation` & `a6_claim_correction_ledger`): (1) không gộp tác dụng Stage-B của `W128` vào heuristic Stage-A; (2) tách riêng Cliff's `delta` (unpaired) với `paired_rank_biserial` (matched-pairs); (3) gán cluster-level `exact/MC` permutation + cluster bootstrap gộp nhóm scale/SO(3)/relabeling twins thành một cluster đơn vị; (4) phân biệt rạch ròi `INTERNAL_MATHEMATICAL_ADJUDICATION` và hiệu chỉnh Holm-Bonferroni cho toàn bộ họ tương phản.


### Symbolic Planner M0 & Efficiency (Câu 6–10)

**6. Strategy-aware heuristic có computational bottleneck nào?**
`STRATEGY_AWARE_M0_EFFICIENCY_REPORT.json` (`cProfile` trên `hard59`) chỉ rõ bottleneck nằm ở việc dựng lại kế hoạch điều kiện tiên quyết và phân giải hình học lặp đi lặp lại trên từng trạng thái-mục tiêu: trong `B5_Frozen_CSISV`, `compute_strategy_aware_heuristic` tốn `1341.442 ms` (`1751` calls), `build_strategy_aware_prerequisite_plan` tốn `1004.166 ms` (`2068` calls), `_resolve_plane_obj` `609.644 ms`, `_resolve_line_obj_exact` `406.334 ms`, `Plane3.signed_eval` `1086.281 ms` (`50,211` calls).

**7. Có giảm repeated prerequisite work không?**
Có (`O2`: `CompiledStrategyGoalContext` + `for_heuristic_only=True` + memo trong request tại `prerequisites.py`). Trên `hard59` (`STRATEGY_AWARE_M0_EFFICIENCY_REPORT.json`), số lần gọi `build_strategy_aware_prerequisite_plan` giảm từ `2,068` xuống **`510` (-75.3%)**, thời gian tích lũy giảm `1004.166 -> 292.425 ms` (**-70.9%**), và `compute_strategy_aware_heuristic_fast` giảm `1341.442 -> 1050.602 ms` với `8,672` lần đối chiếu bit-identical (`max_abs_diff = 0.0`).

**8. Target resolution có được tối ưu không?**
Có (`O1`: `ExactTargetKeyCache` per-request lập chỉ mục O(1) `point/line/plane` trong `prerequisites.py` và `planner.py`, không lưu chéo request). Trên `hard59`, số lần gọi `Plane3.signed_eval` giảm `50,211 -> 25,839` (**-48.5%**), `_resolve_plane_obj` giảm `609.644 -> 106.187 ms` (**-82.6%**), `_resolve_line_obj_exact` giảm `406.334 -> 34.505 ms` (**-91.5%**), và clean wall `hard59` giảm `2529.96 -> 2429.49 ms` (`1.0414x` vs `B5_Frozen`, `0.6114x` vs `B4_Reconciled`).

**9. Multi-goal planning còn hạn chế nào?**
Mặc dù `MULTIGOAL_CONSTRUCTION_INTELLIGENCE_REPORT.json` chứng minh `14/14` dương tính (9 nhóm C2) + `4/4` fail-closed + `13/13` `wl185` đa mục tiêu (`fp_exp_mean` giảm `8.0 -> 5.1429 -> 4.2857` trên dev18 và `20.0 -> 5.1538 -> 4.2308` trên `wl185`), vẫn còn `2` hạn chế thực nghiệm: (1) case `CPSEQ_MG_CAT6_PEND_B` dịch tổng mở rộng `11 -> 18` khi đảo thứ tự mục tiêu; (2) `CPSEQ_MG_CAT1_PYR_ALT_B` dịch nhẹ `96 -> 98` khi đổi nhãn/tỷ lệ (dù 14/14 giữ nguyên tập đáp án và số plan).

**10. Các cải tiến có bảo toàn mathematical semantics không?**
Bảo toàn tuyệt đối (`exact_search_and_method_parity_verified = True` ở Cycle 1 và `exact_parity_b7_cpseq_vs_b5_frozen_csisv['all_10_exact_match'] = True` ở Cycle 3): trên tất cả `5` kho (`development_185`, `Holdout150`, `Fresh64`, `Fresh38_planner`, `CSISV_Fresh48`) ở cả hai nhánh M0 và Rel98 (`10/10` tổ hợp), số bài giải, `fp`, `tot`, `plans`, phương pháp V2 và `operator_lineage` khớp 100% với `B5_Frozen_CSISV`; trên bộ fresh `56` case (`H6`), `56/56` khớp hệt chuỗi toán tử.


### Model 2 — Rel98 Linear Ranking Policy (Câu 11–16)

**11. Counterfactual labels có độc lập với learned policy không?**
Có (`MODEL2_LONG_HORIZON_AND_CURVED_DOMAIN_REPORT.json`, mục `d2_non_circular_counterfactual_oracle`): oracle 6 lớp được tính hoàn toàn bởi thuần `M0` (`optimized-s2-cpseq-stage-b-progress`, `policy_guide = None`, không có sự tham gia của `Rel98` hay v5) trên `50` nhóm (`34` đa diện + `16` mặt cong, `73` cặp phân biệt rõ `SHORTENS_TO_GOAL: 32`, `NEUTRAL_SOLVABLE: 59`, `LENGTHENS_SOLVABLE: 4`, `NON_GOAL_DISTRACTOR: 47`, `DEAD_END_OR_UNSOLVED: 10`).

**12. Rel98 có thực sự hỗ trợ long-horizon decisions không?**
Có trên đa diện dài (`MODEL2_LONG_HORIZON_GAIN_VERIFIED`): cặp counterfactual `min_remaining >= 2` đạt `17/20 (0.85)`, `>= 3` đạt `10/13 (0.7692)`; trên E2E tầng sâu `deep_horizon_fp_ge6`, `Rel98` giảm Stage-A trên **`development_185`** (`n=14`: `9.7143 -> 7.5714`, W/T/L = **`9/5/0`**) và **`Holdout150`** (`n=61`: `14.2951 -> 7.623`, W/T/L = **`53/8/0`**, 0 thua).

**13. Curved multi-action learned gain đã được xác lập chưa?**
**Chưa xác lập trên E2E (`CURVED_DOMAIN_LEARNED_GAIN_NOT_ESTABLISHED`)**: dù xếp hạng cặp counterfactual cong đạt `6/6 (1.0)` và `Rel98` được gọi `30` lần trên `6/10` bài cong đa bước (`8/10` giải được L0–L4 sạch, `2` hình chóp mặt cầu vượt trần `250`), trên cả `8` bài cong giải được thì `cpseq_rel98_fp == cpseq_m0_fp` (`6 vs 6`, `3 vs 3`, `3 vs 3`).

**14. Có reproducible feature deficiency không?**
Có (`d6_98d_feature_audit`): `48/98` chiều không đổi trong nhóm trạng thái (`rel_predicate_state` cả `18` chiều có `weight_l2 = 0.0`, `state_varying = 0`) và `24/98` chiều luôn bằng 0; nhóm hoạt động mạnh nhất là `g6_prerequisite_dag` (`ablation_delta_acc_all = -0.0548`). Biểu diễn 98D bất biến tỷ lệ `k=3` (`max_abs_diff = 0.0`).

**15. Có cần model checkpoint mới không?**
**Không (`FROZEN_REL98_REMAINS_PREFERRED`, `NO_ADDITIONAL_TRAINING_JUSTIFIED`)**: mặc dù D7 kích hoạt huấn luyện có điều kiện (`min_remaining >= 2` acc = `0.85 < 0.90`), ứng viên L2 cục bộ chỉ hòa trên tập validation (`43/43` vs `43/43`) và hòa trên `dev60` (`54` solved, `fp_sum 151 vs 151`, `tot_sum 1193 vs 1193`) nên bị cổng D8 từ chối thăng hạng.

**16. Learned contribution trên matched M0 là bao nhiêu?**
So sánh thuần Model 2 (`B7b_CPSEQ_Rel98` vs `B7_CPSEQ_M0`, `CORRECTED_COMPARATIVE_AND_ABLATION_RESULTS.json`) trên tập giải chung: trên `Holdout150` (`n=120`) giảm `fp_mean` từ `9.0833` xuống **`5.6417`** (`tot_mean` `14.575 -> 12.9`); trên `development_185` (`n=171`) giảm `3.3509 -> 3.117`; trên `Fresh56` (`n=50`) giảm `4.7 -> 3.78` (`tot` `8.34 -> 7.6`), hoàn toàn 0 thua trên mọi kho.


### Construction Quality & Student Projection (Câu 17–21)

**17. Fresh method-equivalence benchmark đạt kết quả thế nào?**
`INDEPENDENT_METHOD_EQUIVALENCE_EVALUATION.json` (tập 37 cặp độc lập `0` trùng CSISV, phủ đủ 9 nhóm E2, gắn nhãn `INTERNAL_MATHEMATICAL_ADJUDICATION_NOT_EXTERNAL_EXPERT_REVIEW`): pre-fix đạt `35/37 (0.9459)` -> post-fix `_COMMUTATIVE_SLOTS_V2` đạt **`36/37 (0.973)`**.

**18. Có false merges hoặc false splits không?**
**0 false merges và 0 false splits** trên cả 37 cặp (`post_fix_false_splits = []`, `post_fix_false_merges = []`). Duy nhất case `CP_EQ_05_comm_centroid_3pts` là đồng nhất vai trò `GIVEN` đối xứng nên cả pre-fix lẫn post-fix đều cho `IDENTICAL_CORE_METHOD` hợp lý.

**19. P75_70 có được bảo toàn không?**
Được bảo toàn 100% (`p75_70_preservation`): cả `B4b`, `B5b`, `B7_CPSEQ_M0`, `B7b_CPSEQ_Rel98` đều đạt `GOAL_VERIFIED`, `3` phương án (`plans=3`), `2` họ định lý khác biệt (`direct_projection_or_formula`, `two_intersecting_lines_perp_plane`), `l0_l4_all_passed = True`.

**20. Có mất meaningful construction strategies không?**
Không (`MEANINGFUL_CONSTRUCTION_STRATEGIES_PRESERVED`): tổng số phương pháp V2 khác biệt (`distinct_methods_v2_total`) trên mọi kho ở `B7b_CPSEQ_Rel98` khớp 100% với `B5b_Frozen_CSISV` (vd `Holdout150`: `228`, `dev185`: `288`, `Fresh38`: `49`), và chất lượng D1–D6 trên `147` case (`251` plans) giữ nguyên `0` lỗi liên tục / `0` aux giả.

**21. Student projection có còn answer disclosure không?**
Không (`SS2_STUDENT_PROJECTION_VERIFIED`): 0 rò rỉ đáp án hay công thức giải trên tất cả `147/147` (`251` plans) tập D1–D6, `14/14` + `13/13` đa mục tiêu Cycle 2, `8/8` bài cong Cycle 2, và toàn bộ `7/7` nhánh × `50/50` case (`76` plans ở nhánh chọn) trên bộ fresh `56` case Cycle 4 (`all_7_arms_student_zero_leak_clean = True`). *(Trong quá trình QA Cycle 4 đã phát hiện & tách hợp lệ tham số trùng số ngẫu nhiên `d=30, r_sec=30` ở `R09`.)*


### Runtime, Latency & Resource Qualification (Câu 22–28)

**22. Heuristic overhead thay đổi bao nhiêu?**
Trên `hard59` (`cProfile`, `STRATEGY_AWARE_M0_EFFICIENCY_REPORT.json`), chi phí tích lũy hàm heuristic giảm từ `1341.442 ms` (`B5_Frozen`) xuống **`1050.602 ms`** (`B7_CPSEQ`, `-21.7%`) nhờ `O2` (`CompiledStrategyGoalContext`, `for_heuristic_only=True`, pre-resolved goal targets), và `build_strategy_aware_prerequisite_plan` giảm `1004.166 -> 292.425 ms` (`-70.9%`).

**23. Candidate generation cost thay đổi bao nhiêu?**
Số trạng thái mở rộng và số `cand_ops` toán học giữ nguyên (`10/10` exact parity ở Cycle 3, `56/56` ở H6), nhưng chi phí gọi phân giải hình học trong quá trình kiểm tra ứng viên & mục tiêu giảm mạnh nhờ `O1 ExactTargetKeyCache`: `_resolve_plane_obj` `-82.6%`, `_resolve_line_obj_exact` `-91.5%`, `Plane3.signed_eval` `-48.5%` số lần gọi.

**24. First-plan latency thay đổi thế nào?**
Trên `wl185` (`mp=1`, `MATCHED_RUNTIME_AND_RESOURCE_QUALIFICATION.json`, trung bình 5 vòng Latin-square), `B7b_CPSEQ_Rel98` đạt **`1275.42 ms`** (`case_p95 = 13.169 ms`) so với `B5b_Frozen_CSISV` `1385.55 ms` (`-8.0%`) và `B4b_Reconciled` `1428.92 ms` (`-10.7%`).

**25. Complete-bundle latency thay đổi thế nào?**
Được cải thiện (`COMPLETE_BUNDLE_EFFICIENCY_IMPROVED`): trên `wl24` (`mp=3`), `plan_sum` giảm `653.17` (`B1_Shipped`) / `608.88` (`B5b_Frozen`) xuống **`562.87 ms`**, tổng gói E2E (L0–L4 uncached + student projection) giảm `944.9` / `928.17` xuống **`912.76 ms`** (`p95 = 175.876 ms` vs `203.307 ms` ở `B5b`).

**26. Windows mp1/mp3 có đủ evidence không?**
**Đã đo 5 vòng đầy đủ nhưng verdict trung thực là `RUNTIME_NON_INFERIORITY_INCONCLUSIVE` trên contended host**: `B7b` nhanh hơn cả `B5b` lẫn `B4b` ở cả `mp=1` (`1275.42` vs `1385.55 ms`) và `mp=3` (`5544.66` vs `6479.61 ms`, `hard59` `1899.86` vs `2150.2 ms`), nhưng tải CPU máy chủ dao động `11.0%`–`72.0%` vượt trần yên tĩnh `15%` theo giao thức.

**27. Linux mp1/mp3 có đạt không?**
**Chưa đo (`LINUX_RUNTIME_QUALIFICATION_NOT_MEASURED`)**: Docker Desktop daemon không hoạt động trong môi trường hiện tại (`npipe:////./pipe/dockerDesktopLinuxEngine` không tồn tại), do đó không gán nhãn PASS hay suy diễn thông số Linux.

**28. Memory và CPU trade-offs là gì?**
Trên `wl185` (`mp=3`), bộ nhớ heap Python đo bằng `tracemalloc` tách riêng ở `B7b_CPSEQ_Rel98` đạt **`12.4113 MiB`** (tương đương `B5b` `12.1864 MiB`, thấp hơn `B1_Shipped` `16.7113 MiB`). Lưu ý PSAPI working set trên Windows 11 trả về `None` nên không thay thế được đo RSS OS; không ghi nhận rò rỉ chéo request.


### Scientific Publication & Novelty (Câu 29–36)

**29. Những công trình cạnh tranh trực tiếp nào đã đọc toàn văn?**
Đã tải và kiểm tra toàn văn HTML arXiv (`FULL_TEXT_HTML_VERIFIED`) cho **`9`** công trình: `AlphaGeometry2` (`2502.03544`), `TongGeometry` (`2412.10673`), `Geoint-R1` (`2508.03173`), `SolidGeo` (`2505.21177`), `Hilbert-Geo` (`2605.16385`), `Omni-Geo` (`2610.04280`), `NeSyGeo` (`2505.17121`), `AGPT` (`1711.07154`), `GeoGebra Discovery` (`2201.07362`), và siêu dữ liệu/tóm tắt cho `AlphaGeometry` *Nature* 2024, `Xu/Fern/Yoon` *JMLR* 2009, `Garrett et al.` IJCAI 2016.

**30. Proposed research gap có còn đứng vững không?**
**Đứng vững trong phạm vi đã khảo sát (`RESEARCH_GAP_SUPPORTED_WITHIN_REVIEWED_SCOPE`)** nếu phát biểu trung thực hẹp lại: chưa có hệ nào trong 9 công trình 3D solver (`Geoint-R1`, `Hilbert-Geo`, `Omni-Geo`) hoặc 2D tutor (`AGPT`, `GeoGebra Discovery`) kết hợp đồng thời (1) lập kế hoạch dựng phụ đa bước 3D trên kernel Gram chính xác, (2) tiếp diễn đa chiến lược `W128` khử trùng lặp giao hoán (`canonical_method_signature_v2`), (3) định hướng tuyến tính 98D dưới 50ms CPU thuần offline, và (4) tách chiếu `student-construction-bundle/1` không lộ đáp án.

**31. Đóng góp thuật toán nào có evidence mạnh nhất?**
Bộ 3 kết hợp trong **`B7b_CPSEQ_Rel98`**: (1) `Strategy-Aware Prerequisite DAG + Exact Target Resolution (O1+O2)` chứng minh bằng `p_Holm < 1e-6` trên `Holdout150`, `Fresh38`, `Fresh56` và `8,672` bit-identical parity; (2) khử trùng lặp phương pháp giao hoán (`36/37`, 0 false split/merge); và (3) `Rel98` + `W128` giữ 0 thua định lý và giảm mở rộng tầng sâu + Stage-B.

**32. Những tuyên bố nào chưa đủ căn cứ?**
6 tuyên bố bị nghiêm cấm khẳng định ở mức hiện tại: (1) chất lượng đầu ra HTTP tích hợp SS1+SS2; (2) độ chính xác trên benchmark độc lập H-1; (3) hiệu quả sư phạm trên lớp học thật / chuyên gia ngoài; (4) xác minh triển khai production; (5) lợi ích học máy E2E trên hình mặt cong (`CURVED_DOMAIN_LEARNED_GAIN_NOT_ESTABLISHED`); (6) thông lượng runtime trên Linux 4c4g hay host Windows không tải nền.

**33. Bài báo nên tập trung phạm vi SS2 hay integrated system?**
**Phạm vi SS2 (`Learning-Guided Symbolic Construction Planning`)** làm trục chính vì toàn bộ bằng chứng thực nghiệm đối chứng sạch (`all 7/14 arms`, `5` kho + `Fresh56` + `wl185/wl24`) đều thuộc SS2; hệ thống Neuro-Symbolic hoàn chỉnh (kết hợp `Model 1` trích xuất tiếng Việt) chỉ nên trình bày như kiến trúc tổng thể Axo kèm tuyên bố minh bạch rằng integrated E2E + H-1 chưa được nghiệm thu ở làn SS2 này.

**34. Có cần điều chỉnh thuật ngữ phương pháp không?**
**Có (`CRITICAL`):** Mô tả `Rel98` đúng là **chính sách xếp hạng tuyến tính 98 chiều (`architecture.hidden = 0`, adaptive M0 ambiguity gate)** kế thừa dòng Learning-to-Rank trong lập kế hoạch ký hiệu (*Xu et al. 2009; Garrett et al. 2016*), không gọi là mạng nơ-ron sâu; gọi tầng SS2 là *Learning-Guided Symbolic Construction Planning* trong tổng thể *Neuro-Symbolic* của Axo.

**35. Những bảng kết quả nào đủ điều kiện đưa vào manuscript?**
Đầy đủ **10 bảng (`Table 1`–`Table 10`)** trong `PUBLICATION_EVIDENCE_PACKAGE.md`, toàn bộ được trích tự động từ JSON đã khóa mã băm `SHA256SUMS.txt` với khoảng tin cậy Bootstrap 4000 lần và chỉnh đa kiểm định Holm-Bonferroni.

**36. Những thực nghiệm nào còn thiếu trước submission?**
(1) Đo runtime 5 vòng `mp=1/mp=3` trên Windows hoàn toàn yên tĩnh (`CPU <= 15%`) và Linux 4c/4g container; (2) đánh giá chuyên gia sư phạm / giáo viên toán độc lập trên bộ cặp tương đương 37 cặp và chất lượng bước dựng D1–D6; (3) nghiên cứu lớp học / A-B sư phạm với học sinh.


### Final Adoption & Integration Readiness (Câu 37–40)

**37. Nên giữ reconciled W128, CSISV hay CPSEQ?**
**Chọn `CPSEQ` (`B7b_CPSEQ_Rel98` = engine `optimized-s2-cpseq-stage-b-progress` + frozen `unified_rel98_consolidated`):** đạt 100% tương đương toán học, kế hoạch, phương pháp V2 và `operator_lineage` với `Frozen CSISV`, đồng thời khắc phục hồi quy trễ heuristic `O1+O2`, vượt `Reconciled W128` ở cả Stage-A (`Holdout150` `8.98 -> 5.64`, `Fresh56` `4.62 -> 3.78`) lẫn runtime.

**38. Original integration baseline có còn nguyên vẹn không?**
**Còn nguyên vẹn 100% (`ORIGINAL_INTEGRATION_BASELINE_PRESERVED`)**: `test_cpseq_acceptance_gates.py` và `raw/regression_receipts.json` chứng nhận `DEFAULT_SEARCH_ENGINE == 'optimized'`, `DEFAULT_MODEL2_POLICY_PROFILE == 'v5_shipped'`, `CACHE_VERSION == 166`, `operator_contract_hash_v2() == 'be5d09cbf387319c'`, `historical_freeze 11/11 PASS`, `WT-MAIN` và `WT-03` không bị chạm.

**39. SS1 có thể tích hợp baseline cũ mà không chờ research mới không?**
**Có thể hoàn toàn**: vì toàn bộ profile CPSEQ đều là chế độ opt-in cô lập qua `SEARCH_ENGINES['optimized-s2-cpseq-stage-b-progress']`, không đổi mặc định production (`optimized` / `v5_shipped`) hay schema API/cache 166; SS1 có thể tiến hành tích hợp theo lịch mà không phụ thuộc kết quả nghiên cứu tiếp theo.

**40. Có cần tiếp tục phát triển độc lập SS2 trước v1.0 không?**
**Không bắt buộc mở thêm nghiên cứu model hay mở rộng toán tử trước Axo v1.0** (`NO_ADDITIONAL_TRAINING_JUSTIFIED`); ứng viên nghiên cứu `B7b_CPSEQ_Rel98` đã đạt chuẩn baseline khoa học cho đề tài/bài báo ở phạm vi SS2, chuyển sang trạng thái chờ phê duyệt tích hợp của Owner (`OWNER_INTEGRATION_APPROVAL_PENDING`).


## 3. Các Điểm Không Được Phép Tuyên Bố Quá Mức (§20 Non-Claims)

- `INTEGRATED_SYSTEM_NOT_QUALIFIED` (SS1+SS2 HTTP end-to-end chưa chạy ở làn SS2)
- `INTEGRATED_HTTP_OUTPUT_NOT_VERIFIED`
- `INDEPENDENT_H1_VALIDATION = NOT_MEASURED`
- `EXTERNAL_PEDAGOGICAL_EFFECTIVENESS_NOT_MEASURED`
- `PRODUCTION_DEPLOYMENT_VERIFIED = NO`
- `CURVED_DOMAIN_LEARNED_GAIN_NOT_ESTABLISHED` (`8/10` giải được E2E nhưng `Rel98 == M0` ở Stage-A trên cả `8` bài)
- `RUNTIME_NON_INFERIORITY_INCONCLUSIVE` trên contended Windows host & `LINUX_RUNTIME_QUALIFICATION_NOT_MEASURED` (`docker` không chạy)
