# Phase D.2 — P0 Baseline Reconciliation Report

> **Task Slug:** `targeted-runtime-optimization`
> **Reconciled From:** `docs/evaluation/geometry/runs/performance-baseline-profiling/` (preserved untouched byte-for-byte)
> **Machine Receipt:** [D1_BASELINE_RECONCILIATION_RECEIPT.json](D1_BASELINE_RECONCILIATION_RECEIPT.json)
> **Policy:** `ALLOW_LIVE_AI = 0`, `0` external/paid AI calls, `HEAD = 9e22dcbf2`, `CACHE_VERSION = 158`.

---

## 1. Preflight Verification (P0.1)

| Check | Verified State |
| :--- | :--- |
| Branch / HEAD | `main` · `9e22dcbf2765c1138924cb77f9921a891f0499d0` (`28` ahead, `0` behind `origin/main = d482ae988`) |
| Git Hygiene | `TRACKED_DIRTY = 0`, `MERGE_HEAD = False`, `REBASE = False`, `INDEX_LOCK = False`, 4 parallel worktrees untouched |
| Docker Containers | `polish-backend` Up/healthy (`127.0.0.1:8000`), `polish-pg` Up (`127.0.0.1:47432`); real `algo-sim-backend-1` & `algo-sim-db-1` `Exited (0)` untouched |
| GPU & Local SLM | NVIDIA GeForce GTX 1650 (driver `610.62`, `4096 MiB` total / `3707 MiB` free VRAM); provisioned runtime is CPU-only `llama.cpp-b12470-win-cpu-x64` (`Qwen3-0.6B-AxoV9-Q4_K_M.gguf`, `sha256: 73f1484b…`) |
| Governance | `lock_cache_identity.py --verify` PASS (`158`), `freeze_evaluation_candidate.py --verify` PASS (`132` files, `c1441331996961cd…`), `check_publication_safety.py --range origin/main..HEAD` PASS (`0` violations) |

---

## 2. Reconciled Discrepancies (P0.2 – P0.6)

### P0.2 — Model 1 Downstream Discrepancy (`0/12` SERVED in D.1)
- **Root Cause (Two-Part):**
  1. **Harness Contract Bug (`HARNESS_WIRE_VS_CANONICAL_MISMATCH`):** D.1's scratch profiler passed `ext.wire_payload` (compact wire format) into `adapter4_route.run_typed_fact_next_v2_route(...)` instead of `ext.canonical_payload`, causing all 9 `extraction_ok` outputs to fail immediately with `REFUSED/INVALID_TYPED_FACT_NEXT`.
  2. **Genuine Local SLM Capability Ceiling (`MODEL1_GROUNDING_LIMITATION`):** When re-tested cleanly on `ext.canonical_payload`, **`1/12`** reached `SERVED` (`D1-113`), while the other 8 failed closed legitimately at Source Gate (`QUESTION_CONTEXT_UNSUPPORTED`: 3, `SOURCE_OBJECT_MISMATCH`: 3, `UNGROUNDED_VALUE`: 2). Through the full production `offline-lab` route (`prepare_local_slm_v9_hybrid`), **`2/12`** reached `SERVED` (`D1-050`, `D1-113`). On 6 additional verified deterministic-SERVED problems run with pure SLM (`allow_parser_reconcile=False`), `4/6` passed JSON extraction but **`0/6`** passed strict Source Gate (`SOURCE_OBJECT_MISMATCH`: 3, `PREDICATE_NOT_IN_QUOTE`: 1).
- **Conclusion:** Extraction JSON validity ≠ downstream mathematical `SERVED`. Local SLM end-to-end successful-serving throughput is recorded honestly as **`INSUFFICIENT_SUCCESSFUL_WORKLOAD`**; we do NOT relax Source Gate validation.

### P0.3 — Model 2 Static Continuity (`continuity_valid_count = 0` vs `35/35`)
- **Classification:** **`HARNESS_AGGREGATION_BUG`**.
- **Root Cause:** `validate_construction_continuity(scene3d)` returns `list[dict[str, str]]` where an **empty list `[]` means VALID (`0` issues)**. D.1's harness evaluated `bool([])`, which is `False`, inverting 35/35 valid scenes to `0`.
- **Re-Verification:** Re-running all 35 SERVED cases checking `len(issues) == 0` yields **`35/35 VALID (0 invalid)`**. Zero product defect.

### P0.4 — Concurrency Workload Contamination
- **Confirmed Discrepancy:** D.1 chose `det_problems` by `local_parser_status == LOCAL_PARSE_COMPLETE` without verifying that downstream Source Gate + Exact Kernel returned `route_d.status == "SERVED"`. 3 of the 10 cases were refused downstream (and never cached), contaminating D.1's `cache_hit` (`15 hit + 9 refusal`), `uncached_deterministic` (`7 miss + 3 refusal`), and `mixed` (`10 hit + 2 miss + 8 refusal`) ratios.
- **Corrected Pure Corpus Pools (120-case D.1 corpus under `prepare_local_first_hybrid`, `ALLOW_LIVE_AI=0`):**
  - **Pure Verified Deterministic `SERVED` (cacheable):** **`27` problems** (100% guaranteed `route_d.status == "SERVED"`).
  - **Pure Verified `REFUSED`:** **`93` problems** (split into expected mathematical/scope refusals vs `LOCAL_PARSE_PARTIAL` refusals).
  - Phase D.2 BEFORE/AFTER harness (`CORRECTED_PERFORMANCE_BASELINE.json`) uses strictly verified pure pools with exact 70/20/10 mixed ratios and counts ONLY `SERVED` responses in successful-serving RPS.

### P0.5 — E2E Step Count (`formationStepCount = 5` vs `renderedStepCount = 4` / `Bước 4/4`) & Real RSS
- **Step Count Root Cause (`INTENTIONAL_NO_ANSWER_SPOILER_FILTER`):** For `E2E_PROBLEM`, backend `formation.steps` contains 5 entries: Step 0 (points `A,B,C,D,S`), Step 1 (base `ABCD`), Step 2 (lateral edges `SA..SD`), Step 3 (solid `S.ABCD`), and **Step 4 (`kq_q1`: `"Thể tích S.ABCD bằng 16/3."`)**. `buildPedagogicalConstructionPlan` (`frontend/src/simulations/domains/geometry/scene3d-semantic-policy.ts:16885`) intentionally excludes the pure numeric answer step `kq_q1` from the visible construction steps (`Bước 4/4`) per `output-policy/1` no-spoiler policy. Zero construction steps are lost.
- **RSS Measurement Fix:** D.1's `CONCURRENCY_BASELINE_RECEIPT.json` read key `"rss_mib"` (returning `None`/`0.0`) on the Windows `venv` launcher stub (`4.2 MiB`) instead of the actual child `python.exe` uvicorn worker PID. Phase D.2's harness sums actual process-tree `working_set_mib` / `peak_working_set_mib` (via Win32 `CreateToolhelp32Snapshot` + `GetProcessMemoryInfo`), plus `docker stats --no-stream` for `polish-pg` and `llama-server.exe` PID.

### P0.6 — `local_geometry_parser.py` Regex Compilation vs Matching Forensics
- **Correction to D.1 Hypothesis:** Python's `re._cache` (`re._MAXCACHE = 512`) did **NOT** overflow or evict (`sweep_120_evictions = 0` across all 120 cases; `345` total unique patterns compiled).
- **Actual Root Causes Proved:**
  1. **Cold-Branch Lazy Compilation (`35.86%` of 120-case sweep; up to `859.6 ms` on `D1-002`):** Uncompiled regex strings (including solid-name-interpolated patterns like `(?:\s+S\.ABCD)?` inside large quantity regexes) compile on first request hitting that branch (`D1-001`: `172` compiles / `567.5 ms`; `D1-050`: `122` compiles / `361.8 ms`, dropping to **`0.449 ms` with `0` compiles** once warm; `D1-002`: `171` compiles / `859.6 ms`).
  2. **Warm Non-Compile Matching Tail (`48–118 ms`):** Even after warmup (`0` compiles), specific multi-clause cases (`D1-025`: `118.5 ms`, `D1-110`: `75.2 ms`, `D1-026`: `66.0 ms`, `D1-029`: `48.0 ms`) spend substantial CPU in repeated regex scanning/backtracking. Both causes are targeted in P8.
