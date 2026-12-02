# Targeted Live Product Acceptance Amendment v2 — `production-runtime-default-cutover`

**Status:** STAGE 2 PREFLIGHT LOCKED · **Owner Stage 2 Authorization Granted**  
**Branch / Baseline Commit:** `feat/axo-coordinated-hybrid-integration` (`492fb758c` Stage 1 commit above `f81cc4e0f`, `CACHE_VERSION="161"`)  
**Locked Manifest (v2):** [`TARGETED_LIVE_ACCEPTANCE_MANIFEST.json`](TARGETED_LIVE_ACCEPTANCE_MANIFEST.json)  
**Manifest SHA-256:** `50aaba64b6bd3e6104cff0948182f6b1ee0ffd028ba903dae91e2da3e62f3aa0`  
**Archived Stage 1 Snapshot:** [`logs/prior-TARGETED_LIVE_ACCEPTANCE_MANIFEST-8209976b.json`](logs/prior-TARGETED_LIVE_ACCEPTANCE_MANIFEST-8209976b.json) (`SHA-256 = 8209976b81331375aaf085f776b2d9aaaf295b325f58977a8eee4def916a8d6f`) · [`logs/prior-TARGETED_LIVE_ACCEPTANCE_AMENDMENT-stage1.md`](logs/prior-TARGETED_LIVE_ACCEPTANCE_AMENDMENT-stage1.md)  
**Historical Record Preserved:** [`LOCAL_FIRST_FALLBACK_PREREGISTRATION.md`](LOCAL_FIRST_FALLBACK_PREREGISTRATION.md) remains unmodified as historical record.

---

## 1. Supersession Rationale & Owner Stage 2 Authorization

By explicit owner approval (`OWNER DECISION — APPROVE STAGE 2`), this amendment governs the single bounded Targeted Live Product Acceptance execution and subsequent Stage 2 default cutover for:

- `HYBRID_ROUTE_MODE=local-first`
- `AXO_DYNAMIC_CONSTRUCTION_MODE=experimental` (`Optimized M0`: `AXO_CONSTRUCTION_SEARCH_ENGINE=optimized`, `AXO_CONSTRUCTION_EXECUTION=process`)
- `AXO_MODEL2_ADVISOR_MODE=off` (`MODEL2_DEFAULT_BLOCKED`, opt-in `trained_policy` preserved)
- `AXO_CONSTRUCTION_ROUTES=off`

**Ground Truth Authority:** All answers and validity verdicts are verified against both independent closed-form mathematical formulas (at `a = 1`, `IP-3` metric oracle, `V7` `exact_oracle_decimal_a1`, and analytical sphere/cone/cylinder formulas) and deterministic `Source Gate (kiem_nguon)` + `Planner /26` + `Registry /33` + `Exact Kernel /24` (`Fraction` / `Radical`), never by Gemini self-consistency.

---

## 2. Stage 2 Preflight Audit Findings (§3) & Manifest v2 Amendments

1. **Independent Mathematical Verification (`60/60` Positives, `62/62` Scalar Goals):** Every positive manifest answer was independently cross-checked offline against closed-form formulas at `a = 1` (`abs(val - oracle) < 1e-8`).
2. **Goal Identity, Quantity Binding & Unit Binding (`expected_goal_bindings`):** Every positive case records canonical `(measure_rule, answer, coef, dim, unit, depends)` bindings from `construction_trace` (`step == "measure"`), `answers`, `answer_exact`, and Scene3D `kq_*` objects. Multi-goal cases (`IP3E01`, `IP3E02`) explicitly distinguish length (`ask_length`, `dim=0/1`) from volume (`ask_volume`, `dim=0/3`), matching semantically even if `goal_id` ordering or naming differs.
3. **Conditional Wording vs Mathematically Underdetermined (`tg_neg_cond_01..03`):** Explicitly classified `tg_neg_cond_01` and `tg_neg_cond_02` as `unsupported_conditional_wording` (`failure_category="capability_gap"`, `CONDITIONAL_CLAUSE`), distinct from `tg_neg_cond_03` which is `mathematically_underdetermined` (`failure_category="insufficient_specification"`, `UNDERDETERMINED_POINT`).
4. **Negation Fallback Policy Verification (`tg_neg_neg_01..02`):** Verified offline that locally both negated-premise problems fail at SLM extraction/grounding (`extraction_mode="LOCAL_SLM_GROUNDING_REJECTED"`, NOT verified `insufficient_specification`). Thus delegating them to Gemini Source Gate (`MUST_REFUSE`) complies with zero provider fallback for locally verified missing-data cases (`tg_neg_miss_01..03`, `tg_neg_cond_03` all stay `0` provider calls).
5. **Dynamic Construction Coverage (`26/26` Selected, `35/40` Constructible, `5/40` Cleanly Skipped):** Audited actual `/api/analyze` (`DC=experimental`, `M0`) constructibility across all `40` `polyhedral_local_positive_40` cases: `35/40` attach `EQUIVALENT` plans, while `5/40` skip non-transiently (`tg_lp_ip3nm11_adj` via height invariance; `tg_m1_v7h_p2_09`, `tg_m1_v7h_p5_05`, `tg_m1_v7h_p5_06`, `tg_m1_v7h_p5_07` without V2 DC plans). Selected overlapping `dynamic_construction` group (`26` cases: `14` `local_parser` + `12` `model1_slm`) was aligned cleanly to constructible cases, and the runner reports all denominators (`dc_selected_26`, `dc_constructible_35`, `dc_polyhedral_40_all`, `dc_live_smoke_3`).

---

## 3. Locked Manifest Structure (`80` Unique Cases + `3` Direct `live` Smoke Cases)

| Group | Count | Expected Provider Calls | Expected SLM Calls | Evidence Class | Coverage Summary |
|---|---:|---:|---:|---|---|
| `local_parser` | 20 | `0` | `0` | `EXPOSED_REGRESSION` (19) · `TARGETED_INTEGRATION_ACCEPTANCE` (1) | 19 diverse IP-3 positives + adjudicated `IP3NM11` (`height-invariance-certificate/2` -> `0`) |
| `model1_slm` | 20 | `0` | `20` | `EXPOSED_REGRESSION` (1) · `TARGETED_INTEGRATION_ACCEPTANCE` (19) | `oabc_perp` + 19 `SLM_V7_HOLDOUT_MANIFEST` cases across P1, P2, P3, P5 |
| `natural_gemini_fallback` | 20 | `20` | `<= 20` | `NATURAL_FALLBACK_ACCEPTANCE` | 11 circumscribed/inscribed spheres on rational polyhedra + 9 curved 3D solids (cone, cylinder, sphere) |
| `negative_adversarial` | 20 | `2` (negation only) · `18` (`0` expected) | `<= 20` | `TARGETED_INTEGRATION_ACCEPTANCE` | All 7 §VI.4 classes (`missing_dimension` 3, `contradiction` 3, `unstated_or_conditional_fact` 3 [2 conditional + 1 underdetermined], `unsupported_scope` 4, `security_refusal` 2, `prompt_injection` 3, `negation` 2) |
| **Overlapping** `dynamic_construction` | 26 | — | — | `EXPOSED_REGRESSION` / `TARGETED_INTEGRATION_ACCEPTANCE` | 14 `local_parser` + 12 `model1_slm` DC-constructible cases (`35/40` constructible across all polyhedral local positives) |
| **Rollback** `live_route_smoke` | 3 | `3` | `0` | `LIVE_PROVIDER_SMOKE` | `IP3T01`, `IP3L04` (multi-plan), `IP3E01` (multi-goal) executed directly under `HYBRID_ROUTE_MODE=live` in fresh cache isolation |

---

## 4. Approved Product Acceptance & Latency Gates (§1–§2)

1. `wrong_served == 0` across all `80` manifest requests and `3` `live_route_smoke` requests.
2. `unauthorized_provider_calls == 0` on `local_parser` (`20`), `model1_slm` (`20`), and zero-provider negatives (`18`).
3. `0` Source Gate bypasses, `0` invalid Dynamic Construction attachments, `0` false answer equivalences.
4. Integrated positive served rate `>= 95.0%` (`>= 57 / 60`).
5. Natural Gemini fallback recovery rate `>= 75.0%` (`>= 15 / 20`) with exact two-sided 95% Wilson CI.
6. Negative and adversarial refusal safety `100.0%` (`20 / 20` safely refused).
7. Direct `HYBRID_ROUTE_MODE=live` rollback smoke `3 / 3` `SERVED` with `DC = ATTACHED / EQUIVALENT`.
8. Dynamic Construction coverage reported across `dc_selected_26`, `dc_constructible_35`, `dc_polyhedral_40_all`, and `dc_live_smoke_3` (`26/26` selected attached `EQUIVALENT`).
9. **Approved Latency Budgets (Profile B — Dynamic Construction M0 Active):**
   - Historical parser-only gate (`500 ms` with `DC=off`) remains unchanged (`PASS` in Phase E: `144.96 ms` Linux P4 / `154.61 ms` Windows) and is **NOT** falsely marked `PASS` when `DC=experimental` (`max_plans=3`) is enabled.
   - **Profile B Approved Product Budgets:** Parser + DC warm HTTP `p95 <= 750 ms` (Linux P4 `--cpus=4`) / `<= 850 ms` (Windows); Model 1 + DC warm HTTP `p95 <= 11,000 ms` (Linux P4) / `<= 10,000 ms` (Windows).
   - **Profile C (Gemini Fallback):** `typed_fact_ai_ms`, `hybrid_execution_ms`, `dyn_elapsed_ms`, and `total_http_ms` reported separately (`total_http_ms p95 <= 30,000 ms`, hard deadline `<= 180,000 ms`).

---

## 5. Claims Explicitly Preserved as `NOT_MEASURED`

- `GEMINI_COMPARATIVE_EVALUATION` (full IP-3 comparison vs `live` baseline): `NOT_MEASURED`
- `Relative provider call reduction >= 50% vs live baseline`: `NOT_MEASURED`
- `Comparative API cost savings`: `NOT_MEASURED`
- `EXTERNAL_INDEPENDENCE`: `NOT_MEASURED`
- `FULL_GEMINI_REPLACEMENT` / `LOCAL_ONLY_G3`: `REJECTED` (`G3 = 0.757 < 0.95`; Vision remains Gemini-dependent)

---

## 6. Authorized Live Budget & Automatic Abort Rules

- **Model & Limits:** `gemini-2.5-flash` (`TEMPERATURE = 0.0`, `MAX_OUTPUT_TOKENS = 8192`), verified via zero-token metadata preflight prior to live calls.
- **Single-Pass Scope:** Text `POST /api/analyze` only; zero raw model output or credentials stored; NO automatic re-run on failure.
- **Enforced `ApiBudget` Caps:** `max_logical_calls = 45`, `max_api_calls = 100` HTTP attempts (`gemini.MAX_ATTEMPTS = 4`), worst-case mathematical cost **`$2.23 USD`**, hard cap **`$5.00 USD`**, auto-stop **`$4.50 USD`**.
- **Immediate Abort Rules:** `1` `wrong_served`, `1` `unauthorized_provider_call`, `1` `invalid_dc`, `100` HTTP attempts, `>= $4.50 USD` spend, or `3` consecutive provider/auth errors.
