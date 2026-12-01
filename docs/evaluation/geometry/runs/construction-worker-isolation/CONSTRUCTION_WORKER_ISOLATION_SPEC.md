# Construction worker isolation — specification (`construction-worker-pool/1`)

**Written for:** engineers who operate or change the construction runtime, and the owner reviewing its adoption.
Code: `backend/app/simulation/construction/worker_pool.py` (pool), `admission.py` (`execute`, `execute_async`, deadline),
`integration.py` (`_hook_work` + the attach decision), `router.py` (`_route_work`), `backend/app/main.py` (lifespan).

## 1. Problem

Construction search is CPU-bound pure Python. In the API process it holds the GIL in long stretches, so every other
request waits: run `optimized-engine-final-runtime-closure` measured `/api/health` p95 1.5–2.3 s under construction load
with K=2 (idle ~20–40 ms). Admission bounds how many searches run; it cannot give the API thread the GIL back.

## 2. What moves, what stays

```text
API process                                         construction worker (spawned, persistent)
-----------                                         -----------------------------------------
auth, usage ledger, Model 1, Hybrid (authority)
admission slot (try, no wait)  ──submit──────────▶  bridge (Source Gate) → planner R1+O2 → L0–L4 → Scene3D bundle
wait ≤ deadline                ◀──plain data─────   {status, goals, plan answers (exact text), plans, summary}
validate shape → Exact Answer Comparator → attach or DEFERRED → cache policy → response
```

- The worker gets only backend-made inputs: the validated `TypedFactNextPayloadV2` model (or the route's validated
  request model). Nothing a client sent is unpickled. Pickle never carries floats in place of exact values: answers are
  exact text (`15√34/34`, `cos²=…`) and `Fraction`s, compared after transport by the same comparator.
- The worker does NOT compare answers and does not decide attachment: Hybrid's result never leaves the API process.
- Routes: the unchanged `_plan_impl` / `_analyze_text_impl` / `_select_impl` run in the worker; the API returns their
  JSON body as is (`Cache-Control: no-store`). `/step/select` uses a slot (and a worker) only for a model-backed
  advisor; the deterministic selector stays inline (cheap).

## 3. Configuration

| variable | default | meaning |
|---|---|---|
| `AXO_CONSTRUCTION_EXECUTION` | `process` | `inline` = rollback to in-process threads (old behaviour) |
| `AXO_CONSTRUCTION_MAX_ACTIVE_SEARCHES` | `2` | admission capacity = pool size, per API process |
| `AXO_CONSTRUCTION_DEADLINE_MS` | see `admission.DEFAULT_DEADLINE_MS` | how long the API waits for a worker job |

With `uvicorn --workers N` each API process has its own pool: N × K construction processes in the deployment.

## 4. Lifecycle

- Lazy: no worker exists until a job, or until app start when a construction path is on (`warm_if_enabled`: routes ≠
  off or hook = experimental, and execution = process). With the defaults (both off) no process is ever spawned.
- `spawn` start method on every OS (Windows has no fork; on Linux it avoids forking a threaded server).
- A worker imports only the construction / geometry / Hybrid route modules it needs — not `app.main`, the database or
  a model runtime (tested). Its initializer deletes secret environment variables and sets `ALLOW_LIVE_AI=0`.
- Each job carries the API process's `AXO_*` / `HYBRID_*` variables, applied before it runs: a long-lived worker
  behaves like an inline call made now.
- App stop (`lifespan`): running jobs finish, queued ones are cancelled, workers are joined.

## 5. Admission, deadline, cancellation

- A job is submitted only after a slot is taken (`try_acquire`, no wait). Pool size = capacity, so the executor never
  queues more than it can run.
- The slot is released by the job future's completion callback: when the worker really finished, or when the job was
  cancelled before it started. Not when the HTTP client goes away, not when the caller stops waiting.
- Deadline: the planner's own cooperative wall clock (`SearchBudget.max_wall_clock_ms`, checked once per expansion)
  plus the API's wait timeout (`AXO_CONSTRUCTION_DEADLINE_MS`) which covers scheduling, IPC, search, verification and
  return transport. A timed-out wait returns at once (route 504 `SEARCH_TIMEOUT`, hook `DEFERRED`); the worker keeps
  running to its own clock and keeps its slot. There is NO hard kill: terminating one worker of a
  `ProcessPoolExecutor` breaks every in-flight job of that executor, which this design must not do on purpose.
- Inline mode keeps the old semantics: no wait timeout, only the cooperative clock.

## 6. Failures

| failure | route | `/api/analyze` hook |
|---|---|---|
| no free slot | 503 `CONSTRUCTION_CAPACITY_EXHAUSTED`, `Retry-After: 1` | `DEFERRED`, Hybrid served, not cached |
| wait deadline | 504 `SEARCH_TIMEOUT` | `DEFERRED`, not cached |
| worker died / pool broken | 503 `CONSTRUCTION_WORKER_FAILURE`; the broken executor is replaced on the next job | `DEFERRED`, not cached |
| output of the wrong shape | — (route bodies are produced by the unchanged route code) | `DEFERRED` `CONSTRUCTION_WORKER_INVALID_OUTPUT` |
| exception inside the job | 500 as before (a bug, not infrastructure) | `DEFERRED` `DYNAMIC_CONSTRUCTION_FAULT` |

A worker crash fails every job then running in the same executor (a `ProcessPoolExecutor` property); each of them is
reported as above and none is served. No failure falls back to inline search: under load that would rebuild the GIL
convoy this design removes.

## 7. Not changed

Planner, operators, Registry, Exact Kernel, L0–L4, Source Gate, the comparator's rules, cache identity of the default
mode (`"<CACHE_VERSION>:route-d"`), Model 2 (V3 still opt-in, loaded only if enabled, in the worker that uses it).
