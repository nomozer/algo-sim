# Frontend Design System, Scene3D Visual Language & Role Boundary

> Single authoritative specification for AlgoSim's UI design tokens (`frontend/src/styles/{tokens,global}.css`), 4-axis Scene3D visual semantics (`scene3d-roles.ts`, `scene3d-semantic-policy.ts`), Single-Stroke Priority, `Oxyz` policy, 3D-simulation vs 2D-illustration role boundary, and unified Live ↔ Library presentation invariants.

---

## 1. Three Separated Design Layers, Website UI Tokens & 3D/2D Role Boundary

1. **Website UI Tokens (Light-Mode Notion-Calm · `frontend/src/styles/tokens.css`, `global.css`):**
   - **Surfaces & Ink:** `--canvas: #ffffff`, `--canvas-soft: #f6f5f4`, `--surface: #ffffff`, `--hairline: #e6e6e6`, `--ink: #000000`, `--ink-secondary: #31302e`, `--ink-muted: #615d59`, `--ink-quiet: #716d69` (AA ≥ 4.5:1 text), `--ink-faint: #a39e98` (borders/strokes only — never text, enforced by `tokens.test.ts`).
   - **Single Structural Action Color:** `--primary: #0075de`, `--primary-active: #005bab`, `--on-primary: #ffffff`. Sticker accents (`--accent-sky`, `--accent-purple`, `--accent-orange`, `--accent-teal`, `--accent-green`) are reserved for simulation/state badges, never secondary UI actions (enforced by `ui-hygiene.test.ts`).
   - **Causal Role CSS Tokens (synced with `MAU_VAI_TRO` in `scene3d-roles.ts`):** `--geo3d-vai-tro-dich: #0075de`, `--geo3d-vai-tro-du-kien-so: #c2410c`, `--geo3d-vai-tro-trung-gian: #fb923c`, `--geo3d-vai-tro-boi-canh: #6b7280`.
   - **Typography, Radii, Elevation & Layout:** `Inter` system stack, crisp `--rounded-xs/sm/md/lg` (`4/5/8/12 px`, no pill radii on form inputs), multi-layer low-alpha `--shadow-soft` / `--shadow-elevated` (flat hairline at rest), `--transport-max: 1120px`, responsive `stage-3d` `@container` tiers.
2. **Primary 3D Spatial Simulator vs Read-Only 2D Illustration (`scene3d-roles.ts`, `scene3d-semantic-policy.ts`, `illustration-renderer.ts`):**
   - **3D (`Scene3D` / `scene3d-view.tsx`)** is the sole interactive spatial construction simulator in `SimulationWorkspace.tsx` (no 2D/3D workspace toggle and no parallel 2D simulation pipeline). All acceptance QA visual captures target 3D exclusively.
   - **2D (`IllustrationRenderer` / `IllustrationSurface`)** serves static read-only library card thumbnails and previews only (`LibraryView`, `CatalogSamplePreview`), reusing the same palette and symbol semantics.
   - **Unified Live ↔ Library Authority:** Live problems, `11/11` accepted public library samples, saved history, and `/s/<share_id>` links share **one presentation contract** (`certifiedHybridGivenDimensions`, `base_right_angles`, `equal_segment_marks`, `isGivenOrigin`, unified lifecycle). Frontend stays semantic-dumb (`0` internal backend `producer ===` branches, enforced by `semantic-dumb-frontend.test.ts`).
3. **Pedagogical Interaction Modes (`interaction-state.ts`, `SimulationWorkspace.tsx`):**
   - **Mode A (Simulation — default):** Interactive step playback, isolate, orbit, zoom, inspect without revealing final numeric answers (`response_projection.py`).
   - **Mode B (Analysis / Teacher / Solution):** Reveals verified exact quantities, 3-tier step copy (`action` / `rationale` / `theorem`), and proof certificates when requested.

---

## 2. Four-Axis Scene3D Visual Contract & Semantic Palette

Every visual decision decouples four independent axes:
1. **Geometry Type & Semantic Role** (base role color decoupled from interaction/focus; e.g. `STANDALONE_SPHERE` uses neutral Porcelain `#7C8B9E` + Slate equator `#475569`/`#64748B`, `CIRCUMSCRIBED_SPHERE` uses Sphere Teal `#0F766E`, and `INSCRIBED_SPHERE` + `INSCRIBED_CIRCLE` share official Inscribed Amber `#D97706` while keeping distinct 3D shell vs 2D circle fill/geometry semantics).
2. **Geometry Role** (solid edge, altitude/perpendicular, section, studied line, extension ray, cutting/auxiliary plane).
3. **Real 3D Visibility** (camera-dependent front-solid / back-dashed via `SOLID_FACE` and `selfOccludingSphere` occlusion; `HIDDEN_STROKE_RATIO = 0.86`, dash `0.16 / 0.12`; `forceDashed` is reserved solely for unbounded extension rays — never `alwaysDashed` on finite reference, bisector, generatrix, or radius segments).
4. **Step Focus** (emphasis on current step without mutating geometry type).

| Mathematical Role | Color | Stroke / Opacity / Mark Rule | Grounding & Lifecycle Rule |
|---|---|---|---|
| **Given / Structural Vertex** (`origin="free"` or `"given"`) | Charcoal `#31302E` | Haloed ink label `.geo3d-label` (priority-ordered 2-ring collision avoidance) | Unified charcoal across live & samples; hides atomically when point is inactive. |
| **Derived / Section Vertex** | Teal `#0F766E` (`.vai-phu`) / Terracotta `#C85A32` (`.vai-thiet-dien`) | Distinct dot marker + role badge | Appears strictly at its construction step (never prematurely). |
| **Solid Shell & Structural Edge (`solid_main`)** | Porcelain `#7C8B9E` (BackSide `0.75a` + FrontSide `0.12a`), Visible `#1E293B` (`3.6 px` @720p), Hidden `#64748B` dashed (`0.86×` = `3.10 px`) | Canonical `edge_ownership` + `SOLID_FACE` occlusion (`Back 5`, `Section 7`, `Curved 7.5`, `Lines 8`, `Rim 10`) | Structural edges never turn Cobalt unless explicitly studied (`isPrimarySpatialLine` excludes bare `edge_line_ref`). |
| **Altitude, Common `⊥`, Certified `⊥`** | Teal `#0F766E` | Solid `2.7 px` / dashed hidden `2.35 px`; square `⊥` (`0.026 × H`, `16–22 px`, `≤ 0.3 × edge`) | Exact-Kernel Gram verified on `exactSceneOriginOf(scene)` (never rounded Cholesky coords). Deduplicated 1 `⊥` per `(foot, relation)` via `chonDauChungNhan`; butterfly `-u` layout + ≤1 vertical mark per foot (`datCoGocVuong`); free in-plane arm turns with view (`xoayCanhTuDo`); suppressed if supporting auxiliary plane/line hides. |
| **Studied Line, Skew Lines, Verified Angle Arc** | Cobalt `#2563EB` | Solid `2.7 px`; `0.16` fan + `2.1 px` arc; collision-avoiding HTML degree labels | Active strictly from the targeting step (`isStudiedSpatialLineOrSegment`); when the distance between two lines is asked and they are edges of the solid, those edges take this colour; plane–plane angles never color carrier edges as studied lines; dihedral rays stop at nearest named point. |
| **Cross-Section / Cutting Intersection** | Terracotta `#C85A32` | Fill `0.32` (3D) / `0.24` (2D), bold outline `4.5 px` @720p (hidden `3.87 px`) | Operation-grouped wave (`section_trace`); polygon fill appears only when boundary closes (`CLOSE_SECTION`). |
| **Contextual Auxiliary Extensions** | `section_ray_extension` Terracotta `#C85A32` · `edge_extension` Slate `#64748B` · `auxiliary_diagonal` Teal `#0F766E` | Dashed (`forceDashed: true`), `2.15 px` (hidden `1.85 px`) @720p | Yields collinearly to solid section traces (zero double-painted strokes); retires immediately after last usage wave. |
| **Cutting / Auxiliary Plane (`plane3`)** | Violet `#6D28D9` (cutting; secondary `#8B3DFF`) / Teal `#0F766E` (bounded auxiliary plane) | 5-state opacity (`active 1.0`, `supporting 0.68–0.74`, `proof 0.64`, `target/tangent 0.78`, `retired 0/0.28`); border `2.7 px` with floor `≥ 0.42` visible / `≥ 0.28` hidden; compact 4-vertex collar patch bounded within camera frame | `captureSelectionObjectBaselines` runs before scaling (no opacity squaring). Existing solid faces highlight directly as carriers (`0.075` tint) without detached `AUXILIARY_PLANE` sheets. Never draws 3-vertex defining triangles or face-coplanar `coplanar_guide:` edges. |
| **Equal Ticks & Base Angle Marks** | Ink `#1E293B` ticks · Teal `#0F766E` base `⊥` · Cobalt `#2563EB` base-angle arc | `1`/`2`/`3` orthogonal ticks; Gram-verified base `⊥` & stated non-right angle arcs + HTML labels | Deduplicates nested collinear equal ticks; unstated/misstated angles receive no arc; base `⊥` avoids altitude/angle corners. A step that relies on a right angle, a midpoint or a parallel pair shows it (`⊥` square, ticks, matching chevrons), also for an asked right angle, without writing `90°`. A mark sits on the stroke the learner sees: an edge, a constructed line, or the border of a plane patch; ticks turn with the view so that they stay across it. No mark is added for decoration. |
| **Circles & 3D Volumetric Spheres** | **Given/Standalone Sphere** Porcelain `#7C8B9E` (`0.12`) + Slate equator (`#475569` front / `#64748B` hidden); **Circumscribed Sphere** Sphere Teal `#0F766E` (`0.085`) + Teal equator (`#0F766E`); **Inscribed Sphere** Inscribed Amber `#D97706` (`0.16`) + Amber equator (`#D97706`); **Base Circle** `#1E293B` + `#7C8B9E` (`0.09`); **Inscribed Circle** Amber `#D97706` (`0.08`); **Circumcircle** Cobalt `#2563EB` (`0`); **Section Circle** Terracotta `#C85A32` (`0.32`) | Two-pass translucent 3D shell visible from `formProg = 0` (`0.30 + 0.70u`), static equatorial `sphere_reference` with camera-dependent front-solid/back-dashed occlusion via single source `resolveSphereReferenceEquatorColors` | Decorative revolve/spin animations removed (`stepEntranceRef` 650 ms highlight pulse, `cameraTween`, orbit/zoom, autoplay/pause/replay, `prefers-reduced-motion` preserved). Collinear target radii (`IO`/`MS`/`IS`) paint end-to-end via `sphere_radius` priority overlay (`#D97706` for inscribed sphere radii, `#0F766E` for circumscribed sphere radii). |

---

## 3. Single-Stroke Multi-Role Priority & `Oxyz` Policy

- **Single-Stroke Priority (`doanNhuongCanh` / `yieldColinear`, never double-painted):**
  `4` Section edge (`#C85A32`) → `3.5` Sphere radius (colour of its sphere, drawn over the solid's edges) → `3` Altitude / Certified distance `⊥` (`#0F766E`) → `2` Active studied / skew line (`#2563EB`) → `1` Structural solid edge (`#1E293B`) → `0` Edge or section-line extension and positive `Oxyz` axis ray (`#475569`). The rank is `segPriorityRank` in `scene3d-view.tsx`.
- **Explicit `Oxyz` Axes (`isExplicitOxyzCoordinateScene`):** Enabled only when the problem declares an explicit `Oxyz` coordinate frame; infinite rays (`voHan = true`) excluded from camera bounds; uses textbook elevation `22.4°` (`HUONG_SGK`).

---

## 4. Timeless Construction, Pedagogy & Camera Invariants

- **Official Samples (`RULES.md` §5.2, item 11):** `PUBLIC_GEOMETRY_SAMPLES` (`11` curriculum samples in `frontend/src/data/advanced-geometry-samples.json`, built by `backend/scripts/build_advanced_geometry_samples.py`, locked by `ACCEPTED_SAMPLE_CONSTRUCTION_DIGEST` & thumbnail SHA-256) and `LEGACY_GEOMETRY_SAMPLES` (`11` regression fixtures in `frontend/src/data/geometry-samples.json`). Accepted math and methods are preserved; shared visual/lifecycle improvements apply uniformly.
- **One Operation Per Step & Exact Grounding:**
  - Complete plans rank by `(unlocated_spatial_feet, score_tuple)` (`planner.py`), deduplicating isomorphic alternatives and syncing auxiliary point labels across plans (`shared_point_labels_by_coord`).
  - Dropping a perpendicular draws foot + segment together; intersections/midpoints absorb bare parent-line steps; section circles include their radii; goal readouts fold onto the completing step; no standalone renderer-helper great-circle steps.
  - Existing faces/altitudes are reused instead of rebuilt; inspheres and cross-sections (Strategies A3, C, B) emit exact-rational Gram-verified witnesses while keeping non-authoritative helpers (`authoritative: false`) out of `authoritative: true` `depends` lists.
  - Sequence quality gate `_audit_construction_sequence_quality` (4 checks in `validate_student_presentation_output`) enforces active segment endpoints, active mentioned symbols, zero unused auxiliaries, and non-circular perpendicularity rationales. Explanations appear only for genuine geometric reasoning (zero boilerplate or incidence-axiom restatements; zero `"cấu hình minh họa"` on determined solids).
- **Reversible Auxiliary Lifecycle & Camera Stability (`scene3d-auxiliary.ts`, `scene3d-camera.ts`):**
  - `isObjectActiveAtStepByContract` evaluates `reappear_steps` before `active_windows`; a given edge takes the studied or result colour, and an existing edge its `⊥` mark, only from the step that uses it (`goal_step`, `perpendicular_witness.min_step`); `superseded_math_helper` and `SOLID_FACE_DUPLICATE_PLANE` stay hidden under `Hình phụ`; viewport and Study Dock share `resolveEffectiveHiddenAux`; same-problem plan switching resets atomically to step 0 and stops autoplay.
  - Camera framing uses bell-curved horizontal-base elevation (`~25°`), `tiLeCoCanhMin` foreshortening penalty, vertical-cylinder cap (`≤ 28°`), non-authoritative witness exclusion, penalties for views in which a vertex or a constructed segment seems to lie on another one, a segment shrinks to a point, or two given lengths overlap (thresholds in `MUC_DOC_DOAN_DUNG`; a view below a comfort level loses to a readable one of its rank), and `baseFitDist` non-drift recovery across steps. The view is chosen once for the whole construction, never per step, and a view the learner turned is kept.
  - Size labels keep clear of the panels that float over the canvas (`LOP_PHU_KHUNG`) and are placed again when one of them grows, shrinks or moves (`theoDoiVungChe`), so a given length never stays hidden after a panel closes.
  - Algebraic units normalize via `resolveSceneLengthUnit` / `formatValueWithSymbolicUnit`, prioritizing symbolic expressions (`3a/2`, `a√3/2`) over bare normalized numbers across Study Dock and 3D annotations without solid-anchor collisions.
