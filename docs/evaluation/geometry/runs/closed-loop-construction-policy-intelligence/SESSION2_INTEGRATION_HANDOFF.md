# Session 2 — Integration Handoff (`closed-loop-construction-policy-intelligence`)

- **Run ID:** `closed-loop-construction-policy-intelligence`
- **Branch / Worktree:** `feat/geometry-model2-development` (`.superpowers/worktrees/geometry-model2-development`)
- **Ancestry Preserved:** `06bc48a7c79767918788e34971f69ed08cd2805c` (prior campaign HEAD), Candidate 166 (`EVALUATION_CANDIDATE.json`, `CACHE_VERSION = "166"`), `cache_identity.lock.json`
- **Live AI Budget:** `ALLOW_LIVE_AI = "0"` (`0` external LLM/Gemini calls)
- **Default Runtime Recommendation:** `KEEP_ARM_C_RUNTIME_ADAPTIVE_V5_AS_SHIPPED_DEFAULT`
- **Stop State:** `SESSION2_CLOSED_LOOP_INTELLIGENCE_ACCEPTANCE_AND_INTEGRATION_REVIEW`

---

## 1. Trạng Thái Artifacts & Quyền Sở Hữu

### 1.1 Artifacts Shipped Được Bảo Toàn Nguyên Byte
| Artifact | Path | Bytes | SHA-256 | Role |
|---|---|---:|---|---|
| **V5 (Default Shipped)** | `backend/app/simulation/construction/policy_artifacts/axo-construction-policy-v5.json` | `35804` | `bd190eae346bbe7b3064447f5288822a0c9d4e7c43820bdbcaf4a2da3f479abb` | **SHIPPED DEFAULT — PRESERVED** (`feature_dim=86`, `hidden=16`, `op_contract=a6dd514b48a50638`) |
| **V6 Candidate** | `backend/app/simulation/construction/policy_artifacts/axo-construction-policy-v6-candidate.json` | `10466` | `28baddba4813624b97af3da409aa3845bb91f97b6dafa5946ec82ebe56e5ecf0` | Research opt-in (`feature_dim=130`, `hidden=0`, `op_contract=be5d09cbf387319c`) |
| **MS-V1 Candidate (L5)** | `backend/app/simulation/construction/policy_artifacts/axo-construction-policy-ms-v1-candidate.json` | `9862` | `e0c2a816fc2bcbbb6a20d38ddd2d30634bcf53dc6c15bdd665b608426d4db294` | Research opt-in (`feature_dim=83`, `hidden=0`, `op_contract=be5d09cbf387319c`) |
| **Arm6 DomainAware 93d (Research Temp)** | `D:\tmp\axo-session2-closed-loop\checkpoints\Arm6_DomainAware_SearchAware.json` (archived in `data/`) | `12043` | `1c11896dff4ec722280f39a39b80080742073810a4d364d67d1cb60751ff1f9f` | Research-only `93d` comparator + `trained_ops`/`trained_goals` metadata (`NOT` copied to shipped `policy_artifacts/`) |

### 1.2 Thay Đổi Mã Nguồn Sản Phẩm Trong Phạm Vi Session 2
Chỉ chỉnh 2 tệp trong `backend/app/simulation/construction/`:
1. [`backend/app/simulation/construction/planner.py`](../../../../../backend/app/simulation/construction/planner.py):
   - Opt-in `SearchBudget.preserve_multigoal_focus_across_plans: bool = False` (khi `True`, giữ `focus_single_unmet` cho các trạng thái multi-goal chưa xong mục tiêu phụ trước và sau khi tìm thấy Plan 1).
   - Bổ sung telemetry tách biệt cho bài toán nhiều lời giải: `first_plan_expanded_states`, `first_plan_candidate_operators_evaluated`, `first_plan_elapsed_ms`, `first_plan_discovered_ms`, `plan_milestones`.
   - Hỗ trợ `PolicyGuide.calibrated_adaptive_gate` (`eff_margin = 1.5`), `enforce_trained_domain_guard` (`skip_reason="out_of_trained_domain"`), và `local_offset_only` (không tích luỹ penalty `policy_accum` lên độ ưu tiên con qua nhiều tầng).
2. [`backend/app/simulation/construction/policy.py`](../../../../../backend/app/simulation/construction/policy.py):
   - Opt-in `PolicyGuide` controls: `calibrated_adaptive_gate`, `enforce_trained_domain_guard`, `priority_mode` (`"cumulative_nll"`, `"bounded_local_margin"`, `"rank_offset"`, `"tie_break_only"`), `score_temperature`, `local_offset_only`, `_trained_domain_cache`, `_resolve_trained_domain`, `is_in_trained_domain`, cập nhật `offsets_for_candidates` và `telemetry()`.

**Không chạm** tới `MAIN`, `SS1` (`AxoV9`), `backend/app/ai/**`, `registry.py`, `frontend/**`, `integration.py`, `EVALUATION_CANDIDATE.json`, `cache_identity.lock.json`, `CACHE_VERSION`, hay bất kỳ historical run/archive nào.

---

## 2. Phán Quyết Nghiệm Thu & Bằng Chứng Thực Nghiệm (`MODEL2_ADOPTION_DECISION.json`)

Theo cổng preregistered khóa trước khi chạy fresh evaluation (`manifests/preregistered_acceptance_gates.json`, `sha256: d176adf7dc3275c07ec3f6fc5c7289cc3908bdb0d67eb9b3b6311b120d2cceb4`), cấu hình đã chọn từ dev **`Selected_ClosedLoop_MS_V1_Integrated`** (`MS-V1` + `first_plan_only=False` + `local_offset_only=True` + `calibrated_adaptive_gate(1.5)` + `preserve_multigoal_focus_across_plans=True`):

1. **Mặt tích cực đã xác minh:**
   - **Zero wrong-served** trên toàn bộ 6 cohort đối chứng (`cl_fresh_final_eval`, `cl_fresh_hard_diagnostic`, `cl_fresh_structural_holdout`, `ms_final_eval`, `Multi_goal_cohort`, `Prospective_75`) ở cả `mp=1` và `mp=3`, giữ nguyên `10/10` negative/unsupported refusal trên `cl_fresh_final_eval`, `14/14` trên `S2_48`, `6/6` trên `Bridged_D144`.
   - **`cl_fresh_final_eval` (100 fresh):** `mp=1` giảm `477 -> 448` (`-6.13%`, `28W/53T/9L`, `p=0.002563`); `mp=3` giảm `968 -> 771` (`-20.44%`, `23W/67T/0L`), `full_p95` `70.74 ms -> 65.61 ms` (`p95_ratio=0.9135`).
   - **`Multi_goal_cohort` (57):** `mp=3` tăng `112 -> 119` plans (`+7`), giảm `first_plan_exp` `574 -> 326` (`-43.21%`), tổng expansions `1718 -> 1375` (`-19.97%`), `full_p95` `558.37 ms -> 369.45 ms`.
   - **`cl_fresh_hard_diagnostic` (42 fresh):** `mp=3` tổng expansions giảm `1021 -> 624` (`-38.88%`), `full_p95` `131.10 ms -> 74.17 ms`; tuy nhiên ở `mp=1`, `Selected_MS_V1` hòa tổng với `V5` (`365` vs `365`, `0.0%`, dù thắng `23W/1T/18L` và vượt `M0_deterministic_opt=549` tới `-33.52%`).
2. **Lỗi & giới hạn khiến KHÔNG đề xuất đổi default hay selective rollout ngay:**
   - **Vi phạm M1 trên `Prospective_75 (mp=3)`:** Tổng số plan giảm **`142 < 144`** do đúng 1 ca đơn mục tiêu `P75_70_m0_regtri_vol` rơi từ `3` plans xuống `1` plan (`exp: 165 -> 167`), nguyên nhân là cờ **`first_plan_only=False`** khiến `MS-V1` được gọi tới `130` lần ở giai đoạn sau Plan 1 trên bài toán đơn mục tiêu đối xứng (ngược lại, `DomainAware_93d_Integrated` vẫn giữ `144/144` plans).
   - **M4 Runtime Non-Inferiority chưa đạt đủ (`crit_point_pass=False`, `host_idle_confirmed=False`):**
     - `ms_final_eval (mp=3)` tăng calls sau Plan 1 (`29 -> 748`), đẩy `full_p95_ratio = 1.2139` (`> 1.10`); `Prospective_75 (mp=3)` `full_p95_ratio = 1.3315` (`> 1.10`); `cl_fresh_structural_holdout (mp=1)` `fp_p95_ratio = 1.0564`.
     - Host benchmark không rảnh (`cpu_load_pct`: pre=`48%`, post=`76%`, 11 tiến trình Python đồng thời), buộc giữ **`IDLE_HOST_RUNTIME_CONFIRMATION_PENDING`** và **`RUNTIME_NON_INFERIORITY_INCONCLUSIVE`**.
3. **Phát hiện comparator nghiên cứu `DomainAware_93d_Integrated` (chỉ tham khảo cho chu kỳ sau, không promote hậu kiểm):**
   - Trên cùng 3 fresh splits, comparator `DomainAware_93d_Integrated` (93d + D6 On-Policy) đạt: `cl_fresh_final_eval mp=1: 423` (`-11.32%` vs V5), `cl_fresh_hard_diagnostic mp=1: 303` (`-16.99%` vs V5), `cl_fresh_structural_holdout mp=1: 186` & `mp=3: 360`, `Multi_goal_cohort mp=3: 1345` (`119` plans), `Prospective_75 mp=3: 144/144` plans, bundle compile e2e nhanh nhất (`5098.14 ms` vs `V5 5360.43 ms`, `p95=124.32 ms`), nhưng vì bị trade-off nhẹ ở `dev_mg_pool` (`799` vs `775` của `Arm3` trên dev) nên chưa được chọn làm candidate chính ở Cycle 3 và vẫn cần test lại ở chế độ goal-count scoped trên host rảnh.

---

## 3. Các Phương Án Tích Hợp Đề Xuất Cho Phối Hợp Tiếp Theo

| Phương án | Mô tả kỹ thuật | Rủi ro | Khi nào áp dụng |
|---|---|---|---|
| **Option A (Hiện hành — Khuyến nghị)** | Giữ `Arm_C_Runtime_Adaptive_V5` làm shipped default; bảo toàn mọi flag mới ở trạng thái opt-in (`default=False` / `priority_mode="cumulative_nll"`). | Thấp nhất (`0` thay đổi hành vi runtime). | **Ngay bây giờ** cho tích hợp hiện tại. |
| **Option B (Deterministic Planner-Only Safe Upgrade)** | Bật `SearchBudget.preserve_multigoal_focus_across_plans=True` (chỉ tác động `len(goal_specs) >= 2` sau Plan 1) + giữ các counter `first_plan_*` / `plan_milestones` trong telemetry. | Rất thấp: bất biến trên 100% bài toán đơn mục tiêu; tăng multi-goal completeness trên `Multi_goal_cohort` và giảm `M0` overhead hậu Plan 1. | Sau review nhanh ở `integration.py`. |
| **Option C (Giả thuyết Selective Routing có scoping cho chiến dịch sau)** | Quy tắc runtime thuần túy (không oracle, không case ID): chỉ bật `local_offset_only=True`, `calibrated_adaptive_gate=True (1.5)`, `enforce_trained_domain_guard=True` với `first_plan_only = (len(goal_specs) == 1)` (ngăn hoàn toàn 130–719 call thừa sau Plan 1 trên ca đơn mục tiêu như `P75_70_m0_regtri_vol` & `ms_final_eval`), giữ `M0` fallback tức thì. Chờ benchmark trên host rảnh (`cpu_load <= 15%`) trước khi kích hoạt. | Cần confirm trên host rảnh và kiểm định thêm vì Option C được đề xuất *sau* chẩn đoán fail `P75_70` (không hợp thức hóa cho chu kỳ này). | Chiến dịch kiểm chứng độc lập tiếp theo trên `Arm6` / `MS-V1` với `first_plan_only=(len(goals)==1)`. |
| **Option D (Product First-Plan Streaming)** | Đường product `bridge_plus_Selected_MS_V1_Integrated` đạt `20/20` (`41` plans), internal first-plan search chỉ `383.47 ms` cho 20 đề (~`19 ms/đề`) so với `877.8 ms` full `mp=3` search và `2271.04 ms` `product_route_off`. Phát Plan 1 ngay lập tức trong streaming và để các plan 2–3 chạy bất đồng bộ ở background worker. | Yêu cầu phối hợp schema `integration.py` / `route_d`. | Khi `SS1` & product pipeline sẵn sàng streaming multi-plan. |

---

## 4. Danh Sách Phối Hợp Shared Contracts (Không Tự Ý Sửa Trong SS2)

1. **`backend/app/simulation/construction/integration.py`:** Chưa đổi dây nối runtime default; nếu kích hoạt Option B (`preserve_multigoal_focus_across_plans=True`) hoặc chuẩn bị Option C (`first_plan_only=(len(goal_specs) == 1)`), cần review cùng chủ sở hữu tích hợp.
2. **`docs/evaluation/semantic-benchmark/EVALUATION_CANDIDATE.json` & `cache_identity.lock.json`:** Giữ nguyên Candidate 166 (`freeze_evaluation_candidate.py --verify-historical --json` PASS, `lock_cache_identity.py --verify` PASS). Khi tạo Candidate tích hợp mới sau này, cần re-freeze đồng bộ với `planner.py` và `policy.py`. (`test_cat14_freeze_evaluation_candidate_verify` hiện được deselect có chủ đích vì 2 tệp owned trong `construction/` đã cập nhật sau Candidate 166.)
3. **`docs/CURRENT_STATE.md` & `docs/EVIDENCE_INDEX.md`:** Cần đăng ký `closed-loop-construction-policy-intelligence` vào bảng evidence và cập nhật tình trạng thực nghiệm theo đúng phán quyết giữ `V5` làm shipped default.
4. **Idle-Host Confirmation Run:** Cần chạy lại `backend/scripts/run_closed_loop_matched_eval.py` trên máy rảnh (`cpu_load_pct <= 15%`, không có process Python song song) để khép trạng thái `IDLE_HOST_RUNTIME_CONFIRMATION_PENDING`.
