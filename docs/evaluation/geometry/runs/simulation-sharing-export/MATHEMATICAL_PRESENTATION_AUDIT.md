# Mathematical Presentation Audit Report (`simulation-sharing-export` · Stage I3)

**Scope Boundary:** Strictly presentation-layer & document-export audit (`frontend/src/simulations/domains/geometry/scene3d-semantic-policy.ts`, `frontend/src/utils/simulation-document-export.ts`, `frontend/src/components/SimulationWorkspace.tsx`). Zero modifications to backend kernel/solver (`backend/app/simulation/**`, `backend/app/ai/**`), semantic compiler (`frontend/src/simulations/domains/semantic/**`), or sample fixtures (`frontend/src/data/advanced-geometry-samples.json`). Zero case IDs or labels hardcoded.

---

## Issue 1 — Regular Hexagon Proof Overclaim (`MN ∥ PF, NE ∥ FQ, EP ∥ QM ⇒ thiết diện MNEPFQ là lục giác đều`)

- **Root Cause Found:**
  1. In `inspectPolygonMetricCertification()` / `declaredExactPolygonShape()` ([`scene3d-semantic-policy.ts`](file:///d:/Documents/projects/algo-sim/frontend/src/simulations/domains/geometry/scene3d-semantic-policy.ts)), `"hình lập phương"` was absent from the `"hình vuông"` base recognition regex, causing the cube base `ABCD` in `lap-phuong-thiet-dien-bat-ky` to miss base metric certification.
  2. In `analyzeSectionProofBasis()` (`deriveExactPolygonMathBasis()`), the `!metricCertified` branch only downgraded `n === 4` and `n === 3`, leaving `n >= 5` at `coordinateShape` (`"lục giác đều"`). Meanwhile `allNamed` only populated `metricFacts` for `n === 3` and `n === 4`, so `parts` contained only `parallelPairs`, producing an invalid mathematical implication `parallelPairs ⇒ thiết diện là lục giác đều`.
- **Presentation Fix Implemented:**
  - Added `|\bhình\s+lập\s+phương\b` to `declaredExactPolygonShape()` (requires certified/matching coordinate shape before certifying `"GIVEN"` base).
  - Inside `analyzeSectionProofBasis()`:
    - Added `!metricCertified` downgrade for `n >= 5` to topological nouns (`ngũ giác`, `lục giác`, `đa giác N cạnh`).
    - Added exact arithmetic verification for `n >= 5` when `metricCertified` holds (`allSidesEqual && allAnglesEqual && strictlyConvexSameTurn`), emitting explicit equality & angle facts (`MN = NE = EP = PF = FQ = QM và các góc trong đều bằng 120°`).
    - Added a defensive guard before constructing `summary` so `provenShape` containing `"đều"` for `n >= 5` with `metricFacts.length === 0` always downgrades to its topological polygon noun.
- **Observed Result (`lap-phuong-thiet-dien-bat-ky` live DOM & PDF Page 3):**
  `[Được dựng] Thiết diện (MNEPFQ) — Hình giao của (MNP) với ABCD.A′B′C′D′ · MN ∥ PF, NE ∥ FQ, EP ∥ QM; MN = NE = EP = PF = FQ = QM và các góc trong đều bằng 120° ⇒ thiết diện (MNEPFQ) là lục giác đều`. Uncertified cube base cleanly downgrades to `"lục giác"`.

---

## Issue 2 — Epistemic Provenance Badges & Free Vertex `"Hình chiếu A"` Mislabeling

- **Root Causes Found:**
  1. In `buildStepEntityGroups()`, all non-free objects fell through into `sem.epistemicStatus === "constructed_result" -> "Được suy ra"`, conflating given midpoints `M, N, P` and cube `ABCD.A'B'C'D'` (`origin: "derived"` from `construct_solid`) with deduced intersection points `E, F, Q` and constructed objects `(MNP)`, `MN`, `MNEPFQ`.
  2. In `resolveStudentObjectPresentationCore()`, the `perpWitnessSeg` lookup checked perpendicular witnesses *before* `isSolidVertex`. Lateral cube edges (`AA'`, `BB'`, `CC'`, `DD'`) carry `perpendicular_witness` pointing at base corners `A, B, C, D` (`foot_id`), causing free vertices `A, B, C, D` to render as `"Hình chiếu A — Hình chiếu vuông góc của A' lên (ABCD)"`.
  3. In `SimulationWorkspace.tsx`, `formatGroupItems()` prepended `item.shortLabel:` before `[Đề cho]` whenever `fullTooltip` omitted the exact `shortLabel` substring (observed visually on `"Mặt cầu (I)"` in Stage I PDF testing).
- **Fixes Implemented:**
  - Computed `isFreeSolidVertex = isSolidVertex && obj.origin === "free"` ahead of `perpWitnessSeg`, skipping witness-projection classification for free polyhedron vertices while keeping derived projection points (`origin === "derived"` or explicit `obj.perpendicular_witness`) unchanged as `"Hình chiếu ..."`.
  - Added presentation-only helper `classifyEntityEpistemicBadge` inside `buildStepEntityGroups()` (leaving `classifySceneObjectSemantics()` intact for existing cross-family contracts), classifying:
    - `Hình phụ`: auxiliary non-authoritative or auxiliary roles
    - `Đề cho`: free/given vertices, free-vertex solids/bases, solid wireframe edges, and midpoint/ratio points derived solely from free/given dependencies (`M, N, P`, `ABCD.A'B'C'D'`, `A..D'`)
    - `Được suy ra`: intersections, perpendicular feet/projections, derived centers (`E, F, Q`)
    - `Được dựng`: constructed cutting planes, segments, sections (`(MNP)`, `MN`, `MNEPFQ`)
  - Updated `formatGroupItems()` in `SimulationWorkspace.tsx` to preserve `[badge]` prefix order consistently across all groups.
- **Observed Result:** All cube vertices `A..D'` display `[Đề cho] Đỉnh A..D'`; `M, N, P` and cube display `[Đề cho]`; `E, F, Q` display `[Được suy ra]`; `(MNP), MN, MNEPFQ` display `[Được dựng]`.

---

## Issue 3 — Numeric Quantities Scope (`2√2`, `12√3`, `R=5`, `√41`) Between Workspace & PDF Export

- **Root Cause Found:**
  Kernel-verified `quantity` objects (`canh_MN = 2√2`, `S_td = 12√3`, etc.) are already stored inside `Scene3D` objects/events, intentionally withheld from the interactive Student Study Dock per [`scene3d-student-presentation-policy.ts`](file:///d:/Documents/projects/algo-sim/frontend/src/simulations/domains/geometry/scene3d-student-presentation-policy.ts) to avoid answer spoilers during guided discovery, whereas the Stage C PDF exporter skipped `type: "quantity"` entirely.
- **Fix Implemented:**
  - Exported `extractVerifiedPdfQuantities(scene)` inside [`simulation-document-export.ts`](file:///d:/Documents/projects/algo-sim/frontend/src/utils/simulation-document-export.ts) delegating value formatting to `hienBieuThucDaiLuong()` (`scene3d-model.ts`), blocking `Vec3` leaks, ignoring non-authoritative/witness entries, and omitting internal perpendicularity witness checks (`measure.angle_cos_sq` with value `"0"`).
  - Rendered `"Đại lượng đã xác thực từ mô phỏng"` + explicit scope note (`"Lưu ý phạm vi: Bảng tổng hợp chỉ liệt kê các đại lượng số học đã được nhân hình học chính xác của phiên mô phỏng này xác nhận."`) when verified quantities exist, or `"Phạm vi tài liệu: Phiên mô phỏng này tập trung trình bày dựng hình và quan hệ hình học; không có phép đo số học phát sinh từ đề bài."` when absent.
- **Test Verification:** Verified in [`visual-polish-stages-f-g-h-i.test.tsx`](file:///d:/Documents/projects/algo-sim/frontend/src/components/__tests__/visual-polish-stages-f-g-h-i.test.tsx) (`deriveExactPolygonMathBasis` certified vs uncertified downgrade, `A..D` non-projection titles, 4-way epistemic badges, `2√2`/`12√3` extraction) and live PyMuPDF inspection of `cube-hexagon.pdf` and `short-pyramid.pdf`.
