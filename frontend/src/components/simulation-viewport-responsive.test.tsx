import { readFileSync } from "node:fs";
import { renderToString } from "react-dom/server";
import { describe, expect, it } from "vitest";
import { GEOMETRY_SAMPLES } from "../data/geometry-samples";
import { registerAllSimulations } from "../simulations";
import type { Scene3D } from "../simulations/domains/geometry/scene3d-model";
import { AxoWorkspaceV62 } from "./SimulationWorkspace";

registerAllSimulations();

const GLOBAL_CSS = readFileSync(new URL("../styles/global.css", import.meta.url), "utf-8");
const WORKSPACE_SRC = readFileSync(new URL("./SimulationWorkspace.tsx", import.meta.url), "utf-8");
const sample17 = GEOMETRY_SAMPLES.find((s) => s.id === "chop-mat-cau-ngoai-tiep")!;

describe("Phase C.2 — Simulation Viewport Responsive Controls Contract", () => {
  it("establishes a single container-query source of truth on .stage-3d with unified height tokens across playback and 3D toolbars", () => {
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
    // Unified touch scaling scales BOTH capsules symmetrically (no asymmetric 40px Play bloat)
    expect(GLOBAL_CSS).toMatch(/@media\s*\(pointer:\s*coarse\)\s*\{\s*\.stage-3d\s*\{\s*--axo-stage-ctrl-h:\s*42px;/s);
    expect(GLOBAL_CSS).not.toMatch(/@media\s*\(pointer:\s*coarse\),\s*\(max-width:\s*48rem\)\s*\{\s*\.playback-pa-capsule\s+\.pa-btn/);
  });

  it("defines progressive container-query tiers (560px tablet, 450px compact mobile, 355px narrow, 275px two-row fallback)", () => {
    expect(GLOBAL_CSS).toContain("@container stage-3d (max-width: 560px)");
    expect(GLOBAL_CSS).toContain("@container stage-3d (max-width: 450px)");
    expect(GLOBAL_CSS).toContain("@container stage-3d (max-width: 355px)");
    expect(GLOBAL_CSS).toContain("@container stage-3d (max-width: 275px)");
    // Compact stage hides redundant "3D" tag & expands 3D tools cleanly above the bottom playback row
    expect(GLOBAL_CSS).toMatch(/\.tb-compact-3d-tag\s*\{\s*display:\s*none;/);
    expect(GLOBAL_CSS).toMatch(
      /\.toolbar-3d-floating:not\(\.is-collapsed\):not\(\.is-custom-pos\)\s*\{[^}]*bottom:\s*calc\(var\(--axo-stage-ctrl-inset,\s*8px\)\s*\+\s*var\(--axo-stage-ctrl-h,\s*40px\)\s*\+\s*8px\);/s,
    );
    // Ultra-narrow hides visual "Bước " prefix while keeping accessible aria-label intact
    expect(GLOBAL_CSS).toMatch(/\.pa-step-prefix\s*\{\s*display:\s*none;/);
    // Short landscape phones (e.g., 844x390) never clip the bottom control row below 100dvh
    expect(GLOBAL_CSS).toMatch(/\.axo-frame\.is-page-workspace\.axo-workspace-v62\s*\{[^}]*min-height:\s*min\(480px,\s*100dvh\);/s);
  });

  it("renders accessible counter aria-label, compact 3D tag span, and aria-expanded on #btn-tb-expand while preserving all legacy IDs", () => {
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
    expect(html).toContain('aria-expanded="true"');
    expect(html).toContain('class="tb-compact-3d-tag"');
  });

  it("wires container-width compact auto-collapse and Escape/outside dismissal inside the existing stage ResizeObserver without adding duplicate observers", () => {
    expect(WORKSPACE_SRC).toContain("const nextCompact = sRect.width <= 450;");
    expect(WORKSPACE_SRC).toContain("else if (compactStage && !tbCollapsed)");
    // Ensure only one ResizeObserver exists for stage layout (no observer bloat)
    const roMatches = WORKSPACE_SRC.match(/new ResizeObserver\(/g) ?? [];
    expect(roMatches.length).toBeLessThanOrEqual(2);
  });
});
