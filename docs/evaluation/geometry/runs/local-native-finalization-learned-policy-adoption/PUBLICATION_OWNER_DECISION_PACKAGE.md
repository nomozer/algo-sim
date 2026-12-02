# Publication Owner Decision Package (`local-native-finalization-learned-policy-adoption`)

- **Generated (UTC):** `2026-12-01T11:08:51Z`
- **Campaign:** `LOCAL-NATIVE ARCHITECTURE FINALIZATION & LEARNED CONSTRUCTION POLICY ADOPTION`
- **Current WT3 HEAD:** `e22083487d7b16a0db25f19602408c808df40922` (baseline `6da4aeb10`, Candidate 165 frozen at `584548dc0` / `5f6ffdfa7`)
- **Gate Policy:** Zero auto-approval by automation; zero Git history rewrite; raw secrets redacted (`0` emitted here).
- **Overall Verdict:** **`PUBLICATION_READY = BLOCKED`** (`PENDING_OWNER_DECISION` on historical exceptions and legacy history items).

---

## 1. Boundary Separation: Campaign Range vs HEAD vs Main vs Origin/Main

| Scope | Scanner Command | Objects / Msg Scanned | Violations | Pending Exception Lines | Verdict |
|---|---|---|---:|---:|---|
| **Campaign Changes Only** | `--range 6da4aeb10..HEAD` | `SUMMARY scanned=184 messages=14 violations=0 pending_exception=0 verdict=PASS` | **0** | **0** | **PASS** |
| **Full HEAD Tree** | `--head` | `SUMMARY scanned=35499 messages=0 violations=336 pending_exception=336 verdict=BLOCKED` | 336 | 336 | **BLOCKED** |
| **Cumulative Branch vs `main`** | `--range main..HEAD` | `SUMMARY scanned=1959 messages=178 violations=241 pending_exception=240 verdict=BLOCKED` | 241 | 240 | **BLOCKED** |
| **Cumulative Branch vs `origin/main`** | `--range origin/main..HEAD` | `SUMMARY scanned=1959 messages=178 violations=241 pending_exception=240 verdict=BLOCKED` | 241 | 240 | **BLOCKED** |

> Campaign range cleanliness (`--range 6da4aeb10..HEAD` = PASS) does **not** override `HEAD`, `main..HEAD`, or `origin/main..HEAD` publication blockers.

---

## 2. Classification of 39 Pending Historical Exceptions (`publication_exceptions.json`)

- **Total Registry Entries:** `53` (`14` already approved in branch registry + **`39` `PENDING_OWNER_DECISION`**).
- **`origin/main` Comparison Across the 39 Pending Entries:** `17` already approved on `origin/main` (`07c7a705c` added approvals there without branch rebase), `10` pending identically on `origin/main`, and `12` added on this integration branch line.
- **Distribution Across Required Classes (Automated Classification — Requires Owner Disposition):**

| Classification | Count | Scope Note |
|---|---:|---|
| `REAL_CREDENTIAL` | 0 | Audited without exposing literal content |
| `SYNTHETIC_TEST_CREDENTIAL` | 9 | Audited without exposing literal content |
| `SAFE_PLACEHOLDER` | 0 | Audited without exposing literal content |
| `NON_SECRET_FALSE_POSITIVE` | 29 | Audited without exposing literal content |
| `UNKNOWN_REQUIRES_OWNER` | 1 | Audited without exposing literal content |

### Complete 39-Entry Pending Exception Disposition Ledger

| # | Path | Blob | Rules | Scope | Public on `origin/main` | `origin/main` Status | Classification | Classification Basis |
|---:|---|---|---|---|---|---|---|---|
| 1 | `docs/evaluation/geometry/runs/backend-hybrid-contract-unification/verification/geometry-dir-first-run-before-fixes.log` | `8a515fef0e` | `PY_TRACEBACK` | `HISTORY_ONLY` | `False` | `PENDING_ON_ORIGIN_MAIN` | `NON_SECRET_FALSE_POSITIVE` | Log-only PY_TRACEBACK pattern in historical test/diag log; no credential rules matched |
| 2 | `backend/.env.example` | `fa87951a8d` | `SECRET_ASSIGNMENT` | `LEGACY_TIP_AND_HISTORY` | `True` | `PENDING_ON_ORIGIN_MAIN` | `UNKNOWN_REQUIRES_OWNER` | Historical blob (062191008, on origin/main); matches_host_real_secret=False, placeholder_cues=False; HEAD updated in 18c13ccb1 with 0 findings |
| 3 | `backend/tests/conftest_classroom.py` | `1a16c593f1` | `HARDCODED_PASSWORD` | `LEGACY_TIP_AND_HISTORY` | `True` | `PENDING_ON_ORIGIN_MAIN` | `SYNTHETIC_TEST_CREDENTIAL` | Deterministic test fixture (HARDCODED_PASSWORD); synthetic literal under backend/tests/; matches_host_real_secret=False |
| 4 | `backend/tests/geometry/test_docs_information_architecture.py` | `0fe9b1fd88` | `GOOGLE_API_KEY` | `LEGACY_TIP_AND_HISTORY` | `True` | `PENDING_ON_ORIGIN_MAIN` | `SYNTHETIC_TEST_CREDENTIAL` | Deterministic test fixture (GOOGLE_API_KEY); synthetic literal under backend/tests/; matches_host_real_secret=False |
| 5 | `backend/tests/geometry/test_multicase_benchmark.py` | `454e1f9ae1` | `GOOGLE_API_KEY` | `LEGACY_TIP_AND_HISTORY` | `True` | `PENDING_ON_ORIGIN_MAIN` | `SYNTHETIC_TEST_CREDENTIAL` | Deterministic test fixture (GOOGLE_API_KEY); synthetic literal under backend/tests/; matches_host_real_secret=False |
| 6 | `backend/tests/geometry/test_structured_relation_analyze_live_runner.py` | `59a92e47b7` | `GOOGLE_API_KEY` | `LEGACY_TIP_AND_HISTORY` | `True` | `PENDING_ON_ORIGIN_MAIN` | `SYNTHETIC_TEST_CREDENTIAL` | Deterministic test fixture (GOOGLE_API_KEY); synthetic literal under backend/tests/; matches_host_real_secret=False |
| 7 | `backend/tests/geometry/test_structured_relation_revalidation.py` | `a46e4d510d` | `GOOGLE_API_KEY` | `LEGACY_TIP_AND_HISTORY` | `True` | `PENDING_ON_ORIGIN_MAIN` | `SYNTHETIC_TEST_CREDENTIAL` | Deterministic test fixture (GOOGLE_API_KEY); synthetic literal under backend/tests/; matches_host_real_secret=False |
| 8 | `backend/tests/test_auth_api.py` | `60bbfa275b` | `HARDCODED_PASSWORD` | `LEGACY_TIP_AND_HISTORY` | `True` | `PENDING_ON_ORIGIN_MAIN` | `SYNTHETIC_TEST_CREDENTIAL` | Deterministic test fixture (HARDCODED_PASSWORD); synthetic literal under backend/tests/; matches_host_real_secret=False |
| 9 | `backend/tests/test_curved_acceptance_manifest.py` | `a8143fce1a` | `GOOGLE_API_KEY` | `LEGACY_TIP_AND_HISTORY` | `True` | `PENDING_ON_ORIGIN_MAIN` | `SYNTHETIC_TEST_CREDENTIAL` | Deterministic test fixture (GOOGLE_API_KEY); synthetic literal under backend/tests/; matches_host_real_secret=False |
| 10 | `backend/tests/test_dev_backend_launcher.py` | `5aa9000c86` | `BEARER_TOKEN` | `LEGACY_TIP_AND_HISTORY` | `True` | `PENDING_ON_ORIGIN_MAIN` | `SYNTHETIC_TEST_CREDENTIAL` | Deterministic test fixture (BEARER_TOKEN); synthetic literal under backend/tests/; matches_host_real_secret=False |
| 11 | `docs/evaluation/geometry/photo-problem-to-scene/docker-backend-dev-auto-refresh/SECRET_SCAN.json` | `d2a4702cf8` | `BEARER_TOKEN` | `LEGACY_TIP_AND_HISTORY` | `True` | `OWNER_APPROVED_ON_ORIGIN_MAIN` | `SYNTHETIC_TEST_CREDENTIAL` | Synthetic scan-report artifact (BEARER_TOKEN); placeholder_cues=True; matches_host_real_secret=False |
| 12 | `docs/evaluation/geometry/runs/classroom-band-fit/diagnostics/attempts/a1_9284202d/fixtures_9284202d.log` | `d7292aabe0` | `PY_TRACEBACK` | `LEGACY_TIP_AND_HISTORY` | `True` | `OWNER_APPROVED_ON_ORIGIN_MAIN` | `NON_SECRET_FALSE_POSITIVE` | Log-only PY_TRACEBACK pattern in historical test/diag log; no credential rules matched |
| 13 | `docs/evaluation/geometry/runs/cuboid-final-review/results/logs/PRE_FREEZE_FULL_BACKEND_fac2769e.log` | `a23e7b70d8` | `PY_TRACEBACK` | `LEGACY_TIP_AND_HISTORY` | `True` | `OWNER_APPROVED_ON_ORIGIN_MAIN` | `NON_SECRET_FALSE_POSITIVE` | Log-only PY_TRACEBACK pattern in historical test/diag log; no credential rules matched |
| 14 | `docs/evaluation/geometry/runs/exact-dimensions/diagnostics/attempt2/evidence_fe83c46e.log` | `6df0a514e7` | `PY_TRACEBACK` | `LEGACY_TIP_AND_HISTORY` | `True` | `OWNER_APPROVED_ON_ORIGIN_MAIN` | `NON_SECRET_FALSE_POSITIVE` | Log-only PY_TRACEBACK pattern in historical test/diag log; no credential rules matched |
| 15 | `docs/evaluation/geometry/runs/regular-square-pyramid-w01/diagnostics/logs/PRE_FREEZE_FULL_BACKEND_ad7172ab.log` | `47af91536e` | `PY_TRACEBACK` | `LEGACY_TIP_AND_HISTORY` | `True` | `OWNER_APPROVED_ON_ORIGIN_MAIN` | `NON_SECRET_FALSE_POSITIVE` | Log-only PY_TRACEBACK pattern in historical test/diag log; no credential rules matched |
| 16 | `docs/evaluation/geometry/runs/regular-square-pyramid-w01/diagnostics/logs/PRE_FREEZE_FULL_BACKEND_de5b2331.log` | `ccb887b79d` | `PY_TRACEBACK` | `LEGACY_TIP_AND_HISTORY` | `True` | `OWNER_APPROVED_ON_ORIGIN_MAIN` | `NON_SECRET_FALSE_POSITIVE` | Log-only PY_TRACEBACK pattern in historical test/diag log; no credential rules matched |
| 17 | `docs/evaluation/geometry/runs/regular-square-pyramid-w03/diagnostics/attempts/attempt1_47941832/EVIDENCE_BUILDER_47941832.log` | `20d5ae6808` | `PY_TRACEBACK` | `LEGACY_TIP_AND_HISTORY` | `True` | `OWNER_APPROVED_ON_ORIGIN_MAIN` | `NON_SECRET_FALSE_POSITIVE` | Log-only PY_TRACEBACK pattern in historical test/diag log; no credential rules matched |
| 18 | `docs/evaluation/geometry/runs/regular-square-pyramid-w03/diagnostics/attempts/attempt1_47941832/OCCLUSION_47941832.log` | `02896a3708` | `PY_TRACEBACK` | `LEGACY_TIP_AND_HISTORY` | `True` | `OWNER_APPROVED_ON_ORIGIN_MAIN` | `NON_SECRET_FALSE_POSITIVE` | Log-only PY_TRACEBACK pattern in historical test/diag log; no credential rules matched |
| 19 | `docs/evaluation/geometry/runs/regular-triangular-pyramid-w01/diagnostics/attempts/attempt2_1bb11018/EVIDENCE_BUILDER_1bb11018.log` | `2dfd119fcf` | `PY_TRACEBACK` | `LEGACY_TIP_AND_HISTORY` | `True` | `OWNER_APPROVED_ON_ORIGIN_MAIN` | `NON_SECRET_FALSE_POSITIVE` | Log-only PY_TRACEBACK pattern in historical test/diag log; no credential rules matched |
| 20 | `docs/evaluation/geometry/runs/shared-ask-grammar-safety/evidence-reconciliation-55c657b8/green-55c657b8/suite6-full-geometry-regression-55c657b8.txt` | `ccc702fb26` | `PY_TRACEBACK` | `LEGACY_TIP_AND_HISTORY` | `True` | `OWNER_APPROVED_ON_ORIGIN_MAIN` | `NON_SECRET_FALSE_POSITIVE` | Log-only PY_TRACEBACK pattern in historical test/diag log; no credential rules matched |
| 21 | `docs/evaluation/geometry/runs/shared-ask-grammar-safety/verification/suite6-full-geometry-regression.txt` | `2f84e90aee` | `PY_TRACEBACK` | `LEGACY_TIP_AND_HISTORY` | `True` | `OWNER_APPROVED_ON_ORIGIN_MAIN` | `NON_SECRET_FALSE_POSITIVE` | Log-only PY_TRACEBACK pattern in historical test/diag log; no credential rules matched |
| 22 | `docs/evaluation/geometry/runs/w15-assumption-closure/diagnostics/logs/PONYTAIL_FULL_SUITE.log` | `05bac6a4c2` | `PY_TRACEBACK` | `LEGACY_TIP_AND_HISTORY` | `True` | `OWNER_APPROVED_ON_ORIGIN_MAIN` | `NON_SECRET_FALSE_POSITIVE` | Log-only PY_TRACEBACK pattern in historical test/diag log; no credential rules matched |
| 23 | `docs/evaluation/geometry/runs/w16-premerge-closure/diagnostics/logs/PRE_FREEZE_FULL_BACKEND_cd3a0efa_FULL_OUTPUT.log` | `03215c3a8a` | `PY_TRACEBACK` | `LEGACY_TIP_AND_HISTORY` | `True` | `OWNER_APPROVED_ON_ORIGIN_MAIN` | `NON_SECRET_FALSE_POSITIVE` | Log-only PY_TRACEBACK pattern in historical test/diag log; no credential rules matched |
| 24 | `docs/evaluation/geometry/runs/w17-operation-annotations/diagnostics/logs/PRE_FREEZE_FULL_BACKEND_d3817d5f.log` | `96204c6fdf` | `PY_TRACEBACK` | `LEGACY_TIP_AND_HISTORY` | `True` | `OWNER_APPROVED_ON_ORIGIN_MAIN` | `NON_SECRET_FALSE_POSITIVE` | Log-only PY_TRACEBACK pattern in historical test/diag log; no credential rules matched |
| 25 | `docs/evaluation/geometry/runs/w17-operation-annotations/diagnostics/logs/PRE_FREEZE_FULL_BACKEND_fadfd10e.log` | `441c021a5f` | `PY_TRACEBACK` | `LEGACY_TIP_AND_HISTORY` | `True` | `OWNER_APPROVED_ON_ORIGIN_MAIN` | `NON_SECRET_FALSE_POSITIVE` | Log-only PY_TRACEBACK pattern in historical test/diag log; no credential rules matched |
| 26 | `docs/evaluation/geometry/runs/w18-binding-focus/diagnostics/logs/PRE_FREEZE_FULL_BACKEND_7a06ee47.log` | `7aff35e760` | `PY_TRACEBACK` | `LEGACY_TIP_AND_HISTORY` | `True` | `OWNER_APPROVED_ON_ORIGIN_MAIN` | `NON_SECRET_FALSE_POSITIVE` | Log-only PY_TRACEBACK pattern in historical test/diag log; no credential rules matched |
| 27 | `docs/evaluation/geometry/runs/w20-cleanup-premerge/results/logs/PRE_FREEZE_FULL_BACKEND_8b6a1a3a.log` | `75ddf88867` | `PY_TRACEBACK` | `LEGACY_TIP_AND_HISTORY` | `True` | `OWNER_APPROVED_ON_ORIGIN_MAIN` | `NON_SECRET_FALSE_POSITIVE` | Log-only PY_TRACEBACK pattern in historical test/diag log; no credential rules matched |
| 28 | `docs/evaluation/geometry/runs/optimized-engine-final-runtime-closure/e2e/candidate-98072b993/tier_b_v3_cstar/attempt-2/stderr.log` | `6d0f7e1eb6` | `PY_TRACEBACK` | `HISTORY_ONLY` | `False` | `BRANCH_ONLY` | `NON_SECRET_FALSE_POSITIVE` | Log-only PY_TRACEBACK pattern in historical test/diag log; no credential rules matched |
| 29 | `docs/evaluation/geometry/runs/optimized-engine-final-runtime-closure/e2e/candidate-98072b993/tier_b_v3_cstar/attempt-3/stderr.log` | `6d0f7e1eb6` | `PY_TRACEBACK` | `HISTORY_ONLY` | `False` | `BRANCH_ONLY` | `NON_SECRET_FALSE_POSITIVE` | Log-only PY_TRACEBACK pattern in historical test/diag log; no credential rules matched |
| 30 | `docs/evaluation/geometry/runs/optimized-engine-final-runtime-closure/e2e/candidate-98072b993/tier_b_v3_cstar/attempt-4/stderr.log` | `6d0f7e1eb6` | `PY_TRACEBACK` | `HISTORY_ONLY` | `False` | `BRANCH_ONLY` | `NON_SECRET_FALSE_POSITIVE` | Log-only PY_TRACEBACK pattern in historical test/diag log; no credential rules matched |
| 31 | `docs/evaluation/geometry/runs/optimized-engine-final-runtime-closure/e2e/candidate-98072b993/tier_b_v3_cstar/attempt-5/stderr.log` | `6d0f7e1eb6` | `PY_TRACEBACK` | `HISTORY_ONLY` | `False` | `BRANCH_ONLY` | `NON_SECRET_FALSE_POSITIVE` | Log-only PY_TRACEBACK pattern in historical test/diag log; no credential rules matched |
| 32 | `docs/evaluation/geometry/runs/optimized-engine-final-runtime-closure/e2e/candidate-98072b993/tier_c_offline/attempt-1/stderr.log` | `6d0f7e1eb6` | `PY_TRACEBACK` | `HISTORY_ONLY` | `False` | `BRANCH_ONLY` | `NON_SECRET_FALSE_POSITIVE` | Log-only PY_TRACEBACK pattern in historical test/diag log; no credential rules matched |
| 33 | `docs/evaluation/geometry/runs/optimized-engine-final-runtime-closure/e2e/candidate-98072b993/tier_c_offline/attempt-2/stderr.log` | `6d0f7e1eb6` | `PY_TRACEBACK` | `HISTORY_ONLY` | `False` | `BRANCH_ONLY` | `NON_SECRET_FALSE_POSITIVE` | Log-only PY_TRACEBACK pattern in historical test/diag log; no credential rules matched |
| 34 | `docs/evaluation/geometry/runs/optimized-engine-final-runtime-closure/e2e/candidate-98072b993/tier_c_offline/attempt-3/stderr.log` | `6d0f7e1eb6` | `PY_TRACEBACK` | `HISTORY_ONLY` | `False` | `BRANCH_ONLY` | `NON_SECRET_FALSE_POSITIVE` | Log-only PY_TRACEBACK pattern in historical test/diag log; no credential rules matched |
| 35 | `docs/evaluation/geometry/runs/optimized-engine-final-runtime-closure/e2e/candidate-98072b993/tier_c_offline/attempt-4/stderr.log` | `6d0f7e1eb6` | `PY_TRACEBACK` | `HISTORY_ONLY` | `False` | `BRANCH_ONLY` | `NON_SECRET_FALSE_POSITIVE` | Log-only PY_TRACEBACK pattern in historical test/diag log; no credential rules matched |
| 36 | `docs/evaluation/geometry/runs/optimized-engine-final-runtime-closure/e2e/candidate-98072b993/tier_c_offline/attempt-5/stderr.log` | `6d0f7e1eb6` | `PY_TRACEBACK` | `HISTORY_ONLY` | `False` | `BRANCH_ONLY` | `NON_SECRET_FALSE_POSITIVE` | Log-only PY_TRACEBACK pattern in historical test/diag log; no credential rules matched |
| 37 | `docs/evaluation/geometry/runs/optimized-engine-final-runtime-closure/receipts/full_t3_7f2291fc7.log` | `7695d497e9` | `PY_TRACEBACK` | `HISTORY_ONLY` | `False` | `BRANCH_ONLY` | `NON_SECRET_FALSE_POSITIVE` | Log-only PY_TRACEBACK pattern in historical test/diag log; no credential rules matched |
| 38 | `docs/evaluation/geometry/runs/optimized-engine-final-runtime-closure/receipts/full_t3_7f2291fc7_INVALID_isolated_venv_deleted_mid_run.log` | `adc1a36e1f` | `PY_TRACEBACK` | `HISTORY_ONLY` | `False` | `BRANCH_ONLY` | `NON_SECRET_FALSE_POSITIVE` | Log-only PY_TRACEBACK pattern in historical test/diag log; no credential rules matched |
| 39 | `docs/evaluation/geometry/runs/optimized-engine-production-hardening/receipts/full_t3_176c70cda.log` | `4f7e019096` | `PY_TRACEBACK` | `HISTORY_ONLY` | `False` | `BRANCH_ONLY` | `NON_SECRET_FALSE_POSITIVE` | Log-only PY_TRACEBACK pattern in historical test/diag log; no credential rules matched |

---

## 3. Priority Historical Items Highlighted in Campaign Directive (§XLV)

### `backend/.env.example` (`blob fa87951a8d6b5c443af9c40bd0c064f0e85d9638`)
- **Classification:** `UNKNOWN_REQUIRES_OWNER` | **Origin/Main Registry Status:** `PENDING_ON_ORIGIN_MAIN`
- **Triggered Rules:** `['SECRET_ASSIGNMENT']` | **Scope:** `LEGACY_TIP_AND_HISTORY` | **On `origin/main`:** `True`
- **In-Memory Boolean Host `.env` Match:** `False` | **Placeholder/Test Cues:** `False`
- **Basis:** Historical blob (062191008, on origin/main); matches_host_real_secret=False, placeholder_cues=False; HEAD updated in 18c13ccb1 with 0 findings
- **Recommended Owner Disposition:** Review historical blob; either record explicit Owner exception decision after confirming placeholder/synthetic non-production nature, or schedule credential rotation + clean history remediation if any token was ever live.

### `backend/tests/test_curved_acceptance_manifest.py` (`blob a8143fce1ad21a3a90d737ec08a415e3ac01cd51`)
- **Classification:** `SYNTHETIC_TEST_CREDENTIAL` | **Origin/Main Registry Status:** `PENDING_ON_ORIGIN_MAIN`
- **Triggered Rules:** `['GOOGLE_API_KEY']` | **Scope:** `LEGACY_TIP_AND_HISTORY` | **On `origin/main`:** `True`
- **In-Memory Boolean Host `.env` Match:** `False` | **Placeholder/Test Cues:** `True`
- **Basis:** Deterministic test fixture (GOOGLE_API_KEY); synthetic literal under backend/tests/; matches_host_real_secret=False
- **Recommended Owner Disposition:** Review historical blob; either record explicit Owner exception decision after confirming placeholder/synthetic non-production nature, or schedule credential rotation + clean history remediation if any token was ever live.

### Historical Blob `32ee88c2b545aeaba570c755d04ff690fa432d96` (`docs/evaluation/geometry/runs/production-runtime-default-cutover/tools/run_linux_arm.sh`)
- **Classification:** `SYNTHETIC_TEST_CREDENTIAL`
- **HEAD Remediated:** `True` (commit `30a8a7eb2d4bc605b3a903a27879303865f94b27` removes quoted literal on `HEAD`; legacy blob remains in `11f3e633` history).
- **Matches Host `.env` `ADMIN_PASSWORD`:** `False` | **Ephemeral `--network none` Test Context:** `True`
- **Recommended Owner Disposition:** Since `--network none` throwaway test credential predates baseline and HEAD is already clean, Owner may decide between explicit `HISTORY_ONLY` exception or targeted history rewrite prior to public push (never auto-rewritten by agent).

---

## 4. Branch Diff Summary (`git diff --stat main...HEAD`, Read-Only)

- **Summary Line:** ` 1575 files changed, 749639 insertions(+), 2925 deletions(-)`
- **Remote Push / Merge / Production Deploy:** **BLOCKED** (`PUBLICATION_READY = BLOCKED`) pending Owner disposition of the 39 pending exception entries and historical blob `32ee88c2`.

---

## 5. Post-Blocker Merge, Post-Merge Verification & Push Runbook (`NOT AUTHORIZED`)

> **STATUS: NOT AUTHORIZED.** Do **NOT** execute any command below until the Owner explicitly resolves all `PENDING_OWNER_DECISION` items + historical blob `32ee88c2` and grants separate authorization for merge and push.

1. **Owner Security Closure (Prerequisite):**
   - Owner reviews the 39 entries above (`17` already owner-approved on `origin/main` `07c7a705c`, `10` pending on `origin/main` incl. `backend/.env.example`, `12` branch-only logs) and historical blob `32ee88c2` (`run_linux_arm.sh` in `11f3e633`).
   - Owner either records explicit exceptions in `docs/evaluation/geometry/runs/publication-safety-remediation/publication_exceptions.json` or directs authorized credential rotation / history cleanup prior to public remote push.
   - Confirm `python backend/scripts/check_publication_safety.py --head` and `--range origin/main..HEAD` return exit code `0` (`verdict=PASS`).
2. **Pre-Merge Backup & `--no-ff` Merge into `main` (Only After Separate Owner Merge Authorization):**
   - From a clean main worktree on `main`, create a safety bookmark: `git branch backup/pre-c165-merge main`.
   - Merge with preserved branch graph: `git merge --no-ff feat/axo-coordinated-hybrid-integration`.
3. **Post-Merge Verification Gate on `main`:**
   - `python backend/scripts/lock_cache_identity.py --verify` (`CACHE_VERSION = 165`).
   - `python backend/scripts/freeze_evaluation_candidate.py --verify-historical`.
   - `python backend/scripts/check_publication_safety.py --head` and `--range origin/main..HEAD` -> `PASS`.
   - Full backend `pytest -q`, frontend `npx vitest run && npm run build`, and offline Playwright acceptance (`19/19`).
4. **External Backup & Controlled Push (Only After Separate Owner Push Authorization):**
   - Provision off-host backup for `AxoV9` (`73f1484b...`), `AxoV7` (`36e784d1...`), and Model 2 `V5` (`bd190eae...`) (`EXTERNAL_BACKUP_NOT_CONFIGURED` -> configured).
   - Verify Docker production deployment build includes `libgomp1` and passes offline smoke before `git push origin main`.
