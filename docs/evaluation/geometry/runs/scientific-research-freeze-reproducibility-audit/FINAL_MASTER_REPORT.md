# Final Master Report — Scientific Research Freeze & Reproducibility Audit (`SRFRA`)

- **Run ID:** `scientific-research-freeze-reproducibility-audit`
- **Stop State:** **`SESSION2_SCIENTIFIC_RESEARCH_FREEZE_AND_REPRODUCIBILITY_AUDIT_REVIEW`** · **Approval:** `OWNER_INTEGRATION_APPROVAL_PENDING`
- **Exact Frozen Evaluated Product Source Subject:** `28b0d933a92c3d0a899826cdff7d6ab0ae5faf54` (`backend/app` git tree `38432de48f5cc07d807b57775e4b65928a67c39e` — bit-for-bit identical through `4be8c6ce27c31cb1b8d8611b63bbc19702e2c00f` and SRFRA `HEAD`)
- **Frozen Method:** **`B7b_CPSEQ_Rel98`** (`optimized-s2-cpseq-stage-b-progress` + `unified_rel98_consolidated` `SHA efc30dde...`, `hidden = 0`)
- **Inherited Full Geometry Regression (on identical `backend/app`):** `14,058 passed, 6 skipped, 14 deselected, 13 xfailed, 2 warnings, 0 failed` (`CPSEQ`) · **SRFRA Targeted Checks:** Historical Freeze `PASS (11/11)`, Cache Lock `166 PASS`, Targeted Pytest **`55 passed, 0 failed`**.

## Executive Freeze Synthesis
SRFRA đã kiểm toán và khóa phương pháp **`Learning-Guided Symbolic Construction Planning`** (`M0` Target-Resolved AND/OR Prerequisite Planning trên hạt nhân `Fraction`/`Radical` Gram chính xác + tối ưu kỹ thuật `O1/O2` + cửa sổ `W128` + `Rel98` tuyến tính 98 chiều `hidden=0`). Mọi sai lệch diễn giải của CPSEQ (`12/159/0` vs typo `7/164/0`, phạm vi `p_Holm < 1e-6`, URL `xu09c.html` & `iGeoTutor`, và `wl24 phase_profile`) đã được đính chính công khai mà không sửa bất kỳ byte bằng chứng lịch sử nào; toàn bộ trọng số `Rel98` (`3417fb26...`), `6/6` kiểm chứng toán độc lập bằng stdlib, `50/50` Fresh-56 và `37`-pair equivalence đã được tái lập trực tiếp; hai thất bại mặt cầu ngoại tiếp và deadline `1 ms` đã được định vị chính xác vào giới hạn vận hành (`max_depth=8` và cooperative loop polling).

## §16 Final Acceptance Gates (`Gate A`–`Gate I`)
| Gate | Verdict | Direct Evidence |
|---|---|---|
| Gate A — Baseline Integrity | **PASS** | `CPSEQ_SCIENTIFIC_EVIDENCE_AUDIT.json`, `raw/srfra_regression_receipts.json` (`tree=38432de...`, `cache=166`) |
| Gate B — Scientific Evidence Integrity | **PASS** | `CPSEQ_SCIENTIFIC_EVIDENCE_AUDIT.json` (`12/159/0` & dedup `12/155/0`, `36/37` / `37/37`, `p_Holm` bounded) |
| Gate C — Formal Method | **PASS** | `FORMAL_CONSTRUCTION_PLANNING_METHOD.md`, `FROZEN_SCIENTIFIC_METHOD_MANIFEST.json` |
| Gate D — Model Reproducibility | **PASS** | `REL98_TRAINING_PROVENANCE_AND_REPRODUCIBILITY.json` (`cos=1.0, max_diff=0.0`, `50/50`) |
| Gate E — Reliability | **PASS** | `GEOMETRY_FAILURE_AND_DEADLINE_RELIABILITY_REPORT.json` (`depth=12 SOLVED`, `1 ms` recovery clean) |
| Gate F — Scientific Reproducibility | **PASS** | `SCIENTIFIC_RESULTS_REPRODUCTION_REPORT.json`, `tools/reproduce_srfra.py` (`6/6` math, `5/5` stat pools) |
| Gate G — Runtime Qualification | **OPEN_LIMITATION** | `FINAL_RUNTIME_QUALIFICATION.json` (Windows `INCONCLUSIVE` CPU `6.0–83.0%`, Linux `NOT_MEASURED`, `91.195 MiB` peak WS) |
| Gate H — Publication Integrity | **PASS** | `PRIMARY_SOURCE_RESEARCH_GAP_VERIFICATION.md`, `FROZEN_PUBLICATION_EVIDENCE_PACKAGE.md`, `FINAL_SCIENTIFIC_CLAIM_AND_LIMITATION_MATRIX.json` |
| Gate I — Integration Handoff | **PASS** | `SS2_FINAL_RESEARCH_AND_INTEGRATION_HANDOFF.md`, `FINAL_RESEARCH_FREEZE_DECISION.json` (`OWNER_INTEGRATION_APPROVAL_PENDING`) |

## §19 Final Acceptance Questions (`Q1`–`Q42`)

### Q1. CPSEQ actual evaluated source là gì?
Exact product runtime subject được đo là commit **`28b0d933a92c3d0a899826cdff7d6ab0ae5faf54`** (`28b0d933`, tree `38432de48f5cc07d807b57775e4b65928a67c39e`). Commit `4be8c6ce27c31cb1b8d8611b63bbc19702e2c00f` (`4be8c6ce`) và SRFRA `HEAD` hiện tại giữ nguyên **0 thay đổi** trong `backend/app/` (`backend_app_tree_identical_all = True`). (`CPSEQ_SCIENTIFIC_EVIDENCE_AUDIT.json` §A2; `raw/srfra_regression_receipts.json`)

### Q2. W128 Development-185 có bao nhiêu wins, ties và losses?
Từ dữ liệu gốc `comparative_per_case_observations.json`: với `171` dòng solved trùng lặp vị trí lịch sử (positional) là **`12 wins / 159 ties / 0 losses`** (`tot_mean: 28.7544 -> 22.4327`, Wilcoxon `p = 0.000488281`, `r_rb = -1.0`); khi khử 4 `case_id` trùng lịch sử (`167` unique solved IDs) là **`12 wins / 155 ties / 0 losses`** (`29.3473 -> 22.8743`). Con số `7/164/0` trong văn xuôi CPSEQ Q2 đã được xác minh là lỗi ghi chép, còn toàn bộ raw & bảng Table 1 khớp `12/159/0`. (`CPSEQ_SCIENTIFIC_EVIDENCE_AUDIT.json` §A3)

### Q3. Trường hợp sai trong bộ 37 cặp method equivalence thuộc loại nào?
Trong bộ `37` cặp (post-fix `37/37 = 100%` binary, `36/37 = 97.30%` 4-class subtype), ca sai nhãn duy nhất là **`CP_EQ_05_comm_centroid_3pts`**: vàng là `TRIVIAL_REORDERING`, dự đoán hậu sửa là `IDENTICAL_CORE_METHOD` (đều thuộc nhóm nhị phân `EQUIVALENT`, nên 0 false split và 0 false merge hậu sửa; lưu ý đây là post-fix regression nội bộ). (`CPSEQ_SCIENTIFIC_EVIDENCE_AUDIT.json` §A4)

### Q4. Những claims thống kê nào cần thu hẹp?
Thu hẹp hai điểm: (i) Tuyên bố `p_Holm < 1e-6` CHỈ đúng cho Stage-A Wilcoxon cấp bài toán trên `development_185` (`C1, C3`) và `Holdout150` (`C1–C4`), KHÔNG đúng trên `Fresh38` (`min p_Holm = 3.24e-4`), `Fresh56` (`min p_Holm = 1.46e-3`; `vs B4b = 0.5`), `total_expanded`, hay permutation theo 13 cluster trên `Holdout150` (`min p_Holm = 0.03125`); (ii) `Fresh56` nay là corpus xác nhận lịch sử đã lộ diện (không gọi là blind test tương lai), tách biệt `Cliff's delta` (unpaired) với `r_rb` (paired) và báo cáo song song mẫu số toàn bộ input với `common_solved`. (`CPSEQ_SCIENTIFIC_EVIDENCE_AUDIT.json` §A5)

### Q5. Các bảng publication có tái lập được từ raw data không?
**Có — tái lập chính xác 100%** từ `comparative_per_case_observations.json` và `raw/srfra_comparative_per_case_minimal.json` qua `tools/reproduce_srfra.py --recompute-stats` (`exact_match_with_audited_tables = True`, khớp hoàn toàn mọi `W/T/L`, trung bình, trung vị, `p_value`, `r_rb`, `Cliff's d` trên cả 5 pool và parity 100% `B7b == B5b`). (`SCIENTIFIC_RESULTS_REPRODUCTION_REPORT.json` §F4; `raw/srfra_recomputed_stats.json`)

### Q6. Phương pháp target-resolved prerequisite planning được định nghĩa chính xác thế nào?
Được hình thức hóa đầy đủ trong `FORMAL_CONSTRUCTION_PLANNING_METHOD.md`: biểu diễn bài toán thành trạng thái hình học chính xác `S` trên khung mêtric Gram `G`, biên dịch tập mục tiêu `Q` bằng `CompiledStrategyGoalContext` (`O2`), rồi trên mỗi trạng thái xây dựng đồ thị điều kiện tiên quyết phụ thuộc đích AND/OR `G_req(S, Q)` (kèm cơ chế lazy closure `enable_lazy_pending_closure=True` và dùng chung nút tiên quyết đa mục tiêu `MG-1/MG-2`).

### Q7. M0 sử dụng actual search algorithm nào?
**Informed Best-First Search** dùng `heapq` có ngưỡng chặn trùng lặp theo chữ ký chuẩn tắc trạng thái (strict visited signatures, không còn là blind UCS), kết hợp hàng đợi ưu tiên hai giai đoạn: **Stage A** tìm lời giải hợp lệ đầu tiên cực tiểu chi phí mở rộng, **Stage B** tiếp tục khám phá đa phương pháp (lọc trùng phương pháp qua `canonical_method_signature_v2`) tới `max_plans=3` hoặc cửa sổ dừng đình trệ `W128` (`planner.py`). (`FORMAL_CONSTRUCTION_PLANNING_METHOD.md` §3)

### Q8. Đóng góp riêng của Strategy-aware heuristic là gì?
Trên đối chứng `C2` (`B7_CPSEQ_M0` vs `B4_Reconciled_M0`) tại cùng `max_plans=3` và `W128`, strategy-aware heuristic giảm mean `fp` trên `Holdout150` từ `12.6583` xuống `9.0833` (`p_Holm = 5.40e-8` Wilcoxon, `r_rb = -1.0`), và trên `dev185` (`p_Holm = 1.32e-5`). (`CPSEQ_SCIENTIFIC_EVIDENCE_AUDIT.json`; `FROZEN_PUBLICATION_EVIDENCE_PACKAGE.md` Table 2–3)

### Q9. O1/O2 cải thiện computational cost bao nhiêu?
Bảo toàn `0.0` sai khác điểm heuristic qua `8,672` kiểm tra và parity 100% số bước/phương án so với `B5_Frozen_CSISV`, đồng thời giảm clean wall-clock `hard59` từ **`3973.37 ms` (`B4`)** và **`2529.96 ms` (`B5_CSISV`)** xuống **`2429.49 ms` (`B7_CPSEQ`)** (`1.0414x` nhanh hơn `B5`, tỷ lệ `0.6114` so với `B4`; giảm sâu cumulative time của `build_strategy_aware_prerequisite_plan` từ `1004.17 ms` -> `292.43 ms` và `_resolve_plane_obj` từ `609.64 ms` -> `106.19 ms`). (`FROZEN_PUBLICATION_EVIDENCE_PACKAGE.md` Table 4)

### Q10. M0 có mathematical guarantees và operational limitations nào?
**Bảo đảm toán học:** tính đúng đắn hình học *soundness* và kiểm chứng bất biến `L0–L4` do mọi phép dựng thực thi trên hạt nhân `Fraction`/`Radical` Gram chính xác và không lộ đáp án ở `student-construction-bundle/1`. **Hạn chế vận hành:** tìm kiếm có chặn (`max_depth=8`, `max_expanded_states=250`, `max_candidate_operators=600`, `W128`) nên **không bảo đảm đầy đủ toàn cục (completeness) hay tối ưu toàn cục (global optimality)**. (`FORMAL_CONSTRUCTION_PLANNING_METHOD.md` §5)

### Q11. Rel98 thực sự được huấn luyện như thế nào?
Huấn luyện từ commit `7df41876384e1d40b5c1103fa81f0e5375b46699` bằng `_train_v5_model` (`run_amocl_cycle2_multiobjective_learning.py`): hồi quy logistic phân cặp tuyến tính có trọng số (`hidden = 0`, `L2 = 0.001`, Adam `beta1=0.9, beta2=0.999, lr=0.035, epochs=38, seed=20261224`) sau chuẩn hóa z-score theo đặc trưng trên 98 chiều. (`REL98_TRAINING_PROVENANCE_AND_REPRODUCIBILITY.json` §D1)

### Q12. Feature vector gồm những thành phần nào?
`construction-policy-features/5` (`V5_RELATIONAL_FEATURE_NAMES`, **98 chiều**): loại đối tượng mục tiêu (`7`), siêu dữ liệu hành động/độ sâu/heuristic trạng thái (`14`), trạng thái vị từ quan hệ hiện tại `rel=...` (`18` chiều — mang trọng số `0.0` trong `Rel98`), đặc trưng khớp mục tiêu `g1_` (`6`), mật độ/liên kết đồ thị `g2_` (`11`), nguồn gốc/cũ mới `g3_` (`6`), chi phí/ngân sách `g4_` (`6`), tín hiệu hình học `v3_` (`8`), đặc trưng đồ thị tiên quyết `g6_prereq_` (`10`), và ngữ cảnh Stage-B `v5_` (`10`). (`FROZEN_SCIENTIFIC_METHOD_MANIFEST.json`)

### Q13. Supervision được tạo từ đâu?
Tổng hợp trong `amocl_train_dev_v5_multiobjective.json` (`pool_unified = 306` nhóm gồm `agci_train_stage_a + ms_dev_stage_a + 3 * agci_train_stage_b`, `788` cặp có trọng số) từ các quỹ đạo dựng đã kiểm chứng (`VERIFIED_COST_DOMINANCE`, `VERIFIED_DIVERSITY_DOMINANCE`, `CENSORED_EFFORT_BOUND_DOMINANCE`) và nhãn phản chứng phản-thực từ bounded pure-M0 (`max_exp=250, depth=8`, chỉ là bounded search oracle chứ không phải global optimality oracle). (`REL98_TRAINING_PROVENANCE_AND_REPRODUCIBILITY.json` §D2–D3)

### Q14. Training/development/evaluation split có hợp lệ không?
**Phân tách chặt với tập kiểm định ngoài, nhưng `dev185` bị lộ với train:** `amocl_train_dev_v5_multiobjective.json` có **0 bài toán trùng lặp** (`direct` và `ms_dev_` stripped) với `Holdout150`, `Fresh56`, và tập đa hành động mặt cong, nhưng **`ms_dev_stage_a` (`69` bài) nằm trong `pool_unified`**, nên `development_185` CHỈ là tập phát triển/hồi quy, tuyệt đối không dùng làm bằng chứng đánh giá tổng quát hóa độc lập cho `Rel98`. (`REL98_TRAINING_PROVENANCE_AND_REPRODUCIBILITY.json` §D2)

### Q15. Có tái lập được original training pipeline không?
**Có — `TRAINING_PIPELINE_REPRODUCED`** trong một chạy sạch độc lập hết **`1376.51 ms`** trực tiếp từ script lịch sử & dữ liệu nguồn `amocl_train_dev_v5_multiobjective.json`. (`raw/rel98_reproduced_scratch_receipt.json`)

### Q16. Có tái lập được weights hoặc functional behavior không?
**Tái lập chính xác bit-per-bit (`WEIGHTS_BIT_IDENTICAL_REPRODUCED`):** `repro_weights_sha256 == orig_weights_sha256` (`3417fb2678a680d9...`), `max_abs_weight_diff = 0.0`, `max_abs_mean_diff = 0.0`, `weight_cosine_similarity = 1.0`, và khớp quỹ đạo Stage-A/B trên **`50/50`** bài dương `Fresh56`. (`REL98_TRAINING_PROVENANCE_AND_REPRODUCIBILITY.json` §D6)

### Q17. Long-horizon learned contribution đến mức nào?
**Có ích rõ trên bài đa diện sâu, chưa chứng minh trên mặt cong và giảm ở horizon xa:** giảm Stage-A `fp_mean` trên `Holdout150` (`9.0833 -> 5.6417`, `59W/61T/0L`, `p=1.96e-11`) và `Fresh56` (`4.70 -> 3.78`, `p_Holm=0.0234375`), đạt `17/20 (0.85)` tại `min_remaining >= 2` và `10/13 (0.7692)` tại `>= 3` (cả 3 lỗi nằm tại `P75_05_dpp_rhomb` chọn `op.triangle_orthocenter` trước bước mặt phẳng/đường thẳng do 18 trọng số `rel=` bằng `0.0`). Trên mặt cong E2E không đổi `fp` (`8/8` hòa `M0`). (`REL98_TRAINING_PROVENANCE_AND_REPRODUCIBILITY.json` §D4)

### Q18. Tại sao giữ Frozen Rel98?
Vì (i) tái lập bit-per-bit và nguồn gốc hoàn chỉnh; (ii) tạo mức giảm Stage-A `fp` ổn định không làm suy giảm tỷ lệ giải đúng trên khối đa diện; (iii) ứng viên conditional fine-tune thất bại tiêu chí kiểm định (Q19); và (iv) không phát sinh rủi ro phá vỡ hợp đồng hoặc sai lệch baseline. (`REL98_TRAINING_PROVENANCE_AND_REPRODUCIBILITY.json` §D7)

### Q19. CPSEQ conditional candidate thất bại ở tiêu chí nào?
Dù vượt ngưỡng trigger `0.9` trên `long_horizon_ge2 = 0.85` và được fine-tune bằng `30` cặp, trên cả validation counterfactual (`43/43` = `1.0` vs `43/43` = `1.0`) lẫn lát cắt `60` bài dev (`54/60`, `fp_sum = 151` vs `151`, `tot_sum = 1193` vs `1193`) đều **hòa tuyệt đối 0 cải thiện**, không đạt tiêu chí bắt buộc vượt trội rõ ràng (`promoted = False`). (`REL98_TRAINING_PROVENANCE_AND_REPRODUCIBILITY.json` §D5)

### Q20. Hai hosted-sphere failures thuộc layer nào?
**Layer ngân sách tìm kiếm / giới hạn độ sâu (`Search Budget / max_depth=8` trong `planner.py`)**, KHÔNG phải thiếu toán tử hay lỗi hạt nhân: cả 3 mục tiêu đơn lẻ của `CPSEQ_HOSTED_SPH_1` và `CPSEQ_HOSTED_SPH_2` giải trong `3–12` mở rộng; cặp `G0+G1` tốn `7` bước, `G0+G2` tốn `8` bước, còn tổ hợp cả 3 mục tiêu đòi hỏi tối thiểu **`9` bước dựng tuần tự** (`> max_depth=8`). Khi nới chỉ `max_depth=12` (bất biến mọi thứ khác), cả 2 bài giải hoàn hảo trong **`10` mở rộng / `9` bước**, L0–L4 & student clean 100%. (`GEOMETRY_FAILURE_AND_DEADLINE_RELIABILITY_REPORT.json` §E1–E4)

### Q21. Có cần mở rộng operator inventory không?
**Không.** Tất cả toán tử cần cho mặt cầu ngoại tiếp tứ diện vuông, thiết diện mặt phẳng–mặt cầu và khoảng cách đã tồn tại và hoạt động chính xác khi không chạm trần `max_depth=8`. Giữ nguyên hợp đồng 33 toán tử & `operator_contract_hash_v2() = be5d09cbf387319c`.

### Q22. Deadline hiện là cooperative hay hard?
**Cooperative polling timeout (tự kiểm tra đầu vòng lặp)** tại `planner.py:3325`, KHÔNG phải hard real-time preemption: đo thử probe `1.0 ms` trên `P75_47_mg_rtri` dừng ở `SEARCH_TIMEOUT` sau `2.51 ms` (~1–3 ms trễ cho 1 bước nguyên tử ban đầu), và phục hồi `GOAL_VERIFIED` bình thường ngay sau đó. (`GEOMETRY_FAILURE_AND_DEADLINE_RELIABILITY_REPORT.json` §E5)

### Q23. Có genuine reliability defect cần sửa không?
**Không có lỗi đúng đắn toán học hay rò rỉ bộ nhớ/ngoại lệ cần vá trong `backend/app/simulation/`.** Điểm yếu telemetry `phase_profile` trong harness đo kiểm `run_srfra_cycle4_runtime.py` (không phải code sản phẩm) đã được vá ở Cycle 4; mọi hành vi sản phẩm `max_depth=8` và cooperative deadline được khóa và ghi minh bạch làm giới hạn vận hành.

### Q24. Những limitations nào cần giữ trong bài báo?
6 giới hạn bắt buộc (đều có trong Table Limitations và Claim Matrix): (1) `ms_dev` overlap & exposure của 5 pool + Fresh-56; (2) internal post-fix regression trên 37-pair equivalence & thiếu cluster lớn (`13` cluster trên `Holdout150`); (3) tuyến tính `Rel98` (`hidden=0`, 18 trọng số `rel=`=0, mặt cong `NOT_ESTABLISHED`); (4) `max_depth=8` trên >=9 bước và cooperative deadline overshoot `1–3 ms`; (5) Windows `RUNTIME_NON_INFERIORITY_INCONCLUSIVE` & Linux `NOT_MEASURED`; (6) chưa đo HTTP end-to-end SS1+SS2, `H-1`, hay lớp học thực tế.

### Q25. Exact CPSEQ configuration đã được xác minh chưa?
**Đã xác minh bằng test tự động (`test_srfra_scientific_freeze_and_config.py` — 4/4 PASS):** `AXO_CONSTRUCTION_SEARCH_ENGINE=optimized-s2-cpseq-stage-b-progress`, `AXO_MODEL2_POLICY_PROFILE=unified_rel98_consolidated` (`SHA efc30dde...`), đồng thời phát hiện chi tiết plumbing quan trọng rằng `policy_guide_from_env()` mặc định `timeout_mode='wall_clock'`, cần truyền `timeout_mode='work_units', max_call_work_units=4096` để tái lập cấu hình nghiên cứu. Defaults sản phẩm giữ nguyên (`optimized`, `v5_shipped`, `CACHE_VERSION=166`). (`FROZEN_SCIENTIFIC_METHOD_MANIFEST.json`)

### Q26. Windows qualification có hợp lệ không?
**Chưa đạt chuẩn xác nhận kết luận chính thức (`RUNTIME_NON_INFERIORITY_INCONCLUSIVE`):** dù 4×4 Williams Latin Square đã cân bằng hoàn chỉnh thứ tự arm với trung bình vòng đo được `mp=1` (`B7b=2034.68 ms`, `B5b=2157.37 ms`), `mp=3` (`B7b=6553.44 ms`, `B5b=7328.94 ms`), `B7b/B5b mp=1 p95 CI95 = [0.7902, 0.9593]` và `mp=3 p95 CI95 = [0.8172, 0.9926]`, điều kiện máy yên tĩnh (`CPU <= 15%`) không đạt (`6%–83%` nhiễu nền OS) và `hard59 mp=3 B7b/B5b p95 CI95 = [0.7852, 1.2241]` vượt cận `1.10`. (`FINAL_RUNTIME_QUALIFICATION.json`)

### Q27. Linux 4c/4g có được đo không?
**Không — `LINUX_RUNTIME_QUALIFICATION_NOT_MEASURED`.** Docker daemon trên máy kiểm thử không khả dụng (`dockerDesktopLinuxEngine` không tồn tại). Đây là blocker mở bắt buộc trước giai đoạn tích hợp Candidate 167. (`FINAL_RUNTIME_QUALIFICATION.json`)

### Q28. Planner và complete-bundle latency khác nhau thế nào?
Trên `WL24 (mp=3)` với `B7b_CPSEQ_Rel98`: tìm phương án đầu (`wl24_first_verified_plan_sum_ms`) chỉ hết **`205.45 ms`** (`p95 = 14.547 ms`), cộng Stage B (`1019.62 ms`) thành tổng planner **`1225.07 ms`**; nhưng biên dịch Scene3D đa phương án (`362.63 ms`), tái kiểm chứng `L0–L4` không cache (`210.45 ms`) và chiếu không lộ đáp án (`125.8 ms`) nâng tổng complete-bundle standalone lên **`1928.14 ms`** (`p95 = 382.863 ms`). (`FINAL_RUNTIME_QUALIFICATION.json`)

### Q29. Actual process memory là bao nhiêu?
Đo trực tiếp qua `kernel32.K32GetProcessMemoryInfo` + `tracemalloc` trên full `wl185` (`B7b_CPSEQ_Rel98`): Working Set sau chạy **`77.0 MiB`** (trước chạy `75.266 MiB`), Peak Working Set **`91.195 MiB`**, Pagefile `66.738 MiB`, Peak Python heap `tracemalloc` **`11.9247 MiB`**. (`FINAL_RUNTIME_QUALIFICATION.json`)

### Q30. Runtime claims nào đủ căn cứ công bố?
Chỉ được công bố: (1) Clean `hard59` CPU speedup của `O1/O2` (`1.0414x` vs `B5`, `0.6114` ratio vs `B4`); (2) phân tách chi phí planner vs Scene3D/L0–L4/projection trên `WL24`; (3) bộ nhớ tiến trình Windows `~91.2 MiB peak WS` và `~11.9 MiB tracemalloc peak`; (4) cơ chế hủy cooperative `~2.2–2.5 ms`; đồng thời phải ghi rõ `RUNTIME_NON_INFERIORITY_INCONCLUSIVE` và `LINUX_RUNTIME_QUALIFICATION_NOT_MEASURED`.

### Q31. Những primary sources nào đã được xác minh đầy đủ?
Đã xác minh trực tiếp qua arXiv Atom + full-text HTML (`10` bài: `AG2 2502.03544`, `TongGeometry 2412.10673`, `Geoint-R1 2508.03173`, `SolidGeo 2505.21177`, `Hilbert-Geo 2605.16385`, `Omni-Geo 2610.04280`, `NeSyGeo 2505.17121`, `AGPT 1711.07154`, `GeoGebra Discovery 2201.07362`, `Garrett et al. 1608.01302`), JMLR mở (`xu09c.html` cho Xu, Fern & Yoon 2009 — sửa lỗi `xu09b.html` của CPSEQ), Crossref Nature DOI (`10.1038/s41586-023-06747-5`), và OpenAlex `W2282070325` cho `iGeoTutor` (IJCAI 2015, Paper #172; ghi nhận chưa parse local PDF vì `ijcai.org` reset TLS). (`PRIMARY_SOURCE_RESEARCH_GAP_VERIFICATION.md`)

### Q32. Nghiên cứu trước nào tương đồng nhất với phương pháp Axo?
Tương đồng gần nhất phân làm 2 trục: (1) Về học xếp hạng tuyến tính trong lập kế hoạch heuristic là **Xu, Fern & Yoon (JMLR 2009, `xu09c.html`)** và **Garrett, Kaelbling & Lozano-Pérez (IJCAI 2016, `1608.01302`)**; (2) Về dựng phụ trợ 3D kèm kiểm chứng hình thức là **Geoint-R1 (2025)**, **Hilbert-Geo (2026)**, **Omni-Geo (2026)**; (3) Về giáo dục khám phá dựng phụ trợ không giải thay học sinh (trên 2D) là **iGeoTutor (2015)** & **AGPT (2017)**. (`PRIMARY_SOURCE_RESEARCH_GAP_VERIFICATION.md` §H3–H5)

### Q33. Khoảng trống nghiên cứu có còn đứng vững không?
**Có trong phạm vi đã thu hẹp (`RESEARCH_GAP_SUPPORTED_WITHIN_REVIEWED_SCOPE` & `SCIENTIFIC_NOVELTY_PARTIALLY_ESTABLISHED`):** Không được tuyên bố là người đầu tiên dùng linear LTR cho planning hay giáo dục dựng hình, nhưng giao điểm tích hợp *lập kế hoạch điều kiện tiên quyết AND/OR trên hạt nhân 3D Gram hữu tỉ/căn thức + Rel98 tuyến tính có kiểm soát + chuẩn hóa đa phương pháp giao hoán Stage B + gói dựng hình 3D hoàn chỉnh không lộ đáp án `student-construction-bundle/1`* là đóng góp tổ hợp có căn cứ.

### Q34. Đóng góp khoa học chính xác của SS2 là gì?
Tổ hợp chặt 4 lớp: (i) Phương pháp *Target-Resolved AND/OR Prerequisite Planning* `M0` + `W128`; (ii) Tăng tốc kỹ thuật `O1/O2` bảo toàn parity toán học tuyệt đối; (iii) Chính sách tuyến tính tái lập bit-per-bit `Rel98` (`hidden=0`) cho khối đa diện sâu; và (iv) Kiểm chứng không cache `L0–L4` + `canonical_method_signature_v2` + chiếu học sinh không lộ đáp án (`student-construction-bundle/1`). (`FROZEN_PUBLICATION_EVIDENCE_PACKAGE.md` §I1)

### Q35. Những kết quả nào đủ điều kiện đưa vào manuscript?
Đủ điều kiện đầy đủ: (1) Định nghĩa hình thức toán học & độ phức tạp `M0 + Rel98`; (2) Đối chứng Stage-A/B trên 5 pool lịch sử + `Fresh56` kèm ma trận `p_Holm`, `r_rb`, `Cliff's d`, cluster permutation & giải trình phân tách vai trò dataset; (3) Hiệu năng & `cProfile` `O1/O2` trên `hard59`; (4) Truy xuất & tái lập bit-per-bit `Rel98`; (5) Phân tích thất bại có kiểm soát (`hosted-sphere max_depth=8 -> 12` & cooperative `1 ms` timeout) + 6/6 kiểm chứng toán độc lập + 10 ví dụ dựng hình thực + bộ tài liệu tham chiếu sơ cấp.

### Q36. Những kết quả nào chưa đủ điều kiện công bố?
KHÔNG đủ điều kiện khẳng định làm kết quả đạt/xác nhận trong manuscript (chỉ ghi ở Limitations/Pending): Windows `RUNTIME_NON_INFERIORITY_INCONCLUSIVE`, `LINUX_RUNTIME_QUALIFICATION_NOT_MEASURED`, tính tổng quát hóa E2E trên mặt cong (`NOT_ESTABLISHED`), đánh giá sư phạm/lớp học (`NOT_MEASURED`), kết quả HTTP đầu-cuối SS1+SS2, và bất kỳ đánh giá `H-1` độc lập nào.

### Q37. Phạm vi bài báo nên giới hạn ở SS2 hay toàn hệ thống?
**Giới hạn rõ ở SS2 (`Learning-Guided Symbolic Construction Planning` + Educational Simulation Verification/Projection) trên đầu vào cấu trúc đã xác minh**, đặt trong bối cảnh kiến trúc Neuro-Symbolic tổng thể của Axo (`Model 1` là biên ngoài SS1, nêu rõ các thành phần ngoài SS2 chưa đánh giá chung).

### Q38. Original integration baseline còn recoverable không?
**Còn recoverable nguyên vẹn qua Git:** `864cbe26d239cb1a28383db89bc6359f90284b04` (`864cbe26`, tổ tiên đã kiểm chứng của `HEAD`) cùng `DEFAULT_SEARCH_ENGINE='optimized'`, `DEFAULT_MODEL2_POLICY_PROFILE='v5_shipped'`, `CACHE_VERSION=166` giữ nguyên chưa hề bị ghi đè. (`SS2_FINAL_RESEARCH_AND_INTEGRATION_HANDOFF.md` §J1)

### Q39. CPSEQ có đủ cơ sở làm preferred integration candidate không?
**Có đủ cơ sở làm preferred *SS2 research integration candidate* (`B7b_CPSEQ_Rel98` trên `28b0d933`):** giữ `0` regressed solves, cải thiện mạnh Stage-A/B và `O1/O2`, vượt `100%` targeted regression (`55 passed`) và kế thừa trọn vẹn `14,058 passed / 0 failed` trên `backend/app` giống hệt từng byte, với điều kiện bắt buộc hoàn tất 3 bước kiểm định liên-tầng ở Q41 trước khi tạo Candidate 167 hay đổi defaults.

### Q40. Có cần tiếp tục phát triển M0/Model 2 độc lập trước v1.0 không?
**Không.** Chốt dừng phát triển thuật toán và huấn luyện Model 2 độc lập tại mốc SRFRA (`NO_ADDITIONAL_MODEL2_TRAINING_REQUIRED`). Mọi thay đổi tiếp theo chỉ diễn ra ở cửa sổ Coordinated Integration có Owner phê duyệt.

### Q41. Những công việc nào còn phải chờ coordinated integration?
(1) Nối & xác nhận `timeout_mode` (`work_units=4096` vs `wall_clock`) khi bật `unified_rel98_consolidated` trong môi trường serving; (2) Đóng blocker `HTTP_STUDENT_ANSWER_DISCLOSURE_RELEASE_BLOCKER` trên luồng `POST /api/analyze` SS1+SS2; (3) Đo Linux `4-vCPU / 4-GiB` container qualification; (4) Đánh giá độc lập đầu-cuối trên `H-1` sau khi Owner cho phép.

### Q42. Owner có thể bắt đầu viết bài báo từ bộ bằng chứng nào?
Có thể bắt đầu viết ngay từ bộ khóa tại `docs/evaluation/geometry/runs/scientific-research-freeze-reproducibility-audit/`: (1) `FORMAL_CONSTRUCTION_PLANNING_METHOD.md`; (2) `FROZEN_PUBLICATION_EVIDENCE_PACKAGE.md` (đủ 10 bảng, 10 ví dụ thực, glossary VI/EN & limitations); (3) `FINAL_SCIENTIFIC_CLAIM_AND_LIMITATION_MATRIX.json`; (4) `PRIMARY_SOURCE_RESEARCH_GAP_VERIFICATION.md`; và kiểm tái lập 100% bằng `tools/reproduce_srfra.py --verify --recompute-stats --json`.

## §20 Final Verdicts & Explicitly NOT-Claimed Boundaries
- **Issued Verdicts:** `CPSEQ_SCIENTIFIC_EVIDENCE_RECONCILED`, `SCIENTIFIC_METHOD_FROZEN`, `FORMAL_METHOD_SPECIFICATION_VERIFIED`, `FROZEN_REL98_PRESERVED`, `REL98_TRAINING_PROVENANCE_RECOVERED`, `TRAINING_PIPELINE_REPRODUCED`, `SCIENTIFIC_RESULTS_REPRODUCED`, `HOSTED_SPHERE_FAILURES_ATTRIBUTED`, `COOPERATIVE_DEADLINE_LIMITATION_DOCUMENTED`, `NO_ADDITIONAL_MODEL2_TRAINING_REQUIRED`, `RUNTIME_NON_INFERIORITY_INCONCLUSIVE`, `LINUX_RUNTIME_QUALIFICATION_NOT_MEASURED`, `RESEARCH_GAP_SUPPORTED_WITHIN_REVIEWED_SCOPE`, `SCIENTIFIC_NOVELTY_PARTIALLY_ESTABLISHED`, `PUBLICATION_EVIDENCE_FROZEN`, `MANUSCRIPT_DRAFT_READY`, `ORIGINAL_INTEGRATION_BASELINE_PRESERVED`, `SS2_SCIENTIFIC_RESEARCH_BASELINE_READY`, `SS2_FINAL_INTEGRATION_HANDOFF_READY`, `OWNER_INTEGRATION_APPROVAL_PENDING`.
- **Explicitly NOT Claimed:** `INTEGRATED_SYSTEM_QUALIFIED`, `INTEGRATED_STUDENT_HTTP_OUTPUT_VERIFIED`, `INDEPENDENT_H1_VALIDATED`, `EXTERNAL_PEDAGOGICAL_EFFECTIVENESS_VERIFIED`, `PRODUCTION_DEPLOYMENT_VERIFIED`.
- **Final Stop Condition:** **`SESSION2_SCIENTIFIC_RESEARCH_FREEZE_AND_REPRODUCIBILITY_AUDIT_REVIEW`**.
