# Scientific Reproducibility Report & H-1 External Independent Validation Protocol

- **Document Role:** Deliverable `#18` (`SCIENTIFIC_REPRODUCIBILITY_REPORT.md`)
- **Campaign:** `LOCAL-NATIVE ARCHITECTURE FINALIZATION & LEARNED CONSTRUCTION POLICY ADOPTION`
- **External AI Dependency:** `0` Gemini runtime calls (`ALLOW_LIVE_AI = 0`, `GEMINI_API_CALLS = 0`)
- **External Independent Validation Status:** **`EXTERNAL_INDEPENDENT_VALIDATION = NOT_MEASURED`** (neither internal C26 nor offline Full T3 nor internal Prospective-75 is mislabeled as independent external teacher evaluation H-1)

---

## 1. Frozen Artifacts & Cryptographic Provenance

| Artifact | Role | SHA-256 / Contract | Mutable in This Campaign? |
|---|---|---|---|
| **Baseline Commit / Rollback Tag** | WT3 Candidate 164 start | `6da4aeb10` (`rollback-pre-165-6da4aeb10`) | Read-only baseline |
| **Model 1 (`Qwen3-0.6B-AxoV9-Q4_K_M.gguf`)** | Local Vietnamese NLU fallback | `73f1484b08b97ed2a1f44e32bcf6610210c7fda51567c4cd0a03d98dffc6cc35` | Immutable (`0` V10 retraining) |
| **Model 1 (`Qwen3-0.6B-AxoV7-Q4_K_M.gguf`)** | Rollback reference | `36e784d135627225e0b9c11b097c9a36222ee1e0e3f6f1d6116cc3060ac5e148` | Immutable |
| **Model 2 V5 (`axo-construction-policy-v5.json`)** | Learned construction policy | `bd190eae346bbe7b3064447f5288822a0c9d4e7c43820bdbcaf4a2da3f479abb` | Immutable (`0` V6 training) |
| **Model 2 Legacy (`axo-construction-policy-v3_s1.json`)** | Historical 69-dim fail-closed | `e3a7f42ae956595a908219610df177cb98fd0eb327842786c73da92b67b442fa` | Immutable |
| **Operator & Feature Contract** | `29` ops, `20` goals, `86` features | `operator_contract = a6dd514b48a50638` (`construction-policy-features/1`) | Preserved |
| **Prospective-75 Benchmark** | 15 categories x 5 (`0` V5/S2 overlap) | `f4dc28ac51e073c05bc999d91a17897882986331ddee321d377a92236732ad3c` | Locked before evaluation |
| **Prospective-28 Model 1 Supplement** | 20 pos + 8 neg | `2c25c2304aba9f0bd86d6a728174048c41314d77b5c430fab6fa252beffc7602` | Locked before evaluation |

---

## 2. Separated Benchmark Denominators (No Conflation Rule)

To prevent misleading aggregate percentages:
1. **Model 1 Semantic Extraction (`LOCAL_MODEL1_QUALITY_REPORT.json`):**
   - `D-144` (legacy regression): Tier 1 `77/100`, Tier 2 `98/100`, Tier 3 (`+AxoV9`) **`100/100`** positive (`ln_064`, `ln_082`, `ln_094`, `ln_099` closed), `44/44` negative safe refusals, `0` wrong-served.
   - `lfa_nf_12` (legacy residual): `12/12` positive.
   - `SLM_V9_UNSEEN_40_STRATIFIED` (re-drawn stratified 30+10 regression from `SLM_V9_UNSEEN_150`; historical `Unseen-40` raw prompts marked `NOT_RECOVERABLE`): `30/30` positive, `10/10` negative, `0` wrong-served.
   - `Prospective-28` (fresh internal prospective): `20/20` positive, `8/8` negative, `0` wrong-served.
2. **Model 2 V5 Construction Evaluation (`MODEL2_DEFAULT_ADOPTION_EVALUATION.json`):**
   - `Prospective-75`: `M0` `72/75` (`fp_exp_mean = 6.375`, `full_p95 = 200.458 ms`), `Arm B (V5 Full)` `73/75` (`14` wins / `58` ties / `0` losses on first-plan expansions, `sign_p = 0.000122`, `full_p95 = 274.828 ms`), `Arm C (Runtime-Adaptive V5)` **`72/75`** (`14` wins / `58` ties / `0` losses, `fp_exp_mean = 4.292` / `-32.7%`, `full_p95 = 208.532 ms`), `100%` answer-invariant, `0` `L0–L4` failures, `41/41` multi-plan preserved.
   - `S2_48`: `32/34` positive, `14/14` negative, `0` wrong-served, `14/14` multi-plan preserved.
   - `Bridged_D144_DC_and_LFA12`: `50/63` solved inside bridged construction scope (`13` refusals at deterministic source-quote bridge, `0` wrong-served).
3. **V5 Training & Holdout Evidence (`MODEL2_V5_EVIDENCE_AUDIT.json`, `424` problems):**
   - `dev` `107/108`, `frozen_internal_holdout` `111/120`, `structural_holdout` `176/196` -> `394/424` solved, `30` unsolved classified explicitly by root cause.

---

## 3. Deterministic Offline Reproduction Commands

All verification commands run with `ALLOW_LIVE_AI=0`, `GEMINI_API_KEY=""`, `0` network calls:
- **Phase D Model 1 Ablation:** `backend/scripts/run_phase_d_model1_ablation.py`
- **Phase E Model 2 V5 Audit:** `backend/scripts/audit_phase_e_model2_v5.py`
- **Phase F Prospective-75 Construction & Decision:** `backend/scripts/build_prospective_75_construction_benchmark.py` -> `backend/scripts/evaluate_phase_f_model2_adoption.py`
- **Phase G Goal Sensitivity & Scene3D Invariants:** `backend/scripts/evaluate_phase_g_goal_sensitivity_and_scene3d.py` + `pytest backend/tests/geometry/test_construction_goal_sensitivity_and_scene3d_quality.py`
- **Phase H Corrective Learning Lifecycle:** `backend/scripts/verified_corrective_lifecycle.py` + `pytest backend/tests/geometry/test_verified_corrective_learning_lifecycle.py`
- **Phase I Runtime & Classroom Concurrency:** `backend/scripts/evaluate_phase_i_runtime_and_concurrency.py`
- **Phase J Zero-CDN Browser Acceptance:** `cd frontend && node scripts/verify-offline-browser-acceptance.mjs`
- **Phase K Artifact Readiness & Fault Drills:** `backend/scripts/evaluate_phase_k_artifact_readiness.py`
- **Phase L Scientific Execution Traces (19 fields + IG):** `backend/scripts/generate_phase_l_scientific_traces.py`

---

## 4. H-1 External Independent Teacher Validation Protocol (§XLIV)

Status remains **`EXTERNAL_INDEPENDENT_VALIDATION = NOT_MEASURED`** until external human educators supply and evaluate an unseen corpus under this preregistered governance contract:

1. **Blind Corpus Collection:**
   - Problems authored or curated independently by high-school mathematics teachers (minimum `N >= 60` spanning all supported 3D polyhedral families + controlled unsolvable/out-of-scope traps).
   - Teachers have **zero access** to AXO training corpora (`datasets_v7`, `datasets_v9`, `train/dev/test/test2/test3/test4/v5_integrated`, `D-144`, `SLM_V9_UNSEEN_150`, `Prospective-75`) or prior model outputs prior to corpus lock.
   - SHA-256 of the locked H-1 manifest must be recorded before any AXO execution.
2. **Independent Ground-Truth & Scope Classification:**
   - Two independent human graders produce exact closed-form answers and categorize each item (`IN_SCOPE_SOLVABLE`, `MISSING_OR_AMBIGUOUS_PREMISE`, `CONTRADICTORY`, `OUT_OF_SCOPE_CURVED_OR_NON_3D`).
   - Any teacher disagreement is adjudicated before unmasking AXO predictions.
3. **Pedagogical Construction Step Evaluation Rubric (1–5 Scale per Verified Solution):**
   - *R1 Mathematical Correctness (Gate):* `100%` answer & geometric validity parity (any wrong-served result is an automatic Safety Failure).
   - *R2 Causal Pedagogical Ordering:* Every auxiliary point/line/plane appears cleanly after its prerequisites without circularity or orphan labels.
   - *R3 Goal Relevance & Conciseness:* Absence of distracting irrelevant auxiliary objects unrelated to Goal Witness closure.
   - *R4 Scene3D Visual Clarity:* Hidden/solid edges, labels, highlights, and forward/backward step transitions match the proof narrative.
   - *R5 Multi-Plan Alternative Utility:* Alternative construction strategies (e.g., direct perpendicular projection vs volume/area equivalence) represent genuinely distinct mathematical approaches.
4. **Strict Non-Training Quarantine:**
   - H-1 cases are **read-only blind evaluation fixtures**; they are permanently barred (`forbidden_problem_hashes`) from corrective datasets or Model 1 / Model 2 retraining.
