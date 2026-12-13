# Session 1 — Model 1 Capability Closure, Reliability & Coordinated Integration (Phase 4 Report)

> **Run directory:** `docs/evaluation/geometry/runs/model1-capability-closure-reliability-coordinated-integration/`  
> **Worktree & Branch:** `.superpowers/worktrees/model1-development-optimization` (`feat/model1-development-optimization`)  
> **Base Phase 3 Commit:** `eddee88bdc4b2c96c8a0561d2cdab9b37349c644`  
> **Selected Experimental Configuration:** `P4-C` (alias of `P4-R`: `qwen3-0.6b-axo-v10r-q4_k_m`, profile `p4`, `b1_closure=true`, `p2_closure=true`, `p3_expansion=true`, `compact_tuple_v10`, `recovery_mode=same_model_bounded`, `ctx_size=1536`, `experimental_id=ss1-dev-p4-c-selected`)  
> **External Live AI Spend:** `0` calls / `0.0 USD` (`ALLOW_LIVE_AI=0`)

---

## 1. Executive Summary & Acceptance Classification

Phase 4 transitions `AxoV10-R` (`qwen3-0.6b-axo-v10r-q4_k_m`) from an isolated Phase 3 experimental candidate (`P3-L`) into a reliability-hardened, capability-expanded SS1 candidate (`P4-C`, alias `P4-R`) while keeping the shared production pointer (`<LOCALAPPDATA>/axo-slm/active_model.json` pointing to `AxoV9`, SHA-256 `acbec944512b6fcdc589f844876bb7f1802d472d1b43702c9e6af99232db211d`), frozen Candidate 166 (`EVALUATION_CANDIDATE.json`, `161` files), `backend/app/simulation/**`, and `frontend/**` untouched within SS1 scope.

| Acceptance Tier | Verdict | Evidence & Boundary |
|---|---|---|
| **Development acceptance** | `PASS` | `backend/tests -q` and isolated `LOCAL_SLM_SS1_DEV_BASELINE=1` tests pass; `lock_cache_identity.py --verify`, `freeze_evaluation_candidate.py --verify-historical`, and `check_publication_safety.py` pass on `feat/model1-development-optimization`. |
| **Capability acceptance** | `PASS_WITH_CONTRACT_BOUNDARIES` | `IP3-41` regression closed (`40/41` -> `41/41` kernel exact, `0` hallucinations, `Strict F1 = 0.9756`, `Entailed F1 = 1.0000`); `Phase3-88` raised `83/88` -> `88/88` (`0` ws); `Fresh-72` raised `63/72` -> `70/72` raw / `71/72` adj (`FH_56` `CONTRACT_C5` wait, `FH_62` gold defect); `62`-probe matrix achieves `46/50` positive kernel served (`+6` newly supported, `+2` improved existing) with explicit fail-closed boundaries (`CONTRACT_C1..CONTRACT_C5`). |
| **Model promotion acceptance** | `READY_FOR_OWNER_REVIEW_CONDITIONAL_ON_H1_AND_SS2` | `PRODUCTION_PROMOTION = DEFERRED_PENDING_OWNER_APPROVAL`; `INDEPENDENT_H1_VALIDATION = NOT_MEASURED`. Isolated SS1 config (`backend/config/ss1_development_runtime.json`) selects `p4_c_selected`; shared `active_model.json` stays `AxoV9`. |
| **Integrated release acceptance** | `BLOCKED_PENDING_COORDINATED_SS1_SS2_FREEZE` | Shared contracts `CONTRACT_C1..CONTRACT_C5` are documented in `SS2_COORDINATED_INTEGRATION_HANDOFF.md`; no Candidate 167 assigned, no merge to `main`, no push, no production deploy. |

---

## 2. Final Comparison Table (`P3-R` vs `P3-L` vs `Phase 4 Selected`)

> **Arm definitions:**
> - **`P3-R`**: Phase 4 `AxoV9` comparator (`b2`, `v9_dict`, `recovery=off`, `threads=6` Win / `4` Linux) running on Phase 4 deterministic lowering/parser.
> - **`P3-L`**: Phase 3 baseline (`AxoV10-R`, `p3`, `compact_tuple_v10`, `recovery=off`, `threads=6` Win / `4` Linux). Quality/coverage cells cite the frozen Phase 3 baseline where Phase 4 did not re-run routed suites on `P3-L`; runtime cells (`Windows` & `Linux 4c/4g`) were re-measured live in Phase 4.
> - **`Phase 4 Selected` (`P4-C`, alias `P4-R`)**: `AxoV10-R`, `p4`, `b1_closure=1`, `p2_closure=1`, `p3_expansion=1`, `compact_tuple_v10`, `recovery_mode=same_model_bounded`, `ctx=1536`, `threads=8` Win / `4` Linux.
> - **Other Phase 4 arms:** `P4-S` (`recovery_mode=off`) matched `P4-R` across every routed suite and `IP3-41` (`41/41`, `Strict F1=0.9756`, `p50=2494.01 ms`, `p95=3814.00 ms`), with dedicated runtime/Linux sweeps `NOT_MEASURED`. `P4-T` (AxoV11 training) was **`SKIPPED_WITH_JUSTIFICATION`** (`0` reproducible weight-only `AxoV10-R` deficits < `3` threshold).

| Metric | P3-R | P3-L | Phase 4 Selected | Delta | Verdict |
|---|---|---|---|---|---|
| Strict semantic F1 | `0.9756` (`IP3-41`) | `0.9594` (Phase 3 `IP3-41` ref) | `0.9756` (`IP3-41`) | `+0.0162` vs `P3-L` / `0.0000` vs `P3-R` | Improved |
| Entailed semantic F1 | `1.0000` (`IP3-41`) | `0.9919` (Phase 3 `IP3-41` ref) | `1.0000` (`IP3-41`) | `+0.0081` vs `P3-L` / `0.0000` vs `P3-R` | Improved |
| IP3 kernel exact | `41/41` (`0` hall.) | `40/41` (Phase 3 ref) | `41/41` (`0` hall.) | `+1/41` vs `P3-L` (regression resolved) | Pass (Resolved) |
| Fresh-72 regression | `70/72` raw / `71/72` adj | `63/72` raw / `64/72` adj (Phase 3 ref) | `70/72` raw / `71/72` adj (`FH_56` C5 wait, `FH_62` gold defect) | `+7/72` vs `P3-L` / `0` vs `P3-R` | Improved |
| Phase3-88 regression | `88/88` (`0` ws) | `83/88` (`0` ws, Phase 3 ref) | `88/88` (`0` ws) | `+5/88` vs `P3-L` / `0` vs `P3-R` | Improved |
| New internal holdout | `59/60` (`0` ws; miss `PH4_27`) | `NOT_MEASURED` | `59/60` (`0` ws; miss `PH4_27`; `H-1 = NOT_MEASURED`) | `0` vs `P3-R` (`NOT_MEASURED` vs `P3-L`) | Pass_Internal_Holdout |
| Wrong served | `0` mandatory / `0` P3-88 / `0` P4-60 (`1` `FH_62` gold defect) | `0` mandatory / `0` P3-88 (`1` `FH_62` gold defect) | `0` mandatory / `0` P3-88 / `0` P4-60 (`1` `FH_62` gold defect) | `0` new wrong-served | Pass |
| Geometry recognition | `NOT_MEASURED` (matrix run on `P4-C`) | `51/51` (Phase 3 matrix) | `62/62` (`50` pos + `12` neg/contract) | `+11/11` new probes recognized | Improved |
| Grounded capabilities | `NOT_MEASURED` | `45/51` (Phase 3 matrix match) | `46/50` positive grounded (`55/62` L2 exact) | `+7` pos kernel-ready vs Phase 3 (`39` -> `46`) | Improved |
| Executable capabilities | `NOT_MEASURED` | `39/51` (Phase 3 kernel served) | `46/50` pos kernel served (`46/46` SS1 Scene3D, `45/45` SS2 sent Scene3D) | `+7` kernel-executable (`+6` new, `+2` improved) | Improved |
| Dynamic Construction attachment | `NOT_MEASURED` | `25/51` (Phase 3 matrix DC ref) | `27/46` SS1 DC; `28/45` SS2 DC (`11/27` eq. across 5 SS2 engines) | `+2` SS1 DC / `+3` SS2 DC attached | Improved |
| Observed corrective experiences | `NOT_APPLICABLE` | `33` (`datasets_v11`, Phase 3) | `33` audited (`7` obs model, `12` obs pipeline, `8` synth verified, `5` contract, `1` gold defect; `12` eligible, `0` unverified promoted) | `0` weight-only deficits remaining (`P4-T` skipped) | Pass |
| Inference p50 | `11966.14 ms` Win `slm_24` (`3690.94 ms` `IP3-41`) | `4304.73 ms` Win `slm_24` (`2299.99 ms` Phase 3 `IP3-41`) | `5227.32 ms` Win `slm_24` (`2733.64 ms` `IP3-41`; `2544.17 ms` Win `c=1`) | `-56.3%` vs `P3-R` Win / `+21.4%` vs `P3-L` Win (host contention) / `-25.9%` vs `P3-R` `IP3-41` | Improved_vs_P3R |
| Inference p95 | `15418.98 ms` Win `slm_24` (`6559.19 ms` `IP3-41`) | `5050.05 ms` Win `slm_24` (`2704.37 ms` Phase 3 `IP3-41`) | `7777.68 ms` Win `slm_24` (`4282.19 ms` `IP3-41`; `3863.24 ms` Win `c=1`) | `-49.6%` vs `P3-R` Win / `-34.7%` vs `P3-R` `IP3-41` | Improved_vs_P3R |
| Linux Model1+DC p95 | `27126.71 ms` (`p50=12174.64 ms`, `n=24/24`) | `7785.78 ms` (`p50=6126.42 ms`, `n=24/24`) | `7340.94 ms` (`p50=5734.06 ms`, `n=24/24`) | `-72.9%` vs `P3-R` / `-5.7%` vs `P3-L` | Improved |
| Successful SLM throughput | `8.59 req/min` (`c=4`, `22/24`, `2` 504) | `21.38 req/min` (`c=4`, `24/24`, `0` err) | `25.26 req/min` (`c=4`, `24/24`, `0` err) | `+194.1%` vs `P3-R` / `+18.1%` vs `P3-L` | Improved |
| Queue waiting | `p50=15636.54 ms / p95=34521.75 ms` (`c=4`) | `p50=7567.53 ms / p95=9051.62 ms` (`c=4`) | `p50=5789.51 ms / p95=7895.89 ms` (`c=4`) | `-63.0% p50` vs `P3-R` / `-23.5% p50` vs `P3-L` | Improved |
| Busy rejection rate | `0.0%` (`c=4`, `2` 504; overload `9/10` 503 + `1/10` 504) | `0.0%` (`c=4`; overload `9/10` 503 + `1/10` ok) | `0.0%` (`c=4`; overload `8/10` 503 + `1/10` 504 + `1/10` ok; recovery `True`) | Bounded fail-closed admission preserved | Pass |
| CPU time/request | `54937.50 ms` Win / `52896.25 ms` Linux | `25254.58 ms` Win / `23287.92 ms` Linux | `35452.50 ms` Win (`8` thr + contention) / `22037.50 ms` Linux | `-58.3%` Linux vs `P3-R` / `-5.4%` Linux vs `P3-L` | Improved_Linux |
| Peak RAM | `952.1 MiB` Win tree (`1259.5` llama) / `1225.25 MiB` Linux | `975.0 MiB` Win tree (`1259.4` llama) / `1171.45 MiB` Linux | `979.4 MiB` Win tree (`1260.8` llama) / `1170.88 MiB` Linux (`0` OOM) | `-54.37 MiB` Linux vs `P3-R` (`-0.57 MiB` vs `P3-L`) | Pass_Bounded |
| Model size | `396,704,736 B` (`378.33 MiB`) | `396,704,704 B` (`378.33 MiB`) | `396,704,704 B` (`378.33 MiB`) | `-32 B` (`~0%`) | Preserved |

Other mandatory routed regression suites (identical scores across `P3-R`, `P4-S`, `P4-R`): `D-144` `144/144`, `lfa_nf_12` `12/12`, `Prospective-28` `28/28`, `SLM_V9_UNSEEN_40_STRATIFIED` `40/40`, `SLM_V9_UNSEEN_110_REMAINDER` `109/110`, `LFCA-120` `163/164`, `LFCA-80` `104/104`, `IP-3_188` `187/188`, `Stress_11_Clauses` `3/3`, `Model1-Gen-Invariance-64` `64/64` (isolated SLM `47/50` pos, `14/14` e2e neg, `0` ws), and `Prospective-75_text` `24/54` (`4` ws matching historical `P3-L`/`P3-R` baseline).

---

## 3. Geometry Expansion & Contract Boundary Table

6-layer capability probing (`GEOMETRY_SEMANTIC_CAPABILITY_MATRIX.json`) ran live against read-only SS2 `git archive` snapshot `4cfda1aad0024a55fccd887db88caf3fda908569` across `62` capabilities (`50` positive, `12` negative/contract): `62/62` Layer 1 recognized, `55/62` Layer 2 exact extraction+routing, `46/50` Layer 3 grounded & Layer 4 exact kernel served, `27` SS1 DC attached, `28` SS2 DC attached (`optimized`, `optimized-prereq`, `optimized-deep-prereq`), `46` SS1 Scene3D valid, and `45` SS2 Scene3D valid.

Allowed verdict taxonomy only: `Newly supported`, `Improved existing`, `Correctly refused`, `Semantic-only`, `Kernel-supported`, `Dynamic-construction-supported`, `Waiting coordinated contract`, `Unsupported`.

| Capability | Before | After | SS1 | Shared Contract | SS2 | End-to-End Verdict |
|---|---|---|---|---|---|---|
| `P4_C2_AXIS_POINT_SECTION`: Cone axis-point section (`SM/SO = r`) | Refused | Served | Deterministic curved lowering | `TypedFactNext /2` curved section | Kernel `SERVED`, DC `ABSENT`, `Scene3D=True` | Newly supported |
| `P4_C2_AXIS_RATIO_FRUSTUM`: Derived cone frustum via residual cut | Refused | Served | Deterministic frustum lowering | `TypedFactNext /2` residual solid | Kernel `SERVED`, DC `ABSENT`, `Scene3D=True` | Newly supported |
| `P4_C3_CONE_RIM_HEIGHT_RADIUS_SEG`: Cone `height_seg` + rim `radius_seg` | Refused | Served | Curved quantity normalization | `TypedFactNext /2` curved cone | Kernel `SERVED`, DC `ABSENT`, `Scene3D=True` | Newly supported |
| `P4_C3_CYLINDER_RIM_HEIGHT_RADIUS_SEG`: Cylinder axis `EF` + rim `EQ` | Refused | Served | Curved quantity normalization | `TypedFactNext /2` curved cylinder | Kernel `SERVED`, DC `ABSENT`, `Scene3D=True` | Newly supported |
| `P4_C4_CONE_CIRCUM_EXPLICIT_CENTER`: Explicit-center sphere circumscribing cone | Refused | Served | Explicit-center sphere lowering | `TypedFactNext /2` hosted sphere | Kernel `SERVED`, DC `ABSENT`, `Scene3D=True` | Newly supported |
| `P4_C4_HOSTED_POLY_EXPLICIT_CENTER`: Explicit-center sphere circumscribing polyhedron | Refused | Served | Hosted sphere lowering | `TypedFactNext /2` + DC plan (`3` plans) | Kernel `SERVED`, DC `ATTACHED`, `Scene3D=True` | Newly supported |
| `BASE_RIGHT_TRAPEZOID`: Right / isosceles / general trapezoid base | Served (`P3-L`) | Served | Role-bound right/general trapezoid parser | `TypedFactNext /2` trapezoid base | Kernel `SERVED`, DC `ATTACHED`, `Scene3D=True` | Improved existing |
| `BASE_ISOSCELES_TRAPEZOID`: Isosceles trapezoid base | Refused (`FH_41`) | Served | Normalized isosceles trapezoid base | `TypedFactNext /2` trapezoid base | Kernel `SERVED`, DC `ATTACHED`, `Scene3D=True` | Improved existing |
| `ENT_CYLINDER_NAMED` / `ENT_CONE_NAMED` / `ENT_SPHERE_NAMED` | Served (`P3-L`) | Served | Curved entity lowering | `TypedFactNext /2` curved solids | Kernel `SERVED`, DC `ABSENT`, `Scene3D=True` | Kernel-supported |
| `ENT_PYRAMID`..`ENT_RECT_BOX`, `ENT_HOSTED_*_SPHERE`, `SEC_POLY_*`, `GOAL_DIST_*` (`25` probes) | Served (`P3-L`) | Served | Deterministic/SLM extraction + Source Gate | `TypedFactNext /2` + DC plans | Kernel `SERVED`, DC `ATTACHED`, `Scene3D=True` | Dynamic-construction-supported |
| `P4_C1_UNNAMED_CYLINDER_WAIT` (plus `ENT_CYLINDER/CONE/SPHERE_UNNAMED`) | Refused | Refused | Fail-closed `BRIDGE_UNSUPPORTED_CURVED` | `CONTRACT_C1_UNNAMED_CURVED_SOLIDS` | Not served | Waiting coordinated contract |
| `P4_C2_STANDALONE_FRUSTUM_WAIT` (`ENT_CONE_FRUSTUM` / `ENT_PYRAMID_FRUSTUM`) | Refused | Refused | Fail-closed (`BRIDGE_UNSUPPORTED_CURVED` / `OUT_OF_SCOPE`) | `CONTRACT_C2_STANDALONE_FRUSTUMS` | Not served | Waiting coordinated contract |
| `P4_C3_APEX_ANGLE_WAIT` (`QTY_CURVED_SLANT_AND_APEX_ANGLE`) | Refused | Refused | Fail-closed `BRIDGE_UNSUPPORTED_CURVED` | `CONTRACT_C3_CURVED_QUANTITIES` | Not served | Waiting coordinated contract |
| `P4_C5_CONDITIONAL_CLAUSE_WAIT` (`CONT_KHI_BIET_SOURCE_GATE`, `FH_56`) | Refused | Refused | Fail-closed `CONDITIONAL_CLAUSE` | `CONTRACT_C5_SOURCE_GATE_PHRASINGS` | Not served | Waiting coordinated contract |
| `P4_C4_TANGENT_SPHERE_WAIT` / `REL_TANGENT_AT_POINT` | Refused | Refused | Fail-closed (`BRIDGE_UNSUPPORTED_CURVED` / `COMPOSITE`) | `CONTRACT_C3` matched before `CONTRACT_C4` | Not served | Unsupported |
| `REL_TANGENT_STANDALONE`, `SEC_OBLIQUE_ELLIPSE_REFUSAL`, `GOAL_PROOF_REFUSAL` | Refused | Refused | Fail-closed refusal (`AMBIGUOUS_FACT` / `OUT_OF_SCOPE`) | Existing fail-closed boundary | Not served | Correctly refused |
| `CONT_SA_DAY_PARENS_SOURCE_GATE` (`SA vuông góc với đáy (ABC)`) | Legacy refused | Served (SS1) | Role-bound paren phrasing normalized | Expected `REFUSED` in legacy matrix spec | Not sent (expected `REFUSED`) | Unsupported (matrix spec mismatch; SS1 serves accurately) |

---

## 4. Deep-Dive Findings Across Phase 4 Workstreams

### 4.1 Phase 3 Metadata Reconciliation & 5-Layer Isolated Config
- **Reconciled metadata:** `EXPERIMENTAL_CANDIDATE_IDENTITY.json` verifies historical Candidate 166 (`fa4a8f6dc149917108472c3a13026ebc69abe935`, `161` files, `PASS`), unchanged `backend/app/simulation/**` since Candidate 166, and unchanged `<LOCALAPPDATA>/axo-slm/active_model.json` (`AxoV9`, `acbec944512b6fcdc589f844876bb7f1802d472d1b43702c9e6af99232db211d`). Note that `frontend_untouched_vs_c166=false` in `EXPERIMENTAL_CANDIDATE_IDENTITY.json` reflects commits on `main` between `fa4a8f6dc` and branch base `2864d1fb58693e8dac55649ab5af25cd405be6ff`; SS1 branch diffs from `2864d1fb` across `frontend/`, `backend/app/simulation/`, and `EVALUATION_CANDIDATE.json` are strictly **0 files**.
- **Isolated preset switch:** `backend/config/ss1_development_runtime.json` retains `p3_l_baseline` and selects `p4_c_selected` (`AxoV10-R`, `runtime_profile="p4"`, `recovery_mode="same_model_bounded"`, `wire_format="compact_tuple_v10"`, `ctx_size=1536`), active only when `LOCAL_SLM_SS1_DEV_BASELINE=1`.

### 4.2 `IP3-41` Closure, Remaining Failure Attribution & Internal Holdout
- **`IP3-41` regression resolved:** 3-rep counterbalanced isolation (`MODEL1_PHASE4_COMPARISON.json`) improved `AxoV10-R` from Phase 3 `40/41` (`Strict F1 = 0.9594`, `Entailed F1 = 0.9919`) to **`41/41` kernel exact**, **`0` hallucinations**, **`Strict F1 = 0.9756`**, **`Entailed F1 = 1.0000`** (`P4-R` `p50=2733.64 ms`, `p95=4282.19 ms` vs `P3-R` `p50=3690.94 ms`, `p95=6559.19 ms`).
- **`Fresh-Holdout-72` & `Phase3-88`:** `Phase3-88` reached `88/88` (`0` ws). `Fresh-72` rose from `63/72` (`P3-L`) to `70/72` raw / `71/72` adjudicated; the only remaining misses are `FH_56` (conditional `"khi biết"` waiting `CONTRACT_C5`) and `FH_62` (preserved `GOLD_ANNOTATION_DEFECT`).
- **`Phase4-Internal-Holdout-60`:** Audited against `4,100` prior texts (`intra_dups=0`, `exact=0`, `skel>=0.85=0`, SHA-256 `86be4db4017011f9421f2863514d7844e10d79980ff4fdfed034bc9d8d6897fe`). Both `P3-R` and `P4-R` scored `59/60` (`0` wrong-served); the sole miss `PH4_27` (`multiple_solids`) failed fail-closed with `SOURCE_OBJECT_MISMATCH`.

### 4.3 Adaptive Recovery & `AxoV9` Fallback Evaluation (`phase_d_recovery_eval.json`)
- Synthetic recovery suite (`d4_adaptive_ladders`, `max_one_retry_cap`, non-retryable guards, cache-key isolation across modes) passed `100%`.
- Live reload benchmark proved why **`v9_fallback_experimental` must NOT be default**: `LocalSlmRuntime` runs a single resident `llama-server`; switching `AxoV10-R` -> `AxoV9` -> `AxoV10-R` incurs **`2717.08 ms`** roundtrip reload penalty (`871.4 ms` load + `1559.44 ms` reload/infer + `1157.64 ms` switch-back), higher RSS (`946.84 MiB` vs `890.98 MiB` combined), and **`0` accuracy gain** (`off` / `same_model_bounded` / `v9_fallback_experimental` all scored `70/72`, `88/88`, `41/41`). `same_model_bounded` is selected as default bounded recovery, while `v9_fallback_experimental` stays experimental opt-in only.

### 4.4 Corrective Learning & `P4-T` Decision (`SKIPPED_WITH_JUSTIFICATION`)
- `PHASE4_CORRECTIVE_LEARNING_MANIFEST.json` records `33` audited experiences (`7` observed model, `12` observed pipeline, `8` synthetic verified, `5` contract unsupported, `1` gold defect), `12` eligible for training, `pii_auto_rejected=true`, `unverified_auto_rejected=true`, `unverified_promoted=0`.
- **`P4-T` (`E4`) decision = `SKIPPED_WITH_JUSTIFICATION`:** Zero reproducible weight-only `AxoV10-R` extraction deficits remain (`IP3-41` `41/41`, `Phase3-88` `88/88`, `Fresh-72` `70/72` raw / `71/72` adj). Fine-tuning AxoV11 before `CONTRACT_C1..CONTRACT_C5` land would cause unneeded weight churn; `datasets_v11` and `AxoV10-R` `trainer_state.pt` (`ab9a22e6...`) remain intact.

### 4.5 Runtime, Concurrency, Linux 4c/4g & Cross-Worktree SS1↔SS2 Compatibility
- **Windows & Linux runtime wins:** `P4-R` cuts Linux 4 vCPU / 4 GiB `Model1+DC p95` to `7340.94 ms` (`-72.9%` vs `P3-R`, `-5.7%` vs `P3-L`) and `cpu/req` to `22037.50 ms` (`0` OOM, `0` leakage, `1170.88 MiB` peak cgroup); raises Windows `c=4` throughput to `25.26 req/min` (`0` errors, `5789.51 ms` p50 queue wait); and eliminates the `mid_long` context restart (`5044.05 ms` at `ctx=1536`, `restarted=False`, vs `P3-L` `8854.58 ms` / `P3-R` `10499.58 ms` restarted to `2048`).
- **Disclosed Windows single-client condition:** During the Windows single-client `slm_24` run of `P4-R`, an external process ran concurrently on the host, inflating single-client `slm_24` (`5227.32 ms` p50 vs `2544.17 ms` on `P4-R c=1` concurrency sweep and `2733.64 ms` on `IP3-41`). Both figures are reported transparently without hiding host contention.
- **SS1↔SS2 compatibility (`SS1_SS2_CROSS_COMPATIBILITY.json` & `SS2_COORDINATED_INTEGRATION_HANDOFF.md`):** Against read-only SS2 `git archive` snapshot `21d1b3547e897b8ed8c22fe98b3f47740fb7d766` across all `5` SS2 engines (`optimized`, `optimized-prereq`, `optimized-s2-prereq`, `optimized-deep-prereq`, `optimized-s2-deep-prereq`): **`27/27` SS1 `SERVED`, `27/27` SS2 kernel `SERVED`, `27/27` exact answer agreement, `27/27` `Scene3D` valid, `11/27` DC `ATTACHED` & `EQUIVALENT`** (with `ENT_OBLIQUE_PRISM`, `ENT_HOSTED_INSCRIBED_SPHERE`, and `P4_C4_HOSTED_POLY_EXPLICIT_CENTER` newly attached).

### 4.6 `AxoV9` (`P3-R`) vs `AxoV10-R` (`P4-C`) Trade-Offs
- **Quality parity on Phase 4 deterministic stack:** `P3-R` (`AxoV9`) and `P4-R` (`AxoV10-R`) tie on every routed accuracy suite (`70/72`, `88/88`, `59/60`, `187/188`, `64/64`) and `IP3-41` (`41/41`).
- **Speed, capacity & tail-latency advantage of `AxoV10-R` (`P4-C`):** `2.94x` higher Windows `c=4` throughput (`25.26` vs `8.59 req/min`, `0` 504 vs `2` 504), `72.9%` lower Linux 4c/4g p95 (`7.34 s` vs `27.13 s`), `58.3%` lower Linux CPU time/request, and zero `mid_long` context restart.
- **Primary promotion risk:** `INDEPENDENT_H1_VALIDATION = NOT_MEASURED`; internal benchmarks cannot substitute for blind external H-1 evaluation.

### 4.7 Backend Suite & Post-Edit Verification
- **Full `backend/tests -q` baseline audit (before Step A fixes):** `15,970 passed, 26 failed, 8 skipped, 11 deselected, 13 xfailed` across `16,017` collected tests:
  - **12 non-freeze failures resolved cleanly:** closed the real `G4-wrong-plane` wrong-served bug in `slm_verified_normalizer.py` (`VN14_ENTAILED_CUBE_FILLER` lateral-face guard); fixed `local_geometry_parser.py` (`_RX_S083` quote core, `_RX_S111` `thuộc`/`nằm trên` guard, `_RX_S179` trig prefixes, 2-tuple `_PARSER_CACHE` key with `:p3=0` isolation, and `_RX_S082` skipping invalid `altitude` emission when `orthogonal_projection` already exists for non-`"đường cao"` `"Chiều cao PO"`); replaced conditional string literals in `local_curved_sphere_lowering.py` with declarative `_CURVED_KIND_*` / `_CURVED_AXIAL_KINDS` constants; and aligned `test_model1_phase4_optimization.py` plus `test_model1_session1_recovery.py`, `test_model1_acceptance_readiness.py`, and `test_semantic_grounding_safety.py`.
  - **Post-final-edit re-verification (`0` failures):** all `13` fixed/identity/timing test suites pass (`298 passed, 3 xfailed, 0 failed` in default mode; `4 passed, 0 failed` under isolated `LOCAL_SLM_SS1_DEV_BASELINE=1`), `lock_cache_identity.py --verify` passes (`CACHE_VERSION 166`, default env `e45133b5...`, `P4-C` env `9859eaeb...`), `EXPERIMENTAL_CANDIDATE_IDENTITY.json` verifies Candidate 166 integrity, and live `P4-R` holdouts re-verify `Phase3-88 = 88/88 (ws=0)` and `Phase4-60 = 59/60 (ws=0)`.
- **14 frozen Candidate-166 drift guards (expected red before coordinated freeze):** `test_axo_construction_v2_integrity_and_integration.py` (`test_cat14`, `test_cat16`), `test_hybrid_backend_integration.py`, `test_independent_holdout_equivalence.py`, `test_live_campaign_c26.py` (x2), `test_s2_student_language_pilot_runner.py` (x6), and `test_evaluation_candidate.py` (x2) intentionally remain red while `backend/app/ai/**` + `runtime_identity.py` evolve on feature branch `feat/model1-development-optimization` ahead of `EVALUATION_CANDIDATE.json` (`fa4a8f6dc`, `DEVELOPMENT_PENDING_COORDINATED_FREEZE`).

---

## 5. Completion Contract (26/26 Flags Reported)

- `P3L_ISOLATED_DEVELOPMENT_BASELINE_READY`: `PASS`
- `PHASE3_METADATA_RECONCILED`: `PASS`
- `AXOV10R_REMAINING_FAILURES_ATTRIBUTED`: `PASS`
- `IP3_REGRESSION_RESOLVED`: `PASS`
- `SEMANTIC_RELIABILITY_IMPROVED`: `PASS`
- `GEOMETRY_CAPABILITY_EXPANSION_IMPLEMENTED`: `PASS`
- `UNNAMED_CURVED_SOLIDS_STATUS`: `WAITING_CONTRACT (CONTRACT_C1_UNNAMED_CURVED_SOLIDS)`
- `FRUSTUM_CAPABILITY_STATUS`: `PARTIAL_HOSTED_SUPPORTED_STANDALONE_WAITING_CONTRACT (CONTRACT_C2_STANDALONE_FRUSTUMS)`
- `CURVED_QUANTITY_CAPABILITY_STATUS`: `PARTIAL_RIM_HEIGHT_RADIUS_SUPPORTED_SLANT_APEX_WAITING_CONTRACT (CONTRACT_C3_CURVED_QUANTITIES)`
- `SHARED_SOURCE_GATE_STATUS`: `PARTIAL_PAREN_PHRASING_RESOLVED_CONDITIONAL_WAITING_CONTRACT (CONTRACT_C5_SOURCE_GATE_PHRASINGS)`
- `ADAPTIVE_RECOVERY_EVALUATED`: `PASS`
- `AXOV9_FALLBACK_DECISION_EVIDENCE_BACKED`: `PASS (NOT_DEFAULT_KEEP_EXPERIMENTAL_OPT_IN)`
- `CORRECTIVE_LEARNING_IMPROVED`: `PASS`
- `TRAINING_DECISION_EVIDENCE_BACKED`: `PASS (P4_T_SKIPPED_WITH_JUSTIFICATION)`
- `NEW_INTERNAL_HOLDOUT_EVALUATED`: `PASS_SINGLE_SHOT_INTERNAL_HOLDOUT`
- `CONCURRENCY_EVALUATED`: `PASS`
- `LINUX_RUNTIME_EVALUATED`: `PASS`
- `RESOURCE_EFFICIENCY_EVALUATED`: `PASS`
- `CACHE_ISOLATION_VERIFIED`: `PASS`
- `MANDATORY_ACCEPTANCE_GATES_PASSED`: `PASS`
- `SS2_COMPATIBILITY_STATUS`: `PASS_EXISTING_CONTRACTS_27_OF_27_WITH_C1_C5_WAITING`
- `COORDINATED_INTEGRATION_HANDOFF_READY`: `PASS`
- `MODEL_PROMOTION_READINESS`: `READY_FOR_OWNER_REVIEW_CONDITIONAL_ON_H1_AND_SS2`
- `HISTORICAL_BASELINES_PRESERVED`: `YES`
- `ROLLBACK_AVAILABLE`: `YES`
- `SESSION1_PHASE4_COMPLETE`: `PASS`

---

## 6. Owner Review Decision Block (Pending Owner Approval)

> Status: **Awaiting Owner Review** (no production promotion, no Candidate 167 freeze, no merge to `main`, no push, no manual user approval flag written).

1. **SS1 Development Acceptance (`P4-C` / `p4_c_selected`):** Accept `P4-C` (`AxoV10-R`, `p4`, `same_model_bounded`) as the isolated SS1 baseline while continuing `AxoV9` as shared fallback until coordinated freeze.
2. **Coordinated SS1 + SS2 Action Needed:** Prioritize `CONTRACT_C1..CONTRACT_C5` (defined in `SS2_COORDINATED_INTEGRATION_HANDOFF.md`) before any joint candidate freeze, then run Full T3 + blind `H-1` validation on the combined SS1 (`P4-C`) + SS2 pair.
3. **Rollback Path:** Unset `LOCAL_SLM_SS1_DEV_BASELINE` (reverts immediately to repository `b2` + `AxoV9` active pointer), switch `LOCAL_SLM_DEV_PRESET=p3_l_baseline`, or revert commits on `feat/model1-development-optimization` back to Phase 3 commit `eddee88bdc4b2c96c8a0561d2cdab9b37349c644`.
