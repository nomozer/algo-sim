import { hopLeScene3D, type Scene3D } from "../scene3d-model";
import type { SavedIllustrationBatchEntry } from "./library-illustration-client";

export type SavedSceneAvailabilityReason =
  | "unauthenticated"
  | "unavailable_item"
  | "public_sample_static_svg"
  | "available_library_batch"
  | "available_workspace_tab"
  | "available_history_store"
  | "available_shared_viewer"
  | "shared_link_missing_scene3d"
  | "personal_history_missing_scene3d"
  | "invalid_or_missing_scene3d";

export interface SavedItemResolverInput {
  readonly id: number;
  readonly sourceKind: "public_sample" | "personal_history" | "shared_link";
  readonly sourceRef: string | null;
  readonly sampleId: string | null;
  readonly simulationId: string;
  readonly solidFamily: string | null;
  readonly stepCount: number;
  readonly availability: "available" | "revoked" | "source_deleted";
  readonly canOpen: boolean;
  readonly savedAt: string | null;
  readonly updatedAt: string | null;
  readonly illustrationRevision?: string | null;
  readonly sourceUpdatedAt?: string | null;
}

export interface HistoryItemResolverInput {
  readonly id: string;
  readonly domain: string;
  readonly simulationId: string;
  readonly updatedAt?: number;
  readonly illustrationRevision?: string | null;
  readonly envelope: unknown;
}

export interface WorkspaceTabResolverInput {
  readonly id: string;
  readonly historyId: string | null;
  readonly savedItemId?: number | null;
  readonly illustrationRevision?: string | null;
  readonly active: {
    readonly envelope: unknown;
  } | null;
}

export interface SharedViewerResolverInput {
  readonly shareId: string;
  readonly illustrationRevision?: string | null;
  readonly snapshot?: {
    readonly domain?: string;
    readonly simulationId?: string;
    readonly scene3d?: unknown;
  } | null;
}

export interface SavedIllustrationResolution {
  readonly scene: Scene3D | null;
  readonly sourceId: string;
  readonly revisionKey: string;
  readonly reason: SavedSceneAvailabilityReason;
}

export function hasExactRevisionMatch(
  expectedRevision: string | null | undefined,
  actualRevision: string | null | undefined,
): boolean {
  return (
    typeof expectedRevision === "string"
    && expectedRevision.length > 0
    && typeof actualRevision === "string"
    && actualRevision.length > 0
    && expectedRevision === actualRevision
  );
}

export function extractValidScene3DFromEnvelope(envelope: unknown): Scene3D | null {
  if (!envelope || typeof envelope !== "object") return null;
  const rec = envelope as { scene3d?: unknown; config?: unknown };
  if (hopLeScene3D(rec.scene3d)) {
    return rec.scene3d as Scene3D;
  }
  if (rec.config && typeof rec.config === "object") {
    const cfg = rec.config as { scene3d?: unknown };
    if (hopLeScene3D(cfg.scene3d)) {
      return cfg.scene3d as Scene3D;
    }
  }
  return null;
}

function envelopeDomain(envelope: unknown): string | null {
  if (!envelope || typeof envelope !== "object") return null;
  const d = (envelope as { domain?: unknown }).domain;
  return typeof d === "string" ? d : null;
}

function envelopeSimulationId(envelope: unknown): string | null {
  if (!envelope || typeof envelope !== "object") return null;
  const s = (envelope as { simulation_id?: unknown }).simulation_id;
  return typeof s === "string" ? s : null;
}

/**
 * Resolve a `SavedSimulationItem`'s renderable `Scene3D` strictly from client state
 * currently authorized for the signed-in account (bounded batch store, or cache-optimization
 * sources with verified exact revision identity), without relying on wall-clock timestamp tolerances
 * or reviving deleted History items (DP-2).
 */
export function resolveSavedItemIllustrationScene(
  item: SavedItemResolverInput,
  ctx: {
    readonly authUserId: number | null | undefined;
    readonly historyItems: readonly HistoryItemResolverInput[];
    readonly workspaceTabs?: readonly WorkspaceTabResolverInput[];
    readonly sharedViewerRecord?: SharedViewerResolverInput | null;
    readonly batchEntry?: SavedIllustrationBatchEntry | null;
  },
): SavedIllustrationResolution {
  const sourceId = `saved:${item.id}:${item.sourceRef ?? "none"}`;
  const baseRev = `${item.updatedAt ?? ""}:${item.stepCount}:${item.simulationId}`;

  if (typeof ctx.authUserId !== "number" || !Number.isInteger(ctx.authUserId) || ctx.authUserId <= 0) {
    return { scene: null, sourceId, revisionKey: baseRev, reason: "unauthenticated" };
  }
  if (item.availability !== "available" || !item.canOpen) {
    return { scene: null, sourceId, revisionKey: baseRev, reason: "unavailable_item" };
  }
  if (item.sourceKind === "public_sample") {
    return { scene: null, sourceId, revisionKey: baseRev, reason: "public_sample_static_svg" };
  }

  // Authoritative bounded batch cache entry takes priority over cache optimization heuristics (§15.3)
  const batch = ctx.batchEntry;
  if (batch && batch.userId === ctx.authUserId && batch.savedId === item.id) {
    if (batch.status === "unavailable" || batch.availability !== "available") {
      return { scene: null, sourceId, revisionKey: baseRev, reason: "unavailable_item" };
    }
    const exactRevOk = hasExactRevisionMatch(item.illustrationRevision, batch.illustrationRevision);
    if (exactRevOk && batch.status === "ready" && batch.scene3d && hopLeScene3D(batch.scene3d)) {
      return {
        scene: batch.scene3d,
        sourceId,
        revisionKey: `${baseRev}:batch:${batch.illustrationRevision}`,
        reason: "available_library_batch",
      };
    }
    if (
      batch.status === "missing_scene"
      && (!item.illustrationRevision || exactRevOk)
    ) {
      return { scene: null, sourceId, revisionKey: baseRev, reason: "invalid_or_missing_scene3d" };
    }
  }

  if (item.sourceKind === "shared_link") {
    const ref = (item.sourceRef ?? "").trim();
    const viewer = ctx.sharedViewerRecord;
    if (
      ref
      && viewer
      && viewer.shareId === ref
      && viewer.snapshot
      && hasExactRevisionMatch(item.illustrationRevision, viewer.illustrationRevision)
    ) {
      const snap = viewer.snapshot;
      const domainOk = !snap.domain || snap.domain === "geometry";
      const simOk = !item.simulationId || !snap.simulationId || snap.simulationId === item.simulationId;
      if (domainOk && simOk && hopLeScene3D(snap.scene3d)) {
        return {
          scene: snap.scene3d as Scene3D,
          sourceId,
          revisionKey: `${baseRev}:shared:${viewer.shareId}:${viewer.illustrationRevision}`,
          reason: "available_shared_viewer",
        };
      }
    }
    return { scene: null, sourceId, revisionKey: baseRev, reason: "shared_link_missing_scene3d" };
  }

  // `personal_history` optimization paths strictly require verified exact revision identity (§15.3)
  const ref = (item.sourceRef ?? "").trim();

  // 1. Check active / open Workspace tabs matching savedItemId or historyId WITH exact revision
  if (ctx.workspaceTabs && ctx.workspaceTabs.length > 0) {
    for (const tab of ctx.workspaceTabs) {
      const idMatches =
        tab.savedItemId === item.id || (ref !== "" && tab.historyId === ref);
      if (!idMatches || !tab.active?.envelope) continue;
      if (!hasExactRevisionMatch(item.illustrationRevision, tab.illustrationRevision)) continue;
      const env = tab.active.envelope;
      const dom = envelopeDomain(env);
      const simId = envelopeSimulationId(env);
      if (dom && dom !== "geometry") continue;
      if (item.simulationId && simId && simId !== item.simulationId) continue;
      const scene = extractValidScene3DFromEnvelope(env);
      if (scene) {
        return {
          scene,
          sourceId,
          revisionKey: `${baseRev}:tab:${tab.id}:${tab.illustrationRevision}`,
          reason: "available_workspace_tab",
        };
      }
    }
  }

  // 2. Check synced visible History store ONLY when both identity AND exact revision match (§15.3)
  const hMatch = ref ? ctx.historyItems.find((h) => h.id === ref) : undefined;
  if (hMatch && hasExactRevisionMatch(item.illustrationRevision, hMatch.illustrationRevision)) {
    const dom = hMatch.domain || envelopeDomain(hMatch.envelope);
    const simId = hMatch.simulationId || envelopeSimulationId(hMatch.envelope) || "";
    if ((!dom || dom === "geometry") && (!item.simulationId || !simId || simId === item.simulationId)) {
      const scene = extractValidScene3DFromEnvelope(hMatch.envelope);
      if (scene) {
        return {
          scene,
          sourceId,
          revisionKey: `${baseRev}:hist:${hMatch.illustrationRevision}`,
          reason: "available_history_store",
        };
      }
    }
    return { scene: null, sourceId, revisionKey: baseRev, reason: "invalid_or_missing_scene3d" };
  }

  return { scene: null, sourceId, revisionKey: baseRev, reason: "personal_history_missing_scene3d" };
}
