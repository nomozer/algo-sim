/**
 * Non-blocking, idempotent dynamic-import prefetcher for the 3D simulation workspace chunks
 * (`SimulationWorkspace`, `SimulationControls`, and their transitive `vendor-three` chunk).
 *
 * Design invariants (Phase D.2 P9):
 * - NEVER called on Landing, Auth, or Admin routes (zero eager Three.js on non-simulation views).
 * - Triggered ONLY right as a valid user submission dispatches `POST /api/analyze`, overlapping
 *   bundle download with backend computation without mounting React or creating a WebGL context.
 * - Reuses the exact same in-flight/resolved module promises as `LazySimulationWorkspace` and
 *   `LazySimulationControls` in `App.tsx` (zero duplicate network fetches).
 * - Clears cached promise on rejection so `lazyWithRetry` retry semantics stay 100% intact, and
 *   swallows prefetch errors so prefetch can never fail or delay `/api/analyze`.
 */

type SimulationWorkspaceModule = typeof import("../components/SimulationWorkspace");
type SimulationControlsModule = typeof import("../components/SimulationControls");

let workspacePromise: Promise<SimulationWorkspaceModule> | null = null;
let controlsPromise: Promise<SimulationControlsModule> | null = null;
let prefetchCount = 0;

export function loadSimulationWorkspaceModule(): Promise<SimulationWorkspaceModule> {
  if (!workspacePromise) {
    workspacePromise = import("../components/SimulationWorkspace").catch((err) => {
      workspacePromise = null;
      throw err;
    });
  }
  return workspacePromise;
}

export function loadSimulationControlsModule(): Promise<SimulationControlsModule> {
  if (!controlsPromise) {
    controlsPromise = import("../components/SimulationControls").catch((err) => {
      controlsPromise = null;
      throw err;
    });
  }
  return controlsPromise;
}

/**
 * Fire-and-forget chunk prefetch invoked when the user submits a valid problem to `/api/analyze`.
 * Safe to call repeatedly: subsequent calls reuse the existing in-flight or settled module promises.
 */
export function prefetchSimulationWorkspaceChunks(): void {
  prefetchCount += 1;
  try {
    void loadSimulationWorkspaceModule().catch(() => {
      /* Prefetch failure is strictly non-fatal; lazyWithRetry handles real render retries. */
    });
    void loadSimulationControlsModule().catch(() => {
      /* Prefetch failure is strictly non-fatal; lazyWithRetry handles real render retries. */
    });
  } catch {
    /* Never allow synchronous prefetch errors to affect problem submission. */
  }
}

export function getSimulationPrefetchMetricsForTests(): {
  readonly prefetchCalls: number;
  readonly hasWorkspacePromise: boolean;
  readonly hasControlsPromise: boolean;
} {
  return {
    prefetchCalls: prefetchCount,
    hasWorkspacePromise: workspacePromise !== null,
    hasControlsPromise: controlsPromise !== null,
  };
}

export function resetSimulationPrefetchForTests(): void {
  workspacePromise = null;
  controlsPromise = null;
  prefetchCount = 0;
}
