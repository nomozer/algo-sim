import { loadSignal } from "./load-signal";
import { canonicalSlugForSampleId } from "../data/sample-catalog-meta";
import type { VerifiedAlternativePlan } from "../simulations/domains/geometry/construction-plan-bundle";
import type { HybridPreviewView } from "../simulations/domains/geometry/hybrid-preview-adapter";
import {
  type RouteDSimulationSummary,
  type Scene3D,
} from "../simulations/domains/geometry/scene3d-model";
import { hopLeScene3D } from "../simulations/domains/geometry/scene3d-validate";
import type { SceneCameraPose } from "../simulations/domains/geometry/scene3d-view";
import { getPublicSiteOrigin } from "../utils/site-config";

export const SHARE_SNAPSHOT_SCHEMA_VERSION = "simulation-share-snapshot/1";

export type ShareAccessState = "private" | "public_link";

export type ShareApiErrorKind =
  | "unauthorized"
  | "forbidden"
  | "not_found"
  | "revoked"
  | "unsupported_schema"
  | "invalid_snapshot"
  | "oversized"
  | "rate_limited"
  | "network_offline"
  | "unavailable"
  | "http_error";

export type ShareActionContext = "create" | "open";

export interface OwnerShareState {
  readonly accessState: ShareAccessState;
  readonly shareId: string | null;
  readonly shareUrlPath: string | null;
  readonly schemaVersion: string;
  readonly sourceKey: string;
  readonly createdAt: string | null;
}

export interface SharedSimulationSnapshotPayload {
  readonly schemaVersion: string;
  readonly title: string;
  readonly problemStatement: string;
  readonly simulationId: string;
  readonly domain: string;
  readonly scene3d: Scene3D;
  readonly alternativePlans?: VerifiedAlternativePlan[];
  readonly stepCount?: number;
  readonly hybridView?: HybridPreviewView;
  readonly routeDSimulation?: RouteDSimulationSummary;
  readonly stepOverrides?: Record<string, string>;
  readonly presentation?: {
    readonly stepIndex?: number;
    readonly cameraPose?: SceneCameraPose;
  };
  readonly sourceSampleId?: string;
}

export interface PublicSharedSimulationRecord {
  readonly shareId: string;
  readonly schemaVersion: string;
  readonly readOnly: true;
  readonly title: string;
  readonly createdAt: string | null;
  readonly snapshot: SharedSimulationSnapshotPayload;
}

export type ShareApiResult<T> =
  | { readonly ok: true; readonly data: T }
  | { readonly ok: false; readonly kind: ShareApiErrorKind; readonly message: string };

function safeOrigin(): string {
  const configured = getPublicSiteOrigin();
  if (configured) return configured;
  if (typeof window !== "undefined" && window.location?.origin) {
    return window.location.origin;
  }
  return "";
}

export function buildPublicLibraryShareUrl(sampleId: string): string {
  const path = `/simulation/${encodeURIComponent(canonicalSlugForSampleId(sampleId))}`;
  const origin = safeOrigin();
  return origin ? `${origin}${path}` : path;
}

export function buildShareLinkUrl(shareId: string): string {
  const path = `/s/${encodeURIComponent(shareId)}`;
  const origin = safeOrigin();
  return origin ? `${origin}${path}` : path;
}

function stableShortHash(input: string): string {
  let h1 = 0xdeadbeef;
  let h2 = 0x41c6ce57;
  for (let i = 0; i < input.length; i += 1) {
    const ch = input.charCodeAt(i);
    h1 = Math.imul(h1 ^ ch, 2654435761);
    h2 = Math.imul(h2 ^ ch, 1597334677);
  }
  h1 = Math.imul(h1 ^ (h1 >>> 16), 2246822507) ^ Math.imul(h2 ^ (h2 >>> 13), 3266489909);
  h2 = Math.imul(h2 ^ (h2 >>> 16), 2246822507) ^ Math.imul(h1 ^ (h1 >>> 13), 3266489909);
  return (4294967296 * (2097151 & h2) + (h1 >>> 0)).toString(36);
}

export function buildShareSourceKey(params: {
  readonly activeSampleId: string | null;
  readonly activeHistoryId: string | null;
  readonly hasActiveEditedScene: boolean;
  readonly editVersion?: number | null;
  readonly title: string;
  readonly problemStatement: string;
}): string {
  const verSuffix =
    params.hasActiveEditedScene &&
    typeof params.editVersion === "number" &&
    Number.isInteger(params.editVersion) &&
    params.editVersion > 1
      ? `:v${params.editVersion}`
      : "";
  if (params.activeSampleId && params.hasActiveEditedScene) {
    return `edited-sample:${params.activeSampleId}${verSuffix}`.slice(0, 128);
  }
  if (params.activeHistoryId) {
    const cleanHist = params.activeHistoryId.replace(/[^A-Za-z0-9:_-]/g, "_");
    return `${params.hasActiveEditedScene ? "edited-hist" : "history"}:${cleanHist}${verSuffix}`.slice(0, 128);
  }
  if (params.activeSampleId) {
    return `sample:${params.activeSampleId}`.slice(0, 128);
  }
  const hash = stableShortHash(`${params.title}|${params.problemStatement}`);
  return `inline:${hash}${verSuffix}`.slice(0, 128);
}

export function buildClientSnapshotPayload(params: {
  readonly title: string;
  readonly problemStatement: string;
  readonly scene3d: Scene3D;
  readonly alternativePlans?: VerifiedAlternativePlan[];
  readonly stepCount?: number;
  readonly hybridView?: HybridPreviewView | null;
  readonly routeDSimulation?: RouteDSimulationSummary | null;
  readonly stepOverrides?: Record<string, string>;
  readonly stepIndex?: number;
  readonly cameraPose?: SceneCameraPose | null;
  readonly sourceSampleId?: string | null;
}): SharedSimulationSnapshotPayload {
  const presentation: { stepIndex?: number; cameraPose?: SceneCameraPose } = {};
  if (typeof params.stepIndex === "number" && Number.isInteger(params.stepIndex) && params.stepIndex >= 0) {
    presentation.stepIndex = params.stepIndex;
  }
  if (
    params.cameraPose &&
    Array.isArray(params.cameraPose.position) &&
    params.cameraPose.position.length === 3 &&
    Array.isArray(params.cameraPose.target) &&
    params.cameraPose.target.length === 3 &&
    params.cameraPose.position.every(Number.isFinite) &&
    params.cameraPose.target.every(Number.isFinite)
  ) {
    presentation.cameraPose = {
      position: [...params.cameraPose.position] as [number, number, number],
      target: [...params.cameraPose.target] as [number, number, number],
    };
  }
  return {
    schemaVersion: SHARE_SNAPSHOT_SCHEMA_VERSION,
    title: params.title.trim().slice(0, 240) || "Mô phỏng hình học 3D",
    problemStatement: params.problemStatement.trim().slice(0, 20_000),
    simulationId: "geometry-3d",
    domain: "geometry",
    scene3d: params.scene3d,
    ...(params.alternativePlans && params.alternativePlans.length > 0
      ? { alternativePlans: params.alternativePlans }
      : {}),
    ...(typeof params.stepCount === "number" && Number.isInteger(params.stepCount) && params.stepCount > 0
      ? { stepCount: params.stepCount }
      : {}),
    ...(params.hybridView ? { hybridView: params.hybridView } : {}),
    ...(params.routeDSimulation ? { routeDSimulation: params.routeDSimulation } : {}),
    ...(params.stepOverrides && Object.keys(params.stepOverrides).length > 0
      ? { stepOverrides: params.stepOverrides }
      : {}),
    ...(Object.keys(presentation).length > 0 ? { presentation } : {}),
    ...(params.sourceSampleId ? { sourceSampleId: params.sourceSampleId } : {}),
  };
}

async function parseJsonOrUnavailable<T>(
  res: Response,
): Promise<{ json: T; status: number } | { unavailable: true; status: number; detail?: string }> {
  const ctype = (res.headers.get("content-type") || "").toLowerCase();
  if (!ctype.includes("application/json")) {
    return { unavailable: true, status: res.status };
  }
  try {
    const json = (await res.json()) as T;
    return { json, status: res.status };
  } catch {
    return { unavailable: true, status: res.status };
  }
}

export function mapShareFailureMessage(
  kind: ShareApiErrorKind,
  code: string,
  action: ShareActionContext,
): string {
  switch (kind) {
    case "network_offline":
      return "Mất kết nối mạng. Vui lòng kiểm tra đường truyền và thử lại.";
    case "unavailable":
      return "Dịch vụ chia sẻ tạm thời gián đoạn. Vui lòng thử lại sau.";
    case "unauthorized":
      return "Phiên đăng nhập đã hết hạn. Vui lòng đăng nhập lại để tiếp tục.";
    case "forbidden":
      if (code === "PASSWORD_CHANGE_REQUIRED") {
        return "Vui lòng đổi mật khẩu trước khi thực hiện thao tác chia sẻ.";
      }
      return "Tài khoản hiện tại không có quyền thực hiện thao tác chia sẻ này.";
    case "revoked":
    case "not_found":
      return "Liên kết này không còn khả dụng.";
    case "oversized":
      return "Mô phỏng vượt quá dung lượng chia sẻ cho phép.";
    case "rate_limited":
      return "Bạn thao tác quá nhanh. Vui lòng đợi một lát rồi thử lại.";
    case "unsupported_schema":
      return "Phiên bản mô phỏng chia sẻ này chưa tương thích với ứng dụng hiện tại.";
    case "invalid_snapshot":
      return "Dữ liệu hình học mô phỏng chưa hợp lệ để chia sẻ. Vui lòng dựng lại mô phỏng rồi thử lại.";
    case "http_error":
    default:
      switch (action) {
        case "create":
          return "Không thể tạo liên kết chia sẻ lúc này. Vui lòng thử lại.";
        case "open":
          return "Không thể mở mô phỏng chia sẻ lúc này. Vui lòng thử lại.";
      }
  }
}

function resolveNetworkFailure(action: ShareActionContext): {
  kind: ShareApiErrorKind;
  message: string;
} {
  const isOffline =
    typeof navigator !== "undefined" && navigator.onLine === false;
  const kind: ShareApiErrorKind = isOffline ? "network_offline" : "unavailable";
  return {
    kind,
    message: mapShareFailureMessage(kind, "", action),
  };
}

function classifyErrorResponse(
  status: number,
  body: Record<string, unknown> | null,
  action: ShareActionContext,
): {
  kind: ShareApiErrorKind;
  message: string;
} {
  const code = typeof body?.errorCode === "string" ? body.errorCode : "";
  let kind: ShareApiErrorKind = "http_error";

  if (status === 401) {
    kind = "unauthorized";
  } else if (status === 403) {
    kind = "forbidden";
  } else if (status === 410 || code === "SHARE_REVOKED") {
    kind = "revoked";
  } else if (status === 404 || code === "SHARE_NOT_FOUND") {
    kind = "not_found";
  } else if (status === 413 || code === "SNAPSHOT_TOO_LARGE") {
    kind = "oversized";
  } else if (status === 429) {
    kind = "rate_limited";
  } else if (status === 422 && code === "UNSUPPORTED_SNAPSHOT_SCHEMA") {
    kind = "unsupported_schema";
  } else if (status === 422) {
    kind = "invalid_snapshot";
  } else if (status === 502 || status === 503 || status === 504 || code === "SHARE_UNAVAILABLE") {
    kind = "unavailable";
  }

  return {
    kind,
    message: mapShareFailureMessage(kind, code, action),
  };
}

export async function createSimulationShare(params: {
  readonly sourceKey: string;
  readonly sourceHistoryKey?: string | null;
  readonly sourceSampleId?: string | null;
  readonly editSessionId?: string | null;
  readonly snapshot: SharedSimulationSnapshotPayload;
}): Promise<ShareApiResult<OwnerShareState>> {
  try {
    const res = await fetch("/api/shares", {
      method: "POST",
      credentials: "include",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(params),
    });
    const parsed = await parseJsonOrUnavailable<OwnerShareState & Record<string, unknown>>(res);
    if ("unavailable" in parsed) {
      return { ok: false, kind: "unavailable", message: mapShareFailureMessage("unavailable", "", "create") };
    }
    if (!res.ok) {
      const err = classifyErrorResponse(res.status, parsed.json, "create");
      return { ok: false, ...err };
    }
    return { ok: true, data: parsed.json };
  } catch {
    return { ok: false, ...resolveNetworkFailure("create") };
  }
}

export async function fetchPublicSharedSnapshot(
  shareId: string,
): Promise<ShareApiResult<PublicSharedSimulationRecord>> {
  try {
    const res = await fetch(`/api/shares/${encodeURIComponent(shareId)}`, {
      method: "GET",
      credentials: "omit",
      cache: "no-store",
      signal: loadSignal(),
    });
    const parsed = await parseJsonOrUnavailable<PublicSharedSimulationRecord & Record<string, unknown>>(res);
    if ("unavailable" in parsed) {
      return { ok: false, kind: "unavailable", message: mapShareFailureMessage("unavailable", "", "open") };
    }
    if (!res.ok) {
      const err = classifyErrorResponse(res.status, parsed.json, "open");
      return { ok: false, ...err };
    }
    const rec = parsed.json;
    if (
      rec.schemaVersion !== SHARE_SNAPSHOT_SCHEMA_VERSION ||
      !rec.snapshot ||
      rec.snapshot.schemaVersion !== SHARE_SNAPSHOT_SCHEMA_VERSION
    ) {
      return {
        ok: false,
        kind: "unsupported_schema",
        message: mapShareFailureMessage("unsupported_schema", "UNSUPPORTED_SNAPSHOT_SCHEMA", "open"),
      };
    }
    if (!hopLeScene3D(rec.snapshot.scene3d)) {
      return {
        ok: false,
        kind: "invalid_snapshot",
        message: mapShareFailureMessage("invalid_snapshot", "", "open"),
      };
    }
    return { ok: true, data: rec };
  } catch {
    return { ok: false, ...resolveNetworkFailure("open") };
  }
}
