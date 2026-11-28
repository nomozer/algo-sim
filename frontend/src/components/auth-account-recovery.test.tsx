import { readFileSync } from "node:fs";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { renderToString } from "react-dom/server";
import { AuthPageView } from "./AuthGate";
import { canonicalPathForView, resolveLocationRoute } from "./AxoErrorExperience";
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

  it("verifyEmail gửi POST token và đánh dấu emailVerified; lỗi trả câu tiếng Việt của máy chủ", async () => {
    useAuthStore.setState({ user: { ...STUDENT } });
    const calls: Array<{ url: string; init?: RequestInit }> = [];
    vi.stubGlobal(
      "fetch",
      vi.fn(async (url: string, init?: RequestInit) => {
        calls.push({ url, init });
        if (url === "/api/auth/verify-email") {
          const body = JSON.parse(String(init?.body));
          return body.token === "tok-ok"
            ? json({ ok: true, verified: true })
            : json({ detail: "Liên kết xác minh email không hợp lệ, đã được dùng hoặc đã hết hạn." }, 400);
        }
        if (url === "/api/auth/me") return json({ user: { ...STUDENT, emailVerified: true }, entitlement: null });
        throw new Error(`Unexpected URL: ${url}`);
      }),
    );
    const bad = await useAuthStore.getState().verifyEmail("tok-bad");
    expect(bad).toEqual({ ok: false, error: "Liên kết xác minh email không hợp lệ, đã được dùng hoặc đã hết hạn." });
    const ok = await useAuthStore.getState().verifyEmail("tok-ok");
    expect(ok.ok).toBe(true);
    expect(useAuthStore.getState().user?.emailVerified).toBe(true);
    const verifyCall = calls.find((c) => c.url === "/api/auth/verify-email");
    expect(verifyCall?.init?.method).toBe("POST");
    expect(verifyCall?.init?.credentials).toBe("include");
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

  it("trang quên mật khẩu tự chuyển bước sau gửi thành công, đặt lại mật khẩu ẩn mã khi mở từ liên kết và AccountSettingsModal đồng nhất nút lưu", () => {
    const src = readFileSync(new URL("./AuthPageView.tsx", import.meta.url), "utf8");
    const accModalSrc = readFileSync(new URL("./AccountSettingsModal.tsx", import.meta.url), "utf8");
    expect(src).toContain('meta.content = "no-referrer"');
    expect(src).toContain("window.history.replaceState(");
    expect(src).toContain('mode === "reset" ? "/reset" : mode === "activate" ? "/activate" : "/verify-email"');
    expect(src).toContain(
      "Nếu địa chỉ email đủ điều kiện khôi phục tài khoản, bạn sẽ nhận được hướng dẫn đặt lại mật khẩu.",
    );
    expect(src).not.toContain("hướng dẫn đặt lại mật khẩu (hiệu lực 15 phút) sẽ được gửi");
    expect(src).toContain('setForgotStep("sent")');
    expect(src).toContain('id="forgot-sent-panel"');
    expect(src).toContain('id="btn-forgot-resend"');
    expect(src).toContain('id="btn-forgot-change-email"');
    expect(src).toContain('id="reset-done-box"');
    expect(src).toContain('id="btn-reset-done-login"');
    expect(src).toContain("tokenFromLink");
    // AccountSettingsModal Tab 2 preserves original neutral btn-admin-sm color while global.css aligns its height to 36px/40px
    expect(accModalSrc).toContain('className="btn-admin-sm"\n                  id="btn-submit-acc-pw"');
    // Auth layout shares contextual decorative geometric backdrop & icon-only 36px brand mark
    expect(src).toContain("<AuthGeometryBackdrop variant={authGeoVariant} />");
    expect(src).toContain("<IconAxoLogo size={36} />");
    expect(src).toContain('className="auth-brand-link is-icon-only"');
    expect(src).toContain('aria-label="Axo – Về trang chủ"');
    expect(src).not.toContain("<IconAxoLogo size={36} />\n          <span>Axo</span>");
    const regHtml = renderToString(<AuthPageView mode="register" />);
    expect(regHtml).toContain('data-auth-geo-variant="register"');
    expect(regHtml).toContain('viewBox="10 46 172 170"');
    expect(regHtml).not.toContain(">Axo</span>");
    expect(regHtml).toContain("axo-auth-card-enter");

    // Shared motion tokens & Footer-aligned Auth text-link sweep + reduced-motion guard
    const tokensCss = readFileSync(new URL("../styles/tokens.css", import.meta.url), "utf8");
    const globalCss = readFileSync(new URL("../styles/global.css", import.meta.url), "utf8");
    expect(tokensCss).toContain("--axo-motion-ease: cubic-bezier(0.22, 1, 0.36, 1);");
    expect(tokensCss).toContain("--axo-motion-t-hover: 200ms;");
    expect(tokensCss).toContain("--axo-motion-t-route: 200ms;");
    expect(globalCss).toContain(".auth-standalone-shell .btn-text-link::after");
    expect(globalCss).toContain("@keyframes axoAuthCardEnter");
    expect(globalCss).toContain(".axo-auth-card-enter");
  });
});
