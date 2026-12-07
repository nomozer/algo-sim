# SS2 -> SS1 & Integration Cross-Session Support Handoff (`CGVIS`)

- **Run ID:** `cross-session-geometry-validation-integration-support`
- **Session:** Session 2 (`Geometry & Model 2 Development`)
- **Stop State:** `SESSION2_CROSS_SESSION_GEOMETRY_VALIDATION_AND_INTEGRATION_SUPPORT_REVIEW`
- **Approval State:** `OWNER_INTEGRATION_APPROVAL_PENDING`
- **Frozen SS2 Method:** `optimized-s2-cpseq-stage-b-progress` + `unified_rel98_consolidated` (`sha256=efc30dde0009fd618a536361a2aa4e28602f3fa5d58461e28a0a2338fdf92580`, `work_units=4096`)
- **Evaluated SS1 Baseline:** Phase 10 `1d2fed64134657784fe10b980df32b023d7f654a` (`AxoP10R2Full` / `compact_clause_refs_v2` `r2`)

## A. Executive Summary & Frozen Boundaries
- Frozen `backend/app/**` (`tree=38432de48f5cc07d807b57775e4b65928a67c39e`), `Rel98`, `CACHE_VERSION="166"`, `WT-MAIN` (`9d8dfa04ad608b0ad521978d36d22eaeb785be88`), and `WT-03` (`1d2fed64134657784fe10b980df32b023d7f654a`) remain **100% untouched** (`ALLOW_LIVE_AI=0`).
- CGVIS completed 5-layer counterfactual attribution across Phase 10 `val40` (`Arm B 31/32 GOAL_VERIFIED`), locked `holdout69` (`Arm B 51/52 GOAL_VERIFIED`, `Arm A grounded 30/31`), `p9_curved8` ({'UNSUPPORTED_SHARED_CONTRACT': 5, 'SCHEMA_CONTRACT_MISMATCH': 3}), and `P7_D01..D04` (`4/4 GOAL_VERIFIED`).
- Authored and live-verified **23 `MODEL1_TRAINING_ELIGIBLE` reference records** (`5` GCE round-trip-clean + `14` new positive + `4` S4 hard negatives) with `0` overlap against Phase 10/historical splits and `0` holdout texts exported.

## B. Actionable SS1 Model 1 Priorities (`P1`–`P4`)
- **[P1] (SS1_MODEL1):** Fix WireV2 / TypedFactNext schema & arity mismatches on S2/S3/S4 (17/69 holdout failures, incl. undeclared @d1 refs & S4 structured refusal emission instead of WireV2Error).
- **[P2] (SS1_MODEL1 + SHARED_C3):** Improve verbatim clause quote grounding on S1 paraphrases & S1/S3 curved solids (6/69 holdout UNGROUNDED_VALUE: missing/misquoted radius/height/slant).
- **[P3] (SS1_MODEL1 + SHARED_C3):** Eliminate missing base solid premise omission (P10H-S1-right_prism-dist_pt_plane-13 where missing right_prism caused UNDERDETERMINED_POINT) and implicit C3 curved section SOURCE_PREMISE_UNREAD gaps.
- **[P4] (SHARED_CONTRACT / SS2_BRIDGE (Coordinated Integration)):** Coordinate bridge/goal mapping for construction-only highlight_geometry midpoint goals (7 MISSING_GOAL cases across p9_gold & p10_gold; P10H-S1-cuboid-midpoint_construction-9) and C3/C5 shared contracts.

## C. Key Cross-Session Re-Attributions
- **`P10H-S1-right_prism-dist_pt_plane-13`:** Re-attributed from `KERNEL` (`UNDERDETERMINED_POINT`) to **`SS1_SEMANTIC_EXTRACTION` (`MISSING_REQUIRED_FACT`)**. Arm A dropped the required `right_prism` premise (`4` premises instead of `5`), whereas Arm B with complete reference premises passed L3 `SERVED` and L4 `B7b GOAL_VERIFIED`.
- **`P4_VAR_PAIRWISE_TETRA` (GCE wire finding):** Passes `TypedFactNext /2`, `B7b_CPSEQ_Rel98`, and `r2.encode()`, yet fails `r2.lower(text, wire) -> Source Gate` with **`UNGROUNDED_VALUE`** because clause `[0]` packs three lengths (`KL = 2a, KM = 3a và KN = 5a`) into one comma-delimited sentence. Reclassified from `MODEL1_TRAINING_ELIGIBLE` -> `CROSS_SESSION_DIAGNOSTIC_ONLY` (`GCE counts: {'CROSS_SESSION_DIAGNOSTIC_ONLY': 75, 'EVALUATION_PROTECTED': 14, 'MODEL1_TRAINING_ELIGIBLE': 5, 'OUTSIDE_CURRENT_CONTRACT': 1}`).
- **`highlight_geometry` `MISSING_GOAL` (`7` Phase 10 `p9_gold`/`p10_gold` cases + `P10V-tetrahedron-midpoint_construction-6`):** L3 `SERVED`, L4 `bridge.py` fails closed with `MISSING_GOAL` (`UNSUPPORTED_SHARED_CONTRACT` / `SHARED_CONTRACT` + `SS2_BRIDGE`). Require coordinated `C2/C5` GoalSpec mapping at integration.
- **`p9_curved8` (`0/8` in Phase 10):** `{'UNSUPPORTED_SHARED_CONTRACT': 5, 'SCHEMA_CONTRACT_MISMATCH': 3}` (`5 UNSUPPORTED_SHARED_CONTRACT` under `SHARED_CORE_C3_AND_SS1_AXIAL_LOWERING` + `3 SCHEMA_CONTRACT_MISMATCH` under `SS1_WIRE_EMISSION`). Explicit-plane axial sections already pass L3 + `B7b` cleanly (`5/5` CGVIS `C3` refs).

## D. Audited Reference Package & Data Eligibility Governance
- Package file: [`fixtures/cgvis_verified_geometry_reference_package.json`](fixtures/cgvis_verified_geometry_reference_package.json) (`23` records `<= 40` cap; every record live-verified for `r2.encode <-> r2.lower` parity, `TypedFactNext /2`, `Source Gate`, `Exact Kernel`, `bridge`, `B7b_CPSEQ_Rel98`, uncached `L0-L4`, and `validate_projected_student_bundle`).
- Eligibility manifest: [`GEOMETRY_REFERENCE_DATA_AND_ELIGIBILITY_MANIFEST.json`](GEOMETRY_REFERENCE_DATA_AND_ELIGIBILITY_MANIFEST.json):
  - `MODEL1_TRAINING_ELIGIBLE`: **23**
  - `MODEL1_DEVELOPMENT_ONLY`: **40** (`val40`)
  - `CROSS_SESSION_DIAGNOSTIC_ONLY`: **83** (`75` GCE incl. `P4_VAR_PAIRWISE_TETRA` + `8` `p9_curved8`)
  - `REGRESSION_FIXTURE`: **30**
  - `EVALUATION_PROTECTED`: **83** (`69` locked holdout metadata/digest ONLY + `14` GCE protected; `raw_holdout_texts_exported = 0`)
  - `OUTSIDE_CURRENT_CONTRACT`: **1** (`P4_SYN_C4_CYL_CIRCUM_SPHERE_MULTIGOAL`)

## E. Hosted-Sphere & Multi-Goal Budget Diagnostic (`2x2` Factorial)
- Finding (`depth_cap_isolated_from_expansion_cap=True`): Increasing max_expanded_states alone from 250 to 600 at max_depth=8 (Arm C) still fails on both CPSEQ_HOSTED_SPH_1 and CPSEQ_HOSTED_SPH_2, whereas raising only max_depth=12 while keeping max_expanded_states=250 (Arm B) solves both cleanly in 10-37 expansions (L0-L4 & student zero-leak PASS). This isolates operational depth cap max_depth=8 (not expansion exhaustion and not semantic extraction error) as the binding limit under frozen CPSEQ settings. Production max_depth=8 remains untouched; we do NOT claim 9 steps is a global minimum.
- Operational guidance: Preserve frozen Rel98 max_depth=8 in Phase 2/SS2 now; evaluate scoped max_depth=12 only for multi-goal / hosted-sphere opt-in profiles during Coordinated Integration after SLA verification.

## F. Shared Contract `C1`–`C5` & Integration Pre-Flight (`G1`–`G4`)
- `C3/C5` live compatibility fixtures: `7/7 PASSED`; deferred without code edits: `C1, C2_highlight_geometry_goal_mapping, C4_implicit_sphere_target`.
- `G1` Rel98 effective config & drift detectors: **`7/7 PASSED`** (guards against silent `policy_guide_from_env().timeout_mode == 'wall_clock'` default and missing `stage_b_progress_window == 128` on `optimized-s2-cpseq`).
- `G2` Student HTTP projection & leakage probes: **`10/10 REJECTED + 6/6 CIRC bundles VALID`** + legitimate given-value restatement (`6a`) preserved; **`HTTP_STUDENT_ANSWER_DISCLOSURE_RELEASE_BLOCKER = OPEN`** until HTTP wiring in `main.py` & frontend.
- `G3` Cache isolation contracts: **`8/8 PASSED (CACHE_VERSION=166 untouched)`** (`AXO_DYNAMIC_CONSTRUCTION_MODE='off'/'shadow'` -> `166:route-d`, `'experimental'` / default -> `166:route-d:dyn:<12hex>`, `_dynamic_construction_deferred` skips caching `DEFERRED`; note `work_units` is not hashed in `dynamic_cache_policy_suffix`).
- `G4` E2E reference contracts: **`8/8 PASSED`**.

## G. Executable Test & Reproducibility Hooks
- Pytest suite: `backend/tests/geometry/test_cgvis_cross_session_integration_fixtures.py`
- Reproduction verifier: `docs/evaluation/geometry/runs/cross-session-geometry-validation-integration-support/tools/reproduce_cgvis.py --verify --json`

## H. Explicit Non-Claims & Next Coordinated Integration Gate
- Storage audit (`read_only`): `D:` free = **`10.337 GiB`** (`>= 10.0 GiB` threshold), `<CGVIS_DIR>` = **`0.52 MiB`** (`< 20 MiB`), `cleanup_executed = False`.
- Remains **FALSE / NOT VERIFIED**: `INTEGRATED_SYSTEM_QUALIFIED=false`, `INTEGRATED_STUDENT_HTTP_OUTPUT_VERIFIED=false`, `INDEPENDENT_H1_VALIDATED=false`, `PRODUCTION_DEPLOYMENT_VERIFIED=false`.
