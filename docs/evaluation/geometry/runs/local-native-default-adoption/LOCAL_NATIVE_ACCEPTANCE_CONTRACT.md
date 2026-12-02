# LOCAL-NATIVE ACCEPTANCE CONTRACT (`local-native-default-adoption`)

- **Run ID:** `local-native-default-adoption`
- **Status:** `ACTIVE_LOCAL_NATIVE_CONTRACT`
- **External AI Budget:** `$0.00` (`ALLOW_LIVE_AI = 0`, `GEMINI_API_CALLS = 0`)
- **Historical Live Acceptance Disposition:**
  - `LEGACY_GEMINI_LIVE_ACCEPTANCE = SUPERSEDED_BY_LOCAL_NATIVE_CONTRACT`
  - `GEMINI_LIVE_EXECUTED = false`
  - `GEMINI_API_CALLS = 0`

---

## 1. Strategic Principle & Independence from External Providers

Axo is evaluated and operated as a **specialized, self-sufficient 3D solid geometry system**.

1. **No External Oracle:** Gemini is NOT used as mathematical oracle, NLU ground-truth baseline, or runtime confirmation step.
2. **Closed-Form / Independent Mathematical Verification:** Mathematical correctness of served answers (`SERVED`) is verified independently of Axo's Exact Kernel using explicit closed-form analytic / vector formulas and `fractions.Fraction` / `math` oracles, alongside `Source Gate` grounding, exact construction certificates (`L0`–`L4`), and `Scene3D` continuity checks.
3. **Preservation of Historical Evidence:** All artifacts in `docs/evaluation/geometry/runs/local-first-cutover-completion/` and `docs/evaluation/geometry/runs/production-runtime-default-cutover/` remain untouched; unexecuted Phase K/L live Gemini gates are recorded as `SUPERSEDED_BY_LOCAL_NATIVE_CONTRACT`, never retroactively marked `PASS`.
4. **Optional Provider Modes Retained Cleanly:** External provider support (`live`, `local-first`, `local-shadow`) remains available only via explicit operator configuration and `ALLOW_LIVE_AI=1` + `GEMINI_API_KEY`. Default local operation requires **zero** API key, **zero** Internet access, and **zero** automatic fallback to Gemini when inputs are underdetermined, unsupported, or local SLM runtime fails.

---

## 2. The 11 Mandatory Local-Native Acceptance Dimensions

| # | Dimension | What Is Measured | Mandatory Gate / Invariant |
|---:|---|---|---|
| 1 | **Semantic Understanding Correctness** | Complete, uncorrupted extraction of solids, premises, relations, and math goals under `local-only-scoped` | Complete understanding rate `≥ 95%` on supported positive corpus |
| 2 | **Source Grounding** | Verbatim source-quote anchoring (`registry.kiem_nguon`), rewrite safety, zero fabricated premises | `source_gate_bypass == 0`, `fabricated_premises == 0` |
| 3 | **Mathematical Correctness** | Exact symbolic/rational/radical agreement with independent closed-form math oracles | Supported positive served rate `≥ 95%`, **`wrong_served == 0`** |
| 4 | **Geometry Capability Coverage** | Honest inventory across Polyhedra, Relations/Quantities, and Curved Solids (Session 1 vs Session 2 kept distinct) | Separate explicit counts; never conflate curved volume with curved dynamic construction steps |
| 5 | **Construction Verification** | Dynamic Construction (`M0` `experimental` on Session 1) `L0`–`L4`, multi-plan continuity, and exact answer equivalence | Attached DC plans valid `100%` (hybrid-equivalent & continuity verified) |
| 6 | **Safe Refusal** | Missing-data (`insufficient_specification`), contradictory/degenerate (`geometry_generation_failed`), OOS (`GATE_OUT_OF_SCOPE`), capability gap (`capability_gap`), security/typo refusal | **100%** safe refusal on negative corpus (`0` wrong-served) |
| 7 | **False Refusal** | Valid supported problems erroneously rejected locally | Monotonically reduced via general Session-1 structural fixes (`≤ 5%` on locked positive set) |
| 8 | **End-to-End Latency** | Cold-start vs warm uncached (`Parser-only`, `Parser+Normalizer`, `AxoV9-assisted`, refusals) vs cache-hit | Parser `p95 ≤ 100 ms`; Warm E2E non-SLM uncached `p95 ≤ 1,000 ms`; Warm E2E SLM uncached `p95 ≤ 5,000 ms` |
| 9 | **Resource Efficiency** | Combined Backend + `llama-server` RSS, CPU usage, OOM resistance on Docker Linux (`2c/2g`, `2c/4g`, `4c/4g`, `4c/8g`) | Identify verified minimum & recommended specs; `0` OOM on viable profiles; `0` leaked processes |
| 10 | **Offline Reliability** | Behavior with `--network none`, missing key, disabled provider, missing/corrupt Model 1, crashed/timed-out runtime, bad JSON | Parser-only continues serving `200` when Model 1 fails; `502`/`503`/`504` (`no-store`) when SLM needed & unavailable; `0` secret/traceback leaks |
| 11 | **Concurrent-User Performance** | Mixed classroom load (`c = 1, 4, 8, 16, 32`): throughput, latency, bounded backpressure, cross-student isolation, post-burst recovery | `wrong_served == 0`, `0` cross-student leakage, `llama-server` workers bounded (`≤ 1` default), clean recovery |

---

## 3. Exact Inventory of Supported `HYBRID_ROUTE_MODE` Values (`backend/app/main.py`)

No redundant route modes are added; all 8 existing values in `HYBRID_ROUTE_MODES` map cleanly:

| `HYBRID_ROUTE_MODE` | Group | Extraction Chain | External AI Calls | Purpose & Cutover Target |
|---|---|---|---:|---|
| **`local-only-scoped`** | `LOCAL_ONLY_HYBRID_MODES` | Parser / Lowering -> `v4` Normalizer (when needed) -> `AxoV9` (`V9_CLOSURE_MODE`) -> `Source Gate` -> `Kernel /24` | **0** | **Recommended True Local-Only Source Default:** works without `GEMINI_API_KEY` or Internet; attaches `local_ai_ux`; blocks cloud image OCR (`503 LOCAL_ONLY_CLOUD_VISION_DISABLED`) while keeping PDF text & DOCX OMML local |
| `offline-lab` | `LOCAL_ONLY_HYBRID_MODES` | Same `/9` local chain (`mode_tag="offline-lab"`) | **0** | Internal offline lab alias (distinct cache `mode_tag`) |
| `local-only-general` | `LOCAL_ONLY_HYBRID_MODES` | Same `/9` local chain; gated by `AXO_ALLOW_GENERAL_LOCAL_CUTOVER=1` (`503 LOCAL_ONLY_GENERAL_NOT_APPROVED` otherwise) | **0** | Explicitly gated general-local research toggle |
| `local-slm` | `LOCAL_ONLY_HYBRID_MODES` | Legacy `/5` local SLM chain (`AxoV7` `finetuned` default) | **0** | Legacy `V7` local compatibility |
| `local-first` | Hybrid fallback | Full local `/9` chain first -> falls back to Gemini `typed-fact-next/2` if `ALLOW_LIVE_AI=1` and `GEMINI_API_KEY` present (`MISSING_API_KEY`/`LIVE_AI_DISABLED` otherwise when unresolved locally) | `0` if solved locally; `1` on fallback | Explicit opt-in hybrid mode when owner chooses cloud fallback for out-of-local-grammar geometry |
| `live` | Explicit legacy cloud | Direct Gemini `typed-fact-next/2` (`LiveHybridRun`) + `VN05_`-guarded `v4` normalizer | `1` per uncached query | Explicit opt-in cloud mode (requires `ALLOW_LIVE_AI=1` and `GEMINI_API_KEY`) |
| `local-shadow` | Explicit cloud + shadow | Authoritative `live` Gemini + non-blocking `/9` local shadow comparison | `1` per uncached query | Shadow comparison diagnostic mode |
| `staging-replay` | Offline deterministic replay | Recorded extraction from `HYBRID_REPLAY_CORPUS` (`REPLAY_STAGING_SIMULATED`) | **0** | Deterministic test/CI replay corpus |
| `off` / unknown | Rejected (`"invalid"`) | Fail-closed HTTP `503` (`INVALID_HYBRID_ROUTE_MODE`, `Cache-Control: no-store`) | **0** | Never rolls back to retired `LLM_ONLY` |
