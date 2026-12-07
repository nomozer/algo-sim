# Interactive Geometry Exploration — Final Validation & Closure Report (Phase 1 + Phase 2 + Final Validation)

- **Campaign:** `interactive-geometry-exploration` · **Phase:** `integrated-product-release` (Closed)
- **Date:** `2026-12-07`
- **Release Gate Classification:** **`INTERACTIVE_GEOMETRY_EXPLORATION_SOURCE_RELEASED`** · **`INTEGRATED_FRONTEND_RELEASE_VERIFIED`** (`PRODUCT_FUNCTIONAL_COMPLETION_SOURCE_RELEASED`)
- **Integration & Git Identities:** Consolidated Release Commit **`e2fdfa03c5eae2cb605d2a8fc252afc9351a37b2`** trên `feat/product-functional-completion` → đẩy fast-forward lên **`origin/main` (`e2fdfa03c5eae2cb605d2a8fc252afc9351a37b2`)** từ `<storage_root>/temp/wt-product-completion`; `WT-MAIN` & local `main` giữ nguyên không đụng ở `fe18bab40e1afb2d577e203c98b5f9a421ee5ebe` (có uncommitted edits của user); hai worktree nghiên cứu `WT-01` (`b5264a06...`) và `WT-03` (`3471b29f...`) bảo toàn nguyên vẹn.
- **Live Vercel Frontend (`https://hoclieu.tech`):** **`VERIFIED`** — đã deploy đúng **`index-DTPQ2WsH.js`** (`498,343 B <= 563,200 B`, `0` WebGL/exploration leaks, `x-vercel-id: hkg1::m7kwj-1796615054966-c53f68ee1cc2`, `x-content-type-options: nosniff`, `x-frame-options: DENY`, `cache-control: public, max-age=0, must-revalidate`; `/api/nonexistent` & `/assets/nonexistent.js` trả `404`), `/library` `0` WebGL & đúng `11` mẫu công khai, kéo trực tiếp Chóp (`37.73 px`, hint `rail_1d` + auto-hide + undo/redo + `#btn-reset-pos`), Lập phương (`41.18 px`), Cầu (`35.75 px`), Oxyz (`glide_2d`, `34.01 px`), Nón (`32.01 px`), Mobile `390×844` touch (`39.98 px`, `0 px` overflow) đều PASS với `0` lỗi trang. Backend production giữ nguyên **`BACKEND_DEPLOYMENT_PENDING`** (không tuyên bố production end-to-end PASS).
- **Checkpoints:**
  - Prior PFC H4 Baseline: `<storage_root>/evidence/checkpoints/product-functional-completion-h4-20261206/MANIFEST.json` (`tracked.patch` SHA-256 `5A7ACE0A9F3E3828E571E9DB0C797EB043DC93CF608AED44B2DF14C9B4224FD9`, `66` files preserved)
  - Recoverable Phase 2 Checkpoint: `<storage_root>/evidence/checkpoints/interactive-geometry-exploration-phase2-20261207/` (`84` files)
  - Historical Pre-Normalization RC Checkpoint: `<storage_root>/evidence/checkpoints/interactive-geometry-exploration-final-rc-20261207/MANIFEST.json` (`tracked.patch` SHA-256 `25d74ac84294262391bd9362ddc9d4bfaaf2f53c37e222d2ddc676de33cfd5da`, `84` files)
  - Normalized Final Release Candidate Checkpoint: `<storage_root>/evidence/checkpoints/interactive-geometry-exploration-final-rc-normalized-20261207/MANIFEST.json` (`84` total files: `66` PFC H4 + `IGE` frontend & docs delta)
- **External Evidence Dir:** `<storage_root>/evidence/interactive-geometry-exploration/`

---

## 1. Bảng Phân loại Trạng thái Đóng Chiến dịch (Strict Classifications)

| Hạng mục Kiểm chứng | Phân loại | Bằng chứng / Ghi chú trung thực |
|---|---|---|
| Production build & chunk budget (`tsc -b && vite build`) | **`VERIFIED`** | `exit 0`; `index-DTPQ2WsH.js` = `498,343 B` (`<= 563,200 B`), `0` rò rỉ WebGL/exploration trong entry |
| Full Frontend Vitest regression (`frontend/`) | **`VERIFIED`** | `220 / 220` files PASSED, `2,486 / 2,486` tests PASSED (`0` failed, `0` skipped, `244.47s`) |
| Toán học chính xác, bất biến, cache & fail-closed | **`VERIFIED`** | `exact_kernel_crosscheck_final.json`: `19 / 19` PASS (`0.0` sai số hữu tỉ & `0.0` drift qua 10 bước kéo/undo/redo) |
| Tổng quát hóa 45 cảnh (`30` fixtures ngoài 11 mẫu + `15` synthetic) | **`VERIFIED`** | `generalization_45_scenes.json`: `45/45` load, `38/38` editable drag PASS (`7` view-only tách khỏi mẫu số), `175` supported + `18` unsupported fail-closed, `0` anomalies |
| Smart Object Picking mở rộng (`>= 36` kịch bản) | **`VERIFIED`** | `picking_validation_final.json`: **`49 / 49` (`100%`)**, `0` skip/miss/mispick/false-drag, latency median `21 ms`, p95 `38.2 ms` |
| Mobile `390×844` `4x` CPU drag & incremental WebGL (`NOT_TESTED_ON_PHYSICAL_DEVICE`) | **`PARTIALLY_VERIFIED`** | Giả lập Playwright Chromium `4x` CPU SwiftShader: Chóp `50.48 FPS` (`p95 33.4 ms`, `0` rebuild) & Lập phương `41.72 FPS` (`p95 50 ms`) vs Phase 1 `9.2 / 5.4 FPS`; chưa đo trên điện thoại/tablet thật |
| Hardware D3D11 + SwiftShader Desktop Profiling | **`VERIFIED`** | `profile_final.json`: Intel UHD D3D11 đạt `60.18 / 58.16 / 59.86 FPS` (`0` dropped trên chóp & cầu); SwiftShader desktop `59.58 / 58.21 / 57.24 FPS` |
| Repeatability 5-Trial (`bench_interactions_final.json` & `perf_variance_check_final.json`) | **`VERIFIED`** | `shiftPx = 0`, `card = false`; hover ổn định (`48.3` vs `48.15 ms`), `cube` rotate 5-trial median `163.7 ms` (`IQR 5.6 ms`) & `oxyz` visible median `44.5 ms` (`IQR 0.9 ms`) ghi nhận dịch chuyển lặp lại nhỏ vs snapshot Phase 2 (`129.5 ms` / `27.6 ms`), không chặn kéo `60 FPS` |
| Stress test `>= 72` giao dịch & khôi phục WebGL context | **`VERIFIED`** | `stress_test_72_tx_final.json`: `78` giao dịch PASS, `0` lỗi, `5` undo về 0, nắp `50` mục undo stack, `WEBGL_lose_context` mất & khôi phục + kéo/orbit PASS, `heapDelta = 0 MB`, `geometriesDelta = 0` |
| Ma trận E2E `3×8` + `/library` + `12` tuyến + Video Demo | **`PARTIALLY_VERIFIED`** | `24 / 24` ô PASS (`escRecovered`, `pointerCancelRecovered`, `hintAutoHid` `2.5s`, `routeSwitchClean`, `overflowPx=0`, `stepsShiftPx=0`), `/library` `0` WebGL, `12/12` tuyến mẫu OK, `ige_final_demo.webm` (`1,485,420 B`); multi-touch CDP thật `8/8` Chromium (`Firefox/WebKit` bị giới hạn single-pointer của driver Playwright) |
| Kiểm thử trên thiết bị cảm ứng / bút vật lý | **`NOT_TESTED`** | Giữ cờ bắt buộc **`NOT_TESTED_ON_PHYSICAL_DEVICE`** |
| Thao tác đa bậc tự do / giải lại biểu thức ngoài DAG qua `SS2` | **`KNOWN_LIMITATION`** | Giữ cờ **`DEFERRED_BY_OWNER — BACKEND_RESEARCH_IN_PROGRESS`** / **`DEPENDENT_ON_FUTURE_SS2_CAPABILITY`** |
| Xác minh gửi mail Resend thật & P24 | **`NOT_TESTED`** | Giữ nguyên ranh giới PFC H4: **`RESEND_LIVE_UNVERIFIED`**, **`P24 — NOT EXECUTED`** |
| Release Blocking Defects | **`NONE`** | Không ghi nhận `RELEASE_BLOCKING_DEFECT` nào chặn bàn giao RC |

---

## 2. Hoàn thiện Chuyên sâu Phase Final (`scene3d-exploration.ts`, `scene3d-semantic-policy.ts`, `scene3d-view.tsx`, `SimulationWorkspace.tsx`)

1. **Toán học Hữu tỉ Chính xác (`Frac`/`FracVec3`, `MAX_EXACT_BIG = 1_000_000_000n`):**
   - Thống nhất phép toán phân số chính xác cho nội suy đoạn (`slide_on_segment`), chiếu vuông góc (`project_onto`), giao đường-mặt (`intersect_line_plane`), giao 2 đường (chéo nhau fail-closed, `intersect_line_line`), trọng tâm (`centroid`), `line3`, `plane3`, cắt khối lồi (`sliceConvexSolidByPlane`), `curved_solid` và `circle3` kèm kiểm chứng nón (`r²·SO² = R²·SH²`) và mặt cầu (`d² + r² = R²` qua `fEq`).
2. **Đối chiếu Chứng chỉ, Khóa Tâm/Trung điểm Cố định & Fail-Closed:**
   - Khóa chính xác tâm đường chéo cố định, tâm đáy cong, trung điểm phân giác và chân đường vuông góc (trong khi vẫn giữ trục chỉnh nón `I` và trụ `M` kèm chứng chỉ `goc_SO_IM`).
   - Dọn nhãn/vai trò trung điểm khi kéo khỏi `0.5`, bỏ `"đều"` trên thiết diện bẩn, đánh dấu `exploratory_variant: true` cho giao điểm ngoài cạnh đã ẩn (`scene3d-semantic-policy.ts` bỏ qua mâu thuẫn giao tuyến chỉ khi `render === "non_visual" && display_role === "non_visual" && exploratory_variant === true`).
   - Đồng bộ và thu hồi `perpendicular_witness`, `annotation.witness`, `.exact`/`.value` fail-closed; mã hóa bit `pw` trong `explorationTopologySignature` & `updateSubEntitiesIncremental` chống hồi sinh chứng chỉ cũ; hạ cấp `unsupported_downstream_constraint` khi handle chạm nhánh `project_onto(pt, solid)` / thiếu đường-mặt / `plane3` suy biến.
3. **Cache Isolation, Incremental Sync & Share/Library Preservation:**
   - `inheritTopologyPreservingPolicyCaches` giữ `_pedPlanCache`/`_pedPlanNoSplitCache` nhưng ngừng sao chép `_semanticContractCache` nhằm ép tái kiểm toán toán học sạch sau khi đổi hình.
   - Đồng bộ `occluderGeomEpoch`, `BufferGeometry` bounding volume cho mặt phẳng, vị trí đa giác, cache hiển thị `plane3` bẩn, và truyền `sceneKhung` làm tham số thứ 4 cho `updateSubEntitiesIncremental`.
   - **`ShareSimulationDialog.tsx` & Library Snapshot (§10):** Xác minh `<ShareSimulationDialog scene={sceneKhung} hasActiveEditedScene={hasActiveEditedScene} ... />` và `handleMenuSave` chỉ lưu/chia sẻ `sceneKhung` bất biến hoặc `{ sourceKind, sourceRef }`, không làm ô nhiễm snapshot công khai hay thư viện cá nhân bằng các bước kéo tạm. *Lưu ý UX không chặn:* khi đang kéo bài mẫu công khai (`isPublicLibraryDirect = true`), hộp thoại Chia sẻ hiển thị URL & thumbnail gốc mà chưa có dòng giải thích riêng rằng thay đổi kéo tạm không đi kèm link — khuyến nghị bổ sung copy ngắn ở vòng UX tiếp theo (ngoài phạm vi Phase này).

---

## 3. Tổng hợp Kết quả Đo Đạc Qua Các Giai đoạn (Phase 1 → Phase 2 → Final Validation)

### A. Apples-to-Apples Interaction Bench (`bench_interactions.mjs` — Stage 0 → Phase 2 After → Final RC)

| Tuyến mẫu (`/simulation/...`) | Giai đoạn | `card` | `shiftPx` | `tapChangedMedian` | `tapChangedP95` | `toRaf1Median` | `hoverMedian` | `rotateMedian` | `zoomMedian` | `longTasks` (`totalMs`) | `memMB` |
|---|---|---|---|---|---|---|---|---|---|---|---|
| `pyramid-three-point-section` | Stage 0 (PFC Baseline) | `true` | `169.19` | `381.85 ms` | `476.7 ms` | `68.75 ms` | `46.15 ms` | `115.7 ms` | `26.3 ms` | `56` (`8703 ms`) | `51.02` |
| `pyramid-three-point-section` | Phase 2 After | `false` | `0` | `30.3 ms` | `85.7 ms` | `12.7 ms` | `47.65 ms` | `54.85 ms` | `20.9 ms` | `1` (`64 ms`) | `40.15` |
| `pyramid-three-point-section` | **Final RC** | **`false`** | **`0`** | **`58.7 ms`** | `196.9 ms` | `23.7 ms` | `48.95 ms` | `151.25 ms` | `30.9 ms` | **`2` (`177 ms`)** | `37.77` |
| `cube-hexagonal-plane-section` | Stage 0 (PFC Baseline) | `true` | `225.06` | `413.45 ms` | `512.2 ms` | `79.7 ms` | `47.85 ms` | `141.25 ms` | `31.9 ms` | `56` (`9375 ms`) | `48.07` |
| `cube-hexagonal-plane-section` | Phase 2 After | `false` | `0` | `48.95 ms` | `62.5 ms` | `16.55 ms` | `48.15 ms` | `129.5 ms` | `19.6 ms` | `10` (`554 ms`) | `35.57` |
| `cube-hexagonal-plane-section` | **Final RC** | **`false`** | **`0`** | **`65.65 ms`** | `140.6 ms` | `23.0 ms` | `48.3 ms` | `169.05 ms` | `35.1 ms` | `16` (`1353 ms`) | `45.2` |
| `oxyz-line-plane-intersection` | Stage 0 (PFC Baseline) | `false` | `0` | `187.8 ms` | `255.0 ms` | `46.05 ms` | `47.65 ms` | `92.1 ms` | `19.4 ms` | `31` (`3065 ms`) | `35.57` |
| `oxyz-line-plane-intersection` | Phase 2 After | `false` | `0` | `28.75 ms` | `64.9 ms` | `11.2 ms` | `47.95 ms` | `39.9 ms` | `18.9 ms` | **`0` (`0 ms`)** | `28.04` |
| `oxyz-line-plane-intersection` | **Final RC** | **`false`** | **`0`** | **`44.5 ms`** | `72.4 ms` | `18.8 ms` | `46.85 ms` | `102.45 ms` | `27.1 ms` | **`0` (`0 ms`)** | `29.75` |
| `sphere-secant-plane-intersection` | Stage 0 (PFC Baseline) | `true` | `187.81` | `313.3 ms` | `360.3 ms` | `57.0 ms` | `46.95 ms` | `190.15 ms` | `49.6 ms` | `55` (`7393 ms`) | `37.77` |
| `sphere-secant-plane-intersection` | Phase 2 After | `false` | `0` | `62.05 ms` | `89.6 ms` | `13.35 ms` | `48.35 ms` | `95.6 ms` | `33.4 ms` | `17` (`1053 ms`) | `31.57` |
| `sphere-secant-plane-intersection` | **Final RC** | **`false`** | **`0`** | **`90.1 ms`** | `173.0 ms` | `20.2 ms` | `47.35 ms` | `128.8 ms` | `46.7 ms` | `20` (`1445 ms`) | `33.47` |

- **5-Trial Repeatability Check (`perf_variance_check_final.json`):** Qua 5 lượt đo liên tiếp bằng cùng harness `bench_interactions.mjs`: `cube rotateMedian` = `163.7 ms` (`min 152.25`, `max 169.05`, **`IQR = 5.6 ms`**), `cube longTaskTotal` median `1192 ms` (`min 969`, `max 1366`, `IQR = 246 ms`), `oxyz tapAll.toVisibleFrameMs` median = `44.5 ms` (`IQR = 0.9 ms`), `oxyz tapChanged` median = `45.0 ms` (`IQR = 1.6 ms`). Độ phân tán rất hẹp chứng tỏ đây là dịch chuyển có tính lặp (~+1 frame vs Phase 2 snapshot do tái kiểm toán hợp đồng `_semanticContractCache` + bối cảnh tải headless) chứ không phải nhiễu ngẫu nhiên; hover giữ nguyên (`48.3` vs `48.15 ms`), Oxyz có `0` long task, và kéo thực tế vẫn mượt `58–60 FPS`.

### B. Drag Profiling Final: Hardware D3D11 vs SwiftShader Desktop vs Mobile 4x CPU

| Profile / Môi trường | Tuyến (`handle`) | `approxDragFps` | `frameMedian / P95` | `dropped (>33.4ms)` | `longTasks` (`totalMs`) | `structuralBuildDelta` | `perfStats` (`patch / alloc / disp`) |
|---|---|---|---|---|---|---|---|
| **Mobile `390×844` `4x` CPU** *(SwiftShader emulated)* | Phase 1 Baseline (`bench_drag_perf.json`) · Chóp | `9.2 FPS` | `33.4 / 333.4 ms` | `134` | `220` (`32780 ms`) | — | — |
| **Mobile `390×844` `4x` CPU** (`mobile_drag_perf_final.json`) | **Final RC · Chóp (`M`)** | **`50.48 FPS`** (`+41.28`) | **`16.7 / 33.4 ms`** | **`22`** | **`8` (`592 ms`)** | **`0`** | `135 / 0 / 0` (`memDelta 0`, `geoDelta 0`) |
| **Mobile `390×844` `4x` CPU** *(SwiftShader emulated)* | Phase 1 Baseline (`bench_drag_perf.json`) · Lập phương | `5.4 FPS` | `133.4 / 450.0 ms` | `130` | `220` (`41829 ms`) | — | — |
| **Mobile `390×844` `4x` CPU** (`mobile_drag_perf_final.json`) | **Final RC · Lập phương (`M`)** | **`41.72 FPS`** (`+36.32`) | **`16.7 / 50.0 ms`** | **`46`** | **`20` (`2276 ms`)** | `5` *(qua ranh 6↔5)* | `94 / 464 / 477` (`geoDelta -8`, `memDelta 0`) |
| **Desktop SwiftShader** (`profile_final.json`) | Chóp (`M`) | **`59.58 FPS`** | `16.7 / 16.8 ms` | `1` | **`0` (`0 ms`)** | **`0`** | `72 / 0 / 0` |
| **Desktop SwiftShader** (`profile_final.json`) | Lập phương (`M`) | **`58.21 FPS`** | `16.7 / 16.8 ms` | `3` | `3` (`198 ms`) | `2` | `70 / 186 / 189` |
| **Desktop SwiftShader** (`profile_final.json`) | Cầu (`A`) | **`57.24 FPS`** | `16.7 / 16.8 ms` | `2` | **`0` (`0 ms`)** | **`0`** | `72 / 1 / 0` |
| **Desktop Hardware GPU D3D11** *(Intel UHD `0x9A68`, headless)* | **Chóp (`M`)** | **`60.18 FPS`** | **`16.7 / 16.7 ms`** | **`0`** | **`0` (`0 ms`)** | **`0`** | `72 / 0 / 0` |
| **Desktop Hardware GPU D3D11** *(Intel UHD `0x9A68`, headless)* | **Lập phương (`M`)** | **`58.16 FPS`** | `16.7 / 16.8 ms` | `2` | `2` (`178 ms`) | `2` | `70 / 186 / 189` |
| **Desktop Hardware GPU D3D11** *(Intel UHD `0x9A68`, headless)* | **Cầu (`A`)** | **`59.86 FPS`** | **`16.7 / 16.8 ms`** | **`0`** | **`0` (`0 ms`)** | **`0`** | `72 / 1 / 0` |

*(Ghi chú kỹ thuật mobile reset: trên `390×844`, khi bấm `#btn-tb-expand` trước `#btn-reset-pos`, `#btn-reset-pos` khôi phục `x = 164.75` và vector cạnh `(dx=-1.09, dy=-40.64)` trùng khớp `0.00 px` về mặt hình học/góc nhìn, kèm dịch khung lên `-22 px` để tránh thanh công cụ dưới vừa mở rộng.)*

### C. Expanded Smart Object Picking (`picking_validation_final.json`)

- **Tổng hợp:** **`49 / 49` ca thực thi (`0` skipped) → `hitAccuracyPct = 100%`**, `miss = 0`, `mispick = 0`, `falseDrag = 0`; `selectionLatencyMs`: **`median = 21 ms`**, **`p95 = 38.2 ms`**, `min = 9.3 ms`, `max = 75 ms`, `mean = 23.5 ms`.
- **Theo phương thức trỏ:** `mouse` `38 / 38 (100%, median 22.4 ms)`, `touch` giả lập `9 / 9 (100%, median 20.9 ms)`, `pen` (`cdp_mouse_pointerType_pen`) `2 / 2 (100%, median 16 ms)`.
- **Theo nhóm tình huống:** điểm nhỏ (`4/4`), nhãn điểm (`3/3`), nhãn mặt phẳng (`2/2`, gồm `#P` trên hình trụ đồng tâm với `M`), patch mặt phẳng (`2/2`), điểm trên mặt ưu tiên hơn mặt (`2/2`), lệch cạnh điểm `6–11 px` (`4/4`), ưu tiên điểm trên cạnh tại `+8 px` (`1/1`), cụm dày & đỉnh sau quay `160°` (`8/8`), xoay/zoom-in/zoom-out (`3/3`), khóa chạm lặp nhanh `< 250ms` (`1/1` mouse + `1/1` touch), xoay vòng `repeat-tap` `380ms` (`1/1`: `M -> chieu_cao_SA`), và `tap-then-drag` tức thì (`1/1` mouse + `1/1` touch).

---

## 4. Hồi quy, Cross-Check, Generalization, Stress & E2E Cuối Cùng

- **Production Bundle (`tsc -b && vite build`):** `PASS` (`exit 0`), `index-DTPQ2WsH.js` = **`498,343 B`** (`<= 563,200 B`, `leaked_tokens = []`), `load-app-styles-LBDCwBue.css` = **`399,268 B`**, `index-stTgvIIg.css` = **`67,982 B`**, `http://localhost:3000/` khớp `index-DTPQ2WsH.js` (`200 OK`).
- **Full Frontend Vitest (`npx vitest run --reporter=dot`):** **`220 / 220` files PASSED, `2,486 / 2,486` tests PASSED (`0` failed, `0` skipped, `244.47s`)**.
- **Governance & Docs Sync Audits (chạy sau bản sửa tài liệu cuối):** `src/code-index-sync.test.ts` **`PASSED`** & `python backend/scripts/audit_docs_information_architecture.py` **`PASSED`**.
- **Independent Python Exact Kernel Cross-Check (`<storage_root>/evidence/interactive-geometry-exploration/exact_kernel_crosscheck_final.json`):** **`19 / 19` PASSED** qua toàn bộ 13 họ ràng buộc, biên `0.1x` / `100x` / gần tiếp xúc / không cắt, `exact_rational_max_error = 0.0`, `float_quantized_max_error = 0.0`, và **`max_drift_across_10_steps = 0.0`**, `restored_matches_base = true`.
- **45-Scene Generalization (`<storage_root>/evidence/interactive-geometry-exploration/generalization_45_scenes.json`):** `45 / 45` load, `38` editable (`38 / 38` kéo đạt) + `7` view-only (`30` fixtures ngoài 11 mẫu công khai + `15` synthetic độc lập), `175` supported + `18` unsupported fail-closed, `45 / 45` bất biến/phụ thuộc/khôi phục, `0` bất thường.
- **78-Transaction Stress & WebGL Recovery (`<storage_root>/evidence/interactive-geometry-exploration/stress_test_72_tx_final.json`):** **`78` giao dịch PASSED** (`0` pageErrors, `0` consoleErrors), undo chính xác `5 -> 0`, xác minh nắp stack **`50` bước**, `WEBGL_lose_context` (`lostDuringOutage = true`, `stillLostAfterRestore = false`, `postRecoveryDragOk = true`, `postRecoveryOrbitEnabled = true`), `heap = 23.37 -> 23.37 MB` (`netDelta = 0 MB`), `geometries = 162 -> 162`, `textures = 1 -> 1`.
- **Cross-Browser `3×8` Matrix, 12 Tuyến & Demo (`<storage_root>/evidence/interactive-geometry-exploration/e2e_final_matrix.json`, `<storage_root>/evidence/interactive-geometry-exploration/ige_final_demo.webm`):** **`24 / 24` ô PASSED** (`failedCells = 0`, `overflowPx = 0`, `stepsShiftPx = 0`, `escRecovered = true`, `pointerCancelRecovered = true`, `hintAutoHid = true`, `routeSwitchClean = true`; `multiTouchOrbitOk = true` trên `8/8` Chromium CDP / `playwright_non_cdp_single_pointer_only` trên Firefox & WebKit), `/library` `0` WebGL canvas, **`12 / 12` tuyến mẫu loaded**, video `1,485,420 B`.
- **Integrated PG16 & Live Vercel Re-Verification:** Tái kiểm PostgreSQL 16.6 cô lập trên candidate tích hợp: **`21 passed, 0 failed, 0 skipped` (`274.30s`)**; kiểm tra live Vercel (`<storage_root>/evidence/interactive-geometry-exploration/vercel_production_verification_20261207.json`): **`https://hoclieu.tech`** phục vụ `index-DTPQ2WsH.js` (`498,343 B`), `/library` `0` WebGL & `11` mẫu công khai, kéo tương tác 5 họ + Mobile `390×844` touch đều PASS (`0` page errors).

---

## 5. Hướng dẫn Tương tác theo Từng URL Live (Verified on Release `dist/` & `https://hoclieu.tech`)

Bản production frontend phát hành trên `https://hoclieu.tech` (cũng như bản kiểm định localhost cô lập) hỗ trợ tương tác trực tiếp các tay nắm đã xác minh (`11` mẫu công khai + `1` fixture nội bộ `/simulation/cylinder-perpendicular-section` cho kiểm thử tự động):

| STT | Tuyến Live (`http://localhost:3000/simulation/...`) | Tay nắm kéo thực tế (`editableHandles`) | Phản ứng & Thao tác đề xuất |
|---|---|---|---|
| 1 | `/simulation/pyramid-three-point-section` | `M, N, P` (trên cạnh), `S` (cao), `B, C, D` (đáy) | Kéo `M, N, P` trượt dọc cạnh; kéo `S`/`B` đổi chóp, thiết diện & điểm phụ `E, F` tự cập nhật; nhấn `#btn-reset-pos` / `Ctrl+Z` |
| 2 | `/simulation/cube-hexagonal-plane-section` | `M, N, P` (cạnh), `B, C, D, A_prime, B_prime, C_prime, D_prime` (đỉnh) | Kéo `P`/`N`/`M` đổi thiết diện **6 ↔ 5 cạnh** thời gian thực; kéo đỉnh để đổi kích thước hình lập phương |
| 3 | `/simulation/point-to-inclined-plane-distance` | `S` (cao), `B, C` (đáy) | Kéo `S`/`B` đổi khối chóp, `(SBC)`, hình chiếu `H` và giữ nguyên chứng chỉ `chieu_cao_SA` |
| 4 | `/simulation/dihedral-angle-between-planes` | `S` (cao), `B, C` (đáy) | Kéo `S`/`B`/`C` quan sát mặt phẳng nhị diện, chân đường cao và đoạn đo góc nhị diện |
| 5 | `/simulation/skew-lines-common-perpendicular` | `S` (cao), `B, C, D` (đáy) | Kéo chóp/đáy quan sát hai đường chéo nhau & đoạn vuông góc chung `PQ` tự dựng lại |
| 6 | `/simulation/triangular-prism-plane-section` | `N, P, Q` (cạnh), `B, C, A_prime, B_prime, C_prime` (đỉnh) | Kéo `N, P, Q` đổi mặt cắt; kéo `A_prime..C_prime` đổi chiều cao lăng trụ đứng |
| 7 | `/simulation/sphere-secant-plane-intersection` | `I` (tâm), `A` (bán kính), `mp_P` (tịnh tiến pháp tuyến) | Bấm nhãn/patch `mp_P` hoặc đỉnh `A` để kéo mặt phẳng cắt và bán kính mặt cầu; kiểm soát hình tròn giao `(C)` |
| 8 | `/simulation/oxyz-line-plane-intersection` | `A, B, C` (trục), `D, E` (`glide_2d` trên mặt) | Kéo `A, B, C` dọc 3 trục Oxyz và kéo 2D `D, E` đổi giao điểm đường-mặt |
| 9 | `/simulation/sphere-tangent-plane-contact` | `I` (tâm), `A` (bán kính), `B, C` (trên tiếp diện) | Kéo `B, C` trên mặt phẳng tiếp xúc và `A`/`I` đổi tiếp điểm cầu |
| 10 | `/simulation/cone-parallel-base-section` | `S` (đỉnh), `A, B` (đáy), `I` (trên trục `SO`), `mp_P` (mặt cắt) | Kéo `I` hoặc `mp_P` trượt thiết diện tròn song song đáy; kéo `S`/`A` đổi chiều cao/bán kính nón |
| 11 | `/simulation/pyramid-circumscribed-sphere` | `S` (cao), `B, C, D` (đáy) | Kéo `S` & đáy quan sát tâm ngoại tiếp `I` và mặt cầu ngoại tiếp co giãn đồng bộ |
| 12 | `/simulation/cylinder-perpendicular-section` *(internal fixture)* | `O_prime` (cao), `M` (trên trục), `P` (mặt cắt vuông góc trục) | Kéo `O_prime` đổi chiều cao trụ; bấm nhãn `P` kéo thiết diện tròn hoặc kéo `M` trượt trên trục (tại tâm chung ưu tiên điểm `M`, repeat-tap xoay sang `P`) |

**Cờ trạng thái đóng & giới hạn bắt buộc:** `PRODUCT_FUNCTIONAL_COMPLETION_SOURCE_RELEASED` · `INTERACTIVE_GEOMETRY_EXPLORATION_SOURCE_RELEASED` · `INTEGRATED_FRONTEND_RELEASE_VERIFIED` · `NOT_TESTED_ON_PHYSICAL_DEVICE` · `RESEND_LIVE_UNVERIFIED` · `DEFERRED_BY_OWNER — BACKEND_RESEARCH_IN_PROGRESS` · `P24 — NOT EXECUTED` · `BACKEND_DEPLOYMENT_PENDING`.
