import React from "react";
import { renderToStaticMarkup } from "react-dom/server";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import publicSamplesJson from "../../../../data/advanced-geometry-samples.json";
import legacySamplesJson from "../../../../data/geometry-samples.json";
import { clearRegisteredPrivateThumbnailCaches } from "../../../../state/auth-navigation-context";
import { HISTORY_SCHEMA_VERSION, type HistoryItem } from "../../../../state/history";
import type { Domain, SimulationEnvelope } from "../../../types";
import type { Scene3D } from "../scene3d-model";
import { IllustrationSurface } from "./IllustrationSurface";
import {
  clearAllIllustrationCacheForTest,
  getIllustrationCacheStats,
  resolveIllustrationCached,
} from "./illustration-cache";
import {
  abortInFlightLibraryIllustrations,
  clearPrivateLibraryIllustrations,
  evictSavedIllustrationEntry,
  MAX_BATCH_CONCURRENCY,
  MAX_ILLUSTRATION_BATCH_IDS,
  useLibraryIllustrationStore,
  type SavedIllustrationBatchEntry,
} from "./library-illustration-client";
import {
  extractValidScene3DFromEnvelope,
  hasExactRevisionMatch,
  resolveSavedItemIllustrationScene,
  type HistoryItemResolverInput,
  type SavedItemResolverInput,
} from "./saved-illustration-resolver";

type SampleWithSceneEnvelope = SimulationEnvelope & { scene3d?: unknown };

const pubSamples = (publicSamplesJson as unknown as {
  samples: Array<{
    id: string;
    envelope: SampleWithSceneEnvelope;
  }>;
}).samples;

const legacySamples = (legacySamplesJson as unknown as {
  samples: Array<{
    id: string;
    envelope: SampleWithSceneEnvelope;
  }>;
}).samples;

function makeHistoryItem(
  overrides: Partial<HistoryItem> & {
    id: string;
    envelope: SimulationEnvelope;
    illustrationRevision?: string | null;
  },
): HistoryItemResolverInput & HistoryItem {
  const now = 1_765_000_000_000;
  return {
    schemaVersion: HISTORY_SCHEMA_VERSION,
    title: overrides.title ?? "Mô phỏng hình học",
    simulationId: overrides.simulationId ?? "generic.semantic_program",
    domain: overrides.domain ?? "geometry",
    originalInput: overrides.originalInput ?? null,
    createdAt: overrides.createdAt ?? now,
    updatedAt: overrides.updatedAt ?? now,
    lastViewedAt: overrides.lastViewedAt ?? now,
    lastCursor: overrides.lastCursor ?? null,
    visualMode: overrides.visualMode ?? "3d",
    ...overrides,
  };
}

function makeSavedItem(
  overrides: Partial<SavedItemResolverInput> & { id: number },
): SavedItemResolverInput {
  return {
    sourceKind: "personal_history",
    sourceRef: `hist-${overrides.id}`,
    sampleId: null,
    simulationId: "generic.semantic_program",
    solidFamily: "pyramid",
    stepCount: 8,
    availability: "available",
    canOpen: true,
    savedAt: "2026-12-06T03:00:00Z",
    updatedAt: "2026-12-06T03:00:00Z",
    ...overrides,
  };
}

describe("Saved Library Illustration Data-Availability, Isolation & Surface Contracts", () => {
  beforeEach(() => {
    clearAllIllustrationCacheForTest();
    clearPrivateLibraryIllustrations();
  });

  afterEach(() => {
    vi.unstubAllGlobals();
    clearPrivateLibraryIllustrations();
  });

  it("extractValidScene3DFromEnvelope extracts valid top-level and config.scene3d without inventing defaults", () => {
    const validScene = pubSamples[0]!.envelope.scene3d as Scene3D;
    expect(extractValidScene3DFromEnvelope({ scene3d: validScene })).toBe(validScene);
    expect(extractValidScene3DFromEnvelope({ config: { scene3d: validScene } })).toBe(validScene);
    expect(extractValidScene3DFromEnvelope(null)).toBeNull();
    expect(extractValidScene3DFromEnvelope({ scene3d: { dimension: 2, objects: [] } })).toBeNull();
    expect(extractValidScene3DFromEnvelope({ scene3d: { dimension: 3, objects: null } })).toBeNull();
  });

  it("covers all 11 availability & precedence scenarios fail-closed without network calls", () => {
    const histEnvelope = pubSamples[0]!.envelope;
    const tabEnvelope = pubSamples[1]!.envelope;
    const sharedScene = pubSamples[6]!.envelope.scene3d as Scene3D;

    const historyItems = [
      makeHistoryItem({
        id: "hist-in-store",
        illustrationRevision: "rev-in-store-1",
        envelope: histEnvelope,
        updatedAt: 1765000001000,
      }),
      makeHistoryItem({
        id: "hist-bad-domain",
        domain: "physics",
        illustrationRevision: "rev-bad",
        envelope: { ...histEnvelope, domain: "physics" as unknown as Domain },
      }),
      makeHistoryItem({
        id: "hist-bad-sim",
        simulationId: "other.sim",
        illustrationRevision: "rev-bad",
        envelope: { ...histEnvelope, simulation_id: "other.sim" },
      }),
      makeHistoryItem({
        id: "hist-corrupt-scene",
        illustrationRevision: "rev-bad",
        envelope: { ...histEnvelope, scene3d: undefined, config: {} } as SimulationEnvelope,
      }),
    ];

    // 1. Unauthenticated fails closed even if history/workspace contains matching entry
    const unauth = resolveSavedItemIllustrationScene(
      makeSavedItem({ id: 1, sourceRef: "hist-in-store" }),
      { authUserId: null, historyItems },
    );
    expect(unauth.scene).toBeNull();
    expect(unauth.reason).toBe("unauthenticated");

    // 2. Unavailable / revoked / source_deleted items return unavailable_item
    const revoked = resolveSavedItemIllustrationScene(
      makeSavedItem({ id: 2, sourceRef: "hist-in-store", availability: "revoked", canOpen: false }),
      { authUserId: 101, historyItems },
    );
    expect(revoked.scene).toBeNull();
    expect(revoked.reason).toBe("unavailable_item");

    const sourceDeleted = resolveSavedItemIllustrationScene(
      makeSavedItem({ id: 3, sourceRef: "hist-in-store", availability: "source_deleted", canOpen: false }),
      { authUserId: 101, historyItems },
    );
    expect(sourceDeleted.scene).toBeNull();
    expect(sourceDeleted.reason).toBe("unavailable_item");

    // 3. public_sample preserves static SVG path and never triggers dynamic SVG
    const pubSaved = resolveSavedItemIllustrationScene(
      makeSavedItem({
        id: 4,
        sourceKind: "public_sample",
        sourceRef: "cube-hexagonal-plane-section",
        sampleId: "lap-phuong-thiet-dien-bat-ky",
      }),
      { authUserId: 101, historyItems },
    );
    expect(pubSaved.scene).toBeNull();
    expect(pubSaved.reason).toBe("public_sample_static_svg");

    // 4. Workspace tab takes precedence by savedItemId or historyId ONLY with exact revision match
    const byTabSavedId = resolveSavedItemIllustrationScene(
      makeSavedItem({ id: 5, sourceRef: "hist-in-store", illustrationRevision: "rev-tab-a" }),
      {
        authUserId: 101,
        historyItems,
        workspaceTabs: [
          {
            id: "tab-a",
            historyId: null,
            savedItemId: 5,
            illustrationRevision: "rev-tab-a",
            active: { envelope: tabEnvelope },
          },
        ],
      },
    );
    expect(byTabSavedId.reason).toBe("available_workspace_tab");
    expect(byTabSavedId.scene).toBe(tabEnvelope.scene3d);
    expect(byTabSavedId.revisionKey).toContain(":tab:tab-a:rev-tab-a");

    const byTabHistId = resolveSavedItemIllustrationScene(
      makeSavedItem({
        id: 6,
        sourceRef: "hist-dp2-deleted-from-hist-but-open",
        illustrationRevision: "rev-tab-b",
      }),
      {
        authUserId: 101,
        historyItems,
        workspaceTabs: [
          {
            id: "tab-b",
            historyId: "hist-dp2-deleted-from-hist-but-open",
            savedItemId: null,
            illustrationRevision: "rev-tab-b",
            active: { envelope: tabEnvelope },
          },
        ],
      },
    );
    expect(byTabHistId.reason).toBe("available_workspace_tab");
    expect(byTabHistId.scene).toBe(tabEnvelope.scene3d);

    // 5. History store top-30 hydration succeeds with exact revisionKey
    const fromHistory = resolveSavedItemIllustrationScene(
      makeSavedItem({ id: 7, sourceRef: "hist-in-store", illustrationRevision: "rev-in-store-1" }),
      { authUserId: 101, historyItems },
    );
    expect(fromHistory.reason).toBe("available_history_store");
    expect(fromHistory.scene).toBe(histEnvelope.scene3d);
    expect(fromHistory.revisionKey).toContain(":hist:rev-in-store-1");

    // 6. DP-2 / DP-3 (deleted from History or evicted beyond top-30) stays missing (no backend revival)
    const dp2OrDp3 = resolveSavedItemIllustrationScene(
      makeSavedItem({ id: 8, sourceRef: "hist-missing-outside-top30" }),
      { authUserId: 101, historyItems },
    );
    expect(dp2OrDp3.scene).toBeNull();
    expect(dp2OrDp3.reason).toBe("personal_history_missing_scene3d");

    // 7. shared_link succeeds ONLY when SharedViewer snapshot matches shareId, exact revision & geometry sim
    const sharedOpen = resolveSavedItemIllustrationScene(
      makeSavedItem({
        id: 9,
        sourceKind: "shared_link",
        sourceRef: "share-ok-1",
        illustrationRevision: "share:ok-1",
      }),
      {
        authUserId: 101,
        historyItems,
        sharedViewerRecord: {
          shareId: "share-ok-1",
          illustrationRevision: "share:ok-1",
          snapshot: { domain: "geometry", simulationId: "generic.semantic_program", scene3d: sharedScene },
        },
      },
    );
    expect(sharedOpen.reason).toBe("available_shared_viewer");
    expect(sharedOpen.scene).toBe(sharedScene);

    // 8. shared_link without open viewer stays cleanly missing
    const sharedClosed = resolveSavedItemIllustrationScene(
      makeSavedItem({ id: 10, sourceKind: "shared_link", sourceRef: "share-closed-1" }),
      { authUserId: 101, historyItems, sharedViewerRecord: null },
    );
    expect(sharedClosed.scene).toBeNull();
    expect(sharedClosed.reason).toBe("shared_link_missing_scene3d");

    // 9. domain/simulationId mismatch or corrupt scene fails safely to invalid_or_missing_scene3d
    for (const badRef of ["hist-bad-domain", "hist-bad-sim", "hist-corrupt-scene"]) {
      const badRes = resolveSavedItemIllustrationScene(
        makeSavedItem({ id: 11, sourceRef: badRef, illustrationRevision: "rev-bad" }),
        { authUserId: 101, historyItems },
      );
      expect(badRes.scene, badRef).toBeNull();
      expect(badRes.reason, badRef).toBe("invalid_or_missing_scene3d");
    }
  });

  it("renders IllustrationSurface fallback first then upgrades reactively when history arrives, isolating cross-account & revision caches", () => {
    const pyramidItem = makeSavedItem({
      id: 501,
      sourceRef: "shared-ref",
      solidFamily: "cylinder",
      illustrationRevision: "hist:rev501-a",
    });
    const pyramidScene = pubSamples[0]!.envelope.scene3d as Scene3D;
    const cylinderScene = legacySamples.find((s) => s.id === "tru-truc-xien")!.envelope.scene3d as Scene3D;

    // Step 1: Cold start before /api/history arrives -> GeometryFamilyIcon fallback
    const beforeRes = resolveSavedItemIllustrationScene(pyramidItem, {
      authUserId: 101,
      historyItems: [],
    });
    const fallbackHtml = renderToStaticMarkup(
      React.createElement(IllustrationSurface, {
        scene: beforeRes.scene,
        solidFamily: pyramidItem.solidFamily,
        sourceKind: pyramidItem.sourceKind,
        sourceId: beforeRes.sourceId,
        revisionKey: beforeRes.revisionKey,
        userId: 101,
        ariaLabel: "Card 501",
      }),
    );
    expect(fallbackHtml).toContain('data-illustration-status="fallback"');
    expect(fallbackHtml).not.toContain("<canvas");

    // Step 2: Delayed history arrives -> IllustrationSurface renders ready adaptive SVG
    const afterRes = resolveSavedItemIllustrationScene(pyramidItem, {
      authUserId: 101,
      historyItems: [
        makeHistoryItem({
          id: "shared-ref",
          illustrationRevision: "hist:rev501-a",
          updatedAt: 1000,
          envelope: { ...pubSamples[0]!.envelope, scene3d: pyramidScene } as SampleWithSceneEnvelope,
        }),
      ],
    });
    const userAHtml = renderToStaticMarkup(
      React.createElement(IllustrationSurface, {
        scene: afterRes.scene,
        solidFamily: pyramidItem.solidFamily,
        sourceKind: pyramidItem.sourceKind,
        sourceId: afterRes.sourceId,
        revisionKey: afterRes.revisionKey,
        userId: 101,
        ariaLabel: "Card 501",
      }),
    );
    expect(userAHtml).toContain('data-illustration-status="ready"');

    // Step 3: Revised simulation updates revisionKey & output cleanly
    const revRes = resolveSavedItemIllustrationScene(
      makeSavedItem({
        id: 501,
        sourceRef: "shared-ref",
        illustrationRevision: "hist:rev501-b",
        updatedAt: "2026-12-06T05:00:00Z",
        stepCount: 9,
      }),
      {
        authUserId: 101,
        historyItems: [
          makeHistoryItem({
            id: "shared-ref",
            illustrationRevision: "hist:rev501-b",
            updatedAt: 2000,
            envelope: { ...pubSamples[0]!.envelope, scene3d: cylinderScene } as SampleWithSceneEnvelope,
          }),
        ],
      },
    );
    const revHtml = renderToStaticMarkup(
      React.createElement(IllustrationSurface, {
        scene: revRes.scene,
        solidFamily: "cylinder",
        sourceKind: "personal_history",
        sourceId: revRes.sourceId,
        revisionKey: revRes.revisionKey,
        userId: 101,
        ariaLabel: "Card 501",
      }),
    );
    expect(revHtml).toContain('data-illustration-status="ready"');
    expect(revHtml).not.toBe(userAHtml);

    // Step 4: Logout clears ALL private entries while keeping public cache untouched
    resolveIllustrationCached({
      scene: pyramidScene,
      sourceKind: "public_sample",
      sourceId: "pub-1",
      userId: null,
    });
    expect(getIllustrationCacheStats().size).toBeGreaterThanOrEqual(3);
    clearRegisteredPrivateThumbnailCaches();
    expect(getIllustrationCacheStats().size).toBe(1);

    // Step 5: User B reusing same savedId=501 + sourceRef="shared-ref" never receives User A's cached output
    const userBCached = resolveIllustrationCached({
      scene: cylinderScene,
      sourceKind: "personal_history",
      sourceId: afterRes.sourceId,
      revisionKey: afterRes.revisionKey,
      userId: 202,
    });
    expect(userBCached.ok).toBe(true);
    if (userBCached.ok) {
      expect(userBCached.svgMarkup).not.toContain("(MNP)");
    }
  });

  it("resolves DP-2, DP-3, and shared_link from batchEntry and prevents stale local History from overriding server revision", () => {
    const staleScene = pubSamples[0]!.envelope.scene3d as Scene3D;
    const freshScene = pubSamples[1]!.envelope.scene3d as Scene3D;
    const sharedScene = pubSamples[6]!.envelope.scene3d as Scene3D;

    const itemUpdated = makeSavedItem({
      id: 601,
      sourceKind: "personal_history",
      sourceRef: "h-updated",
      illustrationRevision: "hist:freshrev12345678",
      sourceUpdatedAt: "2026-12-06T08:00:00Z",
    });
    const staleLocalHistory = [
      makeHistoryItem({
        id: "h-updated",
        updatedAt: Date.parse("2026-12-06T07:00:00Z"),
        envelope: { ...pubSamples[0]!.envelope, scene3d: staleScene } as SampleWithSceneEnvelope,
      }),
    ];

    // Before batch arrives, stale local History is rejected because sourceUpdatedAt is newer
    const beforeBatch = resolveSavedItemIllustrationScene(itemUpdated, {
      authUserId: 101,
      historyItems: staleLocalHistory,
    });
    expect(beforeBatch.scene).toBeNull();
    expect(beforeBatch.reason).toBe("personal_history_missing_scene3d");

    // Authoritative batchEntry supplies fresh Scene3D for DP-2/DP-3/shared_link
    const batchFresh: SavedIllustrationBatchEntry = {
      savedId: 601,
      userId: 101,
      status: "ready",
      availability: "available",
      canOpen: true,
      illustrationRevision: "hist:freshrev12345678",
      sourceUpdatedAt: "2026-12-06T08:00:00Z",
      scene3d: freshScene,
      fetchedAt: Date.now(),
    };
    const afterBatch = resolveSavedItemIllustrationScene(itemUpdated, {
      authUserId: 101,
      historyItems: staleLocalHistory,
      batchEntry: batchFresh,
    });
    expect(afterBatch.reason).toBe("available_library_batch");
    expect(afterBatch.scene).toBe(freshScene);
    expect(afterBatch.revisionKey).toContain(":batch:hist:freshrev12345678");

    const sharedBatchRes = resolveSavedItemIllustrationScene(
      makeSavedItem({
        id: 602,
        sourceKind: "shared_link",
        sourceRef: "share-dp1-ok",
        illustrationRevision: "share:abcd1234abcd1234",
      }),
      {
        authUserId: 101,
        historyItems: [],
        sharedViewerRecord: null,
        batchEntry: {
          savedId: 602,
          userId: 101,
          status: "ready",
          availability: "available",
          canOpen: true,
          illustrationRevision: "share:abcd1234abcd1234",
          sourceUpdatedAt: "2026-12-06T04:00:00Z",
          scene3d: sharedScene,
          fetchedAt: Date.now(),
        },
      },
    );
    expect(sharedBatchRes.reason).toBe("available_library_batch");
    expect(sharedBatchRes.scene).toBe(sharedScene);
  });

  it("chunks > 24 IDs into <= 24 batches with max concurrency <= 2 and zero localStorage access", async () => {
    const validScene = pubSamples[0]!.envelope.scene3d as Scene3D;
    const localStorageSpy = vi.fn(() => null);
    vi.stubGlobal("localStorage", {
      getItem: localStorageSpy,
      setItem: localStorageSpy,
      removeItem: localStorageSpy,
      clear: localStorageSpy,
    });

    let active = 0;
    let maxActive = 0;
    const chunkSizes: number[] = [];

    vi.stubGlobal(
      "fetch",
      vi.fn(async (_url: string, init?: RequestInit) => {
        active += 1;
        maxActive = Math.max(maxActive, active);
        const body = JSON.parse(String(init?.body ?? "{}")) as { savedIds: number[] };
        chunkSizes.push(body.savedIds.length);
        await new Promise((r) => setTimeout(r, 10));
        active -= 1;
        return new Response(
          JSON.stringify({
            items: body.savedIds.map((sid) => ({
              savedId: sid,
              sourceKind: "personal_history",
              availability: "available",
              canOpen: true,
              simulationId: "generic.semantic_program",
              solidFamily: "pyramid",
              illustrationRevision: `hist:${sid}`,
              sourceUpdatedAt: "2026-12-06T08:00:00Z",
              illustrationStatus: "ready",
              scene3d: validScene,
            })),
            maxBatchSize: MAX_ILLUSTRATION_BATCH_IDS,
          }),
          { status: 200, headers: { "Content-Type": "application/json" } },
        );
      }),
    );

    const requests = Array.from({ length: 50 }, (_, idx) => ({
      savedId: idx + 1,
      expectedRevision: `hist:${idx + 1}`,
    }));
    await useLibraryIllustrationStore.getState().requestIllustrations(101, requests);

    expect(chunkSizes).toEqual([24, 24, 2]);
    expect(maxActive).toBeLessThanOrEqual(2);
    const entries = useLibraryIllustrationStore.getState().entries;
    expect(Object.keys(entries)).toHaveLength(50);
    expect(entries[1]?.status).toBe("ready");
    expect(entries[50]?.scene3d).toEqual(validScene);
    expect(localStorageSpy).not.toHaveBeenCalled();
  });

  it("aborts in-flight requests and clears private entries on logout or account switch", async () => {
    const validScene = pubSamples[0]!.envelope.scene3d as Scene3D;
    const signals: AbortSignal[] = [];
    let resolveFirstFetch: ((val: Response) => void) | null = null;

    vi.stubGlobal(
      "fetch",
      vi.fn((_url: string, init?: RequestInit) => {
        if (init?.signal) signals.push(init.signal);
        return new Promise<Response>((resolve, reject) => {
          const onAbort = () => {
            reject(new DOMException("Aborted", "AbortError"));
          };
          if (init?.signal?.aborted) {
            onAbort();
            return;
          }
          init?.signal?.addEventListener("abort", onAbort, { once: true });
          resolveFirstFetch = resolve;
        });
      }),
    );

    const pendingLogout = useLibraryIllustrationStore
      .getState()
      .requestIllustrations(101, [{ savedId: 11 }]);
    expect(useLibraryIllustrationStore.getState().entries[11]?.status).toBe("loading");

    // Logout clears registered private thumbnail/illustration stores & aborts in-flight fetch
    clearRegisteredPrivateThumbnailCaches();
    await pendingLogout;
    expect(signals[0]?.aborted).toBe(true);
    expect(useLibraryIllustrationStore.getState().ownerUserId).toBeNull();
    expect(useLibraryIllustrationStore.getState().entries).toEqual({});

    // Account switch aborts user 101 fetch & drops stale payload if already resolved in flight
    const deferredA: { resolve: ((val: Response) => void) | null } = { resolve: null };
    vi.stubGlobal(
      "fetch",
      vi.fn((_url: string, init?: RequestInit) => {
        if (init?.signal) signals.push(init.signal);
        const body = JSON.parse(String(init?.body ?? "{}")) as { savedIds: number[] };
        if (body.savedIds[0] === 21) {
          return new Promise<Response>((resolve) => {
            deferredA.resolve = resolve;
          });
        }
        return Promise.resolve(
          new Response(
            JSON.stringify({
              items: [
                {
                  savedId: 22,
                  sourceKind: "personal_history",
                  availability: "available",
                  canOpen: true,
                  illustrationRevision: "hist:b",
                  illustrationStatus: "ready",
                  scene3d: validScene,
                },
              ],
            }),
            { status: 200 },
          ),
        );
      }),
    );

    const userAFetch = useLibraryIllustrationStore.getState().requestIllustrations(101, [{ savedId: 21 }]);
    const userBFetch = useLibraryIllustrationStore.getState().requestIllustrations(202, [{ savedId: 22 }]);
    await userBFetch;

    // Even if User A's HTTP promise settles late without throwing AbortError, generation check drops it
    deferredA.resolve?.(
      new Response(
        JSON.stringify({
          items: [
            {
              savedId: 21,
              sourceKind: "personal_history",
              availability: "available",
              canOpen: true,
              illustrationRevision: "hist:a",
              illustrationStatus: "ready",
              scene3d: validScene,
            },
          ],
        }),
        { status: 200 },
      ),
    );
    await userAFetch;
    void resolveFirstFetch;

    const finalState = useLibraryIllustrationStore.getState();
    expect(finalState.ownerUserId).toBe(202);
    expect(finalState.entries[21]).toBeUndefined();
    expect(finalState.entries[22]?.status).toBe("ready");

    // Abort on unmount clears loading without wiping settled entries
    vi.stubGlobal(
      "fetch",
      vi.fn(
        (_url: string, init?: RequestInit) =>
          new Promise<Response>((_res, reject) => {
            init?.signal?.addEventListener(
              "abort",
              () => reject(new DOMException("Aborted", "AbortError")),
              { once: true },
            );
          }),
      ),
    );
    const unmountFetch = useLibraryIllustrationStore.getState().requestIllustrations(202, [{ savedId: 23 }]);
    expect(useLibraryIllustrationStore.getState().entries[23]?.status).toBe("loading");
    abortInFlightLibraryIllustrations();
    await unmountFetch;
    expect(useLibraryIllustrationStore.getState().entries[22]?.status).toBe("ready");
    expect(useLibraryIllustrationStore.getState().entries[23]).toBeUndefined();
  });

  it("evicts SVG cache & batch entry on revocation/unsave and fails closed on 503 with zero retry loops", async () => {
    const validScene = pubSamples[0]!.envelope.scene3d as Scene3D;
    resolveIllustrationCached({
      scene: validScene,
      sourceKind: "personal_history",
      sourceId: "saved:77:share-rev-77",
      revisionKey: "rev-1",
      userId: 101,
    });
    expect(getIllustrationCacheStats().size).toBe(1);

    const fetchMock = vi.fn(async (_url: string, init?: RequestInit) => {
      const body = JSON.parse(String(init?.body ?? "{}")) as { savedIds: number[] };
      if (body.savedIds.includes(77)) {
        return new Response(
          JSON.stringify({
            items: [
              {
                savedId: 77,
                sourceKind: "shared_link",
                availability: "revoked",
                canOpen: false,
                illustrationRevision: null,
                sourceUpdatedAt: null,
                illustrationStatus: "unavailable",
                scene3d: null,
              },
            ],
          }),
          { status: 200 },
        );
      }
      return new Response(JSON.stringify({ detail: "Service unavailable" }), { status: 503 });
    });
    vi.stubGlobal("fetch", fetchMock);

    await useLibraryIllustrationStore.getState().requestIllustrations(101, [{ savedId: 77 }]);
    expect(getIllustrationCacheStats().size).toBe(0);
    const revokedBatch = useLibraryIllustrationStore.getState().entries[77];
    expect(revokedBatch?.status).toBe("unavailable");

    // Revoked batchEntry blocks stale sharedViewerRecord fallback
    const revokedRes = resolveSavedItemIllustrationScene(
      makeSavedItem({ id: 77, sourceKind: "shared_link", sourceRef: "share-rev-77" }),
      {
        authUserId: 101,
        historyItems: [],
        sharedViewerRecord: {
          shareId: "share-rev-77",
          snapshot: { domain: "geometry", simulationId: "generic.semantic_program", scene3d: validScene },
        },
        batchEntry: revokedBatch,
      },
    );
    expect(revokedRes.scene).toBeNull();
    expect(revokedRes.reason).toBe("unavailable_item");

    // 503 fails closed with 1 attempt and same-revision cooldown prevents retry loops
    await useLibraryIllustrationStore.getState().requestIllustrations(101, [{ savedId: 78 }]);
    await useLibraryIllustrationStore.getState().requestIllustrations(101, [{ savedId: 78 }]);
    expect(fetchMock).toHaveBeenCalledTimes(2);
    expect(useLibraryIllustrationStore.getState().entries[78]?.status).toBe("error");
    expect(useLibraryIllustrationStore.getState().entries[78]?.scene3d).toBeNull();

    // Direct eviction helper clears both batch entry and SVG cache on unsave
    resolveIllustrationCached({
      scene: validScene,
      sourceKind: "personal_history",
      sourceId: "saved:78:h-78",
      revisionKey: "rev-1",
      userId: 101,
    });
    expect(getIllustrationCacheStats().size).toBe(1);
    evictSavedIllustrationEntry(78);
    expect(getIllustrationCacheStats().size).toBe(0);
    expect(useLibraryIllustrationStore.getState().entries[78]).toBeUndefined();
  });

  it("enforces strict revision identity without wall-clock timestamp tolerance (§15.3)", () => {
    const validScene = pubSamples[0]!.envelope.scene3d as Scene3D;
    const sharedScene = pubSamples[6]!.envelope.scene3d as Scene3D;

    expect(hasExactRevisionMatch("rev-1", "rev-1")).toBe(true);
    expect(hasExactRevisionMatch(null, null)).toBe(false);
    expect(hasExactRevisionMatch(undefined, "rev-1")).toBe(false);
    expect(hasExactRevisionMatch("", "")).toBe(false);

    // Same timestamp (even 0 ms difference) WITHOUT matching illustrationRevision is rejected
    const tsMs = Date.parse("2026-12-06T08:00:00.000Z");
    const noRevHist = resolveSavedItemIllustrationScene(
      makeSavedItem({
        id: 701,
        sourceRef: "h-701",
        illustrationRevision: "hist:serverrev701",
        sourceUpdatedAt: "2026-12-06T08:00:00.000Z",
      }),
      {
        authUserId: 101,
        historyItems: [
          makeHistoryItem({
            id: "h-701",
            updatedAt: tsMs,
            envelope: { ...pubSamples[0]!.envelope, scene3d: validScene } as SampleWithSceneEnvelope,
          }),
        ],
      },
    );
    expect(noRevHist.scene).toBeNull();
    expect(noRevHist.reason).toBe("personal_history_missing_scene3d");

    // Missing revision on both sides NEVER matches
    const bothMissing = resolveSavedItemIllustrationScene(
      makeSavedItem({ id: 702, sourceRef: "h-702", illustrationRevision: null }),
      {
        authUserId: 101,
        historyItems: [
          makeHistoryItem({
            id: "h-702",
            illustrationRevision: null,
            envelope: { ...pubSamples[0]!.envelope, scene3d: validScene } as SampleWithSceneEnvelope,
          }),
        ],
        workspaceTabs: [
          { id: "t-702", historyId: "h-702", savedItemId: 702, illustrationRevision: null, active: { envelope: pubSamples[0]!.envelope } },
        ],
      },
    );
    expect(bothMissing.scene).toBeNull();
    expect(bothMissing.reason).toBe("personal_history_missing_scene3d");

    // Conflicting revision on batchEntry is rejected
    const batchMismatch = resolveSavedItemIllustrationScene(
      makeSavedItem({ id: 703, sourceRef: "h-703", illustrationRevision: "hist:rev-b" }),
      {
        authUserId: 101,
        historyItems: [],
        batchEntry: {
          savedId: 703,
          userId: 101,
          status: "ready",
          availability: "available",
          canOpen: true,
          illustrationRevision: "hist:rev-a",
          sourceUpdatedAt: null,
          scene3d: validScene,
          fetchedAt: Date.now(),
        },
      },
    );
    expect(batchMismatch.scene).toBeNull();

    // SharedViewer without exact revision fails closed
    const sharedMissingRev = resolveSavedItemIllustrationScene(
      makeSavedItem({
        id: 704,
        sourceKind: "shared_link",
        sourceRef: "share-704",
        illustrationRevision: "share:rev704",
      }),
      {
        authUserId: 101,
        historyItems: [],
        sharedViewerRecord: {
          shareId: "share-704",
          snapshot: { domain: "geometry", simulationId: "generic.semantic_program", scene3d: sharedScene },
        },
      },
    );
    expect(sharedMissingRev.scene).toBeNull();
    expect(sharedMissingRev.reason).toBe("shared_link_missing_scene3d");
  });

  it("handles stale revision A settling after B (success or 500 error), unsave-during-hydration, conflict cleanup, and global concurrency <= 2 across 4 callers (§15.1, §15.2, §15.6)", async () => {
    const sceneA = pubSamples[0]!.envelope.scene3d as Scene3D;
    const sceneB = pubSamples[1]!.envelope.scene3d as Scene3D;

    // 1. Stale revision A settling late (both success & 500 error) never overwrites newer revision B
    const resolvers = new Map<string, (resp: Response) => void>();
    vi.stubGlobal(
      "fetch",
      vi.fn((_url: string, init?: RequestInit) => {
        const body = JSON.parse(String(init?.body ?? "{}")) as { savedIds: number[] };
        const key = body.savedIds.join(",") + `#${resolvers.size}`;
        return new Promise<Response>((resolve) => {
          resolvers.set(key, resolve);
        });
      }),
    );

    const store = useLibraryIllustrationStore.getState();
    const pRevA = store.requestIllustrations(101, [{ savedId: 801, expectedRevision: "rev-A" }]);
    const pRevB = store.requestIllustrations(101, [{ savedId: 801, expectedRevision: "rev-B" }]);
    await Promise.resolve();

    const keys = Array.from(resolvers.keys());
    expect(keys).toHaveLength(2);
    // Resolve B first
    resolvers.get(keys[1]!)!(
      new Response(
        JSON.stringify({
          items: [
            {
              savedId: 801,
              sourceKind: "personal_history",
              availability: "available",
              canOpen: true,
              illustrationRevision: "rev-B",
              illustrationStatus: "ready",
              scene3d: sceneB,
            },
          ],
        }),
        { status: 200 },
      ),
    );
    await pRevB;
    expect(useLibraryIllustrationStore.getState().entries[801]?.illustrationRevision).toBe("rev-B");
    expect(useLibraryIllustrationStore.getState().entries[801]?.scene3d).toEqual(sceneB);

    // Late 200 response for rev-A is ignored
    resolvers.get(keys[0]!)!(
      new Response(
        JSON.stringify({
          items: [
            {
              savedId: 801,
              sourceKind: "personal_history",
              availability: "available",
              canOpen: true,
              illustrationRevision: "rev-A",
              illustrationStatus: "ready",
              scene3d: sceneA,
            },
          ],
        }),
        { status: 200 },
      ),
    );
    await pRevA;
    expect(useLibraryIllustrationStore.getState().entries[801]?.illustrationRevision).toBe("rev-B");
    expect(useLibraryIllustrationStore.getState().entries[801]?.scene3d).toEqual(sceneB);

    // Late 500 error for superseded rev-A also must not overwrite rev-B
    resolvers.clear();
    const pRevA2 = store.requestIllustrations(101, [{ savedId: 802, expectedRevision: "rev-A2" }]);
    const pRevB2 = store.requestIllustrations(101, [{ savedId: 802, expectedRevision: "rev-B2" }]);
    await Promise.resolve();
    const keys2 = Array.from(resolvers.keys());
    resolvers.get(keys2[1]!)!(
      new Response(
        JSON.stringify({
          items: [
            {
              savedId: 802,
              sourceKind: "personal_history",
              availability: "available",
              canOpen: true,
              illustrationRevision: "rev-B2",
              illustrationStatus: "ready",
              scene3d: sceneB,
            },
          ],
        }),
        { status: 200 },
      ),
    );
    await pRevB2;
    resolvers.get(keys2[0]!)!(new Response(JSON.stringify({ detail: "boom" }), { status: 500 }));
    await pRevA2;
    expect(useLibraryIllustrationStore.getState().entries[802]?.status).toBe("ready");
    expect(useLibraryIllustrationStore.getState().entries[802]?.illustrationRevision).toBe("rev-B2");

    // 2. Unsave/evict during in-flight hydration drops delayed response; subsequent re-save gets fresh entry (§15.2)
    resolvers.clear();
    const pUnsave = store.requestIllustrations(101, [{ savedId: 803, expectedRevision: "rev-old" }]);
    await Promise.resolve();
    evictSavedIllustrationEntry(803);
    expect(useLibraryIllustrationStore.getState().entries[803]).toBeUndefined();
    const unsaveKey = Array.from(resolvers.keys())[0]!;
    resolvers.get(unsaveKey)!(
      new Response(
        JSON.stringify({
          items: [
            {
              savedId: 803,
              sourceKind: "personal_history",
              availability: "available",
              canOpen: true,
              illustrationRevision: "rev-old",
              illustrationStatus: "ready",
              scene3d: sceneA,
            },
          ],
        }),
        { status: 200 },
      ),
    );
    await pUnsave;
    expect(useLibraryIllustrationStore.getState().entries[803]).toBeUndefined();

    // 3. Conflicting server revision clears loading state rather than deadlocking card
    vi.stubGlobal(
      "fetch",
      vi.fn(async () =>
        new Response(
          JSON.stringify({
            items: [
              {
                savedId: 804,
                sourceKind: "personal_history",
                availability: "available",
                canOpen: true,
                illustrationRevision: "rev-other",
                illustrationStatus: "ready",
                scene3d: sceneA,
              },
            ],
          }),
          { status: 200 },
        ),
      ),
    );
    await store.requestIllustrations(101, [{ savedId: 804, expectedRevision: "rev-expected" }]);
    expect(useLibraryIllustrationStore.getState().entries[804]).toBeUndefined();

    // 4. §15.6: 4 simultaneous callers spanning 60 items keep global concurrency <= MAX_BATCH_CONCURRENCY (2)
    let active = 0;
    let maxActive = 0;
    vi.stubGlobal(
      "fetch",
      vi.fn(async (_url: string, init?: RequestInit) => {
        active += 1;
        maxActive = Math.max(maxActive, active);
        const body = JSON.parse(String(init?.body ?? "{}")) as { savedIds: number[] };
        await new Promise((r) => setTimeout(r, 12));
        active -= 1;
        return new Response(
          JSON.stringify({
            items: body.savedIds.map((sid) => ({
              savedId: sid,
              sourceKind: "personal_history",
              availability: "available",
              canOpen: true,
              illustrationRevision: `hist:${sid}`,
              illustrationStatus: "ready",
              scene3d: sceneA,
            })),
          }),
          { status: 200 },
        );
      }),
    );

    const mkSlice = (start: number, count: number) =>
      Array.from({ length: count }, (_, idx) => ({
        savedId: start + idx,
        expectedRevision: `hist:${start + idx}`,
      }));

    await Promise.all([
      store.requestIllustrations(101, mkSlice(900, 15)),
      store.requestIllustrations(101, mkSlice(915, 15)),
      store.requestIllustrations(101, mkSlice(930, 15)),
      store.requestIllustrations(101, mkSlice(945, 15)),
    ]);

    expect(maxActive).toBeLessThanOrEqual(MAX_BATCH_CONCURRENCY);
    expect(useLibraryIllustrationStore.getState().entries[900]?.status).toBe("ready");
    expect(useLibraryIllustrationStore.getState().entries[959]?.status).toBe("ready");
  });
});
