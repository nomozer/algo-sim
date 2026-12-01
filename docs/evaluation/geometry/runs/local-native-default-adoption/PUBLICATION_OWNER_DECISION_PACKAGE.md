# Publication Owner Decision Package (`local-native-default-adoption`)

- **Generated (UTC):** 2026-11-30T17:27:53.473119Z
- **Gate Policy:** Zero auto-approval; Owner sole authority (`APPROVED` token omitted from automation).
- **Exceptions Inventory (`publication_exceptions.json`):** `53` total entries (**39** pending + `14` pre-approved).
- **`check_publication_safety.py --head` Findings:** `336` (status: **BLOCKED**)
- **`check_publication_safety.py --range 05afc3d5d..HEAD` Historical Findings:** `1` (blob `32ee88c2b5...` in pre-baseline commit `11f3e633`, remediated in `30a8a7eb` before HEAD)
- **Newly Introduced Campaign Violations (`0ce3514a..HEAD`):** **`0`**

## 1. Historical Blob Inspection (`32ee88c2b545aeaba570c755d04ff690fa432d96`)

- **Blob SHA-1:** `32ee88c2b545aeaba570c755d04ff690fa432d96`
- **Content SHA-256:** `4fba52bd37c0f7789008aea23f1a6cbfb0bfbf304f736e3440ce6858fdcf08c8`
- **Size:** `1889` bytes (`24` lines)
- **Historical Path:** `docs/evaluation/geometry/runs/production-runtime-default-cutover/tools/run_linux_arm.sh` (commit `11f3e6339cc2`, remediated at `30a8a7eb` -> NOT present in `HEAD`)
- **Rule Hits Inside Blob (1):**
  - Line `16` | Rule `HARDCODED_PASSWORD` | Category: `synthetic_test_fixture_or_placeholder` | `synthetic_or_placeholder=True` | `rotation_recommended=False`
- **Assessment & Handling:** Historical git object verified locally without exposing raw contents; history rewrite (`rebase`/`filter-repo`) is forbidden under safety rules, so Owner must review whether to keep internal-only, redact in next non-frozen copy / rotate if real, or record an explicit Owner disposition before any public push.

## 2. Classification Summary Across All 39 Pending Exceptions

- **Rule Totals:** `{"PY_TRACEBACK": 340, "SECRET_ASSIGNMENT": 1, "HARDCODED_PASSWORD": 2, "GOOGLE_API_KEY": 5, "BEARER_TOKEN": 2}`
- **Category Totals:** `{"raw_python_stack_frame_in_report_or_test": 340, "unverified_credential_pattern_in_doc_or_code": 1, "synthetic_test_fixture_or_placeholder": 8, "potential_real_or_unverified_google_key": 1}`
- **Items Requiring Live-Secret Verification / Rotation Check (`rotation_recommended=True`):** **`2`**

| # | Path | Blob (short) | In `HEAD`? | Rules | Classification | Rotation Check? | Recommended Owner Action |
|---:|---|---|:---:|---|---|---:|---|
| 1 | `docs/evaluation/geometry/runs/backend-hybrid-contract-unification/verification/geometry-dir-first-run-before-fixes.log` | `8a515fef0e` | HIST | `PY_TRACEBACK` | `raw_python_stack_frame_in_report_or_test` | NO | Redact stack trace lines from tracked doc/report or grant narrow historical exception if frozen. |
| 2 | `backend/.env.example` | `fa87951a8d` | HIST | `SECRET_ASSIGNMENT` | `unverified_credential_pattern_in_doc_or_code` | YES | Inspect locally & rotate if ever live before granting exception. |
| 3 | `backend/tests/conftest_classroom.py` | `1a16c593f1` | HIST | `HARDCODED_PASSWORD` | `synthetic_test_fixture_or_placeholder` | NO | Allow narrow test-fixture exception or refactor test string. |
| 4 | `backend/tests/geometry/test_docs_information_architecture.py` | `0fe9b1fd88` | HIST | `GOOGLE_API_KEY` | `synthetic_test_fixture_or_placeholder` | NO | Allow narrow test-fixture exception or refactor test string. |
| 5 | `backend/tests/geometry/test_multicase_benchmark.py` | `454e1f9ae1` | HIST | `GOOGLE_API_KEY` | `synthetic_test_fixture_or_placeholder` | NO | Allow narrow test-fixture exception or refactor test string. |
| 6 | `backend/tests/geometry/test_structured_relation_analyze_live_runner.py` | `59a92e47b7` | HIST | `GOOGLE_API_KEY` | `synthetic_test_fixture_or_placeholder` | NO | Allow narrow test-fixture exception or refactor test string. |
| 7 | `backend/tests/geometry/test_structured_relation_revalidation.py` | `a46e4d510d` | HIST | `GOOGLE_API_KEY` | `synthetic_test_fixture_or_placeholder` | NO | Allow narrow test-fixture exception or refactor test string. |
| 8 | `backend/tests/test_auth_api.py` | `60bbfa275b` | HIST | `HARDCODED_PASSWORD` | `synthetic_test_fixture_or_placeholder` | NO | Allow narrow test-fixture exception or refactor test string. |
| 9 | `backend/tests/test_curved_acceptance_manifest.py` | `a8143fce1a` | HIST | `GOOGLE_API_KEY` | `potential_real_or_unverified_google_key` | YES | URGENT: Rotate/revoke key immediately and confirm blob disposition before any public push; DO NOT expose raw string. |
| 10 | `backend/tests/test_dev_backend_launcher.py` | `5aa9000c86` | HIST | `BEARER_TOKEN` | `synthetic_test_fixture_or_placeholder` | NO | Allow narrow test-fixture exception or refactor test string. |
| 11 | `docs/evaluation/geometry/photo-problem-to-scene/docker-backend-dev-auto-refresh/SECRET_SCAN.json` | `d2a4702cf8` | YES | `BEARER_TOKEN` | `synthetic_test_fixture_or_placeholder` | NO | Allow narrow test-fixture exception or refactor test string. |
| 12 | `docs/evaluation/geometry/runs/classroom-band-fit/diagnostics/attempts/a1_9284202d/fixtures_9284202d.log` | `d7292aabe0` | YES | `PY_TRACEBACK` | `raw_python_stack_frame_in_report_or_test` | NO | Redact stack trace lines from tracked doc/report or grant narrow historical exception if frozen. |
| 13 | `docs/evaluation/geometry/runs/cuboid-final-review/results/logs/PRE_FREEZE_FULL_BACKEND_fac2769e.log` | `a23e7b70d8` | YES | `PY_TRACEBACK` | `raw_python_stack_frame_in_report_or_test` | NO | Redact stack trace lines from tracked doc/report or grant narrow historical exception if frozen. |
| 14 | `docs/evaluation/geometry/runs/exact-dimensions/diagnostics/attempt2/evidence_fe83c46e.log` | `6df0a514e7` | YES | `PY_TRACEBACK` | `raw_python_stack_frame_in_report_or_test` | NO | Redact stack trace lines from tracked doc/report or grant narrow historical exception if frozen. |
| 15 | `docs/evaluation/geometry/runs/regular-square-pyramid-w01/diagnostics/logs/PRE_FREEZE_FULL_BACKEND_ad7172ab.log` | `47af91536e` | YES | `PY_TRACEBACK` | `raw_python_stack_frame_in_report_or_test` | NO | Redact stack trace lines from tracked doc/report or grant narrow historical exception if frozen. |
| 16 | `docs/evaluation/geometry/runs/regular-square-pyramid-w01/diagnostics/logs/PRE_FREEZE_FULL_BACKEND_de5b2331.log` | `ccb887b79d` | YES | `PY_TRACEBACK` | `raw_python_stack_frame_in_report_or_test` | NO | Redact stack trace lines from tracked doc/report or grant narrow historical exception if frozen. |
| 17 | `docs/evaluation/geometry/runs/regular-square-pyramid-w03/diagnostics/attempts/attempt1_47941832/EVIDENCE_BUILDER_47941832.log` | `20d5ae6808` | YES | `PY_TRACEBACK` | `raw_python_stack_frame_in_report_or_test` | NO | Redact stack trace lines from tracked doc/report or grant narrow historical exception if frozen. |
| 18 | `docs/evaluation/geometry/runs/regular-square-pyramid-w03/diagnostics/attempts/attempt1_47941832/OCCLUSION_47941832.log` | `02896a3708` | YES | `PY_TRACEBACK` | `raw_python_stack_frame_in_report_or_test` | NO | Redact stack trace lines from tracked doc/report or grant narrow historical exception if frozen. |
| 19 | `docs/evaluation/geometry/runs/regular-triangular-pyramid-w01/diagnostics/attempts/attempt2_1bb11018/EVIDENCE_BUILDER_1bb11018.log` | `2dfd119fcf` | YES | `PY_TRACEBACK` | `raw_python_stack_frame_in_report_or_test` | NO | Redact stack trace lines from tracked doc/report or grant narrow historical exception if frozen. |
| 20 | `docs/evaluation/geometry/runs/shared-ask-grammar-safety/evidence-reconciliation-55c657b8/green-55c657b8/suite6-full-geometry-regression-55c657b8.txt` | `ccc702fb26` | YES | `PY_TRACEBACK` | `raw_python_stack_frame_in_report_or_test` | NO | Redact stack trace lines from tracked doc/report or grant narrow historical exception if frozen. |
| 21 | `docs/evaluation/geometry/runs/shared-ask-grammar-safety/verification/suite6-full-geometry-regression.txt` | `2f84e90aee` | YES | `PY_TRACEBACK` | `raw_python_stack_frame_in_report_or_test` | NO | Redact stack trace lines from tracked doc/report or grant narrow historical exception if frozen. |
| 22 | `docs/evaluation/geometry/runs/w15-assumption-closure/diagnostics/logs/PONYTAIL_FULL_SUITE.log` | `05bac6a4c2` | YES | `PY_TRACEBACK` | `raw_python_stack_frame_in_report_or_test` | NO | Redact stack trace lines from tracked doc/report or grant narrow historical exception if frozen. |
| 23 | `docs/evaluation/geometry/runs/w16-premerge-closure/diagnostics/logs/PRE_FREEZE_FULL_BACKEND_cd3a0efa_FULL_OUTPUT.log` | `03215c3a8a` | YES | `PY_TRACEBACK` | `raw_python_stack_frame_in_report_or_test` | NO | Redact stack trace lines from tracked doc/report or grant narrow historical exception if frozen. |
| 24 | `docs/evaluation/geometry/runs/w17-operation-annotations/diagnostics/logs/PRE_FREEZE_FULL_BACKEND_d3817d5f.log` | `96204c6fdf` | YES | `PY_TRACEBACK` | `raw_python_stack_frame_in_report_or_test` | NO | Redact stack trace lines from tracked doc/report or grant narrow historical exception if frozen. |
| 25 | `docs/evaluation/geometry/runs/w17-operation-annotations/diagnostics/logs/PRE_FREEZE_FULL_BACKEND_fadfd10e.log` | `441c021a5f` | YES | `PY_TRACEBACK` | `raw_python_stack_frame_in_report_or_test` | NO | Redact stack trace lines from tracked doc/report or grant narrow historical exception if frozen. |
| 26 | `docs/evaluation/geometry/runs/w18-binding-focus/diagnostics/logs/PRE_FREEZE_FULL_BACKEND_7a06ee47.log` | `7aff35e760` | YES | `PY_TRACEBACK` | `raw_python_stack_frame_in_report_or_test` | NO | Redact stack trace lines from tracked doc/report or grant narrow historical exception if frozen. |
| 27 | `docs/evaluation/geometry/runs/w20-cleanup-premerge/results/logs/PRE_FREEZE_FULL_BACKEND_8b6a1a3a.log` | `75ddf88867` | YES | `PY_TRACEBACK` | `raw_python_stack_frame_in_report_or_test` | NO | Redact stack trace lines from tracked doc/report or grant narrow historical exception if frozen. |
| 28 | `docs/evaluation/geometry/runs/optimized-engine-final-runtime-closure/e2e/candidate-98072b993/tier_b_v3_cstar/attempt-2/stderr.log` | `6d0f7e1eb6` | YES | `PY_TRACEBACK` | `raw_python_stack_frame_in_report_or_test` | NO | Redact stack trace lines from tracked doc/report or grant narrow historical exception if frozen. |
| 29 | `docs/evaluation/geometry/runs/optimized-engine-final-runtime-closure/e2e/candidate-98072b993/tier_b_v3_cstar/attempt-3/stderr.log` | `6d0f7e1eb6` | YES | `PY_TRACEBACK` | `raw_python_stack_frame_in_report_or_test` | NO | Redact stack trace lines from tracked doc/report or grant narrow historical exception if frozen. |
| 30 | `docs/evaluation/geometry/runs/optimized-engine-final-runtime-closure/e2e/candidate-98072b993/tier_b_v3_cstar/attempt-4/stderr.log` | `6d0f7e1eb6` | YES | `PY_TRACEBACK` | `raw_python_stack_frame_in_report_or_test` | NO | Redact stack trace lines from tracked doc/report or grant narrow historical exception if frozen. |
| 31 | `docs/evaluation/geometry/runs/optimized-engine-final-runtime-closure/e2e/candidate-98072b993/tier_b_v3_cstar/attempt-5/stderr.log` | `6d0f7e1eb6` | YES | `PY_TRACEBACK` | `raw_python_stack_frame_in_report_or_test` | NO | Redact stack trace lines from tracked doc/report or grant narrow historical exception if frozen. |
| 32 | `docs/evaluation/geometry/runs/optimized-engine-final-runtime-closure/e2e/candidate-98072b993/tier_c_offline/attempt-1/stderr.log` | `6d0f7e1eb6` | YES | `PY_TRACEBACK` | `raw_python_stack_frame_in_report_or_test` | NO | Redact stack trace lines from tracked doc/report or grant narrow historical exception if frozen. |
| 33 | `docs/evaluation/geometry/runs/optimized-engine-final-runtime-closure/e2e/candidate-98072b993/tier_c_offline/attempt-2/stderr.log` | `6d0f7e1eb6` | YES | `PY_TRACEBACK` | `raw_python_stack_frame_in_report_or_test` | NO | Redact stack trace lines from tracked doc/report or grant narrow historical exception if frozen. |
| 34 | `docs/evaluation/geometry/runs/optimized-engine-final-runtime-closure/e2e/candidate-98072b993/tier_c_offline/attempt-3/stderr.log` | `6d0f7e1eb6` | YES | `PY_TRACEBACK` | `raw_python_stack_frame_in_report_or_test` | NO | Redact stack trace lines from tracked doc/report or grant narrow historical exception if frozen. |
| 35 | `docs/evaluation/geometry/runs/optimized-engine-final-runtime-closure/e2e/candidate-98072b993/tier_c_offline/attempt-4/stderr.log` | `6d0f7e1eb6` | YES | `PY_TRACEBACK` | `raw_python_stack_frame_in_report_or_test` | NO | Redact stack trace lines from tracked doc/report or grant narrow historical exception if frozen. |
| 36 | `docs/evaluation/geometry/runs/optimized-engine-final-runtime-closure/e2e/candidate-98072b993/tier_c_offline/attempt-5/stderr.log` | `6d0f7e1eb6` | YES | `PY_TRACEBACK` | `raw_python_stack_frame_in_report_or_test` | NO | Redact stack trace lines from tracked doc/report or grant narrow historical exception if frozen. |
| 37 | `docs/evaluation/geometry/runs/optimized-engine-final-runtime-closure/receipts/full_t3_7f2291fc7.log` | `7695d497e9` | YES | `PY_TRACEBACK` | `raw_python_stack_frame_in_report_or_test` | NO | Redact stack trace lines from tracked doc/report or grant narrow historical exception if frozen. |
| 38 | `docs/evaluation/geometry/runs/optimized-engine-final-runtime-closure/receipts/full_t3_7f2291fc7_INVALID_isolated_venv_deleted_mid_run.log` | `adc1a36e1f` | YES | `PY_TRACEBACK` | `raw_python_stack_frame_in_report_or_test` | NO | Redact stack trace lines from tracked doc/report or grant narrow historical exception if frozen. |
| 39 | `docs/evaluation/geometry/runs/optimized-engine-production-hardening/receipts/full_t3_176c70cda.log` | `4f7e019096` | YES | `PY_TRACEBACK` | `raw_python_stack_frame_in_report_or_test` | NO | Redact stack trace lines from tracked doc/report or grant narrow historical exception if frozen. |

## 3. Unexempted Findings in `--head` (Not Covered by Pending Exceptions)

- **Count:** `0`

## 4. Owner Decision Summary

- Internal offline engineering evaluation (`local-native-default-adoption`) is unaffected and uses `0` live keys (`ALLOW_LIVE_AI=0`).
- Public repository **push / release remains BLOCKED** (`PUBLICATION_SAFETY_STATUS = BLOCKED_PENDING_OWNER_DECISION`) until the Owner individually reviews the items above, confirms rotation/revocation where `rotation_recommended=YES`, and either removes/redacts unexempted hits or explicitly records Owner approval on vetted synthetic fixtures.
