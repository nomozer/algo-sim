import { registerPrivateThumbnailCacheClearHandler } from "../../../../state/auth-navigation-context";
import { resolveIllustrationCached } from "./illustration-cache";
import type { IllustrationModeOptions, IllustrationModeResult } from "./illustration-types";

export const FRAME_COMPUTE_BUDGET_MS = 4.0;
export const MAX_COLD_COMPUTES_PER_FRAME = 2;
export const FIRST_FRAME_JIT_COMPUTES = 1;
export const MAX_SYNC_WARM_MOUNTS_PER_FRAME = 4;
export const MAX_WARM_REVEALS_PER_FRAME = 4;

interface PendingIllustrationJob {
  options: IllustrationModeOptions;
  readonly listeners: Set<(res: IllustrationModeResult) => void>;
}

const pendingJobs = new Map<string, PendingIllustrationJob>();
const pendingWarmReveals = new Map<string, () => void>();
let rafHandle: number | null = null;
let hasWarmedJit = false;
let syncWarmMountsInFrame = 0;
let syncWarmResetScheduled = false;

function nowMs(): number {
  return typeof performance !== "undefined" ? performance.now() : Date.now();
}

export function tryClaimSyncWarmMountSlot(): boolean {
  if (!syncWarmResetScheduled) {
    syncWarmResetScheduled = true;
    const reset = () => {
      syncWarmMountsInFrame = 0;
      syncWarmResetScheduled = false;
    };
    if (typeof window !== "undefined" && typeof window.requestAnimationFrame === "function") {
      window.requestAnimationFrame(reset);
    } else if (typeof queueMicrotask === "function") {
      queueMicrotask(reset);
    } else {
      Promise.resolve().then(reset);
    }
  }
  if (syncWarmMountsInFrame >= MAX_SYNC_WARM_MOUNTS_PER_FRAME) {
    return false;
  }
  syncWarmMountsInFrame += 1;
  return true;
}

function flushFrame(): void {
  rafHandle = null;
  if (pendingJobs.size === 0 && pendingWarmReveals.size === 0) {
    return;
  }

  const frameStart = nowMs();

  let revealsRun = 0;
  while (pendingWarmReveals.size > 0 && revealsRun < MAX_WARM_REVEALS_PER_FRAME) {
    if (revealsRun >= 1 && nowMs() - frameStart >= FRAME_COMPUTE_BUDGET_MS) {
      break;
    }
    const nextReveal = pendingWarmReveals.entries().next();
    if (nextReveal.done) break;
    const [key, onReveal] = nextReveal.value;
    pendingWarmReveals.delete(key);
    revealsRun += 1;
    try {
      onReveal();
    } catch {
      /* ignore individual reveal listener error */
    }
  }

  const limit = hasWarmedJit ? MAX_COLD_COMPUTES_PER_FRAME : FIRST_FRAME_JIT_COMPUTES;
  let jobsRun = 0;

  if (revealsRun === 0) {
    while (pendingJobs.size > 0 && jobsRun < limit) {
      if (jobsRun >= 1 && nowMs() - frameStart >= FRAME_COMPUTE_BUDGET_MS) {
        break;
      }
      const nextEntry = pendingJobs.entries().next();
      if (nextEntry.done) break;
      const [key, job] = nextEntry.value;
      pendingJobs.delete(key);

      const res = resolveIllustrationCached(job.options);
      hasWarmedJit = true;
      jobsRun += 1;

      for (const listener of Array.from(job.listeners)) {
        try {
          listener(res);
        } catch {
          /* ignore individual listener error */
        }
      }
    }
  }

  if (pendingJobs.size > 0 || pendingWarmReveals.size > 0) {
    scheduleNextFrame();
  }
}

function scheduleNextFrame(): void {
  if (rafHandle !== null || (pendingJobs.size === 0 && pendingWarmReveals.size === 0)) {
    return;
  }
  if (typeof window !== "undefined" && typeof window.requestAnimationFrame === "function") {
    rafHandle = window.requestAnimationFrame(() => {
      flushFrame();
    });
  } else {
    flushFrame();
  }
}

export function enqueueWarmIllustrationReveal(key: string, onReveal: () => void): () => void {
  pendingWarmReveals.set(key, onReveal);
  scheduleNextFrame();
  return () => {
    if (pendingWarmReveals.get(key) === onReveal) {
      pendingWarmReveals.delete(key);
    }
    if (
      pendingJobs.size === 0
      && pendingWarmReveals.size === 0
      && rafHandle !== null
      && typeof window !== "undefined"
      && typeof window.cancelAnimationFrame === "function"
    ) {
      window.cancelAnimationFrame(rafHandle);
      rafHandle = null;
    }
  };
}

export function enqueueIllustrationRender(
  key: string,
  options: IllustrationModeOptions,
  onResult: (res: IllustrationModeResult) => void,
): () => void {
  let job = pendingJobs.get(key);
  if (job) {
    job.options = options;
    job.listeners.add(onResult);
  } else {
    job = {
      options,
      listeners: new Set([onResult]),
    };
    pendingJobs.set(key, job);
  }
  scheduleNextFrame();
  return () => {
    cancelIllustrationRender(key, onResult);
  };
}

export function cancelIllustrationRender(
  key: string,
  onResult: (res: IllustrationModeResult) => void,
): void {
  const job = pendingJobs.get(key);
  if (!job) return;
  job.listeners.delete(onResult);
  if (job.listeners.size === 0) {
    pendingJobs.delete(key);
  }
  if (
    pendingJobs.size === 0
    && pendingWarmReveals.size === 0
    && rafHandle !== null
    && typeof window !== "undefined"
    && typeof window.cancelAnimationFrame === "function"
  ) {
    window.cancelAnimationFrame(rafHandle);
    rafHandle = null;
  }
}

export function clearPrivateIllustrationScheduler(): void {
  for (const key of Array.from(pendingJobs.keys())) {
    if (key.startsWith("private:")) {
      pendingJobs.delete(key);
    }
  }
  for (const key of Array.from(pendingWarmReveals.keys())) {
    if (key.startsWith("private:")) {
      pendingWarmReveals.delete(key);
    }
  }
  if (
    pendingJobs.size === 0
    && pendingWarmReveals.size === 0
    && rafHandle !== null
    && typeof window !== "undefined"
    && typeof window.cancelAnimationFrame === "function"
  ) {
    window.cancelAnimationFrame(rafHandle);
    rafHandle = null;
  }
}

registerPrivateThumbnailCacheClearHandler(clearPrivateIllustrationScheduler);

export function clearAllIllustrationSchedulerForTest(): void {
  pendingJobs.clear();
  pendingWarmReveals.clear();
  syncWarmMountsInFrame = 0;
  syncWarmResetScheduled = false;
  if (
    rafHandle !== null
    && typeof window !== "undefined"
    && typeof window.cancelAnimationFrame === "function"
  ) {
    window.cancelAnimationFrame(rafHandle);
  }
  rafHandle = null;
  hasWarmedJit = false;
}

export function getIllustrationSchedulerStats(): {
  readonly pendingCount: number;
  readonly pendingWarmRevealCount: number;
  readonly hasWarmedJit: boolean;
} {
  return {
    pendingCount: pendingJobs.size,
    pendingWarmRevealCount: pendingWarmReveals.size,
    hasWarmedJit,
  };
}
