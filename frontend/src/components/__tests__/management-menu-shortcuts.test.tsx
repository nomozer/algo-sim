import { readFileSync } from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";
import esbuild from "esbuild";
import { chromium } from "playwright";
import { renderToString } from "react-dom/server";
import { describe, expect, it } from "vitest";
import { AxoWorkspaceV62 } from "../SimulationWorkspace";
import { problemTextForSample, publicCatalog } from "../../data/offline-catalog";
import { registerAllSimulations } from "../../simulations";
import type { Scene3D } from "../../simulations/domains/geometry/scene3d-model";

registerAllSimulations();

const __filename = fileURLToPath(import.meta.url);
const __dirname = path.dirname(__filename);
const frontendDir = path.resolve(__dirname, "../../..");
const tokensCss = readFileSync(path.join(frontendDir, "src/styles/tokens.css"), "utf8");
const globalCss = readFileSync(path.join(frontendDir, "src/styles/global.css"), "utf8");

describe("Stage W + Stage AI: Unified Management Menus, Compact Responsive Density & Scoped P/R/S/I/Delete Shortcuts", () => {
  it("omits #btn-tb-study-dock and exposes #btn-sim-more for personal, sample, and read-only shared views", () => {
    const sample = publicCatalog()[0]!;
    const scene = (sample.envelope as unknown as { scene3d: Scene3D }).scene3d;
    const sharedHtml = renderToString(
      <AxoWorkspaceV62
        scene={scene}
        de={problemTextForSample(sample.id)}
        deSource="catalog"
        tieuDe={sample.title}
        readOnlyShared={true}
        sharedMeta={{ shareId: "share-readonly-abc" }}
      />,
    );
    expect(sharedHtml).not.toContain('id="btn-tb-study-dock"');
    expect(sharedHtml).toContain('id="btn-sim-more"');
    expect(sharedHtml).toContain('id="btn-sim-share"');
  });

  it(
    "verifies unified Notion menus without dividers, neutral right-aligned P/R/S/I/Del hints, Delete confirmation flow, strict guards, and mobile >=44px compact density in real Chromium",
    async () => {
      const sample = publicCatalog()[0]!;
      const scene = (sample.envelope as unknown as { scene3d: Scene3D }).scene3d;
      const personalEnvelope = {
        ...sample.envelope,
        title: "Bài kiểm thử menu cá nhân",
        description: "Cho hình chóp S.ABCD có SA vuông góc với đáy.",
        config: {
          ...((sample.envelope.config as unknown as Record<string, unknown>) ?? {}),
          _personalMenuTestTag: "menu-shortcuts-test",
        },
      };

      const harnessCode = `
        import React from "react";
        import { createRoot } from "react-dom/client";
        import { AxoWorkspaceV62 } from "./components/SimulationWorkspace";
        import { LeftSidebar } from "./components/LeftSidebar";
        import { ToastContainer, useToastStore } from "./components/TopNav";
        import { registerAllSimulations } from "./simulations";
        import { historyStore } from "./state/history";
        import { useAuthStore } from "./state/auth";
        import { usePersonalLibraryStore } from "./state/library";
        import { useAppStore } from "./state/store";

        registerAllSimulations();

        const SCENE = ${JSON.stringify(scene)};
        const PERSONAL_ENVELOPE = ${JSON.stringify(personalEnvelope)};
        const SAMPLE_ENVELOPE = ${JSON.stringify(sample.envelope)};
        const SAMPLE_ID = ${JSON.stringify(sample.id)};
        const SAMPLE_TITLE = ${JSON.stringify(sample.title)};
        const SAMPLE_TEXT = ${JSON.stringify(problemTextForSample(sample.id))};

        window.__librarySaveRequests = 0;
        window.__historyDeleteRequests = 0;
        let seededServerItems: Array<Record<string, unknown>> = [];
        const origFetch = window.fetch.bind(window);
        window.fetch = async (input, init) => {
          const url = typeof input === "string" ? input : input instanceof Request ? input.url : String(input);
          const method = (init?.method || (input instanceof Request ? input.method : "GET")).toUpperCase();
          if (url.includes("/api/history")) {
            if (method === "GET") {
              const liveItems = historyStore.list().map((it) => ({
                id: it.id,
                title: it.title,
                simulationId: it.simulationId,
                domain: it.domain,
                envelope: it.envelope,
                originalInput: it.originalInput,
                visualMode: it.visualMode,
              }));
              return new Response(
                JSON.stringify({
                  items: liveItems.length > 0 ? liveItems : seededServerItems,
                }),
                { status: 200, headers: { "Content-Type": "application/json" } },
              );
            }
            if (method === "DELETE") {
              window.__historyDeleteRequests += 1;
              seededServerItems = [];
            }
            return new Response(JSON.stringify({ ok: true, item: { id: "hist-menu-test-1" } }), {
              status: 200,
              headers: { "Content-Type": "application/json" },
            });
          }
          if (url.includes("/api/library/saved") && method === "POST") {
            window.__librarySaveRequests += 1;
            return new Response(
              JSON.stringify({
                item: {
                  id: 77,
                  sourceKind: window.__testMode === "shared" ? "shared_link" : "personal_history",
                  sourceRef: window.__testMode === "shared" ? "share-token-abc" : "hist-menu-test-1",
                  sampleId: null,
                  title: "Bài kiểm thử",
                  simulationId: "generic.semantic_program",
                  solidFamily: "pyramid",
                  stepCount: 12,
                  availability: "available",
                  canOpen: true,
                  savedAt: "2026-12-02T00:00:00Z",
                  updatedAt: "2026-12-02T00:00:00Z",
                },
                alreadySaved: false,
              }),
              { status: 201, headers: { "Content-Type": "application/json" } },
            );
          }
          return origFetch(input, init);
        };

        window.__getToastTitles = () => useToastStore.getState().toasts.map((t) => ({ tone: t.tone, title: t.title }));
        window.__clearToasts = () => useToastStore.getState().clearToasts();
        window.__isMobileRailOpen = () => useAppStore.getState().leftRailMobileOpen;
        window.__closeMobileRail = () => useAppStore.setState({ leftRailMobileOpen: false });
        window.__getHistoryCount = () => useAppStore.getState().history.length;
        window.__setBlockingModal = (open) => {
          let el = document.getElementById("external-blocking-modal");
          if (open) {
            if (!el) {
              el = document.createElement("div");
              el.id = "external-blocking-modal";
              el.setAttribute("role", "dialog");
              el.setAttribute("aria-modal", "true");
              document.body.appendChild(el);
            }
          } else {
            el?.remove();
          }
        };

        const rootEl = document.getElementById("root");
        let root = createRoot(rootEl);

        window.__mountMenuTestMode = (mode) => {
          window.__testMode = mode;
          useAppStore.getState().reset();
          historyStore.clear();
          usePersonalLibraryStore.getState().resetLibraryState();
          usePersonalLibraryStore.setState({ status: "ready", items: [] });

          const isSampleMode = mode === "sample";
          const targetEnvelope = isSampleMode ? SAMPLE_ENVELOPE : PERSONAL_ENVELOPE;
          const seedId = isSampleMode ? SAMPLE_ID : "hist-menu-test-1";
          const seedText = isSampleMode ? SAMPLE_TEXT : "Cho hình chóp S.ABCD có SA vuông góc với đáy.";
          seededServerItems = [
            {
              id: seedId,
              title: isSampleMode ? SAMPLE_TITLE : targetEnvelope.title,
              simulationId: "generic.semantic_program",
              domain: "geometry",
              envelope: targetEnvelope,
              originalInput: seedText,
              visualMode: "3d",
            },
          ];

          useAuthStore.setState({
            user: { id: 10, email: "student@axo.edu.vn", displayName: "HS Test", role: "student", mustChangePassword: false },
            resolved: true,
          });

          const hist = historyStore.record(
            targetEnvelope,
            seedText,
            seedId,
          );

          useAppStore.setState({
            active: {
              moduleId: "generic.semantic_program",
              envelope: targetEnvelope,
              config: targetEnvelope.config,
              state: {},
              problemStatement: hist.originalInput,
            },
            activeSampleId: isSampleMode ? SAMPLE_ID : null,
            activeHistoryId: mode === "shared" ? null : hist.id,
            history: historyStore.list(),
            view: "workspace",
            leftRailManualCollapsed: false,
            leftRailMobileOpen: mode === "sidebar-mobile",
            leftRailProblemGroupCollapsed: false,
          });

          root.unmount();
          root = createRoot(rootEl);
          root.render(
            React.createElement(
              "div",
              { style: { width: "100%", height: "100%", display: "flex", flexDirection: "column" } },
              React.createElement("input", { id: "external-typing-input", type: "text", style: { position: "fixed", top: 4, left: 4, zIndex: 90 } }),
              React.createElement("div", {
                id: "external-contenteditable",
                contentEditable: true,
                suppressContentEditableWarning: true,
                style: { position: "fixed", top: 34, left: 4, width: 80, height: 20, zIndex: 90 },
              }),
              mode.startsWith("sidebar")
                ? React.createElement(LeftSidebar)
                : React.createElement(AxoWorkspaceV62, {
                    scene: SCENE,
                    de: hist.originalInput,
                    deSource: isSampleMode ? "catalog" : "learner",
                    tieuDe: isSampleMode ? SAMPLE_TITLE : hist.title,
                    initialDockCollapsed: true,
                    readOnlyShared: mode === "shared",
                    sharedMeta: mode === "shared" ? { shareId: "share-token-abc" } : null,
                  }),
              React.createElement(ToastContainer),
            ),
          );
        };

        window.__mountMenuTestMode("personal");
      `;

      const built = await esbuild.build({
        stdin: {
          contents: harnessCode,
          resolveDir: path.join(frontendDir, "src"),
          sourcefile: "management-menu-shortcuts-harness.tsx",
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

      const browser = await chromium.launch({
        headless: true,
        args: ["--use-gl=angle", "--use-angle=swiftshader", "--enable-unsafe-swiftshader"],
      });

      try {
        const ctx = await browser.newContext({ viewport: { width: 1280, height: 800 } });
        const page = await ctx.newPage();
        const pageErrors: string[] = [];
        page.on("pageerror", (err) => pageErrors.push(err.message));

        await page.setContent(
          "<!doctype html><html lang='vi'><head><meta charset='utf-8' /></head><body style='margin:0;height:100vh'><div id='root' style='height:100%'></div></body></html>",
        );
        await page.addStyleTag({ content: `${tokensCss}\n${globalCss}\nhtml, body, #root { margin: 0; height: 100%; }` });
        await page.addScriptTag({ content: built.outputFiles[0]!.text });

        // 1. Personal Workspace menu & strict scoped P/R/S/I shortcuts
        await page.waitForSelector("#btn-sim-more", { timeout: 6000 });
        expect(await page.locator("#btn-tb-study-dock").count()).toBe(0);

        // Closed menu: i / p / Delete do NOT toggle Study Dock, pin, or open delete modal
        await page.keyboard.press("i");
        await page.keyboard.press("p");
        await page.keyboard.press("Delete");
        expect(await page.locator("#ws-dock").evaluate((el) => el.classList.contains("is-collapsed"))).toBe(true);
        expect(await page.locator("#ws-manage-delete-modal").count()).toBe(0);
        expect(await page.evaluate(() => (window as unknown as { __historyDeleteRequests: number }).__historyDeleteRequests)).toBe(0);

        // Input & contenteditable focused: s / Delete do NOT trigger save or delete
        await page.focus("#external-typing-input");
        await page.keyboard.press("s");
        await page.keyboard.press("Delete");
        await page.focus("#external-contenteditable");
        await page.keyboard.press("Delete");
        expect(await page.evaluate(() => (window as unknown as { __librarySaveRequests: number }).__librarySaveRequests)).toBe(0);
        expect(await page.locator("#ws-manage-delete-modal").count()).toBe(0);

        // Open #ws-more-menu -> moves focus into menu, zero dividers, neutral right-aligned P/R/S/I/Del hints
        await page.click("#btn-sim-more");
        await page.waitForSelector("#ws-more-menu", { timeout: 4000 });
        expect(await page.locator('#ws-more-menu [role="separator"]').count()).toBe(0);
        const menuIds = await page.locator('#ws-more-menu [role="menuitem"]').evaluateAll((els) => els.map((e) => e.id));
        expect(menuIds).toEqual([
          "btn-ws-manage-pin",
          "btn-ws-manage-rename",
          "btn-ws-manage-save",
          "btn-ws-manage-study-info",
          "btn-ws-manage-delete",
        ]);
        expect(await page.locator("#btn-ws-manage-pin .axo-menu-kbd-hint").innerText()).toBe("P");
        expect(await page.locator("#btn-ws-manage-rename .axo-menu-kbd-hint").innerText()).toBe("R");
        expect(await page.locator("#btn-ws-manage-save .axo-menu-kbd-hint").innerText()).toBe("S");
        expect(await page.locator("#btn-ws-manage-study-info .axo-menu-kbd-hint").innerText()).toBe("I");
        expect(await page.locator("#btn-ws-manage-delete .axo-menu-kbd-hint").innerText()).toBe("Del");
        expect(await page.locator("#btn-ws-manage-delete").getAttribute("aria-keyshortcuts")).toBe("Delete");
        // Verify Del hint keeps neutral muted gray matching P hint (not destructive red)
        const hintColors = await page.evaluate(() => {
          const pColor = getComputedStyle(document.querySelector("#btn-ws-manage-pin .axo-menu-kbd-hint")!).color;
          const delColor = getComputedStyle(document.querySelector("#btn-ws-manage-delete .axo-menu-kbd-hint")!).color;
          return { pColor, delColor };
        });
        expect(hintColors.delColor).toBe(hintColors.pColor);

        // Modifiers (Ctrl+S, Alt+R, Shift+Delete), repeat, IME keyCode 229, and external modal open are all ignored
        await page.evaluate(() => {
          (window as unknown as { __setBlockingModal: (b: boolean) => void }).__setBlockingModal(true);
          const item = document.getElementById("btn-ws-manage-pin")!;
          item.focus();
          item.dispatchEvent(new KeyboardEvent("keydown", { key: "Delete", bubbles: true }));
          (window as unknown as { __setBlockingModal: (b: boolean) => void }).__setBlockingModal(false);

          item.dispatchEvent(new KeyboardEvent("keydown", { key: "s", ctrlKey: true, bubbles: true }));
          item.dispatchEvent(new KeyboardEvent("keydown", { key: "r", altKey: true, bubbles: true }));
          item.dispatchEvent(new KeyboardEvent("keydown", { key: "Delete", shiftKey: true, bubbles: true }));
          item.dispatchEvent(new KeyboardEvent("keydown", { key: "Delete", ctrlKey: true, bubbles: true }));
          item.dispatchEvent(new KeyboardEvent("keydown", { key: "i", repeat: true, bubbles: true }));
          item.dispatchEvent(new KeyboardEvent("keydown", { key: "Delete", repeat: true, bubbles: true }));
          const imeDel = new KeyboardEvent("keydown", { key: "Delete", bubbles: true });
          Object.defineProperty(imeDel, "isComposing", { value: true });
          Object.defineProperty(imeDel, "keyCode", { value: 229 });
          item.dispatchEvent(imeDel);
          const imeR = new KeyboardEvent("keydown", { key: "r", bubbles: true });
          Object.defineProperty(imeR, "isComposing", { value: true });
          Object.defineProperty(imeR, "keyCode", { value: 229 });
          item.dispatchEvent(imeR);
        });
        expect(await page.evaluate(() => (window as unknown as { __librarySaveRequests: number }).__librarySaveRequests)).toBe(0);
        expect(await page.locator("#ws-manage-rename-modal").count()).toBe(0);
        expect(await page.locator("#ws-manage-delete-modal").count()).toBe(0);
        expect(await page.locator("#ws-dock").evaluate((el) => el.classList.contains("is-collapsed"))).toBe(true);

        // Scoped ArrowDown -> moves focus to rename; Escape closes menu & restores focus to #btn-sim-more
        await page.keyboard.press("ArrowDown");
        expect(await page.evaluate(() => document.activeElement?.id)).toBe("btn-ws-manage-rename");
        await page.keyboard.press("Escape");
        await page.waitForSelector("#ws-more-menu", { state: "detached", timeout: 4000 });
        await page.waitForFunction(() => document.activeElement?.id === "btn-sim-more", undefined, { timeout: 6000 });

        // Re-open menu and press Delete -> closes menu, opens Xóa khỏi lịch sử? WITHOUT deleting; Escape cancels without deleting
        await page.click("#btn-sim-more");
        await page.waitForSelector("#ws-more-menu", { timeout: 4000 });
        await page.waitForFunction(() => document.activeElement?.id === "btn-ws-manage-pin", undefined, { timeout: 6000 });
        await page.keyboard.press("Delete");
        await page.waitForSelector("#ws-more-menu", { state: "detached", timeout: 4000 });
        await page.waitForSelector("#ws-manage-delete-modal", { timeout: 4000 });
        expect(await page.locator("#ws-delete-modal-title").innerText()).toBe("Xóa khỏi lịch sử?");
        expect(await page.evaluate(() => (window as unknown as { __historyDeleteRequests: number }).__historyDeleteRequests)).toBe(0);
        await page.keyboard.press("Escape");
        await page.waitForSelector("#ws-manage-delete-modal", { state: "detached", timeout: 4000 });
        expect(await page.evaluate(() => (window as unknown as { __historyDeleteRequests: number }).__historyDeleteRequests)).toBe(0);
        expect(await page.evaluate(() => (window as unknown as { __getHistoryCount: () => number }).__getHistoryCount())).toBe(1);

        // Re-open menu and press `i` -> toggles Study Dock open!
        await page.click("#btn-sim-more");
        await page.waitForSelector("#ws-more-menu", { timeout: 4000 });
        await page.waitForFunction(() => document.activeElement?.id === "btn-ws-manage-pin", undefined, { timeout: 6000 });
        await page.keyboard.press("i");
        await page.waitForFunction(() => !document.getElementById("ws-dock")?.classList.contains("is-collapsed"), undefined, { timeout: 6000 });

        // Re-open menu and press `s` -> triggers real Save API + Notion toast `"Đã lưu vào thư viện"`
        await page.click("#btn-sim-more");
        await page.waitForSelector("#ws-more-menu", { timeout: 4000 });
        await page.waitForFunction(() => document.activeElement?.id === "btn-ws-manage-pin", undefined, { timeout: 6000 });
        await page.keyboard.press("s");
        await page.waitForFunction(() => (window as unknown as { __librarySaveRequests: number }).__librarySaveRequests === 1, undefined, { timeout: 6000 });
        await page.waitForSelector(".axo-composer-toast", { timeout: 4000 });
        expect(await page.locator(".axo-composer-toast").first().innerText()).toContain("Đã lưu vào thư viện");

        // Confirm delete via Workspace Delete shortcut -> executes delete with ZERO success toasts
        await page.evaluate(() => (window as unknown as { __clearToasts: () => void }).__clearToasts());
        await page.click("#btn-sim-more");
        await page.waitForSelector("#ws-more-menu", { timeout: 4000 });
        await page.waitForFunction(() => document.activeElement?.id === "btn-ws-manage-pin", undefined, { timeout: 6000 });
        await page.keyboard.press("Delete");
        await page.waitForSelector("#btn-ws-confirm-delete", { timeout: 4000 });
        await page.click("#btn-ws-confirm-delete");
        await page.waitForSelector("#ws-manage-delete-modal", { state: "detached", timeout: 4000 });
        expect(await page.evaluate(() => (window as unknown as { __historyDeleteRequests: number }).__historyDeleteRequests)).toBe(1);
        expect(await page.evaluate(() => (window as unknown as { __getHistoryCount: () => number }).__getHistoryCount())).toBe(0);
        expect(await page.evaluate(() => (window as unknown as { __getToastTitles: () => Array<{ tone: string }> }).__getToastTitles().filter((t) => t.tone === "success").length)).toBe(0);

        // 2. Read-only shared view: ONLY Save (S) & Study Info (I); P/R/Delete blocked
        await page.evaluate(() => {
          (window as unknown as { __mountMenuTestMode: (m: string) => void }).__mountMenuTestMode("shared");
        });
        await page.waitForSelector("#btn-sim-more", { timeout: 6000 });
        await page.click("#btn-sim-more");
        await page.waitForSelector("#ws-more-menu", { timeout: 4000 });
        const sharedIds = await page.locator('#ws-more-menu [role="menuitem"]').evaluateAll((els) => els.map((e) => e.id));
        expect(sharedIds).toEqual(["btn-ws-manage-save", "btn-ws-manage-study-info"]);
        await page.keyboard.press("r");
        await page.keyboard.press("Delete");
        expect(await page.locator("#ws-manage-rename-modal").count()).toBe(0);
        expect(await page.locator("#ws-manage-delete-modal").count()).toBe(0);

        // 3. Public sample in history: CANNOT rename original sample (no rename/R), CAN open personal history delete modal via Del without deleting catalog
        await page.evaluate(() => {
          (window as unknown as { __mountMenuTestMode: (m: string) => void }).__mountMenuTestMode("sample");
        });
        await page.waitForSelector("#btn-sim-more", { timeout: 6000 });
        await page.click("#btn-sim-more");
        await page.waitForSelector("#ws-more-menu", { timeout: 4000 });
        const sampleIds = await page.locator('#ws-more-menu [role="menuitem"]').evaluateAll((els) => els.map((e) => e.id));
        expect(sampleIds).not.toContain("btn-ws-manage-rename");
        expect(sampleIds).toContain("btn-ws-manage-delete");
        await page.keyboard.press("r");
        expect(await page.locator("#ws-manage-rename-modal").count()).toBe(0);

        // 4. Sidebar unified menu: zero divider, Pin(P), Rename(R), Save(S), Delete(Del) + Delete shortcut opens sidebar modal cleanly & Cancel preserves history
        await page.evaluate(() => {
          (window as unknown as { __mountMenuTestMode: (m: string) => void }).__mountMenuTestMode("sidebar");
        });
        await page.waitForSelector('[data-sidebar-problem-id="hist-menu-test-1"]', { timeout: 6000 });
        await page.hover('[data-sidebar-problem-id="hist-menu-test-1"]');
        await page.click('[data-problem-more-btn="hist-menu-test-1"]');
        await page.waitForSelector("#sb-problem-action-menu", { timeout: 4000 });
        expect(await page.locator('#sb-problem-action-menu [role="separator"]').count()).toBe(0);
        const sbIds = await page.locator('#sb-problem-action-menu [role="menuitem"]').evaluateAll((els) => els.map((e) => e.id));
        expect(sbIds).toEqual([
          "menu-action-pin",
          "menu-action-rename",
          "menu-action-save",
          "menu-action-delete",
        ]);
        expect(await page.locator("#menu-action-save .axo-menu-kbd-hint").innerText()).toBe("S");
        expect(await page.locator("#menu-action-delete .axo-menu-kbd-hint").innerText()).toBe("Del");
        expect(await page.locator("#menu-action-delete").getAttribute("aria-keyshortcuts")).toBe("Delete");
        await page.waitForFunction(() => document.activeElement?.id === "menu-action-pin", undefined, { timeout: 6000 });
        await page.keyboard.press("Delete");
        await page.waitForSelector("#sb-problem-action-menu", { state: "detached", timeout: 4000 });
        await page.waitForSelector("#sb-problem-delete-modal", { timeout: 4000 });
        await page.click("#btn-cancel-delete-problem");
        await page.waitForSelector("#sb-problem-delete-modal", { state: "detached", timeout: 4000 });
        expect(await page.evaluate(() => (window as unknown as { __historyDeleteRequests: number }).__historyDeleteRequests)).toBe(1);

        // 5. Touch mobile context (390x844, hasTouch: true): hints hidden, >= 44x44 hitbox preserved, compact width
        const touchCtx = await browser.newContext({ viewport: { width: 390, height: 844 }, hasTouch: true, isMobile: true });
        try {
          const tPage = await touchCtx.newPage();
          tPage.on("pageerror", (err) => pageErrors.push(err.message));
          await tPage.setContent("<!doctype html><html lang='vi'><head><meta charset='utf-8' /><meta name='viewport' content='width=device-width, initial-scale=1' /></head><body style='margin:0;height:100vh'><div id='root' style='height:100%'></div></body></html>");
          await tPage.addStyleTag({ content: `${tokensCss}\n${globalCss}\nhtml, body, #root { margin: 0; height: 100%; }` });
          await tPage.addScriptTag({ content: built.outputFiles[0]!.text });
          await tPage.waitForSelector("#btn-sim-more", { timeout: 6000 });
          await tPage.tap("#btn-sim-more");
          await tPage.waitForSelector("#ws-more-menu", { timeout: 4000 });
          const mobileMetrics = await tPage.evaluate(() => {
            const menu = document.getElementById("ws-more-menu")!.getBoundingClientRect();
            const items = Array.from(document.querySelectorAll('#ws-more-menu [role="menuitem"]')).map((el) => {
              const r = el.getBoundingClientRect();
              const hint = el.querySelector(".axo-menu-kbd-hint");
              return {
                h: r.height,
                w: r.width,
                hintVisible: Boolean(hint && getComputedStyle(hint).display !== "none"),
              };
            });
            return { menuW: menu.width, items };
          });
          expect(mobileMetrics.menuW).toBeLessThan(216);
          for (const it of mobileMetrics.items) {
            expect(it.h).toBeGreaterThanOrEqual(44);
            expect(it.hintVisible).toBe(false);
          }

          // 6. Touch sidebar: no resting three dots; tap opens, hold opens the menu, moving the finger cancels the hold
          const row = '[data-sidebar-problem-id="hist-menu-test-1"]';
          const menu = tPage.locator("#sb-problem-action-menu");
          const railOpen = () => tPage.evaluate(() => (window as unknown as { __isMobileRailOpen: () => boolean }).__isMobileRailOpen());
          const mount = async () => {
            await tPage.evaluate(() => (window as unknown as { __mountMenuTestMode: (m: string) => void }).__mountMenuTestMode("sidebar-mobile"));
            await tPage.waitForSelector(row, { timeout: 6000 });
            await tPage.waitForTimeout(350); // drawer slide-in
          };
          await mount();
          const cdp = await touchCtx.newCDPSession(tPage);
          const touch = (type: "touchStart" | "touchMove" | "touchEnd", x = 0, y = 0) =>
            cdp.send("Input.dispatchTouchEvent", { type, touchPoints: type === "touchEnd" ? [] : [{ x, y }] });
          const box = (await tPage.locator(row).boundingBox())!;
          const at = { x: box.x + box.width / 2, y: box.y + box.height / 2 };

          expect((await tPage.locator('[data-problem-more-btn="hist-menu-test-1"]').boundingBox())?.width ?? 0).toBeLessThan(2);
          const body = (await tPage.locator(`${row} .sb-item-body`).boundingBox())!;
          expect(box.x + box.width - (body.x + body.width), "the name uses the freed width").toBeLessThanOrEqual(12);

          await touch("touchStart", at.x, at.y);
          await touch("touchMove", at.x, at.y + 24);
          await tPage.waitForTimeout(700);
          await touch("touchEnd");
          expect(await menu.count(), "a finger that moves is scrolling, not holding").toBe(0);
          await mount();

          await touch("touchStart", at.x, at.y);
          await tPage.waitForTimeout(700);
          expect(await menu.count(), "holding opens the action menu").toBe(1);
          await touch("touchEnd");
          await tPage.waitForTimeout(150);
          expect(await menu.count(), "lifting the finger keeps the menu").toBe(1);
          expect(await railOpen(), "lifting the finger does not open the problem").toBe(true);
          await tPage.tap("#menu-action-rename");
          await tPage.waitForSelector("#sb-problem-rename-modal", { timeout: 4000 });
          await mount();

          const pen = (type: "mousePressed" | "mouseReleased") =>
            cdp.send("Input.dispatchMouseEvent", { type, ...at, button: "left", buttons: type === "mousePressed" ? 1 : 0, clickCount: 1, pointerType: "pen" });
          await pen("mousePressed");
          await tPage.waitForTimeout(700);
          await pen("mouseReleased");
          await tPage.waitForTimeout(150);
          expect([await menu.count(), await railOpen()], "lifting a pen (a click without touchend) keeps the menu too").toEqual([1, true]);
          await mount();

          await tPage.mouse.click(at.x, at.y, { button: "right" });
          expect(await menu.count(), "a mouse on a touch-first device has the right button").toBe(1);
          await mount();

          await touch("touchStart", at.x, at.y);
          await tPage.evaluate(() => (window as unknown as { __closeMobileRail: () => void }).__closeMobileRail());
          await tPage.waitForTimeout(700);
          await touch("touchEnd");
          expect(await menu.count(), "no menu once the drawer is closed").toBe(0);
          await mount();

          await tPage.focus('[data-problem-more-btn="hist-menu-test-1"]');
          expect((await tPage.locator('[data-problem-more-btn="hist-menu-test-1"]').boundingBox())!.width).toBeGreaterThanOrEqual(24);
          await tPage.keyboard.press("Enter");
          expect(await menu.count(), "keyboard and screen reader route").toBe(1);
          await tPage.keyboard.press("Escape");

          await tPage.tap(row);
          expect(await railOpen(), "one tap opens the problem").toBe(false);
          expect(await menu.count()).toBe(0);
        } finally {
          await touchCtx.close();
        }

        expect(pageErrors).toEqual([]);
        await ctx.close();
      } finally {
        await browser.close();
      }
    },
    60000,
  );
});
