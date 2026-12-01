# Verified Corrective Learning Lifecycle (Model 1 & Model 2)

- **Schema:** `axo-corrective-learning-lifecycle/1`
- **Campaign:** `LOCAL-NATIVE ARCHITECTURE FINALIZATION & LEARNED CONSTRUCTION POLICY ADOPTION`
- **Implementation:** `backend/scripts/verified_corrective_lifecycle.py` (strictly offline tooling; zero online self-training in `backend/app/`)
- **Tests:** `backend/tests/geometry/test_verified_corrective_learning_lifecycle.py`
- **Production Model Preservation:** Zero mutation of shipped `Qwen3-0.6B-AxoV9-Q4_K_M.gguf` (`73f1484b08b97ed2a1f44e32bcf6610210c7fda51567c4cd0a03d98dffc6cc35`) and `axo-construction-policy-v5.json` (`bd190eae346bbe7b3064447f5288822a0c9d4e7c43820bdbcaf4a2da3f479abb`). No Model 1 V10 or Model 2 V6 training was executed in this campaign.

---

## 1. End-to-End Offline Learning Pipeline (9 Stages)

```text
Local Inference
  -> Experience Collection (offline capture / diagnostic log)
  -> Failure Attribution (deterministic 7-class taxonomy per model)
  -> Mathematical Verification (Source Gate + Exact Kernel + L0-L4 invariants)
  -> Corrective Dataset Curation (deduplication + structural holdout leakage filter + PII gate)
  -> Offline Training (CPU-reproducible Python / LoRA training in isolated artifact store)
  -> Versioned Artifact Packaging (SHA-256 checksum + operator/feature schema pin)
  -> Independent Evaluation (regression holdout vs M0 / baseline + 0 wrong-served)
  -> Approved Activation (explicit Owner promotion decision; instant M0 / AxoV7 rollback)
```

Runtime traffic never modifies model weights online and raw user inputs are never promoted automatically into training corpora.

---

## 2. Model 1 (Semantic Understanding) Experience Contract (8 Fields, 7 Categories)

Enforced by `MODEL1_REQUIRED_FIELDS`, `build_model1_experience()`, and `validate_model1_experience()`:

1. `model_version`
2. `input_provenance` (`case_id`, `source_kind`, `problem_sha256`, optional structural fingerprint)
3. `predicted_structured_output`
4. `verified_corrected_output` (must be non-empty verified Typed Facts JSON when eligible)
5. `failure_category` — 7 explicit classes:
   - `ENTITY_EXTRACTION_FAILURE`
   - `RELATION_EXTRACTION_FAILURE`
   - `QUANTITY_BINDING_FAILURE`
   - `GOAL_IDENTIFICATION_FAILURE`
   - `UNHANDLED_VIETNAMESE_PHRASING`
   - `MODEL_HALLUCINATION`
   - `GROUNDED_CORRECTION`
6. `verification_status` (`SOURCE_GATE_AND_KERNEL_VERIFIED`, `UNVERIFIED_CANDIDATE`, `VERIFICATION_REJECTED`)
7. `dataset_eligibility` (`bool`, fail-closed `False` unless verified AND PII-clean)
8. `privacy_classification` (`SYNTHETIC_NO_PII`, `DEIDENTIFIED_AUTHORIZED`, `REJECTED_CONTAINS_PII`)

Deterministic regex guards (`contains_pii`) reject email addresses, phone patterns, and 12-digit national IDs so contaminated records cannot receive `dataset_eligibility=True`.

---

## 3. Model 2 (Construction Policy) Experience Contract (13 Fields, 7 Attributions)

Enforced by `MODEL2_REQUIRED_FIELDS`, `classify_model2_action_outcome()`, and `validate_model2_experience()`:

1. `current_geometry_state`
2. `goal` (`goal_kind` + operands)
3. `candidate_actions`
4. `feature_vectors` (`86`-dim `construction-policy-features/1`, finite check on all entries)
5. `policy_scores` (diagnostic only; strictly prohibited as mathematical verification truth)
6. `selected_action`
7. `state_transition`
8. `verification_result` (`l0_l4_passed`, `kernel_verified`, `failure_code`)
9. `search_outcome` (`GOAL_VERIFIED`, `BUDGET_EXHAUSTED`, `DEAD_END`, `NO_PLAN`)
10. `verified_alternative_trajectories`
11. `plan_cost`
12. `failure_attribution` — 7 explicit classes distinguishing valid unexplored/suboptimal actions from invalid operators:
    - `INVALID_ACTION` (ONLY when operator execution or L0–L4 verification deterministically rejects the step)
    - `VALID_BUT_UNHELPFUL` (L0–L4 valid transition that fails to reach a verified goal under search)
    - `VALID_BUT_HIGHER_COST` (belongs to a verified alternative plan with strictly higher cost)
    - `MISSING_OPERATOR`
    - `SEARCH_BUDGET_EXHAUSTION`
    - `POLICY_MISRANKING` (policy scored a worse/unhelpful action above a verified lower-cost action)
    - `INSUFFICIENT_EVIDENCE` (default for unexplored candidates; never conflated with `INVALID_ACTION`)
13. `policy_artifact_identity` (pinned `policy_id`, `schema_version`, `sha256`, active `operator_contract_hash` = `a6dd514b48a50638`)

---

## 4. Packaging, Leakage Protection & Isolated Retraining Verification

`package_corrective_dataset()` enforces:
- Contract validation + fail-closed filtering (`INELIGIBLE_OR_UNVERIFIED_OR_PII`, `INSUFFICIENT_EVIDENCE_EXCLUDED`, `CONTRACT_VALIDATION_FAILED`).
- Holdout structural leakage quarantine (`forbidden_fingerprints`, `forbidden_problem_hashes`).
- Deterministic canonical SHA-256 deduplication and frozen `.manifest.json` emission.

`run_isolated_model2_retraining_smoke()` executes in `tempfile.TemporaryDirectory()` reusing `construction_policy_pipeline.train_model` + `finalize_artifact` and `app.simulation.construction.policy.load_policy_artifact`:
- Isolated training (`12` epochs, `hidden=8`) converges loss `0.554492 -> 0.000701` (`candidate_sha256`: `ef7701c68122a10f287afebae4269091ead5bf0f64c2314bc420ebf01c116ffe`).
- Incompatible `69`-dim schema (both legacy `axo-construction-policy-v3_s1.json` and synthetic 69-dim fixture) fails closed with `INCOMPATIBLE_FEATURE_SCHEMA`.
- Rollback verification loads `axo-construction-policy-v5.json` (`bd190eae346bbe7b3064447f5288822a0c9d4e7c43820bdbcaf4a2da3f479abb`) cleanly, with `shipped_v5_unmutated = true` and `shipped_axov9_unmutated = true`.
- Verified suite: `backend/tests/geometry/test_verified_corrective_learning_lifecycle.py` + `backend/tests/test_cache_identity.py` -> **18 passed in 9.76s**.
