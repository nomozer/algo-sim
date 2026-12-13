# Phase 13 Shared Contract & Cross-Session Integration Handoff (`SS1 -> SS2 / Integrated`)

> **Scope Rule:** Read-only handoff document. SS1 owns Vietnamese understanding, extraction, normalization, Source Gate, and `TypedFactNext/2` generation; SS1 does **not** edit `backend/app/simulation/**`, `adapter4_route.py`, `main.py` student projection, or sibling SS2 worktree.

## 1. Shared Interface Contracts (`C1`–`C5`)

| Contract | Producer -> Consumer | Effective Invariant | Open Boundary / Blocker |
| :--- | :--- | :--- | :--- |
| **`C1` Solid & Curved Declaration** | `SS1` -> `typed_fact_next_bridge.py` | Unnamed standalone curved solids (`hình trụ có bán kính r, chiều cao h`) hit `CONTRACT_C1_UNNAMED_CURVED_SOLIDS` unless named notation matches `CURVED_NAME_PATTERN` (`P12L-SLM-07`). Oblique prism sets `right=False` in `TypedFactNext/2`. | `CONTRACT_C1_UNNAMED_CURVED_SOLIDS`, `BLK-P13-REGISTRY-OBLIQUE-PRISM-MATCH` |
| **`C2` Derived Entities & Constraints** | `SS1` -> `registry.py` / `planner.py` | SS1 emits explicit derived points (`midpoint`, `orthogonal_projection`, etc.) and constrains `oblique_prism` so `right_prism` is never injected. | `registry.py` `_rang_buoc_cuc_bo_khop` lacks `oblique_prism` clause (`BLK-P13-REGISTRY-OBLIQUE-PRISM-MATCH`). |
| **`C3` Plane Section & Prime Notation** | `SS1` -> `adapter4_route.py` | Dynamic `r2` emits `sec1` + `sec:sec1` aligned IDs and normalized prime notation `'`. | `BLK-P12-ADAPTER4-PRIME-SECTION-LABEL` (`P12L-REC-02`: prime labels inside constrained section cause `PREVIEW_RESULT_INVALID`). |
| **`C4` Simulation-First Goal Handoff** | `SS1` -> `SS2 Bridge` (`bridge.py`) | SS1 separates `math_goals` vs `simulation_goals` (`highlight_geometry`, `construct_plane_section`, `construct_intersection_line`) and classifies missing-operand metrics cleanly (`J1_C5`). | `BLK-P12-SS2-MIDPOINT-MISSING-GOAL` (7 legacy + `highlight_geometry` cases yield `DC=MISSING_GOAL`). |
| **`C5` Student Answer Disclosure Gate** | `SS2` + `Integrated main.py` | Product UX forbids student HTTP answer disclosure (`HTTP_STUDENT_ANSWER_DISCLOSURE_RELEASE_BLOCKER` remains **OPEN**; confirmed live in Phase 13). | `HTTP_STUDENT_ANSWER_DISCLOSURE_RELEASE_BLOCKER` (student role still receives `route_d.answers = True`, `kq_*` objects, and unsegregated cache hits). |

## 2. Reproducible Blocker Register Evidence

1. **`BLK-P12-SS2-MIDPOINT-MISSING-GOAL`**: Replayed across immutable snapshots `fc9a4bf662`, `9a7c73c5e`, and annotated `96f940810` (`midpoint_7_plus_p12_m01` counts recorded in `SS2_COMPATIBILITY_REPLAY.json`).
2. **`BLK-P12-ADAPTER4-PRIME-SECTION-LABEL`**: Reproduces cleanly on `P12L-REC-02` (`LOCAL_DETERMINISTIC_HYBRID` -> `PREVIEW_RESULT_INVALID`) without SLM error.
3. **`BLK-P13-REGISTRY-OBLIQUE-PRISM-MATCH`**: Verified on `P12L-SLM-10` — SS1 emits valid `prism(right=False)` and SS2/Kernel returns `QUESTION_LOCAL_GIVEN_UNVERIFIED` because `_rang_buoc_cuc_bo_khop` in `registry.py` only inspects pyramid/right-prism/tetrahedron patterns.
4. **`HTTP_STUDENT_ANSWER_DISCLOSURE_RELEASE_BLOCKER`**: Verified via live FastAPI `TestClient` (`STUDENT_ANSWER_DISCLOSURE_AUDIT.json`); kept strictly **OPEN** until Integrated `main.py` merges `student-construction-bundle/1` + role-scoped cache projection.
