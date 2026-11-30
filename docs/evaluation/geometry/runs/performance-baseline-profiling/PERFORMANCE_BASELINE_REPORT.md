# Phase D.1 — Performance Baseline & Bottleneck Profiling Report

> **Task Slug:** `performance-baseline-profiling`
> **Run Directory:** `docs/evaluation/geometry/runs/performance-baseline-profiling/`
> **Branch:** Local `main` (NO push to `origin/main`, NO branch/worktree created)
> **Integrated Candidate:** `a08c7e8db` / `e5cef3703` (`CACHE_VERSION = 158`, `132` measured files, `tree_hash = c1441331996961cd…`, `core_evaluation_changed_vs_parent = []`)
> **AI & Budget Policy:** `ALLOW_LIVE_AI = 0` · External AI calls = `0` · Paid AI calls = `0` · Gemini Cloud = `NOT_MEASURED`
> **Design & Release Governance:** `V16 = PENDING_OWNER_APPROVAL` · Absolute Design Freeze (P1) preserved 100%

---

## 1. Environment & Hardware Baseline (P0 & P6)

| Component | Measured Specification |
| :--- | :--- |
| **Host CPU** | 11th Gen Intel(R) Core(TM) i5-11400H @ 2.70 GHz (6 physical / 12 logical cores) |
| **Host OS & RAM** | Windows 11 Pro `10.0.26100` · `16,163 MB` Total RAM (~`5,230 MB` available at start) |
| **Host GPU** | NVIDIA GeForce GTX 1650 (4 GB VRAM) + Intel UHD Graphics (1 GB) — **unused** by CPU-only `llama.cpp-b12470-win-cpu-x64` |
| **Python & Node** | Python `3.12.10` (`backend/.venv`, pure Python exact kernel — no `sympy`/`numpy`/`scipy`) · Node `v26.13.0` |
| **Preview Stack (Preserved)** | Frontend Vite dev `http://localhost:3000` + Docker `polish-backend` (`127.0.0.1:8000`, `Memory=0`, `NanoCpus=0`) + `polish-pg` (`postgres:16-alpine`, PostgreSQL `16.16`, `127.0.0.1:47432`) |
| **Untouched Real Resources** | `algo-sim-backend-1` (`Exited (0)`), `algo-sim-db-1` (`Exited (0)`), `backend/.env`, `origin/main` (`d482ae988`), 5 parallel worktrees |
| **Local SLM Artifact (Host)** | `qwen3-0.6b-axo-v9-q4_k_m` (`Qwen3-0.6B-AxoV9-Q4_K_M.gguf`, `396,704,736 B`, `sha256: 73f1484b08b97ed2…`) via `%LOCALAPPDATA%\axo-slm\runtime\llama.cpp-b12470-win-cpu-x64\llama-server.exe` |

---

## 2. Frontend Evidence Reconciliation, Mobile Tab Fix & CLS Closure (P2–P4)

### 2.1 Phase C.3 Evidence Reconciliation (`FRONTEND_EVIDENCE_RECONCILIATION_RECEIPT.json`)
- **Teacher Pencil Count (`17` vs `16`):** Reconciled without mutating historical receipts. Sample `chop-mat-cau-ngoai-tiep` has **17** total editable steps (`pencilsResting === 17` verified fresh). `SimulationWorkspace.tsx:3152` hides the pencil button on the actively edited step (`!isEditingThisStep`); Phase C.3's `design_preservation_receipt.json` counted `.step-edit-pencil-btn` *while Step 1's inline editor was open* (`17 - 1 = 16`). Zero RBAC or functional bug.
- **Responsive Controls (`42px / 13.4px` vs `36px / 25.4px` on `390×844`):** Phase C.3 (`responsive_controls_receipt.json`) intentionally superseded Phase C.2 (`viewport_responsive_diagnostics.json`) by moving from `42px` coarse-touch visual pills to 4-tier container sizing (`36px` visual pill + `44px` invisible `::before` touch slop), widening the inter-cluster gap by `+12.0px`.
- **Vite Dev Server vs Production Build:** Production `dist/` build cuts `1440×900` simulation ready latency from `~2,551 ms` (114 dev requests) down to **`759 ms` warm median / `874 ms` p95** (`1,159 ms` cold).

### 2.2 Mobile Workspace Active Tab Fix (P3 — Commits `950b0740e`, `a08c7e8db`)
- **Root Cause:** `WorkspaceTabBar.tsx` only rendered the fallback active `"Bài toán mới"` tab when `projectedTabs.length === 0`. Visiting `/library` (`libraryTabOpen = true`) and navigating back to `/app` left only an inactive `Thư viện mô phỏng` tab while rendering Composer (`#view-home`).
- **Fix & Verification:** Added TDD regression test (RED → GREEN) in `workspace-tabbar-refinement.test.tsx`; updated `WorkspaceTabBar.tsx` to render an active `"Bài toán mới"` Composer tab whenever `view` is `"home"`/`"history"` and no explicit draft tab exists (or activate an existing draft tab without duplication), preserving all open Library/Simulation tabs, Back/Forward, and F5 reload state.

### 2.3 Simulation Layout Stability (`CLS ≤ 0.1`, P4 — Commit `31218a992`)
- **Root Cause Proved by `PerformanceObserver` Attribution:** On `768px–1024px` viewports (`1024×768`, `820×1180`, `768×1024`, `844×390`), `App.tsx:939` rendered `<Suspense fallback={<div className="axo-left-sidebar-slot" />}>` with synchronous `shell-base.css:772` width `271px` (`flex: 0 0 271px`), which collapsed to `0px` the moment `LazyLeftSidebar` mounted with `isCollapsed = true` (`LeftSidebar.tsx:600`), shifting `DIV.app-main` `271px` left (`CLS = 0.2646–0.3211`).
- **Fix:** Added `@media (min-width: 768px) and (max-width: 1024px)` `.axo-left-sidebar-slot:empty { width: 0; min-width: 0; max-width: 0; flex: 0 0 0px; }` in `shell-base.css` and `global.css` (zero post-hydration visual change).
- **Verified Production-Build Results (`FRONTEND_LAYOUT_STABILITY_RECEIPT.json`, 9 viewports, cold + up to 20 warm samples):**

| Viewport | Warm Samples | Before Cold / Warm Max CLS | After Cold / Warm Max CLS | After Warm Ready Median / p95 | Target `≤ 0.1` |
| :--- | :---: | :---: | :---: | :---: | :---: |
| `1920×1080` | 5 | `0.0000` / `0.0000` | `0.0002` / `0.0004` | `901 ms` / `1064 ms` | PASS |
| `1440×900` | 20 | `0.0177` / `0.0000` | `0.0182` / `0.0008` | `759 ms` / `874 ms` | PASS |
| `1366×768` | 5 | `0.0192` / `0.0000` | `0.0192` / `0.0000` | `704 ms` / `740 ms` | PASS |
| `1024×768` | 20 | `0.0102` / **`0.2646`** | **`0.0000` / `0.0000`** | `759 ms` / `890 ms` | PASS |
| `820×1180` | 5 | `0.0000` / `0.0000` | **`0.0000` / `0.0000`** | `773 ms` / `916 ms` | PASS |
| `768×1024` | 5 | **`0.3134` / `0.2646`** | **`0.0487` / `0.0000`** | `740 ms` / `799 ms` | PASS |
| `844×390` | 5 | **`0.3211` / `0.3211`** | **`0.0002` / `0.0000`** | `819 ms` / `824 ms` | PASS |
| `390×844` | 20 | `0.0066` / `0.0066` | `0.0066` / `0.0066` | `845 ms` / `1070 ms` | PASS |
| `320×700` | 5 | `0.0107` / `0.0107` | `0.0107` / `0.0107` | `807 ms` / `1047 ms` | PASS |

**Max CLS across all 9 viewports dropped `84.8%` cold (`0.3211 → 0.0487`) and `96.7%` warm (`0.3211 → 0.0107`) — 9/9 PASS.**

---

## 3. Pipeline Instrumentation & Benchmark Corpus (P7–P8)

- **Opt-In Instrumentation (Commit `0b9f8039a`):** Added `backend/app/observability/pipeline_profiler.py` + opt-in `record_stage(...)` hooks in `backend/app/main.py` (strictly OUTSIDE `CORE_EVALUATION_PROTECTED_PREFIXES`). Off by default (`AXO_PIPELINE_PROFILE != "1"` -> zero allocations, 500 scopes < 15 ms verified by `test_pipeline_profiler.py`); emits non-PII W3C `Server-Timing` when enabled.
- **Benchmark Corpus (`BENCHMARK_CORPUS_MANIFEST.json`):** `120` deduplicated real non-holdout problems stratified from `334` repo dev/catalog cases (strictly excluding holdout/sealed/blind/H-1/K-1/S-2/R-1): `pyramid (67 tags)`, `plane_section (53)`, `distance (27)`, `prism_or_cuboid (24)`, `fail_closed_refusal (21)`, `angle_dihedral (16)`, `cube (15)`, `sphere (12)`, `intersection_line (11)`, `common_perpendicular (1)`, `parametric (29)`, `numeric (108)`, `multi_constraint_vi (110)`.

---

## 4. Backend, Model 1, Model 2, Kernel, DB & Concurrency Profiling (P9–P14)

### 4.1 Model 1 Profiling (`MODEL1_PERFORMANCE_RECEIPT.json`, `ALLOW_LIVE_AI = 0`)
- **Local Deterministic Parser (`local_geometry_parser.py`, n = 120):**
  - Normalization (`S03`): median `0.064 ms`.
  - Parser (`S07`): median **`6.52 ms`**, p95 `24.63 ms`, **p99 `316.85 ms`**, **max `455.68 ms`** (`D1-050` cold `692.29 ms`). Root cause proved via `cProfile`: `334` dynamic `re._compile` calls per problem overflowing Python's `re._MAXCACHE = 512`!
  - Full deterministic SERVED pipeline (`S03 → S15`, n = 35): median **`33.68 ms`**, mean **`49.33 ms`**, p95 **`89.51 ms`**.
- **Real Local SLM (`qwen3-0.6b-axo-v9-q4_k_m` via `llama-server.exe` CPU-only, n = 1 cold + 12 warm uncached):**
  - **Cold start:** **`6,469.04 ms`** (`972.51 ms` server/model load + `5,469.83 ms` cold inference; `2,138.6 ms` prompt eval + `3,311.8 ms` token gen; `32.91 tok/s`; Peak RSS **`922.99 MiB`**).
  - **Warm uncached (n = 12):** median **`3,105.23 ms`** (**92.2× slower** than deterministic solved path!), mean `3,003.04 ms`, **p95 `5,507.63 ms`** (`prompt_eval` median `247.7 ms`, `token_gen` median `2,814.9 ms`, `33.98 tok/s` median, `1,015` median prompt tokens, `95.5` median completion tokens, Peak RSS **`923.90 MiB`**).
  - JSON decode (`0.042 ms`) + normalizer (`0.36 ms`) are `< 0.1%` of SLM wall time; `99.7%` is pure CPU token generation. In-process SLM extraction cache hit = `1.16 ms`.
  - **Cloud Gemini (`gemini-2.5-flash`):** `NOT_MEASURED` (`0` external/paid calls).

### 4.2 Model 2 & Construction Planning (`MODEL2_PLANNER_PROFILE.json`)
- **Status:** `MODEL_STATUS = MODEL_NOT_TRAINED` (honestly reported; RBAC verified: Guest/Student/Pending/Locked Teacher = `False`, Active Teacher/Admin = `True`).
- **Static Product Construction Continuity (n = 35):** `35/35` valid (`100%`), continuity validation median **`0.225 ms`**.
- **Experimental Dynamic Construction Planner `v2` (40-case Gold Benchmark, isolated `AXO_DYNAMIC_CONSTRUCTION_MODE=off` default):**
  - `33` `GOAL_VERIFIED` (`33/33 = 100%` L0–L4 verified!) + `7` expected fail-closed refusals.
  - Plan latency: median **`17.31 ms`**, **p95 `244.90 ms`**, **max `437.66 ms`** (median `4.5` / max `61` expanded states; median `3.5` / max `158` candidate operators).
- **Step Editor Partial Rebuild (`execute_step_edit` with full `DEFAULT_SCENE3D_HOOKS`):** median **`7.35 ms`**.

### 4.3 Exact Geometry Kernel & Planner Deep `cProfile` (`GEOMETRY_KERNEL_PROFILE.json`)
- **Unprofiled stage medians (n = 35–40):**
  - `S09a_bridge_v2`: `0.27 ms` · `S09b_source_gate`: **`8.49 ms` (mean `13.80 ms`, max `62.21 ms`)**
  - `S10_fact_graph_and_planner`: **`0.94 ms` (max `1.60 ms`)**
  - `S11_exact_kernel_engine`: **`5.72 ms` (mean `7.17 ms`, p95 `14.85 ms`, max `17.05 ms`)**
  - `S12a_simulation_state`: `2.28 ms` · `S12b_scene3d_builder`: `0.31 ms` · `S15_json_serialization`: `0.022 ms`.
- **Top `cProfile` Hotspots (8,494,857 calls across 35 SERVED cases):**
  1. `copy.deepcopy` (`26.03%` cumulative / `19.25%` self time; `439,928` calls = `12,569` calls/case).
  2. `registry.py` Source Gate regex scans (`19.28%` self time; `287,892` `finditer` calls = `8,225` scans/case).
  3. `fractions.py` + exact metric (`13.44%` self time -> only `~5.7 ms` unprofiled per case).
- **Rust Go/No-Go Decision:** **`NO_RUST_FOR_NOW`** (Exact Kernel is `5.72 ms` median — `< 0.2%` of Local SLM and `< 1%` of E2E browser render; Python/DB/SLM optimizations yield 10–100× higher ROI with zero FFI/build/parity risk).

### 4.4 Cache, PostgreSQL 16 & Concurrency (`CACHE_DATABASE_PROFILE.json`, `CONCURRENCY_BASELINE_RECEIPT.json`)
- **SQL Query Audit:** `POST /api/analyze` executes **`22` SQL queries** (14 SELECT, 5 UPDATE, 3 INSERT) across 5 sequential sessions even on a **cache hit** (`auth_sessions` SELECT 3×, `users` SELECT 3×, `user_account_meta` SELECT 2×, synchronous `UPDATE auth_sessions.last_seen_at` 2×, synchronous `UPDATE reuse_metrics` 2×).
- **`EXPLAIN (ANALYZE, BUFFERS)`:** Single queries run in `0.016–0.521 ms` (`simulation_cache` uses unique btree index `ix_simulation_cache_key`, zero Seq Scan); `analysis_usage_ledger` lacks a composite `(scope, usage_date, state)` index for future scale.
- **Cache Stampede (`c = 8` identical uncached problem):** All `8/8` requests report `miss`, execute parallel computes, collide on `IntegrityError`, and spike latency **`8.4×` to `3,180.0 ms` p50**!
- **Concurrency Sweep (Single-worker uvicorn + isolated PostgreSQL 16, `0` errors across all runs):**
  - **Cache Hit:** `c=1: 21.3 RPS (47.1 ms p50 / 52.6 ms p95)` → plateaus at **`c=16: 39.2 RPS (371.5 ms p50 / 462.4 ms p95)`**, **`c=32: 37.3 RPS (828.9 ms p50 / 913.5 ms p95)`**.
  - **Uncached Deterministic:** `c=1: 12.5 RPS (84.7 ms p50 / 101.9 ms p95)` → **`c=16: 21.2 RPS (725.7 ms p50 / 745.3 ms p95)`** (GIL + single-worker lock in `step_edit_router.py:99`).
  - **Mixed (70% hit / 20% det / 10% refusal):** plateaus at **`33.5 RPS` (`c=8: 234.3 ms p50 / 261.3 ms p95`)**.
  - **Local SLM (`offline-lab`, bounded):** `c=2: 0.59 RPS (3,404.6 ms p95)` → **`c=4: 0.49 RPS (8,149.2 ms p95)`**.

### 4.5 End-to-End Chromium Latency (`END_TO_END_LATENCY_RECEIPT.json`, 4/4 Invariants PASS)

| Scenario | Cache | Backend TTFB | Post-Response → 1st 3D Frame | Total Submit → 1st 3D Frame | Interactive Ready | Invariants |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| Desktop `1440×900` First Submit (Cold) | `miss` | `594.1 ms` | `831.9 ms` | **`1,426.4 ms`** | `1,431.9 ms` | PASS (12 obj, 5 steps) |
| Desktop `1440×900` Repeat Submit | `hit` | `63.0 ms` | `675.9 ms` | **`739.1 ms`** | `743.5 ms` | PASS (12 obj, 5 steps) |
| Mobile `390×844` First Submit (Warm) | `miss` | `85.4 ms` | `845.6 ms` | **`931.5 ms`** | `935.8 ms` | PASS (12 obj, 5 steps) |
| Mobile `390×844` Repeat Submit | `hit` | `56.8 ms` | `874.2 ms` | **`931.2 ms`** | `937.9 ms` | PASS (12 obj, 5 steps) |

---

## 5. Ranked Top Bottlenecks & Phase D.2 Priorities (`BOTTLENECK_RANKING.json` & `PHASE_D2_OPTIMIZATION_PLAN.md`)

1. **`P0 / B01` Local SLM CPU Token Generation & Single-Slot Serialization** (`3,105 ms` warm median / `5,508 ms` p95 / `8,149 ms` at `c=4` / `924 MiB` RSS) -> expand deterministic parser coverage, shrink prompt/completion tokens + KV reuse, optional GPU offload.
2. **`P0 / B02` `POST /api/analyze` 22 SQL Queries & Synchronous Hot Row Locks** (`47.1 ms` cache hit, `39 RPS` ceiling) -> single-fetch auth context, throttled `last_seen_at`, background metrics flush, 2 composite indexes.
3. **`P0 / B03` Cache Stampede (`8/8` Duplicate Solves → `3,180 ms` p50)** -> per-`cache_key` asyncio single-flight coalescer.
4. **`P1 / B04` `local_geometry_parser` Dynamic Regex Recompilation (`334` `re._compile` calls → `317–692 ms` tail)** -> precompile patterns & remove dynamic f-string regexes.
5. **`P1 / B05` Post-Response Lazy Loading of `SimulationWorkspace` + `vendor-three` (`676–874 ms` = 88% of cached E2E)** -> speculative prefetch on submit while preserving zero eager Three.js on landing/auth.
6. **`P2 / B06` `deepcopy` Churn (`26.0%` cum) & Source Gate Regex Scans (`8,225`/case)** -> memoize per-source scans & shallow copies.
7. **`P2 / B08` Single-Worker Lock Ceiling (`step_edit_router.py:99`)** -> PostgreSQL advisory/row locks to unlock multi-worker uvicorn.
8. **`P3 / B07` Experimental Dynamic Planner Tail (`244.9 ms` p95)** -> operator pre-filtering (keep `AXO_DYNAMIC_CONSTRUCTION_MODE=off` default).

---

## 6. Governance, Regressions & Owner Approval Boundaries

- **Research Candidate:** Reconciled cleanly (`e5cef3703`): `lock_cache_identity.py --verify` PASS (`CACHE_VERSION 158`), `freeze_evaluation_candidate.py --verify` PASS (`132` files, `c1441331996961cd…`), `--verify-historical` PASS, `test_evaluation_candidate.py` `44/44` PASS, `test_docs_information_architecture.py` `42/42` PASS.
- **Full Frontend Regression:** `tsc -b` PASS, `npm run build` PASS, Vitest `198/198` files (`2,349/2,349` tests) PASS, `npm audit --omit=dev` `0` vulnerabilities.
- **Unchanged Owner Boundaries (§24):** `V16 = PENDING_OWNER_APPROVAL`; NO push to `origin/main`; NO live/paid AI runs (`PENDING_OWNER_DECISION` preserved in all 3 C21 templates); NO production deploy; NO real DB/secret changes; NO Model 2 training; NO Rust rewrite.
