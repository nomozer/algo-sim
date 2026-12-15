import { registerPrivateThumbnailCacheClearHandler } from "../../../../state/auth-navigation-context";
import {
  computeIllustrationFingerprint,
  getMemoizedIllustrationFingerprint,
  resolveIllustrationState,
  resolveIllustrationScope,
} from "./illustration-identity";
import { renderIllustrationMode } from "./illustration-renderer";
import {
  ILLUSTRATION_PIPELINE_VERSION,
  ILLUSTRATION_PRESENTATION_REVISION,
  type IllustrationModeOptions,
  type IllustrationModeResult,
} from "./illustration-types";

const MAX_ILLUSTRATION_CACHE_ENTRIES = 64;
const CACHE_PIPELINE_TAG = `${ILLUSTRATION_PIPELINE_VERSION}@${ILLUSTRATION_PRESENTATION_REVISION}`;

const illustrationCache = new Map<string, IllustrationModeResult>();
let privateIllustrationGeneration = 1;
let cacheHits = 0;
let cacheMisses = 0;

export function getPrivateIllustrationCacheGeneration(): number {
  return privateIllustrationGeneration;
}

export function buildIllustrationCacheKey(params: {
  readonly scope: "public" | `private:${string}`;
  readonly sourceId: string;
  readonly revisionKey?: string | null;
  readonly fingerprint: string;
}): string {
  return [
    params.scope,
    CACHE_PIPELINE_TAG,
    params.sourceId,
    params.revisionKey ?? "",
    params.fingerprint,
  ].join("|");
}

export function buildIllustrationLookupKey(options: IllustrationModeOptions): string | null {
  if (!options.scene) {
    return null;
  }
  const sourceKind = options.sourceKind ?? "personal_history";
  const sourceId = options.sourceId ?? "inline";
  const scope = resolveIllustrationScope(sourceKind, options.userId);
  let fingerprint = "no-scene";
  try {
    const state = resolveIllustrationState(options.scene, options.stepIndex);
    fingerprint = computeIllustrationFingerprint(options.scene, state.renderStepIndex);
  } catch {
    return null;
  }
  return buildIllustrationCacheKey({
    scope,
    sourceId,
    revisionKey: options.revisionKey,
    fingerprint,
  });
}

export function peekIllustrationCachedByKey(key: string): IllustrationModeResult | null {
  if (!key) {
    return null;
  }
  const cached = illustrationCache.get(key);
  if (!cached) {
    return null;
  }
  cacheHits += 1;
  // Refresh LRU recency
  illustrationCache.delete(key);
  illustrationCache.set(key, cached);
  return cached;
}

export function peekIllustrationCachedIfMemoized(
  options: IllustrationModeOptions,
): IllustrationModeResult | null {
  if (options.bypassCache || !options.scene) {
    return null;
  }
  let state;
  try {
    state = resolveIllustrationState(options.scene, options.stepIndex);
  } catch {
    return null;
  }
  const fp = getMemoizedIllustrationFingerprint(options.scene, state.renderStepIndex);
  if (!fp) {
    return null;
  }
  const key = buildIllustrationCacheKey({
    scope: resolveIllustrationScope(options.sourceKind ?? "personal_history", options.userId),
    sourceId: options.sourceId ?? "inline",
    revisionKey: options.revisionKey,
    fingerprint: fp,
  });
  return peekIllustrationCachedByKey(key);
}

export function peekIllustrationCached(options: IllustrationModeOptions): IllustrationModeResult | null {
  if (options.bypassCache || !options.scene) {
    return null;
  }
  const key = buildIllustrationLookupKey(options);
  if (!key) {
    return null;
  }
  return peekIllustrationCachedByKey(key);
}

export function clearPrivateIllustrationCache(): void {
  privateIllustrationGeneration += 1;
  for (const k of Array.from(illustrationCache.keys())) {
    if (k.startsWith("private:")) {
      illustrationCache.delete(k);
    }
  }
}

export function evictIllustrationCacheBySourcePrefix(sourceIdPrefix: string): number {
  if (!sourceIdPrefix) return 0;
  let removed = 0;
  for (const k of Array.from(illustrationCache.keys())) {
    const parts = k.split("|");
    if (parts[2]?.startsWith(sourceIdPrefix)) {
      illustrationCache.delete(k);
      removed += 1;
    }
  }
  return removed;
}

registerPrivateThumbnailCacheClearHandler(clearPrivateIllustrationCache);

export function clearAllIllustrationCacheForTest(): void {
  privateIllustrationGeneration += 1;
  illustrationCache.clear();
  cacheHits = 0;
  cacheMisses = 0;
}

export function getIllustrationCacheStats(): {
  readonly size: number;
  readonly maxEntries: number;
  readonly privateGeneration: number;
  readonly hits: number;
  readonly misses: number;
  readonly approxBytes: number;
} {
  let approxBytes = 0;
  for (const [key, val] of illustrationCache.entries()) {
    approxBytes += key.length * 2;
    if (val.ok) {
      approxBytes += val.svgMarkup.length * 2 + val.plan.primitives.length * 96 + 256;
    } else {
      approxBytes += 128;
    }
  }
  return {
    size: illustrationCache.size,
    maxEntries: MAX_ILLUSTRATION_CACHE_ENTRIES,
    privateGeneration: privateIllustrationGeneration,
    hits: cacheHits,
    misses: cacheMisses,
    approxBytes,
  };
}

/**
 * Resolve & memoize an `Illustration Mode` presentation plan in memory with strict
 * `public` vs `private:${userId}` scope separation, revision keying, and logout clearing.
 */
export function resolveIllustrationCached(options: IllustrationModeOptions): IllustrationModeResult {
  if (!options.scene) {
    return renderIllustrationMode(options);
  }

  const key = buildIllustrationLookupKey(options);
  if (!key) {
    return renderIllustrationMode(options);
  }
  if (!options.bypassCache) {
    const cached = illustrationCache.get(key);
    if (cached) {
      cacheHits += 1;
      // Refresh LRU recency
      illustrationCache.delete(key);
      illustrationCache.set(key, cached);
      return cached;
    }
  }

  cacheMisses += 1;
  const result = renderIllustrationMode(options);

  if (!options.bypassCache) {
    if (illustrationCache.has(key)) {
      illustrationCache.delete(key);
    } else if (illustrationCache.size >= MAX_ILLUSTRATION_CACHE_ENTRIES) {
      const oldestKey = illustrationCache.keys().next().value;
      if (oldestKey !== undefined) {
        illustrationCache.delete(oldestKey);
      }
    }
    illustrationCache.set(key, result);
  }

  return result;
}
