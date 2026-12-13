## WAVE_ID = AXO_SYSTEM_FINALIZATION

- `RUN_ID` = system-finalization
- `REPORT` = docs/evaluation/geometry/runs/system-finalization/REPORT.md
- `ARTIFACT_DIRECTORY` = docs/evaluation/geometry/runs/system-finalization
- `START_BASE` = f75739f7a600dd03f3641af6dfb18591a0c1b17f
- `CODE_COMMIT` = 515b0d5eac48dc4ce52cadddc551f08070e2e524 (product `d89b57b67619e64489ce996eeefddc2e59731318`, formal freeze `47330ae9b09139a05f4180a63d60e69e32eb55a9`, C21 refresh_v2 `5991b7f802802562b591851f4077950bc410f697`; `CACHE_VERSION = "169"`, `188` files `df9ca542393b96458e556d0f2f2bfd178dd0cfbd9af493a7f3ccef3c05d64c1b`, lock `3637b39431fe80c531891a61b0ac14ea194d8262d4393fd005b82d8e1d389fbb`; `research-candidate-168` `0d12515989a7863344449bf13f0c8af72acb1098` & `archive/prior-EVALUATION_CANDIDATE-168.json` bảo toàn nguyên vẹn; sửa CI/docs ngoài `measured_system` giữ `0`-byte diff dưới `measured_system`)
- `CLASSIFICATION` = SYSTEM_FINALIZATION_COMPLETE · CANDIDATE_169_FROZEN · RESEARCH_CANDIDATE_168_PRESERVED · FULL_PRODUCT_GATE_PASS · L6_211_PASS · PG16_22_PASS · CHROMIUM_E2E_PASS · VERCEL_FRONTEND_PRODUCTION_VERIFIED · GATE_E_DOCKER_BLOCKED_DAEMON_STOPPED · INDEPENDENT_H1_VALIDATION_NOT_MEASURED · PRODUCTION_DEPLOYMENT_VERIFIED_NO
- `PRODUCT_CHANGE` = YES (`0ae3c3ebe` FIN_MIX_H3 L4 causal ordering + lossless perf; `a64a3f7fc` portable runtime + build-provenance.json + CI + hygiene; `7cc52996d` AGENTS/RULES/DOCS; `d89b57b67` pure-stdlib `backend/app/runtime_paths.py`, root `backend/conftest.py`, H1 assert sync)
- `MODEL_REQUEST_COUNT` = 0 (`ALLOW_LIVE_AI = 0`, `0` live AI calls, `94` VMMU niêm phong giữ `opened = 0`)
- `CORRECTS` = NONE
- `CORRECTED_BY` = NONE
- `VERIFICATION` = REPORT.md; run.json; production_frontend_verification_receipt.json; refresh_v2/pending_template_refresh.json; `<storage_root>/evidence/system-finalization/SHA256SUMS.txt` (Gate 0 `136 passed`, `freeze --verify` / `--verify-historical` / `lock --verify` PASS, `check_publication_safety` `0` violations [`78` + `38,052`]; Full T3 `FULL_PRODUCT_GATE_PASS` `3,079.3s` [`16,775` pytest `10` skipped `35` deselected `13` xfailed, `227` files / `2,530` Vitest, build `6.4s`, demo `5/5+1/1`, crash `6/6`]; L6 `211/211` `L1=L4=L6` + `14/14` + `Pooled_NonDev` `424` dedup `370/377` `0` L4 failures `155` LOO steps `0` redundant math nodes; PG16 `22/22` `PG_PROCS_AFTER=0`; Chromium E2E `BROWSER_E2E_ALL_PASS`; Perf `170/170` `equivalence_digest_match=true` planner `-31.76%` Scene3D `-8.10%`; Preservation `15/15` axo-slm + `active_model.json` + `6/6` Model 2 policy artifacts; Junction Gate `JUNCTION_RETAINED_FOR_VENV_AND_RESEARCH_COMPATIBILITY`; Cleanup `12,360,370,563` B freed `rev 11` `8/8` assets intact; Live Vercel `https://hoclieu.tech` `515b0d5ea` `cache_version="169"` `11/11` HTTP `200` `13` sitemap URLs `og:sha256` match `0` Playwright errors)
- `LIMITATIONS` = GATE_E_DOCKER_LINUX_4C4G_C169 = `BLOCKED_DOCKER_DAEMON_STOPPED_REQUIRES_START` (prior C168 Docker pass `1,133.58 MiB` là tham chiếu lịch sử riêng); INDEPENDENT_H1_VALIDATION = `NOT_MEASURED`; TEXT_ONLY_LOCAL_MODEL1 (OCR độc lập chưa tích hợp); CONTINUAL_LEARNING_EFFECTIVENESS_NOT_ESTABLISHED (`AXO_VACL_MODE = "off"`); LEGACY_FULLY_RETIRED = `NO` (`RequestContract` `COMPATIBILITY_REQUIRED`); BACKEND_DEPLOYMENT_PENDING = `true` & PRODUCTION_DEPLOYMENT_VERIFIED = `NO`; `2` thư mục Codex ACL trong `.superpowers/` bỏ qua an toàn không dùng `takeown`

## WAVE_ID = AXO_SYSTEM_INTEGRATION_RELEASE

- `RUN_ID` = system-integration-release
- `REPORT` = docs/evaluation/geometry/runs/system-integration-release/REPORT.md
- `ARTIFACT_DIRECTORY` = docs/evaluation/geometry/runs/system-integration-release
- `START_BASE` = cd56d2023137de32115fd97acd4e2a6886c93d63
- `CODE_COMMIT` = c091f20f6883c46e54b9a940d84e0c6cf31987d3 (`main` `--no-ff` merge từ `64cd61b9c` + `cd56d2023`; `0`-byte diff dưới `backend/`/`frontend/` so với `0d12515989a7863344449bf13f0c8af72acb1098` được gắn annotated tag `research-candidate-168` [`d67881e34`]; formal freeze `52179f15dcb571603cd94bf22852f7ed64cd0d94`, product `fae8aa4c3b32989733ca5d3c3f7526d06390725c`, `CACHE_VERSION = "168"`, `187` files `61b39143959eb8f8...`, lock `57ad012388ff078c...`)
- `CLASSIFICATION` = SYSTEM_INTEGRATION_RELEASE_COMPLETE · MAIN_MERGED_AND_PUSHED · RESEARCH_CANDIDATE_168_TAGGED · VERCEL_FRONTEND_PRODUCTION_VERIFIED · CONSOLIDATION_HANDOFF_READY · INDEPENDENT_H1_VALIDATION_NOT_MEASURED · PRODUCTION_DEPLOYMENT_VERIFIED_NO
- `PRODUCT_CHANGE` = NO (`0`-byte diff dưới `backend/` và `frontend/` so với `0d1251598`)
- `MODEL_REQUEST_COUNT` = 0 (`ALLOW_LIVE_AI=0`, `0` gọi AI live, `0` đăng ký/email thật trên `https://hoclieu.tech`, `94` dòng VMMU niêm phong giữ `opened=0`)
- `CORRECTS` = NONE
- `CORRECTED_BY` = NONE
- `VERIFICATION` = REPORT.md; CONSOLIDATION_HANDOFF.md; candidate_168_preservation_receipt.json; production_frontend_verification_receipt.json; run.json; `<storage_root>/evidence/system-integration-release/SHA256SUMS.txt` (`15/15` checksum, `1b633b14fcb47ea57be0807a03683b0b83b3e96305b35028371455c2062caa4e`: kế thừa Full T3 `16,750/2,530`, L6 `211/211`, PG16 `22/22`, Chromium `12/12`, Docker `4c/4G`; chạy mới `freeze --verify`, `--verify-historical`, `lock_cache_identity --verify` `exit 0`, pytest guards `124 passed`, pytest runtime/security/editor `112 passed, 2 skipped [OCR venv], 1 deselected`, `og:check` & `vite build` `6.24s`, SEO `sitemap.xml` `13` URLs, Vitest `6/37`, Chromium local `vite preview` smoke, `check_publication_safety` `0` violations, Vercel live `https://hoclieu.tech` rollover `/assets/index-D8PWhfma.js` + HTTP/Headers/SEO + Playwright `6` routes `0` errors)
- `LIMITATIONS` = INDEPENDENT_H1_VALIDATION = NOT_MEASURED (`BLOCKED_MISSING_EXTERNAL_H1_CORPUS_AND_PROTOCOL_PRECONDITIONS`, ưu tiên `H-1C` khi có dữ liệu ngoài + duyệt ngưỡng); PRODUCTION_DEPLOYMENT_VERIFIED = NO (`BACKEND_DEPLOYMENT_PENDING = true`, mới xác minh frontend production trên Vercel); LEGACY_FULLY_RETIRED = NO; CONTINUAL_LEARNING_EFFECTIVENESS_NOT_ESTABLISHED (`AXO_VACL_MODE = "off"`); TEXT_ONLY_LOCAL_MODEL1 (OCR nghiên cứu giữ nguyên); 4/337 `FIN_MIX_H3` Scene3D L4 & 49/337 LOO & `score_independent_holdout_equivalence.py:891` `"180db769"` chuyển giao sang `architecture-and-code-consolidation`

## WAVE_ID = AXO_INDEPENDENT_RESEARCH_VALIDATION

- `RUN_ID` = independent-research-validation
- `REPORT` = docs/evaluation/geometry/runs/independent-research-validation/REPORT.md
- `ARTIFACT_DIRECTORY` = docs/evaluation/geometry/runs/independent-research-validation
- `START_BASE` = c8731ea9c1ee6adf6a04a477a0c74686dbe0d2ef
- `CODE_COMMIT` = 0d12515989a7863344449bf13f0c8af72acb1098 (product `fae8aa4c3b32989733ca5d3c3f7526d06390725c`, formal freeze `52179f15dcb571603cd94bf22852f7ed64cd0d94` giữ nguyên không sửa; `CACHE_VERSION = "168"`, `187` file `61b39143959eb8f87a0dfd1cd2a92ffff2c429282c553726d2e23ade622f7748`, `cache_identity.lock.json` `57ad012388ff078c8864f64ee3e02f0d518bff9cfea8340c42f6ed90bf95dc6e`, `WT-SFI` `feat/simulation-first-integration`)
- `CLASSIFICATION` = INDEPENDENT_RESEARCH_VALIDATION_OWNER_REVIEW · CANDIDATE_168_PRESERVED · EVIDENCE_CONSISTENCY_CORRECTED · H1_PREREGISTERED_CONFIGS_LOCKED · INDEPENDENT_H1_VALIDATION_NOT_MEASURED · PRODUCTION_DEPLOYMENT_VERIFIED_NO
- `PRODUCT_CHANGE` = NO (`0` thay đổi mã sản phẩm/trọng số/contract/freeze/UI)
- `MODEL_REQUEST_COUNT` = 0 (`0` gọi AI ngoài, `ALLOW_LIVE_AI=0`, `94` dòng VMMU niêm phong giữ nguyên `opened=0`)
- `CORRECTS` = AXO_FINAL_INTEGRATION_CONSTRUCTION_QUALITY_QUALIFICATION · 4 lỗi chép hậu tố SHA 40 ký tự trong run.json/REPORT.md (`64cd61b9c67757012584d2adc3a9d4fd4f422b51`, `3f049e7589a9cd59ebed6497ad3e58c6fde87d6c`, `266efa91f9b1bd63cc8e0b1785855edc4e30c7d5`, `9c802e16d17b94886cc1a974bbd64ddeb9cb000f`) và đối chiếu trình tự thời gian C21 (`9f788f665d6a7308...` -> `61b39143959eb8f8...`)
- `CORRECTED_BY` = NONE
- `VERIFICATION` = REPORT.md; run.json; evidence_consistency_correction_receipt.json; preregistered_configuration_manifest.json; h1_preflight_and_integrity_receipt.json; `<storage_root>/evidence/independent-research-validation/SHA256SUMS.txt` (`9/9` files, `4957b9eed46fc8171f68e6f273b1c40b0de643ddf0f7957bcff364dcd13eaa94`: `freeze --verify` exit `0`, `--verify-historical` exit `0` tại `fae8aa4c3`, `lock_cache_identity --verify` exit `0`, `score_independent_holdout_equivalence.py integrity` exit `0`, `run_model1_independent_acceptance.py self-check` PASSED, `scene_oracle.py --selfcheck` OK, docs & identity tests `45 passed`)
- `LIMITATIONS` = INDEPENDENT_H1_VALIDATION = NOT_MEASURED (`BLOCKED_MISSING_EXTERNAL_H1_CORPUS_AND_PROTOCOL_PRECONDITIONS`: H-1A thiếu corpus 60 đề & live Gemini đã ngừng / `paid_project_confirmed=false`; H-1B 94 dòng VMMU ảnh giữ `opened=0` theo `TEXT_ONLY_LOCAL_MODEL1`; H-1C `BLOCKED_MISSING_INDEPENDENT_DATASET` & `PENDING_THRESHOLD_APPROVAL`); PRODUCTION_DEPLOYMENT_VERIFIED = NO; LEGACY_FULLY_RETIRED = NO; CONTINUAL_LEARNING_EFFECTIVENESS_NOT_ESTABLISHED (`AXO_VACL_MODE=off`, `Rel98` 99-param linear policy); BACKEND_DEPLOYMENT_PENDING

## WAVE_ID = AXO_FINAL_INTEGRATION_CONSTRUCTION_QUALITY_QUALIFICATION

- `RUN_ID` = final-integration-construction-quality-qualification
- `REPORT` = docs/evaluation/geometry/runs/final-integration-construction-quality-qualification/REPORT.md
- `ARTIFACT_DIRECTORY` = docs/evaluation/geometry/runs/final-integration-construction-quality-qualification
- `START_BASE` = 208ff6b7bacd5d428334170426a55ee2f87c8cf8
- `CODE_COMMIT` = 0d12515989a7863344449bf13f0c8af72acb1098 (product `fae8aa4c3b32989733ca5d3c3f7526d06390725c`, formal freeze `52179f15dcb571603cd94bf22852f7ed64cd0d94`; bao gồm Product Security `b49cfc8b9`/`266efa91f` & UI `main` `3f049e758`; `CACHE_VERSION = "168"`, `187` file `61b39143959eb8f87a0dfd1cd2a92ffff2c429282c553726d2e23ade622f7748`, `cache_identity.lock.json` `57ad012388ff078c8864f64ee3e02f0d518bff9cfea8340c42f6ed90bf95dc6e`, `WT-SFI` `feat/simulation-first-integration`)
- `CLASSIFICATION` = FINAL_INTEGRATION_CONSTRUCTION_QUALITY_OWNER_REVIEW · TECHNICALLY_QUALIFIED_APPROVAL_PENDING · FORMAL_CANDIDATE_168_FROZEN · FULL_PRODUCT_GATE_PASS · L6_211_PASS · PG16_22_PASS · CHROMIUM_E2E_PASS · LINUX_4C4G_P11_PASS · TEXT_ONLY_LOCAL_MODEL1 · INDEPENDENT_H1_VALIDATION_NOT_MEASURED · PRODUCTION_DEPLOYMENT_VERIFIED_NO
- `PRODUCT_CHANGE` = YES (Product Security `b49cfc8b9`/`d1fc601af` + `main` UI `3f049e758`/`64cd61b9c` + generalized sphere great-circle formation & in-plane diameter revolution `b451173cb` + `Thể tích khối cầu` + skew method labels + T3 fixes `e2bd3b0e5` + catalog sync `fae8aa4c3` + freeze `52179f15d` + C21 refresh v2 `0d1251598`)
- `MODEL_REQUEST_COUNT` = 0 external (`0` live Gemini calls; local `p11-r2-mixed-q5_k_m` `capability_dual_v10_r2` `p4` recovery `off` in Docker Linux `4c/4G --network none`)
- `CORRECTS` = NONE
- `CORRECTED_BY` = AXO_INDEPENDENT_RESEARCH_VALIDATION ([chi tiết](evaluation/geometry/runs/independent-research-validation/REPORT.md))
- `VERIFICATION` = REPORT.md; run.json; qualification_receipts.json; candidate_168_manifest.json; H1_READINESS_CHECKLIST.md; PRODUCTION_READINESS_CHECKLIST.md; pending_template_refresh.json; candidate_168_refresh_v2/pending_template_refresh.json; archive/prior-EVALUATION_CANDIDATE-167.json; archive/prior-cache_identity.lock-167.json; fixtures-hybrid-preview-v168/manifest.json; `<storage_root>/evidence/final-integration-construction-quality-qualification/SHA256SUMS.txt` (`25/25` files, `3c72ffe54d7e731d1f1c5631f79cf593b00667d385db0fa74d741988718f8d6f`: `freeze --verify` exit `0`, `--verify-historical` exit `0`, `lock_cache_identity --verify` exit `0`, 5 guard suites `215 passed` `190.72s`; Full T3 `FULL_PRODUCT_GATE_PASS` `3,098.4s` [`16,750` pytest, `2,530` Vitest `227` files, `vite build` `5.16s`, demo `5/5 + 1/1`, crash `6/6`]; L6 `14/14` + `211/211` `L1=L2=L4=L6` `0` violations + `C168_L6_SYSTEMIC_CHECKS` + `k2_k4` `20/20` `1,108.81 ms`; PG16 `22/22` `231.31s` `PG_PROCS=0`; Chromium E2E `BROWSER_E2E_ALL_PASS` `12` visually inspected PNGs `axisDot=0.000e+0` F-11 `403/200` `0` errors; Docker Linux `4c/4G --network none` `LINUX_4C4G_P11_PASS` `34.39s` `7/7 + 3/3` F-11 `403/200` peak `1,133.58 MiB` `oom=0` `remaining_child_procs=[]`)
- `LIMITATIONS` = SCOPE_OVERRIDE_TEXT_ONLY_LOCAL_MODEL1 (image OCR skipped out-of-scope, `.docx`/`.pdf` text `ready`/`SERVED` `vlm_calls=0`, `.png` fail-closed `503 LOCAL_ONLY_CLOUD_VISION_DISABLED`); INDEPENDENT_H1_VALIDATION = NOT_MEASURED; PRODUCTION_DEPLOYMENT_VERIFIED = NO; LEGACY_FULLY_RETIRED = NO; CONTINUAL_LEARNING_EFFECTIVENESS_NOT_ESTABLISHED (3 C21 templates remain PENDING_OWNER_DECISION / paid_project_confirmed=false; AXO_VACL_MODE=off; Rel98 comparator preserved; shipped defaults qwen3-0.6b-axo-v9-q4_k_m/v5_shipped/optimized distinct from P11 eval profile); OWNER_DECISION_PENDING_NO_AUTO_APPROVAL

## WAVE_ID = AXO_PRODUCT_SECURITY_COMPLETION_HANDOFF

- `RUN_ID` = product-security-completion-handoff
- `REPORT` = docs/evaluation/geometry/runs/product-security-completion-handoff/REPORT.md
- `ARTIFACT_DIRECTORY` = docs/evaluation/geometry/runs/product-security-completion-handoff
- `START_BASE` = 19644b9632edee088e74a5c6247d0daf13b8d52f (`main`, gồm Product Security `94f099a4c` + 3 sửa lỗi phát hành; merge-base với `feat/simulation-first-integration` = `126af3a21`)
- `CODE_COMMIT` = d1fc601afb334bdf68220e35756bd13ed3042039 (sửa danh tính bị hạn chế trên 403 + harness IND-6); bản hợp nhất thử đã kiểm chứng với Integrated `208ff6b7b` = `b49cfc8b9c578854b8408e9c17efa8e0e9e028ed` (không thuộc nhánh nào, có bundle)
- `CLASSIFICATION` = PRODUCT_SECURITY_HANDOFF_READY_OWNER_REVIEW · EXIT_A_PRODUCT_SECURITY_READY_FOR_INTEGRATION · INDEPENDENT_H1_VALIDATION_NOT_MEASURED · PRODUCTION_DEPLOYMENT_VERIFIED_NO
- `PRODUCT_CHANGE` = YES (`frontend/src/state/store.ts`, `frontend/src/state/library.ts`; test `product-security-reliability-hardening.test.tsx`, `test_step_editor_independent_acceptance.py`)
- `MODEL_REQUEST_COUNT` = 0 external (`HYBRID_ROUTE_MODE=local-only-scoped`, `ALLOW_LIVE_AI=0`)
- `CORRECTS` = NONE
- `CORRECTED_BY` = NONE
- `VERIFICATION` = REPORT.md; run.json; `<storage_root>/evidence/product-security-completion-handoff/SHA256SUMS.txt` (đầu nhánh `d1fc601af`: `tsc -b` 0, Vitest `223/223` file `2,509/2,509`, 29 bộ backend `374 passed, 2 skipped, 3 deselected`, PostgreSQL 16 `22/22`; hợp nhất thử `b49cfc8b9`: Vitest `227/227` file `2,528/2,528`, 35 bộ backend `452 passed, 1 failed [test_inv_20 lệch khoá cache có sẵn trên Integrated], 2 skipped, 3 deselected`, PostgreSQL 16 `22/22`, Chromium `BROWSER_MERGED_SECURITY_PASS`)
- `LIMITATIONS` = Chưa chạy Full T3 và Docker Linux 4c/4G trên bản hợp nhất (cổng đóng băng C168); `main` `64cd61b9c` chỉ kiểm hợp nhất văn bản; CACHE_VERSION giữ `167`; không mở H-1; PRODUCTION_DEPLOYMENT_VERIFIED = NO

## WAVE_ID = AXO_FINAL_ACCEPTANCE_READINESS_SECURITY_HANDOFF

- `RUN_ID` = final-acceptance-readiness-security-handoff
- `REPORT` = docs/evaluation/geometry/runs/final-acceptance-readiness-security-handoff/REPORT.md
- `ARTIFACT_DIRECTORY` = docs/evaluation/geometry/runs/final-acceptance-readiness-security-handoff
- `START_BASE` = 9ea2a836b41cfd328ceb9d5ef4d343db77a6d6b6
- `CODE_COMMIT` = 5a1797f314ad3fa9139d91440e79117134b30c27 (kèm 9f9c95593df2ba5de0cfc3d166b44cb3fee8d2a6; frozen C167 `27c6bfad7` / product `6686bf69c` preserved intact; provisional C168 `tree_hash = fecfdfd5ddd605d4e495336c9be54ce09c8c7d5f5869e6a3844cb07fed44de0d`, `CACHE_VERSION = "167"`, `WT-SFI` `feat/simulation-first-integration`)
- `CLASSIFICATION` = FINAL_ACCEPTANCE_READINESS_OWNER_REVIEW · EXIT_B_TECHNICALLY_QUALIFIED_DEPENDENCY_PENDING · FROZEN_C167_PRESERVED · PROVISIONAL_C168_PREPARED · L6_211_PASS · PG16_21_PASS · VITEST_2505_PASS · CHROMIUM_E2E_PASS · LINUX_4C4G_P11_PASS
- `PRODUCT_CHANGE` = YES (`accounts/router.py` `must_change_password` on `D2` replay, `main.py`, `response_projection.py` `_safe_qualitative_measure_copy` & sphere wording & `focus_ids`, `educational_presentation.py`, `presentation_adapter.py`, `graph.py`, `SimulationWorkspace.tsx`, `SharedSimulationView.tsx`, `history.ts`, `store.ts`, `scene3d-validate.ts`)
- `MODEL_REQUEST_COUNT` = 0 external (`0` live Gemini calls; local P11 Q5 `p11-r2-mixed-q5_k_m` in Docker Linux `4c/4G --network none`)
- `CORRECTS` = NONE
- `CORRECTED_BY` = NONE
- `VERIFICATION` = REPORT.md; run.json; impact_and_receipts.json; PRODUCT_SECURITY_HANDOFF_REQUEST.md; H1_READINESS_CHECKLIST.md; PRODUCTION_READINESS_CHECKLIST.md; candidate_168_provisional_manifest.json; candidate_168_cache_lock.provisional.json; `<storage_root>/evidence/final-acceptance-readiness-security-handoff/SHA256SUMS.txt` (`23/23` files, `36bbaaa67518b28759da91c751e9e912b08a06c392bc1050ae5f2663f4aed612`: `freeze --verify` `C167`/`C166` PASS; `22/22` `C167` `SHA256SUMS.txt` intact; D2/Auth `60/60`; Presentation/Editor/Upload/Share `111 passed, 2 skipped, 2 deselected`; Vitest `224/224` files / `2,505/2,505` tests + `tsc -b` + `vite build` `5.34s`; L6 `14/14` + `211/211`; PG16 `21/21` `PG_PROCS=0`; Chromium `BROWSER_E2E_ALL_PASS` `7` PNGs; Docker Linux `4c/4G --network none` `LINUX_4C4G_P11_PASS` `1105.77 MiB` `oom=0` `7/7 + 3/3` `remaining_child_procs=[]`; `test_docs_information_architecture.py` `41 passed, 1 failed` expected pre-C168 `test_inv_20` cache-lock drift on `presentation_surface`/`role_projection_surface`; Full T3 `16,707` pytest inherited from `C167` pending final rerun at `C168` freeze)
- `LIMITATIONS` = PRODUCT_SECURITY_HANDOFF = NOT_YET_HANDED_OFF_UNCOMMITTED_WIP (`feat/product-security-hardening == main` `126af3a2...`); INDEPENDENT_H1_VALIDATION = NOT_MEASURED; PRODUCTION_DEPLOYMENT_VERIFIED = NO; LEGACY_FULLY_RETIRED = NO; CONTINUAL_LEARNING_EFFECTIVENESS_NOT_ESTABLISHED (`AXO_VACL_MODE = "off"`, `Rel98` learned linear ranking policy)

## WAVE_ID = AXO_RELEASE_GATE_CLOSURE_CANDIDATE_167

- `RUN_ID` = release-gate-closure-candidate-167
- `REPORT` = docs/evaluation/geometry/runs/release-gate-closure-candidate-167/REPORT.md
- `ARTIFACT_DIRECTORY` = docs/evaluation/geometry/runs/release-gate-closure-candidate-167
- `START_BASE` = 8aebb7553ef7b03e83af5ffc7d291baa1f263d9b
- `CODE_COMMIT` = 27c6bfad7ff474237c5a882a885b6194b8b370d6 (product `6686bf69c401adb44f23ec095872d20d897b2bd6`; formal freeze `EVALUATION_CANDIDATE.json` `185` files `9521f544490d8454961adcd2dfcd4310ee34d470231e2d55373bb2b008419b19`, `CACHE_VERSION = "167"`, `backend/cache_identity.lock.json` `e6a9e363...`, `WT-SFI` `feat/simulation-first-integration`)
- `CLASSIFICATION` = RELEASE_GATE_CLOSURE_OWNER_REVIEW · FORMAL_CANDIDATE_167_FROZEN · FULL_PRODUCT_GATE_PASS · L6_211_PASS · LINUX_4C4G_P11_PASS · POSTGRESQL_16_PASS · CHROMIUM_E2E_PASS · INDEPENDENT_H1_VALIDATION_NOT_MEASURED · PRODUCTION_DEPLOYMENT_VERIFIED_NO
- `PRODUCT_CHANGE` = YES (`SCENE3D_BRIDGE_VERSION = construction-scene3d-bridge/4`, base-subtitle numeric angle literals removed in `educational_presentation.py`, canonical isomorphic method dedup in `presentation_adapter.py`/`router.py`/`integration.py`, `UsageReservation.audience` D2 SQL optimization in `accounts/router.py`/`main.py`, DCP line-plane angle witness closure, `LINES_NOT_SKEW` classification in `hybrid_preview.py`, `presentation_surface` & `role_projection_surface` in `runtime_identity.py`, sharing/history lifecycle fixes in `scene3d-model.ts`/`history.ts`, `full-gate.mjs` hardening, `CACHE_VERSION = "167"`, `Rel98`/`V5`/`operator_contract_hash = a6dd514b48a50638`/`operator_contract_hash_v2 = be5d09cbf387319c` preserved)
- `MODEL_REQUEST_COUNT` = 0 external (`0` live Gemini calls; local P11 Q5 `llama.cpp b12470` in Docker Linux `4c/4G --network none`)
- `CORRECTS` = NONE
- `CORRECTED_BY` = NONE
- `VERIFICATION` = REPORT.md; run.json; candidate_167_manifest.json; qualification_receipts.json; archive/prior-EVALUATION_CANDIDATE-166.json; candidate_167_refresh/pending_template_refresh.json; candidate_167_refresh_v2/pending_template_refresh.json; fixtures-hybrid-preview-v167/manifest.json; `<storage_root>/evidence/release-gate-closure-candidate-167/SHA256SUMS.txt` (`22/22` files, `dc6dcd8a075d1f7680743bfd4a65a74f2ed9998af7c8a9934a90cb7fe21bb16e`: `freeze --verify` exit `0`, `lock_cache_identity --verify` exit `0`, guard suites `212/212`, L6 `14/14` + `211/211` `0` unused aux/leaks, Docker Linux `4c/4G --network none` `LINUX_4C4G_P11_PASS` `1158.02 MiB` `oom=0` `7/7 + 3/3`, PG16 `21/21` `PG_PROCS=0`, Chromium E2E `BROWSER_E2E_ALL_PASS` `9` PNGs `0` page errors, Full T3 `FULL_PRODUCT_GATE_PASS` `16,707` pytest + `2,504` vitest + build `5.04s` + demo `5/5+1/1+6/6` in `2929.0s`)
- `LIMITATIONS` = PRODUCTION_DEPLOYMENT_VERIFIED = NO; INDEPENDENT_H1_VALIDATION = NOT_MEASURED; LEGACY_FULLY_RETIRED = NO; CONTINUAL_LEARNING_EFFECTIVENESS_NOT_ESTABLISHED (3 C21 templates remain PENDING_OWNER_DECISION / paid_project_confirmed=false; AXO_VACL_MODE=off); PRODUCT_SECURITY_HANDOFF = NOT_YET_HANDED_OFF_UNCOMMITTED_WIP (WT-SS1 untouched); ZERO_APPROVED_BY_USER

## WAVE_ID = AXO_FINAL_INTEGRATION_RELEASE_QUALIFICATION

- `RUN_ID` = final-integration-release-qualification
- `REPORT` = docs/evaluation/geometry/runs/final-integration-release-qualification/REPORT.md
- `ARTIFACT_DIRECTORY` = docs/evaluation/geometry/runs/final-integration-release-qualification
- `START_BASE` = 16cc487159edf2a220b135152aca587be1e96327
- `CODE_COMMIT` = a4051043f0612e70edc63171f80f6d87e83979da (kèm review fix uncommitted `d9dd379004657663c4b0ce6ed391eef2e0f9dbc2` đồng bộ trong working tree `WT-SFI`)
- `CLASSIFICATION` = FINAL_INTEGRATION_RELEASE_QUALIFICATION_OWNER_REVIEW · PROVISIONAL_CANDIDATE_167 · FULL_PRODUCT_GATE_FAIL_PRE_FREEZE · INDEPENDENT_H1_VALIDATION_NOT_MEASURED
- `CORRECTS` = AXO_SS2_CINSL · caption và thứ tự chụp P1/P2 · chấm H6 trên fixture compact

## WAVE_ID = AXO_SS2_CINSL

- `CORRECTED_BY` = AXO_FINAL_INTEGRATION_RELEASE_QUALIFICATION ([chi tiết](evaluation/geometry/runs/final-integration-release-qualification/REPORT.md))

- `RUN_ID` = construction-intelligence-neuro-symbolic-learning
- `REPORT` = docs/evaluation/geometry/runs/construction-intelligence-neuro-symbolic-learning/FINAL_MASTER_REPORT.md
- `ARTIFACT_DIRECTORY` = docs/evaluation/geometry/runs/construction-intelligence-neuro-symbolic-learning
- `START_BASE` = eb3167909800c0487ab01aae735c22b35e22edf6 (SS2 WT-01 `feat/geometry-model2-development`, GACLQ baseline + Gate A sync from WT-SFI@16cc487159e)
- `CODE_COMMIT` = pending-cinsl-ss2-local-commit
- `CLASSIFICATION` = SYMBOLIC_DIRECT_WITNESS_CUT + TRANSITIVE_DEPENDS_LIFECYCLE + WITNESS_ONLY_CAUSAL_PARITY + STUDENT_CERTIFICATE_ZERO_LEAK + REL98_LINEAR_CANCELLATION_PROOF + ZERO_LEAKAGE_98D_DATASET + RESMLP16_9RUN_EXPERIMENTS + PAIRED_SCIENTIFIC_ABLATIONS + VACL_10CLASS_OFFLINE_CYCLE + LIVE_PORT3000_E2E
- `PRODUCT_CHANGE` = YES (`CACHE_VERSION = "166"`, `DEFAULT_SEARCH_ENGINE = "optimized"`, `DEFAULT_MODEL2_POLICY_PROFILE = "v5_shipped"`, `AXO_VACL_MODE = "off"`, `operator_contract_hash = a6dd514b48a50638`, `operator_contract_hash_v2 = be5d09cbf387319c`, frozen `Rel98` `efc30dde...` & `V5` `bd190eae...` intact; opt-in `optimized-s2-cinsl-symbolic` & `rel98_neural_candidate` `a5523217...`; `presentation_adapter.py` transitive `depends` pre-index; `educational_presentation.py` `witness_only` filter; `response_projection.py` `RESULT_CERTIFICATE` student scrubbing)
- `MODEL_REQUEST_COUNT` = 0 external (0 Gemini calls, `$0.00` spend; local PyTorch float64 offline training, exact kernel, Headless Chromium SwiftShader & local AxoV9 runtime only)
- `CORRECTS` = NONE
- `CORRECTED_BY` = NONE
- `VERIFICATION` = FINAL_MASTER_REPORT.md; FINAL_INTEGRATION_HANDOFF.md; run.json; SHA256SUMS.txt; manifests/{DATASET_MANIFEST,SCIENTIFIC_EVALUATION_PROTOCOL}.json; artifacts/{INTEGRATION_SYNC_RECEIPT,CONSTRUCTION_INTELLIGENCE_AUDIT,SYMBOLIC_AND_PRESENTATION_IMPROVEMENTS,WITNESS_ONLY_CAUSAL_VERIFICATION,MODEL2_ARCHITECTURE_AND_RESEARCH_AUDIT,TRAINING_MANIFEST_AND_RECEIPTS,NEURO_SYMBOLIC_DECISION_TRACES,VERIFIED_FEEDBACK_AND_CLOSED_LOOP_REPORT,SCIENTIFIC_COMPARISON_AND_ABLATIONS,RUNTIME_AND_FOOTPRINT_BENCHMARK,REGRESSION_AND_COMPATIBILITY_REPORT,LIVE_EXECUTION_AND_WORKFLOW_REPORT}.json; receipts/{stage1_preflight_and_sync_plan,storage_cleanup_receipt}.json; visual/{sheet_01_student_3d_flows.png,sheet_02_teacher_step_editor.png,SCREENSHOT_MANIFEST.json}; tools/reproduce_cinsl.py
- `LIMITATIONS` = OPTION_B_REL98_RETAINED + EXIT_A_SS2_DEV_QUALIFIED + EXIT_D_LEARNING_BENEFIT_NOT_ESTABLISHED (ResMLP16-Rel98 vs Rel98_Linear on n=342 jointly solved: +0.0556 FP exp wilcoxon_p=0.00592, +0.3041 tot exp wilcoxon_p=0.000581, +1.4548 ms, 59.7KB vs 11.1KB; A1 disabling 18 rel_predicate_state gave 0.0 delta; A4 heuristic ablation proved M0 DAG heuristic is primary driver; 10-step offline closed-loop cycle_run_1 honestly rejected & rollback verified; CONTINUAL_LEARNING_EFFECTIVENESS_NOT_ESTABLISHED=true; PG16_DOCKER_OFFLINE=true [2 deselected]; HISTORICAL_SVAF_ALLOWLIST_UNTOUCHED=true [1 deselected]; PREEXISTING_SCENE3D_VIEW_VITEST=2 [209/211 full vitest, 8/8 SS2 targeted 131/131]; ln_064=L0_SOURCE_OBJECT_MISMATCH; SPCSC_IQ_05=OUT_OF_SCOPE_DIHEDRAL_UNSUPPORTED; CANDIDATE_167_CREATED=false; PRODUCTION_DEPLOYMENT_VERIFIED=false; INDEPENDENT_H1_VALIDATION=NOT_MEASURED)

## WAVE_ID = AXO_SS2_GACLQ

- `RUN_ID` = generalization-assurance-and-continual-learning-qualification
- `REPORT` = docs/evaluation/geometry/runs/generalization-assurance-and-continual-learning-qualification/FINAL_MASTER_REPORT.md
- `ARTIFACT_DIRECTORY` = docs/evaluation/geometry/runs/generalization-assurance-and-continual-learning-qualification
- `START_BASE` = 09720a2307698be5920e7f4e20ec5306bee3693e (SS2 WT-01 `feat/geometry-model2-development`, SPCSC baseline)
- `CODE_COMMIT` = pending-gaclq-ss2-local-commit (`git_diff_app_src_sha256=62afd73a284bf0a38bf7018164065f349848299924454d7d8d7578bde465b365`, `tested_source_identity_sha256=5eee3650f039a79f1ce053000bc2f72d9ddb27635bf3dccbc11f423a832c851d`, locked before Stage-C 1-shot eval, 0 post-lock product/spec edits)
- `CLASSIFICATION` = DIHEDRAL_GRAM_BOUNDARY_GUARD + MULTIPLAN_DISTINCTNESS_AND_HELPER_RETIREMENT + PROVENANCE_LEAK_CLOSURE + VALIDATOR_SEVERITY_TAXONOMY + VACL_QUANTITY_HYDRATION_AND_PHRASING_GUARD + LOCKED_18_FAMILY_1SHOT_QUALIFICATION + CHROMIUM_100_VISUAL_ACCEPTANCE
- `PRODUCT_CHANGE` = YES (`AXO_VACL_MODE = "off"`, `CACHE_VERSION = "166"`, `DEFAULT_SEARCH_ENGINE = "optimized"`, `DEFAULT_MODEL2_POLICY_PROFILE = "v5_shipped"`, frozen `Rel98` `efc30dde...`, `weights_sha256=3417fb26...` & `operator_contract_hash_v2 = be5d09cbf387319c` intact; `bridge.py` exact Gram `N_AB >= 0` non-obtuse guard, `presentation_adapter.py` FIX-01 & FIX-03, `graph.py` FIX-02, `educational_presentation.py` `CRITICAL`/`MAJOR`/`MINOR` severity, `step_editor.py` + `vacl/edit_bridge.py` `GACLQ-VACL-BUG-01`)
- `MODEL_REQUEST_COUNT` = 0 external (0 Gemini calls, `$0.00` spend; exact kernel, Headless Chromium SwiftShader & local ASGI step-editor worker only)
- `CORRECTS` = NONE
- `CORRECTED_BY` = NONE
- `VERIFICATION` = FINAL_MASTER_REPORT.md; GENERALIZATION_AND_QUALITY_QUALIFICATION.json; CONTINUAL_LEARNING_QUALIFICATION.json; COORDINATED_INTEGRATION_HANDOFF.md; SCREENSHOT_MANIFEST.json; run.json; SHA256SUMS.txt; preregistered/{gaclq_locked_evaluation_set,gaclq_evaluation_protocol,tested_source_identity}.json; tools/{gaclq_spec_validator,run_gaclq_stage_bc,compose_gaclq_visuals,render_gaclq_chromium,reproduce_gaclq}.{py,mjs}; visual/*.png (11 PNGs, 3.966 MiB)
- `LIMITATIONS` = READY_FOR_OWNER_REVIEW_WITH_DOCUMENTED_LIMITS (`INTERNAL_QUALIFICATION_PASSED`: gaclq_locked_stage_c_18 15/15 positive + 2/2 negative fail-closed + 1/1 unsupported boundary across 18 distinct family_cluster_ids disjoint from 616 IDs & 647 text hashes; CRITICAL=0, MAJOR=0, MINOR=1 colocated label advisory on LE_13; not_claimed_as_external_validation=true); ORIENTED_DIHEDRAL_ANGLE_0_TO_180=OUT_OF_SCOPE_FAIL_CLOSED_UNSUPPORTED_OPERATOR (never coerced 120->60; SS1/MAIN cache-locked parser/registry dihedral alignment deferred to Candidate 167); CONTINUAL_LEARNING_EFFECTIVENESS_NOT_ESTABLISHED=true (0 real human Teacher/Admin feedback rows -> INSUFFICIENT_ELIGIBLE_FEEDBACK; 4 prior challengers 0/248 first-plan wins vs Rel98; phrasing-only leak 0/119); OFFICIAL_SAMPLES=22/22; REGRESSION_33=33/33; DIAGNOSTIC_POOLS=GCRPQ_14+2/16_CPPFV_17+3/20_SPCSC_13+1+2/16; CONE_METAMORPHIC_RERUN=2/2 (16pi_a2->64pi_cm2); DEV_VARIANT_MATRIX=32/32_across_9_base_families; MULTIPLAN_DISTINCT=28/28; MUTATION_SUITE=12/12_FP_0; VALIDATOR_OVERHEAD_MEDIAN_MS=1.417 (p95=2.677, max=15.252, n=92); CHROMIUM_WEBGL=100/100 (5/5 behavioral suites, 11 PNGs 3.966 MiB < 20 MiB); UI_REDESIGN_DEFERRED_TO_INTEGRATION=true; OWNER_VISUAL_REVIEW_PENDING=true; OWNER_INTEGRATION_APPROVAL_PENDING=true; CANDIDATE_167_CREATED=false; PRODUCTION_DEPLOYMENT_VERIFIED=false; INDEPENDENT_H1_VALIDATED=false

## WAVE_ID = AXO_SS2_SPCSC

- `RUN_ID` = semantic-presentation-contract-and-ss2-closure
- `REPORT` = docs/evaluation/geometry/runs/semantic-presentation-contract-and-ss2-closure/FINAL_MASTER_REPORT.md
- `ARTIFACT_DIRECTORY` = docs/evaluation/geometry/runs/semantic-presentation-contract-and-ss2-closure
- `START_BASE` = b5264a06d2025daea6de729a692cb099381152b2 (SS2 WT-01 `feat/geometry-model2-development`, CPPFV baseline)
- `CODE_COMMIT` = pending-spcsc-ss2-local-commit (`git_diff_app_src_sha256=8efa69d30f9a4bda3a96763ff646610f108008c554714194e476f5163d825a9c`, locked before qualification eval, 0 post-lock product edits)
- `CLASSIFICATION` = SEMANTIC_PRESENTATION_CONTRACT + OBJECT_ROLE_CONSISTENCY + PROVENANCE_ANSWER_LEAK_GUARD + ATOMIC_BADGE_VISIBILITY + VALIDATOR_19_PLUS_7 + CHROMIUM_85_VISUAL_ACCEPTANCE
- `PRODUCT_CHANGE` = YES (`AXO_VACL_MODE = "off"`, `CACHE_VERSION = "166"`, `DEFAULT_SEARCH_ENGINE = "optimized"`, `DEFAULT_MODEL2_POLICY_PROFILE = "v5_shipped"`, frozen `Rel98` `efc30dde...`, `weights_sha256=3417fb26...` & `operator_contract_hash_v2 = be5d09cbf387319c` intact; `semantic-presentation-contract/1`, Greek/plane symbol preservation, center-vs-rim classification, obtuse supplement witness, provenance answer-leak scanner, atomic `.geo3d-nhan-mp` lifecycle, Beat-3 vertex focus, `PREMISE_MUTATING_EXPLORATORY` isolation copy, `cs_rect` period in `graph.py`)
- `MODEL_REQUEST_COUNT` = 0 external (0 Gemini calls, `$0.00` spend; exact kernel, Headless Chromium SwiftShader & local ASGI step-editor worker only)
- `CORRECTS` = NONE
- `CORRECTED_BY` = NONE
- `VERIFICATION` = FINAL_MASTER_REPORT.md; SEMANTIC_PRESENTATION_CONTRACT_REPORT.json; GENERALIZATION_AND_VALIDATOR_QUALIFICATION.json; OWNER_VISUAL_REVIEW_GUIDE.md; COORDINATED_INTEGRATION_HANDOFF.md; SCREENSHOT_MANIFEST.json; run.json; SHA256SUMS.txt; preregistered/{spcsc_internal_qualification_set,qualification_protocol,tested_source_identity}.json; tools/{init_spcsc_cycle0,run_spcsc_eval,compose_spcsc_visuals,render_spcsc_chromium,reproduce_spcsc}.{py,mjs}; visual/*.png (16 PNGs, 4.781 MiB)
- `LIMITATIONS` = SS2_PRESENTATION_CLOSURE_BLOCKED (`INTERNAL_QUALIFICATION_NOT_PASSED`: spcsc_internal_qualification_16 13/14 positive + 2/2 negative fail-closed; SPCSC_IQ_05_PYR_TRUE_OBTUSE_DIHEDRAL rejected pre-presentation at frozen planner.py UNSUPPORTED_OPERATOR for goal_kind='dihedral_angle' outside ALL_GOAL_KINDS; all 13/13 supported positive IQ cases passed 19+7 checks & student_zero_leak=true; not_claimed_as_external_validation=true); METAMORPHIC_EVAL_HARNESS_CONE_KEYERROR=2/5_variants_in_run_spcsc_eval_py (3/3 rhombus passed; inline cone dict used legacy keys, frozen post-lock); OFFICIAL_SAMPLES=22/22; REGRESSION_33=33/33; DIAGNOSTIC_GCRPQ_BLIND=14+2/16; DIAGNOSTIC_CPPFV_HOLDOUT=17+3/20 (all IH_08/09/10/16/17 fixed); MUTATION_SUITE=12/12_FP_0; VALIDATOR_OVERHEAD_MEDIAN_MS=1.351 (p95=2.441, max=3.836, n=77); CHROMIUM_WEBGL=85/85 (IQ_05 skipped UNSUPPORTED_OPERATOR, 5/5 behavioral suites incl. live 4-beat sphere, IH_17 toggle, IH_16 obtuse, Teacher 1/4 + Student 403, 16 PNGs 4.781 MiB reviewed); FRONTEND_VITEST=111/111 (1480/1480) + build clean; BACKEND_16_SUITES=139_passed (incl. cs_rect period); lock_cache_identity=0; reproduce_spcsc=ok; CONTINUAL_LEARNING_EFFECTIVENESS_NOT_ESTABLISHED=true; UI_REDESIGN_DEFERRED_TO_INTEGRATION=true; OWNER_VISUAL_REVIEW_PENDING=true; OWNER_INTEGRATION_APPROVAL_PENDING=true; CANDIDATE_167_CREATED=false; PRODUCTION_DEPLOYMENT_VERIFIED=false; INDEPENDENT_H1_VALIDATED=false

## WAVE_ID = AXO_SEMANTIC_PRESENTATION_INTEGRATION_AND_QUALIFICATION

- `RUN_ID` = semantic-presentation-integration-and-qualification
- `REPORT` = docs/evaluation/geometry/runs/semantic-presentation-integration-and-qualification/FINAL_MASTER_REPORT.md
- `ARTIFACT_DIRECTORY` = docs/evaluation/geometry/runs/semantic-presentation-integration-and-qualification
- `START_BASE` = c71febe42c91004e897ad127d5cfeb12d16ba6f7
- `CODE_COMMIT` = feat/simulation-first-integration (`educational_presentation.py` L1/L5 min-step & plane3 binding, `presentation_adapter.py` all-given angle witness & carrier_retire/cross-goal active_windows sync, `step_editor.py` 7 witness segment recomputations, `scene3d-model.ts` post-lock TS interface-only addendum `FormationStep.formation_roles?/reappear_ids?`; GDCFQ `operators/planner/policy/Rel98/cache_lock` untouched, `AXO_VACL_MODE=off`, `CACHE_VERSION=166`, `INTEGRATED_SEMANTIC_PRESENTATION_QUALIFICATION_REVIEW`)
- `CLASSIFICATION` = INTEGRATED_SEMANTIC_PRESENTATION_QUALIFICATION_REVIEW + OWNER_VISUAL_REVIEW_PENDING + OWNER_INTEGRATION_APPROVAL_PENDING + CONTINUAL_LEARNING_EFFECTIVENESS_NOT_ESTABLISHED + INDEPENDENT_H1_VALIDATION_NOT_MEASURED + PRODUCTION_DEPLOYMENT_VERIFIED_NO
- `PRODUCT_CHANGE` = YES (`backend/app/simulation/construction/{educational_presentation,presentation_adapter}.py`, `backend/app/simulation/geometry_functions/step_editor.py`, `frontend/src/simulations/domains/geometry/scene3d-model.ts` TS interface addendum, `backend/tests/geometry/test_spiq_semantic_presentation_qualification.py`, `frontend/src/simulations/domains/geometry/spiq-unified-visibility.test.ts`; 5 `backend/app/` locked files byte-identical to protocol lock; `Rel98` `efc30dde...` intact)
- `MODEL_REQUEST_COUNT` = 0 external (`0` live Gemini calls; local FastAPI/Uvicorn + isolated SQLite + Chromium headless)
- `CORRECTS` = NONE
- `CORRECTED_BY` = NONE
- `VERIFICATION` = FINAL_MASTER_REPORT.md; OWNER_VISUAL_REVIEW_GUIDE.md; INTEGRATION_SYNC_MATRIX.json; FEEDBACK_AND_TRAINING_ELIGIBILITY_REPORT.json; regression_diagnostic_results.json; SEMANTIC_PRESENTATION_QUALIFICATION.json; SCREENSHOT_MANIFEST.json; run.json; SHA256SUMS.txt; visual/*.png (Historical diagnostics `22/22` official samples + `20/20` CPPFV + `16/16` SPCSC + `18/18` GACLQ + `100/100` SVPR; locked 1-shot `24/24`; Chromium `11/11` CR-07 states `11` PNG `2,507,672 B <= 20 MiB`, `0` console/page/external errors, `0` orphan processes; Vitest `6/6` `39/39` incl. `code-index-sync.test.ts` + `tsc -b && vite build` `exit 0`; `9` backend pytest suites `78 passed` + VACL `24 passed, 2 deselected` + RBAC `6 passed` + `test_docs_information_architecture.py` `41 passed, 1 deselected` + `freeze_evaluation_candidate.py --verify-historical` + `reproduce_spiq.py --verify --json`)
- `LIMITATIONS` = OWNER_VISUAL_REVIEW_PENDING; OWNER_INTEGRATION_APPROVAL_PENDING; CONTINUAL_LEARNING_EFFECTIVENESS_NOT_ESTABLISHED; INDEPENDENT_H1_VALIDATION = NOT_MEASURED; PRODUCTION_DEPLOYMENT_VERIFIED = NO; post-lock TS interface-only addendum on `scene3d-model.ts` recorded separately (`0` JS/Python runtime change); pre-existing external `<local_slm_cache>/active_model.json` drift on `test_cache_identity.py` (`3/15` vs `CACHE_VERSION=166`, untouched).

## WAVE_ID = AXO_GOAL_DRIVEN_CONSTRUCTION_FINAL_QUALIFICATION

- `RUN_ID` = goal-driven-construction-final-qualification
- `REPORT` = docs/evaluation/geometry/runs/goal-driven-construction-final-qualification/REPORT.md
- `ARTIFACT_DIRECTORY` = docs/evaluation/geometry/runs/goal-driven-construction-final-qualification
- `START_BASE` = b9673eabe8bcfa7bb40f2a8276872c0261330876
- `CODE_COMMIT` = feat/simulation-first-integration (`Goal-Driven witness-only compute_scalar_answer=False` across `operators.py`/`planner.py`/`verifier.py`/`integration.py`, `answer_exact_extra` for `construct_curved_section`/`construct_sphere_plane_circle`, `engine.py` `_skip_scalar_answers` + `ask_section_area` guard + generic coprime tuples, `local_failure_diagnostics.py` `DEPENDS_ON_UNREAD_CLAUSE`, F1–F6 & SimFirst closures; `CACHE_VERSION=166` preserved, `candidate_167_manifest.json` `PROVISIONAL_AWAITING_OWNER_APPROVAL`, `STOP_AT_OWNER_REVIEW`)
- `CLASSIFICATION` = GOAL_DRIVEN_CONSTRUCTION_VERIFIED + INTEGRATED_QUALIFICATION_CLOSED + EXIT_A_LINUX_VERIFIED + CANDIDATE_167_PROVISIONAL + STOP_AT_OWNER_REVIEW
- `PRODUCT_CHANGE` = YES (`backend/app/simulation/construction/{operators,state,planner,verifier,integration,presentation_adapter,graph,bridge,educational_presentation}.py`, `backend/app/simulation/geometry_functions/engine.py`, `backend/app/ai/local_failure_diagnostics.py`; `Rel98` artifact/weights & contract hashes `a6dd514b48a50638`/`be5d09cbf387319c` intact; `active_model.json` & `backend/cache_identity.lock.json` `166` untouched)
- `MODEL_REQUEST_COUNT` = 0 external (`0` live Gemini calls; local offline `llama-server`: 4-arm H2H × 5 suites, 16-case live Chromium E2E, Linux `4c/4G --network none`, `Legacy-13` `1077` cases, `ORPHAN_LLAMA=0`)
- `CORRECTS` = NONE
- `CORRECTED_BY` = NONE
- `VERIFICATION` = REPORT.md; run.json; candidate_167_manifest.json; schema-census-extension.json; workstream_a_architecture_audit.json; workstream_d_causal_verification.json; workstream_e_ss2_scientific_preservation.json; workstream_f_model1_h2h.json; workstream_g_regression_reconciliation.json; workstream_h_projection_zero_leakage.json; workstream_i_final_live_e2e.json; workstream_j_docker_linux_qualification.json; workstream_k_evaluation_integrity.json; workstream_m_integrity.json; e2e/screenshots/ (Workstream D `15/15` families `0` scalar calls & L0-L4 & paired M0/Rel98 PASS; Workstream E `Rel98` `Prospective_75 75/75` & `Holdout_150 116/120+30/30` `0` lost plans + `CPPFV 17/17+3/3` + `paired=17/17`; Workstream F 4-arm H2H `0` leaks/`0` wrong_raw & `bounded_fallback_r2_v10` `0/26` recoveries; Workstream H `16/16` role zero-leak PASS; Workstream I `16/16` live Chromium E2E incl. `P13A-PAR-08` `LOCAL_SLM_GROUNDED` + Share + RBAC `0` errors; Workstream J Linux `4c/4G --network none` `EXIT_A_LINUX_VERIFIED` `910.28 MiB` `0` OOM; Workstream K `Legacy-13` `1064/1077 raw` / `1072/1077 adj` `H-1` `NOT_MEASURED`; Workstream G4 `tests/geometry 14212 pass / 8 historical guards` post-`operators.py` `42/42` PASS + non-geom `2366/37` + Vitest `216/216` files `2462` tests PASS + `npm run build` PASS + `historical_freeze ec=0`; Workstream M `all_protected_assets_matched=true`)
- `LIMITATIONS` = EXIT_B_INTEGRATED_SUBJECT_READY_INDEPENDENT_VALIDATION_PENDING (`STOP_AT_OWNER_REVIEW`: `INDEPENDENT_H1_VALIDATION = NOT_MEASURED`; `PRODUCTION_DEPLOYMENT_VERIFIED = NO`; `CACHE_VERSION` lock held at `166` pending Owner Candidate `167` approval; `Model 1` `0.6B` positive recall remains low outside Local Parser [`0/2` `Live-24`, `1/3` `PostPub-54`, `2/28` `Prospective-75_text`] while fail-closed [`wrong_raw=0`])
## WAVE_ID = AXO_INTERACTIVE_GEOMETRY_EXPLORATION

- `RUN_ID` = interactive-geometry-exploration
- `REPORT` = docs/evaluation/geometry/runs/interactive-geometry-exploration/REPORT.md
- `ARTIFACT_DIRECTORY` = docs/evaluation/geometry/runs/interactive-geometry-exploration
- `START_BASE` = fe18bab40e1afb2d577e203c98b5f9a421ee5ebe (tích hợp fast-forward nối tiếp `product-functional-completion` [`5A7ACE0A…`, `66` files] & `interactive-geometry-exploration` Final RC [`25d74ac8…`, `84` files] thành Release Commit **`e2fdfa03c5eae2cb605d2a8fc252afc9351a37b2`** trên `origin/main`, giữ nguyên `WT-MAIN`/`main` @ `fe18bab4…`, worktrees nghiên cứu `b5264a06…`/`3471b29f…`, `CACHE_VERSION="166"`, `svg-illustration/2@2.1`)
- `CODE_COMMIT` = e2fdfa03c5eae2cb605d2a8fc252afc9351a37b2 (đã đẩy fast-forward lên `origin/main` từ `feat/product-functional-completion`; theo sau bởi commit đóng tài liệu)
- `CLASSIFICATION` = INTERACTIVE_GEOMETRY_EXPLORATION_SOURCE_RELEASED + PRODUCT_FUNCTIONAL_COMPLETION_SOURCE_RELEASED + INTEGRATED_FRONTEND_RELEASE_VERIFIED + NOT_TESTED_ON_PHYSICAL_DEVICE + RESEND_LIVE_UNVERIFIED + DEFERRED_BY_OWNER — BACKEND_RESEARCH_IN_PROGRESS + P24 — NOT EXECUTED + BACKEND_DEPLOYMENT_PENDING
- `PRODUCT_CHANGE` = YES (Phase 1+2+Final `final-interaction-validation-and-closure`: gỡ `.context-object-card`/`#dock-context-object-mount` [`0 px` dịch chuyển]; `pick-target.ts` + `scene3d-view.tsx` Smart Picking đa phương thức + chọn trúng hộp nhãn & khóa fast double-tap + xoay vòng chạm lặp + `semanticIdOf` cố định `:proxy` + `occluderGeomEpoch`/bounding/cache mặt phẳng + gợi ý SVG `.geo3d-interaction-hint` tự ẩn 2.5s + `OrbitControls` phục hồi; `scene3d-semantic-policy.ts` `inheritTopologyPreservingPolicyCaches` bỏ copy `_semanticContractCache` & miễn kiểm mâu thuẫn giao tuyến chỉ khi `exploratory_variant=true` ẩn; `patchSceneObjectInPlace` 0-rebuild + `overlayDepsRef` skip; `scene3d-exploration.ts` `WeakMap` DAG cache, `scale_solid_dimension`, `Frac`/`FracVec3` hữu tỉ chính xác [`MAX_EXACT_BIG=1e9`], khóa tâm/trung điểm cố định, `updateSubEntitiesIncremental` kèm `pw` parity & `baseRawScene`, hạ cấp `unsupported_downstream_constraint` fail-closed; `SimulationWorkspace.tsx` + `global.css` `baseTopoSig`, hợp nhất `#btn-reset-pos`, `Ctrl/Cmd+Z`/`Y`/`Shift+Z`, `#dock-exploration-steps-status` giữ nguyên `sceneKhung`)
- `MODEL_REQUEST_COUNT` = 0 external (`ALLOW_LIVE_AI=0`, `HYBRID_ROUTE_MODE=staging-replay`, `EMAIL_ENABLED=false`)
- `CORRECTS` = NONE
- `CORRECTED_BY` = NONE
- `VERIFICATION` = REPORT.md; run.json (`tsc -b && vite build` `exit 0`, `dist/assets/index-DTPQ2WsH.js` = `498,343 B` `<= 563,200 B` / `leaked_tokens=[]`; **Full Vitest `220/220` files / `2,486/2,486` tests PASS** [`244.47s`], `code-index-sync.test.ts` + `audit_docs_information_architecture.py` PASS; **PostgreSQL 16.6 `21/21 PASS`** [`274.30s` trên candidate tích hợp]; **`check_publication_safety.py --range fe18bab4..e2fdfa03` PASS (`violations=0`)**; **Live Vercel `https://hoclieu.tech`** [`vercel_production_verification_20261207.json`]: phục vụ `index-DTPQ2WsH.js`, HTTP `200` SPA routes, `404` `/api/nonexistent` & `/assets/nonexistent.js`, `/library` `0` WebGL & `11` mẫu công khai, Chóp `37.73 px` + undo/redo/`#btn-reset-pos`, Lập phương `41.18 px`, Cầu `35.75 px`, Oxyz `34.01 px`, Nón `32.01 px`, Mobile `390×844` touch `39.98 px` [`0` page errors]; **Python Exact Kernel (`exact_kernel_crosscheck_final.json`)**: `19/19` [`0.0`]; **45-Scene (`generalization_45_scenes.json`)**: `45/45` load, `38/38` drag; **Picking (`picking_validation_final.json`)**: `49/49` [`100%`, median `21 ms`, p95 `38.2 ms`]; **Mobile `4x` CPU (`mobile_drag_perf_final.json`)**: `50.48 / 41.72 FPS`; **D3D11 + SwiftShader (`profile_final.json`)**: `60.18 / 58.16 / 59.86 FPS`; **Bench + 5-Trial (`bench_interactions_final.json`, `perf_variance_check_final.json`)**; **78-Tx Stress + WebGL Recovery (`stress_test_72_tx_final.json`)**: `78` tx PASS; **`3×8` Matrix (`e2e_final_matrix.json`)**: `24/24` PASS, `ige_final_demo.webm`)
- `LIMITATIONS` = NOT_TESTED_ON_PHYSICAL_DEVICE (touch/pen kiểm giả lập, multi-touch Playwright chỉ chạy CDP Chromium `8/8`); DEFERRED_BY_OWNER — BACKEND_RESEARCH_IN_PROGRESS (`DEPENDENT_ON_FUTURE_SS2_CAPABILITY` ngoài Scene3D DAG); RESEND_LIVE_UNVERIFIED; P24 — NOT EXECUTED; BACKEND_DEPLOYMENT_PENDING (Vercel frontend đã live, backend production chưa triển khai nên không tuyên bố end-to-end production); SHARE_PUBLIC_SAMPLE_COPY_NOTE.

## WAVE_ID = AXO_PRODUCT_FUNCTIONAL_COMPLETION

- `RUN_ID` = product-functional-completion
- `REPORT` = docs/evaluation/geometry/runs/product-functional-completion/REPORT.md
- `ARTIFACT_DIRECTORY` = docs/evaluation/geometry/runs/product-functional-completion
- `START_BASE` = fe18bab40e1afb2d577e203c98b5f9a421ee5ebe (origin/main; tích hợp cô lập trên `feat/product-functional-completion`, giữ nguyên `WT-MAIN`, `CACHE_VERSION="166"` & toàn bộ module nghiên cứu SLM)
- `CODE_COMMIT` = e2fdfa03c5eae2cb605d2a8fc252afc9351a37b2 (tích hợp chung với `interactive-geometry-exploration` lên `origin/main`; `WT-MAIN`/local `main` giữ nguyên @ `fe18bab4…`)
- `CLASSIFICATION` = PRODUCT_FUNCTIONAL_COMPLETION_SOURCE_RELEASED + INTEGRATED_FRONTEND_RELEASE_VERIFIED + ADMIN_FUNCTIONAL_COMPLETION_VERIFIED + ACCOUNT_LIFECYCLE_VERIFIED + FRONTEND_OPTIMIZATION_VERIFIED + POSTGRESQL_16_VERIFIED + RESEND_LIVE_UNVERIFIED + BACKEND_DEPLOYMENT_PENDING
- `PRODUCT_CHANGE` = YES (Resend `EMAIL_MAX_PER_DAY` + `is_definite_non_delivery` + `_reserve_volume_slot`/`_release_volume_slot` + `emailDiagnostics` + OTP/`MAX_PASSWORD_LENGTH`/anti-enumeration; Admin DB probe `SELECT 1` + `dialect_name` fix + động head `ScriptDirectory` `a4d7e2b9c5f1` + `dbPoolSupported` + nullable `None` + `localOcrAvailable` + `guestTrialLimit`/`allowNewRegistrations`/`maintenanceMode` + `AdminUpdateUserBody` `422` & `bonusQuotaToday` + inline edit + audit search/filter/pagination; `/history` sidebar auto-expand + `#composer-server-status-notice`; Frontend tách `scene3d-validate.ts`/`post-auth-restoration.ts` [loại `scene3d-model/chart/metadata` khỏi `entry.js` → `498,343 B`] + preload `/s/:shareId` + flush nháp `beforeunload`/`visibilitychange` + reset cache `/api/health` + tái sử dụng raycaster & `cancelHoverRaf` + dọn CSS)
- `MODEL_REQUEST_COUNT` = 0 external (0 live Gemini calls, 0 live Resend emails; `ALLOW_LIVE_AI=0`, `EMAIL_ENABLED=false`)
- `CORRECTS` = NONE
- `CORRECTED_BY` = NONE
- `VERIFICATION` = REPORT.md; run.json (`tsc -b && vite build` `exit 0`, `index-DTPQ2WsH.js` = `498,343 B` sau tích hợp; **PostgreSQL 16.6 `21/21 PASS`** [`274.30s` tái kiểm trên candidate tích hợp `e2fdfa03…`]; `vercel_production_verification_20261207.json` xác minh `https://hoclieu.tech` live; bảo toàn toàn bộ bằng chứng PFC H4: Full Vitest `216/216` files / `2,460/2,460` tests PASS, Backend 18 SQLite suites `218 passed`, `email_smoke_test.py --check`, E2E `3×7` `168` ô PASS)
- `LIMITATIONS` = RESEND_LIVE_UNVERIFIED; DEFERRED_BY_OWNER — BACKEND_RESEARCH_IN_PROGRESS (`interactive-geometry-exploration` / SS2); P24 — NOT EXECUTED; BACKEND_DEPLOYMENT_PENDING (chưa triển khai backend production).

## WAVE_ID = AXO_ADAPTIVE_ILLUSTRATION_DISPLAY

- `RUN_ID` = adaptive-illustration-display
- `REPORT` = docs/evaluation/geometry/runs/adaptive-illustration-display/ILLUSTRATION_MODE_REPORT.md
- `ARTIFACT_DIRECTORY` = docs/evaluation/geometry/runs/adaptive-illustration-display
- `START_BASE` = 2e67558d10729edb0fd2e5031e15cc546842198b (origin/main; tích hợp cô lập hoàn chỉnh, giữ nguyên cây dirty ngoài phạm vi trên `WT-MAIN` và retire sạch Nhóm B `3d-capture/4`)
- `CODE_COMMIT` = 77ccbdb803ca37b02d9e417588942b6b1d384fe7 · 02085d47a84b71450171bb921315b7748bf9dc21 (23 file sản phẩm/kiểm thử cho `svg-illustration/2@2.1` + `docs/CODE_INDEX.md`; giữ `CACHE_VERSION="166"`, `11` `.svg` tĩnh & `templates.tsx` nguyên byte)
- `CLASSIFICATION` = ADAPTIVE_ILLUSTRATION_DISPLAY_CLOSED + ILLUSTRATION_MODE_SOURCE_RELEASED + FRONTEND_RELEASED + PRODUCT_BACKEND_SOURCE_RELEASED + PERSONAL_PREVIEW_CAPTURE_RETIRED
- `PRODUCT_CHANGE` = YES (`svg-illustration/2@2.1` tổng quát 0-WebGL, `markOwnedBatchScene3D` + `freezeImmutableScene3D` đóng băng bất biến lười cho `WeakMap` chỉ trên snapshot bất biến, `hasExactRevisionMatch` tuyệt đối, `pendingQueue` đồng thời `<= 2` + `latestTokenBySavedId`, `libraryFetchSeq`/`libraryMutationSeq` + `cancelResponseBody`, điều tiết khung hình `SAVED_CARDS_MOUNT_SLICE=12` + `MAX_BATCH_COMMIT_SLICE=8` + scheduler `4/4`, retire `3d-capture/4` đã lưu trữ SHA-256)
- `MODEL_REQUEST_COUNT` = 0 external (0 live Gemini calls, 0 live Resend sends)
- `CORRECTS` = NONE
- `CORRECTED_BY` = NONE
- `VERIFICATION` = ILLUSTRATION_MODE_REPORT.md; EVALUATION_RESULTS.json (`adaptive-illustration-eval/5`); run.json; screenshots/ (RC phát hành `77ccbdb80` + `02085d47a`: `tsc=0`, `vite build=0` [156 modules, `index-BePzNlLJ.js=557,159B < 563,200B`, `LibraryView-Bdj5MO7f.js=163,489B`, `has3dCapture=false`, `hasThree=false`], **Full Vitest `215/215` files / `2,454/2,454` tests PASS**, Backend Pytest **`103/103` PASS**, `code-index-sync.test.ts` `3/3` PASS, E2E thật **`16/16` PASS** incl. `row15` & `row14b_404`, Đa trình duyệt **`9/9` PASS** `0` WebGL `0px` tràn, 63-ca MicroBench `63/63 semanticReadability` / steady cold `p95=7.2ms<=25ms` / warm `p95=0.4ms<=1ms`, Scale `N=12,30,48,100` **`12/12 PASS <= 50.0ms` & `0` `longTasksGt50ms`**, Vercel Live `https://hoclieu.tech` PASS [`index-BePzNlLJ.js`, `etag "d5d4da3e9e65b435d6047ae27744c2de"`, `404` fail-closed `/api/health` & `/illustrations`], Archive `retired-personal-preview-3d-capture-4-20261206` `0` safety hits + restore dry-run PASS, `lock_cache_identity --verify`, `freeze_evaluation_candidate --verify-historical`, `audit_docs_information_architecture`, `check_publication_safety --head` & `--range`)
- `LIMITATIONS` = POSTGRESQL_16_VERIFICATION_NOT_RUN; PHYSICAL_DEVICE_VERIFICATION — NOT RUN; DEFERRED_BY_OWNER — BACKEND_RESEARCH_IN_PROGRESS; P24 — NOT EXECUTED; NO_MANUAL_1TO1_PARITY_CLAIM.

## WAVE_ID = AXO_INTEGRATED_PRODUCT_RELEASE

- `RUN_ID` = integrated-product-release
- `REPORT` = docs/evaluation/geometry/runs/integrated-product-release/INTEGRATED_PRODUCT_RELEASE_REPORT.md
- `ARTIFACT_DIRECTORY` = docs/evaluation/geometry/runs/integrated-product-release
- `START_BASE` = 8ce1866a1 (origin/main; bảo toàn nguyên vẹn Nhóm A `11` `.svg`, Thư viện 2 tab, Share Dialog tinh giản `0` WebGL của `b3a5c0c63` & loại bỏ Nhóm B `3d-capture/4`)
- `CODE_COMMIT` = 653d5f373 · c28f85e21 · b71942e10 · 59b9bebb0 · 9d8dfa04a · 3f0b679de · a44a74519 (tổng hợp 4 chiến dịch gốc + SVG LF hygiene + hoàn thiện Account Recovery & SQLite concurrency)
- `CLASSIFICATION` = INTEGRATED_PRODUCT_RELEASE_CLOSED + ACCOUNT_RECOVERY_RELEASED + FRONTEND_RELEASED + PRODUCT_BACKEND_SOURCE_RELEASED + RESEND_IMPLEMENTATION_VERIFIED + RESEND_MOCK_INTEGRATION_VERIFIED + RESEND_LIVE_VERIFICATION_NOT_RUN + POSTGRESQL_16_VERIFICATION_NOT_RUN + PERSONAL_PREVIEW_ROLLOUT_DEFERRED_BY_OWNER
- `PRODUCT_CHANGE` = YES (Backend Auth/Resend rollback/Guest trial/Admin/Diagnostics/Personal Library DP-2/Sharing hardening + `_user_recovery_lock` SQLite RLock & PG `FOR UPDATE` + Frontend Mobile/Camera/Landing/Admin CSV/Workspace/Auth/DP-2/Account Recovery `/forgot-password` + `backend_unreachable` tối giản + synchronous double-submit & route-race guards + `.gitattributes` SVG `eol=lf`; `CACHE_VERSION="166"`, core AI/Geometry & research worktrees nguyên vẹn)
- `MODEL_REQUEST_COUNT` = 0 external (0 Gemini calls, 0 live Resend emails, 1/4 Resend quota preserved; `EMAIL_ENABLED=false` local outbox mock)
- `CORRECTS` = NONE
- `CORRECTED_BY` = NONE
- `VERIFICATION` = INTEGRATED_PRODUCT_RELEASE_REPORT.md; PRODUCT_COMPLETION_MATRIX.md; VERIFICATION_RESULTS.json; run.json (Closure `3f0b679de` + `a44a74519`: `tsc=0`, `tsc -b=0`, `vite build=0` [143 modules, `/assets/index-TxtYnWcG.js`, `DIST_SVG_COUNT=11`, `DIST_WEBP_COUNT=0`, `LEAK_COUNT=0`], **Full Vitest `212/212` files [2,422/2,422 tests PASS]**, Backend 6 files **`140 passed, 2 upstream warnings`** + Resend `--check` PASS, Cross-browser `Chromium/Firefox/WebKit` + `Pixel 7` mobile smoke PASS, `lock_cache_identity.py --verify`, `freeze_evaluation_candidate.py --verify-historical`, `audit_docs_information_architecture.py`, `code-index-sync.test.ts` [`3/3`], `check_publication_safety.py --range origin/main..HEAD` PASS)
- `LIMITATIONS` = PERSONAL_PREVIEW_ROLLOUT_DEFERRED_BY_OWNER; RESEND_LIVE_VERIFICATION_NOT_RUN; POSTGRESQL_16_VERIFICATION_NOT_RUN; PHYSICAL_DEVICE_VERIFICATION — NOT RUN; DEFERRED_BY_OWNER — BACKEND_RESEARCH_IN_PROGRESS; P24 — NOT EXECUTED.

## WAVE_ID = AXO_GEOMETRY_THUMBNAIL_LIBRARY_REFINEMENT

- `RUN_ID` = geometry-thumbnail-library-refinement
- `REPORT` = docs/evaluation/geometry/runs/geometry-thumbnail-library-refinement/LIBRARY_REFINEMENT_REPORT.md
- `ARTIFACT_DIRECTORY` = docs/evaluation/geometry/runs/geometry-thumbnail-library-refinement
- `START_BASE` = 753745ebfba4bd09d0d09c0a9ae6b91e45329b0c (origin/main; tích hợp cô lập hoàn toàn khỏi 4 campaign chưa commit khác & Nhóm B `3d-capture/4`)
- `CODE_COMMIT` = b3a5c0c63 (25 file sản phẩm & kiểm thử Nhóm A: 11 static SVG `frontend/public/assets/library/samples/*.svg`, `sample-thumbnail-assets.ts`, `LibraryView.tsx` 2 tab, `ShareSimulationDialog.tsx` tinh giản + `SharedSimulationView.tsx`/`sharing.ts`/`icons.tsx`/`store.ts`/`global.css`, gỡ hoàn toàn preview workbench)
- `CLASSIFICATION` = GEOMETRY_THUMBNAIL_LIBRARY_REFINEMENT_CLOSED + GROUP_A_RELEASED + PERSONAL_PREVIEW_ROLLOUT_DEFERRED_BY_OWNER
- `PRODUCT_CHANGE` = YES (11 `.svg` tĩnh chuẩn `Informative Mathematical Illustration`, `SampleCardThumbnail` kèm fallback `<CatalogSamplePreview>`, Share tinh giản 0-WebGL 1 nút `Sao chép liên kết` + `IconShare2` không hộp bao + mobile floating sheet + thống nhất `/s/:shareId`; `CACHE_VERSION="166"`, `templates.tsx`, backend & 4 research worktrees nguyên vẹn)
- `MODEL_REQUEST_COUNT` = 0 external (0 Gemini calls, 0 live Resend sends, 1/4 Resend quota preserved)
- `CORRECTS` = NONE
- `CORRECTED_BY` = NONE
- `VERIFICATION` = LIBRARY_REFINEMENT_REPORT.md; OWNER_ACCEPTANCE_CHECKLIST.md; GEOMETRY_THUMBNAIL_DESIGN.md; THUMBNAIL_ARCHITECTURE.md; VERIFICATION_RESULTS.json; FINAL_REVIEW_EVIDENCE.json; run.json; scripts/validate_final_11_release.py; screenshots/after/* (RC cô lập `b3a5c0c63`: `validate_final_11_release.py` 11/11 `MATHEMATICALLY_VERIFIED`, `tsc=0`, `vite build=0` [5.72s, `143` modules, `LEAK_COUNT=0`, `DIST_SVG_COUNT=11`], **Full Vitest `211/211` files [2,408/2,408 tests PASS]**, `verify_rc_release_e2e.mjs` Chromium/Firefox/WebKit + Desktop/iPad/Mobile PASS `0` errors `0px` overflow, `lock_cache_identity.py --verify`, `freeze_evaluation_candidate.py --verify-historical`, `check_publication_safety.py`, `audit_docs_information_architecture.py`)
- `LIMITATIONS` = PERSONAL_PREVIEW_ROLLOUT_DEFERRED_BY_OWNER (`3d-capture/4` không gộp vào `main`); PHYSICAL_DEVICE_VERIFICATION — NOT RUN; DEFERRED_BY_OWNER — BACKEND_RESEARCH_IN_PROGRESS; P24 — NOT EXECUTED.
## WAVE_ID = AXO_SESSION1_MODEL1_FINAL_STABILIZATION_HANDOFF

- `RUN_ID` = model1-final-stabilization-handoff
- `REPORT` = docs/evaluation/geometry/runs/model1-final-stabilization-handoff/REPORT.md
- `ARTIFACT_DIRECTORY` = docs/evaluation/geometry/runs/model1-final-stabilization-handoff
- `START_BASE` = 4b01d10a128e84d4e82a4e14369783c6d48ab443
- `CODE_COMMIT` = feat/model1-development-optimization (SS1 Final Stabilization: VN02/VN06 classroom openers & particle tails, VN20/VN21 nonum/midpoint-on-segment/khi-cat/base-center/isosceles-apex/xuong-dist, local_clause_refs_wire.py C1 duplicate-id & m-area guards + tightened C2 qty_tokens cutting IP3-41 raw hallucinations 13->7 and lifting r2 28->29, D1 MISSING_DIMENSION no-retry + slm_inference_calls telemetry; Exit B + Exit C STOP_AT_OWNER_REVIEW)
- `CLASSIFICATION` = SS1_STABILIZATION + INTEGRATION_HANDOFF + STOP_AT_OWNER_REVIEW
- `PRODUCT_CHANGE` = YES (slm_verified_normalizer.py, compositional_clause_analysis.py, local_geometry_parser.py, local_clause_refs_wire.py, adaptive_input_router.py; default AxoV9/active_model.json, simulation/**, main.py, adapter4_route.py untouched)
- `MODEL_REQUEST_COUNT` = 0 external, offline paired audit & C2/C3/J4/legacy-1077, real Chromium E2E (Phase12_Live_24 15/20+4/4, COMP-02 SERVED, EXPOSED_POST_PUBLICATION Phase13_PostPub_54 H2H Arm H 39/42+12/12 vs AxoV10-R 39/42+12/12, 0 wrong_served), Docker Linux 4c4g PASSED 7/7 (255.03 MiB)
- `CORRECTS` = AXO_SESSION1_MODEL1_SEMANTIC_ROBUSTNESS_SIMULATION_CORRECTION (Exit A lock-vs-target reconciliation -> PARTIAL_DEVELOPMENT_ONLY; step2 entity_correct=0/41 scorer erratum -> 36/41; Ind-54 marked EXPOSED_POST_PUBLICATION_REGRESSION_ONLY; 10 SS1-owned phrasing/wire issues closed)
- `CORRECTED_BY` = NONE
- `VERIFICATION` = ACCEPTANCE_RECONCILIATION_AND_ERRATA.json; STABILIZATION_VERIFICATION_AND_GRAMMAR_AUDIT.json; LIVE_CYCLE2_STABILIZATION_24_E2E.json; LIVE_CYCLE2_POSTPUB_54_H2H_E2E.json; CANDIDATE_SELECTION_DECISION.json; INTEGRATED_READINESS_AND_BLOCKERS.json; SUPPORTED_CAPABILITY_MATRIX.json; EXPOSURE_REGISTRY.json; SHARED_CONTRACT_AND_INTEGRATION_HANDOFF.md; STORAGE_LIFECYCLE_AUDIT.json; REPORT.md; run.json
- `LIMITATIONS` = EXIT_B_DEVELOPMENT_CANDIDATE_QUALIFICATION_PENDING + EXIT_C_INTEGRATION_BLOCKED (`STOP_AT_OWNER_REVIEW`: SLM positive subset remains weak (`0/3` Live-24, `1/4` PostPub-54), no unexposed SS1 holdout remains (`Ind-54` `EXPOSED_POST_PUBLICATION_REGRESSION_ONLY`, `H-1` `NOT_MEASURED`), downstream F1–F6 blockers remain `OPEN`)

## WAVE_ID = AXO_SESSION1_MODEL1_SEMANTIC_ROBUSTNESS_SIMULATION_CORRECTION

- `RUN_ID` = model1-semantic-robustness-simulation-correction
- `REPORT` = docs/evaluation/geometry/runs/model1-semantic-robustness-simulation-correction/MODEL1_PHASE13_REPORT.md
- `ARTIFACT_DIRECTORY` = docs/evaluation/geometry/runs/model1-semantic-robustness-simulation-correction
- `START_BASE` = c2155192c6bb98845b805498bc5cdf2857c43e2f
- `CODE_COMMIT` = feat/model1-development-optimization (Phase 13 Cycle 1 neuro-symbolic separation: context-conditioned dynamic r2 GBNF + forced eff_cache_prompt=False + cube equal_length decoupling + oblique_prism guard + VN20 existential/meta normalizer + F3 bounded_fallback_r2_v10; Arm H selected as SS1 dev candidate; production/main deferred at OWNER_REVIEW)
- `CLASSIFICATION` = SS1_DEVELOPMENT + NEURO_SYMBOLIC_GENERALIZATION + SIMULATION_FIRST_CORRECTION + STOP_AT_OWNER_REVIEW
- `PRODUCT_CHANGE` = YES (local_clause_refs_wire.py, local_slm_extractor.py, slm_verified_normalizer.py, compositional_clause_analysis.py, adaptive_input_router.py, local_slm_runtime.py, hybrid_offline.py, runtime_identity.py; default AxoV9/AxoV10-R, active_model.json, simulation/**, main.py untouched)
- `MODEL_REQUEST_COUNT` = 0 external, offline paired 8-arm diagnosis, 5-workload F1-F4 comparison, live Chromium E2E (24-case Cycle 1 + 54-case 0-overlap head-to-head Arm H vs Arm D), 13 legacy suites (1077 cases) + Prospective-75_text + PERT-ABC, dual+1 SS2 replay (fc9a4bf662, 9a7c73c5e, 96f940810), Docker Linux 4c/4G offline
- `CORRECTS` = NONE
- `CORRECTED_BY` = AXO_SESSION1_MODEL1_FINAL_STABILIZATION_HANDOFF (reconciles Exit A to PARTIAL_DEVELOPMENT_ONLY, fixes entity_correct=0/41 scorer erratum -> 36/41, tags Ind-54 EXPOSED_POST_PUBLICATION_REGRESSION_ONLY, and closes 10 SS1-owned phrasing/wire issues)
- `VERIFICATION` = PHASE12_DISCREPANCY_AND_FAILURE_TAXONOMY.json; STORAGE_LIFECYCLE_AUDIT.json; SEMANTIC_CAPABILITY_INVENTORY.json; PAIRED_WIRE_AND_MODEL_DIAGNOSIS.json; NEURO_SYMBOLIC_ARCHITECTURE_AUDIT.json; ADAPTIVE_WIRE_STRATEGY_EVALUATION.json; LIVE_CYCLE1_DEVELOPMENT_REGRESSION.json; TARGETED_LEARNING_DECISION.json; SIMULATION_FEASIBILITY_WITHOUT_NUMERICS.json; SIMULATION_FIRST_SEMANTIC_CONTRACT.json; SS2_COMPATIBILITY_REPLAY.json; STUDENT_ANSWER_DISCLOSURE_AUDIT.json; PERMANENT_EVALUATION_FRAMEWORK.json; EXPOSURE_REGISTRY.json; LIVE_INDEPENDENT_ACCEPTANCE_E2E.json; LIVE_PRODUCT_REGRESSION_E2E.json; LEGACY_AND_REGRESSION_QUALIFICATION.json; LINUX_4C4G_QUALIFICATION.json; SUPPORTED_CAPABILITY_MATRIX.json; CANDIDATE_SELECTION_DECISION.json; INTEGRATED_READINESS_AND_BLOCKERS.json; SHARED_CONTRACT_AND_INTEGRATION_HANDOFF.md; MODEL1_PHASE13_REPORT.md; run.json
- `LIMITATIONS` = ACCEPTED_AS_SS1_DEVELOPMENT_CANDIDATE (`Arm_H_P11Q5_F3_bounded_fallback_r2_v10`) & DEFERRED_FOR_PRODUCTION_MAIN (`STOP_AT_OWNER_REVIEW`: `HTTP_STUDENT_ANSWER_DISCLOSURE_RELEASE_BLOCKER`, `BLK-P12-SS2-MIDPOINT-MISSING-GOAL`, `BLK-P12-ADAPTER4-PRIME-SECTION-LABEL`, `BLK-P13-REGISTRY-OBLIQUE-PRISM-MATCH`, `CONTRACT_C1_UNNAMED_CURVED_SOLIDS` remain open; `INDEPENDENT_H1_VALIDATION = NOT_MEASURED`; `PRODUCTION_DEPLOYMENT_VERIFIED = NO`)

## WAVE_ID = AXO_SESSION1_MODEL1_LIVE_SEMANTIC_SIMULATION_INTEGRATION

- `RUN_ID` = model1-live-semantic-simulation-integration
- `REPORT` = docs/evaluation/geometry/runs/model1-live-semantic-simulation-integration/MODEL1_PHASE12_REPORT.md
- `ARTIFACT_DIRECTORY` = docs/evaluation/geometry/runs/model1-live-semantic-simulation-integration
- `START_BASE` = cccfca2262b2e948d699554505bdcfec15125acb
- `CODE_COMMIT` = feat/model1-development-optimization (Phase 12 Step 3.3 SS1 runtime/cache/parser/normalizer/r2-wire fixes + live Chromium E2E, dual-snapshot SS2 replay & direct P11 Q5 legacy qualification; default AxoV10-R + P8-S preserved)
- `CLASSIFICATION` = SS1_LIVE_VALIDATION + ROOT_CAUSE_REMEDIATION + SIMULATION_INTEGRATION_BLOCKERS_AT_OWNER_REVIEW
- `PRODUCT_CHANGE` = YES (hybrid_offline.py wire/recovery cache isolation & readiness telemetry, adaptive_input_router.py effective wire propagation, local_geometry_parser.py pyramid/sphere/section/midpoint/highlight generalizations, slm_verified_normalizer.py v4 Cho truoc & post-deu polarity-guarded, local_clause_refs_wire.py unique sphere quote recovery; default AxoV10-R + P8-S and simulation/** untouched)
- `MODEL_REQUEST_COUNT` = 0 external, offline Chromium WebGL E2E (24 THPT cases + 2 cache hits), Workstream C (12 probes), diagnostic (14 cases), dual SS2 replay (fc9a4bf662 & 9a7c73c5e), direct IP3-41 (3 arms) + 13 long legacy suites + Prospective-75_text + Perturbation I2 (18 probes) + Docker Linux 4c/4g
- `CORRECTS` = NONE
- `CORRECTED_BY` = NONE
- `VERIFICATION` = BASELINE_AND_PHASE11_AUDIT.json; STORAGE_LIFECYCLE_AUDIT.json; SIMULATION_FIRST_SEMANTIC_CONTRACT.json; QUALIFY_WITHOUT_NUMERIC_ANSWERS.json; STUDENT_ANSWER_DISCLOSURE_AUDIT.json; PRE_FIX_DIAGNOSIS.json; ROOT_CAUSE_ATTRIBUTION.json; LIVE_BROWSER_E2E_EVALUATION.json; LIVE_HTTP_EVALUATION.json; REAL_OUTPUT_QUALIFICATION.json; RUNTIME_AND_LIVE_PERFORMANCE.json; SS2_COMPATIBILITY_REPLAY.json; LEGACY_AND_GENERALIZATION_QUALIFICATION.json; LINUX_4C4G_QUALIFICATION.json; SHARED_CONTRACT_AND_SS2_HANDOFF.md; CANDIDATE_SELECTION_DECISION.json; INTEGRATED_READINESS_AND_BLOCKERS.json; MODEL1_PHASE12_REPORT.md; run.json
- `LIMITATIONS` = BLOCKED_PENDING_ROOT_CAUSE_CORRECTION & STOP_AT_OWNER_REVIEW (Gate 1 unseen live 10/20 = 50.0% < 78% with 7/10 SLM r2 weight/wire failures & IP3-41 r2 = 8/41, HTTP_STUDENT_ANSWER_DISCLOSURE_RELEASE_BLOCKER 9/10 served leak answers to student, SS2 bridge.py:1061 8/8 midpoint MISSING_GOAL on fc9a4bf662 & 9a7c73c5e, ADAPTER4 P12L-REC-02 _prime PREVIEW_RESULT_INVALID); default AxoV10-R + P8-S retained (41/41 IP3-41 preserved); Full T3, Candidate 167, and independent H-1 NOT_MEASURED

## WAVE_ID = AXO_SESSION1_MODEL1_SEMANTIC_RELIABILITY_HYBRID

- `RUN_ID` = model1-semantic-reliability-hybrid
- `REPORT` = docs/evaluation/geometry/runs/model1-semantic-reliability-hybrid/MODEL1_PHASE11_REPORT.md
- `ARTIFACT_DIRECTORY` = docs/evaluation/geometry/runs/model1-semantic-reliability-hybrid
- `START_BASE` = 1d2fed641
- `CODE_COMMIT` = feat/model1-development-optimization (Phase 11 OPTION_A opt-in candidate AxoP11R2Mixed-Q5_K_M + fixed P11-Hybrid; default AxoV10-R + P8-S untouched)
- `CLASSIFICATION` = SS1_DEVELOPMENT + HYBRID_ROUTING_FIX + GBNF_TIGHTENING + CONTROLLED_SFT_Q5_K_M + SS2_IMMUTABLE_COMPATIBILITY + LINUX_4C4G_QUALIFICATION
- `PRODUCT_CHANGE` = YES (adaptive_input_router.py raw escalation for r2, local_slm_extractor.py disable r2 n_predict retry ladder, local_slm_runtime.py experimental model_key guard, local_clause_refs_wire.py tightened v2 GBNF; default AxoV10-R + P8-S preserved)
- `MODEL_REQUEST_COUNT` = 0 external, offline local SFT Run 1/2 + quantization/holdout/IP3-41/Prospective-75 + Docker Linux 4c/4g qualification
- `CORRECTS` = AXO_SESSION1_MODEL1_SEMANTIC_LEARNING_GENERALIZATION (prose SS2 tar SHA erratum in SHARED_CONTRACT_IMPLEMENTATION_HANDOFF.md)
- `CORRECTED_BY` = NONE
- `VERIFICATION` = PHASE10_EVIDENCE_AUDIT.json; HYBRID_ROUTING_DIAGNOSIS_AND_EVALUATION.json; SEMANTIC_FAILURE_ATTRIBUTION.json; DATASET_AUDIT_AND_NONOVERLAP.json; TRAINING_CURRICULUM_AND_LEARNING_CURVES.json; QUANTIZATION_DIAGNOSIS.json; ISOLATED_AND_HYBRID_EVALUATION.json; LEGACY_REGRESSION_EVALUATION.json; SS2_COMPATIBILITY_REPLAY.json; SHARED_CONTRACT_IMPLEMENTATION_HANDOFF.md; LINUX_4C4G_QUALIFICATION.json; CANDIDATE_SELECTION_DECISION.json; INTEGRATED_READINESS_AND_BLOCKERS.json; run.json
- `LIMITATIONS` = OWNER_REVIEW; default AxoV10-R + P8-S retained (active_model.json untouched); L6, Full T3 and independent H-1 NOT_MEASURED

## WAVE_ID = AXO_SESSION1_MODEL1_SEMANTIC_LEARNING_GENERALIZATION

- `RUN_ID` = model1-semantic-learning-generalization
- `REPORT` = docs/evaluation/geometry/runs/model1-semantic-learning-generalization/MODEL1_PHASE10_REPORT.md
- `ARTIFACT_DIRECTORY` = docs/evaluation/geometry/runs/model1-semantic-learning-generalization
- `START_BASE` = 72c65fb06
- `CODE_COMMIT` = feat/model1-development-optimization (Phase 10 opt-in candidate; default AxoV10-R untouched)
- `CLASSIFICATION` = SS1_DEVELOPMENT + OPT_IN_CLAUSE_REFS_V2_WIRE + CURRICULUM_LEARNING_EVALUATION + SS2_IMMUTABLE_COMPATIBILITY
- `PRODUCT_CHANGE` = YES (opt-in experimental compact_clause_refs_v2 wire and GBNF grammar; default AxoV10-R + P8-S preserved)
- `MODEL_REQUEST_COUNT` = 0 external, offline local SLM training & evaluation + Docker 4c/4g qualification
- `CORRECTS` = NONE
- `CORRECTED_BY` = AXO_SESSION1_MODEL1_SEMANTIC_RELIABILITY_HYBRID (prose SS2 tar SHA erratum only; JSON artifacts intact)
- `VERIFICATION` = FAILURE_ATTRIBUTION_AND_TRAINING_DIAGNOSIS.json; REPRESENTATION_ABLATION_RESULTS.json; DATASET_AUDIT_AND_NONOVERLAP.json; TRAINING_CURRICULUM_AND_LEARNING_CURVES.json; ISOLATED_AND_HYBRID_EVALUATION.json; SS2_COMPATIBILITY_REPLAY.json; LINUX_4C4G_QUALIFICATION.json; CANDIDATE_SELECTION_DECISION.json; SHARED_CONTRACT_IMPLEMENTATION_HANDOFF.md; run.json
- `LIMITATIONS` = OWNER_REVIEW; default AxoV10-R + P8-S retained (isolated holdout 59.4% < 72% threshold); L6, Full T3 and independent H-1 NOT_MEASURED

## WAVE_ID = AXO_SESSION1_MODEL1_SEMANTIC_REPRESENTATION

- `RUN_ID` = model1-semantic-representation
- `REPORT` = docs/evaluation/geometry/runs/model1-semantic-representation/MODEL1_PHASE9_REPORT.md
- `ARTIFACT_DIRECTORY` = docs/evaluation/geometry/runs/model1-semantic-representation
- `START_BASE` = 0f4b4eeeb
- `CODE_COMMIT` = c1151b4d70a81411ca4c7af2d6bf0502d0f1c43f
- `CLASSIFICATION` = SS1_DEVELOPMENT + OPT_IN_ENTITY_REFERENCE_WIRE + SS2_IMMUTABLE_COMPATIBILITY
- `PRODUCT_CHANGE` = YES (experimental compact reference rows and deterministic lowering)
- `MODEL_REQUEST_COUNT` = 0 external, bounded local evaluation
- `CORRECTS` = NONE
- `CORRECTED_BY` = NONE
- `VERIFICATION` = SEMANTIC_REPRESENTATION_QUALIFICATION.json; MODEL1_PHASE9_EXPERIMENT_RESULTS.json; MODEL1_PHASE9_COMPARISON.json; MODEL1_DATASET_AND_LEARNING_REPORT.json; GEOMETRY_SEMANTIC_CAPABILITY_MATRIX.json; SHARED_CONTRACT_IMPLEMENTATION_HANDOFF.md; run.json
- `LIMITATIONS` = OWNER_REVIEW; integrated cache, student HTTP projection, Full T3, L6 and independent H-1 pending

## WAVE_ID = AXO_SESSION1_MODEL1_LEARNED_SEMANTICS

- `RUN_ID` = model1-learned-semantics
- `REPORT` = docs/evaluation/geometry/runs/model1-learned-semantics/MODEL1_PHASE8_REPORT.md
- `ARTIFACT_DIRECTORY` = docs/evaluation/geometry/runs/model1-learned-semantics
- `START_BASE` = a4bacf65f
- `CODE_COMMIT` = 170251f706c3f7c9831a54eeb00ee02ab493977a
- `CLASSIFICATION` = SS1_DEVELOPMENT + VERIFIED_SYNTHETIC_LEARNING_DATA + SS2_IMMUTABLE_COMPATIBILITY_SNAPSHOT
- `PRODUCT_CHANGE` = YES (typed missing-operand diagnostics)
- `MODEL_REQUEST_COUNT` = 0 external, local AxoV10-R evaluation
- `CORRECTS` = NONE
- `CORRECTED_BY` = NONE
- `VERIFICATION` = MODEL1_PHASE8_EXPERIMENT_RESULTS.json; MODEL1_PHASE8_COMPARISON.json; MODEL1_DATASET_AND_LEARNING_REPORT.json; MODEL1_PHASE8_RUNTIME_QUALIFICATION.json; GEOMETRY_SEMANTIC_CAPABILITY_MATRIX.json; SHARED_CONTRACT_IMPLEMENTATION_HANDOFF.md; run.json
- `LIMITATIONS` = OWNER_REVIEW; P6-C and AxoV10-R retained; integrated cache, Full T3, L6 and independent H-1 gates pending

## WAVE_ID = AXO_SESSION1_MODEL1_COMPOSITIONAL_SEMANTICS

- `RUN_ID` = model1-compositional-semantics
- `REPORT` = docs/evaluation/geometry/runs/model1-compositional-semantics/MODEL1_PHASE7_REPORT.md
- `ARTIFACT_DIRECTORY` = docs/evaluation/geometry/runs/model1-compositional-semantics
- `START_BASE` = cfd1b19bd41dce3f21cef7b534b0f5889118a2c4
- `CODE_COMMIT` = 7b5e1d3131ebea9d508459bf8a1d7f8f9fb8c53c
- `CLASSIFICATION` = SS1_DEVELOPMENT + SS2_IMMUTABLE_COMPATIBILITY_SNAPSHOT + INTERNAL_CONSTRUCTION_WITNESS_EVALUATION
- `PRODUCT_CHANGE` = YES (compositional triangle operand binding and grounded section hosts)
- `MODEL_REQUEST_COUNT` = 0 external, AxoV10-R local
- `CORRECTS` = NONE
- `CORRECTED_BY` = NONE
- `VERIFICATION` = MODEL1_PHASE7_EXPERIMENT_RESULTS.json; MODEL1_PHASE7_COMPARISON.json; GEOMETRY_SEMANTIC_CAPABILITY_MATRIX.json; MODEL1_DATASET_AND_LEARNING_REPORT.json; SHARED_CONTRACT_IMPLEMENTATION_HANDOFF.md; run.json
- `LIMITATIONS` = OWNER_REVIEW; coordinated cache and integration gates pending; Full T3, full L6 and independent H-1 unmeasured

## WAVE_ID = AXO_SESSION1_MODEL1_CONSTRUCTION_SEMANTICS

- `RUN_ID` = model1-construction-semantics
- `REPORT` = docs/evaluation/geometry/runs/model1-construction-semantics/MODEL1_PHASE6_REPORT.md
- `ARTIFACT_DIRECTORY` = docs/evaluation/geometry/runs/model1-construction-semantics
- `START_BASE` = 73707f435dad6bc04044c787e9389f2b51d9993d
- `CODE_COMMIT` = 205c607323bb030a0e85c2e286c8dfd9ebcdf9a8
- `CLASSIFICATION` = SS1_DEVELOPMENT + SS2_IMMUTABLE_COMPATIBILITY_SNAPSHOT + CONSTRUCTION_WITNESS_INTERNAL_EVALUATION
- `PRODUCT_CHANGE` = YES (described construction operands, declared axial sections, refusal metadata)
- `MODEL_REQUEST_COUNT` = 0 external; AxoV10-R local
- `CORRECTS` = NONE
- `CORRECTED_BY` = NONE
- `VERIFICATION` = MODEL1_PHASE6_EXPERIMENT_RESULTS.json; MODEL1_PHASE6_COMPARISON.json; GEOMETRY_SEMANTIC_CAPABILITY_MATRIX.json; SS2_CAPABILITY_DELTA.json; SHARED_CONTRACT_IMPLEMENTATION_HANDOFF.md; run.json
- `LIMITATIONS` = OWNER_REVIEW; shared contract and coordinated cache lock pending; independent H-1 and full L6 unmeasured

## WAVE_ID = AXO_SESSION1_MODEL1_CAPABILITY_SYNC

- `RUN_ID` = model1-capability-sync
- `REPORT` = docs/evaluation/geometry/runs/model1-capability-sync/MODEL1_PHASE5_REPORT.md
- `ARTIFACT_DIRECTORY` = docs/evaluation/geometry/runs/model1-capability-sync
- `START_BASE` = e3ff15d1a3e0a75e9a428b9e689d45eabcda70ee
- `CODE_COMMIT` = 22373cca07a12adc8bbf810683e556de0d5ff37c
- `CLASSIFICATION` = SS1_DEVELOPMENT + SS2_IMMUTABLE_COMPATIBILITY_SNAPSHOT + INTERNAL_HOLDOUT + HISTORICAL_SCORING_CORRECTION
- `PRODUCT_CHANGE` = YES (grounded hosted-sphere target binding in SS1)
- `MODEL_REQUEST_COUNT` = 0 external, AxoV10-R local
- `CORRECTS` = AXO_SESSION1_MODEL1_CAPABILITY_CLOSURE
- `CORRECTED_BY` = NONE
- `VERIFICATION` = MODEL1_PHASE5_EXPERIMENT_RESULTS.json; MODEL1_PHASE5_COMPARISON.json; GEOMETRY_SEMANTIC_CAPABILITY_MATRIX.json; SS2_CAPABILITY_DELTA.json; SS1_SS2_CAPABILITY_SYNC_HANDOFF.md; run.json
- `LIMITATIONS` = OWNER_REVIEW; P4-C runtime preset retained; independent H-1 and coordinated freeze pending; C1–C5 boundaries remain

## WAVE_ID = AXO_SESSION1_MODEL1_CAPABILITY_CLOSURE

- `RUN_ID` = model1-capability-closure-reliability-coordinated-integration
- `REPORT` = docs/evaluation/geometry/runs/model1-capability-closure-reliability-coordinated-integration/MODEL1_PHASE4_REPORT.md
- `ARTIFACT_DIRECTORY` = docs/evaluation/geometry/runs/model1-capability-closure-reliability-coordinated-integration
- `CODE_COMMIT` = e3ff15d1a3e0a75e9a428b9e689d45eabcda70ee
- `CLASSIFICATION` = HISTORICAL_SS1_DEVELOPMENT_BASELINE
- `PRODUCT_CHANGE` = YES (P4-C selected development profile)
- `MODEL_REQUEST_COUNT` = 0 external
- `CORRECTS` = NONE
- `CORRECTED_BY` = AXO_SESSION1_MODEL1_CAPABILITY_SYNC
- `VERIFICATION` = MODEL1_PHASE4_EXPERIMENT_RESULTS.json; GEOMETRY_SEMANTIC_CAPABILITY_MATRIX.json; run.json
- `LIMITATIONS` = Phase 5 records the correct positive-probe denominator and adjudicates the four historical construction-only EMPTY_ANSWERS flags.
## WAVE_ID = AXO_SS2_CPPFV

- `RUN_ID` = construction-presentation-policy-final-validation
- `REPORT` = docs/evaluation/geometry/runs/construction-presentation-policy-final-validation/FINAL_MASTER_REPORT.md
- `ARTIFACT_DIRECTORY` = docs/evaluation/geometry/runs/construction-presentation-policy-final-validation
- `START_BASE` = 7ded6e49400a110c969a763781a678a557bc57a5 (SS2 WT-01 `feat/geometry-model2-development`, GCRPQ baseline)
- `CODE_COMMIT` = pending-cppfv-ss2-local-commit (`git_diff_app_src_sha256=724a86b4e0d83eab86d8b33243e0f6b7c5136da8949a02fe9c21155654e85053`, locked before internal holdout eval, 0 post-holdout product edits)
- `CLASSIFICATION` = GENERALIZED_PRESENTATION_POLICY + THREE_TIER_LANGUAGE + DAG_MULTI_GOAL_FOLDING + AUXILIARY_LIFECYCLE + VALIDATOR_19_INVARIANTS + CHROMIUM_86_VISUAL_ACCEPTANCE
- `PRODUCT_CHANGE` = YES (`AXO_VACL_MODE = "off"`, `CACHE_VERSION = "166"`, `DEFAULT_SEARCH_ENGINE = "optimized"`, `DEFAULT_MODEL2_POLICY_PROFILE = "v5_shipped"`, frozen `Rel98` `efc30dde...` & `operator_contract_hash_v2 = be5d09cbf387319c` intact; 3-tier non-paraphrase language normalization, DAG multi-goal readout folding preserving standalone OBSERVATION, generalized auxiliary visibility lifecycle & dihedral witness suppression, 19-invariant validator)
- `MODEL_REQUEST_COUNT` = 0 external (0 Gemini calls, `$0.00` spend; exact kernel, Headless Chromium SwiftShader & local ASGI step-editor worker only)
- `CORRECTS` = NONE
- `CORRECTED_BY` = NONE
- `VERIFICATION` = FINAL_MASTER_REPORT.md; PRESENTATION_POLICY_QUALIFICATION.json; OWNER_VISUAL_REVIEW_GUIDE.md; COORDINATED_INTEGRATION_HANDOFF.md; SCREENSHOT_MANIFEST.json; run.json; SHA256SUMS.txt; preregistered/{internal_holdout_set,tested_source_identity}.json; tools/{cppfv_common,run_cppfv_eval,render_cppfv_chromium,compose_cppfv_visuals,reproduce_cppfv}.{py,mjs}; visual/*.png (19 PNGs, 6.308 MiB)
- `LIMITATIONS` = INTERNAL_HOLDOUT_NOT_PASSED (internal_holdout_20: 17/17 positive L4/continuity/provenance/multiplan/19-check-validator/editability & 3/3 negative fail-closed, 16/17 strict automated due to pre-existing validate_projected_student_bundle ctx_only regex false positive on Step 0 INIT given premise MQ=4a matching q1='4a' in CPPFV_IH_09_SKEW_MULTIPLAN with 0 UI/step 1-4 leaks and product frozen post-holdout per section 9.3; not_claimed_as_external_validation=true); REGRESSION_33_PASSED=33/33 (MISSING_GOAL preserved on P10V-6); DIAGNOSTIC_OLD_BLIND=14/14 pos + 2/2 neg (closing BLIND_04/08/09 multi-goal); OFFICIAL_SAMPLES_VALIDATOR=22/22 (legacy snapshots lack coordinate_frame_id & point_provenance); VALIDATOR_19_MEDIAN_MS=1.066 (p95=2.103, max=7.149 across 64 cases); CHROMIUM_WEBGL=86/86 (0 console/page errors, 10/10 behavioral proofs incl. diff_back=0.0 across 4 families, Teacher Step Editor + Student HTTP 403); FRONTEND_GEOMETRY_VITEST=102/102 (1432/1432) + build clean; BACKEND_14_SUITES=106 passed, 2 deselected (@pytest.mark.postgres; test_session2_learnable_policy_and_closure.py:250 pre-existing 7ded6e4940 raw PSG period logged separately); UI_FALLBACK_SUBTITLE_AND_IH17_BADGE_NOTES_LOGGED=true; CONTINUAL_LEARNING_EFFECTIVENESS_NOT_ESTABLISHED=true; UI_REDESIGN_DEFERRED_TO_INTEGRATION=true; OWNER_VISUAL_REVIEW_PENDING=true; OWNER_INTEGRATION_APPROVAL_PENDING=true; CANDIDATE_167_CREATED=false; PRODUCTION_DEPLOYMENT_VERIFIED=false; INDEPENDENT_H1_VALIDATED=false

## WAVE_ID = AXO_SS2_GCRPQ

- `RUN_ID` = generalized-construction-reliability-pedagogical-qualification
- `REPORT` = docs/evaluation/geometry/runs/generalized-construction-reliability-pedagogical-qualification/FINAL_MASTER_REPORT.md
- `ARTIFACT_DIRECTORY` = docs/evaluation/geometry/runs/generalized-construction-reliability-pedagogical-qualification
- `START_BASE` = 96f940810841467df06950a2bed25a6c2897d6b6 (SS2 WT-01 `feat/geometry-model2-development`, CRPF baseline)
- `CODE_COMMIT` = pending-gcrpq-ss2-local-commit (`git_diff_app_src_sha256=4dfbc6fcf0da787e8e147b657bd1cda6e811220a2e15d450ba69a8155a5af9d1`, locked before blind eval, 0 post-blind code edits)
- `CLASSIFICATION` = GENERALIZED_ROOT_CAUSE_FIXES + RUNTIME_VALIDATOR_11_INVARIANTS + BLIND_16_QUALIFICATION + CHROMIUM_69_VISUAL_ACCEPTANCE + TEACHER_PREMISE_ISOLATION
- `PRODUCT_CHANGE` = YES (`AXO_VACL_MODE = "off"`, `CACHE_VERSION = "166"`, `DEFAULT_SEARCH_ENGINE = "optimized"`, `DEFAULT_MODEL2_POLICY_PROFILE = "v5_shipped"`, frozen `Rel98` `efc30dde...` intact; word-boundary unit inference, orphan computation-point exclusion, cone/dihedral exact witnesses, 3-level copy dedup, exact rational solid-face/lifecycle flags, 11-invariant validator, 5-way feedback DB isolation)
- `MODEL_REQUEST_COUNT` = 0 external (0 Gemini calls, `$0.00` spend; exact kernel, Headless Chromium SwiftShader & local ASGI step-editor worker only)
- `CORRECTS` = NONE
- `CORRECTED_BY` = NONE
- `VERIFICATION` = FINAL_MASTER_REPORT.md; GENERALIZED_CAPABILITY_AND_ROOT_CAUSE_MATRIX.json; CONSTRUCTION_SEMANTIC_AND_VISIBILITY_QUALIFICATION.json; GENERALIZATION_AND_VALIDATOR_QUALIFICATION_REPORT.json; OWNER_VISUAL_REVIEW_GUIDE.md; COORDINATED_INTEGRATION_HANDOFF.md; SCREENSHOT_MANIFEST.json; SHA256SUMS.txt; run.json; receipts/{cycle0_preflight_receipt,tested_source_identity,regression_33_after_summary,blind_16_qualification_results,official_22_samples_audit,validator_overhead_benchmark,learning_safety_receipt,test_execution_receipt,cleanup_receipt}.json; tools/reproduce_gcrpq.py
- `LIMITATIONS` = INDEPENDENT_QUALIFICATION_NOT_PASSED (blind_strict=13/16: 11/14 positive + 2/2 negative DEGENERATE_CONSTRUCTION; blind_hard_math_and_safety=16/16 with 14/14 GOAL_VERIFIED 20.0/20 rubric; 3/14 multi-goal cases BLIND_04/08/09 failed validator check #8 REDUNDANT_TRAILING_MEASURE_STEP on 2nd goal OBSERVATION step without post-blind tuning); REGRESSION_PASSED=33/33 (MISSING_GOAL preserved on P10V-6); OFFICIAL_SAMPLES_AUDITED=22/22 (0 'Kết luận mục tiêu'); MUTATION_DETECTION=14/14; VALIDATOR_MEDIAN_OVERHEAD_MS=0.911 (mean=1.083ms, 3.695% of compile); CHROMIUM_WEBGL=69/69 (0 console/page errors, diff_restored=0.0, Teacher live edit + DB INELIGIBLE_PREMISE_MUTATED + Student HTTP 403); FRONTEND_GEOMETRY_VITEST=101/101 (1430/1430) + build clean; BACKEND_10_SUITES=83 passed, 2 deselected (@pytest.mark.postgres); CONTINUAL_LEARNING_EFFECTIVENESS_NOT_ESTABLISHED=true; UI_REDESIGN_DEFERRED_TO_INTEGRATION=true; OWNER_VISUAL_REVIEW_PENDING=true; OWNER_INTEGRATION_APPROVAL_PENDING=true; CANDIDATE_167_CREATED=false; PRODUCTION_DEPLOYMENT_VERIFIED=false; INDEPENDENT_H1_VALIDATED=false

## WAVE_ID = AXO_SS2_CRPF

- `RUN_ID` = construction-reasoning-pedagogical-fidelity
- `REPORT` = docs/evaluation/geometry/runs/construction-reasoning-pedagogical-fidelity/FINAL_MASTER_REPORT.md
- `ARTIFACT_DIRECTORY` = docs/evaluation/geometry/runs/construction-reasoning-pedagogical-fidelity
- `START_BASE` = 9a7c73c5e11d100fd9c48d951cfd7ba3a0f86099 (SS2 WT-01 `feat/geometry-model2-development`, UCPFSQ baseline)
- `CODE_COMMIT` = pending-crpf-ss2-local-commit (`backend/app/simulation/construction/{educational_presentation,graph,presentation_adapter}.py`, `frontend/src/simulations/domains/geometry/{scene3d-view.tsx,axo-ui-ux-and-pedagogical-presentation-audit.test.tsx}`, `backend/tests/{test_crpf_point_provenance_and_pedagogy.py,geometry/test_session2_learnable_policy_and_closure.py}`)
- `CLASSIFICATION` = POINT_PROVENANCE + CONSTRUCTION_REASONING_PEDAGOGY + D4_SOURCE_FIDELITY + WORKSTREAM_G2_SPHERE_TIMELINE + CHROMIUM_55_GENERALIZATION
- `PRODUCT_CHANGE` = YES (`AXO_VACL_MODE = "off"`, `CACHE_VERSION = "166"`, `DEFAULT_SEARCH_ENGINE = "optimized"`, `DEFAULT_MODEL2_POLICY_PROFILE = "v5_shipped"`, frozen `Rel98` `efc30dde...` intact; unified proof/frame coordinate lookup, point_provenance & interior base-edge 3-perp witness, skew_check phase wording, D4 label preservation, Workstream G2 4-beat sphere timeline + transient radius guide)
- `MODEL_REQUEST_COUNT` = 0 external (0 Gemini calls, `$0.00` spend; exact kernel, Headless Chromium SwiftShader & local ASGI step-editor worker only)
- `CORRECTS` = NONE
- `CORRECTED_BY` = NONE
- `VERIFICATION` = FINAL_MASTER_REPORT.md; POINT_PROVENANCE_AND_CONSTRUCTION_REASONING_REPORT.json; PEDAGOGICAL_STEP_QUALITY_AND_GENERALIZATION_REPORT.json; OWNER_VISUAL_REVIEW_GUIDE.md; COORDINATED_INTEGRATION_HANDOFF.md; SCREENSHOT_MANIFEST.json; SHA256SUMS.txt; run.json; receipts/cycle0_preflight_receipt.json; receipts/source_change_manifest.json; receipts/test_receipts.json; receipts/cleanup_receipt.json; tools/reproduce_crpf.py
- `LIMITATIONS` = GENERATED_AND_GENERALIZATION_RUBRIC=33/33 (21 UCPFSQ + 12 generalization, 20.0/20, L4 strict_node_replay=True, 0 boilerplate/ID leaks/answer leaks); OFFICIAL_SAMPLES_AUDITED=22/22 (0 boilerplate); CHROMIUM_WEBGL=55/55 (0 console/page errors, 46 curated proofs + 6 contact sheets visually verified, wall-clock sphere 4-beat telemetry & Student HTTP 403 RBAC + Teacher live step editing verified); MISSING_GOAL_BOUNDARY_PRESERVED=true; CONTINUAL_LEARNING_EFFECTIVENESS_NOT_ESTABLISHED=true; UI_REDESIGN_DEFERRED_TO_INTEGRATION=true; OWNER_VISUAL_REVIEW_PENDING=true; OWNER_INTEGRATION_APPROVAL_PENDING=true; CANDIDATE_167_CREATED=false; PRODUCTION_DEPLOYMENT_VERIFIED=false; INDEPENDENT_H1_VALIDATED=false

## WAVE_ID = AXO_SS2_UCPFSQ

- `RUN_ID` = unified-construction-presentation-final-ss2-qualification
- `REPORT` = docs/evaluation/geometry/runs/unified-construction-presentation-final-ss2-qualification/FINAL_MASTER_REPORT.md
- `ARTIFACT_DIRECTORY` = docs/evaluation/geometry/runs/unified-construction-presentation-final-ss2-qualification
- `START_BASE` = c1183d7f1702e94335301cfefe5799164103ae9c (SS2 WT-01 `feat/geometry-model2-development`, CPSEQ ancestor `28b0d933a92c3d0a899826cdff7d6ab0ae5faf54`)
- `CODE_COMMIT` = pending-ucp-ss2-local-commit (`educational_presentation.py`, `graph.py`, `presentation_adapter.py`, `construction_continuity.py`, `vacl/{schema,edit_bridge,curator,preference_bridge,trainer}.py`, `frontend/src/components/{ConstructionPlanSwitcher,SimulationWorkspace}.tsx`, `frontend/src/simulations/domains/geometry/{scene3d-model,scene3d-semantic-policy,scene3d-view,scene3d-auxiliary,scene3d-camera,Scene3DExplorer}`, `frontend/src/styles/global.css`)
- `CLASSIFICATION` = UNIFIED_EDUCATIONAL_PRESENTATION + CHROMIUM_43_VISUAL_QUALIFICATION + INLINE_SWITCHER_AND_CLEAN_UI + VACL_DIAGNOSIS_AND_ELIGIBILITY_CLARIFICATION + HISTORICAL_FREEZE_RECONCILIATION
- `PRODUCT_CHANGE` = YES (`AXO_VACL_MODE = "off"`, `CACHE_VERSION = "166"`, `DEFAULT_SEARCH_ENGINE = "optimized"`, `DEFAULT_MODEL2_POLICY_PROFILE = "v5_shipped"`, frozen `Rel98` `efc30dde...` intact; upright pyramids, single-step sphere, reversible circumsphere auxiliary hiding, selective `Xem giải thích`, compact inline `Cách 1/N`, removed `#dock-goal-summary`, VACL eligibility split & optional `proximal_anchored` trainer)
- `MODEL_REQUEST_COUNT` = 0 external (0 Gemini calls, `$0.00` spend; exact kernel, Headless Chromium SwiftShader & local 98D linear Rel98 diagnosis only)
- `CORRECTS` = NONE
- `CORRECTED_BY` = NONE
- `VERIFICATION` = FINAL_MASTER_REPORT.md; UNIFIED_PRESENTATION_AND_VISIBILITY_REPORT.json; SAMPLE_AND_GENERATED_VISUAL_QUALIFICATION_REPORT.json; STEP_CONTENT_EDITOR_AND_RBAC_REPORT.json; VACL_FINAL_QUALIFICATION_REPORT.json; OWNER_VISUAL_REVIEW_GUIDE.md; COORDINATED_INTEGRATION_HANDOFF.md; run.json; SCREENSHOT_MANIFEST.json; SHA256SUMS.txt; receipts/cycle0_preflight_receipt.json; receipts/historical_baseline_reconciliation.json; receipts/cleanup_receipt.json
- `LIMITATIONS` = GENERATED_RUBRIC_MEAN=20.0/20 (21/21, L0-L4 strict_node_replay=True, 0 boilerplate/ID leaks); OFFICIAL_SAMPLES_AUDITED=22/22 (0 boilerplate); CHROMIUM_WEBGL=43/43 (0 console/page errors Student, 0 #dock-goal-summary, 0 student pencils, desktop/mobile switcher + reversible hiding + Teacher Step Editor live verified); MISSING_GOAL_BOUNDARY_PRESERVED=true; CONTINUAL_LEARNING_EFFECTIVENESS_NOT_ESTABLISHED (Adam zero-moment reset L2=1.5813 diagnosed vs proximal_anchored L2=0.0179 with 0/208 solve regressions and 0 answer mismatches, development_185 already saturated under Rel98 50/54 vs 50/54 blind_solved_delta=0 so Rel98 retained untouched); OWNER_VISUAL_REVIEW_PENDING=true; OWNER_INTEGRATION_APPROVAL_PENDING=true; HTTP_STUDENT_ANSWER_DISCLOSURE_RELEASE_BLOCKER_CLOSED=false; PRODUCTION_DEPLOYMENT_VERIFIED=false; INDEPENDENT_H1_VALIDATED=false

## WAVE_ID = AXO_SS2_ECQCLQ

- `RUN_ID` = educational-construction-quality-continual-learning-qualification
- `REPORT` = docs/evaluation/geometry/runs/educational-construction-quality-continual-learning-qualification/FINAL_MASTER_REPORT.md
- `ARTIFACT_DIRECTORY` = docs/evaluation/geometry/runs/educational-construction-quality-continual-learning-qualification
- `START_BASE` = 696838f6c8334678339025c72ecf521fb2453ebc (SS2 WT-01 `feat/geometry-model2-development` post-VACL baseline)
- `CODE_COMMIT` = pending-ecq-ss2-local-commit (`educational_presentation.py`, `graph.py`, `presentation_adapter.py`, `vacl/{schema,edit_bridge,curator,preference_bridge,trainer,orchestrator}.py`, `test_ecq_educational_construction_and_vacl.py`, `test_vacl_closed_loop_implementation.py`, `test_session2_quality_closure.py`)
- `CLASSIFICATION` = EDUCATIONAL_PROGRESSIVE_CONSTRUCTION + CHROMIUM_VISUAL_ACCEPTANCE_27 + TEACHER_ADMIN_RBAC_HARDENING + VACL_SIGNAL_REPLAY_FIX_AND_PREREGISTERED_CALIBRATION
- `PRODUCT_CHANGE` = YES (`AXO_VACL_MODE = "off"`, `CACHE_VERSION = "166"`, `DEFAULT_SEARCH_ENGINE = "optimized"`, `DEFAULT_MODEL2_POLICY_PROFILE = "v5_shipped"`, frozen `Rel98` `efc30dde...` intact; additive `educational_presentation.py` + `CONSTRUCT_BASE`/`HEIGHT`/`LATERAL_BOUNDARY`/`TRANSLATED_FACE`/`CLOSE_SOLID` progression + section `geometry_progress` + `AUTHORIZED_TRAINING_ROLES={'teacher','admin'}` + `goal_aware_state_signature` + `preserve_rel98_replay_balance=True`)
- `MODEL_REQUEST_COUNT` = 0 external (0 Gemini calls, `$0.00` spend; exact kernel, Headless Chromium SwiftShader & local 98D linear Rel98 calibration only)
- `CORRECTS` = NONE
- `CORRECTED_BY` = NONE
- `VERIFICATION` = FINAL_MASTER_REPORT.md; EDUCATIONAL_CONSTRUCTION_QUALITY_REPORT.json; SAMPLE_REFERENCE_AND_PRESENTATION_CONTRACT.md; STEP_EDITOR_AND_RBAC_QUALIFICATION_REPORT.json; VACL_LEARNING_EFFECTIVENESS_REPORT.json; OWNER_VISUAL_REVIEW_GUIDE.md; COORDINATED_INTEGRATION_HANDOFF.md; SCREENSHOT_MANIFEST.json; SHA256SUMS.txt; run.json; reproduce_ecq.py; preregistered/independent_qualification_cohort.json; preregistered/learning_calibration_protocol.json; receipts/cleanup_receipt.json; receipts/cycle0_preflight_receipt.json
- `LIMITATIONS` = EDUCATIONAL_RUBRIC_MEAN=20.0/20 (21/21, 0 premature solid step 0, 27/27 Chromium WebGL healthy, 242 PNG + 6 contact sheets); TEACHER_ADMIN_RBAC_BLOCKED=15/15; MISSING_GOAL_BOUNDARY_PRESERVED=true (P10V-tetrahedron-midpoint_construction-6); SYNTHETIC_TEACHER_ROLE_FEEDBACK_ONLY (17 dev185 cases, 3 ops, 3 families); REGRESSION_ELIMINATED_PROMOTION_GATE_NOT_MET_REL98_RETAINED (cfg1_fb_only_no_replay 0 regressions on 208 cases [9.601->9.572 exp], AMOCL dev 0.8667->0.8667, sealed 32-case cohort 28/28+4/4 saturated by Rel98 so L1_meaningful_gain_on_independent_eval=false); HTTP_STUDENT_ANSWER_DISCLOSURE_RELEASE_BLOCKER_CLOSED=false; PRODUCTION_DEPLOYMENT_VERIFIED=false; INDEPENDENT_H1_VALIDATED=false

## WAVE_ID = AXO_SS2_VACL_IMPLEMENTATION

- `RUN_ID` = verified-autonomous-continual-learning-implementation
- `REPORT` = docs/evaluation/geometry/runs/verified-autonomous-continual-learning-implementation/FINAL_MASTER_REPORT.md
- `ARTIFACT_DIRECTORY` = docs/evaluation/geometry/runs/verified-autonomous-continual-learning-implementation
- `START_BASE` = ae98268faf6ea750a0aa178f27be3f716a22816f (SS2 WT-01 `feat/geometry-model2-development`, frozen `backend/app` tree `38432de48f5cc07d807b57775e4b65928a67c39e`)
- `CODE_COMMIT` = pending-vacl-ss2-local-commit (`backend/app/simulation/construction/vacl/*` + scoped edits in `graph.py`, `step_editor.py`, `integration.py` + `test_vacl_closed_loop_implementation.py`)
- `CLASSIFICATION` = SS2_VACL_CLOSED_LOOP_CORE + B7B_EDITOR_INTEROP + 98D_PREFERENCE_BRIDGE + DURABLE_ORCHESTRATOR + ISOLATED_REGISTRY_ROLLBACK + SVAF_VISUAL_LABEL_FIXES
- `PRODUCT_CHANGE` = YES (`AXO_VACL_MODE = "off"` default, `CACHE_VERSION = "166"` unchanged, `DEFAULT_SEARCH_ENGINE = "optimized"` & `DEFAULT_MODEL2_POLICY_PROFILE = "v5_shipped"` preserved, frozen `Rel98` `efc30dde...` intact; additive `vacl/` package + B7b step_0/alias/recompute interop + 4 learner display label fixes)
- `MODEL_REQUEST_COUNT` = 0 external (0 Gemini calls, `$0.00` spend; pure exact kernel & local 98D linear Rel98 training/replay only)
- `CORRECTS` = NONE
- `CORRECTED_BY` = NONE
- `VERIFICATION` = FINAL_MASTER_REPORT.md; VACL_IMPLEMENTATION_MANIFEST.json; CONSTRUCTION_EDITOR_AND_VERIFIED_FEEDBACK_REPORT.json; MODEL2_PREFERENCE_DATA_AND_TRAINING_PROVENANCE.json; AUTONOMOUS_TRAINING_AND_MODEL_LIFECYCLE_REPORT.json; CLOSED_LOOP_LEARNING_QUALIFICATION_REPORT.json; VACL_COORDINATED_INTEGRATION_HANDOFF.md; run.json; SHA256SUMS.txt; preregistered/data_roles_and_gates.json; preregistered/implementation_allowlist.json; raw/cycle0_preflight_receipt.json; raw/cycle2_17_scenarios_receipt.json; raw/trainer_parity_receipt.json; raw/cycle4_closed_loop_receipt.json; raw/visual_label_verification.json; raw/vacl_pytest_receipt.json
- `LIMITATIONS` = CLOSED_LOOP_LEARNING_MECHANISM_VERIFIED=true; CONTINUAL_LEARNING_EFFECTIVENESS_NOT_ESTABLISHED (honest L2 eval on Fresh56/Holdout150/35 AMOCL dev groups rejected non-improving candidate via L1_meaningful_gain_on_independent_eval=false while H1..H8 passed); PRODUCTION_AUTONOMOUS_LEARNING_QUALIFIED=false; INTEGRATED_SYSTEM_QUALIFIED=false; HTTP_STUDENT_ANSWER_DISCLOSURE_RELEASE_BLOCKER_CLOSED=false; INDEPENDENT_H1_VALIDATED=false; host_contended=true (SS1 train_phase11.py active concurrently)

## WAVE_ID = AXO_CANDIDATE_166_FREEZE_FINAL_RELEASE_GATE

- `RUN_ID` = candidate-166-freeze-final-release-gate
- `REPORT` = docs/evaluation/geometry/runs/candidate-166-freeze-final-release-gate/FINAL_MASTER_REPORT.md
- `ARTIFACT_DIRECTORY` = docs/evaluation/geometry/runs/candidate-166-freeze-final-release-gate
- `START_BASE` = b1fda9e30 (staged integration C165+main tip)
- `CODE_COMMIT` = b7a7bfc22 (CACHE_VERSION=166 + CRLF + C166 invalidation test) · a27ef9d02 (C165 archive manifest) · fa4a8f6dc (publication 57 + templates) · 309657d25 (Candidate 166 frozen)
- `CLASSIFICATION` = CANDIDATE_166_FREEZE + FULL_T3_AUTHORITATIVE_PASS + MINIMAL_MODEL_ARCHIVE_MANIFEST + PUBLICATION_GATE_23_PENDING
- `PRODUCT_CHANGE` = YES (CACHE_VERSION="166", semantic_environment_hash=e47b13a2da5acda4…, 161 files fa81ee0b86a86211…, auth-account-recovery CRLF fix, Candidate 165 archive preserved untouched at prior-EVALUATION_CANDIDATE-165.json)
- `MODEL_REQUEST_COUNT` = 0 external (0 Gemini calls, $0.00 spend; AxoV9 & Arm_C_Runtime_Adaptive_V5 local only)
- `CORRECTS` = AXO_CANDIDATE_165_STAGED_MAIN_INTEGRATION
- `CORRECTED_BY` = NONE
- `VERIFICATION` = FINAL_CANDIDATE_IDENTITY.json; INTEGRATION_FULL_T3_REPORT.json; FINAL_PUBLICATION_SAFETY_REPORT.json; OWNER_RELEASE_DECISION_LEDGER.json; MAIN_INTEGRATION_REPORT.md; CLEANUP_RECEIPT.json; DEVELOPMENT_BASELINE_HANDOFF.md; WORKTREE_TRANSITION_RECEIPT.json; MINIMAL_MODEL_ARCHIVE_MANIFEST.json; MODEL_ARCHIVE_SIZE_BREAKDOWN.json; MODEL_RESTORE_RUNBOOK.md; OWNER_CHECKPOINT_RESOLUTION.md; POST_MERGE_FULL_T3_REPORT.json; REMOTE_PUSH_RECEIPT.json; SESSION2_BASELINE_HANDOFF.md; FINAL_MASTER_REPORT.md; AGENT_HANDOFF_STATE.md; run.json; archive/prior-EVALUATION_CANDIDATE-165.json; candidate_166_refresh/pending_template_refresh.json
- `LIMITATIONS` = AI_FOUNDATION_INTEGRATION_COMPLETE=NO; CANDIDATE_165_PRESERVED=YES; CANDIDATE_166_PRESERVED=YES; CANDIDATE_166_FROZEN=YES; FINAL_PRODUCT_IDENTITY=CANDIDATE_166; CACHE_IDENTITY_VERIFIED=YES; INTEGRATION_FULL_T3_PASS=PASS (F1 15,934 pytest / 10 PG / Vitest clean rerun 207/207 [2,380/2,380; initial parallel run 1 WebGL frame flake] / F2-F6 PASS; 29 ops / 20 goals / 14 witness / 86 features); PUBLICATION_READY=PASS (57/57 APPROVED_BY_USER, 0 PENDING_OWNER_DECISION, 4/4 live scans PASS 0 violations); BACKUP_POLICY_RESOLVED=YES (DECOUPLE_OFF_HOST_MODEL_BACKUP_FROM_GIT_PUBLICATION, 5.705 GiB, 49/19 venv locks); EXTERNAL_BACKUP_VERIFIED=NO; EXTERNAL_BACKUP_BLOCKS_GIT_PUBLICATION=NO; MAIN_INTEGRATION_COMPLETE=NO (main=d5db916eb dirty=66 active 01:07-01:08 AM untouched, MAIN_AHEAD_OF_WT3=0); POST_MERGE_FULL_T3_PASS=NOT_EXECUTED; VERCEL_DEPLOYMENT_BOUNDARY_RESOLVED=NO (hoclieu.tech auto-deploys per VERCEL_DEPLOYMENT_RECEIPT.json); REMOTE_MAIN_PUBLISHED=NO; OLD_SESSION_WORKTREES_CLEANED=NO; SESSION1_NEW_WORKTREE_READY=NO; SESSION2_NEW_WORKTREE_READY=NO; CLEANUP_COMPLETE=YES (8 Docker images + 15 scratch files removed); PRODUCTION_RELEASE_READY=BLOCKED; EXTERNAL_INDEPENDENT_VALIDATION=NOT_MEASURED

## WAVE_ID = AXO_CANDIDATE_165_STAGED_MAIN_INTEGRATION

- `RUN_ID` = candidate-165-staged-main-integration
- `REPORT` = docs/evaluation/geometry/runs/candidate-165-staged-main-integration/FINAL_MASTER_REPORT.md
- `ARTIFACT_DIRECTORY` = docs/evaluation/geometry/runs/candidate-165-staged-main-integration
- `START_BASE` = d5db916ebe3b5d919afa616beafeafb4c66497d2 (main) + f55520fbdb832bc1c702c7704ae989bb83dc06cc (Candidate 165)
- `CODE_COMMIT` = 02d363bfb (merge) · 821536370 (Phase F4/C/F3) · d5aacc0d1 (worker isolation + SQLite/PG head test sync) · b1fda9e30 (test_postgres_axo_history_migration AXO_HEAD)
- `CLASSIFICATION` = STAGED_MAIN_INTEGRATION + PUBLICATION_LEDGER_57 + PHASE_F3_F4_C_REMEDIATION + PHASE_G_16_CHECKS + PG16_10_OF_10 + DOCKER_4C4G_NETNONE_VERIFIED + SESSION2_BASELINE_HANDOFF
- `PRODUCT_CHANGE` = YES (integrated main+C165 product 161 files b78e32a5b94dcca7…, e47b13a2da5acda4…; model2_advisor.py portable pure-stdlib path; Candidate 165 freeze 584548dc0/f8423d2a749ff48c… preserved untouched)
- `MODEL_REQUEST_COUNT` = 0 external (0 Gemini calls, $0.00 spend; AxoV9 & Arm_C_Runtime_Adaptive_V5 local only)
- `CORRECTS` = AXO_CANDIDATE_165_RELEASE_SECURITY_AND_MAIN_INTEGRATION_PREP
- `CORRECTED_BY` = AXO_CANDIDATE_166_FREEZE_FINAL_RELEASE_GATE
- `VERIFICATION` = OWNER_CHECKPOINT_RESOLUTION.md; EXACT_PUBLICATION_DISPOSITION_LEDGER.json; MODEL_EXTERNAL_BACKUP_REPORT.json; STAGED_INTEGRATION_REPORT.md; INTEGRATED_IDENTITY_REPORT.json; INTEGRATION_FULL_T3_REPORT.json; POST_MERGE_FULL_T3_REPORT.json; FINAL_PUBLICATION_SAFETY_REPORT.json; REMOTE_PUSH_RECEIPT.json; SESSION2_BASELINE_HANDOFF.md; FINAL_MASTER_REPORT.md; AGENT_HANDOFF_STATE.md; run.json
- `LIMITATIONS` = CANDIDATE_165_PRESERVED=YES; PUBLICATION_READY=BLOCKED (57 canon records: 22 pending incl CANON-PUB-002 fa87951a8d + blob 32ee88c2); EXTERNAL_BACKUP_VERIFIED=NO (12.718 GiB cache / 8.036 GiB curated); INTEGRATION_FULL_T3_PASS=NO (FUNCTIONAL_PASS_PRE_FREEZE_LOCK_DRIFT_EXPECTED: Check 1 on 821536370 15,905/27 [21 pre-freeze + 1 ext_evidence + 5 fixed & verified 70/70 + Check 14 235/235 + Check 15b PG16 10/10], Vitest 206/207 CRLF [8/8 LF]); MAIN_INTEGRATION_COMPLETE=NO (59 dirty items on main + Owner approval); POST_MERGE_FULL_T3_PASS=NOT_EXECUTED; VERCEL_DEPLOYMENT_BOUNDARY_RESOLVED=NO; REMOTE_MAIN_PUBLISHED=NO; Corrects prior claim-only 8.036 GiB package ambiguity, Phase F3 harness shim count (63 -> 88/89 bridged, 73/88 solved), model2_advisor.py host/isolation issue, and vercel_auto_deploy contradiction

## WAVE_ID = AXO_CANDIDATE_165_RELEASE_SECURITY_AND_MAIN_INTEGRATION_PREP

- `RUN_ID` = candidate-165-release-security-main-integration
- `REPORT` = docs/evaluation/geometry/runs/candidate-165-release-security-main-integration/FINAL_MASTER_REPORT.md
- `ARTIFACT_DIRECTORY` = docs/evaluation/geometry/runs/candidate-165-release-security-main-integration
- `START_BASE` = a52dbc20c (WT3 Candidate 165 finalized clean HEAD)
- `CODE_COMMIT` = pending-release-closure-commit (0 changes to frozen Candidate 165 product files; synced exact 17 already-Owner-approved entries from 07c7a705c into publication_exceptions.json + release security/payload/backup/gate/handoff deliverables)
- `CLASSIFICATION` = OWNERSHIP_AUDIT + CANDIDATE_165_PRESERVATION + PUBLICATION_EXCEPTION_RECONCILIATION + GIT_PAYLOAD_AUDIT + MODEL_ARTIFACT_PRESERVATION + PRE_MERGE_RELEASE_GATE_BLOCKED + SESSION2_BASELINE_HANDOFF
- `PRODUCT_CHANGE` = NO (all 153 Candidate 165 measured files, AxoV9/AxoV7 weights, and Model 2 V5 artifact untouched; NO merge, NO push, NO deploy executed)
- `MODEL_REQUEST_COUNT` = 0 external (0 Gemini calls, $0.00 spend; local product execution probe on 26 bridge-skipped + 7 projection + 6 curved cases using AxoV9 + Arm_C_Runtime_Adaptive_V5 only)
- `CORRECTS` = NONE
- `CORRECTED_BY` = AXO_CANDIDATE_165_STAGED_MAIN_INTEGRATION
- `VERIFICATION` = BASELINE_165_VERIFICATION.json; PUBLICATION_EXCEPTION_RECONCILIATION.json; OWNER_SECURITY_DECISION_PACKAGE.md; PUBLICATION_PAYLOAD_AUDIT.json; MODEL_EXTERNAL_BACKUP_REPORT.json; PRE_MERGE_RELEASE_GATE.json; MAIN_INTEGRATION_REPORT.md; POST_MERGE_FULL_T3_REPORT.json; FINAL_PUBLICATION_SAFETY_REPORT.json; REMOTE_PUSH_RECEIPT.json; SESSION2_BASELINE_HANDOFF.md; FINAL_MASTER_REPORT.md; AGENT_HANDOFF_STATE.md; run.json
- `LIMITATIONS` = PUBLICATION_READY=BLOCKED (campaign diff --range 6da4aeb10..HEAD=0 PASS, but --head=240 [12 branch traceback logs] and --range origin/main..HEAD=241 [incl. PUB-016 backend/.env.example fa87951a8d UNKNOWN_REQUIRES_OWNER, 8 synthetic test fixtures, 13 PY_TRACEBACK logs, blob 32ee88c2] stay BLOCKED); MAIN_WORKTREE_DIRTY_OWNERSHIP_CONFLICT (61 uncommitted entries on main eb46ce649); 13 merge-tree conflicts across 69/179 divergence; EXTERNAL_BACKUP_NOT_CONFIGURED (8.036 GiB package spec ready, base_hf/Qwen3-0.6B verified present on disk while v9_trainer_state.pt absent); MAIN_INTEGRATION_COMPLETE=NO; POST_MERGE_FULL_T3_PASS=NOT_EXECUTED; REMOTE_MAIN_PUBLISHED=NO (Vercel hoclieu.tech auto-deploy warning on push origin main); EXTERNAL_INDEPENDENT_VALIDATION=NOT_MEASURED

## WAVE_ID = AXO_LOCAL_NATIVE_FINALIZATION_LEARNED_POLICY_ADOPTION

- `RUN_ID` = local-native-finalization-learned-policy-adoption
- `REPORT` = docs/evaluation/geometry/runs/local-native-finalization-learned-policy-adoption/FINAL_MASTER_REPORT.md
- `ARTIFACT_DIRECTORY` = docs/evaluation/geometry/runs/local-native-finalization-learned-policy-adoption
- `START_BASE` = 6da4aeb10 (WT3, tag `rollback-pre-165-6da4aeb10`)
- `CODE_COMMIT` = f00231a4a (Gemini removal + local-only OCR boundary) · 47742a9f7 (Phase D D-144/SLM residual fixes) · 8a87bec5e (Phases F/G Model 2 Arm C & Scene3D) · cfa0aa99d (Phase H corrective lifecycle) · 03e5f6c05 (Phases I/J runtime + offline E2E) · beb4e4751 (Phases K/L artifact drills & 19-field traces) · 1a1efe88d (Phase M & Step 21 Owner deliverables) · 18c13ccb1 (Step 22 Arm C default + CACHE_VERSION=165 + Dockerfile `libgomp1`) · 215a243e7 (archive Candidate 164) · 584548dc0 / 5f6ffdfa7 (Candidate 165 freeze, 153 files `f8423d2a749ff48c`) · 982a5601e (legacy vision/live test alignment) · e22083487 (canonical docs sync & Final Full T3 Run #2 PASS: `15,843 passed / 0 failed` in `2245.18s`, Vitest `198/198` / `2,337/2,337` in `142.53s`)
- `CLASSIFICATION` = GEMINI_RUNTIME_REMOVAL + MODEL1_CLOSURE_WITHOUT_RETRAINING + MODEL2_V5_SELECTIVE_DEFAULT_ADOPTION (Arm_C_Runtime_Adaptive_V5) + SCENE3D_CAUSAL_QUALITY + CORRECTIVE_LEARNING_LIFECYCLE + WINDOWS_AND_LINUX_PROFILE_B_DEFAULT + OFFLINE_BROWSER_E2E_19 + ARTIFACT_READINESS_DRILLS + SCIENTIFIC_TRACES_IG32 + PUBLICATION_SECURITY_AUDIT + CANDIDATE_165_FREEZE + FULL_T3
- `PRODUCT_CHANGE` = YES (`backend/app/ai/gemini.py` deleted, cloud routes retired HTTP `503 INVALID_HYBRID_ROUTE_MODE`, `LocalImageOcrBoundary` fail-closed `503 LOCAL_ONLY_CLOUD_VISION_DISABLED`, `AXO_MODEL2_ADVISOR_MODE` default `"off"` → `"trained_policy"` via `Arm_C_Runtime_Adaptive_V5` V5 `bd190eae…` + M0 fallback, `runtime_identity.py` `trained_policy_identity` + `search_engine`, `CACHE_VERSION` 164 → 165, `backend/Dockerfile` `libgomp1`, Google Fonts CDN removed)
- `MODEL_REQUEST_COUNT` = 0 external (0 Gemini calls, `$0.00` spend; local `AxoV9` via `llama.cpp b12470` & local Model 2 V5 only)
- `CORRECTS` = NONE
- `CORRECTED_BY` = NONE
- `VERIFICATION` = BASELINE_164_VERIFICATION.json; GEMINI_DEPENDENCY_INVENTORY.json; GEMINI_RUNTIME_REMOVAL_REPORT.md; LOCAL_NATIVE_ARCHITECTURE_SPEC.md; LOCAL_MODEL1_QUALITY_REPORT.json; MODEL2_V5_EVIDENCE_AUDIT.json; MODEL2_DEFAULT_ADOPTION_PREREGISTRATION.md; MODEL2_DEFAULT_ADOPTION_EVALUATION.json; MODEL2_MULTIPLAN_PRESERVATION_REPORT.json; MODEL2_ADOPTION_DECISION.json; CONSTRUCTION_STEP_QUALITY_REPORT.json; VERIFIED_CORRECTIVE_LEARNING_LIFECYCLE.md; LOCAL_RUNTIME_ACCEPTANCE.json; OFFLINE_BROWSER_ACCEPTANCE.json; MODEL_ARTIFACT_READINESS_REPORT.json; SCIENTIFIC_CONSTRUCTION_METHOD_SPEC.md; CONSTRUCTION_EXECUTION_TRACES.json; SCIENTIFIC_REPRODUCIBILITY_REPORT.md; PUBLICATION_OWNER_DECISION_PACKAGE.md; FINAL_DEFAULT_ADOPTION_DECISION_MATRIX.json; FINAL_CANDIDATE_IDENTITY.json; FINAL_FULL_T3_REPORT.json; FINAL_MASTER_REPORT.md; AGENT_HANDOFF_STATE.md; pending_template_refresh.json; PROSPECTIVE_24_MODEL1_CASES.json; PROSPECTIVE_75_CONSTRUCTION_BENCHMARK.json; archive/prior-EVALUATION_CANDIDATE-164.json; run.json
- `LIMITATIONS` = EXTERNAL_INDEPENDENT_VALIDATION=NOT_MEASURED (H-1 protocol locked); EXTERNAL_BACKUP_NOT_CONFIGURED (missing `base_hf_local_dir` & `v9_trainer_state` on disk for LoRA resume, inference unaffected); PUBLICATION_READY=BLOCKED (`--range 6da4aeb10..HEAD=0` PASS, `--head`/`main..HEAD`/`origin/main..HEAD` blocked by 39 pending exceptions + blob `32ee88c2`); Phase I Windows Adaptive V5 SLM+DC `p95=8594.23ms` disclosed alongside clean post-freeze Windows default `p95=5646.93ms` & Linux Docker `axo-backend-c165:model1` `p95=6872.83ms`; Full T3 Run #1 disclosed `15,837/6` (5 legacy `f00231a4a` tests fixed in `982a5601e` + `CURRENT_STATE.md` `165` sync, 0 product bugs), resolved cleanly in Run #2 `15,843/0` (`2245.18s`) on `e22083487`

## WAVE_ID = AXO_COORDINATED_GEOMETRY_INTEGRATION_LEARNABLE_POLICY

- `RUN_ID` = coordinated-geometry-integration-learnable-policy
- `REPORT` = docs/evaluation/geometry/runs/coordinated-geometry-integration-learnable-policy/FINAL_MASTER_REPORT.md
- `ARTIFACT_DIRECTORY` = docs/evaluation/geometry/runs/coordinated-geometry-integration-learnable-policy
- `START_BASE` = e545fa129 / aa70455ca (Session 1+2 coordinated merge in WT3)
- `CODE_COMMIT` = cc70c7164 (Phase D Gram circumsphere + coincident-plane soundness closure) · 127087f67 (Model 2 V5 pin opt-in) · 69033171f (manage_model_artifacts V5) · fe740f878 (CACHE_VERSION=164 + cache lock); freeze 8dcdcfaee (152 files, tree ee00ee341e5dd9cc…, recorded 26c3e8672); Final Full T3 PASS on 2bcf2ffb3 (`15,831 passed / 0 failed`, Vitest `198/2,337`)
- `CLASSIFICATION` = COORDINATED_SESSION1_SESSION2_INTEGRATION + PHASE_D_SOUNDNESS_CLOSURE + PLANNER_SPEC_AND_QUALITY + MODEL2_V5_CORRECTIVE_TRAINING_AND_PIN + MODEL1_PRESERVATION + WINDOWS_AND_LINUX_4C4G_NETNONE_RUNTIME + PLAYWRIGHT_17_FLOWS + ARTIFACT_READINESS + PUBLICATION_AUDIT + CANDIDATE_164_FREEZE + FULL_T3
- `PRODUCT_CHANGE` = YES (CurvedSolid._radius_sq_cache Gram circumsphere closure, kc.co_truc require_euclidean guard, axo-construction-policy-v5.json pinned opt-in, manage_model_artifacts V5, CACHE_VERSION 163 → 164; HYBRID_ROUTE_MODE="local-only-scoped", AXO_DYNAMIC_CONSTRUCTION_MODE="experimental", AXO_MODEL2_ADVISOR_MODE="off" defaults preserved)
- `MODEL_REQUEST_COUNT` = 0 external (0 Gemini calls, $0.00 spend; local AxoV9 via llama.cpp b12470 & local Model 2 V5 only)
- `CORRECTS` = NONE
- `CORRECTED_BY` = NONE
- `VERIFICATION` = BASELINE_AND_OWNERSHIP_AUDIT.json; AUTHORITATIVE_GEOMETRY_OPERATOR_INVENTORY.json; INTEGRATED_CAPABILITY_MATRIX.json; COORDINATED_INTEGRATION_REPORT.md; GEOMETRY_SOUNDNESS_CLOSURE_REPORT.json; CONSTRUCTION_PLANNING_METHOD_SPEC.md; MODEL2_FEATURE_SCHEMA.json; MODEL2_TRAINING_PREREGISTRATION.md; MODEL2_DATASET_MANIFEST.json; MODEL2_TRAINING_REPORT.json; MODEL2_CORRECTIVE_LEARNING_REPORT.json; MODEL2_LOCAL_ABLATION_REPORT.json; MODEL2_ADOPTION_DECISION.json; CONSTRUCTION_EXECUTION_TRACES.json; SCIENTIFIC_METHOD_AND_REPRODUCIBILITY_REPORT.md; INTEGRATED_RUNTIME_ACCEPTANCE.json; MODEL_ARTIFACT_READINESS_REPORT.json; INTEGRATED_ACCEPTANCE_REPORT.json; PUBLICATION_OWNER_DECISION_PACKAGE.md; CANDIDATE_AND_CACHE_IDENTITY_RECEIPTS.json; FINAL_FULL_T3_RECEIPTS.json; FINAL_MASTER_REPORT.md; run.json
- `LIMITATIONS` = EXTERNAL_INDEPENDENT_VALIDATION=NOT_MEASURED; PRODUCTION_DEPLOYMENT_VERIFIED=NO; EXTERNAL_BACKUP_NOT_CONFIGURED (missing base_hf_local_dir & v9_trainer_state.pt); PUBLICATION_SAFETY_STATUS=BLOCKED_PENDING_OWNER_DECISION (336 pre-existing --head hits / 39 pending + blob 32ee88c2 + 2 rotation flags, 0 new in e545fa129..HEAD); Full T3 Run #1 on 8dcdcfaee disclosed 4 test/doc-pin failures remediated in 2bcf2ffb3 with 0 product changes

## WAVE_ID = AXO_LOCAL_NATIVE_DEFAULT_ADOPTION

- `RUN_ID` = local-native-default-adoption
- `REPORT` = docs/evaluation/geometry/runs/local-native-default-adoption/FINAL_MASTER_REPORT.md
- `ARTIFACT_DIRECTORY` = docs/evaluation/geometry/runs/local-native-default-adoption
- `START_BASE` = 0ce3514a3 (WT3)
- `CODE_COMMIT` = 812f6e739 (local-only-scoped source default + lowering/2 + normalizer v4 + CACHE_VERSION=163) · 7051fab20 (initial Candidate 163 freeze: FAILED 34 pytest in T3 #1) · b12be1a31 (declarative curved-kind lookup + legacy live test alignment) · e10fa4c5a (Final Candidate 163 freeze & T3 subject, 151 files, tree 114e627cd3c5d67b…)
- `CLASSIFICATION` = LOCAL_NATIVE_CONTRACT + ARCHITECTURE_AUDIT + CAPABILITY_MATRIX (28) + INTERNAL_PREREGISTERED_ABLATION (144 + unseen 40) + PHASE_D_REANALYSIS (105) + WINDOWS_LINUX_PERFORMANCE (2c/2g..4c/8g --network none) + CLASSROOM_CONCURRENCY (c=1..32) + FAULT_TOLERANCE (14/14) + ARTIFACT_READINESS + PUBLICATION_AUDIT + CANDIDATE_163_FREEZE + FULL_T3 + SESSION2_HANDOFF
- `PRODUCT_CHANGE` = YES (HYBRID_ROUTE_MODE default live → local-only-scoped, CACHE_VERSION 162 → 163, local-curved-sphere-lowering/2, slm-verified-normalizer v4, typed-fact-next/2 wire closure; AXO_DYNAMIC_CONSTRUCTION_MODE=experimental & AXO_MODEL2_ADVISOR_MODE=off unchanged)
- `MODEL_REQUEST_COUNT` = 0 external (0 Gemini calls, $0.00 spend; LEGACY_GEMINI_LIVE_ACCEPTANCE=SUPERSEDED_BY_LOCAL_NATIVE_CONTRACT, GEMINI_LIVE_EXECUTED=false; local AxoV9 via llama.cpp b12470 only)
- `CORRECTS` = NONE
- `CORRECTED_BY` = NONE
- `VERIFICATION` = LOCAL_NATIVE_ACCEPTANCE_CONTRACT.md; BASELINE_AND_OWNERSHIP_AUDIT.json; LOCAL_NATIVE_ARCHITECTURE_AUDIT.md; LOCAL_GEOMETRY_CAPABILITY_MATRIX.json; LOCAL_UNDERSTANDING_ACCEPTANCE_MANIFEST.json (SHA-256 7960dfbb…); LOCAL_UNDERSTANDING_ABLATION.json; LOCAL_RESIDUAL_FAILURE_MATRIX.json; MATHEMATICAL_CORRECTNESS_AND_GROUNDING_REPORT.json; LOCAL_RUNTIME_PERFORMANCE_REPORT.json; LOCAL_PERFORMANCE_OPTIMIZATION_REPORT.md; LINUX_RESOURCE_PROFILE_BENCHMARK.json; CLASSROOM_CONCURRENCY_BENCHMARK.json; LOCAL_ONLY_FAULT_TOLERANCE_REPORT.json; MODEL_ARTIFACT_READINESS_REPORT.json; DEFAULT_ADOPTION_DECISION_MATRIX.json; PUBLICATION_OWNER_DECISION_PACKAGE.md; CANDIDATE_AND_CACHE_IDENTITY_RECEIPTS.json; FINAL_FULL_T3_RECEIPTS.json; SESSION2_COORDINATED_INTEGRATION_HANDOFF.md; SESSION_ISOLATION_AUDIT.json; AGENT_HANDOFF_STATE.md; FINAL_MASTER_REPORT.md; run.json
- `LIMITATIONS` = LOCAL_NATIVE_PRODUCTION_READY=NO; Windows AxoV9 uncached p95 = 6,681.49 ms > 5,000 ms initial §10.4 threshold on DDR4 (PASS Stage 2 Profile B <= 10,000 ms; Linux 4c/4g = 4,303.96 ms PASS); corpora AUTHOR_CONSTRUCTED_INTERNAL_NON_BLIND (EXTERNAL_INDEPENDENCE=NOT_MEASURED); EXTERNAL_BACKUP_NOT_CONFIGURED (missing base_hf_local_dir & v9_trainer_state.pt); PUBLICATION_SAFETY_STATUS=BLOCKED_PENDING_OWNER_DECISION (39 historical pending exceptions + blob 32ee88c2 + 2 rotation flags); Session 2 integration (29 ops/86 features) deferred via handoff

## WAVE_ID = AXO_PRODUCTION_RUNTIME_DEFAULT_CUTOVER

- `RUN_ID` = production-runtime-default-cutover
- `REPORT` = docs/evaluation/geometry/runs/production-runtime-default-cutover/FINAL_MASTER_REPORT.md
- `ARTIFACT_DIRECTORY` = docs/evaluation/geometry/runs/production-runtime-default-cutover
- `START_BASE` = 05afc3d5d (WT3)
- `CODE_COMMIT` = d4c7ff68f (product cutover DC=experimental default + CACHE_VERSION=162) · 051da8416 (test alignment + CURRENT_STATE identity) · 1a3acf821 (Candidate 162 freeze & T3 subject, 150 files, tree 3e7b6cd9e08d9fcc…)
- `CLASSIFICATION` = TARGETED_LIVE_PRODUCT_ACCEPTANCE + LINUX_DOCKER_P4_ACCEPTANCE + MODEL2_CONFIRMATORY_SELECTION_AND_TEST4 + BROWSER_E2E + SECURITY_REAUDIT + CANDIDATE_162_FREEZE + DETACHED_FULL_T3
- `PRODUCT_CHANGE` = YES (AXO_DYNAMIC_CONSTRUCTION_MODE=experimental default, CACHE_VERSION 161 → 162; HYBRID_ROUTE_MODE=live & AXO_MODEL2_ADVISOR_MODE=off preserved; cache_clear.py :dyn: fix)
- `MODEL_REQUEST_COUNT` = 25 logical / 25 HTTP live Gemini-2.5-Flash ($0.131947 USD, single bounded live run, never re-run) + 0 external calls in Linux P4, Browser E2E, Model 2 confirmatory, and Full T3 (local AxoV9 & Model 2 v3_s1 only)
- `CORRECTS` = production-runtime-default-cutover/TARGETED_LIVE_PRODUCT_ACCEPTANCE.json (`gates.zero_wrong_served` only): runner line 935 counted unserved smoke refusal `tg_lp_ip3l04` (`served=false`) as wrong-served; audited true `wrong_served = 0/83` (fixed in script; raw live artifact unchanged byte-for-byte per `corrections/targeted_live_zero_wrong_served_accounting.json`)
- `CORRECTED_BY` = NONE
- `VERIFICATION` = TARGETED_LIVE_ACCEPTANCE_AMENDMENT.md; TARGETED_LIVE_ACCEPTANCE_MANIFEST.json (SHA-256 50aaba64…); TARGETED_LIVE_PRODUCT_ACCEPTANCE.json; LIVE_PROVIDER_BUDGET_RECEIPT.json; FINAL_DEFAULT_ADOPTION_DECISION_MATRIX.json; FINAL_LINUX_RUNTIME_ACCEPTANCE.json; results/browser_e2e_c162.json; MODEL2_CONFIRMATORY_EVALUATION.json; PUBLICATION_SECURITY_REAUDIT.json; CACHE_IDENTITY_162_REPORT.json; FINAL_CANDIDATE_162_IDENTITY.json; FULL_T3_REPORT.json; RESEARCH_REPRODUCIBILITY_REPORT.md; run.json
- `LIMITATIONS` = natural_gemini_fallback scored 0/20 (`INVALID_MATH_GOAL` x15, `BRIDGE_UNSUPPORTED_CURVED` x4, `UNGROUNDED_VALUE` x1) & direct_live_smoke 2/3 -> HYBRID_ROUTE_MODE kept 'live' default (`local-first` opt-in on 4 vCPU); EXTERNAL_INDEPENDENCE=NOT_MEASURED; GEMINI_COMPARATIVE_EVALUATION=NOT_MEASURED; MODEL2_DEFAULT_BLOCKED; publication BLOCKED by 39 historical pending exceptions + pre-takeover blob 32ee88c2

## WAVE_ID = AXO_SEMANTIC_GROUNDING_ADAPTIVE_CONSTRUCTION

- `RUN_ID` = semantic-grounding-adaptive-construction
- `REPORT` = docs/evaluation/geometry/runs/semantic-grounding-adaptive-construction/FINAL_MASTER_REPORT.md
- `ARTIFACT_DIRECTORY` = docs/evaluation/geometry/runs/semantic-grounding-adaptive-construction
- `START_BASE` = 45d7c674f (WT3)
- `CODE_COMMIT` = db0e1f0cf (grounding + normalizer v4) · 0301067d6 (local-first full chain) · 12d78a2ac (CMR refusal) · f37ea99cf (construction coverage) · cf9b57bc4 (Model 2 V3-opt + controller) · ecc5abd0c (Model 2 on the hook, shipped checkpoint) · 8a54d2d64 (CACHE_VERSION 161 + lock) · a49cf6f5d (governance re-anchor); freeze 74413dee9 (149 files, a7f21dbe7746404b…)
- `CLASSIFICATION` = INTERNAL_PROSPECTIVE_PREREGISTERED (IP-3, test3) + EXPLORATORY (Model 2 G controller: undeclared deviation from the preregistration) + POST_HOC_DIAGNOSTIC (model2_controller_diagnostics) + TIER_D_REAL_HTTP (final candidate config) + INTEGRATED_REFREEZE + FULL_T3
- `PRODUCT_CHANGE` = YES (grounding v4, local-first routing, CMR refusal, construction coverage, Model 2 hook fix; CACHE_VERSION 160 → 161, owner decision; source defaults unchanged: live, construction off, Model 2 off)
- `MODEL_REQUEST_COUNT` = 0 external (local AxoV9 and local Model 2 only)
- `CORRECTS` = semantic-grounding-adaptive-construction/INTEGRATED_RUNTIME_ACCEPTANCE.json (Phase 10): Model 2 never ran on /api/analyze (hook hard-coded "off") ⇒ the Docker "Model 2" profile was M0 and `model2_fault_fallback_ok` was vacuous; its `netguard_blocked_external_calls` read `ALGOSIM_NETGUARD_LOG`, a log the netguard never writes (it reads `AXO_NETGUARD_LOG`). local-first-cutover-acceptance/tools/http_acceptance.py and every IP-3 arm built with it: `multi_plan` read `plan_count` (the hook writes `plans_count`) ⇒ always 0. MODEL2_COMPARATIVE_EVALUATION.json: G_adaptive_cstar is k=0 (no M0 warm-up), not the preregistered k ∈ {2,4,8}; the product-set speed-up was measured at max_plans=1, while the hook plans 3 and is slower than M0 there.
- `CORRECTED_BY` = NONE
- `VERIFICATION` = SCIENTIFIC_EXPERIMENT_PREREGISTRATION.md; results/*.json; results/model2_controller_diagnostics.json; results/final_candidate_*.json; FULL_T3_REPORT.json; PUBLICATION_SAFETY.json
- `LIMITATIONS` = corpora agent-authored (EXTERNAL_INDEPENDENCE NOT_MEASURED); no live Gemini; Linux Model 1 NOT_MEASURED; dynamic construction not measured behind the live route; publication BLOCKED by 12 historical entries pending owner approval

## WAVE_ID = AXO_LOCAL_FIRST_CUTOVER_ACCEPTANCE

- `RUN_ID` = local-first-cutover-acceptance
- `REPORT` = docs/evaluation/geometry/runs/local-first-cutover-acceptance/FINAL_MASTER_REPORT.md
- `ARTIFACT_DIRECTORY` = docs/evaluation/geometry/runs/local-first-cutover-acceptance
- `START_BASE` = 55045940f (WT3) + main 7a9dc97bc
- `CODE_COMMIT` = 7a2aa8411 (normalizer v3 short forms + scope gate) · dc7e22b82 (construction learner names for primed ids, bridge /3) · 7134b2915 (merge main 7a9dc97bc) · 62aaf265d (CACHE_VERSION 160 + lock) · 2dfb421a9 (governance re-anchor); freeze 38cf91953 (148 files, a1c91b584fbedcbf…)
- `CLASSIFICATION` = RUNTIME_ARCHITECTURE_AUDIT + GEMINI_ROLE_INVENTORY + INTERNAL_PROSPECTIVE_PREREGISTERED (two sets) + TIER_D_REAL_HTTP_LOCAL_ONLY + CONSTRUCTION_ON_OFF + BROWSER (Tier E + interaction flows) + MIXED_LOAD + MAIN_SYNCHRONIZATION + INTEGRATED_REFREEZE + FULL_T3
- `PRODUCT_CHANGE` = YES (normalizer v3, scope gate, construction learner names; CACHE_VERSION 159 → 160, owner decision; defaults unchanged: live, construction off, Model 2 off)
- `MODEL_REQUEST_COUNT` = 0 external (local AxoV9 only)
- `CORRECTS` = final-main-sync-release-candidate / construction-worker-isolation: the lineage guard's "core unchanged since the pre-main freeze" is re-anchored to 82f065dcd and now names the five owner-approved core files exactly; the Tier C-offline browser evidence (staging-replay) was never Model 1 evidence — this run adds the real-Model-1 Tier E
- `CORRECTED_BY` = NONE
- `VERIFICATION` = LOCAL_MODEL1_ACCEPTANCE_PREREGISTRATION.md; results/*.json; e2e/attempt-3/TIER_E_LOCAL_FIRST_BROWSER_REPORT.json; e2e/interaction-flows/REAL_USER_FLOW_E2E_REPORT.json; results/mixed_load_4clients.json; ACCEPTANCE_SUMMARY.json; INTEGRATED_FULL_T3_REPORT.json
- `LIMITATIONS` = both corpora agent-authored (EXTERNAL_INDEPENDENCE NOT_MEASURED); no Gemini comparison; Linux / CPU limits NOT_MEASURED; construction not measured behind the live route; publication still BLOCKED by 12 historical entries pending owner approval

## WAVE_ID = AXO_FINAL_MAIN_SYNC_RELEASE_CANDIDATE

- `RUN_ID` = final-main-sync-release-candidate
- `REPORT` = docs/evaluation/geometry/runs/final-main-sync-release-candidate/FINAL_RELEASE_CANDIDATE_REPORT.md
- `ARTIFACT_DIRECTORY` = docs/evaluation/geometry/runs/final-main-sync-release-candidate
- `START_BASE` = 7528dddca (integration branch) + main 9809ece5c
- `CODE_COMMIT` = 4aad4bd84 (merge main: CORS + worker lifespan in main.py) · 7910681a2 (governance guards re-anchored to CACHE 159) · 1f998ca7b (Session 2 E2E harness keeps Host); freeze b0bb8e8fa (145 files, tree 39950c4f6a357ced…); Full T3 PASS on eb9e7254e
- `CLASSIFICATION` = MAIN_SYNCHRONIZATION + PUBLICATION_AUDIT + RELEASE_CANDIDATE_ACCEPTANCE + WORKER_CONFIRMATION (Windows + Linux container) + BROWSER (Tier B, Tier C-offline, landing/auth/admin) + INTEGRATED_REFREEZE + FULL_T3
- `PRODUCT_CHANGE` = YES (merge of main's security / landing / deploy work; CACHE_VERSION 159 and the lock unchanged, lock verified)
- `MODEL_REQUEST_COUNT` = 0
- `CORRECTS` = integrated-security-release (main): its governance test pinned CACHE 158 and core paths equal to 4978ac01f, true for main alone; on the integrated tree the guards are re-anchored (CACHE 159, core unchanged vs the pre-merge integrated freeze) · construction-worker-isolation: ISSUE-OPS-MAIN-ADVANCED-AFTER-08B40CC3C resolved on the branch
- `CORRECTED_BY` = NONE
- `VERIFICATION` = FINAL_FULL_T3_REPORT.json; WORKER_RUNTIME_CONFIRMATION_REPORT.json; FINAL_BROWSER_ACCEPTANCE_REPORT.json; FINAL_SECURITY_ACCEPTANCE_REPORT.json; HISTORICAL_LOG_PUBLICATION_SECURITY_AUDIT.json; FINAL_CACHE_IDENTITY_REPORT.json; receipts/*; e2e/*; landing/*; run.json
- `LIMITATIONS` = publication BLOCKED until the owner approves 12 scoped entries; VPS / real Vercel NOT_MEASURED; Tier C-live and external independence NOT_MEASURED; Linux = dev-host WSL2 container; verify-hybrid-product-e2e.mjs still rewrites Host

## WAVE_ID = AXO_CONSTRUCTION_WORKER_ISOLATION_INTEGRATED_CANDIDATE

- `RUN_ID` = construction-worker-isolation
- `REPORT` = docs/evaluation/geometry/runs/construction-worker-isolation/FINAL_INTEGRATION_REPORT.md
- `ARTIFACT_DIRECTORY` = docs/evaluation/geometry/runs/construction-worker-isolation
- `START_BASE` = bdade3b20 (WT3, Candidate 159)
- `CODE_COMMIT` = 1a7d0d408 (merge Session 2 00fd025e8 + comparator /2 + analyze_text payload) · 09647c0d7 (worker pool) · 17db75025 (parent-death exit, preload) · 052be5618 (static imports) · e7fe3f0e1 (import isolation); freezes 59d30d681, 3a8bcf21f, 6cf9a0802 (final: 145 files, tree c7adfc72903136c3…); Full T3 PASS on 531a6cf60
- `CLASSIFICATION` = SESSION2_DELTA_INTEGRATION + CONSTRUCTION_WORKER_ISOLATION + WINDOWS_AND_LINUX_CONTAINER_BENCHMARK + LIFECYCLE_FAULT_ACCEPTANCE + BROWSER_TIER_B_C_OFFLINE + INTEGRATED_REFREEZE + FULL_T3
- `PRODUCT_CHANGE` = YES (backend/app/simulation/construction/, backend/app/main.py lifespan; CACHE_VERSION 159 and cache_identity.lock.json unchanged, lock verified)
- `MODEL_REQUEST_COUNT` = 0
- `CORRECTS` = optimized-engine-final-runtime-closure/COORDINATED_INTEGRATION_HANDOFF.md §3 ("0 code conflicts": true against Session 1 only; against WT3 3 code conflicts) · own receipt light_route_benchmark_09647c0d7.json `after_terminate_survivors` (liveness check counted exited processes still held by our handle; replaced by an exit-code check)
- `CORRECTED_BY` = final-main-sync-release-candidate (main merged; the integrated candidate of this run was re-frozen as b0bb8e8fa after the merge)
- `VERIFICATION` = WORKER_ACCEPTANCE_PREREGISTRATION.md (committed before the final benchmark); LIGHT_ROUTE_LATENCY_BENCHMARK.json; LINUX_WORKER_RUNTIME_ACCEPTANCE.json; WORKER_LIFECYCLE_AND_FAULT_ACCEPTANCE.json; CONSTRUCTION_IPC_EXACTNESS_REPORT.json; REAL_ANALYZE_BROWSER_ACCEPTANCE.json; INTEGRATED_FULL_T3_REPORT.json; receipts/*; e2e/*; run.json
- `LIMITATIONS` = INTERNAL_PROSPECTIVE only (accept3/accept4 opened earlier; EXTERNAL_INDEPENDENCE NOT_MEASURED); Tier C-live NOT_MEASURED; Linux = WSL2 container on the dev host (client inside the same cgroup), not the VPS; Model 1 resident memory not re-measured; no hard kill of running jobs; push blocked by 220 historical traceback lines (owner waiver); main advanced 5 commits not integrated

## WAVE_ID = AXO_SESSION2_FINAL_RUNTIME_CLOSURE

- `RUN_ID` = optimized-engine-final-runtime-closure
- `REPORT` = docs/evaluation/geometry/runs/optimized-engine-final-runtime-closure/FINAL_MASTER_REPORT.md
- `ARTIFACT_DIRECTORY` = docs/evaluation/geometry/runs/optimized-engine-final-runtime-closure
- `START_BASE` = fe49da315
- `CODE_COMMIT` = e2852fd04 (admission controller, AXO_CONSTRUCTION_ROUTES gating + input limits + advisor clamp, exact answer comparator, transient-skip no-cache, real-path hook model payload) · d6f473e31 (Scene3D line depends only on containing planes) · e53cd6ebd (dyn cache suffix covers Scene3D bridge /2 + presentation schema) · harness-only 98072b993, 089553a55, 0c9cae89e, 0a734c8e0, 7f2291fc7
- `CLASSIFICATION` = ADMISSION_CONTROL + ROUTE_GATING + EXACT_ANSWER_COMPARATOR + TRANSIENT_CACHE + ANALYZE_REAL_PATH_FIX + INTERNAL_PROSPECTIVE_ACCEPTANCE (accept4) + BROWSER_TIER_B_AND_C_OFFLINE + FULL_T3
- `PRODUCT_CHANGE` = YES (backend/app/simulation/construction/, backend/app/ai/adapter4_route.py, backend/app/main.py; CACHE_VERSION 158 and cache_identity.lock.json unchanged)
- `MODEL_REQUEST_COUNT` = 0
- `CORRECTS` = optimized-engine-production-hardening: its /api/analyze hook required a dict payload, but the product path passes a validated TypedFactNextPayloadV2 model, so the hook never ran on the real /api/analyze ("INTEGRATED_FLAG_OFF" held only for direct dict calls); its dyn cache suffix did not cover the Scene3D bridge, so a Scene3D change reused stale rows.
- `CORRECTED_BY` = construction-worker-isolation (COORDINATED_INTEGRATION_HANDOFF.md §3 "0 code conflicts" held against Session 1 only; against WT3: 3 code conflicts, SHARED_CONTRACT_RECONCILIATION.md)
- `VERIFICATION` = SHARED_CONTRACT_APPROVAL_RECEIPT.json; PROSPECTIVE_ACCEPTANCE_PREREGISTRATION.md; EXACT_ANSWER_COMPARATOR_SPEC.md; E2E_RELIABILITY_AND_FAILURE_ANALYSIS.md; COORDINATED_INTEGRATION_HANDOFF.md; receipts/*; e2e/*; run.json
- `LIMITATIONS` = INTERNAL_PROSPECTIVE (agent-generated accept4; EXTERNAL_INDEPENDENCE NOT_MEASURED); shared Exact Kernel; Windows only (Linux NOT_MEASURED); light routes degraded under construction load (GIL convoy); benchmark server memory NOT_MEASURED; Tier C timings mix cache hits/misses; Tier C-live NOT_MEASURED; FULL_PRODUCT_GATE blocked by expected freeze drift; shared venv damaged by an external process (isolated venv used; one T3 attempt invalid and recorded)

## WAVE_ID = AXO_COORDINATED_INTEGRATION_CANDIDATE159

- `RUN_ID` = axo-coordinated-integration-candidate159
- `REPORT` = docs/evaluation/geometry/runs/axo-coordinated-integration-candidate159/FINAL_INTEGRATION_REPORT.md
- `ARTIFACT_DIRECTORY` = docs/evaluation/geometry/runs/axo-coordinated-integration-candidate159
- `START_BASE` = 08b40cc3cff9c2a66adec60dfa0b5b3808f82a62
- `CODE_COMMIT` = feat/axo-coordinated-hybrid-integration (merges f8c0f9d75 + d62438bc8; P1 af9ab7be4, P2 c03c0086d, P3 cbb6c6840 + eef3e4cba, P4 83249b9d4 + fbe46ecad; cache 159 bump 319481efaf; lock 5e4041a2b; product eef3e4cba; freeze 52c4497d9)
- `CLASSIFICATION` = COORDINATED_INTEGRATION + SHARED_CONTRACT_CLOSURE_P1_P4 + SESSION2_AUDIT + MODEL2_ABLATION + TWO_MODEL_ARCHITECTURE_MATRIX + CANDIDATE_159_FREEZE
- `PRODUCT_CHANGE` = YES (CACHE_VERSION = 159; 142 files; default HYBRID_ROUTE_MODE=live, AXO_DYNAMIC_CONSTRUCTION_MODE=off, AXO_MODEL2_ADVISOR_MODE=off preserved)
- `MODEL_REQUEST_COUNT` = 0 live Gemini (`ALLOW_LIVE_AI = 0`); offline local AxoV9 (`73f1484b…`), Cactus Needle 3 (`c9d915ec…`), Policy V3 (`e3a7f42a…`)
- `CORRECTS` = Reconciles 56/58 vs 57/58 Holdout-7 (`C10` closed via P3) and confirms Session 1 `POST_SHUTDOWN_METADATA_SERIALIZATION_BUG` closure (`5d72eb968`)
- `CORRECTED_BY` = NONE
- `VERIFICATION` = FULL_PRODUCT_GATE_PASS (1674.7s: 15,381 pytest / 190/2,306 vitest / build / demo 5/5+1/1 / crash 6/6 on clean acfac1b1f); FINAL_INTEGRATION_REPORT.md; MODEL1_EVIDENCE_RECONCILIATION.json; SESSION2_INDEPENDENT_TECHNICAL_AUDIT.md; MODEL2_ABLATION_RESULTS.json; SHARED_CONTRACT_CLOSURE_REPORT.md; INTEGRATED_ARCHITECTURE_REPORT.md; INTEGRATED_TWO_MODEL_EVALUATION.json; INTEGRATED_PERFORMANCE_PROFILE.json; CACHE_AND_FREEZE_INTEGRITY.json; FULL_T3_REGRESSION_RECEIPTS.json; INDEPENDENT_ACCEPTANCE_STATUS.json; CANDIDATE_FINAL_IDENTITY.json; refreeze-p3-cube/pending_template_refresh.json; pending_template_refresh.json; run.json
- `LIMITATIONS` = INDEPENDENT_PROSPECTIVE_BLIND=BLOCKED_MISSING_INDEPENDENT_DATASET; GEMINI_PAIRED_COMPARISON=BLOCKED_LIVE_COMPARISON_APPROVAL; GEMINI_L4_L5_LIVE_CAPTURE=BLOCKED_LIVE_CAPTURE_APPROVAL; PHYSICAL_LOW_END_4_8_GIB=NOT_MEASURED; PHYSICAL_LINUX_CONTAINER=NOT_MEASURED; MODEL2_MARGINAL_GAIN_VERIFIED=FAIL; UPSTREAM_SESSION2_LOG_PY_TRACEBACK_20_HITS_IN_full_t3_176c70cda; MAIN_MERGE_READINESS=BLOCKED

## WAVE_ID = AXO_SESSION2_OPTIMIZED_ENGINE_PRODUCTION_HARDENING

- `RUN_ID` = optimized-engine-production-hardening
- `REPORT` = docs/evaluation/geometry/runs/optimized-engine-production-hardening/FINAL_MASTER_REPORT.md
- `ARTIFACT_DIRECTORY` = docs/evaluation/geometry/runs/optimized-engine-production-hardening
- `START_BASE` = b20465195
- `CODE_COMMIT` = 5b8a43564 (engine default R1+O2, R1 initial-state/metric bound, ALLOW_LIVE_AI import side effect removed, owner-approved /api/analyze hook in adapter4_route.py + main.py cache-policy suffix, answers_agree) · 176c70cda (graph.learner_display_names, E2E harness fixes)
- `CLASSIFICATION` = ENGINE_ADOPTION + RESOURCE_GUARD_HARDENING + OPTIMIZATION_ABLATION + O1_COUNTEREXAMPLE + ANALYZE_INTEGRATION_FLAG_OFF + INTERNAL_PROSPECTIVE_ACCEPTANCE + SCENE3D_CHROMIUM_E2E + FULL_T3
- `PRODUCT_CHANGE` = YES (backend/app/simulation/construction/, backend/app/ai/adapter4_route.py, backend/app/main.py; CACHE_VERSION 158 and cache_identity.lock.json unchanged)
- `MODEL_REQUEST_COUNT` = 0
- `CORRECTS` = search-engine-optimization-model2-v3: (1) "output-identical on 628/628" covered train+dev+test+exposed+test2, not dev2 (dev2 now 120/120); (2) "11 freeze guards" — 12 fail on a clean checkout of b20465195. Own receipt `receipts/prospective_accept3.json` field WRONG_SERVED=3 corrected to 0 in INDEPENDENT_GEOMETRY_ACCEPTANCE.json (3 value-equal text disagreements, never served).
- `CORRECTED_BY` = optimized-engine-final-runtime-closure (hook never ran on the real /api/analyze path: model payload; dyn cache suffix missed the Scene3D bridge)
- `VERIFICATION` = SHARED_CONTRACT_APPROVAL_RECEIPT.json; PROSPECTIVE_ACCEPTANCE_PREREGISTRATION.md; INDEPENDENT_GEOMETRY_ACCEPTANCE.json; E2E_RELIABILITY_AND_FAILURE_ANALYSIS.md; ANALYZE_INTEGRATION_SHARED_PATCH.diff; receipts/*; e2e/*; run.json
- `LIMITATIONS` = INTERNAL_PROSPECTIVE (agent-generated accept3; EXTERNAL_INDEPENDENCE NOT_MEASURED); cross-solver check shares the Exact Kernel; R1 is a structural bound not a byte limit; no admission control; cooperative deadline only; Windows timings, no SLA; browser time-to-usable and live Tier C not measured; FULL_PRODUCT_GATE blocked by expected freeze drift; previous E2E early exits UNDIAGNOSED

## WAVE_ID = AXO_SESSION2_SEARCH_ENGINE_OPTIMIZATION_MODEL2_V3

- `RUN_ID` = search-engine-optimization-model2-v3
- `REPORT` = docs/evaluation/geometry/runs/search-engine-optimization-model2-v3/FINAL_MASTER_REPORT.md
- `ARTIFACT_DIRECTORY` = docs/evaluation/geometry/runs/search-engine-optimization-model2-v3
- `START_BASE` = 570992990
- `CODE_COMMIT` = feat/dynamic-construction-planner-model2 (planner.py opt-in SearchBudget engine flags + structural guard + deadline + controller re-key; policy.py controller, shared deadline, AXO_CONSTRUCTION_SEARCH_ENGINE env; backend/scripts/construction_search_benchmark.py; pipeline dev2/test2 families + sample; 0 shared-contract, CACHE_VERSION, EVALUATION_CANDIDATE.json or cache_identity.lock.json edits)
- `CLASSIFICATION` = SEARCH_ENGINE_OPTIMIZATION + RESOURCE_GUARD_CANDIDATE + ERROR_DRIVEN_RETRAINING_V3 + INTERNAL_PROSPECTIVE_PAIRED_BENCHMARK + SCENE3D_CHROMIUM_E2E (defaults unchanged)
- `PRODUCT_CHANGE` = YES (backend/app/simulation/construction/ only; dormant unless opt-in env/budget flags)
- `MODEL_REQUEST_COUNT` = 0
- `CORRECTS` = NONE (adds to trainable-construction-policy; the 120-problem test of that run is reclassified as exposed regression)
- `CORRECTED_BY` = optimized-engine-production-hardening (equivalence scope excluded dev2; freeze-guard count 12 not 11)
- `VERIFICATION` = MODEL2_V3_PREREGISTRATION.md; RESOURCE_GUARD_AND_SEARCH_STATE_AUDIT.md; PLANNER_PERFORMANCE_ROOT_CAUSE_REPORT.json; SEARCH_ENGINE_OPTIMIZATION_REPORT.json; SEARCH_CONTROLLER_FALLBACK_AND_MULTIPLAN_REPORT.json; MODEL2_V3_FAILURE_ATTRIBUTION.json; MODEL2_V3_CORRECTIVE_DATASET_MANIFEST.json; MODEL2_VERSION_REGISTRY.json; OPTIMIZED_PLANNER_PAIRED_BENCHMARK.json; MODEL2_END_TO_END_PERFORMANCE_REPORT.json; RESOURCE_AND_CONCURRENCY_REGRESSION.json; SCENE3D_REAL_USER_FLOW_REPORT.json; MODEL2_FINAL_ADOPTION_DECISION.md; SHARED_CONTRACT_CHANGE_PROPOSAL.md; run.json
- `LIMITATIONS` = INTERNAL_PROSPECTIVE; test2 exposed for latency after a post-open feature-cost fix (both timings reported); structural guard is a structural bound not a hard byte limit; RESOURCE_GUARD_ADOPTION pending owner; V3 vs control gap concentrated in one family; 1 undiagnosed E2E early exit per mode; MAIN_ANALYZE_INTEGRATION blocked; FULL_PRODUCT_GATE blocked by expected freeze drift

## WAVE_ID = AXO_SESSION2_TRAINABLE_CONSTRUCTION_POLICY_MODEL2

- `RUN_ID` = trainable-construction-policy
- `REPORT` = docs/evaluation/geometry/runs/trainable-construction-policy/FINAL_MASTER_REPORT.md
- `ARTIFACT_DIRECTORY` = docs/evaluation/geometry/runs/trainable-construction-policy
- `START_BASE` = f1ef150bb
- `CODE_COMMIT` = feat/dynamic-construction-planner-model2 (new backend/app/simulation/construction/policy.py; planner.py optional policy_guide/experience hooks; advisor mode trained_policy on existing /plan and /analyze-text; backend/scripts/construction_policy_pipeline.py; 0 shared-contract, CACHE_VERSION, EVALUATION_CANDIDATE.json or cache_identity.lock.json edits)
- `CLASSIFICATION` = TRAINED_SEARCH_POLICY + ERROR_DRIVEN_RETRAINING + INTERNAL_PROSPECTIVE_PAIRED_BENCHMARK + SCENE3D_CHROMIUM_E2E (defaults off)
- `PRODUCT_CHANGE` = YES (backend/app/simulation/construction/ only, dormant unless AXO_MODEL2_ADVISOR_MODE=trained_policy + pinned artifact)
- `MODEL_REQUEST_COUNT` = 0 (no cloud, no Gemini, no local LLM; pure-Python training of a 70-parameter ranker)
- `CORRECTS` = NONE
- `CORRECTED_BY` = NONE
- `VERIFICATION` = run.json; FINAL_MASTER_REPORT.md; PREREGISTRATION.md; MODEL2_TRAINABILITY_AND_ARCHITECTURE_DECISION.md; CONSTRUCTION_EXPERIENCE_SPEC.md; VERIFIED_TRAINING_DATASET_MANIFEST.json; DATASET_LEAKAGE_AND_QUALITY_AUDIT.json; MODEL2_V1_TRAINING_REPORT.json; MODEL2_V1_FAILURE_ANALYSIS.json; VERIFIED_CORRECTION_DATASET_MANIFEST.json; MODEL2_V2_TRAINING_REPORT.json; ERROR_DRIVEN_LEARNING_COMPARISON.json; DYNAMIC_MULTISTEP_PLANNING_BENCHMARK.json; MODEL2_PERFORMANCE_AND_RESOURCE_REPORT.json; MODEL2_SECURITY_AND_FALLBACK_REPORT.json; MODEL2_VERSION_REGISTRY.json; SCENE3D_TRAINABLE_POLICY_E2E_REPORT.json; MODEL2_FINAL_ADOPTION_DECISION.md
- `LIMITATIONS` = INTERNAL_PROSPECTIVE (agent-built generator/families/labels); datasets + model weights kept outside git under %LOCALAPPDATA%/axo-slm/model2-policy (reproducible); deterministic fallback added after the first test run (raw-policy numbers reported); no end-to-end latency gain; M5/Needle 3 not run inside search (interface mismatch); MAIN_ANALYZE_INTEGRATION=BLOCKED_SHARED_CONTRACT_APPROVAL; FULL_PRODUCT_GATE=BLOCKED_BY_EXPECTED_FREEZE_DRIFT (142 vs 127)

## WAVE_ID = AXO_SESSION2_DYNAMIC_CONSTRUCTION_PLANNER_MODEL2

- `RUN_ID` = dynamic-construction-planner-model2
- `REPORT` = docs/evaluation/geometry/runs/dynamic-construction-planner-model2/FINAL_MASTER_REPORT.md
- `ARTIFACT_DIRECTORY` = docs/evaluation/geometry/runs/dynamic-construction-planner-model2
- `START_BASE` = 08b40cc3c
- `CODE_COMMIT` = feat/dynamic-construction-planner-model2 (backend/app/simulation/construction/ 14 Python files incl. needle3_worker.py mounted via step_edit_router.py with /plan, /step/select, /analyze-text; Scene3DExplorer + SimulationWorkspace multi-plan switcher + step-reset fix; 0 edits to locked shared contracts, EVALUATION_CANDIDATE.json, cache_identity.lock.json, CACHE_VERSION 158)
- `CLASSIFICATION` = PRODUCT_RUNTIME_INTEGRATION + DETERMINISTIC_PLANNER_GATE + REGISTRY_CONTRACT_AUDIT + NEEDLE3_RUNTIME_VALIDATION + NON_CIRCULAR_MODEL2_FAIR_BENCHMARK + SCENE3D_CHROMIUM_E2E (all dormant defaults off)
- `PRODUCT_CHANGE` = YES (backend/app/simulation/construction/, step_edit_router.py, frontend/src/ components; 0 shared-contract mutations)
- `MODEL_REQUEST_COUNT` = 0 cloud; offline CPU benchmarks on clean uncontended host (0 active llama-server processes pre/post run): Cactus 4.2.6 Needle 3 (c95d25b4, inert dict tools) + llama.cpp b12470 (Qwen3-0.6B-Q4_K_M, Qwen2.5-0.5B-Instruct-Q4_K_M) across non-circular Task A=30, Task B=24, Task C=12, Task D=12 plus 21 Needle 3 security/fault scenarios
- `CORRECTS` = NONE
- `CORRECTED_BY` = NONE
- `VERIFICATION` = run.json; FINAL_MASTER_REPORT.md; SESSION2_CONTINUATION_BASELINE_AUDIT.md; CONSTRUCTION_V2_BASELINE_INTEGRITY.md; DYNAMIC_CONSTRUCTION_GRAPH_SPEC.md; CONSTRUCTION_V2_INTEGRATION_REPORT.json; REGISTRY_23_OPERATOR_CONTRACT_AUDIT.json; HN11_AND_NEGATIVE_CLASSIFICATION_REPORT.json; SCENE3D_STEP_INTEGRATION_REPORT.md; SCENE3D_INTERACTION_REGRESSION.json; REAL_USER_FLOW_E2E_REPORT.json; DETERMINISTIC_PLANNER_BASELINE.json; VERIFIED_CONSTRUCTION_STEPS_REPORT.json; NEEDLE3_RUNTIME_AND_ARTIFACT_AUDIT.json; NEEDLE3_MODEL2_ADAPTER_REPORT.json; MODEL2_INTEGRATION_REPORT.json; MODEL2_SELECTION_AND_BENCHMARK.md; MODEL2_FAIR_COMPARISON.json; MODEL2_SELECTION_DECISION.md; DYNAMIC_ANALYZE_INTEGRATION_REPORT.md; CONSTRUCTION_END_TO_END_ACCEPTANCE.json; CONSTRUCTION_FINAL_VERIFICATION.json; SHARED_CONTRACT_CHANGE_PROPOSAL.md; prospective-construction-bench/cases.json; prospective-construction-bench/MANIFEST.json; prospective-model2-bench/cases.json; prospective-model2-bench/MANIFEST.json
- `LIMITATIONS` = AXO_DYNAMIC_CONSTRUCTION_MODE and AXO_MODEL2_ADVISOR_MODE remain off by default; MAIN_ANALYZE_INTEGRATION=BLOCKED_SHARED_CONTRACT_APPROVAL (adapter4_route.py & 5/23 Registry /33 additions deferred to SHARED_CONTRACT_CHANGE_PROPOSAL.md); FULL_PRODUCT_GATE=BLOCKED_BY_EXPECTED_FREEZE_DRIFT (141 vs 127 files before post-integration re-freeze; --verify-historical PASS); Needle 3 shows 53.3% Task A fallback rate so M5 is recommended opt-in and Needle 3 stays optional experimental; EXTERNAL_INDEPENDENCE=NOT_MEASURED

## WAVE_ID = AXO_MODEL1_EVIDENCE_INTEGRITY_REGRESSION_RECOVERY

- `RUN_ID` = model1-evidence-integrity-regression-recovery
- `REPORT` = docs/evaluation/geometry/runs/model1-evidence-integrity-regression-recovery/FINAL_TECHNICAL_REPORT.md
- `ARTIFACT_DIRECTORY` = docs/evaluation/geometry/runs/model1-evidence-integrity-regression-recovery
- `START_BASE` = 08b40cc3c
- `CODE_COMMIT` = uncommitted working tree on top of `a4fd6fb02` (branch `feat/model1-text-capability-performance`; `working_tree_clean = false`, `measured_system_tree_hash = 378be3b7…`, 127 files, `model1_semantic_fingerprint = 9074c5ba…`; Session 2 `f1ef150bb` `0` overlap; `EVALUATION_CANDIDATE.json` untouched [`BLOCKED_PENDING_COORDINATED_FREEZE`])
- `CLASSIFICATION` = MODEL_IDENTITY_FORENSIC_AUDIT + BENCHMARK_REVALIDATION + FRONTEND_T3_TIMEOUT_RECOVERY + INDEPENDENT_ACCEPTANCE_READINESS + SESSION2_COORDINATION
- `PRODUCT_CHANGE` = YES (Session 1 owned: `local_slm_runtime.py` `loaded_model_identity()` + stat-sig FP cache, `local_slm_extractor.py` metadata propagation; plus targeted timeouts on 4 `.test.tsx` files; `HYBRID_ROUTE_MODE = live` & `CACHE_VERSION = 158` preserved)
- `MODEL_REQUEST_COUNT` = 0 cloud (`ALLOW_LIVE_AI = 0`); local unmodified `Qwen3-0.6B-AxoV9-Q4_K_M` (`73f1484b…`) + `llama.cpp b12470`
- `CORRECTS` = AXO_MODEL1_INDEPENDENT_ACCEPTANCE_READINESS (`PERFORMANCE_AND_LOW_END_REPORT.json` metadata defect where `measurement_environment.model_sha256` recorded `ac2d9771…` via `model_key=None` after runtime shutdown while actual inference ran on `AxoV9` `73f1484b…`; historical file preserved untouched and superseded by verified `BENCHMARK_REVALIDATION.json`)
- `CORRECTED_BY` = NONE
- `VERIFICATION` = FINAL_TECHNICAL_REPORT.md; MODEL_IDENTITY_FORENSIC_AUDIT.json; BENCHMARK_REVALIDATION.json; FULL_T3_ROOT_CAUSE_REPORT.md; FULL_REGRESSION_RECEIPTS.json; LOW_END_RUNTIME_VALIDATION.json; INDEPENDENT_ACCEPTANCE_READINESS.json; SHARED_CONTRACT_COORDINATION.md; CANDIDATE_FINAL_READINESS.json; run.json (19-suite pytest 633/633 PASS; Full Vitest #1/#2 & inside Full T3 189/189 files / 2,302/2,302 PASS; Fresh Full T3 = FULL_T3_NOT_PASSED: 15,237 backend PASS / 12 freeze + 1 clean-tree, Build/Demo/Crash PASS; --verify-historical, lock_cache_identity, check_publication_safety PASS)
- `LIMITATIONS` = `FULL_T3 = FULL_T3_NOT_PASSED` (`BLOCKED_PENDING_COORDINATED_FREEZE`); `INDEPENDENT_PROSPECTIVE_BLIND = BLOCKED_MISSING_INDEPENDENT_DATASET` (`PENDING_THRESHOLD_APPROVAL`); `LOCAL_TEXT_MODEL1_VERIFIED = false`; `FULL_GEMINI_ROLE_REPLACEMENT_VERIFIED = false`; `PHYSICAL_LOW_END_NOT_MEASURED`; `PHYSICAL_LINUX_NOT_MEASURED`; `BLOCKED_LIVE_CAPTURE_APPROVAL`; `PRODUCTION_REPLACEMENT_READINESS = NO-GO`

## WAVE_ID = AXO_MODEL1_INDEPENDENT_ACCEPTANCE_READINESS

- `RUN_ID` = model1-independent-acceptance
- `REPORT` = docs/evaluation/geometry/runs/model1-independent-acceptance/FINAL_ACCEPTANCE_REPORT.md
- `ARTIFACT_DIRECTORY` = docs/evaluation/geometry/runs/model1-independent-acceptance
- `START_BASE` = 08b40cc3c
- `CODE_COMMIT` = uncommitted working tree on top of `a4fd6fb02` (branch `feat/model1-text-capability-performance`; `working_tree_clean = false`, `dirty_file_count = 10`, `measured_system_tree_hash = e20beb16...`, 127 files, `model1_semantic_fingerprint = b3d993b9...`; 0 shared-contract diffs, 0 Session 2 diffs, frozen `EVALUATION_CANDIDATE.json` untouched [`PENDING_COORDINATED_FREEZE`])
- `CLASSIFICATION` = INDEPENDENT_ACCEPTANCE_READINESS + BUG_A1_A2_FIXES + P1_GROUNDING_COUNTERFACTUALS + P2_EXPANDED_PERF_RELIABILITY + P3_SHARED_CONTRACT_READINESS + SESSION2_CROSS_CHECK
- `PRODUCT_CHANGE` = YES (Session 1 owned Model 1 modules only: `slm_verified_normalizer.py` BUG-A1 `char_orig_map`, `local_slm_extractor.py` BUG-A2 non-edge solid metric guard; default `HYBRID_ROUTE_MODE = live` & `CACHE_VERSION = 158` preserved)
- `MODEL_REQUEST_COUNT` = 0 cloud (`ALLOW_LIVE_AI = 0`); local unmodified `Qwen3-0.6B-AxoV9-Q4_K_M` (`73f1484b...`) + `llama.cpp b12470`
- `CORRECTS` = NONE
- `CORRECTED_BY` = AXO_MODEL1_EVIDENCE_INTEGRITY_REGRESSION_RECOVERY
- `VERIFICATION` = INDEPENDENT_BENCHMARK_MANIFEST.json; FOUR_ARM_ACCEPTANCE_RESULTS.json; GROUNDING_SAFETY_AUDIT.json; PERFORMANCE_AND_LOW_END_REPORT.json; SHARED_CONTRACT_INTEGRATION_PLAN.md; FULL_REGRESSION_RECEIPTS.json; CANDIDATE_READINESS.json; FINAL_ACCEPTANCE_REPORT.md; run.json (14-suite pytest 603/603 PASS; Full T3 EXPECTED_FAILURE: 15,236 backend PASS / 13 expected freeze+dirty guards, build/demo/crash PASS, Vitest 4 timed-out files 36/36 isolated PASS; historical freeze & cache lock & publication safety PASS)
- `LIMITATIONS` = `INDEPENDENT_PROSPECTIVE_BLIND = BLOCKED_MISSING_INDEPENDENT_DATASET` (`PENDING_THRESHOLD_APPROVAL`); `PROSPECTIVE_ACCEPTANCE = NOT_MEASURED`; `EXTERNAL_INDEPENDENCE = NOT_MEASURED`; `LOCAL_TEXT_MODEL1_VERIFIED = false`; `FULL_GEMINI_ROLE_REPLACEMENT_VERIFIED = false`; `PHYSICAL_LOW_END_4_8_GIB = PHYSICAL_LOW_END_NOT_MEASURED`; `PHYSICAL_LINUX_CONTAINER = PHYSICAL_LINUX_NOT_MEASURED` (`WSL2_POSIX_HELPER_VERIFIED_NOT_FULL_LLAMA_CONTAINER`); `PROPOSAL2_LIVE_CAPTURE = BLOCKED_LIVE_CAPTURE_APPROVAL`; `FROZEN_CANDIDATE = PENDING_COORDINATED_FREEZE`; `overall_production_default_verdict = NO-GO`

## WAVE_ID = AXO_SESSION1_MODEL1_TEXT_CAPABILITY_PERFORMANCE

- `RUN_ID` = model1-text-capability-performance
- `REPORT` = docs/evaluation/geometry/runs/model1-text-capability-performance/FINAL_MASTER_REPORT.md
- `ARTIFACT_DIRECTORY` = docs/evaluation/geometry/runs/model1-text-capability-performance
- `START_BASE` = 08b40cc3c
- `CODE_COMMIT` = b12db5396 (branch `feat/model1-text-capability-performance`; 7 owned Model 1 modules + `test_model1_session1_recovery.py`; 0 shared-contract diffs; 0 Session 2 diffs; frozen `EVALUATION_CANDIDATE.json` `7bd85b6e...` untouched; Session 1 127-file tree `b14b7a1f...`, `model1_semantic_fingerprint` `f4b41f69...`)
- `CLASSIFICATION` = MODEL1_ROOT_CAUSE_AUDIT + VIETNAMESE_NLU_RECOVERY + GROUNDING_SOUNDNESS + 4_ARM_ROUTING_ABLATION + PERFORMANCE_ENGINEERING + LINUX_RUNTIME_HARDENING + INTERNAL_GENERALIZATION_CHECK
- `PRODUCT_CHANGE` = YES (Session 1 owned Model 1 modules only: compositional_clause_analysis.py, slm_verified_normalizer.py, local_geometry_parser.py, local_slm_extractor.py, local_slm_runtime.py, adaptive_input_router.py, hybrid_offline.py; default HYBRID_ROUTE_MODE = live & CACHE_VERSION = 158 preserved)
- `MODEL_REQUEST_COUNT` = 0 cloud (ALLOW_LIVE_AI = 0); local unmodified Qwen3-0.6B-AxoV9-Q4_K_M (`73f1484b...`) + `llama.cpp b12470` only (`RETAIN_AXOV9_NO_FINETUNE_NEEDED`)
- `CORRECTS` = NONE
- `CORRECTED_BY` = NONE
- `VERIFICATION` = MODEL1_FAILURE_ROOT_CAUSE_REPORT.md; VIETNAMESE_NLU_RECOVERY_REPORT.json; GROUNDING_AND_SOURCE_ALIGNMENT_AUDIT.json; PARSER_SLM_ROUTING_ABLATION.json; MODEL1_PERFORMANCE_PROFILE.json; RUNTIME_RELIABILITY_REPORT.md; NEW_CANDIDATE_IDENTITY.json; REGRESSION_AND_ACCEPTANCE_REPORT.json; SHARED_CONTRACT_CHANGE_PROPOSAL.md; inputs/generalization_internal_manifest.json; run.json
- `LIMITATIONS` = Holdout-7 (E2E 46/58->57/58, Isolated SLM 25/58->56/58, 0 wrong, 22/22 neg) is an exposed regression set only; fresh 30-case generalization (E2E 20/20, Isolated SLM 17/20, 10/10 neg, 0/1,499 overlaps) is INTERNAL_IMPLEMENTER_AUTHORED; PROSPECTIVE_ACCEPTANCE = NOT_MEASURED; EXTERNAL_INDEPENDENCE = NOT_MEASURED; LOCAL_TEXT_MODEL1_VERIFIED = false; PHYSICAL_LINUX_EXECUTION = NOT_MEASURED; PHYSICAL_LOW_END_HARDWARE = NOT_MEASURED; shared-contract fixes (P1 shared cache lock, P2 live Gemini L4/L5, P3 C10 cube-from-diagonal Kernel) deferred via proposal


## WAVE_ID = AXO_HYBRID_FINAL_DIRECT_MERGE_TWO_SESSION_BOOTSTRAP

- `RUN_ID` = final-direct-merge-two-session-bootstrap
- `REPORT` = docs/evaluation/geometry/runs/final-direct-merge-two-session-bootstrap/FINAL_MASTER_REPORT.md
- `ARTIFACT_DIRECTORY` = docs/evaluation/geometry/runs/final-direct-merge-two-session-bootstrap
- `START_BASE` = b42119528
- `CODE_COMMIT` = merge 3104635db (parents dde2dcfd9, 46f87eaec); test-only a66ec7936, 4978ac01f; re-freeze f2cc62b1e (CACHE 158, 127 files, tree 7bd85b6e...); PENDING template re-bind e6ba1fea1
- `CLASSIFICATION` = CODE_INTEGRATION (dormant flags) + PUBLICATION_EXCEPTION_APPROVAL (11 exact, Owner) + LIVE_PROVIDER_SMOKE (INCONCLUSIVE 3/5) + PAIRED_LIVE_DIAGNOSIS (shared limit) + AUTHORITATIVE_DETACHED_FULL_T3 (PASS on e6ba1fea1)
- `PRODUCT_CHANGE` = NO new product code; merge integrates candidate 158 (2bb0211a1) with hero-portals already on main
- `MODEL_REQUEST_COUNT` = 9 Gemini (gemini-2.5-flash) of a 12-request Owner budget; 0 local SLM benchmark runs
- `CORRECTS` = NONE
- `CORRECTED_BY` = NONE
- `VERIFICATION` = run.json; POSTMERGE_RECEIPT.json; LIVE_SMOKE_PREREGISTRATION.json; LIVE_SMOKE_RESULT.json; LIVE_PAIR_DIAGNOSIS_PREREGISTRATION.json; LIVE_PAIR_DIAGNOSIS_RESULT.json; pending_template_refresh.json
- `LIMITATIONS` = Model 1 text acceptance stays FAIL (Holdout-7); LOCAL_TEXT_MODEL1_VERIFIED=false; live smoke INCONCLUSIVE (L4/L5 refused on main and branch alike); paired diagnosis captured no payload; publication values not compared with backend/.env; first post-merge T3 (4978ac01f) FAIL is superseded by the authoritative PASS on e6ba1fea1, not hidden

## WAVE_ID = AXO_HYBRID_MODEL1_FINAL_TEXT_ACCEPTANCE

- `RUN_ID` = model1-final-text-acceptance
- `REPORT` = docs/evaluation/geometry/runs/model1-final-text-acceptance/FINAL_MASTER_REPORT.md
- `ARTIFACT_DIRECTORY` = docs/evaluation/geometry/runs/model1-final-text-acceptance
- `START_BASE` = cf0b646f5
- `CODE_COMMIT` = NONE (root .gitattributes LF pin b10c0a1e4; audited candidate 158 unchanged: product 2bb0211a1, freeze b92b68a94, tree bdb737bba9ab..., CACHE_VERSION=158)
- `CLASSIFICATION` = AUTHORITATIVE_DETACHED_FULL_T3 + PROSPECTIVE_HOLD_OUT_ACCEPTANCE (CLASS_B_FAIL) + ISOLATED_SLM_AUDIT + OFFLINE_GEMINI_COMPAT_REPLAY + PUBLICATION_SAFETY_RESCAN + MERGE_READINESS_AUDIT
- `PRODUCT_CHANGE` = NO
- `MODEL_REQUEST_COUNT` = 0 cloud; local Qwen3-0.6B-AxoV9-Q4_K_M (`73f1484b...`) + `llama.cpp b12470` only (Holdout-7 58+22 + isolated SLM audit + perf/UI)
- `CORRECTS` = NONE
- `CORRECTED_BY` = NONE
- `VERIFICATION` = AUTHORITATIVE_FULL_T3_RECEIPT.json; PROSPECTIVE_TEXT_ACCEPTANCE.json; SLM_CAPABILITY_AUDIT.json; GEMINI_LIVE_COMPATIBILITY_AUDIT.json; PUBLICATION_SAFETY_STATUS.json; MERGE_READINESS_AND_ROLLBACK_AUDIT.md; INDEPENDENT_EVIDENCE_STATUS.md; HANDOFF_STATE.md; holdout-7/CANDIDATE_FREEZE.json; run.json
- `LIMITATIONS` = Class B internal prospective Holdout-7 FAILED acceptance on Candidate 158 (`END_TO_END_SYSTEM_SCORE = 46/58`, `CANDIDATE_FALLBACK_SCORE = 3/15`, `INDEPENDENT_SLM_SCORE = 25/58`, `gate_pass = false`); `EXTERNAL_INDEPENDENCE = NOT_MEASURED`; `LIVE_GEMINI_API_SMOKE = NOT_MEASURED`; `SEMANTIC_REWRITE_SAFETY_VERIFIED = NOT_MEASURED` on Candidate 158; publication safety remains `BLOCKED_OWNER_DECISION` (`12` frozen `/10–/12` hits + `96` main pending); physical low-end & internet-off `NOT_MEASURED`

## WAVE_ID = AXO_HYBRID_MODEL1_FINAL_ACCEPTANCE_PREMERGE

- `RUN_ID` = model1-final-acceptance-premerge
- `REPORT` = docs/evaluation/geometry/runs/model1-final-acceptance-premerge/FINAL_MASTER_REPORT.md
- `ARTIFACT_DIRECTORY` = docs/evaluation/geometry/runs/model1-final-acceptance-premerge
- `START_BASE` = 6789da55a
- `CODE_COMMIT` = NONE (audited candidate 158: product 2bb0211a1, freeze b92b68a94, tree `bdb737bba9ab…`, CACHE_VERSION=158)
- `CLASSIFICATION` = IDENTITY_AUDIT + PUBLICATION_SAFETY_CLASSIFICATION + PREMERGE_AUDIT + ROLLBACK_PLAN + POST_MERGE_PLAN; prospective acceptance NOT_MEASURED
- `PRODUCT_CHANGE` = NO
- `MODEL_REQUEST_COUNT` = 0
- `CORRECTS` = AXO_HYBRID_MODEL1_INTEGRATION_READINESS (MODEL1_INTEGRATION_PLAN.md §6 described Git rollback as a plain `git revert` of the merged range; corrected in PREMERGE_INTEGRATION_AUDIT.md §6)
- `CORRECTED_BY` = NONE
- `VERIFICATION` = CANDIDATE158_FINAL_IDENTITY_AUDIT.json; PUBLICATION_SAFETY_CLOSURE.json + PUBLICATION_EXCEPTION_PROPOSAL.json; tools/diff_audit_result.json
- `LIMITATIONS` = no unexposed or independent data; shared worktree (`AUTHORITATIVE_DETACHED_COMPLIANCE = NOT_VERIFIED`); backend/.env not compared (permission policy)

## WAVE_ID = AXO_HYBRID_MODEL1_INTEGRATION_READINESS

- `RUN_ID` = model1-integration-readiness
- `REPORT` = docs/evaluation/geometry/runs/model1-integration-readiness/FINAL_MASTER_REPORT.md
- `ARTIFACT_DIRECTORY` = docs/evaluation/geometry/runs/model1-integration-readiness
- `START_BASE` = 3a39a1ea4
- `CODE_COMMIT` = 2bb0211a1 (freeze b92b68a94, tree `bdb737bba9ab…`, 127 files, CACHE_VERSION=158)
- `CLASSIFICATION` = BASELINE_INTEGRITY_AUDIT + ROUTING_ABLATION (exposed sets, diagnostic) + RESIDUAL_TRIAGE + RUNTIME_CAPACITY (dev host) + FULL_T3_PASS + INTEGRATION_PLAN
- `PRODUCT_CHANGE` = YES (`local_geometry_parser.py`: length assignment is a premise, pairwise-perpendicular synonym; `main.py` `CACHE_VERSION 158`; default `HYBRID_ROUTE_MODE = live` preserved)
- `MODEL_REQUEST_COUNT` = 0 cloud; local `Qwen3-0.6B-AxoV9-Q4_K_M` (`73f1484b…`) + `llama.cpp b12470` only
- `CORRECTS` = AXO_HYBRID_SEMANTIC_GROUNDING_SLM_RECOVERY (run.json / FINAL_MASTER_REPORT §3.1 digest of SEMANTIC_REWRITE_SAFETY_AUDIT.json has 63 hex characters, correct `be8d2b97…df747ace2b4`; LIVE_TEXT_ACCEPTANCE_RESULTS performance.concurrency were cache hits, not SLM concurrency — see CANDIDATE157_INTEGRITY_AUDIT.json, RUNTIME_CAPACITY_REPORT.json)
- `CORRECTED_BY` = AXO_HYBRID_MODEL1_FINAL_ACCEPTANCE_PREMERGE (rollback plan §6)
- `VERIFICATION` = CANDIDATE157_INTEGRITY_AUDIT.json; PARSER_SLM_ROUTING_AUDIT.json + results/arms/; RESIDUAL_FAILURE_TRIAGE.json; RUNTIME_CAPACITY_REPORT.json + results/load/; FULL_T3_RECEIPT.json
- `LIMITATIONS` = every evaluation set is exposed (no prospective acceptance of candidate 158); `EXTERNAL_INDEPENDENCE = NOT_MEASURED`; performance on the Windows dev host only; shared worktree (`AUTHORITATIVE_DETACHED_COMPLIANCE = NOT_VERIFIED`)

## WAVE_ID = AXO_HYBRID_SEMANTIC_GROUNDING_SLM_RECOVERY

- `RUN_ID` = semantic-grounding-slm-recovery
- `REPORT` = docs/evaluation/geometry/runs/semantic-grounding-slm-recovery/FINAL_MASTER_REPORT.md
- `ARTIFACT_DIRECTORY` = docs/evaluation/geometry/runs/semantic-grounding-slm-recovery
- `START_BASE` = c4ae9dd1f
- `CODE_COMMIT` = 4c1b94b61 (freeze 39c95599e, Full T3 d27b78de5, live Holdout-6/SLM-Ind-3 b28783e31, tree `3152f3829fbe…`, 127 files, CACHE_VERSION=157)
- `CLASSIFICATION` = SEMANTIC_REWRITE_SAFETY_AUDIT + SLM_ROOT_CAUSE_ABLATION + FULL_T3_PASS + UNEXPOSED_TEXT_ACCEPTANCE + INDEPENDENT_SLM_AUDIT
- `PRODUCT_CHANGE` = YES (`registry.py` Layer 2 Source Gate `_KHONG_KHANG_DINH` / `_HOI_QUAN_HE` / `_kiem_mat_chung` / `_kiem_vung_tien_de`; `main.py` `CACHE_VERSION 157`; default `HYBRID_ROUTE_MODE = live` preserved)
- `MODEL_REQUEST_COUNT` = 0 cloud; local `Qwen3-0.6B-AxoV9-Q4_K_M` (`73f1484b…`) + `llama.cpp b12470` only
- `CORRECTS` = AXO_HYBRID_GROUNDED_GEOMETRY_LANGUAGE_RECOVERY (VERDICT_RECONCILIATION_V15.json documents /15 report vs run.json summarize_c154.py mismatch without modifying /15 files; /15 REGISTERED_SLM_SCORE_V15 = 5/38 FAIL preserved untouched)
- `CORRECTED_BY` = AXO_HYBRID_MODEL1_INTEGRATION_READINESS (artifact digest typo; concurrency probes were cache hits)
- `VERIFICATION` = holdout-6/ (`ACCEPTANCE_MANIFEST.json`, `SLM_INDEPENDENT_MANIFEST.json`, `ACCEPTANCE_CRITERIA.json`, `ACCEPTANCE_FREEZE.json`, `CANDIDATE_FREEZE.json`, `build_holdout.py`; 0 overlaps vs 29,423 prior strings); `FULL_T3_RECEIPT.json` (`15162` pytest / `2345` Vitest PASS); `LIVE_TEXT_ACCEPTANCE_RESULTS.json` (`64/72=0.8889`, `23/31=0.7419` fallback, `11/12` targets, `26/26` neg, `10/10` UI); `SLM_CAPABILITY_AUDIT.json` (`21/30=0.7000`, `10/10` neg, `gate_pass=true`); `SEMANTIC_REWRITE_SAFETY_AUDIT.json` (`94` rules); `SLM_ROOT_CAUSE_ABLATION.json` (`RETAIN_AXOV9_NO_FINETUNE_NEEDED`); `LANGUAGE_GAP_RECOVERY.json`; `run.json`
- `LIMITATIONS` = Holdout-6 synthetic prose (`EXTERNAL_INDEPENDENCE = NOT_MEASURED`); measured on detached HEADs inside reused shared worktree (`AUTHORITATIVE_DETACHED_COMPLIANCE = NOT_VERIFIED`); Candidate 156 Holdout-4/T3 fail & Candidate 157 Holdout-5 generator bugs retired per §17 disclosed with 0 score transfer; OCR/Vision postponed (`LOCAL_VISION_REPLACEMENT_VERIFIED = false`, `FULL_GEMINI_ROLE_REPLACEMENT_VERIFIED = false`, `MAIN_MERGE_READY = false`).

## WAVE_ID = AXO_HYBRID_GROUNDED_GEOMETRY_LANGUAGE_RECOVERY

- `RUN_ID` = grounded-geometry-language-recovery
- `REPORT` = docs/evaluation/geometry/runs/grounded-geometry-language-recovery/report.md
- `ARTIFACT_DIRECTORY` = docs/evaluation/geometry/runs/grounded-geometry-language-recovery/
- `START_BASE` = 034d89681
- `CODE_COMMIT` = cd2a21abc (CACHE_VERSION 155; candidate refreeze 9cf7dc57d, `9867d391…`, 127 files)
- `CLASSIFICATION` = NEW_PROSPECTIVE_TEXT_ACCEPTANCE + LANGUAGE_RECOVERY + SOURCE_GATE_NEGATION_FIX
- `PRODUCT_CHANGE` = YES (`slm_verified_normalizer.py` `VN12`–`VN17`, `registry.py` `_KHONG_KHANG_DINH`, `main.py` `CACHE_VERSION 155`; default `HYBRID_ROUTE_MODE = live` preserved)
- `MODEL_REQUEST_COUNT` = 0 cloud; local `Qwen3-0.6B-AxoV9-Q4_K_M` (`73f1484b…`) only
- `CORRECTS` = AXO_HYBRID_LOCAL_MODEL1_RECOVERY_OFFLINE_VISION (FIRST_FAILING_LAYER_AUDIT.json described its route replay as `runtime=None`, 0 model calls; the process-wide AxoV9 runtime answered parser-incomplete cases. Served cases named deterministic stand.)
- `CORRECTED_BY` = AXO_HYBRID_SEMANTIC_GROUNDING_SLM_RECOVERY (VERDICT_RECONCILIATION_V15.json)
- `VERIFICATION` = holdout-3/ (MANIFEST `a8427fcf…`, CRITERIA, ACCEPTANCE_FREEZE, CANDIDATE_FREEZE, ORACLE_REVIEW, PROVENANCE); LANGUAGE_RECOVERY_AUDIT.json; LIVE_TEXT_ACCEPTANCE_RESULTS.json; SLM_CONTRIBUTION_AUDIT.json; MODEL1_TEXT_ROLE_MATRIX.json; FULL_T3_CACHE155_RECEIPT.json (PASS); run.json
- `LIMITATIONS` = Holdout-3 agent-authored by the agent that fixes the product and aimed at known phrase families (`EXTERNAL_INDEPENDENCE = NOT_MEASURED`); text `58/66 = 0.879`; SLM gate `5/38` FAIL; measured in the shared worktree on a clean tracked tree, not a detached worktree; OCR/Vision postponed; `LOCAL_TEXT_MODEL1_VERIFIED / FULL_GEMINI_ROLE_REPLACEMENT_VERIFIED / MAIN_MERGE_READY = FALSE`.

## WAVE_ID = AXO_HYBRID_LOCAL_MODEL1_RECOVERY_OFFLINE_VISION

- `RUN_ID` = local-model1-recovery-offline-vision
- `REPORT` = docs/evaluation/geometry/runs/local-model1-recovery-offline-vision/report.md
- `ARTIFACT_DIRECTORY` = docs/evaluation/geometry/runs/local-model1-recovery-offline-vision/
- `START_BASE` = fd53c26ab
- `CODE_COMMIT` = df31847d3 (Codex, CACHE_VERSION 153) · 5c65f795e (takeover, CACHE_VERSION 154; candidate refreeze 11fb74fae, `7988f838…`, 127 files)
- `CLASSIFICATION` = POST_EXPOSURE_LIVE_REGRESSION + LOCAL_OCR_INPUT_VALIDATION + NEW_PROSPECTIVE_ACCEPTANCE_SCORE
- `PRODUCT_CHANGE` = YES (`local_geometry_parser.py` `normalize_problem_text`, `registry.py` closed clause / question-tail grammar, `main.py` `CACHE_VERSION 154`; default `HYBRID_ROUTE_MODE = live` preserved)
- `MODEL_REQUEST_COUNT` = 0 cloud; local `Qwen3-0.6B-AxoV9-Q4_K_M` (`73f1484b…`) only
- `CORRECTS` = AXO_HYBRID_LOCAL_MODEL1_FINALIZATION_TEST_CONSOLIDATION (exact Gram-area check for H057/H069 and live coverage of the post-T3 candidate; 79/100 registered and 81/100 audited are preserved)
- `CORRECTED_BY` = AXO_HYBRID_GROUNDED_GEOMETRY_LANGUAGE_RECOVERY
- `VERIFICATION` = POST_EXPOSURE_LIVE_REGRESSION.json (CACHE 152); ACCEPTANCE_FREEZE.json / CANDIDATE_FREEZE.json (Holdout-1); LIVE_ACCEPTANCE_RESULTS.json and OFFLINE_VISION_VALIDATION.json (CACHE 153); FULL_T3_CACHE153_RECEIPT.json (FAIL: interrupted, then evidence hygiene + environmental build); FIRST_FAILING_LAYER_AUDIT.json; holdout-2/ (PROVENANCE, MANIFEST, CRITERIA, ACCEPTANCE_FREEZE, CANDIDATE_FREEZE, LIVE_ACCEPTANCE_RESULTS); LIVE_REGRESSION_HOLDOUT1_CACHE154.json; FULL_T3_CACHE154_RECEIPT.json (PASS); run.json
- `LIMITATIONS` = Holdout-2 prospective `29/38 = 0.763` (< 0.85), SLM `2/10`; Holdout-1 regression `4/28` (exposed); agent-authored sets written after the CACHE 153 diagnosis (`holdout-2/PROVENANCE.json`); I02, I05, J03 images lack the `⊥`/`⟂` glyph; `LIVE_SIMULATION_ACCEPTED = FALSE`; `MAIN_MERGE_READY = FALSE`; `EXTERNAL_INDEPENDENCE / GEMINI_PARITY / PHYSICAL_TARGET_HARDWARE = NOT_MEASURED`.

## WAVE_ID = AXO_HYBRID_LOCAL_MODEL1_FINALIZATION_TEST_CONSOLIDATION

- `RUN_ID` = axo-hybrid-local-model1-finalization-test-consolidation
- `REPORT` = docs/evaluation/geometry/runs/axo-hybrid-local-model1-finalization-test-consolidation/AXO_HYBRID_V13_FINAL_REPORT.md
- `ARTIFACT_DIRECTORY` = docs/evaluation/geometry/runs/axo-hybrid-local-model1-finalization-test-consolidation/
- `START_BASE` = 55c2eaaea (merged `main` `ba8db5612`, `CACHE_VERSION 132`)
- `CODE_COMMIT` = 7615d6bca..47f4d9632 (scope compliance + informatics prune + section alignment + cache `148..150`) · b3173a02e (`axo-live-acceptance-harness/1`) · 29a71e2ff (shell consolidation) · 6b4442a46 (Holdout `/13` preregistration) · 7f196eed3 (`/12` Model 1 residuals §6.D) · 787be5445 (`§17` unit similarity + `§19` point `O` provenance + `§6.G` clarification) · e711f6550 (`§6.H` Model 1 replacement audit) · f99597d3e (`CACHE_VERSION 151`) · 8d3f1f06e (`refreeze-4`) · 4201356fb (Pass 1 bind) · 2cb7de4ef + 932376b6a (Pass 1 HTTP 409 archive + frontend `ProblemInput.tsx` fix) · 71aa200bc (`refreeze-5`) · f58a9f1f8 (Pass 2 bind, `831bcc0f503a6007…`, `127` files, `CACHE_VERSION 151`) · f3b4b56e8 (Holdout `/13` Pass 2 offline live acceptance) · 3c717eb9f (T3 regression fixes + `CACHE_VERSION 152`) · 4cb72973e (`fixtures-hybrid-preview-v152`) · 82b3e8cc3 (`refreeze-6`, `bc58949bced0a69c…`, `127` files)
- `CLASSIFICATION` = TEST_INFRASTRUCTURE_CONSOLIDATION + MODEL1_RESIDUAL_CLOSURE + UNIT_SIMILARITY_AND_PROVENANCE + POST_EXPOSURE_OFFLINE_LIVE_BROWSER_ACCEPTANCE
- `PRODUCT_CHANGE` = YES (`local_geometry_parser.py`, `local_slm_extractor.py`, `adaptive_input_router.py`, `adapter4_route.py`, `registry.py` preserving `geometry-functions/33` & `0` `app.ai` imports, `engine.py`, `typed_fact_next_bridge.py`, `simulation_state.py`, `hybrid-preview-adapter.ts`, `ProblemInput.tsx`, `main.py` `CACHE_VERSION 152`; default `HYBRID_ROUTE_MODE = live` preserved)
- `MODEL_REQUEST_COUNT` = 0 cloud; local `Qwen3-0.6B-AxoV9-Q4_K_M` (`73f1484b…`) only
- `VERIFICATION` = SHARED_LIVE_HARNESS_VALIDATION.json; TEST_INFRASTRUCTURE_CONSOLIDATION.md; ACCEPTANCE_MANIFEST.json (`529ba6b3…`, `0/27,832` overlaps); ACCEPTANCE_CRITERIA.json (`b8f88fb1…`); EVALUATION_FREEZE.json; ACCEPTANCE_FREEZE.json; CANDIDATE_FREEZE.json (`f58a9f1f8`); MODEL1_RESIDUAL_FAILURE_AUDIT.json & .md (`15/17` served); MODEL1_REPLACEMENT_AUDIT.json & .md (`test_model1_replacement_audit.py`); pass1_http409_idempotency_bug/ (`79/140` HTTP 409 archived); LIVE_ACCEPTANCE_RESULTS.json (`79/100 = 0.7900` raw / `81/100 = 0.8100` audited, `0` true wrong/numeric/grounding/relation errors, `28/28` safe refusals, `6/6` similarity, `0/6` underdetermined served + `4/6` clarification); SCENE_ORACLE_VERIFICATION.json (`87/87 MATHEMATICALLY_VALID`); SLM_LIVE_CONTRIBUTION_AUDIT.json (`7/25 = 0.2800` live `LOCAL_SLM_GROUNDED`, `+11` det rescues); VISUAL_AND_INTERACTION_ACCEPTANCE.json (`87/87` initial visual `min_ink = 0.8315` & interaction, `10/10` UI scenarios); NETWORK_ISOLATION_PROOF.json (`0` external/proxy/TCP); PERFORMANCE_BENCHMARK.json; `fixtures-hybrid-preview-v152/`; `npm run test:full` on `82b3e8cc3` (`FULL_PRODUCT_GATE_PASS` `930.0s`: `15,049` pytest + `203/2,345` vitest + build + demo `5/5+1/1` + crash `6/6`); AXO_HYBRID_V13_FINAL_REPORT.md; run.json
- `CORRECTS` = NONE
- `CORRECTED_BY` = AXO_HYBRID_LOCAL_MODEL1_RECOVERY_OFFLINE_VISION
- `LIMITATIONS` = author-constructed holdout (`EXTERNAL_INDEPENDENCE = NOT_MEASURED`); Pass 2 classification is `POST_EXPOSURE_AFTER_FRONTEND_IDEMPOTENCY_409_FIX` after fixing `ProblemInput.tsx` HTTP `409` reuse (`932376b6a`, `0` backend/Model 1 changes); Pass 2 evidence (`f3b4b56e8`) stays bound to `candidate` (`932376b6a`/`f58a9f1f8`, `CACHE 151`) while `npm run test:full` verified `candidate_refreeze_t3` (`3c717eb9f`/`82b3e8cc3`, `CACHE 152`); raw `79/100` (`81/100` audited after proving `H057` & `H069` hit `/12`-derived `_m_area_tri` missing `sqrt(det G)` = `32`/`24`) stays `< 0.85` (`LIVE_SIMULATION_ACCEPTED = FALSE`); `SLM_VERIFIED_SCENE_RATE = 7/25 = 0.2800 < 0.30` and raster image/scan OCR remains `503 LOCAL_ONLY_CLOUD_VISION_DISABLED` (`LOCAL_MODEL1_REPLACEMENT_VERIFIED = FALSE`); `SCOPED_CUTOVER_COMPLETED = FALSE`; `INDEPENDENT_H1_VALIDATION / PHYSICAL_TARGET_HARDWARE_4_8_GIB / GEMINI_PARITY / REAL_STUDENT_USABILITY = NOT_MEASURED`.

## WAVE_ID = AXO_HYBRID_COMPOSITIONAL_GEOMETRY_LANGUAGE_GROUNDED_SIMULATION

- `RUN_ID` = axo-hybrid-compositional-geometry-language-grounded-simulation
- `REPORT` = docs/evaluation/geometry/runs/axo-hybrid-compositional-geometry-language-grounded-simulation/AXO_HYBRID_V12_FINAL_REPORT.md
- `ARTIFACT_DIRECTORY` = docs/evaluation/geometry/runs/axo-hybrid-compositional-geometry-language-grounded-simulation/
- `START_BASE` = c44204786 (from /11 tip ef1075e7df4727e895a913ef4e6fdd8382b8d671)
- `CODE_COMMIT` = fb13d453a (clause analyzer + diacritic-free domain gate + compositional Source Gate) · f65659e63 (`local-geometry-parser/3` + `local-slm-extractor/6` + `slm-grounding-validator/6`) · 83c427a97 (`V11-VIS-1` `scene3d-view.tsx` + `§17`/`§19` handoffs) · 4f4162d87 (`CACHE_VERSION` 147) · blind candidate_1 22af36638 (`f3c185a08bf0f227fafc6621195017f3517d7227b20b93c7fdf86278103df40d`, 124 files, `0` diff `A4` locked files) · 963cef832 / candidate_refreeze_2 bcf1c7972 (`87a40770e14a730cbfafbf2a618ac747847c5f285ddd932057228816e39e73bd`, 124 files; fixes 7 historical backend pytest regressions uncovered in Full T3 gate)
- `CLASSIFICATION` = COMPOSITIONAL_NLU_AND_GROUNDED_SOURCE_GATE_AND_BLIND_LIVE_BROWSER_ACCEPTANCE
- `PRODUCT_CHANGE` = YES (`compositional_clause_analysis.py`, `domain_profile.py`, `local_geometry_parser.py`, `local_slm_extractor.py`, Source Gate `registry.py` preserving `geometry-functions/33` & `0` `app.ai` imports, `scene3d-view.tsx`, `main.py` `CACHE_VERSION 147`; default `HYBRID_ROUTE_MODE = live` preserved)
- `MODEL_REQUEST_COUNT` = 0 cloud; local `Qwen3-0.6B-AxoV9-Q4_K_M` (`73f1484b…`) only
- `VERIFICATION` = V12_ACCEPTANCE_MANIFEST.json (`f2fabd0b…`); V12_EVALUATION_FREEZE.json; V12_CANDIDATE_FREEZE.json (`219a172d8`); LIVE_ACCEPTANCE_RESULTS.json (`88/105 = 0.8381`, `wrong_served = 0`, `28/28` safe refusals); SCENE_ORACLE_VERIFICATION.json (`88/88 MATHEMATICALLY_VALID`); SLM_LIVE_CONTRIBUTION_AUDIT.json (`17/32 = 0.5312` live `LOCAL_SLM_GROUNDED`, `+39` det rescues); VISUAL_AND_INTERACTION_ACCEPTANCE.json (`88/88` initial framing & interactions, `9/10` UI scenarios); PERFORMANCE_AND_RESOURCE_REPORT.json; NETWORK_ISOLATION_PROOF.json; ABLATION_AND_GENERALIZATION_REPORT.md; RESIDUAL_GAPS_AND_HANDOFF_ROADMAP.md; THESIS_EVIDENCE_SUMMARY.md; FINAL_VERIFICATION_RECEIPTS.json (`FULL_PRODUCT_GATE_PASS` on `bcf1c7972`: `15,234` pytest + `146/2,077` vitest + build + demo `5/5+1/1` + crash `6/6` in `790.3s`); run.json; handoff/derived_point_o_provenance.patch
- `CORRECTS` = NONE
- `CORRECTED_BY` = NONE
- `LIMITATIONS` = author-constructed blind set (`EXTERNAL_INDEPENDENCE = NOT_MEASURED`); blind Step 6 receipts remain bound to `candidate_1` (`4f4162d87` / `f3c185a08bf0f227…`) while Full T3 verified `candidate_refreeze_2` (`963cef832` / `bcf1c7972`); `GROUNDED_SLM_RECOVERY_VERIFIED = TRUE` (`17/32 = 0.5312`) and `VISUAL_INITIAL_FRAMING_VERIFIED = TRUE` (`88/88 = 1.0`), but `LIVE_SIMULATION_ACCEPTED = FALSE` (`0.8381 < 0.85`, `2` cases short; `17` residual cases catalogued in `RESIDUAL_GAPS_AND_HANDOFF_ROADMAP.md`); `I05` scenario hit `VD01` `§17` `capability_gap` card; `live SLM p95 = 6,703.0 ms > 5,000 ms` on dev host; `INDEPENDENT_H1_VALIDATION / PHYSICAL_TARGET_HARDWARE_4_8_GIB / GEMINI_PARITY / REAL_STUDENT_USABILITY = NOT_MEASURED`; `A4` (`planner/engine/typed_fact_next/adapter4/scene3d/construction_planner`) kept `0` diff.

## WAVE_ID = AXO_HYBRID_SIMULATION_INTENT_GENERALIZATION_GROUNDED_SLM_RECOVERY

- `RUN_ID` = axo-hybrid-simulation-intent-generalization-grounded-slm-recovery
- `REPORT` = docs/evaluation/geometry/runs/axo-hybrid-simulation-intent-generalization-grounded-slm-recovery/FINAL_MASTER_REPORT.md
- `ARTIFACT_DIRECTORY` = docs/evaluation/geometry/runs/axo-hybrid-simulation-intent-generalization-grounded-slm-recovery/
- `START_BASE` = 2f12b96b0 (AXO HYBRID /10 head)
- `CODE_COMMIT` = 806a7d338 · 0557dcaf6 · 3e5eb8809 · fcf68e91b · b15fd9e92 · 5c25c7ea9 (CACHE_VERSION 146) · 31e6b47c9 · candidate fad0db5f2 / 18aadea7b (13a320603f40bbc32730c26fc6c3232b6c0f00fdfdc2e3e49ba258aca25806f6, 123 files)
- `CLASSIFICATION` = SLM_CAUSAL_AUDIT + PRODUCT_FIXES + BLIND_LIVE_BROWSER_ACCEPTANCE_LOCAL_ONLY_SCOPED
- `PRODUCT_CHANGE` = YES (parser, SLM adapter, Source Gate `_VAT_MO_PHONG` only, frontend); CACHE_VERSION 145 -> 146; default HYBRID_ROUTE_MODE = live unchanged
- `MODEL_REQUEST_COUNT` = 0 cloud; local AxoV9 GGUF only
- `VERIFICATION` = V11_LIVE_ACCEPTANCE_FREEZE.json (frozen before any live call, fec016682); V11_LIVE_ACCEPTANCE_RESULTS.json; V11_MATHEMATICAL_SCENE_VALIDATION.json; V11_SLM_REQUIRED_EVALUATION.json; V11_UI_SCENARIO_RESULTS.json; evidence/browser/; evidence/ui/; evidence/network/; evidence/memory/; evidence/slm20/; evidence/v17/
- `CORRECTS` = NONE (adds to /10: SLM 0/20 was contract/Source Gate, not model capability — 17/20 model outputs correct)
- `CORRECTED_BY` = NONE
- `LIMITATIONS` = author-constructed blind set (EXTERNAL_INDEPENDENCE = NOT_MEASURED; S09-S11 SPEC_ANTICIPATED); LIVE_SIMULATION_ACCEPTED = FALSE (0.659 < 0.85); GROUNDED_SLM_RECOVERY_VERIFIED = FALSE (4/30); U08 fix and SLM stratum audit are post hoc; I06 harness threshold corrected after the first run (disclosed); PHYSICAL_TARGET_HARDWARE / GEMINI_PARITY / REAL_STUDENT_USABILITY = NOT_MEASURED

# EVIDENCE_INDEX.md — Chỉ mục bằng chứng và chuỗi đính chính (Master Evidence Index)

## WAVE_ID = AXO_HYBRID_LOCAL_ONLY_3D_SIMULATION_LIVE_ACCEPTANCE_CUTOVER

- `RUN_ID` = axo-hybrid-local-only-3d-simulation-live-acceptance-cutover
- `REPORT` = docs/evaluation/geometry/runs/axo-hybrid-local-only-3d-simulation-live-acceptance-cutover/FINAL_MASTER_REPORT.md
- `ARTIFACT_DIRECTORY` = docs/evaluation/geometry/runs/axo-hybrid-local-only-3d-simulation-live-acceptance-cutover/
- `START_BASE` = 38c6efbdb (AXO HYBRID /9 head)
- `CODE_COMMIT` = e10697092 (frontend keyless) · 7554e2b72 (local-slm keep-alive fix) · a0f979392 (candidate refreeze ce3e3c4b5cc9e075bc260f50e64dc5647408d1a3a614db67bd6d17a3b1d1eb6a, 123 files) · 5a07be9b4 (pending template metadata rebind)
- `CLASSIFICATION` = LIVE_BROWSER_ACCEPTANCE_LOCAL_ONLY_SCOPED_REHEARSAL
- `PRODUCT_CHANGE` = YES (frontend local-only UX; runtime transport fix); CACHE_VERSION = 145 unchanged; default HYBRID_ROUTE_MODE = live unchanged
- `MODEL_REQUEST_COUNT` = 0 cloud; local AxoV9 GGUF only
- `VERIFICATION` = ACCEPTANCE_FREEZE.json (frozen before run, 451a59040); LIVE_SIMULATION_ACCEPTANCE_RESULTS.json; SCENE3D_MATHEMATICAL_VALIDATION.json; evidence/browser/; evidence/ui4/; evidence/runtime/; evidence/egress_proxy_*.jsonl; evidence/tcp_sampler_*.jsonl
- `CORRECTS` = NONE (adds: /9 LOCAL_ONLY_SCOPED_RELEASE_READY did not exercise idle gaps; keep-alive defect found live and fixed)
- `CORRECTED_BY` = NONE
- `LIMITATIONS` = author-constructed dataset (pass 2 not blind); oracle v2 amended after pass 1 (v1 output kept); LIVE_SIMULATION_ACCEPTED = FALSE (completion 0.625 < 0.85); SLM route served 0/20; FULLY_OFFLINE_RUNTIME / PHYSICAL_TARGET_HARDWARE / GEMINI_PARITY = NOT_MEASURED

## WAVE_ID = AXO_HYBRID_LOCAL_AI_REPLACEMENT_VIETNAMESE_NLU_OFFLINE_CUTOVER

- `RUN_ID` = axo-hybrid-local-ai-replacement-vietnamese-nlu-offline-cutover
- `REPORT` = docs/evaluation/geometry/runs/axo-hybrid-local-ai-replacement-vietnamese-nlu-offline-cutover/FINAL_MASTER_REPORT.md
- `ARTIFACT_DIRECTORY` = docs/evaluation/geometry/runs/axo-hybrid-local-ai-replacement-vietnamese-nlu-offline-cutover/
- `START_BASE` = c73506cb23b0b365d8e475c6b5386a31176a669b
- `CODE_COMMIT` = f285fcec1afc097084e3fab154f583f01620cab7 (7 owned backend files; 0 diffs frontend/**, registry.py/planner.py/engine.py, backend/experimental/construction_planner/, and 4 locked Gemini surfaces)
- `CLASSIFICATION` = LOCAL_AI_VIETNAMESE_NLU_AND_SCOPED_LOCAL_ONLY_CUTOVER
- `PRODUCT_CHANGE` = YES; CACHE_VERSION = 145 (145:route-d); cache namespace HYBRID_V9_LOCAL_SLM (preserving HYBRID_V7_LOCAL_SLM); default HYBRID_ROUTE_MODE = live preserved; measured_system = a7a6bc4157d02018d5a67e5ee408469f22795385f920444eafc39d4772fa8330 (123 files); P1 C60 Gold Arm A 13/42 vs Arm B Raw 15/42 vs Arm B Canon 33/42 (9 upstream unsolvable) vs Arm C Canon 18/42; P2 slm-verified-normalizer/3 (VN06-VN11) + local-slm-extractor/4 (v9, tetrahedron OABC->O.ABC fix, 4-goal GBNF cap, cent, cube edge, REQUEST_NOT_ANSWERED) + fast-path lifts AxoV7 C60 to 26/42 (61.90%, 23 fast + 3 SLM, 0 wrong-served); P3 disjoint GTX 1650 LoRA (train_v9=474, val_v9=126, 0 overlaps across 565 external items, max_4gram=0.3611, Epoch 3 val_loss=0.0203) -> Qwen3-0.6B-AxoV9-Q4_K_M.gguf (396,704,736 B, sha256 73f1484b08b97ed2a1f44e32bcf6610210c7fda51567c4cd0a03d98dffc6cc35, preserving AxoV7 36e784d1... & orig ac2d9771...): val_v9 +GBNF 94/94 (100%) + 32/32 (100%), C60 = 32/42 (76.19%: 23 fast + 9 SLM = 96.97% Gold Canon ceiling, +6 SLM rescues D09/D11/L19/L21/L24/L30, 0 wrong-served); P4 local-slm-runtime/4 (-b 512 -ub 512, max_tokens=256, fixed explicit-runtime cache, single-flight coalescing): mixed warm uncached n=100 100/100 p50/p95=1270.35/4109.98 ms (<=5000 ms), pure n=100 4011.93/5411.75 ms (33.0 tok/s), warm cached n=25 p50=29.24 ms, fast-path 33.90 ms, cold 6104.96 ms, peak WS 973.28 MiB, private commit 637.5 MiB; P5 single-shot SLM_V9_UNSEEN_150 (105+/45-, 0 overlaps across 1165 items): 94/105 (89.52%, Wilson 95% CI [0.8221, 0.9405]) + 45/45 (100%, [0.9213, 1.0000]) = 139/150 (92.67%, [0.8735, 0.9586]), 0 wrong-served, EXTERNAL17 = 12/12 + 5/5; P6 9 Gemini surfaces audited; P7-P8 offline-lab / local-only-scoped / local-shadow / gated local-only-general, keyless /api/health, 503 LOCAL_ONLY_CLOUD_VISION_DISABLED, 10 clean UX states, --rollback v7 verified, AST 0 / egress 0, test_api 14/14, test_local_only 5/5, 3 handoff/*.patch git apply --check PASS; P9 0 baseline regressions (11 suites), 0 Mode A leaks, 0 continuity/token leaks, Construction /2 26c9b505... intact, 16/16 security/fault checks PASS, +14 net positives on historical SLM suites (0 wrong-served); clean freeze 107fd290d targeted 14 modules 280 passed (145.13s) and full backend pytest 15099 passed, 7 skipped, 3 deselected, 12 xfailed, 0 failed (931.68s).
- `MODEL_REQUEST_COUNT` = 0
- `VERIFICATION` = run.json; BASELINE_AND_OWNERSHIP_AUDIT.md; GEMINI_DEPENDENCY_INVENTORY.json; GEMINI_REPLACEMENT_COVERAGE_REPORT.md; LOCAL_REPLACEMENT_COVERAGE_REPORT.md; C60_CASE_LEVEL_ROOT_CAUSE.json; C60_GOLD_INTERVENTION_RESULTS.json; C60_POST_P2_V9_RESULTS.json; C60_POST_P3_V9_RESULTS.json; SLM_V9_BOTTLENECK_REPORT.md; DETERMINISTIC_VIETNAMESE_CLOSURE.md; SLM_V9_TRAINING_MANIFEST.json; SLM_V9_TRAINING_RUN.json; SLM_V9_QUANTIZATION_COMPARISON.json; SLM_V9_QUANTIZATION_EVALUATION.json; SLM_V9_MODEL_MANIFEST.json; SLM_V9_TRAINING_DECISION.md; SLM_V9_ABLATION.json; SLM_V9_RUNTIME_PERFORMANCE.json; SLM_V9_SYSTEM_RESOURCE_REPORT.md; SLM_V9_UNSEEN_MANIFEST.json; SLM_V9_UNSEEN_EVALUATION.json; SLM_V9_CAPABILITY_MATRIX.json; LOCAL_ONLY_ROUTING_DESIGN.md; LOCAL_ONLY_PRODUCT_INTEGRATION_REPORT.md; OFFLINE_NETWORK_ISOLATION_REPORT.md; LOCAL_MODEL_PROVISIONING_REPORT.md; LOCAL_AI_USER_EXPERIENCE_REPORT.md; SLM_V9_REGRESSION_RESULTS.json; SLM_V9_REGRESSION_REPORT.md; LOCAL_ONLY_CUTOVER_DECISION.md; OWNER_HANDOFF.md; FINAL_MASTER_REPORT.md; pending_template_refresh.json; handoff/default_cutover_local_only_scoped.patch; handoff/frontend_local_ai_status_and_keyless_ux.patch; handoff/source_gate_optional_grammar.patch
- `CORRECTS` = NONE
- `CORRECTED_BY` = NONE
- `LIMITATIONS` = GOAL_A_OPT_IN_ROUTE = LOCAL_ONLY_SCOPED_RELEASE_READY; DEFAULT_CUTOVER_AND_UI_AND_SOURCE_GATE = BLOCKED_OWNERSHIP (3 handoff patches); GOAL_B_GEMINI_REPLACEMENT = NOT_EQUIVALENT_FULL_REPLACEMENT (503 LOCAL_ONLY_CLOUD_VISION_DISABLED, 9/42 C60 upstream bridge limits); EXTERNAL_INDEPENDENCE = NOT_MEASURED (sealed_H1 & locked_W2_W3 unopened); PHYSICAL_TARGET_HARDWARE / GEMINI_PARITY / INDEPENDENT_H1_VALIDATION / REAL_STUDENT_USABILITY = NOT_MEASURED.

## WAVE_ID = AXO_CONSTRUCTION_PROOF_INTEGRITY_INDEPENDENT_EVALUATION_CONTROLLED_INTEGRATION

- `RUN_ID` = axo-construction-proof-integrity-independent-evaluation-controlled-integration
- `REPORT` = docs/evaluation/geometry/runs/axo-construction-proof-integrity-independent-evaluation-controlled-integration/FINAL_MASTER_REPORT.md
- `ARTIFACT_DIRECTORY` = docs/evaluation/geometry/runs/axo-construction-proof-integrity-independent-evaluation-controlled-integration/
- `START_BASE` = a0f573913a03a3d08a16e308663a654b454ff9c3
- `CODE_COMMIT` = 03200886abb23685a669877b0d2ec572e0687d93 (frozen experimental package `26c9b505fc7796ed9ff6a5c9578701978e92b9c1d6726a8208916a9ea3dca60c` over unmodified frozen product 6310113f2202bc3a4919406b26fad08cb09b38c9 / 9a9352d586caa360f82052ba1b76fe9b4227f26c, 0 diffs backend/app/** & frontend/)
- `CLASSIFICATION` = OFFLINE_CONSTRUCTION_PROOF_INTEGRITY_EVALUATION_AND_INTEGRATION_HANDOFF
- `PRODUCT_CHANGE` = NO; CACHE_VERSION = 145 (145:route-d); default HYBRID_ROUTE_MODE = live preserved; measured_system = 113a6a7cf6bbc15ac23119150b805437e785d2b0714b26c2157d147514c2ef67 (123 files); v1_immutability = True (16/16); reconciled 40 cases P_metric (A1 33/40, Cand B 39/40, Cand C 40/40) & P_strict (A1 32/40 [26/33], A2 38/40 [32/33, B09 budget, 0 Source Gate fails, 2/33 derived aux witness C06/C08, 0/33 multi-plan, avg 17.666 ms], Cand B 40/40 behavior [D02 label corrected], Cand C 40/40 [33/33 L0-L4, 5/5 Group E multi-plan, avg 65.463 ms / 85.641 ms E2E]); 6 orthogonal witness flags (26/33 historical aux>0, 16/33 genuine implicit aux, A07 seg_C_A fixed); multi-label N0..N5 on v1 28 CASE_B (N0=4, N1=12, N2=22, N3=17, N4=14, N5=1, NEG=6); construction-exact-verifier/2 rejects 12/12 mutations (11/12 bypassed v1, incl L4 certificates.verify_perpendicular_witness fix); Oracle Isolation AST 0 hits (C01 SHA256 d2ba3235... invariant); 9/9 geometric invariances PASS (incl SO(3,Q) & GL(3,Q) covariant Gram G'=A^-T G A^-1); single-shot unseen holdout N=60 (44+/16-, EXTERNAL_INDEPENDENCE = NOT_MEASURED): 53/60 overall (88.3%), 42/44 positive (95.5%, 0 wrong answers, 6/6 oblique prism Gram), 11/16 negative exact label (16/16 fail-closed), exposing 3 post-freeze gaps (H17/H44/HN05 same-coord alias, HN04/HN13/HN14 pre-search taxonomy, HN11 quote unread); Search Stress depth 2..20 19.02-58.343 ms, budget limits 0 false CONTRADICTORY, B01 E2E 47.04 ms; VerifiedInputBridge (0 Source Gate bypass) + integration_adapter.py (off/shadow/experimental + fallback) + presentation_validator.py (6 invariants) + DeterministicModel2BaselineSelector + 2/2 handoff patches git apply --check PASS; 34/34 /1+/2 pytests PASS (13.78s); full backend pytest 15070 passed, 7 skipped, 3 deselected, 12 xfailed, 0 failed (770.27s)
- `MODEL_REQUEST_COUNT` = 0
- `VERIFICATION` = run.json; BASELINE_AND_OWNERSHIP_AUDIT.md; CONSTRUCTION_V1_BENCHMARK_RECONCILIATION.md; CONSTRUCTION_V1_METRIC_RECONCILIATION.json; CONSTRUCTION_GOAL_SEMANTICS.md; FAIR_PLANNER_COMPARISON_DESIGN.md; FAIR_PLANNER_COMPARISON_RESULTS.json; PROOF_INTEGRITY_AUDIT.md; PROOF_MUTATION_TEST_RESULTS.json; ORACLE_ISOLATION_REPORT.md; GEOMETRY_INVARIANCE_RESULTS.json; CONSTRUCTION_NOVELTY_RECLASSIFICATION.json; INDEPENDENT_CONSTRUCTION_HOLDOUT_MANIFEST.json; INDEPENDENT_CONSTRUCTION_EVALUATION.json; SEARCH_STRESS_BENCHMARK.json; CONSTRUCTION_INTEGRATION_DESIGN.md; CONSTRUCTION_BACKEND_INTEGRATION_REPORT.md; SCENE3D_INTEGRATION_REPORT.md; PRESENTATION_STEP_VALIDATION.md; MODEL2_DETERMINISTIC_BASELINE.md; CONSTRUCTION_V2_REGRESSION_REPORT.md; CONSTRUCTION_RELEASE_READINESS_DECISION.md; FINAL_MASTER_REPORT.md; handoff/backend_adapter4_dynamic_construction_flag.patch; handoff/frontend_scene3d_multiplan_switcher.patch
- `CORRECTS` = AXO_CONSTRUCTION_VERIFIED_GRAPH_DYNAMIC_PLANNER_FEASIBILITY
- `CORRECTED_BY` = NONE
- `LIMITATIONS` = VERDICT = Level 2 - BACKEND_INTEGRATION_READY (HYBRID_ROUTE_MODE=live default preserved, 0 Needle 3, 0 fine-tuning); INTEGRATION_STATUS = BLOCKED_OWNERSHIP (Gate F7 = BLOCKED_OWNERSHIP on backend/app/**, Gate F8 = PASS_ARTIFACT_ONLY on frontend/ under axo-geometry-library); EXTERNAL_INDEPENDENCE = NOT_MEASURED (INTERNAL_POST_FREEZE_INDEPENDENT_SYNTHESIS); post-freeze holdout gaps (H17/H44/HN05 alias, HN04/HN13/HN14 pre-search goal check, HN11 Source Gate) + Registry/33 7/23 operators + MAX_MEMORY_DECLARATIONS=32 remain open; PHYSICAL_LOW_END/GEMINI_PARITY/H-1/USABILITY = NOT_MEASURED.

## WAVE_ID = AXO_CONSTRUCTION_VERIFIED_GRAPH_DYNAMIC_PLANNER_FEASIBILITY

- `RUN_ID` = axo-construction-verified-graph-dynamic-planner-feasibility
- `REPORT` = docs/evaluation/geometry/runs/axo-construction-verified-graph-dynamic-planner-feasibility/FINAL_MASTER_REPORT.md
- `ARTIFACT_DIRECTORY` = docs/evaluation/geometry/runs/axo-construction-verified-graph-dynamic-planner-feasibility/
- `START_BASE` = 498f354608c45ce98ba4f75a0222afbe56139ce2
- `CODE_COMMIT` = 418dd89f88aed7bcd2a2eb8dbc376077345fd37a (isolated prototype backend/experimental/construction_planner/ + scripts/ + tests/ + run artifacts; auditing unmodified frozen product 6310113f2202bc3a4919406b26fad08cb09b38c9 / 9a9352d586caa360f82052ba1b76fe9b4227f26c, 0 diffs backend/app/** & frontend/)
- `CLASSIFICATION` = OFFLINE_CONSTRUCTION_GRAPH_AND_DYNAMIC_PLANNER_PROTOTYPE
- `PRODUCT_CHANGE` = NO; CACHE_VERSION = 145 (145:route-d); default HYBRID_ROUTE_MODE = live preserved; measured_system = 113a6a7cf6bbc15ac23119150b805437e785d2b0714b26c2157d147514c2ef67 (123 files); Phase A audit_existing_construction_architecture.py inspects 64 Registry functions (24 fact / 23 ask / 16 construct / 1 escape; 15/64 PlanningContract; ask_distance_point_plane has_auxiliary_foot_point=false; MAX_MEMORY_DECLARATIONS=32); prototype implements verified-construction-graph/1 (16-field nodes, provenance, canonical_geom_key) + presentation-step-graph/1 + 23 construction-operator/1 operators (witness-enforced evaluate_goal_if_witnessed) + dynamic-construction-planner/1 + L0-L4 Gram SPD verifier + scene3d bridge (L4=0 issues) + read-only 5-rule fail-closed model2-action-interface/1 (0 Needle 3 dependency); 40-case Gold Typed Facts (Groups A-E, seed=0): Candidate B 40/40 (33/33 L0-L4 + oracle via axo-math-evaluator/2 + 0 Scene3D continuity errors, 7/7 safe refusals incl D02 coincident AA, 5/5 multi-plan >=2, Novelty 28 CASE_B / 5 CASE_A / 1 CASE_C D06 / 6 neg, 0.0 timeout, avg_search_ms=26.096, max=155.941, max_peak_mem=335.87 KiB) vs Baseline A 32/40 (26/33 served, 0/33 aux witness in Scene3D, B01/B06 UNDERDETERMINED_POINT, B09 IR_MEMORY_BUDGET_EXCEEDED, D02 served 0a, +4 synthetic quote misses, avg_ms=105.534); 16/16 section-19 pytests PASS (3.14s; 76/76 w/ /8); full backend pytest 15046 passed, 7 skipped, 3 deselected, 12 xfailed, 0 failed (777.24s)
- `MODEL_REQUEST_COUNT` = 0
- `VERIFICATION` = run.json; CONSTRUCTION_CAPABILITY_INVENTORY.json; EXISTING_CONSTRUCTION_ARCHITECTURE_AUDIT.md; VERIFIED_CONSTRUCTION_GRAPH_DESIGN.md; CONSTRUCTION_OPERATOR_INVENTORY.json; DYNAMIC_PLANNER_SEARCH_DESIGN.md; CONSTRUCTION_EXACT_VERIFICATION_REPORT.md; SCENE3D_COMPATIBILITY_REPORT.md; MODEL2_INTERFACE_READINESS.md; CONSTRUCTION_OWNER_HANDOFF.md; GOLD_CONSTRUCTION_BENCHMARK_MANIFEST.json; GOLD_CONSTRUCTION_BENCHMARK_RESULTS.json; DYNAMIC_COMPOSITION_EVALUATION.json; CONSTRUCTION_PERFORMANCE.json; CONSTRUCTION_REGRESSION_REPORT.md; CONSTRUCTION_FEASIBILITY_DECISION.md; FINAL_MASTER_REPORT.md
- `CORRECTS` = NONE
- `CORRECTED_BY` = AXO_CONSTRUCTION_PROOF_INTEGRITY_INDEPENDENT_EVALUATION_CONTROLLED_INTEGRATION
- `LIMITATIONS` = VERDICT = FEASIBLE_IN_ISOLATED_PROTOTYPE_NEEDS_INTEGRATION_WAVE (RESEARCH_PROTOTYPE_NON_PRODUCTION; HYBRID_ROUTE_MODE=live default preserved); Gate E6 = PASS_ARTIFACT_ONLY (FRONTEND_INTEGRATION = BLOCKED_OWNERSHIP under axo-geometry-library); Case C curved/higher-degree tangent (D06) UNSUPPORTED_OPERATOR; integration into backend/app/simulation/** awaits owner approval wave; PHYSICAL_LOW_END/GEMINI_PARITY/H-1/USABILITY unchanged NOT_MEASURED.

## WAVE_ID = INDEPENDENT_VALIDATION_LOCAL_AI_PRODUCTION_READINESS

- `RUN_ID` = independent-validation-local-ai-production-readiness
- `REPORT` = docs/evaluation/geometry/runs/independent-validation-local-ai-production-readiness/FINAL_MASTER_REPORT.md
- `ARTIFACT_DIRECTORY` = docs/evaluation/geometry/runs/independent-validation-local-ai-production-readiness/
- `START_BASE` = ae20a9a6e02a00dea19c259c4e8d02350028e4d1
- `CODE_COMMIT` = 6ca84e5367f7dd2e21f58978ef8d4c196c7959cb (auditing frozen product 6310113f2202bc3a4919406b26fad08cb09b38c9 / 9a9352d586caa360f82052ba1b76fe9b4227f26c, 0 diffs backend/app/** & frontend/)
- `CLASSIFICATION` = OFFLINE_INDEPENDENT_LOCAL_SLM_VALIDATION
- `PRODUCT_CHANGE` = NO; CACHE_VERSION = 145 (145:route-d); cache namespace HYBRID_V7_LOCAL_SLM; default HYBRID_ROUTE_MODE = live preserved (opt-in local-slm); measured_system = 113a6a7cf6bbc15ac23119150b805437e785d2b0714b26c2157d147514c2ef67 (123 files); slm_math_evaluator_v2.py (56/56 pytests) reconciles /7 SLM_V7_HOLDOUT_112 Config A/B/C/D = 39/47/58/74 of 80 (92.50% Config D, 0 true wrong-served across /5–/8, 0 hidden discrepancies on /5–/6 & ablation); P2 proves v7h_p8_01..05 are MODEL_SEMANTIC_ERROR (AxoV7 omits rect(base) when "đáy" missing, Gold SERVED 5/5 through Source Gate), v7h_p5_09 is arg swap caught by Source Gate, slm_h23 is AxoV7 checkpoint over-conservatism regression, 26-category capability matrix built; P3 zero-leakage PERMISSIBLE_UNSEEN_77 (C60 60 + External17 17, 0 overlaps, max_4gram=0.1505) scores External17 12/12 (100%) + 5/5 OOS, C60_BLIND_NLU 13/42 (30.95%, C->D +0/-0 p=1.0, Source Gate rejects 6->12), combined 25/54 (46.30%), 0 wrong-served, 18/18 safe refusals; P4 Win32 host (15.78 GiB, n=100 6T mixed uncached) peak comb WS 973.29 MiB <= 2048 MiB (0 leak Q1->Q4), mixed e2e p50/p95 = 3630.08/6898.88 ms (FAIL <= 5000 ms), c=2/4 p95 = 9721.52/18580.68 ms, c=6 max_q=2 clean recovery, threads=2 p95 = 6093.38 ms (simulated); P8 scoped-local-routing-sim/1 0 wrong-served across 189 cases (4/4), 0 regressions across 11 baseline suites, 16/16 security/runtime checks PASS, 91/91 SLM+/8 pytests PASS, clean-tree full backend pytest 15026 passed, 7 skipped, 3 deselected, 12 xfailed, 0 failed (702.93s on 6ca84e536).
- `MODEL_REQUEST_COUNT` = 0
- `VERIFICATION` = run.json; BASELINE_INTEGRITY_REPORT.md; EVALUATOR_RECONCILIATION.json; EVALUATOR_CORRECTION_REPORT.md; SLM_FAILURE_AUDIT_TRACES.json; SLM_CAPABILITY_MATRIX.json; SLM_FAILURE_CASE_AUDIT.md; PERMISSIBLE_UNSEEN_CORPUS_MANIFEST.json; PERMISSIBLE_UNSEEN_CORPUS_EVALUATION.json; INDEPENDENT_DATASET_PROTOCOL.md; SYSTEM_RESOURCE_AND_CONCURRENCY_BENCHMARK.json; RESOURCE_READINESS_REPORT.md; SOURCE_GATE_OWNER_STATUS.md; GEMINI_PARITY_PROTOCOL.md; REAL_STUDENT_PILOT_PROTOCOL.md; SCOPED_LOCAL_ROUTING_SIMULATION.json; LOCAL_ROUTING_READINESS.md; SLM_V8_REGRESSION_RESULTS.json; SLM_V8_REGRESSION_REPORT.md; SLM_RELEASE_READINESS_DECISION.md; FINAL_MASTER_REPORT.md
- `CORRECTS` = DETERMINISTIC_GEOMETRY_LANGUAGE_CLOSURE_SLM_FINETUNING
- `CORRECTED_BY` = NONE
- `LIMITATIONS` = VERDICT = EXPERIMENTAL_LOCAL (Level 1; calibrates /7 general Level 2 downward; keeps HYBRID_ROUTE_MODE=live default); INDEPENDENT_EXTERNAL_CORPUS = BLOCKED_DATA_ACCESS; PHYSICAL_LOW_END = NOT_MEASURED; GEMINI_PARITY = NOT_MEASURED; INDEPENDENT_H1_VALIDATION = NOT_MEASURED; REAL_STUDENT_USABILITY = NOT_MEASURED; SOURCE_GATE_OWNER_HANDOFF = BLOCKED_OWNERSHIP; FRONTEND_INTEGRATION = BLOCKED_OWNERSHIP.

## WAVE_ID = DETERMINISTIC_GEOMETRY_LANGUAGE_CLOSURE_SLM_FINETUNING

- `RUN_ID` = deterministic-geometry-language-closure-slm-finetuning
- `REPORT` = docs/evaluation/geometry/runs/deterministic-geometry-language-closure-slm-finetuning/FINAL_MASTER_REPORT.md
- `ARTIFACT_DIRECTORY` = docs/evaluation/geometry/runs/deterministic-geometry-language-closure-slm-finetuning/
- `START_BASE` = 43bef643d2c528053526d363ee578065e60e6116
- `CODE_COMMIT` = 6310113f2202bc3a4919406b26fad08cb09b38c9 (frozen clean 9a9352d586caa360f82052ba1b76fe9b4227f26c)
- `CLASSIFICATION` = OFFLINE_LOCAL_SLM_EMPIRICAL_BENCHMARK
- `PRODUCT_CHANGE` = YES; CACHE_VERSION = 145 (145:route-d); cache namespace HYBRID_V7_LOCAL_SLM; default HYBRID_ROUTE_MODE = live preserved (local-slm opt-in); measured_system = 113a6a7cf6bbc15ac23119150b805437e785d2b0714b26c2157d147514c2ef67 (123 files, cay_lam_viec_sach = true); 4 locked Gemini surfaces unchanged; frontend 0 diff; pending C21 templates metadata refreshed (PENDING_OWNER_DECISION, paid_project_confirmed = false); clean-tree full backend pytest 14944 passed, 7 skipped, 3 deselected, 12 xfailed, 0 failed (840.17s on 9a9352d58); LoRA SFT (train 342 / val 92 Epoch 2 on GTX 1650 -> AxoV7 Q4_K_M 36e784d135627225e0b9c11b097c9a36222ee1e0e3f6f1d6116cc3060ac5e148: val 63/68 = 92.65% + 24/24 neg, 0 wrong-served); diagnostic ablation HOLDOUT_40 25/28 C / 24/28 D, SLM_NEW_HOLDOUT_48 32/32 (100%) D (p=0.03125); single-shot blind SLM_V7_HOLDOUT_112 (80+/32-, max_4gram=0.3396, sealed H-1/W2_W3 unopened): D 69/80 (86.25%) raw / 74/80 (92.50%) audited (EVI.same_value('cos²=...') -> None on v7h_p7_06..10 across all A/B/C/D), 32/32 neg, 0 true wrong-served leaks, 0 continuity errors, H1 (B->C) +11 (p=0.000977), H2 (C->D) +16 (p=0.000031, h=0.4800); CPU warm 6T 3438.61/4870.26 ms (8T 3329.70/4519.61 ms, holdout 3727.57/4728.25 ms, cache hit 36.45/49.50 ms), peak RSS 1044.43 MiB; 0 regressions across 11 suites; 23/23 SLM pytests PASS; 14/14 fault/adversarial checks PASS (original + fine-tuned GGUF)
- `MODEL_REQUEST_COUNT` = 0
- `VERIFICATION` = run.json; DETERMINISTIC_LANGUAGE_CLOSURE.md; SOURCE_GATE_COMPATIBILITY_REPORT.md; SOURCE_GATE_OWNER_HANDOFF.md; SLM_POST_CLOSURE_EVALUATION.json; SLM_FINE_TUNING_READINESS.md; SLM_TRAINING_DATA_MANIFEST.json; SLM_TRAINING_IMPLEMENTATION.md; SLM_TRAINING_RUN.json; SLM_ADAPTER_MODEL_MANIFEST.json; SLM_QUANTIZATION_EVALUATION.json; SLM_V7_ABLATION.json; SLM_V7_HOLDOUT_MANIFEST.json; SLM_V7_HOLDOUT_EVALUATION.json; SLM_V7_PERFORMANCE.json; SLM_V7_REGRESSION_RESULTS.json; SLM_V7_REGRESSION_REPORT.md; SLM_REPLACEMENT_DECISION.md; pending_template_refresh.json; FINAL_MASTER_REPORT.md
- `CORRECTS` = NONE
- `CORRECTED_BY` = INDEPENDENT_VALIDATION_LOCAL_AI_PRODUCTION_READINESS
- `LIMITATIONS` = REPLACEMENT_VERDICT = READY_AS_LOCAL_PRIMARY_WITH_CONSTRAINTS (HYBRID_ROUTE_MODE=live preserved; GEMINI_PARITY = NOT_MEASURED; derived section/multi-solid parity not yet established; SOURCE_GATE_OWNER_HANDOFF conversational wrappers v7h_p8_01..05 & Registry grammar extensions BLOCKED_OWNERSHIP); frozen_unseen_vmmu20_separate (19 items, 0 served unverified) strictly GROUND_TRUTH_UNVERIFIED / NOT_MEASURED; PHYSICAL_LOW_END = NOT_MEASURED (15.78 GiB host); INDEPENDENT_H1_VALIDATION = NOT_MEASURED; REAL_STUDENT_USABILITY = NOT_MEASURED.

## WAVE_ID = SPECIALIZED_GEOMETRY_EXTRACTION_SLM_OPTIMIZATION

- `RUN_ID` = specialized-geometry-extraction-slm-optimization
- `REPORT` = docs/evaluation/geometry/runs/specialized-geometry-extraction-slm-optimization/FINAL_MASTER_REPORT.md
- `ARTIFACT_DIRECTORY` = docs/evaluation/geometry/runs/specialized-geometry-extraction-slm-optimization/
- `START_BASE` = 463c6b0408e192a19ff1f25a1bff2a6c94e4e75f
- `CODE_COMMIT` = 0acc07ae2a7cf8ebdb88b4876668099a1abae4f4 (frozen clean 732d979e1b12547deced4356d012b860d6f7a907)
- `CLASSIFICATION` = OFFLINE_LOCAL_SLM_EMPIRICAL_BENCHMARK
- `PRODUCT_CHANGE` = YES; CACHE_VERSION = 145 (145:route-d); cache namespace HYBRID_V6_LOCAL_SLM; default HYBRID_ROUTE_MODE = live preserved (local-slm opt-in); measured_system = 32a3014c99174dbfd85e4139dd2238dc0551ac3e2b369dcedf73680d7f1ba832 (123 files, cay_lam_viec_sach = true); 4 locked Gemini surfaces unchanged; frontend 0 diff; pending C21 templates metadata refreshed (PENDING_OWNER_DECISION, paid_project_confirmed = false, test_evaluation_candidate+C21 = 132 passed); clean-tree full backend pytest 14915 passed, 7 skipped, 3 deselected, 12 xfailed, 0 failed (824.32s on 732d979e1); single-shot blind SLM_NEW_HOLDOUT_48 (32+/16-, 0 skeleton overlaps, 32/32 60-digit proofs): 19/32 (59.38%) vs /5 13/32 & Config A 13/32 (SLM rescue 6/19 vs 0/19, p=0.03125), 16/16 neg, 0 leaks, 0 continuity errors; DEV16 8/10 (p=0.03125); HOLDOUT_40 (HISTORICAL_DIAGNOSTIC) 18/28 (p=0.007812); warm CPU 6T p50/p95 3204.27/5392.59 ms (-52.1% p50 vs /5; 8T 2993.00/4452.59 ms; holdout 3837.81/5116.95 ms; cache hit 39.64 ms); 0 regressions across 11 suites; 14/14 fault checks & 24/24 grounding probes PASS; 10/10 targeted SLM pytest PASS
- `MODEL_REQUEST_COUNT` = 0
- `VERIFICATION` = run.json; SLM_BOTTLENECK_ROOT_CAUSE.md; SLM_GOLD_INTERVENTION_RESULTS.json; SLM_COMPACT_EXTRACTION_DESIGN.md; SLM_EXTRACTION_ABLATION.json; SLM_GROUNDING_RELIABILITY.json; SLM_LATENCY_OPTIMIZATION.json; SLM_NEW_HOLDOUT_MANIFEST.json; SLM_NEW_HOLDOUT_EVALUATION.json; SLM_REGRESSION_REPORT.md; SLM_REGRESSION_RESULTS.json; SLM_FINE_TUNING_DECISION.md; SLM_REPLACEMENT_DECISION.md; pending_template_refresh.json; FINAL_MASTER_REPORT.md
- `CORRECTS` = NONE
- `CORRECTED_BY` = NONE
- `LIMITATIONS` = REPLACEMENT_VERDICT = PARTIAL_GAIN_KEEP_HYBRID_EXPERIMENTAL (blind single-shot 19/32 = 59.38% < 0.65/0.85, 6T warm p95 5392.59 ms > 5000 ms, lacks derived section & multi-solid parity; FINE_TUNING_DECISION = Hybrid Case C + Case B disjoint QLoRA next); frozen_unseen_vmmu20_separate (19 items, 0 served unverified) strictly GROUND_TRUTH_UNVERIFIED / NOT_MEASURED; PHYSICAL_LOW_END = NOT_MEASURED (15.78 GiB host); INDEPENDENT_H1_VALIDATION = NOT_MEASURED; REAL_STUDENT_USABILITY = NOT_MEASURED.

## WAVE_ID = SLM_LOCAL_GEOMETRY_UNDERSTANDING

- `RUN_ID` = slm-local-geometry-understanding
- `REPORT` = docs/evaluation/geometry/runs/slm-local-geometry-understanding/FINAL_MASTER_REPORT.md
- `ARTIFACT_DIRECTORY` = docs/evaluation/geometry/runs/slm-local-geometry-understanding/
- `START_BASE` = 69526ca6c2dc20124f49b3b707b394164d183f84
- `CODE_COMMIT` = a182b54600752e57f3be408aad6a673bd9a0d41f (frozen clean 96791162faa46df330beee9aef2f17f82e03c868)
- `CLASSIFICATION` = OFFLINE_LOCAL_SLM_EMPIRICAL_BENCHMARK
- `PRODUCT_CHANGE` = YES; CACHE_VERSION = 145 (145:route-d); default HYBRID_ROUTE_MODE = live preserved (local-slm opt-in); measured_system = 771fe868279c814f9a913ab5120b8dba35c086b6f8e523112c95b4b837e2f542 (122 files, cay_lam_viec_sach = true); 4 locked Gemini surfaces unchanged; frontend 0 diff; pending C21 templates metadata refreshed (PENDING_OWNER_DECISION, paid_project_confirmed = false); clean-tree full backend pytest 14902 passed, 7 skipped, 3 deselected, 12 xfailed, 0 failed (826.81s on fb07eac0c)
- `MODEL_REQUEST_COUNT` = 0
- `VERIFICATION` = run.json; SLM_MODEL_MANIFEST.json; preregistered_replacement_criteria.json; independent_slm_holdout_manifest.json; dev_calibration_16.json; SLM_BASELINE_COMPARISON.json; SLM_EXTRACTION_EVALUATION.json; SLM_RESOURCE_BENCHMARK.json; pending_template_refresh.json; SLM_ARCHITECTURE.md; SLM_RUNTIME_IMPLEMENTATION.md; SLM_FAILURE_ANALYSIS.md; SLM_REPLACEMENT_DECISION.md; FINAL_MASTER_REPORT.md
- `CORRECTS` = NONE
- `CORRECTED_BY` = NONE
- `LIMITATIONS` = REPLACEMENT_VERDICT = PARTIAL_GAIN_KEEP_HYBRID_EXPERIMENTAL (zero-shot sub-1B holdout 10/28 = 35.71% < 0.85/0.65, CPU warm p95 8025.00–8480.07 ms & holdout p95 11693.69 ms, lacks derived section & multi-solid parity); frozen_unseen_vmmu20_separate (19 items, served_unverified_count = 0) strictly GROUND_TRUTH_UNVERIFIED / NOT_MEASURED; PHYSICAL_LOW_END = NOT_MEASURED (15.78 GiB host); INDEPENDENT_H1_VALIDATION = NOT_MEASURED; REAL_STUDENT_USABILITY = NOT_MEASURED.

## WAVE_ID = STUDENT_READY_GEOMETRY_SIMULATION_INPUT_RELIABILITY

- `RUN_ID` = student-ready-geometry-simulation-input-reliability
- `REPORT` = docs/evaluation/geometry/runs/student-ready-geometry-simulation-input-reliability/FINAL_MASTER_REPORT.md
- `ARTIFACT_DIRECTORY` = docs/evaluation/geometry/runs/student-ready-geometry-simulation-input-reliability/
- `START_BASE` = ce280140bf89ad72e8724993f75f98edcce01e55
- `CODE_COMMIT` = 851aa1b2d420045b8eecaa00d3371d7eaea79b2d, ac0ea63dd462c92a8736b607764d1df552d29329 (frozen clean 4c463d154885e99ad9bf07e3898d11c619eb63c4)
- `CLASSIFICATION` = OFFLINE_DETERMINISTIC_REPLAY
- `PRODUCT_CHANGE` = YES; CACHE_VERSION = 145 (145:route-d); measured_system = 8a88dbfe9ddc35e38639c7c81e8c7741b1ea1dd1cd848bc9e7dc6bf16885b0c6 (120 files, cay_lam_viec_sach = true); FRONTEND_INTEGRATION = BLOCKED_OWNERSHIP (Gate C = BLOCKED_OWNERSHIP, 0 diff frontend/)
- `MODEL_REQUEST_COUNT` = 0
- `VERIFICATION` = run.json; STUDENT_READY_EVALUATION.json; browser_e2e_4viewports.json; historical-regression-delta.json; pending_template_refresh.json; INPUT_RELIABILITY_IMPLEMENTATION.md; STUDENT_FRONTEND_INTEGRATION.md; GEOMETRY_CAPABILITY_REPORT.md; FINAL_MASTER_REPORT.md
- `CORRECTS` = NONE
- `CORRECTED_BY` = NONE

## WAVE_ID = REAL_WORLD_GEOMETRY_INPUT_VERIFIED_SIMULATION

- `RUN_ID` = real-world-geometry-input-verified-simulation
- `REPORT` = docs/evaluation/geometry/runs/real-world-geometry-input-verified-simulation/FINAL_MASTER_REPORT.md
- `ARTIFACT_DIRECTORY` = docs/evaluation/geometry/runs/real-world-geometry-input-verified-simulation/
- `START_BASE` = ce280140bf89ad72e8724993f75f98edcce01e55
- `CODE_COMMIT` = 6de23b196b711674b2610c8436ef617195947fa7, 0dcc3840a5e7ff88989911d76a14e3b17e1a4821, b806e359fcceb268c065013d5cf7fb2ff278f1c1 (frozen clean 003104fd5a116f38f05fe200d013b7e9ba93a05a)
- `CLASSIFICATION` = OFFLINE_DEVELOPMENT_AND_EXTERNAL_IMAGE_EVIDENCE
- `PRODUCT_CHANGE` = YES; CACHE_VERSION = 144 (144:route-d); measured_system = e1c6428ed558a722442e0f32b362fb41d053795a81cf92a4c267d48e2bbd7a04 (120 files, cay_lam_viec_sach = true); local-ocr-worker/4, layout-aware-ocr-reconcile/3, local-ocr-route/2, ocr-confirmation-provenance/1, verified-input-provenance/1; glyph_topology 12/12, rendered_positive 4/4, adv_neg 3/3 (0 false auto-accepts); real27 CER 0.0944 -> 0.0533 (blocking spans 81 -> 44, critical_facts 175/188 -> 182/188), 13/27 span-confirmed served (0 wrong, 48/6098 chars, +5 whole-draft fallback separate), cold/warm E2E p50 2494.01 -> 281.99 ms; ext15 CER 0.0333 -> 0.0319, 1 auto + 8/12 span-confirmed + 2/6 selection bands (0 wrong); untouched new_external_12 confirmed 1 (cos²=1/2 == 45°) & nic8 frozen r446 (√3/3); REAL27_TEXT 18/27 (r513 MISSING_DIMENSION UNPROVED_DUE_TO_CAPABILITY_GAP; 9 refusals Gold TypedFactNext/2 isolated, PLANNER_GAP=0, SCENE3D_GAP=0; r258/r498/r559 Mode A adjudicated); NC-* NL & Gold 21/21, RM 61/62 + 10/10, A4 6/6, r1 13/13 + 6/6, Scene3D continuity 0, Mode A 0 leak; backend pytest 14866 passed / 0 failed (806.08s), frontend test:wave 142 files / 2062 passed + tsc + vite build OK (0 diff)
- `MODEL_REQUEST_COUNT` = 0
- `VERIFICATION` = run.json; REAL_WORLD_INPUT_BASELINE.md; IMPLEMENTATION_REPORT.md; SCENE3D_AND_FRONTEND_HANDOFF.md; FINAL_MASTER_REPORT.md; REAL_WORLD_END_TO_END_EVALUATION.json; pending_template_refresh.json
- `CORRECTS` = NONE
- `CORRECTED_BY` = NONE
- `LIMITATIONS` = INDEPENDENT_H1_VALIDATION = NOT_MEASURED (0 sealed H-1 rows opened); INDEPENDENT_GENERALIZATION = NOT_MEASURED (W2/W3 untouched); REAL_STUDENT_USABILITY = NOT_MEASURED; PHYSICAL_LOW_END = NOT_MEASURED; K-1/S-2/R-1 = PENDING_OWNER_DECISION (paid_project_confirmed: false); FE-2/3/4/6 = BLOCKED_OWNERSHIP (axo-geometry-library); PUBLICATION_HEAD = BLOCKED_PENDING_OWNER_REVIEW.

## WAVE_ID = UNIFIED_GEOMETRY_UNDERSTANDING_OCR_AUTONOMOUS_PLANNING

- `RUN_ID` = unified-geometry-understanding-ocr-autonomous-planning
- `REPORT` = docs/evaluation/geometry/runs/unified-geometry-understanding-ocr-autonomous-planning/FINAL_MASTER_REPORT.md
- `ARTIFACT_DIRECTORY` = docs/evaluation/geometry/runs/unified-geometry-understanding-ocr-autonomous-planning/
- `START_BASE` = 5c1713997540de91d2b6c10fcdbd0d8724aced1c
- `CODE_COMMIT` = 65a393212b68710ba1712f2aff431191127b78aa, fff0e63bde0e5be9f6897a1909750b8995fdd310 (frozen dbf61030357c477dc80c90adb3efc1a7342e4f1f)
- `CLASSIFICATION` = OFFLINE_DEVELOPMENT_EVIDENCE
- `PRODUCT_CHANGE` = YES; CACHE_VERSION = 143 (143:route-d); measured_system = 9aa3eaa3b5bddab90d3d45f437a8e08ad7517db674755cef3fc88fd9be25e3bf (120 files); NC NL 4/21 -> 21/21, NC Gold 21/21, auto neg 11/11, A4 & depth 6/6, reasoning_matrix 61/62 pos + 10/10 neg (MG9 fail-closed IR_MEMORY_BUDGET_EXCEEDED), r1_probe 13/13 + 6/6, dev37 30/37, comp112 66/112, probes39 23/39, real27_text 18/27 (0 wrong served), OCR layout-aware-ocr-reconcile/2 (glyph_topology 10/10, 4/4 rendered positive LOCAL_OCR_ACCEPT, 0 false auto-accepts across 3 adversarial neg / 27 real27 / 15 external16), Scene3D continuity errors = 0, Mode A no answer leak, backend pytest 14860 passed / 0 failed, frontend test:wave 142 files / 2062 tests passed + tsc + vite build OK
- `MODEL_REQUEST_COUNT` = 0
- `VERIFICATION` = run.json; UNDERSTANDING_AND_OCR_BASELINE.md; UNIFIED_IMPLEMENTATION_REPORT.md; INTEGRATION_AND_SAFETY_REPORT.md; FINAL_MASTER_REPORT.md; END_TO_END_CAPABILITY_EVALUATION.json; pending_template_refresh.json
- `CORRECTS` = NONE
- `CORRECTED_BY` = NONE
- `LIMITATIONS` = INDEPENDENT_H1_VALIDATION = NOT_MEASURED (0 sealed H-1 rows opened); REAL_STUDENT_USABILITY = NOT_MEASURED; PHYSICAL_LOW_END = NOT_MEASURED; K-1/S-2/R-1 = PENDING_OWNER_DECISION (paid_project_confirmed: false); FE-2/3/4/6 = BLOCKED_OWNERSHIP (axo-geometry-library); PUBLICATION_HEAD = BLOCKED_PENDING_OWNER_REVIEW.

## WAVE_ID = PLANNER_AUTONOMOUS_COMPOSITION_AND_SEARCH_EFFICIENCY

RUN_ID = planner-autonomous-composition-and-search-efficiency
REPORT = docs/evaluation/geometry/runs/planner-autonomous-composition-and-search-efficiency/FINAL_PLANNER_SEARCH_REPORT.md
ARTIFACT_DIRECTORY = docs/evaluation/geometry/runs/planner-autonomous-composition-and-search-efficiency/
START_BASE = 39b2f3691
CODE_COMMIT = 8d12e93c4 (autonomous distance_lines planning/kernel, sibling _pending coalescing, is_desc memo keying, cross-rule chain_quotes/reuse_through_point, precondition-first pruning, CACHE_VERSION 142); harness/pending-templates 3fa23e481; candidate freeze 009c06df1 (cay_lam_viec_sach=true, measured_system a9e6a372da73497b..., 120 files)
CLASSIFICATION = DEVELOPMENT_EVIDENCE_ON_NOVEL_COMPOSITION_AND_OFFLINE_REGRESSION; AUTONOMOUS_COMPOSITION_AND_SEARCH_EFFICIENCY; INDEPENDENT_GENERALIZATION NOT_MEASURED; PUBLICATION BLOCKED_PENDING_OWNER_REVIEW
PRODUCT_CHANGE = YES; registry.py, typed_fact_next_bridge.py, planner.py, engine.py, main.py (CACHE_VERSION 141 -> 142, cache_identity.lock.json 6233c43c395c9b49...); extraction surface hashes unchanged; measured files 120
MODEL_REQUEST_COUNT = 0
VERIFICATION = run.json; PLANNER_DISCOVERY_BASELINE.md; PLANNER_SEARCH_IMPLEMENTATION_REPORT.md; CACHE_SEMANTIC_INTEGRITY_REPORT.md; FINAL_PLANNER_SEARCH_REPORT.md; NOVEL_COMPOSITION_EVALUATION.json; pending_template_refresh.json
CORRECTS = compositional-planner-capability-expansion (`MG9` diagnosis precision: planner failure was caused by 21 precondition-rejected candidates counting toward `MAX_EFFECT_CANDIDATES=48`; with precondition-first pruning planner succeeds `33 <= 48` and Route D fails closed at `IR_MEMORY_BUDGET_EXCEEDED` `34 > 32`)
CORRECTED_BY = NONE
LIMITATIONS = development benchmark (`reasoning_matrix` 72: 61/62 pos, 10/10 neg, 0 wrong, MG9 IR_MEMORY_BUDGET_EXCEEDED; r1-probe + C3-dist 13/13 + 6/6 adversarials; 21/21 novel positive cases across 4 solid families + 11/11 negative/cycle/tamper/budget cases; NL isolation 4/4 expected local cases, E1 dual-@id angle clause stays LOCAL_PARSE_PARTIAL); FE-2/3/4/6 BLOCKED_OWNERSHIP; H-1 NOT_MEASURED, W2/W3 untouched, real student study NOT_MEASURED, C21 PENDING_OWNER_DECISION, publication HEAD blocked pending owner review.

## WAVE_ID = COMPOSITIONAL_PLANNER_CAPABILITY_EXPANSION

RUN_ID = compositional-planner-capability-expansion
REPORT = docs/evaluation/geometry/runs/compositional-planner-capability-expansion/FINAL_PLANNER_REPORT.md
ARTIFACT_DIRECTORY = docs/evaluation/geometry/runs/compositional-planner-capability-expansion/
START_BASE = c69c10fe6
CODE_COMMIT = 4f302b06a (planner/bridge/Source Gate/Kernel DAG compositional expansion, test_compositional_planner_expansion, guarded cold-start regexes), 7effb76b8 (ask_section_area solid lookahead + SIXTEEN_CLASSES R1-F01/F02 promotion and R1-F03 unsupported check); candidate freeze 7bf744ec2 (commit field 7effb76b8)
CLASSIFICATION = DEVELOPMENT_EVIDENCE_ON_AGENT_MATRIX_AND_OFFLINE_REGRESSION; COMPOSITIONAL_PLANNER_EXPANSION; INDEPENDENT_GENERALIZATION NOT_MEASURED; PUBLICATION BLOCKED_PENDING_OWNER_REVIEW
PRODUCT_CHANGE = YES; typed_fact_next_bridge.py, planner.py, registry.py, engine.py; schema/surface hashes and CACHE_VERSION 141 unchanged; measured files 120
MODEL_REQUEST_COUNT = 0
VERIFICATION = run.json; PLANNER_CAPABILITY_BASELINE.md; PLANNER_IMPLEMENTATION_REPORT.md; FINAL_PLANNER_REPORT.md; COMPOSITIONAL_GENERALIZATION_EVALUATION.json; pending_template_refresh.json
CORRECTS = NONE
CORRECTED_BY = NONE
LIMITATIONS = development benchmark (reasoning_matrix 72: 61/62 pos, 10/10 neg, 0 wrong; r1-described-point-probe + C3-dist 13/13; NL isolation 7/7; test_family_d2 SERVED; MG9 remains PLAN_TOO_LARGE at MAX_MEMORY_DECLARATIONS=32); @id in PlaneConstraintSpec remains INVALID_QUALIFIED_REF; FE-2/3/4/6 BLOCKED_OWNERSHIP; H-1 NOT_MEASURED, W2/W3 untouched, real student study NOT_MEASURED, C21 PENDING_OWNER_DECISION, publication HEAD 97 historical pending items.

## WAVE_ID = SIMULATION_FIRST_MVP_STABILIZATION

RUN_ID = simulation-first-mvp-stabilization
REPORT = docs/evaluation/geometry/runs/simulation-first-mvp-stabilization/FINAL_STABILIZATION_REPORT.md
ARTIFACT_DIRECTORY = docs/evaluation/geometry/runs/simulation-first-mvp-stabilization/
START_BASE = 9f8fc53e6
CODE_COMMIT = 4d81be4b8 (undotted primed prism topology in engine.py::hop_dong_to_po_da_khai, cache 141, pending templates metadata refresh); candidate freeze 077e3671a (commit field 4d81be4b8)
CLASSIFICATION = SIMULATION_FIRST_STABILIZATION_AND_INTERNAL_PILOT_READINESS; AUTOMATED_BROWSER_NOT_HUMAN_STUDY; INDEPENDENT_GENERALIZATION NOT_MEASURED; PUBLICATION BLOCKED_PENDING_OWNER_REVIEW
PRODUCT_CHANGE = YES; engine.py::hop_dong_to_po_da_khai aligned with registry._tach_lang_tru_lien (3..6 base vertices); CACHE_VERSION 140 → 141; measured files 120
MODEL_REQUEST_COUNT = 0
VERIFICATION = run.json; FINAL_STABILIZATION_REPORT.md; MATH_TRUTH_AUDIT.md; SIMULATION_INTEGRITY_REPORT.md; FRONTEND_HANDOFF_STATUS.md; STUDENT_PILOT_E2E.json; REGRESSION_SUMMARY.json; pending_template_refresh.json
CORRECTS = dimension-aware-verified-construction: prose-summary transcription errors on lines 34, 205, 214, 215 of AXO_DIMENSION_AWARE_VERIFIED_CONSTRUCTION_REPORT.md (vmmu_r537, vmmu_r460, vmmu_r463); product JSON receipts and Kernel math verified 100% accurate against source VMMU images (0 Kernel/Parser errors). Historical artifacts unchanged in byte
CORRECTED_BY = NONE
LIMITATIONS = agent-curated/exposed VMMU items; offline synthetic multi-problem OCR sheet; FE-2/3/4/6 remain BLOCKED_OWNERSHIP on separate axo-geometry-library worktree; headless Chrome SwiftShader timing (`INCONCLUSIVE_SHARED_HOST_SWIFTSHADER`, `PHYSICAL_LOW_END_NOT_MEASURED`); H-1 NOT_MEASURED, real student study NOT_MEASURED, C21 K-1/S-2/R-1 PENDING_OWNER_DECISION, FULL_RELEASE_GATE = BLOCKED_GATES_REMAIN.

## WAVE_ID = DIMENSION_AWARE_VERIFIED_CONSTRUCTION

RUN_ID = dimension-aware-verified-construction
REPORT = docs/evaluation/geometry/runs/dimension-aware-verified-construction/AXO_DIMENSION_AWARE_VERIFIED_CONSTRUCTION_REPORT.md
ARTIFACT_DIRECTORY = docs/evaluation/geometry/runs/dimension-aware-verified-construction/
START_BASE = b04bed0f8
CODE_COMMIT = 0c9d4a2f0 (dimension-aware expression algebra, determinacy taxonomy, verified trig constructions, frontend consumers, cache 140), 32bdaa1df (Stage 4A §4.4 soundness guard, oblique-prism/line_perp_line rational counterexample realizations, lazy preview import, scope/trig/registry alignment); fixtures 72d61087b; candidate freeze 3c65266ba (commit field 72d61087b)
CLASSIFICATION = DEVELOPMENT_EVIDENCE_ON_AGENT_CORPUS_AND_EXPOSED_ITEMS; AUTOMATED_BROWSER_E2E; COUNTERBALANCED_HOST_PERFORMANCE_STUDY; INDEPENDENT_GENERALIZATION NOT_MEASURED; PUBLICATION BLOCKED_PENDING_OWNER_REVIEW
PRODUCT_CHANGE = YES; local-geometry-parser/2, dimension-expression/1, mathematical-determinacy-audit/1, trig-construction-certificate/1; CACHE_VERSION 139 → 140; measured files 120
MODEL_REQUEST_COUNT = 0
VERIFICATION = run.json; full_regression_summary.json; failure_taxonomy_audit.json; mathematical_determinacy_audit.json; mathematical_expression_architecture.json; source_gate_dimension_integrity.json; proof_certificate_mutation_tests.json; real27_acceptance_before_after.json; scene3d_browser_e2e.json
CORRECTS = grounded-vietnamese-geometry-understanding and earlier: vmmu_r460 and vmmu_r463 were labeled INSUFFICIENT_CONSTRAINTS / insufficient_specification despite being uniquely determined capability gaps (now verified SERVED); compositional_semantics_goals negative expectation for a given cos line-plane premise superseded by verified trig-construction-certificate/1. Historical receipts unchanged
CORRECTED_BY = simulation-first-mvp-stabilization
LIMITATIONS = agent-written corpus; exposed REAL27 items; non-algebraic angles (70°/50° in r266) outside closed exact domain; 10/27 REAL27 images gated by OCR/region before span confirmation; FE-2/3/4/6 blocked on separate axo-geometry-library ownership; headless browser; shared host timing; no H-1, no students.

## WAVE_ID = GROUNDED_VIETNAMESE_GEOMETRY_UNDERSTANDING

RUN_ID = grounded-vietnamese-geometry-understanding
REPORT = docs/evaluation/geometry/runs/grounded-vietnamese-geometry-understanding/AXO_GROUNDED_VIETNAMESE_GEOMETRY_UNDERSTANDING_REPORT.md
ARTIFACT_DIRECTORY = docs/evaluation/geometry/runs/grounded-vietnamese-geometry-understanding/
START_BASE = 83fdc3071
CODE_COMMIT = ac276a5c9 (parser + Source Gate grounding, cache 139), ad090cead (two restated completeness expectations), d222e6d9b (learner-facing local diagnostics); candidate freeze 63def519a (commit field cbcd8af2d)
CLASSIFICATION = DEVELOPMENT_EVIDENCE_ON_AGENT_CORPUS_AND_EXPOSED_ITEMS; AUTOMATED_BROWSER_E2E; INDEPENDENT_GENERALIZATION NOT_MEASURED; PUBLICATION BLOCKED_PENDING_OWNER_REVIEW
PRODUCT_CHANGE = YES; contract versions unchanged; CACHE_VERSION 138 → 139; measured files 117
MODEL_REQUEST_COUNT = 0
VERIFICATION = run.json; full_regression_summary.json; real27_root_cause_matrix.json; source_gate_integrity.json; semantic_planner_integration.json; wrong_scene_served_audit.json; scene3d_browser_e2e.json
CORRECTS = scene3d-causal-pedagogical-integrity and earlier: REAL27 r284 attributed SOURCE_PROVENANCE_MISSING (a gate role-binding gap); DEV37 elliptical_role expectation (REFUSED) superseded for a regular pyramid. Historical receipts unchanged
CORRECTED_BY = NONE
LIMITATIONS = agent-written corpus; exposed items; a² values not representable; height from an angle not constructed; typo tolerance pending S-1; INSUFFICIENT_CONSTRAINTS label also covers understood-but-unsupported; headless browser; shared host timing; no H-1, no students.

## WAVE_ID = SCENE3D_CAUSAL_PEDAGOGICAL_INTEGRITY

RUN_ID = scene3d-causal-pedagogical-integrity
REPORT = docs/evaluation/geometry/runs/scene3d-causal-pedagogical-integrity/AXO_SCENE3D_CAUSAL_PEDAGOGICAL_INTEGRITY_REPORT.md
ARTIFACT_DIRECTORY = docs/evaluation/geometry/runs/scene3d-causal-pedagogical-integrity/
START_BASE = 9d0949b09
CODE_COMMIT = 70befe6f1 (unused auxiliaries, visual prerequisites, right angles, cache 138), fac7ead77 (trace method); samples af3e4dddd, a2874d273; fixtures d1789d71a, 1a1b6834a; candidate freeze 4ddec5666
CLASSIFICATION = DEVELOPMENT_EVIDENCE_ON_AGENT_CORPUS_AND_EXPOSED_ITEMS; INDEPENDENT_SCENE_AUDIT (serialized scene only); AUTOMATED_BROWSER_E2E; INDEPENDENT_GENERALIZATION NOT_MEASURED; PUBLICATION BLOCKED_PENDING_OWNER_REVIEW
PRODUCT_CHANGE = YES; contract versions unchanged (additive fields); CACHE_VERSION 137 → 138; measured files 117
MODEL_REQUEST_COUNT = 0
VERIFICATION = run.json; full_regression_summary.json; v9415_issue_reproduction_matrix.json; global_scene_causality_audit.json; causal_mutation_tests.json; section_geometry_regression.json
CORRECTS = axo-backend-geometry-handoff (owner, 9d5e9b408): Route D unused-auxiliary flags computed without targets (flagged the asked line); dependency-free carriers kept as visual prerequisites. proof-soundness-generalized-angle-invariance: fixtures-lineage-proof-soundness superseded; its report's "90° goals draw no angle" gap closed. Historical receipts unchanged
CORRECTED_BY = NONE
LIMITATIONS = agent-written corpus; exposed items; sections needing a diagonal auxiliary plane unexplained (2 edges); auxiliary points not drawn; advanced catalog not regenerated (library generator); headless browser; no H-1, no students.

## WAVE_ID = PROOF_SOUNDNESS_GENERALIZED_ANGLE_INVARIANCE

RUN_ID = proof-soundness-generalized-angle-invariance
REPORT = docs/evaluation/geometry/runs/proof-soundness-generalized-angle-invariance/AXO_PROOF_SOUNDNESS_GENERALIZED_ANGLE_REPORT.md
ARTIFACT_DIRECTORY = docs/evaluation/geometry/runs/proof-soundness-generalized-angle-invariance/
START_BASE = 914dd41db (owner commit 9d5e9b408 landed during the run; before side of comparisons)
CODE_COMMIT = c54db0da0 (certificate /2, bindings, generalized angles, cache 137); tests 79fae066b, 421d7a7f8, 94281be58; candidate freeze f30363597
CLASSIFICATION = DEVELOPMENT_EVIDENCE_ON_AGENT_CORPUS_AND_EXPOSED_ITEMS; AGENT_DIAGNOSTIC_ORACLE; AUTOMATED_BROWSER_E2E; INDEPENDENT_GENERALIZATION NOT_MEASURED; PUBLICATION BLOCKED_PENDING_OWNER_REVIEW
PRODUCT_CHANGE = YES; contract versions unchanged; certificate schema target-invariance-certificate/1 → /2; CACHE_VERSION 136 → 137; measured files 117
MODEL_REQUEST_COUNT = 0
VERIFICATION = run.json; full_regression_summary.json; r520_angle_witness_defect_reproduction.json; existing_rule_soundness_audit.json; proof_scene_binding_verification.json; generalized_angle_scene_checks.json
CORRECTS = target-invariant-regular-solid-semantics: its /1 certificate (vertex-first triple, no goal / vertex / value / scene binding) — universal_goal_invariance_proofs.json, goal_invariance_mutation_tests.json, target_invariance_capability_audit.json are superseded; historical receipts unchanged. Also verified-section-intersection-dihedral-local fixtures-dihedral-altitude superseded (envelope lineage from 9d5e9b408)
CORRECTED_BY = NONE
LIMITATIONS = agent-written corpus; exposed items; proof domain one pyramid and its vertices; no derived points, no parallel transport for skew lines; headless browser; no H-1, no students.

## WAVE_ID = TARGET_INVARIANT_REGULAR_SOLID_SEMANTICS

RUN_ID = target-invariant-regular-solid-semantics
REPORT = docs/evaluation/geometry/runs/target-invariant-regular-solid-semantics/AXO_TARGET_INVARIANT_REGULAR_SOLID_REPORT.md
ARTIFACT_DIRECTORY = docs/evaluation/geometry/runs/target-invariant-regular-solid-semantics/
START_BASE = 07c17fef0
CODE_COMMIT = 8f7f00a2c (GEO-BE-001 hunk), bdc34a89e (target invariance, regular tetrahedron, soundness, cache 136); candidate freeze ade820bd3
CLASSIFICATION = DEVELOPMENT_EVIDENCE_ON_AGENT_CORPUS_AND_EXPOSED_ITEMS; AGENT_DIAGNOSTIC_ORACLE; AUTOMATED_BROWSER_E2E; INDEPENDENT_GENERALIZATION NOT_MEASURED; PUBLICATION BLOCKED_PENDING_OWNER_REVIEW
PRODUCT_CHANGE = YES; contract versions unchanged; CACHE_VERSION 135 → 136; measured files 116 → 117
MODEL_REQUEST_COUNT = 0
VERIFICATION = run.json; full_regression_summary.json; universal_goal_invariance_proofs.json; r520_mathematical_verification.json; r559_mathematical_verification.json; goal_invariance_mutation_tests.json; scale_certificate_soundness_audit.json
CORRECTS = certified-scale-cache-safety: its similarity certificate could certify an unexplored sign branch (≥ 2 anchors) and claimed more than engine-domain uniqueness; historical receipts unchanged
CORRECTED_BY = NONE
LIMITATIONS = agent-written corpus; exposed items; proof rules limited to plane angles; headless browser; no H-1, no students.

## WAVE_ID = CERTIFIED_SCALE_CACHE_SAFETY

RUN_ID = certified-scale-cache-safety
REPORT = docs/evaluation/geometry/runs/certified-scale-cache-safety/AXO_CERTIFIED_SCALE_CACHE_SAFETY_REPORT.md
ARTIFACT_DIRECTORY = docs/evaluation/geometry/runs/certified-scale-cache-safety/
START_BASE = 30884a2e8
CODE_COMMIT = 78bdc4c43 (cache 135), fb0639a01 (decimal values), 902a3171c (certified similarity scale); candidate freeze 901c02702; GEO-BE-001 5a229507b (axo-geometry-library worktree)
CLASSIFICATION = DEVELOPMENT_EVIDENCE_ON_AGENT_CORPUS_AND_EXPOSED_ITEMS; AGENT_DIAGNOSTIC_ORACLE; AUTOMATED_BROWSER_E2E; INDEPENDENT_GENERALIZATION NOT_MEASURED; PUBLICATION BLOCKED_PENDING_OWNER_REVIEW
PRODUCT_CHANGE = YES; contract versions unchanged; CACHE_VERSION 134 → 135; measured files 116
MODEL_REQUEST_COUNT = 0
VERIFICATION = run.json; full_regression_summary.json; semantic_cache_audit.json; stale_cache_adversarial_tests.json; scale_normalization_certificate.json; shape_freedom_counterexamples.json; real27_normalization_acceptance.json; scene3d_browser_e2e.json
CORRECTS = compositional-semantics-simulation-goals: its "no CACHE_VERSION bump" reasoning (insufficient for a stricter guard) and its E2E distance-row FAIL (instrument gap); historical receipts unchanged
CORRECTED_BY = NONE
LIMITATIONS = agent-written corpus; exposed real items; headless browser; scale certificate covers similarity only (no shape-invariance proof); no H-1, no students.

## WAVE_ID = COMPOSITIONAL_SEMANTICS_SIMULATION_GOALS

RUN_ID = compositional-semantics-simulation-goals
REPORT = docs/evaluation/geometry/runs/compositional-semantics-simulation-goals/AXO_COMPOSITIONAL_SEMANTICS_SIMULATION_GOALS_REPORT.md
ARTIFACT_DIRECTORY = docs/evaluation/geometry/runs/compositional-semantics-simulation-goals/
START_BASE = 1a9ee8b0c
CODE_COMMIT = 13f1b482c (compositional clauses, clause order, trigonometric goals, diagnostics), 379d33969 (angle construction bound to verified points); candidate freeze 54268761e
CLASSIFICATION = DEVELOPMENT_EVIDENCE_ON_AGENT_CORPUS_AND_EXPOSED_ITEMS; SYNTHETIC_COMPOSITES_OF_REAL_EXPOSED_CROPS; AGENT_DIAGNOSTIC_ORACLE; AUTOMATED_BROWSER_E2E; NEW_INDEPENDENT_EVALUATION BLOCKED_DATA; INDEPENDENT_H1_NOT_MEASURED; PUBLICATION BLOCKED_PENDING_OWNER_REVIEW
PRODUCT_CHANGE = YES (parser sub-clause coverage and clause order; Source Gate closed grammar for named-plane definitions and trigonometric values of an angle; optional route_d.source_goal_completion; angle-construction binding); contract versions and CACHE_VERSION 134 unchanged; measured files 116
MODEL_REQUEST_COUNT = 0
VERIFICATION = run.json; full_regression_summary.json; semantic_development_before_after.json; cos_tan_visualization_verification.json; scene3d_mathematical_invariants.json; scene3d_browser_e2e.json; final_candidate_image_segmentation_revalidation.json
CORRECTS = semantic-failure-safe-image-segmentation: its segmentation receipt was measured before 7315cf3b0 (re-measured here on the final candidate, same figures); its DEV37 expectations for cos/tan and goal-first are superseded by this task's product decision (historical receipts unchanged)
CORRECTED_BY = NONE
LIMITATIONS = agent-written development corpus; exposed real items; synthetic page layouts; headless host browser; one E2E row fails on an undefined distance-goal timing criterion of the instrument; no H-1, no students, no camera photos.

## WAVE_ID = SEMANTIC_FAILURE_SAFE_IMAGE_SEGMENTATION

RUN_ID = semantic-failure-safe-image-segmentation
REPORT = docs/evaluation/geometry/runs/semantic-failure-safe-image-segmentation/AXO_SEMANTIC_FAILURE_SAFE_IMAGE_SEGMENTATION_REPORT.md
ARTIFACT_DIRECTORY = docs/evaluation/geometry/runs/semantic-failure-safe-image-segmentation/
START_BASE = dcbedcb0d
CODE_COMMIT = cc449ae4b (diagnostics, parser repairs, option-group image segmentation), 7315cf3b0 (one figure per band); candidate freeze 18a7ba008
CLASSIFICATION = DEVELOPMENT_EVIDENCE_ON_AGENT_CORPUS_AND_EXPOSED_ITEMS; SYNTHETIC_COMPOSITES_OF_REAL_EXPOSED_CROPS; AGENT_DIAGNOSTIC_ORACLE; AUTOMATED_BROWSER_E2E; NEW_INDEPENDENT_EVALUATION BLOCKED_DATA; INDEPENDENT_H1_NOT_MEASURED; PUBLICATION BLOCKED_PENDING_OWNER_REVIEW
PRODUCT_CHANGE = YES (route_d.local_diagnostics on refusals, four parser repairs, prepare-path multi-problem segmentation); Source Gate, contracts and CACHE_VERSION 134 unchanged; measured files 115 → 116
MODEL_REQUEST_COUNT = 0
VERIFICATION = run.json; full_regression_summary.json; semantic_root_cause_matrix.json; end_to_end_failure_attribution.json; multi_problem_segmentation_before_after.json; image_selection_browser_e2e.json; text_vs_payload_negative_evaluation.json; scene3d_correctness_regression.json
CORRECTS = NONE (W2/W3 historical results unchanged; their payload-vs-text limitation is addressed by a new method for new measurements only)
CORRECTED_BY = NONE
LIMITATIONS = agent-written development corpus; exposed real items; synthetic page layouts; 5-gram containment against agent transcriptions; headless host browser; segmentation evaluation measured at cc449ae4b (7315cf3b0 rechecked by E2E and association); no H-1, no students, no camera photos.

## WAVE_ID = INDEPENDENT_GEOMETRY_PLANE_CONSTRAINTS

RUN_ID = independent-geometry-plane-constraints
REPORT = docs/evaluation/geometry/runs/independent-geometry-plane-constraints/AXO_INDEPENDENT_GEOMETRY_PLANE_CONSTRAINTS_REPORT.md
ARTIFACT_DIRECTORY = docs/evaluation/geometry/runs/independent-geometry-plane-constraints/
START_BASE = 4222f021b
CODE_COMMIT = 697b097ac (constraint-defined plane rules, Source Gate grammar, coincident-plane code); preregistration 60ce483cc; candidate freeze 8852c4070
CLASSIFICATION = DEVELOPMENT_EVIDENCE_ON_AGENT_PROBES; PREREGISTERED_LOCKED_INTERNAL_AI_CURATED_HOLDOUT_FRESH_TO_LOCAL_PARSER; AGENT_DIAGNOSTIC_ORACLE; AUTOMATED_BROWSER_E2E; NEW_EXTERNAL_EVALUATION BLOCKED_DATA; INDEPENDENT_H1_NOT_MEASURED; PUBLICATION BLOCKED_PENDING_OWNER_REVIEW
PRODUCT_CHANGE = YES (local parser rules 7c-0b / 6c base / 6d-0, Source Gate closed grammar for named planes by points, CONTAINED_INFINITE_INTERSECTION for coincident planes); contracts and CACHE_VERSION 134 unchanged
MODEL_REQUEST_COUNT = 0
VERIFICATION = run.json; full_regression_summary.json; evaluation_preregistration.json; unseen_evaluation_results.json; plane_constraint_grammar_tests.json; geometry_mutation_verification.json; image_region_detection_evaluation.json; scene3d_browser_e2e.json
CORRECTS = NONE (verified-section-intersection-dihedral-local receipts unchanged; its open issue "coincident planes refused as PARALLEL_PLANES" is resolved here)
CORRECTED_BY = NONE
LIMITATIONS = locked sets are AI-curated internal holdouts reused (not new, not human); 2 locked texts read after execution; agent probes; synthetic composites for multi-problem pages; headless host browser; no H-1, no students, no low-end hardware.

## WAVE_ID = VERIFIED_SECTION_INTERSECTION_DIHEDRAL_LOCAL

RUN_ID = verified-section-intersection-dihedral-local
REPORT = docs/evaluation/geometry/runs/verified-section-intersection-dihedral-local/AXO_VERIFIED_SECTION_INTERSECTION_DIHEDRAL_LOCAL_REPORT.md
ARTIFACT_DIRECTORY = docs/evaluation/geometry/runs/verified-section-intersection-dihedral-local/
START_BASE = ffc62f6fe
CODE_COMMIT = 420851be6 (acute angle constructions), 6aad1f6b8 (local sections, intersection lines, altitudes, CACHE_VERSION 134), a74aa3325 (new hybrid-preview fixture bundle), ea4b2a197 (scope-census fix); candidate freeze f0fa7e359 (89aed139e superseded after regression attempt 1)
CLASSIFICATION = DEVELOPMENT_EVIDENCE_ON_EXPOSED_AND_SYNTHETIC_ITEMS; AGENT_VERIFIED_DIAGNOSTIC_INVARIANTS; AUTOMATED_BROWSER_E2E; UNSEEN_EVALUATION_NOT_MEASURED; INDEPENDENT_H1_NOT_MEASURED; PUBLICATION BLOCKED_PENDING_OWNER_REVIEW
PRODUCT_CHANGE = YES (signed-cos angle certificate + angle_domain, local parser rules for sections and intersection lines, TypedFactNext /2 goal construct_intersection_line, altitude-construction/1); planner/26, registry/33, engine/24 unchanged; CACHE_VERSION 133 → 134
MODEL_REQUEST_COUNT = 0
VERIFICATION = run.json; full_regression_summary.json; dihedral_angle_semantic_audit.json; polyhedron_section_correctness.json; plane_intersection_correctness.json; altitude_face_perpendicular_verification.json; scene3d_mathematical_invariants.json; scene3d_section_intersection_browser_e2e.json
CORRECTS = semantic-to-scene3d-verified-simulation (angle constructions between planes could draw the obtuse supplement; its invariant checks compared cos² only)
CORRECTED_BY = NONE
LIMITATIONS = synthetic probes and exposed transcriptions; agent-written invariant oracle; no section/intersection item in the real corpus; headless host browser; no unseen data, no students, no H-1, no low-end hardware.

## WAVE_ID = SEMANTIC_TO_SCENE3D_VERIFIED_SIMULATION

RUN_ID = semantic-to-scene3d-verified-simulation
REPORT = docs/evaluation/geometry/runs/semantic-to-scene3d-verified-simulation/AXO_SEMANTIC_TO_SCENE3D_VERIFIED_SIMULATION_REPORT.md
ARTIFACT_DIRECTORY = docs/evaluation/geometry/runs/semantic-to-scene3d-verified-simulation/
START_BASE = 8a5a54e37
CODE_COMMIT = 5958df73d (angle constructions, CACHE_VERSION 133), 6e3989ba5 (parser rules), 70e393fd8 (step-button touch target); candidate freeze 15e98444b
CLASSIFICATION = DEVELOPMENT_EVIDENCE_ON_EXPOSED_AND_SYNTHETIC_ITEMS; AGENT_VERIFIED_DIAGNOSTIC_INVARIANTS; AUTOMATED_BROWSER_E2E; UNSEEN_EVALUATION_NOT_MEASURED; INDEPENDENT_H1_NOT_MEASURED; PUBLICATION_HEAD BLOCKED_PENDING_OWNER_REVIEW
PRODUCT_CHANGE = YES (angle-construction/1 on angle quantities, right-angle annotation fix, three local-parser rules, step-button touch target); planner/26, registry/33, engine/24 unchanged; CACHE_VERSION 132 → 133
MODEL_REQUEST_COUNT = 0
VERIFICATION = run.json; full_regression_summary.json; semantic_to_scene_gap_matrix.json; scene3d_mathematical_invariants.json; construction_dependency_graph_tests.json; scene3d_interaction_browser_e2e.json; text_to_simulation_acceptance.json; image_to_simulation_acceptance.json
CORRECTS = NONE (local-semantic receipts unchanged)
CORRECTED_BY = NONE
LIMITATIONS = synthetic probes and exposed transcriptions; agent-written invariant oracle; scripted confirmation; headless host browser; no unseen data, no students, no H-1, no low-end hardware.

## WAVE_ID = LOCAL_SEMANTIC_SOURCE_GATE_RELIABILITY

RUN_ID = local-semantic-source-gate-reliability
REPORT = docs/evaluation/geometry/runs/local-semantic-source-gate-reliability/AXO_LOCAL_SEMANTIC_SOURCE_GATE_RELIABILITY_REPORT.md
ARTIFACT_DIRECTORY = docs/evaluation/geometry/runs/local-semantic-source-gate-reliability/
START_BASE = c5bb73f5144ebed1808ba5654588737ab5ecca0a
CODE_COMMIT = 262ff46d5, d6b38b172, 81bcb5d0f, 1c9c26489 (product 1c9c26489); candidate freeze be3467457 (manifest commit dcad65e5e)
CLASSIFICATION = DEVELOPMENT_EVIDENCE_ON_EXPOSED_ITEMS; FRESH_EXTERNAL_DIAGNOSTIC_N2; INDEPENDENT_H1_NOT_MEASURED; PUBLICATION_HEAD BLOCKED_PENDING_OWNER_REVIEW
PRODUCT_CHANGE = YES (local parser rules, two Source Gate boundaries, OCR off the event loop, span extend/restore, degree label); contracts and CACHE_VERSION unchanged
MODEL_REQUEST_COUNT = 0
VERIFICATION = run.json; full_regression_summary.json; semantic17_case_diagnostics.json; text_to_geometry_before_after.json; image_to_scene3d_before_after.json; sqlite_concurrency_before_after.json; fresh_external_preregistration.json; fresh_external_evaluation.json; browser_span_angle_check.json
CORRECTS = CONTROLLED_VISION_REAL_IMAGE_VALIDATION candidate label (`a78b1e087` stores the manifest whose `commit` is `835786746`; same product) — candidate_commit_reconciliation.json; previous Source Gate attribution of 5 cases — semantic17_case_diagnostics.json
CORRECTED_BY = NONE
LIMITATIONS = agent transcriptions; all 23 polyhedron items exposed; fresh sample has only 2 in-scope items; FIXTURE prepare in the browser span check; no Vision, students, H-1, PostgreSQL or low-end hardware.

## WAVE_ID = CONTROLLED_VISION_REAL_IMAGE_VALIDATION

RUN_ID = controlled-vision-real-image-validation
REPORT = docs/evaluation/geometry/runs/controlled-vision-real-image-validation/AXO_CONTROLLED_VISION_REAL_IMAGE_VALIDATION_REPORT.md
ARTIFACT_DIRECTORY = docs/evaluation/geometry/runs/controlled-vision-real-image-validation/
START_BASE = 44807b13bffe608153bc58e453a3bc9c37703485
CODE_COMMIT = c53be83db (reread neighbour-bleed fix); candidate freeze a78b1e087
CLASSIFICATION = OFFLINE_IN_SCOPE_IMAGE_EVALUATION_WITH_LIMITS; LIVE_VISION_NOT_MEASURED; ARCHITECTURE_DECISION_PENDING_LIVE_EVIDENCE; PUBLICATION_HEAD BLOCKED_PENDING_OWNER_REVIEW
PRODUCT_CHANGE = YES (ocr_reconcile reread trimming only; no geometry, parser, Source Gate or contract change)
MODEL_REQUEST_COUNT = 0
VERIFICATION = run.json; full_regression_summary.json; publication_pending_classification.json; new_in_scope_image_manifest.json; transcription_solver_diagnostic.json; local_ocr_baseline.json; critical_mathematical_fact_evaluation.json; real_image_to_scene3d_results.json; concurrent_upload_reliability.json; browser_in_scope_audit.json
CORRECTS = NONE (prior run receipts unchanged; pending owner-approval templates re-bound to the new measured system, PENDING kept)
CORRECTED_BY = LOCAL_SEMANTIC_SOURCE_GATE_RELIABILITY (candidate SHA label; Source Gate attribution of 5 cases)
LIMITATIONS = 25 rendered crops from one dataset, agent references, Tesseract-keyword selection bias; scripted confirmation only; no Vision, students, H-1, low-end hardware or PostgreSQL.

## WAVE_ID = REAL_IMAGE_OCR_VISION_COMPARATIVE_ACCEPTANCE

RUN_ID = real-image-ocr-vision-comparative-acceptance
REPORT = docs/evaluation/geometry/runs/real-image-ocr-vision-comparative-acceptance/AXO_REAL_IMAGE_OCR_VISION_COMPARATIVE_ACCEPTANCE_REPORT.md
ARTIFACT_DIRECTORY = docs/evaluation/geometry/runs/real-image-ocr-vision-comparative-acceptance/
START_BASE = 6bb22fa3bb183ad28cdf1395c99e5eb375fac97c
CODE_COMMIT = 2969e9e76; 7b1700214
CLASSIFICATION = OFFLINE_IMAGE_INPUT_EVALUATION_WITH_LIMITS; DECISION_PENDING_LIVE_EVIDENCE; current regression and candidate state are in this run's receipts, never inherited
PRODUCT_CHANGE = YES (worker lifecycle, worded dimension comparison, Unicode spans, confirmation invalidation, asynchronous session guard, reviewed label; no geometry expansion)
MODEL_REQUEST_COUNT = 0
VERIFICATION = baseline_integrity.json; prior_metric_reconciliation.json; full_regression_summary.json; full_regression_backend_final.json; new_image_corpus_manifest.json; local_ocr_evaluation.json; real_image_to_scene3d_acceptance.json; frontend_browser_e2e.json; resource_measurement_correction.json; sealed-candidate re-measurements cold_warm_latency_benchmark_final.json, ocr_worker_resource_profile_final.json, cold_process_benchmark_final.json, api_acceptance_*_final.json; run.json
CORRECTS = image-first-ocr-verified-geometry report CER0.0110 (recomputed0.1135 on five polyhedral cases,0.1040 on all12); misleading independent_holdout labels after exposure; unsupported full-regression and zero-corruption claims; active-RAM interpretation. Original29 artifacts unchanged.
CORRECTED_BY = NONE
LIMITATIONS = 8 relevant images (2 development/6 frozen external), unverified agent references; new-corpus0 served; live Vision NOT_AUTHORIZED; real students/H1/physical-low-end NOT_MEASURED. Precursor concurrent5/20 HTTP500 retained, precise cause UNKNOWN; controlled SQLite mechanism fixed; bounded follow-up10/10 and sealed-candidate20/20 (0 captured server exceptions) do not prove production-load reliability. Whole-HEAD publication gate remains BLOCKED by97 pending entries unchanged from baseline.
## Correction — `step-editor-main-integration-audit` raw traceback log removal

CORRECTS: `docs/evaluation/geometry/runs/step-editor-main-integration-audit/logs/phase-b-migration-safety.log` (`blob=3c31f2f74f7ba2e5f4a62e31a55ab2084eb32362`, `5,074` bytes, `sha256=94990008cde3ec4c92b01a43487865a3af6406cc995a4c7223284f34b773dcfd`).
REMOVED_FROM_HEAD_AT: pre-merge publication hygiene cleanup on `release/axo-main-integration-rc` per `AGENTS.md §4` (raw Python traceback line in tip tree). Structured non-secret audit evidence remains intact in `docs/evaluation/geometry/runs/step-editor-main-integration-audit/results/phase-b-database-safety-audit.json`.

## Correction — `axo-attachment-scroll` local screenshots

CORRECTS: `docs/evaluation/geometry/runs/axo-attachment-scroll/images/after-drag-end.png` and `images/mobile-swipe.png`.
CORRECTED_BY: `docs/evaluation/geometry/runs/axo-attachment-refinement/report.md`.
During V9.4.7, rerunning the older local browser scripts overwrote those two untracked screenshots. Their earlier bytes are `NOT_RECOVERABLE` from the current working tree; the current files are later captures and must not be treated as the original V9.4.6 images. Other evidence has not been reclassified by this correction.

**Git state / recovery update, 2026-11-07:** see [CURRENT_STATE — repository closure](CURRENT_STATE.md#repository-closure--2026-11-07).
Retired branch names now have local `refs/archive/repository-closure/` references and a verified private self-contained bundle.
Existing evidence and historical reports below are unchanged; no research result is reinterpreted by this Git-state update.

## WAVE_ID = IMAGE_FIRST_OCR_VERIFIED_GEOMETRY

REPORT = docs/evaluation/geometry/runs/image-first-ocr-verified-geometry/ALGOSIM_IMAGE_FIRST_OCR_VERIFIED_GEOMETRY_REPORT.md
ARTIFACT_DIRECTORY = docs/evaluation/geometry/runs/image-first-ocr-verified-geometry/
START_BASE = 10d4899fdfd539de62217124e1ce5fb3fe54c3ce (tip of feat/local-first-geometry-understanding; product d20d7fdcdd6c5759f74ff737f331c2e548923eba)
CODE_COMMIT = bdc07a8557277d9780bee8689567990854ad4521 (measured_system tree hash 6851b71826793fffbb922e0b7706e1c2a32bb2203d615c8eb0414e82b0d2c947 across 115 measured entries; CACHE_VERSION 132 unchanged; registry.py geometry-functions/33 and engine.py geometry-function-engine/24 untouched)
CLASSIFICATION = OFFLINE_IMAGE_FIRST_OCR_SPAN_VERIFICATION_STUDENT_CONFIRMATION_AND_VERIFIED_IMAGE_TO_3D (Gate_A_Baseline_and_Root_Cause_Integrity = PASS; Gate_B_Region_and_Layout_Aware_OCR = PASS; Gate_C_Dual_OCR_Reconciliation_and_Fidelity = PASS; Gate_D_Handwritten_OCR_Honest_Boundary = PASS_WITH_HONEST_LIMITS; Gate_E_Student_Confirmation_and_Cache_Safety = PASS; Gate_F_Real_Image_to_Scene3D_Acceptance = PASS; Gate_G_Unseen_External_Image_Evaluation = PASS_WITH_HONEST_LIMITS; Gate_H_Resource_Performance_and_Candidate_Freeze = PASS_HOST_MEASURED; LOCAL_OCR_PRODUCTION_STATUS = LOCAL_OCR_SPAN_VERIFIED_WITH_STUDENT_CONFIRMATION; HANDWRITING_REQUIRES_VISION_OR_CONFIRMATION; LIVE_VISION_SUCCESS_RATE = NOT_MEASURED; PHYSICAL_LOW_END_NOT_MEASURED; INDEPENDENT_H1_VALIDATION = NOT_MEASURED; branch feat/local-first-geometry-understanding, not merged to main, not pushed)
PRODUCT_CHANGE = YES (backend: local_ocr_worker.py, local_ocr.py, ocr_lexicon.py, ocr_reconcile.py, local_ocr_route.py, region_detector.py, unified_input.py, local_geometry_parser.py; frontend: PhotoProblemPanel.tsx, ProblemInput.tsx, photo-problem-flow.ts, client.ts, global.css)
MODEL_REQUEST_COUNT = 0
VERIFICATION = ALGOSIM_IMAGE_FIRST_OCR_VERIFIED_GEOMETRY_REPORT.md; run.json; baseline_candidate_integrity.json; external16_image_diagnostics.json; ocr_failure_root_causes.json; region_aware_ocr_receipt.json; math_layout_recognition_receipt.json; dual_ocr_reconciliation_receipt.json; fidelity_false_rejection_analysis.json; printed_ocr_before_after.json; handwritten_ocr_diagnostic.json; diagram_dependency_audit.json; vision_fallback_offline_receipt.json; vision_live_readiness.json; student_confirmation_flow_receipt.json; user_correction_cache_invalidation.json; real_image_to_scene3d_acceptance.json; new_external_image_evaluation.json; ocr_resource_performance.json; frontend_browser_e2e.json; full_regression_summary.json; tools/evaluate_image_first_ocr.py; tools/generate_all_receipts.py; tools/new_external_catalog.py; tools/e2e_browser_image_first.mjs; backend/tests/test_image_first_local_ocr.py (18/18 passed); frontend/src/components/photo-span-review.test.tsx (4/4 passed); Playwright headless Chromium E2E (6/6 passed at 100% & 110% zoom, 0 console/page errors); replay_demo_cases.py (5/5 + 1/1 PASS); audit_demo_crash_surface.py (6/6 PASS); audit_docs_information_architecture.py PASS; check_publication_safety.py PASS; freeze_evaluation_candidate.py --verify MATCH
CORRECTS = NONE
CORRECTED_BY = real-image-ocr-vision-comparative-acceptance (prior_metric_reconciliation.json; original report and receipts preserved)

## WAVE_ID = FORMAL_CORRECTNESS_REAL_WORLD_ACCEPTANCE

REPORT = docs/evaluation/geometry/runs/formal-correctness-real-world-acceptance/ALGOSIM_FORMAL_CORRECTNESS_REAL_WORLD_ACCEPTANCE_REPORT.md
ARTIFACT_DIRECTORY = docs/evaluation/geometry/runs/formal-correctness-real-world-acceptance/
START_BASE = f5e2e0f5511dd1497907971d1028174f3d1a1904 (tip of feat/local-first-geometry-understanding; product 7994da7a64c8dc288c4de972df2d8d1db65e0c20)
CODE_COMMIT = d20d7fdcdd6c5759f74ff737f331c2e548923eba (measured_system tree hash fb4f4992da8764930954a44f24e121ddca6cf1f3a270039773f6dbbf8b1b5c05 across 110 measured entries; CACHE_VERSION 132 unchanged)
CLASSIFICATION = OFFLINE_FORMAL_CORRECTNESS_HARDENING_HYBRID_GAP_CLOSURE_AND_REAL_WORLD_ACCEPTANCE (Gate_A_Formal_Mathematical_Safety = PASS; Gate_B_Source_Grounded_Semantic_Coverage = PASS; Gate_C_Reusable_Geometry_Coverage = PASS; Gate_D_Image_to_Geometry_Reliability = PASS_OFFLINE; Gate_E_Scene3D_and_Browser_Acceptance = PASS_HOST_BROWSER; Gate_F_Independent_Evaluation = NOT_MEASURED; Gate_G_Performance_Integrity = PASS_RECONCILED_HOST_MEASURED; Gate_H_Candidate_Freeze = PASS; ORACLE_TEXT_DOWNSTREAM_REPLAY; RECORDED_REPLAY_VERIFIED; MOCK_ROUTING_VERIFIED; LIVE_VISION_NOT_MEASURED; PHYSICAL_LOW_END_NOT_MEASURED; INDEPENDENT_H1_VALIDATION = NOT_MEASURED; branch feat/local-first-geometry-understanding, not merged to main, not pushed)
PRODUCT_CHANGE = YES (backend: height_invariance_certification.py, output_policy.py, typed_fact_next.py, typed_fact_next_bridge.py, planner.py, registry.py, engine.py, adapter4_route.py, local_geometry_parser.py; frontend: hybrid-preview-adapter.ts, scene3d-model.ts, Scene3DExplorer.tsx)
MODEL_REQUEST_COUNT = 0
VERIFICATION = ALGOSIM_FORMAL_CORRECTNESS_REAL_WORLD_ACCEPTANCE_REPORT.md; run.json; baseline_candidate_integrity.json; height_invariance_formal_proof_audit.json; height_invariance_certificate_verification.json; height_invariance_adversarial_tests.json; source_gate_semantic_closure.json; output_policy_exact_rounding.json; typed_facts_bridge_closure.json; affine_ratio_capability_receipt.json; section_area_ratio_capability_receipt.json; inverse_lateral_angle_capability_receipt.json; planner_composition_verification.json; independent_mathematical_oracle.json; external17_before_after.json; image_pipeline_reliability.json; vision_live_readiness.json; scene3d_browser_acceptance.json; scene3d_browser_e2e_raw.json; independent_h1_readiness.json; performance_reconciliation.json; full_regression_summary.json; tools/evaluate_formal_correctness_acceptance.py; tools/e2e_browser_acceptance.mjs; backend/tests/geometry/test_height_invariance_formal_certification.py (31/31 passed); backend/tests/geometry/test_semantic_and_output_policy_closure.py (27/27 passed); backend/tests/geometry/test_reusable_ratio_and_inverse_angle_geometry.py (18/18 passed); frontend/src/components/adapter4-consumer.test.tsx (14/14 passed); Full regression (14,229 pytest passed, 9 skipped, 4 deselected, 15 xfailed, 0 failed; 2,011/2,011 vitest passed across 138 files; 22/22 + image Chrome E2E at 100% & 110% zoom; 5/5 demo replay; 6/6 crash surface; docs IA PASS; publication safety PASS; candidate freeze MATCH)
CORRECTS = docs/evaluation/geometry/runs/real-world-end-to-end-reliability/ALGOSIM_REAL_WORLD_END_TO_END_RELIABILITY_REPORT.md (reconciles the report vs JSON latency discrepancy in low_end_performance_receipt.json as two host measurement passes under different CPU load states, replaces 5-sample height-invariance probing with formal Q[t] polynomial identity proof height-invariance-certificate/2 across PO-1..PO-8, and closes the 6 in-scope polyhedral External17 gaps ext04, ext05, ext06, ext07, ext11, ext12 from 6/17 to 12/17 solved)
CORRECTED_BY = NONE

## WAVE_ID = REAL_WORLD_END_TO_END_RELIABILITY

REPORT = docs/evaluation/geometry/runs/real-world-end-to-end-reliability/ALGOSIM_REAL_WORLD_END_TO_END_RELIABILITY_REPORT.md
ARTIFACT_DIRECTORY = docs/evaluation/geometry/runs/real-world-end-to-end-reliability/
START_BASE = 8d0fde3378c9b087bdbbc4c66e1a40aad3b532cc (tip of feat/local-first-geometry-understanding; product c61a3589782bde35b69e8376d8ebf136314e47f3)
CODE_COMMIT = 7994da7a64c8dc288c4de972df2d8d1db65e0c20 (measured_system tree hash 3754cbd18f58ddfb913fb61efd3dd078b0767770cff935a975cc8c258a1859fa across 108 measured entries; CACHE_VERSION 132 unchanged)
CLASSIFICATION = OFFLINE_REAL_WORLD_END_TO_END_RELIABILITY_AND_HYBRID_GAP_CLOSURE (Gate_A_Root_Cause_Integrity = PASS; Gate_B_Hybrid_Correctness = PASS; Gate_C_Image_to_Geometry = PASS_OFFLINE; Gate_D_Scene3D_UX = PASS_HOST_BROWSER; Gate_E_External_Coverage = PASS_DIAGNOSTIC_CORPUS; Gate_F_Performance = PASS_HOST_AND_CONSTRAINED_MEASURED; Gate_G_Independent_Evaluation = NOT_MEASURED; Gate_H_Release_Candidate = PASS; ORACLE_TEXT_DOWNSTREAM_REPLAY; RECORDED_REPLAY_VERIFIED; MOCK_ROUTING_VERIFIED; LIVE_VISION_NOT_MEASURED; PHYSICAL_LOW_END_NOT_MEASURED; INDEPENDENT_H1_VALIDATION = NOT_MEASURED; branch feat/local-first-geometry-understanding, not merged to main, not pushed)
PRODUCT_CHANGE = YES (backend: engine.py, adapter4_route.py, local_geometry_parser.py; frontend: hybrid-preview-adapter.ts, SimulationWorkspace.tsx, photo-problem-flow.ts, ProblemInput.tsx, global.css)
MODEL_REQUEST_COUNT = 0
VERIFICATION = ALGOSIM_REAL_WORLD_END_TO_END_RELIABILITY_REPORT.md; run.json; baseline_verification_receipt.json; external17_case_diagnostics.json; live_ai_disabled_root_cause_analysis.json; parser_semantic_gap_closure.json; typed_facts_bridge_gap_closure.json; planner_kernel_capability_closure.json; mathematical_oracle_verification.json; image_ingestion_end_to_end_receipt.json; ocr_fidelity_safety_receipt.json; vision_fallback_offline_receipt.json; vision_live_readiness.json; scene3d_browser_acceptance.json; scene3d_browser_e2e_raw.json; external17_before_after_comparison.json; independent_h1_readiness.json; low_end_performance_receipt.json; full_regression_summary.json; tools/evaluate_real_world_reliability.py; tools/e2e_browser_acceptance.mjs; backend/tests/geometry/test_real_world_end_to_end_reliability.py (15/15 passed); frontend/src/components/illustrative-scene-label.test.tsx (7/7 passed); frontend/src/components/analyze-error-message.test.ts (3/3 passed); Full regression (14,153 pytest passed, 0 failed, 15 xfailed; 2,010 vitest passed; 12/12 + image Chrome E2E + 9/9 Axo branding; 5/5 demo replay; 6/6 crash surface; docs IA PASS; publication safety PASS; candidate freeze MATCH)
CORRECTS = docs/evaluation/geometry/runs/unified-angle-geometry-verified-image-to-3d/ALGOSIM_UNIFIED_GEOMETRY_IMAGE_TO_3D_REPORT.md (ext_prt_02#1 and ext_prt_03#1 MISSING_DIMENSION were false refusals: the asked quantities are height-invariant)
CORRECTED_BY = docs/evaluation/geometry/runs/formal-correctness-real-world-acceptance/ALGOSIM_FORMAL_CORRECTNESS_REAL_WORLD_ACCEPTANCE_REPORT.md (reconciles the report vs JSON latency discrepancy in low_end_performance_receipt.json, upgrades height-invariance certification to formal Q[t] polynomial algebra height-invariance-certificate/2 across PO-1..PO-8, and closes ext04, ext05, ext06, ext07, ext11, ext12 from 6/17 to 12/17 solved)

## WAVE_ID = UNIFIED_ANGLE_GEOMETRY_VERIFIED_IMAGE_TO_3D

REPORT = docs/evaluation/geometry/runs/unified-angle-geometry-verified-image-to-3d/ALGOSIM_UNIFIED_GEOMETRY_IMAGE_TO_3D_REPORT.md
ARTIFACT_DIRECTORY = docs/evaluation/geometry/runs/unified-angle-geometry-verified-image-to-3d/
START_BASE = 8eb1cfab7cc515e8b1aca1564fc3913b2775e0a2 (tip of feat/local-first-geometry-understanding)
CODE_COMMIT = c61a3589782bde35b69e8376d8ebf136314e47f3 (measured_system tree hash 69bb83ba51b834f68c106bc4d3948dc02ca35af05eca0d8f50c0e0e4cf047cb4 across 108 measured entries; CACHE_VERSION 132 unchanged)
CLASSIFICATION = OFFLINE_UNIFIED_ANGLE_BASE_GEOMETRY_EXPANSION_AND_VERIFIED_IMAGE_TO_3D (Gate_A_Baseline_Preservation = PASS; Gate_B_Angle_Premise_Capability = PASS; Gate_C_Base_Geometry_Expansion = PASS; Gate_D_Image_Pipeline = PASS; Gate_E_Mathematical_and_Scene3D_Correctness = PASS; Gate_F_Resource_Efficiency = PASS_HOST_AND_CONSTRAINED_MEASURED; Gate_G_Independent_Evaluation = NOT_MEASURED; Gate_H_Candidate_Freeze = PASS; LOCAL_OCR_PRODUCTION_STATUS = LOCAL_OCR_DIAGNOSTIC_ONLY; OFFLINE_ROUTING_VERIFIED; RECORDED_REPLAY_VERIFIED; ORACLE_TEXT_DOWNSTREAM_REPLAY; LIVE_VISION_NOT_MEASURED; EXTERNAL_SOURCE_AVAILABLE; INDEPENDENT_GROUND_TRUTH_PENDING; INDEPENDENT_H1_VALIDATION = NOT_MEASURED; branch feat/local-first-geometry-understanding, not merged to main, not pushed)
PRODUCT_CHANGE = YES (backend: typed_fact_next.py, typed_fact_next_bridge.py, planner.py, registry.py, engine.py, local_geometry_parser.py, adaptive_input_router.py)
MODEL_REQUEST_COUNT = 0
VERIFICATION = ALGOSIM_UNIFIED_GEOMETRY_IMAGE_TO_3D_REPORT.md; run.json; baseline_integrity_receipt.json; angle_premise_capability_receipt.json; dihedral_angle_correctness_receipt.json; base_geometry_family1_receipt.json; base_geometry_family2_receipt.json; planner_composition_verification.json; exact_kernel_independent_oracle.json; scene3d_geometry_parity_receipt.json; external_image_pipeline_receipt.json; ocr_fidelity_regression_receipt.json; adaptive_vision_fallback_receipt.json; independent_corpus_readiness.json; generalization_evaluation_receipt.json; low_end_performance_impact.json; full_regression_summary.json; schema-census-extension.json; tools/evaluate_unified_geometry_image_to_3d.py; backend/tests/geometry/test_angle_premise_and_dihedral_geometry.py (18/18 passed); backend/tests/geometry/test_reusable_base_geometry_families.py (7/7 passed); backend/tests/geometry/test_verified_image_to_3d_pipeline.py (3/3 passed); Full regression (14,138 pytest passed, 2,000 vitest passed, 9/9 + 5/5 Chrome E2E, 5/5 demo replay, 6/6 crash surface)
CORRECTS = NONE
CORRECTED_BY = docs/evaluation/geometry/runs/real-world-end-to-end-reliability/ALGOSIM_REAL_WORLD_END_TO_END_RELIABILITY_REPORT.md (the 2/17 MISSING_DIMENSION outcomes on ext_prt_02#1 and ext_prt_03#1 were false refusals — height-invariant goals now served 6 and a√2/2 with a labelled illustrative scene)

## WAVE_ID = REAL_WORLD_PRINTED_HANDWRITING_ACQUISITION

REPORT = docs/evaluation/geometry/runs/real-world-printed-handwriting-acquisition/ALGOSIM_REAL_WORLD_PRINTED_HANDWRITING_REPORT.md
ARTIFACT_DIRECTORY = docs/evaluation/geometry/runs/real-world-printed-handwriting-acquisition/
START_BASE = f865c22ee7f0bc8aae91d1ce64a87637deff2896 (tip of feat/local-first-geometry-understanding)
CODE_COMMIT = 094193d2d02f9438189c1101aa1ff47ae1f9dbb9 (measured_system tree hash 896ebf5898fa664b8315741c4b0d330f4d48c041056806778fe83c3b51cbf826 across 108 measured entries; CACHE_VERSION 132 unchanged)
CLASSIFICATION = OFFLINE_EXTERNAL_PRINTED_HANDWRITTEN_OCR_AND_EVIDENCE_RECONCILIATION (Gate_A_Source_Acquisition = PASS; Gate_B_Evidence_Integrity = PASS; Gate_C_Printed_OCR = PASS; Gate_D_Handwritten_OCR = PASS_WITH_HONEST_LIMITS; Gate_E_Mathematical_Correctness = PASS; Gate_F_Independent_H1 = NOT_MEASURED; Gate_G_Low_Resource = PASS_HOST_MEASURED; Gate_H_Candidate_Freeze = PASS; LOCAL_OCR_PRODUCTION_STATUS = LOCAL_OCR_DIAGNOSTIC_ONLY; OFFLINE_FALLBACK_VERIFIED; EXTERNAL_SOURCE_AVAILABLE; INDEPENDENT_GROUND_TRUTH_PENDING; INDEPENDENT_H1_VALIDATION = NOT_MEASURED; LIVE_VISION_EVALUATION = NOT_MEASURED; branch feat/local-first-geometry-understanding, not merged to main, not pushed)
PRODUCT_CHANGE = YES (backend: region_detector.py, local_geometry_parser.py, registry.py, adaptive_input_router.py)
MODEL_REQUEST_COUNT = 0
VERIFICATION = ALGOSIM_REAL_WORLD_PRINTED_HANDWRITING_REPORT.md; run.json; external_image_source_inventory.json; external_image_corpus_manifest.json; image_license_and_provenance_audit.json; printed_ocr_evaluation_receipt.json; handwritten_ocr_evaluation_receipt.json; dual_ocr_fidelity_receipt.json; region_detection_external_receipt.json; image_to_geometry_end_to_end_receipt.json; evidence_namespace_reconciliation.json; strict_contract_reconciliation.json; hybrid_gap_prioritization_revised.json; performance_impact_receipt.json; tools/corpus_catalog.py; tools/ocr_scoring_helpers.py; tools/evaluate_real_world_printed_handwriting.py; backend/tests/geometry/test_real_world_printed_handwriting.py (23/23 passed)
CORRECTS = docs/evaluation/geometry/runs/independent-h1-real-world-acceptance/ALGOSIM_INDEPENDENT_ACCEPTANCE_REPORT.md
CORRECTED_BY = NONE

## WAVE_ID = INDEPENDENT_H1_REAL_WORLD_ACCEPTANCE

REPORT = docs/evaluation/geometry/runs/independent-h1-real-world-acceptance/ALGOSIM_INDEPENDENT_ACCEPTANCE_REPORT.md
ARTIFACT_DIRECTORY = docs/evaluation/geometry/runs/independent-h1-real-world-acceptance/
START_BASE = 137cfdb147db9b5a6997a5fd6b3e1fa9e7d7b418 (tip of feat/local-first-geometry-understanding)
CODE_COMMIT = 87497d79a6537681b91c3f06fffea86a7e593a02 (measured_system tree hash ba0261c14a22b205b476d9951e3aa32fea63ef78c74ee1d413d4ac5ad093f759 across 108 measured entries; CACHE_VERSION 132 unchanged)
CLASSIFICATION = OFFLINE_INDEPENDENT_H1_VISION_OCR_AND_LOW_END_ACCEPTANCE_AUDIT (Gate_A_Independent_H1_Geometry = PENDING_EXTERNAL_CORPUS; Gate_B_Real_World_Image_and_OCR = REAL_WORLD_IMAGE_NOT_MEASURED; Gate_C_Adaptive_AI_Routing = OFFLINE_ROUTING_VERIFIED; Gate_D_Low_End_Performance = RESOURCE_CONSTRAINED_SIMULATION_ONLY; LOCAL_OCR_PRODUCTION_STATUS = LOCAL_OCR_DIAGNOSTIC_ONLY; INDEPENDENT_H1_VALIDATION = NOT_MEASURED; LIVE_VISION_EVALUATION = NOT_MEASURED; REAL_WORLD_CORPUS_NOT_AVAILABLE; branch feat/local-first-geometry-understanding, not merged to main, not pushed)
PRODUCT_CHANGE = YES (backend: local_geometry_parser.py, adaptive_input_router.py; harness: score_independent_holdout_equivalence.py)
MODEL_REQUEST_COUNT = 0
VERIFICATION = ALGOSIM_INDEPENDENT_ACCEPTANCE_REPORT.md; run.json; h1_corpus_provenance_receipt.json; h1_contamination_audit_receipt.json; h1_geometry_evaluation_receipt.json; real_world_image_corpus_manifest.json; region_detection_real_world_receipt.json; ocr_fidelity_real_world_receipt.json; adaptive_routing_acceptance_receipt.json; low_end_hardware_performance_receipt.json; hybrid_capability_prioritization.json; tools/run_independent_acceptance_evaluation.py; backend/tests/geometry/test_independent_h1_real_world_acceptance.py (6/6 passed)
CORRECTS = docs/evaluation/geometry/runs/correctness-ocr-performance-optimization/ALGOSIM_CORRECTNESS_OCR_PERFORMANCE_REPORT.md
CORRECTED_BY = docs/evaluation/geometry/runs/real-world-printed-handwriting-acquisition/ALGOSIM_REAL_WORLD_PRINTED_HANDWRITING_REPORT.md (acquires 38 real external printed/handwritten/diagram images replacing REAL_WORLD_CORPUS_NOT_AVAILABLE with EXTERNAL_SOURCE_AVAILABLE + INDEPENDENT_GROUND_TRUTH_PENDING, reconciles Dev72 56 supported + 10 negative [incl. N3 tampered-quote probe] + 6 open strict XFAILs = 66/72 vs prior 63/72 prose, maps DEV72-G2..G7 vs CURRICULUM-FAMILY-1..5 namespaces, proves C26's 7 construct_plane_section cases have 0 Scene3D errors, and fixes external photo Bugs R1 & R2 in region_detector.py)

## WAVE_ID = CORRECTNESS_OCR_PERFORMANCE_OPTIMIZATION

REPORT = docs/evaluation/geometry/runs/correctness-ocr-performance-optimization/ALGOSIM_CORRECTNESS_OCR_PERFORMANCE_REPORT.md
ARTIFACT_DIRECTORY = docs/evaluation/geometry/runs/correctness-ocr-performance-optimization/
START_BASE = 452d65c7f9adcd23f2659b3fd7746dc0d940737d (tip of feat/local-first-geometry-understanding)
CODE_COMMIT = f96db02eb11ac80ed48c755155313710edcba588 (measured_system tree hash f9620b276ea9704e4cc5001d318c9c9d92534bf4eb3cea027ce1deb66fc48ff8 across 108 measured entries; CACHE_VERSION 132 unchanged)
CLASSIFICATION = OFFLINE_CORRECTNESS_HARDENING_LOCAL_OCR_AND_LOW_END_PERFORMANCE (GATE_A_MATHEMATICAL_AND_PARSER_INTEGRITY = PASS; GATE_B_REGION_DETECTION_OCR_AND_VISION_FALLBACK = PASS; GATE_C_LOW_END_PERFORMANCE_AND_MEMORY = PASS; GATE_D_RUST_FEASIBILITY = NO_RUST_NEEDED; LOCAL_OCR_PRODUCTION_STATUS = LOCAL_OCR_DIAGNOSTIC_ONLY; INDEPENDENT_H1_VALIDATION = NOT_MEASURED; LIVE_VISION_EVALUATION = NOT_MEASURED; REAL_WORLD_CORPUS_NOT_AVAILABLE; branch feat/local-first-geometry-understanding, not merged to main, not pushed)
PRODUCT_CHANGE = YES (backend: local_geometry_parser.py, adaptive_input_router.py)
MODEL_REQUEST_COUNT = 0
VERIFICATION = ALGOSIM_CORRECTNESS_OCR_PERFORMANCE_REPORT.md; run.json; mathematical_oracle_audit_receipt.json; local_parser_integrity_receipt.json; image_region_detection_receipt.json; local_ocr_pretrained_comparison_receipt.json; adaptive_vision_fallback_receipt.json; low_end_performance_receipt.json; rust_feasibility_receipt.json; tools/run_correctness_ocr_performance_audit.py; backend/tests/geometry/test_correctness_ocr_performance.py (19/19 passed)
CORRECTS = docs/evaluation/geometry/runs/local-first-geometry-understanding/ALGOSIM_LOCAL_FIRST_GEOMETRY_UNDERSTANDING_REPORT.md
CORRECTED_BY = docs/evaluation/geometry/runs/independent-h1-real-world-acceptance/ALGOSIM_INDEPENDENT_ACCEPTANCE_REPORT.md (fixes Case D missing-data refusal route labeling from LOCAL_DETERMINISTIC_HYBRID to LOCAL_AMBIGUOUS_CLARIFICATION in adaptive_input_router.py, replaces ground-truth-assisted Case A reconciliation with zero-ground-truth reconcile_dual_ocr_texts + named intersect_line_plane/intersect_line_line parser support for s05_dau_tieng_viet clean while strictly refusing s05_dau_tieng_viet_degraded, and separates uncached vs LRU-cached parse latency on the 12-core development host vs the 2-4 core low-end target profile)

## WAVE_ID = LOCAL_FIRST_GEOMETRY_UNDERSTANDING

REPORT = docs/evaluation/geometry/runs/local-first-geometry-understanding/ALGOSIM_LOCAL_FIRST_GEOMETRY_UNDERSTANDING_REPORT.md
ARTIFACT_DIRECTORY = docs/evaluation/geometry/runs/local-first-geometry-understanding/
START_BASE = 4baf4a304cf930b7a38756e2b4b5428f1f89cf2c (tip of feat/release-stabilization-validation-readiness)
CODE_COMMIT = 63539c2f0eeb574a8fb9c195a43480c05936dfe0 (measured_system tree hash 0493da33470c43ec40939bf21c608f2a425ac7721579ca309e51483231b4777d across 108 measured entries; CACHE_VERSION 132 unchanged)
CLASSIFICATION = OFFLINE_LOCAL_FIRST_GEOMETRY_UNDERSTANDING_AND_ADAPTIVE_ROUTING (PHASE_0_PREFLIGHT_VERIFIED = YES; LOCAL_GEOMETRY_PARSER_IMPLEMENTED_AND_VERIFIED = YES; ADAPTIVE_INPUT_ROUTER_IMPLEMENTED_AND_VERIFIED = YES; TEXT_ZERO_AI_PATH_VERIFIED = YES; IMAGE_SINGLE_AI_CALL_PATH_VERIFIED = YES; LOCAL_OCR_PRODUCTION_STATUS = LOCAL_OCR_DIAGNOSTIC_ONLY; HYBRID_CAPABILITY_NEXT_PHASE_PLAN = READY; INDEPENDENT_H1_VALIDATION = NOT_MEASURED; LIVE_VISION_EVALUATION = NOT_MEASURED; REAL_WORLD_CORPUS_NOT_AVAILABLE; branch feat/local-first-geometry-understanding, not merged to main, not pushed)
PRODUCT_CHANGE = YES (backend: local_geometry_parser.py, adaptive_input_router.py, hybrid_offline.py, main.py, unified_input.py, engine.py)
MODEL_REQUEST_COUNT = 0
VERIFICATION = ALGOSIM_LOCAL_FIRST_GEOMETRY_UNDERSTANDING_REPORT.md; run.json; phase0_reconciliation_verification_receipt.json; local_parser_benchmark_receipt.json; comparative_routes_t0_t1_i0_i1_i2_receipt.json; tools/evaluate_local_first_understanding.py; backend/tests/geometry/test_local_geometry_parser.py; backend/tests/geometry/test_adaptive_input_router.py; Full T3 (14,060 pytest passed, 2,000 vitest passed, 5/5 demo replay, 6/6 crash surface)
CORRECTS = docs/evaluation/geometry/runs/release-stabilization-validation-readiness/ALGOSIM_RELEASE_STABILIZATION_REPORT.md
CORRECTED_BY = docs/evaluation/geometry/runs/correctness-ocr-performance-optimization/ALGOSIM_CORRECTNESS_OCR_PERFORMANCE_REPORT.md (reconciles all 66 answers != expected_answers entries in local_parser_benchmark_receipt.json as geometry_oracle.py squared-rational x^2 vs canonical radical formatting with 147/147 1-to-1 goal-bound exact match, verifies dual N3/HB43 tampered-quote vs clean-text behavior, resolves S2-E-E01_oxyz verbatim text from s2-student-language-pilot-corpus.json, and closes the s02_phay_can_phan_so local parser false positive)

## WAVE_ID = RELEASE_STABILIZATION_VALIDATION_READINESS

REPORT = docs/evaluation/geometry/runs/release-stabilization-validation-readiness/ALGOSIM_RELEASE_STABILIZATION_REPORT.md
ARTIFACT_DIRECTORY = docs/evaluation/geometry/runs/release-stabilization-validation-readiness/
START_BASE = 32f14b8fc4231b6a57ada34966c019e99ff148c0 (tip of integration/parallel-ingestion-reasoning)
CODE_COMMIT = b8a9e57b4fb13b2ecdba188fbea6f2a76d57caba (measured_system tree hash c09b67d538d7d450dc03d8ccaacbb00676241aa4f342d8dbca07bedae974be01 across 106 measured entries; CACHE_VERSION 132 unchanged)
CLASSIFICATION = OFFLINE_RELEASE_STABILIZATION_AND_VALIDATION_READINESS (CANDIDATE_READY_FOR_MAIN_REVIEW; EVIDENCE_RECONCILED_AND_VERIFIED; MATHEMATICAL_CORRECTNESS_HARDENED; IMAGE_INGESTION_CORRECTNESS_VERIFIED; H1_INFRASTRUCTURE_READY; INDEPENDENT_H1_VALIDATION = NOT_MEASURED; LOCAL_OCR_DIAGNOSTIC_ONLY; REAL_WORLD_CORPUS_NOT_AVAILABLE; LIVE_VISION_EVALUATION = NOT_MEASURED; branch feat/release-stabilization-validation-readiness, not merged to main, not pushed)
PRODUCT_CHANGE = YES (backend: engine.py, region_detector.py, unified_input.py; harness: score_independent_holdout_equivalence.py)
MODEL_REQUEST_COUNT = 0
VERIFICATION = ALGOSIM_RELEASE_STABILIZATION_REPORT.md; run.json; evidence_reconciliation_receipt.json; correctness_hardening_receipt.json; h1_readiness_receipt.json; real_world_vision_readiness_receipt.json; real_world_vision_corpus_template.json; architecture_gap_decisions_receipt.json; tools/reconcile_and_verify_readiness.py; Full T3 (14,041 pytest passed, 2,000 vitest passed, 5/5 demo replay, 6/6 crash surface)
CORRECTS = docs/evaluation/geometry/runs/independent-geometry-and-vision-evaluation/INDEPENDENT_GEOMETRY_AND_VISION_EVALUATION_REPORT.md
CORRECTED_BY = docs/evaluation/geometry/runs/local-first-geometry-understanding/ALGOSIM_LOCAL_FIRST_GEOMETRY_UNDERSTANDING_REPORT.md (reconciles Dev72 summary keys in_scope_supported_positive_total=56 vs in_scope_positive_total=62, disambiguates DEV72-G2..G7 vs W11-G2..G7 namespace, verifies benchmark_12_fixtures_reverification.total_fixtures=12, and generalizes engine.py sign enumeration to trilateration apices without explicit altitude facts)

## WAVE_ID = INDEPENDENT_GEOMETRY_AND_VISION_EVALUATION

REPORT = docs/evaluation/geometry/runs/independent-geometry-and-vision-evaluation/INDEPENDENT_GEOMETRY_AND_VISION_EVALUATION_REPORT.md
ARTIFACT_DIRECTORY = docs/evaluation/geometry/runs/independent-geometry-and-vision-evaluation/
START_BASE = 474ba080ec2cd740d39314109f279aacfa871376 (tip of integration/parallel-ingestion-reasoning; product tree identical to 37ec2db57)
CODE_COMMIT = e6a0bb8639be44f073a0b24ff22e19bd6a05a308 (merge of eval/real-world-vision e872d025e661be6468b5362038ff2630819f90ea at 43670a97c6e319cb501b6671e6c2c825e97c61c0 + eval/independent-geometry 04ec8e4185e8fc7332180dab28522a2874a92384; candidate freeze & templates 5f2de7ee1f87100aea080b553de7c3c0eaa7a72c; 106 measured files 9dd8e882cefea630a9c2721b9d4a41c254a2e55c87ae99d80dbdd56106ced7c8)
CLASSIFICATION = OFFLINE_VISION_AND_NONINDEPENDENT_HELDOUT_GEOMETRY_EVALUATION (CANDIDATE_READY_FOR_MAIN_REVIEW; LOCAL_OCR_DIAGNOSTIC_ONLY; CURRENT_GEMINI_VISION_PREFERRED; GEOMETRY_HELDOUT_EVALUATED_NONINDEPENDENT; LIVE_VISION_EVALUATION = NOT_MEASURED; REAL_WORLD_CORPUS_NOT_AVAILABLE; INDEPENDENT_H1_VALIDATION = NOT_MEASURED; branch integration/parallel-ingestion-reasoning, not merged to main, not pushed)
PRODUCT_CHANGE = YES (backend: region_detector.py, unified_input.py, engine.py)
MODEL_REQUEST_COUNT = 0
VERIFICATION = INDEPENDENT_GEOMETRY_AND_VISION_EVALUATION_REPORT.md; run.json; workstream_a_vision_receipt.json; workstream_b_geometry_receipt.json; tools/evaluate_vision_workstream_a.py; tools/evaluate_geometry_workstream_b.py; Full T3 on detached worktree t3-common-base-d79565b5 (14,030 pytest passed, 2,000 vitest passed, 20/20 Playwright passed)
CORRECTS = NONE
CORRECTED_BY = docs/evaluation/geometry/runs/release-stabilization-validation-readiness/ALGOSIM_RELEASE_STABILIZATION_REPORT.md (reconciles 40-char commit SHAs, Dev Matrix 56/56 supported vs 56/62 all-in-scope denominator, OCR_C2/C3/C4 exact values in critical_architectural_finding prose, Workstream A Section VIII before_fix_crop_holds_all_content inequality, and stage latency percentiles)

## WAVE_ID = PARALLEL_INGESTION_REASONING_INTEGRATION

REPORT = docs/evaluation/geometry/runs/parallel-ingestion-reasoning/report.md
ARTIFACT_DIRECTORY = docs/evaluation/geometry/runs/parallel-ingestion-reasoning/
START_BASE = d79565b52ec19a7b1a75be28c09bb43cc0f6d146 (tip of feat/algosim-local-first-image-ingestion; clean detached Full T3 FULL_PRODUCT_GATE_PASS; main = origin/main bb046fa22)
CODE_COMMIT = d2d89376a (merge of feat/adaptive-local-ocr-fallback 25a098602 + feat/hybrid-reasoning-generalization 756697dc7, comment-only follow-up; measured_system 0e815f39c8d02203d73ce332faa7f167c8344ef925f6adc547bbe37bae472a7c, 106 entries; CACHE_VERSION 132 unchanged)
CLASSIFICATION = OFFLINE_PARALLEL_WORKSTREAM_INTEGRATION (branch integration/parallel-ingestion-reasoning, not merged, not pushed): A = LOCAL_OCR_DIAGNOSTIC_ONLY, B = HYBRID_REASONING_IMPROVEMENT_VERIFIED on a 72-case development corpus (not held-out), integration verdict and Full T3 in run.json; INDEPENDENT_H1_VALIDATION = NOT_MEASURED.
PRODUCT_CHANGE = YES (inherited from A and B; integration adds a comment-only edit)
MODEL_REQUEST_COUNT = 0
VERIFICATION = report.md; run.json; receipt-correction.md; tools/reconcile_receipts.py; results/receipt_reconciliation.json
CORRECTS = docs/evaluation/geometry/runs/algosim-local-first-image-ingestion/LOCAL_FIRST_IMAGE_INGESTION_REPORT.md
CORRECTED_BY = NONE

## WAVE_ID = HYBRID_REASONING_GENERALIZATION

REPORT = docs/evaluation/geometry/runs/hybrid-reasoning-generalization/HYBRID_REASONING_GENERALIZATION_REPORT.md
ARTIFACT_DIRECTORY = docs/evaluation/geometry/runs/hybrid-reasoning-generalization/
START_BASE = d79565b52ec19a7b1a75be28c09bb43cc0f6d146
CODE_COMMIT = 5e273f130 (engine.py `_tam_giac` perpendicular_lines right angle + `_dinh_tu_ba_canh_ben` trilateration; registry.py `_kiem_result_binding` foot-certificate quotes; candidate a9993e28…, re-frozen from a clean tree at dd551ffec)
CLASSIFICATION = OFFLINE_DEVELOPMENT_MATRIX (HELD_OUT_CLAIM = NONE, EVALUATOR_INDEPENDENCE = NONE): 72 cases, exact served 47 -> 56, false refusals 6 -> 0, wrong served 0 -> 0; G2/G3/G4/G6/G7 open as strict xfails; historical delta layers for NLU D08, v3-matrix dev02 and LOCKED-split h16 (not used for authoring; no LOCKED claim).
PRODUCT_CHANGE = YES (backend: engine.py, registry.py)
MODEL_REQUEST_COUNT = 0
VERIFICATION = HYBRID_REASONING_GENERALIZATION_REPORT.md; run.json; results/; tools/reasoning_matrix.py; backend/tests/geometry/test_hybrid_reasoning_generalization.py
CORRECTS = NONE
CORRECTED_BY = NONE

## WAVE_ID = ADAPTIVE_LOCAL_OCR_FALLBACK

REPORT = docs/evaluation/geometry/runs/adaptive-local-ocr-fallback/ADAPTIVE_LOCAL_OCR_REPORT.md
ARTIFACT_DIRECTORY = docs/evaluation/geometry/runs/adaptive-local-ocr-fallback/
START_BASE = d79565b52ec19a7b1a75be28c09bb43cc0f6d146
CODE_COMMIT = ebf712360 (region_detector.py `crop_holds_all_content` + unified_input.py retry rule; candidate 79e18b6e…)
CLASSIFICATION = OFFLINE_OCR_BENCHMARK_AND_GATE_DIAGNOSTIC (synthetic rendered images only, REAL_PHOTO_CORPUS = NOT_ESTABLISHED; calibration in-sample): Tesseract vie keeps diacritics but silently misreads math symbols, RapidOCR reads symbols but lacks Vietnamese letters; no single-engine safe gate; no OCR engine ships; mock Vision calls 23 -> 22 on 22 images; LOCAL_OCR_DIAGNOSTIC_ONLY.
PRODUCT_CHANGE = YES (backend: region_detector.py, unified_input.py)
MODEL_REQUEST_COUNT = 0
VERIFICATION = ADAPTIVE_LOCAL_OCR_REPORT.md; run.json; ocr_benchmark.json; vision_calls_before_after.json; tools/; backend/tests/test_image_crop_retry_dedup.py
CORRECTS = NONE
CORRECTED_BY = NONE

## WAVE_ID = ALGOSIM_LOCAL_FIRST_IMAGE_INGESTION

REPORT = docs/evaluation/geometry/runs/algosim-local-first-image-ingestion/LOCAL_FIRST_IMAGE_INGESTION_REPORT.md
ARTIFACT_DIRECTORY = docs/evaluation/geometry/runs/algosim-local-first-image-ingestion/
START_BASE = feat/hybrid-goal-driven-planner 6dcdd690497c1aa3043188055e1dd4a738326a73 (product 6c961c884; main = origin/main bb046fa22aceff47abe22aa783aa64fc65caee13)
CODE_COMMIT = c7b15b23a (measured_system tree hash 6290986dee3d1336a13611f0c0a452f90bfb40ab6d837c46396bcafb2cd5f81d across so_file=106 hashed entries / 105 unique files; baseline stabilization in engine.py & test_goal_driven_planner_generalization.py + local-first image ingestion, shadow compensation, deduplication, and zero-VLM user-edit preservation in region_detector.py, unified_input.py, document_reader.py, ProblemInput.tsx + E2E journey tests; CACHE_VERSION 132 unchanged)
CLASSIFICATION = OFFLINE_LOCAL_FIRST_IMAGE_INGESTION_AND_E2E_VERIFICATION (branch feat/algosim-local-first-image-ingestion, not merged, not pushed): Section II stabilizes feat/hybrid-goal-driven-planner at 6dcdd6904 (PREVIOUS_CANDIDATE_FIXED_AND_VERIFIED, 115/115 passed); Sections III–XI verify local-first CV image preprocessing, shadow/low-light recovery, provider load reduction, and E2E Journeys A–E into Hybrid /4 Scene3D simulation (11/11 image classes PASS, class_05_shadowed recall 0.4233 -> 1.0000; 8/8 provider scenarios PASS, s6 user edit preserved with 0 VLM calls; median_preprocess_ms 1065.64 -> 656.05 ms, median_e2e_ms 2530.20 -> 1655.72 ms; LOCAL_FIRST_IMAGE_INGESTION_VERIFIED; END_TO_END_IMAGE_TO_SIMULATION_VERIFIED; PROVIDER_DEPENDENCY_REDUCED_AND_MEASURED; LIVE_CALLS_ZERO_BY_DIRECTIVE; INDEPENDENT_H1_VALIDATION = NOT_MEASURED).
PRODUCT_CHANGE = YES (backend: engine.py, region_detector.py, unified_input.py, document_reader.py; frontend: ProblemInput.tsx)
MODEL_REQUEST_COUNT = 0
VERIFICATION = LOCAL_FIRST_IMAGE_INGESTION_REPORT.md; run.json; before_metrics.json; after_metrics.json; tools/measure_image_ingestion.py; backend/tests/test_local_first_image_ingestion_e2e.py; frontend/src/components/photo-problem-panel.test.tsx
CORRECTS = NONE
CORRECTED_BY = docs/evaluation/geometry/runs/parallel-ingestion-reasoning/receipt-correction.md (§1.2 describes the removed `_kc2_do_dai` guard as a stricter one; 9 cells of §4.2 differ from the JSON receipts; Full T3 not run by that report)

## WAVE_ID = HYBRID_GOAL_DRIVEN_PLANNER

REPORT = docs/evaluation/geometry/runs/hybrid-goal-driven-planner/GOAL_DRIVEN_COMPOSITION_REPORT.md
ARTIFACT_DIRECTORY = docs/evaluation/geometry/runs/hybrid-goal-driven-planner/
START_BASE = feat/hybrid-production-composition fb291cba3069fa9f5fa8d28893c064b4ec523ae7 (product 93b0dfcef; main = origin/main bb046fa22aceff47abe22aa783aa64fc65caee13)
CODE_COMMIT = 6c961c884 (measured_system tree hash 2dcfff5328656264cb1df117874b8714cb2be7e5fe05e60ab233e2dc83fa1fca across so_file=106 hashed entries / 105 unique files; goal-driven planner & generalization fixes in registry.py, planner.py, engine.py + 18 diagnostic/ablation tests in test_goal_driven_planner_generalization.py; CACHE_VERSION 132 unchanged)
CLASSIFICATION = OFFLINE_GOAL_DRIVEN_PLANNER_AND_ABLATION_VERIFICATION (branch feat/hybrid-goal-driven-planner, not merged, not pushed): Phase 0 verifies feat/hybrid-production-composition at fb291cba3 (PREVIOUS_CANDIDATE_VERIFIED), reconciles exact test counts (13,993 collected, 13,989 passed, 1 skipped, 3 deselected), and proves/fixes the false refusal on in-plane projections in parse_descriptor_inputs; Phase A & B verify Level 1/2/3 planning taxonomy, competing candidate evaluation, precondition pruning, cost-0 premise & projection reuse for Normal(Q), fail-closed DEGENERATE_POINTS on 0-length measured segments, and Section IX Ablation Tests 1–5 (8/18 baseline -> 18/18 PASS; planner CPU p50=1.185 ms, kernel CPU p50=30.732 ms, warm route p50=33.848 ms; GOAL_DRIVEN_COMPOSITION_VERIFIED; INDEPENDENT_H1_VALIDATION = NOT_MEASURED).
PRODUCT_CHANGE = YES (backend only: registry.py, planner.py, engine.py)
MODEL_REQUEST_COUNT = 0
VERIFICATION = GOAL_DRIVEN_COMPOSITION_REPORT.md; run.json; results/goal_driven_planning_metrics.json; tools/measure_goal_driven_planning.py; backend/tests/geometry/test_goal_driven_planner_generalization.py
CORRECTS = NONE
CORRECTED_BY = NONE

## WAVE_ID = HYBRID_PRODUCTION_COMPOSITION

REPORT = docs/evaluation/geometry/runs/hybrid-production-composition/PRODUCTION_DYNAMIC_COMPOSITION_REPORT.md
ARTIFACT_DIRECTORY = docs/evaluation/geometry/runs/hybrid-production-composition/
START_BASE = feat/hybrid-backend-capabilities ad311e04372821c39f21f999d66316e99cc874ca (main = origin/main bb046fa22aceff47abe22aa783aa64fc65caee13)
CODE_COMMIT = 93b0dfcef (measured_system tree hash 93f69bdd2ebe7a1092acef466579f23c0626a7cd2bc6b9d24b9e840bb212d4a9 across so_file=106 hashed entries / 105 unique files; production dynamic function composition in registry.py, typed_fact_next_bridge.py, planner.py, engine.py + 11 composition/ablation tests in test_production_dynamic_composition.py; CACHE_VERSION 132 unchanged)
CLASSIFICATION = OFFLINE_PRODUCTION_DYNAMIC_COMPOSITION_AND_ABLATION (branch feat/hybrid-production-composition, not merged, not pushed): Phase 0 verifies and reconciles feat/hybrid-backend-capabilities at ad311e043 (PREVIOUS_CANDIDATE_VERIFIED); Phase 1 enables bounded depth-2 dynamic function composition (search_generated_steps != [], DISCOVERED_FUNCTION_COMPOSITION) on the production Hybrid /4 route with recursive effect-chain Source Gate & Exact Kernel verification and multi-goal intermediate reuse (Families A–D & Section VII ablation 11/11 PASS; planner CPU p50=1.782 ms, warm route p50=40.794 ms; PRODUCTION_DYNAMIC_COMPOSITION_VERIFIED; INDEPENDENT_H1_VALIDATION = NOT_MEASURED).
PRODUCT_CHANGE = YES (backend only: registry.py, typed_fact_next_bridge.py, planner.py, engine.py)
MODEL_REQUEST_COUNT = 0
VERIFICATION = PRODUCTION_DYNAMIC_COMPOSITION_REPORT.md; run.json; results/production_composition_metrics.json; tools/measure_production_composition.py; backend/tests/geometry/test_production_dynamic_composition.py
CORRECTS = NONE
CORRECTED_BY = NONE

## WAVE_ID = HYBRID_BACKEND_CAPABILITIES

REPORT = docs/evaluation/geometry/runs/hybrid-backend-capabilities/HYBRID_BACKEND_CAPABILITY_BASELINE.md
ARTIFACT_DIRECTORY = docs/evaluation/geometry/runs/hybrid-backend-capabilities/
START_BASE = main = origin/main bb046fa22aceff47abe22aa783aa64fc65caee13
CODE_COMMIT = 6e5e08c8a4ca0341b6c7c8ca57060fbaff74c7b86aa6ea3f12781005f494f8ed (measured_system tree hash across so_file=106 hashed entries / 105 unique files; planner structural collinearity/coplanarity in _phap_tuyen & _EffectResolver._tren_duong + C26 live unresolved clarification wire-shape normalization in typed_fact_next_extraction.py + 17 composition/regression tests; CACHE_VERSION 132 unchanged)
CLASSIFICATION = OFFLINE_DETERMINISTIC_CAPABILITY_AND_REPLAY_DEVELOPMENT (branch feat/hybrid-backend-capabilities, not merged, not pushed): Phase A full backend capability baseline across 8 subsystems; Phase B closes Gap 1 (structural collinearity/coplanarity in planner _phap_tuyen and _EffectResolver._tren_duong: 4/4 constrained-section families recovered with exact Fraction/Radical agreement) and Gap 2 (C26 live Gemini unresolved wire-shape normalization: 70/70 C26 replay 40/41 positive served exact, 29/29 negative refused/clarified, 0 wrong-served; S-2 CLARIFY status 3/6 -> 5/6, strict CORRECT_CLARIFICATION 0/6 -> 3/6, S-2 strict E2E 26/36 -> 29/36); gold replay K-1 16/16, S-2 35/36, R-1 18/18; PREVIOUS_CANDIDATE_VERIFIED; not H-1.
PRODUCT_CHANGE = YES (backend only: planner.py, typed_fact_next_extraction.py)
MODEL_REQUEST_COUNT = 0
VERIFICATION = HYBRID_BACKEND_CAPABILITY_BASELINE.md; run.json; results/capability_telemetry_metrics.json; tools/measure_capability_composition.py; backend/tests/geometry/test_hybrid_capability_composition.py
CORRECTS = NONE
CORRECTED_BY = NONE

## WAVE_ID = AXO_CAMERA_PHOTO_FAN_STACK_DESIGN

REPORT = docs/evaluation/geometry/runs/axo-camera-photo-fan-stack/report.md
ARTIFACT_DIRECTORY = docs/evaluation/geometry/runs/axo-camera-photo-fan-stack/
START_BASE = main = origin/main bb4d6b55
CODE_COMMIT = NONE (design specification, offline HTML prototype, frontend/backend handoff, and browser audit only)
CLASSIFICATION = DESIGN_SPECIFICATION_AND_PROTOTYPE_AUDIT: Camera-First UX with Photo Fan Stack frozen at camera-photo-fan-stack-v1 (prototype SHA-256 ef1ea35a…); 10/10 Photo Fan Stack risks, 20/20 interactive cases, and 6/6 Chrome viewports (including real 110% Chrome zoom and 390x500 short screen) PASS with 0 external requests; REAL_CAMERA_DEVICE_VERIFIED = NO; LIVE_AI_MULTI_IMAGE_VERIFIED = NO; CAMERA_IMPLEMENTATION_PENDING = YES.
PRODUCT_CHANGE = NO
MODEL_REQUEST_COUNT = 0
VERIFICATION = report.md; run.json; FRONTEND_BACKEND_HANDOFF.md; prototype/axo_camera_first_ux_prototype.html; tools/verify-camera-photo-fan-stack.mjs; results/verification-metrics-final.json
CORRECTS = NONE
CORRECTED_BY = NONE

## WAVE_ID = GEMINI_CREDENTIAL_TRANSPORT

REPORT = docs/evaluation/geometry/runs/gemini-credential-transport/report.md
ARTIFACT_DIRECTORY = docs/evaluation/geometry/runs/gemini-credential-transport/
START_BASE = feat/hybrid-backend-reliability 5d2d1c4c (main = origin/main e1a41ebe)
CODE_COMMIT = 6f184bda (Gemini key only in the x-goog-api-key header); ad78aea6 (test-only: loopback socket guard + every spawned Python child guarded); candidate b8e20c8f (103 files befb10b5…); CACHE_VERSION 132 unchanged
CLASSIFICATION = SECURITY_FIX_AND_INTEGRATION: key-in-URL proven with a fake key and removed; spawned test children shown to recover the real key from backend/.env, now blocked; incident reconciled (count UNKNOWN ≤ 8 calls / ≤ 16 HTTP attempts, spend UNKNOWN, no key exposure found); merged --no-ff into main and pushed per Owner instruction.
PRODUCT_CHANGE = YES (backend transport only)
MODEL_REQUEST_COUNT = 0
VERIFICATION = report.md; run.json
CORRECTS = docs/evaluation/geometry/runs/hybrid-backend-reliability/HYBRID_BACKEND_RELIABILITY_REPORT.md §9 (incident bound refined: ≤ 16 HTTP attempts, spend UNKNOWN, key exposure not found; original text unchanged)
CORRECTED_BY = NONE

## WAVE_ID = HYBRID_BACKEND_RELIABILITY

REPORT = docs/evaluation/geometry/runs/hybrid-backend-reliability/HYBRID_BACKEND_RELIABILITY_REPORT.md
ARTIFACT_DIRECTORY = docs/evaluation/geometry/runs/hybrid-backend-reliability/
START_BASE = main = origin/main e1a41ebe
CODE_COMMIT = 05cf4db1 (step narration names geometric values; image reads honour ALLOW_LIVE_AI=0) + cb79848f (validator-refusal payload leak); candidate 2eba49ed (103 files be2c37fd…); CACHE_VERSION 132 unchanged
CLASSIFICATION = OFFLINE_STAGING_REPLAY_DEVELOPMENT (branch feat/hybrid-backend-reliability, not merged, not pushed): HTTP replay 994 texts / 548 served / 0 contract findings; Source Gate 48 distortions 0 wrong-served; frontend audit 392/392; per-stage latency baseline; bounded concurrency 0 mismatch / 0 5xx; not H-1, no independent evaluator.
PRODUCT_CHANGE = YES (backend only)
MODEL_REQUEST_COUNT = 0 intentional; UNKNOWN (≤ 8) unauthorized vision requests from an earlier tool version (report §9)
VERIFICATION = HYBRID_BACKEND_RELIABILITY_REPORT.md; run.json; results/; tools/
CORRECTS = NONE
CORRECTED_BY = docs/evaluation/geometry/runs/gemini-credential-transport/report.md §3 (incident reconciliation)

## WAVE_ID = AXO_GIT_CLEANUP

REPORT = docs/evaluation/geometry/runs/axo-git-cleanup/report.md
ARTIFACT_DIRECTORY = docs/evaluation/geometry/runs/axo-git-cleanup/
START_BASE = main = origin/main 30e26353
CODE_COMMIT = NONE (git housekeeping + docs only)
CLASSIFICATION = CLEANUP_COMPLETED_WITH_BLOCKERS: branches 11 → 8, worktrees 7 → 4, leftover directories 13 → 11 (two fully deleted, seven reduced to Codex-sandbox-owned files the account cannot delete, four kept for unreadable ACL subtrees); every remaining file classified Git/archive/cache; two dangling cited commits pinned under refs/archive/evidence-index; private archive 10 316 files SHA-256 OK; EXTERNAL_BACKUP_PENDING.
PRODUCT_CHANGE = NO
MODEL_REQUEST_COUNT = 0
VERIFICATION = report.md
CORRECTS = docs/evaluation/geometry/runs/axo-repository-baseline/report.md §2–§3 (branch/worktree inventory superseded)
CORRECTED_BY = NONE

## WAVE_ID = AXO_REPOSITORY_BASELINE

REPORT = docs/evaluation/geometry/runs/axo-repository-baseline/report.md
ARTIFACT_DIRECTORY = docs/evaluation/geometry/runs/axo-repository-baseline/
START_BASE = main = origin/main 64847c1e → 3a8a2f31 (--no-ff merge of chore/axo-postmerge-branding-consolidation 7976cd2e, pushed non-force)
CODE_COMMIT = NONE (docs + git housekeeping only)
CLASSIFICATION = REPOSITORY_BASELINE (BASELINE_READY_WITH_RETAINED_ITEMS): seal MATCH on main, publication PASS, branding 9/9 and camera 10/10 on main's build; 4 merged branches deleted, 4 clean worktrees unregistered (2 directories left mid-delete, verified 0 unknown files); integration/axo-hybrid4-reliability and leftover directories kept (BACKUP_REQUIRED: single physical disk).
PRODUCT_CHANGE = NO
MODEL_REQUEST_COUNT = 0
VERIFICATION = report.md
CORRECTS = docs/evaluation/geometry/runs/axo-postmerge-consolidation/report.md §K item 7 (branch now merged and pushed)
CORRECTED_BY = NONE

## WAVE_ID = AXO_POSTMERGE_CONSOLIDATION

REPORT = docs/evaluation/geometry/runs/axo-postmerge-consolidation/report.md
ARTIFACT_DIRECTORY = docs/evaluation/geometry/runs/axo-postmerge-consolidation/
START_BASE = main 64847c1e (squash of integration/axo-hybrid4-reliability c7ae6947, tree 9eb132ff)
CODE_COMMIT = 9904265b (Axo favicon + tab titles + research scope doc); candidate re-frozen by 14810326 (103 files 09c1a089…, unchanged; CACHE_VERSION 132 unchanged)
CLASSIFICATION = POSTMERGE_CONSOLIDATION (branch chore/axo-postmerge-branding-consolidation, not merged, not pushed); favicon dropped by merge 75d88a31 restored byte-identical (blob 0ff1b07e); seal on main red after squash (product_commit_sha 8db058d3 off main) fixed on the branch; integration-worktree evidence archived privately with SHA-256 (947/947) + verified git bundle; browser branding 9/9, camera 10/10 ×2, consistency 41/41.
PRODUCT_CHANGE = YES (frontend display only: index.html, public/favicon.svg, App.tsx title, learner copy brand)
MODEL_REQUEST_COUNT = 0
VERIFICATION = report.md; run.json; handoff.md; branding-*/; scene3d-*/; evidence-archive.sha256
CORRECTS = docs/evaluation/geometry/runs/axo-premerge-closure/report.md seal claim, valid on the integration branch only (squash leaves product_commit_sha off main)
CORRECTED_BY = NONE

## WAVE_ID = AXO_PREMERGE_CLOSURE

REPORT = docs/evaluation/geometry/runs/axo-premerge-closure/report.md
ARTIFACT_DIRECTORY = docs/evaluation/geometry/runs/axo-premerge-closure/
START_BASE = b0c2dfe5 (integration/axo-hybrid4-reliability); main = origin/main = merge-base bb61a804
CODE_COMMIT = 8db058d3 (session required before provider work) + 9a7c0ce9 + cee124a1; candidate frozen by 33e1cda2 (103 files 09c1a089…, CACHE_VERSION 132 unchanged)
CLASSIFICATION = PREMERGE_CLOSURE (not merged, not pushed); squash merge READY_TO_MERGE (simulated tree = tested tree aacd8777, publication PASS 0 new); merge with history BLOCKED on three blob exceptions (two test constants whose flagged lines already exist on origin/main, one raw log removed from HEAD that echoed a test-only key sentinel); session-less provider access closed (backend + real Chrome); T3 PASS at 33e1cda2 (single run), node harness 0 fail; browser 41/41, 8/8, 30/30, 2/2; POSTGRES_NOT_TESTED.
PRODUCT_CHANGE = YES (integration branch only; backend accounts + frontend client retry)
MODEL_REQUEST_COUNT = 0
VERIFICATION = report.md; run.json; handoff.md; browser-*/; camera-*/; logs/
CORRECTS = docs/evaluation/geometry/runs/axo-final-reliability-premerge-gate/report.md §1 limit (c) (session-less requests unlimited → closed)
CORRECTED_BY = NONE

## WAVE_ID = AXO_FINAL_RELIABILITY_PREMERGE_GATE

REPORT = docs/evaluation/geometry/runs/axo-final-reliability-premerge-gate/report.md
ARTIFACT_DIRECTORY = docs/evaluation/geometry/runs/axo-final-reliability-premerge-gate/
START_BASE = c5cef563 (integration/axo-hybrid4-reliability)
CODE_COMMIT = 38cb181d (test fixture) + 43e8fb8c (usage ledger, migration e437149641fa) + 4bcc1368 (test password); candidate frozen by 4a05ccff (103 files 5a7f4eba…, CACHE_VERSION 132 unchanged)
CLASSIFICATION = INTEGRATION_BRANCH_PREMERGE_GATE (not merged, not pushed); T3 flake root cause = StaticPool test fixture (7/16 → 30/30 under load); product usage ledger: atomic per-attempt reservation (guest trial + daily quota) with storage-level uniqueness, red 8/11 → 11/11, 110/110 under load; 1 577 payloads classified (436 certified, 156 construction, 985 contract refusals, 0 internal/uncertified) and 1 577/1 577 consistent in the frontend; branch vs main: 1 intended difference; Scene3D 30/30 + 41/41 + 8/8; T3 PASS at 4a05ccff (single run), node harness 0 fail; publication: one finding created by this task in local history (blob 23109136), HEAD 97 pending (was 98); POSTGRES_NOT_TESTED; LIVE_NOT_TESTED.
PRODUCT_CHANGE = YES (integration branch only; backend accounts/usage + migration)
MODEL_REQUEST_COUNT = 0
VERIFICATION = report.md; run.json; handoff.md; inputs/classification-summary.json; tools/; camera-*/; browser-*/; logs/
CORRECTS = docs/evaluation/geometry/runs/axo-end-to-end-authority-scene3d-usability/report.md §11.7 (telemetry write-loss: root cause of the T3 flake was the test fixture's shared connection; the product's quota accounting defects are fixed here)
CORRECTED_BY = AXO_PREMERGE_CLOSURE (docs/evaluation/geometry/runs/axo-premerge-closure/report.md)

## WAVE_ID = AXO_END_TO_END_AUTHORITY_SCENE3D_USABILITY

REPORT = docs/evaluation/geometry/runs/axo-end-to-end-authority-scene3d-usability/report.md
ARTIFACT_DIRECTORY = docs/evaluation/geometry/runs/axo-end-to-end-authority-scene3d-usability/
START_BASE = 667fff7a (integration/axo-hybrid4-reliability)
CODE_COMMIT = 751d9eff (certificate authority) + e1309a79 (near zoom, label wheel); candidate frozen by b1282aee (103 files 5ef50761… unchanged, CACHE_VERSION unchanged)
CLASSIFICATION = INTEGRATION_BRANCH_AUTHORITY_AND_SCENE3D_USABILITY (not merged, not pushed); 434 regenerated served cases replayed through the workspace pipeline: 18 certified answers rejected (primed section labels) or downgraded (metric heuristic) → 434/434; near zoom limit from real surface support (sphere 5.40 → 10.00) and wheel over labels; prism offline layers correct, live NOT_TESTED; server history VERIFIED on SQLite, PostgreSQL BLOCKED; T3 run 1 FAIL (unrelated telemetry concurrency test), run 2 PASS at b1282aee; node harness 0 fail; browser camera 30/30, E2E 41/41, two-tab 8/8, corpus 12/12, authority 21/21; performance unchanged.
PRODUCT_CHANGE = YES (integration branch only; frontend only)
MODEL_REQUEST_COUNT = 0
VERIFICATION = report.md; run.json; handoff.md; inputs/; tools/; camera-*/; browser-*/; perf/*/receipt.json; logs/
CORRECTS = docs/evaluation/geometry/runs/axo-final-mathematical-reliability/report.md §11.5 (heuristic risk "no counterexample" → 7 counterexamples found and fixed)
CORRECTED_BY = AXO_FINAL_RELIABILITY_PREMERGE_GATE (docs/evaluation/geometry/runs/axo-final-reliability-premerge-gate/report.md)

## WAVE_ID = AXO_FINAL_MATHEMATICAL_RELIABILITY

REPORT = docs/evaluation/geometry/runs/axo-final-mathematical-reliability/report.md
ARTIFACT_DIRECTORY = docs/evaluation/geometry/runs/axo-final-mathematical-reliability/
START_BASE = 59ed17b4 (integration/axo-hybrid4-reliability; main bb61a804 fully contained); started by Codex (interrupted uncommitted by its usage limit), resumed by Claude
CODE_COMMIT = ac71a439 (Codex work as found) + e2f0cb90 (sample-record reopen fix, edge-case tests); candidate frozen by 5af750e8 (103 files 5ef50761… unchanged, CACHE_VERSION unchanged)
CLASSIFICATION = INTEGRATION_BRANCH_MATHEMATICAL_RELIABILITY (not merged, not pushed); backend exact route agrees with 12 hand oracles plus 7 edge cases (exterior intersection, parallel, skew, zero length, line⊥line ≠ height) with no backend defect found; frontend: history keeps source-bound answer evidence, no insufficiency claim from a missing certificate, no catalog statement borrowed by unstamped records, sample records reopen as samples; T3 FULL_PRODUCT_GATE_PASS at 5af750e8, node harness 0 fail, browser corpus 12/12, E2E 41/41, two-tab 8/8, camera 10/10; publication: task range PASS, HEAD/integration unchanged pending owner exceptions.
PRODUCT_CHANGE = YES (integration branch only; frontend only)
MODEL_REQUEST_COUNT = 0
VERIFICATION = report.md; run.json; handoff.md; plan.md; progress.md; inputs/; tools/; browser-*/; logs/
CORRECTS = NONE
CORRECTED_BY = AXO_END_TO_END_AUTHORITY_SCENE3D_USABILITY (docs/evaluation/geometry/runs/axo-end-to-end-authority-scene3d-usability/report.md)

## WAVE_ID = AXO_FINAL_EDUCATIONAL_VIEWER_READINESS

REPORT = docs/evaluation/geometry/runs/axo-final-educational-viewer-readiness/report.md
ARTIFACT_DIRECTORY = docs/evaluation/geometry/runs/axo-final-educational-viewer-readiness/
START_BASE = 1be6a7ae (integration/axo-hybrid4-reliability; main bb61a804 fully contained); started by Codex (interrupted at 21ab6fa7 by its usage limit), resumed by Claude
CODE_COMMIT = frontend 21ab6fa7794df2b402ee6792180217b916676fa1, backend 703f3b5d (candidate frozen by 4e7ea0dc: 103 files 5ef50761…, CACHE_VERSION 132 unchanged)
CLASSIFICATION = INTEGRATION_BRANCH_VIEWER_READINESS (not merged, not pushed); hover drawn without geometry rebuild (262/110 GPU objects and 51–55 ms long tasks per hover → 0); restored camera keeps scene zoom/clip bounds; section narration explains certified cuts through unnamed vertices from engine provenance; Source Gate grounds the three-point plane in all standard wordings (held-out 8/16 → 16/16); T3 FULL_PRODUCT_GATE_PASS at bac9e065, node harness 0 fail, browser two-tab 8/8, E2E 41/41, UI 40/40, camera 10/10, orbit gate DAT; performance within variation besides the hover gain; publication BLOCKED_BY_OWNER_DECISION (6533b586 + 98 pending, classified metadata-only).
PRODUCT_CHANGE = YES (integration branch only)
MODEL_REQUEST_COUNT = 0
VERIFICATION = report.md; run.json; handoff.md; plan.md; publication-audit.json; wording-holdout.json; wording-holdout-after.json; hover-*/; camera-*/; final/; perf/; logs/
CORRECTS = docs/evaluation/geometry/runs/axo-hybrid4-capability-scene3d-reliability/report.md §L (hover-in rebuild "open" → fixed; three-point step text incomplete → fixed; three-point wording coverage → extended)
CORRECTED_BY = NONE

## WAVE_ID = AXO_HYBRID4_CAPABILITY_SCENE3D_RELIABILITY

REPORT = docs/evaluation/geometry/runs/axo-hybrid4-capability-scene3d-reliability/report.md
ARTIFACT_DIRECTORY = docs/evaluation/geometry/runs/axo-hybrid4-capability-scene3d-reliability/
START_BASE = d3da429b (integration/axo-hybrid4-reliability; main bb61a804 fully contained)
CODE_COMMIT = e23e3983e7b7b7bd83d5b180337768d05042578e (candidate frozen by ac8e610d: 103 files f75779e2…, CACHE_VERSION 132 unchanged, cache identity re-locked)
CLASSIFICATION = INTEGRATION_BRANCH_CAPABILITY_AND_RELIABILITY (not merged into main, not pushed); Hybrid /4 serves sections by the plane through three named points (bridge maps /2 constrained-with-only-contains_points to the existing planner section; Case C end to end, 14 served cases exact against an independent oracle, 0 incorrect); orbit gate v4 (display-frame counter, rebuild/steady-state allocation criterion, evidence windows red) gives DAT on the candidate; drag start no longer rebuilds the scene; projection step titles fixed; node harness 0 failures (frozen oracle blobs repinned, hashes unchanged); per-request token telemetry; PostgreSQL 16 migration/history verified; single-process idempotency assumption locked; performance within variation; publication BLOCKED on owner decisions (6533b586 + 98 pending, classified).
PRODUCT_CHANGE = YES (integration branch only)
MODEL_REQUEST_COUNT = 0
VERIFICATION = report.md; run.json; handoff.md; logs/; fixtures/; frozen-oracle-sources/; generalization-results.json; tools/three_point_generalization_eval.py; two-tab-1/2; e2e-scene-consistency/; ui-run/; camera-views/; orbit-gate/; perf/
CORRECTS = docs/evaluation/geometry/runs/axo-hybrid4-final-premerge-hardening/report.md (orbit gate KHONG_ON_DINH "pre-existing, root cause not investigated" → measurement artefact of gate v3 on a demand-driven renderer, fixed in the gate; /2 three-point plane "owner decision" → implemented without a schema change; 2 node-harness failures "inherited, not edited" → repinned with unchanged hashes)
CORRECTED_BY = AXO_FINAL_EDUCATIONAL_VIEWER_READINESS (docs/evaluation/geometry/runs/axo-final-educational-viewer-readiness/report.md)

## WAVE_ID = AXO_HYBRID4_FINAL_PREMERGE_HARDENING

REPORT = docs/evaluation/geometry/runs/axo-hybrid4-final-premerge-hardening/report.md
ARTIFACT_DIRECTORY = docs/evaluation/geometry/runs/axo-hybrid4-final-premerge-hardening/
START_BASE = 01cfda03 (integration/axo-hybrid4-reliability; main bb61a804 fully contained)
CODE_COMMIT = b98a470b86eb3759c2b267a1457ecf17bc1b7473 (candidate frozen by 09634f92: 103 files a0cb684e…, CACHE_VERSION 132 unchanged)
CLASSIFICATION = INTEGRATION_BRANCH_PRE_MERGE_HARDENING (not merged into main, not pushed); Case C locked on engine + /4 envelope (/2 cannot express a three-named-point plane: owner decision); server idempotency of /api/analyze per attempt key (single process); two real Chrome tabs found and fixed a localStorage lost update (one key per record), 8/8 after; server history tie order fixed; telemetry replay double count fixed, write moved after response; registry false INCONSISTENT_FACTS on quadrilateral "vuông tại A" fixed; 9 retired Axo engine regressions restored on /4; cold-open regression of the previous report not reproduced (ABBA, 48 samples); publication: 1 historical fixture finding (6533b586) OWNER_DECISION_REQUIRED, 98 pending unchanged; orbit gate KHONG_ON_DINH on baseline and candidate alike.
PRODUCT_CHANGE = YES (integration branch only)
MODEL_REQUEST_COUNT = 0
VERIFICATION = report.md; run.json; handoff.md; logs/; two-tab-run-1..4/receipt.json; e2e-scene-consistency/receipt.json; ui-run/receipt.json; perf/ (nav-*, perf-*/receipt.json.gz, perf-summary.json, navigation-raw-samples.json, cold-open-phases/); orbit-gate*/ORBIT_GATE.json
CORRECTS = docs/evaluation/geometry/runs/axo-hybrid4-integration-reliability/report.md (open items: two tabs NOT TESTED → tested, lost update found and fixed; server idempotency NOT IMPLEMENTED → implemented; Case C without a main test → locked; cold-open P95 rise "unexplained" → not reproduced under alternation)
CORRECTED_BY = AXO_HYBRID4_CAPABILITY_SCENE3D_RELIABILITY (docs/evaluation/geometry/runs/axo-hybrid4-capability-scene3d-reliability/report.md)

## WAVE_ID = AXO_HYBRID4_INTEGRATION_RELIABILITY

REPORT = docs/evaluation/geometry/runs/axo-hybrid4-integration-reliability/report.md
ARTIFACT_DIRECTORY = docs/evaluation/geometry/runs/axo-hybrid4-integration-reliability/
START_BASE = main bb61a804eb2b476f796e28176084ea41b0bed92e + integration/axo-pedagogical-construction-hardening 67f780ca9711a866727741f16bd09ab5ad5d3849 (merge base f986e897)
CODE_COMMIT = 0d17276cba961a6f4f182fcc58124e1f3d853821 (branch integration/axo-hybrid4-reliability, merge 75d88a31)
CLASSIFICATION = INTEGRATION_BRANCH_ACCEPTANCE; READY_FOR_USER_REVIEW (not merged into main, not pushed); Axo frontend integrated onto Hybrid /4 main; Adapter /3 kept retired, Axo "oblique_cylinder" extraction literal not carried; Adapter /4 source_provenance/relation_certificates now reach Scene3D; attempt identity created per send (retry = same attempt, second send = new attempt, reopen keeps id); statement provenance unified with main's client stamp, no backend envelope/cache change; deep-frozen Scene3D survives every listed interaction (guard shown red on the old in-place write); T3 FULL_PRODUCT_GATE_PASS at d221c5a4 (pytest 13782, vitest 1925); E2E 36/36; UI harness 2 x 40/40; performance vs Axo 67f780ca without frame/render/context/buffer change, one unexplained cold-open P95 rise; main's UI cannot run the same scenarios (recorded).
PRODUCT_CHANGE = YES (integration branch only)
MODEL_REQUEST_COUNT = 0
VERIFICATION = report.md; run.json; plan.md; logs/t3-full-gate-d221c5a4.log; logs/t3-full-gate-0151cc68-build-fail.log; logs/pytest-merged-before-seal-summary.txt; logs/pytest-17-on-main.log; logs/e2e-final.log; logs/vitest-merged-summary.json; browser/receipt.json; ui-run-1/receipt.json; ui-run-2/receipt.json; perf-before-axo/receipt.json; perf-after-final/receipt.json; nav-before-axo/receipt.json; nav-after-final/receipt.json; perf-before/receipt.json; nav-before/ (main baseline incompatibility)
CORRECTS = docs/evaluation/geometry/runs/axo-data-identity-test-hardening/report.md §C/§I (content-based submission key replaced by per-send attempt identity; proposed backend `problem` envelope field rejected after cache-boundary review)
CORRECTED_BY = AXO_HYBRID4_FINAL_PREMERGE_HARDENING (docs/evaluation/geometry/runs/axo-hybrid4-final-premerge-hardening/report.md)

## WAVE_ID = AXO_DATA_IDENTITY_TEST_HARDENING

REPORT = docs/evaluation/geometry/runs/axo-data-identity-test-hardening/report.md
ARTIFACT_DIRECTORY = docs/evaluation/geometry/runs/axo-data-identity-test-hardening/
START_BASE = 28c7943b
CODE_COMMIT = 7a46646e38c0358db851f0e16a3ac1d1e9f15369
CLASSIFICATION = FRONTEND_DATA_IDENTITY_AND_TEST_RELIABILITY; READY_FOR_USER_REVIEW (not merged, not pushed); submission identity (submissionIdOf) separated from compiled-geometry identity (historyIdOf) with legacy records read/reused, never rewritten; submissions keep their own URL/UI snapshot/statement (no sample presentation by compiled match); statement source learner/catalog/missing; viewer no longer mutates envelope Scene3D (caused duplicate records on reopen); vitest 5 s timeouts root-caused as CPU oversubscription, test.maxWorkers = half logical cores, 7 clean full runs; family07 fixture D/D1 statement ambiguity corrected in the synthetic statement (frozen data untouched); E2E 27/27, UI harness 2 x 40/40, paired performance and navigation without regression. BLOCKED: original problem text from server needs the Hybrid /4 contract proposed in report §I.
PRODUCT_CHANGE = YES (frontend only; 0 backend edits)
MODEL_REQUEST_COUNT = 0
VERIFICATION = report.md; run.json; plan.md; candidate_divergence.json; vitest-timing.json; browser-final/receipt.json; browser/receipt.json (diagnostic); ui-final-1/receipt.json; ui-final-2/receipt.json; perf-before-final/receipt.json; perf-after-final/receipt.json; nav-before-final/receipt.json; nav-after-final/receipt.json
CORRECTS = docs/evaluation/geometry/runs/axo-scene-identity-cleanup/report.md §F/§G (vitest timeouts: cause established as worker oversubscription, not unexplained machine load; history key risk: resolved by submission identity instead of being deferred)
CORRECTED_BY = AXO_HYBRID4_INTEGRATION_RELIABILITY (docs/evaluation/geometry/runs/axo-hybrid4-integration-reliability/report.md)

## WAVE_ID = AXO_SCENE_IDENTITY_CLEANUP

REPORT = docs/evaluation/geometry/runs/axo-scene-identity-cleanup/report.md
ARTIFACT_DIRECTORY = docs/evaluation/geometry/runs/axo-scene-identity-cleanup/
START_BASE = d349ee01123ff2f1d97b18d46e921b1dec17240f
CODE_COMMIT = 68c05cabcad2711f7eb440e7e3707300c489532f
CLASSIFICATION = FRONTEND_CLEANUP_AND_IDENTITY_ACCEPTANCE; READY_FOR_USER_REVIEW (not merged, not pushed); answer presentation removed from the construction flow (finalConclusions, reveal button, conclusion panel, CSS) with goalCompletion/tapKetQuaCuoi/certificates kept; statement bound to the opening (ActiveSimulation.problemStatement) — fixes a shared-record regression introduced by AXO_RESULT_REVEAL_CONSISTENCY; no title-based scene recovery; 360 px harness failure root-caused (selection restored by per-problem recovery leaked from an earlier check) and fixed in the harness, full UI harness 3 x 40/40; browser E2E 23/23 incl. real Chrome 110% zoom; paired performance shows no regression; vitest all assertions pass but one heavy test times out at 5 s per full run under current machine load (also on unchanged HEAD).
PRODUCT_CHANGE = YES (frontend only; 0 backend edits)
MODEL_REQUEST_COUNT = 0
VERIFICATION = report.md; run.json; plan.md; candidate_divergence.json; browser-final/receipt.json; browser-try/receipt.json (diagnostic); ui-run-1/receipt.json; ui-run-2/receipt.json; ui-run-3/receipt.json; perf-before/receipt.json; perf-after/receipt.json
CORRECTS = docs/evaluation/geometry/runs/axo-result-reveal-consistency/report.md §B1 and §B3 (product decision: answers are no longer presented, not merely deferred; statement source from the history record replaced by the per-opening statement) and §E (360 px case: cause established — harness state leak, not a timing race)
CORRECTED_BY = AXO_DATA_IDENTITY_TEST_HARDENING (docs/evaluation/geometry/runs/axo-data-identity-test-hardening/report.md)

## WAVE_ID = AXO_RESULT_REVEAL_CONSISTENCY

REPORT = docs/evaluation/geometry/runs/axo-result-reveal-consistency/report.md
ARTIFACT_DIRECTORY = docs/evaluation/geometry/runs/axo-result-reveal-consistency/
START_BASE = 219434ea87b5916e51a9d0d4a8cefdd8e78eebe8
CODE_COMMIT = 514d34d4c375af58430d55721bd32bde056f5ae1 (also 69b9497f24698d334092244bd58c02615179ad95)
CLASSIFICATION = FRONTEND_PEDAGOGY_AND_CONSISTENCY_ACCEPTANCE; READY_FOR_USER_REVIEW (not merged, not pushed); final results only after "Xem kết quả" (no answer text in DOM before the request, hidden again on step back, replay and problem switch); dock statement from the open record's original input (Hybrid /4 description is a notice); synthetic sphere fixtures no longer inherit the S.ABCD sample; tangent-plane radius step no longer claims an intersection circle; paired performance before/after shows no regression; 124/124 Vitest files (1803 tests), build, docs gate, candidate --verify PASS; browser E2E 24/24; harness UI 39/40 (one sequence-only intermittent case, recorded).
PRODUCT_CHANGE = YES (frontend SimulationWorkspace, global.css, scene3d-semantic-policy narration only; 0 backend edits)
MODEL_REQUEST_COUNT = 0
VERIFICATION = report.md; run.json; plan.md; candidate_divergence.json; browser-final/receipt.json; ui-final/receipt.json; ui-360-recheck/receipt.json; ui-360-sequence/receipt.json; perf-before/receipt.json; perf-after/receipt.json; sphere-audit/probe.json
CORRECTS = docs/evaluation/geometry/runs/axo-performance-completeness/ui-final/{greatCircleScene,tangentScene}.png (interpretation only: those screenshots show the S.ABCD sample's statement and a technical title because the fixtures inherited samples[0]; their geometry assertions stand)
CORRECTED_BY = AXO_SCENE_IDENTITY_CLEANUP (docs/evaluation/geometry/runs/axo-scene-identity-cleanup/report.md)

## WAVE_ID = AXO_PERFORMANCE_COMPLETENESS

REPORT = docs/evaluation/geometry/runs/axo-performance-completeness/report.md
ARTIFACT_DIRECTORY = docs/evaluation/geometry/runs/axo-performance-completeness/
START_BASE = 4ed8cb3e262280fe3bf6caab0045185a9bc0e52d
CODE_COMMIT = 34c779e1eb258240c595315db2219c788ba9462a
CLASSIFICATION = FRONTEND_PERFORMANCE_AND_COMPLETENESS_ACCEPTANCE; READY_FOR_USER_REVIEW (not merged, not pushed); OrbitControls/wheel RAF coalescing (pooled orbit median 270.8 ms -> 7.0 ms, 3.7 -> 142.9-144.9 FPS, renders/frame 243-451 -> 1); semantic rim GPU buffer reuse (0 net step buffer leaks, 1 WebGL context across 25 switches); final-step verified requested conclusions gated by tapKetQuaCuoi + DERIVED_VERIFIED; 8/8 independent Fraction math checks; 12x3 multi-angle cross-family visual screenshots; 7 responsive widths + 110% effective DPR zoom; 121/121 Vitest files (1787 tests) + offline governance gates PASS.
PRODUCT_CHANGE = YES (frontend renderer scheduling, semantic rim reuse, and final requested conclusions only; 0 backend edits)
MODEL_REQUEST_COUNT = 0
VERIFICATION = report.md; run.json; plan.md; candidate_divergence.json; check-mathematics.py; mathematics.json; before-symmetric/receipt.json; before-complete-scenes/receipt.json; after-hardware/receipt.json; after-final/receipt.json; after-dense-complete/receipt.json; nav-before/receipt.json; nav-after/receipt.json; memory-final/receipt.json; visual-final/receipt.json; ui-final/receipt.json; ui-mobile-recheck/receipt.json; ui-width-1280/receipt.json; zoom-check/receipt.json
CORRECTS = NONE (same-run diagnostic attempts are explicitly excluded from acceptance statistics)
CORRECTED_BY = NONE

## CONTINUATION_ID = W4_MAIN_INTEGRATION_AND_REPOSITORY_CLEANUP

REPORT = docs/evaluation/geometry/runs/geometry-generalization-and-pedagogical-construction/integration/report.md
ARTIFACT_DIRECTORY = docs/evaluation/geometry/runs/geometry-generalization-and-pedagogical-construction/integration/
CLASSIFICATION = W4_REMOTE_VERIFIED at 94055c98350289c54a2cf15311a20fbabf08f0d1; fast-forward, non-force push, three-way SHA match; scoped Owner-written exception verified; range PASS, head BLOCKED with 104 unchanged historical pending findings and zero unexcepted
VERIFICATION = remote-verification.json; verification.json; cleanup-inventory.json
CODE_COMMIT = 61ade29e11d41417ff10efdcb4dd1e19cb69e910
CANDIDATE_COMMIT = 182a7785
MODEL_REQUEST_COUNT = 0
CORRECTS = living W4 status that still said publication blocked/not integrated; original research reports and receipts unchanged
CORRECTED_BY = NONE


## WAVE_ID = ALGOSIM_MASTER_HYBRID_BACKEND_REPLACEMENT

REPORT = docs/evaluation/geometry/runs/hybrid-master-backend-replacement/HYBRID_MASTER_EPIC_CURRENT_STATE.md
ARTIFACT_DIRECTORY = docs/evaluation/geometry/runs/hybrid-master-backend-replacement/
CLASSIFICATION = OFFLINE_DETERMINISTIC_FIXTURE_TEST + DEVELOPMENT_DIAGNOSTIC (no live measurement); research branch research/hybrid-master-backend-replacement from main f986e897; D-02/D-12 PROVED offline; Route D /4 curved solids, parallel/axial/sphere sections, cone ratio/remaining volume, base-centre grammar, apex ratio k, polyhedral role-phrase parity, trace preconditions/postconditions, certified circumscribed & inscribed spheres of polyhedra, sphere-plane tangency, dual spheres, polyhedron section+sphere & shared_faces+sphere, axial cylinder/cone spheres, multi-object planner DAG (composition_classification), 4-layer relation_certificates, SL-1 simulation-request reader, SL-2 unresolved honest exit (route-d-clarification/1), PE-2 exact Gram 3D solid & 2D polygon shape-kind certification, unanswered-request refusal, R-1 unnamed described points end-to-end on /4 (TypedFactNextPayloadV2.described_points, 9/9 C1a..C7 DISCOVERED_FUNCTION_COMPOSITION chains + angle(line1,line2) served on /4, D1/D2 representable on /2 and fail-closed BRIDGE_UNSUPPORTED_DESCRIBED_POINT), SL-3 student shorthands (k/c, mp, đt; S-2 gold replay 35/36, 0 wrong-served), bridge literal 0x08 regex repair, and isolated S-1/S-2 offline readiness tooling (Registry /29, Planner /23, Engine /20, geometric-relation-certificate/1; independent review READY in Round 2); Wave 3 replay unchanged (67/72, 72/72, 0 wrong-served, 0 transitions), locked 96/96, 203 probes 0 wrong-served, 32/32 registered curved controls REFUSED, 41/41 preview fixtures verified; candidate 0fe38a29 (product 9503482a, 118 files 773e440d…); T0/T2/Full T3 PASS (16514 pytest, 1424 vitest); live paired evaluation & S-2 live pilot READY but NOT RUN (Owner GO pending)
CODE_COMMIT = 9503482a7480c2e8501efa8bcef0ce2c37776287
CANDIDATE_COMMIT = 0fe38a29
VERIFICATION = task1-green.json; capability-inventory.md; inventory-task2.json; measurement-probe.json; migration-ledger.md; architecture-consolidation.md; recomposition-evidence.json; inventory-phase-d.json; live-evaluation-protocol.md; live-harness-status.md; owner-go-request.md; curved-capability.md; registered-curved-controls-audit.md; curved-generalization-audit.md; curved-generalization-review.md; circumscribed-spheres-review.md; multi-object-factgraph-audit.md; composite-relations-review.md; composite-relations-probe.json; student-language-audit.md; student-language-probe-final.json; student-language-probe-c11.json; planner-recomposition-audit.md; planner-recomposition-matrix.json; planner-recomposition-route-d4-correction.md; route-d4-representation-probe.json; described-point-usage-scan.json; r1-described-points-audit.md; r1-described-point-probe.json; r1-described-point-probe-r2.json; continuation13-adversarial-review.md; continuation13-handoff-checkpoint.md; s1-diacritic-free-offline-audit.md; s1-diacritic-development-corpus.json; s2-student-language-pilot-protocol.md; s2-student-language-pilot-corpus.json; s2-pilot-gold-replay-r2.jsonl; s2-pilot-gold-replay-r3.jsonl; s2-owner-approval.template.json; continuation11-adversarial-review.md; results/historical-gold-delta.json; inventory-phase-k.json; inventory-phase-l2.json; wave3-phase-l2.json; inventory-phase-m.json; wave3-phase-m.json; inventory-phase-n4.json; wave3-phase-n4.json; inventory-phase-o.json; wave3-phase-o.json; inventory-phase-p.json; wave3-phase-p.json; inventory-phase-p2.json; wave3-phase-p2.json; schema-census-extension.json; fixtures-adapter-2-trace-pre-postconditions/; fixtures-adapter-2-composition-classification/; fixtures-adapter-2-search-telemetry/; full-t3-cb06635e.json; full-t3-db1ac63a.json; full-t3-17e4a326.json; full-t3-8b25df71.json; full-t3-800ab355.json; full-t3-0fe38a29.json; ../hybrid-master-circumscribed-spheres/frozen-evaluation-candidate.json; ../hybrid-master-circumscribed-spheres/candidate_divergence.json; ../hybrid-master-composite-relations/frozen-evaluation-candidate.json; ../hybrid-master-composite-relations/candidate_divergence.json; ../hybrid-master-student-language/frozen-evaluation-candidate.json; ../hybrid-master-student-language/candidate_divergence.json; ../hybrid-master-semantic-planner-recomposition/frozen-evaluation-candidate.json; ../hybrid-master-semantic-planner-recomposition/candidate_divergence.json; ../hybrid-master-described-points/frozen-evaluation-candidate.json; ../hybrid-master-described-points/candidate_divergence.json
MODEL_REQUEST_COUNT = 0
CORRECTS = ALGOSIM_W4_END_TO_END_GEOMETRY_AND_PEDAGOGICAL_SIMULATION (candidate divergence chain only)
CORRECTED_BY = NONE


## CONTINUATION_ID = HYBRID_MASTER_C12_S2_RUNNABLE_AND_ROUTE_D4_CORRECTION

REPORT = docs/evaluation/geometry/runs/hybrid-master-backend-replacement/planner-recomposition-route-d4-correction.md
ARTIFACT_DIRECTORY = docs/evaluation/geometry/runs/hybrid-master-backend-replacement/
CLASSIFICATION = IMPLEMENTER_AUTHORED_DEVELOPMENT_DIAGNOSTIC + OFFLINE_DETERMINISTIC_FIXTURE_TEST (no live measurement); S-2 pilot made runnable (corpus 36, runner, gold-replay attribution baseline 33/36 end-to-end, 0 wrong-served, 3 Source Gate false refusals on gold); /4 representation probe (unnamed described points refused on /4, 0 DISCOVERED_FUNCTION_COMPOSITION among 52 served /4 gold rows)
VERIFICATION = route-d4-representation-probe.json; described-point-usage-scan.json; s2-student-language-pilot-corpus.json; s2-pilot-gold-replay.jsonl (superseded by -r1 after review round 1, then by s2-pilot-gold-replay-r2.jsonl after review round 2 READY); s2-owner-approval.template.json; s2-student-language-pilot-protocol.md §5; owner-go-request.md (twelfth-continuation addendum)
CODE_COMMIT = 9e059eb7163532d66a3f7a7cd24250a50b0ac7a3 (product unchanged; scripts/tests/docs only)
CANDIDATE_COMMIT = 800ab355
MODEL_REQUEST_COUNT = 0
CORRECTS = ALGOSIM_MASTER_HYBRID_BACKEND_REPLACEMENT (the /4 scope of the eleventh-continuation planner claim at candidate 800ab355); planner-recomposition-audit.md and owner-go-request.md originals unchanged
CORRECTED_BY = HYBRID_MASTER_C13_R1_DESCRIBED_POINTS_AND_SL3_SHORTHAND (R-1 closes /4 unnamed described-point representation on candidate 0fe38a29; D1/D2 remain representable on /2 and fail-closed BRIDGE_UNSUPPORTED_DESCRIBED_POINT)


## CONTINUATION_ID = HYBRID_MASTER_C13_R1_DESCRIBED_POINTS_AND_SL3_SHORTHAND

REPORT = docs/evaluation/geometry/runs/hybrid-master-backend-replacement/r1-described-points-audit.md
ARTIFACT_DIRECTORY = docs/evaluation/geometry/runs/hybrid-master-backend-replacement/
CLASSIFICATION = OFFLINE_DETERMINISTIC_FIXTURE_TEST + DEVELOPMENT_DIAGNOSTIC (no live measurement); R-1 carries unnamed described points end-to-end on Route D /4 via TypedFactNextPayloadV2.described_points (9/9 C1a..C7 DISCOVERED_FUNCTION_COMPOSITION chains + angle(line1,line2) served with exact answers, D1/D2 contract-representable on /2 and fail-closed BRIDGE_UNSUPPORTED_DESCRIBED_POINT); SL-3 adds k/c and đt student shorthands alongside mp (S-2 gold replay 33/36 -> 35/36, 0 wrong-served; hình chop governed under S-1); _v2_plane_def_quotes literal 0x08 regex repaired; preview fixtures 41/41 verified; independent adversarial review READY in Round 2 (0 BLOCKER, 0 MAJOR, 0 MINOR); Full T3 PASS at candidate 0fe38a29 (16514 pytest, 1424 vitest)
VERIFICATION = r1-described-points-audit.md; r1-described-point-probe.json; r1-described-point-probe-r2.json; continuation13-adversarial-review.md; continuation13-handoff-checkpoint.md; inventory-phase-p.json; wave3-phase-p.json; inventory-phase-p2.json; wave3-phase-p2.json; s2-pilot-gold-replay-r3.jsonl; s2-owner-approval.template.json; schema-census-extension.json; full-t3-0fe38a29.json; ../hybrid-master-described-points/frozen-evaluation-candidate.json; ../hybrid-master-described-points/candidate_divergence.json
CODE_COMMIT = 9503482a7480c2e8501efa8bcef0ce2c37776287
CANDIDATE_COMMIT = 0fe38a29
MODEL_REQUEST_COUNT = 0
CORRECTS = HYBRID_MASTER_C12_S2_RUNNABLE_AND_ROUTE_D4_CORRECTION (supersedes C12 /4 REPRESENTATION_BLOCKED state and S-2 33/36 gold-replay baseline; historical C12 receipts preserved byte-for-byte)
CORRECTED_BY = HYBRID_MASTER_C14_LIVE_READINESS (S-2 template blob d6c6e6b0) + HYBRID_MASTER_C15_R1_LIVE_PILOT_PREPARED (the 9/9 DISCOVERED_FUNCTION_COMPOSITION claim is the planner's self-label: 6 SOURCE_EXPLICIT_SEQUENCE + 3 REGISTERED_DECOMPOSITION)


## CONTINUATION_ID = HYBRID_MASTER_C14_LIVE_READINESS

REPORT = docs/evaluation/geometry/runs/hybrid-master-backend-replacement/continuation14-live-readiness.md
ARTIFACT_DIRECTORY = docs/evaluation/geometry/runs/hybrid-master-backend-replacement/
CLASSIFICATION = OFFLINE_DETERMINISTIC_FIXTURE_TEST + IMPLEMENTER_AUTHORED_DEVELOPMENT_DIAGNOSTIC (no live measurement; no Owner approval exists); single-use live approval on both runners, paired cap-term validation, scorer bound into the S-2 approval (harness tests 105); S-2 corpus cannot measure R-1 (0/36 described_points, 0/36 unnamed phrasings, 17/17 gold serves SOURCE_EXPLICIT_SEQUENCE ⇒ R1_LIVE_GENERALIZATION_NOT_ESTABLISHED); S-2 template re-issued (blob 8b2ab292)
VERIFICATION = continuation14-live-readiness.md; s2-r1-coverage.json; tools/s2_r1_coverage_scan.py; s2-owner-approval.template.json; s2-student-language-pilot-protocol.md §5.11; live-evaluation-protocol.md (fourteenth amendment); owner-go-request.md (fourteenth addendum)
CODE_COMMIT = 9503482a7480c2e8501efa8bcef0ce2c37776287 (product unchanged; scripts/tests/docs only)
CANDIDATE_COMMIT = 0fe38a29
MODEL_REQUEST_COUNT = 0
CORRECTS = HYBRID_MASTER_C13_R1_DESCRIBED_POINTS_AND_SL3_SHORTHAND (the S-2 approval template blob d6c6e6b0 and its command no longer bind; C13 receipts unchanged)
CORRECTED_BY = HYBRID_MASTER_C15_R1_LIVE_PILOT_PREPARED (S-2 template blob 8b2ab292 no longer binds after the runner change)


## CONTINUATION_ID = HYBRID_MASTER_C15_R1_LIVE_PILOT_PREPARED

REPORT = docs/evaluation/geometry/runs/hybrid-master-backend-replacement/r1-live-pilot-protocol.md
ARTIFACT_DIRECTORY = docs/evaluation/geometry/runs/hybrid-master-backend-replacement/
CLASSIFICATION = OFFLINE_DETERMINISTIC_FIXTURE_TEST + IMPLEMENTER_AUTHORED_DEVELOPMENT_DIAGNOSTIC (no live measurement; no Owner approval exists); runner measures studies (S-2 default, R-1); R-1 corpus 18 implementer-authored texts, gold replay 16/18 end to end, 0 wrong-served, 11/11 served exact, 0 DISCOVERED_FUNCTION_COMPOSITION under the reviewed composition rule (7 SOURCE_EXPLICIT_SEQUENCE + 4 REGISTERED_DECOMPOSITION), both paraphrases refused at the Source Gate on gold; independent review READY in round 2; harness tests 119; S-2 template re-issued (blob f764752d), R-1 template new (blob df69d370)
VERIFICATION = r1-live-pilot-protocol.md; r1-live-pilot-corpus.json; tools/build_r1_live_corpus.py; r1-live-pilot-gold-replay.jsonl; r1-composition-relabel.json; tools/r1_composition_relabel.py; r1-owner-approval.template.json; s2-owner-approval.template.json; s2-student-language-pilot-protocol.md §5.12; owner-go-request.md (fifteenth addendum)
CODE_COMMIT = 9503482a7480c2e8501efa8bcef0ce2c37776287 (product unchanged; scripts/tests/docs only)
CANDIDATE_COMMIT = 0fe38a29
MODEL_REQUEST_COUNT = 0
CORRECTS = HYBRID_MASTER_C13_R1_DESCRIBED_POINTS_AND_SL3_SHORTHAND (its 9/9 DISCOVERED_FUNCTION_COMPOSITION is the planner's self-label: 6 SOURCE_EXPLICIT_SEQUENCE + 3 REGISTERED_DECOMPOSITION, r1-composition-relabel.json; served values unchanged) + HYBRID_MASTER_C14_LIVE_READINESS (S-2 template blob)
CORRECTED_BY = HYBRID_MASTER_C16_PLANNER_PROVENANCE (templates f764752d / df69d370 no longer bind: candidate 3154a696, runner 48d3fd11; the runner's composition rule now runs on every served row; gold-replay receipt superseded by r1-live-pilot-gold-replay-r2.jsonl)


## CONTINUATION_ID = HYBRID_MASTER_C16_PLANNER_PROVENANCE

REPORT = docs/evaluation/geometry/runs/hybrid-master-backend-replacement/planner-generalization-c16.md
ARTIFACT_DIRECTORY = docs/evaluation/geometry/runs/hybrid-master-backend-replacement/
CLASSIFICATION = OFFLINE_DETERMINISTIC_FIXTURE_TEST + IMPLEMENTER_AUTHORED_DEVELOPMENT_DIAGNOSTIC (no live measurement; no approval exists); GENUINE_DISCOVERY_NOT_ESTABLISHED — on route B and /4 every served plan is source-explicit or a declared decomposition (route B C11: 6 + 3, /4 C13: 6 + 3, R-1 gold: 7 + 4, 0 discovered); 710 generated perpendicular-plane sections, 0 reachable-but-missed (364 served exact, 346 unreachable refused); ablation: declared rules off ⇒ exactly the source-explicit plans survive; product: planner /24 provenance-classified search_telemetry (calls/certificates/answers unchanged on 753 compared plans; DISCOVERED unreachable in Registry /29); independent review READY in round 2; Full T3 PASS (attempt 2)
VERIFICATION = planner-generalization-c16.md; route-b-composition-relabel.json; route-b-composition-relabel-r2.json; plane-witness-reachability.json; planner-ablation.json; r1-live-pilot-gold-replay-r2.jsonl; inventory-phase-q.json; wave3-phase-q.json; full-t3-3154a696.json; s2-owner-approval.template.json; r1-owner-approval.template.json; owner-go-request.md (sixteenth addendum); ../hybrid-master-planner-provenance/frozen-evaluation-candidate.json; ../hybrid-master-planner-provenance/candidate_divergence.json
CODE_COMMIT = 9c561ca62e1a193697e5b7b69f1bdf77fa8bd770
CANDIDATE_COMMIT = 3154a696
MODEL_REQUEST_COUNT = 0
CORRECTS = HYBRID_MASTER_C15_R1_LIVE_PILOT_PREPARED (approval templates; the runner's composition rule) + C11 route-B planner-recomposition claim (planner-recomposition-matrix.json: 9 DISCOVERED = 6 source-explicit + 3 registered); historical receipts unchanged
CORRECTED_BY = HYBRID_MASTER_C17_CONSTRAINT_WITNESS (templates beb9227b / 25000c72 no longer bind: candidate 2fc15108; from registry /30 the runner's composition_label counts orthogonal_projection as a registered-rule function, 0 flips on the gold S-2/R-1 dry-runs; C16 "goals with implicit objects are not representable" no longer holds for constraint-defined planes)

## CONTINUATION_ID = HYBRID_MASTER_C17_CONSTRAINT_WITNESS

REPORT = docs/evaluation/geometry/runs/hybrid-master-backend-replacement/constraint-to-witness-c17.md
ARTIFACT_DIRECTORY = docs/evaluation/geometry/runs/hybrid-master-backend-replacement/
CLASSIFICATION = OFFLINE_DETERMINISTIC_FIXTURE_TEST + IMPLEMENTER_AUTHORED_DEVELOPMENT_DIAGNOSTIC (no live measurement; no approval exists); GENUINE_DISCOVERY_NOT_ESTABLISHED + CONSTRAINT_TO_WITNESS_SERVICE_VERIFIED_OFFLINE — typed-fact-next/2 plane_kind "constrained" served on /4 (registry /30 MAT_RANG_BUOC, planner /25, engine /21 exact existence/uniqueness); independent oracle on 1531 generated cases: 407 served exact, 1124 correct refusals, 0 wrong-served, 0 reachable-but-refused; /24 baseline 352/352 INVALID_TYPED_FACT_NEXT; ablation r3: last-candidate and premise-never arms keep all 407 answers (choice immaterial, no backtracking); independent review READY in round 2; Full T3 PASS (attempt 1)
VERIFICATION = constraint-to-witness-c17.md; constraint-witness-probe-r3.json; constraint-witness-ablation-r3.json; constraint-witness-baseline-24.json; tools/constraint_witness_probe.py; tools/constraint_witness_ablation.py; inventory-phase-r.json; wave3-phase-r.json; full-t3-2fc15108.json; s2-owner-approval.template.json; r1-owner-approval.template.json; owner-go-request.md (seventeenth addendum); ../hybrid-master-constraint-witness/frozen-evaluation-candidate.json; ../hybrid-master-constraint-witness/candidate_divergence.json
CODE_COMMIT = 8a89c6fd46b5f8021a16b16a6f1b3f270657a29f
CANDIDATE_COMMIT = 2fc15108
MODEL_REQUEST_COUNT = 0
CORRECTS = HYBRID_MASTER_C16_PLANNER_PROVENANCE (approval templates; the representation-gap statement for constraint-defined planes); constraint-witness-probe.json / -r2.json and constraint-witness-ablation.json / -r2.json superseded by r3 (r1 ran a withdrawn arm D and a narrower generator; r2 ran on a dirty tree); historical receipts unchanged
CORRECTED_BY = HYBRID_MASTER_C18_DEFINITION_COMPOSITION (templates 2adff732 / 8e4441b5 no longer bind: candidate 15d236eb; from registry /31 the runner's composition_label also counts midpoint and intersect_line_line as registered-rule functions, 0 flips on the 54 stored gold S-2/R-1 rows, c15-rule-flip-check.json)


## CONTINUATION_ID = HYBRID_MASTER_C18_DEFINITION_COMPOSITION

REPORT = docs/evaluation/geometry/runs/hybrid-master-backend-replacement/composition-c18.md
ARTIFACT_DIRECTORY = docs/evaluation/geometry/runs/hybrid-master-backend-replacement/
CLASSIFICATION = OFFLINE_DETERMINISTIC_FIXTURE_TEST + IMPLEMENTER_AUTHORED_DEVELOPMENT_DIAGNOSTIC (no live measurement; no approval exists); GENUINE_DISCOVERY_NOT_ESTABLISHED + DEFINITION_REGRESSION_COMPOSITION_VERIFIED_OFFLINE — typed-fact-next/2 described kinds orthocenter / circumcenter served on /4 by regressing a declared textbook definition into locus needs solved from function contracts (registry /31 POINT_DEFINITIONS + DINH_NGHIA_DIEM, planner /26, engine /22); independent forward-search oracle on 504 generated cases: 480 served exact, 24 degenerate refused, 0 wrong-served, 0 reachable-refused, 202 goals need composition; /25 baseline 480/480 INVALID_TYPED_FACT_NEXT; ablation r2 and metamorphic r2 (1044/1044); independent review READY in round 2 (round 1 NOT_READY: registered decomposition by the C17 standard, accepted)
VERIFICATION = composition-c18.md; composition-oracle.json; composition-baseline-25.json; composition-probe-r2.json; composition-ablation-r2.json; composition-metamorphic-r2.json; constraint-witness-probe-c18-r2.json; c15-rule-flip-check.json; function-contract-graph.json; inventory-phase-s2.json; wave3-phase-s2.json; s2-pilot-gold-replay-c18.jsonl; r1-live-pilot-gold-replay-c18.jsonl; constraint-extraction-pilot-protocol.md; full-t3-15d236eb.json; owner-go-request.md (eighteenth addendum); ../hybrid-master-definition-composition/frozen-evaluation-candidate.json; ../hybrid-master-definition-composition/candidate_divergence.json
CODE_COMMIT = 51ba6135a76e1daf761c021ce5c03de34acbae62
CANDIDATE_COMMIT = 15d236eb
MODEL_REQUEST_COUNT = 0
CORRECTS = HYBRID_MASTER_C17_CONSTRAINT_WITNESS (approval templates); C11 planning_oracle MISSING_PRIMITIVE for circumcenter/orthocenter (a constant set, refuted by search: composition-oracle.json); composition-probe.json / -ablation.json / -metamorphic.json superseded by r2 (r1 used the withdrawn DISCOVERED labelling); historical receipts unchanged
CORRECTED_BY = HYBRID_MASTER_C19_HYBRID_FIRST_EVALUATION (templates 4dd2bcfd / c6ad2dc3 no longer bind: runner e3d3b2ec; candidate unchanged)

## CONTINUATION_ID = HYBRID_MASTER_C19_HYBRID_FIRST_EVALUATION

REPORT = docs/evaluation/geometry/runs/hybrid-master-backend-replacement/hybrid-first-evaluation-c19.md
ARTIFACT_DIRECTORY = docs/evaluation/geometry/runs/hybrid-master-backend-replacement/
CLASSIFICATION = OFFLINE_DETERMINISTIC_FIXTURE_TEST (no live measurement; no approval exists; no independent author) — OFFLINE_READY_AWAITING_OWNER_GO; Hybrid-only protocol hybrid-only-independent-evaluation/1 (study H-1, NOT_MEASURED); K-1 constraint/definition extraction pilot runnable (gold 16/16); gold ceilings S-2 35/36, R-1 16/18, 0 wrong-served, 3 misses reproduced at the Source Gate; Scene3D backend contract audit 105 rows 0 violations; independent review READY in round 3; no product change
VERIFICATION = hybrid-first-evaluation-c19.md; hybrid-only-independent-evaluation-protocol.md; constraint-extraction-pilot-protocol.md (revision A); k1-live-pilot-corpus.json; k1-live-pilot-gold-replay-r3.jsonl; s2-pilot-gold-replay-c19-r3.jsonl; r1-live-pilot-gold-replay-c19-r3.jsonl; scene3d-contract-audit-r3.json; s2-owner-approval.template.json; r1-owner-approval.template.json; k1-owner-approval.template.json; owner-go-request.md (nineteenth addendum)
CODE_COMMIT = 51ba6135a76e1daf761c021ce5c03de34acbae62
CANDIDATE_COMMIT = 15d236eb
MODEL_REQUEST_COUNT = 0
CORRECTS = HYBRID_MASTER_C18_DEFINITION_COMPOSITION (approval templates); C19 receipts -c19 / -r2 superseded by r3 (scoring rules tightened by review rounds 1–2 before any live run); historical receipts unchanged
CORRECTED_BY = HYBRID_MASTER_C21_OWNER_DELEGATED_LIVE_EXECUTION (templates 05f2a546 / 71792f77 / a6ccbf2e and manual PowerShell issuance commands superseded by --delegated-c21 and templates 528622dd / f20279a9 / ee581d67 on runner 8691bf11; C19 gold-replay receipts and candidate 15d236eb unchanged)

## CONTINUATION_ID = HYBRID_MASTER_C21_OWNER_DELEGATED_LIVE_EXECUTION

REPORT = docs/evaluation/geometry/runs/hybrid-master-backend-replacement/hybrid-live-validation-c21.md
ARTIFACT_DIRECTORY = docs/evaluation/geometry/runs/hybrid-master-backend-replacement/
CLASSIFICATION = INFRASTRUCTURE_PREFLIGHT_VERIFICATION + OFFLINE_DETERMINISTIC_FIXTURE_TEST (0 live provider requests; DELEGATED_AUTOMATION_READY_AND_VERIFIED; live execution BLOCKED_PREFLIGHT at PAID_PROJECT_NOT_VERIFIED before request 1) — EXPLICIT_OWNER_DELEGATED_EXECUTION (DELEGATED_BY_EXPLICIT_OWNER_INSTRUCTION, never writing the Owner-reserved direct string by automation) for K-1 (<=16/$1), S-2 (<=36/$2), R-1 (<=18/$1) on gemini-2.5-flash only (H-1 excluded), campaign-locked GlobalBudgetLedger (70 requests / USD 4.00), partial/missing usage marked UNKNOWN and charged at ceiling, AQ. and ya29. secret protection, templates refreshed to runner 8691bf11 (k1 ee581d67, s2 528622dd, r1 f20279a9), independent review READY in round 2; no product change
VERIFICATION = hybrid-live-validation-c21.md; c21-delegated-attempt/c21-delegated-execution-receipt.json; k1-owner-approval.template.json; s2-owner-approval.template.json; r1-owner-approval.template.json; owner-go-request.md (twenty-first addendum); HYBRID_MASTER_EPIC_CURRENT_STATE.md
CODE_COMMIT = 51ba6135a76e1daf761c021ce5c03de34acbae62 (product unchanged; scripts/tests/docs only)
CANDIDATE_COMMIT = 15d236eb
MODEL_REQUEST_COUNT = 0
CORRECTS = HYBRID_MASTER_C19_HYBRID_FIRST_EVALUATION (approval templates 05f2a546 / 71792f77 / a6ccbf2e and manual PowerShell issuance workflow superseded; C19 gold-replay receipts unchanged)
CORRECTED_BY = HYBRID_MASTER_C22_REAL_PRODUCT_INTEGRATION (approval templates ee581d67 / 528622dd / f20279a9 re-bound to product d17116cb / candidate 123e57da / measured_system 730045ff and LF-normalized runner e9c6ad43 -> blobs 2199eb32 / a6792fce / 9f832e67; C21 receipt and preserved 15d236eb candidate unchanged)

## CONTINUATION_ID = HYBRID_MASTER_C22_REAL_PRODUCT_INTEGRATION

REPORT = docs/evaluation/geometry/runs/hybrid-master-backend-replacement/ALGOSIM_REAL_PRODUCT_INTEGRATION_REPORT.md
ARTIFACT_DIRECTORY = docs/evaluation/geometry/runs/hybrid-master-backend-replacement/
CLASSIFICATION = PRODUCT_RUNTIME_REPLAY_VERIFICATION_NOT_LIVE_PROVIDER + REAL_BROWSER_AND_UVICORN_NETWORK_E2E_STAGING_REPLAY (0 live provider requests; PRODUCT_INTEGRATION_VERIFIED; LIVE_PROVIDER_NOT_MEASURED; PRODUCTION_RELEASE_BLOCKED; GENUINE_DISCOVERY_NOT_ESTABLISHED) — selectable Hybrid /4 end-to-end runtime (HYBRID_ROUTE_MODE = off default LLM_ONLY | staging-replay REPLAY_STAGING_SIMULATED | live with ALLOW_LIVE_AI=1 + GEMINI_API_KEY + deadline-bounded retry TransportExtractor + ROUTE_D_CACHE_POLICY isolation + sanitized 502/503/504 INFRASTRUCTURE_FAILURE), existing React UI integration (Category B plane-section-certificate/1 rendering, route-d-clarification/1 user questions across workspace & Photo Review -> Build, M18 store resets), 16/16 scope/refusal categories (41/41 cases) verified, 6/6 Playwright Chromium + uvicorn E2E user flows PASS (0 page errors), CRLF-normalized pilot sha256_bytes/sha256_file, candidate 123e57da (product d17116cb, 118 files 730045ff; prior candidate 15d236eb preserved), Full T3 FULL_PRODUCT_GATE_PASS (attempt 2: 16648 pytest, 1486 vitest), publication range f986e897..HEAD PASS
VERIFICATION = ALGOSIM_REAL_PRODUCT_INTEGRATION_REPORT.md; product-integration-16-classes-verification.json; product-e2e-browser-receipt.json; product-integration-adversarial-review.md; full-t3-123e57da.json; k1-owner-approval.template.json; s2-owner-approval.template.json; r1-owner-approval.template.json; ../hybrid-master-product-integration/frozen-evaluation-candidate.json; ../hybrid-master-product-integration/candidate_divergence.json
CODE_COMMIT = d17116cbc4b4f4065f198a19de0957cc51eeb82e
CANDIDATE_COMMIT = 123e57da
MODEL_REQUEST_COUNT = 0
CORRECTS = HYBRID_MASTER_C21_OWNER_DELEGATED_LIVE_EXECUTION (pilot approval template blobs ee581d67 / 528622dd / f20279a9 re-bound to candidate 123e57da / measured_system 730045ff / LF-normalized runner e9c6ad43 -> blobs 2199eb32 / a6792fce / 9f832e67; candidate divergence chain updated via hybrid-master-product-integration/candidate_divergence.json while preserving 15d236eb and all C18/C19/C21 receipts)
CORRECTED_BY = HYBRID_MASTER_C23_PEDAGOGICAL_SIMULATION_INTEGRATION (candidate identity and pilot template blobs only: product adf4a113 / candidate fba8b7a7 / measured_system 39e9f54b; templates 2199eb32 / a6792fce / 9f832e67 -> 01113600 / 39a4a564 / 06589213; divergence layer pedagogical-simulation-integration/candidate_divergence.json; the C22 receipts themselves are unchanged and not rescored)

## CONTINUATION_ID = HYBRID_MASTER_C23_PEDAGOGICAL_SIMULATION_INTEGRATION

REPORT = docs/evaluation/geometry/runs/pedagogical-simulation-integration/ALGOSIM_PEDAGOGICAL_SIMULATION_INTEGRATION_REPORT.md
ARTIFACT_DIRECTORY = docs/evaluation/geometry/runs/pedagogical-simulation-integration/
CLASSIFICATION = REAL_BROWSER_AND_UVICORN_NETWORK_E2E_STAGING_REPLAY + PRODUCT_RUNTIME_REPLAY_VERIFICATION_NOT_LIVE_PROVIDER (0 live provider requests; LIVE_PROVIDER_NOT_MEASURED; PRODUCTION_RELEASE_BLOCKED; GENUINE_DISCOVERY_NOT_ESTABLISHED) — pedagogical display contract (DESIGN_BRIEF §79–80) on the product path: pre-fix UI audit 30/30 served cases (0 answer statements, 0 autoplay, «Đề bài» = submitted text 0/30); fixes «Đề bài» (envelope problem_statement stamped by loadEnvelope, carried by classroom assignments; history reopen drops scene3d and problem_statement — pre-existing ISSUE-ARCH-HISTORY-REOPEN-DROPS-SCENE3D), goal_checks conclusions to Mode B, engine /23 stated perpendicular drawn with its witness; post-fix E2E 7/7 flows, 37 student-mode checks on 30 cases, positive control 43/44; candidate fba8b7a7 (product adf4a113, 118 files 39e9f54b); Full T3 FULL_PRODUCT_GATE_PASS at dbc0316c (16652 pytest, 1502 vitest); preview fixtures re-exported (fixtures-adapter-2-stated-perpendicular); publication range f986e897..HEAD PASS
VERIFICATION = ALGOSIM_PEDAGOGICAL_SIMULATION_INTEGRATION_REPORT.md; prefix-ui-audit.json; prefix-ui-audit-probe.mjs; prefix-ui-audit-analyze.mjs; pedagogical-e2e-browser-receipt.json (pre-review, candidate 444b8c95); e2e-review-round-1/pedagogical-e2e-browser-receipt.json; full-t3-e8fc37fb.json (pre-review); full-t3-dbc0316c.json; independent-review.md; candidate_divergence.json; frozen-evaluation-candidate.json; fixtures-adapter-2-stated-perpendicular/manifest.json
CODE_COMMIT = adf4a1139f389133fe855845b5f149a3691a36d1
CANDIDATE_COMMIT = fba8b7a7
MODEL_REQUEST_COUNT = 0
CORRECTS = HYBRID_MASTER_C22_REAL_PRODUCT_INTEGRATION (candidate identity and template blobs; hybrid-master-product-integration/candidate_divergence.json corrected by pedagogical-simulation-integration/candidate_divergence.json)
CORRECTED_BY = HYBRID_MASTER_C24_LIVE_VALIDATION_AND_BACKEND_REPAIR (candidate identity and template measured_system only: product 57457fc4 / candidate 79bbc053 / measured_system 6202a6a6; divergence layer hybrid-live-validation/candidate_divergence.json; the C23 receipts are unchanged and not rescored)

## CONTINUATION_ID = HYBRID_MASTER_C24_LIVE_VALIDATION_AND_BACKEND_REPAIR

REPORT = docs/evaluation/geometry/runs/hybrid-live-validation/HYBRID_BACKEND_VALIDATION_AND_CUTOVER_REPORT.md
ARTIFACT_DIRECTORY = docs/evaluation/geometry/runs/hybrid-live-validation/
CLASSIFICATION = LIVE_PREFLIGHT_BLOCKED (PAID_PROJECT_NOT_VERIFIED; 0 live provider requests; LIVE_GEMINI_MEASURED = NO) + POST_FEEDBACK_DEVELOPMENT_REGRESSION (gold TypedFactNext replay; Wave 3 is development-contaminated, not held-out) - BACKEND_HYBRID_OFFLINE_VERIFIED; PLANNER_COMPOSITION_VERIFIED as registered decomposition; GENUINE_DISCOVERY_NOT_ESTABLISHED; HYBRID_CUTOVER_BLOCKED; LEGACY_REMOVAL_BLOCKED - Source Gate wording repairs + stated-cut coverage certificate + exact-radical input bound (registry /32, engine /24); Wave 3 67 -> 72/72 served correct, 72/72 refused (62 -> 65 exact reason), 0 wrong-served; locked 96/96; probes 203 clean; C18 composition 480/480 + 24/24; static legacy dependency inventory (13 LEGACY_ONLY, 6 HYBRID_REQUIRED, 74 SHARED_COMPONENT, 3 UNCERTAIN_DEPENDENCY); candidate 79bbc053 (product 57457fc4, 118 files 6202a6a6); Full T3 attempt 1 at d5c4098b FAIL (1 divergence-layer key), attempt 2 at 79bbc053 FULL_PRODUCT_GATE_PASS (16673 pytest, 1502 vitest)
VERIFICATION = HYBRID_BACKEND_VALIDATION_AND_CUTOVER_REPORT.md; live-preflight.json; gold-replay-regression.json; wave3-gold-replay.json; planner-composition-c18-probe.json; measurement-probe.json; legacy-dependency-inventory.json; tools/legacy_dependency_inventory.py; full-t3-79bbc053.json; independent-review.md; candidate_divergence.json; frozen-evaluation-candidate.json; ../hybrid-master-backend-replacement/k1-owner-approval.template.json; s2-owner-approval.template.json; r1-owner-approval.template.json
CODE_COMMIT = 57457fc4c59094c5e57dd934bffd73533d82b81e
CANDIDATE_COMMIT = 79bbc053
MODEL_REQUEST_COUNT = 0
CORRECTS = HYBRID_MASTER_C23_PEDAGOGICAL_SIMULATION_INTEGRATION (candidate identity and template measured_system only; pedagogical-simulation-integration/candidate_divergence.json corrected by hybrid-live-validation/candidate_divergence.json)
CORRECTED_BY = HYBRID_MASTER_C25_LIVE_GEMINI_EXECUTION_AND_EVALUATION (PAID_PROJECT_NOT_VERIFIED cleared via Owner verbatim paid-service attestation OWNER_ATTESTED; 70/70 live Gemini 2.5 Flash HTTP requests executed across Run 1 79bbc053, Run 2 8c4f4f20 and Run 3 44568bc9 with 64/64 HTTP 200 STOP in Run 3 and 0/65 mathematically wrong answers served; post-Run-3 wire normalizer frozen at candidate 428515dc / product f60ae29e via hybrid-live-gemini-execution/candidate_divergence.json; C24 offline receipts preserved byte-for-byte)

## CONTINUATION_ID = HYBRID_MASTER_C25_LIVE_GEMINI_EXECUTION_AND_EVALUATION

REPORT = docs/evaluation/geometry/runs/hybrid-live-validation/LIVE_GEMINI_EVALUATION_REPORT.md
ARTIFACT_DIRECTORY = docs/evaluation/geometry/runs/hybrid-live-validation/
CLASSIFICATION = LIVE_DEVELOPMENT_PILOT (gemini-2.5-flash, OWNER_ATTESTED via verbatim Owner quote in owner-paid-attestation.json, cloud_billing_verified=false, project_id=null; 70/70 HTTP requests used across Run 1 3xHTTP400 prefixItems + Run 2 3xHTTP400 FSM state limit + Run 3 64/64 HTTP 200 STOP, 0 retries, USD 0.340464 reported / USD 0.318308 cache-discounted / USD 0.495793 campaign upper <= USD 4.00) + OFFLINE_CAPTURED_WIRE_REPLAY_SEPARATED — LIVE_GEMINI_MEASURED = YES (VERIFIED_LIVE); LIVE_MATHEMATICAL_WRONG_ANSWER_SERVED = 0/65 (19/19 SERVED match exact symbolic oracle 100%, 4 REGISTERED_DECOMPOSITION + 15 SOURCE_EXPLICIT_SEQUENCE, 0 GENUINE_DISCOVERY, 0 hallucinated serves); LIVE_GEMINI_QUALITY_VALIDATED = NO (false_refusal 38.9%-70.0% from v2 wire/quote friction, 4 R-1 tail cases R1-F02..R1-G02 NOT_MEASURED at GLOBAL_REQUEST_CAP); post-Run-3 TDD wire normalizer & prompt repair frozen at candidate 428515dc (product f60ae29e, 118 files e758e25af26707c2); HYBRID_CUTOVER_BLOCKED (DEFAULT_MODE = LLM_ONLY, HYBRID_ROUTE_MODE = off, CACHE_VERSION = 131); LEGACY_REMOVAL_BLOCKED; frontend/** untouched
VERIFICATION = LIVE_GEMINI_EVALUATION_REPORT.md; owner-paid-attestation.json; live-pilots-79bbc053/c21-delegated-execution-receipt.json; live-pilots-48372208/c21-delegated-execution-receipt.json; live-pilots-8853c4b0/c21-delegated-execution-receipt.json; live-pilots-8853c4b0/k1-live.jsonl; live-pilots-8853c4b0/s2-live.jsonl; live-pilots-8853c4b0/r1-live.jsonl; ../hybrid-live-gemini-execution/candidate_divergence.json; ../hybrid-live-gemini-execution/frozen-evaluation-candidate.json; ../hybrid-master-backend-replacement/k1-owner-approval.template.json; s2-owner-approval.template.json; r1-owner-approval.template.json
CODE_COMMIT = f60ae29e5c6d1b39057743ef05948a0ad06f4fca (live Run 3 measured on product 8853c4b0 / candidate 44568bc9)
CANDIDATE_COMMIT = 428515dc
MODEL_REQUEST_COUNT = 70
CORRECTS = HYBRID_MASTER_C24_LIVE_VALIDATION_AND_BACKEND_REPAIR (supersedes LIVE_GEMINI_MEASURED = NO / PAID_PROJECT_NOT_VERIFIED status and updates candidate divergence chain hybrid-live-validation/candidate_divergence.json -> hybrid-live-gemini-execution/candidate_divergence.json and C21 approval templates; C24 report and offline receipts remain byte-for-byte intact)
CORRECTED_BY = HYBRID_MASTER_C26_LIVE_EXTRACTION_RETEST (its §3.3 / §10 Q7 claim that the live route cuts at a 15 s deadline is wrong: the product route applies HYBRID_LIVE_TIMEOUT_SECONDS 60 s and HYBRID_LIVE_DEADLINE_SECONDS 180 s by default; candidate divergence chain continued by hybrid-live-extraction-retest/candidate_divergence.json; the C25 report and Run 1-3 receipts are unchanged)

## CONTINUATION_ID = HYBRID_MASTER_C26_LIVE_EXTRACTION_RETEST

REPORT = docs/evaluation/geometry/runs/hybrid-live-extraction-retest/HYBRID_LIVE_EXTRACTION_RETEST_REPORT.md
ARTIFACT_DIRECTORY = docs/evaluation/geometry/runs/hybrid-live-extraction-retest/
CLASSIFICATION = LIVE_REGRESSION_MEASURED on a development-contaminated corpus (K-1/S-2/R-1 70/70 on ONE candidate 180db769, product d331e75b, 118 files 276fc548; new Owner campaign C26 69/80 HTTP requests all HTTP 200 STOP, USD 0.3499129 / 1.00, OWNER_ATTESTED paid tier, canary 10 rows reused under a carried ledger) — false refusal on the 39 positives Run 3 measured 20/39 -> 2/39 (4/41 incl. the 2 never-measured paraphrases, gold also refuses them), 0 mathematically wrong served (37/37 served exact with certificates), 0 negatives served, 7 strict contract mismatches with exact answers; extraction repairs for named-vs-described points, square/rectangle and split side, inferred altitude, segment heights (TDD 7 RED -> 11 GREEN) + tightened v2 instruction; live route timeout verified 60 s / 180 s (C25 15 s statement corrected); LIVE_GEMINI_QUALITY_VALIDATED = NO (contaminated); GENUINE_DISCOVERY_NOT_ESTABLISHED; HYBRID_CUTOVER_BLOCKED; Full T3 FULL_PRODUCT_GATE_PASS at 180db769 (16698 pytest, 1502 vitest); frontend/** untouched
VERIFICATION = HYBRID_LIVE_EXTRACTION_RETEST_REPORT.md; preregistration.md; c26-vs-run3-analysis.json; captured-wire-replay-d331e75b.jsonl; canary/c21-delegated-execution-receipt.json; canary/c26-global-budget-ledger.json; full/c21-delegated-execution-receipt.json; full/c26-global-budget-ledger.json; full/k1-live.jsonl; full/s2-live.jsonl; full/r1-live.jsonl; full-t3-180db769.json; candidate_divergence.json; frozen-evaluation-candidate.json
CODE_COMMIT = d331e75b5bbf15722eca77c54e398173eefec98d
CANDIDATE_COMMIT = 180db769
MODEL_REQUEST_COUNT = 69
CORRECTS = HYBRID_MASTER_C25_LIVE_GEMINI_EXECUTION_AND_EVALUATION (live-route timeout statement; candidate divergence chain hybrid-live-gemini-execution/candidate_divergence.json -> hybrid-live-extraction-retest/candidate_divergence.json; approval templates rebound to runner d1dc51d7 / measured_system 276fc548)
CORRECTED_BY = HYBRID_MASTER_FINAL_BACKEND_PRODUCT_COMPLETION (candidate divergence chain hybrid-live-extraction-retest/candidate_divergence.json -> hybrid-master-final-backend-product/candidate_divergence.json and pilot approval template measured_system rebound to b33629d10b9673e1 -> blobs 6d7755a3 / 590a3c9d / 44d4bc1d; prior candidate 180db769 preserved in hybrid-master-final-backend-product/frozen-evaluation-candidate.json; all C26 live receipts and reports remain byte-for-byte untouched)

## CONTINUATION_ID = HYBRID_MASTER_C27_INDEPENDENT_H1_PREREGISTRATION_AND_CUTOVER_DECISION

REPORT = docs/evaluation/geometry/runs/hybrid-independent-h1/HYBRID_CUTOVER_DECISION.md
ARTIFACT_DIRECTORY = docs/evaluation/geometry/runs/hybrid-independent-h1/
CLASSIFICATION = PREREGISTERED_LIVE_PAIRED_EVALUATION_PACKAGE + SAFE_CAMPAIGN_BUDGET_HARNESS + OFFLINE_EQUIVALENCE_VERIFICATION (0 live provider calls; product unchanged at d331e75b, frozen candidate 180db769, 118 files 276fc548… MATCH, DEFAULT_MODE = LLM_ONLY, HYBRID_ROUTE_MODE = off, CACHE_VERSION = 131, frontend/** untouched) — finalizes pre-registered technical policy P1 (h1-section-determination-equivalence/1, owner_formal_signoff = NOT_SIGNED_OFF: Case A section+area requires both construct_plane_section and area, Case B area-only forbids construct_plane_section, Case C unasked goals rejected) while keeping Mathematical / Semantic Goal / Strict Contract strictly separate without mutating C21/C26 historical gold labels; refactors run_paired_route_evaluation.py (4ba15bc1) with Decimal + Lock SafeCampaignBudget (campaign_max_requests = 300, campaign_max_usd = 5.00 PENDING_OWNER_DECISION replacing old 52.00 static ceiling, expected actual spend USD 1.50-2.00, conservative worst-case settlement on timeout / HTTP error / missing or partial usageMetadata; 17/17 + 54/54 pytest PASS); hardens score_independent_holdout_equivalence.py (49bd9343; 7/7 pytest PASS) with structural template-clone detection and author-independence provenance verification; C26 remaining budget not reused; H1_AUTHORING_INDEPENDENCE = NOT_ESTABLISHED; H1_MEASUREMENT = NOT_MEASURED; PAIRED_LIVE_EVALUATION_COMPLETE = NO; LIVE_GEMINI_QUALITY_VALIDATED = NO; HYBRID_CUTOVER_BLOCKED; LEGACY_REMOVAL_BLOCKED
VERIFICATION = HYBRID_CUTOVER_DECISION.md; H1_AUTHORING_HANDOFF.md; H1_PREREGISTRATION.md; H1_CORPUS_INTEGRITY.json; PAIRED_LIVE_BUDGET_PROPOSAL.md; paired-live-owner-approval.template.json; c26-three-tier-verification.json; run.json; README.md
CODE_COMMIT = d331e75b5bbf15722eca77c54e398173eefec98d (product unchanged; evaluation scripts/tests/docs only)
CANDIDATE_COMMIT = 180db769
MODEL_REQUEST_COUNT = 0
CORRECTS = NONE
CORRECTED_BY = NONE

## CONTINUATION_ID = HYBRID_MASTER_C28_H1_INTAKE_GATE_AND_EXTERNAL_AUTHOR_HANDOFF

REPORT = docs/evaluation/geometry/runs/hybrid-independent-h1/HYBRID_CUTOVER_DECISION.md
ARTIFACT_DIRECTORY = docs/evaluation/geometry/runs/hybrid-independent-h1/
CLASSIFICATION = BLOCKED_EXTERNAL_AUTHOR + H1_INTAKE_AND_SCENE3D_BOUNDARY_HARDENING (0 live provider calls; product unchanged at d331e75b, frozen candidate 180db769, 118 files 276fc548… MATCH, DEFAULT_MODE = LLM_ONLY, HYBRID_ROUTE_MODE = off, CACHE_VERSION = 131, frontend/** untouched; C27 publication safety verified main..HEAD scanned=1342 messages=194 violations=0 PASS) — completes self-contained clean authoring package (H1_AUTHORING_HANDOFF.md + h1-corpus-template.json), 10-gate H-1 intake verification in score_independent_holdout_equivalence.py (7ada8a06; 7 solid families and 5 question groups >= 3 SERVE cases each, bidirectional P1 semantic_annotations validation, oracle derivation verification status, paired comparison table renderer; 9/9 pytest PASS), and Scene3D contract boundary + planner composition + clarification + 2x2 paired matrix audit in run_paired_route_evaluation.py (8af7ca1f; 18/18 + 54/54 pytest PASS); EXECUTION_GATE_STATUS = BLOCKED_EXTERNAL_AUTHOR; H1_AUTHORING_INDEPENDENCE = NOT_ESTABLISHED; H1_MEASUREMENT = NOT_MEASURED; PAIRED_LIVE_EVALUATION_COMPLETE = NO; PEDAGOGICAL_HUMAN_VALIDATION = NOT_EVALUATED; HYBRID_CUTOVER_BLOCKED; LEGACY_REMOVAL_BLOCKED
VERIFICATION = HYBRID_CUTOVER_DECISION.md; H1_AUTHORING_HANDOFF.md; h1-corpus-template.json; H1_PREREGISTRATION.md; H1_CORPUS_INTEGRITY.json; PAIRED_LIVE_BUDGET_PROPOSAL.md; publication-safety-receipt.json; paired-live-owner-approval.template.json; c26-three-tier-verification.json; run.json; README.md
CODE_COMMIT = d331e75b5bbf15722eca77c54e398173eefec98d (product unchanged; evaluation scripts/tests/docs only)
CANDIDATE_COMMIT = 180db769
MODEL_REQUEST_COUNT = 0
CORRECTS = NONE
CORRECTED_BY = NONE

## CONTINUATION_ID = HYBRID_MASTER_FINAL_BACKEND_PRODUCT_COMPLETION

REPORT = docs/evaluation/geometry/runs/hybrid-master-backend-replacement/ALGOSIM_FINAL_BACKEND_PRODUCT_REPORT.md
ARTIFACT_DIRECTORY = docs/evaluation/geometry/runs/hybrid-master-backend-replacement/
CLASSIFICATION = FUNCTIONAL_BACKEND_COMPLETE + OFFLINE_DETERMINISTIC_FIXTURE_TEST + CAPTURED_WIRE_REGRESSION_SEPARATED_FROM_LIVE (0 new live provider calls; NOT INDEPENDENTLY_VALIDATED; NOT PRODUCTION_CUTOVER_APPROVED; H-1 remains BLOCKED_EXTERNAL_AUTHOR; PEDAGOGICAL_HUMAN_VALIDATION = NOT_EVALUATED) — adds deterministic 0-LLM construction_continuity.py (backward-compatible Scene3D step enrichment with step_id, coordinate_frame_id = canonical_chart_v1, depends_on, preconditions, created_ids/reused_ids/highlighted_ids/retired_ids, verification_refs, and 5-part pedagogical step_summary + fail-closed SCENE_BUILD_FAILED continuity validator across 7 discontinuity classes), cleans curved-solid O.O'/S.O/O_sphere_O and compose_quantity learner strings and wires MAT_RANG_BUOC into prefer_declared_plane_names / _vai_mat_cat without leaking auxiliary feet in function_route.py, canonicalizes verbatim-grounded simulation_goals[*].vertex/point -> target_refs in typed_fact_next_extraction.py (4/4 provider surface fingerprints unchanged), enforces unsupported-over-ambiguous refusal precedence in typed_fact_next_bridge.py (R1-F03 OUT_OF_SCOPE), and adds 'điểm chính giữa' + 'đi qua/nối' Source Gate parity in registry.py (geometry-functions/33); C26 70-case captured wire replay 40/41 (97.56%) positive served exact (K-1 10/10, S-2 17/18, R-1 13/13), 29/29 negative refused, 0 wrong-served, 0 continuity violations; R-1 gold replay 18/18 (r1-live-pilot-gold-replay-final.jsonl); Wave 3 72/72 + 72/72 (0 wrong-served); 41/41 preview fixtures regenerated (fixtures-adapter-2-construction-continuity); sequential 140-run perf p50 = 75.17 ms, p95 = 222.64 ms, peak 1.69 MB; product d6a53dc6, frozen candidate 017bfb9f (119 files b33629d10b9673e1…), DEFAULT_MODE = LLM_ONLY, HYBRID_ROUTE_MODE = off, CACHE_VERSION = 131, frontend/** untouched; clean detached Full T3 FULL_PRODUCT_GATE_PASS (16749 pytest, 1502 vitest, full-t3-017bfb9f.json)
VERIFICATION = ALGOSIM_FINAL_BACKEND_PRODUCT_REPORT.md; full-t3-017bfb9f.json; r1-live-pilot-gold-replay-final.jsonl; fixtures-adapter-2-construction-continuity/manifest.json; k1-owner-approval.template.json; s2-owner-approval.template.json; r1-owner-approval.template.json; ../hybrid-master-final-backend-product/frozen-evaluation-candidate.json; ../hybrid-master-final-backend-product/candidate_divergence.json
CODE_COMMIT = d6a53dc6d11273f297b7029f0db07476cd81dcfb
CANDIDATE_COMMIT = 017bfb9f
MODEL_REQUEST_COUNT = 0
CORRECTS = HYBRID_MASTER_C26_LIVE_EXTRACTION_RETEST (candidate divergence chain hybrid-live-extraction-retest/candidate_divergence.json -> hybrid-master-final-backend-product/candidate_divergence.json and pilot approval template measured_system rebound to b33629d10b9673e1 -> blobs 6d7755a3 / 590a3c9d / 44d4bc1d; C26 live receipts and reports unchanged)
CORRECTED_BY = FINAL_HYBRID_ARCHITECTURE_CUTOVER (Owner-directed default production cutover to Hybrid /4, LLM_ONLY/Compiler-C/Adapter-3 retirement, CACHE_VERSION 131 -> 132, candidate divergence chain hybrid-master-final-backend-product/candidate_divergence.json -> hybrid-master-backend-replacement/candidate_divergence.json, prior candidate 017bfb9f preserved in frozen-evaluation-candidate-017bfb9f.json, templates rebound to 1cf8225c / 7200a3bc / a81f822c; C21-C28 and final-backend-product receipts preserved byte-for-byte)

## CONTINUATION_ID = FINAL_HYBRID_ARCHITECTURE_CUTOVER

REPORT = docs/evaluation/geometry/runs/hybrid-master-backend-replacement/ALGOSIM_HYBRID_CUTOVER_FINAL_REPORT.md
ARTIFACT_DIRECTORY = docs/evaluation/geometry/runs/hybrid-master-backend-replacement/
CLASSIFICATION = OWNER_DIRECTED_DEFAULT_ARCHITECTURE_CUTOVER + OFFLINE_FULL_PRODUCT_VERIFICATION (0 live provider calls; HYBRID_DEFAULT_CUTOVER_COMPLETE = YES; LEGACY_EXECUTION_RETIRED = YES; LEGACY_FULLY_RETIRED = NO; PRODUCTION_DEPLOYMENT_VERIFIED = NO; INDEPENDENT_H1_VALIDATION = NOT_MEASURED; NEW_LIVE_SMOKE_NOT_MEASURED) — replaces POST /api/analyze default route with Hybrid /4 (HYBRID_ROUTE_MODE = live default, staging-replay for dev/test, ALLOW_LIVE_AI=0 kill-switch, 503 INVALID_HYBRID_ROUTE_MODE on off/unknown, zero fallback to LLM_ONLY), retires 18 LEGACY_ONLY product files (pipeline.py, adapter3_simulation.py, geometry_compiler/*, 10 legacy .md skills) + 54 legacy scripts + 91 legacy tests while preserving transcribe.md, semantic_program/route.py (COMPATIBILITY_REQUIRED), exact geometry kernel, Scene3D, construction continuity, auth, classroom, and persistence (frontend/** untouched in cutover); bumps CACHE_VERSION = 132 (ROUTE_D_CACHE_POLICY = 132:route-d); pre-cutover rollback tag pre-hybrid-cutover-f986e897 (f986e897bd266d06d4a9c5fa78c05463b7b247bf); product 52205f45, frozen candidate f5f2c147 (102 measured files 765487a4b48e7d52…); clean detached Full T3 FULL_PRODUCT_GATE_PASS (13762 pytest, 1502 vitest, build PASS, demo 5/5, crash 6/6, full-t3-f5f2c147.json); integrated onto main via --no-ff merge dacd7f5e (dacd7f5ecb104908bfc2f8a327868a0b032e9f0c) and verified on main; publication safety range origin/main..HEAD PASS (0 violations)
VERIFICATION = ALGOSIM_HYBRID_CUTOVER_FINAL_REPORT.md; full-t3-f5f2c147.json; candidate_divergence.json; frozen-evaluation-candidate-017bfb9f.json; k1-owner-approval.template.json; s2-owner-approval.template.json; r1-owner-approval.template.json
CODE_COMMIT = 52205f45fb66966de7d5b471d471c92d1ea2ac91
CANDIDATE_COMMIT = f5f2c147
MODEL_REQUEST_COUNT = 0
CORRECTS = HYBRID_MASTER_FINAL_BACKEND_PRODUCT_COMPLETION (default routing, retired legacy modules, CACHE_VERSION 132, candidate identity f5f2c147 / 765487a4b48e7d52…, and template blobs 1cf8225c / 7200a3bc / a81f822c; prior candidate 017bfb9f preserved in frozen-evaluation-candidate-017bfb9f.json)
CORRECTED_BY = NONE

## WAVE_ID = ALGOSIM_W4_END_TO_END_GEOMETRY_AND_PEDAGOGICAL_SIMULATION

REPORT = docs/evaluation/geometry/runs/geometry-generalization-and-pedagogical-construction/report.md
ARTIFACT_DIRECTORY = docs/evaluation/geometry/runs/geometry-generalization-and-pedagogical-construction/
CLASSIFICATION = DEVELOPMENT_SECURITY_REGRESSION + POST_FEEDBACK_DEVELOPMENT_REGRESSION (Wave 3, not blind); research branch research/w4-geometry-pedagogy from main e5dc3d28; Wave 3 50 -> 67/72 served-correct, 72/72 negatives, 0 wrong-served; locked 96/96; certified section-edge "why" + keyboard steps; CACHE 131; candidate 182a7785 (118 files 54b5b565…); Full T3 FULL_PRODUCT_GATE_PASS at 25028584; publication BLOCKED on one pending synthetic-key exception (Owner decision)
CODE_COMMIT = 61ade29e
VERIFICATION = preregistration.md; red-baseline.json; green1.json; regression-green3.json; dev-corpus/; capability-matrix.md; architecture-audit.md; pre-freeze-review.md; pedagogy-rubric.md; pedagogy-metrics.json; ui-evidence/; tiers.json; full-t3.json; frozen-evaluation-candidate.json; candidate_divergence.json; publication-assessment.md; fixtures-adapter-2-section-justification/; final-review.md; final-review/; handoff.md
MODEL_REQUEST_COUNT = 0
CORRECTS = HYBRID_V2_W3_F2_F7_NARROW_RECOVERY_AND_FINAL_SAFETY_PREPARATION (candidate divergence chain; preview fixture bundle superseded, kept unchanged)
CORRECTED_BY = NONE

## CONTINUATION_ID = HYBRID_V2_W3_F2_AUTONOMOUS_INTEGRATION

REPORT = docs/evaluation/geometry/runs/hybrid-v2-w3-f2-ratio-projection-language-grounding/integration/report.md
ARTIFACT_DIRECTORY = docs/evaluation/geometry/runs/hybrid-v2-w3-f2-ratio-projection-language-grounding/integration/
CLASSIFICATION = INTEGRATION_VERIFICATION; REMOTE_VERIFIED first push 4d304992; scoped Owner publication supersession; technical candidate unchanged; closure.json records cleanup, report gives final documentation-tip read-back location
VERIFICATION = publication-comparison.json; key-vector-verification.json; verification.json; closure.json; run.json; workflow-proposal.md
CODE_COMMIT = dd17fbfb8616c9b7ac325aa91c4dfec92577c64a
CANDIDATE_COMMIT = 4e7fe91d8990d4ef2856204d2b8aaa652f41ea24
MODEL_REQUEST_COUNT = 0
CORRECTS = living status docs that still described W3-F2 as not on main after local fast-forward; policy supersession is recorded separately, not a rewrite of research evidence
CORRECTED_BY = NONE


## CONTINUATION_ID = HYBRID_V2_W3_F2_F7_NARROW_RECOVERY_AND_FINAL_SAFETY_PREPARATION

REPORT = docs/evaluation/geometry/runs/hybrid-v2-w3-f2-ratio-projection-language-grounding/closed-input-contract/cic-d1-contract-recovery/target-grammar-identity-recovery/f7-narrow-recovery/final-handoff.md
ARTIFACT_DIRECTORY = docs/evaluation/geometry/runs/hybrid-v2-w3-f2-ratio-projection-language-grounding/closed-input-contract/cic-d1-contract-recovery/target-grammar-identity-recovery/f7-narrow-recovery/
CLASSIFICATION = DEVELOPMENT_SECURITY_REGRESSION; continuation, no new wave; READY_FOR_OWNER_REVIEW (not merged); F7 fixed (typed BRIDGE_UNSUPPORTED_MEASUREMENT); R1/R2 TEST_GAP_CLOSED; R3 deferred minor; Gates A–D PASS; publication: exactly two Owner-written exceptions (1490e3cd logs), range scan PASS; Wave 3 replay 50/72 · 72/72 · 62/72 · 0 wrong-served, 0 transitions; T1/T2 PASS, T0 pre-freeze FAIL only on 11 identity nodes; candidate 4e7fe91d (product dd17fbfb, 118 files c4fb8613…); Full T3 FULL_PRODUCT_GATE_PASS; independent final review READY (0 MAJOR)
CODE_COMMIT = dd17fbfb8616c9b7ac325aa91c4dfec92577c64a
CANDIDATE_COMMIT = 4e7fe91d8990d4ef2856204d2b8aaa652f41ea24
VERIFICATION = final-handoff.md; final-review.md; final-review/; full-t3.json; frozen-evaluation-candidate.json; publication-approval-receipt.json; technical-checkpoint.md; publication-exception-verification.json; publication-resolution-proposal.md; wave3-post-feedback-regression.json; tiers.json; root-cause.md; registration.json; registration-layer2.json; amendment.md; red.json; red-amended.json; green.json; gate-a.json; gate-b.json; gate-c.json; probes203.json; gate-d.json; freeze-cause-current.json; publication-assessment.md; independent-review.md; independent-review/
MODEL_REQUEST_COUNT = 0
CORRECTS = HYBRID_V2_W3_F2_TARGET_GRAMMAR_AND_CANONICAL_IDENTITY_RECOVERY (F7 limitation; R1/R2 test gaps; 8 F7 control cells re-pinned from internal error to typed capability refusal)
CORRECTED_BY = NONE (own layers: amendment.md, registration-layer2.json)

## CONTINUATION_ID = HYBRID_V2_W3_F2_TARGET_GRAMMAR_AND_CANONICAL_IDENTITY_RECOVERY

REPORT = docs/evaluation/geometry/runs/hybrid-v2-w3-f2-ratio-projection-language-grounding/closed-input-contract/cic-d1-contract-recovery/target-grammar-identity-recovery/technical-checks.md
ARTIFACT_DIRECTORY = docs/evaluation/geometry/runs/hybrid-v2-w3-f2-ratio-projection-language-grounding/closed-input-contract/cic-d1-contract-recovery/target-grammar-identity-recovery/
CLASSIFICATION = DEVELOPMENT_SECURITY_REGRESSION; continuation of CIC-D1, no new wave; NOT_READY; F1/F2 targeted GREEN; Gate D PRE_FREEZE_COMPATIBILITY_PASS; independent pre-freeze review READY for that gate (0 MAJOR, 3 MINOR fail-closed); no freeze/T3; publication BLOCKED_PENDING_OWNER_DECISION; F7 prism internal error unresolved.
VERIFICATION = registration.json; red.json; green.json; mutation-results.json; probes203.json; gate-a.json; gate-b.json; gate-c.json; locked-v2.json; publication-risk.json; gate-d.json; clean-compatibility-supplement.json; s8-proof-current.json; historical-integrity-after.json; pre-freeze-review.md; pre-freeze-review/; handoff.md
MODEL_REQUEST_COUNT = 0
CORRECTS = HYBRID_V2_W3_F2_CIC_D1_LOCKED_CONTRACT_RECOVERY (F1/F2 and F3–F11 correction layer); historical closed-input-contract/operand-grammar.md is superseded by architecture/TYPEDFACT_NEXT_ADAPTER3_CONTRACT.md §5
CORRECTED_BY = HYBRID_V2_W3_F2_F7_NARROW_RECOVERY_AND_FINAL_SAFETY_PREPARATION (F7, R1/R2, final verification)

## WAVE_ID = HYBRID_V2_W3_F2_CIC_D1_LOCKED_CONTRACT_RECOVERY

REPORT = docs/evaluation/geometry/runs/hybrid-v2-w3-f2-ratio-projection-language-grounding/closed-input-contract/cic-d1-contract-recovery/report.md
ARTIFACT_DIRECTORY = docs/evaluation/geometry/runs/hybrid-v2-w3-f2-ratio-projection-language-grounding/closed-input-contract/cic-d1-contract-recovery/
CLASSIFICATION = DEVELOPMENT_SECURITY_REGRESSION; NOT_READY; Gates A–C PASS; D PRE_FREEZE_COMPATIBILITY_PASS + publication BLOCKED; pre-freeze review F1/F2 MAJOR; no freeze/T3.
CODE_COMMIT = 717f8b2b1d284e3894af65190b13ba3619d5aff0
VERIFICATION = registration.json; red.json; green.json; n2-ownership-proof.json; mutation-results.json; gate-a.json; gate-b.json; gate-c.json; gate-d.json; pre-freeze-review.md; pre-freeze-review/
MODEL_REQUEST_COUNT = 0
CORRECTS = HYBRID_V2_W3_F2_CLOSED_INPUT_CONTRACT_SOURCE_GRAMMAR_ADJUDICATION (CIC-D1); closed-input-contract/operand-grammar.md (scope keys beside operands, superseded — corrections.md)
CORRECTED_BY = HYBRID_V2_W3_F2_TARGET_GRAMMAR_AND_CANONICAL_IDENTITY_RECOVERY (continuation; historical own corrections.md retained)

## WAVE_ID = HYBRID_V2_W3_F2_CLOSED_INPUT_CONTRACT_SOURCE_GRAMMAR_ADJUDICATION

REPORT = docs/evaluation/geometry/runs/hybrid-v2-w3-f2-ratio-projection-language-grounding/closed-input-contract/source-grammar-adjudication/report.md
ARTIFACT_DIRECTORY = docs/evaluation/geometry/runs/hybrid-v2-w3-f2-ratio-projection-language-grounding/closed-input-contract/source-grammar-adjudication/
CLASSIFICATION = DEVELOPMENT_SECURITY_REGRESSION; NOT_READY; Gate A v2 acceptance PASS (635/0), source-grammar diagnostics PENDING (4, separate); Gate C 96/96; Gate D FAIL (CIC-D1 MAJOR, locked V2 distance target8).
CODE_COMMIT = 4b361c47ce484a95416ea336b1bdfb264138a005 (verbatim checkpoint); tests 39cad680f593de0f4eba7dd2c0b3249d0f84d96b
VERIFICATION = acceptance-manifest.json; qualification-*.json; gate-a-v2.json; gate-d-stop.json; gate-d-full-backend-pytest.log
MODEL_REQUEST_COUNT = 0
CORRECTS = HYBRID_V2_W3_F2_CLOSED_INPUT_CONTRACT_AND_LEGACY_OWNERSHIP_SAFETY (acceptance manifest v1 → v2 by Owner adjudication; v1 receipts unchanged)
CORRECTED_BY = HYBRID_V2_W3_F2_CIC_D1_LOCKED_CONTRACT_RECOVERY (CIC-D1 fixed in 717f8b2b; NOT_READY)

## WAVE_ID = HYBRID_V2_W3_F2_CLOSED_INPUT_CONTRACT_AND_LEGACY_OWNERSHIP_SAFETY

REPORT = docs/evaluation/geometry/runs/hybrid-v2-w3-f2-ratio-projection-language-grounding/closed-input-contract/report.md
ARTIFACT_DIRECTORY = docs/evaluation/geometry/runs/hybrid-v2-w3-f2-ratio-projection-language-grounding/closed-input-contract/
CLASSIFICATION = DEVELOPMENT_SECURITY_REGRESSION; UNCOMMITTED_WIP; NOT_READY; Gate A FAIL (630 pass, 4 fail, 6 skipped); supplemental source-control qualification gap recorded; no later stages.
CODE_COMMIT = NONE_NEW (HEAD 5e44d5da; sandbox index.lock permission denied)
VERIFICATION = red.json; green.json; mutations.json; gates.json; coverage.json; schema-census-v3.json; stopped-product-probes.json; source-control-analysis.json; stop-verification.json; integrity.json
MODEL_REQUEST_COUNT = 0
CORRECTS = HYBRID_V2_W3_F2_SCOPE_CENSUS_CLOSURE_AND_HYPHENATED_ID_RECOVERY (partial input-surface extension; acceptance FAIL, not a completed correction)
CORRECTED_BY = HYBRID_V2_W3_F2_CLOSED_INPUT_CONTRACT_SOURCE_GRAMMAR_ADJUDICATION (acceptance manifest v2; NOT_READY)

## WAVE_ID = HYBRID_V2_W3_F2_SCOPE_CENSUS_CLOSURE_AND_HYPHENATED_ID_RECOVERY

REPORT = docs/evaluation/geometry/runs/hybrid-v2-w3-f2-ratio-projection-language-grounding/unified-solid-scope-closure/report.md
ARTIFACT_DIRECTORY = docs/evaluation/geometry/runs/hybrid-v2-w3-f2-ratio-projection-language-grounding/unified-solid-scope-closure/
CLASSIFICATION = POST_FEEDBACK_DEVELOPMENT_REGRESSION; NOT_READY; F1–F7 closed, Gates A–D PASS on the registered scope (locked 96/96, compatibility 875/0, fixtures 41/41, cache 130, previous reviewer's 117 probes clean); pre-freeze adversarial review found pre-existing MAJOR N1–N4; no freeze, replay, T0–T2 or Full T3.
CODE_COMMIT = 959e23a6fff0b9c9d363fca378c8617cd72fd36c, 1262fbd5b1d70237e82e9ee2dd724e3b0a0047a1 (not frozen); RED 38ddc2bc; F7 RED d352073a
VERIFICATION = schema-field-inventory.json; schema-field-inventory-v2.json; scope-entrypoint-coverage.json; red.json; red-f7.json; green.json; mutation-results.json; compatibility.json; gates.json; closure-review1-probes-final.out; pre-freeze-review.md; pre-freeze-review/
MODEL_REQUEST_COUNT = 0
CORRECTS = HYBRID_V2_W3_F2_UNIFIED_SOLID_SCOPE_VALIDATION (findings F1–F6 of unified-solid-scope/review.md; earlier files unchanged)
CORRECTED_BY = HYBRID_V2_W3_F2_CLOSED_INPUT_CONTRACT_AND_LEGACY_OWNERSHIP_SAFETY (closed-input-contract/report.md; partial, NOT_READY)

## WAVE_ID = HYBRID_V2_W3_F2_UNIFIED_SOLID_SCOPE_VALIDATION

REPORT = docs/evaluation/geometry/runs/hybrid-v2-w3-f2-ratio-projection-language-grounding/unified-solid-scope/report.md
ARTIFACT_DIRECTORY = docs/evaluation/geometry/runs/hybrid-v2-w3-f2-ratio-projection-language-grounding/unified-solid-scope/
CLASSIFICATION = POST_FEEDBACK_DEVELOPMENT_REGRESSION; NOT_READY; Gates B–D PASS, safety matrix 43/43, locked 96/96, Wave3 144 unchanged 0 wrong-served, T0–T2 executed, Full T3 PASS on candidate cd8de398; independent review: F1 false refusal of hyphenated solid ids (regression of this change) and F2–F4 pre-existing fail-open slots ⇒ Gate A FAIL.
CODE_COMMIT = 9772ea3750a84f76fbee1e83057e919a5ef63e50; preregistration/RED 82ebf401; freeze 2c84558d901134c78c3781f257047fe3ac09d7f2; divergence docs/evaluation/geometry/runs/hybrid-v2-w3-f2-unified-solid-scope/candidate_divergence.json
VERIFICATION = solid-scope-census.md; solid-scope-entrypoint-matrix.json; red.json; green.json; mutations.json; gates.json; compatibility.json; wave3-post-feedback-regression.json; tiers.json; full-t3/receipt.json; review.md; review/
MODEL_REQUEST_COUNT = 0
CORRECTS = HYBRID_V2_W3_F2_ADAPTER3_SEMANTIC_FALLBACK_SAFETY_HARDENING (review-solid-scope.md findings; earlier files unchanged)
CORRECTED_BY = HYBRID_V2_W3_F2_SCOPE_CENSUS_CLOSURE_AND_HYPHENATED_ID_RECOVERY (unified-solid-scope-closure/report.md)

## WAVE_ID = HYBRID_V2_W3_F2_ADAPTER3_SEMANTIC_FALLBACK_SAFETY_HARDENING

REPORT = docs/evaluation/geometry/runs/hybrid-v2-w3-f2-ratio-projection-language-grounding/solid-scope-recovery-report.md
ARTIFACT_DIRECTORY = docs/evaluation/geometry/runs/hybrid-v2-w3-f2-ratio-projection-language-grounding/
CLASSIFICATION = POST_FEEDBACK_DEVELOPMENT_REGRESSION; NOT_READY; Gates A–D PASS on product c4d7b759, locked 96/96, Wave3 144 0 wrong-served, Full T3 PASS on candidate 55bdd332; independent review then found three pre-existing MAJOR scope fail-open paths (Adapter4 distance/angle goal, Adapter3 curved route, ratio-goal solid_id) ⇒ Gate A FAIL. Codex pre-freeze T0 "PASS" was a --dry listing; real T0 exposed N006 and stale pins (fixed).
CODE_COMMIT = c4d7b759a9cb69ba5133dc8a05b10f45e7ff24ba (with 393864d1, f7dd5580, 11816921); candidate 55bdd332e3e1042f104fff350be573b295e33a8b
VERIFICATION = codex-to-claude-takeover.md; solid-scope-final-safety-gates.json; wave3-post-feedback-regression-after-solid-scope-final.json; verification/full-t3-solid-scope/receipt.json; verification/solid-scope-t0-impact-fail.log; review-solid-scope.md; verification/review-solid-scope-repro.txt
MODEL_REQUEST_COUNT = 0
CORRECTS = HYBRID_V2_W3_F2_PROVENANCE_SAFETY_RECOVERY (final-safety-gates.json Gate A and pre-freeze-tiers.json T0 claims; files unchanged)
CORRECTED_BY = HYBRID_V2_W3_F2_UNIFIED_SOLID_SCOPE_VALIDATION (unified-solid-scope/report.md)

## WAVE_ID = HYBRID_V2_W3_F2_PROVENANCE_SAFETY_RECOVERY

REPORT = docs/evaluation/geometry/runs/hybrid-v2-w3-f2-ratio-projection-language-grounding/final-report.md
ARTIFACT_DIRECTORY = docs/evaluation/geometry/runs/hybrid-v2-w3-f2-ratio-projection-language-grounding/
CLASSIFICATION = POST_FEEDBACK_DEVELOPMENT_SAFETY_REPRODUCTION; NOT_READY; Gate A FAIL: known-solid mismatch refused by Bridge/Adapter4 but Adapter3 falls back and serves; valid control serves; baseline also reproduces. Original NEG08/23 and canonical variants now refuse. Projection metric witnesses and original topology refusal provisional, no independent closure. No full Wave3 replay, new freeze or T2/T3.
CODE_COMMIT = d9498f832d1c8379c6c2ce76858420ff14205b2f (WIP); recovery preregistration d2dec655c7de1eb40adb6ff16d297e3631ad0d67
VERIFICATION = results/scope-repair-after.json; results/incidence-repair-after.json; results/tamper-retest-after.json; verification/adapter3-baseline-scope-reproduction.json; verification/safety-recovery.json; verification/tiers-after-recovery.json; review-safety-recovery.md; correction-addendum.md; final-handoff.md
MODEL_REQUEST_COUNT = 0
CORRECTS = HYBRID_V2_W3_F2_RATIO_PROJECTION_LANGUAGE_GROUNDING (append-only recovery; original failed receipts unchanged; expanded provenance validation remains blocked by Adapter3 semantics)
CORRECTED_BY = HYBRID_V2_W3_F2_ADAPTER3_SEMANTIC_FALLBACK_SAFETY_HARDENING (same run, solid-scope-recovery-report.md)

## WAVE_ID = HYBRID_V2_W3_F2_RATIO_PROJECTION_LANGUAGE_GROUNDING

REPORT = docs/evaluation/geometry/runs/hybrid-v2-w3-f2-ratio-projection-language-grounding/report.md
ARTIFACT_DIRECTORY = docs/evaluation/geometry/runs/hybrid-v2-w3-f2-ratio-projection-language-grounding/
CLASSIFICATION = PRODUCT_REPAIR_DEVELOPMENT_EVALUATION; NOT_READY; Owner safety stop §15; authored ratio24/24, projection26/26, isolated1/1, historical20/21 served-correct; 22/24 negative refused, 21/24 locked reason match, 2 WRONG_SERVED from lost premise solid scope; no new frozen candidate or Full T3
CODE_COMMIT = e9d5a9d73064a15b7702eb32c008835bc99fba6d (WIP, not approved); preregistration 90f58c4c6de102d58d971e890347e59f4bdc7bda; baseline main 996f114b3480efe1b0d075dd4342530aaa12ddae
VERIFICATION = verification/preregistration.json; results/red-before.json; results/green-after.json (FAILED safety gate); results/tamper-results.json; verification/stop-condition.json; verification/baseline-foreign-scope-reproduction.json; verification/scope-and-evidence.json; verification/tiers.json; review.md; takeover.md
MODEL_REQUEST_COUNT = 0
CORRECTS = NONE
CORRECTED_BY = HYBRID_V2_W3_F2_PROVENANCE_SAFETY_RECOVERY (same-run correction-addendum.md; original measurements unchanged)

## WAVE_ID = HYBRID_V2_W3_F1_CROSS_SENTENCE_PLANE_GROUNDING

REPORT = docs/evaluation/geometry/runs/hybrid-v2-w3-f1-cross-sentence-plane-grounding/report.md
ARTIFACT_DIRECTORY = docs/evaluation/geometry/runs/hybrid-v2-w3-f1-cross-sentence-plane-grounding/
CLASSIFICATION = PRODUCT_REPAIR_WITH_POST_FEEDBACK_DEVELOPMENT_REGRESSION; INTEGRATED_ON_MAIN under Owner GO; FULL_PRODUCT_GATE_PASS at b02b2c42 (12592 backend / 1417 frontend, freeze MATCH 918d3404…); independent review APPROVED_NO_FINDINGS (0 BLOCKER, 0 MAJOR, 0 MINOR, 0 NIT)
CODE_COMMIT = a609c4871a75426db52eb8b7a7be8ba3460fcf8c; T3 candidate b02b2c422e4049dc6ff0a94996f335424e7b02b9; freeze 918d3404ac60e81d62c75f6bfb7067ea25a4e27c197e3584075edef42e441f72
VERIFICATION = results/red-before.json; results/green-after.json (mandatory_negative_tamper_20); results/wave3-post-feedback-regression.json; verification/tiers.json; verification/full-t3/receipt.json; review.md; handoff.md; handoff-correction.md; verification/handoff-correction.json; verification/full-t3/original-log.gz
MODEL_REQUEST_COUNT = 0
CONTINUES = HYBRID_V2_W2_M5_POSTMERGE_CASE_IDENTITY_ADJUDICATION (main e137623c; historical Independent Vietnamese Geometry Holdout Wave 3 preserved untouched at 0943f0ee)
CORRECTS = NONE
CORRECTED_BY = docs/evaluation/geometry/runs/hybrid-v2-w3-f1-cross-sentence-plane-grounding/handoff-correction.md

## WAVE_ID = HYBRID_V2_INDEPENDENT_VIETNAMESE_GEOMETRY_HOLDOUT_WAVE3

REPORT = docs/evaluation/geometry/runs/hybrid-v2-independent-vietnamese-geometry-holdout-wave3/report.md
ARTIFACT_DIRECTORY = docs/evaluation/geometry/runs/hybrid-v2-independent-vietnamese-geometry-holdout-wave3/
CLASSIFICATION = INDEPENDENT_BLIND_HOLDOUT_WAVE3_ONE_SHOT; INDEPENDENT_HOLDOUT_WAVE3_EXECUTED (AI_CURATED_PROCEDURAL_INDEPENDENCE); 20/72 positive SERVED_CORRECT (12/54 Category B, 8/18 Category A, 20/48 single-question section_only+area_only, 20/20 exact oracle agreement among served, 20/20 downstream Planner/17->Engine/14->Adapter/4 success given Source Gate pass, 0 W2-M4 radical overflow, 0 W2-M5 Category A Adapter /4 false refusals); 52/72 positive FALSE_REFUSAL (100% in SOURCE_GROUNDING across W3-F1..W3-F5); 72/72 negative REFUSED (60/72 reason agreement); 0/144 WRONG_SERVED; 20/20 Track C Scene3D clean; independent review APPROVED_NO_FINDINGS
CODE_COMMIT = 73ca8d92e74059680ce53b99692af396df37a2f8; T3 candidate b61f16995dfbe0110a639a2127d0fb5a9c3afde0; baseline main e137623c4f674135a8d7884b78614c132eb78085; freeze 1170ca163529dd40b57f4058826db92a6433359546aa2ad718712f38a538c10d (MATCH, 118 files)
VERIFICATION = holdout-manifest.json; verification/scorer-qualification-receipt.json (24/24 suites, 10/10 mutations killed before corpus creation at 53cba0c8); verification/independence-audit.json; verification/deduplication-audit.json; verification/independent-oracle-review.json; results/scored-run-1/summary.json; results/scored-run-1/track-a.json; results/scored-run-1/track-b.json; results/statistical-summary.json; results/diagnostics.json; review.md; run.json
MODEL_REQUEST_COUNT = 0
CONTINUES = HYBRID_V2_W2_M5_POSTMERGE_CASE_IDENTITY_ADJUDICATION
CORRECTS = NONE
CORRECTED_BY = NONE

## WAVE_ID = HYBRID_V2_W2_M5_POSTMERGE_CASE_IDENTITY_ADJUDICATION

REPORT = docs/evaluation/geometry/runs/hybrid-v2-w2-m5-adapter4-category-a-identity-repair/correction-addendum.md
ARTIFACT_DIRECTORY = docs/evaluation/geometry/runs/hybrid-v2-w2-m5-adapter4-category-a-identity-repair/
CLASSIFICATION = POSTMERGE_EVIDENCE_ADJUDICATION; EVIDENCE_CORRECTION_REQUIRED (product_regression_found = false); product unchanged at 73ca8d92 / T3 candidate b61f1699 / main 2c42f6cf (freeze MATCH 1170ca16…); independent review APPROVED_NO_FINDINGS
CODE_COMMIT = 73ca8d92e74059680ce53b99692af396df37a2f8; T3 candidate b61f16995dfbe0110a639a2127d0fb5a9c3afde0; main 2c42f6cf23ddde89cc752e0ee6dfec6e4e230d3b; freeze 1170ca163529dd40b57f4058826db92a6433359546aa2ad718712f38a538c10d
VERIFICATION = results/postmerge-case-identity-adjudication.json; tools/adjudicate_postmerge_case_identity.py; correction-addendum.md; review-postmerge-adjudication.md; verification/full-t3/receipt.json
MODEL_REQUEST_COUNT = 0
CONTINUES = HYBRID_V2_W2_M5_ADAPTER4_CATEGORY_A_IDENTITY_REPAIR
CORRECTS = HYBRID_V2_W2_M5_ADAPTER4_CATEGORY_A_IDENTITY_REPAIR (additive correction of narrative prose W2-M5-DOC-1..4 in report.md, handoff.md, baseline-audit.md and post-merge conversational errata POSTMERGE-CHAT-1..5; confirms W2-A07 right triangular prism ABC.A'B'C' section MA'N cycle [M, A', N] area_squared = 1875/8 answer 25√6/4, W2-A10 cuboid ABCD.A'B'C'D' section by (Q) cycle [I, A', I2, I1] area_squared = 504, scorer bug at evaluate_holdout_wave2.py:184 on W2-A10 only, and Wave 2 corpus 96 = 36 Cat B + 12 Cat A + 48 Neg; original report.md and machine JSON bytes at 2c42f6cf preserved unchanged)
CORRECTED_BY = NONE

## WAVE_ID = HYBRID_V2_W2_M5_ADAPTER4_CATEGORY_A_IDENTITY_REPAIR

REPORT = docs/evaluation/geometry/runs/hybrid-v2-w2-m5-adapter4-category-a-identity-repair/report.md
ARTIFACT_DIRECTORY = docs/evaluation/geometry/runs/hybrid-v2-w2-m5-adapter4-category-a-identity-repair/
CLASSIFICATION = POST_FEEDBACK_DEVELOPMENT_REGRESSION; INTEGRATED_ON_MAIN at 2c42f6cf; FULL_PRODUCT_GATE_PASS at b61f1699 (12569 backend / 1417 frontend, freeze MATCH); independent review APPROVED_NO_FINDINGS (0 BLOCKER, 0 MAJOR, 0 MINOR, 0 NIT)
CODE_COMMIT = 73ca8d92e74059680ce53b99692af396df37a2f8; T3 candidate b61f16995dfbe0110a639a2127d0fb5a9c3afde0; freeze 1170ca163529dd40b57f4058826db92a6433359546aa2ad718712f38a538c10d
VERIFICATION = results/red-before.json; results/green-after.json; results/tamper-results.json; results/wave2-post-feedback-regression.json; results/w2-a10-scorer-adjudication-receipt.json; results/postmerge-case-identity-adjudication.json; verification/tiers.json; verification/full-t3/receipt.json; review.md; correction-addendum.md; review-postmerge-adjudication.md
MODEL_REQUEST_COUNT = 0
CONTINUES = HYBRID_V2_W2_M4_EXACT_RADICAL_NORMALIZATION
CORRECTS = NONE
CORRECTED_BY = HYBRID_V2_W2_M5_POSTMERGE_CASE_IDENTITY_ADJUDICATION (additive correction-addendum.md for W2-M5-DOC-1..4 and post-merge conversational summary errata POSTMERGE-CHAT-1..5; original report.md and machine JSON bytes at 2c42f6cf preserved unchanged)

## WAVE_ID = HYBRID_V2_W2_M4_PREMERGE_EVIDENCE_RECONCILIATION

REPORT = docs/evaluation/geometry/runs/hybrid-v2-w2-m4-exact-radical-normalization/correction-addendum.md
ARTIFACT_DIRECTORY = docs/evaluation/geometry/runs/hybrid-v2-w2-m4-exact-radical-normalization/
CLASSIFICATION = PREMERGE_EVIDENCE_RECONCILIATION; PREMERGE_EVIDENCE_RECONCILED_READY_FOR_OWNER_GO; product unchanged at 051224ee / T3 candidate 1e0c8db6 (freeze MATCH 8b94a5aa…); independent review APPROVED_NO_FINDINGS
CODE_COMMIT = 051224ee2740cbf5d55dd94633503db1f0050ada; T3 candidate 1e0c8db668bbe110f343a8a67cdeca465008c188; freeze 8b94a5aa4a986e312ef423492b332bf25378868f6c9578767ba2ee7003c18369
VERIFICATION = results/premerge-evidence-reconciliation.json; tools/reconcile_premerge_evidence.py; correction-addendum.md; review-reconciliation.md; verification/full-t3/receipt.json
MODEL_REQUEST_COUNT = 0
CONTINUES = HYBRID_V2_W2_M4_EXACT_RADICAL_NORMALIZATION
CORRECTS = HYBRID_V2_W2_M4_EXACT_RADICAL_NORMALIZATION (additive correction of narrative counts W2-M4-DOC-1..5 in report.md, architecture-decision.md, baseline-audit.md, plan.md; confirms W2-A04 area_squared = 253125000/485809 and area = 11250*sqrt(2)/697 across oracle, product and independent Fraction recomputation; original report.md and machine JSON bytes at e78ecfe7 preserved unchanged)
CORRECTED_BY = NONE

## WAVE_ID = HYBRID_V2_W2_M4_EXACT_RADICAL_NORMALIZATION

REPORT = docs/evaluation/geometry/runs/hybrid-v2-w2-m4-exact-radical-normalization/report.md
ARTIFACT_DIRECTORY = docs/evaluation/geometry/runs/hybrid-v2-w2-m4-exact-radical-normalization/
CLASSIFICATION = POST_FEEDBACK_DEVELOPMENT_REGRESSION; PREMERGE_EVIDENCE_RECONCILED_READY_FOR_OWNER_GO; FULL_PRODUCT_GATE_PASS at 1e0c8db6 (12552 backend / 1417 frontend, freeze MATCH); independent review APPROVED_NO_FINDINGS (0 BLOCKER, 0 MAJOR, 0 MINOR, 0 NIT)
CODE_COMMIT = 051224ee2740cbf5d55dd94633503db1f0050ada; T3 candidate 1e0c8db668bbe110f343a8a67cdeca465008c188; freeze 8b94a5aa4a986e312ef423492b332bf25378868f6c9578767ba2ee7003c18369
VERIFICATION = results/red-before.json; results/green-after.json; results/source-gate-regression.json; results/wave2-post-feedback-regression.json; results/premerge-evidence-reconciliation.json; verification/tiers.json; verification/full-t3/receipt.json; review.md; correction-addendum.md; review-reconciliation.md
MODEL_REQUEST_COUNT = 0
CONTINUES = HYBRID_V2_WAVE2_SOURCE_GATE_LANGUAGE_GENERALIZATION
CORRECTS = HYBRID_V2_WAVE2_SOURCE_GATE_LANGUAGE_GENERALIZATION (closes ACCEPTANCE-1 on DEV-1-3 and W2-M4 on W2-A04 via exact square-factor normalization in radical.py before enforcing MAX_RADICAND; parent wave bytes, test receipts and historical NOT_READY verdict preserved unchanged)
CORRECTED_BY = HYBRID_V2_W2_M4_PREMERGE_EVIDENCE_RECONCILIATION (additive correction-addendum.md for W2-M4-DOC-1..5 and W2-A04 conversational summary erratum; original report.md and machine JSON bytes at e78ecfe7 preserved unchanged)

## WAVE_ID = HYBRID_V2_WAVE2_SOURCE_GATE_LANGUAGE_GENERALIZATION

REPORT = docs/evaluation/geometry/runs/hybrid-v2-wave2-source-gate-language-generalization/report.md
ARTIFACT_DIRECTORY = docs/evaluation/geometry/runs/hybrid-v2-wave2-source-gate-language-generalization/
CLASSIFICATION = POST_FEEDBACK_DEVELOPMENT_REGRESSION; NOT_READY_ACCEPTANCE_GATE_FAILED; Full T3 FAIL (sole DEV-1-3 radical-cap failure), freeze MATCH; independent review one open MAJOR
CODE_COMMIT = c6f6b64bda6473c175a32a7875a9dd9831ae7c6d; T3 candidate b9e3d0966e14acb1d44f2f9c7cd7a3bf49ac54a9; freeze8baf3205006d097efdd21087b9d52e85625fa1263e9125b418cf658ccac18d25
VERIFICATION = results/red-before.json; results/green-after.json (raw); results/development-adjudication.json; results/wave2-post-feedback-regression.json; verification/tiers.json; review.md
MODEL_REQUEST_COUNT = 0
CORRECTS = HYBRID_V2_INDEPENDENT_VIETNAMESE_SECTION_HOLDOUT_WAVE2 (four narrative discrepancies; correction-layer.md and correction-addendum.md; original bytes and primary results unchanged)
CORRECTED_BY = HYBRID_V2_W2_M4_EXACT_RADICAL_NORMALIZATION (closes ACCEPTANCE-1 on DEV-1-3 and W2-M4 on W2-A04 in child branch; parent wave historical bytes and verdict preserved unchanged)

## WAVE_ID = HYBRID_V2_INDEPENDENT_VIETNAMESE_SECTION_HOLDOUT_WAVE2

REPORT = docs/evaluation/geometry/runs/hybrid-v2-wave2-source-gate-language-generalization/correction-layer.md
HISTORICAL_SOURCE = git commit ecdc26b012c8ce80d53524a98dc75cdcb020079d, docs/evaluation/geometry/runs/hybrid-v2-independent-vietnamese-section-holdout-wave2/ (retained research branch; not integrated into main)
CLASSIFICATION = INDEPENDENT_BLIND_HOLDOUT_WAVE2_ADJUDICATED: 5/48 positive served correct; 48/48 negatives refused; 0/96 genuine wrong-served
VERIFICATION = docs/evaluation/geometry/runs/hybrid-v2-wave2-source-gate-language-generalization/results/historical-integrity.json
MODEL_REQUEST_COUNT = 0
CORRECTED_BY = HYBRID_V2_WAVE2_SOURCE_GATE_LANGUAGE_GENERALIZATION (narrative Track B counts, handoff hash table, radical factorization and stratum counts only)

## WAVE_ID = ROOT_CONSOLIDATION

REPORT = docs/evaluation/geometry/runs/root-consolidation/ROOT_CONSOLIDATION_REPORT.md
ARTIFACT_DIRECTORY = docs/evaluation/geometry/runs/root-consolidation/
CLASSIFICATION = REPOSITORY_HYGIENE_ONLY; ROOT_MAIN_CLEAN_VERIFIED at b7b8358e; CLEAN_ROOT_MAIN_WITH_QUARANTINED_ACL_ARTIFACTS; exact final sync receipt local as described in FINAL_MAIN_SYNC.md
CODE_COMMIT = no product change; source baseline b7b8358e
VERIFICATION = root-audit.json (79 path/hash/disposition records); run.json; FINAL_WORKTREE_INVENTORY.md; RESEARCH_BRANCH_DISPOSITION.md; local binary snapshots and verified research bundle
MODEL_REQUEST_COUNT = 0
CORRECTED_BY = NONE

## WAVE_ID = HYBRID_V2_BACKEND_GENERALIZATION

REPORT = docs/evaluation/geometry/runs/hybrid-v2-backend-generalization/report.md
ARTIFACT_DIRECTORY = docs/evaluation/geometry/runs/hybrid-v2-backend-generalization/
CLASSIFICATION = REMOTE_MAIN_SYNC_VERIFIED (a9889031); FULL_PRODUCT_GATE_PASS at 7210a016; named planes + point-line distance OFFLINE_BROWSER_E2E_VERIFIED (authored development cases, not a holdout); independent review DEFERRED_FOR_LOCAL_DISABLED_BACKEND_INTEGRATION
CODE_COMMIT = product 1cff5458, b11349ae, eca4b44b; freeze cec477a5 (ecae59e6…, 118 files); divergence 7210a016
VERIFICATION = full-t3/receipt.json (12086 backend / 1417 frontend, build/replay/crash, freeze MATCH); browser-named-plane/receipt.json 28/28; browser-point-line/receipt.json 16/16; fault-injection*.json; fixtures-adapter-2-named-plane/
MODEL_REQUEST_COUNT = 0
CONTINUES = HYBRID_V2_BACKEND_NAMED_PLANE (supersedes its first collinear-leading refusal: such planes are now served through a non-collinear witness)
CORRECTS = HYBRID_V2_BACKEND_NAMED_PLANE (the COLLINEAR_POINTS refusal for collinear leading labels is withdrawn; commit messages 1cff5458/b11349ae errata in run.json)
CORRECTED_BY = NONE

## WAVE_ID = HYBRID_V2_BACKEND_NAMED_PLANE

REPORT = docs/evaluation/geometry/runs/hybrid-v2-after-main-integration/HYBRID_V2_VERTICAL_SLICE_REPORT.md
ARTIFACT_DIRECTORY = docs/evaluation/geometry/runs/hybrid-v2-after-main-integration/
CLASSIFICATION = LOCAL_MAIN_INTEGRATION_VERIFIED (a9889031); IGNORED_ARTIFACT_BACKUP_INCOMPLETE; LOCAL_MAIN_CLEANUP_PARTIAL_SAFE; named-plane V2 slice OFFLINE_ADAPTER4_E2E_VERIFIED (authored development cases, not a holdout)
CODE_COMMIT = product 1cff5458; freeze 0201c274 (c10917978af38f2c…, 118 files); divergence 19a763c1
VERIFICATION = 33 closed-form/refusal tests (families #3, #12); fault injection 10/10; full backend pytest 12042 passed / 0 failed on clean 19a763c1; Full T3 not run; no browser row
MODEL_REQUEST_COUNT = 0
CONTINUES = HYBRID_V2_AFTER_MAIN_INTEGRATION (its "main/cleanup/backend NOT_STARTED" status is superseded here)
CORRECTS = NONE (the commit message of 1cff5458 overstates the collinear case as a division by zero; corrected in the slice report)
CORRECTED_BY = NONE

## WAVE_ID = HYBRID_V2_AFTER_MAIN_INTEGRATION

REPORT = docs/evaluation/geometry/runs/hybrid-v2-after-main-integration/T3_RECOVERY_REPORT.md
ARTIFACT_DIRECTORY = docs/evaluation/geometry/runs/hybrid-v2-after-main-integration/
CLASSIFICATION = FULL_PRODUCT_GATE_PASS; OWNER_VISUAL_APPROVAL_PENDING; main/cleanup/backend NOT_STARTED
CODE_COMMIT = watchdog harness 5961b814; frozen candidate 3d6351d8; product unchanged e047235e
VERIFICATION = original watchdog RED reproduced; 26 targeted PASS repeated in 3 independent processes; 153 related schema/runtime PASS; actual job accounting and PID observations; detached T3 12009 backend / 1417 frontend PASS, build/replay/crash PASS, source clean before/after, post-freeze MATCH; full-t3/receipt.json and source-identity.json
MODEL_REQUEST_COUNT = 0
CONTINUES = SPHERE_VISUAL_POLISH (old FAIL receipt retained)
CORRECTS = NONE
CORRECTED_BY = NONE

## WAVE_ID = SPHERE_FINAL_CLOSURE

REPORT = docs/evaluation/geometry/runs/sphere-final-closure/report.md
ARTIFACT_DIRECTORY = docs/evaluation/geometry/runs/sphere-final-closure/
CLASSIFICATION = SPHERE_VISUAL_MERGE_GATE_BLOCKED (Owner image approval and F2 decision pending); authored development evidence; no independent review
CODE_COMMIT = product b101dc79; candidate freeze 3994f603 (3850e787…, 118 files)
VERIFICATION = inputs/sphere-plane-oracle.json 5/5; before-57a4d65c/ vs after-b101dc79/ browser captures; silhouette-*.json; visual/official-run-3994f603/ locked suite 7/8 (cross_section F2 only); t3-receipt.json
MODEL_REQUEST_COUNT = 0
CORRECTS = NONE
CORRECTED_BY = SPHERE_VISUAL_POLISH (the first-hit scanner classifies some rays as gaps even when a dark pixel exists in the expected circumference band; original images, raw counts and thresholds retained)

## WAVE_ID = SPHERE_VISUAL_POLISH

REPORT = docs/evaluation/geometry/runs/sphere-visual-polish/report.md
ARTIFACT_DIRECTORY = docs/evaluation/geometry/runs/sphere-visual-polish/
CLASSIFICATION = OWNER_VISUAL_APPROVAL_PENDING (sphere renderer polish; local candidate only)
CODE_COMMIT = e047235e (sphere-only stroke hierarchy)
VERIFICATION = 106 targeted frontend presentation tests; sphere-plane exact product-path oracle 5/5; desktop/mobile named-camera + 24-step orbit capture and unchanged-threshold pixel scan; Full T3 on detached freeze 46300f08: FAIL (pytest 11993 passed / 2 watchdog tests failed; frontend 1417 passed; typecheck/build and demo gates passed; post-run freeze verify PASS)
MODEL_REQUEST_COUNT = 0
CORRECTS = SPHERE_FINAL_CLOSURE (some first-dark silhouette scanner rays classified as gaps still contain a dark pixel in the expected circumference band; original images, raw JSON and thresholds remain byte-identical)
CORRECTED_BY = NONE


## WAVE_ID = CLAUDE_RESUME_AFTER_CODEX_LIMIT

REPORT = docs/evaluation/geometry/runs/claude-to-codex-takeover/claude-resume/report.md
ARTIFACT_DIRECTORY = docs/evaluation/geometry/runs/claude-to-codex-takeover/claude-resume/
CLASSIFICATION = LOCAL_PARTIAL_WITH_GAPS; SCENE3D_VISUAL_PARTIAL_WITH_GAPS; one VERIFIED_OFFLINE_E2E slice on authored development cases (route-D common perpendicular); not holdout or provider evidence; no independent review; human visual approval PENDING
CODE_COMMIT = research/scene3d-hybrid-v2-claude-resume from e336e0df; product 1faee1db; candidate freeze 96415cbd (3850e787…, 118 files)
VERIFICATION = ../../scene3d-codex-takeover/CLAUDE_RESUME_CHECKPOINT.md (preservation 112 + 69 files byte-identical); t3-diagnosis.json (interrupted Codex T3 INCOMPLETE, 9 failures, 0 product regressions); SCENE3D_CHECKPOINT_C.md; HYBRID_V2_CHECKPOINT_D.md; t3-receipt.json FULL_PRODUCT_GATE_PASS at 57a4d65c (pytest 11993, vitest 1414, post-freeze MATCH)
MODEL_REQUEST_COUNT = 0
CORRECTS = CLAUDE_TO_CODEX_TAKEOVER ("current Full T3 pending": that run was INCOMPLETE; engine /12 bump, fixtures identity delta and candidate declaration completed)
CORRECTED_BY = NONE


## WAVE_ID = CLAUDE_TO_CODEX_TAKEOVER

REPORT = docs/evaluation/geometry/runs/claude-to-codex-takeover/report.md
ARTIFACT_DIRECTORY = docs/evaluation/geometry/runs/claude-to-codex-takeover/
CLASSIFICATION = LOCAL_PARTIAL_WITH_GAPS; authored development/regression/browser; not holdout or provider evidence; internal agent review only; independent/human approval PENDING
CODE_COMMIT = continuation from 3dcd6d9f; research/scene3d-hybrid-v2-codex (new clean freeze pending)
VERIFICATION = preservation.json (112 file hashes); browser-auth-settled/receipt.json 20/20 real UI+HTTP; local-route-results.json 43 scored /22 served /0 wrong /0 false refusal /1 grouping mismatch; inherited official7/8; role-aware2 PASS/10 UNCERTIFIABLE; current Full T3 pending
MODEL_REQUEST_COUNT = 0
CORRECTS = SCENE3D_CODEX_TAKEOVER (preserved Claude producer-witness/plane-name correction and its actual 3dcd6d9f receipt; unfinished local Hybrid slice completed)
CORRECTED_BY = CLAUDE_RESUME_AFTER_CODEX_LIMIT


## WAVE_ID = SCENE3D_CODEX_TAKEOVER

REPORT = docs/evaluation/geometry/runs/scene3d-codex-takeover/handoff.md
ARTIFACT_DIRECTORY = docs/evaluation/geometry/runs/scene3d-codex-takeover/
CLASSIFICATION = SCENE3D_VISUAL_PARTIAL_WITH_GAPS; no merge/push; independent and human review PENDING
CODE_COMMIT = product 511a48c777c187ff92d219185214f882e09726b0; clean freeze e1ebc72cd3968abfe752303089efc8cb7441abe6
VERIFICATION = geometry 847/847; exact checks 56/56; final/receipt.json 204 frames; steps/receipt.json 18; motion/receipt.json 18/18; verification/official-scenarios.json 7/8 explicit aggregation with F2 retained; role-aware/receipt.json 2 PASS / 10 UNCERTIFIABLE / 0 FAIL; Full T3 FULL_PRODUCT_GATE_PASS (11923 backend / 1386 frontend), clean before/after, post-freeze MATCH; verification/t3.json
MODEL_REQUEST_COUNT = 0
CORRECTS = SCENE3D_FINAL_ACCEPTANCE (G5 host conic transition regression fixed, true sphere reference added under new Owner P3.3; old evidence unchanged)
CORRECTED_BY = CLAUDE_TO_CODEX_TAKEOVER

## WAVE_ID = SCENE3D_FINAL_ACCEPTANCE

REPORT = docs/evaluation/geometry/runs/scene3d-final-acceptance/handoff.md
ARTIFACT_DIRECTORY = docs/evaluation/geometry/runs/scene3d-final-acceptance/
CLASSIFICATION = SCENE3D_VISUAL_PARTIAL_WITH_GAPS; NO-GO MERGE; F2 design explicitly resolved by Owner request, official gate unchanged 7/8; independent and human review PENDING
CODE_COMMIT = product b8b3311b unchanged; frozen candidate c84e8620; evaluation-only continuation from 16b46d38 on research/scene3d-visual-correction; no main merge/push
VERIFICATION = provenance-verified.json (clean detached freeze match, prior T3 streams hash match, served product source match); oracle-tests.log (40/40); baseline-final.json (V2 4 PASS / 1 FAIL / 25 UNCERTIFIABLE, same frames V1 19/0/11); faults-final.json (10/10 on certified views); label-controls/receipt.json (18/18); motion-summary.json (112 heuristic flags, no continuity/performance certification); artifact-manifest.json
MODEL_REQUEST_COUNT = 0
CORRECTS = SCENE3D_VISUAL_CORRECTION (F2 policy no longer unspecified; proposed V1 completeness limits reproduced, strict V2 uncertainty and unresolved ellipse transition; old evidence unchanged)
CORRECTED_BY = SCENE3D_CODEX_TAKEOVER

## WAVE_ID = SCENE3D_VISUAL_CORRECTION

REPORT = docs/evaluation/geometry/runs/scene3d-visual-correction/FINAL_OWNER_HANDOFF.md
ARTIFACT_DIRECTORY = docs/evaluation/geometry/runs/scene3d-visual-correction/
CLASSIFICATION = LOCAL candidate on research/scene3d-visual-correction (NOT merged, not pushed; main 9978e512 unchanged): Claude takeover of Codex's interrupted Scene3D visual correction (Codex work committed byte-for-byte in 60e569d3) + renderer fixes (rim render queue, 1px rim stroke, two internal separate-context review rounds) + restored locked Mode B reveal + PROPOSED role-aware section check (not adopted). Status SCENE3D_VISUAL_PARTIAL_WITH_GAPS; INDEPENDENT_REVIEW_PENDING; HUMAN_VISUAL_APPROVED=PENDING; Hybrid NO-GO
CODE_COMMIT = b8b3311b7f15dd8c13d0477f67cab765986f9c42 (product, frontend/src only); candidate c84e8620; measured_system ee474c819688426f8959daf2129f0273eb3217f039909b8ad9cade0ed740ae9d (118 files, unchanged); CACHE_VERSION 129 unchanged (UI-only)
VERIFICATION = docs/evaluation/geometry/runs/scene3d-visual-correction/verification/full-t3/t3-c84e8620/receipt.json (FULL_PRODUCT_GATE_PASS); docs/evaluation/geometry/runs/scene3d-visual-correction/visual/official-run-c84e8620/BROWSER_EVIDENCE.json (7/8, cross_section only locked role-hue gate); docs/evaluation/geometry/runs/scene3d-visual-correction/visual/official-run-3c6d1e65-mode-b-regression/ (0/8, superseded); docs/evaluation/geometry/runs/scene3d-visual-correction/verification/after-b8b3311b/receipt.json (52/52 rendered rows); docs/evaluation/geometry/runs/scene3d-visual-correction/verification/role-aware-b8b3311b/receipt.json (19 PASS, 0 FAIL, 11 UNCERTIFIABLE; 95/95 faults); docs/evaluation/geometry/runs/scene3d-visual-correction/verification/vite-dev-server/dev-acceptance-c84e8620.json (PASS)
MODEL_REQUEST_COUNT = 0
CORRECTS = VISUAL_B3_SPHERE_INTEGRATION (candidate identity; role-aware proposal verdicts and thresholds); historical artifact bytes unchanged
CORRECTED_BY = SCENE3D_FINAL_ACCEPTANCE (F2 policy resolved; stricter proposed evaluation, unchanged official score/product)

## WAVE_ID = VISUAL_B3_SPHERE_INTEGRATION

REPORT = docs/evaluation/geometry/runs/visual-b3-sphere-integration/FINAL_OWNER_HANDOFF.md
ARTIFACT_DIRECTORY = docs/evaluation/geometry/runs/visual-b3-sphere-integration/
CLASSIFICATION = LOCAL integrated candidate on integration/visual-b3-sphere-candidate (NOT merged, not pushed; main 9978e512 unchanged): visual closure + B3 distance bridge (exact distinct operands after separate-context review I-1/M-1/M-2) + ellipse rim band fix + PROPOSED role-aware section oracle (not adopted; official suite stays 7/8) + B3 /4 distance browser acceptance (offline authored) + sphere/cylinder samples with source-only data + curved-section cutting plane CONSTRUCT_CUTTING_OBJECT + radius-declared curved solid names. Separate-context AI review only (NOT independent); human visual approval PENDING; Hybrid production NO-GO
CODE_COMMIT = 9ced3d2737e7782995d0ad0411b9c332683e4985 (product); candidate ddb1a4be; measured_system ee474c819688426f8959daf2129f0273eb3217f039909b8ad9cade0ed740ae9d (118 files); BUMP 128 -> 129 (docs/evaluation/geometry/runs/sphere-sample-source-authority/cache/decision.json + docs/evaluation/geometry/runs/visual-b3-sphere-integration/cache/decision-addendum.json); Full T3 target ddb1a4be; browser evidence at 63faa5af
VERIFICATION = docs/evaluation/geometry/runs/visual-b3-sphere-integration/verification/full-t3/integration-ddb1a4be/receipt.json (FULL_PRODUCT_GATE_PASS; earlier candidates and the FAIL at 301692c8 kept beside it); docs/evaluation/geometry/runs/visual-b3-sphere-integration/visual/official-run-63faa5af/BROWSER_EVIDENCE.json (7/8, cross_section only locked role-hue gate); docs/evaluation/geometry/runs/visual-b3-sphere-integration/verification/b3-browser/receipt.json (10/10); docs/evaluation/geometry/runs/visual-b3-sphere-integration/verification/role-aware-probe/receipt.json (6/6 baseline, 30/30 faults); docs/evaluation/geometry/runs/visual-b3-sphere-integration/verification/sphere-capture/receipt.json
MODEL_REQUEST_COUNT = 0
CORRECTS = HYBRID_B3_V2_DISTANCE_BRIDGE (candidate identity; bridge operands); VISUAL_CLOSURE_HYBRID_READINESS via the sphere line (P3 sphere sample now fixed); historical artifact bytes unchanged
CORRECTED_BY = SCENE3D_VISUAL_CORRECTION (candidate identity; role-aware proposal)

## WAVE_ID = HYBRID_B3_V2_DISTANCE_BRIDGE

REPORT = docs/evaluation/geometry/runs/hybrid-b3-v2-distance-bridge/FINAL_OWNER_HANDOFF.md
ARTIFACT_DIRECTORY = docs/evaluation/geometry/runs/hybrid-b3-v2-distance-bridge/
CLASSIFICATION = LOCAL research on research/hybrid-b3-v2-distance-bridge (NOT merged, not pushed; main 9978e512 unchanged): typed-fact-next/2 bridge maps measurement/distance goals ({point, plane}, {segment}, {line1, line2} — the /3 adapter's keys) to existing planner questions; route D only; OFFLINE_AUTHORED_DEVELOPMENT_NOT_HOLDOUT; no browser row for /4 distance scenes; Hybrid production NO-GO
CODE_COMMIT = 3524bec8945c451655e92d77aba3016a9c6065cc (product, backend geometry_functions only); candidate dd5e6748; measured_system 7fbe45b24b41acbc73f8aacd6b8bf163e10172fc8b8d2c08ac8006a6d2dbd284 (118 files); NO_BUMP 128; Full T3 target dd5e6748
VERIFICATION = docs/evaluation/geometry/runs/hybrid-b3-v2-distance-bridge/verification/full-t3/receipt.json (FULL_PRODUCT_GATE_PASS); backend/tests/geometry/test_typed_fact_next_v2_distance_bridge.py
MODEL_REQUEST_COUNT = 0
CORRECTS = VISUAL_CLOSURE_HYBRID_READINESS (candidate identity; B3 status SPECIFIED → slice implemented); historical artifact bytes unchanged
CORRECTED_BY = VISUAL_B3_SPHERE_INTEGRATION (docs/evaluation/geometry/runs/visual-b3-sphere-integration/candidate_divergence.json)

## WAVE_ID = VISUAL_CLOSURE_HYBRID_READINESS

REPORT = docs/evaluation/geometry/runs/visual-closure-hybrid-readiness/FINAL_VISUAL_CLOSURE_REPORT.md
ARTIFACT_DIRECTORY = docs/evaluation/geometry/runs/visual-closure-hybrid-readiness/
CLASSIFICATION = LOCAL visual closure on research/visual-closure-hybrid-readiness (Codex, finished by a Claude takeover; NOT merged, not pushed; local main 9978e512 unchanged): F1 analysis formula shown once (inspector keeps identity/link), F2 selected section cobalt boundary over terracotta fill + transient hover, decorative sphere loops removed. Official Visual suite 7/8 (cross_section fails only the locked role-hue gate: OWNER_DECISION_REQUIRED). P3 sphere sample helper points/plane OPEN. 18 HTML configurations 0 FULL_E2E / 9 PARTIAL / 7 RENDER_ONLY / 2 UNSUPPORTED. Independent review and human visual approval PENDING. Hybrid production NO-GO
CODE_COMMIT = 53fe3d25243fe1e99410dfc52546e16225f19e75 (product, frontend only); candidate c6bdfbcb3a685e356ee5091a53c75a3dad8dc01a (re-freeze on a clean tree; c84392c1 manifest recorded a dirty tree); measured_system 8be632679307a94ce4525ad576a05a9eccffc8ba2bdbf02d4c7dc93c208b7c41 (118 files); NO_BUMP 128; Full T3 target c6bdfbcb
VERIFICATION = docs/evaluation/geometry/runs/visual-closure-hybrid-readiness/verification/full-t3/receipt.json (FULL_PRODUCT_GATE_PASS; failed Codex attempt kept at docs/evaluation/geometry/runs/visual-closure-hybrid-readiness/verification/full-t3/codex-t3-owner-diagnostic-receipt.json, root cause docs/evaluation/geometry/runs/visual-closure-hybrid-readiness/T3_FAILURE_ROOT_CAUSE_AND_RECOVERY.md); docs/evaluation/geometry/runs/visual-closure-hybrid-readiness/visual/official/AGGREGATE_SUITE_RECEIPT.json; docs/evaluation/geometry/runs/visual-closure-hybrid-readiness/verification/adapter4/receipt.json; docs/evaluation/geometry/runs/visual-closure-hybrid-readiness/verification/refusal/refusal-surface.json; docs/evaluation/geometry/runs/visual-closure-hybrid-readiness/verification/orbit/ORBIT_GATE.json
MODEL_REQUEST_COUNT = 0
CORRECTS = VISUAL_HYBRID_FINAL_CORRECTIONS (F1/F2 findings addressed in product; candidate identity); historical artifact bytes unchanged
CORRECTED_BY = HYBRID_B3_V2_DISTANCE_BRIDGE (docs/evaluation/geometry/runs/hybrid-b3-v2-distance-bridge/inputs/candidate_divergence.json)

## WAVE_ID = VISUAL_HYBRID_FINAL_CORRECTIONS

REPORT = docs/evaluation/geometry/runs/visual-hybrid-final-corrections/FINAL_OWNER_HANDOFF.md
ARTIFACT_DIRECTORY = docs/evaluation/geometry/runs/visual-hybrid-final-corrections/
CLASSIFICATION = LOCAL corrections on integration/hybrid-visual-candidate (NOT merged, not pushed; local main 9978e512 unchanged): backend display identity (section cycle from shown vertex notation; declared plane name only when the problem writes it and one plane declares it), learner diagnostics without technical codes, offline samples regenerated with asked obligations, official Visual suite split into learner Mode A / Mode B; official suite FAIL with 2 product findings only (F1 Mode B formula twice, F2 section hue in data role band), owner decision; independent review PENDING (owner-run); human visual approval NOT_GRANTED; main NOT ready for GO
CODE_COMMIT = 0645de46 + af670aa6ba02b7c04da4fe7f863e015d0f4e6e60 (product); candidate a636a0e5; measured_system 8be632679307a94ce4525ad576a05a9eccffc8ba2bdbf02d4c7dc93c208b7c41 (118 files); BUMP 127 -> 128; Full T3 target a084c180
VERIFICATION = docs/evaluation/geometry/runs/visual-hybrid-final-corrections/verification/full-t3/execution.json (FULL_PRODUCT_GATE_PASS); docs/evaluation/geometry/runs/visual-hybrid-final-corrections/cache/decision.json; docs/evaluation/geometry/runs/visual-hybrid-final-corrections/visual/official-suite-run2/BROWSER_EVIDENCE.json; docs/evaluation/geometry/runs/visual-hybrid-final-corrections/verification/browser/adapter4/receipt.json; docs/evaluation/geometry/runs/visual-hybrid-final-corrections/verification/browser/refusal/refusal-surface.json; docs/evaluation/geometry/runs/visual-hybrid-final-corrections/verification/browser/orbit-gate/ORBIT_GATE.json; docs/evaluation/geometry/runs/visual-hybrid-final-corrections/candidate_divergence.json; docs/evaluation/geometry/runs/visual-hybrid-final-corrections/REVIEW_PACKET.md
MODEL_REQUEST_COUNT = 0
CORRECTS = VISUAL_HYBRID_INTEGRATION (backend display-identity proposal implemented; diagnostics drawer removed; official-suite harness failures resolved; candidate identity); historical artifact bytes unchanged
CORRECTED_BY = VISUAL_CLOSURE_HYBRID_READINESS (docs/evaluation/geometry/runs/visual-closure-hybrid-readiness/inputs/candidate_divergence.json)

## WAVE_ID = VISUAL_HYBRID_INTEGRATION

REPORT = docs/evaluation/geometry/runs/visual-hybrid-integration/FINAL_OWNER_HANDOFF.md
ARTIFACT_DIRECTORY = docs/evaluation/geometry/runs/visual-hybrid-integration/
CLASSIFICATION = LOCAL integration on integration/hybrid-visual-candidate (NOT merged to main, not pushed): merge 78e88470 of disabled Hybrid B1/B2 (97d59bf9) with the Scene3D SGK visual port (7f90d9b3), Codex → Claude takeover; frontend label-authority fix (kyHieu shows backend notation verbatim; backend display-identity proposal NOT implemented); correction-chain join layer; Hybrid production NO-GO, LLM_ONLY default; official Visual suite FAIL inherited from aa458cc3 (owner decision); review is INTERNAL (fresh Claude subagent), not independent; human visual approval NOT_GRANTED
CODE_COMMIT = a9d05dda4576e1968738760e382951e755ff8be4 (product, frontend only after the merge); candidate aec7b183a888e2ca18c53b624c458714234b93a5; measured_system d22d27e7d06228ccc440f25b18137c0fd835e068fca106ce61d828b3a87af9cc (118 files); NO_BUMP 127; Full T3 target b99afd32
VERIFICATION = docs/evaluation/geometry/runs/visual-hybrid-integration/verification/full-t3-attempt2/execution.json (FULL_PRODUCT_GATE_PASS; attempt 1 FAIL kept at docs/evaluation/geometry/runs/visual-hybrid-integration/verification/full-t3-attempt1/execution.json); docs/evaluation/geometry/runs/visual-hybrid-integration/verification/browser/adapter4/receipt.json; docs/evaluation/geometry/runs/visual-hybrid-integration/verification/browser/orbit-gate/ORBIT_GATE.json; docs/evaluation/geometry/runs/visual-hybrid-integration/verification/browser/labels/receipt.json; docs/evaluation/geometry/runs/visual-hybrid-integration/candidate_divergence.json; docs/evaluation/geometry/runs/visual-hybrid-integration/INDEPENDENT_REVIEW.md
MODEL_REQUEST_COUNT = 0
CORRECTS = HYBRID_PRIMARY_B1_B2_OFFLINE (candidate identity only); SCENE3D_HTML_VISUAL_PORT (candidate identity; frontend kyHieu rewrite `/I\d/` → hidden and `(HUW)` → `(P)` from 3bfc8dd0 removed); historical artifact bytes of both unchanged
CORRECTED_BY = VISUAL_HYBRID_FINAL_CORRECTIONS (docs/evaluation/geometry/runs/visual-hybrid-final-corrections/candidate_divergence.json)

## WAVE_ID = HYBRID_PRIMARY_B1_B2_OFFLINE

REPORT = docs/evaluation/geometry/runs/hybrid-primary-b1-b2-offline/OFFLINE_E2E_ACCEPTANCE.md
ARTIFACT_DIRECTORY = docs/evaluation/geometry/runs/hybrid-primary-b1-b2-offline/
CLASSIFICATION = OFFLINE_REPLAY_DEVELOPMENT_NOT_BLIND; source-only V2 extraction + internal opt-in service + product /4 wrapper; live extraction quality UNKNOWN; FULL_LIVE_NL_E2E_NOT_MEASURED; Hybrid production NO-GO
CODE_COMMIT = c3c1eb803992e9a22b97ae1711d587a910f631ab; measured_system 71dd6aa6e277cd1feab0ab0cb89d4489a30fe881a7c7ab4bc889a0999510596b (118 files); NO_BUMP 127
VERIFICATION = docs/evaluation/geometry/runs/hybrid-primary-b1-b2-offline/results/offline/acceptance.json; docs/evaluation/geometry/runs/hybrid-primary-b1-b2-offline/INDEPENDENT_REVIEW.md; docs/evaluation/geometry/runs/hybrid-primary-b1-b2-offline/candidate_divergence.json; docs/evaluation/geometry/runs/hybrid-primary-b1-b2-offline/run.json; docs/evaluation/geometry/runs/hybrid-primary-b1-b2-offline/verification/full-t3-attempt4/execution.json (FULL_PRODUCT_GATE_PASS at f72ccc82; attempts 1-3 FAIL for environment/harness causes, receipts kept, see CLAUDE_TAKEOVER_CHECKPOINT.md); docs/evaluation/geometry/runs/hybrid-primary-b1-b2-offline/verification/visual-reference/receipt.json (SCENE3D_VISUAL_SPEC_ONLY, runtime previews, no product change)
MODEL_REQUEST_COUNT = 0
CORRECTS = SCENE3D_SECTION_INSPECTOR_C0 (candidate identity for new offline product integration only; historical results unchanged)
CORRECTED_BY = VISUAL_HYBRID_INTEGRATION (docs/evaluation/geometry/runs/visual-hybrid-integration/candidate_divergence.json)

## WAVE_ID = SCENE3D_SECTION_INSPECTOR_C0

REPORT = docs/evaluation/geometry/runs/scene3d-section-inspector-c0/FINAL_OWNER_HANDOFF.md
ARTIFACT_DIRECTORY = docs/evaluation/geometry/runs/scene3d-section-inspector-c0/
CLASSIFICATION = SCENE3D_C0_READY_FOR_OWNER_GO_MAIN; DEVELOPMENT_EVALUATION_NOT_BLIND; LOCAL, Hybrid off; A/B merged to local main 9978e512 (fast-forward); C0 on research/scene3d-section-inspector-c0 (NOT merged): coincident section vertices named by their verified edge-intersection point; review R1 explanation, F5 non-rendering witness, missing derived record fail-closed; REMOTE_SECURITY_BLOCKED; human visual review PENDING
CODE_COMMIT = 4d3b8849d50adb3ceb427e8f7f630c2cbdcba66a (product: backend/app/ai/function_route.py, frontend/src/simulations/domains/geometry/scene3d-subentities.ts); ce2aa0f1a9315ea9e6df6801f694cfb2abef39e2 (candidate; measured_system 4acdac53ba018a0561d3580006c55a9047613b06332a93ba4b2ea521382ab168, 116 files; NO_BUMP 127; Full T3 FULL_PRODUCT_GATE_PASS: pytest 11683, vitest 1245, build, demo 5/5, crash 6/6); superseded freezes 19e1fbcd and d268c222 (browser-only)
VERIFICATION = docs/evaluation/geometry/runs/scene3d-section-inspector-c0/run.json; docs/evaluation/geometry/runs/scene3d-section-inspector-c0/verification/full-t3/execution.json; docs/evaluation/geometry/runs/scene3d-section-inspector-c0/verification/browser/receipt.json; docs/evaluation/geometry/runs/scene3d-section-inspector-c0/verification/refusal/receipt.json; docs/evaluation/geometry/runs/scene3d-section-inspector-c0/results/adapter4-export-reviewed/before-after.json; docs/evaluation/geometry/runs/scene3d-section-inspector-c0/INDEPENDENT_REVIEW.md
MODEL_REQUEST_COUNT = 0
CORRECTS = SCENE3D_PLANE_SECTION_DISPLAY_IDENTITY (open residuals: prism inspector "Đỉnh k", R1 explanation, missing-derived branch, ASCII primes in shown labels; that run's files unchanged)
CORRECTED_BY = docs/evaluation/geometry/runs/hybrid-primary-b1-b2-offline/candidate_divergence.json

## WAVE_ID = SCENE3D_PLANE_SECTION_DISPLAY_IDENTITY

REPORT = docs/evaluation/geometry/runs/scene3d-plane-section-display-identity/FINAL_OWNER_HANDOFF.md
ARTIFACT_DIRECTORY = docs/evaluation/geometry/runs/scene3d-plane-section-display-identity/
CLASSIFICATION = DEVELOPMENT_EVALUATION_NOT_BLIND; LOCAL research, Hybrid off; publication remediation merged to local main 50cee903 (fast-forward); Adapter /4 presentation fix on research/scene3d-plane-section-display-identity (NOT merged): declared section plane name in every learner field, no vertex cycle over unnamed section vertices, quantity kind kept; prism inspector vertex names still "Đỉnh k" (Owner decision, no schema change needed); REMOTE_SECURITY_BLOCKED (27 exceptions pending); human visual review PENDING
CODE_COMMIT = 41c7e6f854c84d4c987b88cd1f4bcd877921cb78 (product, backend/app/ai/function_route.py only); 56bdf9b9218f895fcdc283800a38c5be17d029cc (candidate; measured_system d16c9b66be8feddf6ff71e68de391b84f49bbe914683b60e7f69bb71eda48784, 116 files; NO_BUMP 127); 57138dbb3f7d12828d712adf5311d261a2c03106 (final export, Full T3 target FULL_PRODUCT_GATE_PASS: pytest 11637, vitest 1238, build, demo 5/5, crash 6/6); superseded freezes f8ec3222 (unmeasured) and 8efb32b4 (measured at 65cbdd6f)
VERIFICATION = docs/evaluation/geometry/runs/scene3d-plane-section-display-identity/run.json; docs/evaluation/geometry/runs/scene3d-plane-section-display-identity/verification/full-t3/execution.json; docs/evaluation/geometry/runs/scene3d-plane-section-display-identity/verification/browser-final/receipt.json; docs/evaluation/geometry/runs/scene3d-plane-section-display-identity/verification/refusal-final/receipt.json; docs/evaluation/geometry/runs/scene3d-plane-section-display-identity/results/adapter4-export-final/before-after.json; docs/evaluation/geometry/runs/scene3d-plane-section-display-identity/INDEPENDENT_REVIEW.md
MODEL_REQUEST_COUNT = 0
CORRECTS = HYBRID_OFFLINE_CONSUMER (Adapter /4 scene names: plane "(MHH1)", prism section "HMH1", plane-only quantities "Đoạn của thiết diện"; historical fixtures and Session 5 receipts unchanged, new export beside them); PUBLICATION_SAFETY_REMEDIATION (HISTORICAL_TRACEBACK_EXCEPTION_PROPOSAL.md §5 date cutoff "trước 2026-10-23" excludes its own blob 8a515fef added 2026-10-23 11:43 +0700; replaced by an exact closed-list wording, file bytes unchanged)
CORRECTED_BY = SCENE3D_SECTION_INSPECTOR_C0 (open residuals addressed; files unchanged)

## WAVE_ID = PUBLICATION_SAFETY_REMEDIATION

REPORT = docs/evaluation/geometry/runs/publication-safety-remediation/FINAL_OWNER_HANDOFF.md
ARTIFACT_DIRECTORY = docs/evaluation/geometry/runs/publication-safety-remediation/
CLASSIFICATION = REMOTE_SECURITY_BLOCKED (27 exceptions PENDING_OWNER_DECISION, 0 unexempted findings); VISUAL_FIX_REQUIRED (plane `reference` (MHH1) vs declared (α); coincident auxiliary/intersection points; backend-side, not fixed); CLEANUP_ADMIN_REQUIRED. Post-main remediation under `GO_SESSION5_POST_MAIN_REMEDIATION_LOCAL_ONLY` on `research/publication-safety-remediation` from local main `b4ac5e87`; tooling and docs only, `backend/app` and the measured system unchanged; no push, no history rewrite
CODE_COMMIT = 76c6795c37569aebcf41c0d22ffbe0d8268872d9 (publication safety gate + tip removal of the raw-traceback log; Full T3 target)
VERIFICATION = docs/evaluation/geometry/runs/publication-safety-remediation/run.json; docs/evaluation/geometry/runs/publication-safety-remediation/POST_MAIN_REGRESSION_REPORT.md; docs/evaluation/geometry/runs/publication-safety-remediation/refusal-screens/receipt.json
MODEL_REQUEST_COUNT = 0
CORRECTS = HYBRID_OFFLINE_CONSUMER (SECURITY_AUDIT.md: the blocking log is removed from the tip at 76c6795c; its scope was 22 logs, the push-range rescan covers every new blob and message, and 26 further already-public blobs are inventoried); backend-hybrid-contract-unification (verification/geometry-dir-first-run-before-fixes.log removed from the tip; bytes remain at 77f7aaf7 and offline; suite-receipts.json keeps SHA-256 3f7586fb… and the summary)
CORRECTED_BY = SCENE3D_PLANE_SECTION_DISPLAY_IDENTITY (exception-wording date cutoff; proposal bytes unchanged)

## WAVE_ID = HYBRID_OFFLINE_CONSUMER

REPORT = docs/evaluation/geometry/runs/hybrid-offline-consumer/report.md
ARTIFACT_DIRECTORY = docs/evaluation/geometry/runs/hybrid-offline-consumer/
CLASSIFICATION = SESSION5_READY_FOR_OWNER_GO_MAIN_REVIEW; OFFLINE_DEVELOPMENT_EVALUATION_NOT_BLIND; FRONTEND_CONSUMER_ACCEPTANCE_PASS (fixture injection, no /4 wrapper producer); NL_TO_TYPEDFACTS_QUALITY_UNKNOWN; FULL_NL_TO_SCENE3D_NOT_MEASURED. Session 5 on `research/hybrid-session5-offline-consumer` from local main `3f6d7375`; Codex through `56507602`, Claude takeover after.
CODE_COMMIT = e090af1c9511bbc83afce92e4d6c88a32d851503 (product, frontend only); 9f06ed2b664f03976f1f7d67b6b0a44f0e5b7f15 (candidate; measured_system 413ee525d20874aa346b13df7e51019266f7d4701af56719c2a2ee736266b5df, 116 files, unchanged); 478d50e837bf937545bc5c75bf9e88895e1aad81 (Full T3 FULL_PRODUCT_GATE_PASS: pytest 11572 passed / 1 skipped / 2 deselected / 15 xfailed, vitest 73 files / 1238 passed, build PASS, demo 5/5, crash 6/6, post-T3 freeze MATCH)
VERIFICATION = docs/evaluation/geometry/runs/hybrid-offline-consumer/run.json; docs/evaluation/geometry/runs/hybrid-offline-consumer/verification/full-t3/execution.json; docs/evaluation/geometry/runs/hybrid-offline-consumer/results/browser-final-9f06ed2b/receipt.json; docs/evaluation/geometry/runs/hybrid-offline-consumer/verification/independent-review.md
MODEL_REQUEST_COUNT = 0
CORRECTS = NONE (report.md §2 corrects this run's own SESSION5_TAKEOVER_CHECKPOINT.md description of browser attempt 4)
CORRECTED_BY = PUBLICATION_SAFETY_REMEDIATION (SECURITY_AUDIT.md remediation status; run bytes unchanged); SCENE3D_PLANE_SECTION_DISPLAY_IDENTITY (Adapter /4 scene names; fixtures and receipts unchanged)

## WAVE_ID = HYBRID_DISABLED_INTEGRATION

REPORT = docs/evaluation/geometry/runs/hybrid-disabled-integration/BACKEND_HYBRID_INTEGRATION_REPORT.md
ARTIFACT_DIRECTORY = docs/evaluation/geometry/runs/hybrid-disabled-integration/
CLASSIFICATION = BACKEND_HYBRID_INTEGRATION_CANDIDATE_READY_FOR_OWNER_GO_MAIN; DISABLED_INTEGRATION; OFFLINE_REPLAY; DEVELOPMENT_EVALUATION_NOT_BLIND; FRONTEND_CONSUMER_ACCEPTANCE_OPEN (Adapter /4 has no caller). Session 4B on `research/hybrid-session4b-integration`: `merge --no-ff` of Session 3 (`0f7b3a69`, contains S1/S2) and Session 4A (`ef6829d3`) onto local main `f10e6283`; product trees equal `84c729e0`. Default isolation 0 startup modules differ from main; flat provider surface `485d3834…` unchanged; seam replay and locked planner diagnostics identical to 4A (12/12; route-B 38/18/4, B27/B28); Adapter /4 boundary 22/22 served, 25/25 refused, 15/15 numeric oracles, 0 leaks. Review round 1 PASS (b99f6420), round 2 PASS (2bbad1f2). CACHE_VERSION 127 NO_BUMP, LLM_ONLY, flat, Hybrid NO-GO, 0 live calls. Not merged, not pushed.
CODE_COMMIT = 69bd2fe48be1fd3afa6ce4112ccddda92a07d850 (product, unchanged); 2bbad1f2715c367736b4a5d783551b94b45fbb79 (candidate & Full T3 FULL_PRODUCT_GATE_PASS: pytest 11572 passed / 1 skipped / 2 deselected / 15 xfailed, vitest 72 files / 1156 passed, build PASS, demo 5/5, crash 6/6, post-T3 freeze MATCH; measured_system 413ee525d20874aa346b13df7e51019266f7d4701af56719c2a2ee736266b5df across 116 entries, recomputed)
VERIFICATION = docs/evaluation/geometry/runs/hybrid-disabled-integration/run.json; docs/evaluation/geometry/runs/hybrid-disabled-integration/verification/full-t3/execution.json; docs/evaluation/geometry/runs/hybrid-disabled-integration/verification/full-t3/post-t3-freeze-verify.log; docs/evaluation/geometry/runs/hybrid-disabled-integration/results/invariants-default-isolation-2bbad1f2.json; docs/evaluation/geometry/runs/hybrid-disabled-integration/results/adapter4-consumer-after-review/adapter4-consumer-boundary.json; docs/evaluation/geometry/runs/hybrid-disabled-integration/INDEPENDENT_REVIEW.md
MODEL_REQUEST_COUNT = 0
MAIN_INTEGRATION = GO_MAIN_HYBRID_V2_DISABLED_LOCAL_ONLY: local main fast-forwarded f10e6283 → 9c7ed1b1 (not pushed); post-main freeze MATCH, 405 passed / 1 xfailed; docs/evaluation/geometry/runs/hybrid-disabled-integration/GO_MAIN_RECORD.md
CORRECTS = HYBRID_SESSION4A_READINESS (index statements that are no longer true on this branch: "product remains unchanged from local main" and "source run is on the unmerged Session 3 branch" — Session 3 is merged here; 4A files unchanged); main gateway docs at f10e6283 (contract versions /11, /11, /9 → /13, /13, /11 in 84cd09e3)
CORRECTED_BY = NONE

## WAVE_ID = HYBRID_SESSION4A_READINESS

REPORT = docs/evaluation/geometry/runs/hybrid-session4a-readiness/handoff.md
ARTIFACT_DIRECTORY = docs/evaluation/geometry/runs/hybrid-session4a-readiness/
CLASSIFICATION = OFFLINE_RESEARCH_READY_BOUNDED; MAIN_INTEGRATION_PARTIAL; LIVE_BLOCKED_OWNER_GO_REQUIRED; PRODUCTION_NO_GO
CODE_COMMIT = NONE (offline run tooling only; product remains unchanged from local main; measured subject is Session 3 69bd2fe4 at clean detached 84c729e0)
VERIFICATION = docs/evaluation/geometry/runs/hybrid-session4a-readiness/run.json
MODEL_REQUEST_COUNT = 0
CORRECTS = HYBRID_CONTRACT_V2 (source-branch reports at 0f7b3a69: 562 mixed evaluations not reconciled; 500-case fuzz claims contradicted by 13661/19114-call receipts; nonexistent p1-planner.json; 116 measured entries are not all backend files; benchmark false-refusal scope and final T3/documentation identity clarified)
CORRECTED_BY = HYBRID_DISABLED_INTEGRATION
SOURCE_CORRECTION_CHAIN = HYBRID_CONTRACT_V2 at 0f7b3a69d0f920a6cc115a7d9e1a89f693137208 CORRECTED_BY HYBRID_SESSION4A_READINESS (source run is on the unmerged Session 3 branch; its bytes are unchanged)

## WAVE_ID = hybrid-contract-v2

REPORT = docs/evaluation/geometry/runs/hybrid-contract-v2/SESSION3_FINAL_REPORT.md
ARTIFACT_DIRECTORY = docs/evaluation/geometry/runs/hybrid-contract-v2/
CLASSIFICATION = DEVELOPMENT_EVALUATION_NOT_BLIND; OFFLINE_REPLAY; Backend Hybrid Session 3 (`GO_HYBRID_SESSION3_CONTRACT_V2_LOCAL_RESEARCH`: D1 GO canonical `typed-fact-next/2`, `typed-fact-next-bridge/2`, `hybrid-simulation-adapter/4`, `hybrid-route-d-simulation/4`, `convert_v1_to_v2`; D2 GO-conditional unified Source Gate authority `registry.kiem_nguon` on `/2` with 0 legacy substring fallback; D3 GO closed Source Gate grammar G1–G7 on pre-locked 47-case `grammar-set.json` `10c57be7…`: 22/22 positive SERVED with exact oracle answers, 25/25 negative REFUSED, 46/47 category match; D4 KEEP 32 IR budget; D5 GO `geometry-functions/13`, `geometry-fact-planner/13`, `geometry-function-engine/11`; D6 GO-limited bounded unstated lateral cut derivation `derived_fresh` via `PlanningContract` on `intersect_line_plane` verified by `same_section_cycle` closure certificate). Independent review `INDEPENDENT_REVIEW_PASS` (`61217726-a797-4a91-b722-e4393c7e11c9`). CACHE_VERSION 127 NO_BUMP, LLM_ONLY, flat, Hybrid product NO-GO, 0 live provider calls.
CODE_COMMIT = 69bd2fe48be1fd3afa6ce4112ccddda92a07d850 (final product); 84c729e0b0df7868dfcc0a6e48cac457d7959e92 (candidate freeze & Authoritative Full T3 Attempt 2 FULL_PRODUCT_GATE_PASS: pytest 11572 passed, vitest 1156 passed, build PASS, demo 5/5, crash 6/6, post-T3 freeze MATCH; measured_system tree_hash 413ee525d20874aa346b13df7e51019266f7d4701af56719c2a2ee736266b5df across 116 files; superseded attempt 1 freeze b555ca48 retained); earlier checkpoints fe6ad30b (P1 safety), 4268f4e2 (P4a grammar lock), fa1599c6 (P2 contract v2), 42f19eec (P3/P5 bridge v2 + Adapter /4), 814b88c9 (P4b grammar G1–G7), 94893d72 (P6/P7 evaluation)
VERIFICATION = docs/evaluation/geometry/runs/hybrid-contract-v2/run.json; docs/evaluation/geometry/runs/hybrid-contract-v2/verification/full-t3/execution.json; docs/evaluation/geometry/runs/hybrid-contract-v2/verification/full-t3/post-t3-freeze-verify.json; docs/evaluation/geometry/runs/hybrid-contract-v2/verification/grammar/after-p4b-grammar.json; docs/evaluation/geometry/runs/hybrid-contract-v2/verification/evaluation/session3-evaluation-summary.json; docs/evaluation/geometry/runs/hybrid-contract-v2/INDEPENDENT_REVIEW.md
MODEL_REQUEST_COUNT = 0
CORRECTS = backend-hybrid-contract-unification (candidate_divergence.json chain tip; historical measurements and frozen corpora unchanged)
CORRECTED_BY = HYBRID_SESSION4A_READINESS

## WAVE_ID = backend-hybrid-contract-unification

REPORT = docs/evaluation/geometry/runs/backend-hybrid-contract-unification/report.md
ARTIFACT_DIRECTORY = docs/evaluation/geometry/runs/backend-hybrid-contract-unification/
CLASSIFICATION = DEVELOPMENT_EVALUATION_NOT_BLIND; OFFLINE_REPLAY; Backend Hybrid Session 2 (`GO_BACKEND_SESSION2_LOCAL_CONTRACT_RESEARCH`), local research only. Adapter /3 closure certificate + shared Registry Source Gate (legacy-labelled where the bridge cannot express the payload) + engine IR canonicalization. Session 1 family: bridge 49/49 (was 40/49), Adapter /3 same-payload wrong 18→0, invalid served 3→1 (owner decision D2), crash 1→0; contract parity 316 payloads 0 wrong / 0 disagreements. Contract change NOT implemented: CONTRACT_DECISION_PROPOSAL.md (D1–D6). No holdout, no live NLP.
CODE_COMMIT = 3553e4d45991954dd0fb8c0ac30bf5fb79a3ff51 (product); 5beb0e86 (candidate freeze, measured_system 96962736b4aed18ec13afd73d06fab822fe398d7bf5939babc9a3733e45c1af4, 115 files)
VERIFICATION = docs/evaluation/geometry/runs/backend-hybrid-contract-unification/evaluation.json; docs/evaluation/geometry/runs/backend-hybrid-contract-unification/session1-family-replay.json; docs/evaluation/geometry/runs/backend-hybrid-contract-unification/verification/red/red-receipts.json; docs/evaluation/geometry/runs/backend-hybrid-contract-unification/handoff.md
MODEL_REQUEST_COUNT = 0
CORRECTS = backend-hybrid-taxonomy-completion (candidate chain tip); TYPEDFACT_NEXT_ADAPTER3_SIMULATION (dev-corpus expectations A3-DEV-07/08 source defects served, A3-DEV-10 kept false refusal, A3-DEV-11 code order — frozen corpus bytes unchanged); backend-hybrid-continuation (Adapter /3 figures in EVALUATION_SUMMARY.md describe 82d3d255, not this code)
CORRECTED_BY = hybrid-contract-v2; PUBLICATION_SAFETY_REMEDIATION (tip-tree removal of verification/geometry-dir-first-run-before-fixes.log)

## WAVE_ID = backend-hybrid-continuation

REPORT = docs/evaluation/geometry/runs/backend-hybrid-continuation/BACKEND_HYBRID_ARCHITECTURE_DECISION.md
ARTIFACT_DIRECTORY = docs/evaluation/geometry/runs/backend-hybrid-continuation/
CLASSIFICATION = DEVELOPMENT_EVALUATION_NOT_BLIND; OFFLINE_REPLAY; research Session 1 continuation only. Recovered original Full T3 FAIL (C2b missing run_candidate_hash), preserved unchanged; metadata-only correction followed by independently reviewed bridge safety fixes. No live NLP evidence.
CODE_COMMIT = 8b5916e7309a8939f0c462367120360391ccb70c (inherited); ac719a5b597b4899c8ef1e159ca595e99d962a6c and 4f3aaea5e0d3b5c1fe1537bd3ddf4bc73cbe88ee (safety fixes)
VERIFICATION = docs/evaluation/geometry/runs/backend-hybrid-continuation/recovery-inventory.json; docs/evaluation/geometry/runs/backend-hybrid-continuation/planner-composition-final.json; docs/evaluation/geometry/runs/backend-hybrid-continuation/independent-review.md
MODEL_REQUEST_COUNT = 0
CORRECTS = typedfactnext-planner-bridge (candidate metadata, source/architecture claim qualification and missing Session 1 handoff; original result files unchanged)
CORRECTED_BY = backend-hybrid-bridge-safety

## WAVE_ID = backend-hybrid-bridge-safety

REPORT = docs/evaluation/geometry/runs/backend-hybrid-continuation/BACKEND_HYBRID_INTEGRATION_GAP_MATRIX.md
ARTIFACT_DIRECTORY = docs/evaluation/geometry/runs/backend-hybrid-bridge-safety/
CLASSIFICATION = OFFLINE_REPLAY; local backend boundary correction, same campaign and branch. Frozen provider contracts unchanged. Final candidate/T3 evidence is linked by continuation handoff when available.
CODE_COMMIT = 4f3aaea5e0d3b5c1fe1537bd3ddf4bc73cbe88ee
VERIFICATION = docs/evaluation/geometry/runs/backend-hybrid-bridge-safety/candidate_divergence.json
MODEL_REQUEST_COUNT = 0
CORRECTS = backend-hybrid-continuation (candidate metadata chain now follows corrected product bytes)
CORRECTED_BY = backend-hybrid-taxonomy-completion

## WAVE_ID = backend-hybrid-taxonomy-completion

REPORT = docs/evaluation/geometry/runs/backend-hybrid-continuation/BACKEND_SESSION1_HANDOFF.md
ARTIFACT_DIRECTORY = docs/evaluation/geometry/runs/backend-hybrid-taxonomy-completion/
CLASSIFICATION = BACKEND_HYBRID_INTEGRATION_READY_FOR_OWNER_REVIEW; OFFLINE_REPLAY; Gemini takeover refusal-taxonomy completion for TypedFactNext bridge safety fixes (b6684564ac4596da30819da5fcc4c875ebb1a640), candidate freeze 76a7ce33cc955a1e4a2e01d4d5374493c843d86c (measured_system tree_hash 13fd32b498ea9e47f23f01d0f4efc99b7f8d789ed6e59fe814c8fc4891d7e172 across 115 files), Independent Review Round 2 INDEPENDENT_REVIEW_PASS (0 BLOCKER, 0 IMPORTANT), and Authoritative Full T3 Attempt 3 FULL_PRODUCT_GATE_PASS (pytest 11505 passed, vitest 1156 passed, build PASS, demo 5/5, crash 6/6, post-T3 freeze verify MATCH). No guard weakened, no expected answer changed, frozen provider schemas and historical receipts preserved byte-identical.
CODE_COMMIT = b6684564ac4596da30819da5fcc4c875ebb1a640 (product); 76a7ce33cc955a1e4a2e01d4d5374493c843d86c (frozen candidate & Authoritative Full T3 Attempt 3 target)
VERIFICATION = docs/evaluation/geometry/runs/backend-hybrid-taxonomy-completion/candidate_divergence.json; docs/evaluation/geometry/runs/backend-hybrid-continuation/verification/full-t3-attempt3/execution.json; docs/evaluation/geometry/runs/backend-hybrid-continuation/verification/post-t3-freeze-verify/execution.json
MODEL_REQUEST_COUNT = 0
CORRECTS = backend-hybrid-bridge-safety (candidate metadata chain and refusal taxonomy completion for Full T3 Attempt 2 failures)
CORRECTED_BY = backend-hybrid-contract-unification

## WAVE_ID = typedfactnext-planner-bridge

REPORT = docs/evaluation/geometry/runs/typedfactnext-planner-bridge/PLANNER_COMPOSITION_EVALUATION.md
ARTIFACT_DIRECTORY = docs/evaluation/geometry/runs/typedfactnext-planner-bridge/
CLASSIFICATION = DEVELOPMENT_EVALUATION_NOT_BLIND; original Session 1 product and evaluation; Full T3 attempt 1 FAIL (1 failed, 11492 passed), not PASS
CODE_COMMIT = 8b5916e7309a8939f0c462367120360391ccb70c
VERIFICATION = docs/evaluation/geometry/runs/typedfactnext-planner-bridge/planner-composition-evaluation.json
MODEL_REQUEST_COUNT = 0
CORRECTS = simulation-demo6b-renderer-fix (candidate divergence only; original bytes unchanged)
CORRECTED_BY = backend-hybrid-continuation


## WAVE_ID = SCENE3D_HTML_VISUAL_PORT

REPORT = docs/evaluation/geometry/runs/scene3d-html-visual-port/FINAL_OWNER_HANDOFF.md
ARTIFACT_DIRECTORY = docs/evaluation/geometry/runs/scene3d-html-visual-port/
CLASSIFICATION = SCENE3D_HTML_VISUAL_FIDELITY_READY_FOR_OWNER_REVIEW (owner SGK reference matphanghinhchot.html ported as SGK_REFERENCE: unlit two-pass shells, terracotta section fill 0.32 by owner decision, dashed violet plane border, screen-sized right-angle marks, role-styled labels, ivory canvas; owner V6.2 WIP checkpointed verbatim at 3bfc8dd0; independent review PASS_WITH_LIMITS, findings fixed; human visual approval NOT_APPROVED)
CODE_COMMIT = 852f650158635b6dc402d4cfc905cbdcbbaebe43 (product, frontend only); candidate 13d28b844925ee0c9adb02698b54597c8f9d6eee; unchanged 114-file measured tree 9bf35a1d6f4c3b3e90228964a3b5ee96288de29efcb3f580f22c6f126489bd9a; NO_BUMP
VERIFICATION = docs/evaluation/geometry/runs/scene3d-html-visual-port/verification/full-t3/execution.json + docs/evaluation/geometry/runs/scene3d-html-visual-port/verification/orbit-gate/ORBIT_GATE.json + docs/evaluation/geometry/runs/scene3d-html-visual-port/verification/section-fill/receipt.json + docs/evaluation/geometry/runs/scene3d-html-visual-port/verification/html-vs-algosim/receipt.json + docs/evaluation/geometry/runs/scene3d-html-visual-port/INDEPENDENT_REVIEW.md
MODEL_REQUEST_COUNT = 0
CORRECTS = SCENE3D_UNIFIED_VISUAL_LANGUAGE_W01 (palette/material policy superseded by SGK_REFERENCE in docs/architecture/SCENE3D_VISUAL_LANGUAGE.md; orbit-gate allocation regression of the uncommitted V6.2 session fixed; historical artifact bytes unchanged)
CORRECTED_BY = VISUAL_HYBRID_INTEGRATION (frontend label rewrite in kyHieu removed; docs/evaluation/geometry/runs/visual-hybrid-integration/GEOMETRY_LABEL_AUTHORITY_FIX.md)

## WAVE_ID = SCENE3D_UNIFIED_VISUAL_LANGUAGE_W01

REPORT = docs/evaluation/geometry/runs/scene3d-unified-visual-language/report.md
ARTIFACT_DIRECTORY = docs/evaluation/geometry/runs/scene3d-unified-visual-language/
CLASSIFICATION = SCENE3D_UNIFIED_VISUAL_LANGUAGE_READY_FOR_HUMAN_REVIEW (local-only semantic material tokens from DESIGN.md across every geometry family; A/B/C survey re-measured after the token-override defect with runtime probe + WebGL material checks; independent reviews rounds 3-5 with no open Critical/Important; authoritative Full T3 PASS; post-T3 freeze MATCH; human visual approval NOT_GRANTED)
CODE_COMMIT = 34a57d3540f82a78701b0f0caa8dbae746f266d1; candidate dd3bddd48dad7ff865d7c0442c50b6523d87d3c7; unchanged 114-file measured tree 9bf35a1d6f4c3b3e90228964a3b5ee96288de29efcb3f580f22c6f126489bd9a; changed frontend renderer locked by product_commit_sha
VERIFICATION = docs/evaluation/geometry/runs/scene3d-unified-visual-language/validation.json + docs/evaluation/geometry/runs/scene3d-unified-visual-language/browser-metrics.json + docs/evaluation/geometry/runs/scene3d-unified-visual-language/survey-validity.json + docs/evaluation/geometry/runs/scene3d-unified-visual-language/t3-attempt2/execution.json + docs/evaluation/geometry/runs/scene3d-unified-visual-language/post-t3-freeze/execution.json + docs/evaluation/geometry/runs/scene3d-unified-visual-language/handoff.md
MODEL_REQUEST_COUNT = 0
CORRECTS = GEOMETRIC_VISUAL_CORRECTNESS_FRAMING_W01 (semantic material palette: stable full-scene primary/secondary solid roles replace the visible-index teal override; one unlit section fill across polygon/circle/ellipse; historical artifact bytes unchanged)
CORRECTED_BY = SCENE3D_HTML_VISUAL_PORT (docs/evaluation/geometry/runs/scene3d-html-visual-port/FINAL_OWNER_HANDOFF.md)

## WAVE_ID = GEOMETRIC_VISUAL_CORRECTNESS_FRAMING_W01

REPORT = docs/evaluation/geometry/runs/geometric-visual-correctness-framing/report.md
ARTIFACT_DIRECTORY = docs/evaluation/geometry/runs/geometric-visual-correctness-framing/
CLASSIFICATION = GEOMETRIC_VISUAL_CORRECTNESS_READY_FOR_HUMAN_REVIEW (local-only geometric visual correctness, adaptive safe-area framing, dynamic camera-dependent curved rim visibility, Normal vs X-ray section depth honesty, multi-solid occlusion & D1 subscript identity, and demo title reconciliation under GO_GEOMETRIC_VISUAL_CORRECTNESS_LOCAL_ONLY; independent review PASS, authoritative Full T3 PASS, post-T3 freeze MATCH; human visual approval NOT_GRANTED)
CODE_COMMIT = ca84337e32c27c1116f5b1065ca45f2fcdf3e13c; candidate 7868db0aef3810e2089b5f8b8d6aecfb8b3e1400; 114-file measured tree 9bf35a1d6f4c3b3e90228964a3b5ee96288de29efcb3f580f22c6f126489bd9a; changed backend/frontend locked by product_commit_sha
VERIFICATION = docs/evaluation/geometry/runs/geometric-visual-correctness-framing/validation.json + docs/evaluation/geometry/runs/geometric-visual-correctness-framing/after/measurements.json + docs/evaluation/geometry/runs/geometric-visual-correctness-framing/before/measurements.json + docs/evaluation/geometry/runs/geometric-visual-correctness-framing/OWNER_VISUAL_FINDINGS.md + docs/evaluation/geometry/runs/geometric-visual-correctness-framing/review.md + docs/evaluation/geometry/runs/geometric-visual-correctness-framing/t3/execution.json + docs/evaluation/geometry/runs/geometric-visual-correctness-framing/post-t3-freeze/execution.json + docs/evaluation/geometry/runs/geometric-visual-correctness-framing/handoff.md
MODEL_REQUEST_COUNT = 0
CORRECTS = VISUAL_UX_FINAL_QUALITY_W01 (adaptive safe-area camera framing, true radius-R curved surface bounds, restrained curved rim thickness, dynamic camera-dependent quadric rim occlusion, Normal vs X-ray section depth honesty, multi-solid occluder passing & D1 notation, and demo title reconciliation; historical artifact bytes unchanged)
CORRECTED_BY = SCENE3D_UNIFIED_VISUAL_LANGUAGE_W01 (semantic material palette and stable solid roles; historical artifact bytes unchanged)

## WAVE_ID = VISUAL_UX_FINAL_QUALITY_W01

REPORT = docs/evaluation/geometry/runs/visual-ux-final-quality/report.md
ARTIFACT_DIRECTORY = docs/evaluation/geometry/runs/visual-ux-final-quality/
CLASSIFICATION = VISUAL_UX_FINAL_QUALITY_READY_FOR_GO_MAIN_REVIEW (local-only correctness-first presentation correction; original campaign not restarted; independent review PASS, authoritative Full T3 PASS, freeze MATCH)
CODE_COMMIT = 56328b17462e9c4e903dc17687da07243d06846d; candidate 9343e8d0d4c4cdf5bf0865e0a550c13f238f28b5; unchanged 114-file measured tree 91ac973ebc2d42041809d957c55e2829f875c05e649e35b7eee9ebeac1e5d26d; changed frontend locked by product_commit_sha
VERIFICATION = docs/evaluation/geometry/runs/visual-ux-final-quality/validation.json + docs/evaluation/geometry/runs/visual-ux-final-quality/verified/receipt.json + docs/evaluation/geometry/runs/visual-ux-final-quality/review.md + docs/evaluation/geometry/runs/visual-ux-final-quality/t3/execution.json + docs/evaluation/geometry/runs/visual-ux-final-quality/post-t3-freeze/execution.json + docs/evaluation/geometry/runs/visual-ux-final-quality/preservation-verification.json
MODEL_REQUEST_COUNT = 0
CORRECTS = SIMULATION_VISUAL_CONSISTENCY_LEARNING_UX_W01 (refusal/depth/analysis/actual-entry interpretation and candidate identity; historical artifact bytes unchanged)
CORRECTED_BY = GEOMETRIC_VISUAL_CORRECTNESS_FRAMING_W01 (adaptive camera framing, curved rim thickness/occlusion, Normal vs X-ray section depth, multi-solid occlusion/D1 notation, and demo identity reconciliation; historical artifact bytes unchanged)

## WAVE_ID = SIMULATION_VISUAL_CONSISTENCY_LEARNING_UX_W01

REPORT = docs/evaluation/geometry/runs/simulation-visual-consistency-learning-ux/report.md
ARTIFACT_DIRECTORY = docs/evaluation/geometry/runs/simulation-visual-consistency-learning-ux/
CLASSIFICATION = SIMULATION_VISUAL_CONSISTENCY_LEARNING_UX_READY_FOR_REVIEW (two-session integrated development campaign on research/simulation-visual-consistency-learning-ux from verified main 43247c9e9375a3dbf2b5223324a58e6f932ca596 under GO_SIMULATION_VISUAL_CONSISTENCY_LEARNING_UX_LOCAL; SIMULATION_VISUAL_UX_DEVELOPMENT_EVALUATION_NOT_BLIND). Session 1 (9341a857) unifies Scene3D visual semantics across polyhedra and curved solids (muted slate curved surfaces 0x647a96, BASE_REGION vs SECTION_REGION on circle3/ellipse3 with translucent amber section disk section_fill:<id>, auto-framing via khungNhinSuPham + radial bounding extents in diemHuuHan, raycast specificity HANG_CU_THE in pick-target.ts, canonical A'/B'/O'/R/h/r notations in adapter3_simulation.py). Session 2 (ec92c8ad + dbef5089) implements Mode A Simulation default hiding all final requested answers (defaultPanelOpen=false, visibleReadoutBadgesDefault=[]) and Mode B Mathematical Analysis (#geo3d-bang-phan-tich) with 8-category semantic classification (phanLoaiVat, phanTichToanHocCuaCanh). Real-browser Chromium WebGL evaluation across 14 families (13 served + 1 refusal, 92 after/*.png screenshots): D1..D10 = 1.0, 0 label collisions, 0 console/page errors, resetDiffFromDefault = 0. Independent review INDEPENDENT_REVIEW_PASS (0 BLOCKER, 0 IMPORTANT, 0 MINOR). Authoritative Full T3 at f5b6d152 FULL_PRODUCT_GATE_PASS (pytest 11,442, vitest 1,166, build PASS, demo 5/5, crash 6/6; post-T3 freeze MATCH).
CODE_COMMIT = 9341a85771dba79376b46e69ac531c413f507b55 (Session 1) · ec92c8ad81e52dcbf958f25184bea2958fd6be58 (Session 2) · dbef50896c848b93433048b0469f9a78b6a3dbda (final product commit); candidate freeze & Full T3 target f5b6d152370bf91bde798a1b4c6c06c8d4aa2a58 (measured_system tree_hash 91ac973ebc2d42041809d957c55e2829f875c05e649e35b7eee9ebeac1e5d26d across 114 files)
VERIFICATION = docs/evaluation/geometry/runs/simulation-visual-consistency-learning-ux/eval-summary.json + docs/evaluation/geometry/runs/simulation-visual-consistency-learning-ux/browser-after/visual_ux_acceptance_receipt.json + docs/evaluation/geometry/runs/simulation-visual-consistency-learning-ux/INDEPENDENT_REVIEW.md + docs/evaluation/geometry/runs/simulation-visual-consistency-learning-ux/t3/validation.json + docs/evaluation/geometry/runs/simulation-visual-consistency-learning-ux/FINAL_HANDOFF.md
MODEL_REQUEST_COUNT = 0
CORRECTS = SIMULATION_DEMO6B_RENDERER_FIX_W01 (candidate_divergence.json identity layer only; historical measurements and receipts unchanged)
CORRECTED_BY = VISUAL_UX_FINAL_QUALITY_W01 (correctness-first UX correction; no historical measurement rewrite)

## WAVE_ID = SIMULATION_DEMO6B_RENDERER_FIX_W01

REPORT = docs/evaluation/geometry/runs/simulation-demo6b-renderer-fix/report.md
ARTIFACT_DIRECTORY = docs/evaluation/geometry/runs/simulation-demo6b-renderer-fix/
CLASSIFICATION = SIMULATION_RENDERER_FIX_READY_FOR_GO_MAIN_REVIEW (local-only scoped renderer fix in scene3d-view.tsx + P0 raw-log byte-size reconciliation under GO_SIMULATION_DEMO6B_RENDERER_FIX_LOCAL_ONLY). P0 proves 4-way binary byte and SHA256 identity (31,647, 121,261, 28,606, 121,261 bytes) of original T3 logs across original runtime, corrective archive, Git blob 609cb877, and clean checkout, classifying simulation-evidence-repair/report.md byte figures (17,843, 1,303, 18,243, 332) as PROSE_REPORTING_METADATA_ERROR_ONLY. P3 role-based fix for interior auxiliary section polygons (daGiacPhu = polygon3 + AUXILIARY_SURFACE excluding CONSTRUCT_BASE; renderOrder=7, depthTest=false, two-pass LessEqualDepth/GreaterDepth border lines, synchronous camera-reset render/label projection) resolves demo6b td_sec_axial occlusion (defaultOwnPixels=3105, orbitOwnPixels=2041, selectAxialDiffPixels=20557, isolateAxialInkPixels=520548, resetDiffFromDefault=0 across all 8 positive demos; 53 PNGs, 0 errors). Independent review INDEPENDENT_REVIEW_PASS (0 BLOCKER, 0 IMPORTANT, 0 MINOR). New Full T3 at d2e6037b FULL_PRODUCT_GATE_PASS (pytest 11,439, vitest 1,156, build PASS, demo 5/5, crash 6/6; post-T3 freeze MATCH). Residual polyhedral/frustum mesh remains NOT_IMPLEMENTED, standalone cone_frustum BLOCKED_BY_KERNEL, ellipse browser scope BACKEND_ONLY.
CODE_COMMIT = 1ca20f4f51457f3457802bca042af76accd13698 (new renderer-fixed product commit; original product commit 3298b901d2246650535aa4028845ddc2a44892c4 preserved); frozen candidate & Full T3 target d2e6037b12580eed1503e911999d4bf981f2c0e4 (original candidate 5f4ee58c48011e9e5d38d3209f7c97250032a976 preserved; measured_system tree_hash 4d11a91790422b9508bc90921f4352687a4b8616c0f855886e76649d3a7dcf68 across 114 files)
VERIFICATION = docs/evaluation/geometry/runs/simulation-demo6b-renderer-fix/raw-log-size-reconciliation.json + docs/evaluation/geometry/runs/simulation-demo6b-renderer-fix/candidate-and-browser-inventory-reconciliation.json + docs/evaluation/geometry/runs/simulation-demo6b-renderer-fix/browser-original-runner/validation.json + docs/evaluation/geometry/runs/simulation-demo6b-renderer-fix/browser/validation.json + docs/evaluation/geometry/runs/simulation-demo6b-renderer-fix/t3/validation.json + docs/evaluation/geometry/runs/simulation-demo6b-renderer-fix/independent-review.md + docs/evaluation/geometry/runs/simulation-demo6b-renderer-fix/archive-integrity.json
MODEL_REQUEST_COUNT = 0
CORRECTS = SIMULATION_EVIDENCE_REPAIR_W01 (resolves open IMPORTANT finding on demo6b td_sec_axial visibility & camera reset diff, and additively corrects prose byte-size table in simulation-evidence-repair/report.md without mutating historical files)
CORRECTED_BY = typedfactnext-planner-bridge; SIMULATION_VISUAL_CONSISTENCY_LEARNING_UX_W01 (candidate identity layer; no historical measurement rewrite)

## WAVE_ID = SIMULATION_EVIDENCE_REPAIR_W01

REPORT = docs/evaluation/geometry/runs/simulation-evidence-repair/report.md
ARTIFACT_DIRECTORY = docs/evaluation/geometry/runs/simulation-evidence-repair/
CLASSIFICATION = SIMULATION_EVIDENCE_REPAIR_PARTIAL (local-only additive raw evidence repair, scope correction, and new browser/T3 reproduction under GO_SIMULATION_EVIDENCE_REPAIR_LOCAL_ONLY). Current capability matrix is capability-matrix.md: residual polyhedral/frustum mesh NOT_IMPLEMENTED, scalar residual volume distinct from rendering, standalone cone_frustum BLOCKED_BY_KERNEL, ellipse browser scope BACKEND_ONLY. New Full T3 at 48c34d88 FULL_PRODUCT_GATE_PASS (pytest 11,439, vitest 1,154, build PASS, demo 5/5, crash 6/6; post-T3 freeze MATCH). New browser reproduction 8 served + 1 refusal, 49 PNGs, 0 console/page errors; retains 1 OPEN IMPORTANT renderer finding (demo6b-curved-cone-frustum-cut td_sec_axial ownPixels=0, resetDiffFromDefault=239) without product/test code mutation. Original reports, screenshots, oracle data, hashes and classifications preserved.
CODE_COMMIT = 3298b901d2246650535aa4028845ddc2a44892c4; original candidate 5f4ee58c48011e9e5d38d3209f7c97250032a976; base source d86c72031d8fc85cd4eef62d9379cd1690ba1417; new Full T3 source 48c34d886579948aa9c28019dd0559fd100f6dcd
VERIFICATION = docs/evaluation/geometry/runs/simulation-evidence-repair/original-raw-manifest.json (ORIGINAL_RUNTIME_RAW_BYTES vs HISTORICAL_NORMALIZED_GIT_BLOB vs CORRECTIVE_RAW_ARCHIVE) + docs/evaluation/geometry/runs/simulation-evidence-repair/archive-integrity.json + docs/evaluation/geometry/runs/simulation-evidence-repair/t3/validation.json + docs/evaluation/geometry/runs/simulation-evidence-repair/verification/independent-review.md
MODEL_REQUEST_COUNT = 0
CORRECTS = SIMULATION_EVIDENCE_RECONCILIATION_W01 (raw archive portability, new execution provenance and current scope)
CORRECTED_BY = SIMULATION_DEMO6B_RENDERER_FIX_W01

## WAVE_ID = SIMULATION_EVIDENCE_RECONCILIATION_W01

REPORT = docs/evaluation/geometry/runs/simulation-evidence-reconciliation/report.md
ARTIFACT_DIRECTORY = docs/evaluation/geometry/runs/simulation-evidence-reconciliation/
CLASSIFICATION = Conditional GO MAIN preflight BLOCKED: original Full T3 stdout raw hashes match the source worktree but not Git blobs or a clean detached checkout because of line-ending conversion; authoritative demo inventory is 8 served scenes + 1 refusal with 49 screenshots, no browser-tested ellipse; reported DerivedSubSolidSpec/frustum_like support is absent from the committed implementation. Original evidence is unchanged. No merge, push, product change, or cleanup.
CODE_COMMIT = 3298b901d2246650535aa4028845ddc2a44892c4; candidate / Full T3 target 5f4ee58c48011e9e5d38d3209f7c97250032a976; inspected source d86c72031d8fc85cd4eef62d9379cd1690ba1417
VERIFICATION = docs/evaluation/geometry/runs/simulation-evidence-reconciliation/evidence.json (separate RAW_GIT_BLOB_SHA256 and RAW_WORKTREE_BYTES_SHA256 identities; clean detached reproduction)
MODEL_REQUEST_COUNT = 0
CORRECTS = SIMULATION_COVERAGE_VISUAL_VALIDATION (demo descriptions, browser scope, residual-mesh claims, and raw-log portability)
CORRECTED_BY = SIMULATION_EVIDENCE_REPAIR_W01

## WAVE_ID = SIMULATION_COVERAGE_VISUAL_VALIDATION

REPORT = docs/evaluation/geometry/runs/simulation-coverage-visual-validation/report.md
ARTIFACT_DIRECTORY = docs/evaluation/geometry/runs/simulation-coverage-visual-validation/
CLASSIFICATION = Two-session Simulation Coverage & Visual Validation campaign (`research/simulation-coverage-visual-validation` from `main` `bd8d6a9d`, `GO_SIMULATION_COVERAGE_VISUAL_VALIDATION_LOCAL_RESEARCH`): 7-level capability matrix across 15 geometric families (`SIMULATION_CAPABILITY_MATRIX.md`), P3 Scene3D rendering/tree/timeline fixes for `curved_solid`/`circle3`/`ellipse3`/`segment3`, P4 `typed-fact-next/1` + `hybrid-simulation-adapter/3` expansion to right circular cylinder, right circular cone (parallel circular + oblique elliptic sections + cone-frustum residual volume), and sphere (circular plane section) via `curved.py::KHOI_CONG`, 9 interactive demo envelopes (`demos/demo1..demo7*.json`), headless Chromium WebGL visual acceptance (`visual-acceptance-receipt.json`, `screenshots/`), and simulation-centered development evaluation (`DEVELOPMENT_EVALUATION_NOT_BLIND`, 15 cases: 10/10 positive, 5/5 negative, 0 wrong serves, 10/10 across all 8 simulation criteria); CACHE_VERSION 127 NO_BUMP, LLM_ONLY, flat, Hybrid product NO-GO
CODE_COMMIT = e05e6208 (Session 1 product) · 3298b901 (final product commit on research/simulation-coverage-visual-validation); candidate freeze & authoritative Full T3 5f4ee58c (measured_system tree_hash 4d11a91790422b9508bc90921f4352687a4b8616c0f855886e76649d3a7dcf68 across 114 files; FULL_PRODUCT_GATE_PASS: pytest 11,439 passed, vitest 1,154 passed, build PASS, demo 5/5, crash 6/6)
VERIFICATION = docs/evaluation/geometry/runs/simulation-coverage-visual-validation/verification/full-product-gate.json + verification/independent-review.md (INDEPENDENT_REVIEW_PASS) + visual-acceptance-receipt.json
MODEL_REQUEST_COUNT = 0 (offline only; ALLOW_LIVE_AI=0)
CORRECTS = WAVE3A_ADAPTER3_INTEGRATION (candidate_divergence.json only; historical measurements and receipts unchanged)
CORRECTED_BY = SIMULATION_EVIDENCE_RECONCILIATION_W01


## WAVE_ID = WAVE3A_ADAPTER3_INTEGRATION

REPORT = docs/evaluation/geometry/runs/wave3a-adapter3-integration/report.md
ARTIFACT_DIRECTORY = docs/evaluation/geometry/runs/wave3a-adapter3-integration/
CLASSIFICATION = Controlled reconciliation and integration of Wave 3A (`research/hybrid-wave3a-volume-reasoning`, `fe9f5554`) and `TypedFactNext + Adapter /3` (`main` `f2bc01e3`) on `research/integration-wave3a-adapter3` (`GO_WAVE3A_ADAPTER3_LOCAL_RECONCILIATION_ONLY`): unifies mathematical authority on `engine.py` (`geometry-function-engine/9`), delegating Adapter /3 (`hybrid-simulation-adapter/3`) single-solid volume squared certificates (`_the_tich2_khoi`), self-ratio refusal (`UNSUPPORTED_VOLUME_RATIO`), and residual-volume outward half-space containment & shared boundary face verification (`_mat_ngoai_khoi` -> `RESIDUAL_CONTAINMENT_UNPROVED`) to `engine.py`; preserves all historical Wave 3A (`volume-reasoning`) and Adapter /3 (`typedfact-next-adapter3-simulation`) receipts byte-for-byte; CACHE_VERSION 127 NO_BUMP, LLM_ONLY, flat, Hybrid product NO-GO
CODE_COMMIT = 4c282ecd (Wave 3A product) · 61d6f44b (Adapter /3 product) · fb63df66 (combined integration product commit on research/integration-wave3a-adapter3); candidate freeze e345e717 (measured_system tree_hash 817780925c278f3aeadb6ad393f65d737b9d244c62e7f382bd0b8d7f0b7d261e across 114 files); authoritative Full T3 cb09d8f9 FULL_PRODUCT_GATE_PASS (pytest 11,427 passed, vitest 1,150 passed, build PASS, demo 5/5, crash 6/6)
VERIFICATION = docs/evaluation/geometry/runs/wave3a-adapter3-integration/verification/authoritative-t3.json + verification/independent-review.md (INDEPENDENT_REVIEW_PASS)
MODEL_REQUEST_COUNT = 0 (offline only; ALLOW_LIVE_AI=0)
CORRECTS = VOLUME_REASONING and TYPEDFACT_NEXT_ADAPTER3_SIMULATION (candidate_divergence.json reconciliation; historical measurements and receipts unchanged)
CORRECTED_BY = SIMULATION_COVERAGE_VISUAL_VALIDATION (candidate identity layer; no historical measurement rewrite)


## WAVE_ID = TYPEDFACT_NEXT_ADAPTER3_SIMULATION

REPORT = docs/evaluation/geometry/runs/typedfact-next-adapter3-simulation/report.md
ARTIFACT_DIRECTORY = docs/evaluation/geometry/runs/typedfact-next-adapter3-simulation/
CLASSIFICATION = Simulation-First Contract Expansion (`typed-fact-next/1` + `hybrid-simulation-adapter/3`, integrated on `main` `f2bc01e3` under `GO_MAIN_TYPEDFACT_NEXT_ADAPTER3_OFFLINE_RESEARCH_ONLY`): unnamed cutting-plane section intersections (`sec:<section_id>:edge:<U>-<V>`, `notation=None`), derived sub-solids, two-phase IR folding (`_rebuild_folded_dung`), solid-qualified vertex identity (`solid_id::label`), and shared geometry verification; development evaluation (`DEVELOPMENT_EVALUATION_NOT_BLIND`, 16 cases) 10/10 positive exact, 6/6 negative refusals, 0 wrong serves, 4/4 executable Three.js Scene3D simulation demos; CACHE_VERSION 127 NO_BUMP, LLM_ONLY, flat, Adapter /2 unchanged, Hybrid product NO-GO
CODE_COMMIT = 54e61480 · 61d6f44b (final product); candidate freeze 09f97a28 (measured_system tree_hash 42f6ae2c8e290d00be2e11b439ca2499f58fe74cd84ab999e2cae2824c4b65d2 across 114 files); authoritative Full T3 80f47de9 (Attempt 3) and 7eadd56b (Attempt 4) FULL_PRODUCT_GATE_PASS
VERIFICATION = docs/evaluation/geometry/runs/typedfact-next-adapter3-simulation/verification/authoritative-t3.json + verification/independent-review.md (INDEPENDENT_REVIEW_PASS)
MODEL_REQUEST_COUNT = 0 (offline only; ALLOW_LIVE_AI=0)
CORRECTS = COMPOSITE_GEOMETRY (candidate_divergence.json only; historical measurements unchanged)
CORRECTED_BY = WAVE3A_ADAPTER3_INTEGRATION (candidate identity reconciliation layer; no historical measurement rewrite); backend-hybrid-contract-unification (dev-corpus expectation layer A3-DEV-07/08/10/11; corpus bytes unchanged)


## WAVE_ID = VOLUME_REASONING

REPORT = docs/evaluation/geometry/runs/volume-reasoning/report.md
ARTIFACT_DIRECTORY = docs/evaluation/geometry/runs/volume-reasoning/
CLASSIFICATION = Hybrid Wave 3A exact composite volume reasoning (local, not integrated; GO_HYBRID_WAVE3A_LOCAL_RESEARCH): ask_volume_ratio (bac=0, dimensionless ordered ratio with VolumeRatioCertificate) and ask_residual_volume (bac=3, certified subtraction with ResidualVolumeCertificate: strict convexity, outward half-space containment, shared boundary face, 3D SAT interior disjointness, positive residual check; no fabricated residual 3D solid mesh in Scene3D); controlled development corpus (DEVELOPMENT_EVALUATION_NOT_BLIND, 32 cases) 18/18 positive exact (12/12 volume_ratio, 6/6 residual_volume, 20/20 goals), 14/14 negative refusals, 0 wrong serves; BH2C external holdout (untouched) 11/11 positive on both routes, 13/13 negative refusals, 0 diffs; Wave 2C dev 16/16, SGH-01..18 10/10, SG-1..SG-6 30/30, BH2A 11/12 + sentinel + variant, NLU GOLD 60 rows all 0 diffs; Registry /11, Planner /11, Engine /9, Adapter /2, all 5 provider surface fingerprints unchanged; CACHE_VERSION 127 NO_BUMP, LLM_ONLY, flat, Hybrid product NO-GO
CODE_COMMIT = 2e277e6e · 4c282ecd (final product; review round 1 IMPORTANT-01 self-ratio refusal); superseded freeze 817b1730 (99cef1a9…); final candidate freeze 0a4b6d70 (measured_system tree_hash df262376b3f2de7bcb0c295932c7c867a7ee2bf268ed9408071e5953ee9fc821 across 112 files)
VERIFICATION = docs/evaluation/geometry/runs/volume-reasoning/verification/authoritative-t3.json (FULL_PRODUCT_GATE_PASS at 373116d2, attempt 2; attempt 1 test-taxonomy registration retained) + verification/independent-review.md (round 2 INDEPENDENT_REVIEW_PASS)
MODEL_REQUEST_COUNT = 0 (offline only; ALLOW_LIVE_AI=0)
CORRECTS = COMPOSITE_GEOMETRY (candidate_divergence.json only; historical measurements and BH2C blind receipts unchanged)
CORRECTED_BY = WAVE3A_ADAPTER3_INTEGRATION (candidate identity reconciliation layer; no historical measurement rewrite)


## WAVE_ID = COMPOSITE_GEOMETRY

REPORT = docs/evaluation/geometry/runs/composite-geometry/report.md
ARTIFACT_DIRECTORY = docs/evaluation/geometry/runs/composite-geometry/
CLASSIFICATION = Hybrid Wave 2C composite geometry (local, not integrated; GO_HYBRID_WAVE2C_LOCAL_RESEARCH): derived sub-pyramids on constructed bases in one root Gram chart + explicit shared-face sub-pyramids, independent Gram volume certificates; development corpus (not blind) 16/16 exact vs main 0/16, 14/14 correct refusals, 0 false serves; SGH-01..18 KNOWN_REGRESSION 10/10 positive, 16/16 goals, 5/5 negative; SG-1..SG-6 30/30 and BH2A unchanged; NLU GOLD 0 changed; review BLOCKER (regular derived pyramid on a rectangle) fixed; CACHE_VERSION 127 NO_BUMP, LLM_ONLY, flat, Adapter /2, Hybrid product NO-GO
CODE_COMMIT = 739a833a · deeb1748 · 050bb353 (final product); superseded freezes 503c9d6e (c1453c29…), af26fd03 (cbec8970…); final candidate freeze 962b9723 (measured_system tree_hash 3e6c403cff0e2c4ae96c4a541f97ecbe92f1efd821e08d5fdb1572d4ee823ab9 across 112 files)
VERIFICATION = docs/evaluation/geometry/runs/composite-geometry/verification/authoritative-t3.json (FULL_PRODUCT_GATE_PASS at 0acfa9e9, attempt 2; attempt 1 harness failure retained) + verification/independent-review.md (round 2 INDEPENDENT_REVIEW_PASS)
MODEL_REQUEST_COUNT = 0 (offline only; ALLOW_LIVE_AI=0)
CORRECTS = SOURCE_GATE_FOLLOWUP_AB (candidate_divergence.json only; historical measurements unchanged)
CORRECTED_BY = NONE


## WAVE_ID = SOURCE_GATE_FOLLOWUP_AB

REPORT = docs/evaluation/geometry/runs/source-gate-followup-ab/report.md
ARTIFACT_DIRECTORY = docs/evaluation/geometry/runs/source-gate-followup-ab/
CLASSIFICATION = Source Gate Follow-up A+B targeted defect closure (local branch research/hybrid-source-gate-followup-ab from main 97cfff9c; owner scope GO_SOURCE_GATE_FOLLOWUP_AB_LOCAL_IMPLEMENTATION): Fix A (_kiem_don_vi_hoi and _kiem_du_kien_cau_hoi include _mau_hoi_tat_ca() and auxiliary effect-chain goal spans buoc so multi-goal sentences with unnamed described-point contracts do not misparse a subsequent goal's plane operand as an invalid unit annotation QUESTION_CONTEXT_UNSUPPORTED: SGH-04, SGH-09) and Fix B (_C_DOAN/_C_VUONG/_C_NOI accept "với", and _kiem_nguon_dong + _cau_tien_de_dong_hop_le validate compound premise spans on the line_ref / MAT_HAI_DUONG slice when every clause is parsed by _phan_tich_cau with zero opaque "mo" clauses and backed 1-to-1 by validated calls in calls: SGH-02, SGH-10, diagnostic BH2A-03-variant-ABCD); SGH-01..18 post-feedback regression (POST_FEEDBACK_REGRESSION, not blind; original blind SGH receipt preserved untouched): 10/10 positive served (16/16 math goals exact, 14/16 strict tuple), 5/5 negative exact refusal, 1/2 ambiguous (SGH-16 refused, SGH-17 oracle discrepancy unchanged), 1/1 out-of-scope refused, 0 false serves; BH2A-01..18 known regression: 11/12 positive + sentinel BH2A-13 (a²√3) + diagnostic BH2A-03-variant-ABCD served a√10, 5/5 negative refused; SG-1..SG-6 locked corpus 18/18 positive (21/21 goals), 12/12 negative refused; 174-row regression and 41/41 Adapter /2 fixtures unchanged; versions geometry-functions/9, geometry-fact-planner/10, geometry-function-engine/7, hybrid-preview-adapter/2 unchanged; CACHE_VERSION 127 (NO_BUMP), LLM_ONLY default, flat surface unchanged, Hybrid product NO-GO
CODE_COMMIT = 68acc140 (product commit on research/hybrid-source-gate-followup-ab); final candidate freeze b5e80380 (measured_system tree_hash de66bd5ca6ee798dab043a1a1a7e79fc635aff5b2c5259de8878fe8f66bcae50 across 112 files; supersedes 0512dbc53e09696dfecee4cec8ed360af4ad66d8816c782c2993c3617a0d2583); authoritative Full T3 b0b2a3c3 FULL_PRODUCT_GATE_PASS (verification/authoritative-t3.json; pytest 11,347 passed, vitest 1,146 passed, build PASS, demo 5/5, crash 6/6); independent review PASS (verification/independent-review.md)
VERIFICATION = docs/evaluation/geometry/runs/source-gate-followup-ab/handoff.md
MODEL_REQUEST_COUNT = 0 (offline only; ALLOW_LIVE_AI=0)
CORRECTS = SOURCE_GATE_HARDENING (candidate_divergence.json only; historical measurements and first official SGH blind evaluation record unchanged)
CORRECTED_BY = NONE

## WAVE_ID = SOURCE_GATE_HARDENING

REPORT = docs/evaluation/geometry/runs/source-gate-hardening/report.md
ARTIFACT_DIRECTORY = docs/evaluation/geometry/runs/source-gate-hardening/
CLASSIFICATION = Route D source gate hardening SG-1..SG-6 (integrated on main under GO_MAIN_SOURCE_GATE_HARDENING_CONDITIONAL for offline research integration ONLY): locked corpus 18/18 VERIFIED (21/21 goals), 12/12 correct refusals, 0/30 wrong serves vs main 1/18 (first candidate 16/18 — two cases fixed after seen, not blind); BH2A-01..18 as a KNOWN regression (texts verbatim, facts RECONSTRUCTED, 16/18 reconciled with Gemini) 11/12 positives, sentinel BH2A-13 served a²√3, 5/5 negatives, 0 false serves vs 3/12; SGH-01..18 original blind evaluation (before feedback-based fixes): 6/10 positive, 10/16 mathematically correct goals, 8/16 strict tuple (dim field semantics), 5/5 negative exact refusal, 1/2 ambiguous, SGH-17 oracle discrepancy adjudicated separately without manifest edit, 4 false refusals (SGH-02, 04, 09, 10), strict preregistered SGH threshold NOT MET, 2 remaining defect classes (_kiem_don_vi_hoi unnamed described-point goal boundary; _kiem_nguon_dong compound premise on line_ref slice) NOT FIXED; 174-row regression unchanged; NLU gold L27 served, L28 code change (declared layer); surfaces unchanged; CACHE_VERSION 127; Hybrid product NO-GO
CODE_COMMIT = 24103909..b6b61061 (initial SG-1..SG-6 + review rounds 1–6) and 81e91ebb..602316ed (Full-T3 follow-up + source-level vertex-count gate _kiem_so_dinh_nguon across review rounds T3-1..T3-11); final candidate freeze c5a83b74 (measured_system tree_hash 0512dbc53e09696dfecee4cec8ed360af4ad66d8816c782c2993c3617a0d2583 across 112 files; supersedes 19 earlier freezes); authoritative Full T3 2d0641f4 FULL_PRODUCT_GATE_PASS; independent review PASS (verification/independent-review.md)
VERIFICATION = docs/evaluation/geometry/runs/source-gate-hardening/handoff.md (T3 + independent review receipts)
MODEL_REQUEST_COUNT = 0 (offline only; ALLOW_LIVE_AI=0)
CORRECTS = INDEPENDENT_NLU_EXTRACTION_EVALUATION gold by a declared layer only (results/historical-gold-delta.json: L27, L28); locked fixtures G7/N13 by declared current outcomes in their tests; no frozen file edited
CORRECTED_BY = NONE

## WAVE_ID = GEOMETRY_CAPABILITY_EXPANSION

REPORT = docs/evaluation/geometry/runs/geometry-capability-expansion/report.md
ARTIFACT_DIRECTORY = docs/evaluation/geometry/runs/geometry-capability-expansion/
CLASSIFICATION = Hybrid Wave 2B geometry capability expansion (local, not integrated): divide_segment ratio points, plane through a point ⊥ a line + section (declared decomposition over existing primitives), right-trapezoid base, oblique prism; dev corpus 12/12 VERIFIED against an independent oracle (16/16 goals), 8/8 correct refusals, 0/20 false serves vs pre-run main 0/12; 174-row regression unchanged, NLU gold D04 served √6 (declared layer); flat/TypedFact/v3/route A surfaces unchanged; CACHE_VERSION 127 kept, LLM_ONLY default, Hybrid product NO-GO
CODE_COMMIT = 08596652 (product) + e9ec0f40 (independent-review fixes); candidate freeze b8e3f112 (measured_system tree_hash 520d414423788f3e9eabfcc5813968a50209b155f560baad8994b1747444730c across 112 files; supersedes 56eff5c3 / 233de890…)
VERIFICATION = docs/evaluation/geometry/runs/geometry-capability-expansion/handoff.md (T3 + independent review receipts)
MODEL_REQUEST_COUNT = 0 (offline only; ALLOW_LIVE_AI=0)
CORRECTS = INDEPENDENT_NLU_EXTRACTION_EVALUATION gold by a declared layer only (results/historical-gold-delta.json: D04); no frozen file edited
CORRECTED_BY = NONE

## WAVE_ID = GOAL_DIRECTED_FUNCTION_COMPOSITION

REPORT = docs/evaluation/geometry/runs/goal-directed-function-composition/report.md
ARTIFACT_DIRECTORY = docs/evaluation/geometry/runs/goal-directed-function-composition/
CLASSIFICATION = Hybrid Wave 2A goal-directed function composition (local, not integrated): centroid producer contract + angle goal contracts + route-B-only ask_angle_lines composed by typed slots; locked holdout 16/16 VERIFIED against an independent oracle (13/13 novel-combination problems, 8 signatures), 8/8 correct refusals, 0/24 false positives; rule-based and no-composition 2/16, pre-run main 1/16; supplementary 174-row depth ablation 70/61/41; Adapter /2 41/41 (declared identity pairs only); CACHE_VERSION 127 kept, LLM_ONLY default, flat surface unchanged, Hybrid product NO-GO
CODE_COMMIT = a45a043f · b70e4769 (final product; review N-1 request-coverage fix); holdout lock 50ac258a; superseded candidate 594870fc (cddd83b8…); final candidate freeze 3a57f5d3 (measured_system tree_hash e2109ef1cde5deaf9624acd19d19a622dc8d8e5747b749e146ad93996e728766 across 112 files); evaluation 5f2e8390, re-run on the final candidate in results/evaluation-final-candidate/ (identical metrics)
VERIFICATION = docs/evaluation/geometry/runs/goal-directed-function-composition/authoritative-t3.json (FULL_PRODUCT_GATE_PASS at 9f46a637; review round 2 INDEPENDENT_REVIEW_PASS in review.md)
MODEL_REQUEST_COUNT = 0 (offline only; ALLOW_LIVE_AI=0)
CORRECTS = CONTRACT_DRIVEN_GOAL_COMPOSITION and INDEPENDENT_NLU_EXTRACTION_EVALUATION baselines by DECLARED re-measured deltas only (results/historical-regression-delta.json: 6/174 rows, dev05 in 4 PILOT cells; results/historical-gold-delta.json: D09, D12, L19, L29 refusal codes); no frozen file edited
CORRECTED_BY = NONE

## WAVE_ID = SEGMENT_WITNESS_CACHE_INVALIDATION

REPORT = docs/evaluation/geometry/runs/segment-witness-cache-invalidation/report.md
ARTIFACT_DIRECTORY = docs/evaluation/geometry/runs/segment-witness-cache-invalidation/
CLASSIFICATION = CACHE_VERSION 126 -> 127 for Wave 1 served segment3.perpendicular_witness (genuine v126 rows from main f0560449 were stale valid hits; cache decision + probe v2 in this run's cache/, first decision kept in the Wave 1 run's cache/) + Path A witness provenance labels corrected + dead Path A prism branch revived (review IMPORTANT-1); LLM_ONLY default, Adapter /2, model surface unchanged, Hybrid product NO-GO
CODE_COMMIT = 2635cbd6 · 008918cb (final product commit; measured 8cb9857f… across 112 files); superseded candidate f8ac1ec7 (verification/superseded-t3-f8ac1ec7.json); final candidate freeze 1117cfd4 (clean detached T3 FULL_PRODUCT_GATE_PASS 10986/0 backend + 1146/0 frontend; independent review round 2 INDEPENDENT_REVIEW_PASS)
VERIFICATION = docs/evaluation/geometry/runs/segment-witness-cache-invalidation/authoritative-t3.json
MODEL_REQUEST_COUNT = 0 (offline only; ALLOW_LIVE_AI=0)
CORRECTS = HYBRID_ARCHITECTURE_WAVE1_EXACT_CERTIFICATES_PLANNER (cache decision NO_BUMP and candidate_divergence.json; its measurements at fd310cd9 / 77b05def unchanged)
CORRECTED_BY = NONE

## WAVE_ID = HYBRID_ARCHITECTURE_WAVE1_EXACT_CERTIFICATES_PLANNER

REPORT = docs/evaluation/geometry/runs/hybrid-architecture-wave1-exact-certificates-planner/report.md
ARTIFACT_DIRECTORY = docs/evaluation/geometry/runs/hybrid-architecture-wave1-exact-certificates-planner/
CLASSIFICATION = BATCH_B_AND_ARCH_WAVE1_READY_FOR_REVIEW (Batch B 3/3 worktrees safely removed reclaiming 5.2670 GiB / 6.9562 GiB cumulative; Wave 1A exact Fraction Gram-metric perpendicularity certificates + Path A segment3 witness emission + point3 guard; Wave 1B dependency-aware deterministic planner call ordering with fail-closed dangling/cycle rejection; 41/41 Adapter /2 fixtures preserved; independent review INDEPENDENT_REVIEW_PASS; clean detached T3 FULL_PRODUCT_GATE_PASS 10970/0 backend + 1146/0 frontend; CACHE_VERSION 126, LLM_ONLY default unchanged, Hybrid product NO-GO)
CODE_COMMIT = 222cd541 · 29a7b8c8 · 681e0473 · fd310cd9 (final product commit); candidate freeze 77b05def (measured_system tree_hash 534c726a4379700be0035752f4925d1ee5573e6d2db1718c07053f2e14ab7bfa across 112 files)
VERIFICATION = docs/evaluation/geometry/runs/hybrid-architecture-wave1-exact-certificates-planner/authoritative-t3.json
MODEL_REQUEST_COUNT = 0 (offline only; ALLOW_LIVE_AI=0)
CORRECTS = HYBRID_OFFLINE_READINESS_FINALIZATION (candidate_divergence.json only; historical measurements unchanged)
CORRECTED_BY = SEGMENT_WITNESS_CACHE_INVALIDATION (cache decision NO_BUMP superseded by 127; candidate identity layer; no historical measurement rewrite)

## WAVE_ID = HYBRID_OFFLINE_READINESS_FINALIZATION

REPORT = docs/evaluation/geometry/runs/hybrid-offline-readiness-finalization/handoff.md
ARTIFACT_DIRECTORY = docs/evaluation/geometry/runs/hybrid-offline-readiness-finalization/
CLASSIFICATION = HYBRID_OFFLINE_READINESS_PARTIAL · SIMULATION_FIRST_UX_READY_FOR_HUMAN_REVIEW (source-length/vector-zero + CACHE_VERSION 126 + HFOI-F3/F5/F6 + simulation-first learner UX across Path A & Path B + 41/41 fixtures + 12/12 independent oracle + dual-path desktop/compact browser verification + clean detached T3 FULL_PRODUCT_GATE_PASS verified; integrated on main f0560449; HFOI-F4 exact relation operands in Adapter /2 and production Hybrid caller remain open by design; LLM_ONLY default unchanged, Hybrid product NO-GO)
CODE_COMMIT = c55374cc · 479e04d5 · 9d17557e · cc07f512 · 8bcb9d8e · 531b7143 · 794563cb · 8ee9e3eb · 2af99e0e · aa458cc3 (final product commit); test/receipt alignment 00b7bba4 · efbdc5a7 · c603b489; candidate freeze c2cf643b (tree_hash cb11bc7757466bd6c52cd063e975c4540514bac6c49acc70c4d4dfca7fff660c, 111 files; previous authoritative candidate f8423d4b receipts preserved)
VERIFICATION = docs/evaluation/geometry/runs/hybrid-offline-readiness-finalization/run.json
MODEL_REQUEST_COUNT = 0 (offline only; ALLOW_LIVE_AI=0)
CORRECTS = SCENE3D_METRIC_BOUNDARY (candidate_divergence.json only; historical measurements unchanged)
CORRECTED_BY = HYBRID_ARCHITECTURE_WAVE1_EXACT_CERTIFICATES_PLANNER (candidate identity layer; no historical measurement rewrite)

## WAVE_ID = EXTRACTION_V2_INTEGRATION_RECORD

REPORT = docs/evaluation/geometry/runs/extraction-v2-integration-record/report.md
ARTIFACT_DIRECTORY = docs/evaluation/geometry/runs/extraction-v2-integration-record/
CLASSIFICATION = CORRECTION_LAYER (docs only; records what of Semantic Extraction v2 actually reached main)
CODE_COMMIT = NONE (records e4fff851 + aa0da02b + 0507cb01 on main via merge a94a54d0; prompt v2 69fa9be8 not on main)
VERIFICATION = docs/evaluation/geometry/runs/extraction-v2-integration-record/run.json
MODEL_REQUEST_COUNT = 0
CORRECTS = HYBRID_SEMANTIC_EXTRACTION_V2 (CLASSIFICATION "integration PENDING_OWNER_GO" and CODE_COMMIT 69fa9be8 predate the owner disposition; handoff.md full-branch integration text did not happen; the untracked integration.md draft citing t3-safety.json, 6a4414d5 and e3827c00 is not adopted). Original files unchanged.
CORRECTED_BY = NONE

## WAVE_ID = SCENE3D_METRIC_BOUNDARY

REPORT = docs/evaluation/geometry/runs/scene3d-metric-boundary/handoff.md
ARTIFACT_DIRECTORY = docs/evaluation/geometry/runs/scene3d-metric-boundary/
CLASSIFICATION = F2_METRIC_BOUNDARY_CLOSEOUT (whole-envelope rejection before acceptance/history; M2 #7 domain-blind store retained; Hybrid product NO-GO; authoritative gate status in run.json, which records HUMAN_VISUAL_REVIEW_PENDING as of the measurement and stays unchanged) · 2026-10-18: owner HUMAN_VISUAL_REVIEW_PASS for P0–P3 on the provided sample scenes only, and GO_MAIN_SCENE3D: fast-forward to main 551a3541, pushed (record in the local untracked runs/scene3d-go-main/handoff.md); no Product End-to-End PASS
CODE_COMMIT = cb1f4954; test-only lifecycle follow-up 216bbf84; clean refreeze/candidate 14c26f3f (111 measured files, tree 045a8a628c7923d68d6eae6446a30d24be08d900f673293b8e74661a21c44ccc; candidate 2160fbcf superseded after failed T3)
VERIFICATION = docs/evaluation/geometry/runs/scene3d-metric-boundary/run.json
MODEL_REQUEST_COUNT = 0 (offline)
CORRECTS = SCENE3D_PLANE_GRID_CAMERA (pre-main-audit.md §8: renderer fallback is not accepted-data rejection); HYBRID_PREVIEW_CONTRACT_HARDENING (candidate_divergence.json only; historical measurements unchanged)
CORRECTED_BY = HYBRID_OFFLINE_READINESS_FINALIZATION (candidate identity layer; no historical measurement rewrite)

## WAVE_ID = SCENE3D_PLANE_GRID_CAMERA

REPORT = docs/evaluation/geometry/runs/scene3d-plane-grid-camera/pre-main-audit.md
ARTIFACT_DIRECTORY = docs/evaluation/geometry/runs/scene3d-plane-grid-camera/
CLASSIFICATION = HISTORICAL_SCENE3D_AUDIT (T3 at 8e2235e7; F2 acceptance semantics superseded by correction below; human visual acceptance not granted)
VERIFICATION = docs/evaluation/geometry/runs/scene3d-plane-grid-camera/verification/authoritative-t3-8e2235e7.json
MODEL_REQUEST_COUNT = 0
CORRECTS = NONE
CORRECTED_BY = SCENE3D_METRIC_BOUNDARY

## WAVE_ID = HYBRID_PREVIEW_CONTRACT_HARDENING

REPORT = docs/evaluation/geometry/runs/hybrid-preview-contract-hardening/report.md
ARTIFACT_DIRECTORY = docs/evaluation/geometry/runs/hybrid-preview-contract-hardening/
CLASSIFICATION = PREVIEW_CONTRACT_HARDENING_VERIFIED (owner scope GO_HYBRID_PREVIEW_CONTRACT_HARDENING; review round 1 FAIL → fixed, round 2 PASS_WITH_FINDINGS; T3 FULL_PRODUCT_GATE_PASS at 8b17d170; preview refusal classification, proof-text backstop, offline envelope fixtures and the frontend data contract; Hybrid product NO-GO, LLM_ONLY default unchanged)
CODE_COMMIT = caf21513 (round 1) · bce21d8b (review fixes, product commit); candidate freeze f5f483bf (tree_hash 1b7a671326290f0b1da7d213d1399da2fe02ec7765f13f5057525362ff0f08fa, 111 files; earlier freeze 2a832ae2 = 53ea8830… superseded); fixtures aae168e6 (`fixtures-adapter-2/`; `fixtures/` of 0a199aa5 superseded)
VERIFICATION = docs/evaluation/geometry/runs/hybrid-preview-contract-hardening/run.json
MODEL_REQUEST_COUNT = 0 (offline; fixtures served through the endpoint with the network blocked)
CORRECTS = NONE
CORRECTED_BY = SCENE3D_METRIC_BOUNDARY (candidate identity layer; no historical measurement rewrite)

## WAVE_ID = HYBRID_ROUTE_D_PREVIEW_WIRING

REPORT = docs/evaluation/geometry/runs/hybrid-route-d-preview-wiring/report.md
ARTIFACT_DIRECTORY = docs/evaluation/geometry/runs/hybrid-route-d-preview-wiring/
CLASSIFICATION = ROUTE_D_PREVIEW_VERIFIED (owner scope GO_HYBRID_ROUTE_D_PREVIEW_WIRING; operator-only OFFLINE Route D preview; Codex GPT-6.1 work recovered at 902730b9, completed by Claude takeover; Hybrid product NO-GO, LLM_ONLY default byte-identical)
CODE_COMMIT = 902730b9 (Codex work as found) · af4bcf47 (takeover fixes) · 93390f58 (review fixes, product commit); candidate freeze dc8e25ba (tree_hash 4c1b9a270430773a0bafede1f86120ea92ad066accdd7163cbe405b50253142d, 111 files; earlier freeze 8ffa58f4 = 75af7b71… superseded)
VERIFICATION = docs/evaluation/geometry/runs/hybrid-route-d-preview-wiring/run.json
MODEL_REQUEST_COUNT = 0 (offline fixture data only; no provider transport exists in the preview)
CORRECTS = NONE
CORRECTED_BY = NONE

## WAVE_ID = HYBRID_PRE_MAIN_HARDENING

REPORT = docs/evaluation/geometry/runs/hybrid-pre-main-hardening/report.md
ARTIFACT_DIRECTORY = docs/evaluation/geometry/runs/hybrid-pre-main-hardening/
CLASSIFICATION = PRE_MAIN_HARDENING_VERIFIED (owner-approved GO_PRE_MAIN_BACKEND_SAFETY_HARDENING on research/hybrid-backend-integration 2620cffa; Hybrid off, LLM_ONLY default unchanged; independent review PASS 0 blocking; authoritative T3 FULL_PRODUCT_GATE_PASS at clean detached 1abc0a51 — verification/authoritative-t3.json)
CODE_COMMIT = 66328d22 (honest default-route guard) · 83e8390a (route-aware cache + per-call response contract) · 3afe2fdd (zero lengths, SPD Metric, 174-case answer regression); candidate freeze 81ba464f (product 3afe2fdd, tree_hash 7cd48f8c3d19299e95e5d31b341ec52120f0bc33b0e1ffc9cce03a2e9c37caf4, 110 files)
VERIFICATION = docs/evaluation/geometry/runs/hybrid-pre-main-hardening/run.json
MODEL_REQUEST_COUNT = 0 (offline only; ALLOW_LIVE_AI=0)
CORRECTS = HYBRID_BACKEND_INTEGRATION (cleanup-inventory.json: nonexistent SHA fdcf201c, research/hybrid-semantic-extraction-v2 wrongly SAFE_TO_DELETE with 14 unique commits, nonexistent nlu-extraction-eval, omitted branches/folders → cleanup-manifest.json; report claims: the "strict SPD metric guard" was test-only, "88/88 VERIFIED" is scene self-consistency not answer correctness, "174/174" locked status/code only; default-route guard test_Y was falsely green). Original files unchanged.
CORRECTED_BY = NONE

## WAVE_ID = HYBRID_BACKEND_INTEGRATION

REPORT = docs/evaluation/geometry/runs/hybrid-backend-integration/report.md
ARTIFACT_DIRECTORY = docs/evaluation/geometry/runs/hybrid-backend-integration/
CLASSIFICATION = COMBINED_BACKEND_VERIFIED_PENDING_MAIN_GO (integrating semantic-extraction-v3-runtime-revision bb014eb8, contract-driven-goal-composition a629ebee, and step-math-validation 0dd1da5c onto main 4abc4afb; 174/174 historical + 40/40 Slice A/B + 8/8 offline v3 cells + 148/148 baseline scenes + 88/88 combined scenes + 10/10 counterexamples PASS)
CODE_COMMIT = 7507312b (merge of semantic-extraction-v3-runtime-revision a94a54d0 + contract-driven-goal-composition 7507312b + step-math-validation f63dae86)
VERIFICATION = docs/evaluation/geometry/runs/hybrid-backend-integration/run.json (product_sha256 afab0a3ca3abfe3c3f7692d34be2aeadbd099b8d43b6543d8d234d19b5ef8443 across 110 files; historical v3 receipts at 6ba9033b… preserved untouched)
MODEL_REQUEST_COUNT = 0 (offline integration & verification only; ALLOW_LIVE_AI=0)
CORRECTS = NONE
CORRECTED_BY = HYBRID_PRE_MAIN_HARDENING

## WAVE_ID = STEP_MATH_VALIDATION

REPORT = docs/evaluation/geometry/runs/step-math-validation/report.md
ARTIFACT_DIRECTORY = docs/evaluation/geometry/runs/step-math-validation/
CLASSIFICATION = STEP_MATH_VALIDATED_BASELINE_AND_FROZEN_BACKEND (148/148 served scenes verified across 11 mathematical invariant categories, 5,105 checks, 10/10 fault-injection counterexamples caught)
CODE_COMMIT = 0dd1da5c (independent oracle.py, audit_step_math_validation.py, test_step_math_validation.py)
VERIFICATION = docs/evaluation/geometry/runs/step-math-validation/run.json
MODEL_REQUEST_COUNT = 0
CORRECTS = NONE
CORRECTED_BY = NONE

## WAVE_ID = CONTRACT_DRIVEN_GOAL_COMPOSITION

REPORT = docs/evaluation/geometry/runs/contract-driven-goal-composition/report.md
ARTIFACT_DIRECTORY = docs/evaluation/geometry/runs/contract-driven-goal-composition/
CLASSIFICATION = COMPLETE_LOCAL_CANDIDATE_READY_FOR_INTEGRATION_REVIEW (Slice A ask_area + Slice B ask_angle_line_plane contract-driven goal composition; 174/174 baseline + 40/40 new corpus PASS)
CODE_COMMIT = 1529faa7 (frozen branch HEAD a629ebee; product_sha256 540fc9d58b5ae060711aaacfb329b60f0bf18c44df3b1497faae432989ab1013)
VERIFICATION = docs/evaluation/geometry/runs/contract-driven-goal-composition/run.json
MODEL_REQUEST_COUNT = 0
CORRECTS = NONE
CORRECTED_BY = NONE

## WAVE_ID = SEMANTIC_EXTRACTION_V3_RUNTIME_REVISION

REPORT = docs/evaluation/geometry/runs/semantic-extraction-v3-runtime-revision/report.md
ARTIFACT_DIRECTORY = docs/evaluation/geometry/runs/semantic-extraction-v3-runtime-revision/
CLASSIFICATION = OFFLINE_COMPLETE_AUTHORITATIVE_T3_PASS_AWAITING_LIVE_PILOT_GO (8/8 offline receipts COMPLETE; stalled task bufr6nkj1 verified and terminated; held-out split disclosed as REUSED_DIAGNOSTIC_NOT_FRESH_BLIND; stopped at GO_LIVE_PILOT_REQUIRED)
CODE_COMMIT = 283813b2 (possessive separator in _SAU_HOP_LE + pre-route split isolation in run_schema_contract_evaluation.py); candidate freeze 4fdb6308; offline runner review fix da5b407d; protocol lock 2b955ead; offline receipts 04b0db37
VERIFICATION = verification/authoritative-t3-20261018.json (candidate 6ba9033b… MATCH; independent review review-gates/revision.json PASS; targeted 445 passed / 1 xfailed; clean detached T3 at 04b0db37 FULL_PRODUCT_GATE_PASS: backend 10508 passed, frontend 68 files / 1079 passed, build PASS, demo 5/5, crash audit 6/6)
MODEL_REQUEST_COUNT = 0 (offline GOLD/REPLAY only; live authorization NONE)
CORRECTS = SEMANTIC_EXTRACTION_SCHEMA_CONTRACT (runtime regex backtracking in _SAU_HOP_LE, pre-route PILOT/LOCKED split isolation, and bounded sequential offline runner; original frozen lock at 5c58774d preserved byte-for-byte)
CORRECTED_BY = NONE

## WAVE_ID = SEMANTIC_EXTRACTION_SCHEMA_CONTRACT

REPORT = docs/evaluation/geometry/runs/semantic-extraction-schema-contract/report.md
ARTIFACT_DIRECTORY = docs/evaluation/geometry/runs/semantic-extraction-schema-contract/
CLASSIFICATION = PARTIAL_PROTOCOL_RUNTIME_BLOCKER (0/8 completed offline receipts; original Claude task bufr6nkj1 remains active, stalled in frozen shared question grammar)
CODE_COMMIT = a28c2a19; candidate freeze f82414ce; protocol lock / measured source 5c58774d
VERIFICATION = verification/takeover-20261018.json (hashes/reviews MATCH; targeted 394 passed / 1 xfailed; full backend 10455 passed; frontend 1079; authoritative T3 NOT_RUN)
MODEL_REQUEST_COUNT = 0 (v3 takeover; GOLD/REPLAY are not extraction accuracy; no live authorization)
CORRECTS = NONE (new runtime blocker disclosed; previous reviews and measurements unchanged)
CORRECTED_BY = SEMANTIC_EXTRACTION_V3_RUNTIME_REVISION

## WAVE_ID = HYBRID_SEMANTIC_EXTRACTION_V2

REPORT = docs/evaluation/geometry/runs/hybrid-semantic-extraction-v2/report.md
ARTIFACT_DIRECTORY = docs/evaluation/geometry/runs/hybrid-semantic-extraction-v2/
CORRECTS = NONE (scorer /2 reported beside the frozen NLU scorer; its L01 artifact re-checked on the recorded receipt)
CORRECTED_BY = EXTRACTION_V2_INTEGRATION_RECORD (prompt v2 NO-GO; selective safety integration on main = e4fff851 + aa0da02b + 0507cb01; fields below are the original record)
CLASSIFICATION = RESEARCH_BRANCH · LIVE PILOT MEASURED (results/live-pilot-analysis.md) · LOCKED NOT RUN · integration PENDING_OWNER_GO
CODE_COMMIT = 69fa9be8 (route-B prompt v2 + bounded Source Grounding); protocol lock 6ceb2508
VERIFICATION_COMMIT = candidate b5406c91… MATCH at 108fc086; identities + offline receipts at c640cd14; T3 FULL_PRODUCT_GATE_PASS at fa6d792e and, merged with main 8427c879, at b7b7e89e (verification/t3-merged.json)
MODEL_REQUEST_COUNT = 24 (paired dev pilot, owner GO pilot only; est. USD 0.123); LOCKED not run

Fresh 36-case corpus (dev 12 / heldout 24, 34 Fraction oracles), scorer grounded-source-obligations/2 (independent
review NOT_READY → LOCK_READY). GOLD served correct dev 1→2/12, heldout 2→2/24, 0 unsafe; prompt effect NOT_MEASURED.

## WAVE_ID = SCENE3D_ANNOTATION_CORRECTNESS

REPORT = docs/evaluation/geometry/runs/scene3d-annotation-correctness/report.md
ARTIFACT_DIRECTORY = docs/evaluation/geometry/runs/scene3d-annotation-correctness/
CORRECTS = docs/evaluation/geometry/runs/scene3d-educational-finalization/report.md
CORRECTED_BY = NONE
CLASSIFICATION = SCENE3D_ANNOTATION_CORRECTNESS_INTEGRATED_ON_MAIN (`e218b5ef`, refreeze `b2352aae`; `integration.md`) · `HUMAN_VISUAL_REVIEW_PASS` (confirmed by user in session, 2026-10-17)
CODE_COMMIT = e218b5ef (frontend presentation-only: boundary-edge tangent alignment in `huongChanVuongGoc`, 2-segment textbook L-bracket + dash origin at foot in `vatNhanChung`, witness segment midpoint obstacles in `chieuNhan`; 0 backend/prompt changes)
VERIFICATION_COMMIT = 29127ba2 clean detached T3 FULL_PRODUCT_GATE_PASS (verification/t3-pass.json; pytest 10263 passed/1 skipped/2 deselected/9 xfailed, vitest 68 files/1079 passed, build PASS, demo 5/5 PASS, crash surface 6/6 PASS); candidate 57c7f5db… refrozen at b2352aae; independent review (review.md) PASS
MODEL_REQUEST_COUNT = 0

Mathematical audit and presentation fix across P1 (world-space `dot(u_world, v_world) = 0.000000` across all 9 witnesses; boundary-edge tangent alignment for `prism-midpoint-to-plane`; textbook 2-segment L-bracket + dash starting at foot $H$) and P2 (7-scene midpoint/solid/label verification, 3D distance $d_{3D}(C', (A'BD)) = 4/\sqrt{3} \approx 2.3094 > 0$ vs 2D perspective foreshortening at `(30°, 35°)`, and steep witness segment obstacle rects in `chieuNhan`). Verified across 68 Vitest files (1,079 tests), 30 full-size (`1280×900`) browser states, 6 comparison sheets (`visual/p1-cmp-*.png`), `scene3d-orbit-gate.mjs` `DAT`, and `hybrid-section-visual-check.mjs` PASS (`failures: []`). `DEFAULT_MODE = LLM_ONLY`, `CACHE_VERSION = 125`, Hybrid NO-GO.

## WAVE_ID = SCENE3D_EDUCATIONAL_FINALIZATION

REPORT = docs/evaluation/geometry/runs/scene3d-educational-finalization/report.md
ARTIFACT_DIRECTORY = docs/evaluation/geometry/runs/scene3d-educational-finalization/
CORRECTS = NONE
CORRECTED_BY = SCENE3D_ANNOTATION_CORRECTNESS (prose clarification for `marker: { u, v }` in report.md §2.3 EDU-4 and textbook 2-segment L-bracket refinement)
CLASSIFICATION = SCENE3D_EDUCATIONAL_FINALIZATION_INTEGRATED_ON_MAIN (`22df95d6`, merged `d4947610`, refreeze `7dc609bd`; `integration.md`) · `HUMAN_VISUAL_REVIEW_PASS` (confirmed by user in session, 2026-10-17)
CODE_COMMIT = 22df95d6 (shared frontend Scene3D modules EDU-1..EDU-8; 0 backend/prompt changes)
VERIFICATION_COMMIT = 8aabb4b9 clean detached T3 FULL_PRODUCT_GATE_PASS (verification/t3-pass.json; pytest 10263 passed/1 skipped/2 deselected/9 xfailed, vitest 68 files/1077 passed, build PASS, demo PASS, crash surface 6/6 PASS); candidate 57c7f5db… refrozen at 7dc609bd; independent review v2 (review.md) PASS 7/7
MODEL_REQUEST_COUNT = 0

49 full-size (`1280×900`) browser states across 12 scenes (`visual/after/audit-summary.json`, 0 console/page errors, 0 label overlaps, 0 unplaced annotations), 7 side-by-side comparison sheets (`visual/cmp-01..09-*.png`), `scene3d-orbit-gate.mjs` `DAT` on `p1`, `p6`, `p7` (`capPhat = 0`, `yen = 0.0°`), and `hybrid-section-visual-check.mjs` PASS (`failures: []`). `DEFAULT_MODE = LLM_ONLY`, `CACHE_VERSION = 125`, Hybrid NO-GO.

## WAVE_ID = INDEPENDENT_NLU_EXTRACTION_EVALUATION

REPORT = docs/evaluation/geometry/runs/independent-nlu-extraction-evaluation/report.md
ARTIFACT_DIRECTORY = docs/evaluation/geometry/runs/independent-nlu-extraction-evaluation/
CORRECTS = NONE
CORRECTED_BY = NONE
CLASSIFICATION = LIVE_BASELINE_MEASURED_INTEGRATED_ON_MAIN (b22c2269, pushed; integration.md) · locked: preregistered UNSAFE; correction layer corrections/ → P1 PASS, P2 NO
CODE_COMMIT = NONE (no product change; evaluation runner backend/scripts/run_nlu_extraction_evaluation.py)
VERIFICATION_COMMIT = candidate 57c7f5db… MATCH; live pilot at 6255a743, live locked at a9724519; review.md re-scored byte-identically
MODEL_REQUEST_COUNT = 76 (32 pilot + 44 locked; gemini-2.5-flash; est. USD 0.299)
CORRECTION_LAYER = corrections/scorer-unused-slots.json (beside, not instead of, results/live-locked/score.json)

Blind-authored corpus 60 (dev 16 / locked 44), oracle 56 values, implementer gold 319 facts; gold arm serves 8/44 locked.
Independence INDEPENDENT_AGENT_AUTHORED_NOT_HUMAN_VALIDATED. No live extraction claim until approval-request.md is GO.

## WAVE_ID = HYBRID_SEMANTIC_GROUNDING_RELIABILITY

REPORT = docs/evaluation/geometry/runs/hybrid-semantic-grounding-reliability/report.md
ARTIFACT_DIRECTORY = docs/evaluation/geometry/runs/hybrid-semantic-grounding-reliability/
CORRECTS = NONE (preregistration deviations recorded in corrections.json; current candidate divergence chains from Scene3D)
CORRECTED_BY = NONE
CLASSIFICATION = HYBRID_SEMANTIC_GROUNDING_INTEGRATED_ON_MAIN (bd20ac46, pushed; integration.md)
CODE_COMMIT = 94b3437b (final Registry/Engine; preserves Claude work plus review/historical fixes)
VERIFICATION_COMMIT = bd2dc080 clean detached T3 FULL_PRODUCT_GATE_PASS (verification/t3-attempt3.json; attempts 1–2 FAIL kept); candidate 57c7f5db… MATCH
MODEL_REQUEST_COUNT = 0

Offline authored Typed Facts:99 extraction cases (58 development +40 separate-author sentences mapped to41 cases),
13→0 wrong serves,21→16 false refusals; historical174 preserves answers/planner with two declared refusal-code changes.
Review hashes/results in review.md and verification/evaluation-summary.json. No human-held-out/live extraction claim;
Hybrid NO-GO, cache125, LLM_ONLY. Frozen input/oracle hashes at2e08922a verified unchanged.
Candidate metadata correction: run `candidate_divergence.json` CORRECTS its own initial `inputs/candidate_divergence.json`
(stale Scene3D fields only); original layer preserved, candidate hash unchanged.

## WAVE_ID = SCENE3D_VISUAL_CORRECTNESS

REPORT = docs/evaluation/geometry/runs/scene3d-visual-correctness/report.md
ARTIFACT_DIRECTORY = docs/evaluation/geometry/runs/scene3d-visual-correctness/
CORRECTS = NONE
CORRECTED_BY = NONE
CLASSIFICATION = SCENE3D_VISUAL_CORRECTNESS_INTEGRATED_ON_MAIN (ee9689e6, pushed; integration.md)
CODE_COMMIT = a7388a40 (merge of Gemini 0ef0a20a, frontend) + 08021881 (FE-4) + f07ea069 (CONTRACT-BE-1, route D)
VERIFICATION_COMMIT = 0a33fcc8 clean detached T3 FULL_PRODUCT_GATE_PASS (verification/t3-pass.json); candidate 43e877ed… refrozen at 8f437980
MODEL_REQUEST_COUNT = 0

Integration scenes (`visual/scenes.json`) regenerated from the integrated backend; Scene3D harness D3D11 + SwiftShader receipts in `visual/receipts/`. Technical rendering only; no human visual approval or Hybrid enablement implied.

## WAVE_ID = GENERALIZED_GOAL_ENTRY

REPORT = docs/evaluation/geometry/runs/generalized-goal-entry/report.md
ARTIFACT_DIRECTORY = docs/evaluation/geometry/runs/generalized-goal-entry/
CORRECTS = SCENE3D_ARCHITECTURE_VISUAL_RELIABILITY (interpretation only; scene-corrections.md)
CORRECTED_BY = NONE
CLASSIFICATION = GENERALIZED_GOAL_ENTRY_READY_FOR_INTEGRATION_DECISION
CODE_COMMIT = 193e634a (route D) + 289007a4 (Scene3D witness)
VERIFICATION_COMMIT = 5964f875 clean detached T3 FULL_PRODUCT_GATE_PASS (verification/t3-pass.json); candidate eaddb56c… refrozen at 297e6cce
MODEL_REQUEST_COUNT = 0

Preregistered new development corpus: length from an unnamed described point to one named point. Independent Fraction/Gram oracle; fixed/bounded/discovery baselines; production/removal/centroid/reversed/lying catalog variants. Exact report and final identities in the run package; no human approval or Hybrid enablement implied.

## WAVE_ID = GOAL_DIRECTED_FUNCTION_DISCOVERY

REPORT = docs/evaluation/geometry/runs/goal-directed-function-discovery/report.md
ARTIFACT_DIRECTORY = docs/evaluation/geometry/runs/goal-directed-function-discovery/
CORRECTED_BY = NONE
CORRECTS = NONE
CLASSIFICATION = FUNCTION_DISCOVERY_SLICE_READY_FOR_REVIEW
CODE_COMMIT = cfa27baa (route D: geometry_functions planner/registry/engine, ai/function_route; 9fec9f43 + review fixes)
VERIFICATION_COMMIT = e6c5b0f1 clean detached T3 FULL_PRODUCT_GATE_PASS (verification/t3-pass.json); candidate 093359c2… refrozen at 81315986; independent review PASS_WITH_FINDINGS (run report §7)
DOCUMENTATION_COMMIT_ROLE = SELF
MODEL_REQUEST_COUNT = 0

Preregistered (`66593504`) development corpus, NOT_HELD_OUT, independent Fraction/Gram oracle: NEW 9/9 positives exact, 15/16
negatives with the registered code (deviation D-1), 0 wrong served; FIXED (`2a3c0787`) and BOUNDED (`8c24cb52`) 0/9; NEW identical
to BOUNDED on 125 regression cases; registry ablation (no-midpoint, no-plane-ask, +centroid 3/3, reversed identical, lying contract
refused by the engine). Scene3D harness SwiftShader + Intel D3D11 `PASS_CORE_CAUSAL_RENDERING` (6 fixtures, 0 errors).

## WAVE_ID = SCENE3D_ARCHITECTURE_VISUAL_RELIABILITY

REPORT = docs/evaluation/geometry/runs/scene3d-architecture-visual-reliability/report.md
ARTIFACT_DIRECTORY = docs/evaluation/geometry/runs/scene3d-architecture-visual-reliability/
CORRECTED_BY = GENERALIZED_GOAL_ENTRY (scene-corrections.md; original artifacts unchanged)
CORRECTS = SCENE3D_VISUAL_PARITY_AUDIT
CLASSIFICATION = SCENE3D_ARCHITECTURE_IMPLEMENTATION_READY_FOR_REVIEW
CODE_COMMIT = SELF (frontend W1–W3 implementation on research/scene3d-visual-parity-audit; backend 55c657b8 unchanged)
VERIFICATION_COMMIT = SELF (Vitest 68 files / 1061 passed, Pytest geometry 7758 passed, Playwright 11/11 parity & oracle PASS, result-binding-visual-check PASS_CORE_CAUSAL_RENDERING; T3 NOT_RUN awaiting independent review)
DOCUMENTATION_COMMIT_ROLE = SELF
MODEL_REQUEST_COUNT = 0

Resolves all 2 CRITICAL, 5 IMPORTANT, and 2 NONBLOCKING W0 findings (`ISSUE-ARCH-SCENE3D-CONSTRUCTION-READABILITY`): `veKhongGian` transforms `o.perpendicular_witness` idempotently (`0.0` displacement across 11/11 cases); `scene3d-auxiliary.ts` preserves `perpendicular_witness.on` carrier lines (`gt_g`, `derived_H_line`) under default `aux=0` while hiding disposable planes (`mp1_gt_g`, `mp2_gt_g`) and off-solid translated points (`H`, `H1`); `hybrid-section-visual.tsx` enables `withSubEntities` by default (`after_same_all_rendered_objects = true` across all 9 harness cases); unselected `face` sub-entities act as transparent hit proxies; section sub-entities respect progressive `geometry_progress`; coincident points render `"B ≡ H"`; passive `surface` planes bound to defining points at `0.10` opacity; and W0 10/11 case metadata is reconciled (`section-MAB-trapezoid` included in both oracle and parity telemetry). Candidate not yet refrozen; no merge, no push.

## WAVE_ID = SCENE3D_VISUAL_PARITY_AUDIT

REPORT = docs/evaluation/geometry/runs/scene3d-visual-parity-audit/report.md
ARTIFACT_DIRECTORY = docs/evaluation/geometry/runs/scene3d-visual-parity-audit/
CORRECTED_BY = SCENE3D_ARCHITECTURE_VISUAL_RELIABILITY
CORRECTS = NONE
CLASSIFICATION = SCENE3D_W0_BASELINE_AUDIT_COMPLETE
CODE_COMMIT = NONE (product 55c657b8 unchanged)
VERIFICATION_COMMIT = 4b51fde8 (W0 baseline audit on f83b4ed1, candidate 30808cb0… verified)
DOCUMENTATION_COMMIT_ROLE = SELF
MODEL_REQUEST_COUNT = 0

W0 visual parity and readability baseline audit (`ISSUE-ARCH-SCENE3D-CONSTRUCTION-READABILITY`) across Product (`/`) and Playwright Harness (`/scripts/hybrid-section-visual.html`). Proved backend Scene IR coordinates, planes, projection feet, and distances are 100% exact in Gram metric $G$, and isolated 2 CRITICAL (`FINDING-B1`, `FINDING-B2`), 5 IMPORTANT (`FINDING-D1..D3`, `FINDING-C2`, `FINDING-E1`), and 2 NONBLOCKING (`FINDING-A1`, `FINDING-D4`) frontend mapping, renderer, and harness divergences. Reconciled in `SCENE3D_ARCHITECTURE_VISUAL_RELIABILITY` (W0 oracle had 10 cases omitting `section-MAB-trapezoid` while W0 parity telemetry had 11 cases).

## WAVE_ID = RESULT_BINDING_FINAL_ACCEPTANCE

REPORT = docs/evaluation/geometry/runs/result-binding-final-acceptance/report.md
ARTIFACT_DIRECTORY = docs/evaluation/geometry/runs/result-binding-final-acceptance/
CORRECTED_BY = NONE
CORRECTS = SHARED_ASK_GRAMMAR_SAFETY
CLASSIFICATION = FINAL_RESULT_BINDING_T3_PASS
CODE_COMMIT = 55c657b8 (product, independently code-reviewed)
VERIFICATION_COMMIT = 7f355a81 (refreeze checkpoint, candidate 30808cb0…, 110 files); T3 FULL_PRODUCT_GATE_PASS on a clean detached worktree at 7f355a81
DOCUMENTATION_COMMIT_ROLE = SELF
MODEL_REQUEST_COUNT = 0

Final refreeze (candidate 4b95dcc6… → 30808cb0…) from a clean detached worktree, with an append-only divergence layer chained through `corrects`. Authoritative T3 at the checkpoint: pytest 10046 passed / 0 failed (1 skipped, 2 deselected, 6 xfailed), vitest 1055/1055, build, demo 5/5, crash surface 6/6. The nine former candidate failures pass. Supplementary, not T3: locked corpus 18/18 and Benchmark 30 (19/9/0/2) byte-identical, two-line 45 (12/33) and 32 (11/21) identical except identity fields, grammar probe byte-identical (0 WRONG_SERVED), provider fingerprints unchanged. Integration readiness READY_FOR_REVIEW; no merge, no push.

## WAVE_ID = SHARED_ASK_GRAMMAR_SAFETY

REPORT = docs/evaluation/geometry/runs/shared-ask-grammar-safety/report.md
ARTIFACT_DIRECTORY = docs/evaluation/geometry/runs/shared-ask-grammar-safety/
CORRECTED_BY = RESULT_BINDING_FINAL_ACCEPTANCE
CORRECTS = SOURCE_BOUND_RESULT_PLANNING_FALSE_SERVE_FIX
CLASSIFICATION = SHARED_ASK_GRAMMAR_SAFETY_BLOCKED
CODE_COMMIT = 5f1b576c (product); 9ce1298f (harness)
VERIFICATION_COMMIT = 5fc1645c (freeze 4b95dcc6…); T3 NOT_RUN
DOCUMENTATION_COMMIT_ROLE = SELF
MODEL_REQUEST_COUNT = 0

The sentence-level reading of asking sentences, the closed bracketed/rounding/unit grammar and the source-read reused foot together cut the preregistered probe from 47 (B) and 32 (A) WRONG_SERVED to 0. Locked corpus 18/18, benchmark 30 and two-line 45/32 are invariant; provider surfaces are unchanged. A harness bug made the protected favicon read as a dirty tree; it is fixed with RED/GREEN. The independent review of `9ce1298f` is BLOCK with C1–C4 and I1–I3. C2 and C3 are outside the approved scope. No merge, no push.

## WAVE_ID = SOURCE_BOUND_RESULT_PLANNING_FALSE_SERVE_FIX

REPORT = docs/evaluation/geometry/runs/source-bound-result-planning-false-serve-fix/report.md
ARTIFACT_DIRECTORY = docs/evaluation/geometry/runs/source-bound-result-planning-false-serve-fix/
CORRECTED_BY = SHARED_ASK_GRAMMAR_SAFETY
CORRECTS = SOURCE_BOUND_RESULT_PLANNING
CLASSIFICATION = RESULT_BINDING_FALSE_SERVE_FIX_BLOCKED
CODE_COMMIT = 2427289a; 8da9ae31
VERIFICATION_COMMIT = 55fa87e7 (freeze a6ba6f32…); f25f2deb (freeze 7e993f8d…); T3 NOT_RUN
DOCUMENTATION_COMMIT_ROLE = SELF
MODEL_REQUEST_COUNT = 0

`_kiem_phu` now reads the auxiliary distance(point, line) ask on the source under the shared closed ask grammar, which closes IMPORTANT-1/2 of the `efb756aa` review. RED: 13/20 and 5/7. GREEN: 605 targeted tests. Locked corpus 18/18 and benchmark 30 are byte-identical; two-line 45/32 unchanged; provider surfaces unchanged. The independent review of `2427289a` returned BLOCK, with CRITICAL-1/2 in the shared grammar (also ordinary asks and Route A) and IMPORTANT-1 on the reused-foot splice. The `8da9ae31` delta is not independently reviewed. 8 pre-existing false serves remain. No merge, no push.

## WAVE_ID = SOURCE_BOUND_RESULT_PLANNING_MAIN_INTEGRATION

REPORT = docs/evaluation/geometry/runs/source-bound-result-planning-main-integration/report.md
ARTIFACT_DIRECTORY = docs/evaluation/geometry/runs/source-bound-result-planning-main-integration/
CORRECTED_BY = NONE
CORRECTS = SOURCE_BOUND_RESULT_PLANNING_INTEGRATION_READINESS
CLASSIFICATION = RESULT_BINDING_MAIN_INTEGRATION_BLOCKED
CODE_COMMIT = NONE (product efb756aa unchanged)
VERIFICATION_COMMIT = d3323447 (preflight); main 2a3c0787 (probe comparison)
DOCUMENTATION_COMMIT_ROLE = SELF
MODEL_REQUEST_COUNT = 0

Fresh-context independent review of `10dd6d6e..efb756aa`: delta PASS (shared `_CHAN_TAN_NGU` back to main, no new serve in 36 probes). It found 2 IMPORTANT pre-existing false serves on the auxiliary distance(point, line) `_kiem_phu` path, identical on `main`. Following the task rule, there was no fast-forward and no push; the user's decision is pending. Preflight otherwise passes: ff-eligible, candidate MATCH, provider pins MATCH, corpus intact.

## WAVE_ID = SOURCE_BOUND_RESULT_PLANNING_INTEGRATION_READINESS

REPORT = docs/evaluation/geometry/runs/source-bound-result-planning-integration-readiness/report.md
ARTIFACT_DIRECTORY = docs/evaluation/geometry/runs/source-bound-result-planning-integration-readiness/
CORRECTED_BY = SOURCE_BOUND_RESULT_PLANNING_MAIN_INTEGRATION
CORRECTS = SOURCE_BOUND_RESULT_PLANNING
CLASSIFICATION = RESULT_BINDING_MAIN_INTEGRATION_GO_AWAITING_APPROVAL
CODE_COMMIT = NONE (product efb756aa unchanged)
VERIFICATION_COMMIT = 11db61a1 (start); targeted gates on the readiness documentation commit (gates.json); reused T3 7b14fe04
DOCUMENTATION_COMMIT_ROLE = SELF
MODEL_REQUEST_COUNT = 0

Provider fingerprints recomputed in clean detached worktrees at `19140e2f`, `efb756aa`, `7b14fe04` and HEAD: A/B/declarations all INTENTIONALLY_CHANGED, backward compatible, `PlanningContract` absent from declarations (`provider-fingerprints.json`). Corrections (`corrections.json`): C1 draft hashes `442d1a0b…`/`be38f55f…` were not two-line-plane-section hashes (origin NOT_RECOVERABLE); C2 independent re-review covered `10dd6d6e`, the 3-line `efb756aa` delta reviewed here (session, not independent) NONBLOCKING; C3 stale `TEXT_TO_GEOMETRY_FUNCTIONS_CONTRACT.md` §2 hash/version. Fast-forward eligible; scene/corpus re-export byte-identical at final product; no merge/push.

## WAVE_ID = SOURCE_BOUND_RESULT_PLANNING

REPORT = docs/evaluation/geometry/runs/source-bound-result-planning/report.md
ARTIFACT_DIRECTORY = docs/evaluation/geometry/runs/source-bound-result-planning/
CORRECTED_BY = SOURCE_BOUND_RESULT_PLANNING_INTEGRATION_READINESS
CORRECTS = NONE
CLASSIFICATION = RESULT_BINDING_INTEGRATION_REVIEW_READY
CODE_COMMIT = efb756aa
VERIFICATION_COMMIT = 7b14fe04
DOCUMENTATION_COMMIT_ROLE = SELF
MODEL_REQUEST_COUNT = 0

Source-bound result binding (`line_ref`) and bounded effect-driven point–line distance planning over `REGISTRY` effects (`PlanningContract` on `intersection_line`, `orthogonal_projection_line`, `ask_length`). RED `de5ea1a7` 18/18 `SCHEMA_INVALID` → GREEN 6/6 positive `SERVED` ($d^2 \in \{10/11, 5, 3, 10, 0, 10/11\}$), 12/12 negative `REFUSED` (`test_result_binding_planning.py` 72 passed; 18/18 `EXACT_MATCH` in `reconciliation.json`). Independent 11-dimension review (`review.md`) closed `CRITICAL-1`, `IMPORTANT-1`, `IMPORTANT-2`, `NONBLOCKING-1` via RED → GREEN at `efb756aa`. Browser harness (`visual/{swiftshader,gpu}/receipt.json`) 4 scenes `PASS_CORE_CAUSAL_RENDERING`, 0 errors. Historical two-line 45/32 and benchmark 30 invariant. Candidate `c0a8792f1c491ae4…` (110 files). Clean detached T3 `FULL_PRODUCT_GATE_PASS` at `7b14fe04` (`verification/t3-pass.json`, `verification/t3-authoritative.log` `29b09bf5…`: backend `9405 passed, 1 skipped, 2 deselected, 6 xfailed`, frontend Vitest `68 files / 1055 passed`, production build PASS, demo replay `5/5`, crash surface `6/6`).

## WAVE_ID = GOAL_DIRECTED_PLANNER_GENERALIZATION_AUDIT

REPORT = docs/evaluation/geometry/runs/goal-directed-planner-generalization-audit/report.md
ARTIFACT_DIRECTORY = docs/evaluation/geometry/runs/goal-directed-planner-generalization-audit/
CORRECTED_BY = NONE
CORRECTS = NONE
CLASSIFICATION = NEXT_PLANNER_SLICE_DESIGN_READY_NO_PRODUCT_CHANGE
CODE_COMMIT = NONE (existing producta5a0797c)
VERIFICATION_COMMIT = 2a3c0787 (source baseline); a3907cc3 (diagnostic inputs before execution)
MODEL_REQUEST_COUNT = 0

14 diagnostic probes, not held-out; current-transport6correct serves/4correct refusals/1grounding false refusal;
3 separate proposed-field schema refusals with lower IR capability witnesses PASS. No general-search claim.
One next result-binding/effect-resolution slice design,6new positive/12negative development fixtures; not implemented.

## WAVE_ID = GROUP_A_MAIN_INTEGRATION

REPORT = docs/evaluation/geometry/runs/group-a-main-integration/report.md
ARTIFACT_DIRECTORY = docs/evaluation/geometry/runs/group-a-main-integration/
CORRECTED_BY = NONE
CORRECTS = GROUP_A_INTEGRATION_READINESS
CLASSIFICATION = USER_AUTHORIZED_RESEARCH_INTEGRATION_MAIN_REMOTE_VERIFIED
CODE_COMMIT = a5a0797c
VERIFICATION_COMMIT = 5d73f7c2 (integration targeted); f227dd72 (inherited T3)
MODEL_REQUEST_COUNT = 0

User accepts disclosed limits for research integration only (`APPROVAL.md`). Main fast-forward and first push verified
at5d73f7c2; documentation publication commit has role SELF. Research branch retained, Hybrid off. Additive gzip archives
preserve three historical raw T3 logs' exact original bytes across Git text newline conversion; historical blobs/receipts unchanged.

## WAVE_ID = GROUP_A_INTEGRATION_READINESS

REPORT = docs/evaluation/geometry/runs/group-a-integration-readiness/report.md
ARTIFACT_DIRECTORY = docs/evaluation/geometry/runs/group-a-integration-readiness/
CORRECTED_BY = GROUP_A_MAIN_INTEGRATION
CORRECTS = PEDAGOGICAL_CONSTRUCTION_SEQUENCING
CLASSIFICATION = GROUP_A_CONDITIONAL_GO_NO_MERGE_NO_PUSH
CODE_COMMIT = a5a0797c
VERIFICATION_COMMIT = d3c7381a (targeted clean detached); f227dd72 (reused authoritative T3)
MODEL_REQUEST_COUNT = 0

Fresh independent LOCAL re-review closes the missing final-fix review receipt. Technical gates PASS; human visual/scope
acceptance remains pending. Historical receipts keep their bytes; integration delta and preservation snapshots recorded.

## WAVE_ID = PEDAGOGICAL_CONSTRUCTION_SEQUENCING

REPORT = docs/evaluation/geometry/runs/pedagogical-construction-sequencing/report.md
ARTIFACT_DIRECTORY = docs/evaluation/geometry/runs/pedagogical-construction-sequencing/
CORRECTED_BY = GROUP_A_INTEGRATION_READINESS
CORRECTS = SCENE3D_CONSTRUCTION_AUDIT
CLASSIFICATION = LOCAL_READY_FOR_HUMAN_VISUAL_REVIEW_NO_PUSH
CODE_COMMIT = a5a0797c
VERIFICATION_COMMIT = f227dd72
MODEL_REQUEST_COUNT = 0

Learner construction order of Hybrid scenes; resolves the auxiliary-before-solid limitation of `scene3d-construction-audit`.
Preregistered corpus 6 + 30; held-out ordering result is the first evaluation at `b0a853a0` (27/28 served), later runs are not
held-out. Candidate chain extended; review receipt `review.md`.

## WAVE_ID = SCENE3D_CONSTRUCTION_AUDIT

REPORT = docs/evaluation/geometry/runs/scene3d-construction-audit/report.md
ARTIFACT_DIRECTORY = docs/evaluation/geometry/runs/scene3d-construction-audit/
CORRECTED_BY = PEDAGOGICAL_CONSTRUCTION_SEQUENCING
CORRECTS = TWO_LINE_PLANE_SECTION
CLASSIFICATION = LOCAL_READY_FOR_HUMAN_VISUAL_REVIEW_NO_PUSH
CODE_COMMIT = eea6f3df
VERIFICATION_COMMIT = b8e96a86
MODEL_REQUEST_COUNT = 0

Every learner step and point of the three served two-line scenes: math oracle + browser projection, before/after receipts.
Corrects the two-line visual limitation "some vertex labels suppressed" (renderer fix) and extends its candidate
divergence chain; two-line receipts stay unchanged. Review receipt `review.md`; T3 receipts in `verification/`.

## WAVE_ID = TWO_LINE_PLANE_SECTION

REPORT = docs/evaluation/geometry/runs/two-line-plane-section/report.md
ARTIFACT_DIRECTORY = docs/evaluation/geometry/runs/two-line-plane-section/
CORRECTED_BY = NONE
CORRECTS = SOURCE_GROUNDING_INTEGRATION
CLASSIFICATION = LOCAL_RESEARCH_GROUP_A_GO_NO_PUSH
CODE_COMMIT = 2b42eb40
VERIFICATION_COMMIT = 69ff3a16
MODEL_REQUEST_COUNT = 0

New strict two-line plane/section composition, no second authority; intentional additive B surface change.
Candidate correction extends source-grounding-integration; historical bytes/labels stay unchanged.
Preregistered45 development +32 sealed heldout, independent algorithm/Gram oracle (same author).
Review receipt `review.md`; authoritative gates and final decision tracked in `run.json`/`report.md`.

## WAVE_ID = COMPACT_DSL_CLOSURE

REPORT = docs/evaluation/geometry/runs/compact-dsl-closure/report.md
ARTIFACT_DIRECTORY = docs/evaluation/geometry/runs/compact-dsl-closure/
CORRECTED_BY = NONE
CORRECTS = NONE
CLASSIFICATION = COMPACT_DSL_NO_GO_ARCHIVED
CODE_COMMIT = NONE
VERIFICATION_COMMIT = NONE
MODEL_REQUEST_COUNT = 0

User-approved NO-GO for the Compact Geometry DSL and compact JSON as the AI → Hybrid wire format; Typed Facts JSON stays.
The research (runs `compact-geometry-dsl-spike` HOLD, corrected by `compact-dsl-format-evaluation` NO-GO) lives on the
archived local branch `research/compact-geometry-dsl` @ `3db08a1e` and in the verified incremental bundle
`.superpowers/preserved/compact-geometry-dsl-3db08a1e.bundle` (prerequisites on origin/main; local only, no off-machine
copy). Byte copies of the evaluation run.json, metrics and cost model are in `evaluation/`; SHA-256 of every research file
and the reopen trigger are in the report. Proxy tokens and a cost model only; Gemini usage NOT_MEASURED.

## WAVE_ID = SOURCE_GROUNDING_INTEGRATION

REPORT = docs/evaluation/geometry/runs/source-grounding-integration/report.md
ARTIFACT_DIRECTORY = docs/evaluation/geometry/runs/source-grounding-integration/
CORRECTED_BY = TWO_LINE_PLANE_SECTION
CORRECTS = SOURCE_GROUNDING_COMPLETENESS
CLASSIFICATION = MAIN_INTEGRATED_PUSHED_T3_PASS_RESEARCH_CLOSURE
CODE_COMMIT = c30049fd
VERIFICATION_COMMIT = 27b81c51
MODEL_REQUEST_COUNT = 0

Independent final review uncovered a previously undeclared, preexisting numeric quote-overlap bypass; fixed in the
same semantic authority, RED 4 fail / 14 pass → GREEN 227 pass / 1 xfail. Focused independent follow-up NON-BLOCKING.
Candidate refrozen at c30049fd; additive divergence layer extends source-grounding-completeness. Historical bytes kept.
Clean detached T3 at integrated 27b81c51 PASS: backend 9161 / frontend 1053, build/demo/crash PASS. Provider pins unchanged,
benchmark byte-identical. Physical old worktrees removed; DSL/real-model refs kept and incrementally bundled local.
Push 7767c7e1..6e053b41 verified main = origin/main = ls-remote; Source Grounding branch deleted afterwards with -d.
The final documentation-only closure commit follows that verified push (role SELF); product/candidate unchanged.
Receipt: `runs/source-grounding-integration/verification/t3.log`, SHA256
`76a0e91659c7cd5237d2d743523ac6344d84868129dae3ff65d4f17c1cd9f17a`.

## WAVE_ID = SOURCE_GROUNDING_COMPLETENESS

REPORT = docs/evaluation/geometry/runs/source-grounding-completeness/report.md
ARTIFACT_DIRECTORY = docs/evaluation/geometry/runs/source-grounding-completeness/
CORRECTED_BY = SOURCE_GROUNDING_INTEGRATION
CORRECTS = NONE
CLASSIFICATION = RESEARCH_BRANCH_T3_PASS_AWAITING_INTEGRATION_DECISION
CODE_COMMIT = b264828f
VERIFICATION_COMMIT = 046ab48a
MODEL_REQUEST_COUNT = 0

Premise source coverage in the shared A/B gate (`SOURCE_PREMISE_UNREAD`). RED at 7767c7e1: 130 failed / 79 passed.
Four independent LOCAL reviews (two BLOCKING), Critical/Important closed RED → GREEN. Candidate 46ca75a2 (divergence
layer in `inputs/` extends the goal-directed main-integration layer; d84cd373 superseded before any measurement).
Clean detached T3 at 046ab48a PASS: backend 9143, frontend 1053, build/demo/crash PASS. Benchmark byte-identical.
Machine receipt: `runs/source-grounding-completeness/verification/t3.log`, SHA256
`e4813748ed1b5c99223685a9e3f4aa92ac13ba77ccae3a6e79a2ba5841efafe4`.

## WAVE_ID = GOAL_DIRECTED_SECTION_PLANNING_MAIN_INTEGRATION

REPORT = docs/evaluation/geometry/runs/goal-directed-section-planning-main-integration/report.md
ARTIFACT_DIRECTORY = docs/evaluation/geometry/runs/goal-directed-section-planning-main-integration/
CORRECTED_BY = NONE
CORRECTS = GOAL_DIRECTED_SECTION_PLANNING
CLASSIFICATION = MAIN_INTEGRATED_PUSHED_T3_PASS
CODE_COMMIT = 4a4f065b
VERIFICATION_COMMIT = b653d381
MODEL_REQUEST_COUNT = 0

Final re-review before integration: BLOCKING C1 (anaphor bound from quotes) + I1 (definition rest read in the quote)
fixed 39896b6e; a verifier found one more Important (anaphor not closing the object) fixed 4a4f065b; RED → GREEN.
Candidate fd80c8c9 (divergence chain extended in `inputs/`). ff 132e9b23 → b653d381, push verified three ways.
Clean detached T3 at b653d381 PASS: backend 8934, frontend 1053, build/demo/crash PASS. Benchmark byte-identical.
Machine receipt: `runs/goal-directed-section-planning-main-integration/verification/t3.log`, SHA256
`abc3e3810f40a8097b49e371684ca779f6ccc2e252663542513cb732e6864ac3`.

## WAVE_ID = GOAL_DIRECTED_SECTION_PLANNING

REPORT = docs/evaluation/geometry/runs/goal-directed-section-planning/report.md
ARTIFACT_DIRECTORY = docs/evaluation/geometry/runs/goal-directed-section-planning/
CORRECTED_BY = GOAL_DIRECTED_SECTION_PLANNING_MAIN_INTEGRATION
CORRECTS = NONE
CLASSIFICATION = PHASE_A_B_T3_PASS_AWAITING_INTEGRATION_DECISION
CODE_COMMIT = 68fbc844
VERIFICATION_COMMIT = a443d2a2
MODEL_REQUEST_COUNT = 0

Phase A: closed follow-up coverage in `registry._kiem_du_kien_cau_hoi` (125 tests, routes A/B). Phase B: route-B goal
decomposition `MAT_SONG_SONG` with planner-only `translate_point`; exact independent oracle; Scene3D harness
SwiftShader + GPU (`visual/`). Independent reviews ×3 (`review.md`). Candidate 6110cd67 (divergence chain extended in
`inputs/`); route B surface 396f1c9c → 4a20601f, route A unchanged. Benchmark byte-identical 19/9/0/2.
Clean detached T3 at a443d2a2 PASS: backend 8925, frontend 1053, build/demo/crash PASS.
Machine receipt: `runs/goal-directed-section-planning/verification/t3.log`, SHA256
`1845f98054c9e3bb31f63136d903c3f428d37d268ae8cdfee010291d0d12dc86`.

## WAVE_ID = QUESTION_LOCAL_GIVENS_MAIN_INTEGRATION

REPORT = docs/evaluation/geometry/runs/question-local-givens-main-integration/report.md
ARTIFACT_DIRECTORY = docs/evaluation/geometry/runs/question-local-givens-main-integration/
CORRECTED_BY = NONE
CORRECTS = NONE
CLASSIFICATION = MAIN_INTEGRATED_PUSHED_T3_PASS
CODE_COMMIT = f56d8cb7
VERIFICATION_COMMIT = 5fe14001
MODEL_REQUEST_COUNT = 0

User-authorized ff-only `232c1225` → `5fe14001`, SessionStart commit `ebe4e463`, push `a6e27a78..ebe4e463`
(main = origin/main = ls-remote). Candidate 25c85eed verify PASS; benchmark byte-identical 19/9/0/2; clean detached
T3 at 5fe14001 PASS: backend 8764, frontend 1053, build/demo/crash PASS. Three merged Hybrid branches deleted with -d.
Machine receipt: `runs/question-local-givens-main-integration/verification/t3.log`, SHA256
`ca42fdda58621bc887ee0ef62130d9ed2917f5cb4cc05e3080c6c05427e9a772`.

## WAVE_ID = QUESTION_LOCAL_GIVENS_FINAL_REVIEW

REPORT = docs/evaluation/geometry/runs/question-local-givens-final-review/report.md
ARTIFACT_DIRECTORY = docs/evaluation/geometry/runs/question-local-givens-final-review/
CORRECTED_BY = NONE
CORRECTS = QUESTION_LOCAL_GIVENS
CLASSIFICATION = FINAL_REVIEW_FIX_T3_PASS_AWAITING_INTEGRATION_DECISION
CODE_COMMIT = f56d8cb7
VERIFICATION_COMMIT = 8fa3ae4c
MODEL_REQUEST_COUNT = 0

Fresh LOCAL review of `232c1225..98852c8f`: no new false serve, arms identical. New false refusal "biết rằng" fixed
RED 2/2 → GREEN 256. Narrows the prior claim: an unmarked same-sentence change after "sau đó"/"rồi" is still served
(pre-existing, open). Candidate 25c85eed (110 files), divergence chain extended in this run's `inputs/`.
Benchmark byte-identical 19/9/0/2. Clean detached T3 at 8fa3ae4c PASS: backend 8764, frontend 1053, build/demo/crash PASS.
Machine receipt: `runs/question-local-givens-final-review/verification/t3.log`, SHA256
`89d1d99e4b9c6ef2c36a3298bd2d5ea668811ea9b1e409e3df7644c069a1fe41`.

## WAVE_ID = QUESTION_LOCAL_GIVENS

REPORT = docs/evaluation/geometry/runs/question-local-givens/report.md
ARTIFACT_DIRECTORY = docs/evaluation/geometry/runs/question-local-givens/
CORRECTED_BY = QUESTION_LOCAL_GIVENS_FINAL_REVIEW
CORRECTS = HYBRID_SEMANTIC_HARDENING
CLASSIFICATION = BOUNDED_GIVENS_REPAIR_T3_PASS_AWAITING_INTEGRATION_DECISION
CODE_COMMIT = e1f288ec
VERIFICATION_COMMIT = 678f5b7b
MODEL_REQUEST_COUNT = 0

Shared A/B source coverage refuses changed/unverified question-local assumptions and preserves original facts;
positive same-sentence givens remain served. Baseline RED 34/28; independent review 3 Critical + 1 Important,
19/4 RED → 23 GREEN; connected cluster 861/4 xfail. Candidate d4bc2b04; additive correction at
`runs/question-local-givens/inputs/candidate_divergence.json`, retaining the first candidate and gate-failure receipt.
Benchmark 30 cases byte-identical 19/9/0/2; provider surfaces/cache/default unchanged. No live requests, merge or push.
Clean detached T3 at 678f5b7b PASS: backend 8760, frontend 1053, build/demo/crash PASS.
Machine receipt: `runs/question-local-givens/verification/t3.log`, SHA256
`d732b7347307271c137dbe5dee28c3acb132f015181858492bc9ca4c8029206b`.

## WAVE_ID = HYBRID_MAIN_INTEGRATION

REPORT = docs/evaluation/geometry/runs/hybrid-main-integration/report.md
ARTIFACT_DIRECTORY = docs/evaluation/geometry/runs/hybrid-main-integration/
CORRECTED_BY = NONE
CORRECTS = NONE
CLASSIFICATION = LOCAL_MAIN_INTEGRATED_T3_PASS
CODE_COMMIT = 624e7fc5
VERIFICATION_COMMIT = 22edf7ff
MODEL_REQUEST_COUNT = 0

User-authorized local fast-forward a6e27a78 → 22edf7ff; no push. Candidate d1410731 verified in a clean detached worktree.
T3 8675 backend / 1053 frontend PASS, build/demo/crash PASS. Benchmark 30 cases byte-identical to the locked after result.
Historical A/B/candidates unchanged; question-local givens still open at this integration point.

## WAVE_ID = HYBRID_SEMANTIC_HARDENING

REPORT = docs/evaluation/geometry/runs/hybrid-semantic-hardening/report.md
ARTIFACT_DIRECTORY = docs/evaluation/geometry/runs/hybrid-semantic-hardening/
CORRECTED_BY = QUESTION_LOCAL_GIVENS
CORRECTS = HYBRID_SLICE_REVIEW
CLASSIFICATION = HYBRID_HARDENING_AWAITING_INTEGRATION_DECISION
CODE_COMMIT = 624e7fc5
VERIFICATION_COMMIT = f44130d2
MODEL_REQUEST_COUNT = 0

S1 closes the residual gate false serves of HYBRID_SLICE_REVIEW (operand binding, equality values, clause roles):
residual probes 1/79 served (the correct reading). S2 finds the root cause of the "invisible intersection line" — a fixed
±6 display segment behind the camera — and corrects the earlier evidence: the review harness skipped the product frame
step veKhongGian. Browser acceptance on SwiftShader and a hardware GPU: 0 failures. Open: question-local givens.

## WAVE_ID = HYBRID_SLICE_REVIEW

REPORT = docs/evaluation/geometry/runs/hybrid-slice-review/report.md
ARTIFACT_DIRECTORY = docs/evaluation/geometry/runs/hybrid-slice-review/
CORRECTED_BY = HYBRID_SEMANTIC_HARDENING
CORRECTS = HYBRID_SECTION_SLICE
CLASSIFICATION = HYBRID_SLICE_REVIEW_AWAITING_INTEGRATION_DECISION
CODE_COMMIT = b3e946e9
VERIFICATION_COMMIT = 542e3894
MODEL_REQUEST_COUNT = 0

Independent review of S0 and the section slice. Critical 2 (C1 ask answered when not asked, C2 conditional / question
clauses as givens), Important 3, Minor 4, re-verification false refusals, N1, N2 and the yes/no false serve: all closed
RED → GREEN except M4. Independent exact oracle (no product import) equal on every area and edge topology. Scene3D
harness with real Hybrid scenes: sections visible, orbit/zoom/reset settle, the intersection line draws 0 pixels.
Residual gate false serves (A–D) declared, not fixed. Also corrects HYBRID_GATE_CLAUSE_ROLE_FIX (ask residual closed).

## WAVE_ID = HYBRID_SECTION_SLICE

REPORT = docs/evaluation/geometry/runs/hybrid-section-slice/report.md
ARTIFACT_DIRECTORY = docs/evaluation/geometry/runs/hybrid-section-slice/
CORRECTED_BY = HYBRID_SLICE_REVIEW
CORRECTS = NONE
CLASSIFICATION = HYBRID_S0_AND_SECTION_SLICE_AWAITING_REVIEW
CODE_COMMIT = eeceefbc
VERIFICATION_COMMIT = 3e0eebc8
MODEL_REQUEST_COUNT = 0

Sections, intersection lines and section areas on the Hybrid route through the existing IR. Independent Euclidean
oracle: trapezoid 117/16, triangle SAC 18, mid square 1, cube A'BD 12; parallel planes refused. Provider surfaces of
A and B change by design. Offline typed facts and route-A calls only; no real model, no browser, no human review.

## WAVE_ID = HYBRID_GATE_CLAUSE_ROLE_FIX

REPORT = docs/evaluation/geometry/runs/hybrid-gate-clause-role-fix/report.md
ARTIFACT_DIRECTORY = docs/evaluation/geometry/runs/hybrid-gate-clause-role-fix/
CORRECTED_BY = HYBRID_SLICE_REVIEW
CORRECTS = NONE
CLASSIFICATION = HYBRID_GATE_CLAUSE_ROLE_FIXED_ON_RESEARCH_BRANCH
CODE_COMMIT = 8129f4ed
VERIFICATION_COMMIT = 9a390c71
MODEL_REQUEST_COUNT = 0

Fix of the CRITICAL gate defect found by HYBRID_SIMULATION_CAPABILITY_AUDIT (clause role inside the quote) and of the
ask-gate question check, shared by routes A and B. T3 FULL_PRODUCT_GATE_PASS at 9a390c71 (pytest 8409/0, vitest 1051).

## WAVE_ID = HYBRID_SIMULATION_CAPABILITY_AUDIT

REPORT = docs/evaluation/geometry/runs/hybrid-simulation-capability-audit/report.md
ARTIFACT_DIRECTORY = docs/evaluation/geometry/runs/hybrid-simulation-capability-audit/
CORRECTED_BY = NONE
CORRECTS = NONE
CLASSIFICATION = HYBRID_SIMULATION_AUDIT_AWAITING_DECISION
CODE_COMMIT = a6e27a78
VERIFICATION_COMMIT = a6e27a78
MODEL_REQUEST_COUNT = 0

Audit of Hybrid simulation capability with offline typed-fact probes (27 passed, 5 strict xfail). Shared engine
builds sections (executable probe against an independent trapezoid oracle) that Hybrid cannot request. New CRITICAL
gate defect: a premise quote carrying its own "Nếu … thì"/"Chứng minh" is used as a given (served √17 where the
control is UNDERDETERMINED_POINT), in routes A and B; the default LLM_ONLY route does not use this gate. No product
change, no real-model claim, no browser or human review of Hybrid scenes.

## WAVE_ID = HYBRID_SLICE1_MAIN_INTEGRATION

REPORT = docs/evaluation/geometry/runs/hybrid-slice1-main-integration/report.md
ARTIFACT_DIRECTORY = docs/evaluation/geometry/runs/hybrid-slice1-main-integration/
CORRECTED_BY = NONE
CORRECTS = NONE
CLASSIFICATION = HYBRID_SLICE1_INTEGRATED_ON_LOCAL_MAIN
CODE_COMMIT = 62f0b18e
VERIFICATION_COMMIT = a246dd19
MODEL_REQUEST_COUNT = 0

Slice 1 (B26) and the review fixes fast-forwarded into main (548066a8 → a246dd19). On main in a clean worktree:
candidate dda3a884 verify 0, T3 FULL_PRODUCT_GATE_PASS (pytest 8362/0, vitest 1051). Offline evidence only; no
real-model accuracy claim. B27/B28 not approved.

## WAVE_ID = HYBRID_SLICE1_REVIEW

REPORT = docs/evaluation/geometry/runs/hybrid-slice1-review/report.md
ARTIFACT_DIRECTORY = docs/evaluation/geometry/runs/hybrid-slice1-review/
CORRECTED_BY = NONE
CORRECTS = HYBRID_GOAL_DECOMPOSITION
CLASSIFICATION = HYBRID_SLICE1_INTEGRATION_AWAITING_APPROVAL
CODE_COMMIT = 62f0b18e
VERIFICATION_COMMIT = 9da4e853
MODEL_REQUEST_COUNT = 0

Independent review of goal decomposition slice 1. Corrects two claims of HYBRID_GOAL_DECOMPOSITION: "negated,
conditional and proof-only goals are refused" (the gate answered clauses that do not ask the distance; now
NOT_ASKED_IN_SOURCE) and "collision excluded by construction" (H₁/H_1/ΔSHD escaped the label scanner; now
nhan_phu_da_dung). Benchmark 19/9/0/2 unchanged (rows byte-identical). Candidate dda3a884 declared. Reviewer
independent of the implementation session but the same model family; no real-model claim.

## WAVE_ID = HYBRID_GOAL_DECOMPOSITION

REPORT = docs/evaluation/geometry/runs/hybrid-goal-decomposition/report.md
ARTIFACT_DIRECTORY = docs/evaluation/geometry/runs/hybrid-goal-decomposition/
CORRECTED_BY = HYBRID_SLICE1_REVIEW
CORRECTS = NONE
CLASSIFICATION = HYBRID_GOAL_DECOMPOSITION_SLICE1_AWAITING_REVIEW
CODE_COMMIT = f874b4dd
VERIFICATION_COMMIT = d8d636b5
MODEL_REQUEST_COUNT = 0

Goal decomposition slice 1: distance(point, line) through a compiler-introduced auxiliary foot (DERIVED/AUXILIARY),
admitted by the source gate only through the planner's declaration. Benchmark (same 30 cases and oracle) moves from
18/9/0/3 to 19/9/0/2 in both evaluations; only B26 changes. RED baseline at 4a3a4938 kept as a log. Candidate
divergence declared as a correction layer of the important-fixes declaration. Compiler and fake-provider evidence
only — no real-model claim. Same author for tests, oracle and implementation.

## WAVE_ID = HYBRID_COMPILER_CAPABILITY_AUDIT

REPORT = docs/evaluation/geometry/runs/hybrid-compiler-capability-audit/report.md
ARTIFACT_DIRECTORY = docs/evaluation/geometry/runs/hybrid-compiler-capability-audit/
CORRECTED_BY = NONE
CORRECTS = NONE
CLASSIFICATION = HYBRID_GOAL_DIRECTED_COMPILER_DESIGN_AWAITING_APPROVAL
CODE_COMMIT = 267eeb58
VERIFICATION_COMMIT = 267eeb58
MODEL_REQUEST_COUNT = 0

30-case Hybrid B compiler benchmark with an oracle that imports nothing from the product, pre-registered before any
compiler change. Verified facts and fake-provider pipeline agree on all 30: 18 correct served, 9 correct refusals,
0 wrong served, 3 false refusals (missing composition ×2, keyword dependence ×1). Same author for cases and oracle; not
a population. The commit message of 267eeb58 states 19/8 — the measured 18/9 in `baseline/metrics.json` is
authoritative. No product change (candidate a8dc02fc verify 0).

## WAVE_ID = MAIN_INTEGRATION_READINESS

REPORT = docs/evaluation/geometry/runs/main-integration-readiness/report.md
ARTIFACT_DIRECTORY = docs/evaluation/geometry/runs/main-integration-readiness/
CORRECTED_BY = NONE
CORRECTS = NONE
CLASSIFICATION = ALGOSIM_MAIN_INTEGRATION_READY_FOR_FINAL_APPROVAL
CODE_COMMIT = 74df2a78
VERIFICATION_COMMIT = 49cf739e
MODEL_REQUEST_COUNT = 0

Orbit gate recalibration lives in `docs/evaluation/geometry/runs/orbit-gate-v2/` (pre-registered v2 failed its
known-good validation and is kept; v3 validated: historical DAT ×3, two injections refused; one v3 batch run
under concurrent load kept as invalid). v3 is red identically on main 28ac1d61 and on the integration branch: the p1
scene allocates during orbit, does not settle and leaves later scenes unsettled (product defect, root cause UNKNOWN).
Projection perpendicular recoloured from the W12 blue to the auxiliary-line colour (74df2a78). Integration branch
built from main by fast-forward; candidate refrozen (product 74df2a78, tree a8dc02fc); T3 FULL_PRODUCT_GATE_PASS at
49cf739e. 31 colliding untracked files backed up and verified, not removed (owned by another account). No human
visual acceptance.

## WAVE_ID = FINAL_INTEGRATION_GATES

REPORT = docs/evaluation/geometry/runs/final-integration-gates/report.md
ARTIFACT_DIRECTORY = docs/evaluation/geometry/runs/final-integration-gates/
CORRECTED_BY = NONE
CORRECTS = GEOMETRY_LIBRARY_IMPORTANT_FIXES
CLASSIFICATION = ALGOSIM_FINAL_INTEGRATION_GATES_AWAITING_APPROVAL
CODE_COMMIT = 4ad89909
VERIFICATION_COMMIT = ffe7fd68
MODEL_REQUEST_COUNT = 0

Withdraws the important-fixes attribution of the orbit-gate failure to the measurement environment: the
historical build passes the unmodified gate today, while main 28ac1d61 fails it identically (canvas 545→683 px
from layout commits already in main + a fixed 250 ms read truncating damping; camera reaches the exact
OrbitControls angle). Gate and threshold unchanged; replacement acceptance proposed, not applied. T3
FULL_PRODUCT_GATE_PASS in a clean detached worktree at ffe7fd68 (pytest 8198/0, vitest 1050). Intermittent
generator test 1/9, cause UNKNOWN, now self-reporting. Worktrees 8→2, 10.35 GB freed. No human visual acceptance.

## WAVE_ID = GEOMETRY_LIBRARY_IMPORTANT_FIXES

REPORT = docs/evaluation/geometry/runs/geometry-library-important-fixes/report.md
ARTIFACT_DIRECTORY = docs/evaluation/geometry/runs/geometry-library-important-fixes/
CORRECTED_BY = FINAL_INTEGRATION_GATES
CORRECTS = GEOMETRY_LIBRARY_EXPANSION
CLASSIFICATION = GEOMETRY_LIBRARY_IMPORTANT_FIXES_AWAITING_REVIEW
CODE_COMMIT = 4ad89909
VERIFICATION_COMMIT = 811896f8
MODEL_REQUEST_COUNT = 0

Fixes review findings I1–I3 of GEOMETRY_LIBRARY_INTEGRATION_REVIEW. Corrects the expansion run on three points,
without editing its artifacts: its scenes could re-root a tetrahedron (I1); its BRANCH_CANDIDATE product
provenance rule is withdrawn (I2; that manifest still matches the legacy rule); its "full backend 8166 PASS"
held only under ALGOSIM_* overrides (I3). New candidate a8dc02fc via standard refreeze; divergence declared as a
`corrects` layer. Plain backend 8198/0 at 811896f8 (one intermittent test in another run, cause UNKNOWN); orbit
gate red identically before the fix. No human visual acceptance, real-model or pilot claim.

## WAVE_ID = GEOMETRY_LIBRARY_INTEGRATION_REVIEW

REPORT = docs/evaluation/geometry/runs/geometry-library-integration-review/report.md
ARTIFACT_DIRECTORY = docs/evaluation/geometry/runs/geometry-library-integration-review/
CORRECTED_BY = GEOMETRY_LIBRARY_IMPORTANT_FIXES
CORRECTS = NONE
CLASSIFICATION = GEOMETRY_LIBRARY_INTEGRATION_READINESS_AWAITING_APPROVAL
CODE_COMMIT = be6608a3
VERIFICATION_COMMIT = c6a99ac6
MODEL_REQUEST_COUNT = 0

Independent review; findings I1–I3 resolved by GEOMETRY_LIBRARY_IMPORTANT_FIXES (its report and screenshots
stay as recorded).

## WAVE_ID = GEOMETRY_LIBRARY_EXPANSION

REPORT = docs/evaluation/geometry/runs/geometry-library-expansion/report.md
ARTIFACT_DIRECTORY = docs/evaluation/geometry/runs/geometry-library-expansion/
CORRECTED_BY = GEOMETRY_LIBRARY_IMPORTANT_FIXES
CORRECTS = NONE
CLASSIFICATION = GEOMETRY_LIBRARY_EXPANSION_AWAITING_REVIEW
CODE_COMMIT = a0eb1450
VERIFICATION_COMMIT = 815f06be
MODEL_REQUEST_COUNT = 0

New isolated shared-library work, not a rerun/correction of experimental A/B outcomes.
Before matrix audit.md, execution plan.md, new identity BRANCH_CANDIDATE.json and candidate_divergence.json;
diagnostics/ and offline-certification/ are separate new measurements. Current divergence declaration
supersedes the prior branch declaration only; historical candidate/results remain unchanged.
91 feature tests,74 fake calls/network0,34 renderer tests, local browser bounded visual check;
clean backend8166 PASS/1 skip/2 deselected,386.64s; geometry frontend695 PASS.
diagnostics/full-backend.xml and artifact-manifest.json register fresh bounded success.
No real-model, human visual acceptance or population-safety claim.

## WAVE_ID = HYBRID_COMPILER_SELECTION

REPORT = docs/evaluation/geometry/runs/hybrid-compiler-selection/report.md
ARTIFACT_DIRECTORY = docs/evaluation/geometry/runs/hybrid-compiler-selection/
CORRECTED_BY = HYBRID_AB_PILOT_READINESS
CORRECTS = NONE

Registration of the existing historical run (2026-10-10): parser fixtures, not Gemini quality. Its artifact bytes remain
unchanged. Read its source-binding / proof / negation interpretations together with the following correction layer.

## WAVE_ID = HYBRID_AB_PILOT_READINESS

REPORT = docs/evaluation/geometry/runs/hybrid-ab-pilot-readiness/report.md
ARTIFACT_DIRECTORY = docs/evaluation/geometry/runs/hybrid-ab-pilot-readiness/
CORRECTED_BY = NONE
CORRECTS = HYBRID_COMPILER_SELECTION
CLASSIFICATION = HYBRID_AB_PILOT_READINESS_AWAITING_REVIEW
CODE_COMMIT = cfe2ada5
RUNNER_COMMIT = 2f1b457c
MODEL_REQUEST_COUNT = 0

Authoritative current identity/caps: `run.json`; inputs/oracles: `inputs/`; post-review fake certification:
`fake-provider/verified/CERTIFICATION.json`; 344-pass focused/mutation journal, renderer metric, candidate divergence and
final clean full regression journal: `diagnostics/`, `report.md`, `handoff.md`. Pre-review fake artifacts remain unchanged,
superseded for current readiness, not pooled. Clean backend8068 PASS; bounded offline certification GO; both live modes remain NO-GO.
No population-safety, provider-budget proof or visual-acceptance claim.

> **Tài liệu Canonical cho việc tra cứu toàn bộ bằng chứng thực nghiệm, báo cáo và chuỗi đính chính.**
> Quy tắc bảo toàn: Báo cáo và artifact còn làm bằng chứng cho sản phẩm, nghiên cứu hiện hành hoặc khả năng tái lập phải giữ nguyên byte. Có thể đổi đường dẫn nếu mọi consumer/index/manifest được cập nhật; có thể xoá sau inventory khi đã xác minh không còn các vai trò ấy. Sai lệch của bằng chứng còn dùng được đính chính thông qua chuỗi `CORRECTED_BY`, không sửa kết quả lịch sử.
> Không có chu trình trong chuỗi đính chính (Acyclic DAG).

---

## 1. Chuỗi Đính Chính Tiêu Biểu (Primary Correction Chain)

```text
FRESH_PREREGISTERED_FAILURE_REPRODUCTION_RETRY (Đo live P03/P05: P03 valid, P05 valid, token ghi 0, trace false positives)
  │
  ▼ CORRECTED_BY
MODEL_VARIANCE_EVIDENCE_REVIEW (Đính chính offline: token 0 -> UNKNOWN, trace sửa, tách biệt outcome vs causality)
  │
  ▼ CORRECTED_BY
MODEL_VARIANCE_EVIDENCE_PROVENANCE_REPAIR_OFFLINE (Đính chính provenance máy: commit 1 full SHA, JUnit telemetry, 2-run determinism)

DOCS_INFORMATION_ARCHITECTURE_AND_HANDOFF_HARDENING (Báo cáo và cấu trúc tài liệu ban đầu)
  │
  ▼ CORRECTED_BY
DOCS_INFORMATION_ARCHITECTURE_EVIDENCE_PROVENANCE_REPAIR_OFFLINE (Đính chính provenance máy, loại bỏ hardcode)
  │
  ▼ CORRECTED_BY
DOCS_TEST_TELEMETRY_RECONCILIATION_FINAL (Khép lại số liệu telemetry pytest bằng 2 bất biến số học và plugin hook máy)

PRIMITIVE_COMPILER_SECOND_FAMILY_SELECTION_AND_PREREGISTRATION (Tiền đăng ký họ thứ hai: 95.5 điểm, manifest 8 ca)
  │
  ▼ CORRECTED_BY
SECOND_FAMILY_PREREGISTRATION_EVIDENCE_REPAIR_OFFLINE (Đính chính điểm THPT NOT_ESTABLISHED, 12 tầng kỹ thuật, ghi nhầm 94.0)
  │
  ▼ CORRECTED_BY
SECOND_FAMILY_SOURCE_SCOPE_RECONCILIATION_OFFLINE (Đối soát mã nguồn: sửa 94.0->95.5, 6 primitives, RequestContract = CHANGE_REQUIRED, fail-closed INCOMPLETE)

PRISM_VERTICAL_SLICE_MERGE_READINESS_REVIEW (Review merge: ghi nhầm nhãn hash manifest, ground truth và raw response do transcription error)
  │
  ▼ CORRECTED_BY
PRISM_MERGE_READINESS_EVIDENCE_IDENTITY_RECONCILIATION_OFFLINE (Đính chính danh tính bằng chứng máy: raw response f1bd804584..., manifest f5978eb5f7..., ground truth faf42e894f..., đường dẫn thực tế semantic_program)

CROSS_FAMILY_SCENE3D_PRODUCT_SEMANTIC_REPAIR (READY_FOR_HUMAN_VISUAL_REVIEW)
  │  phát hiện: bằng chứng hidden-line chưa đủ — không có oracle perspective độc lập, không có frozen camera identity, không có recovery audit
  ▼ CORRECTED_BY
CROSS_FAMILY_HIDDEN_LINE_OCCLUSION_ORACLE_AND_FORMATION_REPAIR (sửa occlusion/oracle/formation → VERIFICATION_NOT_CLEAN)
  │  phát hiện: 28 lỗi "runner fixture" thật ra là REAL_PRODUCT_REGRESSION (HTTP 500); mobile recompute do khoá camera float thô
  ▼ CORRECTED_BY
VERIFICATION_CLEANUP_AFTER_OCCLUSION_REPAIR (mọi cổng tự động xanh → READY_FOR_HUMAN_VISUAL_REVIEW)
  │  review người: FAIL_REQUIRES_PEDAGOGICAL_VISUAL_REPAIR (cạnh khuất không có điểm ảnh, playback, camera)
  ▼ CORRECTED_BY
HUMAN_VISUAL_REVIEW_AND_PEDAGOGICAL_PLAYBACK_CLOSURE (w10 → READY_FOR_HUMAN_VISUAL_REVIEW)
  │  review người: FAIL_REQUIRES_TARGETED_PEDAGOGICAL_REPAIR (W10-H1…H9: chóp/lăng trụ tam giác không công thức, ảnh xoay gần suy biến, …)
  ▼ CORRECTED_BY · SUPERSEDED_FOR_HUMAN_VERDICT
W11_PEDAGOGICAL_FORMULA_VISUAL_POLISH_AND_HUMAN_REREVIEW (w11 → READY_FOR_HUMAN_VISUAL_REVIEW)
  │  review người: NEEDS_CHANGES (W11-H1…H5: timeline trộn bước tính, bước tĩnh, lớp lời giải, cam đậm hai nghĩa, GIVEN không có trong đề)
  ▼ CORRECTED_BY · SUPERSEDED_FOR_HUMAN_VERDICT
W12_PEDAGOGICAL_TIMELINE_AND_SOURCE_GROUNDING_CLOSURE (w12 → READY_FOR_HUMAN_VISUAL_REVIEW)
  │  review người: NEEDS_CHANGES (W12-H1…H4: chóp/lăng trụ tam giác thiếu bước dựng riêng, không vá riêng hai họ, kênh giả định còn mở)
  ▼ CORRECTED_BY
W13_GEOMETRY_CAPABILITY_AND_NON_ABSOLUTE_ARCHITECTURE_PREREGISTRATION (w13, chỉ tài liệu → ARCHITECTURE_PREREGISTRATION_READY; không ảnh mới nên không SUPERSEDED_FOR_HUMAN_VERDICT)
  ▼ thực hiện tiền đăng ký · trả lời review w12 · SUPERSEDED_FOR_HUMAN_VERDICT (ảnh w12)
W14_GENERIC_FORMATION_AND_ASSUMPTION_FOUNDATION (w14 → FORMATION_FOUNDATION_INCOMPLETE; Track B ASSUMPTION_POLICY_INCOMPLETE; chưa có review người)
  ▼ CORRECTED_BY (Track B: nguyên nhân gốc RC1–RC5 rồi đóng cổng; W15-D1 giải W14-D1) · SUPERSEDED_FOR_HUMAN_VERDICT (ảnh w14)
W15_SOURCE_CONSTRAINT_AND_ASSUMPTION_CLOSURE (w15 → READY_FOR_HUMAN_VISUAL_REVIEW; chưa có review người)
  ▼ CORRECTED_BY (hai lỗ chứng chỉ: mặt phẳng cùng thực thể, yêu cầu chứng minh làm tiền đề; phần tô đè cạnh; ô từ chối trắng) · SUPERSEDED_FOR_HUMAN_VERDICT (ảnh w15)
W16_PREMERGE_SOUNDNESS_AND_VISUAL_EVIDENCE_CLOSURE (w16 → READY_FOR_HUMAN_VISUAL_REVIEW; chưa có review người)
  ▼ CORRECTED_BY (giới hạn A′ đóng cho phép cắt; grounding không đọc yêu cầu chứng minh như dữ kiện ở mọi vùng; ảnh "cạnh 4" là lỗi bộ sinh fixture) · SUPERSEDED_FOR_HUMAN_VERDICT (ảnh w16)
W17_OPERATION_BINDING_AND_ON_SCENE_ANNOTATIONS (w17 → READY_FOR_HUMAN_VISUAL_REVIEW; chưa có review người)
  ▼ CORRECTED_BY (phép dựng điểm — trung điểm, hình chiếu — gắn với quan hệ của đề theo danh tính; giới hạn phép dựng ngoài phép cắt đóng một phần) · SUPERSEDED_FOR_HUMAN_VERDICT (ảnh w17: hai công tắc thay bằng "Hiện tất cả")
W18_CONSTRUCTION_BINDING_AND_FOCUSED_ANNOTATIONS (w18 → READY_FOR_HUMAN_VISUAL_REVIEW; chưa có review người)
```

**Các điểm đính chính quan trọng đã được xác lập:**
1. **Kết quả retry P03 và P05:** Cả hai ca Analyze live đều thành công, hợp đồng dữ kiện hợp lệ, FactGraph và Primitive Compiler xử lý trọn vẹn, topology, `final_memory` và đáp số đều đạt. Lỗi `MODEL_MALFORMED_RELATION` không tái diễn.
2. **Token usage:** Hai request HTTP 200 có token ghi nhận ban đầu là `0` do giới hạn client đo lường; lớp đính chính đã chuẩn hóa thành `UNKNOWN`.
3. **Trace false-positive:** Quan hệ hợp lệ nhưng gắn nhãn sai lệch `MULTIPLE_STRUCTURAL_DEFECTS` đã được khắc phục bằng bộ đánh giá kind-aware trace.
4. **Historical root cause:** Nguyên nhân lịch sử của cụm lỗi P03/P05 vẫn là `NOT_ESTABLISHED` (nhất quán với giả thuyết biến thiên tự nhiên của mô hình - model variance).
5. **Commit label & identity:** Short SHA `3ba5afbb` có full SHA thực tế từ Git là `3ba5afbbd6b6e22781b03f29563c9d1589780603` (thay vì chuỗi ghép sai `3ba5afbbf46d...`). Phân loại: `COMMIT_ROLE_LABELING_ERROR` với `HISTORY_DRIFT = NO`.
6. **Tách biệt JUnit SHA-256:**
   - Worktree A (`CODE_HEAD = 18704f14`): focused sha256 = `955d5be51888496739bb5cba896f3068e52a806cbf18a8b163306dbddc360be8`, full backend sha256 = `a9307d083d06eb4f85e5094dbe1513e9a4f4d2f8cb8b77dcf95eb7f7b3c2e171`.
   - Worktree B (`END_HEAD = 2678cc65`): focused sha256 = `3c219c3ab81e1ec3c7c4a463fcf0092cd96843202736383b88dfc19b9bf15a3a`, full backend sha256 = `a36f82b9841569d4842637639809549fa97eb28d050b1507c472d86b6f19edbb`.

---

## 2. Bảng Danh Mục Các Wave Thực Nghiệm

## WAVE_ID = COMPLETION_RUNNER_REPAIR_OFFLINE
- **DATE:** 2026-09-17
- **REPORT:** docs/evaluation/geometry/photo-problem-to-scene/completion-runner-repair-offline/report.md
- **ARTIFACT_DIRECTORY:** docs/evaluation/geometry/photo-problem-to-scene/completion-runner-repair-offline/
- **START_BASE:** bd370157
- **CODE_COMMIT:** 25c3f5b8
- **EVIDENCE_COMMIT_ROLE:** 35d84da0
- **CLASSIFICATION:** RUNNER_REPAIR_OFFLINE
- **PRODUCT_CHANGE:** NO
- **MODEL_REQUEST_COUNT:** 0
- **CANDIDATE_CHANGE:** NO
- **CACHE_CHANGE:** NO
- **CORRECTED_BY:** NONE
- **SUPERSEDES:** NONE
- **THESIS_USE:** SUPPORTING_EVIDENCE

## WAVE_ID = STRUCTURED_RELATION_SAFETY_REPAIR
- **DATE:** 2026-09-17
- **REPORT:** docs/evaluation/geometry/photo-problem-to-scene/structured-relation-safety-repair/report.md
- **ARTIFACT_DIRECTORY:** docs/evaluation/geometry/photo-problem-to-scene/structured-relation-safety-repair/
- **START_BASE:** 35d84da0
- **CODE_COMMIT:** 8dd5f8b6
- **EVIDENCE_COMMIT_ROLE:** cac49a09
- **CLASSIFICATION:** COMPILER_SAFETY_REPAIR
- **PRODUCT_CHANGE:** YES
- **MODEL_REQUEST_COUNT:** 0
- **CANDIDATE_CHANGE:** YES
- **CACHE_CHANGE:** NO
- **CORRECTED_BY:** NONE
- **SUPERSEDES:** NONE
- **THESIS_USE:** CORE_CONTRIBUTION

## WAVE_ID = N04_TARGETED_REJECTION_REGISTRY_V2_PREREGISTRATION
- **DATE:** 2026-09-17
- **REPORT:** docs/evaluation/geometry/photo-problem-to-scene/n04-targeted-rejection-registry-v2-preregistration/report.md
- **ARTIFACT_DIRECTORY:** docs/evaluation/geometry/photo-problem-to-scene/n04-targeted-rejection-registry-v2-preregistration/
- **START_BASE:** cac49a09
- **CODE_COMMIT:** 330334a0
- **EVIDENCE_COMMIT_ROLE:** d01254c2
- **CLASSIFICATION:** EVALUATION_PREREGISTRATION
- **PRODUCT_CHANGE:** NO
- **MODEL_REQUEST_COUNT:** 0
- **CANDIDATE_CHANGE:** NO
- **CACHE_CHANGE:** NO
- **CORRECTED_BY:** NONE
- **SUPERSEDES:** NONE
- **THESIS_USE:** EVALUATION_METHODOLOGY

## WAVE_ID = COMPLETION_MEASUREMENT_REPAIR_OFFLINE_POST_SAFETY
- **DATE:** 2026-09-18
- **REPORT:** docs/evaluation/geometry/photo-problem-to-scene/completion-measurement-repair-offline-post-safety/report.md
- **ARTIFACT_DIRECTORY:** docs/evaluation/geometry/photo-problem-to-scene/completion-measurement-repair-offline-post-safety/
- **START_BASE:** d01254c2
- **CODE_COMMIT:** e0fbbb22
- **EVIDENCE_COMMIT_ROLE:** e76419f4
- **CLASSIFICATION:** RUNNER_MEASUREMENT_REPAIR
- **PRODUCT_CHANGE:** NO
- **MODEL_REQUEST_COUNT:** 0
- **CANDIDATE_CHANGE:** NO
- **CACHE_CHANGE:** NO
- **CORRECTED_BY:** NONE
- **SUPERSEDES:** NONE
- **THESIS_USE:** SUPPORTING_EVIDENCE

## WAVE_ID = RETRY_REMAINING_PREREGISTERED_CASES_POST_MEASUREMENT_REPAIR
- **DATE:** 2026-09-18
- **REPORT:** docs/evaluation/geometry/photo-problem-to-scene/multicase-benchmark-completion-live-post-measurement-repair/report.md
- **ARTIFACT_DIRECTORY:** docs/evaluation/geometry/photo-problem-to-scene/multicase-benchmark-completion-live-post-measurement-repair/
- **START_BASE:** e76419f4
- **CODE_COMMIT:** NONE
- **EVIDENCE_COMMIT_ROLE:** 12df583a
- **CLASSIFICATION:** LIVE_EVALUATION
- **PRODUCT_CHANGE:** NO
- **MODEL_REQUEST_COUNT:** 12
- **CANDIDATE_CHANGE:** NO
- **CACHE_CHANGE:** NO
- **CORRECTED_BY:** NONE
- **SUPERSEDES:** NONE
- **THESIS_USE:** EMPIRICAL_RESULTS

## WAVE_ID = ANALYZE_FAILURE_CLUSTER_DIAGNOSIS
- **DATE:** 2026-09-19
- **REPORT:** docs/evaluation/geometry/photo-problem-to-scene/analyze-failure-cluster-diagnosis/report.md
- **ARTIFACT_DIRECTORY:** docs/evaluation/geometry/photo-problem-to-scene/analyze-failure-cluster-diagnosis/
- **START_BASE:** 12df583a
- **CODE_COMMIT:** 5806fec9
- **EVIDENCE_COMMIT_ROLE:** 0ff69cbb
- **CLASSIFICATION:** DIAGNOSIS_OFFLINE
- **PRODUCT_CHANGE:** NO
- **MODEL_REQUEST_COUNT:** 0
- **CANDIDATE_CHANGE:** NO
- **CACHE_CHANGE:** NO
- **CORRECTED_BY:** NONE
- **SUPERSEDES:** NONE
- **THESIS_USE:** SUPPORTING_EVIDENCE

## WAVE_ID = FRESH_PREREGISTERED_FAILURE_REPRODUCTION
- **DATE:** 2026-09-19
- **REPORT:** docs/evaluation/geometry/photo-problem-to-scene/fresh-preregistered-failure-reproduction/report.md
- **ARTIFACT_DIRECTORY:** docs/evaluation/geometry/photo-problem-to-scene/fresh-preregistered-failure-reproduction/
- **START_BASE:** 0ff69cbb
- **CODE_COMMIT:** 2dbf23c7
- **EVIDENCE_COMMIT_ROLE:** 45702b36
- **CLASSIFICATION:** REPRODUCTION_PREREGISTRATION
- **PRODUCT_CHANGE:** NO
- **MODEL_REQUEST_COUNT:** 1
- **CANDIDATE_CHANGE:** NO
- **CACHE_CHANGE:** NO
- **CORRECTED_BY:** NONE
- **SUPERSEDES:** NONE
- **THESIS_USE:** SUPPORTING_EVIDENCE

## WAVE_ID = SAFE_STRUCTURE_TRACE_REPAIR_OFFLINE
- **DATE:** 2026-09-20
- **REPORT:** docs/evaluation/geometry/photo-problem-to-scene/safe-structure-trace-repair-offline/report.md
- **ARTIFACT_DIRECTORY:** docs/evaluation/geometry/photo-problem-to-scene/safe-structure-trace-repair-offline/
- **START_BASE:** 45702b36
- **CODE_COMMIT:** 866a1257
- **EVIDENCE_COMMIT_ROLE:** efee245c
- **CLASSIFICATION:** RUNNER_PERSISTENCE_REPAIR
- **PRODUCT_CHANGE:** NO
- **MODEL_REQUEST_COUNT:** 0
- **CANDIDATE_CHANGE:** NO
- **CACHE_CHANGE:** NO
- **CORRECTED_BY:** SAFE_STRUCTURE_TRACE_REPAIR_EVIDENCE_RECONCILIATION
- **SUPERSEDES:** NONE
- **THESIS_USE:** SUPPORTING_EVIDENCE

## WAVE_ID = SAFE_STRUCTURE_TRACE_REPAIR_EVIDENCE_RECONCILIATION
- **DATE:** 2026-09-20
- **REPORT:** docs/evaluation/geometry/photo-problem-to-scene/safe-structure-trace-repair-evidence-reconciliation/report.md
- **ARTIFACT_DIRECTORY:** docs/evaluation/geometry/photo-problem-to-scene/safe-structure-trace-repair-evidence-reconciliation/
- **START_BASE:** efee245c
- **CODE_COMMIT:** NONE
- **EVIDENCE_COMMIT_ROLE:** c6c6448e
- **CLASSIFICATION:** RECONCILIATION_OFFLINE
- **PRODUCT_CHANGE:** NO
- **MODEL_REQUEST_COUNT:** 0
- **CANDIDATE_CHANGE:** NO
- **CACHE_CHANGE:** NO
- **CORRECTED_BY:** NONE
- **SUPERSEDES:** SAFE_STRUCTURE_TRACE_REPAIR_OFFLINE
- **THESIS_USE:** SUPPORTING_EVIDENCE

## WAVE_ID = FRESH_PREREGISTERED_FAILURE_REPRODUCTION_RETRY
- **DATE:** 2026-09-21
- **REPORT:** docs/evaluation/geometry/photo-problem-to-scene/fresh-preregistered-failure-reproduction-retry/report.md
- **ARTIFACT_DIRECTORY:** docs/evaluation/geometry/photo-problem-to-scene/fresh-preregistered-failure-reproduction-retry/
- **START_BASE:** c6c6448e
- **CODE_COMMIT:** 934b4aeb
- **EVIDENCE_COMMIT_ROLE:** d09331ea
- **CLASSIFICATION:** LIVE_RETRY_EVALUATION
- **PRODUCT_CHANGE:** NO
- **MODEL_REQUEST_COUNT:** 2
- **CANDIDATE_CHANGE:** NO
- **CACHE_CHANGE:** NO
- **CORRECTED_BY:** MODEL_VARIANCE_EVIDENCE_REVIEW
- **SUPERSEDES:** NONE
- **THESIS_USE:** EMPIRICAL_RESULTS

## WAVE_ID = MODEL_VARIANCE_EVIDENCE_REVIEW
- **DATE:** 2026-09-21
- **REPORT:** docs/evaluation/geometry/photo-problem-to-scene/model-variance-evidence-review/report.md
- **ARTIFACT_DIRECTORY:** docs/evaluation/geometry/photo-problem-to-scene/model-variance-evidence-review/
- **START_BASE:** d09331ea
- **CODE_COMMIT:** 3ba5afbb
- **EVIDENCE_COMMIT_ROLE:** 63eb0640
- **CLASSIFICATION:** EVIDENCE_REVIEW_OFFLINE
- **PRODUCT_CHANGE:** NO
- **MODEL_REQUEST_COUNT:** 0
- **CANDIDATE_CHANGE:** NO
- **CACHE_CHANGE:** NO
- **CORRECTED_BY:** MODEL_VARIANCE_EVIDENCE_PROVENANCE_REPAIR_OFFLINE
- **SUPERSEDES:** FRESH_PREREGISTERED_FAILURE_REPRODUCTION_RETRY
- **THESIS_USE:** EMPIRICAL_RESULTS

## WAVE_ID = MODEL_VARIANCE_EVIDENCE_PROVENANCE_REPAIR_OFFLINE
- **DATE:** 2026-09-22
- **REPORT:** docs/evaluation/geometry/photo-problem-to-scene/model-variance-evidence-provenance-repair/report.md
- **ARTIFACT_DIRECTORY:** docs/evaluation/geometry/photo-problem-to-scene/model-variance-evidence-provenance-repair/
- **START_BASE:** 63eb0640
- **CODE_COMMIT:** 18704f14
- **EVIDENCE_COMMIT_ROLE:** 2678cc65
- **CLASSIFICATION:** PROVENANCE_REPAIR_OFFLINE
- **PRODUCT_CHANGE:** NO
- **MODEL_REQUEST_COUNT:** 0
- **CANDIDATE_CHANGE:** NO
- **CACHE_CHANGE:** NO
- **CORRECTED_BY:** NONE
- **SUPERSEDES:** MODEL_VARIANCE_EVIDENCE_REVIEW
- **THESIS_USE:** AUTHORITATIVE_EVIDENCE

## WAVE_ID = DOCS_INFORMATION_ARCHITECTURE_AND_HANDOFF_HARDENING
- **DATE:** 2026-09-22
- **REPORT:** docs/evaluation/geometry/photo-problem-to-scene/docs-information-architecture-handoff-hardening/report.md
- **ARTIFACT_DIRECTORY:** docs/evaluation/geometry/photo-problem-to-scene/docs-information-architecture-handoff-hardening/
- **START_BASE:** 2678cc65
- **CODE_COMMIT:** 34c36872
- **EVIDENCE_COMMIT_ROLE:** c36f2042
- **CLASSIFICATION:** DOCS_HARDENING_OFFLINE
- **PRODUCT_CHANGE:** NO
- **MODEL_REQUEST_COUNT:** 0
- **CANDIDATE_CHANGE:** NO
- **CACHE_CHANGE:** NO
- **CORRECTED_BY:** DOCS_INFORMATION_ARCHITECTURE_EVIDENCE_PROVENANCE_REPAIR_OFFLINE
- **SUPERSEDES:** NONE
- **THESIS_USE:** ARCHITECTURE_HARDENING

## WAVE_ID = DOCS_INFORMATION_ARCHITECTURE_EVIDENCE_PROVENANCE_REPAIR_OFFLINE
- **DATE:** 2026-09-22
- **REPORT:** docs/evaluation/geometry/photo-problem-to-scene/docs-information-architecture-evidence-provenance-repair/report.md
- **ARTIFACT_DIRECTORY:** docs/evaluation/geometry/photo-problem-to-scene/docs-information-architecture-evidence-provenance-repair/
- **START_BASE:** c36f2042
- **CODE_COMMIT:** 27ed66aa
- **EVIDENCE_COMMIT_ROLE:** 02a7a860
- **CLASSIFICATION:** PROVENANCE_REPAIR_OFFLINE
- **PRODUCT_CHANGE:** NO
- **MODEL_REQUEST_COUNT:** 0
- **CANDIDATE_CHANGE:** NO
- **CACHE_CHANGE:** NO
- **CORRECTED_BY:** DOCS_TEST_TELEMETRY_RECONCILIATION_FINAL
- **SUPERSEDES:** DOCS_INFORMATION_ARCHITECTURE_AND_HANDOFF_HARDENING
- **THESIS_USE:** AUTHORITATIVE_EVIDENCE

## WAVE_ID = DOCS_TEST_TELEMETRY_RECONCILIATION_FINAL
- **DATE:** 2026-09-22
- **REPORT:** docs/evaluation/geometry/photo-problem-to-scene/docs-test-telemetry-reconciliation-final/report.md
- **ARTIFACT_DIRECTORY:** docs/evaluation/geometry/photo-problem-to-scene/docs-test-telemetry-reconciliation-final/
- **START_BASE:** 02a7a860
- **CODE_COMMIT:** dbb1ef1c
- **EVIDENCE_COMMIT_ROLE:** SELF
- **CLASSIFICATION:** TELEMETRY_RECONCILIATION_OFFLINE
- **PRODUCT_CHANGE:** NO
- **MODEL_REQUEST_COUNT:** 0
- **CANDIDATE_CHANGE:** NO
- **CACHE_CHANGE:** NO
- **CORRECTED_BY:** NONE
- **SUPERSEDES:** DOCS_INFORMATION_ARCHITECTURE_EVIDENCE_PROVENANCE_REPAIR_OFFLINE
- **THESIS_USE:** AUTHORITATIVE_EVIDENCE

## WAVE_ID = PRIMITIVE_COMPILER_SECOND_FAMILY_SELECTION_AND_PREREGISTRATION
- **DATE:** 2026-09-22
- **REPORT:** docs/evaluation/geometry/photo-problem-to-scene/primitive-compiler-second-family-selection/report.md
- **ARTIFACT_DIRECTORY:** docs/evaluation/geometry/photo-problem-to-scene/primitive-compiler-second-family-selection/
- **START_BASE:** 6ec2e0d3
- **CODE_COMMIT:** abb377b8
- **EVIDENCE_COMMIT_ROLE:** SELF
- **CLASSIFICATION:** PREREGISTRATION_OFFLINE
- **PRODUCT_CHANGE:** NO
- **MODEL_REQUEST_COUNT:** 0
- **CANDIDATE_CHANGE:** NO
- **CACHE_CHANGE:** NO
- **CORRECTED_BY:** SECOND_FAMILY_PREREGISTRATION_EVIDENCE_REPAIR_OFFLINE
- **SUPERSEDES:** NONE
- **THESIS_USE:** AUTHORITATIVE_EVIDENCE

## WAVE_ID = SECOND_FAMILY_PREREGISTRATION_EVIDENCE_REPAIR_OFFLINE
- **DATE:** 2026-09-22
- **REPORT:** docs/evaluation/geometry/photo-problem-to-scene/second-family-preregistration-evidence-repair/report.md
- **ARTIFACT_DIRECTORY:** docs/evaluation/geometry/photo-problem-to-scene/second-family-preregistration-evidence-repair/
- **START_BASE:** 2a5b28eb
- **CODE_COMMIT:** 4a218d2d
- **EVIDENCE_COMMIT_ROLE:** SELF
- **CLASSIFICATION:** EVIDENCE_REPAIR_OFFLINE
- **PRODUCT_CHANGE:** NO
- **MODEL_REQUEST_COUNT:** 0
- **CANDIDATE_CHANGE:** NO
- **CACHE_CHANGE:** NO
- **CORRECTED_BY:** SECOND_FAMILY_SOURCE_SCOPE_RECONCILIATION_OFFLINE
- **SUPERSEDES:** PRIMITIVE_COMPILER_SECOND_FAMILY_SELECTION_AND_PREREGISTRATION
- **THESIS_USE:** AUTHORITATIVE_EVIDENCE

## WAVE_ID = SECOND_FAMILY_SOURCE_SCOPE_RECONCILIATION_OFFLINE
- **DATE:** 2026-09-22
- **REPORT:** docs/evaluation/geometry/photo-problem-to-scene/second-family-source-scope-reconciliation/report.md
- **ARTIFACT_DIRECTORY:** docs/evaluation/geometry/photo-problem-to-scene/second-family-source-scope-reconciliation/
- **START_BASE:** dc444acd
- **CODE_COMMIT:** 4630f24d
- **EVIDENCE_COMMIT_ROLE:** SELF
- **CLASSIFICATION:** SOURCE_SCOPE_RECONCILIATION_OFFLINE
- **PRODUCT_CHANGE:** NO
- **MODEL_REQUEST_COUNT:** 0
- **CANDIDATE_CHANGE:** NO
- **CACHE_CHANGE:** NO
- **CORRECTED_BY:** NONE
- **SUPERSEDES:** SECOND_FAMILY_PREREGISTRATION_EVIDENCE_REPAIR_OFFLINE
- **THESIS_USE:** AUTHORITATIVE_EVIDENCE

## WAVE_ID = GENERIC_SOLID_TOPOLOGY_CONTRACT_DESIGN_AND_PREREGISTRATION_OFFLINE
- **DATE:** 2026-09-22
- **REPORT:** docs/evaluation/geometry/photo-problem-to-scene/generic-solid-topology-contract-design/report.md
- **ARTIFACT_DIRECTORY:** docs/evaluation/geometry/photo-problem-to-scene/generic-solid-topology-contract-design/
- **START_BASE:** 65d09a89
- **CODE_COMMIT:** d0ba8bb7
- **EVIDENCE_COMMIT_ROLE:** SELF
- **CLASSIFICATION:** CONTRACT_DESIGN_AND_PREREGISTRATION_OFFLINE
- **PRODUCT_CHANGE:** NO
- **MODEL_REQUEST_COUNT:** 0
- **CANDIDATE_CHANGE:** NO
- **CACHE_CHANGE:** NO
- **CORRECTED_BY:** NONE
- **SUPERSEDES:** NONE
- **THESIS_USE:** AUTHORITATIVE_EVIDENCE

## WAVE_ID = PRIMITIVE_COMPILER_SECOND_FAMILY_VERTICAL_SLICE_OFFLINE
- **DATE:** 2026-09-22
- **REPORT:** docs/evaluation/geometry/photo-problem-to-scene/primitive-compiler-second-family-vertical-slice/report.md
- **ARTIFACT_DIRECTORY:** docs/evaluation/geometry/photo-problem-to-scene/primitive-compiler-second-family-vertical-slice/
- **START_BASE:** f4a547ab
- **CODE_COMMIT:** 5a5534fe
- **EVIDENCE_COMMIT_ROLE:** SELF
- **CLASSIFICATION:** VERTICAL_SLICE_IMPLEMENTATION_AND_VERIFICATION_OFFLINE
- **PRODUCT_CHANGE:** YES
- **MODEL_REQUEST_COUNT:** 0
- **CANDIDATE_CHANGE:** YES
- **CORRECTED_BY:** SECOND_FAMILY_FROZEN_BENCHMARK_ALIGNMENT_REPAIR_OFFLINE
- **SUPERSEDES:** NONE
- **THESIS_USE:** AUTHORITATIVE_EVIDENCE

## WAVE_ID = SECOND_FAMILY_FROZEN_BENCHMARK_ALIGNMENT_REPAIR_OFFLINE
- **DATE:** 2026-09-22
- **REPORT:** docs/evaluation/geometry/photo-problem-to-scene/second-family-frozen-benchmark-alignment-repair/report.md
- **ARTIFACT_DIRECTORY:** docs/evaluation/geometry/photo-problem-to-scene/second-family-frozen-benchmark-alignment-repair/
- **START_BASE:** b4521d28
- **CODE_COMMIT:** 0714e929
- **EVIDENCE_COMMIT_ROLE:** SELF
- **CLASSIFICATION:** REPORTING_AND_TEST_ASSERTION_EVIDENCE_MISMATCH
- **PRODUCT_CHANGE:** NO
- **MODEL_REQUEST_COUNT:** 0
- **CANDIDATE_CHANGE:** NO
- **CACHE_CHANGE:** NO
- **CORRECTED_BY:** NONE
- **SUPERSEDES:** PRIMITIVE_COMPILER_SECOND_FAMILY_VERTICAL_SLICE_OFFLINE
- **THESIS_USE:** AUTHORITATIVE_EVIDENCE

## WAVE_ID = SECOND_FAMILY_POST_VERTICAL_SLICE_FULL_REGRESSION_REPAIR_OFFLINE_GATE_2
- **DATE:** 2026-09-23
- **REPORT:** docs/evaluation/reports/SECOND_FAMILY_POST_VERTICAL_SLICE_FULL_REGRESSION_REPAIR_OFFLINE_GATE_2.md
- **ARTIFACT_DIRECTORY:** NONE
- **START_BASE:** 8703fb50
- **CODE_COMMIT:** SELF
- **EVIDENCE_COMMIT_ROLE:** SELF
- **CLASSIFICATION:** REGRESSION_REPAIR_OFFLINE
- **PRODUCT_CHANGE:** NO
- **MODEL_REQUEST_COUNT:** 0
- **CANDIDATE_CHANGE:** NO
- **CACHE_CHANGE:** NO
- **CORRECTED_BY:** SCHEMA_SYNC_AND_CANDIDATE_REFREEZE_REPAIR_OFFLINE
- **SUPERSEDES:** NONE
- **THESIS_USE:** AUTHORITATIVE_EVIDENCE

## WAVE_ID = SCHEMA_SYNC_AND_CANDIDATE_REFREEZE_REPAIR_OFFLINE
- **DATE:** 2026-09-23
- **REPORT:** docs/evaluation/semantic-benchmark/report.md
- **ARTIFACT_DIRECTORY:** docs/evaluation/semantic-benchmark/
- **START_BASE:** c69eef96
- **CODE_COMMIT:** 6eb23e8d
- **EVIDENCE_COMMIT_ROLE:** SELF
- **CLASSIFICATION:** SCHEMA_SYNC_AND_CANDIDATE_REFREEZE_OFFLINE
- **PRODUCT_CHANGE:** NO
- **MODEL_REQUEST_COUNT:** 0
- **CANDIDATE_CHANGE:** YES (measured_system.tree_hash fc88b200… → 669ea2f1…, schema_hash 3db1e1c… → 7610ff0…)
- **CACHE_CHANGE:** NO (CACHE_VERSION 100)
- **CORRECTED_BY:** NONE
- **SUPERSEDES:** SECOND_FAMILY_POST_VERTICAL_SLICE_FULL_REGRESSION_REPAIR_OFFLINE_GATE_2
- **THESIS_USE:** AUTHORITATIVE_EVIDENCE

## WAVE_ID = SECOND_FAMILY_LIVE_SCHEMA_REVALIDATION_PREREGISTRATION
- **DATE:** 2026-09-24
- **REPORT:** docs/evaluation/geometry/photo-problem-to-scene/second-family-live-schema-revalidation-preregistration/report.md
- **ARTIFACT_DIRECTORY:** docs/evaluation/geometry/photo-problem-to-scene/second-family-live-schema-revalidation-preregistration/
- **START_BASE:** 002b8da5
- **CODE_COMMIT:** NONE
- **EVIDENCE_COMMIT_ROLE:** SELF
- **CLASSIFICATION:** PREREGISTRATION_OFFLINE
- **PRODUCT_CHANGE:** NO
- **MODEL_REQUEST_COUNT:** 0
- **CANDIDATE_CHANGE:** NO (tree_hash 669ea2f1…, schema_hash 7610ff0…)
- **CACHE_CHANGE:** NO (CACHE_VERSION 100)
- **CORRECTED_BY:** NONE
- **SUPERSEDES:** NONE
- **THESIS_USE:** AUTHORITATIVE_EVIDENCE

## WAVE_ID = SECOND_FAMILY_LIVE_SCHEMA_REVALIDATION
- **DATE:** 2026-09-24
- **REPORT:** docs/evaluation/geometry/photo-problem-to-scene/second-family-live-schema-revalidation/report.md
- **ARTIFACT_DIRECTORY:** docs/evaluation/geometry/photo-problem-to-scene/second-family-live-schema-revalidation/
- **START_BASE:** ef8af771
- **CODE_COMMIT:** NONE
- **EVIDENCE_COMMIT_ROLE:** SELF
- **CLASSIFICATION:** SCHEMA_ACCEPTED_MODEL_SEMANTIC_FAILURE
- **PRODUCT_CHANGE:** NO
- **MODEL_REQUEST_COUNT:** 1
- **CANDIDATE_CHANGE:** NO (tree_hash 669ea2f1…, schema_hash 7610ff0…)
- **CACHE_CHANGE:** NO (CACHE_VERSION 100)
- **CORRECTED_BY:** SECOND_FAMILY_LIVE_MEASUREMENT_RECONCILIATION_OFFLINE
- **SUPERSEDES:** NONE
- **THESIS_USE:** AUTHORITATIVE_EVIDENCE

## WAVE_ID = SECOND_FAMILY_LIVE_MEASUREMENT_RECONCILIATION_OFFLINE
- **DATE:** 2026-09-24
- **REPORT:** docs/evaluation/geometry/photo-problem-to-scene/second-family-live-measurement-reconciliation/report.md
- **ARTIFACT_DIRECTORY:** docs/evaluation/geometry/photo-problem-to-scene/second-family-live-measurement-reconciliation/
- **START_BASE:** 532f447e
- **CODE_COMMIT:** NONE
- **EVIDENCE_COMMIT_ROLE:** SELF
- **CLASSIFICATION:** HISTORICAL_EVIDENCE_INSUFFICIENT
- **PRODUCT_CHANGE:** NO
- **MODEL_REQUEST_COUNT:** 0
- **CANDIDATE_CHANGE:** NO (tree_hash 669ea2f1…, schema_hash 7610ff0…)
- **CACHE_CHANGE:** NO (CACHE_VERSION 100)
- **CORRECTED_BY:** NONE
- **SUPERSEDES:** SECOND_FAMILY_LIVE_SCHEMA_REVALIDATION
- **THESIS_USE:** AUTHORITATIVE_EVIDENCE

## WAVE_ID = SECOND_FAMILY_LIVE_RETRY_PREREGISTRATION
- **DATE:** 2026-09-24
- **REPORT:** docs/evaluation/geometry/photo-problem-to-scene/second-family-live-retry-preregistration/report.md
- **ARTIFACT_DIRECTORY:** docs/evaluation/geometry/photo-problem-to-scene/second-family-live-retry-preregistration/
- **START_BASE:** 462645ec
- **CODE_COMMIT:** ab7d94eb
- **EVIDENCE_COMMIT_ROLE:** SELF
- **CLASSIFICATION:** PREREGISTRATION_OFFLINE
- **PRODUCT_CHANGE:** NO
- **MODEL_REQUEST_COUNT:** 0
- **CANDIDATE_CHANGE:** NO (tree_hash 669ea2f1…, schema_hash 7610ff0…)
- **CACHE_CHANGE:** NO (CACHE_VERSION 100)
- **CORRECTED_BY:** NONE
- **SUPERSEDES:** NONE
- **THESIS_USE:** AUTHORITATIVE_EVIDENCE

## WAVE_ID = SECOND_FAMILY_LIVE_RETRY
- **DATE:** 2026-09-24
- **REPORT:** docs/evaluation/geometry/photo-problem-to-scene/second-family-live-retry/report.md
- **ARTIFACT_DIRECTORY:** docs/evaluation/geometry/photo-problem-to-scene/second-family-live-retry/
- **START_BASE:** 5d92afa2
- **CODE_COMMIT:** NONE
- **EVIDENCE_COMMIT_ROLE:** SELF
- **CLASSIFICATION:** SCHEMA_ACCEPTED_PIPELINE_PASS
- **PRODUCT_CHANGE:** NO
- **MODEL_REQUEST_COUNT:** 1
- **CANDIDATE_CHANGE:** NO (tree_hash 669ea2f1…, schema_hash 7610ff0…)
- **CACHE_CHANGE:** NO (CACHE_VERSION 100)
- **CORRECTED_BY:** NONE
- **SUPERSEDES:** NONE
- **THESIS_USE:** AUTHORITATIVE_EVIDENCE

## WAVE_ID = PRISM_VERTICAL_SLICE_MERGE_READINESS_REVIEW
- **DATE:** 2026-09-24
- **REPORT:** docs/evaluation/geometry/photo-problem-to-scene/prism-vertical-slice-merge-readiness/report.md
- **ARTIFACT_DIRECTORY:** docs/evaluation/geometry/photo-problem-to-scene/prism-vertical-slice-merge-readiness/
- **START_BASE:** d3fc1c72
- **CODE_COMMIT:** NONE
- **EVIDENCE_COMMIT_ROLE:** SELF
- **CLASSIFICATION:** MERGE_READINESS_REVIEW_PASS
- **PRODUCT_CHANGE:** NO
- **MODEL_REQUEST_COUNT:** 0
- **CANDIDATE_CHANGE:** NO (tree_hash 669ea2f1…, schema_hash 7610ff0…)
- **CACHE_CHANGE:** NO (CACHE_VERSION 100)
- **CORRECTED_BY:** PRISM_MERGE_READINESS_EVIDENCE_IDENTITY_RECONCILIATION_OFFLINE
- **SUPERSEDES:** NONE
- **THESIS_USE:** AUTHORITATIVE_EVIDENCE

## WAVE_ID = PRISM_MERGE_READINESS_EVIDENCE_IDENTITY_RECONCILIATION_OFFLINE
- **DATE:** 2026-09-24
- **REPORT:** docs/evaluation/geometry/photo-problem-to-scene/prism-merge-readiness-evidence-identity-reconciliation/report.md
- **ARTIFACT_DIRECTORY:** docs/evaluation/geometry/photo-problem-to-scene/prism-merge-readiness-evidence-identity-reconciliation/
- **START_BASE:** f0d040f6
- **CODE_COMMIT:** NONE
- **EVIDENCE_COMMIT_ROLE:** SELF
- **CLASSIFICATION:** PASS_WITH_EVIDENCE_LABEL_CORRECTION
- **PRODUCT_CHANGE:** NO
- **MODEL_REQUEST_COUNT:** 0
- **CANDIDATE_CHANGE:** NO (tree_hash 669ea2f1…, schema_hash 7610ff0…)
- **CACHE_CHANGE:** NO (CACHE_VERSION 100)
- **CORRECTED_BY:** NONE
- **SUPERSEDES:** PRISM_VERTICAL_SLICE_MERGE_READINESS_REVIEW
- **THESIS_USE:** AUTHORITATIVE_EVIDENCE

## WAVE_ID = REFRESH_REMOTE_MAIN_AND_REVALIDATE_MERGE_BASE
- **DATE:** 2026-09-24
- **REPORT:** docs/evaluation/geometry/photo-problem-to-scene/remote-main-refresh-revalidation/report.md
- **ARTIFACT_DIRECTORY:** docs/evaluation/geometry/photo-problem-to-scene/remote-main-refresh-revalidation/
- **START_BASE:** f0d8f4b2
- **CODE_COMMIT:** NONE
- **EVIDENCE_COMMIT_ROLE:** SELF
- **CLASSIFICATION:** REMOTE_INTEGRATION_READY
- **PRODUCT_CHANGE:** NO
- **MODEL_REQUEST_COUNT:** 0
- **CANDIDATE_CHANGE:** NO (tree_hash 669ea2f1…, schema_hash 7610ff0…)
- **CACHE_CHANGE:** NO (CACHE_VERSION 100)
- **CORRECTED_BY:** NONE
- **SUPERSEDES:** NONE
- **THESIS_USE:** AUTHORITATIVE_EVIDENCE

## WAVE_ID = CUBOID_CUBE_VISUAL_INTEGRITY
- **DATE:** 2026-09-26
- **REPORT:** NONE (artifact-only historical wave)
- **ARTIFACT_DIRECTORY:** docs/evaluation/geometry/cuboid-cube-visual-integrity/
- **START_BASE:** 51e0c9ca
- **CODE_COMMIT:** 08c118f0
- **EVIDENCE_COMMIT_ROLE:** d9e79a00
- **CLASSIFICATION:** SUPERSEDED_EVIDENCE
- **PRODUCT_CHANGE:** YES
- **MODEL_REQUEST_COUNT:** 0
- **CANDIDATE_CHANGE:** YES (historical fd9d61dd…)
- **CACHE_CHANGE:** NO (CACHE_VERSION 102)
- **CORRECTED_BY:** CUBOID_VISUAL_SEMANTIC_CLOSURE_AND_CROSS_FAMILY_REGRESSION_AUDIT
- **SUPERSEDES:** NONE
- **THESIS_USE:** HISTORICAL_ONLY

## WAVE_ID = CUBOID_VISUAL_SEMANTIC_CLOSURE_AND_CROSS_FAMILY_REGRESSION_AUDIT
- **DATE:** 2026-09-27
- **REPORT:** docs/evaluation/geometry/cuboid-cube-semantic-closure-20260927/report.md
- **ARTIFACT_DIRECTORY:** docs/evaluation/geometry/cuboid-cube-semantic-closure-20260927/; docs/evaluation/geometry/cross-family-regression-20260927/
- **START_BASE:** d9e79a00
- **CODE_COMMIT:** 2822beb3
- **EVIDENCE_COMMIT_ROLE:** 40c20948
- **CLASSIFICATION:** PASS_WITH_EXPLICIT_TIER_A_EVIDENCE_GAPS
- **PRODUCT_CHANGE:** YES
- **MODEL_REQUEST_COUNT:** 0
- **CANDIDATE_CHANGE:** YES (tree_hash 72516eb5…, clean product commit 2822beb3)
- **CACHE_CHANGE:** NO (CACHE_VERSION 102)
- **CORRECTED_BY:** NONE
- **SUPERSEDES:** CUBOID_CUBE_VISUAL_INTEGRITY
- **THESIS_USE:** AUTHORITATIVE_WITH_DECLARED_SCOPE

## WAVE_ID = CLOSE_GENERIC_TIER_A_BROWSER_EVIDENCE_BEFORE_CUBOID_MERGE
- **DATE:** 2026-09-27
- **REPORT:** docs/evaluation/geometry/generic-tier-a-browser-closure-20260927/report.md
- **ARTIFACT_DIRECTORY:** docs/evaluation/geometry/generic-tier-a-browser-closure-20260927/
- **START_BASE:** 1c83418a
- **CODE_COMMIT:** 2747f4b926511bd526e2eab541099f01e4b8acb5
- **MEASUREMENT_COMMIT:** 2747f4b926511bd526e2eab541099f01e4b8acb5
- **EVIDENCE_COMMIT_ROLE:** 7cee042c9a539f89970722ac56eb9f490d5e753b
- **CLASSIFICATION:** GENERIC_TIER_A_BROWSER_CLOSURE_PASS_MERGE_READY
- **PRODUCT_CHANGE:** NO
- **MODEL_REQUEST_COUNT:** 0
- **CANDIDATE_CHANGE:** NO (product commit 2822beb3, tree_hash 72516eb5…)
- **CACHE_CHANGE:** NO (CACHE_VERSION 102)
- **CORRECTED_BY:** GENERIC_TIER_A_BROWSER_EVIDENCE_SEMANTIC_CORRECTION
- **SUPERSEDES:** NONE (closes the explicit NOT_MEASURED scope in the cuboid audit)
- **THESIS_USE:** HISTORICAL_ONLY

## WAVE_ID = GENERIC_TIER_A_BROWSER_EVIDENCE_SEMANTIC_CORRECTION
- **DATE:** 2026-09-27
- **REPORT:** docs/evaluation/geometry/generic-tier-a-browser-semantic-correction-20260927/report.md
- **ARTIFACT_DIRECTORY:** docs/evaluation/geometry/generic-tier-a-browser-semantic-correction-20260927/
- **START_BASE:** 26479cc7
- **CODE_COMMIT:** NONE
- **EVIDENCE_COMMIT_ROLE:** da86db7f138b1a3a9293cb6fb9f5c64444faca71
- **CLASSIFICATION:** PRODUCT_REGRESSION_FOUND_AND_PRIOR_EVIDENCE_INVALIDATED
- **PRODUCT_CHANGE:** NO
- **MODEL_REQUEST_COUNT:** 0
- **CANDIDATE_CHANGE:** NO (product commit 2822beb3, tree_hash 72516eb5…)
- **CACHE_CHANGE:** NO (CACHE_VERSION 102)
- **CORRECTED_BY:** CROSS_FAMILY_SCENE3D_PRODUCT_SEMANTIC_REPAIR
- **SUPERSEDES:** CLOSE_GENERIC_TIER_A_BROWSER_EVIDENCE_BEFORE_CUBOID_MERGE
- **THESIS_USE:** AUTHORITATIVE_CORRECTION

## WAVE_ID = CROSS_FAMILY_SCENE3D_PRODUCT_SEMANTIC_REPAIR
- **DATE:** 2026-09-27
- **REPORT:** docs/evaluation/geometry/runs/20260927-cross-family-scene3d-product-semantic-repair/REPORT.md
- **ARTIFACT_DIRECTORY:** docs/evaluation/geometry/runs/20260927-cross-family-scene3d-product-semantic-repair/
- **START_BASE:** 686a8e0e5f8540725c0a500429cc18a7faf1015a
- **CODE_COMMIT:** 5dd9f2b2851cdef64de0272f9a3d2b41bb05ad45
- **MEASUREMENT_COMMIT:** f5fefce02bf6f930c29b58a12979340ac2affe5d
- **EVIDENCE_COMMIT_ROLE:** 5f2f24f064d8f06de41e76353fb61ff5a74e7afa
- **CLASSIFICATION:** READY_FOR_HUMAN_VISUAL_REVIEW
- **PRODUCT_CHANGE:** YES
- **MODEL_REQUEST_COUNT:** 0
- **CANDIDATE_CHANGE:** YES (72516eb5… -> 5d8eb3af…, product commit 5dd9f2b2)
- **CACHE_CHANGE:** NO (CACHE_VERSION 102, fingerprint b1714b56… unchanged)
- **CORRECTED_BY:** CROSS_FAMILY_HIDDEN_LINE_OCCLUSION_ORACLE_AND_FORMATION_REPAIR
- **SUPERSEDES:** NONE (repairs the regression identified by `GENERIC_TIER_A_BROWSER_EVIDENCE_SEMANTIC_CORRECTION`; does not rewrite that historical finding)
- **THESIS_USE:** AUTHORITATIVE_AUTOMATION_PENDING_HUMAN_VISUAL_REVIEW

## WAVE_ID = CROSS_FAMILY_HIDDEN_LINE_OCCLUSION_ORACLE_AND_FORMATION_REPAIR
- **DATE:** 2026-09-28
- **REPORT:** docs/evaluation/geometry/runs/20260928-cross-family-hidden-line-occlusion-oracle-and-formation-repair/REPORT.md
- **ARTIFACT_DIRECTORY:** docs/evaluation/geometry/runs/20260928-cross-family-hidden-line-occlusion-oracle-and-formation-repair/
- **START_BASE:** 532d436611d58023cfabac6020f1ad85e2446e16
- **CODE_COMMIT:** 50a31e0b7124cb038ff5c56dd9c856778a263725
- **ORACLE_HARNESS_COMMIT:** 1dab0f7db516e8ce8eee1280ded4d220a10018d5
- **MEASUREMENT_COMMIT:** e115c31df24efc35fe1d5590e3cab6737b5b13d8
- **EVIDENCE_COMMIT_ROLE:** 09934eb7d0850d3f1f6d5c4f4c79f93b33bb92d9
- **CLASSIFICATION:** VERIFICATION_NOT_CLEAN
- **PRODUCT_CHANGE:** YES
- **MODEL_REQUEST_COUNT:** 0
- **CANDIDATE_CHANGE:** YES (tree_hash 5d8eb3af… -> 31725284…, CACHE_VERSION unchanged)
- **CACHE_CHANGE:** NO (CACHE_VERSION 102, fingerprint b1714b56… unchanged)
- **CORRECTED_BY:** VERIFICATION_CLEANUP_AFTER_OCCLUSION_REPAIR
- **SUPERSEDES:** NONE (additively corrects the prior readiness conclusion; historical artifacts remain intact)
- **THESIS_USE:** AUTHORITATIVE_CORRECTION_NOT_READY_FOR_HUMAN_REVIEW
- **AUTHORITATIVE_FILES:** `RUN.json` · `MANIFEST.json` · `HANDOFF.md` · `results/VERIFICATION_SUMMARY.json` · `inputs/human_expected_visibility.json` · `contact-sheet.png` (trong ARTIFACT_DIRECTORY) · recovery inventory `docs/evaluation/geometry/worktree-recovery/WORKTREE_RECOVERY_INVENTORY.json`
- **RUN_ID_POLICY:** LEGACY_LONG_RUN_ID — giữ nguyên đường dẫn; run mới theo `docs/evaluation/RUN_NAMING.md`

## WAVE_ID = VERIFICATION_CLEANUP_AFTER_OCCLUSION_REPAIR
- **DATE:** 2026-09-28
- **REPORT:** docs/evaluation/geometry/runs/w09-verify-cleanup/REPORT.md
- **ARTIFACT_DIRECTORY:** docs/evaluation/geometry/runs/w09-verify-cleanup/
- **START_BASE:** 42c736ead3433d32d4cd2b1c3fd93c41e691d3ae
- **CODE_COMMIT:** f337323f599964246507017613cfe3c016e71a32 (backend) · 7b8528a95d364c6a624922d9acff789239ed3ef8 (frontend + harness)
- **MEASUREMENT_COMMIT:** defb77ede20bd952b08ac4996d3a2bf40bcfdb1a
- **EVIDENCE_COMMIT_ROLE:** 774377dd
- **CLASSIFICATION:** READY_FOR_HUMAN_VISUAL_REVIEW
- **PRODUCT_CHANGE:** YES
- **MODEL_REQUEST_COUNT:** 0
- **CANDIDATE_CHANGE:** YES (tree_hash 31725284… -> 3bc9415b…, CACHE_VERSION unchanged)
- **CACHE_CHANGE:** NO (CACHE_VERSION 102, fingerprint b1714b56… unchanged)
- **CORRECTED_BY:** HUMAN_VISUAL_REVIEW_AND_PEDAGOGICAL_PLAYBACK_CLOSURE (human review FAIL_REQUIRES_PEDAGOGICAL_VISUAL_REPAIR, recorded additively in the w10 run; this run's files stay byte-identical)
- **SUPERSEDES:** NONE (additively corrects VERIFICATION_NOT_CLEAN of the occlusion wave; its artifacts and frozen registry remain byte-identical)
- **THESIS_USE:** HISTORICAL_AUTOMATION — human visual review FAILED afterwards; do not cite as visual acceptance. `inputs/REGISTERED_CAMERA_PREIMAGES.json` stays authoritative for the frozen registry.
- **AUTHORITATIVE_FILES:** `RUN.json` · `MANIFEST.json` · `HANDOFF.md` · `results/VERIFICATION_SUMMARY.json` · `results/BACKEND_FAILURE_RECONCILIATION.json` · `diagnostics/VERIFICATION_FAILURE_INVENTORY.json` · `diagnostics/MEASUREMENT_ATTEMPTS.json` · `inputs/REGISTERED_CAMERA_PREIMAGES.json` · `images/contact-sheet.png`
- **RUN_ID_POLICY:** SHORT_RUN_ID (`docs/evaluation/RUN_NAMING.md`)

## WAVE_ID = HUMAN_VISUAL_REVIEW_AND_PEDAGOGICAL_PLAYBACK_CLOSURE
- **DATE:** 2026-09-29
- **REPORT:** docs/evaluation/geometry/runs/w10-pedagogical-playback/REPORT.md
- **ARTIFACT_DIRECTORY:** docs/evaluation/geometry/runs/w10-pedagogical-playback/
- **START_BASE:** be23e88d
- **CODE_COMMIT:** 9dc56ae1 · f5a3adf2 (backend + frontend) · 7a03e50d · f0deaa0d (frontend)
- **MEASUREMENT_COMMIT:** 40ce889fe83b7220195a89f50c22757a02770511 (post-processing 52de6f22)
- **EVIDENCE_COMMIT_ROLE:** 8a09a5d8
- **CLASSIFICATION:** READY_FOR_HUMAN_VISUAL_REVIEW
- **PRODUCT_CHANGE:** YES
- **MODEL_REQUEST_COUNT:** 0
- **CANDIDATE_CHANGE:** YES (tree_hash 3bc9415b… -> 875bc19c… -> 8539acbc…)
- **CACHE_CHANGE:** YES (CACHE_VERSION 102 -> 103, user decision; fingerprint b1714b56… unchanged)
- **CORRECTED_BY:** W11_PEDAGOGICAL_FORMULA_VISUAL_POLISH_AND_HUMAN_REREVIEW (human review FAIL_REQUIRES_TARGETED_PEDAGOGICAL_REPAIR, recorded additively in the w11 run; this run's files stay byte-identical)
- **SUPERSEDED_FOR_HUMAN_VERDICT:** W11_PEDAGOGICAL_FORMULA_VISUAL_POLISH_AND_HUMAN_REREVIEW — its images are no longer the ones a reviewer should judge; its automation stays valid for the w10 candidate `8539acbc…`
- **CORRECTS:** VERIFICATION_CLEANUP_AFTER_OCCLUSION_REPAIR (human review FAIL_REQUIRES_PEDAGOGICAL_VISUAL_REPAIR)
- **SUPERSEDES:** NONE (w09 and occlusion-wave artifacts and the frozen registry remain byte-identical; the registry's expectations transfer to the new default camera only under `DECLARED_CAMERA_CHANGE`)
- **THESIS_USE:** HISTORICAL_AUTOMATION — human visual review FAILED afterwards (W10-H1…H9); do not cite as visual acceptance.
- **AUTHORITATIVE_FILES:** `RUN.json` · `MANIFEST.json` · `HANDOFF.md` · `REPORT.md` · `results/VERIFICATION_SUMMARY.json` · `results/BROWSER_EVIDENCE.json` · `results/OCCLUSION_MEASUREMENT.json` · `results/GOLDEN_REVIEW.json` · `images/playback/PLAYBACK_EVIDENCE.json` · `images/crops/CROPS_INDEX.json` · `images/contact-sheet.png` · `diagnostics/MEASUREMENT_ATTEMPTS.json` · `inputs/W09_HUMAN_VISUAL_REVIEW.json`
- **RUN_ID_POLICY:** SHORT_RUN_ID (`docs/evaluation/RUN_NAMING.md`)

## WAVE_ID = W11_PEDAGOGICAL_FORMULA_VISUAL_POLISH_AND_HUMAN_REREVIEW
- **DATE:** 2026-09-29
- **REPORT:** docs/evaluation/geometry/runs/w11-pedagogical-polish/REPORT.md
- **ARTIFACT_DIRECTORY:** docs/evaluation/geometry/runs/w11-pedagogical-polish/
- **START_BASE:** b9193766
- **CODE_COMMIT:** f147dde6 (backend) · e186b4cf · e633ad0c · 60292ecf (frontend)
- **MEASUREMENT_COMMIT:** 39e5404686fdf25ddae310759c87c8c64dd8dc41 (trace post-processing ac19e03d)
- **EVIDENCE_COMMIT_ROLE:** 5e3dbab4
- **CLASSIFICATION:** READY_FOR_HUMAN_VISUAL_REVIEW
- **PRODUCT_CHANGE:** YES
- **MODEL_REQUEST_COUNT:** 0
- **CANDIDATE_CHANGE:** YES (tree_hash 8539acbc… -> df04a613…, refrozen once)
- **CACHE_CHANGE:** YES (CACHE_VERSION 103 -> 104; fingerprint b1714b56… unchanged)
- **CORRECTED_BY:** W12_PEDAGOGICAL_TIMELINE_AND_SOURCE_GROUNDING_CLOSURE (human review NEEDS_CHANGES, W11-H1…H5, recorded additively in the w12 run; this run's files stay byte-identical)
- **SUPERSEDED_FOR_HUMAN_VERDICT:** W12_PEDAGOGICAL_TIMELINE_AND_SOURCE_GROUNDING_CLOSURE — its images are no longer the ones a reviewer should judge; its automation stays valid for the w11 candidate `df04a613…`, except that its LLM route served a GIVEN length absent from the text (W11-H5, closed in w12)
- **CORRECTS:** HUMAN_VISUAL_REVIEW_AND_PEDAGOGICAL_PLAYBACK_CLOSURE (human review FAIL_REQUIRES_TARGETED_PEDAGOGICAL_REPAIR)
- **SUPERSEDES:** HUMAN_VISUAL_REVIEW_AND_PEDAGOGICAL_PLAYBACK_CLOSURE for the human verdict only (w10, w09, the occlusion wave and the frozen registry remain byte-identical; the registry's expectations transfer under `DECLARED_CAMERA_CHANGE`)
- **THESIS_USE:** HISTORICAL_AUTOMATION — human visual review NEEDS_CHANGES afterwards (W11-H1…H5); do not cite as visual acceptance.
- **AUTHORITATIVE_FILES:** `RUN.json` · `MANIFEST.json` · `HANDOFF.md` · `REPORT.md` · `results/VERIFICATION_SUMMARY.json` · `results/BROWSER_EVIDENCE.json` · `results/OCCLUSION_MEASUREMENT.json` · `results/PLAYBACK_EVIDENCE.json` · `results/HIDDEN_EDGE_CROPS.json` · `images/<family>/SHEET.png` · `diagnostics/MEASUREMENT_ATTEMPTS.json` · `diagnostics/FORMULA_PROVENANCE_TRACE_BEFORE.json` · `diagnostics/FORMULA_PROVENANCE_TRACE_AFTER.json` · `inputs/W10_HUMAN_VISUAL_REVIEW.json` · `inputs/CANDIDATE_DIVERGENCE_CORRECTION.json`
- **RUN_ID_POLICY:** SHORT_RUN_ID (`wNN-short-slug`, `docs/evaluation/RUN_NAMING.md`)

## WAVE_ID = W12_PEDAGOGICAL_TIMELINE_AND_SOURCE_GROUNDING_CLOSURE
- **DATE:** 2026-09-30 … 2026-10-01
- **REPORT:** docs/evaluation/geometry/runs/w12-pedagogical-grounding-closure/REPORT.md
- **ARTIFACT_DIRECTORY:** docs/evaluation/geometry/runs/w12-pedagogical-grounding-closure/
- **START_BASE:** a4fd5fec
- **CODE_COMMIT:** 79eb1e59 · 8aaeae80 (backend) · 98b505ef · 233f8720 · 4014f311 (frontend) · d17550c3 (cache)
- **MEASUREMENT_COMMIT:** c243968b1ec263d2ab48040d569eec45efe9cfaa
- **EVIDENCE_COMMIT_ROLE:** 442584cf
- **CLASSIFICATION:** READY_FOR_HUMAN_VISUAL_REVIEW
- **PRODUCT_CHANGE:** YES
- **MODEL_REQUEST_COUNT:** 0
- **CANDIDATE_CHANGE:** YES (tree_hash df04a613… -> 8ffd6d46… -> 548f5b3b…, frozen three times; the last freeze moved only the product commit 8aaeae80 -> 4014f311)
- **CACHE_CHANGE:** YES (CACHE_VERSION 104 -> 105; fingerprint b1714b56… unchanged)
- **CORRECTED_BY:** W13_GEOMETRY_CAPABILITY_AND_NON_ABSOLUTE_ARCHITECTURE_PREREGISTRATION (human review NEEDS_CHANGES, W12-H1…H4, recorded additively in the w13 run; this run's files stay byte-identical)
- **CORRECTS:** W11_PEDAGOGICAL_FORMULA_VISUAL_POLISH_AND_HUMAN_REREVIEW (human review NEEDS_CHANGES)
- **SUPERSEDES:** W11_PEDAGOGICAL_FORMULA_VISUAL_POLISH_AND_HUMAN_REREVIEW for the human verdict only (w11, w10, w09, the occlusion wave and the frozen registry remain byte-identical); inside this run the attempts BROWSER-1 (e115eede) and BROWSER-2 (7b039621, committed in 399fc423) are superseded — `diagnostics/MEASUREMENT_ATTEMPTS.json`
- **THESIS_USE:** AUTHORITATIVE_AUTOMATION_FOR_CANDIDATE_548f5b3b — human visual review NEEDS_CHANGES afterwards (W12-H1…H4); do not cite as visual acceptance. It was the latest product measurement until w14 (candidate 40263983, measurement 380db58c); it stays valid for candidate 548f5b3b.
- **SUPERSEDED_FOR_HUMAN_VERDICT:** W14_GENERIC_FORMATION_AND_ASSUMPTION_FOUNDATION — its images are no longer the ones a reviewer should judge (w14 changes the formation of every polyhedral family); this run's files stay byte-identical.
- **AUTHORITATIVE_FILES:** `RUN.json` · `MANIFEST.json` · `HANDOFF.md` · `REPORT.md` · `results/VERIFICATION_SUMMARY.json` · `results/BROWSER_EVIDENCE.json` · `results/OCCLUSION_MEASUREMENT.json` · `results/PLAYBACK_EVIDENCE.json` · `results/HIDDEN_EDGE_CROPS.json` · `results/BACKEND_COUNT_RECONCILIATION.json` · `images/<family>/SHEET.png` · `diagnostics/MEASUREMENT_ATTEMPTS.json` · `diagnostics/hue-gate-known-answer-e115eede/KNOWN_ANSWER.json` · `diagnostics/WORKTREE_CLEANUP.json` · `inputs/W11_HUMAN_VISUAL_REVIEW.json` · `inputs/CANDIDATE_DIVERGENCE_CORRECTION.json`
- **RUN_ID_POLICY:** SHORT_RUN_ID (`wNN-short-slug`, `docs/evaluation/RUN_NAMING.md`)

## WAVE_ID = W13_GEOMETRY_CAPABILITY_AND_NON_ABSOLUTE_ARCHITECTURE_PREREGISTRATION
- **DATE:** 2026-10-01
- **REPORT:** docs/evaluation/geometry/runs/w13-geometry-preregistration/REPORT.md
- **ARTIFACT_DIRECTORY:** docs/evaluation/geometry/runs/w13-geometry-preregistration/
- **START_BASE:** bf5a7907
- **CODE_COMMIT:** NONE (no product code; the docs-audit allow-list in backend/scripts gained the W13/W14 action names)
- **MEASUREMENT_COMMIT:** NONE (offline reader probe only, run at bf5a7907)
- **EVIDENCE_COMMIT_ROLE:** SELF
- **CLASSIFICATION:** ARCHITECTURE_PREREGISTRATION_READY
- **PRODUCT_CHANGE:** NO
- **MODEL_REQUEST_COUNT:** 0
- **CANDIDATE_CHANGE:** NO (548f5b3b…, product commit 4014f311; verify PASS)
- **CACHE_CHANGE:** NO (CACHE_VERSION 105; verify PASS)
- **CORRECTED_BY:** NONE
- **CORRECTS:** W12_PEDAGOGICAL_TIMELINE_AND_SOURCE_GROUNDING_CLOSURE (human review NEEDS_CHANGES)
- **SUPERSEDES:** NONE (w12 stays the latest product automation; w13 adds no images, so nothing is superseded for the human verdict)
- **THESIS_USE:** ARCHITECTURE_AUDIT_AND_PREREGISTRATION — capability-by-layer matrix and the next-wave preregistration; not empirical results, not visual acceptance.
- **AUTHORITATIVE_FILES:** `RUN.json` · `MANIFEST.json` · `HANDOFF.md` · `REPORT.md` · `inputs/W12_HUMAN_VISUAL_REVIEW.json` · `results/ABSOLUTE_ASSUMPTION_INVENTORY.json` · `results/REMAINING_GEOMETRY_CAPABILITY_MATRIX.json` · `diagnostics/SOURCE_GROUNDING_PHRASING_PROBE.json` · `docs/architecture/geometry_capability_matrix_v2.json` · `docs/architecture/GEOMETRY_CAPABILITY_AND_NON_ABSOLUTE_AUDIT.md` · `docs/architecture/GENERIC_GEOMETRY_FOUNDATION_PREREGISTRATION.md`
- **RUN_ID_POLICY:** SHORT_RUN_ID (`wNN-short-slug`, `docs/evaluation/RUN_NAMING.md`)

## WAVE_ID = W14_GENERIC_FORMATION_AND_ASSUMPTION_FOUNDATION
- **DATE:** 2026-10-01 … 2026-10-02
- **REPORT:** docs/evaluation/geometry/runs/w14-generic-formation-assumption/REPORT.md
- **ARTIFACT_DIRECTORY:** docs/evaluation/geometry/runs/w14-generic-formation-assumption/
- **START_BASE:** ce9c672d
- **CODE_COMMIT:** 44f2dd32 (formation) · d537cf74 (trust policy) · 2f2c97b2 (length vocabulary) · 69d3c985 (sample text, frontend/src) · 733435ac (cache) · a2af56e4 (cleanup; last product commit)
- **MEASUREMENT_COMMIT:** 380db58c37da6088d8dba47647d15ba7ed77cf35
- **EVIDENCE_COMMIT_ROLE:** 54af39a4
- **CLASSIFICATION:** FORMATION_FOUNDATION_INCOMPLETE
- **PRODUCT_CHANGE:** YES
- **MODEL_REQUEST_COUNT:** 0
- **CANDIDATE_CHANGE:** YES (tree_hash 548f5b3b… -> 40263983…, 105 files, frozen once at a2af56e4)
- **CACHE_CHANGE:** YES (CACHE_VERSION 105 -> 106; fingerprint b1714b56… unchanged)
- **CORRECTED_BY:** W15_SOURCE_CONSTRAINT_AND_ASSUMPTION_CLOSURE — w15 traced every Track B failure of this run to a root cause (RC1 coordinates classed as model realisation, RC2 `claimed` relations, RC3 stale demo contracts, RC4/RC5 invalid counterexample witnesses) and shipped the gate; decision W15-D1 settles W14-D1 (a refused program is not in the enforced formation set). This run's files stay byte-identical.
- **CORRECTS:** W12_PEDAGOGICAL_TIMELINE_AND_SOURCE_GROUNDING_CLOSURE (answers its human review W12-H1…H4, as preregistered in w13)
- **SUPERSEDES:** W12_PEDAGOGICAL_TIMELINE_AND_SOURCE_GROUNDING_CLOSURE for the human verdict only (w12, w13, the occlusion wave and the frozen registry remain byte-identical); nothing superseded inside this run
- **SUPERSEDED_FOR_HUMAN_VERDICT:** W15_SOURCE_CONSTRAINT_AND_ASSUMPTION_CLOSURE — w15 changes what the cross-section shows (the closed fill) and measures a new candidate; a reviewer judges the w15 images.
- **THESIS_USE:** AUTHORITATIVE_AUTOMATION_FOR_CANDIDATE_40263983 — not visual acceptance (no human review yet). It was the latest product measurement until w15 (candidate b3b7eb79, measurement c57ebd1b); it stays valid for candidate 40263983. Formation by shape class for compiler and LLM programs (six families and served gold COMPLETED; the refused gold negative n2 AMBIGUOUS_TOPOLOGY); assumption gate NOT shipped — the census is a corpus result inside the certificate scope (C0 ∪ C1 over PHEP_DO_C1), never a soundness proof; the frozen hidden-line expectations do not transfer to the four scenes S4 changed.
- **AUTHORITATIVE_FILES:** `RUN.json` · `MANIFEST.json` · `HANDOFF.md` · `REPORT.md` · `results/BROWSER_EVIDENCE.json` · `results/OCCLUSION_MEASUREMENT.json` · `results/PLAYBACK_EVIDENCE.json` · `results/HIDDEN_EDGE_CROPS.json` · `images/<family>/FILMSTRIP.png` · `images/<family>/SHEET.png` · `diagnostics/MEASUREMENT_ATTEMPTS.json` · `diagnostics/S4_INVENTORY_AT_380db58c.json` · `diagnostics/OCCLUSION_TRANSFER_DIAGNOSTIC.json` · `diagnostics/ASSUMPTION_CENSUS.json` · `diagnostics/ASSUMPTION_MECHANISM_DECISION.json` · `diagnostics/SOURCE_GROUNDING_PHRASING_PROBE_W14.json` · `diagnostics/PROOF_CACHE_ROW_W14.json` · `diagnostics/TRUST_POLICY_CALLERS.json` · `diagnostics/WORKTREE_CLEANUP.json` · `inputs/W14_SCOPE_DECISIONS.json` · `inputs/CANDIDATE_DIVERGENCE_CORRECTION.json`
- **RUN_ID_POLICY:** SHORT_RUN_ID (`wNN-short-slug`, `docs/evaluation/RUN_NAMING.md`)

## WAVE_ID = W15_SOURCE_CONSTRAINT_AND_ASSUMPTION_CLOSURE
- **DATE:** 2026-10-02 … 2026-10-03
- **REPORT:** docs/evaluation/geometry/runs/w15-assumption-closure/REPORT.md
- **ARTIFACT_DIRECTORY:** docs/evaluation/geometry/runs/w15-assumption-closure/
- **START_BASE:** 4f6a0ab6
- **CODE_COMMIT:** 5dd8e7f5 (solid_faces) · cf57332b (reader + certificate) · 6fa6e582 (fully-read counterexample) · 2305f072 (phrasings, scope) · a1b17fef (symbol-key binding) · 45d014b0 (route wiring, U3) · 33b11a79 (U5) · 8239a2a4 (section fill) · 0579d559 (cache) · d41176f2 (review simplifications) · 909a3a2d (section fill without depth test) · 41a26f11 (final-review soundness fix; last product commit)
- **MEASUREMENT_COMMIT:** c57ebd1b4b34abe14947a97d8169dfead99ab622
- **EVIDENCE_COMMIT_ROLE:** 23cc880a (supersedes 751169dd, measured at e5b88647 on the intermediate candidate aaa5b5bd)
- **CLASSIFICATION:** READY_FOR_HUMAN_VISUAL_REVIEW
- **PRODUCT_CHANGE:** YES
- **MODEL_REQUEST_COUNT:** 0
- **CANDIDATE_CHANGE:** YES (tree_hash 40263983… -> b3b7eb79…, 107 files; frozen three times — d41176f2 and 909a3a2d gave the intermediate aaa5b5bd…, 41a26f11 gave b3b7eb79)
- **CACHE_CHANGE:** YES (CACHE_VERSION 106 -> 107 in 0579d559, real-row proof; fingerprint b1714b56… unchanged)
- **CORRECTED_BY:** W16_PREMERGE_SOUNDNESS_AND_VISUAL_EVIDENCE_CLOSURE — w16 reproduced two soundness gaps of this run's certificate at its RED commit: a plane-equation literal accepted for any proportional text equation, so five wrong-entity programs were served; a relation the text asks to prove read as a premise, so seven programs were served. W16 closed both. It also found that this run's fill was drawn over the solid edges, and that its sheets printed blank refusal cells (the builder read `negative[viewport]`). This run's files stay byte-identical.
- **CORRECTS:** W14_GENERIC_FORMATION_AND_ASSUMPTION_FOUNDATION (Track B root causes RC1–RC5 and the shipped gate; W15-D1 settles W14-D1)
- **SUPERSEDES:** W14_GENERIC_FORMATION_AND_ASSUMPTION_FOUNDATION for the human verdict only; inside this run, the evidence of 751169dd (M2) is superseded by 23cc880a (M3) after the final-review fix, and the failed first browser attempt is kept apart in `diagnostics/browser-attempt1-c1638891/`
- **SUPERSEDED_FOR_HUMAN_VERDICT:** W16_PREMERGE_SOUNDNESS_AND_VISUAL_EVIDENCE_CLOSURE — w16 changes how the cross-section fill sits against the edges, completes the refusal panels and measures a new candidate; a reviewer judges the w16 images.
- **THESIS_USE:** AUTHORITATIVE_AUTOMATION_FOR_CANDIDATE_b3b7eb79 — not visual acceptance (human review NOT_APPROVED). It was the latest product measurement until w16 (candidate 9bb0aaa7, measurement 7f3658b0); it stays valid for candidate b3b7eb79, with the two certificate gaps w16 closed. The assumption certificate (C0 ∪ C1 over volume/area/distance, closed vocabulary) is a corpus result inside the registered scope, never a general soundness proof; enforcement covers polyhedral texts only (U3).
- **AUTHORITATIVE_FILES:** `RUN.json` · `MANIFEST.json` · `HANDOFF.md` · `REPORT.md` · `results/BROWSER_EVIDENCE.json` · `results/OCCLUSION_MEASUREMENT.json` · `results/PLAYBACK_EVIDENCE.json` · `results/HIDDEN_EDGE_CROPS.json` · `images/<family>/FILMSTRIP.png` · `images/<family>/SHEET.png` · `diagnostics/MEASUREMENT_ATTEMPTS.json` · `diagnostics/ASSUMPTION_CENSUS_W15_R3.json` · `diagnostics/ASSUMPTION_MECHANISM_DECISION_W15_R3.json` · `diagnostics/TRACK_B_ROOT_CAUSE_TABLE.json` · `diagnostics/GOLD_ROW_VERIFICATION.json` · `diagnostics/PROOF_CACHE_ROW_W15.json` · `diagnostics/logs/FAULT_INJECTION_ASSUMPTION_GATE_FINAL.log` · `diagnostics/PONYTAIL_REVIEW.json` · `diagnostics/WORKTREE_CLEANUP.json` · `diagnostics/TEMP_FILE_INVENTORY.json` · `inputs/W15_SCOPE_DECISIONS.json` · `inputs/CANDIDATE_DIVERGENCE_CORRECTION.json`
- **RUN_ID_POLICY:** SHORT_RUN_ID (`wNN-short-slug`, `docs/evaluation/RUN_NAMING.md`)

## WAVE_ID = W16_PREMERGE_SOUNDNESS_AND_VISUAL_EVIDENCE_CLOSURE
- **DATE:** 2026-10-03
- **REPORT:** docs/evaluation/geometry/runs/w16-premerge-closure/REPORT.md
- **ARTIFACT_DIRECTORY:** docs/evaluation/geometry/runs/w16-premerge-closure/
- **START_BASE:** 8a339d17
- **CODE_COMMIT:** 24161657 (plane binding) · 93d4ec69 (goal clauses) · 29da8e5a (section fill under the edges, frontend/src) · 2ec02b3a (cache) · 6b120036 (primed plane names; last product commit)
- **MEASUREMENT_COMMIT:** 7f3658b00f48dae854e5ab2527ca0ff3f701f828
- **EVIDENCE_COMMIT_ROLE:** 705970dd (browser, occlusion, playback, sheets, T3, gates); the failed first browser attempt at 55cde06e is kept apart in `diagnostics/browser-attempt1-55cde06e/`
- **CLASSIFICATION:** READY_FOR_HUMAN_VISUAL_REVIEW
- **PRODUCT_CHANGE:** YES
- **MODEL_REQUEST_COUNT:** 0
- **CANDIDATE_CHANGE:** YES (tree_hash b3b7eb79… -> 9bb0aaa7…, 107 files; frozen twice — 2ec02b3a gave the intermediate 8d14469b…, 6b120036 gave 9bb0aaa7)
- **CACHE_CHANGE:** YES (CACHE_VERSION 107 -> 108 in 2ec02b3a, real-row proof; fingerprint b1714b56… unchanged)
- **CORRECTED_BY:** W17_OPERATION_BINDING_AND_ON_SCENE_ANNOTATIONS — w17 closed this run's declared limit A′ (a construct_section on a correctly pinned plane other than the one the text cuts was certified and served, area 9 where the text gives 16) and the goal-clause datum that grounding still read outside the polyhedral scope; it also traced this run's cube "cạnh 4" refusal image to a fixture-generator defect (the text stayed valid while the contract carried AB = 0). This run's files stay byte-identical.
- **CORRECTS:** W15_SOURCE_CONSTRAINT_AND_ASSUMPTION_CLOSURE (plane-equation entity binding, goal clauses as premises, fill drawn over the edges, blank refusal cells)
- **SUPERSEDES:** W15_SOURCE_CONSTRAINT_AND_ASSUMPTION_CLOSURE for the human verdict only; inside this run, census round 1 and the first backend fault-injection run (before the primed-name fix) are superseded by round 2 and the final run
- **SUPERSEDED_FOR_HUMAN_VERDICT:** W17_OPERATION_BINDING_AND_ON_SCENE_ANNOTATIONS — w17 adds on-figure labels, the Số đo/Kết quả chips, cause-specific refusal panels and named group steps, and measures a new candidate; a reviewer judges the w17 images.
- **THESIS_USE:** AUTHORITATIVE_AUTOMATION_FOR_CANDIDATE_9bb0aaa7 — not visual acceptance (human review NOT_APPROVED). It was the latest product measurement until w17 (candidate d63d6fd4, measurement 99925723); it stays valid for candidate 9bb0aaa7, with limit A′ that w17 closed. The certificate scope of w15 is unchanged; inside it, "same entity" now holds for plane equations, and goal clauses are never premises. Declared limit A′: a construction that uses an entity other than the one the text names is not checked. The census is a corpus result inside the registered scope, never a general soundness proof.
- **AUTHORITATIVE_FILES:** `RUN.json` · `MANIFEST.json` · `HANDOFF.md` · `REPORT.md` · `results/BROWSER_EVIDENCE.json` · `results/OCCLUSION_MEASUREMENT.json` · `results/PLAYBACK_EVIDENCE.json` · `results/HIDDEN_EDGE_CROPS.json` · `images/<family>/SHEET.png` · `images/<family>/FILMSTRIP.png` · `diagnostics/MEASUREMENT_ATTEMPTS.json` · `diagnostics/PROBE_W16_PHASE1_6d01511.json` · `diagnostics/ASSUMPTION_CENSUS_W16_R2.json` · `diagnostics/ASSUMPTION_MECHANISM_DECISION_W16_R2.json` · `diagnostics/PROOF_CACHE_ROW_W16.json` · `diagnostics/logs/FAULT_INJECTION_W16_FINAL.log` · `diagnostics/logs/FAULT_INJECTION_W16_FRONTEND.log` · `diagnostics/PONYTAIL_REVIEW.json` · `diagnostics/WORKTREE_CLEANUP.json` · `diagnostics/TEMP_FILE_INVENTORY.json` · `inputs/CANDIDATE_DIVERGENCE_CORRECTION.json`
- **RUN_ID_POLICY:** SHORT_RUN_ID (`wNN-short-slug`, `docs/evaluation/RUN_NAMING.md`)

## WAVE_ID = W17_OPERATION_BINDING_AND_ON_SCENE_ANNOTATIONS
- **DATE:** 2026-10-03 / 2026-10-04
- **REPORT:** docs/evaluation/geometry/runs/w17-operation-annotations/REPORT.md
- **ARTIFACT_DIRECTORY:** docs/evaluation/geometry/runs/w17-operation-annotations/
- **START_BASE:** dd6e86b0
- **CODE_COMMIT:** 2678b363 (operation binding) · 0b71502b (goal-only givens, refusal causes) · ce9a4c1f (group-step label) · 8e002028 (annotation binding) · fa5f8382 (labels and chips, frontend/src) · 2c7d4134, 240ecba5, dbb38b95 (Task 7, frontend/src) · fadfd10e (cache) · add4afb0 (ponytail) · d3817d5f (final-review fix; last product commit)
- **MEASUREMENT_COMMIT:** 99925723e6179e9f67852a2aa393db163dd07c4f
- **EVIDENCE_COMMIT_ROLE:** 781c14e5 (browser, occlusion, playback, sheets, T3, gates, frontend fault injections); kept apart: the complete measurement at c5592c1a on the intermediate candidate (`diagnostics/evidence-intermediate-c5592c1a/`, images at f07b0d24) and the failed attempt 1 at 83f101e4 (`diagnostics/browser-final-attempt1-83f101e4/`)
- **CLASSIFICATION:** READY_FOR_HUMAN_VISUAL_REVIEW
- **PRODUCT_CHANGE:** YES
- **MODEL_REQUEST_COUNT:** 0
- **CANDIDATE_CHANGE:** YES (tree_hash 9bb0aaa7… -> d63d6fd4…, 109 files; frozen twice — add4afb0 gave the intermediate d4a24eba…, d3817d5f gave d63d6fd4)
- **CACHE_CHANGE:** YES (CACHE_VERSION 108 -> 109 in fadfd10e, real-row proof; fingerprint b1714b56… unchanged)
- **CORRECTED_BY:** W18_CONSTRUCTION_BINDING_AND_FOCUSED_ANNOTATIONS — w18 checks point constructions (midpoints, projections) against the text relation by identity, closing part of this run's declared limit "constructions other than section cuts are not checked": before w18 a projection onto the wrong line or plane, a swapped "lần lượt" list, a renamed target and a same-coordinate identity swap were served. This run's files stay byte-identical.
- **CORRECTS:** W16_PREMERGE_SOUNDNESS_AND_VISUAL_EVIDENCE_CLOSURE (declared limit A′, goal clauses read as data by grounding outside the polyhedral scope, the cube "cạnh 4" refusal image)
- **SUPERSEDES:** W16_PREMERGE_SOUNDNESS_AND_VISUAL_EVIDENCE_CLOSURE for the human verdict only; inside this run, the measurement at c5592c1a on the intermediate candidate is superseded by the one at 99925723, census round 1 by round 2, and the earlier fault-injection runs by run 3
- **SUPERSEDED_FOR_HUMAN_VERDICT:** W18_CONSTRUCTION_BINDING_AND_FOCUSED_ANNOTATIONS — w18 replaces the two chips with "Hiện tất cả" and a compact default, makes the inspector the one explanation place, draws distance witnesses, adds the W18 refusal panels, and measures a new candidate; a reviewer judges the w18 images.
- **THESIS_USE:** AUTHORITATIVE_AUTOMATION_FOR_CANDIDATE_d63d6fd4 — not visual acceptance (human review NOT_APPROVED). Inside the registered scope, a served section is cut by the plane and solid the text names, a value stated only in a goal clause is never a datum, and every refusal names its cause; the numbers on the figure are bound by the backend. The census is a corpus result inside the registered scope, never a general soundness proof; constructions other than section cuts are not checked against the text. It was the latest product measurement until w18 (candidate d3b4cab9).
- **AUTHORITATIVE_FILES:** `RUN.json` · `MANIFEST.json` · `HANDOFF.md` · `REPORT.md` · `results/BROWSER_EVIDENCE.json` · `results/OCCLUSION_MEASUREMENT.json` · `results/PLAYBACK_EVIDENCE.json` · `results/HIDDEN_EDGE_CROPS.json` · `images/<family>/SHEET.png` · `images/<family>/FILMSTRIP.png` · `diagnostics/MEASUREMENT_ATTEMPTS.json` · `diagnostics/OPERATION_BINDING_REPRODUCTION_bce0b7bb.json` · `diagnostics/NEGATIVE_FIXTURE_RECONCILIATION_0b71502b.json` · `diagnostics/ASSUMPTION_CENSUS_W17_R2.json` · `diagnostics/ASSUMPTION_MECHANISM_DECISION_W17_R2.json` · `diagnostics/PROOF_CACHE_ROW_W17.json` · `diagnostics/logs/FAULT_INJECTION_W17_R3.log` · `diagnostics/logs/FAULT_INJECTION_W17_FRONTEND_R3.log` · `diagnostics/PONYTAIL_REVIEW_W17.json` · `diagnostics/WORKTREE_CLEANUP.json` · `diagnostics/TEMP_FILE_INVENTORY.json` · `inputs/CANDIDATE_DIVERGENCE_CORRECTION.json`
- **RUN_ID_POLICY:** SHORT_RUN_ID (`wNN-short-slug`, `docs/evaluation/RUN_NAMING.md`)

## WAVE_ID = W18_CONSTRUCTION_BINDING_AND_FOCUSED_ANNOTATIONS
- **DATE:** 2026-10-04
- **REPORT:** docs/evaluation/geometry/runs/w18-binding-focus/REPORT.md
- **ARTIFACT_DIRECTORY:** docs/evaluation/geometry/runs/w18-binding-focus/
- **START_BASE:** 0ec2bbbb
- **CODE_COMMIT:** 84ce7b70 (construction binding) · f2a040f9 (label roles, same_as, witness, S(T)) · b6868e19 (focused labels, one explanation place, witness layer; frontend/src) · 1e8c5658 (cache) · 7a06ee47 (ponytail; last product commit)
- **MEASUREMENT_COMMIT:** 0ca3accf7e921797e75aebcbc19e3a05b2557859
- **EVIDENCE_COMMIT_ROLE:** 4a9db1ff (browser, occlusion, playback, sheets, T3, gates, frontend fault injections run 2); kept apart: acceptance attempt 1 at 8caa8307 (`diagnostics/evidence-attempt1-8caa8307/`), superseded by the harness fix 1d8dfc6f
- **CLASSIFICATION:** READY_FOR_HUMAN_VISUAL_REVIEW
- **PRODUCT_CHANGE:** YES
- **MODEL_REQUEST_COUNT:** 0
- **CANDIDATE_CHANGE:** YES (tree_hash d63d6fd4… -> d3b4cab9…, 110 files; frozen once at 7a06ee47)
- **CACHE_CHANGE:** YES (CACHE_VERSION 109 -> 110 in 1e8c5658, real-row proof; lock 5cfb53a1; fingerprint b1714b56… unchanged)
- **CORRECTED_BY:** W20_REPOSITORY_CLEANUP_AND_PREMERGE_CORRECTNESS_CLOSURE — w20 checks a text-relation target defined by coordinates (directly or through an alias chain) and refuses it in every scope, closing this run's deferred limit `ISSUE-ARCH-CONSTRUCTION-BINDING-LITERAL-TARGET` (amendment §17); the w18 artifacts stay as they are
- **CORRECTS:** W17_OPERATION_BINDING_AND_ON_SCENE_ANNOTATIONS (point constructions — midpoints, projections — not checked against the text)
- **SUPERSEDES:** W17_OPERATION_BINDING_AND_ON_SCENE_ANNOTATIONS for the human verdict only; inside this run, acceptance attempt 1 (8caa8307) is superseded by attempt 2 (0ca3accf), the backend fault-injection runs 1–2 by run 3, and the frontend run 1 by run 2
- **THESIS_USE:** AUTHORITATIVE_AUTOMATION_FOR_CANDIDATE_d3b4cab9 — not visual acceptance (human review NOT_APPROVED). Inside the registered vocabulary (§16), a point the text defines as a midpoint or projection is built on the entities the text names, checked by identity; a mismatch is refused in every scope and named to the learner; numbers on the figure carry backend roles and one explanation place. The census is a corpus result, never a general proof; centres, intersections and unread phrasings are not checked.
- **AUTHORITATIVE_FILES:** `RUN.json` · `MANIFEST.json` · `HANDOFF.md` · `REPORT.md` · `results/BROWSER_EVIDENCE.json` · `results/OCCLUSION_MEASUREMENT.json` · `results/PLAYBACK_EVIDENCE.json` · `results/HIDDEN_EDGE_CROPS.json` · `images/<family>/SHEET.png` · `images/<family>/FILMSTRIP.png` · `diagnostics/MEASUREMENT_ATTEMPTS.json` · `diagnostics/CONSTRUCTION_BINDING_REPRODUCTION_bb9f7004.json` · `diagnostics/CONSTRUCTION_BINDING_REPRODUCTION_84ce7b70.json` · `diagnostics/CONSTRUCTION_BINDING_CENSUS_W18.json` · `diagnostics/CONSTRUCTION_BINDING_DECISION_W18.json` · `diagnostics/PROOF_CACHE_ROW_W18.json` · `diagnostics/logs/FAULT_INJECTION_W18_R3.log` · `diagnostics/logs/FAULT_INJECTION_W18_FRONTEND_R2.log` · `diagnostics/PONYTAIL_REVIEW_W18.json` · `diagnostics/WORKTREE_CLEANUP.json` · `diagnostics/TEMP_FILE_INVENTORY.json` · `inputs/CANDIDATE_DIVERGENCE_CORRECTION.json`
- **RUN_ID_POLICY:** SHORT_RUN_ID (`wNN-short-slug`, `docs/evaluation/RUN_NAMING.md`)

## WAVE_ID = W19_DOCS_REORGANIZATION_AND_RESEARCH_EVIDENCE_CURATION
- **DATE:** 2026-10-04
- **REPORT:** docs/evaluation/geometry/runs/w19-docs-organization/REPORT.md
- **ARTIFACT_DIRECTORY:** docs/evaluation/geometry/runs/w19-docs-organization/
- **START_BASE:** 6d0e6321
- **CODE_COMMIT:** NONE for the product. Docs tooling only: `backend/scripts/audit_docs_information_architecture.py` (`audit_docs_layout`, `PROJECT_DOCS`, `NAVIGATION_DOCS`, allowed next actions) and `backend/tests/geometry/test_docs_information_architecture.py` (four tests), one doc path in `backend/tests/geometry/test_curriculum_coverage.py`
- **MEASUREMENT_COMMIT:** NONE (no product measurement; verification of the final tree in a detached clean worktree, see `HANDOFF.md`)
- **EVIDENCE_COMMIT_ROLE:** a5c2e6f2 (structure + migration, inventory, migration map) · a44631a9 (claim map, hubs, closed docs root, catalog) · the documentation commit (state, report, handoff, verification)
- **CLASSIFICATION:** DOCS_REORGANIZED_AND_VERIFIED
- **PRODUCT_CHANGE:** NO
- **MODEL_REQUEST_COUNT:** 0
- **CANDIDATE_CHANGE:** NO (d3b4cab96c69a09f…, `--verify` exit 0)
- **CACHE_CHANGE:** NO (110, `lock_cache_identity.py --verify` exit 0)
- **CORRECTED_BY:** NONE
- **CORRECTS:** NONE (no report or artifact is corrected)
- **SUPERSEDES:** as claim authority only — `THESIS_READINESS.md`, `thesis/CLAIM_EVIDENCE_MATRIX.md`, `research/CLAIM_TO_EVIDENCE_MAP.md` (archived byte-identical in `docs/legacy/research/`) by `docs/research/CLAIM_EVIDENCE_MAP.md`
- **THESIS_USE:** NAVIGATION_AND_CLAIM_AUTHORITY — no new measurement; the claim map quotes existing evidence only and lists 0 rows at HUMAN_REVIEWED
- **AUTHORITATIVE_FILES:** `README.md` · `REPORT.md` · `HANDOFF.md` · `RUN.json` · `MANIFEST.json` · `inventory/INVENTORY.json` · `inventory/MIGRATION_MAP.json` · `verification/FROZEN_IDENTITY.json` · `verification/LINKS_FINAL.json` · `verification/OLD_PATH_CONSUMERS_FINAL.json` · `verification/logs/`
- **RUN_ID_POLICY:** SHORT_RUN_ID (`wNN-short-slug`, `docs/evaluation/RUN_NAMING.md`)

## WAVE_ID = W20_REPOSITORY_CLEANUP_AND_PREMERGE_CORRECTNESS_CLOSURE
- **DATE:** 2026-10-04 → 2026-10-05
- **REPORT:** docs/evaluation/geometry/runs/w20-cleanup-premerge/REPORT.md
- **ARTIFACT_DIRECTORY:** docs/evaluation/geometry/runs/w20-cleanup-premerge/
- **START_BASE:** 2cb4ed8c
- **CODE_COMMIT:** 65c90bde (construction binding §17) · bedb1040 (CACHE_VERSION 110 -> 111) · a4f771b3 (comments only) · 4e647861 + 654beda3 (`run_reconciliation(out_dir)` and its tests)
- **MEASUREMENT_COMMIT:** 5fbb397b7d485de183526451ae9003631c395d94 (authoritative verification in a clean detached worktree); probe, census and cache proof at 65c90bde
- **EVIDENCE_COMMIT_ROLE:** f0edcd11 (labels + before probe, before any fix) · 8b6a1a3a (after probe, census, fault injections r1–r2) · 31716373 (cleanup inventory + deletion log) · the documentation commit (T3, gates, final probe, fault injections r3, report, handoff, manifest)
- **CLASSIFICATION:** READY_FOR_HUMAN_VISUAL_REVIEW
- **PRODUCT_CHANGE:** YES
- **MODEL_REQUEST_COUNT:** 0
- **CANDIDATE_CHANGE:** YES (tree_hash d3b4cab9… -> 2a15102b… (intermediate, bedb1040) -> 27c31de6…, 110 files; frozen twice, declared in `inputs/CANDIDATE_DIVERGENCE_CORRECTION.json`)
- **CACHE_CHANGE:** YES (CACHE_VERSION 110 -> 111 in bedb1040, real-row proof; lock ac241a8d; fingerprint b1714b56… unchanged)
- **CORRECTED_BY:** COMPLETE_DOCS_CLEANUP_AND_CUBOID_BRANCH_ACCEPTANCE (scope note only: W20 was a correctness closure plus a bounded cleanup; the full docs review is the run cuboid-final-review; W20 measurements and conclusions unchanged)
- **CORRECTS:** W18_CONSTRUCTION_BINDING_AND_FOCUSED_ANNOTATIONS (deferred limit: a text-relation target defined by coordinates was neither checked nor recorded by `construction_binding`)
- **SUPERSEDES:** inside this run only — fault-injection logs r1 and r2 by r3 (clean worktree), probe `before` (23 rows) by `before-r2` (27 rows, labels amended before any fix)
- **THESIS_USE:** AUTHORITATIVE_AUTOMATION_FOR_CANDIDATE_27c31de6 — not visual acceptance (human review NOT_APPROVED). Inside the §16.1 vocabulary, a text-relation target the program defines by coordinates is refused in every scope (claim C6 of `docs/research/CLAIM_EVIDENCE_MAP.md`)
- **AUTHORITATIVE_FILES:** `RUN.json` · `MANIFEST.json` · `HANDOFF.md` · `REPORT.md` · `diagnostics/literal_target_corpus/LABELS.json` · `results/LITERAL_TARGET_PROBE_before-r2_2cb4ed8c.json` · `results/LITERAL_TARGET_PROBE_after_65c90bde.json` · `results/LITERAL_TARGET_PROBE_final_5fbb397b.json` · `diagnostics/CONSTRUCTION_BINDING_DECISION_W20.json` · `diagnostics/PROOF_CACHE_ROW_W20.json` · `inventory/CLEANUP_INVENTORY.json` · `inventory/DELETION_LOG.json` · `results/logs/T3_FULL_GATE_5fbb397b.log` · `results/logs/GATES_5fbb397b.log` · `results/logs/FAULT_INJECTION_W20_r3.log`
- **RUN_ID_POLICY:** SHORT_RUN_ID (`wNN-short-slug`, `docs/evaluation/RUN_NAMING.md`)

## WAVE_ID = COMPLETE_DOCS_CLEANUP_AND_CUBOID_BRANCH_ACCEPTANCE
- **RUN_ID:** cuboid-final-review (closing run of the work cuboid-visual-semantic-closure; no wave number)
- **DATE:** 2026-10-05
- **REPORT:** docs/evaluation/geometry/runs/cuboid-final-review/REPORT.md
- **ARTIFACT_DIRECTORY:** docs/evaluation/geometry/runs/cuboid-final-review/
- **START_BASE:** 4048ff83
- **CODE_COMMIT:** 284a9bfa (refusal card of §17: message from `reason_subjects`, label from `reason_code`) · fac2769e (tooling: focused browser check)
- **MEASUREMENT_COMMIT:** a1c53cdbf9cd35667f0e1d918584e880a67daab3 (authoritative verification in a clean detached worktree); cache proof at 284a9bfa against 4048ff83; inventories at 4048ff83 (before) and a1c53cdb (after)
- **EVIDENCE_COMMIT_ROLE:** 42dd1af5 (docs inventory, verbatim history split, cleanup log) · 284a9bfa (red and green logs) · 6ec40806 (cache proof) · a1c53cdb (refreeze, pre-freeze log) · the documentation commit (T3, gates, browser check and images, inventories, report, handoff) · the final docs-gate log commit
- **CLASSIFICATION:** READY_FOR_HUMAN_VISUAL_REVIEW
- **PRODUCT_CHANGE:** YES (learner-facing only)
- **MODEL_REQUEST_COUNT:** 0
- **CANDIDATE_CHANGE:** YES (tree_hash 27c31de6… -> b2d4187a…, 110 files; frozen once at 284a9bfa, declared in `inputs/CANDIDATE_DIVERGENCE_CORRECTION.json`)
- **CACHE_CHANGE:** NO (111; `diagnostics/cache_proof/CACHE_DECISION_CFR.json`: served envelopes byte-identical, refusals never cached; lock `--verify` exit 0)
- **CORRECTED_BY:** CUBOID_INVARIANT_RECONCILIATION_AND_MERGE_HANDOFF (count only: the rows of ARCHITECTURE_MAP §5 with dead pointers were 24, not 22 — #9 and #12 inherit through "như trên"; this run's artifacts unchanged)
- **CORRECTS:** W20_REPOSITORY_CLEANUP_AND_PREMERGE_CORRECTNESS_CLOSURE (scope note only: W20's cleanup was bounded; the full docs review is this run)
- **SUPERSEDES:** inside this run only — browser check attempt 1 (stopped by the dist freshness guard) by attempt 2; the docs inventory committed in 42dd1af5 by the inventories measured at 4048ff83 and a1c53cdb
- **THESIS_USE:** AUTHORITATIVE_AUTOMATION_FOR_CANDIDATE_b2d4187a — not visual acceptance (human review NOT_APPROVED). The §17 refusal states the verification limit in learner terms; the docs keep one current authority per topic, with the informatics-era history kept verbatim in `docs/legacy/`
- **AUTHORITATIVE_FILES:** `RUN.json` · `MANIFEST.json` · `HANDOFF.md` · `REPORT.md` · `inventory/DOCS_INVENTORY.json` · `inventory/DOCS_INVENTORY_BEFORE_4048ff83.json` · `inventory/HISTORY_SPLIT.json` · `inventory/CLEANUP_LOG.json` · `diagnostics/cache_proof/CACHE_DECISION_CFR.json` · `results/BROWSER_REFUSAL_CFR.json` · `results/logs/T3_FULL_GATE_a1c53cdb.log` · `results/logs/GATES_a1c53cdb.log` · `images/`
- **RUN_ID_POLICY:** CLOSING_RUN_OF_A_WORK (short id set by the brief, an abbreviation of the task slug; `docs/evaluation/RUN_NAMING.md` — waves of new works use `<task-slug>-wNN`)

## WAVE_ID = CUBOID_INVARIANT_RECONCILIATION_AND_MERGE_HANDOFF
- **RUN_ID:** cuboid-acceptance (acceptance package of the work cuboid-visual-semantic-closure; no wave number)
- **DATE:** 2026-10-05
- **REPORT:** docs/evaluation/geometry/runs/cuboid-acceptance/REPORT.md
- **ARTIFACT_DIRECTORY:** docs/evaluation/geometry/runs/cuboid-acceptance/
- **START_BASE:** 903e874c
- **CODE_COMMIT:** NONE (documentation only; product bytes equal to candidate b2d4187a, product commit 284a9bfa)
- **MEASUREMENT_COMMIT:** the documentation commit of this run (invariant checks and docs gates in a clean detached worktree); product evidence reused, not re-measured: a1c53cdb (cuboid-final-review) and 0ca3accf (w18)
- **EVIDENCE_COMMIT_ROLE:** documentation commit (reconciliation, check script, living docs) · final log commit (`results/logs/INVARIANT_CHECKS_FINAL.log`, `results/logs/DOCS_GATES_FINAL.log`)
- **CLASSIFICATION:** READY_FOR_HUMAN_VISUAL_REVIEW
- **PRODUCT_CHANGE:** NO
- **MODEL_REQUEST_COUNT:** 0
- **CANDIDATE_CHANGE:** NO (b2d4187a…, `--verify` in the clean worktree)
- **CACHE_CHANGE:** NO (111; no product byte changed)
- **CORRECTED_BY:** NONE
- **CORRECTS:** COMPLETE_DOCS_CLEANUP_AND_CUBOID_BRANCH_ACCEPTANCE (count only: 24 invariant rows with dead pointers, not 22)
- **SUPERSEDES:** NONE
- **THESIS_USE:** AUTHORITATIVE_RECONCILIATION_OF_ARCHITECTURE_MAP_§5 — 24 rows: 9 CURRENT_ENFORCED, 1 CURRENT_UNVERIFIED (#14, ISSUE-OPS-LIVE-OPT-IN-NOT-UNIFORM), 14 HISTORICAL_NOT_APPLICABLE, 0 VIOLATED; not visual acceptance (human review NOT_APPROVED)
- **AUTHORITATIVE_FILES:** `RUN.json` · `HANDOFF.md` · `REPORT.md` · `results/INVARIANT_RECONCILIATION.json` · `diagnostics/invariant_checks_cacc.sh` · `diagnostics/cacc_gates.sh` · `results/logs/INVARIANT_CHECKS_FINAL.log` · `results/logs/DOCS_GATES_FINAL.log`
- **RUN_ID_POLICY:** CLOSING_RUN_OF_A_WORK (short id set by the brief; `docs/evaluation/RUN_NAMING.md`)

## WAVE_ID = CUBOID_ACCEPTANCE_AND_DIRECT_MAIN_INTEGRATION
- **RUN_ID:** cuboid-merge (review package and integration of the work cuboid-visual-semantic-closure; no wave number)
- **DATE:** 2026-10-05
- **REPORT:** docs/evaluation/geometry/runs/cuboid-merge/REVIEW.md
- **ARTIFACT_DIRECTORY:** docs/evaluation/geometry/runs/cuboid-merge/
- **START_BASE:** 37b23f04
- **CODE_COMMIT:** NONE (documentation only; product commit 284a9bfa, candidate b2d4187a unchanged)
- **MEASUREMENT_COMMIT:** fixture transfer at 0ca3accf (w18 measurement) and 37b23f04, clean detached worktrees, offline generator; gates at the documentation commit of this run
- **EVIDENCE_COMMIT_ROLE:** documentation commit (REVIEW, HANDOFF, RUN.json, FIXTURE_TRANSFER.json, TRANSFER.log, scripts, living docs) · final log commit (`results/logs/GATES_FINAL.log`)
- **CLASSIFICATION:** MERGED_AND_PUSHED (user approval A–F in `APPROVAL.md`; main fast-forwarded to c282a5f3 and pushed; integrated-tree gates `results/logs/INTEGRATED_MAIN_GATES.log`)
- **PRODUCT_CHANGE:** NO
- **MODEL_REQUEST_COUNT:** 0
- **CANDIDATE_CHANGE:** NO
- **CACHE_CHANGE:** NO
- **CORRECTED_BY:** NONE
- **CORRECTS:** NONE (extends the w18 visual evidence to candidate b2d4187a; w18 artifacts unchanged)
- **SUPERSEDES:** NONE
- **THESIS_USE:** TRANSFER_OF_W18_VISUAL_EVIDENCE_TO_CANDIDATE_b2d4187a — the regenerated w18 fixtures are byte-exact (manifest 10dbe2de…), the 32 current fixtures differ only in product_commit_sha/product_tree_sha, frontend changes are confined to the refusal card; not visual acceptance (human review NOT_APPROVED)
- **AUTHORITATIVE_FILES:** `REVIEW.md` · `HANDOFF.md` · `RUN.json` · `results/FIXTURE_TRANSFER.json` · `results/logs/TRANSFER.log` · `diagnostics/fixture_transfer_cmerge.py` · `diagnostics/cmerge_gates.sh` · `results/logs/GATES_FINAL.log`
- **RUN_ID_POLICY:** CLOSING_RUN_OF_A_WORK (short id set by the brief; `docs/evaluation/RUN_NAMING.md`)

## WAVE_ID = REGULAR_SQUARE_PYRAMID_AND_PEDAGOGICAL_UI
- **RUN_ID:** regular-square-pyramid-w01 (task regular-square-pyramid, wave W1; `docs/evaluation/RUN_NAMING.md`)
- **DATE:** 2026-10-05
- **REPORT:** docs/evaluation/geometry/runs/regular-square-pyramid-w01/REPORT.md
- **ARTIFACT_DIRECTORY:** docs/evaluation/geometry/runs/regular-square-pyramid-w01/
- **START_BASE:** 38d41588
- **CODE_COMMIT:** 3bdada32 · ae9c72a5 · b2d224f6 · 98e2b8f7 · 9d66c603 · de5b2331 · ad7172ab (final self-review fix)
- **MEASUREMENT_COMMIT:** ed37f9fa (clean detached worktree with a space in its path; browser suite attempt 3, occlusion, playback, builder); transferred to candidate 5234c37e at b5cf4503 (37/37 envelopes byte-identical, frontend/src unchanged); T3 and identity gates at the final documentation commit
- **EVIDENCE_COMMIT_ROLE:** 025bbff4 (evidence) · state commit (`diagnostics/logs/T3_FULL_GATE_*.log`, `GATES_*.log`, `MEASUREMENT_ATTEMPTS.json`, `MANIFEST.json`)
- **CLASSIFICATION:** READY_FOR_HUMAN_VISUAL_REVIEW
- **PRODUCT_CHANGE:** YES
- **MODEL_REQUEST_COUNT:** 0
- **CANDIDATE_CHANGE:** YES (b2d4187a… → 4629c3e8… at de5b2331, intermediate → 5234c37e… at ad7172ab; two freezes)
- **CACHE_CHANGE:** YES (CACHE_VERSION 111 -> 112 in de5b2331, real-row proof `diagnostics/PROOF_CACHE_ROW_W01.json`; semantic environment b1714b56… unchanged)
- **CORRECTED_BY:** NONE
- **CORRECTS:** NONE (the w18/cuboid evidence describes b2d4187a and earlier candidates and stays as it is)
- **SUPERSEDES:** NONE
- **THESIS_USE:** REGULAR_SQUARE_PYRAMID_CERTIFICATE_AND_ROADMAP_0_1_UI — claim C7 and the W1 notes of B2/D5 in `docs/research/CLAIM_EVIDENCE_MAP.md`; offline only; human review NOT_APPROVED
- **AUTHORITATIVE_FILES:** `REPORT.md` · `HANDOFF.md` · `RUN.json` · `diagnostics/corpus/LABELS.json` · `diagnostics/PREREGISTRATION_CORRECTIONS.json` · `diagnostics/corpus/LABELS_R2.json` · `diagnostics/PROOF_CACHE_ROW_W01.json` · `diagnostics/PROOF_CACHE_ROW_W01_R2.json` · `diagnostics/SCOPE_LENGTH_CLUE_PROBE_1310658b.json` · `results/FIXTURE_TRANSFER_b5cf4503_r2.json` · `results/BROWSER_EVIDENCE.json` · `results/OCCLUSION_MEASUREMENT.json` · `results/PLAYBACK_EVIDENCE.json` · `images/` · `inputs/CANDIDATE_DIVERGENCE_CORRECTION.json`
- **RUN_ID_POLICY:** TASK_WAVE (`<task-slug>-wNN`)

## WAVE_ID = REGULAR_SQUARE_PYRAMID_PEDAGOGICAL_CLOSURE
- **RUN_ID:** regular-square-pyramid-w02 (task regular-square-pyramid, wave W2; `docs/evaluation/RUN_NAMING.md`)
- **DATE:** 2026-10-05
- **REPORT:** docs/evaluation/geometry/runs/regular-square-pyramid-w02/REPORT.md
- **ARTIFACT_DIRECTORY:** docs/evaluation/geometry/runs/regular-square-pyramid-w02/
- **START_BASE:** e821b9b5 (W1 head)
- **CODE_COMMIT:** 2a63da7d · 9f454d6b · 71cf0e80 · 6ca3b35e · c86cf53c · e68fa199 (CACHE_VERSION 113) · 7a88a789 · c5142f07 · 527d642e · 75a0af9a · 70665542 (CRLF-safe test; divergence declaration at 113)
- **MEASUREMENT_COMMIT:** 94200b50403bdf823eb49697d54c0cb53e8e4ccb (cloud, clean detached CRLF worktree with a space in its path; browser suite, W2 probe, occlusion, playback, builder); earlier attempts at c453fae3, 527d642e, bac5d80f, 4a6af4e9 kept (`diagnostics/MEASUREMENT_ATTEMPTS.json`)
- **EVIDENCE_COMMIT_ROLE:** evidence commit after the measurement (results, images, inputs, logs)
- **CLASSIFICATION:** CLOUD_IMPLEMENTATION_COMPLETE_LOCAL_VERIFICATION_REQUIRED
- **PRODUCT_CHANGE:** YES
- **MODEL_REQUEST_COUNT:** 0
- **CANDIDATE_CHANGE:** YES (5234c37e… → d3de9c44…; four freezes, same tree hash, product commit 70665542; evidence of 94200b50 transferred, `results/EVIDENCE_TRANSFER_70665542.json`)
- **CACHE_CHANGE:** YES (CACHE_VERSION 112 -> 113 in e68fa199, row proof `diagnostics/PROOF_CACHE_ROW_W02.json`; semantic environment b1714b56… unchanged)
- **CORRECTED_BY:** regular-square-pyramid-w03 — PC1-W2 restored to the W18 expectation (`annotation_id: d_kq`); the hidden-helper exemption of `no_static_frames`, the structured-reference check and `every_geometry_step_changes_the_figure` removed (the W12 invariant holds without it); `camera_settled_rotated_neutral` and cross-section `causal_restore` reclassified as environment (green locally at fe68b4ca). W2 artifacts unchanged
- **CORRECTS:** NONE (W1 artifacts unchanged; the W1 equal-value height rule is replaced in code, not in W1 evidence)
- **SUPERSEDES:** NONE
- **THESIS_USE:** REGULAR_SQUARE_PYRAMID_PEDAGOGICAL_CLOSURE — claims C8 and D6 in `docs/research/CLAIM_EVIDENCE_MAP.md`; cloud measurement, local acceptance and human review pending
- **AUTHORITATIVE_FILES:** `REPORT.md` · `HANDOFF.md` · `RUN.json` · `diagnostics/PROOF_CACHE_ROW_W02.json` · `diagnostics/PREREGISTRATION_CORRECTIONS.json` · `diagnostics/ENV_CAMERA_SETTLE_BASELINE.json` · `diagnostics/MEASUREMENT_ATTEMPTS.json` · `results/BROWSER_EVIDENCE.json` · `results/W02_CLOSURE_PROBE.json` · `results/OCCLUSION_MEASUREMENT.json` · `results/PLAYBACK_EVIDENCE.json` · `results/EVIDENCE_TRANSFER_70665542.json` · `images/` · `inputs/CANDIDATE_DIVERGENCE_CORRECTION.json`
- **RUN_ID_POLICY:** TASK_WAVE (`<task-slug>-wNN`)

## WAVE_ID = REGULAR_SQUARE_PYRAMID_LOCAL_ACCEPTANCE
- **RUN_ID:** regular-square-pyramid-w03 (task regular-square-pyramid, wave W3; `docs/evaluation/RUN_NAMING.md`)
- **DATE:** 2026-10-06
- **REPORT:** docs/evaluation/geometry/runs/regular-square-pyramid-w03/REPORT.md
- **ARTIFACT_DIRECTORY:** docs/evaluation/geometry/runs/regular-square-pyramid-w03/
- **START_BASE:** fe68b4ca (cloud W2 head, fast-forwarded)
- **CODE_COMMIT:** 824924d7 (H-W2-4) · 45beaed3 (H-W2-2; CACHE_VERSION 114) · a5d233ce (scenario tree-hash pin)
- **MEASUREMENT_COMMIT:** a5d233ce4e635b0228f04af55aa04f3407d4a8d8 (local, clean detached CRLF worktree with a space in its path; browser suite, W2 probe, occlusion, playback, builder); baseline at fe68b4ca (`diagnostics/baseline_fe68b4ca/`) and attempt 1 at 47941832 (`diagnostics/attempts/`) kept (`MEASUREMENT_ATTEMPTS.json`)
- **EVIDENCE_COMMIT_ROLE:** evidence commit 0d0d1de3 after the measurement (results, images, inputs, logs)
- **CLASSIFICATION:** READY_FOR_HUMAN_VISUAL_REVIEW (T3 FULL_PRODUCT_GATE_PASS + identity gates at 4c0f9219)
- **PRODUCT_CHANGE:** YES
- **MODEL_REQUEST_COUNT:** 0
- **CANDIDATE_CHANGE:** YES (d3de9c44… → 5dec4572…; one freeze at 45beaed3)
- **CACHE_CHANGE:** YES (CACHE_VERSION 113 -> 114 in 45beaed3, row proof `diagnostics/PROOF_CACHE_ROW_W03.json`; semantic environment b1714b56… unchanged)
- **CORRECTED_BY:** NONE
- **CORRECTS:** regular-square-pyramid-w02 (PC1-W2; the hidden-helper gate exemption; the cloud classification of two browser gates) — by a new layer, W2 files untouched
- **SUPERSEDES:** NONE
- **THESIS_USE:** REGULAR_SQUARE_PYRAMID_LOCAL_ACCEPTANCE — local measurement of the W1/W2 claims; human review NOT_APPROVED
- **AUTHORITATIVE_FILES:** `REVIEW.md` · `REPORT.md` · `HANDOFF.md` · `RUN.json` · `MEASUREMENT_ATTEMPTS.json` · `diagnostics/PROOF_CACHE_ROW_W03.json` · `diagnostics/baseline_fe68b4ca/` · `results/BROWSER_EVIDENCE.json` · `results/W02_CLOSURE_PROBE.json` · `results/OCCLUSION_MEASUREMENT.json` · `results/PLAYBACK_EVIDENCE.json` · `images/` · `inputs/CANDIDATE_DIVERGENCE_CORRECTION.json`
- **RUN_ID_POLICY:** TASK_WAVE (`<task-slug>-wNN`)

## WAVE_ID = SHARED_SIMULATION_UI_CLOSURE
- **RUN_ID:** regular-square-pyramid-w04 (task regular-square-pyramid, wave W4; `docs/evaluation/RUN_NAMING.md`)
- **DATE:** 2026-10-06
- **REPORT:** docs/evaluation/geometry/runs/regular-square-pyramid-w04/REPORT.md
- **ARTIFACT_DIRECTORY:** docs/evaluation/geometry/runs/regular-square-pyramid-w04/
- **START_BASE:** f3db0f6f (W3 head)
- **CODE_COMMIT:** ce44eb38 · 98b1ce8d · 270cae4e · a1c17714 · e41b0ab1 · aa754cb9 (CACHE_VERSION 115) · c8c49f3c · ecbe55c0 · 53e4bec5
- **MEASUREMENT_COMMIT:** 103494c4 (local, clean detached CRLF worktree with a space in its path; browser suite, W2 probe, W4 panels probe, SM control, occlusion, playback, builder); attempts 1–3 at d7154ab8 and 643b7d7a kept (`diagnostics/attempts/`, `MEASUREMENT_ATTEMPTS.json`)
- **EVIDENCE_COMMIT_ROLE:** evidence commit b4f924c1 after the measurement (results, images, inputs, logs)
- **CLASSIFICATION:** READY_FOR_HUMAN_VISUAL_REVIEW (T3 FULL_PRODUCT_GATE_PASS + identity gates at d6e41d80)
- **PRODUCT_CHANGE:** YES
- **MODEL_REQUEST_COUNT:** 0
- **CANDIDATE_CHANGE:** YES (5dec4572… → 8a27a58b…; three freezes, same tree hash, product commit 53e4bec5)
- **CACHE_CHANGE:** YES (CACHE_VERSION 114 -> 115 in aa754cb9, row proof `diagnostics/PROOF_CACHE_ROW_W04.json`; semantic environment b1714b56… unchanged)
- **CORRECTED_BY:** NONE
- **CORRECTS:** NONE (W1–W3 files untouched)
- **SUPERSEDES:** NONE
- **THESIS_USE:** SHARED_SIMULATION_UI_CLOSURE — presentation layer of the simulation (panels, layout, selection); human review NOT_APPROVED
- **AUTHORITATIVE_FILES:** `REVIEW.md` · `REPORT.md` · `HANDOFF.md` · `RUN.json` · `MEASUREMENT_ATTEMPTS.json` · `PLAN.md` · `diagnostics/PANEL_INVENTORY.md` · `diagnostics/PROOF_CACHE_ROW_W04.json` · `diagnostics/scene_hash/SCENE_DIFF.json` · `diagnostics/sm_overlap/` · `results/BROWSER_EVIDENCE.json` · `results/W02_CLOSURE_PROBE.json` · `results/W04_PANELS_PROBE.json` · `results/SM_OVERLAP_AFTER_103494c4.json` · `results/OCCLUSION_MEASUREMENT.json` · `results/PLAYBACK_EVIDENCE.json` · `images/` · `inputs/CANDIDATE_DIVERGENCE_CORRECTION.json`
- **RUN_ID_POLICY:** TASK_WAVE (`<task-slug>-wNN`)

## WAVE_ID = IMMERSIVE_SIMULATION_AND_ARCHITECTURE_SLICE
- **RUN_ID:** regular-square-pyramid-w05 (task regular-square-pyramid, wave W5; `docs/evaluation/RUN_NAMING.md`)
- **DATE:** 2026-10-06/07
- **REPORT:** docs/evaluation/geometry/runs/regular-square-pyramid-w05/REPORT.md
- **ARTIFACT_DIRECTORY:** docs/evaluation/geometry/runs/regular-square-pyramid-w05/
- **START_BASE:** 73bc404e (W4 head)
- **CODE_COMMIT:** c15e6fab · 470adc3a · 82225a7b (harness c1070389 · f01df0e5)
- **MEASUREMENT_COMMIT:** f01df0e5 (local, clean detached CRLF worktree with a space in its path; browser suite, W2 probe, W4 panels probe, W05 focus probe, occlusion, playback, builder); attempts 1–3 at a588f8db, c1070389, 74c91060 kept (`diagnostics/attempts/`, `MEASUREMENT_ATTEMPTS.json`)
- **EVIDENCE_COMMIT_ROLE:** evidence commit 3b31aa18 after the measurement (results, images, inputs, logs)
- **CLASSIFICATION:** READY_FOR_HUMAN_VISUAL_REVIEW (T3 FULL_PRODUCT_GATE_PASS + identity gates at 4123fb4f)
- **PRODUCT_CHANGE:** YES
- **MODEL_REQUEST_COUNT:** 0
- **CANDIDATE_CHANGE:** YES (8a27a58b… → 5e1c0639…; two freezes, same tree hash, product commit 82225a7b)
- **CACHE_CHANGE:** NO (CACHE_VERSION 115; `diagnostics/cache_proof/CACHE_DECISION_W05.json`)
- **CORRECTED_BY:** regular-triangular-pyramid-w01 `corrections/W05_RECORD_CORRECTION.json` (attempt-4 record missing from `MEASUREMENT_ATTEMPTS.json`; REPORT §4 node harness 93/93 → 91 pass, 2 skipped, 0 fail; W5 files untouched)
- **CORRECTS:** regular-square-pyramid-w01 `LABELS_R2.json` row R2_L1 (by a new layer; W1 files untouched)
- **SUPERSEDES:** NONE
- **THESIS_USE:** focused simulation workspace (presentation) + chained-equality source reader; human review NOT_APPROVED
- **AUTHORITATIVE_FILES:** `REVIEW.md` · `REPORT.md` · `HANDOFF.md` · `RUN.json` · `MEASUREMENT_ATTEMPTS.json` · `PLAN.md` · `diagnostics/TOOL_INVENTORY.md` · `diagnostics/SKILL_NOTES.md` · `diagnostics/corpus/LABELS_W05.json` · `diagnostics/cache_proof/` · `results/BROWSER_EVIDENCE.json` · `results/W05_FOCUS_PROBE.json` · `results/W04_PANELS_PROBE.json` · `results/W02_CLOSURE_PROBE.json` · `results/OCCLUSION_MEASUREMENT.json` · `results/PLAYBACK_EVIDENCE.json` · `images/` · `inputs/CANDIDATE_DIVERGENCE_CORRECTION.json`
- **RUN_ID_POLICY:** TASK_WAVE (`<task-slug>-wNN`)

## WAVE_ID = REGULAR_TRIANGULAR_PYRAMID_AND_TETRAHEDRON_SLICE
- **RUN_ID:** regular-triangular-pyramid-w01 (task regular-triangular-pyramid, wave W1; `docs/evaluation/RUN_NAMING.md`; kept on `feat/regular-square-pyramid` by user instruction — `RUN.json`)
- **DATE:** 2026-10-07
- **REPORT:** docs/evaluation/geometry/runs/regular-triangular-pyramid-w01/REPORT.md
- **ARTIFACT_DIRECTORY:** docs/evaluation/geometry/runs/regular-triangular-pyramid-w01/
- **START_BASE:** e9435d67 (W5 head)
- **CODE_COMMIT:** 983cfc16 · 82beaf62 · df614b30 · 3487c0a7 · e7b92e49 · 1e90ca0e (harness 4e285690; cleanup 0d4c4f8b; labels/oracle/amendment §18 before the change dc0a804b)
- **MEASUREMENT_COMMIT:** 1bb11018 (attempt 3; local, clean detached CRLF worktree with a space in its path; suite, W02, W04, W05, occlusion, playback, builder, prune; W02 and W04 cross_section rerun alone at the same commit); attempts 1 (aa583ad9) and 2 (1bb11018) kept (`MEASUREMENT_ATTEMPTS.json`, `diagnostics/attempts/`)
- **EVIDENCE_COMMIT_ROLE:** evidence commit c08a1eed after the measurement (results, images, inputs, logs)
- **CLASSIFICATION:** READY_FOR_HUMAN_VISUAL_REVIEW (T3 FULL_PRODUCT_GATE_PASS + identity gates at aa845902; first T3 at d2e8a778 failed on a stale fixture-count lock, fixed)
- **PRODUCT_CHANGE:** YES
- **MODEL_REQUEST_COUNT:** 0
- **CANDIDATE_CHANGE:** YES (5e1c0639… → 92c9e198…; two freezes, same tree hash, product commit 1e90ca0e)
- **CACHE_CHANGE:** YES (CACHE_VERSION 115 -> 116 in 82beaf62; `diagnostics/cache_proof/CACHE_DECISION.json`; semantic environment b1714b56… unchanged)
- **CORRECTED_BY:** NONE
- **CORRECTS:** regular-square-pyramid-w05 record (`corrections/W05_RECORD_CORRECTION.json`; W5 files untouched)
- **SUPERSEDES:** NONE
- **THESIS_USE:** regular triangular pyramid / regular tetrahedron in a declared exact (ℚ³) domain with honest refusal outside it; selective image retention; human review NOT_APPROVED
- **AUTHORITATIVE_FILES:** `REVIEW.md` · `REPORT.md` · `HANDOFF.md` · `RUN.json` · `MEASUREMENT_ATTEMPTS.json` · `PLAN.md` · `diagnostics/corpus/LABELS.json` · `diagnostics/oracle_rtp_w01.py` · `diagnostics/fault_injection_rtp_w01.py` · `diagnostics/cache_proof/CACHE_DECISION.json` · `inputs/REVIEW_SET.json` · `inputs/CANDIDATE_DIVERGENCE_CORRECTION.json` · `results/IMAGE_POLICY.json`
- **RUN_ID_POLICY:** TASK_WAVE (`<task-slug>-wNN`)

## WAVE_ID = EXACT_DIMENSIONS_AND_CAPTURE_POLICY
- **RUN_ID:** exact-dimensions (task exact-dimensions; `docs/evaluation/RUN_NAMING.md` naming policy 2026-10-07; same branch)
- **DATE:** 2026-10-07/08
- **REPORT:** docs/evaluation/geometry/runs/exact-dimensions/report.md
- **ARTIFACT_DIRECTORY:** docs/evaluation/geometry/runs/exact-dimensions/
- **START_BASE:** 4ceadd55
- **CODE_COMMIT:** 1c8f3cb4 · de6d3e35 · 14892061 · 0ed6332f · 6c89abcd · ed3ae208 (harness d4834d92, 2d62f69c; plan/labels/oracle before the change 1c91f90d)
- **MEASUREMENT_COMMIT:** 3bbb8052 (fixtures, build, scene controls, panels, focus) · fe83c46e (suite, occlusion) · d51db4e2 (playback, builder); local clean detached CRLF worktree with a space in its path; only failed steps rerun
- **EVIDENCE_COMMIT_ROLE:** evidence commit c5cae8af (results, images, fixtures, logs)
- **CLASSIFICATION:** READY_FOR_HUMAN_VISUAL_REVIEW (T3 FULL_PRODUCT_GATE_PASS + identity gates at 4ef0a02e)
- **PRODUCT_CHANGE:** YES
- **MODEL_REQUEST_COUNT:** 0
- **CANDIDATE_CHANGE:** YES (92c9e198… → e1927f84…; product commit ed3ae208)
- **CACHE_CHANGE:** YES (CACHE_VERSION 116 -> 117 in ed3ae208; `cache/decision.json`; semantic environment b1714b56… unchanged)
- **CORRECTED_BY:** NONE
- **CORRECTS:** regular-triangular-pyramid-w01 `diagnostics/corpus/LABELS.json` rows N5, N5b, U1–U4 and regular-square-pyramid-w01 row U3_regular_triangular (by `label_corrections.json`; earlier files untouched); candidate register by `inputs/candidate_divergence.json`
- **SUPERSEDES:** NONE
- **THESIS_USE:** rational sizes via an affine chart + Gram metric derived from the text; source-side capture policy; human review NOT_APPROVED
- **AUTHORITATIVE_FILES:** `review.md` · `report.md` · `handoff.md` · `run.json` · `plan.md` · `labels.json` · `label_corrections.json` · `oracle.py` · `capture_counts.json` · `cache/` · `inputs/REVIEW_SET.json` · `inputs/candidate_divergence.json` · `results/BROWSER_EVIDENCE.json` · `results/PLAYBACK_EVIDENCE.json` · `results/OCCLUSION_MEASUREMENT.json` · `results/W02_CLOSURE_PROBE.json` · `results/W04_PANELS_PROBE.json` · `results/W05_FOCUS_PROBE.json` · `images/` · `diagnostics/attempt1–3/`
- **RUN_ID_POLICY:** TASK_NAME (naming policy 2026-10-07)

## WAVE_ID = REPO_CLEANUP
- **RUN_ID:** repo-cleanup (task repo-cleanup; same branch)
- **DATE:** 2026-10-08
- **REPORT:** docs/evaluation/geometry/runs/repo-cleanup/report.md
- **ARTIFACT_DIRECTORY:** docs/evaluation/geometry/runs/repo-cleanup/
- **START_BASE:** 2c2dfbbf
- **CODE_COMMIT:** 88769dc5 · 8ff42b58 · 67e11671 · 11bea4a7 · be4b8287
- **MEASUREMENT_COMMIT:** NONE (no browser or live measurement; candidate refreeze 372f78c2)
- **EVIDENCE_COMMIT_ROLE:** inventory and relocated snapshot in the run directory
- **CLASSIFICATION:** CLEANUP_COMPLETE (T3 FULL_PRODUCT_GATE_PASS at 645705ae; identity gates green at 2da4cdeb)
- **PRODUCT_CHANGE:** YES (dead code, unused /api/explain)
- **MODEL_REQUEST_COUNT:** 0
- **CANDIDATE_CHANGE:** YES (e1927f84… → b4a33205…; product commit be4b8287)
- **CACHE_CHANGE:** NO (CACHE_VERSION 117; cache identity lock unchanged)
- **CORRECTED_BY:** NONE
- **CORRECTS:** exact-dimensions `inputs/candidate_divergence.json` (current candidate) by `runs/repo-cleanup/inputs/candidate_divergence.json`
- **SUPERSEDES:** NONE
- **THESIS_USE:** none
- **AUTHORITATIVE_FILES:** `report.md` · `handoff.md` · `run.json` · `inventory.json` · `code_index_removed_entries.md` · `relocated/capability-descriptors.json` · `inputs/candidate_divergence.json` · `diagnostics/freeze_be4b8287.log`
- **RUN_ID_POLICY:** TASK_NAME (naming policy 2026-10-07)

## WAVE_ID = DOCUMENTATION_AND_NAMING_CLEANUP
- **RUN_ID:** docs-cleanup (task docs-cleanup; same branch)
- **DATE:** 2026-10-08
- **REPORT:** docs/evaluation/geometry/runs/docs-cleanup/report.md
- **ARTIFACT_DIRECTORY:** docs/evaluation/geometry/runs/docs-cleanup/
- **START_BASE:** 2a7179a9
- **CODE_COMMIT:** a993aa8f · c1a291ba · 8c66249d · 9efb8af6 · artifact cleanup from `4acd1f61` · report organization `23aff0ad`/`a3448c71` · product/consolidation `f967ba24` · candidate `267c195a` · consumer/guard sync `838237fe`
- **MEASUREMENT_COMMIT:** NONE (0 model requests, 0 screenshots); independent manifests retained as `run-artifact-cleanup.json` and `run-report-organization.json`
- **EVIDENCE_COMMIT_ROLE:** one consolidated inventory plus independent historical manifests/logs
- **CLASSIFICATION:** CLEANUP_CONSOLIDATED_AND_OFFLINE_VERIFIED
- **PRODUCT_CHANGE:** cleanup NO; same delivery closes one separately scoped assumption-reason gap without changing serve/refuse decision
- **MODEL_REQUEST_COUNT:** 0
- **CANDIDATE_CHANGE:** YES (`b4a33205…` → `7f3f042309dd1c54…`; 102 file; clean refreeze at product commit `f967ba24`)
- **CACHE_CHANGE:** YES (117 → 118 because cached refusal envelope changes)
- **CORRECTED_BY:** NONE
- **CORRECTS:** first-run unread-scope limitation; continuation and organization are histories inside this run
- **SUPERSEDES:** NONE
- **THESIS_USE:** none
- **AUTHORITATIVE_FILES:** `plan.md` · `inventory.md` · `report.md` · `handoff.md` · `run.json` · `run-artifact-cleanup.json` · `run-report-organization.json` · `diagnostics/`
- **RUN_ID_POLICY:** TASK_NAME (naming policy 2026-10-07)

## WAVE_ID = MOBILE_CANVAS_FIT
- **RUN_ID:** mobile-canvas-fit (task mobile-canvas-fit; same branch)
- **DATE:** 2026-10-08
- **REPORT:** docs/evaluation/geometry/runs/mobile-canvas-fit/report.md
- **ARTIFACT_DIRECTORY:** docs/evaluation/geometry/runs/mobile-canvas-fit/
- **START_BASE:** 38a19c65
- **CODE_COMMIT:** c9bcdcdb (product) · harness b8615356 · a51c788b (candidate refreeze 002185a8; plan/review set/baseline 2d169347, 90921f53)
- **MEASUREMENT_COMMIT:** 90921f53 (local, clean detached CRLF worktree with a space in its path; D5 probe, suite, W02, W04, W05, occlusion, playback, builder; eight families); suite step for regular_triangular_pyramid rerun alone at a51c788b (stale suite expectation); baseline probe on a scratch build of 38a19c65 (`diagnostics/baseline_38a19c65/`)
- **EVIDENCE_COMMIT_ROLE:** evidence commit 3f874fed after the measurement (results, images, fixtures, logs)
- **CLASSIFICATION:** READY_FOR_HUMAN_VISUAL_REVIEW (T3 + identity gates at the run's final documentation commit — `handoff.md` §2)
- **PRODUCT_CHANGE:** YES (frontend only: narrow-layout canvas height, steps panel scroll)
- **MODEL_REQUEST_COUNT:** 0
- **CANDIDATE_CHANGE:** product_commit_sha only (f967ba24 -> c9bcdcdb); measured-system tree 7f3f0423... unchanged
- **CACHE_CHANGE:** NO (CACHE_VERSION 118; no envelope changes)
- **CORRECTED_BY:** NONE
- **CORRECTS:** suite manifest `frontend/scripts/generic-tier-a-scenarios.json` (two oracle_source pins stale since 23aff0ad/f967ba24; T8 missing-height refusal expectation stale since f967ba24); living docs `AI_CONTEXT_BUNDLE.md` §1 (CACHE_VERSION 117) and `ROADMAP.md` §0 (docs-cleanup identity) — earlier run files untouched
- **SUPERSEDES:** NONE (earlier review packages stay; images of A-R8, B-R5, C-R1-R3, C-R9 now also exist on the final candidate)
- **THESIS_USE:** learner-facing simulation on phones (D5); human review NOT_APPROVED
- **AUTHORITATIVE_FILES:** `review.md` · `report.md` · `handoff.md` · `run.json` · `plan.md` · `inputs/REVIEW_SET.json` · `results/MOBILE_LAYOUT_PROBE.json` · `results/BROWSER_EVIDENCE.json` · `results/rerun/BROWSER_EVIDENCE.json` · `results/W02_CLOSURE_PROBE.json` · `results/W04_PANELS_PROBE.json` · `results/W05_FOCUS_PROBE.json` · `results/OCCLUSION_MEASUREMENT.json` · `results/PLAYBACK_EVIDENCE.json` · `images/` · `diagnostics/`
- **RUN_ID_POLICY:** TASK_NAME (naming policy 2026-10-07)

## WAVE_ID = PHONE_LANDSCAPE_LAYOUT
- **RUN_ID:** phone-landscape-layout (task phone-landscape-layout; same branch)
- **DATE:** 2026-10-08/09
- **REPORT:** docs/evaluation/geometry/runs/phone-landscape-layout/report.md
- **ARTIFACT_DIRECTORY:** docs/evaluation/geometry/runs/phone-landscape-layout/
- **START_BASE:** f6ebe946
- **CODE_COMMIT:** d8ad153b · 95a56a17 (product); candidate refreeze f884aa67, 5892fefd; plan/review set/baseline 9af3e8a3, 221ec0a0
- **MEASUREMENT_COMMIT:** 221ec0a0 attempt 3 (local, clean detached CRLF worktree with a space in its path; every step in one run: landscape/mobile probe over 7 viewports, full Tier-A suite, W02, W04, W05, occlusion, playback, builder); attempts 1 (9af3e8a3) and 2 (221ec0a0) kept (`MEASUREMENT_ATTEMPTS.json`, `diagnostics/attempts/`); baseline on a scratch build of f6ebe946 (`diagnostics/baseline_f6ebe946/`)
- **EVIDENCE_COMMIT_ROLE:** evidence commit b1ba2575 after the measurement (results, images, fixtures, logs, attempt records)
- **CLASSIFICATION:** READY_FOR_HUMAN_VISUAL_REVIEW (T3 + identity gates at the run's final documentation commit — `handoff.md` §2)
- **PRODUCT_CHANGE:** YES (frontend only: short-landscape control column, 360 px play buttons)
- **MODEL_REQUEST_COUNT:** 0
- **CANDIDATE_CHANGE:** product_commit_sha only (c9bcdcdb -> d8ad153b -> 95a56a17); measured-system tree 7f3f0423... unchanged
- **CACHE_CHANGE:** NO (CACHE_VERSION 118)
- **CORRECTED_BY:** NONE
- **CORRECTS:** NONE (earlier runs untouched; ISSUE-ARCH-PHONE-LANDSCAPE-CONTROLS-BELOW-FOLD resolved in OPEN_ISSUES)
- **SUPERSEDES:** NONE
- **THESIS_USE:** learner-facing simulation on phones in landscape and on small screens; human review NOT_APPROVED
- **AUTHORITATIVE_FILES:** `review.md` · `report.md` · `handoff.md` · `run.json` · `plan.md` · `MEASUREMENT_ATTEMPTS.json` · `inputs/REVIEW_SET.json` · `results/MOBILE_LAYOUT_PROBE.json` · `results/BROWSER_EVIDENCE.json` · `results/W02_CLOSURE_PROBE.json` · `results/W04_PANELS_PROBE.json` · `results/W05_FOCUS_PROBE.json` · `results/OCCLUSION_MEASUREMENT.json` · `results/PLAYBACK_EVIDENCE.json` · `images/` · `diagnostics/`
- **RUN_ID_POLICY:** TASK_NAME (naming policy 2026-10-07)

## WAVE_ID = FINAL_ACCEPTANCE
- **RUN_ID:** final-acceptance (task final-acceptance; same branch)
- **DATE:** 2026-10-09
- **REPORT:** docs/evaluation/geometry/runs/final-acceptance/report.md
- **ARTIFACT_DIRECTORY:** docs/evaluation/geometry/runs/final-acceptance/
- **START_BASE:** bc989cd2
- **CODE_COMMIT:** NONE (no product change)
- **MEASUREMENT_COMMIT:** bc989cd2 source (frontend/src identical to 95a56a17); scratch builds of that source and of main 38d41588 (removed detached worktree); two one-off probes (classroom band, emulated touch), 0 model requests
- **EVIDENCE_COMMIT_ROLE:** the run's documentation commit (results, probes, one image)
- **CLASSIFICATION:** READY_FOR_USER_ACCEPTANCE (identity re-verified; Tier-A 8/8 and T3 of phone-landscape-layout reused — same product)
- **PRODUCT_CHANGE:** NO
- **MODEL_REQUEST_COUNT:** 0
- **CANDIDATE_CHANGE:** NO (7f3f0423..., --verify match)
- **CACHE_CHANGE:** NO (CACHE_VERSION 118)
- **CORRECTED_BY:** NONE
- **CORRECTS:** NONE (phone-landscape-layout report §6 listed the classroom band as unmeasured; measured here, earlier files untouched)
- **SUPERSEDES:** NONE
- **THESIS_USE:** merge readiness of the branch; classroom band defect (pre-existing on main); emulated-touch support for E-R6/F-R7 (not a device check)
- **AUTHORITATIVE_FILES:** `review.md` · `report.md` · `handoff.md` · `run.json` · `results/CLASS_BAND_PROBE.json` · `results/TOUCH_PROXY_PROBE.json` · `images/` · `diagnostics/`
- **RUN_ID_POLICY:** TASK_NAME (naming policy 2026-10-07)

## WAVE_ID = CLASSROOM_BAND_FIT
- **RUN_ID:** classroom-band-fit (task classroom-band-fit; same branch)
- **DATE:** 2026-10-09
- **REPORT:** docs/evaluation/geometry/runs/classroom-band-fit/report.md
- **ARTIFACT_DIRECTORY:** docs/evaluation/geometry/runs/classroom-band-fit/
- **START_BASE:** 1086da7f
- **CODE_COMMIT:** 45f5a7f0 (product); candidate refreeze 83db0e97; plan/probe/baseline 9284202d, 6a1801e7
- **MEASUREMENT_COMMIT:** 6a1801e7 attempt 3 (local, clean detached CRLF worktree with a space in its path; every step in one run: class band probe 3 roles x 8 viewports, phone/landscape probe without a band, full Tier-A suite, W02, W04, W05); attempts 1-2 kept (`MEASUREMENT_ATTEMPTS.json`, `diagnostics/attempts/`); baseline on a scratch build of 95a56a17 (`diagnostics/baseline_95a56a17/`)
- **EVIDENCE_COMMIT_ROLE:** evidence commit 3095e4f0 after the measurement (results, fixtures, 3 images, logs)
- **CLASSIFICATION:** READY_FOR_USER_ACCEPTANCE (T3 + identity gates at the run's final documentation commit — `handoff.md` §2)
- **PRODUCT_CHANGE:** YES (frontend only: classroom band chip on tight screens, title floor, tool group no-wrap)
- **MODEL_REQUEST_COUNT:** 0
- **CANDIDATE_CHANGE:** product_commit_sha only (95a56a17 -> 45f5a7f0); measured-system tree 7f3f0423... unchanged
- **CACHE_CHANGE:** NO (CACHE_VERSION 118)
- **CORRECTED_BY:** NONE
- **CORRECTS:** NONE (final-acceptance recorded the defect and an unmeasured proposal; that proposal measured 15/24 here and was superseded by the user's chip decision — earlier files untouched)
- **SUPERSEDES:** NONE
- **THESIS_USE:** classroom mode on phones; human review NOT_APPROVED
- **AUTHORITATIVE_FILES:** `review.md` · `report.md` · `handoff.md` · `run.json` · `plan.md` · `MEASUREMENT_ATTEMPTS.json` · `results/CLASS_BAND_PROBE.json` · `results/MOBILE_LAYOUT_PROBE.json` · `results/BROWSER_EVIDENCE.json` · `results/W02_CLOSURE_PROBE.json` · `results/W04_PANELS_PROBE.json` · `results/W05_FOCUS_PROBE.json` · `images/` · `diagnostics/`
- **RUN_ID_POLICY:** TASK_NAME (naming policy 2026-10-07)

## WAVE_ID = BROWSER_TEMP_LIFECYCLE
- **RUN_ID:** browser-temp-lifecycle (task browser-temp-lifecycle; same branch)
- **DATE:** 2026-10-09
- **REPORT:** docs/evaluation/geometry/runs/browser-temp-lifecycle/report.md
- **ARTIFACT_DIRECTORY:** docs/evaluation/geometry/runs/browser-temp-lifecycle/
- **START_BASE:** 7834ea4e
- **CODE_COMMIT:** 3cb0630a (test harness: frontend/scripts/browser-runner.mjs, compiler-scene-suite.mjs openFixture)
- **MEASUREMENT_COMMIT:** working tree of 3cb0630a's harness (local; real Chrome lifecycle scenarios, long session, probe smoke) + dry-run inventory of %TEMP%
- **EVIDENCE_COMMIT_ROLE:** the run's documentation commit (results JSON, diagnostics scripts)
- **CLASSIFICATION:** RESOLVED (harness); legacy %TEMP% cleanup awaits the user
- **PRODUCT_CHANGE:** NO
- **MODEL_REQUEST_COUNT:** 0
- **CANDIDATE_CHANGE:** NO (7f3f0423..., product 45f5a7f0)
- **CACHE_CHANGE:** NO (CACHE_VERSION 118)
- **CORRECTED_BY:** NONE
- **CORRECTS:** NONE
- **SUPERSEDES:** NONE
- **THESIS_USE:** none (measurement infrastructure); reproducibility of browser runs
- **AUTHORITATIVE_FILES:** `report.md` · `handoff.md` · `run.json` · `results/LIFECYCLE_VERIFICATION.json` · `results/TEMP_INVENTORY.json` · `diagnostics/`
- **RUN_ID_POLICY:** TASK_NAME (naming policy 2026-10-07)

## WAVE_ID = MERGE_READINESS
- **RUN_ID:** merge-readiness (task merge-readiness; same branch)
- **DATE:** 2026-10-09
- **REPORT:** docs/evaluation/geometry/runs/merge-readiness/report.md
- **ARTIFACT_DIRECTORY:** docs/evaluation/geometry/runs/merge-readiness/
- **START_BASE:** 6c334121
- **CODE_COMMIT:** f89a1a8b (housekeeping: favicon removal + .gitignore committed on the user's instruction; index.html icon link; second-family audit precheck accepts a committed favicon deletion)
- **MEASUREMENT_COMMIT:** none (no browser measurement); temp cleanup applied on the machine after the user's confirmation
- **EVIDENCE_COMMIT_ROLE:** the run's documentation commit (cleanup result, checklist)
- **CLASSIFICATION:** READY_FOR_USER_ACCEPTANCE (T3 + identity gates at the run's final documentation commit — `handoff.md` §2)
- **PRODUCT_CHANGE:** NO by the product_commit_sha definition (backend/app + frontend/src); the frontend BUILD changed (index.html icon link, public/favicon.svg removed)
- **MODEL_REQUEST_COUNT:** 0
- **CANDIDATE_CHANGE:** NO (7f3f0423..., product 45f5a7f0)
- **CACHE_CHANGE:** NO (CACHE_VERSION 118)
- **CORRECTED_BY:** NONE
- **CORRECTS:** NONE
- **SUPERSEDES:** NONE
- **THESIS_USE:** none (merge preparation)
- **AUTHORITATIVE_FILES:** `report.md` · `handoff.md` · `run.json` · `results/TEMP_CLEANUP.json` · `diagnostics/`
- **RUN_ID_POLICY:** TASK_NAME (naming policy 2026-10-07)

## WAVE_ID = FRONTEND_FREEZE
- **RUN_ID:** frontend-freeze (task frontend-freeze; same branch)
- **DATE:** 2026-10-09
- **REPORT:** docs/evaluation/geometry/runs/frontend-freeze/report.md
- **ARTIFACT_DIRECTORY:** docs/evaluation/geometry/runs/frontend-freeze/
- **START_BASE:** e0c0cec8
- **CODE_COMMIT:** NONE
- **MEASUREMENT_COMMIT:** NONE (no measurement; git fetch + identity checks only)
- **EVIDENCE_COMMIT_ROLE:** the run's documentation commit (user decision record, honest acceptance status, Cloud handoff)
- **CLASSIFICATION:** WAITING_FOR_EXPLICIT_MERGE_APPROVAL
- **PRODUCT_CHANGE:** NO
- **MODEL_REQUEST_COUNT:** 0
- **CANDIDATE_CHANGE:** NO (7f3f0423..., product 45f5a7f0)
- **CACHE_CHANGE:** NO (CACHE_VERSION 118)
- **CORRECTED_BY:** NONE
- **CORRECTS:** NONE
- **SUPERSEDES:** NONE
- **THESIS_USE:** scope decision (frontend paused; backend architecture next)
- **AUTHORITATIVE_FILES:** `report.md` · `handoff.md` · `run.json`
- **RUN_ID_POLICY:** TASK_NAME (naming policy 2026-10-07)
- **APPROVAL (2026-10-09):** `frontend-freeze/APPROVAL.md` — the user's verbatim decision: integrate the temporary frontend baseline with exceptions (C1–C6 viewed, not approved; P1–P6 PENDING; UX debt OPEN/DEFERRED; W14 not visually approved; W05 23/24); fast-forward main + push allowed; branch deletion not allowed; next: missing-family expansion on the existing architecture, then OCR


## W3-F1 handoff correction — 2026-10-28

CORRECTS = docs/evaluation/geometry/runs/hybrid-v2-w3-f1-cross-sentence-plane-grounding/handoff.md §3
CORRECTED_BY = docs/evaluation/geometry/runs/hybrid-v2-w3-f1-cross-sentence-plane-grounding/handoff-correction.md
VERIFICATION = docs/evaluation/geometry/runs/hybrid-v2-w3-f1-cross-sentence-plane-grounding/verification/handoff-correction.json
CLASSIFICATION = DOCUMENTATION_CORRECTION_ONLY; authoritative W3-F2–F5 identities retained; historical counts 24/14/10/3/1; replay-verified remaining false refusals 0/21/16/5/1; negative reason disagreement 10/72 is separate. Original mixed-newline T3 log preserved in verification/full-t3/original-log.gz without changing locked receipt.


## WAVE_ID = HYBRID_V2_WAVE3_EVIDENCE_W3_F1_MAIN_INTEGRATION

REPORT = docs/evaluation/geometry/runs/hybrid-v2-wave3-main-integration/report.md
ARTIFACT_DIRECTORY = docs/evaluation/geometry/runs/hybrid-v2-wave3-main-integration/
CLASSIFICATION = INTEGRATION_VERIFICATION; Stage A 0943f0ee fast-forward; Stage B 1ee44b89 normal merge; 31 historical blobs preserved; 118 measured files freeze MATCH 918d3404; smoke 890 passed / 5 xfailed; post-feedback replay 29/72, 72/72, 62/72, 0/144. Normal push verified three-way at 0a89dcac; cleanup completed (3 worktrees, 2 local branches; no ACL residuals). Closure: docs/evaluation/geometry/runs/hybrid-v2-wave3-main-integration/closure.md.
VERIFICATION = verification/preflight-audit.json; verification/product-and-evidence.json; verification/smoke.json; verification/gates.json; verification/wave3-post-feedback-replay.json; review.md
MODEL_REQUEST_COUNT = 0
CORRECTS = NONE
CORRECTED_BY = NONE


## WAVE_ID = AXO_COORDINATED_INTEGRATION_SIMULATION_FIRST

REPORT = docs/evaluation/geometry/runs/simulation-first-coordinated-integration/REPORT.md
ARTIFACT_DIRECTORY = docs/evaluation/geometry/runs/simulation-first-coordinated-integration/
CLASSIFICATION = EXIT_B_INTEGRATED_SUBJECT_READY_INDEPENDENT_VALIDATION_PENDING; controlled 3-way merge b7559089b (main fe18bab40 + SS1 3471b29f9 + SS2 b5264a06d); F1-F6 + History PATCH race + Step 4B C1-C3 closed; E2 11/11 (pre-Step-4B); Chromium E2E 10/10 + share /s/9qWfwzLPHUCKMaFCdtRB6H6wtNa7vnJr (pre-Step-4B); Win32 K PASS / Linux 4c4G Docker BLOCKED_DOCKER_DAEMON_UNAVAILABLE; Model 1 H2H 3x108 0 diffs (bounded fallback 0/6); Model 2 C4 Prospective_75 75/75 + Holdout_150 116/120+30/30 + CPPFV 17/17+3/3 (CPPFV_IH_09 PASS, post-Step-4B); catc_7 63/63, targeted_18 218/218 (2 skipped), Legacy-13 1064/1077 raw vs 1072/1077 adjudicated, J4 13/13, frontend build + 216 Vitest files / 2462 tests PASS (post-Step-4B); Option-A cache_identity.lock.json preserved at main fe18bab40; H-1 NOT_MEASURED; STOP_AT_OWNER_REVIEW.
VERIFICATION = workstream_e_source_gate.json; e2e/e2e_live_summary.json; workstream_k_runtime_qualification.json; workstream_i_model1_h2h.json; workstream_c4_model2_and_cppfv17.json; workstream_j_regressions.json; workstream_m_integrity.json; run.json
MODEL_REQUEST_COUNT = 0
CORRECTS = NONE
CORRECTED_BY = NONE
