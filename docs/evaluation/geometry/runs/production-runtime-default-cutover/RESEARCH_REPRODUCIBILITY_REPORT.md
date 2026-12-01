# Research & Scientific Reproducibility Report — Candidate 162 (`production-runtime-default-cutover`)

**Run ID:** `production-runtime-default-cutover` · **Branch:** `feat/axo-coordinated-hybrid-integration`  
**Candidate 162 Subject Commit:** `1a3acf8213d8135dfb067eaa7ad83e6e34706597` (`product_commit = d4c7ff68f36bfbb0799f2300bb5d92144fd0497c`, `150` files, `tree_hash = 3e7b6cd9e08d9fccd09195b37c764166cdbb5038ecc5e3d9b1e4f28be0dc26a7`)

---

## 1. Model 2 Scientific Handoff (§XIII.22 — `MODEL2_DEFAULT_BLOCKED`)

Model 2 (`axo-construction-policy-v3_s1`, `SHA-256 = e3a7f42ae956595a908219610df177cb98fd0eb327842786c73da92b67b442fa`) is preserved completely intact in source (`backend/app/simulation/construction/policy.py`), container image (`wt3-p13-backend:model1`), and opt-in runtime (`AXO_MODEL2_ADVISOR_MODE=trained_policy`), while `AXO_MODEL2_ADVISOR_MODE=off` (Optimized M0) remains the default:

- **When Learned Policy Helps vs Deterministic M0:** Across offline search-expansion metrics (`dev2`, `test3`), policy guidance reduces expansions to first plan on deep/obscure triangle-family configurations (`V2_k8` D2 `policy_calls` reduced `200 -> 31`). Conversely, M0 (`structural` guard R1 + operator memo O2) already solves `213/222` `D2` product problems directly (`p50 = 4.284–4.447 ms`, `test4 p50 = 4.854 ms`), leaving zero latency slack for feature extraction or linear scoring.
- **Warmup (`k`), Controller Overhead & `first_plan_only`:** Under `O1+O2_k8+O3`, skipping policy scoring during the first `k=8` M0 expansions sharply cuts `policy_calls`, yet wrapper bookkeeping and feature assembly on remaining calls plus full `first-plan -> M0 continuation` degrade D2 product median latency (`p50_ratio = 1.1373–1.1794 > 1.05`). Removing `restart` on exhaustion is unsafe because `1` problem in `test4` (`N=119`) and `3` in `dev2` required M0 restart to recover completeness (`0` lost plans, `0` mismatches, `100%` L0–L4 across every arm).
- **Shared Operator Memo (`O3`):** Carrying the verified `execute_operator` memo into M0 restarts raised dev2 memo hits (`4911 -> 5524` in `7a3243510`) and is preserved in production search engines (`DEFAULT_SEARCH_ENGINE="optimized"`).
- **Multi-Plan Workload Effect (`max_plans=3`):** Product `/api/analyze` attaches up to `3` verified alternative plans synchronously. On multi-plan cases (`P3T17`, `P3W07`, `P3W08`, `P3G11`), guided continuation executes repeated policy calls (`31` calls/pass in `V2_k8`), worsening `D2 p95_ratio` (`1.0874–1.1782 > 1.05`) and `test4` full-bundle `p95_ratio` (`1.0749`).
- **Corrective Learning Attribution (`V3` vs `V4`):** Confirmatory `MODEL2_CONFIRMATORY_EVALUATION.json` (selection committed `cf220cd82` before opening one-shot `test4` [`acdb3d53...`]) explicitly separates `V3 -> V4` corrective training deltas from deployed `v3_s1` weights and does **not** credit `V4` for `v3_s1` behavior.
- **Negative Research Verdict Kept Honest:** `D2` product non-inferiority failed across all `V2_k*` arms and `test4` full-bundle superiority failed (`p50_ratio 1.0326–1.1363`, `p95_ratio 1.0103–1.0749`). Model 2 stays research opt-in (`MODEL2_DEFAULT_BLOCKED`).

---

## 2. Dynamic Construction M0 Default Cutover (Profile B Authorized)

- **Gate & Evidence:** `DYNAMIC_CONSTRUCTION_DEFAULT_ACCEPTANCE.json` (`133/133` eligible Linux P4 IP-3 `EQUIVALENT`, `7` ratio-goal excluded per rule) + Stage 2 Targeted Live (`26/26` selected `EQUIVALENT`, `35/35` constructible `EQUIVALENT`, `35/40` polyhedral local positives with `5` cleanly skipped non-transiently, `2/2` live-Gemini-served smoke `EQUIVALENT`) + Candidate 162 Linux P4 (`133/133 EQUIVALENT`, `23` multi-plan) + Worker fault/overload/SIGKILL isolation + `16/16` Playwright E2E.
- **Latency Trade-Off:** Enabling `AXO_DYNAMIC_CONSTRUCTION_MODE=experimental` synchronously adds M0 multi-plan (`max_plans=3`) search + process-pool IPC: Parser+DC p95 = `549.5 ms` Linux P4 (budget `<= 750 ms`) and `847.001 ms` Windows (`<= 850 ms`); Model1+DC p95 = `4,164.2 ms` Linux P4 (`<= 11,000 ms`) and `7,674.856 ms` Windows (`<= 10,000 ms`). Historical DC-off parser-only `500 ms` gate (`144.96 ms` Linux P4 / `154.61 ms` Windows) remains preserved and unedited.

---

## 3. Model 1 Linux P4 Runtime & Targeted Live Gemini Fallback Gap

- **Model 1 Artifact & Container Profile:** `Qwen3-0.6B-AxoV9-Q4_K_M.gguf` (`73f1484b...`) + `llama.cpp b12470 ubuntu-x64` (`84a3de67...`) verified on `--cpus=4 --memory=4g`, `LOCAL_SLM_THREADS=4` (`1222.5 MiB` peak, `0` netguard entries). Note: `2 vCPU` (`p2-t2`) failed (`10,566.8 ms > 10s`, `4/20` 503).
- **Targeted Live Acceptance (`25` logical / `25` HTTP calls, `$0.131947 USD`):**
  - Manifest v2 (`SHA-256 = 50aaba64...`): `20/20` `local_parser`, `20/20` `model1_slm`, `20/20` `negative_adversarial`, `0` true wrong-served across all `83` requests (`corrections/targeted_live_zero_wrong_served_accounting.json` documents runner line 935 fix).
  - **Root Cause of `natural_gemini_fallback` `0/20` Failure (Verified in Code, Untouched in Candidate 162):** `GOAL_TARGET_ALTERNATIVES` (`backend/app/simulation/geometry_functions/typed_fact_next.py:219-253`) allows `['solid_id']` ONLY for `'volume'`, omitting `['solid_id']` from `'radius'`, `'lateral_area'`, and `'area'` (which accept `['solid']`), whereas `TYPED_FACT_NEXT_SYSTEM_INSTRUCTION` (`typed_fact_next_extraction.py:125-131`) instructs `target=['solid_id=s1']` for volume without distinguishing curved/sphere targets, yielding `INVALID_MATH_GOAL` (×15) and `BRIDGE_UNSUPPORTED_CURVED` (×4) plus `UNGROUNDED_VALUE` (×1). Under pre-registered thresholds (`>= 75%` fallback recovery, `>= 95%` integrated positive, `3/3` live smoke), `HYBRID_ROUTE_MODE` remains `"live"` default on WT3 (`local-first` remains verified opt-in on 4 vCPU).

---

## 4. Authoritative Candidate 162 Freeze & Full T3 Verification

- **Freeze (`2198cbfaf` -> `1a3acf821`):** `EVALUATION_CANDIDATE.json` (`150` files, `3e7b6cd9e08d9fcc...`, `CACHE_VERSION=162`), `cache_identity.lock.json` (`f6d48835...`), `pending_template_refresh.json` (`3` C21 templates `PENDING_OWNER_DECISION`).
- **Clean Detached Full T3 (`verify-c162-t3` at `1a3acf821`):** `FULL_PRODUCT_GATE_PASS` (`2343.8s`, `exit 0`): `15,688` backend pytest passed (`0` failed, `8` skipped, `9` deselected, `14` xfailed), `196` files / `2,329` Vitest passed (`0` failed), `npm run build` PASS (`5.4s`), demo `5/5 + 1/1` (`0.6s`), crash surface `6/6` (`0` uncaught 500s, `0.4s`).
