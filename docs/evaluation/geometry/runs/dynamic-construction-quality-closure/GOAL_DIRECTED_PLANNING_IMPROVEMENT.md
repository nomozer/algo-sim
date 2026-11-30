# Goal-Directed Planning Improvement Report (`dynamic-construction-quality-closure`)

**Run ID:** `dynamic-construction-quality-closure`  
**Commits:** `c152e465b`, `13a9ec621`  
**Scope boundaries:** `DynamicConstructionPlanner` (`backend/app/simulation/construction/planner.py`), `ConstructionProofGraph` (`graph.py`). `Registry /33` (`registry.py`) and `registry/bridge` shared contracts unchanged.

---

## 1. Architectural Nature of the Planner

The Dynamic Construction Planner combines:
- **Deterministic Pending Construction Resolution (`B`):** Explicit premise constructions (midpoint, altitude foot, cutting plane) resolved at the search root before goal search.
- **Goal-Directed Candidate Generation & Best-First Search (`C + D`):** Goal-family candidate branches over immutable `PlannerSearchState` paired with dynamic relation/object reuse checks (`DERIVED_RELATION`) and L0–L4 exact kernel verification (`verifier.py`).

It is accurately characterized as a **Goal-Directed Neuro-Symbolic Forward Best-First Search over Certified Geometric Primitives**, neither static legacy role filling nor unconstrained general automated theorem proving.

---

## 2. Goal-Directed Search Fixes (`c152e465b` & `13a9ec621`)

1. **Eliminated label-prefix fragility in `_compute_heuristic` (`planner.py`):**
   - Previously, circumsphere heuristic scoring inspected hardcoded object ID prefixes (`bis_`, `I_`, `M_`), creating label-dependent search behavior.
   - Replaced ID-prefix checks with semantic witness/relation checks (`triangle_circumcenter_witness`, `perp_line_plane`, orthogonal bisector plane relations over `canonical_geom_key`), making `_compute_heuristic` invariant to vertex/object relabeling.
2. **Circumsphere perpendicular-bisector edge priority (`planner.py`):**
   - Ordered candidate lateral edges by certified bisector-midpoint availability and orthogonality compatibility, ensuring premise midpoints on lateral edges (such as `M` on `SD` in `EXP-B1`) are consumed directly by `op.plane_through_point_perp_line` instead of rebuilding another lateral bisector.
3. **Closed `AUD-D03` midpoint-projection goal chain:**
   - Distance-to-line planning now recognizes an already-constructed point on the target line as a valid projection foot candidate via `DERIVED_RELATION`, completing `114 / 115` positive cases across the 138-case corpus.
4. **Vertex-Renaming Search & Feature Invariance Verified:**
   - Across 5 structural probes renamed `{S->X, A->P, B->Q, C->R, D->T}`, both initial candidate `86`-dim feature multisets and planner expansion counts matched `5 / 5` identically (`max_abs_diff = 0.0`), reported in `MODEL2_DATASET_AND_FEATURE_AUDIT.json`.

---

## 3. Authoritative Inventory Summary

- **Operators in Dynamic Planner:** `29` (`OPERATOR_IDS`, contract hash `a6dd514b48a50638`)
- **Feature dimension:** `86` (`FEATURE_DIM`)
- **Goal kinds:** `20` enum values (`19` implemented solved goal kinds + `unsupported_goal`)
- **Registry `/33` functions:** `64` entries in `REGISTRY`, `14` direct mappings, `3` compatible primitives, `3` deductive theorem certificates, and **`9` deferred Registry proposals** documented in `COORDINATED_INTEGRATION_HANDOFF.md`.
- **Plan-generation breadth:** `58` multi-plan cases across the 138-case corpus produce alternative valid plans with `58 / 58` distinct Vietnamese `method_label` values.
