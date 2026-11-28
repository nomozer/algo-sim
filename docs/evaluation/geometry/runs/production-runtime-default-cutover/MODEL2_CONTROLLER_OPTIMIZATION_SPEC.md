# MODEL 2 CONTROLLER OPTIMIZATION SPEC & SELECTION RECORD

- **Preregistration:** [`MODEL2_CONFIRMATORY_PREREGISTRATION.md`](MODEL2_CONFIRMATORY_PREREGISTRATION.md)
- **Benchmark Artifact:** [`MODEL2_CONTROLLER_BENCHMARK.json`](MODEL2_CONTROLLER_BENCHMARK.json) / [`results/model2_selection.json`](results/model2_selection.json)
- **Evidence Class:** `DEVELOPMENT_SELECTION` (`D1_dev2` + `D2_product`; `inputs/test4.json` **unopened** at time of commit)
- **External AI Calls:** `0` (`ALLOW_LIVE_AI=0`, `GEMINI_API_KEY=""`)
- **Model 2 Policy Weights (unchanged):** `backend/app/simulation/construction/policy_artifacts/axo-construction-policy-v3_s1.json` (`sha256 = e3a7f42ae956595a908219610df177cb98fd0eb327842786c73da92b67b442fa`). V1–V4 weights and datasets are completely untouched; zero V5 training was performed.

---

## 1. Controller Audit & Implemented Optimizations (`O1`–`O4`)

The production Model 2 advisor path enters via `plan_for_advisor_mode(planner, advisor_mode, ...)` in `backend/app/simulation/construction/policy.py` (lines `521–555`):

1. **`O1` — Stat-Keyed Verified Policy Artifact Cache (`policy.py`, commit `d7bce7d2e`):**
   - `policy_guide_from_env()` validates policy JSON and SHA-256 against `AXO_MODEL2_POLICY_SHA256` and caches verified `PolicyGuide` state in `_VERIFIED_POLICIES` keyed by `(path, mtime_ns, size, expected_sha256)`, eliminating repeated full-file SHA-256 hashing and JSON parsing across warm requests while still detecting file corruption or checksum mismatch deterministically.
2. **`O2` — Genuine M0-Identical Warmup Fast Path (`warmup_m0_expansions` `k ∈ {2, 4, 8}`):**
   - When `AXO_MODEL2_POLICY_WARMUP_EXPANSIONS = k`, the planner runs exact deterministic `M0` ordering for the first `k` expansions without extracting policy features or invoking policy scoring, activating `PolicyGuide` guidance only when a search exceeds `k` expansions.
   - Effect observed in selection: `policy_calls_total` dropped from `271` (`C161`) to `156 / 107 / 67` (`V2_k2 / V2_k4 / V2_k8`) on `D1_dev2` (`110 → 40 / 22 / 7` searches needing policy), and from `200` (`C161`) to `72 / 55 / 31` on `D2_product` (`140 → 22 / 10 / 4` searches needing policy).
3. **`O3` — Shared Exact Operator Memo Across Policy & M0 Fallback (`planner.py`, commit `7a3243510`):**
   - `plan_with_policy_fallback()` runs `PolicyGuide` with bounded stall budget (`AXO_MODEL2_POLICY_STALL_EXPANSIONS=24`) and falls back cleanly to deterministic `M0` (`AXO_MODEL2_POLICY_RESTART=1`) whenever policy search stalls or produces fewer plans than `M0`.
   - A shared `shared_op_cache` memoization table reuses exact `Fraction`/`Radical` operator verification results between the policy pass and the `M0` restart pass (`memo_hits_total = 5,524` vs `4,911` on `D1_dev2`), preventing duplicate symbolic geometry work on restarts.
   - **Why dropping the bounded `M0` restart (`AXO_MODEL2_POLICY_RESTART=0`) is unsafe:** Even under `O2`, all learned arms (`C161`, `V2_k2`, `V2_k4`, `V2_k8`) triggered `m0_restarts = 3` on `D1_dev2`. Without the bounded `M0` fallback restart, those `3` problems would lose exact solution equivalence / completeness against `M0`.
4. **`O4` — Multi-Plan `max_plans=3` Search & Wrapper Overhead Analysis:**
   - Default `SearchBudget(max_plans=3)` continues searching up to the expansion budget to find up to 3 distinct valid construction plans even when the 1st plan is found quickly.
   - On fast `D2_product` problems already solved in milliseconds by `M0` (`M0 p50 = 4.447 ms`, `mean_expanded = 34.005`), entering `plan_for_advisor_mode("trained_policy")` → `policy_guide_from_env()` → `plan_with_policy_fallback()` → `shared_op_cache` wrapper adds ~`0.8 ms` fixed controller bookkeeping (`17.9%` of `4.447 ms`) even when `policy_calls = 0`, while multi-plan `max_plans=3` tail searches (`p95 = 374.439 ms` in `M0`) remain `~441.163–448.649 ms` (`ratio = 1.178–1.198`) due to controller wrapper and frontier guidance overhead.

---

## 2. Locked Selection Results (`--phase select`, `test4` Unopened)

Executed via `backend/scripts/model2_controller_confirmatory.py --phase select` (`elapsed_s = 550.8`, `0` nondeterministic items across repeated checks):

### `D1_dev2` (`120` problems, `101` clusters; `M0` solved `117`, `146` plans)

| Arm | Solved | Plans | L0–L4 | p50 (ms) | p95 (ms) | p50 Ratio vs M0 (95% CI) | p95 Ratio vs M0 (95% CI) | Policy Calls (Searches) | M0 Restarts | Mismatches / Lost |
| --- | ---: | ---: | :---: | ---: | ---: | --- | --- | ---: | ---: | ---: |
| `M0` | 117 | 146 | Yes | 5.634 | 202.571 | 1.0000 | 1.0000 | 0 (0) | 0 | 0 / 0 |
| `C161` | 117 | 146 | Yes | 6.981 | 269.782 | 1.2391 `[1.0865, 1.4469]` | 1.3318 `[0.9651, 1.9551]` | 271 (110) | 3 | 0 / 0 |
| `V2_k2` | 117 | 146 | Yes | 6.756 | 285.433 | 1.1991 `[1.0820, 1.3890]` | 1.4091 `[0.9904, 2.0798]` | 156 (40) | 3 | 0 / 0 |
| `V2_k4` | 117 | 146 | Yes | 6.624 | 248.498 | 1.1757 `[1.0504, 1.3131]` | 1.2267 `[0.8832, 1.9331]` | 107 (22) | 3 | 0 / 0 |
| `V2_k8` | 117 | 146 | Yes | 6.911 | 256.204 | 1.2267 `[1.0770, 1.3445]` | 1.2648 `[0.9090, 2.0468]` | 67 (7) | 3 | 0 / 0 |

### `D2_product` (`222` problem clusters; `M0` solved `213`, `264` plans)

| Arm | Solved | Plans | L0–L4 | p50 (ms) | p95 (ms) | p50 Ratio vs M0 (95% CI) | p95 Ratio vs M0 (95% CI) | Policy Calls (Searches) | M0 Restarts | Mismatches / Lost |
| --- | ---: | ---: | :---: | ---: | ---: | --- | --- | ---: | ---: | ---: |
| `M0` | 213 | 264 | Yes | 4.447 | 374.439 | 1.0000 | 1.0000 | 0 (0) | 0 | 0 / 0 |
| `C161` | 213 | 264 | Yes | 5.649 | 419.879 | 1.2703 `[1.0833, 1.3960]` | 1.1214 `[1.0262, 1.2822]` | 200 (140) | 0 | 0 / 0 |
| `V2_k2` | 213 | 264 | Yes | 5.356 | 445.081 | 1.2044 `[1.0620, 1.4142]` | 1.1887 `[1.0291, 1.2554]` | 72 (22) | 0 | 0 / 0 |
| `V2_k4` | 213 | 264 | Yes | 5.289 | 448.649 | 1.1893 `[1.0813, 1.4305]` | 1.1982 `[1.0801, 1.3766]` | 55 (10) | 0 | 0 / 0 |
| `V2_k8` | 213 | 264 | Yes | 5.245 | 441.163 | 1.1794 `[1.0802, 1.3931]` | 1.1782 `[1.1112, 1.3805]` | 31 (4) | 0 | 0 / 0 |

---

## 3. Selection Verdict & Confirmatory Protocol

- **Eligible Arms (`p50_ratio <= 1.05` and `p95_ratio <= 1.05` on `D2_product` + all safety invariants):** `[]` (none).
- **Selected Arm:** `null`.
- **Decision Verdict:** `NONE_ELIGIBLE_MODEL2_DEFAULT_BLOCKED`.
- **Binding Bottleneck:** Exact safety (`0` answer mismatches, `0` lost solutions, `100%` `L0–L4`) held across all arms and `O2` sharply reduced policy calls (`D2`: `200 → 31`), but because deterministic `M0` already solves all `213/222` `D2_product` clusters (`p50 = 4.447 ms`, `p95 = 374.439 ms`), the fixed `plan_for_advisor_mode` → `policy_guide_from_env` → `plan_with_policy_fallback` wrapper and frontier bookkeeping add `~0.8 ms` (`~18%`) at the median and `~67–74 ms` (`~18–20%`) at `p95`, preventing non-inferiority (`<= 1.05`).
- **Confirmatory Rule Applied Next:** Per [`MODEL2_CONFIRMATORY_PREREGISTRATION.md`](MODEL2_CONFIRMATORY_PREREGISTRATION.md), because no arm passed selection, **Model 2 default (`AXO_MODEL2_ADVISOR_MODE`) stays `off` (BLOCKED)**, while `inputs/test4.json` (`sha256 = acdb3d53...`) will be opened **once** after committing this spec across all five arms (`M0`, `C161`, `V2_k2`, `V2_k4`, `V2_k8`) plus Product HTTP `P2` and Linux `L` (`M0` vs `V2_k8`, which achieved the lowest `D2` `policy_calls_total = 31` and lowest `D2 p50 = 5.245 ms`) strictly as confirmatory scientific evidence.
