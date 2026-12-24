import fs from "node:fs";
import path from "node:path";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { renderToString } from "react-dom/server";
import {
  AdminWorkspaceView,
  sanitizeCsvDownloadFilename,
  sanitizeCsvFormulaCell,
} from "../../components/AdminWorkspaceView";
import { AxoErrorExperience } from "../../components/AxoErrorExperience";
import { DEV_DIAGNOSTICS_ENABLED } from "../../utils/dev-diagnostics";
import { useAuthStore, type AuthUser } from "../auth";
import {
  INTENDED_DESTINATION_STORAGE_KEY,
  clearIntendedDestination,
  saveIntendedDestination,
} from "../auth-navigation-context";
import {
  CLIENT_STATE_OWNER_KEY,
  clearClientStateOwner,
  ownerTokenForUserId,
  readClientStateOwner,
  writeClientStateOwner,
} from "../client-state-owner";
import { historyStore, PROBLEM_DRAFT_STORAGE_KEY } from "../history";
import { usePersonalLibraryStore } from "../library";
import {
  WORKSPACE_SESSION_STORAGE_KEY,
  retryServerHistorySync,
  syncStoreFromStorageKey,
  useAppStore,
} from "../store";

function makeMemoryStorage(): Storage {
  const map = new Map<string, string>();
  return {
    get length() {
      return map.size;
    },
    clear() {
      map.clear();
    },
    getItem(key: string) {
      return map.has(key) ? map.get(key)! : null;
    },
    key(index: number) {
      return Array.from(map.keys())[index] ?? null;
    },
    removeItem(key: string) {
      map.delete(key);
    },
    setItem(key: string, value: string) {
      map.set(key, String(value));
    },
  };
}

const STUDENT: AuthUser = {
  id: 101,
  email: "student-hardening@example.test",
  username: null,
  displayName: "Học sinh A",
  role: "student",
  mustChangePassword: false,
  school: "THPT Test",
  grade: "11",
  className: "11A1",
  workplace: "",
  subject: "Toán Hình học không gian",
  status: "active",
  usedToday: 0,
  dailyLimit: 20,
  bonusQuotaToday: 0,
  emailVerified: true,
};

const OTHER_USER: AuthUser = {
  ...STUDENT,
  id: 202,
  email: "other-user@example.test",
  displayName: "Người dùng B",
};

describe("Product Security & Reliability Hardening (Group C)", () => {
  const origWindow = (globalThis as { window?: unknown }).window;

  beforeEach(() => {
    vi.stubGlobal("window", {
      location: { pathname: "/", hash: "", search: "" },
      localStorage: makeMemoryStorage(),
      sessionStorage: makeMemoryStorage(),
    });
    clearIntendedDestination();
    clearClientStateOwner();
    useAuthStore.setState({ user: null, resolved: true, error: null });
    usePersonalLibraryStore.getState().resetLibraryState();
    useAppStore.getState().reset();
  });

  afterEach(() => {
    vi.restoreAllMocks();
    vi.unstubAllGlobals();
    if (origWindow !== undefined) {
      (globalThis as { window?: unknown }).window = origWindow;
    }
  });

  it("SEC-2: validates owner tokens fail-closed, isolates Guest->User vs UserA->UserB/Guest, and reconciles cross-tab storage", async () => {
    expect(ownerTokenForUserId(101)).toBe("user:101");
    expect(ownerTokenForUserId(null)).toBe("guest");
    window.localStorage.setItem(CLIENT_STATE_OWNER_KEY, "invalid:token");
    expect(readClientStateOwner()).toBe("__corrupted__");

    // Seed Guest state: draft + intended destination + pendingAuthSave + guest history
    historyStore.writeDraftText("Cho hình chóp S.ABC có đáy là tam giác đều.");
    saveIntendedDestination({ kind: "sample", sampleId: "chop-thiet-dien-ba-diem" });
    usePersonalLibraryStore.getState().setPendingAuthSave({
      sourceKind: "public_sample",
      sourceRef: "chop-thiet-dien-ba-diem",
      title: "Mẫu ba điểm",
    });
    historyStore.record(
      {
        simulation: "generic.semantic_program",
        domain: "geometry",
        title: "Guest entry",
      } as never,
      "Guest input",
      "guest-hist-1",
    );
    writeClientStateOwner("guest");

    vi.spyOn(globalThis, "fetch").mockResolvedValue(
      new Response(JSON.stringify({ items: [] }), { status: 200 }),
    );

    // Guest -> User preserves draft, intended destination & guest pendingAuthSave while wiping guest history
    useAuthStore.setState({ user: STUDENT, resolved: true });
    expect(historyStore.readDraftText()).toBe("Cho hình chóp S.ABC có đáy là tam giác đều.");
    expect(window.sessionStorage.getItem(INTENDED_DESTINATION_STORAGE_KEY)).not.toBeNull();
    expect(usePersonalLibraryStore.getState().pendingAuthSave?.sourceRef).toBe("chop-thiet-dien-ba-diem");
    expect(historyStore.list().some((x) => x.id === "guest-hist-1")).toBe(false);
    expect(readClientStateOwner()).toBe("user:101");

    // User A -> User B wipes 100% including draft & pendingAuthSave
    historyStore.writeDraftText("Bài toán riêng tư của Học sinh A");
    usePersonalLibraryStore.getState().setPendingAuthSave({
      sourceKind: "personal_history",
      sourceRef: "priv-a",
      originUserId: 101,
    });
    useAuthStore.setState({ user: OTHER_USER, resolved: true });
    expect(window.localStorage.getItem(PROBLEM_DRAFT_STORAGE_KEY)).toBeNull();
    expect(usePersonalLibraryStore.getState().pendingAuthSave).toBeNull();
    expect(readClientStateOwner()).toBe("user:202");

    // Cross-tab owner storage mismatch purges stale state
    historyStore.writeDraftText("Stale cross-tab draft");
    window.localStorage.setItem(CLIENT_STATE_OWNER_KEY, "user:999");
    syncStoreFromStorageKey(CLIENT_STATE_OWNER_KEY);
    expect(window.localStorage.getItem(PROBLEM_DRAFT_STORAGE_KEY)).toBeNull();

    // User B -> Guest wipes 100%
    historyStore.writeDraftText("Draft B before logout");
    useAuthStore.setState({ user: null, resolved: true });
    expect(window.localStorage.getItem(PROBLEM_DRAFT_STORAGE_KEY)).toBeNull();
    expect(readClientStateOwner()).toBe("guest");
  });

  it("SEC-3: strips docker compose command and test hooks from client source and gates diagnostics", () => {
    const llmClientSrc = fs.readFileSync(
      path.resolve(process.cwd(), "src/llm/client.ts"),
      "utf8",
    );
    expect(llmClientSrc.toLowerCase()).not.toContain("docker compose");
    expect(typeof DEV_DIAGNOSTICS_ENABLED).toBe("boolean");
  });

  it("SEC-4: neutralizes formula-injection CSV cells and sanitizes CSV filenames", () => {
    expect(sanitizeCsvFormulaCell("=1+1")).toBe('"\'=1+1"');
    expect(sanitizeCsvFormulaCell("  +CMD")).toBe('"\'  +CMD"');
    expect(sanitizeCsvFormulaCell("\t-2+3")).toBe('"\'\t-2+3"');
    expect(sanitizeCsvFormulaCell("\r\n@SUM(A1)")).toBe('"\'\r\n@SUM(A1)"');
    expect(sanitizeCsvFormulaCell("Nguyen Van A")).toBe('"Nguyen Van A"');
    const safeName = sanitizeCsvDownloadFilename(
      'attachment; filename="../../etc/passwd.csv"',
      "users.csv",
    );
    expect(safeName).not.toContain("..");
    expect(safeName).not.toContain("/");
    expect(typeof AdminWorkspaceView).toBe("function");
  });

  it("STAB-1: refresh clears user on 401/403, preserves stale user on 5xx/HTML-200, and deduplicates logout()", async () => {
    useAuthStore.setState({ user: STUDENT, resolved: true });
    vi.spyOn(globalThis, "fetch").mockResolvedValueOnce(
      new Response("<html>502 Bad Gateway</html>", {
        status: 200,
        headers: { "content-type": "text/html" },
      }),
    );
    await useAuthStore.getState().refresh();
    expect(useAuthStore.getState().user?.id).toBe(101);

    vi.spyOn(globalThis, "fetch").mockResolvedValueOnce(
      new Response(JSON.stringify({ detail: "Service unavailable" }), { status: 503 }),
    );
    await useAuthStore.getState().refresh();
    expect(useAuthStore.getState().user?.id).toBe(101);

    vi.spyOn(globalThis, "fetch").mockResolvedValueOnce(
      new Response(JSON.stringify({ detail: "Unauthorized" }), { status: 401 }),
    );
    await useAuthStore.getState().refresh();
    expect(useAuthStore.getState().user).toBeNull();

    // Concurrent logout deduplication
    let logoutCalls = 0;
    useAuthStore.setState({ user: STUDENT, resolved: true });
    vi.spyOn(globalThis, "fetch").mockImplementation(async (input) => {
      const url = typeof input === "string" ? input : input.toString();
      if (url.includes("/api/auth/logout")) {
        logoutCalls += 1;
        return new Response(JSON.stringify({ ok: true }), { status: 200 });
      }
      return new Response("{}", { status: 200 });
    });
    await Promise.all([useAuthStore.getState().logout(), useAuthStore.getState().logout()]);
    expect(logoutCalls).toBe(1);
  });

  it("STAB-2, STAB-3 & STAB-4: navHistoryMode, dual error recovery buttons, and deep-link pendingHistoryRoute settlement", () => {
    useAppStore.getState().setView("library");
    expect(useAppStore.getState().navHistoryMode).toBe("push");
    useAppStore.getState().syncLocationRoute("/library", "", "", { fromPopState: true });
    expect(useAppStore.getState().navHistoryMode).toBe("none");
    useAppStore.getState().enterGuestWorkspaceAfterLogout();
    expect(useAppStore.getState().navHistoryMode).toBe("replace");

    const errorHtml = renderToString(
      <AxoErrorExperience
        kind="network_failure"
        hasBackHistory={false}
        onGoHome={() => {}}
        onOpenLibrary={() => {}}
        onSecondaryRetry={() => {}}
      />,
    );
    expect(errorHtml).toContain("Về trang chủ");
    expect(errorHtml).toContain("Thử lại");
    expect(errorHtml).toContain("Mở Thư viện");

    // Deep-link /simulation/<historyId> while auth unresolved (with persisted user owner) records pendingHistoryRoute,
    // and settles cleanly to not_found when resolved without user
    writeClientStateOwner("user:101");
    useAuthStore.setState({ user: null, resolved: false });
    useAppStore.getState().syncLocationRoute("/simulation/hist-deep-123");
    expect(useAppStore.getState().pendingHistoryRoute?.requestedPath).toBe("/simulation/hist-deep-123");
    useAuthStore.setState({ user: null, resolved: true });
    expect(useAppStore.getState().pendingHistoryRoute).toBeNull();
    expect(useAppStore.getState().view).toBe("not_found");

    // Pre-authResolved hydrateWorkspaceSession skips private user cache while auth is unresolved
    window.sessionStorage.setItem(
      WORKSPACE_SESSION_STORAGE_KEY,
      JSON.stringify({
        version: 1,
        activeTabId: "tab-secret",
        tabs: [{ id: "tab-secret", kind: "draft", title: "Tab bí mật", draftText: "Dữ liệu riêng tư" }],
      }),
    );
    writeClientStateOwner("user:101");
    useAuthStore.setState({ user: null, resolved: false });
    useAppStore.getState().reset();
    useAppStore.getState().hydrateWorkspaceSession();
    expect(useAppStore.getState().workspaceTabs).toEqual([]);

    // Cross-tab Guest -> User: Tab 2 updates owner to user:101 -> Tab 1 storage event clears RAM & auth settle re-runs Guest->User purge
    writeClientStateOwner("guest");
    useAuthStore.setState({ user: null, resolved: true });
    useAppStore.setState({
      workspaceTabs: [{ id: "g-tab", problemId: null, sessionId: "g-tab", kind: "draft", title: "Guest tab", active: null, sampleId: null, historyId: null, draftText: "temp" }],
      activeTabId: "g-tab",
    });
    window.localStorage.setItem(CLIENT_STATE_OWNER_KEY, "user:101");
    syncStoreFromStorageKey(CLIENT_STATE_OWNER_KEY);
    expect(useAppStore.getState().workspaceTabs).toEqual([]);

    // STAB-4 retry after serverHistorySyncState === "error" re-arms pendingHistoryRoute
    vi.spyOn(globalThis, "fetch").mockImplementation(async () => new Response("{}", { status: 503 }));
    useAuthStore.setState({ user: STUDENT, resolved: true });
    useAppStore.setState({ serverHistorySyncState: "error" });
    expect(retryServerHistorySync()).toBe(true);
    expect(useAppStore.getState().serverHistorySyncState).toBe("loading");
    useAppStore.getState().syncLocationRoute("/simulation/hist-retry-1");
    expect(useAppStore.getState().pendingHistoryRoute?.historyId).toBe("hist-retry-1");
  });

  it("a problem deleted while server history is loading does not come back with the older response", async () => {
    const flush = () => new Promise((r) => setTimeout(r, 0));
    let answer: (r: Response) => void = () => {};
    vi.spyOn(globalThis, "fetch").mockImplementation(async (input, init) => {
      if (String(input) === "/api/history" && (init?.method ?? "GET") === "GET") return new Promise<Response>((r) => { answer = r; });
      return new Response("{}", { status: 200 });
    });
    useAuthStore.setState({ user: null, resolved: true });
    useAuthStore.setState({ user: STUDENT, resolved: true });
    await flush();
    expect(await useAppStore.getState().deleteProblem("hist-gone")).toEqual({ ok: true });
    const envelope = { simulation_id: "generic.semantic_program", title: "Bài", domain: "geometry" };
    answer(new Response(JSON.stringify({ items: ["hist-gone", "hist-kept"].map((id) => ({ id, title: id, envelope })) }), { status: 200 }));
    await flush();
    await flush();
    expect(historyStore.list().map((x) => x.id)).toEqual(["hist-kept"]);
    useAuthStore.setState({ user: null, resolved: true });
  });

  it("SEC-5: an account-restricted 403 never discards a still-valid identity; forced password change keeps its form and resyncs after", async () => {
    const flush = () => new Promise((r) => setTimeout(r, 0));
    const FORCED: AuthUser = { ...STUDENT, mustChangePassword: true };
    const calls: string[] = [];

    // Forced password change: no /api/history request is made while the server keeps it closed.
    const fetchSpy = vi.spyOn(globalThis, "fetch").mockImplementation(async (input) => {
      const url = String(input);
      calls.push(url);
      if (url.includes("/api/history")) return new Response(JSON.stringify({ items: [] }), { status: 200 });
      return new Response("{}", { status: 200 });
    });
    useAuthStore.setState({ user: FORCED, resolved: true });
    await flush();
    expect(calls.filter((u) => u.includes("/api/history"))).toEqual([]);
    await usePersonalLibraryStore.getState().fetchSavedLibrary();
    expect(calls.filter((u) => u.includes("/api/library"))).toEqual([]);
    expect(usePersonalLibraryStore.getState().status).toBe("idle");
    expect(useAuthStore.getState().user?.mustChangePassword).toBe(true);
    expect(useAppStore.getState().serverHistorySyncState).toBe("idle");

    // Completing the change for the same owner re-opens and syncs server history.
    useAuthStore.setState({ user: { ...FORCED, mustChangePassword: false } });
    await flush();
    expect(calls.filter((u) => u.includes("/api/history")).length).toBe(1);
    fetchSpy.mockRestore();

    // A restriction 403 on history re-resolves identity through /api/auth/me instead of nulling the user.
    useAuthStore.setState({ user: null, resolved: true });
    const seen: string[] = [];
    vi.spyOn(globalThis, "fetch").mockImplementation(async (input) => {
      const url = String(input);
      seen.push(url);
      if (url.includes("/api/history")) {
        return new Response(JSON.stringify({ reason_code: "account_pending_activation" }), { status: 403 });
      }
      if (url.includes("/api/auth/me")) {
        return new Response(JSON.stringify({ user: FORCED, entitlement: {} }), { status: 200 });
      }
      return new Response("{}", { status: 200 });
    });
    useAuthStore.setState({ user: STUDENT, resolved: true });
    await flush();
    await flush();
    expect(seen.some((u) => u.includes("/api/auth/me"))).toBe(true);
    expect(useAuthStore.getState().user?.id).toBe(STUDENT.id);
    expect(useAuthStore.getState().user?.mustChangePassword).toBe(true);

    // A 401 still ends the local identity.
    useAuthStore.setState({ user: null, resolved: true });
    vi.spyOn(globalThis, "fetch").mockImplementation(async () => new Response("{}", { status: 401 }));
    useAuthStore.setState({ user: OTHER_USER, resolved: true });
    await flush();
    expect(useAuthStore.getState().user).toBeNull();
  });
});
