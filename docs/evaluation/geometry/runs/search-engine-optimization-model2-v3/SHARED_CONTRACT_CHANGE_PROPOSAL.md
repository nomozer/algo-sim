# SHARED_CONTRACT_CHANGE_PROPOSAL — addendum (search engine, resource guard, Model 2 identity)

Extends `../dynamic-construction-planner-model2/SHARED_CONTRACT_CHANGE_PROPOSAL.md`, which is unchanged:
it covers the `adapter4_route.py` wiring diff and the 5 deferred `/33` Registry additions. **Nothing in this
addendum was applied to a shared or locked file.** Every change below is inside
`backend/app/simulation/construction/` and is dormant by default.

| # | Proposal | Owner / approval needed | Compatibility | Rollback |
|---|---|---|---|---|
| 1 | Adopt structural resource guard R1 (`resource_guard="structural"`) as the default of `SearchBudget` | Owner: resource-limit semantics change (Python allocation peak → structural bounds; `peak_memory_kib` → `null`) | Outputs identical on 628/628 problems. Fixes the R0 concurrency blind-guard defect. | Set the field back to `"tracemalloc"` |
| 2 | Turn on operator-result reuse and the duplicate-plan replay skip by default | Session 2 owner + reviewer | Output-identical (628/628); final L0–L4 replay is untouched | Flags `False` |
| 3 | Request-level deadline (`plan(deadline=…)`, `plan_with_policy_fallback(share_deadline=True)`) as the route contract instead of a per-phase wall clock | Owner: API latency contract | Additive parameter; legacy callers unaffected | Omit `deadline` |
| 4 | Model 2 controller C\* (guidance until the first verified plan, M0 continuation on stall 20, no restart) as the `trained_policy` behaviour | Owner, only if Model 2 is ever promoted | Env-gated: `AXO_MODEL2_POLICY_FIRST_PLAN_ONLY`, `…_STALL_EXPANSIONS`, `…_RESTART=0` | Unset env |
| 5 | Wire the dynamic planner into `/api/analyze` (`adapter4_route.py`, `main.py`) | **Shared-contract owner** (unchanged blocker) | See the original proposal | — |
| 6 | Cache identity: if dynamic construction ever enters `/api/analyze`, the cache fingerprint must cover planner version, `SearchBudget` fields, search-engine mode, and Model 2 artifact SHA-256 + feature schema + operator contract | Shared-contract owner (`runtime_identity.py`, `cache_identity.lock.json`) | `CACHE_VERSION` bump + invalidation test required at that time | — |
| 7 | Alternative-plan envelope: `alternative_plans` unchanged; first-plan-first streaming is **not** proposed (the runtime still waits for the full bundle) | — | — | — |

Status: `MAIN_ANALYZE_INTEGRATION = BLOCKED_SHARED_CONTRACT_APPROVAL`, `RESOURCE_GUARD_ADOPTION = PENDING_OWNER_APPROVAL`.
