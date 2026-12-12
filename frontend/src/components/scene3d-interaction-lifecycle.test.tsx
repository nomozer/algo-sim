import { readFileSync } from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";
import esbuild from "esbuild";
import { chromium } from "playwright";
import { renderToString } from "react-dom/server";
import { describe, expect, it } from "vitest";
import { publicCatalog } from "../data/offline-catalog";
import { registerAllSimulations } from "../simulations";
import type { Scene3D } from "../simulations/domains/geometry/scene3d-model";
import { useAuthStore } from "../state/auth";
import { useAppStore } from "../state/store";
import { AxoWorkspaceV62 } from "./SimulationWorkspace";

registerAllSimulations();

const __filename = fileURLToPath(import.meta.url);
const __dirname = path.dirname(__filename);
const frontendDir = path.resolve(__dirname, "../..");
const tokensCss = readFileSync(path.join(frontendDir, "src/styles/tokens.css"), "utf8");
const globalCss = readFileSync(path.join(frontendDir, "src/styles/global.css"), "utf8");

describe("Scene3D interactive exploration lifecycle & shortcut isolation", () => {
  it("hides #geo-exploration-bar, #dock-exploration-steps-note, and unmodified #dock-exploration-steps-status while preserving toolbar, playback, and 0 right-card", () => {
    const sample = publicCatalog()[0]!;
    const scene = (sample.envelope as unknown as { scene3d: Scene3D }).scene3d;
    useAppStore.getState().reset();
    useAppStore.getState().openSampleById(sample.id);
    useAuthStore.setState({ user: null, resolved: true });

    const html = renderToString(
      <AxoWorkspaceV62
        scene={scene}
        de={sample.envelope.problem_statement ?? sample.envelope.description}
        deSource="catalog"
        tieuDe={sample.title}
        initialDockCollapsed={false}
      />,
    );

    expect(html).not.toContain('id="geo-exploration-bar"');
    expect(html).not.toContain('id="dock-exploration-steps-note"');
    expect(html).not.toContain('id="dock-exploration-steps-status"');
    expect(html).not.toContain('id="dock-context-object-mount"');
    expect(html).not.toContain('class="context-object-card"');
    expect(html).toContain('id="floating-toolbar-3d"');
    expect(html).toContain('id="btn-reset-pos"');
    expect(html).toContain('id="playback-pa-capsule"');
    expect(html).toContain('id="dock-steps-ul"');
  });

  it(
    "drives direct manipulation drag, conditional #dock-exploration-steps-status, Unified One-Click Restore (#btn-reset-pos), guarded Ctrl+Z/Y, immutable snapshot, and sample switch reset",
    async () => {
      const harnessCode = `
        import React, { useState } from "react";
        import { createRoot } from "react-dom/client";
        import { AxoWorkspaceV62 } from "./components/SimulationWorkspace";
        import { publicCatalog } from "./data/offline-catalog";
        import { historyStore } from "./state/history";
        import { registerAllSimulations } from "./simulations";
        import { useAuthStore } from "./state/auth";
        import { useAppStore } from "./state/store";

        registerAllSimulations();
        const catalog = publicCatalog();
        useAuthStore.setState({
          user: { id: 10, email: "student@example.com", displayName: "HS Test", role: "student" },
          resolved: true,
        });
        useAppStore.getState().reset();
        const first = catalog[0];
        const hist = historyStore.record(first.envelope, first.envelope.problem_statement || first.title, "hist-ige-1");
        useAppStore.getState().openSampleById(first.id);

        window.__getOriginalMCoords = () => {
          const s = catalog[0].envelope.scene3d;
          return JSON.stringify(s.objects.find((o) => o.id === "M")?.xyz ?? null);
        };
        window.__getHistorySnapshotCoords = () => {
          const h = historyStore.list().find((x) => x.id === "hist-ige-1");
          return JSON.stringify(h?.envelope?.scene3d?.objects?.find((o) => o.id === "M")?.xyz ?? null);
        };

        function Harness() {
          const [idx, setIdx] = useState(0);
          window.__switchSampleIdx = (nextIdx) => {
            const target = catalog[nextIdx];
            useAppStore.getState().openSampleById(target.id);
            setIdx(nextIdx);
          };
          const s = catalog[idx];
          return React.createElement(
            "div",
            { style: { width: "100vw", height: "100vh", position: "relative" } },
            React.createElement("input", {
              id: "test-shortcut-input",
              type: "text",
              "aria-label": "Test shortcut focus guard",
              style: { position: "fixed", left: "8px", bottom: "8px", zIndex: 9999, width: "120px" },
            }),
            React.createElement(AxoWorkspaceV62, {
              scene: s.envelope.scene3d,
              de: s.envelope.problem_statement || s.envelope.description,
              deSource: "catalog",
              tieuDe: s.title,
              initialDockCollapsed: false,
            }),
          );
        }

        createRoot(document.getElementById("root")).render(React.createElement(Harness));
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
          "__AXO_DEV_DIAGNOSTICS__": "true",
        },
      });

      const htmlDoc = `<!DOCTYPE html><html lang="vi"><head><meta charset="utf-8" /><style>${tokensCss}\n${globalCss}\nhtml, body { margin: 0; height: 100%; }</style></head><body><div id="root"></div><script type="module" src="/bundle.js"></script></body></html>`;

      const browser = await chromium.launch({ headless: true });
      const context = await browser.newContext({ viewport: { width: 1280, height: 800 } });
      const page = await context.newPage();
      const pageErrors: string[] = [];
      page.on("pageerror", (e) => pageErrors.push(e.message));

      try {
        await page.route("http://axo-ige.test/**", async (route) => {
          const url = route.request().url();
          if (url === "http://axo-ige.test/bundle.js") {
            await route.fulfill({ status: 200, contentType: "application/javascript; charset=utf-8", body: built.outputFiles[0]!.text });
          } else {
            await route.fulfill({ status: 200, contentType: "text/html; charset=utf-8", body: htmlDoc });
          }
        });

        await page.goto("http://axo-ige.test/app", { waitUntil: "domcontentloaded" });
        await page.waitForSelector("canvas", { timeout: 10000 });
        await page.waitForFunction(() => {
          const anchors = (window as unknown as { __geo3d_editable_anchors?: Record<string, { x: number; y: number; dx: number; dy: number }> }).__geo3d_editable_anchors;
          return Boolean(anchors && Object.keys(anchors).length > 0 && anchors.M);
        }, { timeout: 10000 });

        expect(await page.locator("#geo-exploration-bar").count()).toBe(0);
        expect(await page.locator("#dock-exploration-steps-note").count()).toBe(0);
        expect(await page.locator("#dock-exploration-steps-status").count()).toBe(0);

        // Expand floating toolbar if collapsed, toggle X-Ray, and switch to penultimate step to verify Unified Restore preserves both
        if (await page.locator("#btn-tb-expand").isVisible()) {
          await page.click("#btn-tb-expand", { timeout: 5000 });
          await page.waitForTimeout(80);
        }
        await page.click("#btn-xray", { timeout: 5000 });
        await page.waitForTimeout(80);
        const totalStepsLi = await page.locator("#dock-steps-ul li").count();
        if (totalStepsLi >= 2) {
          await page.locator("#dock-steps-ul li").nth(totalStepsLi - 2).click({ timeout: 5000 });
          await page.waitForFunction(() => {
            const anchors = (window as unknown as { __geo3d_editable_anchors?: Record<string, { x: number; y: number }> }).__geo3d_editable_anchors;
            return Boolean(anchors && anchors.M);
          }, { timeout: 5000 });
        }
        const xrayBeforeRestore = await page.evaluate(
          () => (window as unknown as { __geo3d_xray_active?: boolean }).__geo3d_xray_active,
        );
        const stepCounterBeforeRestore = await page.locator("#dock-steps-counter").innerText();

        const initialStepsCount = await page.locator("#dock-steps-ul li").count();
        const initialStepsText = await page.locator("#dock-steps-ul").innerText();
        const origCoordsBefore = await page.evaluate(() => (window as unknown as { __getOriginalMCoords: () => string }).__getOriginalMCoords());

        const anchorBefore = await page.evaluate(() => {
          const rect = document.querySelector("canvas")!.getBoundingClientRect();
          const a = (window as unknown as { __geo3d_editable_anchors: Record<string, { x: number; y: number; dx: number; dy: number }> }).__geo3d_editable_anchors.M!;
          return { left: rect.left, top: rect.top, ...a };
        });

        const norm = Math.max(1, Math.hypot(anchorBefore.dx, anchorBefore.dy));
        const startX = anchorBefore.left + anchorBefore.x;
        const startY = anchorBefore.top + anchorBefore.y;
        const endX = startX + (anchorBefore.dx / norm) * 44;
        const endY = startY + (anchorBefore.dy / norm) * 44;

        await page.mouse.move(startX, startY);
        await page.mouse.down();
        await page.mouse.move(startX + (anchorBefore.dx / norm) * 24, startY + (anchorBefore.dy / norm) * 24, { steps: 5 });
        // Drag tooltip suppressed while actively dragging
        expect(await page.locator(".scene-tooltip").count()).toBe(0);
        await page.mouse.move(endX, endY, { steps: 5 });
        await page.mouse.up();
        await page.waitForTimeout(160);

        // Conditional compact status appears in Steps dock without extra bar/card/note
        expect(await page.locator("#geo-exploration-bar").count()).toBe(0);
        expect(await page.locator("#dock-exploration-steps-note").count()).toBe(0);
        await page.waitForSelector("#dock-exploration-steps-status", { timeout: 3000 });
        expect(await page.locator("#dock-exploration-steps-status").innerText()).toBe("Các bước theo đề bài gốc");
        expect(await page.locator("#dock-steps-ul li").count()).toBe(initialStepsCount);
        expect(await page.locator("#dock-steps-ul").innerText()).toBe(initialStepsText);
        expect(await page.evaluate(() => (window as unknown as { __geo3d_orbit_enabled?: boolean }).__geo3d_orbit_enabled)).toBe(true);

        // Anchor actually moved in 3D projection
        const anchorAfterDrag = await page.evaluate(() =>
          (window as unknown as { __geo3d_editable_anchors: Record<string, { x: number; y: number }> }).__geo3d_editable_anchors.M!,
        );
        expect(Math.hypot(anchorAfterDrag.x - anchorBefore.x, anchorAfterDrag.y - anchorBefore.y)).toBeGreaterThan(4);

        // Original immutable snapshot in store & history stays untouched
        expect(await page.evaluate(() => (window as unknown as { __getOriginalMCoords: () => string }).__getOriginalMCoords())).toBe(origCoordsBefore);
        expect(await page.evaluate(() => (window as unknown as { __getHistorySnapshotCoords: () => string }).__getHistorySnapshotCoords())).toBe(origCoordsBefore);

        // Input focus guards Ctrl+Z from undoing 3D exploration
        await page.click("#test-shortcut-input", { timeout: 5000 });
        await page.keyboard.press("Control+z");
        await page.waitForTimeout(80);
        expect(await page.locator("#dock-exploration-steps-status").count()).toBe(1);

        // Open Share modal also guards Ctrl+Z from undoing 3D exploration
        await page.click("#btn-sim-share", { timeout: 5000 });
        await page.waitForSelector("#ws-share-dialog", { timeout: 2000 });
        await page.keyboard.press("Control+z");
        await page.waitForTimeout(80);
        expect(await page.locator("#dock-exploration-steps-status").count()).toBe(1);
        await page.keyboard.press("Escape");
        expect(await page.locator("#ws-share-dialog").count()).toBe(0);

        // Stage Ctrl+Z / Ctrl+Y toggle exploration history cleanly
        await page.click("canvas", { position: { x: 10, y: 10 }, timeout: 5000 });
        await page.keyboard.press("Control+z");
        await page.waitForTimeout(100);
        expect(await page.locator("#dock-exploration-steps-status").count()).toBe(0);
        const anchorUndone = await page.evaluate(() =>
          (window as unknown as { __geo3d_editable_anchors: Record<string, { x: number; y: number }> }).__geo3d_editable_anchors.M!,
        );
        expect(Math.hypot(anchorUndone.x - anchorBefore.x, anchorUndone.y - anchorBefore.y)).toBeLessThan(2);

        await page.keyboard.press("Control+y");
        await page.waitForTimeout(100);
        expect(await page.locator("#dock-exploration-steps-status").count()).toBe(1);
        const anchorRedone = await page.evaluate(() =>
          (window as unknown as { __geo3d_editable_anchors: Record<string, { x: number; y: number }> }).__geo3d_editable_anchors.M!,
        );
        expect(Math.hypot(anchorRedone.x - anchorAfterDrag.x, anchorRedone.y - anchorAfterDrag.y)).toBeLessThan(2);

        // Unified One-Click Restore via #btn-reset-pos restores geometry + clears status, keeps display settings & current_step, zero popups/toasts
        await page.click("#btn-reset-pos", { timeout: 5000 });
        await page.waitForTimeout(150);
        expect(await page.locator("#geo-exploration-bar").count()).toBe(0);
        expect(await page.locator("#dock-exploration-steps-note").count()).toBe(0);
        expect(await page.locator("#dock-exploration-steps-status").count()).toBe(0);
        expect(await page.locator('[role="alertdialog"], .context-object-card').count()).toBe(0);
        expect(await page.locator("#dock-steps-counter").innerText()).toBe(stepCounterBeforeRestore);
        expect(
          await page.evaluate(() => (window as unknown as { __geo3d_xray_active?: boolean }).__geo3d_xray_active),
        ).toBe(xrayBeforeRestore);
        const anchorRestored = await page.evaluate(() =>
          (window as unknown as { __geo3d_editable_anchors: Record<string, { x: number; y: number }> }).__geo3d_editable_anchors.M!,
        );
        expect(Math.hypot(anchorRestored.x - anchorBefore.x, anchorRestored.y - anchorBefore.y)).toBeLessThan(2);

        // Switching sample resets exploration state cleanly
        await page.mouse.move(startX, startY);
        await page.mouse.down();
        await page.mouse.move(endX, endY, { steps: 8 });
        await page.mouse.up();
        await page.waitForSelector("#dock-exploration-steps-status", { timeout: 3000 });
        await page.evaluate(() => (window as unknown as { __switchSampleIdx: (i: number) => void }).__switchSampleIdx(1));
        await page.waitForTimeout(150);
        expect(await page.locator("#geo-exploration-bar").count()).toBe(0);
        expect(await page.locator("#dock-exploration-steps-note").count()).toBe(0);
        expect(await page.locator("#dock-exploration-steps-status").count()).toBe(0);

        expect(pageErrors).toEqual([]);
      } finally {
        await browser.close();
      }
    },
    45000,
  );

  it(
    "matches fresh full rebuild after incremental drag & topology transition (6->5->6) while preserving original scene, Library, and Sharing snapshots",
    async () => {
      const http = await import("node:http");
      const frontendRoot = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "../..");
      const harnessCode = `
        import React, { useState } from "react";
        import { createRoot } from "react-dom/client";
        import "./src/styles/tokens.css";
        import "./src/styles/shell-base.css";
        import "./src/styles/load-app-styles";
        import { publicCatalog } from "./src/data/offline-catalog";
        import { registerAllSimulations } from "./src/simulations";
        import { evaluateExplorationScene, analyzeSceneExplorationCapabilities } from "./src/simulations/domains/geometry/scene3d-exploration";
        import { AxoWorkspaceV62 } from "./src/components/SimulationWorkspace";
        import { useAppStore } from "./src/state/store";
        import { useAuthStore } from "./src/state/auth";

        registerAllSimulations();
        const catalogById = new Map(publicCatalog().map((s) => [s.id, s]));

        function mountState(sampleId, mountKey, overrides) {
          const s = catalogById.get(sampleId);
          if (!s) throw new Error("Missing sample: " + sampleId);
          const raw = s.envelope.scene3d;
          const scene = overrides ? evaluateExplorationScene(raw, overrides).scene : raw;
          useAuthStore.setState({
            user: { id: 42, email: "validator@algosim.local", displayName: "Validator", role: "user", emailVerified: true },
            accessToken: "mock-token",
            initialized: true,
          });
          useAppStore.setState({
            activeSampleId: sampleId,
            activeHistoryId: null,
            active: {
              sampleId,
              envelope: { ...s.envelope, scene3d: scene },
              loading: false,
              error: null,
            },
          });
          return { s, scene };
        }

        const initial = mountState("chop-thiet-dien-ba-diem", 0, null);
        function Harness() {
          const [st, setSt] = useState({ sampleId: "chop-thiet-dien-ba-diem", mountKey: 0, scene: initial.scene, s: initial.s });
          window.__setHarnessSample = (sampleId, overrides, forceNewKey) => {
            const next = mountState(sampleId, forceNewKey ? st.mountKey + 1 : st.mountKey, overrides || null);
            setSt((prev) => ({
              sampleId,
              mountKey: forceNewKey ? prev.mountKey + 1 : prev.mountKey,
              scene: next.scene,
              s: next.s,
            }));
          };
          window.__evalSampleOverride = (sampleId, overrides) => {
            const base = catalogById.get(sampleId).envelope.scene3d;
            const res = evaluateExplorationScene(base, overrides);
            const caps = Array.from(analyzeSceneExplorationCapabilities(base).entries()).map(([k, v]) => [k, v.mode]);
            return { ok: res.ok, caps, rawJson: JSON.stringify(base) };
          };
          return React.createElement(AxoWorkspaceV62, {
            key: String(st.sampleId) + ":" + String(st.mountKey),
            scene: st.scene,
            tieuDe: st.s.envelope.title,
            de: st.s.problemText,
            deSource: "catalog",
            initialStep: Math.max(0, (st.s.envelope.config?.frames?.length ?? 1) - 1),
            initialTbCollapsed: false,
          });
        }
        createRoot(document.getElementById("root")).render(React.createElement(Harness));
      `;

      const built = await esbuild.build({
        stdin: { contents: harnessCode, resolveDir: frontendRoot, loader: "tsx" },
        bundle: true,
        format: "esm",
        jsx: "automatic",
        write: false,
        outdir: path.join(frontendRoot, "dist-test-harness"),
        define: { "process.env.NODE_ENV": '"production"', "__AXO_DEV_DIAGNOSTICS__": "true" },
      });

      const files = new Map<string, { body: Uint8Array; ct: string }>();
      let jsName = "stdin.js";
      let cssName = "";
      for (const f of built.outputFiles) {
        const base = path.basename(f.path);
        if (base.endsWith(".js")) {
          jsName = base;
          files.set("/" + base, { body: f.contents, ct: "text/javascript; charset=utf-8" });
        } else if (base.endsWith(".css")) {
          cssName = base;
          files.set("/" + base, { body: f.contents, ct: "text/css; charset=utf-8" });
        }
      }
      const html = `<!doctype html><html><head><meta charset="utf-8">${cssName ? `<link rel="stylesheet" href="/${cssName}">` : ""}<style>html,body,#root{margin:0;width:100%;height:100%;}</style></head><body><div id="root"></div><script type="module" src="/${jsName}"></script></body></html>`;

      const srv = http.createServer((req, res) => {
        const urlPath = (req.url ?? "/").split("?")[0]!;
        if (urlPath === "/") {
          res.writeHead(200, { "Content-Type": "text/html; charset=utf-8" });
          res.end(html);
          return;
        }
        const entry = files.get(urlPath);
        if (entry) {
          res.writeHead(200, { "Content-Type": entry.ct });
          res.end(entry.body);
          return;
        }
        res.writeHead(204);
        res.end();
      });
      await new Promise<void>((resolve) => srv.listen(0, "127.0.0.1", () => resolve()));
      const port = (srv.address() as { port: number }).port;

      const browser = await chromium.launch({
        headless: true,
        args: ["--use-gl=angle", "--use-angle=swiftshader", "--enable-webgl"],
      });
      try {
        const page = await browser.newPage({ viewport: { width: 1280, height: 800 } });
        const pageErrors: string[] = [];
        page.on("pageerror", (e) => pageErrors.push(e.message));

        const savedBodies: any[] = [];
        await page.route("**/api/library**", async (route) => {
          const req = route.request();
          if (req.method() === "POST") {
            try { savedBodies.push(JSON.parse(req.postData() ?? "{}")); } catch {}
            await route.fulfill({
              status: 200,
              contentType: "application/json",
              body: JSON.stringify({
                item: {
                  id: 901, sourceKind: "public_sample", sourceRef: "pyramid-three-point-section",
                  sampleId: "chop-thiet-dien-ba-diem", title: "Thiết diện hình chóp qua ba điểm",
                  simulationId: "generic.semantic_program", solidFamily: "pyramid", stepCount: 10,
                  availability: "available", canOpen: true, savedAt: new Date().toISOString(), updatedAt: new Date().toISOString(),
                },
              }),
            });
          } else {
            await route.fulfill({ status: 200, contentType: "application/json", body: JSON.stringify({ items: [] }) });
          }
        });
        await page.route("**/api/shares**", async (route) => {
          await route.fulfill({ status: 200, contentType: "application/json", body: JSON.stringify({ shareId: "mock-share-1" }) });
        });

        await page.goto(`http://127.0.0.1:${port}/`, { waitUntil: "domcontentloaded" });
        await page.waitForFunction(() => Boolean((window as any).__geo3d_editable_anchors?.M), null, { timeout: 15000 });

        const snapBefore = await page.evaluate(() => (window as any).__evalSampleOverride("chop-thiet-dien-ba-diem", { M: 0.5 }).rawJson);
        const initState = await page.evaluate(() => ({
          buildCount: (window as any).__geo3d_geometry_build_count ?? 0,
          anchorM: (window as any).__geo3d_editable_anchors.M,
          rendered: (window as any).__geo3d_rendered_object_ids,
          vis: (window as any).__geo3d_visible_edge_ids,
          hid: (window as any).__geo3d_hidden_edge_ids,
        }));

        // Incremental drag along M's screen axis using canvas bounding box offset
        const canvasBox = await page.locator("#stage-3d-box canvas").boundingBox();
        expect(canvasBox).not.toBeNull();
        const startX = canvasBox!.x + initState.anchorM.x;
        const startY = canvasBox!.y + initState.anchorM.y;
        const axLen = Math.hypot(initState.anchorM.dx, initState.anchorM.dy) || 1;
        const ux = initState.anchorM.dx / axLen;
        const uy = initState.anchorM.dy / axLen;
        await page.mouse.move(startX, startY);
        await page.mouse.down();
        await page.mouse.move(startX + ux * 28, startY + uy * 28, { steps: 10 });
        await page.mouse.up();
        await page.waitForSelector("#dock-exploration-steps-status", { timeout: 5000 });

        const incState = await page.evaluate(() => {
          const markers = ((window as any).__geo3d_vertex_markers ?? []) as Array<{ id: string | null; center: number[] }>;
          const m = markers.find((v) => v.id === "M")?.center;
          const s = markers.find((v) => v.id === "S")?.center;
          const a = markers.find((v) => v.id === "A")?.center;
          let tActual = 0.5;
          if (m && s && a) {
            const asVec = [s[0] - a[0], s[1] - a[1], s[2] - a[2]];
            const amVec = [m[0] - a[0], m[1] - a[1], m[2] - a[2]];
            const denom = asVec[0] * asVec[0] + asVec[1] * asVec[1] + asVec[2] * asVec[2];
            if (denom > 1e-8) tActual = (amVec[0] * asVec[0] + amVec[1] * asVec[1] + amVec[2] * asVec[2]) / denom;
          }
          return {
            tActual,
            mCenter: m,
            buildCount: (window as any).__geo3d_geometry_build_count ?? 0,
            anchorM: (window as any).__geo3d_editable_anchors.M,
            rendered: [...((window as any).__geo3d_rendered_object_ids ?? [])].sort(),
            vis: [...((window as any).__geo3d_visible_edge_ids ?? [])].sort(),
            hid: [...((window as any).__geo3d_hidden_edge_ids ?? [])].sort(),
            rightAngles: [...((window as any).__geo3d_certified_right_angle_ids ?? [])].sort(),
            labels: ((window as any).__geo3d_point_label_boxes ?? []).map((b: any) => b.id).sort(),
          };
        });
        expect(incState.buildCount).toBe(initState.buildCount);
        expect(Math.hypot(incState.anchorM.x - initState.anchorM.x, incState.anchorM.y - initState.anchorM.y)).toBeGreaterThan(4);

        // Step click + Playback toggle during exploration
        const stepRow = page.locator('.step-row[data-step="2"]');
        if ((await stepRow.count()) > 0) {
          await stepRow.click();
        }
        const playBtn = page.locator("#pa-play");
        if ((await playBtn.count()) > 0) {
          await playBtn.click();
          await page.waitForTimeout(120);
          await playBtn.click();
        }

        // Open Share dialog while modified: verify public library URL stays on ORIGINAL sample (no mutated variant leaked)
        await page.click("#btn-sim-share");
        await page.waitForSelector("#ws-share-dialog", { timeout: 4000 });
        const shareVal = await page.inputValue("#ws-share-link-input");
        expect(shareVal).toContain("pyramid-three-point-section");
        await page.click("#btn-share-dialog-close");

        // Save to Library while modified: verify original catalog reference saved cleanly without exploration payload
        await page.click("#btn-sim-more");
        await page.waitForSelector("#btn-ws-manage-save", { timeout: 3000 });
        await page.click("#btn-ws-manage-save");
        await page.waitForTimeout(250);
        expect(savedBodies.length).toBeGreaterThanOrEqual(1);
        expect(savedBodies[0].sourceKind).toBe("public_sample");
        expect(savedBodies[0].sourceRef).toBe("pyramid-three-point-section");
        expect(savedBodies[0].scene3d).toBeUndefined();

        // Unified One-Click Restore (#btn-reset-pos) restores baseline state & clears status badge
        await page.click("#btn-reset-pos");
        await page.waitForTimeout(150);
        expect(await page.locator("#dock-exploration-steps-status").count()).toBe(0);
        const restoredState = await page.evaluate(() => ({
          anchorM: (window as any).__geo3d_editable_anchors.M,
          snapAfter: (window as any).__evalSampleOverride("chop-thiet-dien-ba-diem", { M: 0.5 }).rawJson,
        }));
        expect(restoredState.snapAfter).toBe(snapBefore);
        expect(Math.hypot(restoredState.anchorM.x - initState.anchorM.x, restoredState.anchorM.y - initState.anchorM.y)).toBeLessThan(1.5);

        // Fresh Full Rebuild of the EXACT same edited state matches incremental render (centers, objects, vis/hid edges, right angles, labels, anchors) & Cube 6->5->6 topology switch rebuilds cleanly
        await page.evaluate((tVal) => (window as any).__setHarnessSample("chop-thiet-dien-ba-diem", { M: tVal }, true), incState.tActual);
        await page.waitForFunction(() => Boolean((window as any).__geo3d_editable_anchors?.M), null, { timeout: 10000 });
        const freshChop = await page.evaluate(() => {
          const markers = ((window as any).__geo3d_vertex_markers ?? []) as Array<{ id: string | null; center: number[] }>;
          return {
            mCenter: markers.find((v) => v.id === "M")?.center,
            anchorM: (window as any).__geo3d_editable_anchors.M,
            rendered: [...((window as any).__geo3d_rendered_object_ids ?? [])].sort(),
            vis: [...((window as any).__geo3d_visible_edge_ids ?? [])].sort(),
            hid: [...((window as any).__geo3d_hidden_edge_ids ?? [])].sort(),
            rightAngles: [...((window as any).__geo3d_certified_right_angle_ids ?? [])].sort(),
            labels: ((window as any).__geo3d_point_label_boxes ?? []).map((b: any) => b.id).sort(),
          };
        });
        expect(freshChop.rendered).toEqual(incState.rendered);
        expect(freshChop.vis).toEqual(incState.vis);
        expect(freshChop.hid).toEqual(incState.hid);
        expect(freshChop.rightAngles).toEqual(incState.rightAngles);
        expect(freshChop.labels).toEqual(incState.labels);
        if (freshChop.mCenter && incState.mCenter) {
          expect(Math.hypot(freshChop.mCenter[0] - incState.mCenter[0], freshChop.mCenter[1] - incState.mCenter[1], freshChop.mCenter[2] - incState.mCenter[2])).toBeLessThan(2e-3);
        }

        await page.evaluate(() => (window as any).__setHarnessSample("lap-phuong-thiet-dien-bat-ky", null, true));
        await page.waitForFunction(() => Boolean((window as any).__geo3d_editable_anchors?.M), null, { timeout: 10000 });
        const cubeBox = await page.locator("#stage-3d-box canvas").boundingBox();
        const cubeInit = await page.evaluate(() => ({
          buildCount: (window as any).__geo3d_geometry_build_count ?? 0,
          anchorM: (window as any).__geo3d_editable_anchors.M,
          sectionToken: ((window as any).__geo3d_rendered_object_ids ?? []).find((id: string) => id.startsWith("thiet_dien#")) ?? "",
        }));
        expect(cubeInit.sectionToken.startsWith("thiet_dien#6")).toBe(true);
        const cLen = Math.hypot(cubeInit.anchorM.dx, cubeInit.anchorM.dy) || 1;
        const cStartX = cubeBox!.x + cubeInit.anchorM.x;
        const cStartY = cubeBox!.y + cubeInit.anchorM.y;
        await page.mouse.move(cStartX, cStartY);
        await page.mouse.down();
        await page.mouse.move(
          cStartX + (cubeInit.anchorM.dx / cLen) * (1.45 * cLen),
          cStartY + (cubeInit.anchorM.dy / cLen) * (1.45 * cLen),
          { steps: 12 },
        );
        await page.mouse.up();
        await page.waitForSelector("#dock-exploration-steps-status", { timeout: 4000 });
        await page.waitForTimeout(150);
        const cubeTopo = await page.evaluate(() => ({
          buildCount: (window as any).__geo3d_geometry_build_count ?? 0,
          sectionToken: ((window as any).__geo3d_rendered_object_ids ?? []).find((id: string) => id.startsWith("thiet_dien#")) ?? "",
        }));
        expect(cubeTopo.buildCount).toBeGreaterThan(cubeInit.buildCount);
        expect(cubeTopo.sectionToken.startsWith("thiet_dien#5")).toBe(true);
        await page.click("#btn-reset-pos");
        await page.waitForTimeout(150);
        const cubeBack = await page.evaluate(() => ({
          buildCount: (window as any).__geo3d_geometry_build_count ?? 0,
          sectionToken: ((window as any).__geo3d_rendered_object_ids ?? []).find((id: string) => id.startsWith("thiet_dien#")) ?? "",
        }));
        expect(cubeBack.buildCount).toBeGreaterThan(cubeTopo.buildCount);
        expect(cubeBack.sectionToken).toBe(cubeInit.sectionToken);

        expect(pageErrors).toEqual([]);
      } finally {
        await browser.close();
        srv.close();
      }
    },
    60000,
  );
});
