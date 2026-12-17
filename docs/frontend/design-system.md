# Frontend Design System, Scene3D Visual Language & 2D Parity

> Single consolidated source of truth for AlgoSim's UI design layers, Scene3D visual semantics, Single-Stroke Priority, `Oxyz` coordinate policy, 11 public/legacy geometry samples, and 2D↔3D presentation parity. Website UI tokens & layout rules live in [`../../DESIGN.md`](../../DESIGN.md) and `frontend/src/styles/{tokens,global}.css`.

---

## 1. Three Separated Design Layers

1. **Website UI Tokens (`../../DESIGN.md`, `tokens.css`, `global.css`):** Controls light-mode typography, navigation, modals, Notion-inspired surface elevation, responsive containers (`stage-3d` `@container` tiers), and single primary action color (`--primary`; sticker colors are decorative only, enforced by `ui-hygiene.test.ts` and `tokens.test.ts`).
2. **Scene3D & 2D Geometric Visual Language (`scene3d-roles.ts`, `scene3d-semantic-policy.ts`, `illustration-renderer.ts`):** Three.js / SVG receives semantic sRGB role colors independent of sticker UI palettes. Library samples, Live problems, Saved records, and `/s/<share_id>` links share **one unified visual representation** across both **3D Scene3D** and **2D Illustration**.
3. **Pedagogical Interaction Layer (`interaction-state.ts`, `SimulationWorkspace.tsx`):**
   - **Mode A (Simulation — default):** Interactive step-by-step playback, isolate, orbit, zoom, inspect without revealing final numeric answers on canvas or summary (`response_projection.py`).
   - **Mode B (Analysis / Teacher / Solution):** Reveals computed exact quantities, step justification tiers, and proof certificates when requested.
   - **Fail-Closed Grounding & Zero Fake Affordances:** Never render unverified coordinates/lengths or empty tool controls; use standard Vietnamese high-school geometry vocabulary and SVG-only icons (no emoji/Tofu glyphs).

---

## 2. Semantic Palette & Geometric Symbol Standards

*(Unified across `PHONG_CACH_SCENE3D`, `GEO2D_TOKENS`, and 2D `illustration-renderer.ts`.)*

| Mathematical Role | Standard Color | Stroke / Opacity / Mark Rule | Verification & Lifecycle Rule |
|---|---|---|---|
| **Given / Structural Vertex** (`origin="free"` or `"given"`) | Charcoal `#31302E` | Haloed ink label `.geo3d-label` | Given and free base vertices share one neutral charcoal style — never rendered as derived rust-orange |
| **Derived / Section Vertex** | Derived Teal `#0F766E` (`.vai-phu`) / Section Terracotta `#C85A32` (`.vai-thiet-dien`) | Distinct dot marker + role badge box | Reveals strictly at creation step; labels hide atomically if point is inactive |
| **Solid Shell & Structural Edge (`solid_main`)** | Porcelain `#7C8B9E` (BackSide `0.75a` + FrontSide `0.12a`, curved DoubleSide), Visible `#1E293B` (`3.6/2.2px`), Hidden `#64748B` dashed (`0.78`) | Canonical `edge_ownership` + `SOLID_FACE` occlusion (`Back prepass 5`, `Section 7`, `Curved 7.5`, `Lines 8`, `Rim 10`) | Given/structural edges must carry `boundary_edge_ids` / `formation_roles` and match canonical `MAU.canh`, never faded grey over solid |
| **Altitude, Common Perpendicular & Certified `⊥`** | Teal `#0F766E` | Solid (`2.1px`) / dashed (hidden); square `⊥` mark (`0.014 × H` clamped `8–12px`, `≤ 0.3 × edge`) | Requires verified `CONSTRUCT_HEIGHT`, `perpendicular_witness`, or Exact-Kernel Gram orthogonality; **semantic deduplication** ensures 1 `⊥` glyph per `(foot, relation)`; respected `min_step` gates reused-edge witnesses; a projection witness's arms rest only on segments constructed at or before its step, else direction-only (C176, `quantity_annotations._gan_chung_chi_vuong_goc_hinh_chieu`) |
| **Studied Line, Skew Lines, Non-`⊥` Distance, Verified Angle Arc** | Cobalt `#2563EB` | Solid `2.2px` + dashed extension; `0.16` angle fan + `2.1px` arc | Angle arcs & studied line highlights appear **only** from the exact step targeting them (never at Step 0 or `CLOSE_SOLID`); a dihedral ray ends at the nearest named point lying on it; the step that first draws an angle construction names it in its title (`…; dựng góc giữa X và Y`, same step gate as the renderer: `angleConstructionQuantitiesAt`); step highlights never target a never-drawn `superseded_math_helper` (C176) |
| **Section / Cutting Intersection** | Terracotta `#C85A32` | Fill `0.26–0.32`, bold outline `2.8px` | Reserved strictly for real solid sections / intersection curves (distinct from base fill and cutting planes) |
| **Cutting Plane / Auxiliary Plane (`plane3`)** | Violet `#6D28D9` (cutting plane) / Subtle Auxiliary tint + dashed border (`AUXILIARY_PLANE`) | Sheet `0.065` + dashed outline `0.55`, bounded to vertex hull | Synthesized Exact-Kernel bounded `plane3` for auxiliary face-altitude planes; introduced at step needing it and retained across its active goal group before clean retirement |
| **Equal-Segment & Base Right-Angle Symbols** | Ink `#1E293B` / `#0F766E` | Midpoint ticks (`1`, `2`, `3` orthogonal hashes per congruence group) & non-cluttered base `⊥` marks | Emitted dynamically from verified `op.midpoint_segment` / Gram-right base corners at their step index |
| **Inscribed / Circumscribed Curve & Sphere** | Inscribed `#D97706`, Circumcircle `#2563EB`, Circumsphere `#0F766E` | Two-pass front/back camera visibility | Preserves visual separation on concentric base circles (`matphang.html` reference) |

---

## 3. Single-Stroke Multi-Role Priority & `Oxyz` Policy

- **Single-Stroke Priority (highest wins via `doanNhuongCanh` / `yieldColinear`, never double-painted):**
  `4` Section edge (`#C85A32`) → `3` Altitude / Certified distance `⊥` (`#0F766E`) → `2` Active studied / skew line (`#2563EB`) → `1` Structural solid edge (`#1E293B`) → `0` Positive `Oxyz` axis ray (`#475569`).
- **Explicit `Oxyz` Axes (`isExplicitOxyzCoordinateScene`):** Enabled automatically ONLY when problem/frame specifies an explicit `Oxyz` frame/coordinates (`coordinate_frame`, origin `O(0;0;0)`, `(x; y; z)`); marked infinite (`voHan = true`) so camera bounds frame the finite solid; uses reference familiarity elevation `22.4°` (`HUONG_SGK`).

---

## 4. Official Samples & Presentation Pipeline

- **Authoritative sample sources:** `PUBLIC_GEOMETRY_SAMPLES` (`11` advanced curriculum samples built by `backend/scripts/build_advanced_geometry_samples.py` → `frontend/src/data/advanced-geometry-samples.json`, synced 1:1 with `backend/app/library/catalog.py`) and `LEGACY_GEOMETRY_SAMPLES` (`11` regression fixtures → `frontend/src/data/geometry-samples.json`).
- **Deterministic frontend pipeline:** `Scene3D` → `withSubEntities` → `buildPedagogicalConstructionPlan` (`scene3d-semantic-policy.ts`) → `veKhongGian` (`scene3d-view.tsx`) / `renderIllustrationMode` (`illustration-renderer.ts`).
- **Workspace 2D and 3D (C174 verified invariants):** The view switch preserves the active construction step and anchor. Both 3D and 2D use the same section boundary/fill progress, rescue active `CUTTING_PLANE` / `CONSTRUCT_CUTTING_OBJECT` geometry before retirement (`illustration-renderer.ts`), preserve face traces across closed section narration (`certifiedTraces`), scrub stripped measurement IDs from student `focus_ids` in `response_projection.py`, and frame base polygons before solid assembly.
- **Step-gated roles (C176 live every-step review, `15933b8bc`):** a measurement-only line is hidden only at steps that do not need it (`measurementOnlyLinesAt(scene, step)`, shared by `auxiliaryHiddenAt` and the 2D renderer), so an explicit "Dựng đường thẳng …" step shows its own line; a given edge reused as a `perpendicular_witness` keeps its structural colour before `min_step` (`isPerpendicularWitnessRoleGated`, shared by the role policy and both line/segment colour branches of `scene3d-view.tsx`); a sphere's own foundation great circle (`sphere_foundation_great_circle`) is never counted as a section circle, so the reference radius and its sphere point stay visible at the step that names them, and only a real section retires them.
- **Construction integrity (C177, Product `fe70aebe4`):** step text names only points already drawn (a centrally symmetric base foot is "giao điểm hai đường chéo …" only when both diagonals are drawn); the explanation button appears only for steps whose justification is geometric reasoning — incidence-axiom steps (line through two points, plane through three points, line∩plane, two coplanar lines, restating a given ratio, the lateral edges of a given solid) carry none, and `buildPedagogicalStepNarration` takes evidence only from the step's own events (the coarser timeline group can merge a neighbouring step). The studied-line cobalt applies only from the step where the role matters (`isStudiedSpatialLineOrSegment(scene, o, visibleAtStep)`). An intersection point found off the drawn cutting-plane triangle (exterior trace, `section.edge_intersection`) is tied to the plane by a coplanar guide; on a world-mapped scene (`isSceneWorldTransformed`) incidence uses the float test because the mapped coordinates are rounded. The base title keeps the given data (sides, angles, diagonals) and never presents a scaffold size as given. A projection foot on a plane that falls off every drawn face gets the same guide; a plane lying on a solid face is displayed as that face. A plane is named only by points that determine it (never three collinear points, e.g. "(ACO)" with O the midpoint of AC; Product `05a7b78fa`). An illustrative scene whose asked quantity has no unique number shows one stage notice, and the camera fit treats `#stage-notes` as a top obstacle (Product `4051226d0`). A goal readout folds onto the step that completes the given solid when no constructed step shows everything it reads (an oblique prism volume is served by the dynamic construction, not the static fallback).
- **UI modules:** `scene3d-semantic-policy.ts` (3-tier step copy `action`/`rationale`/`theorem`, step-gated angle arcs & colors), `scene3d-auxiliary.ts` (reversible lifecycle `hide_after_step`/`reappear_steps`/`active_goal_groups`, atomic label sync), `SimulationWorkspace.tsx` (`#playback-pa-capsule`, `#floating-toolbar-3d` compact status slot, `geo3d-recovery-center-wrap` viewer recovery fallback, Teacher `ConstructionStepEditor`).
