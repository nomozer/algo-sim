// @vitest-environment node
import { readFileSync } from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";
import * as esbuild from "esbuild";
import { chromium } from "playwright";
import { describe, expect, it } from "vitest";
import publicSamplesJson from "../../data/advanced-geometry-samples.json";
import type { SimulationEnvelope } from "../../simulations/types";

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const frontendDir = path.resolve(__dirname, "../../..");

const tokensCss = readFileSync(path.join(frontendDir, "src/styles/tokens.css"), "utf-8");
const globalCss = readFileSync(path.join(frontendDir, "src/styles/global.css"), "utf-8");

const pubSamples = (publicSamplesJson as unknown as {
  samples: Array<{ id: string; envelope: SimulationEnvelope & { scene3d?: unknown } }>;
}).samples;

describe("LibraryView + Illustration Mode Batch Integration", () => {
  it("hydrates DP-2, DP-3, and shared_link cards via batch endpoint while preserving static SVGs, fallbacks, 0 WebGL, and logout cleanup", async () => {
    const dp2Scene = pubSamples[0]!.envelope.scene3d;
    const dp3Scene = pubSamples[1]!.envelope.scene3d;
    const sharedScene = pubSamples[5]!.envelope.scene3d;

    const bundled = await esbuild.build({
      stdin: {
        contents: `
          import React from "react";
          import { createRoot } from "react-dom/client";
          import { LibraryView } from "./components/LibraryView";
          import { useAuthStore } from "./state/auth";
          import { usePersonalLibraryStore } from "./state/library";
          import { useLibraryIllustrationStore } from "./simulations/domains/geometry/illustration/library-illustration-client";
          import { getIllustrationCacheStats } from "./simulations/domains/geometry/illustration/illustration-cache";

          const STUDENT = {
            id: 404,
            email: "student404@axo.edu.vn",
            displayName: "Student 404",
            role: "student",
            mustChangePassword: false,
          };

          const BATCH_SCENES = ${JSON.stringify({
            202: { status: "ready", rev: "hist:dp2rev", scene3d: dp2Scene, family: "pyramid" },
            203: { status: "ready", rev: "hist:dp3rev", scene3d: dp3Scene, family: "prism" },
            204: { status: "ready", rev: "share:sh1rev", scene3d: sharedScene, family: "prism" },
          })};

          window.__batchCalls = [];

          const SAVED_ITEMS = [
            {
              id: 201,
              sourceKind: "public_sample",
              sourceRef: "pyramid-three-point-section",
              sampleId: "chop-thiet-dien-ba-diem",
              title: "Bài mẫu thiết diện",
              simulationId: "generic.semantic_program",
              solidFamily: "pyramid",
              stepCount: 8,
              availability: "available",
              canOpen: true,
              savedAt: "2026-12-06T00:00:00Z",
              updatedAt: "2026-12-06T00:00:00Z",
              illustrationRevision: null,
              sourceUpdatedAt: null,
            },
            {
              id: 202,
              sourceKind: "personal_history",
              sourceRef: "hist-dp2-hidden",
              sampleId: null,
              title: "Bài ẩn DP-2",
              simulationId: "generic.semantic_program",
              solidFamily: "pyramid",
              stepCount: 6,
              availability: "available",
              canOpen: true,
              savedAt: "2026-12-06T00:00:00Z",
              updatedAt: "2026-12-06T00:00:00Z",
              illustrationRevision: "hist:dp2rev",
              sourceUpdatedAt: "2026-12-06T01:00:00Z",
            },
            {
              id: 203,
              sourceKind: "personal_history",
              sourceRef: "hist-dp3-old",
              sampleId: null,
              title: "Bài cũ DP-3",
              simulationId: "generic.semantic_program",
              solidFamily: "prism",
              stepCount: 7,
              availability: "available",
              canOpen: true,
              savedAt: "2026-12-06T00:00:00Z",
              updatedAt: "2026-12-06T00:00:00Z",
              illustrationRevision: "hist:dp3rev",
              sourceUpdatedAt: "2026-12-06T01:00:00Z",
            },
            {
              id: 204,
              sourceKind: "shared_link",
              sourceRef: "share-ok-99",
              sampleId: null,
              title: "Bài chia sẻ bất biến",
              simulationId: "generic.semantic_program",
              solidFamily: "prism",
              stepCount: 9,
              availability: "available",
              canOpen: true,
              savedAt: "2026-12-06T00:00:00Z",
              updatedAt: "2026-12-06T00:00:00Z",
              illustrationRevision: "share:sh1rev",
              sourceUpdatedAt: "2026-12-06T01:00:00Z",
            },
            {
              id: 205,
              sourceKind: "personal_history",
              sourceRef: "hist-corrupt",
              sampleId: null,
              title: "Bài lỗi thiếu Scene3D",
              simulationId: "generic.semantic_program",
              solidFamily: "cone",
              stepCount: 4,
              availability: "available",
              canOpen: true,
              savedAt: "2026-12-06T00:00:00Z",
              updatedAt: "2026-12-06T00:00:00Z",
              illustrationRevision: null,
              sourceUpdatedAt: "2026-12-06T01:00:00Z",
            },
            {
              id: 206,
              sourceKind: "shared_link",
              sourceRef: null,
              sampleId: null,
              title: "Mô phỏng không còn khả dụng",
              simulationId: "",
              solidFamily: null,
              stepCount: 0,
              availability: "revoked",
              canOpen: false,
              savedAt: "2026-12-06T00:00:00Z",
              updatedAt: "2026-12-06T00:00:00Z",
              illustrationRevision: null,
              sourceUpdatedAt: null,
            },
          ];

          window.fetch = async (input, init) => {
            const url = typeof input === "string" ? input : input.toString();
            if (url.includes("/api/library/saved/illustrations")) {
              const req = JSON.parse(String(init?.body ?? "{}"));
              window.__batchCalls.push(req.savedIds);
              return new Response(
                JSON.stringify({
                  items: (req.savedIds || []).map((sid) => {
                    const hit = BATCH_SCENES[sid];
                    return {
                      savedId: sid,
                      sourceKind: "personal_history",
                      availability: "available",
                      canOpen: true,
                      simulationId: "generic.semantic_program",
                      solidFamily: hit?.family ?? "pyramid",
                      illustrationRevision: hit?.rev ?? null,
                      sourceUpdatedAt: "2026-12-06T01:00:00Z",
                      illustrationStatus: hit ? "ready" : "missing_scene",
                      scene3d: hit?.scene3d ?? null,
                    };
                  }),
                  maxBatchSize: 24,
                }),
                { status: 200, headers: { "Content-Type": "application/json" } },
              );
            }
            if (url.includes("/api/library/saved")) {
              return new Response(
                JSON.stringify({ items: SAVED_ITEMS, total: SAVED_ITEMS.length, maxItems: 100 }),
                { status: 200, headers: { "Content-Type": "application/json" } },
              );
            }
            return new Response("{}", { status: 404 });
          };

          useAuthStore.setState({ user: STUDENT, resolved: true, authGate: null });
          usePersonalLibraryStore.setState({ status: "idle", hasFetched: false, items: [] });

          window.__logoutUser = () => {
            useAuthStore.setState({ user: null, resolved: true, authGate: null });
          };
          window.__readStoreStats = () => ({
            batchOwner: useLibraryIllustrationStore.getState().ownerUserId,
            batchCount: Object.keys(useLibraryIllustrationStore.getState().entries).length,
            svgCacheSize: getIllustrationCacheStats().size,
            batchCalls: window.__batchCalls,
          });

          const root = createRoot(document.getElementById("root"));
          root.render(React.createElement(LibraryView, { initialTab: "saved" }));
        `,
        resolveDir: path.join(frontendDir, "src"),
        sourcefile: "library-view-illustration-integration-harness.tsx",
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

    const browser = await chromium.launch({ headless: true });
    try {
      const page = await browser.newPage({ viewport: { width: 1280, height: 800 } });
      const pageErrors: string[] = [];
      page.on("pageerror", (err) => pageErrors.push(err.message));

      await page.route("http://axo.test/**", async (route) => {
        const url = new URL(route.request().url());
        if (url.pathname.startsWith("/assets/library/samples/") && url.pathname.endsWith(".svg")) {
          await route.fulfill({
            status: 200,
            contentType: "image/svg+xml",
            body: readFileSync(path.join(frontendDir, "public/assets/library/samples", path.basename(url.pathname))),
          });
          return;
        }
        await route.fulfill({
          status: 200,
          contentType: "text/html; charset=utf-8",
          body: "<!doctype html><html lang='vi'><body><div id='root'></div></body></html>",
        });
      });

      await page.goto("http://axo.test/library");
      await page.addStyleTag({ content: `${tokensCss}\n${globalCss}` });
      await page.addScriptTag({ content: bundled.outputFiles[0]!.text });

      await page.waitForFunction(
        () =>
          [202, 203, 204].every((id) =>
            Boolean(document.querySelector(`[data-saved-id="${id}"] [data-illustration-status="ready"]`)),
          ),
        undefined,
        { timeout: 8000 },
      );

      const snapshot = await page.evaluate(() => {
        const readCard = (id: number) => {
          const thumb = document.querySelector(`[data-saved-id="${id}"] .lib-card-thumb`);
          return {
            illState: thumb?.getAttribute("data-illustration-state") ?? null,
            svgStatus:
              thumb?.querySelector("[data-illustration-status]")?.getAttribute("data-illustration-status") ??
              null,
            hasImg: Boolean(thumb?.querySelector("img.lib-card-thumb-img")),
            hasUnlink: Boolean(thumb?.querySelector(".lib-card-unavailable-thumb")),
          };
        };
        return {
          cards: {
            201: readCard(201),
            202: readCard(202),
            203: readCard(203),
            204: readCard(204),
            205: readCard(205),
            206: readCard(206),
          },
          canvasCount: document.querySelectorAll("canvas").length,
          stats: (window as unknown as { __readStoreStats: () => unknown }).__readStoreStats(),
        };
      });

      expect(snapshot.canvasCount).toBe(0);
      expect(snapshot.cards[201].illState).toBe("static-svg");
      expect(snapshot.cards[201].hasImg).toBe(true);
      expect(snapshot.cards[202].illState).toBe("svg-illustration");
      expect(snapshot.cards[202].svgStatus).toBe("ready");
      expect(snapshot.cards[203].illState).toBe("svg-illustration");
      expect(snapshot.cards[203].svgStatus).toBe("ready");
      expect(snapshot.cards[204].illState).toBe("svg-illustration");
      expect(snapshot.cards[204].svgStatus).toBe("ready");
      expect(snapshot.cards[205].illState).toBe("fallback");
      expect(snapshot.cards[205].svgStatus).toBe("fallback");
      expect(snapshot.cards[206].illState).toBe("fallback");
      expect(snapshot.cards[206].hasUnlink).toBe(true);

      // Corrupt (205) and public_sample (201) and revoked (206) were NOT requested in /illustrations
      const stats = snapshot.stats as {
        batchOwner: number | null;
        batchCount: number;
        svgCacheSize: number;
        batchCalls: number[][];
      };
      expect(stats.batchCalls).toEqual([[202, 203, 204]]);
      expect(stats.svgCacheSize).toBe(3);

      // Bài mẫu tab preserves 11 static SVGs
      await page.click("#lib-tab-samples");
      await page.waitForSelector("#library-cards-grid .lib-card", { timeout: 6000 });
      expect(await page.locator("#library-cards-grid .lib-card").count()).toBe(11);
      const thumbnails = await page.locator("#library-cards-grid img.lib-card-thumb-img").all();
      expect(thumbnails).toHaveLength(11);
      for (const thumbnail of thumbnails) {
        await thumbnail.scrollIntoViewIfNeeded();
        const image = await thumbnail.evaluate(async (node: HTMLImageElement) => {
          await node.decode();
          return { hash: new URL(node.currentSrc).hash, width: node.naturalWidth, height: node.naturalHeight };
        });
        expect(image).toEqual({ hash: "#library-frame", width: 180, height: 110 });
      }
      expect(await page.locator("#library-cards-grid canvas").count()).toBe(0);

      // Logout clears private batch entries + private SVG cache
      await page.evaluate(() => {
        (window as unknown as { __logoutUser: () => void }).__logoutUser();
      });
      await page.waitForTimeout(100);
      const afterLogout = (await page.evaluate(() =>
        (window as unknown as { __readStoreStats: () => unknown }).__readStoreStats(),
      )) as { batchOwner: number | null; batchCount: number; svgCacheSize: number };
      expect(afterLogout.batchOwner).toBeNull();
      expect(afterLogout.batchCount).toBe(0);
      expect(afterLogout.svgCacheSize).toBe(0);
      expect(pageErrors).toEqual([]);
    } finally {
      await browser.close();
    }
  }, 60000);
});
