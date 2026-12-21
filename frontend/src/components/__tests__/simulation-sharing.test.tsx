import { readFileSync } from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";
import esbuild from "esbuild";
import { chromium } from "playwright";
import { describe, expect, it } from "vitest";

const __filename = fileURLToPath(import.meta.url);
const __dirname = path.dirname(__filename);
const frontendDir = path.resolve(__dirname, "../../..");
const tokensCss = readFileSync(path.join(frontendDir, "src/styles/tokens.css"), "utf8");
const globalCss = readFileSync(path.join(frontendDir, "src/styles/global.css"), "utf8");

describe("Simplified Simulation Sharing UI, Read-only Viewer & Routing", () => {
  it(
    "covers single-flow Copy/Create, static public SVG vs neutral fallback, 0px button shift, double-click lock, clipboard retry, content change revision, zero Revoke UI, and unified unavailable /s/:shareId viewer without /api/analyze",
    async () => {
      const harnessCode = `
        import React, { useState } from "react";
        import { createRoot } from "react-dom/client";
        import { ShareSimulationDialog } from "./components/ShareSimulationDialog";
        import { SharedSimulationView } from "./components/SharedSimulationView";
        import { resolveLocationRoute } from "./components/AxoErrorExperience";
        import { publicCatalog } from "./data/offline-catalog";
        import { registerAllSimulations } from "./simulations";
        import { useAuthStore } from "./state/auth";
        import { useAppStore } from "./state/store";

        registerAllSimulations();
        const sample = publicCatalog()[0];
        const scene = sample.envelope.scene3d;
        window.__sampleId = sample.id;
        window.__openAuthGateCalls = [];
        useAuthStore.setState({
          user: null,
          resolved: true,
          openAuthGate: (mode) => {
            window.__openAuthGateCalls.push(mode);
          },
        });

        function TestApp() {
          const [mode, setMode] = useState("dialog-public");
          const [editVer, setEditVer] = useState(1);
          const view = useAppStore((s) => s.view);
          window.__setTestMode = setMode;
          window.__setEditVer = setEditVer;
          if (mode === "viewer" || view === "shared") {
            return React.createElement(SharedSimulationView);
          }
          const isPublic = mode === "dialog-public";
          const sampleId = isPublic ? sample.id : null;
          const historyId = isPublic ? null : "hist-share-test-1";
          return React.createElement(ShareSimulationDialog, {
            open: true,
            onClose: () => {},
            title: isPublic ? sample.title : "Hình chóp cá nhân rev " + editVer,
            problemStatement: sample.problemText || sample.envelope.description,
            scene,
            activeSampleId: sampleId,
            activeHistoryId: historyId,
            hasActiveEditedScene: !isPublic,
            editSessionId: isPublic ? null : "edit-session-" + editVer,
            editVersion: editVer,
            currentStepIndex: editVer === 1 ? 1 : 2,
            cameraPose: { position: [5, 5, 5], target: [0, 0, 0] },
          });
        }

        window.__setAuthUser = (u) => {
          useAuthStore.setState({ user: u, resolved: true });
        };
        window.__openShareRoute = (shareId) => {
          useAppStore.getState().syncLocationRoute("/s/" + shareId, "", "");
        };
        window.__resetAppStore = () => {
          useAppStore.getState().reset();
        };
        window.__seedTabStepProgress = (tabId, current, total) => {
          useAppStore.getState().setTabStepProgress(tabId, current, total);
        };
        window.__readTabStepProgress = () => useAppStore.getState().tabStepProgress;
        window.__resolveRoute = resolveLocationRoute;
        window.__readAppViewAndDest = () => {
          const raw = window.sessionStorage.getItem("axo_intended_destination_v1");
          const parsed = raw ? JSON.parse(raw) : null;
          return {
            view: useAppStore.getState().view,
            openShareDialog: Boolean(parsed?.openShareDialog),
          };
        };

        createRoot(document.getElementById("root")).render(React.createElement(TestApp));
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

      const sampleCatalogMeta = (await import("../../data/offline-catalog")).publicCatalog()[0]!;
      const sampleEnvelopeScene = (
        sampleCatalogMeta.envelope as unknown as { scene3d: Record<string, unknown> }
      ).scene3d;

      const htmlDoc = `<!DOCTYPE html><html lang="vi"><head><meta charset="utf-8" /><style>${tokensCss}\n${globalCss}\nhtml, body { margin: 0; height: 100%; }</style></head><body><div id="root"></div><script src="/bundle.js"></script></body></html>`;
      const browser = await chromium.launch({ headless: true });
      const page = await browser.newPage({ viewport: { width: 1280, height: 800 } });
      page.setDefaultTimeout(4000);
      const pageErrors: string[] = [];
      page.on("pageerror", (e) => pageErrors.push(e.message));

      const shareCalls: Array<{ method: string; url: string }> = [];
      let analyzeCalls = 0;
      let createSeq = 0;
      let postMode: "ok" | "503" = "ok";

      await page.addInitScript(() => {
        Object.defineProperty(navigator, "clipboard", {
          configurable: true,
          value: {
            writeText: async (text: string) => {
              if ((window as any).__clipboardMode === "throw") {
                throw new Error("Clipboard permission denied");
              }
              (window as any).__copiedText = text;
            },
          },
        });
      });

      try {
        await page.route("http://axo.test/**", async (route) => {
          const url = route.request().url();
          const method = route.request().method();
          const parsedUrl = new URL(url);

          if (url === "http://axo.test/bundle.js") {
            await route.fulfill({
              status: 200,
              contentType: "application/javascript; charset=utf-8",
              body: built.outputFiles[0]!.text,
            });
            return;
          }

          if (parsedUrl.pathname.startsWith("/assets/library/samples/")) {
            await route.fulfill({
              status: 200,
              contentType: "image/svg+xml",
              body: '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 180 110"></svg>',
            });
            return;
          }

          if (parsedUrl.pathname.startsWith("/api/analyze")) {
            analyzeCalls += 1;
            await route.fulfill({ status: 500, body: JSON.stringify({ detail: "Should not run analyze" }) });
            return;
          }

          if (parsedUrl.pathname === "/api/shares/state") {
            shareCalls.push({ method, url: parsedUrl.pathname });
            await route.fulfill({ status: 500, body: JSON.stringify({ detail: "Must not call /state on open" }) });
            return;
          }

          if (parsedUrl.pathname === "/api/shares" && method === "POST") {
            shareCalls.push({ method, url: parsedUrl.pathname });
            if (postMode === "503") {
              await route.fulfill({
                status: 503,
                contentType: "application/json",
                body: JSON.stringify({ errorCode: "SHARE_UNAVAILABLE", detail: "Raw server stacktrace" }),
              });
              return;
            }
            createSeq += 1;
            const sid = `Sh4reRev${createSeq}Abcdef123456`;
            await route.fulfill({
              status: 201,
              contentType: "application/json",
              body: JSON.stringify({
                accessState: "public_link",
                shareId: sid,
                shareUrlPath: `/s/${sid}`,
                schemaVersion: "simulation-share-snapshot/1",
                sourceKey: "hist:hist-share-test-1",
                createdAt: "2026-12-01T10:00:00Z",
              }),
            });
            return;
          }

          if (parsedUrl.pathname === "/api/shares/validShare123" && method === "GET") {
            shareCalls.push({ method, url: parsedUrl.pathname });
            await route.fulfill({
              status: 200,
              contentType: "application/json",
              body: JSON.stringify({
                shareId: "validShare123",
                schemaVersion: "simulation-share-snapshot/1",
                readOnly: true,
                title: "Bài chia sẻ hình học",
                createdAt: "2026-12-01T10:00:00Z",
                snapshot: {
                  schemaVersion: "simulation-share-snapshot/1",
                  title: "Bài chia sẻ hình học",
                  problemStatement: "Cho hình chóp S.ABCD có SA vuông góc với đáy.",
                  simulationId: "geometry.solid3d",
                  domain: "geometry",
                  scene3d: sampleEnvelopeScene,
                  stepOverrides: { "0": "Bước sửa bởi giáo viên" },
                  presentation: { stepIndex: 0 },
                },
              }),
            });
            return;
          }

          if (parsedUrl.pathname === "/api/shares/validPoseStepShare123" && method === "GET") {
            shareCalls.push({ method, url: parsedUrl.pathname });
            await route.fulfill({
              status: 200,
              contentType: "application/json",
              body: JSON.stringify({
                shareId: "validPoseStepShare123",
                schemaVersion: "simulation-share-snapshot/1",
                readOnly: true,
                title: "Bài chia sẻ giữ bước 2",
                createdAt: "2026-12-01T10:00:00Z",
                snapshot: {
                  schemaVersion: "simulation-share-snapshot/1",
                  title: "Bài chia sẻ giữ bước 2",
                  problemStatement: "Cho hình chóp S.ABCD có SA vuông góc với đáy.",
                  simulationId: "geometry.solid3d",
                  domain: "geometry",
                  scene3d: sampleEnvelopeScene,
                  stepOverrides: {},
                  presentation: {
                    stepIndex: 1,
                    cameraPose: { position: [7, 6, 8], target: [0, 1, 0] },
                  },
                },
              }),
            });
            return;
          }

          if (parsedUrl.pathname === "/api/shares/revokedShare123") {
            await route.fulfill({
              status: 410,
              contentType: "application/json",
              body: JSON.stringify({ errorCode: "SHARE_REVOKED", detail: "Đã thu hồi." }),
            });
            return;
          }

          if (parsedUrl.pathname === "/api/shares/badSchema123") {
            await route.fulfill({
              status: 422,
              contentType: "application/json",
              body: JSON.stringify({ errorCode: "UNSUPPORTED_SNAPSHOT_SCHEMA", detail: "Phiên bản snapshot cũ." }),
            });
            return;
          }

          if (parsedUrl.pathname === "/api/shares/missingShare123") {
            await route.fulfill({
              status: 404,
              contentType: "application/json",
              body: JSON.stringify({ errorCode: "SHARE_NOT_FOUND", detail: "Không tồn tại." }),
            });
            return;
          }

          if (parsedUrl.pathname === "/api/shares/downShare123") {
            await route.fulfill({
              status: 503,
              contentType: "application/json",
              body: JSON.stringify({ detail: "Máy chủ tạm gián đoạn." }),
            });
            return;
          }

          await route.fulfill({
            status: 200,
            contentType: "text/html; charset=utf-8",
            body: htmlDoc,
          });
        });

        await page.goto("http://axo.test/app", { waitUntil: "domcontentloaded" });
        await page.waitForSelector("#ws-share-dialog", { timeout: 5000 });

        // 1. Header Share-2 icon without box + static .svg sample thumb + 0px Copy button width lock + zero Revoke UI
        const iconHeaderCheck = await page.evaluate(() => {
          const wrap = document.querySelector(".ws-share-dialog-icon") as HTMLElement | null;
          const title = document.getElementById("ws-share-dialog-title") as HTMLElement | null;
          const svg = wrap?.querySelector("svg") ?? null;
          const circles = svg?.querySelectorAll("circle").length ?? 0;
          if (!wrap || !title || !svg) return null;
          const cs = window.getComputedStyle(wrap);
          const wRect = wrap.getBoundingClientRect();
          const tRect = title.getBoundingClientRect();
          return {
            circles,
            bg: cs.backgroundColor,
            borderTopStyle: cs.borderTopStyle,
            boxShadow: cs.boxShadow,
            midDelta: Math.abs((wRect.top + wRect.height / 2) - (tRect.top + tRect.height / 2)),
          };
        });
        expect(iconHeaderCheck).toBeTruthy();
        expect(iconHeaderCheck!.circles).toBe(3);
        expect(iconHeaderCheck!.bg).toBe("rgba(0, 0, 0, 0)");
        expect(iconHeaderCheck!.borderTopStyle).toBe("none");
        expect(iconHeaderCheck!.boxShadow).toBe("none");
        expect(iconHeaderCheck!.midDelta).toBeLessThanOrEqual(2);

        const thumbSrc = await page.locator(".ws-share-thumb img.ws-share-thumb-img").getAttribute("src");
        expect(thumbSrc).toContain("/assets/library/samples/");
        expect(thumbSrc).toContain(".svg");

        const pubUrlVal = await page.inputValue("#ws-share-link-input");
        expect(pubUrlVal).toContain("http://axo.test/simulation/");
        expect(shareCalls.length).toBe(0);
        expect(await page.locator("#btn-share-revoke-init").count()).toBe(0);

        const wBefore = await page.locator("#btn-share-copy-link").evaluate((el) => el.getBoundingClientRect().width);
        await page.click("#btn-share-copy-link");
        await page.waitForFunction(() => document.querySelector("#btn-share-copy-link")?.textContent?.includes("Đã sao chép"));
        const wCopied = await page.locator("#btn-share-copy-link").evaluate((el) => el.getBoundingClientRect().width);
        expect(Math.abs(wCopied - wBefore)).toBeLessThanOrEqual(0.5);
        expect(await page.locator("#ws-share-dialog").isVisible()).toBe(true);
        expect(await page.locator('[role="status"][aria-live="polite"]').textContent()).toContain("Đã sao chép liên kết");

        // 2. Guest user on non-library simulation -> "Đăng nhập để chia sẻ" routes to /login (no personal WebGL img)
        await page.evaluate(() => (window as any).__setTestMode("dialog-user"));
        await page.waitForSelector("#btn-share-open-auth-gate", { timeout: 3000 });
        expect(await page.locator(".ws-share-thumb img.ws-share-thumb-img").count()).toBe(0);
        expect(await page.locator(".ws-share-thumb svg").count()).toBe(1);
        await page.click("#btn-share-open-auth-gate");
        expect(await page.evaluate(() => (window as any).__openAuthGateCalls)).toEqual([]);
        const shareLoginRoute = await page.evaluate(() => (window as any).__readAppViewAndDest?.() ?? null);
        expect(shareLoginRoute).toMatchObject({ view: "login", openShareDialog: true });

        // 3. Authenticated Owner: zero /api/shares/state or POST /api/shares on open!
        await page.evaluate(() => {
          (window as any).__setAuthUser({
            id: 7,
            email: "teacher@axo.test",
            displayName: "GV Test",
            role: "teacher",
          });
        });
        await page.waitForSelector("#btn-share-copy-link", { timeout: 3000 });
        expect(shareCalls.length).toBe(0);
        expect(await page.inputValue("#ws-share-link-input")).toBe("");
        expect(await page.getAttribute("#ws-share-link-input", "placeholder")).toContain("Liên kết sẽ được tạo khi bạn sao chép");

        // Rapid double-click with clipboard failure -> sends strictly ONE POST /api/shares, shows manual copy note
        await page.evaluate(() => { (window as any).__clipboardMode = "throw"; });
        await page.evaluate(() => {
          const btn = document.getElementById("btn-share-copy-link") as HTMLButtonElement;
          btn.click();
          btn.click();
        });
        await page.waitForSelector("#ws-share-feedback", { timeout: 3000 });
        expect(shareCalls.filter((c) => c.method === "POST")).toHaveLength(1);
        const createdLink = await page.inputValue("#ws-share-link-input");
        expect(createdLink).toBe("http://axo.test/s/Sh4reRev1Abcdef123456");
        expect(await page.textContent("#ws-share-feedback")).toContain("sao chép thủ công");
        expect(await page.textContent("#btn-share-copy-link")).toContain("Sao chép liên kết");

        // Retry Copy with clipboard allowed -> copies WITHOUT sending another POST /api/shares
        await page.evaluate(() => { (window as any).__clipboardMode = "allow"; });
        await page.click("#btn-share-copy-link");
        await page.waitForFunction(() => document.querySelector("#btn-share-copy-link")?.textContent?.includes("Đã sao chép"));
        expect(shareCalls.filter((c) => c.method === "POST")).toHaveLength(1);
        expect(await page.evaluate(() => (window as any).__copiedText)).toBe(createdLink);
        expect(await page.locator("#btn-share-revoke-init").count()).toBe(0);

        // Editing content clears old cached URL box and mints a NEW revision share on next Copy
        await page.evaluate(() => { (window as any).__setEditVer(2); });
        await page.waitForFunction(() => (document.getElementById("ws-share-link-input") as HTMLInputElement | null)?.value === "");
        await page.click("#btn-share-copy-link");
        await page.waitForFunction(() => document.querySelector("#btn-share-copy-link")?.textContent?.includes("Đã sao chép"));
        expect(shareCalls.filter((c) => c.method === "POST")).toHaveLength(2);
        expect(await page.inputValue("#ws-share-link-input")).toBe("http://axo.test/s/Sh4reRev2Abcdef123456");

        // Backend 503 on Copy shows honest Vietnamese inline error without leaking raw server text
        postMode = "503";
        await page.evaluate(() => { (window as any).__setEditVer(3); });
        await page.click("#btn-share-copy-link");
        await page.waitForSelector("#ws-share-feedback.is-error", { timeout: 3000 });
        const errTxt = (await page.textContent("#ws-share-feedback")) ?? "";
        expect(errTxt).toContain("tạm thời gián đoạn");
        expect(errTxt).not.toContain("Raw server");

        // 4. Public SharedSimulationView /s/:shareId -> strict read-only + noindex + zero Step Editor
        await page.evaluate(() => {
          (window as any).__setAuthUser({
            id: 99,
            email: "admin@axo.test",
            displayName: "Admin Viewer",
            role: "admin",
          });
          (window as any).__openShareRoute("validShare123");
        });
        await page.waitForSelector("#dock-shared-readonly-tag", { timeout: 4000 });
        expect(await page.textContent("#dock-shared-readonly-tag")).toContain("Chỉ xem");
        expect(await page.locator("#btn-open-step-editor").count()).toBe(0);
        const robotsContent = await page.locator('meta[name="robots"]').getAttribute("content");
        expect(robotsContent).toBe("noindex, nofollow");

        // Preserves stepIndex & does not mutate tabStepProgress
        await page.evaluate(() => {
          (window as any).__seedTabStepProgress("tab-isolation-check", 2, 5);
          (window as any).__openShareRoute("validPoseStepShare123");
        });
        await page.waitForSelector('li.step-row[data-step="1"][aria-current="step"]', { timeout: 3000 });
        expect(await page.evaluate(() => (window as any).__readTabStepProgress())).toEqual({
          "tab-isolation-check": { current: 2, total: 5 },
        });

        // 5. Revoked (410) & missing (404) share identical "Liên kết này không còn khả dụng." with NO Retry button
        await page.evaluate(() => { (window as any).__openShareRoute("revokedShare123"); });
        await page.waitForSelector(".axo-error-title", { timeout: 3000 });
        expect(await page.textContent(".axo-error-title")).toBe("Liên kết này không còn khả dụng.");
        expect(await page.locator("#btn-axo-error-retry").count()).toBe(0);

        await page.evaluate(() => { (window as any).__openShareRoute("missingShare123"); });
        await page.waitForTimeout(100);
        expect(await page.textContent(".axo-error-title")).toBe("Liên kết này không còn khả dụng.");
        expect(await page.locator("#btn-axo-error-retry").count()).toBe(0);

        await page.evaluate(() => { (window as any).__openShareRoute("badSchema123"); });
        await page.waitForTimeout(100);
        expect(await page.textContent(".axo-error-title")).toContain("chưa tương thích");

        await page.evaluate(() => { (window as any).__openShareRoute("downShare123"); });
        await page.waitForTimeout(100);
        expect(await page.textContent(".axo-error-title")).toContain("Chưa thể tải liên kết chia sẻ");

        expect(analyzeCalls).toBe(0);
        expect(pageErrors).toEqual([]);
      } finally {
        await browser.close();
      }
    },
    30000,
  );

  it("maps HTTP 500/503/401/410/404 and network failures to friendly Vietnamese without leaking raw details", async () => {
    const { createSimulationShare, mapShareFailureMessage } = await import("../../state/sharing");
    const leakWords = ["Simulated 500", "Backend", "snapshot", "HTTP 500", "HTTP 503"];

    for (const msg of [
      mapShareFailureMessage("http_error", "", "create"),
      mapShareFailureMessage("http_error", "", "open"),
      mapShareFailureMessage("unavailable", "", "create"),
      mapShareFailureMessage("network_offline", "", "create"),
      mapShareFailureMessage("unauthorized", "", "create"),
    ]) {
      for (const word of leakWords) {
        expect(msg).not.toContain(word);
      }
    }

    expect(mapShareFailureMessage("revoked", "SHARE_REVOKED", "open")).toBe(
      "Liên kết này không còn khả dụng.",
    );
    expect(mapShareFailureMessage("not_found", "SHARE_NOT_FOUND", "open")).toBe(
      "Liên kết này không còn khả dụng.",
    );

    const sample = (await import("../../data/offline-catalog")).publicCatalog()[0]!;
    const scene = (sample.envelope as unknown as { scene3d: any }).scene3d;
    const origFetch = globalThis.fetch;
    globalThis.fetch = (async () =>
      new Response(JSON.stringify({ detail: "Simulated 500 Backend snapshot failure" }), {
        status: 500,
        headers: { "Content-Type": "application/json" },
      })) as typeof fetch;
    try {
      const res = await createSimulationShare({
        sourceKey: "history:h1",
        snapshot: {
          schemaVersion: "simulation-share-snapshot/1",
          title: "Test",
          problemStatement: "Test",
          simulationId: "geometry.solid3d",
          domain: "geometry",
          scene3d: scene,
        },
      });
      expect(res.ok).toBe(false);
      if (!res.ok) {
        for (const word of leakWords) {
          expect(res.message).not.toContain(word);
        }
        expect(res.message).toContain("Không thể tạo liên kết chia sẻ lúc này");
      }
    } finally {
      globalThis.fetch = origFetch;
    }
  });

  it("preserves alternativePlans in buildClientSnapshotPayload and forwards them in SharedSimulationView", async () => {
    const { buildClientSnapshotPayload } = await import("../../state/sharing");
    const sample = (await import("../../data/offline-catalog")).publicCatalog()[0]!;
    const scene = (sample.envelope as unknown as { scene3d: any }).scene3d;
    const altPlans = [
      { id: "p1", label: "Cách 1", method: "diameter", scene3d: scene },
      { id: "p2", label: "Cách 2", method: "bisector", scene3d: scene },
    ] as any;
    const payload = buildClientSnapshotPayload({
      title: "Mặt cầu ngoại tiếp",
      problemStatement: "Cho hình chóp S.ABCD...",
      scene3d: scene,
      alternativePlans: altPlans,
    });
    expect(payload.alternativePlans).toHaveLength(2);
    expect(payload.alternativePlans?.[1]?.label).toBe("Cách 2");

    const { readFileSync } = await import("node:fs");
    const { resolve } = await import("node:path");
    const viewerSrc = readFileSync(resolve(import.meta.dirname, "../SharedSimulationView.tsx"), "utf8");
    expect(viewerSrc).toContain("alternativePlans={snap.alternativePlans ?? null}");
  });
});
