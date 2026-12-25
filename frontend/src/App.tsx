/// <reference types="vite/client" />
import { loadSignal } from "./state/load-signal";
import { Suspense, useEffect, useRef, useState } from "react";
import {
  AxoErrorExperience,
  canonicalPathForView,
  resolveLocationRoute,
} from "./components/AxoErrorExperience";
import { ErrorBoundary } from "./components/ErrorBoundary";
import { IconLibrary, IconPanel } from "./components/icons";
import { LandingView } from "./components/LandingView";
import {
  clearIntendedDestination,
  peekIntendedDestination,
  saveIntendedDestination,
} from "./state/auth-navigation-context";
import {
  executePostAuthRestorationAndPendingSave,
  restoreSavedDraftIfEmpty,
} from "./state/post-auth-restoration";
import {
  computeAdaptiveHeaderState,
  ToastContainer,
  TopNav,
  TopNavAccount,
  type AdaptiveHeaderState,
} from "./components/TopNav";
import { AxoScrollbar } from "./components/AxoScrollbar";
import {
  applyDocumentSeoMetadata,
  resolveDocumentSeoMetadata,
} from "./utils/seo-metadata";
import { recoverCachedCatalogScene3D } from "./data/sample-catalog-meta";
import { recoverCatalogScene3DAsync } from "./data/sample-loader";
import { hopLeScene3D } from "./simulations/domains/geometry/scene3d-validate";
import type { SimulationEnvelope } from "./simulations/types";
import {
  registerCrossTabAuthReconcileHandler,
  retryServerHistorySync,
  useAppStore,
} from "./state/store";
import { useAuthStore } from "./state/auth";
import {
  CLIENT_STATE_OWNER_KEY,
  isUserOwnerToken,
  readClientStateOwner,
} from "./state/client-state-owner";
import { historyStore } from "./state/history";
import { usePersonalLibraryStore } from "./state/library";
import { LIBRARY_TAB_ID } from "./state/workspace-tab-identity";
import { isChunkLoadError, lazyWithRetry, resetFailedLazyChunks } from "./utils/lazy-with-retry";
import {
  loadSimulationControlsModule,
  loadSimulationWorkspaceModule,
} from "./utils/simulation-prefetch";

let appStylesPromise: Promise<unknown> | null = null;
function ensureAppStylesLoaded(): Promise<unknown> {
  if (!appStylesPromise) {
    appStylesPromise = import("./styles/load-app-styles").catch((err) => {
      appStylesPromise = null;
      throw err;
    });
  }
  return appStylesPromise;
}

const LazyAccountSettingsModal = lazyWithRetry(
  () => Promise.all([ensureAppStylesLoaded(), import("./components/AccountSettingsModal")]).then(([, m]) => m),
);
const LazyAdminWorkspaceView = lazyWithRetry(
  () => Promise.all([ensureAppStylesLoaded(), import("./components/AdminWorkspaceView")]).then(([, m]) => m),
);
const LazyAuthPageView = lazyWithRetry(
  () => Promise.all([ensureAppStylesLoaded(), import("./components/AuthPageView")]).then(([, m]) => m),
);
const LazyHomeView = lazyWithRetry(
  () => Promise.all([ensureAppStylesLoaded(), import("./components/HomeView")]).then(([, m]) => ({ default: m.HomeView })),
);
const LazyLeftSidebar = lazyWithRetry(
  () => Promise.all([ensureAppStylesLoaded(), import("./components/LeftSidebar")]).then(([, m]) => ({ default: m.LeftSidebar })),
);
const LazyLibraryView = lazyWithRetry(
  () => Promise.all([ensureAppStylesLoaded(), import("./components/LibraryView")]).then(([, m]) => ({ default: m.LibraryView })),
);
const LazySimulationControls = lazyWithRetry(
  () => Promise.all([ensureAppStylesLoaded(), loadSimulationControlsModule()]).then(([, m]) => ({ default: m.SimulationControls })),
);
const LazySimulationWorkspace = lazyWithRetry(
  () => Promise.all([ensureAppStylesLoaded(), loadSimulationWorkspaceModule()]).then(([, m]) => ({ default: m.SimulationWorkspace })),
);
const LazySharedSimulationView = lazyWithRetry(
  () => Promise.all([ensureAppStylesLoaded(), import("./components/SharedSimulationView")]).then(([, m]) => ({ default: m.SharedSimulationView })),
);
const LazyWorkspaceTabBar = lazyWithRetry(
  () => Promise.all([ensureAppStylesLoaded(), import("./components/WorkspaceTabBar")]).then(([, m]) => ({ default: m.WorkspaceTabBar })),
);

function RouteLoadingFallback({ label }: { label: string }) {
  return (
    <div className="route-loading" role="status" aria-live="polite" aria-label={label}>
      <div className="route-loading-card">
        <span className="route-loading-dot" aria-hidden="true" />
        <span>{label}</span>
      </div>
    </div>
  );
}

export const AUTH_SYNC_STORAGE_KEY = "axo_auth_sync_v1";
export const AUTH_SYNC_CHANNEL = "axo_auth_sync_v1";

let activeAuthReconcile: Promise<void> | null = null;
let lastAuthReconcileAt = 0;
let authReconcileSeq = 0;
const AUTH_RECONCILE_THROTTLE_MS = 1200;

export function resetAuthReconcileForTests(): void {
  activeAuthReconcile = null;
  lastAuthReconcileAt = 0;
  authReconcileSeq += 1;
}

export async function reconcileAuthSession(force = false): Promise<void> {
  if (typeof fetch !== "function") {
    await useAuthStore.getState().refresh();
    return;
  }
  if (activeAuthReconcile && !force) {
    return activeAuthReconcile;
  }
  if (!force && lastAuthReconcileAt > 0 && Date.now() - lastAuthReconcileAt < AUTH_RECONCILE_THROTTLE_MS) {
    return;
  }

  const seq = ++authReconcileSeq;
  let settled = false;
  const run = (async () => {
    try {
      const res = await fetch("/api/auth/me", {
        credentials: "include",
        headers: { "Content-Type": "application/json" },
        method: "GET",
        signal: loadSignal(), // a server that never answers must not hold back what waits for the session
      });
      if (seq !== authReconcileSeq) return;
      if (res.status === 401 || res.status === 403) {
        useAuthStore.setState({
          user: null,
          entitlement: {
            canRunSimulation: true,
            canPersistHistory: false,
            canEditConstructionSteps: false,
            trialsLeft: null,
          },
          resolved: true,
          unreachable: false,
          lastVerificationStatus: null,
          error: null,
        });
        if (typeof window !== "undefined") {
          try {
            window.sessionStorage.removeItem("axo_auth_session_hint");
          } catch {
            /* bỏ qua nếu trình duyệt chặn sessionStorage */
          }
        }
        return;
      }
      if (!res.ok) {
        if (!useAuthStore.getState().resolved) {
          useAuthStore.setState({ resolved: true, unreachable: true });
        }
        return;
      }
      const body = (await res.json().catch(() => null)) as {
        user?: ReturnType<typeof useAuthStore.getState>["user"];
        entitlement?: ReturnType<typeof useAuthStore.getState>["entitlement"];
      } | null;
      if (seq !== authReconcileSeq) return;
      if (!body || typeof body !== "object") {
        if (!useAuthStore.getState().resolved) {
          useAuthStore.setState({ resolved: true, unreachable: true });
        }
        return;
      }
      const nextUser = body.user ?? null;
      useAuthStore.setState((prev) => ({
        user: nextUser,
        entitlement:
          nextUser === null
            ? {
                canRunSimulation: true,
                canPersistHistory: false,
                canEditConstructionSteps: false,
                trialsLeft: body.entitlement?.trialsLeft ?? null,
              }
            : (body.entitlement ?? prev.entitlement),
        resolved: true,
        unreachable: false,
        ...(nextUser === null ? { lastVerificationStatus: null } : {}),
      }));
    } catch {
      if (seq === authReconcileSeq && !useAuthStore.getState().resolved) {
        useAuthStore.setState({ resolved: true, unreachable: true });
      }
    } finally {
      settled = true;
      if (seq === authReconcileSeq) {
        lastAuthReconcileAt = Date.now();
        activeAuthReconcile = null;
      }
    }
  })();

  if (!settled && seq === authReconcileSeq) {
    activeAuthReconcile = run;
  }
  return run;
}

registerCrossTabAuthReconcileHandler(() => {
  void reconcileAuthSession(true);
});

export function reconcileCrashedResetKey(
  crashedResetKey: string | null,
  currentResetKey: string,
): string | null {
  return crashedResetKey === currentResetKey ? crashedResetKey : null;
}

function canonicalizeLandingLocation(currentPath: string): void {
  if (typeof window === "undefined") return;
  if (
    currentPath !== "/gioi-thieu" &&
    currentPath !== "/" &&
    currentPath !== "/about" &&
    currentPath !== "/landing" &&
    currentPath !== "/welcome" &&
    currentPath !== "/intro"
  ) {
    return;
  }
  const searchParams = new URLSearchParams(window.location.search ?? "");
  const hasLegacyPreviewParam = searchParams.has("preview");
  const isLegacyLandingAlias =
    currentPath === "/gioi-thieu" ||
    currentPath === "/landing" ||
    currentPath === "/welcome" ||
    currentPath === "/intro";
  if (!isLegacyLandingAlias && !hasLegacyPreviewParam) return;
  try {
    if (hasLegacyPreviewParam) {
      searchParams.delete("preview");
    }
    const cleanSearch = searchParams.toString();
    const suffix = `${cleanSearch ? `?${cleanSearch}` : ""}${window.location.hash ?? ""}`;
    const targetLandingPath = currentPath === "/" ? `/${suffix}` : `/about${suffix}`;
    if (typeof window.history?.replaceState === "function") {
      window.history.replaceState(
        {
          axoView: "landing",
          axoTabId: null,
          tabId: null,
          sampleId: null,
          historyId: null,
        },
        "",
        targetLandingPath,
      );
    }
  } catch {
    /* bỏ qua nếu môi trường kiểm thử chặn replaceState */
  }
}

/**
 * MỘT VỎ, MỘT THANH TRÊN.
 *
 * TRƯỚC ĐĂNG NHẬP: header mỏng — tên sản phẩm + hai hành động. Người lạ vào
 * trang chưa cần biết AlgoSim có lớp học; họ cần biết nó làm được gì, và cách
 * nhanh nhất là để họ chạy thử một cái thật.
 *
 * SAU ĐĂNG NHẬP: cùng cái header ấy mọc thêm mục điều hướng theo VAI TRÒ
 * (`TopNav`) và cụm tài khoản (`TopNavAccount`). Không có cột trái.
 *
 * ─── VÌ SAO CỘT TRÁI BIẾN MẤT ────────────────────────────────────────────
 *
 * Nó đã tự vô hiệu ở nơi sản phẩm sống: mọi bài hình học đều bật `canvas-first`,
 * và luật ấy thu cột về `width: 0`. Còn lại một cột chỉ sống trên trang danh
 * sách, cộng một ngăn kéo để gọi nó về — mà ngăn kéo ấy chỉ được cấp luật phủ
 * đè ở `max-width: 900px`, nên trên desktop nó mở ra thành cột thường trực bóp
 * sân khấu, không nền mờ, không bấm-ra-ngoài-để-đóng.
 *
 * Hàng ngang bỏ cả hai trạng thái đó: luôn hiện, ở mọi trang, kể cả trong xưởng
 * 3D. Nên «đường ra của xưởng» hết cần chip «Menu» riêng, và sân khấu lấy trọn
 * bề rộng mà không phải nhớ tắt cái gì. Về lại đúng `DESIGN_BRIEF §2`.
 *
 * M18-UI — NHIỀU PHIÊN ĐÃ GỠ. Mỗi lúc đúng một mô phỏng: mở bài khác là THAY
 * bài đang xem, và bài cũ nằm lại trong Lịch sử (mở lại 0 gọi AI). Dải tab
 * phiên cùng bộ máy `sessions`/`switchSession` đã xoá theo.
 */

export default function App() {
  const view = useAppStore((s) => s.view);
  const setView = useAppStore((s) => s.setView);
  const active = useAppStore((s) => s.active);
  const workspaceTabs = useAppStore((s) => s.workspaceTabs);
  const activeTabId = useAppStore((s) => s.activeTabId);
  const navHistoryMode = useAppStore((s) => s.navHistoryMode);
  const activeSampleId = useAppStore((s) => s.activeSampleId);
  const activeHistoryId = useAppStore((s) => s.activeHistoryId);
  const activeShareId = useAppStore((s) => s.activeShareId);
  const sharedViewerStatus = useAppStore((s) => s.sharedViewerStatus);
  const routeFailure = useAppStore((s) => s.routeFailure);
  const hasInAppNavigation = useAppStore((s) => s.hasInAppNavigation);
  const syncLocationRoute = useAppStore((s) => s.syncLocationRoute);
  const hydrateWorkspaceSession = useAppStore((s) => s.hydrateWorkspaceSession);
  const escapeFromError = useAppStore((s) => s.escapeFromError);
  const openLibrary = useAppStore((s) => s.openLibrary);
  const rightOpen = useAppStore((s) => s.rightOpen);
  const toggleRight = useAppStore((s) => s.toggleRight);
  const goHome = useAppStore((s) => s.goHome);
  const openAccountModal = useAppStore((s) => s.openAccountModal);
  const guestEnteredApp = useAppStore((s) => s.guestEnteredApp);
  const leftRailMobileOpen = useAppStore((s) => s.leftRailMobileOpen);
  const accountModalOpen = useAppStore((s) => s.accountModalOpen);
  const loadingSampleId = useAppStore((s) => s.loadingSampleId);
  const pendingSavedTabRehydrate = useAppStore((s) => s.pendingSavedTabRehydrate);
  const pendingHistoryRoute = useAppStore((s) => s.pendingHistoryRoute);
  const libraryTabOpen = useAppStore((s) => s.libraryTabOpen);
  const libraryUiState = useAppStore((s) => s.libraryUiState);

  const user = useAuthStore((s) => s.user);
  const authResolved = useAuthStore((s) => s.resolved);
  const isPopStateSyncRef = useRef(false);
  const hasHydratedLocationRef = useRef(false);
  const prevBroadcastUserIdRef = useRef<number | null | undefined>(undefined);
  const prevSessionUserIdRef = useRef<number | null | undefined>(undefined);
  const lastLibraryFocusSyncRef = useRef(0);
  const prevViewForAuthRef = useRef(view);
  const lastNonAuthDestRef = useRef<{
    kind: "home" | "workspace" | "library" | "sample" | "shared";
    sampleId?: string;
    shareId?: string;
    preferActive?: boolean;
    libraryTab?: "samples" | "saved";
    activeTabId?: string;
  } | null>(null);
  const [crashedResetKey, setCrashedResetKey] = useState<string | null>(null);
  const [crashedIsChunkError, setCrashedIsChunkError] = useState(false);
  const [guestHeaderMenuOpen, setGuestHeaderMenuOpen] = useState(false);
  const guestHeaderRef = useRef<HTMLDivElement | null>(null);

  useEffect(() => {
    setGuestHeaderMenuOpen(false);
  }, [user, view]);

  useEffect(() => {
    if (!guestHeaderMenuOpen || typeof window === "undefined") return;
    const onPointerDown = (e: Event) => {
      if (guestHeaderRef.current && !guestHeaderRef.current.contains(e.target as Node)) {
        setGuestHeaderMenuOpen(false);
      }
    };
    const onKeyDown = (e: KeyboardEvent) => {
      if (e.key === "Escape") {
        setGuestHeaderMenuOpen(false);
      }
    };
    window.addEventListener("pointerdown", onPointerDown);
    window.addEventListener("keydown", onKeyDown);
    return () => {
      window.removeEventListener("pointerdown", onPointerDown);
      window.removeEventListener("keydown", onKeyDown);
    };
  }, [guestHeaderMenuOpen]);

  useEffect(() => {
    if (typeof window === "undefined" || !authResolved) return;
    const nextUserId = user?.id ?? null;
    try {
      if (user) {
        window.sessionStorage.setItem("axo_auth_session_hint", "1");
      } else {
        window.sessionStorage.removeItem("axo_auth_session_hint");
      }
    } catch {
      /* bỏ qua nếu trình duyệt chặn sessionStorage */
    }

    if (prevBroadcastUserIdRef.current === undefined) {
      prevBroadcastUserIdRef.current = nextUserId;
      return;
    }
    if (prevBroadcastUserIdRef.current === nextUserId) {
      return;
    }
    prevBroadcastUserIdRef.current = nextUserId;
    const payload = JSON.stringify({ userId: nextUserId, ts: Date.now() });
    try {
      window.localStorage.setItem(AUTH_SYNC_STORAGE_KEY, payload);
    } catch {
      /* bỏ qua nếu trình duyệt chặn localStorage */
    }
    try {
      if (typeof BroadcastChannel !== "undefined") {
        const ch = new BroadcastChannel(AUTH_SYNC_CHANNEL);
        ch.postMessage({ userId: nextUserId, ts: Date.now() });
        ch.close();
      }
    } catch {
      /* bỏ qua nếu môi trường không hỗ trợ BroadcastChannel */
    }
  }, [authResolved, user]);

  /* Hỏi máy chủ và giữ phiên đồng bộ xuyên tab + xuyên view giữa Landing và Workspace:
     cookie httpOnly nên JS không tự đọc trực tiếp được. */
  useEffect(() => {
    void reconcileAuthSession(true);
    if (typeof window === "undefined") return;

    let lastAuthFocusSyncAt = 0;
    const handleFocusOrVisibility = () => {
      if (typeof document !== "undefined" && document.visibilityState === "hidden") return;
      const now = Date.now();
      if (now - lastAuthFocusSyncAt >= 15_000) {
        lastAuthFocusSyncAt = now;
        void reconcileAuthSession();
      }
      if (useAuthStore.getState().user !== null) {
        if (now - lastLibraryFocusSyncRef.current >= 15_000) {
          lastLibraryFocusSyncRef.current = now;
          void usePersonalLibraryStore.getState().fetchSavedLibrary({ silent: true });
        }
      }
    };
    const handleStorageSync = (e: StorageEvent) => {
      if (e.key === CLIENT_STATE_OWNER_KEY) {
        void reconcileAuthSession(true);
        return;
      }
      if (e.key !== AUTH_SYNC_STORAGE_KEY || !e.newValue) return;
      try {
        const parsed = JSON.parse(e.newValue) as { userId?: number | null };
        const curUserId = useAuthStore.getState().user?.id ?? null;
        if ((parsed.userId ?? null) !== curUserId) {
          void reconcileAuthSession(true);
        }
      } catch {
        void reconcileAuthSession(true);
      }
    };

    let bc: BroadcastChannel | null = null;
    try {
      if (typeof BroadcastChannel !== "undefined") {
        bc = new BroadcastChannel(AUTH_SYNC_CHANNEL);
        bc.onmessage = (ev: MessageEvent<{ userId?: number | null }>) => {
          const curUserId = useAuthStore.getState().user?.id ?? null;
          if ((ev.data?.userId ?? null) !== curUserId) {
            void reconcileAuthSession(true);
          }
        };
      }
    } catch {
      bc = null;
    }

    let popStateResetTimer: number | null = null;
    const applyBrowserLocation = (ev?: Event) => {
      const fromPopState = ev?.type === "popstate";
      isPopStateSyncRef.current = true;
      if (popStateResetTimer !== null) {
        window.clearTimeout(popStateResetTimer);
      }
      try {
        syncLocationRoute(
          window.location.pathname,
          window.location.hash,
          window.location.search,
          { fromPopState },
        );
        const popState = (
          (ev as PopStateEvent | undefined)?.state ?? window.history?.state
        ) as
          | { axoView?: string; axoTabId?: string | null; tabId?: string | null }
          | null
          | undefined;
        const requestedTabId = popState?.axoTabId ?? popState?.tabId ?? null;
        if (popState?.axoView === "workspace" && requestedTabId) {
          const cur = useAppStore.getState();
          const matchingTab = cur.workspaceTabs.find((t) => t.id === requestedTabId);
          if (matchingTab && (cur.view !== "workspace" || cur.activeTabId !== matchingTab.id)) {
            if (matchingTab.kind === "draft") {
              useAppStore.setState({
                view: "workspace",
                activeTabId: matchingTab.id,
                problemText: matchingTab.draftText ?? cur.problemText,
                routeFailure: null,
                navHistoryMode: fromPopState ? "none" : "replace",
              });
            } else {
              useAppStore.setState({
                view: "workspace",
                activeTabId: matchingTab.id,
                active: matchingTab.active ?? cur.active,
                activeSampleId: matchingTab.sampleId,
                activeHistoryId: matchingTab.historyId,
                routeFailure: null,
                navHistoryMode: fromPopState ? "none" : "replace",
              });
            }
          }
        }
        const st = useAppStore.getState();
        if (
          !fromPopState &&
          st.routeFailure === null &&
          st.pendingSavedTabRehydrate === null &&
          st.pendingHistoryRoute === null &&
          typeof window.history?.replaceState === "function"
        ) {
          const curPath =
            window.location.pathname.length > 1 && window.location.pathname.endsWith("/")
              ? window.location.pathname.replace(/\/+$/, "")
              : window.location.pathname || "/";
          if (st.view === "workspace") {
            const isDraftActive =
              st.activeTabId === "tab-draft-new" &&
              st.workspaceTabs.some((t) => t.id === "tab-draft-new");
            const canonicalTarget = isDraftActive
              ? "/workspace"
              : canonicalPathForView(st.view, st.activeSampleId ?? st.activeHistoryId);
            if (
              curPath !== canonicalTarget ||
              (window.history.state as { axoTabId?: string | null } | null)?.axoTabId !== st.activeTabId
            ) {
              try {
                window.history.replaceState(
                  {
                    axoView: st.view,
                    axoTabId: st.activeTabId,
                    tabId: st.activeTabId,
                    sampleId: isDraftActive ? null : st.activeSampleId,
                    historyId: isDraftActive ? null : st.activeHistoryId,
                  },
                  "",
                  canonicalTarget,
                );
              } catch {
                /* bỏ qua nếu môi trường kiểm thử chặn replaceState */
              }
            }
          } else if (
            st.view === "library" &&
            curPath === "/library" &&
            (window.history.state as { axoTabId?: string | null } | null)?.axoTabId !== LIBRARY_TAB_ID
          ) {
            try {
              window.history.replaceState(
                {
                  axoView: "library",
                  axoTabId: LIBRARY_TAB_ID,
                  tabId: LIBRARY_TAB_ID,
                  sampleId: null,
                  historyId: null,
                },
                "",
                "/library",
              );
            } catch {
              /* bỏ qua nếu môi trường kiểm thử chặn replaceState */
            }
          } else if (st.view === "landing") {
            canonicalizeLandingLocation(curPath);
          }
        }
      } finally {
        popStateResetTimer = window.setTimeout(() => {
          isPopStateSyncRef.current = false;
          popStateResetTimer = null;
        }, 0);
      }
    };
    if (!hasHydratedLocationRef.current) {
      hasHydratedLocationRef.current = true;
      const bootOwner = readClientStateOwner();
      const deferPrivateBoot =
        !useAuthStore.getState().resolved &&
        (isUserOwnerToken(bootOwner) || bootOwner === "__corrupted__");
      if (!deferPrivateBoot) {
        hydrateWorkspaceSession();
      }
      if (
        window.location.pathname !== "/" ||
        window.location.hash === "#admin" ||
        window.location.hash === "#reset" ||
        new URLSearchParams(window.location.search).has("reset_token")
      ) {
        applyBrowserLocation();
      }
      if (!deferPrivateBoot) {
        restoreSavedDraftIfEmpty();
      }
    }
    window.addEventListener("hashchange", applyBrowserLocation);
    window.addEventListener("popstate", applyBrowserLocation);
    window.addEventListener("focus", handleFocusOrVisibility);
    window.addEventListener("storage", handleStorageSync);
    if (typeof document !== "undefined") {
      document.addEventListener("visibilitychange", handleFocusOrVisibility);
    }
    return () => {
      if (popStateResetTimer !== null) {
        window.clearTimeout(popStateResetTimer);
      }
      isPopStateSyncRef.current = false;
      window.removeEventListener("hashchange", applyBrowserLocation);
      window.removeEventListener("popstate", applyBrowserLocation);
      window.removeEventListener("focus", handleFocusOrVisibility);
      window.removeEventListener("storage", handleStorageSync);
      if (typeof document !== "undefined") {
        document.removeEventListener("visibilitychange", handleFocusOrVisibility);
      }
      if (bc) {
        bc.close();
      }
    };
  }, [syncLocationRoute, hydrateWorkspaceSession]);

  useEffect(() => {
    if (view === "library") {
      lastNonAuthDestRef.current = {
        kind: "library",
        libraryTab: libraryUiState.activeTab,
      };
    } else if (view === "shared" && activeShareId) {
      lastNonAuthDestRef.current = { kind: "shared", shareId: activeShareId };
    } else if (view === "workspace") {
      if (activeSampleId) {
        lastNonAuthDestRef.current = {
          kind: "sample",
          sampleId: activeSampleId,
          ...(activeTabId ? { activeTabId } : {}),
        };
      } else {
        lastNonAuthDestRef.current = {
          kind: "workspace",
          preferActive: true,
          ...(activeTabId ? { activeTabId } : {}),
        };
      }
    } else if (view === "home" && (guestEnteredApp || Boolean(user))) {
      lastNonAuthDestRef.current = { kind: "home" };
    }
  }, [view, activeShareId, activeSampleId, activeTabId, libraryUiState.activeTab, active, guestEnteredApp, user]);

  useEffect(() => {
    if (authResolved && user) {
      void usePersonalLibraryStore.getState().fetchSavedLibrary({ silent: true });
    }
  }, [authResolved, user?.id]);

  useEffect(() => {
    if (!authResolved || !pendingSavedTabRehydrate) return;
    const req = pendingSavedTabRehydrate;
    if (useAppStore.getState().view !== "workspace") {
      useAppStore.getState().setPendingSavedTabRehydrate(null);
      return;
    }
    if (!user) {
      const cur = useAppStore.getState();
      cur.setPendingSavedTabRehydrate(null);
      if (cur.view === "workspace" && !cur.active) {
        useAppStore.setState({
          routeFailure: {
            kind: "not_found",
            requestedPath: typeof window !== "undefined" ? window.location.pathname : null,
          },
        });
      }
      return;
    }
    let cancelled = false;
    const startUserId = user.id;
    void usePersonalLibraryStore
      .getState()
      .openSavedSimulation(req.savedItemId)
      .then((out) => {
        if (cancelled) return;
        const cur = useAppStore.getState();
        cur.setPendingSavedTabRehydrate(null);
        if ((useAuthStore.getState().user?.id ?? null) !== startUserId) return;
        if (cur.view !== "workspace") return;
        if (out.ok && out.status === "personal_history" && out.historyItem) {
          const h = out.historyItem;
          const inVisibleHistory = historyStore.list().some((x) => x.id === h.id);
          cur.loadEnvelope(
            h.envelope as unknown as SimulationEnvelope,
            undefined,
            h.originalInput ?? undefined,
            h.id,
            {
              skipHistoryRecord: !inVisibleHistory,
              savedItemId: req.savedItemId,
              initialStepIndex: typeof h.lastCursor === "number" ? h.lastCursor : null,
              historyMode: "replace",
            },
          );
          return;
        }
        if (cur.view === "workspace" && !cur.active) {
          const kind =
            !out.ok && out.status === "error"
              ? "network_failure"
              : "not_found";
          useAppStore.setState({
            routeFailure: {
              kind,
              requestedPath: typeof window !== "undefined" ? window.location.pathname : null,
            },
          });
        }
      })
      .catch(() => {
        if (cancelled) return;
        const cur = useAppStore.getState();
        cur.setPendingSavedTabRehydrate(null);
        if ((useAuthStore.getState().user?.id ?? null) !== startUserId) return;
        if (cur.view === "workspace" && !cur.active) {
          useAppStore.setState({
            routeFailure: {
              kind: "network_failure",
              requestedPath: typeof window !== "undefined" ? window.location.pathname : null,
            },
          });
        }
      });
    return () => {
      cancelled = true;
    };
  }, [authResolved, user?.id, pendingSavedTabRehydrate]);

  useEffect(() => {
    const AUTH_FLOW_VIEWS = new Set(["login", "register", "forgot", "reset", "verify", "activate"]);
    const prevView = prevViewForAuthRef.current;
    prevViewForAuthRef.current = view;
    if ((view === "login" || view === "register") && prevView !== view) {
      if (!peekIntendedDestination() && lastNonAuthDestRef.current) {
        saveIntendedDestination(lastNonAuthDestRef.current);
      }
    }
    if (
      AUTH_FLOW_VIEWS.has(prevView) &&
      !AUTH_FLOW_VIEWS.has(view) &&
      !useAuthStore.getState().user
    ) {
      clearIntendedDestination();
      usePersonalLibraryStore.getState().setPendingAuthSave(null);
      useAppStore.getState().setPendingOpenShareDialog(false);
    }
    if (!authResolved || prevView === view) return;
    if (prevView === "landing" || view === "landing") {
      void reconcileAuthSession();
    }
  }, [view, authResolved]);

  useEffect(() => {
    const curUserId = user?.id ?? null;
    if (prevSessionUserIdRef.current === undefined) {
      prevSessionUserIdRef.current = curUserId;
      return;
    }
    const prevUserId = prevSessionUserIdRef.current;
    prevSessionUserIdRef.current = curUserId;

    if (prevUserId === null && user !== null) {
      void executePostAuthRestorationAndPendingSave(user, {
        fromSessionBootstrap: true,
      });
    } else if (prevUserId !== null && user !== null && prevUserId !== user.id) {
      clearIntendedDestination();
      usePersonalLibraryStore.getState().resetLibraryState();
      const liveView = useAppStore.getState().view;
      if (liveView === "login" || liveView === "register" || user.mustChangePassword) {
        void executePostAuthRestorationAndPendingSave(user);
      }
    } else if (prevUserId !== null && user === null) {
      clearIntendedDestination();
      usePersonalLibraryStore.getState().resetLibraryState();
      const liveView = useAppStore.getState().view;
      if (liveView === "admin" || liveView === "account" || liveView === "history") {
        useAppStore.getState().enterGuestWorkspaceAfterLogout();
      } else if (liveView === "home" || liveView === "workspace") {
        useAppStore.getState().enterGuestWorkspaceAfterLogout();
      } else if (liveView === "library") {
        // Keep user on public Library while wiping any authenticated private state/history.
        const currentTab = useAppStore.getState().libraryUiState.activeTab;
        useAppStore.getState().enterGuestWorkspaceAfterLogout();
        useAppStore.getState().openLibrary();
        useAppStore.getState().setLibraryUiState({ activeTab: currentTab });
      }
    }
  }, [user, view, setView]);

  // §D2 — Người dùng đã đăng nhập truy cập /login hoặc /register được điều hướng hợp lý về Workspace (/app hoặc /admin);
  // khách chưa đăng nhập truy cập /account được chuyển tới /login.
  useEffect(() => {
    if (!authResolved) return;
    const liveView = useAppStore.getState().view;
    if (!user) {
      if (liveView === "account") {
        saveIntendedDestination({ kind: "home", originUserId: null });
        setView("login");
      }
      return;
    }
    if (user.mustChangePassword) {
      if (liveView !== "reset") {
        setView("reset");
      }
      return;
    }
    if (liveView !== "login" && liveView !== "register") return;
    void executePostAuthRestorationAndPendingSave(user);
  }, [authResolved, user, view, setView]);

  useEffect(() => {
    if (view !== "history") return;
    if (typeof window !== "undefined" && window.innerWidth < 768) {
      useAppStore.getState().setLeftRailMobileOpen(true);
    }
  }, [view]);

  useEffect(() => {
    if (typeof window === "undefined" || typeof window.history?.pushState !== "function") return;
    if (
      isPopStateSyncRef.current ||
      navHistoryMode === "none" ||
      pendingHistoryRoute !== null ||
      pendingSavedTabRehydrate !== null
    ) {
      return;
    }
    if (view === "not_found" || routeFailure !== null) return;
    if (view === "reset" && new URLSearchParams(window.location.search).has("reset_token")) return;
    if ((view === "activate" || view === "verify") && new URLSearchParams(window.location.search).has("token")) return;
    if (view === "admin" && window.location.hash === "#admin") return;
    const isDraftActive =
      view === "workspace" &&
      activeTabId === "tab-draft-new" &&
      workspaceTabs.some((t) => t.id === "tab-draft-new");
    const currentPath =
      window.location.pathname.length > 1 && window.location.pathname.endsWith("/")
        ? window.location.pathname.replace(/\/+$/, "")
        : window.location.pathname || "/";
    const targetPath = isDraftActive
      ? "/workspace"
      : view === "home" && (Boolean(user) || guestEnteredApp || currentPath === "/app")
        ? "/app"
        : canonicalPathForView(
            view,
            view === "shared" ? activeShareId : (activeSampleId ?? activeHistoryId),
          );
    const resolvedAxoTabId =
      view === "library"
        ? LIBRARY_TAB_ID
        : view === "workspace"
          ? activeTabId
          : null;
    const prevHistoryState = window.history.state as
      | { axoView?: string; axoTabId?: string | null }
      | null
      | undefined;
    const sameWorkspaceTabRoute =
      view === "workspace" &&
      targetPath === "/workspace" &&
      prevHistoryState?.axoView === "workspace" &&
      Boolean(prevHistoryState?.axoTabId) &&
      prevHistoryState?.axoTabId !== resolvedAxoTabId;
    const effectiveView = useAppStore.getState().view;
    if (effectiveView !== view) return;
    if (
      effectiveView === "landing" &&
      (currentPath === "/gioi-thieu" ||
        currentPath === "/" ||
        currentPath === "/about" ||
        currentPath === "/landing" ||
        currentPath === "/welcome" ||
        currentPath === "/intro")
    ) {
      canonicalizeLandingLocation(currentPath);
      return;
    }
    const historyState = {
      axoView: view,
      axoTabId: resolvedAxoTabId,
      tabId: activeTabId,
      sampleId: isDraftActive ? null : activeSampleId,
      historyId: isDraftActive ? null : activeHistoryId,
    };
    try {
      if (currentPath === targetPath && !sameWorkspaceTabRoute) {
        // Bài tải theo nhu cầu đổi địa chỉ TRƯỚC, đổi tab SAU: mục lịch sử còn giữ id tab cũ, và F5 tin
        // id ấy hơn địa chỉ. Sửa tại chỗ — không thêm mục, không đụng địa chỉ.
        if (view === "workspace" && activeTabId && prevHistoryState?.axoTabId !== activeTabId) {
          window.history.replaceState(historyState, "");
        }
        return;
      }
      if (navHistoryMode === "replace" && typeof window.history?.replaceState === "function") {
        window.history.replaceState(historyState, "", targetPath);
      } else {
        window.history.pushState(historyState, "", targetPath);
      }
    } catch {
      /* bỏ qua nếu môi trường kiểm thử chặn pushState */
    }
  }, [view, activeTabId, workspaceTabs, activeSampleId, activeHistoryId, activeShareId, routeFailure, navHistoryMode, guestEnteredApp, user, pendingHistoryRoute, pendingSavedTabRehydrate]);

  const inWorkspace =
    view === "workspace" &&
    !((loadingSampleId !== null || pendingHistoryRoute !== null || pendingSavedTabRehydrate !== null) && active === null) &&
    routeFailure === null;
  const isDraftWorkspaceTab =
    inWorkspace && activeTabId === "tab-draft-new" && workspaceTabs.some((t) => t.id === "tab-draft-new");
  const browserPathname =
    typeof window !== "undefined" ? window.location.pathname || "/" : "";
  const normalizedBrowserPath =
    browserPathname.length > 1 && browserPathname.endsWith("/")
      ? browserPathname.replace(/\/+$/, "")
      : browserPathname;
  const initialPreHydrationRoute =
    !hasHydratedLocationRef.current &&
    !hasInAppNavigation &&
    view === "home" &&
    typeof window !== "undefined"
      ? resolveLocationRoute(
          window.location.pathname || "/",
          window.location.hash || "",
          window.location.search || "",
        )
      : null;
  const initialPreHydrationAuthView =
    initialPreHydrationRoute?.kind === "view" &&
    (initialPreHydrationRoute.view === "login" ||
      initialPreHydrationRoute.view === "register" ||
      initialPreHydrationRoute.view === "forgot" ||
      initialPreHydrationRoute.view === "reset" ||
      initialPreHydrationRoute.view === "verify" ||
      initialPreHydrationRoute.view === "activate")
      ? initialPreHydrationRoute.view
      : null;
  const effectiveAuthView =
    view === "login" || view === "register" || view === "forgot" || view === "reset" || view === "verify" || view === "activate"
      ? view
      : initialPreHydrationAuthView;
  const isAuthPage = effectiveAuthView !== null;
  const isAdminPage =
    view === "admin" ||
    (initialPreHydrationRoute?.kind === "view" && initialPreHydrationRoute.view === "admin");
  const isExplicitAppPath =
    normalizedBrowserPath === "/app" || normalizedBrowserPath === "/home";
  const isLandingPathname =
    normalizedBrowserPath === "/about" ||
    normalizedBrowserPath === "/gioi-thieu" ||
    normalizedBrowserPath === "/welcome" ||
    normalizedBrowserPath === "/intro" ||
    normalizedBrowserPath === "/landing";
  const isInitialLandingPathname =
    !hasHydratedLocationRef.current &&
    !hasInAppNavigation &&
    view === "home" &&
    isLandingPathname;
  const hasSessionHint =
    typeof window !== "undefined" &&
    (() => {
      try {
        return window.sessionStorage.getItem("axo_auth_session_hint") === "1";
      } catch {
        return false;
      }
    })();
  const isGuestLandingOnHome =
    view === "home" &&
    !user &&
    !guestEnteredApp &&
    !isExplicitAppPath &&
    initialPreHydrationRoute?.kind !== "shared_snapshot" &&
    (authResolved || (typeof window !== "undefined" && browserPathname === "/" && !hasSessionHint));
  const isLandingPage = view === "landing" || isGuestLandingOnHome || isInitialLandingPathname;
  const isStandaloneShell = isAuthPage || isAdminPage || isLandingPage;

  useEffect(() => {
    applyDocumentSeoMetadata(
      resolveDocumentSeoMetadata({
        view,
        isLandingPage,
        activeSampleId,
        loadingSampleId,
        isDraftWorkspaceTab,
        routeFailure,
        effectiveAuthView,
        isAdminPage,
      }),
    );
  }, [
    view,
    isLandingPage,
    activeSampleId,
    loadingSampleId,
    isDraftWorkspaceTab,
    routeFailure,
    effectiveAuthView,
    isAdminPage,
  ]);
  const mainResetKey = `${view}|${activeShareId ?? ""}|${activeTabId ?? ""}|${activeHistoryId ?? activeSampleId ?? ""}|${active?.envelope?.simulation_id ?? ""}|${active?.envelope?.title ?? ""}`;
  const activeCrashedResetKey = reconcileCrashedResetKey(crashedResetKey, mainResetKey);
  useEffect(() => {
    if (crashedResetKey !== null && crashedResetKey !== mainResetKey) {
      setCrashedResetKey(null);
    }
  }, [crashedResetKey, mainResetKey]);
  const mainBoundaryCrashed = activeCrashedResetKey !== null;

  const safeScene3d = inWorkspace && active
    ? (() => {
        try {
          return (recoverCachedCatalogScene3D(active.envelope) as { scene3d?: unknown })?.scene3d;
        } catch {
          return null;
        }
      })()
    : null;

  useEffect(() => {
    if (view === "workspace" && loadingSampleId) {
      void LazySimulationWorkspace.preload().catch(() => {});
    }
  }, [view, loadingSampleId]);

  useEffect(() => {
    if (view === "shared" || initialPreHydrationRoute?.kind === "shared_snapshot") {
      void LazySharedSimulationView.preload().catch(() => {});
    }
  }, [view, initialPreHydrationRoute]);

  useEffect(() => {
    if (!inWorkspace || !active) return;
    const rawScene = (active.envelope as { scene3d?: unknown }).scene3d;
    if (rawScene !== undefined && rawScene !== null) return;
    if ((safeScene3d ?? null) !== null) return;
    let cancelled = false;
    void recoverCatalogScene3DAsync(active.envelope)
      .then((recovered) => {
        if (cancelled) return;
        if ((recovered as { scene3d?: unknown }).scene3d != null) {
          const cur = useAppStore.getState();
          if (cur.active?.envelope === active.envelope) {
            const inVisibleHistory = Boolean(
              cur.activeHistoryId && historyStore.list().some((x) => x.id === cur.activeHistoryId),
            );
            cur.loadEnvelope(
              recovered,
              cur.activeSampleId ?? undefined,
              cur.active.problemStatement ?? undefined,
              cur.activeHistoryId ?? undefined,
              {
                skipHistoryRecord: Boolean(cur.activeHistoryId && !cur.activeSampleId && !inVisibleHistory),
                historyMode: "replace",
              },
            );
          }
        }
      })
      .catch(() => {});
    return () => {
      cancelled = true;
    };
  }, [inWorkspace, active, safeScene3d]);
  const isGeometryDomainWorkspace = Boolean(
    inWorkspace && (active?.envelope?.domain === "geometry" || isDraftWorkspaceTab),
  );
  const isSharedCanvasFirst = view === "shared" && sharedViewerStatus === "ready";
  const canvasFirst =
    inWorkspace && hopLeScene3D(safeScene3d)
      ? !mainBoundaryCrashed
      : (isGeometryDomainWorkspace || isSharedCanvasFirst || (inWorkspace && isDraftWorkspaceTab)) && !mainBoundaryCrashed;
  const adaptiveStateRef = useRef<AdaptiveHeaderState | undefined>(undefined);

  useEffect(() => {
    adaptiveStateRef.current = undefined;
    if (typeof window === "undefined" || typeof document === "undefined") return;
    if (canvasFirst || inWorkspace || isStandaloneShell) {
      const el = document.querySelector<HTMLElement>("header.nav-bar");
      if (el) {
        el.classList.remove("is-scrolled");
        delete el.dataset.headerState;
      }
      return;
    }

    let rafId = 0;
    const syncHeader = () => {
      rafId = 0;
      const el = document.querySelector<HTMLElement>("header.nav-bar");
      if (!el) return;
      const next = computeAdaptiveHeaderState(adaptiveStateRef.current, window.scrollY);
      adaptiveStateRef.current = next;
      el.classList.toggle("is-scrolled", next.isScrolled);
      el.dataset.headerState = next.isScrolled ? "scrolled" : "top";
    };

    const scheduleSync = () => {
      if (rafId !== 0) return;
      rafId = window.requestAnimationFrame(syncHeader);
    };

    syncHeader();
    window.addEventListener("scroll", scheduleSync, { passive: true });
    window.addEventListener("resize", scheduleSync, { passive: true });
    return () => {
      if (rafId !== 0) window.cancelAnimationFrame(rafId);
      window.removeEventListener("scroll", scheduleSync);
      window.removeEventListener("resize", scheduleSync);
    };
  }, [canvasFirst, inWorkspace, isStandaloneShell, view]);
  /* W-UI · XƯỞNG 3D LẤY BỀ RỘNG MÀN HÌNH.
     Lưới shell được đặt cho các cơ chế 2D: cột nội dung `auto` với sàn bằng
     chính sách khay, nên một xưởng 3D — vốn không có bề rộng nội tại — co về
     đúng cái sàn ấy và nằm giữa hai khoảng trắng lớn. Đo được ở 1600×900:
     khung 3D 606px trên 1600px khả dụng.
     Cùng vị ngữ `canvasFirst` (dẫn từ `scene3d` có thật, không từ chế độ khai),
     nên vỏ và ruột không thể lệch nhau. */
  const layoutClass = `app-layout${rightOpen ? "" : " right-closed"}`
    + (canvasFirst ? " la-canh-3d" : "");

  const page =
    routeFailure?.kind === "network_failure" || routeFailure?.kind === "unsupported_simulation" ? (
      <AxoErrorExperience
        kind={routeFailure.kind}
        requestedPath={routeFailure.requestedPath ?? null}
        hasBackHistory={hasInAppNavigation}
        onBack={() => escapeFromError()}
        onGoHome={() => goHome()}
        onOpenLibrary={() => openLibrary()}
        onSecondaryRetry={
          routeFailure.kind === "network_failure"
            ? () => {
                if (user !== null && useAppStore.getState().serverHistorySyncState === "error") {
                  retryServerHistorySync();
                }
                useAppStore.setState({ routeFailure: null });
                const targetPath =
                  routeFailure.requestedPath ??
                  (typeof window !== "undefined" ? window.location.pathname : "/");
                if (typeof window !== "undefined") {
                  syncLocationRoute(targetPath, window.location.hash, window.location.search);
                } else {
                  syncLocationRoute(targetPath);
                }
              }
            : undefined
        }
      />
    )
    : view === "not_found" ? (
      <AxoErrorExperience
        kind="not_found"
        requestedPath={routeFailure?.requestedPath ?? null}
        hasBackHistory={hasInAppNavigation}
        onBack={() => escapeFromError()}
        onGoHome={() => goHome()}
        onOpenLibrary={() => openLibrary()}
      />
    )
    : effectiveAuthView !== null ? <LazyAuthPageView key={effectiveAuthView} mode={effectiveAuthView} />
    : isAdminPage ? <LazyAdminWorkspaceView />
    : isLandingPage ? <LandingView />
    : view === "home" && initialPreHydrationRoute?.kind === "shared_snapshot" ? (
      <RouteLoadingFallback label="Đang tải mô phỏng chia sẻ…" />
    )
    : view === "shared" ? <LazySharedSimulationView />
    : view === "history" ? (
      <>
        <div className="ws-home-mobile-tabbar">
          <LazyWorkspaceTabBar fallbackTitle="Bài toán mới" />
        </div>
        <LazyHomeView />
      </>
    )
    : view === "library" ? (
      <ErrorBoundary
        mien="library"
        resetKey={`library|${user?.id ?? "guest"}`}
        autoRetryMax={1}
        recoveringIndicatorDelayMs={260}
        onBeforeRetry={resetFailedLazyChunks}
        fallback={(thuLai, { canRetry, isAutoRetrying, showRecoveringIndicator }) => (
          <>
            {libraryTabOpen ? (
              <ErrorBoundary mien="library-tabbar" fallback={() => null}>
                <Suspense fallback={null}>
                  <LazyWorkspaceTabBar fallbackTitle="Thư viện mô phỏng" />
                </Suspense>
              </ErrorBoundary>
            ) : null}
            <LibraryErrorState
              isAutoRetrying={isAutoRetrying}
              showRecoveringIndicator={showRecoveringIndicator}
              onRetry={() => {
                resetFailedLazyChunks();
                if (canRetry) {
                  thuLai();
                  return;
                }
                window.location.reload();
              }}
            />
          </>
        )}
      >
        <LazyLibraryView />
      </ErrorBoundary>
    )
    : view === "workspace" && (loadingSampleId || pendingHistoryRoute || pendingSavedTabRehydrate) ? <RouteLoadingFallback label="Đang tải mô phỏng hình học 3D..." />
    : view === "account" && user ? (
      <section className="page-stack" aria-label="Cài đặt tài khoản">
        <div className="page-card account-overview-card">
          <div className="account-overview-head">
            <h1 className="home-section-title">Tài khoản cá nhân</h1>
            <span className={`role-chip ${user.role}`}>
              {user.role === "admin"
                ? "Quản trị viên"
                : user.role === "teacher"
                  ? "Giáo viên"
                  : "Học sinh"}
            </span>
          </div>
          <dl className="account-overview-meta">
            <div>
              <dt>Họ và tên</dt>
              <dd>{user.displayName}</dd>
            </div>
            <div>
              <dt>Email</dt>
              <dd>{user.email}</dd>
            </div>
          </dl>
          <div className="lib-empty-actions">
            <button
              type="button"
              className="btn-resume-session"
              id="btn-account-page-open-settings"
              onClick={() => openAccountModal("profile")}
            >
              Chỉnh sửa hồ sơ &amp; bảo mật
            </button>
            {user.role !== "admin" && !user.emailVerified && (
              <button
                type="button"
                className="btn-utility"
                id="btn-account-page-verify"
                onClick={() => setView("verify")}
              >
                Xác minh email
              </button>
            )}
            <button
              type="button"
              className="btn-utility"
              id="btn-account-page-go-home"
              onClick={() => goHome()}
            >
              Quay lại không gian làm việc
            </button>
          </div>
        </div>
      </section>
    )
    : (
      <>
        <div className="ws-home-mobile-tabbar">
          <LazyWorkspaceTabBar fallbackTitle="Bài toán mới" />
        </div>
        <LazyHomeView />
      </>
    );

  const routeLoadingLabel = isAdminPage
    ? "Đang tải trang quản trị..."
    : isAuthPage
      ? "Đang tải biểu mẫu tài khoản..."
      : view === "library"
        ? "Đang tải thư viện mô phỏng..."
        : "Đang tải không gian làm việc...";

  return (
    <div
      className={`app-root${user ? " is-authed" : ""}${!isStandaloneShell ? " has-left-sidebar" : ""}${leftRailMobileOpen ? " is-mobile-sidebar-open" : ""}${canvasFirst ? " la-tap-trung" : ""}${isAuthPage ? " is-auth-page" : ""}${isAdminPage ? " is-page-admin" : ""}${isLandingPage ? " is-page-landing" : ""}`}
    >
      <a
        className="axo-skip-link"
        href={isLandingPage ? "#landing-main" : "#axo-main-content"}
      >
        Chuyển đến nội dung chính
      </a>
      {!isStandaloneShell && (
        <ErrorBoundary
          mien="sidebar"
          resetKey={`${view}|${user?.id ?? "guest"}`}
          autoRetryMax={1}
          recoveringIndicatorDelayMs={260}
          onBeforeRetry={resetFailedLazyChunks}
          fallback={(thuLai, { canRetry, isAutoRetrying, showRecoveringIndicator }) => (
            <aside className="axo-left-sidebar-slot axo-local-error-slot" aria-label="Thanh điều hướng" role="alert">
              {isAutoRetrying ? (
                showRecoveringIndicator ? (
                  <p className="axo-global-error-recovering">Đang khôi phục giao diện...</p>
                ) : null
              ) : (
                <>
                  <p className="axo-global-error-desc">Không tải được thanh điều hướng.</p>
                  <button
                    type="button"
                    className="axo-global-error-btn axo-global-error-btn-secondary"
                    onClick={() => {
                      resetFailedLazyChunks();
                      if (canRetry) {
                        thuLai();
                        return;
                      }
                      window.location.reload();
                    }}
                  >
                    Thử lại
                  </button>
                </>
              )}
            </aside>
          )}
        >
          <Suspense fallback={<div className="axo-left-sidebar-slot" aria-hidden="true" />}>
            <LazyLeftSidebar />
          </Suspense>
        </ErrorBoundary>
      )}
      <div className="app-main">
        {/* W05 · CHẾ ĐỘ TẬP TRUNG: cảnh 3D lấp trang — thanh trên toàn cục (đăng nhập/đăng ký, điều hướng, «Giải
            thích» vốn không tác dụng với cảnh 3D) KHÔNG dựng. Khi ErrorBoundary bắt lỗi render, `canvasFirst`
            tắt ngay để khôi phục thanh điều hướng trên cùng bên ngoài vùng hỏng. */}
        {!canvasFirst && !isLandingPage && (
        <header className="nav-bar">
          <TopNav />

          <nav className="nav-links axo-header-right" aria-label="Tác vụ người dùng">
            {!user && (!hasSessionHint || authResolved) ? (
              <div
                ref={guestHeaderRef}
                className="header-auth-group header-guest-account-wrap"
                id="header-guest-actions"
              >
                <button
                  type="button"
                  id="btn-header-guest-account"
                  className={`header-guest-account-btn${guestHeaderMenuOpen ? " is-open" : ""}`}
                  onClick={() => setGuestHeaderMenuOpen((v) => !v)}
                  aria-label="Tài khoản — Đăng nhập hoặc Đăng ký"
                  title="Tài khoản — Đăng nhập hoặc Đăng ký"
                  aria-haspopup="menu"
                  aria-expanded={guestHeaderMenuOpen}
                  aria-controls="header-guest-popover"
                >
                  <svg
                    viewBox="0 0 20 20"
                    width="18"
                    height="18"
                    fill="none"
                    stroke="currentColor"
                    strokeWidth="1.75"
                    strokeLinecap="round"
                    strokeLinejoin="round"
                    aria-hidden="true"
                  >
                    <circle cx="10" cy="6.8" r="3.1" />
                    <path d="M4.3 16.5c1.1-2.8 3.1-4.1 5.7-4.1s4.6 1.3 5.7 4.1" />
                  </svg>
                </button>
                <div
                  id="header-guest-popover"
                  className={`header-guest-popover${guestHeaderMenuOpen ? " open" : ""}`}
                  role="menu"
                  aria-label="Tài khoản khách"
                >
                  <button
                    type="button"
                    id="btn-open-login"
                    role="menuitem"
                    className="header-guest-menu-item"
                    onClick={() => {
                      setGuestHeaderMenuOpen(false);
                      setView("login");
                    }}
                  >
                    Đăng nhập
                  </button>
                  <button
                    type="button"
                    id="btn-open-signup"
                    role="menuitem"
                    className="header-guest-menu-item"
                    onClick={() => {
                      setGuestHeaderMenuOpen(false);
                      setView("register");
                    }}
                  >
                    Đăng ký
                  </button>
                </div>
              </div>
            ) : inWorkspace && active !== null && active.envelope?.domain !== "geometry" && !mainBoundaryCrashed && (
              <>
                <button className="btn-utility" onClick={goHome}
                  title="Phân tích một đề khác (bài đang xem được lưu vào Lịch sử)">
                  + Mô phỏng mới
                </button>
                <button className={`btn-utility${rightOpen ? " is-active" : ""}`}
                  onClick={toggleRight} title="Ẩn/hiện bảng giải thích">
                  Giải thích
                  <IconPanel side="right" size={14} />
                </button>
              </>
            )}
            {user && <TopNavAccount />}
          </nav>
        </header>
        )}

        {/* ─── LƯỚI CHẶN TRONG: giữ ĐIỀU HƯỚNG khi nội dung vỡ ──────────────
            Năm miền hỏng — HOME, WORKSPACE, SCENE3D, INSPECTOR, PLAYBACK —
            đều dựng bên trong `<main>`, nên MỘT lưới ở đây phủ cả năm. Đặt
            hẹp hơn không giữ thêm được gì: với bài hình học, `AxoWorkspaceV62`
            CHÍNH LÀ cả bề mặt workspace (đề bài truyền vào trong nó), nên bọc
            riêng khung 3D vẫn mất đề bài.

            Thứ nó cứu được là **thanh điều hướng** — nằm ngoài vùng hỏng, cùng
            giao diện lỗi Axo ưu tiên nút "Quay lại" về trang hợp lệ trước đó.

            `resetKey` theo bài đang mở: mở bài khác ⇒ quên lỗi cũ. */}
        <ErrorBoundary
          mien="main"
          resetKey={`${view}|${activeShareId ?? ""}|${activeTabId ?? ""}|${activeHistoryId ?? activeSampleId ?? ""}|${active?.envelope?.simulation_id ?? ""}|${active?.envelope?.title ?? ""}`}
          autoRetryMax={1}
          recoveringIndicatorDelayMs={260}
          onBeforeRetry={resetFailedLazyChunks}
          onCatch={(err) => {
            setCrashedResetKey(mainResetKey);
            setCrashedIsChunkError(isChunkLoadError(err));
          }}
          onRecover={() => {
            setCrashedResetKey(null);
            setCrashedIsChunkError(false);
          }}
          fallback={(thuLai, { canRetry, isAutoRetrying, showRecoveringIndicator }) =>
            isAutoRetrying ? (
              <main id="axo-main-content" tabIndex={-1} className="app-single">
                {showRecoveringIndicator ? (
                  <div className="axo-local-error-slot" role="status" aria-live="polite">
                    <p className="axo-global-error-recovering">Đang khôi phục giao diện...</p>
                  </div>
                ) : null}
              </main>
            ) : (
            <main id="axo-main-content" tabIndex={-1} className="app-single">
              <AxoErrorExperience
                kind="render_failure"
                hasBackHistory={hasInAppNavigation}
                onBack={() => {
                  setCrashedResetKey(null);
                  setCrashedIsChunkError(false);
                  resetFailedLazyChunks();
                  escapeFromError();
                  thuLai();
                }}
                onGoHome={() => {
                  setCrashedResetKey(null);
                  setCrashedIsChunkError(false);
                  resetFailedLazyChunks();
                  goHome();
                  thuLai();
                }}
                onOpenLibrary={() => {
                  setCrashedResetKey(null);
                  setCrashedIsChunkError(false);
                  resetFailedLazyChunks();
                  openLibrary();
                  thuLai();
                }}
                onSecondaryRetry={
                  canRetry || crashedIsChunkError
                    ? () => {
                        setCrashedResetKey(null);
                        setCrashedIsChunkError(false);
                        resetFailedLazyChunks();
                        if (canRetry) {
                          thuLai();
                          return;
                        }
                        if (typeof window !== "undefined") {
                          window.location.reload();
                        }
                      }
                    : undefined
                }
              />
            </main>
            )
          }
        >
        <Suspense fallback={isLandingPage ? <div className="app-single is-standalone-main"><RouteLoadingFallback label={routeLoadingLabel} /></div> : <main id="axo-main-content" tabIndex={-1} className={`app-single${isStandaloneShell ? " is-standalone-main" : ""}`}><RouteLoadingFallback label={routeLoadingLabel} /></main>}>
        {inWorkspace ? (
          <main id="axo-main-content" tabIndex={-1} className={layoutClass}>
            <section className="panel-center">
              <LazySimulationWorkspace />
            </section>
            {/* W5AC — KHÔNG còn `aside.panel-right`: nội dung Giải thích nay là
                CỘT HAI bên trong thẻ (`SimulationWorkspace`), cạnh chính cơ chế
                nó giải thích. Xem lý do đo được ở chú thích trong workspace. */}
            {/* W-UI · MỘT KHAY ĐIỀU KHIỂN TRÊN MỘT MÀN HÌNH.
                `SimulationControls` là khay của đường 2D: nó lái bước trong
                store. Xưởng 3D có bộ tua riêng, lái `InteractionState` — hai
                trạng thái THẬT SỰ khác nhau, nên hiện cả hai là bày ra hai
                thanh cùng ghi chữ "Bước" mà kéo thanh dưới thì hình không đổi.
                Ảnh chụp thật bắt đúng cảnh ấy: trên ghi "Bước 7/7", dưới ghi
                "Bước 1/7".
                Ẩn khay 2D khi cảnh là 3D. Không xoá hành vi nào: đường 2D giữ
                nguyên khay của nó. */}
            {!canvasFirst && (
              <footer className="panel-controls">
                <LazySimulationControls />
              </footer>
            )}
          </main>
        ) : isLandingPage ? (
          <div className="app-single is-standalone-main">{page}</div>
        ) : (
          <main id="axo-main-content" tabIndex={-1} className={`app-single${isStandaloneShell ? " is-standalone-main" : ""}`}>{page}</main>
        )}
        </Suspense>
        </ErrorBoundary>
      </div>

      {accountModalOpen && (
        <Suspense fallback={null}>
          <LazyAccountSettingsModal />
        </Suspense>
      )}
      <ToastContainer />
      <AxoScrollbar />
    </div>
  );
}

/**
 * LƯỚI CHẶN NGOÀI — lưới cuối, và nó cố ý nghèo nàn.
 *
 * Lưới trong (quanh `<main>`) phủ năm miền nội dung. Cái này phủ phần còn lại:
 * thanh trên (`TopNav`) — những thứ mà nếu vỡ
 * thì lưới trong không với tới, và người dùng lại nhìn trang trắng.
 *
 * Vì sao KHÔNG gộp làm một: hai lưới trả lời hai câu khác nhau. Lưới trong nói
 * *"phần nội dung hỏng, giữ lấy điều hướng"*; lưới ngoài nói *"vỏ hỏng, tải
 * lại thôi"* — nó không thể giữ điều hướng, vì điều hướng chính là thứ vừa vỡ.
 *
 * Không dựng một trang lỗi lớn: một câu, một nút tải lại. Fallback càng nhiều
 * thứ thì càng nhiều thứ ném được trong chính lưới cuối.
 */
function getSafeGlobalBackTarget(): { kind: "back" | "home" } | null {
  if (typeof window === "undefined") return null;
  const currentPath = window.location.pathname || "/";
  const normalizedPath =
    currentPath.length > 1 && currentPath.endsWith("/")
      ? currentPath.slice(0, -1)
      : currentPath;
  let sameOriginReferrerDiffPath = false;
  try {
    if (typeof document !== "undefined" && document.referrer) {
      const refUrl = new URL(document.referrer, window.location.origin);
      const refPath =
        refUrl.pathname.length > 1 && refUrl.pathname.endsWith("/")
          ? refUrl.pathname.slice(0, -1)
          : refUrl.pathname || "/";
      if (refUrl.origin === window.location.origin && refPath !== normalizedPath) {
        sameOriginReferrerDiffPath = true;
      }
    }
  } catch {
    sameOriginReferrerDiffPath = false;
  }
  if ((window.history?.length ?? 0) > 1 && sameOriginReferrerDiffPath) {
    return { kind: "back" };
  }
  if (normalizedPath !== "/" && normalizedPath !== "/gioi-thieu") {
    return { kind: "home" };
  }
  return null;
}

export function LibraryErrorState({
  isAutoRetrying = false,
  showRecoveringIndicator = false,
  onRetry,
}: {
  isAutoRetrying?: boolean;
  showRecoveringIndicator?: boolean;
  onRetry: () => void;
}) {
  return (
    <div
      className="axo-local-error-slot is-library-error"
      role={isAutoRetrying ? "status" : "alert"}
      aria-live="polite"
    >
      {isAutoRetrying ? (
        showRecoveringIndicator ? (
          <p className="axo-global-error-recovering">Đang khôi phục giao diện...</p>
        ) : null
      ) : (
        <>
          <span className="axo-local-error-icon" data-illustration="axo-library-error" aria-hidden="true">
            <IconLibrary size={28} strokeWidth={1.65} />
          </span>
          <h2 className="axo-global-error-title">Không thể tải thư viện</h2>
          <p className="axo-global-error-desc">Đã xảy ra sự cố khi tải thư viện mô phỏng.</p>
          <div className="axo-global-error-actions">
            <button
              type="button"
              id="btn-library-error-retry"
              className="axo-global-error-btn axo-global-error-btn-primary"
              onClick={onRetry}
            >
              Thử lại
            </button>
          </div>
        </>
      )}
    </div>
  );
}

export function GlobalErrorState({
  canRetry,
  isAutoRetrying = false,
  showRecoveringIndicator = false,
  backTarget,
  onRetry,
  onBack,
}: {
  canRetry: boolean;
  isAutoRetrying?: boolean;
  showRecoveringIndicator?: boolean;
  backTarget?: { kind: "back" | "home" } | null;
  onRetry: () => void;
  onBack?: () => void;
}) {
  if (isAutoRetrying) {
    return (
      <div className="axo-global-error" role="status" aria-live="polite">
        {showRecoveringIndicator ? (
          <p className="axo-global-error-recovering">Đang khôi phục giao diện...</p>
        ) : null}
      </div>
    );
  }
  return (
    <div className="axo-global-error" role="alert">
      <div className="axo-global-error-inner">
        <span className="axo-global-error-icon" aria-hidden="true">
          <svg
            viewBox="0 0 24 24"
            width="24"
            height="24"
            fill="none"
            stroke="currentColor"
            strokeWidth="1.65"
            strokeLinecap="round"
            strokeLinejoin="round"
          >
            <path d="M12 3 4.5 7.25v9.5L12 21l7.5-4.25v-9.5L12 3Z" />
            <path d="M12 8.75v4.5" />
            <circle cx="12" cy="16.25" r="0.6" fill="currentColor" stroke="none" />
          </svg>
        </span>
        <h1 className="axo-global-error-title">Không thể hiển thị nội dung</h1>
        <p className="axo-global-error-desc">Đã xảy ra sự cố khi tải giao diện.</p>
        <div className="axo-global-error-actions">
          <button
            type="button"
            id="btn-global-error-retry"
            className="axo-global-error-btn axo-global-error-btn-primary"
            onClick={onRetry}
          >
            Thử lại
          </button>
          {backTarget && onBack && (
            <button
              type="button"
              id="btn-global-error-back"
              className="axo-global-error-btn axo-global-error-btn-secondary"
              onClick={onBack}
            >
              Quay lại
            </button>
          )}
        </div>
        {!canRetry && <span className="sr-only">Đã vượt quá số lần tự phục hồi</span>}
      </div>
    </div>
  );
}

export function AppRoot() {
  const [rootLocationKey, setRootLocationKey] = useState(() =>
    typeof window !== "undefined"
      ? `${window.location.pathname}${window.location.search}${window.location.hash}`
      : "/",
  );

  useEffect(() => {
    if (typeof window === "undefined") return undefined;
    const syncRootKey = () => {
      setRootLocationKey(
        `${window.location.pathname}${window.location.search}${window.location.hash}`,
      );
    };
    window.addEventListener("popstate", syncRootKey);
    return () => window.removeEventListener("popstate", syncRootKey);
  }, []);

  return (
    <ErrorBoundary
      mien="root"
      resetKey={rootLocationKey}
      autoRetryMax={1}
      recoveringIndicatorDelayMs={260}
      onBeforeRetry={resetFailedLazyChunks}
      fallback={(thuLai, { canRetry, isAutoRetrying, showRecoveringIndicator }) => {
        const backTarget = getSafeGlobalBackTarget();
        return (
          <GlobalErrorState
            canRetry={canRetry}
            isAutoRetrying={isAutoRetrying}
            showRecoveringIndicator={showRecoveringIndicator}
            backTarget={backTarget}
            onRetry={() => {
              resetFailedLazyChunks();
              if (canRetry) {
                thuLai();
                return;
              }
              window.location.reload();
            }}
            onBack={
              backTarget
                ? () => {
                    resetFailedLazyChunks();
                    if (backTarget.kind === "back") {
                      window.history.back();
                    } else {
                      window.location.assign("/");
                    }
                  }
                : undefined
            }
          />
        );
      }}
    >
      <App />
    </ErrorBoundary>
  );
}
