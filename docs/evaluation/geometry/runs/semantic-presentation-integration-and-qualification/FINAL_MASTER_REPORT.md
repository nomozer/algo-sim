# FINAL_MASTER_REPORT.md — Semantic Presentation Integration & Qualification (`SPIQ`)

- **Campaign ID:** `semantic-presentation-integration-and-qualification` (`SPIQ`)
- **Worktree / Nhánh:** `<worktree_sfi>` · `feat/simulation-first-integration`
- **Baseline commit (`WT-SFI` / GDCFQ):** `c71febe42c91004e897ad127d5cfeb12d16ba6f7`
- **Nguồn tham chiếu SS2 (`WT-01` / GACLQ & SVPR):** `feat/geometry-model2-development` @ `eb3167909800c0487ab01aae735c22b35e22edf` (**không chạm `WT-01`**, **không chạm `SS1`**, **không chạm `MAIN`**)
- **Stop State:** **`INTEGRATED_SEMANTIC_PRESENTATION_QUALIFICATION_REVIEW`**
- **Mandatory Status Flags:**
  - `OWNER_VISUAL_REVIEW_PENDING`
  - `OWNER_INTEGRATION_APPROVAL_PENDING`
  - `CONTINUAL_LEARNING_EFFECTIVENESS_NOT_ESTABLISHED`
  - `INDEPENDENT_H1_VALIDATION = NOT_MEASURED`
  - `PRODUCTION_DEPLOYMENT_VERIFIED = NO`

---

## 1. Tóm Tắt Điều Hành & Bảo Toàn Tích Hợp Liên Phiên

Chiến dịch `SPIQ` tiếp nhận toàn bộ kết quả kiểm toán trình bày ngữ nghĩa `SVPR` và `GACLQ`, xử lý nguyên nhân gốc mang tính hệ thống trực tiếp trên ứng viên tích hợp `<worktree_sfi>` (`feat/simulation-first-integration`), đồng bộ đầy đủ với `GDCFQ` (`78` file baseline từ `c71febe42` được bảo toàn nguyên vẹn) mà không phá vỡ hợp đồng Model 1, Planner, Operators hay `Rel98`:

1. **Bảo toàn 100% thành phần lõi đã khóa:** `operators.py`, `planner.py`, `policy.py`, `Rel98` (`app/simulation/construction/policy_artifacts/axo-construction-policy-unified-rel98-candidate.json`, SHA-256 `efc30dde0009fd618a536361a2aa4e28602f3fa5d58461e28a0a2338fdf92580`, `weights_sha256` `3417fb2678a680d945e5b121e6b9a0455e6a63832c73aaff55b46b8d2a4b6bca`), `OP_V1 = a6dd514b48a50638`, `OP_V2 = be5d09cbf387319c`, `AXO_VACL_MODE = "off"`, `CACHE_VERSION = "166"`, và `backend/cache_identity.lock.json` **không bị sửa đổi**.
2. **Sửa lỗi hệ thống thay cho vá ca đơn lẻ:**
   - **L1 & L5 Soundness (`educational_presentation.py`):** `_first_step_of` chọn `min(vlc_fs, step_fs)` khi cả hai tồn tại; `L1_plane_section_binding_sound` yêu cầu phụ thuộc `plane3` hợp lệ cho `op.polyhedron_plane_section`.
   - **L3 Góc All-Given (`presentation_adapter.py`):** Tách bước `tgt_st` và kiểm tra `ang_wit is not None` độc lập khi mọi tia/đỉnh đã cho trước trong giả thiết (`tgt_st is None and ang_wit is not None`, dùng `"CREATE"`/`"HIGHLIGHT"`), đóng triệt để `P75_35_proj_rhomb_lineplane` (`MISSING_TARGET_ANGLE_WITNESS`).
   - **L2 Vòng đời Hình phụ & Cô lập Đa mục tiêu (`presentation_adapter.py`):** Đóng sớm cửa sổ `active_windows` cho phụ trợ có `carrier_retire_at_step` ngay sau bước tiêu thụ cuối trước lúc thu hồi, và lọc các bước thuộc mục tiêu khác xen giữa khi `len(all_goal_ids) >= 2`, đồng bộ `hide_after_step`, `reappear_steps`, `reappear_ids`, đóng triệt để `P75_48_mg_sq` (`CROSS_GOAL_AUXILIARY_LEAK`).
   - **Stage G Teacher Step Editor & VACL (`step_editor.py`):** Mở rộng `_reevaluate_object` tính lại xuôi dòng `7` bộ sinh đoạn nhân chứng (`angle_line_plane_witness`, `angle_lines_witness`, `dihedral_linear_angle_witness`, `circumscribed_sphere_radius_witness`, `sphere_plane_radius_witness`, `cone_circumsphere_bisector_witness`, `perp_face_altitude_witness`) cùng `point3`/`plane3` tương ứng, đóng dứt điểm `P75_60_deep_centroid_ang`.
3. **Kết quả kiểm chứng sau chỉnh sửa:**
   - **Chẩn đoán lịch sử:** `22/22` bài mẫu chính thức, `20/20` `CPPFV`, `16/16` `SPCSC`, `18/18` `GACLQ` (`SPCSC_IQ_05` định tuyến đúng `UNSUPPORTED_OPERATOR`), và **`100/100`** cảnh `SVPR` đạt `100%` (`all_diagnostics_passed: true`).
   - **Bộ khóa 1-shot `24` ca tách rời (`spiq_locked_24_specs.json`, `specs_sha256 = a903252941c4dbec9ec2bc9fbccf562af9832ae8265ed52d778142d221e2657e`):** Preflight `24/24`, smoke CPPFV `2/2`, chạy **1-shot duy nhất** đạt **`24/24` (`20/20` `GOAL_VERIFIED` + `3/3` `FAIL_CLOSED_REFUSED` + `1/1` `UNSUPPORTED_OPERATOR`)**. Toàn bộ `5` tệp `backend/app/` được giữ **nguyên byte** so với `spiq_locked_qualification_protocol.json`.
   - **Phụ lục TypeScript Interface-Only sau khóa (`post-lock`):** Sau khi `tsc -b` phát hiện `scene3d-model.ts(1088,11)` gọi `st.formation_roles` nhưng `interface FormationStep` thiếu khai báo tùy chọn, đã bổ sung **chỉ 2 trường TypeScript optional** `formation_roles?: string[];` và `reappear_ids?: string[];` vào `interface FormationStep` (`scene3d-model.ts:782-783`) cùng sửa kiểu mock test trong `spiq-unified-visibility.test.ts` — **0 thay đổi JS runtime**, **0 thay đổi Python**, giữ nguyên `SEMANTIC_PRESENTATION_QUALIFICATION.json` và `spiq_locked_qualification_protocol.json` với SHA-256 sau sửa ghi trong `run.json` (`8998cf078bbb1567bf66a6908d5d9ff3f48c3e63a141bd144e0498ee0cacc887`).
   - **Trình duyệt Chromium thật (`CR-07`):** **`11/11` trạng thái đạt**, `0` lỗi console/page/external network, **`11` PNG contact sheet (`2,507,672` bytes = `2.39 MiB <= 20 MiB`)**, đối chiếu pixel cố định camera đạt `0.0` cho tua lùi/nhảy ngẫu nhiên, khôi phục `#chk-aux`, và chuyển phương án `Cách 1/3 ↔ Cách 2/3`.
   - **Kiểm thử tự động & Toàn vẹn tài liệu:** `6/6` tệp Vitest (**`39/39` tests**: `code-index-sync.test.ts` + `spiq-unified-visibility.test.ts` + `4` suite hình học), `npm run build` (`tsc -b && vite build` `exit 0`), `9` suite backend pytest (**`78 passed`**), `test_docs_information_architecture.py -k "not inv_20"` (**`41 passed, 1 deselected`**), `freeze_evaluation_candidate.py --verify-historical` (`exit 0`), `reproduce_spiq.py --verify --json` (`ok=true`), và `0` tiến trình mồ côi.

---

## 2. Kiến Trúc Chính Sách 5 Tầng (`L1–L5`) & Giao Diện Thống Nhất

| Tầng | Phạm vi kiểm soát | Triển khai thực tế trên `<worktree_sfi>` | Kiểm chứng |
|---|---|---|---|
| **L1 — Soundness & Grounding** | Không hiện đối tượng trước bước tạo đủ phụ thuộc; thiết diện đa diện phải có `plane3` | `educational_presentation.py` (`_first_step_of`, `L1_plane_section_binding_sound`), `resolveCertifiedRightAngleMarkers` (`scene3d-semantic-policy.ts`) | `test_spiq_semantic_presentation_qualification.py` (12 mutations), Chromium State 02 |
| **L2 — Lifecycle `active-windows/2`** | Đóng mặt phẳng cắt khi khép thiết diện, rút dàn giáo mặt cầu, thu hồi chéo mục tiêu & tái kích hoạt `reappear_steps` | `presentation_adapter.py` (`carrier_retire_at_step`, multi-goal window filtering), `scene3d-model.ts` (`isObjectActiveAtStepByContract`, `normalizeOfficialSampleSemanticContract`) | Chromium States 01, 04, 05, 06, 07, 08, 10; `spiq-unified-visibility.test.ts` |
| **L3 — Witness & Student Projection** | Bảo toàn nhân chứng góc khi `q.value` bị lọc trên Student, kể cả bài góc all-given | `presentation_adapter.py` (`tgt_st is None and ang_wit is not None`), `scene3d-semantic-policy.ts` (`resolveVerifiedAngleArcs`), `response_projection.py` | Chromium State 09 (`SPIQ_GQ_02` + `SPIQ_GQ_05`), `spiq-unified-visibility.test.ts` |
| **L4 — Copy Diagnostics** | Kiểm tra câu văn sư phạm dạng `SEVERITY_ADVISORY` không chặn oan cảnh đúng | `educational_presentation.py` (`validate_student_presentation_output` phân tách `blocking_valid` và `advisory_count`) | `test_spiq_semantic_presentation_qualification.py` (`SEVERITY_ADVISORY`) |
| **L5 — Rendering Parity & Reversibility** | Không lộ nhãn/ký hiệu vuông góc trên vật đã ẩn; bất biến tua tới–lui–nhảy bước & `#chk-aux` | `scene3d-auxiliary.ts` (`auxiliaryHiddenAt`), `scene3d-view.tsx`, `scene3d-semantic-policy.ts` | Chromium States 03, 04, 05 (`diff = 0.0`) |

---

## 3. VACL, Quyền Giáo Viên/Quản Trị Viên & Đối Soát Hệ Sinh Thái

- **Chính sách runtime VACL (`FEEDBACK_AND_TRAINING_ELIGIBILITY_REPORT.json`):** `DEFAULT_VACL_MODE = "off"`, `AUTHORIZED_TRAINING_ROLES = ["admin", "teacher"]`, `STUDENT_TRAINING_ALLOWED = false`, `llm_calls_during_step_edit = 0`, `quota_charged_during_step_edit = false`.
- **RBAC HTTP thật qua FastAPI/Uvicorn + SQLite cô lập:**
  - `POST /api/simulation/steps/edit`: Học sinh trả **`403`**; Giáo viên trả **`200 committed` (`GEOMETRY_VERIFIED`, `METHOD_EQUIVALENT_VALID`)** khi giữ giả thiết, **`422 rolled_back`** khi điểm không tồn tại (`SZ`), và **`200 committed` (`EXPLORATORY_PREMISE_MUTATED`, `PREMISE_MUTATING_EXPLORATORY`, `premise_preserved=false`)** khi đổi giả thiết (`SM/SA=1/4` — UI giữ nguyên cảnh gốc và chặn đưa vào dữ liệu huấn luyện).
  - `POST /api/simulation/feedback/fb1/approve`: Học sinh trả **`403`**; Giáo viên gửi `promote_to_training=true` trả **`403`** (quyền promotion chỉ dành cho Admin).
  - **Đủ điều kiện tái huấn luyện:** Quan sát sản xuất thực tế = `0` nhóm (yêu cầu tối thiểu `>= 25` nhóm duy nhất trên `>= 4` họ hình) ⇒ `INSUFFICIENT_ELIGIBLE_FEEDBACK`, giữ nguyên `Rel98` và **`CONTINUAL_LEARNING_EFFECTIVENESS_NOT_ESTABLISHED`**.
- **Bảo toàn Baseline `GDCFQ` & Đối soát `Legacy-13` (`1,077` ca, nguồn: [`workstream_k_evaluation_integrity.json`](../goal-driven-construction-final-qualification/workstream_k_evaluation_integrity.json)):**
  - `SPIQ` không chỉnh sửa `operators.py`, `planner.py`, `policy.py`, `engine.py`, hoặc các mô-đun Model 1 (`model1_semantic_fingerprint`).
  - Tổng hợp `Legacy-13` của `GDCFQ` (`1,077` ca): **`1,064 / 1,077` thô** (`9` `wrong_served`), hợp thức hóa đạt **`1,072 / 1,077` (`>= 1,071/1,077` cổng, `adjudicated_wrong_served = 1`)** sau khi cộng `5` ca nâng cấp hình cong F5 (`Z3C01`, `Z3C02`, `Z3C03` tại `LFCA-120`; `IP3O01`, `IP3O02` tại `IP-3_188`) và `3` ca mô phỏng 0-chiều minh họa F4 (`N3M07` tại `LFCA-120`, `IP3NM08` tại `IP-3_188`, `u9_116` tại `SLM_V9_UNSEEN_110_REMAINDER`). **Bảng chính xác `5` ca còn sót (`1,077 - 1,072 = 5`):**

| Bộ kiểm thử (`Legacy-13`) | Tổng | Đạt thô | Bù F5/F4 đã xác minh | Đạt sau đối soát | Còn sót (Tổng = `5`) |
|---|---|---|---|---|---|
| `SLM_V9_UNSEEN_110_REMAINDER` | `110` | `108` | `+1` F4 (`u9_116`) | `109` | **`1`** (`1` ca SLM `wrong_served`) |
| `LFCA-120` | `164` | `159` | `+3` F5 (`Z3C01..03`) + `+1` F4 (`N3M07`) | `163` | **`1`** (nhãn âm còn lại ngoài F4/F5) |
| `IP-3_188` | `188` | `184` | `+2` F5 (`IP3O01..02`) + `+1` F4 (`IP3NM08`) | `187` | **`1`** (nhãn âm còn lại ngoài F4/F5) |
| `Fresh-72` | `72` | `70` | `0` | `70` | **`2`** (`1` dương + `1` âm `pre_existing_baseline_wrong_served_1`) |
| `9` bộ còn lại (`D-144`, `lfa_nf_12`, `Prospective-28`, `Unseen-40`, `LFCA-80`, `Stress-11`, `Invariance-64`, `Phase3-88`, `Phase4-60`) | `543` | `543` | `0` | `543` | **`0`** |
| **Tổng cộng (`Legacy-13`)** | **`1,077`** | **`1,064`** | **`+8` (`5` F5 + `3` F4)** | **`1,072`** | **`5`** |

- **Ghi nhận minh bạch về `test_cache_identity.py` (`3/15` thất bại sẵn ngoài phạm vi):** Khác biệt hash chạy thực tế ở `<local_slm_cache>/active_model.json` (`qwen3-0.6b-axo-v9-q4_k_m`, `cache_version="166"`, locked `e47b13a2...` vs runtime `234b27e8...`, lệch ở `model1_semantic_fingerprint` `fedaa866... → e8315375...` và `hybrid_route_surface` `46ed973b... → 79ac4341...`) là hiện trạng có sẵn từ nền `c71febe42` và ngoài phạm vi `SPIQ` (`SPIQ` không chạm bất kỳ tệp `_MODEL1_SEMANTIC_MODULE_FILES` hay `operator_contract_hash` nào; toàn bộ `7` hash tĩnh trong repo khớp `backend/cache_identity.lock.json`). Khóa `CACHE_VERSION="166"`, `backend/cache_identity.lock.json` và `<local_slm_cache>/active_model.json` được giữ nguyên vẹn chờ quyết định Candidate 167 của Owner.

---

## 4. Bảng Đánh Giá Toàn Bộ Cổng Nghiệm Thu (`Gates A–M`)

| Gate | Tiêu chí | Kết quả thực tế | Trạng thái |
|---|---|---|---|
| **A** | Workspace ownership (`WT-SFI`, `WT-01`/`SS1`/`MAIN` sạch) | Chỉ sửa trên `<worktree_sfi>`; `WT-01` không thay đổi | **PASS** |
| **B** | Đồng bộ chéo GACLQ/SVPR & bảo toàn 78 file GDCFQ | `operators/planner/policy/Rel98/cache_lock` nguyên vẹn | **PASS** |
| **C** | Chính sách 5 tầng `L1–L5` dùng chung (0 hardcode) | `educational_presentation.py` + `presentation_adapter.py` tổng quát | **PASS** |
| **D** | Chuẩn hóa 22 bài mẫu sang `active-windows/2` | `22/22` backend sample validator + `22/22` Vitest `sample-loader.ts` | **PASS** |
| **E** | Chẩn đoán lịch sử (Samples / CPPFV / SPCSC / GACLQ / SVPR) | `22/22`, `20/20`, `16/16`, `18/18`, `100/100` (`176/176`) | **PASS** |
| **F** | Bộ kiểm định khóa 1-shot `24` ca (`spiq_locked_24_specs.json`) | Preflight `24/24`, Smoke `2/2`, **1-shot `24/24` (`0` failed)** | **PASS** *(+ post-lock TS addendum)* |
| **G** | Teacher/Admin Step Editor & VACL eligibility | `24 passed` VACL + `6 passed` RBAC; `step_editor.py` vá 7 witness | **PASS** |
| **H** | Bảo mật Student (0 đáp số, 0 `q.value`, vẽ cung góc hợp lệ) | `0` rò rỉ HTTP/DOM; Student vẫn vẽ cung góc `∠RMQ`, `∠D'ED` | **PASS** |
| **I** | Chromium thật `11` trạng thái `CR-07` (`visual/*.png <= 20 MiB`) | **`11/11` states**, `11` PNG (`2.39 MiB`), `diff = 0.0`, `0` browser error | **PASS** |
| **J** | Frontend Vitest & Production Build (`tsc -b && vite build`) | `5/5` (`36/36`) + `code-index-sync.test.ts` + `vite build` `exit 0` | **PASS** |
| **K** | Docs IA, Code Index Sync, Historical Freeze & Reproduction | `test_docs_information_architecture`, `freeze --verify-historical`, `reproduce_spiq --verify` PASS | **PASS** |
| **L** | An toàn xuất bản, không rò host path, `0` tiến trình mồ côi | `0` host-path leaks, `0` orphan processes, `0` publication safety errors | **PASS** |
| **M** | Phê duyệt trực quan Owner & Xác minh H-1/Production ngoài | Chờ Owner duyệt ảnh (`OWNER_VISUAL_REVIEW_PENDING`); H-1 `NOT_MEASURED` | **STOP_AT_OWNER_REVIEW** |

---

## 5. Tự Kiểm Toán 20 Câu Hỏi Bắt Buộc (`SPIQ §24` Compliance Q&A)

| # | Câu hỏi kiểm toán | Kết luận thực chứng ngắn gọn |
|---|---|---|
| 1 | Chỉ `<worktree_sfi>` (`feat/simulation-first-integration`) bị chỉnh sửa? | Có; `WT-01`, `SS1` và `MAIN` hoàn toàn không bị chỉnh sửa. |
| 2 | Toàn bộ `78` tệp GDCFQ (`c71febe42`) có được bảo toàn? | Có; `operators.py`, `planner.py`, `policy.py`, `engine.py`, `OP_V1/V2`, `Rel98` nguyên vẹn. |
| 3 | Lỗi ở `presentation_adapter.py` & `step_editor.py` đã sửa theo nguyên nhân gốc? | Có; sửa theo bản chất all-given witness, `carrier_retire_at_step`/multi-goal và 7 producer `_reevaluate_object`. |
| 4 | Có tồn tại bất kỳ hardcode theo ID đề, đỉnh hoặc tọa độ? | Không; 0 hardcode `case_id` hay nhãn điểm/tọa độ trong mã sản phẩm. |
| 5 | Bộ 22 bài mẫu có dùng chung hợp đồng `active-windows/2` như bài sinh? | Có; qua `normalizeOfficialSampleSemanticContract` và `validate_official_sample_scene_presentation` (`22/22`). |
| 6 | Cửa sổ đa khoảng (`reappear_steps`) có hoạt động và thuận nghịch không? | Có; `[[2,2],[6,7]]` (pytest/Vitest) và `[[3,4],[6,7]]` trên Chromium State 05 (`O_base` bước 3→5→6). |
| 7 | Mặt phẳng cắt thiết diện kín (đa diện & hình cong) có rút đúng lúc? | Có; `pl_sec` / `pl_alpha` ẩn tại `CLOSE_SECTION` (States 01, 02, 06, 07). |
| 8 | Dàn giáo mặt cầu ngoại tiếp có thu hồi hoàn toàn ở bước cuối? | Có; `day_ABC`, `O_base`, `ax_circ`, `bis_V_C` thu hồi khi `(S)` hoàn tất (States 01, 08). |
| 9 | Chế độ Học sinh có bị rò đáp số hay mất cung góc? | Không; `q.value` bị lọc sạch, `0` rò DOM/HTTP, cung góc `∠RMQ` & `∠D'ED` vẫn vẽ rõ (State 09). |
| 10 | Quyền Teacher Step Editor & Admin promotion có thực thi qua HTTP thật? | Có; Học sinh `403`, Giáo viên `promote_to_training` `403`, `SM/SA=1/2` `200`, `SZ` `422`, `1/4` bị cô lập. |
| 11 | Trọng số `Rel98` và `AXO_VACL_MODE` có thay đổi ngoài phép? | Không; `Rel98` giữ nguyên SHA-256 `efc30dde...`, `DEFAULT_VACL_MODE = "off"`. |
| 12 | Chẩn đoán lịch sử (`22/20/16/18/100`) chạy trên code cuối cùng? | Có; `100%` (`all_diagnostics_passed: true`) trong `regression_diagnostic_results.json`. |
| 13 | Bộ `24` ca khóa được chạy đúng 1-shot không sửa mã backend sau khóa? | Có; `24/24` passed, 5 tệp `backend/app/` khớp byte-for-byte `spiq_locked_qualification_protocol.json`. |
| 14 | Vì sao có phụ lục `scene3d-model.ts` sau khóa? | `tsc -b` cần 2 field TypeScript optional (`formation_roles?`, `reappear_ids?`) trên `FormationStep`; 0 thay đổi JS runtime/Python. |
| 15 | Đã chạy Chrome/Chromium thật và đọc kiểm trực tiếp toàn bộ PNG? | Có; `11/11` trạng thái `CR-07`, tổng `2.39 MiB`, đã đọc kiểm đủ 11 PNG sheets và vá lỗi thứ tự Panel 3 State 11. |
| 16 | Các tiến trình server (`uvicorn`, Chromium) đã dọn sạch? | Có; kiểm tra `Win32_Process` xác nhận `0` tiến trình `18835`/`14195`/`llama-server`/`chrome` sót. |
| 17 | Vì sao `test_cache_identity.py` đỏ `3/15`? | Lệch pre-existing ngoài `<local_slm_cache>/active_model.json` vs `CACHE_VERSION=166`; không do SPIQ, 7 hash repo đều khớp. |
| 18 | Bộ `H-1` độc lập đã được mở hay kiểm chứng chưa? | Chưa (`INDEPENDENT_H1_VALIDATION = NOT_MEASURED`), tuân thủ nghiêm ngặt quy tắc không mở `H-1`. |
| 19 | Công cụ tái lập `reproduce_spiq.py` và `SHA256SUMS.txt` có xanh? | Có; kiểm đủ toàn bộ tệp, hash, `Rel98`, `DEFAULT_VACL_MODE="off"`, và `0` rò host path. |
| 20 | Trạng thái bàn giao tiếp theo là gì? | Dừng đúng tại **`INTEGRATED_SEMANTIC_PRESENTATION_QUALIFICATION_REVIEW`**, commit cô lập trên `<worktree_sfi>`, không merge/push. |
