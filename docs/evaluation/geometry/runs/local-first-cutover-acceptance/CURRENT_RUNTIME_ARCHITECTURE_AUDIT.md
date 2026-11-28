# Current runtime architecture audit — what AXO actually runs

Candidate `feat/axo-coordinated-hybrid-integration` @ `55045940f` (CACHE `159`), read from the code on 2026-11-28 and
confirmed on a booted backend (`/api/health.runtime.hybrid_route`). Module names were not trusted: every step below
was traced from `POST /api/analyze` through the functions it calls.

## 1. Real call graph of `POST /api/analyze`

| # | step | entry (file::function) | contract in → out | runtime switch | model / provider | cache | failure | authority |
|---|---|---|---|---|---|---|---|---|
| 1 | idempotency | `main.py::analyze` → `idempotency.run_once` | header `Idempotency-Key` → replay of a served attempt | — | none | in-process | — | — |
| 2 | usage ledger | `main.py::_analyze_counted` → `accounts/router.py::reserve_analysis_usage` | session → reservation (guest 1 trial, student 15/day, admin ∞) **before** any provider work | — | none | DB row | 503 `USAGE_LEDGER_UNAVAILABLE`, nothing runs | — |
| 3 | request validation + ingestion | `main.py::_analyze_once` → `ingestion/input.py::ingest_to_text` | `AnalyzeBody{input}` → text; `image` refused 400 `IMAGE_DIRECT_UNSUPPORTED` | `HYBRID_ROUTE_MODE` (invalid ⇒ 503) | none for text/document | — | 400 / 503 | — |
| 4 | mode dispatch | `main.py::_analyze_hybrid_route` | text + mode → `plan` with a cache key | `HYBRID_ROUTE_MODE`, `HYBRID_LOCAL_FIRST`, `ALLOW_LIVE_AI`, `AXO_ALLOW_GENERAL_LOCAL_CUTOVER` | — | key built per mode (§3) | 503 `LIVE_AI_DISABLED` / `MISSING_API_KEY` / `LOCAL_ONLY_GENERAL_NOT_APPROVED` | — |
| 5 | cache lookup | `_cache_lookup` + `_served_route_d` | key + `ROUTE_D_CACHE_POLICY` (= `159:route-d` + dyn suffix) → SERVED body or miss | dyn suffix only when construction on | — | SQL `simulation_cache` | non-SERVED row ⇒ miss | — |
| 6 | scope gate | `_ngoai_pham_vi` → `semantic_program/domain_profile.py::detect_domain` | text → in/out of space geometry | — | none | never cached | 200 `GATE_OUT_OF_SCOPE` | deterministic |
| 7a | extraction, `live` (default) | `hybrid_offline.py::LiveHybridRun.run` → `TransportExtractor(live_transport)` | text → `TypedFactNextPayloadV2` | — | **Gemini** `gemini-2.5-flash` | — | 502/503/504 infrastructure | Gemini proposes, Source Gate decides |
| 7b | extraction, `local-only-scoped` / `offline-lab` | `adaptive_input_router.py::route_text_input_local_slm` | text → injection/typo guard → Det parser → (v3 normalizer → Det) → AxoV9 compact schema → grounding validator → payload | `LOCAL_SLM_*` | **AxoV9** (llama.cpp, loopback) | per-text SLM cache in the runtime | refusal codes / 504 `LOCAL_SLM_TIMEOUT` | Model 1 proposes, Source Gate decides |
| 7c | extraction, `local-first` | `LocalFirstHybridRun.run` → `route_text_input` | Det parser → **Gemini** fallback on partial parse | `ALLOW_LIVE_AI`, key | parser, then Gemini | — | `MISSING_API_KEY` refusal without key | — |
| 8 | Source Gate + bridge | `run_hybrid_offline` → `function_route` → `typed_fact_next_bridge.py::bridge_v2` → `registry.py::kiem_nguon` | payload + source text → FactGraph or refusal (`AMBIGUOUS_FACT`, `UNGROUNDED_VALUE`, …) | — | none | — | refusal, never cached | **deterministic** |
| 9 | Hybrid solver | `planner.py` → `engine.py` → `simulation/geometry/*` + `certificates.py` | FactGraph → exact result (Fraction/Radical, Gram metric) | — | none | — | refusal | **Exact Kernel — the answer authority** |
| 10 | dynamic construction (optional) | `adapter4_route.py::route_v4` → `construction/integration.py::verified_construction_for_served_result` → admission → `worker_pool` (process) → planner R1+O2 → L0–L4 → comparator `/2` | the SAME verified payload + Hybrid result → attached plans iff `EQUIVALENT` | `AXO_DYNAMIC_CONSTRUCTION_MODE` (default **off**), `AXO_CONSTRUCTION_EXECUTION` (`process`), `AXO_CONSTRUCTION_SEARCH_ENGINE` (`optimized`), `AXO_MODEL2_ADVISOR_MODE` (`off`) | none (Model 2 only if advisor mode set) | transient skips ⇒ not cached | skip, Hybrid result unchanged | adds steps only; never changes the answer |
| 11 | response adapter | `adapter4_route.py::build_adapter4_response`, `semantic_program/route.py::verify_and_compile` | result → envelope `hybrid-route-d-simulation/4` + Scene3D | — | none | SERVED stored (step 5 key) | — | — |
| 12 | provenance / UX tags | `build_verified_input_provenance`, `build_local_ai_ux_descriptor` | — | local-only adds `local_ai_ux` | — | — | — | — |

Image input never enters this graph: photos go to `POST /api/image/extract` or `POST /api/input/prepare` (cloud vision,
or the local OCR route + student confirmation), and only the confirmed **text** is sent to `/api/analyze`.

## 2. Runtime modes that exist (no new names introduced)

`HYBRID_ROUTE_MODES` in `main.py`: `live` · `staging-replay` · `local-first` · `local-slm` · `offline-lab` ·
`local-shadow` · `local-only-scoped` · `local-only-general`. `LOCAL_ONLY_HYBRID_MODES` = `local-slm`, `offline-lab`,
`local-only-scoped`, `local-only-general`.

| mode | extraction | Gemini call possible | Model 1 called | notes |
|---|---|---|---|---|
| `live` (**default**: unset/empty) | Gemini | yes | no | `HYBRID_LOCAL_FIRST=1` turns it into `local-first` |
| `local-first` | parser → Gemini | yes | **no** | the name promises local-first but Model 1 is never called (§3) |
| `local-shadow` | Gemini authoritative + AxoV9 shadow | yes | yes (not used for the answer) | |
| `local-only-scoped` | parser → v3 → parser → AxoV9 | **no** (key forced `None`) | when the parser is not enough | target flow of the task, already implemented |
| `offline-lab` | same as `local-only-scoped` | no | yes | only the cache-identity tag differs |
| `local-only-general` | same | no | yes | 503 unless `AXO_ALLOW_GENERAL_LOCAL_CUTOVER=1` |
| `local-slm` | parser → AxoV7 (older strategy) | no | yes | legacy local mode |
| `staging-replay` | recorded payloads | no | no | integration test only — **not** Model 1 evidence |

Defaults with no environment: `live`, `ALLOW_LIVE_AI` treated as on, construction `off`, Model 2 `off`, construction
routes `off` (404), worker pool not spawned. Behaviour under the conditions the task lists:

| condition | `live` (default) | `local-only-scoped` |
|---|---|---|
| no Gemini key | 503 `MISSING_API_KEY` (no answer) | normal; key never read for extraction |
| `ALLOW_LIVE_AI=0` | 503 `LIVE_AI_DISABLED` | normal (it is the documented local contract) |
| local model missing / corrupt | irrelevant | `/api/health.localSlmReady=false`; parser-served problems still served; SLM-needing ones refuse with `LOCAL_SLM_*` (infrastructure, not cached) |
| local model timeout | — | 504 `LOCAL_SLM_TIMEOUT` (route deadline 30 s) |
| external network down | 502/504 infrastructure | no effect |
| parser unsupported | Gemini | AxoV9; if rejected ⇒ refusal with clarification where the code allows |
| Source Gate refusal | refusal | refusal |

## 3. Findings

1. **The default product still depends on Gemini for every new text problem** (`live`).
2. **`local-first` is mis-wired relative to the target architecture**: `LocalFirstHybridRun.run` calls `route_text_input`
   (deterministic parser) and falls straight to Gemini. Model 1 and the v3 normalizer are never used on that mode.
   The full local chain exists only in the local-only modes.
3. **`local-only-scoped` already implements the target text flow** with a deterministic bypass (parser-served problems
   never invoke the SLM) and never reads the key for extraction.
4. **Dynamic construction is mode-agnostic**: the hook sits in `adapter4_route.route_v4`, after the Source Gate, on the
   same verified payload — it runs identically behind parser, AxoV9 or Gemini, never re-extracts, and is off by default.
5. Model 1 (`llama-server`) is started lazily on the first SLM-needing request; the construction pool is pre-spawned.
6. `/api/health.aiAvailable` reflects the local model under local-only modes; `/api/admin/overview` still reports
   `aiConfigured` from the Gemini key only (cosmetic).

## 4. Status matrix

| component | IMPLEMENTED | INTEGRATED (on `/api/analyze`) | TESTED | DEFAULT_ACTIVE | status |
|---|---|---|---|---|---|
| Deterministic parser `/3` | ✔ | ✔ (all local modes; `local-first`) | ✔ | ✘ (default is `live`) | EXPERIMENTAL in product terms |
| Verified normalizer v3 | ✔ | ✔ local-only modes | ✔ | ✘ | EXPERIMENTAL |
| AxoV9 Model 1 | ✔ | ✔ local-only modes | ✔ (exposed + internal; this run's prospective set) | ✘ | EXPERIMENTAL |
| Source Gate / bridge_v2 | ✔ | ✔ every mode | ✔ | ✔ | ACTIVE |
| Hybrid solver / Exact Kernel | ✔ | ✔ | ✔ | ✔ | ACTIVE (answer authority) |
| Dynamic construction (R1+O2, comparator /2) | ✔ | ✔ hook in `route_v4` | ✔ | ✘ (`AXO_DYNAMIC_CONSTRUCTION_MODE=off`) | INTEGRATED_FLAG_OFF |
| Process worker pool + admission | ✔ | ✔ when construction on | ✔ | ✘ (not spawned while off) | INTEGRATED_FLAG_OFF |
| Model 2 V3 policy | ✔ | ✔ advisor hook | ✔ | ✘ | EXPERIMENTAL (`MODEL2_NO_INCREMENTAL_PRODUCT_GAIN`) |
| Direct construction routes | ✔ | n/a | ✔ | ✘ (404) | OFF by design |
| Local OCR route | ✔ | `/api/input/prepare` | ✔ | ✘ | `LOCAL_OCR_DIAGNOSTIC_ONLY` |
| Gemini text extraction | ✔ | ✔ | ✔ | ✔ | ACTIVE (default) |
| Gemini vision | ✔ | ✔ | ✔ | ✔ | ACTIVE (images) |
