# Model 2 Adaptive Policy & V3-opt Architecture Contract (`model2-adaptive-policy-spec/1`)

- **Default Product Setting (Step 21 Selective Default Promotion & Reversible Rollback):** `AXO_MODEL2_ADVISOR_MODE = "trained_policy"` using `Arm_C_Runtime_Adaptive_V5` (`axo-construction-policy-v5.json`, SHA-256 `bd190eae346bbe7b3064447f5288822a0c9d4e7c43820bdbcaf4a2da3f479abb`, `first_plan_only=1`, `stall_expansions=24`, `share_operator_results=1`) inside deterministic `M0-optimized` (`SEARCH_ENGINES["optimized"]`, `resource_guard="structural"`, `reuse_operator_results=True`). Instant rollback to pure deterministic `M0` via `AXO_MODEL2_ADVISOR_MODE=off`.
- **Purity & Security Boundaries:**
  1. Model 2 never generates geometry, mutates exact coordinates, alters the Gram metric, touches the Exact Kernel (`app/simulation/geometry/`), or weakens `L0–L4` verification.
  2. Trained checkpoints (`construction-policy-artifact/1`) are frozen JSON files verified at load time against `weights_sha256`, `file_sha256` (`AXO_MODEL2_POLICY_SHA256`), `POLICY_FEATURE_SCHEMA = "construction-policy-features/1"`, and `operator_contract_hash()`.
  3. Any missing/corrupt/unverified artifact, timeout (`max_call_ms = 50.0`), non-finite output, or client escalation attempt fails closed to deterministic `M0-optimized` (`policy_guide=None` via `effective_advisor_mode`).

## 1. `V3-opt` Pure-Python Runtime Optimization

- **`candidate_features_batch(...)` (`backend/app/simulation/construction/policy.py`):** Precomputes state-level invariants once per expanded search state (`rel_kinds`, `WITNESS_RELATIONS` tail, `last_nid`, single-pass `lineage` operator counts, `depth`, `aux_count`, `pending_count`, `unmet_goals`, `goal_count`, `state_heuristic`, `log1p(len(cands))`) and uses O(1) index tables (`_OP_IDX`, `_CAT_IDX`, `_GK_IDX`) with per-state goal-operand memoization across siblings. Output vectors are bit-identical to `[candidate_features(...) for c in cands]`.
- **Pre-Scaled Normalization Folding (`ConstructionPolicy.__post_init__`):** Folds `1 / std` and `-mean / std` into linear `(w, b)` or MLP first-layer `(W1, b1)` weights at artifact load time, skipping `0.0` sparse feature entries during inference (`|fast - slow| < 1e-12`).

## 2. Adaptive `M0-first` Escalation Controller (`C*`)

- **Fields on `PolicyGuide` & `plan_for_advisor_mode`:**
  - `warmup_m0_expansions: int = 0` (`AXO_MODEL2_POLICY_WARMUP_EXPANSIONS`): expands the first `k` states (`k in {0, 2, 4, 8}`) in pure deterministic `M0` order (`cost + heuristic`), incurring **zero** feature-extraction or policy-scoring overhead on trivial problems solved within `<= k` expansions.
  - At expansion `k + 1` (only if still unsolved), child scoring engages seamlessly on the live frontier without restarting search (`first_plan_only` / `stall_expansions` / `plan_with_policy_fallback` preserve full completeness).
- **Policy + Value Auxiliary Head:** Optional `training_config.auxiliary_value_head` (`wv, bv`) jointly shapes the shared `tanh` hidden layer during offline training toward remaining `cost_to_go` without modifying inference-time `weights` schema or latency.
