import { readFileSync } from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";
import esbuild from "esbuild";
import { chromium } from "playwright";
import { describe, expect, it, beforeEach, vi } from "vitest";
import { renderToString } from "react-dom/server";
import { LibraryView } from "../../components/LibraryView";
import { publicCatalog } from "../../data/offline-catalog";
import { registerAllSimulations } from "../../simulations";
import { useAuthStore } from "../auth";
import { historyStore } from "../history";
import { usePersonalLibraryStore } from "../library";
import { useAppStore } from "../store";
import { GeometryFamilyIcon, normalizeGeometryFamily } from "../../components/geometry2d/family-icons";

const __filename = fileURLToPath(import.meta.url);
const __dirname = path.dirname(__filename);
const frontendDir = path.resolve(__dirname, "../../..");
const tokensCss = readFileSync(path.join(frontendDir, "src/styles/tokens.css"), "utf8");
const globalCss = readFileSync(path.join(frontendDir, "src/styles/global.css"), "utf8");

describe("Personal Library Store & LibraryView Đã lưu Tabs (Stage X)", () => {
  beforeEach(() => {
    vi.restoreAllMocks();
    useAuthStore.setState({ user: null, resolved: true, authGate: null });
    usePersonalLibraryStore.getState().resetLibraryState();
  });

  it("routes guest Save to dedicated /login page without opening AuthGate modal, persists pending save, and clears on cancel", async () => {
    const out = await usePersonalLibraryStore.getState().toggleSaveSimulation({
      sourceKind: "shared_link",
      sourceRef: "share-xyz-123",
      title: "Mô phỏng giáo viên",
    });
    expect(out.status).toBe("auth_required");
    expect(useAuthStore.getState().authGate).toBeNull();
    expect(useAppStore.getState().view).toBe("login");
    expect(usePersonalLibraryStore.getState().pendingAuthSave?.sourceRef).toBe("share-xyz-123");

    usePersonalLibraryStore.getState().setPendingAuthSave(null);
    expect(usePersonalLibraryStore.getState().pendingAuthSave).toBeNull();
  });

  it("deduplicates concurrent save clicks, handles 409 limit & 503 unavailable without fake success", async () => {
    useAuthStore.setState({
      user: {
        id: 5,
        email: "hs@axo.edu.vn",
        displayName: "HS",
        role: "student",
        mustChangePassword: false,
      },
      resolved: true,
    });

    let callCount = 0;
    let resolveFirst!: (r: Response) => void;
    const firstPromise = new Promise<Response>((resolve) => {
      resolveFirst = resolve;
    });

    vi.spyOn(globalThis, "fetch").mockImplementation(() => {
      callCount += 1;
      if (callCount === 1) return firstPromise;
      if (callCount === 2) {
        return Promise.resolve(
          new Response(
            JSON.stringify({
              errorCode: "LIBRARY_LIMIT_REACHED",
              detail: "Thư viện đã đạt giới hạn tối đa 100 mô phỏng đã lưu.",
            }),
            { status: 409 },
          ),
        );
      }
      return Promise.resolve(
        new Response(
          JSON.stringify({ errorCode: "LIBRARY_UNAVAILABLE", detail: "Chưa migrate." }),
          { status: 503 },
        ),
      );
    });

    const p1 = usePersonalLibraryStore.getState().toggleSaveSimulation({
      sourceKind: "public_sample",
      sourceRef: "chop-thiet-dien-ba-diem",
    });
    const p2 = usePersonalLibraryStore.getState().toggleSaveSimulation({
      sourceKind: "public_sample",
      sourceRef: "pyramid-three-point-section",
    });

    expect((await p2).status).toBe("busy");
    expect(callCount).toBe(1);

    resolveFirst(
      new Response(
        JSON.stringify({
          item: {
            id: 11,
            sourceKind: "public_sample",
            sourceRef: "pyramid-three-point-section",
            sampleId: "chop-thiet-dien-ba-diem",
            title: "Thiết diện hình chóp",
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
        { status: 201 },
      ),
    );
    const r1 = await p1;
    expect(r1.ok).toBe(true);
    expect(r1.toastTitle).toBe("Đã lưu vào thư viện");

    // 409 limit error returns warning toast without mutating items
    const limitRes = await usePersonalLibraryStore.getState().toggleSaveSimulation({
      sourceKind: "public_sample",
      sourceRef: "cube-hexagonal-plane-section",
    });
    expect(limitRes.ok).toBe(false);
    expect(limitRes.status).toBe("limit_reached");
    expect(limitRes.toastTitle).toBe("Thư viện đã đạt giới hạn lưu");

    // 503 unmigrated backend marks status unavailable
    await usePersonalLibraryStore.getState().fetchSavedLibrary();
    expect(usePersonalLibraryStore.getState().status).toBe("unavailable");
  });

  it("renders LibraryView Bài mẫu (11 samples untouched) & guest Đã lưu SSR, plus authenticated Đã lưu states in Chromium", async () => {
    // 1. Default Bài mẫu tab keeps all 11 public cards intact in SSR
    const samplesHtml = renderToString(<LibraryView />);
    expect(samplesHtml).toContain('id="lib-tab-samples"');
    expect(samplesHtml).toContain('id="lib-tab-saved"');
    expect(samplesHtml).toContain("11 bài mô phỏng phù hợp");

    // 2. Guest Đã lưu tab in SSR
    const guestSavedHtml = renderToString(<LibraryView initialTab="saved" />);
    expect(guestSavedHtml).toContain('id="library-saved-guest"');
    expect(guestSavedHtml).toContain('id="btn-lib-saved-login"');

    // 3. Authenticated empty, ready, and revoked tombstone states + tab switching in real Chromium
    // (Zustand v5 SSR reads closed-over getInitialState(), so live store mutations are verified in Chromium DOM.)
    const bundled = await esbuild.build({
      stdin: {
        contents: `
          import React from "react";
          import { createRoot } from "react-dom/client";
          import { LibraryView } from "./components/LibraryView";
          import { useAuthStore } from "./state/auth";
          import { usePersonalLibraryStore } from "./state/library";

          const STUDENT = {
            id: 5,
            email: "hs@axo.edu.vn",
            displayName: "HS",
            role: "student",
            mustChangePassword: false,
          };

          window.fetch = async (input) => {
            const url = typeof input === "string" ? input : input.toString();
            if (url.includes("/api/library/saved")) {
              return new Response(
                JSON.stringify({ items: usePersonalLibraryStore.getState().items, total: usePersonalLibraryStore.getState().items.length, maxItems: 100 }),
                { status: 200, headers: { "Content-Type": "application/json" } },
              );
            }
            return new Response("{}", { status: 404 });
          };

          useAuthStore.setState({ user: STUDENT, resolved: true, authGate: null });
          usePersonalLibraryStore.setState({ status: "ready", items: [] });

          const rootEl = document.getElementById("root");
          const root = createRoot(rootEl);
          root.render(React.createElement(LibraryView, { initialTab: "saved" }));

          window.__setLibrarySavedReady = () => {
            usePersonalLibraryStore.setState({
              status: "ready",
              hasFetched: true,
              items: [
                {
                  id: 96,
                  sourceKind: "personal_history",
                  sourceRef: "hist-prism",
                  sampleId: null,
                  title: "Lăng trụ tam giác cá nhân",
                  simulationId: "generic.semantic_program",
                  solidFamily: "prism",
                  stepCount: 6,
                  availability: "available",
                  canOpen: true,
                  savedAt: "2026-12-02T00:00:00Z",
                  updatedAt: "2026-12-02T00:00:00Z",
                },
                {
                  id: 97,
                  sourceKind: "shared_link",
                  sourceRef: "ShareCube1234",
                  sampleId: null,
                  title: "Bài ôn tập lập phương",
                  simulationId: "generic.semantic_program",
                  solidFamily: "cube",
                  stepCount: 5,
                  availability: "available",
                  canOpen: true,
                  savedAt: "2026-12-02T00:00:00Z",
                  updatedAt: "2026-12-02T00:00:00Z",
                },
                {
                  id: 98,
                  sourceKind: "personal_history",
                  sourceRef: "hist-1",
                  sampleId: null,
                  title: "Bài ôn tập hình chóp",
                  simulationId: "generic.semantic_program",
                  solidFamily: "pyramid",
                  stepCount: 8,
                  availability: "available",
                  canOpen: true,
                  savedAt: "2026-12-02T00:00:00Z",
                  updatedAt: "2026-12-02T00:00:00Z",
                },
                {
                  id: 99,
                  sourceKind: "shared_link",
                  sourceRef: null,
                  sampleId: null,
                  title: "Mô phỏng không còn khả dụng",
                  simulationId: "",
                  solidFamily: null,
                  stepCount: 0,
                  availability: "revoked",
                  canOpen: false,
                  savedAt: "2026-12-02T00:00:00Z",
                  updatedAt: "2026-12-02T00:00:00Z",
                },
                {
                  id: 100,
                  sourceKind: "personal_history",
                  sourceRef: null,
                  sampleId: null,
                  title: "Mô phỏng không còn khả dụng",
                  simulationId: "",
                  solidFamily: null,
                  stepCount: 0,
                  availability: "source_deleted",
                  canOpen: false,
                  savedAt: "2026-12-02T00:00:00Z",
                  updatedAt: "2026-12-02T00:00:00Z",
                },
              ],
            });
          };
        `,
        resolveDir: path.join(frontendDir, "src"),
        sourcefile: "personal-library-browser-harness.tsx",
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
      const page = await browser.newPage({ viewport: { width: 1280, height: 800 } });
      const pageErrors: string[] = [];
      page.on("pageerror", (err) => pageErrors.push(err.message));

      await page.setContent(
        "<!doctype html><html lang='vi'><body><div id='root'></div></body></html>",
      );
      await page.addStyleTag({ content: `${tokensCss}\n${globalCss}` });
      await page.addScriptTag({ content: bundled.outputFiles[0]!.text });

      // Empty state copy & AC2.3 hidden search toolbar on empty saved list
      await page.waitForSelector("#library-saved-empty", { timeout: 6000 });
      const emptyText = await page.locator("#library-saved-empty").innerText();
      expect(emptyText).toContain("Chưa có mô phỏng đã lưu");
      expect(emptyText).toContain("Lưu những mô phỏng bạn muốn xem lại và ôn tập.");
      expect(await page.locator("#library-search-input").count()).toBe(0);

      // Ready + Revoked + source_deleted cards (DP-1 + AC2.4 SVG sizing + neutral footer statuses)
      await page.evaluate(() => {
        (window as unknown as { __setLibrarySavedReady: () => void }).__setLibrarySavedReady();
      });
      await page.waitForSelector("#library-saved-grid", { timeout: 6000 });
      expect(await page.locator("#library-search-input").count()).toBe(1);
      const gridHtml = await page.locator("#library-saved-grid").innerHTML();
      expect(gridHtml).toContain("Bài ôn tập hình chóp");
      expect(gridHtml).toContain("is-unavailable");
      expect(gridHtml).toContain("Mô phỏng không còn khả dụng");
      expect(gridHtml).toContain('id="btn-lib-unsave-99"');
      expect(gridHtml).toContain('data-family-icon="cube"');
      expect(gridHtml).toContain('data-family-icon="prism"');
      expect(gridHtml).toContain('class="lib-card-bookmark-btn"');
      expect(gridHtml).toContain("Không còn khả dụng");
      expect(gridHtml).not.toContain("Đã thu hồi");
      expect(gridHtml).toContain("data-icon-unlink");
      expect(await page.locator('#library-saved-grid .lib-card-unsave-btn').count()).toBe(0);
      expect(await page.locator('#library-saved-grid [role="button"] button').count()).toBe(0);
      expect(await page.locator('#btn-lib-open-99').count()).toBe(0);
      expect(await page.locator('#btn-lib-open-100').count()).toBe(0);
      expect(await page.locator('#btn-lib-open-98').count()).toBe(1);

      // Scoped SVG sizing: neither saved thumbnail icon nor unavailable IconUnlink stretches to 100% card thumb width
      const thumbSvgWidths = await page.evaluate(() =>
        Array.from(
          document.querySelectorAll(
            "#library-saved-grid .lib-card-saved-thumb svg, #library-saved-grid .lib-card-unavailable-thumb svg",
          ),
        ).map((el) => Math.round(el.getBoundingClientRect().width)),
      );
      expect(thumbSvgWidths.length).toBeGreaterThanOrEqual(3);
      for (const w of thumbSvgWidths) {
        expect(w).toBeGreaterThanOrEqual(24);
        expect(w).toBeLessThanOrEqual(36);
      }

      // Separate search query between Bài mẫu and Đã lưu tabs (AC2.3)
      await page.fill("#library-search-input", "hình chóp");
      expect(await page.locator("#library-saved-grid .lib-card").count()).toBe(1);

      // AC2.1 Keyboard navigation across tabs + roving tabIndex
      await page.focus("#lib-tab-saved");
      await page.keyboard.press("ArrowLeft");
      await page.waitForSelector("#library-cards-grid", { timeout: 6000 });
      expect(await page.evaluate(() => document.activeElement?.id)).toBe("lib-tab-samples");
      expect(await page.getAttribute("#lib-tab-samples", "tabindex")).toBe("0");
      expect(await page.getAttribute("#lib-tab-saved", "tabindex")).toBe("-1");
      expect(await page.locator("#library-search-input").inputValue()).toBe("");
      expect(await page.locator("#library-cards-grid .lib-card").count()).toBe(11);

      await page.keyboard.press("End");
      await page.waitForSelector("#library-saved-grid", { timeout: 6000 });
      expect(await page.evaluate(() => document.activeElement?.id)).toBe("lib-tab-saved");

      await page.keyboard.press("Home");
      await page.waitForSelector("#library-cards-grid", { timeout: 6000 });
      expect(await page.evaluate(() => document.activeElement?.id)).toBe("lib-tab-samples");
      expect(pageErrors).toEqual([]);
    } finally {
      await browser.close();
    }
  }, 60000);

  it("verifies AC2.2 frameless CSS & AC2.4 cube family mapping + AC4 idempotent auth save & DP-2 4-state copy + AC6 tab guard", async () => {
    // AC2.2 frameless states: no dashed borders on .lib-empty-state or .lib-saved-state-box
    const libEmptyBlock = globalCss.slice(
      globalCss.indexOf(".lib-empty-state {"),
      globalCss.indexOf("}", globalCss.indexOf(".lib-empty-state {")) + 1,
    );
    const libSavedBoxBlock = globalCss.slice(
      globalCss.indexOf(".lib-saved-state-box {"),
      globalCss.indexOf("}", globalCss.indexOf(".lib-saved-state-box {")) + 1,
    );
    expect(libEmptyBlock).not.toContain("dashed");
    expect(libSavedBoxBlock).not.toContain("dashed");

    // AE6 distinct 7-family mapping: cube -> cube, prism -> prism (NEVER pyramid!)
    expect(normalizeGeometryFamily("cube")).toBe("cube");
    expect(normalizeGeometryFamily("Hình lập phương")).toBe("cube");
    expect(normalizeGeometryFamily("prism")).toBe("prism");
    expect(normalizeGeometryFamily("Hình lăng trụ")).toBe("prism");
    expect(normalizeGeometryFamily("Hình hộp")).toBe("prism");
    expect(normalizeGeometryFamily("Hình chóp")).toBe("pyramid");

    // AE1/AG6 DP-2 non-cascading history delete: exact "Xóa khỏi lịch sử?" copy + zero "Đã xóa bài toán" toast
    const leftSidebarSrc = readFileSync(path.join(frontendDir, "src/components/LeftSidebar.tsx"), "utf8");
    const wsSrc = readFileSync(path.join(frontendDir, "src/components/SimulationWorkspace.tsx"), "utf8");
    expect(leftSidebarSrc).toContain("Xóa khỏi lịch sử?");
    expect(wsSrc).toContain("Xóa khỏi lịch sử?");
    expect(leftSidebarSrc).toContain("sẽ được xóa khỏi lịch sử của bạn. Mô phỏng đã lưu và liên kết chia sẻ không bị ảnh hưởng.");
    expect(wsSrc).toContain("sẽ được xóa khỏi lịch sử của bạn. Mô phỏng đã lưu và liên kết chia sẻ không bị ảnh hưởng.");
    expect(leftSidebarSrc).not.toContain("Đã xóa bài toán");
    expect(wsSrc).not.toContain("Đã xóa bài toán");
    expect(leftSidebarSrc).not.toContain("inspectPersonalDeleteImpact");
    expect(wsSrc).not.toContain("inspectPersonalDeleteImpact");
    expect(leftSidebarSrc).not.toContain("const canDeleteItem = !isPublicSampleItem");
    expect(wsSrc).toContain("const canDeleteProblem = !readOnlyShared && Boolean(canonicalProblemId);");

    const delHistItem = historyStore.record(
      {
        status: "ok",
        simulation_id: "generic.semantic_program",
        domain: "geometry",
        title: "Bài chóp sẽ xóa khỏi lịch sử",
        config: { title: "Bài chóp sẽ xóa khỏi lịch sử" },
      } as never,
      "Cho hình chóp S.ABCD có đáy hình vuông.",
      "hist-ae1-keep-lib",
    );
    useAuthStore.setState({
      user: {
        id: 7,
        email: "hs7@axo.edu.vn",
        displayName: "HS7",
        role: "student",
        mustChangePassword: false,
      },
      resolved: true,
    });
    usePersonalLibraryStore.setState({
      items: [
        {
          id: 701,
          sourceKind: "personal_history",
          sourceRef: "hist-ae1-keep-lib",
          sampleId: null,
          title: "Bài chóp sẽ xóa khỏi lịch sử",
          simulationId: "generic.semantic_program",
          solidFamily: "pyramid",
          stepCount: 4,
          availability: "available",
          canOpen: true,
          savedAt: "2026-12-02T00:00:00Z",
          updatedAt: "2026-12-02T00:00:00Z",
        },
      ],
      hasFetched: true,
      status: "ready",
    });
    useAppStore.setState({
      view: "workspace",
      libraryTabOpen: false,
      activeTabId: "tab-hist-ae1-keep-lib",
      activeHistoryId: "hist-ae1-keep-lib",
      active: {
        moduleId: "generic.semantic_program",
        envelope: delHistItem.envelope,
        config: delHistItem.envelope.config as never,
        state: {} as never,
        problemStatement: "Cho hình chóp S.ABCD có đáy hình vuông.",
      },
      workspaceTabs: [
        {
          id: "tab-hist-ae1-keep-lib",
          problemId: "hist-ae1-keep-lib",
          sessionId: "hist-ae1-keep-lib",
          kind: "simulation",
          title: "Bài chóp sẽ xóa khỏi lịch sử",
          active: {
            moduleId: "generic.semantic_program",
            envelope: delHistItem.envelope,
            config: delHistItem.envelope.config as never,
            state: {} as never,
            problemStatement: "Cho hình chóp S.ABCD có đáy hình vuông.",
          },
          sampleId: null,
          historyId: "hist-ae1-keep-lib",
        },
      ],
    });
    vi.spyOn(globalThis, "fetch").mockResolvedValue(new Response(JSON.stringify({ ok: true }), { status: 200 }));
    const delOut = await useAppStore.getState().deleteProblem("hist-ae1-keep-lib");
    expect(delOut.ok).toBe(true);
    expect(historyStore.list().some((x) => x.id === "hist-ae1-keep-lib")).toBe(false);
    expect(usePersonalLibraryStore.getState().items.some((x) => x.sourceRef === "hist-ae1-keep-lib")).toBe(true);
    expect(useAppStore.getState().view).toBe("workspace");
    expect(useAppStore.getState().active).toBeNull();
    expect(useAppStore.getState().workspaceTabs).toHaveLength(0);
    vi.restoreAllMocks();

    // AC4 saveSimulationIdempotent never calls DELETE even when item is already saved
    useAuthStore.setState({
      user: {
        id: 7,
        email: "hs7@axo.edu.vn",
        displayName: "HS7",
        role: "student",
        mustChangePassword: false,
      },
      resolved: true,
    });
    const histItem = historyStore.record(
      {
        status: "ok",
        simulation_id: "generic.semantic_program",
        domain: "geometry",
        title: "Bài chóp thử",
        config: { title: "Bài chóp thử" },
      } as never,
      "Cho hình chóp S.ABCD có đáy là hình vuông cạnh 2.",
      "hist-auth-save",
    );
    const fetchCalls: Array<{ url: string; method: string }> = [];
    vi.spyOn(globalThis, "fetch").mockImplementation(async (input, init) => {
      const url = typeof input === "string" ? input : input.toString();
      const method = (init?.method ?? "GET").toUpperCase();
      fetchCalls.push({ url, method });
      if (url.includes("/api/history")) {
        return new Response(JSON.stringify({ item: { id: "hist-auth-save" } }), { status: 200 });
      }
      if (url.includes("/api/library/saved") && method === "POST") {
        return new Response(
          JSON.stringify({
            item: {
              id: 501,
              sourceKind: "personal_history",
              sourceRef: "hist-auth-save",
              sampleId: null,
              title: "Bài chóp thử",
              simulationId: "generic.semantic_program",
              solidFamily: "pyramid",
              stepCount: 4,
              availability: "available",
              canOpen: true,
              savedAt: "2026-12-02T00:00:00Z",
              updatedAt: "2026-12-02T00:00:00Z",
            },
            alreadySaved: true,
          }),
          { status: 200 },
        );
      }
      return new Response("{}", { status: 404 });
    });

    const idemRes = await usePersonalLibraryStore.getState().saveSimulationIdempotent({
      sourceKind: "personal_history",
      sourceRef: "hist-auth-save",
      title: "Bài chóp thử",
      localHistorySnapshot: histItem,
    });
    expect(idemRes.ok).toBe(true);
    expect(idemRes.status).toBe("saved");
    expect(idemRes.toastTitle).toBe("Mô phỏng đã có trong thư viện");
    expect(fetchCalls.some((c) => c.method === "DELETE")).toBe(false);

    // AC6 activateWorkspaceTab guard: never copy previous active simulation onto broken tab with active=null
    const fakeActive = { title: "Wrong Old Problem" } as never;
    useAppStore.setState({
      view: "workspace",
      active: fakeActive,
      activeTabId: "tab-old",
      workspaceTabs: [
        {
          id: "tab-old",
          problemId: null,
          sessionId: null,
          kind: "simulation",
          title: "Old",
          active: fakeActive,
          sampleId: null,
          historyId: "hist-old",
        },
        {
          id: "tab-broken",
          problemId: null,
          sessionId: null,
          kind: "simulation",
          title: "Broken",
          active: null,
          sampleId: null,
          historyId: "hist-broken",
        },
      ],
    });
    useAppStore.getState().activateWorkspaceTab("tab-broken");
    expect(useAppStore.getState().activeTabId).toBe("tab-old");
    expect(useAppStore.getState().active).toBe(fakeActive);
  });

  it("AG5.1 & AG5.3: optimistic Bookmark unsave with silent success, double-click guard, failure rollback & distinct prism SVG", async () => {
    const libraryViewSrc = readFileSync(path.join(frontendDir, "src/components/LibraryView.tsx"), "utf8");
    expect(libraryViewSrc).not.toContain("Đã bỏ lưu khỏi thư viện");

    // Distinct 7-family SVG glyphs: triangular prism silhouette differs structurally from cube
    const cubeSvg = renderToString(<GeometryFamilyIcon family="cube" size={34} />);
    const prismSvg = renderToString(<GeometryFamilyIcon family="prism" size={34} />);
    expect(cubeSvg).toContain('data-family-icon="cube"');
    expect(prismSvg).toContain('data-family-icon="prism"');
    expect(prismSvg).not.toBe(cubeSvg);
    expect(prismSvg).toContain("4.8,5.4 19.2,5.4 12,9.8");
    expect(prismSvg).not.toContain("12,3.4");
    for (const fam of ["pyramid", "cube", "prism", "sphere", "cylinder", "cone", "neutral"] as const) {
      const rendered = renderToString(<GeometryFamilyIcon family={fam} size={24} />);
      expect(rendered).toContain(`data-family-icon="${fam}"`);
    }

    // Optimistic unsave removal, silent success (no toastTitle), double-click guard, and revoked/source_deleted cleanup
    const makeItem = (id: number, overrides: Partial<ReturnType<typeof usePersonalLibraryStore.getState>["items"][number]> = {}) => ({
      id,
      sourceKind: "public_sample" as const,
      sourceRef: `sample-${id}`,
      sampleId: null,
      title: `Bài ${id}`,
      simulationId: "generic.semantic_program",
      solidFamily: "pyramid",
      stepCount: 6,
      availability: "available" as const,
      canOpen: true,
      savedAt: "2026-12-02T00:00:00Z",
      updatedAt: "2026-12-02T00:00:00Z",
      ...overrides,
    });

    usePersonalLibraryStore.setState({
      items: [
        makeItem(11),
        makeItem(12, { availability: "revoked", sourceRef: null, canOpen: false }),
        makeItem(13, { availability: "source_deleted", sourceRef: null, canOpen: false }),
      ],
      hasFetched: true,
      status: "ready",
    });

    let resolveDelete!: (r: Response) => void;
    const deleteGate = new Promise<Response>((resolve) => {
      resolveDelete = resolve;
    });
    vi.spyOn(globalThis, "fetch").mockImplementationOnce(() => deleteGate);

    const pUnsave12 = usePersonalLibraryStore.getState().unsaveById(12);
    // Card 12 is removed immediately before network settles
    expect(usePersonalLibraryStore.getState().items.map((x) => x.id)).toEqual([11, 13]);
    // Duplicate click while in flight is ignored
    const dupRes = await usePersonalLibraryStore.getState().unsaveById(12);
    expect(dupRes.status).toBe("busy");

    resolveDelete(new Response(JSON.stringify({ ok: true }), { status: 200 }));
    const res12 = await pUnsave12;
    expect(res12.ok).toBe(true);
    expect(res12.status).toBe("unsaved");
    expect(res12.toastTitle).toBeUndefined();

    // Rollback at exact original index (index 1 for 13 after 12 removed) on HTTP 500
    vi.spyOn(globalThis, "fetch").mockResolvedValueOnce(
      new Response(JSON.stringify({ detail: "Lỗi cơ sở dữ liệu" }), { status: 500 }),
    );
    const failHttp = await usePersonalLibraryStore.getState().unsaveById(13);
    expect(failHttp.ok).toBe(false);
    expect(failHttp.toastTone).toBe("error");
    expect(failHttp.toastTitle).toBe("Không thể bỏ lưu mô phỏng");
    expect(usePersonalLibraryStore.getState().items.map((x) => x.id)).toEqual([11, 13]);

    // Rollback at exact original index (index 0 for 11) on network failure
    vi.spyOn(globalThis, "fetch").mockRejectedValueOnce(new Error("Network down"));
    const failNet = await usePersonalLibraryStore.getState().unsaveById(11);
    expect(failNet.ok).toBe(false);
    expect(failNet.toastTone).toBe("error");
    expect(usePersonalLibraryStore.getState().items.map((x) => x.id)).toEqual([11, 13]);

    // HTTP 404 on unsaveById & toggleSaveSimulation is treated as idempotent unsave (no rollback/error toast)
    vi.spyOn(globalThis, "fetch").mockResolvedValue(
      new Response(JSON.stringify({ detail: "Not found" }), { status: 404 }),
    );
    const notFoundUnsave = await usePersonalLibraryStore.getState().unsaveById(11);
    expect(notFoundUnsave.ok).toBe(true);
    expect(notFoundUnsave.status).toBe("unsaved");
    expect(usePersonalLibraryStore.getState().items.map((x) => x.id)).toEqual([13]);

    useAuthStore.setState({
      user: {
        id: 77,
        email: "student@example.test",
        displayName: "HS",
        role: "student",
        mustChangePassword: false,
        status: "active",
      },
      resolved: true,
    });
    usePersonalLibraryStore.setState({
      items: [makeItem(14, { sourceKind: "shared_link", sourceRef: "Sh2", availability: "available" })],
      hasFetched: true,
      status: "ready",
    });
    vi.spyOn(globalThis, "fetch").mockResolvedValue(
      new Response(JSON.stringify({ detail: "Not found" }), { status: 404 }),
    );
    const notFoundToggle = await usePersonalLibraryStore.getState().toggleSaveSimulation({
      sourceKind: "shared_link",
      sourceRef: "Sh2",
    });
    expect(notFoundToggle.ok).toBe(true);
    expect(notFoundToggle.status).toBe("unsaved");
    expect(usePersonalLibraryStore.getState().items).toEqual([]);
  });

  it("DP-2: reopening saved personal_history with skipHistoryRecord does not resurrect deleted Sidebar or server history", () => {
    registerAllSimulations();
    useAppStore.getState().reset();
    historyStore.clear();
    const fetchSpy = vi.spyOn(globalThis, "fetch").mockResolvedValue(new Response("{}", { status: 200 }));
    useAuthStore.setState({
      user: {
        id: 77,
        email: "student@example.test",
        displayName: "HS",
        role: "student",
        mustChangePassword: false,
        status: "active",
      },
      resolved: true,
    });
    fetchSpy.mockClear();
    const baseEnv = publicCatalog()[0]!.envelope;
    useAppStore.getState().loadEnvelope(
      baseEnv,
      undefined,
      "Cho hình chóp S.ABCD đều",
      "deleted-hist-key-1",
      { skipHistoryRecord: true },
    );
    expect(useAppStore.getState().active).not.toBeNull();
    expect(useAppStore.getState().activeHistoryId).toBe("deleted-hist-key-1");
    expect(historyStore.list().some((h) => h.id === "deleted-hist-key-1")).toBe(false);
    expect(fetchSpy).not.toHaveBeenCalled();
  });

  it("renders strictly 2 Library tabs (Bài mẫu & Đã lưu), coerces legacy ?tab=shared cleanly to Bài mẫu, and uses static .svg illustrations", async () => {
    const { renderToString } = await import("react-dom/server");
    const { LibraryView } = await import("../../components/LibraryView");

    for (const tab of ["samples", "saved"] as const) {
      useAppStore.getState().setLibraryUiState({ activeTab: tab });
      const html = renderToString(<LibraryView />);
      expect(html).toContain('id="lib-tab-samples"');
      expect(html).toContain('id="lib-tab-saved"');
      expect(html).not.toContain('id="lib-tab-shared"');
      expect(html).not.toContain('id="library-shared-panel"');
      const activeClassMatches = html.match(/class="lib-tab-btn is-active"/g) ?? [];
      const selectedMatches = html.match(/role="tab"[^>]*aria-selected="true"/g) ?? [];
      expect(activeClassMatches).toHaveLength(1);
      expect(selectedMatches).toHaveLength(1);
    }

    useAppStore.getState().setLibraryUiState({ activeTab: "saved" });
    useAppStore.getState().syncLocationRoute("/library", "", "?tab=shared");
    expect(useAppStore.getState().libraryUiState.activeTab).toBe("samples");

    const samplesHtml = renderToString(<LibraryView initialTab="samples" />);
    expect(samplesHtml).toContain('id="library-samples-panel"');
    expect(samplesHtml).not.toContain('id="lib-tab-shared"');
    expect(samplesHtml).toContain('src="/assets/library/samples/pyramid-three-point-section.svg"');
  });

  it("drops stale fetchSavedLibrary responses after resetLibraryState / logout (generation guard)", async () => {
    const makeItem = (
      id: number,
      overrides: Partial<ReturnType<typeof usePersonalLibraryStore.getState>["items"][number]> = {},
    ) => ({
      id,
      sourceKind: "public_sample" as const,
      sourceRef: `sample-${id}`,
      sampleId: null,
      title: `Bài ${id}`,
      simulationId: "generic.semantic_program",
      solidFamily: "pyramid",
      stepCount: 6,
      availability: "available" as const,
      canOpen: true,
      savedAt: "2026-12-02T00:00:00Z",
      updatedAt: "2026-12-02T00:00:00Z",
      ...overrides,
    });
    useAuthStore.setState({
      user: {
        id: 88,
        email: "race@example.test",
        displayName: "Race User",
        role: "student",
        mustChangePassword: false,
      },
      resolved: true,
    });

    let resolveFetch!: (res: Response) => void;
    const inflight = new Promise<Response>((resolve) => {
      resolveFetch = resolve;
    });
    vi.spyOn(globalThis, "fetch").mockReturnValueOnce(inflight);

    const fetchPromise = usePersonalLibraryStore.getState().fetchSavedLibrary();
    useAuthStore.setState({ user: null, resolved: true });
    usePersonalLibraryStore.getState().resetLibraryState();

    resolveFetch(
      new Response(
        JSON.stringify({
          items: [makeItem(999, { title: "Stale Secret Item" })],
          maxItems: 100,
        }),
        { status: 200 },
      ),
    );
    await fetchPromise;

    expect(usePersonalLibraryStore.getState().items).toEqual([]);
    expect(usePersonalLibraryStore.getState().status).toBe("idle");
  });

  it("DP-2 re-save from hidden open active tab stages hidden=true history backing row without History resurrection", async () => {
    const makeItem = (
      id: number,
      overrides: Partial<ReturnType<typeof usePersonalLibraryStore.getState>["items"][number]> = {},
    ) => ({
      id,
      sourceKind: "public_sample" as const,
      sourceRef: `sample-${id}`,
      sampleId: null,
      title: `Bài ${id}`,
      simulationId: "generic.semantic_program",
      solidFamily: "pyramid",
      stepCount: 6,
      availability: "available" as const,
      canOpen: true,
      savedAt: "2026-12-02T00:00:00Z",
      updatedAt: "2026-12-02T00:00:00Z",
      ...overrides,
    });
    registerAllSimulations();
    useAppStore.getState().reset();
    historyStore.clear();
    useAuthStore.setState({
      user: {
        id: 77,
        email: "student@example.test",
        displayName: "HS",
        role: "student",
        mustChangePassword: false,
      },
      resolved: true,
    });
    const baseEnv = publicCatalog()[0]!.envelope;
    useAppStore.getState().loadEnvelope(
      baseEnv,
      undefined,
      "Cho hình chóp S.ABCD đều",
      "dp2-hid-resave-1",
      { skipHistoryRecord: true, savedItemId: 501 },
    );

    const calls: Array<{ url: string; body: Record<string, unknown> }> = [];
    vi.spyOn(globalThis, "fetch").mockImplementation(async (input, init) => {
      const url = String(input);
      const body = init?.body ? (JSON.parse(String(init.body)) as Record<string, unknown>) : {};
      calls.push({ url, body });
      if (url.includes("/api/history")) {
        return new Response(JSON.stringify({ ok: true }), { status: 200 });
      }
      if (url.includes("/api/library/saved")) {
        return new Response(
          JSON.stringify({
            item: makeItem(502, {
              sourceKind: "personal_history",
              sourceRef: "dp2-hid-resave-1",
              title: "S.ABCD",
            }),
            alreadySaved: false,
          }),
          { status: 201 },
        );
      }
      return new Response("{}", { status: 200 });
    });

    const outcome = await usePersonalLibraryStore.getState().toggleSaveSimulation({
      sourceKind: "personal_history",
      sourceRef: "dp2-hid-resave-1",
      title: "S.ABCD",
    });

    expect(outcome.ok).toBe(true);
    expect(outcome.status).toBe("saved");
    expect(calls[0]?.url).toContain("/api/history");
    expect(calls[0]?.body.hidden).toBe(true);
    expect(calls[1]?.url).toContain("/api/library/saved");
    expect(historyStore.list().some((h) => h.id === "dp2-hid-resave-1")).toBe(false);
  });

  it("queues pendingSavedTabRehydrate when hydrating a persisted DP-2 hidden saved tab without local History", () => {
    registerAllSimulations();
    useAppStore.getState().reset();
    historyStore.clear();

    const storeMap = new Map<string, string>();
    const memStorage: Storage = {
      get length() {
        return storeMap.size;
      },
      clear: () => storeMap.clear(),
      getItem: (k) => storeMap.get(k) ?? null,
      key: (idx) => Array.from(storeMap.keys())[idx] ?? null,
      removeItem: (k) => {
        storeMap.delete(k);
      },
      setItem: (k, v) => {
        storeMap.set(k, v);
      },
    };
    memStorage.setItem(
      "algosim.workspace_tabs_session.v1",
      JSON.stringify({
        version: 1,
        libraryTabOpen: false,
        libraryUiState: { search: "", category: "all", scrollTop: 0, activeTab: "samples" },
        activeTabId: "tab-hist-dp2-reload-1",
        activeWorkspaceTabId: "tab-hist-dp2-reload-1",
        view: "workspace",
        tabs: [
          {
            id: "tab-hist-dp2-reload-1",
            kind: "simulation",
            sampleId: null,
            historyId: "dp2-reload-1",
            savedItemId: 808,
            initialStepIndex: 2,
            title: "Hình ẩn đã lưu",
          },
        ],
      }),
    );
    vi.stubGlobal("window", {
      sessionStorage: memStorage,
      location: { pathname: "/simulation/dp2-reload-1", hash: "", search: "" },
    });

    try {
      useAppStore.getState().hydrateWorkspaceSession({ force: true });
      useAppStore.getState().syncLocationRoute("/simulation/dp2-reload-1", "", "");
      expect(useAppStore.getState().view).toBe("workspace");
      expect(useAppStore.getState().routeFailure).toBeNull();
      expect(useAppStore.getState().pendingSavedTabRehydrate).toEqual({
        savedItemId: 808,
        historyId: "dp2-reload-1",
      });
    } finally {
      vi.unstubAllGlobals();
    }
  });
});
