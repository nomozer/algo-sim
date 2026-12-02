# CONSTRUCTION QUALITY AND SCENE3D REPORT — `learnable-construction-policy-geometry-intelligence`

**Branch:** `feat/geometry-model2-development` (commit `e3065835bbafb323394946bac88e942c65bd39b0` and ancestors `92d17869f`, `3ce8c0770`, `48fe61f87`)  
**Offline Contract:** `ALLOW_LIVE_AI="0"`, `AXO_MODEL2_ADVISOR_MODE="off"`, `localhost_ports_opened = 0` (`ZERO_PORT_OFFLINE_PLAYWRIGHT_MOCKED_API_SWIFTSHADER`, `not_live_http_product_acceptance = true`)

---

## 1. Construction Quality Evaluation (`L1–L6` across `agv_cycle4`)

Ran via `D:\tmp\axo-session2-lcp-geometry-intelligence\run_portable_validation.py` on commit `e3065835b` (`2026-12-02T06:04:39Z`):

| Layer / Metric | C166 Baseline (`agv_baseline`) | Post-Cycle 1 & Cycle 4 (`agv_cycle4`) | Status |
|---|---|---|---|
| **Layer 1 (`L1` Math Hard Gate)** | `26 / 26` (`1.0`) | `26 / 26` (`1.0`) | `PASS` |
| **Layer 2 (`L2` Completeness)** | `26 / 26` (`1.0`) | `26 / 26` (`1.0`) | `PASS` |
| **Layer 3 (`L3` Optimality Policy)** | `BEST_FOUND_UNDER_DEFINED_BUDGET` | `BEST_FOUND_UNDER_DEFINED_BUDGET` (`depth<=8, exp<=250`) | `HONEST_BOUND` |
| **Layer 4 (`L4` Dependency Hard Gate)** | `26 / 26` (`1.0`) | `26 / 26` (`1.0`) | `PASS` |
| **Layer 5 (`L5` Structural Explainability)** | `21 / 26` | **`26 / 26` (`1.0`)** (`+5` closed via `presentation_l5_and_method_labels.patch`) | `CLOSED` |
| **Layer 6 (`L6` Scene3D Readiness)** | `26 / 26` (`1.0`) | `26 / 26` (`1.0`) | `PASS` |
| **`M05` Proof Nodes (mean / median)** | `11.615 / 11.0` | `11.615 / 11.0` | `PRESERVED` |
| **`M06` Presentation Steps (mean / median)** | `4.654 / 4.0` | `4.654 / 4.0` | `PRESERVED` |
| **`M07–M08` Auxiliary Usage** | `52` aux, `0 / 52` unused (`0.0`) | `52` aux, `0 / 52` unused (`0.0`) | `PASS` |
| **`M09` Witness Coverage (direct / transitive)** | `0.346154 / 1.0` | `0.346154 / 1.0` | `PASS` |
| **`M10` Duplicate Construction Rate** | `0.0` | `0.0` | `PASS` |
| **`M11` Grounding / Provenance / Leak-Free / Unique Names** | partial L5 (`21/26`) | `1.0 / 1.0 / 1.0 / 1.0` (`26/26`) | `CLOSED` |
| **`M12` Multi-Plan Diversity (`6` alt pairs)** | `different_method=2/6` (`0.333333`), `alt_chain=1`, `sym=3`, `0` switch fail | `different_method=2/6` (`0.333333`), `alt_chain=1`, `sym=3`, `0` switch fail | `PASS` |

Notice on `M12`: symmetric variants (e.g., circumsphere lateral-edge choices `SC` vs `SA` vs `SB`) are explicitly classified as `symmetric_construction_variant`, distinct from `alternative_operator_chain` and `different_mathematical_method` — we do **not** claim symmetry variants as new mathematical methods.

---

## 2. Full 138-Case Explainability, Symbol Ownership & Strict `L4` Replay

Executed in `run_cycle4_extensions.py` across the `96` historical + `42` additional Vietnamese corpus (`184` total generated plans):

- **Solved & Verified:** `114 / 115` positive (`1` parser boundary gap `AUD-S05` attributed to immutable Session 1 `local_geometry_parser.py`), `23 / 23` negative refused (`0` false accepts, `0` wrong-served).
- **Independent Oracle & Strict Replay:** `184 / 184` plans passed independent pure-`Fraction`/Gram oracle (`zero_axo_solver_imports`); `184 / 184` plans passed `verify_full_proof_and_scene(..., scene3d=sc, strict_node_replay=True)`.
- **Symbol Ownership & Pedagogical Hygiene:**
  - `doubled_noun_plans = 0 / 184`
  - `machine_leak_plans = 0 / 184` (`pt_`, `ln_`, `seg_`, `pl_`, `sec_`, `vec_` absent from learner text)
  - `fallback_phuong_an_plans = 0 / 184`
  - `step_mismatch_plans = 0 / 184`
  - `psg_invalid_plans = 0 / 184`
  - `continuity_fail_plans = 0 / 184`
  - `multiplan_distinct_labels = 60 / 60` cases with `>= 2` plans
  - `mean_internal_rubric_32 = 30.86 / 32`
  - `explainability_24_historical_probe_passed = 24 / 24`
  - `exp_b1b_passed = true` (`EXP-B1b` reuses midpoint `M` cleanly without doubled `SSM` / projection spam).
- **Important Non-Claim:** All rubric metrics above are internal deterministic structural checks (`mean_internal_rubric_32 = 30.86`). Human teacher/pedagogical validation remains unmeasured: **`EXTERNAL_PEDAGOGICAL_VALIDATION = NOT_MEASURED`**.

---

## 3. Cycle 4 H2 `curved_section3` / `curved_solid3` Scene3D Contract Closure (`e3065835b`)

During Cycle 4 Step 2 property validation with `verify_full_proof_and_scene(..., scene3d=sc, strict_node_replay=True)`, all 10 H2 positive cases failed with `SECTION_OR_INTERSECTION_MISMATCH: section 'csec_1' is open or has <3 vertices` because `presentation_adapter.py` previously emitted `type="section", render="curved_section"` for every `CurvedSectionWitness` (violating both `RENDER_KINDS` in frontend `scene3d-model.ts` and polygonal `section` invariance in `construction_continuity.py`).

Commit `e3065835b` closed this strictly within Session 2 owned files (`objects.py`, `operators.py`, `presentation_adapter.py`, `test_advanced_geometry_slices.py`):
- `CIRCLE_PERP_AXIS` -> `type="circle3", render="circle", surface_role="SECTION_REGION"` (`center`, `normal`, `radius_sq`)
- `ELLIPSE_OBLIQUE_INTERIOR` -> `type="ellipse3", render="ellipse", surface_role="SECTION_REGION"` (`center`, `normal`, `major_dir`, `minor_dir`, `semi_major_sq`, `semi_minor_sq`)
- `RECTANGLE_PARALLEL_TO_AXIS` & `ISOSCELES_TRIANGLE_THROUGH_APEX` -> exact rational `polygon_vertices` computed in `_exec_curved_solid_plane_section` when chord radical lies in $\mathbb{Q}$, emitted as `type="section", render="polygon", closed=True, surface_role="SECTION_REGION"` (falling back to `render="non_visual"` on irrational chord widths without float approximation)
- `curved_solid3` -> emits `rim_point=None` and exact `height_sq` under `chart_metric`, and `"curved_solid"` is initialized in Step 0 (`INIT`) alongside `"solid"`.
- **Re-verification:** `agv_cycle4` Scene3D semantic checks `J1–J8` = **`26 / 26`** passed; Cycle 3 `36 / 36` property checks (`H1: 12`, `H2: 12`, `H3: 12`) and `16 / 16` metamorphic checks all passed `verify_full_proof_and_scene(..., scene3d=sc, strict_node_replay=True)`.

---

## 4. Frontend Scene3D Vitest & Isolated Chromium SwiftShader WebGL Verification

### 4.1 Offline Vitest Suite (`repo_sandbox`, read-only junction to `node_modules`)
Ran `npx vitest run` on clean `SS2_WT/frontend` snapshot paired via NTFS junctions with `SS2_WT/backend` & `SS2_WT/docs` (`0` edits to `frontend` or `MAIN`):

| Test File | Tests | Result | Duration |
|---|---:|---|---|
| `src/simulations/domains/geometry/scene3d.test.tsx` | `65` | `65 passed` | `265ms` |
| `src/components/construction-step-editor.test.tsx` | `26` | `26 passed` | `1179ms` |
| `src/simulations/domains/geometry/scene3d-curved-transitions.test.ts` | `9` | `9 passed` | `102ms` |
| `src/simulations/domains/geometry/axo-continuous-construction-invariants.test.tsx` | `12` | `12 passed` | `1937ms` |
| `src/simulations/domains/geometry/adapter3-simulation-demos.test.tsx` | `4` | `4 passed` | `48ms` |
| **Total** | **`116`** | **`116 passed, 0 failed`** | **`4.62s`** |

`npx vite build` succeeded cleanly (`324` modules transformed in `7.35s`).

### 4.2 Offline Chromium SwiftShader WebGL Mocked Audit (`run_playwright_cycle4.mjs`)
- **Mode:** `ZERO_PORT_OFFLINE_PLAYWRIGHT_MOCKED_API_SWIFTSHADER` serving isolated Vite `dist` at `http://axo.local/**` (`localhost_ports_opened = 0`, `not_live_http_product_acceptance = true`).
- **20 Cases Tested:**
  - `15` canonical `export_browser_cases.py` Route-D payloads (`cs_rect`, `sec_mnp`, `sec_par2`, `dpl_3p`, `dihedral_perp`, `skew_cube`, `inter_trap`, `par_planes`, `ang_sc`, `vol_prism`, `vol_sabc`, `dpp_prism`, `dpp_pyr`, `ang_lp`, `cs_sq_mid`).
  - `5` Cycle 1 / Cycle 3 `SimulationEnvelope` payloads: `c1_ln_057_proj` (`2` steps), `c3_h3_insphere_lfa_nf_10` (`3` steps, `sphere3`), `c3_h1_sphere_secant_circle3` (`3` steps, `circle3`), `c3_h2_cyl_ellipse3` (`3` steps, `ellipse3`), `c3_h2_cone_tri_section` (`3` steps, polygonal `section` on `curved_solid`).
- **Observed Results:**
  - `cases_passed = 20 / 20` (`all_cases_passed = true`)
  - `max_step_delta = 0` (`all_sync_zero = true`: `expected_steps == stepper_total == badge_steps == dock_steps_count` across all plans)
  - `page_errors = []` (`0`), `console_errors = []` (`0`) across all `20` cases
  - `canvas_size = [1289, 1042]` at `1920x1080`, `0` machine ID leaks, `0` doubled nouns, `0` `"phương án"` fallback badges
- **Responsive Viewports (tested on `cs_rect`):**
  - `desktop_1366x768`: `page_errors=[]`, `horizontal_overflow_px=0`, `switcher_visible=true`, `new_problem_btn_box = 26x26` (deferred header patch `ui_header_tap_target_32px.patch` kept unapplied per `§17 N3 OUT_OF_UI_SCOPE`).
  - `tablet_768x1024`: `page_errors=[]`, `horizontal_overflow_px=0`, `switcher_visible=true`, `new_problem_btn_box = 32x32`.
  - `mobile_390x844`: `page_errors=[]`, `horizontal_overflow_px=0`, `switcher_visible=true`, `new_problem_btn_box = 32x32`.
- **UI Scope Honesty:** `git diff 2864d1fb5..HEAD -- frontend/` is completely empty; zero UI code outside Session 2 backend construction adapters was modified, and mocked offline browser verification is explicitly distinguished from live HTTP product acceptance (`PRODUCTION_DEPLOYMENT_VERIFIED = NO`).
