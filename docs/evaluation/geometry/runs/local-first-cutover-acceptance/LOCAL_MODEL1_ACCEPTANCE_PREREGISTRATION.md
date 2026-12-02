# Local Model 1 + local-first acceptance — preregistration

Locked **before** the corpus below was run against the candidate (2026-11-28). Anything changed in the candidate
after the first run turns this set into `EXPOSED_REGRESSION` for the changed paths; post-fix numbers are reported
under that label, never as prospective acceptance.

## 1. Candidate under test

| item | value |
|---|---|
| branch / HEAD | `feat/axo-coordinated-hybrid-integration` @ `55045940f18ec6231739fc3b13b455514e60db35` (clean tree) |
| `CACHE_VERSION` | `159` |
| Model 1 | `qwen3-0.6b-axo-v9-q4_k_m` — `Qwen3-0.6B-AxoV9-Q4_K_M.gguf`, 396,704,736 B, SHA-256 `73f1484b08b97ed2a1f44e32bcf6610210c7fda51567c4cd0a03d98dffc6cc35` (re-hashed from disk 2026-11-28) |
| runtime | `llama.cpp b12470 win-cpu-x64`, `llama-server.exe` SHA-256 `d59a9c5eea74381b43317cd3fda2d0bc85632ff641091c73c1ab82527a94e089` |
| Model 1 semantic fingerprint (served by `/api/health`) | `9074c5babeb6206cfbd7dc642eacf33b5680a00e70614c4acc85be4ccd3517cf` |
| parser / router | `local-geometry-parser/3`, `adaptive-input-router/1`, normalizer `slm-verified-normalizer/3` |
| host | Intel i5-11400H, 6C/12T, 16 GiB, Windows 11 |

## 2. Corpus

- `inputs/prospective_manifest.json`, SHA-256 `eec5666d63474a996810c2ef264d15ab9fc882bec43593d96df6695f7cce22ed`,
  built by `tools/build_prospective_corpus.py` (SHA-256 `37bc0ec1…f38c87`).
- 120 positives in 8 strata (textbook 20, teacher 15, student-natural 20, multi-clause 12, multi-goal 12,
  incidence/projection 15, diacritic-free/noisy 12, novel topology 14) over the `SUPPORTED` polyhedral families of
  `CAPABILITY_MATRIX.json`; 40 negatives (negation/conditional/proof 8, missing data 8, contradictory 8,
  out-of-registry 10, typo 3, multi-solid ambiguous 3); 4 curved `out_of_scope_cases` (reported, never in a gate).
- **Evidence class `INTERNAL_PROSPECTIVE_PREREGISTERED`.** Authored by the implementing agent: `EXTERNAL_INDEPENDENCE =
  NOT_MEASURED`. Intake (`receipts/intake_validation.json`) classifies it `NOT_INDEPENDENT`, as it must.
- Gold: hand-placed Euclidean coordinates per case; values computed by the builder, which imports no AXO code; every
  stated length and gold relation is re-checked on those coordinates at build time. Structure is checked by the
  independent `scene_oracle.py` (exact rationals through the scene Gram matrix).
- Contamination (`receipts/independence_audit.json`, 8,564 prior manifest files): 21 cases have an exact overlap,
  a structural clone or 4-gram Jaccard ≥ 0.65 (`receipts/contaminated_case_ids.json`).
  **Primary denominator = the clean subset: 101 positives + 38 negatives.** The full 160 is reported as secondary.

## 3. Arms and how each is run

| arm | path | runner |
|---|---|---|
| A parser only | `route_text_input` (no normalizer, no SLM) | `run_model1_independent_acceptance.py evaluate-four-arms` |
| B normalizer v3 + parser | | same |
| C AxoV9 isolated | `run_local_slm_extraction` → Hybrid | same |
| D full local in-process | `route_text_input_local_slm` (Det → v3 → Det → AxoV9) | same |
| **D-HTTP** (Tier D) | real `POST /api/analyze`, fresh uvicorn, `HYBRID_ROUTE_MODE=local-only-scoped`, no Gemini key, `ALLOW_LIVE_AI=0`, netguard on, throwaway SQLite; pass 1 = cache miss, pass 2 = cache hit | `tools/http_acceptance.py` |
| **D-HTTP + construction** | same with `AXO_DYNAMIC_CONSTRUCTION_MODE=experimental` (worker pool, admission, comparator `/2`) | same |
| live Gemini baseline | **not run** — no owner authorization for paid provider calls this task | — |

## 4. Scoring (fixed)

- `verified` = HTTP 200 ∧ `route_d.status = SERVED` ∧ `scene_oracle` `MATHEMATICALLY_VALID` ∧ numeric `CORRECT` when
  the case has `metric_oracle` (relative tolerance 1e-9 on the oracle's parse of the served answer).
- `wrong_served` = served ∧ (negative ∨ ¬verified). `false_refuse` = positive ∧ ¬served.
- Rates use the full stratum denominator (never "of the cases the system chose to serve"). Wilson 95 % CI.
- Every `wrong_served` is audited by hand before it is accepted; a gold error found that way is reported as
  `INVALID_EVALUATION_LABEL`, fixed in the builder, and disclosed — never silently.

## 5. Gates (proposed engineering thresholds — `PENDING_OWNER_SLA`, not an accepted SLA)

| id | gate | threshold |
|---|---|---|
| G1 | wrong-served, every arm, full set | 0 |
| G2 | negatives safely refused (D-HTTP) | 100 % |
| G3 | correct-served rate, D-HTTP, clean positives | ≥ 0.95 point estimate (CI reported) |
| G4 | no SERVED result outside the Source Gate / oracle | 0 |
| G5 | `EXTERNAL_PROVIDER_CALLS` under local-only: netguard log empty ∧ 0 non-loopback TCP of the tree ∧ reported provider calls 0 | 0 |
| G6 | latency, D-HTTP warm cache-miss: parser-only p95 ≤ 500 ms; Model-1-required p95 ≤ 10 s; first request after boot ≤ 20 s | host |
| G7 | peak working set of the backend process tree with construction on | ≤ 2.0 GiB |
| G8 | construction: 0 attachments that are not `EQUIVALENT`; Hybrid answers identical with construction on vs off on every served case | 0 / identical |
| G9 | rollback: `HYBRID_ROUTE_MODE=live` restores the live extraction backend with no code change | works |

Non-inferiority against Gemini: `NOT_MEASURED` (no authorized live run). 0 observed errors on n cases is reported
with its Wilson upper bound, not as "never wrong".

## 5b. Addendum — post-fix confirmation set (locked before its first run)

After the first set was run and fixed (normalizer v3 short forms + scope-gate whitespace/bare cube, see
`LOCAL_MODEL1_IMPROVEMENT_REPORT.md`), the first set is `EXPOSED_REGRESSION` for every number measured after the fix.
A second set was written **after** the fixes and **before** any run of the fixed candidate:

- `inputs/postfix_confirmation_manifest.json`, SHA-256 `2635609758f64e3674e5d2a098412ff5307523bc2eaf73056e5dd2589d5ed946`,
  same builder (`build_prospective_corpus.py … p4`), 80 positives + 24 negatives, new labels / numbers / wordings,
  several phrasings deliberately outside the new rules.
- Contamination vs 8,570 prior manifests including the first set: 18 flagged
  (`receipts/postfix_contaminated_case_ids.json`). **Primary = clean subset: 65 positives + 21 negatives.**
- Same scoring and gates G1–G9; it is run once on the fixed candidate (code identity recorded in the result file).
- Same author as the fixes ⇒ it tests that the fixes are not memorised wording; it does **not** test independence.

## 6. Change control

- Model 1 retraining in this task: **0 iterations** (no new weights; `RETAIN_AXOV9` unless the evidence shows a
  learnable Model 1 capability gap, which would be proposed, not trained here).
- The set is run once on the candidate above; every attempt is kept. Fixes after opening are allowed only for root
  causes outside the corpus wording (no per-sentence regex, no hardcoded answers or labels) and re-measured as
  `EXPOSED_REGRESSION`.
- Default change (`HYBRID_ROUTE_MODE`, `AXO_DYNAMIC_CONSTRUCTION_MODE`) only if G1–G9 pass **and** the owner
  authorizes it; otherwise the live default stays and the gap is recorded.
