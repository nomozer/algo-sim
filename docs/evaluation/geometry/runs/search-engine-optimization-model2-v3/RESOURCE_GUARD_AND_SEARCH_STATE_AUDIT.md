# Resource guard semantics, candidate guard, and search-state identity audit

This file merges three deliverables: `RESOURCE_GUARD_SEMANTICS_AND_SAFETY_AUDIT.md`,
`RESOURCE_GUARD_CANDIDATE_BENCHMARK.json` (receipts are in `RESOURCE_AND_CONCURRENCY_REGRESSION.json`) and
`SEARCH_STATE_IDENTITY_AND_CACHE_AUDIT.json`.

## 1. Legacy guard R0 (`planner.py`, still the default)

| Aspect | Behaviour (read from code, confirmed by measurement) |
|---|---|
| Start / stop | `tracemalloc.start()` at the start of each `plan()`; `tracemalloc.stop()` in `_base_telemetry` at every return |
| What it measures | **Process-global** Python allocation peak (all threads), not per request and not RSS |
| Check | Every loop iteration: `get_traced_memory()` peak > `max_memory_mb` (128 MiB) ⇒ `SEARCH_RESOURCE_LIMIT`, or stop and keep the plans found so far |
| Other bounds | `max_depth` 8 (+pending), `max_expanded_states` 250, `max_candidate_operators` 600, `max_graph_nodes` 96 per state, `max_wall_clock_ms` 2000, `max_plans` 3 |
| Measured headroom | Max peak over 360 synthetic searches was 4.77 MiB, and 4.92 MiB over 508 problems including exposed. The 128 MiB limit never binds. |
| Cost | Allocation tracing slows the whole search 4–6× (Session 2 perf receipts) |
| **Concurrency defect** | Two concurrent searches showed one search with peak 0 in 5/5 trials (its guard was blind because the other search's `stop()` turned tracing off). 4-thread stress: 7 of 12 searches blind. FastAPI runs these sync endpoints in a thread pool, so this can happen in production. |
| **Side effect** | `plan()` stops tracing started by anyone else in the process (`external_tracing_still_active_after_plan = false`) |
| Timeout / cancellation | Wall clock is checked per expansion. There is no cooperative cancellation hook; a sync request runs to its own bound. |

## 2. Candidate R1: structural accounting (`SearchBudget(resource_guard="structural")`, opt-in)

R1 has no global state and no tracemalloc. Each search keeps its own counters. Any violation behaves exactly
like a legacy memory violation: it fails closed with `SEARCH_RESOURCE_LIMIT`, or stops while keeping
already-verified plans.

| Bound | Limit | Max observed (508 problems, default budgets) | Max observed (wide stress budgets) |
|---|---:|---:|---:|
| Frontier states | 600 | 342 | 86 |
| Objects per state | 256 | 59 | 42 |
| Exact coordinate numerator/denominator bits (new objects) | 4096 | 11 | 12 |
| Generated states (`max_candidate_operators`, unchanged) | 600 | — | — |

**Why this bounds memory.**
- Each generated state consumes one candidate-operator slot, so at most 600 states are ever retained
  (frontier and visited).
- Each state holds ≤ 256 objects and ≤ 96 proof nodes.
- Every exact coordinate has ≤ 4096-bit numerators and denominators.

Resident search memory is therefore bounded by a product of fixed constants, independent of wall clock and
of other requests. It is **not a hard byte limit**: the constant per object is implementation-dependent. R1
does not claim to be one; a process-level hard limit (R3) was not needed, because measured use is 25–30×
below the old limit.

R2 (sampled monitoring) was rejected. Its cost is tracing itself, not the sampling of
`get_traced_memory`, and process RSS is shared by concurrent requests, so it cannot attribute memory to one
search.

**Semantic diff vs R0.**
- The 128 MiB Python-allocation check is replaced by three structural checks.
- Telemetry `peak_memory_kib` becomes `null`, and `structural_counters` is added.
- Outputs are identical on every measured problem (`v3_equivalence*.json`: 628/628 first-plan and
  full-search identical).

Rollback: `resource_guard="tracemalloc"`, the default, which is unchanged.

**`RESOURCE_GUARD_ADOPTION = PENDING_OWNER_APPROVAL`.** R1 is implemented opt-in. It is wired to products
only through `AXO_CONSTRUCTION_SEARCH_ENGINE=optimized`, which defaults to `legacy`.

## 3. Search-state identity and reuse

- **`canonical_state_signature`** hashes affine chart coordinates, relations, pending constructions and
  aliases. It does **not** include the Gram metric. It is used only (a) for visited-state deduplication
  inside one search, where frame and metric are fixed, and (b) to join the M0 and policy search trees of the
  same problem during offline labelling. Nothing is reused across problems or requests by signature.
  Datasets keep `problem_id` on every state, so equal signatures from different families (same affine chart,
  different metric) are never merged. **Correct as used.** Do not use it as a cross-request cache key
  without adding the metric.
- **Visited policy** (unchanged): a state is re-pushed only when reached at a smaller depth. With policy
  offsets, a second path to the same geometric state can carry a lower accumulated policy cost and is still
  dropped. This changes ordering only: the state, and therefore every continuation, is already in the
  frontier. Proof-graph lineage may differ, but plans with the same footprint are deduplicated anyway. No
  dominance pruning was added.
- **Operator reuse (O2)**: the key is operator id + exact input values (frozen `Fraction` dataclasses) +
  params. One dict per search; the metric is fixed per search. Kernel errors are cached and re-raised.
  Unhashable inputs (solids) are executed every time. Hit rate is 89.5% (21 067 / 23 541) on full searches.
  Final L0–L4 replay (`verify_full_proof_and_scene`) is independent and never uses the cache.
- **Duplicate-plan verification skip (O1)**: a goal-complete state whose plan footprint (operator multiset
  plus derived geometry keys) equals an already verified, collected plan is discarded without replay. Such a
  state could never be served (legacy discards it after replay). 1 656 replays were skipped on 508 problems.
  The only theoretical difference: legacy keeps expanding a duplicate goal state whose own replay fails.
  This was not observed in 628 problems. When an `ExperienceLog` is attached, replay always runs so that
  training labels keep their meaning.
