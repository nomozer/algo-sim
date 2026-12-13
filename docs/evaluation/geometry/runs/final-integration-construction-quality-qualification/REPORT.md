# Báo cáo Chiến dịch Final Integration & Construction Quality Qualification (`Candidate 168`)

- **Wave / Run ID:** `AXO_FINAL_INTEGRATION_CONSTRUCTION_QUALITY_QUALIFICATION` · `final-integration-construction-quality-qualification`
- **Worktree / Nhánh:** `<worktree_sfi>` · `feat/simulation-first-integration`
- **Baseline trước chiến dịch:** `208ff6b7bacd5d428334170426a55ee2f87c8cf8` (Candidate `167` freeze lịch sử `27c6bfad7` nguyên vẹn)
- **Qualified Subject (`Candidate 168`):**
  - Product commit: `fae8aa4c3b32989733ca5d3c3f7526d06390725c`
  - Formal Freeze commit: `52179f15dcb571603cd94bf22852f7ed64cd0d94`
  - Head đã kiểm chứng đầy đủ (gồm C21 pending template refresh v2): `0d12515989a7863344449bf13f0c8af72acb1098`
  - `CACHE_VERSION = "168"` · `187` files (`tree_hash = 61b39143959eb8f87a0dfd1cd2a92ffff2c429282c553726d2e23ade622f7748`) · `semantic_environment_hash = 57ad012388ff078c8864f64ee3e02f0d518bff9cfea8340c42f6ed90bf95dc6e`
- **Gói bằng chứng ngoài repo:** `<storage_root>/evidence/final-integration-construction-quality-qualification/` (`25/25` file xác minh qua `SHA256SUMS.txt` = `3c72ffe54d7e731d1f1c5631f79cf593b00667d385db0fa74d741988718f8d6f`)
- **Trạng thái kết thúc:** **`FINAL_INTEGRATION_CONSTRUCTION_QUALITY_OWNER_REVIEW`** · **`TECHNICALLY_QUALIFIED_APPROVAL_PENDING`**

> **Scope Override — Independent OCR Development:** Phạm vi Model 1 hiện hành giữ nguyên **`TEXT_ONLY_LOCAL_MODEL1`**. Chiến dịch này **không** phát triển, tích hợp hay huấn luyện OCR, **không** kích hoạt VietOCR-HW ONNX hay Vision đám mây; bảo toàn trích xuất `.docx` & `.pdf` có lớp văn bản (`vlm_calls = 0`) cùng cổng từ chối fail-closed HTTP `503 LOCAL_ONLY_CLOUD_VISION_DISABLED` đối với ảnh tải lên.

> **Ranh giới trung thực bắt buộc:** `INDEPENDENT_H1_VALIDATION = NOT_MEASURED` · `PRODUCTION_DEPLOYMENT_VERIFIED = NO` · `LEGACY_FULLY_RETIRED = NO` (`semantic_program/route.py` `COMPATIBILITY_REQUIRED`) · `CONTINUAL_LEARNING_EFFECTIVENESS_NOT_ESTABLISHED` (`AXO_VACL_MODE = "off"`). Không dùng Full T3, L6, Chromium E2E hay Docker Linux thay thế cho kiểm định độc lập `H-1`.

---

## Phần A — Tổng hợp Trả lời 21 Câu hỏi Bắt buộc (§23)

### 1. Product Security đã được tích hợp từ commit nào?
- Tích hợp từ **`d1fc601afb334bdf68220e35756bd13ed3042039`** (`feat/product-security-hardening`, gồm `94f099a4c` và các bản vá phát hành `19644b963` đã đồng bộ từ `main`) thông qua bản hợp nhất **`b49cfc8b9c578854b8408e9c17efa8e0e9e028ed`** (`208ff6b7b + d1fc601af`, giải quyết đầy đủ 9 xung đột giữa Security và Integrated) và tiếp nhận commit tài liệu bàn giao **`9c802e16d`** qua **`266efa91f`**.
- Toàn bộ lớp bảo mật sản phẩm (`backend/app/branding.py`, `backend/app/ingestion/admission.py`, F-01–F-14, cổng `/api/diagnostics/runtime` theo F-11, khóa `D2` `must_change_password`, CSRF/RBAC/session revocation/JSON schema bounds) giữ nguyên hoạt động và được kiểm định lại trên Candidate `168` (`0d1251598`).

### 2. Những thay đổi `main` nào đã được tiếp nhận?
- Tiếp nhận nhánh `main` `19644b963` đi qua cây hợp nhất Product Security (`0b2ae71b0`, `7cf085564`, `9bd24ccc8`, `19644b963` — cấu hình tên miền, `vercel.json`, `og-image` lock LF, giữ mở composer sau lỗi gửi) và tiếp nhận commit UI sau đó **`64cd61b9cb6c8e0f1055a2e711f4c7fb11eb6968`** (`fix(ui): refine composer corners and library illustration sizing`) qua **`3f049e758`**, trong khi bảo toàn nguyên vẹn toàn bộ thành quả `SS1`, `SS2`, `SPIQ` và `CINSL`.

### 3. Toàn bộ các họ hình học đã hỗ trợ được rà soát đến đâu?
- Rà soát đồng bộ qua: (i) bộ kiểm định khép kín `L6` **211 phương án** (`185` ca `vietnamese_138` + `26` `property_smoke` từ `test_session2_quality_closure.py` / `run_l6_c168.py`), (ii) toàn bộ **22 bài mẫu chính thức** (`frontend/src/data/sample-catalog-meta.ts` + `advanced-geometry-samples.json`), (iii) kiểm định `test_curved_foundation.py`, `axo-sphere-and-cross-family-pedagogical-gate.test.tsx` (Layers A–E), (iv) Full T3 (`16,750` backend + `2,530` Vitest), và (v) Live Chromium + Docker Linux trên Candidate `168` (`0d1251598`). Chi tiết nằm ở Ma trận Độ phủ bên dưới.

### 4. Những họ nào đã đạt và được giữ nguyên?
- Các họ **đa diện lõi** (chóp đáy vuông/chữ nhật/tam giác, chóp đều, tứ diện/tứ diện vuông/tứ diện đều, lăng trụ đứng/xiên, hình lập phương/hộp chữ nhật, bài toán thiết diện đa diện bằng giao tuyến song song/vết cắt, khoảng cách điểm–mặt/đường–mặt, góc đường–mặt `DCP`, góc hai đường thẳng, góc hai mặt phẳng/nhị diện nhọn-vuông `[0°, 90°]` theo định thức Gram `N_AB >= 0`), cùng **hình trụ** (`tru-truc-xien`, `tru-thiet-dien-tron`) và **hình nón** (`hinh-non-cat-song-song-day`, `non-duong-sinh`, `non-thiet-dien-truc`) đều đạt chuẩn toán học, Witness-Only và trình bày từ nền `C167`/`GACLQ` và được giữ nguyên cơ chế gốc (chỉ đồng bộ thêm kiểm định chữ góc `.dot` boundary và allowlist `sharing/snapshot.py` khi ghép Product Security).

### 5. Những họ nào cần sửa cơ chế formation?
- **Mặt cầu đứng riêng & Mặt cầu ngoại tiếp/nội tiếp dẫn xuất (`curved_kind == "ball"`):** cần sửa tận gốc cơ chế phân rã bước dựng đường tròn lớn và hoạt ảnh quay quanh đường kính nội mặt phẳng tại `b451173cb` + `e2bd3b0e5`.
- **Tên gọi phân biệt giữa "mặt cầu" (lớp vỏ) và "khối cầu" (thể tích/không gian bên trong):** chuẩn hóa đồng bộ ở `function_route.py` (`_chuan_hoa_be_mat_khoi_cong`) và `display_names.py` (`measure.volume`).
- **Tên phương án phân biệt giữa các lời giải khoảng cách đường thẳng chéo nhau (vết trực tiếp vs mặt phẳng phụ chứa từng đường):** đồng bộ hóa trong `presentation_adapter.py` (`_infer_plan_method_label`) cùng chứng chỉ `C168_L6_SYSTEMIC_CHECKS` và `browser_e2e_final_c168.json`.

### 6. Quy trình dựng mặt cầu trước và sau thay đổi như thế nào?

| Giai đoạn | Trước (`C167` / tiền `b451173cb`) | Sau (`C168` `b451173cb` + `e2bd3b0e5` + `fae8aa4c3`) |
|---|---|---|
| **Mặt cầu độc lập (`T_SPHERE_VOL`, `cau-cat-mat-phang`, `mat-cau-cat-mat-phang`)** | Còn trường hợp mở đầu bằng điểm đại diện tự do rời rạc (như điểm ma `A` ở `mat-cau-cat-mat-phang` trước khi dựng tâm/bán kính), chưa tách bước dựng đường tròn lớn trung gian rõ ràng hoặc dùng tên chung khối cầu/mặt cầu | Tách 4 bước tường minh: (1) Xác định tâm và dựng bán kính đại diện (vd `OX`, bỏ điểm ma `A`); (2) Dựng đường tròn lớn `sph_main__great_circle` trong mặt phẳng chứa bán kính đó (`compute_sphere_great_circle_normal`); (3) Hoàn thiện mặt cầu `(S)` bằng hoạt ảnh quay đường tròn lớn **quanh đường kính nội mặt phẳng (`OX`)** với `\|e1 · circleNormal\| = 0.000e+0` và tự động thu hồi `sph_main__great_circle` tại `retired_ids`; (4) Kết luận mục tiêu (`Thể tích khối cầu` thay vì `"Thể tích mặt cầu"`, sạch từ nón/trụ) |
| **Mặt cầu ngoại tiếp / nội tiếp dẫn xuất (`chop-mat-cau-ngoai-tiep`, tứ diện nội tiếp)** | Chưa đồng bộ đầy đủ vòng đời tạo và thu hồi `circ_great_circle_sph_out` / `circ_great_circle_sph_in` theo đúng bước hoàn thiện vỏ cầu | Dựng đường tròn lớn trung gian trước khi đóng mặt cầu rồi **thu hồi ngay tại bước mặt cầu** (xác nhận L6: `pyr_circum` `circ_great_circle_sph_out` bước `8 -> 9`; `tetra_inscr` `circ_great_circle_sph_in` bước `4 -> 5`) |
| **Biên toán renderer `Scene3D`** | Kiểm tra hướng quay trục còn gọi `.dot(...)` không qua biên an toàn và test exploration `mat-cau-cat-mat-phang` giữ kỳ vọng điểm ma `A` cũ | Chuyển phép nhân vô hướng tường minh tại `scene3d-view.tsx:9061,9107`; cập nhật `scene3d-exploration.test.ts` sang `M: "selection_only"` |

### 7. Các bài mẫu liên quan đã được đồng bộ ra sao?
- Đồng bộ `frontend/src/data/advanced-geometry-samples.json`, `frontend/src/data/sample-catalog-meta.ts` và `backend/app/library/catalog.py`:
  - Toàn bộ **5 bài mẫu mặt cầu** (`mat-cau-cat-mat-phang`, `mat-phang-tiep-xuc-mat-cau`, `chop-mat-cau-ngoai-tiep`, `cau-cat-mat-phang`, `cau-the-tich`) đạt tầng Layer E của `axo-sphere-and-cross-family-pedagogical-gate.test.tsx` (thứ tự dựng sạch không điểm mồ côi) và đạt kiểm tra Chromium trực tiếp (Flow 2): Step 0 của `mat-cau-cat-mat-phang` / `cau-cat-mat-phang` dựng thẳng mặt cầu tâm `I`, bán kính `R = IX` không có điểm `A` thừa, không chứa thuật ngữ nón/trụ.
  - Khắc phục triệt để lệch định danh lịch sử của `mat-phang-tiep-xuc-mat-cau`: cập nhật `configHash = "7534dafca0bd7bc3"` và `historyId / history_id = "h12snrp1"` đồng bộ giữa `frontend/src/data/sample-catalog-meta.ts` (`e2bd3b0e5`) và `backend/app/library/catalog.py` (`fae8aa4c3`), vượt `37/37` tests thư viện & cache.

### 8. Bài tự động sinh có dùng cơ chế tương ứng hay không?
- **Có — cùng một đường ống tạo dựng & trình bày dùng chung.**
- L6 Closed-Loop (`211/211` phương án tự động từ `vietnamese_138` + `property_smoke`) và Chromium Flow 3 (`T_SPHERE_VOL` nhập văn bản tự do) đều đi qua cùng module backend (`educational_presentation.py`, `presentation_adapter.py`, `function_route.py`, `display_names.py`) và frontend (`scene3d-semantic-policy.ts`, `scene3d-view.tsx`).
- Thực đo `T_SPHERE_VOL` trong E2E và Docker Linux đều cho `4` bước chuẩn hóa giống hệt bài mẫu: tạo `O, X, OX` -> tạo `sph_main__great_circle` -> đóng `sph_main` kèm quay đường tròn lớn `midRevolveDiag (p=0.5499, vis="true", dot="0.000e+0", deg="30.5")` và thu hồi `sph_main__great_circle` -> kết luận thể tích `36π` / `36πa³` (ẩn ở Học sinh). Không có nhánh rẽ riêng cho bài mẫu hay Case ID.

### 9. Học sinh có được hướng dẫn cách biểu diễn trên giấy không?
- **Có.** Ở bước dựng đường tròn lớn và hoàn thiện mặt cầu (`educational_presentation.py` / `T_SPHERE_VOL` Bước 2–3), phần `justification_text` ("Xem giải thích") hướng dẫn tường minh cách vẽ trên giấy theo phép chiếu song song: vẽ đường bao tròn tâm xác định, phác đường tròn lớn bằng **hình elip gồm nửa nét liền (cung nhìn thấy) và nửa nét khuất (cung bị che)** rồi biểu diễn bán kính, đồng thời nêu rõ phép quay đường tròn lớn trong không gian 3D quanh đường kính nằm trong mặt phẳng của nó chỉ là mô tả hình học không gian, **không đồng nhất với nét vẽ elip trên mặt phẳng giấy**.

### 10. Nội dung mô tả và Xem giải thích đạt chất lượng như thế nào?
- Cấu trúc 3 cấp (`learner_text` thao tác trực tiếp -> `pedagogical_subtitle` diễn giải bản chất khi có thông tin hình học -> `justification_text` mở qua `"Xem giải thích"` khi cần lập luận/định lý) giữ đúng provenance:
  - Chụp thực tế `01_official_sample_explained.png` (`chop-thiet-dien-ba-diem`, Bước 12/12) hiển thị danh sách bước gọn, badge `"Được suy ra"` và hộp `"Xem giải thích"` mở rộng đúng giao tuyến các mặt `ME ⊂ (SAB), EN ⊂ (SBC), ...`.
  - L6 trên `211/211` phương án: `empty_step_text = 0`, `machine_id_leak = 0`, `step0_premature = 0`, `L1 = L2 = L4 = L6 = 211/211`.
  - Chế độ Học sinh chỉ nhận mô tả định tính sạch đáp số (`_safe_qualitative_measure_copy`), `focus_ids = ["solid_main"]`, `answers` bị loại khỏi payload HTTP & DOM.

### 11. Các bước dư thừa và hình phụ được xử lý ra sao?
- Hình phụ trung gian tuân theo vòng đời phụ thuộc DAG (`visibility_lifecycle`, `retired_ids`, `hide_after_step`, `reappear_steps`):
  - **Thu hồi đường tròn lớn xây dựng mặt cầu:** `sph_main__great_circle`, `circ_great_circle_sph_out` (ngoại tiếp chóp), `circ_great_circle_sph_in` (nội tiếp tứ diện) xuất hiện ở bước dựng cầu và rút gọn ngay tại bước đóng vỏ cầu.
  - **Thu hồi mặt phẳng phụ / mặt cắt:** mặt phẳng phụ `(SAB)` trong bài khoảng cách điểm `A` đến `(SBC)` (`04_pyramid_dist_dedup_student.png`) hay mặt phẳng cắt `(P)` ở `02_sphere_secant_step0_clean.png` được ẩn có căn cứ sau khi đã dựng xong đường giao tuyến/hình chiếu; trong khi giữ nguyên đối tượng trong Construction Graph để chứng minh & tái sử dụng.
  - **Kết quả đo:** L6 ghi nhận `unused_aux = 0`, `duplicate = 0` trên toàn bộ `211` phương án.

### 12. Tên phương pháp và khử trùng phương án có đúng không?
- **Đúng và đã kiểm chứng ở cả L6, Docker Linux, và Chromium E2E.**
- Bài khoảng cách 1 đường vuông góc (`S.ABCD`, từ `A` tới `(SBC)`): khử trùng phương án đồng cấu cho kết quả `plans_count = 1`, badge bước cuối `"Được dựng"` (`04_pyramid_dist_dedup_student.png`).
- Bài khoảng cách 2 đường thẳng chéo nhau `SA` và `CD`: giữ `plans_count = 3` với **3 nhãn phương pháp phân biệt 100%** (L6 + Docker Linux + Chromium `flow5_skew_method_tabs`):
  1. `Đoạn vuông góc chung trực tiếp`
  2. `Mặt phẳng phụ chứa SA, song song với CD`
  3. `Mặt phẳng phụ chứa CD, song song với SA`
- Không xuất hiện cụm từ kỹ thuật thô (`"tái sử dụng"`, `"Hệ kiểm chứng"`).

### 13. Những lỗi tương đương nào được chủ động phát hiện và sửa?
- Trong quá trình ghép và kiểm định Candidate `168`, 4 lỗi hệ thống tương đương ngoài ví dụ ban đầu đã được phát hiện và đóng tận gốc:
  1. **Biên allowlist declarative `Scene3D` cho `sharing/snapshot.py`:** `test_curved_foundation.py::_ALLOWED_SCENE3D_TYPES` bổ sung `"sharing/snapshot.py"` sau tích hợp Product Security (`e2bd3b0e5`).
  2. **Biên hàm toán học renderer `(5D)` trong `scene3d-view.tsx`:** thay `e1.dot(circleNormal)` và `e1.dot(rotatedNormal)` ở `:9061,9107` bằng phép tích vô hướng thành phần tường minh để giữ ranh giới kiểm thử renderer (`e2bd3b0e5`).
  3. **Lệch đồng bộ `history_id` giữa frontend catalog và backend library (`mat-phang-tiep-xuc-mat-cau`):** đồng nhất `h12snrp1` & `configHash = 7534dafca0bd7bc3` trên cả `sample-catalog-meta.ts` (`e2bd3b0e5`) lẫn `backend/app/library/catalog.py` (`fae8aa4c3`).
  4. **Kỳ vọng cũ về điểm ma `A` trong `scene3d-exploration.test.ts` & các đường tròn lớn dẫn xuất:** cập nhật `mat-cau-cat-mat-phang` sang `M: "selection_only"` (`e2bd3b0e5`), đồng thời khóa kiểm chứng hồi quy cả mặt cầu ngoại tiếp chóp và nội tiếp tứ diện trong `test_derived_spheres_emit_and_retire_great_circle_step_with_pedagogy`.

### 14. Các tối ưu đã thực hiện và lợi ích thực tế là gì?
- **Khử trùng phương án đồng cấu & tối ưu đường tích hợp M0/MS_V1 (`L6` `i7` & `k2_k4`):** trên 20 đề text (`41` phương án), chế độ `bridge_plus_Selected_MS_V1_Integrated` đạt `route_wall_ms = 1,108.81 ms` (so với `1,712.84 ms` ở `product_route_off` và `1,373.59 ms` ở `product_route_trained_policy`), giảm `mean_payload_bytes` từ `209,420.8 B -> 152,097.1 B`, giữ `20/20` solved (`1.43 ms` separated parse).
- **Bảo toàn tối ưu `D2` (`UsageReservation.audience` + `must_change_password`):** đóng hoàn toàn replay chéo vai trò hoặc khi tài khoản bị buộc đổi mật khẩu mà không phát sinh thêm câu lệnh SQL trên cache hit (`60/60`, Chromium Flow 7).
- **Cơ chế chịu tải đồng thời `DEFAULT_CAPACITY = 2` (`admission.py`):** phân lập rõ 2 slot tìm kiếm song song ở `worker_pool`; yêu cầu đồng thời thứ 3 rơi an toàn về `envelope["scene3d"]` (`DEFERRED`, không sập HTTP 500, và giữ được `3/3 ATTACHED` trong Docker `4c/4G` khi thời gian phản hồi đủ nhanh).

### 15. OCR thực tế hỗ trợ những định dạng và chế độ nào?
- Theo **Scope Override — Independent OCR Development** (`TEXT_ONLY_LOCAL_MODEL1`):
  - **Hỗ trợ ngoại tuyến đầy đủ (`vlm_calls = 0`):** tệp **`.docx`** và **`.pdf` có lớp văn bản** được trích xuất qua `POST /api/input/prepare` (`status = "ready"`, có giới hạn admission/kích thước tài liệu của Product Security) và dựng hình `SERVED` trên cả Chromium lẫn Docker Linux.
  - **Từ chối an toàn fail-closed cho tệp ảnh (`.png`, v.v.):** khi ở chế độ cục bộ không bật Vision đám mây và chưa mở kênh OCR độc lập, `POST /api/input/prepare` trả **HTTP `503`** kèm `reason_code = "LOCAL_ONLY_CLOUD_VISION_DISABLED"`. Đây là hành vi đúng thiết kế trong phạm vi `TEXT_ONLY_LOCAL_MODEL1`, **không** phải blocker của Candidate `168`.

### 16. Công cụ freeze đã được bảo vệ khỏi ghi đè ngoài ý muốn chưa?
- **Đã bảo vệ cứng tại `b451173cb`.** `backend/scripts/freeze_evaluation_candidate.py` tách rõ `--freeze` (yêu cầu kiểm tra điều kiện tiên quyết, không tự ghi khi gọi trần không cờ), `--dry-run`, `--verify` và `--verify-historical`, cùng `lock_cache_identity.py --verify`.
- Bản đóng băng lịch sử Candidate `166` và Candidate `167` (`EVALUATION_CANDIDATE.json` + `cache_identity.lock.json`) được lưu nguyên vẹn tại `archive/prior-EVALUATION_CANDIDATE-166.json`, `archive/prior-EVALUATION_CANDIDATE-167.json` và `archive/prior-cache_identity.lock-167.json`.

### 17. Full T3, L6, PostgreSQL, Chromium và Linux đạt kết quả gì?
- Cả **5 cổng kiểm chuẩn chính thức trên đúng ứng viên đóng băng `Candidate 168` (`0d1251598`)** đều **PASS 100%** (chi tiết số liệu ở Phần D).

### 18. Cấu hình Model 1, M0 và Model 2 thực tế là gì?
Cần phân biệt rạch ròi **mặc định phát hành trong mã nguồn** với **cấu hình kiểm chuẩn opt-in**:

| Thành phần | Mặc định phát hành trong mã nguồn (`HEAD 0d1251598`) | Cấu hình kiểm chuẩn opt-in đã kiểm (Docker `4c/4G` / Nghiên cứu SS2) |
|---|---|---|
| **Route Mode (`main.py` / `route_policy.py`)** | `default_route_mode = "HYBRID"`, `HYBRID_ROUTE_MODE = "local-only-scoped"`, `ALLOW_LIVE_AI` tắt khi offline | `HYBRID_ROUTE_MODE = "local-only-scoped"`, `ALLOW_LIVE_AI = "0"` |
| **Model 1 (`local_slm_runtime.py`)** | Mặc định sản phẩm `V9_LOCAL_SLM_MODEL_KEY = "qwen3-0.6b-axo-v9-q4_k_m"` (`local_slm_runtime.py:43`), profile `"b2"`, wire `"v9_dict"`, recovery `"off"` | **P11 Eval Config (chốt kiểm định):** `p11-r2-mixed-q5_k_m` (SHA `c8fdc5b7c70d67228af939cfd9545ff439efcd7dc058b798d256e10b73bd4583`), wire `capability_dual_v10_r2`, profile `p4`, recovery `"off"` (tắt `bounded_fallback_r2_v10`), nền tảng `ubuntu-x64` (`llama-b12470`) |
| **Dynamic Construction & Search (`policy.py`)** | `AXO_DYNAMIC_CONSTRUCTION_MODE` mặc định tắt suffix (`""`), `DEFAULT_SEARCH_ENGINE = "optimized"` | `AXO_DYNAMIC_CONSTRUCTION_MODE = "experimental"`, `AXO_CONSTRUCTION_SEARCH_ENGINE = "optimized"` (kế hoạch chứng minh opt-in `optimized-s2-cinsl-symbolic` sẵn sàng tách biệt trong `SEARCH_ENGINES`) |
| **Model 2 (`policy.py`)** | `DEFAULT_MODEL2_POLICY_PROFILE = "v5_shipped"`, `AXO_VACL_MODE = "off"` | `AXO_MODEL2_ADVISOR_MODE = "trained_policy"` · Comparator tuyến tính **`Rel98`** (artifact SHA `efc30dde0009fd618a536361a2aa4e28602f3fa5d58461e28a0a2338fdf92580`, weights SHA `3417fb2678a680d945e5b121e6b9a0455e6a63832c73aaff55b46b8d2a4b6bca`), `operator_contract_hash = a6dd514b48a50638`, `operator_contract_hash_v2 = be5d09cbf387319c`. *Lưu ý nghiên cứu:* `ResMLP16-Rel98` không vượt `Rel98` nên giữ nguyên `Rel98`. |

### 19. Candidate 168 đã được đóng băng và xác minh chưa?
- **Đã đóng băng và xác minh toàn vẹn ở cấp kho mã cục bộ:**
  - `docs/evaluation/semantic-benchmark/EVALUATION_CANDIDATE.json` đóng băng lúc `2026-12-13T04:31:01+00:00` (commit `52179f15d`, product `fae8aa4c3`, `cay_lam_viec_sach = true`, `187` files `61b39143959eb8f87a0dfd1cd2a92ffff2c429282c553726d2e23ade622f7748`), theo sau bởi refresh metadata 3 template C21 tại `0d1251598` (`PENDING_OWNER_DECISION`, `paid_project_confirmed = false`).
  - `freeze_evaluation_candidate.py --verify` -> exit `0` · `--verify-historical` -> exit `0` · `lock_cache_identity.py --verify` -> exit `0` (`57ad012388ff078c8864f64ee3e02f0d518bff9cfea8340c42f6ed90bf95dc6e`) · 5 guard suites -> `215/215 passed` (`190.72s`).

### 20. Những blocker thực sự còn tồn tại là gì?
- **Không còn blocker kỹ thuật nội bộ** trong phạm vi phát triển phần mềm/bảo mật/chất lượng dựng hình (`TEXT_ONLY_LOCAL_MODEL1`).
- Các cổng phụ thuộc **ngoài quyền tự động của phiên** còn lại:
  1. **Quyết định của Owner về `H-1` & `main` merge/push:** phê duyệt cho phép mở kiểm định độc lập `H-1`, merge `feat/simulation-first-integration` vào `main`, và push remote.
  2. **Triển khai Production thực địa (`PRODUCTION_DEPLOYMENT_VERIFIED = NO`):** xác thực VPS, PostgreSQL managed, HTTPS/TLS, CORS/CSRF thực tế, `ALGOSIM_DIAGNOSTICS_TOKEN` / `EXPOSE_RUNTIME_DIAGNOSTICS=0`, Vercel domain, backup tự động, và provisioning `llama-b12470-bin-ubuntu-x64.tar.gz` trên Linux.
  3. **Mạng OCR ảnh độc lập (`Scope Override`):** chiến dịch phát triển/tích hợp OCR riêng trong tương lai khi Owner yêu cầu.
  4. **Học liên tục & Biên năng lực đã định nghĩa (`LEGACY_FULLY_RETIRED = NO`):** `CONTINUAL_LEARNING_EFFECTIVENESS_NOT_ESTABLISHED` (chưa có dữ liệu phản hồi giáo viên thực tế tại lớp, `AXO_VACL_MODE="off"`), giữ nguyên ranh giới góc nhị diện tù `UNSUPPORTED_OPERATOR` và lớp tương thích nội bộ `RequestContract`.

### 21. `H-1` đã đủ điều kiện mở chưa?
- **Đủ toàn bộ điều kiện kỹ thuật tiên quyết (`TECHNICALLY_QUALIFIED_APPROVAL_PENDING`), nhưng CHƯA được phép mở khi chưa có lệnh phê duyệt của Owner** (xem [H1_READINESS_CHECKLIST.md](H1_READINESS_CHECKLIST.md)). Trạng thái giữ nguyên: **`INDEPENDENT_H1_VALIDATION = NOT_MEASURED`**.

---

## Phần B — Coverage Matrix các Họ Hình học & Danh sách 22 Bài mẫu

### 1. Ma trận Độ phủ Họ Hình học (Candidate 168)

| Họ hình học / Mục tiêu | Tầng Toán & Kernel | Tầng Formation & Presentation (`C168`) | Bằng chứng trực tiếp |
|---|---|---|---|
| **Hình chóp (tam giác/tứ giác/đều)** — thể tích, đường cao, khoảng cách điểm–mặt, góc | `GOAL_VERIFIED`, Gram exact + Witness-Only | Chuẩn hóa 3 bước dựng khối + badge `"Được dựng"` / `"Được suy ra"`, ẩn mặt phẳng phụ khi hoàn tất, không rò đáp số | L6 `211/211`; Chromium `01`, `04`, `07`, `09`, `10`; Docker `L_PYR_DIST_DEDUP`, `L_PYR_VOL_TEACHER` |
| **Tứ diện / Tứ diện vuông / Đều** | `GOAL_VERIFIED` | Đường cao, vuông góc, mặt cầu ngoại tiếp/nội tiếp & thu hồi đường tròn lớn | L6 `tetra_inscr` (bước 4->5); Docker `S.XYZ` parallel student probe |
| **Hình lăng trụ / Lập phương / Hộp chữ nhật** — khoảng cách, góc, thiết diện | `GOAL_VERIFIED` | Giao tuyến song song, thiết diện `closed=false->true`, nhãn mặt giữ theo đề | `lap-phuong-thiet-dien-bat-ky`, `lang-tru-tam-giac-thiet-dien`, L6 `J1`/`J2` (`2a²√34`, sai số `1.735e-18`), `211/211` |
| **Đường thẳng chéo nhau** | `GOAL_VERIFIED`, đa phương án chính tắc | `deduplicate_isomorphic=True`; 3 nhãn phân biệt (`Đoạn vuông góc chung trực tiếp`, `Mặt phẳng phụ chứa SA, song song với CD`, `Mặt phẳng phụ chứa CD, song song với SA`) | L6 `C168_L6_SYSTEMIC_CHECKS`; Docker `L_SKEW_DIST_MULTI` (`3` cách, `a`); Chromium `05_skew_dist_method_tabs.png` |
| **Mặt cầu / Khối cầu độc lập & Tiếp xúc / Cắt mặt phẳng** | `GOAL_VERIFIED`, `36π` / `36πa³` | **Đã sửa tại `b451173cb`–`fae8aa4c3`:** tâm + bán kính đại diện -> `sph_main__great_circle` -> quay quanh đường kính nội mặt phẳng (`dot=0.000e+0`) -> thu hồi đường tròn lớn -> `"Thể tích khối cầu"`, bỏ điểm ma `A` | `test_session2_quality_closure.py`; `axo-sphere-and-cross-family-pedagogical-gate.test.tsx`; Chromium `02`, `03a`/`03b`/`03c`, `06` |
| **Mặt cầu ngoại tiếp / nội tiếp dẫn xuất** | `GOAL_VERIFIED` | **Đã sửa:** đồng bộ dựng và thu hồi `circ_great_circle_sph_out`/`sph_in` tại bước đóng cầu; đồng bộ `h12snrp1` | L6 `pyr_circum` (`8->9`), `tetra_inscr` (`4->5`); Chromium `10_teacher_answers_and_step_editor.png` |
| **Hình nón & Hình trụ** — đường sinh, thiết diện trục/song song đáy/elip | `GOAL_VERIFIED`, `J1` `40a²`, `125πa²/4` | Đạt sẵn từ nền `C167`, giữ mặt phẳng nguồn `(Q)` và tam giác trục/cắt elip, không lẫn sang mặt cầu | L6 `J1_H2_CYL_RECT`, `J1_H2_CYL_ELLIPSE`; `test_curved_foundation.py`; 5 mẫu nón/trụ |
| **Góc hai mặt phẳng / Nhị diện `[0°, 90°]` vs Nhị diện tù `(90°, 180°]`** | Exact Gram `N_AB >= 0`; tù giữ fail-closed | `[0°, 90°]` hạ an toàn sang `angle_plane_plane`; nhị diện tù giữ `UNSUPPORTED_OPERATOR`, không ép `120° -> 60°` | `test_gaclq_dihedral_boundary.py`; Full T3 `16,750` passed |

### 2. Danh sách 22 Bài mẫu Chính thức đã Rà soát (`sample-catalog-meta.ts`)

Toàn bộ `22/22` bài mẫu chính thức đều vượt qua các bài kiểm thử trình bày và đồng bộ catalog (`test_personal_library.py`, `test_curved_foundation.py`, Vitest `2,530/2,530`), trong đó **5 bài mặt cầu** được kiểm định thêm theo tầng Layer E và trên Chromium thực tế, còn `mat-phang-tiep-xuc-mat-cau` được cập nhật đồng bộ khóa định danh:

- `chop-thiet-dien-ba-diem` (kiểm trực quan Chromium Flow 1 — `01_official_sample_explained.png`) · `lap-phuong-thiet-dien-bat-ky` · `khoang-cach-diem-mat-phang-nghieng` · `goc-nhi-dien-hai-mat-phang` · `khoang-cach-hai-duong-cheo-nhau` · `lang-tru-tam-giac-thiet-dien` · `thiet-dien-chop` · `mat-cheo-sac` · `vuong-goc-chop` · `mp-vuong-goc-duong` · `the-tich-chop` · `oxyz-giao-diem-duong-mat`
- **Nhóm 5 bài mặt cầu (kiểm trực tiếp trên Chromium Flow 2 + Layer E):** `mat-cau-cat-mat-phang` (bỏ điểm ma `A`, `sphere-secant-plane-intersection`, `02_sphere_secant_step0_clean.png`) · `mat-phang-tiep-xuc-mat-cau` (**đã cập nhật** `historyId`/`history_id = "h12snrp1"`, `configHash = "7534dafca0bd7bc3"`) · `chop-mat-cau-ngoai-tiep` (Flow 8 `10_teacher_answers_and_step_editor.png`) · `cau-cat-mat-phang` · `cau-the-tich`
- **Nhóm 5 bài nón / trụ (giữ nguyên đạt chuẩn):** `hinh-non-cat-song-song-day` · `tru-truc-xien` · `tru-thiet-dien-tron` · `non-duong-sinh` · `non-thiet-dien-truc`

---

## Phần C — Bằng chứng Trực quan & Hoạt ảnh Từng Bước (`12/12` ảnh Chromium đã kiểm)

Tất cả 12 ảnh chụp được lưu tại `<storage_root>/evidence/final-integration-construction-quality-qualification/screenshots/` và đã được kiểm tra trực quan đầy đủ (`0` lỗi trang, `0` lỗi console ngoài dự kiến, `0` request ngoại mạng):

1. `01_official_sample_explained.png`: Bài mẫu `chop-thiet-dien-ba-diem` (Bước 12/12), ngũ giác thiết diện `MENPF` chuẩn nét liền/nét khuất, badge `"Được suy ra"`, phần `"Xem giải thích"` mở rộng đúng giao tuyến các mặt.
2. `02_sphere_secant_step0_clean.png`: Bài mẫu `sphere-secant-plane-intersection` (Bước 7/7), Bước 1 ghi `"Dựng mặt cầu tâm I, bán kính R = IX"` không còn điểm tự do `A`, mặt phẳng cắt `(P)` đã thu hồi, rõ ký hiệu vuông góc `IH ⊥ HM`, không lộ đáp số.
3. `03a_sphere_anim_early.png` (`p = 0.1059`, `vis = "false"`): Nhịp đầu hoạt ảnh Bước 3 trên `T_SPHERE_VOL` tự động sinh — tâm `O` và điểm bán kính `X` định vị rõ ràng.
4. `03b_sphere_anim_revolve.png` (`p = 0.5499`, `vis = "true"`, `axisDot = 0.000e+0`, `deg = 30.5`): Nhịp quay đường tròn lớn màu xanh quanh đường kính `OX` nằm ngay trong mặt phẳng đường tròn (`|e1 · circleNormal| = 0`), kèm vệt quét chuyển động.
5. `03c_sphere_anim_complete.png` (`p = 1.0`, `vis = "false"`): Hoàn tất đóng vỏ mặt cầu trong suốt thoáng nhẹ, đường tròn lớn trung gian `sph_main__great_circle` tự thu hồi khỏi trạng thái hoạt ảnh.
6. `06_sphere_volume_wording.png`: Bước 4/4 `T_SPHERE_VOL` ở chế độ Học sinh — câu kết luận `"Mặt cầu (S) tâm O và bán kính mặt cầu đã xác định thể tích khối cầu."`, sạch 100% từ nón/trụ và ẩn `36π`.
7. `04_pyramid_dist_dedup_student.png`: Bài tự động `PYR_DIST` (`S.ABCD`, `d(A, (SBC))`) — chỉ còn `1` phương án sau khử trùng đồng cấu, mặt phụ `(SAB)` đã thu hồi sạch tại Bước 5, rõ `AH ⊥ SB`, badge `"Được dựng"`, không lộ `a√2/2`.
8. `05_skew_dist_method_tabs.png`: Bài tự động `SKEW_CD` (`d(SA, CD)`) — hiển thị đủ 3 tab `Cách 1 | Cách 2 | Cách 3` của Product Security với nhãn phương án tường minh `"Mặt phẳng phụ chứa CD, song song với SA"`.
9. `07_docx_upload_served.png`: Tải tệp `.docx` (`vlm_calls = 0`) dựng hình chóp `S.ABCD` thành công (`SERVED`, Bước 4/4 `"Khối hình chóp S.ABCD có đáy ABCD và đường cao hạ từ đỉnh S xác định thể tích."`).
10. `08_forced_password_change_gate.png`: Cổng bắt buộc đổi mật khẩu (`"Đặt lại mật khẩu"`, PS-01 fix verified — phiên cũ `401`, API `403`, form đổi mật khẩu mở ra đúng quy trình và mở khóa lại sau khi đặt mật khẩu mới).
11. `09_shared_readonly_zero_leak.png`: Liên kết chia sẻ công khai `/s/<id>` ở chế độ khách (`CHỈ XEM`), 6 bước đầy đủ `AH ⊥ (SBD) tại H`, không lộ đáp số trong DOM lẫn payload.
12. `10_teacher_answers_and_step_editor.png`: Tài khoản Giáo viên trên `pyramid-circumscribed-sphere` xem được đáp số (`2√3/3`) và sửa Bước 8 (`mp_tt_AB`) thành công (`committed`, bền vững qua tải lại trang).

---

## Phần D — Formal Qualification Receipts (`Candidate 168`, Head `0d1251598`)

| Cổng kiểm chuẩn | Kết quả thực đo trên `0d1251598` | File bằng chứng (`<storage_root>/evidence/final-integration-construction-quality-qualification/`) |
|---|---|---|
| **0. Candidate Integrity & 5 Guard Suites** | `freeze --verify` exit `0` (`187` files, `61b39143959eb8f8...`); `--verify-historical` exit `0` (`fae8aa4c3`); `lock_cache_identity --verify` exit `0` (`57ad012388ff078c...`); 5 guard suites **`215 passed`** (`190.72s`) | `docs/evaluation/semantic-benchmark/EVALUATION_CANDIDATE.json`, `backend/cache_identity.lock.json` |
| **(a) Authoritative Full T3 (`full-gate.mjs`)** | **`FULL_PRODUCT_GATE_PASS`** (`3,098.4s`): Backend **`16,750 passed`**, `11 skipped`, `35 deselected`, `13 xfailed`, `15 warnings` (`2,919.18s`, `0 failed, 0 errors`); Vitest **`227 files, 2,530 tests passed`** (`155.56s`); `tsc -b && vite build` PASS (`5.16s`); Demo **`5/5 + 1/1`**; Crash **`6/6`, `0` 500s** | `full_gate_c168.log` |
| **(b) L6 Closed-Loop & Semantic Quality** | **`PASS`**: `14/14` pytest (`2.56s`); **`211/211`** plans (`L1=L2=L4=L6=211`, `0` unused aux/duplicate/machine-ID leak/empty step); `J1 8/8`; `J2` `2a²√34` (`1.735e-18`); `J3 8/8`; `J4 30+6+2`; `k2_k4` `20/20 (41 plans)` (`1.43 ms` parse, `1,108.81 ms` integrated vs `1,712.84 ms` off); `C168_L6_SYSTEMIC_CHECKS` PASS | `l6_closed_loop_pytest_c168.log`, `l6_closed_loop_c168.log`, `l6_closed_loop/receipts/geometry_quality_and_product_path_receipt.json` |
| **(c) Live PostgreSQL 16 (`pytest -m postgres`)** | **`PASS`**: **`22 passed`**, `16,787 deselected`, `1 warning` (`231.31s`), `PG_PROCS = 0` | `pg16_final_c168.log` |
| **(d) Live Chromium E2E + F-11 Diagnostics RBAC** | **`BROWSER_E2E_ALL_PASS`**: `12/12` PNGs visually verified, `dist_index_sha256 = 3b814271...`, `0` page/console/external errors, `/api/health` omits `runtime`, F-11 diagnostics RBAC (`403` student / `200` admin, `cacheVersion="168"`), `sphere_revolve` `axisDot = 0.000e+0` | `browser_e2e_final_c168.log`, `browser_e2e_final_c168.json`, `browser_e2e_final_c168_uvicorn.log`, `screenshots/*.png` |
| **(e) Docker Linux `4c/4G --network=none` P11 + Security** | **`LINUX_4C4G_P11_PASS`** (`34.39s`): `git_sha = 0d1251598...`, `cache_version = "168"`, `backend_app_tree_sha256 = 00c4e974c8...`, `p11-r2-mixed-q5_k_m` (`c8fdc5b7...`, `capability_dual_v10_r2`, `p4`, recovery `off`, `ubuntu-x64`), `7/7` Teacher (`P13A-PAR-08` `cos²=3/4 LOCAL_SLM_GROUNDED slm_inference_calls=1 typed_fact_ai_ms=4056.85`), `3/3` parallel Student (`ATTACHED` zero-leak), F-11 RBAC (`403/200`), step-edit `403`, `.docx` `200`, `.png` `503`, peak **`1,133.58 MiB`**, `oom = 0`, `oom_kill = 0`, `remaining_child_procs = []` | `docker_build_c168.log`, `docker_linux_4c4g_p11_c168.log`, `docker_linux_4c4g_p11_c168.json` |
| **Gói kiểm tổng toàn bộ bằng chứng** | **`25/25`** checksum khớp 100% | `SHA256SUMS.txt` (`3c72ffe54d7e731d1f1c5631f79cf593b00667d385db0fa74d741988718f8d6f`) |

---

## Phần E — Quy trình Rollback

1. **Quay về `Candidate 167` đã kiểm định trước đó (tiến tới, không viết lại lịch sử Git):** dùng `git revert` trên nhánh `feat/simulation-first-integration` quay về `27c6bfad7ff474237c5a882a885b6194b8b370d6` (chỉ áp dụng nếu cần bỏ thay đổi sau `C167`), hoặc bật lại snapshot lưu trữ `archive/prior-EVALUATION_CANDIDATE-167.json` & `archive/prior-cache_identity.lock-167.json` cùng `git revert` tương ứng.
2. **Rollback kiến trúc trước cutover Hybrid `/4`:** tag `pre-hybrid-cutover-f986e897` (`f986e897bd266d06d4a9c5fa78c05463b7b247bf`). Không kích hoạt `HYBRID_ROUTE_MODE=off` (tuyến này cố ý trả HTTP `503 INVALID_HYBRID_ROUTE_MODE`).
3. **Rollback dữ liệu cache sau nâng `CACHE_VERSION = "168"`:** các dòng cache cũ mang chính sách `167:route-d*` tự động MISS an toàn dưới `168:route-d*` (xác minh bởi `test_cache_candidate_168_invalidation.py`), không cần xóa bảng DB thủ công.
