# SCENE3D_STEP_INTEGRATION_REPORT — Session 2 Frontend Integration

**Branch:** `feat/dynamic-construction-planner-model2`  
**Frontend Target Components:** `Scene3DExplorer.tsx`, `SimulationWorkspace.tsx` (`AxoWorkspaceV62`)  
**New Modules:**
- `frontend/src/simulations/domains/geometry/construction-plan-bundle.ts`
- `frontend/src/components/ConstructionPlanSwitcher.tsx`
- `frontend/src/simulations/domains/geometry/__fixtures__/multiplan-scene3d-fixtures.json` (exported directly from backend `app.simulation.construction` multi-plan compiler)
- `frontend/src/simulations/domains/geometry/dynamic-construction-scene3d.test.tsx`

---

## 1. Architectural Alignment & Preserved Contracts

1. **Both active entrypoints wired:** Rebased cleanly onto `/20` `SimulationWorkspace.tsx` (`AxoWorkspaceV62`, active route rendered by `App.tsx`) and `Scene3DExplorer.tsx` instead of applying the conflicting `/2` handoff patch (`frontend_scene3d_multiplan_switcher.patch`).
2. **Single `InteractionState` authority preserved:** `Scene3DExplorer.tsx` preserves `(src.match(/useState<InteractionState>/g) ?? []).length === 1` and `(src.match(/selected_id:/g) ?? []).length === 0`.
3. **Fail-closed plan filtering & invariants:** `extractValidAlternativePlans` validates every plan's `Scene3D`, `presentation_step_graph`, non-leakage of internal tokens (`VERIFIED`, `UNVERIFIED`, `node_id`, `schema_version`, `n_step_`, `n_goal_`, `op.`), and unique exact mathematical answer across switchable alternatives (`validatePlanSwitchInvariant`).
4. **Compact progressive switcher:** `ConstructionPlanSwitcher` renders **only** when `validPlans.length >= 2`, displays plan index (`Cách 1`, `Cách 2`, …), step count, and auxiliary count, and resets active step cleanly on plan switch while preserving all given core vertices/solid objects.
5. **Repo guard sync:** Added Session 2 entries to `docs/CODE_INDEX.md` (`code-index-sync.test.ts` green) and avoided unstyled CSS class tokens (`class-coverage.test.ts` green).

---

## 2. Observed Verification Results

| Check | Scope | Result |
|---|---|---|
| Full Vitest suite (`npx vitest run`) | All `190` test files (`2,306` tests), including Chromium WebGL toolbar & `dynamic-construction-scene3d.test.tsx` (`4` tests) | **PASS (`190 / 190` files, `2,306 / 2,306` tests)** |
| TypeScript & Vite build (`npm run build`) | `tsc -b && vite build` (`125` modules) | **PASS (exit `0`, built in `4.22s`)** |
| Real backend multi-plan fixture parity | `dist_point_plane` (`2` plans), `skew_lines` (`3` plans) via `hopLeScene3D`, `veKhongGian`, `withSubEntities`, monotonic `entitiesPresentAt` | **PASS** |
