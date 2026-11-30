# Phase D.3 — Scalability, Multi-Worker & Local GPU Readiness Plan

**Task slug:** `targeted-runtime-optimization` → handoff to **Phase D.3**
**Baseline commit:** `f76e902c9` (local `main`, `CACHE_VERSION = 158`, Research Candidate `133` files `0443e2ad0d85706c`)
**Date:** 2026-11-30

---

## 1. Evidence-Backed Remaining Scaling Ceilings (From Phase D.2 Measurements)

Phase D.2 eliminated single-worker DB chatter (`22 -> 10` SQL queries total / `<= 6–7` on the synchronous hot path), removed cache stampede compute duplication (`4x -> 1x` at `c=16`, `-54.7%` p50), cut uncached deterministic single-request latency (`c=1 p50: 310.6 ms -> 99.3 ms [-68.0%]`, `p95: 1,398.8 ms -> 145.2 ms [-89.6%]`), and nearly doubled pure cache-hit throughput (`c=8: 23.7 -> 46.8 SERVED RPS [+97.5%]`).

Four structural ceilings remain outside Phase D.2's single-process / no-new-infra scope:

1. **Single-Worker Python GIL CPU Saturation (`Pure Uncached Deterministic c=4..16`):**
   - At `c=1`, uncached deterministic latency is `99.3 ms` (`p95 = 145.2 ms`).
   - At `c=4..16` across 10 distinct uncached problems, single-worker throughput plateaus at **`5.9–10.2 SERVED RPS`** (`p50 = 651.7–1,009.2 ms`) because exact rational/radical symbolic computation (`Fraction`, `Radical`, `planner.py`, `engine.py`, `registry.py`) executes inside one Python GIL process.
2. **In-Process Single-Flight & Rate-Limiting Scope:**
   - Phase D.2's `SingleFlightGroup` (`backend/app/observability/single_flight.py`) and auth rate-limit buckets (`backend/app/accounts/router.py`) are strictly in-process. Moving to multi-worker uvicorn (`--workers N`) requires shared coordination (or PostgreSQL advisory locks / Redis) so stampedes and auth rate-limits do not multiply by `N`.
3. **Local SLM (`Qwen3-0.6B-AxoV9-Q4_K_M`) CPU Latency & Grounding Ceiling:**
   - On 6 physical CPU cores (`i5-11400H`), optimal CPU inference averages **`3,790.9 ms`** (`25.37 tok/s`, `prompt_eval = 220.2 ms` with `cache_prompt=True`, `token_gen = 3,566.9 ms`).
   - Host carries an idle **`NVIDIA GeForce GTX 1650` (`4,096 MiB` VRAM, `~3,530 MiB` free, Compute Capability `7.5`)**, easily able to hold the `378.3 MiB` Q4_K_M GGUF + KV cache (`~702 MiB` total footprint), but no checksum-verified GPU `llama-server.exe` binary is provisioned yet.
   - Independently of runtime speed, Model 1 exhibits a genuine Source Gate grounding ceiling (`0/12` direct canonical SERVED on the stratified D.1 12-case set, `0/6` pure SLM without parser reconciliation) requiring dedicated training/data-curation work — NOT runtime flags.
4. **Cold Browser Three.js Parse/Mount Floor (`~776–968 ms`):**
   - P9 non-blocking prefetch cut `response -> canvas mount` on Desktop Cache Miss from `968.25 ms -> 776.45 ms` (`-19.8%`, total `-12.72%`). The remaining `~776 ms` is cold Chromium ES-module evaluation of `SimulationWorkspace` (`869 kB`) + `vendor-three` (`568 kB`) + initial Three.js scene/WebGL context creation.

---

## 2. Prioritized Phase D.3 Execution Roadmap

### Priority 1 — Controlled Multi-Worker Backend Scaling (`--workers 2..4`)
- **Goal:** Lift uncached deterministic throughput from `~10 SERVED RPS` to `25–35+ SERVED RPS` on 6C/12T hosts while maintaining strong quota, idempotency, and stampede guarantees.
- **Required prerequisites (all mandatory before flipping `--workers > 1`):**
  1. Replace in-process `idempotency.py` table and `_AUTH_RATE_BUCKETS` with shared PostgreSQL/Redis-backed state (with atomic TTL cleanup).
  2. Replace or backstop in-process `SingleFlightGroup` with PostgreSQL advisory lock (`pg_try_advisory_xact_lock(hashtext(cache_key))`) or Redis `SET NX PX` + pub/sub waiter so concurrent stampedes across workers still execute compute once.
  3. Tune SQLAlchemy `QueuePool` (`pool_size`, `max_overflow`) per worker against PostgreSQL `max_connections` (or place PgBouncer in transaction-pooling mode).
  4. Update `test_analyze_idempotency.py::test_shipped_deployment_runs_one_server_process` only once multi-worker safety tests pass end-to-end.

### Priority 2 — Optional Checksum-Verified Local GPU Backend for Model 1 (GTX 1650 / Vulkan or CUDA)
- **Goal:** Reduce warm `Qwen3-0.6B-AxoV9` token generation latency (`3,566.9 ms` CPU -> target `< 800 ms` GPU, `> 100 tok/s`).
- **Required safeguards:**
  1. Pin official `ggml-org/llama.cpp` Windows Vulkan (`llama-*-bin-win-vulkan-x64.zip`) or CUDA 12.4 release archive with exact SHA-256 checksum in `LLAMA_CPP_GPU_RUNTIME_SPECS`.
  2. Add `LOCAL_SLM_BACKEND=auto|cpu|vulkan|cuda` opt-in selector with automatic fail-closed fallback to CPU (`llama-b12470-bin-win-cpu-x64`) on driver/VRAM/OOM initialization error.
  3. Run paired GPU vs CPU benchmark on identical prompts measuring cold load, warm `prompt_eval_ms`, `token_gen_ms`, peak VRAM, and `100%` JSON/grounding parity.

### Priority 3 — Frontend Three.js Bundle Diet & Scene Warm-Up
- **Goal:** Cut cold `response -> canvas mount` below `500 ms` without adding any eager Three.js to Landing/Auth/Admin.
- **Actions:**
  1. Tree-shake unused Three.js controls/loaders/helpers in `vendor-three` (`568 kB`) and audit `SimulationWorkspace` (`869 kB`) for deferred sub-panels (e.g. step editor / export panels split out of the initial canvas mount chunk).
  2. Keep `prefetchSimulationWorkspaceChunks()` gated on user submit (or add optional hover/focus intent hint ONLY inside `/app` composer, strictly respecting `navigator.connection.saveData` and `2g`/`slow-2g`).

### Priority 4 — Model 1 Grounding Closure & Model 2 Governed Training
- **Model 1:** Separate research campaign focused on Source Gate quote/entity alignment (`SOURCE_OBJECT_MISMATCH`, `QUESTION_CONTEXT_UNSUPPORTED`, `REQUEST_NOT_ANSWERED`) — never loosen Source Gate rules to inflate SERVED rates.
- **Model 2:** Keep `AXO_DYNAMIC_CONSTRUCTION_MODE=off` and `MODEL_STATUS=MODEL_NOT_TRAINED` until verified Teacher/Admin feedback dataset reaches approval threshold and passes full offline invariance + holdout gates.

### Priority 5 — Production Observability & Pre-Push Owner Gate Closure
- Export structured `Server-Timing` / Prometheus metrics (`cache_state`, `single_flight_coalesced`, `sql_query_duration`, `usage_ledger_conflicts`).
- Resolve all pending Owner approval gates before production deployment or pushing `main`:
  - `V16 = PENDING_OWNER_APPROVAL`
  - `LOCAL_DATABASE_MIGRATION_PENDING_OWNER_APPROVAL`
  - `3` C21 live validation templates (`PENDING_OWNER_DECISION`)
  - Publication safety `--range origin/main..HEAD` disposition for the 2 remediated test-fixture blobs in local unpublished commits `3941753d3` and `bc7a43436`.
