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

describe("Stages M–O · Compact 2-Icon Action Bar, Toolbar Study Dock & Mobile Sheet Controls", () => {
  it("renders compact 2-icon bar (More, Share), removes btn-sim-info & preview popover, and enforces role permissions", () => {
    const sample = publicCatalog()[0]!;
    const scene = (sample.envelope as unknown as { scene3d: Scene3D }).scene3d;
    useAppStore.getState().reset();
    useAppStore.getState().openSampleById(sample.id);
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

    const morePos = html.indexOf('id="btn-sim-more"');
    const sharePos = html.indexOf('id="btn-sim-share"');
    expect(morePos).toBeGreaterThan(-1);
    expect(sharePos).toBeGreaterThan(morePos);

    // Removed Stage M/N controls + Stage W moved Study Dock toggle out of toolbar
    expect(html).not.toContain('id="btn-sim-info"');
    expect(html).not.toContain('id="ws-info-preview-popover"');
    expect(html).not.toContain('id="btn-reopen-dock-capsule"');
    expect(html).not.toContain('id="dock-trigger-badge"');
    expect(html).not.toContain('id="btn-collapse-dock"');
    expect(html).not.toContain('id="btn-tb-study-dock"');

    // Stage W Study Dock mobile badge, and dock preserved
    expect(html).toContain('id="canvas-mobile-prob-badge"');
    expect(html).toContain('id="ws-dock"');
    expect(html).toContain('id="dock-prob-statement"');
    expect(html).toContain('id="dock-steps-ul"');
    expect(html).toContain('id="playback-pa-capsule"');
    expect(html).toContain('id="floating-toolbar-3d"');

    // Read-only shared mode keeps #btn-sim-more (for Save & Study Info) + Share
    const sharedHtml = renderToString(
      <AxoWorkspaceV62
        scene={scene}
        de={sample.envelope.problem_statement ?? sample.envelope.description}
        deSource="catalog"
        tieuDe={sample.title}
        readOnlyShared={true}
        sharedMeta={{ shareId: "share-readonly-1" }}
      />,
    );
    expect(sharedHtml).toContain('id="btn-sim-more"');
    expect(sharedHtml).toContain('id="btn-sim-share"');
  });

  it(
    "live Chromium desktop & mobile interaction: toolbar Study Dock toggle without remount, 3-item personal menu, mobile bottom-sheet badge & draggable toolbar",
    async () => {
      const harnessCode = `
        import React from "react";
        import { createRoot } from "react-dom/client";
        import { AxoWorkspaceV62 } from "./components/SimulationWorkspace";
        import { publicCatalog } from "./data/offline-catalog";
        import { historyStore } from "./state/history";
        import { registerAllSimulations } from "./simulations";
        import { useAuthStore } from "./state/auth";
        import { useAppStore } from "./state/store";

        registerAllSimulations();
        useAuthStore.setState({ user: { id: 2, email: "teacher@axo.edu.vn", displayName: "GV Test", role: "teacher" }, resolved: true });
        useAppStore.getState().reset();
        const sample = publicCatalog()[0];
        const scene = sample.envelope.scene3d;
        const hist = historyStore.record(
          sample.envelope,
          "Cho hình chóp S.ABCD có SA vuông góc với đáy.",
          "hist-action-test-1",
        );
        useAppStore.setState({
          active: {
            kind: "simulation",
            id: hist.id,
            title: hist.title,
            problemText: hist.originalInput ?? "Cho hình chóp S.ABCD có SA vuông góc với đáy.",
            createdAt: hist.createdAt,
            updatedAt: hist.updatedAt,
            isSample: false,
            envelope: sample.envelope,
          },
          activeSampleId: null,
          activeHistoryId: hist.id,
        });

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
            de: hist.originalInput,
            deSource: "user",
            tieuDe: hist.title,
            initialDockCollapsed: true,
            readOnlyShared: new URLSearchParams(window.location.search).get("readonly") === "1",
            sharedMeta:
              new URLSearchParams(window.location.search).get("readonly") === "1"
                ? { shareId: "share-test" }
                : null,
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
        platform: "browser",
        target: "es2022",
        define: {
          "process.env.NODE_ENV": '"development"',
          "import.meta.hot": "undefined",
        },
      });

      const htmlDoc = `<!DOCTYPE html><html lang="vi"><head><meta charset="utf-8" /><style>${tokensCss}\n${globalCss}\nhtml, body { margin: 0; height: 100%; }</style></head><body><div id="root"></div><script type="module" src="/bundle.js"></script></body></html>`;

      const browser = await chromium.launch({ headless: true });
      const desktopContext = await browser.newContext({ viewport: { width: 1280, height: 800 } });
      const page = await desktopContext.newPage();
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

        // Compact 2-icon bar without Quick-preview on hover
        expect(await page.locator("#btn-sim-info").count()).toBe(0);
        const moreBox = await page.locator("#btn-sim-more").boundingBox();
        const shareBox = await page.locator("#btn-sim-share").boundingBox();
        expect(moreBox && shareBox).toBeTruthy();
        expect(moreBox!.x).toBeLessThan(shareBox!.x);
        expect(Math.round(moreBox!.height)).toBe(30);
        expect(Math.round(moreBox!.width)).toBe(30);
        const deskBeforeSize = await page.evaluate(() => {
          const b = document.getElementById("btn-sim-more");
          if (!b) return null;
          const cs = getComputedStyle(b, "::before");
          return { w: cs.width, h: cs.height };
        });
        expect(deskBeforeSize).toEqual({ w: "30px", h: "30px" });
        await page.hover("#btn-sim-share");
        await page.waitForTimeout(260);
        expect(await page.locator("#ws-info-preview-popover").count()).toBe(0);

        // Management Menu: clean Notion Light Mode 5-item menu (Ghim, Đổi tên, Lưu vào thư viện, Hiện/Ẩn thông tin dựng hình, Xóa)
        await page.click("#btn-sim-more");
        await page.waitForSelector("#ws-more-menu", { timeout: 2000 });
        expect(await page.locator("#ws-more-menu [role='menuitem']").count()).toBe(5);
        expect(await page.locator("#btn-export-png").count()).toBe(0);
        expect(await page.locator("#btn-export-pdf").count()).toBe(0);
        expect(await page.locator("#btn-tb-study-dock").count()).toBe(0);
        expect(await page.locator("#ws-more-menu").textContent()).toContain("Lưu vào thư viện");
        expect(await page.locator("#ws-more-menu").textContent()).toContain("Hiện thông tin dựng hình");

        // Toggle Study Dock open via Management Menu without remounting
        await page.click("#btn-ws-manage-study-info");
        expect(await page.locator("#ws-more-menu").count()).toBe(0);
        expect(await page.locator("#ws-dock").evaluate((el) => el.classList.contains("is-collapsed"))).toBe(false);

        // Share dialog opens cleanly without collapsing Study Dock
        await page.click("#btn-sim-share");
        await page.waitForSelector("#ws-share-dialog", { timeout: 2000 });
        expect(await page.locator("#ws-dock").evaluate((el) => el.classList.contains("is-collapsed"))).toBe(false);
        await page.keyboard.press("Escape");
        expect(await page.locator("#ws-share-dialog").count()).toBe(0);

        // Toggle Study Dock closed via Management Menu
        await page.click("#btn-sim-more");
        await page.waitForSelector("#ws-more-menu", { timeout: 2000 });
        await page.click("#btn-ws-manage-study-info");
        expect(await page.locator("#ws-dock").evaluate((el) => el.classList.contains("is-collapsed"))).toBe(true);
        const finalMounts = await page.evaluate(() => (window as unknown as { __getGeo3dMountCount: () => number }).__getGeo3dMountCount());
        expect(finalMounts).toBeLessThanOrEqual(1);

        // Mobile 390x844 touch checks: clickable prob badge opens Bottom Sheet, drag grip moves toolbar & double-click resets
        const mobileContext = await browser.newContext({ viewport: { width: 390, height: 844 }, hasTouch: true });
        const mPage = await mobileContext.newPage();
        mPage.on("pageerror", (e) => pageErrors.push(e.message));
        await mPage.route("http://axo.test/**", async (route) => {
          const url = route.request().url();
          if (url === "http://axo.test/bundle.js") {
            await route.fulfill({ status: 200, contentType: "application/javascript; charset=utf-8", body: built.outputFiles[0]!.text });
          } else {
            await route.fulfill({ status: 200, contentType: "text/html; charset=utf-8", body: htmlDoc });
          }
        });
        await mPage.goto("http://axo.test/app", { waitUntil: "domcontentloaded" });
        await mPage.waitForSelector("#canvas-mobile-prob-badge", { timeout: 6000 });

        // AK2: Mobile 390x844 maintains >=44x44px hitboxes while compacting visual pressed/active background to 30x30px with 0px layout shift
        const mobBeforeAct = await mPage.evaluate(() => {
          const m = document.getElementById("btn-sim-more");
          const s = document.getElementById("btn-sim-share");
          if (!m || !s) return null;
          const mr = m.getBoundingClientRect();
          const sr = s.getBoundingClientRect();
          const mb = getComputedStyle(m, "::before");
          return {
            mw: Math.round(mr.width),
            mh: Math.round(mr.height),
            mx: mr.x,
            my: mr.y,
            sw: Math.round(sr.width),
            sh: Math.round(sr.height),
            sx: sr.x,
            ownBg: getComputedStyle(m).backgroundColor,
            beforeW: mb.width,
            beforeH: mb.height,
          };
        });
        expect(mobBeforeAct).toMatchObject({
          mw: 44,
          mh: 44,
          sw: 44,
          sh: 44,
          ownBg: "rgba(0, 0, 0, 0)",
          beforeW: "30px",
          beforeH: "30px",
        });

        await mPage.click("#btn-sim-more");
        await mPage.waitForSelector("#ws-more-menu", { timeout: 2000 });
        await mPage.waitForTimeout(220);
        const mobActiveMore = await mPage.evaluate(() => {
          const m = document.getElementById("btn-sim-more");
          const s = document.getElementById("btn-sim-share");
          if (!m || !s) return null;
          const mr = m.getBoundingClientRect();
          const sr = s.getBoundingClientRect();
          const mb = getComputedStyle(m, "::before");
          return {
            mx: mr.x,
            my: mr.y,
            sx: sr.x,
            ownBg: getComputedStyle(m).backgroundColor,
            beforeW: mb.width,
            beforeH: mb.height,
            beforeBg: mb.backgroundColor,
          };
        });
        expect(mobActiveMore).toMatchObject({
          ownBg: "rgba(0, 0, 0, 0)",
          beforeW: "30px",
          beforeH: "30px",
          beforeBg: "rgba(15, 23, 42, 0.08)",
        });
        expect(Math.abs(mobActiveMore!.mx - mobBeforeAct!.mx)).toBeLessThanOrEqual(0.1);
        expect(Math.abs(mobActiveMore!.my - mobBeforeAct!.my)).toBeLessThanOrEqual(0.1);
        expect(Math.abs(mobActiveMore!.sx - mobBeforeAct!.sx)).toBeLessThanOrEqual(0.1);
        await mPage.keyboard.press("Escape");

        // Hold Share button pressed (:active) -> compact 30x30 neutral gray ::before, transparent own bg, 0px layout shift
        const mShareBox = await mPage.locator("#btn-sim-share").boundingBox();
        await mPage.mouse.move(mShareBox!.x + mShareBox!.width / 2, mShareBox!.y + mShareBox!.height / 2);
        await mPage.mouse.down();
        await mPage.waitForTimeout(220);
        const mobSharePressed = await mPage.evaluate(() => {
          const s = document.getElementById("btn-sim-share");
          if (!s) return null;
          const sr = s.getBoundingClientRect();
          const sb = getComputedStyle(s, "::before");
          return {
            sx: sr.x,
            ownBg: getComputedStyle(s).backgroundColor,
            beforeW: sb.width,
            beforeH: sb.height,
            beforeBg: sb.backgroundColor,
          };
        });
        expect(mobSharePressed).toMatchObject({
          ownBg: "rgba(0, 0, 0, 0)",
          beforeW: "30px",
          beforeH: "30px",
          beforeBg: "rgba(15, 23, 42, 0.11)",
        });
        expect(Math.abs(mobSharePressed!.sx - mobBeforeAct!.sx)).toBeLessThanOrEqual(0.1);
        await mPage.mouse.up();
        await mPage.keyboard.press("Escape").catch(() => {});

        // Tablet 768x1024 touch check: >=44x44 hitbox with 32x32 compact visual surface
        await mPage.setViewportSize({ width: 768, height: 1024 });
        await mPage.waitForTimeout(120);
        await mPage.click("#btn-sim-more");
        await mPage.waitForSelector("#ws-more-menu", { timeout: 2000 });
        await mPage.waitForTimeout(220);
        const tabActiveMore = await mPage.evaluate(() => {
          const m = document.getElementById("btn-sim-more");
          if (!m) return null;
          const mr = m.getBoundingClientRect();
          const mb = getComputedStyle(m, "::before");
          return {
            mw: Math.round(mr.width),
            mh: Math.round(mr.height),
            ownBg: getComputedStyle(m).backgroundColor,
            beforeW: mb.width,
            beforeH: mb.height,
            beforeBg: mb.backgroundColor,
          };
        });
        expect(tabActiveMore).toMatchObject({
          mw: 44,
          mh: 44,
          ownBg: "rgba(0, 0, 0, 0)",
          beforeW: "32px",
          beforeH: "32px",
          beforeBg: "rgba(15, 23, 42, 0.08)",
        });
        await mPage.keyboard.press("Escape");
        await mPage.setViewportSize({ width: 390, height: 844 });
        await mPage.waitForTimeout(120);

        expect(await mPage.locator("#ws-body").getAttribute("data-sheet-snap")).toBe("closed");
        await mPage.click("#canvas-mobile-prob-badge");
        await mPage.waitForTimeout(150);
        expect(await mPage.locator("#ws-body").getAttribute("data-sheet-snap")).toBe("partial");
        await mPage.click("#btn-sheet-close");
        await mPage.waitForTimeout(150);
        expect(await mPage.locator("#ws-body").getAttribute("data-sheet-snap")).toBe("closed");

        const gripBox = await mPage.locator("#tb-drag-grip-collapsed").boundingBox();
        const tbBefore = await mPage.locator("#floating-toolbar-3d").boundingBox();
        expect(gripBox && gripBox.width > 0 && gripBox.height > 0).toBe(true);
        expect(tbBefore).toBeTruthy();
        await mPage.mouse.move(gripBox!.x + gripBox!.width / 2, gripBox!.y + gripBox!.height / 2);
        await mPage.mouse.down();
        await mPage.mouse.move(gripBox!.x + gripBox!.width / 2 + 28, gripBox!.y + gripBox!.height / 2 - 42, { steps: 5 });
        await mPage.mouse.up();
        await mPage.waitForTimeout(80);
        const tbMoved = await mPage.locator("#floating-toolbar-3d").boundingBox();
        expect(Math.hypot((tbMoved?.x ?? 0) - tbBefore!.x, (tbMoved?.y ?? 0) - tbBefore!.y)).toBeGreaterThan(15);

        await mPage.locator("#tb-drag-grip-collapsed").dblclick();
        await mPage.waitForTimeout(80);
        const tbReset = await mPage.locator("#floating-toolbar-3d").boundingBox();
        expect(Math.abs((tbReset?.y ?? 0) - tbBefore!.y)).toBeLessThan(4);

        await mobileContext.close();

        // Read-only shared mobile mount: zero React #185 infinite loop, canvas renders, More shows ONLY Save & Study Info
        const sharedCtx = await browser.newContext({ viewport: { width: 390, height: 844 }, hasTouch: true });
        const sPage = await sharedCtx.newPage();
        sPage.on("pageerror", (e) => pageErrors.push(e.message));
        sPage.on("console", (msg) => {
          if (msg.type() === "error") pageErrors.push(msg.text());
        });
        await sPage.route("http://axo.test/**", async (route) => {
          const url = route.request().url();
          if (url === "http://axo.test/bundle.js") {
            await route.fulfill({ status: 200, contentType: "application/javascript; charset=utf-8", body: built.outputFiles[0]!.text });
          } else {
            await route.fulfill({ status: 200, contentType: "text/html; charset=utf-8", body: htmlDoc });
          }
        });
        await sPage.goto("http://axo.test/s/share-test?readonly=1", { waitUntil: "domcontentloaded" });
        await sPage.waitForSelector(".geo3d canvas", { timeout: 6000 });
        expect(await sPage.locator("#btn-sim-more").count()).toBe(1);
        expect(await sPage.locator("#btn-sim-share").count()).toBe(1);
        await sPage.click("#btn-sim-more");
        await sPage.waitForSelector("#ws-more-menu", { timeout: 2000 });
        expect(await sPage.locator("#ws-more-menu [role='menuitem']").count()).toBe(2);
        expect(await sPage.locator("#btn-ws-manage-save").count()).toBe(1);
        expect(await sPage.locator("#btn-ws-manage-study-info").count()).toBe(1);
        expect(await sPage.locator("#btn-ws-manage-rename").count()).toBe(0);
        expect(await sPage.locator("#btn-ws-manage-delete").count()).toBe(0);
        await sharedCtx.close();

        expect(pageErrors).toEqual([]);
      } finally {
        await browser.close();
      }
    },
    25000,
  );
});
