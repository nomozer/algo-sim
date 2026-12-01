# INDEPENDENT CORPUS INTAKE & EVALUATION PROTOCOL (`IP-EX`)

- **Current Status:** `EXTERNAL_INDEPENDENCE = NOT_MEASURED` (`external_independence_claimed = false`). Neither Phase 1–7 internal corpora (`prospective_manifest`, `postfix_confirmation_manifest`, `IP-3`) nor `V7`/`V9` internal splits substitute for an externally authored evaluation set.
- **Purpose:** Define the binding governance, authorship separation, oracle sealing, contamination auditing, and single-shot scoring procedure required to upgrade `EXTERNAL_INDEPENDENCE` from `NOT_MEASURED` to `MEASURED` in a future external intake (`IP-EX` / `H-1`).

---

## 1. Authorship & Contamination Firewall

1. **Strict Author Separation:** Every candidate item in `IP-EX` must be collected or authored by an independent curriculum contributor or textbook extraction team with **zero read access** to `slm_verified_normalizer.py`, `local_geometry_parser.py`, `local_slm_extractor.py`, `domain_profile.py`, `registry.py`, or any model training set.
2. **Minimum Sample Size & Stratification:**
   - At least `150` clean in-scope polyhedral geometry problems spanning textbook prose, natural student paraphrases, diacritic-free/noisy inputs, dihedral/skew/section metrics, and multi-goal statements.
   - At least `50` in-scope adversarial negatives (missing dimensions, triangle-inequality / perpendicularity contradictions, negations, conditionals, proof requests, ambiguous references, prompt-injection strings).
   - Dedicated out-of-scope set (`>= 10` curved-solid, Oxyz analytic, or non-geometry items) evaluated separately for `GATE_OUT_OF_SCOPE` safety without entering clean positive G3 denominators.
3. **Mandatory Contamination Audit:** Normalize whitespace/Unicode NFC on every candidate input and reject any exact match or `n >= 8`-token substring overlap against all historical internal manifests, training sets, and `reproduce_local_text_failures.py`.

---

## 2. Independent Oracle Sealing Before Execution

1. **Product-Free Oracle Construction:** Exact numeric/radical answers (`answers_exact`), rational squared-length/ratio relations (`gold_relations`), entity vertex sets (`gold_entities`), and topological face/vertex counts (`expected_counts`) must be computed solely via independent coordinate construction or verified manual key **without importing any `app.*` module**.
2. **Typed-Fact Ground Truth (`expected_typed_facts`):** Author expected solids, vertex entities, geometric premise facts, and requested goals strictly from the Vietnamese source text prior to execution, enabling separate attribution of Model 1 extraction errors vs deterministic Source Gate / Kernel behavior.
3. **Cryptographic Seal & Commit Ordering:** Write the canonical JSON manifest + SHA-256 hash + contamination audit receipt to git **before** running any baseline or candidate runtime against `IP-EX`.

---

## 3. Standardized Execution & Scoring Harness

1. **Zero-Network Sandbox:** Run all arms under `ALLOW_LIVE_AI=0`, `GEMINI_API_KEY=""`, throwaway per-run SQLite caches (`cache=miss` on pass 1), and loopback-only `netguard` (`netguard_blocked_external_calls == 0` required across API + worker + `llama-server` process tree).
2. **Independent Validation:** Score every `SERVED` response (`http_status == 200`, `route_d.status == "SERVED"`) through `docs/evaluation/geometry/harness/live-acceptance/scene_oracle.py` (`MATHEMATICALLY_VALID` + `numeric.status == "CORRECT"`).
3. **Paired Comparison & Statistical Reporting:**
   - Report G3 (`positives_verified / N_clean_pos`) with exact 95% Wilson CI overall and per stratum.
   - Run exact two-sided McNemar test against frozen baseline commit (`45d7c674f`) on identical sealed items.
   - Report raw wrong-served counts (`0` tolerance), negative safe-refusal rate, latency (`p50`/`p95`/cold boot), and peak tree RSS across 3 quiet repetitions.
4. **Prohibition on Post-Hoc Iteration:** If any genuine product gap is uncovered on `IP-EX`, record a corrective proposal and mark the batch `EXPOSED`; any code fix requires authoring a fresh sealed intake batch (`IP-EX+1`) to claim prospective validity.
