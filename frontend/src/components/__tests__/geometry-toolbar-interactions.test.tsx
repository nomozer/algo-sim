import { readFileSync } from "node:fs";
import { resolve } from "node:path";
import esbuild from "esbuild";
import { chromium } from "playwright";
import { renderToString } from "react-dom/server";
import * as THREE from "three";
import { afterEach, describe, expect, it } from "vitest";
import { publicCatalog } from "../../data/offline-catalog";
import { dongBoNetDayManHinh } from "../../simulations/domains/geometry/scene3d-edge-visibility";
import type { Scene3D } from "../../simulations/domains/geometry/scene3d-model";
import { useAppStore } from "../../state/store";
import {
  AxoWorkspaceV62,
  DEFAULT_PLANE_OPACITY_PCT,
  DEFAULT_SHELL_OPACITY_PCT,
  deriveToolbarSemanticState,
  type ToolbarDisplayState,
} from "../SimulationWorkspace";

const tokensCss = readFileSync(resolve(__dirname, "../../styles/tokens.css"), "utf8");
const globalCss = readFileSync(resolve(__dirname, "../../styles/global.css"), "utf8");

function makeDefaultDisplayState(defaultShowAxes = false): ToolbarDisplayState {
  return {
    xray: false,
    showShell: true,
    showVertexLabels: true,
    showDimensionLabels: true,
    showPlane: true,
    showSection: true,
    hinhPhu: false,
    showAxes: defaultShowAxes,
    luoi: true,
    showRightAngles: true,
    showDashedHidden: true,
    shellOpacityPct: DEFAULT_SHELL_OPACITY_PCT,
    planeOpacityPct: DEFAULT_PLANE_OPACITY_PCT,
  };
}

describe("Geometry Toolbar Interactions & X-Ray Rendering (AXO V9.4.20)", () => {
  afterEach(() => {
    useAppStore.setState({
      active: null,
      activeSampleId: null,
      activeHistoryId: null,
      unsupported: null,
    });
  });

  it("wires dongBoNetDayManHinh xray option while preserving dashed hidden edges and xray=false parity", () => {
    const geom = new THREE.BufferGeometry().setFromPoints([
      new THREE.Vector3(0, 0, 0),
      new THREE.Vector3(2, 0, 0),
    ]);
    const hiddenMat = new THREE.LineDashedMaterial({
      color: 0x374151,
      dashSize: 0.14,
      gapSize: 0.1,
      transparent: true,
      opacity: 0.56,
      depthTest: true,
    });
    const hiddenLine = new THREE.Line(geom, hiddenMat);
    hiddenLine.name = "edge:SA:khuat";
    hiddenLine.userData.hidden = true;
    hiddenLine.computeLineDistances();

    const root = new THREE.Group();
    root.add(hiddenLine);

    const fatOff = new THREE.Group();
    dongBoNetDayManHinh([root], fatOff, 800, 600, false, 0, 1, false);
    expect(fatOff.children.filter((c) => c.visible)).toHaveLength(0);
    expect((fatOff.userData.pools as Map<unknown, unknown> | undefined)?.size ?? 0).toBe(0);

    const fatDefault = new THREE.Group();
    dongBoNetDayManHinh([root], fatDefault, 800, 600, true, 0, 1, false);
    const poolDefault = fatDefault.userData.pools as Map<number, { material: THREE.Material & { depthTest: boolean; opacity: number; dashed: boolean } }[]>;
    const matDefault = poolDefault.get(2)![0]!.material;
    expect(matDefault.depthTest).toBe(true);
    expect(matDefault.opacity).toBeCloseTo(0.56, 3);
    expect(matDefault.dashed).toBe(true);

    const fatXray = new THREE.Group();
    const summaryXray = dongBoNetDayManHinh([root], fatXray, 800, 600, false, 0, 1, true);
    expect(summaryXray.totalLines).toBe(1);
    const poolXray = fatXray.userData.pools as Map<number, { material: THREE.Material & { depthTest: boolean; opacity: number; dashed: boolean } }[]>;
    const matXray = poolXray.get(2)![0]!.material;
    expect(matXray.depthTest).toBe(false);
    expect(matXray.opacity).toBeGreaterThanOrEqual(0.85);
    expect(matXray.dashed).toBe(true);
  });

  it("renders clean toolbar icons, renamed Geo Custom copy, and removes dead Kernel-locked sliders", () => {
    const sample = publicCatalog().find((s) => s.id === "thiet-dien-chop") ?? publicCatalog()[0]!;
    const scene = (sample.envelope as unknown as { scene3d: Scene3D }).scene3d;
    const html = renderToString(
      <AxoWorkspaceV62
        scene={scene}
        de={sample.envelope.description}
        tieuDe={sample.title}
        initialGeoCustomOpen={true}
      />,
    );

    expect(html).not.toContain('fill="#FFF"');
    expect(html).toContain('fill="var(--surface, #ffffff)"');
    expect(html).not.toContain('id="p-dot-geo-custom"');
    expect(html).not.toContain('title="Tùy chỉnh hình đang áp dụng"');
    expect(html).toContain('title="Tùy chỉnh hình"');
    expect(html).toContain('data-tooltip="Tùy chỉnh hình"');
    expect(html).toContain('aria-label="Tùy chỉnh hình"');
    expect(html).toContain('title="Kéo để di chuyển bảng Tùy chỉnh hình"');
    expect(html).toContain("<span>Tùy chỉnh hình</span>");
    expect(html).not.toContain("Độ đậm khối &amp; mặt");
    expect(html).not.toContain("Độ đậm vỏ khối");
    expect(html).toContain('<polygon points="12 3 21 8 12 13 3 8 12 3"');
    expect(html).toContain('id="slider-shell-opacity"');
    expect(html).toContain('id="slider-plane-opacity"');
    expect(html).toContain('id="btn-reset-geo-custom"');
    expect(html).not.toContain('id="geo-custom-experiment-group"');
    expect(html).not.toContain('id="slider-sphere-radius"');
    expect(html).not.toContain('id="slider-plane-height"');
    expect(html).not.toContain('id="geo-custom-kernel-note"');
  });

  it(
    "verifies real Chromium toolbar interactions: Eye xray pixels at Step 0 and final step, reset-view preserving selection & relations, display popover, and collapse/expand",
    async () => {
      const sample = publicCatalog().find((s) => s.id === "thiet-dien-chop") ?? publicCatalog()[0]!;
      const scene = (sample.envelope as unknown as { scene3d: Scene3D }).scene3d;

      const bundled = await esbuild.build({
        stdin: {
          contents: `
            import React from "react";
            import { createRoot } from "react-dom/client";
            import { AxoWorkspaceV62 } from "./SimulationWorkspace";
            import { useAppStore } from "../state/store";

            const SCENE = ${JSON.stringify(scene)};
            const DESC = ${JSON.stringify(sample.envelope.description ?? "")};
            const TITLE = ${JSON.stringify(sample.title)};

            useAppStore.setState({ activeSampleId: ${JSON.stringify(sample.id)} });
            const host = document.createElement("div");
            host.id = "app-shell";
            host.style.width = "1280px";
            host.style.height = "800px";
            host.style.display = "flex";
            document.body.appendChild(host);
            createRoot(host).render(
              React.createElement(AxoWorkspaceV62, {
                scene: SCENE,
                de: DESC,
                tieuDe: TITLE,
              }),
            );
          `,
          resolveDir: resolve(__dirname, ".."),
          sourcefile: "toolbar-browser-harness.tsx",
          loader: "tsx",
        },
        bundle: true,
        write: false,
        jsx: "automatic",
        format: "iife",
        platform: "browser",
        target: "es2022",
        define: {
          "process.env.NODE_ENV": '"development"',
          "import.meta.hot": "undefined",
          "__AXO_DEV_DIAGNOSTICS__": "true",
        },
      });

      const browser = await chromium.launch({
        headless: true,
        args: ["--use-gl=angle", "--use-angle=swiftshader", "--enable-unsafe-swiftshader"],
      });
      try {
        const page = await browser.newPage({ viewport: { width: 1280, height: 800 } });
        const pageErrors: string[] = [];
        page.on("pageerror", (e) => pageErrors.push(e.message));
        await page.setContent("<!doctype html><html><body style='margin:0'></body></html>");
        await page.addStyleTag({ content: `${tokensCss}\n${globalCss}` });
        await page.addScriptTag({ content: bundled.outputFiles[0]!.text });

        const waitForSettledCanvasFrame = async (minSeq = 0) => {
          await page.waitForFunction(
            (seqFloor) => {
              const w = window as unknown as {
                __geo3d_render_frame_seq?: number;
                __geo3d_render_settled?: boolean;
              };
              return (
                (w.__geo3d_render_frame_seq ?? 0) > seqFloor &&
                w.__geo3d_render_settled === true
              );
            },
            minSeq,
            { timeout: 6000 },
          );
          await page.evaluate(
            () =>
              new Promise<void>((resolve) => {
                requestAnimationFrame(() => requestAnimationFrame(() => resolve()));
              }),
          );
        };
        const getFrameSeq = () =>
          page.evaluate(
            () => (window as unknown as { __geo3d_render_frame_seq?: number }).__geo3d_render_frame_seq ?? 0,
          );

        await page.waitForSelector(".geo3d-canvas canvas", { timeout: 5000 });
        await waitForSettledCanvasFrame(0);

        // AG4.1 & AL2: Desktop opens with 3D toolbar collapsed by default showing "Công cụ [3D]" and no modified dot
        expect(await page.locator("#toolbar-3d-collapsed.is-visible").count()).toBe(1);
        expect(await page.locator("#btn-tb-expand").getAttribute("aria-expanded")).toBe("false");
        expect(await page.locator("#floating-toolbar-3d").getAttribute("data-toolbar-modified")).toBe("false");
        expect(await page.locator("#toolbar-3d-collapsed .tb-compact-3d-tag").count()).toBe(1);
        expect(await page.locator("#toolbar-3d-collapsed .tb-modified-dot").count()).toBe(0);
        const defaultCollapsedBox = await page.locator("#toolbar-3d-collapsed").boundingBox();
        expect(defaultCollapsedBox).toBeTruthy();

        // AL3: Dragging collapsed toolbar does NOT create modified state; double-click resets position
        const gripCollapsed = await page.locator("#tb-drag-grip-collapsed").boundingBox();
        expect(gripCollapsed).toBeTruthy();
        await page.mouse.move(gripCollapsed!.x + gripCollapsed!.width / 2, gripCollapsed!.y + gripCollapsed!.height / 2);
        await page.mouse.down();
        await page.mouse.move(gripCollapsed!.x - 24, gripCollapsed!.y - 24, { steps: 4 });
        await page.mouse.up();
        expect(await page.locator("#toolbar-3d-collapsed .tb-modified-dot").count()).toBe(0);
        await page.locator("#tb-drag-grip-collapsed").dblclick();

        await page.locator("#btn-tb-expand").click();
        expect(await page.locator("#toolbar-3d-collapsed.is-visible").count()).toBe(0);
        expect(await page.locator("#btn-tb-expand").getAttribute("aria-expanded")).toBe("true");

        // AL3 & AL4: Opening Display/Custom popovers at default values uses neutral .is-pop-open (not .is-active blue, not .is-dirty) and never marks modified
        await page.locator("#btn-display-pop").click();
        expect(await page.locator("#btn-display-pop").evaluate((el) => el.classList.contains("is-pop-open") && !el.classList.contains("is-active") && !el.classList.contains("is-dirty"))).toBe(true);
        await page.locator("#btn-geo-custom-pop").click();
        expect(await page.locator("#btn-geo-custom-pop").evaluate((el) => el.classList.contains("is-pop-open") && !el.classList.contains("is-active") && !el.classList.contains("is-dirty"))).toBe(true);
        await page.locator("#btn-geo-custom-pop").click();
        await page.locator("#btn-tb-collapse").click();
        expect(await page.locator("#toolbar-3d-collapsed .tb-compact-3d-tag").count()).toBe(1);
        expect(await page.locator("#toolbar-3d-collapsed .tb-modified-dot").count()).toBe(0);
        await page.locator("#btn-tb-expand").click();

        const canvasBox = page.locator(".geo3d-canvas");

        // Jump to Step 0 and verify Eye (#btn-xray) produces real WebGL pixel delta + preserves dashed hidden edges
        let seqBefore = await getFrameSeq();
        await page.locator("#dock-steps-ul .step-row[data-step='0']").click();
        await waitForSettledCanvasFrame(seqBefore);
        const step0OffPng = await canvasBox.screenshot();

        seqBefore = await getFrameSeq();
        await page.locator("#btn-xray").click();
        await page.waitForFunction(() => (window as unknown as { __geo3d_xray_active?: boolean }).__geo3d_xray_active === true);
        await waitForSettledCanvasFrame(seqBefore);
        expect(await page.locator("#btn-xray").getAttribute("aria-pressed")).toBe("true");
        expect(await page.locator("#p-dot-xray").count()).toBe(0);
        expect(await page.locator("#tb-preserved-dots").count()).toBe(0);
        const step0OnPng = await canvasBox.screenshot();
        expect(Buffer.compare(step0OffPng, step0OnPng)).not.toBe(0);

        // Turn Eye back off before final step comparison
        seqBefore = await getFrameSeq();
        await page.locator("#btn-xray").click();
        await page.waitForFunction(() => (window as unknown as { __geo3d_xray_active?: boolean }).__geo3d_xray_active === false);
        await waitForSettledCanvasFrame(seqBefore);

        // Jump to final step and verify Eye (#btn-xray) produces real pixel delta while keeping dashed signature
        seqBefore = await getFrameSeq();
        await page.locator("#dock-steps-ul .step-row").last().click();
        await waitForSettledCanvasFrame(seqBefore);
        const finalOffPng = await canvasBox.screenshot();

        seqBefore = await getFrameSeq();
        await page.locator("#btn-xray").click();
        await page.waitForFunction(() => (window as unknown as { __geo3d_xray_active?: boolean }).__geo3d_xray_active === true);
        await waitForSettledCanvasFrame(seqBefore);
        const finalOnPng = await canvasBox.screenshot();
        expect(Buffer.compare(finalOffPng, finalOnPng)).not.toBe(0);
        const hasDashSignature = await page.evaluate(() => {
          const sig = (window as unknown as { __geo3d_edge_dash_signature?: Record<string, string[]> }).__geo3d_edge_dash_signature;
          if (!sig || typeof sig !== "object") return false;
          const allTokens = Object.values(sig).flat();
          return allTokens.includes("HIDDEN_DASHED") && allTokens.includes("VISIBLE_SOLID");
        });
        expect(hasDashSignature).toBe(true);

        // Select an entity and toggle Xem quan he, then click #btn-reset-view -> selection + relation stay intact
        await page.locator(".dock-entity-chip").first().click();
        await page.waitForTimeout(120);
        const selectedBeforeReset = await page.evaluate(
          () => (window as unknown as { __geo3d_selected_id?: string | null }).__geo3d_selected_id ?? null,
        );
        expect(selectedBeforeReset).not.toBeNull();
        const relBtn = page.locator('[data-context-action="relations"]');
        if ((await relBtn.count()) > 0) {
          await relBtn.click();
          await page.waitForTimeout(100);
          expect(await relBtn.getAttribute("aria-pressed")).toBe("true");
        }

        await page.locator("#btn-reset-pos").click();
        await page.waitForTimeout(180);
        const selectedAfterReset = await page.evaluate(
          () => (window as unknown as { __geo3d_selected_id?: string | null }).__geo3d_selected_id ?? null,
        );
        expect(selectedAfterReset).toBe(selectedBeforeReset);
        if ((await relBtn.count()) > 0) {
          expect(await relBtn.getAttribute("aria-pressed")).toBe("true");
        }

        // Open #btn-display-pop, toggle #chk-axes & #chk-shell, then reset display opts
        await page.locator("#btn-display-pop").click();
        expect(await page.locator("#tb-display-pop.is-open").count()).toBe(1);
        const axesBefore = await page.evaluate(
          () => (window as unknown as { __geo3d_axes_visible?: boolean }).__geo3d_axes_visible,
        );
        await page.locator("#chk-axes").click();
        await page.waitForTimeout(120);
        const axesAfter = await page.evaluate(
          () => (window as unknown as { __geo3d_axes_visible?: boolean }).__geo3d_axes_visible,
        );
        expect(axesAfter).not.toBe(axesBefore);

        await page.locator("#chk-shell").click();
        await page.waitForTimeout(100);
        expect(await page.evaluate(() => (window as unknown as { __geo3d_shell_visible?: boolean }).__geo3d_shell_visible)).toBe(false);
        expect(await page.locator("#btn-display-pop").getAttribute("data-modified")).toBe("true");
        expect(await page.locator("#btn-display-pop").evaluate((el) => el.classList.contains("is-dirty") && getComputedStyle(el, "::after").backgroundColor)).toBe("rgb(0, 117, 222)");
        await page.locator("#btn-reset-display-opts").click();
        await page.waitForTimeout(120);
        expect(await page.locator("#btn-display-pop").getAttribute("data-modified")).toBe("false");
        expect(await page.locator("#btn-display-pop").evaluate((el) => el.classList.contains("is-dirty"))).toBe(false);
        expect(await page.evaluate(() => (window as unknown as { __geo3d_shell_visible?: boolean }).__geo3d_shell_visible)).toBe(true);
        expect(await page.evaluate(() => (window as unknown as { __geo3d_axes_visible?: boolean }).__geo3d_axes_visible)).toBe(axesBefore);

        // Toggle #btn-geo-custom-pop -> check Tùy chỉnh hình naming & stage bounds -> verify Eye X-Ray + sliders with zero accumulation -> reset defaults without disturbing step/selection/relations/xray
        await page.locator("#btn-geo-custom-pop").click();
        expect(await page.locator("#tb-geo-custom-pop.open").count()).toBe(1);
        expect(await page.locator("#tb-geo-custom-pop .geo-custom-pop-title span").first().innerText()).toBe("Tùy chỉnh hình");
        expect(await page.locator("#tb-geo-custom-pop input[disabled]").count()).toBe(0);

        const boundsCheck = await page.evaluate(() => {
          const stage = document.getElementById("stage-3d-box")?.getBoundingClientRect();
          const pop = document.getElementById("tb-geo-custom-pop")?.getBoundingClientRect();
          return Boolean(
            stage &&
            pop &&
            pop.left >= stage.left - 1 &&
            pop.right <= stage.right + 1 &&
            pop.top >= stage.top - 1 &&
            pop.bottom <= stage.bottom + 1,
          );
        });
        expect(boundsCheck).toBe(true);

        // Currently xray is true (from line 185); turn it OFF first, set sliders to 28% / 20%
        seqBefore = await getFrameSeq();
        await page.locator("#btn-xray").click();
        await page.waitForFunction(() => (window as unknown as { __geo3d_xray_active?: boolean }).__geo3d_xray_active === false);
        await page.locator("#slider-shell-opacity").fill("28");
        await page.locator("#slider-plane-opacity").fill("20");
        await page.waitForFunction(() => (window as unknown as { __geo3d_shell_opacity_pct?: number }).__geo3d_shell_opacity_pct === 28 && (window as unknown as { __geo3d_plane_opacity_pct?: number }).__geo3d_plane_opacity_pct === 20);
        await waitForSettledCanvasFrame(seqBefore);
        const xrayOffCustomPng = await canvasBox.screenshot();

        // Turn Eye X-Ray ON, adjust sliders to 22% / 16%
        seqBefore = await getFrameSeq();
        await page.locator("#btn-xray").click();
        await page.waitForFunction(() => (window as unknown as { __geo3d_xray_active?: boolean }).__geo3d_xray_active === true);
        await page.locator("#slider-shell-opacity").fill("22");
        await page.locator("#slider-plane-opacity").fill("16");
        await page.waitForFunction(() => (window as unknown as { __geo3d_shell_opacity_pct?: number }).__geo3d_shell_opacity_pct === 22 && (window as unknown as { __geo3d_plane_opacity_pct?: number }).__geo3d_plane_opacity_pct === 16);
        await waitForSettledCanvasFrame(seqBefore);
        expect(await page.locator("#btn-geo-custom-pop").getAttribute("data-modified")).toBe("true");
        expect(await page.locator("#btn-geo-custom-pop").evaluate((el) => getComputedStyle(el, "::after").backgroundColor)).toBe("rgb(0, 117, 222)");
        // Collapse while multiple settings modified -> strictly ONE blue dot replacing 3D tag, no width shift > 1px
        await page.locator("#btn-geo-custom-pop").click();
        await page.locator("#btn-tb-collapse").click();
        expect(await page.locator("#floating-toolbar-3d").getAttribute("data-toolbar-modified")).toBe("true");
        expect(await page.locator("#toolbar-3d-collapsed .tb-modified-dot").count()).toBe(1);
        expect(await page.locator("#toolbar-3d-collapsed .tb-compact-3d-tag").count()).toBe(0);
        expect(await page.locator("#btn-tb-expand").getAttribute("aria-label")).toContain("đang có thiết lập khác mặc định");
        expect(await page.locator("#p-dot-xray").count()).toBe(0);
        expect(await page.locator("#tb-preserved-dots").count()).toBe(0);
        const multiModifiedBox = await page.locator("#toolbar-3d-collapsed").boundingBox();
        expect(Math.abs((multiModifiedBox?.width ?? 0) - defaultCollapsedBox!.width)).toBeLessThanOrEqual(1);
        await page.locator("#btn-tb-expand").click();
        await page.locator("#btn-geo-custom-pop").click();
        const xrayOnCustomPng = await canvasBox.screenshot();
        expect(Buffer.compare(xrayOffCustomPng, xrayOnCustomPng)).not.toBe(0);

        // Turn OFF, capture reference PNG, then cycle X-Ray ON/OFF 5 times and verify zero pixel/opacity accumulation
        seqBefore = await getFrameSeq();
        await page.locator("#btn-xray").click();
        await page.waitForFunction(() => (window as unknown as { __geo3d_xray_active?: boolean }).__geo3d_xray_active === false);
        await waitForSettledCanvasFrame(seqBefore);
        await page.waitForTimeout(160);
        const firstOff22Png = await canvasBox.screenshot();

        for (let i = 0; i < 5; i += 1) {
          seqBefore = await getFrameSeq();
          await page.locator("#btn-xray").click();
          await page.waitForFunction(() => (window as unknown as { __geo3d_xray_active?: boolean }).__geo3d_xray_active === true);
          await waitForSettledCanvasFrame(seqBefore);
          seqBefore = await getFrameSeq();
          await page.locator("#btn-xray").click();
          await page.waitForFunction(() => (window as unknown as { __geo3d_xray_active?: boolean }).__geo3d_xray_active === false);
          await waitForSettledCanvasFrame(seqBefore);
        }
        await page.waitForTimeout(160);
        const fifthOff22Png = await canvasBox.screenshot();
        expect(Buffer.compare(firstOff22Png, fifthOff22Png)).toBe(0);
        expect(await page.locator("#val-shell-opacity").innerText()).toBe("22%");
        expect(await page.locator("#val-plane-opacity").innerText()).toBe("16%");

        // Turn X-Ray back ON, then click Đặt lại (#btn-reset-geo-custom): resets ONLY sliders to 12%/8%, keeps xray=true & selected_id & relation intact
        await page.locator("#btn-xray").click();
        await page.waitForFunction(() => (window as unknown as { __geo3d_xray_active?: boolean }).__geo3d_xray_active === true);
        await page.locator("#btn-reset-geo-custom").click();
        await page.waitForTimeout(120);
        expect(await page.locator("#btn-geo-custom-pop").getAttribute("data-modified")).toBe("false");
        expect(await page.locator("#val-shell-opacity").innerText()).toBe("12%");
        expect(await page.locator("#val-plane-opacity").innerText()).toBe("8%");
        expect(await page.locator("#btn-xray").getAttribute("aria-pressed")).toBe("true");
        expect(await page.evaluate(() => (window as unknown as { __geo3d_selected_id?: string | null }).__geo3d_selected_id ?? null)).toBe(selectedBeforeReset);
        if ((await relBtn.count()) > 0) {
          expect(await relBtn.getAttribute("aria-pressed")).toBe("true");
        }

        // Collapse while xray still active (partial revert): blue dot persists; then turn xray off and verify auto-restore of "3D"
        await page.locator("#btn-tb-collapse").click();
        expect(await page.locator("#toolbar-3d-collapsed.is-visible").count()).toBe(1);
        expect(await page.locator("#toolbar-3d-collapsed .tb-modified-dot").count()).toBe(1);
        expect(await page.locator("#toolbar-3d-collapsed .tb-compact-3d-tag").count()).toBe(0);
        await page.locator("#btn-tb-expand").click();
        expect(await page.locator("#toolbar-3d-collapsed.is-visible").count()).toBe(0);
        await page.locator("#btn-xray").click();
        await page.waitForFunction(() => (window as unknown as { __geo3d_xray_active?: boolean }).__geo3d_xray_active === false);
        await page.locator("#btn-tb-collapse").click();
        expect(await page.locator("#floating-toolbar-3d").getAttribute("data-toolbar-modified")).toBe("false");
        expect(await page.locator("#toolbar-3d-collapsed .tb-modified-dot").count()).toBe(0);
        expect(await page.locator("#toolbar-3d-collapsed .tb-compact-3d-tag").count()).toBe(1);
        const revertedCollapsedBox = await page.locator("#toolbar-3d-collapsed").boundingBox();
        expect(Math.abs((revertedCollapsedBox?.width ?? 0) - defaultCollapsedBox!.width)).toBeLessThanOrEqual(1);

        expect(pageErrors).toEqual([]);
      } finally {
        await browser.close();
      }
    },
    45_000,
  );

  it("derives single-source semantic state accurately for all 13 toolbar settings including Oxyz showAxes defaults and partial/full reverts", () => {
    const baseNonOxyz = makeDefaultDisplayState(false);
    expect(deriveToolbarSemanticState(baseNonOxyz, false)).toEqual({
      isXrayModified: false,
      isDisplayOptsModified: false,
      isGeoParamsModified: false,
      hasModifiedSettings: false,
    });

    const baseOxyz = makeDefaultDisplayState(true);
    expect(deriveToolbarSemanticState(baseOxyz, true).hasModifiedSettings).toBe(false);
    expect(deriveToolbarSemanticState({ ...baseOxyz, showAxes: false }, true)).toEqual({
      isXrayModified: false,
      isDisplayOptsModified: true,
      isGeoParamsModified: false,
      hasModifiedSettings: true,
    });

    expect(deriveToolbarSemanticState({ ...baseNonOxyz, xray: true }, false)).toEqual({
      isXrayModified: true,
      isDisplayOptsModified: false,
      isGeoParamsModified: false,
      hasModifiedSettings: true,
    });

    const displayBoolToggles: Array<keyof ToolbarDisplayState> = [
      "showShell",
      "showVertexLabels",
      "showDimensionLabels",
      "showPlane",
      "showSection",
      "hinhPhu",
      "showAxes",
      "luoi",
      "showRightAngles",
      "showDashedHidden",
    ];
    for (const key of displayBoolToggles) {
      const flipped = { ...baseNonOxyz, [key]: !baseNonOxyz[key] };
      const sem = deriveToolbarSemanticState(flipped, false);
      expect(sem).toEqual({
        isXrayModified: false,
        isDisplayOptsModified: true,
        isGeoParamsModified: false,
        hasModifiedSettings: true,
      });
    }

    expect(deriveToolbarSemanticState({ ...baseNonOxyz, shellOpacityPct: 24 }, false)).toEqual({
      isXrayModified: false,
      isDisplayOptsModified: false,
      isGeoParamsModified: true,
      hasModifiedSettings: true,
    });
    expect(deriveToolbarSemanticState({ ...baseNonOxyz, planeOpacityPct: 16 }, false).isGeoParamsModified).toBe(true);

    // Partial revert keeps hasModifiedSettings true; full revert clears it
    const multi = { ...baseNonOxyz, xray: true, showShell: false, shellOpacityPct: 20 };
    expect(deriveToolbarSemanticState(multi, false).hasModifiedSettings).toBe(true);
    expect(deriveToolbarSemanticState({ ...multi, xray: false }, false).hasModifiedSettings).toBe(true);
    expect(deriveToolbarSemanticState({ ...multi, xray: false, showShell: true, shellOpacityPct: 12 }, false).hasModifiedSettings).toBe(false);
  });
});
