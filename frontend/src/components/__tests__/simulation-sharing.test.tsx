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

describe("Stage B · Simulation Sharing UI, Read-only Viewer & Routing", () => {
  it(
    "covers Public Library direct link, Guest AuthGate, Owner private->create->copy fallback->revoke, backend unavailable, and /s/:shareId read-only/revoked/404/422/503 without /api/analyze",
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
          const view = useAppStore((s) => s.view);
          window.__setTestMode = setMode;
          if (mode === "viewer" || view === "shared") {
            return React.createElement(SharedSimulationView);
          }
          const isPublic = mode === "dialog-public";
          const sampleId = isPublic ? sample.id : null;
          const historyId = isPublic ? null : "hist-share-test-1";
          return React.createElement(ShareSimulationDialog, {
            open: true,
            onClose: () => {},
            title: sample.title,
            problemStatement: sample.problemText || sample.envelope.description,
            scene,
            activeSampleId: sampleId,
            activeHistoryId: historyId,
            hasActiveEditedScene: !isPublic,
            editSessionId: isPublic ? null : "edit-session-1",
            currentStepIndex: 1,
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
      let serverShareState: "private" | "public_link" | "unavailable" = "private";
      const issuedShareId = "Sh4reT0kenAbcdef123456";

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

          if (parsedUrl.pathname.startsWith("/api/analyze")) {
            analyzeCalls += 1;
            await route.fulfill({ status: 500, body: JSON.stringify({ detail: "Should not run analyze" }) });
            return;
          }

          if (parsedUrl.pathname === "/api/shares/state") {
            shareCalls.push({ method, url: parsedUrl.pathname });
            if (serverShareState === "unavailable") {
              await route.fulfill({
                status: 503,
                contentType: "application/json",
                body: JSON.stringify({ errorCode: "SHARE_SERVICE_UNAVAILABLE", detail: "Backend chia sẻ chưa bật" }),
              });
              return;
            }
            await route.fulfill({
              status: 200,
              contentType: "application/json",
              body: JSON.stringify({
                accessState: serverShareState,
                shareId: serverShareState === "public_link" ? issuedShareId : null,
                shareUrlPath: serverShareState === "public_link" ? `/s/${issuedShareId}` : null,
                schemaVersion: "simulation-share-snapshot/1",
                sourceKey: "hist:hist-share-test-1",
                createdAt: serverShareState === "public_link" ? "2026-12-01T10:00:00Z" : null,
              }),
            });
            return;
          }

          if (parsedUrl.pathname === "/api/shares" && method === "POST") {
            shareCalls.push({ method, url: parsedUrl.pathname });
            serverShareState = "public_link";
            await route.fulfill({
              status: 201,
              contentType: "application/json",
              body: JSON.stringify({
                accessState: "public_link",
                shareId: issuedShareId,
                shareUrlPath: `/s/${issuedShareId}`,
                schemaVersion: "simulation-share-snapshot/1",
                sourceKey: "hist:hist-share-test-1",
                createdAt: "2026-12-01T10:00:00Z",
              }),
            });
            return;
          }

          if (parsedUrl.pathname === `/api/shares/${issuedShareId}` && method === "DELETE") {
            shareCalls.push({ method, url: parsedUrl.pathname });
            serverShareState = "private";
            await route.fulfill({
              status: 200,
              contentType: "application/json",
              body: JSON.stringify({
                ok: true,
                accessState: "private",
                shareId: null,
                revokedShareId: issuedShareId,
                sourceKey: "hist:hist-share-test-1",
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

        // 1. Public Library direct URL without calling /api/shares
        const pubUrlVal = await page.inputValue("#ws-share-link-input");
        expect(pubUrlVal).toContain("http://axo.test/simulation/");
        expect(shareCalls.length).toBe(0);

        // 2. Guest user on non-library simulation -> Private -> "Đăng nhập để chia sẻ" routes to /login (no legacy AuthGate popup)
        await page.evaluate(() => (window as any).__setTestMode("dialog-user"));
        await page.waitForSelector("#btn-share-open-auth-gate", { timeout: 3000 });
        await page.click("#btn-share-open-auth-gate");
        expect(await page.evaluate(() => (window as any).__openAuthGateCalls)).toEqual([]);
        const shareLoginRoute = await page.evaluate(() => {
          const st = (window as any).__readAppViewAndDest?.() ?? null;
          return st;
        });
        expect(shareLoginRoute).toMatchObject({ view: "login", openShareDialog: true });

        // 3. Authenticated Owner -> Private -> Create -> Copy fallback + Clipboard OK -> Confirm Revoke
        await page.evaluate(() => {
          (window as any).__setAuthUser({
            id: 7,
            email: "teacher@axo.test",
            displayName: "GV Test",
            role: "teacher",
          });
        });
        await page.waitForSelector("#btn-share-create", { timeout: 3000 });
        expect(await page.textContent("#ws-share-access-state")).toContain("Riêng tư");

        await page.click("#btn-share-create");
        await page.waitForSelector("#btn-share-revoke-init", { timeout: 3000 });
        const createdLink = await page.inputValue("#ws-share-link-input");
        expect(createdLink).toBe(`http://axo.test/s/${issuedShareId}`);

        // Clipboard denied -> manual select fallback feedback
        await page.evaluate(() => { (window as any).__clipboardMode = "throw"; });
        await page.click("#btn-share-copy-link");
        await page.waitForSelector("#ws-share-feedback", { timeout: 2000 });
        expect(await page.textContent("#ws-share-feedback")).toContain("sao chép thủ công");

        // Clipboard allowed -> normal copy confirmation
        await page.evaluate(() => { (window as any).__clipboardMode = "allow"; });
        await page.click("#btn-share-copy-link");
        await page.waitForTimeout(50);
        expect(await page.evaluate(() => (window as any).__copiedText)).toBe(createdLink);

        // Two-step revoke confirmation
        await page.click("#btn-share-revoke-init");
        await page.waitForSelector("#btn-share-revoke-confirm", { timeout: 2000 });
        await page.click("#btn-share-revoke-confirm");
        await page.waitForSelector("#btn-share-create", { timeout: 3000 });
        expect(await page.textContent("#ws-share-feedback")).toContain("Đã thu hồi liên kết cũ");

        // 4. Backend unavailable displays honest notice instead of private fallback
        serverShareState = "unavailable";
        await page.evaluate(() => {
          (window as any).__setAuthUser({
            id: 8,
            email: "other@axo.test",
            displayName: "Other",
            role: "teacher",
          });
        });
        await page.waitForSelector("#ws-share-unavailable-state", { timeout: 3000 });

        // 5. Public SharedSimulationView /s/:shareId even while signed in as teacher -> strict read-only + noindex + zero Step Editor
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
        // No step editor controls in read-only shared mode!
        expect(await page.locator("#btn-open-step-editor").count()).toBe(0);
        // noindex meta injected
        const robotsContent = await page.locator('meta[name="robots"]').getAttribute("content");
        expect(robotsContent).toBe("noindex, nofollow");

        // 6. Revoked, 404, 422, 503 states
        await page.evaluate(() => { (window as any).__openShareRoute("revokedShare123"); });
        await page.waitForSelector(".axo-error-title", { timeout: 3000 });
        expect(await page.textContent(".axo-error-title")).toContain("thu hồi");

        await page.evaluate(() => { (window as any).__openShareRoute("missingShare123"); });
        await page.waitForTimeout(100);
        expect(await page.textContent(".axo-error-title")).toContain("không tồn tại");

        await page.evaluate(() => { (window as any).__openShareRoute("badSchema123"); });
        await page.waitForTimeout(100);
        expect(await page.textContent(".axo-error-title")).toContain("chưa tương thích");

        await page.evaluate(() => { (window as any).__openShareRoute("downShare123"); });
        await page.waitForTimeout(100);
        expect(await page.textContent(".axo-error-title")).toContain("Chưa thể tải liên kết chia sẻ");

        // Zero calls to /api/analyze throughout the entire sharing & viewer test!
        expect(analyzeCalls).toBe(0);
        expect(pageErrors).toEqual([]);
      } finally {
        await browser.close();
      }
    },
    30000,
  );
});
