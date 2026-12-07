# Structural Generalization & Confidence-Aware Construction Intelligence — Final Master Report

- **Run ID:** `structural-generalization-confidence-aware-construction-intelligence`
- **Generated UTC:** `2026-12-04T08:08:16.952015+00:00`
- **Campaign Base Commit:** `4cfda1aad0024a55fccd887db88caf3fda908569` (`feat/geometry-model2-development`)
- **Locked Holdout Freeze Commit:** `8b242abb6df2d0891780a22c2fd61c6237993f9d` (`sha256=251381715ae51731e9f062e2ef806ff2d0f779d29e7600126f4f3250c3a74a8d`)
- **Stop State:** `SESSION2_STRUCTURAL_GENERALIZATION_AND_CONFIDENCE_AWARE_CONSTRUCTION_INTELLIGENCE_REVIEW`

## 1. Final Verdicts (Section 21)

`AMOCL_EVIDENCE_RECONCILED`, `AMOCL_POST_HOC_SELECTION_IDENTIFIED`, `FROZEN_REL98_GAIN_INDEPENDENTLY_CONFIRMED`, `NO_REPRODUCIBLE_STRUCTURAL_LEARNING_GAIN`, `OBJECTIVE_CONDITIONING_GAIN_VERIFIED`, `COMPACT_RELATIONAL_REPRESENTATION_PREFERRED`, `CONFIDENCE_AWARE_GUIDANCE_NO_REPRODUCIBLE_GAIN`, `NO_REPRODUCIBLE_METHOD_DISCOVERY_GAIN`, `NEGATIVE_CASE_EFFICIENCY_GAIN_VERIFIED`, `ADAPTIVE_M0_SELECTION_GAIN_VERIFIED`, `VERIFIED_PROOF_REUSE_GAIN_VERIFIED`, `FULL_PLAN_REPLAY_VERIFIED`, `NO_ADDITIONAL_TRAINING_REQUIRED`, `RUNTIME_NON_INFERIORITY_INCONCLUSIVE`, `IDLE_HOST_RUNTIME_CONFIRMATION_PENDING`, `TARGET_LINUX_PROFILE_NOT_MEASURED`, `CURRENT_ADAPTIVE_V5_REMAINS_PREFERRED`, `SS2_RESEARCH_CAPABILITY_READY`, `SS2_INTEGRATION_HANDOFF_READY`

## 2. Cycle 0–3 Verified Foundations

- **AMOCL Evidence Reconciliation:** Identified post-hoc selection in AMOCL (`AMOCL_POST_HOC_SELECTION_IDENTIFIED`), reclassified AMOCL Fresh-146 as exploratory, fixed 64-bit Win32 memory instrumentation (`+16.008 MiB` on 16 MiB probe), and separated 9 timer boundaries.
- **Frozen Rel98 Confirmatory Evaluation (120 cases, 0 overlap):** `Frozen_Rel98_noguard` solved `96/96` pos, `24/24` neg, `0` losses, reducing `c_first_exp` from `12.427` to `7.75` (`adj_p=0.011994`) and `all_pos_exp` from `16.396` to `12.781` (`adj_p=0.028986`) -> `FROZEN_REL98_GAIN_INDEPENDENTLY_CONFIRMED`.
- **V6 Representation & Confidence (Cycle 1):** V6 `175d`/`107d` compact relational (`G8` + `G9`) passed with `0` leaks on `130` states, `0.0` invariance diffs, and `7/73` stage top-1 rank flips (`OBJECTIVE_CONDITIONING_GAIN_VERIFIED`). Confidence calibration (`brier=0.00113`, `ece=0.02683`) yielded `CONFIDENCE_AWARE_GUIDANCE_NO_REPRODUCIBLE_GAIN` because `Rel98_noguard` already had `0` losses.
- **Method Equivalence V2 & V6 Transfer (Cycle 2):** `canonical_method_signature_v2` eliminated v1 false-distinct rate (`0.9583 -> 0.0`, 32/32 exact match). Trained `Rel98_DataMatched_Control`, `SGCCI_V6_CompactRel107_Linear`, `MLP16`, and `Diversity_Linear`; pre-locked `SGCCI_V6_CompactRel107_Linear_novelty` (dev composite `14.6978`) prior to holdout creation.
- **Certified M0 Rejection, Hardened Cache & Host Window (Cycle 3):** Depth-0 certified impossibility cut negative expansions by `95.76%` / `95.53%` / `96.99%` with `0` false refusals across all positives and `Near_Boundary_Valid_13`. Hardened `VerificationReplayCache` scored `1870` L2 hits on AGCI-240 with `0` parity mismatches (`peak=105.281 MiB`). Host background CPU was `26.68%` (`RUNTIME_NON_INFERIORITY_INCONCLUSIVE` / `IDLE_HOST_RUNTIME_CONFIRMATION_PENDING`) and Docker daemon was stopped (`TARGET_LINUX_PROFILE_NOT_MEASURED`).

## 3. Cycle 4 Single-Shot Final Structural Holdout (`150` cases: `120` pos / `30` neg across `8` strata)

| Arm (`max_plans=3`) | Pos | Neg | Valid Plans | C_first Exp | C_cont Exp | All-Pos Exp | Neg Mean Exp | All-Input Exp | Bundle p95 (ms) | V2 Multi (Sum) | Lost |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| `M0_deep_prereq` | 120/120 | 30/30 | 236 (0 fail) | 12.583 | 5.779 | 16.917 | 21.5 | 17.833 | 196.151 | 68 (236) | 0 |
| `M0_optimized` | 120/120 | 30/30 | 210 (0 fail) | 10.558 | 10.078 | 15.008 | 2.7 | 12.547 | 158.723 | 51 (210) | 21 |
| `M0_deep_prereq_novelty` | 120/120 | 30/30 | 236 (0 fail) | 12.583 | 6.368 | 17.25 | 21.5 | 18.1 | 231.378 | 68 (236) | 0 |
| `M0_deep_prereq_certified` | 120/120 | 30/30 | 236 (0 fail) | 12.583 | 5.779 | 16.917 | 0.7 | 13.673 | 171.204 | 68 (236) | 0 |
| `M0_adaptive_selector_v2` | 120/120 | 30/30 | 236 (0 fail) | 12.583 | 5.779 | 16.917 | 0.7 | 13.673 | 208.288 | 68 (236) | 0 |
| `M4_v5_shipped_optimized` | 120/120 | 30/30 | 210 (0 fail) | 8.5 | 15.882 | 15.417 | 2.7 | 12.873 | 210.292 | 51 (210) | 21 |
| `Frozen_MS_V1` | 120/120 | 30/30 | 236 (0 fail) | 7.775 | 6.5 | 12.992 | 21.5 | 14.693 | 318.247 | 68 (236) | 0 |
| `Frozen_93d` | 120/120 | 30/30 | 236 (0 fail) | 8.55 | 8.221 | 14.483 | 21.5 | 15.887 | 303.553 | 68 (236) | 0 |
| `Frozen_Rel98_noguard` | 120/120 | 30/30 | 236 (0 fail) | 7.608 | 6.25 | 13.075 | 21.5 | 14.76 | 238.71 | 68 (236) | 0 |
| `Frozen_Rel98_noguard_novelty` | 120/120 | 30/30 | 236 (0 fail) | 7.55 | 6.221 | 13.0 | 21.5 | 14.7 | 217.416 | 68 (236) | 0 |
| `Rel98_DataMatched_Control` | 120/120 | 30/30 | 236 (0 fail) | 7.358 | 7.324 | 13.433 | 21.5 | 15.047 | 141.122 | 68 (236) | 0 |
| `SGCCI_V6_CompactRel107_Linear` | 120/120 | 30/30 | 236 (0 fail) | 7.7 | 7.118 | 13.658 | 21.5 | 15.227 | 125.537 | 68 (236) | 0 |
| `SGCCI_V6_CompactRel107_Linear_novelty` | 120/120 | 30/30 | 236 (0 fail) | 7.7 | 7.235 | 13.725 | 21.5 | 15.28 | 138.735 | 68 (236) | 0 |

- **Holm-Bonferroni Adjusted Cluster Sign-Flip p-values:** `v6_primary_vs_m0_first_plan=0.010493`, `v6_primary_vs_m0_total=0.13993`, `v6_primary_vs_rel98_ctrl=1.0`, `frozen_rel98_vs_m0_first_plan=0.010493`, `frozen_rel98_vs_m0_total=0.13993`.
- **Near-Boundary & Certified Negative Holdout Checks:** `final_near_boundary_valid_controls` solved `16/16` (`0` false refusals); `final_negative_structural_controls` `21.5 -> 0.7` expansions (`-96.74%`, `30/30` refused across all arms).
- **Executed Section-16 Traces:** `14/14` machine-verified traces recorded in `EXECUTION_TRACES.json`.

## 4. Seven-Component Scientific Attribution

- **1_geometry_engine_exact_kernel:** 100% oracle/L0-L4/Scene3D parity across all 150 holdout cases & historical regressions; R.MAX_RADICAND bounds preserved.
- **2_improved_m0:** select_adaptive_m0_engine_v2 & optimized-deep-prereq-certified cut negative expansions by 96.74% on Final Holdout (and 95.5%-97.0% prior) with 0 lost plans and 0 near-boundary false refusals.
- **3_structural_representation_v6:** V6 107d compact relational + G8/G9 achieves 0 leaks, 0.0 invariance diffs, 7 G9 stage flips, and agci_dev/multigoal wins in Cycle 2, without beating Rel98 overall on mixed Final Holdout (13.725 vs 13.075).
- **4_learned_weights_confirmatory:** Frozen_Rel98_noguard independently confirmed on locked 120-case confirmatory suite (fp -37.6% adj_p=0.011994, all_pos -22.0% adj_p=0.028986); on 150-case Final Holdout cuts all_pos from M0 16.917 to 13.075 (13.0 with novelty, alongside Frozen_MS_V1 12.992) with 0 losses and fp=7.608 (adj_p=0.010493).
- **5_confidence_controller:** ConfidenceSupportProfile + Platt calibration implemented & regression-tested; empirical AMOCL-146 shows CONFIDENCE_AWARE_GUIDANCE_NO_REPRODUCIBLE_GAIN because no-guard already has 0 losses.
- **6_method_novelty_heuristic:** canonical_method_signature_v2 + 4-class equivalence reaches 32/32 exact adjudication; deterministic enable_method_novelty_continuation preserves Stage-A while maintaining full multi-method discovery alongside Stage-B efficiency.
- **7_exact_verification_reuse:** Hardened bounded (2048) deep-copied VerificationReplayCache with provenance keys delivers 1870 L2 hits on AGCI-240 and 0 replay parity mismatches.

## 5. Full Phase M AGV, Regression Scope & Governance Invariants

- **AGV Suite Result:** `all_gates_passed=True` across the 14 pre-report suites + post-consolidate `pytest_docs_information_architecture_post_consolidate` (`15` authoritative gates in `AUTOMATED_GEOMETRY_AND_REGRESSION_VALIDATION.json`); `p75_70_contract=True` (`optimized-s2=3` plans, `optimized`/`optimized-prereq`/`optimized-deep-prereq`/`optimized-deep-prereq-certified`=`1` plan under 600-op cap, `selector_v2=optimized-prereq`, exact answers identical).
- **Runtime & Repository Invariants:** `DEFAULT_SEARCH_ENGINE=optimized`, `DEFAULT_MODEL2_POLICY_PROFILE=v5_shipped`, `operator_contract_hash_v2=be5d09cbf387319c`, `CACHE_VERSION=166`, `MAIN=753745ebfba4` (`untouched=True`), `SS1 non-interference ok=True` (`equal_to_c0=False`, `model1-development-optimization` independently fast-forward committed Phase 4 `e3ff15d1a3e0`), `forbidden_touched=[]`.
- **Scope & Unfiltered-Sweep Disclosure:** `pytest_curved_foundation_zero_deselect` and `pytest_curved_sphere_and_equivalence_zero_deselect` run with `0` deselections; `pytest_v2_integrity_excl_cat14_verify` runs `-k 'not test_cat14_freeze_evaluation_candidate_verify'` paired with `freeze_evaluation_candidate.py --verify-historical` and `lock_cache_identity.py --verify` (`CACHE_VERSION 166`, no Candidate 167). Unfiltered diagnostic sweep across `backend/tests/geometry/` recorded `13,866 passed, 13 failed, 6 skipped, 4 deselected, 13 xfailed` due solely to `EVALUATION_CANDIDATE.json == live HEAD` historical freeze-bound guards (16 SS2 files intentionally evolved past `fa4a8f6dc`) and pre-existing DCP Cycle 1 `test_radical_domain.py:332` (`sqrt_rational(F(300000000, 300017041))`).

## 6. Answers to All 55 Final Acceptance Questions (Section 20)

- **Q01:** Co: Cycle 4 AMOCL doi arm StageAware->Rel98 (fp 7.983 vs 7.758), cont Rel98->161d, va strongest frozen DCP_V4->93d sau khi thay Fresh-146 (`min(...)`); nen Fresh-146 PASS duoc phan loai lai la EXPLORATORY (`AMOCL_POST_HOC_SELECTION_IDENTIFIED`).
- **Q02:** Co — xac nhan doc lap tren `rel98_confirmatory_eval` (120 ca, 0 overlap): `Frozen_Rel98_noguard` dat pos=96/96, neg=24/24, `fp=7.75` vs `M0=12.427` (Holm `adj_p=0.011994`), `all_pos=12.781` vs `16.396` (`adj_p=0.028986`), 0 losses (`FROZEN_REL98_GAIN_INDEPENDENTLY_CONFIRMED`).
- **Q03:** Da sua: SGCCI tach 9 timer boundaries (discovered/verified/search/exact_verify/graph_compile/scene3d/serialization/complete_bundle/independent_replay) va denominator cho all-pos/all-input attempts thay vi solved-only.
- **Q04:** Co trong AMOCL: Cycle 4 AMOCL khong truyen `max_host_cpu_pct` vao gate, khien single-shot search-wall p95 bi gan nhan runtime trong khi host bg CPU len toi 77.96% (`RUNTIME_NON_INFERIORITY_INCONCLUSIVE`).
- **Q05:** Da hop le tren Windows 64-bit (`argtypes/restype` Win32 PSAPI: 16 MiB probe -> +16.008 MiB WS), AGCI-240 peak=105.281 MiB; host idle (<15%) & Linux 4c/4g container van chua dat (`IDLE_HOST_RUNTIME_CONFIRMATION_PENDING`, `TARGET_LINUX_PROFILE_NOT_MEASURED`).
- **Q06:** Rel98 thieu graph/dependency structure (G8: cycle/depth/unmet ratio/degree/cut-width) va objective-stage interactions (G9); ngoai ra 6 feature hang so trang thai trong Rel98 tu triet tieu trong pairwise delta.
- **Q07:** State-only constant (V5) chi cong hang so trong 1 state (triet tieu 100% trong delta s(a,b)); con G9 (`stage_b x feature`) lam thay doi thu hang top-1 thuc te o 7/73 states co >=2 candidates.
- **Q08:** Co ve mat ranking expressivity (`OBJECTIVE_CONDITIONING_GAIN_VERIFIED`: 7 top-1 flips) va dat gain tren agci_dev/multigoal trong Cycle 2, nhung khong tao full-search gain chung tren 150-ca Final Holdout (13.725 vs 13.075).
- **Q09:** Compact relational + deterministic G8/G9 dat 0 leaks va 0.0 invariance diffs tren 130 states, du bieu dien nhung chua vuot Frozen_Rel98 chung cuoc (13.725 vs 13.075).
- **Q10:** Chua co bang chung can GNN/Transformer luc nay: du V6 linear (107d) va MLP16 (dev composite 14.9475) khong bi han che do G8/G9 thieu, nghien cuu chung to lightweight representation da dat parity va 0 leaks; neu mo rong sau nay can giu invariance + fast latency.
- **Q11:** Khong: kiem toan F4/F5/F7 tren 130 states ghi nhan `pre_execution_leak_count=0`, max permutation/OID/trans/rot/scale/rename diff deu = `0.0`, fast-linear parity = `8.881784197001252e-16`.
- **Q12:** ID-free `Frozen_Rel98_noguard` giai `120/120` pos (`all_pos=13.075`, `fp=7.608`, `bundle_p95=238.71ms` vs `M0_deep` `16.917` / `fp=12.583`), dat `15.375` vs M0 `17.75` tren `final_section_sphere_dihedral` (ngang `Frozen_MS_V1` `15.375`), vuot `Frozen_MS_V1` tren `final_multiplan_distinct_method` (`7.333` vs `8.5`), va dat overall `all_pos` tuong duong (`Frozen_MS_V1=12.992`, `Frozen_Rel98_noguard_novelty=13.0`, `Frozen_Rel98_noguard=13.075`; `Frozen_MS_V1` co p95 search/bundle cao hon: `217.265/318.247ms` vs `148.346/238.71ms`).
- **Q13:** Tren `final_deep_compositional_aux`: M0_deep=7.0, Frozen_Rel98=7.0, V6_primary=7.0; tren `final_skew_parallel_transfer`: M0=24.0, V6_primary=14.0.
- **Q14:** Tren `final_multi_goal_shared_prereq`: M0_deep=29.15, Frozen_Rel98=20.85, V6_primary=19.9.
- **Q15:** V6 transfer co dieu kien: dat `all_pos` tot hon Rel98 o Cycle 2 `agci_dev` (11.525 vs 11.65) va `multigoal` (17.094 vs 17.406), nhung tren 150-ca holdout `V6_primary=13.725` vs `Rel98_ctrl=13.433` vs `Frozen_Rel98=13.075`.
- **Q16:** Final Holdout (120 pos): `SGCCI_V6_CompactRel107_Linear_novelty` invoked o `93/120` (77.5%), `Frozen_Rel98_noguard` invoked o `93/120` (77.5%), policy_calls=399/372.
- **Q17:** Trong 120 ca duong holdout, ca khong goi policy (`120 - invoked`, vi du <=1 candidate hoac domain skip) duoc `M0` giai 100%; dac biet `final_mixed_domain_gram_unseen` va toan bo 30 ca am nho M0 + exact verifier dam bao 0 lost plans.
- **Q18:** Tren `rel98_confirmatory_eval` (96 pos) va diagnostic `AMOCL-146` (120 pos): `Rel98_noguard` co `losses=0` o ca 2 tap! Tren 150-ca holdout: `Frozen_Rel98_noguard` co wtl=`{'wins': 38, 'ties': 82, 'losses': 0}`, `SGCCI_V6_CompactRel107_Linear_novelty` co wtl=`{'wins': 39, 'ties': 78, 'losses': 3}`.
- **Q19:** 5 tin hieu confidence khong leak: pair support density (op|goal), op support, goal support, logit score margin top1-top2, va out-of-distribution/novelty flag; luu trong `ConfidenceSupportProfile`.
- **Q20:** Co calibrated probability (Platt logistic fit tren 53 ca calibration khong cham holdout: `brier=0.00113`, `ece=0.02683`), nhung tat ca 53 ca deu roi vao bin `[0.9,1.0]` vi baseline da co ty le harm=0%.
- **Q21:** Khong giam them duoc harmful decisions tren `AMOCL-146` vi `Rel98_noguard` da co `0` losses, con `Rel98_conf_calibrated` abstain `98` lan khien `fp` tang tu `7.758` len `8.692` va `all_pos` tu `12.742` len `12.8` (`CONFIDENCE_AWARE_GUIDANCE_NO_REPRODUCIBLE_GAIN`).
- **Q22:** Selective mode (`Rel98_conf_calibrated`) giu `pos=120/120`, 0 losses, 0 lost plans, nhung lam mat 3 wins o Stage A (`wins: 50 -> 47`) tren `AMOCL-146` khi nguong abstain qua chat.
- **Q23:** Khong co frontier/fallback regression: khi fallback sang M0 (hoac confidence abstain), frontier khong bi re-key xoa lich su, giu `pos=120/120` va 0 plan loss.
- **Q24:** V2 (`canonical_method_signature_v2` + `classify_method_equivalence`) dat do chinh xac 32/32 (`v2_4class_accuracy=1.0`), xoa bo ty le nhan nham trung cua v1 tu `0.9583` ve `0.0`.
- **Q25:** Final Holdout distinct v2 method sums: `M0_deep_prereq=236` (68 multi), `M0_deep_prereq_novelty=236` (68), `Frozen_Rel98_noguard=236` (68), `SGCCI_V6_CompactRel107_Linear_novelty=236` (68).
- **Q26:** Distinct v2 methods den tu M0 search + deterministic novelty heuristic (`cases_multi=68`, `sum=236` dong deu o `M0_deep_prereq_novelty`, `Frozen_Rel98_noguard_novelty`, va `SGCCI_V6_CompactRel107_Linear_novelty`), trong khi ve Stage-B continuation effort `Frozen_Rel98_noguard_novelty` dat `c_cont=6.221 < M0_nov 6.368` con `V6_nov` la `c_cont=7.235 > M0_nov 6.368` va `M0_deep 5.779`.
- **Q27:** Zero per-case plan/method losses: `plans_lost_cases` = `0` cho `M0_adaptive_selector_v2`, `M0_deep_prereq_certified`, `Frozen_Rel98_noguard`, `Rel98_DataMatched_Control`, va `SGCCI_V6_CompactRel107_Linear_novelty`.
- **Q28:** Khong tao equivalent duplicates tinh vao diversity v2: F3 audit dat `v2_false_distinct_on_non_distinct=0`, va tat ca `v2_method_equivalence` counts tren holdout duoc phan loai ro rang.
- **Q29:** Tren Final Holdout: `SGCCI_V6_CompactRel107_Linear_novelty` (`c_cont=7.235`, `all_pos=13.725`) va `Frozen_Rel98_noguard` (`c_cont=6.25`, `all_pos=13.075`) doi chieu truc tiep voi `M0_deep_prereq` (`c_cont=5.779`, `all_pos=16.917`) va `Frozen_93d` (`c_cont=8.221`, `all_pos=14.483`).
- **Q30:** Deep mo rong trang thai len toi cap `max_expanded_states=250` vi thuc thi `pending_operations` da cho, lap luan goal prereq sau va duyet toan bo khong gian truoc khi ket luan infeasible tren ca am an.
- **Q31:** Co: `SEARCH_ENGINES['optimized-deep-prereq-certified']` (`enable_certified_early_rejection=True`) tach `given_only_pending` va chung minh Depth-0 algebraic impossibility (`_certify_depth0_algebraic_impossibility` tren invalid pending, degenerate goal, coplanar 0-vol, missing sphere, radical > MAX_RADICAND, parallel no-intersection).
- **Q32:** Giam 95.76% tren AMOCL-146 (`16.308->0.692`), 95.53% tren DCP-140 (`17.708->0.792`), 96.99% tren Confirmatory-120 (`22.125->0.667`), va 96.74% tren Final Holdout-150 (`21.5->0.7`).
- **Q33:** Khong: 0 false refusals tren toan bo valid positives & near-boundary (`Near_Boundary_Valid_13`: 13/13, Final Holdout `final_near_boundary_valid_controls`: 16/16, tong valid 0 false refusals).
- **Q34:** Co: `select_adaptive_m0_engine_v2` chon `optimized-deep-prereq-certified`, giu nguyen 100% solved (`120/120`) & plans (`236` vs M0_deep `236`), 0 lost plans, dong thoi giam negative expansions xuong `0.7`.
- **Q35:** Duoc bao toan theo tung contract: `final_multi_goal_shared_prereq` 20/20, `final_deep_compositional_aux` 18/18; tren `P75_70_m0_regtri_vol` tat ca 5 engine dat `GOAL_VERIFIED` voi cung exact answer (`optimized-s2=3` plans; `optimized`/`optimized-prereq`/`optimized-deep-prereq`/`optimized-deep-prereq-certified`=1` plan duoi budget `max_candidate_operators=600`, `selector_v2=optimized-prereq`, 0 regression).
- **Q36:** Khong bat buoc checkpoint moi cho default: `SGCCI_V6_CompactRel107_Linear_novelty` (all_pos=13.725, fp=7.7) khong vuot `Frozen_Rel98_noguard` (all_pos=13.075, fp=7.608) hay `Rel98_DataMatched_Control` (13.433) tren Final Holdout chung.
- **Q37:** V6 + G8/G9 dat gain o dev/multigoal trong Cycle 2 va ranking expressivity (7 G9 flips), nhung tren 150-ca Final Structural Holdout khong tao independent full-search gain vuot DataMatched Rel98 control (`13.725` vs `13.433`, adj_p=`1.0`).
- **Q38:** Khong: tren `AMOCL-146` Platt calibration dat Brier=0.00113 nhung khong vuot `Rel98_noguard` (da co 0 losses) hay rule don gian.
- **Q39:** Chua co closed-loop discovery gain vuot deterministic novelty heuristic: `V6_Diversity_Linear` khong vuot `V6_CompactRel107_Linear` tren dev composite (14.881 vs 14.7008) va `V6_primary` dat `distinct_v2=236` vs `M0_nov=236`.
- **Q40:** Khong co forgetting ve mat toan hoc va nang luc (0 lost cases/plans tren `agci_eval_rare_domain`, `ms_dev`, `dcp_fresh_140`, `final_near_boundary_valid_controls`), va `Rel98_DataMatched_Control`/`Frozen_Rel98` khong suy giam hieu nang.
- **Q41:** Final Holdout fp_exp: `M0_deep=12.583`, `M0_cert=12.583`, `Frozen_Rel98=7.608`, `Rel98_ctrl=7.358`, `V6_primary=7.7` (adj_p vs M0 = `0.010493`, Frozen_Rel98 vs M0 = `0.010493`).
- **Q42:** Final Holdout all_pos_exp: `M0_deep=16.917`, `Frozen_Rel98=13.075`, `Rel98_ctrl=13.433`, `V6_primary=13.725` (cont_exp: `5.779` -> `6.25` / `7.235`).
- **Q43:** Final Holdout all_input_mean_expanded (120 pos + 30 neg): `M0_deep=17.833`, `M0_cert=13.673`, `M0_selector_v2=13.673`, `Frozen_Rel98=14.76`, `V6_primary=15.28`.
- **Q44:** Co: `VerificationReplayCache` gioi han `max_entries=2048` (FIFO eviction), `copy.deepcopy` snapshot isolation, provenance `(MAX_RADICAND, strict_node_replay, ver_id)`, dat `1870` hits tren AGCI-240 voi `0` parity mismatches va peak WS `105.281` MiB.
- **Q45:** Final Holdout complete bundle mean/p95 ms: `M0_deep=65.645/196.151ms`, `M0_selector_v2=66.47/208.288ms`, `Frozen_Rel98=77.208/238.71ms`, `V6_primary=64.348/138.735ms`.
- **Q46:** Chua the ket luan IDLE runtime: Cycle 3 5-round interleaved host bg CPU = `26.68%` (> 15%), nen `RUNTIME_NON_INFERIORITY_INCONCLUSIVE` (`IDLE_HOST_RUNTIME_CONFIRMATION_PENDING`); tuy nhien chi so process-level search p95 (`M4=51.391ms`, `Frozen_Rel98=47.832ms`, `V6=65.931ms`) va CPU da duoc do day du.
- **Q47:** Chua do duoc (`TARGET_LINUX_PROFILE_NOT_MEASURED`): Docker Desktop daemon khong chay trong phien.
- **Q48:** V6 + controller chi tieu thu `355.17` ms policy time tren toan bo 150 ca holdout, nhung vi khong vuot duoc `Frozen_Rel98_noguard` nen khong can promote V6 lam default.
- **Q49:** M0 bo sung `optimized-deep-prereq-certified`, `select_adaptive_m0_engine_v2`, `_certify_depth0_algebraic_impossibility`, `_partition_given_only_deferred_pending`, `VerificationReplayCache` bounded/isolated hardening, va `enable_method_novelty_continuation` opt-in.
- **Q50:** Model 2 hoan thien V6 schema (`175d`/`107d`, G8+G9 zero leakage/0 invariance diff), `ConfidenceSupportProfile`, `canonical_method_signature_v2`, 4-class equivalence adjudication, va confirmatory eval doc lap cho Frozen_Rel98.
- **Q51:** Cac hypothesis khong duoc ung ho (bao toan negative result): (a) H3 calibrated confidence selective guidance vuot Rel98 no-guard (baseline da 0 losses); (b) H4 diversity counterfactual training tim nhieu distinct v2 methods hon deterministic novelty heuristic; (c) V6 107d + G8/G9 vuot toan dien Frozen_Rel98_noguard tren holdout da domain; (d) AMOCL Fresh-146 khong phai confirmatory selection khach quan.
- **Q52:** Gioi han con ton tai: host idle (<15% bg CPU) & Linux 4c/4g Docker runtime qualification; mixed/unseen-domain transfer van phu thuoc vao M0 fallback; diversity discovery chu yeu den tu deterministic search; `INDEPENDENT_H1_VALIDATION=NOT_MEASURED`, `EXTERNAL_PEDAGOGICAL_VALIDATION=NOT_MEASURED`, `PRODUCTION_DEPLOYMENT_VERIFIED=NO`.
- **Q53:** Runtime san pham giu nguyen `optimized` + `v5_shipped` (`CACHE_VERSION=166`, `be5d09cbf387319c`). Trong nhanh nghien cuu opt-in SS2: `Frozen_Rel98_noguard` (xac nhan confirmatory doc lap) ket hop `select_adaptive_m0_engine_v2` / `optimized-deep-prereq-certified` + bounded `VerificationReplayCache` la baseline on dinh nhat.
- **Q54:** Khong con dependency bat buoc vao SS1 cho phat trien/nghien cuu SS2 doc lap; chi khi Main Integration duoc Owner mo lai moi can lock chung voi SS1 (Registry / Typed Facts / Adapter / Cache).
- **Q55:** Huong hop ly tiep theo (chi khi Owner khoi tao): (1) do runtime tren may idle (<15% bg CPU) & Linux 4c/4g Docker profile; (2) kham pha tim kiem method-novelty voi action-level equivalence pruning ngay trong frontier; (3) chi tich hop SS1->Main khi Owner mo cua so tich hop.
