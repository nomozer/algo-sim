# Coordinated integration handoff — Session 2 (dynamic construction) → integration with Session 1

**Written for:** the owner and the agent who will integrate Session 1 and Session 2. This is a plan only; none of it
was executed. No merge, branch, worktree, push or PR was made for it.

## 1. Identity

| item | value |
|---|---|
| Session 2 branch | `feat/dynamic-construction-planner-model2` |
| Merge-base with `main` | `08b40cc3c` (`main` unchanged since) |
| Last product (code) commit | **`e53cd6ebd`**: dynamic cache namespace covers the Scene3D bridge (`/2`) + presentation schema |
| This run's product commits | `e2852fd04` (admission, route gating, exact comparator, transient cache, real-path hook fix), `d6f473e31` (Scene3D line `depends`), `e53cd6ebd` |
| Earlier Session 2 product commits | `bf48cbe8a`, `a778a41ab`, `f1ef150bb`, `db2ee9a69`, `868e02607`, `5b8a43564`, `176c70cda` |
| Harness-only commits | `98072b993`, `089553a55`, `0c9cae89e`, `0a734c8e0`, `7f2291fc7` (E2E script only; `7f2291fc7` is the Full T3 subject) |
| Docs/evidence-only commits | the run commit(s) after `7f2291fc7` (`git log 7f2291fc7..`) |
| Session 1 branch read at | `feat/model1-text-capability-performance` @ `c05c1c886` |

## 2. Shared files changed by Session 2

Owner decisions are in `../optimized-engine-production-hardening/SHARED_CONTRACT_APPROVAL_RECEIPT.json` and
`SHARED_CONTRACT_APPROVAL_RECEIPT.json` here.

| file | change | default-off behaviour |
|---|---|---|
| `backend/app/ai/adapter4_route.py` | `run_typed_fact_next_v2_route` calls `integration.verified_construction_for_served_result(raw, source, authority=r)` when SERVED; `build_adapter4_response` attaches `alternative_plans` + `dynamic_construction`, or `{"status": "DEFERRED"}` on a transient skip | hook returns at once; envelope byte-identical (tested) |
| `backend/app/main.py` | `ROUTE_D_CACHE_POLICY += integration.dynamic_cache_policy_suffix()` (`""` when off); `_dynamic_construction_deferred` ⇒ a DEFERRED response is not cached | policy `"158:route-d"`; nothing deferred |
| `backend/app/simulation/step_edit_router.py` | mounts the construction router (since `bf48cbe8a`) | routes 404 unless `AXO_CONSTRUCTION_ROUTES` ≠ off |

Not changed by Session 2:
- `registry.py`, `planner.py` (geometry_functions), `engine.py`, `typed_fact_next*.py`;
- Session 1's parser, normalizer, SLM runtime, `hybrid_offline.py`;
- `CACHE_VERSION` (158), `cache_identity.lock.json`, `EVALUATION_CANDIDATE.json`.

## 3. Conflict assessment (read-only: `git merge-tree --write-tree feat/model1-text-capability-performance e2852fd04`)

- **Code:** 0 conflicts.
  - Session 1 edits `hybrid_offline.py`, `adaptive_input_router.py`, the local parser/SLM modules and 4 frontend tests.
  - Session 2 edits `adapter4_route.py`, `main.py` and its own `construction/` package.
  - The interaction point is `hybrid_offline.py:182`, `run_typed_fact_next_v2_route(extraction.payload)`, unchanged on
    Session 1. The hook receives the validated `TypedFactNextPayloadV2` model, which the construction bridge accepts.
- **Docs:** 5 textual conflicts, all in canonical docs (`AI_CONTEXT_BUNDLE.md`, `CODE_INDEX.md`, `CURRENT_STATE.md`,
  `EVIDENCE_INDEX.md`, `OPEN_ISSUES.md`). Both sides prepended entries at the same places. Resolve by keeping both
  entries, and keep `AI_CONTEXT_BUNDLE.md` ≤ 300 lines (consolidate older Session entries).
- **Semantic checks after the merge:**
  1. Session 1 parser changes alter which texts reach Hybrid, which changes the Tier C attach set. Re-run
     `construction_production_hardening.py prospective --split accept4` and `comparator-acceptance --split accept4` as
     exposed regression.
  2. `runtime_identity` fingerprint: Session 1 may change the Hybrid surface. A `CACHE_VERSION` decision is integration's
     (below).

## 4. Integration order (plan only)

```text
Session 1 candidate accepted
  → Session 2 runtime closure accepted (this run)
  → shared-contract reconciliation (resolve the 5 docs conflicts; no code conflicts expected)
  → coordinated merge with owner authorization
  → integrated cache-identity decision (CACHE_VERSION / lock / CURRENT_STATE identity table, one commit)
  → integrated candidate freeze (EVALUATION_CANDIDATE.json, clean detached worktree, separate commit)
  → Full T3 on the exact integrated commit (expect 0 freeze guards red)
  → controlled deployment acceptance (Linux image; admission + memory limits measured there)
  → production feature-enablement review (AXO_DYNAMIC_CONSTRUCTION_MODE, AXO_CONSTRUCTION_ROUTES)
```

Merging code is not enabling the feature. Model 2 stays off and does not have to be enabled with dynamic construction.

## 5. Runtime configuration

| variable | default | meaning |
|---|---|---|
| `AXO_DYNAMIC_CONSTRUCTION_MODE` | `off` | `/api/analyze` attachment hook (`experimental` attaches verified, exactly equivalent plans) |
| `AXO_CONSTRUCTION_ROUTES` | `off` | `/api/simulation/construction/*`: `off` 404 · `authenticated` · `open` (tests) |
| `AXO_CONSTRUCTION_MAX_ACTIVE_SEARCHES` | `2` | admission capacity **per process** (N uvicorn workers ⇒ N × capacity) |
| `AXO_CONSTRUCTION_SEARCH_ENGINE` | unset ⇒ `optimized` (R1+O2) | rollback `legacy-r1`; `optimized-o1` opt-in; `legacy` (R0) single-request debug only |
| `AXO_MODEL2_ADVISOR_MODE` | `off` | V3 only with `trained_policy` + `AXO_MODEL2_POLICY_PATH` + `AXO_MODEL2_POLICY_SHA256` (`e3a7f42a…`) |
| `HYBRID_ROUTE_MODE` | `live` | unchanged |

- **Model 2 provisioning:** needed only if V3 is ever enabled. The artifacts live under
  `%LOCALAPPDATA%/axo-slm/model2-policy/models/` (outside git), and 13 SHA-256 are listed in
  `../search-engine-optimization-model2-v3/MODEL2_VERSION_REGISTRY.json`. The Docker image does not carry them.

## 6. Rollback (each mechanism tested; no history rewrite)

- **Attachment off:** `AXO_DYNAMIC_CONSTRUCTION_MODE=off`. Rows cached by an experimental process carry their own policy
  suffix, so no purge is needed.
- **Routes off:** `AXO_CONSTRUCTION_ROUTES=off` (the default).
- **Engine:** `AXO_CONSTRUCTION_SEARCH_ENGINE=legacy-r1`. It is concurrency-safe; R0 is not a concurrent rollback.
- **Model 2:** `AXO_MODEL2_ADVISOR_MODE=off`.
- **Code:** `git revert` the Session 2 commits.

## 7. Known limitations carried into integration

- **Light routes degrade under construction load** in one process (GIL convoy): `/api/health` p50 ~20–26 ms when idle;
  p95 0.4–2.3 s with K=2 under construction bursts. Admission bounds the active searches, not this effect. The fix is
  worker isolation (a process pool), proposed in `OPEN_ISSUES`, not built.
  - Unreachable with the defaults: routes off, hook off.
- **The deadline is cooperative**, not a hard timeout.
- **R1 is a structural bound**, not a hard byte limit. There are no container memory or CPU limits in compose.
- **Linux/Docker runtime acceptance:** `NOT_MEASURED` (Docker daemon not running on the dev host).
- **External independence:** `NOT_MEASURED`.
- **Tier C-live** (Gemini): `NOT_MEASURED`.

## 7b. Evidence and freeze identity

- **Historical freeze:** `--verify-historical` PASS (127 files, tree `7bd85b6e…`, commit `4978ac01f`).
- **Current freeze:** expected drift. The 12 freeze/measured-system guards are red on Session 2 as on its base.
  Integrated re-freeze only after both sessions are in one measured tree.
- **Test receipts:** `receipts/` and `e2e/` in this run.
