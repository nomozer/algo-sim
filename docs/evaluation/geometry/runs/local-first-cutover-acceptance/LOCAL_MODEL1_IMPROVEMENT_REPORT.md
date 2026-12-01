# Local Model 1 — failure attribution, fix, and post-fix confirmation

Everything below is Tier D: raw Vietnamese text → real `POST /api/analyze` on a freshly booted backend,
`HYBRID_ROUTE_MODE=local-only-scoped`, no Gemini key, `ALLOW_LIVE_AI=0`, netguard on, every first pass a cache miss,
scored by the independent `scene_oracle.py` against coordinates-derived gold (see the preregistration).

## 1. Baseline on the preregistered first set (candidate `55045940f`)

Two attempts (attempt 1's summary step crashed after all cases ran; its per-case lines were kept; attempt 2 is the
recorded result `results/tier_d_http_dyn_off.json`). Both attempts gave the **same 27 failures**.

| | full set | clean subset |
|---|---|---|
| positives verified | 93 / 120 (77.5 %) | 76 / 101 (75.2 %) |
| wrong-served | 0 | 0 |
| negatives safely refused | 40 / 40 | 38 / 38 |
| Model 1 invoked (positives) / verified | 31 / 6 | — |

## 2. Attribution (`LOCAL_MODEL1_FAILURE_ATTRIBUTION.json`)

Per case, the raw AxoV9 output, its grounding verdict and the Source Gate verdict were captured
(`tools` diagnostic, 0 external calls):

- Model 1 produced a **grounded, lowered payload in 21 of the 25** cases it was asked; the **Source Gate refused**
  all 21, because their wording is outside the role grammar the gate verifies facts against. 4 were rejected by the
  model's own grounding validator; 2 never reached extraction (scope gate).
- Classes: 9 Vietnamese lexical variation (request leads, openers), 7 normalization (elliptical shapes, missing
  spaces), 7 parser coverage (edge forms, goal lists), 2 routing (scope gate: repeated spaces, bare "lập phương"),
  2 Source Gate limitation (redundant clauses it cannot read).
- **0 Model 1 capability gaps.** Under R0 the model can serve nothing the deterministic reader cannot verify, so the
  coverage of the local route is decided by the normalizer + parser + gate grammar, not by the weights.
- Decision: **no retraining** (`RETAIN_AXOV9`, 0 training iterations, as preregistered).

## 3. Fix (`7a2aa8411`)

`backend/app/ai/slm_verified_normalizer.py` (v3) and `backend/app/simulation/semantic_program/domain_profile.py`:

- elliptical base shapes (`đáy vuông`, `đáy đều`, `đáy hình vuông ABCD …`), edge forms (`tứ diện đều ABCD cạnh x`,
  `cạnh bên x`, `(cạnh bằng x)`), request leads (`tính giùm … biết`, `mình muốn/cần tính`, `Hỏi: … bằng bao nhiêu`,
  `… là bao nhiêu?`), bare segment goal lists, solid declared without `Cho`, `mặt (XYZ)`, `⊥ đáy`, missing `với`,
  spacing after separators, trailing `!!`;
- existing rules widened, not duplicated: question-first `VN17` (boxes, cubes, a bare segment asked first), opener
  list, and a **rule-order bug** in the bare-volume rule (case-sensitive `Tính` missed lowercase projected text);
- scope gate: whitespace-insensitive phrase matching; bare `lập phương ABCD.A'B'C'D'`.

Every rule goes through the existing guards: sentence polarity (conditional / negation / yes-no / proof), unique
solid for base binding, entity conservation, quantity conservation. New tests `test_local_first_short_forms.py`
(23) are **red on the previous code (18/23)**; related suites: 2,556 passed; 5 failed = 4 expected freeze / lock
guards (the Model 1 fingerprint moved) + 1 timing-sensitive test that drives the real AxoV9 with a 10 s deadline
(passes alone, cold and warm).

Effect on the first set (now **EXPOSED_REGRESSION**): see `results/exposed_tier_d_http_dyn_off.json`.

## 4. Post-fix confirmation on a fresh set (`7a2aa8411`, `results/postfix_tier_d_http_dyn_off.json`)

Written after the fix and before any run of it (commit `4a4263d96`), 80 + 24, several phrasings outside the rules.

| | full set | clean primary (65 + 21) |
|---|---|---|
| positives verified | **69 / 80 (86.3 %)**, Wilson 95 % [0.770, 0.921] | **56 / 65 (86.2 %)**, [0.757, 0.925] |
| wrong-served | **0** | 0 |
| negatives safely refused | **24 / 24** | 21 / 21 |
| external provider calls | **0** (netguard 0, non-loopback TCP 0, reported 0) | |
| Model 1 invoked / verified (positives) | 8 / 2 | |

By stratum: textbook 8/8, teacher 8/8, multi-goal 7/7, diacritic-free 9/10, incidence 9/10, novel topology 9/10,
multi-clause 6/7, **student-natural 13/20**. The 11 misses are all safe refusals: bare `hộp chữ nhật …` and
`chóp tứ giác đều S.ABCD …` at the scope gate, `mình muốn tính` read as a conditional by the Source Gate, value
quotes the gate cannot bind, and one `MISSING_DIMENSION`.

**G3 (≥ 0.95 correct-served) fails.** The fix generalizes to fresh wording (86 % vs 75–78 % before, different sets,
not a paired comparison), but colloquial student phrasing is still the open gap.

## 5. Latency (host i5-11400H, warm, cache miss)

| route | first set (`55045940f`) | post-fix set (`7a2aa8411`) |
|---|---|---|
| parser-only, p50 / p95 | 162 / 287 ms | 200 / 432 ms |
| Model-1-required, p50 / p95 / max | 5.7 / 10.6 / 14.5 s | 9.7 / 16.7 / 17.4 s (n = 8) |
| cached (pass 2), p95 | 79–103 ms | 111–178 ms |
| first Model-1 request after boot (cold) | 7.9 s | 15.3 s |

~97 % of a Model-1 request is AxoV9 inference (`typed_fact_ai_ms`); Hybrid ≤ 51 ms. The default `compact_clause`
strategy can make more than one model call per problem. **Model-1 latency gate (p95 ≤ 10 s) fails**; a pre-warm was
considered and not added (it would change one request per boot). Inference optimisation was not attempted: the
accuracy gate already rules out the default cutover, and quantization / model changes are out of scope.
