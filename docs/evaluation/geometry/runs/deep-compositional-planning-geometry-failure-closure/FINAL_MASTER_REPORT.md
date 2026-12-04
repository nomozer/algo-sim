# Deep Compositional Planning & Geometry Failure Closure — Final Master Report

- **Run ID:** `deep-compositional-planning-geometry-failure-closure`
- **Generated UTC:** `2026-12-04T02:33:45.116872+00:00`
- **Base Commit:** `461e1fd4c6d28f81fd63754694b5b602621a4450` (`feat/geometry-model2-development`)
- **Final Code Commit Before Freeze:** `208b67112b47b87946f44f9cea6044fb90bdc209`
- **Stop State:** `SESSION2_DEEP_COMPOSITIONAL_PLANNING_AND_GEOMETRY_FAILURE_CLOSURE_REVIEW`

## 1. Failure Root Causes Closed (`Cycle 1`)

| Failure / Gate | Root Cause | Fix & Verified Outcome |
| --- | --- | --- |
| `AGCI_RARE_H3_02` | `sqrt_rational` formed `p*q > 10^12` before factoring squares | `_extract_square_parts` factors `p, q` independently; `AGCI_RARE_H3_00..05` `6/6` |
| `AGCI_COMP_PROJL_00..05` | `angle_line_plane` exited early on empty `feet` before `line_plane_projection_witness` | Removed premature `not feet` guard, added `witness_object_ids` + `p1==p2` guard; `6/6` |
| `test_04c` (`test_curved_foundation.py`) | `operators.py` branched on `'cylinder'` / `'cone'` literals | Delegated to `curved.intersect_plane_curved_planar_section`; `62/62` with `0` deselections |
| `AGCI_DEEP_D9P_00..08` | OID collision (`H_J1`), prereq `deps_sat`, eager unused pending (`p6`) | OID disambiguation + `_add_node` dep check + `enable_lazy_pending_closure` w/ fail-closed verifier; `9/9` (`exp 146->27`) |
| `AGCI_MG_PR3_*` | `line_in_plane` missing in skew-line check; non-parallel plane check; over-broad `is_shared` | Added `line_in_plane` & `cross!=0` guards, refined `is_shared`; `32/32` (`+8` valid plans) |

## 2. Unbiased AGCI Reconciliation & Cycle 2 Multi-Goal / Model 2 Results

- **Cycle 0 AGCI Bias Reconciliation:** Legacy solved-only means omitted 6 failed `AGCI_MG_PR3` cases (`13.679` biased vs `23.617` all-attempt unbiased for pre-fix `optimized-prereq`; `18.505` biased vs `24.549` all-attempt for `optimized`). Post-Cycle-1: `AGCI_ALL_240` reaches `206/206` positive, `34/34` negative, `410/410` valid plans (`0` failed) under `optimized-deep-prereq` (`exp=13.102`, `p95=170.801ms`).
- **Cycle 2 Multi-Goal & Adaptive Selector:** `agci_eval_multigoal_holdout` `32/32`, `0` lost plans, `+8` gained plans (`AGCI_MG_HEX_*`); `Prospective_75` `75/75`; `S2_48` `34/34 pos, 14/14 neg`.
- **Cycle 2 Model 2 Learning:** NO_REPRODUCIBLE_LEARNING_GAIN (DomainAware_93d remains preferred on frozen checkpoints) (all 5 Cycle 2 re-trained V4 candidates failed `search_effort_reduction_met` on `agci_dev`: `11.85–11.95` vs `M0=12.25`, `Frozen_MS_V1=11.825`, `Frozen_DomainAware_93d=11.75`; F5 invariance passed with `0` pre-execution leaks).

## 3. Cycle 3 Quality, Diversity & Standalone 5-Round Timing

- **All-Plan Quality (`max_plans=1` and `3`):** `100%` valid L0–L4 + Scene3D + oracle replay (`0` failed plans across `AGCI_ALL_240`, `agci_dev`, `Prospective_75`, `S2_48`); `106` multi-plan cases with diverse alternative methods; `40/40` graph simplification & explainability.
- **5-Round Interleaved Runtime (`60` cases):** Host CPU observed up to `98.55%` (`CPU_CONTESTED`); median round ms (`mp3`): `M0_optimized=2016.52ms`, `M0_optimized_deep_prereq=2230.88ms`, `Frozen_DomainAware_93d_deep_prereq=1787.14ms`.

## 4. Cycle 4 Single-Shot Zero-Overlap Fresh Evaluation (`140` cases: `116` pos / `24` neg)

| Arm (`max_plans=3`) | Pos Solved | Neg Refused | Plans Valid / Returned | All-Attempt Mean Exp | First-Plan Mean Exp | All-Attempt p95 (ms) |
| --- | --- | --- | --- | --- | --- | --- |
| `M0_optimized` | `116/116` | `24/24` | `168/168 (fail 0)` | `26.922` | `10.655` | `652.635` |
| `M0_optimized_prereq` | `116/116` | `24/24` | `188/188 (fail 0)` | `15.345` | `10.802` | `161.416` |
| `M0_optimized_deep_prereq` | `116/116` | `24/24` | `200/200 (fail 0)` | `15.448` | `10.75` | `139.546` |
| `M0_adaptive_symbolic_selector` | `116/116` | `24/24` | `188/188 (fail 0)` | `15.009` | `11.733` | `140.292` |
| `Frozen_V5_optimized` | `116/116` | `24/24` | `156/156 (fail 0)` | `26.767` | `9.181` | `384.803` |
| `Frozen_MS_V1_deep_prereq` | `116/116` | `24/24` | `200/200 (fail 0)` | `13.422` | `7.543` | `191.559` |
| `Frozen_DomainAware_93d_deep_prereq` | `116/116` | `24/24` | `200/200 (fail 0)` | `13.078` | `9.086` | `86.073` |

## 5. Full Phase N AGV & Governance Invariants

- **All AGV Gates Passed:** `True` (failed: `[]`)
- **Invariants:** `DEFAULT_SEARCH_ENGINE=optimized`, `DEFAULT_MODEL2_POLICY_PROFILE=v5_shipped`, `operator_contract_hash_v2=be5d09cbf387319c`, `CACHE_VERSION=166`, `MAIN untouched (753745ebf)`.
- **Pytest Scope Note:** `pytest_curved_sphere_and_equivalence_zero_deselect` ran with **0 deselections**; `pytest_v2_integrity_excl_cat14_verify` ran with `-k "not test_cat14_freeze_evaluation_candidate_verify"` alongside `freeze_evaluation_candidate.py --verify-historical` (`exit_code=0`).
