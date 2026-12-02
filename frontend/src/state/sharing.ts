import { canonicalSlugForSampleId } from "../data/sample-catalog-meta";
import type { HybridPreviewView } from "../simulations/domains/geometry/hybrid-preview-adapter";
import {
  hopLeScene3D,
  type RouteDSimulationSummary,
  type Scene3D,
} from "../simulations/domains/geometry/scene3d-model";
import type { SceneCameraPose } from "../simulations/domains/geometry/scene3d-view";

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
  | "unavailable"
  | "http_error";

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
  readonly title: string;
  readonly problemStatement: string;
}): string {
  if (params.activeSampleId && params.hasActiveEditedScene) {
    return `edited-sample:${params.activeSampleId}`.slice(0, 128);
  }
  if (params.activeHistoryId) {
    const cleanHist = params.activeHistoryId.replace(/[^A-Za-z0-9:_-]/g, "_");
    return `${params.hasActiveEditedScene ? "edited-hist" : "history"}:${cleanHist}`.slice(0, 128);
  }
  if (params.activeSampleId) {
    return `sample:${params.activeSampleId}`.slice(0, 128);
  }
  const hash = stableShortHash(`${params.title}|${params.problemStatement}`);
  return `inline:${hash}`;
}

export function buildClientSnapshotPayload(params: {
  readonly title: string;
  readonly problemStatement: string;
  readonly scene3d: Scene3D;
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

function classifyErrorResponse(status: number, body: Record<string, unknown> | null): {
  kind: ShareApiErrorKind;
  message: string;
} {
  const code = typeof body?.errorCode === "string" ? body.errorCode : "";
  const detail =
    typeof body?.detail === "string" && body.detail.trim()
      ? body.detail.trim()
      : null;

  if (status === 401) {
    return { kind: "unauthorized", message: detail ?? "Em cần đăng nhập để chia sẻ mô phỏng." };
  }
  if (status === 403) {
    return { kind: "forbidden", message: detail ?? "Tài khoản không có quyền thao tác liên kết chia sẻ này." };
  }
  if (status === 410 || code === "SHARE_REVOKED") {
    return { kind: "revoked", message: detail ?? "Liên kết chia sẻ này đã bị chủ sở hữu thu hồi." };
  }
  if (status === 404 || code === "SHARE_NOT_FOUND") {
    return { kind: "not_found", message: detail ?? "Liên kết chia sẻ không tồn tại." };
  }
  if (status === 413 || code === "SNAPSHOT_TOO_LARGE") {
    return { kind: "oversized", message: detail ?? "Mô phỏng vượt quá kích thước chia sẻ cho phép." };
  }
  if (status === 429) {
    return { kind: "rate_limited", message: detail ?? "Thao tác quá nhanh, vui lòng thử lại sau." };
  }
  if (status === 422 && code === "UNSUPPORTED_SNAPSHOT_SCHEMA") {
    return {
      kind: "unsupported_schema",
      message: detail ?? "Phiên bản snapshot mô phỏng không tương thích.",
    };
  }
  if (status === 422) {
    return { kind: "invalid_snapshot", message: detail ?? "Dữ liệu mô phỏng không hợp lệ để chia sẻ." };
  }
  if (status === 502 || status === 503 || status === 504) {
    return {
      kind: "unavailable",
      message: "Dịch vụ chia sẻ máy chủ hiện chưa khả dụng.",
    };
  }
  return {
    kind: "http_error",
    message: detail ?? `Không thể hoàn tất yêu cầu chia sẻ (HTTP ${status}).`,
  };
}

const BACKEND_UNAVAILABLE_MSG =
  "Chức năng chia sẻ liên kết hiện chưa khả dụng vì máy chủ Backend chưa được kết nối trên môi trường này.";

export async function fetchShareState(sourceKey: string): Promise<ShareApiResult<OwnerShareState>> {
  try {
    const res = await fetch(`/api/shares/state?sourceKey=${encodeURIComponent(sourceKey)}`, {
      method: "GET",
      credentials: "include",
    });
    const parsed = await parseJsonOrUnavailable<OwnerShareState & Record<string, unknown>>(res);
    if ("unavailable" in parsed) {
      return { ok: false, kind: "unavailable", message: BACKEND_UNAVAILABLE_MSG };
    }
    if (!res.ok) {
      const err = classifyErrorResponse(res.status, parsed.json);
      return { ok: false, ...err };
    }
    return { ok: true, data: parsed.json };
  } catch {
    return { ok: false, kind: "unavailable", message: BACKEND_UNAVAILABLE_MSG };
  }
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
      return { ok: false, kind: "unavailable", message: BACKEND_UNAVAILABLE_MSG };
    }
    if (!res.ok) {
      const err = classifyErrorResponse(res.status, parsed.json);
      return { ok: false, ...err };
    }
    return { ok: true, data: parsed.json };
  } catch {
    return { ok: false, kind: "unavailable", message: BACKEND_UNAVAILABLE_MSG };
  }
}

export async function revokeSimulationShare(shareId: string): Promise<ShareApiResult<OwnerShareState>> {
  try {
    const res = await fetch(`/api/shares/${encodeURIComponent(shareId)}`, {
      method: "DELETE",
      credentials: "include",
    });
    const parsed = await parseJsonOrUnavailable<OwnerShareState & Record<string, unknown>>(res);
    if ("unavailable" in parsed) {
      return { ok: false, kind: "unavailable", message: BACKEND_UNAVAILABLE_MSG };
    }
    if (!res.ok) {
      const err = classifyErrorResponse(res.status, parsed.json);
      return { ok: false, ...err };
    }
    return { ok: true, data: parsed.json };
  } catch {
    return { ok: false, kind: "unavailable", message: BACKEND_UNAVAILABLE_MSG };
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
    });
    const parsed = await parseJsonOrUnavailable<PublicSharedSimulationRecord & Record<string, unknown>>(res);
    if ("unavailable" in parsed) {
      return { ok: false, kind: "unavailable", message: BACKEND_UNAVAILABLE_MSG };
    }
    if (!res.ok) {
      const err = classifyErrorResponse(res.status, parsed.json);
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
        message: "Phiên bản snapshot mô phỏng này chưa tương thích.",
      };
    }
    if (!hopLeScene3D(rec.snapshot.scene3d)) {
      return {
        ok: false,
        kind: "invalid_snapshot",
        message: "Dữ liệu hình học 3D trong liên kết chia sẻ không hợp lệ.",
      };
    }
    return { ok: true, data: rec };
  } catch {
    return { ok: false, kind: "unavailable", message: BACKEND_UNAVAILABLE_MSG };
  }
}
