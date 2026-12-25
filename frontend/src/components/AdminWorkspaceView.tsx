import { loadSignal } from "../state/load-signal";
import { BRAND_NAME, brandExportFilename } from "../branding";
import { useCallback, useEffect, useLayoutEffect, useMemo, useRef, useState } from "react";
import { createPortal } from "react-dom";

const useIsomorphicLayoutEffect = typeof window !== "undefined" ? useLayoutEffect : useEffect;
import { useAuthStore } from "../state/auth";
import { useAppStore } from "../state/store";
import { useToastStore, type ToastTone } from "./TopNav";
import { IconAxoLogo, IconAxoSidebarLogo, IconCheck } from "./icons";
import { AxoScrollbar } from "./AxoScrollbar";
import { useDialogFocusTrap } from "../utils/use-dialog-focus-trap";

export interface FloatingMenuRect {
  top: number;
  bottom: number;
  left: number;
  right: number;
  width?: number;
  height?: number;
}

export function computeFloatingMenuPosition(
  triggerRect: Pick<FloatingMenuRect, "top" | "bottom" | "left" | "right">,
  menuSize: { width: number; height: number },
  viewport: { width: number; height: number },
  options: { gap?: number; margin?: number; headerClearance?: number } = {},
): { left: number; top: number; flippedUp: boolean; maxHeight: number } {
  const gap = options.gap ?? 6;
  const margin = options.margin ?? 12;
  const headerClearance = options.headerClearance ?? 56;
  const safeTop = Math.max(margin, headerClearance + 4);
  const measuredW = Math.max(180, menuSize.width || 274);
  const effectiveW = Math.min(measuredW, Math.max(180, viewport.width - margin * 2));
  const left = Math.max(
    margin,
    Math.min(viewport.width - effectiveW - margin, triggerRect.right - effectiveW),
  );
  const spaceBelow = viewport.height - margin - (triggerRect.bottom + gap);
  const spaceAbove = triggerRect.top - gap - safeTop;
  const measuredH = Math.max(48, menuSize.height || 220);
  const openUp = measuredH > spaceBelow && spaceAbove > spaceBelow;
  if (openUp) {
    const avail = Math.max(120, spaceAbove);
    const effectiveH = Math.min(measuredH, avail);
    const top = Math.max(safeTop, triggerRect.top - effectiveH - gap);
    return {
      left: Math.round(left),
      top: Math.round(top),
      flippedUp: true,
      maxHeight: Math.round(avail),
    };
  }
  const avail = Math.max(120, spaceBelow);
  const effectiveH = Math.min(measuredH, avail);
  const top = Math.max(
    safeTop,
    Math.min(viewport.height - margin - effectiveH, triggerRect.bottom + gap),
  );
  return {
    left: Math.round(left),
    top: Math.round(top),
    flippedUp: false,
    maxHeight: Math.round(avail),
  };
}

/* ── AdminWorkspaceView (#view-admin — HTML V2.7 P1–P6) ──────────────────── */

export const foldAdminSearchText = (value: string): string =>
  value
    .normalize("NFD")
    .replace(/[\u0300-\u036f]/g, "")
    .replace(/[\u0110\u0111]/g, "d")
    .toLowerCase();

async function extractAdminServerError(res: Response, fallback: string): Promise<string> {
  try {
    const body = (await res.json()) as { detail?: unknown; error?: unknown };
    if (typeof body?.detail === "string" && body.detail.trim()) return body.detail;
    if (typeof body?.error === "string" && body.error.trim()) return body.error;
  } catch {
    /* ignore non-JSON body */
  }
  return fallback;
}

type AdminConfirmActionType =
  | "grant_teacher"
  | "revert_student"
  | "lock"
  | "unlock"
  | "delete_account"
  | "reset_password"
  | "send_activation";

export function formatActivationInviteLabel(
  status?: AdminUserItem["activationInviteStatus"],
): string {
  switch (status) {
    case "queued":
      return "Yêu cầu gửi đã được tiếp nhận";
    case "accepted":
      return "Nhà cung cấp đã chấp nhận gửi";
    case "failed":
      return "Gửi thất bại";
    case "activated":
      return "Đã kích hoạt";
    default:
      return "Chưa gửi";
  }
}

export function sanitizeCsvFormulaCell(value: unknown): string {
  const raw = String(value ?? "");
  const safe = /^(?:[\s]*[=+\-@]|[\t\r\n])/.test(raw) ? `'${raw}` : raw;
  return `"${safe.replace(/"/g, '""')}"`;
}

export function sanitizeCsvDownloadFilename(
  contentDisposition: string,
  fallbackName: string,
): string {
  const safeFallback =
    fallbackName.replace(/[/\\"\x00-\x1f\x7f]/g, "").replace(/^\.+/, "").trim() || "export.csv";
  const extMatch = contentDisposition.match(/filename\*=UTF-8''([^;\s]+)/i);
  let candidate = "";
  if (extMatch?.[1]) {
    try {
      candidate = decodeURIComponent(extMatch[1]);
    } catch {
      candidate = extMatch[1];
    }
  } else {
    const fnMatch = contentDisposition.match(/filename="([^"]+)"|filename=([^;\s]+)/i);
    candidate = (fnMatch?.[1] ?? fnMatch?.[2] ?? "").trim();
  }
  const baseName = candidate.split(/[/\\]/).pop() ?? "";
  const cleaned = baseName
    .replace(/[\x00-\x1f\x7f"<>:|?*]/g, "")
    .replace(/^\.+/, "")
    .trim()
    .slice(0, 120);
  if (!cleaned || cleaned === "." || cleaned === "..") {
    return safeFallback;
  }
  return cleaned;
}

export function buildBulkErrorCsvContent(
  rows: ReadonlyArray<{
    rowNum: number;
    rawName: string;
    rawEmail: string;
    rawSchool: string;
    reason: string;
  }>,
): string {
  const header = "Số dòng,Họ và tên,Email,Trường/Đơn vị,Lý do lỗi";
  const sorted = [...rows].sort((a, b) => a.rowNum - b.rowNum);
  const lines = sorted.map((r) =>
    [
      r.rowNum,
      sanitizeCsvFormulaCell(r.rawName),
      sanitizeCsvFormulaCell(r.rawEmail),
      sanitizeCsvFormulaCell(r.rawSchool),
      sanitizeCsvFormulaCell(r.reason),
    ].join(","),
  );
  return [header, ...lines].join("\r\n");
}

export function getConfirmModalSpec(type: AdminConfirmActionType, targetUser: AdminUserItem): {
  title: string;
  desc: string;
  confirmLabel: string;
  toneClass: string;
  policyNote?: string;
} {
  const who = `${targetUser.name} (${targetUser.email})`;
  switch (type) {
    case "grant_teacher":
      return {
        title: "Cấp quyền giáo viên?",
        desc: `Tài khoản ${who} sẽ được nâng cấp lên vai trò Giáo viên (Đã xác minh) và áp dụng hạn mức Giáo viên mặc định.`,
        confirmLabel: "Cấp quyền giáo viên",
        toneClass: "btn-auth-primary",
      };
    case "revert_student":
      return {
        title: "Chuyển vai trò về Học sinh?",
        desc: `Tài khoản ${who} sẽ được chuyển từ Giáo viên về vai trò Học sinh và áp dụng lại hạn mức Học sinh mặc định.`,
        confirmLabel: "Chuyển về Học sinh",
        toneClass: "btn-confirm-danger",
      };
    case "lock":
      return {
        title: "Khóa tài khoản?",
        desc: `Tài khoản ${who} sẽ bị khóa tạm thời và toàn bộ phiên đăng nhập hiện tại sẽ bị thu hồi cho đến khi mở khóa lại.`,
        confirmLabel: "Khóa tài khoản",
        toneClass: "btn-confirm-danger",
      };
    case "unlock":
      return {
        title: "Mở khóa tài khoản?",
        desc: `Tài khoản ${who} sẽ được mở khóa để tiếp tục đăng nhập và sử dụng hệ thống bình thường.`,
        confirmLabel: "Mở khóa tài khoản",
        toneClass: "btn-auth-primary",
      };
    case "delete_account":
      return {
        title: "Xóa tài khoản?",
        desc: "",
        confirmLabel: "Xóa tài khoản",
        toneClass: "btn-confirm-danger",
        policyNote:
          "Thao tác này xóa vĩnh viễn tài khoản và dữ liệu sử dụng liên quan, không thể khôi phục. Nếu tài khoản đang gắn với lớp học, hệ thống sẽ chặn xóa để bảo vệ dữ liệu lớp.",
      };
    case "reset_password":
      return {
        title: "Yêu cầu đặt lại mật khẩu?",
        desc: `Tài khoản ${who} sẽ bị yêu cầu đổi mật khẩu ở lần đăng nhập kế tiếp. Thao tác này không tự gửi email đặt lại mật khẩu.`,
        confirmLabel: "Ghi nhận yêu cầu",
        toneClass: "btn-confirm-danger",
      };
    case "send_activation": {
      const isResend =
        targetUser.activationInviteStatus === "accepted" ||
        targetUser.activationInviteStatus === "failed";
      return {
        title: isResend ? "Gửi lại lời mời kích hoạt?" : "Gửi lời mời kích hoạt?",
        desc: `Hệ thống sẽ phát hành liên kết kích hoạt dùng một lần (không chứa mật khẩu) tới email ${targetUser.email}.`,
        confirmLabel: isResend ? "Gửi lại lời mời" : "Gửi lời mời kích hoạt",
        toneClass: "btn-auth-primary",
        policyNote:
          "Liên kết cho phép người nhận tự xác minh email và đặt mật khẩu đăng nhập lần đầu. Liên kết cũ chưa dùng (nếu có) sẽ tự động hết hiệu lực.",
      };
    }
  }
}

export interface AdminUserItem {
  id: number | string;
  name: string;
  email: string;
  username?: string | null;
  emailVerified?: boolean;
  role: "student" | "teacher" | "admin";
  status: "active" | "verified" | "pending_teacher" | "pending_activation" | "locked";
  activationInviteStatus?: "not_sent" | "queued" | "accepted" | "failed" | "activated" | null;
  activationInviteSentAt?: string | null;
  school: string;
  adminNote?: string;
  passwordResetRequestedAt?: string;
  joinedAt: string;
  joinedTs: number;
  dailyLimit: number;
  customDailyLimit?: number | null;
  tokenCap: number;
  usedToday: number;
  bonusQuotaToday?: number;
  tokensToday: string;
}

export interface AdminNotificationItem {
  eventKey: string;
  type: "teacher_request";
  userId: number | string;
  userName: string;
  userEmail: string;
  school: string;
  createdAt?: string | null;
  isRead: boolean;
  readAt?: string | null;
}

export interface AdminNotificationsPayload {
  items: AdminNotificationItem[];
  unreadCount: number;
  visibleCount: number;
  totalPendingCount: number;
}

export type AdminBulkActionType = "lock" | "unlock" | "delete_account" | "send_activation";

export function resolveAdminDotsActionScope(
  targetUser: AdminUserItem,
  selectedUsers: AdminUserItem[],
): {
  isBulkContext: boolean;
  bulkTargets: AdminUserItem[];
  eligibleLock: AdminUserItem[];
  eligibleUnlock: AdminUserItem[];
  eligibleDelete: AdminUserItem[];
  eligibleQuota: AdminUserItem[];
  eligibleActivation: AdminUserItem[];
} {
  const targetIsSelected = selectedUsers.some((u) => String(u.id) === String(targetUser.id));
  const isBulkContext = selectedUsers.length > 1 && targetIsSelected;
  const rawTargets = isBulkContext ? selectedUsers : [targetUser];
  const bulkTargets = rawTargets.filter((u) => u.role !== "admin");
  return {
    isBulkContext,
    bulkTargets,
    eligibleLock: bulkTargets.filter((u) => u.status !== "locked"),
    eligibleUnlock: bulkTargets.filter((u) => u.status === "locked"),
    eligibleDelete: bulkTargets,
    eligibleQuota: bulkTargets,
    eligibleActivation: bulkTargets.filter((u) => u.status === "pending_activation"),
  };
}

export function getBulkConfirmModalSpec(
  type: AdminBulkActionType,
  eligibleTargets: AdminUserItem[],
  skippedCount: number,
): {
  title: string;
  desc: string;
  confirmLabel: string;
  toneClass: string;
  skippedNote: string | null;
  policyNote: string;
  roleSummary: string;
} {
  const count = eligibleTargets.length;
  const students = eligibleTargets.filter((u) => u.role === "student").length;
  const teachers = eligibleTargets.filter((u) => u.role === "teacher").length;
  const roleParts: string[] = [];
  if (students > 0) roleParts.push(`Học sinh: ${students}`);
  if (teachers > 0) roleParts.push(`Giáo viên: ${teachers}`);
  const roleSummary = roleParts.join(" · ");

  if (type === "lock") {
    return {
      title: `Khóa ${count} tài khoản?`,
      desc: `Bạn đang chuẩn bị khóa tạm thời ${count} tài khoản đã chọn. Toàn bộ phiên đăng nhập đang mở của các tài khoản này sẽ bị thu hồi ngay.`,
      confirmLabel: `Khóa ${count} tài khoản`,
      toneClass: "btn-confirm-danger",
      skippedNote:
        skippedCount > 0 ? `${skippedCount} tài khoản đã khóa sẽ không bị thay đổi.` : null,
      policyNote: "Tài khoản bị khóa không thể đăng nhập hoặc gửi yêu cầu phân tích cho đến khi được mở khóa lại.",
      roleSummary,
    };
  }
  if (type === "unlock") {
    return {
      title: `Mở khóa ${count} tài khoản?`,
      desc: `Bạn đang chuẩn bị mở khóa ${count} tài khoản đang bị tạm khóa để người dùng có thể đăng nhập lại bình thường.`,
      confirmLabel: `Mở khóa ${count} tài khoản`,
      toneClass: "btn-auth-primary",
      skippedNote:
        skippedCount > 0 ? `${skippedCount} tài khoản chưa bị khóa sẽ không bị thay đổi.` : null,
      policyNote: "Các tài khoản sau khi mở khóa sẽ trở về trạng thái hoạt động tương ứng với vai trò hiện tại.",
      roleSummary,
    };
  }
  if (type === "send_activation") {
    return {
      title: `Gửi lời mời kích hoạt cho ${count} tài khoản?`,
      desc: `Hệ thống sẽ phát hành liên kết kích hoạt dùng một lần (không gửi mật khẩu) tới email của ${count} tài khoản đang chờ kích hoạt.`,
      confirmLabel: `Gửi ${count} lời mời`,
      toneClass: "btn-auth-primary",
      skippedNote:
        skippedCount > 0
          ? `${skippedCount} tài khoản đã kích hoạt hoặc đang bị khóa sẽ được bỏ qua.`
          : null,
      policyNote:
        "Chỉ các tài khoản ở trạng thái Chờ kích hoạt mới nhận được liên kết; hệ thống sẽ báo cáo trung thực số lượt được nhà cung cấp email chấp nhận hoặc thất bại.",
      roleSummary,
    };
  }
  return {
    title: `Xóa ${count} tài khoản?`,
    desc: "",
    confirmLabel: `Xóa ${count} tài khoản`,
    toneClass: "btn-confirm-danger",
    skippedNote: null,
    policyNote:
      `Thao tác này xóa vĩnh viễn ${count} tài khoản và dữ liệu sử dụng liên quan, không thể khôi phục. Nếu có tài khoản đang gắn với lớp học, toàn bộ thao tác sẽ bị chặn để bảo vệ dữ liệu lớp.`,
    roleSummary,
  };
}

interface AdminAuditLogItem {
  id: string;
  time: string;
  timestamp?: string;
  timeTs?: number;
  actor: string;
  action: string;
  target: string;
  detail: string;
  severity?: string;
}

interface BulkImportRowItem {
  rowNum: number;
  name: string;
  rawName: string;
  email: string;
  rawEmail: string;
  school: string;
  rawSchool: string;
  isValid: boolean;
  category: string;
  reason: string;
}

export interface AdminEmailReadinessInfo {
  provider?: string | null;
  enabled?: boolean;
  available?: boolean;
  senderDomain?: string | null;
  publicAppUrl?: string | null;
  publicAppUrlConfigured?: boolean;
  otpSecretConfigured?: boolean;
  issues?: string[];
  warnings?: string[];
}

export interface AdminRuntimeDiagnosticsInfo {
  hybridRouteMode?: string | null;
  extractionMode?: string | null;
  extractionBackend?: string | null;
  localOnlyMode?: boolean;
  localParserVersion?: string | null;
  localParserAvailable?: boolean;
  localSlmModel?: string | null;
  localSlmProvisioned?: boolean;
  localSlmLoaded?: boolean;
  engineVersion?: string | null;
  plannerVersion?: string | null;
  registryVersion?: string | null;
  externalAiProvider?: string | null;
  externalAiModel?: string | null;
  externalAiConfigured?: boolean;
  allowLiveAi?: boolean;
}

export interface AdminOverviewStatsFixture {
  configuredModelId?: string | null;
  totalAnalyses?: number;
  analysesToday?: number;
  analyses7d?: number;
  aiRequestsToday?: number;
  succeededRequests?: number;
  refusedRequests?: number;
  failedRequests?: number;
  succeeded7d?: number;
  refused7d?: number;
  failed7d?: number;
  cachedToday?: number;
  cached7d?: number;
  cachedTotal?: number;
  avgLatencyMs?: number | null;
  avgLatency7dMs?: number | null;
  totalHistoryEntries?: number | null;
  totalClasses?: number;
  totalSessions?: number;
  tokensMeasured?: boolean;
  tokensToday?: number | null;
  inputTokens7d?: number | null;
  outputTokens7d?: number | null;
  thoughtsTokens7d?: number | null;
  totalTokens7d?: number | null;
  aiServiceConfigured?: boolean | null;
  allowLiveAi?: boolean | null;
  localSlmReady?: boolean | null;
  runtimeDiagnostics?: AdminRuntimeDiagnosticsInfo | null;
  dbConnected?: boolean | null;
  dbLatencyMs?: number | null;
  alembicRevision?: string | null;
  alembicHead?: string | null;
  alembicUpToDate?: boolean | null;
  dbPoolSupported?: boolean;
  dbPool?: { size: number; checkedOut: number; overflow: number } | null;
  databaseDialect?: string | null;
  localOcrAvailable?: boolean | null;
  localOcrStatus?: string | null;
  emailReadiness?: AdminEmailReadinessInfo | null;
  emailDiagnostics?: {
    publicAppUrl?: string | null;
    publicAppUrlConfigured?: boolean;
    otpSecretConfigured?: boolean;
    warnings?: string[];
  } | null;
  totalSavedSimulations?: number | null;
  totalSharedSimulations?: number | null;
  totalActiveSessions?: number | null;
  quotaEnforcement?: {
    dailyRequestsEnforced: boolean;
    dailyTokensEnforced: boolean;
    rpmLimitEnforced: boolean;
    monthlyBudgetEnforced: boolean;
    autoCutoffEnforced: boolean;
  } | null;
  cachedProblems?: number | null;
  dailyBreakdown?: Array<{
    dateIso: string;
    dateLabel: string;
    totalRequests: number;
    succeededRequests: number;
    refusedRequests: number;
    failedRequests: number;
    cachedRequests?: number;
    avgLatencyMs: number | null;
    tokensMeasured: boolean;
    inputTokens: number | null;
    outputTokens: number | null;
    thoughtsTokens: number | null;
    totalTokens: number | null;
  }>;
  roleQuotaSummary?: {
    student: { count: number; usedToday: number; dailyLimitDefault: number };
    teacher: { count: number; usedToday: number; dailyLimitDefault: number };
    admin: { count: number; usedToday: number; dailyLimitDefault: number };
  } | null;
  notifications?: AdminNotificationsPayload;
}

export interface AdminDailyTelemetryItem {
  dateIso: string;
  dateLabel: string;
  totalRequests: number;
  succeededRequests: number;
  refusedRequests: number;
  failedRequests: number;
  cachedRequests?: number;
  avgLatencyMs: number | null;
  tokensMeasured: boolean;
  inputTokens: number | null;
  outputTokens: number | null;
  thoughtsTokens: number | null;
  totalTokens: number | null;
}

export interface AdminAnalyticsChartDay extends AdminDailyTelemetryItem {
  weekdayShort: string;
  shortDate: string;
  xAxisLabel: string;
  succeededHeightPct: number;
  refusedHeightPct: number;
  failedHeightPct: number;
  ariaLabel: string;
}

export interface AdminAnalyticsChartModel {
  hasActivity: boolean;
  maxTick: number;
  midTick: number;
  yTicks: [number, number, number];
  days: AdminAnalyticsChartDay[];
}

const VI_WEEKDAY_SHORT = ["CN", "T2", "T3", "T4", "T5", "T6", "T7"] as const;

export function formatAdminLatency(ms: number | null | undefined): string | null {
  if (ms === null || ms === undefined || !Number.isFinite(ms) || ms < 0) {
    return null;
  }
  if (ms >= 1000) {
    return `${(ms / 1000).toLocaleString("vi-VN", {
      minimumFractionDigits: 1,
      maximumFractionDigits: 2,
    })} giây`;
  }
  return `${Math.round(ms).toLocaleString("vi-VN")} ms`;
}

function computeNiceHalfTick(peakBarValue: number): number {
  const padded = Math.max(2, Math.ceil(peakBarValue * 1.1));
  const rawHalf = Math.max(1, Math.ceil(padded / 2));
  if (rawHalf <= 6) return rawHalf;
  const exp = Math.pow(10, Math.floor(Math.log10(rawHalf)));
  const norm = rawHalf / exp;
  const steps = [1, 1.2, 1.5, 2, 2.5, 3, 4, 5, 6, 8, 10];
  const chosen = steps.find((s) => s >= norm) ?? 10;
  return Math.max(1, Math.round(chosen * exp));
}

function parseIsoUtcParts(dateIso: string): { year: number; month: number; day: number } | null {
  const m = /^(\d{4})-(\d{2})-(\d{2})$/.exec(dateIso.trim());
  if (!m) return null;
  return { year: Number(m[1]), month: Number(m[2]), day: Number(m[3]) };
}

function formatIsoDayMeta(dateIso: string, fallbackLabel?: string) {
  const parts = parseIsoUtcParts(dateIso);
  if (!parts) {
    return {
      weekdayShort: "",
      shortDate: fallbackLabel ?? dateIso,
      dateLabel: fallbackLabel ?? dateIso,
      xAxisLabel: fallbackLabel ?? dateIso,
    };
  }
  const utc = new Date(Date.UTC(parts.year, parts.month - 1, parts.day));
  const weekdayShort = VI_WEEKDAY_SHORT[utc.getUTCDay()] ?? "";
  const dd = String(parts.day).padStart(2, "0");
  const mm = String(parts.month).padStart(2, "0");
  const shortDate = `${dd}/${mm}`;
  const dateLabel = fallbackLabel || `${dd}/${mm}/${parts.year}`;
  return {
    weekdayShort,
    shortDate,
    dateLabel,
    xAxisLabel: weekdayShort ? `${weekdayShort} (${shortDate})` : shortDate,
  };
}

export function buildAdminAnalyticsChartModel(
  dailyBreakdown: AdminDailyTelemetryItem[],
  analyses7d: number,
): AdminAnalyticsChartModel {
  const sorted = [...dailyBreakdown].sort((a, b) => a.dateIso.localeCompare(b.dateIso));
  let normalizedSeven: AdminDailyTelemetryItem[] = [];

  if (sorted.length >= 7) {
    normalizedSeven = sorted.slice(-7);
  } else if (sorted.length > 0) {
    const byIso = new Map(sorted.map((item) => [item.dateIso, item]));
    const latestParts = parseIsoUtcParts(sorted[sorted.length - 1].dateIso);
    if (latestParts) {
      const anchorMs = Date.UTC(latestParts.year, latestParts.month - 1, latestParts.day);
      for (let offset = 6; offset >= 0; offset -= 1) {
        const dt = new Date(anchorMs - offset * 86_400_000);
        const yyyy = dt.getUTCFullYear();
        const mm = String(dt.getUTCMonth() + 1).padStart(2, "0");
        const dd = String(dt.getUTCDate()).padStart(2, "0");
        const iso = `${yyyy}-${mm}-${dd}`;
        const existing = byIso.get(iso);
        normalizedSeven.push(
          existing ?? {
            dateIso: iso,
            dateLabel: `${dd}/${mm}/${yyyy}`,
            totalRequests: 0,
            succeededRequests: 0,
            refusedRequests: 0,
            failedRequests: 0,
            avgLatencyMs: null,
            tokensMeasured: false,
            inputTokens: null,
            outputTokens: null,
            thoughtsTokens: null,
            totalTokens: null,
          },
        );
      }
    } else {
      normalizedSeven = sorted;
    }
  }

  const totalFromDays = normalizedSeven.reduce((acc, d) => acc + d.totalRequests, 0);
  const hasActivity = analyses7d > 0 || totalFromDays > 0;
  const peakBarValue = normalizedSeven.reduce(
    (acc, d) => Math.max(acc, d.succeededRequests, d.refusedRequests, d.failedRequests),
    0,
  );
  const midTick = hasActivity ? computeNiceHalfTick(peakBarValue) : 2;
  const maxTick = midTick * 2;

  const days: AdminAnalyticsChartDay[] = normalizedSeven.map((d) => {
    const meta = formatIsoDayMeta(d.dateIso, d.dateLabel);
    const succeededHeightPct =
      d.succeededRequests > 0
        ? Math.min(100, Number(((d.succeededRequests / maxTick) * 100).toFixed(2)))
        : 0;
    const refusedHeightPct =
      d.refusedRequests > 0
        ? Math.min(100, Number(((d.refusedRequests / maxTick) * 100).toFixed(2)))
        : 0;
    const failedHeightPct =
      d.failedRequests > 0
        ? Math.min(100, Number(((d.failedRequests / maxTick) * 100).toFixed(2)))
        : 0;
    const failedSuffix =
      d.failedRequests > 0
        ? `, ${d.failedRequests.toLocaleString("vi-VN")} lỗi xử lý`
        : "";
    const ariaLabel = `Ngày ${meta.dateLabel}: Tổng ${d.totalRequests.toLocaleString("vi-VN")} yêu cầu, ${d.succeededRequests.toLocaleString("vi-VN")} xử lý thành công, ${d.refusedRequests.toLocaleString("vi-VN")} từ chối an toàn${failedSuffix}`;
    return {
      ...d,
      dateLabel: meta.dateLabel,
      weekdayShort: meta.weekdayShort,
      shortDate: meta.shortDate,
      xAxisLabel: meta.xAxisLabel,
      succeededHeightPct,
      refusedHeightPct,
      failedHeightPct,
      ariaLabel,
    };
  });

  return {
    hasActivity,
    maxTick,
    midTick,
    yTicks: [maxTick, midTick, 0],
    days,
  };
}

export type AdminPaginationItem =
  | { type: "page"; page: number }
  | { type: "ellipsis"; key: string };

export function computeAdminPagination(
  totalItems: number,
  pageSize: number,
  currentPage: number,
) {
  const safeTotalItems = Math.max(0, Math.floor(totalItems));
  const safePageSize = Math.max(1, Math.floor(pageSize));
  const totalPages = Math.max(1, Math.ceil(safeTotalItems / safePageSize));
  const safePage = Math.min(Math.max(1, Math.floor(currentPage)), totalPages);
  const startIndex = safeTotalItems === 0 ? 0 : (safePage - 1) * safePageSize;
  const endIndex =
    safeTotalItems === 0 ? 0 : Math.min(safeTotalItems, startIndex + safePageSize);
  return {
    totalItems: safeTotalItems,
    pageSize: safePageSize,
    totalPages,
    safePage,
    startIndex,
    endIndex,
    hasMultiplePages: totalPages > 1,
  };
}

export function buildAdminPaginationItems(
  totalPages: number,
  currentPage: number,
): AdminPaginationItem[] {
  const safeTotal = Math.max(1, Math.floor(totalPages));
  if (safeTotal <= 1) return [];
  const safePage = Math.min(Math.max(1, Math.floor(currentPage)), safeTotal);
  if (safeTotal <= 7) {
    return Array.from({ length: safeTotal }, (_, i) => ({ type: "page", page: i + 1 }));
  }
  const anchors = new Set<number>([1, safeTotal, safePage - 1, safePage, safePage + 1]);
  if (safePage <= 2) {
    anchors.add(2);
    anchors.add(3);
  } else if (safePage >= safeTotal - 1) {
    anchors.add(safeTotal - 2);
    anchors.add(safeTotal - 1);
  }
  const sorted = [...anchors]
    .filter((p) => p >= 1 && p <= safeTotal)
    .sort((a, b) => a - b);
  const items: AdminPaginationItem[] = [];
  for (let i = 0; i < sorted.length; i++) {
    const p = sorted[i];
    if (i > 0) {
      const prev = sorted[i - 1];
      if (p - prev === 2) {
        items.push({ type: "page", page: prev + 1 });
      } else if (p - prev > 2) {
        items.push({ type: "ellipsis", key: `ellipsis-${prev}-${p}` });
      }
    }
    items.push({ type: "page", page: p });
  }
  return items;
}

export function AdminAccountsPaginationBar({
  totalItems,
  pageSize,
  currentPage,
  pageSizeOpen,
  selectedCount = 0,
  unavailableLabel,
  onClearSelection,
  onTogglePageSize,
  onSelectPageSize,
  onPageChange,
}: {
  totalItems: number;
  pageSize: number;
  currentPage: number;
  pageSizeOpen: boolean;
  selectedCount?: number;
  unavailableLabel?: string;
  onClearSelection?: () => void;
  onTogglePageSize: (e: React.MouseEvent<HTMLButtonElement>) => void;
  onSelectPageSize: (size: number) => void;
  onPageChange: (page: number) => void;
}) {
  const {
    totalPages,
    safePage,
    startIndex,
    endIndex,
    hasMultiplePages,
  } = computeAdminPagination(totalItems, pageSize, currentPage);

  return (
    <div className="admin-pagination-bar" id="admin-accounts-pagination">
      <div className="admin-pagination-info" id="admin-pagination-summary">
        {totalItems === 0 ? (
          unavailableLabel || "0 tài khoản"
        ) : (
          <>
            <strong>
              {startIndex + 1}–{endIndex}
            </strong>{" "}
            trên <strong>{totalItems}</strong> tài khoản
          </>
        )}
        {selectedCount > 0 && (
          <span className="admin-selection-inline-meta" id="admin-selection-count-badge" role="status" aria-live="polite">
            <span className="admin-selection-inline-sep" aria-hidden="true">·</span>
            <span>
              Đã chọn <strong>{selectedCount}</strong> tài khoản
            </span>
            {onClearSelection && (
              <button
                type="button"
                className="btn-admin-selection-clear"
                id="btn-clear-account-selection"
                onClick={onClearSelection}
              >
                Bỏ chọn
              </button>
            )}
          </span>
        )}
      </div>
      <div className="admin-pagination-controls">
        <div className="admin-page-size-wrap" id="admin-page-size-wrap">
          <div
            className={`admin-page-size-dropdown${pageSizeOpen ? " open" : ""}`}
            id="admin-page-size-dropdown"
          >
            <button
              type="button"
              id="admin-page-size-select"
              className={`admin-page-size-select admin-page-size-trigger${pageSizeOpen ? " is-open" : ""}`}
              aria-haspopup="listbox"
              aria-expanded={pageSizeOpen}
              aria-label={`Số dòng mỗi trang: ${pageSize} / trang`}
              aria-controls="admin-page-size-listbox"
              onClick={onTogglePageSize}
            >
              <span className="admin-page-size-value" id="admin-page-size-value">
                {pageSize} / trang
              </span>
              <svg className="admin-page-size-caret" viewBox="0 0 24 24" aria-hidden="true">
                <polyline points="6 9 12 15 18 9" />
              </svg>
            </button>
            <div
              id="admin-page-size-listbox"
              className={`admin-page-size-listbox${pageSizeOpen ? " open" : ""}`}
              role="listbox"
              aria-label="Chọn số dòng mỗi trang"
              tabIndex={-1}
              onClick={(e) => e.stopPropagation()}
            >
              {[10, 20, 50].map((sz) => (
                <button
                  key={sz}
                  type="button"
                  role="option"
                  id={`admin-page-size-opt-${sz}`}
                  className={`admin-page-size-option${pageSize === sz ? " is-selected active" : ""}`}
                  data-page-size-opt={sz}
                  aria-selected={pageSize === sz}
                  onClick={() => onSelectPageSize(sz)}
                >
                  <span className="opt-label">{sz} / trang</span>
                  <svg className="opt-check-svg" viewBox="0 0 24 24" aria-hidden="true">
                    <polyline points="20 6 9 17 4 12" />
                  </svg>
                </button>
              ))}
            </div>
          </div>
        </div>

        {hasMultiplePages && (
          <div
            className="admin-page-nav-group"
            id="admin-page-nav-group"
            role="navigation"
            aria-label="Phân trang danh sách tài khoản"
          >
            <button
              type="button"
              className="btn-page-nav is-icon-only"
              id="btn-page-prev"
              disabled={safePage <= 1}
              aria-label="Trang trước"
              title="Trang trước"
              onClick={() => onPageChange(Math.max(1, safePage - 1))}
            >
              <svg className="page-nav-ico" viewBox="0 0 24 24" aria-hidden="true">
                <polyline points="15 18 9 12 15 6" />
              </svg>
            </button>
            <span className="admin-page-indicator" id="admin-page-indicator" aria-live="polite">
              <strong>{safePage}</strong> / {totalPages}
            </span>
            <button
              type="button"
              className="btn-page-nav is-icon-only"
              id="btn-page-next"
              disabled={safePage >= totalPages}
              aria-label="Trang sau"
              title="Trang sau"
              onClick={() => onPageChange(Math.min(totalPages, safePage + 1))}
            >
              <svg className="page-nav-ico" viewBox="0 0 24 24" aria-hidden="true">
                <polyline points="9 18 15 12 9 6" />
              </svg>
            </button>
          </div>
        )}
      </div>
    </div>
  );
}

export type AdminOverviewFailureKind =
  | "disconnected"
  | "service_unavailable"
  | "query_failed"
  | "auth_error";

export type AdminDataLoadState =
  | "loading"
  | "ready"
  | "disconnected"
  | "service_unavailable"
  | "query_failed"
  | "auth_error";

export function resolveAdminDataLoadState(params: {
  overviewLoaded: boolean;
  overviewLoading: boolean;
  overviewError: string | null;
  overviewFailureKind: AdminOverviewFailureKind | null;
  dbConnected: boolean | null;
}): {
  state: AdminDataLoadState;
  isInitialLoading: boolean;
  showLoadErrPlaceholder: boolean;
  dataUnavailable: boolean;
  bannerTitle: string | null;
  unavailableShortLabel: string;
} {
  const { overviewLoaded, overviewLoading, overviewError, overviewFailureKind, dbConnected } = params;
  if (!overviewLoaded && overviewError) {
    const kind: AdminOverviewFailureKind = overviewFailureKind ?? "query_failed";
    const bannerTitle =
      kind === "disconnected"
        ? "Mất kết nối tới máy chủ quản trị"
        : kind === "service_unavailable"
          ? "Dịch vụ quản trị tạm thời không khả dụng"
          : kind === "auth_error"
            ? "Phiên quản trị cần xác thực lại"
            : "Truy vấn dữ liệu quản trị thất bại";
    const unavailableShortLabel =
      kind === "disconnected"
        ? "Không có dữ liệu máy chủ (mất kết nối)"
        : kind === "service_unavailable"
          ? "Không có dữ liệu máy chủ (dịch vụ tạm gián đoạn)"
          : kind === "auth_error"
            ? "Không có dữ liệu máy chủ (cần đăng nhập lại)"
            : "Không có dữ liệu máy chủ (lỗi truy vấn)";
    return {
      state: kind,
      isInitialLoading: false,
      showLoadErrPlaceholder: true,
      dataUnavailable: true,
      bannerTitle,
      unavailableShortLabel,
    };
  }
  if (!overviewLoaded) {
    return {
      state: "loading",
      isInitialLoading: overviewLoading || !overviewError,
      showLoadErrPlaceholder: false,
      dataUnavailable: true,
      bannerTitle: null,
      unavailableShortLabel: "Đang tải dữ liệu...",
    };
  }
  if (overviewError) {
    const kind: AdminOverviewFailureKind = overviewFailureKind ?? "query_failed";
    const bannerTitle =
      kind === "disconnected"
        ? "Mất kết nối tới máy chủ quản trị"
        : kind === "service_unavailable"
          ? "Dịch vụ quản trị tạm thời không khả dụng"
          : kind === "auth_error"
            ? "Phiên quản trị cần xác thực lại"
            : "Truy vấn dữ liệu quản trị thất bại";
    return {
      state: kind,
      isInitialLoading: false,
      showLoadErrPlaceholder: false,
      dataUnavailable: false,
      bannerTitle,
      unavailableShortLabel: "Không có dữ liệu máy chủ",
    };
  }
  if (dbConnected === false) {
    return {
      state: "query_failed",
      isInitialLoading: false,
      showLoadErrPlaceholder: false,
      dataUnavailable: false,
      bannerTitle: "Truy vấn cơ sở dữ liệu gặp lỗi",
      unavailableShortLabel: "Lỗi truy vấn CSDL",
    };
  }
  return {
    state: "ready",
    isInitialLoading: false,
    showLoadErrPlaceholder: false,
    dataUnavailable: false,
    bannerTitle: null,
    unavailableShortLabel: "Không có dữ liệu máy chủ",
  };
}

export function AdminWorkspaceView({
  initialTab = "overview",
  initialOverviewFixture,
  initialUsersFixture,
}: {
  initialTab?: "overview" | "accounts" | "analytics" | "audit";
  initialOverviewFixture?: AdminOverviewStatsFixture;
  initialUsersFixture?: AdminUserItem[];
} = {}) {
  const user = useAuthStore((s) => s.user);
  const resolved = useAuthStore((s) => s.resolved);
  const logout = useAuthStore((s) => s.logout);
  const goHome = useAppStore((s) => s.goHome);
  const setView = useAppStore((s) => s.setView);
  const openAccountModal = useAppStore((s) => s.openAccountModal);

  const [adminTab, setAdminTab] = useState<"overview" | "accounts" | "analytics" | "audit">(
    initialTab,
  );
  const [sidebarCollapsed, setSidebarCollapsed] = useState(false);
  const [mobileDrawerOpen, setMobileDrawerOpen] = useState(false);

  const [notifOpen, setNotifOpen] = useState(false);
  const [serverNotifications, setServerNotifications] = useState<AdminNotificationsPayload | null>(
    () => initialOverviewFixture?.notifications ?? null,
  );
  const [notifItemMenuKey, setNotifItemMenuKey] = useState<string | null>(null);
  const [notifBusyKey, setNotifBusyKey] = useState<string | null>(null);
  const [accMenuOpen, setAccMenuOpen] = useState(false);
  const [addAccMenuOpen, setAddAccMenuOpen] = useState(false);
  const [filterOpen, setFilterOpen] = useState(false);
  const [pageSizeOpen, setPageSizeOpen] = useState(false);

  const [searchQuery, setSearchQuery] = useState("");
  const [roleFilter, setRoleFilter] = useState<"all" | "student" | "teacher" | "admin">("all");
  const [statusFilter, setStatusFilter] = useState<
    "all" | "active" | "pending_teacher" | "pending_activation" | "locked"
  >("all");
  const [pageSize, setPageSize] = useState(10);
  const [currentPage, setCurrentPage] = useState(1);

  const [sortState, setSortState] = useState<{ field: string; dir: "asc" | "desc" }>({
    field: "joinedTs",
    dir: "desc",
  });
  const [pendingSort, setPendingSort] = useState<{ field: string; dir: "asc" | "desc" }>({
    field: "joinedTs",
    dir: "asc",
  });
  const [auditSort, setAuditSort] = useState<{ field: string; dir: "asc" | "desc" }>({
    field: "timeTs",
    dir: "desc",
  });
  const [analyticsSort, setAnalyticsSort] = useState<{ field: string; dir: "asc" | "desc" }>({
    field: "dateIso",
    dir: "desc",
  });
  const [activeChartDayIso, setActiveChartDayIso] = useState<string | null>(null);

  const [users, setUsers] = useState<AdminUserItem[]>(() => initialUsersFixture ?? []);
  const [auditLogs, setAuditLogs] = useState<AdminAuditLogItem[]>([]);
  const [overviewStats, setOverviewStats] = useState<{
    configuredModelId: string | null;
    totalAnalyses: number;
    analysesToday: number;
    analyses7d: number;
    aiRequestsToday: number;
    succeededRequests: number;
    refusedRequests: number;
    failedRequests: number;
    succeeded7d: number;
    refused7d: number;
    failed7d: number;
    cachedToday: number;
    cached7d: number;
    cachedTotal: number;
    avgLatencyMs: number | null;
    avgLatency7dMs: number | null;
    totalHistoryEntries: number | null;
    totalClasses: number;
    totalSessions: number;
    tokensMeasured: boolean;
    tokensToday: number | null;
    inputTokens7d: number | null;
    outputTokens7d: number | null;
    thoughtsTokens7d: number | null;
    totalTokens7d: number | null;
    aiServiceConfigured: boolean | null;
    allowLiveAi: boolean | null;
    localSlmReady: boolean | null;
    runtimeDiagnostics: AdminRuntimeDiagnosticsInfo | null;
    dbConnected: boolean | null;
    dbLatencyMs: number | null;
    alembicRevision: string | null;
    alembicHead: string | null;
    alembicUpToDate: boolean | null;
    dbPoolSupported: boolean | null;
    dbPool: { size: number; checkedOut: number; overflow: number } | null;
    databaseDialect: string | null;
    localOcrAvailable: boolean | null;
    localOcrStatus: string | null;
    emailReadiness: AdminEmailReadinessInfo | null;
    emailDiagnostics?: {
      publicAppUrl?: string | null;
      publicAppUrlConfigured?: boolean;
      otpSecretConfigured?: boolean;
      warnings?: string[];
    } | null;
    totalSavedSimulations: number | null;
    totalSharedSimulations: number | null;
    totalActiveSessions: number | null;
    quotaEnforcement: {
      dailyRequestsEnforced: boolean;
      dailyTokensEnforced: boolean;
      rpmLimitEnforced: boolean;
      monthlyBudgetEnforced: boolean;
      autoCutoffEnforced: boolean;
    } | null;
    cachedProblems: number | null;
    dailyBreakdown: Array<{
      dateIso: string;
      dateLabel: string;
      totalRequests: number;
      succeededRequests: number;
      refusedRequests: number;
      failedRequests: number;
      cachedRequests?: number;
      avgLatencyMs: number | null;
      tokensMeasured: boolean;
      inputTokens: number | null;
      outputTokens: number | null;
      thoughtsTokens: number | null;
      totalTokens: number | null;
    }>;
    roleQuotaSummary: {
      student: { count: number; usedToday: number; dailyLimitDefault: number };
      teacher: { count: number; usedToday: number; dailyLimitDefault: number };
      admin: { count: number; usedToday: number; dailyLimitDefault: number };
    } | null;
  }>(() => ({
    configuredModelId: null,
    totalAnalyses: 0,
    analysesToday: 0,
    analyses7d: 0,
    aiRequestsToday: 0,
    succeededRequests: 0,
    refusedRequests: 0,
    failedRequests: 0,
    succeeded7d: 0,
    refused7d: 0,
    failed7d: 0,
    cachedToday: 0,
    cached7d: 0,
    cachedTotal: 0,
    avgLatencyMs: null,
    avgLatency7dMs: null,
    totalHistoryEntries: null,
    totalClasses: 0,
    totalSessions: 0,
    tokensMeasured: false,
    tokensToday: null,
    inputTokens7d: null,
    outputTokens7d: null,
    thoughtsTokens7d: null,
    totalTokens7d: null,
    aiServiceConfigured: null,
    allowLiveAi: null,
    localSlmReady: null,
    runtimeDiagnostics: null,
    dbConnected: null,
    dbLatencyMs: null,
    alembicRevision: null,
    alembicHead: null,
    alembicUpToDate: null,
    dbPoolSupported: null,
    dbPool: null,
    databaseDialect: null,
    localOcrAvailable: null,
    localOcrStatus: null,
    emailReadiness: null,
    emailDiagnostics: null,
    totalSavedSimulations: null,
    totalSharedSimulations: null,
    totalActiveSessions: null,
    quotaEnforcement: null,
    cachedProblems: null,
    dailyBreakdown: [],
    roleQuotaSummary: null,
    ...initialOverviewFixture,
  }));

  const [quotaConfig, setQuotaConfig] = useState({
    studentDailyRequests: 15,
    teacherDailyRequests: 80,
    guestTrialLimit: 3,
    studentDailyTokens: 45000,
    teacherDailyTokens: 240000,
    studentRatePerMin: 4,
    teacherRatePerMin: 10,
    vndBudgetRaw: "",
    autoCutoffEnabled: true,
    allowNewRegistrations: true,
    maintenanceMode: false,
  });

  const [quotaDraft, setQuotaDraft] = useState(quotaConfig);
  const [sysDiscardConfirmOpen, setSysDiscardConfirmOpen] = useState(false);
  const [auditSearch, setAuditSearch] = useState("");
  const [auditSeverityFilter, setAuditSeverityFilter] = useState<"all" | "info" | "warning" | "danger">("all");
  const [auditPage, setAuditPage] = useState(1);

  const [dotsMenu, setDotsMenu] = useState<{
    userId: number | string;
    triggerEl: HTMLButtonElement | null;
  } | null>(null);
  const [dotsMenuPos, setDotsMenuPos] = useState<{
    left: number;
    top: number;
    flippedUp: boolean;
    maxHeight: number;
  } | null>(null);
  const dotsMenuRef = useRef<HTMLDivElement | null>(null);
  const adminMainRef = useRef<HTMLDivElement | null>(null);
  const [mainScrolled, setMainScrolled] = useState(false);

  const [detailUser, setDetailUser] = useState<AdminUserItem | null>(null);
  const [detailEditMode, setDetailEditMode] = useState(false);
  const [detailEditName, setDetailEditName] = useState("");
  const [detailEditSchool, setDetailEditSchool] = useState("");
  const [detailEditNote, setDetailEditNote] = useState("");
  const [detailEditSaving, setDetailEditSaving] = useState(false);
  const [detailEditErr, setDetailEditErr] = useState("");
  const [detailMobileMenuOpen, setDetailMobileMenuOpen] = useState(false);
  const detailTriggerRef = useRef<HTMLElement | null>(null);
  const confirmTriggerRef = useRef<HTMLElement | null>(null);
  const quotaTriggerRef = useRef<HTMLElement | null>(null);
  const [selectedAccountIds, setSelectedAccountIds] = useState<string[]>([]);
  const selectAllCheckboxRef = useRef<HTMLInputElement | null>(null);
  const [quotaModalTargets, setQuotaModalTargets] = useState<AdminUserItem[] | null>(null);
  const [quotaInputVal, setQuotaInputVal] = useState("15");
  const [quotaBonusVal, setQuotaBonusVal] = useState("0");
  const [quotaInputErr, setQuotaInputErr] = useState("");
  const [confirmExpandTargets, setConfirmExpandTargets] = useState(false);

  const openQuotaModal = useCallback(
    (targets: AdminUserItem[], triggerEl?: HTMLElement | null) => {
      if (targets.length === 0) return;
      quotaTriggerRef.current =
        triggerEl ?? (typeof document !== "undefined" ? (document.activeElement as HTMLElement | null) : null);
      const first = targets[0];
      const roleDef =
        first.role === "admin"
          ? 500
          : first.role === "teacher"
            ? quotaConfig.teacherDailyRequests
            : quotaConfig.studentDailyRequests;
      const initialVal = String(first.dailyLimit || roleDef);
      setQuotaInputErr("");
      setQuotaModalTargets(targets);
      setQuotaInputVal(initialVal);
      setQuotaBonusVal(String(Math.max(0, Number(first.bonusQuotaToday) || 0)));
    },
    [quotaConfig.studentDailyRequests, quotaConfig.teacherDailyRequests],
  );

  const closeQuotaModal = useCallback(() => {
    setQuotaModalTargets(null);
    setQuotaInputErr("");
    const trigger = quotaTriggerRef.current;
    quotaTriggerRef.current = null;
    if (trigger && document.contains(trigger)) {
      requestAnimationFrame(() => trigger.focus());
    }
  }, []);

  const [confirmAction, setConfirmAction] = useState<
    | {
        mode: "single";
        type: AdminConfirmActionType;
        user: AdminUserItem;
      }
    | {
        mode: "bulk";
        type: AdminBulkActionType;
        targets: AdminUserItem[];
        skippedCount: number;
      }
    | null
  >(null);

  const openConfirmModal = useCallback(
    (
      next:
        | {
            mode: "single";
            type: AdminConfirmActionType;
            user: AdminUserItem;
          }
        | {
            mode: "bulk";
            type: AdminBulkActionType;
            targets: AdminUserItem[];
            skippedCount: number;
          },
      triggerEl?: HTMLElement | null,
    ) => {
      confirmTriggerRef.current =
        triggerEl ?? (typeof document !== "undefined" ? (document.activeElement as HTMLElement | null) : null);
      setConfirmExpandTargets(false);
      setConfirmAction(next);
    },
    [],
  );

  const closeConfirmModal = useCallback(() => {
    setConfirmAction(null);
    setConfirmExpandTargets(false);
    const trigger = confirmTriggerRef.current;
    confirmTriggerRef.current = null;
    if (trigger && document.contains(trigger)) {
      requestAnimationFrame(() => trigger.focus());
    }
  }, []);

  const [createUserOpen, setCreateUserOpen] = useState(false);
  const [newUserName, setNewUserName] = useState("");
  const [newUserEmail, setNewUserEmail] = useState("");
  const [newUserSchool, setNewUserSchool] = useState("");
  const [newUserNote, setNewUserNote] = useState("");
  const [createUserErr, setCreateUserErr] = useState("");

  const [bulkImportOpen, setBulkImportOpen] = useState(false);
  const [bulkStep, setBulkStep] = useState<1 | 2 | 3 | 4 | "result">(1);
  const [bulkFileName, setBulkFileName] = useState("");
  const [bulkFileSize, setBulkFileSize] = useState("");
  const [bulkFileExt, setBulkFileExt] = useState("");
  const [bulkRows, setBulkRows] = useState<BulkImportRowItem[]>([]);
  const [bulkServerErrors, setBulkServerErrors] = useState<
    Array<{ rowNum: number; rawName: string; rawEmail: string; rawSchool: string; reason: string }>
  >([]);
  const [bulkFilter, setBulkFilter] = useState<"all" | "valid" | "error">("all");
  const [bulkPreviewPage, setBulkPreviewPage] = useState(1);
  const [bulkErrorMsg, setBulkErrorMsg] = useState("");
  const [bulkStep4Error, setBulkStep4Error] = useState("");
  const [bulkDragOver, setBulkDragOver] = useState(false);
  const bulkFileInputRef = useRef<HTMLInputElement | null>(null);
  const previewTableRef = useRef<HTMLDivElement | null>(null);
  const [bulkResult, setBulkResult] = useState<{
    totalRecords: number;
    createdCount: number;
    errorCount: number;
    operatedAt: string;
    createdUserIds: number[];
    inviteSummary?: string | null;
    inviteTone?: "default" | "success" | "warn" | "danger";
  } | null>(null);
  const [bulkInviteSending, setBulkInviteSending] = useState(false);

  const hasInitialFixture =
    initialOverviewFixture !== undefined || initialUsersFixture !== undefined;
  const [sysSettingsOpen, setSysSettingsOpen] = useState(false);
  const [sysSettingsTab, setSysSettingsTab] = useState<"quotas" | "service">("quotas");
  const [overviewLoading, setOverviewLoading] = useState(
    () => !hasInitialFixture && Boolean(user && user.role === "admin"),
  );
  const [overviewError, setOverviewError] = useState<string | null>(null);
  const [overviewFailureKind, setOverviewFailureKind] =
    useState<AdminOverviewFailureKind | null>(null);
  const [overviewLoaded, setOverviewLoaded] = useState(hasInitialFixture);
  const [isMutating, setIsMutating] = useState(false);
  const [createSubmitting, setCreateSubmitting] = useState(false);
  const [quotaSaving, setQuotaSaving] = useState(false);
  const [bulkSubmitting, setBulkSubmitting] = useState(false);
  const [sysSaving, setSysSaving] = useState(false);
  const [numDrafts, setNumDrafts] = useState<Partial<Record<
    "studentDailyRequests" | "teacherDailyRequests" | "guestTrialLimit",
    string
  >>>({});
  const overviewAbortRef = useRef<AbortController | null>(null);
  const detailModalRef = useRef<HTMLDivElement | null>(null);
  const confirmModalRef = useRef<HTMLDivElement | null>(null);
  const createUserModalRef = useRef<HTMLDivElement | null>(null);
  const bulkImportModalRef = useRef<HTMLDivElement | null>(null);
  const quotaModalRef = useRef<HTMLDivElement | null>(null);
  const sysSettingsModalRef = useRef<HTMLDivElement | null>(null);
  const sysDiscardModalRef = useRef<HTMLDivElement | null>(null);

  useDialogFocusTrap({
    open: Boolean(detailUser),
    containerRef: detailModalRef,
    closeOnEscape: false,
  });
  useDialogFocusTrap({
    open: Boolean(confirmAction),
    containerRef: confirmModalRef,
    closeOnEscape: false,
  });
  useDialogFocusTrap({
    open: createUserOpen,
    containerRef: createUserModalRef,
    closeOnEscape: false,
  });
  useDialogFocusTrap({
    open: bulkImportOpen,
    containerRef: bulkImportModalRef,
    closeOnEscape: false,
  });
  useDialogFocusTrap({
    open: Boolean(quotaModalTargets && quotaModalTargets.length > 0),
    containerRef: quotaModalRef,
    closeOnEscape: false,
  });
  useDialogFocusTrap({
    open: sysSettingsOpen && !sysDiscardConfirmOpen,
    containerRef: sysSettingsModalRef,
    restoreFocus: !sysDiscardConfirmOpen,
    closeOnEscape: false,
  });
  useDialogFocusTrap({
    open: sysDiscardConfirmOpen,
    containerRef: sysDiscardModalRef,
    closeOnEscape: false,
  });

  const showToastMsg = useCallback((msg: string, tone: ToastTone = "info") => {
    const clean = msg.trim();
    let title = clean;
    let description: string | undefined;
    const dotSepIdx = clean.indexOf(" · ");
    if (dotSepIdx > 0 && clean.length - dotSepIdx > 6) {
      title = clean.slice(0, dotSepIdx).trim();
      description = clean.slice(dotSepIdx + 3).trim();
    } else if (clean.length > 68) {
      const sentenceMatch = /^([^.!?]+[.!?])\s+(.+)$/u.exec(clean);
      if (sentenceMatch && sentenceMatch[1] && sentenceMatch[2]) {
        title = sentenceMatch[1].trim();
        description = sentenceMatch[2].trim();
      }
    }
    useToastStore.getState().showToast({
      tone,
      title,
      description,
      durationMs: tone === "error" ? 6000 : 4500,
    });
  }, []);

  const fetchAdminUsers = useCallback(async (): Promise<boolean> => {
    if (!user || user.role !== "admin") return false;
    overviewAbortRef.current?.abort();
    const controller = new AbortController();
    overviewAbortRef.current = controller;
    setOverviewLoading(true);
    try {
      const r = await fetch("/api/admin/overview", {
        credentials: "include",
        signal: loadSignal(controller.signal),
      });
      if (r.status === 401 || r.status === 403) {
        setOverviewFailureKind("auth_error");
        setOverviewError(
          "Phiên quản trị đã hết hạn hoặc không còn hợp lệ. Vui lòng đăng nhập lại để tiếp tục.",
        );
        void useAuthStore.getState().refresh();
        return false;
      }
      if (!r.ok) {
        const isServiceUnavailable = r.status === 502 || r.status === 503 || r.status === 504;
        setOverviewFailureKind(isServiceUnavailable ? "service_unavailable" : "query_failed");
        const fallbackMsg = isServiceUnavailable
          ? "Dịch vụ máy chủ đang tạm gián đoạn hoặc chưa sẵn sàng tiếp nhận truy vấn. Vui lòng thử lại sau ít phút."
          : "Máy chủ gặp lỗi khi truy vấn dữ liệu quản trị. Vui lòng thử lại sau.";
        const serverMsg = await extractAdminServerError(r, "");
        const safeDetail =
          serverMsg &&
          !/^(?:bad gateway|gateway timeout|service unavailable|internal server error)$/i.test(
            serverMsg.trim(),
          ) &&
          !/Traceback|SQLAlchemy|Exception:|\/srv\/|[A-Za-z]:\\/i.test(serverMsg)
            ? serverMsg.trim()
            : fallbackMsg;
        setOverviewError(safeDetail);
        return false;
      }
      const body = (await r.json()) as {
        users?: Array<{
          id: number;
          email: string;
          username?: string | null;
          emailVerified?: boolean;
          displayName: string;
          role: "student" | "teacher" | "admin";
          status?:
            | "active"
            | "verified"
            | "pending_teacher"
            | "pending_activation"
            | "locked"
            | "suspended";
          mustChangePassword: boolean;
          isSuspended?: boolean;
          school?: string;
          workplace?: string;
          adminNote?: string;
          passwordResetRequestedAt?: string;
          activationInviteStatus?: "not_sent" | "queued" | "accepted" | "failed" | "activated" | null;
          activationInviteSentAt?: string | null;
          dailyLimit?: number;
          customDailyLimit?: number | null;
          tokenCap?: number;
          usedToday?: number;
          tokensToday?: string;
          bonusQuotaToday?: number;
          createdAt: string;
        }>;
        stats?: {
          configuredModelId?: string | null;
          totalAnalyses?: number;
          analysesToday?: number;
          analyses7d?: number;
          aiRequestsToday?: number;
          succeededRequests?: number;
          refusedRequests?: number;
          failedRequests?: number;
          succeeded7d?: number;
          refused7d?: number;
          failed7d?: number;
          cachedToday?: number;
          cached7d?: number;
          cachedTotal?: number;
          avgLatencyMs?: number | null;
          avgLatency7dMs?: number | null;
          totalHistoryEntries?: number | null;
          totalClasses?: number;
          totalSessions?: number;
          tokensMeasured?: boolean;
          tokensToday?: number | null;
          inputTokens7d?: number | null;
          outputTokens7d?: number | null;
          thoughtsTokens7d?: number | null;
          totalTokens7d?: number | null;
          aiServiceConfigured?: boolean;
          allowLiveAi?: boolean;
          localSlmReady?: boolean | null;
          runtimeDiagnostics?: AdminRuntimeDiagnosticsInfo | null;
          dbConnected?: boolean;
          dbLatencyMs?: number | null;
          alembicRevision?: string | null;
          alembicHead?: string | null;
          alembicUpToDate?: boolean | null;
          dbPoolSupported?: boolean;
          dbPool?: { size: number; checkedOut: number; overflow: number } | null;
          databaseDialect?: string | null;
          localOcrAvailable?: boolean | null;
          localOcrStatus?: string | null;
          emailReadiness?: AdminEmailReadinessInfo | null;
  emailDiagnostics?: {
    publicAppUrl?: string | null;
    publicAppUrlConfigured?: boolean;
    otpSecretConfigured?: boolean;
    warnings?: string[];
  } | null;
          totalSavedSimulations?: number | null;
          totalSharedSimulations?: number | null;
          totalActiveSessions?: number | null;
          quotaEnforcement?: {
            dailyRequestsEnforced: boolean;
            dailyTokensEnforced: boolean;
            rpmLimitEnforced: boolean;
            monthlyBudgetEnforced: boolean;
            autoCutoffEnforced: boolean;
          } | null;
          cachedProblems?: number | null;
          dailyBreakdown?: Array<{
            dateIso: string;
            dateLabel: string;
            totalRequests: number;
            succeededRequests: number;
            refusedRequests: number;
            failedRequests: number;
            cachedRequests?: number;
            avgLatencyMs: number | null;
            tokensMeasured: boolean;
            inputTokens: number | null;
            outputTokens: number | null;
            thoughtsTokens: number | null;
            totalTokens: number | null;
          }>;
          roleQuotaSummary?: {
            student: { count: number; usedToday: number; dailyLimitDefault: number };
            teacher: { count: number; usedToday: number; dailyLimitDefault: number };
            admin: { count: number; usedToday: number; dailyLimitDefault: number };
          } | null;
        };
        settings?: Record<string, unknown>;
        notifications?: AdminNotificationsPayload;
        auditLogs?: Array<{
          id: string;
          time?: string;
          timestamp?: string;
          timeTs?: number;
          actor: string;
          action: string;
          target: string;
          detail: string;
          severity?: string;
        }>;
      };
      if (body.stats) {
        const st = body.stats;
        setOverviewStats({
          configuredModelId:
            typeof st.configuredModelId === "string" && st.configuredModelId.trim()
              ? st.configuredModelId.trim()
              : null,
          totalAnalyses: Number(st.totalAnalyses) || 0,
          analysesToday: Number(st.analysesToday ?? st.aiRequestsToday) || 0,
          analyses7d: Number(st.analyses7d) || 0,
          aiRequestsToday: Number(st.aiRequestsToday) || 0,
          succeededRequests: Number(st.succeededRequests) || 0,
          refusedRequests: Number(st.refusedRequests) || 0,
          failedRequests: Number(st.failedRequests) || 0,
          succeeded7d: Number(st.succeeded7d) || 0,
          refused7d: Number(st.refused7d) || 0,
          failed7d: Number(st.failed7d) || 0,
          cachedToday: Number(st.cachedToday) || 0,
          cached7d: Number(st.cached7d) || 0,
          cachedTotal: Number(st.cachedTotal) || 0,
          avgLatencyMs: typeof st.avgLatencyMs === "number" ? st.avgLatencyMs : null,
          avgLatency7dMs: typeof st.avgLatency7dMs === "number" ? st.avgLatency7dMs : null,
          totalHistoryEntries:
            typeof st.totalHistoryEntries === "number" ? st.totalHistoryEntries : null,
          totalClasses: Number(st.totalClasses) || 0,
          totalSessions: Number(st.totalSessions) || 0,
          tokensMeasured: Boolean(st.tokensMeasured),
          tokensToday: typeof st.tokensToday === "number" ? st.tokensToday : null,
          inputTokens7d: typeof st.inputTokens7d === "number" ? st.inputTokens7d : null,
          outputTokens7d: typeof st.outputTokens7d === "number" ? st.outputTokens7d : null,
          thoughtsTokens7d: typeof st.thoughtsTokens7d === "number" ? st.thoughtsTokens7d : null,
          totalTokens7d: typeof st.totalTokens7d === "number" ? st.totalTokens7d : null,
          aiServiceConfigured:
            typeof st.aiServiceConfigured === "boolean" ? st.aiServiceConfigured : null,
          allowLiveAi: typeof st.allowLiveAi === "boolean" ? st.allowLiveAi : null,
          localSlmReady: typeof st.localSlmReady === "boolean" ? st.localSlmReady : null,
          runtimeDiagnostics:
            st.runtimeDiagnostics && typeof st.runtimeDiagnostics === "object"
              ? st.runtimeDiagnostics
              : null,
          dbConnected: typeof st.dbConnected === "boolean" ? st.dbConnected : null,
          dbLatencyMs: typeof st.dbLatencyMs === "number" ? st.dbLatencyMs : null,
          alembicRevision:
            typeof st.alembicRevision === "string" && st.alembicRevision.trim()
              ? st.alembicRevision.trim()
              : null,
          alembicHead:
            typeof st.alembicHead === "string" && st.alembicHead.trim()
              ? st.alembicHead.trim()
              : null,
          alembicUpToDate:
            typeof st.alembicUpToDate === "boolean" ? st.alembicUpToDate : null,
          dbPoolSupported:
            typeof st.dbPoolSupported === "boolean" ? st.dbPoolSupported : null,
          dbPool:
            st.dbPool && typeof st.dbPool === "object"
              ? {
                  size: Number(st.dbPool.size) || 0,
                  checkedOut: Number(st.dbPool.checkedOut) || 0,
                  overflow: Number(st.dbPool.overflow) || 0,
                }
              : null,
          databaseDialect:
            typeof st.databaseDialect === "string" && st.databaseDialect.trim()
              ? st.databaseDialect.trim()
              : null,
          localOcrAvailable:
            typeof st.localOcrAvailable === "boolean" ? st.localOcrAvailable : null,
          localOcrStatus:
            typeof st.localOcrStatus === "string" ? st.localOcrStatus : null,
          emailReadiness:
            st.emailReadiness && typeof st.emailReadiness === "object"
              ? st.emailReadiness
              : null,
          emailDiagnostics:
            st.emailDiagnostics && typeof st.emailDiagnostics === "object"
              ? st.emailDiagnostics
              : null,
          totalSavedSimulations:
            typeof st.totalSavedSimulations === "number" ? st.totalSavedSimulations : null,
          totalSharedSimulations:
            typeof st.totalSharedSimulations === "number" ? st.totalSharedSimulations : null,
          totalActiveSessions:
            typeof st.totalActiveSessions === "number" ? st.totalActiveSessions : null,
          quotaEnforcement:
            st.quotaEnforcement && typeof st.quotaEnforcement === "object"
              ? st.quotaEnforcement
              : null,
          cachedProblems:
            typeof st.cachedProblems === "number" ? st.cachedProblems : null,
          dailyBreakdown: Array.isArray(st.dailyBreakdown) ? st.dailyBreakdown : [],
          roleQuotaSummary: st.roleQuotaSummary ?? null,
        });
      }
      if (body.settings && typeof body.settings === "object") {
        const s = body.settings;
        const monthlyNum = Number(s.monthlyBudgetVnd) || 0;
        const budgetRaw =
          typeof s.vndBudgetRaw === "string"
            ? s.vndBudgetRaw
            : monthlyNum > 0
              ? monthlyNum.toLocaleString("vi-VN")
              : "";
        const nextCfg = {
          studentDailyRequests:
            Number(s.studentDailyRequests ?? s.studentDailyLimit ?? s.defaultStudentQuota) || 15,
          teacherDailyRequests:
            Number(s.teacherDailyRequests ?? s.teacherDailyLimit ?? s.defaultTeacherQuota) || 80,
          guestTrialLimit: Number.isFinite(Number(s.guestTrialLimit))
            ? Math.max(0, Math.min(20, Math.round(Number(s.guestTrialLimit))))
            : 3,
          studentDailyTokens:
            Number(s.studentDailyTokens ?? s.studentTokenLimit) || 45000,
          teacherDailyTokens:
            Number(s.teacherDailyTokens ?? s.teacherTokenLimit) || 240000,
          studentRatePerMin:
            Number(s.studentRatePerMin ?? s.studentRpmLimit) || 4,
          teacherRatePerMin:
            Number(s.teacherRatePerMin ?? s.teacherRpmLimit) || 10,
          vndBudgetRaw: budgetRaw,
          autoCutoffEnabled: s.autoCutoffEnabled !== false,
          allowNewRegistrations: s.allowNewRegistrations !== false,
          maintenanceMode: Boolean(s.maintenanceMode),
        };
        setQuotaConfig(nextCfg);
        setQuotaDraft(nextCfg);
      }
      if (Array.isArray(body.auditLogs)) {
        const totalLogs = body.auditLogs.length;
        setAuditLogs(
          body.auditLogs.map((item, idx) => ({
            id: item.id,
            time: item.time || item.timestamp || "",
            timestamp: item.timestamp,
            timeTs:
              typeof item.timeTs === "number" && item.timeTs > 0
                ? item.timeTs
                : Date.now() * 1000 + (totalLogs - idx),
            actor: item.actor,
            action: item.action,
            target: item.target,
            detail: item.detail,
            severity: item.severity || "info",
          })),
        );
      }
      if (body.users) {
        setUsers(
          body.users.map((u) => {
            const dLimit =
              typeof u.dailyLimit === "number" && u.dailyLimit > 0
                ? u.dailyLimit
                : u.role === "admin"
                  ? 500
                  : u.role === "teacher"
                    ? 80
                    : 15;
            const tCap =
              typeof u.tokenCap === "number" && u.tokenCap > 0
                ? u.tokenCap
                : u.role === "admin"
                  ? 500000
                  : u.role === "teacher"
                    ? 240000
                    : 45000;
            const dt = u.createdAt ? new Date(u.createdAt) : new Date();
            const joinedStr = Number.isNaN(dt.getTime())
              ? new Date().toLocaleDateString("vi-VN")
              : dt.toLocaleDateString("vi-VN");
            const normalizedStatus = u.status === "suspended" ? "locked" : u.status;
            const resolvedStatus =
              normalizedStatus ??
              (u.isSuspended
                ? "locked"
                : u.mustChangePassword
                  ? "pending_activation"
                  : u.role === "teacher"
                    ? "verified"
                    : "active");
            return {
              id: u.id,
              name: u.displayName,
              email: u.email,
              username: u.username ?? null,
              emailVerified: typeof u.emailVerified === "boolean" ? u.emailVerified : undefined,
              role: u.role,
              status: resolvedStatus,
              activationInviteStatus:
                u.activationInviteStatus ?? (resolvedStatus === "pending_activation" ? "not_sent" : null),
              activationInviteSentAt: u.activationInviteSentAt ?? null,
              school: (u.school || u.workplace || "").trim() || "Chưa cập nhật đơn vị",
              adminNote: u.adminNote || "",
              passwordResetRequestedAt: u.passwordResetRequestedAt || undefined,
              joinedAt: joinedStr,
              joinedTs: Number.isNaN(dt.getTime()) ? Date.now() : dt.getTime(),
              dailyLimit: dLimit,
              customDailyLimit:
                typeof u.customDailyLimit === "number" && u.customDailyLimit > 0
                  ? u.customDailyLimit
                  : null,
              tokenCap: tCap,
              usedToday: Number(u.usedToday) || 0,
              bonusQuotaToday: Number(u.bonusQuotaToday) || 0,
              tokensToday: u.tokensToday || "Chưa đo token",
            };
          }),
        );
      }
      if (body.notifications && Array.isArray(body.notifications.items)) {
        setServerNotifications({
          items: body.notifications.items,
          unreadCount: Number(body.notifications.unreadCount) || 0,
          visibleCount: Number(body.notifications.visibleCount) || body.notifications.items.length,
          totalPendingCount: Number(body.notifications.totalPendingCount) || 0,
        });
      }
      setOverviewError(null);
      setOverviewFailureKind(null);
      setOverviewLoaded(true);
      return true;
    } catch (err) {
      if (err instanceof DOMException && err.name === "AbortError") {
        return false;
      }
      setOverviewFailureKind("disconnected");
      setOverviewError(
        "Không thể liên lạc với máy chủ. Vui lòng kiểm tra kết nối mạng hoặc trạng thái dịch vụ rồi nhấn Thử lại.",
      );
      return false;
    } finally {
      if (overviewAbortRef.current === controller) {
        overviewAbortRef.current = null;
        setOverviewLoading(false);
      }
    }
  }, [user]);

  useEffect(() => {
    void fetchAdminUsers();
    return () => {
      overviewAbortRef.current?.abort();
    };
  }, [fetchAdminUsers]);

  useEffect(() => {
    if (overviewError && !overviewLoading) {
      void fetchAdminUsers();
    }
    // Sync when switching tabs after a previous load error (replaces manual header refresh button)
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [adminTab]);

  const closeDotsMenu = useCallback((restoreFocus = false) => {
    setDotsMenu((prev) => {
      if (restoreFocus && prev?.triggerEl && document.contains(prev.triggerEl)) {
        const el = prev.triggerEl;
        requestAnimationFrame(() => el.focus());
      }
      return null;
    });
    setDotsMenuPos(null);
  }, []);

  const closeAllPopovers = useCallback(
    (except?: "dots" | "notif" | "acc" | "add" | "filter" | "pageSize" | "detailMobile") => {
      if (except !== "dots") {
        setDotsMenu(null);
        setDotsMenuPos(null);
      }
      if (except !== "notif") {
        setNotifOpen(false);
        setNotifItemMenuKey(null);
      }
      if (except !== "acc") setAccMenuOpen(false);
      if (except !== "add") setAddAccMenuOpen(false);
      if (except !== "filter") setFilterOpen(false);
      if (except !== "pageSize") setPageSizeOpen(false);
      if (except !== "detailMobile") setDetailMobileMenuOpen(false);
    },
    [],
  );

  const hasAnyModalOpen = Boolean(
    detailUser ||
      confirmAction ||
      (quotaModalTargets && quotaModalTargets.length > 0) ||
      createUserOpen ||
      bulkImportOpen ||
      sysSettingsOpen,
  );

  useEffect(() => {
    if (typeof document === "undefined" || !hasAnyModalOpen) return;
    const prevOverflow = document.body.style.overflow;
    document.body.style.overflow = "hidden";
    return () => {
      document.body.style.overflow = prevOverflow;
    };
  }, [hasAnyModalOpen]);

  const closeDetailModal = useCallback(() => {
    setDetailMobileMenuOpen(false);
    setDetailEditMode(false);
    setDetailEditErr("");
    setDetailUser(null);
    const trigger = detailTriggerRef.current;
    detailTriggerRef.current = null;
    if (trigger && document.contains(trigger)) {
      requestAnimationFrame(() => trigger.focus());
    }
  }, []);

  const openDetailModal = useCallback((u: AdminUserItem, triggerEl?: HTMLElement | null) => {
    closeAllPopovers();
    detailTriggerRef.current = triggerEl ?? null;
    setDetailEditMode(false);
    setDetailEditErr("");
    setDetailEditName(u.name || "");
    setDetailEditSchool(u.school === "Chưa cập nhật đơn vị" ? "" : (u.school || ""));
    setDetailEditNote(u.adminNote || "");
    setDetailUser(u);
  }, [closeAllPopovers]);

  useEffect(() => {
    setDetailUser((prev) => {
      if (!prev) return null;
      return users.find((u) => String(u.id) === String(prev.id)) ?? null;
    });
  }, [users]);

  useEffect(() => {
    const onKeyDown = (e: KeyboardEvent) => {
      if (e.key !== "Escape") return;
      if (notifItemMenuKey) {
        const key = notifItemMenuKey;
        setNotifItemMenuKey(null);
        requestAnimationFrame(() =>
          document.querySelector<HTMLElement>(`[data-notif-more-key="${CSS.escape(key)}"]`)?.focus(),
        );
        return;
      }
      if (detailMobileMenuOpen) {
        setDetailMobileMenuOpen(false);
        requestAnimationFrame(() => document.getElementById("btn-detail-mobile-actions")?.focus());
        return;
      }
      if (confirmAction) {
        if (!isMutating) closeConfirmModal();
        return;
      }
      if (quotaModalTargets && quotaModalTargets.length > 0) {
        if (!quotaSaving) closeQuotaModal();
        return;
      }
      if (sysDiscardConfirmOpen) {
        setSysDiscardConfirmOpen(false);
        return;
      }
      if (detailUser) {
        closeDetailModal();
        return;
      }
      if (createUserOpen) {
        if (!createSubmitting) setCreateUserOpen(false);
        return;
      }
      if (bulkImportOpen) {
        if (!bulkSubmitting) setBulkImportOpen(false);
        return;
      }
      if (sysSettingsOpen) {
        if (!sysSaving) attemptCloseSysSettings();
        return;
      }
      const wasDotsOpen = Boolean(dotsMenu);
      const restoreNotif = notifOpen;
      const restoreAcc = accMenuOpen;
      const restoreFilter = filterOpen;
      const restoreAdd = addAccMenuOpen;
      const restorePageSize = pageSizeOpen;
      if (wasDotsOpen) {
        closeDotsMenu(true);
      }
      setNotifOpen(false);
      setAccMenuOpen(false);
      setAddAccMenuOpen(false);
      setFilterOpen(false);
      setPageSizeOpen(false);
      if (restoreNotif) {
        requestAnimationFrame(() => document.getElementById("btn-admin-notif-bell")?.focus());
      } else if (restoreAcc) {
        requestAnimationFrame(() => document.getElementById("btn-admin-account-menu")?.focus());
      } else if (restoreFilter) {
        requestAnimationFrame(() => document.getElementById("btn-admin-accounts-filter")?.focus());
      } else if (restoreAdd) {
        requestAnimationFrame(() => document.getElementById("btn-admin-add-account-menu")?.focus());
      } else if (restorePageSize) {
        requestAnimationFrame(() => document.getElementById("admin-page-size-select")?.focus());
      }
    };
    window.addEventListener("keydown", onKeyDown);
    return () => window.removeEventListener("keydown", onKeyDown);
  }, [
    notifItemMenuKey,
    dotsMenu,
    closeDotsMenu,
    notifOpen,
    accMenuOpen,
    filterOpen,
    addAccMenuOpen,
    pageSizeOpen,
    detailUser,
    detailMobileMenuOpen,
    confirmAction,
    closeConfirmModal,
    quotaModalTargets,
    closeQuotaModal,
    sysDiscardConfirmOpen,
    sysSettingsOpen,
    createUserOpen,
    bulkImportOpen,
    closeDetailModal,
    isMutating,
    quotaSaving,
    createSubmitting,
    bulkSubmitting,
    sysSaving,
  ]);

  const totalUsersCount = users.length;
  const studentCount = users.filter((u) => u.role === "student").length;
  const teacherVerifiedCount = users.filter((u) => u.role === "teacher").length;
  const adminCount = users.filter((u) => u.role === "admin").length;
  const activeCount = users.filter((u) => u.status === "active" || u.status === "verified").length;
  const pendingTeachers = users.filter((u) => u.status === "pending_teacher");
  const pendingActivationCount = users.filter((u) => u.status === "pending_activation").length;
  const lockedCount = users.filter((u) => u.status === "locked").length;
  const loadMeta = resolveAdminDataLoadState({
    overviewLoaded,
    overviewLoading,
    overviewError,
    overviewFailureKind,
    dbConnected: overviewStats.dbConnected,
  });
  const adminLoadState = loadMeta.state;
  const isInitialLoading = loadMeta.isInitialLoading;
  const showLoadErrPlaceholder = loadMeta.showLoadErrPlaceholder;
  const dataUnavailable = loadMeta.dataUnavailable;

  const notifyAfterAdminRefresh = (
    refreshed: boolean,
    successMsg: string,
    successTone: ToastTone = "success",
  ) => {
    if (!refreshed && successTone !== "error") {
      showToastMsg(
        "Đã lưu thay đổi trên máy chủ, nhưng chưa tải lại được dữ liệu mới nhất. Nhấn Thử lại để đồng bộ.",
        "warning",
      );
      return;
    }
    showToastMsg(successMsg, successTone);
  };

  const effectiveNotifications: AdminNotificationsPayload = useMemo(() => {
    if (serverNotifications) {
      return serverNotifications;
    }
    const items: AdminNotificationItem[] = pendingTeachers.map((pt) => ({
      eventKey: `teacher_req:${pt.id}:1`,
      type: "teacher_request",
      userId: pt.id,
      userName: pt.name,
      userEmail: pt.email,
      school: pt.school && pt.school !== "Chưa cập nhật đơn vị" ? pt.school : "",
      createdAt: null,
      isRead: false,
      readAt: null,
    }));
    return {
      items,
      unreadCount: items.length,
      visibleCount: items.length,
      totalPendingCount: items.length,
    };
  }, [serverNotifications, pendingTeachers]);

  const handleNotificationAction = async (
    eventKey: string,
    action: "mark_read" | "mark_unread" | "dismiss",
    opts?: { silentSuccess?: boolean },
  ) => {
    if (notifBusyKey) return;
    setNotifBusyKey(eventKey);
    try {
      const r = await fetch(`/api/admin/notifications/${encodeURIComponent(eventKey)}`, {
        method: "PATCH",
        headers: { "Content-Type": "application/json" },
        credentials: "include",
        body: JSON.stringify({ action }),
      });
      if (!r.ok) {
        const msg = await extractAdminServerError(
          r,
          "Không thể cập nhật trạng thái thông báo lúc này.",
        );
        showToastMsg(msg, "error");
        return;
      }
      const body = (await r.json().catch(() => ({}))) as {
        notifications?: AdminNotificationsPayload;
      };
      let refreshed = true;
      if (body.notifications) {
        setServerNotifications(body.notifications);
      } else {
        refreshed = await fetchAdminUsers();
      }
      setNotifItemMenuKey(null);
      if (!opts?.silentSuccess && action === "dismiss") {
        notifyAfterAdminRefresh(
          refreshed,
          "Đã ẩn thông báo khỏi danh sách (hồ sơ chờ duyệt vẫn giữ nguyên).",
          "info",
        );
      } else if (!refreshed) {
        notifyAfterAdminRefresh(false, "", "info");
      }
    } catch {
      showToastMsg("Không kết nối được máy chủ để cập nhật thông báo.", "error");
    } finally {
      setNotifBusyKey(null);
    }
  };

  const handleMarkAllNotificationsRead = async () => {
    if (notifBusyKey) return;
    const keys = effectiveNotifications.items
      .filter((item) => !item.isRead)
      .map((item) => item.eventKey);
    if (keys.length === 0) return;
    setNotifBusyKey("__all__");
    try {
      const r = await fetch("/api/admin/notifications/mark-all-read", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        credentials: "include",
        body: JSON.stringify({ eventKeys: keys }),
      });
      if (!r.ok) {
        const msg = await extractAdminServerError(
          r,
          "Không thể đánh dấu tất cả thông báo đã đọc.",
        );
        showToastMsg(msg, "error");
        return;
      }
      const body = (await r.json().catch(() => ({}))) as {
        notifications?: AdminNotificationsPayload;
      };
      let refreshed = true;
      if (body.notifications) {
        setServerNotifications(body.notifications);
      } else {
        refreshed = await fetchAdminUsers();
      }
      setNotifItemMenuKey(null);
      notifyAfterAdminRefresh(
        refreshed,
        "Đã đánh dấu tất cả thông báo hiện có là đã đọc.",
        "info",
      );
    } catch {
      showToastMsg("Không kết nối được máy chủ để cập nhật thông báo.", "error");
    } finally {
      setNotifBusyKey(null);
    }
  };

  const ROLE_SORT_RANK: Record<string, number> = {
    student: 1,
    teacher: 2,
    admin: 3,
  };
  const STATUS_SORT_RANK: Record<string, number> = {
    active: 1,
    verified: 2,
    pending_teacher: 3,
    pending_activation: 4,
    locked: 5,
  };

  const filteredUsers = useMemo(() => {
    const q = foldAdminSearchText(searchQuery.trim());
    return users
      .filter((u) => {
        const matchRole = roleFilter === "all" || u.role === roleFilter;
        const matchStatus =
          statusFilter === "all" ||
          (statusFilter === "active" && (u.status === "active" || u.status === "verified")) ||
          (statusFilter === "pending_teacher" && u.status === "pending_teacher") ||
          (statusFilter === "pending_activation" && u.status === "pending_activation") ||
          (statusFilter === "locked" && u.status === "locked");
        const matchQ =
          !q ||
          foldAdminSearchText(u.name).includes(q) ||
          foldAdminSearchText(u.email).includes(q) ||
          foldAdminSearchText(u.school).includes(q) ||
          (u.username ? foldAdminSearchText(u.username).includes(q) : false);
        return matchRole && matchStatus && matchQ;
      })
      .sort((a, b) => {
        const dirMul = sortState.dir === "asc" ? 1 : -1;
        let cmp = 0;
        if (sortState.field === "name") {
          cmp = a.name.localeCompare(b.name, "vi") * dirMul;
        } else if (sortState.field === "roleOrder") {
          cmp = ((ROLE_SORT_RANK[a.role] ?? 9) - (ROLE_SORT_RANK[b.role] ?? 9)) * dirMul;
        } else if (sortState.field === "statusOrder") {
          cmp = ((STATUS_SORT_RANK[a.status] ?? 9) - (STATUS_SORT_RANK[b.status] ?? 9)) * dirMul;
        } else if (sortState.field === "dailyLimit") {
          cmp = (a.dailyLimit - b.dailyLimit) * dirMul;
        } else if (sortState.field === "usedToday") {
          cmp = (a.usedToday - b.usedToday) * dirMul;
        } else {
          cmp = (a.joinedTs - b.joinedTs) * dirMul;
        }
        if (cmp !== 0) return cmp;
        return Number(b.id) - Number(a.id);
      });
  }, [users, searchQuery, roleFilter, statusFilter, sortState]);

  const sortedPendingTeachers = useMemo(() => {
    const dirMul = pendingSort.dir === "asc" ? 1 : -1;
    return [...pendingTeachers].sort((a, b) => {
      let cmp = 0;
      if (pendingSort.field === "name") {
        cmp = a.name.localeCompare(b.name, "vi") * dirMul;
      } else if (pendingSort.field === "school") {
        cmp = a.school.localeCompare(b.school, "vi") * dirMul;
      } else if (pendingSort.field === "statusOrder") {
        cmp = ((STATUS_SORT_RANK[a.status] ?? 9) - (STATUS_SORT_RANK[b.status] ?? 9)) * dirMul;
      } else {
        cmp = (a.joinedTs - b.joinedTs) * dirMul;
      }
      if (cmp !== 0) return cmp;
      return Number(a.id) - Number(b.id);
    });
  }, [pendingTeachers, pendingSort]);

  const sortedAuditLogs = useMemo(() => {
    const q = foldAdminSearchText(auditSearch.trim());
    const filtered = auditLogs.filter((log) => {
      if (auditSeverityFilter !== "all" && (log.severity || "info") !== auditSeverityFilter) {
        return false;
      }
      if (!q) return true;
      const hay = foldAdminSearchText(`${log.actor} ${log.action} ${log.target} ${log.detail}`);
      return hay.includes(q);
    });
    const dirMul = auditSort.dir === "asc" ? 1 : -1;
    return [...filtered].sort((a, b) => {
      let cmp = 0;
      if (auditSort.field === "actor") {
        cmp = a.actor.localeCompare(b.actor, "vi") * dirMul;
      } else if (auditSort.field === "action") {
        cmp = a.action.localeCompare(b.action, "vi") * dirMul;
      } else if (auditSort.field === "target") {
        cmp = a.target.localeCompare(b.target, "vi") * dirMul;
      } else {
        cmp = ((a.timeTs ?? 0) - (b.timeTs ?? 0)) * dirMul;
      }
      if (cmp !== 0) return cmp;
      return a.id.localeCompare(b.id);
    });
  }, [auditLogs, auditSort, auditSearch, auditSeverityFilter]);

  const auditPageSize = 15;
  const auditTotalPages = Math.max(1, Math.ceil(sortedAuditLogs.length / auditPageSize));
  const safeAuditPage = Math.min(auditPage, auditTotalPages);
  const pagedAuditLogs = useMemo(() => {
    const start = (safeAuditPage - 1) * auditPageSize;
    return sortedAuditLogs.slice(start, start + auditPageSize);
  }, [sortedAuditLogs, safeAuditPage]);

  const analyticsChartModel = useMemo(
    () => buildAdminAnalyticsChartModel(overviewStats.dailyBreakdown, overviewStats.analyses7d),
    [overviewStats.dailyBreakdown, overviewStats.analyses7d],
  );

  const sortedAnalyticsDays = useMemo(() => {
    const dirMul = analyticsSort.dir === "asc" ? 1 : -1;
    return [...analyticsChartModel.days].sort((a, b) => {
      let cmp = 0;
      if (analyticsSort.field === "totalRequests") {
        cmp = (a.totalRequests - b.totalRequests) * dirMul;
      } else if (analyticsSort.field === "totalTokens") {
        const tokA = a.tokensMeasured && a.totalTokens !== null ? a.totalTokens : -1;
        const tokB = b.tokensMeasured && b.totalTokens !== null ? b.totalTokens : -1;
        cmp = (tokA - tokB) * dirMul;
      } else if (analyticsSort.field === "avgLatencyMs") {
        cmp = ((a.avgLatencyMs ?? -1) - (b.avgLatencyMs ?? -1)) * dirMul;
      } else {
        cmp = a.dateIso.localeCompare(b.dateIso) * dirMul;
      }
      if (cmp !== 0) return cmp;
      return b.dateIso.localeCompare(a.dateIso);
    });
  }, [analyticsChartModel.days, analyticsSort]);

  const activeFilterCount = (roleFilter !== "all" ? 1 : 0) + (statusFilter !== "all" ? 1 : 0);
  const {
    totalItems: totalFiltered,
    safePage,
    startIndex,
  } = computeAdminPagination(filteredUsers.length, pageSize, currentPage);
  const pageItems = filteredUsers.slice(startIndex, startIndex + pageSize);

  const pageEligibleUsers = useMemo(
    () => pageItems.filter((u) => u.role !== "admin"),
    [pageItems],
  );
  const pageEligibleIdSet = useMemo(
    () => new Set(pageEligibleUsers.map((u) => String(u.id))),
    [pageEligibleUsers],
  );
  const selectedIdSet = useMemo(() => new Set(selectedAccountIds), [selectedAccountIds]);
  const selectedUsers = useMemo(
    () => pageEligibleUsers.filter((u) => selectedIdSet.has(String(u.id))),
    [pageEligibleUsers, selectedIdSet],
  );
  const allPageEligibleSelected =
    pageEligibleUsers.length > 0 && selectedUsers.length === pageEligibleUsers.length;
  const somePageEligibleSelected =
    selectedUsers.length > 0 && selectedUsers.length < pageEligibleUsers.length;

  useEffect(() => {
    if (selectAllCheckboxRef.current) {
      selectAllCheckboxRef.current.indeterminate = somePageEligibleSelected;
    }
  }, [somePageEligibleSelected]);

  // Clear selection and close row/table popovers whenever filter, search, pagination, pageSize, sort, or tab changes
  useEffect(() => {
    setSelectedAccountIds([]);
    setDotsMenu(null);
    setDotsMenuPos(null);
    setPageSizeOpen(false);
    setAddAccMenuOpen(false);
  }, [searchQuery, roleFilter, statusFilter, currentPage, pageSize, adminTab]);

  useEffect(() => {
    setDotsMenu(null);
    setDotsMenuPos(null);
  }, [sortState]);

  // Close row menu automatically if any modal opens or if active target is no longer rendered on current page
  useEffect(() => {
    if (
      detailUser ||
      confirmAction ||
      (quotaModalTargets && quotaModalTargets.length > 0) ||
      sysSettingsOpen ||
      createUserOpen ||
      bulkImportOpen
    ) {
      setDotsMenu(null);
      setDotsMenuPos(null);
    }
  }, [detailUser, confirmAction, quotaModalTargets, sysSettingsOpen, createUserOpen, bulkImportOpen]);

  const dotsTargetUser = dotsMenu
    ? pageItems.find((u) => String(u.id) === String(dotsMenu.userId)) ?? null
    : null;

  useEffect(() => {
    if (dotsMenu && !dotsTargetUser) {
      setDotsMenu(null);
      setDotsMenuPos(null);
    }
  }, [dotsMenu, dotsTargetUser]);

  // Live anchor measurement, scroll/resize sync, and outside-click dismissal for #admin-floating-dots-menu
  useIsomorphicLayoutEffect(() => {
    if (!dotsMenu || !dotsTargetUser || typeof window === "undefined") {
      setDotsMenuPos(null);
      return;
    }

    const resolveTrigger = (): HTMLButtonElement | null => {
      if (dotsMenu.triggerEl && document.contains(dotsMenu.triggerEl)) {
        return dotsMenu.triggerEl;
      }
      return document.querySelector<HTMLButtonElement>(
        `#admin-accounts-table [data-admin-menu-btn-id="${CSS.escape(String(dotsMenu.userId))}"]`,
      );
    };

    const syncPosition = () => {
      const trigger = resolveTrigger();
      const menuEl = dotsMenuRef.current;
      if (!trigger || !menuEl) {
        setDotsMenu(null);
        setDotsMenuPos(null);
        return;
      }
      const tr = trigger.getBoundingClientRect();
      const hdrRect = document.getElementById("admin-header")?.getBoundingClientRect();
      const headerBottom = hdrRect ? hdrRect.bottom : 56;
      // Close if trigger scrolled behind the sticky Header or completely out of viewport
      if (
        tr.width === 0 ||
        tr.height === 0 ||
        tr.bottom <= headerBottom + 2 ||
        tr.top >= window.innerHeight - 2
      ) {
        setDotsMenu(null);
        setDotsMenuPos(null);
        return;
      }
      const mr = menuEl.getBoundingClientRect();
      const measuredSize = {
        width: mr.width || menuEl.offsetWidth || 274,
        height: mr.height || menuEl.scrollHeight || 220,
      };
      const next = computeFloatingMenuPosition(
        tr,
        measuredSize,
        { width: window.innerWidth, height: window.innerHeight },
        { gap: 6, margin: 12, headerClearance: headerBottom },
      );
      setDotsMenuPos((prev) =>
        prev &&
        prev.left === next.left &&
        prev.top === next.top &&
        prev.flippedUp === next.flippedUp &&
        prev.maxHeight === next.maxHeight
          ? prev
          : next,
      );
    };

    syncPosition();

    let rafId = 0;
    const scheduleSync = () => {
      if (rafId !== 0) return;
      rafId = window.requestAnimationFrame(() => {
        rafId = 0;
        syncPosition();
      });
    };

    const onOutsidePointerDown = (ev: MouseEvent) => {
      const target = ev.target as Node | null;
      if (!target) return;
      if (dotsMenuRef.current?.contains(target)) return;
      const trigger = resolveTrigger();
      if (trigger?.contains(target)) return;
      // Clicking another row trigger is handled directly by its own onClick (atomic switch A -> B)
      if ((target as HTMLElement).closest?.("[data-admin-menu-btn-id]")) return;
      setDotsMenu(null);
      setDotsMenuPos(null);
    };

    window.addEventListener("scroll", scheduleSync, true);
    window.addEventListener("resize", scheduleSync, { passive: true });
    document.addEventListener("mousedown", onOutsidePointerDown, true);
    return () => {
      if (rafId !== 0) window.cancelAnimationFrame(rafId);
      window.removeEventListener("scroll", scheduleSync, true);
      window.removeEventListener("resize", scheduleSync);
      document.removeEventListener("mousedown", onOutsidePointerDown, true);
    };
  }, [dotsMenu, dotsTargetUser, selectedUsers.length]);

  // Reconcile selection on users refresh (drop deleted, protected, or off-page IDs)
  useEffect(() => {
    setSelectedAccountIds((prev) => {
      if (prev.length === 0) return prev;
      const next = prev.filter((id) => pageEligibleIdSet.has(id));
      return next.length === prev.length ? prev : next;
    });
  }, [pageEligibleIdSet]);

  const toggleSelectAccount = (accountId: number | string) => {
    const key = String(accountId);
    if (!pageEligibleIdSet.has(key)) return;
    setSelectedAccountIds((prev) =>
      prev.includes(key) ? prev.filter((id) => id !== key) : [...prev, key],
    );
  };

  const toggleSelectAllPage = () => {
    if (pageEligibleUsers.length === 0) return;
    if (allPageEligibleSelected) {
      setSelectedAccountIds([]);
    } else {
      setSelectedAccountIds(pageEligibleUsers.map((u) => String(u.id)));
    }
  };

  useEffect(() => {
    if (currentPage !== safePage) {
      setCurrentPage(safePage);
    }
  }, [currentPage, safePage]);

  const toggleSort = (field: string, defaultDir: "asc" | "desc" = "asc") => {
    setSortState((prev) =>
      prev.field === field
        ? { field, dir: prev.dir === "asc" ? "desc" : "asc" }
        : { field, dir: defaultDir },
    );
  };

  const togglePendingSort = (field: string, defaultDir: "asc" | "desc" = "asc") => {
    setPendingSort((prev) =>
      prev.field === field
        ? { field, dir: prev.dir === "asc" ? "desc" : "asc" }
        : { field, dir: defaultDir },
    );
  };

  const toggleAuditSort = (field: string, defaultDir: "asc" | "desc" = "asc") => {
    setAuditSort((prev) =>
      prev.field === field
        ? { field, dir: prev.dir === "asc" ? "desc" : "asc" }
        : { field, dir: defaultDir },
    );
  };

  const toggleAnalyticsSort = (field: string, defaultDir: "asc" | "desc" = "desc") => {
    setAnalyticsSort((prev) =>
      prev.field === field
        ? { field, dir: prev.dir === "asc" ? "desc" : "asc" }
        : { field, dir: defaultDir },
    );
  };

  const renderSortableTh = (
    label: string,
    field: string,
    defaultDir: "asc" | "desc",
    currentSort: { field: string; dir: "asc" | "desc" },
    onToggle: (f: string, d: "asc" | "desc") => void,
  ) => {
    const isSorted = currentSort.field === field;
    const ariaSort = isSorted
      ? currentSort.dir === "asc"
        ? "ascending"
        : "descending"
      : "none";
    const arrow = isSorted ? (currentSort.dir === "asc" ? "↑" : "↓") : "↕";
    return (
      <th className="is-sortable" aria-sort={ariaSort}>
        <button
          type="button"
          className={`th-sort-btn${isSorted ? " is-sorted" : ""}`}
          data-sort-field={field}
          onClick={() => onToggle(field, defaultDir)}
        >
          <span>{label}</span>
          <span className="sort-arrow" aria-hidden="true">
            {arrow}
          </span>
        </button>
      </th>
    );
  };

  const handleOpenDotsMenu = (u: AdminUserItem, e: React.MouseEvent<HTMLButtonElement>) => {
    e.stopPropagation();
    const triggerEl = e.currentTarget;
    closeAllPopovers("dots");
    setDotsMenu((prev) => {
      if (prev && String(prev.userId) === String(u.id)) {
        setDotsMenuPos(null);
        return null;
      }
      return { userId: u.id, triggerEl };
    });
  };

  const extractServerError = extractAdminServerError;

  const handleExportCsv = async (endpoint: string, fallbackName: string) => {
    try {
      const r = await fetch(endpoint, { credentials: "include" });
      if (!r.ok) {
        const msg = await extractServerError(
          r,
          `Không thể xuất dữ liệu lúc này (HTTP ${r.status}).`,
        );
        showToastMsg(msg, "error");
        return;
      }
      const disp = r.headers.get("content-disposition") || "";
      const filename = sanitizeCsvDownloadFilename(disp, fallbackName);
      const blob = await r.blob();
      const url = URL.createObjectURL(blob);
      const a = document.createElement("a");
      a.href = url;
      a.download = filename;
      try {
        document.body.appendChild(a);
        a.click();
      } finally {
        if (a.parentNode) {
          a.parentNode.removeChild(a);
        }
        window.setTimeout(() => URL.revokeObjectURL(url), 1000);
      }
      const refreshed = await fetchAdminUsers();
      notifyAfterAdminRefresh(refreshed, `Đã bắt đầu tải xuống tệp ${filename}.`, "info");
    } catch {
      showToastMsg("Không kết nối được máy chủ để xuất tệp CSV.", "error");
    }
  };

  const handleExecuteConfirm = async () => {
    if (!confirmAction || isMutating) return;
    setIsMutating(true);
    try {
      if (confirmAction.mode === "bulk") {
        const snapshot = confirmAction;
        const userIds = snapshot.targets
          .map((u) => Number(u.id))
          .filter((id) => Number.isInteger(id) && id > 0);
        if (userIds.length === 0) {
          closeConfirmModal();
          showToastMsg("Không có tài khoản hợp lệ để thực hiện thao tác.", "warning");
          return;
        }
        if (snapshot.type === "send_activation") {
          const r = await fetch("/api/admin/users/bulk-activation", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            credentials: "include",
            body: JSON.stringify({ userIds }),
          });
          if (!r.ok) {
            const errMsg = await extractServerError(
              r,
              "Không thể gửi lời mời kích hoạt lúc này.",
            );
            closeConfirmModal();
            showToastMsg(errMsg, "error");
            return;
          }
          const body = (await r.json().catch(() => ({}))) as {
            acceptedCount?: number;
            failedCount?: number;
            throttledCount?: number;
            unavailableCount?: number;
            message?: string;
          };
          setSelectedAccountIds([]);
          const refreshed = await fetchAdminUsers();
          closeConfirmModal();
          const acceptedN = Number(body.acceptedCount) || 0;
          const failedN = Number(body.failedCount) || 0;
          const throttledN = Number(body.throttledCount) || 0;
          const unavailableN = Number(body.unavailableCount) || 0;
          const tone: ToastTone =
            acceptedN > 0 && failedN === 0 && unavailableN === 0 && throttledN === 0
              ? "success"
              : acceptedN === 0 && (failedN > 0 || unavailableN > 0)
                ? "error"
                : "warning";
          notifyAfterAdminRefresh(
            refreshed,
            body.message || `Nhà cung cấp email đã chấp nhận gửi lời mời kích hoạt cho ${acceptedN} tài khoản.`,
            tone,
          );
          return;
        }
        const apiAction =
          snapshot.type === "delete_account" ? "delete" : snapshot.type;
        const r = await fetch("/api/admin/users/bulk", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          credentials: "include",
          body: JSON.stringify({ action: apiAction, userIds }),
        });
        if (!r.ok) {
          const errMsg = await extractServerError(
            r,
            "Không thể thực hiện thao tác hàng loạt lúc này.",
          );
          closeConfirmModal();
          showToastMsg(errMsg, "error");
          return;
        }
        const body = (await r.json().catch(() => ({}))) as {
          message?: string;
          processedCount?: number;
          skippedCount?: number;
          processedIds?: number[];
        };
        if (
          snapshot.type === "delete_account" &&
          detailUser &&
          userIds.includes(Number(detailUser.id))
        ) {
          setDetailUser(null);
        }
        setSelectedAccountIds([]);
        const refreshed = await fetchAdminUsers();
        closeConfirmModal();
        notifyAfterAdminRefresh(
          refreshed,
          body.message ||
            `Đã xử lý thành công ${body.processedCount ?? userIds.length} tài khoản.`,
          "success",
        );
        return;
      }

      const { type, user: targetUser } = confirmAction;
      if (type === "send_activation") {
        const r = await fetch(`/api/admin/users/${targetUser.id}/send-activation`, {
          method: "POST",
          credentials: "include",
        });
        if (!r.ok) {
          const errMsg = await extractServerError(
            r,
            "Không thể gửi lời mời kích hoạt lúc này.",
          );
          closeConfirmModal();
          showToastMsg(errMsg, "error");
          return;
        }
        const body = (await r.json().catch(() => ({}))) as { message?: string };
        const refreshed = await fetchAdminUsers();
        notifyAfterAdminRefresh(
          refreshed,
          body.message ||
            `Nhà cung cấp email đã chấp nhận gửi lời mời kích hoạt tới ${targetUser.email}.`,
          "success",
        );
      } else if (type === "grant_teacher" || type === "revert_student") {
        const nextRole = type === "grant_teacher" ? "teacher" : "student";
        const nextStatus = nextRole === "teacher" ? "verified" : "active";
        const r = await fetch(`/api/admin/users/${targetUser.id}`, {
          method: "PATCH",
          headers: { "Content-Type": "application/json" },
          credentials: "include",
          body: JSON.stringify({ role: nextRole, status: nextStatus }),
        });
        if (!r.ok) {
          const errMsg = await extractServerError(r, "Không thể cập nhật vai trò người dùng.");
          closeConfirmModal();
          showToastMsg(errMsg, "error");
          return;
        }
        const refreshed = await fetchAdminUsers();
        notifyAfterAdminRefresh(
          refreshed,
          nextRole === "teacher"
            ? `Đã cấp quyền Giáo viên cho ${targetUser.name} (${targetUser.email}).`
            : `Đã chuyển ${targetUser.name} (${targetUser.email}) về vai trò Học sinh.`,
          "success",
        );
      } else if (type === "lock" || type === "unlock") {
        const isLock = type === "lock";
        const r = await fetch(`/api/admin/users/${targetUser.id}`, {
          method: "PATCH",
          headers: { "Content-Type": "application/json" },
          credentials: "include",
          body: JSON.stringify({ isSuspended: isLock }),
        });
        if (!r.ok) {
          const errMsg = await extractServerError(r, "Không thể thay đổi trạng thái khóa tài khoản.");
          closeConfirmModal();
          showToastMsg(errMsg, "error");
          return;
        }
        const refreshed = await fetchAdminUsers();
        notifyAfterAdminRefresh(
          refreshed,
          `${isLock ? "Đã khóa tạm thời" : "Đã mở khóa"} tài khoản ${targetUser.name}.`,
          "success",
        );
      } else if (type === "delete_account") {
        const r = await fetch(`/api/admin/users/${targetUser.id}`, {
          method: "DELETE",
          credentials: "include",
        });
        if (!r.ok) {
          const errMsg = await extractServerError(r, "Không thể xóa tài khoản này.");
          closeConfirmModal();
          showToastMsg(errMsg, "error");
          return;
        }
        if (detailUser && String(detailUser.id) === String(targetUser.id)) {
          setDetailUser(null);
        }
        setSelectedAccountIds((prev) => prev.filter((id) => id !== String(targetUser.id)));
        const refreshed = await fetchAdminUsers();
        notifyAfterAdminRefresh(
          refreshed,
          `Đã xóa tài khoản ${targetUser.name} (${targetUser.email}).`,
          "success",
        );
      } else if (type === "reset_password") {
        const r = await fetch(`/api/admin/users/${targetUser.id}`, {
          method: "PATCH",
          headers: { "Content-Type": "application/json" },
          credentials: "include",
          body: JSON.stringify({ mustChangePassword: true }),
        });
        if (!r.ok) {
          const errMsg = await extractServerError(r, "Không thể ghi nhận yêu cầu đặt lại mật khẩu.");
          closeConfirmModal();
          showToastMsg(errMsg, "error");
          return;
        }
        const refreshed = await fetchAdminUsers();
        notifyAfterAdminRefresh(
          refreshed,
          `Đã ghi nhận yêu cầu bắt buộc đổi mật khẩu cho ${targetUser.name} ở lần đăng nhập kế tiếp.`,
          "info",
        );
      }
      closeConfirmModal();
    } catch {
      closeConfirmModal();
      showToastMsg("Không kết nối được tới máy chủ để thực hiện thao tác quản trị.", "error");
    } finally {
      setIsMutating(false);
    }
  };

  const handleCreateUserSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (createSubmitting) return;
    const nm = newUserName.trim();
    const em = newUserEmail.trim().toLowerCase();
    const sch = newUserSchool.trim();
    const note = newUserNote.trim();
    if (!nm) {
      setCreateUserErr("Vui lòng nhập họ và tên người dùng.");
      return;
    }
    if (!em || !em.includes("@")) {
      setCreateUserErr("Vui lòng nhập địa chỉ email hợp lệ.");
      return;
    }
    setCreateUserErr("");
    setCreateSubmitting(true);
    try {
      const r = await fetch("/api/admin/users", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        credentials: "include",
        body: JSON.stringify({
          displayName: nm,
          email: em,
          role: "student",
          school: sch,
          adminNote: note,
        }),
      });
      if (!r.ok) {
        const msg = await extractServerError(r, "Không thể tạo tài khoản.");
        setCreateUserErr(msg);
        return;
      }
      const refreshed = await fetchAdminUsers();
      setCreateUserOpen(false);
      setNewUserName("");
      setNewUserEmail("");
      setNewUserSchool("");
      setNewUserNote("");
      notifyAfterAdminRefresh(
        refreshed,
        `Đã tạo tài khoản ${nm} (${em}) · Trạng thái: Chờ kích hoạt.`,
        "success",
      );
    } catch {
      setCreateUserErr("Không kết nối được máy chủ để tạo tài khoản.");
    } finally {
      setCreateSubmitting(false);
    }
  };

  const analyzeBulkInput = (
    rawList: Array<{ rowNum: number; name: string; email: string; school: string }>,
  ): BulkImportRowItem[] => {
    const existingEmails = new Set(users.map((u) => u.email.trim().toLowerCase()));
    const seen = new Map<string, number>();
    const emailRe = /^[^\s@]+@[^\s@]+\.[^\s@]{2,}$/;
    const formulaRe = /^[=+\-@\t\r]/;
    return rawList.map((r, idx) => {
      const rowNum = r.rowNum || idx + 1;
      const rawName = String(r.name ?? "");
      const rawEmail = String(r.email ?? "");
      const rawSchool = String(r.school ?? "");
      const name = rawName.trim();
      const email = rawEmail.trim();
      const school = rawSchool.trim();
      const lower = email.toLowerCase();
      let category = "valid";
      let reason = "";
      if (formulaRe.test(name) || formulaRe.test(email) || formulaRe.test(school)) {
        category = "other_invalid";
        reason = "Dòng không hợp lệ khác: Chứa ký tự công thức bảng tính không an toàn (=, +, -, @)";
      } else if (!name) {
        category = "missing_info";
        reason = "Thiếu thông tin: Chưa nhập Họ và tên";
      } else if (!email) {
        category = "missing_info";
        reason = "Thiếu thông tin: Chưa nhập địa chỉ Email";
      } else if (!school) {
        category = "missing_info";
        reason = "Thiếu thông tin: Chưa nhập Trường/Đơn vị";
      } else if (!emailRe.test(email)) {
        category = "invalid_email";
        reason = "Email sai định dạng";
      } else if (seen.has(lower)) {
        category = "duplicate_in_file";
        reason = `Email trùng trong tệp (trùng với dòng #${seen.get(lower)})`;
      } else if (existingEmails.has(lower)) {
        category = "existing_email";
        reason = "Email đã tồn tại trong danh sách tài khoản";
      }
      if (email && emailRe.test(email) && !seen.has(lower)) {
        seen.set(lower, rowNum);
      }
      return {
        rowNum,
        name: name || "(Trống)",
        rawName,
        email: email || "(Trống)",
        rawEmail,
        school: school || "(Trống)",
        rawSchool,
        isValid: category === "valid",
        category,
        reason,
      };
    });
  };

  const handleDownloadSampleCsv = () => {
    const csv = "Họ và tên,Email,Trường/Đơn vị\r\n";
    try {
      const blob = new Blob(["\uFEFF" + csv], { type: "text/csv;charset=utf-8;" });
      const url = URL.createObjectURL(blob);
      const a = document.createElement("a");
      a.href = url;
      const sampleCsvFilename = brandExportFilename("mau-nhap-tai-khoan.csv");
      a.download = sampleCsvFilename;
      document.body.appendChild(a);
      a.click();
      document.body.removeChild(a);
      window.setTimeout(() => URL.revokeObjectURL(url), 1000);
      showToastMsg(`Đã bắt đầu tải tệp mẫu ${sampleCsvFilename} (cấu trúc 3 cột chuẩn).`, "info");
    } catch {
      showToastMsg("Không thể tạo hoặc tải tệp mẫu CSV trên trình duyệt này.", "error");
    }
  };

  const handleDownloadBulkErrorCsv = () => {
    const clientErrRows = bulkRows
      .filter((r) => !r.isValid)
      .map((r) => ({
        rowNum: r.rowNum,
        rawName: r.rawName,
        rawEmail: r.rawEmail,
        rawSchool: r.rawSchool,
        reason: r.reason,
      }));
    const mergedErrRows = [...clientErrRows, ...bulkServerErrors];
    if (mergedErrRows.length === 0) {
      showToastMsg("Không có dòng lỗi nào cần tải.", "info");
      return;
    }
    const csv = buildBulkErrorCsvContent(mergedErrRows);
    try {
      const blob = new Blob(["\uFEFF" + csv], { type: "text/csv;charset=utf-8;" });
      const url = URL.createObjectURL(blob);
      const a = document.createElement("a");
      a.href = url;
      a.download = brandExportFilename("danh-sach-loi-nhap-tai-khoan.csv");
      document.body.appendChild(a);
      a.click();
      document.body.removeChild(a);
      window.setTimeout(() => URL.revokeObjectURL(url), 1000);
      showToastMsg(`Đã bắt đầu tải danh sách ${mergedErrRows.length} dòng lỗi (.csv).`, "info");
    } catch {
      showToastMsg("Không thể tạo hoặc tải tệp danh sách lỗi CSV trên trình duyệt này.", "error");
    }
  };

  const splitBulkCsvLine = (line: string): string[] => {
    const cells: string[] = [];
    let cur = "";
    let inQuotes = false;
    for (let i = 0; i < line.length; i++) {
      const ch = line[i];
      if (ch === '"') {
        if (inQuotes && line[i + 1] === '"') {
          cur += '"';
          i++;
        } else {
          inQuotes = !inQuotes;
        }
      } else if (ch === "," && !inQuotes) {
        cells.push(cur);
        cur = "";
      } else {
        cur += ch;
      }
    }
    cells.push(cur);
    return cells;
  };

  const parseBulkCsvText = (
    text: string,
  ): {
    error: string;
    rows: Array<{ rowNum: number; name: string; email: string; school: string }>;
    truncatedCount?: number;
  } => {
    const clean = String(text ?? "")
      .replace(/^\uFEFF/, "")
      .replace(/\r\n/g, "\n")
      .replace(/\r/g, "\n");
    const lines = clean
      .split("\n")
      .map((l) => l.trim())
      .filter(Boolean);
    if (lines.length === 0) {
      return {
        error: "Tệp tải lên đang trống. Vui lòng kiểm tra lại nội dung tệp.",
        rows: [],
      };
    }
    const firstCells = splitBulkCsvLine(lines[0]).map((c) => c.trim());
    const normHeaders = firstCells.map((c) =>
      c
        .toLowerCase()
        .normalize("NFD")
        .replace(/[\u0300-\u036f]/g, "")
        .replace(/đ/g, "d")
        .replace(/[^a-z0-9_]/g, "_"),
    );

    const hasEmailLikeInRow0 = firstCells.some((c) => c.includes("@"));
    let startIdx = 0;
    let nameCol = 0;
    let emailCol = 1;
    let schoolCol = 2;

    if (!hasEmailLikeInRow0) {
      startIdx = 1;
      const foundNameIdx = normHeaders.findIndex(
        (h) =>
          h.includes("ho_va_ten") ||
          h.includes("ho_ten") ||
          h === "ten" ||
          h === "name" ||
          h === "full_name" ||
          h === "display_name",
      );
      const foundEmailIdx = normHeaders.findIndex(
        (h) => h.includes("email") || h.includes("thu_dien_tu") || h === "mail",
      );
      const foundSchoolIdx = normHeaders.findIndex(
        (h) =>
          h.includes("truong") ||
          h.includes("don_vi") ||
          h.includes("school") ||
          h.includes("vai_tro") ||
          h.includes("role"),
      );
      if (firstCells.length < 3 || foundNameIdx === -1 || foundEmailIdx === -1 || foundSchoolIdx === -1) {
        return {
          error:
            "Tệp thiếu cột bắt buộc (Họ và tên / ho_ten, Email / email, Trường/Đơn vị / vai_tro). Vui lòng dùng đúng tệp mẫu 3 cột chuẩn.",
          rows: [],
        };
      }
      nameCol = foundNameIdx;
      emailCol = foundEmailIdx;
      schoolCol = foundSchoolIdx;
    } else if (firstCells.length < 2) {
      return {
        error:
          "Tệp thiếu cột bắt buộc (Họ và tên, Email, Trường/Đơn vị). Vui lòng dùng đúng tệp mẫu 3 cột chuẩn.",
        rows: [],
      };
    }

    const out: Array<{ rowNum: number; name: string; email: string; school: string }> = [];
    for (let i = startIdx; i < lines.length && out.length < 500; i++) {
      const cells = splitBulkCsvLine(lines[i]);
      out.push({
        rowNum: out.length + 1,
        name: cells[nameCol] ?? "",
        email: cells[emailCol] ?? "",
        school: cells[schoolCol] ?? "",
      });
    }
    if (out.length === 0) {
      return {
        error: "Tệp không có dòng dữ liệu nào sau dòng tiêu đề. Vui lòng kiểm tra lại.",
        rows: [],
      };
    }
    const totalDataRows = Math.max(0, lines.length - startIdx);
    const truncatedCount = Math.max(0, totalDataRows - 500);
    return { error: "", rows: out, truncatedCount };
  };

  const parseXlsxBufferToCsvText = async (buf: ArrayBuffer): Promise<string | null> => {
    const bytes = new Uint8Array(buf);
    if (bytes.length < 4 || bytes[0] !== 0x50 || bytes[1] !== 0x4b) {
      return null;
    }
    const view = new DataView(buf);
    const entries = new Map<string, string>();
    const decoder = new TextDecoder("utf-8");

    let eocdOffset = -1;
    const minEocd = Math.max(0, bytes.length - 65557);
    for (let i = bytes.length - 22; i >= minEocd; i--) {
      if (view.getUint32(i, true) === 0x06054b50) {
        eocdOffset = i;
        break;
      }
    }
    if (eocdOffset === -1) return null;

    const totalEntries = view.getUint16(eocdOffset + 10, true);
    let cdOffset = view.getUint32(eocdOffset + 16, true);

    for (let e = 0; e < totalEntries && cdOffset + 46 <= bytes.length; e++) {
      if (view.getUint32(cdOffset, true) !== 0x02014b50) break;
      const method = view.getUint16(cdOffset + 10, true);
      const compSize = view.getUint32(cdOffset + 20, true);
      const nameLen = view.getUint16(cdOffset + 28, true);
      const extraLen = view.getUint16(cdOffset + 30, true);
      const commentLen = view.getUint16(cdOffset + 32, true);
      const localHeaderOffset = view.getUint32(cdOffset + 42, true);

      const entryName = decoder.decode(bytes.subarray(cdOffset + 46, cdOffset + 46 + nameLen));
      cdOffset += 46 + nameLen + extraLen + commentLen;

      if (
        entryName !== "xl/sharedStrings.xml" &&
        !entryName.startsWith("xl/worksheets/sheet")
      ) {
        continue;
      }
      if (localHeaderOffset + 30 > bytes.length) continue;
      if (view.getUint32(localHeaderOffset, true) !== 0x04034b50) continue;

      const lNameLen = view.getUint16(localHeaderOffset + 26, true);
      const lExtraLen = view.getUint16(localHeaderOffset + 28, true);
      const dataStart = localHeaderOffset + 30 + lNameLen + lExtraLen;
      const compBytes = bytes.subarray(dataStart, dataStart + compSize);

      if (method === 0) {
        entries.set(entryName, decoder.decode(compBytes));
      } else if (method === 8 && typeof DecompressionStream !== "undefined") {
        try {
          const ds = new DecompressionStream("deflate-raw");
          const writer = ds.writable.getWriter();
          void writer.write(compBytes);
          void writer.close();
          const decompBuf = await new Response(ds.readable).arrayBuffer();
          entries.set(entryName, decoder.decode(new Uint8Array(decompBuf)));
        } catch {
          return null;
        }
      }
    }

    const sheetXml =
      entries.get("xl/worksheets/sheet1.xml") ??
      Array.from(entries.entries()).find(([k]) => k.startsWith("xl/worksheets/sheet"))?.[1];
    if (!sheetXml) return null;

    const decodeXmlEntities = (s: string) =>
      s
        .replace(/&lt;/g, "<")
        .replace(/&gt;/g, ">")
        .replace(/&quot;/g, '"')
        .replace(/&apos;/g, "'")
        .replace(/&amp;/g, "&");

    const sharedStrings: string[] = [];
    const sstXml = entries.get("xl/sharedStrings.xml");
    if (sstXml) {
      const siMatches = sstXml.match(/<si[\s>][\s\S]*?<\/si>/g) ?? [];
      for (const si of siMatches) {
        const tMatches = si.match(/<t(?:\s[^>]*)?>([\s\S]*?)<\/t>/g) ?? [];
        const combined = tMatches
          .map((t) => decodeXmlEntities(t.replace(/^<t(?:\s[^>]*)?>|<\/t>$/g, "")))
          .join("");
        sharedStrings.push(combined);
      }
    }

    const colIndexFromRef = (ref: string): number => {
      const m = ref.match(/^[A-Z]+/i);
      if (!m) return -1;
      let idx = 0;
      const letters = m[0].toUpperCase();
      for (let i = 0; i < letters.length; i++) {
        idx = idx * 26 + (letters.charCodeAt(i) - 64);
      }
      return idx - 1;
    };

    const rowMatches = sheetXml.match(/<row[\s>][\s\S]*?<\/row>/g) ?? [];
    const csvLines: string[] = [];
    for (const rowXml of rowMatches) {
      const cellMatches = rowXml.match(/<c[\s>][\s\S]*?<\/c>/g) ?? [];
      const rowCells: string[] = [];
      let nextFallbackIdx = 0;
      for (const cellXml of cellMatches) {
        const refMatch = cellXml.match(/\br="([A-Z]+\d+)"/i);
        const typeMatch = cellXml.match(/\bt="([^"]+)"/);
        const cIdx = refMatch ? colIndexFromRef(refMatch[1]) : nextFallbackIdx;
        nextFallbackIdx = Math.max(nextFallbackIdx, cIdx + 1);
        const cType = typeMatch ? typeMatch[1] : "";
        let val = "";
        if (cType === "inlineStr") {
          const tMatches = cellXml.match(/<t(?:\s[^>]*)?>([\s\S]*?)<\/t>/g) ?? [];
          val = tMatches
            .map((t) => decodeXmlEntities(t.replace(/^<t(?:\s[^>]*)?>|<\/t>$/g, "")))
            .join("");
        } else {
          const vMatch = cellXml.match(/<v>([\s\S]*?)<\/v>/);
          const rawV = vMatch ? decodeXmlEntities(vMatch[1].trim()) : "";
          if (cType === "s") {
            const sstIdx = Number.parseInt(rawV, 10);
            val = Number.isFinite(sstIdx) && sharedStrings[sstIdx] !== undefined ? sharedStrings[sstIdx] : "";
          } else {
            val = rawV;
          }
        }
        while (rowCells.length <= cIdx) rowCells.push("");
        rowCells[cIdx] = val;
      }
      if (rowCells.some((c) => c.trim() !== "")) {
        const escaped = rowCells.map((c) => `"${String(c ?? "").replace(/"/g, '""')}"`);
        csvLines.push(escaped.join(","));
      }
    }
    return csvLines.join("\n");
  };

  const handleBulkFileObject = async (file: File | null | undefined) => {
    if (!file) return;
    setBulkErrorMsg("");
    setBulkStep4Error("");
    setBulkServerErrors([]);
    const name = String(file.name || "danh-sach.csv");
    const lower = name.toLowerCase();
    const isCsv = lower.endsWith(".csv");
    const isXlsx = lower.endsWith(".xlsx");
    if (!isCsv && !isXlsx) {
      setBulkFileName("");
      setBulkRows([]);
      setBulkErrorMsg("Định dạng tệp không được hỗ trợ. Vui lòng chỉ chọn tệp .csv hoặc .xlsx.");
      return;
    }
    if (file.size > 2 * 1024 * 1024) {
      setBulkFileName("");
      setBulkRows([]);
      setBulkErrorMsg(
        "Dung lượng tệp vượt quá giới hạn 2 MB. Vui lòng chia nhỏ tệp (tối đa 500 bản ghi/lần nhập).",
      );
      return;
    }
    const kb = Math.max(0.1, file.size / 1024).toFixed(1).replace(".", ",") + " KB";
    if (isCsv) {
      try {
        const text = await file.text();
        const parsed = parseBulkCsvText(text);
        if (parsed.error) {
          setBulkFileName("");
          setBulkRows([]);
          setBulkErrorMsg(parsed.error);
          return;
        }
        setBulkFileName(name);
        setBulkFileSize(kb);
        setBulkFileExt("CSV");
        setBulkFilter("all");
        setBulkPreviewPage(1);
        setBulkRows(analyzeBulkInput(parsed.rows));
        if (parsed.truncatedCount && parsed.truncatedCount > 0) {
          showToastMsg(
            `Tệp vượt quá giới hạn 500 bản ghi/lần nhập: đã nạp 500 dòng đầu tiên, bỏ qua ${parsed.truncatedCount} dòng cuối.`,
            "warning",
          );
        }
      } catch {
        setBulkFileName("");
        setBulkRows([]);
        setBulkErrorMsg("Không thể đọc tệp CSV. Vui lòng kiểm tra mã hóa UTF-8 của tệp.");
      }
      return;
    }
    // .xlsx handling (real OpenXML ZIP or text-formatted .xlsx in test fixtures; never inject fake rows)
    try {
      const text = await file.text();
      if (text && !text.startsWith("PK") && text.includes(",")) {
        const parsed = parseBulkCsvText(text);
        if (parsed.error) {
          setBulkFileName("");
          setBulkRows([]);
          setBulkErrorMsg(parsed.error);
          return;
        }
        setBulkFileName(name);
        setBulkFileSize(kb);
        setBulkFileExt("XLSX");
        setBulkFilter("all");
        setBulkPreviewPage(1);
        setBulkRows(analyzeBulkInput(parsed.rows));
        return;
      }
      if (typeof file.arrayBuffer === "function") {
        const buf = await file.arrayBuffer();
        const extractedCsv = await parseXlsxBufferToCsvText(buf);
        if (extractedCsv !== null) {
          const parsed = parseBulkCsvText(extractedCsv);
          if (parsed.error) {
            setBulkFileName("");
            setBulkRows([]);
            setBulkErrorMsg(parsed.error);
            return;
          }
          setBulkFileName(name);
          setBulkFileSize(kb);
          setBulkFileExt("XLSX");
          setBulkFilter("all");
          setBulkPreviewPage(1);
          setBulkRows(analyzeBulkInput(parsed.rows));
          if (parsed.truncatedCount && parsed.truncatedCount > 0) {
            showToastMsg(
              `Tệp vượt quá giới hạn 500 bản ghi/lần nhập: đã nạp 500 dòng đầu tiên, bỏ qua ${parsed.truncatedCount} dòng cuối.`,
              "warning",
            );
          }
          return;
        }
      }
    } catch {
      /* handled below with honest error */
    }
    setBulkFileName("");
    setBulkRows([]);
    setBulkErrorMsg(
      "Không thể đọc nội dung tệp .xlsx này. Vui lòng kiểm tra lại định dạng tệp Excel chuẩn (3 cột bắt buộc: Họ và tên, Email, Trường/Đơn vị) hoặc lưu dưới dạng .csv (UTF-8).",
    );
  };

  const isSysDraftDirty =
    quotaDraft.studentDailyRequests !== quotaConfig.studentDailyRequests ||
    quotaDraft.teacherDailyRequests !== quotaConfig.teacherDailyRequests ||
    quotaDraft.guestTrialLimit !== quotaConfig.guestTrialLimit ||
    quotaDraft.allowNewRegistrations !== quotaConfig.allowNewRegistrations ||
    quotaDraft.maintenanceMode !== quotaConfig.maintenanceMode;

  const attemptCloseSysSettings = () => {
    if (isSysDraftDirty) {
      setSysDiscardConfirmOpen(true);
      return;
    }
    setSysSettingsOpen(false);
    setSysDiscardConfirmOpen(false);
  };

  if (!user || user.role !== "admin") {
    return (
      <section
        className="axo-page-view active"
        id="view-admin-denied"
        aria-label="Từ chối truy cập Quản trị"
      >
        <div className="auth-standalone-shell">
          <div className="auth-top-bar">
            <button
              type="button"
              className="auth-brand-link"
              data-auth-home="1"
              aria-label="Về Trang chủ"
              title="Về Trang chủ"
              onClick={goHome}
            >
              <IconAxoLogo size={22} />
              <span>{BRAND_NAME}</span>
            </button>
          </div>
          <div className="auth-center-stage">
            <div className="auth-card" role="alert">
              <div className="auth-head">
                <h2 className="auth-title">
                  {!resolved
                    ? "Đang kiểm tra quyền truy cập..."
                    : !user
                      ? "Khu vực Quản trị yêu cầu đăng nhập"
                      : "Không có quyền truy cập Quản trị"}
                </h2>
                <p className="auth-subtitle">
                  {!resolved
                    ? "Vui lòng chờ hệ thống xác thực phiên đăng nhập hiện tại."
                    : !user
                      ? "Vui lòng đăng nhập bằng tài khoản Quản trị viên hệ thống để tiếp tục."
                      : `Tài khoản hiện tại không có quyền quản trị hệ thống ${BRAND_NAME}.`}
                </p>
              </div>
              {resolved && !user && (
                <button
                  type="button"
                  className="btn-auth-submit"
                  id="btn-rbac-go-login"
                  onClick={() => {
                    if (typeof window !== "undefined" && window.location.hash === "#admin") {
                      window.history.replaceState(null, "", window.location.pathname);
                    }
                    setView("login");
                  }}
                >
                  Đăng nhập Quản trị
                </button>
              )}
              <div className="auth-footer-Switch">
                <button
                  type="button"
                  className="btn-text-link"
                  id="btn-rbac-back-home"
                  onClick={() => {
                    if (typeof window !== "undefined" && window.location.hash === "#admin") {
                      window.history.replaceState(null, "", window.location.pathname);
                    }
                    goHome();
                  }}
                >
                  ← Về Trang chủ
                </button>
              </div>
            </div>
          </div>
          <div className="auth-bottom-spacer" />
        </div>
      </section>
    );
  }

  return (
    <>
      <section className="axo-page-view active" id="view-admin" aria-label={`Bảng điều khiển Quản trị ${BRAND_NAME}`}>
        <div
          className={`admin-shell${sidebarCollapsed ? " sb-collapsed" : ""}${mobileDrawerOpen ? " sb-mobile-open" : ""}`}
          id="admin-shell"
          onClick={() => closeAllPopovers()}
        >
          <div
            className={`admin-sidebar-backdrop${mobileDrawerOpen ? " open" : ""}`}
            id="admin-sidebar-backdrop"
            onClick={() => setMobileDrawerOpen(false)}
          />

          <aside
            className={`admin-sidebar${sidebarCollapsed ? " is-collapsed" : ""}${mobileDrawerOpen ? " mobile-open" : ""}`}
            id="admin-sidebar"
            aria-label="Điều hướng Quản trị"
          >
            <div className="admin-sb-top">
              <div className="admin-sb-brand-row">
                <button
                  type="button"
                  className={`admin-sb-brand${sidebarCollapsed && !mobileDrawerOpen ? " is-expand-trigger" : " is-static-brand"}`}
                  id="btn-admin-sb-brand"
                  tabIndex={sidebarCollapsed && !mobileDrawerOpen ? 0 : -1}
                  aria-label={sidebarCollapsed && !mobileDrawerOpen ? "Mở rộng thanh bên" : `${BRAND_NAME} Quản trị`}
                  aria-expanded={sidebarCollapsed && !mobileDrawerOpen ? false : undefined}
                  onClick={(e) => {
                    if (sidebarCollapsed && !mobileDrawerOpen) {
                      const wasKeyboard = e.detail === 0;
                      setSidebarCollapsed(false);
                      if (wasKeyboard) {
                        requestAnimationFrame(() => {
                          document.getElementById("btn-admin-sidebar-collapse")?.focus();
                        });
                      }
                    }
                  }}
                >
                  <span className="sb-logo-slot">
                    <span className="sb-logo-default">
                      <IconAxoSidebarLogo />
                    </span>
                    <span className="sb-logo-expand-icon" aria-hidden="true">
                      <svg viewBox="0 0 24 24" aria-hidden="true">
                        <rect x="3" y="3" width="18" height="18" rx="2.5" />
                        <line x1="9" y1="3" x2="9" y2="21" />
                        <polyline points="13 9 16 12 13 15" />
                      </svg>
                    </span>
                  </span>
                  <div className="admin-sb-brand-text">
                    <span className="admin-sb-brand-title">{BRAND_NAME}</span>
                    <span className="admin-sb-brand-sub">Quản trị</span>
                  </div>
                  <span className="admin-sb-tooltip" id="admin-sb-brand-tooltip">
                    Mở rộng thanh bên
                  </span>
                </button>

                <button
                  type="button"
                  className="btn-sb-collapse"
                  id="btn-admin-sidebar-collapse"
                  aria-label="Thu gọn thanh bên"
                  aria-expanded={!sidebarCollapsed}
                  title="Thu gọn thanh bên"
                  onClick={() => setSidebarCollapsed((v) => !v)}
                >
                  <svg viewBox="0 0 24 24" aria-hidden="true">
                    <rect x="3" y="3" width="18" height="18" rx="2.5" />
                    <line x1="9" y1="3" x2="9" y2="21" />
                    <polyline points="15 9 12 12 15 15" />
                  </svg>
                  <span className="admin-sb-tooltip" id="admin-sb-collapse-tooltip">
                    Thu gọn thanh bên
                  </span>
                </button>

                <button
                  type="button"
                  className="btn-admin-drawer-close"
                  id="btn-admin-drawer-close"
                  aria-label="Đóng menu điều hướng quản trị"
                  title="Đóng menu"
                  onClick={() => setMobileDrawerOpen(false)}
                >
                  <svg viewBox="0 0 24 24" aria-hidden="true">
                    <line x1="18" y1="6" x2="6" y2="18" />
                    <line x1="6" y1="6" x2="18" y2="18" />
                  </svg>
                </button>
              </div>

              <nav className="admin-sb-nav" aria-label="Danh mục quản trị">
                <button
                  type="button"
                  className={`admin-sb-item${adminTab === "overview" ? " is-active" : ""}`}
                  data-admin-tab="overview"
                  aria-current={adminTab === "overview" ? "page" : undefined}
                  aria-label="Tổng quan"
                  title="Tổng quan"
                  onClick={() => {
                    setAdminTab("overview");
                    setMobileDrawerOpen(false);
                  }}
                >
                  <svg viewBox="0 0 24 24" aria-hidden="true">
                    <rect x="3" y="3" width="7" height="7" rx="1.5" />
                    <rect x="14" y="3" width="7" height="7" rx="1.5" />
                    <rect x="3" y="14" width="7" height="7" rx="1.5" />
                    <rect x="14" y="14" width="7" height="7" rx="1.5" />
                  </svg>
                  <span className="admin-sb-label">Tổng quan</span>
                  <span className="admin-sb-tooltip">Tổng quan</span>
                </button>

                <button
                  type="button"
                  className={`admin-sb-item${adminTab === "accounts" ? " is-active" : ""}`}
                  data-admin-tab="accounts"
                  aria-current={adminTab === "accounts" ? "page" : undefined}
                  aria-label="Tài khoản"
                  title="Tài khoản"
                  onClick={() => {
                    setAdminTab("accounts");
                    setMobileDrawerOpen(false);
                  }}
                >
                  <svg viewBox="0 0 24 24" aria-hidden="true">
                    <path d="M17 21v-2a4 4 0 0 0-4-4H5a4 4 0 0 0-4 4v2" />
                    <circle cx="9" cy="7" r="4" />
                    <path d="M23 21v-2a4 4 0 0 0-3-3.87" />
                    <path d="M16 3.13a4 4 0 0 1 0 7.75" />
                  </svg>
                  <span className="admin-sb-label">Tài khoản</span>
                  <span className="admin-sb-tooltip">Tài khoản</span>
                </button>

                <button
                  type="button"
                  className={`admin-sb-item${adminTab === "analytics" ? " is-active" : ""}`}
                  data-admin-tab="analytics"
                  aria-current={adminTab === "analytics" ? "page" : undefined}
                  aria-label="Thống kê"
                  title="Thống kê"
                  onClick={() => {
                    setAdminTab("analytics");
                    setMobileDrawerOpen(false);
                  }}
                >
                  <svg viewBox="0 0 24 24" aria-hidden="true">
                    <line x1="18" y1="20" x2="18" y2="10" />
                    <line x1="12" y1="20" x2="12" y2="4" />
                    <line x1="6" y1="20" x2="6" y2="14" />
                  </svg>
                  <span className="admin-sb-label">Thống kê</span>
                  <span className="admin-sb-tooltip">Thống kê</span>
                </button>

                <button
                  type="button"
                  className={`admin-sb-item${adminTab === "audit" ? " is-active" : ""}`}
                  data-admin-tab="audit"
                  aria-current={adminTab === "audit" ? "page" : undefined}
                  aria-label="Nhật ký quản trị"
                  title="Nhật ký quản trị"
                  onClick={() => {
                    setAdminTab("audit");
                    setMobileDrawerOpen(false);
                  }}
                >
                  <svg viewBox="0 0 24 24" aria-hidden="true">
                    <path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z" />
                    <polyline points="14 2 14 8 20 8" />
                    <line x1="16" y1="13" x2="8" y2="13" />
                    <line x1="16" y1="17" x2="8" y2="17" />
                  </svg>
                  <span className="admin-sb-label">Nhật ký quản trị</span>
                  <span className="admin-sb-tooltip">Nhật ký quản trị</span>
                </button>
              </nav>
            </div>
          </aside>

          <div className="admin-content-col">
            <header
              className={`admin-header${mainScrolled ? " is-scrolled" : ""}`}
              id="admin-header"
              aria-label="Thanh tiêu đề Quản trị"
            >
              <div className="admin-header-left">
                <button
                  type="button"
                  className="btn-admin-mobile-menu"
                  id="btn-admin-mobile-menu"
                  aria-label="Mở menu điều hướng quản trị"
                  title="Menu điều hướng"
                  onClick={(e) => {
                    e.stopPropagation();
                    closeAllPopovers();
                    setMobileDrawerOpen(true);
                  }}
                >
                  <svg viewBox="0 0 24 24" aria-hidden="true">
                    <line x1="3" y1="6" x2="21" y2="6" />
                    <line x1="3" y1="12" x2="21" y2="12" />
                    <line x1="3" y1="18" x2="21" y2="18" />
                  </svg>
                </button>
              </div>

              <div className="admin-header-right" id="admin-header-right">
                <button
                  type="button"
                  className={`btn-admin-hdr-icon${notifOpen ? " is-open" : ""}`}
                  id="btn-admin-notif-bell"
                  aria-label={
                    effectiveNotifications.unreadCount > 0
                      ? `Thông báo (${effectiveNotifications.unreadCount} chưa đọc)`
                      : "Thông báo"
                  }
                  aria-haspopup="dialog"
                  aria-expanded={notifOpen}
                  title="Thông báo"
                  onClick={(e) => {
                    e.stopPropagation();
                    closeAllPopovers("notif");
                    setNotifItemMenuKey(null);
                    setNotifOpen((v) => !v);
                  }}
                >
                  <svg viewBox="0 0 24 24" aria-hidden="true">
                    <path d="M18 8A6 6 0 0 0 6 8c0 7-3 9-3 9h18s-3-2-3-9" />
                    <path d="M13.73 21a2 2 0 0 1-3.46 0" />
                  </svg>
                  {effectiveNotifications.unreadCount > 0 && (
                    <span className="admin-notif-badge" id="admin-notif-badge">
                      {effectiveNotifications.unreadCount > 99
                        ? "99+"
                        : effectiveNotifications.unreadCount}
                    </span>
                  )}
                </button>

                <button
                  type="button"
                  className={`btn-admin-account-trigger${accMenuOpen ? " is-open" : ""}`}
                  id="btn-admin-account-menu"
                  aria-label="Tài khoản Quản trị viên"
                  aria-haspopup="menu"
                  aria-expanded={accMenuOpen}
                  title="Tài khoản Quản trị viên"
                  onClick={(e) => {
                    e.stopPropagation();
                    closeAllPopovers("acc");
                    setAccMenuOpen((v) => !v);
                  }}
                >
                  <span className="admin-hdr-avatar">
                    {(user?.displayName?.trim().charAt(0) || "A").toUpperCase()}
                  </span>
                </button>

                <div
                  className={`admin-notif-popover${notifOpen ? " open" : ""}`}
                  id="admin-notif-popover"
                  role="dialog"
                  aria-label="Thông báo"
                  onClick={(e) => {
                    e.stopPropagation();
                    if (notifItemMenuKey) setNotifItemMenuKey(null);
                  }}
                >
                  <div className="notif-pop-head">
                    <div className="notif-pop-head-left">
                      <span className="notif-pop-title">Thông báo</span>
                      {!overviewError && effectiveNotifications.unreadCount > 0 && (
                        <span className="notif-pop-count" id="admin-notif-count">
                          {effectiveNotifications.unreadCount} chưa đọc
                        </span>
                      )}
                    </div>
                    {!overviewError && effectiveNotifications.unreadCount > 0 && (
                      <button
                        type="button"
                        className="notif-mark-read-btn"
                        id="btn-admin-notif-mark-all-read"
                        disabled={Boolean(notifBusyKey)}
                        onClick={() => void handleMarkAllNotificationsRead()}
                      >
                        Đánh dấu tất cả đã đọc
                      </button>
                    )}
                  </div>
                  {overviewError ? (
                    <div className="notif-error-box" id="admin-notif-error" role="alert">
                      <p>Không tải được danh sách thông báo từ máy chủ.</p>
                      <button
                        type="button"
                        className="btn-admin-sm"
                        disabled={overviewLoading}
                        onClick={() => void fetchAdminUsers()}
                      >
                        {overviewLoading ? "Đang thử lại..." : "Thử lại"}
                      </button>
                    </div>
                  ) : effectiveNotifications.items.length === 0 ? (
                    <>
                      <div className="notif-empty">Hiện không có thông báo mới.</div>
                      {effectiveNotifications.totalPendingCount > 0 && (
                        <div className="notif-pop-foot">
                          <button
                            type="button"
                            className="notif-view-all-btn"
                            id="btn-admin-notif-view-all"
                            onClick={() => {
                              setNotifOpen(false);
                              setNotifItemMenuKey(null);
                              setAdminTab("accounts");
                              setSearchQuery("");
                              setRoleFilter("all");
                              setStatusFilter("pending_teacher");
                              setCurrentPage(1);
                            }}
                          >
                            Xem tất cả yêu cầu ({effectiveNotifications.totalPendingCount})
                          </button>
                        </div>
                      )}
                    </>
                  ) : (
                    <>
                      <div className="notif-list">
                        {effectiveNotifications.items.map((item) => {
                          const menuOpen = notifItemMenuKey === item.eventKey;
                          const itemBusy = notifBusyKey === item.eventKey || notifBusyKey === "__all__";
                          return (
                            <div
                              key={item.eventKey}
                              className={`admin-notif-row${item.isRead ? " is-read" : " is-unread"}`}
                              data-notif-event-key={item.eventKey}
                              data-notif-read={item.isRead ? "true" : "false"}
                            >
                              <button
                                type="button"
                                className={`notif-item${item.isRead ? " is-read" : " is-unread"}`}
                                onClick={() => {
                                  if (!item.isRead) {
                                    void handleNotificationAction(item.eventKey, "mark_read", {
                                      silentSuccess: true,
                                    });
                                  }
                                  setNotifOpen(false);
                                  setNotifItemMenuKey(null);
                                  setAdminTab("accounts");
                                  setSearchQuery("");
                                  setRoleFilter("all");
                                  setStatusFilter("pending_teacher");
                                  setCurrentPage(1);
                                }}
                              >
                                <span
                                  className={`notif-unread-dot${item.isRead ? " is-hidden" : ""}`}
                                  aria-hidden="true"
                                />
                                <span className="sr-only">
                                  {item.isRead ? "Đã đọc: " : "Chưa đọc: "}
                                </span>
                                <span className="notif-item-icon" aria-hidden="true">
                                  <svg viewBox="0 0 24 24">
                                    <path d="M16 21v-2a4 4 0 0 0-4-4H6a4 4 0 0 0-4 4v2" />
                                    <circle cx="9" cy="7" r="4" />
                                    <polyline points="16 11 18 13 22 9" />
                                  </svg>
                                </span>
                                <span className="notif-item-body">
                                  <span className="notif-item-title">{item.userName}</span>
                                  <span className="notif-item-desc">Yêu cầu cấp quyền giáo viên</span>
                                  <span className="notif-item-sub">
                                    {item.school || item.userEmail}
                                  </span>
                                </span>
                              </button>

                              <div className="admin-notif-item-actions" onClick={(e) => e.stopPropagation()}>
                                <button
                                  type="button"
                                  className={`notif-item-more-btn${menuOpen ? " is-open" : ""}`}
                                  data-notif-more-key={item.eventKey}
                                  aria-label={`Thao tác thông báo của ${item.userName}`}
                                  aria-haspopup="menu"
                                  aria-expanded={menuOpen}
                                  disabled={itemBusy}
                                  onClick={(e) => {
                                    e.stopPropagation();
                                    setNotifItemMenuKey((prev) =>
                                      prev === item.eventKey ? null : item.eventKey,
                                    );
                                  }}
                                >
                                  ⋯
                                </button>
                                {menuOpen && (
                                  <div
                                    className="admin-notif-item-menu"
                                    role="menu"
                                    aria-label="Thao tác thông báo"
                                  >
                                    <button
                                      type="button"
                                      className="admin-dots-menu-item"
                                      role="menuitem"
                                      data-notif-act={item.isRead ? "mark_unread" : "mark_read"}
                                      disabled={itemBusy}
                                      onClick={() =>
                                        void handleNotificationAction(
                                          item.eventKey,
                                          item.isRead ? "mark_unread" : "mark_read",
                                        )
                                      }
                                    >
                                      <span>
                                        {item.isRead ? "Đánh dấu chưa đọc" : "Đánh dấu đã đọc"}
                                      </span>
                                    </button>
                                    <button
                                      type="button"
                                      className="admin-dots-menu-item"
                                      role="menuitem"
                                      data-notif-act="dismiss"
                                      disabled={itemBusy}
                                      onClick={() =>
                                        void handleNotificationAction(item.eventKey, "dismiss")
                                      }
                                    >
                                      <span>Ẩn thông báo</span>
                                    </button>
                                  </div>
                                )}
                              </div>
                            </div>
                          );
                        })}
                      </div>
                      <div className="notif-pop-foot">
                        <button
                          type="button"
                          className="notif-view-all-btn"
                          id="btn-admin-notif-view-all"
                          onClick={() => {
                            setNotifOpen(false);
                            setNotifItemMenuKey(null);
                            setAdminTab("accounts");
                            setSearchQuery("");
                            setRoleFilter("all");
                            setStatusFilter("pending_teacher");
                            setCurrentPage(1);
                          }}
                        >
                          Xem tất cả yêu cầu
                        </button>
                      </div>
                    </>
                  )}
                </div>

                <div
                  className={`admin-account-dropdown${accMenuOpen ? " open" : ""}`}
                  id="admin-account-dropdown"
                  role="menu"
                  aria-label="Tài khoản Quản trị viên"
                  onClick={(e) => e.stopPropagation()}
                >
                  <div className="admin-acc-head" id="admin-account-dropdown-info-head">
                    <div className="admin-acc-name">{user?.displayName || "Quản trị viên"}</div>
                    <div className="admin-acc-email">{user?.email || "Chưa cấu hình email"}</div>
                    <div className="admin-acc-role-badge">
                      <span className="admin-acc-role-pill">Quản trị viên</span>
                    </div>
                  </div>
                  <div className="admin-acc-menu-list">
                    <button
                      type="button"
                      className="admin-acc-menu-item"
                      role="menuitem"
                      data-admin-acc-act="profile"
                      onClick={() => {
                        setAccMenuOpen(false);
                        openAccountModal("profile");
                      }}
                    >
                      <svg viewBox="0 0 24 24" aria-hidden="true">
                        <path d="M20 21v-2a4 4 0 0 0-4-4H8a4 4 0 0 0-4 4v2" />
                        <circle cx="12" cy="7" r="4" />
                      </svg>
                      <span>Cài đặt tài khoản</span>
                    </button>
                    <button
                      type="button"
                      className={`admin-acc-menu-item${sysSettingsOpen ? " is-active" : ""}`}
                      role="menuitem"
                      data-admin-acc-act="system-settings"
                      onClick={() => {
                        setAccMenuOpen(false);
                        setSysSettingsOpen(true);
                      }}
                    >
                      <svg viewBox="0 0 24 24" aria-hidden="true">
                        <line x1="4" y1="21" x2="4" y2="14" />
                        <line x1="4" y1="10" x2="4" y2="3" />
                        <line x1="12" y1="21" x2="12" y2="12" />
                        <line x1="12" y1="8" x2="12" y2="3" />
                        <line x1="20" y1="21" x2="20" y2="16" />
                        <line x1="20" y1="12" x2="20" y2="3" />
                        <line x1="1" y1="14" x2="7" y2="14" />
                        <line x1="9" y1="8" x2="15" y2="8" />
                        <line x1="17" y1="16" x2="23" y2="16" />
                      </svg>
                      <span>Cài đặt hệ thống</span>
                    </button>
                    <button
                      type="button"
                      className="admin-acc-menu-item"
                      id="btn-admin-back-workspace"
                      role="menuitem"
                      data-admin-acc-act="learning"
                      onClick={() => {
                        setAccMenuOpen(false);
                        setNotifOpen(false);
                        if (typeof window !== "undefined" && window.location.hash === "#admin") {
                          window.history.replaceState(null, "", window.location.pathname);
                        }
                        goHome();
                      }}
                    >
                      <svg viewBox="0 0 24 24" aria-hidden="true">
                        <path d="m3 10 9-7 9 7v10a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2V10Z" />
                        <path d="M9 21V12h6v9" />
                      </svg>
                      <span>Về không gian học</span>
                    </button>
                    <div className="admin-acc-menu-sep" role="separator" />
                    <button
                      type="button"
                      className="admin-acc-menu-item danger"
                      role="menuitem"
                      data-admin-acc-act="logout"
                      onClick={() => {
                        setAccMenuOpen(false);
                        setNotifOpen(false);
                        void logout().then((ok) => {
                          if (!ok) {
                            useToastStore.getState().showToast({
                              id: "auth-logout-failed",
                              tone: "error",
                              title: "Không thể đăng xuất",
                              description: "Không thu hồi được phiên trên máy chủ. Vui lòng thử lại.",
                            });
                            return;
                          }
                          void import("./landing/landing-geometry-data")
                            .then((m) => m.clearIntendedDestination())
                            .catch(() => {});
                          void import("./ProblemInput")
                            .then((m) => m.clearSavedDraftAttachments())
                            .catch(() => {});
                          if (typeof window !== "undefined" && window.location.hash === "#admin") {
                            window.history.replaceState(null, "", window.location.pathname);
                          }
                          useAppStore.getState().enterGuestWorkspaceAfterLogout();
                        });
                      }}
                    >
                      <svg viewBox="0 0 24 24" aria-hidden="true">
                        <path d="M9 21H5a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2h4" />
                        <polyline points="16 17 21 12 16 7" />
                        <line x1="21" y1="12" x2="9" y2="12" />
                      </svg>
                      <span>Đăng xuất</span>
                    </button>
                  </div>
                </div>
              </div>
            </header>

            <div
              ref={adminMainRef}
              className="admin-main-area"
              id="admin-main-mount"
              data-admin-page={adminTab}
              data-admin-load-state={adminLoadState}
              onScroll={(e) => setMainScrolled(e.currentTarget.scrollTop > 4)}
            >
              {isInitialLoading && (
                <div
                  className="admin-load-error-banner is-loading"
                  id="admin-loading-banner"
                  role="status"
                  aria-live="polite"
                  data-admin-load-state="loading"
                >
                  <div className="admin-load-error-copy">
                    <strong>Đang tải dữ liệu quản trị từ máy chủ...</strong>
                    <span>Vui lòng chờ trong giây lát để đồng bộ số liệu tài khoản và trạng thái dịch vụ.</span>
                  </div>
                </div>
              )}
              {overviewError && (() => {
                const bannerTitle =
                  loadMeta.bannerTitle ?? "Không tải được dữ liệu quản trị từ máy chủ.";
                const normBanner = (s: string) =>
                  s.trim().replace(/[.。!！]+$/u, "").toLocaleLowerCase("vi-VN");
                const bannerDetail =
                  normBanner(overviewError) === normBanner(bannerTitle)
                    ? "Dữ liệu quản trị chưa thể tải từ máy chủ lúc này. Vui lòng thử lại sau ít giây."
                    : overviewError;
                return (
                  <div
                    className="admin-load-error-banner"
                    id="admin-load-error-banner"
                    role="alert"
                    data-admin-load-state={overviewFailureKind ?? "query_failed"}
                  >
                    <div className="admin-load-error-copy">
                      <strong>{bannerTitle}</strong>
                      <span>{bannerDetail}</span>
                    </div>
                    <button
                      type="button"
                      className="btn-admin-sm"
                      id="btn-admin-retry-overview"
                      disabled={overviewLoading}
                      onClick={() => void fetchAdminUsers()}
                    >
                      {overviewLoading ? "Đang thử lại..." : "Thử lại"}
                    </button>
                  </div>
                );
              })()}
              {adminTab === "overview" ? (
                <>
                  <div className="admin-page-head-group" id="admin-page-head-group">
                    <h1 className="admin-content-page-title" id="admin-page-title">
                      Tổng quan hệ thống
                    </h1>
                    <p className="admin-page-intro" id="admin-page-intro">
                      Theo dõi các chỉ số vận hành và những yêu cầu cần xử lý.
                    </p>
                  </div>

                  {(() => {
                    const rt = overviewStats.runtimeDiagnostics;
                    const dialectLabel =
                      overviewStats.databaseDialect === "postgresql"
                        ? "PostgreSQL"
                        : overviewStats.databaseDialect === "sqlite"
                          ? "SQLite"
                          : overviewStats.databaseDialect || null;
                    const isLocalOnly = Boolean(rt?.localOnlyMode);
                    const isReplayMode = rt?.hybridRouteMode === "staging-replay";
                    const aiConfigured =
                      rt?.externalAiConfigured ?? overviewStats.aiServiceConfigured;
                    const liveAllowed = rt?.allowLiveAi ?? overviewStats.allowLiveAi;
                    const sysHealthValue = isInitialLoading
                      ? "Đang tải..."
                      : showLoadErrPlaceholder
                        ? overviewFailureKind === "disconnected"
                          ? "Mất kết nối"
                          : overviewFailureKind === "service_unavailable"
                            ? "Dịch vụ gián đoạn"
                            : overviewFailureKind === "auth_error"
                              ? "Cần đăng nhập lại"
                              : "Lỗi truy vấn"
                        : overviewStats.dbConnected === false
                          ? "Lỗi CSDL"
                          : overviewStats.dbConnected === true && isLocalOnly
                            ? rt?.localSlmProvisioned === false
                              ? "Thiếu mô hình đọc đề"
                              : "Hoạt động (Cục bộ)"
                            : overviewStats.dbConnected === true && isReplayMode
                              ? "Chế độ kiểm thử"
                              : overviewStats.dbConnected === true &&
                                  aiConfigured === true &&
                                  liveAllowed !== false
                                ? "Hoạt động"
                                : overviewStats.dbConnected === true && liveAllowed === false
                                  ? "CSDL sẵn sàng"
                                  : overviewStats.dbConnected === true && aiConfigured === false
                                    ? "CSDL sẵn sàng"
                                    : "Chưa xác định";
                    const dbSummary =
                      overviewStats.dbConnected === true
                        ? `CSDL: ${dialectLabel ?? "Đã kết nối"}`
                        : overviewStats.dbConnected === false
                          ? "CSDL: Mất kết nối"
                          : "CSDL: Chưa xác định";
                    const runtimeSummary = isLocalOnly
                      ? rt?.localSlmProvisioned === false
                        ? "Mô hình đọc đề máy chủ chưa sẵn sàng"
                        : "Xử lý cục bộ trên máy chủ (Local-only)"
                      : isReplayMode
                        ? "Hybrid · Replay nội bộ"
                        : liveAllowed === false
                          ? rt?.localParserAvailable
                            ? "Local Parser · AI ngoài tạm tắt"
                            : "AI ngoài: tạm tắt"
                          : aiConfigured === true
                            ? "Hybrid · AI ngoài đã cấu hình"
                            : aiConfigured === false
                              ? rt?.localParserAvailable
                                ? "Local Parser · Chưa cấu hình AI ngoài"
                                : "AI ngoài: chưa cấu hình"
                              : "Hybrid · Chưa xác định AI ngoài";
                    const sysHealthSub = isInitialLoading
                      ? "Đang kiểm tra trạng thái máy chủ..."
                      : showLoadErrPlaceholder
                        ? loadMeta.unavailableShortLabel
                        : `${dbSummary} · ${runtimeSummary}`;
                    return (
                  <div
                    className={`admin-overview-flow${pendingTeachers.length > 0 ? " has-pending-priority" : ""}`}
                  >
                  <div className="admin-kpi-grid admin-kpi-grid-4" id="admin-overview-kpi-grid">
                    <div className="admin-kpi-card">
                      <div className="admin-kpi-lbl">
                        <span>Tổng tài khoản</span>
                      </div>
                      <div className="admin-kpi-val">
                        {dataUnavailable ? "—" : totalUsersCount.toLocaleString("vi-VN")}
                      </div>
                      <div className="admin-kpi-sub">
                        {dataUnavailable ? (
                          loadMeta.unavailableShortLabel
                        ) : (
                          <>
                            <span>
                              {studentCount} học sinh · {teacherVerifiedCount} giáo viên · {adminCount} quản trị
                            </span>
                            {lockedCount > 0 && (
                              <span className="admin-kpi-sub-note">
                                Trong đó có {lockedCount} tài khoản bị khóa
                              </span>
                            )}
                          </>
                        )}
                      </div>
                    </div>
                    <div className="admin-kpi-card">
                      <div className="admin-kpi-lbl">
                        <span>Yêu cầu chờ duyệt</span>
                      </div>
                      <div className="admin-kpi-val">
                        {dataUnavailable ? "—" : pendingTeachers.length.toLocaleString("vi-VN")}
                      </div>
                      <div className="admin-kpi-sub">
                        {dataUnavailable ? (
                          loadMeta.unavailableShortLabel
                        ) : pendingTeachers.length > 0 ? (
                          <button
                            type="button"
                            className="admin-kpi-inline-link"
                            onClick={() => {
                              setAdminTab("accounts");
                              setSearchQuery("");
                              setRoleFilter("all");
                              setStatusFilter("pending_teacher");
                              setCurrentPage(1);
                            }}
                          >
                            Yêu cầu cấp quyền giáo viên →
                          </button>
                        ) : (
                          "Không có yêu cầu cấp quyền giáo viên"
                        )}
                      </div>
                    </div>
                    <div className="admin-kpi-card">
                      <div className="admin-kpi-lbl">
                        <span>Lượt phân tích hôm nay</span>
                      </div>
                      <div className="admin-kpi-val">
                        {dataUnavailable
                          ? "—"
                          : overviewStats.analysesToday.toLocaleString("vi-VN")}
                      </div>
                      <div className="admin-kpi-sub">
                        {dataUnavailable
                          ? loadMeta.unavailableShortLabel
                          : overviewStats.analyses7d > 0
                            ? `7 ngày: ${overviewStats.analyses7d.toLocaleString("vi-VN")} lượt · ${overviewStats.succeeded7d}/${overviewStats.analyses7d} thành công`
                            : overviewStats.totalAnalyses > 0
                              ? `Tổng ghi nhận: ${overviewStats.succeededRequests}/${overviewStats.totalAnalyses} thành công`
                              : `0/0 yêu cầu · ${typeof overviewStats.totalHistoryEntries === "number" ? overviewStats.totalHistoryEntries : "—"} phiên lưu`}
                      </div>
                    </div>
                    <div className="admin-kpi-card">
                      <div className="admin-kpi-lbl">
                        <span>Trạng thái hệ thống</span>
                      </div>
                      <div
                        className={`admin-kpi-val${sysHealthValue === "Chưa xác định" || isInitialLoading ? " is-empty-metric" : ""}`}
                      >
                        {sysHealthValue}
                      </div>
                      <div className="admin-kpi-sub">{sysHealthSub}</div>
                    </div>
                  </div>

                  <div className="admin-panel-card admin-db-infra-panel" id="admin-overview-db-panel">
                    <div className="admin-panel-head">
                      <div>
                        <h2 className="admin-panel-title">Cơ sở dữ liệu &amp; Hạ tầng</h2>
                        <div className="admin-panel-sub">
                          {isInitialLoading
                            ? "Đang kiểm tra kết nối cơ sở dữ liệu và hạ tầng máy chủ..."
                            : showLoadErrPlaceholder
                              ? `${loadMeta.unavailableShortLabel}.`
                              : `Truy vấn kiểm tra thực tế (${dialectLabel ?? "CSDL"})${typeof overviewStats.dbLatencyMs === "number" ? ` · ${overviewStats.dbLatencyMs} ms` : ""}${overviewStats.alembicRevision ? ` · Migration ${overviewStats.alembicRevision}` : ""}`}
                        </div>
                      </div>
                      <button
                        type="button"
                        className="btn-admin-sm"
                        id="btn-overview-open-service"
                        onClick={() => {
                          setSysSettingsTab("service");
                          setSysSettingsOpen(true);
                        }}
                      >
                        Chi tiết dịch vụ →
                      </button>
                    </div>
                    <div className="admin-db-metrics-grid" id="admin-overview-db-metrics">
                      <div className="admin-db-metric-cell" data-db-metric="connection">
                        <span className="admin-db-metric-lbl">Kết nối CSDL</span>
                        <span className="admin-db-metric-val">
                          {isInitialLoading
                            ? "Đang kiểm tra..."
                            : showLoadErrPlaceholder
                              ? overviewFailureKind === "disconnected"
                                ? "Mất kết nối"
                                : overviewFailureKind === "service_unavailable"
                                  ? "Dịch vụ gián đoạn"
                                  : "Không khả dụng"
                              : overviewStats.dbConnected === true
                                ? `Sẵn sàng (${dialectLabel ?? "CSDL"})`
                                : overviewStats.dbConnected === false
                                  ? "Lỗi kết nối"
                                  : "Chưa xác định"}
                        </span>
                        <span className="admin-db-metric-sub">
                          {isInitialLoading
                            ? "Đang đo độ trễ kết nối..."
                            : showLoadErrPlaceholder
                              ? loadMeta.unavailableShortLabel
                              : typeof overviewStats.dbLatencyMs === "number"
                                ? `Độ trễ SELECT 1: ${overviewStats.dbLatencyMs} ms`
                                : "Kiểm tra kết nối trực tiếp"}
                        </span>
                      </div>
                      <div className="admin-db-metric-cell" data-db-metric="schema">
                        <span className="admin-db-metric-lbl">Lược đồ &amp; Pool</span>
                        <span className="admin-db-metric-val">
                          {isInitialLoading
                            ? "Đang tải..."
                            : showLoadErrPlaceholder || overviewStats.dbConnected === false
                              ? "Không khả dụng"
                              : overviewStats.alembicRevision
                                ? `${overviewStats.alembicRevision}${
                                    overviewStats.alembicUpToDate === true
                                      ? " (mới nhất)"
                                      : overviewStats.alembicUpToDate === false
                                        ? " (lệch head)"
                                        : ""
                                  }`
                                : overviewStats.databaseDialect === "sqlite"
                                  ? "Khởi tạo chuẩn (SQLite)"
                                  : "Chưa có dữ liệu"}
                        </span>
                        <span className="admin-db-metric-sub">
                          {isInitialLoading
                            ? "Đang đọc thông số phiên và lược đồ..."
                            : showLoadErrPlaceholder || overviewStats.dbConnected === false
                              ? "Không đo được khi mất kết nối CSDL"
                              : overviewStats.dbPool
                                ? `Pool PG: ${overviewStats.dbPool.checkedOut}/${overviewStats.dbPool.size} đang dùng · tràn ${overviewStats.dbPool.overflow}`
                                : overviewStats.dbPoolSupported === false || overviewStats.databaseDialect === "sqlite"
                                  ? `Không áp dụng pool (SQLite)${
                                      typeof overviewStats.totalActiveSessions === "number"
                                        ? ` · ${overviewStats.totalActiveSessions.toLocaleString("vi-VN")} phiên`
                                        : ""
                                    }`
                                  : typeof overviewStats.totalActiveSessions === "number"
                                    ? `${overviewStats.totalActiveSessions.toLocaleString("vi-VN")} phiên đang mở`
                                    : "Không hỗ trợ chỉ số pool"}
                        </span>
                      </div>
                      <div className="admin-db-metric-cell" data-db-metric="content">
                        <span className="admin-db-metric-lbl">Kho dữ liệu học tập</span>
                        <span className="admin-db-metric-val">
                          {dataUnavailable ||
                          overviewStats.dbConnected === false ||
                          overviewStats.cachedProblems === null
                            ? "—"
                            : `${overviewStats.cachedProblems.toLocaleString("vi-VN")} bài cache`}
                        </span>
                        <span className="admin-db-metric-sub">
                          {isInitialLoading
                            ? "Đang tải số liệu..."
                            : showLoadErrPlaceholder ||
                                overviewStats.dbConnected === false ||
                                overviewStats.totalSavedSimulations === null ||
                                overviewStats.totalSharedSimulations === null
                              ? "Không có dữ liệu"
                              : `${overviewStats.totalSavedSimulations.toLocaleString("vi-VN")} bài lưu · ${overviewStats.totalSharedSimulations.toLocaleString("vi-VN")} liên kết chia sẻ`}
                        </span>
                      </div>
                      <div className="admin-db-metric-cell" data-db-metric="services">
                        <span className="admin-db-metric-lbl">Email &amp; OCR cục bộ</span>
                        <span className="admin-db-metric-val">
                          {isInitialLoading
                            ? "Đang tải..."
                            : showLoadErrPlaceholder
                              ? "—"
                              : overviewStats.emailReadiness?.available
                                ? "Email sẵn sàng"
                                : "Email tắt/thiếu"}
                        </span>
                        <span className="admin-db-metric-sub">
                          {isInitialLoading
                            ? "Đang kiểm tra cấu hình dịch vụ..."
                            : showLoadErrPlaceholder
                              ? "Không có dữ liệu"
                              : overviewStats.localOcrAvailable === true
                                ? "Local OCR: Sẵn sàng"
                                : overviewStats.localOcrStatus === "misconfigured"
                                  ? "Local OCR: Thiếu cấu hình"
                                  : overviewStats.localOcrAvailable === false
                                    ? "Local OCR: Đang tắt (ngoài v1.0)"
                                    : "Local OCR: Chưa xác định"}
                        </span>
                      </div>
                    </div>
                  </div>

                  <div className="admin-panel-card admin-pending-panel" id="admin-pending-panel">
                    <div className="admin-panel-head">
                      <div>
                        <h2 className="admin-panel-title">
                          Yêu cầu chờ cấp quyền Giáo viên ({dataUnavailable ? "—" : pendingTeachers.length})
                        </h2>
                        <div className="admin-panel-sub">
                          Mặc định sắp xếp yêu cầu cũ nhất trước để xử lý theo thứ tự gửi.
                        </div>
                      </div>
                      <button
                        type="button"
                        className="btn-admin-sm"
                        data-goto-admin-tab="accounts"
                        onClick={() => setAdminTab("accounts")}
                      >
                        Xem tất cả tài khoản ({dataUnavailable ? "—" : totalUsersCount}) →
                      </button>
                    </div>
                    {pendingTeachers.length === 0 ? (
                      <div className="lib-empty-state admin-empty-inline">
                        {isInitialLoading
                          ? "Đang tải danh sách yêu cầu từ máy chủ..."
                          : showLoadErrPlaceholder
                            ? "Không tải được dữ liệu yêu cầu từ máy chủ."
                            : "Hiện không có yêu cầu cấp quyền Giáo viên nào đang chờ xử lý."}
                      </div>
                    ) : (
                      <div className="admin-table-wrap">
                        <table className="admin-table" id="admin-pending-table">
                          <thead>
                            <tr>
                              {renderSortableTh("Người đăng ký", "name", "asc", pendingSort, togglePendingSort)}
                              <th className="admin-col-desktop-only is-sortable">
                                <button
                                  type="button"
                                  className={`th-sort-btn${pendingSort.field === "school" ? " is-sorted" : ""}`}
                                  onClick={() => togglePendingSort("school", "asc")}
                                >
                                  <span>Đơn vị công tác</span>
                                  <span className="sort-arrow" aria-hidden="true">
                                    {pendingSort.field === "school"
                                      ? pendingSort.dir === "asc"
                                        ? "↑"
                                        : "↓"
                                      : "↕"}
                                  </span>
                                </button>
                              </th>
                              <th className="admin-col-desktop-only is-sortable">
                                <button
                                  type="button"
                                  className={`th-sort-btn${pendingSort.field === "joinedTs" ? " is-sorted" : ""}`}
                                  onClick={() => togglePendingSort("joinedTs", "asc")}
                                >
                                  <span>Ngày gửi yêu cầu</span>
                                  <span className="sort-arrow" aria-hidden="true">
                                    {pendingSort.field === "joinedTs"
                                      ? pendingSort.dir === "asc"
                                        ? "↑"
                                        : "↓"
                                      : "↕"}
                                  </span>
                                </button>
                              </th>
                              <th className="admin-col-desktop-only is-sortable">
                                <button
                                  type="button"
                                  className={`th-sort-btn${pendingSort.field === "statusOrder" ? " is-sorted" : ""}`}
                                  onClick={() => togglePendingSort("statusOrder", "asc")}
                                >
                                  <span>Trạng thái yêu cầu</span>
                                  <span className="sort-arrow" aria-hidden="true">
                                    {pendingSort.field === "statusOrder"
                                      ? pendingSort.dir === "asc"
                                        ? "↑"
                                        : "↓"
                                      : "↕"}
                                  </span>
                                </button>
                              </th>
                              <th>Thao tác</th>
                            </tr>
                          </thead>
                          <tbody>
                            {sortedPendingTeachers.map((u) => (
                              <tr key={u.id}>
                                <td>
                                  <strong>{u.name}</strong>
                                  <div className="admin-cell-sub">{u.email}</div>
                                  <div className="admin-mobile-user-meta">
                                    <span className="admin-cell-sub-inline">
                                      {u.school} · {u.joinedAt}
                                    </span>
                                  </div>
                                </td>
                                <td className="admin-col-desktop-only">{u.school}</td>
                                <td className="admin-col-desktop-only admin-td-tabular">{u.joinedAt}</td>
                                <td className="admin-col-desktop-only">
                                  <span className="role-chip pending">Học sinh · Chờ cấp quyền GV</span>
                                </td>
                                <td>
                                  <div className="admin-action-cell admin-pending-actions">
                                    <button
                                      type="button"
                                      className="btn-admin-sm approve"
                                      onClick={() =>
                                        setConfirmAction({
                                          mode: "single",
                                          type: "grant_teacher",
                                          user: u,
                                        })
                                      }
                                    >
                                      Cấp quyền Giáo viên
                                    </button>
                                    <button
                                      type="button"
                                      className="btn-admin-sm"
                                      onClick={(e) => openDetailModal(u, e.currentTarget)}
                                    >
                                      Chi tiết
                                    </button>
                                  </div>
                                </td>
                              </tr>
                            ))}
                          </tbody>
                        </table>
                      </div>
                    )}
                  </div>
                  </div>
                    );
                  })()}
                </>
              ) : adminTab === "accounts" ? (
                <>
                  <div className="admin-page-head-row" id="admin-accounts-head-row">
                    <div className="admin-page-head-group" id="admin-page-head-group">
                      <h1 className="admin-content-page-title" id="admin-page-title">
                        Tài khoản
                      </h1>
                      <p className="admin-page-intro" id="admin-page-intro">
                        Tra cứu, lọc theo vai trò và trạng thái, điều chỉnh hạn mức cá nhân và quản lý tài khoản người dùng.
                      </p>
                    </div>
                    <div className="admin-head-actions">
                      <button
                        type="button"
                        className="btn-admin-export"
                        id="btn-admin-export-users"
                        onClick={() =>
                          void handleExportCsv(
                            "/api/admin/export/users",
                            brandExportFilename("danh-sach-tai-khoan.csv"),
                          )
                        }
                      >
                        Xuất CSV
                      </button>
                      <div className="admin-add-account-wrap" id="admin-add-account-dropdown-wrap">
                      <button
                        type="button"
                        className={`btn-admin-add-account${addAccMenuOpen ? " is-open" : ""}`}
                        id="btn-admin-add-account-menu"
                        aria-haspopup="menu"
                        aria-expanded={addAccMenuOpen}
                        aria-controls="admin-add-account-dropdown"
                        onClick={(e) => {
                          e.stopPropagation();
                          closeAllPopovers("add");
                          setAddAccMenuOpen((v) => !v);
                        }}
                      >
                        <svg className="add-acc-plus-ico" viewBox="0 0 24 24" aria-hidden="true">
                          <line x1="12" y1="5" x2="12" y2="19" />
                          <line x1="5" y1="12" x2="19" y2="12" />
                        </svg>
                        <span>Thêm tài khoản</span>
                        <svg className="add-acc-caret" viewBox="0 0 24 24" aria-hidden="true">
                          <polyline points="6 9 12 15 18 9" />
                        </svg>
                      </button>
                      <div
                        className={`admin-add-account-dropdown${addAccMenuOpen ? " open" : ""}`}
                        id="admin-add-account-dropdown"
                        role="menu"
                        aria-label="Tùy chọn thêm tài khoản"
                        onClick={(e) => e.stopPropagation()}
                      >
                        <button
                          type="button"
                          className="admin-add-account-item"
                          role="menuitem"
                          id="btn-add-acc-manual"
                          data-add-acc-act="manual"
                          onClick={() => {
                            setAddAccMenuOpen(false);
                            setCreateUserOpen(true);
                          }}
                        >
                          <span className="item-ico" aria-hidden="true">
                            <svg viewBox="0 0 24 24">
                              <path d="M16 21v-2a4 4 0 0 0-4-4H6a4 4 0 0 0-4 4v2" />
                              <circle cx="9" cy="7" r="4" />
                              <line x1="19" y1="8" x2="19" y2="14" />
                              <line x1="22" y1="11" x2="16" y2="11" />
                            </svg>
                          </span>
                          <span className="admin-add-account-item-txt">
                            <span className="admin-add-account-item-title">Tạo tài khoản thủ công</span>
                            <span className="admin-add-account-item-sub">
                              Nhập từng học sinh · Mặc định Học sinh
                            </span>
                          </span>
                        </button>
                        <button
                          type="button"
                          className="admin-add-account-item"
                          role="menuitem"
                          id="btn-add-acc-excel"
                          data-add-acc-act="excel"
                          onClick={() => {
                            setAddAccMenuOpen(false);
                            setBulkStep(1);
                            setBulkFileName("");
                            setBulkFileSize("");
                            setBulkFileExt("");
                            setBulkRows([]);
                            setBulkFilter("all");
                            setBulkPreviewPage(1);
                            setBulkErrorMsg("");
                            setBulkStep4Error("");
                            setBulkResult(null);
                            if (bulkFileInputRef.current) bulkFileInputRef.current.value = "";
                            setBulkImportOpen(true);
                          }}
                        >
                          <span className="item-ico" aria-hidden="true">
                            <svg viewBox="0 0 24 24">
                              <path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z" />
                              <polyline points="14 2 14 8 20 8" />
                              <path d="M12 18v-6" />
                              <polyline points="9 15 12 12 15 15" />
                            </svg>
                          </span>
                          <span className="admin-add-account-item-txt">
                            <span className="admin-add-account-item-title">Nhập danh sách từ Excel</span>
                            <span className="admin-add-account-item-sub">
                              Kiểm tra & xem trước 4 bước (.csv, .xlsx)
                            </span>
                          </span>
                        </button>
                        <div className="admin-add-account-sep" role="separator" />
                        <button
                          type="button"
                          className="admin-add-account-item"
                          role="menuitem"
                          id="btn-add-acc-template"
                          data-add-acc-act="template"
                          onClick={() => {
                            setAddAccMenuOpen(false);
                            handleDownloadSampleCsv();
                          }}
                        >
                          <span className="item-ico" aria-hidden="true">
                            <svg viewBox="0 0 24 24">
                              <path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4" />
                              <polyline points="7 10 12 15 17 10" />
                              <line x1="12" y1="15" x2="12" y2="3" />
                            </svg>
                          </span>
                          <span className="admin-add-account-item-txt">
                            <span className="admin-add-account-item-title">Tải tệp mẫu</span>
                            <span className="admin-add-account-item-sub">
                              Mẫu 3 cột chuẩn: Họ và tên, Email, Trường/Đơn vị
                            </span>
                          </span>
                        </button>
                      </div>
                    </div>
                    </div>
                  </div>

                  <div className="admin-panel-card">
                    <div className="admin-accounts-toolbar" id="admin-accounts-toolbar">
                      <div className="admin-accounts-search-col">
                        <input
                          type="search"
                          id="admin-user-search-input"
                          className="auth-input"
                          placeholder="Tìm kiếm tài khoản..."
                          value={searchQuery}
                          onChange={(e) => {
                            setSearchQuery(e.target.value);
                            setCurrentPage(1);
                          }}
                          aria-label="Tìm theo tên, email, tên đăng nhập hoặc trường học"
                        />
                      </div>

                      <div className="admin-accounts-filter-wrap" id="admin-accounts-filter-wrap">
                        <button
                          type="button"
                          className={`btn-admin-filter-trigger${filterOpen ? " is-open" : ""}${activeFilterCount > 0 ? " has-active-filters" : ""}`}
                          id="btn-admin-accounts-filter"
                          aria-haspopup="dialog"
                          aria-expanded={filterOpen}
                          aria-controls="admin-accounts-filter-popover"
                          onClick={(e) => {
                            e.stopPropagation();
                            closeAllPopovers("filter");
                            setFilterOpen((v) => !v);
                          }}
                        >
                          <svg viewBox="0 0 24 24" aria-hidden="true">
                            <polygon points="22 3 2 3 10 12.46 10 19 14 21 14 12.46 22 3" />
                          </svg>
                          <span>Bộ lọc</span>
                          {activeFilterCount > 0 && (
                            <span
                              className="filter-active-badge show"
                              id="admin-filter-active-badge"
                              aria-label={`${activeFilterCount} điều kiện lọc đang áp dụng`}
                            >
                              {activeFilterCount}
                            </span>
                          )}
                          <svg className="filter-caret-svg" viewBox="0 0 24 24" aria-hidden="true">
                            <polyline points="6 9 12 15 18 9" />
                          </svg>
                        </button>

                        <div
                          className={`admin-filter-popover${filterOpen ? " open" : ""}`}
                          id="admin-accounts-filter-popover"
                          role="dialog"
                          aria-label="Bộ lọc tài khoản người dùng"
                          onClick={(e) => e.stopPropagation()}
                        >
                          <div className="admin-filter-group">
                            <div className="admin-filter-group-title">Vai trò</div>
                            <div className="admin-filter-options" role="group" aria-label="Lọc theo vai trò">
                              {[
                                { id: "all", label: "Tất cả vai trò", count: totalUsersCount },
                                { id: "student", label: "Học sinh", count: studentCount },
                                { id: "teacher", label: "Giáo viên", count: teacherVerifiedCount },
                                { id: "admin", label: "Quản trị viên", count: adminCount },
                              ].map((opt) => (
                                <button
                                  key={opt.id}
                                  type="button"
                                  className={`admin-filter-opt-btn${roleFilter === opt.id ? " active is-selected" : ""}`}
                                  data-admin-role-filter={opt.id}
                                  aria-pressed={roleFilter === opt.id}
                                  onClick={() => {
                                    const nextVal =
                                      opt.id !== "all" && roleFilter === opt.id
                                        ? "all"
                                        : (opt.id as typeof roleFilter);
                                    setRoleFilter(nextVal);
                                    setCurrentPage(1);
                                  }}
                                >
                                  <span className="admin-filter-opt-left">
                                    <span className="admin-filter-check" aria-hidden="true">
                                      <IconCheck size={12} />
                                    </span>
                                    <span>{opt.label}</span>
                                  </span>
                                  <span className="admin-filter-count-pill">
                                    {dataUnavailable ? "—" : opt.count}
                                  </span>
                                </button>
                              ))}
                            </div>
                          </div>

                          <div className="admin-filter-group">
                            <div className="admin-filter-group-title">Trạng thái</div>
                            <div className="admin-filter-options" role="group" aria-label="Lọc theo trạng thái">
                              {[
                                { id: "all", label: "Tất cả trạng thái", count: totalUsersCount },
                                { id: "active", label: "Hoạt động", count: activeCount },
                                {
                                  id: "pending_teacher",
                                  label: "Chờ cấp quyền Giáo viên",
                                  count: pendingTeachers.length,
                                },
                                {
                                  id: "pending_activation",
                                  label: "Chờ kích hoạt",
                                  count: pendingActivationCount,
                                },
                                { id: "locked", label: "Đã khóa", count: lockedCount },
                              ].map((opt) => (
                                <button
                                  key={opt.id}
                                  type="button"
                                  className={`admin-filter-opt-btn${statusFilter === opt.id ? " active is-selected" : ""}`}
                                  data-admin-status-filter={opt.id}
                                  aria-pressed={statusFilter === opt.id}
                                  onClick={() => {
                                    const nextVal =
                                      opt.id !== "all" && statusFilter === opt.id
                                        ? "all"
                                        : (opt.id as typeof statusFilter);
                                    setStatusFilter(nextVal);
                                    setCurrentPage(1);
                                  }}
                                >
                                  <span className="admin-filter-opt-left">
                                    <span className="admin-filter-check" aria-hidden="true">
                                      <IconCheck size={12} />
                                    </span>
                                    <span>{opt.label}</span>
                                  </span>
                                  <span className="admin-filter-count-pill">
                                    {dataUnavailable ? "—" : opt.count}
                                  </span>
                                </button>
                              ))}
                            </div>
                          </div>

                          <div className="admin-filter-pop-foot">
                            <span className="admin-filter-match-txt">
                              {dataUnavailable ? (
                                loadMeta.unavailableShortLabel
                              ) : (
                                <>
                                  Khớp <strong>{totalFiltered}</strong> / {totalUsersCount} tài khoản
                                </>
                              )}
                            </span>
                            <button
                              type="button"
                              className="btn-admin-filter-reset"
                              id="btn-admin-filter-reset"
                              disabled={activeFilterCount === 0}
                              onClick={() => {
                                setRoleFilter("all");
                                setStatusFilter("all");
                                setCurrentPage(1);
                              }}
                            >
                              Đặt lại bộ lọc
                            </button>
                          </div>
                        </div>
                      </div>
                    </div>

                    <div className="admin-table-wrap" id="admin-accounts-table-wrap">
                      <table className="admin-table" id="admin-accounts-table">
                        <thead>
                          <tr>
                            <th className="admin-col-select">
                              <label
                                className="admin-chk-hit"
                                title="Chọn tất cả tài khoản hợp lệ trên trang hiện tại"
                                onClick={(e) => e.stopPropagation()}
                              >
                                <input
                                  ref={selectAllCheckboxRef}
                                  type="checkbox"
                                  id="chk-select-all-accounts"
                                  className="admin-square-checkbox"
                                  checked={allPageEligibleSelected}
                                  disabled={pageEligibleUsers.length === 0}
                                  aria-label="Chọn tất cả tài khoản hợp lệ trên trang hiện tại"
                                  onChange={toggleSelectAllPage}
                                />
                              </label>
                            </th>
                            {renderSortableTh("Người dùng", "name", "asc", sortState, toggleSort)}
                            <th className="admin-col-desktop-only is-sortable">
                              <button
                                type="button"
                                className={`th-sort-btn${sortState.field === "roleOrder" ? " is-sorted" : ""}`}
                                onClick={() => toggleSort("roleOrder", "asc")}
                              >
                                <span>Vai trò</span>
                                <span className="sort-arrow" aria-hidden="true">
                                  {sortState.field === "roleOrder"
                                    ? sortState.dir === "asc"
                                      ? "↑"
                                      : "↓"
                                    : "↕"}
                                </span>
                              </button>
                            </th>
                            <th className="admin-col-desktop-only is-sortable">
                              <button
                                type="button"
                                className={`th-sort-btn${sortState.field === "statusOrder" ? " is-sorted" : ""}`}
                                onClick={() => toggleSort("statusOrder", "asc")}
                              >
                                <span>Trạng thái</span>
                                <span className="sort-arrow" aria-hidden="true">
                                  {sortState.field === "statusOrder"
                                    ? sortState.dir === "asc"
                                      ? "↑"
                                      : "↓"
                                    : "↕"}
                                </span>
                              </button>
                            </th>
                            <th className="admin-col-desktop-only is-sortable">
                              <button
                                type="button"
                                className={`th-sort-btn${sortState.field === "joinedTs" ? " is-sorted" : ""}`}
                                onClick={() => toggleSort("joinedTs", "desc")}
                              >
                                <span>Ngày đăng ký</span>
                                <span className="sort-arrow" aria-hidden="true">
                                  {sortState.field === "joinedTs"
                                    ? sortState.dir === "asc"
                                      ? "↑"
                                      : "↓"
                                    : "↕"}
                                </span>
                              </button>
                            </th>
                            <th className="admin-col-desktop-only is-sortable">
                              <button
                                type="button"
                                className={`th-sort-btn${sortState.field === "usedToday" ? " is-sorted" : ""}`}
                                onClick={() => toggleSort("usedToday", "desc")}
                              >
                                <span>Sử dụng hôm nay</span>
                                <span className="sort-arrow" aria-hidden="true">
                                  {sortState.field === "usedToday"
                                    ? sortState.dir === "asc"
                                      ? "↑"
                                      : "↓"
                                    : "↕"}
                                </span>
                              </button>
                            </th>
                            <th>Thao tác</th>
                          </tr>
                        </thead>
                        <tbody>
                          {pageItems.length === 0 ? (
                            <tr>
                              <td colSpan={7} className="admin-table-empty">
                                <div className="admin-empty-reset-wrap">
                                  <span>
                                    {isInitialLoading
                                      ? "Đang tải danh sách tài khoản từ máy chủ..."
                                      : showLoadErrPlaceholder
                                        ? overviewFailureKind === "disconnected"
                                          ? "Mất kết nối tới máy chủ nên chưa tải được danh sách tài khoản."
                                          : overviewFailureKind === "service_unavailable"
                                            ? "Dịch vụ máy chủ tạm thời không khả dụng nên chưa tải được danh sách tài khoản."
                                            : "Không tải được danh sách tài khoản từ máy chủ."
                                        : users.length === 0 &&
                                            !searchQuery.trim() &&
                                            roleFilter === "all" &&
                                            statusFilter === "all"
                                          ? "Chưa có tài khoản nào trong hệ thống."
                                          : "Không tìm thấy tài khoản nào phù hợp với bộ lọc hiện tại."}
                                  </span>
                                  {!dataUnavailable && (searchQuery.trim() || roleFilter !== "all" || statusFilter !== "all") && (
                                    <button
                                      type="button"
                                      className="btn-admin-sm"
                                      id="btn-admin-empty-reset"
                                      onClick={() => {
                                        setSearchQuery("");
                                        setRoleFilter("all");
                                        setStatusFilter("all");
                                        setCurrentPage(1);
                                      }}
                                    >
                                      Đặt lại tìm kiếm &amp; bộ lọc
                                    </button>
                                  )}
                                </div>
                              </td>
                            </tr>
                          ) : (
                            pageItems.map((u) => {
                              const rLabel =
                                u.role === "admin"
                                  ? "Quản trị viên"
                                  : u.role === "teacher"
                                    ? "Giáo viên"
                                    : "Học sinh";
                              const statusChip =
                                u.status === "verified" ? (
                                  <span className="role-chip teacher">Đã xác minh</span>
                                ) : u.status === "pending_teacher" ? (
                                  <span className="role-chip pending">Chờ cấp quyền GV</span>
                                ) : u.status === "pending_activation" ? (
                                  <span className="role-chip pending-activation">Chờ kích hoạt</span>
                                ) : u.status === "locked" ? (
                                  <span className="role-chip locked">Đã khóa</span>
                                ) : (
                                  <span className="role-chip student">Hoạt động</span>
                                );
                              const isMenuOpen = dotsMenu?.userId === u.id;
                              const isProtectedAdmin = u.role === "admin";
                              const isRowSelected = !isProtectedAdmin && selectedIdSet.has(String(u.id));
                              return (
                                <tr
                                  key={u.id}
                                  data-account-row-id={u.id}
                                  className={isRowSelected ? "is-row-selected" : undefined}
                                >
                                  <td className="admin-col-select">
                                    <label
                                      className={`admin-chk-hit${isProtectedAdmin ? " is-disabled" : ""}`}
                                      title={
                                        isProtectedAdmin
                                          ? "Tài khoản Quản trị viên duy nhất được bảo vệ"
                                          : `Chọn tài khoản ${u.name}`
                                      }
                                      onClick={(e) => e.stopPropagation()}
                                    >
                                      <input
                                        type="checkbox"
                                        className="admin-square-checkbox"
                                        data-account-checkbox-id={u.id}
                                        checked={isRowSelected}
                                        disabled={isProtectedAdmin}
                                        aria-label={
                                          isProtectedAdmin
                                            ? `${u.name} (Quản trị viên được bảo vệ, không thể chọn hàng loạt)`
                                            : `Chọn tài khoản ${u.name}`
                                        }
                                        onChange={() => toggleSelectAccount(u.id)}
                                      />
                                    </label>
                                  </td>
                                  <td>
                                    <div className="admin-user-name-row">
                                      <strong>{u.name}</strong>
                                      {typeof u.emailVerified === "boolean" && (
                                        <span
                                          className={`admin-email-verify-tag${u.emailVerified ? " is-verified" : " is-unverified"}`}
                                        >
                                          {u.emailVerified ? "Đã xác minh email" : "Chưa xác minh email"}
                                        </span>
                                      )}
                                    </div>
                                    <div className="admin-cell-sub">
                                      {u.email} · {u.school}
                                    </div>
                                    <div className="admin-mobile-user-meta">
                                      <div className="admin-mobile-chips-row">
                                        <span className={`role-chip ${u.role}`}>{rLabel}</span>
                                        {statusChip}
                                      </div>
                                      <div className="admin-mobile-usage-row">
                                        <span className="admin-mobile-usage-pill">
                                          {u.usedToday}/{u.dailyLimit} lượt
                                        </span>
                                      </div>
                                    </div>
                                  </td>
                                  <td className="admin-col-desktop-only">
                                    <span className={`role-chip ${u.role}`}>{rLabel}</span>
                                  </td>
                                  <td className="admin-col-desktop-only">{statusChip}</td>
                                  <td className="admin-col-desktop-only admin-td-tabular">
                                    {u.joinedAt}
                                  </td>
                                  <td className="admin-col-desktop-only admin-td-tabular">
                                    <strong>
                                      {u.usedToday}/{u.dailyLimit} lượt
                                    </strong>
                                  </td>
                                  <td>
                                    <div className="admin-action-cell">
                                      <button
                                        type="button"
                                        className="btn-admin-sm"
                                        data-admin-detail-id={u.id}
                                        onClick={(e) => openDetailModal(u, e.currentTarget)}
                                      >
                                        Chi tiết
                                      </button>
                                      <button
                                        type="button"
                                        className={`btn-admin-dots${isMenuOpen ? " is-open" : ""}`}
                                        data-admin-menu-btn-id={u.id}
                                        aria-label={`Mở menu thao tác quản trị cho ${u.name}`}
                                        aria-haspopup="menu"
                                        aria-expanded={isMenuOpen}
                                        title="Thao tác quản trị (⋯)"
                                        onClick={(e) => handleOpenDotsMenu(u, e)}
                                      >
                                        ⋯
                                      </button>
                                    </div>
                                  </td>
                                </tr>
                              );
                            })
                          )}
                        </tbody>
                      </table>
                    </div>

                    <AdminAccountsPaginationBar
                      totalItems={totalFiltered}
                      pageSize={pageSize}
                      currentPage={safePage}
                      pageSizeOpen={pageSizeOpen}
                      selectedCount={selectedUsers.length}
                      unavailableLabel={dataUnavailable ? loadMeta.unavailableShortLabel : undefined}
                      onClearSelection={() => setSelectedAccountIds([])}
                      onTogglePageSize={(e) => {
                        e.stopPropagation();
                        closeAllPopovers("pageSize");
                        setPageSizeOpen((v) => !v);
                      }}
                      onSelectPageSize={(sz) => {
                        setPageSize(sz);
                        setCurrentPage(1);
                        setPageSizeOpen(false);
                      }}
                      onPageChange={setCurrentPage}
                    />
                  </div>
                </>
              ) : adminTab === "analytics" ? (
                <>
                  <div className="admin-page-head-group" id="admin-page-head-group">
                    <h1 className="admin-content-page-title" id="admin-page-title">
                      Thống kê
                    </h1>
                    <p className="admin-page-intro" id="admin-page-intro">
                      Theo dõi lưu lượng phân tích AI, tỷ lệ xử lý thành công và thời gian phản hồi trong 7 ngày qua.
                    </p>
                  </div>

                  <div className="admin-kpi-grid admin-analytics-kpi-grid" id="admin-analytics-kpi-grid">
                    <div className="admin-kpi-card">
                      <div className="admin-kpi-lbl">
                        <span>Tổng yêu cầu (7 ngày)</span>
                      </div>
                      <div className={`admin-kpi-val${dataUnavailable ? " is-empty-dash" : ""}`}>
                        {dataUnavailable ? "—" : overviewStats.analyses7d.toLocaleString("vi-VN")}
                      </div>
                      <div className="admin-kpi-sub">
                        {dataUnavailable
                          ? loadMeta.unavailableShortLabel
                          : overviewStats.analyses7d > 0
                            ? overviewStats.cached7d > 0
                              ? `${overviewStats.cached7d.toLocaleString("vi-VN")} lượt phục vụ từ bộ nhớ đệm`
                              : "Tổng yêu cầu phân tích trong 7 ngày qua"
                            : "Chưa phát sinh lượt phân tích trong 7 ngày qua"}
                      </div>
                    </div>

                    <div className="admin-kpi-card">
                      <div className="admin-kpi-lbl">
                        <span>Tỷ lệ xử lý thành công</span>
                      </div>
                      <div
                        className={`admin-kpi-val${!dataUnavailable && overviewStats.analyses7d > 0 ? "" : " is-empty-dash"}`}
                      >
                        {!dataUnavailable && overviewStats.analyses7d > 0
                          ? `${((overviewStats.succeeded7d / overviewStats.analyses7d) * 100).toLocaleString(
                              "vi-VN",
                              { maximumFractionDigits: 1 },
                            )}%`
                          : "—"}
                      </div>
                      <div className="admin-kpi-sub">
                        {dataUnavailable
                          ? loadMeta.unavailableShortLabel
                          : overviewStats.analyses7d > 0
                            ? `${overviewStats.succeeded7d.toLocaleString("vi-VN")} thành công · ${overviewStats.refused7d.toLocaleString("vi-VN")} từ chối an toàn${overviewStats.failed7d > 0 ? ` · ${overviewStats.failed7d.toLocaleString("vi-VN")} lỗi xử lý` : ""}`
                            : "Chưa có mẫu đánh giá trong 7 ngày qua"}
                      </div>
                    </div>

                    <div className="admin-kpi-card">
                      <div className="admin-kpi-lbl">
                        <span>Thời gian phản hồi TB</span>
                      </div>
                      <div
                        className={`admin-kpi-val${!dataUnavailable && overviewStats.avgLatency7dMs !== null ? "" : " is-empty-dash"}`}
                      >
                        {dataUnavailable ? "—" : (formatAdminLatency(overviewStats.avgLatency7dMs) ?? "—")}
                      </div>
                      <div className="admin-kpi-sub">
                        {dataUnavailable
                          ? loadMeta.unavailableShortLabel
                          : overviewStats.avgLatency7dMs !== null
                            ? "Trung bình mỗi yêu cầu trong 7 ngày qua"
                            : "Chưa có mẫu đo thời gian phản hồi"}
                      </div>
                    </div>

                    <div className="admin-kpi-card">
                      <div className="admin-kpi-lbl">
                        <span>Token tiêu thụ (7 ngày)</span>
                      </div>
                      <div
                        className={`admin-kpi-val${dataUnavailable ? " is-empty-dash" : overviewStats.tokensMeasured && overviewStats.totalTokens7d !== null ? "" : " is-empty-metric"}`}
                      >
                        {dataUnavailable
                          ? "—"
                          : overviewStats.tokensMeasured && overviewStats.totalTokens7d !== null
                            ? `${overviewStats.totalTokens7d.toLocaleString("vi-VN")} tokens`
                            : "Chưa có dữ liệu"}
                      </div>
                      <div className="admin-kpi-sub">
                        {dataUnavailable
                          ? loadMeta.unavailableShortLabel
                          : overviewStats.tokensMeasured
                            ? `Đầu vào: ${(overviewStats.inputTokens7d ?? 0).toLocaleString("vi-VN")} · Đầu ra: ${(overviewStats.outputTokens7d ?? 0).toLocaleString("vi-VN")}${overviewStats.thoughtsTokens7d ? ` · Suy luận: ${overviewStats.thoughtsTokens7d.toLocaleString("vi-VN")}` : ""}`
                            : "Ghi nhận tự động khi xử lý đề hình học trên máy chủ"}
                      </div>
                    </div>
                  </div>

                  <div className="admin-panel-card" id="admin-analytics-panel">
                    <div className="admin-analytics-chart-frame" id="admin-analytics-chart-frame">
                      <div className="admin-analytics-chart-head">
                        <h2 className="admin-analytics-chart-title">
                          Biểu đồ yêu cầu phân tích theo ngày (7 ngày qua)
                        </h2>
                        <div className="admin-analytics-legend" aria-label="Chú giải nhóm dữ liệu biểu đồ">
                          <span className="admin-chart-legend-item">
                            <span className="admin-chart-swatch is-succeeded" aria-hidden="true" />
                            <span>Xử lý thành công</span>
                          </span>
                          <span className="admin-chart-legend-item">
                            <span className="admin-chart-swatch is-refused" aria-hidden="true" />
                            <span>Từ chối an toàn</span>
                          </span>
                          <span className="admin-chart-legend-item">
                            <span className="admin-chart-swatch is-failed" aria-hidden="true" />
                            <span>Lỗi xử lý</span>
                          </span>
                        </div>
                      </div>

                      {!analyticsChartModel.hasActivity ? (
                        <div
                          className="admin-analytics-chart-empty"
                          id="admin-analytics-chart-empty"
                          role="status"
                        >
                          {isInitialLoading
                            ? "Đang tải dữ liệu thống kê từ máy chủ..."
                            : showLoadErrPlaceholder
                              ? "Không tải được dữ liệu thống kê từ máy chủ."
                              : "Chưa có hoạt động phân tích trong 7 ngày qua."}
                        </div>
                      ) : (
                        <>
                          <div
                            className="admin-analytics-plot-wrap"
                            id="admin-analytics-bar-chart"
                            role="region"
                            aria-label="Biểu đồ cột yêu cầu phân tích theo ngày trong 7 ngày qua"
                            onKeyDown={(e) => {
                              if (e.key === "Escape") {
                                setActiveChartDayIso(null);
                              }
                            }}
                          >
                            <div className="admin-analytics-plot-stage">
                              <div className="admin-chart-yaxis" aria-hidden="true">
                                <span className="admin-chart-yaxis-tick is-top">
                                  {analyticsChartModel.yTicks[0].toLocaleString("vi-VN")}
                                </span>
                                <span className="admin-chart-yaxis-tick is-mid">
                                  {analyticsChartModel.yTicks[1].toLocaleString("vi-VN")}
                                </span>
                                <span className="admin-chart-yaxis-tick is-zero">0</span>
                              </div>

                              <div className="admin-chart-stage">
                                <div className="admin-chart-canvas">
                                  <div className="admin-chart-gridline is-top" aria-hidden="true" />
                                  <div className="admin-chart-gridline is-mid" aria-hidden="true" />

                                  {(() => {
                                    const activeIndex = analyticsChartModel.days.findIndex(
                                      (d) => d.dateIso === activeChartDayIso,
                                    );
                                    if (activeIndex < 0) return null;
                                    const activeDay = analyticsChartModel.days[activeIndex];
                                    const totalCols = analyticsChartModel.days.length;
                                    const placeOnLeft = activeIndex >= Math.ceil(totalCols / 2);
                                    const posStyle = placeOnLeft
                                      ? {
                                          right: `calc(${((totalCols - activeIndex) / totalCols) * 100}% + 4px)`,
                                        }
                                      : {
                                          left: `calc(${((activeIndex + 1) / totalCols) * 100}% + 4px)`,
                                        };
                                    return (
                                      <div
                                        className="admin-chart-tooltip"
                                        id="admin-analytics-chart-tooltip"
                                        role="status"
                                        style={posStyle}
                                      >
                                        <div className="admin-chart-tooltip-date">
                                          {activeDay.weekdayShort
                                            ? `${activeDay.weekdayShort} · ${activeDay.dateLabel}`
                                            : activeDay.dateLabel}
                                        </div>
                                        <div className="admin-chart-tooltip-row">
                                          <span>Tổng yêu cầu</span>
                                          <strong>{activeDay.totalRequests.toLocaleString("vi-VN")}</strong>
                                        </div>
                                        <div className="admin-chart-tooltip-row">
                                          <span className="admin-chart-tooltip-lbl">
                                            <span className="admin-chart-swatch is-succeeded" aria-hidden="true" />
                                            <span>Xử lý thành công</span>
                                          </span>
                                          <strong>{activeDay.succeededRequests.toLocaleString("vi-VN")}</strong>
                                        </div>
                                        <div className="admin-chart-tooltip-row">
                                          <span className="admin-chart-tooltip-lbl">
                                            <span className="admin-chart-swatch is-refused" aria-hidden="true" />
                                            <span>Từ chối an toàn</span>
                                          </span>
                                          <strong>{activeDay.refusedRequests.toLocaleString("vi-VN")}</strong>
                                        </div>
                                        <div className="admin-chart-tooltip-row">
                                          <span className="admin-chart-tooltip-lbl">
                                            <span className="admin-chart-swatch is-failed" aria-hidden="true" />
                                            <span>Lỗi xử lý</span>
                                          </span>
                                          <strong>{activeDay.failedRequests.toLocaleString("vi-VN")}</strong>
                                        </div>
                                      </div>
                                    );
                                  })()}

                                  <div className="admin-chart-columns">
                                    {analyticsChartModel.days.map((day) => {
                                      const isActive = activeChartDayIso === day.dateIso;
                                      return (
                                        <button
                                          key={day.dateIso}
                                          type="button"
                                          className={`admin-chart-day-btn${isActive ? " is-active" : ""}`}
                                          data-chart-date={day.dateIso}
                                          data-succeeded={day.succeededRequests}
                                          data-refused={day.refusedRequests}
                                          data-failed={day.failedRequests}
                                          data-total={day.totalRequests}
                                          aria-label={day.ariaLabel}
                                          onMouseEnter={() => setActiveChartDayIso(day.dateIso)}
                                          onMouseLeave={() =>
                                            setActiveChartDayIso((prev) =>
                                              prev === day.dateIso ? null : prev,
                                            )
                                          }
                                          onFocus={() => setActiveChartDayIso(day.dateIso)}
                                          onBlur={() =>
                                            setActiveChartDayIso((prev) =>
                                              prev === day.dateIso ? null : prev,
                                            )
                                          }
                                        >
                                          <span className="admin-chart-bar-pair" aria-hidden="true">
                                            <span className="admin-chart-bar-col is-succeeded">
                                              {day.succeededRequests > 0 ? (
                                                <span
                                                  className="admin-chart-bar-val"
                                                  style={{
                                                    bottom: `calc(${day.succeededHeightPct}% + 4px)`,
                                                  }}
                                                >
                                                  {day.succeededRequests.toLocaleString("vi-VN")}
                                                </span>
                                              ) : null}
                                              <span
                                                className="admin-chart-bar is-succeeded"
                                                style={{
                                                  height:
                                                    day.succeededRequests > 0
                                                      ? `max(3px, ${day.succeededHeightPct}%)`
                                                      : "0px",
                                                }}
                                              />
                                            </span>
                                            <span className="admin-chart-bar-col is-refused">
                                              <span
                                                className="admin-chart-bar is-refused"
                                                style={{
                                                  height:
                                                    day.refusedRequests > 0
                                                      ? `max(3px, ${day.refusedHeightPct}%)`
                                                      : "0px",
                                                }}
                                              />
                                            </span>
                                            <span className="admin-chart-bar-col is-failed">
                                              <span
                                                className="admin-chart-bar is-failed"
                                                style={{
                                                  height:
                                                    day.failedRequests > 0
                                                      ? `max(3px, ${day.failedHeightPct}%)`
                                                      : "0px",
                                                }}
                                              />
                                            </span>
                                          </span>
                                        </button>
                                      );
                                    })}
                                  </div>
                                </div>

                                <div className="admin-chart-xaxis" aria-hidden="true">
                                  {analyticsChartModel.days.map((day) => (
                                    <div key={day.dateIso} className="admin-chart-xlabel">
                                      <span className="admin-chart-x-full">{day.xAxisLabel}</span>
                                      <span className="admin-chart-x-short">{day.shortDate}</span>
                                    </div>
                                  ))}
                                </div>
                              </div>
                            </div>
                          </div>

                          <div className="composer-sr-only">
                            <table aria-label="Bảng dữ liệu yêu cầu phân tích theo ngày trong 7 ngày qua">
                              <thead>
                                <tr>
                                  <th scope="col">Ngày</th>
                                  <th scope="col">Tổng yêu cầu</th>
                                  <th scope="col">Xử lý thành công</th>
                                  <th scope="col">Từ chối an toàn</th>
                                  <th scope="col">Lỗi xử lý</th>
                                </tr>
                              </thead>
                              <tbody>
                                {analyticsChartModel.days.map((day) => (
                                  <tr key={day.dateIso}>
                                    <td>{day.dateLabel}</td>
                                    <td>{day.totalRequests}</td>
                                    <td>{day.succeededRequests}</td>
                                    <td>{day.refusedRequests}</td>
                                    <td>{day.failedRequests}</td>
                                  </tr>
                                ))}
                              </tbody>
                            </table>
                          </div>
                        </>
                      )}
                    </div>

                    {analyticsChartModel.hasActivity ? (
                      <div className="admin-table-wrap">
                        <table className="admin-table" id="admin-analytics-table">
                          <thead>
                            <tr>
                              {renderSortableTh(
                                "Thời gian",
                                "dateIso",
                                "desc",
                                analyticsSort,
                                toggleAnalyticsSort,
                              )}
                              {renderSortableTh(
                                "Số lượt sử dụng",
                                "totalRequests",
                                "desc",
                                analyticsSort,
                                toggleAnalyticsSort,
                              )}
                              {renderSortableTh(
                                "Token tiêu thụ",
                                "totalTokens",
                                "desc",
                                analyticsSort,
                                toggleAnalyticsSort,
                              )}
                              {renderSortableTh(
                                "Thời gian phản hồi TB",
                                "avgLatencyMs",
                                "desc",
                                analyticsSort,
                                toggleAnalyticsSort,
                              )}
                            </tr>
                          </thead>
                          <tbody>
                            {sortedAnalyticsDays.map((day) => (
                              <tr key={day.dateIso}>
                                <td className="admin-td-tabular">
                                  <strong>
                                    {day.weekdayShort
                                      ? `${day.weekdayShort} · ${day.dateLabel}`
                                      : day.dateLabel}
                                  </strong>
                                </td>
                                <td>
                                  <strong>{day.totalRequests.toLocaleString("vi-VN")} lượt</strong>
                                  {day.totalRequests > 0 ? (
                                    <>
                                      {" "}
                                      <span className="admin-cell-sub-inline">
                                        {`(${day.succeededRequests.toLocaleString("vi-VN")} thành công · ${day.refusedRequests.toLocaleString("vi-VN")} từ chối${day.failedRequests > 0 ? ` · ${day.failedRequests.toLocaleString("vi-VN")} lỗi xử lý` : ""})`}
                                      </span>
                                    </>
                                  ) : null}
                                </td>
                                <td className="admin-td-tabular">
                                  {day.tokensMeasured && day.totalTokens !== null ? (
                                    `${day.totalTokens.toLocaleString("vi-VN")} tokens`
                                  ) : day.totalRequests === 0 ? (
                                    <span className="admin-cell-sub-inline">—</span>
                                  ) : (
                                    <span className="admin-cell-sub-inline">Chưa đo</span>
                                  )}
                                </td>
                                <td className="admin-td-tabular">
                                  {day.avgLatencyMs !== null ? (
                                    formatAdminLatency(day.avgLatencyMs)
                                  ) : (
                                    <span className="admin-cell-sub-inline">—</span>
                                  )}
                                </td>
                              </tr>
                            ))}
                          </tbody>
                        </table>
                      </div>
                    ) : null}
                  </div>
                </>
              ) : (
                <>
                  <div className="admin-page-head-row" id="admin-audit-head-row">
                    <div className="admin-page-head-group" id="admin-page-head-group">
                      <h1 className="admin-content-page-title" id="admin-page-title">
                        Nhật ký quản trị
                      </h1>
                      <p className="admin-page-intro" id="admin-page-intro">
                        Tra cứu lịch sử các thay đổi về phân quyền, trạng thái tài khoản và thiết lập hệ thống.
                      </p>
                    </div>
                    <div className="admin-head-actions">
                      <button
                        type="button"
                        className="btn-admin-export"
                        id="btn-admin-export-audit"
                        onClick={() =>
                          void handleExportCsv(
                            "/api/admin/export/audit-logs",
                            brandExportFilename("nhat-ky-quan-tri.csv"),
                          )
                        }
                      >
                        Xuất nhật ký CSV
                      </button>
                    </div>
                  </div>

                  <div className="admin-panel-card">
                    <div className="admin-audit-toolbar" id="audit-filter-bar">
                      <div className="admin-audit-search-wrap">
                        <input
                          type="search"
                          id="audit-filter-search"
                          className="auth-input admin-audit-search-input"
                          placeholder="Tìm theo quản trị viên, thao tác, đối tượng hoặc chi tiết..."
                          value={auditSearch}
                          onChange={(e) => {
                            setAuditSearch(e.target.value);
                            setAuditPage(1);
                          }}
                          aria-label="Tìm kiếm trong nhật ký quản trị"
                        />
                      </div>
                      <div className="admin-audit-severity-wrap">
                        <label className="composer-sr-only" htmlFor="audit-filter-severity">
                          Lọc mức độ nhật ký
                        </label>
                        <select
                          id="audit-filter-severity"
                          className="admin-audit-severity-select"
                          value={auditSeverityFilter}
                          onChange={(e) => {
                            setAuditSeverityFilter(e.target.value as typeof auditSeverityFilter);
                            setAuditPage(1);
                          }}
                        >
                          <option value="all">Tất cả mức độ</option>
                          <option value="info">Thông tin</option>
                          <option value="warning">Cảnh báo</option>
                          <option value="danger">Nghiêm trọng</option>
                        </select>
                      </div>
                    </div>
                    <div className="admin-audit-meta-row" id="admin-audit-meta-row">
                      <span>
                        {dataUnavailable ? (
                          loadMeta.unavailableShortLabel
                        ) : (
                          <>
                            Hiển thị <strong>{sortedAuditLogs.length}</strong> /{" "}
                            <strong>{auditLogs.length}</strong> bản ghi · Mặc định{" "}
                            <strong>hoạt động mới nhất trước</strong>
                          </>
                        )}
                      </span>
                      <span>Nhấn vào tiêu đề cột để đổi chiều sắp xếp</span>
                    </div>
                    <div className="admin-table-wrap">
                      <table className="admin-table" id="admin-audit-table">
                        <thead>
                          <tr>
                            {renderSortableTh("Thời gian", "timeTs", "desc", auditSort, toggleAuditSort)}
                            {renderSortableTh("Quản trị viên", "actor", "asc", auditSort, toggleAuditSort)}
                            {renderSortableTh("Thao tác", "action", "asc", auditSort, toggleAuditSort)}
                            {renderSortableTh("Tài khoản / Đối tượng", "target", "asc", auditSort, toggleAuditSort)}
                            <th>Chi tiết thay đổi</th>
                          </tr>
                        </thead>
                        <tbody>
                          {pagedAuditLogs.length === 0 ? (
                            <tr>
                              <td colSpan={5} className="admin-table-empty">
                                {isInitialLoading
                                  ? "Đang tải nhật ký quản trị từ máy chủ..."
                                  : showLoadErrPlaceholder
                                    ? "Không tải được nhật ký quản trị từ máy chủ."
                                    : auditLogs.length > 0
                                      ? "Không có bản ghi nào khớp với bộ lọc hiện tại."
                                      : "Chưa ghi nhận thao tác quản trị nào."}
                              </td>
                            </tr>
                          ) : (
                            pagedAuditLogs.map((log) => {
                              const sev = log.severity || "info";
                              const sevChipCls =
                                sev === "danger" ? "locked" : sev === "warning" ? "pending" : "neutral";
                              const sevLbl =
                                sev === "danger" ? "Nghiêm trọng" : sev === "warning" ? "Cảnh báo" : "Thông tin";
                              return (
                                <tr key={log.id}>
                                  <td>{log.time || log.timestamp || "—"}</td>
                                  <td>
                                    <code>{log.actor}</code>
                                  </td>
                                  <td>
                                    <strong>{log.action}</strong>{" "}
                                    <span className={`role-chip ${sevChipCls}`}>{sevLbl}</span>
                                  </td>
                                  <td>{log.target}</td>
                                  <td>{log.detail}</td>
                                </tr>
                              );
                            })
                          )}
                        </tbody>
                      </table>
                    </div>
                    {auditTotalPages > 1 && (
                      <div className="admin-audit-pagination" id="admin-audit-pagination">
                        <button
                          type="button"
                          className="btn-admin-sm"
                          id="btn-audit-prev"
                          disabled={safeAuditPage <= 1}
                          onClick={() => setAuditPage((p) => Math.max(1, p - 1))}
                        >
                          ← Trang trước
                        </button>
                        <span className="admin-audit-page-info">
                          Trang {safeAuditPage} / {auditTotalPages}
                        </span>
                        <button
                          type="button"
                          className="btn-admin-sm"
                          id="btn-audit-next"
                          disabled={safeAuditPage >= auditTotalPages}
                          onClick={() => setAuditPage((p) => Math.min(auditTotalPages, p + 1))}
                        >
                          Trang sau →
                        </button>
                      </div>
                    )}
                  </div>
                </>
              )}
            </div>
          </div>
        </div>
      </section>

      {/* P2: Floating Three-Dots Context Menu (Portaled, Live-Anchored, Single & Bulk Target Resolution) */}
      {dotsTargetUser &&
        (() => {
          const scope = resolveAdminDotsActionScope(dotsTargetUser, selectedUsers);
          const menuNode = (
            <div
              ref={dotsMenuRef}
              className={`admin-floating-dots-menu open${dotsMenuPos?.flippedUp ? " flipped-up" : ""}`}
              id="admin-floating-dots-menu"
              role="menu"
              aria-label="Thao tác quản trị tài khoản"
              onClick={(e) => e.stopPropagation()}
              onKeyDown={(e) => {
                const keys = ["ArrowDown", "ArrowUp", "Home", "End"];
                if (!keys.includes(e.key)) return;
                const items = Array.from(
                  e.currentTarget.querySelectorAll<HTMLButtonElement>(
                    '[role="menuitem"]:not([disabled]):not([aria-disabled="true"])',
                  ),
                );
                if (items.length === 0) return;
                e.preventDefault();
                const idx = items.indexOf(document.activeElement as HTMLButtonElement);
                if (e.key === "Home") {
                  items[0].focus();
                } else if (e.key === "End") {
                  items[items.length - 1].focus();
                } else if (e.key === "ArrowDown") {
                  items[(idx + 1) % items.length].focus();
                } else if (e.key === "ArrowUp") {
                  items[(idx - 1 + items.length) % items.length].focus();
                }
              }}
              style={
                dotsMenuPos
                  ? {
                      left: `${dotsMenuPos.left}px`,
                      top: `${dotsMenuPos.top}px`,
                      maxHeight: `${dotsMenuPos.maxHeight}px`,
                    }
                  : { left: "0px", top: "0px", visibility: "hidden" }
              }
            >
              {scope.isBulkContext ? (
                (() => {
                  const totalSel = scope.bulkTargets.length;
                  const lockCount = scope.eligibleLock.length;
                  const unlockCount = scope.eligibleUnlock.length;
                  const deleteCount = scope.eligibleDelete.length;
                  const quotaCount = scope.eligibleQuota.length;
                  const activationCount = scope.eligibleActivation.length;
                  const lockSkipped = totalSel - lockCount;
                  const unlockSkipped = totalSel - unlockCount;
                  const activationSkipped = totalSel - activationCount;
                  return (
                    <>
                      <div className="admin-dots-menu-head is-bulk-head" id="admin-dots-bulk-head">
                        <div className="admin-dots-menu-name">
                          Đã chọn {totalSel} tài khoản
                        </div>
                        <div className="admin-dots-menu-email">
                          Mở từ: {dotsTargetUser.name}
                        </div>
                      </div>
                      <button
                        type="button"
                        className="admin-dots-menu-item"
                        role="menuitem"
                        data-dots-act="view_detail_single"
                        onClick={() => {
                          const target = dotsTargetUser;
                          const triggerEl = dotsMenu?.triggerEl ?? null;
                          closeDotsMenu();
                          openDetailModal(target, triggerEl);
                        }}
                      >
                        <span className="menu-item-ico" aria-hidden="true">
                          <svg viewBox="0 0 24 24" aria-hidden="true">
                            <path d="M20 21v-2a4 4 0 0 0-4-4H8a4 4 0 0 0-4 4v2" />
                            <circle cx="12" cy="7" r="4" />
                          </svg>
                        </span>
                        <span>Xem chi tiết {dotsTargetUser.name}</span>
                      </button>
                      <div className="admin-dots-menu-sep" role="separator" />
                      <button
                        type="button"
                        className="admin-dots-menu-item"
                        role="menuitem"
                        data-dots-act="bulk_adjust_quota"
                        disabled={quotaCount === 0}
                        onClick={() => {
                          const frozenTargets = [...scope.eligibleQuota];
                          closeDotsMenu();
                          openQuotaModal(frozenTargets);
                        }}
                      >
                        <span className="menu-item-ico" aria-hidden="true">
                          <svg viewBox="0 0 24 24" aria-hidden="true">
                            <line x1="4" y1="21" x2="4" y2="14" />
                            <line x1="4" y1="10" x2="4" y2="3" />
                            <line x1="12" y1="21" x2="12" y2="12" />
                            <line x1="12" y1="8" x2="12" y2="3" />
                            <line x1="20" y1="21" x2="20" y2="16" />
                            <line x1="20" y1="12" x2="20" y2="3" />
                            <line x1="1" y1="14" x2="7" y2="14" />
                            <line x1="9" y1="8" x2="15" y2="8" />
                            <line x1="17" y1="16" x2="23" y2="16" />
                          </svg>
                        </span>
                        <span>Điều chỉnh hạn mức {quotaCount} tài khoản</span>
                      </button>
                      <button
                        type="button"
                        className="admin-dots-menu-item"
                        role="menuitem"
                        data-dots-act="bulk_export_csv"
                        onClick={() => {
                          const idsParam = scope.bulkTargets.map((u) => Number(u.id)).join(",");
                          closeDotsMenu();
                          void handleExportCsv(
                            `/api/admin/export/users?ids=${encodeURIComponent(idsParam)}`,
                            brandExportFilename("tai-khoan-da-chon.csv"),
                          );
                        }}
                      >
                        <span className="menu-item-ico" aria-hidden="true">
                          <svg viewBox="0 0 24 24" aria-hidden="true">
                            <path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4" />
                            <polyline points="7 10 12 15 17 10" />
                            <line x1="12" y1="15" x2="12" y2="3" />
                          </svg>
                        </span>
                        <span>Xuất CSV {totalSel} tài khoản</span>
                      </button>
                      {activationCount > 0 && (
                        <button
                          type="button"
                          className="admin-dots-menu-item"
                          role="menuitem"
                          data-dots-act="bulk_send_activation"
                          onClick={() => {
                            const frozenTargets = [...scope.eligibleActivation];
                            const triggerEl = dotsMenu?.triggerEl ?? null;
                            closeDotsMenu();
                            openConfirmModal(
                              {
                                mode: "bulk",
                                type: "send_activation",
                                targets: frozenTargets,
                                skippedCount: activationSkipped,
                              },
                              triggerEl,
                            );
                          }}
                        >
                          <span className="menu-item-ico" aria-hidden="true">
                            <svg viewBox="0 0 24 24" aria-hidden="true">
                              <rect x="3" y="5" width="18" height="14" rx="2" />
                              <polyline points="3 7 12 13 21 7" />
                            </svg>
                          </span>
                          <span>Gửi lời mời kích hoạt ({activationCount} tài khoản)</span>
                        </button>
                      )}
                      <div className="admin-dots-menu-sep" role="separator" />
                      <button
                        type="button"
                        className="admin-dots-menu-item warn-item"
                        role="menuitem"
                        data-dots-act="bulk_lock"
                        disabled={lockCount === 0}
                        aria-disabled={lockCount === 0}
                        onClick={() => {
                          const frozenTargets = [...scope.eligibleLock];
                          const triggerEl = dotsMenu?.triggerEl ?? null;
                          closeDotsMenu();
                          openConfirmModal(
                            {
                              mode: "bulk",
                              type: "lock",
                              targets: frozenTargets,
                              skippedCount: lockSkipped,
                            },
                            triggerEl,
                          );
                        }}
                      >
                        <span className="menu-item-ico" aria-hidden="true">
                          <svg viewBox="0 0 24 24" aria-hidden="true">
                            <rect x="3" y="11" width="18" height="11" rx="2" ry="2" />
                            <path d="M7 11V7a5 5 0 0 1 10 0v4" />
                          </svg>
                        </span>
                        <span>
                          {lockCount > 0 ? `Khóa ${lockCount} tài khoản` : "Khóa tài khoản (đã khóa hết)"}
                        </span>
                      </button>
                      <button
                        type="button"
                        className="admin-dots-menu-item approve-item"
                        role="menuitem"
                        data-dots-act="bulk_unlock"
                        disabled={unlockCount === 0}
                        aria-disabled={unlockCount === 0}
                        onClick={() => {
                          const frozenTargets = [...scope.eligibleUnlock];
                          const triggerEl = dotsMenu?.triggerEl ?? null;
                          closeDotsMenu();
                          openConfirmModal(
                            {
                              mode: "bulk",
                              type: "unlock",
                              targets: frozenTargets,
                              skippedCount: unlockSkipped,
                            },
                            triggerEl,
                          );
                        }}
                      >
                        <span className="menu-item-ico" aria-hidden="true">
                          <svg viewBox="0 0 24 24" aria-hidden="true">
                            <rect x="3" y="11" width="18" height="11" rx="2" ry="2" />
                            <path d="M7 11V7a5 5 0 0 1 9.9-1" />
                          </svg>
                        </span>
                        <span>
                          {unlockCount > 0
                            ? `Mở khóa ${unlockCount} tài khoản`
                            : "Mở khóa tài khoản (không có mục bị khóa)"}
                        </span>
                      </button>
                      <button
                        type="button"
                        className="admin-dots-menu-item danger-item"
                        role="menuitem"
                        data-dots-act="bulk_delete"
                        disabled={deleteCount === 0}
                        onClick={() => {
                          const frozenTargets = [...scope.eligibleDelete];
                          const triggerEl = dotsMenu?.triggerEl ?? null;
                          closeDotsMenu();
                          openConfirmModal(
                            {
                              mode: "bulk",
                              type: "delete_account",
                              targets: frozenTargets,
                              skippedCount: 0,
                            },
                            triggerEl,
                          );
                        }}
                      >
                        <span className="menu-item-ico" aria-hidden="true">
                          <svg viewBox="0 0 24 24" aria-hidden="true">
                            <polyline points="3 6 5 6 21 6" />
                            <path d="M19 6v14a2 2 0 0 1-2 2H7a2 2 0 0 1-2-2V6m3 0V4a2 2 0 0 1 2-2h4a2 2 0 0 1 2 2v2" />
                            <line x1="10" y1="11" x2="10" y2="17" />
                            <line x1="14" y1="11" x2="14" y2="17" />
                          </svg>
                        </span>
                        <span>Xóa {deleteCount} tài khoản</span>
                      </button>
                    </>
                  );
                })()
              ) : (
                <>
                  <div className="admin-dots-menu-head">
                    <div className="admin-dots-menu-name">{dotsTargetUser.name}</div>
                    <div className="admin-dots-menu-email">{dotsTargetUser.email}</div>
                  </div>
                  {dotsTargetUser.role === "student" && (
                    <button
                      type="button"
                      className="admin-dots-menu-item approve-item"
                      role="menuitem"
                      data-dots-act="grant_teacher"
                      onClick={() => {
                        const target = dotsTargetUser;
                        closeDotsMenu();
                        setConfirmAction({
                          mode: "single",
                          type: "grant_teacher",
                          user: target,
                        });
                      }}
                    >
                      <span className="menu-item-ico" aria-hidden="true">
                        <svg viewBox="0 0 24 24" aria-hidden="true">
                          <path d="M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10z" />
                          <polyline points="9 12 11 14 15 10" />
                        </svg>
                      </span>
                      <span>Cấp quyền Giáo viên ({quotaConfig.teacherDailyRequests} lượt/ngày)</span>
                    </button>
                  )}
                  {dotsTargetUser.role === "teacher" && (
                    <button
                      type="button"
                      className="admin-dots-menu-item"
                      role="menuitem"
                      data-dots-act="revert_student"
                      onClick={() => {
                        const target = dotsTargetUser;
                        closeDotsMenu();
                        setConfirmAction({
                          mode: "single",
                          type: "revert_student",
                          user: target,
                        });
                      }}
                    >
                      <span className="menu-item-ico" aria-hidden="true">
                        <svg viewBox="0 0 24 24" aria-hidden="true">
                          <polyline points="1 4 1 10 7 10" />
                          <path d="M3.51 15a9 9 0 1 0 2.13-9.36L1 10" />
                        </svg>
                      </span>
                      <span>Chuyển về Học sinh ({quotaConfig.studentDailyRequests} lượt/ngày)</span>
                    </button>
                  )}
                  <button
                    type="button"
                    className="admin-dots-menu-item"
                    role="menuitem"
                    data-dots-act="adjust_quota"
                    onClick={() => {
                      const target = dotsTargetUser;
                      closeDotsMenu();
                      openQuotaModal([target]);
                    }}
                  >
                    <span className="menu-item-ico" aria-hidden="true">
                      <svg viewBox="0 0 24 24" aria-hidden="true">
                        <line x1="4" y1="21" x2="4" y2="14" />
                        <line x1="4" y1="10" x2="4" y2="3" />
                        <line x1="12" y1="21" x2="12" y2="12" />
                        <line x1="12" y1="8" x2="12" y2="3" />
                        <line x1="20" y1="21" x2="20" y2="16" />
                        <line x1="20" y1="12" x2="20" y2="3" />
                        <line x1="1" y1="14" x2="7" y2="14" />
                        <line x1="9" y1="8" x2="15" y2="8" />
                        <line x1="17" y1="16" x2="23" y2="16" />
                      </svg>
                    </span>
                    <span>Điều chỉnh hạn mức</span>
                  </button>
                  {dotsTargetUser.status === "pending_activation" && dotsTargetUser.role !== "admin" && (
                    <button
                      type="button"
                      className="admin-dots-menu-item"
                      role="menuitem"
                      data-dots-act="send_activation"
                      onClick={() => {
                        const target = dotsTargetUser;
                        const triggerEl = dotsMenu?.triggerEl ?? null;
                        closeDotsMenu();
                        openConfirmModal(
                          {
                            mode: "single",
                            type: "send_activation",
                            user: target,
                          },
                          triggerEl,
                        );
                      }}
                    >
                      <span className="menu-item-ico" aria-hidden="true">
                        <svg viewBox="0 0 24 24" aria-hidden="true">
                          <rect x="3" y="5" width="18" height="14" rx="2" />
                          <polyline points="3 7 12 13 21 7" />
                        </svg>
                      </span>
                      <span>
                        {dotsTargetUser.activationInviteStatus === "accepted" ||
                        dotsTargetUser.activationInviteStatus === "failed"
                          ? "Gửi lại lời mời kích hoạt"
                          : "Gửi lời mời kích hoạt"}
                      </span>
                    </button>
                  )}
                  {dotsTargetUser.role !== "admin" && (
                    <button
                      type="button"
                      className="admin-dots-menu-item"
                      role="menuitem"
                      data-dots-act="reset_password"
                      onClick={() => {
                        const target = dotsTargetUser;
                        closeDotsMenu();
                        openConfirmModal({
                          mode: "single",
                          type: "reset_password",
                          user: target,
                        });
                      }}
                    >
                      <span className="menu-item-ico" aria-hidden="true">
                        <svg viewBox="0 0 24 24" aria-hidden="true">
                          <rect x="3" y="5" width="18" height="14" rx="2" />
                          <polyline points="3 7 12 13 21 7" />
                        </svg>
                      </span>
                      <span>Yêu cầu đặt lại mật khẩu</span>
                    </button>
                  )}
                  <div className="admin-dots-menu-sep" role="separator" />
                  {dotsTargetUser.role !== "admin" ? (
                    <>
                      <button
                        type="button"
                        className={`admin-dots-menu-item ${dotsTargetUser.status === "locked" ? "approve-item" : "warn-item"}`}
                        role="menuitem"
                        data-dots-act={dotsTargetUser.status === "locked" ? "unlock" : "lock"}
                        onClick={() => {
                          const target = dotsTargetUser;
                          closeDotsMenu();
                          setConfirmAction({
                            mode: "single",
                            type: target.status === "locked" ? "unlock" : "lock",
                            user: target,
                          });
                        }}
                      >
                        <span className="menu-item-ico" aria-hidden="true">
                          {dotsTargetUser.status === "locked" ? (
                            <svg viewBox="0 0 24 24" aria-hidden="true">
                              <rect x="3" y="11" width="18" height="11" rx="2" ry="2" />
                              <path d="M7 11V7a5 5 0 0 1 9.9-1" />
                            </svg>
                          ) : (
                            <svg viewBox="0 0 24 24" aria-hidden="true">
                              <rect x="3" y="11" width="18" height="11" rx="2" ry="2" />
                              <path d="M7 11V7a5 5 0 0 1 10 0v4" />
                            </svg>
                          )}
                        </span>
                        <span>
                          {dotsTargetUser.status === "locked"
                            ? "Mở khóa tài khoản"
                            : "Khóa tài khoản"}
                        </span>
                      </button>
                      <button
                        type="button"
                        className="admin-dots-menu-item danger-item"
                        role="menuitem"
                        data-dots-act="delete_account"
                        onClick={() => {
                          const target = dotsTargetUser;
                          closeDotsMenu();
                          setConfirmAction({
                            mode: "single",
                            type: "delete_account",
                            user: target,
                          });
                        }}
                      >
                        <span className="menu-item-ico" aria-hidden="true">
                          <svg viewBox="0 0 24 24" aria-hidden="true">
                            <polyline points="3 6 5 6 21 6" />
                            <path d="M19 6v14a2 2 0 0 1-2 2H7a2 2 0 0 1-2-2V6m3 0V4a2 2 0 0 1 2-2h4a2 2 0 0 1 2 2v2" />
                            <line x1="10" y1="11" x2="10" y2="17" />
                            <line x1="14" y1="11" x2="14" y2="17" />
                          </svg>
                        </span>
                        <span>Xóa tài khoản</span>
                      </button>
                    </>
                  ) : (
                    <button
                      type="button"
                      className="admin-dots-menu-item"
                      role="menuitem"
                      disabled
                      aria-disabled="true"
                    >
                      <span className="menu-item-ico" aria-hidden="true">
                        <svg viewBox="0 0 24 24" aria-hidden="true">
                          <path d="M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10z" />
                        </svg>
                      </span>
                      <span>Admin đang đăng nhập (Được bảo vệ)</span>
                    </button>
                  )}
                </>
              )}
            </div>
          );
          return typeof document !== "undefined" ? createPortal(menuNode, document.body) : menuNode;
        })()}

      {/* Modal: Chi tiết tài khoản (#admin-user-modal — Shared Horizontal Layout) */}
      <div
        ref={detailModalRef}
        className={`axo-modal-backdrop${detailUser ? " open" : ""}`}
        id="admin-user-modal"
        role="dialog"
        aria-modal="true"
        aria-hidden={!detailUser}
        aria-labelledby="admin-user-modal-title"
        onClick={(e) => {
          if (e.target === e.currentTarget) {
            closeDetailModal();
          } else if (detailMobileMenuOpen) {
            setDetailMobileMenuOpen(false);
          }
        }}
      >
        <div className="axo-modal-dialog user-detail-dialog">
          <div className="axo-modal-head user-detail-modal-head">
            <span className="axo-modal-title" id="admin-user-modal-title">
              Chi tiết tài khoản
            </span>
            <button
              type="button"
              className="context-close-icon-btn"
              id="btn-close-admin-user-modal"
              aria-label="Đóng chi tiết tài khoản"
              title="Đóng (Esc)"
              onClick={closeDetailModal}
            >
              <svg viewBox="0 0 24 24" aria-hidden="true">
                <line x1="18" y1="6" x2="6" y2="18" />
                <line x1="6" y1="6" x2="18" y2="18" />
              </svg>
            </button>
          </div>
          {detailUser && (() => {
            const roleName =
              detailUser.role === "admin"
                ? "Quản trị viên"
                : detailUser.role === "teacher"
                  ? "Giáo viên"
                  : "Học sinh";
            const defaultRoleLimit =
              detailUser.role === "admin"
                ? 500
                : detailUser.role === "teacher"
                  ? quotaConfig.teacherDailyRequests
                  : quotaConfig.studentDailyRequests;
            const hasCustomLimit =
              typeof detailUser.customDailyLimit === "number" &&
              detailUser.customDailyLimit > 0;
            const safeUsed = Number.isFinite(detailUser.usedToday) ? Math.max(0, detailUser.usedToday) : 0;
            const safeLimit = Number.isFinite(detailUser.dailyLimit) ? detailUser.dailyLimit : 0;
            const hasPositiveLimit = safeLimit > 0;
            const remaining = hasPositiveLimit ? Math.max(0, safeLimit - safeUsed) : 0;
            const isOverQuota = hasPositiveLimit && safeUsed > safeLimit;
            const isExhausted = hasPositiveLimit && safeUsed >= safeLimit;
            const usagePercent = hasPositiveLimit
              ? Math.min(100, Math.round((safeUsed / safeLimit) * 100))
              : safeUsed > 0
                ? 100
                : 0;
            const barTone =
              detailUser.status === "locked" || !hasPositiveLimit
                ? "is-muted"
                : isOverQuota || isExhausted
                  ? "is-warn"
                  : "is-normal";
            const primaryStatusLabel =
              detailUser.status === "verified"
                ? { cls: "teacher", text: "Đã xác minh" }
                : detailUser.status === "pending_teacher"
                  ? { cls: "pending", text: "Chờ cấp quyền GV" }
                  : detailUser.status === "pending_activation"
                    ? { cls: "pending-activation", text: "Chờ kích hoạt" }
                    : detailUser.status === "locked"
                      ? { cls: "locked", text: "Đã khóa" }
                      : { cls: "student", text: "Hoạt động" };
            const initials = (detailUser.name?.trim().charAt(0) || "U").toUpperCase();
            return (
              <>
                <div className="axo-modal-body user-detail-modal-body" id="admin-user-modal-body">
                  {/* Identity Header Strip */}
                  <div className="user-detail-identity" id="user-detail-identity">
                    <div className="user-detail-identity-left">
                      <span
                        className={`user-detail-avatar is-${detailUser.role}`}
                        aria-hidden="true"
                      >
                        {initials}
                      </span>
                      <div className="user-detail-identity-meta">
                        <div className="user-detail-identity-name" id="detail-user-name">
                          {detailUser.name}
                        </div>
                        <div className="user-detail-identity-email" id="detail-user-email">
                          {detailUser.email}
                        </div>
                      </div>
                    </div>
                    <div className="user-detail-identity-status" id="detail-user-status">
                      <span className={`role-chip ${primaryStatusLabel.cls}`}>
                        {primaryStatusLabel.text}
                      </span>
                    </div>
                  </div>

                  {/* Two-Column Main Detail Area */}
                  <div className="user-detail-columns">
                    <section
                      className="user-detail-col-block"
                      id="user-detail-sec-info"
                      aria-label="Thông tin tài khoản"
                    >
                      <div className="user-detail-heading-row">
                        <h3 className="user-detail-group-heading">Thông tin tài khoản</h3>
                        {detailUser.role !== "admin" && !detailEditMode && (
                          <button
                            type="button"
                            className="btn-text-link user-detail-edit-btn"
                            id="btn-detail-edit-profile"
                            onClick={() => {
                              setDetailEditErr("");
                              setDetailEditName(detailUser.name || "");
                              setDetailEditSchool(
                                detailUser.school === "Chưa cập nhật đơn vị"
                                  ? ""
                                  : detailUser.school || "",
                              );
                              setDetailEditNote(detailUser.adminNote || "");
                              setDetailEditMode(true);
                            }}
                          >
                            Chỉnh sửa
                          </button>
                        )}
                      </div>
                      {detailEditMode && detailUser.role !== "admin" ? (
                        <form
                          className="user-detail-edit-form"
                          id="detail-edit-profile-form"
                          onSubmit={async (e) => {
                            e.preventDefault();
                            if (detailEditSaving) return;
                            const cleanName = detailEditName.trim();
                            if (!cleanName) {
                              setDetailEditErr("Tên hiển thị không được để trống.");
                              return;
                            }
                            setDetailEditErr("");
                            setDetailEditSaving(true);
                            try {
                              const r = await fetch(`/api/admin/users/${detailUser.id}`, {
                                method: "PATCH",
                                headers: { "Content-Type": "application/json" },
                                credentials: "include",
                                body: JSON.stringify({
                                  displayName: cleanName,
                                  school: detailEditSchool.trim(),
                                  adminNote: detailEditNote.trim(),
                                }),
                              });
                              if (!r.ok) {
                                const errMsg = await extractServerError(
                                  r,
                                  "Không thể cập nhật thông tin tài khoản.",
                                );
                                setDetailEditErr(errMsg);
                                return;
                              }
                              const refreshed = await fetchAdminUsers();
                              setDetailEditMode(false);
                              notifyAfterAdminRefresh(
                                refreshed,
                                `Đã cập nhật hồ sơ của ${cleanName}.`,
                                "success",
                              );
                            } catch {
                              setDetailEditErr("Không kết nối được máy chủ.");
                            } finally {
                              setDetailEditSaving(false);
                            }
                          }}
                        >
                          <div className="auth-field">
                            <label className="auth-label" htmlFor="inp-detail-edit-name">
                              Tên hiển thị
                            </label>
                            <input
                              type="text"
                              id="inp-detail-edit-name"
                              className="auth-input"
                              maxLength={120}
                              disabled={detailEditSaving}
                              value={detailEditName}
                              onChange={(e) => setDetailEditName(e.target.value)}
                            />
                          </div>
                          <div className="auth-field">
                            <label className="auth-label" htmlFor="inp-detail-edit-school">
                              Trường / Đơn vị
                            </label>
                            <input
                              type="text"
                              id="inp-detail-edit-school"
                              className="auth-input"
                              maxLength={160}
                              disabled={detailEditSaving}
                              value={detailEditSchool}
                              onChange={(e) => setDetailEditSchool(e.target.value)}
                            />
                          </div>
                          <div className="auth-field">
                            <label className="auth-label" htmlFor="inp-detail-edit-note">
                              Ghi chú quản trị
                            </label>
                            <input
                              type="text"
                              id="inp-detail-edit-note"
                              className="auth-input"
                              maxLength={240}
                              disabled={detailEditSaving}
                              value={detailEditNote}
                              onChange={(e) => setDetailEditNote(e.target.value)}
                            />
                          </div>
                          {detailEditErr && (
                            <div className="field-inline-error visible" role="alert">
                              {detailEditErr}
                            </div>
                          )}
                          <div className="user-detail-edit-actions">
                            <button
                              type="button"
                              className="btn-admin-sm"
                              id="btn-detail-cancel-profile"
                              disabled={detailEditSaving}
                              onClick={() => {
                                setDetailEditErr("");
                                setDetailEditMode(false);
                              }}
                            >
                              Hủy
                            </button>
                            <button
                              type="submit"
                              className="btn-admin-sm approve"
                              id="btn-detail-save-profile"
                              disabled={detailEditSaving}
                            >
                              {detailEditSaving ? "Đang lưu..." : "Lưu thông tin"}
                            </button>
                          </div>
                        </form>
                      ) : (
                      <dl className="user-detail-dl">
                        <div className="user-detail-dl-row">
                          <dt>Vai trò</dt>
                          <dd id="detail-user-role">
                            <span className={`role-chip ${detailUser.role}`}>{roleName}</span>
                          </dd>
                        </div>
                        <div className="user-detail-dl-row">
                          <dt>Tên đăng nhập</dt>
                          <dd id="detail-user-username">
                            {detailUser.username ? (
                              <code className="confirm-target-code">{detailUser.username}</code>
                            ) : (
                              <span className="user-detail-muted">Đăng nhập bằng email</span>
                            )}
                          </dd>
                        </div>
                        <div className="user-detail-dl-row">
                          <dt>Trường / Đơn vị</dt>
                          <dd id="detail-user-school">{detailUser.school}</dd>
                        </div>
                        <div className="user-detail-dl-row">
                          <dt>Ngày đăng ký</dt>
                          <dd className="admin-td-tabular" id="detail-user-joined">
                            {detailUser.joinedAt}
                          </dd>
                        </div>
                        <div className="user-detail-dl-row">
                          <dt>Xác minh email</dt>
                          <dd id="detail-user-email-verified">
                            {typeof detailUser.emailVerified === "boolean" ? (
                              detailUser.emailVerified ? (
                                <span className="admin-email-verify-tag is-verified">Đã xác minh</span>
                              ) : (
                                <span className="admin-email-verify-tag is-unverified">Chưa xác minh</span>
                              )
                            ) : (
                              <span className="user-detail-muted">Chưa xác định</span>
                            )}
                          </dd>
                        </div>
                      </dl>
                      )}
                    </section>

                    <section
                      className="user-detail-col-block"
                      id="user-detail-sec-ai"
                      aria-label="Hạn mức sử dụng"
                    >
                      <h3 className="user-detail-group-heading">Hạn mức sử dụng</h3>
                      <div className="user-detail-quota-summary">
                        <div className="user-detail-quota-top">
                          <strong className="user-detail-quota-primary admin-td-tabular" id="detail-ai-used-today">
                            {hasPositiveLimit
                              ? `${safeUsed} / ${safeLimit} lượt hôm nay`
                              : `${safeUsed} lượt hôm nay (không giới hạn)`}
                          </strong>
                          <span className="user-detail-quota-remain" id="detail-ai-usage-state">
                            {detailUser.status === "locked"
                              ? "Tạm dừng do tài khoản đang khóa"
                              : detailUser.status === "pending_activation"
                                ? "Chờ kích hoạt lần đầu"
                                : !hasPositiveLimit
                                  ? "Chưa đặt trần ngày"
                                  : isOverQuota
                                    ? `Vượt hạn mức ${safeUsed - safeLimit} lượt`
                                    : isExhausted
                                      ? "Đã dùng hết hạn mức hôm nay"
                                      : `Còn ${remaining} lượt`}
                          </span>
                        </div>
                        <div
                          className="user-detail-progress-track"
                          role="progressbar"
                          aria-valuenow={usagePercent}
                          aria-valuemin={0}
                          aria-valuemax={100}
                          aria-label="Mức sử dụng lượt phân tích hôm nay"
                        >
                          <div
                            className={`user-detail-progress-fill ${barTone}`}
                            style={{ width: `${usagePercent}%` }}
                          />
                        </div>
                      </div>

                      <dl className="user-detail-dl">
                        <div className="user-detail-dl-row">
                          <dt>Hạn mức áp dụng</dt>
                          <dd className="admin-td-tabular" id="detail-ai-daily-limit">
                            {hasPositiveLimit ? `${safeLimit} lượt/ngày` : "Chưa giới hạn"}
                            <span className="user-detail-inline-tag">
                              {hasCustomLimit ? "Hạn mức riêng" : "Mặc định vai trò"}
                            </span>
                          </dd>
                        </div>
                        <div className="user-detail-dl-row">
                          <dt>Mặc định vai trò</dt>
                          <dd className="admin-td-tabular">
                            {defaultRoleLimit} lượt/ngày ({roleName})
                          </dd>
                        </div>
                        <div className="user-detail-dl-row">
                          <dt>Token tiêu thụ</dt>
                          <dd id="detail-ai-tokens-today">
                            <span className="user-detail-muted">
                              {detailUser.tokensToday && detailUser.tokensToday !== "0"
                                ? detailUser.tokensToday
                                : "Chưa đo token"}
                            </span>
                          </dd>
                        </div>
                      </dl>
                    </section>
                  </div>

                  {/* Administration Information Section */}
                  <section
                    className="user-detail-admin-block"
                    id="user-detail-sec-governance"
                    aria-label="Thông tin quản trị"
                  >
                    <h3 className="user-detail-group-heading">Thông tin quản trị</h3>
                    <div className="user-detail-admin-grid">
                      <div className="user-detail-admin-cell">
                        <span className="user-detail-kv-lbl">Trạng thái khóa</span>
                        <div className="user-detail-kv-val" id="detail-gov-lock-state">
                          {detailUser.status === "locked"
                            ? "Đang khóa tạm thời"
                            : "Không bị khóa"}
                        </div>
                      </div>
                      <div className="user-detail-admin-cell">
                        <span className="user-detail-kv-lbl">Tình trạng duyệt giáo viên</span>
                        <div className="user-detail-kv-val" id="detail-gov-teacher-verify">
                          {detailUser.role === "teacher"
                            ? "Đã xác minh giáo viên"
                            : detailUser.status === "pending_teacher"
                              ? "Đang chờ duyệt giáo viên"
                              : detailUser.role === "admin"
                                ? "Quản trị viên hệ thống"
                                : "Không có yêu cầu"}
                        </div>
                      </div>
                      <div className="user-detail-admin-cell">
                        <span className="user-detail-kv-lbl">Yêu cầu đặt lại mật khẩu</span>
                        <div className="user-detail-kv-val" id="detail-gov-reset-state">
                          {detailUser.passwordResetRequestedAt ? (
                            <span className="detail-reset-requested">
                              {detailUser.passwordResetRequestedAt}
                            </span>
                          ) : (
                            <span className="detail-reset-none">Chưa có yêu cầu</span>
                          )}
                        </div>
                      </div>
                      {(detailUser.status === "pending_activation" ||
                        (detailUser.activationInviteStatus != null &&
                          detailUser.activationInviteStatus !== "not_sent")) && (
                        <div className="user-detail-admin-cell">
                          <span className="user-detail-kv-lbl">Lời mời kích hoạt</span>
                          <div className="user-detail-kv-val" id="detail-gov-activation-invite">
                            <span
                              className={`admin-email-verify-tag ${
                                detailUser.activationInviteStatus === "activated"
                                  ? "is-verified"
                                  : detailUser.activationInviteStatus === "accepted"
                                    ? "is-verified"
                                    : "is-unverified"
                              }`}
                            >
                              {formatActivationInviteLabel(detailUser.activationInviteStatus)}
                            </span>
                          </div>
                        </div>
                      )}
                      <div className="user-detail-admin-cell">
                        <span className="user-detail-kv-lbl">Ghi chú quản trị</span>
                        <div className="user-detail-kv-val" id="detail-gov-admin-note">
                          {detailUser.adminNote ? (
                            detailUser.adminNote
                          ) : (
                            <span className="detail-reset-none">Chưa có ghi chú</span>
                          )}
                        </div>
                      </div>
                    </div>
                  </section>
                </div>

                {/* Modal Action Footer (Strictly single-account scope: detailUser only — Desktop inline buttons preserved + Mobile compact menu <= 680px) */}
                <div className="user-detail-modal-foot" id="admin-user-modal-footer">
                  <div className="user-detail-foot-left">
                    {detailUser.role !== "admin" ? (
                      <>
                        <div className="user-detail-foot-left-desktop">
                          <button
                            type="button"
                            className="btn-admin-sm"
                            id="btn-detail-adjust-quota"
                            onClick={(e) => openQuotaModal([detailUser], e.currentTarget)}
                          >
                            Điều chỉnh hạn mức
                          </button>
                          <button
                            type="button"
                            className={`btn-admin-sm ${detailUser.status === "locked" ? "approve" : "warn"}`}
                            id="btn-detail-toggle-lock"
                            onClick={(e) =>
                              openConfirmModal(
                                {
                                  mode: "single",
                                  type: detailUser.status === "locked" ? "unlock" : "lock",
                                  user: detailUser,
                                },
                                e.currentTarget,
                              )
                            }
                          >
                            {detailUser.status === "locked" ? "Mở khóa tài khoản" : "Khóa tài khoản"}
                          </button>
                          {detailUser.status === "pending_activation" ? (
                            <button
                              type="button"
                              className="btn-admin-sm"
                              id="btn-detail-send-activation"
                              onClick={(e) =>
                                openConfirmModal(
                                  {
                                    mode: "single",
                                    type: "send_activation",
                                    user: detailUser,
                                  },
                                  e.currentTarget,
                                )
                              }
                            >
                              {detailUser.activationInviteStatus === "accepted" ||
                              detailUser.activationInviteStatus === "failed"
                                ? "Gửi lại kích hoạt"
                                : "Gửi lời mời kích hoạt"}
                            </button>
                          ) : (
                            <button
                              type="button"
                              className="btn-admin-sm"
                              id="btn-detail-reset-pw"
                              onClick={(e) =>
                                openConfirmModal(
                                  {
                                    mode: "single",
                                    type: "reset_password",
                                    user: detailUser,
                                  },
                                  e.currentTarget,
                                )
                              }
                            >
                              Đặt lại mật khẩu
                            </button>
                          )}
                        </div>

                        <div
                          className="user-detail-foot-mobile-menu"
                          id="user-detail-mobile-actions-wrap"
                          onClick={(e) => e.stopPropagation()}
                        >
                          <button
                            type="button"
                            className={`btn-detail-actions-trigger${detailMobileMenuOpen ? " is-open" : ""}`}
                            id="btn-detail-mobile-actions"
                            aria-haspopup="menu"
                            aria-expanded={detailMobileMenuOpen}
                            aria-controls="user-detail-mobile-popover"
                            onClick={() => setDetailMobileMenuOpen((v) => !v)}
                          >
                            <span>Thao tác</span>
                            <svg
                              className="user-detail-mobile-caret"
                              viewBox="0 0 24 24"
                              aria-hidden="true"
                            >
                              <polyline points="6 9 12 15 18 9" />
                            </svg>
                          </button>
                          {detailMobileMenuOpen && (
                            <div
                              className="user-detail-actions-popover open"
                              id="user-detail-mobile-popover"
                              role="menu"
                              aria-label="Thao tác tài khoản"
                            >
                              <button
                                type="button"
                                className="admin-dots-menu-item"
                                id="btn-detail-mobile-adjust-quota"
                                role="menuitem"
                                onClick={() => {
                                  const target = detailUser;
                                  const triggerEl = document.getElementById("btn-detail-mobile-actions");
                                  setDetailMobileMenuOpen(false);
                                  openQuotaModal([target], triggerEl);
                                }}
                              >
                                <span>Điều chỉnh hạn mức</span>
                              </button>
                              <button
                                type="button"
                                className={`admin-dots-menu-item ${detailUser.status === "locked" ? "approve-item" : "warn-item"}`}
                                id="btn-detail-mobile-toggle-lock"
                                role="menuitem"
                                onClick={() => {
                                  const target = detailUser;
                                  const triggerEl = document.getElementById("btn-detail-mobile-actions");
                                  setDetailMobileMenuOpen(false);
                                  openConfirmModal(
                                    {
                                      mode: "single",
                                      type: target.status === "locked" ? "unlock" : "lock",
                                      user: target,
                                    },
                                    triggerEl,
                                  );
                                }}
                              >
                                <span>
                                  {detailUser.status === "locked" ? "Mở khóa tài khoản" : "Khóa tài khoản"}
                                </span>
                              </button>
                              {detailUser.status === "pending_activation" ? (
                                <button
                                  type="button"
                                  className="admin-dots-menu-item"
                                  id="btn-detail-mobile-send-activation"
                                  role="menuitem"
                                  onClick={() => {
                                    const target = detailUser;
                                    const triggerEl = document.getElementById("btn-detail-mobile-actions");
                                    setDetailMobileMenuOpen(false);
                                    openConfirmModal(
                                      {
                                        mode: "single",
                                        type: "send_activation",
                                        user: target,
                                      },
                                      triggerEl,
                                    );
                                  }}
                                >
                                  <span>
                                    {detailUser.activationInviteStatus === "accepted" ||
                                    detailUser.activationInviteStatus === "failed"
                                      ? "Gửi lại lời mời kích hoạt"
                                      : "Gửi lời mời kích hoạt"}
                                  </span>
                                </button>
                              ) : (
                                <button
                                  type="button"
                                  className="admin-dots-menu-item"
                                  id="btn-detail-mobile-reset-pw"
                                  role="menuitem"
                                  onClick={() => {
                                    const target = detailUser;
                                    const triggerEl = document.getElementById("btn-detail-mobile-actions");
                                    setDetailMobileMenuOpen(false);
                                    openConfirmModal(
                                      {
                                        mode: "single",
                                        type: "reset_password",
                                        user: target,
                                      },
                                      triggerEl,
                                    );
                                  }}
                                >
                                  <span>Đặt lại mật khẩu</span>
                                </button>
                              )}
                            </div>
                          )}
                        </div>
                      </>
                    ) : (
                      <span className="user-detail-protected-note">
                        Quản trị viên duy nhất · Tài khoản được bảo vệ
                      </span>
                    )}
                  </div>
                  <div className="user-detail-foot-right">
                    <button
                      type="button"
                      className="btn-confirm-cancel"
                      id="btn-modal-close-footer"
                      onClick={closeDetailModal}
                    >
                      Đóng
                    </button>
                    {detailUser.status === "pending_teacher" && (
                      <button
                        type="button"
                        className="btn-auth-primary"
                        id="btn-detail-grant-teacher"
                        onClick={(e) =>
                          openConfirmModal(
                            {
                              mode: "single",
                              type: "grant_teacher",
                              user: detailUser,
                            },
                            e.currentTarget,
                          )
                        }
                      >
                        Cấp quyền giáo viên
                      </button>
                    )}
                  </div>
                </div>
              </>
            );
          })()}
        </div>
      </div>

      {/* Modal: Xác nhận thao tác quản trị (#admin-confirm-modal — Single & Bulk Snapshot) */}
      <div
        ref={confirmModalRef}
        className={`axo-modal-backdrop${confirmAction ? " open" : ""}`}
        id="admin-confirm-modal"
        role="dialog"
        aria-modal="true"
        aria-hidden={!confirmAction}
        aria-labelledby="admin-confirm-modal-title"
        onClick={(e) => {
          if (e.target === e.currentTarget && !isMutating) {
            closeConfirmModal();
          }
        }}
      >
        <div className="axo-modal-dialog">
          {(() => {
            const isBulk = confirmAction?.mode === "bulk";
            const singleSpec =
              confirmAction && confirmAction.mode === "single"
                ? getConfirmModalSpec(confirmAction.type, confirmAction.user)
                : null;
            const bulkSpec =
              confirmAction && confirmAction.mode === "bulk"
                ? getBulkConfirmModalSpec(
                    confirmAction.type,
                    confirmAction.targets,
                    confirmAction.skippedCount,
                  )
                : null;
            const title = bulkSpec?.title ?? singleSpec?.title ?? "Xác nhận thao tác";
            const desc = bulkSpec?.desc ?? singleSpec?.desc ?? "";
            const confirmLabel = bulkSpec?.confirmLabel ?? singleSpec?.confirmLabel ?? "Xác nhận";
            const toneClass = bulkSpec?.toneClass ?? singleSpec?.toneClass ?? "btn-confirm-danger";
            const bulkTargets = confirmAction?.mode === "bulk" ? confirmAction.targets : [];
            return (
              <>
                <div className="axo-modal-head">
                  <span className="axo-modal-title" id="admin-confirm-modal-title">
                    {title}
                  </span>
                  <button
                    type="button"
                    className="context-close-icon-btn"
                    id="btn-close-admin-confirm-modal"
                    aria-label="Đóng hộp xác nhận"
                    disabled={isMutating}
                    onClick={closeConfirmModal}
                  >
                    <svg viewBox="0 0 24 24" aria-hidden="true">
                      <line x1="18" y1="6" x2="6" y2="18" />
                      <line x1="6" y1="6" x2="18" y2="18" />
                    </svg>
                  </button>
                </div>
                <div className="axo-modal-body">
                  {desc && <p id="admin-confirm-modal-desc">{desc}</p>}
                  {(() => {
                    const isDeleteAction = confirmAction?.type === "delete_account";
                    const targetItems: AdminUserItem[] =
                      confirmAction?.mode === "bulk"
                        ? bulkTargets
                        : confirmAction?.mode === "single" && isDeleteAction
                          ? [confirmAction.user]
                          : [];
                    const shownItems = confirmExpandTargets
                      ? targetItems
                      : targetItems.slice(0, 5);
                    const policyText =
                      bulkSpec?.policyNote ?? singleSpec?.policyNote ?? null;
                    return (
                      <>
                        {targetItems.length > 0 && (
                          <div id="admin-confirm-bulk-summary">
                            <ul
                              className="confirm-target-list"
                              aria-label="Danh sách tài khoản được tác động"
                            >
                              {shownItems.map((t) => (
                                <li key={t.id} className="confirm-target-item">
                                  <span className="confirm-target-item-name">{t.name}</span>
                                  <span className="confirm-target-item-email">{t.email}</span>
                                </li>
                              ))}
                            </ul>
                            {targetItems.length > 5 && (
                              <button
                                type="button"
                                className="btn-confirm-expand-targets"
                                id="btn-confirm-expand-targets"
                                onClick={() => setConfirmExpandTargets((v) => !v)}
                              >
                                {confirmExpandTargets
                                  ? "Thu gọn danh sách"
                                  : `Xem tất cả ${targetItems.length} tài khoản`}
                              </button>
                            )}
                          </div>
                        )}
                        {isBulk && bulkSpec?.skippedNote && (
                          <div
                            className="confirm-policy-note neutral-tone"
                            id="admin-confirm-skipped-note"
                          >
                            {bulkSpec.skippedNote}
                          </div>
                        )}
                        {policyText && (
                          <div
                            className={`confirm-policy-note ${isDeleteAction ? "danger-tone" : "neutral-tone"}`}
                            id="admin-confirm-policy-note"
                          >
                            {policyText}
                          </div>
                        )}
                      </>
                    );
                  })()}
                </div>
                <div className="axo-modal-footer">
                  <button
                    type="button"
                    className="btn-confirm-cancel"
                    id="btn-admin-confirm-cancel"
                    disabled={isMutating}
                    onClick={closeConfirmModal}
                  >
                    Hủy
                  </button>
                  <button
                    type="button"
                    className={toneClass}
                    id="btn-admin-confirm-ok"
                    disabled={isMutating}
                    onClick={() => void handleExecuteConfirm()}
                  >
                    {isMutating ? "Đang xử lý..." : confirmLabel}
                  </button>
                </div>
              </>
            );
          })()}
        </div>
      </div>

      {/* Modal: Tạo tài khoản mới thủ công (#admin-create-user-modal) */}
      <div
        ref={createUserModalRef}
        className={`axo-modal-backdrop${createUserOpen ? " open" : ""}`}
        id="admin-create-user-modal"
        role="dialog"
        aria-modal="true"
        aria-hidden={!createUserOpen}
        aria-labelledby="admin-create-user-modal-title"
        onClick={(e) => {
          if (e.target === e.currentTarget) setCreateUserOpen(false);
        }}
      >
        <div className="axo-modal-dialog">
          <div className="axo-modal-head">
            <span className="axo-modal-title" id="admin-create-user-modal-title">
              Tạo tài khoản mới
            </span>
            <button
              type="button"
              className="context-close-icon-btn"
              id="btn-close-create-user-modal"
              aria-label="Đóng tạo tài khoản mới"
              onClick={() => setCreateUserOpen(false)}
            >
              <svg viewBox="0 0 24 24" aria-hidden="true">
                <line x1="18" y1="6" x2="6" y2="18" />
                <line x1="6" y1="6" x2="18" y2="18" />
              </svg>
            </button>
          </div>
          <div className="axo-modal-body" id="admin-create-user-modal-body">
            <div className="confirm-policy-note info-tone" id="create-user-default-role-note">
              Tài khoản mới mặc định có vai trò <strong>Học sinh</strong> ({quotaConfig.studentDailyRequests} lượt AI/ngày) và trạng thái{" "}
              <strong>Chờ kích hoạt</strong>.
            </div>
            <form
              className="auth-form"
              id="form-admin-create-user"
              noValidate
              onSubmit={(e) => void handleCreateUserSubmit(e)}
            >
              <div className="auth-field">
                <label className="auth-label" htmlFor="inp-create-user-name">
                  Họ và tên *
                </label>
                <input
                  type="text"
                  id="inp-create-user-name"
                  className="auth-input"
                  placeholder="Nhập họ và tên"
                  value={newUserName}
                  onChange={(e) => setNewUserName(e.target.value)}
                  autoComplete="off"
                />
              </div>
              <div className="auth-field">
                <label className="auth-label" htmlFor="inp-create-user-email">
                  Email *
                </label>
                <input
                  type="email"
                  id="inp-create-user-email"
                  className="auth-input"
                  placeholder="Nhập địa chỉ email"
                  value={newUserEmail}
                  onChange={(e) => setNewUserEmail(e.target.value)}
                  autoComplete="off"
                />
              </div>
              <div className="auth-field">
                <label className="auth-label" htmlFor="inp-create-user-school">
                  Trường học / Đơn vị công tác (tùy chọn)
                </label>
                <input
                  type="text"
                  id="inp-create-user-school"
                  className="auth-input"
                  placeholder="Ví dụ: THPT Chu Văn An"
                  value={newUserSchool}
                  onChange={(e) => setNewUserSchool(e.target.value)}
                  autoComplete="off"
                />
              </div>
              <div className="auth-field">
                <label className="auth-label" htmlFor="inp-create-user-note">
                  Ghi chú quản trị (tùy chọn)
                </label>
                <textarea
                  id="inp-create-user-note"
                  className="auth-textarea"
                  placeholder="Ghi chú nội bộ phục vụ quản lý hồ sơ (người dùng không xem mục này)..."
                  value={newUserNote}
                  onChange={(e) => setNewUserNote(e.target.value)}
                />
              </div>
              {createUserErr && (
                <div className="field-inline-error visible" role="alert">
                  {createUserErr}
                </div>
              )}
            </form>
          </div>
          <div className="axo-modal-footer">
            <button
              type="button"
              className="btn-confirm-cancel"
              id="btn-cancel-create-user"
              disabled={createSubmitting}
              onClick={() => setCreateUserOpen(false)}
            >
              Hủy
            </button>
            <button
              type="submit"
              form="form-admin-create-user"
              className="btn-auth-primary"
              id="btn-submit-create-user"
              disabled={createSubmitting}
            >
              {createSubmitting ? "Đang tạo..." : "Tạo tài khoản"}
            </button>
          </div>
        </div>
      </div>

      {/* Modal: Nhập danh sách từ Excel (#admin-bulk-import-modal — 4 Steps) */}
      <div
        ref={bulkImportModalRef}
        className={`axo-modal-backdrop${bulkImportOpen ? " open" : ""}`}
        id="admin-bulk-import-modal"
        role="dialog"
        aria-modal="true"
        aria-hidden={!bulkImportOpen}
        aria-labelledby="admin-bulk-import-modal-title"
        onClick={(e) => {
          if (e.target === e.currentTarget) setBulkImportOpen(false);
        }}
      >
        <div className="axo-modal-dialog bulk-import-dialog">
          <div className="axo-modal-head">
            <span className="axo-modal-title" id="admin-bulk-import-modal-title">
              Nhập danh sách tài khoản từ Excel / CSV
            </span>
            <button
              type="button"
              className="context-close-icon-btn"
              id="btn-close-bulk-import-modal"
              aria-label="Đóng nhập danh sách từ Excel"
              onClick={() => setBulkImportOpen(false)}
            >
              <svg viewBox="0 0 24 24" aria-hidden="true">
                <line x1="18" y1="6" x2="6" y2="18" />
                <line x1="6" y1="6" x2="18" y2="18" />
              </svg>
            </button>
          </div>
          <div className="axo-modal-body" id="admin-bulk-import-modal-body">
            <div className="bulk-stepper" id="bulk-import-stepper" role="navigation" aria-label="Các bước nhập danh sách tài khoản">
              {[
                { id: 1, label: "Bước 1. Chọn tệp" },
                { id: 2, label: "Bước 2. Kiểm tra dữ liệu" },
                { id: 3, label: "Bước 3. Xem trước" },
                { id: 4, label: "Bước 4. Xác nhận" },
              ].map((s) => {
                const isDone = bulkStep === "result" || (typeof bulkStep === "number" && bulkStep > s.id);
                const isActive = bulkStep === s.id;
                return (
                  <div
                    key={s.id}
                    className={`bulk-step-pill${isActive ? " is-active" : ""}${isDone ? " is-done" : ""}`}
                    data-step-indicator={s.id}
                  >
                    <span className="bulk-step-num">
                      {isDone ? (
                        <svg viewBox="0 0 24 24" aria-hidden="true" width="11" height="11">
                          <polyline points="20 6 9 17 4 12" fill="none" stroke="currentColor" strokeWidth="2.5" />
                        </svg>
                      ) : (
                        s.id
                      )}
                    </span>
                    <span>{s.label}</span>
                  </div>
                );
              })}
            </div>

            {bulkStep === 1 && (
              <div className="bulk-step-panel is-active" id="bulk-step-1">
                <div className="confirm-policy-note info-tone" id="bulk-step1-policy-note">
                  Tệp danh sách gồm 3 cột bắt buộc: <code>Họ và tên</code>, <code>Email</code>, <code>Trường/Đơn vị</code>. Tài khoản hợp lệ sau khi nhập mặc định có vai trò <strong>Học sinh</strong> và trạng thái <strong>Chờ kích hoạt</strong> (không gửi email tự động).
                </div>

                <input
                  ref={bulkFileInputRef}
                  type="file"
                  id="inp-bulk-file-upload"
                  accept=".csv,.xlsx"
                  style={{ display: "none" }}
                  onChange={(e) => {
                    const f = e.target.files?.[0];
                    if (f) void handleBulkFileObject(f);
                  }}
                />

                <div
                  className={`bulk-dropzone${bulkDragOver ? " is-dragover" : ""}${bulkFileName ? " has-file" : ""}`}
                  id="bulk-dropzone"
                  role="button"
                  tabIndex={0}
                  aria-label="Kéo thả hoặc chọn tệp CSV hoặc Excel từ thiết bị"
                  onClick={() => {
                    if (bulkFileInputRef.current) {
                      bulkFileInputRef.current.click();
                    }
                  }}
                  onKeyDown={(e) => {
                    if (e.key === "Enter" || e.key === " ") {
                      e.preventDefault();
                      bulkFileInputRef.current?.click();
                    }
                  }}
                  onDragOver={(e) => {
                    e.preventDefault();
                    setBulkDragOver(true);
                  }}
                  onDragLeave={(e) => {
                    e.preventDefault();
                    setBulkDragOver(false);
                  }}
                  onDrop={(e) => {
                    e.preventDefault();
                    setBulkDragOver(false);
                    const f = e.dataTransfer?.files?.[0];
                    if (f) void handleBulkFileObject(f);
                  }}
                >
                  <svg viewBox="0 0 24 24" className="bulk-dropzone-icon" aria-hidden="true">
                    <path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4" />
                    <polyline points="17 8 12 3 7 8" />
                    <line x1="12" y1="3" x2="12" y2="15" />
                  </svg>
                  <div className="bulk-dropzone-title">
                    Kéo thả tệp vào đây hoặc bấm để chọn tệp từ thiết bị
                  </div>
                  <div className="bulk-dropzone-sub">
                    Hỗ trợ định dạng <strong>.csv</strong> (phân tích trực tiếp) và <strong>.xlsx</strong> · Dung lượng tối đa 2 MB (500 bản ghi)
                  </div>
                </div>

                {bulkFileName && (
                  <div className="bulk-selected-file-card" id="bulk-selected-file-card">
                    <div style={{ display: "flex", alignItems: "center", gap: 8, minWidth: 0 }}>
                      <span className="role-chip teacher" id="bulk-file-ext-badge">
                        {bulkFileExt || "CSV"}
                      </span>
                      <div style={{ minWidth: 0 }}>
                        <div
                          id="bulk-file-name-txt"
                          style={{
                            fontWeight: 700,
                            color: "var(--ink)",
                            overflow: "hidden",
                            textOverflow: "ellipsis",
                            whiteSpace: "nowrap",
                          }}
                        >
                          {bulkFileName}
                        </div>
                        <div id="bulk-file-meta-txt" style={{ fontSize: 11, color: "var(--ink-muted)" }}>
                          {bulkFileSize} · Đọc được {bulkRows.length} dòng dữ liệu
                        </div>
                      </div>
                    </div>
                    <div style={{ display: "flex", alignItems: "center", gap: 6 }}>
                      <button
                        type="button"
                        className="btn-admin-sm"
                        id="btn-bulk-replace-file"
                        onClick={() => {
                          if (bulkFileInputRef.current) {
                            bulkFileInputRef.current.value = "";
                            bulkFileInputRef.current.click();
                          }
                        }}
                      >
                        Thay tệp khác
                      </button>
                      <button
                        type="button"
                        className="btn-admin-sm danger"
                        id="btn-bulk-clear-file"
                        onClick={() => {
                          setBulkFileName("");
                          setBulkFileSize("");
                          setBulkFileExt("");
                          setBulkRows([]);
                          setBulkErrorMsg("");
                          if (bulkFileInputRef.current) bulkFileInputRef.current.value = "";
                        }}
                      >
                        Gỡ tệp
                      </button>
                    </div>
                  </div>
                )}

                {bulkErrorMsg && (
                  <div className="confirm-policy-note danger-tone" id="bulk-step1-error" role="alert">
                    {bulkErrorMsg}
                  </div>
                )}

                <div className="bulk-presets-box" id="bulk-presets-box">
                  <div className="bulk-presets-row">
                    <span style={{ fontWeight: 600, color: "var(--ink-secondary)" }}>
                      Tệp mẫu nhập liệu chuẩn (3 cột):
                    </span>
                    <button
                      type="button"
                      className="btn-admin-sm"
                      id="btn-bulk-step1-download-template"
                      onClick={handleDownloadSampleCsv}
                    >
                      Tải tệp mẫu (.csv)
                    </button>
                  </div>
                </div>

                <div className="bulk-modal-foot">
                  <button
                    type="button"
                    className="btn-confirm-cancel"
                    id="btn-bulk-step1-cancel"
                    onClick={() => setBulkImportOpen(false)}
                  >
                    Hủy
                  </button>
                  <button
                    type="button"
                    className="btn-auth-primary"
                    id="btn-bulk-step1-next"
                    disabled={bulkRows.length === 0}
                    onClick={() => {
                      setBulkFilter("all");
                      setBulkPreviewPage(1);
                      setBulkStep(2);
                    }}
                  >
                    Tiếp tục: Kiểm tra dữ liệu →
                  </button>
                </div>
              </div>
            )}

            {bulkStep === 2 &&
              (() => {
                const cValid = bulkRows.filter((r) => r.category === "valid").length;
                const cMissing = bulkRows.filter((r) => r.category === "missing_info").length;
                const cInvalidEmail = bulkRows.filter((r) => r.category === "invalid_email").length;
                const cDupFile = bulkRows.filter((r) => r.category === "duplicate_in_file").length;
                const cExisting = bulkRows.filter((r) => r.category === "existing_email").length;
                const cOther = bulkRows.filter((r) => r.category === "other_invalid").length;
                const totalErr = bulkRows.length - cValid;
                const bannerTone =
                  totalErr === 0 ? "info-tone" : cValid === 0 ? "danger-tone" : "warn-tone";
                return (
                  <div className="bulk-step-panel is-active" id="bulk-step-2">
                    <div className="bulk-selected-file-card">
                      <div style={{ display: "flex", alignItems: "center", gap: 8, minWidth: 0, flex: "1 1 200px" }}>
                        <span className="role-chip teacher" id="bulk-step2-file-badge">
                          {bulkFileExt || "CSV"}
                        </span>
                        <div style={{ minWidth: 0 }}>
                          <div
                            id="bulk-step2-file-name"
                            style={{
                              fontWeight: 700,
                              color: "var(--ink)",
                              overflow: "hidden",
                              textOverflow: "ellipsis",
                              whiteSpace: "nowrap",
                            }}
                          >
                            {bulkFileName}
                          </div>
                          <div id="bulk-step2-file-total" style={{ fontSize: 11, color: "var(--ink-muted)" }}>
                            Tổng số dòng đọc được: {bulkRows.length} dòng
                          </div>
                        </div>
                      </div>
                      <button
                        type="button"
                        className="btn-admin-sm"
                        id="btn-bulk-step2-change-file"
                        onClick={() => setBulkStep(1)}
                      >
                        Chọn lại tệp
                      </button>
                    </div>

                    <div className="bulk-cat-grid" id="bulk-step2-cat-grid">
                      <div className="bulk-cat-card ok-tone">
                        <span className="bulk-cat-lbl">1. Dòng hợp lệ</span>
                        <span className="bulk-cat-val" id="bulk-cat-valid">
                          {cValid}
                        </span>
                      </div>
                      <div className={`bulk-cat-card${cMissing > 0 ? " warn-tone" : ""}`}>
                        <span className="bulk-cat-lbl">2. Dòng thiếu thông tin</span>
                        <span className="bulk-cat-val" id="bulk-cat-missing">
                          {cMissing}
                        </span>
                      </div>
                      <div className={`bulk-cat-card${cInvalidEmail > 0 ? " err-tone" : ""}`}>
                        <span className="bulk-cat-lbl">3. Email sai định dạng</span>
                        <span className="bulk-cat-val" id="bulk-cat-invalid-email">
                          {cInvalidEmail}
                        </span>
                      </div>
                      <div className={`bulk-cat-card${cDupFile > 0 ? " warn-tone" : ""}`}>
                        <span className="bulk-cat-lbl">4. Email trùng trong tệp</span>
                        <span className="bulk-cat-val" id="bulk-cat-dup-file">
                          {cDupFile}
                        </span>
                      </div>
                      <div className={`bulk-cat-card${cExisting > 0 ? " warn-tone" : ""}`}>
                        <span className="bulk-cat-lbl">5. Email đã tồn tại</span>
                        <span className="bulk-cat-val" id="bulk-cat-existing">
                          {cExisting}
                        </span>
                      </div>
                      <div className={`bulk-cat-card${cOther > 0 ? " err-tone" : ""}`}>
                        <span className="bulk-cat-lbl">6. Dòng không hợp lệ khác</span>
                        <span className="bulk-cat-val" id="bulk-cat-other">
                          {cOther}
                        </span>
                      </div>
                    </div>

                    <div className={`confirm-policy-note ${bannerTone}`} id="bulk-step2-summary-banner">
                      {totalErr === 0 ? (
                        <>
                          <strong>Kiểm tra hoàn tất:</strong> Tất cả <strong>{cValid}/{bulkRows.length}</strong> dòng đều hợp lệ và sẵn sàng xem trước.
                        </>
                      ) : cValid === 0 ? (
                        <>
                          <strong>Không có dòng hợp lệ nào:</strong> Cả <strong>{totalErr}/{bulkRows.length}</strong> dòng đều có lỗi hoặc trùng lặp. Vui lòng xem trước chi tiết lỗi hoặc chọn lại tệp.
                        </>
                      ) : (
                        <>
                          <strong>Kết quả phân loại:</strong> Có <strong>{cValid}</strong> dòng hợp lệ có thể tạo tài khoản và <strong>{totalErr}</strong> dòng có lỗi sẽ được bỏ qua khi nhập.
                        </>
                      )}
                    </div>

                    <div className="bulk-modal-foot">
                      <button
                        type="button"
                        className="btn-confirm-cancel"
                        id="btn-bulk-step2-back"
                        onClick={() => setBulkStep(1)}
                      >
                        ← Quay lại Bước 1
                      </button>
                      <button
                        type="button"
                        className="btn-auth-primary"
                        id="btn-bulk-step2-next"
                        onClick={() => {
                          setBulkFilter("all");
                          setBulkPreviewPage(1);
                          setBulkStep(3);
                        }}
                      >
                        Tiếp tục: Xem trước bảng dữ liệu →
                      </button>
                    </div>
                  </div>
                );
              })()}

            {bulkStep === 3 &&
              (() => {
                const validCount = bulkRows.filter((r) => r.isValid).length;
                const errorCount = bulkRows.length - validCount;
                const filtered = bulkRows.filter((r) =>
                  bulkFilter === "valid" ? r.isValid : bulkFilter === "error" ? !r.isValid : true,
                );
                const pageSizeStep3 = 15;
                const totalPagesStep3 = Math.max(1, Math.ceil(filtered.length / pageSizeStep3));
                const safePageStep3 = Math.min(Math.max(1, bulkPreviewPage), totalPagesStep3);
                const startIdxStep3 = (safePageStep3 - 1) * pageSizeStep3;
                const sliceStep3 = filtered.slice(startIdxStep3, startIdxStep3 + pageSizeStep3);
                const endIdxStep3 = startIdxStep3 + sliceStep3.length;
                const resetPreviewScroll = () => {
                  if (typeof document !== "undefined") {
                    const wrap = document.getElementById("bulk-preview-table-wrap");
                    if (wrap) wrap.scrollTop = 0;
                  }
                };
                return (
                  <div className="bulk-step-panel is-active" id="bulk-step-3">
                    <div className="bulk-preview-toolbar">
                      <div
                        className="bulk-filter-pills"
                        id="bulk-preview-filter-group"
                        role="group"
                        aria-label="Lọc bảng xem trước"
                      >
                        <button
                          type="button"
                          className={`bulk-filter-pill${bulkFilter === "all" ? " is-active" : ""}`}
                          data-bulk-filter="all"
                          onClick={() => {
                            setBulkFilter("all");
                            setBulkPreviewPage(1);
                            resetPreviewScroll();
                          }}
                        >
                          Tất cả ({bulkRows.length})
                        </button>
                        <button
                          type="button"
                          className={`bulk-filter-pill${bulkFilter === "valid" ? " is-active" : ""}`}
                          data-bulk-filter="valid"
                          onClick={() => {
                            setBulkFilter("valid");
                            setBulkPreviewPage(1);
                            resetPreviewScroll();
                          }}
                        >
                          Hợp lệ ({validCount})
                        </button>
                        <button
                          type="button"
                          className={`bulk-filter-pill${bulkFilter === "error" ? " is-active" : ""}`}
                          data-bulk-filter="error"
                          onClick={() => {
                            setBulkFilter("error");
                            setBulkPreviewPage(1);
                            resetPreviewScroll();
                          }}
                        >
                          Có lỗi ({errorCount})
                        </button>
                      </div>
                      <div id="bulk-preview-page-info" style={{ fontSize: 11.6, color: "var(--ink-muted)" }}>
                        Hiển thị{" "}
                        <strong>
                          {filtered.length === 0 ? 0 : `${startIdxStep3 + 1}–${endIdxStep3}`}
                        </strong>{" "}
                        / {filtered.length} dòng · Trang {safePageStep3}/{totalPagesStep3}
                      </div>
                    </div>

                    <div className="bulk-preview-table-wrap axo-custom-scroll" id="bulk-preview-table-wrap" ref={previewTableRef}>
                      <table className="bulk-preview-table" id="bulk-preview-table">
                        <thead>
                          <tr>
                            <th>Số dòng</th>
                            <th>Họ tên</th>
                            <th>Email</th>
                            <th>Trường/Đơn vị</th>
                            <th>Trạng thái</th>
                            <th>Lý do lỗi</th>
                          </tr>
                        </thead>
                        <tbody id="bulk-preview-tbody">
                          {sliceStep3.length === 0 ? (
                            <tr>
                              <td colSpan={6} style={{ textAlign: "center", padding: 18, color: "var(--ink-muted)" }}>
                                Không có bản ghi nào trong bộ lọc này.
                              </td>
                            </tr>
                          ) : (
                            sliceStep3.map((r) => (
                              <tr
                                key={r.rowNum}
                                className={r.isValid ? "" : "is-error-row"}
                                data-preview-row={r.rowNum}
                              >
                                <td
                                  style={{
                                    fontVariantNumeric: "tabular-nums",
                                    fontWeight: 600,
                                    color: "var(--ink-muted)",
                                  }}
                                >
                                  #{r.rowNum}
                                </td>
                                <td>
                                  <strong>{r.name}</strong>
                                </td>
                                <td>
                                  <code>{r.email}</code>
                                </td>
                                <td>{r.school}</td>
                                <td>
                                  {r.isValid ? (
                                    <span className="role-chip teacher">Hợp lệ</span>
                                  ) : (
                                    <span className="role-chip locked">Có lỗi</span>
                                  )}
                                </td>
                                <td
                                  style={{
                                    color: r.isValid ? "var(--ink-muted)" : "#B91C1C",
                                    fontWeight: r.isValid ? 400 : 600,
                                  }}
                                >
                                  {r.isValid ? "Mặc định Học sinh (Chờ kích hoạt)" : r.reason}
                                </td>
                              </tr>
                            ))
                          )}
                        </tbody>
                      </table>
                    </div>
                    <AxoScrollbar targetRef={previewTableRef} />

                    <div
                      id="bulk-preview-pagination-bar"
                      style={{
                        display: "flex",
                        alignItems: "center",
                        justifyContent: "space-between",
                        gap: 8,
                        flexWrap: "wrap",
                        fontSize: 11.6,
                        flexShrink: 0,
                      }}
                    >
                      <span id="bulk-preview-pagination-label" style={{ color: "var(--ink-muted)" }}>
                        Bảng xem trước tự động phân trang &amp; cuộn nội bộ để giữ kích thước modal ổn định.
                      </span>
                      <div style={{ display: "inline-flex", alignItems: "center", gap: 4 }}>
                        <button
                          type="button"
                          className="btn-page-nav"
                          id="btn-bulk-prev-page"
                          disabled={safePageStep3 <= 1}
                          onClick={() => {
                            setBulkPreviewPage((p) => Math.max(1, p - 1));
                            resetPreviewScroll();
                          }}
                        >
                          ← Trước
                        </button>
                        <span id="bulk-preview-page-indicator" style={{ padding: "0 8px", fontWeight: 600 }}>
                          Trang {safePageStep3} / {totalPagesStep3}
                        </span>
                        <button
                          type="button"
                          className="btn-page-nav"
                          id="btn-bulk-next-page"
                          disabled={safePageStep3 >= totalPagesStep3}
                          onClick={() => {
                            setBulkPreviewPage((p) => Math.min(totalPagesStep3, p + 1));
                            resetPreviewScroll();
                          }}
                        >
                          Sau →
                        </button>
                      </div>
                    </div>

                    <div className="bulk-modal-foot">
                      <button
                        type="button"
                        className="btn-confirm-cancel"
                        id="btn-bulk-step3-back"
                        onClick={() => {
                      setBulkFilter("all");
                      setBulkPreviewPage(1);
                      setBulkStep(2);
                    }}
                      >
                        ← Quay lại Bước 2
                      </button>
                      <div style={{ display: "flex", alignItems: "center", gap: 8, flexWrap: "wrap" }}>
                        {errorCount > 0 && (
                          <button
                            type="button"
                            className="btn-admin-sm warn"
                            id="btn-bulk-step3-download-errors"
                            onClick={handleDownloadBulkErrorCsv}
                          >
                            Tải danh sách lỗi ({errorCount})
                          </button>
                        )}
                        <button
                          type="button"
                          className="btn-auth-primary"
                          id="btn-bulk-step3-next"
                          disabled={validCount === 0}
                          onClick={() => {
                            setBulkStep4Error("");
                            setBulkStep(4);
                          }}
                        >
                          {validCount > 0
                            ? `Tiếp tục: Xác nhận nhập (${validCount} dòng) →`
                            : "Không có dòng hợp lệ để nhập"}
                        </button>
                      </div>
                    </div>
                  </div>
                );
              })()}

            {bulkStep === 4 &&
              (() => {
                const validRows = bulkRows.filter((r) => r.isValid);
                const errorCount = bulkRows.length - validRows.length;
                return (
                  <div className="bulk-step-panel is-active" id="bulk-step-4">
                    <div className="bulk-cat-grid" id="bulk-step4-summary-cards">
                      <div className="bulk-cat-card">
                        <span className="bulk-cat-lbl">Tổng bản ghi trong tệp</span>
                        <span className="bulk-cat-val" id="bulk-step4-total">
                          {bulkRows.length}
                        </span>
                      </div>
                      <div className="bulk-cat-card ok-tone">
                        <span className="bulk-cat-lbl">Sẽ tạo tài khoản mới</span>
                        <span className="bulk-cat-val" id="bulk-step4-valid">
                          {validRows.length}
                        </span>
                      </div>
                      <div className="bulk-cat-card warn-tone">
                        <span className="bulk-cat-lbl">Bỏ qua do có lỗi / trùng</span>
                        <span className="bulk-cat-val" id="bulk-step4-skip">
                          {errorCount}
                        </span>
                      </div>
                    </div>

                    <div className="confirm-target-card" id="bulk-step4-confirm-card">
                      <div className="confirm-target-row">
                        <span className="confirm-target-lbl">Vai trò mặc định sau khi nhập:</span>
                        <span className="confirm-target-val">
                          <span className="role-chip student">
                            Học sinh ({quotaConfig.studentDailyRequests} lượt AI/ngày)
                          </span>
                        </span>
                      </div>
                      <div className="confirm-target-row">
                        <span className="confirm-target-lbl">Trạng thái tài khoản mới:</span>
                        <span className="confirm-target-val">
                          <span className="role-chip pending-activation">Chờ kích hoạt</span>
                        </span>
                      </div>
                      <div className="confirm-target-row">
                        <span className="confirm-target-lbl">Trạng thái gửi email kích hoạt:</span>
                        <span className="confirm-target-val">
                          <span className="role-chip" id="bulk-step4-invite-chip">
                            Chưa gửi lời mời kích hoạt
                          </span>
                        </span>
                      </div>
                    </div>

                    <div className="confirm-policy-note info-tone">
                      <strong>Chính sách nhập an toàn:</strong> Hệ thống chỉ tạo mới các dòng hợp lệ. Các dòng lỗi hoặc trùng email được bỏ qua và có thể tải về tệp báo cáo lỗi để chỉnh sửa sau.
                    </div>

                    {bulkStep4Error && (
                      <div className="confirm-policy-note danger-tone" id="bulk-step4-error" role="alert">
                        {bulkStep4Error}
                      </div>
                    )}

                    <div className="bulk-modal-foot">
                      <button
                        type="button"
                        className="btn-confirm-cancel"
                        id="btn-bulk-step4-back"
                        onClick={() => {
                          setBulkFilter("all");
                          setBulkPreviewPage(1);
                          setBulkStep(3);
                        }}
                      >
                        ← Quay lại
                      </button>
                      <div style={{ display: "flex", alignItems: "center", gap: 6, flexWrap: "wrap" }}>
                        <button
                          type="button"
                          className="btn-confirm-cancel"
                          id="btn-bulk-cancel-all"
                          onClick={() => setBulkImportOpen(false)}
                        >
                          Hủy bỏ toàn bộ
                        </button>
                        {errorCount > 0 && (
                          <button
                            type="button"
                            className="btn-admin-sm"
                            id="btn-bulk-download-errors"
                            onClick={handleDownloadBulkErrorCsv}
                          >
                            Tải danh sách lỗi (.csv)
                          </button>
                        )}
                        <button
                          type="button"
                          className="btn-auth-primary"
                          id="btn-bulk-confirm-import"
                          disabled={validRows.length === 0 || bulkSubmitting}
                          onClick={async () => {
                            if (bulkSubmitting) return;
                            setBulkStep4Error("");
                            setBulkServerErrors([]);
                            setBulkSubmitting(true);
                            let createdCount = 0;
                            const createdIds: number[] = [];
                            const serverErrList: Array<{
                              rowNum: number;
                              rawName: string;
                              rawEmail: string;
                              rawSchool: string;
                              reason: string;
                            }> = [];
                            let failedOnServer = 0;
                            let unreachableCount = 0;
                            let lastServerErr = "";

                            try {
                              for (const row of validRows) {
                                try {
                                  const res = await fetch("/api/admin/users", {
                                    method: "POST",
                                    headers: { "Content-Type": "application/json" },
                                    credentials: "include",
                                    body: JSON.stringify({
                                      displayName: row.rawName.trim(),
                                      email: row.rawEmail.trim(),
                                      role: "student",
                                      school: row.rawSchool.trim(),
                                    }),
                                  });
                                  if (res.ok) {
                                    createdCount++;
                                    const createdBody = (await res.json().catch(() => ({}))) as {
                                      user?: { id?: number };
                                    };
                                    const cid = Number(createdBody?.user?.id);
                                    if (Number.isInteger(cid) && cid > 0) {
                                      createdIds.push(cid);
                                    }
                                  } else {
                                    failedOnServer++;
                                    lastServerErr = await extractServerError(
                                      res,
                                      `Máy chủ từ chối (HTTP ${res.status}).`,
                                    );
                                    serverErrList.push({
                                      rowNum: row.rowNum,
                                      rawName: row.rawName,
                                      rawEmail: row.rawEmail,
                                      rawSchool: row.rawSchool,
                                      reason: lastServerErr,
                                    });
                                  }
                                } catch {
                                  unreachableCount++;
                                  serverErrList.push({
                                    rowNum: row.rowNum,
                                    rawName: row.rawName,
                                    rawEmail: row.rawEmail,
                                    rawSchool: row.rawSchool,
                                    reason: "Không kết nối được tới máy chủ khi tạo tài khoản.",
                                  });
                                }
                              }
                              setBulkServerErrors(serverErrList);

                              if (createdCount === 0) {
                                if (unreachableCount === validRows.length) {
                                  setBulkStep4Error(
                                    "Không kết nối được tới máy chủ để nhập danh sách tài khoản. Chưa có tài khoản nào được tạo.",
                                  );
                                } else {
                                  setBulkStep4Error(
                                    lastServerErr ||
                                      "Không thể nhập danh sách tài khoản từ máy chủ. Không có tài khoản nào được tạo.",
                                  );
                                }
                                return;
                              }

                              const refreshed = await fetchAdminUsers();
                              const totalFailed = bulkRows.length - createdCount;
                              setBulkResult({
                                totalRecords: bulkRows.length,
                                createdCount,
                                errorCount: totalFailed,
                                operatedAt: new Date().toLocaleDateString("vi-VN"),
                                createdUserIds: createdIds,
                                inviteSummary: null,
                                inviteTone: "default",
                              });
                              setBulkStep("result");
                              if (failedOnServer > 0 || unreachableCount > 0) {
                                showToastMsg(
                                  `Đã tạo ${createdCount}/${validRows.length} tài khoản hợp lệ; ${failedOnServer + unreachableCount} dòng gửi lên máy chủ thất bại.`,
                                  "warning",
                                );
                              } else {
                                notifyAfterAdminRefresh(
                                  refreshed,
                                  `Đã nhập thành công ${createdCount}/${bulkRows.length} tài khoản Học sinh (Chờ kích hoạt).`,
                                  "success",
                                );
                              }
                            } finally {
                              setBulkSubmitting(false);
                            }
                          }}
                        >
                          {bulkSubmitting
                            ? "Đang gửi lên máy chủ..."
                            : `Xác nhận tạo ${validRows.length} tài khoản hợp lệ`}
                        </button>
                      </div>
                    </div>
                  </div>
                );
              })()}

            {bulkStep === "result" && bulkResult && (
              <div className="bulk-step-panel is-active" id="bulk-step-result">
                <div className="confirm-policy-note info-tone" id="bulk-import-result-banner">
                  <strong>Hoàn tất nhập danh sách tài khoản:</strong> Đã thêm{" "}
                  <strong>{bulkResult.createdCount}</strong> tài khoản Học sinh (trạng thái{" "}
                  <strong>Chờ kích hoạt</strong>) vào danh sách quản lý.
                </div>

                <div className="confirm-target-card" id="bulk-import-result-panel">
                  <div className="confirm-target-row">
                    <span className="confirm-target-lbl">Tổng bản ghi trong tệp:</span>
                    <span className="confirm-target-val" id="bulk-res-total">
                      {bulkResult.totalRecords} dòng
                    </span>
                  </div>
                  <div className="confirm-target-row">
                    <span className="confirm-target-lbl">Đã tạo thành công:</span>
                    <span className="confirm-target-val" id="bulk-res-created">
                      {bulkResult.createdCount} tài khoản (Học sinh · Chờ kích hoạt)
                    </span>
                  </div>
                  <div className="confirm-target-row">
                    <span className="confirm-target-lbl">Đã bỏ qua:</span>
                    <span className="confirm-target-val" id="bulk-res-skipped">
                      {bulkResult.errorCount} dòng
                    </span>
                  </div>
                  <div className="confirm-target-row">
                    <span className="confirm-target-lbl">Số dòng lỗi / trùng:</span>
                    <span className="confirm-target-val" id="bulk-res-errors">
                      {bulkResult.errorCount} dòng
                    </span>
                  </div>
                  <div className="confirm-target-row">
                    <span className="confirm-target-lbl">Thời điểm thực hiện:</span>
                    <span className="confirm-target-val" id="bulk-res-time">
                      {bulkResult.operatedAt}
                    </span>
                  </div>
                  <div className="confirm-target-row">
                    <span className="confirm-target-lbl">Người thực hiện:</span>
                    <span className="confirm-target-val" id="bulk-res-actor">
                      {user?.displayName || "Quản trị viên"}
                      {user?.email ? ` (${user.email})` : ""}
                    </span>
                  </div>
                  <div className="confirm-target-row">
                    <span className="confirm-target-lbl">Trạng thái gửi email:</span>
                    <span className="confirm-target-val">
                      <span
                        className={`role-chip${
                          bulkResult.inviteTone === "success"
                            ? " teacher"
                            : bulkResult.inviteTone === "warn"
                              ? " pending"
                              : bulkResult.inviteTone === "danger"
                                ? " locked"
                                : ""
                        }`}
                        id="bulk-res-invite-state"
                      >
                        {bulkResult.inviteSummary || "Chưa gửi lời mời kích hoạt"}
                      </span>
                    </span>
                  </div>
                </div>

                <div className="bulk-modal-foot">
                  <div style={{ display: "flex", alignItems: "center", gap: 6, flexWrap: "wrap" }}>
                    {bulkResult.errorCount > 0 && (
                      <button
                        type="button"
                        className="btn-admin-sm"
                        id="btn-bulk-res-download-errors"
                        onClick={handleDownloadBulkErrorCsv}
                      >
                        Tải danh sách dòng lỗi (.csv)
                      </button>
                    )}
                    {bulkResult.createdUserIds.length > 0 && (
                      <button
                        type="button"
                        className="btn-admin-sm"
                        id="btn-bulk-result-send-activation"
                        disabled={bulkInviteSending}
                        onClick={async () => {
                          if (bulkInviteSending || !bulkResult || bulkResult.createdUserIds.length === 0) return;
                          setBulkInviteSending(true);
                          try {
                            const ids = bulkResult.createdUserIds;
                            const MAX_INVITE_BATCH = 50;
                            let acc = 0;
                            let fail = 0;
                            let unavail = 0;
                            let elig = 0;
                            let lastMsg = "";
                            for (let start = 0; start < ids.length; start += MAX_INVITE_BATCH) {
                              const chunkIds = ids.slice(start, start + MAX_INVITE_BATCH);
                              const r = await fetch("/api/admin/users/bulk-activation", {
                                method: "POST",
                                headers: { "Content-Type": "application/json" },
                                credentials: "include",
                                body: JSON.stringify({ userIds: chunkIds }),
                              });
                              if (!r.ok) {
                                const errMsg = await extractServerError(
                                  r,
                                  "Không thể gửi lời mời kích hoạt cho nhóm tài khoản vừa nhập.",
                                );
                                setBulkResult((prev) =>
                                  prev
                                    ? {
                                        ...prev,
                                        inviteSummary: r.status === 503 ? "Kênh email chưa sẵn sàng" : "Gửi thất bại",
                                        inviteTone: "danger",
                                      }
                                    : prev,
                                );
                                showToastMsg(errMsg, "error");
                                return;
                              }
                              const body = (await r.json().catch(() => ({}))) as {
                                eligibleCount?: number;
                                acceptedCount?: number;
                                failedCount?: number;
                                throttledCount?: number;
                                unavailableCount?: number;
                                message?: string;
                              };
                              acc += Number(body.acceptedCount) || 0;
                              fail += Number(body.failedCount) || 0;
                              unavail += Number(body.unavailableCount) || 0;
                              elig += Number(body.eligibleCount) || chunkIds.length;
                              if (typeof body.message === "string" && body.message.trim()) {
                                lastMsg = body.message;
                              }
                            }
                            const refreshed = await fetchAdminUsers();
                            const toneKey: "success" | "warn" | "danger" =
                              acc > 0 && fail === 0 && unavail === 0
                                ? "success"
                                : acc === 0 && (fail > 0 || unavail > 0)
                                  ? "danger"
                                  : "warn";
                            const toastTone: ToastTone = toneKey === "warn" ? "warning" : toneKey === "danger" ? "error" : "success";
                            setBulkResult((prev) =>
                              prev
                                ? {
                                    ...prev,
                                    inviteSummary:
                                      acc > 0
                                        ? `Nhà cung cấp đã chấp nhận gửi (${acc}/${elig})`
                                        : "Gửi thất bại",
                                    inviteTone: toneKey,
                                  }
                                : prev,
                            );
                            notifyAfterAdminRefresh(
                              refreshed,
                              lastMsg && ids.length <= MAX_INVITE_BATCH
                                ? lastMsg
                                : `Nhà cung cấp email đã chấp nhận gửi lời mời kích hoạt (${acc}/${elig}).`,
                              toastTone,
                            );
                          } catch {
                            setBulkResult((prev) =>
                              prev ? { ...prev, inviteSummary: "Gửi thất bại", inviteTone: "danger" } : prev,
                            );
                            showToastMsg("Không kết nối được tới máy chủ để gửi lời mời kích hoạt.", "error");
                          } finally {
                            setBulkInviteSending(false);
                          }
                        }}
                      >
                        {bulkInviteSending
                          ? "Đang gửi lời mời..."
                          : `Gửi lời mời kích hoạt (${Math.min(50, bulkResult.createdUserIds.length)} tài khoản)`}
                      </button>
                    )}
                  </div>
                  <button
                    type="button"
                    className="btn-auth-primary"
                    id="btn-bulk-result-close"
                    onClick={() => setBulkImportOpen(false)}
                  >
                    Đóng và xem bảng Tài khoản
                  </button>
                </div>
              </div>
            )}
          </div>
        </div>
      </div>

      {/* Modal: Điều chỉnh hạn mức AI (#admin-quota-modal — Single & Bulk Frozen Snapshot) */}
      <div
        ref={quotaModalRef}
        className={`axo-modal-backdrop${quotaModalTargets && quotaModalTargets.length > 0 ? " open" : ""}`}
        id="admin-quota-modal"
        role="dialog"
        aria-modal="true"
        aria-hidden={!quotaModalTargets || quotaModalTargets.length === 0}
        aria-labelledby="admin-quota-modal-title"
        onClick={(e) => {
          if (e.target === e.currentTarget && !quotaSaving) {
            closeQuotaModal();
          }
        }}
      >
        <div className="axo-modal-dialog">
          {(() => {
            const targets = quotaModalTargets ?? [];
            const isBulkQuota = targets.length > 1;
            const firstUser = targets[0] ?? null;
            const uniqueRoles = Array.from(new Set(targets.map((u) => u.role)));
            const isMixedBulkRoles = isBulkQuota && uniqueRoles.length > 1;
            const singleRoleName =
              firstUser?.role === "admin"
                ? "Quản trị viên"
                : firstUser?.role === "teacher"
                  ? "Giáo viên"
                  : "Học sinh";
            const singleRoleDefault =
              firstUser?.role === "admin"
                ? 500
                : firstUser?.role === "teacher"
                  ? quotaConfig.teacherDailyRequests
                  : quotaConfig.studentDailyRequests;
            const initials = (firstUser?.name?.trim().charAt(0) || "U").toUpperCase();
            const inheritHintText = isMixedBulkRoles
              ? `Học sinh ${quotaConfig.studentDailyRequests} · Giáo viên ${quotaConfig.teacherDailyRequests} lượt/ngày`
              : `${singleRoleDefault} lượt/ngày (${singleRoleName})`;

            const handleResetQuotaToDefault = async () => {
              if (quotaSaving || targets.length === 0 || !firstUser) return;
              setQuotaInputErr("");
              setQuotaSaving(true);
              try {
                if (isBulkQuota) {
                  const userIds = targets.map((u) => Number(u.id));
                  const r = await fetch("/api/admin/users/bulk", {
                    method: "POST",
                    headers: { "Content-Type": "application/json" },
                    credentials: "include",
                    body: JSON.stringify({
                      action: "set_quota",
                      userIds,
                      resetToDefault: true,
                    }),
                  });
                  if (!r.ok) {
                    const errMsg = await extractServerError(
                      r,
                      "Không thể khôi phục hạn mức mặc định theo vai trò.",
                    );
                    setQuotaInputErr(errMsg);
                    return;
                  }
                  const body = (await r.json().catch(() => ({}))) as { message?: string };
                  setSelectedAccountIds([]);
                  const refreshed = await fetchAdminUsers();
                  closeQuotaModal();
                  notifyAfterAdminRefresh(
                    refreshed,
                    body.message ||
                      `Đã đưa ${targets.length} tài khoản về hạn mức mặc định theo vai trò.`,
                    "success",
                  );
                } else {
                  const r = await fetch(`/api/admin/users/${firstUser.id}`, {
                    method: "PATCH",
                    headers: { "Content-Type": "application/json" },
                    credentials: "include",
                    body: JSON.stringify({
                      customDailyLimit: null,
                      resetCustomDailyLimit: true,
                    }),
                  });
                  if (!r.ok) {
                    const errMsg = await extractServerError(
                      r,
                      "Không thể đưa hạn mức về mặc định vai trò.",
                    );
                    setQuotaInputErr(errMsg);
                    return;
                  }
                  const refreshed = await fetchAdminUsers();
                  closeQuotaModal();
                  notifyAfterAdminRefresh(
                    refreshed,
                    `Đã đưa tài khoản ${firstUser.name} về hạn mức mặc định theo vai trò.`,
                    "success",
                  );
                }
              } catch {
                setQuotaInputErr("Không kết nối được máy chủ để đặt lại hạn mức.");
              } finally {
                setQuotaSaving(false);
              }
            };

            const handleSaveQuota = async () => {
              if (quotaSaving || targets.length === 0 || !firstUser) return;
              setQuotaInputErr("");

              const parsed = Number(quotaInputVal);
              if (!Number.isFinite(parsed) || !Number.isInteger(parsed) || parsed < 1 || parsed > 500) {
                setQuotaInputErr("Vui lòng nhập số nguyên hợp lệ từ 1 đến 500 lượt/ngày.");
                return;
              }
              let nextBonus: number | undefined;
              if (!isBulkQuota) {
                const parsedBonus = Number(quotaBonusVal.trim() === "" ? "0" : quotaBonusVal);
                if (
                  !Number.isFinite(parsedBonus) ||
                  !Number.isInteger(parsedBonus) ||
                  parsedBonus < 0 ||
                  parsedBonus > 200
                ) {
                  setQuotaInputErr("Lượt bổ sung hôm nay phải là số nguyên từ 0 đến 200.");
                  return;
                }
                nextBonus = parsedBonus;
              }
              const nextLim = parsed;
              setQuotaSaving(true);
              try {
                if (isBulkQuota) {
                  const userIds = targets.map((u) => Number(u.id));
                  const r = await fetch("/api/admin/users/bulk", {
                    method: "POST",
                    headers: { "Content-Type": "application/json" },
                    credentials: "include",
                    body: JSON.stringify({
                      action: "set_quota",
                      userIds,
                      dailyLimit: nextLim,
                    }),
                  });
                  if (!r.ok) {
                    const errMsg = await extractServerError(
                      r,
                      "Không thể cập nhật hạn mức hàng loạt.",
                    );
                    setQuotaInputErr(errMsg);
                    return;
                  }
                  const body = (await r.json().catch(() => ({}))) as { message?: string };
                  setSelectedAccountIds([]);
                  const refreshed = await fetchAdminUsers();
                  closeQuotaModal();
                  notifyAfterAdminRefresh(
                    refreshed,
                    body.message ||
                      `Đã cập nhật hạn mức ${nextLim} lượt/ngày cho ${targets.length} tài khoản.`,
                    "success",
                  );
                } else {
                  const patchPayload: Record<string, number> = { dailyLimit: nextLim };
                  if (nextBonus !== undefined) {
                    patchPayload.bonusQuotaToday = nextBonus;
                  }
                  const r = await fetch(`/api/admin/users/${firstUser.id}`, {
                    method: "PATCH",
                    headers: { "Content-Type": "application/json" },
                    credentials: "include",
                    body: JSON.stringify(patchPayload),
                  });
                  if (!r.ok) {
                    const errMsg = await extractServerError(
                      r,
                      "Không thể lưu hạn mức cá nhân.",
                    );
                    setQuotaInputErr(errMsg);
                    return;
                  }
                  const refreshed = await fetchAdminUsers();
                  closeQuotaModal();
                  const bonusSuffix =
                    nextBonus && nextBonus > 0 ? ` (+${nextBonus} lượt bổ sung hôm nay)` : "";
                  notifyAfterAdminRefresh(
                    refreshed,
                    `Đã lưu hạn mức ${nextLim} lượt/ngày${bonusSuffix} cho ${firstUser.name} (${firstUser.email}).`,
                    "success",
                  );
                }
              } catch {
                setQuotaInputErr("Không kết nối được máy chủ để lưu hạn mức.");
              } finally {
                setQuotaSaving(false);
              }
            };

            return (
              <>
                <div className="axo-modal-head">
                  <span className="axo-modal-title" id="admin-quota-modal-title">
                    {isBulkQuota
                      ? `Điều chỉnh hạn mức (${targets.length} tài khoản)`
                      : "Điều chỉnh hạn mức"}
                  </span>
                  <button
                    type="button"
                    className="context-close-icon-btn"
                    id="btn-close-admin-quota-modal"
                    aria-label="Đóng điều chỉnh hạn mức"
                    disabled={quotaSaving}
                    onClick={closeQuotaModal}
                  >
                    <svg viewBox="0 0 24 24" aria-hidden="true">
                      <line x1="18" y1="6" x2="6" y2="18" />
                      <line x1="6" y1="6" x2="18" y2="18" />
                    </svg>
                  </button>
                </div>
                <div className="axo-modal-body" id="admin-quota-modal-body">
                  {firstUser && (
                    <>
                      {isBulkQuota ? (
                        <div id="quota-modal-target-card">
                          <ul
                            className="confirm-target-list"
                            aria-label="Danh sách tài khoản điều chỉnh hạn mức"
                          >
                            {targets.slice(0, 5).map((u) => (
                              <li key={u.id} className="confirm-target-item">
                                <span className="confirm-target-item-name">{u.name}</span>
                                <span className="confirm-target-item-email">
                                  {u.email} · {u.dailyLimit} lượt/ngày
                                </span>
                              </li>
                            ))}
                            {targets.length > 5 && (
                              <li className="confirm-target-item">
                                <span className="confirm-target-item-email">
                                  và {targets.length - 5} tài khoản khác
                                </span>
                              </li>
                            )}
                          </ul>
                        </div>
                      ) : (
                        <>
                          <div className="quota-identity-row" id="quota-modal-target-card">
                            <span
                              className={`quota-identity-avatar is-${firstUser.role}`}
                              aria-hidden="true"
                            >
                              {initials}
                            </span>
                            <div className="quota-identity-meta">
                              <span className="quota-identity-name">{firstUser.name}</span>
                              <span className="quota-identity-sub">
                                {firstUser.email} · {singleRoleName}
                              </span>
                            </div>
                          </div>
                          <div className="quota-metrics-grid">
                            <div className="quota-metric-cell">
                              <span className="quota-metric-lbl">Mặc định theo vai trò</span>
                              <span className="quota-metric-val">
                                {singleRoleDefault} lượt/ngày
                              </span>
                            </div>
                            <div className="quota-metric-cell">
                              <span className="quota-metric-lbl">Đã dùng hôm nay</span>
                              <span className="quota-metric-val">
                                {firstUser.usedToday} / {firstUser.dailyLimit} lượt
                              </span>
                            </div>
                          </div>
                        </>
                      )}

                      <div className="quota-modal-input-block">
                        <label className="auth-label" htmlFor="inp-modal-user-daily-limit">
                          Hạn mức riêng (lượt/ngày)
                        </label>
                        <div className="quota-modal-input-row">
                          <input
                            type="number"
                            id="inp-modal-user-daily-limit"
                            className={`quota-num-input${quotaInputErr ? " is-invalid" : ""}`}
                            min={1}
                            max={500}
                            disabled={quotaSaving}
                            placeholder="Nhập số lượt/ngày"
                            value={quotaInputVal}
                            onChange={(e) => {
                              setQuotaInputVal(e.target.value);
                              if (quotaInputErr) setQuotaInputErr("");
                            }}
                          />
                          <button
                            type="button"
                            className="btn-admin-sm"
                            id="btn-modal-user-bump-10"
                            disabled={quotaSaving}
                            onClick={() => {
                              setQuotaInputErr("");
                              setQuotaInputVal((prev) => {
                                const base = Number(prev);
                                const safeBase = Number.isFinite(base) && base > 0 ? Math.round(base) : firstUser.dailyLimit || singleRoleDefault;
                                return String(Math.min(500, safeBase + 10));
                              });
                            }}
                          >
                            +10 lượt/ngày
                          </button>
                          <button
                            type="button"
                            className="btn-admin-sm"
                            id="btn-modal-reset-user-quota"
                            disabled={quotaSaving}
                            onClick={() => void handleResetQuotaToDefault()}
                          >
                            Dùng mặc định vai trò
                          </button>
                        </div>
                        <p className="quota-helper-text">
                          Giá trị hợp lệ từ 1 đến 500 lượt. Mặc định: {inheritHintText}.
                        </p>
                        {!isBulkQuota && (
                          <div className="quota-bonus-row">
                            <label className="auth-label" htmlFor="inp-modal-user-bonus-quota">
                              Lượt bổ sung hôm nay (+bonus)
                            </label>
                            <div className="quota-modal-input-row">
                              <input
                                type="number"
                                id="inp-modal-user-bonus-quota"
                                className="quota-num-input"
                                min={0}
                                max={200}
                                disabled={quotaSaving}
                                value={quotaBonusVal}
                                onChange={(e) => {
                                  setQuotaBonusVal(e.target.value);
                                  if (quotaInputErr) setQuotaInputErr("");
                                }}
                              />
                              <span className="settings-unit-lbl">
                                lượt thêm trong ngày hôm nay (0–200)
                              </span>
                            </div>
                          </div>
                        )}
                        {quotaInputErr && (
                          <div className="field-inline-error visible" role="alert">
                            {quotaInputErr}
                          </div>
                        )}
                      </div>
                    </>
                  )}
                </div>
                <div className="axo-modal-footer">
                  <button
                    type="button"
                    className="btn-confirm-cancel"
                    id="btn-modal-cancel-user-quota"
                    disabled={quotaSaving}
                    onClick={closeQuotaModal}
                  >
                    Hủy
                  </button>
                  <button
                    type="button"
                    className="btn-auth-primary"
                    id="btn-modal-save-user-quota"
                    disabled={quotaSaving}
                    onClick={() => void handleSaveQuota()}
                  >
                    {quotaSaving
                      ? "Đang lưu..."
                      : isBulkQuota
                        ? `Áp dụng cho ${targets.length} tài khoản`
                        : "Lưu hạn mức"}
                  </button>
                </div>
              </>
            );
          })()}
        </div>
      </div>

      {/* Modal: Cài đặt hệ thống Admin (#admin-system-settings-modal) */}
      <div
        ref={sysSettingsModalRef}
        className={`axo-modal-backdrop${sysSettingsOpen ? " open" : ""}`}
        id="admin-system-settings-modal"
        role="dialog"
        aria-modal="true"
        aria-hidden={!sysSettingsOpen}
        aria-labelledby="admin-system-settings-title"
        onClick={(e) => {
          if (e.target === e.currentTarget) attemptCloseSysSettings();
        }}
      >
        <div className="axo-modal-dialog sys-settings-dialog">
          <div className="axo-modal-head sys-settings-modal-head">
            <div className="sys-settings-head-titles">
              <span className="axo-modal-title" id="admin-system-settings-title">
                Cài đặt hệ thống
              </span>
              <p className="sys-settings-modal-subtitle" id="admin-system-settings-subtitle">
                {`Quản lý cấu hình vận hành ${BRAND_NAME}`}
              </p>
            </div>
            <button
              type="button"
              className="context-close-icon-btn"
              id="btn-close-system-settings-modal"
              aria-label="Đóng cài đặt hệ thống"
              title="Đóng (Esc)"
              onClick={attemptCloseSysSettings}
            >
              <svg viewBox="0 0 24 24" aria-hidden="true">
                <line x1="18" y1="6" x2="6" y2="18" />
                <line x1="6" y1="6" x2="18" y2="18" />
              </svg>
            </button>
          </div>

          <div className="sys-settings-modal-body-layout">
            <nav
              className="sys-settings-modal-nav"
              id="admin-settings-modal-nav"
              role="tablist"
              aria-label="Danh mục cài đặt hệ thống"
              onKeyDown={(e) => {
                if (
                  e.key === "ArrowUp" ||
                  e.key === "ArrowDown" ||
                  e.key === "ArrowLeft" ||
                  e.key === "ArrowRight"
                ) {
                  e.preventDefault();
                  const next = sysSettingsTab === "quotas" ? "service" : "quotas";
                  setSysSettingsTab(next);
                  const id = next === "quotas" ? "tab-btn-sys-quotas" : "tab-btn-sys-service";
                  requestAnimationFrame(() => document.getElementById(id)?.focus());
                } else if (e.key === "Home") {
                  e.preventDefault();
                  setSysSettingsTab("quotas");
                  requestAnimationFrame(() => document.getElementById("tab-btn-sys-quotas")?.focus());
                } else if (e.key === "End") {
                  e.preventDefault();
                  setSysSettingsTab("service");
                  requestAnimationFrame(() => document.getElementById("tab-btn-sys-service")?.focus());
                }
              }}
            >
              <button
                type="button"
                role="tab"
                className={`sys-settings-nav-btn${sysSettingsTab === "quotas" ? " is-active" : ""}`}
                id="tab-btn-sys-quotas"
                data-settings-nav="quotas"
                tabIndex={sysSettingsTab === "quotas" ? 0 : -1}
                aria-selected={sysSettingsTab === "quotas"}
                aria-controls="settings-panel-quotas"
                onClick={() => setSysSettingsTab("quotas")}
              >
                <svg viewBox="0 0 24 24" aria-hidden="true">
                  <line x1="4" y1="21" x2="4" y2="14" />
                  <line x1="4" y1="10" x2="4" y2="3" />
                  <line x1="12" y1="21" x2="12" y2="12" />
                  <line x1="12" y1="8" x2="12" y2="3" />
                  <line x1="20" y1="21" x2="20" y2="16" />
                  <line x1="20" y1="12" x2="20" y2="3" />
                  <line x1="1" y1="14" x2="7" y2="14" />
                  <line x1="9" y1="8" x2="15" y2="8" />
                  <line x1="17" y1="16" x2="23" y2="16" />
                </svg>
                <span>Hạn mức sử dụng</span>
              </button>
              <button
                type="button"
                role="tab"
                className={`sys-settings-nav-btn${sysSettingsTab === "service" ? " is-active" : ""}`}
                id="tab-btn-sys-service"
                data-settings-nav="service"
                tabIndex={sysSettingsTab === "service" ? 0 : -1}
                aria-selected={sysSettingsTab === "service"}
                aria-controls="settings-panel-service"
                onClick={() => setSysSettingsTab("service")}
              >
                <svg viewBox="0 0 24 24" aria-hidden="true">
                  <rect x="2" y="3" width="20" height="14" rx="2" />
                  <line x1="8" y1="21" x2="16" y2="21" />
                  <line x1="12" y1="17" x2="12" y2="21" />
                </svg>
                <span>Trạng thái dịch vụ</span>
              </button>
            </nav>

            <div className="sys-settings-modal-content" id="admin-settings-main-mount">
              <div className="admin-page-head-group" id="admin-settings-page-head-group">
                <h2 className="admin-content-page-title" id="admin-settings-page-title">
                  {sysSettingsTab === "quotas" ? "Hạn mức sử dụng" : "Trạng thái dịch vụ"}
                </h2>
                <p className="admin-page-intro" id="admin-settings-page-intro">
                  {sysSettingsTab === "quotas"
                    ? "Thiết lập giới hạn số lượt phân tích đề bài mặc định mỗi ngày cho Học sinh và Giáo viên."
                    : "Trạng thái cấu hình và vận hành hiện tại của kiến trúc Hybrid, mô hình cục bộ và dịch vụ nền (chỉ đọc)."}
                </p>
              </div>

              <div className="settings-workspace-wrap" id="admin-settings-workspace">
                {sysSettingsTab === "quotas" ? (
                  <section
                    className="settings-clean-card"
                    id="settings-panel-quotas"
                    role="tabpanel"
                    aria-labelledby="tab-btn-sys-quotas"
                  >
                    <div>
                      <div className="settings-block-title">
                        Hạn mức mặc định theo vai trò
                      </div>
                      <div className="settings-block-sub">
                        Áp dụng trực tiếp khi kiểm tra hạn mức phân tích hằng ngày trên máy chủ.
                      </div>
                    </div>

                    {isInitialLoading && (
                      <div className="admin-load-error-banner is-loading" id="settings-quota-loading" role="status" aria-live="polite">
                        <div className="admin-load-error-copy">
                          <strong>Đang tải cấu hình hạn mức từ máy chủ...</strong>
                          <span>Các trường thiết lập tạm khóa cho tới khi nhận được cấu hình thật.</span>
                        </div>
                      </div>
                    )}

                    {showLoadErrPlaceholder && (() => {
                      const quotaErrTitle = "Không tải được cấu hình hạn mức từ máy chủ.";
                      const normQuota = (s: string) =>
                        s.trim().replace(/[.。!！]+$/u, "").toLocaleLowerCase("vi-VN");
                      const quotaErrDetail =
                        overviewError && normQuota(overviewError) !== normQuota(quotaErrTitle)
                          ? overviewError
                          : "Các trường thiết lập tạm khóa cho tới khi kết nối lại với máy chủ.";
                      return (
                        <div className="admin-load-error-banner" id="settings-quota-load-error" role="alert">
                          <div className="admin-load-error-copy">
                            <strong>{quotaErrTitle}</strong>
                            <span>{quotaErrDetail}</span>
                          </div>
                          <button
                            type="button"
                            className="btn-admin-sm"
                            id="btn-settings-retry-overview"
                            disabled={overviewLoading}
                            onClick={() => void fetchAdminUsers()}
                          >
                            {overviewLoading ? "Đang thử lại..." : "Thử lại"}
                          </button>
                        </div>
                      );
                    })()}

                    <table
                      className="settings-compare-table"
                      id="settings-quota-compare-table"
                      aria-label="Bảng thiết lập hạn mức sử dụng theo vai trò"
                    >
                      <colgroup>
                        <col className="col-metric" />
                        <col className="col-student" />
                        <col className="col-teacher" />
                      </colgroup>
                      <thead>
                        <tr>
                          <th scope="col">Thông số</th>
                          <th scope="col">Học sinh</th>
                          <th scope="col">Giáo viên</th>
                        </tr>
                      </thead>
                      <tbody>
                        <tr>
                          <td>
                            <div className="settings-metric-name">
                              <span>Số lượt phân tích / ngày</span>
                            </div>
                            <div className="settings-metric-hint">
                              Áp dụng cho tài khoản dùng hạn mức mặc định của vai trò
                            </div>
                          </td>
                          <td data-role-col="Học sinh">
                            <div className="settings-input-unit-wrap">
                              <input
                                type="number"
                                id="inp-q-student-req"
                                aria-label="Số lượt phân tích mỗi ngày cho Học sinh"
                                className="quota-num-input"
                                min={1}
                                max={100}
                                disabled={dataUnavailable}
                                value={
                                  dataUnavailable
                                    ? ""
                                    : (numDrafts.studentDailyRequests ?? String(quotaDraft.studentDailyRequests))
                                }
                                placeholder={dataUnavailable ? "—" : undefined}
                                onChange={(e) => {
                                  const raw = e.target.value;
                                  setNumDrafts((prev) => ({ ...prev, studentDailyRequests: raw }));
                                  const parsed = Number(raw);
                                  if (raw.trim() !== "" && Number.isFinite(parsed) && parsed > 0) {
                                    setQuotaDraft((prev) => ({
                                      ...prev,
                                      studentDailyRequests: Math.max(1, Math.min(100, Math.round(parsed))),
                                    }));
                                  }
                                }}
                                onBlur={() => {
                                  setNumDrafts((prev) => ({ ...prev, studentDailyRequests: undefined }));
                                }}
                              />
                              <span className="settings-unit-lbl">lượt/ngày</span>
                            </div>
                          </td>
                          <td data-role-col="Giáo viên">
                            <div className="settings-input-unit-wrap">
                              <input
                                type="number"
                                id="inp-q-teacher-req"
                                aria-label="Số lượt phân tích mỗi ngày cho Giáo viên"
                                className="quota-num-input"
                                min={5}
                                max={500}
                                disabled={dataUnavailable}
                                value={
                                  dataUnavailable
                                    ? ""
                                    : (numDrafts.teacherDailyRequests ?? String(quotaDraft.teacherDailyRequests))
                                }
                                placeholder={dataUnavailable ? "—" : undefined}
                                onChange={(e) => {
                                  const raw = e.target.value;
                                  setNumDrafts((prev) => ({ ...prev, teacherDailyRequests: raw }));
                                  const parsed = Number(raw);
                                  if (raw.trim() !== "" && Number.isFinite(parsed) && parsed > 0) {
                                    setQuotaDraft((prev) => ({
                                      ...prev,
                                      teacherDailyRequests: Math.max(5, Math.min(500, Math.round(parsed))),
                                    }));
                                  }
                                }}
                                onBlur={() => {
                                  setNumDrafts((prev) => ({ ...prev, teacherDailyRequests: undefined }));
                                }}
                              />
                              <span className="settings-unit-lbl">lượt/ngày</span>
                            </div>
                          </td>
                        </tr>
                      </tbody>
                    </table>

                    <p className="settings-quota-note">
                      Tài khoản đã được cấp hạn mức riêng giữ nguyên giá trị cá nhân cho tới khi đặt lại về mặc định vai trò tại trang <strong>Tài khoản</strong>.
                    </p>

                    <div className="settings-access-controls" id="settings-access-controls">
                      <div className="settings-access-row">
                        <div className="settings-metric-name">
                          <label htmlFor="inp-q-guest-trial">Lượt dùng thử khách chưa đăng nhập</label>
                          <div className="settings-metric-hint">
                            Giới hạn số lần phân tích thử trước khi yêu cầu đăng nhập (0–20).
                          </div>
                        </div>
                        <div className="settings-input-unit-wrap">
                          <input
                            type="number"
                            id="inp-q-guest-trial"
                            className="quota-num-input"
                            min={0}
                            max={20}
                            disabled={dataUnavailable}
                            value={
                              dataUnavailable
                                ? ""
                                : (numDrafts.guestTrialLimit ?? String(quotaDraft.guestTrialLimit))
                            }
                            placeholder={dataUnavailable ? "—" : undefined}
                            onChange={(e) => {
                              const raw = e.target.value;
                              setNumDrafts((prev) => ({ ...prev, guestTrialLimit: raw }));
                              const parsed = Number(raw);
                              if (raw.trim() !== "" && Number.isFinite(parsed) && parsed >= 0) {
                                setQuotaDraft((prev) => ({
                                  ...prev,
                                  guestTrialLimit: Math.max(0, Math.min(20, Math.round(parsed))),
                                }));
                              }
                            }}
                            onBlur={() => {
                              setNumDrafts((prev) => ({ ...prev, guestTrialLimit: undefined }));
                            }}
                          />
                          <span className="settings-unit-lbl">lượt/khách</span>
                        </div>
                      </div>

                      <label className="settings-toggle-row" htmlFor="chk-allow-registrations">
                        <span>
                          <span className="settings-metric-name">Cho phép đăng ký tài khoản mới</span>
                          <span className="settings-metric-hint">
                            Khi tắt, cổng đăng ký công khai sẽ tạm đóng (Quản trị viên vẫn tạo thủ công được).
                          </span>
                        </span>
                        <input
                          type="checkbox"
                          id="chk-allow-registrations"
                          disabled={dataUnavailable}
                          checked={dataUnavailable ? false : quotaDraft.allowNewRegistrations}
                          onChange={(e) =>
                            setQuotaDraft((prev) => ({
                              ...prev,
                              allowNewRegistrations: e.target.checked,
                            }))
                          }
                        />
                      </label>

                      <label className="settings-toggle-row" htmlFor="chk-maintenance-mode">
                        <span>
                          <span className="settings-metric-name">Chế độ bảo trì hệ thống</span>
                          <span className="settings-metric-hint">
                            Tạm dừng đăng nhập và phân tích đối với người dùng thường; Quản trị viên vẫn truy cập được.
                          </span>
                        </span>
                        <input
                          type="checkbox"
                          id="chk-maintenance-mode"
                          disabled={dataUnavailable}
                          checked={dataUnavailable ? false : quotaDraft.maintenanceMode}
                          onChange={(e) =>
                            setQuotaDraft((prev) => ({
                              ...prev,
                              maintenanceMode: e.target.checked,
                            }))
                          }
                        />
                      </label>
                    </div>
                  </section>
                ) : (
                  (() => {
                    const rt = overviewStats.runtimeDiagnostics;
                    const hybridMode = rt?.hybridRouteMode ?? null;
                    const isLocalOnly = Boolean(rt?.localOnlyMode);
                    const extConfigured =
                      rt?.externalAiConfigured ?? overviewStats.aiServiceConfigured;
                    const liveAllowed = rt?.allowLiveAi ?? overviewStats.allowLiveAi;
                    const extModel = rt?.externalAiModel ?? overviewStats.configuredModelId;
                    const extProvider = rt?.externalAiProvider ?? "Dịch vụ AI ngoài";
                    const modeTitle = isLocalOnly
                      ? "Chỉ cục bộ (Local-only)"
                      : hybridMode === "staging-replay"
                        ? "Hybrid · Replay nội bộ"
                        : hybridMode === "live"
                          ? liveAllowed === false
                            ? "Hybrid · Live (AI ngoài đang tắt)"
                            : "Hybrid · Live"
                          : hybridMode || "Chưa xác định";
                    const modeChipCls = isLocalOnly
                      ? "teacher"
                      : hybridMode === "live" && liveAllowed !== false
                        ? "student"
                        : hybridMode
                          ? "pending"
                          : "neutral";
                    const modeChipLabel = isLocalOnly
                      ? "Đang chạy cục bộ"
                      : hybridMode === "staging-replay"
                        ? "Chế độ kiểm thử"
                        : hybridMode === "live"
                          ? liveAllowed === false
                            ? "Tạm khóa AI ngoài"
                            : "Hoạt động"
                          : "Chưa xác định";

                    const slmLoaded =
                      typeof rt?.localSlmLoaded === "boolean"
                        ? rt.localSlmLoaded
                        : overviewStats.localSlmReady === true;
                    const slmProvisioned =
                      typeof rt?.localSlmProvisioned === "boolean"
                        ? rt.localSlmProvisioned
                        : overviewStats.localSlmReady === true;
                    const slmChipCls = slmLoaded
                      ? "teacher"
                      : slmProvisioned
                        ? "student"
                        : "neutral";
                    const slmChipLabel = slmLoaded
                      ? "Đã nạp vào bộ nhớ"
                      : slmProvisioned
                        ? "Đã cấu hình (chưa nạp)"
                        : rt
                          ? "Chưa cấu hình"
                          : overviewStats.localSlmReady === false
                            ? "Chưa nạp mô hình"
                            : "Chưa xác định";

                    const engineReady = Boolean(rt?.engineVersion);
                    const extChipCls = isLocalOnly
                      ? "neutral"
                      : extConfigured === true && liveAllowed !== false
                        ? "student"
                        : liveAllowed === false
                          ? "pending"
                          : "neutral";
                    const extChipLabel = isLocalOnly
                      ? "Không dùng (Local-only)"
                      : liveAllowed === false
                        ? extConfigured === true
                          ? "Đang tắt"
                          : "Đang tắt · Chưa cấu hình"
                        : extConfigured === true
                          ? "Đã cấu hình"
                          : extConfigured === false
                            ? "Chưa cấu hình"
                            : "Chưa xác định";

                    return (
                      <section
                        className="settings-clean-card"
                        id="settings-panel-service"
                        role="tabpanel"
                        aria-labelledby="tab-btn-sys-service"
                      >
                        <div className="service-info-list" aria-label="Trạng thái từng thành phần hệ thống">
                          <div className="service-info-row" data-service-row="mode">
                            <div className="service-info-head">
                              <span className="service-info-lbl">Chế độ xử lý hiện tại</span>
                              <span className="service-info-meta">
                                {dataUnavailable
                                  ? loadMeta.unavailableShortLabel
                                  : `${modeTitle}${rt?.extractionBackend ? ` · Backend trích xuất: ${rt.extractionBackend}` : ""}`}
                              </span>
                            </div>
                            <span className={`role-chip ${dataUnavailable ? "neutral" : modeChipCls}`}>
                              {isInitialLoading
                                ? "Đang tải..."
                                : showLoadErrPlaceholder
                                  ? "Chưa xác định"
                                  : modeChipLabel}
                            </span>
                          </div>

                          <div className="service-info-row" data-service-row="local-parser">
                            <div className="service-info-head">
                              <span className="service-info-lbl">Bộ phân tích cục bộ (Local Parser)</span>
                              <span className="service-info-meta">
                                {dataUnavailable
                                  ? loadMeta.unavailableShortLabel
                                  : rt?.localParserVersion
                                    ? `Tích hợp cục bộ · ${rt.localParserVersion}`
                                    : "Phân tích tất định cấu trúc câu đề hình học"}
                              </span>
                            </div>
                            <span className={`role-chip ${dataUnavailable ? "neutral" : rt?.localParserAvailable ? "teacher" : "neutral"}`}>
                              {isInitialLoading
                                ? "Đang tải..."
                                : showLoadErrPlaceholder
                                  ? "Chưa xác định"
                                  : rt?.localParserAvailable
                                    ? "Có sẵn mô-đun"
                                    : "Chưa xác định"}
                            </span>
                          </div>

                          <div className="service-info-row" data-service-row="local-slm">
                            <div className="service-info-head">
                              <span className="service-info-lbl">Mô hình ngôn ngữ cục bộ (Local SLM)</span>
                              <span className="service-info-meta">
                                {dataUnavailable
                                  ? loadMeta.unavailableShortLabel
                                  : slmProvisioned && rt?.localSlmModel
                                    ? `Mô hình trên máy chủ: ${rt.localSlmModel}`
                                    : rt || overviewStats.localSlmReady === false
                                      ? "Chưa cài đặt trọng số mô hình cục bộ trên máy chủ"
                                      : "Chưa có dữ liệu trạng thái mô hình từ máy chủ"}
                              </span>
                            </div>
                            <span className={`role-chip ${dataUnavailable ? "neutral" : slmChipCls}`}>
                              {isInitialLoading
                                ? "Đang tải..."
                                : showLoadErrPlaceholder
                                  ? "Chưa xác định"
                                  : slmChipLabel}
                            </span>
                          </div>

                          <div className="service-info-row" data-service-row="geometry-engine">
                            <div className="service-info-head">
                              <span className="service-info-lbl">Bộ xử lý hình học (Geometry Engine)</span>
                              <span className="service-info-meta">
                                {dataUnavailable
                                  ? loadMeta.unavailableShortLabel
                                  : engineReady
                                    ? `Tích hợp cục bộ · ${rt?.engineVersion}${rt?.plannerVersion ? ` · ${rt.plannerVersion}` : ""}${rt?.registryVersion ? ` · ${rt.registryVersion}` : ""}`
                                    : "Nhân dựng hình chính xác và kiểm định tất định"}
                              </span>
                            </div>
                            <span className={`role-chip ${dataUnavailable ? "neutral" : engineReady ? "teacher" : "neutral"}`}>
                              {isInitialLoading
                                ? "Đang tải..."
                                : showLoadErrPlaceholder
                                  ? "Chưa xác định"
                                  : engineReady
                                    ? "Có sẵn mô-đun"
                                    : "Chưa xác định"}
                            </span>
                          </div>

                          <div className="service-info-row" data-service-row="external-ai">
                            <div className="service-info-head">
                              <span className="service-info-lbl">Dịch vụ AI bên ngoài</span>
                              <span className="service-info-meta">
                                {dataUnavailable
                                  ? loadMeta.unavailableShortLabel
                                  : isLocalOnly
                                    ? "Đã gỡ khỏi runtime — hệ thống vận hành hoàn toàn cục bộ trên máy chủ"
                                    : `${extProvider}${extModel ? ` · Model: ${extModel}` : " · Chưa cấu hình tên model"}`}
                              </span>
                            </div>
                            <span className={`role-chip ${dataUnavailable ? "neutral" : extChipCls}`}>
                              {isInitialLoading
                                ? "Đang tải..."
                                : showLoadErrPlaceholder
                                  ? "Chưa xác định"
                                  : extChipLabel}
                            </span>
                          </div>

                          <div className="service-info-row" data-service-row="database">
                            <div className="service-info-head">
                              <span className="service-info-lbl">Cơ sở dữ liệu</span>
                              <span className="service-info-meta">
                                {dataUnavailable
                                  ? loadMeta.unavailableShortLabel
                                  : (
                                    <>
                                      {overviewStats.databaseDialect === "postgresql"
                                        ? "PostgreSQL"
                                        : overviewStats.databaseDialect === "sqlite"
                                          ? "SQLite"
                                          : overviewStats.databaseDialect || "Chưa xác định"}
                                      {typeof overviewStats.dbLatencyMs === "number"
                                        ? ` · Probe SELECT 1: ${overviewStats.dbLatencyMs} ms`
                                        : ""}
                                      {overviewStats.alembicRevision
                                        ? ` · Revision ${overviewStats.alembicRevision}`
                                        : ""}
                                      {overviewStats.dbPool
                                        ? ` · Pool ${overviewStats.dbPool.checkedOut}/${overviewStats.dbPool.size}`
                                        : ""}
                                    </>
                                  )}
                              </span>
                            </div>
                            <span
                              className={`role-chip ${
                                dataUnavailable
                                  ? "neutral"
                                  : overviewStats.dbConnected === true
                                    ? "teacher"
                                    : overviewStats.dbConnected === false
                                      ? "locked"
                                      : "neutral"
                              }`}
                            >
                              {isInitialLoading
                                ? "Đang tải..."
                                : showLoadErrPlaceholder
                                  ? "Chưa xác định"
                                  : overviewStats.dbConnected === true
                                    ? "Đã kết nối"
                                    : overviewStats.dbConnected === false
                                      ? "Mất kết nối"
                                      : "Chưa xác định"}
                            </span>
                          </div>

                          <div className="service-info-row" data-service-row="email">
                            <div className="service-info-head">
                              <span className="service-info-lbl">
                                Email giao dịch (
                                {overviewStats.emailReadiness?.provider === "smtp"
                                  ? "SMTP"
                                  : overviewStats.emailReadiness?.provider === "test"
                                    ? "Test Transport"
                                    : "Resend"}
                                )
                              </span>
                              <span className="service-info-meta">
                                {dataUnavailable
                                  ? loadMeta.unavailableShortLabel
                                  : (
                                    <>
                                      {overviewStats.emailReadiness?.senderDomain
                                        ? `Tên miền: ${overviewStats.emailReadiness.senderDomain}`
                                        : "Quản lý qua biến môi trường máy chủ"}
                                      {(overviewStats.emailDiagnostics?.publicAppUrl ??
                                        overviewStats.emailReadiness?.publicAppUrl)
                                        ? ` · App URL: ${overviewStats.emailDiagnostics?.publicAppUrl ?? overviewStats.emailReadiness?.publicAppUrl}`
                                        : ""}
                                      {overviewStats.emailReadiness?.issues?.length
                                        ? ` · Lỗi: ${overviewStats.emailReadiness.issues.join(", ")}`
                                        : ""}
                                      {(overviewStats.emailDiagnostics?.warnings?.length ??
                                        overviewStats.emailReadiness?.warnings?.length)
                                        ? ` · Cảnh báo: ${(overviewStats.emailDiagnostics?.warnings ?? overviewStats.emailReadiness?.warnings ?? []).join(", ")}`
                                        : ""}
                                    </>
                                  )}
                              </span>
                            </div>
                            <span
                              className={`role-chip ${
                                dataUnavailable
                                  ? "neutral"
                                  : overviewStats.emailReadiness?.available
                                    ? "student"
                                    : overviewStats.emailReadiness?.enabled === false
                                      ? "neutral"
                                      : overviewStats.emailReadiness
                                        ? "pending"
                                        : "neutral"
                              }`}
                            >
                              {isInitialLoading
                                ? "Đang tải..."
                                : showLoadErrPlaceholder
                                  ? "Chưa xác định"
                                  : overviewStats.emailReadiness
                                    ? overviewStats.emailReadiness.available
                                      ? "Đã cấu hình"
                                      : overviewStats.emailReadiness.enabled === false
                                        ? "Đang tắt"
                                        : "Thiếu cấu hình"
                                    : "Chưa xác định"}
                            </span>
                          </div>

                          <div className="service-info-row" data-service-row="ocr">
                            <div className="service-info-head">
                              <span className="service-info-lbl">Nhận dạng ảnh đề bài (Local OCR)</span>
                              <span className="service-info-meta">
                                {dataUnavailable
                                  ? loadMeta.unavailableShortLabel
                                  : overviewStats.localOcrAvailable === true
                                    ? "Sidecar OCR cục bộ trên máy chủ đã sẵn sàng"
                                    : overviewStats.localOcrStatus === "misconfigured"
                                      ? "Cấu hình sidecar OCR cục bộ trỏ tới đường dẫn không tồn tại trên máy chủ"
                                      : overviewStats.localOcrAvailable === false
                                        ? "Chưa bật (ngoài phạm vi mặc định v1.0; máy chủ xử lý văn bản, PDF có chữ và DOCX)"
                                        : "Chưa có dữ liệu trạng thái OCR từ máy chủ"}
                              </span>
                            </div>
                            <span
                              className={`role-chip ${
                                dataUnavailable
                                  ? "neutral"
                                  : overviewStats.localOcrAvailable === true
                                    ? "teacher"
                                    : overviewStats.localOcrStatus === "misconfigured"
                                      ? "pending"
                                      : "neutral"
                              }`}
                            >
                              {isInitialLoading
                                ? "Đang tải..."
                                : showLoadErrPlaceholder
                                  ? "Chưa xác định"
                                  : overviewStats.localOcrAvailable === true
                                    ? "Có sẵn mô-đun"
                                    : overviewStats.localOcrStatus === "misconfigured"
                                      ? "Thiếu cấu hình"
                                      : overviewStats.localOcrAvailable === false
                                        ? "Đang tắt"
                                        : "Chưa xác định"}
                            </span>
                          </div>
                        </div>
                        <p className="field-hint">
                          Trạng thái “Có sẵn mô-đun” và “Đã cấu hình” chỉ phản ánh trạng thái nạp tĩnh và biến môi trường runtime, không gọi kiểm thử trực tiếp dịch vụ ngoài. Khóa API không hiển thị trên giao diện quản trị.
                        </p>
                      </section>
                    );
                  })()
                )}
              </div>
            </div>
          </div>

          <div className="sys-settings-modal-foot" id="admin-system-settings-footer">
            <span className="settings-footer-note" id="sys-settings-footer-note">
              {sysSettingsTab === "quotas" ? (
                <>
                  Hạn mức riêng của từng cá nhân được quản lý tại trang <strong>Tài khoản</strong>.
                </>
              ) : (
                "Trạng thái cấu hình máy chủ ở chế độ chỉ đọc."
              )}
            </span>
            <div className="sys-settings-footer-actions" id="sys-settings-footer-actions">
              {sysSettingsTab === "quotas" && isSysDraftDirty && (
                <button
                  type="button"
                  className="btn-admin-sm sys-foot-btn"
                  id="btn-reset-quota-draft"
                  onClick={() => {
                    setQuotaDraft(quotaConfig);
                    setNumDrafts({});
                  }}
                >
                  Hoàn tác
                </button>
              )}
              <button
                type="button"
                className="btn-admin-sm sys-foot-btn"
                id="btn-cancel-system-settings"
                onClick={attemptCloseSysSettings}
              >
                {sysSettingsTab === "quotas" ? "Hủy" : "Đóng"}
              </button>
              {sysSettingsTab === "quotas" && (
                <button
                  type="button"
                  className="btn-settings-save sys-foot-btn"
                  id="btn-save-quota-config"
                  disabled={!isSysDraftDirty || sysSaving || dataUnavailable}
                  onClick={async () => {
                    if (sysSaving || dataUnavailable) return;
                    setSysSaving(true);
                    try {
                      const r = await fetch("/api/admin/settings", {
                        method: "PUT",
                        headers: { "Content-Type": "application/json" },
                        credentials: "include",
                        body: JSON.stringify({
                          studentDailyLimit: quotaDraft.studentDailyRequests,
                          teacherDailyLimit: quotaDraft.teacherDailyRequests,
                          guestTrialLimit: quotaDraft.guestTrialLimit,
                          allowNewRegistrations: quotaDraft.allowNewRegistrations,
                          maintenanceMode: quotaDraft.maintenanceMode,
                        }),
                      });
                      if (!r.ok) {
                        const errMsg = await extractServerError(
                          r,
                          "Không thể lưu cấu hình hạn mức hệ thống.",
                        );
                        showToastMsg(errMsg, "error");
                        return;
                      }
                      const refreshed = await fetchAdminUsers();
                      setNumDrafts({});
                      setSysSettingsOpen(false);
                      setSysDiscardConfirmOpen(false);
                      notifyAfterAdminRefresh(
                        refreshed,
                        "Đã lưu cấu hình hạn mức sử dụng mặc định.",
                        "success",
                      );
                    } catch {
                      showToastMsg(
                        "Không kết nối được máy chủ để lưu cấu hình hạn mức hệ thống.",
                        "error",
                      );
                    } finally {
                      setSysSaving(false);
                    }
                  }}
                >
                  {sysSaving ? "Đang lưu..." : "Lưu thay đổi"}
                </button>
              )}
            </div>
          </div>

          <div
            ref={sysDiscardModalRef}
            className={`sys-settings-discard-overlay${sysDiscardConfirmOpen ? " open" : ""}`}
            id="sys-settings-discard-confirm"
            role="alertdialog"
            aria-modal="true"
            aria-hidden={!sysDiscardConfirmOpen}
            aria-labelledby="sys-settings-discard-title"
            aria-describedby="sys-settings-discard-desc"
          >
            <div className="sys-settings-discard-card">
              <div className="sys-settings-discard-title" id="sys-settings-discard-title">
                Bỏ các thay đổi chưa lưu?
              </div>
              <p className="sys-settings-discard-desc" id="sys-settings-discard-desc">
                Bạn đang có thay đổi cấu hình hạn mức chưa lưu. Nếu đóng lúc này, các thông số vừa nhập sẽ bị hủy.
              </p>
              <div className="sys-settings-discard-actions">
                <button
                  type="button"
                  className="btn-confirm-cancel"
                  id="btn-sys-discard-stay"
                  onClick={() => setSysDiscardConfirmOpen(false)}
                >
                  Tiếp tục chỉnh sửa
                </button>
                <button
                  type="button"
                  className="btn-confirm-danger"
                  id="btn-sys-discard-confirm"
                  onClick={() => {
                    setQuotaDraft(quotaConfig);
                    setSysDiscardConfirmOpen(false);
                    setSysSettingsOpen(false);
                  }}
                >
                  Bỏ thay đổi
                </button>
              </div>
            </div>
          </div>
        </div>
      </div>
    </>
  );
}

export default AdminWorkspaceView;
