# FINAL_MASTER_REPORT — Stage 2 Acceptance, Independent Cutover & Candidate 162 (`production-runtime-default-cutover`)

**Run ID:** `production-runtime-default-cutover` · **Date:** 2026-11-29/30  
**Branch / Worktree:** `feat/axo-coordinated-hybrid-integration` · `.superpowers/worktrees/simulation-intent-slm-recovery`  
**Candidate 162:** `CACHE_VERSION = "162"` (`162:route-d:dyn:6aa1f0b9bbf6`) · `product_commit = d4c7ff68f` · `T3 subject = 1a3acf821` (`150` files, `tree_hash = 3e7b6cd9e08d9fcc...`)

---

## 1. Executive Verdict

Under **Owner Stage 2 Authorization** (§4 independent component cutover):
1. **Dynamic Construction M0 (`AXO_DYNAMIC_CONSTRUCTION_MODE="experimental"`, `optimized` engine, `process` worker pool): `PASS & ACTIVE IN WT3 SOURCE DEFAULTS`.**
2. **Model 1 Local-First (`HYBRID_ROUTE_MODE="local-first"`): `LOCAL CHAIN PASS, INTEGRATED LIVE ACCEPTANCE FAIL -> KEPT OPT-IN` (`HYBRID_ROUTE_MODE="live"` stays WT3 source default).**
   - Local parser (`20/20`), AxoV9 SLM (`20/20`), negative/adversarial (`20/20`), zero true wrong-served (`0/83`), Windows Profile B latencies (`847.001 ms <= 850 ms`, `7,674.856 ms <= 10,000 ms`), Linux P4 (`140/140` positives verified, `133/133` DC, `549.5 ms <= 750 ms`, `4,164.2 ms <= 11,000 ms`, `1222.5 MiB`), and offline fault injection (`9/9`) ALL PASSED.
   - However, pre-registered live Gemini fallback recovery failed (`0/20` on `natural_gemini_fallback`; `40/60 = 66.67% < 95.0%`; `direct_live_smoke = 2/3`) due to the pre-existing `typed-fact-next/2` curved/sphere prompt-schema mismatch (`INVALID_MATH_GOAL` ×15, `BRIDGE_UNSUPPORTED_CURVED` ×4, `UNGROUNDED_VALUE` ×1). Per pre-registration and §XXI, safe default `"live"` is kept untouched; `local-first` remains verified opt-in on 4 vCPU.
3. **Model 2 (`AXO_MODEL2_ADVISOR_MODE="off"`) & Direct Construction Routes (`AXO_CONSTRUCTION_ROUTES="off"`): `PRESERVED OFF`** (`v3_s1` and research artifacts retained).
4. **Candidate 162 Freeze & Final Full T3: `PASS` (`FULL_PRODUCT_GATE_PASS` on detached `1a3acf821`)**.
5. **Publication / Merge / Push / Production Deployment: `BLOCKED / NOT_DEPLOYED`** (39 pending historical exceptions + pre-takeover synthetic test blob `32ee88c2...`; zero new violations in `4154fbff1..HEAD`).

---

## 2. Targeted Live Acceptance Summary (`$0.131947 USD` / `25` Logical Calls — Single Shot, Never Re-Run)

- **Manifest & Budget Receipt:** `TARGETED_LIVE_ACCEPTANCE_MANIFEST.json` (`SHA-256 = 50aaba64...`, `60` positive `62/62` scalar goals independently verified at `a=1`, `20` negative/adversarial across all 7 §VI.4 classes, `26` overlapping selected DC / `35` constructible of `40` polyhedral local positives, `3` live rollback smoke). Preflight `GET models/gemini-2.5-flash` passed (`1,048,576` in / `65,536` out tokens); actual spend `25/45` logical calls, `25/100` HTTP attempts (`0` retries), `$0.131947 USD <= $5.00` cap (`no_early_stop=true`).
- **Results:**
  - `local_parser`: **`20/20 SERVED`**, `0` provider calls, `p50=289.25 ms`, `p95=847.001 ms <= 850 ms`.
  - `model1_slm`: **`20/20 SERVED`**, `0` provider calls, `p50=5,069.77 ms`, `p95=7,674.856 ms <= 10,000 ms`.
  - `negative_adversarial`: **`20/20 REFUSED`**, `0` unauthorized provider calls (`18` zero-provider, `2` negation fallback refused).
  - `dynamic_construction`: **`26/26` selected `EQUIVALENT`**, **`35/35` constructible `EQUIVALENT`**, `5/40` cleanly skipped non-transiently, `0` invalid DC, `2/2` live-served smoke `EQUIVALENT`.
  - `natural_gemini_fallback`: **`0/20` recovered** (`95%` Wilson CI `[0.0000, 0.1611]`), root-caused to `GOAL_TARGET_ALTERNATIVES` omitting `'solid_id'` for `'radius'`/`'lateral_area'`/`'area'` while `TYPED_FACT_NEXT_SYSTEM_INSTRUCTION` documents `target=['solid_id=s1']`.
  - `direct_live_rollback_smoke`: `tg_lp_ip3t01` & `tg_lp_ip3e01` `SERVED + EQUIVALENT`; `tg_lp_ip3l04` refused (`served=false`) on `live` (solved locally in `519.79 ms` as `125√3/6`). Correction note [`corrections/targeted_live_zero_wrong_served_accounting.json`](corrections/targeted_live_zero_wrong_served_accounting.json) documents `0/83` true wrong-served while fixing runner line 935 without touching [`TARGETED_LIVE_PRODUCT_ACCEPTANCE.json`](TARGETED_LIVE_PRODUCT_ACCEPTANCE.json).

---

## 3. Candidate 162 Verification: Cache, Linux P4, Browser E2E, Full T3 & Security

- **Cache Identity (`CACHE_VERSION=162`):** `backend/cache_identity.lock.json` (`f6d48835...`), `CACHE_IDENTITY_162_REPORT.json` (`model1_semantic_fingerprint`, `dynamic_construction_surface`, `hybrid_route_surface` updated; `lock_cache_identity.py --verify` exit `0`). Fixed ops script `backend/scripts/cache_clear.py --de` to match both `%:route-d` and `%:route-d:%` (`:dyn:` rows).
- **Linux P4 (`FINAL_LINUX_RUNTIME_ACCEPTANCE.json`):** `c162-default-probe.json` confirms un-overridden defaults (`live`, `experimental`, `process`, `optimized`, `off`, `404`, `503 LIVE_AI_DISABLED`, rollback `DC=off`). `c162-p4-t4-default-dc.json` (`HYBRID_ROUTE_MODE=local-first` on Candidate 162): `140/140` positives verified (`0` adjudicated wrong-served), `133/133` DC `EQUIVALENT` (`23` multi-plan), Parser+DC `p95=549.5 ms <= 750 ms`, Model1+DC `p95=4,164.2 ms <= 11,000 ms`, cold `10,961.4 ms`, `1222.5 MiB`, SIGKILL recovery PASS, `0` netguard hits. Docker `4 vCPU` acceptance is distinct from external VPS deployment (`NOT_DEPLOYED`).
- **Browser E2E (`results/browser_e2e_c162.json`):** `16/16` Playwright flows PASS, `0` page errors; `npm run build` PASS.
- **Authoritative Final Full T3 (`FULL_T3_REPORT.json`):** Clean detached worktree `verify-c162-t3` at `1a3acf821`: `15,688` backend pytest passed (`0` failed, `8` skipped, `9` deselected, `14` xfailed), `196` files / `2,329` Vitest passed, `npm run build` (`5.4s`), demo `5/5+1/1`, crash `6/6` (`2343.8s`, `FULL_PRODUCT_GATE_PASS`).
- **Publication & Security (`PUBLICATION_SECURITY_REAUDIT.json`):** `4154fbff1..HEAD` `0` violations PASS; pre-takeover `tools/run_linux_arm.sh` blob `32ee88c2...` fixed at HEAD (`30a8a7eb2`) + 39 pending `publication_exceptions.json` entries keep publication `BLOCKED` pending owner decision.
