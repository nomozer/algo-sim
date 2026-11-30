# PresentationStepGraph Authority & Scene3D Synchronization Report (`dynamic-construction-quality-closure`)

**Run ID:** `dynamic-construction-quality-closure`  
**Commits:** `a6707d04b` (frontend), `13a9ec621`, `4393b2a90`, `7f83e52ae` (backend)  
**Playwright Receipt (Offline Mode, `0` Network Ports):** `FRONTEND_BROWSER_ACCEPTANCE.json` (`sha256: 809597cceed75139f58f7b33106cd99c4dd731daf37f1f3950b959fda3a2f6f8`)  
**Step Parity Receipt:** `STEP_SCENE3D_SYNCHRONIZATION_REPORT.json` (`sha256: 35d366abf1784505c92a42d340c0a004d827b93423724d76f1b4d709f57eddd7`)

---

## 1. Root Synchronization Bug Eliminated

Previously, when rendering Dynamic Planner multi-plan scenes on the frontend (`scene3d-semantic-policy.ts`), legacy presentation post-processors (`hasStaleFormation`, `expandPrimaryPolyhedralFoundation`, `splitBundledCertifiedHeight`, `expandVerifiedExplanatoryRelations`) re-split or rebuilt step sequences from `rawScene.events`. This caused step counts to diverge between:
- the plan pill badge (`ConstructionPlanSwitcher`),
- the 3D scene stepper / dock (`buildDynamicPresentationPlan`), and
- backend `PresentationStepGraph` / `scene3d.formation.steps`.

At the same time, Legacy `semantic_program/formation.py` scenes (non-dynamic planner) relied on that legacy path and could not be altered without regressing Session 1 behavior.

---

## 2. Gated Frontend & Backend Synchronization Fix

1. **Strict Gating (`frontend/src/simulations/domains/geometry/scene3d-model.ts` & `scene3d-semantic-policy.ts`, `a6707d04b`):**
   - Added `isDynamicPlannerScene(scene)` (`scene.diagnostics.dynamic_construction === true || scene.diagnostics.source === "dynamic_construction_planner"`).
   - Guarded `hasStaleFormation` with `!isDynamicPlannerScene(cleanInput)`.
   - Routed dynamic scenes through `buildDynamicPresentationPlan(cleanInput)` when `isDynamicPlannerScene(cleanInput) && formation.steps.length >= 2`, preserving exact **1:1 authority** with backend `scene3d.formation.steps` without legacy splitting, while keeping Legacy scenes unchanged.
   - Coerced `step_summary.next_use` cleanly (`string | string[]`) so array-valued continuity annotations from `construction_continuity.py` never break frontend display.
2. **Plan Switcher & Authoritative Step Count (`ConstructionPlanSwitcher.tsx` & `construction-plan-bundle.ts`):**
   - Added meaningful Vietnamese `method_label`s (`Trục đáy & trung trực SC`, etc.) generated deterministically from alternative proofs (`compile_multiplan_scene3d_bundle`).
   - Preferred `plan.scene3d.formation?.steps?.length` (and backend-synced `step_count`) in plan pill counters (`Cách 1 (Trục đáy & trung trực SC) · 8 bước · 4 phụ`).
3. **Mobile Access & Header Layout (`WorkspaceTabBar.tsx` & `global.css`):**
   - Set `aria-label="Bài toán mới"` on `#btn-header-change-prob`, `.ws-header-left` `flex: 1 1 auto; min-width: 0`, and enforced `32x32` tap target at mobile/tablet breakpoints (`<= 860px`, `<= 480px`).

---

## 3. Verified Parity & Browser Results on HEAD `7f83e52ae`

- **Backend 138-Case Closure (`CONSTRUCTION_CORRECTNESS_CLOSURE.json`):**
  - `step_count_mismatch_plans`: **`0 / 182`** (zero divergence between `PresentationStepGraph.steps`, `scene3d.formation.steps`, and `plan.step_count`).
  - `multiplan_all_distinct_labels`: **`58 / 58`** multi-plan cases have distinct non-empty Vietnamese `method_label`s.
  - `L4` Continuity & Scene Verification: **`182 / 182` passed**.
- **Zero-Port Playwright Chromium Offline Acceptance (`not_live_http_product_acceptance: true`):**
  - Served built `frontend/dist/` over Chromium `page.route("http://axo.local/**")` with mocked offline payloads (`D:\tmp\axo-session2-browser-cases.json`, `0` bound network ports).
  - **`15 / 15` cases PASSED** (`0` console errors, `0` page errors, `0` machine ID leaks, `0` doubled nouns).
  - **`28 / 28` checked plans across all 15 cases achieved `delta = 0`** (`max_delta = 0`) between `badge_steps`, `stepper_total`, `dock_steps_count`, and `expected_steps`.
  - **Viewport checks:** `desktop_1366x768`, `tablet_768x1024` (`32x32`, `horizontal_overflow_px = 0`), `mobile_390x844` (`32x32`, `horizontal_overflow_px = 0`, composer opens on tap -> **`mobile=PASS`**).

### Evidence Screenshot SHA-256s (`screenshots/`)

- `case_cs_rect_1920x1080.png`: `5bc8cfa32ed9a26716436ed1c828f3b0b096195f394c19a1b5a0a44812604e5a`
- `case_dihedral_1920x1080.png`: `922e88b9f23fc1e402c5a4d453a7a8292060eeed6e78a8830c5a6fccc9637e48`
- `case_sec_mnp_1920x1080.png`: `63287f7cbfab27ea60448f25cdd18849ddb3a97832ecb3e8ac069df4c56ef1b4`
- `desktop_1366x768.png`: `d9db6c75cecfa268619b7e3cba6e5b9c8d860b49ef8622baf194d756d945a429`
- `tablet_768x1024.png`: `ac05e1b65491635d4490e8631451ba29e6d5ff3a08c65f3e37d86302357bb09d`
- `mobile_390x844.png`: `9412eb6f00291991f05fafb2dd680522283a5d0a088f453647aa638276b6da42`
- `mobile_390x844_new_problem_opened.png`: `aa049c3b1135d36a0c7d47b8822d673b8bb1f977b03b8e644f2ec352504f1da8`
