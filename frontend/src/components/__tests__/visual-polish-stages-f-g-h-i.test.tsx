import { readFileSync } from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";
import esbuild from "esbuild";
import { PDFDocument } from "pdf-lib";
import { chromium } from "playwright";
import { renderToString } from "react-dom/server";
import { afterEach, describe, expect, it, vi } from "vitest";
import rawAdvancedSamplesFile from "../../data/advanced-geometry-samples.json";
import { publicCatalog } from "../../data/offline-catalog";
import { registerAllSimulations } from "../../simulations";
import type { ExactVec3, Scene3D } from "../../simulations/domains/geometry/scene3d-model";
import {
  buildStepEntityGroups,
  classifyExactPolygonShape,
  deriveExactPolygonMathBasis,
  resolveStudentObjectPresentation,
} from "../../simulations/domains/geometry/scene3d-semantic-policy";
import { useAuthStore } from "../../state/auth";
import { buildUnifiedProblemList, useAppStore } from "../../state/store";
import {
  buildSimulationPdfBytes,
  deduplicateStepEvidence,
  extractVerifiedPdfQuantities,
} from "../../utils/simulation-document-export";
import {
  AxoErrorExperience,
} from "../AxoErrorExperience";
import { AxoViewerRecoverySurface, AxoWorkspaceV62, SimulationWorkspace } from "../SimulationWorkspace";
import { ToastContainer, useToastStore } from "../TopNav";

registerAllSimulations();

const __filename = fileURLToPath(import.meta.url);
const __dirname = path.dirname(__filename);
const frontendDir = path.resolve(__dirname, "../../..");
const fontsDir = path.join(frontendDir, "public/fonts");

const TINY_PNG_BYTES = Uint8Array.from(
  Buffer.from(
    "iVBORw0KGgoAAAANSUhEUgAAAAIAAAACCAIAAAD91JpzAAAADklEQVQI12P4z8BQDwAEgAF/QualIQAAAABJRU5ErkJggg==",
    "base64",
  ),
);

function readFontBuffers(): { regular: ArrayBuffer; bold: ArrayBuffer } {
  const regBuf = readFileSync(path.join(fontsDir, "DejaVuSans.ttf"));
  const boldBuf = readFileSync(path.join(fontsDir, "DejaVuSans-Bold.ttf"));
  return {
    regular: regBuf.buffer.slice(regBuf.byteOffset, regBuf.byteOffset + regBuf.byteLength),
    bold: boldBuf.buffer.slice(boldBuf.byteOffset, boldBuf.byteOffset + boldBuf.byteLength),
  };
}

interface AdvSampleEntry {
  id: string;
  title?: string;
  envelope: {
    description?: string;
    problem_statement?: string;
    scene3d?: Scene3D;
    simulation?: { scene3d?: Scene3D };
  };
}

const ADV_SAMPLES = (rawAdvancedSamplesFile as unknown as { samples: AdvSampleEntry[] }).samples;

describe("Stages F–I · Visual Polish, Toast Lifecycle, PDF Export & Math Presentation Audit", () => {
  afterEach(() => {
    vi.useRealTimers();
    useToastStore.getState().clearToasts();
    useAppStore.getState().reset();
    useAppStore.setState({
      active: null,
      activeSampleId: null,
      activeHistoryId: null,
      workspaceTabs: [],
      activeTabId: null,
      unsupported: null,
      loadingSampleId: null,
      analyzing: false,
      analysisError: null,
      sampleLoadError: null,
    });
    Object.assign(useAppStore.getInitialState(), useAppStore.getState());
    useAuthStore.setState({ user: null, resolved: true });
    Object.assign(useAuthStore.getInitialState(), useAuthStore.getState());
  });

  it("Stages M–O: enforces compact 2-icon Action Bar (30px desktop / 40px mobile), removes Quick-preview & UI export triggers, and exposes Toolbar Study Dock & Bottom Sheet", () => {
    const globalCss = readFileSync(path.join(frontendDir, "src/styles/global.css"), "utf8");
    expect(globalCss).toContain("height: 30px;");
    expect(globalCss).toContain("@media (pointer: coarse), (max-width: 768px)");
    expect(globalCss).toContain("height: 40px;");
    expect(globalCss).not.toContain(".ws-info-preview-excerpt-wrap");
    expect(globalCss).toContain(".study-dock.is-sheet-mode");
    expect(globalCss).toContain(".canvas-mobile-prob-badge");

    const cubeEntry = ADV_SAMPLES.find((s) => s.id === "lap-phuong-thiet-dien-bat-ky")!;
    const cubeScene = cubeEntry.envelope.simulation?.scene3d ?? cubeEntry.envelope.scene3d!;
    useAuthStore.setState({ user: null, resolved: true });
    useAppStore.getState().reset();
    useAppStore.getState().openSampleById("lap-phuong-thiet-dien-bat-ky");
    Object.assign(useAppStore.getInitialState(), useAppStore.getState());
    Object.assign(useAuthStore.getInitialState(), useAuthStore.getState());

    const wsHtml = renderToString(
      <AxoWorkspaceV62
        scene={cubeScene}
        de={cubeEntry.envelope.problem_statement ?? cubeEntry.envelope.description ?? ""}
        deSource="catalog"
        tieuDe={cubeEntry.title ?? "Hình lập phương"}
        initialDockCollapsed={true}
      />,
    );
    expect(wsHtml).toContain('id="ws-sim-action-bar"');
    expect(wsHtml).toContain('id="btn-sim-more"');
    expect(wsHtml).toContain('id="btn-sim-share"');
    expect(wsHtml).not.toContain('id="btn-sim-info"');
    expect(wsHtml).not.toContain('id="btn-tb-study-dock"');
    expect(wsHtml).toContain('id="canvas-mobile-prob-badge"');
    const wsSrc = readFileSync(path.join(frontendDir, "src/components/SimulationWorkspace.tsx"), "utf8");
    expect(wsSrc).toContain('id="btn-ws-manage-study-info"');
    expect(wsSrc).not.toContain("Xuất ảnh PNG (bước hiện tại)");
    expect(wsSrc).not.toContain("PREVIEW_STEP_LIMIT");
  });

  it("Stage G: AxoErrorExperience and AxoViewerRecoverySurface enforce Light Mode copy, compact 40x40 icon, and retry rules", () => {
    const html = renderToString(
      <AxoErrorExperience
        kind="render_failure"
        onBack={() => {}}
        onGoHome={() => {}}
        onOpenLibrary={() => {}}
        onSecondaryRetry={() => {}}
      />,
    );
    expect(html).toContain('data-error-kind="render_failure"');
    expect(html).toContain("Không thể hiển thị mô hình 3D");
    expect(html).toContain("Đã xảy ra sự cố khi hiển thị mô hình.");
    expect(html).toContain('width="40"');
    expect(html).toContain('height="40"');
    expect(html).toMatch(/class="[^"]*btn-primary[^"]*"[^>]*>[\s\S]*?Thử lại/);
    expect(html).toContain("Quay lại");

    const retryableHtml = renderToString(
      <AxoViewerRecoverySurface
        state={{
          phase: "failed",
          reason: "webgl_context_lost",
          attempt: 2,
          maxAttempts: 2,
          onRetry: () => {},
          onBack: { onClick: () => {} },
        }}
      />,
    );
    expect(retryableHtml).toContain('id="btn-viewer-recovery-retry"');
    expect(retryableHtml).toContain("Thử lại");
    expect(retryableHtml).toContain('id="btn-viewer-recovery-back"');
    expect(retryableHtml).toContain("Quay lại");

    const unsupportedHtml = renderToString(
      <AxoViewerRecoverySurface
        state={{
          phase: "failed",
          reason: "webgl_unavailable",
          attempt: 0,
          maxAttempts: 0,
          onBack: { onClick: () => {} },
        }}
      />,
    );
    expect(unsupportedHtml).toContain("Không thể hiển thị mô hình 3D");
    expect(unsupportedHtml).not.toContain('id="btn-viewer-recovery-retry"');
    expect(unsupportedHtml).toContain('id="btn-viewer-recovery-back"');
  });

  it("Stage H: Light Mode Toast lifecycle supports loading->success replacement, inline action, hover/focus pause-resume, cap-3 timer cleanup, and clean callers", () => {
    vi.useFakeTimers();
    const store = useToastStore.getState();
    store.clearToasts();

    // 1. loading tone stays persistent until replaced in-place by id
    const retrySpy = vi.fn();
    store.showToast({
      id: "ws-export",
      tone: "loading",
      title: "Đang tạo tài liệu PDF…",
      dismissible: false,
    });
    expect(useToastStore.getState().toasts).toHaveLength(1);
    expect(useToastStore.getState().toasts[0]?.dismissible).toBe(false);

    vi.advanceTimersByTime(10_000);
    expect(useToastStore.getState().toasts).toHaveLength(1);

    // Replace in-place with error + inline action
    store.showToast({
      id: "ws-export",
      tone: "error",
      title: "Không thể xuất tài liệu PDF",
      description: "Ngữ cảnh 3D chưa sẵn sàng.",
      action: { label: "Thử lại", onClick: retrySpy },
    });
    expect(useToastStore.getState().toasts).toHaveLength(1);
    expect(useToastStore.getState().toasts[0]?.tone).toBe("error");
    expect(useToastStore.getState().toasts[0]?.action?.label).toBe("Thử lại");

    // Pause on hover/focus keeps toast alive past 6000ms, then resumes remaining time
    vi.advanceTimersByTime(2_500);
    store.pauseToast("ws-export");
    vi.advanceTimersByTime(8_000);
    expect(useToastStore.getState().toasts).toHaveLength(1);
    store.resumeToast("ws-export");
    vi.advanceTimersByTime(2_500);
    expect(useToastStore.getState().toasts).toHaveLength(1);
    vi.advanceTimersByTime(1_200);
    expect(useToastStore.getState().toasts).toHaveLength(0);

    // 2. Cap-3 FIFO eviction cleans up evicted toast timers without ghost dismiss
    store.showToast({ id: "t1", tone: "info", title: "Tin 1", durationMs: 2000 });
    store.showToast({ id: "t2", tone: "info", title: "Tin 2", durationMs: 8000 });
    store.showToast({ id: "t3", tone: "info", title: "Tin 3", durationMs: 8000 });
    store.showToast({ id: "t4", tone: "success", title: "Tin 4", durationMs: 8000 });
    expect(useToastStore.getState().toasts.map((t) => t.id)).toEqual(["t2", "t3", "t4"]);
    vi.advanceTimersByTime(3000);
    expect(useToastStore.getState().toasts.map((t) => t.id)).toEqual(["t2", "t3", "t4"]);
    store.clearToasts();

    // Verify CSS & caller contracts (Notion 9px Light Mode, fullscreen support, no fake Undo on permanent delete)
    const shellCss = readFileSync(path.join(frontendDir, "src/styles/shell-base.css"), "utf8");
    expect(shellCss).toContain("border-radius: 9px;");
    expect(shellCss).toContain(".axo-toast-stack.is-fullscreen");
    expect(shellCss).toContain(".axo-composer-toast-action");

    const topNavSrc = readFileSync(path.join(frontendDir, "src/components/TopNav.tsx"), "utf8");
    expect(topNavSrc).toContain("fullscreenchange");
    expect(topNavSrc).toContain("Escape");

    const shareSrc = readFileSync(path.join(frontendDir, "src/components/ShareSimulationDialog.tsx"), "utf8");
    expect(shareSrc).toContain("Đã sao chép liên kết");
    expect(shareSrc).toContain("Đã bật chia sẻ mô phỏng");
    expect(shareSrc).toContain("Đã tắt chia sẻ mô phỏng");

    const sidebarSrc = readFileSync(path.join(frontendDir, "src/components/LeftSidebar.tsx"), "utf8");
    const wsSrc = readFileSync(path.join(frontendDir, "src/components/SimulationWorkspace.tsx"), "utf8");
    expect(sidebarSrc).not.toContain("Đã xóa bài toán");
    expect(wsSrc).not.toContain("Đã xóa bài toán");

    const adminSrc = readFileSync(path.join(frontendDir, "src/components/AdminWorkspaceView.tsx"), "utf8");
    expect(adminSrc).toContain("showToastMsg");

    // SSR ToastContainer renders loading spinner + action button cleanly
    Object.assign(useToastStore.getInitialState(), {
      toasts: [
        {
          id: "ssr-act",
          tone: "error",
          title: "Lỗi thử",
          description: "Mô tả ngắn",
          action: { label: "Thử lại", onClick: () => {} },
          dismissible: true,
        },
        {
          id: "ssr-load",
          tone: "loading",
          title: "Đang xử lý…",
          dismissible: false,
        },
      ],
    });
    const toastHtml = renderToString(<ToastContainer />);
    expect(toastHtml).toContain("axo-composer-toast-action");
    expect(toastHtml).toContain("Thử lại");
    expect(toastHtml).toContain("axo-composer-toast-spinner");
  });

  it("Stage I2–I3: extracts verified PDF quantities, omits zero angle_cos_sq witness, deduplicates per-face evidence, and builds valid short/cube/multi-step PDFs", async () => {
    const cubeEntry = ADV_SAMPLES.find((s) => s.id === "lap-phuong-thiet-dien-bat-ky")!;
    const cubeScene = cubeEntry.envelope.simulation?.scene3d ?? cubeEntry.envelope.scene3d!;
    const cubeQuantities = extractVerifiedPdfQuantities(cubeScene);

    // Real kernel-verified quantities from sample without hardcoding
    expect(cubeQuantities.some((q) => q.expression.includes("2√2"))).toBe(true);
    expect(cubeQuantities.some((q) => q.expression.includes("12√3"))).toBe(true);

    // Zero angle_cos_sq internal perpendicularity check & witness/vector leak must be omitted
    const filteredQuantities = extractVerifiedPdfQuantities({
      objects: [
        {
          id: "q_perp",
          type: "quantity",
          label: "Kiểm tra vuông góc",
          render: "readout",
          origin: "derived",
          depends: ["SA", "BC"],
          producer: "measure.angle_cos_sq",
          value: "0",
          measured_quantity: {
            quantity_kind: "angle_cos_sq",
            producer: "measure.angle_cos_sq",
            subject_ids: ["SA", "BC"],
            value: "0",
            certified_relation: "perpendicular_lines",
          },
        },
        {
          id: "q_vec",
          type: "quantity",
          label: "Vector thô",
          render: "readout",
          origin: "derived",
          depends: ["A", "B"],
          producer: "measure.distance",
          value: "Vec3(1, 2, 3)",
          measured_quantity: {
            quantity_kind: "distance",
            producer: "measure.distance",
            subject_ids: ["A", "B"],
            value: "Vec3(1, 2, 3)",
          },
        },
      ],
      events: [],
      free_objects: [],
    });
    expect(filteredQuantities).toEqual([]);

    // Step evidence deduplication keeps unique facts and collapses duplicate per-face trace bullets when summary exists
    const deduped = deduplicateStepEvidence([
      "Giao tuyến trên từng mặt: (ABCD) → MN, (CDD'C') → NE",
      "Giao tuyến với mặt (ABCD): MN",
      "Giao tuyến trên mặt (CDD'C'): NE",
      "Trên mặt (ABCD), nối N với M.",
      "Giao tuyến trên từng mặt: (ABCD) -> MN, (CDD'C') -> NE",
      "(MNP) cắt DD' tại Q",
    ]);
    expect(deduped).toHaveLength(3);
    expect(deduped[0]).toContain("Giao tuyến trên từng mặt:");
    expect(deduped[2]).toContain("(MNP) cắt DD' tại Q");

    const fontBuffers = readFontBuffers();
    const shortPdf = await buildSimulationPdfBytes({
      title: "Bài toán ngắn",
      problemStatement: "Cho chóp tam giác S.ABC.",
      imageBytes: TINY_PNG_BYTES,
      imageWidth: 300,
      imageHeight: 200,
      steps: [{ stepNumber: 1, title: "Dựng hình chóp S.ABC" }],
      fontBuffers,
    });
    expect(shortPdf.pageCount).toBe(1);

    const verifiedPdf = await buildSimulationPdfBytes({
      title: cubeEntry.title ?? "Lập phương",
      problemStatement: cubeEntry.envelope.problem_statement ?? cubeEntry.envelope.description ?? "",
      imageBytes: TINY_PNG_BYTES,
      imageWidth: 420,
      imageHeight: 360,
      steps: [{ stepNumber: 1, title: "Dựng khối lập phương", evidence: deduped }],
      verifiedResults: cubeQuantities,
      fontBuffers,
    });
    const loadedVerified = await PDFDocument.load(verifiedPdf.bytes);
    expect(loadedVerified.getPageCount()).toBeGreaterThanOrEqual(1);

    const longPdf = await buildSimulationPdfBytes({
      title: "Mô phỏng nhiều bước",
      problemStatement: "Thiết diện đa giác tổng quát.",
      imageBytes: TINY_PNG_BYTES,
      imageWidth: 420,
      imageHeight: 300,
      steps: Array.from({ length: 14 }, (_, idx) => ({
        stepNumber: idx + 1,
        title: `Bước dựng chi tiết ${idx + 1}`,
        description: "Chứng minh giao tuyến song song và tính tỉ lệ trên các mặt bên của khối đa diện.",
        evidence: [`Cạnh song song thứ ${idx + 1}: MN ∥ AB`, `Tỉ lệ chính xác = ${idx + 1}/2`],
      })),
      verifiedResults: cubeQuantities,
      fontBuffers,
    });
    expect(longPdf.pageCount).toBeGreaterThanOrEqual(2);
  });

  it("Stage I3 Math Audit: blocks uncertified/unproven regular hexagon overclaims, prevents cube vertex projection mislabeling, and separates 4 epistemic badges", () => {
    const cubeEntry = ADV_SAMPLES.find((s) => s.id === "lap-phuong-thiet-dien-bat-ky")!;
    const cubeScene = cubeEntry.envelope.simulation?.scene3d ?? cubeEntry.envelope.scene3d!;
    const sectionObj = cubeScene.objects.find((o) => o.type === "section" || o.id === "thiet_dien")!;

    // 1. Certified cube regular hexagon includes side-equality & 120° angle premises (never parallelPairs alone)
    const basis = deriveExactPolygonMathBasis(cubeScene, sectionObj)!;
    expect(basis.shape).toBe("lục giác đều");
    expect(basis.metricFacts.some((f) => f.includes("=") && f.includes("MN"))).toBe(true);
    expect(basis.metricFacts.some((f) => f.includes("120°"))).toBe(true);
    expect(basis.summary).not.toMatch(/^[^;]*∥[^;]*\s*⇒\s*thiết diện .* là lục giác đều$/u);

    // Uncertified scene (`authoritative` hexagon without metric base certification) must downgrade from "lục giác đều" -> "lục giác"
    const uncertifiedCube: Scene3D = {
      ...cubeScene,
      objects: cubeScene.objects.map((o) =>
        o.type === "polygon3" && o.surface_role === "BASE_REGION"
          ? {
              ...o,
              label: "Đáy tứ giác ABCD",
              role: "Đáy",
              source: { instruction: "ILLUSTRATIVE_CHOICE", is_given: false, provenance: "ILLUSTRATIVE_CHOICE" } as never,
            }
          : o,
      ),
    };
    const uncertSection = uncertifiedCube.objects.find((o) => o.type === "section" || o.id === "thiet_dien")!;
    const uncertBasis = deriveExactPolygonMathBasis(uncertifiedCube, uncertSection)!;
    expect(uncertBasis.shape).toBe("lục giác");
    expect(uncertBasis.summary).not.toContain("lục giác đều");

    // 2. Cube free base vertices A, B, C, D must NOT be mislabeled "Hình chiếu A" even with vertical lateral edges carrying perpendicular_witness
    const maxStep = cubeScene.formation?.steps?.length
      ? cubeScene.formation.steps[cubeScene.formation.steps.length - 1]!.step_index
      : cubeScene.events.length;
    for (const vid of ["A", "B", "C", "D"]) {
      const pres = resolveStudentObjectPresentation(cubeScene, vid, maxStep);
      expect(pres?.title).toBe(`Đỉnh ${vid}`);
      expect(pres?.role).toBe("Đỉnh khối");
      expect(pres?.title).not.toContain("Hình chiếu");
    }

    // Derived orthogonal projection point keeps "Hình chiếu H"
    const projScene: Scene3D = {
      objects: [
        { id: "A", type: "point3", label: "A", render: "point_marker", origin: "free", producer: "given", depends: [], xyz: ["0", "0", "0"] },
        { id: "B", type: "point3", label: "B", render: "point_marker", origin: "free", producer: "given", depends: [], xyz: ["4", "0", "0"] },
        { id: "C", type: "point3", label: "C", render: "point_marker", origin: "free", producer: "given", depends: [], xyz: ["0", "4", "0"] },
        { id: "day", type: "polygon3", label: "Đáy ABC", render: "polygon", origin: "derived", producer: "construct_polygon", depends: ["A", "B", "C"], surface_role: "BASE_REGION", vertex_ids: ["A", "B", "C"] },
        { id: "S", type: "point3", label: "S", render: "point_marker", origin: "free", producer: "given", depends: [], xyz: ["1", "1", "4"] },
        {
          id: "H",
          type: "point3",
          label: "Hình chiếu H",
          notation: "H",
          render: "point_marker",
          origin: "derived",
          producer: "project_point",
          depends: ["S", "day"],
          xyz: ["1", "1", "0"],
          perpendicular_witness: {
            from: "S",
            foot: ["1", "1", "0"],
            foot_id: "H",
            on: "day",
            relation: "line_perp_plane",
            marker: { u: ["1", "0", "0"], v: ["0", "0", "1"] },
          },
        },
      ],
      events: [],
      free_objects: ["A", "B", "C", "S"],
    };
    const projH = resolveStudentObjectPresentation(projScene, "H", 0);
    expect(projH?.title).toBe("Hình chiếu H");

    // 3. Epistemic badge separation in buildStepEntityGroups:
    // Cube vertices & given midpoints M,N,P -> "Đề cho"; derived E,F,Q -> "Được suy ra"; (MNP), MN, MNEPFQ -> "Được dựng"
    const groups = buildStepEntityGroups(cubeScene, maxStep);
    const byId = new Map(groups.all.map((g) => [g.id, g]));
    for (const givenId of ["M", "N", "P", "lap_phuong"]) {
      const item = byId.get(givenId);
      if (item) expect(item.epistemicBadge).toBe("Đề cho");
    }
    for (const derivedId of ["E", "F", "Q"]) {
      const item = byId.get(derivedId);
      if (item) expect(item.epistemicBadge).toBe("Được suy ra");
    }
    for (const constructedId of ["mp_MNP", "doan_MN", "thiet_dien"]) {
      const item = byId.get(constructedId);
      if (item) expect(item.epistemicBadge).toBe("Được dựng");
    }

    // Sanity check catalog sample doesn't throw in buildStepEntityGroups
    const pyrScene = (publicCatalog()[0]!.envelope as unknown as { scene3d: Scene3D }).scene3d;
    expect(buildStepEntityGroups(pyrScene, 0).all.length).toBeGreaterThan(0);
  });

  it("Stage S1: rejects multi-wound/star polygons, enforces exact 120° hex & base certification, and keeps selection independent from epistemic badges", () => {
    const hexMetric = [
      ["1", "1/2", "0"],
      ["1/2", "1", "0"],
      ["0", "0", "1"],
    ];
    // Regular simple hexagon in 60° basis
    const regularHexPts: ExactVec3[] = [
      ["1", "0", "0"],
      ["0", "1", "0"],
      ["-1", "1", "0"],
      ["-1", "0", "0"],
      ["0", "-1", "0"],
      ["1", "-1", "0"],
    ];
    expect(classifyExactPolygonShape(regularHexPts, hexMetric)).toBe("lục giác đều");

    // Multi-wound equilateral triangle [A,B,C,A,B,C]: equal edges & angles & same cross turn sign, but non-simple!
    const multiWoundHex: ExactVec3[] = [
      ["0", "0", "0"],
      ["2", "0", "0"],
      ["0", "2", "0"],
      ["0", "0", "0"],
      ["2", "0", "0"],
      ["0", "2", "0"],
    ];
    expect(classifyExactPolygonShape(multiWoundHex, hexMetric)).toBe("lục giác");

    // Self-intersecting 5-vertex star using exact Pythagorean vectors
    const starPentagon: ExactVec3[] = [
      ["0", "0", "0"],
      ["5", "0", "0"],
      ["1", "-3", "0"],
      ["4", "1", "0"],
      ["0", "-2", "0"],
    ];
    expect(classifyExactPolygonShape(starPentagon)).toBe("ngũ giác");

    // Cube hexagon sample: selecting any entity (M, E, thiet_dien) must NEVER flip its epistemic badge
    const cubeEntry = ADV_SAMPLES.find((s) => s.id === "lap-phuong-thiet-dien-bat-ky")!;
    const cubeScene = cubeEntry.envelope.simulation?.scene3d ?? cubeEntry.envelope.scene3d!;
    const maxStep = cubeScene.formation?.steps?.length
      ? cubeScene.formation.steps[cubeScene.formation.steps.length - 1]!.step_index
      : cubeScene.events.length;
    const baseline = new Map(buildStepEntityGroups(cubeScene, maxStep).all.map((g) => [g.id, g.epistemicBadge]));
    for (const selId of ["M", "E", "mp_MNP", "doan_MN", "thiet_dien"]) {
      const selectedGroups = buildStepEntityGroups(cubeScene, maxStep, { selectedId: selId });
      for (const [id, expectedBadge] of baseline.entries()) {
        const item = selectedGroups.all.find((g) => g.id === id);
        if (item) {
          expect(item.epistemicBadge).toBe(expectedBadge);
        }
      }
    }

    // Derived intersection line3 must be "Được suy ra", while non-text-grounded midpoint U must NOT get "Đề cho"
    const badgeScene: Scene3D = {
      objects: [
        { id: "A", type: "point3", label: "A", render: "point_marker", origin: "free", producer: "given", depends: [], xyz: ["0", "0", "0"] },
        { id: "B", type: "point3", label: "B", render: "point_marker", origin: "free", producer: "given", depends: [], xyz: ["2", "0", "0"] },
        {
          id: "U",
          type: "point3",
          label: "U",
          render: "point_marker",
          origin: "derived",
          producer: "construct_point.midpoint",
          depends: ["A", "B"],
          xyz: ["1", "0", "0"],
          source: { instruction: "construct_point.midpoint" } as never,
        },
        {
          id: "giao_tuyen",
          type: "line3",
          label: "Giao tuyến d",
          render: "line",
          origin: "derived",
          producer: "intersect_planes",
          formation_roles: ["CONSTRUCT_INTERSECTION"],
          depends: ["A", "B"],
        },
      ],
      events: [],
      free_objects: ["A", "B", "U", "giao_tuyen"],
    };
    const badgeMap = new Map(buildStepEntityGroups(badgeScene, 0).all.map((g) => [g.id, g.epistemicBadge]));
    expect(badgeMap.get("U")).toBe("Được dựng");
    expect(badgeMap.get("giao_tuyen")).toBe("Được suy ra");
  });

  it("Stage Q1–Q2: renders borderless empty state and keeps sidebar active item synced when workspace has no active simulation", () => {
    useAppStore.getState().reset();
    useAppStore.setState({
      active: null,
      activeSampleId: null,
      activeHistoryId: null,
      workspaceTabs: [],
      activeTabId: null,
      unsupported: null,
      loadingSampleId: null,
      analyzing: false,
      analysisError: null,
      sampleLoadError: null,
    });
    Object.assign(useAppStore.getInitialState(), useAppStore.getState());
    const html = renderToString(<SimulationWorkspace />);
    expect(html).toContain("Chưa có mô phỏng");
    expect(html).toContain("Tạo bài toán mới hoặc chọn một bài trong thư viện mô phỏng.");

    const s1 = publicCatalog()[0]!;
    useAppStore.getState().openSampleById(s1.id);
    const tabsBefore = useAppStore.getState().workspaceTabs;
    const simTab = tabsBefore.find((t) => t.kind === "simulation")!;
    useAppStore.getState().openDraftWorkspaceTab();
    expect(useAppStore.getState().active).toBeNull();
    useAppStore.getState().closeWorkspaceTab(simTab.id);
    expect(useAppStore.getState().active).toBeNull();

    const itemsWithoutSim = buildUnifiedProblemList({
      effectiveTabs: [simTab],
      effectiveActiveTabId: simTab.id,
      view: "workspace",
      history: [],
      hasActiveSimulation: false,
      loadingSampleId: null,
    });
    expect(itemsWithoutSim.some((i) => i.isCurrentActiveTab)).toBe(false);
  });

  it(
    "Stage S2: AdminWorkspaceView displays — / server-unavailable across tabs & quota modal when overview fails, and avoids contradictory success toast on refresh failure",
    async () => {
      const harnessCode = `
        import React from "react";
        import { createRoot } from "react-dom/client";
        import { AdminWorkspaceView } from "./components/AdminWorkspaceView";
        import { ToastContainer } from "./components/TopNav";
        import { useAuthStore } from "./state/auth";

        useAuthStore.setState({
          user: { id: 1, email: "admin@axo.edu.vn", displayName: "Admin Test", role: "admin" },
          resolved: true,
        });

        createRoot(document.getElementById("root")).render(
          React.createElement(
            React.Fragment,
            null,
            React.createElement(AdminWorkspaceView, { onClose: () => {} }),
            React.createElement(ToastContainer),
          ),
        );
      `;

      const built = await esbuild.build({
        stdin: {
          contents: harnessCode,
          resolveDir: path.join(frontendDir, "src"),
          loader: "tsx",
        },
        bundle: true,
        write: false,
        format: "esm",
        jsx: "automatic",
        platform: "browser",
        target: "es2022",
        define: {
          "process.env.NODE_ENV": '"development"',
          "import.meta.hot": "undefined",
        },
      });

      const tokensCss = readFileSync(path.join(frontendDir, "src/styles/tokens.css"), "utf8");
      const globalCss = readFileSync(path.join(frontendDir, "src/styles/global.css"), "utf8");
      const htmlDoc = `<!DOCTYPE html><html lang="vi"><head><meta charset="utf-8" /><style>${tokensCss}\n${globalCss}</style></head><body><div id="root"></div><script type="module" src="/bundle.js"></script></body></html>`;

      const browser = await chromium.launch({ headless: true });
      const page = await browser.newPage({ viewport: { width: 1280, height: 800 } });
      page.setDefaultTimeout(8000);
      try {
        let mode: "fail_all" | "put_ok_refresh_fail" = "fail_all";
        let overviewCalls = 0;

        await page.route("http://axo.test/**", async (route) => {
          const parsed = new URL(route.request().url());
          if (parsed.pathname === "/bundle.js") {
            await route.fulfill({ status: 200, contentType: "application/javascript; charset=utf-8", body: built.outputFiles[0]!.text });
            return;
          }
          if (parsed.pathname === "/api/admin/overview") {
            overviewCalls += 1;
            if (mode === "fail_all" || (mode === "put_ok_refresh_fail" && overviewCalls > 1)) {
              await route.fulfill({
                status: 503,
                contentType: "application/json",
                body: JSON.stringify({ detail: "CSDL tạm thời gián đoạn." }),
              });
              return;
            }
            await route.fulfill({
              status: 200,
              contentType: "application/json",
              body: JSON.stringify({
                users: [],
                auditLogs: [],
                settings: { studentDailyLimit: 10, teacherDailyLimit: 30 },
                stats: {
                  totalUsers: 0,
                  analysesToday: 0,
                  analyses7d: 0,
                  succeeded7d: 0,
                  refused7d: 0,
                  failed7d: 0,
                  cached7d: 0,
                  totalAnalyses: 0,
                  succeededRequests: 0,
                  totalHistoryEntries: 0,
                  avgLatency7dMs: null,
                  tokensMeasured: false,
                  totalTokens7d: null,
                  dbConnected: true,
                  databaseDialect: "postgresql",
                  dailySeries7d: [],
                },
              }),
            });
            return;
          }
          if (parsed.pathname === "/api/admin/settings" && route.request().method() === "PUT") {
            await route.fulfill({
              status: 200,
              contentType: "application/json",
              body: JSON.stringify({ studentDailyLimit: 15, teacherDailyLimit: 40 }),
            });
            return;
          }
          await route.fulfill({ status: 200, contentType: "text/html; charset=utf-8", body: htmlDoc });
        });

        await page.goto("http://axo.test/admin", { waitUntil: "domcontentloaded" });
        await page.waitForSelector("#admin-load-error-banner", { timeout: 6000 });

        // Overview shows — not 0
        expect(await page.locator("#admin-overview-kpi-grid .admin-kpi-val").first().textContent()).toBe("—");
        expect(await page.locator("#admin-pending-panel").textContent()).toContain("Không tải được dữ liệu yêu cầu từ máy chủ.");

        // Accounts tab shows Không có dữ liệu máy chủ & disabled filter count pills with —
        await page.click('[data-admin-tab="accounts"]');
        await page.waitForSelector("#admin-accounts-pagination");
        expect(await page.locator("#admin-pagination-summary").textContent()).toContain("Không có dữ liệu máy chủ");

        // Analytics tab shows — (not 0) and error chart message
        await page.click('[data-admin-tab="analytics"]');
        await page.waitForSelector("#admin-analytics-kpi-grid");
        expect(await page.locator("#admin-analytics-kpi-grid .admin-kpi-val").first().textContent()).toBe("—");
        expect(await page.locator("#admin-analytics-chart-empty").textContent()).toContain("Không tải được dữ liệu thống kê từ máy chủ.");

        // Audit tab shows Không có dữ liệu máy chủ
        await page.click('[data-admin-tab="audit"]');
        await page.waitForSelector("#admin-audit-meta-row");
        expect(await page.locator("#admin-audit-meta-row").textContent()).toContain("Không có dữ liệu máy chủ");

        // System settings modal blocks editing when initial overview failed
        await page.click("#btn-admin-account-menu");
        await page.click('[data-admin-acc-act="system-settings"]');
        await page.waitForSelector("#settings-quota-load-error");
        expect(await page.locator("#inp-q-student-req").isDisabled()).toBe(true);
        expect(await page.locator("#btn-save-quota-config").isDisabled()).toBe(true);

        // Now simulate initial overview succeeds, user saves quota, post-mutation refresh fails -> warning toast (never success)
        mode = "put_ok_refresh_fail";
        overviewCalls = 0;
        await page.click("#btn-settings-retry-overview");
        await page.waitForFunction(() => {
          const inp = document.querySelector("#inp-q-student-req") as HTMLInputElement | null;
          return Boolean(inp && !inp.disabled && inp.value === "10");
        });
        await page.fill("#inp-q-student-req", "15");
        await page.click("#btn-save-quota-config");
        const toastEl = page.locator(".axo-composer-toast[data-toast-tone]").first();
        await toastEl.waitFor({ timeout: 4000 });
        expect(await toastEl.getAttribute("data-toast-tone")).toBe("warning");
        expect(await toastEl.textContent()).toContain("chưa tải lại được dữ liệu mới nhất");
      } finally {
        await browser.close();
      }
    },
    30000,
  );
});
