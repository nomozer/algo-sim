# Phase D.2 Optimization Plan — Evidence-Backed Roadmap

> **Source Baseline:** Phase D.1 (`performance-baseline-profiling`) on integrated candidate `0b9f8039a` (`CACHE_VERSION = 158`, `ALLOW_LIVE_AI = 0`, `0` external/paid AI calls).
> **Guiding Rule:** Every optimization below is backed directly by measured Phase D.1 telemetry. Zero speculative rewrites; zero accuracy or fail-closed compromises; zero UI redesign.

---

## 1. Executive Decision Summary

| Question | Phase D.1 Evidence-Backed Decision |
| :--- | :--- |
| **Should we rewrite the Exact Geometry Kernel in Rust?** | **NO (`NO_RUST_FOR_NOW`).** Exact Kernel `S11` takes only **`5.72 ms` median (`14.85 ms` p95)** — `< 0.2%` of Local SLM (`3,105 ms`) and `< 12%` of a cache hit (`47.1 ms`). Rust+PyO3 FFI/build overhead outweighs `< 5 ms` max theoretical gain. |
| **What dominates end-to-end latency right now?** | **1)** Local SLM CPU token generation (`3,105 ms` warm median, `5,508 ms` p95, `0.49 RPS` at `c=4`). **2)** `POST /api/analyze` DB chatter (`22` SQL queries / `5` sessions + synchronous row locks -> `47.1 ms` cache hit, `39 RPS` cap). **3)** Cache stampede (`8` parallel solves -> `3,180 ms` p50). **4)** `local_geometry_parser` dynamic regex recompilation (`334` `re._compile` calls -> `317–692 ms` tail spikes). **5)** Post-response lazy loading of `SimulationWorkspace` + `vendor-three` (`676–874 ms` in browser). |
| **Are Vercel frontend & backend cleanly decoupled?** | **YES, WITH ONE DEPLOYMENT GUARD.** `frontend/vercel.json` builds static SPA `dist/` (`npm run build`) and excludes `/api/*` from the SPA rewrite (`source: "/((?!api/).*)"`), so backend API/SLM/PostgreSQL must be hosted on a dedicated persistent backend host (Docker/VM/GPU-capable node) with `VITE_API_BASE` or Vercel reverse-proxy rewrites to the backend origin. Local SLM (`924 MiB` RSS + `llama-server.exe`) cannot run in serverless functions. |

---

## 2. Prioritized Phase D.2 Implementation Plan

### Wave D.2-A (P0 — Highest ROI, Lowest Risk, Zero Core-Math Changes)

#### 1. Eliminate `POST /api/analyze` 22-Query DB Chatter & Hot Row Locks (`B02`)
- **Targets:** `backend/app/main.py`, `backend/app/accounts/router.py`, `backend/app/accounts/service.py`, `backend/app/persistence/db.py` (plus Alembic migration for 2 indexes).
- **Measured Baseline:** Cache hit = `22` SQL queries (`14 SELECT`, `5 UPDATE`, `3 INSERT`), `47.1 ms` p50 (`c=1`), `246.2 ms` p95 (`c=8`), `913.5 ms` p95 (`c=32`), plateau at `39.2 RPS`.
- **Concrete Changes:**
  1. Resolve `(session_row, user_row, account_meta)` **once** per request and pass the resolved context into `reserve_analysis_usage`, `finalize_analysis_usage`, and `record_analyze_telemetry` (eliminates 5 duplicate SELECTs per request).
  2. Throttle `UPDATE auth_sessions SET last_seen_at` to write only when `now - last_seen_at > 60s` (eliminates 2 synchronous write locks per request).
  3. Move `simulation_cache.hit_count` and `reuse_metrics` increments out of the synchronous cache-hit transaction into the existing post-response `BackgroundTask` (or batched periodic flush), eliminating the global `reuse_metrics` row lock across all users.
  4. Memoize process-constant `route_policy_snapshot` + `_surface()` fingerprint in `S04_route_plan_cache_key` (cuts `4.1–6.9 ms` per request down to `< 0.1 ms`).
  5. Add 2 non-breaking PostgreSQL indexes via reviewed Alembic migration:
     - `ix_analysis_usage_ledger_scope_date_state (scope, usage_date, state)`
     - `ix_learning_history_entries_user_updated (user_id, updated_at DESC)`
- **Expected Gain:** Cache hit p50 `47.1 ms → ≤ 12–18 ms`; `c=16` cache-hit p95 `462 ms → ≤ 100 ms`; throughput `39 RPS → ≥ 150 RPS`.
- **Invariant & Verification Gate:** Atomic usage-ledger reservation/refund tests + RBAC tests + SQLAlchemy query counter asserting `≤ 6` queries on cache hit + P12/P13 re-benchmark.

#### 2. Add In-Flight Single-Flight Request Coalescing (`B03`)
- **Target:** `backend/app/main.py:_analyze_hybrid_route`.
- **Measured Baseline:** 8 concurrent identical uncached requests (`cache_stampede_test_c8`) all trigger `miss`, run 8 parallel solves, collide on `IntegrityError`, and blow up latency `8.4×` (`3,180 ms` p50).
- **Concrete Changes:**
  - Maintain a bounded in-process `dict[tuple[str, str], asyncio.Future]` keyed by `(cache_key, ROUTE_D_CACHE_POLICY)`.
  - First arrival computes and fulfills the future; concurrent arrivals for the exact same key await the leader's result (`0` redundant computes, `0` `IntegrityError` races) while keeping per-user quota ledger reservation/charge completely independent and fail-closed on errors/refusals.
- **Expected Gain:** Stampede `c=8` p50 `3,180 ms → ~450–600 ms` (`5–7×` speedup); `87.5%` reduction in burst CPU/SLM load.
- **Verification Gate:** Stampede test asserting `1` compute execution + `7` coalesced responses + `0` `IntegrityError` + intact fail-closed behavior on refused/error responses.

---

### Wave D.2-B (P1 — Tail-Latency Elimination & Browser E2E Speedup)

#### 3. Eliminate Dynamic Regex Recompilation in `local_geometry_parser.py` (`B04`)
- **Target:** `backend/app/ai/local_geometry_parser.py`.
- **Measured Baseline:** `p99 = 316.85 ms`, `max = 455.68 ms` (cold `D1-050 = 692.29 ms`, `334` `re._compile` calls overflowing Python's `re._MAXCACHE = 512`).
- **Concrete Changes:**
  - Audit all dynamic `re.search(rf"...{var}...")` / `re.findall(rf"...")` calls inside loops; precompile static patterns at module load and match generic token patterns with Python set/equality filters instead of compiling label-specific regexes.
- **Expected Gain:** Parser `p99/max` `317–692 ms → ≤ 10–15 ms` (`30–50×` tail reduction); cold first-submit backend TTFB `594 ms → ≤ 100 ms`.
- **Governance Note:** Touches `backend/app/ai/` (`CORE_EVALUATION_PROTECTED_PREFIXES`) -> requires bit-exact output parity verification across all 120 corpus cases + full parser test suite + explicit Research Candidate provenance reconciliation.

#### 4. Speculative Prefetch of `SimulationWorkspace` + `vendor-three` on Submit (`B05`)
- **Target:** `frontend/src/components/ProblemInput.tsx` / `App.tsx`.
- **Measured Baseline:** Post-response browser render takes `676 ms` (desktop) / `874 ms` (mobile) due to lazy-loading `SimulationWorkspace` (`869 KB` raw / `266 KB` gzip) + `vendor-three` (`568 KB` raw / `143 KB` gzip) only *after* `POST /api/analyze` resolves.
- **Concrete Changes:**
  - Trigger non-blocking `void preloadSimulationWorkspaceChunks()` immediately when user clicks Submit (or hovers a Library simulation card), overlapping chunk fetch/parse with `/api/analyze` latency while keeping Landing (`/`) and Auth (`/login`, `/register`) 100% free of eager Three.js bundles!
  - Optionally split non-initial modals inside `SimulationWorkspace.tsx` (Step Editor feedback/admin promotion helpers, export panels) into secondary lazy chunks.
- **Expected Gain:** E2E submit-to-first-3D-frame reduced by `200–450 ms`; desktop warm submit `< 500 ms`.
- **Verification Gate:** `dist/index.html` lazy-isolation check (`eager_three === false`, `eager_simulation_workspace === false`) + P14 Playwright E2E + CLS `≤ 0.1` preserved.

---

### Wave D.2-C (P0/P1 — Local SLM Efficiency & Fallback Reduction)

#### 5. Reduce Local SLM Latency & Invocation Frequency (`B01`)
- **Targets:** `backend/app/ai/local_geometry_parser.py`, `backend/app/ai/local_slm_extractor.py`, `backend/app/ai/local_slm_runtime.py`.
- **Measured Baseline:** Local SLM warm median = `3,105 ms`, p95 = `5,508 ms` (`34 tok/s` CPU-only `llama.cpp-win-cpu-x64`, `1,015` prompt tokens, `95.5` completion tokens, `924 MiB` peak RSS, `0.49 RPS` at `c=4`).
- **Concrete Changes:**
  1. **Parser Coverage Expansion:** Analyze the top high-frequency `LOCAL_PARSE_PARTIAL` Vietnamese phrasing patterns (e.g., plane sections, dihedral wording) to solve them deterministically in `~35 ms` instead of falling back to `3,105 ms` SLM (`90×` faster!).
  2. **Prompt & Token Budget Compression:** Measure & tighten system prompt from `~1,015` tokens toward `~500–600` tokens with persistent prefix KV-cache reuse (`cached_prompt_tokens > 85%`) and compact wire keys to trim completion tokens by `25–35%`.
  3. **Optional Hardware Acceleration:** Support auto-selecting Vulkan/CUDA `llama-server` binary when an eligible GPU (e.g., GTX 1650 4GB VRAM, easily fitting the `397 MB` Q4_K_M model!) is present on host/server, with automatic fail-safe fallback to `win-cpu-x64`.
- **Expected Gain:** `40–65%` end-to-end latency reduction on CPU-only hosts (`3.1s → 1.5–1.9s` median; `< 3.0s` p95) and `2–4×` speedup (`< 1.0s`) on GPU-accelerated hosts.
- **Governance Note:** Any prompt/grammar/model change requires offline extraction accuracy verification + zero Source Gate relaxation + Research Candidate reconciliation.

---

### Wave D.2-D (P2/P3 — Core Python Cleanup & Multi-Worker Scaling)

#### 6. Remove `deepcopy` Churn & Memoize Source Gate Regex Scans (`B06`)
- **Targets:** `backend/app/simulation/geometry_functions/registry.py`, `backend/app/ai/function_route.py`, `backend/app/ai/adapter4_route.py`.
- **Measured Baseline:** `copy.deepcopy` = `26.03%` cumulative cProfile time (`439,928` calls / `35` cases); `registry.py` `finditer` = `287,892` calls (`8,225` scans/case; `S09b` max `62.2 ms`).
- **Concrete Changes:**
  - Memoize per-call quote/source scans inside `kiem_nguon` (`_moc_du_kien_truoc`, `_mau_hoi_tat_ca`).
  - Replace redundant defensive `deepcopy()` calls on read-only/freshly-built structures with shallow copies.
- **Expected Gain:** Deterministic core median `33.7 ms → ~15–20 ms`, p95 `89.5 ms → ≤ 40 ms`.

#### 7. Unlock Safe Multi-Worker FastAPI Scaling (`B08`) & Prune Experimental Dynamic Planner (`B07`)
- **Targets:** `backend/app/simulation/step_edit_router.py` (`_SESSION_LOCKS` -> PostgreSQL advisory/row locks), `backend/experimental/construction_planner/construction_search.py`.
- **Measured Baseline:** Single-worker GIL caps uncached deterministic throughput at `21.2 RPS`; `step_edit_router.py:99` blocks `UVICORN_WORKERS > 1`; Dynamic Planner `v2` median `17.3 ms` / p95 `244.9 ms` / max `437.7 ms`.
- **Expected Gain:** Multi-worker (`2–4` workers) lifts deterministic RPS from `21 → 60–80 RPS`; better operator pre-filtering brings experimental Dynamic Planner p95 `< 100 ms`.

---

## 3. Non-Negotiable Safety & Mathematical Invariant Gates for Phase D.2

Every Wave D.2 PR **must** pass all of the following before merge:
1. **Exactness & Parity:** Bit-exact `answer_exact`, `scene3d` coordinates, and `route_d.status` parity across all `120` corpus cases (`BENCHMARK_CORPUS_MANIFEST.json`) + `0` regressions in `tests/geometry/` and `tests/semantic_program/`.
2. **Fail-Closed Preservation:** All `21` refusal cases (`MISSING_DATA`, `INVALID_DATA`, `CAPABILITY`, `AMBIGUOUS`) continue refusing with identical structured codes; zero hallucinated premises.
3. **Zero External AI Calls During Benchmarking:** `ALLOW_LIVE_AI = 0` for all automated performance gates.
4. **Governance & Research Candidate Hygiene:** If a PR touches `backend/app/` or `frontend/src/`, run `freeze_evaluation_candidate.py` reconciliation + `--verify` + `--verify-historical` + `lock_cache_identity.py --verify`; do NOT bump `CACHE_VERSION` unless output semantics/schema change; do NOT auto-approve `PENDING_OWNER_DECISION` templates.
5. **Frontend Freeze & Performance Guards:** Preserve `DESIGN.md`, `CLS ≤ 0.1` across all 9 mandatory viewports, `0` eager Three.js on landing/auth, and `npm audit --omit=dev = 0`.
