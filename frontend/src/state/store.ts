import { create } from "zustand";
import {
  canonicalPathForView,
  resolveLocationRoute,
  type AxoErrorKind,
} from "../components/AxoErrorExperience";
import {
  resolveGeometrySolidFamily,
  type GeometrySolidFamily,
} from "../components/family-icons";
import type { AnalysisUnsupported } from "../core/types";
import {
  getCachedSampleEntry,
  getCachedSampleEnvelope,
  problemTextForSample,
  recoverCachedCatalogScene3D,
  resolveGeometrySampleIdMeta as resolveGeometrySampleId,
  resolveSampleMetaByRouteToken,
  sampleMetaByHistoryId,
  sampleMetaById,
} from "../data/sample-catalog-meta";
import {
  loadSampleById,
  recoverCatalogScene3DAsync,
} from "../data/sample-loader";
import {
  docPhanHoiPhanTich,
  fetchHealth,
  getCachedServerRuntimeVersions,
  getEnvelopeServerVersions,
  type SimulationApiError,
  type ClientFailureContract,
} from "../llm/client";
import { getSimulation } from "../simulations/registry";
import { useAuthStore } from "./auth";
import {
  PENDING_AUTH_SAVE_STORAGE_KEY,
  clearIntendedDestination,
  clearRegisteredDraftAttachments,
  clearRegisteredPrivateThumbnailCaches,
  clearRegisteredStepEditStates,
  intendedDestinationFromReturnPath,
  registerActiveTabHistorySnapshotResolver,
  registerAuthRouteRedirectHandler,
  saveIntendedDestination,
  type IntendedDestination,
} from "./auth-navigation-context";
import {
  CLIENT_STATE_OWNER_KEY,
  isUserOwnerToken,
  ownerTokenForUserId,
  readClientStateOwner,
  writeClientStateOwner,
  type ClientStateOwnerToken,
} from "./client-state-owner";
import { clearLearnerRecoverySnapshot } from "./learner-recovery-snapshot";
import { usePersonalLibraryStore } from "./library";
import {
  deleteServerHistoryItem,
  fetchServerHistoryWithStatus,
  HISTORY_SCHEMA_VERSION,
  historyIdOf,
  historyStore,
  INTERRUPTED_BY_RELOAD_REASON,
  normalizeCylinderEnvelopeTitle,
  normalizeStatement,
  PROBLEM_DRAFT_STORAGE_KEY,
  PROBLEM_PROCESSING_RECORDS_KEY,
  refreshLocalGuestHistoryItem,
  refreshServerHistoryItem,
  sceneDigestOf,
  stripStatusPrefixesFromTitle,
  submissionIdOf,
  touchServerHistory,
  upsertServerHistory,
  type HistoryItem,
  type PersistedProblemProcessingRecord,
  type ProblemProcessingFailureKind,
} from "./history";
import {
  fetchPublicSharedSnapshot,
  type PublicSharedSimulationRecord,
} from "./sharing";
import {
  DRAFT_RESOURCE_KEY,
  DRAFT_TAB_ID,
  findMatchingOpenSimulationTab,
  getSimulationResourceKey,
  getWorkspaceTabResourceKey,
  LIBRARY_RESOURCE_KEY,
  LIBRARY_TAB_ID,
  resolveCanonicalPublicSampleIdForHistoryItem,
} from "./workspace-tab-identity";
import type {
  SimAction,
  ConfigResult,
  SimulationEnvelope,
  TimelineCapability,
  VisualMode,
} from "../simulations/types";

export {
  INTERRUPTED_BY_RELOAD_REASON,
  PROBLEM_DRAFT_STORAGE_KEY,
  PROBLEM_PROCESSING_RECORDS_KEY,
  resolveGeometrySolidFamily,
  stripStatusPrefixesFromTitle,
  type GeometrySolidFamily,
  type ProblemProcessingFailureKind,
};

/**
 * Store lõi — MÙ DOMAIN (ràng buộc M2 #7): chỉ giữ moduleId + envelope +
 * config + state dạng opaque. Mọi biến đổi state đi qua module.apply /
 * module.timeline lấy từ registry. Store không import Trace, không biết
 * mảng/nhánh/mã giả là gì.
 */

export interface ActiveSimulation {
  moduleId: string;
  envelope: SimulationEnvelope;
  /** Config đã qua module.validateConfig — bất biến. */
  config: unknown;
  /** Engine state — module sở hữu, store chỉ cầm hộ. */
  state: unknown;
  /**
   * Đề gốc đi kèm CHÍNH lần mở này (đề học sinh gửi khi phân tích, hoặc đề đã lưu khi mở lại từ Lịch sử).
   * Gắn vào `active` chứ không đọc từ bản ghi lịch sử: một bản ghi (khoá `simulation_id + config`) có thể
   * dùng chung với bài mẫu, nên mở bài mẫu từ Thư viện không được hiện đề của một lần gửi khác.
   */
  problemStatement?: string | null;
}


/**
 * M18 — MẶT TRÌNH BÀY. Bốn mặt cũ giữ nguyên; năm mặt mới là tầng lớp học.
 *
 * Vì sao MỞ RỘNG trường `view` chứ không thêm router: repo chưa từng có router,
 * và điều hướng đã có đúng một chủ sở hữu là trường này. Thêm `react-router`
 * để có năm màn nữa là dựng hệ điều hướng THỨ HAI cạnh hệ đang chạy — đúng
 * loại "hai nơi làm một việc" mà M9-UX7 đã gỡ một lần.
 */
export type AppView =
  | "home" | "landing" | "workspace" | "shared" | "library" | "history" | "not_found"
  | "account"
  | "login" | "register" | "forgot" | "reset" | "verify" | "activate" | "admin";

export type SharedViewerStatus =
  | "idle"
  | "loading"
  | "ready"
  | "not_found"
  | "revoked"
  | "unsupported_schema"
  | "invalid_snapshot"
  | "unavailable";

export interface RouteFailureState {
  readonly kind: AxoErrorKind;
  readonly requestedPath?: string | null;
}

export interface WorkspaceTabItem {
  readonly id: string;
  readonly problemId: string | null;
  readonly sessionId: string | null;
  readonly kind: "simulation" | "draft";
  readonly title: string;
  readonly active: ActiveSimulation | null;
  readonly sampleId: string | null;
  readonly historyId: string | null;
  readonly savedItemId?: number | null;
  readonly initialStepIndex?: number | null;
  readonly draftText?: string;
}

export interface WorkspaceNavEntry {
  readonly view: AppView;
  readonly tabId: string | null;
}

const SAFE_ESCAPE_VIEWS = new Set<AppView>([
  "home",
  "landing",
  "library",
  "history",
  "account",
]);

function pushSafeRoute(stack: readonly AppView[], next: AppView): AppView[] {
  if (!SAFE_ESCAPE_VIEWS.has(next)) return [...stack];
  if (stack[stack.length - 1] === next) return [...stack];
  const updated = [...stack, next];
  return updated.length > 24 ? updated.slice(updated.length - 24) : updated;
}

function ensureSafeNavRoot(
  stack: readonly WorkspaceNavEntry[],
  fallbackView: AppView = "home",
): WorkspaceNavEntry[] {
  const safeRoot: AppView = SAFE_ESCAPE_VIEWS.has(fallbackView) ? fallbackView : "home";
  if (stack.length === 0) {
    return [{ view: safeRoot, tabId: null }];
  }
  if (!SAFE_ESCAPE_VIEWS.has(stack[0].view)) {
    return [{ view: safeRoot, tabId: null }, ...stack];
  }
  return [...stack];
}

function pushWorkspaceNav(
  stack: readonly WorkspaceNavEntry[],
  index: number,
  entry: WorkspaceNavEntry,
  fallbackRoot: AppView = "home",
): { stack: WorkspaceNavEntry[]; index: number } {
  const safeIdx = stack.length > 0 ? Math.max(0, Math.min(index, stack.length - 1)) : 0;
  const baseRaw = stack.length > 0 ? stack.slice(0, safeIdx + 1) : [];
  const base = ensureSafeNavRoot(baseRaw, fallbackRoot);
  const top = base[base.length - 1];
  if (top && top.view === entry.view && top.tabId === entry.tabId) {
    return { stack: base, index: base.length - 1 };
  }
  const updated = [...base, entry];
  const capped =
    updated.length > 32
      ? ensureSafeNavRoot(updated.slice(updated.length - 31), fallbackRoot)
      : updated;
  return { stack: capped, index: capped.length - 1 };
}

function pruneTabFromNavStack(
  stack: readonly WorkspaceNavEntry[],
  index: number,
  closedTabId: string,
  fallbackRoot: AppView = "home",
): { stack: WorkspaceNavEntry[]; index: number } {
  const safeIdx = stack.length > 0 ? Math.max(0, Math.min(index, stack.length - 1)) : 0;
  const filtered: WorkspaceNavEntry[] = [];
  let newIndex = 0;
  for (let i = 0; i < stack.length; i += 1) {
    const item = stack[i];
    if (item.tabId === closedTabId) {
      if (i <= safeIdx && filtered.length > 0) {
        newIndex = filtered.length - 1;
      }
      continue;
    }
    const prev = filtered[filtered.length - 1];
    if (prev && prev.view === item.view && prev.tabId === item.tabId) {
      if (i <= safeIdx) {
        newIndex = filtered.length - 1;
      }
      continue;
    }
    filtered.push(item);
    if (i <= safeIdx) {
      newIndex = filtered.length - 1;
    }
  }
  if (filtered.length === 0 || !SAFE_ESCAPE_VIEWS.has(filtered[0].view)) {
    const safeRoot: AppView = SAFE_ESCAPE_VIEWS.has(fallbackRoot) ? fallbackRoot : "home";
    filtered.unshift({ view: safeRoot, tabId: null });
    newIndex = Math.min(filtered.length - 1, newIndex + 1);
  }
  return {
    stack: filtered,
    index: Math.max(0, Math.min(newIndex, filtered.length - 1)),
  };
}

function pruneViewFromNavStack(
  stack: readonly WorkspaceNavEntry[],
  index: number,
  viewToRemove: AppView,
  fallbackRoot: AppView = "home",
): { stack: WorkspaceNavEntry[]; index: number } {
  const safeIdx = stack.length > 0 ? Math.max(0, Math.min(index, stack.length - 1)) : 0;
  const filtered: WorkspaceNavEntry[] = [];
  let newIndex = 0;
  for (let i = 0; i < stack.length; i += 1) {
    const item = stack[i];
    if (item.view === viewToRemove) {
      if (i <= safeIdx && filtered.length > 0) {
        newIndex = filtered.length - 1;
      }
      continue;
    }
    const prev = filtered[filtered.length - 1];
    if (prev && prev.view === item.view && (prev.tabId ?? null) === (item.tabId ?? null)) {
      if (i <= safeIdx) {
        newIndex = filtered.length - 1;
      }
      continue;
    }
    filtered.push(item);
    if (i <= safeIdx) {
      newIndex = filtered.length - 1;
    }
  }
  if (filtered.length === 0 || !SAFE_ESCAPE_VIEWS.has(filtered[0].view)) {
    const safeRoot: AppView = SAFE_ESCAPE_VIEWS.has(fallbackRoot) ? fallbackRoot : "home";
    filtered.unshift({ view: safeRoot, tabId: null });
    newIndex = Math.min(filtered.length - 1, newIndex + 1);
  }
  return {
    stack: filtered,
    index: Math.max(0, Math.min(newIndex, filtered.length - 1)),
  };
}

function isNavEntryValid(
  entry: WorkspaceNavEntry,
  tabs: readonly WorkspaceTabItem[],
  libraryTabOpen: boolean,
  currentView: AppView,
): boolean {
  if (entry.view === "workspace") {
    return Boolean(entry.tabId && tabs.some((t) => t.id === entry.tabId));
  }
  if (entry.view === "library") {
    return libraryTabOpen || currentView === "library";
  }
  return SAFE_ESCAPE_VIEWS.has(entry.view);
}

function currentNavSignature(state: {
  readonly view: AppView;
  readonly activeTabId: string | null;
  readonly workspaceTabs: readonly WorkspaceTabItem[];
}): { readonly view: AppView; readonly tabId: string | null } {
  if (state.view === "library") {
    return { view: "library", tabId: LIBRARY_TAB_ID };
  }
  if (state.view === "workspace") {
    const resolvedTabId = state.activeTabId ?? state.workspaceTabs[0]?.id ?? null;
    return { view: "workspace", tabId: resolvedTabId };
  }
  return { view: state.view, tabId: null };
}

function sanitizeNavStack(
  stack: readonly WorkspaceNavEntry[],
  index: number,
  tabs: readonly WorkspaceTabItem[],
  libraryTabOpen: boolean,
  currentView: AppView,
  currentTabId: string | null,
  fallbackRoot: AppView = "home",
): { stack: WorkspaceNavEntry[]; index: number } {
  const safeIdx = stack.length > 0 ? Math.max(0, Math.min(index, stack.length - 1)) : 0;
  const filtered: WorkspaceNavEntry[] = [];
  let newIndex = 0;
  for (let i = 0; i < stack.length; i += 1) {
    const item = stack[i]!;
    if (!isNavEntryValid(item, tabs, libraryTabOpen, currentView)) {
      if (i <= safeIdx && filtered.length > 0) {
        newIndex = filtered.length - 1;
      }
      continue;
    }
    const prev = filtered[filtered.length - 1];
    if (prev && prev.view === item.view && (prev.tabId ?? null) === (item.tabId ?? null)) {
      if (i <= safeIdx) {
        newIndex = filtered.length - 1;
      }
      continue;
    }
    filtered.push({
      view: item.view,
      tabId: item.view === "library" ? (item.tabId ?? LIBRARY_TAB_ID) : item.tabId ?? null,
    });
    if (i <= safeIdx) {
      newIndex = filtered.length - 1;
    }
  }
  const safeRoot: AppView = SAFE_ESCAPE_VIEWS.has(fallbackRoot) ? fallbackRoot : "home";
  if (filtered.length === 0 || !SAFE_ESCAPE_VIEWS.has(filtered[0].view)) {
    filtered.unshift({ view: safeRoot, tabId: safeRoot === "library" ? LIBRARY_TAB_ID : null });
    if (filtered.length > 1) {
      newIndex = Math.min(filtered.length - 1, newIndex + 1);
    }
  }
  newIndex = Math.max(0, Math.min(newIndex, filtered.length - 1));
  const curSig = currentNavSignature({
    view: currentView,
    activeTabId: currentTabId,
    workspaceTabs: tabs,
  });
  const atCur = filtered[newIndex];
  if (
    curSig.view !== "not_found" &&
    (!atCur || atCur.view !== curSig.view || (atCur.tabId ?? null) !== curSig.tabId)
  ) {
    return pushWorkspaceNav(filtered, newIndex, curSig, safeRoot);
  }
  return { stack: filtered, index: newIndex };
}

function findPrevValidNavIndex(state: {
  readonly view: AppView;
  readonly activeTabId: string | null;
  readonly workspaceTabs: readonly WorkspaceTabItem[];
  readonly libraryTabOpen: boolean;
  readonly workspaceNavStack: readonly WorkspaceNavEntry[];
  readonly workspaceNavIndex: number;
}): number {
  const stack = state.workspaceNavStack;
  if (stack.length === 0 || state.workspaceNavIndex <= 0) return -1;
  const cur = currentNavSignature(state);
  const start = Math.min(state.workspaceNavIndex, stack.length) - 1;
  for (let i = start; i >= 0; i -= 1) {
    const entry = stack[i]!;
    if (!isNavEntryValid(entry, state.workspaceTabs, state.libraryTabOpen, state.view)) continue;
    const entryTabId = entry.view === "library" ? (entry.tabId ?? LIBRARY_TAB_ID) : (entry.tabId ?? null);
    if (entry.view === cur.view && entryTabId === cur.tabId) continue;
    return i;
  }
  return -1;
}

function findNextValidNavIndex(state: {
  readonly view: AppView;
  readonly activeTabId: string | null;
  readonly workspaceTabs: readonly WorkspaceTabItem[];
  readonly libraryTabOpen: boolean;
  readonly workspaceNavStack: readonly WorkspaceNavEntry[];
  readonly workspaceNavIndex: number;
}): number {
  const stack = state.workspaceNavStack;
  if (stack.length === 0 || state.workspaceNavIndex >= stack.length - 1) return -1;
  const cur = currentNavSignature(state);
  const start = Math.max(-1, state.workspaceNavIndex) + 1;
  for (let i = start; i < stack.length; i += 1) {
    const entry = stack[i]!;
    if (!isNavEntryValid(entry, state.workspaceTabs, state.libraryTabOpen, state.view)) continue;
    const entryTabId = entry.view === "library" ? (entry.tabId ?? LIBRARY_TAB_ID) : (entry.tabId ?? null);
    if (entry.view === cur.view && entryTabId === cur.tabId) continue;
    return i;
  }
  return -1;
}

export function canWorkspaceGoBack(state: {
  readonly view: AppView;
  readonly activeTabId: string | null;
  readonly workspaceTabs: readonly WorkspaceTabItem[];
  readonly libraryTabOpen: boolean;
  readonly workspaceNavStack: readonly WorkspaceNavEntry[];
  readonly workspaceNavIndex: number;
}): boolean {
  return findPrevValidNavIndex(state) >= 0 || state.view === "workspace";
}

export function canWorkspaceGoForward(state: {
  readonly view: AppView;
  readonly activeTabId: string | null;
  readonly workspaceTabs: readonly WorkspaceTabItem[];
  readonly libraryTabOpen: boolean;
  readonly workspaceNavStack: readonly WorkspaceNavEntry[];
  readonly workspaceNavIndex: number;
}): boolean {
  return findNextValidNavIndex(state) >= 0;
}

function syncCurrentTabInList(
  tabs: readonly WorkspaceTabItem[],
  activeTabId: string | null,
  active: ActiveSimulation | null,
  activeSampleId: string | null,
  activeHistoryId: string | null,
  problemText = "",
): WorkspaceTabItem[] {
  if (tabs.length === 0) {
    if (!active) return [];
    const fallbackId = activeSampleId
      ? `tab-sample-${activeSampleId}`
      : activeHistoryId
        ? `tab-hist-${activeHistoryId}`
        : "tab-sim-0";
    return [
      {
        id: fallbackId,
        problemId: activeSampleId ?? activeHistoryId ?? active.envelope.simulation_id,
        sessionId: activeHistoryId ?? activeSampleId ?? "session-0",
        kind: "simulation",
        title: normalizeCylinderEnvelopeTitle(
          active.envelope.title,
          ((active.envelope as { scene3d?: unknown }).scene3d as Parameters<typeof normalizeCylinderEnvelopeTitle>[1]) ?? null,
          active.problemStatement ?? active.envelope.problem_statement,
        ).trim() || "Mô phỏng 3D",
        active,
        sampleId: activeSampleId,
        historyId: activeHistoryId,
      },
    ];
  }
  return tabs.map((t) => {
    if (t.id === activeTabId && t.kind === "simulation" && active) {
      return {
        ...t,
        active,
        sampleId: activeSampleId ?? t.sampleId,
        historyId: activeHistoryId ?? t.historyId,
      };
    }
    if (t.id === activeTabId && t.kind === "draft") {
      return {
        ...t,
        draftText: problemText,
      };
    }
    return t;
  });
}

export type LeftRailProblemFilter = "all" | "ready" | "needs_attention" | "in_progress";

export type ProblemProcessingStatus =
  | "ready"
  | "needs_attention"
  | "in_progress"
  | "draft"
  | "unknown";

export interface ProblemProcessingRecord {
  readonly canonicalId: string;
  readonly title: string;
  readonly problemStatement: string;
  readonly status: "in_progress" | "needs_attention";
  readonly reasonCode?: string | null;
  readonly reasonMessage?: string | null;
  readonly interruptedByReload?: boolean;
  readonly failureKind?: ProblemProcessingFailureKind | null;
  readonly unsupported?: AnalysisUnsupported | null;
  readonly clientFailure?: ClientFailureContract | null;
  readonly analysisError?: string | null;
  readonly createdAt: number;
  readonly updatedAt: number;
}

export interface UnifiedSidebarProblemItem {
  /** Định danh duy nhất ổn định (canonicalId: historyId / "tab-draft-new" / attemptId / tab.id). */
  readonly canonicalId: string;
  readonly kind: "simulation" | "draft";
  readonly title: string;
  readonly problemStatement: string;
  readonly geometryFamily: GeometrySolidFamily;
  readonly isOpenInTab: boolean;
  readonly isCurrentActiveTab: boolean;
  readonly isInHistory: boolean;
  readonly openTab: WorkspaceTabItem | null;
  readonly historyItem: HistoryItem | null;
  readonly processingRecord?: ProblemProcessingRecord | null;
  readonly processingStatus: ProblemProcessingStatus;
  readonly processingReason?: string | null;
  readonly pinned: boolean;
  readonly pinnedAt: number | null;
  readonly lastAccessMs: number;
}

export function resolveWorkspaceTabGeometryFamily(
  tab: WorkspaceTabItem | null | undefined,
): GeometrySolidFamily {
  if (!tab || tab.kind === "draft") {
    return resolveGeometrySolidFamily({
      problemStatement: tab?.draftText ?? null,
      title: tab?.title ?? null,
    });
  }
  const env = tab.active?.envelope ?? null;
  const sampleId =
    tab.sampleId ??
    resolveGeometrySampleId({
      id: tab.historyId ?? tab.problemId ?? tab.id,
      envelope: env,
    });
  return resolveGeometrySolidFamily({
    envelope: env,
    sampleId,
    problemStatement: tab.active?.problemStatement ?? env?.problem_statement ?? null,
    title: env?.title ?? tab.title ?? null,
  });
}

export function recoverPersistedProblemProcessingRecords(): Record<
  string,
  ProblemProcessingRecord
> {
  const raw = historyStore.readProcessingRecords({ recoverReloadInterrupted: true });
  const out: Record<string, ProblemProcessingRecord> = {};
  for (const [k, rec] of Object.entries(raw)) {
    const isReloadInterrupted =
      rec.status === "needs_attention" &&
      (rec.interruptedByReload === true ||
        rec.reasonCode === "INTERRUPTED_BY_RELOAD" ||
        rec.failureKind === "CONNECTION_INTERRUPTED");
    const failureKind: ProblemProcessingFailureKind | null =
      rec.status === "in_progress"
        ? null
        : rec.failureKind === "CONNECTION_INTERRUPTED" || isReloadInterrupted
          ? "CONNECTION_INTERRUPTED"
          : "PROBLEM_ERROR";
    out[k] = {
      canonicalId: rec.canonicalId,
      title: stripStatusPrefixesFromTitle(rec.title) || "Bài toán cần chú ý",
      problemStatement: rec.problemStatement,
      status: rec.status,
      reasonCode: rec.reasonCode ?? null,
      reasonMessage: rec.reasonMessage ?? null,
      interruptedByReload: isReloadInterrupted,
      failureKind,
      unsupported: (rec.unsupported as AnalysisUnsupported | null | undefined) ?? null,
      clientFailure: (rec.clientFailure as ClientFailureContract | null | undefined) ?? null,
      analysisError: rec.analysisError ?? null,
      createdAt: rec.createdAt,
      updatedAt: rec.updatedAt,
    };
  }
  return out;
}

function persistProblemProcessingRecords(
  records: Readonly<Record<string, ProblemProcessingRecord>>,
): void {
  historyStore.writeProcessingRecords(
    records as Readonly<Record<string, PersistedProblemProcessingRecord>>,
  );
}

export interface LibraryUiState {
  readonly search: string;
  readonly category: string;
  readonly scrollTop: number;
  readonly activeTab: "samples" | "saved";
}

const DEFAULT_LIBRARY_UI_STATE: LibraryUiState = {
  search: "",
  category: "all",
  scrollTop: 0,
  activeTab: "samples",
};

export const WORKSPACE_SESSION_STORAGE_KEY = "algosim.workspace_tabs_session.v1";

interface PersistedWorkspaceTabEntry {
  readonly id: string;
  readonly kind: "simulation" | "draft";
  readonly sampleId: string | null;
  readonly historyId: string | null;
  readonly savedItemId?: number | null;
  readonly initialStepIndex?: number | null;
  readonly title: string;
  readonly draftText?: string;
}

interface PersistedWorkspaceSessionSnapshot {
  readonly version: 1;
  readonly libraryTabOpen: boolean;
  readonly libraryUiState: LibraryUiState;
  readonly activeTabId: string | null;
  readonly activeWorkspaceTabId?: string | null;
  readonly view: AppView;
  readonly tabs: readonly PersistedWorkspaceTabEntry[];
  readonly navStack?: readonly WorkspaceNavEntry[];
  readonly navIndex?: number;
  readonly returnView?: AppView;
}

const VALID_PERSISTED_NAV_VIEWS = new Set<AppView>([
  "home",
  "landing",
  "workspace",
  "library",
  "history",
  "account",
]);

function getWorkspaceSessionStorageSafe(): Storage | null {
  if (typeof window === "undefined") return null;
  try {
    return window.sessionStorage ?? null;
  } catch {
    return null;
  }
}

function sanitizeLibraryUiState(raw: unknown): LibraryUiState {
  if (!raw || typeof raw !== "object") {
    return { ...DEFAULT_LIBRARY_UI_STATE };
  }
  const rec = raw as Record<string, unknown>;
  const scrollRaw = typeof rec.scrollTop === "number" ? rec.scrollTop : Number(rec.scrollTop);
  return {
    search: typeof rec.search === "string" ? rec.search.slice(0, 240) : "",
    category: typeof rec.category === "string" && rec.category.trim() ? rec.category.trim() : "all",
    scrollTop: Number.isFinite(scrollRaw) && scrollRaw > 0 ? scrollRaw : 0,
    activeTab: rec.activeTab === "saved" ? "saved" : "samples",
  };
}

function clearWorkspaceSessionSnapshot(): void {
  const ss = getWorkspaceSessionStorageSafe();
  if (!ss) return;
  try {
    ss.removeItem(WORKSPACE_SESSION_STORAGE_KEY);
  } catch {
    /* bỏ qua trong môi trường bị chặn storage */
  }
}

function persistWorkspaceSessionSnapshot(state: {
  readonly libraryTabOpen: boolean;
  readonly libraryUiState: LibraryUiState;
  readonly view: AppView;
  readonly workspaceTabs: readonly WorkspaceTabItem[];
  readonly activeTabId: string | null;
  readonly active: ActiveSimulation | null;
  readonly activeSampleId: string | null;
  readonly activeHistoryId: string | null;
  readonly workspaceNavStack?: readonly WorkspaceNavEntry[];
  readonly workspaceNavIndex?: number;
  readonly returnView?: AppView;
}): void {
  const ss = getWorkspaceSessionStorageSafe();
  if (!ss) return;
  const { tabs: effectiveTabs, activeTabId } = resolveEffectiveWorkspaceTabs({
    workspaceTabs: state.workspaceTabs,
    activeTabId: state.activeTabId,
    active: state.active,
    activeSampleId: state.activeSampleId,
    activeHistoryId: state.activeHistoryId,
  });
  if (
    !state.libraryTabOpen &&
    effectiveTabs.length === 0 &&
    (state.view === "home" || state.view === "landing")
  ) {
    clearWorkspaceSessionSnapshot();
    return;
  }
  const seenKeys = new Set<string>();
  const tabs: PersistedWorkspaceTabEntry[] = [];
  for (const tab of effectiveTabs) {
    const resourceKey = getWorkspaceTabResourceKey(tab);
    if (seenKeys.has(resourceKey)) continue;
    seenKeys.add(resourceKey);
    tabs.push({
      id: tab.id,
      kind: tab.kind,
      sampleId: tab.sampleId,
      historyId: tab.historyId,
      ...(typeof tab.savedItemId === "number" && Number.isInteger(tab.savedItemId) && tab.savedItemId > 0
        ? { savedItemId: tab.savedItemId }
        : {}),
      ...(typeof tab.initialStepIndex === "number" &&
      Number.isInteger(tab.initialStepIndex) &&
      tab.initialStepIndex >= 0
        ? { initialStepIndex: tab.initialStepIndex }
        : {}),
      title: tab.title,
      ...(tab.kind === "draft" ? { draftText: tab.draftText ?? "" } : {}),
    });
  }
  const navStack = Array.isArray(state.workspaceNavStack)
    ? state.workspaceNavStack.slice(-32).map((entry) => ({
        view: entry.view,
        tabId: entry.tabId ?? null,
      }))
    : undefined;
  const payload: PersistedWorkspaceSessionSnapshot = {
    version: 1,
    libraryTabOpen: state.libraryTabOpen,
    libraryUiState: sanitizeLibraryUiState(state.libraryUiState),
    activeTabId,
    activeWorkspaceTabId: activeTabId,
    view: state.view,
    tabs,
    ...(navStack ? { navStack, navIndex: state.workspaceNavIndex ?? 0 } : {}),
    ...(state.returnView ? { returnView: state.returnView } : {}),
  };
  try {
    ss.setItem(WORKSPACE_SESSION_STORAGE_KEY, JSON.stringify(payload));
  } catch {
    /* bỏ qua trong môi trường đầy hoặc bị chặn storage */
  }
}

function readWorkspaceSessionSnapshot(): PersistedWorkspaceSessionSnapshot | null {
  const ss = getWorkspaceSessionStorageSafe();
  if (!ss) return null;
  try {
    const raw = ss.getItem(WORKSPACE_SESSION_STORAGE_KEY);
    if (!raw) return null;
    const parsed = JSON.parse(raw) as Record<string, unknown>;
    if (!parsed || typeof parsed !== "object" || parsed.version !== 1) return null;
    const rawTabs = Array.isArray(parsed.tabs) ? parsed.tabs : [];
    const tabs: PersistedWorkspaceTabEntry[] = [];
    for (const entry of rawTabs) {
      if (!entry || typeof entry !== "object") continue;
      const rec = entry as Record<string, unknown>;
      if (rec.kind !== "simulation" && rec.kind !== "draft") continue;
      if (typeof rec.id !== "string" || !rec.id.trim()) continue;
      tabs.push({
        id: rec.id.trim(),
        kind: rec.kind,
        sampleId: typeof rec.sampleId === "string" && rec.sampleId.trim() ? rec.sampleId.trim() : null,
        historyId: typeof rec.historyId === "string" && rec.historyId.trim() ? rec.historyId.trim() : null,
        ...(typeof rec.savedItemId === "number" &&
        Number.isInteger(rec.savedItemId) &&
        rec.savedItemId > 0
          ? { savedItemId: rec.savedItemId }
          : {}),
        ...(typeof rec.initialStepIndex === "number" &&
        Number.isInteger(rec.initialStepIndex) &&
        rec.initialStepIndex >= 0
          ? { initialStepIndex: rec.initialStepIndex }
          : {}),
        title: typeof rec.title === "string" && rec.title.trim() ? rec.title.trim() : "Mô phỏng 3D",
        ...(rec.kind === "draft" && typeof rec.draftText === "string" ? { draftText: rec.draftText } : {}),
      });
    }
    const activeTabId =
      typeof parsed.activeWorkspaceTabId === "string" && parsed.activeWorkspaceTabId.trim()
        ? parsed.activeWorkspaceTabId.trim()
        : typeof parsed.activeTabId === "string" && parsed.activeTabId.trim()
          ? parsed.activeTabId.trim()
          : null;
    const view: AppView =
      parsed.view === "library" || parsed.view === "workspace" || parsed.view === "home"
        ? parsed.view
        : "home";
    const navStack: WorkspaceNavEntry[] | undefined = Array.isArray(parsed.navStack)
      ? parsed.navStack
          .filter((item): item is Record<string, unknown> => Boolean(item && typeof item === "object"))
          .filter((item) => VALID_PERSISTED_NAV_VIEWS.has(item.view as AppView))
          .slice(-32)
          .map((item) => ({
            view: item.view as AppView,
            tabId: typeof item.tabId === "string" && item.tabId.trim() ? item.tabId.trim() : null,
          }))
      : undefined;
    const rawNavIdx = typeof parsed.navIndex === "number" && Number.isInteger(parsed.navIndex)
      ? parsed.navIndex
      : undefined;
    const returnView = VALID_PERSISTED_NAV_VIEWS.has(parsed.returnView as AppView)
      ? (parsed.returnView as AppView)
      : undefined;
    return {
      version: 1,
      libraryTabOpen: Boolean(parsed.libraryTabOpen),
      libraryUiState: sanitizeLibraryUiState(parsed.libraryUiState),
      activeTabId,
      activeWorkspaceTabId: activeTabId,
      view,
      tabs,
      ...(navStack ? { navStack } : {}),
      ...(rawNavIdx !== undefined ? { navIndex: rawNavIdx } : {}),
      ...(returnView ? { returnView } : {}),
    };
  } catch {
    return null;
  }
}

const envelopeValidationCache = new WeakMap<
  object,
  { readonly ok: boolean; readonly error?: string }
>();

function checkEnvelopeReadyStatus(envelope: SimulationEnvelope | null | undefined): {
  readonly ok: boolean;
  readonly error?: string;
} {
  if (!envelope || typeof envelope !== "object") {
    return { ok: false, error: "MISSING_ENVELOPE" };
  }
  const cached = envelopeValidationCache.get(envelope);
  if (cached) return cached;

  const mod = getSimulation(envelope.simulation_id);
  if (!mod) {
    const res = { ok: false, error: `UNSUPPORTED_MODULE:${envelope.simulation_id}` };
    envelopeValidationCache.set(envelope, res);
    return res;
  }
  let validated: ConfigResult<unknown>;
  try {
    validated = mod.validateEnvelope
      ? mod.validateEnvelope(envelope)
      : mod.validateConfig(envelope.config);
  } catch {
    validated = { ok: false, error: "ENVELOPE_VALIDATION_EXCEPTION" };
  }
  const res = validated.ok
    ? { ok: true }
    : { ok: false, error: validated.error || "INVALID_SIMULATION_CONFIG" };
  envelopeValidationCache.set(envelope, res);
  return res;
}

function deriveProblemAttemptTitle(statement: string, fallback = "Đề toán đang xử lý"): string {
  const clean = stripStatusPrefixesFromTitle(statement).replace(/\s+/g, " ").trim();
  if (!clean) return fallback;
  if (clean.length <= 56) return clean;
  return `${clean.slice(0, 54).trimEnd()}…`;
}

export function resolveEffectiveWorkspaceTabs(state: {
  readonly workspaceTabs: readonly WorkspaceTabItem[];
  readonly activeTabId: string | null;
  readonly active: ActiveSimulation | null;
  readonly activeSampleId: string | null;
  readonly activeHistoryId: string | null;
}): {
  readonly tabs: WorkspaceTabItem[];
  readonly activeTabId: string | null;
} {
  if (state.workspaceTabs.length > 0) {
    const resolvedActiveId =
      state.activeTabId ?? state.workspaceTabs[state.workspaceTabs.length - 1]?.id ?? null;
    return {
      tabs: [...state.workspaceTabs],
      activeTabId: resolvedActiveId,
    };
  }
  if (!state.active) {
    return { tabs: [], activeTabId: null };
  }
  const fallbackId = state.activeSampleId
    ? `tab-sample-${state.activeSampleId}`
    : state.activeHistoryId
      ? `tab-hist-${state.activeHistoryId}`
      : "tab-sim-0";
  return {
    tabs: [
      {
        id: fallbackId,
        problemId:
          state.activeSampleId ?? state.activeHistoryId ?? state.active.envelope.simulation_id,
        sessionId: state.activeHistoryId ?? state.activeSampleId ?? "session-0",
        kind: "simulation",
        title: normalizeCylinderEnvelopeTitle(
          state.active.envelope.title,
          ((state.active.envelope as { scene3d?: unknown }).scene3d as Parameters<typeof normalizeCylinderEnvelopeTitle>[1]) ?? null,
          state.active.problemStatement ?? state.active.envelope.problem_statement,
        ).trim() || "Mô phỏng 3D",
        active: state.active,
        sampleId: state.activeSampleId,
        historyId: state.activeHistoryId,
      },
    ],
    activeTabId: fallbackId,
  };
}

/**
 * V5/V6 — Hợp nhất danh sách `Đang mở` (workspaceTabs), `Gần đây` (history) và các lượt phân tích đang chạy / cần chú ý (`processingRecords`)
 * thành MỘT danh sách `BÀI TOÁN` duy nhất:
 * - Khử trùng lặp theo `canonicalId` ổn định (`historyId`, `"tab-draft-new"`, hoặc `attemptId`), KHÔNG BAO GIỜ khử trùng lặp theo tiêu đề.
 * - Phân loại `processingStatus` hoàn toàn theo bằng chứng dữ liệu thực tế:
 *   - `"ready"` (`Sẵn sàng`): bài toán đã xử lý hoàn tất với `SimulationEnvelope` hợp lệ (không phụ thuộc tab đóng/mở hay `Bước X/Y`).
 *   - `"needs_attention"` (`Cần chú ý`): bài toán có lỗi xác thực/phân tích/từ chối (`AnalysisUnsupported`, `analysisError`, `clientFailure`, hoặc scene 3D không hợp lệ).
 *   - `"in_progress"` (`Đang tiến hành`): chỉ khi bài toán có tác vụ phân tích/dựng hình đang thực sự chạy (`status === "in_progress"` hoặc `analyzing === true` trên bản nháp đang gửi).
 *   - `"draft"` (`Bản nháp chưa gửi`): chỉ hiển thị ở `"all"`, tuyệt đối không vào `"ready"`, `"needs_attention"`, hay `"in_progress"`.
 */
export function buildUnifiedProblemList(params: {
  readonly effectiveTabs: readonly WorkspaceTabItem[];
  readonly effectiveActiveTabId: string | null;
  readonly view: AppView;
  readonly history: readonly HistoryItem[];
  readonly filter?: LeftRailProblemFilter;
  readonly processingRecords?: Readonly<Record<string, ProblemProcessingRecord>>;
  readonly analyzing?: boolean;
  readonly activeProblemText?: string;
  readonly hasActiveSimulation?: boolean;
  readonly loadingSampleId?: string | null;
}): UnifiedSidebarProblemItem[] {
  const {
    effectiveTabs,
    effectiveActiveTabId,
    view,
    history,
    filter = "all",
    processingRecords = {},
    analyzing = false,
    activeProblemText = "",
    hasActiveSimulation = true,
    loadingSampleId = null,
  } = params;

  const historyById = new Map<string, HistoryItem>();
  for (const h of history) {
    if (!historyById.has(h.id)) {
      historyById.set(h.id, h);
    }
  }

  const seenCanonicalIds = new Set<string>();
  const combined: UnifiedSidebarProblemItem[] = [];

  // 1. Các bài toán đã có dữ liệu mô phỏng đang mở trên thanh tab Workspace (không bao giờ đưa tab nháp `draft` vào BÀI TOÁN)
  for (let i = 0; i < effectiveTabs.length; i += 1) {
    const tab = effectiveTabs[i]!;
    if (tab.kind === "draft") continue;

    const canonicalId =
      tab.historyId ?? (tab.active ? historyIdOf(tab.active.envelope) : tab.id);
    const matchedProcessingRecord: ProblemProcessingRecord | null =
      processingRecords[canonicalId] ?? null;

    if (seenCanonicalIds.has(canonicalId)) continue;
    seenCanonicalIds.add(canonicalId);

    const historyItem = historyById.get(canonicalId) ?? null;
    const meta = historyStore.getMeta(canonicalId);
    const customTitle = (meta?.customTitle ?? historyItem?.customTitle ?? "").trim() || null;

    const problemStatement =
      tab.active?.problemStatement ??
      tab.active?.envelope.problem_statement ??
      historyItem?.originalInput ??
      historyItem?.envelope.problem_statement ??
      "";

    const rawResolvedTitle =
      customTitle ||
      historyItem?.title?.trim() ||
      tab.title?.trim() ||
      tab.active?.envelope.title?.trim() ||
      "Mô phỏng 3D";
    const tabScene = ((tab.active?.envelope ?? historyItem?.envelope) as { scene3d?: unknown } | undefined)?.scene3d as Parameters<typeof normalizeCylinderEnvelopeTitle>[1] | undefined;
    const resolvedTitle = customTitle
      ? rawResolvedTitle
      : normalizeCylinderEnvelopeTitle(rawResolvedTitle, tabScene ?? null, problemStatement).trim() || "Mô phỏng 3D";

    const pinned = Boolean(meta?.pinned ?? historyItem?.pinned);
    const pinnedAt = pinned
      ? (meta?.pinnedAt ?? historyItem?.pinnedAt ?? historyItem?.updatedAt ?? 1)
      : null;

    const fallbackAccessMs = 9_000_000_000_000 - i;
    const lastAccessMs =
      matchedProcessingRecord?.updatedAt ||
      historyItem?.lastViewedAt ||
      historyItem?.updatedAt ||
      historyItem?.createdAt ||
      fallbackAccessMs;

    let processingStatus: ProblemProcessingStatus = "unknown";
    let processingReason: string | null = null;

    if (matchedProcessingRecord?.status === "in_progress") {
      processingStatus = "in_progress";
      processingReason = matchedProcessingRecord.reasonMessage ?? null;
    } else if (matchedProcessingRecord?.status === "needs_attention") {
      processingStatus = "needs_attention";
      processingReason =
        matchedProcessingRecord.reasonMessage ??
        matchedProcessingRecord.reasonCode ??
        null;
    } else {
      const envelope = tab.active?.envelope ?? historyItem?.envelope ?? null;
      const check = checkEnvelopeReadyStatus(envelope);
      if (check.ok) {
        processingStatus = "ready";
      } else {
        processingStatus = "needs_attention";
        processingReason = check.error ?? "INVALID_SIMULATION";
      }
    }

    const envelopeForTab = tab.active?.envelope ?? historyItem?.envelope ?? null;
    const sampleIdForTab =
      tab.sampleId ??
      resolveGeometrySampleId({
        id: canonicalId,
        envelope: envelopeForTab,
      });
    const geometryFamily = resolveGeometrySolidFamily({
      envelope: envelopeForTab,
      sampleId: sampleIdForTab,
      problemStatement,
      title:
        tab.active?.envelope.title ??
        historyItem?.envelope.title ??
        matchedProcessingRecord?.title ??
        resolvedTitle,
    });

    combined.push({
      canonicalId,
      kind: tab.kind,
      title: resolvedTitle,
      problemStatement,
      geometryFamily,
      isOpenInTab: true,
      isCurrentActiveTab:
        view === "workspace" &&
        tab.id === effectiveActiveTabId &&
        (hasActiveSimulation || (loadingSampleId !== null && tab.sampleId === loadingSampleId)),
      isInHistory: historyItem !== null,
      openTab: tab,
      historyItem,
      processingRecord: matchedProcessingRecord,
      processingStatus,
      processingReason,
      pinned,
      pinnedAt,
      lastAccessMs,
    });
  }

  // 2. Các bài toán trong Lịch sử chưa nằm trong các tab đang mở
  for (const item of history) {
    if (seenCanonicalIds.has(item.id)) continue;
    seenCanonicalIds.add(item.id);

    const meta = historyStore.getMeta(item.id);
    const customTitle = (meta?.customTitle ?? item.customTitle ?? "").trim() || null;
    const problemStatement = item.originalInput ?? item.envelope.problem_statement ?? "";
    const rawResolvedTitle =
      customTitle || item.title?.trim() || item.envelope.title?.trim() || "Mô phỏng 3D";
    const itemScene = (item.envelope as { scene3d?: unknown }).scene3d as Parameters<typeof normalizeCylinderEnvelopeTitle>[1] | undefined;
    const resolvedTitle = customTitle
      ? rawResolvedTitle
      : normalizeCylinderEnvelopeTitle(rawResolvedTitle, itemScene ?? null, problemStatement).trim() || "Mô phỏng 3D";
    const pinned = Boolean(meta?.pinned ?? item.pinned);
    const pinnedAt = pinned ? (meta?.pinnedAt ?? item.pinnedAt ?? item.updatedAt ?? 1) : null;
    const lastAccessMs = item.lastViewedAt || item.updatedAt || item.createdAt || 0;

    const rec = processingRecords[item.id] ?? null;
    let processingStatus: ProblemProcessingStatus = "ready";
    let processingReason: string | null = null;

    if (rec?.status === "in_progress") {
      processingStatus = "in_progress";
      processingReason = rec.reasonMessage ?? null;
    } else if (rec?.status === "needs_attention") {
      processingStatus = "needs_attention";
      processingReason = rec.reasonMessage ?? rec.reasonCode ?? null;
    } else {
      const check = checkEnvelopeReadyStatus(item.envelope);
      if (check.ok) {
        processingStatus = "ready";
      } else {
        processingStatus = "needs_attention";
        processingReason = check.error ?? "INVALID_SIMULATION";
      }
    }

    const sampleIdForItem = resolveGeometrySampleId({
      id: item.id,
      envelope: item.envelope,
    });
    const geometryFamily = resolveGeometrySolidFamily({
      envelope: item.envelope,
      sampleId: sampleIdForItem,
      problemStatement,
      title: item.envelope.title ?? resolvedTitle,
    });

    combined.push({
      canonicalId: item.id,
      kind: "simulation",
      title: resolvedTitle,
      problemStatement,
      geometryFamily,
      isOpenInTab: false,
      isCurrentActiveTab: false,
      isInHistory: true,
      openTab: null,
      historyItem: item,
      processingRecord: rec,
      processingStatus,
      processingReason,
      pinned,
      pinnedAt,
      lastAccessMs,
    });
  }

  // 3. Các lượt phân tích đang chạy (`in_progress`) hoặc cần chú ý (`needs_attention`) chưa có trong tab hay history
  const sortedRecords = Object.values(processingRecords).sort(
    (a, b) => b.updatedAt - a.updatedAt,
  );
  for (const rec of sortedRecords) {
    if (seenCanonicalIds.has(rec.canonicalId)) continue;
    seenCanonicalIds.add(rec.canonicalId);

    const meta = historyStore.getMeta(rec.canonicalId);
    const customTitle = (meta?.customTitle ?? "").trim() || null;
    const resolvedTitle =
      customTitle ||
      rec.title?.trim() ||
      deriveProblemAttemptTitle(
        rec.problemStatement,
        rec.status === "needs_attention" ? "Đề toán cần chú ý" : "Đề toán đang xử lý",
      );
    const pinned = Boolean(meta?.pinned);
    const pinnedAt = pinned ? (meta?.pinnedAt ?? rec.updatedAt ?? 1) : null;
    const geometryFamily = resolveGeometrySolidFamily({
      sampleId: rec.canonicalId,
      problemStatement: rec.problemStatement,
      title: rec.title ?? resolvedTitle,
    });

    combined.push({
      canonicalId: rec.canonicalId,
      kind: "simulation",
      title: resolvedTitle,
      problemStatement: rec.problemStatement,
      geometryFamily,
      isOpenInTab: false,
      isCurrentActiveTab: false,
      isInHistory: false,
      openTab: null,
      historyItem: null,
      processingRecord: rec,
      processingStatus: rec.status,
      processingReason: rec.reasonMessage ?? rec.reasonCode ?? null,
      pinned,
      pinnedAt,
      lastAccessMs: rec.updatedAt || rec.createdAt || Date.now(),
    });
  }

  // Fallback khi `analyzing === true` được bật trực tiếp mà chưa đăng ký bản ghi `in_progress`
  if (
    analyzing &&
    !combined.some((x) => x.processingStatus === "in_progress")
  ) {
    const fallbackId = "attempt-in-progress-active";
    if (!seenCanonicalIds.has(fallbackId)) {
      seenCanonicalIds.add(fallbackId);
      const meta = historyStore.getMeta(fallbackId);
      const customTitle = (meta?.customTitle ?? "").trim() || null;
      const stmt = activeProblemText.trim();
      const geometryFamily = resolveGeometrySolidFamily({
        problemStatement: stmt,
        title: customTitle ?? undefined,
      });
      combined.push({
        canonicalId: fallbackId,
        kind: "simulation",
        title: customTitle || deriveProblemAttemptTitle(stmt, "Bài toán đang xử lý"),
        problemStatement: stmt,
        geometryFamily,
        isOpenInTab: false,
        isCurrentActiveTab: false,
        isInHistory: false,
        openTab: null,
        historyItem: null,
        processingRecord: null,
        processingStatus: "in_progress",
        processingReason: null,
        pinned: Boolean(meta?.pinned),
        pinnedAt: meta?.pinned ? (meta?.pinnedAt ?? 1) : null,
        lastAccessMs: 9_100_000_000_000,
      });
    }
  }

  const sortUnified = (list: UnifiedSidebarProblemItem[]): UnifiedSidebarProblemItem[] =>
    [...list].sort((a, b) => {
      if (a.pinned !== b.pinned) return a.pinned ? -1 : 1;
      if (a.pinned && b.pinned) {
        const diffPin = (b.pinnedAt ?? 0) - (a.pinnedAt ?? 0);
        if (diffPin !== 0) return diffPin;
      }
      const aInProg = a.processingStatus === "in_progress";
      const bInProg = b.processingStatus === "in_progress";
      if (aInProg !== bInProg) return aInProg ? -1 : 1;
      return b.lastAccessMs - a.lastAccessMs;
    });

  if (filter === "needs_attention") {
    return sortUnified(combined.filter((x) => x.processingStatus === "needs_attention"));
  }

  if (filter === "in_progress") {
    return sortUnified(combined.filter((x) => x.processingStatus === "in_progress"));
  }

  // filter === "all" | "ready": Danh sách BÀI TOÁN chính chỉ hiển thị các bài toán đã xử lý hợp lệ (READY),
  // không hiển thị bản nháp chưa gửi hoặc lượt đang xử lý / lỗi như một bài toán đã hoàn thành.
  return sortUnified(combined.filter((x) => x.processingStatus === "ready"));
}

interface AppState {
  problemText: string;
  analyzing: boolean;
  analysisError: string | null;
  clientFailure: ClientFailureContract | null;
  routeFailure: RouteFailureState | null;
  validRouteStack: AppView[];
  hasInAppNavigation: boolean;
  unsupported: AnalysisUnsupported | null;
  activeSampleId: string | null;

  /**
   * M9-UX1 (mở rộng M9-UX5): BỐN MẶT TRÌNH BÀY trên cùng store — "home" (mặc
   * định: composer + vài gợi ý nổi bật), "workspace" (khi có mô phỏng),
   * "library" (danh mục ĐẦY ĐỦ, gom nhóm), "history" (toàn bộ lịch sử).
   * Là presentation state như visualMode: không đụng engine.
   *
   * Vì sao tách "library" khỏi Home (M9-UX5): Home từng bung cả 12 mẫu tại chỗ
   * và liệt kê mọi bài đang học dở — học sinh học dở nhiều thì gợi ý bị đẩy
   * xuống, Home phình theo lịch sử. Danh mục đầy đủ có NHÀ RIÊNG thì Home
   * KHÔNG BAO GIỜ phình: luôn là composer + 6 gợi ý + 1 thẻ tiếp tục.
   */
  view: AppView;
  /**
   * M9-UX1: BẢN CHIẾU lịch sử bền (localStorage qua historyStore) để render.
   * Nguồn chân lý là storage; store chỉ mirror sau mỗi thao tác. reset()/goHome
   * KHÔNG xoá lịch sử — runtime state và learning history là hai đời sống riêng.
   */
  history: HistoryItem[];
  /** id item lịch sử của mô phỏng đang mở — để ghi tiến độ (cursor/mode). */
  activeHistoryId: string | null;

  /**
   * W4B-2Z §26 — các mô phỏng ĐANG MỞ. `active` bên dưới là BẢN LÀM VIỆC của
   * phiên đang chọn; chuyển phiên = chụp bản làm việc vào phiên cũ rồi khôi
   * phục bản của phiên mới. Không gọi AI, không validate lại, không `init` lại.
   */

  active: ActiveSimulation | null;
  workspaceTabs: WorkspaceTabItem[];
  activeTabId: string | null;
  libraryTabOpen: boolean;
  libraryUiState: LibraryUiState;
  workspaceNavStack: WorkspaceNavEntry[];
  workspaceNavIndex: number;
  navHistoryMode: "push" | "replace" | "none";
  serverHistorySyncState: "idle" | "loading" | "ready" | "error";
  pendingHistoryRoute: { readonly historyId: string; readonly requestedPath: string } | null;
  /** Chỉ có nghĩa khi module có timeline capability. */
  playing: boolean;
  speedMs: number;

  /**
   * Trạng thái panel (tổng quát, không dính domain — M2 #3, #8).
   * M9-UX7: panel TRÁI đã GỠ HẲN — sau khi có trang Thư viện, danh mục tồn tại ở
   * ba nơi (Home / Thư viện / panel trái). Panel trái là bản sao thứ ba; đổi bài
   * nay đi qua Thư viện trên header. Workspace còn 2 cột: sân khấu + Giải thích.
   * W4B-2B §8: mặc định ĐÓNG ở mọi bề rộng — xem lý do ở chỗ khởi tạo bên dưới.
   */
  rightOpen: boolean;
  /* ⛔ `sidebarCollapsed` / `sidebarDrawerOpen` ĐÃ GỠ cùng cột điều hướng trái.
     Điều hướng nay là hàng ngang luôn hiện (`components/TopNav.tsx`) — nó không
     có trạng thái mở/thu/ngăn kéo nào để store phải nhớ. */
  /**
   * M9-UX5 — AI KHÔNG còn ngang hàng với Quan sát.
   * Trước đây panel phải là hai tab [Quan sát][Hỏi AI]: một nửa cột phải, lúc
   * nào cũng vậy, dành cho AI — trong khi luật gốc R0 nói LLM KHÔNG phải xương
   * sống của hệ. Nay cột phải LUÔN là Giải thích; AI là một mục THU GỌN ở đáy.
   * (Thay `inspectorTab: "inspect" | "ai"`.)
   */
  aiOpen: boolean;
  /**
   * W4B-3A — CHẾ ĐỘ KHÁM PHÁ có mở không. TRÌNH BÀY THUẦN, sống cạnh
   * `rightOpen`/`aiOpen`, KHÔNG bao giờ vào engine state hay spec; và cũng MÙ
   * DOMAIN: store không biết "khám phá" ở bài này nghĩa là kéo cột hay bấm liên
   * kết mạng.
   * Trước đây có chế độ Thử thách qua `predict.check` để engine phán đúng/sai;
   * năng lực đó đã được gỡ để giữ sản phẩm ở mô hình mô phỏng tương tác. Nay
   * chỉ còn một chế độ thao tác với hệ quả tất định là câu trả lời.
   *
   * Cờ `exploreOpen` được giữ tập trung trong store thay vì `useState` cục bộ ở
   * từng renderer miền để shell dùng chung một điểm điều khiển, giữ trạng thái
   * khi chuyển phiên và có thể kiểm thử được ở mức đơn vị (`ARCHITECTURE_MAP §8`).
   */
  exploreOpen: boolean;
  /**
   * Trạng thái chọn trình bày thuần túy (KHÔNG thuộc engine state / SimulationSpec).
   * Với hình học không gian (`Scene3D`), không gian 3D (`AxoWorkspaceV62`) là chế độ mô phỏng chính;
   * `visualMode` giữ tương thích chuyển đổi chế độ cho các mô phỏng phi hình học và mở lại phiên.
   */
  visualMode: VisualMode;

  setProblemText: (text: string) => void;
  setAnalyzing: (v: boolean) => void;
  setAnalysisError: (msg: string | null) => void;
  setClientFailure: (failure: ClientFailureContract | null) => void;
  reportNetworkFailure: (err: SimulationApiError | ClientFailureContract) => void;
  syncLocationRoute: (
    pathname: string,
    hash?: string,
    search?: string,
    options?: { readonly fromPopState?: boolean },
  ) => void;
  escapeFromError: () => AppView;
  /** `originalInput`: đề gốc (text đã chuẩn hoá) — lưu vào lịch sử nếu có. */
  /** `recordId`: ID lần học (lần gửi mới từ `newAttemptId`, hoặc bản ghi đang mở lại) — xem `historyStore.record`. */
  loadEnvelope: (
    env: SimulationEnvelope,
    sampleId?: string,
    originalInput?: string,
    recordId?: string,
    options?: {
      skipHistoryRecord?: boolean;
      savedItemId?: number | null;
      initialStepIndex?: number | null;
      historyMode?: "push" | "replace" | "none";
      forceReplaceExistingTab?: boolean;
    },
  ) => void;
  loadUnsupported: (u: AnalysisUnsupported, attemptId?: string, statement?: string) => void;
  clearUnsupported: () => void;

  /** M9-UX1 — điều hướng trình bày + lịch sử bền. */
  goHome: () => void;
  /** W05 — trang đứng TRƯỚC khi vào xưởng (ghi lúc `loadEnvelope` từ ngoài xưởng); đích của nút quay lại. */
  returnView: AppView;
  /** W05 — rời xưởng như `goHome` (dọn bài, bài giao) nhưng về đúng `returnView`. */
  roiXuong: () => void;
  openHistory: () => void;
  /** Mở lại từ lịch sử: envelope đã validate + engine tất định — 0 gọi AI. */
  reopenFromHistory: (
    id: string,
    opts?: { readonly historyMode?: "push" | "replace" | "none" },
  ) => void;
  removeHistoryItem: (id: string) => void;

  /** Tương tác người học → module.apply (what-if, toggle, tham số...). */
  dispatch: (action: SimAction) => void;
  /** Điều khiển timeline — NO-OP nếu module không có capability (M2 #4). */
  goToStep: (step: number) => void;
  nextStep: () => void;
  prevStep: () => void;
  toStart: () => void;
  toEnd: () => void;
  /** Dựng lại state từ config — dùng cho cả progressive lẫn exploratory. */
  resetSim: () => void;

  /**
   * M7.14: thay config + state sau một EDIT đã validate (patch flow). Store
   * vẫn MÙ DOMAIN — cặp config/state mới do module tự dựng (vd applyEditedSpec)
   * rồi đưa vào đây nguyên khối; config tiếp tục bất biến sau khi thay.
   */
  replaceSimulation: (config: unknown, state: unknown) => void;

  setPlaying: (v: boolean) => void;
  setSpeedMs: (ms: number) => void;
  toggleRight: () => void;
  setAiOpen: (v: boolean) => void;
  setExploreOpen: (v: boolean) => void;
  openLibrary: () => void;
  openSampleById: (
    sampleIdOrToken: string,
    opts?: {
      readonly replaceHistory?: boolean;
      readonly requestedPath?: string;
      readonly historyMode?: "push" | "replace" | "none";
    },
  ) => Promise<boolean>;
  waitForPendingSampleLoad: () => Promise<void>;
  loadingSampleId: string | null;
  sampleLoadError: string | null;
  openLanding: () => void;
  setLibraryUiState: (patch: Partial<LibraryUiState>) => void;
  hydrateWorkspaceSession: (opts?: { readonly force?: boolean }) => void;
  /**
   * TÓM TẮT tiêu điểm ngữ nghĩa của xưởng 3D — id vật đang chọn + việc vừa
   * làm. KHÔNG phải bản sao `InteractionState`: đó là `StudentObservation`,
   * thứ giáo viên đọc. `InteractionState` đầy đủ vẫn chỉ sống trong xưởng.
   */
  semanticFocus: { selectedId: string | null; action: string } | null;
  setSemanticFocus: (f: { selectedId: string | null; action: string } | null) => void;
  setView: (view: AppView) => void;

  /** Axo V2.7 Phase D: Modal Cài đặt tài khoản (#user-account-settings-modal) & email khôi phục mật khẩu */
  accountModalOpen: boolean;
  accountModalTab: "profile" | "security";
  openAccountModal: (tab?: "profile" | "security") => void;
  closeAccountModal: () => void;
  authResetEmail: string;
  setAuthResetEmail: (email: string) => void;

  /** M8: đổi renderer — CHỈ đổi trường trình bày, không đụng active. */
  setVisualMode: (mode: VisualMode) => void;
  leftRailManualCollapsed: boolean | null;
  leftRailHoverPreview: boolean;
  leftRailMobileOpen: boolean;
  leftRailSearchOpen: boolean;
  leftRailSearchQuery: string;
  leftRailActiveGroupCollapsed: boolean;
  leftRailRecentGroupCollapsed: boolean;
  leftRailProblemGroupCollapsed: boolean;
  leftRailProblemFilter: LeftRailProblemFilter;
  problemMetaVersion: number;
  problemProcessingRecords: Record<string, ProblemProcessingRecord>;
  lastAnalyzedStatement: string;
  guestEnteredApp: boolean;
  tabStepProgress: Record<string, { current: number; total: number }>;
  startProblemProcessing: (canonicalId: string, problemStatement: string, title?: string) => void;
  updateProblemProcessingStatement: (canonicalId: string, problemStatement: string, title?: string) => void;
  failProblemProcessing: (
    canonicalId: string,
    details: {
      readonly problemStatement?: string;
      readonly title?: string;
      readonly reasonCode?: string | null;
      readonly reasonMessage?: string | null;
      readonly interruptedByReload?: boolean;
      readonly failureKind?: ProblemProcessingFailureKind | null;
      readonly unsupported?: AnalysisUnsupported | null;
      readonly clientFailure?: ClientFailureContract | null;
      readonly analysisError?: string | null;
    },
  ) => void;
  clearProblemProcessing: (canonicalId: string) => void;
  hydrateProblemProcessingAfterReload: () => void;
  recoverProblemProcessingFromStorage: () => void;
  openProblemAttempt: (canonicalId: string) => void;
  selectSidebarProblem: (canonicalId: string) => void;
  toggleLeftRailCollapsed: (currentEffectiveCollapsed: boolean) => void;
  setLeftRailCollapsed: (collapsed: boolean | null) => void;
  setLeftRailHoverPreview: (hover: boolean) => void;
  setLeftRailMobileOpen: (open: boolean) => void;
  setLeftRailSearchOpen: (open: boolean) => void;
  setLeftRailSearchQuery: (query: string) => void;
  toggleLeftRailActiveGroup: () => void;
  toggleLeftRailRecentGroup: () => void;
  setLeftRailActiveGroupCollapsed: (collapsed: boolean) => void;
  setLeftRailRecentGroupCollapsed: (collapsed: boolean) => void;
  toggleLeftRailProblemGroup: () => void;
  setLeftRailProblemGroupCollapsed: (collapsed: boolean) => void;
  setLeftRailProblemFilter: (filter: LeftRailProblemFilter) => void;
  togglePinProblem: (canonicalId: string) => boolean;
  renameProblem: (canonicalId: string, newTitle: string) => boolean;
  deleteProblem: (canonicalId: string) => Promise<{ ok: boolean; error?: string }>;
  setGuestEnteredApp: (entered: boolean) => void;
  /** §D3/§D5 — Đăng xuất khỏi Workspace: xóa sạch dữ liệu riêng tư và giữ phiên Khách tại /app. */
  enterGuestWorkspaceAfterLogout: () => void;
  setTabStepProgress: (tabId: string, current: number, total: number) => void;
  openDraftWorkspaceTab: () => void;
  activateWorkspaceTab: (tabId: string) => void;
  closeWorkspaceTab: (tabId: string) => void;
  workspaceGoBack: () => void;
  workspaceGoForward: () => void;
  activeShareId: string | null;
  sharedViewerStatus: SharedViewerStatus;
  sharedViewerRecord: PublicSharedSimulationRecord | null;
  sharedViewerError: string | null;
  pendingOpenShareDialog: boolean;
  setPendingOpenShareDialog: (open: boolean) => void;
  consumePendingOpenShareDialog: () => boolean;
  pendingSavedTabRehydrate: { readonly savedItemId: number; readonly historyId: string | null } | null;
  setPendingSavedTabRehydrate: (
    pending: { readonly savedItemId: number; readonly historyId: string | null } | null,
  ) => void;
  openSharedSnapshot: (
    shareId: string,
    opts?: {
      readonly replaceHistory?: boolean;
      readonly historyMode?: "push" | "replace" | "none";
    },
  ) => Promise<void>;
  reset: () => void;
}


export const useAppStore = create<AppState>((set, get) => {
  let hasHydratedLocation = false;
  let hasHydratedWorkspaceSession = false;
  let sampleLoadSeq = 0;
  let shareLoadSeq = 0;
  let pendingSampleLoadPromise: Promise<boolean> | null = null;
  /** Chạy một phép biến đổi qua timeline capability; không có thì bỏ qua. */
  function withTimeline(
    fn: (tl: TimelineCapability<unknown>, state: unknown) => unknown,
  ): void {
    const { active, activeHistoryId } = get();
    if (!active) return;
    const mod = getSimulation(active.moduleId);
    if (!mod?.timeline) return;
    const next = fn(mod.timeline, active.state);
    if (next !== active.state) {
      set({ active: { ...active, state: next } });
      // M9-UX1: ghi tiến độ TRÌNH BÀY vào lịch sử bền (cursor là tất định nên
      // goToStep khôi phục đúng). Chỉ storage — không set() để khỏi re-render.
      if (activeHistoryId) {
        const lastCursor = mod.timeline.currentStep(next);
        historyStore.touch(activeHistoryId, { lastCursor });
        if (useAuthStore.getState().user !== null) {
          void touchServerHistory(activeHistoryId, { lastCursor });
        }
      }
    }
  }



  const bootOwner = readClientStateOwner();
  const deferPrivateBootCache =
    !useAuthStore.getState().resolved &&
    (isUserOwnerToken(bootOwner) || bootOwner === "__corrupted__");

  return {
    problemText: "",
    analyzing: false,
    analysisError: null,
    clientFailure: null,
    routeFailure: null,
    validRouteStack: ["home"],
    hasInAppNavigation: false,
    unsupported: null,
    activeSampleId: null,
    activeShareId: null,
    sharedViewerStatus: "idle",
    sharedViewerRecord: null,
    sharedViewerError: null,
    pendingOpenShareDialog: false,
    setPendingOpenShareDialog: (open) => set({ pendingOpenShareDialog: open }),
    consumePendingOpenShareDialog: () => {
      const cur = get().pendingOpenShareDialog;
      if (cur) set({ pendingOpenShareDialog: false });
      return cur;
    },
    pendingSavedTabRehydrate: null,
    setPendingSavedTabRehydrate: (pending) => set({ pendingSavedTabRehydrate: pending }),
    pendingHistoryRoute: null,
    serverHistorySyncState: "idle",
    view: "home",
    returnView: "home",
    history: deferPrivateBootCache ? [] : historyStore.list(),
    activeHistoryId: null,
    active: null,
    loadingSampleId: null,
    sampleLoadError: null,
    workspaceTabs: [],
    activeTabId: null,
    libraryTabOpen: false,
    libraryUiState: { ...DEFAULT_LIBRARY_UI_STATE },
    workspaceNavStack: [{ view: "home", tabId: null }],
    workspaceNavIndex: 0,
    navHistoryMode: "push",
    playing: false,
    speedMs: 1200,
    // W4B-2B §8 — panel PHẢI (Giải thích) ĐÓNG mặc định ở MỌI bề rộng.
    //
    // Trước đây nó mở sẵn trên màn ≥1100px với lý do "biến/mã giả là biểu diễn
    // liên kết cốt lõi". Lý do đó vẫn đúng, nhưng nó biện minh cho việc panel
    // LUÔN SẴN CÓ, không phải cho việc panel LUÔN MỞ: mở sẵn thì sân khấu — thứ
    // duy nhất mang cơ chế của bài — bị cắt ~316px ngay ở cái nhìn đầu tiên, và
    // học sinh đọc lời giải thích trước khi kịp tự nhìn ra điều gì.
    //
    // An toàn được vì thông tin KHÔNG nằm riêng ở đây: mọi bước đều mang giá trị
    // trong `Step.narration` do engine dựng (vd `core/program.ts` ghép tên+giá
    // trị biến vào chính bước xét điều kiện), và narration nằm ở cột giữa nên
    // không phụ thuộc trạng thái panel. Panel là đường ĐÀO SÂU, mở bằng nút
    // "Giải thích" trên header — không phải nguồn duy nhất của sự thật.
    //
    // Hằng `WIDE_SCREEN` đã gỡ: không còn mặc định nào phụ thuộc `window` nữa,
    // nên SSR và trình duyệt khởi tạo giống hệt nhau.
    rightOpen: false,
    semanticFocus: null,
    aiOpen: false,
    exploreOpen: false,
    visualMode: "2d",
    leftRailManualCollapsed: null,
    leftRailHoverPreview: false,
    leftRailMobileOpen: false,
    leftRailSearchOpen: false,
    leftRailSearchQuery: "",
    leftRailActiveGroupCollapsed: false,
    leftRailRecentGroupCollapsed: false,
    leftRailProblemGroupCollapsed: false,
    leftRailProblemFilter: "all",
    problemMetaVersion: 0,
    problemProcessingRecords: deferPrivateBootCache ? {} : recoverPersistedProblemProcessingRecords(),
    lastAnalyzedStatement: "",
    guestEnteredApp: false,
    tabStepProgress: {},
    startProblemProcessing: (canonicalId, problemStatement, title) =>
      set((s) => {
        if (!canonicalId) return {};
        const now = Date.now();
        const prev = s.problemProcessingRecords[canonicalId];
        const meta = historyStore.getMeta(canonicalId);
        const stmt = problemStatement.trim();
        const resolvedTitle = stripStatusPrefixesFromTitle(
          meta?.customTitle?.trim() ||
            title?.trim() ||
            prev?.title?.trim() ||
            deriveProblemAttemptTitle(stmt, "Bài toán đang xử lý"),
        );
        if (stmt) {
          historyStore.writeDraftText(stmt);
        }
        const nextRecords: Record<string, ProblemProcessingRecord> = {
          ...s.problemProcessingRecords,
          [canonicalId]: {
            canonicalId,
            title: resolvedTitle,
            problemStatement: stmt,
            status: "in_progress",
            reasonCode: null,
            reasonMessage: null,
            interruptedByReload: false,
            failureKind: null,
            unsupported: null,
            clientFailure: null,
            analysisError: null,
            createdAt: prev?.createdAt ?? now,
            updatedAt: now,
          },
        };
        persistProblemProcessingRecords(nextRecords);
        return {
          problemProcessingRecords: nextRecords,
          ...(stmt ? { lastAnalyzedStatement: stmt } : {}),
        };
      }),
    updateProblemProcessingStatement: (canonicalId, problemStatement, title) =>
      set((s) => {
        const prev = s.problemProcessingRecords[canonicalId];
        if (!prev) return {};
        const meta = historyStore.getMeta(canonicalId);
        const stmt = problemStatement.trim();
        const resolvedTitle = stripStatusPrefixesFromTitle(
          meta?.customTitle?.trim() ||
            title?.trim() ||
            deriveProblemAttemptTitle(stmt, prev.title),
        );
        if (stmt) {
          historyStore.writeDraftText(stmt);
        }
        const nextRecords: Record<string, ProblemProcessingRecord> = {
          ...s.problemProcessingRecords,
          [canonicalId]: {
            ...prev,
            title: resolvedTitle,
            problemStatement: stmt,
            updatedAt: Date.now(),
          },
        };
        persistProblemProcessingRecords(nextRecords);
        return {
          problemProcessingRecords: nextRecords,
          ...(stmt ? { lastAnalyzedStatement: stmt } : {}),
        };
      }),
    failProblemProcessing: (canonicalId, details) =>
      set((s) => {
        if (!canonicalId) return {};
        const now = Date.now();
        const prev = s.problemProcessingRecords[canonicalId];
        const meta = historyStore.getMeta(canonicalId);
        const stmt = (details.problemStatement ?? prev?.problemStatement ?? s.problemText ?? "").trim();
        const resolvedTitle = stripStatusPrefixesFromTitle(
          meta?.customTitle?.trim() ||
            details.title?.trim() ||
            prev?.title?.trim() ||
            deriveProblemAttemptTitle(stmt, "Bài toán cần chú ý"),
        );
        const effectiveReasonCode = details.reasonCode ?? prev?.reasonCode ?? null;
        const isReloadInterrupted =
          details.interruptedByReload === true ||
          effectiveReasonCode === "INTERRUPTED_BY_RELOAD" ||
          details.failureKind === "CONNECTION_INTERRUPTED";
        const effectiveFailureKind: ProblemProcessingFailureKind =
          details.failureKind ??
          (isReloadInterrupted ? "CONNECTION_INTERRUPTED" : "PROBLEM_ERROR");
        if (stmt && !historyStore.readDraftText().trim()) {
          historyStore.writeDraftText(stmt);
        }
        const nextRecords: Record<string, ProblemProcessingRecord> = {
          ...s.problemProcessingRecords,
          [canonicalId]: {
            canonicalId,
            title: resolvedTitle,
            problemStatement: stmt,
            status: "needs_attention",
            reasonCode: effectiveReasonCode,
            reasonMessage: details.reasonMessage ?? prev?.reasonMessage ?? null,
            interruptedByReload: isReloadInterrupted,
            failureKind: effectiveFailureKind,
            unsupported: details.unsupported !== undefined ? details.unsupported : (prev?.unsupported ?? null),
            clientFailure: details.clientFailure !== undefined ? details.clientFailure : (prev?.clientFailure ?? null),
            analysisError: details.analysisError !== undefined ? details.analysisError : (prev?.analysisError ?? null),
            createdAt: prev?.createdAt ?? now,
            updatedAt: now,
          },
        };
        persistProblemProcessingRecords(nextRecords);
        return {
          problemProcessingRecords: nextRecords,
          ...(stmt ? { lastAnalyzedStatement: stmt } : {}),
        };
      }),
    clearProblemProcessing: (canonicalId) =>
      set((s) => {
        if (!canonicalId || !(canonicalId in s.problemProcessingRecords)) return {};
        const next = { ...s.problemProcessingRecords };
        delete next[canonicalId];
        persistProblemProcessingRecords(next);
        return { problemProcessingRecords: next };
      }),
    hydrateProblemProcessingAfterReload: () =>
      set((s) => {
        const persisted = recoverPersistedProblemProcessingRecords();
        const now = Date.now();
        const merged: Record<string, ProblemProcessingRecord> = { ...persisted };
        for (const [id, rec] of Object.entries(s.problemProcessingRecords)) {
          if (rec.status === "in_progress") {
            merged[id] = {
              ...rec,
              title: stripStatusPrefixesFromTitle(rec.title),
              status: "needs_attention",
              reasonCode: rec.reasonCode ?? "INTERRUPTED_BY_RELOAD",
              reasonMessage: rec.reasonMessage ?? INTERRUPTED_BY_RELOAD_REASON,
              interruptedByReload: true,
              failureKind: "CONNECTION_INTERRUPTED",
              analysisError: rec.analysisError ?? INTERRUPTED_BY_RELOAD_REASON,
              updatedAt: now,
            };
          } else if (!(id in merged)) {
            const isReloadInterrupted =
              rec.interruptedByReload === true ||
              rec.reasonCode === "INTERRUPTED_BY_RELOAD" ||
              rec.failureKind === "CONNECTION_INTERRUPTED";
            merged[id] = {
              ...rec,
              title: stripStatusPrefixesFromTitle(rec.title),
              interruptedByReload: isReloadInterrupted,
              failureKind:
                rec.failureKind ??
                (isReloadInterrupted ? "CONNECTION_INTERRUPTED" : "PROBLEM_ERROR"),
            };
          }
        }
        persistProblemProcessingRecords(merged);

        // Nếu có lượt xử lý bị ngắt bởi reload và ô nháp hiện tại đang trống, khôi phục đề bài vào algosim.draft.v1 & problemText
        const reloadInterruptedList = Object.values(merged)
          .filter(
            (r) =>
              (r.interruptedByReload === true ||
                r.reasonCode === "INTERRUPTED_BY_RELOAD") &&
              r.problemStatement.trim().length > 0,
          )
          .sort((a, b) => b.updatedAt - a.updatedAt);
        const latestInterruptedStmt =
          reloadInterruptedList[0]?.problemStatement.trim() || "";
        if (latestInterruptedStmt && !historyStore.readDraftText().trim()) {
          historyStore.writeDraftText(latestInterruptedStmt);
        }
        const restoredDraft =
          s.problemText.trim() ||
          latestInterruptedStmt ||
          historyStore.readDraftText().trim();

        return {
          problemProcessingRecords: merged,
          analyzing: false,
          ...(restoredDraft && !s.problemText.trim()
            ? {
                problemText: restoredDraft,
                lastAnalyzedStatement: restoredDraft,
                workspaceTabs: s.workspaceTabs.map((t) =>
                  t.id === "tab-draft-new" && !(t.draftText ?? "").trim()
                    ? { ...t, draftText: restoredDraft }
                    : t,
                ),
              }
            : latestInterruptedStmt
              ? { lastAnalyzedStatement: latestInterruptedStmt }
              : {}),
        };
      }),
    recoverProblemProcessingFromStorage: () => {
      get().hydrateProblemProcessingAfterReload();
    },
    openProblemAttempt: (canonicalId) =>
      set((s) => {
        const rec = s.problemProcessingRecords[canonicalId];
        if (!rec) return {};
        const restoredStmt = (rec.problemStatement || s.problemText || "").trim();
        if (restoredStmt) {
          historyStore.writeDraftText(restoredStmt);
        }
        const syncedTabs = syncCurrentTabInList(
          s.workspaceTabs,
          s.activeTabId,
          s.active,
          s.activeSampleId,
          s.activeHistoryId,
          restoredStmt || s.problemText,
        ).map((t) =>
          t.id === "tab-draft-new"
            ? { ...t, draftText: restoredStmt || s.problemText }
            : t,
        );
        const nav = pushWorkspaceNav(
          s.workspaceNavStack,
          s.workspaceNavIndex,
          { view: "home", tabId: null },
          "home",
        );
        if (typeof window !== "undefined" && typeof window.dispatchEvent === "function") {
          try {
            window.dispatchEvent(
              new CustomEvent("axo:restore-problem-draft", {
                detail: {
                  canonicalId,
                  problemStatement: restoredStmt,
                  record: rec,
                },
              }),
            );
          } catch {
            /* bỏ qua trong môi trường SSR */
          }
        }
        return {
          view: "home",
          active: null,
          workspaceTabs: syncedTabs,
          workspaceNavStack: nav.stack,
          workspaceNavIndex: nav.index,
          navHistoryMode: "push",
          activeHistoryId: null,
          activeSampleId: null,
          playing: false,
          problemText: restoredStmt || s.problemText,
          lastAnalyzedStatement: restoredStmt || s.lastAnalyzedStatement,
          unsupported: rec.unsupported ?? null,
          clientFailure: rec.clientFailure ?? null,
          analysisError: rec.analysisError ?? null,
          hasInAppNavigation: true,
          validRouteStack: pushSafeRoute(s.validRouteStack, "home"),
        };
      }),
    selectSidebarProblem: (canonicalId) => {
      if (!canonicalId) return;
      if (canonicalId === LIBRARY_TAB_ID || canonicalId === LIBRARY_RESOURCE_KEY) {
        get().openLibrary();
        return;
      }
      const curState = get();
      const { tabs: effectiveTabs } = resolveEffectiveWorkspaceTabs({
        workspaceTabs: curState.workspaceTabs,
        activeTabId: curState.activeTabId,
        active: curState.active,
        activeSampleId: curState.activeSampleId,
        activeHistoryId: curState.activeHistoryId,
      });
      const histItem = historyStore.list().find((x) => x.id === canonicalId);
      const sampleIdMatch = resolveGeometrySampleId({ id: canonicalId });
      const openTab = findMatchingOpenSimulationTab(effectiveTabs, {
        tabId: canonicalId,
        sampleId: sampleIdMatch,
        historyId: canonicalId,
        title: histItem?.title ?? null,
        originalInput: histItem?.originalInput ?? null,
        problemStatement: histItem?.envelope?.problem_statement ?? null,
        envelope: histItem?.envelope ?? null,
      });
      if (openTab) {
        get().activateWorkspaceTab(openTab.id);
        if (histItem) {
          void reconcileHistoryItemInBackground(histItem.id);
        }
        return;
      }
      if (histItem) {
        get().reopenFromHistory(histItem.id);
        return;
      }
      if (sampleIdMatch) {
        const cached = getCachedSampleEntry(sampleIdMatch);
        if (cached) {
          get().loadEnvelope(cached.envelope, cached.id);
          return;
        }
        void get().openSampleById(sampleIdMatch);
        return;
      }
      if (canonicalId in curState.problemProcessingRecords) {
        get().openProblemAttempt(canonicalId);
        return;
      }
      if (canonicalId === "tab-draft-new") {
        get().openDraftWorkspaceTab();
      }
    },
    toggleLeftRailCollapsed: (currentEffectiveCollapsed) =>
      set({
        leftRailManualCollapsed: !currentEffectiveCollapsed,
        leftRailHoverPreview: false,
      }),
    setLeftRailCollapsed: (collapsed) =>
      set({
        leftRailManualCollapsed: collapsed,
        leftRailHoverPreview: false,
      }),
    setLeftRailHoverPreview: (hover) => set({ leftRailHoverPreview: hover }),
    setLeftRailMobileOpen: (open) => set({ leftRailMobileOpen: open }),
    setLeftRailSearchOpen: (open) =>
      set(() => ({
        leftRailSearchOpen: open,
        ...(open
          ? { leftRailManualCollapsed: false, leftRailHoverPreview: false }
          : { leftRailSearchQuery: "" }),
      })),
    setLeftRailSearchQuery: (query) => set({ leftRailSearchQuery: query }),
    toggleLeftRailActiveGroup: () =>
      set((s) => ({ leftRailActiveGroupCollapsed: !s.leftRailActiveGroupCollapsed })),
    toggleLeftRailRecentGroup: () =>
      set((s) => ({ leftRailRecentGroupCollapsed: !s.leftRailRecentGroupCollapsed })),
    setLeftRailActiveGroupCollapsed: (collapsed) =>
      set({ leftRailActiveGroupCollapsed: collapsed }),
    setLeftRailRecentGroupCollapsed: (collapsed) =>
      set({ leftRailRecentGroupCollapsed: collapsed }),
    toggleLeftRailProblemGroup: () =>
      set((s) => ({ leftRailProblemGroupCollapsed: !s.leftRailProblemGroupCollapsed })),
    setLeftRailProblemGroupCollapsed: (collapsed) =>
      set({ leftRailProblemGroupCollapsed: collapsed }),
    setLeftRailProblemFilter: (filter) => set({ leftRailProblemFilter: filter }),
    togglePinProblem: (canonicalId) => {
      const currentMeta = historyStore.getMeta(canonicalId);
      const nextPinned = !Boolean(currentMeta?.pinned);
      historyStore.setPinned(canonicalId, nextPinned);
      set((s) => ({
        history: historyStore.list(),
        problemMetaVersion: s.problemMetaVersion + 1,
      }));
      return nextPinned;
    },
    renameProblem: (canonicalId, newTitle) => {
      const trimmed = stripStatusPrefixesFromTitle(newTitle);
      if (!canonicalId || !trimmed) return false;
      const updatedItem = historyStore.rename(canonicalId, trimmed);
      if (updatedItem && useAuthStore.getState().user !== null) {
        void upsertServerHistory(updatedItem);
      }
      set((s) => {
        const baseTabs = syncCurrentTabInList(
          s.workspaceTabs,
          s.activeTabId,
          s.active,
          s.activeSampleId,
          s.activeHistoryId,
          s.problemText,
        );
        const matchesCanonical = (t: WorkspaceTabItem): boolean => {
          if (t.id === canonicalId || t.historyId === canonicalId) return true;
          if (t.kind === "simulation" && t.active) {
            return historyIdOf(t.active.envelope) === canonicalId;
          }
          return false;
        };
        const updatedTabs = baseTabs.map((t) => {
          if (!matchesCanonical(t)) return t;
          if (t.kind === "draft") {
            return { ...t, title: trimmed };
          }
          return {
            ...t,
            title: trimmed,
            active: t.active
              ? {
                  ...t.active,
                  envelope: { ...t.active.envelope, title: trimmed },
                }
              : null,
          };
        });
        const activeMatches =
          s.active !== null &&
          (s.activeHistoryId === canonicalId ||
            s.activeTabId === canonicalId ||
            historyIdOf(s.active.envelope) === canonicalId);
        const nextActive =
          activeMatches && s.active
            ? {
                ...s.active,
                envelope: { ...s.active.envelope, title: trimmed },
              }
            : s.active;
        const nextRecords =
          canonicalId in s.problemProcessingRecords
            ? {
                ...s.problemProcessingRecords,
                [canonicalId]: {
                  ...s.problemProcessingRecords[canonicalId]!,
                  title: trimmed,
                },
              }
            : s.problemProcessingRecords;
        if (canonicalId in s.problemProcessingRecords) {
          persistProblemProcessingRecords(nextRecords);
        }
        return {
          workspaceTabs: updatedTabs,
          active: nextActive,
          history: historyStore.list(),
          problemProcessingRecords: nextRecords,
          problemMetaVersion: s.problemMetaVersion + 1,
        };
      });
      return true;
    },
    deleteProblem: async (canonicalId) => {
      if (!canonicalId) {
        return { ok: false, error: "Không xác định được bài toán cần xóa." };
      }
      const isLoggedIn = useAuthStore.getState().user !== null;
      if (isLoggedIn && canonicalId !== "tab-draft-new") {
        const deletedRemote = await deleteServerHistoryItem(canonicalId);
        if (!deletedRemote) {
          return {
            ok: false,
            error: "Không thể xóa bài toán trên máy chủ lúc này. Vui lòng thử lại.",
          };
        }
      }
      historyStore.remove(canonicalId);
      deletedDuringHistorySync.add(canonicalId);

      // Xóa khỏi lịch sử cá nhân KHÔNG xóa Personal Library và KHÔNG thu hồi liên kết chia sẻ.
      // Nếu bài toán đang mở ở bất kỳ tab nào trong Workspace, đóng tab đó để không trỏ tới mục vừa xóa.
      const curState = get();
      const wasOnWorkspace = curState.view === "workspace";
      const activeMatchesDeleted =
        curState.active !== null &&
        (curState.activeHistoryId === canonicalId ||
          curState.activeTabId === canonicalId ||
          historyIdOf(curState.active.envelope) === canonicalId ||
          Boolean(
            curState.activeSampleId &&
              sampleMetaById(curState.activeSampleId)?.historyId === canonicalId,
          ));
      const { tabs: effectiveTabs } = resolveEffectiveWorkspaceTabs({
        workspaceTabs: curState.workspaceTabs,
        activeTabId: curState.activeTabId,
        active: curState.active,
        activeSampleId: curState.activeSampleId,
        activeHistoryId: curState.activeHistoryId,
      });
      const matchingTabs = effectiveTabs.filter((t) => {
        if (t.id === canonicalId || t.historyId === canonicalId) return true;
        if (t.sampleId && sampleMetaById(t.sampleId)?.historyId === canonicalId) return true;
        if (t.kind === "simulation" && t.active) {
          return historyIdOf(t.active.envelope) === canonicalId;
        }
        return false;
      });
      for (const tab of matchingTabs) {
        get().closeWorkspaceTab(tab.id);
      }

      const afterClose = get();
      const shouldShowWorkspaceEmpty =
        wasOnWorkspace &&
        activeMatchesDeleted &&
        afterClose.workspaceTabs.length === 0 &&
        !afterClose.libraryTabOpen;

      set((s) => {
        const nextRecords = { ...s.problemProcessingRecords };
        delete nextRecords[canonicalId];
        persistProblemProcessingRecords(nextRecords);
        return {
          history: historyStore.list(),
          problemProcessingRecords: nextRecords,
          problemMetaVersion: s.problemMetaVersion + 1,
          ...(shouldShowWorkspaceEmpty
            ? {
                view: "workspace" as AppView,
                active: null,
                activeTabId: null,
                activeSampleId: null,
                activeHistoryId: null,
                unsupported: null,
                analysisError: null,
                clientFailure: null,
                routeFailure: null,
                playing: false,
              }
            : {}),
        };
      });
      persistWorkspaceSessionSnapshot(get());
      return { ok: true };
    },
    setGuestEnteredApp: (entered) => set({ guestEnteredApp: entered }),

    enterGuestWorkspaceAfterLogout: () => {
      serverHistoryAbort?.abort();
      serverHistoryAbort = null;
      serverHistorySyncSeq += 1;
      lastAppliedOwnerToken = "guest";
      purgeAllAccountClientState({ preserveGuestHandoff: false });
      writeClientStateOwner("guest");
      set({
        view: "home",
        guestEnteredApp: true,
        navHistoryMode: "replace",
        hasInAppNavigation: true,
        serverHistorySyncState: "idle",
        pendingHistoryRoute: null,
      });
    },
    setTabStepProgress: (tabId, current, total) =>
      set((s) => {
        const prev = s.tabStepProgress[tabId];
        if (prev && prev.current === current && prev.total === total) return s;
        return {
          tabStepProgress: {
            ...s.tabStepProgress,
            [tabId]: { current, total },
          },
        };
      }),

    setProblemText: (text) =>
      set((s) => {
        if (s.view === "home" || s.activeTabId === "tab-draft-new") {
          historyStore.writeDraftText(text);
        }
        const draftTab =
          s.activeTabId === "tab-draft-new" || s.view === "home"
            ? s.workspaceTabs.find((t) => t.id === "tab-draft-new")
            : undefined;
        if (!draftTab || draftTab.draftText === text) {
          return { problemText: text };
        }
        return {
          problemText: text,
          workspaceTabs: s.workspaceTabs.map((t) =>
            t.id === "tab-draft-new" ? { ...t, draftText: text } : t,
          ),
        };
      }),
    // Hybrid /4 (main 6fc6b309): một lần phân tích MỚI thất bại không được để lại mô phỏng/bài giao/lựa chọn của bài
    // trước cạnh thông báo lỗi của bài khác. Giữ `clientFailure` và ngăn điều hướng của trải nghiệm lỗi Axo.
    setAnalyzing: (v) => set(v ? { analyzing: true, unsupported: null } : { analyzing: false }),
    setAnalysisError: (msg) =>
      set((s) => {
        if (msg === null) {
          return { analysisError: null, clientFailure: null };
        }
        if (/lượt mô phỏng thử/.test(msg)) {
          return { analysisError: msg, unsupported: null, clientFailure: s.clientFailure };
        }
        const activeInProgress = Object.values(s.problemProcessingRecords).find(
          (r) => r.status === "in_progress",
        );
        let nextRecords = s.problemProcessingRecords;
        if (activeInProgress) {
          const now = Date.now();
          nextRecords = {
            ...s.problemProcessingRecords,
            [activeInProgress.canonicalId]: {
              ...activeInProgress,
              status: "needs_attention",
              reasonCode: s.clientFailure?.code ?? "ANALYSIS_ERROR",
              reasonMessage: msg,
              interruptedByReload: false,
              failureKind: "PROBLEM_ERROR",
              analysisError: msg,
              clientFailure: s.clientFailure,
              updatedAt: now,
            },
          };
          persistProblemProcessingRecords(nextRecords);
        } else if (s.problemText.trim().length > 0) {
          const fallbackId = "attempt-error-latest";
          const now = Date.now();
          const prev = s.problemProcessingRecords[fallbackId];
          const meta = historyStore.getMeta(fallbackId);
          const stmt = s.problemText.trim();
          nextRecords = {
            ...s.problemProcessingRecords,
            [fallbackId]: {
              canonicalId: fallbackId,
              title: stripStatusPrefixesFromTitle(
                meta?.customTitle?.trim() ||
                  prev?.title?.trim() ||
                  deriveProblemAttemptTitle(stmt, "Bài toán cần chú ý"),
              ),
              problemStatement: stmt,
              status: "needs_attention",
              reasonCode: s.clientFailure?.code ?? "ANALYSIS_ERROR",
              reasonMessage: msg,
              interruptedByReload: false,
              failureKind: "PROBLEM_ERROR",
              analysisError: msg,
              clientFailure: s.clientFailure,
              createdAt: prev?.createdAt ?? now,
              updatedAt: now,
            },
          };
          persistProblemProcessingRecords(nextRecords);
        }
        const nextView =
          s.view === "workspace" &&
          s.workspaceTabs.some((tab) => tab.id === s.activeTabId && tab.kind === "draft")
            ? "workspace"
            : "home";
        return {
          analysisError: msg,
          clientFailure: s.clientFailure,
          problemProcessingRecords: nextRecords,
          unsupported: null,
          active: null,
          semanticFocus: null,
          activeHistoryId: null,
          activeSampleId: null,
          playing: false,
          view: nextView,
          hasInAppNavigation: true,
          validRouteStack: pushSafeRoute(s.validRouteStack, nextView),
        };
      }),
    setClientFailure: (failure) => set({ clientFailure: failure }),
    reportNetworkFailure: (err) => {
      const contract: ClientFailureContract = {
        kind: err.kind,
        code: err.code,
        status: err.status,
        message: err.message,
      };
      set((s) => {
        const activeInProgress = Object.values(s.problemProcessingRecords).find(
          (r) => r.status === "in_progress",
        );
        let nextRecords = s.problemProcessingRecords;
        if (activeInProgress) {
          const now = Date.now();
          nextRecords = {
            ...s.problemProcessingRecords,
            [activeInProgress.canonicalId]: {
              ...activeInProgress,
              status: "needs_attention",
              reasonCode: contract.code,
              reasonMessage: contract.message,
              interruptedByReload: false,
              failureKind: "CONNECTION_INTERRUPTED",
              clientFailure: contract,
              analysisError: contract.message,
              updatedAt: now,
            },
          };
          persistProblemProcessingRecords(nextRecords);
        }
        return {
          clientFailure: contract,
          routeFailure: { kind: "network_failure" },
          problemProcessingRecords: nextRecords,
          analyzing: false,
          playing: false,
        };
      });
    },
    syncLocationRoute: (pathname, hash = "", search = "", options) => {
      const fromPopState = Boolean(options?.fromPopState);
      const navMode: "replace" | "none" = fromPopState ? "none" : "replace";
      const wasHydrated = hasHydratedLocation;
      hasHydratedLocation = true;
      if (!wasHydrated) {
        const curRecords = get().problemProcessingRecords;
        const hasInMemoryOrReloadRecords = Object.values(curRecords).some(
          (r) => r.status === "in_progress" || r.interruptedByReload === true,
        );
        if (hasInMemoryOrReloadRecords || Object.keys(curRecords).length === 0) {
          const persisted = recoverPersistedProblemProcessingRecords();
          if (hasInMemoryOrReloadRecords || Object.keys(persisted).length > 0) {
            get().hydrateProblemProcessingAfterReload();
          }
        }
      }
      const hadNav = get().hasInAppNavigation || wasHydrated;
      const normalizedPathname =
        pathname.length > 1 && pathname.endsWith("/")
          ? pathname.replace(/\/+$/, "")
          : pathname || "/";
      const decision = resolveLocationRoute(pathname, hash, search);
      if (
        normalizedPathname === "/history" ||
        normalizedPathname.startsWith("/history/") ||
        (decision.kind === "view" && decision.view === "history")
      ) {
        const canonicalTargetPath = useAuthStore.getState().user !== null ? "/" : "/app";
        set((s) => {
          const syncedTabs = syncCurrentTabInList(
            s.workspaceTabs,
            s.activeTabId,
            s.active,
            s.activeSampleId,
            s.activeHistoryId,
            s.problemText,
          );
          const nav = !hadNav
            ? { stack: [{ view: "home" as const, tabId: null }], index: 0 }
            : pushWorkspaceNav(
                s.workspaceNavStack,
                s.workspaceNavIndex,
                { view: "home", tabId: null },
                "home",
              );
          return {
            view: "home",
            guestEnteredApp: true,
            workspaceTabs: syncedTabs,
            routeFailure: null,
            pendingHistoryRoute: null,
            unsupported: null,
            analysisError: null,
            clientFailure: null,
            hasInAppNavigation: hadNav,
            navHistoryMode: navMode,
            history: historyStore.list(),
            validRouteStack: pushSafeRoute(s.validRouteStack, "home"),
            workspaceNavStack: nav.stack,
            workspaceNavIndex: nav.index,
          };
        });
        if (!fromPopState && typeof window !== "undefined" && typeof window.history?.replaceState === "function") {
          try {
            window.history.replaceState({ axoView: "home", sampleId: null }, "", canonicalTargetPath);
          } catch {
            /* bỏ qua nếu môi trường kiểm thử chặn replaceState */
          }
        }
        return;
      }
      if (decision.kind === "shared_snapshot") {
        void get().openSharedSnapshot(decision.shareId, {
          replaceHistory: !hadNav,
          historyMode: fromPopState ? "none" : (!hadNav ? "replace" : "push"),
        });
        return;
      }
      if (decision.kind === "not_found") {
        if (normalizedPathname.startsWith("/simulation/")) {
          const rawSlug = normalizedPathname.slice("/simulation/".length);
          let decodedSlug = rawSlug;
          try {
            decodedSlug = decodeURIComponent(rawSlug);
          } catch {
            /* keep raw slug */
          }
          const curState = get();
          const matchedPending =
            curState.pendingSavedTabRehydrate?.historyId === decodedSlug
              ? curState.pendingSavedTabRehydrate
              : (() => {
                  const snap = readWorkspaceSessionSnapshot();
                  const snapTab = snap?.tabs.find(
                    (t) =>
                      t.kind === "simulation" &&
                      t.historyId === decodedSlug &&
                      typeof t.savedItemId === "number" &&
                      t.savedItemId > 0,
                  );
                  return snapTab && typeof snapTab.savedItemId === "number"
                    ? { savedItemId: snapTab.savedItemId, historyId: decodedSlug }
                    : null;
                })();
          if (matchedPending) {
            set({
              view: "workspace",
              routeFailure: null,
              pendingHistoryRoute: null,
              unsupported: null,
              analysisError: null,
              clientFailure: null,
              pendingSavedTabRehydrate: matchedPending,
              navHistoryMode: navMode,
              hasInAppNavigation: hadNav,
            });
            return;
          }
          const authSt = useAuthStore.getState();
          const persistedOwner = readClientStateOwner();
          const hasSessionHint =
            typeof window !== "undefined" &&
            (() => {
              try {
                return window.sessionStorage.getItem("axo_auth_session_hint") === "1";
              } catch {
                return false;
              }
            })();
          const shouldWaitForAuthHistory =
            (!authSt.resolved && (isUserOwnerToken(persistedOwner) || hasSessionHint)) ||
            (authSt.user !== null &&
              curState.serverHistorySyncState !== "ready" &&
              curState.serverHistorySyncState !== "error");
          if (rawSlug && !rawSlug.includes("/") && decodedSlug && shouldWaitForAuthHistory) {
            set({
              view: "workspace",
              active: null,
              loadingSampleId: null,
              pendingHistoryRoute: {
                historyId: decodedSlug,
                requestedPath: decision.requestedPath,
              },
              routeFailure: null,
              unsupported: null,
              analysisError: null,
              clientFailure: null,
              navHistoryMode: navMode,
              hasInAppNavigation: hadNav,
            });
            return;
          }
        }
        set({
          view: "not_found",
          pendingHistoryRoute: null,
          routeFailure: { kind: "not_found", requestedPath: decision.requestedPath },
          navHistoryMode: navMode,
          playing: false,
          hasInAppNavigation: hadNav,
        });
        return;
      }
      if (decision.kind === "sample") {
        const curState = get();
        const syncedExisting = syncCurrentTabInList(
          curState.workspaceTabs,
          curState.activeTabId,
          curState.active,
          curState.activeSampleId,
          curState.activeHistoryId,
          curState.problemText,
        );
        const existingTab = findMatchingOpenSimulationTab(syncedExisting, {
          tabId: `tab-sample-${decision.sampleId}`,
          sampleId: decision.sampleId,
        });
        if (existingTab && existingTab.active) {
          set((s) => {
            const prevIdx = s.workspaceNavIndex - 1;
            const nextIdx = s.workspaceNavIndex + 1;
            let matchedIndex = -1;
            if (prevIdx >= 0 && s.workspaceNavStack[prevIdx]?.view === "workspace" && s.workspaceNavStack[prevIdx]?.tabId === existingTab.id) {
              matchedIndex = prevIdx;
            } else if (nextIdx < s.workspaceNavStack.length && s.workspaceNavStack[nextIdx]?.view === "workspace" && s.workspaceNavStack[nextIdx]?.tabId === existingTab.id) {
              matchedIndex = nextIdx;
            }
            const nav =
              matchedIndex >= 0
                ? { stack: ensureSafeNavRoot(s.workspaceNavStack, s.returnView), index: matchedIndex }
                : pushWorkspaceNav(s.workspaceNavStack, s.workspaceNavIndex, {
                    view: "workspace",
                    tabId: existingTab.id,
                  }, s.returnView);
            return {
              view: "workspace",
              routeFailure: null,
              unsupported: null,
              analysisError: null,
              clientFailure: null,
              playing: false,
              workspaceTabs: syncedExisting,
              activeTabId: existingTab.id,
              active: existingTab.active,
              activeSampleId: existingTab.sampleId,
              activeHistoryId: existingTab.historyId,
              workspaceNavStack: nav.stack,
              workspaceNavIndex: nav.index,
              navHistoryMode: navMode,
              pendingHistoryRoute: null,
              hasInAppNavigation: hadNav,
            };
          });
          persistWorkspaceSessionSnapshot(get());
          return;
        }
        const cached = getCachedSampleEntry(decision.sampleId);
        if (cached) {
          set({ routeFailure: null, loadingSampleId: null, sampleLoadError: null, pendingHistoryRoute: null });
          get().loadEnvelope(cached.envelope, cached.id, undefined, undefined, {
            historyMode: fromPopState ? "none" : "replace",
          });
          if (get().active === null && get().unsupported === null) {
            set({
              view: "workspace",
              routeFailure: { kind: "unsupported_simulation", requestedPath: pathname },
              navHistoryMode: navMode,
              hasInAppNavigation: hadNav,
            });
            return;
          }
          if (!hadNav) {
            const st = get();
            set({
              hasInAppNavigation: false,
              workspaceNavStack: [
                { view: "home", tabId: null },
                { view: st.view, tabId: st.activeTabId },
              ],
              workspaceNavIndex: 1,
              navHistoryMode: navMode,
            });
          }
          persistWorkspaceSessionSnapshot(get());
          return;
        }
        void get().openSampleById(decision.sampleId, {
          replaceHistory: !hadNav,
          requestedPath: pathname,
          historyMode: fromPopState ? "none" : (!hadNav ? "replace" : "push"),
        });
        return;
      }
      if (decision.kind === "history_item") {
        const curState = get();
        const syncedExisting = syncCurrentTabInList(
          curState.workspaceTabs,
          curState.activeTabId,
          curState.active,
          curState.activeSampleId,
          curState.activeHistoryId,
          curState.problemText,
        );
        const histMatch = historyStore.list().find((x) => x.id === decision.historyId);
        const existingTab = findMatchingOpenSimulationTab(syncedExisting, {
          historyId: decision.historyId,
          title: histMatch?.title ?? null,
          originalInput: histMatch?.originalInput ?? null,
          problemStatement: histMatch?.envelope?.problem_statement ?? null,
          envelope: histMatch?.envelope ?? null,
        });
        if (existingTab && existingTab.active) {
          set((s) => {
            const prevIdx = s.workspaceNavIndex - 1;
            const nextIdx = s.workspaceNavIndex + 1;
            let matchedIndex = -1;
            if (prevIdx >= 0 && s.workspaceNavStack[prevIdx]?.view === "workspace" && s.workspaceNavStack[prevIdx]?.tabId === existingTab.id) {
              matchedIndex = prevIdx;
            } else if (nextIdx < s.workspaceNavStack.length && s.workspaceNavStack[nextIdx]?.view === "workspace" && s.workspaceNavStack[nextIdx]?.tabId === existingTab.id) {
              matchedIndex = nextIdx;
            }
            const nav =
              matchedIndex >= 0
                ? { stack: ensureSafeNavRoot(s.workspaceNavStack, s.returnView), index: matchedIndex }
                : pushWorkspaceNav(s.workspaceNavStack, s.workspaceNavIndex, {
                    view: "workspace",
                    tabId: existingTab.id,
                  }, s.returnView);
            return {
              view: "workspace",
              routeFailure: null,
              unsupported: null,
              analysisError: null,
              clientFailure: null,
              playing: false,
              workspaceTabs: syncedExisting,
              activeTabId: existingTab.id,
              active: existingTab.active,
              activeSampleId: existingTab.sampleId,
              activeHistoryId: existingTab.historyId,
              workspaceNavStack: nav.stack,
              workspaceNavIndex: nav.index,
              navHistoryMode: navMode,
              pendingHistoryRoute: null,
              hasInAppNavigation: hadNav,
            };
          });
          persistWorkspaceSessionSnapshot(get());
          return;
        }
        set({ routeFailure: null, pendingHistoryRoute: null });
        const matchedSnapshotSaved =
          (curState.pendingSavedTabRehydrate?.historyId === decision.historyId
            ? curState.pendingSavedTabRehydrate
            : null) ??
          (() => {
            if (histMatch) return null;
            const snap = readWorkspaceSessionSnapshot();
            const snapTab = snap?.tabs.find(
              (t) =>
                t.kind === "simulation" &&
                t.historyId === decision.historyId &&
                typeof t.savedItemId === "number" &&
                t.savedItemId > 0,
            );
            return snapTab && typeof snapTab.savedItemId === "number"
              ? { savedItemId: snapTab.savedItemId, historyId: decision.historyId }
              : null;
          })();
        if (matchedSnapshotSaved) {
          set({
            view: "workspace",
            routeFailure: null,
            unsupported: null,
            analysisError: null,
            clientFailure: null,
            pendingSavedTabRehydrate: matchedSnapshotSaved,
            navHistoryMode: navMode,
            hasInAppNavigation: hadNav,
          });
          return;
        }
        get().reopenFromHistory(decision.historyId, {
          historyMode: fromPopState ? "none" : (!hadNav ? "replace" : "push"),
        });
        if (get().active === null) {
          set({
            view: "workspace",
            routeFailure: { kind: "unsupported_simulation", requestedPath: pathname },
            navHistoryMode: navMode,
            hasInAppNavigation: hadNav,
          });
          return;
        }
        if (!hadNav) {
          const st = get();
          set({
            hasInAppNavigation: false,
            workspaceNavStack: [
              { view: "home", tabId: null },
              { view: st.view, tabId: st.activeTabId },
            ],
            workspaceNavIndex: 1,
            navHistoryMode: navMode,
          });
        }
        persistWorkspaceSessionSnapshot(get());
        return;
      }
      if (decision.kind === "workspace_root") {
        const curState = get();
        if (curState.active !== null || curState.unsupported !== null || curState.workspaceTabs.length > 0) {
          const stateTabId =
            typeof window !== "undefined"
              ? ((window.history.state as { axoTabId?: string | null; tabId?: string | null } | null)?.axoTabId ??
                 (window.history.state as { axoTabId?: string | null; tabId?: string | null } | null)?.tabId ??
                 null)
              : null;
          const syncedTabs = syncCurrentTabInList(
            curState.workspaceTabs,
            curState.activeTabId,
            curState.active,
            curState.activeSampleId,
            curState.activeHistoryId,
            curState.problemText,
          );
          const targetTab =
            (stateTabId ? syncedTabs.find((t) => t.id === stateTabId) : null) ??
            (curState.activeTabId ? syncedTabs.find((t) => t.id === curState.activeTabId) : null) ??
            syncedTabs[0] ??
            null;
          if (targetTab) {
            set((s) => {
              const prevIdx = s.workspaceNavIndex - 1;
              const nextIdx = s.workspaceNavIndex + 1;
              let matchedIndex = -1;
              if (prevIdx >= 0 && s.workspaceNavStack[prevIdx]?.view === "workspace" && s.workspaceNavStack[prevIdx]?.tabId === targetTab.id) {
                matchedIndex = prevIdx;
              } else if (nextIdx < s.workspaceNavStack.length && s.workspaceNavStack[nextIdx]?.view === "workspace" && s.workspaceNavStack[nextIdx]?.tabId === targetTab.id) {
                matchedIndex = nextIdx;
              }
              const nav =
                matchedIndex >= 0
                  ? { stack: ensureSafeNavRoot(s.workspaceNavStack, s.returnView), index: matchedIndex }
                  : pushWorkspaceNav(
                      s.workspaceNavStack,
                      s.workspaceNavIndex,
                      { view: "workspace", tabId: targetTab.id },
                      s.returnView,
                    );
              if (targetTab.kind === "draft") {
                return {
                  view: "workspace",
                  workspaceTabs: syncedTabs,
                  activeTabId: targetTab.id,
                  problemText: targetTab.draftText ?? s.problemText,
                  workspaceNavStack: nav.stack,
                  workspaceNavIndex: nav.index,
                  routeFailure: null,
                  pendingHistoryRoute: null,
                  navHistoryMode: navMode,
                  hasInAppNavigation: hadNav,
                };
              }
              return {
                view: "workspace",
                workspaceTabs: syncedTabs,
                activeTabId: targetTab.id,
                active: targetTab.active ?? s.active,
                activeSampleId: targetTab.sampleId,
                activeHistoryId: targetTab.historyId,
                workspaceNavStack: nav.stack,
                workspaceNavIndex: nav.index,
                routeFailure: null,
                pendingHistoryRoute: null,
                navHistoryMode: navMode,
                hasInAppNavigation: hadNav,
              };
            });
          } else {
            set({
              view: "workspace",
              routeFailure: null,
              pendingHistoryRoute: null,
              navHistoryMode: navMode,
              hasInAppNavigation: hadNav,
            });
          }
          persistWorkspaceSessionSnapshot(get());
        } else {
          set((s) => ({
            view: "workspace",
            guestEnteredApp: true,
            active: null,
            activeTabId: null,
            activeSampleId: null,
            activeHistoryId: null,
            routeFailure: null,
            pendingHistoryRoute: null,
            navHistoryMode: navMode,
            hasInAppNavigation: hadNav,
            validRouteStack: pushSafeRoute(s.validRouteStack, "workspace"),
          }));
        }
        return;
      }
      const nextView = decision.view;
      if ((nextView === "login" || nextView === "register") && search) {
        const sp = new URLSearchParams(search);
        const rawReturn = sp.get("returnTo") ?? sp.get("next") ?? sp.get("redirect");
        if (rawReturn !== null) {
          const parsedDest = intendedDestinationFromReturnPath(rawReturn);
          if (parsedDest) {
            saveIntendedDestination(parsedDest);
          } else {
            clearIntendedDestination();
          }
        }
      }
      const rawTabParam = nextView === "library" && search ? new URLSearchParams(search).get("tab") : null;
      const requestedLibTab =
        rawTabParam === "saved"
          ? "saved"
          : rawTabParam === "samples" || rawTabParam === "shared"
            ? "samples"
            : null;
      if (!fromPopState && rawTabParam === "shared" && typeof window !== "undefined") {
        try {
          window.history.replaceState(null, "", "/library");
        } catch {
          /* bỏ qua nếu history API bị giới hạn */
        }
      }
      set((s) => {
        const syncedTabs = syncCurrentTabInList(
          s.workspaceTabs,
          s.activeTabId,
          s.active,
          s.activeSampleId,
          s.activeHistoryId,
          s.problemText,
        );
        const navTabId = nextView === "library" ? LIBRARY_TAB_ID : null;
        let nav: { stack: WorkspaceNavEntry[]; index: number };
        if (!hadNav) {
          nav = { stack: [{ view: nextView, tabId: navTabId }], index: 0 };
        } else {
          const prevIdx = s.workspaceNavIndex - 1;
          const nextIdx = s.workspaceNavIndex + 1;
          if (prevIdx >= 0 && s.workspaceNavStack[prevIdx]?.view === nextView) {
            nav = { stack: ensureSafeNavRoot(s.workspaceNavStack, s.returnView), index: prevIdx };
          } else if (nextIdx < s.workspaceNavStack.length && s.workspaceNavStack[nextIdx]?.view === nextView) {
            nav = { stack: ensureSafeNavRoot(s.workspaceNavStack, s.returnView), index: nextIdx };
          } else {
            nav = pushWorkspaceNav(s.workspaceNavStack, s.workspaceNavIndex, { view: nextView, tabId: navTabId }, s.returnView);
          }
        }
        return {
          view: nextView,
          libraryTabOpen: nextView === "library" ? true : s.libraryTabOpen,
          ...(requestedLibTab
            ? { libraryUiState: { ...s.libraryUiState, activeTab: requestedLibTab } }
            : {}),
          guestEnteredApp: pathname === "/app" || pathname === "/home",
          workspaceTabs: syncedTabs,
          routeFailure: null,
          pendingHistoryRoute: null,
          hasInAppNavigation: hadNav,
          navHistoryMode: navMode,
          ...(nextView === "history"
            ? {
                history: historyStore.list(),
                leftRailProblemGroupCollapsed: false,
                leftRailManualCollapsed: false,
              }
            : nextView === "home"
              ? { history: historyStore.list() }
              : {}),
          validRouteStack: pushSafeRoute(s.validRouteStack, nextView),
          workspaceNavStack: nav.stack,
          workspaceNavIndex: nav.index,
        };
      });
      persistWorkspaceSessionSnapshot(get());
    },
    escapeFromError: () => {
      const {
        view,
        returnView,
        validRouteStack,
        hasInAppNavigation,
        routeFailure,
        clientFailure,
        analysisError,
      } = get();
      let target: AppView = "home";
      let nextStack: AppView[] = ["home"];
      if (hasInAppNavigation) {
        const safeCandidates = validRouteStack.filter((v) => SAFE_ESCAPE_VIEWS.has(v));
        const hasOverlayOnSafeView =
          SAFE_ESCAPE_VIEWS.has(view)
          && (routeFailure !== null || clientFailure !== null || analysisError !== null);
        if (hasOverlayOnSafeView) {
          target = view;
          nextStack = safeCandidates.length > 0 ? safeCandidates : pushSafeRoute(["home"], target);
        } else if (view === "workspace" || view === "not_found") {
          target =
            safeCandidates[safeCandidates.length - 1] ??
            (SAFE_ESCAPE_VIEWS.has(returnView) ? returnView : "home");
          nextStack = safeCandidates.length > 0 ? safeCandidates : pushSafeRoute(["home"], target);
        } else if (safeCandidates.length > 1) {
          nextStack = safeCandidates.slice(0, -1);
          target = nextStack[nextStack.length - 1] ?? "home";
        } else {
          target = safeCandidates[0] ?? "home";
          nextStack = pushSafeRoute(["home"], target);
        }
      }
      set({
        view: target,
        active: null,
        activeHistoryId: null,
        unsupported: null,
        analysisError: null,
        clientFailure: null,
        routeFailure: null,
        activeSampleId: null,
        playing: false,
        activeShareId: null,
        sharedViewerStatus: "idle",
        sharedViewerRecord: null,
        sharedViewerError: null,
        validRouteStack: nextStack,
        history: historyStore.list(),
      });
      if (typeof window !== "undefined" && typeof window.history?.replaceState === "function") {
        try {
          window.history.replaceState(
            { axoView: target },
            "",
            canonicalPathForView(target, null),
          );
        } catch {
          /* môi trường sandbox không cho phép replaceState thì giữ state bộ nhớ */
        }
      }
      return target;
    },


    loadEnvelope: (envIn, sampleId, originalInput, recordId, options) => {
      // «Đề bài» = đề người học đã gửi, đóng dấu vào envelope để mọi lối mở lại (Lịch sử, Thư viện, bài giao) mang theo
      // (main 928fb880). Mở bài mẫu TƯỜNG MINH không bao giờ đóng dấu; envelope đã mang đề đóng dấu (vd bài giao) là
      // một lần gửi với đề ấy, không phải bài mẫu.
      const deGui = sampleId ? undefined : (originalInput?.trim() || envIn.problem_statement?.trim() || undefined);
      const env = deGui ? { ...envIn, problem_statement: deGui } : envIn;
      const mod = getSimulation(env.simulation_id);
      if (!mod) {
        set({
          active: null, semanticFocus: null, activeHistoryId: null, unsupported: null, playing: false, view: "home",
          analysisError: `Hệ thống chưa có mô phỏng "${env.simulation_id}".`,
          activeSampleId: null,
        });
        return;
      }
      let result: ConfigResult<unknown>;
      try {
        result = mod.validateEnvelope ? mod.validateEnvelope(env) : mod.validateConfig(env.config);
      } catch {
        result = { ok: false, error: "Dữ liệu không vượt qua kiểm tra an toàn. Hãy phân tích lại đề." };
      }
      if (!result.ok) {
        set({
          active: null, semanticFocus: null, activeHistoryId: null, unsupported: null, playing: false, view: "home",
          analysisError: `Cấu hình mô phỏng không hợp lệ: ${result.error}`,
          activeSampleId: null,
        });
        return;
      }
      // M13: lưới sau cùng — config qua được validateConfig (hai tầng, Task
      // 3/5) nhưng runtime vẫn có thể phát hiện không evaluate được (defense
      // in depth). Store MÙ DOMAIN: bắt Error BẤT KỲ từ mod.init, không
      // import kiểu lỗi domain generic. Ghi lịch sử PHẢI nằm SAU init thành
      // công — cảnh hỏng không được lên sân khấu, cũng không bị ghi lại.
      const statementInput = normalizeStatement(deGui);
      const resolvedSampleId = sampleId ?? null;
      const sampleStatement = sampleId ? (problemTextForSample(sampleId) || null) : null;
      const savedEnvelope = sampleStatement ? { ...env, problem_statement: sampleStatement } : env;
      const legacyMatch =
        statementInput && !(sampleId ? false : Boolean(recordId))
          ? historyStore.list().find(
              (x) =>
                x.id === historyIdOf(savedEnvelope) &&
                normalizeStatement(x.originalInput) === statementInput &&
                sceneDigestOf(x.envelope) === sceneDigestOf(savedEnvelope),
            )
          : undefined;
      const expectedHistoryId =
        options?.skipHistoryRecord && recordId
          ? recordId
          : resolvedSampleId
            ? historyIdOf(savedEnvelope)
            : (recordId ??
                legacyMatch?.id ??
                (statementInput ? submissionIdOf(savedEnvelope, statementInput) : historyIdOf(savedEnvelope)));
      const curState = get();
      const { tabs: effectiveTabs } = resolveEffectiveWorkspaceTabs({
        workspaceTabs: curState.workspaceTabs,
        activeTabId: curState.activeTabId,
        active: curState.active,
        activeSampleId: curState.activeSampleId,
        activeHistoryId: curState.activeHistoryId,
      });
      const existingOpenTab = findMatchingOpenSimulationTab(effectiveTabs, {
        tabId: resolvedSampleId ? `tab-sample-${resolvedSampleId}` : undefined,
        sampleId: resolvedSampleId,
        historyId: expectedHistoryId,
        title: savedEnvelope.title ?? null,
        originalInput: statementInput,
        problemStatement: deGui ?? sampleStatement ?? savedEnvelope.problem_statement ?? null,
        envelope: savedEnvelope,
      });
      if (!options?.forceReplaceExistingTab && existingOpenTab && existingOpenTab.active) {
        hasHydratedWorkspaceSession = true;
        if (recordId) {
          set((s) => {
            if (!(recordId in s.problemProcessingRecords)) return {};
            const nextRecords = { ...s.problemProcessingRecords };
            delete nextRecords[recordId];
            persistProblemProcessingRecords(nextRecords);
            return { problemProcessingRecords: nextRecords };
          });
        }
        if (options?.savedItemId !== undefined || options?.initialStepIndex !== undefined) {
          set((s) => ({
            workspaceTabs: s.workspaceTabs.map((t) =>
              t.id === existingOpenTab.id
                ? {
                    ...t,
                    ...(options?.savedItemId !== undefined ? { savedItemId: options.savedItemId } : {}),
                    ...(options?.initialStepIndex !== undefined
                      ? { initialStepIndex: options.initialStepIndex }
                      : {}),
                  }
                : t,
            ),
          }));
        }
        get().activateWorkspaceTab(existingOpenTab.id);
        if (options?.historyMode) {
          set({ navHistoryMode: options.historyMode, pendingHistoryRoute: null });
        }
        return;
      }

      let initialState: unknown;
      try {
        initialState = mod.init(result.config);
      } catch {
        set({
          active: null, semanticFocus: null, activeHistoryId: null, unsupported: null, playing: false, view: "home",
          analysisError:
            "Mô phỏng này không còn mở được: cấu hình không vượt qua kiểm tra an toàn hiện hành. " +
            "Hãy phân tích lại đề để tạo mô phỏng mới.",
          activeSampleId: null,
        });
        return;
      }
      // M9-UX1: mô phỏng validate + khởi tạo thành công → ghi lịch sử bền.
      // Ngữ cảnh trình bày:
      //  - mở bài mẫu TƯỜNG MINH (`sampleId`) là mở bài mẫu: đề lấy từ danh mục, mọi đề kèm theo bị bỏ qua;
      //  - lần mở không kèm đề giữ trạng thái thiếu đề; chương trình trùng không chứng minh nguồn đề;
      //  - một lần gửi (có đề) trùng chương trình với bài mẫu vẫn là lần gửi: khoá bản ghi, URL, snapshot UI và đề
      //    là của chính nó (`historyStore.record` khoá theo `submissionIdOf`).
      // Mở bài mẫu tường minh không bao giờ ghi vào bản ghi lần học được truyền kèm.
      const normalizedSkipTitle = normalizeCylinderEnvelopeTitle(
        savedEnvelope.title,
        ((savedEnvelope as { scene3d?: unknown }).scene3d as Parameters<typeof normalizeCylinderEnvelopeTitle>[1]) ?? null,
        statementInput ?? savedEnvelope.problem_statement,
      );
      const item = options?.skipHistoryRecord
        ? {
            id: expectedHistoryId,
            title: normalizedSkipTitle.trim() || "Mô phỏng 3D",
          }
        : historyStore.record(savedEnvelope, statementInput, sampleId ? undefined : recordId);
      if (!options?.skipHistoryRecord) {
        const srvVer = getEnvelopeServerVersions(env) ?? (resolvedSampleId ? null : getCachedServerRuntimeVersions());
        if (historyStore.updateInPlace && (srvVer || resolvedSampleId)) {
          historyStore.updateInPlace(item.id, {
            ...(resolvedSampleId ? { sampleId: resolvedSampleId } : {}),
            ...(srvVer
              ? {
                  cacheVersion: srvVer.cacheVersion,
                  policyVersion: srvVer.policyVersion,
                }
              : {}),
            refreshEligible: false,
          });
        }
        if (useAuthStore.getState().user !== null) {
          const hasScene3d = Boolean((env as { scene3d?: unknown }).scene3d);
          const stepCount = hasScene3d ? 0 : (mod.timeline ? mod.timeline.stepCount(initialState) : 0);
          void upsertServerHistory(item as HistoryItem, {
            sampleId: resolvedSampleId,
            stepCount,
            cacheVersion: srvVer?.cacheVersion ?? undefined,
            policyVersion: srvVer?.policyVersion ?? undefined,
          });
        }
      }
      const resolvedTitle = item.title?.trim() || env.title?.trim() || "Mô phỏng 3D";
      const activeEnv =
        resolvedTitle !== env.title ? { ...env, title: resolvedTitle } : env;
      const nextActive: ActiveSimulation = {
        moduleId: mod.id,
        envelope: activeEnv,
        config: result.config,
        state: initialState,
        problemStatement: deGui ?? null,
      };
      const prevView = get().view;
      const nextReturnView =
        prevView === "workspace" || prevView === "not_found" ? get().returnView : prevView;
      const safeReturnView: AppView = SAFE_ESCAPE_VIEWS.has(nextReturnView) ? nextReturnView : "home";
      const simTabId = resolvedSampleId
        ? `tab-sample-${resolvedSampleId}`
        : `tab-hist-${item.id}`;
      const tabTitle = resolvedTitle;
      const newSimTab: WorkspaceTabItem = {
        id: simTabId,
        problemId: resolvedSampleId ?? item.id,
        sessionId: item.id,
        kind: "simulation",
        title: tabTitle,
        active: nextActive,
        sampleId: resolvedSampleId,
        historyId: item.id,
        ...(typeof options?.savedItemId === "number" &&
        Number.isInteger(options.savedItemId) &&
        options.savedItemId > 0
          ? { savedItemId: options.savedItemId }
          : {}),
        ...(typeof options?.initialStepIndex === "number" &&
        Number.isInteger(options.initialStepIndex) &&
        options.initialStepIndex >= 0
          ? { initialStepIndex: options.initialStepIndex }
          : {}),
      };
      hasHydratedWorkspaceSession = true;
      set((s) => {
        const baseTabs = syncCurrentTabInList(
          s.workspaceTabs,
          s.activeTabId,
          s.active,
          s.activeSampleId,
          s.activeHistoryId,
          s.problemText,
        );
        const isReplacingActiveDraft =
          s.view === "workspace" && s.activeTabId === "tab-draft-new";
        let nextTabs: WorkspaceTabItem[];
        if (baseTabs.some((t) => t.id === simTabId)) {
          nextTabs = (
            isReplacingActiveDraft
              ? baseTabs.filter((t) => t.id !== "tab-draft-new")
              : baseTabs
          ).map((t) => (t.id === simTabId ? newSimTab : t));
        } else if (isReplacingActiveDraft && baseTabs.some((t) => t.id === "tab-draft-new")) {
          nextTabs = baseTabs.map((t) => (t.id === "tab-draft-new" ? newSimTab : t));
        } else {
          nextTabs = [...baseTabs, newSimTab];
        }
        const cleanedStack = isReplacingActiveDraft
          ? s.workspaceNavStack.map((entry) =>
              entry.tabId === "tab-draft-new" ? { ...entry, tabId: simTabId } : entry,
            )
          : s.workspaceNavStack;
        const navBefore =
          s.view !== "workspace" && SAFE_ESCAPE_VIEWS.has(s.view)
            ? pushWorkspaceNav(
                cleanedStack,
                s.workspaceNavIndex,
                { view: s.view, tabId: s.view === "library" ? LIBRARY_TAB_ID : null },
                safeReturnView,
              )
            : { stack: ensureSafeNavRoot(cleanedStack, safeReturnView), index: s.workspaceNavIndex };
        const navNext = pushWorkspaceNav(navBefore.stack, navBefore.index, {
          view: "workspace",
          tabId: simTabId,
        }, safeReturnView);
        const nextRecords = { ...s.problemProcessingRecords };
        if (recordId) delete nextRecords[recordId];
        delete nextRecords[item.id];
        if (statementInput) {
          for (const [recKey, recVal] of Object.entries(nextRecords)) {
            if (
              recVal.status === "needs_attention" &&
              normalizeStatement(recVal.problemStatement) === statementInput
            ) {
              delete nextRecords[recKey];
            }
          }
        }
        persistProblemProcessingRecords(nextRecords);
        return {
          active: nextActive,
          workspaceTabs: nextTabs,
          activeTabId: simTabId,
          workspaceNavStack: navNext.stack,
          workspaceNavIndex: navNext.index,
          navHistoryMode: options?.historyMode ?? "push",
          problemProcessingRecords: nextRecords,
          unsupported: null,
          analysisError: null,
          clientFailure: null,
          routeFailure: null,
          pendingSavedTabRehydrate: null,
          pendingHistoryRoute: null,
          activeSampleId: resolvedSampleId,
          playing: false,
          /* W4B-2Z: mô phỏng MỚI luôn mở ở chế độ Quan sát — cờ chế độ không được
             rò từ bài trước sang bài sau (với một phiên thì khó thấy, với nhiều
             phiên thì thành sai lệch đo được).
             W4B-3A — cùng lý do, cùng một dòng, nay chỉ còn một chế độ. */
          exploreOpen: false,
          // Giữ tương thích cho mô phỏng phi hình học; hình học không gian (`Scene3D`) mặc định mở mô phỏng 3D chính trong workspace.
          visualMode: "2d",
          view: "workspace",
          // Đổi bài ngay trong xưởng không phải "trang trước" — giữ đích quay lại cũ.
          returnView: safeReturnView,
          hasInAppNavigation: true,
          validRouteStack: pushSafeRoute(s.validRouteStack, safeReturnView),
          history: options?.skipHistoryRecord ? s.history : historyStore.list(),
          activeHistoryId: item.id,
        };
      });
      persistWorkspaceSessionSnapshot(get());
    },

    roiXuong: () => {
      const ve = SAFE_ESCAPE_VIEWS.has(get().returnView) ? get().returnView : "home";
      get().goHome();
      get().setView(ve);
    },

    /* W4B-2Z §26 — về Home KHÔNG đóng phiên nào: chụp bản làm việc lại trước
       khi rời đi, nếu không quay lại phiên sẽ mất chỗ đang dở. */
    goHome: () => {
      set((s) => {
        const syncedTabs = syncCurrentTabInList(
          s.workspaceTabs,
          s.activeTabId,
          s.active,
          s.activeSampleId,
          s.activeHistoryId,
          s.problemText,
        );
        const nav = pushWorkspaceNav(s.workspaceNavStack, s.workspaceNavIndex, {
          view: "home",
          tabId: null,
        }, "home");
        return {
          view: "home",
          active: null,
          workspaceTabs: syncedTabs,
          workspaceNavStack: nav.stack,
          workspaceNavIndex: nav.index,
          navHistoryMode: "push",
          activeHistoryId: null,
          unsupported: null,
          analysisError: null,
          clientFailure: null,
          routeFailure: null,
          activeSampleId: null,
          playing: false,
          loadingSampleId: null,
          sampleLoadError: null,
          hasInAppNavigation: true,
          validRouteStack: pushSafeRoute(s.validRouteStack, "home"),
          history: historyStore.list(),
        };
      });
      persistWorkspaceSessionSnapshot(get());
    },

    openHistory: () => {
      const canonicalTargetPath = useAuthStore.getState().user !== null ? "/" : "/app";
      set((s) => {
        const syncedTabs = syncCurrentTabInList(
          s.workspaceTabs,
          s.activeTabId,
          s.active,
          s.activeSampleId,
          s.activeHistoryId,
          s.problemText,
        );
        const nav = pushWorkspaceNav(
          s.workspaceNavStack,
          s.workspaceNavIndex,
          {
            view: "home",
            tabId: null,
          },
          "home",
        );
        return {
          view: "home",
          guestEnteredApp: true,
          workspaceTabs: syncedTabs,
          workspaceNavStack: nav.stack,
          workspaceNavIndex: nav.index,
          navHistoryMode: "replace",
          routeFailure: null,
          unsupported: null,
          analysisError: null,
          clientFailure: null,
          hasInAppNavigation: true,
          validRouteStack: pushSafeRoute(s.validRouteStack, "home"),
          history: historyStore.list(),
        };
      });
      persistWorkspaceSessionSnapshot(get());
      if (typeof window !== "undefined" && typeof window.history?.replaceState === "function") {
        try {
          window.history.replaceState({ axoView: "home", sampleId: null }, "", canonicalTargetPath);
        } catch {
          /* bỏ qua nếu môi trường kiểm thử chặn replaceState */
        }
      }
    },

    openSampleById: async (sampleIdOrToken, opts) => {
      const meta = resolveSampleMetaByRouteToken(sampleIdOrToken);
      if (!meta) return false;
      shareLoadSeq += 1;
      const targetHistoryMode = opts?.historyMode ?? (opts?.replaceHistory ? "replace" : "push");
      const cached = getCachedSampleEntry(meta.id);
      if (cached) {
        sampleLoadSeq += 1;
        set({ loadingSampleId: null, sampleLoadError: null, routeFailure: null, pendingHistoryRoute: null });
        get().loadEnvelope(cached.envelope, cached.id, undefined, undefined, {
          historyMode: targetHistoryMode,
        });
        return get().active !== null;
      }

      const reqSeq = ++sampleLoadSeq;
      const hadActive = get().active !== null || get().workspaceTabs.length > 0;
      const viewBeforeLoad = get().view;
      const preservedOriginView: AppView = SAFE_ESCAPE_VIEWS.has(viewBeforeLoad)
        ? viewBeforeLoad
        : get().returnView;
      set((s) => ({
        view: "workspace",
        returnView: preservedOriginView,
        active: null,
        activeSampleId: meta.id,
        loadingSampleId: meta.id,
        sampleLoadError: null,
        routeFailure: null,
        pendingHistoryRoute: null,
        unsupported: null,
        analysisError: null,
        clientFailure: null,
        pendingSavedTabRehydrate: null,
        playing: false,
        hasInAppNavigation: opts?.replaceHistory === undefined ? s.hasInAppNavigation : !opts.replaceHistory,
        navHistoryMode: targetHistoryMode,
      }));

      const task = (async (): Promise<boolean> => {
        try {
          const loaded = await loadSampleById(meta.id);
          if (reqSeq !== sampleLoadSeq) return false;
          const live = get();
          if (live.view !== "workspace" || live.loadingSampleId !== meta.id) return false;
          if (!loaded) {
            set({
              loadingSampleId: null,
              sampleLoadError: "Không tìm thấy dữ liệu bài mẫu.",
              routeFailure: {
                kind: "unsupported_simulation",
                requestedPath: opts?.requestedPath ?? `/simulation/${meta.slug}`,
              },
            });
            return false;
          }
          set({ loadingSampleId: null, sampleLoadError: null, routeFailure: null });
          get().loadEnvelope(loaded.envelope, loaded.id, undefined, undefined, {
            historyMode: targetHistoryMode,
          });
          if (get().active === null && get().unsupported === null) {
            set({
              view: "workspace",
              routeFailure: {
                kind: "unsupported_simulation",
                requestedPath: opts?.requestedPath ?? `/simulation/${meta.slug}`,
              },
            });
            return false;
          }
          if (opts?.replaceHistory && !hadActive) {
            const st = get();
            set({
              hasInAppNavigation: false,
              workspaceNavStack: [
                { view: "home", tabId: null },
                { view: st.view, tabId: st.activeTabId },
              ],
              workspaceNavIndex: 1,
              navHistoryMode: targetHistoryMode,
            });
          }
          persistWorkspaceSessionSnapshot(get());
          return get().active !== null;
        } catch (err) {
          if (reqSeq !== sampleLoadSeq) return false;
          const live = get();
          if (live.view !== "workspace" || live.loadingSampleId !== meta.id) return false;
          set({
            loadingSampleId: null,
            sampleLoadError:
              err instanceof Error ? err.message : "Không tải được dữ liệu bài mẫu.",
            routeFailure: {
              kind: "network_failure",
              requestedPath: opts?.requestedPath ?? `/simulation/${meta.slug}`,
            },
          });
          return false;
        } finally {
          if (reqSeq === sampleLoadSeq) {
            pendingSampleLoadPromise = null;
          }
        }
      })();
      pendingSampleLoadPromise = task;
      return task;
    },

    waitForPendingSampleLoad: async () => {
      if (pendingSampleLoadPromise) {
        await pendingSampleLoadPromise;
      }
    },

    openLibrary: () => {
      sampleLoadSeq += 1;
      hasHydratedWorkspaceSession = true;
      set((s) => {
        const syncedTabs = syncCurrentTabInList(
          s.workspaceTabs,
          s.activeTabId,
          s.active,
          s.activeSampleId,
          s.activeHistoryId,
          s.problemText,
        );
        const nav = pushWorkspaceNav(s.workspaceNavStack, s.workspaceNavIndex, {
          view: "library",
          tabId: LIBRARY_TAB_ID,
        }, "library");
        return {
          view: "library",
          libraryTabOpen: true,
          workspaceTabs: syncedTabs,
          workspaceNavStack: nav.stack,
          workspaceNavIndex: nav.index,
          navHistoryMode: "push",
          routeFailure: null,
          unsupported: null,
          analysisError: null,
          clientFailure: null,
          playing: false,
          loadingSampleId: null,
          sampleLoadError: null,
          hasInAppNavigation: true,
          validRouteStack: pushSafeRoute(s.validRouteStack, "library"),
        };
      });
      persistWorkspaceSessionSnapshot(get());
    },

    setLibraryUiState: (patch) => {
      set((s) => {
        const next: LibraryUiState = {
          search: patch.search !== undefined ? patch.search : s.libraryUiState.search,
          category: patch.category !== undefined ? patch.category : s.libraryUiState.category,
          scrollTop:
            patch.scrollTop !== undefined
              ? Math.max(0, Number(patch.scrollTop) || 0)
              : s.libraryUiState.scrollTop,
          activeTab:
            patch.activeTab === "samples" ||
            patch.activeTab === "saved" ||
            patch.activeTab === "shared"
              ? patch.activeTab
              : s.libraryUiState.activeTab,
        };
        if (
          next.search === s.libraryUiState.search &&
          next.category === s.libraryUiState.category &&
          next.scrollTop === s.libraryUiState.scrollTop &&
          next.activeTab === s.libraryUiState.activeTab
        ) {
          return s;
        }
        return { libraryUiState: next };
      });
      persistWorkspaceSessionSnapshot(get());
    },

    openLanding: () => {
      sampleLoadSeq += 1;
      set((s) => {
        const syncedTabs = syncCurrentTabInList(
          s.workspaceTabs,
          s.activeTabId,
          s.active,
          s.activeSampleId,
          s.activeHistoryId,
          s.problemText,
        );
        const nav = pushWorkspaceNav(
          s.workspaceNavStack,
          s.workspaceNavIndex,
          {
            view: "landing",
            tabId: null,
          },
          "landing",
        );
        return {
          view: "landing",
          workspaceTabs: syncedTabs,
          workspaceNavStack: nav.stack,
          workspaceNavIndex: nav.index,
          navHistoryMode: "push",
          routeFailure: null,
          playing: false,
          loadingSampleId: null,
          sampleLoadError: null,
          hasInAppNavigation: true,
          validRouteStack: pushSafeRoute(s.validRouteStack, "landing"),
        };
      });
    },

    /* M18 — điều hướng mức ứng dụng. Đổi mặt trình bày KHÔNG đụng `active`:
       rời sang "Lớp của em" rồi quay lại phải thấy đúng mô phỏng đang dở. */
    setView: (view) => {
      if (view === "library") {
        get().openLibrary();
        return;
      }
      if (view !== "workspace") {
        sampleLoadSeq += 1;
      }
      set((s) => {
        const syncedTabs = syncCurrentTabInList(
          s.workspaceTabs,
          s.activeTabId,
          s.active,
          s.activeSampleId,
          s.activeHistoryId,
          s.problemText,
        );
        const targetTab =
          view === "workspace"
            ? ((s.activeTabId ? syncedTabs.find((t) => t.id === s.activeTabId) : undefined) ??
               syncedTabs.find((t) => t.kind === "simulation" && t.active !== null) ??
               null)
            : null;
        const resolvedTabId = targetTab?.id ?? s.activeTabId;
        const restoredActive =
          view === "workspace" && !s.active && targetTab?.kind === "simulation"
            ? (targetTab.active ?? s.active)
            : s.active;
        const restoredSampleId =
          view === "workspace" && !s.active && targetTab?.kind === "simulation"
            ? targetTab.sampleId
            : s.activeSampleId;
        const restoredHistoryId =
          view === "workspace" && !s.active && targetTab?.kind === "simulation"
            ? targetTab.historyId
            : s.activeHistoryId;
        const nav =
          view === "not_found"
            ? { stack: s.workspaceNavStack, index: s.workspaceNavIndex }
            : pushWorkspaceNav(s.workspaceNavStack, s.workspaceNavIndex, {
                view,
                tabId: view === "workspace" ? resolvedTabId : null,
              }, SAFE_ESCAPE_VIEWS.has(view) ? view : s.returnView);
        return {
          view,
          workspaceTabs: syncedTabs,
          activeTabId: view === "workspace" ? resolvedTabId : s.activeTabId,
          ...(view === "workspace"
            ? {
                active: restoredActive,
                activeSampleId: restoredSampleId,
                activeHistoryId: restoredHistoryId,
              }
            : {}),
          workspaceNavStack: nav.stack,
          workspaceNavIndex: nav.index,
          navHistoryMode: "push",
          routeFailure: view === "not_found" ? s.routeFailure : null,
          ...(view !== "workspace" ? { loadingSampleId: null, sampleLoadError: null } : {}),
          hasInAppNavigation: view === "not_found" ? s.hasInAppNavigation : true,
          validRouteStack: pushSafeRoute(s.validRouteStack, view),
          ...(view === "history"
            ? {
                history: historyStore.list(),
                leftRailProblemGroupCollapsed: false,
                leftRailManualCollapsed: false,
              }
            : view === "home"
              ? { history: historyStore.list() }
              : {}),
        };
      });
      persistWorkspaceSessionSnapshot(get());
    },
    setSemanticFocus: (f) => set({ semanticFocus: f }),

    reopenFromHistory: (id, opts) => {
      const item = historyStore.list().find((x) => x.id === id);
      if (!item) return;
      const savedCursor = item.lastCursor;
      const isTeacherProtected = item.protectedReason === "TEACHER_STEP_EDITS";
      const canonicalSampleId = isTeacherProtected
        ? null
        : resolveCanonicalPublicSampleIdForHistoryItem(item);
      // History opens its own saved statement; matching catalog geometry cannot recover missing original wording.
      // Bản ghi là bài mẫu khi mang bằng chứng rõ (`sampleId`, khoá biên dịch bài mẫu, hoặc bản sao mẫu cũ khớp đề gốc).
      const matchedSampleMeta = item.originalInput ? undefined : sampleMetaByHistoryId(item.id);
      const sampleId =
        canonicalSampleId ??
        (matchedSampleMeta && matchedSampleMeta.problemText === item.envelope.problem_statement
          ? matchedSampleMeta.id
          : undefined);

      // Nếu là bản sao lịch sử của bài mẫu thư viện và bản chuẩn hiện hành đã sẵn trong bộ nhớ,
      // đối chiếu đồng bộ ngay trước khi dựng để tuyệt đối không nháy bản cũ (vd bản 6 bước cũ có HC).
      let effectiveEnvelope = item.envelope;
      let effectiveCursor = savedCursor;
      let upgradedSampleSync = false;
      if (canonicalSampleId && !isTeacherProtected) {
        const cachedCanonical = getCachedSampleEnvelope(canonicalSampleId);
        if (cachedCanonical && sceneDigestOf(cachedCanonical) !== sceneDigestOf(item.envelope)) {
          const canonicalMeta = sampleMetaById(canonicalSampleId);
          const stampedCanonical: SimulationEnvelope =
            canonicalMeta?.problemText && !cachedCanonical.problem_statement
              ? { ...cachedCanonical, problem_statement: canonicalMeta.problemText }
              : cachedCanonical;
          const stepTotal = countEnvelopeSceneSteps(stampedCanonical);
          effectiveCursor =
            savedCursor !== null && stepTotal > 0
              ? Math.min(Math.max(0, savedCursor), stepTotal - 1)
              : savedCursor;
          const canonicalDigestSync = sceneDigestOf(stampedCanonical);
          const srvVerSync = getCachedServerRuntimeVersions();
          const updated = historyStore.updateInPlace?.(item.id, {
            envelope: stampedCanonical,
            title: item.customTitle || stampedCanonical.title || item.title,
            simulationId: stampedCanonical.simulation_id,
            sampleId: canonicalSampleId,
            lastCursor: effectiveCursor,
            ...(srvVerSync?.cacheVersion ? { cacheVersion: srvVerSync.cacheVersion } : { cacheVersion: null }),
            policyVersion: canonicalDigestSync ? `sample:${canonicalSampleId}:${canonicalDigestSync}` : null,
            refreshEligible: false,
            protectedReason: null,
          });
          effectiveEnvelope = updated?.envelope ?? stampedCanonical;
          upgradedSampleSync = true;
          set({ history: historyStore.list() });
        }
      }

      const curState = get();
      const { tabs: effectiveTabs } = resolveEffectiveWorkspaceTabs({
        workspaceTabs: curState.workspaceTabs,
        activeTabId: curState.activeTabId,
        active: curState.active,
        activeSampleId: curState.activeSampleId,
        activeHistoryId: curState.activeHistoryId,
      });
      const existingTab = findMatchingOpenSimulationTab(effectiveTabs, {
        tabId: sampleId ? `tab-sample-${sampleId}` : `tab-hist-${item.id}`,
        sampleId: sampleId ?? null,
        historyId: item.id,
        title: item.title,
        originalInput: item.originalInput,
        problemStatement: effectiveEnvelope.problem_statement ?? null,
        envelope: effectiveEnvelope,
      });
      const existingTabMatchesEnvelope = Boolean(
        existingTab?.active &&
        !upgradedSampleSync &&
        sceneDigestOf(existingTab.active.envelope) === sceneDigestOf(effectiveEnvelope),
      );
      if (existingTab && existingTab.active && existingTabMatchesEnvelope) {
        const mod = getSimulation(effectiveEnvelope.simulation_id);
        let validatedOk = Boolean(mod);
        if (mod) {
          try {
            const check = mod.validateEnvelope
              ? mod.validateEnvelope(effectiveEnvelope)
              : mod.validateConfig(effectiveEnvelope.config);
            validatedOk = check.ok;
          } catch {
            validatedOk = false;
          }
        }
        if (validatedOk) {
          hasHydratedWorkspaceSession = true;
          get().activateWorkspaceTab(existingTab.id);
          if (opts?.historyMode) {
            set({ navHistoryMode: opts.historyMode, pendingHistoryRoute: null });
          }
          if (item.visualMode && get().visualMode !== item.visualMode) {
            get().setVisualMode(item.visualMode);
          }
          void reconcileHistoryItemInBackground(item.id);
          return;
        }
      }
      // Envelope đã validate + engine tất định → 0 gọi AI, không đi pipeline.
      // Mở lại = cùng bản ghi lịch sử đang có (`skipHistoryRecord: true`): tuyệt đối không tạo thêm
      // bản sao trùng lặp dưới một `historyIdOf` khác ngay cả khi bản mẫu chuẩn chưa nằm sẵn trong RAM.
      get().loadEnvelope(effectiveEnvelope, sampleId, item.originalInput ?? undefined, item.id, {
        historyMode: opts?.historyMode,
        skipHistoryRecord: true,
        ...(upgradedSampleSync ? { forceReplaceExistingTab: true } : {}),
      });
      if (get().active) {
        if (effectiveCursor !== null) {
          get().goToStep(effectiveCursor);
          const hasScene3d = Boolean(
            (effectiveEnvelope as { scene3d?: unknown }).scene3d ||
            (recoverCachedCatalogScene3D(effectiveEnvelope) as { scene3d?: unknown })?.scene3d,
          );
          if (hasScene3d) {
            historyStore.touch(item.id, { lastCursor: effectiveCursor });
            set({ history: historyStore.list() });
          } else {
            void recoverCatalogScene3DAsync(effectiveEnvelope)
              .then((recovered) => {
                if ((recovered as { scene3d?: unknown }).scene3d) {
                  historyStore.touch(item.id, { lastCursor: effectiveCursor });
                  const cur = get();
                  if (cur.active?.envelope === effectiveEnvelope && cur.activeHistoryId === item.id) {
                    get().loadEnvelope(recovered, sampleId, item.originalInput ?? undefined, item.id, {
                      historyMode: "replace",
                      skipHistoryRecord: true,
                      forceReplaceExistingTab: true,
                    });
                    get().goToStep(effectiveCursor);
                  } else {
                    set({ history: historyStore.list() });
                  }
                }
              })
              .catch(() => {});
          }
        } else {
          historyStore.touch(item.id, {});
          set({ history: historyStore.list() });
        }
        if (item.visualMode) get().setVisualMode(item.visualMode);
      }
      // Làm mới lười an toàn thống nhất cho cả bài mẫu thư viện, bài live đăng nhập và lịch sử cục bộ khách.
      void reconcileHistoryItemInBackground(item.id);
    },

    removeHistoryItem: (id) => {
      const curState = get();
      const { tabs: effectiveTabs } = resolveEffectiveWorkspaceTabs({
        workspaceTabs: curState.workspaceTabs,
        activeTabId: curState.activeTabId,
        active: curState.active,
        activeSampleId: curState.activeSampleId,
        activeHistoryId: curState.activeHistoryId,
      });
      const matchingTabs = effectiveTabs.filter((t) => {
        if (t.id === id || t.historyId === id) return true;
        if (t.kind === "simulation" && t.active) {
          return historyIdOf(t.active.envelope) === id;
        }
        return false;
      });
      for (const tab of matchingTabs) {
        get().closeWorkspaceTab(tab.id);
      }
      historyStore.remove(id);
      set((s) => {
        const nextRecords = { ...s.problemProcessingRecords };
        delete nextRecords[id];
        persistProblemProcessingRecords(nextRecords);
        return {
          history: historyStore.list(),
          problemProcessingRecords: nextRecords,
        };
      });
      if (useAuthStore.getState().user !== null) {
        void deleteServerHistoryItem(id);
      }
    },

    loadUnsupported: (u, attemptId, statement) =>
      set((s) => {
        const activeInProgress = Object.values(s.problemProcessingRecords).find(
          (r) => r.status === "in_progress",
        );
        const targetId =
          attemptId ?? activeInProgress?.canonicalId ?? "attempt-unsupported-latest";
        const prev = s.problemProcessingRecords[targetId];
        const meta = historyStore.getMeta(targetId);
        const stmt = (
          statement ??
          prev?.problemStatement ??
          s.problemText ??
          ""
        ).trim();
        const now = Date.now();
        const resolvedTitle = stripStatusPrefixesFromTitle(
          meta?.customTitle?.trim() ||
            prev?.title?.trim() ||
            deriveProblemAttemptTitle(stmt, "Bài toán cần chú ý"),
        );
        const nextRecords: Record<string, ProblemProcessingRecord> = {
          ...s.problemProcessingRecords,
          [targetId]: {
            canonicalId: targetId,
            title: resolvedTitle,
            problemStatement: stmt,
            status: "needs_attention",
            reasonCode: u.error_code ?? u.failure_category ?? "UNSUPPORTED",
            reasonMessage: u.learner_reason ?? u.clarification?.question ?? u.reason ?? null,
            interruptedByReload: false,
            failureKind: "PROBLEM_ERROR",
            unsupported: u,
            clientFailure: null,
            analysisError: null,
            createdAt: prev?.createdAt ?? now,
            updatedAt: now,
          },
        };
        persistProblemProcessingRecords(nextRecords);
        return {
          view: "home",
          active: null,
          semanticFocus: null,
          activeHistoryId: null,
          unsupported: u,
          analysisError: null,
          activeSampleId: null,
          playing: false,
          problemProcessingRecords: nextRecords,
          hasInAppNavigation: true,
          validRouteStack: pushSafeRoute(s.validRouteStack, "home"),
        };
      }),

    clearUnsupported: () => set({ unsupported: null }),

    dispatch: (action) => {
      const { active } = get();
      if (!active) return;
      const mod = getSimulation(active.moduleId);
      if (!mod) return;
      const next = mod.apply(active.state, action);
      if (next !== active.state) set({ active: { ...active, state: next } });
    },

    goToStep: (step) => withTimeline((tl, s) => tl.goToStep(s, step)),

    nextStep: () =>
      withTimeline((tl, s) => {
        const cur = tl.currentStep(s);
        if (cur >= tl.stepCount(s) - 1) {
          set({ playing: false });
          return s;
        }
        return tl.goToStep(s, cur + 1);
      }),

    prevStep: () => {
      set({ playing: false });
      withTimeline((tl, s) => tl.goToStep(s, tl.currentStep(s) - 1));
    },

    toStart: () => {
      set({ playing: false });
      withTimeline((tl, s) => tl.goToStep(s, 0));
    },

    toEnd: () => {
      set({ playing: false });
      withTimeline((tl, s) => tl.goToStep(s, tl.stepCount(s) - 1));
    },

    resetSim: () => {
      const { active } = get();
      if (!active) return;
      const mod = getSimulation(active.moduleId);
      if (!mod) return;
      // Đặt lại = về Quan sát: Khám phá là chế độ học sinh chủ động vào, nên
      // dựng lại mô hình thì nó đóng theo.
      set({
        active: { ...active, state: mod.init(active.config) },
        playing: false, exploreOpen: false,
      });
    },

    replaceSimulation: (config, state) => {
      const { active } = get();
      if (!active) return;
      set({
        active: {
          ...active,
          config,
          state,
          envelope: { ...active.envelope, config },
        },
        playing: false,
      });
    },

    setPlaying: (v) => set({ playing: v }),
    setSpeedMs: (ms) => set({ speedMs: ms }),
    toggleRight: () => set({ rightOpen: !get().rightOpen }),
    setAiOpen: (v) => set({ aiOpen: v }),
    setExploreOpen: (v) => set({ exploreOpen: v }),

    accountModalOpen: false,
    accountModalTab: "profile",
    openAccountModal: (tab = "profile") =>
      set({ accountModalOpen: true, accountModalTab: tab }),
    closeAccountModal: () => set({ accountModalOpen: false }),
    authResetEmail: "",
    setAuthResetEmail: (email) => set({ authResetEmail: email }),

    // M8: CHỈ đổi trường trình bày. Không đụng active (engine state/cursor giữ
    // nguyên khối), không rebuild, không gọi mạng.
    setVisualMode: (mode) => {
      set({ visualMode: mode });
      // M9-UX1: visual mode là tiến độ trình bày an toàn → ghi vào lịch sử.
      const id = get().activeHistoryId;
      if (id) {
        historyStore.touch(id, { visualMode: mode });
        if (useAuthStore.getState().user !== null) {
          void touchServerHistory(id, { visualMode: mode });
        }
      }
    },

    openDraftWorkspaceTab: () => {
      hasHydratedWorkspaceSession = true;
      set((s) => {
        const baseTabs = syncCurrentTabInList(
          s.workspaceTabs,
          s.activeTabId,
          s.active,
          s.activeSampleId,
          s.activeHistoryId,
          s.problemText,
        );
        const draftId = "tab-draft-new";
        const existingDraft = baseTabs.find((t) => t.id === draftId);
        const savedDraft = historyStore.readDraftText();
        const candidateText =
          s.active?.problemStatement &&
          s.problemText.trim() === s.active.problemStatement.trim()
            ? ""
            : s.problemText;
        const initialDraftText =
          candidateText.trim().length > 0 ? candidateText : savedDraft;
        const nextTabs: WorkspaceTabItem[] = existingDraft
          ? baseTabs
          : [
              ...baseTabs,
              {
                id: draftId,
                problemId: null,
                sessionId: draftId,
                kind: "draft",
                title: "Bài toán mới",
                active: null,
                sampleId: null,
                historyId: null,
                draftText: initialDraftText,
              },
            ];
        const nav = pushWorkspaceNav(s.workspaceNavStack, s.workspaceNavIndex, {
          view: "workspace",
          tabId: draftId,
        }, s.returnView);
        return {
          view: "workspace",
          workspaceTabs: nextTabs,
          activeTabId: draftId,
          active: null,
          activeSampleId: null,
          activeHistoryId: null,
          workspaceNavStack: nav.stack,
          workspaceNavIndex: nav.index,
          navHistoryMode: "push",
          problemText: existingDraft ? (existingDraft.draftText ?? "") : initialDraftText,
          analysisError: null,
          clientFailure: null,
          unsupported: null,
          playing: false,
          loadingSampleId: null,
          sampleLoadError: null,
          hasInAppNavigation: true,
          history: historyStore.list(),
        };
      });
      persistWorkspaceSessionSnapshot(get());
    },

    activateWorkspaceTab: (tabId) => {
      if (tabId === LIBRARY_TAB_ID) {
        get().openLibrary();
        return;
      }
      hasHydratedWorkspaceSession = true;
      set((s) => {
        const baseTabs = syncCurrentTabInList(
          s.workspaceTabs,
          s.activeTabId,
          s.active,
          s.activeSampleId,
          s.activeHistoryId,
          s.problemText,
        );
        const target = baseTabs.find((t) => t.id === tabId);
        if (!target) return {};
        if (target.kind === "simulation" && !target.active) return {};
        const nav = pushWorkspaceNav(s.workspaceNavStack, s.workspaceNavIndex, {
          view: "workspace",
          tabId: target.id,
        }, s.returnView);
        if (target.kind === "draft") {
          return {
            view: "workspace",
            workspaceTabs: baseTabs,
            activeTabId: target.id,
            active: null,
            activeSampleId: null,
            activeHistoryId: null,
            workspaceNavStack: nav.stack,
            workspaceNavIndex: nav.index,
            navHistoryMode: "push",
            problemText: target.draftText ?? "",
            unsupported: null,
            analysisError: null,
            clientFailure: null,
            playing: false,
            hasInAppNavigation: true,
          };
        }
        return {
          view: "workspace",
          workspaceTabs: baseTabs,
          activeTabId: target.id,
          workspaceNavStack: nav.stack,
          workspaceNavIndex: nav.index,
          navHistoryMode: "push",
          active: target.active,
          activeSampleId: target.sampleId,
          activeHistoryId: target.historyId,
          unsupported: null,
          analysisError: null,
          clientFailure: null,
          playing: false,
          loadingSampleId: null,
          sampleLoadError: null,
          hasInAppNavigation: true,
        };
      });
      persistWorkspaceSessionSnapshot(get());
    },

    closeWorkspaceTab: (tabId) => {
      if (tabId === LIBRARY_TAB_ID) {
        let didClose = false;
        set((s) => {
          if (!s.libraryTabOpen && s.view !== "library") return {};
          didClose = true;
          const baseTabs = syncCurrentTabInList(
            s.workspaceTabs,
            s.activeTabId,
            s.active,
            s.activeSampleId,
            s.activeHistoryId,
            s.problemText,
          );
          const safeReturnView: AppView = s.returnView === "library" ? "home" : s.returnView;
          const prunedLibNav = pruneViewFromNavStack(
            s.workspaceNavStack,
            s.workspaceNavIndex,
            "library",
            safeReturnView,
          );

          if (s.view === "workspace" && baseTabs.length > 0) {
            return {
              libraryTabOpen: false,
              libraryUiState: { ...DEFAULT_LIBRARY_UI_STATE },
              returnView: safeReturnView,
              workspaceTabs: baseTabs,
              workspaceNavStack: prunedLibNav.stack,
              workspaceNavIndex: prunedLibNav.index,
            };
          }

          if (baseTabs.length === 0) {
            const savedDraft = historyStore.readDraftText();
            const preservedProblemText =
              s.active?.problemStatement &&
              s.problemText.trim() === s.active.problemStatement.trim()
                ? savedDraft
                : s.problemText.trim().length > 0
                  ? s.problemText
                  : savedDraft;
            return {
              view: "home",
              libraryTabOpen: false,
              libraryUiState: { ...DEFAULT_LIBRARY_UI_STATE },
              returnView: "home",
              workspaceTabs: [],
              activeTabId: null,
              active: null,
              activeSampleId: null,
              activeHistoryId: null,
              unsupported: null,
              analysisError: null,
              clientFailure: null,
              routeFailure: null,
              playing: false,
              problemText: preservedProblemText,
              hasInAppNavigation: true,
              navHistoryMode: "replace",
              validRouteStack: pushSafeRoute(s.validRouteStack, "home"),
              workspaceNavStack: [{ view: "home", tabId: null }],
              workspaceNavIndex: 0,
              history: historyStore.list(),
            };
          }

          const nextTab =
            (s.activeTabId ? baseTabs.find((t) => t.id === s.activeTabId) : undefined) ??
            baseTabs[baseTabs.length - 1];
          const navAfter = pushWorkspaceNav(
            prunedLibNav.stack,
            prunedLibNav.index,
            { view: "workspace", tabId: nextTab.id },
            safeReturnView,
          );

          if (nextTab.kind === "draft") {
            return {
              view: "workspace",
              libraryTabOpen: false,
              libraryUiState: { ...DEFAULT_LIBRARY_UI_STATE },
              returnView: safeReturnView,
              workspaceTabs: baseTabs,
              activeTabId: nextTab.id,
              active: null,
              activeSampleId: null,
              activeHistoryId: null,
              problemText: nextTab.draftText ?? "",
              workspaceNavStack: navAfter.stack,
              workspaceNavIndex: navAfter.index,
              navHistoryMode: "replace",
              unsupported: null,
              analysisError: null,
              clientFailure: null,
              routeFailure: null,
              playing: false,
              hasInAppNavigation: true,
            };
          }

          return {
            view: "workspace",
            libraryTabOpen: false,
            libraryUiState: { ...DEFAULT_LIBRARY_UI_STATE },
            returnView: safeReturnView,
            workspaceTabs: baseTabs,
            activeTabId: nextTab.id,
            active: nextTab.active ?? s.active,
            activeSampleId: nextTab.sampleId,
            activeHistoryId: nextTab.historyId,
            workspaceNavStack: navAfter.stack,
            workspaceNavIndex: navAfter.index,
            navHistoryMode: "replace",
            unsupported: null,
            analysisError: null,
            clientFailure: null,
            routeFailure: null,
            playing: false,
            hasInAppNavigation: true,
          };
        });
        if (didClose) {
          persistWorkspaceSessionSnapshot(get());
        }
        return;
      }

      set((s) => {
        const baseTabs = syncCurrentTabInList(
          s.workspaceTabs,
          s.activeTabId,
          s.active,
          s.activeSampleId,
          s.activeHistoryId,
          s.problemText,
        );
        const closedIdx = baseTabs.findIndex((t) => t.id === tabId);
        if (closedIdx === -1) return {};
        const closedTab = baseTabs[closedIdx]!;
        const remainingTabs = baseTabs.filter((t) => t.id !== tabId);
        const prunedNav = pruneTabFromNavStack(
          s.workspaceNavStack,
          s.workspaceNavIndex,
          tabId,
          s.returnView,
        );
        const currentEffectiveActiveTabId = s.activeTabId ?? baseTabs[0]?.id ?? null;
        let preservedDraft = "";
        if (tabId === "tab-draft-new") {
          const rawDraft =
            tabId === currentEffectiveActiveTabId
              ? s.problemText
              : (closedTab.draftText ?? s.problemText);
          preservedDraft = rawDraft.trim().length > 0 ? rawDraft : "";
          historyStore.writeDraftText(preservedDraft);
        }

        if (remainingTabs.length === 0) {
          const fallbackView: AppView = s.libraryTabOpen ? "library" : "home";
          const savedDraft = historyStore.readDraftText();
          const remainingProblemText =
            tabId === "tab-draft-new"
              ? preservedDraft
              : closedTab.active?.problemStatement &&
                  s.problemText.trim() === closedTab.active.problemStatement.trim()
                ? savedDraft
                : s.problemText.trim().length > 0
                  ? s.problemText
                  : savedDraft;
          return {
            view: fallbackView,
            guestEnteredApp: fallbackView === "home" ? true : s.guestEnteredApp,
            workspaceTabs: [],
            activeTabId: null,
            active: null,
            activeSampleId: null,
            activeHistoryId: null,
            unsupported: null,
            analysisError: null,
            clientFailure: null,
            routeFailure: null,
            playing: false,
            problemText: remainingProblemText,
            hasInAppNavigation: true,
            navHistoryMode: "replace",
            validRouteStack: pushSafeRoute(s.validRouteStack, fallbackView),
            workspaceNavStack: [{ view: fallbackView, tabId: fallbackView === "library" ? LIBRARY_TAB_ID : null }],
            workspaceNavIndex: 0,
            history: historyStore.list(),
          };
        }

        if (s.view === "library") {
          const nextIdx = Math.min(closedIdx, remainingTabs.length - 1);
          const nextTab = remainingTabs[nextIdx];
          return {
            workspaceTabs: remainingTabs,
            ...(tabId === currentEffectiveActiveTabId
              ? {
                  activeTabId: nextTab.id,
                  ...(nextTab.kind === "simulation"
                    ? {
                        active: nextTab.active ?? s.active,
                        activeSampleId: nextTab.sampleId,
                        activeHistoryId: nextTab.historyId,
                      }
                    : {}),
                }
              : {}),
            workspaceNavStack: prunedNav.stack,
            workspaceNavIndex: prunedNav.index,
            ...(tabId === "tab-draft-new" ? { problemText: preservedDraft } : {}),
          };
        }

        if (tabId !== currentEffectiveActiveTabId) {
          return {
            workspaceTabs: remainingTabs,
            workspaceNavStack: prunedNav.stack,
            workspaceNavIndex: prunedNav.index,
            ...(tabId === "tab-draft-new" ? { problemText: preservedDraft } : {}),
          };
        }

        const nextTabIdx = Math.min(closedIdx, remainingTabs.length - 1);
        const nextTab = remainingTabs[nextTabIdx];
        const topEntry = prunedNav.stack[prunedNav.index];
        const navAfter =
          topEntry && topEntry.view === "workspace" && topEntry.tabId === nextTab.id
            ? prunedNav
            : pushWorkspaceNav(
                prunedNav.stack,
                prunedNav.index,
                { view: "workspace", tabId: nextTab.id },
                s.returnView,
              );

        if (nextTab.kind === "draft") {
          return {
            view: "workspace",
            workspaceTabs: remainingTabs,
            activeTabId: nextTab.id,
            active: null,
            activeSampleId: null,
            activeHistoryId: null,
            problemText: nextTab.draftText ?? "",
            workspaceNavStack: navAfter.stack,
            workspaceNavIndex: navAfter.index,
            navHistoryMode: "replace",
            unsupported: null,
            analysisError: null,
            clientFailure: null,
            playing: false,
            hasInAppNavigation: true,
          };
        }

        return {
          view: "workspace",
          workspaceTabs: remainingTabs,
          activeTabId: nextTab.id,
          active: nextTab.active ?? s.active,
          activeSampleId: nextTab.sampleId,
          activeHistoryId: nextTab.historyId,
          ...(tabId === "tab-draft-new" ? { problemText: preservedDraft } : {}),
          workspaceNavStack: navAfter.stack,
          workspaceNavIndex: navAfter.index,
          navHistoryMode: "replace",
          unsupported: null,
          analysisError: null,
          clientFailure: null,
          playing: false,
          loadingSampleId: null,
          sampleLoadError: null,
          hasInAppNavigation: true,
        };
      });
      persistWorkspaceSessionSnapshot(get());
    },

    workspaceGoBack: () => {
      set((s) => {
        const baseTabs = syncCurrentTabInList(
          s.workspaceTabs,
          s.activeTabId,
          s.active,
          s.activeSampleId,
          s.activeHistoryId,
          s.problemText,
        );
        const curTabId = s.activeTabId ?? baseTabs[0]?.id ?? null;
        const prevIdx = findPrevValidNavIndex({
          view: s.view,
          activeTabId: curTabId,
          workspaceTabs: baseTabs,
          libraryTabOpen: s.libraryTabOpen,
          workspaceNavStack: s.workspaceNavStack,
          workspaceNavIndex: s.workspaceNavIndex,
        });
        if (prevIdx < 0) {
          if (s.view === "workspace") {
            const safeRoot: AppView = SAFE_ESCAPE_VIEWS.has(s.returnView) ? s.returnView : "home";
            const rootTabId = safeRoot === "library" ? LIBRARY_TAB_ID : null;
            const ensuredStack: WorkspaceNavEntry[] = curTabId
              ? [
                  { view: safeRoot, tabId: rootTabId },
                  { view: "workspace", tabId: curTabId },
                ]
              : [{ view: safeRoot, tabId: rootTabId }];
            return {
              view: safeRoot,
              libraryTabOpen: safeRoot === "library" ? true : s.libraryTabOpen,
              workspaceTabs: baseTabs,
              workspaceNavStack: ensuredStack,
              workspaceNavIndex: 0,
              navHistoryMode: "replace",
              routeFailure: null,
              playing: false,
              loadingSampleId: null,
              sampleLoadError: null,
              hasInAppNavigation: true,
              validRouteStack: pushSafeRoute(s.validRouteStack, safeRoot),
              ...(safeRoot === "history" || safeRoot === "home"
                ? { history: historyStore.list() }
                : {}),
            };
          }
          return {};
        }
        const entry = s.workspaceNavStack[prevIdx]!;
        if (entry.view === "workspace") {
          const target = entry.tabId ? baseTabs.find((t) => t.id === entry.tabId) : undefined;
          if (!target) return {};
          if (target.kind === "draft") {
            return {
              view: "workspace",
              workspaceTabs: baseTabs,
              activeTabId: target.id,
              problemText: target.draftText ?? "",
              workspaceNavIndex: prevIdx,
              navHistoryMode: "replace",
              routeFailure: null,
              unsupported: null,
              playing: false,
              loadingSampleId: null,
              sampleLoadError: null,
              hasInAppNavigation: true,
            };
          }
          return {
            view: "workspace",
            workspaceTabs: baseTabs,
            activeTabId: target.id,
            workspaceNavIndex: prevIdx,
            navHistoryMode: "replace",
            active: target.active ?? s.active,
            activeSampleId: target.sampleId,
            activeHistoryId: target.historyId,
            routeFailure: null,
            unsupported: null,
            playing: false,
            loadingSampleId: null,
            sampleLoadError: null,
            hasInAppNavigation: true,
          };
        }
        return {
          view: entry.view,
          libraryTabOpen: entry.view === "library" ? true : s.libraryTabOpen,
          workspaceTabs: baseTabs,
          workspaceNavIndex: prevIdx,
          navHistoryMode: "replace",
          routeFailure: null,
          playing: false,
          loadingSampleId: null,
          sampleLoadError: null,
          hasInAppNavigation: true,
          validRouteStack: pushSafeRoute(s.validRouteStack, entry.view),
          ...(entry.view === "history"
            ? {
                history: historyStore.list(),
                leftRailProblemGroupCollapsed: false,
                leftRailManualCollapsed: false,
              }
            : entry.view === "home"
              ? { history: historyStore.list() }
              : {}),
        };
      });
      persistWorkspaceSessionSnapshot(get());
    },

    workspaceGoForward: () => {
      set((s) => {
        const baseTabs = syncCurrentTabInList(
          s.workspaceTabs,
          s.activeTabId,
          s.active,
          s.activeSampleId,
          s.activeHistoryId,
          s.problemText,
        );
        const curTabId = s.activeTabId ?? baseTabs[0]?.id ?? null;
        const nextIdx = findNextValidNavIndex({
          view: s.view,
          activeTabId: curTabId,
          workspaceTabs: baseTabs,
          libraryTabOpen: s.libraryTabOpen,
          workspaceNavStack: s.workspaceNavStack,
          workspaceNavIndex: s.workspaceNavIndex,
        });
        if (nextIdx < 0) return {};
        const entry = s.workspaceNavStack[nextIdx]!;
        if (entry.view === "workspace") {
          const target = entry.tabId ? baseTabs.find((t) => t.id === entry.tabId) : undefined;
          if (!target) return {};
          if (target.kind === "draft") {
            return {
              view: "workspace",
              workspaceTabs: baseTabs,
              activeTabId: target.id,
              problemText: target.draftText ?? "",
              workspaceNavIndex: nextIdx,
              navHistoryMode: "replace",
              routeFailure: null,
              unsupported: null,
              playing: false,
              loadingSampleId: null,
              sampleLoadError: null,
              hasInAppNavigation: true,
            };
          }
          return {
            view: "workspace",
            workspaceTabs: baseTabs,
            activeTabId: target.id,
            workspaceNavIndex: nextIdx,
            navHistoryMode: "replace",
            active: target.active ?? s.active,
            activeSampleId: target.sampleId,
            activeHistoryId: target.historyId,
            routeFailure: null,
            unsupported: null,
            playing: false,
            loadingSampleId: null,
            sampleLoadError: null,
            hasInAppNavigation: true,
          };
        }
        return {
          view: entry.view,
          libraryTabOpen: entry.view === "library" ? true : s.libraryTabOpen,
          workspaceTabs: baseTabs,
          workspaceNavIndex: nextIdx,
          navHistoryMode: "replace",
          routeFailure: null,
          playing: false,
          loadingSampleId: null,
          sampleLoadError: null,
          hasInAppNavigation: true,
          validRouteStack: pushSafeRoute(s.validRouteStack, entry.view),
          ...(entry.view === "history"
            ? {
                history: historyStore.list(),
                leftRailProblemGroupCollapsed: false,
                leftRailManualCollapsed: false,
              }
            : entry.view === "home"
              ? { history: historyStore.list() }
              : {}),
        };
      });
      persistWorkspaceSessionSnapshot(get());
    },

    hydrateWorkspaceSession: (opts) => {
      const bootOwner = readClientStateOwner();
      if (!useAuthStore.getState().resolved && (isUserOwnerToken(bootOwner) || bootOwner === "__corrupted__")) {
        return;
      }
      if (hasHydratedWorkspaceSession && !opts?.force) return;
      hasHydratedWorkspaceSession = true;
      const snapshot = readWorkspaceSessionSnapshot();
      if (!snapshot) return;

      const cur = get();
      const baseTabs = syncCurrentTabInList(
        cur.workspaceTabs,
        cur.activeTabId,
        cur.active,
        cur.activeSampleId,
        cur.activeHistoryId,
        cur.problemText,
      );
      const nextTabs: WorkspaceTabItem[] = [...baseTabs];
      const seenKeys = new Set<string>(nextTabs.map((t) => getWorkspaceTabResourceKey(t)));
      const historyItems = historyStore.list();
      let pendingSampleReloadId: string | null = null;
      let pendingSavedRehydrate: { savedItemId: number; historyId: string | null } | null = null;
      const snapshotDesiredActiveId = snapshot.activeWorkspaceTabId ?? snapshot.activeTabId;

      for (const entry of snapshot.tabs) {
        if (entry.kind === "draft") {
          if (seenKeys.has(DRAFT_RESOURCE_KEY)) continue;
          seenKeys.add(DRAFT_RESOURCE_KEY);
          nextTabs.push({
            id: DRAFT_TAB_ID,
            problemId: null,
            sessionId: DRAFT_TAB_ID,
            kind: "draft",
            title: entry.title || "Bài toán mới",
            active: null,
            sampleId: null,
            historyId: null,
            draftText: entry.draftText ?? "",
          });
          continue;
        }

        const histItem = entry.historyId
          ? historyItems.find((x) => x.id === entry.historyId)
          : undefined;
        const isTeacherProtected = histItem?.protectedReason === "TEACHER_STEP_EDITS";
        const canonicalSampleFromHist =
          histItem && !isTeacherProtected
            ? resolveCanonicalPublicSampleIdForHistoryItem(histItem)
            : null;
        const inferredSampleMeta =
          !entry.sampleId && !canonicalSampleFromHist && histItem && !histItem.originalInput
            ? sampleMetaByHistoryId(histItem.id)
            : undefined;
        const inferredSampleId =
          entry.sampleId ??
          canonicalSampleFromHist ??
          (inferredSampleMeta && inferredSampleMeta.problemText === histItem?.envelope.problem_statement
            ? inferredSampleMeta.id
            : null);
        // Nếu là bài mẫu công khai chưa bị giáo viên chỉnh sửa và bản chuẩn đã nạp sẵn trong bộ nhớ,
        // luôn ưu tiên bản chuẩn hiện hành thay vì bản sao lịch sử lỗi thời (vd 6 bước cũ có HC).
        const cachedCanonicalSampleEnv =
          inferredSampleId && !isTeacherProtected ? getCachedSampleEnvelope(inferredSampleId) : null;
        const rawEnv = cachedCanonicalSampleEnv ?? histItem?.envelope ?? null;
        if (!rawEnv) {
          if (
            entry.sampleId &&
            (entry.id === snapshotDesiredActiveId || !pendingSampleReloadId)
          ) {
            pendingSampleReloadId = entry.sampleId;
          } else if (
            typeof entry.savedItemId === "number" &&
            Number.isInteger(entry.savedItemId) &&
            entry.savedItemId > 0 &&
            (entry.id === snapshotDesiredActiveId || !pendingSavedRehydrate)
          ) {
            pendingSavedRehydrate = {
              savedItemId: entry.savedItemId,
              historyId: entry.historyId ?? null,
            };
          }
          continue;
        }

        const existingMatch = findMatchingOpenSimulationTab(nextTabs, {
          tabId: entry.id,
          sampleId: inferredSampleId,
          historyId: histItem?.id ?? entry.historyId,
          title: histItem?.title ?? entry.title,
          originalInput: histItem?.originalInput ?? null,
          problemStatement: rawEnv.problem_statement ?? null,
          envelope: rawEnv,
        });
        if (existingMatch) continue;

        const deGui = inferredSampleId
          ? undefined
          : (histItem?.originalInput?.trim() || rawEnv.problem_statement?.trim() || undefined);
        const envWithStatement = deGui ? { ...rawEnv, problem_statement: deGui } : rawEnv;
        const env = inferredSampleId || !histItem?.originalInput
          ? recoverCachedCatalogScene3D(envWithStatement)
          : envWithStatement;
        const mod = getSimulation(env.simulation_id);
        if (!mod) continue;

        let validResult: ConfigResult<unknown>;
        try {
          validResult = mod.validateEnvelope
            ? mod.validateEnvelope(env)
            : mod.validateConfig(env.config);
        } catch {
          continue;
        }
        if (!validResult.ok) continue;

        let restoredState: unknown;
        try {
          restoredState = mod.init(validResult.config);
        } catch {
          continue;
        }

        if (histItem?.lastCursor != null && mod.timeline) {
          const total = mod.timeline.stepCount(restoredState);
          if (histItem.lastCursor >= 0 && histItem.lastCursor <= total) {
            restoredState = mod.timeline.goToStep(restoredState, histItem.lastCursor);
          }
        }

        const resolvedTitle =
          histItem?.title?.trim()
          || normalizeCylinderEnvelopeTitle(
            entry.title || env.title,
            ((env as { scene3d?: unknown }).scene3d as Parameters<typeof normalizeCylinderEnvelopeTitle>[1]) ?? null,
            histItem?.originalInput ?? deGui ?? env.problem_statement,
          ).trim()
          || "Mô phỏng 3D";
        const resourceKey = getSimulationResourceKey({
          tabId: entry.id,
          sampleId: inferredSampleId,
          historyId: histItem?.id ?? entry.historyId,
          title: resolvedTitle,
          originalInput: histItem?.originalInput ?? null,
          problemStatement: deGui ?? env.problem_statement ?? null,
          envelope: env,
        });
        if (seenKeys.has(resourceKey)) continue;
        seenKeys.add(resourceKey);

        const tabId = inferredSampleId
          ? `tab-sample-${inferredSampleId}`
          : entry.id || (histItem ? `tab-hist-${histItem.id}` : `tab-sim-${nextTabs.length}`);
        nextTabs.push({
          id: tabId,
          problemId: inferredSampleId ?? histItem?.id ?? entry.historyId ?? env.simulation_id,
          sessionId: histItem?.id ?? entry.historyId ?? inferredSampleId ?? tabId,
          kind: "simulation",
          title: resolvedTitle,
          active: {
            moduleId: mod.id,
            envelope: resolvedTitle !== env.title ? { ...env, title: resolvedTitle } : env,
            config: validResult.config,
            state: restoredState,
            problemStatement: deGui ?? null,
          },
          sampleId: inferredSampleId,
          historyId: histItem?.id ?? entry.historyId,
          ...(typeof entry.savedItemId === "number" &&
          Number.isInteger(entry.savedItemId) &&
          entry.savedItemId > 0
            ? { savedItemId: entry.savedItemId }
            : {}),
          ...(typeof entry.initialStepIndex === "number" &&
          Number.isInteger(entry.initialStepIndex) &&
          entry.initialStepIndex >= 0
            ? { initialStepIndex: entry.initialStepIndex }
            : {}),
        });
      }

      const desiredActiveId = snapshot.activeWorkspaceTabId ?? snapshot.activeTabId;
      const matchedActive =
        (desiredActiveId ? nextTabs.find((t) => t.id === desiredActiveId) : undefined) ??
        (cur.activeTabId ? nextTabs.find((t) => t.id === cur.activeTabId) : undefined) ??
        nextTabs[nextTabs.length - 1] ??
        null;

      const nextLibraryOpen = snapshot.libraryTabOpen;
      let nextView: AppView = cur.view;
      if (snapshot.view === "library" && nextLibraryOpen) {
        nextView = "library";
      } else if (matchedActive && (snapshot.view === "workspace" || nextTabs.length > 0)) {
        nextView = snapshot.view === "home" ? "home" : "workspace";
      } else if (pendingSavedRehydrate && snapshot.view === "workspace" && !matchedActive) {
        nextView = "workspace";
      }

      set((s) => {
        const effectiveLibraryOpen = nextLibraryOpen || s.libraryTabOpen;
        const effectiveView = s.routeFailure ? s.view : nextView;
        const effectiveActiveId = matchedActive?.id ?? s.activeTabId;
        const safeReturnView: AppView =
          snapshot.returnView && SAFE_ESCAPE_VIEWS.has(snapshot.returnView)
            ? snapshot.returnView
            : s.returnView;
        const rawRestoredStack: WorkspaceNavEntry[] =
          snapshot.navStack && snapshot.navStack.length > 0
            ? [...snapshot.navStack]
            : effectiveView === "workspace" && effectiveActiveId
              ? [
                  {
                    view: safeReturnView,
                    tabId: safeReturnView === "library" ? LIBRARY_TAB_ID : null,
                  },
                  { view: "workspace", tabId: effectiveActiveId },
                ]
              : s.workspaceNavStack;
        const rawRestoredIdx =
          snapshot.navStack && snapshot.navStack.length > 0
            ? (snapshot.navIndex ?? rawRestoredStack.length - 1)
            : rawRestoredStack.length - 1;
        const sanitizedNav = sanitizeNavStack(
          rawRestoredStack,
          rawRestoredIdx,
          nextTabs,
          effectiveLibraryOpen,
          effectiveView,
          effectiveActiveId,
          safeReturnView,
        );
        return {
          libraryTabOpen: effectiveLibraryOpen,
          libraryUiState: sanitizeLibraryUiState(snapshot.libraryUiState),
          returnView: safeReturnView,
          workspaceTabs: nextTabs,
          activeTabId: effectiveActiveId,
          active:
            matchedActive?.kind === "simulation"
              ? (matchedActive.active ?? s.active)
              : nextTabs.length === 0
                ? null
                : s.active,
          activeSampleId:
            matchedActive?.kind === "simulation"
              ? matchedActive.sampleId
              : s.activeSampleId,
          activeHistoryId:
            matchedActive?.kind === "simulation"
              ? matchedActive.historyId
              : s.activeHistoryId,
          problemText:
            matchedActive?.kind === "draft"
              ? (matchedActive.draftText ?? "")
              : s.problemText,
          view: effectiveView,
          pendingSavedTabRehydrate: pendingSavedRehydrate ?? s.pendingSavedTabRehydrate,
          workspaceNavStack: sanitizedNav.stack,
          workspaceNavIndex: sanitizedNav.index,
          navHistoryMode: "replace",
          hasInAppNavigation: s.hasInAppNavigation || nextTabs.length > 0 || nextLibraryOpen,
        };
      });
      persistWorkspaceSessionSnapshot(get());
      // Đối chiếu nền mọi tab mô phỏng vừa khôi phục từ phiên cũ (bài mẫu, bài live đăng nhập hoặc lịch sử khách)
      // để tab đã mở trước khi nâng cấp tự cập nhật tại chỗ mà không mất phiên hay trùng bản ghi.
      for (const restoredTab of nextTabs) {
        if (restoredTab.kind === "simulation" && restoredTab.historyId) {
          void reconcileHistoryItemInBackground(restoredTab.historyId);
        }
      }
      if (
        snapshot.view === "workspace" &&
        !get().active &&
        !get().loadingSampleId &&
        pendingSampleReloadId
      ) {
        void get().openSampleById(pendingSampleReloadId, { replaceHistory: true });
      }
    },

    openSharedSnapshot: async (shareId, opts) => {
      sampleLoadSeq += 1;
      const seq = ++shareLoadSeq;
      const cleanId = shareId.trim();
      set({
        view: "shared",
        loadingSampleId: null,
        sampleLoadError: null,
        pendingHistoryRoute: null,
        activeShareId: cleanId,
        sharedViewerStatus: "loading",
        sharedViewerRecord: null,
        sharedViewerError: null,
        routeFailure: null,
        unsupported: null,
        analysisError: null,
        clientFailure: null,
        pendingSavedTabRehydrate: null,
        playing: false,
        navHistoryMode: opts?.historyMode ?? (opts?.replaceHistory ? "replace" : "push"),
      });
      const res = await fetchPublicSharedSnapshot(cleanId);
      if (seq !== shareLoadSeq) return;
      const cur = get();
      if (cur.view !== "shared" || cur.activeShareId !== cleanId) return;
      if (res.ok) {
        set({
          sharedViewerStatus: "ready",
          sharedViewerRecord: res.data,
          sharedViewerError: null,
        });
        return;
      }
      const mappedStatus: SharedViewerStatus =
        res.kind === "revoked"
          ? "revoked"
          : res.kind === "unsupported_schema"
            ? "unsupported_schema"
            : res.kind === "invalid_snapshot"
              ? "invalid_snapshot"
              : res.kind === "unavailable" ||
                  res.kind === "network_offline" ||
                  res.kind === "http_error" ||
                  res.kind === "rate_limited"
                ? "unavailable"
                : "not_found";
      set({
        sharedViewerStatus: mappedStatus,
        sharedViewerRecord: null,
        sharedViewerError: res.message,
      });
    },

    // Dọn RUNTIME — lịch sử bền KHÔNG bị đụng (hai đời sống tách biệt, M9-UX1).
    /* `reset` là "về trạng thái sạch" (dùng ở test và thoát hẳn). Khác
       `goHome`: goHome giữ lịch sử hiển thị, reset dọn cả bàn làm việc. */
    reset: () => {
      serverHistoryAbort?.abort();
      serverHistoryAbort = null;
      serverHistorySyncSeq += 1;
      lastAppliedOwnerToken = null;
      sampleLoadSeq += 1;
      shareLoadSeq += 1;
      hasHydratedLocation = false;
      hasHydratedWorkspaceSession = false;
      clearWorkspaceSessionSnapshot();
      historyStore.clearProcessingRecords();
      historyStore.clearDraftText();
      set({
        active: null,
        workspaceTabs: [],
        activeTabId: null,
        libraryTabOpen: false,
        libraryUiState: { ...DEFAULT_LIBRARY_UI_STATE },
        workspaceNavStack: [{ view: "home", tabId: null }],
        workspaceNavIndex: 0,
        navHistoryMode: "push",
        pendingHistoryRoute: null,
        serverHistorySyncState: "idle",
        unsupported: null,
        analysisError: null,
        clientFailure: null,
        routeFailure: null,
        validRouteStack: ["home"],
        hasInAppNavigation: false,
        returnView: "home",
        activeSampleId: null,
        playing: false,
        exploreOpen: false,
        visualMode: "2d",
        leftRailManualCollapsed: null,
        leftRailHoverPreview: false,
        leftRailMobileOpen: false,
        leftRailSearchOpen: false,
        leftRailSearchQuery: "",
        leftRailActiveGroupCollapsed: false,
        leftRailRecentGroupCollapsed: false,
        leftRailProblemGroupCollapsed: false,
        leftRailProblemFilter: "all",
        problemMetaVersion: 0,
        problemProcessingRecords: {},
        lastAnalyzedStatement: "",
        analyzing: false,
        guestEnteredApp: false,
        tabStepProgress: {},
        activeShareId: null,
        sharedViewerStatus: "idle",
        sharedViewerRecord: null,
        sharedViewerError: null,
        pendingOpenShareDialog: false,
        view: "home",
        activeHistoryId: null,
        history: historyStore.list(),
      });
    },
  };
});

registerAuthRouteRedirectHandler((mode, overrides) => {
  const s = useAppStore.getState();
  const originUserId = useAuthStore.getState().user?.id ?? null;
  let baseDest: Omit<IntendedDestination, "createdAt">;
  if (overrides?.kind) {
    baseDest = {
      kind: overrides.kind,
      ...(overrides.sampleId ? { sampleId: overrides.sampleId } : {}),
      ...(overrides.shareId ? { shareId: overrides.shareId } : {}),
      ...(overrides.preferActive !== undefined ? { preferActive: overrides.preferActive } : {}),
      ...(overrides.libraryTab ? { libraryTab: overrides.libraryTab } : {}),
      ...(overrides.activeTabId ? { activeTabId: overrides.activeTabId } : {}),
      ...(overrides.openShareDialog !== undefined ? { openShareDialog: overrides.openShareDialog } : {}),
      originUserId,
    };
  } else if (s.view === "shared" && s.activeShareId) {
    baseDest = {
      kind: "shared",
      shareId: s.activeShareId,
      ...(overrides?.openShareDialog !== undefined ? { openShareDialog: overrides.openShareDialog } : {}),
      originUserId,
    };
  } else if (s.view === "library") {
    baseDest = {
      kind: "library",
      libraryTab: overrides?.libraryTab ?? s.libraryUiState.activeTab,
      originUserId,
    };
  } else if (s.view === "workspace") {
    if (s.activeSampleId) {
      baseDest = {
        kind: "sample",
        sampleId: s.activeSampleId,
        ...(s.activeTabId ? { activeTabId: s.activeTabId } : {}),
        ...(overrides?.openShareDialog !== undefined ? { openShareDialog: overrides.openShareDialog } : {}),
        originUserId,
      };
    } else {
      baseDest = {
        kind: "workspace",
        preferActive: true,
        ...(s.activeTabId ? { activeTabId: s.activeTabId } : {}),
        ...(overrides?.openShareDialog !== undefined ? { openShareDialog: overrides.openShareDialog } : {}),
        originUserId,
      };
    }
  } else if (s.view === "home") {
    baseDest = {
      kind: "home",
      ...(overrides?.openShareDialog !== undefined ? { openShareDialog: overrides.openShareDialog } : {}),
      originUserId,
    };
  } else {
    baseDest = { kind: "home", originUserId };
  }
  saveIntendedDestination(baseDest);
  s.setView(mode);
});

registerActiveTabHistorySnapshotResolver((historyId) => {
  const s = useAppStore.getState();
  const matchedTab = s.workspaceTabs.find(
    (t) =>
      t.kind === "simulation" &&
      t.active &&
      (t.historyId === historyId || t.sessionId === historyId || t.problemId === historyId),
  );
  const act =
    matchedTab?.active ?? (s.active && s.activeHistoryId === historyId ? s.active : null);
  if (!act) return null;
  const nowMs = Date.now();
  return {
    id: historyId,
    schemaVersion: HISTORY_SCHEMA_VERSION,
    title: matchedTab?.title || normalizeCylinderEnvelopeTitle(
      act.envelope.title,
      ((act.envelope as { scene3d?: unknown }).scene3d as Parameters<typeof normalizeCylinderEnvelopeTitle>[1]) ?? null,
      act.problemStatement ?? act.envelope.problem_statement,
    ).trim() || "Mô phỏng 3D",
    simulationId: act.envelope.simulation_id,
    domain: act.envelope.domain || "geometry",
    envelope: act.envelope,
    originalInput: act.problemStatement ?? act.envelope.problem_statement ?? null,
    createdAt: nowMs,
    updatedAt: nowMs,
    lastViewedAt: nowMs,
    lastCursor: null,
    visualMode: s.visualMode ?? "3d",
  };
});

let serverHistorySyncSeq = 0;
/** Bài xoá sau khi lượt tải lịch sử hiện tại bắt đầu: phản hồi của lượt ấy có thể còn chứa chúng. */
const deletedDuringHistorySync = new Set<string>();
let serverHistoryAbort: AbortController | null = null;
let crossTabReconcileHandler: (() => void) | null = null;
let lastAppliedOwnerToken: ClientStateOwnerToken | null = null;

function syncServerHistoryForUser(nextId: number): void {
  serverHistoryAbort?.abort();
  serverHistoryAbort = null;
  const syncSeq = ++serverHistorySyncSeq;
  if (useAuthStore.getState().user?.mustChangePassword) {
    // The server keeps history closed (403 PASSWORD_CHANGE_REQUIRED) until the forced password change is done;
    // fetching it now would only make a still-valid identity look revoked.
    useAppStore.setState({ serverHistorySyncState: "idle" });
    return;
  }
  useAppStore.setState({ serverHistorySyncState: "loading" });

  const ctl = typeof AbortController !== "undefined" ? new AbortController() : null;
  serverHistoryAbort = ctl;
  deletedDuringHistorySync.clear();
  const known = historyStore.list().map((x) => x.id);
  void fetchServerHistoryWithStatus(ctl?.signal).then((res) => {
    if (syncSeq !== serverHistorySyncSeq || ctl?.signal.aborted) return;
    if (useAuthStore.getState().user?.id !== nextId) return;
    if (!res.ok) {
      if (res.status === 401) {
        useAuthStore.setState({
          user: null,
          resolved: true,
          lastVerificationStatus: null,
          error: null,
        });
        return;
      }
      if (res.status === 403) {
        // 403 is an account restriction (forced password change, pending activation, suspension), not proof that
        // the session ended: re-resolve the identity from /api/auth/me instead of discarding it locally.
        useAppStore.setState({ serverHistorySyncState: "idle" });
        void useAuthStore.getState().refresh();
        return;
      }
      if (res.status === "aborted") return;
      const pending = useAppStore.getState().pendingHistoryRoute;
      useAppStore.setState({
        serverHistorySyncState: "error",
        ...(pending
          ? {
              pendingHistoryRoute: null,
              view: "workspace",
              routeFailure: { kind: "network_failure", requestedPath: pending.requestedPath },
              navHistoryMode: "replace",
            }
          : {}),
      });
      return;
    }

    historyStore.replaceAll?.(res.items.filter((x) => !deletedDuringHistorySync.has(x.id)), known);
    const syncedList = historyStore.list();
    const pending = useAppStore.getState().pendingHistoryRoute;
    useAppStore.setState({
      history: syncedList,
      serverHistorySyncState: "ready",
      ...(pending ? { pendingHistoryRoute: null } : {}),
    });
    if (pending) {
      if (syncedList.some((x) => x.id === pending.historyId)) {
        useAppStore.getState().reopenFromHistory(pending.historyId, { historyMode: "replace" });
        if (useAppStore.getState().active === null) {
          useAppStore.setState({
            view: "workspace",
            routeFailure: {
              kind: "unsupported_simulation",
              requestedPath: pending.requestedPath,
            },
            navHistoryMode: "replace",
          });
        }
      } else {
        useAppStore.setState({
          view: "not_found",
          routeFailure: { kind: "not_found", requestedPath: pending.requestedPath },
          navHistoryMode: "replace",
        });
      }
    } else {
      const curActiveHistoryId = useAppStore.getState().activeHistoryId;
      if (curActiveHistoryId && syncedList.some((x) => x.id === curActiveHistoryId)) {
        void reconcileHistoryItemInBackground(curActiveHistoryId);
      }
    }
  });
}

function countEnvelopeSceneSteps(env: SimulationEnvelope | null | undefined): number {
  const eObj = env as {
    alternative_plans?: Array<{ scene3d?: { formation?: { steps?: unknown[] }; events?: unknown[] } }>;
    scene3d?: { formation?: { steps?: unknown[] }; events?: unknown[] };
  } | null | undefined;
  const sc = eObj?.alternative_plans?.[0]?.scene3d ?? eObj?.scene3d;
  if (sc && typeof sc === "object") {
    if (Array.isArray(sc.formation?.steps) && sc.formation.steps.length > 0) {
      return sc.formation.steps.length;
    }
    if (Array.isArray(sc.events) && sc.events.length > 0) {
      return sc.events.length;
    }
  }
  return 0;
}

const pendingReconcileHistoryTasks = new Map<string, Promise<void>>();

function applyUpgradedHistoryEnvelopeInPlace(opts: {
  readonly targetHistoryId: string;
  readonly canonicalSampleId: string | null;
  readonly nextEnv: SimulationEnvelope;
  readonly originalInput: string | null;
  readonly visualMode: VisualMode | null;
  readonly nextCursor: number | null;
}): void {
  const { targetHistoryId, canonicalSampleId, nextEnv, originalInput, visualMode, nextCursor } = opts;
  const modCheck = getSimulation(nextEnv.simulation_id);
  if (!modCheck) return;
  let validCfg: ConfigResult<unknown>;
  try {
    validCfg = modCheck.validateEnvelope
      ? modCheck.validateEnvelope(nextEnv)
      : modCheck.validateConfig(nextEnv.config);
  } catch {
    return;
  }
  if (!validCfg.ok) return;

  const cur = useAppStore.getState();
  const matchesActive =
    cur.activeHistoryId === targetHistoryId ||
    Boolean(canonicalSampleId && cur.activeSampleId === canonicalSampleId);

  if (matchesActive) {
    cur.loadEnvelope(
      nextEnv,
      canonicalSampleId ?? undefined,
      originalInput ?? undefined,
      targetHistoryId,
      {
        historyMode: "replace",
        skipHistoryRecord: true,
        forceReplaceExistingTab: true,
      },
    );
    if (typeof nextCursor === "number") {
      useAppStore.getState().goToStep(nextCursor);
    }
    if (visualMode) {
      useAppStore.getState().setVisualMode(visualMode);
    }
    return;
  }

  // Cập nhật cả các tab đang mở ở nền để khi chuyển lại tab cũng thấy phiên bản mới nhất.
  const hasMatchingInactiveTab = cur.workspaceTabs.some(
    (t) =>
      t.kind === "simulation" &&
      (t.historyId === targetHistoryId ||
        Boolean(canonicalSampleId && t.sampleId === canonicalSampleId)),
  );
  if (!hasMatchingInactiveTab) return;
  let nextState: unknown;
  try {
    nextState = modCheck.init(validCfg.config);
    if (typeof nextCursor === "number" && modCheck.timeline) {
      const total = modCheck.timeline.stepCount(nextState);
      if (nextCursor >= 0 && nextCursor <= total) {
        nextState = modCheck.timeline.goToStep(nextState, nextCursor);
      }
    }
  } catch {
    return;
  }
  useAppStore.setState((s) => ({
    workspaceTabs: s.workspaceTabs.map((t) => {
      if (
        t.kind !== "simulation" ||
        (t.historyId !== targetHistoryId &&
          !(canonicalSampleId && t.sampleId === canonicalSampleId))
      ) {
        return t;
      }
      return {
        ...t,
        sampleId: canonicalSampleId ?? t.sampleId,
        active: {
          moduleId: modCheck.id,
          envelope: nextEnv,
          config: validCfg.config,
          state: nextState,
          problemStatement: originalInput ?? nextEnv.problem_statement ?? t.active?.problemStatement ?? null,
        },
      };
    }),
  }));
}

export function reconcileHistoryItemInBackground(targetHistoryId: string): Promise<void> {
  const existingTask = pendingReconcileHistoryTasks.get(targetHistoryId);
  if (existingTask) return existingTask;

  const task = (async (): Promise<void> => {
    const item = historyStore.list().find((x) => x.id === targetHistoryId);
    if (!item) return;
    if (item.protectedReason === "TEACHER_STEP_EDITS" || item.protectedReason === "NON_GEOMETRY") {
      return;
    }

    const isAuthed = useAuthStore.getState().user !== null;
    const canonicalSampleId = resolveCanonicalPublicSampleIdForHistoryItem(item);

    // 1. Bài mẫu công khai trong lịch sử (khách hoặc đã đăng nhập): luôn đối chiếu bản chuẩn đã kiểm chứng,
    //    tuyệt đối không dùng pipeline live để sinh lại bài mẫu và không giữ bản sao 6 bước đã lỗi thời.
    if (canonicalSampleId) {
      try {
        const loaded = await loadSampleById(canonicalSampleId);
        if (loaded?.envelope) {
          const canonicalMeta = sampleMetaById(canonicalSampleId);
          const canonicalEnv: SimulationEnvelope =
            canonicalMeta?.problemText && !loaded.envelope.problem_statement
              ? { ...loaded.envelope, problem_statement: canonicalMeta.problemText }
              : loaded.envelope;
          const storedDigest = sceneDigestOf(item.envelope);
          const canonicalDigest = sceneDigestOf(canonicalEnv);
          const curState = useAppStore.getState();
          const activeMatchesAndStale = Boolean(
            curState.active &&
              (curState.activeHistoryId === targetHistoryId ||
                curState.activeSampleId === canonicalSampleId) &&
              sceneDigestOf(curState.active.envelope) !== canonicalDigest,
          );
          if (storedDigest !== canonicalDigest || item.sampleId !== canonicalSampleId || activeMatchesAndStale) {
            const stepTotal = countEnvelopeSceneSteps(canonicalEnv);
            const nextCursor =
              item.lastCursor !== null && stepTotal > 0
                ? Math.min(Math.max(0, item.lastCursor), stepTotal - 1)
                : item.lastCursor;
            const srvVerBg = getCachedServerRuntimeVersions();
            const updatedLocal = historyStore.updateInPlace?.(targetHistoryId, {
              envelope: canonicalEnv,
              title: item.customTitle || canonicalEnv.title || item.title,
              simulationId: canonicalEnv.simulation_id,
              sampleId: canonicalSampleId,
              lastCursor: nextCursor,
              ...(srvVerBg?.cacheVersion ? { cacheVersion: srvVerBg.cacheVersion } : { cacheVersion: null }),
              policyVersion: canonicalDigest ? `sample:${canonicalSampleId}:${canonicalDigest}` : null,
              refreshEligible: false,
              protectedReason: null,
            });
            useAppStore.setState({ history: historyStore.list() });
            applyUpgradedHistoryEnvelopeInPlace({
              targetHistoryId,
              canonicalSampleId,
              nextEnv: updatedLocal?.envelope ?? canonicalEnv,
              originalInput: null,
              visualMode: item.visualMode,
              nextCursor,
            });
          }
          if (isAuthed && (item.refreshEligible === true || storedDigest !== canonicalDigest)) {
            const srvRes = await refreshServerHistoryItem(targetHistoryId);
            if (srvRes.ok && srvRes.item) {
              historyStore.updateInPlace?.(targetHistoryId, {
                sampleId: canonicalSampleId,
                cacheVersion: srvRes.item.cacheVersion ?? null,
                policyVersion: srvRes.item.policyVersion ?? null,
                refreshEligible: false,
                protectedReason: srvRes.status === "skipped" ? (srvRes.reason ?? null) : null,
              });
              useAppStore.setState({ history: historyStore.list() });
            }
          }
        }
      } catch {
        /* Giữ nguyên dữ liệu hiện có nếu không tải được chunk bài mẫu */
      }
      return;
    }

    // 2. Bài toán sinh tự động — tài khoản đã đăng nhập: làm mới qua `/api/history/{id}/refresh` (0 trừ hạn mức).
    if (isAuthed) {
      let needsServerRefresh = item.refreshEligible === true;
      if (!needsServerRefresh && item.domain === "geometry" && item.originalInput) {
        const srvVer = getCachedServerRuntimeVersions();
        if (
          srvVer &&
          (item.cacheVersion !== srvVer.cacheVersion || item.policyVersion !== srvVer.policyVersion)
        ) {
          needsServerRefresh = true;
        }
      }
      if (!needsServerRefresh) return;
      try {
        const res = await refreshServerHistoryItem(targetHistoryId);
        if (!res.ok) return;
        if (res.status !== "refreshed") {
          historyStore.updateInPlace?.(targetHistoryId, {
            refreshEligible: false,
            protectedReason: res.status === "skipped" ? (res.reason ?? null) : item.protectedReason ?? null,
            ...(res.item?.cacheVersion !== undefined ? { cacheVersion: res.item.cacheVersion } : {}),
            ...(res.item?.policyVersion !== undefined ? { policyVersion: res.item.policyVersion } : {}),
          });
          useAppStore.setState({ history: historyStore.list() });
          return;
        }
        let nextEnv: SimulationEnvelope | null = null;
        if (res.rawAnalyzePayload) {
          const parsed = docPhanHoiPhanTich(res.rawAnalyzePayload);
          if (parsed && typeof parsed === "object" && "simulation_id" in parsed) {
            nextEnv = parsed as SimulationEnvelope;
          }
        }
        if (!nextEnv && res.item?.envelope) {
          nextEnv = res.item.envelope;
        }
        if (!nextEnv) return;
        const modCheck = getSimulation(nextEnv.simulation_id);
        if (!modCheck) return;
        try {
          const chk = modCheck.validateEnvelope
            ? modCheck.validateEnvelope(nextEnv)
            : modCheck.validateConfig(nextEnv.config);
          if (!chk.ok) return;
        } catch {
          return;
        }
        const nextCursor =
          typeof res.item?.lastCursor === "number" ? res.item.lastCursor : item.lastCursor;
        const updatedLocal = historyStore.updateInPlace?.(targetHistoryId, {
          envelope: nextEnv,
          title: res.item?.title || item.title,
          simulationId: nextEnv.simulation_id,
          lastCursor: nextCursor,
          cacheVersion: res.item?.cacheVersion ?? null,
          policyVersion: res.item?.policyVersion ?? null,
          refreshEligible: false,
          protectedReason: null,
        });
        useAppStore.setState({ history: historyStore.list() });
        applyUpgradedHistoryEnvelopeInPlace({
          targetHistoryId,
          canonicalSampleId: null,
          nextEnv: updatedLocal?.envelope ?? nextEnv,
          originalInput: item.originalInput,
          visualMode: item.visualMode,
          nextCursor,
        });
      } catch {
        /* Giữ nguyên bản ghi cũ nếu làm mới gặp lỗi mạng */
      }
      return;
    }

    // 3. Bài toán sinh tự động — lịch sử cục bộ của khách (`localStorage`): đối chiếu phiên bản thực tế qua `/api/health`,
    //    nếu lỗi thời hoặc khác revision cùng `CACHE_VERSION` thì làm mới qua `/api/history/refresh-local`: không trừ lượt thử, và máy chủ chỉ dựng lại đề nó đã từng giải.
    if (item.domain !== "geometry" || !item.originalInput || item.originalInput.trim().length < 10) {
      return;
    }
    try {
      let srvVer = getCachedServerRuntimeVersions();
      if (!srvVer) {
        const health = await fetchHealth();
        if (health?.cacheVersion && health?.policyVersion) {
          srvVer = { cacheVersion: health.cacheVersion, policyVersion: health.policyVersion };
        }
      }
      if (!srvVer) return;
      const isOutdated =
        item.cacheVersion !== srvVer.cacheVersion || item.policyVersion !== srvVer.policyVersion;
      if (!isOutdated) return;

      const res = await refreshLocalGuestHistoryItem(item);
      if (!res.ok) return;
      if (res.status === "up_to_date") {
        historyStore.updateInPlace?.(targetHistoryId, {
          cacheVersion: res.cacheVersion ?? srvVer.cacheVersion,
          policyVersion: res.policyVersion ?? srvVer.policyVersion,
          refreshEligible: false,
        });
        useAppStore.setState({ history: historyStore.list() });
        return;
      }
      if (res.status !== "refreshed") return;
      let nextEnv: SimulationEnvelope | null = null;
      if (res.rawAnalyzePayload) {
        const parsed = docPhanHoiPhanTich(res.rawAnalyzePayload);
        if (parsed && typeof parsed === "object" && "simulation_id" in parsed) {
          nextEnv = parsed as SimulationEnvelope;
        }
      }
      if (!nextEnv && res.envelope) {
        nextEnv = res.envelope;
      }
      if (!nextEnv) return;
      const modCheck = getSimulation(nextEnv.simulation_id);
      if (!modCheck) return;
      try {
        const chk = modCheck.validateEnvelope
          ? modCheck.validateEnvelope(nextEnv)
          : modCheck.validateConfig(nextEnv.config);
        if (!chk.ok) return;
      } catch {
        return;
      }
      const stepTotal = countEnvelopeSceneSteps(nextEnv);
      const nextCursor =
        item.lastCursor !== null && stepTotal > 0
          ? Math.min(Math.max(0, item.lastCursor), stepTotal - 1)
          : item.lastCursor;
      const updatedLocal = historyStore.updateInPlace?.(targetHistoryId, {
        envelope: nextEnv,
        title: item.customTitle || item.title || nextEnv.title,
        simulationId: nextEnv.simulation_id,
        lastCursor: nextCursor,
        cacheVersion: res.cacheVersion ?? srvVer.cacheVersion,
        policyVersion: res.policyVersion ?? srvVer.policyVersion,
        refreshEligible: false,
        protectedReason: null,
      });
      useAppStore.setState({ history: historyStore.list() });
      applyUpgradedHistoryEnvelopeInPlace({
        targetHistoryId,
        canonicalSampleId: null,
        nextEnv: updatedLocal?.envelope ?? nextEnv,
        originalInput: item.originalInput,
        visualMode: item.visualMode,
        nextCursor,
      });
    } catch {
      /* Giữ nguyên bản ghi cũ của khách nếu máy chủ không khả dụng */
    }
  })();

  pendingReconcileHistoryTasks.set(targetHistoryId, task);
  void task.finally(() => {
    if (pendingReconcileHistoryTasks.get(targetHistoryId) === task) {
      pendingReconcileHistoryTasks.delete(targetHistoryId);
    }
  });
  return task;
}

export function retryServerHistorySync(): boolean {
  const uid = useAuthStore.getState().user?.id ?? null;
  if (uid === null) return false;
  syncServerHistoryForUser(uid);
  return true;
}

export function registerCrossTabAuthReconcileHandler(handler: (() => void) | null): void {
  crossTabReconcileHandler = handler;
}

export function purgeAllAccountClientState(opts?: {
  preserveGuestHandoff?: boolean;
  keepLibraryViewTab?: boolean;
}): void {
  const preserveGuestHandoff = Boolean(opts?.preserveGuestHandoff);
  const keepLibraryViewTab = Boolean(opts?.keepLibraryViewTab);
  clearWorkspaceSessionSnapshot();
  clearLearnerRecoverySnapshot();
  clearRegisteredStepEditStates();
  clearRegisteredPrivateThumbnailCaches();
  historyStore.clearAccountData({ preserveDraft: preserveGuestHandoff });
  usePersonalLibraryStore.getState().resetLibraryState({
    preservePendingAuthSave: preserveGuestHandoff,
  });
  if (!preserveGuestHandoff) {
    clearIntendedDestination();
    clearRegisteredDraftAttachments();
    if (typeof window !== "undefined") {
      try {
        window.sessionStorage.removeItem("axo_auth_session_hint");
        window.sessionStorage.removeItem(PENDING_AUTH_SAVE_STORAGE_KEY);
      } catch {
        /* bỏ qua nếu trình duyệt chặn sessionStorage */
      }
    }
  }
  const preservedDraft = preserveGuestHandoff ? historyStore.readDraftText() : "";
  useAppStore.setState((s) => ({
    view: preserveGuestHandoff
      ? s.view
      : keepLibraryViewTab && s.view === "library"
        ? "library"
        : s.view === "workspace" || s.view === "admin" || s.view === "account" || s.view === "history"
          ? "home"
          : s.view,
    active: null,
    workspaceTabs: [],
    activeTabId: null,
    activeHistoryId: null,
    activeSampleId: null,
    activeShareId: preserveGuestHandoff ? s.activeShareId : null,
    sharedViewerStatus: preserveGuestHandoff ? s.sharedViewerStatus : "idle",
    sharedViewerRecord: preserveGuestHandoff ? s.sharedViewerRecord : null,
    sharedViewerError: preserveGuestHandoff ? s.sharedViewerError : null,
    libraryTabOpen: keepLibraryViewTab && s.view === "library" ? s.libraryTabOpen : false,
    libraryUiState:
      (preserveGuestHandoff || keepLibraryViewTab) && s.view === "library"
        ? { ...DEFAULT_LIBRARY_UI_STATE, activeTab: s.libraryUiState.activeTab }
        : { ...DEFAULT_LIBRARY_UI_STATE },
    pendingOpenShareDialog: preserveGuestHandoff ? s.pendingOpenShareDialog : false,
    pendingSavedTabRehydrate: null,
    pendingHistoryRoute: preserveGuestHandoff ? s.pendingHistoryRoute : null,
    history: [],
    problemProcessingRecords: {},
    problemText: preserveGuestHandoff ? (s.problemText || preservedDraft) : "",
    lastAnalyzedStatement: "",
    unsupported: null,
    analysisError: null,
    clientFailure: null,
    routeFailure: preserveGuestHandoff ? s.routeFailure : null,
    playing: false,
    analyzing: false,
    accountModalOpen: false,
    leftRailSearchOpen: false,
    leftRailSearchQuery: "",
    tabStepProgress: {},
    workspaceNavStack: [{ view: "home", tabId: null }],
    workspaceNavIndex: 0,
    validRouteStack: ["home"],
  }));
}

/* Đồng bộ lịch sử theo tài khoản và cô lập chủ sở hữu (bao gồm reload sai tài khoản, Guest -> User, User A -> B). */
useAuthStore.subscribe((state, prevState) => {
  const prevId = prevState.user?.id ?? null;
  const nextId = state.user?.id ?? null;
  const resolvedJustSettled = !prevState.resolved && state.resolved;
  if (
    nextId !== null
    && prevId === nextId
    && Boolean(prevState.user?.mustChangePassword)
    && !state.user?.mustChangePassword
  ) {
    // Forced password change just completed: the server history endpoint is open again for the same owner.
    syncServerHistoryForUser(nextId);
    return;
  }
  if (prevId === nextId && !resolvedJustSettled) return;

  serverHistoryAbort?.abort();
  serverHistoryAbort = null;
  const persistedOwner = readClientStateOwner();

  if (nextId === null) {
    const pendingRoute = useAppStore.getState().pendingHistoryRoute;
    if (prevId !== null || isUserOwnerToken(persistedOwner) || persistedOwner === "__corrupted__") {
      purgeAllAccountClientState({ preserveGuestHandoff: false, keepLibraryViewTab: true });
    }
    writeClientStateOwner("guest");
    lastAppliedOwnerToken = "guest";
    serverHistorySyncSeq += 1;
    useAppStore.setState({
      serverHistorySyncState: "idle",
      ...(pendingRoute
        ? {
            pendingHistoryRoute: null,
            view: "not_found",
            routeFailure: { kind: "not_found", requestedPath: pendingRoute.requestedPath },
            navHistoryMode: "replace",
          }
        : {}),
    });
    return;
  }

  const targetOwner = ownerTokenForUserId(nextId);
  if (
    (prevId !== null && prevId !== nextId) ||
    (lastAppliedOwnerToken !== null && lastAppliedOwnerToken !== "guest" && lastAppliedOwnerToken !== targetOwner) ||
    (persistedOwner !== null && persistedOwner !== targetOwner && persistedOwner !== "guest")
  ) {
    purgeAllAccountClientState({ preserveGuestHandoff: false });
  } else if (persistedOwner !== targetOwner || lastAppliedOwnerToken === "guest") {
    // Guest -> User: giữ nguyên bản nháp đề bài & ngữ cảnh điều hướng sau đăng nhập, xóa lịch sử và tab khách (cả cùng tab lẫn chéo tab).
    purgeAllAccountClientState({ preserveGuestHandoff: true });
  } else {
    const curState = useAppStore.getState();
    const draft = historyStore.readDraftText();
    useAppStore.setState({
      history: historyStore.list(),
      problemProcessingRecords: recoverPersistedProblemProcessingRecords(),
      ...(!curState.problemText.trim() && draft.trim() ? { problemText: draft } : {}),
    });
    useAppStore.getState().hydrateWorkspaceSession();
  }

  lastAppliedOwnerToken = targetOwner;
  writeClientStateOwner(targetOwner);
  syncServerHistoryForUser(nextId);
});

export function syncStoreFromStorageKey(changedKey: string | null): void {
  if (changedKey === CLIENT_STATE_OWNER_KEY) {
    const runtimeOwner = ownerTokenForUserId(useAuthStore.getState().user?.id ?? null);
    const persistedOwner = readClientStateOwner();
    if (persistedOwner !== null && persistedOwner !== runtimeOwner) {
      if (runtimeOwner === "guest" && isUserOwnerToken(persistedOwner)) {
        lastAppliedOwnerToken = "guest";
        useAppStore.setState({
          history: [],
          problemProcessingRecords: {},
          active: null,
          activeSampleId: null,
          activeHistoryId: null,
          activeShareId: null,
          workspaceTabs: [],
          activeTabId: null,
        });
      } else if (runtimeOwner !== "guest") {
        purgeAllAccountClientState({ preserveGuestHandoff: false });
      }
      crossTabReconcileHandler?.();
    }
    return;
  }
  if (
    changedKey !== null &&
    !changedKey.startsWith("algosim.history.v1") &&
    changedKey !== "algosim.problem_meta.v1" &&
    changedKey !== PROBLEM_PROCESSING_RECORDS_KEY
  ) {
    return;
  }
  const runtimeOwner = ownerTokenForUserId(useAuthStore.getState().user?.id ?? null);
  const persistedOwner = readClientStateOwner();
  if (persistedOwner !== null && persistedOwner !== runtimeOwner) {
    return;
  }
  useAppStore.setState((s) => ({
    history: historyStore.list(),
    problemProcessingRecords:
      changedKey === PROBLEM_PROCESSING_RECORDS_KEY || changedKey === null
        ? recoverPersistedProblemProcessingRecords()
        : s.problemProcessingRecords,
    problemMetaVersion: s.problemMetaVersion + 1,
  }));
}

if (typeof window !== "undefined" && typeof window.addEventListener === "function") {
  window.addEventListener("storage", (e: StorageEvent) => {
    historyStore.forgetRemoved?.(e.key, e.newValue);
    syncStoreFromStorageKey(e.key);
  });
}
