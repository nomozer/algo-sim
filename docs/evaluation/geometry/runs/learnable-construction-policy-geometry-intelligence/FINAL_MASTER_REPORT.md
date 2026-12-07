# BÁO CÁO TỔNG HỢP CHIẾN DỊCH SESSION 2 — `learnable-construction-policy-geometry-intelligence`

**Nhánh Git:** `feat/geometry-model2-development`  
**Worktree Session 2 (`SS2_WT`):** `D:\Documents\projects\algo-sim\.superpowers\worktrees\geometry-model2-development`  
**Mốc nền (`Candidate 166` / `main`):** `2864d1fb58693e8dac55649ab5af25cd405be6ff` (hợp nhất C166 tại `c97313f491018e0be294cf0e20cdc3f8523066a0`)  
**Các commit kỹ thuật của chiến dịch:**
- Cycle 1 (`92d17869fb2c21016250d3cdc0c1511e7778b733`): Căn chỉnh provenance bridge/Adapter4, hình chiếu vuông góc (`ln_057..064`), đóng 3 ca `Prospective_75`, áp dụng hai bản vá `presentation_l5_and_method_labels.patch` & `candidate_invariance_angle_lines.patch`.
- Cycle 3 (`3ce8c0770e6e9702f28d2887bf337b9eccd055aa`): Ba lát cắt hình học nâng cao (`H1` mặt cầu–mặt phẳng, `H2` thiết diện nón/trụ hữu hạn, `H3` mặt cầu nội tiếp đa diện lồi `lfa_nf_10` = `3a/2`), mở rộng `29 -> 33` toán tử và `20 -> 30` loại mục tiêu, ghim tương thích domain V1 (`a6dd514b48a50638`).
- Cycle 2 (`48fe61f87e34a02da86c9b21713bb42bce31d079`): Lược đồ đặc trưng V2 (`construction-policy-features/2`, `133` chiều -> `130` chiều rút gọn), chấm điểm thưa hợp nhất nhanh + bộ đếm `L1` tách biệt, học đối chứng counterfactual + correction (`K6`) tạo ứng viên `axo-construction-policy-v6-candidate.json` (`10,466` B), và thực nghiệm đối chứng 5 vòng xen kẽ trên `5` nhánh (`arms`).
- Cycle 4 Scene3D Fix (`e3065835bbafb323394946bac88e942c65bd39b0`): Khắc phục triệt để phát hiện của kiểm thử tự động Cycle 4 trên `curved_section3` / `curved_solid3` trong `presentation_adapter.py` / `operators.py` / `objects.py`, đưa `H2` đạt `100%` `verify_full_proof_and_scene(..., scene3d=sc, strict_node_replay=True)`.
- Cycle 4 Contract Test Alignment (`12fdd4bea77b581e47ba0e173431809ad83c3e7a`): Đồng bộ khẳng định `operator_count == 33` và `DEFER_PROPOSE_REGISTRY_ADDITION == 13` trong `test_construction_registry_and_hn11.py`, đưa 32 suite Session 2 đạt **`454 passed, 0 failed`** và 6 suite router/Hybrid/cache đạt **`71 passed, 0 failed`**.

> **Ranh giới minh bạch bắt buộc:** Mọi thí nghiệm trong chiến dịch chạy hoàn toàn ngoại tuyến (`ALLOW_LIVE_AI="0"`, `AXO_MODEL2_ADVISOR_MODE="off"` khi đo tất định, `localhost_ports_opened=0`). Giữ nguyên nguyên trạng: `PRODUCTION_DEPLOYMENT_VERIFIED = NO`, `EXTERNAL_PEDAGOGICAL_VALIDATION = NOT_MEASURED`, `INDEPENDENT_H1_VALIDATION = NOT_MEASURED`.

---

## 1. Tóm Tắt Kết Quả Thực Nghiệm Liên Chu Kỳ (Cycles 0–4)

### 1.1 Đóng Lỗi Hình Học & Mở Rộng Năng Lực (Tất Định)
| Bộ kiểm thử / Chỉ số | C166 Baseline (`2864d1fb5`) | Sau Cycle 1–4 (`12fdd4bea`) | Ghi chú xác minh |
|---|---:|---:|---|
| `Prospective_75` (`Arm_A_M0` / `V5` / `V6`) | `72/75` (`M0`, `C`) · `73/75` (`B`) | **`75/75` (Mọi nhánh)** | Đóng `P75_23`, `P75_34`, `P75_47`; `wrong_served=0` |
| `S2_48` (`34` pos + `14` neg) | `34/34` + `14/14` | **`34/34` + `14/14`** | `wrong_served=0`, `L0–L4=100%` |
| `Bridged_D144_DC_and_LFA12` (`88` ca qua planner + `ln_099` skip) | `73/88` (`ln_057..064` & `lfa_nf_10` lỗi) | **`82/88`** | `+8` ca chiếu (`ln_057..064`) + `lfa_nf_10` (`3a/2`); `6` ca còn lại là `lfa_nf_04..09` |
| `AGV Construction Quality` (`26` plans) | `L5 = 21/26` | **`L1=26, L2=26, L4=26, L5=26, L6=26`** | `unused_aux = 0/52`, `M10 = 0.0`, `M11 = 1.0` |
| Toán tử hoạt động / Mục tiêu hỗ trợ | `29` ops / `20` goals | **`33` ops / `30` goals** | `verify_operator_contract_compliance().compliant = True` |
| `Cycle 3 Property & Metamorphic` (`H1/H2/H3`) | Chưa có | **`36/36` Prop · `16/16` Meta** | Đều qua `scene3d=sc` L4 strict replay |
| `AGV Continuous` (`Smoke`, `Prop`, `Meta`, `Scene3D`) | `22/22`, `222/222`, `140/140`, `26/26` | **`22/22`, `222/222`, `140/140`, `26/26`** | `0` sai lệch, `0` lỗi hệ thống |
| `Historical_701` / `Vietnamese_138` | `665/665` + `36` ref · `114/115` + `23/23` | **`665/665` + `36` ref · `114/115` + `23/23`** | Duy nhất `AUD-S05` thuộc ranh giới parser SS1 |
| `Mutation Testing` (Scratch Sandbox) | `20/20` (`85%` trước hardening) | **`22/22` (`kill_score = 1.0`)** | Gồm `20` mutant nền + `MUT_C3_01` (H1) & `MUT_C3_02` (H3) |
| `Frontend Scene3D Vitest` & `Playwright WebGL` | Chưa kiểm bản mở rộng | **`5/5` files (`116/116`) · `20/20` WebGL** | `max_step_delta = 0`, `0` lỗi console/page, `0` cổng mạng |
| `Hồi quy Pytest` (`32` suite SS2 · `6` suite Router · `V2 Integrity` · `2` Docs) | Mốc nền C166 | **`454/454` · `71/71` · `17/17` · `64/64`** | Riêng `test_cat14_freeze_evaluation_candidate_verify` lệch pin hash C166 theo thiết kế (`fa81ee0b86a86211` [161] -> `dc30f26002a55732` [162]) trước tích hợp |

### 1.2 Kết Quả Biểu Diễn & Học Chính Sách Model 2 (Cycle 2 — 5 Vòng Xen Kẽ Khớp Planner)
- **Giảm xung đột đặc trưng (`MODEL2_REPRESENTATION_ABLATION.json`):**
  - Sửa lỗi đọc `action_id` thay vì `candidate_action_id` trên tập lịch sử `vc79` (`57/79` ca khôi phục được từ provenance): từ **`58` va chạm / `13` cặp xung đột** (trần Bayes top-1 **`0.9211`**) dưới `v1_86d` giảm xuống **`27` va chạm / `2` cặp xung đột** (trần Bayes top-1 **`0.9825`**) dưới `v2_full_133d`.
  - Trên `dev_v6` (`57` nhóm): số lượng bản ghi va chạm giảm `58 -> 48` (`27 -> 20` nhóm).
  - Rút gọn `133 -> 130` chiều (`g3_top_pending_exact_match` và `g3_inputs_share_derived_parent` phương sai `0`, `g1_apex_base_bridge_binding` tương quan `|r|=0.9525`).
  - Bất biến đổi tên đỉnh `F1`: `vertex_renaming_max_abs_diff = 0.0` (`12/12`); sai số đường thưa hợp nhất: `4.44e-15`; parity quỹ đạo: `12/12`.
- **Học từ Kinh nghiệm Xác minh & Sửa sai (`VERIFIED_EXPERIENCE_AND_LEARNING_RESULTS.json`):**
  - Chia tách hoàn toàn `dev_v6` (`84` bài, `57` trạng thái xếp hạng, cô lập `12` nhãn `BUDGET_EXHAUSTED`) khỏi `eval_v6` độc lập (`94` bài, `48` trạng thái xếp hạng, cô lập `40` nhãn `BUDGET_EXHAUSTED`), kiểm tra `family_overlap = 0`, `cluster_overlap = 0`, `geom_sig_overlap = 0`.
  - Chạy trực tuyến trên `independent_eval_v6` (`94/94` bài giải được, `150` plans): `M0` đạt `fp_exp = 3.2021` (`max = 35`) -> `K6 Arm 4 (Counterfactual + Correction)` giảm còn **`2.9149`** (`max = 23`), `Linear 133d` đạt `2.9043`, `Compact MLP16` đạt `2.9681` (không vượt tuyến tính `133d`/`130d`).
- **Hiệu năng Khớp Vòng Đóng 5 Nhánh (`MATCHED_POLICY_PERFORMANCE.json`, `wrong_served = 0`, `L0–L4 = True` mọi nhánh):**
  - **`Prospective_75` (`75/75`, `41` ca đa phương án, `144` plans):**
    - `Arm_1_Current_M0`: `fp_exp = 5.7333`, `full_mean = 39.7863 ms`, `p95 = 294.628 ms`
    - `Arm_2_Current_Adaptive_V5`: `fp_exp = 5.2267` (`5W/0L p=0.0625`), `full_mean = 41.6918 ms`, `p95 = 264.856 ms`
    - `Arm_4_Learned_V6_Full`: `fp_exp = 4.1467` (**`9W/0L p=0.00391`**, `max = 27`), `full_mean = 70.4968 ms`, `p95 = 568.08 ms`
    - **`Arm_5_Adaptive_Learned_V6`**: `fp_exp = 5.0133` (**`8W/0L p=0.0078125`**), `full_mean = 38.8823 ms`, `p50 = 16.902 ms`, `p95 = 269.426 ms`, trung vị chênh lệch `full_ms = -0.6615 ms`, tổng chi phí chính sách chỉ **`0.448 ms/bài`** (`policy_gate_ms=0.0025 + policy_feature_ms=0.0 + policy_score_ms=0.4453`, bỏ qua `155/232` điểm chỉ có 1 ứng viên).
  - **`independent_eval_v6` (`94/94`, `34` ca đa phương án, `150` plans):**
    - `M0`: `fp_exp = 3.2021`, `p95 = 118.287 ms` -> **`Arm_5_Adaptive_Learned_V6`**: `fp_exp = 2.9149` (**`8W/0L p=0.0078125`**), `p95 = 127.392 ms`.
  - **`S2_48` (`34/34 + 14/14`):** `fp_exp 3.1176 -> 2.7647` (`Arm_4`, `Arm_5`), `p95 = 285.851 ms` (`Arm_5`, thấp hơn M0 `312.047 ms`).
  - **`Bridged_D144_DC_and_LFA12` (`82/88`):** `fp_exp 2.9146 -> 2.6829` (`Arm_4`, `Arm_5`), `p95 = 418.254 ms` (`Arm_5`) vs `303.163 ms` (`M0`).

---

## 2. Trả Lời Rõ Ràng 35 Câu Hỏi Nghiệm Thu (§25)

### Nhóm I — Intelligence (Năng Lực Hình Học & Lập Kế Hoạch)

1. **Baseline Candidate 166 có được xác minh và bảo toàn không?**  
   **Có.** Đã xác minh gốc `2864d1fb58693e8dac55649ab5af25cd405be6ff` (chứa hợp nhất C166 `c97313f491018e0be294cf0e20cdc3f8523066a0`), giữ nguyên `CACHE_VERSION="166"`, `axo-construction-policy-v5.json` (SHA-256 `bd190eae346bbe7b3064447f5288822a0c9d4e7c43820bdbcaf4a2da3f479abb`), `Qwen3-0.6B-AxoV9-Q4_K_M.gguf` (`73f1484b08b97ed2a1f44e32bcf6610210c7fda51567c4cd0a03d98dffc6cc35`) và `MAIN` / `SS1`. Mọi benchmark C166 trước chỉnh sửa được lưu đối chứng tại `BASELINE_AND_OWNERSHIP_RECEIPT.json`.
2. **Những giới hạn hình học nào đã được giải quyết?**  
   Đã khép: căn chỉnh provenance nguồn (`ln_064`, `lfa_nf_10`), hình chiếu vuông góc phụ thuộc dữ kiện (`ln_057..064`: `0/8 -> 8/8`), 3 ca `Prospective_75` (`P75_23`, `P75_34`, `P75_47`: `72/75 -> 75/75`), 5 thiếu sót giải thích `L5` (`21/26 -> 26/26`), giao tuyến mặt cầu–mặt phẳng (`H1`), thiết diện hữu hạn trụ/nón (`H2`) kèm sửa lỗi `Scene3D` `curved_section3` tại Cycle 4 (`e3065835b`), và mặt cầu nội tiếp đa diện lồi (`H3`, giải `lfa_nf_10 = 3a/2`).
3. **Bao nhiêu historical failures là lỗi harness thay vì lỗi sản phẩm?**  
   Có **4 nhóm** thuộc lỗi harness / kiểm thử chứ không phải lỗi lõi toán học của sản phẩm:  
   (a) Kiểm toán va chạm V1 cũ đọc nhầm `P.candidate_action_id` thay vì `P.action_id` (`run_model2_v6_campaign.py` đã sửa và đo chính xác `58 -> 27` va chạm trên `vc79`);  
   (b) `test_s8_labels_and_dynamic_only_integration_config` trước Cycle 1 mặc định Adapter/4 ở `"semantic-program/1"`, sau căn chỉnh provenance thì Adapter/4 chạy đúng và trả `"1.0"`;  
   (c) Trong bộ `MUTANTS_20`, 3 mutant (`MUT_G1_06`, `MUT_G2_04`, `MUT_G2_06`) trước hardening sống sót do đầu dò harness hẹp; và ở Cycle 4, `AUD-S01` (`section:3_vertices` ở Dynamic Planner vs `LINE_CONTAINED_IN_PLANE` ở Hybrid) + `MUT_C3_02` ban đầu (bị chốt sớm hơn chặn nên tương đương) là lỗi kịch bản test harness. Ngược lại, lỗi `H2` `SECTION_OR_INTERSECTION_MISMATCH` (`10/10`) do Cycle 4 phát hiện là **lỗi sản phẩm thật** trong `presentation_adapter.py` và đã sửa ở `e3065835b`.
4. **Hai bridge quote mismatches đã được xử lý đến đâu?**  
   **Đã xử lý triệt để** cho hai ca trích dẫn nguồn do chuẩn hóa văn bản (`ln_064` và `lfa_nf_10`): `integration.py` bổ sung `_verify_canonical_against_original_source` và truyền `verified_canonical_source` qua `bridge.py` nên Source Gate đối chiếu chuẩn xác không còn `QUOTE_NOT_IN_SOURCE`. Riêng `ln_099` (`BRIDGE_CONDITIONAL_CLAUSE` trên mệnh đề `"biết ..."`) là giới hạn ở biên phân tích cú pháp điều kiện (Session 1), giữ fail-closed đúng quy định.
5. **Bảy projection cases đã có dynamic construction chưa?**  
   **Đã có đầy đủ (`8/8` ca `ln_057..ln_064`).** Toàn bộ các ca hình chiếu vuông góc / điểm phụ thuộc dữ kiện (`ln_057..064`, trong đó `ln_057..063` thiếu tọa độ tiền đề ở `chart_premises` và `ln_064` lệch provenance nguồn) đều đã chuyển từ `MISSING_PRECONDITION` sang **`GOAL_VERIFIED`** với chuỗi dựng động từ đầu (không chép tọa độ tĩnh).
6. **Ba Prospective-75 failures có được khép không?**  
   **Có (`75/75`).** Cả `P75_23_int_mid_sq` (giữ điểm suy diễn cấu thành mặt phẳng khi tỉa bao đóng L3), `P75_34_proj_cuboid_foot` (dựng mặt phẳng 3 điểm chưa hiện hữu trước khi chiếu vuông góc), và `P75_47_mg_rtri` (điều phối đa mục tiêu và tái sử dụng phần tử chung) đều đạt `GOAL_VERIFIED` trên mọi nhánh `M0`, `V5`, `V6`.
7. **Planner có cải thiện khả năng tổ hợp nhiều phép dựng không?**  
   **Có.** Planner nối ngược từ mục tiêu qua mặt phẳng trung gian (`P75_34`), giải hệ mặt phẳng phân giác tuyến tính + kiểm tra tiếp xúc trong mặt lồi (`op.inscribed_sphere_polyhedron`), phân loại conic hữu hạn (`op.curved_solid_plane_section`) và tổng hợp được trên `60` bài toán đa phương án trong bộ `138` ca.
8. **Multi-goal reuse có được cải thiện không?**  
   **Có.** `P75_47_mg_rtri` vượt giới hạn ngân sách (`ops=600`) thành `GOAL_VERIFIED`; trên `agv_cycle4` ghi nhận `0/52` đối tượng phụ dư thừa (`unused_aux = 0.0`) và `M10 duplicate_rate = 0.0`.
9. **Những advanced geometry capabilities nào đã được triển khai thực tế?**  
   Ba nhóm dọc hoàn chỉnh (`H1`, `H2`, `H3`) gồm 4 toán tử (`op.sphere_plane_intersection`, `op.sphere_plane_tangency`, `op.curved_solid_plane_section`, `op.inscribed_sphere_polyhedron`), `10` loại mục tiêu mới (`sphere_plane_section_*`, `construct_sphere_plane_circle`, `sphere_plane_tangent_point`, `curved_section_area`, `construct_curved_section`, `inscribed_sphere_*`), tích hợp `Scene3D` + kiểm chứng `36/36` property và `16/16` metamorphic.
10. **Những capability nào vẫn research-only hoặc unsupported?**  
    (a) `lfa_nf_04..09`: 6 bài đại lượng hình nón/trụ/cầu thuần công thức vô hướng vẫn `MISSING_PRECONDITION` trong `Bridged_D144_DC_and_LFA12` (để tuyến Hybrid Exact Kernel giải thay vì ép bridge);  
    (b) `H2` thiết diện parabol/hyperbol mở hoặc elip cắt chạm đáy (`UNSUPPORTED_CLIPPED_OR_OPEN_CONIC`) và trường độ dài dây cung vô tỉ không biểu diễn được đỉnh đa giác hữu tỷ trong $\mathbb{Q}^3$ (`render="non_visual"`);  
    (c) `H3` đa diện có tỷ lệ chuẩn trực giao mặt vô tỉ dẫn đến tâm nội tiếp ngoài $\mathbb{Q}^3$ (`EXACT_DOMAIN_EXCEEDED`);  
    (d) Đầu vào Tiếng Việt chưa được parser SS1 phân giải (`AUD-S05`, `EXP-B4_given_H`, `EXP-C2-SH-midpoint-AB`, `ln_099`, và đề H1/H2 tiếng Việt ngoài `lfa_nf_10`).

### Nhóm II — Learning (Model 2 & Biểu Diễn)

11. **Model 2 thực sự tham gia quyết định ở đâu?**  
    Trong `DynamicConstructionPlanner` (`planner.py` gọi `PolicyGuide` ở `policy.py`), tại các nút mở rộng có từ `>= 2` ứng viên toán tử hợp lệ: Model 2 chấm điểm ưu tiên để xếp hạng hàng đợi best-first. Mọi tính hợp lệ hình học, tính toán số đo và chứng chỉ chứng minh hoàn toàn do tầng tượng trưng tất định & Exact Kernel quyết định (`0` quyền vượt mặt symbolic).
12. **Bao nhiêu meaningful feature collisions đã được giải quyết?**  
    Trên tập lịch sử `vc79` (`57` trạng thái khôi phục được): giảm **`31` ca va chạm** (`58 -> 27`) và giảm **`11` cặp xung đột** (`13 -> 2`, đưa trần Bayes top-1 từ `0.9211 -> 0.9825`). Trên `dev_v6` (`57` nhóm): giảm **`10` va chạm** (`58 -> 48`, số nhóm va chạm giảm `27 -> 20`).
13. **Biểu diễn mới có lợi ích gì so với 86 chiều?**  
    Lược đồ `construction-policy-features/2` (`133` chiều đầy đủ / `130` chiều rút gọn) bổ sung tương thích `33` toán tử và `30` mục tiêu (`H1–H3`) cộng thêm `29` đặc trưng hiệu cấu trúc hướng mục tiêu (`G1`), phụ thuộc DAG (`G2`), tiến độ hoàn thành (`G3`) và đa mục tiêu (`G4`), giúp phân tách đúng các trạng thái trước đây bị đồng nhất dưới `86` chiều mà vẫn giữ nguyên `0.0` sai lệch đổi tên đỉnh `F1`.
14. **Feature schema mới có cần thiết không?**  
    **Có.** V1 `86` chiều đóng băng chỉ bao phủ `29` toán tử / `20` mục tiêu nên không thể biểu diễn `H1–H3` (phải bỏ qua sang điểm trung tính `0.0` qua `check_v1_domain_compatible`) và vẫn còn `13` cặp xung đột trên `vc79`. Schema `construction-policy-features/2` giải quyết cả hai hạn chế trong khi giữ nguyên V1 làm đường tương thích lịch sử.
15. **Verified experience có chất lượng tốt hơn không?**  
    **Có.** Toàn bộ mẫu học mới được tách cứng `dev_v6` (`84` bài) / `eval_v6` (`94` bài) với `0` chồng lấn họ hình/cụm/signature, chỉ dùng nhãn từ trajectory qua kiểm chứng `L0–L4`, cô lập `BUDGET_EXHAUSTED` không gắn nhãn sai (`52` trạng thái bị loại hợp lý khỏi nhãn âm), và thu thập đủ cặp đối chứng counterfactual.
16. **Correction learning có cải thiện trên tập độc lập không?**  
    **Có cải thiện mở rộng nút (expansion), đúng hướng nhưng cần ranh giới trung thực:** Trên `independent_eval_v6` (`94` bài), `K6 Arm 4 (Full Counterfactual + Correction)` giảm `fp_exp` từ `3.2021` (`M0`) xuống **`2.9149`** (và giảm đuôi xấu nhất `max` từ `35` xuống `23`), đạt **`8W/0L` (`p = 0.0078125`)** trước `M0` ở cả `Prospective_75` (`Arm_5_Adaptive_Learned_V6`) lẫn `independent_eval_v6`. Tuy nhiên, trên `independent_eval_v6` thuần túy, `K6 Arm 4` (`2.9149`) chỉ nhỉnh nhẹ so với `K6 Arm 3 Imitation+Cost` (`2.9255`) và ngang `Linear 133d` (`2.9043`), chứng tỏ phần lớn cải thiện đến từ phối hợp dữ liệu đối chứng + đặc trưng V2.
17. **Mô hình mới có tổng quát hóa tốt hơn không?**  
    **Có trên phân mảnh cấu trúc `eval_v6`, `P75` và `S2_48`:** Giải đúng `100%` tập dương ở `eval_v6` (`94/94`), `P75` (`75/75`), `S2_48` (`34/34+14/14`), giảm có ý nghĩa thống kê số trạng thái mở rộng đầu tiên trên `P75` (`8W/0L` Adaptive, `9W/0L` Full) và `eval_v6` (`8W/0L`, `0` thua trên toàn bộ tập kiểm thử).
18. **Có cần thay đổi architecture hoặc tăng kích thước mô hình không?**  
    **Không.** Thực nghiệm kiến trúc `Model_Compact_MLP16` đạt `fp_exp = 2.9681` trên `eval_v6`, kém hơn tuyến tính `133d` (`2.9043`) và `130d` (`2.9149`), đồng thời tốn thêm chi phí tính toán. Mô hình tuyến tính thưa `130` chiều (`131` tham số) là đủ và hiệu quả nhất hiện tại.

### Nhóm III — Performance và Efficiency

19. **Time to first verified plan thay đổi thế nào?**  
    Trong bộ đo `MATCHED_POLICY_PERFORMANCE` (đo trọn vẹn đến `max_plans` nên công bố đầy đủ `full_mean`, `p50`, `p95`, và `paired_delta` theo từng vòng xen kẽ), thời gian trung vị hoàn chỉnh trên `P75` giữa `Arm_5_Adaptive_Learned_V6` (`16.902 ms` p50, `38.8823 ms` mean) và `Arm_1_Current_M0` (`39.7863 ms` mean) cải thiện nhẹ (`full_ms_median_delta = -0.6615 ms`); còn bản không thích nghi `Arm_4_Learned_V6_Full` tăng lên `70.4968 ms` mean (`24.068 ms` p50) do gọi policy trên toàn bộ nút tìm đa phương án. *(Lưu ý: `first_plan_wall_ms` riêng lẻ không tách riêng ngoài `full_ms` trong `MATCHED_POLICY_PERFORMANCE.json` nên không bịa số riêng.)*
20. **Full-plan p95 thay đổi thế nào?**  
    Trên `P75` (`5` vòng xen kẽ): `Arm_1_M0 = 294.628 ms` · `Arm_2_Adaptive_V5 = 264.856 ms` · `Arm_4_Learned_V6_Full = 568.080 ms` (tăng mạnh) · **`Arm_5_Adaptive_Learned_V6 = 269.426 ms`** (thấp hơn M0 `-25.2 ms`!). Trên `S2_48`: `M0 = 312.047 ms` -> `Arm_5 = 285.851 ms`. Trên `eval_v6`: `M0 = 118.287 ms` -> `Arm_5 = 127.392 ms`. Trên `D144_DC`: `M0 = 303.163 ms` -> `Arm_5 = 418.254 ms`.
21. **Search expansions và candidate evaluations thay đổi thế nào?**  
    `first_plan_expansions` giảm nhất quán trên mọi tập: `P75` (`5.7333 -> 4.1467` Full / `5.0133` Adaptive, `8W/0L` & `9W/0L`), `eval_v6` (`3.2021 -> 2.9149`, `8W/0L`), `S2_48` (`3.1176 -> 2.7647`), `D144_DC` (`2.9146 -> 2.6829`). Nhờ cơ chế bỏ qua nút có 1 ứng viên (`skip_single_candidate`) + gate thích nghi, `Arm_5` chỉ cần **`77` lần gọi policy** (bỏ qua `155` nút đơn) trên `P75` so với `937` lần gọi ở `Arm_4`.
22. **Chi phí feature extraction là bao nhiêu?**  
    Sau khi cài đặt đường tính thưa hợp nhất (`_score_v2_candidates_fast`) và đồng hồ độc quyền `L1`, `policy_feature_ms = 0.0` (trộn trực tiếp không cấp phát vector đặc trưng dày) và tổng thời gian cổng + trích xuất + chấm điểm trên `P75` của `Arm_5_Adaptive_Learned_V6` là **`0.4478 ms/bài`** (`policy_gate_ms=0.0025 + policy_feature_ms=0.0 + policy_score_ms=0.4453`), so với `5.3073 ms` (`3.4118 + 1.8955`) ở đường V2 chưa hợp nhất trên `eval_v6`.
23. **Learned policy có lợi ích lớn hơn overhead không?**  
    **Có với cấu hình Adaptive V6 (`Arm_5`) trên `P75` và `S2_48`; không với bản Full (`Arm_4`).** `Arm_5` giữ `0.448 ms` chi phí policy, đạt `8W/0L (p=0.00781)` và trung vị thời gian nhanh hơn `-0.6615 ms` trên `P75` (cùng `p95` thấp hơn `M0`). Ngược lại `Arm_4_Full` làm tăng `p95` lên `568 ms` dù ít expansion nhất, chứng minh chỉ nên dùng qua **Adaptive gating**.
24. **CPU, RAM và artifact size thay đổi thế nào?**  
    - **Artifact size:** Giảm **`70.8%`**, từ `35,804` bytes (`axo-construction-policy-v5.json`) xuống **`10,466` bytes** (`axo-construction-policy-v6-candidate.json`).  
    - **CPU:** Thuần Python CPU (`fractions`/dict/list thưa, không PyTorch/ONNX, phù hợp VPS), chi phí policy `0.448 ms/bài` (`< 1.2%` tổng `full_mean = 38.88 ms`).  
    - **RAM (Peak RSS):** Hệ thống thực nghiệm chạy chung tiến trình không cô lập Peak RSS theo từng `arm`, nên biến thiên RSS riêng giữa V5 và V6 được ghi trung thực là **`NOT_ISOLATED_PER_ARM`** (không suy đoán).
25. **Adaptive guidance có tốt hơn current V5 không?**  
    **Nhỉnh hơn trên độ ổn định và chi phí artifact, ngang/tiệm cận về tốc độ:** Trên `P75`, `Arm_5_Adaptive_V6` đạt `fp_exp = 5.0133` (`8W/0L p=0.00781`) so với `Arm_2_Adaptive_V5` (`5.2267`, `5W/0L p=0.0625`), `full_mean = 38.882 ms` vs `41.692 ms`, `p95 = 269.426 ms` vs `264.856 ms`, hỗ trợ đầy đủ cả domain `H1–H3` mà V5 không bao phủ, với kích thước file nhỏ hơn `3.4×`.

### Nhóm IV — Correctness và Integration

26. **Có phát sinh wrong-served hoặc false refusal mới không?**  
    **Không (`wrong_served = 0`, `false_accept = 0`, `false_refusal mới = 0`)** trên toàn bộ corpus đã chạy: `701` structured, `138` tiếng Việt, `222 + 36` property, `140 + 16` metamorphic, `P75`, `S2_48`, `D144+LFA12`, `eval_v6`.
27. **Independent oracle bao phủ những gì?**  
    Oracle độc lập (`zero_axo_solver_imports`) bao phủ trọn **`19 + 1`** mục tiêu chuẩn (chiều dài, khoảng cách điểm/đường/mặt/chéo nhau, góc, diện tích, thể tích, thiết diện, mặt cầu ngoại tiếp, từ chối ngoài phạm vi) kiểm toán `665/665` structured + `184/184` plans tiếng Việt; kết hợp cùng `36` kiểm chứng giải tích độc lập và `verify_full_proof_and_scene(..., scene3d=sc, strict_node_replay=True)` cho `H1`, `H2`, `H3`.
28. **Dynamic construction có bị biến thành static templates không?**  
    **Không.** Không hardcode case ID hay đáp án; mọi thay thế biến đổi hình học (`140 + 16` metamorphic checks) đều qua, `22/22` mutant bị tiêu diệt (`1.0`), và cùng một bài toán tổ hợp được nhiều phương án khác nhau (`144` plans trên `P75`, `150` trên `eval_v6`, `184` trên `138` ca).
29. **Construction quality và Scene3D có được bảo toàn không?**  
    **Không những bảo toàn mà còn được nâng cấp & đóng lỗi thật:** `L5` tăng `21/26 -> 26/26`; `184/184` plans đạt `L4 strict replay` (`mean_internal_rubric = 30.86/32`, `0` rò machine ID, `0` lặp danh từ, `60/60` đa phương án rõ nhãn); lỗi `Scene3D` của `curved_section3` được sửa ở `e3065835b`; `5/5` file Vitest (`116/116` tests) và `20/20` ca Playwright WebGL (`max_step_delta = 0`, `0` lỗi) thông qua hoàn toàn.
30. **Historical V5 và M0 fallback có còn hoạt động đúng không?**  
    **Có.** `axo-construction-policy-v5.json` giữ nguyên byte & SHA-256 (`bd190eae...`); khi V5 gặp toán tử `H1–H3`, `check_v1_domain_compatible` ghi nhận `out_of_v1_action_domain` và rơi về điểm trung tính an toàn; trường hợp thiếu file config hoặc sai SHA-256 đều quay về `M0` an toàn (`unconfigured_fail_closed_verification = true` với `CHECKSUM_MISMATCH` và `MODEL_ARTIFACT_NOT_CONFIGURED`).
31. **Shared contracts nào cần phối hợp với SS1?**  
    (1) Bốn mẫu parser biên của SS1 (`ln_099` mệnh đề `biết`, `AUD-S05`, `EXP-B4_given_H`, `EXP-C2-SH-midpoint-AB`) và câu tiếng Việt tự nhiên cho `H1`/`H2`;  
    (2) Cân nhắc bổ sung `4` toán tử `Cycle 3` vào `registry.py` (`geometry-functions/33`) nếu tuyến Route D muốn gọi trực tiếp ở mức IR;  
    (3) Kiểm tra rà soát `cache_identity.lock.json` (`CACHE_VERSION="166"`) khi hợp nhất các đóng lỗi hình học (`P75`, `ln_057..064`, `lfa_nf_10`, `H1–H3`) vào `main`.
32. **Model 1 và worktree SS1 có được bảo toàn không?**  
    **Có tuyệt đối.** `SS1` (`model1-development-optimization`) hoàn toàn không bị Session 2 chạm tới (`HEAD = 2864d1fb5`, `5` tệp làm việc song song của riêng Session 1 không đổi); `MAIN` giữ nguyên trạng (`HEAD = 2864d1fb5`, `dirty=113` bên ngoài không bị chạm vào); `AxoV9` GGUF và các file `local_geometry_parser.py`, `slm_verified_normalizer.py`, `registry.py` không có 1 byte thay đổi.
33. **Scientific evidence nào mới được tạo ra?**  
    Bằng chứng thực nghiệm ghép cặp 5 vòng (`MATCHED_POLICY_PERFORMANCE.json`), tách biệt rạch ròi đóng góp tất định (`P75 72->75`, `D144 73->82`, `L5 21->26`, `H1–H3`) khỏi đóng góp biểu diễn & học chính sách (`vc79 58->27` va chạm, `P75` & `eval_v6` `8W/0L`, chi phí `0.448 ms`), cùng bộ kiểm chứng tự động (`22/22` mutants, `36/36` H1–H3 property, `20/20` Playwright WebGL).
34. **Những kết luận nào chưa đủ bằng chứng?**  
    - Hiệu quả sư phạm đối với con người (`EXTERNAL_PEDAGOGICAL_VALIDATION = NOT_MEASURED`);  
    - Kiểm định độc lập ngoài phòng lab trên phân mảnh `H-1` (`INDEPENDENT_H1_VALIDATION = NOT_MEASURED`);  
    - Chấp nhận HTTP sản phẩm thực tế cuối-đến-cuối qua server sống (`PRODUCTION_DEPLOYMENT_VERIFIED = NO`);  
    - Peak RAM RSS tách riêng từng nhánh (`NOT_ISOLATED_PER_ARM`);  
    - Tối ưu hóa toàn cục không điều kiện (`BEST_FOUND_UNDER_DEFINED_BUDGET`, không tuyên bố optimal toàn cục).
35. **Phiên bản nào nên được đề xuất cho lần tích hợp tiếp theo?**  
    Đề xuất **hai bước rõ ràng tại cổng Owner Checkpoint**:  
    - **Nên tích hợp mã nguồn hình học Cycles 1, 3, 4** trên `feat/geometry-model2-development` (`92d17869f`, `3ce8c0770`, `48fe61f87`, `e3065835b`, `12fdd4bea`) vì toàn bộ chỉ số toán học, `Scene3D`, và hồi quy đều tăng mạnh với `0` `wrong_served`;  
    - Với Model 2: giữ mặc định sản phẩm hiện hành an toàn cho tới khi Owner phê duyệt, và đề xuất kích hoạt **`axo-construction-policy-v6-candidate.json`** (`construction-policy-features/2`, `10,466` B, SHA-256 `28baddba...`) **theo chế độ `Adaptive` (`Arm_5_Adaptive_Learned_V6`)** trước (không dùng `Arm_4_Full` làm mặc định do `p95` đa phương án cao).

---

## 3. Bảng 26 Phán Quyết Độc Lập (§26 Final Verdicts)

| # | Mã Verdict | Phán quyết trung thực | Căn cứ ngắn gọn |
|---:|---|---|---|
| 1 | `C166_BASELINE_VERIFIED` | **`PASS_VERIFIED`** | Mốc `2864d1fb5` / `c97313f49`, `CACHE_VERSION="166"`, `P75=72/75`, `D144=73/88`, `L5=21/26` |
| 2 | `SESSION2_OWNERSHIP_INTEGRITY` | **`PASS_VERIFIED`** | Chỉ sửa tệp thuộc SS2; `0` tệp ngoài quyền sở hữu bị chạm; `frontend/` diff rỗng |
| 3 | `SESSION1_PRESERVATION` | **`PASS_VERIFIED`** | `SS1` bất biến ngoài phạm vi tại `2864d1fb5` (Session 2 `0` byte chạm); `AxoV9`, `local_geometry_parser.py`, `registry.py` bất biến |
| 4 | `GEOMETRY_CAPABILITY_STATUS` | **`CAPABILITY_GAIN_VERIFIED`** | `29 -> 33` ops, `19 -> 29` goals; `P75 75/75`, `D144+LFA12 82/88` |
| 5 | `PROJECTION_CAPABILITY_STATUS` | **`CLOSED_8_OF_8`** | `ln_057..ln_064` đạt `8/8 GOAL_VERIFIED` nhờ giữ tiền đề trong `chart_premises` & `state` |
| 6 | `BRIDGE_ALIGNMENT_STATUS` | **`CLOSED_WITH_SS1_BOUNDARY`** | Đóng `ln_064` & `lfa_nf_10` provenance; giữ ranh giới `ln_099` (`BRIDGE_CONDITIONAL_CLAUSE`) cho SS1 |
| 7 | `MULTI_GOAL_CONSTRUCTION_STATUS` | **`CLOSED_VERIFIED`** | `P75_47_mg_rtri` giải sạch trên mọi arm; `0/52` aux thừa |
| 8 | `ADVANCED_GEOMETRY_STATUS` | **`H1_H2_H3_IMPLEMENTED_SCALAR_CURVED_PENDING`** | `H1`, `H2` (+`e3065835b`), `H3` (`lfa_nf_10`) đạt; `lfa_nf_04..09` vô hướng còn `MISSING_PRECONDITION` |
| 9 | `DYNAMIC_GENERATION_PRESERVATION` | **`PASS_VERIFIED`** | `0` hardcode; `140+16` metamorphic pass; `22/22` mutants killed |
| 10 | `MODEL2_REPRESENTATION_STATUS` | **`REPRESENTATION_GAIN_VERIFIED`** | `v2` `133d/130d` giảm `vc79` va chạm `58 -> 27`, xung đột `13 -> 2` (`0.9211 -> 0.9825`) |
| 11 | `VERIFIED_EXPERIENCE_QUALITY` | **`PASS_ISOLATED_VERIFIED`** | `dev_v6` vs `eval_v6` `0` overlap; cô lập sạch `BUDGET_EXHAUSTED` |
| 12 | `CORRECTION_LEARNING_STATUS` | **`POSITIVE_ON_FULL_MODEST_MARGINAL_GAIN`** | `K6 Arm 4` `3.2021 -> 2.9149` (`eval_v6`) & `5.7333 -> 4.1467` (`P75`), nhưng xấp xỉ `Linear 133d` (`2.9043`) |
| 13 | `MODEL2_GENERALIZATION_STATUS` | **`GAIN_VERIFIED_ON_STRUCTURAL_SPLIT`** | `eval_v6` `94/94` (`8W/0L p=0.00781`), `P75` `75/75` (`8W/0L`), `0` thua trên mọi tập |
| 14 | `SEARCH_PERFORMANCE_STATUS` | **`ADAPTIVE_V6_PARITY_AND_EXP_GAIN_FULL_OVERHEAD`** | `Arm_5` giảm expansions & p95 `P75` (`294.6 -> 269.4ms`), còn `Arm_4 Full` tăng `p95` (`568ms`) |
| 15 | `FEATURE_EXTRACTION_EFFICIENCY` | **`PASS_SUB_MILLISECOND_FUSED_SPARSE`** | `policy_feature_ms = 0.0`, tổng `policy` overhead `Arm_5` trên `P75` = **`0.448 ms/bài`** |
| 16 | `CLOSED_LOOP_POLICY_BENEFIT` | **`CLOSED_LOOP_GAIN_VERIFIED_ADAPTIVE`** | Chỉ đạt cân bằng dương rõ rệt dưới chế độ **Adaptive (`Arm_5`)**, không dùng Full unconditional |
| 17 | `MATHEMATICAL_CORRECTNESS` | **`PASS_ZERO_WRONG_SERVED`** | `0` wrong-served, `100%` oracle & L0–L4 strict replay across `>1,200` runs + `22/22` mutants killed |
| 18 | `CONSTRUCTION_EXPLAINABILITY` | **`CLOSED_INTERNAL_CHECKS_ONLY`** | `agv_cycle4 L5 = 26/26`, `138` ca `rubric = 30.86/32`, `0` rò machine ID (`EXP-B1b` pass) |
| 19 | `SCENE3D_SEMANTIC_CONSISTENCY` | **`PASS_AFTER_E3065835B_CLOSURE`** | Sửa `curved_section3`/`curved_solid3`; `J1–J8=26/26`, `116/116` Vitest, `20/20` WebGL mocked |
| 20 | `POLICY_ARTIFACT_COMPATIBILITY` | **`PASS_VERIFIED`** | V5 SHA-256 nguyên vẹn + V1 gate `H1–H3`; V6 artifact `10,466` B nạp sạch |
| 21 | `CURRENT_DEFAULT_PRESERVATION` | **`PASS_VERIFIED`** | Không đổi mặc định runtime khi chưa có phê duyệt Owner |
| 22 | `NEW_POLICY_ADOPTION_RECOMMENDATION` | **`SELECTIVE_ADOPTION_OPT_IN_V6_ADAPTIVE`** | Tất cả `5/5` gate (`G1..G5`) đạt; khuyến nghị V6 chế độ Adaptive (`Arm_5`) làm ứng viên checkpoint |
| 23 | `SHARED_CONTRACT_COORDINATION` | **`SHARED_CONTRACT_COORDINATION_REQUIRED`** | Cần phối hợp SS1/Owner ở `ln_099`, `AUD-S05`, `EXP-B4`/`C2`, `registry.py`, `CACHE_VERSION` |
| 24 | `SCIENTIFIC_REPRODUCIBILITY` | **`PASS_OFFLINE_ARCHIVE_VERIFIED`** | Kịch bản tái lập, hạt cố định, nhật ký JSON, `git bundle` & `SHA256SUMS.txt` đã kiểm giải nén |
| 25 | `EXTERNAL_PEDAGOGICAL_VALIDATION` | **`NOT_MEASURED`** | Chưa thực hiện chấm blind bởi giáo viên/chuyên gia sư phạm |
| 26 | `SESSION2_INTEGRATION_READINESS` | **`READY_FOR_OWNER_AND_INTEGRATION_REVIEW`** | Sẵn sàng rà soát hợp nhất nhánh `feat/geometry-model2-development` (chưa merge/push) |

---

## 4. Cổng Dừng Chiến Dịch

**`SESSION2_DEVELOPMENT_ACCEPTANCE_AND_INTEGRATION_REVIEW`**

- **Phiên bản đề xuất:** Nhánh `feat/geometry-model2-development` (Cycles 1, 3, 2, 4 + `axo-construction-policy-v6-candidate.json` chế độ `Adaptive` opt-in).
- **Rủi ro & Hạng mục phối hợp còn lại:**
  1. `lfa_nf_04..09` trong bridge vô hướng hình tròn xoay và các mẫu câu Tiếng Việt biên thuộc SS1 (`AUD-S05`, `ln_099`, `EXP-B4_given_H`, `EXP-C2-SH-midpoint-AB`, đề H1/H2 tự nhiên);
  2. Quyết định cập nhật `CACHE_VERSION` và đăng ký 4 hàm H1/H2/H3 vào `registry.py` khi hợp nhất chính thức;
  3. Kiểm chứng HTTP sản phẩm thực tế (`PRODUCTION_DEPLOYMENT_VERIFIED`) & đánh giá sư phạm/độc lập H-1 sau tích hợp.
