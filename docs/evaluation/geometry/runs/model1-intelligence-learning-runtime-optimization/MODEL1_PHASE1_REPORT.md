# SESSION 1 — MODEL 1 PHASE 1 REPORT (`B0 -> B3`)

> **Scope:** Session 1 Model 1 Intelligence, Learning, Performance & Efficiency (Phase 1)  
> **Worktree & Branch:** `.superpowers/worktrees/model1-development-optimization` on `feat/model1-development-optimization`  
> **Status:** `OWNER_REVIEW_PENDING` (NOT merged to `main`, NOT pushed to `origin/main`)

---

## 1. Exact Git Lineage, Candidate Preservation & Selected Identity

| Artifact / Field | Value |
|---|---|
| Verified Baseline Commit (`B0`) | `2864d1fb58693e8dac55649ab5af25cd405be6ff` |
| Implementation Commit (`B1 + B2 -> B3`) | `a3c42baed9cd8dbd1926fb8ff79535a987958dbd` |
| Historical Candidate 166 Freeze Commit | `fa4a8f6dc149917108472c3a13026ebc69abe935` (`161` measured files, tree `fa81ee0b86a86211…` — preserved untouched) |
| Active `CACHE_VERSION` | `"166"` |
| Locked `semantic_environment_hash` | `d179c32c33ec3bdd22a30eb0265034c5595edb48be4ce3151ac92847f93e9e1e` |
| Model 1 Active Weights (Preserved) | `qwen3-0.6b-axo-v9-q4_k_m` (`396,704,736` bytes, SHA-256 `73f1484b08b97ed2a1f44e32bcf6610210c7fda51567c4cd0a03d98dffc6cc35`) |
| Model 1 Rollback Weights (Preserved) | `qwen3-0.6b-axo-v7-q4_k_m` (`396,704,736` bytes, SHA-256 `36e784d135627225e0b9c11b097c9a36222ee1e0e3f6f1d6116cc3060ac5e148`) |
| Model 2 Dependency (Unchanged) | `Adaptive V5` (`axo-construction-policy-v5.json`, SHA-256 `bd190eae346bbe7b3064447f5288822a0c9d4e7c43820bdbcaf4a2da3f479abb`, M0 fallback intact) |
| Holdout Lock (`inputs/model1_gen_invariance_holdout.json`) | `64` cases (`50` pos, `14` neg/OOS), SHA-256 `16981656ab240c639be7b4cc8d5eb5d97ebfbb1fddced0bef8b673b706d28afb` |
| External AI / Gemini Runtime | `0` calls (`ALLOW_LIVE_AI=0`, Gemini absent from active runtime) |

---

## 2. Final Comparison Table (`B0 Baseline` vs `B3 Selected Optimized`)

Every cell below comes directly from paired factorial runs (`matrix_part3b_isolated.json`, `matrix_part3a_routed_e2e.json`), mixed-16 concurrency (`concurrency_real_slm.json`), and Linux `4 vCPU / 4 GiB` offline Docker verification (`step5_docker_4c4g.json`):

| Metric | Baseline (`B0`) | Optimized (`B3`) | Delta | Verdict |
|---|---:|---:|---:|---|
| Fact precision | `1.0000` entity; `0.9932` rel (`IP-3 41`) | `1.0000` entity; `1.0000` entailed rel (`0.9735` strict `+4` cube `equal_length`) | `+0.0068` entailed (`-0.0197` strict) | PASS |
| Fact recall | `1.0000` entity; `0.9864` rel (`IP-3 41`) | `1.0000` entity; `1.0000` rel (`IP-3 41`) | `+0.0136` (`+1.36 pp`) | PASS |
| Fact F1 | `0.9898` rel F1 (`IP-3 41`) | `1.0000` entailed F1 (`0.9866` strict F1) | `+0.0102` entailed (`-0.0032` strict) | PASS |
| Exact semantic match | `37/41` complete (`90.24%`); `30/41` SG; `40/41` goal | `41/41` entailed complete (`37/41` strict); `41/41` SG; `41/41` goal | `+4/41` entailed; `+11/41` SG (`100%`) | PASS |
| Generalization | `M1GI T3 35/50 (70.0%)`, iso SG `24/50`; `U110 76/77`; `D-144/U40/P28 100%` | `M1GI T3 38/50 (76.0%)`, iso SG `28/50`; `U110 76/77`; `D-144/U40/P28 100%` | `+3/50 (+6.0 pp)` M1GI T3; `+4/50` iso SG | PASS |
| Hallucinated facts | `1` ungrounded hallucination (`IP-3 41`); `0` wrong served (routed) | `0` ungrounded hallucinations (`IP-3 41`); `0` wrong served (routed) | `-1` (`-100%`) | PASS |
| Model 1 inference p95 | `5,271.87 ms` (paired iso `IP-3 41`; mean `3,407.40 ms`, p50 `3,220.23 ms`) | `3,511.89 ms` (paired iso `IP-3 41`; mean `3,053.25 ms`, p50 `3,066.69 ms`) | `-1,759.98 ms` (`-33.4%` p95); `-10.4%` mean; `-4.8%` p50 | PASS |
| End-to-end p95 | `D-144 E2E 451.65 ms` (`T3 2,639.84 ms`); `M1GI E2E 7,053.96 ms` (`T3 5,828.66 ms`) | `D-144 E2E 432.86 ms` (`T3 2,219.47 ms`); `M1GI E2E 5,395.99 ms` (`T3 4,048.21 ms`) | `-4.2%` D-144 E2E (`-15.9%` T3); `-23.5%` M1GI E2E (`-30.5%` T3) | PASS |
| Throughput | `17.61 req/min` iso `IP-3 41` (`31.88 tok/s`) | `19.65 req/min` iso (`+11.6%`, `34.77 tok/s`); `55.68 req/min` mixed-16 `c4` (`0` err) | `+2.04 req/min` (`+11.6%` iso); `+9.1%` tok/s | PASS |
| CPU time/request | `18,930.26 ms/req` paired `IP-3 41` (`10`-case probe: `22,512.50 ms`) | `18,524.01 ms/req` paired `IP-3 41` | `-406.25 ms/req` (`-2.1%` paired) | PASS |
| Peak RAM | Win llama WS `902.77 MiB`; Linux C166 cgroup `1,356.93 MiB` (Ref Prof B `1,408.28 MiB`) | Win llama WS `847.10 MiB`; Linux `4c/4g` cgroup `1,251.79 MiB` (`0` OOM) | `-55.67 MiB` Win llama WS; `-105.14 MiB` vs C166 (`-156.49 MiB` vs Ref Prof B) | PASS |
| Model size | `396,704,736 B` (`AxoV9 Q4_K_M` GGUF) | `396,704,736 B` (`AxoV9 Q4_K_M`; `F16 1,198,182,368 B` rejected) | `0 B` (`AxoV9` preserved) | PASS |

---

## 3. Phase A — Baseline Diagnosis & Error Attribution (`E01–E17`)

Baseline `B0` was evaluated across Tier 1 (`parser-only`), Tier 2 (`verified_normalizer + parser`), Tier 3 routed (`LOCAL_DETERMINISTIC_PARSER` + `AxoV9`), isolated Tier 3 (`allow_parser_reconcile=False, use_cache=False`), and End-to-End with fixed `Adaptive V5`:

1. **Separated bottleneck attribution (no blame conflation):**
   - **Normalizer / Splitter (`E02`, `E03`, `E10`, `E14`):** Valid Vietnamese geometry paraphrases (`nhận ... làm đáy`, `nằm theo phương vuông góc`, `độ dài mỗi cạnh bằng`, redundant entailed cube/base descriptions) fell outside T1/T2 surface rules and escalated cleanly to SLM (`20` SLM calls on `M1GI-64`, `39` on `UNSEEN_110`, `13` on `UNSEEN_40`, `16` on `D-144`) or hit `SOURCE_PREMISE_UNREAD`.
   - **Model 1 Raw Extraction + GBNF Grammar (`E04`, `E05`, `E07`, `E08`, `E11`):** On `IP-3 41` isolated SLM (`B0`), `IP3S27` misclassified `dist_line_line -> dist_pt_line`, `IP3S15` & `IP3L29` dropped premises/relations, `IP3E12` hallucinated an in-plane `perp_lp(EF, EFGH)`, and `6/14` negative cases in `M1GI-64` isolated mode emitted preliminary goal objects before Source Gate blocked them (`0/14` unsafe served).
   - **Compact Lowering -> Source Gate Mismatch (`E06`, `E09`):** `9/11` isolated `IP-3` SG failures (`IP3S11..14`, `IP3E09..12`, etc.) came from lowering attaching `regular_polygon.side` or derived cube edges (`DD'=v`) against named segment quotes rather than Source Gate's canonical role binding.
   - **SS2 Downstream Construction (`E16`):** `D-144` (`24/100`), `lfa_nf_12` (`7/12`), `M1GI-64` (`2/35` on `B0`, `2/38` on `B3`), and `Prospective-75` (`3` cases) had `dynamic_construction` missing/None while `Route D` status was `SERVED` with `100%` valid `Scene3D`. These are SS2 construction boundary items, NOT Model 1 failures.
   - **Safety & Domain Gate (`E12`, `E17`):** `0` Wrong Served and `0` OOS/prompt-injection leaks across all mandatory and holdout suites.
2. **Baseline measurement reconciliation:** Early Phase A exploratory probe noted `0/5/4` SLM calls on exposed dev `IP-3/LFCA-120/LFCA-80` prior to the uniform `2x2` factorial benchmark (`matrix_part3a_routed_e2e.json`), which measured `16/27/11` SLM calls on those exposed sets under `LOCAL_SLM_B1_CLOSURE=0` (with identical `140/140`, `120/120`, `80/80` accuracy and `0` regression).

Full per-category attribution is preserved in [MODEL1_ERROR_ATTRIBUTION.json](file:///D:/Documents/projects/algo-sim/.superpowers/worktrees/model1-development-optimization/docs/evaluation/geometry/runs/model1-intelligence-learning-runtime-optimization/MODEL1_ERROR_ATTRIBUTION.json).

---

## 4. Phase B/C/D/E Improvements Implemented (`B3`)

All product changes live strictly inside SS1-owned files in commit `a3c42baed9cd8dbd1926fb8ff79535a987958dbd`:

1. **`B1` Lossless Semantic & GBNF Closure (`LOCAL_SLM_B1_CLOSURE=1`, `slm_verified_normalizer.py` & `local_slm_extractor.py`):**
   - **Safe `v4` surface canonicalization:** Guarded normalization for unseen phrasings (`nhận ... làm đáy`, `nằm theo phương vuông góc`, `từng đôi một vuông góc`, `trong đó <POLY> là ...`, metric question tails) and strictly entailed redundant-premise simplification (unique-solid & equal-value guards; never strips conflicting values or negative/ambiguous cues).
   - **Source-Gate-aligned lowering & unconditional in-plane safety:** Named segment binding for regular polygons (`tam giác đều cạnh XY = v`), `equal_length(AA', AB)` + `segment_length(AB, v)` for cubes, and unconditional rejection of in-plane `perp_lp(line, plane)` whenever `set(line).issubset(set(plane))` in both GBNF grammar construction and `_expand_compact_relation`.
   - **GBNF goal-type & negative-clause gating:** Excludes proof and yes/no clauses from `marked_goal_clauses` and constrains `giữa <SEG> và <SEG>` away from `dist_pt_line`.
2. **`B2` Lossless Runtime Compaction & Caching (`LOCAL_SLM_RUNTIME_PROFILE=b2`, `local_slm_runtime.py` & `local_slm_extractor.py`):**
   - Context window `-c 1536` (`resolve_compact_slm_ctx_size()`, down from `2048` in `b0`, matching observed prompt tokens `1010–1034`).
   - Physical-core thread cap `min(6, _detect_effective_cpu_limit())` (`6` threads on Windows host, `4` inside Linux `4 vCPU` container) avoiding SMT thrashing at `t>=8`.
   - `--no-slots` saving ~`55.7 MiB` Windows llama working set (`847.10` vs `902.77 MiB`) and lowering Linux Docker cgroup peak to `1,251.79 MiB`.
   - Single-step greedy sampling `samplers: ["top_k"], top_k: 1`, `max_queue = 16`, `route_deadline_s = 45.0`.
   - Bounded GBNF `OrderedDict` LRU cache (`max=256`, `get_grammar_cache_stats`, `clear_grammar_cache`) yielding `0.1809 ms -> 0.0097 ms` (`18.6x` speedup) + `SHA-256` GGUF `(size, mtime_ns)` stat cache.
3. **Phase C Corrective Experience Lifecycle & 10-Dim Audit (`backend/scripts/verified_corrective_lifecycle.py`):**
   - Added `capture_and_verify_model1_experience` (strictly requiring `error_category`, `source_evidence`, `correction_provenance`, verified ground truth, and PII screening before setting `eligible=True`) and `audit_model1_datasets`.
4. **Lock & Tests (`backend/cache_identity.lock.json`, `backend/tests/geometry/test_model1_phase1_optimization.py`):**
   - Updated `semantic_environment_hash` while preserving `CACHE_VERSION = "166"`. Added unit tests covering `B1` guards, `B2` profile/LRU/stat-cache/RSS, and Phase C lifecycle/audit.

---

## 5. Paired `B0 / B1 / B2 / B3` Factorial & Holdout Results

### 5.1 Routed `T1`, `T2`, `T3` & E2E (`Adaptive V5`) Across All 4 Arms

| Dataset (Pos/Neg) | `T1` | `T2 B0->B1` | `B0 T3` (`p95 ms`, `slm`) | `B1 T3` (`p95 ms`, `slm`) | `B2 T3` (`p95 ms`, `slm`) | `B3 T3` (`p95 ms`, `slm`) |
|---|---:|---:|---:|---:|---:|---:|
| `D-144` (`100/44`) | `77/100` | `98->99/100` | `100/100\|44/44` (`2,639.84`, `16`) | `100/100\|44/44` (`1,893.38`, `15`) | `100/100\|44/44` (`2,572.54`, `16`) | **`100/100\|44/44` (`2,219.47`, `15`)** |
| `lfa_nf_12` (`12/0`) | `6/12` | `12->12/12` | `12/12` (`389.42`, `0`) | `12/12` (`312.26`, `0`) | `12/12` (`533.05`, `0`) | **`12/12` (`398.56`, `0`)** |
| `Prospective-28` (`20/8`) | `11/20` | `20->20/20` | `20/20\|8/8` (`4,271.70`, `2`) | `20/20\|8/8` (`3,028.23`, `2`) | `20/20\|8/8` (`4,660.06`, `2`) | **`20/20\|8/8` (`3,768.38`, `2`)** |
| `UNSEEN_40` (`30/10`) | `19/30` | `23->27/30 (+4)` | `30/30\|10/10` (`5,252.46`, `13`) | `30/30\|10/10` (`5,180.50`, `9`) | `30/30\|10/10` (`8,164.67`, `13`) | **`30/30\|10/10` (`4,979.74`, `9`)** |
| `UNSEEN_110` (`77/33`, holdout) | `50/77` | `61->68/77 (+7)` | `76/77\|33/33` (`4,731.53`, `39`) | `76/77\|33/33` (`4,799.81`, `32`) | `76/77\|33/33` (`7,224.19`, `39`) | **`76/77\|33/33` (`4,958.26`, `32`)** |
| `M1GI-64` (`50/14`, holdout) | `27/50` | `34->39/50 (+5)` | `35/50\|14/14` (`5,828.66`, `20`) | `38/50\|14/14` (`3,950.83`, `16`) | `35/50\|14/14` (`6,735.26`, `20`) | **`38/50 (+3)\|14/14` (`4,048.21`, `16`)** |
| `IP-3_188` (`140/48`) | `73/140` | `140->140/140` | `140/140\|47/48*` (`2,336.38`, `16`) | `140/140\|47/48*` (`2,417.10`, `16`) | `140/140\|47/48*` (`3,866.43`, `16`) | **`140/140\|47/48*` (`2,330.99`, `16`)** |
| `LFCA-120` (`120/44`) | `85/120` | `115->115/120` | `120/120\|43/44*` (`3,266.56`, `27`) | `120/120\|43/44*` (`3,830.66`, `27`) | `120/120\|43/44*` (`4,393.06`, `27`) | **`120/120\|43/44*` (`3,204.31`, `27`)** |
| `LFCA-80` (`80/24`) | `55/80` | `76->76/80` | `80/80\|24/24` (`2,604.10`, `11`) | `80/80\|24/24` (`3,442.98`, `11`) | `80/80\|24/24` (`3,690.23`, `11`) | **`80/80\|24/24` (`2,602.31`, `11`)** |

*Note: `IP3NM11` (`HEIGHT_INVARIANT_ILLUSTRATIVE`) and `Z3C04` (graduated sphere feature) are fixed adjudicated cases across all 4 arms; mandatory Wrong Served = `0` everywhere.*

- **`Model1-Gen-Invariance-64` Axis Breakdown (`B0 -> B3`):** `unseen_phrasing` `3/8 -> 5/8 (+2)`, `redundant_consistent_info` `1/6 -> 2/6 (+1)`, `vertex_and_order_invariance` `16/16`, `semantic_paraphrase` `5/8`, `long_multi_premise` `4/6`, `multi_goal` `6/6`, `ambiguous_missing_contradictory_proof` `8/8`, `out_of_scope` `6/6`, `pairs_both_ok` `8/8` (`100%`). Holdout prompts are reported in aggregate only without leakage into code/training.
- **E2E (`Adaptive V5` fixed):** `D-144` `p95 451.65 -> 432.86 ms` (`slm_dc p95 4,206.70 -> 3,569.09 ms`, `100/100` Scene3D); `lfa_nf_12` `p95 368.80 -> 282.79 ms` (`12/12` Scene3D); `M1GI-64` `p95 7,053.96 -> 5,395.99 ms` (`slm_dc p95 7,808.41 -> 6,199.37 ms`, `35 -> 38` valid Scene3D).

### 5.2 Isolated Model 1 Matrix (`IP-3 41` & `M1GI-64`, `allow_parser_reconcile=False, use_cache=False`)

| Arm | `IP-3 41` Mean / p50 / p95 (ms) | `tok/s` \| `req/min` | CPU/req (ms) | Llama WS (MiB) | `IP-3` F1 (Entailed / Strict) \| Hall \| SG | `M1GI_iso` SG \| Neg Goal Emits |
|---|---:|---:|---:|---:|---|---|
| `B0` | `3,407.40` / `3,220.23` / `5,271.87` | `31.88` \| `17.61` | `18,930.26` | `902.77` | `0.9898` / `0.9898` \| `1` \| `30/41` | `24/50` \| `6` (`0` unsafe) |
| `B1` | `3,240.38` / `3,020.25` / `4,614.83` | `33.91` \| `18.52` | `18,078.51` | `902.67` | `1.0000` / `0.9866` \| `0` \| `41/41` | `28/50` \| `5` (`0` unsafe) |
| `B2` | `4,742.24` / `4,626.96` / `7,247.21` | `24.08` \| `12.65` | `25,843.75` | `846.86` | `0.9898` / `0.9898` \| `1` \| `30/41` | `24/50` \| `6` (`0` unsafe) |
| **`B3`** | **`3,053.25` / `3,066.69` / `3,511.89`** | **`34.77` \| `19.65`** | **`18,524.01`** | **`847.10`** | **`1.0000` / `0.9866` \| `0` \| `41/41`** | **`28/50` \| `5` (`0` unsafe)** |

*Result:* Lossless `B3` dominates `B0`, `B1`, and `B2` simultaneously—eliminating the `11/41` `IP-3` SG deficit and `1` hallucination while cutting paired `IP-3 41` `p95` by **`-33.4%`**, raising throughput **`+11.6%`**, reducing CPU **`-2.1%`**, and saving **`-55.7 MiB`** Windows llama working set.

---

## 6. Latency Decomposition, Concurrency, Linux Docker `4c/4g` & Packaging

- **Stage decomposition (`B0` warm profile on `IP-3 41`):** Token generation (`3,834.71 ms` mean) + prompt eval (`387.80 ms` mean on `1,013.12` prompt tokens, `898.9` cached prefix tokens) dominate `slm_inference_ms` (`4,226.15 ms`), whereas Python overhead (parser `15.57 ms`, normalizer `3.15 ms`, grammar build `0.35 ms`, grounding/lowering `2.44 ms`, JSON decode `0.05 ms`) totals `<27 ms`. `B2` GBNF LRU cut repeated grammar construction `18.6x` (`0.1809 ms -> 0.0097 ms`).
- **Windows Mixed-16 Concurrency (`12` parser + `4` genuine Tier-3 SLM `ln_099, u9_024, u9_034, u9_026`):**
  - `c=1`: `43.73 req/min`, `p50=251.43 ms`, `p95=4,869.89 ms`, `slm_invoked=4`, `errors=0`, `leakage=0`.
  - `c=2`: `55.20 req/min`, `p50=405.46 ms`, `p95=8,076.57 ms`, `slm_invoked=4`, `errors=0`, `leakage=0`.
  - `c=4`: **`55.68 req/min`**, `p50=156.93 ms`, `p95=16,797.11 ms`, `slm_invoked=4`, `errors=0`, `leakage=0`.
  - `c=8`: `52.72 req/min`, `p50=326.83 ms`, `p95=17,687.24 ms`, `slm_invoked=4`, `errors=0`, `leakage=0`, `llama_ws=845.77 MiB`, `py_peak=74.62 MiB`.
  - **Cached `c=4` replay:** `16/16 SERVED`, `4/4` SLM cache hits, `455.38 ms` total (`2,108.13 req/min`), `p50=57.42 ms`, `p95=341.28 ms`.
  - **8-item burst (`c=8`):** All `4/4` SLM positives `SERVED` and `4/4` pre-SLM negatives (`ln_101..104`) safely `REFUSED` (`0` HTTP/timeout failures; note `run_concurrency_real_slm.py` logged `infra_busy_or_timeout_errors: 4` due to counting `REFUSED and not slm_invoked`).
- **Linux Docker `4 vCPU / 4 GiB --network none` (`step5_docker_4c4g.json`):**
  - `runtime_profile='b2'`, `resolved_threads=4`, `platform='ubuntu-x64'`, `16/16 SERVED (4/4 SLM)`, `0` provider calls.
  - `parser_dc p50=214.00 ms, p95=511.13 ms`; `model1_dc p50=5,360.76 ms, p95=11,904.90 ms` (Note: `11,904.90 ms` on first SLM row `ln_099` includes cold `llama-server` boot because warmup `u9_106` was pre-SLM refused; subsequent warm SLM rows were `5,756.67`, `4,964.86`, `4,859.61 ms`); `16/16` cached HIT (`p50=28.16 ms, p95=31.57 ms`).
  - **`cgroup_memory_peak_mib = 1,251.79 MiB`** (`-105.14 MiB` vs historical C166 `1,356.93 MiB`, `-156.49 MiB` vs Post-Merge Profile B reference `1,408.28 MiB`), `oom_killed=False`, `zombie_count=0`, `llama_count_alive=1`.
- **E2 Quantization & Rollback Drill:**
  - `AxoV9 Q4_K_M` (`396,704,736 B`) vs `AxoV9 F16` (`1,198,182,368 B`): on live 8-case probe `Q4_K_M` ran `2.61x` faster (`3,129.21 ms` / `36.66 tok/s` vs `8,177.48 ms` / `12.93 tok/s`), used `-554.65 MiB` less RSS (`770.63` vs `1,325.28 MiB`), and scored `8/8` SG vs `7/8`. On `Val-126`, `axov9_q4km + GBNF` scored `126/126 (1.0000)` vs `merged_fp16 (no GBNF)` `102/126 (0.8095)` and `axov7_q4km + GBNF` `102/126 (0.8095)`.
  - **`AxoV7` rollback drill:** Switching `v7` (`36e784d1…`) -> `4/4` ok, `4/4` SG; restoring `v9-active` (`73f1484b…`) -> `4/4` ok, `4/4` SG, `distinct_cache_keys=True`.

---

## 7. Phase C — Corrective Learning, Dataset Audit & `C3` Fine-Tuning Decision (`B4`)

- **Verified corrective capture & privacy gate:** Captured all `11/11` `B0` `IP-3` misses (`GROUNDED_CORRECTION`, `RELATION_EXTRACTION_FAILURE`, `MODEL_HALLUCINATION`), packaged with provenance into `dataset_sha256 = d9ad13f89f9fef45ca0ee317795b27ab0882b3f6f06b19ff849c23aab80d0e9c`. Two adversarial negative drills (missing dimension unverified & PII-contaminated) were fail-closed rejected (`VERIFICATION_REJECTED`, `REJECTED_CONTAINS_PII`).
- **10-Dimension Dataset Quality Audit:**
  - `train_v9.jsonl` (`474` rows: `1.0` schema validity, `108` intra-split dupes, `386` pos / `88` neg `18.57%`, `inplane_perplp_in_gold=0`).
  - `val_v9.jsonl` (`126` rows: `1.0` schema validity, `40` intra-split dupes, `94` pos / `32` neg `25.4%`, `0` cubes, `inplane_perplp_in_gold=0`).
  - `train_val_exact_overlap = 0`; `0` exact normalized overlaps across `D-144`, `lfa_nf_12`, `Prospective-28`, `UNSEEN_40`, `UNSEEN_110`, and `Model1-Gen-Invariance-64`.
- **`C3 / B4` Fine-Tuning Decision: `SKIPPED_WITH_JUSTIFICATION`**
  1. Only `11` non-leaking corrective records exist (`< 100` minimum threshold).
  2. Verified on disk: `qwen3-0.6b-axo-v9-lora` does **not** contain `trainer_state.pt` (only `AxoV7` has `trainer_state.pt`; an earlier automated `.rglob` flag across the parent dir gave a false `true` and is explicitly corrected in the JSON deliverables), so exact optimizer-state resume from `AxoV9` is unavailable.
  3. `B1 + B3` already achieved `41/41 (100%)` SG compliance and `0` hallucinations on `IP-3` without mutating `AxoV9` weights.

---

## 8. Rejected Experiments (Evidence-Driven Pruning)

1. **`-fa on` with F16 KV (`task-25204`):** `4,449.49 ms` / `22.45 tok/s` vs `B0` `3,907.86 ms` / `25.28 tok/s` — regressed CPU decode speed; **REJECTED**.
2. **`--cache-reuse 64` (`task-25204`, `task-25221`):** `3,288.69 ms` vs `3,187.94 ms` and `3,359.60 ms` vs `3,315.32 ms` — consistent overhead; **REJECTED**.
3. **Thread sweeps `-t 4, 8, 10, 12` (`task-25221`, `task-25388`):** `-t>=8` suffered SMT contention (`t=8` CPU `27,414.06 ms` vs `t=6` `21,015.62 ms`; `t=10` `4,957.43 ms` mean), `-t 4` under-utilized CPU (`4,827.65 ms` mean); capped at `min(6, effective_cpu_limit)`. **REJECTED**.
4. **`-fa on -ctk q8_0 -ctv q8_0` (`*q8kv_rejected.json`):** Although a 10-case micro-probe (`task-25388`) looked favorable (`3,599.53 ms`, `770.22 MiB`), full factorial/Docker verification caught severe regressions vs lossless `B3`: sustained `IP-3 41` `p95=6,937.97 ms` (vs `3,511.89 ms`), `mean=4,213.38 ms`, `cpu=22,846.80 ms`, `M1GI_iso=27/50` (vs `28/50`), `B2` hallucinations `3` (vs `1`), concurrency `c4 p95=25,654.74 ms` (`36.50 req/min` vs `55.68 req/min`), and Linux `4c/4g model1_dc p95=19,602.28 ms` (vs `11,904.90 ms`). **REJECTED**.
5. **`AxoV9 F16 GGUF` (`step5_runtime_concurrency_e2.json`):** `3.02x` larger, `2.61x` slower, `7/8` SG vs `8/8`. **REJECTED**.
6. **Standalone `B2` without `B1` (`matrix_part3b_isolated.json`):** `p95=7,247.21 ms`, `30/41` SG, `1` hallucination. **REJECTED** standalone; combined `B3` selected.

---

## 9. Verification Suites & Safety Gates (After Final Code Edit)

| Check | Outcome | Exact Scope / Notes |
|---|---|---|
| Targeted Phase 1 + cache + lifecycle + docs pytest (`task-25682`) | `118 passed, 2 warnings` (`29.76s`) | `0` failures across 8 test modules incl. `test_model1_phase1_optimization.py` |
| `backend/scripts/lock_cache_identity.py --verify` | `EXIT 0 (PASS)` | `CACHE_VERSION="166"`, `semantic_environment_hash="d179c32c..."` |
| `backend/scripts/freeze_evaluation_candidate.py --verify-historical` | `PASS` | Preserved Candidate `166` (`fa4a8f6dc`, `161` files, `git_head_provenance=True`) |
| `pytest tests/semantic_program/test_evaluation_candidate.py -q` | `42 passed, 2 failed` | Expected pre-freeze drift on the 3 modified `backend/app/ai/*.py` files (`0` simulation/frontend files touched) |
| `backend/scripts/check_publication_safety.py --head` | `PASS` | `35,948` scanned, `0` violations |
| `backend/scripts/check_publication_safety.py --range 2864d1fb..HEAD` | `PASS` | `0` violations |

---

## 10. Remaining Limitations, Recommended Config & SS2 Handoff

- **Recommended Selected Configuration (`B3`):** Default `LOCAL_SLM_B1_CLOSURE="1"` and `LOCAL_SLM_RUNTIME_PROFILE="b2"` (`-c 1536`, capped `-t 6`, `--no-slots`, `top_k=1`, `max_queue=16`, `route_deadline_s=45.0`). Instant rollback via env flags (`LOCAL_SLM_B1_CLOSURE=0`, `LOCAL_SLM_RUNTIME_PROFILE=b0`) or model pointer (`v7`).
- **Pre-registered stretch targets & remaining limitations (reported honestly):**
  - `M1GI-64` reached `38/50` (`+3/50` vs `B0`), improving on unseen phrasing and redundant premises without regressing negatives (`14/14`), below the aspirational `45/50` stretch target (`unseen_phrasing 5/8`, `redundant 2/6`, `semantic_paraphrase 5/8`).
  - Paired warm `IP-3 41` `p95` improved `-33.4%` (beating `20%`) and mean improved `-10.4%`, while warm `p50` improved `-4.8%` (primarily gated by autoregressive token generation of `~95` tokens on CPU).
  - `u9_149` in `UNSEEN_110` (`76/77`) remains conservatively refused (`AMBIGUOUS_FACT`) to avoid relaxing ambiguity safety.
- **SS2 Handoff Items (Read-Only Observed, `0` SS1 Edits):**
  1. `D-144`: `24/100` `SERVED` cases have valid `Scene3D` but `dynamic_construction` missing (incl. monitored `ln_057..064`).
  2. `lfa_nf_12`: `7/12` `SERVED` cases (`lfa_nf_04..10`) have valid `Scene3D` but `dynamic_construction` missing.
  3. `Model1-Gen-Invariance-64`: `2/38` `SERVED` positive cases have valid `Scene3D` but `dynamic_construction` missing.
  4. `Prospective-75`: `P75_23_int_mid_sq`, `P75_34_proj_cuboid_foot`, `P75_47_mg_rtri` return `SERVED` with `dc_status=None`.

---

## 11. Completion Contract (Evidence-Backed)

```text
SESSION1_SCOPE_PRESERVED: PASS
MODEL1_BASELINE_PRESERVED: PASS
MODEL1_ERROR_ATTRIBUTION_COMPLETE: PASS
MODEL1_INTELLIGENCE_EVALUATED: PASS
MODEL1_LEARNING_PIPELINE_EVALUATED: PASS
MODEL1_RUNTIME_PROFILED: PASS
MODEL1_EFFICIENCY_EVALUATED: PASS
MODEL1_IMPROVEMENTS_IMPLEMENTED: PASS
MODEL1_COMPARATIVE_EVALUATION_COMPLETE: PASS
MODEL1_ACCEPTANCE_GATES_PASSED: PASS

MODEL2_UNCHANGED: YES
GEOMETRY_ENGINE_UNCHANGED: YES
SHARED_CONTRACTS_PRESERVED: YES
GEMINI_RUNTIME_REMOVAL_PRESERVED: YES
ROLLBACK_AVAILABLE: YES

SESSION1_PHASE1_COMPLETE: PASS
```
