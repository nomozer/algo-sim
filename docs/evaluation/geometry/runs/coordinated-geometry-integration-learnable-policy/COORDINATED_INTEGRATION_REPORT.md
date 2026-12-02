# Coordinated Integration Report — Session 1 (WT3) + Session 2 (`e9edbd969`)

- **Generated (UTC):** `2026-12-01T01:10:09Z`
- **Merge Commit on WT3 (`feat/axo-coordinated-hybrid-integration`):** `aa70455cabafb0d5bcc0fecc3ee880691362fb7f`
- **Parent 1 (WT3 Candidate 163 Baseline & Rollback Reference):** `e545fa129366c18318a7d0c1259e1c518c6646e0` (product `b12be1a31a06cb74abf3bcdf7daa6342ad7c0224`, `CACHE_VERSION = 163`)
- **Parent 2 (Session 2 Stable Handoff Commit):** `e9edbd96949af6270c0b9c93b3bba7457c2ac1be` (`feat/geometry-capability-expansion`, `SESSION2_INTEGRATION_READINESS = READY_FOR_COORDINATED_INTEGRATION`)
- **Common Merge Base:** `492fb758ca2e041961bb477b2ca345353c657588`
- **External AI Calls:** `0` (`ALLOW_LIVE_AI = 0`, `GEMINI_API_KEY` unset, `SpyTransport` = `0` instantiations)
- **Historical Artifacts Preserved Untouched:** `Qwen3-0.6B-AxoV9-Q4_K_M.gguf` (`73f1484b...`) & `axo-construction-policy-v3_s1.json` (`e3a7f42a...`, 69-dim)

## 1. Merge Execution & Conflict Resolution

- Merged `e9edbd969` into `WT3` via `git merge --no-ff --no-commit` (`aa70455ca`), preserving full Session 1 and Session 2 commit histories without rebase/amend or touching `main` (`094709b32`) or Session 2's worktree.
- **3 Overlapping Files Since `492fb758c`:**
  1. `docs/CODE_INDEX.md` (single Git content conflict): resolved manually by keeping BOTH Candidate 162/163 Session 1 records and Session 2 Geometry Capability Expansion records.
  2. `backend/app/simulation/construction/integration.py` (clean auto-merge): retained WT3 default `AXO_DYNAMIC_CONSTRUCTION_MODE = "experimental"` alongside Session 2's `semantic-program/1` `config` envelope for `analyze_text_with_dynamic_construction`.
  3. `backend/tests/geometry/test_dynamic_construction_runtime.py` (clean auto-merge): retained both Session 1 default assertions (`experimental`) and Session 2 `ellipsoid_volume` negative test.

## 2. Audit of All 14 Coordination Surfaces

| # | Surface | Merge Outcome & Verification Status |
|---|---|---|
| 1 | Local Parser (`local_geometry_parser.py`) | Merged Session 2 Wave 1 parser additions (`tứ diện vuông`, `[P, XY, Q]` dihedral, inline sphere goals). Inline sphere `target.solid` + `S4-06..EV-32` Hybrid parity queued for Phase D closure. |
| 2 | Registry (`/33`, `registry.py`) | Merged Session 2 Wave 1 grammar additions (`64` functions intact, Source Gate fail-closed). Deferred `9` operator proposals queued for Phase D §XIV review. |
| 3 | Typed Facts (`typed_fact_next*`) | WT3 `typed-fact-next/2` preserved intact; `test_04c` curved-dispatch invariant passed (`0` violations). |
| 4 | Source Gate (`registry.kiem_nguon`) | Strict verbatim quote & premise verification preserved (`0` bypasses). |
| 5 | Local Curved Sphere Lowering (`/2`) | WT3 `local_curved_sphere_lowering.py` (`local-curved-sphere-lowering/2`) preserved intact alongside static Scene3D rendering (`0` curved dynamic steps). |
| 6 | Construction Bridge (`bridge.py`, `integration.py`) | Merged cleanly (`29` operators, `20` goal kinds, `14` witness relations); default `experimental` preserved. |
| 7 | Answer Equivalence (`answer_equivalence.py`) | Merged Session 2 updates (`exact-answer-equivalence/4`). |
| 8 | Dynamic-Only Serving (`S4-06..EV-32` + `AUD-*`) | Audited pre-Phase-D; queued for Phase D Option A (Hybrid `/4` parity without changing mathematical authority). |
| 9 | Hybrid Preconditions (`S3-06, DEV-25, DEV-26, EV-33, AUD-D08`) | Audited pre-Phase-D; queued for Phase D exact Gram distinct-parallel guard in `engine.py`. |
| 10 | Model 2 Feature Schema (`69` -> `86`) | Merged Session 2 `86`-dim `construction-policy-features/1` (`a6dd514b48a50638`). Preserved `v3_s1.json` (`e3a7f42a...`) untouched; expected 3 pin failures in `test_dynamic_analyze_hook.py` confirmed (`INCOMPATIBLE_FEATURE_SCHEMA -> M0` fail-closed) until Model 2 V5 is trained in Phase F. |
| 11 | Search Engine (`optimized` vs `optimized-s2`) | WT3 keeps `optimized` as source default; Session 2 opt-in `optimized-s2` available for independent Phase I benchmark. |
| 12 | Cache Identity (`CACHE_VERSION`) | Currently `163` (`CACHE_VERSION = "164"` verified collision-free); intentionally unlocked (`test_inv_20` fails as expected until Phase M freeze after Phase D/F code stabilizes). |
| 13 | Scene3D & Frontend | Merged Session 2 `ConstructionPlanSwitcher`, `WorkspaceTabBar`, `scene3d-model.ts`, `scene3d-semantic-policy.ts`, `global.css`, and 2 new tests. Post-merge `vitest` (`3/3` files, `12/12` tests) & `tsc -b --noEmit` PASS. |
| 14 | Shared Docs (`CODE_INDEX.md`) | Conflict cleanly resolved; `test_docs_information_architecture.py` passed all non-freeze invariants immediately post-merge. |

## 3. Post-Merge Regression & Local-Native Preservation Results

- **Model 1 + Grounding + Local-First Suites:** `85 passed, 0 failed` (`58.00s`).
- **Geometry / Construction / Session 2 Suites:** `293 passed`, `4 expected pre-closure failures` (`3` in `test_dynamic_analyze_hook.py` due to `v3_s1` 69-dim vs 86-dim pin, resolved in Phase F; `1` `test_inv_20_candidate_and_cache_verify_only`, resolved at Phase M Candidate 164 freeze).
- **Frontend Vitest & TypeScript:** `3/3` merged Scene3D suites (`12/12` tests) + `tsc -b --noEmit` PASS.
- **Runtime Local-Native Probes (`17` scoped probes via `POST /api/analyze`, default env, `GEMINI_API_KEY` unset, `_network_and_transport_spy` active):**
  - `outbound_network_attempts = 0`, `transport_extractor_instantiations = 0`.
  - Out-of-scope curved-section probe (`CAP_17_OOS_CURVED_SECTION`) failed closed cleanly without instantiating `TransportExtractor` or making external calls.

| Probe ID | Status | Extraction Mode | DC Attached | Plans | Answers | Refusal/Error Code |
|---|---|---|---:|---:|---|---|
| `CAP_01_PYRAMID_VOL_DIST` | `SERVED` | `LOCAL_DETERMINISTIC_PARSER` | `True` | `2` | `{"q2": "6a√13/13", "q1": "4a³"}` | `-` |
| `CAP_02_TETRA_ORTHO` | `SERVED` | `LOCAL_DETERMINISTIC_PARSER` | `True` | `3` | `{"q1": "a³"}` | `-` |
| `CAP_03_PRISM_RIGHT` | `SERVED` | `LOCAL_DETERMINISTIC_PARSER` | `True` | `1` | `{"q1": "3a³"}` | `-` |
| `CAP_04_BOX_ANGLE` | `SERVED` | `LOCAL_DETERMINISTIC_PARSER` | `True` | `1` | `{"q1": "cos²=5/9"}` | `-` |
| `CAP_05_CUBE_SKEW` | `SERVED` | `LOCAL_DETERMINISTIC_PARSER` | `True` | `2` | `{"q1": "2a"}` | `-` |
| `CAP_06_PARALLEL_PLANES` | `SERVED` | `LOCAL_DETERMINISTIC_PARSER` | `True` | `1` | `{"q1": "2a"}` | `-` |
| `CAP_07_DIHEDRAL_BRACKET` | `REFUSED` | `LOCAL_SLM_GROUNDED` | `False` | `0` | `-` | `SOURCE_OBJECT_MISMATCH` |
| `CAP_08_INTERSECTION_LINE` | `REFUSED` | `LOCAL_DETERMINISTIC_PARSER` | `False` | `0` | `-` | `MISSING_DIMENSION` |
| `CAP_09_SECTION_POLYHEDRON` | `REFUSED` | `LOCAL_SLM_GROUNDING_REJECTED` | `False` | `0` | `-` | `AMBIGUOUS_FACT` |
| `CAP_10_PROJ_POINT` | `SERVED` | `LOCAL_DETERMINISTIC_PARSER` | `True` | `1` | `{"q1": "2a√5/5"}` | `-` |
| `CAP_11_TRIANGLE_CENTER_CIRCUMCENTER` | `REFUSED` | `LOCAL_SLM_GROUNDED` | `False` | `0` | `-` | `SOURCE_OBJECT_MISMATCH` |
| `CAP_12_HOSTED_SPHERE_NAMED` | `SERVED` | `LOCAL_DETERMINISTIC_PARSER` | `True` | `3` | `{"q1": "a√3"}` | `-` |
| `CAP_13_HOSTED_SPHERE_INLINE_S406` | `REFUSED` | `LOCAL_DETERMINISTIC_PARSER` | `False` | `0` | `-` | `METRIC_REQUIRES_EUCLIDEAN_CHART` |
| `CAP_14_CURVED_CONE` | `REFUSED` | `LOCAL_SLM_GROUNDING_REJECTED` | `False` | `0` | `-` | `OUT_OF_SCOPE` |
| `CAP_15_CURVED_CYLINDER` | `REFUSED` | `LOCAL_SLM_GROUNDING_REJECTED` | `False` | `0` | `-` | `OUT_OF_SCOPE` |
| `CAP_16_CURVED_SPHERE` | `REFUSED` | `LOCAL_SLM_GROUNDING_REJECTED` | `False` | `0` | `-` | `OUT_OF_SCOPE` |
| `CAP_17_OOS_CURVED_SECTION` | `REFUSED` | `LOCAL_SLM_GROUNDING_REJECTED` | `False` | `0` | `-` | `OUT_OF_SCOPE` |
