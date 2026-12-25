import { create } from "zustand";
import { registerAuthPresenceChecker, resetHealthCache } from "../llm/client";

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
  /** The last question about the session got no usable answer: `user: null` then means "not known", not "guest". */
  unreachable: boolean;
  busy: boolean;
  error: string | null;
  /** Cửa đăng nhập/đăng ký đang mở ở chế độ nào. `null` = đóng. */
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

const AUTH_TIMEOUT_MS = 15_000;
let authBusySeq = 0;
let activeLogoutPromise: Promise<boolean> | null = null;

async function fetchWithTimeout(
  url: string,
  init: RequestInit,
  timeoutMs = AUTH_TIMEOUT_MS,
): Promise<Response | null> {
  const extSignal = init.signal;
  if (extSignal?.aborted) return null;
  const controller = new AbortController();
  const onAbort = () => controller.abort();
  if (extSignal) {
    extSignal.addEventListener("abort", onAbort, { once: true });
  }
  const timer = globalThis.setTimeout(() => controller.abort(), timeoutMs);
  try {
    return await fetch(url, { ...init, signal: controller.signal });
  } catch {
    return null;
  } finally {
    globalThis.clearTimeout(timer);
    extSignal?.removeEventListener("abort", onAbort);
  }
}

async function safeReadJsonObject(res: Response): Promise<Record<string, unknown> | null> {
  const ct =
    typeof res.headers?.get === "function"
      ? (res.headers.get("content-type") ?? "").toLowerCase()
      : "";
  if (ct.includes("text/html")) return null;
  try {
    const parsed: unknown = await res.json();
    if (parsed && typeof parsed === "object" && !Array.isArray(parsed)) {
      return parsed as Record<string, unknown>;
    }
    return null;
  } catch {
    return null;
  }
}

export const useAuthStore = create<AuthState>((set, get) => ({
  user: null,
  entitlement: UNKNOWN,
  resolved: false,
  unreachable: false,
  busy: false,
  error: null,
  lastVerificationStatus: null,

  refresh: async () => {
    try {
      const res = await fetchWithTimeout("/api/auth/me", { ...OPTS, method: "GET" });
      if (!res) {
        set({ resolved: true, unreachable: true });
        return;
      }
      if (res.status === 401 || res.status === 403) {
        resetHealthCache();
        set({
          user: null,
          entitlement: UNKNOWN,
          resolved: true,
          unreachable: false,
          lastVerificationStatus: null,
        });
        return;
      }
      if (!res.ok) {
        set({ resolved: true, unreachable: true });
        return;
      }
      const body = await safeReadJsonObject(res);
      if (!body) {
        set({ resolved: true, unreachable: true });
        return;
      }
      const nextUser =
        body.user && typeof body.user === "object" && !Array.isArray(body.user)
          ? (body.user as AuthUser)
          : null;
      const nextEntitlement =
        body.entitlement && typeof body.entitlement === "object" && !Array.isArray(body.entitlement)
          ? (body.entitlement as Entitlement)
          : UNKNOWN;
      set({
        user: nextUser,
        entitlement: nextEntitlement,
        resolved: true,
        unreachable: false,
        ...(nextUser === null ? { lastVerificationStatus: null } : {}),
      });
    } catch {
      /* Máy chủ không trả lời: giữ nguyên thứ đang biết và đánh dấu đã hỏi.
         KHÔNG tự đăng xuất người dùng vì một lần mất mạng (`§33`). */
      set({ resolved: true, unreachable: true });
    }
  },

  login: async (identifier, password) => {
    const seq = ++authBusySeq;
    set({ busy: true, error: null });
    try {
      const res = await fetchWithTimeout("/api/auth/login", {
        ...OPTS,
        method: "POST",
        body: JSON.stringify({ email: identifier, identifier, password }),
      });
      if (!res || !res.ok) {
        if (seq === authBusySeq) {
          set({
            busy: false,
            error: res ? await errorOf(res) : "Không kết nối được máy chủ.",
          });
        }
        return false;
      }
      const body = await safeReadJsonObject(res);
      if (!body || !body.user || typeof body.user !== "object" || Array.isArray(body.user)) {
        if (seq === authBusySeq) {
          set({ busy: false, error: "Phản hồi máy chủ không hợp lệ." });
        }
        return false;
      }
      const verStatus = (body as { verification?: { status?: unknown } }).verification?.status;
      resetHealthCache();
      set({
        user: body.user as AuthUser,
        entitlement:
          body.entitlement && typeof body.entitlement === "object" && !Array.isArray(body.entitlement)
            ? (body.entitlement as Entitlement)
            : UNKNOWN,
        busy: false,
        resolved: true,
        lastVerificationStatus:
          typeof verStatus === "string" ? (verStatus as VerificationStatus) : null,
      });
      return true;
    } finally {
      if (seq === authBusySeq && get().busy) {
        set({ busy: false });
      }
    }
  },

  register: async (input) => {
    const seq = ++authBusySeq;
    set({ busy: true, error: null });
    try {
      const res = await fetchWithTimeout("/api/auth/register", {
        ...OPTS,
        method: "POST",
        body: JSON.stringify(input),
      });
      if (!res || !res.ok) {
        if (seq === authBusySeq) {
          set({
            busy: false,
            error: res ? await errorOf(res) : "Không kết nối được máy chủ.",
          });
        }
        return false;
      }
      const body = await safeReadJsonObject(res);
      if (!body) {
        if (seq === authBusySeq) {
          set({ busy: false, error: "Phản hồi máy chủ không hợp lệ." });
        }
        return false;
      }
      const status = (body as { verification?: { status?: unknown } }).verification?.status;
      const nextUser =
        body.user && typeof body.user === "object" && !Array.isArray(body.user)
          ? (body.user as AuthUser)
          : null;
      resetHealthCache();
      set({
        user: nextUser,
        entitlement:
          body.entitlement && typeof body.entitlement === "object" && !Array.isArray(body.entitlement)
            ? (body.entitlement as Entitlement)
            : UNKNOWN,
        busy: false,
        resolved: true,
        lastVerificationStatus: typeof status === "string" ? (status as VerificationStatus) : null,
      });
      return true;
    } finally {
      if (seq === authBusySeq && get().busy) {
        set({ busy: false });
      }
    }
  },

  logout: async () => {
    if (activeLogoutPromise) return activeLogoutPromise;
    activeLogoutPromise = (async () => {
      try {
        const res = await fetchWithTimeout("/api/auth/logout", { ...OPTS, method: "POST" });
        if (!res || (!res.ok && res.status !== 401)) {
          await get().refresh();
          return get().user === null;
        }
        resetHealthCache();
        set({ user: null, entitlement: UNKNOWN, lastVerificationStatus: null });
        await get().refresh();
        return get().user === null;
      } finally {
        activeLogoutPromise = null;
      }
    })();
    return activeLogoutPromise;
  },

  updateProfile: async (input) => {
    const seq = ++authBusySeq;
    set({ busy: true, error: null });
    const payload = typeof input === "string" ? { displayName: input } : input;
    try {
      const res = await fetchWithTimeout("/api/auth/profile", {
        ...OPTS,
        method: "PATCH",
        body: JSON.stringify(payload),
      });
      if (!res || !res.ok) {
        const err = res ? await errorOf(res) : "Không kết nối được máy chủ.";
        if (seq === authBusySeq) {
          set({ busy: false, error: err });
        }
        return { ok: false, error: err };
      }
      const body = await safeReadJsonObject(res);
      if (!body) {
        const err = "Phản hồi máy chủ không hợp lệ.";
        if (seq === authBusySeq) {
          set({ busy: false, error: err });
        }
        return { ok: false, error: err };
      }
      set({
        user:
          body.user && typeof body.user === "object" && !Array.isArray(body.user)
            ? (body.user as AuthUser)
            : get().user,
        entitlement:
          body.entitlement && typeof body.entitlement === "object" && !Array.isArray(body.entitlement)
            ? (body.entitlement as Entitlement)
            : get().entitlement,
        busy: false,
        error: null,
      });
      return { ok: true };
    } finally {
      if (seq === authBusySeq && get().busy) {
        set({ busy: false });
      }
    }
  },

  changePassword: async (currentPassword, newPassword) => {
    const seq = ++authBusySeq;
    set({ busy: true, error: null });
    try {
      const res = await fetchWithTimeout("/api/auth/password", {
        ...OPTS,
        method: "POST",
        body: JSON.stringify({ currentPassword, newPassword }),
      });
      if (!res || !res.ok) {
        const err = res ? await errorOf(res) : "Không kết nối được máy chủ.";
        if (seq === authBusySeq) {
          set({ busy: false, error: err });
        }
        return { ok: false, error: err };
      }
      const body = await safeReadJsonObject(res);
      if (!body) {
        const err = "Phản hồi máy chủ không hợp lệ.";
        if (seq === authBusySeq) {
          set({ busy: false, error: err });
        }
        return { ok: false, error: err };
      }
      const curUser = get().user;
      set({
        user: curUser ? { ...curUser, mustChangePassword: false } : null,
        busy: false,
        error: null,
      });
      return { ok: true };
    } finally {
      if (seq === authBusySeq && get().busy) {
        set({ busy: false });
      }
    }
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
    const seq = ++authBusySeq;
    set({ busy: true, error: null });
    const payload = typeof input === "string" ? { token: input } : input;
    try {
      const res = await fetchWithTimeout("/api/auth/verify-email", {
        ...OPTS,
        method: "POST",
        body: JSON.stringify(payload),
      });
      if (!res) {
        const err = "Không kết nối được máy chủ.";
        if (seq === authBusySeq) {
          set({ busy: false, error: err });
        }
        return { ok: false, error: err };
      }
      if (res.status === 429) {
        const retryRaw = Number.parseInt(res.headers.get("Retry-After") || "", 10);
        const err = await errorOf(res);
        if (seq === authBusySeq) {
          set({ busy: false, error: err });
        }
        return {
          ok: false,
          rateLimited: true,
          retryAfterSeconds: Number.isFinite(retryRaw) && retryRaw > 0 ? retryRaw : undefined,
          error: err,
        };
      }
      if (!res.ok) {
        const err = await errorOf(res);
        if (seq === authBusySeq) {
          set({ busy: false, error: err });
        }
        return { ok: false, error: err };
      }
      const body = await safeReadJsonObject(res);
      if (!body) {
        const err = "Phản hồi máy chủ không hợp lệ.";
        if (seq === authBusySeq) {
          set({ busy: false, error: err });
        }
        return { ok: false, error: err };
      }
      const curUser = get().user;
      set({ busy: false, error: null, user: curUser ? { ...curUser, emailVerified: true } : curUser });
      // Phiên đang mở có thể là của tài khoản khác: hỏi lại máy chủ thay vì đoán.
      void get().refresh();
      return { ok: true };
    } finally {
      if (seq === authBusySeq && get().busy) {
        set({ busy: false });
      }
    }
  },

  activateAccount: async (token, newPassword) => {
    const seq = ++authBusySeq;
    set({ busy: true, error: null });
    try {
      const res = await fetchWithTimeout("/api/auth/activate", {
        ...OPTS,
        method: "POST",
        body: JSON.stringify({ token, newPassword }),
      });
      if (!res || !res.ok) {
        const err = res ? await errorOf(res) : "Không kết nối được máy chủ.";
        if (seq === authBusySeq) {
          set({ busy: false, error: err });
        }
        return { ok: false, error: err };
      }
      const body = await safeReadJsonObject(res);
      if (!body) {
        const err = "Phản hồi máy chủ không hợp lệ.";
        if (seq === authBusySeq) {
          set({ busy: false, error: err });
        }
        return { ok: false, error: err };
      }
      set({ busy: false, error: null });
      return { ok: true, activated: Boolean(body.activated ?? true) };
    } finally {
      if (seq === authBusySeq && get().busy) {
        set({ busy: false });
      }
    }
  },

  resendVerification: async () => {
    const res = await fetchWithTimeout("/api/auth/verify-email/resend", {
      ...OPTS,
      method: "POST",
    });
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
    const body = await safeReadJsonObject(res);
    if (!body) return { ok: false, error: "Phản hồi máy chủ không hợp lệ." };
    const status = typeof body.status === "string" ? (body.status as VerificationStatus) : undefined;
    if (status === "already_verified") {
      set((s) => ({
        user: s.user ? { ...s.user, emailVerified: true } : s.user,
        lastVerificationStatus: "verified",
      }));
    }
    return { ok: Boolean(body.ok), status };
  },

  clearError: () => set({ error: null }),
}));

registerAuthPresenceChecker(() => useAuthStore.getState().user !== null);

/** Settles once `/api/auth/me` has answered (or failed): from then on `user === null` really means a guest. */
export function whenSessionKnown(): Promise<void> {
  if (useAuthStore.getState().resolved) return Promise.resolve();
  return new Promise((done) => {
    const off = useAuthStore.subscribe((s) => {
      if (!s.resolved) return;
      off();
      done();
    });
  });
}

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
