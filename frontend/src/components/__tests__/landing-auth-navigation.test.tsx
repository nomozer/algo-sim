import fs from "node:fs";
import path from "node:path";
import { renderToString } from "react-dom/server";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import App, {
  AUTH_SYNC_STORAGE_KEY,
  reconcileAuthSession,
  resetAuthReconcileForTests,
} from "../../App";
import { useAuthStore, type AuthUser } from "../../state/auth";
import { historyStore } from "../../state/history";
import { usePersonalLibraryStore } from "../../state/library";
import { loadLearnerRecoverySnapshot, saveLearnerRecoverySnapshot } from "../../state/learner-recovery-snapshot";
import { registerAllSimulations } from "../../simulations";
import { useAppStore } from "../../state/store";
import { LandingHeader } from "../landing/LandingHeader";
import {
  INTENDED_DESTINATION_STORAGE_KEY,
  applyIntendedDestination,
  clearIntendedDestination,
  enterAxoWorkspace,
  executePostAuthRestorationAndPendingSave,
  peekIntendedDestination,
  sanitizeSafeInAppReturnTarget,
} from "../landing/landing-geometry-data";

const USERS: Record<"student" | "teacher" | "admin", AuthUser> = {
  student: {
    id: 101,
    email: "student@axo.edu.vn",
    displayName: "Nguyễn Minh Anh",
    role: "student",
    mustChangePassword: false,
    status: "active",
  },
  teacher: {
    id: 202,
    email: "teacher@axo.edu.vn",
    displayName: "Trần Phương Lan",
    role: "teacher",
    mustChangePassword: false,
    status: "active",
  },
  admin: {
    id: 1,
    email: "admin@axo.edu.vn",
    displayName: "Quản trị Axo",
    role: "admin",
    mustChangePassword: false,
    status: "active",
  },
};

function syncStoresForSSR() {
  Object.assign(useAuthStore.getInitialState(), useAuthStore.getState());
  Object.assign(useAppStore.getInitialState(), useAppStore.getState());
}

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

describe("AXO Landing — Auth & Navigation Streamlining", () => {
  const origWindow = (globalThis as { window?: unknown }).window;

  beforeEach(() => {
    registerAllSimulations();
    resetAuthReconcileForTests();
    clearIntendedDestination();
    vi.stubGlobal("window", {
      location: { pathname: "/gioi-thieu", hash: "", search: "" },
      sessionStorage: makeMemoryStorage(),
      localStorage: makeMemoryStorage(),
    });
  });

  afterEach(() => {
    vi.restoreAllMocks();
    vi.unstubAllGlobals();
    if (origWindow !== undefined) {
      (globalThis as { window?: unknown }).window = origWindow;
    }
    resetAuthReconcileForTests();
    clearIntendedDestination();
    useAuthStore.setState({ user: null, resolved: false, error: null, authGate: null });
    useAppStore.getState().reset();
    syncStoresForSSR();
  });

  it("removes standalone Guest login actions from Header & Drawer and renders 3 post-Hero nav items + primary CTA", () => {
    useAuthStore.setState({ user: null, resolved: true, error: null });
    syncStoresForSSR();

    const html = renderToString(<LandingHeader />);
    expect(html).toContain('id="btn-landing-logo"');
    expect(html).toContain("Về Axo");
    expect(html).toContain("Cách hoạt động");
    expect(html).toContain("Bài mẫu");
    expect(html).not.toContain("Tổng quan");
    expect(html).toContain('id="btn-landing-header-library"');
    expect(html).toContain("Thư viện");
    expect(html).toContain('id="btn-landing-header-start"');
    expect(html).toContain("Bắt đầu");

    expect(html).not.toContain('id="btn-landing-header-login"');
    expect(html).not.toContain("Đăng nhập");
    expect(html).not.toContain('id="header-user-actions"');

    const headerSrc = fs.readFileSync(
      path.resolve(__dirname, "../landing/LandingHeader.tsx"),
      "utf8",
    );
    expect(headerSrc).not.toContain("btn-landing-header-login");
    expect(headerSrc).not.toContain("btn-landing-drawer-login");
    expect(headerSrc).not.toContain("Đăng nhập tài khoản");
  });

  it("routes authenticated Student/Teacher to Workspace and Admin to Admin Workspace without login screen", () => {
    for (const role of ["student", "teacher", "admin"] as const) {
      const user = USERS[role];
      useAuthStore.setState({ user, resolved: true, error: null });
      useAppStore.getState().setView("landing");
      syncStoresForSSR();

      const html = renderToString(<LandingHeader />);
      expect(html).not.toContain('id="header-user-actions"');
      expect(html).not.toContain(user.displayName);
      expect(html).toContain('id="btn-landing-header-library"');
      expect(html).toContain("Thư viện");
      expect(html).toContain("Vào ứng dụng");

      enterAxoWorkspace();
      expect(useAppStore.getState().view).toBe(role === "admin" ? "admin" : "home");
      expect(useAppStore.getState().view).not.toBe("login");
    }
  });

  it("reconciles expired sessions (HTTP 401) and cross-tab login/logout without redirect loops", async () => {
    window.sessionStorage.setItem("axo_auth_session_hint", "1");
    useAuthStore.setState({ user: USERS.student, resolved: false, error: null });

    vi.spyOn(globalThis, "fetch").mockResolvedValueOnce(
      new Response(JSON.stringify({ detail: "Unauthorized" }), {
        status: 401,
        headers: { "Content-Type": "application/json" },
      }),
    );
    await reconcileAuthSession(true);
    expect(useAuthStore.getState().user).toBeNull();
    expect(useAuthStore.getState().resolved).toBe(true);
    syncStoresForSSR();

    const guestLanding = renderToString(<App />);
    expect(guestLanding).toContain('id="view-landing"');
    expect(guestLanding).toContain("Bắt đầu dựng hình");

    vi.spyOn(globalThis, "fetch").mockResolvedValueOnce(
      new Response(JSON.stringify({ user: USERS.teacher }), {
        status: 200,
        headers: { "Content-Type": "application/json" },
      }),
    );
    await reconcileAuthSession(true);
    syncStoresForSSR();
    expect(useAuthStore.getState().user?.email).toBe(USERS.teacher.email);

    const authedLanding = renderToString(<App />);
    const authedHeader = authedLanding.slice(
      authedLanding.indexOf('<header id="landing-header"'),
      authedLanding.indexOf("</header>") + "</header>".length,
    );
    expect(authedLanding).toContain('id="view-landing"');
    expect(authedHeader).toContain("Vào ứng dụng");
    expect(authedHeader).not.toContain('id="header-user-actions"');
    expect(authedHeader).not.toContain(USERS.teacher.displayName);
    expect(AUTH_SYNC_STORAGE_KEY).toBe("axo_auth_sync_v1");
  });

  it("rejects tampered or external-URL intendedDestination payloads to prevent open redirects", () => {
    window.sessionStorage.setItem(
      INTENDED_DESTINATION_STORAGE_KEY,
      JSON.stringify({ kind: "external", sampleId: "https://evil.example/phish", createdAt: Date.now() }),
    );
    expect(peekIntendedDestination()).toBeNull();

    window.sessionStorage.setItem(
      INTENDED_DESTINATION_STORAGE_KEY,
      JSON.stringify({ kind: "sample", sampleId: "https://evil.example/x", createdAt: Date.now() }),
    );
    expect(peekIntendedDestination()).toBeNull();
  });

  it("routes unauthenticated Landing entry to /login and restores saved draft from historyStore after auth across applyIntendedDestination and enterAxoWorkspace", () => {
    const draft = "Cho hinh chop S.ABCD day hinh thang";
    historyStore.writeDraftText(draft);
    useAppStore.setState({ problemText: "", view: "landing" });
    useAuthStore.setState({
      user: null,
      resolved: true,
      entitlement: {
        canRunSimulation: true,
        canPersistHistory: false,
        trialsLeft: 1,
      },
    });

    enterAxoWorkspace();
    expect(useAppStore.getState().view).toBe("login");
    expect(useAppStore.getState().guestEnteredApp).toBe(false);

    useAppStore.setState({ problemText: "", view: "login" });
    expect(
      applyIntendedDestination({ kind: "home", createdAt: Date.now() }, USERS.student),
    ).toBe(true);
    expect(useAppStore.getState().view).toBe("home");
    expect(useAppStore.getState().guestEnteredApp).toBe(true);
    expect(useAppStore.getState().problemText).toBe(draft);

    useAuthStore.setState({ user: USERS.student, resolved: true });
    useAppStore.setState({ problemText: "", view: "landing" });
    enterAxoWorkspace();
    expect(useAppStore.getState().view).toBe("home");
    expect(useAppStore.getState().problemText).toBe(draft);

    historyStore.clearDraftText();
  });

  it("AE2: enforces Open Redirect protection, restores Library Đã lưu / Workspace tab / Share dialog context without admin hijack, and isolates cross-account state", () => {
    // 1. Open Redirect & malformed/auth URL rejection
    expect(sanitizeSafeInAppReturnTarget("https://evil.example/steal")).toBeNull();
    expect(sanitizeSafeInAppReturnTarget("//evil.example/steal")).toBeNull();
    expect(sanitizeSafeInAppReturnTarget("/\\evil.example")).toBeNull();
    expect(sanitizeSafeInAppReturnTarget("javascript:alert(1)")).toBeNull();
    expect(sanitizeSafeInAppReturnTarget("/%ZZ")).toBeNull();
    expect(sanitizeSafeInAppReturnTarget("/login")).toBeNull();
    expect(sanitizeSafeInAppReturnTarget("/register")).toBeNull();
    expect(sanitizeSafeInAppReturnTarget("/library?tab=saved")).toBe("/library?tab=saved");
    expect(sanitizeSafeInAppReturnTarget("/simulation/chop-thiet-dien-ba-diem")).toBe("/simulation/chop-thiet-dien-ba-diem");

    // 2. Non-admin cannot access admin destination; admin logging in from Library Đã lưu returns to Library Đã lưu (no hijack)
    useAppStore.getState().reset();
    expect(
      applyIntendedDestination({ kind: "admin", createdAt: Date.now() }, USERS.student),
    ).toBe(true);
    expect(useAppStore.getState().view).toBe("home");

    expect(
      applyIntendedDestination({ kind: "library", libraryTab: "saved", createdAt: Date.now() }, USERS.admin),
    ).toBe(true);
    expect(useAppStore.getState().view).toBe("library");
    expect(useAppStore.getState().libraryUiState.activeTab).toBe("saved");

    // 3. Restoring openShareDialog sets pendingOpenShareDialog without auto-creating public share
    useAppStore.getState().reset();
    expect(
      applyIntendedDestination(
        {
          kind: "workspace",
          preferActive: false,
          openShareDialog: true,
          createdAt: Date.now(),
        },
        USERS.teacher,
      ),
    ).toBe(true);
    expect(useAppStore.getState().pendingOpenShareDialog).toBe(true);

    // 4. App shell no longer renders LazyAuthGate popup modal
    const appSrc = fs.readFileSync(path.resolve(__dirname, "../../App.tsx"), "utf8");
    expect(appSrc).not.toContain("<LazyAuthGate");

    // 5. ?returnTo Open Redirect rejection vs safe internal path via syncLocationRoute
    clearIntendedDestination();
    useAppStore.getState().syncLocationRoute("/login", "", "?returnTo=https://evil.example/steal");
    expect(peekIntendedDestination()).toBeNull();
    useAppStore.getState().syncLocationRoute("/login", "", "?returnTo=%2Flibrary%3Ftab%3Dsaved");
    expect(peekIntendedDestination()).toMatchObject({ kind: "library", libraryTab: "saved" });
    clearIntendedDestination();

    // 6. Direct cross-account switching User A -> User B clears User A private history, tabs, recovery snapshot & pendingAuthSave
    historyStore.record(
      {
        status: "ok",
        simulation_id: "generic.semantic_program",
        domain: "geometry",
        title: "Bài mật của User A",
        config: { title: "Bài mật của User A" },
      } as never,
      "Đề riêng của User A",
      "user-a-priv-1",
    );
    saveLearnerRecoverySnapshot({
      problemKey: "shared:Sh4reKeyAbcd1234",
      stepIndex: 3,
      selectedId: null,
      dockCollapsed: false,
      mobileViewMode: "dock_open",
      sheetSnap: "partial",
      display: {
        showShell: true,
        showVertexLabels: true,
        showPlane: true,
        showSection: true,
        showAxes: false,
        showDimensionLabels: true,
        showRightAngles: true,
        showDashedHidden: true,
        auxiliaryShown: false,
        gridShown: true,
        xray: false,
        shellOpacityPct: 12,
        planeOpacityPct: 8,
      },
      camera: { position: [5, 5, 5], target: [0, 0, 0] },
    });
    expect(loadLearnerRecoverySnapshot("shared:Sh4reKeyAbcd1234")?.sheetSnap).toBe("partial");
    useAuthStore.setState({ user: USERS.student, resolved: true });
    vi.spyOn(globalThis, "fetch").mockResolvedValue(new Response(JSON.stringify({ items: [] }), { status: 200 }));
    useAuthStore.setState({ user: USERS.teacher, resolved: true });
    expect(historyStore.list().some((x) => x.id === "user-a-priv-1")).toBe(false);
    expect(loadLearnerRecoverySnapshot("shared:Sh4reKeyAbcd1234")).toBeNull();
    expect(usePersonalLibraryStore.getState().pendingAuthSave).toBeNull();
  });

  it("AE2.4: executes pendingAuthSave strictly once post-async restoration and never fakes success on revoked share", async () => {
    useAppStore.getState().reset();
    clearIntendedDestination();
    usePersonalLibraryStore.getState().resetLibraryState();
    useAuthStore.setState({ user: null, resolved: true });

    // 1. Revoked share target -> does NOT call POST /api/library/saved after login
    let postSavedCalls = 0;
    vi.spyOn(globalThis, "fetch").mockImplementation(async (input, init) => {
      const url = typeof input === "string" ? input : input.toString();
      const method = (init?.method ?? "GET").toUpperCase();
      if (url.includes("/api/shares/RevokedShare123")) {
        return new Response(JSON.stringify({ errorCode: "SHARE_REVOKED", detail: "Đã thu hồi." }), { status: 410 });
      }
      if (url.includes("/api/library/saved") && method === "GET") {
        return new Response(JSON.stringify({ items: [], total: 0, maxItems: 100 }), { status: 200 });
      }
      if (url.includes("/api/library/saved") && method === "POST") {
        postSavedCalls += 1;
        return new Response("{}", { status: 201 });
      }
      return new Response("{}", { status: 200 });
    });

    await usePersonalLibraryStore.getState().toggleSaveSimulation({
      sourceKind: "shared_link",
      sourceRef: "RevokedShare123",
      title: "Shared Link",
    });
    // Override IntendedDestination as if triggered while viewing /s/RevokedShare123
    useAppStore.setState({ view: "login" });
    window.sessionStorage.setItem(
      INTENDED_DESTINATION_STORAGE_KEY,
      JSON.stringify({ kind: "shared", shareId: "RevokedShare123", createdAt: Date.now() }),
    );
    useAuthStore.setState({ user: USERS.student, resolved: true });
    await Promise.all([
      executePostAuthRestorationAndPendingSave(USERS.student),
      executePostAuthRestorationAndPendingSave(USERS.student),
    ]);
    expect(postSavedCalls).toBe(0);
    expect(usePersonalLibraryStore.getState().pendingAuthSave).toBeNull();

    // 2. Public sample target -> executes POST /api/library/saved strictly ONCE even under duplicate coordinator calls
    useAppStore.getState().reset();
    clearIntendedDestination();
    usePersonalLibraryStore.getState().resetLibraryState();
    useAuthStore.setState({ user: null, resolved: true });
    postSavedCalls = 0;
    vi.spyOn(globalThis, "fetch").mockImplementation(async (input, init) => {
      const url = typeof input === "string" ? input : input.toString();
      const method = (init?.method ?? "GET").toUpperCase();
      if (url.includes("/api/library/saved") && method === "POST") {
        postSavedCalls += 1;
        return new Response(
          JSON.stringify({
            item: {
              id: 88,
              sourceKind: "public_sample",
              sourceRef: "pyramid-three-point-section",
              sampleId: "chop-thiet-dien-ba-diem",
              title: "Thiết diện ba điểm",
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
        );
      }
      if (url.includes("/api/library/saved")) {
        return new Response(JSON.stringify({ items: [], total: 0, maxItems: 100 }), { status: 200 });
      }
      return new Response("{}", { status: 200 });
    });

    await usePersonalLibraryStore.getState().toggleSaveSimulation({
      sourceKind: "public_sample",
      sourceRef: "chop-thiet-dien-ba-diem",
    });
    window.sessionStorage.setItem(
      INTENDED_DESTINATION_STORAGE_KEY,
      JSON.stringify({ kind: "sample", sampleId: "chop-thiet-dien-ba-diem", createdAt: Date.now() }),
    );
    useAuthStore.setState({ user: USERS.student, resolved: true });
    await Promise.all([
      executePostAuthRestorationAndPendingSave(USERS.student),
      executePostAuthRestorationAndPendingSave(USERS.student),
    ]);
    expect(postSavedCalls).toBe(1);
    expect(useAppStore.getState().view).toBe("workspace");
    expect(useAppStore.getState().activeSampleId).toBe("chop-thiet-dien-ba-diem");
  });

  it("allows deferring email verification out of /verify-email and does not trap pending_teacher after login", async () => {
    useAppStore.getState().reset();
    clearIntendedDestination();
    useAuthStore.setState({
      user: { ...USERS.student, emailVerified: false, status: "active" },
      resolved: true,
      lastVerificationStatus: "queued",
    });
    useAppStore.getState().setView("verify");

    await executePostAuthRestorationAndPendingSave(useAuthStore.getState().user);
    expect(useAppStore.getState().view).toBe("verify");

    await executePostAuthRestorationAndPendingSave(useAuthStore.getState().user, {
      allowDeferredVerify: true,
    });
    expect(useAppStore.getState().view).toBe("home");

    useAppStore.getState().reset();
    useAppStore.getState().setView("login");
    await executePostAuthRestorationAndPendingSave({
      ...USERS.teacher,
      status: "pending_teacher",
      emailVerified: true,
    });
    expect(useAppStore.getState().view).toBe("home");
  });
});
