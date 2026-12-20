import { create } from "zustand";
import {
  resolveSampleMetaByRouteToken,
  sampleMetaByHistoryId,
  sampleMetaById,
  stepCountOfEnvelopeLite,
} from "../data/sample-catalog-meta";
import {
  PENDING_AUTH_SAVE_STORAGE_KEY,
  PENDING_AUTH_SAVE_TTL_MS,
  resolveActiveTabHistorySnapshot,
  triggerAuthRouteRedirect,
} from "./auth-navigation-context";
import {
  clearRegisteredPrivateIllustrations,
  evictRegisteredPrivateIllustration,
} from "../simulations/domains/geometry/illustration/illustration-lifecycle-hooks";
import { historyStore, upsertServerHistory } from "./history";
import { useAuthStore } from "./auth";

export type SavedSourceKind = "public_sample" | "personal_history" | "shared_link";
export type SavedAvailability = "available" | "revoked" | "source_deleted";

export interface SavedSimulationItem {
  id: number;
  sourceKind: SavedSourceKind;
  sourceRef: string | null;
  sampleId: string | null;
  title: string;
  simulationId: string;
  solidFamily: string | null;
  stepCount: number;
  availability: SavedAvailability;
  canOpen: boolean;
  savedAt: string | null;
  updatedAt: string | null;
  illustrationRevision?: string | null;
  sourceUpdatedAt?: string | null;
}

export interface PendingLibrarySave {
  sourceKind: SavedSourceKind;
  sourceRef: string;
  title?: string;
  stepCount?: number;
  createdAt?: number;
  originUserId?: number | null;
  localHistorySnapshot?: ReturnType<typeof historyStore.list>[number] | null;
}

function getPendingSaveStorage(): Storage | null {
  if (typeof window === "undefined") return null;
  try {
    return window.sessionStorage ?? null;
  } catch {
    return null;
  }
}

export function writePersistedPendingAuthSave(pending: PendingLibrarySave | null): void {
  const ss = getPendingSaveStorage();
  if (!ss) return;
  try {
    if (!pending) {
      ss.removeItem(PENDING_AUTH_SAVE_STORAGE_KEY);
      return;
    }
    const cleanRef = normalizeSavedSourceRef(pending.sourceKind, pending.sourceRef);
    if (!cleanRef || !SOURCE_KINDS_CLIENT.has(pending.sourceKind)) return;
    ss.setItem(
      PENDING_AUTH_SAVE_STORAGE_KEY,
      JSON.stringify({
        sourceKind: pending.sourceKind,
        sourceRef: cleanRef,
        ...(pending.title ? { title: pending.title.slice(0, 240) } : {}),
        ...(typeof pending.stepCount === "number" && Number.isInteger(pending.stepCount) && pending.stepCount > 0
          ? { stepCount: pending.stepCount }
          : {}),
        createdAt: pending.createdAt ?? Date.now(),
        originUserId: pending.originUserId ?? null,
        ...(pending.localHistorySnapshot
          ? { localHistorySnapshot: pending.localHistorySnapshot }
          : {}),
      }),
    );
  } catch {
    /* bỏ qua nếu trình duyệt chặn sessionStorage */
  }
}

const SOURCE_KINDS_CLIENT = new Set<SavedSourceKind>([
  "public_sample",
  "personal_history",
  "shared_link",
]);

export function readPersistedPendingAuthSave(): PendingLibrarySave | null {
  const ss = getPendingSaveStorage();
  if (!ss) return null;
  try {
    const raw = ss.getItem(PENDING_AUTH_SAVE_STORAGE_KEY);
    if (!raw) return null;
    const parsed = JSON.parse(raw) as Record<string, unknown>;
    if (!parsed || typeof parsed !== "object") {
      ss.removeItem(PENDING_AUTH_SAVE_STORAGE_KEY);
      return null;
    }
    const kind = parsed.sourceKind;
    const ref = typeof parsed.sourceRef === "string" ? parsed.sourceRef.trim() : "";
    const createdAt = typeof parsed.createdAt === "number" ? parsed.createdAt : 0;
    if (
      typeof kind !== "string" ||
      !SOURCE_KINDS_CLIENT.has(kind as SavedSourceKind) ||
      !ref ||
      ref.length > 128 ||
      !Number.isFinite(createdAt) ||
      Date.now() - createdAt > PENDING_AUTH_SAVE_TTL_MS
    ) {
      ss.removeItem(PENDING_AUTH_SAVE_STORAGE_KEY);
      return null;
    }
    return {
      sourceKind: kind as SavedSourceKind,
      sourceRef: normalizeSavedSourceRef(kind as SavedSourceKind, ref),
      title: typeof parsed.title === "string" ? parsed.title : undefined,
      stepCount:
        typeof parsed.stepCount === "number" &&
        Number.isInteger(parsed.stepCount) &&
        parsed.stepCount > 0
          ? parsed.stepCount
          : undefined,
      createdAt,
      originUserId:
        typeof parsed.originUserId === "number" && Number.isInteger(parsed.originUserId)
          ? parsed.originUserId
          : null,
      localHistorySnapshot:
        parsed.localHistorySnapshot && typeof parsed.localHistorySnapshot === "object"
          ? (parsed.localHistorySnapshot as PendingLibrarySave["localHistorySnapshot"])
          : null,
    };
  } catch {
    return null;
  }
}

export interface SaveToggleOutcome {
  ok: boolean;
  status:
    | "saved"
    | "unsaved"
    | "auth_required"
    | "limit_reached"
    | "revoked"
    | "unavailable"
    | "busy"
    | "error";
  toastTone?: "success" | "info" | "warning" | "error";
  toastTitle?: string;
  toastDescription?: string;
}

export interface OpenSavedOutcome {
  ok: boolean;
  status: "public_sample" | "personal_history" | "shared_link" | "revoked" | "deleted" | "error";
  slug?: string;
  sampleId?: string;
  shareId?: string;
  historyItem?: {
    id: string;
    sampleId?: string | null;
    title: string;
    simulationId: string;
    domain: string;
    envelope: Record<string, unknown>;
    originalInput?: string | null;
    lastCursor: number;
    stepCount: number;
    visualMode: "2d" | "3d";
    cacheVersion?: string | null;
    policyVersion?: string | null;
    refreshEligible?: boolean;
    protectedReason?: string | null;
  };
  errorMessage?: string;
}

export function normalizeSavedSourceRef(
  sourceKind: SavedSourceKind,
  rawRef: string | null | undefined,
): string {
  const clean = (rawRef ?? "").trim();
  if (!clean) return "";
  if (sourceKind === "public_sample") {
    const byToken = resolveSampleMetaByRouteToken(clean) ?? sampleMetaById(clean) ?? sampleMetaByHistoryId(clean);
    if (byToken && byToken.visibility === "public") {
      return byToken.slug;
    }
  }
  return clean;
}

export function librarySourceKey(sourceKind: SavedSourceKind, sourceRef: string): string {
  return `${sourceKind}:${normalizeSavedSourceRef(sourceKind, sourceRef)}`;
}

interface PersonalLibraryState {
  items: SavedSimulationItem[];
  status: "idle" | "loading" | "ready" | "error" | "unavailable";
  hasFetched: boolean;
  errorMessage: string | null;
  maxItems: number;
  pendingKeys: Record<string, boolean>;
  pendingAuthSave: PendingLibrarySave | null;

  fetchSavedLibrary: (opts?: { silent?: boolean }) => Promise<void>;
  toggleSaveSimulation: (req: {
    sourceKind: SavedSourceKind;
    sourceRef: string;
    title?: string;
    stepCount?: number;
  }) => Promise<SaveToggleOutcome>;
  saveSimulationIdempotent: (req: PendingLibrarySave) => Promise<SaveToggleOutcome>;
  unsaveById: (savedId: number) => Promise<SaveToggleOutcome>;
  openSavedSimulation: (savedId: number) => Promise<OpenSavedOutcome>;
  setPendingAuthSave: (pending: PendingLibrarySave | null) => void;
  consumePendingAuthSave: () => PendingLibrarySave | null;
  resetLibraryState: (opts?: { preservePendingAuthSave?: boolean }) => void;
}

let libraryRequestGen = 0;
let libraryFetchSeq = 0;
let libraryMutationSeq = 0;
let activeSavedFetchCtrl: AbortController | null = null;
let activeSavedFetchInfo: {
  readonly userId: number;
  readonly mutationSeq: number;
  readonly fetchSeq: number;
  readonly promise: Promise<void>;
} | null = null;

function cancelResponseBody(res: Response | null | undefined): void {
  try {
    if (res && res.body && typeof res.body.cancel === "function") {
      void res.body.cancel().catch(() => {});
    }
  } catch {
    /* ignore stream cancel failure */
  }
}

export const usePersonalLibraryStore = create<PersonalLibraryState>((set, get) => ({
  items: [],
  status: "idle",
  hasFetched: false,
  errorMessage: null,
  maxItems: 100,
  pendingKeys: {},
  pendingAuthSave: readPersistedPendingAuthSave(),

  setPendingAuthSave: (pending) => {
    const normalized = pending
      ? {
          ...pending,
          createdAt: pending.createdAt ?? Date.now(),
          originUserId: pending.originUserId ?? null,
        }
      : null;
    writePersistedPendingAuthSave(normalized);
    set({ pendingAuthSave: normalized });
  },

  consumePendingAuthSave: () => {
    const cur = get().pendingAuthSave ?? readPersistedPendingAuthSave();
    writePersistedPendingAuthSave(null);
    if (get().pendingAuthSave !== null) {
      set({ pendingAuthSave: null });
    }
    if (!cur) return null;
    if (
      typeof cur.createdAt === "number" &&
      Date.now() - cur.createdAt > PENDING_AUTH_SAVE_TTL_MS
    ) {
      return null;
    }
    return cur;
  },

  resetLibraryState: (opts) => {
    libraryRequestGen += 1;
    libraryFetchSeq += 1;
    libraryMutationSeq += 1;
    activeSavedFetchCtrl?.abort();
    activeSavedFetchCtrl = null;
    activeSavedFetchInfo = null;
    clearRegisteredPrivateIllustrations();
    const keepPending =
      Boolean(opts?.preservePendingAuthSave) && get().pendingAuthSave?.originUserId == null;
    if (!keepPending) {
      writePersistedPendingAuthSave(null);
    }
    set({
      items: [],
      status: "idle",
      hasFetched: false,
      errorMessage: null,
      pendingKeys: {},
      ...(keepPending ? {} : { pendingAuthSave: null }),
    });
  },

  fetchSavedLibrary: async (opts) => {
    const reqGen = libraryRequestGen;
    const user = useAuthStore.getState().user;
    // The server keeps the personal library closed until a forced password change is completed.
    if (!user || user.mustChangePassword) {
      set({ items: [], status: "idle", hasFetched: false, errorMessage: null });
      return;
    }
    const startUserId = user.id;
    const curMutationSeq = libraryMutationSeq;
    if (
      activeSavedFetchInfo
      && activeSavedFetchInfo.userId === startUserId
      && activeSavedFetchInfo.mutationSeq === curMutationSeq
    ) {
      return activeSavedFetchInfo.promise;
    }

    activeSavedFetchCtrl?.abort();
    const ctrl = typeof AbortController !== "undefined" ? new AbortController() : null;
    activeSavedFetchCtrl = ctrl;

    const myFetchSeq = ++libraryFetchSeq;
    const startMutationSeq = curMutationSeq;
    const isStale = () =>
      reqGen !== libraryRequestGen ||
      myFetchSeq !== libraryFetchSeq ||
      (useAuthStore.getState().user?.id ?? null) !== startUserId;
    if (!opts?.silent || (!get().hasFetched && get().status === "idle")) {
      set({ status: "loading", errorMessage: null });
    }

    const run = (async () => {
      try {
        const res = await fetch("/api/library/saved?limit=200&offset=0", {
          method: "GET",
          credentials: "include",
          ...(ctrl ? { signal: ctrl.signal } : {}),
        });
        if (isStale()) {
          cancelResponseBody(res);
          return;
        }
        if (res.status === 401) {
          cancelResponseBody(res);
          set({ items: [], status: "idle", hasFetched: false, errorMessage: null });
          return;
        }
        const body = await res.json().catch(() => ({}));
        if (isStale()) return;
        if (libraryMutationSeq !== startMutationSeq) {
          if (Object.keys(get().pendingKeys).length === 0) {
            if (activeSavedFetchInfo?.mutationSeq === startMutationSeq) {
              activeSavedFetchInfo = null;
            }
            void get().fetchSavedLibrary({ silent: true });
          }
          return;
        }
        if (res.status === 503 && body?.errorCode === "LIBRARY_UNAVAILABLE") {
          set({
            items: [],
            status: "unavailable",
            hasFetched: true,
            errorMessage:
              typeof body?.detail === "string"
                ? body.detail
                : "Thư viện cá nhân cần cập nhật cơ sở dữ liệu trước khi sử dụng.",
          });
          return;
        }
        if (!res.ok) {
          set({
            status: "error",
            hasFetched: true,
            errorMessage:
              typeof body?.detail === "string" ? body.detail : "Không thể tải danh sách mô phỏng đã lưu.",
          });
          return;
        }
        const nextItems = Array.isArray(body?.items) ? (body.items as SavedSimulationItem[]) : [];
        const nextIdSet = new Set(nextItems.map((it) => it.id));
        for (const prev of get().items) {
          if (!nextIdSet.has(prev.id)) {
            evictRegisteredPrivateIllustration(prev.id);
          }
        }
        for (const it of nextItems) {
          if (it.availability !== "available") {
            evictRegisteredPrivateIllustration(it.id);
          }
        }
        const nextMax =
          typeof body?.maxItems === "number" && body.maxItems > 0 ? body.maxItems : get().maxItems;
        set({
          items: nextItems,
          maxItems: nextMax,
          status: "ready",
          hasFetched: true,
          errorMessage: null,
        });
      } catch {
        if (isStale() || ctrl?.signal.aborted) return;
        set({
          status: "error",
          hasFetched: true,
          errorMessage: "Không kết nối được máy chủ để tải danh sách đã lưu.",
        });
      } finally {
        if (activeSavedFetchCtrl === ctrl) {
          activeSavedFetchCtrl = null;
        }
        if (activeSavedFetchInfo?.fetchSeq === myFetchSeq) {
          activeSavedFetchInfo = null;
        }
      }
    })();

    activeSavedFetchInfo = {
      userId: startUserId,
      mutationSeq: startMutationSeq,
      fetchSeq: myFetchSeq,
      promise: run,
    };
    return run;
  },

  toggleSaveSimulation: async ({ sourceKind, sourceRef, title, stepCount }) => {
    const normalizedRef = normalizeSavedSourceRef(sourceKind, sourceRef);
    if (!normalizedRef) {
      return { ok: false, status: "error", toastTone: "error", toastTitle: "Không thể lưu mô phỏng" };
    }
    const key = librarySourceKey(sourceKind, normalizedRef);

    const auth = useAuthStore.getState();
    if (!auth.user) {
      const localHistorySnapshot =
        sourceKind === "personal_history"
          ? historyStore.list().find((h) => h.id === normalizedRef) ?? null
          : null;
      const pendingPayload: PendingLibrarySave = {
        sourceKind,
        sourceRef: normalizedRef,
        title,
        ...(typeof stepCount === "number" && Number.isInteger(stepCount) && stepCount > 0
          ? { stepCount }
          : {}),
        createdAt: Date.now(),
        originUserId: null,
        localHistorySnapshot,
      };
      get().setPendingAuthSave(pendingPayload);
      triggerAuthRouteRedirect("login");
      return { ok: false, status: "auth_required" };
    }

    const reqGen = libraryRequestGen;
    const startUserId = auth.user.id;
    const isStale = () =>
      reqGen !== libraryRequestGen || (useAuthStore.getState().user?.id ?? null) !== startUserId;

    if (get().pendingKeys[key]) {
      return { ok: false, status: "busy" };
    }

    const existing = get().items.find(
      (item) =>
        item.availability === "available" &&
        librarySourceKey(item.sourceKind, item.sourceRef ?? "") === key,
    );

    libraryMutationSeq += 1;
    set((s) => ({ pendingKeys: { ...s.pendingKeys, [key]: true } }));
    try {
      if (existing) {
        evictRegisteredPrivateIllustration(existing.id);
        set((s) => ({
          items: s.items.filter((item) => item.id !== existing.id),
        }));
        const res = await fetch(`/api/library/saved/${existing.id}`, {
          method: "DELETE",
          credentials: "include",
        }).catch(() => null);
        if (isStale()) {
          return { ok: false, status: "error", toastTone: "error", toastTitle: "Phiên đăng nhập đã thay đổi" };
        }
        if (!res) {
          libraryMutationSeq += 1;
          set((s) => (s.items.some((item) => item.id === existing.id) ? s : { items: [existing, ...s.items] }));
          return {
            ok: false,
            status: "error",
            toastTone: "error",
            toastTitle: "Không thể bỏ lưu mô phỏng",
          };
        }
        const body = await res.json().catch(() => ({}));
        if (isStale()) {
          return { ok: false, status: "error", toastTone: "error", toastTitle: "Phiên đăng nhập đã thay đổi" };
        }
        if (res.status === 503 && body?.errorCode === "LIBRARY_UNAVAILABLE") {
          libraryMutationSeq += 1;
          set({ status: "unavailable" });
          return {
            ok: false,
            status: "unavailable",
            toastTone: "warning",
            toastTitle: "Thư viện đã lưu tạm thời chưa khả dụng",
          };
        }
        if (res.status === 404) {
          libraryMutationSeq += 1;
          evictRegisteredPrivateIllustration(existing.id);
          set((s) => ({
            items: s.items.filter((item) => item.id !== existing.id),
          }));
          return {
            ok: true,
            status: "unsaved",
          };
        }
        if (!res.ok) {
          libraryMutationSeq += 1;
          set((s) => (s.items.some((item) => item.id === existing.id) ? s : { items: [existing, ...s.items] }));
          return {
            ok: false,
            status: "error",
            toastTone: "error",
            toastTitle: "Không thể bỏ lưu mô phỏng",
          };
        }
        libraryMutationSeq += 1;
        evictRegisteredPrivateIllustration(existing.id);
        set((s) => ({
          items: s.items.filter((item) => item.id !== existing.id),
        }));
        return {
          ok: true,
          status: "unsaved",
        };
      }

      return await commitSavePost({
        sourceKind,
        normalizedRef,
        key,
        stepCount,
        localHistorySnapshot:
          sourceKind === "personal_history"
            ? historyStore.list().find((h) => h.id === normalizedRef) ?? null
            : null,
        alreadySavedToast: "Đã lưu vào thư viện",
        reqGen,
        startUserId,
        set,
      });
    } finally {
      if (!isStale()) {
        set((s) => {
          const nextPending = { ...s.pendingKeys };
          delete nextPending[key];
          return { pendingKeys: nextPending };
        });
      }
    }
  },

  saveSimulationIdempotent: async ({ sourceKind, sourceRef, stepCount, localHistorySnapshot }) => {
    const normalizedRef = normalizeSavedSourceRef(sourceKind, sourceRef);
    if (!normalizedRef) {
      return { ok: false, status: "error", toastTone: "error", toastTitle: "Không thể lưu mô phỏng" };
    }
    const auth = useAuthStore.getState();
    if (!auth.user) {
      return { ok: false, status: "auth_required" };
    }
    const reqGen = libraryRequestGen;
    const startUserId = auth.user.id;
    const isStale = () =>
      reqGen !== libraryRequestGen || (useAuthStore.getState().user?.id ?? null) !== startUserId;
    const key = librarySourceKey(sourceKind, normalizedRef);
    if (get().pendingKeys[key]) {
      return { ok: false, status: "busy" };
    }
    libraryMutationSeq += 1;
    set((s) => ({ pendingKeys: { ...s.pendingKeys, [key]: true } }));
    try {
      return await commitSavePost({
        sourceKind,
        normalizedRef,
        key,
        stepCount,
        localHistorySnapshot:
          sourceKind === "personal_history"
            ? historyStore.list().find((h) => h.id === normalizedRef) ?? localHistorySnapshot ?? null
            : null,
        alreadySavedToast: "Mô phỏng đã có trong thư viện",
        reqGen,
        startUserId,
        set,
      });
    } finally {
      if (!isStale()) {
        set((s) => {
          const nextPending = { ...s.pendingKeys };
          delete nextPending[key];
          return { pendingKeys: nextPending };
        });
      }
    }
  },

  unsaveById: async (savedId) => {
    const reqGen = libraryRequestGen;
    const startUserId = useAuthStore.getState().user?.id ?? null;
    const isStale = () =>
      reqGen !== libraryRequestGen || (useAuthStore.getState().user?.id ?? null) !== startUserId;
    const key = `id:${savedId}`;
    if (get().pendingKeys[key]) {
      return { ok: false, status: "busy" };
    }
    const prevItems = get().items;
    const removedIdx = prevItems.findIndex((item) => item.id === savedId);
    const removedItem = removedIdx >= 0 ? prevItems[removedIdx]! : null;
    const rollbackItem = () => {
      if (!removedItem || isStale()) return;
      set((s) => {
        if (s.items.some((item) => item.id === savedId)) return s;
        const next = [...s.items];
        const insertAt = Math.min(Math.max(0, removedIdx), next.length);
        next.splice(insertAt, 0, removedItem);
        return { items: next };
      });
    };
    libraryMutationSeq += 1;
    evictRegisteredPrivateIllustration(savedId);
    set((s) => ({
      items: s.items.filter((item) => item.id !== savedId),
      pendingKeys: { ...s.pendingKeys, [key]: true },
    }));
    try {
      const res = await fetch(`/api/library/saved/${savedId}`, {
        method: "DELETE",
        credentials: "include",
      }).catch(() => null);
      if (isStale()) {
        return { ok: false, status: "error", toastTone: "error", toastTitle: "Phiên đăng nhập đã thay đổi" };
      }
      if (!res) {
        libraryMutationSeq += 1;
        rollbackItem();
        return {
          ok: false,
          status: "error",
          toastTone: "error",
          toastTitle: "Không thể bỏ lưu mô phỏng",
        };
      }
      if (res.status === 404) {
        libraryMutationSeq += 1;
        evictRegisteredPrivateIllustration(savedId);
        return {
          ok: true,
          status: "unsaved",
        };
      }
      if (!res.ok) {
        libraryMutationSeq += 1;
        rollbackItem();
        const body = await res.json().catch(() => ({}));
        if (isStale()) {
          return { ok: false, status: "error", toastTone: "error", toastTitle: "Phiên đăng nhập đã thay đổi" };
        }
        return {
          ok: false,
          status: res.status === 503 ? "unavailable" : "error",
          toastTone: "error",
          toastTitle: "Không thể bỏ lưu mô phỏng",
          toastDescription: typeof body?.detail === "string" ? body.detail : undefined,
        };
      }
      libraryMutationSeq += 1;
      evictRegisteredPrivateIllustration(savedId);
      return {
        ok: true,
        status: "unsaved",
      };
    } finally {
      if (!isStale()) {
        set((s) => {
          const nextPending = { ...s.pendingKeys };
          delete nextPending[key];
          return { pendingKeys: nextPending };
        });
      }
    }
  },

  openSavedSimulation: async (savedId) => {
    const reqGen = libraryRequestGen;
    const startUserId = useAuthStore.getState().user?.id ?? null;
    const isStale = () =>
      reqGen !== libraryRequestGen || (useAuthStore.getState().user?.id ?? null) !== startUserId;
    try {
      const res = await fetch(`/api/library/saved/${savedId}/open`, {
        method: "GET",
        credentials: "include",
      });
      if (isStale()) {
        return { ok: false, status: "error", errorMessage: "Phiên đăng nhập đã thay đổi." };
      }
      const body = await res.json().catch(() => ({}));
      if (isStale()) {
        return { ok: false, status: "error", errorMessage: "Phiên đăng nhập đã thay đổi." };
      }
      if (res.status === 410 && body?.errorCode === "SHARE_REVOKED") {
        evictRegisteredPrivateIllustration(savedId);
        set((s) => ({
          items: s.items.map((item) =>
            item.id === savedId
              ? {
                  ...item,
                  title: "Mô phỏng không còn khả dụng",
                  solidFamily: null,
                  stepCount: 0,
                  sourceRef: null,
                  availability: "revoked",
                  canOpen: false,
                  illustrationRevision: null,
                  sourceUpdatedAt: null,
                }
              : item,
          ),
        }));
        return {
          ok: false,
          status: "revoked",
          errorMessage:
            typeof body?.detail === "string"
              ? body.detail
              : "Liên kết chia sẻ này đã bị chủ sở hữu thu hồi.",
        };
      }
      if (res.status === 404) {
        evictRegisteredPrivateIllustration(savedId);
        set((s) => ({
          items: s.items.map((item) =>
            item.id === savedId
              ? {
                  ...item,
                  title: "Mô phỏng không còn khả dụng",
                  solidFamily: null,
                  stepCount: 0,
                  sourceRef: null,
                  availability: "source_deleted",
                  canOpen: false,
                  illustrationRevision: null,
                  sourceUpdatedAt: null,
                }
              : item,
          ),
        }));
        return {
          ok: false,
          status: "deleted",
          errorMessage:
            typeof body?.detail === "string" ? body.detail : "Mô phỏng không còn khả dụng.",
        };
      }
      if (!res.ok) {
        return {
          ok: false,
          status: "error",
          errorMessage:
            typeof body?.detail === "string" ? body.detail : "Không thể mở mô phỏng đã lưu.",
        };
      }
      if (body?.sourceKind === "public_sample") {
        return {
          ok: true,
          status: "public_sample",
          slug: typeof body.slug === "string" ? body.slug : undefined,
          sampleId: typeof body.sampleId === "string" ? body.sampleId : undefined,
        };
      }
      if (body?.sourceKind === "shared_link") {
        return {
          ok: true,
          status: "shared_link",
          shareId: typeof body.shareId === "string" ? body.shareId : undefined,
        };
      }
      if (body?.sourceKind === "personal_history" && body?.item) {
        return {
          ok: true,
          status: "personal_history",
          historyItem: body.item,
        };
      }
      return {
        ok: false,
        status: "error",
        errorMessage: "Dữ liệu mô phỏng đã lưu không hợp lệ.",
      };
    } catch {
      return {
        ok: false,
        status: "error",
        errorMessage: "Không kết nối được máy chủ để mở mô phỏng đã lưu.",
      };
    }
  },
}));

export function isSavedSimulationInStore(
  items: readonly SavedSimulationItem[],
  sourceKind: SavedSourceKind,
  sourceRef: string | null | undefined,
): boolean {
  const clean = normalizeSavedSourceRef(sourceKind, sourceRef);
  if (!clean) return false;
  const key = librarySourceKey(sourceKind, clean);
  return items.some(
    (item) =>
      item.availability === "available" &&
      librarySourceKey(item.sourceKind, item.sourceRef ?? "") === key,
  );
}

async function commitSavePost(params: {
  sourceKind: SavedSourceKind;
  normalizedRef: string;
  key: string;
  stepCount?: number;
  localHistorySnapshot: ReturnType<typeof historyStore.list>[number] | null;
  alreadySavedToast: string;
  reqGen: number;
  startUserId: number | null;
  set: (
    partial:
      | Partial<PersonalLibraryState>
      | ((s: PersonalLibraryState) => Partial<PersonalLibraryState>),
  ) => void;
}): Promise<SaveToggleOutcome> {
  const {
    sourceKind,
    normalizedRef,
    key,
    stepCount,
    localHistorySnapshot,
    alreadySavedToast,
    reqGen,
    startUserId,
    set,
  } = params;
  const isStale = () =>
    reqGen !== libraryRequestGen || (useAuthStore.getState().user?.id ?? null) !== startUserId;
  const resolvedStepCount =
    typeof stepCount === "number" && Number.isInteger(stepCount) && stepCount > 0
      ? stepCount
      : undefined;
  // Flush personal_history to `/api/history` first (0 analyze calls).
  // For DP-2 hidden simulations opened from Saved Library, preserve `hidden: true` so re-saving never resurrects History.
  let historySynced = true;
  if (sourceKind === "personal_history") {
    const resolvedSnapshot = localHistorySnapshot ?? resolveActiveTabHistorySnapshot(normalizedRef);
    const shouldHideHistoryRow =
      Boolean(resolvedSnapshot) && !historyStore.list().some((h) => h.id === normalizedRef);
    if (resolvedSnapshot) {
      historySynced = await upsertServerHistory(resolvedSnapshot, {
        stepCount: resolvedStepCount ?? stepCountOfEnvelopeLite(resolvedSnapshot.envelope),
        ...(shouldHideHistoryRow ? { hidden: true } : {}),
      }).catch(() => false);
      if (isStale()) {
        return { ok: false, status: "error", toastTone: "error", toastTitle: "Phiên đăng nhập đã thay đổi" };
      }
    }
  }

  const res = await fetch("/api/library/saved", {
    method: "POST",
    credentials: "include",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({
      sourceKind,
      sourceRef: normalizedRef,
      ...(resolvedStepCount ? { stepCount: resolvedStepCount } : {}),
    }),
  }).catch(() => null);
  if (isStale()) {
    return { ok: false, status: "error", toastTone: "error", toastTitle: "Phiên đăng nhập đã thay đổi" };
  }

  if (!res) {
    return {
      ok: false,
      status: "error",
      toastTone: "error",
      toastTitle: "Không thể lưu mô phỏng",
    };
  }
  const body = await res.json().catch(() => ({}));
  if (isStale()) {
    return { ok: false, status: "error", toastTone: "error", toastTitle: "Phiên đăng nhập đã thay đổi" };
  }
  if (res.status === 409 && body?.errorCode === "LIBRARY_LIMIT_REACHED") {
    return {
      ok: false,
      status: "limit_reached",
      toastTone: "warning",
      toastTitle: "Thư viện đã đạt giới hạn lưu",
      toastDescription:
        typeof body?.detail === "string" ? body.detail : undefined,
    };
  }
  if (res.status === 410 && body?.errorCode === "SHARE_REVOKED") {
    return {
      ok: false,
      status: "revoked",
      toastTone: "error",
      toastTitle: "Không thể lưu mô phỏng",
      toastDescription: "Liên kết chia sẻ đã bị chủ sở hữu thu hồi.",
    };
  }
  if (res.status === 503 && body?.errorCode === "LIBRARY_UNAVAILABLE") {
    set({ status: "unavailable" });
    return {
      ok: false,
      status: "unavailable",
      toastTone: "warning",
      toastTitle: "Thư viện đã lưu tạm thời chưa khả dụng",
      toastDescription:
        typeof body?.detail === "string" ? body.detail : undefined,
    };
  }
  if (!res.ok || !body?.item) {
    const syncDesc =
      res.status === 404 && !historySynced
        ? "Không thể đồng bộ mô phỏng lên máy chủ trước khi lưu. Vui lòng thử lại."
        : typeof body?.detail === "string"
          ? body.detail
          : undefined;
    return {
      ok: false,
      status: "error",
      toastTone: "error",
      toastTitle: "Không thể lưu mô phỏng",
      toastDescription: syncDesc,
    };
  }
  const savedItem = body.item as SavedSimulationItem;
  libraryMutationSeq += 1;
  set((s) => {
    const filtered = s.items.filter(
      (it) =>
        it.id !== savedItem.id &&
        librarySourceKey(it.sourceKind, it.sourceRef ?? "") !== key,
    );
    return {
      items: [savedItem, ...filtered],
      status: s.hasFetched && s.status === "idle" ? "ready" : s.status,
    };
  });
  return {
    ok: true,
    status: "saved",
    toastTone: body?.alreadySaved ? "info" : "success",
    toastTitle: body?.alreadySaved ? alreadySavedToast : "Đã lưu vào thư viện",
  };
}

useAuthStore.subscribe((state, prev) => {
  if (prev.authGate !== null && state.authGate === null && !state.user) {
    usePersonalLibraryStore.getState().setPendingAuthSave(null);
  }
});
