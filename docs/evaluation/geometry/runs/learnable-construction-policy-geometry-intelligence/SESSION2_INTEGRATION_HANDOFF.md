# SESSION 2 INTEGRATION HANDOFF — `learnable-construction-policy-geometry-intelligence`

**Target Branch:** `feat/geometry-model2-development` (NOT merged, NOT pushed per governance)  
**Worktree:** `D:\Documents\projects\algo-sim\.superpowers\worktrees\geometry-model2-development`  
**Base Commit (`Candidate 166` / `main`):** `2864d1fb58693e8dac55649ab5af25cd405be6ff` (`c166_merge_commit_sha = c97313f491018e0be294cf0e20cdc3f8523066a0`)  
**Code/Test Commits Included:**
1. `92d17869fb2c21016250d3cdc0c1511e7778b733` — `feat(construction): Cycle 1 closures for provenance, projections, P75, multi-goal and L5 labels`
2. `3ce8c0770e6e9702f28d2887bf337b9eccd055aa` — `feat(construction): add Cycle 3 advanced geometry vertical slices (H1 sphere-plane, H2 finite curved sections, H3 polyhedron insphere, V1 policy domain pin)`
3. `48fe61f87e34a02da86c9b21713bb42bce31d079` — `feat(model2): add construction-policy-features/2, L1-L4 fused sparse scoring, K6 counterfactual V6 candidate & 5-round benchmark`
4. `e3065835bbafb323394946bac88e942c65bd39b0` — `fix(construction): align curved_section3 and curved_solid3 Scene3D contract with L4 continuity and RENDER_KINDS`
5. `12fdd4bea77b581e47ba0e173431809ad83c3e7a` — `test(construction): align operator_count (33) and deferred registry count (13) in hn11 contract test`
6. *(Deliverables commit recorded in `run.json` & archive manifest)*

---

## 1. Session 2 Owned Files Modified / Added

- **Product Modules (SS2 Owned):**
  - `backend/app/simulation/construction/answer_equivalence.py`
  - `backend/app/simulation/construction/bridge.py`
  - `backend/app/simulation/construction/graph.py`
  - `backend/app/simulation/construction/integration.py` (provenance alignment only)
  - `backend/app/simulation/construction/objects.py`
  - `backend/app/simulation/construction/operators.py`
  - `backend/app/simulation/construction/planner.py`
  - `backend/app/simulation/construction/policy.py`
  - `backend/app/simulation/construction/policy_artifacts/axo-construction-policy-v6-candidate.json` (`10,466` B, SHA-256 `28baddba4813624b97af3da409aa3845bb91f97b6dafa5946ec82ebe56e5ecf0`)
  - `backend/app/simulation/construction/presentation_adapter.py`
  - `backend/app/simulation/construction/state.py`
  - `backend/app/simulation/construction/verifier.py`
- **Scripts & Tests (SS2 Owned):**
  - `backend/scripts/evaluate_phase_f_model2_adoption.py`
  - `backend/scripts/run_model2_v6_campaign.py`
  - `backend/tests/geometry/test_advanced_geometry_slices.py`
  - `backend/tests/geometry/test_construction_registry_and_hn11.py`
  - `backend/tests/geometry/test_cycle1_closures_and_provenance.py`
  - `backend/tests/geometry/test_model2_v2_features_and_fast_scoring.py`
  - `backend/tests/geometry/test_session2_final_reconciliation.py`
  - `backend/tests/geometry/test_session2_learnable_policy_and_closure.py`
  - `backend/tests/geometry/test_session2_soundness_and_maturation.py`
- **Untouched / Preserved Assets (Verified):**
  - `D:\Documents\projects\algo-sim` (`MAIN`): untouched by Session 2 (`HEAD = 2864d1fb58693e8dac55649ab5af25cd405be6ff`, external `dirty=113` intact).
  - `model1-development-optimization` (`SS1`): untouched by Session 2 (`HEAD = 2864d1fb58693e8dac55649ab5af25cd405be6ff`, parallel Session 1 `dirty=5` intact).
  - `backend/app/simulation/construction/policy_artifacts/axo-construction-policy-v5.json`: untouched (SHA-256 `bd190eae346bbe7b3064447f5288822a0c9d4e7c43820bdbcaf4a2da3f479abb`).
  - `Qwen3-0.6B-AxoV9-Q4_K_M.gguf`: untouched (SHA-256 `73f1484b08b97ed2a1f44e32bcf6610210c7fda51567c4cd0a03d98dffc6cc35`).
  - `backend/app/ai/local_geometry_parser.py`, `slm_verified_normalizer.py`, `registry.py`, `cache_identity.lock.json`, `frontend/**`: `0` bytes modified.

---

## 2. Shared Contract Impact & Owner Policy Recommendation

1. **Default Runtime Behavior Unchanged Until Owner Checkpoint:**
   - `axo-construction-policy-v5.json` remains intact with full V1 86-dim pin (`a6dd514b48a50638`).
   - Out-of-V1 Cycle 3 candidates skip V5 scoring cleanly via `check_v1_domain_compatible`.
   - `CACHE_VERSION` remains `"166"` (`cache_identity.lock.json` untouched).
2. **Candidate V6 Promotion Recommendation:**
   - Recommended Artifact: **`axo-construction-policy-v6-candidate.json`** (`construction-policy-features/2`, `130` compact dims, `131` linear parameters, `10,466` B) paired with **Adaptive runtime gating** (`Arm_5_Adaptive_Learned_V6`).
   - All 5 candidate gates `G1..G5` passed in `MODEL2_ADOPTION_DECISION.json`: `wrong_served=0`, `L0–L4=100%`, matched win rate `8W/0L (p=0.00781)` on `Prospective_75` and `independent_eval_v6`, policy overhead `0.448ms/problem`, P75 `p95=269.426ms` (`full_ms_median_delta = -0.6615ms`).
   - Kept **opt-in** behind explicit artifact/config loading pending **Owner approval** (`SESSION2_DEVELOPMENT_ACCEPTANCE_AND_INTEGRATION_REVIEW`).

---

## 3. Session 1 & Coordinated Integration Dependencies (Out of SS2 Edit Scope)

1. **Parser & Normalizer Clauses for SS1 Ownership:**
   - `AUD-S05` (*tứ diện đều ... thiết diện (MNP)* -> `LOCAL_PARSE_PARTIAL / REQUEST_NOT_ANSWERED`) — isolated planner already solves `a²√3/4` (`test_session2_quality_closure.py`).
   - `ln_099` (`BRIDGE_CONDITIONAL_CLAUSE` on `"biết ..."` conditional clause).
   - `EXP-B4_given_H` and `EXP-C2-SH-midpoint-AB` — isolated planner already solves `4a/3` and orthocenter projection once parsed (`test_session2_quality_closure.py`).
   - Natural Vietnamese parser clauses for Cycle 3 H1 (sphere–plane secant/tangent) and H2 (finite cone/cylinder section planes); H3 `lfa_nf_10` already parses end-to-end.
2. **Optional `registry.py` (`geometry-functions/33`) Additions:**
   - The 4 new Cycle 3 operators (`op.sphere_plane_intersection`, `op.sphere_plane_tangency`, `op.curved_solid_plane_section`, `op.inscribed_sphere_polyhedron`) are classified `DEFER_PROPOSE_REGISTRY_ADDITION` (`Exact Kernel` backed, zero `registry.py` mutation). During coordinated integration, registry entries may be added if Route D / TypedFactNext /2 needs direct schema-level invocation, accompanied by a coordinated `CACHE_VERSION` bump.
3. **Coordinated Cache Identity Check:**
   - Merging Cycles 1 + 3 + 4 updates `DynamicConstructionPlanner` outputs (`P75 72->75`, `D144 73->82`, Cycle 3 H1/H2/H3 `Scene3D`), so coordinated integration should review whether `cache_identity.lock.json` requires an intentional version increment at merge time.

---

## 4. Reproducible Verification Summary & Commands (SS2 Worktree)

- **Pytest Session 2 & Construction (`32` suites):** **`454 passed, 0 failed`** (`89.71s`).
- **Pytest Router / Hybrid / Cache (`6` suites: `test_adaptive_input_router`, `test_ai_function_route`, `test_axo_11_advanced_samples`, `test_axo_construction_integrity_on_hybrid4`, `test_axo_generalization_on_hybrid4`, `test_cache_v12_compositional_invalidation`):** **`71 passed, 0 failed`** (`21.26s`).
- **Pytest V2 Integrity (`test_axo_construction_v2_integrity_and_integration.py`):** **`17 passed, 1 deselected`** (`-k "not test_cat14_freeze_evaluation_candidate_verify"`); isolated `test_cat14_freeze_evaluation_candidate_verify` diverges as expected before coordinated integration because C166 frozen tree-hash (`fa81ee0b86a86211`, `161` files) is unmodified while SS2 development HEAD has `dc30f26002a55732` (`162` files, including `axo-construction-policy-v6-candidate.json`).
- **Pytest Docs IA & Telemetry (`test_docs_information_architecture.py`, `test_docs_test_telemetry.py`):** **`64 passed, 0 failed`**.

```powershell
$env:PYTHONPATH = "D:\Documents\projects\algo-sim\.superpowers\worktrees\geometry-model2-development\backend"
$env:ALLOW_LIVE_AI = "0"
$env:ALGOSIM_DISABLE_DOTENV = "1"
$env:PYTHONDONTWRITEBYTECODE = "1"
$PY = "D:\Documents\projects\algo-sim\backend\.venv\Scripts\python.exe"

# 1a. Session 2 & Construction Pytest Suites (32 files, 454 tests)
$suites = Get-ChildItem backend/tests/geometry -Filter "test_*.py" | Where-Object { $_.Name -match "^test_(construction|session2|cycle1|advanced_geometry|model2|integrated_soundness|dynamic_analyze|dynamic_construction|verified_construction|verified_corrective|slice[1-4]|scene3d_ts_sync|answer_equivalence).*\.py$" } | Select-Object -ExpandProperty FullName
& $PY -m pytest -q $suites

# 1b. Router / Hybrid / Cache / Docs Suites
& $PY -m pytest -q backend/tests/geometry/test_adaptive_input_router.py backend/tests/geometry/test_ai_function_route.py backend/tests/geometry/test_axo_11_advanced_samples.py backend/tests/geometry/test_axo_construction_integrity_on_hybrid4.py backend/tests/geometry/test_axo_generalization_on_hybrid4.py backend/tests/geometry/test_cache_v12_compositional_invalidation.py backend/tests/geometry/test_docs_information_architecture.py backend/tests/geometry/test_docs_test_telemetry.py

# 2. Cycle 3 Adoption & Matched Policy Check (P75, S2_48, Bridged D144+LFA12)
& $PY backend/scripts/evaluate_phase_f_model2_adoption.py --out-dir D:\tmp\repro_eval

# 3. Model 2 V6 Ablation, K6 Counterfactual Learning & 5-Round Matched Benchmark
& $PY backend/scripts/run_model2_v6_campaign.py --historical-dir D:\tmp\axo-session2-model2-experience-learning --rounds 5 --per-family 8

# 4. Portable Continuous Validation (Smoke, Property 222, Metamorphic 140, Quality 26, Scene3D 26, Historical 701 + Vi-138)
& $PY D:\tmp\axo-session2-lcp-geometry-intelligence\run_portable_validation.py --out-dir D:\tmp\repro_agv --suites smoke property metamorphic construction-quality scene3d historical_701_vi138

# 5. Cycle 3 Extensions (36 prop, 16 meta, O4, 138 regression, 22 mutants)
& $PY D:\tmp\axo-session2-lcp-geometry-intelligence\run_cycle4_extensions.py

# 6. Publication Safety Check
& $PY backend/scripts/check_publication_safety.py --range 2864d1fb58693e8dac55649ab5af25cd405be6ff..HEAD
```
