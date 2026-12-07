# Final Master Report — Geometry Capability Expansion & Cross-Session Verified Learning (Session 2)

- **Campaign / Run ID:** `geometry-capability-expansion-cross-session-verified-learning`
- **Topic (VI):** *Phương pháp tự động sinh chuỗi bước dựng hình không gian 3D dựa trên lập kế hoạch hướng mục tiêu và kiến trúc Neuro-Symbolic.*
- **Topic (EN):** *Automatic Generation of 3D Geometric Construction Sequences Using Goal-Directed Neuro-Symbolic Planning.*
- **Branch:** `feat/geometry-model2-development` (Baseline `8a31f8b37`, Lock Commit `c99540921`, Subject Commit `d1a2a0e57`)
- **Stop State:** `SESSION2_GEOMETRY_CAPABILITY_EXPANSION_AND_CROSS_SESSION_VERIFIED_LEARNING_REVIEW`

---

## 1. Executive Verdict Summary

- **Tier 1 Mathematical Correctness Gates:** `PASS` (`wrong_served=0`, `invalid_witnesses=0`, `false_acceptances=0`, `unexplained_false_refusals=0`, uncached L0–L4 all-plan replay `100%`).
- **Tier 2 Simulation & Learning-Support Gates:** `PASS` (`student_facing_answer_leak_count=0`, `scalar_only_fake_aux_count=0`, `step_continuity_violations=0`, output-policy & negative-gate suites PASS).
- **Provenance & Honesty Gates:** `PASS` (`0` overlap across 9 axes, lock committed BEFORE blind eval, zero post-hoc tuning, `INDEPENDENT_H1_VALIDATION=NOT_MEASURED`, `EXTERNAL_PEDAGOGICAL_VALIDATION=NOT_MEASURED`, `PRODUCTION_DEPLOYMENT_VERIFIED=NO`, `TARGET_LINUX_PROFILE_NOT_MEASURED`).

---

## 2. Cycles 0–4 Consolidated Summary & 9-Layer Scientific Attribution

1. **SS1 Semantic Understanding (Read-Only `e3ff15d1a`):** Supplied 95 verified `TypedFactNext /2` payloads (`69` diagnostic-only, `14` evaluation-protected, `12` training-eligible; `0` overlap). Closed 17 missing SS2 DC attachments when consumed cleanly (`45/45` probes + `27/27` compat attached vs `28/45` + `11/27` baseline).
2. **Shared Exact Core & Source Gate:** Preserved unmodified `registry.kiem_nguon`, `Fraction`/`Radical`/Gram `Metric`, and `CACHE_VERSION=166`.
3. **SS2 Geometry & Derived Representation:** Added 2 research operators (`op.circumscribed_sphere_cone`, `op.derive_cone_subsolid_from_section`) and 10 Research V3 goals keeping V2 33-op contract hash `be5d09cbf387319c` intact; verified multi-solid identity (`verifier.node_cache_key` with `object_kind`), 3-regime cone circumsphere, and internal C1–C4 readiness (`research_contracts_c1_c5.py`).
4. **M0 Prerequisite & Symbolic Expansion:** Expanded M0 solely accounts for all new curved, section, derived-subsolid, residual-volume, and cone-sphere solutions (`72/72` SS1 probes+compat, `30/30` blind Cohort B).
5. **M0 Certified Early Rejection:** Depth-0 impossibility certification (extended to `curved_circumscribed_sphere_*` targets on cylinders/non-cones) reduces Holdout-150 negative mean expansions `21.500 -> 0.700` (`all_input 17.8333 -> 13.6733`, `-4.16` states).
6. **Model 2 Learned Weights (`Unified_V5_rel98_linear`):** Zero-silent-mapping V3 semantic-role adapters map all `35/35` ops and `40/40` goals without changing V1/V2/Rel98/V6 hashes. Further reduces Holdout-150 all-input mean `13.6733 -> 10.5333` (`-3.14` states, cluster perm `p=0.027986`), and transfers with `0` harmful failures across 72 SS1 probes/compat (`22.278` vs `27.000` M0) and 98 positive blind cases.
7. **Search Controller (`AdaptiveSelectorV2` + `optimized-s2-deep-prereq-certified`):** Routes per instance complexity (`c_first`, `bundle_mean_ms`) with zero regression; naive POR disabled (`False`) after empirical P75_63/P75_73 ablation loss.
8. **Action Equivalence & Method Classification:** Sound `_action_equivalence_key` pruning closes `P75_70_m0_regtri_vol` under the `600`-op cap (`309` ops, `3` all-verified plans, `2` distinct theorem families) and boosts Prospective-75 (`160 -> 162` plans, `4259 -> 3947` ops, `0` distinct_v2 losses).
9. **Verification Replay Cache:** Bounded `VerificationReplayCache` (2048 entries, `deepcopy` snapshot isolation, `object_kind`-aware key) saves `exact_verify_ms` (`667` hits on Holdout-150, `65` hits / `0` parity mismatches on Cycle 3 replay, `287` hits on Blind-122).

---

## 3. Single-Shot 122-Case Blind Evaluation Across Cohorts A–E

- **Locked Corpus SHA256:** `a161b73cb1bc27f424a589852320d7e4edd6142573bac221a9d95406ff39188a` (`98` positive + `24` negative/contract-boundary; `0` overlap across all 9 axes).
- **Overall Blind-122 Arm Comparison (`max_plans=3`):**
  - `1_M0_optimized`: `pos=92/98`, `neg=24/24`, `all_exp=8.6393`, `ops=1353`
  - `2_M0_deep_prereq`: `pos=98/98`, `neg=24/24`, `all_exp=11.0492`, `ops=1964`
  - `3_M0_deep_prereq_certified`: `pos=98/98`, `neg=24/24`, `all_exp=9.0984`, `ops=1604`
  - `4_M0_s2_deep_prereq_certified`: `pos=98/98`, `neg=24/24`, `all_exp=9.1639`, `ops=1626`
  - `5_Certified_plus_Frozen_MS_V1`: `pos=98/98`, `neg=24/24`, `all_exp=7.4672`, `ops=1083`
  - `6_Certified_plus_Frozen_Rel98`: `pos=98/98`, `neg=24/24`, `all_exp=7.7049`, `ops=1169`
  - `7_AdaptiveSelectorV2_Rel98_s2cert_ReplayCache`: `pos=98/98`, `neg=24/24`, `all_exp=7.7541`, `ops=1181`, `replay=159/159`, `leaks=0`
- **Cluster Permutation (`Arm 7 vs Arm 3`, `n_perm=10000`):** `all_p=0.0027`, `pos_p=0.0027`, `cohort_c_p=1.0`, `all_ratio_ci95={'ratio': 0.8523, 'ci95_low': 0.7726, 'ci95_high': 0.9408, 'n_clusters': 40}`.

| Cohort | Cases | Arm 7 Outcome | Arm 3 (`M0_cert`) Mean Exp | Arm 4 (`s2cert`) Mean Exp | Arm 6 (`Rel98`) Mean Exp | Arm 7 (`Cand`) Mean Exp | Leaks | All-Plan Replay |
|---|---:|---|---:|---:|---:|---:|---:|---:|
| `cohort_a_existing_regression` | 24 | 24/24 | 22.125 | 22.458 | 15.875 | 16.125 | 0 | 59/59 |
| `cohort_b_newly_supported_geometry` | 30 | 30/30 | 2.5 | 2.5 | 2.5 | 2.5 | 0 | 30/30 |
| `cohort_c_meaningful_new_domain_decisions` | 24 | 24/24 | 14.5 | 14.5 | 14.5 | 14.5 | 0 | 30/30 |
| `cohort_d_method_discovery_opportunities` | 20 | 20/20 | 7.2 | 7.2 | 6.2 | 6.2 | 0 | 40/40 |
| `cohort_e_negative_and_contract_boundaries` | 24 | 24/24 refused | 0.5 | 0.5 | 0.5 | 0.5 | 0 | 0/0 |

---

## 4. Full Development Geometry Regression Sweep & Historical Freeze Verification

- **Full Development Geometry Pytest Sweep (`backend/tests/geometry` under standard `pytest.ini`, deselecting ONLY the 11 verified Candidate 166 historical freeze nodes):**
  - `passed = 13938`, `failed = 0`, `skipped = 6`, `deselected = 14`, `xfailed = 13`, `errors = 0`, `duration_s = 1609.45`, `exit_code = 0`.
- **Historical Freeze Verification (`run_historical_freeze_verification.py` at `309657d25`):** `11/11 PASS` (`all_passed=True`, `exit_code=0`, `EVALUATION_CANDIDATE.json` unmodified).
- **Cache Identity (`lock_cache_identity.py --verify`):** `PASS` (`CACHE_VERSION=166`, exit code `0`).
- **Docs & Output Policy & Negative Gate Suites:** `PASS` (76 tests, exit code `0`).

---

## 5. Runtime Qualification, Linux Probe & Remaining Blockers

- **5-Round Matched Win32 Qualification (Phase K, idle host `bg_cpu=4.21% <= 15%`):**
  - `historical_m4_certified_rel98_mp1`: `mean_ratio=0.9825, ci95=[0.9381, 1.0310] -> qualified_le_1_05=True`.
  - `new_candidate_s2cert_rel98_mp1`: `mean_ratio=0.9771, ci95=[0.9308, 1.0282] -> qualified_le_1_05=True`.
  - `new_candidate_s2cert_rel98_mp3_expanded`: `mean_ratio=0.9511, bundle_p95_ratio=0.6508, ci95=[0.7280, 1.2144] -> qualified_le_1_05=False` -> **`RUNTIME_NON_INFERIORITY_INCONCLUSIVE`**.
- **Linux 4c/4g Container Profile:** **`TARGET_LINUX_PROFILE_NOT_MEASURED`** (Docker Desktop daemon not running).
- **Remaining Blockers / Coordinated Integration:** Public C1–C5 shared schema extensions, `CONT_SA_DAY_PARENS_SOURCE_GATE` C5 sync, HTTP wire stripping of `route_d.answers` in `/api/analyze`, Linux 4c/4g measurement, external H-1 & external pedagogical validations, and Candidate 167 freeze upon Owner-scheduled SS1+SS2 integration.

*(Full evidence-backed answers to all 57 acceptance questions `q01`–`q57` live in [`FINAL_ADOPTION_AND_HANDOFF_DECISION.json`](FINAL_ADOPTION_AND_HANDOFF_DECISION.json), and all 14 live system execution traces live in [`EXECUTION_TRACES.json`](EXECUTION_TRACES.json).)*
