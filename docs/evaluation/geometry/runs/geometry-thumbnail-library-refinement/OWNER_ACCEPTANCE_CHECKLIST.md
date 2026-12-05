# Owner Acceptance Checklist — `geometry-thumbnail-library-refinement`

- **Campaign & Phase:** `geometry-thumbnail-library-refinement` · `owner-approved-integration-and-release`
- **Product Commit:** `b3a5c0c631154a2adffb797ec965ed935b380feb` (`b3a5c0c63`)

## Nhóm A · Tích hợp Bài mẫu Chính thức & Share Tinh giản

**GROUP_A_RELEASED** · **`GEOMETRY_THUMBNAIL_LIBRARY_REFINEMENT_CLOSED`**

- [x] Khóa & tích hợp `11/11` SVG tĩnh chính thức (`#01-v2, #02-v5, #03-v4, #04, #05-v2, #06-v4, #07, #08-v2, #09-v2, #10, #11-v4`) vào `frontend/public/assets/library/samples/*.svg` & `sample-thumbnail-assets.ts`.
- [x] Xác minh toán học **`11/11 MATHEMATICALLY_VERIFIED`** (`0` incomplete, `0` defects) qua [`scripts/validate_final_11_release.py`](scripts/validate_final_11_release.py) (`templates.tsx` nguyên vẹn SHA-256).
- [x] Bảo toàn Library 2 tab (`Bài mẫu`, `Đã lưu`, `?tab=shared` -> `samples`) & Phase-1 Simplified Share Dialog (`IconShare2`, `0` WebGL khi mở, `0px` shift, mobile floating sheet, không Revoke UI, thông điệp `/s/:shareId` thống nhất).
- [x] Dọn preview workbench (`/preview/geometry-thumbnails`, `GeometryThumbnailsPreview.tsx`, `curated-sample-manifest.ts`, `.gtp-*`, `02-v4.svg`), bảo toàn byte-identical `FINAL_REVIEW_EVIDENCE.json` & 9 historical SVGs trong [`historical-curated-samples/`](historical-curated-samples/).
- [x] Cô lập hoàn toàn khỏi 4 campaign chưa commit khác & khỏi Nhóm B (`3d-capture/4`).
- [x] Nghiệm thu đầy đủ trên bản cô lập: `tsc=0`, `vite build=0` (`LEAK_COUNT=0`), **Full Vitest `211/211` files / `2,408/2,408` tests PASS**, Playwright `verify_rc_release_e2e.mjs` (Chromium/Firefox/WebKit + Desktop/iPad/Mobile PASS, `0` lỗi), governance & `check_publication_safety.py` (`0` violations).

## Nhóm B · Personal Preview (Tạm hoãn theo chỉ thị Owner)

**PERSONAL_PREVIEW_ROLLOUT_DEFERRED_BY_OWNER**

- [x] Không gộp `simulation-thumbnail-capture.ts`, `thumbnail-cache.ts`, `use-simulation-thumbnail.ts` hay `personal-thumbnail-*.json` vào `main`.

## Trạng thái Bắt buộc Được Bảo Toàn

- **`PHYSICAL_DEVICE_VERIFICATION — NOT RUN`**
- **`DEFERRED_BY_OWNER — BACKEND_RESEARCH_IN_PROGRESS`**
- **`P24 — NOT EXECUTED`**
