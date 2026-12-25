import { loadSignal } from "../state/load-signal";
import type { AnalysisUnsupported } from "../core/types";
import { HYBRID_SIMULATION_SCHEMA, docPhanHoiHybrid } from "../simulations/domains/geometry/hybrid-preview-adapter";
import type { SimulationEnvelope } from "../simulations/types";
import type { InputPayload } from "./input";

/**
 * Client gọi backend — trình duyệt không bao giờ giữ API key.
 * Đường dẫn /api/* được vite dev server chuyển tiếp sang backend (cổng 8000).
 * /api/analyze trả ValidatedSimulationEnvelope (đã qua server-side validation).
 */

export interface ServerHealth {
  ok: boolean;
  hasKey: boolean;
  cachedProblems: number;
  aiAvailable?: boolean;
  localOnlyMode?: boolean;
  localSlmReady?: boolean;
  localSlmModel?: string | null;
  routeMode?: string;
  cacheVersion?: string | null;
  policyVersion?: string | null;
  maintenanceMode?: boolean;
  allowNewRegistrations?: boolean;
}

export function isAiAvailable(health: ServerHealth | null | "loading"): boolean {
  if (health === null || health === "loading") return true;
  return Boolean(health.aiAvailable ?? (health.hasKey || (health.localOnlyMode && health.localSlmReady)));
}

/** Server-classified local-runtime failures (backend `local_slm_runtime` / `main._hybrid_infra_error`): retrying re-runs
 * the same bounded inference and cannot fix the cause, so the client reports them at once. */
const NON_RETRYABLE_REASONS = new Set([
  "LOCAL_SLM_TIMEOUT",
  "LOCAL_SLM_BUSY",
  "LOCAL_SLM_RESPONSE_INVALID",
  "MODEL_RUNTIME_UNAVAILABLE",
  "MODEL_CHECKSUM_MISMATCH",
  "HYBRID_DEADLINE_EXCEEDED",
]);

const CONNECT_HELP =
  "Không kết nối được máy chủ phân tích. Vui lòng kiểm tra kết nối mạng hoặc thử lại sau ít phút.";

export type ClientFailureCode =
  | "NETWORK_UNREACHABLE"
  | "OFFLINE"
  | "TIMEOUT"
  | "SERVICE_UNAVAILABLE"
  | "AUTH_REQUIRED"
  | "ACCOUNT_RESTRICTED"
  | "TRIAL_EXHAUSTED"
  | "QUOTA_EXCEEDED"
  | "MAINTENANCE_MODE"
  | "ACCOUNT_LOCKED"
  | "INVALID_INPUT"
  | "NOT_FOUND"
  | "HTTP_ERROR";

let authPresenceChecker: (() => boolean) | null = null;

export function registerAuthPresenceChecker(fn: (() => boolean) | null): void {
  authPresenceChecker = fn;
}

const ACTION_ENDPOINTS_REQUIRING_BACKEND = new Set([
  "/api/analyze",
  "/api/input/prepare",
  "/api/image/extract",
]);

export interface LocalUnderstandingSummary {
  readonly rootCause?: string;
  readonly rewriteMayHelp?: boolean;
  readonly taxonomyClass?: string;
  readonly failureDimension?: string;
}

export interface ClientFailureContract {
  readonly kind: "network" | "http";
  readonly code: ClientFailureCode;
  readonly status?: number;
  readonly message: string;
  readonly reasonCode?: string;
  /** Lời giải thích của máy chủ khi tuyến cục bộ chưa đọc hết đề (phần nào chưa hiểu) — đã là tiếng Việt sạch. */
  readonly learnerDetail?: string;
  readonly localUnderstanding?: LocalUnderstandingSummary;
}

export class SimulationApiError extends Error implements ClientFailureContract {
  readonly kind: "network" | "http";
  readonly code: ClientFailureCode;
  readonly status?: number;
  readonly transient?: boolean;
  /** `reason_code` máy đọc của máy chủ (vd `LIVE_AI_DISABLED`) — CHỈ để chọn lời báo, KHÔNG BAO GIỜ hiển thị. */
  readonly reasonCode?: string;
  readonly learnerDetail?: string;
  readonly localUnderstanding?: LocalUnderstandingSummary;

  constructor(opts: {
    kind: "network" | "http";
    code: ClientFailureCode;
    message: string;
    status?: number;
    transient?: boolean;
    reasonCode?: string;
    learnerDetail?: string;
    localUnderstanding?: LocalUnderstandingSummary;
  }) {
    super(opts.message);
    this.name = "SimulationApiError";
    this.kind = opts.kind;
    this.code = opts.code;
    this.status = opts.status;
    this.transient = opts.transient;
    this.reasonCode = opts.reasonCode;
    this.learnerDetail = opts.learnerDetail;
    this.localUnderstanding = opts.localUnderstanding;
  }

  toContract(): ClientFailureContract {
    return {
      kind: this.kind,
      code: this.code,
      status: this.status,
      message: this.message,
      ...(this.reasonCode ? { reasonCode: this.reasonCode } : {}),
      learnerDetail: this.learnerDetail,
      ...(this.localUnderstanding ? { localUnderstanding: this.localUnderstanding } : {}),
    };
  }
}

export interface AnalyzeRetryPolicy {
  maxRetries?: number;
  baseDelayMs?: number;
  isDocumentHidden?: () => boolean;
}

function classifyHttpFailureCode(
  status: number,
  rec: Record<string, unknown> | null,
  url?: string,
): ClientFailureCode {
  const rawCode = String(rec?.code ?? rec?.error_code ?? rec?.reason_code ?? "").toUpperCase();
  if (status === 402 || rawCode === "GUEST_TRIAL_EXHAUSTED") return "TRIAL_EXHAUSTED";
  if (
    status === 401 ||
    rawCode === "SESSION_REQUIRED" ||
    rawCode === "UNAUTHORIZED" ||
    rawCode === "AUTH_REQUIRED"
  ) {
    return "AUTH_REQUIRED";
  }
  if (
    status === 403 ||
    rawCode === "ACCOUNT_SUSPENDED" ||
    rawCode === "ACCOUNT_PENDING_ACTIVATION" ||
    rawCode === "PASSWORD_CHANGE_REQUIRED" ||
    rawCode === "FORBIDDEN"
  ) {
    return "ACCOUNT_RESTRICTED";
  }
  if (rawCode === "MAINTENANCE_MODE") return "MAINTENANCE_MODE";
  if (status === 429 || rawCode === "QUOTA_EXCEEDED" || rawCode === "RATE_LIMITED") {
    return "QUOTA_EXCEEDED";
  }
  if (status === 423 || rawCode === "ACCOUNT_LOCKED") return "ACCOUNT_LOCKED";
  if (
    status === 504 ||
    status === 408 ||
    rawCode === "LOCAL_SLM_TIMEOUT" ||
    rawCode === "HYBRID_DEADLINE_EXCEEDED" ||
    rawCode === "INGESTION_TIMEOUT" ||
    rawCode === "TIMEOUT"
  ) {
    return "TIMEOUT";
  }
  if (
    status === 404 &&
    url &&
    ACTION_ENDPOINTS_REQUIRING_BACKEND.has(url) &&
    rawCode !== "NOT_FOUND"
  ) {
    return "SERVICE_UNAVAILABLE";
  }
  if (status === 404 || rawCode === "NOT_FOUND") return "NOT_FOUND";
  if (
    status === 502 ||
    status === 503 ||
    rawCode === "SERVICE_UNAVAILABLE" ||
    rawCode === "MISSING_API_KEY" ||
    rawCode === "INGESTION_BUSY"
  ) {
    return "SERVICE_UNAVAILABLE";
  }
  if (status === 400 || status === 422 || rawCode === "INVALID_INPUT") {
    return "INVALID_INPUT";
  }
  return "HTTP_ERROR";
}

export interface EnvelopeServerVersions {
  readonly cacheVersion: string | null;
  readonly policyVersion: string | null;
}

const envelopeServerVersions = new WeakMap<object, EnvelopeServerVersions>();

export function getEnvelopeServerVersions(env: unknown): EnvelopeServerVersions | null {
  if (!env || typeof env !== "object") return null;
  return envelopeServerVersions.get(env) ?? null;
}

export function setEnvelopeServerVersions(env: unknown, versions: EnvelopeServerVersions): void {
  if (!env || typeof env !== "object") return;
  envelopeServerVersions.set(env, versions);
}

async function postJson<T>(
  url: string,
  payload: unknown,
  signal?: AbortSignal,
  extraHeaders?: Record<string, string>,
  sessionRetried = false,
): Promise<T> {
  let res: Response;
  try {
    res = await fetch(url, {
      method: "POST",
      credentials: "include",
      headers: { "Content-Type": "application/json", ...extraHeaders },
      body: JSON.stringify(payload),
      signal,
    });
  } catch (err) {
    // Huỷ CHỦ ĐỘNG (người học thay/xoá ảnh) không phải lỗi kết nối — ném nguyên
    // để nơi gọi nhận ra và im lặng, thay vì hiện lời nhắc bật máy chủ.
    if ((err as { name?: string } | null)?.name === "AbortError") throw err;
    const isOffline = typeof navigator !== "undefined" && navigator.onLine === false;
    if (isOffline) {
      throw new SimulationApiError({
        kind: "network",
        code: "OFFLINE",
        message: "Thiết bị đang ngoại tuyến. Vui lòng kiểm tra kết nối mạng rồi thử lại.",
        transient: false,
      });
    }
    throw new SimulationApiError({
      kind: "network",
      code: "NETWORK_UNREACHABLE",
      message: CONNECT_HELP,
      transient: err instanceof TypeError,
    });
  }

  let body: unknown = null;
  try {
    body = await res.json();
  } catch {
    /* rơi xuống nhánh lỗi bên dưới */
  }

  if (!res.ok) {
    const rec = body && typeof body === "object" ? (body as Record<string, unknown>) : null;
    // No valid session: ONLY retry once as guest if the client does not currently hold an authenticated user.
    const isAuthenticatedClient = authPresenceChecker?.() ?? false;
    if (
      res.status === 401 &&
      rec?.reason_code === "session_required" &&
      !isAuthenticatedClient &&
      !sessionRetried &&
      !signal?.aborted
    ) {
      return postJson<T>(url, payload, signal, extraHeaders, true);
    }
    const code = classifyHttpFailureCode(res.status, rec, url);
    const isBackendEndpointMissing = res.status === 404 && code === "SERVICE_UNAVAILABLE";
    const rawMsg = rec?.error ?? rec?.detail;
    const isRawGatewayOrTechMsg = (text: string): boolean =>
      /^(?:bad gateway|gateway timeout|service unavailable|internal server error|not found|unauthorized|forbidden|http\s+\d{3})$/i.test(
        text.trim(),
      ) ||
      /Traceback|File\s+"|\/srv\/|\/app\/|[A-Za-z]:\\|ValidationError|pydantic|SQLAlchemy|Exception:/i.test(
        text,
      );
    const fallbackStatusMsg =
      res.status === 504 || res.status === 408
        ? "Máy chủ phản hồi quá thời gian chờ. Em hãy thử gửi lại sau ít phút."
        : res.status === 502
          ? "Cổng kết nối tới máy chủ phân tích đang gián đoạn tạm thời. Em hãy thử lại sau ít phút."
          : res.status === 503
            ? "Dịch vụ phân tích trên máy chủ tạm thời chưa sẵn sàng. Em hãy thử lại sau ít phút."
            : "Máy chủ gặp sự cố tạm thời khi xử lý yêu cầu. Em hãy thử lại sau ít phút.";
    const msg = isBackendEndpointMissing
      ? "Tạm thời chưa thể dựng hình. Vui lòng thử lại sau."
      : typeof rawMsg === "string" && rawMsg.trim().length > 0 && !isRawGatewayOrTechMsg(rawMsg)
        ? rawMsg.trim()
        : fallbackStatusMsg;
    const luRaw =
      rec?.local_understanding && typeof rec.local_understanding === "object"
        ? (rec.local_understanding as Record<string, unknown>)
        : null;
    const localUnderstanding: LocalUnderstandingSummary | undefined = luRaw
      ? {
          rootCause: typeof luRaw.root_cause === "string" ? luRaw.root_cause : undefined,
          rewriteMayHelp:
            typeof luRaw.rewrite_may_help === "boolean" ? luRaw.rewrite_may_help : undefined,
          taxonomyClass:
            typeof luRaw.taxonomy_class === "string" ? luRaw.taxonomy_class : undefined,
          failureDimension:
            typeof luRaw.failure_dimension === "string" ? luRaw.failure_dimension : undefined,
        }
      : undefined;
    const reason = isBackendEndpointMissing
      ? "BACKEND_ENDPOINT_UNAVAILABLE"
      : typeof rec?.reason_code === "string"
        ? rec.reason_code
        : "";
    throw new SimulationApiError({
      kind: "http",
      code,
      status: res.status,
      message: msg,
      // /11: a failure the server already classified as a local-runtime timeout / busy / invalid answer is not
      // retried (each retry re-ran a 45 s inference: ~135 s of loading in /10); bare gateway 502/504 still are.
      transient: (res.status === 502 || res.status === 504) && !NON_RETRYABLE_REASONS.has(reason),
      reasonCode: reason || undefined,
      // the server says which part of the problem the local route did not read (only when it ran on the problem)
      learnerDetail: rec?.local_understanding && typeof rawMsg === "string" ? rawMsg : undefined,
      localUnderstanding,
    });
  }
  if (body && typeof body === "object") {
    const cv = res.headers?.get?.("X-Algosim-Cache-Version")?.trim() || null;
    const pv = res.headers?.get?.("X-Algosim-Policy-Version")?.trim() || null;
    if (cv || pv) {
      envelopeServerVersions.set(body as object, { cacheVersion: cv, policyVersion: pv });
    }
  }
  return body as T;
}

function defaultDocumentHidden(): boolean {
  return typeof document !== "undefined" && document.visibilityState === "hidden";
}

function waitBackoff(ms: number, signal?: AbortSignal): Promise<void> {
  return new Promise((resolve, reject) => {
    if (signal?.aborted) {
      reject(Object.assign(new Error("Aborted"), { name: "AbortError" }));
      return;
    }
    const timer = setTimeout(() => {
      signal?.removeEventListener("abort", onAbort);
      resolve();
    }, ms);
    const onAbort = () => {
      clearTimeout(timer);
      reject(Object.assign(new Error("Aborted"), { name: "AbortError" }));
    };
    signal?.addEventListener("abort", onAbort, { once: true });
  });
}

async function postJsonWithBoundedRetry<T>(
  url: string,
  payload: unknown,
  signal?: AbortSignal,
  policy?: AnalyzeRetryPolicy,
  extraHeaders?: Record<string, string>,
): Promise<T> {
  const rawMaxRetries = policy?.maxRetries ?? 2;
  const maxRetries = Number.isFinite(rawMaxRetries)
    ? Math.max(0, Math.min(3, Math.trunc(rawMaxRetries)))
    : 2;
  const rawBaseDelayMs = policy?.baseDelayMs ?? 180;
  const baseDelayMs = Number.isFinite(rawBaseDelayMs)
    ? Math.max(1, Math.min(2000, Math.trunc(rawBaseDelayMs)))
    : 180;
  const isHidden = policy?.isDocumentHidden ?? defaultDocumentHidden;

  let attempt = 0;
  for (;;) {
    try {
      return await postJson<T>(url, payload, signal, extraHeaders);
    } catch (err) {
      if (
        !(err instanceof SimulationApiError)
        || !err.transient
        || attempt >= maxRetries
        || signal?.aborted
        || isHidden()
      ) {
        throw err;
      }
      const delayMs = baseDelayMs * 2 ** attempt;
      attempt += 1;
      await waitBackoff(delayMs, signal);
      if (signal?.aborted || isHidden()) {
        throw err;
      }
    }
  }
}

const HEALTH_CACHE_TTL_MS = 30_000;
let cachedHealthValue: ServerHealth | null = null;
let cachedHealthExpiresAt = 0;
let inFlightHealthPromise: Promise<ServerHealth | null> | null = null;

export function resetHealthCache(): void {
  cachedHealthValue = null;
  cachedHealthExpiresAt = 0;
  inFlightHealthPromise = null;
}

export function getCachedServerRuntimeVersions(): {
  readonly cacheVersion: string;
  readonly policyVersion: string;
} | null {
  const cv = typeof cachedHealthValue?.cacheVersion === "string" ? cachedHealthValue.cacheVersion.trim() : "";
  const pv = typeof cachedHealthValue?.policyVersion === "string" ? cachedHealthValue.policyVersion.trim() : "";
  if (!cv || !pv) return null;
  return { cacheVersion: cv, policyVersion: pv };
}

function raceWithAbort<T>(promise: Promise<T>, signal?: AbortSignal): Promise<T | null> {
  if (!signal) return promise;
  if (signal.aborted) return Promise.resolve(null);
  return new Promise<T | null>((resolve, reject) => {
    const onAbort = () => resolve(null);
    signal.addEventListener("abort", onAbort, { once: true });
    promise.then(
      (val) => {
        signal.removeEventListener("abort", onAbort);
        resolve(val);
      },
      (err) => {
        signal.removeEventListener("abort", onAbort);
        reject(err);
      },
    );
  });
}

export async function fetchHealth(
  forceRefresh = false,
  signal?: AbortSignal,
): Promise<ServerHealth | null> {
  if (signal?.aborted) return null;
  const now = Date.now();
  if (!forceRefresh && cachedHealthValue !== null && now < cachedHealthExpiresAt) {
    return cachedHealthValue;
  }
  if (!forceRefresh && inFlightHealthPromise) {
    return raceWithAbort(inFlightHealthPromise, signal);
  }
  const pending: Promise<ServerHealth | null> = (async (): Promise<ServerHealth | null> => {
    try {
      const res = await fetch("/api/health", { credentials: "include", signal: loadSignal() });
      if (!res.ok) {
        cachedHealthValue = null;
        cachedHealthExpiresAt = 0;
        return null;
      }
      const data = (await res.json()) as ServerHealth;
      cachedHealthValue = data;
      cachedHealthExpiresAt = Date.now() + HEALTH_CACHE_TTL_MS;
      return data;
    } catch {
      cachedHealthValue = null;
      cachedHealthExpiresAt = 0;
      return null;
    } finally {
      queueMicrotask(() => {
        if (inFlightHealthPromise === pending) {
          inFlightHealthPromise = null;
        }
      });
    }
  })();
  inFlightHealthPromise = pending;
  return raceWithAbort(pending, signal);
}

/** Pipeline phân tích: đầu vào chuẩn hóa text/document/code/image (M4), có retry giới hạn cho lỗi mạng/gateway tạm thời.
 *  `attemptId` (một lần bấm gửi) đi thành `Idempotency-Key`; mọi lần thử lại trong lời gọi này dùng CHUNG nó, nên máy chủ
 *  chạy tuyến tối đa một lần cho lượt gửi ấy (`backend/app/idempotency.py`). */
export async function analyzeViaServer(
  input: InputPayload,
  signal?: AbortSignal,
  retryPolicy?: AnalyzeRetryPolicy,
  attemptId?: string,
): Promise<SimulationEnvelope | AnalysisUnsupported> {
  return docPhanHoiPhanTich(
    await postJsonWithBoundedRetry<unknown>(
      "/api/analyze",
      { input },
      signal,
      retryPolicy,
      attemptId ? { "Idempotency-Key": attemptId } : undefined,
    ),
  );
}

/**
 * Migration Stage 2 (run `scene3d-to-hybrid-v2-replacement`): khi máy chủ bật tay tuyến Hybrid V2 cục bộ, `/api/analyze`
 * trả phản hồi Adapter /4 (`hybrid-route-d-simulation/4`). Nó đi qua ĐÚNG bộ đọc đã kiểm của tuyến ấy
 * (`docPhanHoiHybrid`): phục vụ ⇒ envelope mang view đã kiểm; từ chối ⇒ envelope từ chối nguyên vẹn. Phản hồi /4 không
 * qua được bộ đọc ⇒ một lời từ chối của HỆ (không phải lỗi đề), không bao giờ là cảnh. Phản hồi tuyến mặc định đi nguyên.
 */
export function docPhanHoiPhanTich(raw: unknown): SimulationEnvelope | AnalysisUnsupported {
  if (typeof raw !== "object" || raw === null || (raw as { schema_version?: unknown }).schema_version !== HYBRID_SIMULATION_SCHEMA) {
    return raw as SimulationEnvelope | AnalysisUnsupported;
  }
  const r = docPhanHoiHybrid(raw);
  if (!r.ok) {
    return {
      status: "unsupported",
      reason: "Kết quả của tuyến Hybrid không qua được bước kiểm tra nên không được hiển thị.",
      failure_category: "verification_gap",
      error_code: "HYBRID_RESPONSE_INVALID",
    };
  }
  const srvVer = getEnvelopeServerVersions(raw);
  if (srvVer && r.envelope && typeof r.envelope === "object") {
    setEnvelopeServerVersions(r.envelope, srvVer);
  }
  return r.envelope as unknown as SimulationEnvelope | AnalysisUnsupported;
}

/* ── Đọc ảnh đề bài — TẦNG A (PHOTO_PROBLEM_TO_SCENE_END_TO_END) ─────────────
 *
 * `/api/image/extract` KHÔNG dựng mô phỏng. Nó trả bản chép + chỗ đọc không
 * chắc + phán quyết tất định của máy chủ; người học sửa rồi mới gửi VĂN BẢN qua
 * `analyzeViaServer` — đúng đường gõ tay. Hình dạng dưới đây khớp
 * `ImageProblemExtraction` / `ExtractionResult.to_response` phía backend. */

export type PhotoRotation = 0 | 90 | 180 | 270;

export interface PhotoMathExpression {
  verbatim: string;
  normalized: string;
}

export interface PhotoUncertainToken {
  token: string;
  alternatives: string[];
  location: string;
  reason: string;
  /* OCR local (run `image-first-ocr-verified-geometry`): vị trí ký tự trong `problem_text`, ảnh cắt nguồn. */
  kind?: "math" | "prose" | "structure" | "choice" | "diagram" | string;
  span_id?: string;
  span_start?: number;
  span_end?: number;
  crop_data_url?: string | null;
  source?: "local_ocr" | string;
  reason_code?: string | null;
}

export interface PhotoExtraction {
  problem_text_verbatim: string;
  problem_text_normalized: string;
  math_expressions: PhotoMathExpression[];
  named_points: string[];
  named_lines: string[];
  named_planes: string[];
  named_solids: string[];
  given_relations: string[];
  has_diagram: boolean;
  diagram_observations: string[];
  text_diagram_conflicts: string[];
  uncertain_tokens: PhotoUncertainToken[];
  missing_regions: string[];
  confidence: number;
}

export interface PhotoAssessment {
  status: "ready_for_review" | "rejected";
  /** Mã máy đọc — CHỈ để chọn hành vi, KHÔNG BAO GIỜ hiển thị. */
  rejection_code: string | null;
  review_flags: string[];
  requires_confirmation: boolean;
  problem_text: string;
  learner_message: string | null;
  flag_messages: string[];
}

export interface ImageExtractionResponse {
  status: "ok";
  extraction: PhotoExtraction;
  assessment: PhotoAssessment;
  image: {
    sha256: string;
    width: number;
    height: number;
    source_mime: string;
    exif_orientation: number;
    rotation_applied: number;
    downscaled: boolean;
    metadata_removed: boolean;
    source_had_gps: boolean;
  };
  provenance?: Record<string, unknown>;
  cached: boolean;
}

export interface ImageExtractionRequest {
  content: string;
  mime_type?: string;
  filename?: string;
  rotation: PhotoRotation;
}

/** Gửi ảnh đề bài cho máy chủ đọc. `signal` huỷ được khi người học thay ảnh. */
export async function extractImageViaServer(
  req: ImageExtractionRequest,
  signal?: AbortSignal,
): Promise<ImageExtractionResponse> {
  return postJson("/api/image/extract", req, signal);
}

/* repo-cleanup: `editViaServer` (`/api/edit`, gỡ ở LEGACY_INFORMATICS_REMOVAL) và `explainViaServer` (`/api/explain`,
   gỡ ở M13 — không còn người gọi trực tiếp) đã xoá cùng 2 endpoint backend không người gọi. */

/* ── Chuẩn bị đầu vào thống nhất (Ảnh · PDF · DOCX · Văn bản kèm tệp) ───────── */

export interface UnifiedCandidateProblem {
  candidate_id: string;
  label: string;
  preview_snippet: string;
  preview_data_url: string | null;
  page_number: number | null;
  has_figure: boolean;
  problem_text: string | null;
  source_attachment_ids?: string[];
  source_bbox?: [number, number, number, number] | null;
}

export interface UnifiedInputAttachmentPayload {
  attachment_id: string;
  order_index: number;
  source_type?: "camera" | "upload" | "image" | "pdf" | "docx" | "document" | "paste";
  content: string;
  mime_type?: string;
  filename?: string;
}

export interface UnifiedInputPrepareRequest {
  request_id?: string;
  content?: string;
  mime_type?: string;
  filename?: string;
  attachments?: UnifiedInputAttachmentPayload[];
  user_text?: string;
  selected_candidate_id?: string;
}

export interface UnifiedInputPrepareResponse {
  schema: "unified-input-prepare/1";
  request_id?: string;
  status: "ready" | "needs_selection" | "needs_confirmation" | "rejected";
  source_kind: "image" | "pdf" | "docx";
  problem_text: string;
  learner_message: string | null;
  reason_code: string | null;
  flag_messages: string[];
  uncertain_tokens: PhotoUncertainToken[];
  missing_regions: string[];
  candidates: UnifiedCandidateProblem[];
  provenance: Record<string, unknown>;
  metrics: {
    vlm_calls: number;
    used_vlm: boolean;
    raw_input_bytes: number;
    vlm_payload_bytes: number;
    uncropped_baseline_bytes: number;
    processing_ms: number;
  };
}

export async function prepareUnifiedInputViaServer(
  req: UnifiedInputPrepareRequest,
  signal?: AbortSignal,
): Promise<UnifiedInputPrepareResponse> {
  return postJson("/api/input/prepare", req, signal);
}
