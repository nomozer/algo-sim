import {
  getCachedSampleEntry,
  resolveSampleMetaByRouteToken,
} from "../../data/sample-catalog-meta";
import { useAuthStore } from "../../state/auth";
import {
  INTENDED_DESTINATION_STORAGE_KEY,
  clearIntendedDestination,
  consumeIntendedDestination,
  intendedDestinationFromReturnPath,
  peekIntendedDestination,
  sanitizeSafeInAppReturnTarget,
  saveIntendedDestination,
  type IntendedDestination,
  type IntendedDestinationKind,
} from "../../state/auth-navigation-context";
import {
  applyIntendedDestination,
  executePostAuthRestorationAndPendingSave,
  resetIntendedDestinationForTests,
  restoreSavedDraftIfEmpty,
} from "../../state/post-auth-restoration";
import { useAppStore } from "../../state/store";
import { shouldPrefetchOnIntent } from "../../utils/lazy-with-retry";

export {
  INTENDED_DESTINATION_STORAGE_KEY,
  applyIntendedDestination,
  clearIntendedDestination,
  consumeIntendedDestination,
  executePostAuthRestorationAndPendingSave,
  intendedDestinationFromReturnPath,
  peekIntendedDestination,
  resetIntendedDestinationForTests,
  restoreSavedDraftIfEmpty,
  sanitizeSafeInAppReturnTarget,
  saveIntendedDestination,
  type IntendedDestination,
  type IntendedDestinationKind,
};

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
