# Admin UI Polish — Hero Visual Enhancement & Authentication Motion Consistency Review Report

- **Task Slug:** `admin-ui-polish`
- **Giai đoạn hiện tại:** Phase A — Hero Visual Enhancement & Authentication Motion Consistency (bổ sung 3 hình học phụ bất đối xứng cho Landing Hero theo ngôn ngữ Footer, đồng bộ hiệu ứng liên kết Authentication với Footer, chuẩn hóa chuyển tiếp màn hình Authentication không remount/không CLS, giữ nguyên toàn bộ kết quả các vòng trước; dừng tại `V16 = PENDING_OWNER_APPROVAL`)
- **Verified Target Verdicts (chỉ gán khi có bằng chứng đo đạc, video/trace và ảnh chụp thực tế):**
  - `HERO_VISUAL_ENHANCEMENT_COMPLETE`
  - `AUTH_LINK_INTERACTION_CONSISTENCY_VERIFIED`
  - `AUTH_ROUTE_TRANSITION_VERIFIED`
  - `AUTH_LAYOUT_STABILITY_PRESERVED`
  - `FRONTEND_PERFORMANCE_PRESERVED`
  - `DESIGN_PRESERVATION_VERIFIED`
  - `HERO_AUTH_REFINEMENT_READY_FOR_REVIEW`
  - `VISUAL_ACCEPTANCE_PENDING_OWNER_APPROVAL`
  - `GIT_RELEASE_PENDING_OWNER_APPROVAL`
- **Policy & Gate Statuses:**
  - `V16 = PENDING_OWNER_APPROVAL` *(không tự phê duyệt V16, không phát `ADMIN_UI_COMPLETE`, `PRODUCTION_READY` hoặc `BACKEND_PERFORMANCE_COMPLETE`; không chuyển sang Backend Performance)*
  - `LEGACY_EMAIL_VERIFICATION_POLICY_PENDING_OWNER_DECISION`
- **Operational Statuses (giữ nguyên toàn bộ hạng mục hạ tầng thật chưa thực thi trong Phase A):**
  - `LOCAL_DATABASE_MIGRATION_PENDING_OWNER_APPROVAL`
  - `LOCAL_ADMIN_SETUP_PENDING_OWNER_ACTION`
  - `REAL_EMAIL_RUNTIME_RECREATION_AND_SMOKE_PENDING_OWNER_ACTION`
  - `BACKEND_DEPLOYMENT_PENDING`
  - `LIVE_EVALUATION_PENDING_AUTHORIZATION`

*(Kết quả các vòng trước — Icon-only Auth logo, 3-block Register illustration, Footer 3-shape asymmetric composition, Auth CLS root-cause fix, Admin stabilization & functional closure — được bảo toàn nguyên vẹn và đối chiếu qua [`alignment_after_diagnostics.json`](file:///d:/Documents/projects/algo-sim/docs/evaluation/geometry/runs/admin-ui-polish/alignment_after_diagnostics.json), [`final_closure_email_e2e_diagnostics.json`](file:///d:/Documents/projects/algo-sim/docs/evaluation/geometry/runs/admin-ui-polish/final_closure_email_e2e_diagnostics.json) và [`pg_migration_rehearsal_receipt.json`](file:///d:/Documents/projects/algo-sim/docs/evaluation/geometry/runs/admin-ui-polish/pg_migration_rehearsal_receipt.json).)*

---

## 1. Baseline và Trạng Thái Git Trước Triển Khai

| Hạng mục | Trạng thái xác minh thực tế |
|---|---|
| Repository | `d:\Documents\projects\algo-sim` |
| Branch & Lock | `main` (`MERGE_HEAD = False`, `.git/index.lock = False`; không tạo branch, worktree hoặc campaign mới) |
| `HEAD` == `origin/main` | `d482ae988c6fdbdb359c4328dba5210a663a228e` (**0 commit mới**, 0 push, 0 merge, 0 PR, 0 Vercel deploy) |
| Baseline trước vòng này | Frontend `196` files / `2,335` tests PASS · Backend `106` tests PASS · PG16 Bulk Integrity `5/5` PASS · `CACHE_VERSION = 158` · Alembic `c7e3a1f9d2b4` · Auth CLS production `0.0000` (desktop) / `0.0001` (mobile) · `V16 = PENDING_OWNER_APPROVAL` |
| Hash diff `backend/` trước & sau | `79eaea0b7d13511407ad6452b39b7d7ec7aaac787cd5b27b8b79edea6ce7c966` (**bất biến 100% — 0 dòng backend thay đổi**) |
| Tài sản bảo toàn | Không chỉnh sửa `backend/*`, `backend/.env`, `backend/algosim.db`, `algo-sim-db-1`, `algo-sim-backend-1`, `docs/evaluation/geometry/runs/post-merge-cleanup-closure/`, `.superpowers/worktrees/*` hay container phiên khác (`wt3-p13-p2-t6`) |
| Môi trường xem trước cô lập | Vite `http://localhost:3000/` (`200 OK`) · `polish-backend` `http://127.0.0.1:8000/api/health` (`200 OK`, PostgreSQL `c7e3a1f9d2b4`, `ALLOW_LIVE_AI=0`, `EMAIL_ENABLED=false`) · `polish-pg` `admin_polish_db` (`users=15`, `2` thông báo chưa đọc) |

---

## 2. Phạm Vi Thay Đổi Chính Xác

Vòng này chỉ thực hiện **thay đổi thuần frontend** (`0` tệp backend sửa đổi, `0` dependency mới, `0` tệp nguồn mới) trên đúng 3 điểm kỹ thuật được phê duyệt:

1. **Shared Motion Tokens ([`tokens.css`](file:///d:/Documents/projects/algo-sim/frontend/src/styles/tokens.css), [`landing.css`](file:///d:/Documents/projects/algo-sim/frontend/src/components/landing/landing.css)):** Đưa 4 biến chuyển động chuẩn đang dùng ở Landing Footer vào một nguồn duy nhất tại `:root` (`--axo-motion-ease`, `--axo-motion-t-press`, `--axo-motion-t-hover`, `--axo-motion-t-route`) để Landing và Authentication dùng chung đúng một nhịp chuyển động.
2. **Landing Hero Visual Enhancement ([`LandingHeroV14.tsx`](file:///d:/Documents/projects/algo-sim/frontend/src/components/landing/LandingHeroV14.tsx), [`landing.css`](file:///d:/Documents/projects/algo-sim/frontend/src/components/landing/landing.css)):** Bổ sung lớp trang trí tĩnh `.axo-v14-hero-accents` (`aria-hidden="true"`, `pointer-events: none`, `z-index: 0`) ngay trong `.axo-v14-hero-grid`, tái sử dụng trực tiếp 3 SVG sẵn có từ [`GeometricIllustrations.tsx`](file:///d:/Documents/projects/algo-sim/frontend/src/components/GeometricIllustrations.tsx) (`GeoSquarePyramidSvg`, `GeoSmallCubeSvg`, `GeoSphereMeridianSvg`) và hệ biến đường nét `.axo-v14-flank-svg` của Footer ở độ tương phản thấp hơn khối Hero chính (`opacity: 0.78 / 0.72`). Bảo toàn 100% bố cục, nội dung chữ, nút CTA, carousel 3 slide, nút chấm, nút tạm dừng/tiếp tục và chiều cao section Hero.
3. **Authentication Link Interaction Consistency & Route Transition ([`AuthPageView.tsx`](file:///d:/Documents/projects/algo-sim/frontend/src/components/AuthPageView.tsx), [`global.css`](file:///d:/Documents/projects/algo-sim/frontend/src/styles/global.css)):**
   - Đồng bộ toàn bộ 12 vị trí `.btn-text-link` (9 nút liên kết định danh) trong `.auth-standalone-shell` theo đúng cơ chế gạch chân hairline trượt trái-sang-phải (`::after`, `1.5px`, `scaleX(0) → scaleX(1)`, `200ms cubic-bezier(0.22, 1, 0.36, 1)`) và `:active scale(0.985)` (`120ms`) của Landing Footer, giữ màu xanh đặc trưng của Authentication và **không ảnh hưởng** `.btn-text-link` tại `AccountSettingsModal.tsx` hay `AdminWorkspaceView.tsx`.
   - Bổ sung chuyển tiếp vào màn hình chỉ dùng compositor (`@keyframes axoAuthCardEnter`: `opacity: 0 → 1`, `translate3d(0, 7px, 0) → 0`, `200ms cubic-bezier(0.22, 1, 0.36, 1)`) gắn `key={mode}` trên `.auth-card.axo-auth-card-enter` và `.auth-step-panel`, giữ vỏ `.auth-standalone-shell`, nền, logo icon-only và hình minh họa góc dưới-phải đứng yên không nháy.
4. **Unit & Contract Tests ([`landing-hero-visual-lifecycle.test.tsx`](file:///d:/Documents/projects/algo-sim/frontend/src/components/__tests__/landing-hero-visual-lifecycle.test.tsx), [`auth-account-recovery.test.tsx`](file:///d:/Documents/projects/algo-sim/frontend/src/components/auth-account-recovery.test.tsx)):** Bổ sung kiểm định tĩnh cho lớp Hero accents (`aria-hidden`, không animation, không raw hex) và các lớp chuyển động Auth (`.auth-standalone-shell .btn-text-link::after`, `axoAuthCardEnter`, `prefers-reduced-motion`).

---

## 3. Danh Sách Skill Thực Tế Đã Sử Dụng

| Skill / Công cụ | Phát hiện cụ thể | Quyết định thiết kế & triển khai | Bằng chứng kiểm chứng |
|---|---|---|---|
| `using-superpowers` | Thiết lập quy trình đọc quy tắc repo (`AGENTS.md`, `RULES.md`), đối chiếu baseline & freeze trước khi chỉnh mã. | Ghi nhận hash `BACKEND_DIFF_SHA256` trước khi sửa, chụp đủ BEFORE trước khi viết 1 dòng CSS/TSX. | [`hero_auth_before_diagnostics.json`](file:///d:/Documents/projects/algo-sim/docs/evaluation/geometry/runs/admin-ui-polish/hero_auth_before_diagnostics.json) |
| `design-taste-frontend` | Vùng Hero desktop có khoảng trống thị giác rõ ở khe giữa cột chữ (`right: 610px`) và khung dodecahedron (`left: 789px`) cùng dải phải khung chính (`right: 1213px → 1388px`); đặt hình vào đúng khe trên/dưới lệch trục và cánh phải tạo nhịp bất đối xứng hài hòa mà không tranh trọng tâm. | Đặt chóp tứ giác (`86px`) ở khe trên-trái (`left: 44.8%, top: 14px`), khối lập phương nhỏ (`54px`) ở khe dưới dịch vào (`left: 47.6%, bottom: 24px`), mặt cầu (`102px`) làm đối trọng cánh phải (`right: 2.2%, top: 186px`); ẩn dần ở `1024px` (2 hình) và `<=989px` / zoom chật (0 hình). | `hero_after_1920/1440/1366/1280/1024/390.png`, `hero_after_1440_slide2/slide3.png` |
| `impeccable` | Kiểm tra computed styles Footer vs Auth cho thấy Auth `.btn-text-link` dùng `text-decoration: underline` bật tắt tức thì (`0.12s color`) — thô hơn rõ rệt so với đường gạch mảnh `1.5px` quét `scaleX` `200ms` của Footer; và khi chuyển giữa `/login` ↔ `/register` ↔ `/forgot` không có nhịp chuyển tiếp làm card nhảy cứng. | Giữ đúng vật lý chuyển động Footer (`cubic-bezier(0.22, 1, 0.36, 1)`, `200ms` hover/route, `120ms` press), áp lên lớp `.auth-card` có `opacity + translate3d(0, 7px, 0)` nhẹ, giữ vỏ shell & backdrop bất động. | `hero_auth_after_diagnostics.json` (`authLinkParity: true`, `authRouteTransition: true`), [`auth_route_transitions.webm`](file:///d:/Documents/projects/algo-sim/docs/evaluation/geometry/runs/admin-ui-polish/hero_auth_motion/auth_route_transitions.webm) |
| `ui-ux-pro-max` | Tra cứu `--domain ux "reduced motion route transition"` xác nhận: không dùng thuộc tính layout (`top/height/margin`) cho transition, tắt animation khi `prefers-reduced-motion: reduce`, giữ `:focus-visible` rõ nét và tránh animation chạy lại khi người dùng đang gõ hoặc báo lỗi validation. | Chỉ animate `opacity` và `transform: translate3d(...)`, đặt `key={mode}` thay vì remount theo error/state, kiểm định bằng listener `animationstart` (`0` lần kích hoạt khi gõ/toggle/validation). | `reducedMotion: { cardAnimationName: "none", linkTransitionDuration: "1e-05s" }`, `animStartsDuringTypingAndValidation: 0` |
| `ponytail` | Không cần thư viện animation ngoài (Framer Motion / View Transitions polyfill), không tạo tệp SVG mới, không tạo wrapper router mới; phát hiện `AccountSettingsModal` và `AdminWorkspaceView` cũng dùng `.btn-text-link` nên phải scope `.auth-standalone-shell .btn-text-link`. | Tái sử dụng 100% 3 SVG từ `GeometricIllustrations.tsx` (`+0 B` cho module SVG) và CSS `@keyframes` thuần (`+0.04 kB` gzip entry JS). | `accountSettingsLinkUnmodified: true`, `GeometricIllustrations.tsx` giữ nguyên `2,256 B` gzip |
| `playwright` (Chromium) | Phát hiện 2 lỗi tinh vi trong vòng kiểm tra tự động: (1) ở `1366×768 @ 125% zoom` (`1093×614`), chiều cao lưới Hero co còn `414px` khiến hình phụ chạm mép khung showcase; (2) luật WCAG reduced-motion toàn cục đặt `transition-duration: 0.01ms` (`1e-05s`). | Bổ sung media query `(max-width: 1199px) and (max-height: 640px)` ẩn sạch `.axo-v14-hero-accents` ở laptop zoom chật; chạy lại full build + Playwright + video `.webm` + trace `.zip` xác nhận **6/6 contract PASS**. | [`hero_auth_after_diagnostics.json`](file:///d:/Documents/projects/algo-sim/docs/evaluation/geometry/runs/admin-ui-polish/hero_auth_after_diagnostics.json), [`auth_route_transitions_trace.zip`](file:///d:/Documents/projects/algo-sim/docs/evaluation/geometry/runs/admin-ui-polish/hero_auth_motion/auth_route_transitions_trace.zip) |

---

## 4. Kết Quả Kiểm Tra Hiệu Ứng Footer Hiện Tại

Đo trực tiếp `getComputedStyle` trên liên kết `.axo-v14-footer-links a` tại `http://localhost:3000/` trước khi sửa ([`hero_auth_before_diagnostics.json`](file:///d:/Documents/projects/algo-sim/docs/evaluation/geometry/runs/admin-ui-polish/hero_auth_before_diagnostics.json)):

| Thuộc tính CSS | Trạng thái nghỉ (Resting) | Trạng thái di chuột (Hover) | Trạng thái nhấn / bàn phím |
|---|---|---|---|
| `color` | `rgb(49, 48, 46)` (`--axo-sp-ink-soft`) | `rgb(0, 91, 171)` (`--axo-sp-blue-hover`) | Tương tự hover trên `:focus-visible` |
| `text-decoration-line` | `none` | `none` | `none` |
| `transition` (element) | `color 0.2s cubic-bezier(0.22, 1, 0.36, 1), transform 0.12s cubic-bezier(0.22, 1, 0.36, 1)` | Không đổi | `:active` dùng `transform: scale(0.985)` (`120ms`) |
| `::after` gạch chân | `height: 1.5px`, `background: rgb(0, 117, 222)`, `transform: matrix(0, 0, 0, 1, 0, 0)` (`scaleX(0)`), `transform-origin: 0px 0.75px` (`left center`) | `transform: matrix(1, 0, 0, 1, 0, 0)` (`scaleX(1)`) | `:focus-visible::after` mở `scaleX(1)` đồng bộ + focus ring `2px solid rgba(0, 117, 222, 0.25)` |
| `::after` `transition` | `transform 0.2s cubic-bezier(0.22, 1, 0.36, 1)` | `transform 0.2s cubic-bezier(0.22, 1, 0.36, 1)` | Tuân thủ `prefers-reduced-motion: reduce` |

---

## 5. Nguyên Nhân Của Các Điểm Thiếu Đồng Nhất

1. **Liên kết Authentication lệch cơ chế tương tác với Footer:** Lớp `.btn-text-link` trong `global.css` được viết từ giai đoạn trước với `transition: color 0.12s` và bật thẳng `text-decoration: underline` trên `:hover` (không có pseudo-element `::after`, không có đường quét `scaleX` trái-sang-phải, không có phản hồi `:active scale(0.985)` và lệch đường cong easing `cubic-bezier(0.22, 1, 0.36, 1)`). Đồng thời, `.btn-text-link` còn được tái sử dụng trong `AccountSettingsModal.tsx` và `AdminWorkspaceView.tsx`, nên cần scoped rule riêng cho `.auth-standalone-shell .btn-text-link` để đồng bộ Auth mà không gây tác dụng phụ ngoài phạm vi.
2. **Chuyển đổi màn hình Authentication chưa có nhịp chuyển tiếp thẻ:** `AuthPageView.tsx` đổi giữa 6 chế độ (`login`, `register`, `forgot`, `reset`, `verify`, `activate`) ngay trong cùng `<div className="auth-card">` không có `key={mode}` hay animation lớp thẻ, khiến người dùng khi bấm "Đăng ký", "Quên mật khẩu?", "Quay về Đăng nhập" thấy nội dung form thay thế đột ngột như giật khung dù shell bên ngoài ổn định.
3. **Hero chưa chia sẻ ngôn ngữ hình học phụ của Footer:** Sau khi Footer hoàn thiện bộ 3 hình phụ bất đối xứng (`GeoSquarePyramidSvg`, `GeoSmallCubeSvg`, `GeoSphereMeridianSvg`), vùng Hero desktop vẫn để trống hoàn toàn các khoảng không giữa cột nội dung trái và khung 3D chính, tạo cảm giác khoảng chuyển giữa phần đầu trang và phần chân trang chưa nối mạch thị giác.

---

## 6. Hero BEFORE / AFTER

Mọi chiều cao và tọa độ của vùng Hero chính được bảo toàn chính xác đến `0.0px` giữa BEFORE (`hero_auth_before_diagnostics.json`) và AFTER (`hero_auth_after_diagnostics.json`):
- `1920×1080`: `heroHeight = 633.4px`, `gridHeight = 560px`, `showcaseW = 424px` (BEFORE == AFTER).
- `1440×900`: `heroHeight = 601.2px`, `gridHeight = 540px`, `showcaseW = 424px` (BEFORE == AFTER).
- `1366×768`: `heroHeight = 592.2px`, `gridHeight = 540px`, `showcaseW = 424px` (BEFORE == AFTER).
- `1280×720`: `heroHeight = 578.9px`, `gridHeight = 530px`, `showcaseW = 424px` (BEFORE == AFTER).
- `1024×768`: `heroHeight = 542.2px`, `gridHeight = 490px`, `showcaseW = 389.1px` (BEFORE == AFTER).
- `390×844`: `heroHeight = 568.8px`, `gridHeight = 532.8px`, `showcaseW = 300px` (BEFORE == AFTER).

| Viewport / Slide | BEFORE (`screenshots/before_hero_auth/`) | AFTER (`screenshots/after_hero_auth/`) | Kiểm chứng hình học & tương tác |
|---|---|---|---|
| Desktop `1920 × 1080` | [`hero_before_1920.png`](file:///d:/Documents/projects/algo-sim/docs/evaluation/geometry/runs/admin-ui-polish/screenshots/before_hero_auth/hero_before_1920.png) | [`hero_after_1920.png`](file:///d:/Documents/projects/algo-sim/docs/evaluation/geometry/runs/admin-ui-polish/screenshots/after_hero_auth/hero_after_1920.png) | `3` hình phụ bất đối xứng, `0` overlap, `allInsideHero: true` |
| Desktop `1440 × 900` (Slide 1: Dodecahedron) | [`hero_before_1440.png`](file:///d:/Documents/projects/algo-sim/docs/evaluation/geometry/runs/admin-ui-polish/screenshots/before_hero_auth/hero_before_1440.png) | [`hero_after_1440.png`](file:///d:/Documents/projects/algo-sim/docs/evaluation/geometry/runs/admin-ui-polish/screenshots/after_hero_auth/hero_after_1440.png) | `3` hình phụ nhẹ hơn khối chính, `0` overlap |
| Desktop `1440 × 900` (Slide 2: Cylinder Section) | — | [`hero_after_1440_slide2.png`](file:///d:/Documents/projects/algo-sim/docs/evaluation/geometry/runs/admin-ui-polish/screenshots/after_hero_auth/hero_after_1440_slide2.png) | `slide1Overlaps: false`, carousel đổi hình sạch |
| Desktop `1440 × 900` (Slide 3: Dihedral Planes) | — | [`hero_after_1440_slide3.png`](file:///d:/Documents/projects/algo-sim/docs/evaluation/geometry/runs/admin-ui-polish/screenshots/after_hero_auth/hero_after_1440_slide3.png) | `slide2Overlaps: false`, pause/resume PASS |
| Laptop `1366 × 768` | [`hero_before_1366.png`](file:///d:/Documents/projects/algo-sim/docs/evaluation/geometry/runs/admin-ui-polish/screenshots/before_hero_auth/hero_before_1366.png) | [`hero_after_1366.png`](file:///d:/Documents/projects/algo-sim/docs/evaluation/geometry/runs/admin-ui-polish/screenshots/after_hero_auth/hero_after_1366.png) | `3` hình phụ cân đối, `0` overlap |
| Laptop `1280 × 720` | [`hero_before_1280.png`](file:///d:/Documents/projects/algo-sim/docs/evaluation/geometry/runs/admin-ui-polish/screenshots/before_hero_auth/hero_before_1280.png) | [`hero_after_1280.png`](file:///d:/Documents/projects/algo-sim/docs/evaluation/geometry/runs/admin-ui-polish/screenshots/after_hero_auth/hero_after_1280.png) | `3` hình thu gọn (`76 / 48 / 92px`), `0` overlap |
| Tablet Landscape `1024 × 768` | [`hero_before_1024.png`](file:///d:/Documents/projects/algo-sim/docs/evaluation/geometry/runs/admin-ui-polish/screenshots/before_hero_auth/hero_before_1024.png) | [`hero_after_1024.png`](file:///d:/Documents/projects/algo-sim/docs/evaluation/geometry/runs/admin-ui-polish/screenshots/after_hero_auth/hero_after_1024.png) | `2` hình (`64 / 66px`, ẩn khối vuông nhỏ trước), `0` overlap |
| Mobile `390 × 844` | [`hero_before_390.png`](file:///d:/Documents/projects/algo-sim/docs/evaluation/geometry/runs/admin-ui-polish/screenshots/before_hero_auth/hero_before_390.png) | [`hero_after_390.png`](file:///d:/Documents/projects/algo-sim/docs/evaluation/geometry/runs/admin-ui-polish/screenshots/after_hero_auth/hero_after_390.png) | `0` hình phụ, ưu tiên tuyệt đối chữ, CTA và khung chính |

---

## 7. Vị Trí, Kích Thước và Opacity Các SVG Phụ Trong Hero

Tất cả 3 hình phụ đều dùng chung lớp đường nét `.axo-v14-flank-svg` (`edge 0.46`, `hidden 0.34`, `accent 0.70`, `fill 0.50`), không có animation, có `aria-hidden="true"`, `focusable="false"`, `pointer-events: none` và container `opacity` thấp hơn khối Hero chính (`1.00`):

| Hình phụ (tái sử dụng từ `GeometricIllustrations.tsx`) | Vị trí CSS (`>= 1341px`) | `1920 / 1440 / 1366px` | `1280px` (`<=1340px`) | `1024px` (`<=1199px`, `h > 640px`) | `<=989px` / Portrait `<=1080px` / `<=1199px & h<=640px` | Container Opacity |
|---|---|---|---|---|---|---|
| **Chóp tứ giác thiết diện** (`GeoSquarePyramidSvg`, `.is-pyramid`) | `left: 44.8%; top: 14px` *(khe trên giữa chữ & showcase)* | `86 × 82.6px` | `76 × 73.0px` (`left: 45%; top: 12px`) | `64 × 61.5px` (`left: 44.4%; top: 8px`) | Ẩn (`display: none`) | `0.78` |
| **Khối lập phương nhỏ** (`GeoSmallCubeSvg`, `.is-small-cube`) | `left: 47.6%; bottom: 24px` *(khe dưới lệch vào trong)* | `54 × 57.3px` | `48 × 50.9px` (`left: 48.2%; bottom: 22px`) | Ẩn trước (`display: none`) | Ẩn (`display: none`) | `0.72` |
| **Mặt cầu kinh tuyến** (`GeoSphereMeridianSvg`, `.is-sphere`) | `right: 2.2%; top: 186px` *(đối trọng cánh phải)* | `102 × 102.0px` | `92 × 92.0px` (`right: 2%; top: 184px`) | `66 × 66.0px` (`right: 1.2%; top: 184px`) | Ẩn (`display: none`) | `0.78` |

- Phân cấp tương phản và kích thước thực đo tại `1440×900`: **`Hero Showcase (424px, opacity 1.00) >> Sphere (102px, 0.78) > Pyramid (86px, 0.78) > Small Cube (54px, 0.72)`**.
- Tọa độ thực đo tại `1440×900` xác nhận bất đối xứng thật và khoảng thoáng sạch với `copy` (`right: 610px`) & `showcase` (`left: 789.1px, right: 1213.1px`): `pyramid` nằm `[650.5..736.5, 107.6..190.2]`, `smallCube` nằm `[687.9..741.9, 552.3..609.6]`, `sphere` nằm `[1256.6..1358.6, 279.6..381.6]`.

---

## 8. Authentication Link Interaction BEFORE / AFTER

### A. Kiểm kê đầy đủ toàn bộ 12 vị trí `.btn-text-link` (9 ID) trong `AuthPageView.tsx`

| # | Route / Trạng thái | Element ID | Dòng | Nhãn hiển thị | Hành vi đích | Phạm vi đồng bộ |
|---|---|---|---|---|---|---|
| 1 | `/login` | `#btn-login-to-forgot` | L625 | `Quên mật khẩu?` | Chuyển `/forgot` | `.auth-standalone-shell .btn-text-link` |
| 2 | `/login` | `#btn-login-to-register` | L682 | `Đăng ký` | Chuyển `/register` | `.auth-standalone-shell .btn-text-link` |
| 3 | `/register` | `#btn-reg-to-login` | L897 | `Đăng nhập` | Chuyển `/login` | `.auth-standalone-shell .btn-text-link` |
| 4 | `/activate` | `#btn-activate-to-login` | L1108 | `← Quay về Đăng nhập` | Chuyển `/login` | `.auth-standalone-shell .btn-text-link` |
| 5 | `/forgot` (bước xác nhận đã gửi) | `#btn-forgot-to-login` | L1346 | `← Quay về Đăng nhập` | Chuyển `/login` | `.auth-standalone-shell .btn-text-link` |
| 6 | `/forgot` (bước yêu cầu 1) | `#btn-forgot-to-login` | L1450 | `← Quay về Đăng nhập` | Chuyển `/login` | `.auth-standalone-shell .btn-text-link` |
| 7 | `/forgot` (bước yêu cầu 1) | `#btn-forgot-have-token` | L1459 | `Nhập mã khôi phục →` | Chuyển `/reset` | `.auth-standalone-shell .btn-text-link` |
| 8 | `/forgot` (trạng thái lỗi/gửi lại) | `#btn-forgot-to-login` | L1529 | `← Quay về Đăng nhập` | Chuyển `/login` | `.auth-standalone-shell .btn-text-link` |
| 9 | `/forgot` (trạng thái lỗi/gửi lại) | `#btn-forgot-have-token` | L1538 | `Nhập mã khôi phục →` | Chuyển `/reset` | `.auth-standalone-shell .btn-text-link` |
| 10 | `/reset` (liên kết hết hạn) | `#btn-reset-request-new-link` | L1616 | `Yêu cầu liên kết đặt lại mới →` | Chuyển `/forgot` | `.auth-standalone-shell .btn-text-link` |
| 11 | `/reset` (liên kết hết hạn) | `#btn-reset-enter-manual-token` | L1625 | `Hoặc nhập mã khôi phục thủ công` | Mở ô nhập mã thủ công | `.auth-standalone-shell .btn-text-link` |
| 12 | `/reset` (chân form) | `#btn-reset-to-login` | L1770 | `← Quay về Đăng nhập` | Chuyển `/login` | `.auth-standalone-shell .btn-text-link` |

- **Ngoài phạm vi được bảo vệ:** 2 vị trí `.btn-text-link` ngoài Auth (`AccountSettingsModal.tsx:385`, `AdminWorkspaceView.tsx:2981`) **không bị ảnh hưởng** (`accountSettingsLinkUnmodified: true`); toàn bộ nút Primary/Secondary trong Auth giữ nguyên thiết kế hiện tại.

### B. So sánh ảnh & trạng thái BEFORE / AFTER
- **BEFORE:** [`auth_login_before_1440.png`](file:///d:/Documents/projects/algo-sim/docs/evaluation/geometry/runs/admin-ui-polish/screenshots/before_hero_auth/auth_login_before_1440.png) (`text-decoration: underline` tức thì, `::after: none`, `transition: color 0.12s`).
- **AFTER (trạng thái hover thật trên `#btn-login-to-forgot`):** [`auth_link_hover_after_1440.png`](file:///d:/Documents/projects/algo-sim/docs/evaluation/geometry/runs/admin-ui-polish/screenshots/after_hero_auth/auth_link_hover_after_1440.png) (`text-decoration: none`, gạch chân `1.5px` xanh Axo `rgb(0, 117, 222)` trượt trái-sang-phải từ `scaleX(0)` lên `scaleX(1)` trong `200ms cubic-bezier(0.22, 1, 0.36, 1)`, khớp 100% với Footer).

---

## 9. Authentication Route Transition (Bằng Chứng Chuyển Động Thực Tế)

### A. Kiến trúc tách lớp chuyển động
- **Lớp bất động (KHÔNG remount, KHÔNG animation lại):** `.auth-standalone-shell`, nền trắng/chấm tĩnh, `.auth-top-bar` với biểu tượng logo icon-only, và khung `.auth-geo-backdrop` góc dưới-phải (`shellLogoStillSingle: true`).
- **Lớp chuyển tiếp (chỉ khi đổi màn hình hoặc bước):** `<div key={mode} className="auth-card axo-auth-card-enter">` (cả 6 chế độ `login`, `register`, `activate`, `verify`, `forgot`, `reset` + trạng thái `checking`) và `.auth-step-panel`, dùng `@keyframes axoAuthCardEnter` (`opacity: 0 → 1`, `translate3d(0, 7px, 0) → translate3d(0, 0, 0)`, `200ms cubic-bezier(0.22, 1, 0.36, 1)`).

### B. Bằng chứng video & Playwright Trace (không chỉ dựa vào ảnh tĩnh)
- **Video quay thực tế toàn chuỗi tương tác hover + focus + chuyển màn hình (`/login` → `/register` → `/login` → `/forgot` → `/reset` → Back/Forward):** [`auth_route_transitions.webm`](file:///d:/Documents/projects/algo-sim/docs/evaluation/geometry/runs/admin-ui-polish/hero_auth_motion/auth_route_transitions.webm) (`909,729 B` / `888.4 kB`).
- **Playwright Trace đầy đủ (timeline từng frame, DOM snapshot, network, console):** [`auth_route_transitions_trace.zip`](file:///d:/Documents/projects/algo-sim/docs/evaluation/geometry/runs/admin-ui-polish/hero_auth_motion/auth_route_transitions_trace.zip) (`6,882,357 B` / `6.56 MB`).

### C. Kiểm định không remount thừa & ổn định điều hướng (`hero_auth_after_diagnostics.json`)
- **Gõ tài khoản, gõ mật khẩu, bật/tắt hiện mật khẩu và kích hoạt lỗi validation trên `/login`:**
  - `sameCardDomNode: true` (cùng 1 DOM node `.auth-card`, không remount).
  - `animStartsDuringTypingAndValidation: 0` (không chạy lại animation khi gõ, bật mật khẩu hoặc hiện lỗi).
  - `inputValuePreserved: true`, `pwValuePreserved: true` (không mất dữ liệu đang nhập hay mất focus).
  - `apiCallsDuringTyping: 0` (không phát sinh request trùng lặp).
- **Chuyển route qua nút liên kết, Back/Forward trình duyệt và truy cập trực tiếp / Reload:**
  - `Login → Register`: `cardHasEnterClass: true`, `variant: "register"`, `shellLogoStillSingle: true`.
  - `page.goBack()` → `afterGoBackView: true` (về đúng màn hình trước); `page.goForward()` → `afterGoForwardView: true`.
  - Truy cập trực tiếp & tải lại: `/reset: true`, `/verify-email: true`, `/activate: true`, `reloadActivate: true`.

---

## 10. Computed Styles và Motion Parameters

Đối chiếu trực tiếp từ [`hero_auth_after_diagnostics.json`](file:///d:/Documents/projects/algo-sim/docs/evaluation/geometry/runs/admin-ui-polish/hero_auth_after_diagnostics.json):

| Hạng mục / Trạng thái | Footer Link (`.axo-v14-footer-links a`) | Auth Link (`.auth-standalone-shell .btn-text-link`) | Auth Card Transition (`.axo-auth-card-enter`) |
|---|---|---|---|
| `color` (resting → hover) | `rgb(49, 48, 46)` → `rgb(0, 91, 171)` | `rgb(0, 91, 171)` → `rgb(0, 117, 222)` *(giữ màu xanh Auth)* | — |
| `text-decoration-line` | `none` (cả resting & hover) | `none` (cả resting, hover & focus) | — |
| `transition` (element) | `color 0.2s cubic-bezier(0.22, 1, 0.36, 1), transform 0.12s cubic-bezier(0.22, 1, 0.36, 1)` | `color 0.2s cubic-bezier(0.22, 1, 0.36, 1), transform 0.12s cubic-bezier(0.22, 1, 0.36, 1)` | — |
| `::after` height & màu | `1.5px` · `rgb(0, 117, 222)` | `1.5px` · `rgb(0, 117, 222)` | — |
| `::after` `transform` (resting → hover/focus) | `matrix(0,0,0,1,0,0)` → `matrix(1,0,0,1,0,0)` | `matrix(0,0,0,1,0,0)` → `matrix(1,0,0,1,0,0)` | — |
| `::after` `transform-origin` | `0px 0.75px` (`left center`) | `0px 0.75px` (`left center`) | — |
| `::after` `transition` | `transform 0.2s cubic-bezier(0.22, 1, 0.36, 1)` | `transform 0.2s cubic-bezier(0.22, 1, 0.36, 1)` | — |
| `animation` | — | — | `axoAuthCardEnter` · `0.2s` · `cubic-bezier(0.22, 1, 0.36, 1)` · chỉ `opacity` & `translate3d(0, 7px, 0)` |

---

## 11. Responsive Matrix (9 Viewport + Browser Zoom 125% / 150%)

Đo thực tế trên Chromium từ [`hero_auth_after_diagnostics.json`](file:///d:/Documents/projects/algo-sim/docs/evaluation/geometry/runs/admin-ui-polish/hero_auth_after_diagnostics.json):

| Viewport / Zoom | Số hình phụ Hero | Kích thước (`Chóp / Khối nhỏ / Cầu`) | `heroHeight` | `overlapsAnyContent` | `allInsideHero` | `pointerNone` & `ariaHidden` | `docOverflowPx` |
|---|---|---|---|---|---|---|---|
| `1920 × 1080` | `3` | `86 / 54 / 102px` | `633.4px` | `false` | `true` | `true / true` | `0` |
| `1440 × 900` | `3` | `86 / 54 / 102px` | `601.2px` | `false` | `true` | `true / true` | `0` |
| `1366 × 768` | `3` | `86 / 54 / 102px` | `592.2px` | `false` | `true` | `true / true` | `0` |
| `1280 × 720` | `3` | `76 / 48 / 92px` | `578.9px` | `false` | `true` | `true / true` | `0` |
| `1024 × 768` | `2` *(ẩn khối nhỏ)* | `64 / — / 66px` | `542.2px` | `false` | `true` | `true / true` | `0` |
| `768 × 1024` | `0` | — | `703.2px` | `false` | `true` | `true / true` | `0` |
| `390 × 844` | `0` | — | `568.8px` | `false` | `true` | `true / true` | `0` |
| `360 × 800` | `0` | — | `587.4px` | `false` | `true` | `true / true` | `0` |
| `320 × 700` | `0` | — | `562.5px` | `false` | `true` | `true / true` | `0` |
| `1440 @ 125%` (`1152×720`) | `2` | `64 / — / 66px` | `538.9px` | `false` | `true` | `true / true` | `0` |
| `1440 @ 150%` (`960×600`) | `0` | — | `444.0px` | `false` | `true` | `true / true` | `0` |
| `1366 @ 125%` (`1093×614`) | `0` *(ẩn sạch khi `h <= 640px`)* | — | `458.0px` | `false` | `true` | `true / true` | `0` |
| `1366 @ 150%` (`911×512`) | `0` | — | `711.3px` | `false` | `true` | `true / true` | `0` |

- **Hero Carousel (tất cả 3 slide + nút điều khiển):** `slide0 = "dodecahedron"`, `slide1 = "cylinder-section"` (`slide1Overlaps: false`), `slide2 = "dihedral-planes"` (`slide2Overlaps: false`), `pausedAfterManual: "true"`, `pausedAfterResume: "false"`, `pausedAfterPause: "true"` → **`pass: true`**.

---

## 12. Reduced-Motion Verification

Kiểm tra trực tiếp bằng `page.emulateMedia({ reducedMotion: "reduce" })` trên Chromium (`hero_auth_after_diagnostics.json`):

| Thuộc tính đo thực tế | Kết quả khi `prefers-reduced-motion: reduce` | Đánh giá |
|---|---|---|
| `.axo-auth-card-enter` `animationName` | **`"none"`** | Tắt hoàn toàn hiệu ứng trượt/mờ khi chuyển route Auth |
| `.auth-standalone-shell .btn-text-link` `transitionDuration` | **`"1e-05s"`** (`0.01ms` từ quy tắc WCAG global) | Chuyển trạng thái tức thì, không kéo dài animation |
| `.auth-standalone-shell .btn-text-link::after` `transitionDuration` | **`"1e-05s"`** (`0.01ms`) | Gạch chân hiện tức thì khi hover/focus, không trượt |
| Trạng thái `:focus-visible` trên liên kết Auth | Viền focus xanh Axo + `::after scaleX(1)` rõ ràng | Đảm bảo điều hướng bàn phím đầy đủ |
| Hero secondary SVG accents | Tĩnh hoàn toàn ở mọi chế độ (không gắn animation) | Không gây nhiễu thị giác |

---

## 13. CLS BEFORE / AFTER (Đo Trên Production Build `vite preview`)

Đo bằng `PerformanceObserver({ type: "layout-shift", buffered: true })` trên bản build sản xuất `dist/` (`vite preview`), cả tải lạnh lẫn sau chuỗi 4 lượt chuyển màn hình nội bộ (`Login → Register → Login → Forgot → Login`):

| Production Route (`vite preview`) | CLS BEFORE (sau Alignment) | **CLS AFTER (Cold Load)** | **CLS AFTER (Sau 4 chuyển route nội bộ)** | Requests / Transfer AFTER | LCP AFTER |
|---|---|---|---|---|---|
| `/login` (`1440×900`) | `0.0000` | **`0.0000`** | **`0.0000`** | `13` req / `143,745 B` | `640ms` |
| `/register` (`1440×900`) | `0.0000` | **`0.0000`** | **`0.0000`** | `12` req / `143,713 B` | `592ms` |
| `/login` (`390×844`) | `0.0001` | **`0.0001`** | **`0.0001`** | `12` req / `143,713 B` | `704ms` |
| `/` Landing (`1440×900`) | `0.0021` | **`0.0009`** | **`0.0009`** | `16` req / `893,525 B` | `372ms` |

- **Kết luận CLS:** Chuyển tiếp route mới dùng 100% `opacity` + `translate3d`, phát sinh đúng **`0.0000`** layout shift bổ sung trên cả tải lạnh lẫn điều hướng nội bộ; Landing Hero accents là `position: absolute` nên CLS thậm chí giữ ở **`0.0009`** (rất sâu dưới ngưỡng `0.1`).

---

## 14. Bundle Size BEFORE / AFTER

Đối chiếu trực tiếp output `vite build` (`v6.4.3`, build sau hoàn tất trong **`4.76s`**):

| Chunk / Module | BEFORE (sau Visual Alignment) | AFTER (Hero + Auth Motion) | Chênh lệch thực tế |
|---|---|---|---|
| `GeometricIllustrations.tsx` (raw / gzip lv9) | `9,888 B` / `2,256 B` (`2.20 kB`) | `9,888 B` / **`2,256 B`** | **`0 B`** *(tái sử dụng 100%)* |
| Entry `index.js` | `484.80 kB` │ gzip `142.61 kB` | `485.21 kB` │ gzip **`142.65 kB`** | **`+0.04 kB` gzip** (`+410 B` raw) |
| Entry `index.css` | `61.52 kB` │ gzip `10.68 kB` | `62.80 kB` │ gzip **`10.91 kB`** | **`+0.23 kB` gzip** (4 motion tokens + Hero accent CSS) |
| `load-app-styles.css` (lazy) | `390.48 kB` │ gzip `61.95 kB` | `392.37 kB` │ gzip **`62.30 kB`** | **`+0.35 kB` gzip** (scoped Auth link sweep + card keyframe) |
| `AuthPageView.js` (lazy) | `38.84 kB` │ gzip `7.81 kB` | `39.01 kB` │ gzip **`7.84 kB`** | **`+0.03 kB` gzip** (`key={mode}` + class) |
| `AdminWorkspaceView.js` (lazy) | `172.46 kB` │ gzip `39.85 kB` | `172.46 kB` │ gzip **`39.85 kB`** | **`0.00 kB`** |
| `vendor-three.js` (isolated) | `568.24 kB` │ gzip `143.15 kB` | `568.24 kB` │ gzip **`143.15 kB`** | **`0.00 kB`** |
| `geometry-samples-public.js` (isolated) | `543.42 kB` │ gzip `57.27 kB` | `543.42 kB` │ gzip **`57.27 kB`** | **`0.00 kB`** |
| `SimulationWorkspace.js` (isolated) | `868.51 kB` │ gzip `266.04 kB` | `868.51 kB` │ gzip **`266.04 kB`** | **`0.00 kB`** |

- `bundle-isolation.test.ts`: **PASS** (Landing và Authentication không kéo bất kỳ chunk WebGL/Three.js nào).

---

## 15. Design Preservation Evidence

Đối chiếu bằng ảnh chụp thật và kiểm định tự động (`designPreservation: true`, `0` lỗi console/page):

| Bề mặt bảo toàn | Bằng chứng ảnh chụp (`screenshots/after_hero_auth/`) | Trạng thái xác minh |
|---|---|---|
| **Landing Footer** (3 hình phụ bất đối xứng + khối lập phương chính `168px` + 3-zone bar) | [`preserve_footer_1440.png`](file:///d:/Documents/projects/algo-sim/docs/evaluation/geometry/runs/admin-ui-polish/screenshots/after_hero_auth/preserve_footer_1440.png) | Giữ nguyên 100%, không đổi vị trí hay hiệu ứng link Footer |
| **Workspace** (`/app` + Sidebar không gian học tập) | [`preserve_workspace_1440.png`](file:///d:/Documents/projects/algo-sim/docs/evaluation/geometry/runs/admin-ui-polish/screenshots/after_hero_auth/preserve_workspace_1440.png) | Sidebar, canvas/chào mừng và điều hướng nguyên vẹn |
| **Admin Tổng quan** (`/admin`) | [`preserve_admin_overview_1440.png`](file:///d:/Documents/projects/algo-sim/docs/evaluation/geometry/runs/admin-ui-polish/screenshots/after_hero_auth/preserve_admin_overview_1440.png) | 4 thẻ thống kê (`15` tài khoản, `2` chờ duyệt, `CSDL sẵn sàng`), bảng chờ duyệt nguyên vẹn |
| **Admin Tài khoản** | [`preserve_admin_accounts_1440.png`](file:///d:/Documents/projects/algo-sim/docs/evaluation/geometry/runs/admin-ui-polish/screenshots/after_hero_auth/preserve_admin_accounts_1440.png) | Checkbox, Bộ lọc, tìm kiếm, badge xác minh email, phân trang `1–10 / 15` nguyên vẹn |
| **Admin Chuông thông báo** | [`preserve_admin_notif_1440.png`](file:///d:/Documents/projects/algo-sim/docs/evaluation/geometry/runs/admin-ui-polish/screenshots/after_hero_auth/preserve_admin_notif_1440.png) | Dòng chưa đọc giữ nguyên nền trắng trung tính `rgb(255, 255, 255)` + chấm xanh `7px` (`adminUnreadBg`, `adminUnreadDotW: 7`) |
| **Cài đặt tài khoản** (`AccountSettingsModal`) | [`preserve_account_settings_1440.png`](file:///d:/Documents/projects/algo-sim/docs/evaluation/geometry/runs/admin-ui-polish/screenshots/after_hero_auth/preserve_account_settings_1440.png) | Mở mượt từ `#sb-user-account-btn → #btn-sb-acc-profile`; `.btn-text-link` bên trong modal **không bị ảnh hưởng** (`accountSettingsLinkUnmodified: true`) |

---

## 16. Regression Results & Acceptance Gates (`H01–H05`, `A01–A05`, `P01–P02`, `R01–R04`, `V16`)

### A. Kết quả bộ kiểm thử (chạy lại đầy đủ sau chỉnh sửa cuối cùng)
- **TypeScript (`tsc -b`):** Exit `0` (**0 lỗi**).
- **Production Build (`vite build`):** **PASS** trong **`4.76s`**.
- **Full Frontend Vitest (`npx vitest run --testTimeout=15000`):** **`196/196` test files PASS**, **`2,335/2,335` tests PASS**, **`0` failed** (`118.01s`), bao gồm:
  - [`landing-hero-visual-lifecycle.test.tsx`](file:///d:/Documents/projects/algo-sim/frontend/src/components/__tests__/landing-hero-visual-lifecycle.test.tsx), [`landing-minimal-restructure.test.tsx`](file:///d:/Documents/projects/algo-sim/frontend/src/components/__tests__/landing-minimal-restructure.test.tsx), [`landing-footer-layout.test.tsx`](file:///d:/Documents/projects/algo-sim/frontend/src/components/__tests__/landing-footer-layout.test.tsx)
  - [`auth-account-recovery.test.tsx`](file:///d:/Documents/projects/algo-sim/frontend/src/components/auth-account-recovery.test.tsx), [`bundle-isolation.test.ts`](file:///d:/Documents/projects/algo-sim/frontend/src/components/__tests__/bundle-isolation.test.ts), [`class-coverage.test.ts`](file:///d:/Documents/projects/algo-sim/frontend/src/styles/class-coverage.test.ts), [`admin-functional-refinement.test.tsx`](file:///d:/Documents/projects/algo-sim/frontend/src/components/admin-functional-refinement.test.tsx).
  *(Số lượng test giữ nguyên `196 files / 2,335 tests` do các assertion mới cho Hero accents và Auth motion được bổ sung trực tiếp vào 2 test case hiện có trong `landing-hero-visual-lifecycle.test.tsx` và `auth-account-recovery.test.tsx`.)*
- **Playwright End-to-End & Motion Verification:** **`overallPass: true` (`6/6` contracts PASS)**, `consoleErrors: []`, `pageErrors: []`.
- **Bảo toàn kết quả Backend & PostgreSQL (đã chứng minh `BACKEND_DIFF_SHA256 = 79eaea0b7d13511407ad6452b39b7d7ec7aaac787cd5b27b8b79edea6ce7c966` không đổi 1 byte nào so với vòng trước):**
  - Pytest (`-k "not postgres"`): **`106/106` PASS** · PG16 Migration Rehearsal `c7e3a1f9d2b4`: **PASS** ([`pg_migration_rehearsal_receipt.json`](file:///d:/Documents/projects/algo-sim/docs/evaluation/geometry/runs/admin-ui-polish/pg_migration_rehearsal_receipt.json)) · PG16 Bulk Integrity: **`5/5` PASS** · Suite B Offline Email E2E: **`overallPass: true`** ([`final_closure_email_e2e_diagnostics.json`](file:///d:/Documents/projects/algo-sim/docs/evaluation/geometry/runs/admin-ui-polish/final_closure_email_e2e_diagnostics.json)) · Runtime Provenance: [`runtime_provenance_receipt.json`](file:///d:/Documents/projects/algo-sim/docs/evaluation/geometry/runs/admin-ui-polish/runtime_provenance_receipt.json).

### B. Bảng Acceptance Gates

| Gate | Điều kiện nghiệm thu | Trạng thái | Bằng chứng xác minh |
|---|---|---|---|
| **H01** | Bảo toàn cấu trúc Hero hiện tại | **PASS** | `heroHeight`, `gridHeight`, `showcaseW` trùng khớp `0.0px` giữa `hero_auth_before_diagnostics.json` và `hero_auth_after_diagnostics.json` trên mọi viewport |
| **H02** | Hình học phụ đúng phong cách và bố cục bất đối xứng | **PASS** | Tái sử dụng 3 SVG từ `GeometricIllustrations.tsx` (`86 / 54 / 102px`, `opacity 0.78 / 0.72`), bất đối xứng khe trên-trái / dưới-vào / cánh phải (`hero_after_1920/1440/1366/1280/1024.png`) |
| **H03** | Không chồng lấn nội dung trên mọi viewport | **PASS** | `overlapsAnyContent: false`, `allInsideHero: true`, `docOverflowPx: 0` trên cả **9/9 viewport + 4/4 cấu hình zoom 125%/150%** (`1366@125%` ẩn sạch `0` hình) |
| **H04** | Carousel và CTA hoạt động nguyên vẹn | **PASS** | `heroCarousel.pass: true` (3 slide `dodecahedron` / `cylinder-section` / `dihedral-planes`, `slide1Overlaps/slide2Overlaps: false`, pause/resume PASS; `hero_after_1440_slide2/slide3.png`) |
| **H05** | Không thêm dependency hoặc WebGL | **PASS** | `0` dependency mới, `0` WebGL, `bundle-isolation.test.ts` PASS, `vendor-three` không đổi `0.00 kB` |
| **A01** | Kiểm kê toàn bộ liên kết Authentication | **PASS** | Liệt kê đầy đủ `12` vị trí `.btn-text-link` (`9` ID) trên `/login`, `/register`, `/activate`, `/forgot`, `/reset` tại Mục 8A |
| **A02** | Hiệu ứng liên kết đồng nhất với Footer | **PASS** | `authLinkParity: true` — computed `transition`, `::after` `1.5px`, `rgb(0, 117, 222)`, `scaleX(0→1)` từ `left center`, `0.2s cubic-bezier(0.22,1,0.36,1)` khớp 100% Footer (`auth_link_hover_after_1440.png`) |
| **A03** | Chuyển tiếp giữa các màn hình nhất quán | **PASS** | `authRouteTransition: true`, `axoAuthCardEnter` `0.2s cubic-bezier(0.22,1,0.36,1)` trên cả 6 route + Back/Forward + direct/reload; bằng chứng động tại [`auth_route_transitions.webm`](file:///d:/Documents/projects/algo-sim/docs/evaluation/geometry/runs/admin-ui-polish/hero_auth_motion/auth_route_transitions.webm) & [`auth_route_transitions_trace.zip`](file:///d:/Documents/projects/algo-sim/docs/evaluation/geometry/runs/admin-ui-polish/hero_auth_motion/auth_route_transitions_trace.zip) |
| **A04** | Không mất dữ liệu form hoặc phát sinh remount không cần thiết | **PASS** | `sameCardDomNode: true`, `animStartsDuringTypingAndValidation: 0`, `inputValuePreserved: true`, `pwValuePreserved: true`, `apiCallsDuringTyping: 0` |
| **A05** | Keyboard, focus-visible và reduced motion hoạt động | **PASS** | `authRegisterFocused.afterTransform: matrix(1,0,0,1,0,0)`; `reducedMotion: { cardAnimationName: "none", linkTransitionDuration: "1e-05s", linkAfterTransitionDuration: "1e-05s" }` |
| **P01** | Authentication CLS được bảo toàn trong phạm vi sai số đo | **PASS** | Production `vite preview`: `/login 1440` `0.0000` (cold & afterNav), `/register 1440` `0.0000`, `/login 390` `0.0001`, `/` `0.0009` |
| **P02** | Bundle isolation và frontend performance được bảo toàn | **PASS** | `index.js` `+0.04 kB` gzip, `index.css` `+0.23 kB` gzip, `GeometricIllustrations.tsx` `+0 B`, `vendor-three` / `SimulationWorkspace` `+0 B`, `vite build` `4.76s` |
| **R01** | Không có regression ngoài phạm vi | **PASS** | `designPreservation: true` — Footer, Workspace, Admin Overview/Accounts/Notifications (unread nền trắng + dot `7px`), Account Settings (`accountSettingsLinkUnmodified: true`) |
| **R02** | Không phát sinh thay đổi backend mới | **PASS** | `BACKEND_DIFF_SHA256 = 79eaea0b7d13511407ad6452b39b7d7ec7aaac787cd5b27b8b79edea6ce7c966` bất biến tuyệt đối |
| **R03** | Freeze governance được đối soát trung thực | **PASS** | `lock_cache_identity.py --verify` PASS (`CACHE_VERSION 158`), `current tree_hash` bất biến so với trước vòng này, `PROTECTED_PREFIX_HITS = []` |
| **R04** | Build và regression tests PASS | **PASS** | `tsc -b` exit `0`, `vite build` `4.76s`, `196/196` Vitest (`2,335/2,335` tests PASS), Playwright `6/6` contracts PASS |
| **V16** | **Owner visual approval** | **`PENDING_OWNER_APPROVAL`** | Dừng tại Owner Review trực tiếp trên `http://localhost:3000/` và video/trace |

---

## 17. Freeze Governance

- [`lock_cache_identity.py --verify`](file:///d:/Documents/projects/algo-sim/backend/scripts/lock_cache_identity.py): **PASS** (`Khoá khớp · CACHE_VERSION 158 · môi trường f9df4bf0c8bd458a…`, chạy qua `backend/.venv`, exit `0`).
- [`freeze_evaluation_candidate.py --verify`](file:///d:/Documents/projects/algo-sim/backend/scripts/freeze_evaluation_candidate.py):
  - `frozen tree_hash`: `e332983ec2e7858c50499b8eee58f17646f5be207dae029c08800abdbf66dcf8` (`130` files).
  - `current tree_hash`: `a3ff6715c1d3ab0f091e51f4a461fae05caafd6964017b985c83d023dc7cdb85` (`130` files) — **giống hệt byte-for-byte so với trước vòng Hero/Auth Motion**, xác nhận vòng này gây **`0` sai khác mới** trong `MEASURED_SYSTEM_PATHS`.
  - Sai khác giữa `current` và `frozen` là sai khác đã tồn tại từ các vòng trước trên 5 tệp tài khoản/persistence chưa phát hành (`backend/app/accounts/*` và `backend/app/persistence/classroom_models.py`); **`CORE_EVALUATION_PROTECTED_PREFIXES` (`PROTECTED_PREFIX_HITS = []`) nguyên vẹn 100%**.
  - Không chỉnh manifest thủ công và không đăng ký research candidate mới trước bước phát hành được Owner phê duyệt.

---

## 18. Danh Sách Tệp Thay Đổi Trong Vòng Này

### A. Tệp mã nguồn & kiểm thử chỉnh sửa riêng trong vòng Hero Visual Enhancement & Authentication Motion Consistency (7 tệp thuần Frontend — `0` tệp Backend)
1. [`frontend/src/styles/tokens.css`](file:///d:/Documents/projects/algo-sim/frontend/src/styles/tokens.css) — 4 biến motion chuẩn dùng chung (`--axo-motion-ease`, `--axo-motion-t-press`, `--axo-motion-t-hover`, `--axo-motion-t-route`).
2. [`frontend/src/components/landing/LandingHeroV14.tsx`](file:///d:/Documents/projects/algo-sim/frontend/src/components/landing/LandingHeroV14.tsx) — bổ sung `.axo-v14-hero-accents` tái sử dụng `GeoSquarePyramidSvg`, `GeoSmallCubeSvg`, `GeoSphereMeridianSvg`.
3. [`frontend/src/components/landing/landing.css`](file:///d:/Documents/projects/algo-sim/frontend/src/components/landing/landing.css) — nối biến chuyển động Landing sang token chuẩn; thêm bố cục & breakpoint responsive/zoom cho 3 hình phụ Hero.
4. [`frontend/src/components/AuthPageView.tsx`](file:///d:/Documents/projects/algo-sim/frontend/src/components/AuthPageView.tsx) — thêm `key={mode}` (và `${mode}-checking`) + lớp `axo-auth-card-enter` trên `.auth-card` cho toàn bộ 6 chế độ Auth.
5. [`frontend/src/styles/global.css`](file:///d:/Documents/projects/algo-sim/frontend/src/styles/global.css) — thêm `@keyframes axoAuthCardEnter`, đồng bộ hiệu ứng liên kết `.auth-standalone-shell .btn-text-link` theo Footer, cập nhật `@media (prefers-reduced-motion: reduce)`.
6. [`frontend/src/components/__tests__/landing-hero-visual-lifecycle.test.tsx`](file:///d:/Documents/projects/algo-sim/frontend/src/components/__tests__/landing-hero-visual-lifecycle.test.tsx) — bổ sung kiểm định Hero accents (`aria-hidden`, không animation, không raw hex).
7. [`frontend/src/components/auth-account-recovery.test.tsx`](file:///d:/Documents/projects/algo-sim/frontend/src/components/auth-account-recovery.test.tsx) — bổ sung kiểm định đồng bộ link sweep và `axoAuthCardEnter` / `prefers-reduced-motion`.

### B. Artifact bằng chứng mới của vòng này trong [`docs/evaluation/geometry/runs/admin-ui-polish/`](file:///d:/Documents/projects/algo-sim/docs/evaluation/geometry/runs/admin-ui-polish)
- [`hero_auth_before_diagnostics.json`](file:///d:/Documents/projects/algo-sim/docs/evaluation/geometry/runs/admin-ui-polish/hero_auth_before_diagnostics.json) và [`screenshots/before_hero_auth/`](file:///d:/Documents/projects/algo-sim/docs/evaluation/geometry/runs/admin-ui-polish/screenshots/before_hero_auth) (`7` ảnh BEFORE).
- [`hero_auth_after_diagnostics.json`](file:///d:/Documents/projects/algo-sim/docs/evaluation/geometry/runs/admin-ui-polish/hero_auth_after_diagnostics.json) và [`screenshots/after_hero_auth/`](file:///d:/Documents/projects/algo-sim/docs/evaluation/geometry/runs/admin-ui-polish/screenshots/after_hero_auth) (`15` ảnh AFTER gồm Hero 6 viewport + Slide 2/3, Auth hover và 6 bề mặt Design Preservation).
- [`hero_auth_motion/auth_route_transitions.webm`](file:///d:/Documents/projects/algo-sim/docs/evaluation/geometry/runs/admin-ui-polish/hero_auth_motion/auth_route_transitions.webm) (`909,729 B`) và [`hero_auth_motion/auth_route_transitions_trace.zip`](file:///d:/Documents/projects/algo-sim/docs/evaluation/geometry/runs/admin-ui-polish/hero_auth_motion/auth_route_transitions_trace.zip) (`6,882,357 B`).
- Báo cáo cập nhật này: [`VISUAL_POLISH_REVIEW_REPORT.md`](file:///d:/Documents/projects/algo-sim/docs/evaluation/geometry/runs/admin-ui-polish/VISUAL_POLISH_REVIEW_REPORT.md).

*(Toàn bộ working tree tích lũy của `admin-ui-polish`: `32` tệp đã track sửa đổi gồm `7` tệp backend từ các vòng trước, `1` tệp `docs/CODE_INDEX.md`, `24` tệp frontend + `4` tệp mới chưa track + các thư mục artifact run; chưa stage/commit.)*

---

## 19. Các Vấn Đề Còn Tồn Đọng (Chờ Phê Duyệt Owner / Phase B & C)

1. **`V16 = PENDING_OWNER_APPROVAL`** — chờ Owner kiểm tra trực tiếp trên `http://localhost:3000/` và xác nhận cảm giác thị giác/chuyển động.
2. **`LEGACY_EMAIL_VERIFICATION_POLICY_PENDING_OWNER_DECISION`** — giữ nguyên chính sách chờ Owner quyết định cho nhóm tài khoản cũ trước khi bật hard-block xác minh email cùng Resend thật.
3. **`GIT_RELEASE_PENDING_OWNER_APPROVAL`** — chưa commit, chưa merge, chưa push `origin/main`, chưa đăng ký Integrated Research Candidate và chưa deploy Vercel.
4. **5 Operational Statuses giữ nguyên chờ Phase C:**
   - `LOCAL_DATABASE_MIGRATION_PENDING_OWNER_APPROVAL`
   - `LOCAL_ADMIN_SETUP_PENDING_OWNER_ACTION`
   - `REAL_EMAIL_RUNTIME_RECREATION_AND_SMOKE_PENDING_OWNER_ACTION`
   - `BACKEND_DEPLOYMENT_PENDING`
   - `LIVE_EVALUATION_PENDING_AUTHORIZATION`
5. **Thứ tự phát hành & rollback khi được duyệt:** Thực hiện Backend/DB migration (`c7e3a1f9d2b4` + backup `pg_dump -Fc` + preflight) trước khi push Frontend kích hoạt Vercel deploy; rollback tiến tới bằng `git revert` + `alembic downgrade b6d2f0a8c4e1` nếu cần. Không chuyển sang Backend Performance trong nhiệm vụ này.

---

## 20. Trạng Thái Git và Preview Cuối Cùng (URL Nghiệm Thu Cho Owner)

- **Git State:** Branch `main`, `HEAD == origin/main == d482ae988c6fdbdb359c4328dba5210a663a228e`, `MERGE_HEAD = False`, `.git/index.lock = False`, **0 commit / 0 push / 0 merge / 0 deploy**.
- **Runtime Preview Health (đã xác minh HTTP `200` trước khi bàn giao):**
  - Frontend Vite dev server (cổng duy nhất, không mở cổng mới): **`http://localhost:3000/`** → `HTTP 200 OK`
  - Backend preview cô lập (`polish-backend` + `polish-pg`, không đụng container/CSDL thật của Owner): **`http://127.0.0.1:8000/api/health`** → `HTTP 200 OK` (`c7e3a1f9d2b4`, `users=15`, giữ nguyên tài khoản/mật khẩu preview hiện tại)
- **Các URL nghiệm thu trực tiếp cho Owner:**
  - Landing Hero & Footer: `http://localhost:3000/` *(kiểm tra 3 hình phụ bất đối xứng ở Hero trên `1920/1440/1366/1280`, thu về `1024` còn 2 hình, về mobile `390` còn 0 hình; bấm thử 3 slide + nút tạm dừng/tiếp tục; cuộn xuống Footer đối chiếu ngôn ngữ hình học và hiệu ứng gạch chân liên kết)*
  - Đăng nhập: `http://localhost:3000/login` *(di chuột và Tab bàn phím lên `Quên mật khẩu?` và `Đăng ký` để đối chiếu gạch chân quét mượt giống Footer; gõ thử text + bật/tắt mật khẩu xác nhận không giật/không mất focus)*
  - Đăng ký: `http://localhost:3000/register` *(bấm qua lại giữa `/login` ↔ `/register` quan sát thẻ form chuyển tiếp nhẹ `200ms` trong khi logo icon-only và hình minh họa nền đứng yên)*
  - Khôi phục, đặt lại, xác minh & kích hoạt: `http://localhost:3000/forgot`, `http://localhost:3000/reset`, `http://localhost:3000/verify-email`, `http://localhost:3000/activate` *(kiểm tra các liên kết chuyển màn hình, Back/Forward trình duyệt và tải lại trang)*
  - Admin bảo toàn: `http://localhost:3000/admin` *(đối chiếu Tổng quan, Tài khoản, Chuông thông báo nền trắng + chấm xanh `7px` và Cài đặt tài khoản)*
