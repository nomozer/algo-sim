# Geometry Sample Illustration Design & Release Freeze — `geometry-thumbnail-library-refinement`

- **Campaign & Phase:** `geometry-thumbnail-library-refinement` · `owner-approved-integration-and-release`
- **Date:** `2026-12-05`
- **Product Release Commit:** `b3a5c0c631154a2adffb797ec965ed935b380feb` (`b3a5c0c63`)
- **Guiding Principle:** `Informative Mathematical Illustration` (`Clarity + Mathematical Meaning + Visual Quality`).
- **Release Disposition:**
  - **Nhóm A (Sample Library):** **`GROUP_A_RELEASED`** (`11/11` `.svg` tĩnh chính thức tại [`frontend/public/assets/library/samples/`](../../../../frontend/public/assets/library/samples/) + [`sample-thumbnail-assets.ts`](../../../../frontend/src/simulations/domains/geometry/thumbnail/sample-thumbnail-assets.ts); `templates.tsx` nguyên vẹn SHA-256 `868eb219cf26e954f47cb6449f6f014942ad960bd2da3221ab406490ab7e72d8`; dev preview `/preview/geometry-thumbnails` đã gỡ khỏi production/repo).
  - **Nhóm B (Personal Preview):** **`PERSONAL_PREVIEW_ROLLOUT_DEFERRED_BY_OWNER`** *(không gộp `3d-capture/4` vào `main`, bảo toàn trên working tree cục bộ cho giai đoạn sau)*.
- **Mandatory Honest Statuses:** `PHYSICAL_DEVICE_VERIFICATION — NOT RUN` · `DEFERRED_BY_OWNER — BACKEND_RESEARCH_IN_PROGRESS` · `P24 — NOT EXECUTED` · `CACHE_VERSION = "166"` · `0` live Gemini calls · `0` live Resend sends (`1/4` quota preserved).

---

## 1. Final 11 Official Static `.svg` Sample Illustrations (`MATHEMATICALLY_VERIFIED`)

| # | Sample ID | Official Static Asset (`/assets/library/samples/*.svg`) | Provenance & Verified SHA-256 | Validation |
|---|---|---|---|---|
| 1 | `chop-thiet-dien-ba-diem` | [`pyramid-three-point-section.svg`](../../../../frontend/public/assets/library/samples/pyramid-three-point-section.svg) | Curated `01-v2.svg` (`b03c976c8ee12fee50323ff27ea513ac0cde763fb395798961f5a7db16dc0976`) | `MATHEMATICALLY_VERIFIED` |
| 2 | `lap-phuong-thiet-dien-bat-ky` | [`cube-hexagonal-plane-section.svg`](../../../../frontend/public/assets/library/samples/cube-hexagonal-plane-section.svg) | Curated `02-v5.svg` (`az=128°, el=17°, scale=13.89`, `122acb2cf3d5850013deefcbb83688b3498768d0766982210531c05a0e9807f6`) | `MATHEMATICALLY_VERIFIED` |
| 3 | `khoang-cach-diem-mat-phang-nghieng` | [`point-to-inclined-plane-distance.svg`](../../../../frontend/public/assets/library/samples/point-to-inclined-plane-distance.svg) | Curated `03-v4.svg` (`az=-45°, el=15°, scale=12.13`, `aca562bef1a1f69d6bf6f4165b880edf28f1b7e46f6936a6771c5fa19a74ab06`) | `MATHEMATICALLY_VERIFIED` |
| 4 | `goc-nhi-dien-hai-mat-phang` | [`dihedral-angle-between-planes.svg`](../../../../frontend/public/assets/library/samples/dihedral-angle-between-planes.svg) | Exported statically from `templates.tsx#pyramid.dihedral-angle` (`a7563e29242ef98e809f52af5a686e4e6d00ba65b8067c11a1af7a32c3263f50`) | `MATHEMATICALLY_VERIFIED` |
| 5 | `khoang-cach-hai-duong-cheo-nhau` | [`skew-lines-common-perpendicular.svg`](../../../../frontend/public/assets/library/samples/skew-lines-common-perpendicular.svg) | Curated `05-v2.svg` (`f87e4394437c20b85df951cd070d9ac559ef4a24b3d999eb2ed8cf6a66c9c7ea`) | `MATHEMATICALLY_VERIFIED` |
| 6 | `lang-tru-tam-giac-thiet-dien` | [`triangular-prism-plane-section.svg`](../../../../frontend/public/assets/library/samples/triangular-prism-plane-section.svg) | Curated `06-v4.svg` (`924db482da389d07a63b50174944aaa2275be67c25166b73004b74e18f764b5b`) | `MATHEMATICALLY_VERIFIED` |
| 7 | `mat-cau-cat-mat-phang` | [`sphere-secant-plane-intersection.svg`](../../../../frontend/public/assets/library/samples/sphere-secant-plane-intersection.svg) | Exported statically from `templates.tsx#sphere.plane-section` (`af9aedf855d8de730e1cf08e299e5aa34149b3273d479d50fb26ac587fca9c81`) | `MATHEMATICALLY_VERIFIED` |
| 8 | `oxyz-giao-diem-duong-mat` | [`oxyz-line-plane-intersection.svg`](../../../../frontend/public/assets/library/samples/oxyz-line-plane-intersection.svg) | Curated `08-v2.svg` (`9ea9f6dc792e40f96af41aaabd22eda58af69074802b8dece436e04c25243f14`) | `MATHEMATICALLY_VERIFIED` |
| 9 | `mat-phang-tiep-xuc-mat-cau` | [`sphere-tangent-plane-contact.svg`](../../../../frontend/public/assets/library/samples/sphere-tangent-plane-contact.svg) | Curated `09-v2.svg` (`f2dec6cae9353989806092741f6c1ae05ce1d447143d5d040d2ee5eff362625b`) | `MATHEMATICALLY_VERIFIED` |
| 10 | `hinh-non-cat-song-song-day` | [`cone-parallel-base-section.svg`](../../../../frontend/public/assets/library/samples/cone-parallel-base-section.svg) | Exported statically from `templates.tsx#cone.parallel-section` (`02dc281f12ac28d91a56744db82b1bf69e4bd9a20c1bc1540b5f0b8b6f9ba4a0`) | `MATHEMATICALLY_VERIFIED` |
| 11 | `chop-mat-cau-ngoai-tiep` | [`pyramid-circumscribed-sphere.svg`](../../../../frontend/public/assets/library/samples/pyramid-circumscribed-sphere.svg) | Curated `11-v4.svg` (`bf687afe79915e067809cf8f63a9229fea6b9abeb9d7272459801c2467ea4ffb`) | `MATHEMATICALLY_VERIFIED` |

All `11/11` official assets are verified `MATHEMATICALLY_VERIFIED` (`0` incomplete, `0` defects) by [`validate_final_11_release.py`](scripts/validate_final_11_release.py), alongside `8/8` archived historical SVG hashes in [`FINAL_REVIEW_EVIDENCE.json`](FINAL_REVIEW_EVIDENCE.json).
