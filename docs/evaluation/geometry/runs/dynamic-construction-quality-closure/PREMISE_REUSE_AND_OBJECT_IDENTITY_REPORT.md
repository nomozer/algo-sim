# Premise Reuse and Object Identity Report (`dynamic-construction-quality-closure`)

**Run ID:** `dynamic-construction-quality-closure`  
**Worktree:** `D:\Documents\projects\algo-sim\.superpowers\worktrees\dynamic-construction-planner-model2` (`feat/geometry-capability-expansion`)  
**Commits covering this area:** `c152e465b`, `7f83e52ae`  
**Verification artifact:** `CONSTRUCTION_CORRECTNESS_CLOSURE.json` (`138` corpus cases, `182` plans, `2,236` steps)

---

## 1. Problems Diagnosed at Baseline (`115c057c`)

The read-only audit (`D:\tmp\axo-session2-step-quality-audit`) identified two root defects in premise reuse and object identity:

1. **`AUD-D03` false budget exhaustion (`NO_PLAN_FOUND_WITHIN_BUDGET / DUPLICATE_GEOMETRIC_CONSTRUCTION`):**
   - Problem: *"Cho hình chóp S.ABC có đáy ABC là tam giác đều cạnh 2a, SA vuông góc với đáy và SA = a√3. Gọi M là trung điểm của BC. Tính khoảng cách từ điểm S đến đường thẳng BC."*
   - Baseline failed `AUD-D03` because when premise `M` (midpoint of equilateral edge `BC`) was already constructed via `PendingConstruction`, projecting `S` onto `BC` tried to emit a new geometric foot at the same coordinates as `M` instead of reusing existing `M` and certifying orthogonality via `DERIVED_RELATION`, hitting duplicate-construction guards.
2. **`EXP-B1b` dihedral midpoint non-reuse (`DUPLICATE_OR_MISSING_PREMISE_REUSE`):**
   - Problem: *"... Gọi M là trung điểm của BC. Tính góc nhị diện [S, BC, A]."*
   - Dihedral construction either reconstructed an auxiliary midpoint or bypassed the given midpoint `M` instead of binding `M` directly as the dihedral vertex / projection foot.

---

## 2. Engineering Fixes Implemented

1. **Same-coordinate projection foot & segment reuse (`backend/app/simulation/construction/planner.py`, commit `c152e465b`):**
   - Extended point-on-line and point-on-plane projection branches to inspect existing certified `point3` objects matching the exact rational Gram projection coordinates (`canonical_point_key`).
   - When an existing point (e.g., premise midpoint `M`) already satisfies the projection witness equation, the planner promotes/reuses `M` via a `DERIVED_RELATION` (`op.project_point_to_line` / `op.project_point_to_plane`) and adds `seg_S_M` cleanly rather than emitting a duplicate `point3`.
2. **Dihedral premise midpoint reuse (`EXP-B1b`, commit `c152e465b`):**
   - Updated dihedral angle candidate generation (`angle_plane_plane`) to prioritize any existing `point3` already incident on the dihedral intersection edge `BC` whose orthogonality witness holds, binding `vertex="M"` in `op.construct_dihedral_linear_angle` and reusing `M` in `op.plane_through_three_points(A, S, M)`.
3. **Narration of reused projection foot (`backend/app/simulation/construction/graph.py`, commit `7f83e52ae`):**
   - Fixed `op.project_point_to_line` / `op.project_point_to_plane` narration when the foot `M` is reused and excluded from `node.output_objects`: resolves `point3` from `out_objs` or `node.object_refs`, else renders the created perpendicular segment symbol cleanly without concatenated prefixes such as `"SSM"`.

---

## 3. Empirical Before / After Results

| Probe / Metric | Before (`115c057c`) | After (`7f83e52ae`) | Source |
|---|---:|---:|---|
| `AUD-D03` Dynamic Planner | `NO_PLAN_FOUND_WITHIN_BUDGET` | `GOAL_VERIFIED` (`a√6`, 2 plans, Product Route `ATTACHED`) | `CONSTRUCTION_CORRECTNESS_CLOSURE.json` |
| Positive corpus solved (138 total) | `113 / 115` | `114 / 115` | `CONSTRUCTION_CORRECTNESS_CLOSURE.json` |
| Duplicate canonical geometry warnings (all verified plans) | `0 / 180` (solved subset) | `0 / 182` (expanded subset incl. `AUD-D03`) | `CONSTRUCTION_CORRECTNESS_CLOSURE.json` |
| Doubled projection prefix leaks (`"SSM"`, etc.) | Observed in `EXP-B1b` | `0 / 182` plans | `CONSTRUCTION_CORRECTNESS_CLOSURE.json` |
| Parseable Exp-B premise-reuse probes | `6 / 7` (`EXP-B1b` failed) | `7 / 7` (`EXP-B1b` & `EXP-B1` both `True`) | `CONSTRUCTION_CORRECTNESS_CLOSURE.json` |

### Remaining Scope Boundary

- **`EXP-B4_orthocenter_H_given` (`"Gọi H là trực tâm của tam giác ABC"`):** Returns `PARSE:LOCAL_PARSE_PARTIAL:UNPARSED_FACT_CANDIDATE` in `backend/app/ai/local_geometry_parser.py`, which is owned by Session 1 and unchanged in this campaign (identical to baseline `D:\tmp\axo-session2-step-quality-audit\DYNAMIC_ADAPTATION_EXPERIMENTS.json`).
- **`AUD-S05`:** Remains `PARSE_FAILED:LOCAL_PARSE_PARTIAL` in Session 1 parser (`114/115` solved overall).
