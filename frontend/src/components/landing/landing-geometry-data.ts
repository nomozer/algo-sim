import {
  getCachedSampleEntry,
  resolveSampleMetaByRouteToken,
} from "../../data/sample-catalog-meta";
import { useAuthStore, type AuthUser } from "../../state/auth";
import {
  AXO_INTENDED_DESTINATION_KEY,
  clearIntendedDestination,
  consumeIntendedDestination,
  intendedDestinationFromReturnPath,
  peekIntendedDestination,
  sanitizeSafeInAppReturnTarget,
  saveIntendedDestination,
  type IntendedDestination,
  type IntendedDestinationKind,
} from "../../state/auth-navigation-context";
import { historyStore } from "../../state/history";
import { normalizeSavedSourceRef, usePersonalLibraryStore } from "../../state/library";
import { useAppStore } from "../../state/store";
import { shouldPrefetchOnIntent } from "../../utils/lazy-with-retry";
import { useToastStore } from "../TopNav";

export {
  AXO_INTENDED_DESTINATION_KEY,
  clearIntendedDestination,
  consumeIntendedDestination,
  intendedDestinationFromReturnPath,
  peekIntendedDestination,
  sanitizeSafeInAppReturnTarget,
  saveIntendedDestination,
  type IntendedDestination,
  type IntendedDestinationKind,
};

export function resetIntendedDestinationForTests(): void {
  clearIntendedDestination();
}

/**
 * Restore unsent draft text persisted in historyStore so cold reloads or
 * Landing -> Login -> Workspace round-trips never drop user problem text.
 */
export function restoreSavedDraftIfEmpty(): void {
  const store = useAppStore.getState();
  if (store.problemText.trim().length > 0) return;
  const saved = historyStore.readDraftText();
  if (saved && saved.trim().length > 0) {
    store.setProblemText(saved);
  }
}

/**
 * Restore the exact task destination after successful login/register without creating
 * a redirect loop or losing draft problemText.
 */
export function applyIntendedDestination(dest: IntendedDestination, user: AuthUser | null): boolean {
  if (!user) return false;
  const store = useAppStore.getState();
  store.setGuestEnteredApp(true);

  if (dest.kind === "admin") {
    if (user.role === "admin") {
      store.setPendingOpenShareDialog(false);
      store.setView("admin");
      return true;
    }
    store.setPendingOpenShareDialog(false);
    store.goHome();
    restoreSavedDraftIfEmpty();
    return true;
  }

  if (dest.kind === "sample" && dest.sampleId) {
    const meta = resolveSampleMetaByRouteToken(dest.sampleId);
    if (meta) {
      const cached = getCachedSampleEntry(meta.id);
      if (cached) {
        store.loadEnvelope(cached.envelope, cached.id, cached.problemText);
      } else {
        void store.openSampleById(meta.id);
      }
      store.setPendingOpenShareDialog(Boolean(dest.openShareDialog));
      return true;
    }
    store.setPendingOpenShareDialog(false);
    store.openLibrary();
    return true;
  }

  if (dest.kind === "shared" && dest.shareId) {
    store.setPendingOpenShareDialog(Boolean(dest.openShareDialog));
    void store.openSharedSnapshot(dest.shareId);
    return true;
  }

  if (dest.kind === "library") {
    store.setPendingOpenShareDialog(false);
    if (dest.libraryTab === "samples" || dest.libraryTab === "saved") {
      store.setLibraryUiState({ activeTab: dest.libraryTab });
    } else if (dest.libraryTab) {
      store.setLibraryUiState({ activeTab: "samples" });
    }
    store.openLibrary();
    return true;
  }

  if (dest.kind === "workspace") {
    if (dest.activeTabId && store.workspaceTabs.some((t) => t.id === dest.activeTabId)) {
      store.activateWorkspaceTab(dest.activeTabId);
      store.setPendingOpenShareDialog(Boolean(dest.openShareDialog));
      return true;
    }
    if (dest.preferActive && store.active !== null) {
      store.setView("workspace");
      store.setPendingOpenShareDialog(Boolean(dest.openShareDialog));
      return true;
    }
    if (dest.openShareDialog && (store.active !== null || store.workspaceTabs.length > 0)) {
      store.setView("workspace");
      store.setPendingOpenShareDialog(true);
      return true;
    }
    if (dest.openShareDialog) {
      store.setPendingOpenShareDialog(true);
      return true;
    }
  }

  store.setPendingOpenShareDialog(false);
  store.goHome();
  restoreSavedDraftIfEmpty();
  return true;
}

let inFlightPostAuthPromise: Promise<void> | null = null;

function waitForSharedViewerSettlement(targetShareId: string, timeoutMs = 5000): Promise<void> {
  const cur = useAppStore.getState();
  if (
    cur.view !== "shared" ||
    cur.activeShareId !== targetShareId ||
    (cur.sharedViewerStatus !== "loading" && cur.sharedViewerStatus !== "idle")
  ) {
    return Promise.resolve();
  }
  return new Promise<void>((resolve) => {
    let settled = false;
    const finish = () => {
      if (settled) return;
      settled = true;
      unsub();
      clearTimeout(timer);
      resolve();
    };
    const timer = setTimeout(finish, timeoutMs);
    const unsub = useAppStore.subscribe((st) => {
      if (
        st.view !== "shared" ||
        st.activeShareId !== targetShareId ||
        (st.sharedViewerStatus !== "loading" && st.sharedViewerStatus !== "idle")
      ) {
        finish();
      }
    });
  });
}

/**
 * Single authoritative post-authentication coordinator: eliminates double-consume
 * races between AuthPageView submit handlers and App session observers, awaits async
 * target hydration (sample / shared link), re-verifies eligibility & ownership, and
 * commits `pendingAuthSave` strictly once without stale/fake success toasts.
 */
export function executePostAuthRestorationAndPendingSave(
  user: AuthUser | null,
  options?: { allowDeferredVerify?: boolean },
): Promise<void> {
  if (!user) return Promise.resolve();
  if (inFlightPostAuthPromise) {
    return inFlightPostAuthPromise;
  }

  const run = (async () => {
    const authSnapshot = useAuthStore.getState();
    const needsAuthStep =
      user.mustChangePassword ||
      user.status === "suspended" ||
      user.status === "pending_activation" ||
      (!options?.allowDeferredVerify &&
        user.role !== "admin" &&
        !user.emailVerified &&
        (authSnapshot.lastVerificationStatus === "queued" ||
          authSnapshot.lastVerificationStatus === "pending"));
    if (needsAuthStep) {
      return;
    }

    const pendingSave = usePersonalLibraryStore.getState().consumePendingAuthSave();
    const pendingDest = consumeIntendedDestination();

    if (pendingDest) {
      applyIntendedDestination(pendingDest, user);
    } else {
      const liveView = useAppStore.getState().view;
      if (liveView === "login" || liveView === "register" || liveView === "verify") {
        if (user.role === "admin") {
          useAppStore.getState().setView("admin");
        } else {
          useAppStore.getState().setGuestEnteredApp(true);
          useAppStore.getState().goHome();
          restoreSavedDraftIfEmpty();
        }
      } else {
        restoreSavedDraftIfEmpty();
      }
    }

    void usePersonalLibraryStore.getState().fetchSavedLibrary({ silent: true });

    const ineligibleForSave =
      user.mustChangePassword ||
      user.status === "suspended" ||
      user.status === "pending_activation" ||
      (!options?.allowDeferredVerify &&
        user.role !== "admin" &&
        !user.emailVerified &&
        (authSnapshot.lastVerificationStatus === "queued" ||
          authSnapshot.lastVerificationStatus === "pending"));
    if (!pendingSave || ineligibleForSave) {
      return;
    }
    if (pendingSave.originUserId != null && pendingSave.originUserId !== user.id) {
      return;
    }

    if (pendingSave.sourceKind === "public_sample") {
      await useAppStore.getState().waitForPendingSampleLoad();
    } else if (pendingSave.sourceKind === "shared_link") {
      await waitForSharedViewerSettlement(pendingSave.sourceRef);
    }

    const latestUser = useAuthStore.getState().user;
    if (!latestUser || latestUser.id !== user.id) return;

    const curState = useAppStore.getState();
    if (pendingSave.sourceKind === "shared_link") {
      if (curState.view !== "shared" || curState.activeShareId !== pendingSave.sourceRef) {
        return;
      }
      if (curState.sharedViewerStatus === "revoked") {
        useToastStore.getState().showToast({
          id: "library-save-toast",
          tone: "error",
          title: "Không thể lưu mô phỏng",
          description: "Liên kết chia sẻ đã bị chủ sở hữu thu hồi.",
        });
        return;
      }
      if (curState.sharedViewerStatus !== "ready") {
        return;
      }
    } else if (pendingSave.sourceKind === "public_sample") {
      const currentSampleRef = curState.activeSampleId
        ? normalizeSavedSourceRef("public_sample", curState.activeSampleId)
        : "";
      if (curState.view !== "workspace" || currentSampleRef !== pendingSave.sourceRef) {
        return;
      }
    } else if (pendingSave.sourceKind === "personal_history") {
      if (curState.view !== "workspace" || curState.activeHistoryId !== pendingSave.sourceRef) {
        return;
      }
    }

    const out = await usePersonalLibraryStore.getState().saveSimulationIdempotent(pendingSave);
    if (out.toastTitle) {
      useToastStore.getState().showToast({
        id: "library-save-toast",
        tone: out.toastTone ?? (out.ok ? "success" : "error"),
        title: out.toastTitle,
        description: out.toastDescription,
      });
    }
  })().finally(() => {
    inFlightPostAuthPromise = null;
  });

  inFlightPostAuthPromise = run;
  return run;
}

export interface EnterWorkspaceOptions {
  /**
   * Defaults to true: unauthenticated Landing CTAs route through /login with a
   * saved intendedDestination and land directly in Workspace (/app) after auth.
   * Pass false only when explicitly entering a guest-accessible workspace path.
   */
  readonly requireAuth?: boolean;
}

export function enterAxoWorkspaceWithOptions(options?: EnterWorkspaceOptions): void {
  const auth = useAuthStore.getState();
  const store = useAppStore.getState();

  if (auth.user !== null) {
    store.setGuestEnteredApp(true);
    clearIntendedDestination();
    if (auth.user.role === "admin") {
      store.setView("admin");
      return;
    }
    if (store.active !== null) {
      store.setView("workspace");
    } else {
      store.goHome();
      restoreSavedDraftIfEmpty();
    }
    return;
  }

  const hasWorkspaceTarget = store.active !== null || store.loadingSampleId !== null;
  const target: IntendedDestination = hasWorkspaceTarget
    ? {
        kind: "workspace",
        preferActive: true,
        sampleId: store.activeSampleId ?? store.loadingSampleId ?? undefined,
        createdAt: Date.now(),
      }
    : { kind: "home", createdAt: Date.now() };

  const requiresAuth =
    options?.requireAuth !== undefined
      ? options.requireAuth
      : true;

  if (requiresAuth) {
    saveIntendedDestination(target);
    store.setGuestEnteredApp(false);
    store.setView("login");
    return;
  }

  store.setGuestEnteredApp(true);
  if (store.active !== null) {
    store.setView("workspace");
  } else {
    store.goHome();
    restoreSavedDraftIfEmpty();
  }
}

export function enterAxoWorkspace(): void {
  enterAxoWorkspaceWithOptions();
}

export function openLibraryFromLanding(): void {
  const store = useAppStore.getState();
  store.setGuestEnteredApp(true);
  store.openLibrary();
}

export function prefetchWorkspaceShell(): void {
  if (!shouldPrefetchOnIntent()) return;
  void import("../LeftSidebar").catch(() => {});
  void import("../HomeView").catch(() => {});
  void import("../AuthPageView").catch(() => {});
}

export function prefetchLibraryShell(): void {
  if (!shouldPrefetchOnIntent()) return;
  void import("../LeftSidebar").catch(() => {});
  void import("../LibraryView").catch(() => {});
}

export function openSampleInWorkspace(sampleId: string): void {
  const store = useAppStore.getState();
  store.setGuestEnteredApp(true);
  const meta = resolveSampleMetaByRouteToken(sampleId) ?? resolveSampleMetaByRouteToken("chop-thiet-dien-ba-diem");
  if (meta) {
    const cached = getCachedSampleEntry(meta.id);
    if (cached) {
      store.loadEnvelope(cached.envelope, cached.id, cached.problemText);
    } else {
      void store.openSampleById(meta.id);
    }
  } else {
    store.openLibrary();
  }
}
