# Final Master Report — Stage-B Search Budget & Runtime Closure (SBRC, Session 2)

- **Campaign / Run ID:** `stage-b-search-budget-runtime-closure` (`feat/geometry-model2-development`)
- **Predecessor Handoff:** `construction-intelligence-consolidation-educational-simulation-qualification` (`75c119da8ce0715f7ed32ec55688a88c76203af7`, verified subject `eff8ca2ce`)
- **Locked Candidate Source Commit:** `b2210c08eaa5d58a257535f86e02286a14ed2b66` (unchanged under `backend/app` through lock, fresh corpus build, single-shot qualification, runtime qualification, and full regression)
- **Stop State:** `SESSION2_STAGE_B_SEARCH_BUDGET_AND_RUNTIME_CLOSURE_REVIEW`
- **External / Integrated Boundary Flags (strictly truthful):** `INTEGRATED_SYSTEM_QUALIFIED = false` · `INTEGRATED_STUDENT_HTTP_OUTPUT_VERIFIED = false` · `PRODUCTION_DEPLOYMENT_VERIFIED = "NO"` · `INDEPENDENT_H1_VALIDATION = "NOT_MEASURED"` · `EXTERNAL_PEDAGOGICAL_VALIDATION = "NOT_MEASURED"` · `ALLOW_LIVE_AI = "0"` (0 LLM calls).

---

## 1. Executive Summary & Selected Configuration

The CICESQ release candidate (`optimized-s2-deep-prereq-certified` + `unified_rel98_consolidated`, frozen 98D linear Rel98 SHA `efc30dde0009fd618a536361a2aa4e28602f3fa5d58461e28a0a2338fdf92580`) improved plan yield (`309` vs `277` plan slots on dev-185) but suffered a `mp=3` latency regression on Docker Linux 4c/4g (`p95_ratio = 1.1075`, `CI95 [0.8257, 1.7879]`, driven by fruitless post-Plan-1 expansion up to global caps on `P75_47_mg_rtri`, `P75_46_mg_cuboid`, and the 13-case hard continuation cohort).

SBRC diagnosed the Stage-B bottleneck (Cycle 0), evaluated 7 controller/Model-2 coordination designs + 3 window sizes on dev/historical pools (Cycles 1–2), locked the selected opt-in engine **`optimized-s2-deep-prereq-certified-stage-b-progress`** (`stage_b_progress_window = 128`, frozen Rel98 weights untouched, `por_enabled = false`, `reuse_verified_proof_fragments = false`), and executed locked fresh qualification (37 scored + 1 excluded exposure probe), matched 5-round Windows + Linux 4c/4g runtime qualification, 393-case historical correctness/preservation pass, and the full 13,995-test geometry regression sweep.

- **Exactness & Strategy Preservation (PASS):** Zero wrong-served answers, zero invalid witnesses, 100% uncached L0–L4 independent replay across fresh (`55/55`) and historical pools (`309/309` dev-185, `236/236` Holdout-150, `86/86` Fresh-64), zero student-facing leaks (`374/374` valid offline projections + `22/22` E2E bundles), 100% Stage-A identity (`0` mismatches across all `430` cases), `0` plan or `canonical_method_signature_v2` losses, and `P75_70` preserved (`3` plans spanning `2` distinct theorem families).
- **Stage-B Efficiency Gain (PASS):** Hard-cohort post-Plan-1 expansions dropped `2842 -> 1763` (`-37.97%`) per round in every Windows and Linux runtime round (`3022 -> 1933`, `-36.04%` on Fresh-37).
- **Runtime Outcome (Split — Honest Protocol Reporting):**
  - **Windows (`PASS` — `WINDOWS_RUNTIME_NON_INFERIORITY_VERIFIED`):** Qualifying idle host (`bg_cpu = 7.626% <= 15%`), `mp=1` CI `[0.6535, 0.9851] <= 1.05`, `mp=3` CI `[0.4740, 0.9497] <= 1.05`, `hard` cohort CI `[0.5054, 0.9098] <= 1.10`.
  - **Linux 4c/4g (`mp=3` PASS, `mp=1` missed CI upper by `+0.0072` -> `Gate 8 = FAIL`):** At `mp=3`, `p95_ratio = 0.6601` CI `[0.4804, 0.9478] <= 1.05` (down from frozen RC `1.0267 [0.6131, 1.3572]`) and hard cohort CI `[0.5114, 0.9294] <= 1.10`. At `mp=1`, `p95_ratio = 0.8831` CI `[0.6990, 1.0572]` exceeded `1.05` due to deterministic Python Gen-2 GC pauses absorbed on identical expansion counts immediately following `matched_m0_stage_b`. Under the strict single-run protocol (no adaptive re-runs), **Gate 8 is reported `FAIL`**, withholding `LINUX_4C4G_QUALIFIED`, `STAGE_B_LATENCY_REGRESSION_CLOSED`, `SS2_STANDALONE_RUNTIME_QUALIFIED`, and `SS2_READY_FOR_OWNER_AUTHORIZED_COORDINATED_INTEGRATION`.

---

## 2. Reconciliations, Amendments & Open Exposures

1. **CICESQ Evidence Reconciliation (Append-Only Correction Layer):**
   Committed [CICESQ_EVIDENCE_RECONCILIATION.json](CICESQ_EVIDENCE_RECONCILIATION.json) verifies that CICESQ's `raw/fresh_per_case_results.json` yields first-plan W/T/L **`15 / 37 / 0`**, clustered ratio **`0.7701` (`CI95 [0.6712, 0.8861]`, 52 common-solved positives, 20 clusters)**, and total-expansion W/T/L **`4 / 48 / 0`** (ratio `0.9345`, `CI95 [0.8523, 1.0000]`). The CICESQ `FINAL_MASTER_REPORT` had quoted an earlier pre-harness-fix figure (`15/35/0`, `0.7665`, 50 cases); the committed JSON is authoritative, CICESQ evidence bytes remain untouched, and Fresh-64 is strictly classified as historical regression/diagnostic only.
2. **Protocol Deviation #1 — Arm B Reclassification ([preregistered/SBRC_PROTOCOL_AMENDMENT_1.json](preregistered/SBRC_PROTOCOL_AMENDMENT_1.json)):**
   Registered before candidate lock/fresh evaluation. Arm B (`stage_b_max_expansions = 128`) had lower total expansions than C (`1657` vs `1763` on hard cohort) only by luck on `P75_70_m0_regtri_vol`, whose Plan 3 arrived at Stage-B expansion `127` of `128` (`1`-expansion margin before cutoff). Arm B was reclassified as an ablation control, and progress-aware `C_progress_w128` (window re-anchored at every plan milestone, `18`-expansion safety margin on the max observed gap `110`) was selected.
3. **Protocol Deviation #2 & Exposure `EXPOSURE-SBRC-1` ([preregistered/SBRC_PROTOCOL_AMENDMENT_2.json](preregistered/SBRC_PROTOCOL_AMENDMENT_2.json)):**
   Registered during attempt 1 of fresh evaluation when the **first** arm (`v5_shipped`, before candidate/RC metrics existed) raised `GeometryError: MEASURE_UNDEFINED` on `SB_F6_SKEW_2` because its corpus-authored `distance_skew_lines` operands `P-Q'` and `S-R'` were actually parallel in the box. `SB_F6_SKEW_2` was excluded from scored metrics (corpus bytes untouched) and isolated into an all-arm exposure probe confirming all 4 arms raise the same pre-existing `GeometryError MEASURE_UNDEFINED` instead of failing closed (`EXPOSURE-SBRC-1`, left unpatched to preserve locked source integrity). Scored fresh qualification therefore evaluates `37` cases (`31` positives, `6` negatives).
4. **Parallel SS1 Advance & Clean-Room Archive Receipt (`H1`):**
   At 13:13:21 +0700, sibling SS1 worktree (`model1-development-optimization`) independently committed Phase 7 (`a4bacf65fdb796bd93fd3f159d543453e464d0e0`), pinning SS2 commit `b289d6b10c459491b332ab55a03c7bbd1378121a`. `MAIN` remained unchanged at `8ce1866a18532869c4fb8717c0bb339b7fe0a601`, and SBRC modified zero files outside SS2 scope (`gate_11 = PASS`). Clean-room archive verification executed against clean commit `H1` (`2a7da0a0097eaa980dd159012a83cf98e5527636`, `65` archive entries / `47` run-dir entries, `archive_sha256sums_sha256 = 09374b76e1b9cc68ffd817221d80fd66c7cee964558e4da1129fd1a113f7b83d`) passed **12 / 12** checks ([ARCHIVE_CLEAN_ROOM_RECEIPT.json](ARCHIVE_CLEAN_ROOM_RECEIPT.json), `replayed_plans = 35`, `student_bundles = 22`), resolving Gate 10 to **`PASS`** and setting `stage_b_candidate_adopted_as_stable_baseline = true` and `SS2_STABLE_DEVELOPMENT_BASELINE_READY = true`.

---

## 3. Answers to All 34 Final Acceptance Questions (§12)

### Root Cause (Q1–Q4)

- **Q1. Vì sao CICESQ RC chậm hơn trên Linux mp3?**  
  In CICESQ M4/Docker `mp3` (`CICESQ_EVIDENCE_RECONCILIATION.json`), frozen RC had `p95_ratio = 1.1075` and `mean_ratio = 1.2486` (`116.48 ms` vs `93.29 ms` in `v5_shipped`) even though Stage A was faster (`P75_47` Stage A `16` vs `77` expansions). [STAGE_B_ROOT_CAUSE_DIAGNOSIS.json](STAGE_B_ROOT_CAUSE_DIAGNOSIS.json) shows that on dev-185 `mp3` (Windows single-pass), Stage B consumed **`82.89%`** of frozen RC search time (`9295.472 ms` of `11214.570 ms`; `4342` post-Plan-1 expansions; `13` cases exhausted a global cap after Plan 1, `10` with zero extra plans), whereas `v5_shipped` usually terminated early after Plan 1 via `SWITCH_TO_M0_AFTER_FIRST_PLAN` + shallow frontier exhaustion.

- **Q2. `P75_46` và `P75_47` tiêu tốn bao nhiêu tài nguyên sau Plan 1?**  
  - **`P75_46_mg_cuboid` (Cycle 0 deep-dive):** Stage A finished in `5` expansions (`25.646 ms`); frozen RC then spent **`245`** Stage-B expansions (`400` cand ops, `96` Stage-B policy calls, `580.530 ms` post-P1, total median `692.567 ms` vs v5 `381.498 ms`), reaching `32` goal states whose footprints all duplicated Plan 1 (`duplicate_plan_verifications_skipped = 32`, `0` new plans) until `GLOBAL_EXPANSION_BUDGET_EXHAUSTED`. On Linux `mp=3` (`MATCHED_WINDOWS_LINUX_RUNTIME_QUALIFICATION.json`), frozen RC averaged `483.745 ms` (`+183.085 ms` excess over v5 `300.659 ms`).  
  - **`P75_47_mg_rtri` (Cycle 0 deep-dive):** Stage A took `16` expansions (`81.686 ms` vs v5 `77` / `155.494 ms`), then frozen RC spent **`234`** Stage-B expansions (`335` cand ops, `61` Stage-B policy calls, `1021.584 ms` post-P1, `0` goal states reached, median `759.199 ms` vs v5 `198.044 ms`) until `GLOBAL_EXPANSION_BUDGET_EXHAUSTED`. On Linux `mp=3`, frozen RC averaged `445.449 ms` (`+332.377 ms` excess over v5 `113.071 ms`).

- **Q3. Regression đến từ Deep Planner, learned guidance hay verification?**  
  All three interact, with **search-budget policy (Deep Planner running fruitless Stage B to global caps) as primary contributor** and **learned Stage-B scoring overhead on multi-goal as secondary**, while **verification is NOT the driver for frozen RC**:  
  1. Same-frontier continuation (`raw/cycle0_focus_case_deep_dive.json`) proves `P75_46` (`245` B-expansions) and `P75_47` (`234` B-expansions) exhaust the global `250`-state cap under BOTH M0 and Rel98 (`582.229 -> 714.208 ms` on `P75_46` with Rel98 paying `110.522 ms` policy scoring overhead because `goal_scoped_first_plan_only` does not stop guidance after Plan 1 for multi-goal problems).  
  2. Exact verification time (`exact_verify_ms`) in frozen RC Stage B was `0.0 ms` on both `P75_46` and `P75_47` thanks to `skip_duplicate_plan_verification` (whereas `v5_shipped` paid `39.041 ms` exact verification on `P75_46`).  
  3. On `REL_ORTHOCENTER_DESC`, all engines take the exact same `121` Stage-B expansions (`GLOBAL_OPERATOR_BUDGET_EXHAUSTED`), proving that outlier comes from per-expansion deep candidate-generation cost rather than Stage-B stopping.

- **Q4. Có tái lập được nguyên nhân trên matched workload không?**  
  **Yes.** [MATCHED_WINDOWS_LINUX_RUNTIME_QUALIFICATION.json](MATCHED_WINDOWS_LINUX_RUNTIME_QUALIFICATION.json) reproduced the frozen RC regression directly on the same 5-round interleaved Linux 4c/4g 185 workload (`frozen_cicesq_rc` `mp=3` `p95_ratio = 1.0267` `CI95 [0.6131, 1.3572]`, `P75_46` excess `+183.085 ms`, `P75_47` excess `+332.377 ms`) and verified that bounding Stage B with `W = 128` cuts post-Plan-1 expansions in `5/5` rounds on both Linux and Windows.

### M0 & Model 2 (Q5–Q10)

- **Q5. Stage-B controller mới hoạt động thế nào?**  
  Implemented in `backend/app/simulation/construction/planner.py` (`SearchBudget` + `plan()` loop) and registered as opt-in engine `optimized-s2-deep-prereq-certified-stage-b-progress` in `policy.py`. While no verified plan exists (Stage A), the check is inactive. Once Plan 1 is verified (`collected_solutions and p1_snap is not None`), if `stage_b_progress_window = W` (`128`) is set, the planner counts `expanded_states - last_plan_exp`, where `last_plan_exp` updates whenever a new verified plan is collected (`plan_milestones[-1]["expanded_states"]`). Reaching `W` expansions without a new plan breaks cleanly with `stop_reason = "CONTINUATION_PROGRESS_LIMIT"`, returning all verified plans already collected (`BEST_FOUND_UNDER_DEFINED_BUDGET`). Verified by 13 tests in `backend/tests/geometry/test_sbrc_stage_b_controller.py`.

- **Q6. Global budget và continuation budget được quản lý ra sao?**  
  Global checks (`REQUEST_TIMEOUT`, `RESOURCE_GUARD`, `GLOBAL_EXPANSION_BUDGET_EXHAUSTED`, `GLOBAL_OPERATOR_BUDGET_EXHAUSTED`) execute **before** the Stage-B check inside every expansion iteration (`planner.py`). Continuation bounds never grant extra budget above `250 / 600 / 2500.0`, never alter `max_plans`, and never fabricate an impossibility status.

- **Q7. Có cần learned guidance sau Plan 1 không?**  
  **Yes, keeping frozen Rel98 Stage-B guidance is beneficial** ([MODEL2_STAGE_B_COORDINATION_ABLATION.json](MODEL2_STAGE_B_COORDINATION_ABLATION.json)): disabling learned guidance after Plan 1 (`E_progress_w128_rel98_stage_a_only`) lost `3` plan/method slots on dev-185 and increased Holdout-150 Stage-B expansions from `805` to `1136` (`4291.7 -> 5051.8 ms`); removing Model 2 altogether (`G_matched_m0_progress_w128`) lost `5` dev-185 slots and `14` Holdout-150 / `3` Fresh-64 method-signature diffs. Conversely, the candidate (`0` losses everywhere) preserves all learned multi-method discovery while bounding fruitless runs.

- **Q8. Rel98 Stage A có được bảo toàn không?**  
  **Yes, 100%.** Stage-A trajectories (both `first_plan_expanded_states` and Plan-1 proof footprint / `canonical_method_signature_v2`) match the frozen CICESQ RC on **`430 / 430`** evaluated cases (`185` dev + `150` Holdout-150 + `58` Fresh-64 + `37` Fresh-37 = `0` mismatches, [CONSTRUCTION_STRATEGY_PRESERVATION_REPORT.json](CONSTRUCTION_STRATEGY_PRESERVATION_REPORT.json), [FRESH_CONTINUATION_QUALIFICATION.json](FRESH_CONTINUATION_QUALIFICATION.json)). Total positive Stage-A expansions on Fresh-37 are `135` (RC) = `135` (candidate) vs `721` (matched M0) and `325` (`v5_shipped`).

- **Q9. Có frontier-ordering regression không?**  
  **None.** The Stage-B controller does not alter scoring weights, priority keys, candidate generation, or operator pruning. Identical cases before the `W = 128` cutoff follow the exact same frontier trajectory as frozen RC (`0` Stage-A diffs, `0` loss across all 4 pools).

- **Q10. Có policy fallback regression không?**  
  **None.** All `9` Model 2 fallback fault scenarios (`test_cicesq_consolidation_and_capability.py`) and clean-room missing-artifact `ARTIFACT_FALLBACK` recover to valid `GOAL_VERIFIED` M0 execution; `POLICY_TIMEOUT` on the `50 ms` `PolicyGuide.max_call_ms` guard fails closed cleanly (`1` on Fresh RC, `0` on Fresh candidate, `1` of `925` Linux `mp=3` candidate calls).

### Construction Quality & Educational Safety (Q11–Q16)

- **Q11. Có mất verified plans không?**  
  **0 losses across all 430 cases:** `309/309` dev-185, `236/236` Holdout-150, `86/86` Fresh-64 ([raw/historical_correctness_pass.json](raw/historical_correctness_pass.json)), and `55/55` Fresh-37 ([FRESH_CONTINUATION_QUALIFICATION.json](FRESH_CONTINUATION_QUALIFICATION.json)). Wait: in Fresh-37, `stage_b_candidate` returned `55/55` plans vs frozen RC `55/55` (`v5_shipped` only returned `43`).

- **Q12. Có mất meaningful construction strategies không?**  
  **0 losses (`canonical_method_signature_v2` subset check passes on 430/430 cases)** and `0` duplicate-footprint plans ([CONSTRUCTION_STRATEGY_PRESERVATION_REPORT.json](CONSTRUCTION_STRATEGY_PRESERVATION_REPORT.json); Fresh-37 `distinct_methods_v2_sum = 51` vs RC `51` vs `v5` `43`).

- **Q13. `P75_70` còn giữ các phương án dựng hữu ích không?**  
  **Yes.** `P75_70_m0_regtri_vol` returns **`3` verified plans spanning `2` distinct theorem families** (`direct_projection_or_formula` and `two_intersecting_lines_perp_plane`), identical to frozen RC (`reproduce_sbrc.py` + `historical_correctness_pass.json`). Note `SBRC_PROTOCOL_AMENDMENT_1` rejected fixed cap `B=128` precisely because `P75_70` Plan 3 sits at Stage-B expansion `127`.

- **Q14. Stage-B stopping có từ chối nhầm valid cases không?**  
  **0 false refusals.** Because Stage B triggers only after Plan 1 is already verified and keeps all collected plans, positive solve rates are `31/31` (Fresh-37), `171/171` verified (dev-185), `120/120` (Holdout-150), and `52/52` (Fresh-64), with `6/6` Fresh negatives refused (`3` certified depth-0 + `3` public C1–C3 bridge/Route D).

- **Q15. Construction dependencies và Scene3D có được bảo toàn không?**  
  **100% preserved.** Uncached L0–L4 independent replay passed on `686 / 686` plans across Fresh-37 (`55/55`), dev-185 (`309/309`), Holdout-150 (`236/236`), and Fresh-64 (`86/86`), plus `35/35` Docker Linux E2E plans and `35/35` Windows E2E plans, with **`0` step-continuity violations**, **`0` missing dependencies**, and **`0` fake auxiliaries on scalar formulas** ([EDUCATIONAL_SIMULATION_AND_OUTPUT_POLICY_REGRESSION.json](EDUCATIONAL_SIMULATION_AND_OUTPUT_POLICY_REGRESSION.json)).

- **Q16. Có rò rỉ đáp án hoặc lời giải không?**  
  **0 leaks offline** (`374/374` offline bundles + `334/334` learner-text steps verified cleanly under `student-construction-bundle/1`; internal exact witnesses separated into `traces/fresh_internal_exact_traces.json`). Live HTTP serialization remains **unverified in SS2** (`HTTP_STUDENT_ANSWER_DISCLOSURE_RELEASE_BLOCKER` open).

### Runtime & Resources (Q17–Q26)

- **Q17. `P75_46` cải thiện bao nhiêu?**  
  At `mp=3` (`MATCHED_WINDOWS_LINUX_RUNTIME_QUALIFICATION.json`):
  - **Linux 4c/4g:** mean latency dropped `483.745 ms -> 260.929 ms` (`-46.06%`, below `v5_shipped` `300.659 ms`), giving excess reduction **`1.217` (`121.70%` >= `50%` target)** with post-P1 expansions cut `245 -> 128`.
  - **Windows:** mean dropped `464.975 ms -> 243.360 ms` (`-47.66%`, below `v5` `296.922 ms`), excess reduction **`1.3187` (`131.87%`)**.

- **Q18. `P75_47` cải thiện bao nhiêu?**  
  At `mp=3`:
  - **Linux 4c/4g:** mean dropped `445.449 ms -> 287.580 ms` (`-35.44%`; vs `v5` `113.071 ms`), post-P1 expansions cut `234 -> 128`, excess reduction **`0.475` (`47.50%`, just shy of `0.50` target)** because the `W = 128` progress window must remain above `110` to protect `P75_70`.
  - **Windows:** mean dropped `422.023 ms -> 268.292 ms` (`-36.43%`; vs `v5` `106.963 ms`), excess reduction **`0.4879` (`48.79%`)**.

- **Q19. Hard continuation cohort cải thiện bao nhiêu?**  
  Across all `13` hard continuation cases (`5` rounds × `13` = `65` clusters-samples per arm at `mp=3`):
  - **Expansions:** post-P1 expansions reduced **`2842 -> 1763` (`-37.97%`)** identically in every round (`5/5`) on both Linux and Windows.
  - **Linux 4c/4g latency:** candidate vs `v5_shipped` `p95_ratio = 0.8549`, **`CI95 [0.5114, 0.9294] <= 1.10`** (mean `237.657 ms` vs frozen RC `358.924 ms`, `-33.79%`, RC-relative `p95_ratio = 0.8888`).
  - **Windows latency:** candidate vs `v5` `p95_ratio = 0.8397`, **`CI95 [0.5054, 0.9098] <= 1.10`** (mean `221.015 ms` vs RC `334.387 ms`, `-33.90%`).

- **Q20. First-plan latency có suy giảm không?**  
  **No meaningful degradation.** `first_plan_latency_vs_frozen_rc` at `mp=3` shows `mean_ratio = 1.0138` (`CI95 [0.9780, 1.0519]`) on Linux 4c/4g and `1.0019` (`CI95 [0.9755, 1.0321]`) on Windows (`1.0034 [0.9857, 1.0236]` on Win `mp=1`; `1.0564 [1.0314, 1.0858]` on Linux `mp=1` reflecting the same 4 Gen-2 GC spikes noted in Q23).

- **Q21. Complete-bundle p95 thay đổi thế nào?**  
  On E2E-24 complete student bundles (search + `compile_multiplan_scene3d_bundle` + `project_student_facing_construction_bundle`, `5` rounds):
  - **Linux `mp=3`:** `p95_ms = 226.419 ms` (`mean = 37.736 ms`) vs frozen RC `226.732 ms` (`mean = 44.676 ms`; mean `-15.53%`, ratio `0.8447`) vs `v5_shipped` `215.333 ms` (`mean = 37.428 ms`, serving `35` vs `32` plan slots).
  - **Windows `mp=3`:** `p95_ms = 200.472 ms` (`mean = 32.759 ms`) vs frozen RC `231.313 ms` (`mean = 38.326 ms`; p95 ratio `0.8667`) vs `v5` `197.577 ms` (`mean = 35.194 ms`; `p95_ratio = 1.0147`, `CI95 [0.6646, 1.0203]`).

- **Q22. Windows runtime qualification đã đạt chưa?**  
  **Yes — `WINDOWS_RUNTIME_NON_INFERIORITY_VERIFIED` (`Gate 7 = PASS`).** Idle host satisfied in Window 1 (`mean_background_cpu_pct = 7.626% <= 15.0%`); `mp=1` `p95` vs `v5` `0.8116` `CI95 [0.6535, 0.9851] <= 1.05`; `mp=3` `p95` vs `v5` `0.6202` `CI95 [0.4740, 0.9497] <= 1.05`; hard cohort `0.8397 [0.5054, 0.9098] <= 1.10`.

- **Q23. Linux mp1/mp3 đã đạt chưa?**  
  **Split (`Gate 8 = FAIL` -> `LINUX_4C4G_QUALIFIED` withheld):**
  - **`mp=3` PASSED:** all 185 `p95_ratio = 0.6601`, **`CI95 [0.4804, 0.9478] <= 1.05`**; hard cohort `p95_ratio = 0.8549`, **`CI95 [0.5114, 0.9294] <= 1.10`**.
  - **`mp=1` FAILED threshold by `+0.0072`:** `p95_ratio = 0.8831`, **`CI95 [0.6990, 1.0572] > 1.05`**. Every case had identical `expanded` and `cpu` counts to frozen RC; 4 isolated Gen-2 GC spikes (`P75_14` r0, `P75_08` r1, `P75_20` r2 `79.5 vs 12.8 ms`, `P75_04` r3) landed on `stage_b_candidate` in rounds where it executed immediately after `matched_m0_stage_b` (which expands 5x more Stage-A states). Per strict single-run protocol, Linux qualification is NOT re-run or adjusted.

- **Q24. CPU, memory và throughput thay đổi thế nào?**  
  - **CPU (`mp=3`, 925 requests):** Linux search CPU dropped `41,245.6 ms` (RC) -> **`33,844.9 ms`** (`-17.94%`, vs `v5` `44,231.0 ms`); Windows dropped `38,156.2 ms` -> **`30,968.8 ms`** (`-18.84%`, vs `v5` `41,218.8 ms`).
  - **Memory:** Linux peak RSS `89.711 MiB` (max worker `79.141 MiB`, container `cgroup_memory_peak_mib = 353.895 MiB` / `4096 MiB`); Windows peak RSS `91.699 MiB` (max worker `79.301 MiB`). Cold import `1366.7 ms` (Linux) / `1024.2 ms` (Win); guide+artifact load `68.1 ms` (Linux) / `3.7 ms` (Win).
  - **Process-Pool Throughput (Linux 4c/4g, `multiprocessing.Pool(spawn)`):** At 4 workers mixed `mp=3`, candidate reached **`33.716 req/s`** vs RC `22.788 req/s` (`+47.95%`); hard `mp=3` reached **`14.593 req/s`** vs RC `9.466 req/s` (`+54.16%`); simple `mp=1` reached `551.523 req/s` (Linux) / `705.676 req/s` (Win). Zero leaked workers, zero cross-request contamination (`0/68`).

- **Q25. Còn runtime regression nào?**  
  **Yes (`RUNTIME_LATENCY_REGRESSION_REMAINS`):** (a) Linux `mp=1` CI upper `1.0572` (GC-pause artifact, `+0.0072` over `1.05`); (b) remaining `mp=3` per-case deltas `> 1.25x & > 20 ms` vs `v5` on Linux (`SYNC_H01` `438.49 vs 258.47 ms` for 2 vs 1 plans; `P75_47_mg_rtri` `287.58 vs 113.07 ms` from `128` Stage-B expansions; `S2_32` `85.48 vs 54.66 ms`; `P75_61` `49.37 vs 20.09 ms` for 3 vs 1 plans; `P75_65` `63.24 vs 42.44 ms`); (c) per-expansion deep candidate-generation cost on `REL_ORTHOCENTER_DESC` (Linux `220.75 vs 187.96 ms`, identical operator-cap Stage B).

- **Q26. Historical M4 và current-candidate qualification đã được phân biệt đúng chưa?**  
  **Yes.** `MATCHED_WINDOWS_LINUX_RUNTIME_QUALIFICATION.json` reports CICESQ's historical M4 / Docker receipt unchanged under `historical_cicesq_m4_reported_unchanged` (`win32 = RUNTIME_NON_INFERIORITY_INCONCLUSIVE`, `docker = RUNTIME_LATENCY_REGRESSION`) and never retroactively re-marks historical CICESQ decisions.

### Final Readiness (Q27–Q34)

- **Q27. Candidate nào nên được bàn giao?**  
  The locked standalone SBRC candidate **`optimized-s2-deep-prereq-certified-stage-b-progress`** + **`unified_rel98_consolidated`** (`stage_b_candidate_adopted_as_stable_baseline = true`, [SS2_STABLE_CANDIDATE_MANIFEST.json](SS2_STABLE_CANDIDATE_MANIFEST.json), computed dynamically by `sbrc_acceptance_gates.py`), kept opt-in while product defaults remain `optimized` + `v5_shipped`.

- **Q28. Có cần thay trọng số Model 2 không?**  
  **No (`NO_ADDITIONAL_TRAINING_REQUIRED`).** Rel98 (`efc30dde...`) stayed byte-identical, passed all 98D `construction-policy-features/5` compatibility checks with zero silent padding, improved Stage A cleanly, and coordinated with Stage-B bounding with zero method losses.

- **Q29. Full development regression có còn failure nào không?**  
  **0 failures, 0 errors.** [AUTOMATED_GEOMETRY_AND_FULL_REGRESSION_VALIDATION.json](AUTOMATED_GEOMETRY_AND_FULL_REGRESSION_VALIDATION.json): **`13995 passed, 6 skipped, 14 deselected, 13 xfailed`** in `1816.19s` using strictly the 11 Candidate-166 deselections (up `+35` new SBRC tests vs CICESQ's `13960`), plus `99/99` targeted suites (`26.8s`) and `CACHE_VERSION=166` verification (`2.96s`).

- **Q30. Historical Candidate 166 còn nguyên vẹn không?**  
  **Yes (`11 / 11` `all_passed = True`, `178.74s` + `lock_cache_identity.py --verify` PASS).** Commit `309657d2582f461ac9bc338ef44738702dd2bb8f` freeze checks are 100% intact and unedited.

- **Q31. SS2 đã standalone runtime-qualified chưa?**  
  **No (`SS2_STANDALONE_RUNTIME_QUALIFIED = false`).** Windows idle-host runtime qualified (`PASS`), and Linux `mp=3` + hard cohort + resource safety passed (`PASS`), but Linux `mp=1` missed `1.05` (`1.0572`) on deterministic GC variance and is **not** re-run under single-run protocol rules.

- **Q32. Những blocker nào còn thuộc coordinated integration?**  
  1. `HTTP_STUDENT_ANSWER_DISCLOSURE_RELEASE_BLOCKER` (shared API + frontend HTTP projection & multi-plan parity UI migration + wire tests).  
  2. `SHARED_CONTRACT_C1_C5_COORDINATION_REQUIRED` (shared schema + Source Gate coordination across C1–C5, synced with SS1 Phase 7 `a4bacf65f`, prioritizing C3/C5 before C1/C2/C4 plus raw-text probes `V(W.EFG)`/`FH_56`/`P6_INLINE_SECTION`/`SYNC_H04`).  
  3. Open runtime/robustness items: Linux `mp=1` `1.0572` standalone runtime blocker (`RUNTIME_NON_INFERIORITY_INCONCLUSIVE`), `PolicyGuide.max_call_ms=50` wall-clock timeout nondeterminism, pre-existing `EXPOSURE-SBRC-1` (`distance_skew_lines` parallel operands raising `MEASURE_UNDEFINED`), and external/integrated validation (`H-1`, pedagogical validation, Full T3).

- **Q33. HTTP student-answer disclosure đã được bàn giao đầy đủ chưa?**  
  **Yes — specification and fixtures handed off completely, live HTTP enforcement still pending in integration.** See [SS2_COORDINATED_INTEGRATION_HANDOFF.md](SS2_COORDINATED_INTEGRATION_HANDOFF.md) §2 and the verified offline projection contract `student-construction-bundle/1` (`374/374` offline bundles, `0` leaks).

- **Q34. SS2 có đủ điều kiện chuyển sang integration không?**  
  - **As SS2 stable development baseline / handoff specification:** **Yes (`SS2_STABLE_DEVELOPMENT_BASELINE_READY = true`, `SS2_INTEGRATION_HANDOFF_READY` emitted; Gates 1–7, 9, 10, 11 = `PASS`).**  
  - **For Owner-authorized production/integrated merge (`SS2_READY_FOR_OWNER_AUTHORIZED_COORDINATED_INTEGRATION`):** **Not yet (`false`)** — blocked on Gate 8 Linux `mp=1` (`1.0572 > 1.05`), plus shared blockers `HTTP_STUDENT_ANSWER_DISCLOSURE_RELEASE_BLOCKER`, `SHARED_CONTRACT_C1_C5_COORDINATION_REQUIRED`, and unmeasured `H-1` / `Full T3`. Recommend Owner/SS1/Shared-Core integration window proceed with shared HTTP projection + C3/C5 contracts while keeping `optimized` + `v5_shipped` as product default until either Linux `mp=1` variance / GC isolation or coordinated integrated benchmark resolves Gate 8.

---

## 4. Gates 1–11 & §13 Verdicts Summary

Source: [FINAL_QUALIFICATION_AND_HANDOFF_DECISION.json](FINAL_QUALIFICATION_AND_HANDOFF_DECISION.json) (computed by [tools/sbrc_acceptance_gates.py](tools/sbrc_acceptance_gates.py), zero hard-coded PASS, verified by 22 negative fault-injection tests).

| Gate | Description | Status | Key Observed Evidence |
|---|---|---|---|
| Gate 1 | Mathematical correctness | **PASS** | `0` wrong-served, `0` invalid witness, `686/686` L0–L4 uncached replay |
| Gate 2 | Stage-A preservation | **PASS** | `0` Stage-A mismatches across `430` cases; `31/31` Fresh pos, `6/6` Fresh neg |
| Gate 3 | Stage-B improvement | **PASS** | Hard-cohort post-P1 exp `2842 -> 1763` (`5/5` Win + Linux rounds), `0` hacks |
| Gate 4 | Strategy preservation | **PASS** | `0` plan/method losses across `430` cases; `P75_70` `3` plans / `2` families |
| Gate 5 | Educational output safety | **PASS** | `374/374` offline bundles valid, `0` leaks, `0` continuity/dep/fake-aux issues |
| Gate 6 | Model 2 integrity | **PASS** | Frozen Rel98 SHA matched, 98D v5 compatible, `9` fault fallbacks passed |
| Gate 7 | Windows runtime | **PASS** | Idle host `7.626%`, `mp=1` `[0.6535, 0.9851]`, `mp=3` `[0.4740, 0.9497]` |
| Gate 8 | Linux 4c/4g runtime | **FAIL** | `mp=3` `[0.4804, 0.9478]` & hard `[0.5114, 0.9294]` PASS; **`mp=1` `1.0572 > 1.05`** |
| Gate 9 | Resource safety | **PASS** | Peak RSS `89.7 MiB`, cgroup `353.9 MiB`, `0` contamination, clean cancel/workers |
| Gate 10 | Regression & reproducibility | **PASS** | `13995` pass (`0` fail), `11/11` freeze, `166` cache verify, `12/12` clean-room ([ARCHIVE_CLEAN_ROOM_RECEIPT.json](ARCHIVE_CLEAN_ROOM_RECEIPT.json)) |
| Gate 11 | Product & integration boundaries | **PASS** | Defaults untouched, MAIN `8ce1866a1` untouched, SS1 Phase 7 separate, no Cand 167 |

### Emitted §13 Verdicts (`19` active verdicts in `FINAL_QUALIFICATION_AND_HANDOFF_DECISION.json`)

- `CICESQ_EVIDENCE_RECONCILED`
- `STAGE_B_ROOT_CAUSE_VERIFIED`
- `ADAPTIVE_CONTINUATION_SEARCH_GAIN_VERIFIED`
- `STAGE_B_SEARCH_EFFICIENCY_IMPROVED`
- `FIRST_PLAN_CAPABILITY_PRESERVED`
- `FROZEN_REL98_PRESERVED`
- `NO_ADDITIONAL_TRAINING_REQUIRED`
- `MEANINGFUL_CONSTRUCTION_STRATEGIES_PRESERVED`
- `SS2_STUDENT_PROJECTION_VERIFIED`
- `FULL_PLAN_REPLAY_VERIFIED`
- `FULL_DEVELOPMENT_GEOMETRY_REGRESSION_PASS`
- `HISTORICAL_FREEZE_SUBJECTS_VERIFIED`
- `WINDOWS_RUNTIME_NON_INFERIORITY_VERIFIED`
- `RUNTIME_NON_INFERIORITY_INCONCLUSIVE` *(Linux `mp=1` CI upper `1.0572 > 1.05`)*
- `RUNTIME_LATENCY_REGRESSION_REMAINS` *(Linux `mp=1` + non-Stage-B `mp=3` deltas)*
- `HTTP_STUDENT_ANSWER_DISCLOSURE_RELEASE_BLOCKER` *(OPEN, outside SS2)*
- `SHARED_CONTRACT_C1_C5_COORDINATION_REQUIRED` *(OPEN, outside SS2)*
- `SS2_STABLE_DEVELOPMENT_BASELINE_READY`
- `SS2_INTEGRATION_HANDOFF_READY`

Strictly withheld (`NOT` emitted): `LINUX_4C4G_QUALIFIED`, `STAGE_B_LATENCY_REGRESSION_CLOSED`, `SS2_STANDALONE_RUNTIME_QUALIFIED`, `SS2_READY_FOR_OWNER_AUTHORIZED_COORDINATED_INTEGRATION`.
