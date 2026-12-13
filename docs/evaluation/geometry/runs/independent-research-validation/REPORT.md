# Báo Cáo Kiểm Định Nghiên Cứu Độc Lập (`independent-research-validation`)

- **Wave ID:** `AXO_INDEPENDENT_RESEARCH_VALIDATION`
- **Run ID:** `independent-research-validation`
- **Worktree / Nhánh:** `<worktree_sfi>` · `feat/simulation-first-integration`
- **Subject đóng băng được kiểm định (`Candidate 168`):**
  - Docs HEAD đầu phiên: `c8731ea9c1ee6adf6a04a477a0c74686dbe0d2ef`
  - Qualified Code HEAD: `0d12515989a7863344449bf13f0c8af72acb1098`
  - Formal Freeze commit: `52179f15dcb571603cd94bf22852f7ed64cd0d94`
  - Product commit (`product-paths-excluding-test-only/1`): `fae8aa4c3b32989733ca5d3c3f7526d06390725c`
  - `CACHE_VERSION = "168"` · `ROUTE_D_CACHE_POLICY = "168:route-d:dyn:21ba81796c75"` · `187` measured files (`tree_hash = 61b39143959eb8f87a0dfd1cd2a92ffff2c429282c553726d2e23ade622f7748`) · `semantic_environment_hash = 57ad012388ff078c8864f64ee3e02f0d518bff9cfea8340c42f6ed90bf95dc6e`
- **Thay đổi mã sản phẩm:** **KHÔNG (`0` dòng thay đổi sản phẩm/trọng số/contract/freeze/C166–C168)**
- **Lượt gọi AI trả phí bên ngoài:** **`0`** (`ALLOW_LIVE_AI = 0`, `TEXT_ONLY_LOCAL_MODEL1`, `AXO_VACL_MODE = "off"`)
- **Trạng thái dừng quản trị:** **`INDEPENDENT_RESEARCH_VALIDATION_OWNER_REVIEW`**

> [!IMPORTANT]
> **Phán quyết trung thực & Ranh giới bất biến (`Candidate 168` preserved intact):**
> - **`INDEPENDENT_H1_VALIDATION = NOT_MEASURED`** (`BLOCKED_MISSING_EXTERNAL_H1_CORPUS_AND_PROTOCOL_PRECONDITIONS`): Không tồn tại kho đề tiếng Việt hình học 3D do tác giả con người độc lập cung cấp/duyệt kèm oracle độc lập trong kho mã hoặc `<storage_root>`; `94` dòng `anvo25/vmmu` được niêm phong giữ nguyên **`opened = 0, ocr = 0, downloaded = 0`**; `3` mẫu phê duyệt trả phí C21 (`K-1`, `S-2`, `R-1`) giữ **`PENDING_OWNER_DECISION` / `paid_project_confirmed = false`**; không tổng hợp đề nhân tạo hay gán nhãn lại tập nội bộ làm `H-1`.
> - **`PRODUCTION_DEPLOYMENT_VERIFIED = NO`** · **`LEGACY_FULLY_RETIRED = NO`** (`RequestContract` trong `backend/app/simulation/semantic_program/route.py` giữ `COMPATIBILITY_REQUIRED`) · **`CONTINUAL_LEARNING_EFFECTIVENESS_NOT_ESTABLISHED`** (`AXO_VACL_MODE = "off"`, `Rel98` giữ nguyên) · **`TEXT_ONLY_LOCAL_MODEL1`** · **`BACKEND_DEPLOYMENT_PENDING`**.

---

## 1. Xác Minh Subject & Chuỗi Provenance Candidate 168 (§1)

Toàn bộ danh tính `Candidate 168` trên `WT-SFI` (`feat/simulation-first-integration`) đã được kiểm tra lại bằng máy ở trạng thái sạch (`0` chỉnh sửa mã sản phẩm, `0` gọi `freeze --freeze`):

| Thành phần danh tính | SHA / Giá trị xác minh | Vai trò trong chuỗi provenance | Trạng thái kiểm tra |
|---|---|---|---|
| **Docs HEAD đầu phiên** | `c8731ea9c1ee6adf6a04a477a0c74686dbe0d2ef` | Commit tài liệu & receipts của wave `C168` | Khớp `git rev-parse HEAD` |
| **Qualified Code HEAD** | `0d12515989a7863344449bf13f0c8af72acb1098` | Head cuối sau `refresh_pending_templates.py` v2 (`C21`), chạy đủ 5 cổng T3/L6/PG16/Chromium/Linux | Khớp lịch sử `git log` |
| **Formal Freeze commit** | `52179f15dcb571603cd94bf22852f7ed64cd0d94` | Commit đóng băng [`EVALUATION_CANDIDATE.json`](../../../semantic-benchmark/EVALUATION_CANDIDATE.json) | Hợp lệ (`2026-12-13T04:31:01+00:00`) |
| **Product commit** | `fae8aa4c3b32989733ca5d3c3f7526d06390725c` | Commit chạm `measured_system` gần nhất (`backend/app/library/catalog.py`) | Hợp lệ (`git_head_provenance = True`) |
| **`freeze_evaluation_candidate.py --verify`** | `187` files · `61b39143959eb8f87a0dfd1cd2a92ffff2c429282c553726d2e23ade622f7748` | Xác minh `EVALUATION_CANDIDATE.json` với mã hiện tại | **PASS (`exit 0`)** |
| **`freeze_evaluation_candidate.py --verify-historical`** | `fae8aa4c3` · `187` files · `61b39143959eb8f8...` | Xác minh snapshot đóng băng lịch sử tại đúng `product_commit` | **PASS (`exit 0`)** |
| **`lock_cache_identity.py --verify`** | `CACHE_VERSION = "168"` · `57ad012388ff078c8864f64ee3e02f0d518bff9cfea8340c42f6ed90bf95dc6e` | Xác minh [`cache_identity.lock.json`](../../../../../backend/cache_identity.lock.json) | **PASS (`exit 0`)** |
| **Bản đóng băng lịch sử `C166` & `C167`** | `archive/prior-EVALUATION_CANDIDATE-166.json`, `prior-EVALUATION_CANDIDATE-167.json`, `prior-cache_identity.lock-167.json` | Bảo toàn nguyên vẹn trong [`archive/`](../../../semantic-benchmark/archive/) | **Nguyên vẹn 100%** |

*Ghi chú phạm vi:* Toàn bộ 5 cổng kiểm chuẩn kỹ thuật đã hoàn tất ở `0d1251598` ([`qualification_receipts.json`](../final-integration-construction-quality-qualification/qualification_receipts.json)); vì mã sản phẩm không đổi (`0` diff dưới `backend/` hay `frontend/`), **không chạy lại Full T3**.

---

## 2. Giải Quyết Tính Nhất Quán Bằng Chứng & Lớp Đính Chính Chính Thức (§2)

Mọi bằng chứng đối soát máy cho hai câu hỏi §2 và kiểm tra mở rộng toàn bộ 40-ký-tự SHA trong hồ sơ `final-integration-construction-quality-qualification/` được lưu tại [`evidence_consistency_correction_receipt.json`](evidence_consistency_correction_receipt.json). **Không sửa một byte nào trong thư mục bằng chứng lịch sử `final-integration-construction-quality-qualification/`**; thay vào đó ban hành lớp đính chính (`Correction Layer`) chính thức gắn quan hệ `CORRECTS` / `CORRECTED_BY` trong [`docs/EVIDENCE_INDEX.md`](../../../../EVIDENCE_INDEX.md).

### 2.1. Danh tính nguồn UI `main` (`64cd61b9c677` vs `64cd61b9cb6c`) & Rà soát toàn bộ SHA hồ sơ C168

- **Kết luận xác minh Git:** Commit nguồn hợp pháp trên nhánh `main` là **`64cd61b9c67757012584d2adc3a9d4fd4f422b51`** (tree `e71df9ac8ce9094ab46d8c7053375bbb1ed8a1f0`, `fix(ui): refine composer corners and library illustration sizing`), đồng thời là parent thứ 2 của merge commit `3f049e7589a9cd59ebed6497ad3e58c6fde87d6c` (tổ tiên trực tiếp của `0d1251598`). Chuỗi `64cd61b9cb6c8e0f1055a2e711f4c7fb11eb6968` **không tồn tại** trong CSDL đối tượng Git (`INVALID_OBJECT`).
- **Kiểm tra chủ động các trường hợp tương đương:** Khi quét toàn bộ chuỗi hex 40 ký tự trong `final-integration-construction-quality-qualification/{run.json,REPORT.md,qualification_receipts.json,candidate_168_manifest.json,H1_READINESS_CHECKLIST.md,PRODUCTION_READINESS_CHECKLIST.md}`, phát hiện **4 lỗi gõ nhầm hậu tố 31 ký tự sau 9 ký tự tiền tố hợp lệ** (tất cả 9 commit sản phẩm/freeze/qualified/base/C167/security merge còn lại đều hợp lệ tuyệt đối):

| Vị trí tài liệu C168 | SHA 40 ký tự đã ghi (không hợp lệ) | Tiền tố 9 ký tự | SHA 40 ký tự xác thực từ Git | Ảnh hưởng lên mã / qualification |
|---|---|---|---|---|
| `REPORT.md`, `run.json` (`source_commit_64cd61b9c`) | `64cd61b9cb6c8e0f1055a2e711f4c7fb11eb6968` | `64cd61b9c` | **`64cd61b9c67757012584d2adc3a9d4fd4f422b51`** | Không — chỉ là lỗi chép tay tài liệu |
| `run.json` (`merge_3f049e758`) | `3f049e758c9917e6451e95679ee49093e15c749d` | `3f049e758` | **`3f049e7589a9cd59ebed6497ad3e58c6fde87d6c`** | Không — tree `5cfb72b47...` hợp nhất đúng |
| `run.json` (`handoff_docs_merge_266efa91f`) | `266efa91fc221c970793259ef94f04f7c1477f4d` | `266efa91f` | **`266efa91f9b1bd63cc8e0b1785855edc4e30c7d5`** | Không — merge đúng `b49cfc8b9` + `9c802e16d` |
| `run.json` (`handoff_docs_tip_9c802e16d`) | `9c802e16d70415fc7fd0b92fd4302aa3f72d5d09` | `9c802e16d` | **`9c802e16d17b94886cc1a974bbd64ddeb9cb000f`** | Không — tài liệu handoff Product Security hợp lệ |

### 2.2. Đối chiếu `Runtime Identity` (`9f788f665d6a7308...`) vs `Measured-System Identity` (`61b39143959eb8f8...`)

- **Cơ chế tính trùng nhau 100%:** Kiểm tra trực tiếp [`run_s2_student_language_pilot.py`](../../../../../backend/scripts/run_s2_student_language_pilot.py) và `run_paired_route_evaluation.py` xác nhận `runtime_identity()["measured_system"]` dùng **cùng một hàm băm cây 187 tệp (`MEASURED_SYSTEM_PATHS`)** như `freeze_evaluation_candidate.py`. Không tồn tại hai cơ chế băm khác nhau.
- **Lý do chênh lệch — hai ảnh chụp theo trình tự thời gian (trước vs sau `fae8aa4c3`):**
  1. Ở lần làm mới thứ 1 (`bc524ddaa` / `38066c2b5`, **trước** khi commit `fae8aa4c3` sửa `backend/app/library/catalog.py` sync `history_id = "h12snrp1"`), `refresh_pending_templates.py` ghi [`pending_template_refresh.json`](../final-integration-construction-quality-qualification/pending_template_refresh.json) với `runtime_identity_measured_system = 9f788f665d6a73081adaf40572462dccc87fee46adfb2d54d11578a3de1a671d`.
  2. Sau khi `fae8aa4c3` đổi `backend/app/library/catalog.py` (nằm trong `MEASURED_SYSTEM_PATHS`), cây 187 tệp đổi sang `61b39143959eb8f87a0dfd1cd2a92ffff2c429282c553726d2e23ade622f7748` và được đóng băng lại tại `52179f15d`.
  3. Vì `refresh_pending_templates.py:41` **cấm ghi đè biên nhận cũ**, lần chạy thứ 2 (`0d1251598`) ghi sang [`candidate_168_refresh_v2/pending_template_refresh.json`](../final-integration-construction-quality-qualification/candidate_168_refresh_v2/pending_template_refresh.json), lưu rõ bước chuyển `before: 9f788f66... -> after: 61b39143...`.
  4. Kiểm tra thực tế cả 3 template C21 đang hoạt động ([`k1`](../hybrid-master-backend-replacement/k1-owner-approval.template.json), [`s2`](../hybrid-master-backend-replacement/s2-owner-approval.template.json), [`r1`](../hybrid-master-backend-replacement/r1-owner-approval.template.json)): cả 3 đều đang giữ **`61b39143959eb8f87a0dfd1cd2a92ffff2c429282c553726d2e23ade622f7748`**, `owner_decision = "PENDING_OWNER_DECISION"`, `paid_project_confirmed = false` — **nhất quán 100%** với `EVALUATION_CANDIDATE.json` và `runtime_identity()`.

---

## 3. Kiểm Định Điều Kiện Tiên Quyết `H-1` & Chống Nhiễm Tập Độc Lập (§3, §8, §9)

Trước khi mở bất kỳ dữ liệu `H-1` nào, toàn bộ kho mã nguồn, các worktree và `<storage_root>` đã được kiểm kê không chạm nội dung đề (`0` file đề/đáp án `H-1` bị đọc), đồng thời chạy kiểm thử công cụ nội bộ và biên nhận tiền kiểm tại [`h1_preflight_and_integrity_receipt.json`](h1_preflight_and_integrity_receipt.json):

- `score_independent_holdout_equivalence.py integrity` → `exit 0` (`status = "AWAITING_INDEPENDENT_CORPUS"`, `corpus_present = false`, `h1_authoring_independence = "NOT_ESTABLISHED"`, `h1_measurement = "NOT_MEASURED"`, `live_provider_calls = 0`).
- `run_model1_independent_acceptance.py self-check` → **`PASSED`** · `scene_oracle.py --selfcheck` → **`scene_oracle selfcheck OK`**.

Ba giao thức kiểm định độc lập trong kho đều chưa đủ điều kiện tiên quyết, do đó trạng thái bắt buộc là **`INDEPENDENT_H1_VALIDATION = NOT_MEASURED`**:

| Giao thức trong kho | Tài liệu / Runner | Tình trạng thực tế | Lý do chặn hợp lệ (không thay thế bằng tập giả/offline) |
|---|---|---|---|
| **H-1A (`hybrid-only-independent-evaluation/1`)** | `hybrid-only-independent-evaluation-protocol.md`, `H1_PREREGISTRATION.md`, `run_s2_student_language_pilot.py`, `score_independent_holdout_equivalence.py` | **BLOCKED** (`corpus_present = false`) | (1) Chưa có file 60 đề của tác giả độc lập (`INDEPENDENT_AUTHOR_NOT_ASSIGNED_OR_CORPUS_NOT_DELIVERED`); (2) Bắt buộc Gemini live trả phí + nhánh `LLM_ONLY` `pipeline.py` đã giải thể từ C165, `paid_project_confirmed = false`; §8 cấm chạy live chưa xác nhận ngân sách và cấm thay giao thức bắt buộc live bằng offline. |
| **H-1B (`94` dòng `anvo25/vmmu` niêm phong)** | [`sealed_h1_status.json`](../independent-geometry-plane-constraints/sealed_h1_status.json) (`28f66813cb50a0eaf4b47f8bc23f25084eb4115ea1b878c017786ff809751017`) | **SEALED & BLOCKED** (`opened = 0`) | Gồm ảnh trang đề cần tải ngoài + OCR hoặc người chép/chấm độc lập; mâu thuẫn với **Scope Override `TEXT_ONLY_LOCAL_MODEL1`** (không OCR, không Cloud Vision, `ALLOW_LIVE_AI = 0`) và thiếu người phiên âm/chấm độc lập. **Đã giữ nguyên niêm phong (`opened = 0, ocr = 0, downloaded = 0`).** |
| **H-1C (`Local-Only` Text Independent Acceptance & `WT-RESEARCH` Gate E)** | [`INDEPENDENT_VALIDATION_READINESS.md`](../model1-integration-readiness/INDEPENDENT_VALIDATION_READINESS.md), [`INDEPENDENT_BENCHMARK_MANIFEST.json`](../model1-independent-acceptance/INDEPENDENT_BENCHMARK_MANIFEST.json), `run_model1_independent_acceptance.py`, `<storage_root>/research/construction-sequence-research-validation-20261213/manifests/RESEARCH_PROTOCOL.json` | **BLOCKED** (`BLOCKED_MISSING_INDEPENDENT_DATASET`, `PENDING_THRESHOLD_APPROVAL`) | Tương thích kiến trúc (`local-only-scoped`, `ALLOW_LIVE_AI = 0`, `TEXT_ONLY_LOCAL_MODEL1`) và công cụ self-check đã đạt; **nhưng không có tệp đề văn bản mới nào do giáo viên/học sinh/người thẩm định bên ngoài soạn** kèm `PROVENANCE.json` và oracle độc lập (120–160 bài theo 10 strata), ngưỡng chấp nhận vẫn `PENDING_THRESHOLD_APPROVAL`, và `WT-RESEARCH` Gate E đang chờ `EXTERNAL_HUMAN_ASSESSMENT` + tập mù ngoài. |

**Điều kiện mở khóa `H-1` hợp lệ trong đợt sau:** (1) Người/đơn vị ngoài nhóm triển khai (`teacher` / `student` / `external_auditor`) nộp bộ đề văn bản mới + `PROVENANCE.json` + oracle đã kiểm tra chéo; (2) Chạy `audit-independence` xác minh `0` trùng lặp nguyên văn/không dấu/khung cấu trúc mà không làm lộ đề cho người viết mã; (3) Owner phê duyệt ngưỡng chấp nhận và cho phép chạy **1-shot** hai cấu hình đã tiền đăng ký bên dưới trên đúng `Candidate 168`.

---

## 4. Cấu Hình Nghiên Cứu Tiền Đăng Ký Trên Candidate 168 (§4)

Toàn bộ danh tính, biến môi trường, hợp đồng và mã băm runner/scorer được khóa trước tại [`preregistered_configuration_manifest.json`](preregistered_configuration_manifest.json):

| Thành phần | Nhóm A — Release Default trong mã nguồn (`0d1251598`) | Nhóm B — Qualified Research Opt-In (`P11 + Rel98`) |
|---|---|---|
| **`HYBRID_ROUTE_MODE` / `default_route_mode` / `ALLOW_LIVE_AI`** | `local-only-scoped` / `HYBRID` / `0` | `local-only-scoped` / `HYBRID` / `0` |
| **Phạm vi đầu vào (`Scope Override`)** | `TEXT_ONLY_LOCAL_MODEL1` (`.docx`/`.pdf` text `vlm_calls=0`; ảnh `503`) | `TEXT_ONLY_LOCAL_MODEL1` |
| **Model 1 key & GGUF SHA-256** | `qwen3-0.6b-axo-v9-q4_k_m` (`active_model.json` + `V9_LOCAL_SLM_MODEL_KEY`, SHA `73f1484b08b97ed2a1f44e32bcf6610210c7fda51567c4cd0a03d98dffc6cc35`; hằng fallback `DEFAULT_LOCAL_SLM_MODEL_KEY = "qwen3-0.6b-q4_k_m"`) | `p11-r2-mixed-q5_k_m` (SHA `c8fdc5b7c70d67228af939cfd9545ff439efcd7dc058b798d256e10b73bd4583`) |
| **Runtime profile / Wire / Recovery** | `b2` / `v9_dict` / `off` | `p4` / `capability_dual_v10_r2` / `off` |
| **`AXO_DYNAMIC_CONSTRUCTION_MODE` & `max_plans`** | `experimental` (mặc định hiệu lực tại `integration.py:371`) / `3` | `experimental` / `3` |
| **Search engine (`policy.py`)** | `optimized` (`DEFAULT_SEARCH_ENGINE`) | `optimized` (kèm biến thể opt-in `optimized-s2-cinsl-symbolic`) |
| **Model 2 Advisor & Profile** | `DEFAULT_MODEL2_ADVISOR_MODE = "trained_policy"`, `DEFAULT_MODEL2_POLICY_PROFILE = "v5_shipped"` (`axo-construction-policy-v5.json`, file SHA `bd190eae346bbe7b3064447f5288822a0c9d4e7c43820bdbcaf4a2da3f479abb`, weights `cbea582ad711c742fc0fa56333d1e406043749f08a1e493ed340885a74a43f04`) | `trained_policy`, **`unified_rel98_consolidated`** (`Rel98`, 99 tham số tuyến tính: file SHA `efc30dde0009fd618a536361a2aa4e28602f3fa5d58461e28a0a2338fdf92580`, weights `3417fb2678a680d945e5b121e6b9a0455e6a63832c73aaff55b46b8d2a4b6bca`), hoặc `ms_v1_scoped` (`Selected_MS_V1_Integrated`, `e0c2a816...` / `b5ea3548...`) |
| **`AXO_VACL_MODE`** | `off` (`DEFAULT_VACL_MODE = "off"`) | `off` |
| **Operator contracts** | `v1 = a6dd514b48a50638` · `v2 = be5d09cbf387319c` | `v1 = a6dd514b48a50638` · `v2 = be5d09cbf387319c` |
| **Cache policy (`H-1` tắt cache `use_cache = false`)** | `168:route-d:dyn:21ba81796c75` (`CACHE_VERSION = "168"`) | `168:route-d:dyn:21ba81796c75` (`CACHE_VERSION = "168"`) |

**Mã băm LF SHA-256 bộ chạy & bộ chấm đã khóa:** `score_independent_holdout_equivalence.py` (`24be7ec5ed33f07b...`) · `run_model1_independent_acceptance.py` (`b48d0becbb6bf858...`) · `scene_oracle.py` (`a73bc2cf7d267958...`) · `run_s2_student_language_pilot.py` (`b10c6bb0dfc97293...`) · `score_s2_student_language_pilot.py` (`8c330bd493f9d401...`) · `run_paired_route_evaluation.py` (`20fedd50068611cc...`) · `evaluate_independent_construction_v2.py` (`67232b661781f7e0...`).

---

## 5. Tổng Hợp Bằng Chứng Đối Chứng Đã Có Từ SS1, SS2, `WT-RESEARCH` & Tích Hợp SFI (§5–§7)

> [!WARNING]
> **Phân giới phạm vi nghiêm ngặt (§7):** Toàn bộ các bộ dữ liệu dưới đây thuộc nhóm hồi quy nội bộ đã phơi nhiễm (`EXPOSED_INTERNAL_REGRESSION`), tập phân tách nội bộ (`INTERNAL_DISJOINT_GENERALIZATION` / `Pooled_NonDev_Internal`), hoặc tập tiền đăng ký nội bộ Class B (`Holdout-7`, `Prospective-75`). **Tuyệt đối không trộn các con số này với `H-1` (`NOT_MEASURED`) và không coi đây là kiểm định độc lập bên ngoài (Class C).**

### 5.1. Bằng chứng Model 1 — Hiểu đề tiếng Việt & An toàn Source Gate

| Nhánh / Chiến dịch | Tập & Cấp bằng chứng | Kết quả tổng / Dương tính | Tập con gọi SLM thực sự (dương) | Âm tính từ chối / Sai phục vụ | Nguồn gốc |
|---|---|---|---|---|---|
| **SS1 `/8` (`AxoV7` vs `Orig`)** | `C60_BLIND_NLU` (`INTERNAL_DISJOINT_GENERALIZATION`) | `13/42` (`30.95%`) cả Config B/C/D vs `12/42` parser | `+1` (`c60_L14`, `0` khác biệt giữa base `Orig` & fine-tuned `AxoV7`, `p = 1.0`) | `13/13` an toàn · **`0` wrong** | [`INDEPENDENT_DATASET_PROTOCOL.md`](../independent-validation-local-ai-production-readiness/INDEPENDENT_DATASET_PROTOCOL.md) |
| **SS1 `/8`** | `EXTERNAL17` (`17` bản chép đề thi/viết tay) | `12/12` (`100.0%`) | `0` (tất cả qua parser/det) | `5/5` an toàn · **`0` wrong** | Như trên |
| **SS1 `/19` & Acceptance (`AxoV9`)** | `Holdout-7` (`58+22`, trước → sau sửa `/16–/19`, **EXPOSED**) | `46/58 (79.31%)` lúc còn mù → `57/58 (98.28%)` sau sửa | `25/58` lúc mù → `56/58` cô lập sau sửa | `22/22` an toàn · **`0` wrong** | [`FINAL_ACCEPTANCE_REPORT.md`](../model1-independent-acceptance/FINAL_ACCEPTANCE_REPORT.md) |
| **SS1 Acceptance (`AxoV9`)** | `Gen-30` (`20+10`, **INTERNAL_DISJOINT_ONLY**) | `20/20` (`100%`) | `19/20` (`95.0%`) cô lập, `0` gộp thêm ngoài B | `10/10` an toàn · **`0` wrong** | Như trên |
| **SS1 Final Stabilization (`P11 r2` `Arm H` & `AxoV10-R`)** | `IP3-41` (`EXPOSED`, r2 sau siết `qty_tokens`) | `29/41` (`P11 r2`) vs `41/41` (`AxoV10-R`) | `7` hallucinated `perpendicular_line_plane` trên `oblique_prism` bị Source Gate chặn | **`0` wrong** | `<storage_root>/research/SS1/final-stabilization-handoff-20261207/REPORT.md` |
| **SS1 Final Stabilization (`P11 r2` `Arm H`)** | `Live-24` (`20+4`) & `PostPub-54` (`42+12`, **EXPOSED**) | `15/20` (`Live-24`) · `39/42` (`PostPub-54`) | **`0/3`** (`Live-24`) · **`1/4`** (`PostPub-54` qua SLM; `5/5` bounded fallback phục hồi `0`) | `4/4` & `12/12` an toàn · **`0` wrong** | `<storage_root>/research/SS1/final-stabilization-handoff-20261207/LIVE_CYCLE2_POSTPUB_54_H2H_E2E.json` |
| **SFI Candidate `168` (`P11 Q5 p4` Linux `4c/4G`)** | `7` Teacher + `3` parallel Student (`EXPOSED_PROBE`) | `7/7` Teacher · `3/3` Student | `P13A-PAR-08` (`cos² = 3/4`) qua `LOCAL_SLM_GROUNDED` (`1` call) | RBAC & `.png 503` đạt · **`0` wrong** | [`qualification_receipts.json`](../final-integration-construction-quality-qualification/qualification_receipts.json) |

**Kết luận tổng hợp Model 1:** Hệ thống kết hợp Local Parser + Normalizer + Source Gate bảo vệ **an toàn tuyệt đối (`0` wrong-served trên các tập chính; `1` ca cũ `Fresh-72` thuộc tập legacy 1077 trước đó được ghi nhận riêng là `70/72`)**, nhưng năng lực hiểu câu diễn đạt tự nhiên thực sự phải rơi vào SLM `0.6B` vẫn thấp (`30.95%` trên `C60`, `0/3` `Live-24`, `1/4` `PostPub-54`, `2/28` `Prospective-75_text` trong GDCFQ/SFI).

### 5.2. Bằng chứng Symbolic Planning (`M0`) & Learned Ranking (`Model 2`: `B2a/B2b` vs `Rel98` vs `ResMLP16` vs `V5`)

Nghiên cứu đối chứng kiểm soát trên `WT-RESEARCH` (`cf969a9ee`, có nhân hình học, 35 toán tử, `39` mục tiêu cụ thể / `40` `ALL_GOAL_KINDS`, `prerequisites.py`, `planner.py`, `policy.py`, `verifier.py` trùng khớp từng bit với `Candidate 168` `0d1251598`) trên tập kiểm chứng nội bộ tách hoàn toàn khỏi `development_185` (`Pooled_NonDev_Internal`: `338` ca dương + `58` ca âm, `183` cụm lịch sử / `196` cụm graph 2-WL, tổng `5,248` dòng chạy `8` nhánh × `10` tập):

| Nhánh đối chứng | Giải được (`338` dương) | Từ chối an toàn (`58` âm) / `wrong` | `fp_mean` (`337`/`331` giải chung) | `tot_mean` | `wall_ms` `170` ca (Latin `5×5`) | `p95` / Ca | Nguồn chi tiết |
|---|---:|---:|---:|---:|---:|---:|---|
| **`B0_nosort`** (mù, không heuristic) | `331/338` | `58/58` / `0` | `16.2054` | `—` | `—` | `—` | `<storage_root>/research/construction-sequence-research-validation-20261213/REPORT.md` |
| **`B0`** (mù + sort cố định) | `331/338` | `58/58` / `0` | `16.1601` | `25.5710` | `6,639.59 ms` (`1.6576×`) | `241.66 ms` | `RUNTIME_BREAKDOWN_RQ2.json` |
| **`B1` (`M0` Symbolic AND/OR `h_strat`)** | **`337/338`** | **`58/58` / `0`** | `6.2760` (`6.0876` trên `331`) | `17.0415` | **`4,005.60 ms` (`1.0000×`)** | `63.25 ms` | `STATISTICAL_ANALYSIS_ITEM_AND_CLUSTER.json` |
| **`B5_V5` (`v5_shipped`, 86D)** | `337/338` | `58/58` / `0` | `5.8398` | `—` | `—` | `—` | `<storage_root>/research/construction-sequence-research-validation-20261213/REPORT.md` |
| **`B2a` (29 ưu tiên handcrafted thuần, 0 train)** | `337/338` | `58/58` / `0` | `4.7092` (`-24.96%` vs `B1`) | `16.3323` | `4,135.35 ms` (`1.0324×`) | `64.80 ms` | `CONTRIBUTION_AND_TITLE_ASSESSMENT.json` |
| **`B2b` (tinh chỉnh 4 nhóm trên `dev185` không trùng ID)** | `337/338` | `58/58` / `0` | `4.6973` (`-25.15%` vs `B1`) | `16.3323` | `—` | `—` | Như trên |
| **`B3` (`Rel98`, 99 tham số tuyến tính, 55 khác 0)** | `337/338` | `58/58` / `0` | **`4.5074`** (`-28.18%` vs `B1`; **`-4.29%` vs `B2a`**) | **`15.9436`** | `4,028.44 ms` (`1.0057×`) | **`60.97 ms`** | Như trên + `RUNTIME_BREAKDOWN_RQ2.json` |
| **`B4` (`ResMLP16`, 1.699 tham số phi tuyến)** | `337/338` | `58/58` / `0` | `4.5935` (`0W/325T/12L` vs `Rel98`) | `16.2997` | `4,234.22 ms` (`1.0571×`) | `66.10 ms` | Như trên |

- **Các phát hiện quan trọng nhất (gồm cả bằng chứng không ủng hộ):**
  1. **M0 Symbolic là động lực chi phối:** M0 giải thêm `+6` bài mà tìm kiếm mù `B0` bó tay (`max_depth=8` / budget), cắt **`-62.33%`** mở rộng Stage A (`203W/119T/9L`, Wilcoxon `p_Holm = 5.83e-31`, cụm 2-WL `K = 192` `p_Holm = 2.40e-4`) và giảm **`-39.67%`** thời gian chạy thực (`6.64s -> 4.01s`).
  2. **Handcrafted 98D (`B2a`) chiếm `88.6%` phần giảm thêm:** Chỉ với 29 quy tắc ưu tiên miền không huấn luyện, `B2a` đã đạt `-24.96%` so với `B1` (`102W/235T/0L`, cụm WL `p_Holm = 2.40e-4`).
  3. **`Rel98` thắng khiêm tốn nhưng thực chất trên cụm tổng hợp (`-4.29%` vs `B2a`):** `30W/304T/3L`, item `p_Holm = 2.05e-5`, cụm lịch sử `K=183` `p = 0.00995`, cụm 2-WL `K=196` `p = 0.00157` (`cos(B3, B2a) = 0.1674`, nổi bật ở mặt cắt cầu `FIN_SPH_CS_*` giảm `28 -> 15 -> 9` và chóp 3 mục tiêu `19 -> 13 -> 9`). Phép nhân vô hướng `Rel98` tốn đúng **`2.97 ms` (`0.07%` thời gian thực thi)** trong chế độ unfused, còn trích xuất 98 đặc trưng chiếm **`236.87 ms`** (`98.8%` thời gian policy). **Tuy nhiên** từng tập con đơn lẻ ngoài `Holdout_150` đạt `p_Holm >= 1.0` (chưa đủ lực thống kê từng tập), không thắng trên khối tròn xoay (`8/8` bằng `B1`, `2/2` lồng nhau đều đụng `max_depth=8`), và `43/98` đặc trưng (gồm `18` đặc trưng chỉ-trạng thái) bị triệt tiêu đúng `0.0` trong loss tuyến tính cùng trạng thái.
  4. **Phi tuyến `ResMLP16` thua nhẹ `Rel98`:** `+0.0861` Stage-A (`0W/325T/12L`, item `p = 4.88e-4`, nhưng cấp cụm WL `K=196` là `p = 0.0625` chưa kết luận ở mức cụm), suy luận chậm hơn (`39.43 ms` vs `2.97 ms`, `5.37×` dung lượng).
  5. **Chất lượng & Khiếm khuyết chuỗi dựng thật:** `337/337` đạt `L0–L3` không cache và `48/48` bất biến Witness-Only (`compute_scalar_answer=False`); tích hợp `Candidate 168` (`0d1251598`) đạt **`211/211`** `L1=L2=L4=L6` (`0` hình phụ thừa, `0` phương án trùng lặp, `0` rò ID máy) và `k2_k4` (`20` bài / `41` phương án) đạt `1,108.81 ms` với `Selected_MS_V1_Integrated` (so với `1,712.84 ms` route off và `1,373.59 ms` `trained_policy`). **Song** khi kiểm `Scene3D L4` trên toàn bộ `Pooled_NonDev_Internal` ở `WT-RESEARCH`, `4/337` ca `FIN_MIX_H3_00..03` lộ lỗi liên tục bước 2 (`H_S` tham chiếu `mp_base` chưa dựng) và replay LOO cho thấy `49/337` (`14.54%`) bước `op.plane_through_three_points` trên mặt đỉnh sẵn có có thể lược về mặt vận hành vì `evaluate_goal_if_witnessed` tự giải được từ 3 đỉnh.

### 5.3. Phân tách hiệu năng theo tầng trên phần cứng kiểm thử (§6 Performance)

*Không dùng thời gian Planner làm thời gian toàn hệ thống; mọi hạng mục chưa đo ghi rõ `NOT_MEASURED`, tuyệt đối không gán bằng `0`.*

| Tầng đo lường | Phần cứng / Môi trường | Số đo thực tế đã xác minh | Nguồn bằng chứng |
|---|---|---|---|
| **Deterministic Parser / Route** | Win11 Host (`i5-11400H`), warm uncached (`n=30`) | `p50 = 34.989 ms`, `p95 = 48.346 ms`, `p99 = 53.792 ms` | [`FINAL_ACCEPTANCE_REPORT.md`](../model1-independent-acceptance/FINAL_ACCEPTANCE_REPORT.md) |
| **Model 1 SLM Extraction (`AxoV9 6T`)** | Win11 Host, warm uncached (`n=20`), `ALLOW_LIVE_AI=0` | `p50 = 3,110.694 ms`, `p95 = 4,424.623 ms`, `p99 = 5,565.615 ms`, Peak Combined RSS **`971.67 MiB`** | Như trên |
| **Model 1 SLM + End-to-End (`P11 Q5 p4`)** | Docker Linux `--cpus=4 --memory=4g --network=none` trên `Candidate 168` (`0d1251598`) | `P13A-PAR-08` (`1` call): `typed_fact_ai_ms = 4,056.85 ms`, End-to-End `9,110.19 ms`; toàn batch 7+3 Peak cgroup **`1,133.58 MiB`**, `oom = 0`, `34.39s` | [`qualification_receipts.json`](../final-integration-construction-quality-qualification/qualification_receipts.json) |
| **Planner `M0` (`B1`) vs `Rel98` (`B3`)** | Win11 12-CPU Latin square `5×5` (`170` ca dương, CPU yên tĩnh) | `B1`: tổng `4,005.60 ms` (`mean = 23.56 ms`, `med = 14.02 ms`, `p95 = 63.25 ms`); `B3`: tổng `4,028.44 ms` (`1.0057×`, `med = 15.44 ms`, `p95 = 60.97 ms`) | `RUNTIME_BREAKDOWN_RQ2.json` |
| **Model 2 Feature vs Linear Inference** | Như trên (unfused `170` ca, `261` policy calls) | `feature_ms_total = 236.866 ms` (`98.8%` policy), `inference_ms_total = 2.970 ms` (`0.07%` tổng thời gian; `ResMLP16` = `39.426 ms`) | `RUNTIME_BREAKDOWN_RQ2.json` |
| **Exact Kernel & Goal Verify (`B1`)** | Như trên (`170` ca) | `exact_verify_ms = 976.58 ms` + `goal_match_ms = 836.11 ms` (gộp tổng hợp `~45%` thời gian Search) | `RUNTIME_BREAKDOWN_RQ2.json` |
| **Scene3D Compilation (`I7`)** | `WT-SFI` L6 `Selected_MS_V1_Integrated` (`36` ca mẫu) | `scene3d_bundle_compile_ms = 421.22 ms` (`~11.7 ms/ca` trong luồng `unprofiled_wall_ms = 1,979.33 ms`) | [`qualification_receipts.json`](../final-integration-construction-quality-qualification/qualification_receipts.json) |
| **Tải lớp học / VPS thật / 4–8 GiB vật lý / `H-1` tokens & latency** | Ngoài môi trường dev/Docker 4c/4G hiện có | **`NOT_MEASURED`** | [`PRODUCTION_READINESS_CHECKLIST.md`](../final-integration-construction-quality-qualification/PRODUCTION_READINESS_CHECKLIST.md) |

---

## 6. Trả Lời Đầy Đủ 20 Câu Hỏi Nghiên Cứu & Công Bố (§12)

1. **Candidate nào đã được đánh giá?**
   **Frozen Candidate 168** tại commit đóng băng [`EVALUATION_CANDIDATE.json`](../../../semantic-benchmark/EVALUATION_CANDIDATE.json) `52179f15dcb571603cd94bf22852f7ed64cd0d94`, product commit `fae8aa4c3b32989733ca5d3c3f7526d06390725c`, qualified HEAD `0d12515989a7863344449bf13f0c8af72acb1098`, docs HEAD `c8731ea9c1ee6adf6a04a477a0c74686dbe0d2ef` (`CACHE_VERSION = "168"`, `187` measured files, tree hash `61b39143959eb8f8...`). Vì thiếu corpus `H-1` độc lập bên ngoài, `Candidate 168` mới hoàn tất **tiền kiểm toán kỹ thuật & preflight `H-1`** (`0` truy cập dữ liệu `H-1`), còn dữ liệu thực nghiệm đối chứng kế thừa hợp lệ từ 5 cổng `C168` (`0d1251598`), `WT-RESEARCH` (`cf969a9ee`, nhân symbolic trùng byte với `0d1251598`) và SS1 (`4b01d10a1`).

2. **Danh tính subject có nhất quán với Candidate 168 không?**
   **Có — nhất quán 100% sau đính chính lớp tài liệu.** Cả `freeze --verify`, `--verify-historical` (`fae8aa4c3`) và `lock_cache_identity --verify` (`57ad012388ff078c...`) đều `exit 0`. Bốn chuỗi SHA 40 ký tự gõ nhầm hậu tố trong hồ sơ C168 (gồm `64cd61b9cb6c...` vs `64cd61b9c67757012584d2adc3a9d4fd4f422b51`) đã được chứng minh chỉ là lỗi chép tay tài liệu không đụng chạm Git tree thật; còn `9f788f66...` vs `61b39143...` chỉ là hai ảnh chụp trước và sau commit `fae8aa4c3` của cùng một hàm băm `runtime_identity()["measured_system"]`.

3. **`H-1` có bảo toàn tính độc lập không?**
   **Có — được bảo toàn nguyên vẹn ở trạng thái chưa mở (`INDEPENDENT_H1_VALIDATION = NOT_MEASURED`).** Kho `94` dòng VMMU niêm phong giữ `opened = 0, downloaded = 0, ocr = 0`; `score_independent_holdout_equivalence.py integrity` xác nhận `corpus_present = false`; không có đề/đáp án `H-1` nào bị đọc, không tạo đề tổng hợp giả danh `H-1`, không gán nhãn tập nội bộ thành `H-1`.

4. **Cấu hình thực tế nào được sử dụng?**
   Trong kiểm định preflight này dùng `ALLOW_LIVE_AI = 0`, `HYBRID_ROUTE_MODE = "local-only-scoped"`, `TEXT_ONLY_LOCAL_MODEL1`, `AXO_VACL_MODE = "off"`, `0` lệnh sửa sản phẩm. Hai cấu hình đối chứng cho lần mở `H-1` sắp tới đã được tiền đăng ký và khóa hash tại [`preregistered_configuration_manifest.json`](preregistered_configuration_manifest.json): **Nhóm A (Release Default)** (`qwen3-0.6b-axo-v9-q4_k_m` `73f1484b...`, `b2`, `v9_dict`, recovery `off`, `AXO_DYNAMIC_CONSTRUCTION_MODE = "experimental"`, `max_plans = 3`, `optimized`, `v5_shipped`) và **Nhóm B (Qualified Research Opt-In)** (`p11-r2-mixed-q5_k_m` `c8fdc5b7...`, `p4`, `capability_dual_v10_r2`, recovery `off`, `Rel98` `efc30dde...`/`3417fb26...` hoặc `ms_v1_scoped`, `AXO_VACL_MODE = "off"`).

5. **Kết quả hiểu đề toán tiếng Việt ra sao?**
   - **Trên `H-1` độc lập bên ngoài:** **`NOT_MEASURED`**.
   - **Trên các tập nội bộ/đối chứng đã có (SS1 & C168):** Thành công cao khi câu văn khớp văn phạm tất định + bình chuẩn hóa (`Holdout-7` sau sửa `57/58`, `Gen-30` `20/20`, `EXTERNAL17` `12/12`, `Live-24` `15/20`, `PostPub-54` `39/42`, `Legacy 13` `1072/1077`), luôn giữ **`0` wrong-served** trên mọi tập từ `/8` tới C168 nhờ Source Gate; **nhưng yếu rõ rệt** ở các ca thực sự cần SLM `0.6B` (`C60_BLIND_NLU` `13/42 = 30.95%` và `0` cải thiện ròng do fine-tune `AxoV7`; `Live-24` SLM `0/3`; `PostPub-54` SLM `1/4`; `Prospective-75_text` `2/28`).

6. **Kết quả sinh chuỗi bước dựng ra sao?**
   - **Trên `H-1` độc lập:** **`NOT_MEASURED`**.
   - **Từ biểu diễn có cấu trúc (`Pooled_NonDev_Internal`, `WT-RESEARCH` `cf969a9ee` trùng nhân với `C168`):** M0 và tất cả nhánh ranking đạt **`337/338` (`99.70%`)** dương tính + **`58/58` (`100%`)** âm tính an toàn, **`337/337`** qua `L0–L3` không cache, trung bình `3.329` bước toán học thực sự và `6.264` bước trình bày, tìm được $\ge 2$ phương án phân biệt chuẩn hóa `sig_v2` ở `42.73%–43.92%` bài toán. Trên sản phẩm `C168` (`0d1251598`), bộ kiểm định khép kín **L6 đạt `211/211`** phương án `L1=L2=L4=L6`, `0` phụ thừa/trùng/rò ID, cùng cơ chế quay đường tròn lớn mặt cầu và `3` nhãn phương án hai đường chéo nhau.

7. **Tính đúng đắn và chất lượng bước dựng được đo bằng cách nào?**
   Kết hợp 3 tầng tách biệt: (a) **Đúng đắn toán học không phụ thuộc đáp số vô hướng:** Exact Kernel hữu tỷ + căn thức `Fraction`/`Radical` trong metric Gram + replay 5 tầng không cache `verifier.py` `L0–L4` + `Witness-Only` (`compute_scalar_answer=False`, `48/48` bất biến) + oracle đóng độc lập (`scene_oracle.py`); (b) **Chất lượng chuỗi toán học:** kiểm DAG phi chu trình, thứ tự nhân quả nghiêm ngặt, đếm bước thừa bằng loại từng bước (LOO), khử trùng phương án qua `canonical_method_signature_v2`; (c) **Chất lượng trình bày sư phạm (`Scene3D` & văn bản):** bộ validator biên dịch `19+7` (`validate_student_presentation_output`), kiểm rò đáp số Student (`response_projection.py`), kiểm L6 `211` phương án và kiểm thử trực quan Chromium (`12/12` PNG trên C168). *Lưu ý:* `pedagogical_human_validation` của giáo viên/học sinh bên ngoài vẫn **`NOT_MEASURED`**.

8. **Những trường hợp nào hệ thống thất bại?**
   - **Ở tầng Model 1 / NLU:** Diễn đạt hội thoại tự nhiên ngoài mẫu chuẩn (`C60_BLIND_NLU` `29/42` từ chối), câu trúc ngữ phức tạp/đa yêu cầu rút gọn hoặc không đơn vị kiểu `OOD` (`c60_L12` góc tù bình hành, tứ diện trực tâm đôi một vuông góc không qua mẫu, `c60_L27/30`), và ảo giác quan hệ `perpendicular_line_plane` của `P11 r2` trên `oblique_prism` (`IP3-41`: `7` ca bị Source Gate chặn).
   - **Ở tầng Symbolic / Operator / Kernel:** Chuỗi dựng dài vượt trần độ sâu `max_depth = 8` (`HOSTED_SPH_1/2`), góc nhị diện có hướng tù `[0°, 180°]` ngoài hợp đồng (`SPCSC_IQ_05_PYR_TRUE_OBTUSE_DIHEDRAL` → `UNSUPPORTED_OPERATOR`), và trường hợp `CON-04` bất khả thi toán học (`SD·PQ = 8a² != 0`).
   - **Ở tầng Presentation / L4 (`WT-RESEARCH` audit trên `Pooled_NonDev_Internal`):** `4/337` ca `FIN_MIX_H3_00..03` lỗi thứ tự bước `Scene3D` tại bước 2 (`H_S` dùng `mp_base` chưa dựng) và `49/337` bước `op.plane_through_three_points` trên đỉnh sẵn có còn dư về vận hành theo kiểm tra LOO.

9. **Những trường hợp nào từ chối đúng?**
   Mọi nhánh tích hợp đều giữ **tỷ lệ từ chối an toàn `100%` (`0` wrong-served)** trên các bộ kiểm chuẩn hiện hành: thiếu kích thước (`MISSING_DIMENSION`), mâu thuẫn hình học (`INCONSISTENT_FACTS`, vd `SD·PQ != 0`), suy biến không giao (`DEGENERATE_CONSTRUCTION`), ngữ cảnh hội thoại thiếu tiền sử hoặc Oxyz/câu chứng minh ngoài miền (`GATE_OUT_OF_SCOPE`), góc nhị diện tù ngoài miền (`UNSUPPORTED_OPERATOR`, không ép `120° -> 60°`), và ảnh tải lên trong chế độ `TEXT_ONLY_LOCAL_MODEL1` (`503 LOCAL_ONLY_CLOUD_VISION_DISABLED`).

10. **Model 1 đóng góp gì?**
    Đóng góp **bộ dự phòng cục bộ có kiểm soát khi vượt ngưỡng văn phạm parser** trên miền đã chuẩn hóa: ví dụ `P13A-PAR-08` (`cos² = 3/4`) trên Docker `4c/4G` (`LOCAL_SLM_GROUNDED`), `+2` trên `Arm D-144` & `+1` trên `Unseen-40` (C163), `+1` (`c60_L14`) trên `C60`, `BUG-A1/A2` bảo đảm span nguồn nguyên văn không tự bịa số. Tuy nhiên phần lớn độ phủ văn bản hiện tại đến từ Local Parser + Normalizer v4 + Source Gate hơn là trọng số LLM `0.6B` đơn lẻ.

11. **Model 2 đóng góp gì?**
    **`Rel98` (`99` tham số tuyến tính, `55` khác `0`) đóng góp tinh chỉnh xếp hạng hành động ứng viên học được trên trạng thái kế hoạch phức tạp**: giảm thêm **`-28.18%`** Stage-A so với `M0` (`6.2760 -> 4.5074`) và **`-4.29%`** so với đối chứng 29 quy tắc chuyên gia `B2a` (`4.7092 -> 4.5074`, cụm 2-WL `p_Holm = 0.00786`, chi phí nhân vô hướng `2.97 ms` = `0.07%` thời gian). Tuy nhiên `Rel98` **không** giải thêm bài nào so với `M0` (`0` solve wins), **không** thay thế `M0` trong việc bảo đảm tính đúng hay đa dạng nghiệm, còn biến thể phi tuyến `ResMLP16` kém nhẹ chính `Rel98`.

12. **Phần symbolic planning đóng góp gì?**
    **Là trụ cột trung tâm tạo nên cả tính đúng đắn lẫn phần lớn hiệu quả tìm kiếm:** đồ thị tiên quyết AND/OR hướng mục tiêu `M0` + `Exact Kernel` (`Fraction`/`Radical`/Gram) + bộ kiểm chứng `L0–L4` giải `337/338` (`+6` ca so với `B0`), giảm **`-62.33%`** trạng thái mở rộng (`16.16 -> 6.28`) và **`-39.67%`** thời gian chạy thực (`6.64s -> 4.01s`), bảo đảm `0` wrong-served, tách rõ thứ tự tìm kiếm / dựng toán học / trình bày, và loại bỏ phụ thuộc đáp số vô hướng (`Witness-Only 48/48`).

13. **Bằng chứng nào cho thấy phương pháp tích hợp có lợi?**
    - **An toàn & Xác minh toán học:** `0` ca bịa đáp số hay vi phạm tiên đề lọt qua `Source Gate + M0 + Exact Kernel + Response Projection` trên toàn bộ chuỗi thử nghiệm SS1, SS2 và Candidate `168` (`Full T3 16,750/2,530`, `L6 211/211`, `PG16 22/22`, `Chromium 12/12`, `Docker 4c/4G`).
    - **Hiệu quả dựng hình phân tầng rõ nguồn gốc:** Từng tầng đóng góp được đo bóc tách công bằng: `M0` đóng góp phần lớn giảm tìm kiếm (`-62.33%`), `B2a` chuyên gia thu `88.6%` phần giảm kế tiếp, `Rel98` tuyến tính đóng góp thêm `-4.29%` với chi phí suy luận `0.07%` thời gian thực thi.
    - **Thực dụng & Chi phí triển khai:** Toàn bộ pipeline chạy CPU cục bộ `0` chi phí API đám mây dưới `1.14 GiB` RAM trong Linux `4c/4G` cô lập mạng.

14. **Bằng chứng nào chưa đủ để kết luận phương pháp tốt hơn?**
    - **Thiếu hoàn toàn phép đo độc lập mù bên ngoài (`INDEPENDENT_H1_VALIDATION = NOT_MEASURED`)** — chưa có dữ liệu do giáo viên/học sinh bên ngoài soạn.
    - **Chưa có đối chứng sống bắt cặp với LLM lớn hiện hành** trên cùng `H-1` (nhánh `LLM_ONLY` đám mây đã ngừng).
    - **Các thiếu sót đối chứng trong nội bộ đã chứng minh:** `AxoV7` không thắng base `Qwen3-0.6B` trên `C60_BLIND_NLU` (`p=1.0`); `P11` trên ca dương gọi SLM còn thấp (`0/3` `Live-24`, `1/4` `PostPub-54`); `ResMLP16` không thắng `Rel98`; `Rel98` chưa đạt ý nghĩa thống kê trên từng tập con nhỏ đơn lẻ; `AXO_VACL_MODE = off` với `0` phản hồi giáo viên thật (`CONTINUAL_LEARNING_EFFECTIVENESS_NOT_ESTABLISHED`); và chưa có đánh giá sư phạm của con người trên `review_package` `36` ca / `62` phương án.

15. **Hiệu năng thực tế trên phần cứng kiểm thử là bao nhiêu?**
    - **Win11 Host (`i5-11400H`):** Đường tất định `p50 = 34.99 ms / p95 = 48.35 ms`; SLM `AxoV9 6T` warm `p50 = 3,110.69 ms / p95 = 4,424.62 ms` (`971.67 MiB`); Planner `170` ca Latin `5×5` `4,005.60 ms` (`B1`, `p95 = 63.25 ms`) và `4,028.44 ms` (`B3`, `p95 = 60.97 ms`), trong đó trích xuất 98D `236.87 ms` & nhân tuyến tính `2.97 ms`.
    - **Docker Linux `4c/4G --network none` (`Candidate 168`, `P11 Q5 p4`):** Batch `7` Teacher + `3` Student chạy xong trong `34.39s`, ca SLM `P13A-PAR-08` `typed_fact_ai_ms = 4,056.85 ms` (End-to-End `9,110.19 ms`), Peak cgroup **`1,133.58 MiB`**, `0` OOM, `0` worker sót. Chưa đo trên phần cứng vật lý cấp thấp `4–8 GiB` hay tải lớp học nhiều người dùng.

16. **Những hạn chế về năng lực hình học còn tồn tại?**
    - Giới hạn độ sâu tìm kiếm `max_depth = 8` làm rớt chuỗi dài $\ge 9$ bước (`HOSTED_SPH_1/2`).
    - Góc nhị diện có hướng tù `(90°, 180°]` giữ fail-closed `UNSUPPORTED_OPERATOR` (`SPCSC_IQ_05`, chỉ `[0°, 90°]` có Gram `N_AB >= 0` mới hạ sang `angle_plane_plane`).
    - Còn `4/337` lỗi liên tục `Scene3D L4` trên `FIN_MIX_H3` (bên `Pooled_NonDev_Internal`) và `49/337` bước `plane_through_three_points` trên mặt đỉnh có thể rút gọn LOO.
    - Nút cổ chai NLU SLM với câu diễn đạt tự do/OOD (`C60 30.95%`), hình trụ không tên chưa gắn nhãn, và OCR ảnh ngoài phạm vi (`TEXT_ONLY_LOCAL_MODEL1` — `503`).
    - `RequestContract` cũ giữ trạng thái `COMPATIBILITY_REQUIRED` (`LEGACY_FULLY_RETIRED = NO`).

17. **Hệ thống đã đủ bằng chứng để trình bày đóng góp trong bài báo hoặc khóa luận ở mức nào?**
    - **Đối với Khóa luận Tốt nghiệp (Kỹ thuật phần mềm & Nghiên cứu ứng dụng có giới hạn):** **Đủ bằng chứng kỹ thuật & thực nghiệm nội bộ vững chắc** cho hệ thống Axo hoàn chỉnh (`Candidate 168` `5/5` cổng) + nghiên cứu đối chứng nội bộ `M0` vs `B2a/B2b` vs `Rel98` vs `ResMLP16`, *với điều kiện* viết trung thực các giới hạn chưa đo (`H-1 NOT_MEASURED`, `VACL NOT_ESTABLISHED`, `TEXT_ONLY`, khuyến nghị tên gọi chính xác nếu coi "Neuro-Symbolic" chủ yếu là NLU tiền xử lý + xếp hạng tuyến tính 99 tham số).
    - **Đối với Bài báo Khoa học bình duyệt (Hội nghị / Tạp chí):** Hiện ở mức **Working Draft (Chưa đủ điều kiện nộp ngay — `Exit B`)** vì còn thiếu đánh giá độc lập bên ngoài (`H-1` / Gate E), chấm mù của giảng viên/giáo viên trên `36` ca / `62` phương án, đo container Linux riêng cho `B7b_CPSEQ_Rel98`, và xử lý/chú thích rõ `4/337` lỗi `FIN_MIX_H3` + hiệu năng trích xuất 98D.

18. **Những tuyên bố nào chưa được phép đưa ra?**
    - Cấm tuyên bố hệ thống đã qua kiểm định độc lập mù `H-1` hay tổng quát hóa được mọi đề thi THPT tự nhiên bên ngoài (`INDEPENDENT_H1_VALIDATION = NOT_MEASURED`).
    - Cấm gọi `Rel98` là mạng neuron sâu (đây là bộ xếp hạng tuyến tính 99 tham số thuần CPU).
    - Cấm tuyên bố học liên tục (`VACL`) có hiệu quả cải thiện mô hình (`CONTINUAL_LEARNING_EFFECTIVENESS_NOT_ESTABLISHED`, `AXO_VACL_MODE = "off"`).
    - Cấm tuyên bố `SERVED` = đúng toán học hay NLU SLM đã giải quyết tổng quát câu tự do (`C60 = 30.95%`).
    - Cấm tuyên bố nhận dạng ảnh/OCR hoạt động hoàn chỉnh (`TEXT_ONLY_LOCAL_MODEL1`) hay production VPS/Vercel đã được xác minh (`PRODUCTION_DEPLOYMENT_VERIFIED = NO`), hoặc công trình đã phát minh kiến trúc Neuro-Symbolic hoàn toàn mới / đủ chuẩn đăng báo quốc tế ngay.

19. **Candidate 168 có được bảo toàn sau kiểm định không?**
    **Có — bảo toàn 100% từng byte.** `0` tệp trong `backend/`, `frontend/`, `EVALUATION_CANDIDATE.json`, `cache_identity.lock.json`, `archive/` hay `final-integration-construction-quality-qualification/` bị sửa đổi. `freeze --verify`, `--verify-historical` và `lock_cache_identity --verify` đều xác nhận khớp `61b39143...` (`187` files) và `57ad0123...` (`CACHE_VERSION = "168"`).

20. **Đã đủ điều kiện đề xuất merge vào `main` và chuyển sang chuẩn hóa hệ thống chưa?**
    **Phân tách hai quyết định trình Owner xem xét:**
    - **Về mặt kỹ thuật tích hợp & bảo mật phần mềm (nhánh `feat/simulation-first-integration` / `Candidate 168`):** **Đủ điều kiện trình Owner phê duyệt merge vào `main`** ở phạm vi `TEXT_ONLY_LOCAL_MODEL1` (toàn bộ `5/5` cổng Full T3 `16,750/2,530`, L6 `211/211`, PG16 `22/22`, Chromium `12/12`, Linux `4c/4G` đều PASS, Product Security và `main` UI đã tích hợp đầy đủ; phần triển khai thực địa VPS/Vercel/SSL sẽ xác minh sau khi Owner cho phép merge/deploy).
    - **Về mặt hoàn tất chứng cứ nghiên cứu độc lập (`H-1`):** **CHƯA đóng** (`INDEPENDENT_H1_VALIDATION = NOT_MEASURED`). Nếu Owner ưu tiên hoàn tất phép đo `H-1` **trước khi** chuyển sang pha chuẩn hóa kiến trúc tiếp theo (vì mọi chỉnh sửa mã làm đổi Candidate 168 sẽ buộc đóng băng Candidate mới và không còn đo đúng subject `168`), nên cấp bộ đề văn bản độc lập ngoài (Gate E / `H-1C`) để chạy 1-shot trên `Candidate 168` ngay khi `0d1251598` vẫn còn nguyên vẹn (hoặc tách giữ tag `Candidate 168` cố định trước khi chuẩn hóa). **Quyết định merge `main`, mở `H-1`, hay chuyển sang chuẩn hóa đều dừng chờ Owner (`INDEPENDENT_RESEARCH_VALIDATION_OWNER_REVIEW`).**

---

## 7. Chỉ Mục Bằng Chứng Tạo Mới

- Báo cáo này: `docs/evaluation/geometry/runs/independent-research-validation/REPORT.md`
- Manifest run: [`run.json`](run.json)
- Biên nhận đính chính nhất quán §2: [`evidence_consistency_correction_receipt.json`](evidence_consistency_correction_receipt.json)
- Biên nhận tiền đăng ký cấu hình §4: [`preregistered_configuration_manifest.json`](preregistered_configuration_manifest.json)
- Biên nhận tiền kiểm & chặn `H-1` §3/§8/§9: [`h1_preflight_and_integrity_receipt.json`](h1_preflight_and_integrity_receipt.json)
- Kho bằng chứng ngoài repo (`9/9` checksum khớp qua `SHA256SUMS.txt` = `4957b9eed46fc8171f68e6f273b1c40b0de643ddf0f7957bcff364dcd13eaa94`, gồm `freeze_verify.log`, `freeze_verify_historical.log`, `lock_cache_verify.log`, `offline_harness_selfcheck.log`, `h1_corpus_integrity_c168.json`, `docs_tests.log` và 3 JSON receipts): `<storage_root>/evidence/independent-research-validation/`
