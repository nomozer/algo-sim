# MODEL 2 INTEGRATION & RUNTIME QUALIFICATION — FINAL MASTER REPORT

**Run ID:** `model2-integration-runtime-qualification`  
**Worktree / Branch:** `feat/geometry-model2-development` (`.superpowers/worktrees/geometry-model2-development`)  
**Stop Condition:** `SESSION2_MODEL2_RUNTIME_QUALIFICATION_AND_COORDINATED_INTEGRATION_REVIEW`  
**Valid §14 Verdicts:** `CURRENT_ADAPTIVE_V5_REMAINS_PREFERRED` · `IDLE_HOST_RUNTIME_CONFIRMATION_PENDING` · `RUNTIME_NON_INFERIORITY_INCONCLUSIVE` · `SHARED_CONTRACT_COORDINATION_REQUIRED` · `COORDINATED_INTEGRATION_READY`

> [!IMPORTANT]
> **Epistemic Boundaries:** `optimality_claim = BEST_FOUND_UNDER_DEFINED_BUDGET` · `EXTERNAL_PEDAGOGICAL_VALIDATION = NOT_MEASURED` · `INDEPENDENT_H1_VALIDATION = NOT_MEASURED` · `PRODUCTION_DEPLOYMENT_VERIFIED = NO` · `linux_profile_status = TARGET_LINUX_PROFILE_NOT_MEASURED` (`ALLOW_LIVE_AI=0`, `0` external LLM calls).

---

## 1. Executive Summary & Gates Snapshot (`CONTROLLED_RUNTIME_QUALIFICATION.json`)

| Gate / Check | Locked Requirement (`preregistered_adoption_gates.json`) | `Arm_B_V5_OptionC_OptionB` (Controller Only on V5) | `Arm_C_MS_V1_scoped_OptionB` (`ms_v1_scoped`) | `Arm_D_93d_scoped_OptionB_cap8` (`domain_aware_93d_scoped_cap8`) |
|---|---|---|---|---|
| **M1 Correctness** | `wrong_served = 0`, `new_false_acceptance = 0`, `new_false_refusal = 0` | **PASS** (`0` wrong, `0` new ref.) | **PASS** (`0` wrong, `0` new ref.) | **PASS** (`0` wrong, `0` new ref.) |
| **M2 Multi-Plan** | `Prospective_75 >= 144` (`opt-s2`), `P75_70 = 3`, `0` plan losses vs V5/M0 | **PASS** (`144`, `P75_70=3`, `MG=119`, `MS=186`) | **PASS** (`144`, `P75_70=3`, `MG=118`, `MS=186`, `0` losses vs V5/M0) | **PASS** (`144`, `P75_70=3`, `MG=119`, `MS=186`, `0` losses vs V5/M0) |
| **M3 Search Intelligence** | `ad_fresh_hard mp_1 >= 10%` vs `V5_shipped`, `p < 0.05` | **FAIL** (`-7.69%`, regression `390->420`) | **PASS** (`-33.85%`, `p = 1.862645e-09`) | **PASS** (`-23.08%`, `p = 1.192093e-07`) |
| **M3 `ad_fresh_hard mp_3`** | Total expansions vs `V5_shipped` | `-39.45%` (`p = 7.629395e-06`) | **`-50.39%`** (`p = 1.192093e-07`) | `-31.64%` (`p = 1.192093e-07`) |
| **M3 `ad_fresh_rep`** | Expansions vs `V5_shipped` | `mp1: +4.55%`, `mp3: -2.53%` | `mp1: -8.0%`, `mp3: -6.32%` | **`mp1: -15.82%` (`p = 5.960464e-08`), `mp3: -8.0%` (`p = 1.953125e-03`)** |
| **M4 Rep. CI95 (`<= 1.05`)** | `mp_1 fp`, `mp_3 full`, `bundle e2e` paired CI95 upper <= `1.05` | `mp3` CI `[0.8145, 1.0614]` (fails `1.05`) | **PASS ALL 3** (`[0.6262, 0.9147]`, `[0.6988, 1.0397]`, `[0.7271, 0.9691]`) | **PASS ALL 3** (`[0.5621, 0.8611]`, `[0.6641, 0.9950]`, `[0.7279, 0.9650]`) |
| **M4 Crit. Point / CI95 (`<= 1.10`)** | Point & paired CI95 across 5 critical cohorts + P75 bundle | Point **PASS**, CI **FAIL** (`hard=1.3131`, `sh=1.5656`, `p75_mp3=1.2443`) | Point **PASS**, CI **FAIL** (`p75_mp3=1.3199`, `ms=1.2253`, `mg=1.1873`) | Point **FAIL** (`p75_mp3=1.1238`), CI **FAIL** (`sh=1.1517`, `p75_mp3=1.1664`) |
| **M4 Idle Host Gate** | `background_cpu <= 15%` continuously & no `llama-server` | **FAIL** (`max_bg = 67.68%`, `llama-server` active at `post_bundles..post_probes`) | **FAIL** (`idle_host_qualified = False`) | **FAIL** (`idle_host_qualified = False`) |
| **M5 & Product Wiring** | `0.0 MB` RSS growth, `142` prod P75 plans, `20/20` text route | Wired (`41` plans) | **PASS** (`0.0 MB`, `142`, `20/20`, `1.574 ms` load) | **PASS** (`0.0 MB`, `142`, `20/20`, `1.658 ms` load) |

> [!NOTE]
> Per [`prose_margin_correction_receipt.json`](receipts/prose_margin_correction_receipt.json), locked gates require **`<= 1.05`** on `ad_fresh_representative` (first-plan, full-search, and complete-bundle p95) and **`<= 1.10`** on critical cohorts (`ad_fresh_hard`, `ad_fresh_structural_holdout`, `Prospective_75`, `ms_final_eval`, `Multi_goal_cohort`). Note also that M1 checks `wrong_served == 0` and `new_false_refusal == 0` vs `V5_shipped`/`M0_base` (the single unsolved positive in `ms_final_eval` `104/105` is historical in `V5_shipped`, while `M0_base` solves `103/105`).

---

## 2. Automated Geometry Validation (`AUTOMATED_GEOMETRY_VALIDATION.json`)

- **Portable AGV Suites:** `smoke 22/22` (`0.52s`), `property_base_222 222/222` (`0` unexpected fail), `metamorphic_base_140 140/140` (`0` fail), `construction_quality_26 26/26` (L1/L2/L4/L5/L6 all `26`), `scene3d_semantic 26/26`, `structured_701 665/665 + 36 neg refused`, `vietnamese_138 114 pos + 23 neg + AUD-S05 known parser boundary` (`184/184` oracle & PG passed).
- **Cycle 3/4 Extensions & Mutation:** `property_cycle3_36 36/36`, `metamorphic_cycle3_16 16/16`, `o4_hybrid_negative_mismatches_5 5/5`, `o4_dynamic_only_10 10/10`, `full_138_regression 184/184` L4 strict replay (`0` machine leaks / doubled nouns), `scene3d_historical_211 211/211` (L1/L2/L4/L6 all `211`, `0` step-0/machine leaks), **`mutation_testing_22 = 22/22 killed (kill_score = 1.0)`**.
- **Product-Wired Non-Overlapping Corpora (`plan_for_advisor_mode`):**
  - `Prospective_75 (optimized-s2)`: `144` plans (`P75_70 = 3`) identically across `off_M0`, `v5_shipped`, `ms_v1_scoped`, `domain_aware_93d_scoped_cap8`.
  - `Prospective_75 (product optimized)`: `142` plans (`P75_70 = 1`) identically across all 4 (`P75_46 = 122 M0 / 113 V5 / 189 ms_v1_scoped & 93d`).
  - `S2_48`: `34/34` pos + `14/14` neg, `59` plans (`mp_3`), `0` wrong served across all 4.
  - `Bridged_D144_DC_and_LFA12`: `82/82` pos + `6/6` neg, `125` plans (`mp_3`), `0` wrong served across all 4.
  - `H1/H2/H3 Preservation`: `8/8` passed across all 4 (`H2_CONE_APEX_IRR_CHORD` = `2a²√34`, `scene3d_render = "non_visual"`, `scene3d_vertices = []`, `l4_strict_replay_passed = True`).
- **Pytest Suites & Integrity Gates:** `campaign_new_and_core_construction` (`99 passed, 0 failed`), `session2_construction_and_geometry_suites` (`1146 passed, 0 failed`, including `test_construction_worker_pool.py` `16/16` & `test_model2_runtime_qualification.py` `8/8`), `v2_integrity_pre_integration` (`16 passed, 2 deselected pre-commit`, `0 failed`), `non_freeze_and_publication_safety` (`50 passed, 0 failed`), `router_hybrid_and_cache` (`71 passed, 0 failed`), `docs_information_architecture` (`64 passed, 0 failed`), `freeze_verify_historical` (`exit 0`), `lock_cache_identity_verify` (`exit 0`).

---

## 3. Four Separate Adoption Decisions (§10)

1. **Deterministic Planner (Option B):** `NOT_APPROVED_STANDALONE` (`P75_46_mg_cuboid` regresses `+20` expansions `122 -> 142` when uncoupled). Approved only as **`COUPLED_OPT_IN_ONLY_VERIFIED`** (`preserve_multigoal_focus_across_plans=True` inside `policy.py` strictly when `guide is not None`).
2. **Model 2 Controller (Option C + Domain Guard):** `CONTROLLER_OPT_IN_WIRED_AND_MULTIPLAN_VERIFIED`. `goal_scoped_first_plan_only=True`, `rekey_frontier_on_stop=True`, `stall_expansions=36`, calibrated adaptive gate, and F2 domain guard (`9/9` passed) eliminate post-Plan-1 regressions and preserve `100%` of multi-plan counts vs `V5` and `M0`.
3. **Model Artifact (`V5` vs `MS-V1` vs `DomainAware 93d`):** Default remains `axo-construction-policy-v5.json` (`v5_shipped`). Recommended **Primary Opt-In = `ms_v1_scoped`** (`MS_V1` 83d Linear, `selective_normalized`); **Backup Opt-In = `domain_aware_93d_scoped_cap8`** (93d Linear, `safe_fallback`, `post_first_plan_max_calls=8`). No further training is needed.
4. **Product Runtime Readiness (Explicit 5-Stage Separation):**
   - `research_candidate_verified`: **`True`**
   - `runtime_opt_in_wired`: **`True`**
   - `runtime_opt_in_qualified`: **`False`** (shared host contended + critical-cohort CI95 upper bounds > `1.10`)
   - `default_replacement_candidate_ready`: **`False`** (`CURRENT_ADAPTIVE_V5_REMAINS_PREFERRED`)
   - `integrated_release_accepted`: **`False`** (awaiting coordinated SS1–SS2 merge window & re-lock)

---

## 4. Answers to All 18 Final Acceptance Questions (§13)

1. **Vì sao direct Planner có 144 plans nhưng product engine có 142 plans?**  
   [`DIRECT_PLANNER_PRODUCT_PARITY_REPORT.json`](DIRECT_PLANNER_PRODUCT_PARITY_REPORT.json): `SEARCH_ENGINES["optimized-s2"]` (`prune_redundant_root_actions=True`, `skip_duplicate_plan_verification=True`) verifies `3` plans on `P75_70_m0_regtri_vol` (`18a³√2` ×3, `exp=165, cand_ops=534`), whereas product default `SEARCH_ENGINES["optimized"]` (`prune_redundant_root_actions=False`) hits `max_candidate_operators=600` at `exp=116` after Plan 1. All other `74` cases in `Prospective_75` match identically (`141` plans).
2. **Có plan loss thực sự trong product route không?**  
   **Không.** Both under `optimized` (`142/142`) and `optimized-s2` (`144/144`), `off_M0`, `v5_shipped`, `ms_v1_scoped`, and `domain_aware_93d_scoped_cap8` match with `0` per-case plan losses vs `V5_shipped` and `M0_base` across all 6 cohorts + `S2_48` + `Bridged_D144_DC_and_LFA12`.
3. **Cấu hình effective của Arm C và Arm D có khớp manifest không?**  
   **Có.** Prior manifest omission (`permissive_legacy`) was reconciled in [`effective_candidate_manifest.json`](manifests/effective_candidate_manifest.json) and pinned in `MODEL2_POLICY_PROFILES`: `ms_v1_scoped` uses `selective_normalized` (`0` expansion delta vs `permissive_legacy` across `ad_fresh_*` and `Prospective_75`; `1` vs `2` plans on `Multi_goal_cohort` `ms_final_eval_F13_regular_hex_pyramid_001`, still `>= V5/M0`), and `domain_aware_93d_scoped_cap8` uses `safe_fallback` (`0` delta on `ad_fresh_*` + `Prospective_75`).
4. **Learned weights đóng góp bao nhiêu khi controller được giữ tương đương?**  
   Holding Option C + Option B identical (`Arm_B_V5_OptionC_OptionB` vs `Arm_C_MS_V1_scoped_OptionB` / `Arm_D`): `MS_V1` + V3 83d cuts `ad_fresh_hard mp_1` **`-38.57%`** (`420->258`, `p = 1.192093e-07`), `ad_fresh_hard mp_3` **`-18.06%`** (`930->762`, `p = 1.192093e-07`), `ad_fresh_representative mp_1` **`-12.0%`** (`575->506`, `p = 1.181793e-02`), and `Multi_goal_cohort mp_1` **`-41.47%`** (`557->326`). `93d+cap8` cuts `ad_fresh_representative mp_1` **`-19.48%`** (`575->463`, `p = 3.725290e-09`). `V5+OptionC` alone worsens first-plan search (`+7.69%` hard, `+4.55%` rep).
5. **Option B có đủ căn cứ tích hợp riêng không?**  
   **Không.** Standalone Option B adds `+20` expansions on `P75_46_mg_cuboid` (`122->142`) and regresses `Prospective_75` (`1732->1750`), `Multi_goal` (`1703->1717`), and `ms_final_eval` (`2490->2508`). Only coupled Option B inside opt-in profiles when `guide is not None` is approved.
6. **Controller mới có bảo toàn multi-plan không?**  
   **Có.** `144` plans `Prospective_75` (`opt-s2`, `P75_70=3`), `142` plans (`optimized`, `P75_70=1`), `126` (`ad_fresh_hard`), `185` (`ad_fresh_representative`), `186` (`ms_final_eval` vs `179 V5`), `118`/`119` (`Multi_goal_cohort` vs `112 V5`), `0` plan losses vs `V5`/`M0`.
7. **MS-V1 hay 93d phù hợp hơn với runtime?**  
   **`ms_v1_scoped` (`MS_V1`) phù hợp hơn làm primary opt-in; `domain_aware_93d_scoped_cap8` là backup opt-in.** `MS_V1` wins hard cohorts (`-33.85%` mp1, `-50.39%` mp3), passes `m4_point_pass` across all cohorts, and sits in-tree. `93d+cap8` wins `ad_fresh_representative` (`-15.82%` mp1) & `Multi_goal` (`119` plans) but fails `Prospective_75 mp_3` point p95 (`1.1238 > 1.10`) and resides out-of-tree in `D:\tmp`.
8. **Có cần huấn luyện thêm không?**  
   **Không** (`NO_ADDITIONAL_TRAINING_REQUIRED_FOR_CURRENT_CANDIDATE`); remaining runtime blocker is shared-host qualification, not model quality.
9. **Idle-host qualification đã đạt chưa?**  
   **Chưa (`idle_host_qualified = False`).** `max_background_cpu_pct = 67.68%` (`mean = 27.73%`), `max_total_cpu_load_pct = 66.0%`, `min_free_ram_gb = 3.816`, and `ss1_llama_server_detected = True` (active from `post_bundles` through `post_probes`).
10. **First-plan và complete-bundle latency thay đổi thế nào?**  
    On `ad_fresh_representative`, `Arm_C` achieves `mp_1` fp `p95_ratio = 0.7678` (`[0.6262, 0.9147]`), `mp_3` full `0.8559` (`[0.6988, 1.0397]`), bundle e2e `p50_ratio = 0.9868`, `p95_ratio = 0.8230` (`[0.7271, 0.9691]`); on `Prospective_75` bundle e2e `p95_ratio = 0.9002` (`[0.7936, 1.0837]`). On 20 product text-origin cases, route median wall sum is `2815.97 ms` (`ms_v1_scoped`, `p95 = 233.531 ms`) vs `2874.45 ms` (`v5_shipped`, `p95 = 238.148 ms`).
11. **Runtime non-inferiority đã đạt theo confidence bounds chưa?**  
    **Chưa (`RUNTIME_NON_INFERIORITY_INCONCLUSIVE`).** `Arm_C` clears all representative `<= 1.05` CI95 bounds and all point ratios, but critical-cohort CI95 upper bounds exceed `1.10` under `llama-server` contention on `Prospective_75 mp_3` (`1.3199`), `ms_final_eval mp_3` (`1.2253`), and `Multi_goal_cohort mp_3` (`1.1873`), and `idle_host_qualified = False`.
12. **Product payload có đầy đủ semantics không?**  
    **Có.** `26/26` `SCENE3D_OK`, `211/211` historical Scene3D plans L1/L2/L4/L6, `H2_CONE_APEX_IRR_CHORD` `non_visual` exact witness (`[]` vertices), `20/20` text-origin `EQUIVALENT`. Top-level wrapper `scene3d` (`19.2%`–`21.07%` of bytes) remains required until coordinated frontend contract bump (`SimulationWorkspace.tsx:420,4500`). Option D helper `compile_single_verified_plan_payload` is internally ready.
13. **Actual runtime opt-in wiring đã được kiểm chứng chưa?**  
    **Có.** Verified through `policy_guide_from_env`, `plan_for_advisor_mode`, `adapter4_route.run_typed_fact_next_v2_route`, `WorkerPool` inline/process parity (`16/16`), `test_model2_runtime_qualification.py` (`8/8`), subprocess probes (`100` cases, `0.0 MB` RSS growth), and full AGV.
14. **Fallback và rollback có hoạt động không?**  
    **Có.** All 14+ fault modes fail closed to deterministic `M0` with exact `fallback_classification` telemetry (`ARTIFACT_FALLBACK`, `FULL_REQUEST_M0_FALLBACK`, `PER_STATE_M0_FALLBACK`, `POLICY_DISABLED`). Instant rollback works via unsetting `AXO_MODEL2_POLICY_PROFILE` or setting `AXO_MODEL2_ADVISOR_MODE=off`.
15. **Model 1 và Model 2 có tương thích trên shared contracts không?**  
    **Có.** `0` overlapping `backend/app/` files (`SS1_WT` vs `SS2_WT`), identical `dynamic_construction_surface` lock hash (`98aef82d…`), `10/10` solvable served `EQUIVALENT`, `2/2` refusals untouched, `authority` answers invariant across all 7 profile/fault configurations, `H1/H2/H3 8/8` preserved.
16. **Còn dependency nào cần SS1 xử lý?**  
    1) Joint `backend/cache_identity.lock.json` re-lock at merge (`SS1_WT` changed `model1_semantic_fingerprint` & `hybrid_route_surface`); 2) Shared `registry.py` coordination for the 4 new Dynamic Construction operators; 3) Quiescent host/Linux confirmation window if promoting opt-in -> default; 4) Frontend contract bump for any `top-level scene3d` / Option D change.
17. **Có đủ điều kiện đề xuất thay Adaptive V5 mặc định không?**  
    **Không (`CURRENT_ADAPTIVE_V5_REMAINS_PREFERRED`).** `v5_shipped` remains default until idle-host M4 CI confirmation passes and SS1–SS2 contracts are re-locked.
18. **Có đủ điều kiện chuyển sang coordinated integration không?**  
    **Có, theo hình thức tích hợp kiểm soát (`COORDINATED_INTEGRATION_READY` + `SHARED_CONTRACT_COORDINATION_REQUIRED`)**: SS2 changes sit cleanly within SS2 ownership (`policy.py` opt-in wiring preserving default V5), `CACHE_VERSION=166` and `freeze_verify_historical` pass, AGV passes `100%` (`0` failed across all suites), and exact compatibility + rollback contracts are verified.
