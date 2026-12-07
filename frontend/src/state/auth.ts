import { create } from "zustand";
import { resetHealthCache } from "../llm/client";

/**
 * M18 — DANH TÍNH VÀ QUYỀN, ĐỌC TỪ MÁY CHỦ.
 *
 * ─── VÌ SAO LÀ MỘT STORE RIÊNG ────────────────────────────────────────────
 *
 * `state/store.ts` sở hữu PHIÊN MÔ PHỎNG và cố ý **mù domain**. Nhét tài khoản
 * vào đó sẽ làm nó biết hai chuyện chẳng liên quan gì nhau, và mọi test mô
 * phỏng sẽ phải dựng một người dùng giả để chạy. Hai store, hai trách nhiệm.
 *
 * ─── VÌ SAO KHÔNG LƯU VAI TRÒ VÀO localStorage ────────────────────────────
 *
 * Vai trò ở đây là BẢN CHIẾU để vẽ giao diện, KHÔNG phải quyền. Sửa nó trong
 * devtools thì thấy được thanh điều hướng của giáo viên và **không gọi nổi một
 * endpoint nào** — máy chủ tra vai trò từ phiên, không đọc từ request
 * (`§7`, khoá bằng `test_auth_api.py`). Nên nó không được lưu bền: một bản sao
 * cũ trong localStorage chỉ tạo ra khoảng thời gian màn hình nói sai.
 */

export type Role = "student" | "teacher" | "admin";

export interface AuthUser {
  id: number;
  email: string;
  username?: string | null;
  displayName: string;
  role: Role;
  mustChangePassword: boolean;
  school?: string;
  grade?: string;
  className?: string;
  workplace?: string;
  subject?: string;
  status?: string;
  usedToday?: number;
  dailyLimit?: number;
  bonusQuotaToday?: number;
  /** Đã chứng minh sở hữu địa chỉ email (bấm liên kết xác minh hoặc đặt lại mật khẩu qua email). */
  emailVerified?: boolean;
}

/** Trạng thái thư xác minh do máy chủ trả sau đăng ký / đăng nhập / gửi lại (không phải "người nhận đã nhận"). */
export type VerificationStatus =
  | "queued"
  | "pending"
  | "verified"
  | "unavailable"
  | "not_applicable"
  | "already_verified"
  | "throttled"
  | "failed";

export interface Entitlement {
  canRunSimulation: boolean;
  canPersistHistory: boolean;
  /** Quyền chỉnh sửa bước dựng hình & đóng góp dữ liệu Model 2 (do máy chủ quyết định). */
  canEditConstructionSteps?: boolean;
  /** `null` = đã đăng nhập, không còn giới hạn lượt thử. */
  trialsLeft: number | null;
}

/** Quyền của khách khi CHƯA hỏi được máy chủ — bảo thủ, không hứa trước. */
const UNKNOWN: Entitlement = {
  canRunSimulation: true,
  canPersistHistory: false,
  canEditConstructionSteps: false,
  trialsLeft: null,
};

let recoveryReqSeq = 0;

interface AuthState {
  user: AuthUser | null;
  entitlement: Entitlement;
  /** Đã hỏi máy chủ xong chưa — trước đó KHÔNG được vẽ "chưa đăng nhập". */
  resolved: boolean;
  busy: boolean;
  error: string | null;
  /** Cửa đăng nhập/đăng ký đang mở ở chế độ nào. `null` = đóng. */
  authGate: "login" | "register" | null;
  /** Trạng thái thư xác minh của lượt đăng ký gần nhất (`null` = chưa đăng ký trong phiên này). */
  lastVerificationStatus: VerificationStatus | null;

  refresh: () => Promise<void>;
  login: (email: string, password: string) => Promise<boolean>;
  register: (input: {
    email: string;
    displayName: string;
    password: string;
    role?: Role;
    teacherCode?: string;
  }) => Promise<boolean>;
  logout: () => Promise<boolean>;
  updateProfile: (
    input:
      | string
      | {
          displayName: string;
          school?: string;
          grade?: string;
          className?: string;
          workplace?: string;
          subject?: string;
        },
  ) => Promise<{ ok: boolean; error?: string }>;
  changePassword: (
    currentPassword: string,
    newPassword: string,
  ) => Promise<{ ok: boolean; error?: string }>;
  requestPasswordReset: (
    email: string,
    options?: { signal?: AbortSignal },
  ) => Promise<{
    ok: boolean;
    aborted?: boolean;
    smtpConfigured?: boolean;
    deliveryStatus?: string;
    message?: string;
    error?: string;
  }>;
  fetchRecoveryStatus: (options?: { signal?: AbortSignal; timeoutMs?: number }) => Promise<{
    emailRecoveryAvailable: boolean;
    unavailableReason?: "backend_unreachable" | "email_disabled";
  }>;
  verifyRecoveryCode: (
    email: string,
    code: string,
    options?: { signal?: AbortSignal },
  ) => Promise<{
    ok: boolean;
    aborted?: boolean;
    resetToken?: string;
    expiresInSeconds?: number;
    rateLimited?: boolean;
    retryAfterSeconds?: number;
    error?: string;
  }>;
  resetPassword: (
    token: string,
    newPassword: string,
    email?: string,
    options?: { signal?: AbortSignal },
  ) => Promise<{ ok: boolean; aborted?: boolean; updated?: boolean; error?: string }>;
  verifyEmail: (
    input: string | { token?: string; code?: string; email?: string },
  ) => Promise<{ ok: boolean; rateLimited?: boolean; retryAfterSeconds?: number; error?: string }>;
  activateAccount: (
    token: string,
    newPassword: string,
  ) => Promise<{ ok: boolean; activated?: boolean; error?: string }>;
  resendVerification: () => Promise<{
    ok: boolean;
    status?: VerificationStatus;
    retryAfterSeconds?: number;
    error?: string;
  }>;
  openAuthGate: (mode: "login" | "register") => void;
  closeAuthGate: () => void;
  clearError: () => void;
}

/** Đọc câu lỗi tiếng Việt của backend; không có thì trả câu chung. */
async function errorOf(res: Response): Promise<string> {
  try {
    const body = await res.json();
    if (typeof body?.detail === "string") return body.detail;
    if (typeof body?.error === "string") return body.error;
  } catch {
    /* body không phải JSON */
  }
  return "Không kết nối được máy chủ. Em thử lại sau ít phút nhé.";
}

/** `credentials: "include"` là BẮT BUỘC: phiên nằm ở cookie httpOnly. */
const OPTS: RequestInit = {
  credentials: "include",
  headers: { "Content-Type": "application/json" },
};

export const useAuthStore = create<AuthState>((set, get) => ({
  user: null,
  entitlement: UNKNOWN,
  resolved: false,
  busy: false,
  error: null,
  authGate: null,
  lastVerificationStatus: null,

  refresh: async () => {
    try {
      const res = await fetch("/api/auth/me", { ...OPTS, method: "GET" });
      if (!res.ok) throw new Error("me failed");
      const body = await res.json();
      set({
        user: body.user ?? null,
        entitlement: body.entitlement ?? UNKNOWN,
        resolved: true,
      });
    } catch {
      /* Máy chủ không trả lời: giữ nguyên thứ đang biết và đánh dấu đã hỏi.
         KHÔNG tự đăng xuất người dùng vì một lần mất mạng (`§33`). */
      set({ resolved: true });
    }
  },

  login: async (identifier, password) => {
    set({ busy: true, error: null });
    const res = await fetch("/api/auth/login", {
      ...OPTS,
      method: "POST",
      body: JSON.stringify({ email: identifier, identifier, password }),
    }).catch(() => null);
    if (!res || !res.ok) {
      set({
        busy: false,
        error: res ? await errorOf(res) : "Không kết nối được máy chủ.",
      });
      return false;
    }
    const body = await res.json();
    const verStatus = body?.verification?.status;
    resetHealthCache();
    set({
      user: body.user,
      entitlement: body.entitlement,
      busy: false,
      authGate: null,
      resolved: true,
      lastVerificationStatus:
        typeof verStatus === "string" ? (verStatus as VerificationStatus) : null,
    });
    return true;
  },

  register: async (input) => {
    set({ busy: true, error: null });
    const res = await fetch("/api/auth/register", {
      ...OPTS,
      method: "POST",
      body: JSON.stringify(input),
    }).catch(() => null);
    if (!res || !res.ok) {
      set({
        busy: false,
        error: res ? await errorOf(res) : "Không kết nối được máy chủ.",
      });
      return false;
    }
    const body = await res.json();
    const status = body?.verification?.status;
    resetHealthCache();
    set({
      user: body.user,
      entitlement: body.entitlement,
      busy: false,
      authGate: null,
      resolved: true,
      lastVerificationStatus: typeof status === "string" ? (status as VerificationStatus) : null,
    });
    return true;
  },

  logout: async () => {
    const res = await fetch("/api/auth/logout", { ...OPTS, method: "POST" }).catch(() => null);
    if (!res || (!res.ok && res.status !== 401)) {
      await get().refresh();
      return get().user === null;
    }
    resetHealthCache();
    set({ user: null, entitlement: UNKNOWN, authGate: null, lastVerificationStatus: null });
    await get().refresh();
    return get().user === null;
  },

  updateProfile: async (input) => {
    set({ busy: true, error: null });
    const payload = typeof input === "string" ? { displayName: input } : input;
    const res = await fetch("/api/auth/profile", {
      ...OPTS,
      method: "PATCH",
      body: JSON.stringify(payload),
    }).catch(() => null);
    if (!res || !res.ok) {
      const err = res ? await errorOf(res) : "Không kết nối được máy chủ.";
      set({ busy: false, error: err });
      return { ok: false, error: err };
    }
    const body = await res.json();
    set({
      user: body.user ?? get().user,
      entitlement: body.entitlement ?? get().entitlement,
      busy: false,
      error: null,
    });
    return { ok: true };
  },

  changePassword: async (currentPassword, newPassword) => {
    set({ busy: true, error: null });
    const res = await fetch("/api/auth/password", {
      ...OPTS,
      method: "POST",
      body: JSON.stringify({ currentPassword, newPassword }),
    }).catch(() => null);
    if (!res || !res.ok) {
      const err = res ? await errorOf(res) : "Không kết nối được máy chủ.";
      set({ busy: false, error: err });
      return { ok: false, error: err };
    }
    const curUser = get().user;
    set({
      user: curUser ? { ...curUser, mustChangePassword: false } : null,
      busy: false,
      error: null,
    });
    return { ok: true };
  },

  requestPasswordReset: async (email, options) => {
    const reqSeq = ++recoveryReqSeq;
    set({ busy: true, error: null });
    try {
      const res = await fetch("/api/auth/forgot-password", {
        ...OPTS,
        method: "POST",
        body: JSON.stringify({ email }),
        ...(options?.signal ? { signal: options.signal } : {}),
      }).catch(() => null);
      if (options?.signal?.aborted) {
        return { ok: false, aborted: true };
      }
      if (!res || !res.ok) {
        const err = res ? await errorOf(res) : "Không kết nối được máy chủ.";
        if (reqSeq === recoveryReqSeq) {
          set({ busy: false, error: err });
        }
        return { ok: false, error: err };
      }
      const body = await res.json().catch(() => null);
      if (!body || typeof body !== "object" || Array.isArray(body)) {
        const err = "Phản hồi máy chủ không hợp lệ.";
        if (reqSeq === recoveryReqSeq) {
          set({ busy: false, error: err });
        }
        return { ok: false, error: err };
      }
      if (reqSeq === recoveryReqSeq) {
        set({ busy: false, error: null });
      }
      const parsed = body as {
        smtpConfigured?: unknown;
        deliveryStatus?: unknown;
        message?: unknown;
      };
      return {
        ok: true,
        smtpConfigured: Boolean(parsed.smtpConfigured),
        deliveryStatus: typeof parsed.deliveryStatus === "string" ? parsed.deliveryStatus : undefined,
        message: typeof parsed.message === "string" ? parsed.message : undefined,
      };
    } finally {
      if (reqSeq === recoveryReqSeq && get().busy) {
        set({ busy: false });
      }
    }
  },

  fetchRecoveryStatus: async (options) => {
    const extSignal = options?.signal;
    if (extSignal?.aborted) {
      return { emailRecoveryAvailable: false, unavailableReason: "backend_unreachable" };
    }
    const timeoutMs =
      typeof options?.timeoutMs === "number" && options.timeoutMs > 0 ? options.timeoutMs : 10_000;
    const controller = new AbortController();
    const onExtAbort = () => controller.abort();
    if (extSignal) {
      extSignal.addEventListener("abort", onExtAbort, { once: true });
    }
    const timer = globalThis.setTimeout(() => controller.abort(), timeoutMs);
    try {
      const res = await fetch("/api/auth/recovery-status", {
        ...OPTS,
        signal: controller.signal,
      }).catch(() => null);
      if (!res || !res.ok) {
        return { emailRecoveryAvailable: false, unavailableReason: "backend_unreachable" };
      }
      const body = await res.json().catch(() => null);
      if (
        body === null ||
        typeof body !== "object" ||
        Array.isArray(body) ||
        typeof (body as { emailRecoveryAvailable?: unknown }).emailRecoveryAvailable !== "boolean"
      ) {
        return { emailRecoveryAvailable: false, unavailableReason: "backend_unreachable" };
      }
      if ((body as { emailRecoveryAvailable: boolean }).emailRecoveryAvailable) {
        return { emailRecoveryAvailable: true };
      }
      return { emailRecoveryAvailable: false, unavailableReason: "email_disabled" };
    } finally {
      globalThis.clearTimeout(timer);
      extSignal?.removeEventListener("abort", onExtAbort);
    }
  },

  verifyRecoveryCode: async (email, code, options) => {
    set({ error: null });
    const res = await fetch("/api/auth/verify-recovery-code", {
      ...OPTS,
      method: "POST",
      body: JSON.stringify({ email, code }),
      ...(options?.signal ? { signal: options.signal } : {}),
    }).catch(() => null);
    if (options?.signal?.aborted) {
      return { ok: false, aborted: true };
    }
    if (!res) {
      return { ok: false, error: "Không kết nối được máy chủ." };
    }
    if (res.status === 429) {
      const retryRaw = Number.parseInt(res.headers.get("Retry-After") || "", 10);
      return {
        ok: false,
        rateLimited: true,
        retryAfterSeconds: Number.isFinite(retryRaw) && retryRaw > 0 ? retryRaw : undefined,
        error: await errorOf(res),
      };
    }
    if (!res.ok) {
      return { ok: false, error: await errorOf(res) };
    }
    const body = await res.json().catch(() => null);
    if (!body || typeof body !== "object" || Array.isArray(body)) {
      return { ok: false, error: "Phản hồi máy chủ không hợp lệ." };
    }
    const parsed = body as {
      ok?: unknown;
      resetToken?: unknown;
      expiresInSeconds?: unknown;
    };
    return {
      ok: Boolean(parsed.ok ?? true),
      resetToken: typeof parsed.resetToken === "string" ? parsed.resetToken : undefined,
      expiresInSeconds:
        typeof parsed.expiresInSeconds === "number" ? parsed.expiresInSeconds : undefined,
    };
  },

  resetPassword: async (token, newPassword, email, options) => {
    const reqSeq = ++recoveryReqSeq;
    set({ busy: true, error: null });
    try {
      const res = await fetch("/api/auth/reset-password", {
        ...OPTS,
        method: "POST",
        body: JSON.stringify({ token, newPassword, ...(email ? { email } : {}) }),
        ...(options?.signal ? { signal: options.signal } : {}),
      }).catch(() => null);
      if (options?.signal?.aborted) {
        return { ok: false, aborted: true };
      }
      if (!res || !res.ok) {
        const err = res ? await errorOf(res) : "Không kết nối được máy chủ.";
        if (reqSeq === recoveryReqSeq) {
          set({ busy: false, error: err });
        }
        return { ok: false, error: err };
      }
      const body = await res.json().catch(() => null);
      if (!body || typeof body !== "object" || Array.isArray(body)) {
        const err = "Phản hồi máy chủ không hợp lệ.";
        if (reqSeq === recoveryReqSeq) {
          set({ busy: false, error: err });
        }
        return { ok: false, error: err };
      }
      if (reqSeq === recoveryReqSeq) {
        set({ busy: false, error: null });
      }
      return {
        ok: true,
        updated: Boolean((body as { updated?: unknown }).updated),
      };
    } finally {
      if (reqSeq === recoveryReqSeq && get().busy) {
        set({ busy: false });
      }
    }
  },

  verifyEmail: async (input) => {
    set({ busy: true, error: null });
    const payload = typeof input === "string" ? { token: input } : input;
    const res = await fetch("/api/auth/verify-email", {
      ...OPTS,
      method: "POST",
      body: JSON.stringify(payload),
    }).catch(() => null);
    if (!res) {
      const err = "Không kết nối được máy chủ.";
      set({ busy: false, error: err });
      return { ok: false, error: err };
    }
    if (res.status === 429) {
      const retryRaw = Number.parseInt(res.headers.get("Retry-After") || "", 10);
      const err = await errorOf(res);
      set({ busy: false, error: err });
      return {
        ok: false,
        rateLimited: true,
        retryAfterSeconds: Number.isFinite(retryRaw) && retryRaw > 0 ? retryRaw : undefined,
        error: err,
      };
    }
    if (!res.ok) {
      const err = await errorOf(res);
      set({ busy: false, error: err });
      return { ok: false, error: err };
    }
    const curUser = get().user;
    set({ busy: false, error: null, user: curUser ? { ...curUser, emailVerified: true } : curUser });
    // Phiên đang mở có thể là của tài khoản khác: hỏi lại máy chủ thay vì đoán.
    void get().refresh();
    return { ok: true };
  },

  activateAccount: async (token, newPassword) => {
    set({ busy: true, error: null });
    const res = await fetch("/api/auth/activate", {
      ...OPTS,
      method: "POST",
      body: JSON.stringify({ token, newPassword }),
    }).catch(() => null);
    if (!res || !res.ok) {
      const err = res ? await errorOf(res) : "Không kết nối được máy chủ.";
      set({ busy: false, error: err });
      return { ok: false, error: err };
    }
    const body = await res.json().catch(() => ({}));
    set({ busy: false, error: null });
    return { ok: true, activated: Boolean(body?.activated ?? true) };
  },

  resendVerification: async () => {
    const res = await fetch("/api/auth/verify-email/resend", { ...OPTS, method: "POST" }).catch(() => null);
    if (!res) return { ok: false, error: "Không kết nối được máy chủ." };
    if (res.status === 429) {
      const retryRaw = Number.parseInt(res.headers.get("Retry-After") || "", 10);
      return {
        ok: false,
        status: "throttled",
        retryAfterSeconds: Number.isFinite(retryRaw) && retryRaw > 0 ? retryRaw : undefined,
        error: await errorOf(res),
      };
    }
    if (!res.ok) return { ok: false, error: await errorOf(res) };
    const body = await res.json().catch(() => ({}));
    const status = typeof body?.status === "string" ? (body.status as VerificationStatus) : undefined;
    if (status === "already_verified") {
      set((s) => ({
        user: s.user ? { ...s.user, emailVerified: true } : s.user,
        lastVerificationStatus: "verified",
      }));
    }
    return { ok: Boolean(body?.ok), status };
  },

  openAuthGate: (mode) => set({ authGate: mode, error: null }),
  closeAuthGate: () => set({ authGate: null, error: null }),
  clearError: () => set({ error: null }),
}));

/** Đang đăng nhập hay không — dùng ở chỗ chỉ cần một boolean. */
export const isAuthenticated = (s: AuthState): boolean => s.user !== null;

const EDIT_DENIED_STATUSES = new Set([
  "suspended",
  "pending_activation",
  "pending_teacher",
]);

/**
 * Quyền hiển thị biểu tượng bút & chỉnh sửa bước dựng hình (Model 2) — fail-closed.
 * - Khi auth chưa resolve (`!s.resolved`) => `false` (không nháy nút).
 * - Khi máy chủ từ chối tường minh (`entitlement.canEditConstructionSteps === false`) => `false`.
 * - Chỉ Admin hợp lệ và Giáo viên đủ điều kiện hoạt động mới trả `true`.
 */
export function canEditConstructionSteps(
  s: Pick<AuthState, "resolved" | "user" | "entitlement">,
): boolean {
  if (!s.resolved || !s.user) return false;
  if (s.entitlement?.canEditConstructionSteps === false) return false;
  const status = typeof s.user.status === "string" ? s.user.status.trim().toLowerCase() : "";
  if (EDIT_DENIED_STATUSES.has(status)) return false;
  return s.user.role === "admin" || s.user.role === "teacher";
}
