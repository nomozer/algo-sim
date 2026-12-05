# Thumbnail Architecture, Isolation & Release Boundary — `geometry-thumbnail-library-refinement`

- **Campaign & Phase:** `geometry-thumbnail-library-refinement` · `owner-approved-integration-and-release`
- **Product Release Commit:** `b3a5c0c631154a2adffb797ec965ed935b380feb` (`b3a5c0c63`)
- **CACHE_VERSION:** `"166"` (verified via `lock_cache_identity.py --verify`)

---

## 1. Group A Official Architecture (`GROUP_A_RELEASED`)

1. **Static Asset Mapping ([`sample-thumbnail-assets.ts`](../../../../frontend/src/simulations/domains/geometry/thumbnail/sample-thumbnail-assets.ts)):**
   - Maps all 11 canonical sample IDs/slugs (via `resolveSampleMetaByRouteToken`) to `/assets/library/samples/<slug>.svg` with `0` Three.js and `0` WebGL imports.
2. **Library 2-Tab Surface ([`LibraryView.tsx`](../../../../frontend/src/components/LibraryView.tsx) & [`store.ts`](../../../../frontend/src/state/store.ts)):**
   - Preserves strictly 2 tabs (`#lib-tab-samples` `Bài mẫu`, `#lib-tab-saved` `Đã lưu`); legacy `?tab=shared` coerces cleanly to `samples`.
   - `SampleCardThumbnail` renders `<img className="lib-card-thumb-img" loading="lazy" decoding="async" />` with automatic `onError` fallback to `<CatalogSamplePreview />`.
   - Saved unmodified public samples reuse the same static `.svg`; saved personal/shared simulations keep `<GeometryFamilyIcon />`; revoked/unavailable items unify around `"Liên kết này không còn khả dụng."` / `"Không còn khả dụng"`.
3. **Simplified Single-Flow Share Dialog ([`ShareSimulationDialog.tsx`](../../../../frontend/src/components/ShareSimulationDialog.tsx), [`SharedSimulationView.tsx`](../../../../frontend/src/components/SharedSimulationView.tsx), [`sharing.ts`](../../../../frontend/src/state/sharing.ts), [`icons.tsx`](../../../../frontend/src/components/icons.tsx)):**
   - Unboxed `<IconShare2 />` header, `.ws-share-summary` preview card using static public sample `.svg` when `isPublicLibraryDirect` else `<IconLibrary />` neutral placeholder (`0` WebGL capture on open).
   - Single `"Sao chép liên kết"` flow (create-on-click for authenticated users, `0px` button width lock, double-click lock, retry clipboard without duplicate `POST`, self-contained portal into `document.body` when non-fullscreen for mobile bottom-sheet stacking above dock, zero Revoke UI, masked safe Vietnamese error messages, unified `/s/:shareId` unavailable copy).

---

## 2. Explicit Scope Exclusions & Group B Deferral

- **`PERSONAL_PREVIEW_ROLLOUT_DEFERRED_BY_OWNER`:** `simulation-thumbnail-capture.ts`, `thumbnail-cache.ts`, `use-simulation-thumbnail.ts`, `warmPrivateSimulationThumbnail`, `personal-thumbnail-eval-corpus.json`, and `personal-thumbnail-fresh-holdout.json` are excluded from the release commit on `main`.
- **Uncommitted Sibling Campaigns Excluded:** None of `simulation-sharing-export` uncommitted follow-ons, `product-functional-closure`, `mobile-experience-refinement`, or `integrated-product-completion` were staged or committed.
- **Preview Workbench Removed:** `/preview/geometry-thumbnails`, `GeometryThumbnailsPreview.tsx`, `curated-sample-manifest.ts`, `.gtp-*` CSS, and `frontend/src/components/preview/` are absent from both source and `dist/`.

---

## 3. Production Build & Vercel Readiness

- `npx tsc -p tsconfig.app.json --noEmit` = `0`, `npm run build` (`vite v6.4.3`, `143` modules, `5.72s`) = `0`.
- `LEAK_COUNT = 0` in `dist/`; `DIST_SVG_COUNT = 11`.
- Backend remains `DEFERRED_BY_OWNER — BACKEND_RESEARCH_IN_PROGRESS`; database migration remains `P24 — NOT EXECUTED`.
