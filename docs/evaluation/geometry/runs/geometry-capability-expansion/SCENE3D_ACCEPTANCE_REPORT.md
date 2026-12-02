# Scene3D Acceptance Report — Session 2

- **Run:** `geometry-capability-expansion`
- **Verification mode:** Offline Python backend (`ALLOW_LIVE_AI=0`) → compiled Scene3D bundles → Vitest + Three.js primitive geometry checks (`buildObject3D`, `updateCanonicalEdgeVisibility`) + TypeScript & Vite production build.
- **Note:** Automated headless Three.js/Vitest primitive checks; no separate Playwright/live-browser clickthrough study was run in this worktree (`AUTOMATED_VITEST_NOT_BROWSER_STUDY`, `PRODUCTION_DEPLOYMENT_VERIFIED = NO`).

---

## 1. Visual Capabilities Extended in `presentation_adapter.py`

- **`sphere3` → `curved_solid` (`curved_kind: "ball"`):**
  - Maps verified `SphereWitness(center, radius_sq, rim_point, vertex_count)` directly into the existing frontend `SceneObject` contract (`type: "curved_solid"`, `render: "curved_solid"`, `curved_kind: "ball"`, `curved_part: "ball"`, rational `anchor`, `rim_point`, exact rational `radius_sq`, `height_sq: "0"`, `occludes_edges: false`).
  - L4 `verify_full_proof_and_scene(..., strict_node_replay=True)` validates `SphereWitness` canonical key, replay equality, and cumulative construction continuity (`0` continuity issues).
- **Dynamic Sections (`section`) & Plane Intersections (`line3`):**
  - `op.plane_through_point_parallel_two_lines`, `op.plane_through_point_perp_line`, `op.polyhedron_plane_section`, and `op.intersect_planes` compile into ordered `formation.steps` with monotonic `visible_ids`, `created_ids`, `reused_ids`, and Vietnamese `learner_text`.
- **Multi-plan Switching:**
  - `compile_multiplan_scene3d_bundle(frame, dyn.plans)` passes `multiplan_validation.valid == True` on multi-plan solutions including diagonal parallel-plane distance (`(BDA')` vs `(B'D'C)`, `>= 2` plans), circumsphere lateral-edge bisectors on right prism (`>= 2` plans), and triangle circumcenter/orthocenter distance plans.

---

## 2. Frontend Test & Build Evidence

1. **Vitest run (`task-635`, exited `0`):**
   - Command: `npx vitest run src/simulations/domains/geometry/scene3d-session2-dynamic-expansion.test.tsx src/simulations/domains/geometry/scene3d-curved-transitions.test.ts src/code-index-sync.test.ts --reporter=verbose`
   - Result: **3 test files passed (3), 15 tests passed (15)**:
     - `scene3d-session2-dynamic-expansion.test.tsx`: `3/3` passed (`curved_solid` `ball` renders via `buildObject3D` + `updateCanonicalEdgeVisibility` with `anchor`, `radius_sq == "3"`; `section` polygon + `line3` intersection build via `buildObject3D`; diagonal parallel-plane `distance_planes` multi-plan switching `>= 2` plans with `a√3/3`; `hopLeScene3D == true`; `0` raw machine tokens matching `RAW_LEAK_RE`).
     - `scene3d-curved-transitions.test.ts`: `9/9` passed.
     - `code-index-sync.test.ts`: `3/3` passed (`docs/CODE_INDEX.md` synchronized cleanly).
2. **Production build (`task-635`, exited `0`):**
   - Command: `tsc -b && vite build`
   - Result: Clean TypeScript compilation and Vite bundle build (`133 modules transformed`, built in `4.68s`).
