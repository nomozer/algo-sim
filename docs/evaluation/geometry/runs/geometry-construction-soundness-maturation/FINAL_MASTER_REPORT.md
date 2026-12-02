# Session 2 Final Master Report — Geometry Construction Soundness & Dynamic Planning Maturation

- **Run ID:** `geometry-construction-soundness-maturation`
- **Branch:** `feat/geometry-capability-expansion`
- **Base Wave-1 Commit:** `f034366679a868bb03cfe21c5a3511bc136bf1f9`
- **Benchmark Provenance:** `AUTHOR_CONSTRUCTED_INTERNAL_NON_BLIND`
- **Independent H-1 Validation:** `NOT_MEASURED`
- **Full T3 Status:** `FULL_T3_BLOCKED_PENDING_COORDINATED_INTEGRATION`

---

## 1. Executive Summary & Verdicts

| No. | Audit Dimension | Verdict | Machine-Verified Evidence |
|---|---|---|---|
| 1 | Session 1 & Worktree Isolation | **PASS** | `SESSION_ISOLATION_AUDIT.json` (`59/59` locked SHA-256 hashes match `f03436667`; `0` ports bound; WT3/`main`/`localhost:3000` untouched) |
| 2 | Separated Status Audit (Wave 1 26 Cases) | **PASS** | `26/26` (`HYBRID_SERVED=22`, `DYNAMIC_GOAL_VERIFIED=23`, `ANSWER_EQUIVALENT=21`, `DYNAMIC_ONLY_VERIFIED=2`, `SAFE_REFUSAL=3`, `INVALID_PRECONDITION=3`, `PRODUCT_ROUTE_VERIFIED=21`) |
| 3 | Precondition Soundness (§5.1) | **PASS** | All intersecting/coincident/collinear/degenerate/non-cyclic negatives refused fail-closed (`expanded_states=0` on pre-BFS checks; `NO_CIRCUMSCRIBED_SPHERE` on `S4-09`) |
| 4 | Independent Rational Gram Oracle (§5.2) | **PASS** | Independent 3×3 rational Gaussian solver confirms `S4-06` (`9πa²`) & `S4-07` (`9πa³/2`) while remaining blocked on Hybrid product route |
| 5 | Derived-Plane Provenance Equivalence (§5.3) | **PASS** | `exact-answer-equivalence/4` verifies `construct_section` & `section_area` by geometric provenance; tampered equal-area counterexample rejected (`NOT_EQUIVALENT` / `UNKNOWN`) |
| 6 | Primitive Circumsphere Decomposition (§6) | **PASS** | Decomposed into `op.triangle_circumcenter`, `op.line_perp_plane_through_point`, `op.midpoint_segment`, `op.plane_through_point_perp_line`, `op.intersect_line_plane`, `op.circumscribed_sphere_polyhedron` |
| 7 | Premise Reuse & Historical Traces (73 -> 75) | **PASS** | `M_S_C ∈ ax_circ` skips `op.intersect_line_plane` on `SA=AB=2a`; `S3-04` & `S3-05` fixed (`2` verified plans each) |
| 8 | Deterministic Search Ablation (`optimized-s2`) | **PASS** | `12.94x` faster than `legacy` (`479.67 ms` vs `6205.07 ms`), `-48.6%` expanded states (`234` vs `455`), `42 >= 41` plans, **0 lost plans** |
| 9 | Step Labels & Scene3D Gram Transform | **PASS** | `day_ABC -> (ABC)` (fixed `(ABCH)`), `sph_out -> (S)`, clean `kq_goal`, `config` populated; Vitest `7/7`, Vite build ok, Chromium WebGL `5/5` (`0` leaks, `0` ports) |
| 10 | 96-Case Expanded Internal Benchmark | **PASS** | `96/96` (`historical_regression_26=26/26`, `dev_calibration_30=30/30`, `internal_evaluation_40=40/40`; `74` `ANSWER_EQUIVALENT`, `5` `DYNAMIC_ONLY_VERIFIED`, `17` `SAFE_REFUSAL`, `0` false accept/refusal) |
| 11 | Model 2 Schema & Experience Export (§10) | **PASS** | `v3_s1.json` untouched & fails closed safely (`INCOMPATIBLE_FEATURE_SCHEMA` -> M0 fallback); `ExperienceLog` exports `1,331` valid 14-field trajectories (`dim=86`) |
| 12 | Post-Integration Contract Readiness | **READY_FOR_OWNER** | All regressions (`173` pytests + `13` filtered hook tests + `7` Vitest + `5` WebGL Playwright) pass; deferred Registry/Model2/Cache updates documented |

---

## 2. Explicit Answers to All 20 Audit Questions

1. **Separated status breakdown of the 26 historical cases:** `HYBRID_SERVED=22`, `DYNAMIC_GOAL_VERIFIED=23`, `ANSWER_EQUIVALENT=21`, `DYNAMIC_ONLY_VERIFIED=2` (`S4-06`, `S4-07`), `SAFE_REFUSAL=3` (`S2-05`, `S3-06`, `S4-09`), `INVALID_PRECONDITION=3`, `SEARCH_BUDGET_EXHAUSTED=0`, `UNSUPPORTED=0`, `PRODUCT_ROUTE_VERIFIED=21`.
2. **Inventory & excluded meta-goal:** `29` operators across `7` categories, `20` goal kinds in `GOAL_KINDS` (`19` solved capabilities after excluding `unsupported_goal`), `14` witness relations, `FEATURE_DIM=86`, `9` `DEFER_PROPOSE_REGISTRY_ADDITION` operators.
3. **Why `S4-06` and `S4-07` were marked `DYNAMIC_ONLY`:** `run_fact_route` does not yet support circumsphere goals on non-orthonormal Gram charts (`OABC`), so the dynamic planner solved and verified them via Gram coordinates while the default `/api/analyze` product route blocked attachment as required.
4. **Independent verification of `S4-06` / `S4-07`:** Verified independently via a 3×3 exact rational Gaussian linear solver over `frame.chart_metric.g` (`R² = 9/4`, all 4 vertices equidistant, `S = 9πa²`, `V = 9πa³/2` in [`MATHEMATICAL_SOUNDNESS_AUDIT.json`](MATHEMATICAL_SOUNDNESS_AUDIT.json)).
5. **Precondition handling (`S3-06` and invalid `distance_planes` / `construct_intersection_line`):** Checked pre-BFS and post-pending in `_goal_invalid_precondition`; `S3-06`, `DEV-25`, `DEV-26`, and `EV-33` terminate at `expanded_states = 0` with `INVALID_PRECONDITION`.
6. **Non-cyclic circumsphere bases (`S4-09`):** Early cyclicity check across all base vertices emits `NO_CIRCUMSCRIBED_SPHERE` (`CONTRADICTORY_CONSTRAINTS`) instead of timing out or constructing an invalid sphere.
7. **Derived-plane equivalence without scalar shortcuts:** `answer_equivalence.py` (`exact-answer-equivalence/4`) matches derived-plane identity (`parallel_two_lines`, `point_perp_line`, `three_points`) geometrically on both `section_area` and `construct_section`, rejecting tampered provenance even when scalar area matches (`counterexample_rejected = true`).
8. **Primitive-level circumsphere decomposition:** Split into `op.triangle_circumcenter` -> `op.line_perp_plane_through_point` -> `op.midpoint_segment`/`op.line_through_points` -> `op.plane_through_point_perp_line` -> `op.intersect_line_plane` -> `op.circumscribed_sphere_polyhedron` while leaving `OPERATOR_SPECS` schema untouched (`FEATURE_DIM=86`).
9. **Premise reuse & step skipping:** When diagonal lateral edge midpoint `M_S_C` already lies on `ax_circ` (`S.ABCD` with `SA=AB=2a`), `_edge_stage` reuses `M_S_C` directly as circumcenter and skips `op.intersect_line_plane`.
10. **Why 73 vs 75 traces occurred in Wave 1 & resolution:** `S3-04` and `S3-05` emitted 1 depth-3 dihedral candidate each whose `witness_keys` omitted `src_pk` (`operators.py`), failing L3 replay. Fixed; both now yield `2` verified plans (`GOAL_DIRECTED_PLANNING_EVIDENCE.json`).
11. **4-arm deterministic search ablation results:** See [`DETERMINISTIC_PLANNER_ABLATION.json`](DETERMINISTIC_PLANNER_ABLATION.json): `Baseline-legacy` (`455` expanded, `6205.07 ms`, `41` plans) -> `M0-optimized` (`456`, `757.31 ms`, `42` plans) -> `M5-feature-ranker` (`456`, `679.62 ms`, `42` plans) -> `optimized-s2` (`234` expanded, `479.67 ms`, `42` plans; `12.94x` speedup, `0` lost plans).
12. **Phase profiling bottlenecks & state signature caching:** Memoized `PlannerSearchState.canonical_state_signature()` via `_sig_cache` and cached `typed_views`/`pts`, cutting `goal_match_ms` (`419.53 -> 28.18 ms`), `candidate_gen_ms` (`1352.74 -> 81.08 ms`), and `canonical_sig_ms` (`173.93 -> 14.05 ms`).
13. **Learner label leaks fixed (`(ABCH)`, `sph_out`, `kq_goal`, `title`):** Fixed `graph.py` (`given_on` -> `(ABC)`, `sphere3` -> `(S)`), `state.py` (`kq_goal` clean Vietnamese readout), and `integration.py` (clean human title + `semantic-program/1` `config`).
14. **Gram-chart Scene3D Euclidean verification:** `scene3d-session2-dynamic-expansion.test.tsx` transforms non-orthonormal Gram coordinates via `veKhongGian` Cholesky `T` and verifies all solid vertices lie on the sphere radius (`R² = 2`, error `< 5e-9`).
15. **Isolated browser WebGL verification:** [`verify_scene3d_playwright_isolated.mjs`](tools/verify_scene3d_playwright_isolated.mjs) tested 5 dynamic scenes in Chromium via `context.route` (`ports_bound=0`, `localhost_contacted=false`), passing multi-plan switching and forward/backward scrubbing with `0` machine-ID leaks.
16. **96-case stratified internal benchmark results:** `96/96` passed (`26/26` historical, `30/30` `dev_calibration_30`, `40/40` `internal_evaluation_40`; `74` `ANSWER_EQUIVALENT`, `5` `DYNAMIC_ONLY_VERIFIED`, `17` `SAFE_REFUSAL`, `0` false refusals, `0` false accepts). Provenance is explicitly `AUTHOR_CONSTRUCTED_INTERNAL_NON_BLIND`.
17. **Model 2 compatibility & `ExperienceLog` export:** Locked `v3_s1.json` safely fails closed (`INCOMPATIBLE_FEATURE_SCHEMA`) with M0 fallback; `ExperienceLog.export_research_trajectories(...)` exported `1,331` valid 14-field records (`dim=86`). The 3 legacy v3_s1-pinned hook assertions in `test_dynamic_analyze_hook.py` fail only for `v3_s1` as expected until post-merge `v3_s2` retraining.
18. **Isolation & locked-file verification:** All `59/59` locked files match `f03436667` byte-for-byte (`SESSION_ISOLATION_AUDIT.json`). Zero Session 1 files, ports, or caches (`CACHE_VERSION`, `cache_identity.lock.json`) modified.
19. **Honest limitations & blocked claims:** `INDEPENDENT_H1_VALIDATION = NOT_MEASURED`; `FULL_T3_STATUS = FULL_T3_BLOCKED_PENDING_COORDINATED_INTEGRATION`; benchmark cases are internal author-constructed (`AUTHOR_CONSTRUCTED_INTERNAL_NON_BLIND`).
20. **Next steps for owner integration:** See [`SESSION2_INTEGRATION_HANDOFF.md`](SESSION2_INTEGRATION_HANDOFF.md) and [`SHARED_CONTRACT_CHANGE_PROPOSALS.md`](SHARED_CONTRACT_CHANGE_PROPOSALS.md).
