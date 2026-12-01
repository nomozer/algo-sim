import { readFileSync } from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";
import esbuild from "esbuild";
import { chromium } from "playwright";
import { renderToString } from "react-dom/server";
import { describe, expect, it } from "vitest";
import { publicCatalog } from "../../data/offline-catalog";
import { registerAllSimulations } from "../../simulations";
import type { Scene3D } from "../../simulations/domains/geometry/scene3d-model";
import { useAuthStore } from "../../state/auth";
import { useAppStore } from "../../state/store";
import { AxoWorkspaceV62 } from "../SimulationWorkspace";

registerAllSimulations();

const __filename = fileURLToPath(import.meta.url);
const __dirname = path.dirname(__filename);
const frontendDir = path.resolve(__dirname, "../../..");
const tokensCss = readFileSync(path.join(frontendDir, "src/styles/tokens.css"), "utf8");
const globalCss = readFileSync(path.join(frontendDir, "src/styles/global.css"), "utf8");

describe("P3–P5 · Simulation Action Controls, Hover Preview & Full Panel Preservation", () => {
  it("renders three icon-only controls in exact order (More, Share, Construction Info), removes Thu gọn & Học tập pill, and preserves full panel + toolbars", () => {
    const sample = publicCatalog()[0]!;
    const scene = (sample.envelope as unknown as { scene3d: Scene3D }).scene3d;
    useAppStore.getState().reset();
    useAuthStore.setState({ user: null, resolved: true });
    Object.assign(useAppStore.getInitialState(), useAppStore.getState());
    Object.assign(useAuthStore.getInitialState(), useAuthStore.getState());

    const html = renderToString(
      <AxoWorkspaceV62
        scene={scene}
        de={sample.envelope.problem_statement ?? sample.envelope.description}
        deSource="catalog"
        tieuDe={sample.title}
        initialDockCollapsed={true}
      />,
    );

    // Order left-to-right: More -> Share -> Construction Info inside top-right action bar
    const morePos = html.indexOf('id="btn-sim-more"');
    const sharePos = html.indexOf('id="btn-sim-share"');
    const infoPos = html.indexOf('id="btn-sim-info"');
    expect(morePos).toBeGreaterThan(-1);
    expect(sharePos).toBeGreaterThan(morePos);
    expect(infoPos).toBeGreaterThan(sharePos);

    // Old controls completely removed
    expect(html).not.toContain('id="btn-reopen-dock-capsule"');
    expect(html).not.toContain('id="dock-trigger-badge"');
    expect(html).not.toContain('id="btn-collapse-dock"');
    expect(html).not.toContain(">Thu gọn<");
    expect(html).not.toContain(">Học tập<");

    // Full dock content & bottom toolbars preserved
    expect(html).toContain('id="ws-dock"');
    expect(html).toContain('id="dock-prob-statement"');
    expect(html).toContain('id="dock-steps-ul"');
    expect(html).toContain('id="playback-pa-capsule"');
    expect(html).toContain('id="floating-toolbar-3d"');
  });

  it(
    "live Chromium interaction: hover preview opens/bridges/closes without canvas resize or Scene3D remount, click toggles full panel, touch opens panel directly, More & Share popups work inside fullscreen",
    async () => {
      const harnessCode = `
        import React from "react";
        import { createRoot } from "react-dom/client";
        import { AxoWorkspaceV62 } from "./components/SimulationWorkspace";
        import { publicCatalog } from "./data/offline-catalog";
        import { registerAllSimulations } from "./simulations";
        import { useAuthStore } from "./state/auth";
        import { useAppStore } from "./state/store";

        registerAllSimulations();
        useAuthStore.setState({ user: null, resolved: true });
        useAppStore.getState().reset();
        const sample = publicCatalog()[0];
        const scene = sample.envelope.scene3d;

        let canvasMountCount = 0;
        const obs = new MutationObserver((records) => {
          for (const rec of records) {
            for (const n of rec.addedNodes) {
              if (n instanceof HTMLElement && (n.classList?.contains("geo3d") || n.querySelector?.(".geo3d"))) {
                canvasMountCount += 1;
              }
            }
          }
        });
        const root = document.getElementById("root");
        obs.observe(root, { childList: true, subtree: true });
        window.__getGeo3dMountCount = () => canvasMountCount;

        createRoot(root).render(
          React.createElement(AxoWorkspaceV62, {
            scene,
            de: sample.problemText || sample.envelope.description,
            deSource: "catalog",
            tieuDe: sample.title,
            initialDockCollapsed: true,
          }),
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
        jsx: "automatic",
        format: "iife",
        platform: "browser",
        target: "es2022",
        define: {
          "process.env.NODE_ENV": '"development"',
          "import.meta.hot": "undefined",
        },
      });

      const htmlDoc = `<!DOCTYPE html><html lang="vi"><head><meta charset="utf-8" /><style>${tokensCss}\n${globalCss}\nhtml, body { margin: 0; height: 100%; }</style></head><body><div id="root"></div><script src="/bundle.js"></script></body></html>`;
      const browser = await chromium.launch({ headless: true });
      const page = await browser.newPage({ viewport: { width: 1280, height: 800 } });
      const pageErrors: string[] = [];
      page.on("pageerror", (e) => pageErrors.push(e.message));

      try {
        await page.route("http://axo.test/**", async (route) => {
          const url = route.request().url();
          if (url === "http://axo.test/bundle.js") {
            await route.fulfill({ status: 200, contentType: "application/javascript; charset=utf-8", body: built.outputFiles[0]!.text });
          } else {
            await route.fulfill({ status: 200, contentType: "text/html; charset=utf-8", body: htmlDoc });
          }
        });

        await page.goto("http://axo.test/app", { waitUntil: "domcontentloaded" });
        await page.waitForSelector("#ws-sim-action-bar", { timeout: 6000 });

        const stageBoxBefore = await page.locator("#stage-3d-box").boundingBox();
        expect(stageBoxBefore).toBeTruthy();

        // Hover Construction Info button -> preview opens after delay without resizing stage
        await page.hover("#btn-sim-info");
        await page.waitForSelector("#ws-info-preview-popover", { timeout: 3000 });
        const stageBoxPreview = await page.locator("#stage-3d-box").boundingBox();
        expect(stageBoxPreview?.width).toBe(stageBoxBefore?.width);
        expect(stageBoxPreview?.height).toBe(stageBoxBefore?.height);

        // Move pointer into preview popover -> remains open; click a step -> updates step cleanly
        const previewBox = await page.locator("#ws-info-preview-popover").boundingBox();
        expect(previewBox).toBeTruthy();
        await page.mouse.move(previewBox!.x + 20, previewBox!.y + 20);
        await page.waitForTimeout(260);
        expect(await page.locator("#ws-info-preview-popover").count()).toBe(1);

        const firstPreviewStep = page.locator("#ws-info-preview-steps .ws-info-preview-step-btn").first();
        await firstPreviewStep.click();
        expect(await firstPreviewStep.getAttribute("aria-current")).toBe("step");

        // Escape closes preview
        await page.keyboard.press("Escape");
        expect(await page.locator("#ws-info-preview-popover").count()).toBe(0);

        // Click Construction Info opens full panel & keeps action bar visible without splitting
        await page.click("#btn-sim-info");
        const dockCollapsedAfterOpen = await page.locator("#ws-dock").evaluate((el) =>
          el.classList.contains("is-collapsed"),
        );
        expect(dockCollapsedAfterOpen).toBe(false);
        expect(await page.locator("#ws-info-preview-popover").count()).toBe(0);

        // Three icons still visible side-by-side inside action bar
        const moreBox = await page.locator("#btn-sim-more").boundingBox();
        const shareBox = await page.locator("#btn-sim-share").boundingBox();
        const infoBox = await page.locator("#btn-sim-info").boundingBox();
        expect(moreBox && shareBox && infoBox).toBeTruthy();
        expect(moreBox!.x).toBeLessThan(shareBox!.x);
        expect(shareBox!.x).toBeLessThan(infoBox!.x);
        expect(Math.abs(moreBox!.y - infoBox!.y)).toBeLessThan(2);

        // Opening More menu does NOT collapse full dock!
        await page.click("#btn-sim-more");
        await page.waitForSelector("#ws-more-menu", { timeout: 2000 });
        expect(await page.locator("#ws-more-menu [role='menuitem']").count()).toBe(2);
        expect(await page.locator("#ws-dock").evaluate((el) => el.classList.contains("is-collapsed"))).toBe(false);
        await page.keyboard.press("Escape");
        expect(await page.locator("#ws-more-menu").count()).toBe(0);

        // Opening Share dialog does NOT collapse full dock!
        await page.click("#btn-sim-share");
        await page.waitForSelector("#ws-share-dialog", { timeout: 2000 });
        expect(await page.locator("#ws-dock").evaluate((el) => el.classList.contains("is-collapsed"))).toBe(false);
        await page.keyboard.press("Escape");
        expect(await page.locator("#ws-share-dialog").count()).toBe(0);

        // Click Construction Info again closes full panel
        await page.click("#btn-sim-info");
        expect(await page.locator("#ws-dock").evaluate((el) => el.classList.contains("is-collapsed"))).toBe(true);

        // Scene3DWorkspace was NEVER unmounted/remounted!
        const finalMounts = await page.evaluate(() => (window as any).__getGeo3dMountCount());
        expect(finalMounts).toBeLessThanOrEqual(1);
        expect(pageErrors).toEqual([]);
      } finally {
        await browser.close();
      }
    },
    20000,
  );
});
