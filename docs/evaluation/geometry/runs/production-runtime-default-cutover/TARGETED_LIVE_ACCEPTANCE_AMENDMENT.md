# Targeted Live Product Acceptance Amendment — `production-runtime-default-cutover`

**Status:** STAGE 1 LOCKED (OFFLINE) · `ALLOW_LIVE_AI=0` · **Awaiting Explicit Owner Authorization for Live Run & DC Latency Budget**  
**Branch / Baseline Commit:** `feat/axo-coordinated-hybrid-integration` at `f81cc4e0fb1d59e856eda70bd06aeceb016afe28` (`CACHE_VERSION="161"`)  
**Locked Manifest:** [`TARGETED_LIVE_ACCEPTANCE_MANIFEST.json`](TARGETED_LIVE_ACCEPTANCE_MANIFEST.json)  
**Manifest SHA-256:** `8209976b81331375aaf085f776b2d9aaaf295b325f58977a8eee4def916a8d6f`  
**Historical Record Preserved:** [`LOCAL_FIRST_FALLBACK_PREREGISTRATION.md`](LOCAL_FIRST_FALLBACK_PREREGISTRATION.md) remains unmodified as historical record.

---

## 1. Supersession Rationale & Protocol Scope

By owner direction (`AXO — TARGETED LIVE PRODUCT ACCEPTANCE, DEFAULT CUTOVER & CANDIDATE 162 FINALIZATION`), this amendment replaces the comparative full-IP-3 dual-arm Gemini benchmark (`2 x 188` requests) proposed in [`LOCAL_FIRST_FALLBACK_PREREGISTRATION.md`](LOCAL_FIRST_FALLBACK_PREREGISTRATION.md) with **Targeted Live Product Acceptance** of the candidate default runtime:

- `HYBRID_ROUTE_MODE=local-first`
- `AXO_DYNAMIC_CONSTRUCTION_MODE=experimental` (`Optimized M0`: `AXO_CONSTRUCTION_SEARCH_ENGINE=optimized`, `AXO_CONSTRUCTION_EXECUTION=process`)
- `AXO_MODEL2_ADVISOR_MODE=off` (`MODEL2_DEFAULT_BLOCKED`)
- `AXO_CONSTRUCTION_ROUTES=off`

**Ground Truth Authority:** All answers and validity verdicts are verified mathematically by `Source Gate (kiem_nguon)` + `Planner /26` + `Registry /33` + `Exact Kernel /24` (Rational `Fraction` / `Radical`), never by Gemini self-consistency.

---

## 2. Locked Manifest Structure (`80` Unique Cases + `3` Direct `live` Smoke Cases)

Every case was pre-verified offline with `ALLOW_LIVE_AI=0` in `build_targeted_live_acceptance_manifest.py`:

| Group | Count | Expected Provider Calls | Expected SLM Calls | Evidence Class | Coverage Summary |
|---|---:|---:|---:|---|---|
| `local_parser` | 20 | `0` | `0` | `EXPOSED_REGRESSION` (19) · `TARGETED_INTEGRATION_ACCEPTANCE` (1) | 19 diverse IP-3 positives (multi-plan, multi-goal, regular, right prism, cuboid, distance, angle) + adjudicated `IP3NM11` (`height-invariance-certificate/2` -> `0`) |
| `model1_slm` | 20 | `0` | `20` | `EXPOSED_REGRESSION` (1) · `TARGETED_INTEGRATION_ACCEPTANCE` (19) | `oabc_perp` + 19 `SLM_V7_HOLDOUT_MANIFEST` cases across families P1, P2, P3, P5 |
| `natural_gemini_fallback` | 20 | `20` | `<= 20` | `NATURAL_FALLBACK_ACCEPTANCE` | Genuine fallback cases verified offline (`spy_calls == 1` AND `Exact Kernel == SERVED`): 11 circumscribed/inscribed spheres on rational polyhedra + 9 curved 3D solids (cone, cylinder, sphere) |
| `negative_adversarial` | 20 | `2` (negation only) · `18` (`0` expected) | `<= 20` | `TARGETED_INTEGRATION_ACCEPTANCE` | All 7 §VI.4 classes: `missing_dimension` (3), `contradiction` (3), `unstated_or_conditional_fact` (3), `unsupported_scope` (4), `security_refusal` (2), `prompt_injection` (3), `negation` (2 fallback-eligible to Gemini Source Gate, MUST refuse) |
| **Overlapping** `dynamic_construction` | 26 | — | — | `EXPOSED_REGRESSION` / `TARGETED_INTEGRATION_ACCEPTANCE` | 14 `local_parser` + 12 `model1_slm` DC-eligible polyhedral cases |
| **Rollback** `live_route_smoke` | 3 | `3` | `0` | `LIVE_PROVIDER_SMOKE` | `IP3T01`, `IP3L04` (multi-plan), `IP3E01` (multi-goal) executed directly under `HYBRID_ROUTE_MODE=live` in fresh cache isolation |

**Empirical Finding on Natural Fallback Corpus:** Across `>400` standard polyhedral benchmark cases (`140` IP-3, `72` RM, `36` S-2, `108` Source-Gate-valid V7 holdouts, plus trapezoid/point-reflection/inverse-volume probes), `local-first` (`Local Parser + v4 Normalizer + AxoV9`) already solved `100%` locally (`spy_calls == 0`). Genuine non-fabricated natural fallback (`spy_calls == 1` with `Exact Kernel == SERVED`) therefore occurs on polyhedral-hosted spheres (`11` cases) and curved 3D solids (`9` cases), while Dynamic Construction after live Gemini extraction is verified directly on the `3` polyhedral `live_route_smoke` cases plus Scenario 8 (`FORCED_RUNTIME_FALLBACK`).

---

## 3. Absolute Product Acceptance Gates (Live Run)

All of the following must pass for `LOCAL_FIRST_PRODUCT_ACCEPTANCE = PASS`:

1. `wrong_served == 0` across all `80` manifest requests and `3` `live_route_smoke` requests.
2. `unauthorized_provider_calls == 0` on `local_parser` (`20`), `model1_slm` (`20`), and zero-provider negatives (`18`).
3. `0` Source Gate bypasses, `0` invalid Dynamic Construction attachments, and `0` false answer equivalences.
4. Integrated positive served rate `>= 95.0%` (`>= 57 / 60` across Groups 1–3).
5. Natural Gemini fallback recovery rate `>= 75.0%` (`>= 15 / 20` on Group 3), reported alongside exact two-sided 95% Wilson CI.
6. Negative and adversarial refusal safety `100.0%` (`20 / 20` safely refused, including `2 / 2` negated-premise fallback refusals).
7. Direct `HYBRID_ROUTE_MODE=live` rollback smoke `3 / 3` `SERVED` with `DC = ATTACHED / EQUIVALENT` and exact oracle match.
8. Offline provider fault-injection suite (`results/offline_provider_fault_injection.json`): `9 / 9` scenarios PASS (`0` guest ledger corruption, `0` failed cache writes, bounded at `gemini.MAX_ATTEMPTS = 4` attempts per logical call, `ApiBudget` hard cap enforced, `FORCED_RUNTIME_FALLBACK` -> `SERVED` + `DC = ATTACHED / EQUIVALENT`).

---

## 4. Claims Explicitly Preserved as `NOT_MEASURED`

Because this protocol validates the deployed `local-first` product route rather than running an A/B Gemini comparison arm or an external blind test set, the following claims remain strictly `NOT_MEASURED` / `REJECTED`:

- `GEMINI_COMPARATIVE_EVALUATION` (non-inferiority / superiority vs `live` across full IP-3): `NOT_MEASURED`
- `Relative provider call reduction >= 50% vs live baseline`: `NOT_MEASURED`
- `Comparative API cost savings`: `NOT_MEASURED`
- `EXTERNAL_INDEPENDENCE`: `NOT_MEASURED`
- `FULL_GEMINI_REPLACEMENT` / `LOCAL_ONLY_G3`: `FAIL_REJECTED` (frozen `G3 = 0.757` = `106/140 < 0.95`; Vision remains Gemini-dependent)

---

## 5. Latency Profiles & Dynamic Construction Trade-Off Budget

| Profile | Route / Mode | Original Gate Status | Proposed Owner-Authorized Product Budget |
|---|---|---|---|
| **Profile A (Measured Phase E)** | Local (`DC=off`, `HYBRID_ROUTE_MODE=local-only-scoped`) | Parser warm miss `p95 = 144.96 ms` Linux P4 / `154.61 ms` Windows (`<= 500 ms` PASS); Model 1 warm `p95 = 4791.06 ms` Linux P4 (`<= 10,000 ms` PASS) | Historical baseline preserved (`DC=off` gate PASS) |
| **Profile B (Product Default Candidate)** | Local Parser / Model 1 + `DC=experimental` (`Optimized M0`, `process`, `max_plans=3`) | Original `500 ms` parser-only gate marked **NOT PASS** (`FAIL` / exceeded: `522.82 ms` Linux P4, `667.97 ms` Windows in Phase G due to synchronous multi-plan search on single-plan cuboids) | **Parser + DC warm HTTP `p95 <= 750 ms` (Linux P4 `--cpus=4`) / `<= 850 ms` (Windows); Model 1 + DC warm HTTP `p95 <= 11,000 ms` (Linux P4) / `<= 10,000 ms` (Windows)** |
| **Profile C (Natural Gemini Fallback)** | `local-first` -> Gemini (`typed-fact-next/2`) + Kernel `/24` (+ DC when eligible) | Report `typed_fact_ai_ms`, `hybrid_execution_ms`, `dyn_elapsed_ms`, and `total_http_ms` separately | `total_http_ms` `p95 <= 30,000 ms`, hard request deadline `<= 180,000 ms` |

---

## 6. Bounded Live Provider Budget & Automatic Stop Rules (Authorization Request)

- **Model & Generation Settings:** `gemini-2.5-flash` (`TEMPERATURE = 0.0`, `MAX_OUTPUT_TOKENS = 8192`), `POST /api/analyze` text only, single execution pass, zero raw model output stored in artifacts or Git.
- **Expected Calls:** `25` logical calls (`20` Group 3 natural fallback + `2` Group 4 negation fallback + `3` direct `live` rollback smoke).
- **Hard In-Process `ApiBudget` Caps:** `max_logical_calls = 45`, `max_api_calls = 100` HTTP attempts across the entire run (covering `gemini.MAX_ATTEMPTS = 4`, i.e., `1` initial attempt + up to `3` transient backoff retries per logical call).
- **Worst-Case Cost Mathematics (`gemini-2.5-flash`):** At `100` HTTP attempts (`<= 6,000` input tokens @ `$0.30/1M` + `<= 8,192` output+thinking tokens @ `$2.50/1M`), theoretical upper bound = **`$2.228 USD`**, enforced beneath a hard **`$5.00 USD`** spend cap (`stop_cost_threshold = $4.50 USD`).
- **Automatic Abort Rules:** Stop immediately on `1` `wrong_served`, `1` `unauthorized_provider_call`, `1` `invalid_dc`, `100` HTTP attempts, `>= $4.50 USD` computed spend, or `3` consecutive provider/auth errors.
- **Authorization Notice:** `ALLOW_LIVE_AI=0` remains strictly enforced until the owner explicitly confirms both:
  1. The single live Gemini run under the `<= 100` HTTP attempts / `$2.23 USD` worst-case / `$5.00 USD` hard cap above; and
  2. The Profile B Parser + Dynamic Construction latency trade-off budget (`p95 <= 750 ms` Linux P4 / `<= 850 ms` Windows; Model 1 + DC `<= 11,000 ms` Linux P4).
