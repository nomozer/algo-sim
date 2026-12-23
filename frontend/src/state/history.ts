import { loadSignal } from "./load-signal";
import type { SimulationEnvelope, VisualMode } from "../simulations/types";
import { hopLeScene3D, normalizeCylinderEnvelopeTitle } from "../simulations/domains/geometry/scene3d-validate";
export { normalizeCylinderEnvelopeTitle };
import { hybridViewCua, kiemHybridView, KHOA_HYBRID_VIEW } from "../simulations/domains/geometry/hybrid-preview-adapter";

/**
 * LỊCH SỬ HỌC CỤC BỘ (M9-UX1) — dữ liệu BỀN, tách hẳn khỏi runtime store.
 *
 * Mục đích: học sinh phân tích một đề trên lớp, đóng trình duyệt, về nhà mở
 * lại ĐÚNG mô phỏng đó mà KHÔNG tốn thêm lượt gọi AI. Vì vậy thứ được lưu là
 * `SimulationEnvelope` ĐÃ QUA server-side validation — mở lại = loadEnvelope
 * (module.validateConfig + module.init đều tất định), không đi qua pipeline.
 *
 * CHÍNH SÁCH LƯU:
 * - localStorage (cho phiên khách / bộ đệm cục bộ); đồng bộ `/api/history` khi
 *   đã đăng nhập; node/SSR → shim in-memory.
 * - Schema CÓ VERSION; entry hỏng / version lạ bị bỏ qua êm (không ném).
 * - Tối đa HISTORY_MAX_ITEMS = 30 — evict item xem lâu nhất. Một bài nặng tới 200 KB nên 30 bài có thể vượt giới hạn
 *   ~5 triệu ký tự của localStorage: quá HISTORY_MAX_CHARS thì bài xem lâu nhất chỉ còn trong bộ nhớ của trang (đã
 *   đăng nhập thì máy chủ vẫn giữ), bài vừa mở luôn được ghi.
 * - MỖI BẢN GHI MỘT KHOÁ (`algosim.history.v1:<id>`, từ 2026-11-06): hai tab cùng origin thấy localStorage của nhau
 *   TRỄ (mỗi renderer Chromium giữ bản sao, đồng bộ bất đồng bộ), nên đọc-sửa-ghi cả danh sách trong MỘT khoá làm
 *   mất bản ghi của tab kia (đo thật: run axo-hybrid4-final-premerge-hardening, two-tab). Khoá riêng ⇒ hai tab không
 *   bao giờ ghi đè bản ghi của nhau; cùng một bản ghi thì bên ghi sau thắng (cùng một lần học). Khoá cũ một-mảng
 *   (`algosim.history.v1`) được chuyển sang khi đọc rồi xoá.
 * - CHỈ lưu trường whitelist. KHÔNG BAO GIỜ lưu: key/secret, blob/tệp gốc,
 *   prediction tạm, nhánh what-if, camera/WebGL, hội thoại AI.
 * - Tiến độ TRÌNH BÀY an toàn được phép: lastCursor (timeline là tất định nên
 *   goToStep khôi phục đúng), visualMode.
 */

/**
 * v2 (M17-RC1 §C1): envelope lưu TRƯỚC khi có cổng semantic-completeness có
 * thể là mô phỏng TRẢ LỜI NỬA VỜI — vd đề hỏi cả bốn cách duyệt cây nhưng
 * envelope chỉ dựng một, hoặc đề hỏi cả max lẫn min mà chỉ có max. Mở lại
 * những entry đó là tái hiện đúng lỗi vừa đóng, dù bản thân đường mở lại là
 * zero-AI và tất định (bất biến #17 không đổi).
 *
 * Vì vậy bump version = BỎ entry cũ, có chủ đích. Đánh đổi: học sinh mất lịch
 * sử cục bộ đã lưu; đổi lại không có mô phỏng thiếu sót nào sống sót qua bản
 * vá. Lịch sử là tiện ích cục bộ, không phải sổ gốc — chấp nhận được.
 */
export const HISTORY_SCHEMA_VERSION = 2;
export const HISTORY_MAX_ITEMS = 30;
/** Leaves room for the other keys (draft, open tabs): one origin gets about 5 million characters, in Safari half of that. */
const HISTORY_MAX_CHARS = 2_000_000;
/** Khoá cũ: cả danh sách trong một mảng JSON — chỉ còn để chuyển sang khoá từng bản ghi. */
const LEGACY_KEY = "algosim.history.v1";
/** Khoá của MỘT bản ghi: tiền tố + `id`. */
export const HISTORY_ITEM_KEY_PREFIX = "algosim.history.v1:";
/** Written just before a deleted record's key goes, so that other tabs can tell deleting from making room. */
const REMOVED = "";
/** Khoá lưu tùy chọn quản lý bài toán cục bộ (ghim / tên tùy chỉnh). */
export const PROBLEM_META_KEY = "algosim.problem_meta.v1";
/** Khoá lưu các lượt xử lý bài toán (`needs_attention` / `in_progress`) qua lần tải lại trang (V7/V8 Phase 7). */
export const PROBLEM_PROCESSING_RECORDS_KEY = "algosim.processing_records.v1";
/** Khoá lưu bản nháp đề bài cục bộ (`algosim.draft.v1`) để không mất đề bài khi tải lại trang hoặc chuyển tab. */
export const PROBLEM_DRAFT_STORAGE_KEY = "algosim.draft.v1";
/** Thông điệp chuẩn khi một tác vụ `in_progress` bị ngắt kết nối giữa chừng do tải lại trang (V8 Phase 7.1 & 7.2). */
export const INTERRUPTED_BY_RELOAD_REASON =
  "Kết nối xử lý bị ngắt khi tải lại trang (chưa xác nhận trạng thái máy chủ)";

export type ProblemProcessingFailureKind = "CONNECTION_INTERRUPTED" | "PROBLEM_ERROR";

export interface ProblemLocalMeta {
  pinned?: boolean;
  pinnedAt?: number | null;
  customTitle?: string | null;
}

export interface PersistedProblemProcessingRecord {
  readonly canonicalId: string;
  readonly title: string;
  readonly problemStatement: string;
  readonly status: "in_progress" | "needs_attention";
  readonly reasonCode?: string | null;
  readonly reasonMessage?: string | null;
  readonly interruptedByReload?: boolean;
  readonly failureKind?: ProblemProcessingFailureKind | null;
  readonly unsupported?: unknown;
  readonly clientFailure?: unknown;
  readonly analysisError?: string | null;
  readonly createdAt: number;
  readonly updatedAt: number;
}

/**
 * Loại bỏ các tiền tố trạng thái tạm thời (nếu có) để không bao giờ ghi cứng tiền tố trạng thái
 * vào `customTitle` hoặc `title` của bài toán.
 */
export function stripStatusPrefixesFromTitle(raw: string | null | undefined): string {
  if (!raw) return "";
  return raw
    .replace(
      /^(?:\[(?:Đang tiến hành|Cần chú ý|Sẵn sàng|Đang xử lý|Lỗi)\]\s*|(?:Đang tiến hành|Cần chú ý|Sẵn sàng|Đang mở)\s*[·:—–-]\s*)+/iu,
      "",
    )
    .trim();
}

/** Tập con của Web Storage mà lịch sử cần (liệt kê khoá để đọc các bản ghi). */
export interface StorageLike {
  getItem(key: string): string | null;
  setItem(key: string, value: string): void;
  removeItem(key: string): void;
  key(index: number): string | null;
  readonly length: number;
}

export interface HistoryItem {
  id: string;
  schemaVersion: typeof HISTORY_SCHEMA_VERSION;
  title: string;
  simulationId: string;
  domain: string;
  /** Envelope ĐÃ VALIDATE — đủ để mở lại zero-AI qua loadEnvelope. */
  envelope: SimulationEnvelope;
  /** Đề gốc học sinh nhập (nếu có) — chỉ text đã chuẩn hoá, không tệp gốc. */
  originalInput: string | null;
  createdAt: number;
  updatedAt: number;
  lastViewedAt: number;
  /** Tiến độ trình bày an toàn (null = chưa ghi). */
  lastCursor: number | null;
  visualMode: VisualMode | null;
  /** V5: Trạng thái ghim bài toán lên đầu danh sách (lưu cục bộ). */
  pinned?: boolean;
  pinnedAt?: number | null;
  /** V5: Tên hiển thị tùy chỉnh do người dùng đặt qua hành động Đổi tên. */
  customTitle?: string | null;
  /** Mã bài mẫu thư viện chính tắc (nếu bản ghi xuất phát từ thư viện mẫu). */
  sampleId?: string | null;
  /** Phiên bản cache/policy của máy chủ đã sinh bản ghi lịch sử này (null trên bản ghi cũ). */
  cacheVersion?: string | null;
  policyVersion?: string | null;
  /** Cờ máy chủ báo bản ghi cũ đủ điều kiện làm mới lười an toàn khi mở lại. */
  refreshEligible?: boolean;
  /** Lý do bảo vệ không tự ghi đè (`TEACHER_STEP_EDITS`, `NON_GEOMETRY`, ...). */
  protectedReason?: string | null;
}

/** Đồng hồ đơn điệu tăng — tránh hoà lastViewedAt khi ghi liên tiếp trong 1ms. */
let lastTick = 0;
function now(): number {
  const t = Date.now();
  lastTick = t > lastTick ? t : lastTick + 1;
  return lastTick;
}

/** Hash tất định (djb2) — id lịch sử = simulation_id + config đã validate. */
/**
 * ĐỊNH DANH CHƯƠNG TRÌNH BIÊN DỊCH (compiled geometry identity): `simulation_id + config`. Dùng để nhận ra bài
 * mẫu và làm khoá cho lần mở KHÔNG kèm đề (bài mẫu, route). Không phải định danh lần gửi: hai đề khác nhau có
 * thể biên dịch ra cùng chương trình.
 */
export function historyIdOf(env: SimulationEnvelope): string {
  const s = `${env.simulation_id}|${JSON.stringify(env.config)}`;
  let h = 5381;
  for (let i = 0; i < s.length; i++) h = ((h << 5) + h + s.charCodeAt(i)) | 0;
  return `h${(h >>> 0).toString(36)}`;
}

/** cyrb53 — băm 53 bit tất định, đồng bộ (đủ cho ≤ 30 bản ghi mỗi người; không dùng cho bảo mật). */
function cyrb53(s: string): string {
  let h1 = 0xdeadbeef;
  let h2 = 0x41c6ce57;
  for (let i = 0; i < s.length; i++) {
    const c = s.charCodeAt(i);
    h1 = Math.imul(h1 ^ c, 2654435761);
    h2 = Math.imul(h2 ^ c, 1597334677);
  }
  h1 = Math.imul(h1 ^ (h1 >>> 16), 2246822507) ^ Math.imul(h2 ^ (h2 >>> 13), 3266489909);
  h2 = Math.imul(h2 ^ (h2 >>> 16), 2246822507) ^ Math.imul(h1 ^ (h1 >>> 13), 3266489909);
  return (4294967296 * (2097151 & h2) + (h1 >>> 0)).toString(36);
}

/** Đề đã chuẩn hoá (NFC, gộp khoảng trắng) hoặc `null` khi rỗng. */
export function normalizeStatement(text: string | null | undefined): string | null {
  const t = (text ?? "").normalize("NFC").replace(/\s+/gu, " ").trim();
  return t || null;
}

/**
 * ĐỊNH DANH SCENE3D của một kết quả đã chấp nhận (băm nội dung `scene3d`, `null` khi không có). Bỏ qua khoá bắt đầu
 * bằng `_`: đó là cờ chạy-thời-gian của trình xem (vd `_auxiliaryShown`) mà bản trước 2026-11-05 ghi thẳng vào đối
 * tượng cảnh và có thể đã bị lưu kèm bản ghi; chúng không phải nội dung hình học.
 */
export function sceneDigestOf(env: SimulationEnvelope): string {
  return cyrb53(JSON.stringify((env as { scene3d?: unknown }).scene3d ?? null, (k, v) => (k.startsWith("_") ? undefined : v)));
}

/**
 * ĐỊNH DANH LẦN GỬI (submission/attempt identity): chương trình biên dịch + đề đã chuẩn hoá + Scene3D. Cùng đề,
 * cùng kết quả ⇒ cùng một lần học; khác đề HOẶC khác cảnh ⇒ bản ghi riêng, không ghi đè lần gửi trước.
 * Khoá `s…` là chuỗi mờ ≤ 80 ký tự như `history_key` phía máy chủ yêu cầu; không đổi khoá của bản ghi cũ.
 */
/**
 * ĐỊNH DANH LẦN GỬI (attempt identity): tạo MỘT lần khi học sinh bấm gửi, không suy từ nội dung, tiêu đề hay chương
 * trình biên dịch. Thử lại do lỗi mạng nằm trong cùng lời gọi `analyzeViaServer` nên dùng chung ID này; bấm gửi lần
 * nữa là lần học mới. `getRandomValues` (có cả ngoài secure context, khác `randomUUID`), 128 bit, 33 ký tự ≤ 80
 * (`history_key` máy chủ).
 */
export function newAttemptId(): string {
  const b = new Uint8Array(16);
  globalThis.crypto.getRandomValues(b);
  return `a${Array.from(b, (x) => x.toString(16).padStart(2, "0")).join("")}`;
}

export function submissionIdOf(env: SimulationEnvelope, statement: string): string {
  return `s${cyrb53(`${historyIdOf(env)}|${statement}|${sceneDigestOf(env)}`)}`;
}

/** Chỉ giữ đúng các trường của hợp đồng envelope — lọc mọi thứ thừa/rò rỉ. */
export function sanitizeEnvelope(
  env: SimulationEnvelope,
  problemStatement?: string | null,
): SimulationEnvelope {
  const raw = env as SimulationEnvelope & {
    scene3d?: unknown;
    alternative_plans?: unknown;
    route_d_simulation?: unknown;
    dynamic_construction?: unknown;
  };
  const safeScene = hopLeScene3D(raw.scene3d) ? raw.scene3d : null;
  const resolvedStmt =
    (typeof env.problem_statement === "string" && env.problem_statement.trim()
      ? env.problem_statement
      : null) ?? normalizeStatement(problemStatement);
  const safeTitle = normalizeCylinderEnvelopeTitle(env.title, safeScene, resolvedStmt);
  const base: SimulationEnvelope & { scene3d?: unknown } = {
    status: "ok",
    simulation_id: env.simulation_id,
    domain: env.domain,
    visual_mode: env.visual_mode,
    title: safeTitle,
    description: env.description ?? null,
    config: env.config,
    notes: env.notes ?? null,
  };
  // Đề người học đóng dấu trên envelope (main 928fb880) đi theo bản ghi; không thuộc khoá định danh nào.
  if (typeof env.problem_statement === "string" && env.problem_statement.trim()) {
    base.problem_statement = env.problem_statement;
  }
  if (raw.scene3d !== undefined && raw.scene3d !== null) {
    base.scene3d = raw.scene3d;
  }
  if (Array.isArray(raw.alternative_plans)) {
    const validPlans = raw.alternative_plans.filter(
      (plan): plan is Record<string, unknown> =>
        Boolean(plan && typeof plan === "object" && hopLeScene3D((plan as { scene3d?: unknown }).scene3d)),
    );
    if (validPlans.length > 0) {
      Object.assign(base, { alternative_plans: validPlans });
    }
  }
  if (raw.route_d_simulation && typeof raw.route_d_simulation === "object" && !Array.isArray(raw.route_d_simulation)) {
    Object.assign(base, { route_d_simulation: raw.route_d_simulation });
  }
  if (raw.dynamic_construction && typeof raw.dynamic_construction === "object" && !Array.isArray(raw.dynamic_construction)) {
    Object.assign(base, { dynamic_construction: raw.dynamic_construction });
  }
  // Source evidence belongs to this scene and attempt; losing it changes goal classification after reopening.
  const hybrid = hybridViewCua(env);
  if (hybrid && safeScene && kiemHybridView(hybrid, safeScene) === null) {
    Object.assign(base, { [KHOA_HYBRID_VIEW]: hybrid });
  }
  return base;
}

function isValidItem(x: unknown): x is HistoryItem {
  if (typeof x !== "object" || x === null) return false;
  const r = x as Record<string, unknown>;
  return (
    r.schemaVersion === HISTORY_SCHEMA_VERSION &&
    typeof r.id === "string" &&
    typeof r.title === "string" &&
    typeof r.simulationId === "string" &&
    typeof r.envelope === "object" &&
    r.envelope !== null &&
    typeof (r.envelope as Record<string, unknown>).simulation_id === "string"
  );
}

export interface HistoryStore {
  list(): HistoryItem[];
  /**
   * `recordId`: định danh LẦN HỌC đã biết — ID lần gửi (`newAttemptId`, tạo khi học sinh bấm gửi) hoặc ID của bản ghi
   * đang mở lại. Có `recordId` ⇒ bản ghi được khoá đúng theo nó (thử lại / mở lại không nhân bản, hai lần gửi độc lập
   * không gộp). Không có ⇒ khoá theo nội dung như cũ (bài mẫu, bài giao, bản ghi cũ).
   */
  record(env: SimulationEnvelope, originalInput: string | null, recordId?: string): HistoryItem;
  touch(id: string, patch: { lastCursor?: number; visualMode?: VisualMode }): void;
  updateInPlace?(
    id: string,
    patch: {
      envelope?: SimulationEnvelope;
      title?: string;
      simulationId?: string;
      sampleId?: string | null;
      lastCursor?: number | null;
      cacheVersion?: string | null;
      policyVersion?: string | null;
      refreshEligible?: boolean;
      protectedReason?: string | null;
    },
  ): HistoryItem | null;
  setPinned(id: string, pinned: boolean): HistoryItem | null;
  rename(id: string, newTitle: string): HistoryItem | null;
  getMeta(id: string): ProblemLocalMeta | null;
  readProcessingRecords(opts?: {
    recoverReloadInterrupted?: boolean;
  }): Record<string, PersistedProblemProcessingRecord>;
  writeProcessingRecords(
    records: Readonly<Record<string, PersistedProblemProcessingRecord>>,
  ): void;
  clearProcessingRecords(): void;
  clearAccountData(opts?: { preserveDraft?: boolean }): void;
  readDraftText(): string;
  writeDraftText(text: string): void;
  flushDraftText?(): void;
  clearDraftText(): void;
  remove(id: string): void;
  clear(): void;
  /** `known`: the ids listed when `items` were asked for; a record made since then is not in `items` and stays. */
  replaceAll?(items: HistoryItem[], known?: readonly string[]): void;
  /** Takes a `storage` event: a record deleted in another tab leaves this tab's memory too. */
  forgetRemoved?(key: string | null, newValue: string | null): void;
}

function getSessionStorageSafe(): StorageLike | null {
  try {
    if (typeof window === "undefined") return null;
    const ss = (window as { sessionStorage?: StorageLike }).sessionStorage;
    if (!ss || typeof ss.getItem !== "function" || typeof ss.setItem !== "function") return null;
    return ss;
  } catch {
    return null;
  }
}

export function createHistoryStore(storage: StorageLike | null): HistoryStore {
  /** khoá → (chuỗi đã đọc, bản ghi đã kiểm) — chỉ parse lại khoá có chuỗi đổi. */
  const cache = new Map<string, { raw: string; item: HistoryItem | null }>();
  /** khoá → bản ghi không còn chỗ trong localStorage, chỉ giữ cho trang đang mở. */
  const spilled = new Map<string, string>();

  function readMetaMap(): Record<string, ProblemLocalMeta> {
    if (!storage) return {};
    try {
      const raw = storage.getItem(PROBLEM_META_KEY);
      if (!raw) return {};
      const parsed: unknown = JSON.parse(raw);
      if (typeof parsed !== "object" || parsed === null || Array.isArray(parsed)) return {};
      return parsed as Record<string, ProblemLocalMeta>;
    } catch {
      return {};
    }
  }

  function writeMetaMap(map: Record<string, ProblemLocalMeta>): void {
    if (!storage) return;
    try {
      storage.setItem(PROBLEM_META_KEY, JSON.stringify(map));
    } catch {
      /* storage đầy/bị chặn → bỏ qua êm */
    }
  }

  function readRawProcessingRecords(): Record<string, PersistedProblemProcessingRecord> {
    const ss = getSessionStorageSafe();
    let raw: string | null = null;
    try {
      raw = storage?.getItem(PROBLEM_PROCESSING_RECORDS_KEY) ?? null;
      if (!raw && ss) {
        raw = ss.getItem(PROBLEM_PROCESSING_RECORDS_KEY);
      }
    } catch {
      raw = null;
    }
    if (!raw) return {};
    try {
      const parsed: unknown = JSON.parse(raw);
      if (typeof parsed !== "object" || parsed === null || Array.isArray(parsed)) {
        return {};
      }
      const out: Record<string, PersistedProblemProcessingRecord> = {};
      for (const [k, v] of Object.entries(parsed as Record<string, unknown>)) {
        if (!v || typeof v !== "object") continue;
        const r = v as Record<string, unknown>;
        const canonicalId = typeof r.canonicalId === "string" && r.canonicalId.trim() ? r.canonicalId.trim() : k;
        const status = r.status === "in_progress" || r.status === "needs_attention" ? r.status : null;
        if (!canonicalId || !status) continue;
        const rawTitle = typeof r.title === "string" ? r.title : "";
        const cleanTitle = stripStatusPrefixesFromTitle(rawTitle) || "Bài toán cần chú ý";
        const stmt = typeof r.problemStatement === "string" ? r.problemStatement : "";
        const reasonCode = typeof r.reasonCode === "string" ? r.reasonCode : null;
        const isReloadInterrupted =
          status === "needs_attention" &&
          (r.interruptedByReload === true ||
            reasonCode === "INTERRUPTED_BY_RELOAD" ||
            r.failureKind === "CONNECTION_INTERRUPTED");
        const failureKind: ProblemProcessingFailureKind | null =
          status === "in_progress"
            ? null
            : r.failureKind === "CONNECTION_INTERRUPTED" || isReloadInterrupted
              ? "CONNECTION_INTERRUPTED"
              : "PROBLEM_ERROR";
        const createdAt = typeof r.createdAt === "number" && Number.isFinite(r.createdAt) ? r.createdAt : now();
        const updatedAt = typeof r.updatedAt === "number" && Number.isFinite(r.updatedAt) ? r.updatedAt : createdAt;
        out[canonicalId] = {
          canonicalId,
          title: cleanTitle,
          problemStatement: stmt,
          status,
          reasonCode,
          reasonMessage: typeof r.reasonMessage === "string" ? r.reasonMessage : null,
          interruptedByReload: isReloadInterrupted,
          failureKind,
          unsupported: r.unsupported ?? null,
          clientFailure: r.clientFailure ?? null,
          analysisError: typeof r.analysisError === "string" ? r.analysisError : null,
          createdAt,
          updatedAt,
        };
      }
      return out;
    } catch {
      return {};
    }
  }

  function writeRawProcessingRecords(
    records: Readonly<Record<string, PersistedProblemProcessingRecord>>,
  ): void {
    const serialized = JSON.stringify(records);
    if (storage) {
      try {
        storage.setItem(PROBLEM_PROCESSING_RECORDS_KEY, serialized);
      } catch {
        /* bỏ qua êm */
      }
    }
    const ss = getSessionStorageSafe();
    if (ss) {
      try {
        ss.setItem(PROBLEM_PROCESSING_RECORDS_KEY, serialized);
      } catch {
        /* bỏ qua êm */
      }
    }
  }

  let pendingDraftMirror: string | null = null;
  let draftSyncTimer: ReturnType<typeof setTimeout> | null = null;
  let draftFlushRegistered = false;

  function persistDraftTextNow(text: string): void {
    if (storage) {
      try {
        storage.setItem(PROBLEM_DRAFT_STORAGE_KEY, text);
      } catch {
        /* bỏ qua êm */
      }
    }
    const ss = getSessionStorageSafe();
    if (ss) {
      try {
        ss.setItem(PROBLEM_DRAFT_STORAGE_KEY, text);
      } catch {
        /* bỏ qua êm */
      }
    }
  }

  function flushPendingDraftSync(): void {
    if (draftSyncTimer !== null) {
      clearTimeout(draftSyncTimer);
      draftSyncTimer = null;
    }
    if (pendingDraftMirror !== null) {
      persistDraftTextNow(pendingDraftMirror);
    }
  }

  function readDraftTextRaw(): string {
    if (pendingDraftMirror !== null) {
      return pendingDraftMirror;
    }
    const ss = getSessionStorageSafe();
    try {
      const fromStorage = storage?.getItem(PROBLEM_DRAFT_STORAGE_KEY) ?? null;
      if (typeof fromStorage === "string" && fromStorage.length > 0) {
        return fromStorage;
      }
      const fromSession = ss?.getItem(PROBLEM_DRAFT_STORAGE_KEY) ?? null;
      if (typeof fromSession === "string" && fromSession.length > 0) {
        return fromSession;
      }
    } catch {
      /* bỏ qua êm */
    }
    return "";
  }

  function writeDraftTextRaw(text: string): void {
    const trimmed = text.trim();
    if (!trimmed) {
      clearDraftTextRaw();
      return;
    }
    pendingDraftMirror = text;
    if (
      !draftFlushRegistered &&
      typeof window !== "undefined" &&
      typeof window.addEventListener === "function"
    ) {
      draftFlushRegistered = true;
      window.addEventListener("pagehide", flushPendingDraftSync);
      window.addEventListener("beforeunload", flushPendingDraftSync);
      if (typeof document !== "undefined" && typeof document.addEventListener === "function") {
        document.addEventListener("visibilitychange", () => {
          if (document.visibilityState === "hidden") {
            flushPendingDraftSync();
          }
        });
      }
    }
    if (draftSyncTimer !== null) {
      clearTimeout(draftSyncTimer);
    }
    draftSyncTimer = setTimeout(() => {
      draftSyncTimer = null;
      if (pendingDraftMirror !== null) {
        persistDraftTextNow(pendingDraftMirror);
      }
    }, 250);
  }

  function clearDraftTextRaw(): void {
    if (draftSyncTimer !== null) {
      clearTimeout(draftSyncTimer);
      draftSyncTimer = null;
    }
    pendingDraftMirror = null;
    if (storage) {
      try {
        storage.removeItem(PROBLEM_DRAFT_STORAGE_KEY);
      } catch {
        /* bỏ qua êm */
      }
    }
    const ss = getSessionStorageSafe();
    if (ss) {
      try {
        ss.removeItem(PROBLEM_DRAFT_STORAGE_KEY);
      } catch {
        /* bỏ qua êm */
      }
    }
  }

  function applyMetaToItem(item: HistoryItem, meta?: ProblemLocalMeta): HistoryItem {
    const rawCustomTitle = (meta?.customTitle ?? item.customTitle ?? "").trim();
    const customTitle = stripStatusPrefixesFromTitle(rawCustomTitle) || null;
    const pinned = Boolean(meta?.pinned ?? item.pinned);
    const pinnedAt = pinned ? (meta?.pinnedAt ?? item.pinnedAt ?? item.updatedAt) : null;
    if (!customTitle && item.pinned === pinned && (item.pinnedAt ?? null) === pinnedAt) {
      return item;
    }
    return {
      ...item,
      title: customTitle ?? item.title,
      customTitle,
      pinned,
      pinnedAt,
      envelope: customTitle ? { ...item.envelope, title: customTitle } : item.envelope,
    };
  }

  function parseItem(raw: string): HistoryItem | null {
    try {
      const it: unknown = JSON.parse(raw);
      if (!isValidItem(it)) return null;
      const rawScene = (it.envelope as SimulationEnvelope & { scene3d?: unknown }).scene3d;
      const safeScene = hopLeScene3D(rawScene) ? rawScene : null;
      const hasCustomTitle = typeof it.customTitle === "string" && it.customTitle.trim().length > 0;
      const itemStmt = it.originalInput ?? it.envelope.problem_statement ?? null;
      const normTitle = hasCustomTitle
        ? it.customTitle!.trim()
        : normalizeCylinderEnvelopeTitle(it.title, safeScene, itemStmt);
      const normEnvTitle = hasCustomTitle
        ? it.customTitle!.trim()
        : normalizeCylinderEnvelopeTitle(it.envelope.title, safeScene, itemStmt);
      return normTitle !== it.title || normEnvTitle !== it.envelope.title
        ? { ...it, title: normTitle, envelope: { ...it.envelope, title: normEnvTitle } }
        : it;
    } catch {
      return null; // JSON rác → bỏ qua êm
    }
  }

  function itemKeys(s: StorageLike): string[] {
    const out: string[] = [];
    for (let i = 0; i < s.length; i++) {
      const k = s.key(i);
      if (k !== null && k.startsWith(HISTORY_ITEM_KEY_PREFIX)) out.push(k);
    }
    return out;
  }

  /** Khoá một-mảng cũ → khoá từng bản ghi (không ghi đè bản ghi đã có), rồi xoá khoá cũ. Lặp lại vô hại. */
  function migrateLegacy(s: StorageLike): void {
    const raw = s.getItem(LEGACY_KEY);
    if (raw === null) return;
    try {
      const arr: unknown = JSON.parse(raw);
      if (Array.isArray(arr)) {
        for (const it of arr) {
          if (isValidItem(it) && s.getItem(HISTORY_ITEM_KEY_PREFIX + it.id) === null) {
            s.setItem(HISTORY_ITEM_KEY_PREFIX + it.id, JSON.stringify(it));
          }
        }
      }
    } catch {
      /* khoá cũ hỏng: không có gì để chuyển */
    }
    s.removeItem(LEGACY_KEY);
  }

  function rawOf(key: string): string | null {
    return storage?.getItem(key) ?? spilled.get(key) ?? null;
  }

  function parsed(key: string, raw: string): HistoryItem | null {
    let c = cache.get(key);
    if (!c || c.raw !== raw) {
      c = { raw, item: parseItem(raw) };
      cache.set(key, c);
    }
    return c.item;
  }

  /** Writes one record; when there is no room, the records viewed longer ago make way for it. */
  function save(s: StorageLike, key: string, raw: string, viewedAt: number): void {
    const written = (): boolean => {
      try {
        s.setItem(key, raw);
        spilled.delete(key);
        return true;
      } catch {
        return false; // full or blocked
      }
    };
    if (s.getItem(key) !== null && written()) return; // same record again (a step, a new name): its size hardly changes
    const others = itemKeys(s)
      .filter((k) => k !== key)
      .map((k) => ({ k, text: s.getItem(k) ?? "" }))
      .map(({ k, text }) => ({ k, text, at: parsed(k, text)?.lastViewedAt ?? 0 }))
      .sort((a, b) => a.at - b.at);
    let room = HISTORY_MAX_CHARS - raw.length - others.reduce((n, o) => n + o.text.length, 0);
    while (room < 0 || !written()) {
      const oldest = others.shift();
      if (!oldest || oldest.at >= viewedAt) {
        s.removeItem(key);
        spilled.set(key, raw);
        return;
      }
      s.removeItem(oldest.k);
      spilled.set(oldest.k, oldest.text);
      room += oldest.text.length;
    }
  }

  function read(): HistoryItem[] {
    if (!storage) return [];
    try {
      migrateLegacy(storage);
      const metaMap = readMetaMap();
      const items: HistoryItem[] = [];
      const seen = new Set<string>();
      for (const k of new Set([...itemKeys(storage), ...spilled.keys()])) {
        const raw = rawOf(k);
        if (raw === null) continue;
        seen.add(k);
        const item = parsed(k, raw);
        if (item) {
          items.push(applyMetaToItem({ ...item }, metaMap[item.id]));
        }
      }
      for (const k of [...cache.keys()]) if (!seen.has(k)) cache.delete(k);
      return items;
    } catch {
      return [];
    }
  }

  function readOne(id: string): HistoryItem | null {
    if (!storage) return null;
    try {
      const raw = rawOf(HISTORY_ITEM_KEY_PREFIX + id);
      const item = raw === null ? null : parseItem(raw);
      if (!item) return null;
      const metaMap = readMetaMap();
      return applyMetaToItem({ ...item }, metaMap[id]);
    } catch {
      return null;
    }
  }

  function put(item: HistoryItem, viewedAt = item.lastViewedAt): void {
    if (!storage) return;
    try {
      const persisted = {
        id: item.id,
        schemaVersion: item.schemaVersion,
        title: item.title,
        simulationId: item.simulationId,
        domain: item.domain,
        envelope: item.envelope,
        originalInput: item.originalInput,
        createdAt: item.createdAt,
        updatedAt: item.updatedAt,
        lastViewedAt: item.lastViewedAt,
        lastCursor: item.lastCursor,
        visualMode: item.visualMode,
        ...(item.sampleId !== undefined ? { sampleId: item.sampleId } : {}),
        ...(item.cacheVersion !== undefined ? { cacheVersion: item.cacheVersion } : {}),
        ...(item.policyVersion !== undefined ? { policyVersion: item.policyVersion } : {}),
        ...(item.refreshEligible !== undefined ? { refreshEligible: item.refreshEligible } : {}),
        ...(item.protectedReason !== undefined ? { protectedReason: item.protectedReason } : {}),
      };
      save(storage, HISTORY_ITEM_KEY_PREFIX + item.id, JSON.stringify(persisted), viewedAt);
    } catch {
      /* storage bị chặn → lịch sử là tiện ích, không được phá app */
    }
  }

  function drop(id: string): void {
    spilled.delete(HISTORY_ITEM_KEY_PREFIX + id);
    if (!storage) return;
    try {
      storage.setItem(HISTORY_ITEM_KEY_PREFIX + id, REMOVED);
    } catch {
      /* đầy: các tab khác chỉ biết khi tải lại */
    }
    try {
      storage.removeItem(HISTORY_ITEM_KEY_PREFIX + id);
    } catch {
      /* như trên */
    }
  }

  return {
    list() {
      return read().sort((a, b) => b.lastViewedAt - a.lastViewedAt);
    },

    record(env, originalInput, recordId) {
      const input = normalizeStatement(originalInput);
      const cleanEnv = sanitizeEnvelope(env, input);
      const id = recordId ?? (input ? submissionIdOf(cleanEnv, input) : historyIdOf(env));
      const items = read();
      const metaMap = readMetaMap();
      const t = now();
      const existing =
        items.find((x) => x.id === id) ??
        // Bản ghi cũ (khoá `historyIdOf`) của CHÍNH lần gửi này — cùng chương trình, cùng đề, cùng cảnh — được
        // dùng lại nguyên ID, không nhân bản và không đổi khoá (snapshot `history:<id>`, máy chủ giữ nguyên).
        // Chỉ khi KHÔNG có `recordId`: một lần gửi mới có ID riêng, không bao giờ nhập vào bản ghi cũ trùng nội dung.
        (input && !recordId
          ? items.find((x) =>
              x.id === historyIdOf(env)
              && normalizeStatement(x.originalInput) === input
              && sceneDigestOf(x.envelope) === sceneDigestOf(cleanEnv))
          : undefined);
      if (existing) {
        const meta = metaMap[existing.id];
        const customTitle = (meta?.customTitle ?? existing.customTitle ?? "").trim() || null;
        existing.lastViewedAt = t;
        existing.updatedAt = t;
        // Mở không kèm đề (bài mẫu, route) mà trúng một bản ghi LẦN GỬI cũ (cùng khoá biên dịch): chỉ đánh dấu đã
        // xem, không ghi đè envelope hay đề của lần gửi đó.
        if (input || existing.originalInput === null) {
          existing.title = customTitle ?? cleanEnv.title;
          existing.customTitle = customTitle;
          existing.envelope = customTitle ? { ...cleanEnv, title: customTitle } : cleanEnv;
        }
        put(existing, Infinity);
        return existing;
      }
      const meta = metaMap[id];
      const customTitle = (meta?.customTitle ?? "").trim() || null;
      const pinned = Boolean(meta?.pinned);
      const item: HistoryItem = {
        id,
        schemaVersion: HISTORY_SCHEMA_VERSION,
        title: customTitle ?? cleanEnv.title,
        customTitle,
        pinned,
        pinnedAt: pinned ? (meta?.pinnedAt ?? t) : null,
        simulationId: env.simulation_id,
        domain: env.domain,
        envelope: customTitle ? { ...cleanEnv, title: customTitle } : cleanEnv,
        originalInput: input,
        createdAt: t,
        updatedAt: t,
        lastViewedAt: t,
        lastCursor: null,
        visualMode: null,
      };
      put(item, Infinity);
      items.push(item);
      // Hạn mức: evict item XEM lâu nhất cho tới khi vừa.
      while (items.length > HISTORY_MAX_ITEMS) {
        let oldest = 0;
        for (let i = 1; i < items.length; i++) {
          if (items[i].lastViewedAt < items[oldest].lastViewedAt) oldest = i;
        }
        drop(items[oldest].id);
        items.splice(oldest, 1);
      }
      return item;
    },

    touch(id, patch) {
      const item = readOne(id);
      if (!item) return;
      if (patch.lastCursor !== undefined) item.lastCursor = patch.lastCursor;
      if (patch.visualMode !== undefined) item.visualMode = patch.visualMode;
      const t = now();
      item.lastViewedAt = t;
      item.updatedAt = t;
      put(item);
    },

    updateInPlace(id, patch) {
      const item = readOne(id);
      if (!item) return null;
      const meta = readMetaMap()[id];
      const customTitle = (meta?.customTitle ?? item.customTitle ?? "").trim() || null;
      if (patch.envelope) {
        const cleanEnv = sanitizeEnvelope(patch.envelope, item.originalInput);
        const finalTitle = customTitle ?? (patch.title?.trim() || item.title || cleanEnv.title);
        item.envelope = finalTitle !== cleanEnv.title ? { ...cleanEnv, title: finalTitle } : cleanEnv;
        item.title = finalTitle;
      } else if (patch.title && !customTitle) {
        item.title = patch.title.trim() || item.title;
      }
      if (patch.simulationId) item.simulationId = patch.simulationId;
      if (patch.sampleId !== undefined) item.sampleId = patch.sampleId;
      if (patch.lastCursor !== undefined) item.lastCursor = patch.lastCursor;
      if (patch.cacheVersion !== undefined) item.cacheVersion = patch.cacheVersion;
      if (patch.policyVersion !== undefined) item.policyVersion = patch.policyVersion;
      if (patch.refreshEligible !== undefined) item.refreshEligible = patch.refreshEligible;
      if (patch.protectedReason !== undefined) item.protectedReason = patch.protectedReason;
      item.updatedAt = now();
      put(item);
      return item;
    },

    setPinned(id, pinned) {
      if (!id) return null;
      const t = now();
      const metaMap = readMetaMap();
      const prevMeta = metaMap[id] ?? {};
      metaMap[id] = {
        ...prevMeta,
        pinned,
        pinnedAt: pinned ? t : null,
      };
      writeMetaMap(metaMap);
      const item = readOne(id);
      if (!item) return null;
      item.pinned = pinned;
      item.pinnedAt = pinned ? t : null;
      put(item);
      return item;
    },

    rename(id, newTitle) {
      const trimmed = stripStatusPrefixesFromTitle(newTitle);
      if (!id || !trimmed) return null;
      const t = now();
      const metaMap = readMetaMap();
      const prevMeta = metaMap[id] ?? {};
      metaMap[id] = {
        ...prevMeta,
        customTitle: trimmed,
      };
      writeMetaMap(metaMap);
      const procMap = readRawProcessingRecords();
      if (id in procMap) {
        procMap[id] = {
          ...procMap[id]!,
          title: trimmed,
          updatedAt: t,
        };
        writeRawProcessingRecords(procMap);
      }
      const item = readOne(id);
      if (!item) return null;
      item.title = trimmed;
      item.customTitle = trimmed;
      item.envelope = { ...item.envelope, title: trimmed };
      item.updatedAt = t;
      put(item);
      return item;
    },

    getMeta(id) {
      if (!id) return null;
      const metaMap = readMetaMap();
      const meta = metaMap[id];
      const item = readOne(id);
      if (!meta && !item) return null;
      const rawCustom = (meta?.customTitle ?? item?.customTitle ?? "").trim();
      return {
        pinned: Boolean(meta?.pinned ?? item?.pinned),
        pinnedAt: (meta?.pinned ?? item?.pinned) ? (meta?.pinnedAt ?? item?.pinnedAt ?? null) : null,
        customTitle: stripStatusPrefixesFromTitle(rawCustom) || null,
      };
    },

    readProcessingRecords(opts) {
      const rawMap = readRawProcessingRecords();
      if (!opts?.recoverReloadInterrupted) {
        return rawMap;
      }
      let mutated = false;
      let latestInterruptedStmt = "";
      let latestInterruptedAt = -1;
      const t = now();
      const recovered: Record<string, PersistedProblemProcessingRecord> = {};
      for (const [k, rec] of Object.entries(rawMap)) {
        if (rec.status === "in_progress") {
          mutated = true;
          if (rec.problemStatement.trim() && rec.updatedAt >= latestInterruptedAt) {
            latestInterruptedAt = rec.updatedAt;
            latestInterruptedStmt = rec.problemStatement.trim();
          }
          recovered[k] = {
            ...rec,
            status: "needs_attention",
            reasonCode: rec.reasonCode || "INTERRUPTED_BY_RELOAD",
            reasonMessage: INTERRUPTED_BY_RELOAD_REASON,
            interruptedByReload: true,
            failureKind: "CONNECTION_INTERRUPTED",
            analysisError: rec.analysisError || INTERRUPTED_BY_RELOAD_REASON,
            updatedAt: t,
          };
        } else {
          recovered[k] = rec;
        }
      }
      if (mutated) {
        writeRawProcessingRecords(recovered);
        if (latestInterruptedStmt && !readDraftTextRaw().trim()) {
          writeDraftTextRaw(latestInterruptedStmt);
        }
      }
      return recovered;
    },

    writeProcessingRecords(records) {
      writeRawProcessingRecords(records);
    },

    clearProcessingRecords() {
      if (storage) {
        try {
          storage.removeItem(PROBLEM_PROCESSING_RECORDS_KEY);
        } catch {
          /* bỏ qua êm */
        }
      }
      const ss = getSessionStorageSafe();
      if (ss) {
        try {
          ss.removeItem(PROBLEM_PROCESSING_RECORDS_KEY);
        } catch {
          /* bỏ qua êm */
        }
      }
    },

    readDraftText() {
      return readDraftTextRaw();
    },

    writeDraftText(text) {
      writeDraftTextRaw(text);
    },

    flushDraftText() {
      flushPendingDraftSync();
    },

    clearDraftText() {
      clearDraftTextRaw();
    },

    remove(id) {
      drop(id);
      const metaMap = readMetaMap();
      if (id in metaMap) {
        delete metaMap[id];
        writeMetaMap(metaMap);
      }
      const procMap = readRawProcessingRecords();
      if (id in procMap) {
        delete procMap[id];
        writeRawProcessingRecords(procMap);
      }
    },

    clear() {
      this.clearAccountData({ preserveDraft: false });
    },

    clearAccountData(opts) {
      const preserveDraft = Boolean(opts?.preserveDraft);
      if (!preserveDraft) {
        if (draftSyncTimer !== null) {
          clearTimeout(draftSyncTimer);
          draftSyncTimer = null;
        }
        pendingDraftMirror = null;
      }
      if (storage) {
        try {
          for (const k of itemKeys(storage)) storage.removeItem(k);
          storage.removeItem(LEGACY_KEY);
          storage.removeItem(PROBLEM_META_KEY);
          storage.removeItem(PROBLEM_PROCESSING_RECORDS_KEY);
          if (!preserveDraft) {
            storage.removeItem(PROBLEM_DRAFT_STORAGE_KEY);
          }
        } catch {
          /* như trên */
        }
      }
      const ss = getSessionStorageSafe();
      if (ss) {
        try {
          ss.removeItem(PROBLEM_PROCESSING_RECORDS_KEY);
          if (!preserveDraft) {
            ss.removeItem(PROBLEM_DRAFT_STORAGE_KEY);
          }
        } catch {
          /* như trên */
        }
      }
      cache.clear();
      spilled.clear();
    },

    forgetRemoved(key, newValue) {
      if (key?.startsWith(HISTORY_ITEM_KEY_PREFIX) && newValue === REMOVED) spilled.delete(key);
    },

    replaceAll(items, known) {
      const metaMap = readMetaMap();
      const keep = items.slice(0, HISTORY_MAX_ITEMS).map((it) => applyMetaToItem(it, metaMap[it.id]));
      const ids = new Set(keep.map((x) => x.id));
      for (const old of read()) if (!ids.has(old.id) && (!known || known.includes(old.id))) drop(old.id);
      for (const it of keep.sort((a, b) => b.lastViewedAt - a.lastViewedAt)) put(it);
    },
  };
}

/* ── singleton mặc định cho app ──────────────────────────────────────────── */

function defaultStorage(): StorageLike | null {
  try {
    const ls = (globalThis as { localStorage?: StorageLike }).localStorage;
    if (!ls) return memoryStorage();
    // Safari private mode: tồn tại nhưng ném khi ghi — thử một lần.
    ls.setItem("algosim.history.probe", "1");
    ls.removeItem("algosim.history.probe");
    return ls;
  } catch {
    return memoryStorage();
  }
}

/** Web Storage trong bộ nhớ (node/SSR, Safari private mode, test). */
export function memoryStorage(): StorageLike & { raw: Map<string, string> } {
  const raw = new Map<string, string>();
  return {
    raw,
    getItem: (k) => raw.get(k) ?? null,
    setItem: (k, v) => void raw.set(k, v),
    removeItem: (k) => void raw.delete(k),
    key: (i) => [...raw.keys()][i] ?? null,
    get length() {
      return raw.size;
    },
  };
}

export const historyStore: HistoryStore = createHistoryStore(defaultStorage());

/** Chỉ dùng trong test — dọn lịch sử của singleton giữa các test case. */
export function __resetHistoryForTest(): void {
  historyStore.clear();
}

/* ── ĐỒNG BỘ LỊCH SỬ VỚI BACKEND KHI ĐÃ ĐĂNG NHẬP (`/api/history`) ───────── */

interface ServerHistoryDto {
  id: string;
  sampleId?: string | null;
  title: string;
  simulationId: string;
  domain: string;
  envelope: SimulationEnvelope;
  originalInput?: string | null;
  lastCursor?: number | null;
  stepCount?: number | null;
  visualMode?: VisualMode | null;
  cacheVersion?: string | null;
  policyVersion?: string | null;
  refreshEligible?: boolean;
  protectedReason?: string | null;
  createdAt?: string;
  updatedAt?: string;
  lastViewedAt?: string;
}

function parseServerTimestamp(iso?: string): number {
  if (!iso) return now();
  const parsed = Date.parse(iso);
  return Number.isFinite(parsed) ? parsed : now();
}

export function fromServerHistoryDto(dto: ServerHistoryDto): HistoryItem | null {
  if (!dto || typeof dto.id !== "string" || !dto.envelope || typeof dto.envelope !== "object") {
    return null;
  }
  const cleanEnv = sanitizeEnvelope(dto.envelope);
  const resolvedTitle = dto.title?.trim() || cleanEnv.title || "Mô phỏng hình học";
  const meta = historyStore.getMeta(dto.id);
  const customTitle = meta?.customTitle ?? (resolvedTitle !== cleanEnv.title ? resolvedTitle : null);
  const finalTitle = customTitle ?? resolvedTitle;
  return {
    id: dto.id,
    schemaVersion: HISTORY_SCHEMA_VERSION,
    title: finalTitle,
    customTitle,
    pinned: Boolean(meta?.pinned),
    pinnedAt: meta?.pinned ? (meta.pinnedAt ?? null) : null,
    simulationId: dto.simulationId || dto.envelope.simulation_id || "generic.semantic_program",
    domain: dto.domain || dto.envelope.domain || "geometry",
    envelope: finalTitle !== cleanEnv.title ? { ...cleanEnv, title: finalTitle } : cleanEnv,
    originalInput: dto.originalInput ?? null,
    createdAt: parseServerTimestamp(dto.createdAt),
    updatedAt: parseServerTimestamp(dto.updatedAt),
    lastViewedAt: parseServerTimestamp(dto.lastViewedAt),
    lastCursor: typeof dto.lastCursor === "number" ? dto.lastCursor : null,
    visualMode: dto.visualMode === "3d" || dto.visualMode === "2d" ? dto.visualMode : null,
    sampleId: typeof dto.sampleId === "string" && dto.sampleId.trim() ? dto.sampleId.trim() : null,
    cacheVersion: typeof dto.cacheVersion === "string" ? dto.cacheVersion : null,
    policyVersion: typeof dto.policyVersion === "string" ? dto.policyVersion : null,
    refreshEligible: Boolean(dto.refreshEligible),
    protectedReason: typeof dto.protectedReason === "string" ? dto.protectedReason : null,
  };
}

export type ServerHistoryFetchResult =
  | { readonly ok: true; readonly items: HistoryItem[] }
  | { readonly ok: false; readonly status: number | "aborted" | "network" };

export async function fetchServerHistoryWithStatus(
  signal?: AbortSignal,
): Promise<ServerHistoryFetchResult> {
  try {
    const r = await fetch("/api/history", { credentials: "include", signal: loadSignal(signal) });
    if (!r.ok) {
      return { ok: false, status: r.status };
    }
    const body = (await r.json().catch(() => null)) as { items?: ServerHistoryDto[] } | null;
    if (!body || typeof body !== "object") {
      return { ok: false, status: r.status || 502 };
    }
    if (!Array.isArray(body.items)) return { ok: true, items: [] };
    return {
      ok: true,
      items: body.items
        .map(fromServerHistoryDto)
        .filter((x): x is HistoryItem => x !== null),
    };
  } catch {
    return { ok: false, status: signal?.aborted ? "aborted" : "network" };
  }
}

const pendingServerUpserts = new Map<string, Promise<boolean>>();

export async function upsertServerHistory(
  item: HistoryItem,
  opts?: {
    sampleId?: string | null;
    stepCount?: number;
    hidden?: boolean;
    cacheVersion?: string | null;
    policyVersion?: string | null;
  },
): Promise<boolean> {
  const prev = pendingServerUpserts.get(item.id);
  const task = (async (): Promise<boolean> => {
    if (prev) {
      await prev.catch(() => false);
    }
    try {
      const res = await fetch("/api/history", {
        method: "POST",
        credentials: "include",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          id: item.id,
          sampleId: opts?.sampleId ?? null,
          title: item.title,
          simulationId: item.simulationId,
          domain: item.domain,
          envelope: item.envelope,
          originalInput: item.originalInput,
          lastCursor: item.lastCursor ?? 0,
          stepCount: opts?.stepCount ?? 0,
          visualMode: item.visualMode ?? "3d",
          ...(opts?.hidden !== undefined ? { hidden: Boolean(opts.hidden) } : {}),
          ...(opts?.cacheVersion ? { cacheVersion: opts.cacheVersion } : {}),
          ...(opts?.policyVersion ? { policyVersion: opts.policyVersion } : {}),
        }),
      });
      return res.ok;
    } catch {
      /* mạng lỗi → giữ bản cục bộ */
      return false;
    }
  })();
  pendingServerUpserts.set(item.id, task);
  try {
    return await task;
  } finally {
    if (pendingServerUpserts.get(item.id) === task) {
      pendingServerUpserts.delete(item.id);
    }
  }
}

export async function touchServerHistory(
  id: string,
  patch: { lastCursor?: number; stepCount?: number; visualMode?: VisualMode },
): Promise<void> {
  const pending = pendingServerUpserts.get(id);
  if (pending) {
    const ok = await pending;
    if (!ok) return;
  }
  try {
    await fetch(`/api/history/${encodeURIComponent(id)}`, {
      method: "PATCH",
      credentials: "include",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(patch),
    });
  } catch {
    /* mạng lỗi → giữ bản cục bộ */
  }
}

export async function deleteServerHistoryItem(id: string): Promise<boolean> {
  try {
    const r = await fetch(`/api/history/${encodeURIComponent(id)}`, {
      method: "DELETE",
      credentials: "include",
    });
    return r.ok || r.status === 404;
  } catch {
    /* mạng lỗi → báo thất bại để UI giữ nguyên mục */
    return false;
  }
}

export interface ServerHistoryRefreshResult {
  readonly ok: boolean;
  readonly status: "refreshed" | "up_to_date" | "skipped" | "preserved_legacy" | "error";
  readonly reason?: string | null;
  readonly cacheState?: string | null;
  readonly item?: HistoryItem | null;
  readonly rawAnalyzePayload?: unknown;
}

const pendingServerRefreshes = new Map<string, Promise<ServerHistoryRefreshResult>>();
const pendingLocalRefreshes = new Map<string, Promise<LocalGuestHistoryRefreshResult>>();

export interface LocalGuestHistoryRefreshResult {
  readonly ok: boolean;
  readonly status: "refreshed" | "up_to_date" | "skipped" | "preserved_legacy" | "error";
  readonly reason?: string | null;
  readonly cacheState?: string | null;
  readonly cacheVersion?: string | null;
  readonly policyVersion?: string | null;
  readonly envelope?: SimulationEnvelope | null;
  readonly rawAnalyzePayload?: unknown;
}

export async function refreshLocalGuestHistoryItem(
  item: Pick<HistoryItem, "id" | "simulationId" | "originalInput" | "cacheVersion" | "policyVersion">,
  signal?: AbortSignal,
): Promise<LocalGuestHistoryRefreshResult> {
  const prompt = (item.originalInput ?? "").trim();
  if (!prompt || prompt.length < 10) {
    return { ok: true, status: "skipped", reason: "MISSING_ORIGINAL_INPUT" };
  }
  const existing = pendingLocalRefreshes.get(item.id);
  if (existing) return existing;
  const task = (async (): Promise<LocalGuestHistoryRefreshResult> => {
    try {
      const r = await fetch("/api/history/refresh-local", {
        method: "POST",
        credentials: "include",
        headers: { "Content-Type": "application/json" },
        signal,
        body: JSON.stringify({
          historyKey: item.id,
          originalInput: prompt,
          legacySimulationId: item.simulationId || "generic.semantic_program",
          legacyCacheVersion: item.cacheVersion ?? null,
          legacyPolicyVersion: item.policyVersion ?? null,
        }),
      });
      if (!r.ok) {
        return { ok: false, status: "error", reason: `HTTP_${r.status}` };
      }
      const body = (await r.json().catch(() => null)) as {
        status?: string;
        reason?: string | null;
        cacheState?: string | null;
        cacheVersion?: string | null;
        policyVersion?: string | null;
        envelope?: SimulationEnvelope | null;
        rawAnalyzePayload?: unknown;
      } | null;
      if (!body || typeof body !== "object") {
        return { ok: false, status: "error", reason: "INVALID_RESPONSE" };
      }
      const st = body.status;
      if (st === "refreshed" || st === "up_to_date" || st === "skipped" || st === "preserved_legacy") {
        return {
          ok: true,
          status: st,
          reason: body.reason ?? null,
          cacheState: body.cacheState ?? null,
          cacheVersion: typeof body.cacheVersion === "string" ? body.cacheVersion : null,
          policyVersion: typeof body.policyVersion === "string" ? body.policyVersion : null,
          envelope: body.envelope && typeof body.envelope === "object" ? body.envelope : null,
          rawAnalyzePayload: body.rawAnalyzePayload,
        };
      }
      return { ok: false, status: "error", reason: "UNKNOWN_STATUS" };
    } catch {
      return { ok: false, status: "error", reason: signal?.aborted ? "ABORTED" : "NETWORK" };
    }
  })();
  pendingLocalRefreshes.set(item.id, task);
  try {
    return await task;
  } finally {
    if (pendingLocalRefreshes.get(item.id) === task) {
      pendingLocalRefreshes.delete(item.id);
    }
  }
}

export async function refreshServerHistoryItem(
  id: string,
  signal?: AbortSignal,
): Promise<ServerHistoryRefreshResult> {
  const existing = pendingServerRefreshes.get(id);
  if (existing) return existing;
  const task = (async (): Promise<ServerHistoryRefreshResult> => {
    try {
      const r = await fetch(`/api/history/${encodeURIComponent(id)}/refresh`, {
        method: "POST",
        credentials: "include",
        signal,
      });
      if (!r.ok) {
        return { ok: false, status: "error", reason: `HTTP_${r.status}` };
      }
      const body = (await r.json().catch(() => null)) as {
        status?: string;
        reason?: string | null;
        cacheState?: string | null;
        item?: ServerHistoryDto | null;
        rawAnalyzePayload?: unknown;
      } | null;
      if (!body || typeof body !== "object") {
        return { ok: false, status: "error", reason: "INVALID_RESPONSE" };
      }
      const parsedItem = body.item ? fromServerHistoryDto(body.item) : null;
      const st = body.status;
      if (st === "refreshed" || st === "up_to_date" || st === "skipped" || st === "preserved_legacy") {
        return {
          ok: true,
          status: st,
          reason: body.reason ?? null,
          cacheState: body.cacheState ?? null,
          item: parsedItem,
          rawAnalyzePayload: body.rawAnalyzePayload,
        };
      }
      return { ok: false, status: "error", reason: "UNKNOWN_STATUS" };
    } catch {
      return { ok: false, status: "error", reason: signal?.aborted ? "ABORTED" : "NETWORK" };
    }
  })();
  pendingServerRefreshes.set(id, task);
  try {
    return await task;
  } finally {
    if (pendingServerRefreshes.get(id) === task) {
      pendingServerRefreshes.delete(id);
    }
  }
}

