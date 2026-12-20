/**
 * Pure persistence & Open-Redirect sanitization for post-authentication context restoration (AE2).
 *
 * Intentionally zero imports from Zustand stores so `store.ts`, `library.ts`,
 * `LibraryView.tsx`, `ShareSimulationDialog.tsx`, `ProblemInput.tsx`, and
 * `landing-geometry-data.ts` share one contract with zero circular dependencies.
 */

import type { HistoryItem } from "./history";

export const INTENDED_DESTINATION_STORAGE_KEY = "axo_intended_destination_v1";
export const PENDING_AUTH_SAVE_STORAGE_KEY = "axo_pending_auth_save_v1";

const INTENDED_DEST_TTL_MS = 30 * 60 * 1000;
export const PENDING_AUTH_SAVE_TTL_MS = 15 * 60 * 1000;

export type IntendedDestinationKind =
  | "home"
  | "workspace"
  | "library"
  | "sample"
  | "shared"
  | "admin";

export interface IntendedDestination {
  readonly kind: IntendedDestinationKind;
  readonly sampleId?: string;
  readonly shareId?: string;
  readonly preferActive?: boolean;
  readonly libraryTab?: "samples" | "saved";
  readonly activeTabId?: string;
  readonly openShareDialog?: boolean;
  readonly originUserId?: number | null;
  readonly createdAt: number;
}

const VALID_INTENDED_DEST_KINDS: ReadonlySet<string> = new Set([
  "home",
  "workspace",
  "library",
  "sample",
  "shared",
  "admin",
]);

const DISALLOWED_RETURN_PREFIXES = [
  "/login",
  "/register",
  "/forgot",
  "/forgot-password",
  "/reset",
  "/verify-email",
  "/activate",
];

let inMemoryIntendedDestination: IntendedDestination | null = null;

export type AuthRouteRedirectHandler = (
  mode: "login" | "register",
  overrides?: Partial<Omit<IntendedDestination, "createdAt">>,
) => void;

let registeredAuthRedirectHandler: AuthRouteRedirectHandler | null = null;

export function registerAuthRouteRedirectHandler(handler: AuthRouteRedirectHandler | null): void {
  registeredAuthRedirectHandler = handler;
}

const draftAttachmentResetHandlers = new Set<() => void>();

export function registerDraftAttachmentsClearHandler(handler: () => void): () => void {
  draftAttachmentResetHandlers.add(handler);
  return () => {
    draftAttachmentResetHandlers.delete(handler);
  };
}

export function clearRegisteredDraftAttachments(): void {
  for (const handler of draftAttachmentResetHandlers) {
    try {
      handler();
    } catch {
      /* ignore individual listener failure */
    }
  }
}

const stepEditResetHandlers = new Set<() => void>();

export function registerStepEditsClearHandler(handler: () => void): () => void {
  stepEditResetHandlers.add(handler);
  return () => {
    stepEditResetHandlers.delete(handler);
  };
}

export function clearRegisteredStepEditStates(): void {
  for (const handler of stepEditResetHandlers) {
    try {
      handler();
    } catch {
      /* ignore individual listener failure */
    }
  }
  if (typeof window === "undefined") return;
  try {
    const ls = window.localStorage;
    if (!ls) return;
    const toRemove: string[] = [];
    for (let i = 0; i < ls.length; i += 1) {
      const k = ls.key(i);
      if (k && k.startsWith("axo:step-edits:v1:")) {
        toRemove.push(k);
      }
    }
    for (const k of toRemove) {
      ls.removeItem(k);
    }
    ls.removeItem("axo:step-edit-seq:v1");
    ls.removeItem("axo:client-session-id:v1");
  } catch {
    /* ignore storage errors */
  }
}

const privateThumbnailCacheResetHandlers = new Set<() => void>();

export function registerPrivateThumbnailCacheClearHandler(handler: () => void): () => void {
  privateThumbnailCacheResetHandlers.add(handler);
  return () => {
    privateThumbnailCacheResetHandlers.delete(handler);
  };
}

export function clearRegisteredPrivateThumbnailCaches(): void {
  for (const handler of privateThumbnailCacheResetHandlers) {
    try {
      handler();
    } catch {
      /* ignore individual listener failure */
    }
  }
}

export type ActiveTabHistorySnapshotResolver = (historyId: string) => HistoryItem | null;

let registeredActiveTabSnapshotResolver: ActiveTabHistorySnapshotResolver | null = null;

export function registerActiveTabHistorySnapshotResolver(
  resolver: ActiveTabHistorySnapshotResolver | null,
): void {
  registeredActiveTabSnapshotResolver = resolver;
}

export function resolveActiveTabHistorySnapshot(historyId: string): HistoryItem | null {
  if (!registeredActiveTabSnapshotResolver || !historyId) return null;
  try {
    return registeredActiveTabSnapshotResolver(historyId);
  } catch {
    return null;
  }
}

export function triggerAuthRouteRedirect(
  mode: "login" | "register",
  overrides?: Partial<Omit<IntendedDestination, "createdAt">>,
): boolean {
  if (!registeredAuthRedirectHandler) return false;
  registeredAuthRedirectHandler(mode, overrides);
  return true;
}

function readSessionStorage(): Storage | null {
  if (typeof window === "undefined") return null;
  try {
    return window.sessionStorage ?? null;
  } catch {
    return null;
  }
}

export function isSafeSampleId(value: unknown): value is string {
  return typeof value === "string" && /^[a-z0-9][a-z0-9-_]{0,79}$/i.test(value);
}

export function isSafeShareId(value: unknown): value is string {
  return typeof value === "string" && /^[A-Za-z0-9_-]{8,128}$/.test(value);
}

export function isSafeTabId(value: unknown): value is string {
  return typeof value === "string" && /^[A-Za-z0-9:_-]{1,128}$/.test(value);
}

function isSafeLibraryTab(value: unknown): value is "samples" | "saved" {
  return value === "samples" || value === "saved";
}

/**
 * Strict same-origin relative path sanitizer to prevent Open Redirect attacks
 * from `?returnTo=` / `?next=` / stored URLs.
 */
export function sanitizeSafeInAppReturnTarget(rawUrl: string | null | undefined): string | null {
  if (typeof rawUrl !== "string") return null;
  const trimmed = rawUrl.trim();
  if (!trimmed || trimmed.length > 512) return null;
  if (!trimmed.startsWith("/") || trimmed.startsWith("//") || trimmed.includes("\\")) {
    return null;
  }
  if (/[\x00-\x1f\x7f]/.test(trimmed)) return null;
  try {
    decodeURIComponent(trimmed.split("?")[0] ?? trimmed);
  } catch {
    return null;
  }
  try {
    const base = "https://axo.invalid";
    const parsed = new URL(trimmed, base);
    if (parsed.origin !== base) return null;
    const cleanPath =
      parsed.pathname.length > 1 && parsed.pathname.endsWith("/")
        ? parsed.pathname.slice(0, -1)
        : parsed.pathname || "/";
    if (DISALLOWED_RETURN_PREFIXES.some((p) => cleanPath === p || cleanPath.startsWith(`${p}/`))) {
      return null;
    }
    return `${cleanPath}${parsed.search}${parsed.hash}`;
  } catch {
    return null;
  }
}

export function intendedDestinationFromReturnPath(
  rawUrl: string | null | undefined,
): Omit<IntendedDestination, "createdAt"> | null {
  const safePath = sanitizeSafeInAppReturnTarget(rawUrl);
  if (!safePath) return null;
  const parsed = new URL(safePath, "https://axo.invalid");
  const cleanPath =
    parsed.pathname.length > 1 && parsed.pathname.endsWith("/")
      ? parsed.pathname.slice(0, -1)
      : parsed.pathname || "/";
  if (cleanPath === "/library") {
    const rawTab = parsed.searchParams.get("tab");
    const tab = rawTab === "saved" ? "saved" : "samples";
    return { kind: "library", libraryTab: tab };
  }
  if (cleanPath === "/workspace") {
    return { kind: "workspace", preferActive: true };
  }
  if (cleanPath === "/admin") {
    return { kind: "admin" };
  }
  const shareMatch = cleanPath.match(/^\/s\/([A-Za-z0-9_-]{8,128})$/);
  if (shareMatch) {
    return { kind: "shared", shareId: shareMatch[1]! };
  }
  if (cleanPath.startsWith("/simulation/")) {
    const rawToken = cleanPath.slice("/simulation/".length);
    if (isSafeSampleId(rawToken)) {
      return { kind: "sample", sampleId: rawToken };
    }
  }
  if (
    cleanPath === "/" ||
    cleanPath === "/app" ||
    cleanPath === "/home" ||
    cleanPath === "/history"
  ) {
    return { kind: "home" };
  }
  return null;
}

export function isIntendedDestinationFresh(
  dest: IntendedDestination | null,
): dest is IntendedDestination {
  if (!dest || typeof dest !== "object") return false;
  if (!VALID_INTENDED_DEST_KINDS.has(dest.kind)) return false;
  if (dest.sampleId !== undefined && !isSafeSampleId(dest.sampleId)) return false;
  if (dest.shareId !== undefined && !isSafeShareId(dest.shareId)) return false;
  if (dest.activeTabId !== undefined && !isSafeTabId(dest.activeTabId)) return false;
  if (dest.libraryTab !== undefined && !isSafeLibraryTab(dest.libraryTab)) return false;
  if (dest.openShareDialog !== undefined && typeof dest.openShareDialog !== "boolean") return false;
  if (
    dest.originUserId !== undefined &&
    dest.originUserId !== null &&
    (typeof dest.originUserId !== "number" || !Number.isInteger(dest.originUserId))
  ) {
    return false;
  }
  if (typeof dest.createdAt !== "number" || !Number.isFinite(dest.createdAt)) return false;
  return Date.now() - dest.createdAt <= INTENDED_DEST_TTL_MS;
}

export function saveIntendedDestination(
  dest: Omit<IntendedDestination, "createdAt"> & { createdAt?: number },
): void {
  const normalized: IntendedDestination = {
    kind: dest.kind,
    sampleId: dest.sampleId,
    shareId: dest.shareId,
    preferActive: dest.preferActive,
    ...(dest.libraryTab !== undefined ? { libraryTab: dest.libraryTab } : {}),
    ...(dest.activeTabId !== undefined ? { activeTabId: dest.activeTabId } : {}),
    ...(dest.openShareDialog !== undefined ? { openShareDialog: dest.openShareDialog } : {}),
    ...(dest.originUserId !== undefined ? { originUserId: dest.originUserId } : {}),
    createdAt: dest.createdAt ?? Date.now(),
  };
  if (!isIntendedDestinationFresh(normalized)) {
    return;
  }
  inMemoryIntendedDestination = normalized;
  const ss = readSessionStorage();
  if (!ss) return;
  try {
    ss.setItem(INTENDED_DESTINATION_STORAGE_KEY, JSON.stringify(normalized));
  } catch {
    /* bỏ qua nếu trình duyệt chặn sessionStorage */
  }
}

export function peekIntendedDestination(): IntendedDestination | null {
  const ss = readSessionStorage();
  if (ss) {
    try {
      const raw = ss.getItem(INTENDED_DESTINATION_STORAGE_KEY);
      if (raw) {
        const parsedRaw = JSON.parse(raw) as Record<string, unknown>;
        if (parsedRaw && typeof parsedRaw === "object" && parsedRaw.libraryTab === "shared") {
          parsedRaw.libraryTab = "samples";
        }
        const parsed = parsedRaw as unknown as IntendedDestination;
        if (!isIntendedDestinationFresh(parsed)) {
          clearIntendedDestination();
          return null;
        }
        inMemoryIntendedDestination = parsed;
        return parsed;
      }
      inMemoryIntendedDestination = null;
      return null;
    } catch {
      /* fallback sang inMemoryIntendedDestination nếu sessionStorage lỗi đọc */
    }
  }
  if (isIntendedDestinationFresh(inMemoryIntendedDestination)) {
    return inMemoryIntendedDestination;
  }
  return null;
}

export function clearIntendedDestination(): void {
  inMemoryIntendedDestination = null;
  const ss = readSessionStorage();
  if (!ss) return;
  try {
    ss.removeItem(INTENDED_DESTINATION_STORAGE_KEY);
  } catch {
    /* bỏ qua nếu trình duyệt chặn sessionStorage */
  }
}

export function consumeIntendedDestination(): IntendedDestination | null {
  const pending = peekIntendedDestination();
  clearIntendedDestination();
  return pending;
}
