# Final Master Report — Learnable Construction Policy & Independent Capability Closure

**Frozen Research Subject Commit:** `b1ccecd70110267b97b54c3dd386a2977572286b` (`tree=c5d0292474d021f8407d02bda92cae4e8da59947`)  
**Model 2 Conclusion:** **`LINEAR_POLICY_PROMISING`** (`advisor_mode = off`, deterministic `optimized-s2 M0` kept default)  
**Product / Validation Boundaries:** `PRODUCTION_DEPLOYMENT_VERIFIED = NO` · `FULL_T3_STATUS = NOT_RUN_PENDING_COORDINATED_INTEGRATION` · `EXTERNAL_PEDAGOGICAL_VALIDATION = NOT_MEASURED`

---

## Executive Summary

1. **Independent Construction Quality Closure (`C1-C4`):** Completed `op.common_perpendicular_skew_lines` 3-step decomposition with reused-foot awareness, `op.project_line_to_plane` orthogonality verification and 2-step decomposition (fixing a latent missing `Fraction` name bug at `graph.py:1763`), graph-derived downstream purpose clauses (`C3`), semantic labeling that eliminates `dihedral_perp` `(phương án 3)` plus a 4-way alternative plan taxonomy (`C4`), and passed `272/272` tests across 18 backend suites and `8/8` controlled Phase D dynamic checks (`STATIC_TEMPLATE_REGRESSION = NONE`).
2. **Zero-Leakage Counterfactual Experience Dataset:** Collected `701` structured problems across `24` families and `96` positive structural groups (`2605` multi-candidate decision states, `10383` records across all 11 Phase G2 classes) partitioned via structural Union-Find with **`ZERO_LEAKAGE_VERIFIED`** (`0` shared `problem_id`, `0` shared `structural_group`, `0` shared `solid_instance`, `0` shared `state_sig`, `0` overlap with the `138`-case Vietnamese benchmark).
3. **Model 2 Learnable Policy Findings (Supporting + Nuanced/Negative):** An 87-parameter pairwise **Linear `86->1`** policy dramatically improves multi-candidate ranking on untouched held-out **Protocol A** (Top-1 `0.5285 -> 0.8745`, invalid-first `28/87 -> 15/87`) and unseen-family **Protocol B** (`0.7787 -> 0.9836`, invalid-first `0/36`), and reduces closed-loop search expansions `-13.86%` (`505 -> 435`, `-28.06%` on full Protocol A `140`). However, Tiny MLP (`2,817` params) adds `10-14x` inference overhead without improving held-out Top-1, naive Round-3 correction upsampling regressed Protocol A ranking (`0.8745 -> 0.8403`), and under L2 full search Linear does NOT achieve `>= 10%` mean wall-clock speedup (`+3.45%` on held-80; `+5.40%` on `vi_114`, whereas L3 `warmup=2` reaches `-7.07%`). Hence **`LINEAR_POLICY_PROMISING`** is recommended for post-integration shadow trial while keeping deterministic `optimized-s2 M0` default.

---

## 25 Acceptance Questions Answered Explicitly

1. **Hai composite operators còn lại đã được hoàn thiện đến đâu?** `op.common_perpendicular_skew_lines` đã phân rã thành 3 `PresentationStep` chứng nhận (`skew_check` -> `common_perp_feet` -> `common_perp_segment`) có tái sử dụng chân đường cao trùng đỉnh (vd `A ∈ AA'`). `op.project_line_to_plane` đã bổ sung kiểm chứng trực giao metric & phẳng trên cả hai điểm tựa, giữ chặn suy biến `DEGENERATE_PERPENDICULAR_LINE_PROJECTION`, sửa lỗi `NameError: Fraction` ở `graph.py:1763` và phân rã thành 2 `PresentationStep` (`line_projection_anchors` -> `line_projection_construct`).
2. **Các bước dựng còn thiếu giải thích gì?** Đã bổ sung `_downstream_purpose_clause` và `_attach_purpose_clause` trích xuất trực tiếp mục tiêu tiêu thụ kế tiếp trong `ConstructionProofGraph` DAG; làm sạch dấu câu, tránh lặp từ và xử lý mệnh đề giải thích tâm ngoại tiếp. Trên 182 phương án, `doubled_noun_plans=0`, `machine_leak_plans=0`, điểm nội bộ `30.87/32`; tuy nhiên chưa có đánh giá sư phạm ngoài phòng thí nghiệm.
3. **Có giữ nguyên bản chất dynamic construction không?** Có: `DYNAMIC_GENERATION_PRESERVATION = PRESERVED` (`8/8` bài kiểm chứng biến thiên có kiểm soát đạt `100%`).
4. **Có static-template regression không?** Không: `STATIC_TEMPLATE_REGRESSION = NONE`.
5. **Số bước trước/sau đã được đo theo cùng định nghĩa chưa?** Đã đối chiếu chuẩn hóa đơn vị (`PREVIOUS_EVIDENCE_RECONCILIATION.md` §1): cùng đơn vị non-`GIVEN` nodes của `113` ca gốc giảm `795 -> 788`, thêm `AUD-D03` thành `795` (`2,236` tổng node gồm `1,441 GIVEN`); sau phân rã `C1` trên `182` phương án, `PresentationStep` tăng `1,053 -> 1,065` (`+12` bước sư phạm) trong khi `non_given_proof_nodes = 795` giữ nguyên.
6. **Feature schema có thay đổi không?** Không: `FEATURE_DIM = 86`, `OPERATOR_IDS = 29`, `operator_contract_hash = a6dd514b48a50638`, `schema_changed_from_baseline = false`.
7. **Dataset có bao nhiêu structural groups thực chất?** `96` nhóm cấu trúc dương trên `24` họ khối/metric (cộng `24` ca âm `NEG`).
8. **Có bao nhiêu multi-candidate decision states?** `2605` trạng thái đa ứng viên (`>= 2`), trong đó `1320` trạng thái có phân biệt kết quả hợp lệ/kém hơn/lỗi để học xếp hạng; `1397` trạng thái đơn ứng viên bị loại khỏi mẫu số ranking.
9. **Có data leakage không?** Không: `DATASET_LEAKAGE_STATUS = ZERO_LEAKAGE_VERIFIED` (`shared_problem_ids=0`, `shared_structural_groups=0`, `shared_solid_instances=0`, `shared_state_signatures=0`, `vietnamese_138_benchmark_text_overlap=0`).
10. **Những nhãn nào có oracle hoặc counterfactual evidence?** Tất cả 11 lớp Phase G2 trong `EXPERIENCE_DATASET_MANIFEST.json`; nhãn huấn luyện (`PREFERRED_VERIFIED`, `VALID_LOWER_VALUE`, `REJECTED_INVALID`) chỉ sinh từ nhánh đã kiểm chứng L0-L4 và rollout đối chứng (`cf_aux_diverse`, `cf_anti_m0_reverse`), tuyệt đối không dùng `VALID_UNEXPLORED` (`2057`) hay `BUDGET_EXHAUSTED` (`145`) làm nhãn âm.
11. **Model 2 có học được từ correction datasets không?** `MARGINAL_OR_NO_GAIN`: thu được `79` mẫu correction trạng thái quyết định đã xác minh (phân bố theo split: `{"train_a": 52, "val_a": 27}`, xem [`VERIFIED_CORRECTION_DATASET_REPORT.md`](VERIFIED_CORRECTION_DATASET_REPORT.md)): tăng trọng số mẫu lỗi ở Round 3 giảm `expanded` trên `held_80` (`448 -> 435`), nhưng lại làm giảm nhẹ `val_a` Top-1 (`0.8851 -> 0.8411` vs `0.8709` control) và Protocol A Top-1 (`0.8745 -> 0.8403`).
12. **Linear có tiếp tục tốt hơn M0 không?** Có về **chất lượng xếp hạng ứng viên** và **giảm số trạng thái mở rộng có cấu trúc**: Protocol A Top-1 `0.5285 -> 0.8745`, Protocol B `0.7787 -> 0.9836`, `L2` giảm mở rộng `-13.86%` (`held_80`) đến `-28.06%` (full Protocol A). Nhưng không nhanh hơn về mean wall-clock trên `vi_114` dưới L2 (`2,841.9 -> 2,995.4 ms`).
13. **Tiny MLP có lợi ích bổ sung không?** Không: `2,817` tham số có val Top-1 ngang `linear_pairwise` (`0.8752`), kém hơn trên held-out Protocol A (`0.8441` vs `0.8745`) & Protocol B (`0.9426` vs `0.9836`), và tốn `14x` thời gian suy luận trên `vi_114` (`490.9 ms` vs `35.1 ms`).
14. **Model 2 có giảm expanded states không?** Có trên bài toán có cấu trúc nhiều nhánh: `-13.86%` (`505 -> 435`) trên `held_80`, `-28.06%` (`1,233 -> 887`) trên full Protocol A (`140` ca), `-6.7%` trên Protocol B (`506 -> 472`). Nhưng trên `vi_114` (nơi `optimized-s2 M0` đã gần tối ưu ~13 bước/ca), L2 tăng nhẹ `+3.73%` (`1,500 -> 1,556`), còn L3 `warmup=2` giữ đúng `1,500`.
15. **Model 2 có giảm tổng planning latency không?** Tách bạch hai tầng: phần lớn speedup (`21,475.5 -> 2,841.9 ms`, `7.56x`) đến từ **tối ưu tìm kiếm tất định (`optimized-s2`)**. Bản thân Model 2 L2 không giảm mean latency trên `held_80` (`956.1 -> 989.1 ms`, `+3.45%`, p95 `-1.64%`) hay `vi_114` (`+5.40%`), dù `L3 warmup=2` đạt `-7.07%` trên `vi_114` (`2,841.9 -> 2,641.0 ms`, `95% CI [-3.55, -0.24] ms`).
16. **Lợi ích có tái lập trên held-out problems không?** Lợi ích **ranking Top-1/MRR/NDCG** và **giảm expansion** tái lập rõ trên Protocol A (`140` ca) và Protocol B unseen families (`90` ca) qua `3` vòng xen kẽ; lợi ích **wall-clock L2** không tái lập.
17. **Model 2 có gây false refusal mới không?** Không: `0` wrong-served, `0` false refusal trên toàn bộ `140` Protocol A, `90` Protocol B, `114` Vietnamese, `24` negative safety probes và `11/11` lỗi K3.
18. **Policy có giữ nguyên giới hạn authority không?** Có: `MODEL2_AUTHORITY_BOUNDARY = PRESERVED` (chỉ đọc feature float, mọi bước qua `execute_operator` + `L0-L4`, K2 chỉ bật tối đa `L3`, `L4` tắt).
19. **Có cần mở rộng kích thước model không?** Không — Tiny MLP lớn hơn `32x` đã cho thấy kém hiệu quả hơn Linear 87 tham số.
20. **Có cần thay đổi feature schema không?** Chưa cần — giữ nguyên `86` chiều trong chiến dịch này.
21. **Những capability nào đã có prototype độc lập?** 3 prototype cô lập ngoài repo đều đạt `PROTOTYPE_VERIFIED` (`INDEPENDENT_GEOMETRY_CAPABILITY_PROTOTYPES.md`): mặt cầu nội tiếp đa diện (`5/5`), giao & tiếp xúc mặt cầu–mặt phẳng (`6/6`), thiết diện trụ/nón song song trục & qua đỉnh (`6/6`).
22. **Những capability nào phải chờ shared Registry?** Đưa 3 capability prototype lên production (Registry `/33`, Local Parser wording, Dynamic `OPERATOR_SPECS` & `circle3`/curved Scene3D adapter), mở rộng Local Parser cho `AUD-S05` / `EXP-B4_given_H` / `EXP-C2`, xử lý `planner.py:1866`, và `5` mismatch / `10` Dynamic-only parity với Session 1.
23. **Chất lượng Scene3D có hồi quy không?** Không (`SCENE3D_REGRESSION = PASS_ZERO_REGRESSION`): `182/182` oracle & L4 pass, `0` continuity errors, `0` step mismatch, frontend `tsc` 0 lỗi, `198/198` Vitest (`2,337` tests), `15/15` zero-port Playwright sync `delta=0`, `mobile=PASS`, ảnh chụp `dihedral_perp` & `skew_cube` đã kiểm bằng mắt qua `read_file`.
24. **Các historical artifacts có được bảo toàn không?** Có: `115c057c`, `7f83e52ae`, `eb020ee9d`, `axo-construction-policy-v3_s1.json` và 2 thư mục nghiên cứu cũ giữ nguyên vẹn, đồng thời đóng gói archive `.zip` kép (`sha256=c98958e16c924caa...`).
25. **Session 2 đã sẵn sàng tích hợp với Session 1 chưa?** Có (`READY_FOR_COORDINATED_INTEGRATION`), kèm `COORDINATED_INTEGRATION_HANDOFF.md` đầy đủ, không tự merge/push, không chạy Full T3 trước khi tích hợp.

---

## 21 Verdicts Ledger

| Verdict Key | Value |
|---|---|
| `INDEPENDENT_CONSTRUCTION_QUALITY` | **`CLOSED_C1_TO_C4_VERIFIED`** |
| `DYNAMIC_GENERATION_PRESERVATION` | **`PRESERVED`** |
| `STATIC_TEMPLATE_REGRESSION` | **`NONE`** |
| `OPERATOR_COMPOSITION_INTEGRITY` | **`PASS_29_OPERATORS_COMPLIANT`** |
| `EXPERIENCE_DATASET_READINESS` | **`READY`** |
| `DATASET_LEAKAGE_STATUS` | **`ZERO_LEAKAGE_VERIFIED`** |
| `MODEL2_FEATURE_COMPATIBILITY` | **`VERIFIED_86_DIM_HASH_LOCKED_A6DD514B48A50638`** |
| `MODEL2_LEARNING_CAPABILITY` | **`VERIFIED`** |
| `MODEL2_CORRECTION_LEARNING` | **`MARGINAL_OR_NO_GAIN`** |
| `MODEL2_GENERALIZATION` | **`VERIFIED`** |
| `MODEL2_CLOSED_LOOP_GAIN` | **`POSITIVE`** |
| `MODEL2_RUNTIME_EFFICIENCY` | **`MIXED_EXPANSION_GAIN_NO_L2_MEAN_LATENCY_SPEEDUP`** |
| `MODEL2_AUTHORITY_BOUNDARY` | **`PRESERVED`** |
| `MODEL2_PRODUCTION_ADOPTION` | **`KEEP_M0_DETERMINISTIC_DEFAULT_ADVISOR_OFF`** |
| `GEOMETRY_PROTOTYPE_READINESS` | **`RESEARCH_PROTOTYPE_ONLY_3_VERIFIED`** |
| `MATHEMATICAL_CORRECTNESS` | **`PASS_182_OF_182_ORACLE_AND_L4`** |
| `SCENE3D_REGRESSION` | **`PASS_ZERO_REGRESSION`** |
| `EXTERNAL_PEDAGOGICAL_VALIDATION` | **`NOT_MEASURED`** |
| `SESSION_ISOLATION` | **`PASS_ZERO_NEW_OVERLAP`** |
| `FULL_T3_STATUS` | **`NOT_RUN_PENDING_COORDINATED_INTEGRATION`** |
| `SESSION2_INTEGRATION_READINESS` | **`READY_FOR_COORDINATED_INTEGRATION`** |

