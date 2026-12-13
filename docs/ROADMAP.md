# ROADMAP.md — Lộ trình nghiên cứu và phát triển AlgoSim

**LOCAL 2026-12-14 — System Finalization Continuation ([`evaluation/results.md`](evaluation/results.md) · [`REPORT.md`](evaluation/geometry/runs/system-finalization/REPORT.md)):** Hoàn tất sửa di động CI Ubuntu (`.tb-compact-*` `32px` + Python venv cho frontend `npm test`, đã xác minh cục bộ, chờ Owner duyệt `git push` để chạy lại remote CI), tổ chức lại `13` tài liệu sống theo chức năng + quy trình 7 bước, đối soát `424/370` mẫu số (`0` L4, `54/54` từ chối an toàn), kiểm chứng live 26 ca tiếng Việt trên `http://localhost:3000` + `11/11` toán học + Product/RBAC/Responsive (`0` lỗi trang/`0px` tràn), và `wsl -d Debian` `AxoV9` smoke trong khi giữ `com.docker.service` ở trạng thái chờ Administrator start.

**LOCAL 2026-12-13 — System Finalization (`evaluation/geometry/runs/system-finalization/REPORT.md`):** Hoàn tất chuẩn hóa kiến trúc, quy tắc, tài liệu, tối ưu lossless, đóng băng **`Candidate 169`** (`CACHE_VERSION = "169"`, `188` files `df9ca542393b9645...`, `FINAL_CODE_HEAD = 515b0d5eac48dc4ce52cadddc551f08070e2e524`), bảo toàn **`research-candidate-168`** (`0d1251598`), dọn worktree/branch/storage an toàn theo quy trình 11 bước, đạt đủ Gate 0 (`136/136`), Full T3 (`16,775` / `2,530`), L6 (`211/211`), `Pooled_NonDev` (`0` lỗi L4 / `0` redundant math), PG16 (`22/22`), Browser E2E, và xác minh trực tiếp frontend production `https://hoclieu.tech` ở `515b0d5ea` (`cache_version = "169"`). Gate E Docker `4c/4G` C169 `BLOCKED_DOCKER_DAEMON_STOPPED_REQUIRES_START`; giữ nguyên `INDEPENDENT_H1_VALIDATION = NOT_MEASURED`, `PRODUCTION_DEPLOYMENT_VERIFIED = NO`, `BACKEND_DEPLOYMENT_PENDING = true`, `TEXT_ONLY_LOCAL_MODEL1`, `CONTINUAL_LEARNING_EFFECTIVENESS_NOT_ESTABLISHED`, `LEGACY_FULLY_RETIRED = NO`. _(Trước đó: `evaluation/geometry/runs/system-integration-release/REPORT.md`.)_ Nhánh `feat/simulation-first-integration` (`cd56d2023`) đã được merge `--no-ff` vào `main` (`c091f20f6883c46e54b9a940d84e0c6cf31987d3`, `0` khác biệt cây mã sản phẩm so với `0d1251598`) và đẩy lên `origin/main` cùng annotated tag `research-candidate-168` bảo toàn Candidate `168` (`CACHE_VERSION = "168"`, `187` files). Frontend production trên `https://hoclieu.tech` đã xác minh rollover tới `/assets/index-D8PWhfma.js` + bảo mật/SEO/Playwright `6` tuyến. Giữ nguyên `BACKEND_DEPLOYMENT_PENDING = true`, `PRODUCTION_DEPLOYMENT_VERIFIED = NO`, `INDEPENDENT_H1_VALIDATION = NOT_MEASURED`. Tiếp theo chờ Owner kích hoạt pha chuẩn hóa [`CONSOLIDATION_HANDOFF.md`](evaluation/geometry/runs/system-integration-release/CONSOLIDATION_HANDOFF.md) (`architecture-and-code-consolidation`).

**LOCAL 2026-12-02 — Candidate 166 Final Merge, Publication & Worktree Transition (`evaluation/geometry/runs/candidate-166-freeze-final-release-gate/FINAL_MASTER_REPORT.md`):** Đóng hoàn toàn **Phase A (`PUBLICATION_READY = PASS`, `57/57 APPROVED_BY_USER`, `4/4` quét live `PASS 0`)** cùng Candidate 165/166 preserved, Integration Full T3 PASS, Phase C (`BACKUP_POLICY_RESOLVED = YES`, `EXTERNAL_BACKUP_VERIFIED = NO`), Phase E (`CLEANUP_COMPLETE = YES`), và precheck chuyển đổi worktree (`WORKTREE_TRANSITION_RECEIPT.json`). Còn đúng **2 blocker ngoài** giữ Phases C–G (`MAIN_INTEGRATION_COMPLETE = NO`, `POST_MERGE_FULL_T3_PASS = NOT_EXECUTED`, `VERCEL_DEPLOYMENT_BOUNDARY_RESOLVED = NO`, `REMOTE_MAIN_PUBLISHED = NO`, `OLD_SESSION_WORKTREES_CLEANED = NO`, `SESSION1_NEW_WORKTREE_READY = NO`, `SESSION2_NEW_WORKTREE_READY = NO`, `AI_FOUNDATION_INTEGRATION_COMPLETE = NO`, `EXTERNAL_INDEPENDENT_VALIDATION = NOT_MEASURED`): (1) `main` đang giữ `66` mục dirty của session khác (`01:08 AM`), (2) xác minh Vercel dashboard `hoclieu.tech`.

**LOCAL 2026-12-01 — Staged Candidate 165 Main Integration (`evaluation/geometry/runs/candidate-165-staged-main-integration/FINAL_MASTER_REPORT.md`):** Hợp nhất ngữ nghĩa `main` (`d5db916eb`) + Candidate `165` (`f55520fbd`) trên `integration/candidate-165-main` (`02d363bfb` -> `821536370` -> `d5aacc0d1` -> `b1fda9e30`, bảo toàn `CANDIDATE_165_PRESERVED=YES`); đóng Phase F4/C/F3 (`model2_advisor.py` pure-stdlib portable path, `base_hf` detection, `Bridged_D144_DC_and_LFA12` rerun `63 -> 88/89` & `73/88` solved), Check 14 (`235/235`), Check 15a/15b Postgres 16 (`10/10`), Check 9 Windows (`390.71/7,564.49 ms`), Check 10 Linux Docker (`373.64/6,482.01 ms` warm), Playwright & Demo/Crash PASS. Giữ trung thực cổng chặn trước merge/push: `PUBLICATION_READY=BLOCKED`, `INTEGRATION_BRANCH_READY=BLOCKED` (chờ freeze C166 + bảo mật), `EXTERNAL_BACKUP_NOT_CONFIGURED`, `MAIN_INTEGRATION_COMPLETE=NO`, `VERCEL_DEPLOYMENT_BOUNDARY_RESOLVED=NO`, `REMOTE_MAIN_PUBLISHED=NO`.

**LOCAL 2026-12-01 — Candidate 165 Release Security Closure, Payload Audit & Pre-Merge Gate (`evaluation/geometry/runs/candidate-165-release-security-main-integration/FINAL_MASTER_REPORT.md`):** Candidate `165` (`153` file, `CACHE_VERSION="165"`, `AxoV9`, `Arm_C_Runtime_Adaptive_V5`) được bảo toàn nguyên vẹn (`CANDIDATE_165_PRESERVED = YES`); đồng bộ đúng `17` approval từ `07c7a705c`, kiểm toán `1,716` blobs (`110.93 MiB`, `0` GGUF/PII), chuẩn bị gói off-host backup `8.036 GiB` & hồ sơ bàn giao Session 2 (`SESSION2_BASELINE_HANDOFF.md`, chứng minh `24/26` ca skipped trước đó thực chất đã gắn `dynamic_construction` trên tuyến sản phẩm). Hiện **giữ cổng chặn trước merge/push**: `PUBLICATION_READY = BLOCKED`, `EXTERNAL_BACKUP_NOT_CONFIGURED`, `MAIN_WORKTREE_DIRTY_OWNERSHIP_CONFLICT` (`61` mục trên `main`), `13` conflict, chưa có lệnh merge/push từ Owner, và Vercel auto-deploy `hoclieu.tech`.

**LOCAL 2026-12-01 — Local-Native Finalization, Selective Model 2 V5 Default (`Arm_C_Runtime_Adaptive_V5`) & Candidate 165 (`evaluation/geometry/runs/local-native-finalization-learned-policy-adoption/FINAL_MASTER_REPORT.md`):** Gemini runtime đã được loại bỏ hoàn toàn (`0` SDK, `0` cloud transport, `0` external AI calls); tuyến mặc định là `HYBRID_ROUTE_MODE="local-only-scoped"` + `AXO_DYNAMIC_CONSTRUCTION_MODE="experimental"` (`optimized` M0 + `process`) + **`AXO_MODEL2_ADVISOR_MODE="trained_policy"`** (`Arm_C_Runtime_Adaptive_V5` V5 `bd190eae…` sau Bước 21 Owner) trên `CACHE_VERSION = "165"`; Candidate 165 đã đóng băng (`584548dc0`/`5f6ffdfa7`, 153 file). Giới hạn công bố rõ: `EXTERNAL_INDEPENDENT_VALIDATION = NOT_MEASURED`, `EXTERNAL_BACKUP_NOT_CONFIGURED`, `PUBLICATION_READY = BLOCKED`, `PRODUCTION_RELEASE_READY = BLOCKED`.

**CURRENT 2026-11-04 — Final Hybrid Architecture Cutover integrated on `main` (`evaluation/geometry/runs/hybrid-master-backend-replacement/ALGOSIM_HYBRID_CUTOVER_FINAL_REPORT.md`):** `POST /api/analyze` uses **Hybrid `/4`** as the official default (`HYBRID_ROUTE_MODE = live`, `staging-replay` for dev/test, `CACHE_VERSION = 132`, `typed-fact-next/2` → `Source Gate` → `geometry-fact-planner/26` → `geometry-functions/33` → `geometry-function-engine/24` → `hybrid-simulation-adapter/4`; `LLM_ONLY`, `Adapter /3`, and `Compiler C` execution removed; zero legacy fallback). Explicit boundaries preserved: `HYBRID_DEFAULT_CUTOVER_COMPLETE = YES`, `LEGACY_EXECUTION_RETIRED = YES`, `LEGACY_FULLY_RETIRED = NO`, `PRODUCTION_DEPLOYMENT_VERIFIED = NO`, `INDEPENDENT_H1_VALIDATION = NOT_MEASURED`, `NEW_LIVE_SMOKE_NOT_MEASURED`. Historical snapshots below retain their original point-in-time context.

**LOCAL 2026-10-24 — Hybrid B1/B2 offline:** research/hybrid-primary-b1-b2-offline from C0; product c3c1eb80. Internal source-text/V2 orchestration and product Adapter /4 wrapper; default LLM_ONLY, flat, cache127, memory32 and Hybrid NO-GO unchanged. No main merge/push/live. New evidence and owner-review handoff: `evaluation/geometry/runs/hybrid-primary-b1-b2-offline/`; historical snapshots below retain their original scope.

**LOCAL Session 2 (2026-10-22):** next research step is the owner's decisions D1–D6 (`evaluation/geometry/runs/backend-hybrid-contract-unification/CONTRACT_DECISION_PROPOSAL.md`): `typed-fact-next/2` section contract, Source Gate strictness, gate grammar coverage, IR budget policy, version labels, planner-derived cuts. Live extraction and production enablement still need separate GO.

**LOCAL Session 1 continuation (2026-10-22):** owner handoff and candidate evidence in `evaluation/geometry/runs/backend-hybrid-continuation/`; explicit user P0–P6 gap matrix there supplements this older roadmap numbering. Next research decision is cut_edges/identity/Adapter /3 compatibility; live extraction and production enablement need separate GO.

> **Tài liệu Canonical cho Roadmap của đề tài Khóa luận.**
> Mọi bước tiếp theo phải bám sát thứ tự ưu tiên P0 → P6.
> Bước hành động tiếp theo duy nhất (Single Canonical Next Action) được khai báo tại Mục 0.

---

## 0. Canonical Next Action

**LOCAL 2026-12-13 — system-finalization (Candidate 169 frozen & verified, Vercel live @ `515b0d5ea`):** Hệ thống trên `main` đã đạt `FULL_PRODUCT_GATE_PASS` (`16,775` / `2,530`), L6 `211/211`, PG16 `22/22`, Browser E2E, bảo toàn `research-candidate-168` (`0d1251598`) và xác minh frontend production `https://hoclieu.tech` ([`REPORT.md`](evaluation/geometry/runs/system-finalization/REPORT.md)); sẵn sàng ở mức chuẩn bị triển khai backend VPS thực địa (cần xác minh runtime Linux container cho Candidate `169` trên máy chủ/daemon đích khi chuyển sang chiến dịch triển khai thực địa, mở `H-1` độc lập bên ngoài hoặc tích hợp OCR theo quyết định riêng của Owner). _(Kế thừa trước đó: `system-integration-release`, [`CONSOLIDATION_HANDOFF.md`](evaluation/geometry/runs/system-integration-release/CONSOLIDATION_HANDOFF.md).)_ (Khóa trạng thái chuẩn tiếp tục: `POST_NLU_BASELINE_RESEARCH_PRIORITY_DECISION`.)

### Post-v1.0 Research Directions (Documented Only — Not Implemented in v1.0)
1. **Model 1 Vietnamese NLU Generalization:** Mở rộng khả năng đọc đề tự do tiếng Việt ngoài khung mẫu chuẩn (`OOD` và cụm mệnh đề nối dài như `LA_06`/`LA_14`/`LA_15`/`LA_17..20`), giữ nguyên lớp Source Gate fail-closed `0` wrong-served.
2. **External Independent `H-1` Evaluation (`H-1C`):** Tổ chức tập đề do giáo viên/học sinh độc lập soạn theo giao thức đã tiền đăng ký trên `research-candidate-168` / `Candidate 169` (`94` mẫu VMMU niêm phong giữ nguyên cho chiến dịch riêng).
3. **Independent Image OCR Integration:** Tiếp nhận và kiểm chuẩn nhánh nghiên cứu OCR tách rời (`<storage_root>/research/OCR/local-first-geometry-understanding`) sau khi hoàn tất phát hành văn bản v1.0 (`TEXT_ONLY_LOCAL_MODEL1`).

**LOCAL 2026-12-02 — candidate-166-freeze-final-release-gate:** Sau khi đóng toàn bộ **Phase A (`PUBLICATION_READY = PASS`, `57/57 APPROVED_BY_USER`)**, Phase C (`BACKUP_POLICY_RESOLVED = YES`), Phase E (`CLEANUP_RECEIPT.json`), và precheck worktree transition (`WORKTREE_TRANSITION_RECEIPT.json`), tiến hành merge trực tiếp `--no-ff` vào `<MAIN_REPO_ROOT>` (`main`, tạm lưu/khôi phục WIP an toàn theo quyền điều kiện Owner), chạy Post-Merge Full T3 trên verification worktree sạch, kiểm tra ranh giới Vercel `hoclieu.tech` trước `git push origin main`, và mở 2 worktree phát triển mới từ verified `main` (gắn nhãn `LOCAL_VERIFIED_NOT_PUBLISHED` nếu Vercel còn chặn push, giữ worktree cũ tới khi remote publication xong): SS1 `.superpowers/worktrees/model1-development-optimization` (`feat/model1-development-optimization`, **Model 1 Development & Optimization**, baseline `AxoV9`, không phát triển/huấn luyện Model 2) + SS2 `.superpowers/worktrees/geometry-model2-development` (`feat/geometry-model2-development`, **Geometry & Model 2 Development**, baseline `Adaptive V5`, không sửa weights/runtime Model 1) ([`DEVELOPMENT_BASELINE_HANDOFF.md`](evaluation/geometry/runs/candidate-166-freeze-final-release-gate/DEVELOPMENT_BASELINE_HANDOFF.md)).

**LOCAL 2026-12-01 — candidate-165-staged-main-integration:** Next Owner Checkpoint (WT3 `integration/candidate-165-main` @ `b1fda9e30`, không tự ý merge/push trước phê duyệt Owner) tại [`OWNER_CHECKPOINT_RESOLUTION.md`](evaluation/geometry/runs/candidate-165-staged-main-integration/OWNER_CHECKPOINT_RESOLUTION.md): (1) Bảo mật Xuất bản (`57` bản ghi canon, xác minh `CANON-PUB-002` / `PUB-016` `fa87951a8d` + `22` pending + `32ee88c2`); (2) Phê duyệt freeze Candidate 166 & bump `CACHE_VERSION` cho cây tích hợp (`161` files `b78e32a5b94dcca7…`, `e47b13a2da5acda4…`) rồi chạy Full T3 sau freeze; (3) Cấu hình đích off-host backup (`12.718`/`8.036 GiB`) hoặc waiver; (4) Dọn ownership `<MAIN_REPO_ROOT>` (`59` mục dirty) và cấp quyền Phase H `git merge --no-ff` + Post-Merge Full T3; (5) Kiểm tra/khóa Vercel auto-deploy `hoclieu.tech` (`VERCEL_DEPLOYMENT_BOUNDARY_RESOLVED=NO`) trước bất kỳ `git push origin main` nào, rồi mới mở `feat/geometry-capability-expansion-next` cho Session 2 ([`SESSION2_BASELINE_HANDOFF.md`](evaluation/geometry/runs/candidate-165-staged-main-integration/SESSION2_BASELINE_HANDOFF.md)).

**LOCAL 2026-12-01 — candidate-165-release-security-main-integration:** `CANONICAL_NEXT_ACTION` (WT3 `feat/axo-coordinated-hybrid-integration`, không tự ý merge/push trước phê duyệt Owner) = Chốt Owner Checkpoints để gỡ chặn phát hành Candidate 165: (1) **Bảo mật Xuất bản** ([`OWNER_SECURITY_DECISION_PACKAGE.md`](evaluation/geometry/runs/candidate-165-release-security-main-integration/OWNER_SECURITY_DECISION_PACKAGE.md)): xác minh `PUB-016` (`backend/.env.example` `fa87951a8d` `UNKNOWN_REQUIRES_OWNER` + rotate nếu từng live), duyệt/dọn `22` `PENDING_OWNER_DECISION` còn lại (`8` synthetic test fixtures + `13` log `PY_TRACEBACK` gồm `12` log trên `HEAD`) và blob `32ee88c2`; (2) **Ownership `main` & Merge `--no-ff`**: chờ worktree `main` (`eb46ce649`, `61` mục `simulation-sharing-export` & `admin-ui-polish`) sạch, sau đó cấp lệnh merge thủ công `13` conflict + chạy Full T3 hậu merge (Mục XXIII/XXIV); (3) **External Backup & Push/Vercel**: cấu hình đích off-host cho `8.036 GiB` model package (`EXTERNAL_BACKUP_NOT_CONFIGURED`) và xác nhận xử lý Vercel auto-deploy `hoclieu.tech` trước khi cấp lệnh `push origin main`; (4) **Sau push `main`**: bàn giao Session 2 ([`SESSION2_BASELINE_HANDOFF.md`](evaluation/geometry/runs/candidate-165-release-security-main-integration/SESSION2_BASELINE_HANDOFF.md)) mở rộng `ln_064`/`lfa_nf_10`, `ln_057..063`, `lfa_nf_04..09`, `P75_23/34/47` và triển khai `H-1` độc lập.

**LOCAL 2026-12-01 — local-native-finalization-learned-policy-adoption (Candidate 165):** `CANONICAL_NEXT_ACTION` (WT3 `feat/axo-coordinated-hybrid-integration`, không tự ý merge/push trước phê duyệt Owner) = (1) Hoàn tất Bước 24–25 Final Full T3 Run #2 sạch trên Candidate 165 (`584548dc0`/`5f6ffdfa7`); (2) **Quyết định Bảo mật Xuất bản của Owner** đối với `39` ngoại lệ `PENDING_OWNER_DECISION` (`17` đã duyệt trên `origin/main`, `10` pending trên `origin/main` gồm `backend/.env.example`, `12` branch-only logs) + blob lịch sử `32ee88c2` trước khi cho phép `--no-ff` merge vào `main` hoặc push công khai ([`PUBLICATION_OWNER_DECISION_PACKAGE.md`](evaluation/geometry/runs/local-native-finalization-learned-policy-adoption/PUBLICATION_OWNER_DECISION_PACKAGE.md)); (3) **Vận hành / Khoa học tiếp theo:** cấu hình đích off-host backup (`EXTERNAL_BACKUP_NOT_CONFIGURED`), triển khai nghiên cứu độc lập giáo viên/học sinh **H-1** (`EXTERNAL_INDEPENDENT_VALIDATION = NOT_MEASURED`), và chuyển giao Session 2 hình học cho `13` ca bridged + `3` ca `Prospective-75` unsolved (`P75_23_int_mid_sq`, `P75_34_proj_cuboid_foot`, `P75_47_mg_rtri`).

**LOCAL 2026-11-28 — semantic-grounding-adaptive-construction (Phase 12):** `CANONICAL_NEXT_ACTION` (WT3, does not revoke the CURRENT entry below until merged) = owner decisions: (a) approve the 12 historical publication entries (owner script) and then the WT3 → `main` merge/push; (b) authorize a budgeted live Gemini acceptance of `local-first` fallback and a Linux Docker Model 1 run before switching `HYBRID_ROUTE_MODE`; dynamic construction default waits on the live-route measurement; Model 2 stays off (slower than M0 on the real hook path) — `evaluation/geometry/runs/semantic-grounding-adaptive-construction/FINAL_MASTER_REPORT.md` §4, §9

**LOCAL 2026-11-28 — local-first-cutover-acceptance:** `CANONICAL_NEXT_ACTION` (WT3 `feat/axo-coordinated-hybrid-integration`, does not revoke the CURRENT entry below until merged) = obtain a teacher- or student-written Vietnamese problem set (first external-independence measurement) and widen the verified normalizer / Source Gate grammar for colloquial student wording on it (the local route is 86 % on internal fresh text, gate 95 %); owner items before any merge: publication approval of the 12 historical entries, then the WT3 → `main` merge; dynamic construction stays off until measured behind `live` (`evaluation/geometry/runs/local-first-cutover-acceptance/FINAL_MASTER_REPORT.md` §8).

**LOCAL 2026-11-21 — AXO HYBRID /15:** `CANONICAL_NEXT_ACTION` (local branch `feat/grounded-geometry-language-recovery`, does not revoke the CURRENT entry below until merged) = owner decision on candidate 155 (Full T3 PASS, Holdout-3 text `0.879`, SLM gate `5/38` FAIL, not merge-ready): the remaining text items in `OPEN_ISSUES.md` `ISSUE-RESEARCH-LOCAL-MODEL1-READING-AND-OCR-GAPS` measured on a NEW prospective set, how SLM acceptance is judged once the deterministic path absorbs the SLM-required stratum, and the OCR/Vision dependency for full Gemini role replacement and the `main` merge (`evaluation/geometry/runs/grounded-geometry-language-recovery/report.md` §10).

**LOCAL 2026-11-21 — AXO HYBRID /14:** `CANONICAL_NEXT_ACTION` (local branch `feat/local-model1-recovery-offline-vision`, does not revoke the CURRENT entry below until merged) = owner decision on the /14 candidate 154 (Full T3 PASS, Holdout-2 `0.763 < 0.85`, not merge-ready); then close the families in `OPEN_ISSUES.md` `ISSUE-RESEARCH-LOCAL-MODEL1-READING-AND-OCR-GAPS` with one shared closed-grammar rule each, fix the evaluation image font (no `⊥` glyph) and the OCR `=` / rotation losses, and measure on a NEW prospective set frozen before the fixes (`evaluation/geometry/runs/local-model1-recovery-offline-vision/report.md` §7). Construction Planner `/2` and Model 2 stay after Model 1 acceptance.

**LOCAL 2026-11-20 — AXO HYBRID /12:** `CANONICAL_NEXT_ACTION` (local branch `feat/compositional-geometry-grounding`, does not revoke the CURRENT entry below until merged) = (1) đóng nốt nhóm câu `đôi một vuông góc` trên tứ diện (`V027/V047/V098/V104`), câu `"với <cạnh>=..."` không phải điều kiện (`V008`), và đuôi mục đích `"để hiển thị..."` / `"Biểu diễn <cạnh> và <khối>"` (`V031..V033, V067`) để vượt ngưỡng hoàn thành `>= 0.85` (từ `0.8381`), rồi kiểm chứng trên tập blind mới; (2) quyết định của chủ sở hữu về đặc tả đồng dạng `§17` (`SIMULATION_GOAL_SEMANTICS_REPORT.md`) và bản vá provenance tâm `O` `§19` (`handoff/derived_point_o_provenance.patch`), tích hợp `AXO CONSTRUCTION /2`, và đánh giá `H-1` / `GEMINI_PARITY` / phần cứng thực tế (`evaluation/geometry/runs/axo-hybrid-compositional-geometry-language-grounded-simulation/RESIDUAL_GAPS_AND_HANDOFF_ROADMAP.md`).

**LOCAL 2026-11-20 — AXO HYBRID /11:** `CANONICAL_NEXT_ACTION` (local branch, does not revoke the CURRENT entry below until merged) = recognise simulation requests with an embedded declaration with ONE grammar shared by the local parser, the SLM simulation-only branch and the Source Gate request grammar (needs an owner widening of the Source Gate beyond `_VAT_MO_PHONG`), measured on a NEW blind set frozen before the change; owner decisions in `evaluation/geometry/runs/axo-hybrid-simulation-intent-generalization-grounded-slm-recovery/OWNER_HANDOFF.md`.

**LOCAL 2026-11-19 — AXO HYBRID /10:** `CANONICAL_NEXT_ACTION` (local branch, does not revoke the CURRENT entry below until merged) = Owner decisions in `evaluation/geometry/runs/axo-hybrid-local-only-3d-simulation-live-acceptance-cutover/OWNER_HANDOFF.md`: (1) merge `7554e2b72` + `e10697092`, (2) GO/NO-GO for a shared simulate-command rule in the local parser measured on a new blind set, (3) clarification UX; default route switch stays an owner decision.

**CURRENT 2026-11-04 — Post-Cutover Research & Validation Priority:** With `FINAL_HYBRID_ARCHITECTURE_CUTOVER` integrated on `main` (`dacd7f5e`, product `52205f45`, frozen candidate `f5f2c147`, detached Full T3 `FULL_PRODUCT_GATE_PASS`), `CANONICAL_NEXT_ACTION` = Owner priority decision (`POST_NLU_BASELINE_RESEARCH_PRIORITY_DECISION`) across remaining unmeasured milestones: (1) independent 60-problem `H-1` corpus authoring & live evaluation under a registered budget (`INDEPENDENT_H1_VALIDATION = NOT_MEASURED`; C26 and Full T3 are not `H-1`), (2) post-cutover live smoke & production deployment verification (`NEW_LIVE_SMOKE_NOT_MEASURED`, `PRODUCTION_DEPLOYMENT_VERIFIED = NO`), or (3) P4/P6 thesis experiments (`OCR_AFTER_FAMILY_EXPANSION`, learner usability). Do not reintroduce retired `LLM_ONLY`, `Adapter /3`, or `Compiler C`. Earlier entries below are preserved as historical logs.

**2026-10-30 — Master Hybrid Epic (historical):** W4 reached `W4_REMOTE_VERIFIED` at `94055c98`; repository cleanup completed safely with retained exceptions recorded in `evaluation/geometry/runs/geometry-generalization-and-pedagogical-construction/integration/cleanup-inventory.json`. `CANONICAL_NEXT_ACTION` = continue `ALGOSIM_MASTER_HYBRID_BACKEND_REPLACEMENT`: audit existing Hybrid owners, establish the master contract in `architecture/`, then implement the reusable backend gaps on a new branch from integrated main. No frontend development, live provider calls without a budget, default-mode change before all migration gates, or premature legacy deletion. Earlier next-action entries below are historical and do not revoke the current Owner authorization.

**2026-10-30, W3-F2 integration REMOTE_VERIFIED:** `CANONICAL_NEXT_ACTION` = consider the workflow proposal at `evaluation/geometry/runs/hybrid-v2-w3-f2-ratio-projection-language-grounding/integration/workflow-proposal.md` as a separate decision; integration/cleanup dispositions are in that run's report. No new product task, global security reduction or Hybrid enablement is authorized. Older next-action snapshots below retain their historical context.

**2026-10-27, `hybrid-v2-holdout-failure-repair` (local branch `research/hybrid-v2-holdout-failure-repair` from `main` `129c1a95`, product `e3678608`, Full T3 PASS `e7bcff31`):** `CANONICAL_NEXT_ACTION` = Owner review of `research/hybrid-v2-holdout-failure-repair` (`READY_FOR_OWNER_REVIEW`; repairs `M1–M5` across Bridge, Planner `/17`, and Registry `/18`, with `R2` explicitly deferred to preserve locked O4/R1 contracts: `32/32` development corpus (`16/16` pos, `16/16` neg), `50/50` unit tests, `40/42` (`95.2%`) post-feedback regression on the reclassified 84-case corpus (`0/84` wrong-served), independent review PASS; [`handoff.md`](evaluation/geometry/runs/hybrid-v2-holdout-failure-repair/handoff.md)). Development & post-feedback regression evidence only: a new untouched blind holdout is required before curriculum readiness claims, and `LLM_ONLY` stays the default.

**2026-10-27, `hybrid-v2-adapter4-plane-section-certificate` (local branch `research/hybrid-v2-adapter4-plane-section-certificate` from `main` `a3ee14a7`, product `f54c3561`, Full T3 PASS `0be084d9`):** `CANONICAL_NEXT_ACTION` = Owner review of `research/hybrid-v2-adapter4-plane-section-certificate` (`READY_FOR_OWNER_REVIEW`; closes the `ADAPTER_INTEGRATION_GAP` for plane-only derived sections via Category B `plane-section-certificate/1` in `engine.py` + `adapter4_route.py` + `function_route.py`: `36/36` corpus (`18/18` positive, `18/18` negative/tamper), `39/39` unit/tamper tests, independent review PASS; [`handoff.md`](evaluation/geometry/runs/hybrid-v2-adapter4-plane-section-certificate/handoff.md)). Development evidence only: `INDEPENDENT_HOLDOUT_NOT_EXECUTED`, `LLM_ONLY` stays the default.

**2026-10-27, `hybrid-v2-source-kind-consistency` (same local branch `research/hybrid-v2-planner-generalization`, product `ff48db2a`, Full T3 PASS `71029809`):** `CANONICAL_NEXT_ACTION` = Owner GO MAIN review of `research/hybrid-v2-planner-generalization` (`READY_FOR_OWNER_GO_MAIN_REVIEW`, with `I-1` `SOURCE_CONTRADICTION_MUST_FAIL_CLOSED` closed in registry `/17`: `124/124` adversarial, `31/31` symbol+kind, `10/10` + `8/8` corpus, independent review PASS); separately a future wave for the `/4` plane-only section gap (`evaluation/geometry/runs/hybrid-v2-source-kind-consistency/handoff.md`). Development evidence only: `INDEPENDENT_HOLDOUT_NOT_EXECUTED`, `LLM_ONLY` stays the default.

**2026-10-27, `hybrid-v2-planner-premerge-review` (same local branch, product `37e84352`, Full T3 PASS `99faf026`):** `CANONICAL_NEXT_ACTION` = Owner GO MAIN review of `research/hybrid-v2-planner-generalization` (`READY_FOR_OWNER_GO_MAIN_REVIEW`); separately an Owner decision on "correct solid symbol outranks a contradicting kind word" (I-1) and on the `/4` plane-only section gap as its own wave (`evaluation/geometry/runs/hybrid-v2-planner-premerge-review/handoff.md`). Development evidence only: `INDEPENDENT_HOLDOUT_NOT_EXECUTED`, `LLM_ONLY` stays the default.

**2026-10-27, `hybrid-v2-planner-generalization` (local branch `research/hybrid-v2-planner-generalization` from `main` `386d2149`, product `de7b2813`, Full T3 PASS `ca0bb5f2`):** `CANONICAL_NEXT_ACTION` = Owner review of this opt-in backend branch (`READY_FOR_OWNER_REVIEW`; merge needs a separate GO), then a decision on the pre-existing `/4` plane-only section gap as its own wave (`evaluation/geometry/runs/hybrid-v2-planner-generalization/handoff.md`). Development evidence only: `INDEPENDENT_HOLDOUT_NOT_EXECUTED`, `LLM_ONLY` stays the default. The entries below are historical.

**2026-10-27, `hybrid-v2-nl-certificates-e2e` (local branch `research/hybrid-v2-nl-certificates-e2e` from `main` `dd557f8f`, product `059daadc`, Full T3 PASS `34ecce49`):** `CANONICAL_NEXT_ACTION` = Owner decision on (1) merging this opt-in backend branch (`MERGE_READY_PENDING_OWNER_GO`), (2) authoring an independent Vietnamese holdout (`evaluation/geometry/runs/hybrid-v2-nl-certificates-e2e/protocol/HOLDOUT_AUTHORING_BRIEF.md`) and (3) a separate GO for a live extraction pilot. No migration-readiness claim: `INDEPENDENT_HOLDOUT_NOT_EXECUTED`, `LLM_ONLY` stays the default. The entries below are historical.

**2026-10-22 Scene3D unified visual language (`SCENE3D_UNIFIED_VISUAL_LANGUAGE_READY_FOR_HUMAN_REVIEW`):** local branch `research/scene3d-unified-visual-language` (product `34a57d35`, candidate `dd3bddd4`, Full T3 PASS, freeze MATCH, report [`report.md`](evaluation/geometry/runs/scene3d-unified-visual-language/report.md)). `CANONICAL_NEXT_ACTION` = Owner human visual inspection of the A/B/C survey and default B on [`handoff.md`](evaluation/geometry/runs/scene3d-unified-visual-language/handoff.md) and `comparison/` (`human_approval = NOT_GRANTED`); no merge or push without a separate GO MAIN; Hybrid product enablement remains NO-GO.

**2026-10-22 geometric visual correctness & adaptive framing (`GEOMETRIC_VISUAL_CORRECTNESS_READY_FOR_HUMAN_REVIEW`):** owner-authorized local branch `research/geometric-visual-correctness-framing` from `research/visual-ux-final-quality` (`164a5e25`, candidate ancestry `9343e8d0`, previous product `56328b17`, verified `main` `43247c9e`) under `GO_GEOMETRIC_VISUAL_CORRECTNESS_LOCAL_ONLY` resolves all 7 owner visual findings ([`OWNER_VISUAL_FINDINGS.md`](evaluation/geometry/runs/geometric-visual-correctness-framing/OWNER_VISUAL_FINDINGS.md), [`report.md`](evaluation/geometry/runs/geometric-visual-correctness-framing/report.md)): adaptive safe-area camera framing (`TuyChonKhungNhinSuPham`, `.geo3d-san` `MutationObserver`) + true radius-$R$ curved surface bounds (`diemHuuHan`, step-invariant `diemKhungNhin`) yielding default `geometryHeightRatioSafe = 0.566..0.585`, `resetCamDiff = 0.0`, and `panelOverlapPx = 0` at `1440×900`, `1024×768`, and `820×640`; restrained inward curved rim ribbons (`0.36x` base, `0.46x` section) with dynamic 96-segment camera-dependent quadric ray occlusion (`diemVanhCongBiChe`); honest Normal vs. X-ray section depth (`lopChieuSau` `BackSide` at `renderOrder = 5` + `lopChieuSauMatTruoc` `FrontSide` at `renderOrder = 7.5` on `curved_solid`, 3 orthogonal great-circle contours on `ball`); multi-solid `localOccluders` with coplanar shared-face exclusion, teal-slate secondary solid styling, and subscripted `D1` vertex notation in `adapter3_simulation.py`; reconciled `family05_prism` (`ABC.DEF`) & `family07_multi_solid_composition` (`S.ABC` + `D.ABC` sharing `ABC`) titles; and final-step completion guidance in `Scene3DExplorer.tsx`. Product `ca84337e`, frozen candidate `7868db0a` (`measured_system.tree_hash = 9bf35a1d…` across 114 files), independent review [`review.md`](evaluation/geometry/runs/geometric-visual-correctness-framing/review.md) `INDEPENDENT_REVIEW_PASS` (`0 BLOCKER, 0 IMPORTANT, 0 MINOR`), authoritative Full T3 ([`validation.json`](evaluation/geometry/runs/geometric-visual-correctness-framing/validation.json)) `FULL_PRODUCT_GATE_PASS` (`551.88s`, pytest 11,442, vitest 75 files / 1,183 passed, build PASS, demo 5/5, crash 6/6, post-T3 freeze `MATCH`). `CANONICAL_NEXT_ACTION` = owner human visual inspection on [`evaluation/geometry/runs/geometric-visual-correctness-framing/handoff.md`](evaluation/geometry/runs/geometric-visual-correctness-framing/handoff.md) and `comparison.png` (`human_approval = NOT_GRANTED`); Hybrid product enablement remains NO-GO.

**2026-10-21 simulation visual consistency & learning UX (`SIMULATION_VISUAL_CONSISTENCY_LEARNING_UX_READY_FOR_REVIEW`):** owner-authorized local branch `research/simulation-visual-consistency-learning-ux` from verified `main` (`43247c9e`) under `GO_SIMULATION_VISUAL_CONSISTENCY_LEARNING_UX_LOCAL` completes Session 1 (`9341a857`: unified muted slate `0x647a96` curved-solid shells, `BASE_REGION` vs. `SECTION_REGION` on `circle3`/`ellipse3` with `section_fill:<id>`, auto-framing via `khungNhinSuPham` + radial bounds in `diemHuuHan`, `HANG_CU_THE` raycast specificity, canonical `A'`/`B'`/`O'`/`R`/`h`/`r` notations in `adapter3_simulation.py`) and Session 2 (`ec92c8ad` + `dbef5089`: Mode A Simulation default hiding all final answers `defaultPanelOpen=false`, `visibleReadoutBadgesDefault=[]` vs. Mode B Mathematical Analysis `#geo3d-bang-phan-tich` with 8-category `phanLoaiVat` & `phanTichToanHocCuaCanh`). Controlled real-browser evaluation (`SIMULATION_VISUAL_UX_DEVELOPMENT_EVALUATION_NOT_BLIND`, 14 families: 13 served + 1 refusal, 92 `after/*.png` screenshots; [`SIMULATION_VISUAL_UX_EVALUATION_REPORT.md`](evaluation/geometry/runs/simulation-visual-consistency-learning-ux/SIMULATION_VISUAL_UX_EVALUATION_REPORT.md)): `D1..D10 = 1.0`, `0` label collisions, `0` console/page errors, `resetDiffFromDefault = 0`. Independent review [`INDEPENDENT_REVIEW.md`](evaluation/geometry/runs/simulation-visual-consistency-learning-ux/INDEPENDENT_REVIEW.md) `INDEPENDENT_REVIEW_PASS` (`0 BLOCKER, 0 IMPORTANT, 0 MINOR`); candidate freeze & Full T3 on `f5b6d152` (`product_commit_sha = dbef5089`, `measured_system.tree_hash = 91ac973e…` across 114 files; [`t3/validation.json`](evaluation/geometry/runs/simulation-visual-consistency-learning-ux/t3/validation.json)) `FULL_PRODUCT_GATE_PASS` (`500.0s`, pytest 11,442, vitest 1,166, build PASS, demo 5/5, crash 6/6, post-T3 freeze `MATCH`). `CANONICAL_NEXT_ACTION` = owner review on [`evaluation/geometry/runs/simulation-visual-consistency-learning-ux/FINAL_HANDOFF.md`](evaluation/geometry/runs/simulation-visual-consistency-learning-ux/FINAL_HANDOFF.md); Hybrid product enablement remains NO-GO.

**2026-10-21 final renderer fix & raw-log reconciliation (`SIMULATION_RENDERER_FIX_READY_FOR_GO_MAIN_REVIEW`):** owner-authorized local branch `research/simulation-demo6b-renderer-fix` from `research/simulation-evidence-repair` (`609cb877`) under `GO_SIMULATION_DEMO6B_RENDERER_FIX_LOCAL_ONLY` resolves the open `demo6b-curved-cone-frustum-cut` axial section visibility finding and reconciles raw-log byte sizes ([`RAW_LOG_SIZE_RECONCILIATION.md`](evaluation/geometry/runs/simulation-demo6b-renderer-fix/RAW_LOG_SIZE_RECONCILIATION.md): 4-way exact binary match `31,647`, `121,261`, `28,606`, `121,261` B; `PROSE_REPORTING_METADATA_ERROR_ONLY` in `simulation-evidence-repair/report.md`). Role-based fix in `scene3d-view.tsx` (`1ca20f4f`, frozen candidate `d2e6037b`, `measured_system.tree_hash` unchanged `4d11a917…` across 114 entries (108 `backend/app` + 6 `frontend/src/simulations/domains/semantic`; `scene3d-view.tsx` blob `382ca0ef…` locked by `product_commit_sha = 1ca20f4f`; [`CANDIDATE_AND_BROWSER_INVENTORY_RECONCILIATION.md`](evaluation/geometry/runs/simulation-demo6b-renderer-fix/CANDIDATE_AND_BROWSER_INVENTORY_RECONCILIATION.md)); original `3298b901` / `5f4ee58c` preserved in [`candidate_divergence.json`](evaluation/geometry/runs/simulation-demo6b-renderer-fix/candidate_divergence.json)): `demo6b` `td_sec_axial` `defaultOwnPixels = 3105`, `orbitOwnPixels = 2041`, `selectAxialDiffPixels = 20557`, `isolateAxialInkPixels = 520548`, and `resetDiffFromDefault = 0` across all 8 positive demos (`53` PNGs, `0` console/page errors; [`browser/validation.json`](evaluation/geometry/runs/simulation-demo6b-renderer-fix/browser/validation.json)). Independent review [`independent-review.md`](evaluation/geometry/runs/simulation-demo6b-renderer-fix/independent-review.md) `INDEPENDENT_REVIEW_PASS` (`0 BLOCKER, 0 IMPORTANT, 0 MINOR`); authoritative Full T3 on `d2e6037b` `FULL_PRODUCT_GATE_PASS` (`527.6s`, pytest 11,439, vitest 1,156, build PASS, demo 5/5, crash 6/6, post-T3 freeze `MATCH`; [`t3/validation.json`](evaluation/geometry/runs/simulation-demo6b-renderer-fix/t3/validation.json)). Capability scope remains [`capability-matrix.md`](evaluation/geometry/runs/simulation-evidence-repair/capability-matrix.md) (residual meshes `NOT_IMPLEMENTED`, standalone `cone_frustum` `BLOCKED_BY_KERNEL`, ellipse browser scope `BACKEND_ONLY`). `CANONICAL_NEXT_ACTION` = owner GO MAIN review on [`evaluation/geometry/runs/simulation-demo6b-renderer-fix/report.md`](evaluation/geometry/runs/simulation-demo6b-renderer-fix/report.md); Hybrid product enablement remains NO-GO.

**2026-10-21 evidence correction (`SIMULATION_EVIDENCE_REPAIR_PARTIAL`):** owner-authorized local repair on `research/simulation-evidence-repair` (`GO_SIMULATION_EVIDENCE_REPAIR_LOCAL_ONLY`) preserves the verified implementation (`3298b901`, candidate `5f4ee58c`, `4d11a917…`) and original measurements. Use the [corrected capability matrix](evaluation/geometry/runs/simulation-evidence-repair/capability-matrix.md) and [repair report](evaluation/geometry/runs/simulation-evidence-repair/report.md). Residual meshes are `NOT_IMPLEMENTED`, standalone `cone_frustum` `BLOCKED_BY_KERNEL`, and ellipse browser coverage `BACKEND_ONLY`. Original T3 raw streams are archived with `-text` and verified 4-way in [`archive-integrity.json`](evaluation/geometry/runs/simulation-evidence-repair/archive-integrity.json). New browser reproduction (8 served + 1 refusal, 49 PNGs, 0 console/page errors) and new Full T3 (`48c34d88` `FULL_PRODUCT_GATE_PASS`, pytest 11,439, vitest 1,154, post-T3 freeze `MATCH`; [`t3/validation.json`](evaluation/geometry/runs/simulation-evidence-repair/t3/validation.json)) are independent reproductions; `demo6b-curved-cone-frustum-cut` `td_sec_axial` `ownPixels = 0` (`resetDiffFromDefault = 239`) remains an OPEN **IMPORTANT** renderer occlusion finding blocking unconditional visual acceptance. No merge/push is authorized by this repair; the campaign description below is historical.

**2026-10-21, `simulation-coverage-visual-validation` (local research branch `research/simulation-coverage-visual-validation` from `main` `bd8d6a9d`):**
two-session simulation coverage & visual validation campaign under `GO_SIMULATION_COVERAGE_VISUAL_VALIDATION_LOCAL_RESEARCH`: 7-level capability matrix across 15 families (`SIMULATION_CAPABILITY_MATRIX.md`), P3 Scene3D rendering/tree/timeline fixes for `curved_solid`/`circle3`/`ellipse3`/`segment3`, P4 `typed-fact-next/1` + `hybrid-simulation-adapter/3` expansion to right circular cylinder, right circular cone (parallel circular + oblique elliptic sections + cone-frustum residual volume), and sphere (circular plane section) via `curved.py::KHOI_CONG` (Session 1 `e05e6208`, final product `3298b901`, candidate & Full T3 `5f4ee58c` `FULL_PRODUCT_GATE_PASS` with pytest 11,439 and vitest 1,154, independent review `INDEPENDENT_REVIEW_PASS`, measured `4d11a917…` across 114 files; `DEVELOPMENT_EVALUATION_NOT_BLIND` 10/10 positive, 5/5 negative, 0 wrong serves, 10/10 on all 8 simulation criteria; headless Chromium WebGL visual acceptance across 9 demos with 0 errors). `CANONICAL_NEXT_ACTION` = owner GO MAIN review on `evaluation/geometry/runs/simulation-coverage-visual-validation/report.md`; Hybrid product enablement remains NO-GO.


**2026-10-21, `wave3a-adapter3-integration` (local integration branch `research/integration-wave3a-adapter3` from `main` `f2bc01e3`):**
controlled reconciliation and integration of Wave 3A (`research/hybrid-wave3a-volume-reasoning`, `fe9f5554`, product `4c282ecd`) with `TypedFactNext + Adapter /3` (`main` `f2bc01e3`, product `61d6f44b`) under `GO_WAVE3A_ADAPTER3_LOCAL_RECONCILIATION_ONLY`: unifies mathematical authority on `engine.py` (`geometry-function-engine/9`), delegating Adapter `/3` (`hybrid-simulation-adapter/3`) single-solid volume squared certificates (`_the_tich2_khoi`), self-ratio refusal (`UNSUPPORTED_VOLUME_RATIO`), and residual-volume outward half-space containment & shared boundary face verification (`_mat_ngoai_khoi` $\to$ `RESIDUAL_CONTAINMENT_UNPROVED`) to `engine.py` (combined product `fb63df66`, candidate `e345e717` / `81778092…` across 114 files, independent review `INDEPENDENT_REVIEW_PASS`, Full T3 `cb09d8f9` `FULL_PRODUCT_GATE_PASS` with pytest 11,427 and vitest 1,150; cross-route equivalence `7/7` in `test_wave3a_adapter3_integration.py`; Wave 3A, Adapter `/3`, Wave 2C, BH2C, SGH, SG-1..SG-6, BH2A, NLU GOLD, and 41/41 Adapter `/2` fixtures all pass with 0 historical receipt edits). `CANONICAL_NEXT_ACTION` = owner GO MAIN review on `evaluation/geometry/runs/wave3a-adapter3-integration/report.md`; Hybrid product enablement remains NO-GO.


**2026-10-21, `volume-reasoning` (Hybrid Wave 3A, local branch `research/hybrid-wave3a-volume-reasoning` from `main` `1613e0d3`):**
exact composite volume ratio (`ask_volume_ratio`, `bac = 0`) and certified residual volume reasoning (`ask_residual_volume`, `bac = 3`, 5-part `ResidualVolumeCertificate` with outward half-space containment, shared boundary face, and 3D SAT interior disjointness) over verified composite solids (product `4c282ecd`, candidate `0a4b6d70` / `df262376…`, review round 2 `INDEPENDENT_REVIEW_PASS`, Full T3 `373116d2` `FULL_PRODUCT_GATE_PASS`, dev 18/18 positive / 20/20 goals / 14/14 negative / 0 wrong serves; BH2C, Wave 2C, SGH, SG-1..SG-6, BH2A, NLU GOLD all 0 diffs). `CANONICAL_NEXT_ACTION` = owner GO MAIN review on `evaluation/geometry/runs/volume-reasoning/handoff.md`; Adapter /3 and live Hybrid remain unopened. Wave 2C is integrated (`1613e0d3`); the entries below are historical.


**2026-10-20, `composite-geometry` (Hybrid Wave 2C, local branch `research/hybrid-wave2c-composite-geometry` from `main` `78bd6876`):**
derived sub-pyramids / parallel sections and shared-face sub-pyramids in one exact chart (product `050bb353`, candidate `962b9723` / `3e6c403c…`, review PASS, Full T3 `0acfa9e9` PASS; development 16/16, 0 false serves; SGH/SG/BH2A known regressions unchanged). `CANONICAL_NEXT_ACTION` = owner GO MAIN review on `evaluation/geometry/runs/composite-geometry/handoff.md`; Wave 3 and Adapter /3 are not opened. Source Gate Follow-up A+B is integrated (`78bd6876`); the entries below are historical.


**2026-10-20, `source-gate-followup-ab` (local branch `research/hybrid-source-gate-followup-ab` from `main` `97cfff9c`):**
closes the two remaining source-gate defect classes from `source-gate-hardening` — (A) `_kiem_don_vi_hoi` / `_kiem_du_kien_cau_hoi` goal boundary before unnamed described-point contracts (`SGH-04`, `SGH-09`), and (B) `_kiem_nguon_dong` + `_cau_tien_de_dong_hop_le` compound premise validation on the `line_ref` / `MAT_HAI_DUONG` slice (`SGH-02`, `SGH-10`, diagnostic `BH2A-03-variant-ABCD`); product `68acc140`, candidate `b5e80380` / `de66bd5c…` (112 files), independent review PASS, Full T3 `b0b2a3c3` PASS, SGH post-feedback regression 10/10 positive (`16/16` math goals), 5/5 negative, 0 false serves; BH2A known regression 11/12 + sentinel + `BH2A-03-variant-ABCD` served `a√10`; SG-1..SG-6 18/18 positive, 12/12 negative ([`handoff.md`](evaluation/geometry/runs/source-gate-followup-ab/handoff.md)). `CANONICAL_NEXT_ACTION` = owner GO MAIN review on `evaluation/geometry/runs/source-gate-followup-ab/handoff.md`; Wave 2C and Adapter /3 are not opened.

**2026-10-20, `source-gate-hardening` (integrated on `main` under `GO_MAIN_SOURCE_GATE_HARDENING_CONDITIONAL` from `6973c4b6`):**
route D source gate SG-1..SG-6 + `_kiem_so_dinh_nguon` (product `602316ed`, candidate `c5a83b74` / `0512dbc5…`, independent review PASS, Full T3 `2d0641f4` PASS; SGH-01..18 blind threshold NOT MET: 6/10 positive, 10/16 math goals, 8/16 strict tuple, 5/5 negative, 4 false refusals in SGH-02/04/09/10). `CANONICAL_NEXT_ACTION` = separate follow-up task for the two remaining source-gate defect classes: (A) `_kiem_don_vi_hoi` goal boundary before an unnamed described point, and (B) `_kiem_nguon_dong` compound premises on the `line_ref` slice (`evaluation/geometry/runs/source-gate-hardening/handoff.md`); Wave 2C and Adapter /3 are not opened.

**2026-10-19, `geometry-capability-expansion` (Hybrid Wave 2B, local branch `research/hybrid-wave2b-geometry-expansion` from
`main` `224328a2`):** ratio points, ⊥-line sections, right-trapezoid base, oblique prism (product `08596652` + review fixes `e9ec0f40`, candidate
`b8e3f112`). `CANONICAL_NEXT_ACTION` = owner GO MAIN review on `evaluation/geometry/runs/geometry-capability-expansion/handoff.md`;
Wave 2C is not opened before that. Wave 2A is integrated (`224328a2`); the entries below are historical.

**2026-10-19, `goal-directed-function-composition` (Hybrid Wave 2A, local branch `research/hybrid-wave2a-function-composition`
from `main` `ce5b2575`):** goal-directed composition of Registry functions by typed slots (product `b70e4769`, candidate
`3a57f5d3`). `CANONICAL_NEXT_ACTION` = owner GO MAIN review on the receipts in
`evaluation/geometry/runs/goal-directed-function-composition/handoff.md`; Wave 2B is not opened before that. Wave 1 is
integrated (`GO_MAIN_HYBRID_WAVE1`, `ce5b2575`); the entries below are historical.

**2026-10-19, `segment-witness-cache-invalidation` (same branch, corrects Wave 1):** `CACHE_VERSION = 127` (products
`2635cbd6` · `008918cb`) so the Wave 1 segment witness reaches previously cached problems, prism lateral edges included. `CANONICAL_NEXT_ACTION` = owner decision
`GO_MAIN_HYBRID_WAVE1` on the receipts in `evaluation/geometry/runs/segment-witness-cache-invalidation/handoff.md`; Wave 2
is not opened before that.

**2026-10-19, `hybrid-architecture-wave1-exact-certificates-planner` (local research from `main` `f0560449`, `BATCH_B_AND_ARCH_WAVE1_READY_FOR_REVIEW`):**
Batch B conditional storage cleanup (`3/3` eligible worktrees removed without `--force`, reclaiming `5.2670 GiB` / `6.9562 GiB` cumulative), Wave 1A exact `Fraction` Gram-metric perpendicularity certificates (`ISSUE-ARCH-SCENE3D-ALTITUDE-CERTIFICATE-MISSING` resolved on branch; `certificates.py`, `quantity_annotations._gan_chung_chi_vuong_goc_doan`, `scene3d._TRUONG["segment3"]`, `scene3d-annotations.ts`, `10/10` backend + `34/34` frontend tests), and Wave 1B dependency-aware deterministic planner call ordering (`GAP-C1` / `ISSUE-RESEARCH-HYBRID-AUXILIARY-BEFORE-SOLID`; `planner.py::_sap_xep_phu_thuoc_loi_goi`, `10/10` tests, `41/41` Adapter `/2` fixtures preserved) are complete on `research/hybrid-architecture-wave1-exact-certificates-planner` (product `fd310cd9`; [`handoff.md`](evaluation/geometry/runs/hybrid-architecture-wave1-exact-certificates-planner/handoff.md)). Next action is owner review and integration/Wave 2 priority decision. `DEFAULT_MODE = LLM_ONLY`, `CACHE_VERSION = 126`, Hybrid product enablement NO-GO.

**2026-10-19, `hybrid-offline-readiness-finalization` (integrated on `main` = `origin/main` = `f0560449`, `HYBRID_OFFLINE_READINESS_PARTIAL` · `SIMULATION_FIRST_UX_READY_FOR_HUMAN_REVIEW`):** authoritative
detached T3 (`c2cf643b`, `FULL_PRODUCT_GATE_PASS`; previous candidate `f8423d4b` receipts preserved) and Simulation-First UX handoff ([`simulation-first-ux/handoff.md`](evaluation/geometry/runs/hybrid-offline-readiness-finalization/simulation-first-ux/handoff.md)) are complete and fast-forwarded onto `main` `f0560449`. No GO HYBRID is implied.
The vector-zero reader and Simulation-First learner UX (`aa458cc3`) are implemented; Adapter `/2` exact relation operands and the
product transport remain separate blockers. Earlier next-action entries below are historical.

Future proposal **ALGOSIM_PEDAGOGICAL_EXPLORATION_UX** (not implemented here): help students explore objects, predict
relations, manipulate permitted constructions, receive graduated hints and voluntarily inspect validated answers.
Use step-specific observation prompts, selected edge/plane highlighting and independently checked predictions;
clearly distinguish assumptions, observations and proofs. The minimal answer-disclosure behavior now exists, but
a tutoring system, AI questions, grading, learning analytics, a three-mode architecture and planner/route changes
require a separately approved design and evaluation. No evidence of learning effectiveness is claimed.

**2026-10-18, Scene3D on `main` (`551a3541`, owner HUMAN_VISUAL_REVIEW_PASS + GO_MAIN_SCENE3D, fast-forward, pushed):**
product `cb1f4954`, authoritative T3 candidate `14c26f3f`; M2 #7, F1 and F2 done; P0–P3 visually accepted on the sample
scenes only — no Product End-to-End PASS ([`scene3d-metric-boundary`](evaluation/geometry/runs/scene3d-metric-boundary/handoff.md)).
Extraction v2 record corrected ([`extraction-v2-integration-record`](evaluation/geometry/runs/extraction-v2-integration-record/report.md)).
`LLM_ONLY`, `flat`, cache 125; Hybrid product enablement NO-GO, no GO LIVE. Next only: the owner's priority among separately
approved waves — `ISSUE-ARCH-SOURCE-LENGTH-READER-VECTOR-ZERO` (backend), `ISSUE-ARCH-SCENE3D-ALTITUDE-CERTIFICATE-MISSING`
(backend), offline F3–F6 integration before any GO HYBRID (`ISSUE-ARCH-HYBRID-FRONTEND-OFFLINE-INTEGRATION`). Earlier
entries below are historical.

**2026-10-17, independent NLU extraction evaluation (on `main` + `origin/main` `b22c2269`, owner GO; [`integration`](evaluation/geometry/runs/independent-nlu-extraction-evaluation/integration.md)):** the
research step proposed below is prepared and locked offline — blind-authored corpus, oracle, gold facts, harness,
audits; no product change. Live baseline measured under two owner GOs (76 requests, est. USD 0.299): P2 NO, corrected
P1 PASS, extraction the dominant loss ([`report`](evaluation/geometry/runs/independent-nlu-extraction-evaluation/report.md)).
Next only: the owner's research priority — proposed, a separately approved Semantic Extraction wave measured on NEW items,
then Source Grounding wording coverage. Hybrid NO-GO.

**2026-10-17, grounding continuation:** the user authorized completion of the interrupted semantic/source reliability
slice. Product `94b3437b`; independent review clear, offline false serves closed on the registered cases; clean detached
T3 `bd2dc080` PASS. User GO given: `main` fast-forwarded to `bd20ac46` and pushed ([`integration`](evaluation/geometry/runs/hybrid-semantic-grounding-reliability/integration.md)). Next: the user's research priority. No G16/G17 or Hybrid enablement. Next research proposal: separately
preregistered/budgeted independent extraction evaluation targeting remaining construction/reference false refusals.
Evidence: [`hybrid-semantic-grounding-reliability`](evaluation/geometry/runs/hybrid-semantic-grounding-reliability/report.md).

**2026-10-16, stacked integration:** result binding, Scene3D W1–W3, Function Discovery and Generalized Goal Entry are on `main`
(`bd4d3f59`, user GO, record [`integration.md`](evaluation/geometry/runs/generalized-goal-entry/integration.md)). Next only: the
user's research priority. Proposal from the runs: semantic-understanding/grounding evaluation design and closure of the
recorded source false-serves before G16. Hybrid product enablement stays NO-GO.

**2026-10-16, generalized-goal-entry:** length entry implemented and measured on research branch from96569792; Codex session committed and re-verified by Claude; the stack (Result Binding → Scene3D W1–W3 → Function Discovery → this slice) waits for one decision, `STACKED_RESEARCH_BRANCH_INTEGRATION_DECISION`. No merge/push/enablement authorized. Review+Product browser passed;8/8new exact,153prior invariant. Next research proposal is semantic-understanding/grounding evaluation design before G16, because authored-fact planning is measured while extraction remains NOT_MEASURED and known source residuals remain OPEN. Run [`generalized-goal-entry`](evaluation/geometry/runs/generalized-goal-entry/report.md). Earlier next actions below are historical.

**2026-10-16, goal-directed function discovery (LOCAL research, not merged):** branch
`research/goal-directed-function-discovery` stacks on result binding (`f83b4ed1`) and Scene3D W1–W3 (`8c24cb52`, review
pending). Planner composes distances from unnamed described points via Registry contracts; a contract added as data is
used without planner change. Run [`goal-directed-function-discovery`](evaluation/geometry/runs/goal-directed-function-discovery/report.md).
Next only: the user's decision on the stack, in order — result-binding fast-forward, independent review of Scene3D W1–W3,
then this slice. Integration ≠ Hybrid enablement (NO-GO, LLM_ONLY, cache125). Proposed next slice (not started): report §9.

**2026-10-17, Scene3D geometric annotation correctness (`scene3d-annotation-correctness`) & educational visual finalization (`scene3d-educational-finalization`, on `main` + `origin/main`):**
corrective wave `e218b5ef` (world-space `dot(u,v)=0` audit, boundary-edge tangent alignment in `huongChanVuongGoc`, 2-segment textbook L-bracket + dash origin at foot in `vatNhanChung`, witness-segment label obstacles in `chieuNhan`, 3D vs 2D perspective proof for $C' \notin (A'BD)$, 68 Vitest files / 1,079 tests, 30 full-size `1280×900` states, independent review PASS, **`HUMAN_VISUAL_REVIEW_PASS`**, clean detached T3 PASS; [`report`](evaluation/geometry/runs/scene3d-annotation-correctness/report.md), [`integration`](evaluation/geometry/runs/scene3d-annotation-correctness/integration.md)) on top of `scene3d-educational-finalization` (`22df95d6` → `8427c879`, EDU-1..8, [`report`](evaluation/geometry/runs/scene3d-educational-finalization/report.md)) and `scene3d-visual-correctness` (`ee9689e6`, [`report`](evaluation/geometry/runs/scene3d-visual-correctness/report.md)). Hybrid stays NO-GO.

**2026-10-15, result-binding slice implemented and integration-checked (LOCAL, not merged):** branch
`research/source-bound-result-planning` (product `efb756aa`, candidate `c0a8792f…`, T3 `7b14fe04`) is a fast-forward of
main `2a3c0787`. Readiness + provider-fingerprint correction: run
[`source-bound-result-planning-integration-readiness`](evaluation/geometry/runs/source-bound-result-planning-integration-readiness/report.md).
Next only: the user's GO/NO-GO for that fast-forward. Integration ≠ Hybrid enablement (stays NO-GO, LLM_ONLY, cache125).
Scene3D presentation findings recorded in `ISSUE-ARCH-SCENE3D-CONSTRUCTION-READABILITY`, not implemented.

**2026-10-14, user's priority decision:** Planner generalization audit precedes Scene3D Presentation implementation.
Audit complete on a research branch from main2a3c0787: source/14diagnostic probes identify result-binding/effect-discovery
contract gaps; one bounded distance-to-derived-line slice designed/preregistered, not implemented. Next only user's
implementation decision for that slice: [`audit/design`](evaluation/geometry/runs/goal-directed-planner-generalization-audit/report.md).
Group A remains integrated on main; Hybrid stays off. Presentation backlog, orbit/source gaps and Gemini/E2E limits stay OPEN.
No Group B, new family, new Planner/FactGraph/DSL or product enablement. No additional task starts without that decision.

```text
CANONICAL_NEXT_ACTION = POST_NLU_BASELINE_RESEARCH_PRIORITY_DECISION
TARGET_NEXT_ACTION_AFTER_WAVE = OCR_AFTER_FAMILY_EXPANSION
```

- **Compact DSL đóng nghiên cứu (2026-10-13): `NO-GO_ARCHIVED`.** Typed Facts structured JSON giữ nguyên; DSL/JSON gọn không là dependency của Planner và không còn HOLD. Bằng chứng, bundle đã kiểm khôi phục, điều kiện mở lại: run [`compact-dsl-closure`](evaluation/geometry/runs/compact-dsl-closure/report.md). Việc kế tiếp không đổi (bên dưới).

- **Source grounding đã tích hợp và push (2026-10-13):** ff `7767c7e1` → `27b81c51`, push tới `6e053b41` xác minh ba SHA, nhánh nguồn đã xoá; commit hồ sơ cuối đi sau (SELF). Review cuối sửa lỗ hở cũ chưa khai do quote chồng (`c30049fd`, RED → GREEN, review lại NON-BLOCKING). Candidate `736613f6…` (110 file), T3 clean backend 9161 / frontend 1053, benchmark byte-identical; cổng/push/cleanup ở [`source-grounding-integration`](evaluation/geometry/runs/source-grounding-integration/report.md). Giới hạn grounding vẫn OPEN; Hybrid product enablement NO-GO. **Việc kế tiếp duy nhất đề xuất:** người dùng duyệt thiết kế một lát Planner hướng mục tiêu sang một họ dựng mới trên kiến trúc sẵn có. Chưa có phê duyệt triển khai; DSL lúc ấy HOLD có điều kiện (nay `NO-GO_ARCHIVED`), không là dependency của Planner.

- **Goal-directed section planning trên `main` + `origin/main` (2026-10-13):** `b653d381`, T3 clean PASS, run [`goal-directed-section-planning-main-integration`](evaluation/geometry/runs/goal-directed-section-planning-main-integration/report.md). Việc kế tiếp: wave nghiên cứu phủ nguồn cho câu tiền đề ngoài mọi quote (`ISSUE-ARCH-HYBRID-QUESTION-LOCAL-GIVENS`, phần còn mở).

- **Goal-directed section planning (LOCAL research, 2026-10-13):** nhánh `research/goal-directed-section-planning`, chưa merge/push. Phase A đóng lỗ hở follow-up "sau đó/rồi" (luật đóng); Phase B: thiết diện với mặt qua điểm đã xác minh song song mặt có tên, planner tự phân rã (`MAT_SONG_SONG`). Candidate `6110cd67…`, T3 clean PASS, Scene3D harness SwiftShader+GPU PASS. Run [`goal-directed-section-planning`](evaluation/geometry/runs/goal-directed-section-planning/report.md). Việc kế tiếp: quyết định tích hợp của người dùng.

- **Question-local givens trên `main` + `origin/main` (2026-10-12):** `ebe4e463`, T3 clean PASS, run [`question-local-givens-main-integration`](evaluation/geometry/runs/question-local-givens-main-integration/report.md). Việc kế tiếp: người dùng chọn lát Hybrid tiếp theo (đề xuất bên dưới); DSL vẫn HOLD.
- **Question-local givens (LOCAL research, 2026-10-12):** product `f56d8cb7`, candidate `25c85eed…` (review cuối: run [`question-local-givens-final-review`](evaluation/geometry/runs/question-local-givens-final-review/report.md)); cổng chung A/B fail-closed, dữ kiện cùng câu đã khớp vẫn phục vụ. Review 3 Critical + 1 Important đã đóng RED→GREEN; benchmark 30 ca không đổi. Chưa merge/push; LLM_ONLY/cache125/Gemini0. Run [`question-local-givens`](evaluation/geometry/runs/question-local-givens/report.md). Sau quyết định tích hợp, đề xuất lát nhiều bước dựng mặt phẳng qua điểm song song/vuông góc mặt phẳng đã có rồi dựng thiết diện; chưa triển khai, cần chốt tiền điều kiện bảo đảm mặt phẳng duy nhất. B27/B28/DSL/orbit P1 giữ nguyên.

- **Main integration (LOCAL, 2026-10-12):** fast-forward `a6e27a78` → `22edf7ff`; candidate `d1410731…` verify; T3 PASS (backend 8675, frontend 1053); benchmark 30 ca byte-identical 19/9/0/2. Không push. Run [`hybrid-main-integration`](evaluation/geometry/runs/hybrid-main-integration/report.md). Người dùng đã giao bước kế tiếp: fail-closed question-local givens trên research branch mới, không mở scoped state/schema/provider mới; B27/B28/DSL/orbit P1 vẫn ngoài phạm vi.

- **S1 + S2 hardening (LOCAL, 2026-10-12, nhánh `research/hybrid-semantic-hardening` — con của tip đã review `9cfd0fca`; chưa merge/push; run [`hybrid-semantic-hardening`](evaluation/geometry/runs/hybrid-semantic-hardening/report.md)):**
  - S1: mỗi `ask_*` phải có cụm đối tượng (văn phạm đóng theo hàm) gọi đúng toán hạng, được hỏi nguyên vẹn; giá trị neo phải là phép bằng; bộ phân tích vai trò mệnh đề nhận thêm mục tiêu / giả định / không khẳng định. Probe phần dư: 1/79 còn phục vụ (cách đọc đúng). Review độc lập: sửa 18 từ chối sai mới và 1 phục vụ sai mới.
  - S2: giao tuyến "vô hình" là lỗi tầng trình bày — đoạn cố định ±6 đâm ra sau camera trong cảnh cỡ 1; nay `doanDuongThang` theo cỡ cảnh. Harness áp `veKhongGian` như sản phẩm.
  - Còn mở: `ISSUE-ARCH-HYBRID-QUESTION-LOCAL-GIVENS` (dữ kiện cục bộ trong câu hỏi) — slice riêng, cần duyệt. M4 chỉ kiểm, không đổi hợp đồng.
  - Việc kế tiếp: người dùng quyết tích hợp A (baseline) / B (hardening) theo [`handoff.md`](evaluation/geometry/runs/hybrid-semantic-hardening/handoff.md). DSL vẫn HOLD.

- **Kiểm toán độc lập S0 + lát thiết diện, kiểm Scene3D (LOCAL, 2026-10-12, cùng nhánh nghiên cứu, chưa merge/push; run [`hybrid-slice-review`](evaluation/geometry/runs/hybrid-slice-review/report.md)):**
  - Review: Critical 2, Important 3, Minor 4 cùng các phát hiện tái kiểm. Đã đóng hết bằng RED → GREEN (`5136127a` → `b3e946e9`), trừ M4. Thiết diện khớp oracle độc lập chính xác.
  - Scene3D: harness dùng scene Hybrid thật, không phải UI sản phẩm. Thiết diện hiện đúng; orbit/zoom/reset ổn định. Giao tuyến không hiện pixel nào (`ISSUE-ARCH-SCENE3D-INTERSECTION-LINE-INVISIBLE`).
  - Rủi ro còn lại đã khai: cổng nguồn còn phục vụ sai ở nhóm A–D (`ISSUE-ARCH-HYBRID-GATE-RESIDUAL-FALSE-SERVES`). A–C có sẵn trên `main`; D là bề mặt mới.
  - GO/NO-GO: GO cho fast-forward `main` khi đã khai rủi ro còn lại; NO-GO cho việc bật Hybrid trong sản phẩm hoặc chạy pilot live.
  - Việc kế tiếp: người dùng quyết tích hợp theo [`handoff.md`](evaluation/geometry/runs/hybrid-slice-review/handoff.md). Wave đề xuất sau đó: buộc toán hạng câu hỏi vào quote (đóng nhóm C, D).
  - Spike DSL gọn (nhánh `research/compact-geometry-dsl`, run `compact-geometry-dsl-spike`, không thuộc nhánh này): kết luận nằm ở báo cáo của nhánh đó; không đổi lược đồ hay bề mặt provider.

- **S0 + lát thiết diện (LOCAL, 2026-10-11, nhánh nghiên cứu, chưa merge/push):**
  - **S0** ([`hybrid-gate-clause-role-fix`](evaluation/geometry/runs/hybrid-gate-clause-role-fix/report.md)) sửa lỗi CRITICAL của cổng chung A/B:
    - vai trò mệnh đề đọc tại vị từ trong quote;
    - `ask_*` phải là câu hỏi;
    - T3 PASS.
  - **Lát 1** ([`hybrid-section-slice`](evaluation/geometry/runs/hybrid-section-slice/report.md)):
    - Hybrid dựng được thiết diện, giao tuyến và diện tích thiết diện qua IR chung có sẵn;
    - Registry tăng từ 27 lên 30 hàm, bề mặt provider A/B đổi có chủ đích;
    - benchmark không đổi.
  - Việc kế tiếp: người dùng review và quyết định tích hợp. Lát 2 (dựng song song) và lát 3 (cách diễn đạt) chưa duyệt.

- **Kiểm toán năng lực mô phỏng Hybrid (LOCAL, 2026-10-11, nhánh `research/hybrid-simulation-capability-audit`, run [`hybrid-simulation-capability-audit`](evaluation/geometry/runs/hybrid-simulation-capability-audit/report.md)):**
  - Kết luận chính: thiết diện, giao tuyến, mặt ⊥ đường, chia đoạn và khối cong đã được engine/IR/Scene3D chung dựng (probe thực thi được). Hybrid chỉ thiếu cửa vào (Registry + Typed Facts + planner + ngữ pháp nguồn).
  - Primitive thật sự thiếu: dựng đỉnh từ góc cho trước; trọng tâm đa giác > 3 đỉnh.
  - Lỗi CRITICAL `ISSUE-ARCH-GATE-CLAUSE-ROLE-INSIDE-QUOTE` (cổng chung A/B) phải sửa trước (S0).
  - Đề xuất: S0 → lát "thiết diện + giao tuyến" → song song → độ rộng cách diễn đạt.
  - B27/B28/tìm kiếm tổng quát vẫn hoãn. Việc kế tiếp: người dùng quyết S0 và lát đề xuất.

- **Hybrid B slice 1 ĐÃ TÍCH HỢP `main` (2026-10-11, fast-forward `548066a8` → `a246dd19`, run [`hybrid-slice1-main-integration`](evaluation/geometry/runs/hybrid-slice1-main-integration/report.md)):**
  - B26 (khoảng cách điểm–đường qua chân vuông góc phụ) cùng hai bản sửa Important của kiểm toán độc lập; T3 PASS trên `main`.
  - Trạng thái remote: tra `git log -1 origin/main`, tài liệu này không ghi.
  - **B27 (lát 2, đổi lược đồ Typed Facts) và B28 (từ khoá "tâm") CHƯA được phê duyệt triển khai**; tìm kiếm theo mục tiêu tổng quát cũng chưa.
  - `LLM_ONLY` vẫn mặc định. Chưa có bằng chứng Hybrid B chính xác với Gemini thật.
  - Việc kế tiếp: người dùng chọn ưu tiên. Ứng viên:
    - `ISSUE-ARCH-ASK-GATE-NO-QUESTION-CHECK`;
    - `ISSUE-ARCH-ORBIT-P1-SECTION-SCENE-DOES-NOT-SETTLE` (P1);
    - phê duyệt lát 2 (B27);
    - `ISSUE-ARCH-LINE-SEGMENT-SEMANTIC-DISTINCTION`;
    - giới hạn điểm phụ.

- **Kiểm toán độc lập lát 1 (LOCAL, 2026-10-11):**
  - Không có lỗi Critical; sửa 2 lỗi Important (câu không hỏi thì không trả lời; nhãn phụ tránh H₁/ΔSHD). Benchmark 19/9/0/2 không đổi.
  - Việc kế tiếp: người dùng duyệt fast-forward `main` theo [`hybrid-slice1-review/handoff.md`](evaluation/geometry/runs/hybrid-slice1-review/handoff.md).
  - Lỗ hổng tương tự ở các `ask_*` khác ghi thành `ISSUE-ARCH-ASK-GATE-NO-QUESTION-CHECK` (wave riêng).

- **Goal decomposition slice 1 (LOCAL, 2026-10-11, cùng nhánh nghiên cứu, chưa merge/push):**
  - Người dùng duyệt phương án B, chỉ lát 1. Compiler hiện có dựng điểm phụ (chân vuông góc, DERIVED/AUXILIARY) cho khoảng cách điểm–đường.
  - Benchmark 30 ca: 19/9/0/2 (trước 18/9/0/3); B26 đã phục vụ, 29 ca còn lại không đổi.
  - Không đổi Typed Facts hay bề mặt provider; `LLM_ONLY` vẫn mặc định.
  - Việc kế tiếp: người dùng review [`hybrid-goal-decomposition/report.md`](evaluation/geometry/runs/hybrid-goal-decomposition/report.md). Lát 2 (B27) cần phê duyệt riêng.

- **Hybrid compiler audit (LOCAL, 2026-10-11, nhánh `research/hybrid-compiler-capability-audit`, chưa merge/push):**
  - ADR [`architecture/HYBRID_B_TARGET_ARCHITECTURE_DECISION.md`](architecture/HYBRID_B_TARGET_ARCHITECTURE_DECISION.md): Hybrid B là hướng ưu tiên; A là baseline. Quyết định dựa trên offline, `LLM_ONLY` vẫn mặc định.
  - Benchmark 30 ca: 18 phục vụ đúng, 9 từ chối đúng, 0 phục vụ sai, 3 từ chối sai.
  - Việc kế tiếp: người dùng duyệt phương án B trong
    [`design.md`](evaluation/geometry/runs/hybrid-compiler-capability-audit/design.md), gồm điểm phụ do compiler dựng cho khoảng cách điểm–đường và toán hạng không tên.
  - Tích hợp `main` của expansion đã xong (2026-10-11, `9e3c9789`), nên quyết định `GEOMETRY_LIBRARY_INTEGRATION_APPROVAL_DECISION` đã đóng.

- **Important fixes (LOCAL, 2026-10-11):** review I1–I3 đã sửa trên cùng nhánh
  ([`geometry-library-important-fixes/report.md`](evaluation/geometry/runs/geometry-library-important-fixes/report.md)).
  Việc kế tiếp là quyết định của người dùng về nhánh integration từ main (fast-forward, kế hoạch ở §10 của report);
  trước đó: nghiệm thu hình ảnh, cổng orbit trên môi trường đo được, nguyên nhân test chập chờn.

- **Geometry expansion (LOCAL, 2026-10-11):** hai nhóm đã được người dùng phê duyệt;
  giao điểm đường–đường/đường–mặt và hình chiếu điểm–đường/điểm–mặt trên Registry/Engine chung.
  Nhánh riêng `feat/geometry-library-expansion`, chưa tích hợp; báo cáo/cổng kiểm chứng ở
  [`geometry-library-expansion/report.md`](evaluation/geometry/runs/geometry-library-expansion/report.md).
  Candidate mới không thay candidate A/B đã khóa. Không chạy pilot, merge, push hay đổi default.
  Sau kiểm chứng, review phạm vi đã dựng và giới hạn trước khi chọn lát kế tiếp; OCR vẫn sau mở rộng họ hình.

- **Readiness correction (2026-10-10):** [`hybrid-ab-pilot-readiness/report.md`](evaluation/geometry/runs/hybrid-ab-pilot-readiness/report.md)
  tách object-binding / quan sát cấu hình khỏi chứng minh, khóa SMOKE 24 và FULL 288 riêng, certification fake/network=0.
  Live vẫn NO-GO; người dùng review exact identities và giới hạn prompt estimator trước mọi quyết định chạy. Kết quả hybrid
  cũ giữ nguyên nhưng phải đọc cùng correction layer này; không tuyên bố tỷ lệ lỗi thực bằng 0 hay B tốt hơn A.

- **Quyết định kiến trúc (2026-10-10, người dùng theo ý GVHD):** **Text-to-Geometry Functions là kiến trúc đích**
  ([`architecture/TEXT_TO_GEOMETRY_FUNCTIONS_DECISION.md`](architecture/TEXT_TO_GEOMETRY_FUNCTIONS_DECISION.md), contract
  [`architecture/TEXT_TO_GEOMETRY_FUNCTIONS_CONTRACT.md`](architecture/TEXT_TO_GEOMETRY_FUNCTIONS_CONTRACT.md)). `LLM_ONLY` là legacy: vẫn
  là mặc định sản phẩm, không thêm năng lực mô phỏng mới trên nó. Mọi mở rộng họ hình (§0.2) từ nay làm trên kiến trúc
  mới. Chưa xoá legacy, chưa đổi mặc định (cổng: `MIGRATION_CHECKLIST.md` + nghiệm thu đường AI thật).

- **Việc `hybrid-compiler-selection` (2026-10-10, run [`hybrid-compiler-selection`](evaluation/geometry/runs/hybrid-compiler-selection/),
  LOCAL, cùng nhánh, CHƯA tích hợp, 0 lượt gọi model):** nhánh B thực nghiệm (AI trích dữ kiện có kiểu → planner tất định
  chọn hàm → cùng back end với nhánh A) so offline với nhánh A: parity 58/58, holdout 14/14 khớp tiền đăng ký ở cả hai nhánh;
  không tuyên bố Hybrid tốt hơn, ADR không đổi. Pilot A/B thật P-AB1 đề xuất, chưa chạy (`REAL_MODEL_AB_PROTOCOL.md` của run);
  việc kế tiếp không đổi: người dùng chọn P-FC1, P-AB1 hoặc không chạy.

- **Việc `ai-function-route` (2026-10-10, run [`ai-function-route`](evaluation/geometry/runs/ai-function-route/), LOCAL, nhánh
  `feat/text-to-geometry-functions`, CHƯA tích hợp, 0 lượt gọi model):** adapter Gemini function calling (provider giả),
  cổng nguồn 5 tầng, chuẩn hoá quan hệ có tiền điều kiện, độ dài ký hiệu a, mặt bên ⊥ đáy, trọng tâm, góc hai mặt,
  khoảng cách hai đường; 31/31 ca diễn đạt + mở rộng đăng ký trước, 58/58 qua adapter giả; candidate `168a086e…`.
  Việc kế tiếp: người dùng quyết pilot Gemini có ngân sách (`EXPERIMENT_PROTOCOL_V2.md` của run).

- **Việc `text-to-geometry-functions` (2026-10-10, run [`text-to-geometry-functions`](evaluation/geometry/runs/text-to-geometry-functions/),
  LOCAL, cùng nhánh):** vertical slice đầu tiên — registry 16 hàm, engine bố cục khung affine + Gram, 27/27 fixture.

- **Việc `regular-prisms` (2026-10-09, run [`regular-prisms`](evaluation/geometry/runs/regular-prisms/),
  Cloud + LOCAL, ĐÃ TÍCH HỢP `main` = `9b783cb4`):** lát cắt G05 kế tiếp — lăng trụ tam giác đều và lăng trụ lục giác đều qua
  khuôn T12 + metric khung lăng trụ (amendment §27): 13 đề trước bị từ chối nay phục vụ đúng (C1, Scene3D 12/8/18 và
  6/5/9 có `chart_metric`); 12 biên từ chối; `CACHE_VERSION` 125 (C0 mâu thuẫn served → refused); `foundation_only`;
  candidate `93077b51…` đóng băng LOCAL, kiểm hình trên trình duyệt (`handoff.md` của run); phê duyệt: `APPROVAL.md`
  của run. Việc kế tiếp: người dùng chọn. Còn trong G05: chóp/lăng trụ đều không tên, lăng trụ xiên đáy đều, ngũ giác đều, đáy theo góc, đáy lõm.

- **Việc `regular-hexagonal-pyramid` (2026-10-09, run [`regular-hexagonal-pyramid`](evaluation/geometry/runs/regular-hexagonal-pyramid/),
  Cloud + LOCAL, ĐÃ TÍCH HỢP `main` = `55f51395`):** lát cắt G05 đầu tiên sau Policy A — chóp lục
  giác đều qua khuôn T11 + metric khung (amendment §26): 8 đề trước bị từ chối/phục vụ sai nay phục vụ đúng (C1, Scene3D
  có `chart_metric`); `CACHE_VERSION` 124; `foundation_only`; candidate `cf47dd61…` đóng băng LOCAL, T3 PASS, kiểm hình
  trên trình duyệt (`handoff.md` của run); phê duyệt: `APPROVAL.md` của run. Ứng viên G05 kế tiếp (chưa bắt đầu, người dùng chọn): lăng trụ lục giác đều /
  lăng trụ tam giác đều (ký hiệu lăng trụ + metric lăng trụ, cùng cơ chế).

- **Việc `unnamed-pyramid-vertex-binding` (2026-10-09, run [`unnamed-pyramid-vertex-binding`](evaluation/geometry/runs/unnamed-pyramid-vertex-binding/),
  Cloud + LOCAL, ĐÃ TÍCH HỢP `main` = `32705882`):** nghiên cứu (b) ⇒ người dùng chọn **A**: chặn 21 đề chóp đều không tên
  có tên điểm thiếu toạ độ (12 served → refused, 9 giữ từ chối; amendment §25); `CACHE_VERSION` 123; candidate
  `b13a3ef1…`, T3 PASS; phê duyệt: `APPROVAL.md` của run. 5 đề do chính đề xác định chưa được hỗ trợ (giới hạn năng lực); phương án B hoãn — nâng cấp tuỳ chọn.
  Việc kế tiếp sau tích hợp: quay lại G05.

- **Việc `unnamed-regular-pyramid-grounding` (2026-10-09, run [`unnamed-regular-pyramid-grounding`](evaluation/geometry/runs/unnamed-regular-pyramid-grounding/),
  Cloud + LOCAL, ĐÃ TÍCH HỢP `main` = `2d3c510c`):** chóp đều không tên gắn + kiểm khi đề không gọi tên điểm nào thiếu
  toạ độ (26/47 hàng corpus = nhãn; 4 giá trị sai sửa đúng); `CACHE_VERSION` 122; candidate `d07a92de…`, T3 PASS; phê
  duyệt: `APPROVAL.md` của run. Việc kế tiếp: lượt Cloud RIÊNG phương án (b). Còn mở: đề gọi tên điểm mà không
  toạ độ, không ký hiệu khối — 21 hàng, 3 phục vụ trái nhãn; người dùng đã chọn phương án (b) (kiểm mọi phép gán hữu hạn
  có căn cứ) cho một lượt Cloud RIÊNG sau khi bản này được tích hợp.

- **Việc `c0-whole-solid-reader` (2026-10-09, run [`c0-whole-solid-reader`](evaluation/geometry/runs/c0-whole-solid-reader/),
  Cloud + LOCAL, ĐÃ TÍCH HỢP `main` = `81ff8899`):** bộ đọc nhận "có đỉnh S và đáy ABCD" và "chóp đều S.ABCD" như ký hiệu
  chuẩn; phủ định không là tiền đề; `CACHE_VERSION` 121; candidate `c3f83399…`, T3 PASS; phê duyệt: `APPROVAL.md` của run.
  Việc kế tiếp: người dùng chọn (hai issue chóp đều không tên còn mở; họ hình tiếp theo theo §0.2, G06 chưa bắt đầu).
  `ISSUE-ARCH-C0-WHOLE-SOLID-CLAIMS-NOT-READ` thu hẹp (còn chóp đều không tên); mở
  `ISSUE-ARCH-UNNAMED-REGULAR-PYRAMID-OUTSIDE-REFUSAL-ZONE`.

- **Việc `c0-whole-solid-grounding` (2026-10-09, run [`c0-whole-solid-grounding`](evaluation/geometry/runs/c0-whole-solid-grounding/),
  Cloud + LOCAL, ĐÃ TÍCH HỢP `main` = `11be6092`):** đóng `ISSUE-ARCH-C0-WHOLE-SOLID-RELATIONS-NOT-CHECKED` (amendment
  §22; 15 hàng nhãn served → refused); `CACHE_VERSION` 120; candidate `8c4c0128…`, T3 PASS; phê duyệt: `APPROVAL.md` của
  run. Còn mở: `ISSUE-ARCH-C0-WHOLE-SOLID-CLAIMS-NOT-READ` (ba cách viết chóp đều bộ đọc chưa nhận ⇒ an toàn C0 chưa trọn).
  Việc kế tiếp: người dùng chọn họ hình tiếp theo theo §0.2 (G06 chưa bắt đầu), rồi OCR.

- **Việc `geometry-grounding-safety` (2026-10-09, run [`geometry-grounding-safety`](evaluation/geometry/runs/geometry-grounding-safety/),
  Cloud + LOCAL, ĐÃ TÍCH HỢP `main` = `47d05f22`):** đóng `ISSUE-ARCH-C0-SHAPE-TEXT-NOT-CHECKED-AGAINST-COORDINATES` và
  `ISSUE-ARCH-COMPILER-UNTAGGED-RECTANGLE-ASSUMPTION`; `CACHE_VERSION` 119; candidate `bbfa5b0d…`, T3 PASS; phê duyệt:
  `APPROVAL.md` của run. Còn mở: `ISSUE-ARCH-C0-WHOLE-SOLID-RELATIONS-NOT-CHECKED`. Việc kế tiếp: người dùng chọn họ hình
  tiếp theo theo §0.2 (G06 chưa bắt đầu), rồi OCR.

- **Việc `general-polygon-base` (2026-10-09, run [`general-polygon-base`](evaluation/geometry/runs/general-polygon-base/), Cloud +
  LOCAL, ĐÃ TÍCH HỢP `main` = `9666b861`):** G05 miền hẹp — đáy lồi xác định bởi chuỗi góc vuông (hình thang vuông, tam giác
  vuông với chân bất kỳ, n cạnh) cho chóp và lăng trụ đứng, qua bộ đọc + khuôn T10 (hai tuyến) và hai họ compiler
  `polygon_base_*`; `CACHE_VERSION` 118, candidate `72d6070a…`, T3 PASS; `foundation_only`. Phê duyệt: `APPROVAL.md` của
  run. G05 CHƯA khép toàn họ (`ISSUE-ARCH-G05-REMAINING-BASES`). Việc kế tiếp: người dùng chọn họ tiếp theo theo §0.2 (G06
  chưa bắt đầu), rồi OCR.

- **Việc `oblique-prism` (2026-10-09, run [`oblique-prism`](evaluation/geometry/runs/oblique-prism/), Cloud + LOCAL,
  ĐÃ TÍCH HỢP `main` = `a0fdbba4`):** G04 lăng trụ xiên trên kiến trúc sẵn có — khuôn T9 của cổng giả định (dùng chung
  hai tuyến) + họ compiler `oblique_prism_volume`; miền: chân đường cao tại một đỉnh đáy, chiều cao hữu tỉ; `CACHE_VERSION`
  118, candidate `02ce5e1e…`, T3 PASS; G04 = `foundation_only` (chưa đo mô hình thật; compiler opt-in). Phê duyệt:
  `APPROVAL.md` của run. Việc kế tiếp (Cloud): **G05 — lăng trụ/chóp đáy đa giác tổng quát** theo §0.2, trên kiến trúc
  theo hàm hiện có, nhánh mới rẽ từ `main` đã tích hợp. Lát G04 kế tiếp (chân ở trung điểm/trọng tâm) cần đổi hợp đồng +
  ngân sách đo live.

- **Quyết định `frontend-freeze` (2026-10-09, run [`frontend-freeze`](evaluation/geometry/runs/frontend-freeze/), máy local):**
  người dùng hoãn phát triển frontend (chưa phê duyệt chất lượng UI; chỉ sửa lỗi nghiêm trọng ảnh hưởng chức năng cốt lõi) và
  cho tích hợp baseline có ngoại lệ (`APPROVAL.md`). Việc duy nhất kế tiếp: mở rộng các họ hình còn thiếu theo §0.2 trên kiến
  trúc, hàm và cơ chế SẴN CÓ — không kiến trúc mới, không hardcode theo đề, giữ `LLM_ONLY`; sau đó OCR (§0.4). Handoff:
  `runs/frontend-freeze/handoff.md`.

- **Việc `classroom-band-fit` (2026-10-09, run [`classroom-band-fit`](evaluation/geometry/runs/classroom-band-fit/), máy local):**
  CLASSROOM_BAND_FIT — dải lớp học trên điện thoại gọn thành chip trạng thái trên màn chật (24/24, trước 9/24), tên bài không
  mất, công cụ một hàng; product `45f5a7f0`, candidate `7f3f0423…`, Tier-A 8/8 một lượt, `CACHE_VERSION` 118. Việc duy nhất:
  người dùng thao tác tay + quyết theo `review.md` của run này và của `final-acceptance`; duyệt thì merge, push, xoá nhánh ở
  lượt LOCAL riêng có lệnh.

- **Việc `final-acceptance` (2026-10-09, run [`final-acceptance`](evaluation/geometry/runs/final-acceptance/), máy local):**
  FINAL_ACCEPTANCE — không sửa sản phẩm; danh tính kiểm lại; dải lớp học trên điện thoại là lỗi có từ `main` (không chặn theo
  đánh giá của run). Việc duy nhất: người dùng thao tác tay + quyết theo `review.md` của run này; duyệt thì merge, push, xoá nhánh
  ở lượt LOCAL riêng có lệnh.

- **Việc `phone-landscape-layout` (2026-10-08/09, run [`phone-landscape-layout`](evaluation/geometry/runs/phone-landscape-layout/), máy local):**
  PHONE_LANDSCAPE_LAYOUT — điện thoại ngang: thanh điều khiển thành cột cạnh canvas (hình giữ cỡ, sàn 320 px giữ); 360 px: ba nút
  phát một hàng; nghiệm thu cuối trên candidate `7f3f0423…` (product `95a56a17`), Tier-A 8/8 một lượt, `CACHE_VERSION` 118. Việc duy
  nhất: người dùng duyệt `review.md` của run này cùng các gói dưới; duyệt thì merge, push, xoá nhánh ở lượt riêng có lệnh.

- **Việc `mobile-canvas-fit` (2026-10-08, run [`mobile-canvas-fit`](evaluation/geometry/runs/mobile-canvas-fit/), máy local):**
  MOBILE_CANVAS_FIT — D5 khép theo phương án (b) thu hẹp: khổ hẹp ≤ 48rem canvas cao vừa hình (≤ phần khả dụng, ≥ 320 px,
  hình ràng theo chiều cao giữ nguyên; desktop không đổi); bảng bước giữ bước đang xem; tám họ đo lại trên candidate cuối
  `7f3f0423…` (product `c9bcdcdb`), `CACHE_VERSION` 118. Việc duy nhất: người dùng duyệt `review.md` của run này cùng các gói
  dưới; duyệt thì merge, push, xoá nhánh ở lượt riêng có lệnh.

- **Việc `docs-cleanup` (2026-10-08, run [`docs-cleanup`](evaluation/geometry/runs/docs-cleanup/), máy local):**
  DOCUMENTATION_AND_NAMING_CLEANUP — tên test theo hành vi, `docs/legacy/` + kế hoạch Superpowers đọc và xử lý (42 → 15 file),
  12 lớp CSS chết; danh tính cuối của run: candidate `7f3f0423…` (product `f967ba24`, sau lát cắt lý do từ chối T8),
  `CACHE_VERSION` 118 (ghi `b4a33205…`/117 ở đây trước đó là trạng thái giữa run — đính chính ở run `mobile-canvas-fit`).
- **Việc `repo-cleanup` (2026-10-08, run [`repo-cleanup`](evaluation/geometry/runs/repo-cleanup/), máy local):** REPO_CLEANUP —
  gỡ 132 file Tin học hết vai trò (bộ đánh giá, `/api/explain`, fixture thuật toán, engine/view, runner trình duyệt), 325
  selector CSS chết, đổi tên 29 file theo chức năng; prompt và từ vựng IR Tin học giữ có lý do (bề mặt mô hình có băm);
  candidate `b4a33205…`, `CACHE_VERSION` 117. Việc duy nhất không đổi: người dùng duyệt hình và chọn D5.

- **Việc `exact-dimensions` (2026-10-07/08, run
  [`exact-dimensions`](evaluation/geometry/runs/exact-dimensions/), máy local, cùng nhánh):**
  EXACT_DIMENSIONS_AND_CAPTURE_POLICY — chóp tam giác đều/tứ diện đều với kích thước hữu tỉ (phân số, thập phân, cạnh
  bên) phục vụ trên route bằng khung affine + metric Gram suy từ đề (`ISSUE-ARCH-REGULAR-TRIANGULAR-RATIONAL-EDGES` khép);
  ảnh trình duyệt quyết tại nguồn (cùng ca 109 → 15); 11 tệp đổi tên theo một luật; `CACHE_VERSION` 117, candidate
  `e1927f84…`; D5 vẫn mở. Việc duy nhất không đổi: người dùng duyệt hình — `review.md` của run này (R1–R10) cùng gói
  `regular-triangular-pyramid-w01` và W5/W4 — và chọn phương án D5; duyệt thì merge, push, xoá nhánh ở lượt riêng có lệnh.

- **Việc `regular-triangular-pyramid` W1 (2026-10-07, run
  [`regular-triangular-pyramid-w01`](evaluation/geometry/runs/regular-triangular-pyramid-w01/), máy local, cùng nhánh
  theo lệnh người dùng):** REGULAR_TRIANGULAR_PYRAMID_AND_TETRAHEDRON_SLICE — chóp tam giác đều + tứ diện đều trên route
  sản phẩm trong miền hẹp ℚ³ người dùng chọn (cạnh đáy `k√2`/`k√6`, chiều cao bội √3; cạnh hữu tỉ từ chối trung thực,
  `foundation_only`); D1–D4 sửa, D6 giữ, D5 chờ chọn phương án; khung nhìn ban đầu ở giữa mọi họ; `CACHE_VERSION` 116,
  candidate `92c9e198…`. Việc duy nhất: người dùng duyệt hình theo `REVIEW.md` của run này (R1–R12) cùng gói W5/W4 và chọn
  phương án D5 (chặn merge); duyệt thì merge, push, xoá nhánh ở một lượt riêng có lệnh. Gạch đầu dòng W5 trở xuống là bối cảnh.

- **W5 của việc `regular-square-pyramid` (2026-10-06/07, run
  [`regular-square-pyramid-w05`](evaluation/geometry/runs/regular-square-pyramid-w05/), máy local):**
  IMMERSIVE_SIMULATION_AND_ARCHITECTURE_SLICE — cảnh 3D lấp trang không thanh trên toàn cục, nút quay lại, công cụ nhóm
  trong menu, toàn màn hình tuỳ chọn, thẻ lời giải lặp đã gỡ; bộ đọc độ dài nguồn đọc chuỗi bằng nhau (`R2_L1` phục vụ
  `16/3`); `CACHE_VERSION` 115 (không bump), candidate `5e1c0639…`. Việc duy nhất: người dùng duyệt hình theo
  `REVIEW.md` của run W5 cùng gói W4 (chặn merge); duyệt thì merge, push, xoá nhánh ở một lượt riêng có lệnh. Việc mở rộng
  họ đề xuất sau duyệt: chóp tam giác đều + tứ diện đều trên bộ đọc mới (`REPORT.md` §7 của run W5).

- **W4 của việc `regular-square-pyramid` (2026-10-06, run
  [`regular-square-pyramid-w04`](evaluation/geometry/runs/regular-square-pyramid-w04/), máy local):**
  SHARED_SIMULATION_UI_CLOSURE — một cơ chế bảng nổi cho mọi bảng thông tin (ô soi thôi là cột; H-W2-3 khép theo yêu
  cầu người dùng), canvas theo chiều cao khả dụng với «Bước n/N» trong thanh, cây «Thành phần» theo bước, lời kể theo
  ký hiệu đề, SM trên SA nhường nét; `CACHE_VERSION` 115, candidate `8a27a58b…`. Gói duyệt hình W4 (R1–R10, gộp W1–W3)
  duyệt cùng gói W5; câu R4 (trần chiều cao canvas mobile) được brief W5 trả lời: không trần. Gạch đầu dòng W3, W2, W1
  dưới là bối cảnh.

- **W3 của việc `regular-square-pyramid` (2026-10-06, run
  [`regular-square-pyramid-w03`](evaluation/geometry/runs/regular-square-pyramid-w03/), máy local):** tiếp nhận W2
  (`fe68b4ca`, fast-forward) — T3 `FULL_PRODUCT_GATE_PASS` và 14/14 lượt dương xanh ở local (hai cổng đỏ trên cloud là
  môi trường); sửa H-W2-4 (mặt phẳng phụ chỉ để đo không mở bước dựng; gỡ miễn trừ W2) và H-W2-2 (đoạn đề hỏi độ dài
  được dựng; kỳ vọng W18 khôi phục); `CACHE_VERSION` 114, candidate `5dec4572…`. Duyệt hình của W3 gộp vào gói W4.

- **W2 của việc `regular-square-pyramid` (2026-10-05, run
  [`regular-square-pyramid-w02`](evaluation/geometry/runs/regular-square-pyramid-w02/), cùng nhánh, triển khai trên
  cloud):** khép phần còn lại của hình và giao diện W1 trên bảy họ — nhãn số đo chờ đoạn mang nó được dựng; bảng nổi
  «Các bước dựng» thay cột (không đổi cỡ canvas); đoạn đường cao SO của chóp đều qua bước bổ sung dùng chung; chiều cao
  của công thức theo quan hệ ⊥ (gỡ luật giá trị W1); hình phụ ẩn sau khi xong việc / mặt phẳng chỉ để đo ẩn mặc định;
  lưới tuỳ chọn; độ dài ≤ 0 do đề ghi ⇒ SOURCE. `CACHE_VERSION` 113, candidate `d3de9c44…`. Kết luận
  **`CLOUD_IMPLEMENTATION_COMPLETE_LOCAL_VERIFICATION_REQUIRED`**. Việc kế tiếp: máy local tiếp nhận và chạy các kiểm còn lại (`HANDOFF.md` §2, §4 của run), rồi
  người dùng duyệt H-W2-1 (gộp H-W1-1) và trả lời H-W2-2…H-W2-5; duyệt thì merge thẳng vào `main`, push, xoá nhánh.
  Gạch đầu dòng W1 dưới là bối cảnh.

- **W1 của việc `regular-square-pyramid` (2026-10-05, run
  [`regular-square-pyramid-w01`](evaluation/geometry/runs/regular-square-pyramid-w01/), nhánh
  `feat/regular-square-pyramid`):** chóp tứ giác đều (bộ đọc, khuôn C1 T7, tâm O theo danh tính, chiều cao đo được)
  và chín chỉnh sửa §0.1 trên bảy họ; corpus 17/17, trình duyệt 7/7 họ, occlusion 0 lỗi, playback 14/14;
  `CACHE_VERSION` 112, candidate `5234c37e…` (sau bản sửa của tự rà soát: T7 đọc cạnh bên `SA = 3`). Kết luận **`READY_FOR_HUMAN_VISUAL_REVIEW`**. Việc duy nhất: người
  dùng duyệt hình H-W1-1 (`HANDOFF.md` §1 của run), cùng H-W1-2…H-W1-5; duyệt thì merge thẳng vào `main`, push,
  xoá nhánh. Sau đó trở lại `NEXT_FAMILY_SLICE_WITH_DECIDED_UI_CHANGES` (họ kế tiếp từ §0.2). Gạch đầu dòng dưới là
  bối cảnh trước W1.

- **Vì sao:** W19 (run [`w19-docs-organization`](evaluation/geometry/runs/w19-docs-organization/)) khép việc tổ
  chức tài liệu; W20 (run [`w20-cleanup-premerge`](evaluation/geometry/runs/w20-cleanup-premerge/)) đóng hai issue
  tính đúng còn chặn merge và dọn kho. Theo brief W19, việc kế tiếp là **một lát cắt hình học mới cùng các chỉnh sửa
  giao diện đã chốt** (§0.1), không phải thêm wave tài liệu nhỏ lẻ. Đề xuất của W20 (người dùng chưa chọn): chóp tứ
  giác đều (G03) — lý do và giới hạn ở `HANDOFF.md` §2 của run w20. Lượt chốt của việc này, run
  [`cuboid-final-review`](evaluation/geometry/runs/cuboid-final-review/) (2026-10-05, không đánh số wave), rà soát
  trọn tài liệu, đặt luật đánh số wave theo từng việc (`evaluation/RUN_NAMING.md`) và sửa thẻ từ chối của §17; nó
  không đổi việc kế tiếp. Run [`cuboid-acceptance`](evaluation/geometry/runs/cuboid-acceptance/) (2026-10-05, chỉ
  tài liệu) đối chiếu 24 bất biến có con trỏ chết (0 vi phạm, 0 lỗi chặn) và gom hồ sơ nghiệm thu của nhánh. Việc kế
  tiếp chạy trên nhánh mới rẽ từ `main` đã tích hợp, bắt đầu ở W1; đề xuất (chưa chọn): slug `regular-square-pyramid`,
  run đầu `regular-square-pyramid-w01`, cùng chín mục §0.1 — `HANDOFF.md` §4 của run `cuboid-acceptance`.
- **Điều kiện bắt đầu:** người dùng chọn họ hình từ bảng ứng viên §0.2 (W19 không chọn theo tên). Wave mở bằng tiền
  đăng ký: họ, các tầng phải đóng, corpus gắn nhãn trước, cổng trình duyệt desktop/mobile, hồi quy §0.3.
- **Nhánh `fix/cuboid-visual-semantic-closure` đã tích hợp** (2026-10-05, run `cuboid-merge`): người dùng ACCEPTED A–F
  của [`REVIEW.md`](evaluation/geometry/runs/cuboid-merge/REVIEW.md) — W18-H1 cùng bốn cảnh W14, thẻ từ chối hiện hành;
  F1–F5 hoãn và **vẫn mở** ([`APPROVAL.md`](evaluation/geometry/runs/cuboid-merge/APPROVAL.md)). `main` fast-forward
  tới `c282a5f3`, push thường, nhánh local đã xoá. Việc kế tiếp: `NEXT_ACTION = SELECT_AND_START_NEXT_FAMILY_W01`.
- **Đã quyết (người dùng, brief `cuboid-acceptance`, 2026-10-05):** H-CFR-2 giữ chữ thường và "toạ độ" theo quy ước
  kho; H-CFR-1 là backlog giao diện (dưới §0.1), không sửa sản phẩm lúc này; H-CFR-3 `THESIS_DRAFT` §1.8 là bản chính
  đề xuất, chưa xoá `RELATED_WORK_DRAFT` khi chưa đối chiếu nội dung riêng; H-W20-3: 204 mục `D:/tmp` + 108 mục
  `.superpowers` giữ nguyên, không đòi dọn trước merge.
- **Quyết định còn chờ người dùng:** W18-H2 (ô soi lặp dòng giá trị của đáp số không công thức — trùng mục 2 của
  §0.1); W17-H2 (`ISSUE-ARCH-CUT-PLANE-BY-POINT-AND-PARALLEL`); W15-H2 (vùng chặn ngoài đa diện); W15-H3 (từ vựng —
  `ISSUE-ARCH-CONSTRUCTION-BINDING-VOCABULARY`, PARTIAL ở W1); W18-H3 đã giải quyết ở W1
  (`ISSUE-ARCH-SCOPE-GATE-LENGTH-CLUE` RESOLVED); H-W20-4 (tàn dư Tin học trong mã — `HANDOFF.md` của run w20; run
  `cuboid-acceptance` liệt kê thêm phần còn ngủ ở shell). H-W20-1 (câu chữ) và H-W20-2 (nhãn) đã sửa ở run
  `cuboid-final-review`, còn chờ người xem ảnh.
- **Ràng buộc:** giữ `DEFAULT_MODE = LLM_ONLY`; 0 lượt gọi live khi chưa có quyết định ngân sách; `CACHE_VERSION`
  quyết bằng bằng chứng; automation không tự ghi `APPROVED_BY_USER`, không sửa registry kỳ vọng người; không
  push/merge.

### 0.1 Chỉnh sửa giao diện đã chốt (đăng ký sau W18; **đã làm ở regular-square-pyramid-w01**, chờ người duyệt — bảng §3 của `REPORT.md` run ấy)

1. Ẩn mặc định card **Kết quả** dưới mô phỏng.
2. Truy cập mọi kết quả qua nút chọn đại lượng và **một** ô chi tiết.
3. Nút **"Các bước dựng"** mở danh sách cạnh của hình trên desktop.
4. Mobile: panel thu gọn được, giữ hình và điều khiển truy cập được.
5. Chọn một bước thì đồng bộ trạng thái hình học, dòng thời gian và phát lại.
6. Tách bước dựng khỏi bước tính.
7. Chọn độ dài thì tô sáng đoạn; chọn diện tích thì tô sáng vùng.
8. Giảm các dòng mô tả/phụ thuộc lặp lại.
9. Phân biệt cuộn của bộ đo (runner) với cuộn của người học.

Nguồn: brief W19 (2026-10-04), phản hồi của người dùng sau W18. Mỗi mục cần test đơn vị và cổng trình duyệt
desktop + mobile khi làm; sửa `frontend/src` thì đóng băng lại candidate.

Backlog giao diện thêm, ngoài chín mục (H-CFR-1, người dùng 2026-10-05): các lời CONSTRUCTION khác (dựng lệch điểm
hay mặt phẳng, số liệu hệ dùng lệch đề) vẫn kết bằng câu mời gửi lại — xét bỏ cùng việc giao diện kế tiếp (lời ở
`backend/app/learner_messages.py`, đụng mã đo nên đóng băng lại candidate). Chưa sửa, không tuyên bố đã xong.

### 0.2 Ứng viên họ hình kế tiếp — khoảng trống theo tầng

Nguồn: [`architecture/geometry_capability_matrix_v2.json`](architecture/geometry_capability_matrix_v2.json) —
**snapshot W13 tại `bf5a7907`**; w14–w18 có thể đã đóng một phần ô L03 (grounding nguồn) và L09 (dựng hình theo lớp)
cho sáu họ hiện có. Năng lực sản phẩm: `backend/app/simulation/product_capability.py`. Tầng: L01 analyze · L02
contract · L03 grounding nguồn · L04 topology · L05 fact graph · L06 kernel chính xác · L07 IR · L08 luật compiler ·
L09 dựng hình · L10 đo + xuất xứ · L11 renderer · L12 occlusion · L13 tương tác · L14 nhân quả · L15 fail-closed ·
L16 bằng chứng trình duyệt · L17 đánh giá giáo dục.

| nhóm | ô SUPPORTED / PARTIAL / MISSING | tầng MISSING | chặn chính (ô PARTIAL) |
|---|---|---|---|
| G03 chóp tứ giác đều | 4 / 10 / 3 | L08, L16, L17 | "đều" và chân đường cao ở tâm chưa có trường (L01–L05); cạnh đáy + cạnh bên cho chiều cao thường vô tỉ, toạ độ phải ở ℚ³ (L06); cần bước dựng tâm (L09) |
| G04 lăng trụ xiên | 5 / 10 / 2 | L08, L17 | độ xiên cho bằng góc không được grounding (L03) và thường cho chiều cao vô tỉ (L06); tuyến LLM dựng khối nguyên tử (L09) |
| G05 lăng trụ/chóp đáy đa giác tổng quát | 10 / 6 / 1 | L17 | đa giác đều ngoài hình vuông cần toạ độ vô tỉ (L06); compiler chỉ đáy tam giác vuông/chữ nhật (L08); "lục giác đều" chưa grounding (L03) |
| G16 dựng khoảng cách/góc | 8 / 6 / 2 | L08, L17 | compiler chỉ tính thể tích (L08); góc theo độ không grounding (L03); chưa có cung đánh dấu góc (L11) |
| G06 khối đa diện lõm | 8 / 6 / 3 | L05, L08, L17 | sản phẩm `foundation_only`; tự cắt mặt–mặt (toàn cục) không kiểm (L04) |
| G17 góc nhị diện | 3 / 8 / 5 | L05, L08, L11, L16, L17 | chưa có primitive nhị diện; tổng hợp 0/4 trên probe (L07) |

Hình cong (G07 trụ, G08 nón, G10 cầu): sản phẩm `foundation_only`; lượt live V3 `FAIL` (nút thắt grounding phép
dựng) — hàng E3 của [`research/CLAIM_EVIDENCE_MAP.md`](research/CLAIM_EVIDENCE_MAP.md). Nhiều khối (G13), nội/ngoại
tiếp (G14), tiếp xúc (G15): phần lớn MISSING — để sau (§0.4).

### 0.3 Hồi quy bắt buộc cho mọi lát cắt mới

Bộ hồi quy trên tuyến mặc định **Hybrid `/4`** (`test_hybrid_cutover_verification.py`, `test_final_backend_product_completion.py`, các bộ unit/replay Route D `/4`), năm ca demo (`replay_demo_cases.py`), bề mặt sập (`audit_demo_crash_surface.py`), và cổng sản phẩm đầy đủ T3 `full-gate.mjs` trong git worktree detached sạch (`freeze_evaluation_candidate.py --verify`). *(Lưu ý lịch sử: 6 họ `Compiler C` cũ đã gỡ ở cutover 2026-11-04.)* Không ca đang phục vụ nào bị từ chối mới mà không có quyết định ghi trước.

### 0.4 Để sau, không tuyên bố đã hỗ trợ

OCR/đề từ ảnh (P4; bằng chứng hiện là FIXTURE), nhiều khối trong một đề (G13/G14), khối tròn xoay tổng quát và khối
ghép/bù (ngoài phạm vi vì kiến trúc). Mỗi việc mở bằng quyết định của người dùng và một wave riêng. Ý tưởng ngoài
khoá luận: [`POST_THESIS_BACKLOG.md`](POST_THESIS_BACKLOG.md) — phụ lục của ROADMAP này.

---

## 1. Các Tầng Ưu Tiên (P0 – P6)

### P0 — Documentation & Handoff Hardening
- Chuẩn hóa toàn bộ hệ thống tài liệu theo 11 information domain.
- Loại bỏ xung đột sở hữu và các liên kết hỏng.
- Đối soát toàn diện bằng chứng kiểm thử máy và số lượng test.
- Đóng gói tài liệu bàn giao phiên (`AI_CONTEXT_BUNDLE.md`) và cổng điều hướng (`README.md`).
- W19 (2026-10-04): `docs/` chia bốn vùng và có catalog đóng. Lần report organization đã hợp nhất vào `docs-cleanup` sau đó chuyển 156/167 báo cáo
  khỏi gốc theo vai trò, giữ 11 ngoại lệ path-bound được ghi từng file; `ISSUE-DOCS-HISTORICAL-REPORTS-AT-DOCS-ROOT` đã đóng.

### P1 — Primitive Compiler Expansion (Mở Rộng Compiler Cơ Sở — Lịch sử trước Cutover Hybrid `/4`)
> *(Cập nhật 2026-11-04: Lát cắt `Compiler C` / `geometry_compiler` ở P1 đã hoàn thành vai trò nghiên cứu trung gian và được gỡ bỏ khi chuyển mặc định sang **Hybrid `/4`**; hợp đồng topology khối đa diện và bộ kiểm định IR dùng chung vẫn được tái sử dụng. Nội dung dưới đây giữ nguyên làm hồ sơ lịch sử.)*
- **Họ bài thứ hai:** Đã chọn và tiền đăng ký họ Lăng trụ đứng có đáy là tam giác vuông (`right_triangle_base_right_prism_volume`) tại `docs/evaluation/geometry/photo-problem-to-scene/primitive-compiler-second-family-selection/report.md`.
- **Evidence Repair:** Đã hoàn tất đính chính bằng chứng lựa chọn, phân loại `CURRICULUM_EVIDENCE = NOT_ESTABLISHED_OFFLINE`, tái thẩm định ma trận thực chứng (Candidate B đạt 94.375% chuẩn hóa, vượt qua 4 kịch bản robustness), vạch rõ 12 tầng kỹ thuật cho vertical slice tại `docs/evaluation/geometry/photo-problem-to-scene/second-family-preregistration-evidence-repair/report.md`.
- **Source Scope Reconciliation:** Đã hoàn tất đối soát danh tính mã nguồn tại `docs/evaluation/geometry/photo-problem-to-scene/second-family-source-scope-reconciliation/report.md`. Xác định `primitives.py:REGISTRY` có đúng 6 hàm, `SourceInvariant` có 5 kind, `RELATION_KINDS` hiện có đủ biểu diễn, IR (`construct_solid`), kernel và frontend được tái sử dụng nguyên trạng.
- **Generic Solid Topology Contract Design & Preregistration:** Đã hoàn thành thiết kế và tiền đăng ký hợp đồng topology khối đa diện tổng quát tại `docs/evaluation/geometry/photo-problem-to-scene/generic-solid-topology-contract-design/report.md`. Phân tách 2 lớp Internal Contract (Pydantic discriminated union) vs Model Transport (flattened sanitize-safe), giải quyết Single Source of Truth (SSOT), xác lập supported topology class là closed polygonal 2-manifold genus-0 (Euler $V-E+F=2$), quy tắc bảo toàn chu kỳ $D_n$, 18 bất biến và 16 fixtures. Đạt `FINAL_DECISION = PASS`, gỡ bỏ bế tắc kỹ thuật về dữ liệu topology.
- **Vertical Slice:** Mở rộng `FactGraph` và `primitive_compiler` để dẫn xuất `SemanticProgramSpec` tất định cho họ bài mới dựa trên hợp đồng topology đã tiền đăng ký (đã hoàn tất trong wave `PRIMITIVE_COMPILER_SECOND_FAMILY_VERTICAL_SLICE_OFFLINE`).
- **Benchmark Đối Chứng:** Chạy benchmark đo token, độ trễ và tính đúng đắn so với đường LLM synthesis hiện tại.
- **Bảo toàn ranh giới:** Không thay đổi kiến trúc mặc định của sản phẩm.

### P2 — Geometry Generalization (Khái Quát Hóa Năng Lực Hình Học)
- Hình chóp với đáy đa giác tùy ý (tam giác thường, tứ giác, hình thang, hình bình hành, hình thoi, hình chữ nhật, hình vuông).
- Khối lăng trụ, khối hộp chữ nhật, hình lập phương.
- Các phép đo nâng cao: khoảng cách giữa hai đường thẳng chéo nhau, góc giữa đường thẳng và mặt phẳng, góc nhị diện.
- Thiết diện phức tạp cắt bởi mặt phẳng đi qua các điểm xác định.
- Khối tròn xoay (hình nón, hình trụ, mặt cầu) khi nền tảng đa diện đã hoàn thiện và ổn định.
- Trạng thái theo từng tầng của mười bảy nhóm hình (gồm chóp đều, lăng trụ xiên, nón cụt, nhiều khối, tiếp xúc, góc nhị diện) và thứ tự sửa đề xuất: [`docs/architecture/geometry_capability_matrix_v2.json`](architecture/geometry_capability_matrix_v2.json), [`GENERIC_GEOMETRY_FOUNDATION_PREREGISTRATION.md`](architecture/GENERIC_GEOMETRY_FOUNDATION_PREREGISTRATION.md) §7 (W13).

### P3 — Visualization & Readability (Trực Quan Hóa và Khả Năng Đọc Cảnh 3D)
- Bộ giải bố cục không gian 3D tự động (spatial layout solver) đảm bảo tỉ lệ thẩm mỹ và hạn chế méo hình.
- Tối ưu hóa góc nhìn camera mặc định (auto-framing, fit-to-view).
- Giải thuật chống đè nhãn điểm và nhãn đoạn thẳng (label anti-collision / positioning solver).
- Nhận diện và diễn họa nét khuất động học (dynamic hidden-line detection & rendering) khi người dùng xoay quỹ đạo 3D.

### P4 — Image Acquisition & Problem Digitization (Đầu Vào Ảnh Chụp Đề Bài)
- Nhận diện vùng đề bài và tách hình vẽ khỏi văn bản từ ảnh chụp điện thoại.
- OCR bóc tách văn bản đề bài tiếng Việt kèm ký hiệu toán học.
- Benchmark đánh giá độ bền vững trước nhiễu ảnh thực tế (ánh sáng, độ nghiêng, độ mờ).

### P5 — Migration Architecture (Chuyển Giao Kiến Trúc — Đã Cutover Sang Hybrid `/4`, Còn Cổng Kiểm Chứng Độc Lập)
> *(Cập nhật 2026-11-04: Sản phẩm đã bỏ hướng `compiler-first + fallback sang LLM_ONLY` của thế hệ cũ để chuyển thẳng `POST /api/analyze` sang **Hybrid `/4`** fail-closed không fallback (`HYBRID_DEFAULT_CUTOVER_COMPLETE = YES`, `LEGACY_EXECUTION_RETIRED = YES`, tag rollback `pre-hybrid-cutover-f986e897`). Các mục P5 gốc dưới đây là kế hoạch lịch sử thời `Compiler C`; trạng thái kiểm chứng hiện hành gồm `INDEPENDENT_H1_VALIDATION = NOT_MEASURED` và `PRODUCTION_DEPLOYMENT_VERIFIED = NO` xem tại [`MIGRATION_CHECKLIST.md`](MIGRATION_CHECKLIST.md) §2.)*
- Xây dựng cổng định tuyến `compiler-first`: ưu tiên chạy compiler nếu bài toán đủ điều kiện (`is_compiler_eligible`).
- Cơ chế chuyển tiếp an toàn sang LLM fallback khi bài toán chưa thuộc tập primitive hỗ trợ.
- Cơ chế triển khai canary (phân luồng tỉ lệ thực nghiệm) và rollback tự động khi phát hiện dị thường.
- Đánh giá toàn diện 20 cổng di chuyển tại [`docs/MIGRATION_CHECKLIST.md`](MIGRATION_CHECKLIST.md) trước khi chốt quyết định đổi default mode.

### P6 — Thesis Evaluation & Empirical Experiments (Đánh Giá Khóa Luận)
- Benchmark kỹ thuật toàn diện trên bộ dữ liệu kiểm thử độc lập (held-out test set).
- Đo lường định lượng: token tiêu thụ, thời gian phản hồi (latency), tỷ lệ từ chối an toàn, độ chính xác tọa độ và tính hợp lệ sư phạm.
- Khảo sát tính khả dụng (usability) và trải nghiệm người dùng trên học sinh/giáo viên.
- Phân tích các mối đe dọa đến tính hợp lệ (threats to validity) và đóng góp nghiên cứu của đề tài.
- Hợp nhất bản thảo khoá luận với bằng chứng w09–w18 (hàng chưa có mục ở `research/CLAIM_EVIDENCE_MAP.md` §4) và hai thân Chương 4 rời nhau.

---

## 8. Tương tác & Khám phá Hình học (`interactive-geometry-exploration`)

> **Trạng thái hiện hành (2026-12-07 — `integrated-product-release`):** Đã phát hành và nghiệm thu Vercel production thành công cùng `product-functional-completion`: **`PRODUCT_FUNCTIONAL_COMPLETION_SOURCE_RELEASED`** · **`INTERACTIVE_GEOMETRY_EXPLORATION_SOURCE_RELEASED`** · **`INTEGRATED_FRONTEND_RELEASE_VERIFIED`** (Release Commit & `origin/main` **`e2fdfa03c5eae2cb605d2a8fc252afc9351a37b2`**; **`https://hoclieu.tech`** đã xác minh phục vụ **`index-DTPQ2WsH.js`** `498,343 B <= 563,200 B`, `/library` `0` WebGL & đúng `11` mẫu công khai, kéo tương tác Chóp/Lập phương/Cầu/Oxyz/Nón + Mobile `390×844` PASS với `0` lỗi; PostgreSQL 16.6 tái kiểm đạt `21/21 PASS`; bảo toàn nguyên vẹn toàn bộ số liệu kiểm chứng `220/220` Vitest, `19/19` Exact Kernel, `45/45` Generalization, `49/49` Smart Picking, `78`-tx stress + WebGL recovery, `24/24` E2E). Giữ nguyên giới hạn: **`NOT_TESTED_ON_PHYSICAL_DEVICE`**, **`RESEND_LIVE_UNVERIFIED`**, **`DEPENDENT_ON_FUTURE_SS2_CAPABILITY`**, **`DEFERRED_BY_OWNER — BACKEND_RESEARCH_IN_PROGRESS`**, **`P24 — NOT EXECUTED`**, **`BACKEND_DEPLOYMENT_PENDING`**.

- **Smart Object Picking, Adaptive Label Hit & Selection Performance:** Thích ứng bán kính chọn theo loại trỏ (`mouse`/`touch`/`pen`) + chọn trúng hộp nhãn & khóa chạm lặp nhanh (`fast double-tap` `< 250ms`, xoay vòng `resolveRepeatTapCycle`), đạt **`49/49` (`100%`)** ở vòng Final (`mouse` `38/38`, `touch` giả lập `9/9`, `pen` CDP `2/2`, `0%` miss/mispick/false-drag), tách `applySelectionStylingInPlace`, `patchSceneObjectInPlace` & `inheritTopologyPreservingPolicyCaches` (không sao chép `_semanticContractCache` để luôn tái kiểm toán toán học sạch).
- **Direct Manipulation Mở rộng, Exact Rational & Stress/Recovery (`scene3d-exploration.ts`):** Hợp nhất `Frac`/`FracVec3` (`MAX_EXACT_BIG = 1e9`), `scale_solid_dimension`, `updateSubEntitiesIncremental` mã hóa bit chứng chỉ `pw` + tham số thứ 4 `sceneKhung`, `canonicalizeExplorationOverrides`, fail-closed `unsupported_downstream_constraint` + đánh dấu `exploratory_variant` cho giao điểm ẩn ngoài cạnh (`scene3d-semantic-policy.ts`), `occluderGeomEpoch` + bounding volume (`scene3d-view.tsx`), kiểm chứng `19/19` Exact Kernel (`0.0`), `45/45` tổng quát hóa, `78` giao dịch + `WEBGL_lose_context` recovery (`0` rò rỉ), và bảo toàn 100% `sceneKhung` / Các bước dựng / Chia sẻ / Lịch sử / Thư viện gốc.
- **Hướng phát triển SS2 tiếp theo (`DEPENDENT_ON_FUTURE_SS2_CAPABILITY`):** Nâng cấp kéo ràng buộc tổng quát qua hợp đồng **Simulation State Specification v2 (`SS2`)** khi backend hoàn tất tái lập kế hoạch/chứng chỉ theo tham số trực tiếp và các ràng buộc hình học đa bậc tự do ngoài Scene3D DAG hiện tại.
