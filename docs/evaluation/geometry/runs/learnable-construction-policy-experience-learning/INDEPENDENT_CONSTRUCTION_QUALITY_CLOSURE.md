# Independent Construction Quality Closure (Session 2 — Commit `b1ccecd70`)

**Frozen Research Subject Commit:** `b1ccecd70110267b97b54c3dd386a2977572286b`  
**Tree Hash:** `c5d0292474d021f8407d02bda92cae4e8da59947`  
**Ownership Compliance:** All code modifications strictly within Session 2 ownership (`operators.py`, `graph.py`, `presentation_adapter.py`, `test_session2_learnable_policy_and_closure.py`). Zero overlap with WT3 or locked files (`integration.py`, `test_dynamic_construction_runtime.py`, `docs/CODE_INDEX.md`).

---

## 1. C1 — `op.common_perpendicular_skew_lines` 3-Step Decomposition

- **Composite Phases (`PresentationStep.explanation_evidence["composite_phase"]`):** `skew_check` -> `common_perp_feet` -> `common_perp_segment`.
- **Reused Foot Awareness:** On `skew_cube` (`AA'` vs `BD`), foot `foot1` coincides with existing cube vertex `A`, so Step 2 explicitly narrates `Xác định hai chân đường vuông góc chung: tái sử dụng điểm A ∈ AA' và dựng điểm P2 ∈ BD.` and omits already-created `A` from Step 2 `object_ids` while creating `P2_perp`. Step 3 constructs and verifies orthogonality of the common perpendicular segment/line.
- **L4 Verification & Scene3D Continuity:** Verified with `strict_node_replay=True` (`passed = True`), continuity checks empty (`[]`), and Plan 2 (`parallel planes` transfer) classified as `different_mathematical_method` relative to Plan 1 (`primary_verified_method`).

---

## 2. C2 — `op.project_line_to_plane` Verification & 2-Step Decomposition

- **Exact Orthogonality & Plane Verification (`operators.py`):** `_exec_project_line_to_plane` verifies both dropped anchor vectors (`p1 - p_src_1`, `p2 - p_src_2`) are metric-orthogonal to the target plane (`M.plane_covector(...).cross(pl.normal).is_zero()`), verifies both endpoints lie on the plane (`verify_point_on_plane`), enforces `sin_sq_line_plane(proj_ln, pl) == 0`, and preserves `DEGENERATE_PERPENDICULAR_LINE_PROJECTION` when a perpendicular line collapses to a point (`sin_sq_in == 1`).
- **2-Step Presentation Decomposition (`graph.py`):** `line_projection_anchors` -> `line_projection_construct` (`['line_projection_anchors', 'line_projection_construct']`). When a known point on the input line already lies in the target plane (e.g., `C ∈ (ABCD)` for line `SC`), Step 1 explicitly narrates retaining `C` as an anchor before dropping the remaining direction.
- **Note:** During `test_session2_learnable_policy_and_closure.py` validation, a missing `Fraction` name bug on line 1763 of `graph.py` inside `line_projection_anchors` (`E.Vec3(Fraction(0), ...)`) was caught and fixed to `E.Point3.of(0, 0, 0)`.

---

## 3. C3 — Graph-Derived Causal & Purpose Explanations

- Added graph-derived `_downstream_purpose_clause` and `_attach_purpose_clause` in `graph.py`, inspecting immediate consumer nodes in the verified `ConstructionProofGraph` DAG to append concise purpose clauses (e.g., intersection, distance/angle witness, circumsphere center, section trace) without repetitive boilerplate.
- Verified clean Vietnamese prose (zero machine IDs `ln_`/`pt_`/`pl_`, zero doubled nouns, clean `ax_circ` parenthetical clause handling) across `cs_rect`, `dihedral_perp`, `skew_cube`, and `sec_mnp`.

---

## 4. C4 — Semantic Alternative Method Naming & 4-Way Taxonomy

- **Eliminated `(phương án 3)` Fallback:** `_infer_plan_method_label` now inspects the full `ProofGraph` operator structure (distinguishing direct dihedral line-at-intersection vs auxiliary altitude-to-intersection, e.g., `dihedral_perp` labels: `['Góc phẳng nhị diện tại giao tuyến', 'Chứng minh vuông góc bằng hai đường cắt nhau', 'Hạ đường cao tới giao tuyến & dựng góc nhị diện']`).
- **4-Way Alternative Plan Taxonomy (`classify_alternative_plan_pair`):**
  1. `different_mathematical_method` (distinct mathematical theorem family, e.g. common perpendicular vs parallel-plane transfer on `skew_cube`)
  2. `alternative_operator_chain` (same theorem family, distinct intermediate operator sequence)
  3. `symmetric_construction_variant` (same operator chain / theorem choosing symmetric edge/vertex/face, e.g. `cs_rect` Plan 3 vs Plan 2: `['primary_verified_method', 'alternative_operator_chain', 'symmetric_construction_variant']`)
  4. `alternative_auxiliary_choice` (other distinct auxiliary element selection)

---

## 5. Phase D Dynamic Preservation & Backend Suite Verification

- **Phase D Perturbation Suite (`DYNAMIC_GENERATION_PRESERVATION.json`):** `8/8` controlled checks passed (`STATIC_TEMPLATE_REGRESSION = NONE`), proving behavior responds dynamically to goal changes, premise addition/removal, metric parameter changes, oblique Gram metrics, vertex relabeling (86-dim invariance), anchor reuse, and multi-plan exploration.
- **18 Session 2 Backend Pytest Suites:** `272 passed, 0 failed` (`ALLOW_LIVE_AI=0`, `AXO_MODEL2_ADVISOR_MODE=off`, including `10/10` in `test_session2_learnable_policy_and_closure.py` covering C1–C4, 8 Phase D checks, and all 11 K3 policy safety faults).
