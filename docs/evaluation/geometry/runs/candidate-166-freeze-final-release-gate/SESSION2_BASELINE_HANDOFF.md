# Session 2 Baseline & Geometry + Model 2 Handoff (Candidate 166 Frozen)

- **Generated (UTC):** `2026-12-01T17:50:22Z` (SS2 ownership aligned `2026-12-02`)
- **Status:** Prepared for merged `main` -> `.superpowers/worktrees/geometry-model2-development` (`feat/geometry-model2-development`, baseline `Adaptive V5`).
- **Frozen Candidate 166 Integration Commit:** `309657d2582f461ac9bc338ef44738702dd2bb8f` (`CACHE_VERSION = 166`, `integration/candidate-165-main`)
- **Existing Session 2 Release Worktree (Preserved until remote publication):** `.superpowers/worktrees/dynamic-construction-planner-model2` (`feat/geometry-capability-expansion` @ `e9edbd96949af6270c0b9c93b3bba7457c2ac1be`, `dirty=0`).
- **Workflow Rule:** Create `.superpowers/worktrees/geometry-model2-development` (`feat/geometry-model2-development`) from published `main` (or from Post-Merge Full T3 verified local `main` labeled `LOCAL_VERIFIED_NOT_PUBLISHED` if Vercel blocks push). Scope covers **Geometry & Model 2 Development** (`Adaptive V5`, Model 2 training & policy features, Geometry Operators, Registry, Exact Kernel, Dynamic Construction Planner, Auxiliary constructions, Multi-goal / Multi-plan quality, `Scene3D`, Search performance & resource efficiency). SS2 does **not** modify Model 1 weights (`AxoV9`) or inference runtime.

## 1. Source-Verified Runtime Geometry Inventory (`309657d25`)

- **Construction Operators (`OPERATOR_SPECS`):** **`29`**
- **Supported Goal Kinds (`SUPPORTED_GOAL_KINDS`):** **`20`**
- **Witness Relations (`WITNESS_RELATIONS`):** **`14`**
- **Model 2 Policy Features (`POLICY_FEATURE_NAMES`):** **`86`** (`Arm_C_Runtime_Adaptive_V5`: `first_plan_only=True`, `stall_expansions=24`, `share_operator_results=True`, fallback `M0` deterministic)
- **Contract Versions:** `typed-fact-next/2`, `geometry-fact-planner/26`, `geometry-functions/33`, `geometry-function-engine/24`, `hybrid-simulation-adapter/4`

## 2. Verified Candidate 166 Geometry Baseline (F6)

- **`Prospective-75` (`Arm_C_Runtime_Adaptive_V5` default):** `72/75` solved (`0` wrong-served, `72/72` invariance, `41/41` multiplan `140` plans, `fp_exp_mean = 4.292` vs M0 `6.375`, `263` policy calls).
- **`S2_48`:** `34/34` positive solved + `14/14` negative safe refusal (`0` wrong-served, `14/14` multiplan preserved `57` plans).
- **`Bridged_D144_DC_and_LFA12`:** `88/89` bridged (`1` skipped: `ln_099` `BRIDGE_CONDITIONAL_CLAUSE`), `73/88` solved (`15` unsolved), `0` wrong-served, `73/73` invariance, `25/25` multiplan (`108` plans).
- **`EXTERNAL_INDEPENDENT_VALIDATION`:** `NOT_MEASURED`.

## 3. Priority Geometry Engineering Backlog (10 Items)

1. **`P75_34_proj_cuboid_foot`:** Orthogonal projection foot precondition (`MISSING_PRECONDITION` in `Prospective_75/projection`).
2. **`D144_DC` `orthogonal_projections` (`0/8` solved, incl. `ln_057..ln_063`):** Generalize witness operators for orthogonal projection onto lines/planes without losing determinism.
3. **`P75_23_int_mid_sq`:** Intersection-midpoint construction verification (`UNVERIFIED_CONSTRUCTION` in `Prospective_75/intersection_line`).
4. **`P75_47_mg_rtri`:** Multi-goal search budget (`SWITCH_TO_M0_ON_STALL` at 24 calls -> `SEARCH_RESOURCE_LIMIT` in `Prospective_75/multi_goal`).
5. **`lfa_nf_04..09` (`natural_gemini_fallback`, `5/12` solved):** Extend verified dynamic construction planning to curved-geometry queries.
6. **`ln_064` & `lfa_nf_10`:** Quote-provenance and Source Gate alignment without relaxing source verification.
7. **`ln_099` (`BRIDGE_CONDITIONAL_CLAUSE`):** Conditional premise representation currently skipped by D144 DC bridge.
8. **Multi-plan policy coverage:** Expand beyond first-plan-only (`Arm_C` matches `M0` at `140/57/108` plans vs `Arm_B` `142/59/112`) while strictly preserving `100%` exact answer invariance.
9. **Standalone eval harness update (`evaluate_phase_f_model2_adoption.py`):** Update pre-C165 unset-env check (`line 156-178` / abort line `606`) to test `AXO_MODEL2_POLICY_PATH=''` given shipped default `bd190eae…`.
10. **Independent blind H-1 validation gate:** Execute independent held-out benchmark evaluation after baseline publication (`EXTERNAL_INDEPENDENT_VALIDATION = NOT_MEASURED`).
