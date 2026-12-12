import { BRAND_NAME } from "../branding";
import { useEffect, useRef, useState } from "react";
import { useAuthStore } from "../state/auth";
import { usePersonalLibraryStore } from "../state/library";
import { useAppStore } from "../state/store";
import { useToastStore } from "./TopNav";
import { IconAxoLogo } from "./icons";
import { AuthGeometryBackdrop, type AuthGeometryVariant } from "./GeometricIllustrations";
import { clearIntendedDestination } from "../state/auth-navigation-context";
import { executePostAuthRestorationAndPendingSave } from "../state/post-auth-restoration";
import { AuthInfoIcon, AuthInlineAlertIcon, PwToggleButton } from "./auth-shared";
import { VerificationCodeInput, type OtpInputStatus } from "./VerificationCodeInput";

/* ── AuthPageView (Standalone Views 5–9: #view-login, #view-register, #view-forgot, #view-reset, #view-verify) ── */

/** Liên kết trong thư mang token ở query: đọc MỘT lần khi mở trang (trước khi gỡ khỏi thanh địa chỉ). */
function readQueryToken(name: string): string {
  if (typeof window === "undefined") return "";
  return new URLSearchParams(window.location.search).get(name)?.trim() || "";
}

/** Che một phần tên email khi hiển thị lại ở bước OTP để tăng riêng tư trên màn hình dùng chung. */
export function maskEmailForDisplay(rawEmail: string): string {
  const email = rawEmail.trim();
  const at = email.indexOf("@");
  if (at <= 0) return email;
  const local = email.slice(0, at);
  const domain = email.slice(at);
  if (local.length <= 2) return `${local[0]}***${domain}`;
  if (local.length <= 4) return `${local.slice(0, 1)}***${local.slice(-1)}${domain}`;
  return `${local.slice(0, 2)}***${local.slice(-2)}${domain}`;
}

export function AuthPageView({
  mode,
  initialEmailRecoveryAvailable = null,
  initialRecoveryUnavailableReason = null,
  initialForgotStep = "email",
  initialResetToken,
}: {
  mode: "login" | "register" | "forgot" | "reset" | "verify" | "activate";
  initialEmailRecoveryAvailable?: boolean | null;
  initialRecoveryUnavailableReason?: "backend_unreachable" | "email_disabled" | null;
  initialForgotStep?: "email" | "otp" | "new_password";
  initialResetToken?: string;
}) {
  const goHome = useAppStore((s) => s.goHome);
  const setView = useAppStore((s) => s.setView);
  const authResetEmail = useAppStore((s) => s.authResetEmail);
  const setAuthResetEmail = useAppStore((s) => s.setAuthResetEmail);

  const user = useAuthStore((s) => s.user);
  const authResolved = useAuthStore((s) => s.resolved);
  const login = useAuthStore((s) => s.login);
  const register = useAuthStore((s) => s.register);
  const requestPasswordReset = useAuthStore((s) => s.requestPasswordReset);
  const fetchRecoveryStatus = useAuthStore((s) => s.fetchRecoveryStatus);
  const verifyRecoveryCode = useAuthStore((s) => s.verifyRecoveryCode);
  const resetPassword = useAuthStore((s) => s.resetPassword);
  const verifyEmail = useAuthStore((s) => s.verifyEmail);
  const activateAccount = useAuthStore((s) => s.activateAccount);
  const resendVerification = useAuthStore((s) => s.resendVerification);
  const clearError = useAuthStore((s) => s.clearError);
  const busy = useAuthStore((s) => s.busy);
  const authError = useAuthStore((s) => s.error);

  const [emailRecoveryAvailable, setEmailRecoveryAvailable] = useState<boolean | null>(
    initialEmailRecoveryAvailable,
  );
  const [recoveryUnavailableReason, setRecoveryUnavailableReason] = useState<
    "backend_unreachable" | "email_disabled" | null
  >(initialRecoveryUnavailableReason);

  useEffect(() => {
    const store = useToastStore.getState();
    for (const toast of store.toasts) {
      if (!toast.id.startsWith("auth-flow-")) {
        store.dismissToast(toast.id);
      }
    }
  }, []);

  useEffect(() => {
    if (mode !== "forgot") return;
    if (initialEmailRecoveryAvailable === null) {
      setEmailRecoveryAvailable(null);
      setRecoveryUnavailableReason(null);
    }
    let cancelled = false;
    const controller = new AbortController();
    void fetchRecoveryStatus({ signal: controller.signal }).then((st) => {
      if (!cancelled && mountedRef.current) {
        setEmailRecoveryAvailable(st.emailRecoveryAvailable);
        setRecoveryUnavailableReason(st.unavailableReason ?? null);
      }
    });
    return () => {
      cancelled = true;
      controller.abort();
    };
  }, [mode, fetchRecoveryStatus, initialEmailRecoveryAvailable]);

  const [loginEmail, setLoginEmail] = useState("");
  const [loginPw, setLoginPw] = useState("");
  const [showLoginPw, setShowLoginPw] = useState(false);
  const [loginErrors, setLoginErrors] = useState<{ email?: string; pw?: string }>({});
  const [loginBanner, setLoginBanner] = useState<{ tone: "warn" | "neutral" | ""; text: string }>({
    tone: "",
    text: "",
  });

  const [regName, setRegName] = useState("");
  const [regEmail, setRegEmail] = useState("");
  const [regPw, setRegPw] = useState("");
  const [regPwConfirm, setRegPwConfirm] = useState("");
  const [showRegPw, setShowRegPw] = useState(false);
  const [showRegPwConfirm, setShowRegPwConfirm] = useState(false);
  const [regErrors, setRegErrors] = useState<{
    name?: string;
    email?: string;
    pw?: string;
    pwConfirm?: string;
  }>({});
  const [regBanner, setRegBanner] = useState<{ tone: "warn" | "neutral" | ""; text: string }>({
    tone: "",
    text: "",
  });

  const [forgotEmail, setForgotEmail] = useState("");
  const [forgotSubmittedEmail, setForgotSubmittedEmail] = useState("");
  const [forgotEmailErr, setForgotEmailErr] = useState("");
  const [forgotStep, setForgotStep] = useState<"email" | "otp" | "new_password">(initialForgotStep);
  const [forgotCooldown, setForgotCooldown] = useState(0);
  const [forgotBanner, setForgotBanner] = useState<{ tone: "warn" | "neutral" | ""; text: string }>({
    tone: "neutral",
    text: "",
  });
  const [forgotOtp, setForgotOtp] = useState("");
  const [forgotOtpStatus, setForgotOtpStatus] = useState<OtpInputStatus>("idle");
  const [forgotOtpError, setForgotOtpError] = useState("");
  const [forgotOtpBusy, setForgotOtpBusy] = useState(false);
  const [forgotGrantToken, setForgotGrantToken] = useState("");
  const [forgotResetTrigger, setForgotResetTrigger] = useState(0);
  const mountedRef = useRef(true);
  const forgotSessionGenRef = useRef(0);
  const recoveryActionAbortRef = useRef<AbortController | null>(null);
  const forgotVerifySeqRef = useRef(0);
  const forgotSendingRef = useRef(false);
  const forgotOtpBusyRef = useRef(false);
  const resetSendingRef = useRef(false);

  useEffect(() => {
    mountedRef.current = true;
    return () => {
      mountedRef.current = false;
      forgotSessionGenRef.current += 1;
      forgotVerifySeqRef.current += 1;
      recoveryActionAbortRef.current?.abort();
      recoveryActionAbortRef.current = null;
      forgotSendingRef.current = false;
      forgotOtpBusyRef.current = false;
      resetSendingRef.current = false;
    };
  }, []);

  const [resetToken, setResetToken] = useState(() =>
    initialResetToken !== undefined ? initialResetToken : readQueryToken("reset_token"),
  );
  const [tokenFromLink] = useState(() =>
    Boolean(initialResetToken !== undefined ? initialResetToken : readQueryToken("reset_token")),
  );
  const [verifyToken, setVerifyToken] = useState(() => (mode === "verify" ? readQueryToken("token") : ""));
  const [activateToken] = useState(() => (mode === "activate" ? readQueryToken("token") : ""));
  const [activatePw, setActivatePw] = useState("");
  const [activatePwConfirm, setActivatePwConfirm] = useState("");
  const [showActivatePw, setShowActivatePw] = useState(false);
  const [showActivatePwConfirm, setShowActivatePwConfirm] = useState(false);
  const [activateErrors, setActivateErrors] = useState<{ pw?: string; pwConfirm?: string }>({});
  const [activateBanner, setActivateBanner] = useState<{ tone: "warn" | "neutral" | ""; text: string }>({
    tone: "",
    text: "",
  });
  const [verifyState, setVerifyState] = useState<"idle" | "done" | "failed">("idle");
  const [verifyMessage, setVerifyMessage] = useState("");
  const [verifyOtp, setVerifyOtp] = useState("");
  const [verifyOtpStatus, setVerifyOtpStatus] = useState<OtpInputStatus>("idle");
  const [verifyOtpError, setVerifyOtpError] = useState("");
  const [verifyOtpBusy, setVerifyOtpBusy] = useState(false);
  const [verifyResending, setVerifyResending] = useState(false);
  const [verifyResetTrigger, setVerifyResetTrigger] = useState(0);
  const verifySeqRef = useRef(0);
  const verifyOtpBusyRef = useRef(false);
  const verifyResendBusyRef = useRef(false);
  const loginBusyRef = useRef(false);
  const regBusyRef = useRef(false);
  const activateBusyRef = useRef(false);
  const verifyLinkBusyRef = useRef(false);
  const [verifyCooldown, setVerifyCooldown] = useState(() =>
    mode === "verify" && !readQueryToken("token") && useAuthStore.getState().lastVerificationStatus === "queued"
      ? 60
      : 0,
  );
  const [resendNote, setResendNote] = useState<{ tone: "warn" | "neutral"; text: string } | null>(null);

  // Token trong liên kết thư: gỡ khỏi thanh địa chỉ và lịch sử ngay sau khi đọc, và không gửi Referer từ trang này.
  useEffect(() => {
    if (mode !== "reset" && mode !== "verify" && mode !== "activate") return;
    if (typeof document === "undefined") return;
    const meta = document.createElement("meta");
    meta.name = "referrer";
    meta.content = "no-referrer";
    document.head.appendChild(meta);
    try {
      const params = new URLSearchParams(window.location.search);
      const key = mode === "reset" ? "reset_token" : "token";
      if (params.has(key) || (mode === "reset" && window.location.hash === "#reset")) {
        window.history.replaceState(
          window.history.state,
          "",
          mode === "reset" ? "/reset" : mode === "activate" ? "/activate" : "/verify-email",
        );
      }
    } catch {
      /* môi trường chặn history API — token vẫn chỉ nằm trong bộ nhớ trang */
    }
    return () => {
      meta.remove();
    };
  }, [mode]);
  const [resetPw, setResetPw] = useState("");
  const [resetPwConfirm, setResetPwConfirm] = useState("");
  const [showResetPw, setShowResetPw] = useState(false);
  const [showResetPwConfirm, setShowResetPwConfirm] = useState(false);
  const [resetErrors, setResetErrors] = useState<{
    pw?: string;
    pwConfirm?: string;
  }>({});
  const [resetBanner, setResetBanner] = useState<{ tone: "warn" | "neutral" | ""; text: string }>({
    tone: "",
    text: "",
  });

  useEffect(() => {
    clearError();
    setLoginErrors({});
    setLoginBanner({ tone: "", text: "" });
    setLoginPw("");
    setShowLoginPw(false);
    setRegErrors({});
    setRegBanner({ tone: "", text: "" });
    setRegPw("");
    setRegPwConfirm("");
    setShowRegPw(false);
    setShowRegPwConfirm(false);
    setForgotEmailErr("");
    setForgotBanner({ tone: "neutral", text: "" });
    setForgotStep(initialForgotStep);
    setRecoveryUnavailableReason(initialRecoveryUnavailableReason);
    setForgotSubmittedEmail("");
    setForgotCooldown(0);
    setForgotOtp("");
    setForgotOtpStatus("idle");
    setForgotOtpError("");
    setForgotOtpBusy(false);
    setForgotGrantToken("");
    forgotSessionGenRef.current += 1;
    recoveryActionAbortRef.current?.abort();
    recoveryActionAbortRef.current = null;
    forgotSendingRef.current = false;
    forgotOtpBusyRef.current = false;
    resetSendingRef.current = false;
    forgotVerifySeqRef.current += 1;
    setResetErrors({});
    setResetBanner({ tone: "", text: "" });
    setResetPw("");
    setResetPwConfirm("");
    setShowResetPw(false);
    setShowResetPwConfirm(false);
    setActivateErrors({});
    setActivateBanner({ tone: "", text: "" });
    setActivatePw("");
    setActivatePwConfirm("");
    setShowActivatePw(false);
    setShowActivatePwConfirm(false);
    setVerifyOtp("");
    setVerifyOtpStatus("idle");
    setVerifyOtpError("");
    setVerifyOtpBusy(false);
    setVerifyResending(false);
    verifyOtpBusyRef.current = false;
    verifyResendBusyRef.current = false;
    verifySeqRef.current += 1;
    if (
      mode === "verify" &&
      !verifyToken &&
      useAuthStore.getState().lastVerificationStatus === "queued"
    ) {
      setVerifyCooldown((c) => (c > 0 ? c : 60));
    }
    if (mode === "activate" && activateToken && typeof document !== "undefined") {
      requestAnimationFrame(() => {
        (document.getElementById("activate-pw-input") as HTMLElement | null)?.focus();
      });
    }
    if (mode === "reset" && tokenFromLink && typeof document !== "undefined") {
      requestAnimationFrame(() => {
        (document.getElementById("reset-pw-input") as HTMLElement | null)?.focus();
      });
    }
  }, [mode, clearError, tokenFromLink, activateToken, initialForgotStep, verifyToken]);

  useEffect(() => {
    if (forgotCooldown <= 0) return;
    const t = window.setTimeout(() => setForgotCooldown((c) => Math.max(0, c - 1)), 1000);
    return () => window.clearTimeout(t);
  }, [forgotCooldown]);

  useEffect(() => {
    if (verifyCooldown <= 0) return;
    const t = window.setTimeout(() => setVerifyCooldown((c) => Math.max(0, c - 1)), 1000);
    return () => window.clearTimeout(t);
  }, [verifyCooldown]);

  const hasSessionHint =
    typeof window !== "undefined" &&
    (() => {
      try {
        return window.sessionStorage.getItem("axo_auth_session_hint") === "1";
      } catch {
        return false;
      }
    })();

  const isPlausibleEmail = (raw: string) => /^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(raw.trim());
  const isPlausibleUsername = (raw: string) => /^[a-zA-Z0-9][a-zA-Z0-9._-]{1,63}$/.test(raw.trim());
  const validateLoginIdentifier = (raw: string): string | undefined => {
    const trimmed = raw.trim();
    if (!trimmed) return "Vui lòng nhập email hoặc tên đăng nhập.";
    if (trimmed.includes("@")) {
      return isPlausibleEmail(trimmed) ? undefined : "Địa chỉ email chưa đúng định dạng.";
    }
    return isPlausibleUsername(trimmed)
      ? undefined
      : "Tên đăng nhập chỉ gồm chữ, số và ký tự . _ -.";
  };
  const focusById = (id: string) => {
    if (typeof document !== "undefined") {
      (document.getElementById(id) as HTMLElement | null)?.focus();
    }
  };

  const handleLoginSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (busy || loginBusyRef.current || useAuthStore.getState().busy) return;
    const em = loginEmail.trim();
    const errs: { email?: string; pw?: string } = {};
    const idErr = validateLoginIdentifier(em);
    if (idErr) {
      errs.email = idErr;
    }
    if (!loginPw) {
      errs.pw = "Vui lòng nhập mật khẩu.";
    }
    if (errs.email || errs.pw) {
      setLoginErrors(errs);
      setLoginBanner({ tone: "", text: "" });
      clearError();
      focusById(errs.email ? "login-email-input" : "login-pw-input");
      return;
    }
    setLoginErrors({});
    setLoginBanner({ tone: "", text: "" });
    loginBusyRef.current = true;
    try {
      await login(em, loginPw);
      if (!mountedRef.current) return;
      const currentUser = useAuthStore.getState().user;
      const currentErr = useAuthStore.getState().error;
      if (currentUser) {
        setLoginPw("");
        setShowLoginPw(false);
        if (currentUser.mustChangePassword) {
          setView("reset");
          return;
        }
        const verStatus = useAuthStore.getState().lastVerificationStatus;
        if (
          currentUser.role !== "admin" &&
          !currentUser.emailVerified &&
          (verStatus === "queued" || verStatus === "pending")
        ) {
          setView("verify");
          return;
        }
        void executePostAuthRestorationAndPendingSave(currentUser);
      } else if (currentErr) {
        setLoginBanner({ tone: "warn", text: currentErr });
      }
    } finally {
      loginBusyRef.current = false;
    }
  };

  const handleRegisterSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (busy || regBusyRef.current || useAuthStore.getState().busy) return;
    const nm = regName.trim();
    const em = regEmail.trim();
    const errs: { name?: string; email?: string; pw?: string; pwConfirm?: string } = {};
    if (!nm) {
      errs.name = "Vui lòng nhập tên hiển thị.";
    }
    if (!em) {
      errs.email = "Vui lòng nhập địa chỉ email.";
    } else if (!isPlausibleEmail(em)) {
      errs.email = "Địa chỉ email chưa đúng định dạng.";
    }
    if (!regPw) {
      errs.pw = "Vui lòng tạo mật khẩu.";
    } else if (regPw.length < 8) {
      errs.pw = "Mật khẩu cần có tối thiểu 8 ký tự.";
    }
    if (!regPwConfirm) {
      errs.pwConfirm = "Vui lòng nhập lại mật khẩu.";
    } else if (regPw !== regPwConfirm) {
      errs.pwConfirm = "Mật khẩu xác nhận không khớp.";
    }
    if (errs.name || errs.email || errs.pw || errs.pwConfirm) {
      setRegErrors(errs);
      setRegBanner({ tone: "", text: "" });
      clearError();
      if (errs.name) focusById("reg-name-input");
      else if (errs.email) focusById("reg-email-input");
      else if (errs.pw) focusById("reg-pw-input");
      else focusById("reg-pw-confirm-input");
      return;
    }
    setRegErrors({});
    setRegBanner({ tone: "", text: "" });
    regBusyRef.current = true;
    try {
      const ok = await register({
        email: em,
        displayName: nm,
        password: regPw,
        role: "student",
      });
      if (!mountedRef.current) return;
      const currentUser = useAuthStore.getState().user;
      const currentErr = useAuthStore.getState().error;
      if (ok && currentUser) {
        setRegPw("");
        setRegPwConfirm("");
        setShowRegPw(false);
        setShowRegPwConfirm(false);
        if (currentUser.mustChangePassword) {
          setView("reset");
          return;
        }
        if (
          currentUser.role !== "admin" &&
          !currentUser.emailVerified &&
          useAuthStore.getState().lastVerificationStatus === "queued"
        ) {
          setView("verify");
          return;
        }
        void executePostAuthRestorationAndPendingSave(currentUser);
      } else if (ok && !currentUser) {
        setRegPw("");
        setRegPwConfirm("");
        setRegBanner({
          tone: "neutral",
          text: "Tài khoản đã được tạo. Vui lòng đăng nhập để tiếp tục.",
        });
      } else if (currentErr) {
        setRegBanner({ tone: "warn", text: currentErr });
      }
    } finally {
      regBusyRef.current = false;
    }
  };

  const submitForgotEmail = async (em: string) => {
    if (forgotSendingRef.current || useAuthStore.getState().busy) return;
    const gen = ++forgotSessionGenRef.current;
    recoveryActionAbortRef.current?.abort();
    const controller = new AbortController();
    recoveryActionAbortRef.current = controller;
    forgotSendingRef.current = true;
    try {
      setForgotEmailErr("");
      const res = await requestPasswordReset(em, { signal: controller.signal });
      if (!mountedRef.current || gen !== forgotSessionGenRef.current || res.aborted) return;
      if (res.ok) {
        setAuthResetEmail(em);
        const smtpReady = Boolean(res.smtpConfigured);
        if (smtpReady) {
          setForgotSubmittedEmail(em);
          setForgotStep("otp");
          setForgotCooldown(60);
          setForgotBanner({ tone: "neutral", text: "" });
          requestAnimationFrame(() => focusById("forgot-otp-input"));
        } else {
          setEmailRecoveryAvailable(false);
          setRecoveryUnavailableReason("email_disabled");
          setForgotStep("email");
          setForgotBanner({ tone: "neutral", text: "" });
        }
      } else {
        setForgotBanner({
          tone: "warn",
          text: res.error || res.message || "Không gửi được yêu cầu đặt lại mật khẩu.",
        });
      }
    } finally {
      if (recoveryActionAbortRef.current === controller) {
        recoveryActionAbortRef.current = null;
      }
      forgotSendingRef.current = false;
    }
  };

  const handleForgotSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (
      emailRecoveryAvailable !== true ||
      busy ||
      forgotSendingRef.current ||
      useAuthStore.getState().busy
    ) {
      return;
    }
    const em = forgotEmail.trim();
    if (!em) {
      setForgotEmailErr("Vui lòng nhập địa chỉ email.");
      focusById("forgot-email-input");
      return;
    }
    if (!isPlausibleEmail(em)) {
      setForgotEmailErr("Địa chỉ email chưa đúng định dạng.");
      focusById("forgot-email-input");
      return;
    }
    setForgotOtp("");
    setForgotOtpStatus("idle");
    setForgotOtpError("");
    setForgotGrantToken("");
    forgotOtpBusyRef.current = false;
    forgotVerifySeqRef.current += 1;
    await submitForgotEmail(em);
  };

  const handleVerifyRecoveryOtp = async (codeOverride?: string) => {
    const code = (codeOverride ?? forgotOtp).trim();
    if (
      forgotOtpBusy ||
      forgotOtpBusyRef.current ||
      busy ||
      useAuthStore.getState().busy ||
      !forgotSubmittedEmail
    ) {
      return;
    }
    if (code.length !== 6) {
      setForgotOtpStatus("error");
      setForgotOtpError("Vui lòng nhập đủ 6 chữ số khôi phục.");
      focusById("forgot-otp-input");
      return;
    }
    const seq = ++forgotVerifySeqRef.current;
    const gen = forgotSessionGenRef.current;
    recoveryActionAbortRef.current?.abort();
    const controller = new AbortController();
    recoveryActionAbortRef.current = controller;
    forgotOtpBusyRef.current = true;
    setForgotOtpBusy(true);
    setForgotOtpStatus("verifying");
    setForgotOtpError("");
    try {
      const res = await verifyRecoveryCode(forgotSubmittedEmail, code, {
        signal: controller.signal,
      });
      if (!mountedRef.current || seq !== forgotVerifySeqRef.current || gen !== forgotSessionGenRef.current || res.aborted) {
        return;
      }
      if (res.ok && res.resetToken) {
        setForgotGrantToken(res.resetToken);
        setForgotOtpStatus("verified");
        setForgotBanner({ tone: "neutral", text: "" });
        setForgotStep("new_password");
        setResetPw("");
        setResetPwConfirm("");
        setResetErrors({});
        setResetBanner({ tone: "", text: "" });
        requestAnimationFrame(() => focusById("reset-pw-input"));
        return;
      }
      setForgotOtpStatus("error");
      if (res.rateLimited && res.retryAfterSeconds) {
        setForgotOtpError(
          `${res.error || "Bạn thao tác quá nhanh."} (Thử lại sau ${res.retryAfterSeconds}s).`,
        );
      } else {
        setForgotOtpError(
          res.error || "Mã khôi phục không đúng hoặc đã hết hạn. Vui lòng kiểm tra lại hoặc yêu cầu gửi lại mã mới.",
        );
      }
    } finally {
      if (recoveryActionAbortRef.current === controller) {
        recoveryActionAbortRef.current = null;
      }
      if (seq === forgotVerifySeqRef.current) {
        forgotOtpBusyRef.current = false;
        if (mountedRef.current) {
          setForgotOtpBusy(false);
        }
      }
    }
  };

  const submitResetPassword = async (
    e: React.FormEvent,
    tokenOverride?: string,
    emailOverride?: string,
  ) => {
    e.preventDefault();
    if (busy || resetSendingRef.current || useAuthStore.getState().busy) return;
    const cleanToken = (tokenOverride ?? resetToken).trim();
    const errs: { pw?: string; pwConfirm?: string } = {};
    if (!resetPw) {
      errs.pw = "Vui lòng nhập mật khẩu mới.";
    } else if (resetPw.length < 8) {
      errs.pw = "Mật khẩu mới cần có tối thiểu 8 ký tự.";
    }
    if (!resetPwConfirm) {
      errs.pwConfirm = "Vui lòng nhập lại mật khẩu.";
    } else if (resetPw !== resetPwConfirm) {
      errs.pwConfirm = "Mật khẩu xác nhận không khớp.";
    }
    if (errs.pw || errs.pwConfirm) {
      setResetErrors(errs);
      setResetBanner({ tone: "", text: "" });
      if (errs.pw) focusById("reset-pw-input");
      else focusById("reset-pw-confirm-input");
      return;
    }
    if (!user?.mustChangePassword && !cleanToken) {
      setResetBanner({
        tone: "warn",
        text: "Phiên đặt lại mật khẩu không đầy đủ hoặc đã hết hạn. Vui lòng yêu cầu mã khôi phục mới.",
      });
      return;
    }
    setResetErrors({});
    const targetEmail =
      (emailOverride ?? (tokenFromLink ? undefined : authResetEmail)) || undefined;
    const gen = forgotSessionGenRef.current;
    recoveryActionAbortRef.current?.abort();
    const controller = new AbortController();
    recoveryActionAbortRef.current = controller;
    resetSendingRef.current = true;
    try {
      const res = await resetPassword(cleanToken, resetPw, targetEmail, {
        signal: controller.signal,
      });
      if (!mountedRef.current || res.aborted || (mode === "forgot" && gen !== forgotSessionGenRef.current)) {
        return;
      }
      if (res.ok) {
        const wasForcedChange = Boolean(useAuthStore.getState().user?.mustChangePassword);
        setAuthResetEmail("");
        setResetToken("");
        setResetPw("");
        setResetPwConfirm("");
        setForgotGrantToken("");
        setForgotOtp("");
        setForgotOtpStatus("idle");
        setForgotOtpError("");
        setForgotEmail("");
        setForgotSubmittedEmail("");
        setForgotStep("email");
        if (wasForcedChange && !cleanToken) {
          await useAuthStore.getState().refresh();
          const cur = useAuthStore.getState().user;
          useToastStore.getState().showToast({
            id: "auth-flow-reset-success",
            tone: "success",
            title: "Đặt lại mật khẩu thành công.",
            durationMs: 5200,
          });
          if (cur?.role === "admin") setView("admin");
          else if (cur) {
            useAppStore.getState().setGuestEnteredApp(true);
            goHome();
          } else {
            setView("login");
          }
          return;
        }
        await useAuthStore.getState().refresh();
        if (targetEmail) {
          setLoginEmail(targetEmail);
        }
        useToastStore.getState().showToast({
          id: "auth-flow-reset-success",
          tone: "success",
          title: "Đặt lại mật khẩu thành công. Vui lòng đăng nhập lại.",
          durationMs: 6000,
        });
        setView("login");
      } else {
        setResetBanner({
          tone: "warn",
          text: res.error ?? "Không đặt lại được mật khẩu.",
        });
      }
    } finally {
      if (recoveryActionAbortRef.current === controller) {
        recoveryActionAbortRef.current = null;
      }
      resetSendingRef.current = false;
    }
  };

  const handleAuthBrandExit = () => {
    clearError();
    const curUser = useAuthStore.getState().user;
    if (curUser?.mustChangePassword) {
      return;
    }
    if (!curUser) {
      clearIntendedDestination();
      usePersonalLibraryStore.getState().setPendingAuthSave(null);
      useAppStore.getState().setPendingOpenShareDialog(false);
      useAppStore.getState().setGuestEnteredApp(false);
      useAppStore.getState().openLanding();
      return;
    }
    goHome();
  };

  const authGeoVariant: AuthGeometryVariant =
    mode === "login"
      ? "login"
      : mode === "register"
        ? "register"
        : mode === "forgot" || mode === "reset"
          ? "recovery"
          : "verify";

  const renderTopBar = () => (
    <>
      <div className="auth-top-bar">
        <button
          type="button"
          className="auth-brand-link is-icon-only"
          data-auth-home="1"
          aria-label={`${BRAND_NAME} – Về trang chủ`}
          title={`${BRAND_NAME} – Về trang chủ`}
          onClick={handleAuthBrandExit}
        >
          <IconAxoLogo size={36} />
        </button>
      </div>
      <AuthGeometryBackdrop variant={authGeoVariant} />
    </>
  );

  if ((mode === "login" || mode === "register") && !authResolved && hasSessionHint) {
    return (
      <section
        className="axo-page-view active"
        id={mode === "login" ? "view-login" : "view-register"}
        aria-label="Đang kiểm tra phiên đăng nhập"
      >
        <div className="auth-standalone-shell">
          {renderTopBar()}
          <div className="auth-center-stage">
            <div key={`${mode}-checking`} className="auth-card axo-auth-card-enter">
              <div className="auth-checking-state" id="auth-session-checking" role="status">
                <span className="auth-checking-spinner" aria-hidden="true" />
                <span>Đang kiểm tra phiên đăng nhập...</span>
              </div>
            </div>
          </div>
          <div className="auth-bottom-spacer" />
        </div>
      </section>
    );
  }

  if (mode === "login") {
    const bannerMsg = loginBanner.text || authError || "";
    const bannerTone = loginBanner.tone || (authError ? "warn" : "");
    return (
      <section className="axo-page-view active" id="view-login" aria-label={`Đăng nhập ${BRAND_NAME}`}>
        <div className="auth-standalone-shell">
          {renderTopBar()}
          <div className="auth-center-stage">
            <div key={mode} className="auth-card axo-auth-card-enter">
              <div className="auth-head">
                <h1 className="auth-title">Đăng nhập</h1>
                <p className="auth-subtitle">{`Nhập email hoặc tên đăng nhập và mật khẩu để tiếp tục trên ${BRAND_NAME}.`}</p>
              </div>

              <div
                className={`auth-feedback-banner${bannerTone ? ` ${bannerTone}` : ""}${bannerMsg ? " visible" : ""}`}
                id="login-feedback-banner"
                role={bannerTone === "warn" ? "alert" : "status"}
              >
                {bannerMsg && bannerTone === "warn" && <AuthInlineAlertIcon />}
                <span>{bannerMsg}</span>
              </div>

              <form className="auth-form" id="form-login" noValidate onSubmit={(e) => void handleLoginSubmit(e)}>
                <div className="auth-field">
                  <label className="auth-label" htmlFor="login-email-input">
                    Email hoặc tên đăng nhập
                  </label>
                  <input
                    type="text"
                    inputMode="email"
                    id="login-email-input"
                    className={`auth-input${loginErrors.email ? " is-invalid" : ""}`}
                    placeholder="Nhập email hoặc tên đăng nhập"
                    value={loginEmail}
                    onChange={(e) => {
                      setLoginEmail(e.target.value);
                      if (loginErrors.email) setLoginErrors((p) => ({ ...p, email: undefined }));
                      if (loginBanner.text) setLoginBanner({ tone: "", text: "" });
                      if (authError) clearError();
                    }}
                    onBlur={() => {
                      const em = loginEmail.trim();
                      if (em.length > 0) {
                        const err = validateLoginIdentifier(em);
                        if (err) {
                          setLoginErrors((p) => ({ ...p, email: err }));
                        }
                      }
                    }}
                    aria-invalid={Boolean(loginErrors.email)}
                    aria-describedby={loginErrors.email ? "err-login-email" : undefined}
                    autoComplete="username"
                    autoCapitalize="none"
                    spellCheck={false}
                  />
                  <div
                    className={`field-inline-error${loginErrors.email ? " visible" : ""}`}
                    id="err-login-email"
                    role="alert"
                  >
                    {loginErrors.email && <AuthInlineAlertIcon />}
                    <span>{loginErrors.email}</span>
                  </div>
                </div>

                <div className="auth-field">
                  <div className="auth-label-row">
                    <label className="auth-label" htmlFor="login-pw-input">
                      Mật khẩu
                    </label>
                    <button
                      type="button"
                      className="btn-text-link"
                      id="btn-login-to-forgot"
                      onClick={() => setView("forgot")}
                    >
                      Quên mật khẩu?
                    </button>
                  </div>
                  <div className="auth-input-wrap">
                    <input
                      type={showLoginPw ? "text" : "password"}
                      id="login-pw-input"
                      className={`auth-input has-toggle${loginErrors.pw ? " is-invalid" : ""}`}
                      placeholder="Nhập mật khẩu"
                      value={loginPw}
                      onChange={(e) => {
                        setLoginPw(e.target.value);
                        if (loginErrors.pw) setLoginErrors((p) => ({ ...p, pw: undefined }));
                        if (loginBanner.text) setLoginBanner({ tone: "", text: "" });
                        if (authError) clearError();
                      }}
                      aria-invalid={Boolean(loginErrors.pw)}
                      aria-describedby={loginErrors.pw ? "err-login-pw" : undefined}
                      autoComplete="current-password"
                    />
                    <PwToggleButton
                      id="btn-toggle-login-pw"
                      targetId="login-pw-input"
                      shown={showLoginPw}
                      onToggle={() => setShowLoginPw((v) => !v)}
                    />
                  </div>
                  <div
                    className={`field-inline-error${loginErrors.pw ? " visible" : ""}`}
                    id="err-login-pw"
                    role="alert"
                  >
                    {loginErrors.pw && <AuthInlineAlertIcon />}
                    <span>{loginErrors.pw}</span>
                  </div>
                </div>

                <button
                  type="submit"
                  className={`btn-auth-submit${busy ? " is-loading" : ""}`}
                  id="btn-login-submit"
                  disabled={busy}
                  aria-busy={busy}
                >
                  {busy && <span className="auth-btn-spinner" aria-hidden="true" />}
                  <span>{busy ? "Đang đăng nhập..." : "Đăng nhập"}</span>
                </button>
              </form>

              <div className="auth-footer-Switch">
                <span>Chưa có tài khoản?</span>
                <button
                  type="button"
                  className="btn-text-link"
                  id="btn-login-to-register"
                  onClick={() => setView("register")}
                >
                  Đăng ký
                </button>
              </div>
            </div>
          </div>
          <div className="auth-bottom-spacer" />
        </div>
      </section>
    );
  }

  if (mode === "register") {
    const bannerMsg = regBanner.text || authError || "";
    const bannerTone = regBanner.tone || (authError ? "warn" : "");
    return (
      <section className="axo-page-view active" id="view-register" aria-label={`Tạo tài khoản ${BRAND_NAME}`}>
        <div className="auth-standalone-shell">
          {renderTopBar()}
          <div className="auth-center-stage">
            <div key={mode} className="auth-card axo-auth-card-enter">
              <div className="auth-head">
                <h1 className="auth-title">Tạo tài khoản</h1>
                <p className="auth-subtitle">
                  {`Tạo tài khoản cá nhân để lưu lịch sử dựng hình và sử dụng đầy đủ tính năng của ${BRAND_NAME}.`}
                </p>
              </div>

              <div
                className={`auth-feedback-banner${bannerTone ? ` ${bannerTone}` : ""}${bannerMsg ? " visible" : ""}`}
                id="register-feedback-banner"
                role={bannerTone === "warn" ? "alert" : "status"}
              >
                {bannerMsg && bannerTone === "warn" && <AuthInlineAlertIcon />}
                <span>{bannerMsg}</span>
              </div>

              <form className="auth-form" id="form-register" noValidate onSubmit={(e) => void handleRegisterSubmit(e)}>
                <div className="auth-field">
                  <label className="auth-label" htmlFor="reg-name-input">
                    Tên hiển thị
                  </label>
                  <input
                    type="text"
                    id="reg-name-input"
                    className={`auth-input${regErrors.name ? " is-invalid" : ""}`}
                    placeholder="Nhập tên của bạn"
                    value={regName}
                    onChange={(e) => {
                      setRegName(e.target.value);
                      if (regErrors.name) setRegErrors((p) => ({ ...p, name: undefined }));
                      if (regBanner.text) setRegBanner({ tone: "", text: "" });
                      if (authError) clearError();
                    }}
                    aria-invalid={Boolean(regErrors.name)}
                    aria-describedby={regErrors.name ? "err-reg-name" : undefined}
                    autoComplete="name"
                  />
                  <div
                    className={`field-inline-error${regErrors.name ? " visible" : ""}`}
                    id="err-reg-name"
                    role="alert"
                  >
                    {regErrors.name && <AuthInlineAlertIcon />}
                    <span>{regErrors.name}</span>
                  </div>
                </div>

                <div className="auth-field">
                  <label className="auth-label" htmlFor="reg-email-input">
                    Email
                  </label>
                  <input
                    type="email"
                    id="reg-email-input"
                    className={`auth-input${regErrors.email ? " is-invalid" : ""}`}
                    placeholder="Nhập địa chỉ email"
                    value={regEmail}
                    onChange={(e) => {
                      setRegEmail(e.target.value);
                      if (regErrors.email) setRegErrors((p) => ({ ...p, email: undefined }));
                      if (regBanner.text) setRegBanner({ tone: "", text: "" });
                      if (authError) clearError();
                    }}
                    onBlur={() => {
                      const em = regEmail.trim();
                      if (em.length > 0 && !isPlausibleEmail(em)) {
                        setRegErrors((p) => ({ ...p, email: "Địa chỉ email chưa đúng định dạng." }));
                      }
                    }}
                    aria-invalid={Boolean(regErrors.email)}
                    aria-describedby={regErrors.email ? "err-reg-email" : undefined}
                    autoComplete="email"
                  />
                  <div
                    className={`field-inline-error${regErrors.email ? " visible" : ""}`}
                    id="err-reg-email"
                    role="alert"
                  >
                    {regErrors.email && <AuthInlineAlertIcon />}
                    <span>{regErrors.email}</span>
                  </div>
                </div>

                <div className="auth-field">
                  <div className="auth-label-row">
                    <label className="auth-label" htmlFor="reg-pw-input">
                      Mật khẩu
                    </label>
                    <span className="auth-field-meta-hint" id="hint-reg-pw">
                      Tối thiểu 8 ký tự
                    </span>
                  </div>
                  <div className="auth-input-wrap">
                    <input
                      type={showRegPw ? "text" : "password"}
                      id="reg-pw-input"
                      className={`auth-input has-toggle${regErrors.pw ? " is-invalid" : ""}`}
                      placeholder="Tạo mật khẩu"
                      value={regPw}
                      onChange={(e) => {
                        setRegPw(e.target.value);
                        if (regErrors.pw) setRegErrors((p) => ({ ...p, pw: undefined }));
                        if (regBanner.text) setRegBanner({ tone: "", text: "" });
                        if (authError) clearError();
                      }}
                      onBlur={() => {
                        if (regPw.length > 0 && regPw.length < 8) {
                          setRegErrors((p) => ({ ...p, pw: "Mật khẩu cần có tối thiểu 8 ký tự." }));
                        }
                      }}
                      aria-invalid={Boolean(regErrors.pw)}
                      aria-describedby={regErrors.pw ? "hint-reg-pw err-reg-pw" : "hint-reg-pw"}
                      autoComplete="new-password"
                    />
                    <PwToggleButton
                      id="btn-toggle-reg-pw"
                      targetId="reg-pw-input"
                      shown={showRegPw}
                      onToggle={() => setShowRegPw((v) => !v)}
                    />
                  </div>
                  <div
                    className={`field-inline-error${regErrors.pw ? " visible" : ""}`}
                    id="err-reg-pw"
                    role="alert"
                  >
                    {regErrors.pw && <AuthInlineAlertIcon />}
                    <span>{regErrors.pw}</span>
                  </div>
                </div>

                <div className="auth-field">
                  <label className="auth-label" htmlFor="reg-pw-confirm-input">
                    Xác nhận mật khẩu
                  </label>
                  <div className="auth-input-wrap">
                    <input
                      type={showRegPwConfirm ? "text" : "password"}
                      id="reg-pw-confirm-input"
                      className={`auth-input has-toggle${regErrors.pwConfirm ? " is-invalid" : ""}`}
                      placeholder="Nhập lại mật khẩu"
                      value={regPwConfirm}
                      onChange={(e) => {
                        setRegPwConfirm(e.target.value);
                        if (regErrors.pwConfirm)
                          setRegErrors((p) => ({ ...p, pwConfirm: undefined }));
                        if (regBanner.text) setRegBanner({ tone: "", text: "" });
                        if (authError) clearError();
                      }}
                      onBlur={() => {
                        if (regPwConfirm.length > 0 && regPw !== regPwConfirm) {
                          setRegErrors((p) => ({ ...p, pwConfirm: "Mật khẩu xác nhận không khớp." }));
                        }
                      }}
                      aria-invalid={Boolean(regErrors.pwConfirm)}
                      aria-describedby={regErrors.pwConfirm ? "err-reg-pw-confirm" : undefined}
                      autoComplete="new-password"
                    />
                    <PwToggleButton
                      id="btn-toggle-reg-pw-confirm"
                      targetId="reg-pw-confirm-input"
                      shown={showRegPwConfirm}
                      onToggle={() => setShowRegPwConfirm((v) => !v)}
                    />
                  </div>
                  <div
                    className={`field-inline-error${regErrors.pwConfirm ? " visible" : ""}`}
                    id="err-reg-pw-confirm"
                    role="alert"
                  >
                    {regErrors.pwConfirm && <AuthInlineAlertIcon />}
                    <span>{regErrors.pwConfirm}</span>
                  </div>
                </div>

                <button
                  type="submit"
                  className={`btn-auth-submit${busy ? " is-loading" : ""}`}
                  id="btn-register-submit"
                  disabled={busy}
                  aria-busy={busy}
                >
                  {busy && <span className="auth-btn-spinner" aria-hidden="true" />}
                  <span>{busy ? "Đang tạo tài khoản..." : "Tạo tài khoản"}</span>
                </button>
              </form>

              <div className="auth-footer-Switch">
                <span>Đã có tài khoản?</span>
                <button
                  type="button"
                  className="btn-text-link"
                  id="btn-reg-to-login"
                  onClick={() => setView("login")}
                >
                  Đăng nhập
                </button>
              </div>
            </div>
          </div>
          <div className="auth-bottom-spacer" />
        </div>
      </section>
    );
  }

  const renderNewPasswordForm = (options: {
    token: string;
    email?: string;
    onRequestNewRecovery?: () => void;
    requestNewLabel?: string;
  }) => (
    <form
      className="auth-form"
      id="reset-valid-box"
      noValidate
      onSubmit={(e) => void submitResetPassword(e, options.token, options.email)}
    >
      <div
        className={`auth-feedback-banner${resetBanner.tone ? ` ${resetBanner.tone}` : ""}${resetBanner.text ? " visible" : ""}`}
        id="reset-success-banner"
        role={resetBanner.tone === "warn" ? "alert" : "status"}
      >
        {resetBanner.tone === "warn" && <AuthInlineAlertIcon />}
        <span>{resetBanner.text}</span>
      </div>

      {resetBanner.tone === "warn" && options.onRequestNewRecovery && (
        <div className="auth-step-actions">
          <button
            type="button"
            className="btn-text-link"
            id="btn-reset-request-new-link"
            onClick={options.onRequestNewRecovery}
          >
            {options.requestNewLabel || "Yêu cầu mã khôi phục mới →"}
          </button>
        </div>
      )}

      <div className="auth-field">
        <div className="auth-label-row">
          <label className="auth-label" htmlFor="reset-pw-input">
            Mật khẩu mới
          </label>
          <span className="auth-field-meta-hint" id="hint-reset-pw">
            Tối thiểu 8 ký tự
          </span>
        </div>
        <div className="auth-input-wrap">
          <input
            type={showResetPw ? "text" : "password"}
            id="reset-pw-input"
            className={`auth-input has-toggle${resetErrors.pw ? " is-invalid" : ""}`}
            placeholder="Tạo mật khẩu mới"
            value={resetPw}
            onChange={(e) => {
              setResetPw(e.target.value);
              if (resetErrors.pw) setResetErrors((p) => ({ ...p, pw: undefined }));
              if (resetBanner.text) setResetBanner({ tone: "", text: "" });
            }}
            aria-invalid={Boolean(resetErrors.pw)}
            aria-describedby={resetErrors.pw ? "hint-reset-pw err-reset-pw" : "hint-reset-pw"}
            autoComplete="new-password"
          />
          <PwToggleButton
            id="btn-toggle-reset-pw"
            targetId="reset-pw-input"
            shown={showResetPw}
            onToggle={() => setShowResetPw((v) => !v)}
          />
        </div>
        <div
          className={`field-inline-error${resetErrors.pw ? " visible" : ""}`}
          id="err-reset-pw"
          role="alert"
        >
          {resetErrors.pw && <AuthInlineAlertIcon />}
          <span>{resetErrors.pw}</span>
        </div>
      </div>

      <div className="auth-field">
        <label className="auth-label" htmlFor="reset-pw-confirm-input">
          Xác nhận mật khẩu
        </label>
        <div className="auth-input-wrap">
          <input
            type={showResetPwConfirm ? "text" : "password"}
            id="reset-pw-confirm-input"
            className={`auth-input has-toggle${resetErrors.pwConfirm ? " is-invalid" : ""}`}
            placeholder="Nhập lại mật khẩu"
            value={resetPwConfirm}
            onChange={(e) => {
              setResetPwConfirm(e.target.value);
              if (resetErrors.pwConfirm) setResetErrors((p) => ({ ...p, pwConfirm: undefined }));
              if (resetBanner.text) setResetBanner({ tone: "", text: "" });
            }}
            aria-invalid={Boolean(resetErrors.pwConfirm)}
            aria-describedby={resetErrors.pwConfirm ? "err-reset-pw-confirm" : undefined}
            autoComplete="new-password"
          />
          <PwToggleButton
            id="btn-toggle-reset-pw-confirm"
            targetId="reset-pw-confirm-input"
            shown={showResetPwConfirm}
            onToggle={() => setShowResetPwConfirm((v) => !v)}
          />
        </div>
        <div
          className={`field-inline-error${resetErrors.pwConfirm ? " visible" : ""}`}
          id="err-reset-pw-confirm"
          role="alert"
        >
          {resetErrors.pwConfirm && <AuthInlineAlertIcon />}
          <span>{resetErrors.pwConfirm}</span>
        </div>
      </div>

      <button
        type="submit"
        className={`btn-auth-submit${busy ? " is-loading" : ""}`}
        id="btn-reset-submit"
        disabled={busy}
        aria-busy={busy}
      >
        {busy && <span className="auth-btn-spinner" aria-hidden="true" />}
        <span>{busy ? "Đang cập nhật..." : "Đặt lại mật khẩu"}</span>
      </button>
    </form>
  );

  if (mode === "activate") {
    const handleActivateSubmit = async (e: React.FormEvent) => {
      e.preventDefault();
      if (busy || activateBusyRef.current || useAuthStore.getState().busy || !activateToken) return;
      const errs: { pw?: string; pwConfirm?: string } = {};
      if (!activatePw) {
        errs.pw = "Vui lòng nhập mật khẩu mới.";
      } else if (activatePw.length < 8) {
        errs.pw = "Mật khẩu cần có tối thiểu 8 ký tự.";
      }
      if (!activatePwConfirm) {
        errs.pwConfirm = "Vui lòng nhập lại mật khẩu.";
      } else if (activatePw !== activatePwConfirm) {
        errs.pwConfirm = "Mật khẩu xác nhận không khớp.";
      }
      if (errs.pw || errs.pwConfirm) {
        setActivateErrors(errs);
        setActivateBanner({ tone: "", text: "" });
        focusById(errs.pw ? "activate-pw-input" : "activate-pw-confirm-input");
        return;
      }
      setActivateErrors({});
      activateBusyRef.current = true;
      try {
        const res = await activateAccount(activateToken, activatePw);
        if (!mountedRef.current) return;
        if (res.ok) {
          setActivatePw("");
          setActivatePwConfirm("");
          useToastStore.getState().showToast({
            id: "auth-flow-activate-success",
            tone: "success",
            title: "Kích hoạt tài khoản thành công. Vui lòng đăng nhập để bắt đầu.",
            durationMs: 6000,
          });
          setView("login");
        } else {
          setActivateBanner({
            tone: "warn",
            text: res.error ?? "Không kích hoạt được tài khoản.",
          });
        }
      } finally {
        activateBusyRef.current = false;
      }
    };

    const missingActivateToken = !activateToken;
    return (
      <section className="axo-page-view active" id="view-activate" aria-label={`Kích hoạt tài khoản ${BRAND_NAME}`}>
        <div className="auth-standalone-shell">
          {renderTopBar()}
          <div className="auth-center-stage">
            <div key={mode} className="auth-card axo-auth-card-enter">
              <div className="auth-head">
                <h1 className="auth-title">Kích hoạt tài khoản</h1>
                <p className="auth-subtitle">
                  {`Thiết lập mật khẩu đăng nhập lần đầu để kích hoạt tài khoản ${BRAND_NAME}.`}
                </p>
              </div>

              {missingActivateToken ? (
                <>
                  <div className="auth-feedback-banner warn visible" id="activate-error-banner" role="alert">
                    <AuthInlineAlertIcon />
                    <span>
                      Liên kết kích hoạt không đầy đủ hoặc không hợp lệ. Vui lòng mở lại liên kết trong email hoặc liên hệ Quản trị viên.
                    </span>
                  </div>
                  <button
                    type="button"
                    className="btn-auth-submit"
                    id="btn-activate-to-login"
                    onClick={() => setView("login")}
                  >
                    <span>Quay về Đăng nhập</span>
                  </button>
                </>
              ) : (
                <form className="auth-form" id="form-activate" noValidate onSubmit={(e) => void handleActivateSubmit(e)}>
                  <div
                    className={`auth-feedback-banner${activateBanner.tone ? ` ${activateBanner.tone}` : ""}${activateBanner.text ? " visible" : ""}`}
                    id="activate-feedback-banner"
                    role={activateBanner.tone === "warn" ? "alert" : "status"}
                  >
                    {activateBanner.tone === "warn" && <AuthInlineAlertIcon />}
                    <span>{activateBanner.text}</span>
                  </div>
                  <div className="auth-field">
                    <div className="auth-label-row">
                      <label className="auth-label" htmlFor="activate-pw-input">
                        Mật khẩu mới
                      </label>
                      <span className="auth-field-meta-hint" id="hint-activate-pw">
                        Tối thiểu 8 ký tự
                      </span>
                    </div>
                    <div className="auth-input-wrap">
                      <input
                        type={showActivatePw ? "text" : "password"}
                        id="activate-pw-input"
                        className={`auth-input has-toggle${activateErrors.pw ? " is-invalid" : ""}`}
                        placeholder="Tạo mật khẩu đăng nhập"
                        value={activatePw}
                        onChange={(e) => {
                          setActivatePw(e.target.value);
                          if (activateErrors.pw) setActivateErrors((p) => ({ ...p, pw: undefined }));
                        }}
                        aria-invalid={Boolean(activateErrors.pw)}
                        aria-describedby={activateErrors.pw ? "hint-activate-pw err-activate-pw" : "hint-activate-pw"}
                        autoComplete="new-password"
                      />
                      <PwToggleButton
                        id="btn-toggle-activate-pw"
                        targetId="activate-pw-input"
                        shown={showActivatePw}
                        onToggle={() => setShowActivatePw((v) => !v)}
                      />
                    </div>
                    <div
                      className={`field-inline-error${activateErrors.pw ? " visible" : ""}`}
                      id="err-activate-pw"
                      role="alert"
                    >
                      {activateErrors.pw && <AuthInlineAlertIcon />}
                      <span>{activateErrors.pw}</span>
                    </div>
                  </div>
                  <div className="auth-field">
                    <label className="auth-label" htmlFor="activate-pw-confirm-input">
                      Xác nhận mật khẩu
                    </label>
                    <div className="auth-input-wrap">
                      <input
                        type={showActivatePwConfirm ? "text" : "password"}
                        id="activate-pw-confirm-input"
                        className={`auth-input has-toggle${activateErrors.pwConfirm ? " is-invalid" : ""}`}
                        placeholder="Nhập lại mật khẩu"
                        value={activatePwConfirm}
                        onChange={(e) => {
                          setActivatePwConfirm(e.target.value);
                          if (activateErrors.pwConfirm) setActivateErrors((p) => ({ ...p, pwConfirm: undefined }));
                        }}
                        aria-invalid={Boolean(activateErrors.pwConfirm)}
                        aria-describedby={activateErrors.pwConfirm ? "err-activate-pw-confirm" : undefined}
                        autoComplete="new-password"
                      />
                      <PwToggleButton
                        id="btn-toggle-activate-pw-confirm"
                        targetId="activate-pw-confirm-input"
                        shown={showActivatePwConfirm}
                        onToggle={() => setShowActivatePwConfirm((v) => !v)}
                      />
                    </div>
                    <div
                      className={`field-inline-error${activateErrors.pwConfirm ? " visible" : ""}`}
                      id="err-activate-pw-confirm"
                      role="alert"
                    >
                      {activateErrors.pwConfirm && <AuthInlineAlertIcon />}
                      <span>{activateErrors.pwConfirm}</span>
                    </div>
                  </div>
                  <button
                    type="submit"
                    className={`btn-auth-submit${busy ? " is-loading" : ""}`}
                    id="btn-activate-submit"
                    disabled={busy}
                    aria-busy={busy}
                  >
                    {busy && <span className="auth-btn-spinner" aria-hidden="true" />}
                    <span>{busy ? "Đang kích hoạt..." : "Kích hoạt tài khoản"}</span>
                  </button>
                </form>
              )}

              {!missingActivateToken && (
                <div className="auth-footer-Switch">
                  <button
                    type="button"
                    className="btn-text-link"
                    id="btn-activate-to-login"
                    onClick={() => setView("login")}
                  >
                    ← Quay về Đăng nhập
                  </button>
                </div>
              )}
            </div>
          </div>
          <div className="auth-bottom-spacer" />
        </div>
      </section>
    );
  }

  if (mode === "verify") {
    const continueAfterVerify = (allowDeferred = false) => {
      const current = useAuthStore.getState().user;
      if (!current) {
        setView("login");
      } else {
        if (allowDeferred) {
          useAuthStore.setState({ lastVerificationStatus: null });
        }
        void executePostAuthRestorationAndPendingSave(current, {
          allowDeferredVerify: allowDeferred,
        });
      }
    };
    const handleVerifyLink = async () => {
      if (busy || verifyLinkBusyRef.current || useAuthStore.getState().busy || !verifyToken) return;
      verifyLinkBusyRef.current = true;
      try {
        const res = await verifyEmail(verifyToken);
        if (!mountedRef.current) return;
        if (res.ok) {
          useToastStore.getState().showToast({
            id: "auth-flow-verify-success",
            tone: "success",
            title: "Xác minh email thành công.",
            durationMs: 5500,
          });
          continueAfterVerify();
        } else {
          setVerifyState("failed");
          setVerifyMessage(res.error ?? "Không xác minh được địa chỉ email.");
        }
      } finally {
        verifyLinkBusyRef.current = false;
      }
    };
    const handleVerifyOtp = async (codeOverride?: string) => {
      const code = (codeOverride ?? verifyOtp).trim();
      if (busy || verifyOtpBusy || verifyOtpBusyRef.current || !user) return;
      if (code.length !== 6) {
        setVerifyOtpStatus("error");
        setVerifyOtpError("Vui lòng nhập đủ 6 chữ số xác minh.");
        focusById("verify-otp-input");
        return;
      }
      const seq = ++verifySeqRef.current;
      verifyOtpBusyRef.current = true;
      setVerifyOtpBusy(true);
      setVerifyOtpStatus("verifying");
      setVerifyOtpError("");
      setResendNote(null);
      try {
        const res = await verifyEmail({ code, email: user.email });
        if (!mountedRef.current || seq !== verifySeqRef.current) return;
        if (res.ok) {
          setVerifyOtpStatus("verified");
          useToastStore.getState().showToast({
            id: "auth-flow-verify-success",
            tone: "success",
            title: "Xác minh email thành công.",
            durationMs: 5500,
          });
          continueAfterVerify();
        } else {
          setVerifyOtpStatus("error");
          if (res.rateLimited && res.retryAfterSeconds) {
            setVerifyOtpError(
              `${res.error || "Bạn thao tác quá nhanh."} (Thử lại sau ${res.retryAfterSeconds}s).`,
            );
          } else {
            setVerifyOtpError(res.error ?? "Mã xác minh không đúng hoặc đã hết hạn.");
          }
        }
      } finally {
        if (seq === verifySeqRef.current) {
          verifyOtpBusyRef.current = false;
          if (mountedRef.current) {
            setVerifyOtpBusy(false);
          }
        }
      }
    };
    const handleResend = async () => {
      if (busy || verifyOtpBusy || verifyResending || verifyResendBusyRef.current || verifyCooldown > 0) return;
      verifyResendBusyRef.current = true;
      setVerifyResending(true);
      verifySeqRef.current += 1;
      verifyOtpBusyRef.current = false;
      setVerifyOtpBusy(false);
      setVerifyOtp("");
      setVerifyOtpStatus("idle");
      setVerifyOtpError("");
      setVerifyResetTrigger((c) => c + 1);
      try {
        const res = await resendVerification();
        if (!mountedRef.current) return;
        if (res.status === "queued") {
          setVerifyToken("");
          setVerifyState("idle");
          setVerifyMessage("");
          setVerifyCooldown(60);
          setResendNote(null);
          requestAnimationFrame(() => focusById("verify-otp-input"));
        } else if (res.status === "already_verified") {
          useToastStore.getState().showToast({
            id: "auth-flow-verify-success",
            tone: "success",
            title: "Địa chỉ email của bạn đã được xác minh.",
            durationMs: 5200,
          });
          continueAfterVerify();
        } else if (res.status === "throttled") {
          setVerifyCooldown(res.retryAfterSeconds ?? 60);
          setResendNote({
            tone: "warn",
            text: res.error ?? "Bạn vừa yêu cầu gửi thư xác minh. Vui lòng đợi một chút rồi thử lại.",
          });
        } else if (res.status === "unavailable") {
          setResendNote({ tone: "warn", text: "Hệ thống hiện chưa gửi được email. Vui lòng thử lại sau." });
        } else {
          setResendNote({ tone: "warn", text: res.error ?? "Không gửi lại được email xác minh." });
        }
      } finally {
        verifyResendBusyRef.current = false;
        if (mountedRef.current) {
          setVerifyResending(false);
        }
      }
    };
    const canResend = Boolean(user && user.role !== "admin" && !user.emailVerified);
    const isCheckInboxMode = !verifyToken && verifyState === "idle" && canResend;
    const missingToken = !verifyToken && verifyState === "idle" && !canResend;
    return (
      <section className="axo-page-view active" id="view-verify" aria-label={`Xác minh email ${BRAND_NAME}`}>
        <div className="auth-standalone-shell">
          {renderTopBar()}
          <div className="auth-center-stage">
            <div key={mode} className="auth-card axo-auth-card-enter">
              <div className="auth-head">
                <h1 className="auth-title">
                  {isCheckInboxMode ? "Xác minh địa chỉ email" : "Xác minh email"}
                </h1>
                <p className="auth-subtitle">
                  {verifyState === "done"
                    ? "Địa chỉ email của bạn đã được xác minh."
                    : isCheckInboxMode
                      ? "Nhập mã 6 chữ số đã gửi tới địa chỉ email của bạn."
                      : `Xác nhận rằng bạn sở hữu địa chỉ email của tài khoản ${BRAND_NAME}.`}
                </p>
              </div>

              {verifyState === "done" && (
                <>
                  <div className="auth-feedback-banner neutral visible" id="verify-success-banner" role="status">
                    <span>Xác minh thành công. Bạn có thể dùng email này để khôi phục mật khẩu khi cần.</span>
                  </div>
                  <button type="button" className="btn-auth-submit" id="btn-verify-continue" onClick={() => continueAfterVerify(true)}>
                    <span>{user ? `Tiếp tục vào ${BRAND_NAME}` : "Đăng nhập"}</span>
                  </button>
                </>
              )}

              {isCheckInboxMode && user && (
                <div className="auth-step-panel" id="verify-check-inbox-box" tabIndex={-1}>
                  <p className="auth-otp-email-text" id="verify-target-email">
                    {user.email}
                  </p>
                  <VerificationCodeInput
                    id="verify-otp-input"
                    label="Mã xác minh 6 chữ số"
                    value={verifyOtp}
                    status={verifyOtpStatus}
                    errorMessage={verifyOtpError}
                    helperText="Mã có hiệu lực trong 15 phút."
                    statusMessage={
                      verifyOtpStatus === "verifying"
                        ? "Đang xác minh email..."
                        : verifyOtpStatus === "verified"
                          ? "Xác minh thành công. Đang chuyển trang..."
                          : undefined
                    }
                    disabled={busy || verifyOtpBusy}
                    autoFocus
                    resetTrigger={verifyResetTrigger}
                    onChange={(next) => {
                      setVerifyOtp(next);
                      if (verifyOtpStatus === "error") {
                        setVerifyOtpStatus("idle");
                        setVerifyOtpError("");
                      }
                    }}
                    onComplete={(code) => void handleVerifyOtp(code)}
                  />
                  {resendNote && resendNote.tone === "warn" && (
                    <div
                      className="auth-feedback-banner warn visible"
                      id="verify-resend-note"
                      role="alert"
                    >
                      <AuthInlineAlertIcon />
                      <span>{resendNote.text}</span>
                    </div>
                  )}
                  <div className="auth-step-actions">
                    <button
                      type="button"
                      className={`btn-auth-submit${verifyOtpBusy ? " is-loading" : ""}`}
                      id="btn-verify-otp-submit"
                      disabled={busy || verifyOtpBusy || verifyOtp.length !== 6}
                      aria-busy={verifyOtpBusy}
                      onClick={() => void handleVerifyOtp()}
                    >
                      {verifyOtpBusy && <span className="auth-btn-spinner" aria-hidden="true" />}
                      <span>{verifyOtpBusy ? "Đang xác minh..." : "Xác nhận mã"}</span>
                    </button>
                    <div className="auth-resend-row">
                      <span className="auth-resend-label">Không nhận được mã?</span>
                      <button
                        type="button"
                        className="auth-resend-btn"
                        id="btn-verify-resend"
                        disabled={busy || verifyOtpBusy || verifyResending || verifyCooldown > 0}
                        aria-busy={busy || verifyResending}
                        onClick={() => void handleResend()}
                      >
                        {busy || verifyResending
                          ? "Đang gửi..."
                          : verifyCooldown > 0
                            ? `Gửi lại sau ${verifyCooldown}s`
                            : "Gửi lại mã"}
                      </button>
                    </div>
                  </div>
                  <div className="auth-footer-Switch">
                    <button
                      type="button"
                      className="btn-text-link"
                      id="btn-verify-continue"
                      onClick={() => continueAfterVerify(true)}
                    >
                      {`Để sau, tiếp tục vào ${BRAND_NAME} →`}
                    </button>
                  </div>
                </div>
              )}

              {(verifyState === "failed" || missingToken) && (
                <>
                  <div className="auth-feedback-banner warn visible" id="verify-error-banner" role="alert">
                    <AuthInlineAlertIcon />
                    <span>
                      {missingToken
                        ? "Liên kết xác minh không đầy đủ. Vui lòng mở lại liên kết trong email."
                        : verifyMessage}
                    </span>
                  </div>
                  {resendNote && (
                    <div
                      className={`auth-feedback-banner ${resendNote.tone} visible`}
                      id="verify-resend-note"
                      role={resendNote.tone === "warn" ? "alert" : "status"}
                    >
                      <span>{resendNote.text}</span>
                    </div>
                  )}
                  {canResend ? (
                    <>
                      <button
                        type="button"
                        className="btn-auth-submit"
                        id="btn-verify-resend"
                        disabled={busy || verifyCooldown > 0}
                        onClick={() => void handleResend()}
                      >
                        <span>
                          {verifyCooldown > 0
                            ? `Gửi lại mã xác minh (${verifyCooldown}s)`
                            : "Gửi lại mã xác minh"}
                        </span>
                      </button>
                      {user && (
                        <button
                          type="button"
                          className="btn-text-link"
                          id="btn-verify-continue"
                          onClick={() => continueAfterVerify(true)}
                        >
                          <span>{`Tiếp tục vào ${BRAND_NAME}`}</span>
                        </button>
                      )}
                    </>
                  ) : (
                    <button type="button" className="btn-auth-submit" id="btn-verify-continue" onClick={() => continueAfterVerify(true)}>
                      <span>{user ? `Tiếp tục vào ${BRAND_NAME}` : "Đăng nhập"}</span>
                    </button>
                  )}
                </>
              )}

              {verifyState === "idle" && !missingToken && !isCheckInboxMode && (
                <button
                  type="button"
                  className={`btn-auth-submit${busy ? " is-loading" : ""}`}
                  id="btn-verify-submit"
                  disabled={busy}
                  aria-busy={busy}
                  onClick={() => void handleVerifyLink()}
                >
                  {busy && <span className="auth-btn-spinner" aria-hidden="true" />}
                  <span>{busy ? "Đang xác minh..." : "Xác minh email"}</span>
                </button>
              )}
            </div>
          </div>
          <div className="auth-bottom-spacer" />
        </div>
      </section>
    );
  }

  if (mode === "forgot") {
    const recoveryChecking = emailRecoveryAvailable === null;
    const recoveryDisabled = emailRecoveryAvailable === false;
    const isBackendUnreachable = recoveryDisabled && recoveryUnavailableReason === "backend_unreachable";
    const isOtpStep = emailRecoveryAvailable === true && forgotStep === "otp";
    const isNewPasswordStep = emailRecoveryAvailable === true && forgotStep === "new_password";
    const isEmailStep = emailRecoveryAvailable === true && forgotStep === "email";

    return (
      <section className="axo-page-view active" id="view-forgot" aria-label={`Quên mật khẩu ${BRAND_NAME}`}>
        <div className="auth-standalone-shell">
          {renderTopBar()}
          <div className="auth-center-stage">
            <div key={mode} className="auth-card axo-auth-card-enter">
              <div className="auth-head">
                <h1 className="auth-title">
                  {isOtpStep
                    ? "Nhập mã khôi phục"
                    : isNewPasswordStep
                      ? "Tạo mật khẩu mới"
                      : "Quên mật khẩu?"}
                </h1>
                {!isBackendUnreachable && (
                  <p className="auth-subtitle">
                    {recoveryChecking
                      ? "Đang kiểm tra trạng thái khôi phục mật khẩu của hệ thống."
                      : recoveryDisabled
                        ? "Khôi phục mật khẩu qua email hiện chưa khả dụng trên hệ thống này."
                        : isOtpStep
                          ? "Nếu email đủ điều kiện khôi phục, bạn sẽ nhận được mã gồm 6 chữ số."
                          : isNewPasswordStep
                            ? `Thiết lập mật khẩu mới cho tài khoản ${BRAND_NAME} của bạn.`
                            : "Nhập địa chỉ email tài khoản để nhận mã khôi phục gồm 6 chữ số."}
                  </p>
                )}
              </div>

              {recoveryChecking && (
                <>
                  <div className="auth-checking-state" id="forgot-checking-state" role="status">
                    <span className="auth-checking-spinner" aria-hidden="true" />
                    <span>Đang kiểm tra trạng thái khôi phục...</span>
                  </div>
                  <div className="auth-footer-Switch">
                    <button
                      type="button"
                      className="btn-text-link"
                      id="btn-forgot-to-login"
                      onClick={() => setView("login")}
                    >
                      ← Quay về Đăng nhập
                    </button>
                  </div>
                </>
              )}

              {recoveryDisabled && (
                <>
                  <div className="auth-recovery-notice" id="forgot-unavailable-note" role="status">
                    <span className="auth-recovery-notice-icon" aria-hidden="true">
                      <AuthInfoIcon />
                    </span>
                    <div className="auth-recovery-notice-body">
                      {!isBackendUnreachable && (
                        <p className="auth-recovery-notice-title">
                          Tính năng gửi email khôi phục chưa được bật
                        </p>
                      )}
                      <p className="auth-recovery-notice-copy">
                        {isBackendUnreachable
                          ? "Dịch vụ khôi phục mật khẩu hiện chưa khả dụng. Vui lòng thử lại sau."
                          : "Hệ thống hiện chưa hỗ trợ gửi mã đặt lại mật khẩu tự động qua email. Vui lòng liên hệ giáo viên hoặc quản trị viên hệ thống để được hỗ trợ đặt lại mật khẩu."}
                      </p>
                    </div>
                  </div>

                  <button
                    type="button"
                    className="btn-auth-submit"
                    id="btn-forgot-to-login"
                    onClick={() => setView("login")}
                  >
                    <span>Quay về Đăng nhập</span>
                  </button>
                </>
              )}

              {isEmailStep && (
                <>
                  {forgotBanner.text && (
                    <div
                      className={`auth-feedback-banner ${forgotBanner.tone || "neutral"} visible`}
                      id="forgot-feedback-banner"
                      role={forgotBanner.tone === "warn" ? "alert" : "status"}
                    >
                      {forgotBanner.tone === "warn" && <AuthInlineAlertIcon />}
                      <span>{forgotBanner.text}</span>
                    </div>
                  )}

                  <form className="auth-form" id="form-forgot" noValidate onSubmit={(e) => void handleForgotSubmit(e)}>
                    <div className="auth-field">
                      <label className="auth-label" htmlFor="forgot-email-input">
                        Email
                      </label>
                      <input
                        type="email"
                        id="forgot-email-input"
                        className={`auth-input${forgotEmailErr ? " is-invalid" : ""}`}
                        placeholder="Nhập địa chỉ email"
                        value={forgotEmail}
                        onChange={(e) => {
                          setForgotEmail(e.target.value);
                          if (forgotEmailErr) setForgotEmailErr("");
                          if (forgotBanner.text) setForgotBanner({ tone: "neutral", text: "" });
                        }}
                        onBlur={() => {
                          const em = forgotEmail.trim();
                          if (em.length > 0 && !isPlausibleEmail(em)) {
                            setForgotEmailErr("Địa chỉ email chưa đúng định dạng.");
                          }
                        }}
                        aria-invalid={Boolean(forgotEmailErr)}
                        aria-describedby={forgotEmailErr ? "err-forgot-email" : undefined}
                        autoComplete="email"
                        disabled={busy}
                      />
                      <div
                        className={`field-inline-error${forgotEmailErr ? " visible" : ""}`}
                        id="err-forgot-email"
                        role="alert"
                      >
                        {forgotEmailErr && <AuthInlineAlertIcon />}
                        <span>{forgotEmailErr}</span>
                      </div>
                    </div>

                    <button
                      type="submit"
                      className={`btn-auth-submit${busy ? " is-loading" : ""}`}
                      id="btn-forgot-submit"
                      disabled={busy}
                      aria-busy={busy}
                    >
                      {busy && <span className="auth-btn-spinner" aria-hidden="true" />}
                      <span>{busy ? "Đang gửi..." : "Gửi mã khôi phục"}</span>
                    </button>
                  </form>

                  <div className="auth-footer-Switch">
                    <button
                      type="button"
                      className="btn-text-link"
                      id="btn-forgot-to-login"
                      onClick={() => setView("login")}
                    >
                      ← Quay về Đăng nhập
                    </button>
                  </div>
                </>
              )}

              {isOtpStep && (
                <>
                  <div className="auth-step-panel" id="forgot-sent-panel" tabIndex={-1}>
                    {forgotSubmittedEmail && (
                      <p className="auth-otp-email-text" id="forgot-sent-email">
                        {maskEmailForDisplay(forgotSubmittedEmail)}
                      </p>
                    )}

                    <VerificationCodeInput
                      id="forgot-otp-input"
                      label="Mã khôi phục 6 chữ số"
                      value={forgotOtp}
                      status={forgotOtpStatus}
                      errorMessage={forgotOtpError}
                      helperText="Mã có hiệu lực trong 15 phút."
                      statusMessage={
                        forgotOtpStatus === "verifying"
                          ? "Đang xác minh mã khôi phục..."
                          : forgotOtpStatus === "verified"
                            ? "Mã hợp lệ. Đang chuyển sang bước đặt mật khẩu mới..."
                            : undefined
                      }
                      disabled={busy || forgotOtpBusy}
                      autoFocus
                      resetTrigger={forgotResetTrigger}
                      onChange={(next) => {
                        setForgotOtp(next);
                        if (forgotOtpStatus === "error") {
                          setForgotOtpStatus("idle");
                          setForgotOtpError("");
                        }
                      }}
                      onComplete={(code) => void handleVerifyRecoveryOtp(code)}
                    />

                    {forgotBanner.tone === "warn" && forgotBanner.text && (
                      <div className="auth-feedback-banner warn visible" id="forgot-feedback-banner" role="alert">
                        <AuthInlineAlertIcon />
                        <span>{forgotBanner.text}</span>
                      </div>
                    )}

                    <div className="auth-step-actions">
                      <button
                        type="button"
                        className={`btn-auth-submit${forgotOtpBusy ? " is-loading" : ""}`}
                        id="btn-forgot-verify-otp"
                        disabled={busy || forgotOtpBusy || forgotOtp.length !== 6}
                        aria-busy={forgotOtpBusy}
                        onClick={() => void handleVerifyRecoveryOtp()}
                      >
                        {forgotOtpBusy && <span className="auth-btn-spinner" aria-hidden="true" />}
                        <span>{forgotOtpBusy ? "Đang xác minh..." : "Xác nhận mã"}</span>
                      </button>

                      <div className="auth-resend-row">
                        <span className="auth-resend-label">Không nhận được mã?</span>
                        <button
                          type="button"
                          className="auth-resend-btn"
                          id="btn-forgot-resend"
                          disabled={busy || forgotOtpBusy || forgotCooldown > 0}
                          aria-busy={busy}
                          onClick={() => {
                            if (
                              !busy &&
                              !forgotOtpBusy &&
                              !forgotSendingRef.current &&
                              !useAuthStore.getState().busy &&
                              forgotCooldown <= 0 &&
                              forgotSubmittedEmail
                            ) {
                              forgotVerifySeqRef.current += 1;
                              forgotOtpBusyRef.current = false;
                              setForgotOtp("");
                              setForgotOtpStatus("idle");
                              setForgotOtpError("");
                              setForgotResetTrigger((c) => c + 1);
                              void submitForgotEmail(forgotSubmittedEmail);
                            }
                          }}
                        >
                          {busy
                            ? "Đang gửi..."
                            : forgotCooldown > 0
                              ? `Gửi lại sau ${forgotCooldown}s`
                              : "Gửi lại mã"}
                        </button>
                      </div>
                    </div>
                  </div>

                  <div className="auth-footer-Switch">
                    <button
                      type="button"
                      className="btn-text-link"
                      id="btn-forgot-change-email"
                      disabled={busy || forgotOtpBusy}
                      onClick={() => {
                        forgotSessionGenRef.current += 1;
                        recoveryActionAbortRef.current?.abort();
                        recoveryActionAbortRef.current = null;
                        forgotSendingRef.current = false;
                        forgotVerifySeqRef.current += 1;
                        forgotOtpBusyRef.current = false;
                        setForgotStep("email");
                        setForgotOtp("");
                        setForgotOtpStatus("idle");
                        setForgotOtpError("");
                        setForgotGrantToken("");
                        setForgotBanner({ tone: "neutral", text: "" });
                        requestAnimationFrame(() => focusById("forgot-email-input"));
                      }}
                    >
                      Đổi địa chỉ email
                    </button>
                    <span aria-hidden="true"> · </span>
                    <button
                      type="button"
                      className="btn-text-link"
                      id="btn-forgot-to-login"
                      onClick={() => setView("login")}
                    >
                      ← Quay về Đăng nhập
                    </button>
                  </div>
                </>
              )}

              {isNewPasswordStep && (
                <>
                  {renderNewPasswordForm({
                    token: forgotGrantToken,
                    email: forgotSubmittedEmail,
                    onRequestNewRecovery: () => {
                      forgotSessionGenRef.current += 1;
                      recoveryActionAbortRef.current?.abort();
                      recoveryActionAbortRef.current = null;
                      forgotSendingRef.current = false;
                      forgotOtpBusyRef.current = false;
                      forgotVerifySeqRef.current += 1;
                      setForgotStep("email");
                      setForgotOtp("");
                      setForgotOtpStatus("idle");
                      setForgotOtpError("");
                      setForgotGrantToken("");
                      setResetBanner({ tone: "", text: "" });
                    },
                    requestNewLabel: "Yêu cầu mã khôi phục mới →",
                  })}

                  <div className="auth-footer-Switch">
                    <button
                      type="button"
                      className="btn-text-link"
                      id="btn-forgot-to-login"
                      onClick={() => setView("login")}
                    >
                      ← Quay về Đăng nhập
                    </button>
                  </div>
                </>
              )}
            </div>
          </div>
          <div className="auth-bottom-spacer" />
        </div>
      </section>
    );
  }

  const canRenderDirectReset = Boolean(user?.mustChangePassword || tokenFromLink);
  return (
    <section className="axo-page-view active" id="view-reset" aria-label={`Đặt lại mật khẩu ${BRAND_NAME}`}>
      <div className="auth-standalone-shell">
        {renderTopBar()}
        <div className="auth-center-stage">
          <div key={mode} className="auth-card axo-auth-card-enter">
            <div className="auth-head">
              <h1 className="auth-title">Đặt lại mật khẩu</h1>
              <p className="auth-subtitle">
                {user?.mustChangePassword
                  ? "Quản trị viên đã yêu cầu đặt lại mật khẩu cho tài khoản này. Vui lòng tạo mật khẩu mới để tiếp tục."
                  : canRenderDirectReset
                    ? `Nhập mật khẩu mới cho tài khoản ${BRAND_NAME} của bạn.`
                    : "Liên kết đặt lại mật khẩu không đầy đủ hoặc đã hết hạn."}
              </p>
            </div>

            {canRenderDirectReset ? (
              renderNewPasswordForm({
                token: resetToken,
                email: authResetEmail || undefined,
                onRequestNewRecovery: !user?.mustChangePassword ? () => setView("forgot") : undefined,
                requestNewLabel: "Yêu cầu mã khôi phục mới →",
              })
            ) : (
              <div className="auth-step-panel" id="reset-missing-link-box">
                <div className="auth-feedback-banner warn visible" id="reset-missing-link-banner" role="alert">
                  <AuthInlineAlertIcon />
                  <span>
                    Vui lòng bắt đầu từ mục Quên mật khẩu để nhận mã 6 chữ số hoặc mở đúng liên kết đặt lại mật khẩu trong email.
                  </span>
                </div>
                <button
                  type="button"
                  className="btn-auth-submit"
                  id="btn-reset-goto-forgot"
                  onClick={() => setView("forgot")}
                >
                  <span>Đi tới Quên mật khẩu</span>
                </button>
              </div>
            )}

            <div className="auth-footer-Switch">
              <button
                type="button"
                className="btn-text-link"
                id="btn-reset-to-login"
                onClick={() => {
                  if (user?.mustChangePassword) {
                    void useAuthStore.getState().logout().finally(() => {
                      setView("login");
                    });
                    return;
                  }
                  setView("login");
                }}
              >
                ← Quay về Đăng nhập
              </button>
            </div>
          </div>
        </div>
        <div className="auth-bottom-spacer" />
      </div>
    </section>
  );
}


export default AuthPageView;
