import { readFileSync } from "node:fs";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { renderToString } from "react-dom/server";
import { AuthPageView } from "./AuthGate";
import { canonicalPathForView, resolveLocationRoute } from "./AxoErrorExperience";
import { executePostAuthRestorationAndPendingSave } from "./landing/landing-geometry-data";
import { useToastStore } from "./TopNav";
import { useAppStore } from "../state/store";
import { useAuthStore } from "../state/auth";

/** Xác minh email & khôi phục mật khẩu (run `authentication-account-recovery`). */

function syncStoreForSSR() {
  Object.assign(useAppStore.getInitialState(), useAppStore.getState());
  Object.assign(useAuthStore.getInitialState(), useAuthStore.getState());
  Object.assign(useToastStore.getInitialState(), useToastStore.getState());
}

function json(body: unknown, status = 200): Response {
  return new Response(JSON.stringify(body), { status, headers: { "Content-Type": "application/json" } });
}

const STUDENT = {
  id: 7,
  email: "hs@example.test",
  displayName: "Học sinh",
  role: "student" as const,
  mustChangePassword: false,
  emailVerified: false,
};

describe("Xác minh email và khôi phục mật khẩu", () => {
  beforeEach(() => {
    useAppStore.getState().reset();
    useAuthStore.setState({ user: null, resolved: true, busy: false, error: null, authGate: null, lastVerificationStatus: null });
    syncStoreForSSR();
  });

  afterEach(() => {
    vi.unstubAllGlobals();
    vi.restoreAllMocks();
    useAuthStore.setState({ user: null, lastVerificationStatus: null });
    syncStoreForSSR();
  });

  it("định tuyến /verify-email ⇄ view `verify` và /activate ⇄ view `activate`", () => {
    expect(resolveLocationRoute("/verify-email")).toEqual({ kind: "view", view: "verify" });
    expect(resolveLocationRoute("/verify-email", "", "?token=abc")).toEqual({ kind: "view", view: "verify" });
    expect(canonicalPathForView("verify")).toBe("/verify-email");
    expect(resolveLocationRoute("/activate")).toEqual({ kind: "view", view: "activate" });
    expect(resolveLocationRoute("/activate", "", "?token=act-1")).toEqual({ kind: "view", view: "activate" });
    expect(canonicalPathForView("activate")).toBe("/activate");
    expect(resolveLocationRoute("/reset", "", "?reset_token=abc")).toEqual({ kind: "view", view: "reset" });
  });

  it("trang /activate không tự kích hoạt qua GET và gửi POST /api/auth/activate khi nộp mật khẩu", async () => {
    const fetchMock = vi.fn(async (url: string, init?: RequestInit) => {
      if (url === "/api/auth/activate") {
        const body = JSON.parse(String(init?.body));
        return body.token === "act-ok"
          ? json({ ok: true, activated: true, emailVerified: true })
          : json({ detail: "Liên kết kích hoạt tài khoản không hợp lệ, đã được sử dụng hoặc đã hết hạn." }, 400);
      }
      throw new Error(`Unexpected URL: ${url}`);
    });
    vi.stubGlobal("fetch", fetchMock);

    const noTokHtml = renderToString(<AuthPageView mode="activate" />);
    expect(noTokHtml).toContain('id="view-activate"');
    expect(noTokHtml).toContain('id="activate-error-banner"');
    expect(noTokHtml).not.toContain('id="form-activate"');
    expect(fetchMock).not.toHaveBeenCalled();

    const bad = await useAuthStore.getState().activateAccount("act-bad", "MatKhauManh123!");
    expect(bad.ok).toBe(false);
    const ok = await useAuthStore.getState().activateAccount("act-ok", "MatKhauManh123!");
    expect(ok).toEqual({ ok: true, activated: true });
  });

  it("trang xác minh không có token báo liên kết không đầy đủ khi chưa đăng nhập, còn tài khoản chưa xác minh thấy bước kiểm tra hộp thư", () => {
    const fetchMock = vi.fn();
    vi.stubGlobal("fetch", fetchMock);
    const anonHtml = renderToString(<AuthPageView mode="verify" />);
    expect(anonHtml).toContain('id="view-verify"');
    expect(anonHtml).toContain('id="verify-error-banner"');
    expect(anonHtml).toContain("Liên kết xác minh không đầy đủ");
    expect(anonHtml).not.toContain('id="btn-verify-submit"');
    expect(fetchMock).not.toHaveBeenCalled();

    useAuthStore.setState({ user: { ...STUDENT, emailVerified: false }, lastVerificationStatus: "queued" });
    syncStoreForSSR();
    const inboxHtml = renderToString(<AuthPageView mode="verify" />);
    expect(inboxHtml).toContain('id="verify-check-inbox-box"');
    expect(inboxHtml).toContain('id="verify-target-email"');
    expect(inboxHtml).toContain(STUDENT.email);
    expect(inboxHtml).toContain('id="btn-verify-resend"');
    expect(inboxHtml).toContain('id="btn-verify-continue"');
    expect(inboxHtml).not.toContain('id="verify-error-banner"');
  });

  it("verifyEmail hỗ trợ cả token liên kết lẫn OTP 6 chữ số và verifyRecoveryCode đọc Retry-After khi 429", async () => {
    useAuthStore.setState({ user: { ...STUDENT } });
    const calls: Array<{ url: string; body: Record<string, unknown>; init?: RequestInit }> = [];
    vi.stubGlobal(
      "fetch",
      vi.fn(async (url: string, init?: RequestInit) => {
        const body = init?.body ? (JSON.parse(String(init.body)) as Record<string, unknown>) : {};
        calls.push({ url, body, init });
        if (url === "/api/auth/verify-email") {
          return body.token === "tok-ok" || body.code === "004219"
            ? json({ ok: true, verified: true })
            : json({ detail: "Liên kết xác minh email không hợp lệ, đã được dùng hoặc đã hết hạn." }, 400);
        }
        if (url === "/api/auth/verify-recovery-code") {
          if (body.code === "429429") {
            return new Response(
              JSON.stringify({ detail: "Bạn thao tác quá nhanh. Vui lòng chờ một lát rồi thử lại." }),
              { status: 429, headers: { "Content-Type": "application/json", "Retry-After": "33" } },
            );
          }
          return body.code === "007312"
            ? json({ ok: true, verified: true, resetToken: "grant-ok", expiresInSeconds: 600 })
            : json({ detail: "Mã khôi phục không đúng hoặc đã hết hạn." }, 400);
        }
        if (url === "/api/auth/me") return json({ user: { ...STUDENT, emailVerified: true }, entitlement: null });
        throw new Error(`Unexpected URL: ${url}`);
      }),
    );
    const bad = await useAuthStore.getState().verifyEmail("tok-bad");
    expect(bad).toEqual({ ok: false, error: "Liên kết xác minh email không hợp lệ, đã được dùng hoặc đã hết hạn." });
    const okOtp = await useAuthStore.getState().verifyEmail({ code: "004219", email: STUDENT.email });
    expect(okOtp.ok).toBe(true);
    expect(useAuthStore.getState().user?.emailVerified).toBe(true);

    const verifyCalls = calls.filter((c) => c.url === "/api/auth/verify-email");
    expect(verifyCalls[0]?.init?.method).toBe("POST");
    expect(verifyCalls[0]?.init?.credentials).toBe("include");
    expect(verifyCalls[1]?.body).toEqual({ code: "004219", email: STUDENT.email });

    const vrOk = await useAuthStore.getState().verifyRecoveryCode(STUDENT.email, "007312");
    expect(vrOk).toEqual({ ok: true, resetToken: "grant-ok", expiresInSeconds: 600 });

    const vr429 = await useAuthStore.getState().verifyRecoveryCode(STUDENT.email, "429429");
    expect(vr429.ok).toBe(false);
    expect(vr429.rateLimited).toBe(true);
    expect(vr429.retryAfterSeconds).toBe(33);
  });

  it("resendVerification phân biệt queued / throttled / unavailable", async () => {
    const replies = [
      json({ ok: true, status: "queued" }),
      json({ detail: "Bạn vừa yêu cầu gửi thư xác minh. Vui lòng đợi một chút rồi thử lại." }, 429),
      json({ ok: false, status: "unavailable" }),
    ];
    vi.stubGlobal("fetch", vi.fn(async () => replies.shift()!));
    expect(await useAuthStore.getState().resendVerification()).toEqual({ ok: true, status: "queued" });
    const throttled = await useAuthStore.getState().resendVerification();
    expect(throttled.ok).toBe(false);
    expect(throttled.status).toBe("throttled");
    expect(await useAuthStore.getState().resendVerification()).toEqual({ ok: false, status: "unavailable" });
  });

  it("đăng ký ghi lại trạng thái thư xác minh do máy chủ trả", async () => {
    vi.stubGlobal(
      "fetch",
      vi.fn(async () => json({ user: STUDENT, entitlement: null, verification: { status: "queued" } })),
    );
    const ok = await useAuthStore.getState().register({ email: STUDENT.email, displayName: "HS", password: "x".repeat(10) });
    expect(ok).toBe(true);
    expect(useAuthStore.getState().lastVerificationStatus).toBe("queued");
  });

  it("đăng nhập ghi nhận verification.status và resendVerification đọc Retry-After khi 429", async () => {
    vi.stubGlobal(
      "fetch",
      vi.fn(async (url: string) => {
        if (url === "/api/auth/login") {
          return json({
            user: STUDENT,
            entitlement: null,
            verification: { status: "pending", emailVerified: false, emailAvailable: true },
          });
        }
        return new Response(
          JSON.stringify({ detail: "Bạn vừa yêu cầu gửi thư xác minh. Vui lòng đợi một chút rồi thử lại." }),
          { status: 429, headers: { "Content-Type": "application/json", "Retry-After": "42" } },
        );
      }),
    );
    const ok = await useAuthStore.getState().login(STUDENT.email, "Secret123!");
    expect(ok).toBe(true);
    expect(useAuthStore.getState().lastVerificationStatus).toBe("pending");
    const throttled = await useAuthStore.getState().resendVerification();
    expect(throttled.ok).toBe(false);
    expect(throttled.status).toBe("throttled");
    expect(throttled.retryAfterSeconds).toBe(42);
  });

  it("luồng Quên mật khẩu OTP tối giản không thanh tiến trình, tự chuyển về Đăng nhập + toast ở Reset/Activate/Verify và AccountSettingsModal đồng nhất", () => {
    const readLf = (rel: string) => readFileSync(new URL(rel, import.meta.url), "utf8").replace(/\r\n/g, "\n");
    const src = readLf("./AuthPageView.tsx");
    const otpCss = readLf("../styles/auth-otp.css");
    const accModalSrc = readLf("./AccountSettingsModal.tsx");
    expect(src).toContain('meta.content = "no-referrer"');
    expect(src).toContain("window.history.replaceState(");
    expect(src).toContain('mode === "reset" ? "/reset" : mode === "activate" ? "/activate" : "/verify-email"');
    expect(src).toContain(
      "Nếu email đủ điều kiện khôi phục, bạn sẽ nhận được mã gồm 6 chữ số.",
    );
    expect(src).not.toContain("hướng dẫn đặt lại mật khẩu (hiệu lực 15 phút) sẽ được gửi");
    expect(src).not.toContain("auth-step-progress");
    expect(src).not.toContain("auth-step-pill");
    expect(src).not.toContain("data-forgot-progress-step");
    expect(src).not.toContain("auth-step-email-pill");
    expect(src).not.toContain("activate-link-ready-hint");
    expect(src).not.toContain("reset-link-ready-hint");
    expect(src).not.toContain("có thể bắt đầu bằng số 0");
    expect(otpCss).not.toContain("auth-step-progress");
    expect(otpCss).not.toContain("auth-step-pill");
    expect(otpCss).toContain(".auth-resend-btn");
    expect(src).toContain('setForgotStep("otp")');
    expect(src).toContain('setForgotStep("new_password")');
    expect(src).toContain("<VerificationCodeInput");
    expect(src).toContain('helperText="Mã có hiệu lực trong 15 phút."');
    expect(src).toContain('id="forgot-sent-panel"');
    expect(src).toContain('id="btn-forgot-verify-otp"');
    expect(src).toContain('id="btn-forgot-resend"');
    expect(src).toContain("Không nhận được mã?");
    expect(src).toContain('id="btn-forgot-change-email"');
    expect(src).not.toContain("btn-forgot-have-token");
    expect(src).toContain("auth-flow-reset-success");
    expect(src).toContain("auth-flow-activate-success");
    expect(src).toContain("auth-flow-verify-success");
    expect(src).toContain("tokenFromLink");
    // AccountSettingsModal Tab 2 preserves original neutral btn-admin-sm color while global.css aligns its height to 36px/40px
    expect(accModalSrc).toContain('className="btn-admin-sm"\n                  id="btn-submit-acc-pw"');
    // Auth layout shares contextual decorative geometric backdrop & icon-only 36px brand mark
    expect(src).toContain("<AuthGeometryBackdrop variant={authGeoVariant} />");
    expect(src).toContain("<IconAxoLogo size={36} />");
    expect(src).toContain('className="auth-brand-link is-icon-only"');
    expect(src).toContain('aria-label={`${BRAND_NAME} – Về trang chủ`}');
    expect(src).not.toContain("<IconAxoLogo size={36} />\n          <span>Axo</span>");
    const regHtml = renderToString(<AuthPageView mode="register" />);
    expect(regHtml).toContain('aria-label="Axo – Về trang chủ"');
    expect(regHtml).toContain('data-auth-geo-variant="register"');
    expect(regHtml).toContain('viewBox="10 46 172 170"');
    expect(regHtml).not.toContain(">Axo</span>");
    expect(regHtml).toContain("axo-auth-card-enter");

    // Login & Recovery share Register's orthographic 32/24 construction aesthetic (no legacy cube-section hex or lone sphere)
    const loginHtml = renderToString(<AuthPageView mode="login" />);
    expect(loginHtml).toContain('data-auth-geo-variant="login"');
    expect(loginHtml).toContain('viewBox="10 46 172 170"');
    expect(loginHtml).not.toContain('viewBox="56 6 248 248"');

    const forgotGeoHtml = renderToString(<AuthPageView mode="forgot" initialEmailRecoveryAvailable={true} />);
    expect(forgotGeoHtml).toContain('data-auth-geo-variant="recovery"');
    expect(forgotGeoHtml).toContain('viewBox="10 46 172 170"');
    expect(forgotGeoHtml).not.toContain('r="68"');

    // Verify & Activate share approved Concept B (GeoPolyhedralAssemblySvg, viewBox="10 46 172 170"), while Landing's GeoSquarePyramidSvg stays untouched
    const verifyGeoHtml = renderToString(<AuthPageView mode="verify" />);
    expect(verifyGeoHtml).toContain('data-auth-geo-variant="verify"');
    expect(verifyGeoHtml).toContain('viewBox="10 46 172 170"');
    expect(verifyGeoHtml).toContain("M144.5 71.0 L115.1 63.5 L161.6 59.9 Z");
    expect(verifyGeoHtml).not.toContain('viewBox="24 22 152 146"');

    const activateGeoHtml = renderToString(<AuthPageView mode="activate" />);
    expect(activateGeoHtml).toContain('data-auth-geo-variant="verify"');
    expect(activateGeoHtml).toContain('viewBox="10 46 172 170"');
    expect(activateGeoHtml).toContain("M144.5 71.0 L115.1 63.5 L161.6 59.9 Z");

    const geoModuleSrc = readLf("./GeometricIllustrations.tsx");
    expect(geoModuleSrc).toContain("export function GeoPolyhedralAssemblySvg");
    expect(geoModuleSrc).toContain('export function GeoSquarePyramidSvg');
    expect(geoModuleSrc).toContain('viewBox="24 22 152 146"');

    // Countdown disabled text preserves readable AA contrast against global button:disabled opacity: 0.4
    expect(otpCss).toMatch(/\.auth-resend-btn:disabled\s*\{[^}]*opacity:\s*1;/s);

    // Verify Inbox check mode renders plain email + 6-cell OTP + compact resend action (zero stepper/pill)
    useAuthStore.setState({ user: { ...STUDENT, emailVerified: false }, lastVerificationStatus: "queued" });
    syncStoreForSSR();
    const verifyInboxHtml = renderToString(<AuthPageView mode="verify" />);
    expect(verifyInboxHtml).toContain('id="verify-otp-input"');
    expect(verifyInboxHtml).toContain('id="btn-verify-otp-submit"');
    expect(verifyInboxHtml).toContain("auth-otp-email-text");
    expect(verifyInboxHtml).toContain("auth-resend-btn");
    expect(verifyInboxHtml).not.toContain("auth-step-progress");
    expect(verifyInboxHtml).not.toContain("auth-step-email-pill");

    // Forgot Step 2 OTP SSR check renders masked email + 6-cell OTP without stepper or neutral banner box
    useAuthStore.setState({ user: null, lastVerificationStatus: null });
    syncStoreForSSR();
    const forgotOtpHtml = renderToString(
      <AuthPageView mode="forgot" initialEmailRecoveryAvailable={true} initialForgotStep="otp" />,
    );
    expect(forgotOtpHtml).toContain('id="forgot-otp-input"');
    expect(forgotOtpHtml).toContain('id="btn-forgot-verify-otp"');
    expect(forgotOtpHtml).toContain("auth-resend-btn");
    expect(forgotOtpHtml).not.toContain("auth-step-progress");
    expect(forgotOtpHtml).not.toContain('id="forgot-feedback-banner"');

    // Reset & Activate views omit premature ready hints & steppers
    const forgotNewPwHtml = renderToString(
      <AuthPageView mode="forgot" initialEmailRecoveryAvailable={true} initialForgotStep="new_password" />,
    );
    expect(forgotNewPwHtml).not.toContain('id="reset-link-ready-hint"');
    expect(forgotNewPwHtml).not.toContain("auth-step-progress");

    const resetLinkHtml = renderToString(<AuthPageView mode="reset" initialResetToken="tok-reset-1" />);
    expect(resetLinkHtml).not.toContain('id="reset-link-ready-hint"');
    expect(resetLinkHtml).not.toContain("auth-step-progress");

    const actHtml = renderToString(<AuthPageView mode="activate" />);
    expect(actHtml).not.toContain('id="activate-link-ready-hint"');

    // Shared motion tokens & Footer-aligned Auth text-link sweep + reduced-motion guard
    const tokensCss = readLf("../styles/tokens.css");
    const globalCss = readLf("../styles/global.css");
    expect(tokensCss).toContain("--axo-motion-ease: cubic-bezier(0.22, 1, 0.36, 1);");
    expect(tokensCss).toContain("--axo-motion-t-hover: 200ms;");
    expect(tokensCss).toContain("--axo-motion-t-route: 200ms;");
    expect(globalCss).toContain(".auth-standalone-shell .btn-text-link::after");
    expect(globalCss).toContain("@keyframes axoAuthCardEnter");
    expect(globalCss).toContain(".axo-auth-card-enter");
  });

  it("renders forced password reset screen for mustChangePassword and preserves reset refresh / verify continue paths", () => {
    const readLf = (rel: string) => readFileSync(new URL(rel, import.meta.url), "utf8").replace(/\r\n/g, "\n");
    useAuthStore.setState({
      user: { ...STUDENT, emailVerified: true, mustChangePassword: true },
      resolved: true,
    });
    syncStoreForSSR();

    const forcedResetHtml = renderToString(<AuthPageView mode="reset" />);
    expect(forcedResetHtml).toContain("Quản trị viên đã yêu cầu đặt lại mật khẩu cho tài khoản này");
    expect(forcedResetHtml).toContain('id="btn-reset-to-login"');

    const authPageSrc = readLf("./AuthPageView.tsx");
    expect(authPageSrc).toContain("if (user?.mustChangePassword)");
    expect(authPageSrc).toContain("useAuthStore.getState().logout()");
    expect(authPageSrc).toContain("await useAuthStore.getState().refresh()");
    expect(authPageSrc).toContain('id="btn-verify-continue"');

    const appSrc = readLf("../App.tsx");
    expect(appSrc).toContain("if (user.mustChangePassword)");
    expect(appSrc).toContain('setView("reset")');
  });

  it("canonicalizes forgot view to /forgot-password, distinguishes backend_unreachable vs email_disabled, and clears forgotEmail on reset", async () => {
    const readLf = (rel: string) => readFileSync(new URL(rel, import.meta.url), "utf8").replace(/\r\n/g, "\n");
    expect(canonicalPathForView("forgot")).toBe("/forgot-password");
    expect(resolveLocationRoute("/forgot")).toEqual({ kind: "view", view: "forgot" });
    expect(resolveLocationRoute("/forgot-password")).toEqual({ kind: "view", view: "forgot" });

    const fetchMock = vi
      .fn()
      .mockResolvedValueOnce(new Response("Not Found", { status: 404 }))
      .mockResolvedValueOnce(new Response("Service Unavailable", { status: 503 }))
      .mockRejectedValueOnce(new Error("Network error"))
      .mockResolvedValueOnce(json({ emailRecoveryAvailable: false }, 200))
      .mockResolvedValueOnce(json({ emailRecoveryAvailable: true }, 200));
    vi.stubGlobal("fetch", fetchMock);

    expect(await useAuthStore.getState().fetchRecoveryStatus()).toEqual({
      emailRecoveryAvailable: false,
      unavailableReason: "backend_unreachable",
    });
    expect(await useAuthStore.getState().fetchRecoveryStatus()).toEqual({
      emailRecoveryAvailable: false,
      unavailableReason: "backend_unreachable",
    });
    expect(await useAuthStore.getState().fetchRecoveryStatus()).toEqual({
      emailRecoveryAvailable: false,
      unavailableReason: "backend_unreachable",
    });
    expect(await useAuthStore.getState().fetchRecoveryStatus()).toEqual({
      emailRecoveryAvailable: false,
      unavailableReason: "email_disabled",
    });
    expect(await useAuthStore.getState().fetchRecoveryStatus()).toEqual({
      emailRecoveryAvailable: true,
    });

    // Malformed / unexpected HTTP 200 payloads must fail closed as backend_unreachable (never enabled)
    vi.stubGlobal(
      "fetch",
      vi
        .fn()
        .mockResolvedValueOnce(json({}, 200))
        .mockResolvedValueOnce(json([], 200))
        .mockResolvedValueOnce(json(null, 200))
        .mockResolvedValueOnce(json({ emailRecoveryAvailable: "true" }, 200))
        .mockResolvedValueOnce(json({ emailRecoveryAvailable: 1 }, 200))
        .mockResolvedValueOnce(new Response("<html>not json</html>", { status: 200 })),
    );
    for (let i = 0; i < 6; i += 1) {
      expect(await useAuthStore.getState().fetchRecoveryStatus()).toEqual({
        emailRecoveryAvailable: false,
        unavailableReason: "backend_unreachable",
      });
    }

    // Timeout & caller abort fail closed as backend_unreachable without hanging
    vi.stubGlobal(
      "fetch",
      vi.fn((_url: string, init?: RequestInit) => {
        return new Promise((_resolve, reject) => {
          if (init?.signal?.aborted) {
            reject(new DOMException("Aborted", "AbortError"));
            return;
          }
          init?.signal?.addEventListener("abort", () => reject(new DOMException("Aborted", "AbortError")), {
            once: true,
          });
        });
      }),
    );
    expect(await useAuthStore.getState().fetchRecoveryStatus({ timeoutMs: 15 })).toEqual({
      emailRecoveryAvailable: false,
      unavailableReason: "backend_unreachable",
    });
    const abortCtrl = new AbortController();
    const pendingAbort = useAuthStore.getState().fetchRecoveryStatus({ signal: abortCtrl.signal });
    abortCtrl.abort();
    expect(await pendingAbort).toEqual({
      emailRecoveryAvailable: false,
      unavailableReason: "backend_unreachable",
    });
    const preAborted = new AbortController();
    preAborted.abort();
    expect(await useAuthStore.getState().fetchRecoveryStatus({ signal: preAborted.signal })).toEqual({
      emailRecoveryAvailable: false,
      unavailableReason: "backend_unreachable",
    });

    // Busy flag ALWAYS releases cleanly after malformed 200 or network failure on reset operations
    vi.stubGlobal(
      "fetch",
      vi
        .fn()
        .mockResolvedValueOnce(new Response("<html>bad</html>", { status: 200 }))
        .mockRejectedValueOnce(new Error("Offline")),
    );
    const malformedForgot = await useAuthStore.getState().requestPasswordReset("hs@example.test");
    expect(malformedForgot.ok).toBe(false);
    expect(useAuthStore.getState().busy).toBe(false);
    const failedReset = await useAuthStore.getState().resetPassword("tok", "MatKhauManh123!");
    expect(failedReset.ok).toBe(false);
    expect(useAuthStore.getState().busy).toBe(false);

    const unreachableHtml = renderToString(
      <AuthPageView
        mode="forgot"
        initialEmailRecoveryAvailable={false}
        initialRecoveryUnavailableReason="backend_unreachable"
      />,
    );
    expect(unreachableHtml).toContain("Quên mật khẩu?");
    expect(unreachableHtml).toContain('id="forgot-unavailable-note"');
    expect(unreachableHtml).toContain("Dịch vụ khôi phục mật khẩu hiện chưa khả dụng. Vui lòng thử lại sau.");
    expect(unreachableHtml).not.toContain('class="auth-subtitle"');
    expect(unreachableHtml).not.toContain("auth-recovery-notice-title");
    expect(unreachableHtml).toContain('id="btn-forgot-to-login"');
    expect(unreachableHtml).toContain("Quay về Đăng nhập");
    expect(unreachableHtml).not.toContain('id="form-forgot"');
    expect(unreachableHtml).not.toContain('id="forgot-email-input"');
    expect(unreachableHtml).not.toContain("SMTP");

    const emailDisabledHtml = renderToString(
      <AuthPageView
        mode="forgot"
        initialEmailRecoveryAvailable={false}
        initialRecoveryUnavailableReason="email_disabled"
      />,
    );
    expect(emailDisabledHtml).toContain("Tính năng gửi email khôi phục chưa được bật");
    expect(emailDisabledHtml).toContain('id="btn-forgot-to-login"');

    const authPageSrc = readLf("./AuthPageView.tsx");
    expect(authPageSrc).toContain('setForgotEmail("")');
    expect(authPageSrc).toContain("mountedRef");
    expect(authPageSrc).toContain("forgotSessionGenRef");
    expect(authPageSrc).toContain("recoveryActionAbortRef");
    expect(authPageSrc).toContain("forgotSendingRef");
    expect(authPageSrc).toContain("forgotOtpBusyRef");
    expect(authPageSrc).toContain("resetSendingRef");
    expect(authPageSrc).toContain("useAuthStore.getState().busy");
  });

  it("giữ nguyên màn hình /verify-email khi tải lại phiên chưa xác minh, chỉ rời đi khi cho phép bỏ qua", async () => {
    vi.stubGlobal("fetch", vi.fn(async () => json({ items: [] })));
    useAppStore.getState().setView("verify");
    const unverified = { ...STUDENT, emailVerified: false };
    useAuthStore.setState({ user: unverified, lastVerificationStatus: null });
    await executePostAuthRestorationAndPendingSave(unverified, { fromSessionBootstrap: true });
    expect(useAppStore.getState().view).toBe("verify");

    await executePostAuthRestorationAndPendingSave(unverified, { allowDeferredVerify: true });
    expect(useAppStore.getState().view).toBe("home");
  });
});
