# SESSION 2 COORDINATED INTEGRATION HANDOFF (`Phase P`)

- **Run ID:** `local-native-default-adoption`
- **Session 1 Source Worktree & Branch:** `D:\Documents\projects\algo-sim\.superpowers\worktrees\simulation-intent-slm-recovery` (`feat/axo-coordinated-hybrid-integration`)
- **Session 1 Frozen Candidate 163:** product `b12be1a31a06cb74abf3bcdf7daa6342ad7c0224`, freeze `e10fa4c5a328dd581c8b43793931124d8914494e`, `151` files, `tree_hash = 114e627cd3c5d67bf8444f1c22497f6e4127c3e3754a60a6b939b72a2a5c4b52`, `CACHE_VERSION = "163"`
- **Session 2 Target Handoff Baseline:** commit `115c057c4a274efb0d0bf9b4a14bf26981133091` on `feat/geometry-capability-expansion` (`D:\Documents\projects\algo-sim\\.superpowers\\worktrees\\dynamic-construction-planner-model2`, branched from common merge-base `492fb758ca2e041961bb477b2ca345353c657588`; observed live external progression through `092e05d00`, both untouched by Session 1 with `0` file overlaps).
- **Handoff Status:** `READY_FOR_COORDINATED_INTEGRATION = YES` (Session 1 and Session 2 were NOT merged in this campaign).

---

## 1. Non-Conflated Inventory Separation (Strict Rule)

| Dimension | Session 1 (WT3 Current State) | Session 2 (`115c057c` Pinned Handoff) |
|---|---|---|
| **Construction Operators (`OPERATOR_SPECS`)** | **23** operators (`dd2bb4efebf760a4`) | **29** operators (`a6dd514b48a50638`) |
| **Model 2 Input Feature Dimension** | **69** features (`23` op + `6` cat + `14` goal + `10` rel + `16` scalar) | **86** features |
| **Default `AXO_DYNAMIC_CONSTRUCTION_MODE`** | `"experimental"` (M0 deterministic, `process` pool) | `"experimental"` |
| **Default `AXO_CONSTRUCTION_SEARCH_ENGINE`** | `"optimized"` | `"optimized"` (benchmarks `optimized-s2` opt-in `1.92x` faster on 96 cases) |
| **Default `AXO_MODEL2_ADVISOR_MODE`** | `"off"` (shipped `v3_s1.json` 69-dim intact) | `"off"` (`v3_s1.json` rejected fail-closed `INCOMPATIBLE_FEATURE_SCHEMA` under 86-dim) |
| **Default `HYBRID_ROUTE_MODE`** | `"local-only-scoped"` (`ALLOW_LIVE_AI=0` safe, `0` external AI calls) | Inherited pre-cutover `"live"` at `492fb758c` |
| **Curved Solids Static vs Dynamic** | Static exact kernel metrics via `local-curved-sphere-lowering/2` + Registry `/33`; curved dynamic steps `false` | Dynamic `CircumscribedSphere` polyhedron goal `op.circumscribed_sphere_polyhedron` added (`29` ops) |

Session 1 explicitly does NOT claim Session 2's 29 operators, 86 Model 2 features, `optimized-s2` search engine, or Wave 1–3 Scene3D/Dynamic Construction expansions.

---

## 2. Pre-Integration Audit of All 14 Coordination Surfaces (§19)

| # | Coordination Surface | Session 1 State (WT3) | Session 2 State (`492fb758..115c057c`) | Required Coordinated Integration Action |
|---|---|---|---|---|
| 1 | **Local Parser (`backend/app/ai/local_geometry_parser.py`)** | **Untouched** by Session 1 (`local-geometry-parser/3`). | Modified `+126/-28` lines in Wave 1 (`4a0d25dae..28ff53c92`) for new polyhedral/projection/dihedral/sphere goals; frozen in Wave 2–3. | Adopt Session 2's Wave 1 parser expansions into WT3 and verify zero regression across Session 1's 144 + 40 acceptance sets; harmonize `OABC` oblique phrasing (`S4-06` / `DEV-23..EV-32`). |
| 2 | **Registry (`/33`: `backend/app/simulation/geometry_functions/registry.py`)** | **Untouched** by Session 1 (zero new Registry operators). | Modified `+19` lines in Wave 1; `OPERATOR_SPECS` maps `14` directly (`REGISTRY_33_DIRECT`), wraps `6`, and defers `9`. | Merge Session 2 Wave 1 `registry.py` edits cleanly; keep Source Gate fail-closed; adjudicate the `9` deferred operators separately (§3 below). |
| 3 | **TypedFact Contract (`typed_fact_next_extraction.py`, `typed_fact_next.py`)** | Closed `typed-fact-next/2` wire/unit/`a`-restoration and declarative curved-goal target lookup (`958f0a2f68a412a4...`). | Reads Session 1 TypedFact / bridge contract; untouched in Session 2. | Preserve Session 1's `typed_fact_next_extraction.py` closure and `test_04c` declarative table guard; align any newly parsed Session 2 premise/goal kinds with `typed-fact-next/2` Pydantic schemas. |
| 4 | **Source Gate (`registry.kiem_nguon`)** | Unmodified and strictly enforced on 100% of Local Parser, Lowering `/2`, Normalizer `v4`, and `AxoV9` paths (`0` bypasses). | Relies on `registry.kiem_nguon` on Hybrid route; notes `OABC` & oblique phrasings blocked unless parser/Source Gate align. | Keep `kiem_nguon` strictness intact; add only verified, source-quoted predicate grammars for Session 2's expanded shapes. |
| 5 | **Local Curved Sphere Lowering (`backend/app/ai/local_curved_sphere_lowering.py`)** | Upgraded to `local-curved-sphere-lowering/2` (declarative `_STANDALONE_NOUN_TYPE`, `lfa_nf_02..09` standalone/inline lowercase/symbol-less curved & hosted sphere lowering). | Did not exist at `492fb758c` (`0` overlap). | Retain Session 1's `local-curved-sphere-lowering/2` cleanly; wire hosted circumscribed-sphere goals to Session 2 dynamic witness planner when `op.circumscribed_sphere_polyhedron` applies. |
| 6 | **Construction Bridge (`backend/app/simulation/construction/bridge.py`, `integration.py`)** | **Untouched** by Session 1 (`23` ops). | Expanded in Session 2 for sections, intersections, projections, parallel planes, dihedral angles, circumscribed sphere. | Take Session 2's `construction/bridge.py` & `integration.py`, keeping fail-closed behavior on curved solids (`0` curved hallucinated DC steps). |
| 7 | **Answer Equivalence (`backend/app/simulation/construction/answer_equivalence.py`)** | **Untouched** by Session 1 (`test_local_native_default_adoption` + capability matrix confirm `100% EQUIVALENT`). | Updated for dynamic expanded goals & multi-goal equivalence (`74/74` product equivalent on 96 cases). | Accept Session 2 updates (`answer_equivalence.py`) and cross-check all Session 1 positive cases (`97 + 29 = 126`) for 100% `EQUIVALENT` preservation. |
| 8 | **Dynamic-Only Serving (`5` cases)** | `local-only-scoped` serves Hybrid-backed goals only; unbacked dynamic goals refuse fail-closed (`0` wrong served). | `S4-06`, `S4-07`, `DEV-23`, `EV-31`, `EV-32` verified in Dynamic + `L0–L4` + Scene3D but refused on `/api/analyze` (`5` dynamic-only positives). | Owner/Integration decision between **Option A** (extend Hybrid Registry/Planner to parity — preferred architectural consistency) or **Option B** (certified `L0–L4`-gated Dynamic-only route under `local-only-scoped`). |
| 9 | **Hybrid Invalid Preconditions (`4` cases)** | Untouched by Session 1; Hybrid Kernel `distance_planes` behavior preserved from `0ce3514a`. | Found `S3-06`, `DEV-25`, `DEV-26`, `EV-33` serve `"0a"` in Hybrid while Dynamic safely refuses `expanded=0` (`IMPOSSIBLE_PERPENDICULARITY` / `DEGENERATE_CONTAINED_INFINITE_INTERSECTION`). | Port distinct-parallel & non-coincident plane guards into Hybrid `geometry_functions/engine.py` during integration so Hybrid matches Dynamic's fail-closed safety (`"0a"` regression eliminated). |
| 10 | **Model 2 Feature Schema (`69` vs `86` dims)** | Preserved `69`-feature contract (`dd2bb4efebf760a4`) and shipped `axo-construction-policy-v3_s1.json` (`e3a7f42a...`, `AXO_MODEL2_ADVISOR_MODE="off"`). | Updated to `86` features (`a6dd514b48a50638`); `v3_s1.json` fails closed (`INCOMPATIBLE_FEATURE_SCHEMA -> M0`), causing `3` expected failures in standalone unfiltered `test_dynamic_analyze_hook.py`. | Retrain Model 2 offline on the integrated `86`-feature contract + updated experience trajectories (preserving V1–V4 archives), update the shipped SHA-256 pin, and keep `AXO_MODEL2_ADVISOR_MODE="off"` unless a separate ablation proves speed/quality gain. |
| 11 | **Search Engine (`optimized-s2`)** | Preserves `AXO_CONSTRUCTION_SEARCH_ENGINE="optimized"` default. | Implements opt-in `optimized-s2` (`1.92x` faster across 96 cases with `0` lost plans). | Benchmark `optimized-s2` inside integrated runtime (`worker_pool` + `local-only-scoped`); decide whether to promote `optimized-s2` to default search engine. |
| 12 | **Cache Identity (`CACHE_VERSION`, `cache_identity.lock.json`, `EVALUATION_CANDIDATE.json`)** | Bumped `CACHE_VERSION="163"` (`local-only-scoped` default), locked `c83e3804...`, froze Candidate 163 (`151` files, `114e627c...`). | Explicitly untouched (`0` overlap). | Bump `CACHE_VERSION` (`163 -> 164`), run `lock_cache_identity.py`, refresh C21 pending templates via `refresh_pending_templates.py`, freeze integrated candidate, and run Full T3 (`vitest` + `pytest` + build + demos). |
| 13 | **Scene3D & Frontend Compatibility** | **Zero edits** to `frontend/src/` in Session 1 (`vitest 196/196`, `2,329/2,329` PASS). | Updated `scene3d-session2-dynamic-expansion.test.tsx` (`obliqueSabcSphere` `8πa²` vs `S4-06` `9πa²`) + Wave 1 Scene3D view updates (also later progressed through `a6707d04b` / `092e05d00`). | Reconcile Session 2 Scene3D tests/components (`PresentationStepGraph` authority if included from live `092e05d00`), re-run Vitest + Playwright WebGL checks on merged tree. |
| 14 | **Shared Documentation (`docs/CODE_INDEX.md`, `EVIDENCE_INDEX.md`, `AI_CONTEXT_BUNDLE.md`)** | **`docs/CODE_INDEX.md` untouched**; `EVIDENCE_INDEX.md` & `AI_CONTEXT_BUNDLE.md` updated for Candidate 163 (`<= 300` lines). | Edited `docs/CODE_INDEX.md` (`+8` lines in Wave 1). | Merge Session 2's `docs/CODE_INDEX.md` additions + Session 1's index/bundle updates cleanly; verify `test_docs_information_architecture.py` (all invariants). |

---

## 3. Post-Integration Action Queue

1. **Resolve the `5` Dynamic-Only Positives:** `S4-06`, `S4-07`, `DEV-23`, `EV-31`, `EV-32` (choose Hybrid parity vs certified Dynamic-only `/api/analyze` fallback).
2. **Close the `4` Hybrid Invalid-Precondition Mismatches:** Enforce distinct parallel / non-coincident plane guards for `S3-06`, `DEV-25`, `DEV-26`, `EV-33` inside Hybrid `engine.py`.
3. **Unblock the `3` Model 2 Pin Failures:** Retrain Model 2 policy artifact for the `86`-feature integrated contract (replacing `69`-dim `v3_s1.json` pin that triggers `3` pin failures in unfiltered `test_dynamic_analyze_hook.py`) while keeping `AXO_MODEL2_ADVISOR_MODE="off"` by default until validated.
4. **Adjudicate the `9` `DEFER_PROPOSE_REGISTRY_ADDITION` Operators:**
   - **Promote `6` primitive/auxiliary builders to Registry `/33` after contract review:** `op.common_perpendicular_skew_lines`, `op.line_parallel_through_point`, `op.line_perp_plane_through_point`, `op.plane_through_point_parallel_plane`, `op.plane_through_point_parallel_two_lines`, `op.plane_through_point_perp_line`.
   - **Retain `3` planner-side composites unless Registry expansion approved:** `op.circumscribed_sphere_polyhedron`, `op.plane_through_line_parallel_line`, `op.project_line_to_plane`.
   - *(Note: per Session 2 Wave 3 `AUTHORITATIVE_OPERATOR_INVENTORY.json`, ghost `op.triangle_incenter` does not exist and `op.construct_dihedral_linear_angle`, `op.midpoint_segment`, `op.triangle_centroid` are already `MAPPED_DIRECT`.)*
5. **Evaluate `optimized-s2` Default Promotion:** Confirm latency/plan equivalence inside integrated `worker_pool` (`local-only-scoped`).
6. **Intake Live Session 2 Step Quality & Policy Progression (`115c057c4..092e05d00`):** Before merging Session 2, diff `115c057c4..092e05d00` (which adds `PresentationStepGraph`, causal symbol ownership, sparse linear scoring, and adaptive policy gates) so integrated candidate `164` captures the final audited Session 2 tip rather than stale intermediate state.
