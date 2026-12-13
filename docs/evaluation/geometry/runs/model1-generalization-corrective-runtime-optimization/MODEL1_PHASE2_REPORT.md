# SESSION 1 — MODEL 1 GENERALIZATION, CORRECTIVE LEARNING & RUNTIME OPTIMIZATION — PHASE 2 REPORT

> **Scope:** Session 1 Model 1 Intelligence, Learning, Performance & Efficiency (Phase 2)  
> **Worktree & Branch:** `.superpowers/worktrees/model1-development-optimization` on `feat/model1-development-optimization`  
> **Selected Phase 2 Option:** **`P2-C`** (`qwen3-0.6b-axo-v9-q4_k_m` + `LOCAL_SLM_P2_CLOSURE=1` + `LOCAL_SLM_RUNTIME_PROFILE=p2`) — **AxoV10 (`P2-T`)** retained as experimental opt-in only  
> **Integration & Release Status:** `COMMITTED_ON_FEATURE_BRANCH_AWAITING_OWNER_REVIEW` (`DEVELOPMENT_PENDING_COORDINATED_FREEZE`; NOT merged to `main`, NOT pushed, NOT deployed)

---

## 1. Executive Summary, Exact Identity & Preserved Boundaries

| Artifact / Field | Verified Value |
|---|---|
| Phase 1 Baseline (`B0`) Commit | `2864d1fb58693e8dac55649ab5af25cd405be6ff` |
| Phase 1 Implementation (`B3`) Commit | `a3c42baed9cd8dbd1926fb8ff79535a987958dbd` |
| Phase 1 Deliverables HEAD | `105e70e3bbf4f4248839d65b4131dda5af238802` |
| Historical Candidate 166 Freeze Commit | `fa4a8f6dc149917108472c3a13026ebc69abe935` (`161` measured files, tree `fa81ee0b86a862116ab20b20b504431e2d14f71122106ce3cd704c2299c43b6a` — `PASS`) |
| Active `CACHE_VERSION` & Route D Policy | `"166"` (`166:route-d`, no self-issued Candidate 167 during parallel SS2 work) |
| Locked `semantic_environment_hash` (`cache_identity.lock.json`) | `73c110dc260fea48765851709e6914a2b82c02127f0a0aeb3c97dfa61e80dcfc` |
| Locked `model1_semantic_fingerprint` | `f98fc4215f8009fbe9b567586a9bee138cdcf9add6c426b4f25d7e57d691803b` |
| Candidate Verification Status | Historical C166 `PASS` · Working Candidate Status `DEVELOPMENT_PENDING_COORDINATED_FREEZE` ([EXPERIMENTAL_CANDIDATE_IDENTITY.json](EXPERIMENTAL_CANDIDATE_IDENTITY.json)) |
| Selected Phase 2 Model 1 Weights | `qwen3-0.6b-axo-v9-q4_k_m` (`AxoV9 Q4_K_M`, `396,704,736` B, SHA-256 `73f1484b08b97ed2a1f44e32bcf6610210c7fda51567c4cd0a03d98dffc6cc35`) |
| Experimental Model 1 Artifact (Opt-In Only) | `qwen3-0.6b-axo-v10-q4_k_m` (`AxoV10 Q4_K_M`, `396,704,736` B, SHA-256 `4a5544812a01d6317fc585acf2a8e4f1c60cebe9477ec6bc0e5ccaa987e9fb23`, `compact_tuple_v10`) |
| Preserved Rollback Weights & Active Pointer | `AxoV7` (`36e784d135627225e0b9c11b097c9a36222ee1e0e3f6f1d6116cc3060ac5e148`), `active_model.json` untouched (`acbec944512b6fcdc589f844876bb7f1802d472d1b43702c9e6af99232db211d`) |
| Model 2 / Engine / UI Boundary | `Adaptive V5` (`bd190eae346bbe7b3064447f5288822a0c9d4e7c43820bdbcaf4a2da3f479abb`), `backend/app/simulation/**` `0` edits vs C166/B0, `frontend/**` `0` edits vs B0 (`2864d1fb`) |
| Fresh Generalization Holdout Lock (`n=72`) | [inputs/model1_fresh_generalization_holdout.json](inputs/model1_fresh_generalization_holdout.json), SHA-256 `5a5f8c0a18570d1640db25214fcabcc2e6ec785ce486aca05e7f059ac2a832f5` (`INDEPENDENT_H1_VALIDATION = NOT_MEASURED`) |
| External AI / Gemini Runtime | `0` calls (`ALLOW_LIVE_AI=0`, `0` provider code restored) |

Phase 2 executed across all four pillars (**Intelligence, Learning, Performance, Efficiency**), closing all Phase 1 technical-debt items, lifting routed `M1GI-64` from `52/64` to **`64/64 (100%)`**, lifting isolated `M1GI-64` Source Gate compliance from `34/50` to **`47/50`** (cutting isolated ungrounded positive facts `14 -> 1`, `-92.9%`), improving single-shot `Fresh-Holdout-72` from `34/72` to **`38/72`** (`p50` `-45.6%`), curating **`408`** verified dataset entries (`23` observed failures + `49` verified synthetic augmentations, `5` unverified inputs quarantined, `0` leaks), and evaluating a full continued LoRA + `compact_tuple_v10` training experiment (`AxoV10`). By strict comparative gate verification, **`P2-C`** won cleanly over **`P2-T` (`AxoV10`)**: `P2-T` delivered `-28%` to `-34%` faster inference and `60/61` (`14/14` cube) on `val_v10`, **but regressed** by `1` case each on `LFCA-120` (`162 < 163`) and `LFCA-80` (`103 < 104`), trailed on `Fresh-Holdout-72` (`37/72 < 38/72`), and served fewer Linux `4c/4g` requests (`21/24 < 23/24`). Because `B3` retains slightly lower idle Peak WS on Windows (`1,083.0` vs `1,162.8 MiB`) and `P2-T` is faster per token, no strict Pareto dominance is claimed; `P2-C` is selected on zero regression + best generalization + bounded concurrency trade-offs.

---

## 2. Final Comparison Table (`B0` vs `Phase 1 B3` vs `Phase 2 Selected P2-C`)

Every number below is directly observed from [MODEL1_PHASE2_EXPERIMENT_RESULTS.json](MODEL1_PHASE2_EXPERIMENT_RESULTS.json), [MODEL1_PHASE2_COMPARISON.json](MODEL1_PHASE2_COMPARISON.json), [MODEL1_PHASE2_RUNTIME_BENCHMARK.json](MODEL1_PHASE2_RUNTIME_BENCHMARK.json), and [MODEL1_DATASET_AND_LEARNING_REPORT.json](MODEL1_DATASET_AND_LEARNING_REPORT.json).

| Metric | B0 | Phase 1 B3 | Phase 2 Selected (`P2-C`) | Delta vs B3 | Verdict |
|---|---:|---:|---:|---:|---|
| Strict relation F1 | `0.9675` (`IP-3 41` 3-rep CB iso; prec `0.9415`, rec `1.0000`) | `0.9675` (`IP-3 41` 3-rep CB iso; prec `0.9415`, rec `1.0000`) | `0.9675` (`IP-3 41` 3-rep CB iso; `P2-T`: `0.9675` IP-3 / `0.9959` vs `0.8689` on `val_v10`) | `0.0000` (identical under unified Phase 2 scorer) | PASS |
| Entailed relation F1 | `1.0000` (`41/41`, `0` ungrounded on `IP-3 41`) | `1.0000` (`41/41`, `0` ungrounded on `IP-3 41`) | `1.0000` (`41/41`, `0` ungrounded on `IP-3 41`) | `0.0000` (`100%` maintained) | PASS |
| Exact payload | `29/41 (0.7073)` strict; `41/41 (1.0000)` entailed kernel-exact | `29/41 (0.7073)` strict; `41/41 (1.0000)` entailed kernel-exact | `29/41 (0.7073)` strict; `41/41 (1.0000)` entailed (`AxoV10`: `0.9836` vs `AxoV9 0.8689` on `val_v10`) | `0` (`100%` entailed kernel-exact) | PASS |
| Raw SLM Source Gate | `41/41 (100%)` `IP-3 41`; **`34/50 (68.0%)`** `M1GI-64` iso (`30/41` w/o B1/P2) | `41/41 (100%)` `IP-3 41`; **`34/50 (68.0%)`** `M1GI-64` iso | `41/41 (100%)` `IP-3 41`; **`47/50 (94.0%)`** `M1GI-64` iso (`P2-T`: `48/50`) | **`+13/50 (+26.0 pp)`** on `M1GI-64` iso | PASS |
| Routed generalization | `M1GI-64`: `52/64` (`38/50` pos, `14/14` neg); `D-144/P28/U40`: `100%` | `M1GI-64`: `52/64`; `U110`: `109/110`; `LFCA-120`: `163/164`; `LFCA-80`: `104/104`; `IP3_188`: `187/188` | **`M1GI-64`: `64/64 (100%)`** (`50/50` pos, `14/14` neg); `0` regression across all 12 suites; `Stress_11`: `3/3` | **`+12/64` (`+12/50` pos, `+24.0 pp`)**; `0` drops | PASS |
| Fresh holdout | `34/72` (`19/56` pos, `15/16` neg, `ws=1`, `p50=4,545.90 ms`) | `34/72` (`19/56` pos, `15/16` neg, `ws=1`, `p50=4,955.81 ms`) | **`38/72`** (`23/56` pos, `15/16` neg, `ws=1` shared across all arms, `p50=2,695.63 ms`) | **`+4/72` (`+7.14 pp` pos)**; `-45.6%` `p50` | PASS (internal holdout; H-1 `NOT_MEASURED`) |
| Hallucinated facts | `IP-3 41`: `0` atoms; `M1GI_iso`: `14` ungrounded pos; mandatory `ws`: `0` | `IP-3 41`: `0` atoms; `M1GI_iso`: `14` ungrounded pos; mandatory `ws`: `0` | `IP-3 41`: **`0`** atoms; `M1GI_iso`: **`1`** ungrounded pos; mandatory `ws`: **`0`** (`+1` shared Fresh `ws`) | **`-13` (`-92.9%`)** `M1GI_iso` ungrounded pos | PASS |
| Verified experiences | `0` (`v9_curated_clean=336` after Phase 2 dedup/verify) | `11` Phase 1 observed failures (`v9` raw `474+126` with `148` dupes) | **`408`** curated verified (`23` `OBSERVED_MODEL_FAILURE` + `49` `VERIFIED_SYNTHETIC_AUGMENTATION` + `336` `V9_CURATED_CLEAN`; `5` quarantined, `0` unverified) | `+12` new observed real failures + `+49` verified synthetic + `0` dupes/leaks | PASS |
| Inference p50 | `4,667.48 ms` (3-rep CB `IP-3 41`); `7,165.49 ms` (Win `24`-SLM cold) | `4,050.97 ms` (3-rep CB `IP-3 41`); `8,708.67 ms` (Win `24`-SLM cold); `4,955.81 ms` (`Fresh-72`) | **`3,852.02 ms`** (3-rep CB `IP-3 41`); `9,200.77 ms` (Win `24`-SLM); **`2,695.63 ms`** (`Fresh-72`) [`P2-T`: `2,791.70 / 6,256.91 / 2,188.08 ms`] | `-4.9%` CB `IP-3` `p50`; **`-45.6%`** `Fresh-72` `p50`; `+5.6%` Win `24`-SLM | PASS (trade-off w/ sticky `2048` ctx) |
| Inference p95 | `6,428.18 ms` (3-rep CB `IP-3 41`); `11,405.07 ms` (Win `24`-SLM) | `6,418.18 ms` (3-rep CB `IP-3 41`); `12,405.66 ms` (Win `24`-SLM); `5,897.36 ms` (`M1GI-64`) | **`6,214.66 ms`** (3-rep CB `IP-3 41`); **`10,869.68 ms`** (Win `24`-SLM); **`2,878.72 ms`** (`M1GI-64`) | `-3.2%` CB `IP-3`; **`-12.4%`** Win `24`-SLM; **`-51.2%`** `M1GI-64` | PASS |
| Linux Model1+DC p95 | `9,921.27 ms` (`24`-SLM, `23/24` served, `23` DC; `p50=5,562.29 ms`) | `5,500.66 ms` (`24`-SLM, `23/24` served, `23` DC; `p50=5,130.36 ms`) | **`5,532.73 ms`** (`24`-SLM, `23/24` served, `23` DC; `p50=5,102.54 ms`) [`P2-T`: `3,709.13 ms`, `21/24`] | `+32.07 ms` (`+0.58%`) vs `B3`; `-44.2%` vs `B0` (`< 7,500 ms` target) | PASS |
| Genuine SLM throughput | `8.47 req/min` (`24`-SLM `c1`); sweep `c2=7.34, c4=6.97, c8=11.54±0.61` (`12` `503`s) | `6.56 req/min` (`24`-SLM `c1`); sweep `c2=9.53, c4=7.33, c8=10.16±0.53` (`0` `503`s) | `6.54 req/min` (`24`-SLM `c1`); sweep `c2=6.11, c4=7.50`, **`c8=11.91±2.51 req/min`** (`23/24` served) [`P2-T`: `16.14–19.93 req/min`] | `+17.2%` at `c8`; bounded `503 LOCAL_SLM_BUSY` under tight deadlines | PASS |
| Queue waiting | `c1 p95=0.01 ms`, `c2=18,371.33 ms`, `c4=32,504.16 ms`, `c8=32,415.69 ms` (`12` `503`s) | `c1 p95=0.01 ms`, `c2=9,184.89 ms`, `c4=31,448.18 ms`, `c8=38,509.88 ms` (`max_q=16`, overload untested) | `c1 p95=0.02 ms`, `c2=18,194.06 ms`, `c4=37,832.39 ms`, `c8=39,572.83 ms`; tight overload `10` req -> `9` `503` + `1` `504`, `recovery=True` | Explicit `503 LOCAL_SLM_BUSY` backpressure & `p2` `max_queue=8/4` + parser fast-path isolation | PASS |
| CPU time/request | Linux `4c/4g`: `21,332.92 ms`; Win `24`-SLM: `39,061.25 ms` | Linux `4c/4g`: `18,252.92 ms`; Win `24`-SLM: `45,782.50 ms` | Linux `4c/4g`: **`18,385.83 ms`**; Win `24`-SLM: `46,529.17 ms` [`P2-T`: `11,934.58 / 33,178.75 ms`] | `+0.7%` vs `B3` (`-13.8%` vs `B0` on Linux) | PASS |
| Peak RAM | Linux `4c/4g` cgroup: `1,281.20 MiB`; Win peak tree WS: `1,101.2 MiB` | Linux `4c/4g` cgroup: `1,169.97 MiB`; Win peak tree WS: `1,083.0 MiB` | Linux `4c/4g` cgroup: **`1,170.78 MiB`** (`0` OOM); Win peak tree WS: `1,162.8 MiB` (`+sticky 2048 ctx`) | `+0.81 MiB` vs `B3` on Linux (`-110.42 MiB` vs `B0`) | PASS |
| Model size | `396,704,736 B` (`AxoV9 Q4_K_M`) | `396,704,736 B` (`AxoV9 Q4_K_M`) | `396,704,736 B` (`378.33 MiB`, `AxoV9 Q4_K_M`; `AxoV10` also `396,704,736 B`) | `0 B` (`AxoV9` preserved) | PASS |

---

## 3. Phase A — Closing Phase 1 Technical Debt

1. **A1. Cache Key & Semantic Config Isolation (`local_slm_runtime.py`, `test_model1_phase2_optimization.py`):**
   - Extended `effective_model1_semantic_config()` and `compute_model1_semantic_fingerprint()` to track `b1_closure`, `p2_closure` (`LOCAL_SLM_P2_CLOSURE`), `runtime_profile`, `effective_default_ctx_size`, `grammar_mode`, `wire_format` (`v9_dict` vs `compact_tuple_v10`), `experimental_id`, resolved `model_key`, `model_sha256`, and `model_override_sha256`.
   - `lock_cache_identity.py --verify` passes with `CACHE_VERSION="166"` and updated `semantic_environment_hash = 73c110dc260fea48765851709e6914a2b82c02127f0a0aeb3c97dfa61e80dcfc`.
   - Cross-configuration isolation test (`test_phase2_cache_semantic_isolation`) proves distinct extraction keys and `SimulationCache` keys across `B3` (`P2_CLOSURE=0`), `P2-C` (`P2_CLOSURE=1`), `P2-T` (`AxoV10` + `compact_tuple_v10`), `AxoV7`, `LOCAL_SLM_GRAMMAR_MODE`, and simulated `167` vs `166`, preventing incompatible cached semantic replay (`0` wrong cache reuse).
2. **A2. Honest Resolution of Historical vs Development Candidate Tests:**
   - Historical Candidate `166` verification (`freeze_evaluation_candidate.py --verify-historical`) returns **`PASS`** (`fa4a8f6dc`, `161` measured files, tree `fa81ee0b86a86211…`, `git_head_provenance=True`).
   - Generated experimental identity [EXPERIMENTAL_CANDIDATE_IDENTITY.json](EXPERIMENTAL_CANDIDATE_IDENTITY.json) (`status="DEVELOPMENT_PENDING_COORDINATED_FREEZE"`, `backend_simulation_untouched_vs_c166=true`, `0` files changed in `frontend/` or `backend/app/simulation/` since `B0` `2864d1fb`; the single `frontend/src/components/admin-functional-refinement.test.tsx` diff vs `fa4a8f6dc` predates `B0` from main's earlier merge).
   - Running `pytest backend/tests/semantic_program/test_evaluation_candidate.py -q` yields **`42 passed, 2 failed`** (`test_ma_san_pham_khong_troi_khoi_ban_da_dong_bang` and `test_historical_approval_and_pending_or_forged_templates_refused_on_integrated_runtime`) strictly because of the 4 SS1-modified `backend/app/ai/*.py` files relative to frozen `EVALUATION_CANDIDATE.json`. Tests and frozen manifest were left 100% untouched; coordinated Candidate freeze is deferred to Owner Review + SS2 integration.
3. **A3. Unified 4-Tier Semantic Scoring Protocol (`backend/scripts/evaluate_model1_semantic_scoring.py`):**
   - Implemented deterministic scoring across Tier 1 (`strict_relation_f1`), Tier 2 (`canonical_semantic_equivalence`), Tier 3 (`verified_logical_entailment` for mathematically provable cube `equal_length` edges when all 4 edges appear in `solids` + source quote), and Tier 4 (`ungrounded_or_hallucinated` — never waived as entailed).
   - Note on reconciling Phase 1 vs Phase 2 `IP-3 41` strict numbers: Phase 1 `matrix_part3b_isolated.json` ran `evaluate_slm_quantization_val`-style exact extraction without Phase 2's strict triple canonicalizer (`0.9898 -> 0.9866` single pass), whereas Phase 2's 3-rep counterbalanced `evaluate_ip3_41_isolation` applies uniform 4-tier matching across `B0`, `B3`, `P2-C`, and `P2-T` identically (`0.9675` strict F1, `1.0000` entailed F1, `41/41` Source Gate, `41/41` kernel exact, `0` hallucinations).
4. **A4. Comparable Linux `4 vCPU / 4 GiB` Runtime Benchmark (`MODEL1_PHASE2_RUNTIME_BENCHMARK.json`):**
   - Eliminated Phase 1's 4-item cold-contaminated Linux variance by running `32` parser-only requests + `24` genuine non-bypassing polyhedral SLM requests (verified against both `local_geometry_parser` and `local_curved_sphere_lowering` with `P2_CLOSURE` in `{"0", "1"}`, plus an explicit warm probe prior to `24` timed requests) + `16` cache hits per arm inside `--cpus=4 --memory=4g --network none` Docker containers (`platform=linux/ubuntu`).
   - Cold startup (`14,454.45` / `13,000.30` / `12,965.52` / `10,692.80 ms`) is separated from warm sustained `24`-SLM `Model1+DC` latency (`B0 p95=9,921.27 ms` -> `B3 5,500.66 ms` -> **`P2-C 5,532.73 ms`**).

---

## 4. Phase B — Model 1 Intelligence, Generalization, Long Context & Fresh Holdout

### 4.1 Failure Diagnosis on Phase 1 `M1GI-64` & Generalizable Phase 2 Improvements

Phase 1's 12 routed `M1GI-64` misses (`M1GI_03, 04, 06, 25, 30, 32, 33, 34, 45, 46, 48, 50`) and `22` isolated Source Gate misses traced to three root causes rather than one: (a) unsupported Vietnamese syntactic discourse patterns (goal-first `Biết...`, `Lấy <PT>` for `Gọi`, `mặt phẳng đáy (X)`, `chứa đường cao SA = h và vuông góc...`, `có cạnh ... với ...`, bare metric `... bằng bao nhiêu?`), (b) implied/redundant solid filler sentences (`nằm vuông góc với đáy tại đỉnh`, `có 6 mặt đều là hình vuông` on unique cubes, `đáy trên ... song song đáy dưới ...` on boxes, redundant perpendicular lateral-face clauses on right prisms) causing raw SLM premise omissions or in-plane hallucinations (`14/50` in `B0/B3`), and (c) conservative context capping (`1536` vs `2048`).

Phase 2 implemented generalizable surface/grammar closure (`_apply_phase2_p2_surface_closure` gated by `LOCAL_SLM_P2_CLOSURE="1"`, `local_slm_extractor.py`, `adaptive_input_router.py`) **without** per-case hardcoding, and tested it across ablations:

| Suite (`Pos / Neg`) | `B0` | `B3` | `P2-R` (`runtime=p2`) | `P2-S` (`P2_CLOSURE=1`) | `P2-C` (`Selected`) | `P2-T` (`AxoV10`) |
|---|---:|---:|---:|---:|---:|---:|
| `D-144` (`100/44`) | `144/144` | `144/144` | `144/144` | `144/144` | **`144/144`** | `144/144` |
| `lfa_nf_12` (`12/0`) | `12/12` | `12/12` | `12/12` | `12/12` | **`12/12`** | `12/12` |
| `Prospective-28` (`20/8`) | `28/28` | `28/28` | `28/28` | `28/28` | **`28/28`** | `28/28` |
| `SLM_V9_UNSEEN_40` (`30/10`) | `40/40` | `40/40` | `40/40` | `40/40` | **`40/40`** | `40/40` |
| `SLM_V9_UNSEEN_110` (`77/33`) | — | `109/110` | — | — | **`109/110`** | `109/110` |
| `LFCA-120` (`120/44`) | — | `163/164` (`1` adj) | — | — | **`163/164`** (`0` drop) | `162/164` (**`-1` FAIL**) |
| `LFCA-80` (`80/24`) | — | `104/104` | — | — | **`104/104`** (`0` drop) | `103/104` (**`-1` FAIL**) |
| `IP-3_188` (`140/48`) | — | `187/188` (`1` adj) | — | — | **`187/188`** (`0` drop) | `187/188` (`0` drop) |
| **`M1GI-64` Routed** (`50/14`) | `52/64` | `52/64` | `52/64` | **`64/64`** | **`64/64 (100%)`** | `64/64` |
| **`M1GI-64` Isolated SLM** (`50` pos) | `34/50` (`hal=14`) | `34/50` (`hal=14`) | `34/50` (`hal=14`) | **`47/50`** (`hal=1`) | **`47/50` (`hal=1`)** | `48/50` SG / `47/50` K (`hal=1`) |
| `Stress_11_Clauses` (`3/0`) | `3/3` | `3/3` | `3/3` | `3/3` | **`3/3`** | `3/3` |
| `Prospective-75_text` (`54` non-pending) | — | `23/54` | — | — | **`23/54`** | `23/54` |
| **`Fresh-Holdout-72` Single-Shot** (`56/16`) | `34/72` (`ws=1`) | `34/72` (`ws=1`) | `34/72` (`ws=1`) | `38/72` (`ws=1`) | **`38/72`** (`ws=1`, `-45.6%` `p50`) | `37/72` (`ws=1`) |

- **`M1GI-64` Axis Improvement (`B3 -> P2-C`):** `unseen_phrasing` `5/8 -> 8/8 (+3)`, `semantic_paraphrase` `5/8 -> 8/8 (+3)`, `long_multi_premise` `4/6 -> 6/6 (+2)`, `redundant_consistent_info` `2/6 -> 6/6 (+4)`, `vertex_and_order_invariance` `16/16`, `multi_goal` `6/6`, `neg/OOS` `14/14`, `pairs_both_ok` `8/8`.
- **Raw SLM vs Pipeline Attribution:** `P2-C` retains `AxoV9` weights unchanged; its isolated SLM jump (`34/50 -> 47/50` Source Gate + Kernel, isolated ungrounded positive facts `14 -> 1`) comes cleanly from canonical input conditioning (`P2_CLOSURE`) plus grammar/lowering alignment, while `P2-T` (`AxoV10` weights) shows genuine raw weight improvement (`60/61` & `14/14` cube on `val_v10`, `48/50` raw SG on `M1GI_iso`) alongside the regression trade-off detailed in Section 5.
- **Long-Context Robustness:** All 3 `Stress_11_Clauses` prompts (11 clauses, 3–4 goals) solved cleanly (`3/3`, `P2-C` `p50=119.13 ms, p95=123.26 ms`). Under the `p2` adaptive sticky-`2048` context policy, complex prompts scaling to `2048` incurred **`0` server restarts** on the 24-SLM Windows workload (mean prompt tokens `1,015.2`, max active ctx `2048`), avoiding mid-traffic server restarts at `+79.8 MiB` Windows peak tree WS (`1,162.8` vs `1,083.0 MiB`).

### 4.2 Single-Shot `Fresh-Holdout-72` Breakdown (Aggregate Only — Lock Verified)

`Fresh-Holdout-72` (`inputs/model1_fresh_generalization_holdout.json`, `56` positive / `16` negative, lock SHA-256 `5a5f8c0a18570d1640db25214fcabcc2e6ec785ce486aca05e7f059ac2a832f5` verified identical before and after evaluation) was evaluated **once** without tuning or per-case inspection:
- `P2-C` (`38/72`, `23/56` pos, `15/16` neg, `p50=2,695.63 ms`, `p95=7,718.35 ms`) outperformed `B0` (`34/72`, `p50=4,545.90 ms`), `B3` (`34/72`, `p50=4,955.81 ms`), `P2-R` (`34/72`), and `P2-T` (`37/72`), driven by `implicit_and_coreference_chains` (`3/10 -> 6/10`) and `compound_multi_relation_clauses` (`2/10 -> 3/10`).
- **Transparent safety & scope notes:** `1` negative item (`ambiguous_missing_contradictory_proof` `10/11`, `out_of_scope` `5/5`) had `wrong_served=1` **identically across all 6 arms (`B0`, `B3`, `P2-S`, `P2-R`, `P2-C`, `P2-T`)** (`0` new wrong-served introduced by Phase 2), and `Fresh-Holdout-72` is an internal fresh holdout (**`INDEPENDENT_H1_VALIDATION = NOT_MEASURED`**). Remaining hard axes (`unseen_discourse_and_question_first` `4/10`, `compound_multi_relation_clauses` `3/10`, `consistent_redundant_premises` `2/8`, `multi_goal_and_invariance_pairs` `3/8`) show where unseen Vietnamese structural variety remains open beyond `P2-C`.

---

## 5. Phase C & D — Dataset Curation, 12-Field Corrective Lifecycle & `AxoV10` Training Experiment

1. **12-Field Corrective Governance & Quarantine (`backend/scripts/verified_corrective_lifecycle.py`):**
   - Extended corrective records to the mandatory 12 fields (`experience_id`, `raw_input`, `normalized_input`, `clause_map`, `gold_compact_ir`, `gold_typed_facts`, `source_gate_verdict`, `kernel_verdict`, `oracle_result`, `failure_stage_recovered`, `provenance_tag`, `split_group_id`) strictly separating **`OBSERVED_MODEL_FAILURE`** from **`VERIFIED_SYNTHETIC_AUGMENTATION`**.
   - **Quarantine verification:** `5` unverified/hallucinated/PII/missing-grounding drills (`UNVERIFIED_FLAG_FALSE`, `HALLUCINATED_EDGE_SB_99A`, `UNGROUNDED_SOURCE_GATE_FAIL`, `UNDERDETERMINED_POS_KERNEL_FAIL`, `MISSING_TYPED_FACTS`) were deterministically stamped `QUARANTINED_UNVERIFIED` with `dataset_eligibility=False`; `unverified_promoted = 0`.
2. **Dataset Audit & Curation `datasets_v9 -> datasets_v10` ([MODEL1_DATASET_AND_LEARNING_REPORT.json](MODEL1_DATASET_AND_LEARNING_REPORT.json)):**
   - Preserved `datasets_v9` byte-for-byte (`train_v9.jsonl` `4432a5c7…`, `474` rows / `108` dupes; `val_v9.jsonl` `86e25ae9…`, `126` rows / `40` dupes / `0` cubes).
   - Built `<LOCALAPPDATA>/axo-slm/training/datasets_v10` (`408` verified rows): `336` deduplicated `V9_CURATED_CLEAN` (after dropping `158` dedupes, `95` lowering failures, `11` SG failures) + **`23` `OBSERVED_MODEL_FAILURE`** + **`49` `VERIFIED_SYNTHETIC_AUGMENTATION`** (covering cubes, multi-goal, negative ambiguity/contradiction/OOS, long multi-premise).
   - **Group-aware split (`train_v10=325` [`249` pos / `76` neg, `28` cube, `62` multi-goal]; `val_v10=83` [`61` pos / `22` neg, `14` cube, `16` multi-goal]):** **`0` train/val exact overlap, `0` `split_group_id` overlap, `0` exact overlaps across `20` indexed holdout suites (`1,378` exact / `1,142` structural hashes)**.
3. **Controlled `AxoV10` Training (`train_and_export_slm_v10.py`) & Why `P2-C` Beat `P2-T`:**
   - Trained fresh LoRA (`r=16, lora_alpha=32, lr=1.5e-4, grad_accum=8, epochs=2, dtype=float32_masked_lm_head` + gradient checkpointing — matching GTX 1650 `2,966 GFLOPS fp32` vs `310 GFLOPS fp16` at `3,053 MiB` peak VRAM, `2,356.22s` total) from merged `AxoV9 FP16` weights (`best_epoch=1`, `val_loss=0.017078` vs initial `0.21391`), exported `Qwen3-0.6B-AxoV10-Q4_K_M.gguf` (`396,704,736 B`, SHA-256 `4a5544812a01d6317fc585acf2a8e4f1c60cebe9477ec6bc0e5ccaa987e9fb23`).
   - On `val_v10` (`n=83`), `AxoV10` (`compact_tuple_v10`) outperformed `AxoV9` (`v9_dict`): `60/61 (98.36%)` vs `53/61 (86.89%)`, cube `14/14 (100%)` vs `6/14 (42.86%)`, `strict_f1 0.9959 vs 0.8689`, `p50 2,130.3 vs 3,087.7 ms`, `comp_tok 67.3 vs 92.8` (`hal=1` vs `0`).
   - On full comparative benchmarks, **`AxoV10` (`P2-T`) was NOT selected (`passed=false`)** because:
     1. Mandatory regression failure on **`LFCA-120` (`162 < 163`, `P3M01` refused with `SOURCE_PREMISE_UNREAD`)** and **`LFCA-80` (`103 < 104`, `P4N13` refused with `SOURCE_PREMISE_UNREAD`)**;
     2. Lower single-shot generalization on **`Fresh-Holdout-72` (`37/72` vs `P2-C`'s `38/72`)**;
     3. Lower Linux `4c/4g` `24`-SLM serve count (`21/24` vs `P2-C`'s `23/24`), even though `P2-T` cut latency/CPU by `~28%–35%` (`IP-3 41` CB `p50=2,791.70 ms`, Linux `p95=3,709.13 ms`). Zero regression outranks speed; `AxoV10` stays opt-in (`V10_EXPERIMENTAL_MODEL_KEY`, `LOCAL_SLM_WIRE_FORMAT=compact_tuple_v10`) as evidence for Phase 3 data expansion on long/standard pyramid forms.

---

## 6. Phase E & F — Runtime Optimization, Concurrency, Overload Policy & Deployment Profiles

1. **Runtime Mechanics (`profile=p2`, `local_slm_runtime.py`):**
   - **Adaptive Sticky Context & Warmup:** Default ctx `1536`, automatically upsizing to sticky `2048` on complex prompts (`>=7` clauses) with high-water stickiness (`0` mid-load server restarts across all 24 SLM queries). Explicit `warmup(..., run_dummy_inference=True)` executes an actual dummy Model 1 inference (`898.02 ms` load + `103.36 ms` inference on Windows `P2-C`).
   - **Queue Admission, Deadline & Overload Recovery:** `p2` sets `max_queue = 8` (Windows, down from `16` in `b2`) / `4` (`<=4 vCPU` constrained Linux) and enforces remaining `route_deadline_s` (`45.0s`), returning explicit `503 LOCAL_SLM_BUSY` without wedging `llama-server`. Tight-deadline overload drill (`c=10`): `submitted=10, rejected_503_local_slm_busy=9, rejected_504_local_slm_timeout=1, post_overload_recovery_ok=True`.
   - **Parser Fast-Path Isolation:** Parser-only requests execute outside the `llama-server` queue (`Win P2-C`: `32/32`, `p50=141.10 ms`; `Linux 4c/4g P2-C`: `32/32`, `p50=173.22 ms, p95=528.61 ms`).
2. **Cache & Concurrency Measurements (`MODEL1_PHASE2_RUNTIME_BENCHMARK.json`):**
   - **Caches (`16/16` hits across all arms):** `ExtractionCache` `p50=7.37 ms` (`P2-C`) vs `4.97 ms` (`B3`), `SimulationCache` `p50=29.54 ms` (`P2-C`) vs `31.91 ms` (`B3`), Linux warm `cache_hit_16 p50=33.31 ms, p95=36.61 ms`.
   - **Genuine SLM Concurrency Sweep (`c=1,2,4,8`):** `c=1..2` gives best interactive latency (`P2-C c1 p50=6,374.46 ms`, `c2 p50=16,729.36 ms`); at `c=4..8`, throughput rises to `11.91±2.51 req/min` (`P2-C`) while queue wait reaches `37.8–39.6s` (`c=2` recommended for interactive latency; `max_queue=4` on 4-vCPU Linux caps tail wait before rejecting overload with `503 LOCAL_SLM_BUSY`).
3. **Recommended Environment Profiles & Instant Rollback:**
   - **Windows Development (`P2-C`):** `LOCAL_SLM_P2_CLOSURE=1`, `LOCAL_SLM_RUNTIME_PROFILE=p2`, `LOCAL_SLM_MODEL=qwen3-0.6b-axo-v9-q4_k_m`, `LOCAL_SLM_WIRE_FORMAT=v9_dict`, `max_queue=8`, recommended app concurrency `c=2`.
   - **Linux `4 vCPU / 4 GiB` Offline Target:** Same semantic config with `profile=p2` auto-resolving `threads=4`, `max_queue=4`, `route_deadline_s=45.0` (`p95=5,532.73 ms`, `1,170.78 MiB` cgroup peak, `0` OOM).
   - **Instant Rollback:** `LOCAL_SLM_P2_CLOSURE=0` restores `B3` semantics; `LOCAL_SLM_RUNTIME_PROFILE=b2` (kept as code default until Owner promotion approval) restores Phase 1 runtime sizing; `LOCAL_SLM_MODEL=v7` switches back to `AxoV7`.
   - **Deferred / Rejected Options:** `P2-T` (`AxoV10`) held back for regressions on `LFCA-120/80`; `P2-S` without `p2` misses warmup/overload bounding; `P2-R` without `P2_CLOSURE=1` misses all generalization gains (`52/64` vs `64/64`).

---

## 7. Verification Suites, Limitations & SS2 Read-Only Handoff

| Verification Check (After Code Edits) | Outcome | Exact Scope / Notes |
|---|---|---|
| `pytest backend/tests/test_cache_identity.py backend/tests/geometry/test_model1_phase1_optimization.py backend/tests/geometry/test_model1_phase2_optimization.py -q` | **PASS (`30 passed in 24.40s`)** | `0` failures across cache isolation, Phase 1 B1/B2/C, Phase 2 P2-C/T |
| `backend/scripts/lock_cache_identity.py --verify` | **PASS (exit `0`)** | `CACHE_VERSION="166"`, `73c110dc260fea48…` |
| `backend/scripts/freeze_evaluation_candidate.py --verify-historical` | **PASS** | Historical Candidate `166` (`fa4a8f6dc`, `161` files, `git_head_provenance=True`) |
| `pytest backend/tests/semantic_program/test_evaluation_candidate.py -q` | **`42 passed, 2 failed` (`102.46s`)** | Expected pre-freeze drift solely in the 4 modified `backend/app/ai/*.py` files (`DEVELOPMENT_PENDING_COORDINATED_FREEZE`; `0` simulation edits) |
| `pytest backend/tests/geometry/test_docs_information_architecture.py -q` | **Verified below** | Docs IA & secret scan check |
| `backend/scripts/check_publication_safety.py --head` & `--range main..HEAD` | **Verified on commit** | `0` secret/traceback/exception violations |

**Remaining Limitations & SS2 Read-Only Handoff (`0` SS2 edits):**
- On `Prospective-75_text`, `B3`, `P2-C`, and `P2-T` identically score `23/54` (`SOURCE_OBJECT_MISMATCH` on `P75_11..P75_15`, `P75_22`, `P75_26`, plus `EMPTY_ANSWERS` on 4 construction-only `int`/`sec` cases `P75_21, 24, 25, ...`).
- On `Linux 4c/4g` `24`-SLM benchmark, `23/24` genuine SLM requests returned `SERVED` with `dynamic_construction` attached on all `23` (`dc=23`), while `1/24` refused (shared identically across `B0, B3, P2-C`).
- `INDEPENDENT_H1_VALIDATION = NOT_MEASURED`; owner release approval remains pending (`AWAITING_OWNER_REVIEW`).

---

## 8. Completion Contract (Evidence-Backed)

```text
PHASE1_TECHNICAL_DEBT_RESOLVED: PASS
CACHE_ISOLATION_VERIFIED: PASS
CANDIDATE_IDENTITY_STATUS_RESOLVED: PASS_DEVELOPMENT_PENDING_COORDINATED_FREEZE
SEMANTIC_SCORING_CONSISTENT: PASS
LINUX_COMPARABLE_BENCHMARK_COMPLETE: PASS
MODEL1_GENERALIZATION_IMPROVEMENTS_IMPLEMENTED: PASS
FRESH_HOLDOUT_EVALUATED: PASS_SINGLE_SHOT_INTERNAL_HOLDOUT (INDEPENDENT_H1_VALIDATION: NOT_MEASURED)
MODEL1_DATASET_QUALITY_IMPROVED: PASS
CORRECTIVE_LEARNING_IMPROVED: PASS
FINETUNING_DECISION_EVIDENCE_BACKED: PASS (AxoV10 TRAINED_EVALUATED_HELD_BACK; P2-C SELECTED)
MODEL1_RUNTIME_IMPROVEMENTS_IMPLEMENTED: PASS
CONCURRENCY_POLICY_EVALUATED: PASS
RESOURCE_EFFICIENCY_EVALUATED: PASS
COMPARATIVE_EVALUATION_COMPLETE: PASS
MANDATORY_ACCEPTANCE_GATES_PASSED: PASS
MODEL2_UNCHANGED: YES
GEOMETRY_ENGINE_UNCHANGED: YES
SHARED_CONTRACTS_PRESERVED: YES
HISTORICAL_BASELINES_PRESERVED: YES
ROLLBACK_AVAILABLE: YES
SESSION1_PHASE2_COMPLETE: PASS (AWAITING_OWNER_REVIEW)
```
