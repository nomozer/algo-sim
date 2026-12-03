# Advanced Geometric Construction Intelligence — Final Campaign Report

- **Campaign Status:** `SESSION2_ADVANCED_GEOMETRIC_CONSTRUCTION_INTELLIGENCE_REVIEW`
- **Frozen Corpus SHA-256:** `efe3e543939d3c422c0dce121dd3e9efb88dcc36da6ba962be2c0ffca783537e` (`total=380`: `agci_train=100`, `agci_dev=40`, held-out `agci_eval_*=240`)
- **Locked Invariants:** `DEFAULT_SEARCH_ENGINE=optimized`, `DEFAULT_MODEL2_POLICY_PROFILE=v5_shipped`, `operator_contract_hash_v2=be5d09cbf387319c`

## 1. Cycle 1: Symbolic Prerequisite Intelligence & Quality Verification

- **Prospective_75:** M0 `75/75` (`142p`), V5 `75/75` (`144p`), `optimized-prereq` `75/75` (`159p`)
- **S2_48 (`optimized-prereq`):** `34/34` positive, `14/14` negative refused
- **Targeted Fixes:** `MS_SH_F25_oblique_rect_prism_08` `GOAL_VERIFIED` (replay=`True`); `ms_final_eval_MG_F14_regular_hex_prism_001` `SEARCH_RESOURCE_LIMIT` -> `GOAL_VERIFIED`; `MSEVAL_H2_CONE_EL` preserved as `UNSUPPORTED_OPERATOR`
- **Verification K1–K6:** `K1_passed=True`, `K2=12/12`, `K4=185/185`, `K5=22/22`, `K6=12/12`

## 2. Cycle 2: Policy V4 (`151d`) & ID-Free (`88d`), F5 Invariance & O4/G8 Gate

- **F5 Audit (`18` decision states):** `pre_execution_leak_count=0`, `max_rename_abs_diff=0.0`, `max_scale_k3_abs_diff=0.0`, `max_permutation_abs_diff=0.0`
- **Offline `agci_dev` Ranking (`33` groups):** M0 list order `top1=0.4242`, `V4_full151_linear_pair` `top1=0.6364`, `V4_full151_mlp16_pair` `top1=0.8182` (`pair_acc=0.8696`)
- **O4/G8 Promotion Verdict:** **`NO_REPRODUCIBLE_LEARNING_GAIN`** (best candidate `V3_full141_linear_pair_prereq` `mean_exp=12.43` vs `M0_optimized_prereq=13.8` and `Frozen_DomainAware_93d_prereq=12.4`). No Policy V4 checkpoint promoted; product defaults unchanged.

## 3. Cycle 3: Single-Shot Held-Out `agci_eval_*` (`240` cases: `206` pos / `34` neg)

| Arm | Pos Solved | Neg Refused | False Served | Plans Total | Mean Exp | p95 ms | Replay Pass |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| `M0_optimized` | 190/206 | 34/34 | 0 | 330 | 18.51 | 351.641 | 190/190 |
| `M0_optimized_s2` | 190/206 | 34/34 | 0 | 330 | 18.51 | 276.398 | 190/190 |
| `M0_optimized_prereq` | 184/206 | 34/34 | 0 | 346 | 13.68 | 297.583 | 184/184 |
| `M0_optimized_s2_prereq` | 184/206 | 34/34 | 0 | 346 | 13.68 | 265.008 | 184/184 |
| `V5_optimized` | 190/206 | 34/34 | 0 | 330 | 19.72 | 396.834 | N/A |
| `MS_V1_optimized` | 190/206 | 34/34 | 0 | 330 | 14.49 | 247.355 | N/A |
| `MS_V1_prereq` | 190/206 | 34/34 | 0 | 352 | 16.85 | 291.976 | N/A |
| `DomainAware_93d_optimized` | 190/206 | 34/34 | 0 | 330 | 11.97 | 207.962 | N/A |
| `DomainAware_93d_prereq` | 188/206 | 34/34 | 0 | 358 | 15.24 | 323.951 | N/A |
| `Research_C2_V3_full141_linear_prereq_unpromoted` | 184/206 | 34/34 | 0 | 346 | 11.82 | 297.997 | 184/184 |
| `Research_C2_V4_full151_linear_prereq_unpromoted` | 184/206 | 34/34 | 0 | 346 | 11.61 | 300.056 | 184/184 |
| `Research_C2_V4_full151_mlp16_prereq_unpromoted` | 184/206 | 34/34 | 0 | 346 | 11.24 | 196.544 | N/A |

- **Fail-Closed Radical Guard (`EXACT_DOMAIN_EXCEEDED`):** `1` oversized-radical case(s) in `agci_eval_rare_domain` (AGCI_RARE_H3_02) routed cleanly to `UNSUPPORTED_OPERATOR / EXACT_DOMAIN_EXCEEDED` across all arms with `0` crashes and `0` false-served negatives.
- **Conservative Default Rationale:** `DEFAULT_SEARCH_ENGINE="optimized"` stays default (`190/206` positive vs `184/206` under bare `M0_optimized_prereq`, which hit multigoal resource limits), while `optimized-prereq` stays opt-in (achieving `190/206` with `352` plans under `MS_V1_prereq`).

## 4. Cycle 4: AGV, Full Regression Gates & Epistemic Scope

- `pytest_agci`: exit `0` (`8 passed in 7.07s`)
- `pytest_m2_qual`: exit `0` (`8 passed in 8.93s`)
- `pytest_cic_d1`: exit `0` (`86 passed in 9.20s`)
- `session2_construction_and_geometry_suites`: exit `0` (`1154 passed, 2 warnings in 216.30s (0:03:36)`)
- `curved_sphere_and_equivalence_suites`: exit `0` (`359 passed, 1 deselected in 5.42s`)
- `v2_integrity_pre_integration`: exit `0` (`17 passed, 1 deselected in 15.74s`)
- `non_freeze_and_publication_safety`: exit `0` (`50 passed, 2 warnings in 79.04s (0:01:19)`)
- `router_hybrid_and_cache`: exit `0` (`71 passed, 2 warnings in 29.21s`)
- `docs_information_architecture`: exit `0` (`64 passed in 45.86s`)
- `freeze_verify_historical`: exit `0` (`Lưu ý phạm vi: Verifies historical freeze snapshot integrity at its recorded Git commit only; does NOT assert that current HEAD/working tree matches the frozen candidate or inherits its benchmark measurements.`)
- `lock_cache_identity_verify`: exit `0` (`Khoá khớp · CACHE_VERSION 166 · môi trường e47b13a2da5acda4…`)
- **Deselected Pre-Existing Legacy Checks:** `v2_integrity_pre_integration` deselected Candidate 166 `test_cat14_freeze_evaluation_candidate_verify` (superseded by `freeze_evaluation_candidate.py --verify-historical` exiting `0`, while `test_cat16` executed & passed after Commit 4a); `curved_sphere_and_equivalence_suites` deselected pre-existing `test_04c_dieu_phoi_theo_kind_KHONG_rai_khap_cac_tang` (scans string literals on baseline `simulation/construction/operators.py`, untouched by AGCI).
- **Host Environment Receipt:** `host_cpu_pct=11`, `llama_server_count=0`, `docker_proc_count=0` -> `TARGET_LINUX_PROFILE_NOT_MEASURED`
- **Honest Boundaries:** `BEST_FOUND_UNDER_DEFINED_BUDGET` · `EXTERNAL_PEDAGOGICAL_VALIDATION=NOT_MEASURED` · `INDEPENDENT_H1_VALIDATION=NOT_MEASURED` · `PRODUCTION_DEPLOYMENT_VERIFIED=NO` · `NATURAL_LANGUAGE_CAPABILITY_PENDING` (offline probe `4/8`).
