import { renderToString } from "react-dom/server";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { WorkspaceTabBar } from "../../components/WorkspaceTabBar";
import { publicCatalog } from "../../data/offline-catalog";
import { registerAllSimulations } from "../../simulations";
import { useAuthStore } from "../auth";
import { __resetHistoryForTest, historyStore } from "../history";
import {
  canWorkspaceGoBack,
  canWorkspaceGoForward,
  resolveEffectiveWorkspaceTabs,
  useAppStore,
  WORKSPACE_SESSION_STORAGE_KEY,
} from "../store";
import {
  buildProjectedWorkspaceTabs,
  DRAFT_TAB_ID,
  LIBRARY_RESOURCE_KEY,
  LIBRARY_TAB_ID,
  resolveAdjacentProjectedTabs,
} from "../workspace-tab-identity";

registerAllSimulations();

function cloneEnvelope<T>(env: T): T {
  return JSON.parse(JSON.stringify(env)) as T;
}

function syncStoreForSSR() {
  Object.assign(useAppStore.getInitialState(), useAppStore.getState());
  Object.assign(useAuthStore.getInitialState(), useAuthStore.getState());
}

function createMemoryStorage(): Storage {
  const map = new Map<string, string>();
  return {
    get length() {
      return map.size;
    },
    clear() {
      map.clear();
    },
    getItem(key: string) {
      return map.get(key) ?? null;
    },
    key(index: number) {
      return [...map.keys()][index] ?? null;
    },
    removeItem(key: string) {
      map.delete(key);
    },
    setItem(key: string, value: string) {
      map.set(key, String(value));
    },
  };
}

describe("P2 · Workspace TabBar Back/Forward Navigation Contract", () => {
  const catalog = publicCatalog();
  const sampleA = catalog[0]!;
  const sampleB = catalog[1] ?? catalog[0]!;
  const sampleC = catalog[2] ?? catalog[1] ?? catalog[0]!;

  let memSessionStorage: Storage;

  beforeEach(() => {
    vi.restoreAllMocks();
    memSessionStorage = createMemoryStorage();
    vi.stubGlobal("window", {
      sessionStorage: memSessionStorage,
      history: {
        state: null,
        pushState: vi.fn(),
        replaceState: vi.fn(),
      },
      location: { pathname: "/app", hash: "", search: "" },
    });
    __resetHistoryForTest();
    useAuthStore.setState({ user: null, resolved: true });
    useAppStore.getState().reset();
    useAppStore.getState().setGuestEnteredApp(true);
  });

  afterEach(() => {
    vi.unstubAllGlobals();
    useAppStore.getState().reset();
  });

  it("disables Back at root on /library & /app (no silent dead click) and traverses Library -> A -> B -> C with Forward truncation", async () => {
    // Direct start on Library: at root index 0, Back must be disabled (not hardcoded true)
    useAppStore.getState().syncLocationRoute("/library");
    syncStoreForSSR();
    expect(canWorkspaceGoBack(useAppStore.getState())).toBe(false);
    expect(canWorkspaceGoForward(useAppStore.getState())).toBe(false);
    const libAtRootHtml = renderToString(<WorkspaceTabBar />);
    expect(libAtRootHtml).toMatch(/<button[^>]*id="btn-ws-back"[^>]*disabled/);
    expect(libAtRootHtml).toMatch(/<button[^>]*id="btn-ws-forward"[^>]*disabled/);

    // Reset and follow real user flow: home -> library -> A -> B -> C
    useAppStore.getState().reset();
    useAppStore.getState().setGuestEnteredApp(true);
    useAppStore.getState().openLibrary();
    expect(canWorkspaceGoBack(useAppStore.getState())).toBe(true);
    useAppStore.getState().loadEnvelope(cloneEnvelope(sampleA.envelope), sampleA.id);
    useAppStore.getState().loadEnvelope(cloneEnvelope(sampleB.envelope), sampleB.id);
    useAppStore.getState().loadEnvelope(cloneEnvelope(sampleC.envelope), sampleC.id);

    const tabA = `tab-sample-${sampleA.id}`;
    const tabB = `tab-sample-${sampleB.id}`;
    const tabC = `tab-sample-${sampleC.id}`;

    expect(useAppStore.getState().activeTabId).toBe(tabC);

    // Selecting active tab C again must NOT create a duplicate history entry
    const lenBeforeReclick = useAppStore.getState().workspaceNavStack.length;
    useAppStore.getState().activateWorkspaceTab(tabC);
    expect(useAppStore.getState().workspaceNavStack).toHaveLength(lenBeforeReclick);

    // Back C -> B -> A -> library -> home
    useAppStore.getState().workspaceGoBack();
    expect(useAppStore.getState().activeTabId).toBe(tabB);
    expect(canWorkspaceGoForward(useAppStore.getState())).toBe(true);

    useAppStore.getState().workspaceGoBack();
    expect(useAppStore.getState().activeTabId).toBe(tabA);

    useAppStore.getState().workspaceGoBack();
    expect(useAppStore.getState().view).toBe("library");

    useAppStore.getState().workspaceGoBack();
    expect(useAppStore.getState().view).toBe("home");
    expect(canWorkspaceGoBack(useAppStore.getState())).toBe(false);
    expect(canWorkspaceGoForward(useAppStore.getState())).toBe(true);

    // Forward home -> library -> A -> B
    useAppStore.getState().workspaceGoForward();
    expect(useAppStore.getState().view).toBe("library");
    useAppStore.getState().workspaceGoForward();
    expect(useAppStore.getState().view).toBe("workspace");
    expect(useAppStore.getState().activeTabId).toBe(tabA);
    useAppStore.getState().workspaceGoForward();
    expect(useAppStore.getState().activeTabId).toBe(tabB);

    // Navigating directly from B -> A truncates trailing forward history (C)
    useAppStore.getState().activateWorkspaceTab(tabA);
    expect(useAppStore.getState().activeTabId).toBe(tabA);
    expect(canWorkspaceGoForward(useAppStore.getState())).toBe(false);
  });

  it("never navigates to closed tabs (including closing Library tab cleanly) and preserves draft & simulation state", () => {
    const draftText = "Cho hình chóp S.ABCD có đáy hình vuông cạnh a.";
    useAppStore.getState().openLibrary();
    useAppStore.getState().loadEnvelope(cloneEnvelope(sampleA.envelope), sampleA.id);
    const tabA = `tab-sample-${sampleA.id}`;
    (useAppStore.getState().active!.state as Record<string, unknown>).__marker = "keep-tab-A-state";

    useAppStore.getState().openDraftWorkspaceTab();
    useAppStore.getState().setProblemText(draftText);

    useAppStore.getState().loadEnvelope(cloneEnvelope(sampleB.envelope), sampleB.id);
    const tabB = `tab-sample-${sampleB.id}`;

    // Re-open draft in background with unsent text, visit A then B
    useAppStore.getState().openDraftWorkspaceTab();
    useAppStore.getState().setProblemText(draftText);
    useAppStore.getState().activateWorkspaceTab(tabA);
    useAppStore.getState().activateWorkspaceTab(tabB);

    // Close inactive draft tab and inactive Library tab while on B
    useAppStore.getState().closeWorkspaceTab(DRAFT_TAB_ID);
    useAppStore.getState().closeWorkspaceTab(LIBRARY_TAB_ID);

    expect(historyStore.readDraftText()).toBe(draftText);
    expect(useAppStore.getState().activeTabId).toBe(tabB);

    // Back from B goes directly to A (skips closed draft & library), never dead clicks
    useAppStore.getState().workspaceGoBack();
    expect(useAppStore.getState().activeTabId).toBe(tabA);
    expect((useAppStore.getState().active!.state as Record<string, unknown>).__marker).toBe(
      "keep-tab-A-state",
    );

    // Close B while viewing A -> Forward must now be disabled (B no longer exists)
    useAppStore.getState().closeWorkspaceTab(tabB);
    expect(canWorkspaceGoForward(useAppStore.getState())).toBe(false);

    // Next Back goes cleanly to home, and Forward goes back to A without losing draft
    useAppStore.getState().workspaceGoBack();
    expect(useAppStore.getState().view).toBe("home");
    expect(canWorkspaceGoForward(useAppStore.getState())).toBe(true);
    useAppStore.getState().workspaceGoForward();
    expect(useAppStore.getState().view).toBe("workspace");
    expect(useAppStore.getState().activeTabId).toBe(tabA);
  });

  it("preserves Back/Forward visitation history across sessionStorage reload hydration and direct /simulation/<slug> Back->Forward", () => {
    useAppStore.getState().openLibrary();
    useAppStore.getState().loadEnvelope(cloneEnvelope(sampleA.envelope), sampleA.id);
    useAppStore.getState().loadEnvelope(cloneEnvelope(sampleB.envelope), sampleB.id);
    const rawSnapshot = memSessionStorage.getItem(WORKSPACE_SESSION_STORAGE_KEY);
    expect(rawSnapshot).toBeTruthy();

    // Simulate reload: reset runtime store cleanly while keeping sessionStorage + historyStorage
    const savedHistory = historyStore.list();
    useAppStore.getState().reset();
    memSessionStorage.setItem(WORKSPACE_SESSION_STORAGE_KEY, rawSnapshot!);
    historyStore.replaceAll?.(savedHistory);

    useAppStore.getState().hydrateWorkspaceSession({ force: true });
    expect(useAppStore.getState().view).toBe("workspace");
    expect(useAppStore.getState().activeTabId).toBe(`tab-sample-${sampleB.id}`);

    // After F5 reload, Back steps B -> A -> library and Forward steps back!
    useAppStore.getState().workspaceGoBack();
    expect(useAppStore.getState().activeTabId).toBe(`tab-sample-${sampleA.id}`);
    useAppStore.getState().workspaceGoBack();
    expect(useAppStore.getState().view).toBe("library");
    useAppStore.getState().workspaceGoForward();
    expect(useAppStore.getState().activeTabId).toBe(`tab-sample-${sampleA.id}`);

    // Direct entry URL /simulation/<slug> Back goes to home AND Forward restores workspace tab
    useAppStore.getState().reset();
    useAppStore.getState().syncLocationRoute(`/simulation/${sampleA.id}`);
    expect(useAppStore.getState().view).toBe("workspace");
    expect(canWorkspaceGoBack(useAppStore.getState())).toBe(true);
    useAppStore.getState().workspaceGoBack();
    expect(useAppStore.getState().view).toBe("home");
    expect(canWorkspaceGoForward(useAppStore.getState())).toBe(true);
    useAppStore.getState().workspaceGoForward();
    expect(useAppStore.getState().view).toBe("workspace");
    expect(useAppStore.getState().activeTabId).toBe(`tab-sample-${sampleA.id}`);
  });

  it("Stage F1 Requirement Change: TabBar #btn-ws-back / #btn-ws-forward switch adjacent tabs in left-to-right visual display order without wrap-around", () => {
    useAppStore.getState().openLibrary();
    useAppStore.getState().loadEnvelope(cloneEnvelope(sampleA.envelope), sampleA.id);
    useAppStore.getState().loadEnvelope(cloneEnvelope(sampleB.envelope), sampleB.id);
    const tabA = `tab-sample-${sampleA.id}`;
    const tabB = `tab-sample-${sampleB.id}`;

    const readAdj = () => {
      const state = useAppStore.getState();
      const { tabs, activeTabId: resolvedId } = resolveEffectiveWorkspaceTabs(state);
      const projected = buildProjectedWorkspaceTabs(tabs, state.libraryTabOpen);
      const activeKey =
        state.view === "library"
          ? projected.find((t) => t.kind === "library")?.resourceKey ?? LIBRARY_RESOURCE_KEY
          : projected.find((t) => t.kind !== "library" && t.id === resolvedId)?.resourceKey ?? null;
      return {
        projected,
        ...resolveAdjacentProjectedTabs(projected, activeKey),
      };
    };

    // Initial order: [Library, SampleA, SampleB] with SampleB active (rightmost)
    let adj = readAdj();
    expect(adj.projected.map((t) => t.id)).toEqual([LIBRARY_TAB_ID, tabA, tabB]);
    expect(adj.activeIndex).toBe(2);
    expect(adj.prevTab?.id).toBe(tabA);
    expect(adj.nextTab).toBeNull();

    syncStoreForSSR();
    let barHtml = renderToString(<WorkspaceTabBar />);
    expect(barHtml).not.toMatch(/<button[^>]*id="btn-ws-back"[^>]*disabled/);
    expect(barHtml).toMatch(/<button[^>]*id="btn-ws-forward"[^>]*disabled/);

    // Switch left -> SampleA (middle: both ‹ and › enabled)
    useAppStore.getState().activateWorkspaceTab(adj.prevTab!.id);
    adj = readAdj();
    expect(adj.activeIndex).toBe(1);
    expect(adj.prevTab?.id).toBe(LIBRARY_TAB_ID);
    expect(adj.nextTab?.id).toBe(tabB);

    syncStoreForSSR();
    barHtml = renderToString(<WorkspaceTabBar />);
    expect(barHtml).not.toMatch(/<button[^>]*id="btn-ws-back"[^>]*disabled/);
    expect(barHtml).not.toMatch(/<button[^>]*id="btn-ws-forward"[^>]*disabled/);

    // Switch left -> Library (leftmost: ‹ disabled, › enabled)
    useAppStore.getState().openLibrary();
    adj = readAdj();
    expect(adj.activeIndex).toBe(0);
    expect(adj.prevTab).toBeNull();
    expect(adj.nextTab?.id).toBe(tabA);

    syncStoreForSSR();
    barHtml = renderToString(<WorkspaceTabBar />);
    expect(barHtml).toMatch(/<button[^>]*id="btn-ws-back"[^>]*disabled/);
    expect(barHtml).not.toMatch(/<button[^>]*id="btn-ws-forward"[^>]*disabled/);

    // Close middle tab SampleA while viewing Library -> adjacency updates cleanly Library <-> SampleB
    useAppStore.getState().closeWorkspaceTab(tabA);
    adj = readAdj();
    expect(adj.projected.map((t) => t.id)).toEqual([LIBRARY_TAB_ID, tabB]);
    expect(adj.prevTab).toBeNull();
    expect(adj.nextTab?.id).toBe(tabB);

    // Step right to SampleB -> no wrap-around at right end
    useAppStore.getState().activateWorkspaceTab(tabB);
    adj = readAdj();
    expect(adj.prevTab?.id).toBe(LIBRARY_TAB_ID);
    expect(adj.nextTab).toBeNull();
  });
});
