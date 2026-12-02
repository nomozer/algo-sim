# DYNAMIC CONSTRUCTION INTELLIGENCE REPORT — Session 2

**Branch:** `feat/geometry-model2-development` (commits `92d17869f`, `3ce8c0770`, `48fe61f87`, `e3065835b`)  
**Policy on Static Templates:** Zero hardcoded case IDs, vertex labels, coordinates, or static solution templates in product code. Every solved case constructs a verified `ConstructionProofGraph` from composable primitives and passes strict L1–L4 replay.

---

## 1. Cycle 1 & Cycle 3 Deterministic Intelligence Closures

| Closure Item | Baseline Failure (`2864d1fb5`) | Root Mechanism Fixed (SS2 Owned) | Verified Outcome |
|---|---|---|---|
| **Provenance Alignment** (`ln_064`, `lfa_nf_10`) | `integration.py` passed raw prompt instead of normalized source to Adapter/4 & lacked source alignment check | `_verify_canonical_against_original_source` + `verified_canonical_source` passthrough in `integration.py` / `bridge.py` (`test_s8` accepts `"1.0"` or `"semantic-program/1"`) | Source Gate verifies cleanly (`QUOTE_NOT_IN_SOURCE` eliminated) |
| **Orthogonal Projections** (`ln_057..ln_064`) | `bridge.py` dropped derived premise points (`point_def`/`midpoint`/`intersect`/`centroid`) from `chart_premises`, leaving empty `frame.points` | `bridge.py` preserves premise geometry definitions in `chart_premises`; `state.build_initial_frame` keeps derived premise points in chart premise map while absent from `frame.points` so planner synthesizes them dynamically (`ln_057..064` = `8/8`) | `Bridged_D144_DC_and_LFA12` rose **`73/88 -> 82/88`** |
| **Multi-Step Prerequisites (`P75_34_proj_cuboid_foot`)** | `NO_PLAN_FOUND_WITHIN_BUDGET`: `op.project_point_to_plane` waited for unmaterialized 3-pt plane `[M', N, Q]` | Backward goal-directed candidate generator materializes missing prerequisite plane before orthogonal projection | **`GOAL_VERIFIED`** (L0–L4 passed) |
| **Multi-Goal Reuse (`P75_47_mg_rtri`)** | `SEARCH_RESOURCE_LIMIT` (`ops=600`, `exp=171`): unprioritized multi-goal interleaving wasted expansions | Goal-ordered subgoal prioritization & shared auxiliary reuse in `planner.py` | **`GOAL_VERIFIED`** across all arms (`M0`, `V5`, `V6`) |
| **Proof Closure Retention (`P75_23_int_mid_sq`)** | `UNVERIFIED_CONSTRUCTION`: `prune_to_goal_closure` stripped derived points defining an already-materialized face plane needed by L3 replay | `prune_to_goal_closure` retains derived vertices/points referenced by active materialized planes in closure | **`GOAL_VERIFIED`** with strict L3 replay |
| **L5 Explainability & Candidate Invariance** | `agv_baseline` `L5 = 21/26`; angle-line candidate symmetry sensitivity | Applied `presentation_l5_and_method_labels.patch` & `candidate_invariance_angle_lines.patch` | `agv_cycle4` **`L5 = 26/26`**, `140/140` + `16/16` metamorphic checks passed |

---

## 2. Dynamic Synthesis vs Static Templates Proof

1. **Structural Independence:** `DynamicConstructionPlanner` operates on arbitrary `InitialGeometryFrame` inputs (vertices, metric Gram matrix $G$, pending constructions, `GoalSpec` tuples) by matching goal witnesses backwards against `OPERATOR_SPECS` preconditions.
2. **Metamorphic & Label Invariance:**
   - `agv_cycle4` base metamorphic suite: **`140 / 140`** passed (`F1` vertex renaming, `F2` rational translation, `F3` scaling, `F4` non-orthogonal basis change, `F5` premise reordering).
   - Cycle 3 metamorphic suite: **`16 / 16`** passed across H1, H2, and H3.
   - `MODEL2_REPRESENTATION_ABLATION`: `F1` vertex renaming invariance on `candidate_features_v2_batch` = **`0.0` max abs diff across `12/12` test cases**.
3. **Counter-Test for Hardcoding (`property` + `mutation`):**
   - `222` randomized property cases across 9 solid families + `36` Cycle 3 property cases + `665/665` structured valid problems passed (`0` failures).
   - `22 / 22` seeded mutants across math, planning, and presentation layers were killed (`kill_score = 1.0`), confirming behavior depends causally on symbolic execution & verification rather than memorization.
4. **Multi-Plan Diversity (`agv_cycle4` & `138` cases):**
   - `agv_cycle4`: `6` alternative plan pairs classified honestly into `different_mathematical_method` (`2`), `alternative_operator_chain` (`1`), and `symmetric_construction_variant` (`3`), with `0` switch failures and exact answer invariance `1.0`.
   - `138` historical corpus: `60 / 60` multi-plan problems carry distinct Vietnamese `method_label` strings (`0` fallback `"phương án"` labels).
