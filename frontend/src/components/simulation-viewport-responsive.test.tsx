import { readFileSync } from "node:fs";
import { renderToString } from "react-dom/server";
import { describe, expect, it } from "vitest";
import { GEOMETRY_SAMPLES } from "../data/geometry-samples";
import { registerAllSimulations } from "../simulations";
import type { Scene3D } from "../simulations/domains/geometry/scene3d-model";
import { tinhHeSoThuNhoKhungKhiTran } from "../simulations/domains/geometry/scene3d-camera";
import { AxoWorkspaceV62 } from "./SimulationWorkspace";

registerAllSimulations();

const GLOBAL_CSS = readFileSync(new URL("../styles/global.css", import.meta.url), "utf-8");
const WORKSPACE_SRC = readFileSync(new URL("./SimulationWorkspace.tsx", import.meta.url), "utf-8");
const SIDEBAR_SRC = readFileSync(new URL("./LeftSidebar.tsx", import.meta.url), "utf-8");
const APP_SRC = readFileSync(new URL("../App.tsx", import.meta.url), "utf-8");
const sample17 = GEOMETRY_SAMPLES.find((s) => s.id === "chop-mat-cau-ngoai-tiep")!;

describe("Phase C.2 & C.3 — Simulation Viewport Responsive, Mobile Nav, Settings Icon & Admin Header Contracts", () => {
  it("establishes a single container-query source of truth on .stage-3d with unified height tokens and zero-bloat 44px touch expansion", () => {
    expect(GLOBAL_CSS).toMatch(
      /\.stage-3d\s*\{[^}]*container-type:\s*inline-size;[^}]*container-name:\s*stage-3d;[^}]*--axo-stage-ctrl-h:\s*40px;/s,
    );
    expect(GLOBAL_CSS).toMatch(
      /\.playback-pa-capsule\s*\{[^}]*height:\s*var\(--axo-stage-ctrl-h,\s*40px\);/s,
    );
    expect(GLOBAL_CSS).toMatch(
      /\.toolbar-3d-Main\s*\{[^}]*height:\s*var\(--axo-stage-ctrl-h,\s*40px\);/s,
    );
    expect(GLOBAL_CSS).toMatch(
      /\.toolbar-3d-collapsed-pill\s*\{[^}]*height:\s*var\(--axo-stage-ctrl-h,\s*40px\);/s,
    );
    // Zero-bloat 44px vertical touch hit-area expansion on coarse pointer (no 40px/42px visual bloat)
    expect(GLOBAL_CSS).toMatch(
      /@media\s*\(pointer:\s*coarse\)\s*\{[^}]*\.playback-pa-capsule\s+\.pa-btn::before[^}]*height:\s*44px;/s,
    );
    expect(GLOBAL_CSS).not.toMatch(/@media\s*\(pointer:\s*coarse\),\s*\(max-width:\s*48rem\)\s*\{\s*\.playback-pa-capsule\s+\.pa-btn/);
  });

  it("defines progressive 4-tier adaptive container-query density (899px, 559px, 450px, 359px, 275px) and landscape min-height safety", () => {
    expect(GLOBAL_CSS).toContain("@container stage-3d (max-width: 899px)");
    expect(GLOBAL_CSS).toContain("@container stage-3d (max-width: 559px)");
    expect(GLOBAL_CSS).toContain("@container stage-3d (max-width: 450px)");
    expect(GLOBAL_CSS).toContain("@container stage-3d (max-width: 359px)");
    expect(GLOBAL_CSS).toContain("@container stage-3d (max-width: 275px)");
    // AE5: Do NOT unconditionally hide .tb-compact-3d-tag on <=450px or render colored dots; expand 3D tools cleanly above Playback
    expect(GLOBAL_CSS).not.toMatch(/\.tb-compact-3d-tag\s*\{\s*display:\s*none;/);
    expect(GLOBAL_CSS).not.toContain(".preserved-dots");
    expect(GLOBAL_CSS).not.toContain(".p-dot");
    expect(GLOBAL_CSS).toMatch(
      /\.toolbar-3d-floating:not\(\.is-collapsed\):not\(\.is-custom-pos\)\s*\{[^}]*bottom:\s*calc\(var\(--axo-stage-ctrl-inset,\s*8px\)\s*\+\s*var\(--axo-stage-ctrl-h,\s*36px\)\s*\+\s*8px\);/s,
    );
    // Ultra-narrow hides visual "Bước " prefix while keeping accessible aria-label intact
    expect(GLOBAL_CSS).toMatch(/\.pa-step-prefix\s*\{\s*display:\s*none;/);
    // Short landscape phones (e.g., 844x390) never clip the bottom control row below 100dvh
    expect(GLOBAL_CSS).toMatch(
      /\.axo-frame\.is-page-workspace\.axo-workspace-v62\s*\{[^}]*min-height:\s*min\(480px,\s*100dvh\);/s,
    );
  });

  it("renders accessible counter aria-label, compact 3D tag span without colored dots, and aria-expanded on #btn-tb-expand while preserving all legacy IDs", () => {
    const scene = structuredClone((sample17.envelope as unknown as { scene3d: Scene3D }).scene3d);
    const html = renderToString(
      <AxoWorkspaceV62 scene={scene} de={sample17.problemText} tieuDe={sample17.envelope.title} />,
    );
    expect(html).toContain('id="playback-pa-capsule"');
    expect(html).toContain('id="pa-counter"');
    expect(html).toContain('aria-label="Bước ');
    expect(html).toContain('class="pa-step-prefix"');
    expect(html).toContain('id="btn-tb-expand"');
    expect(html).toContain('aria-controls="toolbar-3d-expanded"');
    expect(html).toContain('aria-expanded="false"');
    expect(html).toContain("toolbar-3d-collapsed-pill is-visible");
    // AE5 / AG4.1: Collapsed pill shows "Công cụ 3D" directly without #tb-preserved-dots or #p-dot-* colored dots
    expect(html).toContain('class="tb-compact-3d-tag"');
    expect(html).not.toContain('id="tb-preserved-dots"');
    expect(html).not.toContain('id="p-dot-xray"');

    const idleHtml = renderToString(
      <AxoWorkspaceV62
        scene={scene}
        de={sample17.problemText}
        tieuDe={sample17.envelope.title}
        initialDockCollapsed={true}
      />,
    );
    expect(idleHtml).toContain('class="tb-compact-3d-tag"');
  });

  it("wires container-width compact detection, dynamic 3D tag measurement, explicit-preference persistence, never auto-expanding on resize, and safe camera resize guard", () => {
    expect(WORKSPACE_SRC).toContain("const nextCompact = sRect.width <= 450;");
    expect(WORKSPACE_SRC).toContain("showCompact3dTag");
    expect(WORKSPACE_SRC).toContain("readSavedToolbarCollapsed");
    expect(WORKSPACE_SRC).toContain("writeSavedToolbarCollapsed");
    expect(WORKSPACE_SRC).toContain("else if (compactStage && !tbCollapsed)");
    // AG4.1: ResizeObserver block must NEVER auto-expand toolbar (`setTbCollapsed(false)`)
    const roBlockStart = WORKSPACE_SRC.indexOf("const clampPositionsToStage");
    const roBlockEnd = WORKSPACE_SRC.indexOf("setGeoCustomPos((prev)");
    const roToolbarBlock = WORKSPACE_SRC.slice(roBlockStart, roBlockEnd);
    expect(roToolbarBlock).not.toContain("setTbCollapsed(false)");
    // Ensure no observer bloat
    const roMatches = WORKSPACE_SRC.match(/new ResizeObserver\(/g) ?? [];
    expect(roMatches.length).toBeLessThanOrEqual(2);

    // AG4.4: camera overflow helper pulls back cleanly when bottom vertex encroaches #playback-pa-box, without scaling when well inside safe bounds
    const fitsScale = tinhHeSoThuNhoKhungKhiTran(
      [
        { x: -0.4, y: 0.45 },
        { x: 0.4, y: -0.25 },
      ],
      { width: 673, height: 682, paTopRel: 630 },
    );
    expect(fitsScale).toBe(1);

    const overflowScale = tinhHeSoThuNhoKhungKhiTran(
      [
        { x: 0, y: 0.35 },
        { x: 0, y: -0.58 },
      ],
      { width: 844, height: 194, paTopRel: 142 },
    );
    expect(overflowScale).toBeGreaterThan(1.1);
  });

  it("P3: uses the standard IconSettings gear artwork inside Workspace Avatar menu instead of the sun-ray SVG", () => {
    expect(SIDEBAR_SRC).toContain("<IconSettings");
    expect(SIDEBAR_SRC).not.toContain("M10 2.8v1.7M10 15.5v1.7");
  });

  it("P4: deduplicates the mobile Workspace top header when WorkspaceTabBar or draft workspace is present without removing desktop/error fallbacks", () => {
    expect(GLOBAL_CSS).toMatch(
      /\.app-root\.has-left-sidebar > \.app-main:has\(\[data-ws-tab-bar="true"\], \.is-draft-tab-workspace\) > \.nav-bar\s*\{\s*display:\s*none;/,
    );
    expect(APP_SRC).toContain("ws-home-mobile-tabbar");
    expect(APP_SRC).toContain("LazyWorkspaceTabBar");
  });

  it("P5 & P6: renders frameless 44x44px Admin Header Avatar (36px/34px circle) and Notification Bell (22px/21px icon) with zero outer box border", () => {
    expect(GLOBAL_CSS).toMatch(
      /\.btn-admin-hdr-icon,\s*\.btn-admin-account-trigger\s*\{[^}]*width:\s*44px;[^}]*height:\s*44px;[^}]*border:\s*none;[^}]*background:\s*transparent;/s,
    );
    expect(GLOBAL_CSS).toMatch(/\.btn-admin-hdr-icon\s+svg\s*\{[^}]*width:\s*22px;[^}]*height:\s*22px;/s);
    expect(GLOBAL_CSS).toMatch(/\.admin-hdr-avatar\s*\{[^}]*width:\s*36px;[^}]*height:\s*36px;[^}]*border-radius:\s*50%;/s);
  });
});
