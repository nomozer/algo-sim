# Composite Operator Decomposition Report (`dynamic-construction-quality-closure`)

**Run ID:** `dynamic-construction-quality-closure`  
**Commits:** `13a9ec621`, `7f83e52ae`  
**Primary modules:** `backend/app/simulation/construction/graph.py` (`derive_section_constituents`), `backend/app/simulation/construction/presentation_adapter.py` (`compile_proof_graph_to_scene3d`)

---

## 1. Motivation & Root Bugs Resolved

Before this campaign, composite operators `op.polyhedron_plane_section` and `op.circumscribed_sphere_polyhedron` appeared in the `PresentationStepGraph` as single opaque steps (e.g., jumping straight from cutting plane to closed section polygon, or axis-plane meet straight to sphere mesh) without exposing intermediate vertices, edge intersections, face traces, or vertex-equidistance checks.

During initial implementation of `derive_section_constituents`, audit testing caught a structural bug: `solid_main.metadata["vertex_ids"]` was stored in alphabetical order (`['A', 'B', 'C', 'D', 'S']`), while `Polyhedron.vertices` ordering placed apex `S` at index `0`. Mapping face indices through sorted `vertex_ids` instead of exact coordinate matching caused pyramid edges to be mis-identified (e.g., mapping `S` to `A`).

---

## 2. Exact Constituent Derivation & Traceability Implemented

### 2.1 Polyhedral Cross-Section (`op.polyhedron_plane_section` — 3 Sequential Substeps)

1. **`edge_intersections` (`CONSTRUCT_SECTION_INTERSECTIONS`):**
   - Maps `Polyhedron.vertices` coordinates against graph `point3` objects via `canonical_point_key` (never sorted `vertex_ids` index order).
   - For each verified section polygon vertex: classifies whether it coincides with an existing vertex, lies on a polyhedron edge (`AB`, `SC`, etc., listing the host edge), or forms by intersecting a face plane.
   - Emits real Scene3D `point3` constituent objects (`reference == id`, verified in L4).
2. **`face_traces` (`CONSTRUCT_SECTION_TRACES`):**
   - Matches consecutive polygon vertex pairs to host polyhedron faces `(SAB)`, `(ABCD)`, `(SBC)`, etc., narrating the trace segments in each crossed face and emitting constituent `segment3` Scene3D objects.
3. **`polygon_close` (`CONSTRUCT_SECTION`):**
   - Closes the final verified section polygon, populates `SceneObject.steps` (`[edge_intersections..., polygon_close]`) and `SceneObject.vertex_sources`, and updates `validate_presentation_step_graph` to accept verified section constituent IDs.

### 2.2 Circumscribed Sphere (`op.circumscribed_sphere_polyhedron` — 2 Sequential Substeps)

1. **`equidistant_check` (`ESTABLISH_RELATION`):**
   - Explicitly cites the center `I` and states exact radius verification `IS = IA = IB = ... = R` across all solid vertices from the verified witness.
2. **`sphere_construct` (`CONSTRUCT_SPHERE`):**
   - Renders the verified circumscribed sphere mesh `(I; R)` in `Scene3D`.

---

## 3. Measured Status Across `182` Plans (`CONSTRUCTION_CORRECTNESS_CLOSURE.json`)

- **Undecomposed `op.polyhedron_plane_section` plans:** **`0`** (all verified section cases produce ordered `edge_intersections` -> `face_traces` -> `polygon_close` substeps; e.g., `(MNP)` section emits 4 section `steps` & 4 `vertex_sources`).
- **Undecomposed `op.circumscribed_sphere_polyhedron` plans:** **`0`** (all circumscribed sphere plans emit `equidistant_check` -> `sphere_construct`).
- **Other composite operators left as single presentation steps:** **`6 / 182` plans** (`composite_other_single_step` on `op.common_perpendicular_skew_lines` and `op.project_line_to_plane`), explicitly preserved as an open scope boundary rather than hidden.
- **L4 & Independent Oracle checks after decomposition:** **`182 / 182` plans passed** (`0` invalid constituent references, `100%` `{o["reference"]} == {o["id"]}`).
