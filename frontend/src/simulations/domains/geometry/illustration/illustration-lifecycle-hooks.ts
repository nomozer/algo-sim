/**
 * Dependency-free lifecycle hooks for Private Library illustration caches.
 *
 * Keeps `src/state/library.ts` (part of the eager landing bundle via `store.ts`)
 * strictly decoupled from `library-illustration-client.ts`, `illustration-cache.ts`,
 * `illustration-renderer.ts`, and `scene3d-model.ts` so `svg-illustration/2` stays
 * strictly isolated inside the lazy `LibraryView` chunk.
 */

const resetHandlers = new Set<() => void>();
const evictHandlers = new Set<(savedId: number) => void>();

export function registerPrivateIllustrationResetHandler(handler: () => void): () => void {
  resetHandlers.add(handler);
  return () => {
    resetHandlers.delete(handler);
  };
}

export function clearRegisteredPrivateIllustrations(): void {
  for (const handler of resetHandlers) {
    try {
      handler();
    } catch {
      /* ignore individual listener failure */
    }
  }
}

export function registerPrivateIllustrationEvictHandler(
  handler: (savedId: number) => void,
): () => void {
  evictHandlers.add(handler);
  return () => {
    evictHandlers.delete(handler);
  };
}

export function evictRegisteredPrivateIllustration(savedId: number): void {
  for (const handler of evictHandlers) {
    try {
      handler(savedId);
    } catch {
      /* ignore individual listener failure */
    }
  }
}
