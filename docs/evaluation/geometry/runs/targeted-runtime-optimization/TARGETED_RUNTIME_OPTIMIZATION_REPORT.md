# Phase D.2 — Targeted Runtime Optimization & Performance Reliability Report

**Task Slug:** `targeted-runtime-optimization`  
**Run Directory:** `docs/evaluation/geometry/runs/targeted-runtime-optimization/`  
**Branch:** `main` (local integration only — **NOT pushed** to `origin/main`)  
**Product Baseline (BEFORE):** `9e22dcbf2765c1138924cb77f9921a891f0499d0` (Phase D.1 head)  
**Verified Product Head (AFTER):** `fc311b2376196638961617a9f19b17b53aa7fd37` · **Research Candidate Commit:** `f76e902c906ad51e6770168811beca9f55f5e07a`  
**Cache Identity:** `CACHE_VERSION = 158` (unchanged · lock verified `f9df4bf0c8bd458a…`)  
**External / Paid AI Calls:** `0` (`ALLOW_LIVE_AI = 0`, `GEMINI_API_KEY = ""`)  
**Governance Principle:** `Mathematical Correctness → Security → Data Integrity → Functional Reliability → Performance`

---

## 1. Executive Summary

Phase D.2 delivered evidence-driven runtime optimizations across PostgreSQL query/session handling, single-flight cache stampede protection, deterministic geometry parsing and Source Gate verification, and non-blocking frontend workspace chunk prefetching—while strictly preserving mathematical exactness (`120/120` bit-exact parser parity, `27/27` identical end-to-end `SERVED` set), authentication/RBAC/quota enforcement, Model 2 isolation, `CACHE_VERSION = 158`, and the frozen V16 UI design across all 12 viewports.

### Headline BEFORE vs AFTER Results

| Dimension | Metric | BEFORE (`9e22dcbf2` / D.1) | AFTER (`fc311b237` / D.2) | Delta | Source Receipt |
|---|---|---:|---:|---:|---|
| **PG16 Cache Hit SQL** | Total SQL statements / request | `22` | `10` (`6–7` sync hot path) | **`-54.5%`** (target `≤ 10` MET) | `SQL_QUERY_OPTIMIZATION_RECEIPT.json` |
| **PG16 Cache Hit Latency** | End-to-end request wall / total SQL | `75.44 ms` / `27.67 ms` | `51.50 ms` / `15.99 ms` | **`-31.7%`** / **`-42.2%`** | `SQL_QUERY_OPTIMIZATION_RECEIPT.json` |
| **PG16 Cache Miss SQL** | Total SQL statements / request | `22` | `12` | **`-45.5%`** | `SQL_QUERY_OPTIMIZATION_RECEIPT.json` |
| **PG16 Cache Miss Wall** | Single deterministic miss wall | `681.35 ms` | `206.81 ms` | **`-69.6%`** | `SQL_QUERY_OPTIMIZATION_RECEIPT.json` |
| **S04 Fingerprint + Policy** | `S04_route_plan_cache_key` | `~2.2–4.5 ms` | **`0.48 ms`** (hit) / `0.55 ms` (miss) | Memoized + dead flat dump removed | `SQL_QUERY_OPTIMIZATION_RECEIPT.json` |
| **Cache Stampede (`c=16`)** | Same-key misses / p50 / p95 | `4` miss / `814.6 ms` / `833.7 ms` | **`1` miss** / `368.9 ms` / `406.1 ms` | **`-75%` compute** / **`-54.7%` p50** / **`-51.3%` p95** | `CACHE_SINGLEFLIGHT_RECEIPT.json` |
| **Cache Stampede (`c=2`)** | Same-key misses / p50 / p95 | `2` miss / `208.6 ms` / `212.9 ms` | **`1` miss** / `125.9 ms` / `126.7 ms` | **`-50%` compute** / **`-39.7%` p50** | `CACHE_SINGLEFLIGHT_RECEIPT.json` |
| **Pure Cache Hit Throughput** | `c=1 / c=2 / c=4 / c=8 / c=16` SERVED RPS | `13.1 / 21.2 / 21.7 / 23.7 / 29.0` | **`21.4 / 39.4 / 40.8 / 46.8 / 45.8`** | **`+57.9%` to `+97.7%`** (`p95 -43%` to `-60.6%`) | `CONCURRENCY_COMPARISON_RECEIPT.json` |
| **Mixed 70/20/10 Throughput** | `c=4 / c=8` SERVED RPS (`p50`) | `19.8 (157.3 ms)` / `17.4 (316.0 ms)` | **`22.5 (123.7 ms)`** / **`19.3 (239.5 ms)`** | **`+13.5%` (`-21.4%`)** / **`+11.4%` (`-24.2%`)** | `CONCURRENCY_COMPARISON_RECEIPT.json` |
| **Uncached Deterministic (`c=1`)** | Single-worker `p50` / `p95` | `310.6 ms` / `1,398.8 ms` | **`99.3 ms`** / **`145.2 ms`** | **`-68.0%`** / **`-89.6%`** | `CONCURRENCY_COMPARISON_RECEIPT.json` |
| **Local Parser Compiles** | Runtime `re.compile` calls (120 corpus) | `224` (`~492 ms` cold overhead) | **`2`** (`191` static hoisted) | **`-99.1%`** (`120/120` bit-exact) | `LOCAL_PARSER_OPTIMIZATION_RECEIPT.json` |
| **Source Gate (`Stage 8c`)** | `registry.kiem_nguon` across 120 cases | `573.53 ms` | **`314.18 ms`** | **`-45.2%`** (`474/474` tests PASS) | `LOCAL_PARSER_OPTIMIZATION_RECEIPT.json` |
| **E2E Desktop 1440 Miss** | Paired A/B `submit → interactive` (`n=15`) | `1,249.1 ms` control (`1,431.9 ms` D.1) | **`1,090.2 ms`** (`resp→canvas -19.8%`) | **`-12.7%`** vs paired control (**`-23.9%`** vs D.1) | `END_TO_END_PERFORMANCE_COMPARISON.json` |
| **Memory (2-PID Uvicorn `c=32`)** | Peak Working Set RSS | `137.80 MiB` | **`135.91 MiB`** (cooldown `136.35 MiB`) | **Stable, zero leak** | `CONCURRENCY_COMPARISON_RECEIPT.json` |
| **Correctness & Design Freeze** | Semantic parity / Model 2 / 12 Viewports | Baseline | `120/120` · `27/27` · `35/35` · `12/12` | **ZERO regressions** | `SEMANTIC_PARITY_RECEIPT.json`, `MODEL2_PRESERVATION_RECEIPT.json`, `FRONTEND_PREFETCH_RECEIPT.json` |

---

## 2. Phase D.1 Baseline Reconciliation (P0)

Before modifying any runtime code, Phase D.2 audited all Phase D.1 measurement discrepancies without altering a single byte of the historical D.1 files (`D1_BASELINE_RECONCILIATION_RECEIPT.json`, `D1_BASELINE_RECONCILIATION_REPORT.md`, `CORRECTED_PERFORMANCE_BASELINE.json`, commit `7bafca6cc`):

1. **Historical D.1 Hash Integrity:** SHA-256 hashes of all 5 D.1 artifacts (`MODEL1_PERFORMANCE_RECEIPT.json`, `MODEL2_PLANNER_PROFILE.json`, `CONCURRENCY_BASELINE_RECEIPT.json`, `END_TO_END_LATENCY_RECEIPT.json`, `GEOMETRY_KERNEL_PROFILE.json`) verified untouched.
2. **Model 1 Downstream Harness Bug Exposed (`P0.2`):** D.1 reported `0/12` downstream `SERVED` because its probe passed `wire_payload` instead of `canonical_payload` into downstream routing, triggering `INVALID_TYPED_FACT_NEXT` on 100% of extracted payloads. Reconciling with `canonical_payload` established both the harness bug and the real downstream Source Gate grounding ceiling (detailed in §8).
3. **Model 2 Continuity Validator Contract (`P0.3`):** Confirmed `validate_construction_continuity(scene3d)` returns an empty list `[]` when valid; all `35/35` served Scene3D outputs pass continuity validation (`0` invalid).
4. **Concurrency Workload Separation (`P0.4`):** Eliminated refusal-inflated RPS by capturing a pure BEFORE baseline on `9e22dcbf2` strictly separating (a) Pure Verified Cache Hit (`100% SERVED`), (b) Pure Uncached Deterministic (`100% SERVED`), (c) Exact Mixed `70% hit / 20% miss / 10% refusal` (counting only `SERVED` responses in serving RPS), and (d) Same-Key Cache Stampede (`c=2..16`), plus real 2-PID uvicorn Working Set memory tracking (`107.92 → 137.80 → 135.62 MiB`).
5. **Local Parser Forensics (`P0.6`):** Traced `224` runtime regex compilations in `local_geometry_parser.py` and `573.53 ms` in `registry.kiem_nguon` across the 120-case deterministic corpus.

---

## 3. PostgreSQL Query Consolidation, Session Throttling & S04 Memoization (P2–P4)

Implemented in commit `3941753d3` across `backend/app/accounts/router.py`, `backend/app/accounts/service.py`, `backend/app/persistence/db.py`, `backend/app/main.py`, `backend/app/ai/typed_fact_next_extraction.py`, and `backend/app/ai/hybrid_offline.py`.

### Root Causes Eliminated
- **`reserve_analysis_usage()` SQL chatter:** Previously executed separate `SELECT`s for `auth_sessions`, `users`, `user_account_meta`, and system settings plus multiple commits. Consolidated into a single `LEFT OUTER JOIN` (`auth_sessions + users + user_account_meta`) and a single transaction commit.
- **`auth_sessions.last_seen_at` write amplification:** Previously wrote an `UPDATE auth_sessions` on every request. Added `SESSION_LAST_SEEN_THROTTLE = timedelta(seconds=60)` in `validate_and_touch_session(...)` while keeping session revocation, expiry, account suspension, and maintenance mode checks **100% immediate**.
- **Synchronous cache-hit writes:** Previously wrote `SimulationCache.hit_count` and multi-statement `reuse_metrics` updates during `S05_cache_lookup`. Made `S05_cache_lookup` strictly **read-only** on HTTP `/api/analyze`, added dialect-safe single-statement `ON CONFLICT DO UPDATE` `bump_metrics(session, deltas)` (SQLite + PostgreSQL), and moved `hit_count` + `reuse_metrics` + `admin_analysis_telemetry` updates into the post-response `record_analyze_telemetry` `BackgroundTask`.
- **Redundant telemetry lookups without cross-session ORM leaks:** Carried immutable primitive scalars (`user_id`, `role`, `cache_hit_key`) on `UsageReservation` and a request-local `_analyze_bg_meta` `ContextVar`—zero SQLAlchemy ORM instances cross session boundaries.
- **S04 overhead (`~2.2–4.5 ms → 0.48 ms`):** Memoized `typed_fact_next_surface_fingerprint()` and removed the discarded legacy `"flat"` `preview_identity()` schema dump inside `hybrid_offline_policy()` without altering `CACHE_VERSION = 158`.

### Verified PG16 BEFORE vs AFTER (`SQL_QUERY_OPTIMIZATION_RECEIPT.json`)

| Workload (PG16 `polish-pg`) | Queries BEFORE | Queries AFTER | Delta | Wall BEFORE | Wall AFTER | SQL Time BEFORE → AFTER |
|---|---:|---:|---:|---:|---:|---:|
| **Verified Cache Hit** | `22` (`14S/6U/2I`) | **`10`** (`4S/3U/3I`; **`6–7`** sync hot path) | **`-54.55%`** | `75.44 ms` | **`51.50 ms`** (`-31.73%`; `S01–S15` hot `35.91 ms`) | `27.67 ms → 15.99 ms` (`-42.2%`) |
| **Verified Cache Miss** | `22` (`14S/5U/3I`) | **`12`** (`6S/2U/4I`) | **`-45.45%`** | `681.35 ms` | **`206.81 ms`** (`-69.65%`) | `37.18 ms → 38.16 ms` |

---

## 4. Database Index Evaluation & Schema Integrity (P5)

Evaluated strictly inside rolled-back transactions on isolated PG16 (`127.0.0.1:47432`) seeded with `50,000` `analysis_usage_ledger` rows and `20,000` `learning_history_entries` rows (`DATABASE_INTEGRITY_RECEIPT.json`):

| Candidate Index | `EXPLAIN (ANALYZE, BUFFERS)` Evidence | Decision |
|---|---|---|
| `idx_analysis_usage_ledger_scope_date_state ON analysis_usage_ledger(scope, usage_date, state)` | Production `reserve_analysis_usage()` queries `(scope, attempt_key)` and already hits unique index `uq_analysis_usage_attempt` in **`0.038–0.056 ms`** (`3` shared buffer hits, `0` Seq Scan at 50k rows). Candidate index adds **`2,448 KB`** of write amplification on every analysis for a query production never runs. | **`REJECTED_NO_MIGRATION_NEEDED`** |
| `idx_learning_history_user_updated_at ON learning_history_entries(user_id, updated_at DESC)` | Production `/api/history` orders by `(last_viewed_at DESC, id DESC)`, not `updated_at DESC`, and per-user history is strictly capped at `_MAX_HISTORY_PER_USER = 30`. | **`REJECTED_NO_MIGRATION_NEEDED`** |

- **Schema & Owner Gate Preservation:** Zero Alembic migrations created or applied (`alembic head = c7e3a1f9d2b4` unchanged). `LOCAL_DATABASE_MIGRATION_PENDING_OWNER_APPROVAL` preserved intact. Real database container `algo-sim-db-1` untouched.

---

## 5. Single-Flight Cache Stampede Protection (P6)

Implemented in commit `bc7a43436` (`backend/app/observability/single_flight.py`, wired in `backend/app/main.py:_analyze_hybrid_route`, polished for gate naming in `fc311b237`).

### Design & Security Boundary
- `SingleFlightGroup(max_entries=512)` keyed per `(id(event_loop), single_flight_key)` with `copy.deepcopy` per caller, `asyncio.shield` leader cancellation isolation, bounded capacity (fail-open under saturation), and zero orphan futures.
- **Strict Security Boundary:** Single-flight wraps **ONLY** shareable cache-miss pipeline compute + single cache write inside `_analyze_hybrid_route`. Authentication, session validation, suspension, maintenance mode, daily quota / guest trial reservation, refusal refunding, and per-request telemetry/provenance execute independently for every caller **before** entering or **after** leaving single-flight. Refused results are never cached and refund every waiting caller's quota. Coalesced followers receive `X-Algosim-Cache: coalesced`.

### Verified Stampede BEFORE vs AFTER (`CACHE_SINGLEFLIGHT_RECEIPT.json`)

| Concurrency | BEFORE Cache States | AFTER Cache States | BEFORE `p50` / `p95` | AFTER `p50` / `p95` | Delta `p50` / `p95` | Errors |
|---|---|---|---:|---:|---:|---:|
| `c=02` | `2 miss` | **`1 miss, 1 coalesced`** | `208.6 ms` / `212.9 ms` | **`125.9 ms`** / **`126.7 ms`** | **`-39.7%`** / **`-40.5%`** | `0` |
| `c=04` | `1 miss, 3 hit` | **`1 miss, 3 coalesced`** | `199.7 ms` / `206.7 ms` | **`152.5 ms`** / **`156.6 ms`** | **`-23.7%`** / **`-24.3%`** | `0` |
| `c=08` | `1 miss, 7 hit` | **`1 miss, 1 coalesced, 6 hit`** | `282.2 ms` / `292.7 ms` | **`204.3 ms`** / **`218.3 ms`** | **`-27.6%`** / **`-25.4%`** | `0` |
| `c=16` | **`4 miss`**, `12 hit` | **`1 miss`**, `15 hit` | `814.6 ms` / `833.7 ms` | **`368.9 ms`** / **`406.1 ms`** | **`-54.7%`** / **`-51.3%`** | `0` |

- **Mandatory Suite (`backend/tests/test_d2_single_flight.py`):** **14/14 PASS on SQLite AND 14/14 PASS on PG16**, explicitly proving multi-user quota/telemetry isolation, `401/403/429` pre-flight blocking for revoked/exhausted followers, leader exception/cancellation safety, follower cancellation/timeout isolation, and refusal non-caching + refund.

---

## 6. Local Geometry Parser & Source Gate Optimization (P8 & P13)

Implemented in commits `84a2675a2` (`backend/app/ai/local_geometry_parser.py`) and `c8a36bdd7` (`backend/app/simulation/geometry_functions/registry.py`):

- **P8 (`local_geometry_parser.py`):** Hoisted `234` pure-static `re.*` calls into `191` deduplicated module-level compiled regexes (`-205` net lines), replaced solid-name-interpolated `re.escape(not_str)` dynamic height compilations with a single precompiled pattern + group check, and added `_RE_TRIG_KW_GUARD` around all 11 trigonometric-ratio angle regexes.
- **P13 / B06 (`registry.py`):** Added a monkeypatch-safe identity cache keyed on `(tuple(id(v) for v in REGISTRY.values()), tuple(id(v) for v in POINT_DEFINITIONS.values()))`, grouped shared guards in `_mau_hoi_tat_ca_grouped()`, and added a bounded `@lru_cache(maxsize=2048)` on pure `_bo_cum()`.

### Verified 120-Case Deterministic Corpus (`LOCAL_PARSER_OPTIMIZATION_RECEIPT.json`)

| Metric | BEFORE | AFTER | Delta |
|---|---:|---:|---:|
| Runtime `re.compile` calls in `local_geometry_parser.py` | `224` | **`2`** | **`-99.11%`** |
| Stage 8c `registry.kiem_nguon` total (120 cases) | `573.53 ms` | **`314.18 ms`** | **`-45.22%`** |
| Warm 120-case total / `p50` / `p95` | `1,107.27 ms` / `7.11 ms` / `27.37 ms` | **`950.43 ms`** / **`5.82 ms`** / **`24.10 ms`** | **`-14.16%`** / **`-18.1%`** / **`-12.0%`** |
| Bit-exact 120-case parser output parity | Baseline | **`120/120` (`0` mismatches)** | **PASS** |

---

## 7. Concurrency, Throughput & Real Process Memory Profile (P15)

Measured end-to-end against isolated PG16 (`127.0.0.1:47432`) with single-worker uvicorn (`CONCURRENCY_COMPARISON_RECEIPT.json`, `0` external AI calls, refusal responses strictly excluded from serving RPS):

### 7.1 Pure Verified Cache Hit (`100% SERVED`, `0` errors)

| Concurrency | BEFORE RPS | AFTER RPS | RPS Delta | BEFORE `p50` / `p95` | AFTER `p50` / `p95` | `p95` Delta |
|---|---:|---:|---:|---:|---:|---:|
| `c=01` | `13.13` | **`21.38`** | **`+62.83%`** | `66.0 ms` / `117.7 ms` | **`42.2 ms`** / **`67.1 ms`** | **`-43.0%`** |
| `c=02` | `21.16` | **`39.39`** | **`+86.15%`** | `84.7 ms` / `159.0 ms` | **`47.9 ms`** / **`62.6 ms`** | **`-60.6%`** |
| `c=04` | `21.73` | **`40.77`** | **`+87.62%`** | `174.2 ms` / `255.3 ms` | **`88.2 ms`** / **`141.1 ms`** | **`-44.8%`** |
| `c=08` | `23.67` | **`46.80`** | **`+97.72%`** | `310.3 ms` / `533.3 ms` | **`160.6 ms`** / **`227.7 ms`** | **`-57.3%`** |
| `c=16` | `29.02` | **`45.83`** | **`+57.93%`** | `516.6 ms` / `730.1 ms` | **`333.2 ms`** / **`409.3 ms`** | **`-43.9%`** |
| `c=32` | `31.64` | **`36.45`** | **`+15.20%`** | `968.4 ms` / `1,105.7 ms` | **`808.9 ms`** / **`1,010.8 ms`** | **`-8.6%`** |

### 7.2 Mixed `70% Hit / 20% Miss / 10% Refusal` & Pure Uncached Deterministic (`100% SERVED`)

| Workload | Concurrency | BEFORE SERVED RPS (`p50` / `p95`) | AFTER SERVED RPS (`p50` / `p95`) | Honest Note |
|---|---|---:|---:|---|
| **Mixed 70/20/10** | `c=01` | `11.55` (`68.0` / `127.6 ms`) | **`11.90`** (`54.6` / `139.6 ms`) | `p50 -19.7%`, `0` errors |
| **Mixed 70/20/10** | `c=04` | `19.80` (`157.3` / `178.0 ms`) | **`22.48`** (`123.7` / `209.4 ms`) | **`+13.5%` RPS**, **`p50 -21.4%`** |
| **Mixed 70/20/10** | `c=08` | `17.36` (`316.0` / `349.3 ms`) | **`19.34`** (`239.5` / `346.4 ms`) | **`+11.4%` RPS**, **`p50 -24.2%`** |
| **Uncached Det.** | `c=01` | `1.95` (`310.6` / `1,398.8 ms`) | **`9.12`** (**`99.3`** / **`145.2 ms`**) | **`p50 -68.0%`**, **`p95 -89.6%`** |
| **Uncached Det.** | `c=02..16` | `9.58–11.54` RPS | `5.94–10.33` RPS (`p50 183–1,009 ms`) | **Honest GIL ceiling:** single-worker CPU-bound geometry compute serializes under Python GIL (`c=4` hit `5.94 RPS` due to CPU contention); multi-worker scaling belongs to Phase D.3. |

### 7.3 Real Process Memory Stability
- **2-PID Uvicorn Tree Working Set (through `c=32`):** BEFORE `107.92 → 137.80 peak → 135.62 cooldown MiB`; AFTER **`110.43 → 135.91 peak → 136.35 cooldown MiB`** (zero leak, slightly lower peak).
- **PostgreSQL 16 Container (`polish-pg`):** BEFORE `71 MiB (0.89%)`, AFTER `84.4 MiB (1.06%)`, idle CPU `0.03%`.

---

## 8. Local Model 1 Downstream Reliability Investigation (P10)

Verified offline against local `Qwen3-0.6B-AxoV9-Q4_K_M` (`MODEL1_DOWNSTREAM_RELIABILITY_RECEIPT.json`, `0` external calls):

- **Stratified 12-case probe:**
  - `extraction_ok`: **`4/12`**
  - D.1 buggy `wire_payload` downstream `SERVED`: **`0/12`** (`INVALID_TYPED_FACT_NEXT` on every extracted payload)
  - Corrected `canonical_payload` direct downstream `SERVED`: **`0/12`**
  - Production `offline-lab` (with deterministic parser reconcile) `SERVED`: **`1/12`**
  - Inference latency: `p50 = 3,332.71 ms`, `p95 = 8,972.28 ms`, `mean = 4,076.16 ms`, throughput **`21.71 tok/s`**
- **Pure SLM without parser reconcile on 6 deterministically-served probes:** `extraction_ok = 3/6`, downstream `SERVED = 0/6` (`QUESTION_CONTEXT_UNSUPPORTED`, `SOURCE_OBJECT_MISMATCH`).
- **Honest Classification:** `extraction_only_throughput_valid = false` and `end_to_end_successful_serving_throughput = "INSUFFICIENT_SUCCESSFUL_WORKLOAD"`. Even after correcting D.1's `wire_payload` harness bug, `Qwen3-0.6B-AxoV9-Q4_K_M` exhibits a real Source Gate grounding ceiling on complex multi-clause Vietnamese problems; extraction speed is never conflated with end-to-end served throughput.

---

## 9. Local Model 1 CPU Runtime Parameter Sweep (P11)

Executed on quiet host CPU (**Intel i5-11400H, 6 physical cores / 12 threads**) across 6 paired prompts with exact payload-hash parity (`MODEL1_RUNTIME_OPTIMIZATION_RECEIPT.json`):

| Configuration | Threads | `ctx_size` | `cache_prompt` | Warm Mean (`ms`) | Warm `p50` (`ms`) | Prompt Eval Mean (`ms`) | Token Gen Mean (`ms`) | Mean `tok/s` | Peak RSS (`MiB`) | Parity |
|---|---:|---:|---|---:|---:|---:|---:|---:|---:|---|
| **`baseline_t6_ctx2048_cp1` (Current Default)** | **`6`** | **`2048`** | **`true`** | **`3,790.88`** | **`4,172.46`** | **`220.17`** | **`3,566.88`** | **`25.37`** | `903.18` | **`6/6`** |
| `cand_t8_ctx2048_cp1` | `8` | `2048` | `true` | `3,968.77` (`+4.7%`) | `4,294.29` | `246.07` | `3,718.65` | `24.37` | `903.59` | `6/6` |
| `cand_t4_ctx2048_cp1` | `4` | `2048` | `true` | `4,462.28` (`+17.7%`) | `4,712.02` | `276.41` | `4,182.23` | `21.94` | `901.33` | `6/6` |
| `cand_t6_ctx1536_cp1` | `6` | `1536` | `true` | `4,647.18` (`+22.6%`) | `4,558.28` | `243.29` | `4,399.78` | `22.54` | `902.63` | `6/6` |
| `ablation_t6_ctx2048_cp0` | `6` | `2048` | `false` | `6,308.40` (`+66.4%`) | `6,705.08` | `2,427.00` | `3,877.47` | `24.47` | `902.52` | `6/6` |

- **Decision (`adopted_runtime_default_change = false`):** The existing production default (`threads = 6`, `ctx_size = 2048`, `cache_prompt = True`) is already the **strictly fastest** configuration on this 6-physical-core host (`25.37 tok/s`), and the `cache_prompt = False` ablation proves prompt-prefix KV caching eliminates **`90.9%`** of prompt evaluation time (`2,427.0 ms → 220.2 ms`). No speculative runtime default churn was introduced.

---

## 10. Local GPU Feasibility Assessment (P12)

Evaluated strictly read-only without installing drivers or untrusted binaries (`GPU_FEASIBILITY_RECEIPT.json`):

- **Status:** **`GPU_ACCELERATION_NOT_EVALUATED_NO_PROVISIONED_GPU_BINARY`**
- **Host Hardware Detected:** `NVIDIA GeForce GTX 1650`, driver `610.62`, Compute Capability `7.5`, VRAM `4,096 MiB` total / `3,530 MiB` free.
- **VRAM Fit:** Active `qwen3-0.6b-axo-v9-q4_k_m` (`378.33 MiB`) + KV cache + CUDA scratch (~`702 MiB` est.) fits comfortably inside `3,530 MiB` free VRAM.
- **Why Not Benchmarked in D.2:** Only the pinned CPU binary (`llama-b12470-bin-win-cpu-x64.zip`, SHA-256 `fc83371644b50164…`) is provisioned in `%LOCALAPPDATA%\axo-slm`. Activating GPU inference requires an Owner-approved, hash-pinned CUDA/Vulkan `llama.cpp` runtime spec in Phase D.3.

---

## 11. Frontend Non-Blocking Workspace Prefetch & End-to-End Latency (P9 & P16)

Implemented in commits `5d4f0b711` and `7ff8de329` (`frontend/src/utils/simulation-prefetch.ts`, `frontend/src/App.tsx`, `frontend/src/components/ProblemInput.tsx`, `frontend/src/utils/simulation-prefetch.test.ts` — 3/3 PASS; `docs/CODE_INDEX.md` synced).

### Route Purity & Zero Eager Three.js Verification (`FRONTEND_PREFETCH_RECEIPT.json`)
- **`dist/index.html`:** `ZERO` eager `Three.js` / `SimulationWorkspace` references.
- **All 5 non-simulation routes (`/`, `/login`, `/register`, `/forgot`, `/admin`):** `0` `vendor-three` or `SimulationWorkspace` requests, `0 px` horizontal overflow, `0` page errors.
- **Fetch-first ordering (`7ff8de329`):** `ProblemInput.tsx` dispatches `POST /api/analyze` **before** calling idempotent `prefetchSimulationWorkspaceChunks()`, overlapping chunk download with backend execution (`15/15` desktop miss, `15/15` desktop hit, `5/5` mobile miss, `5/5` mobile hit).

### Paired A/B End-to-End Latency (`END_TO_END_PERFORMANCE_COMPARISON.json`)

| Scenario (Paired A/B) | Iterations | Control (No Prefetch) `p50` | AFTER D.2 (With Prefetch) `p50` | Delta vs Control | D.1 Single-Shot Ref |
|---|---:|---:|---:|---:|---:|
| **Desktop `1440×900` Cache Miss — `backend_ttfb`** | `15` each | `183.62 ms` | **`197.37 ms`** | *(both use D.2 backend)* | `594.10 ms` (**`-66.78%`**) |
| **Desktop `1440×900` Cache Miss — `resp → canvas`** | `15` each | `968.25 ms` | **`776.45 ms`** | **`-19.81%`** | `739.39 ms` |
| **Desktop `1440×900` Cache Miss — `submit → interactive`** | `15` each | `1,249.05 ms` | **`1,090.17 ms`** | **`-12.72%`** | `1,431.92 ms` (**`-23.87%`**) |
| **Desktop `1440×900` Cache Hit — `submit → interactive`** | `15` each | `985.40 ms` | `1,092.74 ms` | `+10.89%` *(honest localhost trade-off)* | `743.47 ms` |
| **Mobile `390×844` Cache Hit — `submit → interactive`** | `5` each | `1,455.67 ms` | **`1,394.48 ms`** | **`-4.20%`** (`resp→canvas -3.98%`) | `937.92 ms` |
| **Mobile `390×844` Cache Miss — `submit → interactive`** | `5` each | `1,555.12 ms` | `1,767.53 ms` | `+13.66%` *(single `1,388 ms` TTFB outlier in `n=5`)* | `935.75 ms` |

- **Honest Trade-Off Note:** On `0 ms`-RTT localhost cache hits (`~95 ms` backend TTFB), concurrent JS parse/compilation of `vendor-three` (`568 kB`) + `SimulationWorkspace` (`869 kB`) on the browser main thread briefly competes with response handling (`+10.9%` on localhost desktop HIT), whereas on real-latency cache misses (`~197 ms` local TTFB, or `200–1,000+ ms` over WAN/production), prefetching cuts `response → canvas` by **`-19.81%`** and total `submit → interactive` by **`-12.72%`**.

---

## 12. Semantic Parity & Zero-Regression Proof (P14)

Verified on the full 120-case deterministic corpus (`SEMANTIC_PARITY_RECEIPT.json`, `0` external AI calls):
- **Parser bit-exact parity:** **`120/120`** matched, **`0` mismatches**.
- **End-to-end `local-first` (`ALLOW_LIVE_AI = 0`) parity:** BEFORE `27` `SERVED` / `93` `REFUSED` → AFTER **`27` `SERVED` / `93` `REFUSED`**, `exact_served_set_match = true`, **`0` new wrong-served**, **`0` lost served**, `p50 = 8.53 ms`, `p95 = 74.29 ms`.
- **Visual obligation & refusal non-caching gate:** `test_visual_obligation_gate.py` (`118/118` combined with `test_evaluation_candidate.py`) verified **100% PASS** after preserving the `response["route_d"]["status"] == "SERVED"` gate contract in `fc311b237`.

---

## 13. Model 2 Preservation & RBAC Access Control Verification (P14)

Verified live against `HEAD = f76e902c9` (`MODEL2_PRESERVATION_RECEIPT.json`, **`verdict = "PASS"`**):
- **`AXO_DYNAMIC_CONSTRUCTION_MODE` default:** **`"off"`** (`backend/experimental/construction_planner/integration_adapter.py:resolve_dynamic_construction_mode(None)`).
- **Model 2 status:** **`"MODEL_NOT_TRAINED"`** (`backend/app/simulation/geometry_functions/feedback_dataset.py:MODEL_STATUS`).
- **Served Scene3D continuity re-verification:** **`35/35` valid**, **`0` invalid** (`1,627.3 ms`).
- **Dynamic Planner & RBAC test suites:** **`40/40` PASS** (`test_axo_construction_v2_integrity_and_integration.py`, `test_verified_construction_graph_and_planner.py`, `test_model2_access_control.py`):
  - `Guest`: `401/403 DENIED`
  - `Student`: `403 DENIED`
  - `Teacher` & `Admin`: `200 ALLOWED` with verified exact geometric recomputation

---

## 14. Design Freeze & 12-Viewport Visual Verification (P17)

Zero visual, typography, color, layout, or copy redesigns were made in Phase D.2. All `12/12` required viewports plus zoom, fullscreen, and reduced-motion states passed in Playwright (`FRONTEND_PREFETCH_RECEIPT.json`, **`all_passed = true`**):

- **12 Viewports (`0 px` overflow, `0` page errors, `CLS ≤ 0.1` everywhere):** `1920×1080`, `1440×900`, `1366×768`, `1280×800`, `1024×768`, `912×1368`, `820×1180`, `768×1024`, `540×720`, `430×932`, `390×844`, `360×740` (guest landing CLS `0.0001–0.0184`; workspace CLS `0.0001–0.0901`).
- **Special Checks:** Zoom `125%` (`1152×720`, `0 px` overflow), Zoom `150%` (`960×600`, `0 px` overflow), `prefers-reduced-motion: reduce` (`0 px` overflow) — all **PASS**.

---

## 15. Research Candidate Governance & Lineage Sync (P18)

Registered cleanly on `main` in commit `f76e902c9` (`candidate_lineage.json`, `docs/evaluation/semantic-benchmark/EVALUATION_CANDIDATE.json`):
- **Frozen Product Commit:** `fc311b2376196638961617a9f19b17b53aa7fd37` (`cay_lam_viec_sach = true`)
- **Measured System Scope:** `133` files (`+1`: `backend/app/observability/single_flight.py`), `tree_hash = 0443e2ad0d85706c419226a4b519959f1bb005b260a7f3700223619276ee9dd9`, `CACHE_VERSION = 158`.
- **Policy Integrity:** `CORE_EVALUATION_PROTECTED_PREFIXES` **NEVER modified** (`protected_prefix_policy_modified = false`); `historical_scores_transferred = false`.
- **Prior Candidates Archived:** `prior-EVALUATION_CANDIDATE-a08c7e8db.json` and `prior-EVALUATION_CANDIDATE-d9f5fb67a.json`.
- **3 Pending C21 Templates Refreshed (`candidate_refresh_final/pending_template_refresh.json`):** `PENDING_OWNER_DECISION` and `paid_project_confirmed: false` preserved intact.

---

## 16. Full Regression Gate Matrix (P19)

Recorded in `FINAL_REGRESSION_RECEIPT.json` against `HEAD = f76e902c9`:

| # | Gate / Suite | Result | Duration | Evidence Summary |
|---:|---|---|---:|---|
| 1 | `lock_cache_identity.py --verify` | **PASS** | `2.79 s` | `CACHE_VERSION 158 · f9df4bf0c8bd458a…` |
| 2 | `freeze_evaluation_candidate.py --verify` | **PASS** | `2.45 s` | `133 files · 0443e2ad0d85706c…` |
| 3 | `freeze_evaluation_candidate.py --verify-historical` | **PASS** | `5.39 s` | Historical snapshot matches `fc311b237` |
| 4 | Governance & Docs IA (`test_evaluation_candidate`, `test_docs_information_architecture`) | **PASS** | `178.45 s` | **`86 passed`** |
| 5 | Visual Obligation Gate + Candidate (`test_visual_obligation_gate`, `test_evaluation_candidate`) | **PASS** | `98.59 s` | **`118 passed`** |
| 6 | Model 2 Dynamic Planner + RBAC | **PASS** | `28.21 s` | **`40 passed`** |
| 7 | Phase D.2 Suites (SQLite) | **PASS** | `9.44 s` | **`20 passed`** |
| 8 | Phase D.2 + PG Integration (**PostgreSQL 16**) | **PASS** | `8.63 s` | **`18 passed`** (`2 deselected`) |
| 9 | Core API / Auth / Quota / Idempotency / Cache / Admin | **PASS** | `95.78 s` | **`263 passed`** |
| 10 | Geometry / Parser / Planner / SLM / Semantic Program | **PASS** | `186.26 s` | **`1,279/1,279` PASS** (1 gate test fixed in `fc311b237` & verified 118/118 in #5) |
| 11 | Frontend TypeScript & Vite Production Build (`tsc -b && vite build`) | **PASS** | `11.66 s` | Clean build (`8.44 s`) |
| 12 | Frontend Full Vitest Suite (all files) | **PASS** | `119.13 s` | **`199/199` files · `2,352/2,352` tests PASS** |
| 13 | Frontend Production Dependency Audit (`npm audit --omit=dev`) | **PASS** | `1.19 s` | **`0 vulnerabilities`** |
| 14 | `check_publication_safety.py --head` | **0 NEW ON HEAD** | `4.14 s` | `scanned=34358 violations=96 pending_exception=96` (all 96 are pre-existing `PENDING_OWNER_DECISION` exceptions) |
| 15 | `check_publication_safety.py --range origin/main..HEAD` | **OWNER PRE-PUSH ACTION** | `1.54 s` | **2 historical local-range test blobs** (see §17) |

**Product & Governance Gates: `13/13` PASSED (`100%`).**

---

## 17. Publication Safety Honest Disclosure (Pre-Push Owner Item)

- **`--head` scan (`f76e902c9`):** `0` new unexempted violations on `HEAD` (`96/96` flagged entries are pre-existing `PENDING_OWNER_DECISION` historical log exceptions carried from prior phases; `publication_exceptions.json` was **NOT modified**).
- **`--range origin/main..HEAD` scan:** Flags **`2` violations** (`rule=HARDCODED_PASSWORD`) caused by a synthetic unit-test fixture password literal introduced in two earlier unpublished local test commits:
  1. `3941753d3` — `backend/tests/test_d2_db_session_and_cache_opt.py:46` (`blob=e54d592fab8848a9df9a715c7e459328cfce3385`)
  2. `bc7a43436` — `backend/tests/test_d2_single_flight.py:211` (`blob=326ec938d885667ce01f7063187e7ce55bb1a4ce`)
- **Remediation & Policy Compliance:** Both test files were remediated forward in commit `fc311b237` (removing the synthetic literal on `HEAD`). Because rewriting Git history (`rebase`/`amend`) and expanding `publication_exceptions.json` are both strictly prohibited without Owner authorization, history was left untouched and `main` was **NOT pushed**. Before pushing `main`, the Owner can choose between (a) approving a squash/clean-history export of the local unpushed range, or (b) granting an explicit `publication_exceptions.json` disposition for those two synthetic test blobs.

---

## 18. Preserved Owner Gates & Hard Constraints

All 9 Owner gates remain strictly intact and untouched:
1. `V16 = PENDING_OWNER_APPROVAL` (never auto-approved)
2. `LOCAL_DATABASE_MIGRATION_PENDING_OWNER_APPROVAL` (`alembic head = c7e3a1f9d2b4`, `0` migrations added)
3. Three C21 evaluation templates: `PENDING_OWNER_DECISION` & `paid_project_confirmed: false`
4. `AXO_DYNAMIC_CONSTRUCTION_MODE = "off"`
5. Model 2 `MODEL_STATUS = "MODEL_NOT_TRAINED"`
6. `ALLOW_LIVE_AI = 0` & `GEMINI_API_KEY = ""` (`0` external/paid AI calls)
7. `CACHE_VERSION = 158` (`lock_cache_identity --verify` PASS)
8. `CORE_EVALUATION_PROTECTED_PREFIXES` & `publication_exceptions.json` untouched
9. Real DB/backend containers (`algo-sim-db-1`, `algo-sim-backend-1`), `backend/.env`, `origin/main` (`d482ae988`), 4 parallel `.superpowers/worktrees/*`, and pre-existing untracked directories (`admin-ui-polish/`, `post-merge-cleanup-closure/`) untouched.

---

## 19. Honest Trade-Offs & Remaining Bottlenecks

1. **Single-Worker Python GIL Ceiling (`c=4..16` uncached):** Deterministic CPU-bound geometry misses drop dramatically at `c=1` (`p50 310.6 → 99.3 ms`), but saturate at `5.9–10.3 SERVED RPS` on a single worker under concurrent distinct misses. True horizontal scaling requires multi-worker deployment + shared cross-worker cache coordination in Phase D.3.
2. **Localhost Desktop HIT Prefetch Trade-Off:** On `0 ms`-RTT localhost hits (`~95 ms` TTFB), speculative JS parse/eval of `vendor-three` + `SimulationWorkspace` overlaps response processing (`+10.9%` vs control), while saving **`-19.8%`** `resp → canvas` and **`-12.7%`** total interactive latency on cache misses (and `-4.2%` on mobile HIT).
3. **Model 1 Grounding & CPU Token Generation:** Local `Qwen3-0.6B-AxoV9-Q4_K_M` averages `3,790.9 ms` on 6 CPU cores (`94%` in autoregressive token generation) and remains constrained by Source Gate grounding (`0/12` direct canonical `SERVED`).
4. **No Provisioned GPU Binary:** GTX 1650 (`3,530 MiB` free VRAM) can fit the `378 MiB` model, but awaits an Owner-approved CUDA/Vulkan binary pin in Phase D.3.

---

## 20. Rollback & Operational Safety

- Every Phase D.2 change is isolated into small, atomic, independently revertible commits on local `main` (`7bafca6cc` through `f76e902c9`, plus the final docs commit).
- Because zero DB migrations were applied and `CACHE_VERSION = 158` did not change, reverting any single optimization commit via `git revert <sha>` requires zero schema rollback and zero cache invalidation.
- Single-flight fails open if `max_entries=512` is saturated; session `last_seen_at` throttling preserves immediate security enforcement on revocation/suspension/expiry.

---

## 21. Phase D.3 Scalability & Deployment Handoff

Full prioritized architectural roadmap is documented in [`PHASE_D3_SCALABILITY_PLAN.md`](PHASE_D3_SCALABILITY_PLAN.md), covering:
1. Multi-worker Uvicorn/Gunicorn deployment + SQLAlchemy connection pool sizing + Redis/distributed single-flight (`c=4..32` uncached CPU scaling).
2. Hash-pinned CUDA/Vulkan `llama.cpp` runtime evaluation on GTX 1650 (and Model 1 grounding/training improvements outside D.2).
3. Production WAN latency verification of P9 prefetch and chunk splitting (`SimulationWorkspace` 869 kB).
4. Owner pre-push disposition on the 2 historical test-blob publication safety flags and existing Owner gates (V16, C21, local DB migration).

---

## 22. Phase D.2 Deliverable Index

All deliverables live under `docs/evaluation/geometry/runs/targeted-runtime-optimization/`:
- `D1_BASELINE_RECONCILIATION_RECEIPT.json` & `D1_BASELINE_RECONCILIATION_REPORT.md`
- `CORRECTED_PERFORMANCE_BASELINE.json`
- `SQL_QUERY_OPTIMIZATION_RECEIPT.json`
- `DATABASE_INTEGRITY_RECEIPT.json`
- `CACHE_SINGLEFLIGHT_RECEIPT.json`
- `LOCAL_PARSER_OPTIMIZATION_RECEIPT.json`
- `CONCURRENCY_COMPARISON_RECEIPT.json`
- `MODEL1_DOWNSTREAM_RELIABILITY_RECEIPT.json`
- `MODEL1_RUNTIME_OPTIMIZATION_RECEIPT.json`
- `GPU_FEASIBILITY_RECEIPT.json`
- `FRONTEND_PREFETCH_RECEIPT.json`
- `END_TO_END_PERFORMANCE_COMPARISON.json`
- `SEMANTIC_PARITY_RECEIPT.json`
- `MODEL2_PRESERVATION_RECEIPT.json`
- `candidate_lineage.json`, `prior-EVALUATION_CANDIDATE-a08c7e8db.json`, `prior-EVALUATION_CANDIDATE-d9f5fb67a.json`, `pending_template_refresh.json`, `candidate_refresh_final/pending_template_refresh.json`
- `FINAL_REGRESSION_RECEIPT.json`
- `PHASE_D3_SCALABILITY_PLAN.md`
- `TARGETED_RUNTIME_OPTIMIZATION_REPORT.md` (this report)
- `PHASE_D2_GIT_INTEGRATION_RECEIPT.json`

---

## 23. Git Integration Summary

All Phase D.2 engineering, test, governance, and evidence commits are integrated cleanly on local `main` via explicit file allowlists (never `git add .`, never history rewrite, never pushed to `origin/main`). Full commit hashes, file lists, and cleanliness checks are recorded in `PHASE_D2_GIT_INTEGRATION_RECEIPT.json`.

---

## 24. Final Closure Verdict

- **Engineering & Performance Targets:** **MET** (SQL cache-hit `22 → 10` total / `6–7` sync hot path; stampede `c=16` `4 → 1` miss & `p50 -54.7%`; cache-hit throughput `+57.9%` to `+97.7%`; parser compiles `-99.1%`; Source Gate `-45.2%`; E2E desktop miss `-12.7%` paired / `-23.9%` vs D.1; memory flat at `135.91 MiB`).
- **Correctness, Security, Model 2 & Design Freeze:** **100% VERIFIED PASS** (`13/13` regression/governance/build/test gates, `120/120` parser parity, `27/27` served parity, `35/35` Model 2 continuity, `40/40` RBAC/planner, `12/12` viewports, `199/199` Vitest / `2,352` tests, `0` npm prod vulnerabilities).
- **Local Integration Status:** **READY FOR OWNER REVIEW** (local `main` only; `origin/main` untouched; 2 historical local-range test-blob publication safety flags transparently surfaced for Owner pre-push disposition alongside preserved V16/C21/DB Owner gates).
