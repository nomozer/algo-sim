# Frontend Design System & Scene3D Interaction

> Consolidated pointer for AlgoSim's UI design tokens, 3D visual language, pedagogical presentation policy, and responsive workspace rules.

## 1. Three Separated Design Layers

1. **Website UI Tokens:** [`../../DESIGN.md`](../../DESIGN.md), `frontend/src/styles/tokens.css`, `frontend/src/styles/global.css`. Controls light-mode Notion-inspired typography, navigation, modals, and responsive containers (`stage-3d` `@container` tiers).
2. **Scene3D Visual Language & Occlusion:** [`../architecture/SCENE3D_VISUAL_LANGUAGE.md`](../architecture/SCENE3D_VISUAL_LANGUAGE.md) & [`../../GEOMETRY_VISUAL_SPEC.md`](../../GEOMETRY_VISUAL_SPEC.md) — defines semantic edge colors, single-stroke priority, `SOLID_FACE` occlusion (`VISIBLE` solid vs `HIDDEN` dashed lines), and pedagogical camera framing.
3. **Domain UX & Pedagogy:** [`../DESIGN_BRIEF.md`](../DESIGN_BRIEF.md) — enforces Mode A (Simulation, hides final numeric answer) vs Mode B (Analysis), zero fake affordances, high-school Vietnamese terminology, and accessible dual-channel encoding.

## 2. Semantic Presentation & Toolbar Controls

- `frontend/src/simulations/domains/geometry/scene3d-semantic-policy.ts`: Synchronizes 3-tier non-repetitive step cards (`action`, `rationale`, `theorem`) without leaking internal IDs or computed answers.
- `frontend/src/simulations/domains/geometry/scene3d-auxiliary.ts`: Enforces reversible auxiliary lifecycle (`hide_after_step`, `reappear_steps`, `active_goal_groups`) and atomic plane label visibility.
- `frontend/src/components/SimulationWorkspace.tsx`: Owns responsive playback capsule (`#playback-pa-capsule`), collapsible floating 3D toolbar (`#floating-toolbar-3d` with stable compact `.tb-compact-status-slot` width across OS fonts), and Teacher `ConstructionStepEditor`.
