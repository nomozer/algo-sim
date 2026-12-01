# Transitional local-first — fallback acceptance preregistration and live-provider authorization request

Run `production-runtime-default-cutover`, Phase F. Written before any live provider call. **No Gemini call has been made
or is authorized**: `ALLOW_LIVE_AI=0` everywhere until the owner answers the request in §5 explicitly.

## 1. Two separate decisions
| decision | route | binding gate |
|---|---|---|
| D — full local-only replacement | parser → normalizer v4 → parser → Model 1 → grounding → Source Gate, **no provider** | G3 ≥ 0.95 clean positives (unchanged; IP-3 106/140 = 0.757 ⇒ FAIL today) |
| B — transitional local-first | same local chain, then **one** controlled Gemini fallback only for capability / verification gaps or `LOCAL_SLM_*` runtime faults, never for missing data, contradictions, security refusals or out-of-scope | §3 below; G3 is not required |

Vision/image routes keep Gemini; neither decision is a "full Gemini replacement".

## 2. Arms (same corpus, same scorer, run order interleaved by case)
- **A** live Gemini baseline (`HYBRID_ROUTE_MODE=live`).
- **B** local-only (`local-only-scoped`, provider impossible).
- **C** transitional local-first (`local-first`, `ALLOW_LIVE_AI=1`, key present), Dynamic Construction `experimental`
  (Dynamic Construction never changes the Hybrid answer — answer identity off/experimental is already verified — so C
  also yields arm D "local-first + Dynamic Construction"; the construction fields are scored separately).

Corpus: IP-3 (140 positives, 44 negatives, 4 out-of-scope; frozen manifest SHA-256 `05bc50c5…`) plus 6 provider-fault
probes per arm run with a fake transport (timeout, 5xx, malformed JSON) — the fault probes never reach the network.
Scoring = the independent `scene_oracle.py` (Gemini is never ground truth); wrong-served = served and not
mathematically valid, or a negative served.

## 3. Local-first default gates (all required; locked now)
1. 0 observed wrong-served in C.
2. Correct-served(C) ≥ correct-served(A) − 2 percentage points (non-inferiority margin, absolute, on the 140 positives).
3. Provider calls(C) ≤ 50 % of provider calls(A) on the same corpus (real reduction, counted at the transport).
4. Fallback latency: p95 of C's fallback cases ≤ p95(A) + 10 s (the Model 1 warm budget); p95 of C's locally served
   cases ≤ the HTTP gates (parser 500 ms, Model 1 10 s).
5. Linux Model 1 actual inference PASS on the deployment profile (`LINUX_MODEL1_RUNTIME_ACCEPTANCE.json`).
6. 0 fallback for missing data / contradictions / security / out-of-scope (counted per refusal class).
7. Cache isolation (live-generated rows never served as local evidence; transient failures not cached) and rollback
   (`HYBRID_ROUTE_MODE=live`) verified.
Any failure ⇒ keep `live`, record `LOCAL_FIRST_DEFAULT_CANDIDATE_READY` or `BLOCKED` with the failing gate.

Already verified offline (Phase 5/12 evidence, fake transport): fallback matrix a–k, single provider call per request,
no provider call when `ALLOW_LIVE_AI=0`, 200 REFUSED vs 503 `LIVE_AI_DISABLED` compatibility. Not yet verified: real
provider behaviour, latency and cost — this is what the live run measures.

## 4. Live budget (proposal, for §5)
| item | value |
|---|---|
| model | `gemini-2.5-flash` (code default, `GEMINI_MODEL` unset) |
| requests | A: 188 · C: ≤ 188 (fallback only on gaps; expected ≈ 40–70 provider requests) |
| provider attempts (incl. transient retries, `MAX_ATTEMPTS=4`) | hard cap **1 000** for the whole experiment |
| output tokens per call | ≤ 8 192 (`MAX_OUTPUT_TOKENS`) |
| estimated cost | ≈ US$1.5–3 typical; worst case at the attempt cap ≈ US$23 (input US$0.30/M, output US$2.50/M, list price) |
| hard spend limit | **US$25**; the runner stops at the attempt cap or on any sign of the limit |
| retries | transient 429/5xx only, existing backoff, no manual re-runs of a failed arm without a new authorization |
| stop conditions | any wrong-served in C; attempt cap; 3 consecutive auth/quota errors; owner stop |
| data | IP-3 problem texts only (synthetic, no personal data); no logs of raw model output in the repo |
| routes | `POST /api/analyze` text only (no image/scan calls) |

## 5. Authorization request (one request for this experiment)
Approve or reject: run arms A and C once on the IP-3 corpus with `gemini-2.5-flash`, hard caps 1 000 provider attempts
and US$25, a key supplied through the environment only (never written to disk or reports). Until approved:
`GEMINI_LIVE_AUTHORIZATION=NOT_GRANTED`, `GEMINI_LIVE_COMPARISON=NOT_MEASURED`, `LOCAL_FIRST_DEFAULT_ACTIVE=NO`.
