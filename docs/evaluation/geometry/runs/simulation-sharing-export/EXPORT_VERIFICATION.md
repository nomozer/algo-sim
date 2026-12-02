# PNG & PDF Export Verification Report (`simulation-sharing-export` · Stage I1–I2)

## 1. Functional & UX Alignment
- **PNG Current-Step Alignment:** `#btn-export-png` displays `"Xuất ảnh PNG (bước hiện tại)"` and captures the exact active step, selection, and layer toggles (`handleExportPng`), delivering loading → success/error (`ws-export`) feedback through the shared Light Mode `ToastContainer`.
- **PDF Complete-State Preservation:** `#btn-export-pdf` temporarily switches to the final construction anchor (`finalAnchor`), captures the tight-cropped diagram, builds the A4 PDF asynchronously, and restores `prevStepAnchor`, `prevSelectedId`, and playback state cleanly.

## 2. Tight Whitespace Bounding-Box Crop (`captureImage`)
- Added `trimWhitespace` & `trimPaddingPx` to `Scene3DCaptureOptions` in [`scene3d-view.tsx`](file:///d:/Documents/projects/algo-sim/frontend/src/simulations/domains/geometry/scene3d-view.tsx).
- Scans `outCanvas` RGBA pixels against sampled corner background (`diffThreshold = 12`), expands 2px for anti-aliased edge safety, and crops to symmetric padding (`22–40px`, ~5% of max bbox side) while maintaining 1:1 aspect ratio and clearing temporary canvas memory in `finally`.
- Diagram box in [`simulation-document-export.ts`](file:///d:/Documents/projects/algo-sim/frontend/src/utils/simulation-document-export.ts) renders on crisp pure white (`COLOR_BG`) with hairline border (`COLOR_HAIRLINE`, `0.75pt`).

## 3. Evidence Deduplication & Keep-Together A4 Pagination
- `deduplicateStepEvidence()` normalizes Unicode math text, deduplicates identical entries, and removes redundant per-face trace lines (`"Giao tuyến với mặt ..."`, `"Giao tuyến trên mặt ..."`, and procedural `"Trên mặt (X), nối Y với Z."`) whenever the comprehensive `"Giao tuyến trên từng mặt: ..."` summary bullet already covers them.
- `buildSimulationPdfBytes()` keeps short steps (`<= 135pt`) and short object groups (`<= 145pt`) together cleanly before page breaks, plus object-group deduplication and badge-first formatting (`[Đề cho]`, `[Được suy ra]`, `[Được dựng]`, `[Hình phụ]`).

## 4. Bundle Isolation Verification (`npm run build`)
| Bundle Asset | Stage D Baseline | Post Stages E–K | Delta |
|---|---:|---:|---:|
| Initial Entry JS (`index-BuyBRLuo.js`) | `507.32 kB` (`148.06 kB` gzip) | `508.97 kB` (`148.54 kB` gzip) | `+1.65 kB` (`+0.48 kB` gzip) |
| Workspace Chunk (`SimulationWorkspace-DS_TyJY1.js`) | `893.16 kB` | `903.43 kB` (`276.88 kB` gzip) | `+10.27 kB` |
| Lazy PDF Chunk (`simulation-document-export-F3pL3gQB.js`) | `1,156.81 kB` (`512.47 kB` gzip) | `1,160.83 kB` (`514.05 kB` gzip) | `+4.02 kB` |
| App CSS (`load-app-styles-DzBhlyOF.css`) | — | `405.45 kB` (`64.54 kB` gzip) | — |
- Zero `pdf-lib` / `@pdf-lib/fontkit` imports exist in the initial bundle (`bundle-isolation.test.ts` PASS).

## 5. PyMuPDF Verification Summary
| Sample / Case | Pages | Size | Verified Text & Layout Checks | Raster Inspection |
|---|---:|---:|---|---|
| Cube Hexagon (`lap-phuong-thiet-dien-bat-ky`) | 3 | `51,146 B` | Cropped PNG diagram in white hairline frame; Step 12 redundant `"Trên mặt ..., nối ..."` bullets removed; `"Đại lượng đã xác thực từ mô phỏng"` shows `d(M, N) = 2√2`, `S(MNEPFQ) = 12√3`; scope note present; hexagon proof includes equal sides & `120°` | [Page 1](file:///C:/Users/Bunny/.gemini/antigravity/brain/3ba1bc28-3827-46b6-a83d-0650e27cc27d/visual_polish_screenshots/21-pdf-cube-page1.png), [Page 2](file:///C:/Users/Bunny/.gemini/antigravity/brain/3ba1bc28-3827-46b6-a83d-0650e27cc27d/visual_polish_screenshots/21-pdf-cube-page2.png), [Page 3](file:///C:/Users/Bunny/.gemini/antigravity/brain/3ba1bc28-3827-46b6-a83d-0650e27cc27d/visual_polish_screenshots/21-pdf-cube-page3.png) — PASS |
| Tangent Sphere (`mat-phang-tiep-xuc-mat-cau`) | 2 | `56,111 B` | Verified `5`, `5`, `d(I, B) = √41`, scope note, all object bullets start cleanly with `[Đề cho]`/`[Được dựng]`/`[Hình phụ]` | [Page 1](file:///C:/Users/Bunny/.gemini/antigravity/brain/3ba1bc28-3827-46b6-a83d-0650e27cc27d/visual_polish_screenshots/22-pdf-short-page1.png), [Page 2](file:///C:/Users/Bunny/.gemini/antigravity/brain/3ba1bc28-3827-46b6-a83d-0650e27cc27d/visual_polish_screenshots/22-pdf-short-page2.png) — PASS |
| Long 12-Step Construction (`long-multistep.pdf`) | 3 | `52,693 B` | Clean keep-together step pagination (`Bước 1–2` p1, `Bước 3–11` p2, `Bước 12` + scope note + object groups p3), `"Phạm vi tài liệu..."` note when 0 verified quantities, `Trang X / 3` footers | [Page 1](file:///C:/Users/Bunny/.gemini/antigravity/brain/3ba1bc28-3827-46b6-a83d-0650e27cc27d/visual_polish_screenshots/22-pdf-long-page1.png), [Page 2](file:///C:/Users/Bunny/.gemini/antigravity/brain/3ba1bc28-3827-46b6-a83d-0650e27cc27d/visual_polish_screenshots/22-pdf-long-page2.png), [Page 3](file:///C:/Users/Bunny/.gemini/antigravity/brain/3ba1bc28-3827-46b6-a83d-0650e27cc27d/visual_polish_screenshots/22-pdf-long-page3.png) — PASS |
