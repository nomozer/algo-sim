import { create } from "zustand";
import { registerPrivateThumbnailCacheClearHandler } from "../../../../state/auth-navigation-context";
import { hopLeScene3D, type Scene3D } from "../scene3d-model";
import { evictIllustrationCacheBySourcePrefix } from "./illustration-cache";
import { markOwnedBatchScene3D } from "./illustration-identity";
import {
  registerPrivateIllustrationEvictHandler,
  registerPrivateIllustrationResetHandler,
} from "./illustration-lifecycle-hooks";

export const MAX_ILLUSTRATION_BATCH_IDS = 24;
export const MAX_BATCH_CONCURRENCY = 2;
export const MAX_STORED_BATCH_ENTRIES = 128;
export const MAX_BATCH_COMMIT_SLICE = 8;
export const ERROR_RETRY_COOLDOWN_MS = 15_000;

export type SavedIllustrationBatchItemStatus =
  | "loading"
  | "ready"
  | "missing_scene"
  | "unavailable"
  | "public_sample_static_svg"
  | "error";

export interface SavedIllustrationBatchEntry {
  readonly savedId: number;
  readonly userId: number;
  readonly status: SavedIllustrationBatchItemStatus;
  readonly availability: "available" | "revoked" | "source_deleted";
  readonly canOpen: boolean;
  readonly illustrationRevision: string | null;
  readonly sourceUpdatedAt: string | null;
  readonly scene3d: Scene3D | null;
  readonly fetchedAt: number;
}

export interface SavedIllustrationBatchRequestItem {
  readonly savedId: number;
  readonly expectedRevision?: string | null;
}

interface LibraryIllustrationStoreState {
  ownerUserId: number | null;
  entries: Record<number, SavedIllustrationBatchEntry>;
  generation: number;
  clearPrivate: () => void;
  abortInFlight: () => void;
  evictSavedId: (savedId: number) => void;
  requestIllustrations: (
    userId: number,
    requests: readonly SavedIllustrationBatchRequestItem[],
  ) => Promise<void>;
}

interface QueuedBatchReq {
  readonly userId: number;
  readonly generation: number;
  readonly savedId: number;
  readonly expectedRevision: string | null | undefined;
  readonly token: number;
  readonly resolveWaiters: Array<() => void>;
}

const activeControllers = new Set<AbortController>();
const pendingQueue = new Map<number, QueuedBatchReq>();
const latestTokenBySavedId = new Map<number, number>();
let activeFetchWorkers = 0;
let nextRequestToken = 0;
let monotonicTick = 0;

function nextTimestamp(): number {
  monotonicTick += 1;
  return Date.now() * 1000 + (monotonicTick % 1000);
}

function flushPendingQueue(): void {
  for (const q of pendingQueue.values()) {
    for (const done of q.resolveWaiters) {
      done();
    }
  }
  pendingQueue.clear();
}

function pruneBatchEntriesLru(
  entries: Record<number, SavedIllustrationBatchEntry>,
  protectedIds: ReadonlySet<number>,
): Record<number, SavedIllustrationBatchEntry> {
  const keys = Object.keys(entries);
  if (keys.length <= MAX_STORED_BATCH_ENTRIES) {
    return entries;
  }
  const evictable = keys
    .map((k) => Number(k))
    .filter((id) => !protectedIds.has(id))
    .sort((a, b) => (entries[a]?.fetchedAt ?? 0) - (entries[b]?.fetchedAt ?? 0));

  const next = { ...entries };
  let size = keys.length;
  for (const id of evictable) {
    if (size <= MAX_STORED_BATCH_ENTRIES) break;
    delete next[id];
    size -= 1;
  }
  return next;
}

function shouldSkipRequest(
  existing: SavedIllustrationBatchEntry | undefined,
  userId: number,
  expectedRevision: string | null | undefined,
): boolean {
  if (!existing || existing.userId !== userId) {
    return false;
  }
  if (existing.status === "loading") {
    if (expectedRevision === undefined) {
      return existing.illustrationRevision === null;
    }
    return typeof expectedRevision === "string"
      && expectedRevision.length > 0
      && existing.illustrationRevision === expectedRevision;
  }
  if (existing.status === "unavailable") {
    return expectedRevision === undefined || expectedRevision === null;
  }
  if (
    existing.status === "ready" ||
    existing.status === "missing_scene" ||
    existing.status === "public_sample_static_svg"
  ) {
    if (expectedRevision === undefined) {
      return existing.illustrationRevision === null;
    }
    return (
      typeof expectedRevision === "string"
      && expectedRevision.length > 0
      && existing.illustrationRevision === expectedRevision
    );
  }
  if (existing.status === "error") {
    const revMatches = (existing.illustrationRevision ?? null) === (expectedRevision ?? null);
    const errorMs = Math.floor(existing.fetchedAt / 1000);
    return revMatches && Date.now() - errorMs < ERROR_RETRY_COOLDOWN_MS;
  }
  return false;
}

function isAbortError(err: unknown): boolean {
  return (
    (err instanceof DOMException && err.name === "AbortError") ||
    (typeof err === "object" &&
      err !== null &&
      "name" in err &&
      (err as { name?: unknown }).name === "AbortError")
  );
}

function settleChunkWaiters(chunk: readonly QueuedBatchReq[]): void {
  for (const item of chunk) {
    for (const done of item.resolveWaiters) {
      done();
    }
  }
}

function yieldAnimationFrame(signal?: AbortSignal): Promise<void> {
  if (
    signal?.aborted
    || typeof window === "undefined"
    || typeof window.requestAnimationFrame !== "function"
  ) {
    return Promise.resolve();
  }
  return new Promise<void>((resolve) => {
    let settled = false;
    let rafId = 0;
    const finish = () => {
      if (settled) return;
      settled = true;
      signal?.removeEventListener("abort", onAbort);
      resolve();
    };
    const onAbort = () => {
      if (typeof window.cancelAnimationFrame === "function" && rafId !== 0) {
        window.cancelAnimationFrame(rafId);
      }
      finish();
    };
    signal?.addEventListener("abort", onAbort, { once: true });
    rafId = window.requestAnimationFrame(() => {
      finish();
    });
  });
}

let mainThreadCommitTail: Promise<void> = Promise.resolve();

async function runSerializedMainThreadWork(
  signal: AbortSignal,
  fn: () => Promise<void>,
): Promise<void> {
  const prev = mainThreadCommitTail;
  const current = prev
    .catch(() => undefined)
    .then(async () => {
      if (signal.aborted) return;
      await fn();
    });
  mainThreadCommitTail = current;
  await current;
  if (mainThreadCommitTail === current) {
    mainThreadCommitTail = Promise.resolve();
  }
}

export const useLibraryIllustrationStore = create<LibraryIllustrationStoreState>((set, get) => {
  const markChunkStatus = (
    chunk: readonly QueuedBatchReq[],
    userId: number,
    startGen: number,
    status: "error",
  ) => {
    if (get().generation !== startGen || get().ownerUserId !== userId) {
      return;
    }
    const ts = nextTimestamp();
    const protectedSet = new Set(chunk.map((c) => c.savedId));
    set((s) => {
      if (s.generation !== startGen || s.ownerUserId !== userId) {
        return s;
      }
      const nextEntries = { ...s.entries };
      let anyWritten = false;
      for (const req of chunk) {
        if (latestTokenBySavedId.get(req.savedId) !== req.token) {
          continue;
        }
        anyWritten = true;
        nextEntries[req.savedId] = {
          savedId: req.savedId,
          userId,
          status,
          availability: "available",
          canOpen: true,
          illustrationRevision: req.expectedRevision ?? null,
          sourceUpdatedAt: null,
          scene3d: null,
          fetchedAt: ts,
        };
      }
      if (!anyWritten) return s;
      return {
        entries: pruneBatchEntriesLru(nextEntries, protectedSet),
      };
    });
  };

  const executeChunk = async (chunk: readonly QueuedBatchReq[]) => {
    const head = chunk[0];
    if (!head) return;
    const { userId, generation: startGen } = head;
    if (get().generation !== startGen || get().ownerUserId !== userId) {
      settleChunkWaiters(chunk);
      return;
    }

    const controller = new AbortController();
    activeControllers.add(controller);
    try {
      const res = await fetch("/api/library/saved/illustrations", {
        method: "POST",
        credentials: "include",
        headers: {
          "Content-Type": "application/json",
        },
        body: JSON.stringify({
          savedIds: chunk.map((c) => c.savedId),
        }),
        signal: controller.signal,
      });

      if (controller.signal.aborted || get().generation !== startGen || get().ownerUserId !== userId) {
        return;
      }

      if (res.status === 401) {
        get().clearPrivate();
        return;
      }

      if (!res.ok) {
        markChunkStatus(chunk, userId, startGen, "error");
        return;
      }

      const commitSlice = (
        slice: readonly QueuedBatchReq[],
        byId: ReadonlyMap<number, Record<string, unknown>>,
        ts: number,
        protectedSet: ReadonlySet<number>,
      ) => {
        set((s) => {
          if (s.generation !== startGen || s.ownerUserId !== userId) {
            return s;
          }
          const nextEntries = { ...s.entries };
          let anyWritten = false;
          for (const req of slice) {
            // §15.1, §15.2, §15.5: Drop response if superseded by newer revision/token or evicted by unsave/revoke
            if (latestTokenBySavedId.get(req.savedId) !== req.token) {
              continue;
            }

            const rec = byId.get(req.savedId);
            if (!rec) {
              evictIllustrationCacheBySourcePrefix(`saved:${req.savedId}:`);
              anyWritten = true;
              nextEntries[req.savedId] = {
                savedId: req.savedId,
                userId,
                status: "unavailable",
                availability: "source_deleted",
                canOpen: false,
                illustrationRevision: null,
                sourceUpdatedAt: null,
                scene3d: null,
                fetchedAt: ts,
              };
              continue;
            }

            const rawAvail = rec.availability;
            const availability: "available" | "revoked" | "source_deleted" =
              rawAvail === "revoked" || rawAvail === "source_deleted" ? rawAvail : "available";
            const illStatus = rec.illustrationStatus;
            const rev = typeof rec.illustrationRevision === "string" ? rec.illustrationRevision : null;
            const updatedAt = typeof rec.sourceUpdatedAt === "string" ? rec.sourceUpdatedAt : null;

            if (availability !== "available" || illStatus === "unavailable") {
              evictIllustrationCacheBySourcePrefix(`saved:${req.savedId}:`);
              anyWritten = true;
              nextEntries[req.savedId] = {
                savedId: req.savedId,
                userId,
                status: "unavailable",
                availability: availability === "available" ? "source_deleted" : availability,
                canOpen: false,
                illustrationRevision: null,
                sourceUpdatedAt: null,
                scene3d: null,
                fetchedAt: ts,
              };
              continue;
            }

            if (illStatus === "public_sample_static_svg") {
              anyWritten = true;
              nextEntries[req.savedId] = {
                savedId: req.savedId,
                userId,
                status: "public_sample_static_svg",
                availability: "available",
                canOpen: true,
                illustrationRevision: null,
                sourceUpdatedAt: updatedAt,
                scene3d: null,
                fetchedAt: ts,
              };
              continue;
            }

            // Strict revision identity guard: if client requested explicit expectedRevision and server payload
            // carried a conflicting revision string, refuse stale overwrite and keep cache consistent.
            if (
              typeof req.expectedRevision === "string"
              && req.expectedRevision.length > 0
              && rev !== req.expectedRevision
            ) {
              evictIllustrationCacheBySourcePrefix(`saved:${req.savedId}:`);
              if (nextEntries[req.savedId]?.status === "loading") {
                delete nextEntries[req.savedId];
                anyWritten = true;
              }
              continue;
            }

            if (illStatus === "ready" && hopLeScene3D(rec.scene3d)) {
              const existing = s.entries[req.savedId];
              if (existing && existing.illustrationRevision && rev && existing.illustrationRevision !== rev) {
                evictIllustrationCacheBySourcePrefix(`saved:${req.savedId}:`);
              }
              anyWritten = true;
              nextEntries[req.savedId] = {
                savedId: req.savedId,
                userId,
                status: "ready",
                availability: "available",
                canOpen: true,
                illustrationRevision: rev,
                sourceUpdatedAt: updatedAt,
                scene3d: markOwnedBatchScene3D(rec.scene3d as Scene3D),
                fetchedAt: ts,
              };
              continue;
            }

            anyWritten = true;
            nextEntries[req.savedId] = {
              savedId: req.savedId,
              userId,
              status: "missing_scene",
              availability: "available",
              canOpen: Boolean(rec.canOpen ?? true),
              illustrationRevision: null,
              sourceUpdatedAt: updatedAt,
              scene3d: null,
              fetchedAt: ts,
            };
          }

          if (!anyWritten) return s;
          return {
            entries: pruneBatchEntriesLru(nextEntries, protectedSet),
          };
        });
      };

      await runSerializedMainThreadWork(controller.signal, async () => {
        const body = (await res.json().catch(() => null)) as { items?: unknown } | null;
        if (controller.signal.aborted || get().generation !== startGen || get().ownerUserId !== userId) {
          return;
        }

        if (!body || !Array.isArray(body.items)) {
          markChunkStatus(chunk, userId, startGen, "error");
          return;
        }

        const byId = new Map<number, Record<string, unknown>>();
        for (const raw of body.items) {
          if (!raw || typeof raw !== "object") continue;
          const rec = raw as Record<string, unknown>;
          const sid = rec.savedId;
          if (typeof sid === "number" && Number.isInteger(sid) && sid > 0) {
            byId.set(sid, rec);
          }
        }

        const ts = nextTimestamp();
        const protectedSet = new Set(chunk.map((c) => c.savedId));
        const canPaceFrames =
          typeof window !== "undefined" && typeof window.requestAnimationFrame === "function";

        if (!canPaceFrames) {
          commitSlice(chunk, byId, ts, protectedSet);
          return;
        }

        // Separate response JSON decode from React/Zustand commits across animation frames
        if (chunk.length > MAX_BATCH_COMMIT_SLICE) {
          await yieldAnimationFrame(controller.signal);
          for (let offset = 0; offset < chunk.length; offset += MAX_BATCH_COMMIT_SLICE) {
            if (
              controller.signal.aborted
              || get().generation !== startGen
              || get().ownerUserId !== userId
            ) {
              return;
            }
            commitSlice(
              chunk.slice(offset, offset + MAX_BATCH_COMMIT_SLICE),
              byId,
              ts,
              protectedSet,
            );
            await yieldAnimationFrame(controller.signal);
          }
          return;
        }

        await yieldAnimationFrame(controller.signal);
        if (controller.signal.aborted || get().generation !== startGen || get().ownerUserId !== userId) {
          return;
        }
        commitSlice(chunk, byId, ts, protectedSet);
        await yieldAnimationFrame(controller.signal);
      });
    } catch (err) {
      if (isAbortError(err) || controller.signal.aborted) {
        return;
      }
      markChunkStatus(chunk, userId, startGen, "error");
    } finally {
      activeControllers.delete(controller);
      settleChunkWaiters(chunk);
    }
  };

  const pumpQueue = () => {
    const state = get();
    const curUser = state.ownerUserId;
    const curGen = state.generation;
    if (!curUser) {
      flushPendingQueue();
      return;
    }

    while (activeFetchWorkers < MAX_BATCH_CONCURRENCY && pendingQueue.size > 0) {
      const chunk: QueuedBatchReq[] = [];
      for (const [sid, q] of pendingQueue.entries()) {
        if (q.userId !== curUser || q.generation !== curGen) {
          pendingQueue.delete(sid);
          for (const done of q.resolveWaiters) done();
          continue;
        }
        chunk.push(q);
        pendingQueue.delete(sid);
        if (chunk.length >= MAX_ILLUSTRATION_BATCH_IDS) break;
      }
      if (chunk.length === 0) break;

      activeFetchWorkers += 1;
      void executeChunk(chunk).finally(() => {
        activeFetchWorkers = Math.max(0, activeFetchWorkers - 1);
        pumpQueue();
      });
    }
  };

  return {
    ownerUserId: null,
    entries: {},
    generation: 1,

    clearPrivate: () => {
      for (const ctrl of Array.from(activeControllers)) {
        ctrl.abort();
      }
      activeControllers.clear();
      latestTokenBySavedId.clear();
      flushPendingQueue();
      set((s) => ({
        ownerUserId: null,
        entries: {},
        generation: s.generation + 1,
      }));
    },

    abortInFlight: () => {
      const hadQueued = pendingQueue.size > 0;
      if (activeControllers.size === 0 && !hadQueued) return;
      for (const ctrl of Array.from(activeControllers)) {
        ctrl.abort();
      }
      activeControllers.clear();
      flushPendingQueue();
      set((s) => {
        let changed = false;
        const nextEntries: Record<number, SavedIllustrationBatchEntry> = {};
        for (const [key, entry] of Object.entries(s.entries)) {
          const numKey = Number(key);
          if (entry.status === "loading") {
            changed = true;
            latestTokenBySavedId.delete(numKey);
            continue;
          }
          nextEntries[numKey] = entry;
        }
        return {
          generation: s.generation + 1,
          entries: changed ? nextEntries : s.entries,
        };
      });
    },

    evictSavedId: (savedId: number) => {
      latestTokenBySavedId.delete(savedId);
      const queued = pendingQueue.get(savedId);
      if (queued) {
        pendingQueue.delete(savedId);
        for (const done of queued.resolveWaiters) done();
      }
      evictIllustrationCacheBySourcePrefix(`saved:${savedId}:`);
      set((s) => {
        if (!(savedId in s.entries)) return s;
        const next = { ...s.entries };
        delete next[savedId];
        return { entries: next };
      });
    },

    requestIllustrations: async (userId, requests) => {
      if (typeof userId !== "number" || !Number.isInteger(userId) || userId <= 0) {
        return;
      }

      const currentOwner = get().ownerUserId;
      if (currentOwner !== null && currentOwner !== userId) {
        get().clearPrivate();
      } else if (currentOwner !== userId) {
        set({ ownerUserId: userId });
      }

      const startGen = get().generation;
      const deduped: SavedIllustrationBatchRequestItem[] = [];
      const coalescedPromises: Array<Promise<void>> = [];
      const seen = new Set<number>();
      const currentEntries = get().entries;

      for (const req of requests) {
        if (!Number.isInteger(req.savedId) || req.savedId <= 0 || seen.has(req.savedId)) {
          continue;
        }
        seen.add(req.savedId);

        const existingQueue = pendingQueue.get(req.savedId);
        if (
          existingQueue
          && existingQueue.userId === userId
          && existingQueue.generation === startGen
          && (existingQueue.expectedRevision ?? null) === (req.expectedRevision ?? null)
        ) {
          coalescedPromises.push(
            new Promise<void>((res) => {
              existingQueue.resolveWaiters.push(res);
            }),
          );
          continue;
        }

        if (shouldSkipRequest(currentEntries[req.savedId], userId, req.expectedRevision)) {
          continue;
        }
        deduped.push(req);
      }

      if (deduped.length === 0) {
        if (coalescedPromises.length > 0) {
          await Promise.all(coalescedPromises);
        }
        return;
      }

      const loadingNow = nextTimestamp();
      const loadingIds = new Set<number>();
      const newWaiters: Array<Promise<void>> = [...coalescedPromises];

      set((s) => {
        if (s.generation !== startGen || (s.ownerUserId !== null && s.ownerUserId !== userId)) {
          return s;
        }
        const nextEntries = { ...s.entries };
        for (const req of deduped) {
          nextRequestToken += 1;
          const token = nextRequestToken;
          latestTokenBySavedId.set(req.savedId, token);
          loadingIds.add(req.savedId);

          const prevQueued = pendingQueue.get(req.savedId);
          const mergedWaiters = prevQueued ? [...prevQueued.resolveWaiters] : [];
          newWaiters.push(
            new Promise<void>((res) => {
              mergedWaiters.push(res);
            }),
          );
          pendingQueue.set(req.savedId, {
            userId,
            generation: startGen,
            savedId: req.savedId,
            expectedRevision: req.expectedRevision,
            token,
            resolveWaiters: mergedWaiters,
          });

          nextEntries[req.savedId] = {
            savedId: req.savedId,
            userId,
            status: "loading",
            availability: "available",
            canOpen: true,
            illustrationRevision: req.expectedRevision ?? null,
            sourceUpdatedAt: null,
            scene3d: null,
            fetchedAt: loadingNow,
          };
        }
        return {
          ownerUserId: userId,
          entries: pruneBatchEntriesLru(nextEntries, loadingIds),
        };
      });

      pumpQueue();
      if (newWaiters.length > 0) {
        await Promise.all(newWaiters);
      }
    },
  };
});

export function clearPrivateLibraryIllustrations(): void {
  useLibraryIllustrationStore.getState().clearPrivate();
}

export function abortInFlightLibraryIllustrations(): void {
  useLibraryIllustrationStore.getState().abortInFlight();
}

export function evictSavedIllustrationEntry(savedId: number): void {
  useLibraryIllustrationStore.getState().evictSavedId(savedId);
}

registerPrivateThumbnailCacheClearHandler(clearPrivateLibraryIllustrations);
registerPrivateIllustrationResetHandler(clearPrivateLibraryIllustrations);
registerPrivateIllustrationEvictHandler(evictSavedIllustrationEntry);
