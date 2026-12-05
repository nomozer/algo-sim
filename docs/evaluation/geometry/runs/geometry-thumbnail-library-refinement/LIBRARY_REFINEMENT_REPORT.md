# Báo Cáo Tích Hợp & Phát Hành Nhóm A — `geometry-thumbnail-library-refinement`

- **Campaign & Phase:** `geometry-thumbnail-library-refinement` · `owner-approved-integration-and-release`
- **Date:** `2026-12-05`
- **Product Release Commit:** `b3a5c0c631154a2adffb797ec965ed935b380feb` (`b3a5c0c63`, branched from `origin/main` `753745ebfba4bd09d0d09c0a9ae6b91e45329b0c`)
- **Final Verdicts:**
  - **`GEOMETRY_THUMBNAIL_LIBRARY_REFINEMENT_CLOSED`**
  - **`GROUP_A_RELEASED`** (`11/11` `.svg` tĩnh `MATHEMATICALLY_VERIFIED`, tích hợp Thư viện 2 tab & Share tinh giản, gỡ bỏ preview workbench)
  - **`PERSONAL_PREVIEW_ROLLOUT_DEFERRED_BY_OWNER`**
- **Mandatory Honest Statuses:** `PHYSICAL_DEVICE_VERIFICATION — NOT RUN` · `DEFERRED_BY_OWNER — BACKEND_RESEARCH_IN_PROGRESS` · `P24 — NOT EXECUTED` · `CACHE_VERSION = "166"` · `0` live Gemini calls · `0` live Resend sends (`1/4` quota preserved).

---

## 1. Phạm vi Tích hợp Cô Lập & Cô Lập Nhánh Sạch

Thay vì trộn với 109 thay đổi chưa commit trên cây làm việc chính (`product-functional-closure`, `mobile-experience-refinement`, `integrated-product-completion`, `3d-capture/4`), ứng viên phát hành Nhóm A được dựng và kiểm chứng hoàn toàn độc lập tại commit `b3a5c0c63` trên gốc `753745ebf`:

1. **11 ảnh tĩnh `.svg` chính thức (`frontend/public/assets/library/samples/*.svg`):**
   - 8 SVG giữ nguyên SHA-256 đã duyệt (`#01-v2`, `#02-v5`, `#03-v4`, `#05-v2`, `#06-v4`, `#08-v2`, `#09-v2`, `#11-v4`).
   - 3 SVG (`#04`, `#07`, `#10`) xuất tĩnh từ `<CatalogSamplePreview />` / `templates.tsx` (`templates.tsx` giữ nguyên SHA-256 `868eb219...`).
2. **Tích hợp UI (`LibraryView.tsx`, `ShareSimulationDialog.tsx`, `SharedSimulationView.tsx`, `sharing.ts`, `store.ts`, `icons.tsx`, `global.css`):**
   - Giữ nguyên cấu trúc Library 2 tab (`Bài mẫu`, `Đã lưu`; `?tab=shared` ép về `samples`), thẻ cá nhân giữ `<GeometryFamilyIcon />` vì Nhóm B tạm hoãn.
   - Share Dialog tinh giản (`IconShare2` trực tiếp, ảnh `.svg` tĩnh cho bài mẫu / `<IconLibrary />` cho cá nhân, `0` WebGL capture khi mở, 1 nút `Sao chép liên kết` khóa rộng `0px`, chặn bấm đúp, không có nút Thu hồi, bottom-sheet nổi trên mobile, thông điệp không khả dụng `/s/:shareId` thống nhất).

---

## 2. Dọn dẹp & Bảo toàn Bằng chứng (`HISTORICAL_EVIDENCE` Nguyên Vẹn)

- **Đã loại bỏ khỏi sản phẩm & `dist/`:** `GeometryThumbnailsPreview.tsx`, `curated-sample-manifest.ts`, route `/preview/geometry-thumbnails`, 33 class CSS `.gtp-*`, ảnh so sánh `02-v4.svg`, và thư mục `frontend/src/components/preview/`.
- **Đã bảo toàn byte-identical:** [`FINAL_REVIEW_EVIDENCE.json`](FINAL_REVIEW_EVIDENCE.json) (`SHA-256: a8c81d50c1c12ca8b7bcc2d24e5b419ee7e79acc569002c289c23ea37423f826`), `16` ảnh chụp đối chiếu lịch sử trong `screenshots/after/{final-review,selective-restoration,targeted-02-03,v1-complete-11}/`, `5` ảnh nghiệm thu RC trong [`screenshots/after/release-rc/`](screenshots/after/release-rc/), và `9` SVG lịch sử tại [`historical-curated-samples/`](historical-curated-samples/) (`8/8` băm khớp tuyệt đối trong `validate_final_11_release.py`).

---

## 3. Kết Quả Kiểm Chứng Tổng Hợp Trên Release Candidate Cô Lập (`b3a5c0c63`)

- **Xác minh toán học 11/11 (`validate_final_11_release.py`):** **`11/11 MATHEMATICALLY_VERIFIED`**, `0` incomplete, `0` defects, `8/8` historical SVG hashes verified, `templates.tsx` untouched (`868eb219...`).
- **Typecheck & Build:** `npx tsc -p tsconfig.app.json --noEmit` = `0`; `npm run build` (`vite v6.4.3`, `143` modules, `5.72s`) = `0`, `LEAK_COUNT = 0`, `DIST_SVG_COUNT = 11`.
- **Full Vitest (`node --preserve-symlinks --preserve-symlinks-main .\node_modules\vitest\vitest.mjs run`):** **`211/211` files PASS · `2,408/2,408` tests PASS (`0` failed, `0` skipped, `138.02s`)**, gồm `sample-thumbnail-assets.test.ts`, `geometry2d-illustration-system.test.tsx`, `simulation-sharing.test.tsx`, `personal-library.test.tsx`, `visual-polish-stages-f-g-h-i.test.tsx`, `code-index-sync.test.ts`, `public-assets-hygiene.test.ts`, `tokens.test.ts`, `transition-semantics.test.ts`, `class-coverage.test.ts`.
- **Playwright Live `vite preview` + Cross-Browser (`verify_rc_release_e2e.mjs`):**
  - Desktop `1440×900`, iPad `768×1024`, Mobile `390×844`: `11/11` `.svg` tải thành công (`brokenCount = 0`, `fallbackSvgCount = 0`), `glCreated = 0` trên Library & Landing & khi mở Share Dialog, `overflowPx = 0`, `/preview/geometry-thumbnails` trả `0` workbench, `/library?tab=shared` ép về `Bài mẫu`, `widthShiftPx = 0`, mobile Share floating sheet gọn trên dock (`0` lỗi console/page).
  - Cross-Browser (`Chromium`, `Firefox`, `WebKit`): **PASS 3/3 (`errors = []`, `overflowPx = 0`)**.
- **Governance & Secret Scanning:** `lock_cache_identity.py --verify` (`166`), `freeze_evaluation_candidate.py --verify-historical` (`PASS`), `check_publication_safety.py --head` (`scanned=35984, violations=0, PASS`), `findings_in()` (`25` product files = `0` findings), `audit_docs_information_architecture.py` (`PASS`).
