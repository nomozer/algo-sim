# Session 2 Integration Handoff — Adaptive Construction Policy & Runtime Adoption

- **Wave / Run ID:** `adaptive-construction-policy-runtime-adoption` (`SESSION2_ADAPTIVE_CONSTRUCTION_POLICY_RUNTIME_ADOPTION`)
- **Stop Status:** `SESSION2_ADAPTIVE_POLICY_RUNTIME_ADOPTION_REVIEW`
- **Branch / Worktree:** `feat/geometry-model2-development` (`D:\Documents\projects\algo-sim\.superpowers\worktrees\geometry-model2-development`)
- **Base Ancestors Preserved:** `981aa629a342fa711f8beebe43c7922327edd3ba` (`closed-loop-construction-policy-intelligence`) · Candidate 166 `2864d1fb58693e8dac55649ab5af25cd405be6ff` (`MAIN`, untouched)
- **Code & Test Commit Before Final Deliverables (`HEAD` for code/tests):** `264d9a9cac7f0014e41732d6186f589cfd217bab` (Commits 1–4: `47d47b5a5`, `6ac9b28cb`, `489e489f5`, `264d9a9ca`)
- **Policy Mode Guardrail:** `ALLOW_LIVE_AI=0`, `ALGOSIM_DISABLE_DOTENV=1` (0 LLM calls; 100% deterministic neuro-symbolic construction planner/policy verification)

---

## 1. Ba Phán Quyết Tiếp Nhận Tách Biệt (§15.M7 / M8)

Chiến dịch giữ **ba phán quyết độc lập** theo đúng đặc tả [MODEL2_ADOPTION_DECISION.json](./MODEL2_ADOPTION_DECISION.json) và [preregistered_adoption_gates.json](./manifests/preregistered_adoption_gates.json):

| Quyết định | Phán quyết chính thức | Lý do và điều kiện |
|---|---|---|
| **1. Option B Deterministic Planner Upgrade (độc lập)** | `DETERMINISTIC_PLANNER_UPGRADE_NOT_READY` | Bảo toàn `1248/1248` cặp single-goal (`0` vi phạm bất biến), nhưng khi chạy **độc lập** cùng `M0`/`V5` gây tăng mở rộng trên multi-goal (`Multi_goal_cohort +14`, `Prospective_75 +18`, `ms_final_eval +18/+16`, `P75_46_mg_cuboid +20/+29`, 13/187 ca multi-goal tăng). Chỉ phát huy tích cực khi **ghép cùng Option C controller** (khép `P75_70` và tăng tái sử dụng tiên quyết). |
| **2. Model 2 Controller Upgrade (Option C + Domain Guard)** | **`SELECTIVE_ADOPTION_READY`** (opt-in) · `CURRENT_ADAPTIVE_V5_REMAINS_PREFERRED` (mặc định runtime) | Khép triệt để hồi quy sau Plan 1 (`P75_70`: `1 -> 3` plans với `0/0` calls sau Plan 1; `0` per-case plan loss trên `15/15` pool arms và toàn bộ corpus), kích hoạt fail-closed domain guard cho mixed/rare domain, nhưng **chưa nối mặc định** vì `PRODUCT_RUNTIME_WIRING_PENDING` và thiếu xác nhận trên máy nhàn rỗi (`IDLE_HOST_RUNTIME_CONFIRMATION_PENDING`). |
| **3. Model Artifact Adoption (`arm_id` & default runtime)** | **`SELECTIVE_ADOPTION_READY`** (opt-in khuyến nghị: **`Arm_C_MS_V1_scoped_OptionB`**; dự phòng: **`Arm_D_93d_scoped_OptionB_cap8`**) · **`CURRENT_ADAPTIVE_V5_REMAINS_PREFERRED`** (mặc định) | Cả `Arm_C` (`MS_V1` 83d) và `Arm_D` (`Arm6_DomainAware` 93d, cap8) đạt `0` wrong-served, `90/90` `ad_fresh_representative`, `42/42` `ad_fresh_hard`, `35/35` `ad_fresh_structural_holdout`, `75/75` & `144/144` plans `Prospective_75` (`P75_70 == 3`), giảm mạnh mở rộng trên `ad_fresh_hard` (`-33.85%` / `-23.08%` mp1; `-47.85%` / `-31.64%` mp3) và `ad_fresh_representative mp=1` (`Arm_D -15.82%`, `25W/65T/0L p=0.0`). Tuy nhiên **chưa thay V5 mặc định** do còn 3 blocker tại §3 bên dưới. |

**Valid Verdict Tokens đã phát hành:**
- Common verified tokens: `POST_FIRST_PLAN_REGRESSION_CLOSED`, `MULTIPLAN_PRESERVATION_VERIFIED`, `GOAL_SCOPED_GUIDANCE_GAIN_VERIFIED`, `DOMAIN_GUARD_VERIFIED`, `NO_ADDITIONAL_TRAINING_REQUIRED_FOR_CURRENT_CANDIDATE`, `SELECTIVE_ADOPTION_READY`, `CURRENT_ADAPTIVE_V5_REMAINS_PREFERRED`.
- Remaining blocking tokens: `PRODUCT_RUNTIME_WIRING_PENDING`, `IDLE_HOST_RUNTIME_CONFIRMATION_PENDING`, `RUNTIME_NON_INFERIORITY_INCONCLUSIVE`.

---

## 2. File Sản Phẩm Đã Sửa & File Đã Khóa Nguyên Vẹn

### 2.1 File mã nguồn sản phẩm thuộc Session 2 đã chỉnh sửa (Commits 1–4)
1. [policy.py](../../../../../backend/app/simulation/construction/policy.py):
   - Triển khai điều khiển **Option C**: `goal_scoped_first_plan_only`, `rekey_frontier_on_stop`, `post_first_plan_max_calls`.
   - Chuẩn hóa **Domain Guard fail-closed** với `mixed_domain_mode` (`permissive_legacy`, `safe_fallback`, `selective_normalized`) và metadata miền chặt chẽ trong [`DOMAIN_COVERAGE_AND_TARGETED_LEARNING_REPORT.json`](./DOMAIN_COVERAGE_AND_TARGETED_LEARNING_REPORT.json).
2. [planner.py](../../../../../backend/app/simulation/construction/planner.py):
   - Phase B4 telemetry tách rạch ròi `before_p1` / `after_p1` (expansions, candidate ops, policy calls/skips, thời gian gate/feature/inference), logic dừng theo mục tiêu (`goal_scoped_first_plan_only`), `rekey_frontier_on_stop`, và cờ `Option B` ghép cặp trong cùng controller.
3. [presentation_adapter.py](../../../../../backend/app/simulation/construction/presentation_adapter.py):
   - Tối ưu đường biên dịch complete bundle và bổ sung helper nội bộ `compile_single_verified_plan_payload` cho hợp đồng giao diện first-plan nội bộ (Option D).

### 2.2 Bộ kiểm thử mới & script tái lập (trong Session 2 branch)
- [test_adaptive_policy_runtime_adoption.py](../../../../../backend/tests/geometry/test_adaptive_policy_runtime_adoption.py): 15 nhóm kiểm thử nghiệm thu (`15 passed`), đã tách rời `test_04` với `max_call_ms=5000.0` và `EV.PF._load_p75_items()` để không bị nhiễu CPU tải nền.
- Bộ scripts `backend/scripts/*adaptive*.py` (`verify_adaptive_adoption_baseline.py`, `run_adaptive_cycle0_repro_and_option_b.py`, `run_adaptive_cycle1_guidance_and_selection.py`, `run_adaptive_cycle2_domain_and_learning.py`, `run_adaptive_cycle2_runtime_and_geometry.py`, `build_fresh_adaptive_adoption_splits.py`, `run_adaptive_matched_eval.py`, `run_adaptive_automated_validation.py`, `export_adaptive_adoption_traces.py`).

### 2.3 Ranh giới sở hữu & tài sản bất biến được bảo toàn tuyệt đối
- **Không chạm:** `MAIN` (`D:\Documents\projects\algo-sim`), worktree `SS1` (chứa tiến trình `llama-server.exe` của SS1), `backend/app/ai/**`, `backend/app/simulation/geometry_functions/registry.py`, `backend/app/simulation/construction/integration.py`, `frontend/**`.
- **Không đổi khóa cache / snapshot:** `CACHE_VERSION = "166"`, `cache_identity.lock.json` (`--verify` PASS), `EVALUATION_CANDIDATE.json` (`--verify-historical` PASS, `so_file = 161`).
- **Artifacts chính sách giữ nguyên từng byte:**
  - `V5` (`axo-construction-policy-v5.json`): `bd190eae346bbe7b3064447f5288822a0c9d4e7c43820bdbcaf4a2da3f479abb` (`35804` B)
  - `V6` (`axo-construction-policy-v6-candidate.json`): `28baddba4813624b97af3da409aa3845bb91f97b6dafa5946ec82ebe56e5ecf0` (`10466` B)
  - `MS_V1` (`axo-construction-policy-ms-v1-candidate.json`): `e0c2a816fc2bcbbb6a20d38ddd2d30634bcf53dc6c15bdd665b608426d4db294` (`9862` B)
  - `Arm6_DomainAware_93d` (`Arm6_DomainAware_SearchAware.json`): `1c11896dff4ec722280f39a39b80080742073810a4d364d67d1cb60751ff1f9f` (`12043` B)
- **Product-Engine Parity (`SEARCH_ENGINES["optimized"]`):** Qua kiểm chứng `product_engine_parity_mp3` ở [MATCHED_RUNTIME_AND_MULTIPLAN_PERFORMANCE.json](./MATCHED_RUNTIME_AND_MULTIPLAN_PERFORMANCE.json), cả 5 arm đều khớp chính xác số phương án qua đường engine sản phẩm (`185/185` trên `ad_fresh_representative`, `142/142` trên `Prospective_75`, `0` wrong-served, `0` plan loss so với `M0`/`V5`).

---

## 3. Blockers Hiện Hữu Trước Khi Có Thể Cân Nhắc Default Promotion

1. **`IDLE_HOST_RUNTIME_CONFIRMATION_PENDING` (Host Contention):**
   - Trong suốt 10 mẫu đo nền (`host_monitoring` tại [MATCHED_RUNTIME_AND_MULTIPLAN_PERFORMANCE.json](./MATCHED_RUNTIME_AND_MULTIPLAN_PERFORMANCE.json)), tiến trình `llama-server.exe` của SS1 chạy song song; CPU đạt đỉnh `94.0%`, trung bình `60.2%`, tối thiểu `40.0%` — vượt xa ngưỡng khóa `<= 15.0%` (`idle_host_qualified = false`).
2. **`RUNTIME_NON_INFERIORITY_INCONCLUSIVE` (P95 CI Upper Bound > Margin trên Prospective_75 mp=3):**
   - Dù trên `ad_fresh_representative mp=3` hoàn chỉnh bundle `p95` cải thiện (`Arm_C`: `0.8111`, `Arm_D`: `0.8134` so với `V5`), trên `Prospective_75 mp=3` (dưới tải CPU `94%`), tỷ số `full_search p95` là `1.0927` (`CI95 [0.7487, 1.1175]`) cho `Arm_C` và `1.0957` (`CI95 [0.6913, 1.1653]`) cho `Arm_D` — cận trên `CI95` vượt ngưỡng `1.05` đã tiền đăng ký trong [preregistered_adoption_gates.json](./manifests/preregistered_adoption_gates.json).
3. **`PRODUCT_RUNTIME_WIRING_PENDING` (Chưa nối hợp đồng runtime phối hợp):**
   - [integration.py](../../../../../backend/app/simulation/construction/integration.py) và [backend/app/ai/**](../../../../../backend/app/ai) vẫn giữ nguyên đường mặc định Candidate 166 (`V5` / config hiện hành) theo đúng ranh giới sở hữu Session 2.

---

## 4. Hợp Đồng Chung & Yêu Cầu Tích Hợp Phối Hợp (Integration Window Tiếp Theo)

1. **`integration.py` & Policy Wiring Opt-In:**
   - Khi mở cửa sổ tích hợp phối hợp với Session 1/Owner, tích hợp Option C controller (`goal_scoped_first_plan_only=True`, `rekey_frontier_on_stop=True`, `post_first_plan_max_calls` theo chế độ arm, `mixed_domain_mode` tương ứng `selective_normalized` cho `Arm_C` hoặc `safe_fallback` cho `Arm_D`) dưới cờ opt-in hoặc sau khi chạy lại benchmark trên **máy nhàn rỗi (`CPU <= 15%`)**.
   - Nếu kích hoạt đường mới cho `integration.py` hay đổi hành vi envelope mặc định trong `POST /api/analyze`, **bắt buộc** đồng bộ phối hợp cập nhật `CACHE_VERSION` và `cache_identity.lock.json` nếu envelope phục vụ thay đổi.
2. **Contract Payload Wrapper (~23 KB `scene3d` trùng lặp ở tầng wrapper):**
   - Hồ sơ H2 ([PRODUCT_PATH_PARITY_AND_BUNDLE_EFFICIENCY.json](./PRODUCT_PATH_PARITY_AND_BUNDLE_EFFICIENCY.json)) ghi nhận `mean_bare_bundle_bytes` ~`63218.1 B` trong khi `mean_product_wrapper_bytes` ~`95055.1 B` (Historical H2) và ~`63747 B` vs `85560 B` (`ad_fresh_representative mp=3`): wrapper sản phẩm nhân bản một trường `scene3d` (~22–23 KB) bên ngoài `plans[0]`. Việc tinh gọn wrapper cần sự đồng thuận với `backend/app/ai/**` và `frontend/**` (Session 1 / Frontend schema).
3. **Option D (`compile_single_verified_plan_payload`) vs External Streaming:**
   - Helper `compile_single_verified_plan_payload` đã sẵn sàng và đạt `90/90` parity nội bộ (thời gian first-plan batch `2163.48 ms` trong Cycle 2), nhưng chưa kích hoạt streaming HTTP/SSE từ `backend/app/ai/**`. Streaming API công khai và UI progressive rendering là công việc phối hợp ngoài phạm vi Session 2.
4. **Cổng nghiệm thu bắt buộc sau khi Idle-Host sạch:**
   - Chạy lại `backend/scripts/run_adaptive_matched_eval.py` khi `ss1_llama_server_detected=false` và `max_cpu_load_pct <= 15.0%` để đóng phán quyết M4 trước khi Owner phê duyệt thay V5 mặc định.
