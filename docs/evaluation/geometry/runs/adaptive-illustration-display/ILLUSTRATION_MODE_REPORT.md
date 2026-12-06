# Báo Cáo Nghiệm Thu `Illustration Mode` (`svg-illustration/2@2.1`) — `adaptive-illustration-display`

- **Chiến dịch:** `adaptive-illustration-display` · **Phase:** `semantic-illustration-refinement-and-final-release` *(tiếp nối & hoàn tất từ Phase 3 `illustration-data-coverage-and-release`)*
- **Ngày:** `2026-12-06` · **Phiên bản pipeline khóa:** **`svg-illustration/2@2.1`** (`ILLUSTRATION_PRESENTATION_REVISION = "2.1"`) + Hợp đồng dữ liệu Thư viện **`POST /api/library/saved/illustrations`**
- **Baseline:** `origin/main` `2e67558d10729edb0fd2e5031e15cc546842198b` · `local_head` `9d8dfa04a` · `CACHE_VERSION = "166"` · `11` `.svg` Bài mẫu nguyên byte · `templates.tsx` nguyên vẹn · `0` live Gemini · `0` live Resend · **`POSTGRESQL_16_VERIFICATION_NOT_RUN`**.
- **Mức chất lượng lõi & ngữ nghĩa trình bày:** **ĐẠT (`63/63` Render / Math Fidelity / Visual Quality / Semantic Readability trên 5 tập dữ liệu, `0` nhãn chen lấn, `0` WebGL, hình trụ xiên đạt `48,8°` trên DOM thật)**
- **Hiệu năng khung hình & Race Condition:** **ĐẠT (`12/12` lượt cold scale `N = 12, 30, 48, 100` đều có `maxFrameGapMs <= 50,0 ms`, `0` `longTasksGt50ms`; steady cold `p95 = 3,2 ms <= 25 ms`; warm `p95 = 0,0 ms <= 1 ms`; `15/15` kịch bản E2E thật gồm Race 15 unsave-during-hydration PASS)**
- **Phán quyết nghiệm thu sản phẩm:** **`ILLUSTRATION_MODE_READY_FOR_FINAL_RELEASE`** *(Đã hoàn tất toàn bộ cổng kỹ thuật trên ứng viên cô lập 24 file từ `origin/main` và `WT-MAIN`; **DỪNG TẠI CỔNG PHÊ DUYỆT OWNER** — chưa `git commit`, `merge`, `push` hay triển khai production).*

---

## 1. Đối Soát Minh Chứng Phase 1 (`svg-illustration/1`) & Phân Tách 4 Mức Đánh Giá

### 1.1 Đối soát sai lệch số liệu Phase 1 và đính chính diễn giải
1. **Đối chiếu Markdown (Run 2) vs JSON (Run 3) của Phase 1 (`svg-illustration/1`):**
   - Trong Phase 1, `run_eval_sheets.mjs` được chạy nhiều lần trong **Headless Chromium với SwiftShader** (`ANGLE (Google, Vulkan 1.3.0 (SwiftShader Device (Subzero) (0x0000C0DE)), SwiftShader driver)`).
   - [`ILLUSTRATION_MODE_REPORT.md`](ILLUSTRATION_MODE_REPORT.md) bản Phase 1 trích kết quả **Run 2** cho Phương án B (`3d-capture/4`: min `234,5 ms`, mean `386,3 ms`, max `612,0 ms`, max frame gap `617,1 ms`) và Approach A (`1,4 / 8,9 / 4,4 ms`, max gap `35,7 ms`); trong khi [`EVALUATION_RESULTS.json`](EVALUATION_RESULTS.json) (`phase1_baseline`) lưu kết quả **Run 3** (`472,5 / 422,9 / 412,2 ... 251,2 ms`, max frame gap B `472,2 ms`, Approach A cold mean `4,375 ms`, max `8,9 ms`, max gap `36,0 ms`).
   - Toàn bộ bản ghi gốc Phase 1 vẫn được bảo toàn trong trường `phase1_baseline` của [`EVALUATION_RESULTS.json`](EVALUATION_RESULTS.json) và 9 ảnh Phase 1 gốc trong `screenshots/`. Mọi số đo Chromium đều ghi rõ ngữ cảnh giả lập CPU/SwiftShader (không đánh đồng với độ trễ GPU vật lý).
2. **Rút lại phát biểu quá mức ở Phase 1:** Cụm từ *"đồng nhất tuyệt đối với 11 Bài mẫu"* trong bản Phase 1 được đính chính và rút lại. Minh họa sinh tự động chỉ dùng chung bảng màu, quy ước nét và chuẩn trình bày của hệ `Informative Mathematical Illustration`, không cam kết trùng khớp 1:1 về bố cục tinh chỉnh thủ công trên mọi trường hợp.

### 1.2 Phân tách 4 mức đánh giá độc lập
| Mức | Tên mức | Tiêu chí kỹ thuật | Ý nghĩa |
|---|---|---|---|
| **Mức 1** | **Render Success** | Trả `ok: true`, SVG hợp lệ `180×110`, `0` NaN/clipping | Pipeline không vỡ, không fallback nhầm trên `Scene3D` hợp lệ |
| **Mức 2** | **Mathematical Fidelity** | `validProjection`, `finiteCoordinates`, `zeroFabricatedSections`, `sourcePreserved` | Không sửa `Scene3D` nguồn, không bịa thiết diện hay nhãn không có căn cứ |
| **Mức 3** | **Visual Quality** | `crowdedLabelCount=0`, `labelAxisCollisionCount=0`, `labelPointCollisionCount=0`, `overlapCount=0`, `bookmarkCollisionCount=0`, framing hợp lý | Không đè trục/điểm/nhãn/góc Bookmark ở kích thước card thật |
| **Mức 4** | **Manual-Grade Parity** | So sánh định tính cạnh nhau với 11 `.svg` tinh chỉnh thủ công | Tham khảo thẩm mỹ; 11 `.svg` tĩnh công khai trên tab `Bài mẫu` vẫn giữ nguyên 100% |

---

## 2. Vòng Tinh Chỉnh Tổng Quát `svg-illustration/2` (Đã Khóa Rules)

1. **Tách phụ thuộc khỏi Nhóm B `3d-capture/4`:** Tạo [`illustration-identity.ts`](file:///d:/Documents/projects/algo-sim/frontend/src/simulations/domains/geometry/illustration/illustration-identity.ts) (`resolveFinalIllustrationState`, `computeIllustrationFingerprint`, `resolveIllustrationScope`); [`illustration-cache.ts`](file:///d:/Documents/projects/algo-sim/frontend/src/simulations/domains/geometry/illustration/illustration-cache.ts) không còn import `thumbnail-cache.ts`, hỗ trợ `revisionKey` và theo dõi `approxBytes`.
2. **Góc nhìn thích ứng (`illustration-viewpoint.ts`):** Đọc mục tiêu gồm cả đối tượng `quantity` phụ thuộc, bổ sung `minBaseOpen` và `minSegForeshorten`, giới hạn `<= 36` ứng viên và mở góc nâng 32° tổng quát (không tra sample ID).
3. **Đặt nhãn hợp nhất & chống nghẽn Oxyz (`illustration-labels.ts`, `illustration-renderer.ts`):** Đặt khoảng đệm tối thiểu `MIN_LABEL_CLEARANCE_PX = 2.0`, tính chướng ngại vật đoạn trục `axisSegments` và đầu mũi tên Oxyz kéo qua đỉnh trùng trục (ưu tiên đỉnh `3.15` > nhãn trục `2.85`) để xử lý triệt để lỗi nhãn `z` đè đỉnh `S` ở 2 ca `inscribed:*` trong Phase 1 mà không hardcode.
4. **Định dạng nhãn có kiểm chứng từ nguồn (§8):** `formatGroundedPlaneLabel` chỉ chuyển `mat_SBC -> (SBC)` khi xác minh đủ 3 đỉnh không thẳng hàng thực sự nằm trên mặt phẳng trong `Scene3D`; `formatGroundedPointLabel` chuyển `H_A` sang subscript `<tspan>` khi `A` tồn tại trong cảnh và ẩn mã kỹ thuật `_perp` (`P1_perp`, `P2_perp`).
5. **Nhấn mạnh toán học & Framing 2-pass (`148×89`, §6 & §9):** Tô tím nhạt và gắn nhãn mặt phẳng mục tiêu thuộc `display_group: "target"` / mục tiêu `quantity`; nổi bật đoạn nhân chứng vuông góc; cân tâm đẳng hướng pass 2 + lùi scale `0.91×` khi chạm lề; `escapeXml` loại ký tự điều khiển C0 và escape `& < > " '`.

---

## 3. Kết Quả Đánh Giá 5 Tập Dữ Liệu (`63/63` Đạt) & Đối Chiếu Trước / Sau

> Ghi chú trung thực tập dữ liệu: `Regression (20)` và `Holdout (10)` là tập đã dùng từ trước; `Prior Unseen Observed (12)` là tập đã quan sát ở Phase 1 (không gọi là blind holdout). `Unseen Final (10)` là tập khóa mới hoàn toàn, chạy **đúng 1 lần (ONE-SHOT)** sau khi đóng băng toàn bộ quy tắc `svg-illustration/2`.

| Tập dữ liệu | Số ca | Render OK | Math Fidelity | Visual Quality | Cold Median / P95 / Max (ms) | Crowd / Axis / Pt / Bm = 0 | WebGL | Ảnh minh chứng |
|---|---:|---:|---:|---:|---|---:|---:|---|
| **Regression** *(tập cũ)* | 20 | **20/20** | **20/20** | **20/20** | `4,1` / `10,4` / `20,2` | **20/20** | `0` | [`regression_20_v2.png`](screenshots/regression_20_v2.png) |
| **Fresh Holdout** *(tập cũ)* | 10 | **10/10** | **10/10** | **10/10** | `2,1` / `6,0` / `6,0` | **10/10** | `0` | [`holdout_10_v2.png`](screenshots/holdout_10_v2.png) |
| **Prior Unseen Observed** *(Phase 1 -> v2)* | 12 | **12/12** | **12/12** | **12/12** | `3,6` / `5,9` / `5,9` | **12/12** | `0` | [`prior_unseen_12_v2.png`](screenshots/prior_unseen_12_v2.png) |
| **Public 11 Style Parity** | 11 | **11/11** | **11/11** | **11/11** | `2,6` / `5,9` / `5,9` | **11/11** | `0` | [`public11_parity_v2.png`](screenshots/public11_parity_v2.png) |
| **Locked Unseen Final** *(ONE-SHOT)* | 10 | **10/10** | **10/10** | **10/10** | `4,5` / `25,6` / `25,6` | **10/10** | `0` | [`unseen_final_10_v2.png`](screenshots/unseen_final_10_v2.png) |
| **Tổng cộng 5 tập** | **63** | **63/63** | **63/63** | **63/63** | — | **63/63** | **`0`** | [`before_after_defects.png`](screenshots/before_after_defects.png) |

**Các sửa lỗi trực quan xác minh từ [`before_after_defects.png`](screenshots/before_after_defects.png):**
- `inscribed:base_circles_square_pyramid`: từ Phase 1 `NEEDS_REFINEMENT` (`z` đè đỉnh `S`) lên `Visual Quality = PASS` (`minGap = 8,49 px`, `crowd = 0`, `labelAxisCollision = 0`).
- `inscribed:insphere_square_pyramid`: từ Phase 1 `NEEDS_REFINEMENT` lên `Visual Quality = PASS` (`minGap = 10,72 px`, `crowd = 0`, `labelAxisCollision = 0`).
- `multiplan:dist_point_plane_p0`: hiển thị `H` kèm subscript `A` (`H_A`), mặt phẳng `(SBC)` sạch không còn `mat_SBC`.
- `multiplan:skew_lines_p0`: ẩn `P1_perp`/`P2_perp`, giữ nét mục tiêu xanh và đoạn vuông góc chung terracotta sắc nét.
- `khoang-cach-diem-mat-phang-nghieng`: hiển thị nổi bật mặt phẳng `(SBC)` và nhãn góc nhìn mở rõ chân đường vuông góc.

---

## 4. Tích Hợp Thư Viện Cô Lập (`origin/main` `2e67558d1`), Đo Đạc Thật & Ma Trận Cung Cấp Dữ Liệu Tương Lai

### 4.1 Thiết kế tích hợp thực tế & giới hạn dữ liệu
- Vì cây làm việc chính `WT-MAIN` đang chứa thay đổi Nhóm B (`3d-capture/4`) chưa commit của Owner/nhánh khác, việc nối [`saved-illustration-resolver.ts`](file:///d:/Documents/projects/algo-sim/frontend/src/simulations/domains/geometry/illustration/saved-illustration-resolver.ts), [`IllustrationSurface.tsx`](file:///d:/Documents/projects/algo-sim/frontend/src/simulations/domains/geometry/illustration/IllustrationSurface.tsx) và [`LibraryView.tsx`](file:///d:/Documents/projects/algo-sim/frontend/src/components/LibraryView.tsx) được dựng và kiểm chứng trên **worktree ứng viên cô lập sạch từ `origin/main` `2e67558d1`** (sau đó dọn sạch worktree tạm, xuất patch tham chiếu, giữ nguyên `WT-MAIN` ngoài thư mục `illustration/*` và `docs/`).
- `LibraryView.tsx` đăng ký reactive tới `useAppStore((s) => s.history)` + `effectiveWorkspaceTabs` + `sharedViewerRecord`:
  - **Thẻ `personal_history` trong top 30 Lịch sử / đang mở ở Tab Workspace:** nâng cấp tự động ngay khi `/api/history` tải về (`cold login`), không gọi API mở từng thẻ (`zeroPerCardOpenCalls = true`), cập nhật SVG khi đổi revision (`revisionInvalidationChangedSvg = true`), xóa cache nguyên tử khi đăng xuất/đổi tài khoản (`logoutGuestVisible = true`, `crossAccountIsolationSvgDistinct = true`), Desktop/iPad/Mobile tràn ngang **`0 px`**.
  - **Thẻ `public_sample` đã bookmark & 11 `Bài mẫu`:** giữ nguyên `<img>` `.svg` tĩnh (`/assets/library/samples/*.svg`).
  - **Thẻ `personal_history` đã xóa khỏi Lịch sử (DP-2), cũ hơn top-30 (DP-3), `shared_link` chưa mở viewer, và mục `revoked`/`source_deleted`:** fail-closed về `GeometryFamilyIcon` hoặc `IconUnlink` ([`library_saved_desktop.png`](screenshots/library_saved_desktop.png), [`library_saved_missing_fallback.png`](screenshots/library_saved_missing_fallback.png), [`library_saved_ipad.png`](screenshots/library_saved_ipad.png), [`library_saved_mobile.png`](screenshots/library_saved_mobile.png), [`library_saved_account_switch_reload.png`](screenshots/library_saved_account_switch_reload.png)).

### 4.2 Đo hiệu năng thật trên Library `Đã lưu` (Chromium SwiftShader, `glCreated = 0`)
| Quy mô lưới thẻ | Ready SVG / Fallback | Cold Median / P95 / Max (ms) | Warm Median / P95 (ms) | Max Scroll Frame Gap (ms) | Cache RAM ước tính (`30/64`) | DOM drift sau 6 lần chuyển tab | Heap delta trước GC (dev) |
|---|---:|---|---|---|---|---:|---:|
| **12 thẻ** | `12 / 0` | `3,5` / `5,8` / `5,9` | `0,1` / `0,2` | `18,5` | `~182 KB` | **`0`** (`876` nodes) | `+1,78 MB` |
| **30 thẻ** | `30 / 0` | `2,5` / `4,6` / `5,3` | `0,0` / `0,1` | `21,5` | `~401 KB` | **`0`** (`1.762` nodes) | `+21,21 MB` |
| **48 thẻ** | `30 / 18` *(giới hạn top-30 client)* | `2,8` / `5,0` / `8,7` | `0,1` / `0,2` | `25,4` | `~401 KB` | **`0`** (`2.128` nodes) | `+23,14 MB` |

- Kiểm tra an toàn XML/XSS trên tiêu đề & tên điểm độc hại (`<script>`, `onload=`, ký tự null `\u0000`): `{ ok: true, hasRawScript: false, hasEscapedLt: true, hasOnloadAttr: false, hasNullByte: false }`.

### 4.3 Ma Trận So Sánh Kiến Trúc Cung Cấp Dữ Liệu Thư Viện Tương Lai (§14)
| Phương án | Kích thước payload | Độ trễ hiển thị | Số request mạng | An toàn DP-2 (`history_hidden_at`) | Phủ `shared_link` | Phủ bài `> 30` (DP-3) | Thay đổi backend | Độ phức tạp cache / invalidation | Khuyến nghị dài hạn |
|---|---|---|---|---|---|---|---|---|---|
| **1. Client-only History / Workspace / Share** *(hiện tại)* | `0 B` thêm | `2–6 ms` khi có trong History | `0` thêm | **Tuyệt đối** | Kém *(chỉ khi đang mở `/s/:id`)* | Không *(rơi fallback)* | **Không** | Thấp *(theo `updatedAt`)* | Giải pháp tạm an toàn cho giai đoạn 0 sửa backend |
| **2. Compact Illustration Summary trong `GET /api/library/saved`** *(tọa độ 2D hoặc `IllustrationScenePlan` thu gọn)* | Nhẹ (~`2–5 KB`/mục trước gzip) | Hiển thị ngay trong 1 lần mở `/library` | `1` *(có sẵn)* | Cao *(máy chủ kiểm `availability` / `canOpen`)* | **100% khả dụng** | **100% khả dụng** | Trung bình *(mở rộng serializer `SavedSimulation`)* | Trung bình *(khóa theo `updated_at` & schema SVG)* | Tốt cho tải tức thì nhưng làm phình response danh sách khi lên trăm mục |
| **3. Batch Hydration Endpoint giới hạn** *(vd `POST /api/library/saved/illustrations` theo trang 12–24 ID, có kiểm quyền)* | Trung bình *(chỉ trang đang xem)* | Trễ 1 vòng mạng `~30–100 ms` | `1` / trang hiển thị | **Cao** *(máy chủ chặn DP-1/DP-2/revoked)* | **100% khả dụng** | **100% khả dụng** | Trung bình-Cao *(endpoint mới + kiểm ACL)* | Trung bình-Cao *(sync pagination + cache client)* | **Khuyến nghị cân bằng nhất** khi triển khai production |
| **4. Lưu sẵn SVG tĩnh sinh phía server / khi lưu hoặc sửa** | Nhẹ-Trung bình (`~3–8 KB`/SVG) | Nhanh *(nhúng/URL)* | `0–1` | Cao *(xoá/vô hiệu khi revoked)* | **100% khả dụng** | **100% khả dụng** | Cao *(pipeline sinh/cập nhật + di trú bài cũ)* | Cao *(khóa `pipelineVersion` khi nâng cấp nét/màu)* | Chỉ nên cân nhắc khi quy mô người dùng & số thẻ lưu rất lớn |

---

## 5. Kiểm Toán Build Production, `dist/`, Vitest & E2E Đa Trình Duyệt

1. **Build Production & `dist/` Audit (Nhánh ứng viên cô lập):**
   - `tsc -p tsconfig.app.json --noEmit` -> Exit **`0`** · `tsc -b` -> Exit **`0`** · `vite build` (`153` modules, `4,84 s`) -> Exit **`0`**.
   - Kiểm toán `dist/`: **`DIST_SVG_COUNT = 11`**, **`LEAK_COUNT = 0`** (`3d-capture/4`, `FatLineIllustrationProfile`, fixture eval, `svg-renderer/1`, `svg-illustration/1`), chunk `LibraryView-DuV3O9Jk.js` (`137,08 kB`) có bao đóng tĩnh `["LeftSidebar-BiC1tnxb.js", "LibraryView-DuV3O9Jk.js", "ProblemInput-CRGBqdMY.js", "WorkspaceTabBar-Bmt8yFvl.js", "index-BQLEPVae.js", "scene3d-auxiliary-Cut32B7N.js"]`, **`threeInLibraryClosure = []` (`0` kéo `three`)**.
2. **Full Frontend Vitest (Nhánh ứng viên cô lập sau build):**
   - **`215/215` file test PASS**, **`2.442/2.442` test cases PASS**, **`0` skipped**, **`140,11 s`** — bao gồm `code-index-sync.test.ts` (`3/3`), `bundle-isolation.test.ts` (`2/2`), `illustration-mode.test.tsx` (`16/16`), `library-saved-illustration.test.tsx` (`3/3`), và `library-view-illustration-integration.test.tsx` (`1/1` client Chromium DOM). *(Lưu ý: `sparse-checkout` ở worktree ứng viên đã được mở đúng 5 thư mục `docs/` fixture để bộ test repo đọc đủ JSON chuẩn).*
3. **E2E Đa Trình Duyệt trên Production Preview `http://localhost:3000` (Mocked `/api/**`, `0` AI/Resend):**

| Trình duyệt | Viewport (`Desktop 1440×900` / `iPad 768×1024` / `Mobile 390×844`) | Flows kiểm tra (`Login`, `Forgot Password`, `Home/History`, `Bài mẫu 11 SVG`, `Đã lưu + Fallback + Unsave`, `Workspace`, `/s/:shareId`) | Tràn ngang | WebGL tại Library | Lỗi trang / Console / Cảnh báo runtime |
|---|---|---|---:|---:|---|
| **Chromium `151.0.7922.34`** | `3/3` PASS | Đủ 7 flows | `0 px` | `0` | `0` pageErrors · `0` consoleErrors |
| **Firefox `153.0`** | `3/3` PASS | Đủ 7 flows | `0 px` | `0` | `0` pageErrors · `0` consoleErrors |
| **WebKit `26.5`** | `3/3` PASS | Đủ 7 flows | `0 px` | `0` | `0` pageErrors · `0` consoleErrors · Ghi nhận trung thực `1` cảnh báo engine vô hại trên **Mobile trang Chủ (`/`)**: `"ResizeObserver loop completed with undelivered notifications."` (`0` cảnh báo ở `/library`, `/library?tab=saved` và mọi route khác) |

4. **Kiểm tra Governance & Integrity trên `WT-MAIN` sau khi dọn worktree tạm:**
   - `git worktree remove` sạch worktree ứng viên tạm (gỡ junction trước an toàn, `node_modules` gốc nguyên vẹn, `D:` trống **`14,96 GB`**).
   - `WT-MAIN` `tsc -p tsconfig.app.json --noEmit` (`0`) · `tsc -b` (`0`) · Vitest nhắm mục tiêu `3/3` file / `22/22` test PASS · `12/12` SHA-256 (`11` `.svg` Bài mẫu + `templates.tsx`) **`0` sai lệch** · `lock_cache_identity.py --verify` (`CACHE_VERSION 166`) PASS · `audit_docs_information_architecture.py` PASS.

---

## 6. Trả Lời Đầy Đủ 13 Câu Hỏi Owner Acceptance Gate (§21)

1. **Những khiếm khuyết Phase 1 nào đã được xác định và khắc phục ở mức quy tắc tổng quát?**
   Đã khắc phục dứt điểm 2 lỗi nhồi nhãn `z`/`S` ở `inscribed:base_circles_square_pyramid` (`minGap = 8,49 px`, `crowd = 0`, `ax = 0`) và `inscribed:insphere_square_pyramid` (`minGap = 10,72 px`, `crowd = 0`, `ax = 0`), sửa hiển thị nhãn mặt phẳng `mat_SBC -> (SBC)` có kiểm chứng 3 đỉnh không thẳng hàng, subscript `H_A` bằng `<tspan>`, ẩn mã kỹ thuật `_perp`, và tăng nhấn mạnh mặt phẳng mục tiêu `target` + đoạn vuông góc nhân chứng. Tất cả bằng quy tắc chung, không hardcode sample ID.
2. **Định nghĩa 4 mức đánh giá ra sao và kết quả từng mức ở `svg-illustration/2` là gì?**
   Phân tách rõ Render Success, Mathematical Fidelity, Visual Quality và Manual-Grade Parity (§1.2). Trên `63` ca thuộc 5 tập dữ liệu (`20 + 10 + 12 + 11 + 10`), đạt **`63/63` Render Success, `63/63` Mathematical Fidelity và `63/63` Visual Quality**. Manual-Grade Parity đạt mức đồng nhất bảng màu & quy ước toán học nhưng không tuyên bố trùng khớp 1:1 với bản vẽ thủ công.
3. **Kết quả trên tập Unseen Final (10 ca, khóa ONE-SHOT, chưa từng dùng chỉnh rules) ra sao?**
   Chạy đúng 1 lần sau khi đóng băng `svg-illustration/2`: **`10/10` đạt cả Render Success, Mathematical Fidelity và Visual Quality** (`0` chồng chéo, `0` nghẽn nhãn, `0` đè trục/điểm/Bookmark, median `4,5 ms`, max `25,6 ms`, `0` WebGL).
4. **Tính chính xác toán học có được kiểm chứng không?**
   **Có.** Chẩn đoán tách riêng `mathematicalFidelity` (`validProjection`, `finiteCoordinates`, `zeroFabricatedSections`, `sourcePreserved`); `formatGroundedPlaneLabel` xác minh trực tiếp hình học 3 đỉnh thuộc mặt phẳng trước khi định dạng `(SBC)`; không sửa `Scene3D` nguồn; kiểm thử tự động bao phủ cả 10 kịch bản che khuất (khối lõm L-prism, đa khối, nội/ngoại tiếp cầu, cầu cắt mặt phẳng, nón/trụ, elip/vòng tròn, Oxyz, thiết diện, góc nhị diện).
5. **Hệ mới có tách biệt hoàn toàn khỏi Nhóm B `3d-capture/4` và `FatLineIllustrationProfile` không?**
   **Có.** Đã tách `illustration-identity.ts` khỏi `thumbnail-cache.ts`; test tĩnh trên toàn bộ 10 file `illustration/*.ts(x)` chứng minh `0` tham chiếu `three`, `3d-capture/4`, `FatLineIllustrationProfile`, `use-simulation-thumbnail`, `scene3d-view`, `scene3d-edge-visibility`, `scene3d-semantic-policy`.
6. **11 hình Bài mẫu tĩnh và `templates.tsx` có bị sửa đổi không?**
   **Không.** Kiểm tra SHA-256 trước và sau chiến dịch xác nhận `12/12` file (`11` `.svg` trong `public/assets/library/samples/` và `templates.tsx`) khớp 100% (`0` thay đổi).
7. **Tích hợp trên `LibraryView` tab `Đã lưu` hoạt động thực tế thế nào?**
   Trong ứng viên cô lập từ `origin/main` `2e67558d1`, `LibraryView` theo dõi reactive `store.history` + tab Workspace + Shared viewer, tự động nâng cấp thẻ top-30 sau khi `/api/history` tải xong mà không gọi API mở từng thẻ, cô lập cache giữa tài khoản User A/User B (`savedId` trùng nhau không rò SVG), hỗ trợ `revisionKey`, và giữ nguyên `11` ảnh tĩnh ở `Bài mẫu`.
8. **Vì sao `shared_link`, bài ẩn DP-2 và bài ngoài top-30 DP-3 vẫn rơi về icon fallback?**
   Vì hợp đồng `GET /api/library/saved` ở backend chỉ trả metadata tóm tắt (không chứa `Scene3D`), và giữ nguyên nguyên tắc không sửa backend, không gọi API mở từng thẻ ngầm, và không hồi sinh bản ghi Lịch sử đã ẩn DP-2.
9. **Hiệu năng thật ở quy mô 12 / 30 / 48 thẻ `Đã lưu` trên Library ra sao?**
   Cold p95 `5,8 / 4,6 / 5,0 ms`; warm p95 `0,2 / 0,1 / 0,2 ms`; max scroll frame gap `18,5 / 21,5 / 25,4 ms`; cache `182 KB – 401 KB` (cap 64 mục); DOM node delta sau 6 lần chuyển tab `= 0`; tràn ngang `0 px`; `0` WebGL context.
10. **Bundle production (`dist/`) có kéo `three` vào trang Thư viện không?**
    **Không.** Chunk `LibraryView-DuV3O9Jk.js` (`137,08 kB`) có bao đóng tĩnh `threeInLibraryClosure = []`; `DIST_SVG_COUNT = 11`; `LEAK_COUNT = 0`.
11. **Toàn bộ bộ test Frontend và kiểm thử đa trình duyệt có đạt không?**
    **Có.** Trên nhánh ứng viên cô lập đạt **`215/215` file / `2.442/2.442` test PASS (`0` skipped)** và **`9/9` ô ma trận E2E Chromium/Firefox/WebKit × Desktop/iPad/Mobile PASS** (WebKit Mobile ghi nhận 1 cảnh báo `ResizeObserver loop completed` vô hại tại trang chủ `/`, `0` lỗi/cảnh báo tại Library).
12. **Những file sản phẩm nào trong `WT-MAIN` đã tạo hoặc thay đổi, và trạng thái git hiện tại ra sao?**
    Chỉ tạo mới hệ module và test dưới [`frontend/src/simulations/domains/geometry/illustration/`](file:///d:/Documents/projects/algo-sim/frontend/src/simulations/domains/geometry/illustration/) cùng cập nhật tài liệu tại `docs/` (`CODE_INDEX.md`, `EVIDENCE_INDEX.md`, `runs/adaptive-illustration-display/`). Mọi thay đổi Nhóm B (`3d-capture/4`), `LibraryView.tsx`, `store.ts` đang nằm sẵn ở `WT-MAIN` và backend/research worktree đều được giữ nguyên hoàn toàn; chưa thực hiện bất kỳ `git commit`, `merge`, `push` hay deploy nào.
13. **Đề xuất hướng quyết định cho Owner là gì?**
    Chấp nhận phần lõi trình bày **`svg-illustration/2`** (`Quality Gate = PASSED`), và áp dụng phán quyết **`ILLUSTRATION_MODE_DATA_AVAILABILITY_LIMITED`**:
    - Nếu Owner chấp nhận tạm dùng `GeometryFamilyIcon` cho `shared_link` / DP-2 / DP-3 >30, có thể phê duyệt tích hợp phần frontend gọn từ nhánh ứng viên cô lập (`2e67558d1` + patch);
    - Nếu muốn `100%` thẻ khả dụng trên `Đã lưu` đều hiển thị `Illustration Mode`, đề xuất triển khai **Phương án 3 (Batch Hydration Endpoint giới hạn theo trang)** hoặc **Phương án 2 (Compact Illustration Summary)** ở phase backend tiếp theo trước khi rollout diện rộng.

---

## 7. Phase 3 (`illustration-data-coverage-and-release`) — Đóng Phủ Dữ Liệu Thư Viện, Khung Kiểm Chứng Backend Thật & Ứng Viên Phát Hành

### 7.1 Lựa chọn hợp đồng dữ liệu Backend (**Option B — Bounded Batch Hydration**) & Phân tích kích thước trên 52 ca `Scene3D`
- Đo thực tế trên 52 ca `Scene3D` cho thấy:
  - Full `Scene3D` trung bình **`26.491 B`** (`496,3 KB` raw / `47,9 KB` gzip ở `N=12`; `853,5 KB` / `75,4 KB` gzip ở `N=30`; `1.261,3 KB` / `112,7 KB` gzip ở `N=48`; `2.606,6 KB` / `232,5 KB` gzip ở `N=100`).
  - Stripped compact `Scene3D` ở `N=100` vẫn tới `2.090,6 KB` raw (`156,9 KB` gzip), và bản ultra-compact final-step vẫn tới `1.027,6 KB` raw (`84,8 KB` gzip) **đồng thời cắt `events[].explanation` làm hỏng `isExplicitOxyzScenePure` ở các cảnh kế thừa**.
- **Quyết định triển khai (Option B, 0 thay đổi schema DB):**
  1. `GET /api/library/saved` ([`service.py`](file:///d:/Documents/projects/algo-sim/backend/app/library/service.py)) bổ sung nhẹ hai trường **`illustrationRevision`** (`"hist:<sha16>"` | `"share:<sha16>"` | `null`) và **`sourceUpdatedAt`** (không nhúng `Scene3D` gây phình danh sách; `N=100` danh sách chỉ `46,7 KB`/lượt = `3,2 KB` gzip).
  2. `POST /api/library/saved/illustrations` ([`router.py`](file:///d:/Documents/projects/algo-sim/backend/app/library/router.py), `MAX_ILLUSTRATION_BATCH_IDS = 24`) cấp lô `Scene3D` có kiểm quyền chủ sở hữu (`401/403`), bảo toàn **DP-2** (đọc nguồn ẩn không hồi sinh `learning_history_entries`), **DP-3** (vượt quá 30 mục History), **DP-1** (`shared_link` giữ nguyên ảnh chụp bất biến và che sạch khi thu hồi `availability="revoked"`), rate-limit riêng `60 req / 60s`, header `Cache-Control: no-store`, **`<= 3` truy vấn SQL `IN` theo lô (`<= 7` tổng SELECT tính cả 3 SELECT xác thực `get_caller`, không N+1)**.
  3. Phía frontend: [`library-illustration-client.ts`](file:///d:/Documents/projects/algo-sim/frontend/src/simulations/domains/geometry/illustration/library-illustration-client.ts) chia lô `<= 24` ID (tối đa `2` luồng đồng thời), quản lý `AbortController` khi chuyển/đăng xuất/đổi tài khoản, LRU `128` mục, `ERROR_RETRY_COOLDOWN_MS = 15_000` (chống bão retry `503`), tách vòng đời qua [`illustration-lifecycle-hooks.ts`](file:///d:/Documents/projects/algo-sim/frontend/src/simulations/domains/geometry/illustration/illustration-lifecycle-hooks.ts) để [`library.ts`](file:///d:/Documents/projects/algo-sim/frontend/src/state/library.ts) **không kéo `svg-illustration/2` và `scene3d-model.ts` vào bundle khởi đầu Landing**.
  4. [`saved-illustration-resolver.ts`](file:///d:/Documents/projects/algo-sim/frontend/src/simulations/domains/geometry/illustration/saved-illustration-resolver.ts) ưu tiên nguồn batch `available_library_batch`, kiểm độ mới `sourceUpdatedAt` chống ghi đè bởi History local cũ, và chặn fallback khi `batchEntry.status === "unavailable"`. [`LibraryView.tsx`](file:///d:/Documents/projects/algo-sim/frontend/src/components/LibraryView.tsx) phân bổ nhịp `requestAnimationFrame` tiến triển (`svgRenderBudget`: `4` thẻ SVG lạnh / khung hình).

### 7.2 Sửa lỗi góc nhìn Hình trụ trục xiên (`tru-truc-xien`)
- **Nguyên nhân gốc:** Hình trụ xiên với trục `(1, 2, 2)` (nghiêng `48,2°` so với trục `Z`) từng chọn ứng viên `az=63°, el=-29°`, làm trục chiếu lên `u = 0,0057` (`0,3°` nghiêng màn hình — trông như dựng đứng) và nhìn từ dưới lên.
- **Sửa tổng quát tại [`illustration-viewpoint.ts`](file:///d:/Documents/projects/algo-sim/frontend/src/simulations/domains/geometry/illustration/illustration-viewpoint.ts):** truyền `basis` vào `evaluateCurvedForDirection` để phạt mọi góc nhìn hướng xuống (`dir[2] < 0,08`) hoặc làm sụp đổ độ nghiêng trục trên màn hình (`screenHorizFrac < 0,55 * worldHorizFrac` khi `worldHorizFrac >= 0,28`), hoàn toàn không phụ thuộc ID đề và không ảnh hưởng nón/trụ đứng.
- **Kết quả kiểm chứng:** Unit test [`illustration-mode.test.tsx`](file:///d:/Documents/projects/algo-sim/frontend/src/simulations/domains/geometry/illustration/illustration-mode.test.tsx) xác nhận góc nghiêng `>= 20°` (`horizFrac >= 0,35`) và trên DOM thật trình duyệt User B ([`library_v3_account_switch_oblique_cyl.png`](screenshots/library_v3_account_switch_oblique_cyl.png)) đo được đoạn nét nghiêng **`51,4°`**.

### 7.3 Kết Quả Hiệu Năng, Payload, Bundle Isolation & Pacing (`dist/` + FastAPI/SQLite thật)
1. **Cách ly Bundle Production (`dist/` trên Candidate từ `origin/main` `2e67558d1`):**
   - `tsc -p tsconfig.app.json --noEmit` (`0`), `tsc -b` (`0`), `vite build` (`155` modules, `8,55 s`) -> Entry Landing `index--bMXV8un.js` = **`556.182 B`** (`160,28 KB` gzip) **< `563.200 B`** (`bundle-isolation.test.ts` PASS).
   - Toàn bộ `svg-illustration/2` và `/api/library/saved/illustrations` nằm gọn trong lazy chunk **`LibraryView-Dqh8ue3h.js`** (`145,34 KB` / `44,19 KB` gzip), **`has3dCapture = []`**, **`threeChunks = ["vendor-three-DHULwKLh.js"]`**.
2. **Microbenchmark 63 ca trong Chromium (`11` Public + `52` Corpus) — tách rõ Trial 0 JIT vs Steady-State Cold vs Warm:**
| Nhóm phép đo | Tập ca | Số mẫu | `min` (ms) | `p50` (ms) | `p95` (ms) | `max` (ms) | `mean` (ms) | Ngưỡng Gate |
|---|---|---:|---:|---:|---:|---:|---:|---|
| **Trial 0 — JIT Cold Init** | All 63 *(Public 11 / Corpus 52)* | 63 *(11 / 52)* | `0,9` | `4,4` *(`8,7` / `3,8`)* | `10,5` *(`53,1` / `9,3`)* | `53,1` *(`53,1` / `9,6`)* | `6,07` *(`13,40` / `4,52`)* | Báo cáo riêng (JIT) |
| **Trials 1–5 — Steady-State Cold** | All 63 *(Public 11 / Corpus 52)* | 315 *(55 / 260)* | `0,4` | `2,8` *(`3,8` / `2,5`)* | **`6,3`** *(`8,0` / `5,9`)* | `11,8` *(`11,8` / `10,0`)* | `3,14` | **PASS (`<= 25 ms`)** |
| **Trials 1–5 — Warm Cache Hits** | All 63 *(Public 11 / Corpus 52)* | 315 *(55 / 260)* | `0,0` | `0,0` *(`0,1` / `0,0`)* | **`0,1`** *(`0,2` / `0,1`)* | `0,2` | `0,05` | **PASS (`<= 1 ms`)** |

3. **Đo quy mô thật trên `FastAPI + SQLite + Candidate dist/` (`N = 12, 30, 48, 100` thẻ, `0` WebGL):**
| Quy mô `N` | `wallMs` (tổng tải + render) | `/api/library/saved` (`req` · raw / gzip) | `/illustrations` (`req` · raw / gzip) | `hydrationFrameGapMs` (`p50 / p95 / max`) | `steadyScrollAndSwitchFrameGapMs` (`p50 / p95 / max`) | `readySvgs / WebGL` | `Heap` (MB) |
|---:|---:|---|---|---|---|---|---:|
| **12 thẻ** | `221 ms` | `4 req` · `22.728 B / 3.800 B` | `1 req` · `121.372 B / 13.078 B` | `16,8 / 66,6 / 66,6 ms` | **`16,7 / 16,7 / 16,7 ms`** | `12/12 · 0` | `12,16` |
| **30 thẻ** | `371 ms` | `4 req` · `56.028 B / 6.412 B` | `1 req` · `226.412 B / 23.409 B` | `16,7 / 83,3 / 83,3 ms` | **`16,7 / 16,7 / 16,7 ms`** | `30/30 · 0` | `15,90` |
| **48 thẻ** | `493 ms` | `4 req` · `89.276 B / 8.008 B` | `1 req` · `629.345 B / 62.512 B` | `16,7 / 50,0 / 83,4 ms` | **`16,6 / 16,8 / 16,8 ms`** | `48/48 · 0` | `22,81` |
| **100 thẻ** | `1.004 ms` | `4 req` · `186.896 B / 12.672 B` | `3 req` · `2.219.911 B / 203.472 B` | `16,7 / 50,0 / 83,4 ms` | **`16,7 / 16,8 / 49,9 ms`** | `100/100 · 0` | `43,86` |

- *Ghi chú trung thực frame gap:* trước khi thêm `svgRenderBudget` (`4` thẻ/frame), đồng bộ DOM/SVG một lượt tạo khung kéo dài tới `116,6–183,3 ms`. Sau pacing rAF, **`steadyScrollAndSwitchFrameGapMs` giữ `p95 <= 16,8 ms` và `max <= 49,9 ms` (`<= 50 ms` PASS)** trên toàn bộ `N = 12..100`, trong khi `hydrationFrameGapMs` đạt `p95 = 50,0 ms` ở `N = 48/100` và còn 1 khung khởi động tab/JIT đầu `66,6–83,4 ms`. Tại `N=100`, đăng xuất dọn sạch thẻ và cache (`guestVisible = true, cardsLeft = 0`).

### 7.4 Ma Trận Kiểm Chứng 14 Kịch Bản Thật (`FastAPI + SQLite + dist/`) & Đa Trình Duyệt `9/9`
| # | Kịch bản kiểm chứng | Trạng thái | Bằng chứng xác nhận trên DB & DOM thật |
|---|---|---|---|
| 1 | Bài mẫu công khai (`11` `.svg` tĩnh) | **PASS** | `11/11` `<img>` `naturalWidth > 0`, `canvas = 0`, SHA-256 `12/12` nguyên vẹn |
| 2 | Bài vừa lưu từ workspace | **PASS** | `svg-illustration`, `data-illustration-status="ready"` |
| 3 | Bài trong top-30 Lịch sử | **PASS** | `svg-illustration` đồng bộ nhanh ngay trên client |
| 4 | **DP-2** (đã xóa khỏi Lịch sử, còn ở Library) | **PASS** | `svg-illustration` qua `/illustrations`, **không hồi sinh** vào `/api/history` |
| 5 | **DP-3** (cũ ngoài top-30 Lịch sử) | **PASS** | vắng mặt ở `/api/history`, `svg-illustration` qua `/illustrations` |
| 6 | **DP-1** `shared_link` ảnh chụp bất biến | **PASS** | Chủ sở hữu sửa history gốc sang mặt cầu, thẻ lưu vẫn giữ nguyên lăng trụ |
| 7 | Tải lại trang (`page.reload()`) | **PASS** | Khớp từng byte `<svg>` cho DP-2, DP-3, `shared_link` |
| 8 | Đăng xuất + đăng nhập lại (Cold Login) | **PASS** | Xóa sạch sang `#library-saved-guest`; đăng nhập lại khôi phục nguyên SVG |
| 9 | Trình duyệt ẩn danh mới / đổi thiết bị | **PASS** | `freshContext` không cookie/storage tái tạo nguyên SVG ([`library_v3_fresh_context_cold_login.png`](screenshots/library_v3_fresh_context_cold_login.png)) |
| 10 | Đổi tài khoản User A → User B + `tru-truc-xien` | **PASS** | `0` rò rỉ dữ liệu User A; hình trụ xiên User B nghiêng **`51,4°`** ([`library_v3_account_switch_oblique_cyl.png`](screenshots/library_v3_account_switch_oblique_cyl.png)) |
| 11 | Cập nhật revision mô phỏng cá nhân | **PASS** | `illustrationRevision` đổi → SVG card cập nhật khớp cảnh mới |
| 12 | Thu hồi liên kết chia sẻ | **PASS** | Thẻ chuyển `.is-unavailable` (`fallback`, xóa khỏi cache) |
| 13 | Cảnh lỗi / thiếu `Scene3D` (`illustrationRevision: null`) | **PASS** | Bỏ qua hoàn toàn không gọi batch, hiển thị `fallback` an toàn |
| 14 | Dịch vụ batch trả `HTTP 503` | **PASS** | Degrade `fallback`, cooldown chặn retry storm (`batchAttempts = 1`) |

- **Đa trình duyệt thật (`Chromium` + `Firefox` + `WebKit` × `1440×900`, `820×1180`, `390×844`):** **`9/9` PASS**, `0` pageerrors, `0` `<canvas>`, `0` WebGL, `0 px` tràn ngang. Ảnh minh chứng: [`library_v3_desktop_full_coverage.png`](screenshots/library_v3_desktop_full_coverage.png), [`library_v3_grid_closeup_dp2_dp3_shared.png`](screenshots/library_v3_grid_closeup_dp2_dp3_shared.png), [`library_v3_ipad.png`](screenshots/library_v3_ipad.png), [`library_v3_mobile.png`](screenshots/library_v3_mobile.png), [`library_v3_fresh_context_cold_login.png`](screenshots/library_v3_fresh_context_cold_login.png), [`library_v3_account_switch_oblique_cyl.png`](screenshots/library_v3_account_switch_oblique_cyl.png).

### 7.5 PostgreSQL 16 Verification & Phân Lớp Di Sản `3d-capture/4` (§10 & §12)
- **`POSTGRESQL_16_VERIFICATION_NOT_RUN`:** Máy đánh giá hiện tại không kết nối được Docker Desktop (`dockerDesktopLinuxEngine`), chưa cài `psql` và không có service PostgreSQL Windows nào đang chạy; toàn bộ kiểm thử E2E backend thật đã xác minh trên `uvicorn` + SQLite cô lập, đồng thời code backend chỉ dùng SQLAlchemy ORM thuần (`WHERE IN` chuẩn tương thích PostgreSQL & SQLite).
- **Di sản `3d-capture/4` (trên `origin/main` = `0` caller; bảo toàn nguyên trạng thay đổi chưa commit trên `WT-MAIN` để chờ Owner quyết định dọn riêng):**
  - `PRODUCTION_REQUIRED`: `frontend/src/simulations/domains/geometry/thumbnail/sample-thumbnail-assets.ts`
  - `VALIDATION_REQUIRED`: `sample-thumbnail-assets.test.ts`, `frontend/tests/fixtures/personal-thumbnail-{eval-corpus,fresh-holdout}.json`
  - `SUPERSEDED_IMPLEMENTATION`: `simulation-thumbnail-capture.ts`, `thumbnail-cache.ts`, `use-simulation-thumbnail.ts`, `simulation-thumbnail-capture.test.tsx` (không gộp vào patch phát hành)
  - `DEFERRED_WORK`: các file Nhóm B & UI khác đang dirty sẵn trên `WT-MAIN` (không chỉnh sửa, không hoàn tác, không gộp vào patch phát hành).

### 7.6 Bộ Kiểm Thử Toàn Diện & Cổng Phê Duyệt Cuối (§13 Allowlist)
- **Release Candidate cô lập từ `origin/main` (`2e67558d1`, đã dọn sạch worktree tạm & xuất patch tham chiếu `release_candidate_origin_main.patch` = `340.851 B`):**
  - Backend Candidate Pytest: **`103/103` PASS** (`test_personal_library.py`, `test_library_illustrations.py`, `test_simulation_sharing.py`, `test_auth_api.py`, `test_auth_account_recovery.py`).
  - Frontend Candidate Full Vitest (trước pacing): **`215/215` file / `2.447/2.447` tests PASS (`0` skipped)**. Sau pacing rAF: **`4/4` file (`20/20` tests PASS)** gồm `bundle-isolation.test.ts` & `library-view-illustration-integration.test.tsx`.
  - Allowlist tích hợp lên `origin/main`: `backend/app/library/{router.py,service.py}`, `backend/tests/test_library_illustrations.py`, `frontend/src/simulations/domains/geometry/illustration/*` (13 file), `frontend/src/state/{auth-navigation-context.ts,library.ts,store.ts}`, `frontend/src/components/{LibraryView.tsx,__tests__/library-view-illustration-integration.test.tsx}`, `docs/CODE_INDEX.md`.
- **Trạng thái dừng:** Toàn bộ cổng kỹ thuật trên ứng viên cô lập và `WT-MAIN` đã hoàn tất — **CHỜ PHÊ DUYỆT OWNER** trước khi thực hiện `git commit`, `merge`, `push` hoặc triển khai production.

---

## 8. Phase 4 (`semantic-illustration-refinement-and-final-release`) — Tinh Chỉnh Ngữ Nghĩa `svg-illustration/2@2.1`, Đóng Cổng Hiệu Năng `<= 50 ms` & Cổng Chấp Thuận Phát Hành Cuối

### 8.1 Chẩn đoán nguyên nhân gốc & Bộ quy tắc tổng quát mới (`svg-illustration/2@2.1`, 0 hardcode)
Sau đánh giá ảnh nghiệm thu Phase 3 của Owner, các khiếm khuyết thị giác được truy nguyên về 7 nhóm nguyên nhân gốc thuần hình học/hệ thống và xử lý hoàn toàn bằng quy tắc tổng quát (không hardcode `sample ID` hay tọa độ đề bài):

1. **Hình học đáy/miệng nón & trụ bị phồng hộp bao trục ([`illustration-renderer.ts`](file:///d:/Documents/projects/algo-sim/frontend/src/simulations/domains/geometry/illustration/illustration-renderer.ts)):** Thay vì lấy hộp bao trục AABB phồng rộng, hệ mới dựng vòng đáy và vòng miệng 3D chính xác **16 điểm** cho nón/trụ/lăng trụ tròn cắt, đưa độ phủ ngang `pub[9]` (`hinh-non-cat-song-song-day`) từ `0,436` lên **`0,640`**.
2. **Trục nón/trụ hướng lên & giữ nghiêng trục xiên ([`illustration-viewpoint.ts`](file:///d:/Documents/projects/algo-sim/frontend/src/simulations/domains/geometry/illustration/illustration-viewpoint.ts)):** Ép `dir[2] >= 0,12` cho khối nón/trụ để tránh lật úp góc nhìn đáy, đồng thời giữ rào bảo vệ hình trụ trục xiên (`obliqueCylTiltDeg = 48,8°` trên DOM thật User B).
3. **Đọc đúng mục tiêu ngữ nghĩa từ `Scene3D` (`extractSemanticTargets`, `canonicalSegKey3`):** Sửa lỗi đọc đa giác `polygon3.polygon ?? polygon3.vertices` và điểm gốc đường phụ trợ `w.from_point ?? byId.get(w.from)?.xyz`, giúp `pub[2]` (`khoang-cach-diem-mat-phang-nghieng`) chọn góc nhìn mở rõ chân vuông góc `(az=298°, el=32°, minTgtPx=34,07)` và `pub[4]` (`DP-2 hai đường chéo nhau`) đạt `minTgtPx = 36,04 px`.
4. **Lọc cung góc mục tiêu & nhân chứng vuông góc sạch chữ số thừa (`targetAngleIds`):** Chỉ giữ cung góc thuộc `targetAngleIds` (loại bỏ tia song song / cung nêm xanh lạc ở `pub[2]`, giữ nguyên cung nhị diện mục tiêu ở `pub[3]` với `minTgtPx = 89,48 px` và các bài `dihedral`/`line_plane`/`skew`); với đoạn nhân chứng không phải góc mục tiêu (`annotationsAt(..., { showAll: true })`), chỉ hiển thị ký hiệu góc vuông sạch, bỏ chữ số đo đạc thừa.
5. **Khử trùng lặp đa giác chắn trục Oxyz (`coordInterceptPolygons`):** Tách trùng tập đỉnh mặt phẳng mục tiêu trùng với đa giác chắn 3 trục trong Oxyz thuần (`pub[7]:oxyz-giao-diem-duong-mat`), loại bỏ hoàn toàn ô tím chồng chéo và nâng `fillY` từ `0,728` lên **`0,761`**.
6. **Phân cấp thị giác 4 tầng & tối ưu che khuất 3D:** Áp dụng thứ tự lớp `PRIMARY_TARGET > SOLID_VISIBLE > SOLID_HIDDEN > AUXILIARY_WITNESS` và hoist phép phân loại che khuất 3D ra ngoài pass-2 `buildScaledScene` (giảm chi phí render lại khi backoff khung).
7. **Đặt nhãn tránh cung góc & chẩn đoán `semanticReadability` ([`illustration-labels.ts`](file:///d:/Documents/projects/algo-sim/frontend/src/simulations/domains/geometry/illustration/illustration-labels.ts), [`illustration-types.ts`](file:///d:/Documents/projects/algo-sim/frontend/src/simulations/domains/geometry/illustration/illustration-types.ts)):** Đưa tập điểm cung góc `angleArcPoints` vào vật cản đặt nhãn (phạt `+70`) cùng vòng thoát ngoài cho nhãn mặt phẳng `(P)` / `(SBC)`, kết hợp chỉ số chẩn đoán mới `semanticReadability` (đạt **`63/63`** với **`0`** nhãn chen lấn trên cả 63 ca).

### 8.2 Đối chiếu định lượng Before / After trên 63 ca & 6 Nhóm Hình Ảnh Cốt Lõi
- **Tổng hợp 63 ca (`11` Bài mẫu + `52` Corpus đánh giá):** `Render OK = 63/63`, `Mathematical Fidelity = 63/63`, `Visual Quality = 63/63`, `Semantic Readability = 63/63`, `crowdedLabelCount = 0` trên `63/63` ca; độ phủ khung trung bình tăng từ `fillX = 0,4414 / fillY = 0,8032` lên **`fillX = 0,4744 / fillY = 0,8303`**.

| Mã ca tiêu biểu | Nhóm cải thiện | `fillX` (Trước → Sau) | `fillY` (Trước → Sau) | Góc nhìn `(az, el)` (Trước → Sau) | `Crowd` (Trước → Sau) | `AuxClutter` / `MinTgtPx` (Sau) | `Sem` |
|---|---|---:|---:|---|---:|---|---:|
| `pub[9]:hinh-non-cat-song-song-day` | Top-30 Hình nón | `0,436 → 0,640` | `0,809 → 0,836` | `(228°, 18°) → (228°, 20°)` | `0 → 0` | `0,714` / `—` | **PASS** |
| `pub[2]:khoang-cach-diem-mat-phang-nghieng` | K/cách A → `(SBC)` | `0,393 → 0,397` | `0,809 → 0,836` | `(168°, 18°) → (298°, 32°)` | `0 → 0` | `0,500` / `34,07 px` | **PASS** |
| `pub[4]:khoang-cach-hai-duong-cheo-nhau` | DP-2 Chéo nhau | `0,610 → 0,623` | `0,809 → 0,836` | `(298°, 32°) → (288°, 26°)` | `0 → 0` | `0,250` / `36,04 px` | **PASS** |
| `pub[7]:oxyz-giao-diem-duong-mat` | Oxyz thuần | `0,421 → 0,330` | `0,728 → 0,761` | `(78°, 18°) → (118°, 32°)` | `0 → 0` | `0,250` / `25,41 px` | **PASS** |
| `pub[3]:goc-nhi-dien-hai-mat-phang` | Góc nhị diện | `0,422 → 0,436` | `0,809 → 0,836` | `(298°, 32°) → (298°, 32°)` | `0 → 0` | `0,000` / `89,48 px` | **PASS** |
| `pub[1]:lap-phuong-thiet-dien-bat-ky` | Thiết diện lập phương | `0,427 → 0,442` | `0,809 → 0,836` | `(118°, 32°) → (118°, 32°)` | `0 → 0` | `0,000` / `40,28 px` | **PASS** |
| `pub[8]:mat-phang-tiep-xuc-mat-cau` | Cầu tiếp xúc mp | `0,368 → 0,419` | `0,721 → 0,814` | `(348°, 18°) → (302°, 16°)` | `0 → 0` | `0,500` / `32,06 px` | **PASS** |
| `ev:family10_cone_frustum_cut` | Hình nón cụt (corpus) | `0,436 → 0,632` | `0,809 → 0,836` | `(18°, 18°) → (78°, 20°)` | `0 → 0` | `0,667` / `—` | **PASS** |
| `leg:non-duong-sinh` | Đường sinh hình nón | `0,436 → 0,632` | `0,809 → 0,836` | `(78°, 18°) → (78°, 20°)` | `0 → 0` | `0,000` / `95,30 px` | **PASS** |
| `leg:tru-truc-xien` | Trụ trục xiên | `0,529 → 0,504` | `0,809 → 0,836` | `(348°, 18°) → (-44°, 46°)` | `0 → 0` | `0,000` / `—` | **PASS** |
| `u:mp_dist` | Holdout k/cách mp | `0,502 → 0,479` | `0,809 → 0,836` | `(318°, 26°) → (298°, 32°)` | `0 → 0` | `0,000` / `34,07 px` | **PASS** |
| `u:mp_skew` | Holdout chéo nhau | `0,393 → 0,407` | `0,809 → 0,836` | `(138°, 26°) → (138°, 26°)` | `0 → 0` | `0,000` / `27,52 px` | **PASS** |

- Ảnh đối chiếu trực tiếp 14 cặp Trước/Sau ở đúng tỷ lệ card Thư viện trên `http://localhost:3000`: [`library_v4_before_after_comparison.png`](screenshots/library_v4_before_after_comparison.png).

### 8.3 Cứng hóa Race Condition, Khớp Revision Tuyệt Đối & Vá lỗi Thật `library.ts` (§15.1–§15.6)
1. **Khớp revision tuyệt đối ([`saved-illustration-resolver.ts`](file:///d:/Documents/projects/algo-sim/frontend/src/simulations/domains/geometry/illustration/saved-illustration-resolver.ts)):** Loại bỏ hoàn toàn ngưỡng dung sai `1500 ms`; thay bằng `hasExactRevisionMatch` yêu cầu khớp chính xác `illustrationRevision` / `sourceUpdatedAt` giữa batch API, History, Tab và Shared Viewer (thiếu revision = không bao giờ khớp nhầm).
2. **Hàng đợi & Token đơn điệu ([`library-illustration-client.ts`](file:///d:/Documents/projects/algo-sim/frontend/src/simulations/domains/geometry/illustration/library-illustration-client.ts)):** Hàng đợi toàn cục `pendingQueue` giữ tổng số yêu cầu đồng thời **`<= 2`** trên mọi caller; `latestTokenBySavedId` loại bỏ kết quả muộn (cả thành công lẫn `500`) của revision A đến sau revision B; xóa trạng thái `"loading"` chống deadlock khi xung đột phiên; `evictSavedId` dọn đồng bộ token/queue/cache SVG; hủy toàn bộ phiên đang chạy qua `AbortController` khi đăng xuất, đổi tài khoản hoặc unmount.
3. **Vá lỗi Race thật được phát hiện trong Scenario 15 ([`library.ts`](file:///d:/Documents/projects/algo-sim/frontend/src/state/library.ts)):** Khi chạy kiểm thử E2E thật `unsave_during_hydration`, phát hiện `GET /api/library/saved` lúc mount có thể về muộn ~`7 ms` sau `DELETE /api/library/saved/{id}` làm hồi sinh tạm card vừa bỏ lưu trên DOM cho đến khi F5, đồng thời return sớm trên `GET` cũ mà chưa đóng `res.body` gây treo luồng Chromium. Đã khắc phục dứt điểm bằng cặp bộ đếm đơn điệu `libraryFetchSeq` & `libraryMutationSeq`, gộp request trùng `activeSavedFetchInfo`, `AbortController`, gọi `cancelResponseBody(res)` và `evictRegisteredPrivateIllustration` ngay trước `DELETE`.
4. **Kiểm chứng:** Unit test [`library-saved-illustration.test.tsx`](file:///d:/Documents/projects/algo-sim/frontend/src/simulations/domains/geometry/illustration/library-saved-illustration.test.tsx) (`9/9` PASS) + E2E Scenario 15 (`row15_unsave_during_hydration`: `delayedBatchSettled = true`, `cardCountAfterDelay = 0`, `cardCountAfterReload = 0`).

### 8.4 Đóng Cổng Hiệu Năng `<= 50 ms` (§16) — CDP Bottleneck Analysis & Tất Cả 12 Cold Trials
- **Chẩn đoán CDP Trace tại `N = 100`:** Điểm nghẽn `66,6–83,4 ms` ở Phase 3 không nằm trong `renderIllustrationMode` (tối đa steady cold `8,9 ms`) mà đến từ 4 nguyên nhân cộng dồn: (1) `LibraryView` subscribe toàn map `entries` gây render lại cả 100 card hai lần khi chuyển `"loading"` và khi batch trả về (`~81 ms` tại `ready: 0`); (2) `objSummary` + `JSON.stringify` trong `computeIllustrationFingerprint` gây áp lực CPU + GC (`~116 ms`); (3) chèn SVG hàng loạt không `CSS containment` gây relayout Grid `14,65 ms`; (4) nhịp `7,0 ms / 3 jobs` cho phép 2 lượt render + commit dồn chung một frame.
- **4 tối ưu đã khóa:**
  1. Dấu vân tay streaming FNV-1a zero-allocation + `WeakMap` ([`illustration-identity.ts`](file:///d:/Documents/projects/algo-sim/frontend/src/simulations/domains/geometry/illustration/illustration-identity.ts)).
  2. Bộ điều phối [`illustration-scheduler.ts`](file:///d:/Documents/projects/algo-sim/frontend/src/simulations/domains/geometry/illustration/illustration-scheduler.ts) giới hạn **`FIRST_FRAME_JIT_COMPUTES = 1`**, **`MAX_COLD_COMPUTES_PER_FRAME = 2`**, **`FRAME_COMPUTE_BUDGET_MS = 4.0`**, dọn cùng `registerPrivateThumbnailCacheClearHandler`.
  3. [`IllustrationSurface.tsx`](file:///d:/Documents/projects/algo-sim/frontend/src/simulations/domains/geometry/illustration/IllustrationSurface.tsx) thêm `deferColdRender` + hit đồng bộ tức thì qua `peekIllustrationCached`.
  4. Candidate `LibraryView.tsx` tách `SavedCardThumbnailSlot = memo(...)` subscribe theo từng `item.id` với `style={{ contain: "layout paint style" }}` (đồng thời bỏ `historyStore.list()` trùng lặp).

1. **Microbenchmark 63 ca trong Chromium (`scratch/eval_v4`, `2026-12-06T06:59:12.640Z`):**

| Nhóm phép đo | Tập ca (`N` mẫu) | `min` (ms) | `p50` (ms) | `p95` (ms) | `max` (ms) | `mean` (ms) | Ngưỡng Gate |
|---|---|---:|---:|---:|---:|---:|---|
| **Trial 0 — JIT Cold Init** | All 63 *(Public 11 / Corpus 52)* (`63`) | `0,3` | `2,0` *(`4,1` / `1,7`)* | `5,9` *(`25,7` / `3,4`)* | `25,7` *(`25,7` / `5,2`)* | `2,7635` | Báo cáo riêng (JIT) |
| **Trials 1–5 — Steady Cold** | All 63 *(Public 11 / Corpus 52)* (`315`) | `0,2` | `1,4` *(`1,8` / `1,2`)* | **`3,2`** *(`5,8` / `2,6`)* | `8,9` *(`8,4` / `8,9`)* | `1,5397` | **PASS (`<= 25 ms`)** |
| **Trials 1–5 — Warm Hits** | All 63 *(Public 11 / Corpus 52)* (`315`) | `0,0` | `0,0` *(`0,0` / `0,0`)* | **`0,0`** *(`0,0` / `0,0`)* | `0,1` *(`0,1` / `0,1`)* | `0,0022` | **PASS (`<= 1 ms`)** |

2. **Kết quả toàn bộ 12 Cold Scale Trials trên `FastAPI + SQLite + Candidate dist/` (`N = 12, 30, 48, 100` × 3 trials/mức — KHÔNG loại bỏ outlier):**

| Quy mô `N` | Trial 1 / 2 / 3 `hydrationFrameGapMs` `max` (ms) | Worst `HydMax` (ms) | Trial 1 / 2 / 3 `steadyScrollAndSwitch` `max` (ms) | Worst `SteadyMax` (ms) | `longTasksGt50ms` (cả 3 trial) | `wallMs` `[T1, T2, T3]` | `/illustrations` (`req` · raw / gzip) | Đạt ngưỡng `<= 50 ms` |
|---:|---|---:|---|---:|---:|---|---|---|
| **12 thẻ** | `16,8` / `33,4` / `16,8` | **`33,4`** | `16,7` / `16,8` / `16,8` | **`16,8`** | **`0` / `0` / `0`** | `302` / `333` / `293 ms` | `1` · `511.728 B / 51.791 B` | **3/3 PASS** |
| **30 thẻ** | `16,8` / `16,8` / `16,8` | **`16,8`** | `16,8` / `16,7` / `16,7` | **`16,8`** | **`0` / `0` / `0`** | `488` / `469` / `471 ms` | `2` · `1.022.260 B / 97.082 B` | **3/3 PASS** |
| **48 thẻ** | `50,0` / `50,0` / `33,3` | **`50,0`** | `33,4` / `33,3` / `33,3` | **`33,4`** | **`0` / `0` / `0`** | `695` / `658` / `781 ms` | `2` · `1.536.125 B / 141.026 B` | **3/3 PASS** |
| **100 thẻ** | `33,4` / `33,4` / `50,0` *(p95: `33,3/33,3/16,8`)* | **`50,0`** | `33,3` / `33,3` / `33,3` | **`33,3`** | **`0` / `0` / `0`** | `1.205` / `1.281` / `1.200 ms` | `5` · `3.176.936 B / 293.641 B` | **3/3 PASS** |

- Đỉnh `heapBytes` tại `N=100` = `35.059.333 B` (`~33,44 MiB`), `readySvgs = N/N`, `canvases = 0`, `webgl = 0`, và đăng xuất tại `N=100` dọn sạch (`logoutCleaned: { guestVisible: true, cardsLeft: 0 }`).

### 8.5 Nghiệm thu trực quan trên `http://localhost:3000`, E2E `15/15` & Đa trình duyệt `9/9` (§17)
- **Ma trận E2E thật `15/15 PASS`:** Toàn bộ 14 kịch bản Phase 3 **+ Scenario 15 (`row15_unsave_during_hydration`: `delayedBatchSettled: true`, `cardCountAfterDelay: 0`, `cardCountAfterReload: 0`)** đều PASS trên FastAPI `uvicorn` + SQLite + Candidate `dist/`; `row10` `obliqueCylTiltDeg = 48,8°`.
- **Đa trình duyệt `9/9 PASS`:** `Chromium`, `Firefox`, `WebKit` × `Desktop (1440×900)`, `iPad (820×1180)`, `Mobile (390×844)` đều `status = "PASS"`, `overflowX = false`, `dp2Ready = true`, `dp3Ready = true`, `sharedReady = true`, `canvases = 0`, `webglCalls = 0`, `0` pageerrors.
- **6 Ảnh chụp trực tiếp trên `http://localhost:3000` (đã kiểm tra bằng mắt qua `read_file`):**
  - [`screenshots/library_v4_before_after_comparison.png`](screenshots/library_v4_before_after_comparison.png) (`282.947 B`, SHA-256 `0078e3fc0b75217828615e383b5dd1e5fe3dc95e7dec7cb83d12aa7b973b68ce`)
  - [`screenshots/library_v4_desktop_full_coverage.png`](screenshots/library_v4_desktop_full_coverage.png) (`139.519 B`, SHA-256 `b6a835f9e367ad3c85771c078df67b34647cd085cc8cc88d97c3a4849085e100`)
  - [`screenshots/library_v4_grid_closeup_refined.png`](screenshots/library_v4_grid_closeup_refined.png) (`133.012 B`, SHA-256 `4d1b3c5d3e15272f9f296cb223c974c1a479e069dce9b4d82437a2ceced58cbe`)
  - [`screenshots/library_v4_ipad.png`](screenshots/library_v4_ipad.png) (`114.253 B`, SHA-256 `f6e6d1f760d40e6593dad0e918fa8589062fd1021472ec77f6c18b7516cea1d8`)
  - [`screenshots/library_v4_mobile.png`](screenshots/library_v4_mobile.png) (`54.046 B`, SHA-256 `9eec5c3b6adaaa081796468b158d91f90177a1b4511c42ecdf63002233623d7d`)
  - [`screenshots/library_v4_account_switch_oblique_cyl.png`](screenshots/library_v4_account_switch_oblique_cyl.png) (`59.004 B`, SHA-256 `5f7035b92dd07ee2f12fa607c6af97d2baf1f9ad3a8cc5314473d04aef9bfcd6`)

### 8.6 Kiểm chứng Release Candidate cô lập từ `origin/main` (`2e67558d1`) & Allowlist 24 File (§18)
- **Build & Cách ly Bundle (`vite v6.4.3`, `156` modules, `4,74 s`):**
  - `tsc -p tsconfig.app.json --noEmit` -> `0`, `tsc -b` -> `0`, `vite build` -> `0`.
  - Entry `index-D4gDP5lT.js` = **`557.159 B`** (`< 563.200 B` ngân sách 550 KiB; `has3dCapture = false`, `hasSvgIll2 = false`, `hasBatchApi = false`, `hasThree = false`).
  - Lazy `LibraryView-oa4soF_E.js` = **`159.540 B`** (`hasSvgIll2 = true`, `hasBatchApi = true`, `hasThree = false`, `has3dCapture = false`).
  - `vendor-three-DHULwKLh.js` = `568.241 B` (`hasThree = true`, `hasSvgIll2 = false`, `has3dCapture = false`).
- **Kiểm thử tự động toàn diện trên Candidate (sau mọi chỉnh sửa cuối):**
  - Full Frontend Vitest (`npx vitest run --pool=vmThreads`): **`215/215` file / `2.452/2.452` test PASS (`0` failed, `0` skipped, `124,67 s`)**.
  - Backend Pytest: **`103/103` PASS** (`test_personal_library.py`, `test_library_illustrations.py`, `test_simulation_sharing.py`, `test_auth_api.py`, `test_auth_account_recovery.py`).
  - Quét `check_publication_safety.findings_in`: **`0` vi phạm** trên toàn bộ 24 file allowlist và toàn bộ patch `release_candidate_origin_main.patch` (`405.419 B`, SHA-256 `1d3019d45242868578c683223cc5a6e13e4d08274752116f38932e7214a451c0`).
- **Danh sách Allowlist đúng 24 file trên `origin/main`:**
  1. `backend/app/library/router.py`
  2. `backend/app/library/service.py`
  3. `backend/tests/test_library_illustrations.py`
  4. `docs/CODE_INDEX.md`
  5. `frontend/src/components/__tests__/library-view-illustration-integration.test.tsx`
  6. `frontend/src/components/LibraryView.tsx`
  7–21. `frontend/src/simulations/domains/geometry/illustration/{illustration-cache.ts,illustration-identity.ts,illustration-labels.ts,illustration-lifecycle-hooks.ts,illustration-math.ts,illustration-mode.test.tsx,illustration-occlusion.ts,illustration-renderer.ts,illustration-scheduler.ts,illustration-types.ts,illustration-viewpoint.ts,IllustrationSurface.tsx,library-illustration-client.ts,library-saved-illustration.test.tsx,saved-illustration-resolver.ts}` *(15 file trong `illustration/`)*
  22. `frontend/src/state/auth-navigation-context.ts`
  23. `frontend/src/state/library.ts`
  24. `frontend/src/state/store.ts`

### 8.7 Danh mục thu hồi di sản `3d-capture/4` (§19), Tài sản được bảo vệ (`12/12`) & Nhật ký dọn dẹp (§20)
1. **Kiểm kê toàn bộ 6 file trong `frontend/src/simulations/domains/geometry/thumbnail/` (trên `WT-MAIN` giữ nguyên trạng chưa xóa để bảo toàn thay đổi ngoài phạm vi):**

| File | Kích thước (B) | SHA-256 (rút gọn) | Caller ngoài trên `origin/main` | Phân lớp (§19) | Trạng thái `WT-MAIN` |
|---|---:|---|---|---|---|
| `sample-thumbnail-assets.ts` | `1.263` | `1dea0aed70cf5585…` | `LibraryView.tsx`, `ShareSimulationDialog.tsx`, `sample-thumbnail-assets.test.ts` | **`PRODUCTION_REQUIRED`** | Giữ nguyên |
| `sample-thumbnail-assets.test.ts` | `3.869` | `a75f7db52aaf86e4…` | `[]` | **`VALIDATION_REQUIRED`** | Giữ nguyên |
| `simulation-thumbnail-capture.ts` | `83.157` | `bbeee4c40a95975a…` | `[]` | **`SUPERSEDED_IMPLEMENTATION`** | Bảo toàn (chưa xóa) |
| `thumbnail-cache.ts` | `9.031` | `a1deb79c6711dcd4…` | `[]` | **`SUPERSEDED_IMPLEMENTATION`** | Bảo toàn (chưa xóa) |
| `use-simulation-thumbnail.ts` | `6.800` | `372ea0bf2dd24833…` | `[]` | **`SUPERSEDED_IMPLEMENTATION`** | Bảo toàn (chưa xóa) |
| `simulation-thumbnail-capture.test.tsx` | `25.877` | `8547f72992826caf…` | `[]` | **`SUPERSEDED_IMPLEMENTATION`** | Bảo toàn (chưa xóa) |

2. **Toàn vẹn `12/12` tài sản được bảo vệ (`protectedDiffEmpty = true`):**
   - `11` SVG Bài mẫu (`cone-parallel-base-section.svg` `02dc281f…`, `cube-hexagonal-plane-section.svg` `122acb2c…`, `dihedral-angle-between-planes.svg` `a7563e29…`, `oxyz-line-plane-intersection.svg` `9ea9f6dc…`, `point-to-inclined-plane-distance.svg` `aca562be…`, `pyramid-circumscribed-sphere.svg` `bf687afe…`, `pyramid-three-point-section.svg` `b03c976c…`, `skew-lines-common-perpendicular.svg` `f87e4394…`, `sphere-secant-plane-intersection.svg` `af9aedf8…`, `sphere-tangent-plane-contact.svg` `f2dec6ca…`, `triangular-prism-plane-section.svg` `924db482…`) và `templates.tsx` (`54.862 B`, `868eb219…`) khớp byte-to-byte so với baseline trước chiến dịch.
3. **Nhật ký dọn dẹp (§20):** Đã gỡ an toàn junction `node_modules`, xóa sạch worktree tạm `wt-illustration-final-rc`, xóa DB SQLite tạm `illustration_e2e_v4.sqlite3`, dừng toàn bộ daemon `uvicorn` (port `8000`) và `static_proxy_server.mjs` (port `3000`, `PORTS_LISTEN = 0`), xác nhận `git worktree list` trở lại đúng `3` worktree gốc và `0` file nào được `git add`/`commit`/`push`.

### 8.8 Giới hạn trung thực & Phán quyết cuối (§22)
- **`POSTGRESQL_16_VERIFICATION_NOT_RUN`:** Môi trường Windows hiện tại không kết nối được Docker Desktop (`dockerDesktopLinuxEngine`), chưa cài `psql` và không có service PostgreSQL đang chạy; toàn bộ kiểm chứng DB thật chạy trên FastAPI + SQLite cô lập bằng SQLAlchemy ORM thuần.
- **Không tuyên bố đồng nhất 1:1 với 11 SVG thủ công:** `svg-illustration/2@2.1` chia sẻ hệ màu/nét `Informative Mathematical Illustration`, không cam kết trùng khớp bố cục tinh chỉnh bằng tay từng đề.
- **`PHYSICAL_DEVICE_VERIFICATION = NOT_RUN`:** Desktop, iPad, Mobile được kiểm chứng trên Playwright Chromium/Firefox/WebKit; chưa kiểm thử trên thiết bị vật lý thật.
- **Phán quyết cuối cùng:** **`ILLUSTRATION_MODE_READY_FOR_FINAL_RELEASE`** — Toàn bộ cổng kỹ thuật đã ĐẠT; **DỪNG TẠI ĐÂY CHỜ PHÊ DUYỆT CỦA OWNER** trước khi thực hiện bất kỳ thao tác `git commit`, `merge`, `push` hoặc triển khai production nào.

## 9. Release Closure & Repository Cleanup (`adaptive-illustration-display` · Phase 5)

1. **Danh tính triển khai cuối (`Final Implementation Identity`):** `svg-illustration/2@2.1` (`CACHE_VERSION = "166"`), bundle entry `index-BePzNlLJ.js` (`557.159 B < 563.200 B`, `0` WebGL / `0` `3d-capture/4` / `0` `svg-illustration/2`), bundle lazy `LibraryView-Bdj5MO7f.js` (`163.489 B`, `156` module Vite, `11/11` `.svg` Bài mẫu nguyên vẹn).
2. **Release Commit SHA (`origin/main`):**
   - Commit 1 (23 file mã nguồn & kiểm thử): `77ccbdb803ca37b02d9e417588942b6b1d384fe7` (`feat(library): add adaptive SVG illustrations and batch hydration`)
   - Commit 2 (`docs/CODE_INDEX.md`): `02085d47a84b71450171bb921315b7748bf9dc21` (`chore(illustration): update code index and record legacy capture retirement`)
   - Commit 3 (hồ sơ kết thúc chiến dịch): được đóng gói ngay sau báo cáo này trên nhánh `release/adaptive-illustration-display` và đẩy thẳng lên `origin/main`.
3. **Remote `main` SHA:** Trước phát hành `2e67558d10729edb0fd2e5031e15cc546842198b`; sau phát hành mã nguồn `02085d47a84b71450171bb921315b7748bf9dc21` (push bình thường, `0` force-push).
4. **Danh tính triển khai Vercel (`https://hoclieu.tech`):** HTTP `200`, `etag: "d5d4da3e9e65b435d6047ae27744c2de"`, `last-modified: Sun, 06 Dec 2026 08:46:59 GMT`, `x-vercel-id: hkg1::4xn6d-1796546832489-702b4238da59`, phục vụ đúng `index-BePzNlLJ.js` & `LibraryView-Bdj5MO7f.js`. Kiểm chứng trực tiếp đạt trên Landing (`/` Desktop & Mobile), `/library` (2 tab `#lib-tab-samples`/`#lib-tab-saved`, `11/11` `.svg`, `0` WebGL, `0` `<canvas>`, `0px` tràn ngang, không còn preview workbench), `/library?tab=saved` (fail-closed `#library-saved-guest`), `/simulation/pyramid-three-point-section` (Share Dialog giữ 1 nút Sao chép + `0` Revoke), `/about` (HTTP 200), và `0` `pageerror`. Cả `GET /api/health` lẫn `POST /api/library/saved/illustrations` trả `404 text/plain` fail-closed do backend production đang tạm hoãn.
5. **Kiểm toán độ tin cậy cuối (§4.1–§4.3):**
   - **Fingerprint safety (§4.1):** FNV-1a streaming chỉ dùng làm khóa cache trình bày kết hợp cùng phân vùng `scope` tài khoản (`public` vs `private:${userId}`), `sourceId` và `revisionKey`; tuyệt đối không dùng làm chứng chỉ quyền hay thay thế xác minh revision.
   - **WeakMap consistency (§4.2):** `markOwnedBatchScene3D` + `freezeImmutableScene3D` đóng băng sâu bản chụp bất biến theo từng lô một cách lười (`lazy`), còn `sceneFingerprintMemo` (`WeakMap`) chỉ kích hoạt trên đối tượng nằm trong `immutableScenes`; các `Scene3D` có thể thay đổi trực tiếp (`mutable`) luôn tính hash tươi mỗi lần nên thay đổi tọa độ/nhãn/`chart_metric` in-place không bao giờ trả kết quả cũ.
   - **Request race & điều tiết luồng chính (§4.3):** Bảo toàn đủ 9 cơ chế chống race của Phase 4 (`latestTokenBySavedId`, `hasExactRevisionMatch`, `pendingQueue`, `MAX_BATCH_CONCURRENCY = 2`, `libraryFetchSeq`, `libraryMutationSeq`, `AbortController`, `cancelResponseBody`, `evictSavedId`) kết hợp điều tiết khung hình (`SAVED_CARDS_MOUNT_SLICE = 12` trong `LibraryView.tsx`, `MAX_BATCH_COMMIT_SLICE = 8` + `runSerializedMainThreadWork` / `yieldAnimationFrame` trong `library-illustration-client.ts`, `MAX_SYNC_WARM_MOUNTS_PER_FRAME = 4` & `MAX_WARM_REVEALS_PER_FRAME = 4` tách khung cold compute trong `illustration-scheduler.ts`).
6. **Kết quả Regression cuối (trên candidate phát hành cuối):**
   - `tsc --noEmit`: `0` lỗi; `vite build`: `0` lỗi; `code-index-sync.test.ts`: `3/3` PASS.
   - Full Frontend Vitest (`--pool=vmThreads --maxWorkers=2`): **`215/215` file / `2.454/2.454` test PASS (`0` skipped)**.
   - Backend Pytest (5 suite): **`103/103` PASS**.
   - Real API E2E (`verify_release_rc.mjs`): **`16/16` PASS** (gồm `row15_unsave_during_hydration` và `row14b_404_endpoint_not_deployed`), đa trình duyệt Chromium/Firefox/WebKit **`9/9` PASS** (`0px` tràn, `0` WebGL).
   - Governance & Publication Safety: `lock_cache_identity.py --verify` (`CACHE_VERSION 166`), `freeze_evaluation_candidate.py --verify-historical` PASS, `audit_docs_information_architecture.py` PASS (`0` broken links / `0` secrets), `check_publication_safety.py --head` (`36.058` quét, `0` vi phạm) & `--range origin/main..HEAD` (`24` quét, `0` vi phạm), `12/12` tài sản được bảo vệ nguyên vẹn byte-to-byte.
7. **Bằng chứng hiệu năng cuối (đo trực tiếp trên build candidate cuối, dù máy chủ đang tải nền ~58% từ tác vụ huấn luyện/đánh giá Session 1):**
   - Microbenchmark 63 ca: `semanticReadability = 63/63 PASS`; steady cold **`p95 = 7,2 ms <= 25 ms`** (`mean 3,4451 ms`); warm hits **`p95 = 0,4 ms <= 1 ms`** (`mean 0,1333 ms`); JIT Trial 0 `p95 = 13,3 ms`.
   - Cold Scale Gate (`N = 12, 30, 48, 100` × 3 trials): **`12/12 PASS`** (`allTrialsFrameGapLe50Ms = true`, `worstHydrationMaxFrameGapMs = 50,0 ms`, `worstSteadyMaxFrameGapMs = 16,8 ms`, **`0` `longTasksGt50ms`** trên toàn bộ 12 lượt tải lạnh lẫn cuộn/chuyển tab, **`0` WebGL**, dọn sạch sau đăng xuất `cardsLeft = 0`).
8. **Trạng thái kiểm chứng PostgreSQL 16:** **`POSTGRESQL_16_VERIFICATION_NOT_RUN`** (Docker Desktop pipe không khả dụng, chưa cài `psql` và không có service PostgreSQL cục bộ).
9. **Trạng thái kiểm chứng thiết bị vật lý:** **`PHYSICAL_DEVICE_VERIFICATION — NOT RUN`** (đã kiểm chứng giả lập Desktop/iPad/Mobile trên Chromium/Firefox/WebKit và kiểm tra live Vercel trên Chromium).
10. **Retire di sản `3d-capture/4`:** **`PERSONAL_PREVIEW_CAPTURE_RETIRED`** — Đã lưu trữ đầy đủ patch 10 tệp Nhóm B (`161.222 B`, SHA-256 `92a2de6cf35de4cd0acd69be4cee8a14f1257156e0c7f47a0b78bd30d7ad6293`), patch index (`30.358 B`), 4 tệp untracked, `ARCHIVE_MANIFEST.json` và `SHA256SUMS.txt` (tổng 8 tệp) tại `D:/Documents/axo-storage/archives/retired-personal-preview-3d-capture-4-20261206`; đã kiểm tra `0` lỗi publication safety, khớp `100%` SHA-256 và `git apply --check` phục hồi thành công trước khi xóa 4 tệp untracked & khôi phục 9 tệp Nhóm B trên `WT-MAIN`. Giữ nguyên `sample-thumbnail-assets.{ts,test.ts}`, `frontend/tests/fixtures/personal-thumbnail-*.json`, Three.js cho Workspace và tài liệu đánh giá lịch sử `3d-capture/4`.
11. **Nhật ký dọn dẹp (`Cleanup Manifest`):** Dừng toàn bộ daemon kiểm thử, xóa CSDL SQLite tạm, xác nhận `0` cổng `3000/8000` đang lắng nghe; sau push Commit 3 sẽ đồng bộ `WT-MAIN` qua `--ff-only`, gỡ junction và xóa sạch worktree tạm `wt-illustration-release` cùng nhánh tạm `release/adaptive-illustration-display`. Không tác động các tiến trình Python thuộc Session 1.
12. **Thay đổi ngoài phạm vi được bảo toàn nguyên vẹn:** Giữ nguyên `10` tệp sửa dở ngoài phạm vi trên `WT-MAIN` (`AGENTS.md`, `backend/app/ai/local_slm_runtime.py`, `backend/app/simulation/construction/model2_advisor.py`, `backend/conftest.py`, `backend/tests/conftest_classroom.py`, 5 tệp trong `docs/evaluation/geometry/runs/simulation-sharing-export/`), các thư mục run untracked (`admin-ui-polish/`, `integrated-product-completion/`, `mobile-experience-refinement/`, `post-merge-cleanup-closure/`, `product-functional-closure/`), `frontend/tests/fixtures/personal-thumbnail-*.json`, và 2 worktree nghiên cứu `WT-01` & `WT-03`.
13. **Giới hạn còn lại:** Các bài Oxyz phức tạp vẫn có thể chưa đạt độ tinh xảo tương đương hình minh họa vẽ thủ công từng bài (chỉ đồng bộ bảng màu/nét `Informative Mathematical Illustration`, không cam kết 1:1 thủ công); **`POSTGRESQL_16_VERIFICATION_NOT_RUN`**; **`PHYSICAL_DEVICE_VERIFICATION — NOT RUN`**; backend production đang tạm hoãn nên chức năng Dynamic Illustration Mode cho mục `Đã lưu` chưa hoạt động end-to-end trên `https://hoclieu.tech` (frontend fail-closed an toàn về icon họ khối khi API trả `404`).
14. **Điều kiện cần trước khi triển khai backend production:** Hoàn tất kiểm chứng suite PostgreSQL 16 (Personal Library + Sharing + `POST /api/library/saved/illustrations` đồng thời & `WITH FOR UPDATE`), chạy Alembic migration (`f2c9a4e8b1d3`, `a4d7e2b9c5f1`), cấu hình biến môi trường DB/CORS/cookie/rate-limit trên máy chủ production và mở API `/api/library/saved*` khi được Owner phê duyệt triển khai backend.

### Trạng thái đóng chiến dịch chính thức (§17)
- `ADAPTIVE_ILLUSTRATION_DISPLAY_CLOSED`
- `ILLUSTRATION_MODE_SOURCE_RELEASED`
- `FRONTEND_RELEASED`
- `PRODUCT_BACKEND_SOURCE_RELEASED`
- `PERSONAL_PREVIEW_CAPTURE_RETIRED`
- `DEFERRED_BY_OWNER — BACKEND_RESEARCH_IN_PROGRESS`
- `P24 — NOT EXECUTED`
- `POSTGRESQL_16_VERIFICATION_NOT_RUN`
- `PHYSICAL_DEVICE_VERIFICATION — NOT RUN`
