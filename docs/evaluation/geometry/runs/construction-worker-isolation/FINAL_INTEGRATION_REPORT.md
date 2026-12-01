# Construction worker isolation & integrated candidate — final report

**Written for:** the owner (adoption, merge and enablement decisions) and the next integrator. Every number below comes
from a file in this run directory; `run.json` lists the commits and commands.

**Branch:** `feat/axo-coordinated-hybrid-integration` (WT3). **Final product commit:** `e7fe3f0e1`. **Freeze:** `6cf9a0802`
(145 files, tree `c7adfc72903136c3…`, `CACHE_VERSION 159`). **Full T3:** `FULL_PRODUCT_GATE_PASS` on `531a6cf60`.
Nothing merged into `main`, nothing pushed, no PR, no deployment, no live provider call.

## 1. Owner decisions taken during the run

1. Take over WT3 (idle and clean), merge the missing Session 2 delta there, and build worker isolation on the integrated tree.
2. Keep `CACHE_VERSION 159` and re-freeze (no cache bump).
3. Make the process pool the default construction execution if it passes the preregistered gates (`inline` = rollback).
4. Start Docker Desktop for the Linux measurement (it was stopped again afterwards).

## 2. What changed

**Session 2 delta.** One merge commit, `1a7d0d408`, brought in `00fd025e8`. The earlier "0 code conflicts" held only
against Session 1. Against WT3, whose P4 edits touched the same lines, there were 3 code conflicts. Two semantic
conflicts surfaced and were fixed:

- **Comparator `/2`.** A pure number is `unit None` in Hybrid and `"1"` in the bridge since P4, so numeric problems
  never attached. They are now treated as the same unit.
- **`analyze_text` pairing.** It now pairs the Adapter /4 envelope with the payload the planner actually used.

Details are in `SHARED_CONTRACT_RECONCILIATION.md`.

**Worker isolation.** `construction/worker_pool.py` is a persistent pool of spawned processes, sized to the admission
capacity, so there is no hidden queue.

- **Where search runs.** The CPU part of the `/api/analyze` hook runs in the pool: bridge, planner R1+O2, L0–L4, Scene3D
  bundle. So do the three construction routes.
- **What stays in the API process.** Hybrid, the exact comparator, the attach decision and the cache policy. See
  `CONSTRUCTION_WORKER_ISOLATION_SPEC.md`.
- **Admission slots.** A slot is taken before the job is submitted. It is released only when the job really ends.
- **Deadline.** Each request has a caller deadline of 10 s. There is no hard kill of a running job.
- **Failures.** A worker death, a timeout or an invalid result becomes a transient skip (`DEFERRED`, not cached). On the
  routes it becomes 503 or 504.
- **Lifecycle.** Workers are lazy, or pre-spawned only when a construction path is on. They drop secrets and never import
  `app.main`, the database or a model runtime. They exit if the API process dies, and are reaped at shutdown.

## 3. Results against the preregistered gates

These are the `process:2` gates from `WORKER_ACCEPTANCE_PREREGISTRATION.md`. That file was committed (`75a62caf1`) before
the final benchmark. Values are the median over 5 repetitions of each cell's p95, on Windows with N=16 clients.

| gate | inline:2 | process:2 | threshold | result |
|---|---:|---:|---|---|
| G1 `/api/health` p95 | 2 292 ms | **31 ms** (−98.7 %) | ≥ 80 % less and ≤ 200 ms | PASS |
| G2 `/api/auth/me` p95 | 1 016 ms | 6.5 ms | ≤ 20 % of inline | PASS |
| G3 single request p50 (N=1) | 175 ms | 140 ms | ≤ inline + max(100 ms, 25 %) | PASS |
| G4 accepted throughput | 6.1 req/s | 7.1 req/s | ≥ 80 % of inline | PASS |
| G5 exactness | — | IPC 37/37 identical (Windows and Linux); same served-answer set | identical | PASS |
| G6 correctness | — | construction suites in both modes; 0 answer mismatches; 0 unverified plans attached | — | PASS |
| G7 lifecycle | — | graceful stop: 0 survivors; API hard-killed: workers exit in under 1 s; crashed worker replaced | — | PASS (after the fix in `17db75025`) |
| G8 memory (sampled tree peak) | 136 MB | 280 MB | ≤ 433 MB and ≤ 1 024 MB | PASS |
| G9 overload | only 503 capacity | only 503 capacity; recovery 200 after every cell | — | PASS |

The other arms, also at N=16:
- `process:1`: `/api/health` p95 48 ms, but throughput 3.6 req/s, so G4 fails.
- `process:4`: `/api/health` p95 38 ms, 9.4 req/s, 443 MB.

The convoy was first reproduced on the merged tree before any worker code (`inline_baseline_1a7d0d408.json`):
- K=1: 1.1–1.5 s.
- K=2: 2.0–2.2 s.
- K=4: 3.9–4.4 s.

A confirmation run on `17db75025`, on a busier host, gave `process:2` 118–122 ms against 2.0–2.8 s for inline.

**Linux** (product image `python:3.12-slim`, WSL2, cgroup v2, load client inside the same container;
`LINUX_WORKER_RUNTIME_ACCEPTANCE.json`):

| limits | inline:2 `/api/health` p95 N=16 | process:2 | process:2 p50 N=1 | cgroup peak |
|---|---:|---:|---:|---:|
| 2 CPU / 2 GiB | 876 ms | 99 ms | 267 ms (inline 149 ms) | 351 MiB |
| 4 CPU / 4 GiB | 932 ms | 17 ms | 105 ms (inline 129 ms) | 359 MiB |

With only 2 CPUs, two workers, the API and the client compete for the cores, so single-request latency rises. That is a
sizing fact for a small VPS: with 2 vCPU, one worker or K=1 is the safer setting.

**Defects found by this run's own tests and measurements, all fixed:**
1. A crashed worker never returned its slot (red test first).
2. Workers were orphaned when the API interpreter was hard-killed.
3. A warm start still paid about 3 s of imports on the first job.
4. Full T3 caught two rule violations in the new code: a dynamic import, and `app.ai` imported outside `integration.py`.

## 4. Preservation checks

- **Prospective sets** (opened earlier, so these are regression only): accept4 Tier A 118/120 with R0 identity 120/120,
  and Tier C 38/38 attached and `EQUIVALENT` through the worker. accept3 Tier C 37/37.
- **Comparator:** 0/212 false equivalences.
- **Negatives:** 352/352 true negatives refused per split. 8 cube "missing" mutations per split are now served, with
  exactly the full problem's answer in 16/16 cases. The remaining edge still determines the cube since P3, so this is a
  generator mislabel (`ISSUE-EVAL-CUBE-MISSING-MUTATION-IS-NOT-A-NEGATIVE`), not a wrong serve.
- **Model 2:** 13/13 artifacts match the registry's SHA-256. V3 runs in a worker, with the SHA pin, and gives bodies
  identical to inline. No training was done, and the advisor stays `off`.
- **Browser** (`REAL_ANALYZE_BROWSER_ACCEPTANCE.json`): 10/10 preregistered attempts passed, and every attempt is kept.
  - Tier B: 5/5.
  - Tier C-offline: real `/api/analyze`, 25 cases, all `EQUIVALENT`, 0 page errors, 0 machine-id leaks.
  - Time to usable on a cache miss: p50 886 ms, p95 1 596 ms.
  - On a cache hit, the HTTP response is faster (302 ms against 1 061 ms for the first case), but time to usable stays
    about the same (p50 917 ms) because canvas rendering dominates.
- **Cache:** the lock is unchanged and verified (`5de9df79…`). The default policy is `159:route-d`. The experimental
  namespace changed (`:dyn:a1cf5cc9d008`), so old experimental rows are never served.

## 5. Decision matrix

| gate | status | evidence |
|---|---|---|
| REPOSITORY_BASELINE_INTEGRITY | PASS | `INTEGRATED_BASELINE_RECONCILIATION.md` |
| WT3_OWNERSHIP_VERIFIED | PASS (idle and clean; taken over by owner decision) | same |
| SESSION1_CANDIDATE_STATUS | INTEGRATED (in WT3 since `f8c0f9d75`); independent acceptance NOT_MEASURED | Candidate 159 reports |
| SESSION2_DELTA_IDENTIFIED | PASS | `SESSION2_DELTA_INTEGRATION_REPORT.json` |
| SESSION2_DELTA_INTEGRATED | PASS (`1a7d0d408`) | same |
| SHARED_CONTRACT_RECONCILIATION | PASS (3 code and 4 docs conflicts, 2 semantic fixes) | `SHARED_CONTRACT_RECONCILIATION.md` |
| INLINE_GIL_CONVOY_REPRODUCED | PASS | `receipts/inline_baseline_1a7d0d408.json` |
| CONSTRUCTION_WORKER_IMPLEMENTED | PASS | `CONSTRUCTION_WORKER_ISOLATION_SPEC.md` |
| WORKER_POOL_LIFECYCLE | PASS | `WORKER_LIFECYCLE_AND_FAULT_ACCEPTANCE.json` |
| WORKER_IPC_EXACTNESS | PASS (37/37 on Windows and Linux) | `CONSTRUCTION_IPC_EXACTNESS_REPORT.json` |
| WORKER_FAILURE_RECOVERY | PASS (crash, broken pool, invalid output, timeout, parent death) | lifecycle report and tests |
| WORKER_CANCELLATION_SAFETY | PASS (slot held until the job ends) | tests |
| ADMISSION_CONTROL_PRESERVED | PASS | `WORKER_ADMISSION_AND_DEADLINE_REPORT.json` |
| REQUEST_DEADLINE_COMPLIANCE | PASS for the caller wait; NO HARD KILL (cooperative inner clock) | same |
| LIGHT_ROUTE_LATENCY_GATE | PASS | `LIGHT_ROUTE_LATENCY_BENCHMARK.json` |
| CONSTRUCTION_LATENCY_GATE | PASS on Windows and Linux at 4 CPU; on Linux at 2 CPU single-request p50 is 267 ms against 149 ms inline (sizing) | Windows and Linux reports |
| AGGREGATE_MEMORY_GATE | PASS (280 MB tree, 351–359 MiB cgroup) | `AGGREGATE_MEMORY_AND_CPU_REPORT.json` |
| CPU_RESOURCE_GATE | PASS at 4 CPU; 2 CPU is tight (see above) | Linux report |
| LOW_END_DEVICE_ACCEPTANCE | PARTIAL: container limited to 2 CPU / 2 GiB; no physical 4–8 GiB device | Linux report |
| OPTIMIZED_M0_CORRECTNESS | PASS (Tier A 118/120, R0 identity 120/120) | `receipts/prospective_accept4_17db75025.json` |
| OPERATOR_REUSE_CORRECTNESS | PASS (same as above; O2 is part of the engine) | same |
| EXACT_ANSWER_COMPARATOR_GATE | PASS (66/66 and 59/59 `EQUIVALENT`) | `receipts/comparator_*.json` |
| FALSE_EQUIVALENCE_GATE | PASS (0/212) | same |
| TRANSIENT_CACHE_RECOVERY | PASS (real HTTP test, process mode) | `test_dynamic_analyze_hook.py` |
| MODEL2_V3_ARTIFACT_INTEGRITY | PASS (13/13) | `MODEL2_V3_PRESERVATION_REPORT.json` |
| MODEL2_V3_RUNTIME_COMPATIBILITY | PASS (worker identical to inline) | same |
| MODEL2_CONTINUAL_LEARNING_PRESERVED | PASS (pipeline unchanged, not run) | same |
| MODEL2_ADOPTION_DECISION | `MODEL2_NO_INCREMENTAL_PRODUCT_GAIN`; V3 stays `V3_EXPERIMENTAL_CANDIDATE`, off | same |
| MAIN_ANALYZE_FLAG_OFF_COMPATIBILITY | PASS (off: no slot, no worker, policy `159:route-d`) | tests and cache report |
| TIER_A_ACCEPTANCE | PASS (regression; accept4 is not blind) | prospective receipts |
| TIER_B_ACCEPTANCE | PASS (5/5) | browser report |
| TIER_C_OFFLINE_ACCEPTANCE | PASS (5/5 attempts, 25 cases) | browser report |
| TIER_C_LIVE_ACCEPTANCE | NOT_MEASURED (`ALLOW_LIVE_AI=0`) | — |
| BROWSER_TIME_TO_USABLE | MEASURED (cache-miss p50 886 ms, cache-hit p50 917 ms, Tier B p50 2.1 s) | browser report |
| WRONG_SERVED_GATE | PASS (0 wrong answers; 8 per split are mislabelled negatives served correctly) | cube check receipt |
| LINUX_RUNTIME_ACCEPTANCE | MEASURED_IN_CONTAINER (product image, cgroup limits, dev-host WSL2, not the VPS) | Linux report |
| EXTERNAL_INDEPENDENCE | NOT_MEASURED (no independent corpus provided) | — |
| WORKER_ADOPTION_DECISION | **PROCESS_ISOLATION_PREFERRED** (default `process`, per owner rule; rollback `inline`) | §3 |
| CACHE_IDENTITY_STATUS | UNCHANGED, lock verified (159) | `INTEGRATED_CACHE_IDENTITY_REPORT.json` |
| HISTORICAL_FREEZE_INTEGRITY | PASS (Candidate 159 manifest kept in git; `--verify-historical` PASS) | T3 report |
| INTEGRATED_REFREEZE_STATUS | DONE (`6cf9a0802`; C21 templates rebound and still PENDING) | `CANDIDATE_FINAL_IDENTITY.json` |
| INTEGRATED_FULL_T3 | **FULL_PRODUCT_GATE_PASS** (`531a6cf60`) | `INTEGRATED_FULL_T3_REPORT.json` |
| PUBLICATION_SAFETY | BLOCKED: 220 traceback lines in 11 historical Session 2 logs; this run's files 0 | `ISSUE-OPS-PUBLICATION-SESSION2-HISTORICAL-LOG-TRACEBACKS` |
| ROLLBACK_VERIFIED | PASS (`inline` measured and tested; hook and routes off tested; `legacy-r1` tested in suites) | tests and benchmark |
| COORDINATED_INTEGRATION_READINESS | PASS on the branch | this report |
| MAIN_MERGE_READINESS | BLOCKED: `main` moved 5 commits (not integrated), publication waiver pending, owner authorization | `ISSUE-OPS-MAIN-ADVANCED-AFTER-08B40CC3C` |
| PRODUCTION_ENABLEMENT_STATUS | NOT_READY: needs a separate review; the latency blocker is resolved on the branch; Tier C-live, VPS run and independent data are still missing | — |

## 6. What the owner decides next

1. **Publication exceptions** for the 11 Session 2 logs, or another decision. Push is blocked until then.
2. **Authorization to merge `main` (`dead8cefb`) into the integration branch.** That merge needs a re-run of the cache
   identity check, the freeze and Full T3, and only then a merge into `main`.
3. **Production enablement review.** For a small VPS: K and worker count from the 2-CPU numbers (1 worker on 2 vCPU),
   a Linux run on the real host, and a live-provider budget if Tier C-live is wanted.
4. **Repairing the shared `backend/.venv`**, once the agents that use it have coordinated.
