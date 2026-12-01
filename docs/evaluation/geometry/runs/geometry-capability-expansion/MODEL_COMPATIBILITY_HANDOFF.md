# Model 2 Compatibility & Training Trace Handoff — Session 2

- **Owner boundary respected:** Session 2 **did not modify** `backend/app/simulation/construction/policy_artifacts/axo-construction-policy-v3_s1.json`, `backend/scripts/construction_policy_pipeline.py`, or any Model 1 / llama.cpp runtime files.

---

## 1. Feature & Operator Contract Delta

Adding 6 operators, 6 goal kinds, 1 operator category (`sphere`), and 4 witness relations expanded Model 2's label-free candidate feature schema in `backend/app/simulation/construction/policy.py`:

| Property | Baseline (`492fb758c`) | Session 2 |
|---|---:|---:|
| `POLICY_FEATURE_SCHEMA` | `construction-policy-features/1` | `construction-policy-features/1` |
| `OPERATOR_IDS` | 23 | 29 |
| `OP_CATEGORIES` | 6 | 7 |
| `GOAL_KINDS` | 14 | 20 |
| `WITNESS_RELATIONS` | 10 | 14 |
| `FEATURE_DIM` | 70 | 86 |

---

## 2. Verification of Existing Artifact (`axo-construction-policy-v3_s1.json`)

Measured in `backend/tests/geometry/test_session2_model2_compatibility.py` (passed `2/2`):
1. **Immutability:** Byte-for-byte SHA-256 of `axo-construction-policy-v3_s1.json` matches baseline commit `492fb758ca2e041961bb477b2ca345353c657588`.
2. **Fail-Closed Validation:** `load_policy_artifact(...)` rejects the 70-feature `v3_s1` artifact against the 86-feature schema with `PolicyLoadError("INCOMPATIBLE_FEATURE_SCHEMA")` (never misaligns weights).
3. **Deterministic M0 Fallback:** Calling `plan_for_advisor_mode(planner, "trained_policy", ...)` with `AXO_MODEL2_POLICY_PATH` pinned to `v3_s1` sets `telemetry["model2_policy"]["loaded"] == False`, `load_failure == "INCOMPATIBLE_FEATURE_SCHEMA"`, executes M0 cleanly, and solves + verifies L0–L4 without crashing.
4. **Impact on Existing `v3_s1` Pinned Hook Tests (Expected Delta):**
   In `tests/geometry/test_dynamic_analyze_hook.py` (28 tests), 25 pass and the **3** tests that specifically assert the legacy shipped `v3_s1` artifact loads live (`test_shipped_model2_artifact_is_pinned_and_resolves_from_any_cwd`, `test_hook_runs_the_server_trained_policy_and_reports_its_calls[inline]`, `[process]`) fail as expected with `INCOMPATIBLE_FEATURE_SCHEMA` until `v3_s1` is retrained on the 86-dim schema during Session 1/2 merge integration.

---

## 3. Forward Compatibility & Experience Traces for Retraining

- `test_session2_synthetic_expanded_policy_and_experience_traces` verified that a valid 86-feature linear `PolicyArtifact` built for `operator_contract_hash()` loads cleanly, guides `DynamicConstructionPlanner(mode="v2")` across Slices 1–4 with `guide.calls >= 1`, `guide.failures == 0`, and collects valid `ExperienceLog` trajectories.
- Offline benchmark execution generated **73 verified solution traces** (and full expansion records) exported to:
  `docs/evaluation/geometry/runs/geometry-capability-expansion/verified_planning_traces.jsonl`.
- **Action for Model 2 Owner (Session 1 / Merge Owner):** Retrain `axo-construction-policy` via `backend/scripts/construction_policy_pipeline.py` (including Session 2 `ExperienceLog` problems + updated `FEATURE_DIM = 86` and `operator_contract_hash()`), then update the pinned artifact path/SHA-256 for Candidate 162+.
