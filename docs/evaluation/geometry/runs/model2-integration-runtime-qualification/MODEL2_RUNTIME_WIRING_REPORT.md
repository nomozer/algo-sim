# MODEL 2 RUNTIME WIRING REPORT

**Run ID:** `model2-integration-runtime-qualification`  
**Worktree / Branch:** `feat/geometry-model2-development` (`.superpowers/worktrees/geometry-model2-development`)  
**Product Wiring Module:** [`policy.py`](../../../../../backend/app/simulation/construction/policy.py)  
**Qualification Test Suite:** [`test_model2_runtime_qualification.py`](../../../../../backend/tests/geometry/test_model2_runtime_qualification.py)

---

## 1. Opt-In Profile Architecture (Zero Unrequested Default Shift)

Model 2 runtime wiring uses explicit named profiles in `MODEL2_POLICY_PROFILES` ([`policy.py`](../../../../../backend/app/simulation/construction/policy.py#L1964-L2033)), resolved deterministically via `effective_trained_policy_config()` and `policy_guide_from_env()`, and executed at the single product boundary `plan_for_advisor_mode()`:

| Profile ID (`AXO_MODEL2_POLICY_PROFILE`) | Default State | Artifact & SHA-256 | Feature Schema / Dim | Controller Settings | Mixed Domain Mode | Coupled Option B | Cache Suffix (`experimental`) |
|---|---|---|---|---|---|---|---|
| `off` (`AXO_MODEL2_ADVISOR_MODE=off`) | Explicit disable / rollback | None (`M0`) | N/A | N/A | N/A | `False` | `:dyn:e1e87a63ca1b` |
| `v5_shipped` (unset / default) | **Shipped Default** | `axo-construction-policy-v5.json` (`bd190eae…479abb`) | `construction-policy-features/1` (`86d` MLP16) | `beta=0.5`, `first_plan_only=True`, `stall=24`, `share_op=True`, `restart=True` | `permissive_legacy` | `False` | `:dyn:3e9d4e050e75` |
| `ms_v1_scoped` (**Primary Opt-In**) | Opt-In | `axo-construction-policy-ms-v1-candidate.json` (`e0c2a816…db294`) | `construction-policy-features/3` (`83d` Linear) | `beta=0.75`, `goal_scoped_first_plan_only=True`, `rekey_frontier_on_stop=True`, `stall=36`, `calibrated_adaptive_gate=True`, `min_candidates=2`, `m0_ambiguity_margin=1.5`, `post_first_plan_max_calls=None` | `selective_normalized` | `True` (only when `guide is not None`) | `:dyn:ffa7f736eae3` |
| `domain_aware_93d_scoped_cap8` (**Backup Opt-In**) | Opt-In (explicit path/SHA env required) | `Arm6_DomainAware_SearchAware.json` (`1c11896d…f1f9f`) | `construction-policy-features/3` (`93d` Linear) | Same Option C + Domain Guard + `post_first_plan_max_calls=8` | `safe_fallback` | `True` (only when `guide is not None`) | `:dyn:1b23b9d83172` |
| Unrecognized profile name | Fail-Closed | None | N/A | Reverts cleanly to deterministic `M0` | N/A | `False` | `:dyn:b69d860d053c` |

### Key Safety Invariants
1. **Default Byte-Exact Identity Preserved:** Leaving `AXO_MODEL2_POLICY_PROFILE` unset selects `v5_shipped` with cache suffix `:dyn:3e9d4e050e75`, matching shipped `ROUTE_D_CACHE_POLICY = 166:route-d:dyn:3e9d4e050e75`, `CACHE_VERSION = "166"`, and `lock_cache_identity.py --verify` (`exit 0`, environment hash `e47b13a2da5acda475f5abbfe8fb825956b01614997d909098d4d965423f6521`).
2. **Coupled Option B Guard:** `preserve_multigoal_focus_across_plans=True` is applied *inside* `plan_for_advisor_mode` **only** when `guide is not None` (`ms_v1_scoped` / `domain_aware_93d_scoped_cap8`). Whenever `guide is None` (`ARTIFACT_FALLBACK`, fault, or `off`), execution uses plain uncoupled `M0` (`P75_46_mg_cuboid` remains at `122`, avoiding standalone Option B's `+20` expansion regression).
3. **Worker-Inline Determinism Fix:** In Step 3A, `plan_for_advisor_mode` stripped non-deterministic `*_ms_total` keys (`policy_ms_total`, `gate_ms_total`, `feature_ms_total`, `inference_ms_total`, `fused_extract_and_score_ms_total`) from `res.telemetry["model2_policy"]["controller_effective"]` while leaving `PolicyGuide.telemetry()` intact. Verified by [`test_construction_worker_pool.py`](../../../../../backend/tests/geometry/test_construction_worker_pool.py) (`16/16` passed, exact inline == worker repr & attach parity).

---

## 2. Fail-Closed Fault & Fallback Classification Verification

Verified across 14 fault scenarios in [`test_model2_runtime_qualification.py`](../../../../../backend/tests/geometry/test_model2_runtime_qualification.py) (`8` test functions, all passed) and [`CROSS_SESSION_CONTRACT_COMPATIBILITY.json`](CROSS_SESSION_CONTRACT_COMPATIBILITY.json):

| Fault / Event | `load_failure` / `disabled_reason` | `fallback_classification` | Deterministic M0 Parity |
|---|---|---|---|
| Unconfigured external artifact (`domain_aware_93d_scoped_cap8` without path/SHA) | `MODEL_ARTIFACT_NOT_CONFIGURED` | `ARTIFACT_FALLBACK` | Exact M0 plans & answers |
| Missing artifact file | `MISSING_MODEL_ARTIFACT` | `ARTIFACT_FALLBACK` | Exact M0 plans & answers |
| Corrupt JSON artifact | `CORRUPT_MODEL_ARTIFACT` | `ARTIFACT_FALLBACK` | Exact M0 plans & answers |
| Checksum mismatch (`SHA-256`) | `CHECKSUM_MISMATCH` | `ARTIFACT_FALLBACK` | Exact M0 plans & answers |
| Incompatible feature schema (`v3_s1`) | `INCOMPATIBLE_FEATURE_SCHEMA` | `ARTIFACT_FALLBACK` | Exact M0 plans & answers |
| Unknown profile (`AXO_MODEL2_POLICY_PROFILE=unknown_x`) | `INVALID_POLICY_PROFILE` | `ARTIFACT_FALLBACK` | Exact M0 plans & answers |
| Negative / NaN / Inf beta | `INVALID_POLICY_BETA` | `ARTIFACT_FALLBACK` | Exact M0 plans & answers |
| Non-finite weights in artifact | `NON_FINITE_WEIGHTS` | `ARTIFACT_FALLBACK` | Exact M0 plans & answers |
| NaN / Inf scores / wrong score vector length | `NON_FINITE_SCORES` / `UNKNOWN_ACTION_IDS` | `POLICY_DISABLED` | Exact M0 plans & answers |
| Inference timeout exceeding `max_call_ms` | `POLICY_TIMEOUT` | `POLICY_DISABLED` | Exact M0 plans & answers |
| Per-state skip (`out_of_trained_domain`, `below_min_candidates`, ambiguity gate) | `SWITCH_TO_M0_AFTER_FIRST_PLAN` / skip counters | `PER_STATE_M0_FALLBACK` | Preserved verified plan answers |
| Exhausted guided search restarted in `M0` | `m0_restart=True` | `FULL_REQUEST_M0_FALLBACK` | Exact M0 recovery |

---

## 3. Product-Path Execution & Resource Probe Evidence

- **Product Engine Parity (`SEARCH_ENGINES["optimized"]`, `mp=3` via `plan_for_advisor_mode`):**
  On `Prospective_75`, `M0_base`, `v5_shipped`, `ms_v1_scoped`, and `domain_aware_93d_scoped_cap8` all produce **`142`** verified plans (`P75_70_m0_regtri_vol = 1`) with `0` wrong served and `0` regressions ([`CONTROLLED_RUNTIME_QUALIFICATION.json`](CONTROLLED_RUNTIME_QUALIFICATION.json)).
- **Product-Path Text-Origin Route (`adapter4_route.run_typed_fact_next_v2_route`, 20 cases × 3 interleaved rounds, `Model 1` local parse separated = `451.45 ms`):**
  - `hybrid_only_dc_off`: `20/20 SERVED`, `0` DC attached, `893.94 ms` median sum (`p95 = 65.699 ms`, `56,907.8 B`)
  - `m0_off`: `20/20 SERVED`, `20/20` DC attached (`EQUIVALENT`, `41` plans), `2,759.71 ms` (`p95 = 244.330 ms`)
  - `v5_shipped`: `20/20 SERVED`, `20/20` attached (`41` plans, `94` policy calls), `2,874.45 ms` (`p95 = 238.148 ms`)
  - `ms_v1_scoped`: `20/20 SERVED`, `20/20` attached (`41` plans, `7` policy calls), `2,815.97 ms` (`p95 = 233.531 ms`)
  - `domain_aware_93d_scoped_cap8`: `20/20 SERVED`, `20/20` attached (`41` plans, `5` policy calls), `2,669.68 ms` (`p95 = 238.339 ms`)
- **Isolated Subprocess Probes (`100` `ad_fresh_representative` cases, `mp=3` via `plan_for_advisor_mode`):**
  - `v5_shipped`: `model_load_ms = 5.075`, `peak_rss_mb = 134.29`, `rss_growth = 0.0 MB`, `185 plans`
  - `ms_v1_scoped`: `model_load_ms = 1.574`, `peak_rss_mb = 134.73`, `rss_growth = 0.0 MB`, `185 plans`
  - `domain_aware_93d_scoped_cap8`: `model_load_ms = 1.658`, `peak_rss_mb = 134.33`, `rss_growth = 0.0 MB`, `185 plans`

## 4. Instant Rollback Procedure

1. **Rollback opt-in profile to shipped V5:** unset `AXO_MODEL2_POLICY_PROFILE` (and `AXO_MODEL2_POLICY_PATH` / `AXO_MODEL2_POLICY_SHA256` if set).
2. **Rollback all Model 2 policy guidance to deterministic M0:** set `AXO_MODEL2_ADVISOR_MODE=off` (transitions cleanly to cache namespace `:dyn:e1e87a63ca1b`).
3. **Disable dynamic construction attachment on Hybrid /4:** set `AXO_DYNAMIC_CONSTRUCTION_MODE=off`.
