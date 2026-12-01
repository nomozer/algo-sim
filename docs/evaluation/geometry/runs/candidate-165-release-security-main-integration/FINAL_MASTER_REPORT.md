# Candidate 165 Release Security Closure, Payload Audit, Model Preservation & Pre-Merge Gate — Final Master Report

- **Campaign:** `CANDIDATE 165 RELEASE SECURITY CLOSURE & MAIN INTEGRATION`
- **Run ID:** `candidate-165-release-security-main-integration`
- **Generated (UTC):** `2026-12-01T12:03:16Z`
- **Worktree / Branch / Verified Base Commit:** `.superpowers/worktrees/simulation-intent-slm-recovery` · `feat/axo-coordinated-hybrid-integration` · `a52dbc20c2d980ae4e91206166cb301bf1c765c3`
- **Target `main` / `origin/main` Observed:** `eb46ce6492e4354e53b1b8cc526a3de67d6d02e7` (`main` worktree DIRTY with `61` uncommitted items from `simulation-sharing-export` & `admin-ui-polish` — **untouched**)
- **External AI Calls / Live Credentials Emitted:** `0` / `0`

---

## 1. Eight Separated Status Flags (Mandatory Non-Conflation Contract)

| Status Flag | Verified Value | Exact Evidence Basis |
|---|---|---|
| `CANDIDATE_165_PRESERVED` | **`YES`** | `lock_cache_identity.py --verify`, `freeze_evaluation_candidate.py --verify`, `--verify-historical` all exit `0` (`CACHE_VERSION="165"`, `165:route-d:dyn:3e9d4e050e75`, `153` files `f8423d2a749ff48c`); `28/28` prior `run.json` SHA-256 match; `0` diffs across measured paths; `AxoV9`/`AxoV7`/`Model2 V5`/`V3_S1` SHA-256 verified. |
| `PUBLICATION_READY` | **`BLOCKED`** | Campaign range `--range 6da4aeb10..HEAD` = `PASS` (`0` violations). Synced `17` exact Owner approvals from `07c7a705c`, dropping `--head` from `336` -> `240` lines, but `--head` (`240` pending lines across 12 branch logs), `--range main..HEAD` (`241`), and `--range origin/main..HEAD` (`241`) remain `BLOCKED` pending Owner disposition on `22` pending entries (incl. `backend/.env.example` `fa87951a8d`) + historical blob `32ee88c2`. |
| `EXTERNAL_BACKUP_VERIFIED` | **`NO (EXTERNAL_BACKUP_NOT_CONFIGURED)`** | Local backup/restore drill (`manage_model_artifacts.py --verify-backup-restore`) = `PASS`, and `8.036 GiB` package spec + SHA-256 inventory prepared in [`MODEL_EXTERNAL_BACKUP_REPORT.json`](MODEL_EXTERNAL_BACKUP_REPORT.json); no Owner-supplied off-host storage destination configured yet. |
| `MAIN_INTEGRATION_COMPLETE` | **`NO (BLOCKED)`** | Merge NOT executed (`NOT_AUTHORIZED`): blocked by `PUBLICATION_READY=BLOCKED`, `MAIN_WORKTREE_DIRTY_OWNERSHIP_CONFLICT`, `EXTERNAL_BACKUP_NOT_CONFIGURED`, `69`/`179` commit divergence with `13` content conflicts, and no Owner merge authorization ([`PRE_MERGE_RELEASE_GATE.json`](PRE_MERGE_RELEASE_GATE.json)). |
| `POST_MERGE_FULL_T3_PASS` | **`NOT_EXECUTED`** | Authoritative post-merge Full T3 cannot run until an authorized `--no-ff` merge commit exists ([`POST_MERGE_FULL_T3_REPORT.json`](POST_MERGE_FULL_T3_REPORT.json)). Historical WT3 Full T3 (`e22083487`: `15,843/0`) is NOT substituted for merged `main`. |
| `REMOTE_MAIN_PUBLISHED` | **`NO (NOT_AUTHORIZED)`** | Push NOT executed; `origin/main` stays at `eb46ce6492e4354e53b1b8cc526a3de67d6d02e7` ([`REMOTE_PUSH_RECEIPT.json`](REMOTE_PUSH_RECEIPT.json)). Explicit CI/CD warning: `git push origin main` triggers Vercel production frontend deploy (`hoclieu.tech`). |
| `SESSION2_BASELINE_READY` | **`PREPARED_PENDING_MAIN_INTEGRATION`** | Complete architecture, 29-op/20-goal/14-witness/86-dim inventory, actual-product reclassification of all `26` reported bridge skips (`24` already attached in real product, `2` genuine quote mismatches), `ln_057..063`, `lfa_nf_04..09`, `P75_23/34/47`, and safe worktree migration documented in [`SESSION2_BASELINE_HANDOFF.md`](SESSION2_BASELINE_HANDOFF.md); branching waits on published `main`. |
| `PRODUCTION_RELEASE_READY` | **`BLOCKED`** | Blocked by all items above, unconfigured off-host backup, Vercel auto-deploy coordination, pending post-merge Docker/migration checks, and `EXTERNAL_INDEPENDENT_VALIDATION = NOT_MEASURED`. |

---

## 2. Completion Contract — Explicit Answers to All 22 Questions

### 1. Candidate 165 có còn nguyên vẹn không?
**Có (`YES`).** Xác minh trực tiếp trong [`BASELINE_165_VERIFICATION.json`](BASELINE_165_VERIFICATION.json): `lock_cache_identity.py --verify` (`0`), `freeze_evaluation_candidate.py --verify` (`0`, `153` file sản phẩm, `tree_hash = f8423d2a749ff48c671012ad7c38fefef973635c72d879f134032c5dd23cc31c`, `CACHE_VERSION = "165"`), `--verify-historical` (`0`), `0` diff trên `153` đường dẫn đo từ product `18c13ccb1` -> freeze `584548dc0` -> Final Full T3 `e22083487` -> `HEAD`, và `28/28` file SHA-256 trong `local-native-finalization-learned-policy-adoption/run.json` khớp tuyệt đối.

### 2. 17 security approvals đã tồn tại có được đồng bộ đúng phạm vi không?
**Có.** Script đối chiếu đã kiểm tra khớp `100%` `(path, blob, sha256, bytes, rules, scope)` với `origin/main` commit `07c7a705c` và chỉ chép nguyên văn metadata phê duyệt (`owner_decision`, `verification`, `owner_go`) cho đúng **`17` mục** (`1` `SECRET_SCAN.json` `d2a4702cf8` + `16` log `PY_TRACEBACK` `already_public_on_origin_main=true`) vào `publication_exceptions.json`, giữ nguyên `22` mục còn lại ở `PENDING_OWNER_DECISION`. `pytest backend/tests/test_publication_safety_gate.py -q` đạt `13 passed in 9.68s`. Xem [`PUBLICATION_EXCEPTION_RECONCILIATION.json`](PUBLICATION_EXCEPTION_RECONCILIATION.json).

### 3. Bao nhiêu publication exceptions đã được xử lý?
- `17` mục được đồng bộ `APPROVED_BY_USER` từ `07c7a705c` (cộng `14` đã duyệt trước = `31 APPROVED_BY_USER`), làm `--head` giảm từ `336` -> `240` dòng `pending_exception`.
- Toàn bộ `22` mục `PENDING_OWNER_DECISION` còn lại (`1` `backend/.env.example`, `8` synthetic test fixtures `already_public_on_origin_main=true`, `13` log `PY_TRACEBACK`), cùng `1` blob ngoài registry (`32ee88c2`), và `3` approval chỉ có ở `origin/main` (`OM-ONLY-01..03`) đã được phân loại đầy đủ `11` trường và đóng gói trong [`OWNER_SECURITY_DECISION_PACKAGE.md`](OWNER_SECURITY_DECISION_PACKAGE.md) chờ Owner quyết định (không tự ghi `APPROVED_BY_USER`).

### 4. Còn credential nào chưa xác minh không?
**Có — `1` mục giữ `UNKNOWN_REQUIRES_OWNER`:** `PUB-016` — `backend/.env.example` (`blob fa87951a8d6b5c443af9c40bd0c064f0e85d9638`, dòng 3 `SECRET_ASSIGNMENT` `key=GEMINI_API_KEY`, công khai trên `origin/main` từ commit đầu tiên `062191008`). Giá trị không trùng `.env` hiện tại (`matches_host_dotenv=false`), `HEAD` đã làm sạch ở `18c13ccb1` (`0` finding), nhưng không có đủ bằng chứng để tự xác nhận chưa từng hoạt động -> yêu cầu Owner xác minh (`REQUIRES_OWNER_VERIFICATION`) và revoke/rotate nếu từng live. `8` fixture trong `backend/tests/` + `32ee88c2` đều đã xác minh là `SYNTHETIC_TEST_CREDENTIAL`.

### 5. Historical blob `32ee88c2` được xử lý như thế nào?
Đã kiểm chứng trực tiếp từ Git object `32ee88c2b545aeaba570c755d04ff690fa432d96` (`4fba52bd37c0f7789008aea23f1a6cbfb0bfbf304f736e3440ce6858fdcf08c8`, `1,889` bytes, `docs/evaluation/geometry/runs/production-runtime-default-cutover/tools/run_linux_arm.sh`, `11f3e633`, dòng 16 `HARDCODED_PASSWORD`): dùng cho Docker `--network none` với `sqlite:////tmp/axo.db` và `linux-acceptance@example.invalid`, `matches_host_dotenv=false`, đã khắc phục sạch trên `HEAD` từ `30a8a7eb2`. Đề xuất Owner duyệt exact exception `scope="HISTORY_ONLY"` (`PROPOSE_EXACT_SCOPED_EXCEPTION`); không rewrite lịch sử và không tự duyệt.

### 6. Actual publication range có PASS không?
**Không cho phạm vi phát hành (`PUBLICATION_READY = BLOCKED`).** Chỉ nhánh chiến dịch gần nhất `--range 6da4aeb10..HEAD` đạt **`PASS` (`0` vi phạm)**. Các phạm vi bắt buộc trước merge/push sau khi đồng bộ 17 mục đều **`BLOCKED`**: `--head` (`240` pending lines across 12 branch-only logs), `--range main..HEAD` (`241` lines), và `--range origin/main..HEAD` (`241` lines = `240` pending + `1` `32ee88c2`). Xem [`FINAL_PUBLICATION_SAFETY_REPORT.json`](FINAL_PUBLICATION_SAFETY_REPORT.json).

### 7. Git payload có chứa artifact hoặc dữ liệu không phù hợp không?
Kiểm toán toàn bộ `1,972` file thay đổi và `1,716` blob mới (`110.93 MiB`, blob lớn nhất `1.24 MiB`, Git LFS không cần) trong [`PUBLICATION_PAYLOAD_AUDIT.json`](PUBLICATION_PAYLOAD_AUDIT.json): `0` trọng số `.gguf`/`.pt`/`.safetensors`/`.cact`, `0` file nén `.zip`/`.tar.gz`, `0` CSDL `.sqlite`/`.db`, `0` Docker image, `0` file tracked-but-ignored, `0` email PII cá nhân (`63` email đều synthetic/test/hệ thống), toàn bộ nghiên cứu lịch sử C160–165 & Model 1/2 được giữ nguyên. Phát hiện **`1` mục `REQUIRES_OWNER_DECISION`**: `backend/app/simulation/construction/model2_advisor.py:789-790` (đường dẫn máy phát triển trong hằng số mặc định Needle3 thử nghiệm — giữ nguyên để không làm vỡ freeze Candidate 165, đề xuất làm sạch ở wave hậu merge/Session 2), cùng `4` script nghiên cứu và tài liệu đánh giá lịch sử chứa path nội bộ.

### 8. Model 1 `AxoV9` có giữ nguyên weights không?
**Có.** `Qwen3-0.6B-AxoV9-Q4_K_M.gguf` (`396,704,736 B`, SHA-256 `73f1484b08b97ed2a1f44e32bcf6610210c7fda51567c4cd0a03d98dffc6cc35`), `AxoV7` rollback (`36e784d1...`), F16 GGUFs, LoRA adapters (`v9-lora`/`v7-lora`), merged FP16, `datasets*`, và runtime archives đều nguyên vẹn và PASS `manage_model_artifacts.py --verify-backup-restore`. Làm rõ 2 thành phần từng báo thiếu trong [`MODEL_EXTERNAL_BACKUP_REPORT.json`](MODEL_EXTERNAL_BACKUP_REPORT.json): `base_hf_local_dir` **có thật trên đĩa** tại `%LOCALAPPDATA%\axo-slm\base_hf\Qwen3-0.6B` (`1,448.83 MiB`, `model.safetensors` `f47f71177f32bcd1...`, script kiểm nhầm `adapters/base_hf`); còn `v9_trainer_state.pt` thiếu thật (`synthetic_trainer_state_fabricated=false`) nên không resume giữa epoch cũ được nhưng suy luận và fine-tune mới từ `base_hf`/`v9-lora/best` hoàn toàn bình thường.

### 9. Model 2 `Adaptive V5` có giữ nguyên weights và cấu hình mặc định không?
**Có.** `backend/app/simulation/construction/policy_artifacts/axo-construction-policy-v5.json` (`35,804 B`, SHA-256 `bd190eae346bbe7b3064447f5288822a0c9d4e7c43820bdbcaf4a2da3f479abb`), toàn bộ V1–V4/V5 store và datasets đều nguyên vẹn; cấu hình nguồn mặc định giữ đúng `AXO_MODEL2_ADVISOR_MODE="trained_policy"`, `first_plan_only="1"`, `stall_expansions="24"`, `share_operator_results="1"`, xác minh nạp mặc định `model2_default_load_verified = true`.

### 10. External backup đã thực sự tồn tại chưa?
**Chưa (`EXTERNAL_BACKUP_NOT_CONFIGURED`, `external_backup_verified = false`).** Mới hoàn tất diễn tập sao lưu/khôi phục cục bộ + đóng gói đặc tả inventory **`8.036 GiB`** ([`MODEL_EXTERNAL_BACKUP_REPORT.json`](MODEL_EXTERNAL_BACKUP_REPORT.json)); chưa có đích lưu trữ ngoài host do Owner cung cấp/phê duyệt.

### 11. Candidate 165 đã được merge `main` chưa?
**Chưa (`MAIN_INTEGRATION_COMPLETE = NO`, `NOT_AUTHORIZED` / `BLOCKED`).** Xem 5 blocker tại [`PRE_MERGE_RELEASE_GATE.json`](PRE_MERGE_RELEASE_GATE.json) và [`MAIN_INTEGRATION_REPORT.md`](MAIN_INTEGRATION_REPORT.md): `PUBLICATION_READY=BLOCKED`, worktree `main` đang dirty bởi `simulation-sharing-export` & `admin-ui-polish` (`61` mục), `EXTERNAL_BACKUP_NOT_CONFIGURED`, phân kỳ `69`/`179` commit (`13` conflict), và chưa có lệnh cho phép merge từ Owner.

### 12. Actual merge commit là gì?
**`NOT_EXECUTED` (chưa có merge commit).** Dự kiến merge nguồn `feat/axo-coordinated-hybrid-integration` (`a52dbc20c` + commit hồ sơ run này) vào `main` (`eb46ce649`, merge-base `7a9dc97bc`) bằng `git merge --no-ff` sau khi tạo `backup/pre-c165-merge` và có phê duyệt Owner.

### 13. Post-merge product identity có khớp Candidate 165 không?
**Chưa thực thi (`NOT_EXECUTED`), đồng thời ghi nhận trước theo Mục XXIII:** `main` có `63` thay đổi thuộc `backend/app`, `alembic` (`c7e3a1f9d2b4`), `observability/`, `accounts/`, `local_geometry_parser.py` (`84a2675a2`), `registry.py` (`c8a36bdd7`), `step_edit_router.py` (`bdae69438`), `main.py` (`bc7a43436`, `3941753d3`, `0b9f8039a`, `fc311b237`) và `frontend/src/`. Do đó, cây sản phẩm sau khi merge `main` sẽ **khác hash `measured_system`** so với Candidate 165 độc lập, bắt buộc đánh giá lại danh tính/cache hậu merge theo Mục XXIII mà vẫn bảo toàn Candidate 165 lịch sử.

### 14. Post-merge Full T3 có PASS không?
**`NOT_EXECUTED`** ([`POST_MERGE_FULL_T3_REPORT.json`](POST_MERGE_FULL_T3_REPORT.json)). Kết quả Full T3 Run #2 `15,843 passed / 0 failed` trên `e22083487` là bằng chứng của WT3 trước hợp nhất, không dùng thay cho kiểm chứng `main` sau merge.

### 15. Gemini runtime removal có được bảo toàn không?
**Có trên WT3** (`backend/app/ai/gemini.py` = vắng, `0` Gemini SDK trong `requirements.txt`, `0` URL/import Gemini trong `backend/app/`, `ALLOW_LIVE_AI = 0`). Lưu ý khi merge `main` sau này: `origin/main` vẫn còn `gemini.py`, nên phải giải quyết conflict giữ nguyên việc gỡ Gemini của WT3.

### 16. Model 2 có thực sự tham gia default runtime không?
**Có trên Candidate 165.** Ngoài các bài test HTTP trong Candidate 165, lần thực thi kiểm chứng trực tiếp trên tuyến sản phẩm thật `prepare_local_slm_v9_hybrid` ở run này cho thấy các ca đủ điều kiện đều nạp `axo-construction-policy@v5` (`bd190eae...`) với `policy_calls` thật (`1..12` lượt gọi). Trên `main` hậu merge: **`NOT_EXECUTED`**.

### 17. M0 fallback có hoạt động không?
**Có trên Candidate 165** (`AXO_MODEL2_ADVISOR_MODE=off`, artifact thiếu/sai SHA-256, `SWITCH_TO_M0_AFTER_FIRST_PLAN`, và `SWITCH_TO_M0_ON_STALL` tại `policy_calls=24` được xác minh trực tiếp trên `P75_47_mg_rtri`); trên `main` hậu merge: **`NOT_EXECUTED`**.

### 18. `main` đã được push chưa?
**Chưa (`REMOTE_MAIN_PUBLISHED = NO`, `NOT_AUTHORIZED` / `NOT_EXECUTED`).** Xem [`REMOTE_PUSH_RECEIPT.json`](REMOTE_PUSH_RECEIPT.json).

### 19. Remote SHA có khớp exact tested `main` commit không?
**Không áp dụng / Chưa thực thi (`NOT_EXECUTED`).** `origin/main` hiện ở `eb46ce6492e4354e53b1b8cc526a3de67d6d02e7` (trạng thái trước tích hợp Candidate 165).

### 20. Session 2 cần sử dụng baseline nào?
Baseline hiện hữu đang bảo toàn là **Candidate 165** (`CACHE_VERSION=165`, `29` operators, `20` goals, `14` witness relations, `86`-dim features `a6dd514b48a50638`, `AxoV9`, `Arm_C_Runtime_Adaptive_V5`). Tuy nhiên, theo Mục XXIX của [`SESSION2_BASELINE_HANDOFF.md`](SESSION2_BASELINE_HANDOFF.md), mọi nhánh phát triển mới của Session 2 **chỉ bắt đầu từ commit `main` đã hợp nhất + hậu kiểm + push xong**; worktree cũ `dynamic-construction-planner-model2` (`e9edbd969`) đã có `100%` commit nằm trong WT3 (`0` commit riêng).

### 21. Những geometry capabilities nào cần tiếp tục phát triển?
1. **Bridge & Harness Closure (`26` ca):** Thực thi thật chứng minh **`24/26` ca đã chạy thành công cả `dynamic_construction` trên sản phẩm** (`evaluate_phase_f_model2_adoption.py` bị lỗi shim); chỉ còn **`2` ca (`ln_064`, `lfa_nf_10`)** `route_d=SERVED` nhưng hook bị `QUOTE_NOT_IN_SOURCE` do lệch provenance sau normalizer (giữ nguyên Source Gate, sửa alignment).
2. **Orthogonal Projections (`ln_057..ln_063`, `7` ca):** Thêm toán tử/tiền đề hình chiếu trực giao trong `construction/`.
3. **Curved Geometry (`lfa_nf_04..09`, `6` ca):** Nghiên cứu dựng hình động cho nón, trụ, mặt cầu có witness + kiểm chứng L0–L4.
4. **Prospective-75 Remaining (`3/75`):** `P75_23_int_mid_sq` (`UNVERIFIED_CONSTRUCTION`), `P75_34_proj_cuboid_foot` (`NO_PLAN_FOUND_WITHIN_BUDGET`), `P75_47_mg_rtri` (`SEARCH_RESOURCE_LIMIT` tại `exp=171` sau stall `24` -> `M0`; không mặc định cần train V6).
5. **Mở rộng dài hạn:** Dựng hình phụ, giao tuyến, thiết diện, hình chiếu, đa mục tiêu, đa phương án, khối cong, Scene3D, tổng quát hóa.

### 22. Những vấn đề nào còn tồn tại trước production deployment?
1. Hoàn tất quyết định bảo mật xuất bản của Owner (`backend/.env.example` `fa87951a8d`, `22` pending entries, `32ee88c2`).
2. Giải quyết ownership trên worktree `main` (`simulation-sharing-export`, `admin-ui-polish`), thực hiện `--no-ff` merge + xử lý `13` conflict + chạy Full T3 hậu merge.
3. Cấu hình off-host external backup cho gói `8.036 GiB` model/dataset/archive.
4. Phối hợp cấu hình/tạm giữ **Vercel auto-deploy** trên `hoclieu.tech` trước khi push `origin/main`.
5. Cấu hình Docker host (`libgomp1`, persistent GGUF volume, `4 vCPU/4 GiB`), đối soát Alembic migration (`c7e3a1f9d2b4` + nháp `e1b4c9d7a2f8`).
6. Triển khai `LocalImageOcrBoundary` cho ảnh scan (hiện fail-closed `503`), đánh giá độc lập `H-1` (`EXTERNAL_INDEPENDENT_VALIDATION = NOT_MEASURED`), và quyết định làm sạch local path tại `model2_advisor.py:789-790` hậu merge.
