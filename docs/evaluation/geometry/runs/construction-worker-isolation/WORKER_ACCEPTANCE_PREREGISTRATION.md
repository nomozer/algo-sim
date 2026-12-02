# Worker isolation acceptance — preregistration

**Written for:** the owner and whoever audits the worker-isolation decision. Written before the final benchmark and
before the worker implementation was measured; committed before the final measurement run (see `run.json` for the
commit). Thresholds may be changed only by a new, dated section below, never after a final number is seen.

## 1. Question

Does running construction search in a bounded pool of spawned processes (`AXO_CONSTRUCTION_EXECUTION=process`) remove
the light-route degradation measured with in-process search (`inline`), without changing any answer, plan or
verification result, within an acceptable memory and latency cost?

## 2. Arms and workload (fixed)

- Arms: `inline:2` (baseline = current product), `process:1`, `process:2`, `process:4`. `<execution>:<K>`, K = admission
  capacity = pool size.
- Server: one uvicorn process per arm, real HTTP, `AXO_CONSTRUCTION_ROUTES=open`, `ALLOW_LIVE_AI=0`, no provider key.
- Load: N ∈ {1, 2, 4, 8, 16} clients × 8 requests each, `POST /api/simulation/construction/analyze-text`, accept3
  single-goal texts (the corpus of the earlier `admission-bench`); poller on `/api/health` and `/api/auth/me`.
- 5 repetitions of every (arm, N) cell. Report every cell; gates use the MEDIAN over repetitions of each cell's p95.
- Model 2 off. Engine default (R1+O2). No tracemalloc. Memory sampled from outside the server.
- Windows host first; the same command inside the product Docker image with CPU/memory limits (§5).

## 3. Gates (process arm chosen for adoption: `process:2`, unless §4 says otherwise)

| id | gate | threshold |
|---|---|---|
| G1 | light route under load | `/api/health` p95 at N=16 ≤ 20 % of `inline:2`'s (≥ 80 % reduction) **and** ≤ 200 ms |
| G2 | `/api/auth/me` under load | p95 at N=16 ≤ 20 % of `inline:2`'s |
| G3 | single-request latency | accepted p50 at N=1 ≤ `inline:2` p50 + max(100 ms, 25 %) |
| G4 | throughput | accepted rps at N=16 ≥ 80 % of `inline:2`'s |
| G5 | exactness | `ipc`: every job's output identical inline vs worker (pickled bytes, timings removed); same served-answer set per arm |
| G6 | correctness | construction + hook + route tests pass in both modes; 0 answer mismatch, 0 unverified plan attached |
| G7 | lifecycle | 0 surviving processes after shutdown; worker crash ⇒ next job served by a new worker; 0 leaked slots |
| G8 | memory | `process:2` sampled tree peak ≤ `inline:2` + 2 × (one idle worker) + 128 MiB, and ≤ 1024 MiB |
| G9 | overload | at N=16 only 503 `CONSTRUCTION_CAPACITY_EXHAUSTED` / 504 `SEARCH_TIMEOUT` as 5xx; recovery request after each cell 200/422 |

Fail any of G1, G5, G6, G7 ⇒ process isolation is not the default (`INLINE_ENGINE_RETAINED` or
`PROCESS_ISOLATION_EXPERIMENTAL`). Fail G8 only ⇒ `PROCESS_ISOLATION_BLOCKED_BY_RESOURCE_BUDGET`. Fail G2–G4 or G9 ⇒
reported; the owner decides.

## 4. Allowed after the baseline (before the final run)

- The pool size per K and the wait deadline (`AXO_CONSTRUCTION_DEADLINE_MS`) may be set from the inline baseline and a
  smoke run; recorded in §6 with the reason.

## 5. Linux / Docker

Product image (`backend/Dockerfile`), `docker run --cpus 2 --memory 2g` (and `--cpus 4 --memory 4g` if time allows),
same arms and N, 3 repetitions (time budget). Memory from `memory.peak` (cgroup v2) and PSS. Reported as
`LINUX_RUNTIME_ACCEPTANCE`; not used to relax a Windows gate.

## 6. Amendments

- 2026-11-27, after the inline baseline (`receipts/inline_baseline_1a7d0d408.json`) and the IPC smoke, before any
  process-arm load measurement: pool size = K for every arm (no queue inside the executor);
  `AXO_CONSTRUCTION_DEADLINE_MS` default 10 000 ms. Reason: the planner's cooperative clock is 2 000 ms per search, the
  slowest accepted inline request at N=16 was 3.6 s (K=4) and a cold worker start measured 1.7 s; 10 s leaves room for
  all three without letting a stuck job hold a request for long. The arms, N, repetitions and gates of §2–§3 are
  unchanged.
