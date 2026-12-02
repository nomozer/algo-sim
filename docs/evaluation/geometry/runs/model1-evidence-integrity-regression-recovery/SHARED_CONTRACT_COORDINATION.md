# SHARED_CONTRACT_COORDINATION — Model 1 & Session 2 Integration Readiness

**Run ID:** `model1-evidence-integrity-regression-recovery`  
**Model 1 Branch:** `feat/model1-text-capability-performance` (`HEAD = a4fd6fb026539c973b150c2b7fb7437593074493`, uncommitted working tree preserving Session 1 Model 1 work + P0/P1 fixes)  
**Session 2 Branch Re-Audited:** `feat/dynamic-construction-planner-model2` (`HEAD = f1ef150bbcb8c523faa8c3a12792115b4b8878d3`, advanced `+2` commits beyond `bf48cbe8a`: `a778a41ab` & `f1ef150bb`)  
**Common Baseline (`main` / `origin/main`):** `08b40cc3cff9c2a66adec60dfa0b5b3808f82a62`  
**Shared Contracts Mutated Here:** **`NONE`**

---

## 1. Session 2 Delta Audit (`08b40cc3c..f1ef150bb`)

Verified by `git diff --name-only 08b40cc3c..f1ef150bb` on the Session 2 worktree:
- **Locked Shared Contracts (`0` overlaps, byte-identical to `main` on BOTH branches):**
  - `backend/app/simulation/geometry_functions/registry.py` (`geometry-functions/33`)
  - `backend/app/simulation/geometry_functions/planner.py` (`geometry-fact-planner/26`)
  - `backend/app/simulation/geometry_functions/engine.py` (`geometry-function-engine/24`)
  - `backend/app/ai/adapter4_route.py` (`hybrid-simulation-adapter/4`)
  - `backend/app/ai/typed_fact_next_extraction.py` & `backend/app/simulation/geometry_functions/typed_fact_next*.py`
  - `backend/app/main.py` (`CACHE_VERSION = "158"`)
  - `backend/app/runtime_identity.py`
  - `backend/cache_identity.lock.json`
  - `docs/evaluation/semantic-benchmark/EVALUATION_CANDIDATE.json` (`4978ac01f`, `7bd85b6e...`)
- **Backend File Overlap:** **`0` files**. Session 2 touches only `backend/app/simulation/construction/**` (`presentation_adapter.py`, `integration.py`, `model2_advisor.py`, `needle3_worker.py`, `operators.py`, `router.py`, `state.py`, `step_edit_router.py`), Session 2 scripts/tests, and Session 2 run docs. Model 1 touches only `backend/app/ai/{compositional_clause_analysis,slm_verified_normalizer,local_geometry_parser,local_slm_extractor,local_slm_runtime,adaptive_input_router,hybrid_offline}.py`, `run_model1_independent_acceptance.py`, and Model 1 tests/docs.
- **Frontend File Overlap:** **`0` files**. Session 2 modifies `SimulationWorkspace.tsx`, `ConstructionPlanSwitcher.tsx`, `Scene3DExplorer.tsx`, `construction-plan-bundle.ts`, `multiplan-scene3d-fixtures.json`, `dynamic-construction-scene3d.test.tsx`, and `verify-session2-dynamic-construction-e2e.mjs`. Model 1 modifies **zero** frontend production code (`SimulationWorkspace.tsx` left byte-identical to `main`) and touches only targeted timeouts on 4 unrelated test files (`axo-runtime-recovery.test.tsx`, `axo-continuous-construction-invariants.test.tsx`, `axo-cross-family-scene3d-acceptance.test.tsx`, `step-continuity-and-scene-invariants.test.tsx`).
- **Canonical Docs Overlap:** Both branches update `docs/{AI_CONTEXT_BUNDLE,CODE_INDEX,CURRENT_STATE,EVIDENCE_INDEX,OPEN_ISSUES}.md` via top-prepend entries (trivial sequential reconciliation during integration).

---

## 2. Model 1 Shared-Contract Proposals (P1–P3) Readiness Status

| Proposal | Target File (Locked) | Purpose | Current Status | Verification Ready |
|---|---|---|---|---|
| **P1** `model1_semantic_fingerprint` | `backend/app/runtime_identity.py` (`hybrid_surface()`), `backend/app/main.py`, `backend/cache_identity.lock.json` | Bind Model 1 module fingerprint (`9074c5ba...`) directly into global `CACHE_IDENTITY_KEY` so semantic Model 1 changes automatically miss stale shared caches without manual string bumps. | `INTEGRATION_READY_ON_APPROVAL` | `local_slm_runtime.py::compute_model1_semantic_fingerprint()` hardened with stat-signature check (`test_p3_proposal1_semantic_fingerprint_detects_module_edit_without_version_bump` PASS). |
| **P2** Gemini `L4`/`L5` transport | `backend/app/ai/typed_fact_next_extraction.py` | Surface malformed/unquoted transport payloads cleanly and capture live L4/L5 wire payloads before normalization. | `BLOCKED_LIVE_CAPTURE_APPROVAL` | Offline fail-closed transport parser checks PASS (`test_p3_proposal2_transport_extractor_stays_fail_closed_on_malformed_and_unquoted_wire`); `ALLOW_LIVE_AI=0` enforced (`0` live Gemini calls). |
| **P3** `C10` cube-from-diagonal | `backend/app/simulation/geometry_functions/{engine,registry}.py` | Deduce cube edge `a^2 = d_space^2 / 3` & `a^2 = d_face^2 / 2` in Exact Kernel while keeping Source Gate strict on quotes. | `PROTOTYPE_VERIFIED_AWAITING_SHARED_LOCK` | Exact squared-rational prototype & Source Gate non-bypass proven in `test_p3_proposal3_cube_diagonal_exact_deduction_and_contradiction_prototype` (`PASS`). |

---

## 3. Hybrid & Model 2 Architecture Protection (§9 Verified)

- Deterministic pipeline preserved intact: `Local Parser → TypedFact → Planner /26 → Registry /33 → Exact Kernel /24 → Adapter /4 → Scene3D`.
- Dynamic Construction Planner (`backend/app/simulation/construction/**`), Needle 3 (`needle3_worker.py` / `model2_advisor.py`), `Scene3D`/Formation runtime code, and `Source Gate` (`registry.kiem_nguon`) were **NOT modified**. No SLM output can enter exact geometric execution ungrounded.

---

## 4. Safe Coordinated Integration Sequence (Requires Owner Authorization)

1. Commit approved Model 1 changes on `feat/model1-text-capability-performance` (resolves `test_cat16` uncommitted-worktree check).
2. Reconcile and merge Model 1 (`feat/model1-text-capability-performance`) and Session 2 (`feat/dynamic-construction-planner-model2`) onto an integration branch (reconciling only the 5 canonical docs top sections; zero code merge conflicts expected).
3. In **one** coordinated shared-contract commit (only after Owner approves each unlocked proposal):
   - Apply **P1** (`runtime_identity.py`), **P3** (`C10` cube-from-diagonal in `engine.py`/`registry.py`), and Session 2's approved `adapter4_route.py` (`AXO_DYNAMIC_CONSTRUCTION_MODE="off"` flag) / `/33` operator promotions (`SHARED_CONTRACT_CHANGE_PROPOSAL.md`).
   - Increment `CACHE_VERSION` **once** (`158 → 159`) and regenerate `backend/cache_identity.lock.json` (`lock_cache_identity.py --write`).
   - Run **one** coordinated re-freeze (`freeze_evaluation_candidate.py --freeze`) + refresh the 3 `PENDING` C21 templates (`refresh_pending_templates.py`).
4. Run Full T3 in a clean detached worktree (`FULL_PRODUCT_GATE_PASS` target: all 15,2xx backend + 189/2,302 frontend + build/demo/crash green), keeping `HYBRID_ROUTE_MODE = live` until independent blind dataset `N=120-160` + paired Gemini evaluation + live capture P2 are explicitly signed off.
