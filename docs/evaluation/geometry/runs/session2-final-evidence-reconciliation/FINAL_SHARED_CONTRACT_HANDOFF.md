# Final Shared-Contract & Integration Handoff Map (P8)

- **Branch:** `feat/geometry-capability-expansion`
- **Merge Base with Session 1 Checkpoint:** `492fb758ca2e041961bb477b2ca345353c657588`
- **Wave 1 Commit:** `f034366679a868bb03cfe21c5a3511bc136bf1f9`
- **Wave 2 Commit:** `acd618e49d5716d09f6ee7d27be48af5035d73b0`
- **Handoff Status:** `SESSION2_DEVELOPMENT_CLOSED` / `WAITING_FOR_COORDINATED_INTEGRATION`

---

## 1. Whole-Branch Change Audit (`492fb758c..HEAD`)

Unlike Wave 2 and Wave 3 (which stayed strictly inside Session 2 surfaces), **Wave 1 (`4a0d25dae`..`28ff53c92`) edited three shared surfaces** that will be in the branch diff during coordinated integration:

### 9-Bucket Integration Classification
1. **Session 2 Isolated Product Code (`backend/app/simulation/construction/**`):**
   - `operators.py`, `planner.py`, `state.py` (Wave 3 `MappingProxyType` + `init=False` `_sig_cache` + completeness fixes), `objects.py` (Wave 3 `Mapping` serialization), `policy.py`, `bridge.py`, `verifier.py`, `presentation_adapter.py`, `integration.py`.
2. **Shared Backend Contracts Edited in Wave 1 (MUST coordinate with Session 1):**
   - [`backend/app/ai/local_geometry_parser.py`](../../../../../backend/app/ai/local_geometry_parser.py) (`+126/-28` lines in Wave 1; frozen untouched in Wave 2–3).
   - [`backend/app/simulation/geometry_functions/registry.py`](../../../../../backend/app/simulation/geometry_functions/registry.py) (`+19` lines in Wave 1; frozen untouched in Wave 2–3).
   - [`docs/CODE_INDEX.md`](../../../../../docs/CODE_INDEX.md) (`+8` lines in Wave 1; frozen untouched in Wave 2–3).
3. **Frontend Compatibility & Scene3D Ownership:**
   - `frontend/src/simulations/domains/geometry/scene3d-session2-dynamic-expansion.test.tsx` (Wave 3 reconciled `obliqueSabcSphere` vs `s406TetraSphere`), plus Wave 1 Scene3D view updates; zero changes to auth/shell/favicon/API client.
4. **Tests Added / Updated:**
   - Wave 1: `tests/test_construction_registry_and_hn11.py`, `tests/test_dynamic_construction_runtime.py`, slice 1–4 tests, `test_session2_model2_compatibility.py`.
   - Wave 2: `tests/geometry/test_session2_soundness_and_maturation.py`.
   - Wave 3: `tests/geometry/test_session2_final_reconciliation.py`.
5. **Model 2 Compatibility Constraint:**
   - Shipped `axo-construction-policy-v3_s1.json` has `69` input features (`operator_contract = dd2bb4efebf760a4`, `parameter_count = 70`) vs current `FEATURE_DIM = 86` (`a6dd514b48a50638`). Fails closed cleanly (`INCOMPATIBLE_FEATURE_SCHEMA` -> deterministic M0). Must be retrained offline during/after integration; causes 3 expected failures in standalone unfiltered `test_dynamic_analyze_hook.py`.
6. **Cache Semantic Surfaces:**
   - `CACHE_VERSION`, `cache_identity.lock.json`, and `EVALUATION_CANDIDATE.json` were **not touched** by Session 2. Must be regenerated/frozen only during coordinated integration.
7. **Documentation Conflicts Reconciled in Wave 3:**
   - `SHARED_CONTRACT_CHANGE_PROPOSALS.md` in Wave 2 erroneously listed `op.triangle_incenter` and misclassified 3 `MAPPED_DIRECT` ops; superseded by [`AUTHORITATIVE_OPERATOR_INVENTORY.json`](AUTHORITATIVE_OPERATOR_INVENTORY.json).
   - Wave 2 Scene3D fixture misnaming `S4-06` (`9πa²`) vs `oblique_sabc_60deg_sphere` (`8πa²`); reconciled in [`KERNEL_TO_SCENE3D_IDENTITY_AUDIT.json`](KERNEL_TO_SCENE3D_IDENTITY_AUDIT.json).
   - Wave 2 ablation conflict; superseded by [`REPRODUCIBLE_SEARCH_ABLATION.json`](REPRODUCIBLE_SEARCH_ABLATION.json).
8. **Historical Evidence Preserved Read-Only:**
   - All `59` locked files from Wave 1 snapshot + all `17` Wave 2 run files (`76` total) verified bit-for-bit unchanged via SHA-256 and empty `git diff`.
9. **Deferred Operator Proposals (`AUTHORITATIVE_OPERATOR_INVENTORY.json`):**
   - Exact `9` `DEFER_PROPOSE_REGISTRY_ADDITION` operators categorized into Registry promotions (`6` auxiliary/primitive builders) vs planner-side composites (`3`: `op.circumscribed_sphere_polyhedron`, `op.plane_through_line_parallel_line`, `op.project_line_to_plane`).

---

## 2. Mandatory Action Items for Coordinated Integration Owner (§12.3)

| # | Integration Item | Current State in Session 2 | Required Action During Coordinated Integration |
|---|---|---|---|
| 1 | Session 1 final candidate & branch merge | Parallel on WT3 (`feat/axo-coordinated-hybrid-integration`), untouched by S2 | Reconcile Session 1 WT3 HEAD with `feat/geometry-capability-expansion` (`492fb758c` wave1 `local_geometry_parser.py`, `registry.py`, `CODE_INDEX.md`) |
| 2 | Local Parser vs. Source Gate alignment | Wave 1 parser edits present; `OABC` oblique phrasing still outside Local Parser | Harmonize Session 1 Local Parser + SLM extractor with Session 2 bridge/SourceGate |
| 3 | Hybrid invalid-precondition contract | `S3-06`, `DEV-25`, `DEV-26`, `EV-33` serve `"0a"` on Hybrid; Dynamic refuses `expanded=0` | Enforce distinct-parallel & non-coincident plane guards in Hybrid `geometry_functions/engine.py` |
| 4 | Dynamic-only serving policy (`5` positives) | `S4-06`, `S4-07`, `DEV-23`, `EV-31`, `EV-32` verified in Dynamic + L0–L4 + Scene3D; refused on `/api/analyze` | Choose Option A (extend Hybrid Registry/Planner to parity) or Option B (gated Dynamic-only route under L0–L4 + oracle) |
| 5 | `9` Deferred Registry proposals | Exact 9 extracted from `OPERATOR_SPECS` (zero `op.triangle_incenter`) | Review promoting 6 primitive builders into Registry `/33` |
| 6 | Default search engine (`optimized-s2`) | Currently `"optimized"`; `optimized-s2` is `1.92x` faster on 96 cases with `0` lost plans | Decide whether to promote `optimized-s2` to `DEFAULT_SEARCH_ENGINE` |
| 7 | Model 2 artifact `v3_s1.json` pin compatibility | `69`-dim artifact rejected safely (`INCOMPATIBLE_FEATURE_SCHEMA`); `3` pin tests fail | Offline retrain Model 2 policy artifact on final integrated 86-dim contract & update SHA pin |
| 8 | `CACHE_VERSION` bump | Preserved unchanged at Session 2 fork base | Bump `CACHE_VERSION` after merged semantic behavior changes |
| 9 | `cache_identity.lock.json` regeneration | Preserved unchanged | Run `lock_cache_identity.py` post-merge |
| 10 | `EVALUATION_CANDIDATE.json` freeze | Preserved unchanged (never frozen in Session 2) | Freeze single integrated candidate after WT3 + S2 merge |
| 11 | Full T3 benchmark | `FULL_T3_BLOCKED_PENDING_COORDINATED_INTEGRATION` | Execute Full T3 after coordinated integration + candidate freeze |
| 12 | Product HTTP `/api/analyze` acceptance | Not run for Dynamic-only / live server in Session 2 (`ALLOW_LIVE_AI=0`) | Run full FastAPI `/api/analyze` & live stack integration tests post-merge |
| 13 | Publication & doc-architecture safety | `test_docs_information_architecture.py` `41/41` (excl. `inv_20`); zero secrets/tracebacks | Run unfiltered `test_docs_information_architecture.py` (incl. `inv_20`) before merge to `main` |
