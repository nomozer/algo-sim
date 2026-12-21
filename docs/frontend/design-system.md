# Frontend Design System, Scene3D Visual Language & Role Boundary

> Single authoritative specification for AlgoSim's UI design layers, 4-axis Scene3D visual semantics, Single-Stroke Priority, `Oxyz` policy, 3D-simulation vs 2D-illustration role boundary, and unified Live ↔ Library presentation invariants. Website UI tokens & layout rules live in [`../../DESIGN.md`](../../DESIGN.md) and `frontend/src/styles/{tokens,global}.css`.

---

## 1. Three Separated Design Layers & 3D/2D Role Boundary

1. **Website UI Tokens (`../../DESIGN.md`, `tokens.css`, `global.css`):** Light-mode typography, navigation, modals, responsive `stage-3d` `@container` tiers, and single primary action color (`--primary`; enforced by `ui-hygiene.test.ts` and `tokens.test.ts`).
2. **Primary 3D Spatial Simulator vs Read-Only 2D Illustration (`scene3d-roles.ts`, `scene3d-semantic-policy.ts`, `illustration-renderer.ts`):**
   - **3D (`Scene3D` / `scene3d-view.tsx`)** is the sole interactive spatial construction simulator in `SimulationWorkspace.tsx` (no 2D/3D workspace toggle and no parallel 2D simulation pipeline). All acceptance QA visual captures target 3D exclusively.
   - **2D (`IllustrationRenderer` / `IllustrationSurface`)** serves static read-only library card thumbnails and previews only (`LibraryView`, `SamplePreview`), reusing the same palette and symbol semantics.
   - **Unified Live ↔ Library Authority:** Live problems, `11/11` accepted public library samples, saved history, and `/s/<share_id>` links share **one presentation contract** (`certifiedHybridGivenDimensions`, `base_right_angles`, `equal_segment_marks`, `isGivenOrigin`, unified lifecycle). Frontend stays semantic-dumb (`0` internal backend `producer ===` branches, enforced by `semantic-dumb-frontend.test.ts`).
3. **Pedagogical Interaction Modes (`interaction-state.ts`, `SimulationWorkspace.tsx`):**
   - **Mode A (Simulation — default):** Interactive step playback, isolate, orbit, zoom, inspect without revealing final numeric answers (`response_projection.py`).
   - **Mode B (Analysis / Teacher / Solution):** Reveals verified exact quantities, 3-tier step copy (`action` / `rationale` / `theorem`), and proof certificates when requested.

---

## 2. Four-Axis Scene3D Visual Contract & Semantic Palette

Every visual decision decouples four independent axes:
1. **Geometry Type** (base color — never overridden by inscribed/auxiliary role; e.g. `INSCRIBED_SPHERE` uses Sphere Teal `#0F766E`, never Amber `#D97706` which is reserved for `INSCRIBED_CIRCLE`).
2. **Geometry Role** (solid edge, altitude/perpendicular, section, studied line, extension ray, cutting/auxiliary plane).
3. **Real 3D Visibility** (camera-dependent front-solid / back-dashed via `SOLID_FACE` and `selfOccludingSphere` occlusion; `HIDDEN_STROKE_RATIO = 0.86`, dash `0.16 / 0.12`; `forceDashed` is reserved solely for unbounded extension rays — never `alwaysDashed` on finite reference, bisector, generatrix, or radius segments).
4. **Step Focus** (emphasis on current step without mutating geometry type).

| Mathematical Role | Color | Stroke / Opacity / Mark Rule | Grounding & Lifecycle Rule |
|---|---|---|---|
| **Given / Structural Vertex** (`origin="free"` or `"given"`) | Charcoal `#31302E` | Haloed ink label `.geo3d-label` (priority-ordered 2-ring collision avoidance) | Unified charcoal across live & samples; hides atomically when point is inactive. |
| **Derived / Section Vertex** | Teal `#0F766E` (`.vai-phu`) / Terracotta `#C85A32` (`.vai-thiet-dien`) | Distinct dot marker + role badge | Appears strictly at its construction step (never prematurely). |
| **Solid Shell & Structural Edge (`solid_main`)** | Porcelain `#7C8B9E` (BackSide `0.75a` + FrontSide `0.12a`), Visible `#1E293B` (`3.6/2.2 px`), Hidden `#64748B` dashed (`0.86×`) | Canonical `edge_ownership` + `SOLID_FACE` occlusion (`Back 5`, `Section 7`, `Curved 7.5`, `Lines 8`, `Rim 10`) | Structural edges never turn Cobalt unless explicitly studied (`isPrimarySpatialLine` excludes bare `edge_line_ref`). |
| **Altitude, Common `⊥`, Certified `⊥`** | Teal `#0F766E` | Solid `2.1 px` / dashed hidden; square `⊥` (`0.014 × H`, `8–12 px`, `≤ 0.3 × edge`) | Exact-Kernel Gram verified on `exactSceneOriginOf(scene)` (never rounded Cholesky coords). Deduplicated 1 `⊥` per `(foot, relation)` via `chonDauChungNhan`; butterfly `-u` layout + ≤1 vertical mark per foot (`datCoGocVuong`); free in-plane arm turns with view (`xoayCanhTuDo`); suppressed if supporting auxiliary plane/line hides. |
| **Studied Line, Skew Lines, Verified Angle Arc** | Cobalt `#2563EB` | Solid `2.2 px`; `0.16` fan + `2.1 px` arc; collision-avoiding HTML degree labels | Active strictly from the targeting step (`isStudiedSpatialLineOrSegment`); plane–plane angles never color carrier edges as studied lines; dihedral rays stop at nearest named point. |
| **Cross-Section / Cutting Intersection** | Terracotta `#C85A32` | Fill `0.26–0.32`, bold outline `2.8 px` | Operation-grouped wave (`section_trace`); polygon fill appears only when boundary closes (`CLOSE_SECTION`). |
| **Contextual Auxiliary Extensions** | `section_ray_extension` Terracotta `#C85A32` · `edge_extension` Slate `#64748B` · `auxiliary_diagonal` Teal `#0F766E` | Dashed (`forceDashed: true`), selected cap `≤ 2.7 px` @720p | Yields collinearly to solid section traces (zero double-painted strokes); retires immediately after last usage wave. |
| **Cutting / Auxiliary Plane (`plane3`)** | Violet `#6D28D9` (cutting) / Subtle Auxiliary tint | 5-state opacity (`active 1.0`, `supporting 0.68–0.74`, `proof 0.64`, `target/tangent 0.78`, `retired 0/0.28`); decoupled border floor `≥ 0.42` visible / `≥ 0.28` hidden; compact 4-vertex collar patch bounded within camera frame | `captureSelectionObjectBaselines` runs before scaling (no opacity squaring). Existing solid faces highlight directly as carriers (`0.075` tint) without detached `AUXILIARY_PLANE` sheets. Never draws 3-vertex defining triangles or face-coplanar `coplanar_guide:` edges. |
| **Equal Ticks & Base Angle Marks** | Ink `#1E293B` ticks · Teal `#0F766E` base `⊥` · Cobalt `#2563EB` base-angle arc | `1`/`2`/`3` orthogonal ticks; Gram-verified base `⊥` & stated non-right angle arcs + HTML labels | Deduplicates nested collinear equal ticks; unstated/misstated angles receive no arc; base `⊥` avoids altitude/angle corners. |
| **Circles & 3D Volumetric Spheres** | Inscribed Circle `#D97706`, Circumcircle `#2563EB`, Section Circle `#C85A32`, All 3D Spheres (Given, Inscribed & Circumscribed) + Reference Equator `#0F766E` | Two-pass translucent 3D shell visible from `formProg = 0` (`0.30 + 0.70u`), static equatorial `sphere_reference` synchronized with Sphere Teal `#0F766E` and camera-dependent front-solid/back-dashed occlusion | Decorative revolve/spin animations removed (`stepEntranceRef` 650 ms highlight pulse, `cameraTween`, orbit/zoom, autoplay/pause/replay, `prefers-reduced-motion` preserved). Collinear target radii (`IO`/`MS`/`IS`) paint end-to-end via `sphere_radius` priority overlay. |

---

## 3. Single-Stroke Multi-Role Priority & `Oxyz` Policy

- **Single-Stroke Priority (`doanNhuongCanh` / `yieldColinear`, never double-painted):**
  `4` Section edge (`#C85A32`) → `3` Altitude / Certified distance `⊥` (`#0F766E`) → `2` Active studied / skew line (`#2563EB`) → `1` Structural solid edge (`#1E293B`) → `0` Positive `Oxyz` axis ray (`#475569`).
- **Explicit `Oxyz` Axes (`isExplicitOxyzCoordinateScene`):** Enabled only when the problem declares an explicit `Oxyz` coordinate frame; infinite rays (`voHan = true`) excluded from camera bounds; uses textbook elevation `22.4°` (`HUONG_SGK`).

---

## 4. Timeless Construction, Pedagogy & Camera Invariants

- **Official Samples (`RULES.md` §5.11):** `PUBLIC_GEOMETRY_SAMPLES` (`11` curriculum samples in `frontend/src/data/advanced-geometry-samples.json`, built by `backend/scripts/build_advanced_geometry_samples.py`, locked by `ACCEPTED_SAMPLE_CONSTRUCTION_DIGEST` & thumbnail SHA-256) and `LEGACY_GEOMETRY_SAMPLES` (`11` regression fixtures in `frontend/src/data/geometry-samples.json`). Accepted math and methods are preserved; shared visual/lifecycle improvements apply uniformly.
- **One Operation Per Step & Exact Grounding:**
  - Complete plans rank by `(unlocated_spatial_feet, score_tuple)` (`planner.py`), deduplicating isomorphic alternatives and syncing auxiliary point labels across plans (`shared_point_labels_by_coord`).
  - Dropping a perpendicular draws foot + segment together; intersections/midpoints absorb bare parent-line steps; section circles include their radii; goal readouts fold onto the completing step; no standalone renderer-helper great-circle steps.
  - Existing faces/altitudes are reused instead of rebuilt; inspheres and cross-sections (Strategies A3, C, B) emit exact-rational Gram-verified witnesses while keeping non-authoritative helpers (`authoritative: false`) out of `authoritative: true` `depends` lists.
  - Sequence quality gate `_audit_construction_sequence_quality` (4 checks in `validate_student_presentation_output`) enforces active segment endpoints, active mentioned symbols, zero unused auxiliaries, and non-circular perpendicularity rationales. Explanations appear only for genuine geometric reasoning (zero boilerplate or incidence-axiom restatements; zero `"cấu hình minh họa"` on determined solids).
- **Reversible Auxiliary Lifecycle & Camera Stability (`scene3d-auxiliary.ts`, `scene3d-camera.ts`):**
  - `isObjectActiveAtStepByContract` evaluates `reappear_steps` before `active_windows`; `superseded_math_helper` and `SOLID_FACE_DUPLICATE_PLANE` stay hidden under `Hình phụ`; viewport and Study Dock share `resolveEffectiveHiddenAux`; same-problem plan switching resets atomically to step 0 and stops autoplay.
  - Camera framing uses bell-curved horizontal-base elevation (`~25°`), `tiLeCoCanhMin` foreshortening penalty, vertical-cylinder cap (`≤ 28°`), non-authoritative witness exclusion, and `baseFitDist` non-drift recovery across steps.
  - Algebraic units normalize via `resolveSceneLengthUnit` / `formatValueWithSymbolicUnit`, prioritizing symbolic expressions (`3a/2`, `a√3/2`) over bare normalized numbers across Study Dock and 3D annotations without solid-anchor collisions.
