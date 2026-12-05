import { readFileSync } from "node:fs";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { renderToString } from "react-dom/server";
import { describeComposerError } from "./ProblemInput";
import { LibraryView } from "./LibraryView";
import { HistoryView } from "./HistoryView";
import { AuthGate, AuthPageView } from "./AuthGate";
import {
  HEADER_COMPACT_BREAKPOINT_PX,
  TopNavAccount,
  shouldUseCompactHeaderAccount,
  useToastStore,
} from "./TopNav";
import { registerAllSimulations } from "../simulations";
import { __resetHistoryForTest } from "../state/history";
import { publicCatalog } from "../data/offline-catalog";
import { registerDraftAttachmentsClearHandler } from "../state/auth-navigation-context";
import { useAppStore } from "../state/store";
import { useAuthStore } from "../state/auth";

registerAllSimulations();

function syncStoreForSSR() {
  Object.assign(useAppStore.getInitialState(), useAppStore.getState());
  Object.assign(useAuthStore.getInitialState(), useAuthStore.getState());
  Object.assign(useToastStore.getInitialState(), useToastStore.getState());
}

describe("Navigation Views, Error Localization & Library Controls", () => {
  beforeEach(() => {
    __resetHistoryForTest();
    useAppStore.getState().reset();
    useAuthStore.setState({
      user: null,
      resolved: true,
      busy: false,
      error: null,
      authGate: null,
    });
    useToastStore.getState().clearToasts();
    syncStoreForSSR();
  });

  afterEach(() => {
    vi.unstubAllGlobals();
    vi.restoreAllMocks();
    useToastStore.getState().clearToasts();
    useAppStore.getState().reset();
    syncStoreForSSR();
  });

  it("5. Sửa lỗi UX nhỏ đã xác minh: AuthGate dùng tên Axo, modal đóng có aria-hidden='true', describeComposerError phân biệt lỗi mạng và dịch vụ tạm ngưng", () => {
    useAuthStore.setState({ authGate: "register" });
    syncStoreForSSR();
    const gateHtml = renderToString(<AuthGate />);
    expect(gateHtml).toContain("Em/thầy cô dùng Axo với vai trò");
    expect(gateHtml).not.toContain("AlgoSim");

    // Login view hỗ trợ chung Email hoặc tên đăng nhập (cho Admin và người dùng thường)
    const loginHtml = renderToString(<AuthPageView mode="login" />);
    expect(loginHtml).toContain("Email hoặc tên đăng nhập");
    expect(loginHtml).toContain('id="login-email-input"');
    expect(loginHtml).toContain('autoComplete="username"');

    const histHtml = renderToString(<HistoryView />);
    expect(histHtml).toContain('aria-hidden="true"');

    const netInfo = describeComposerError("Không kết nối được máy chủ phân tích.", null);
    expect(netInfo?.title).toBe("Không kết nối được máy chủ");

    const svcInfo = describeComposerError(
      "Dịch vụ phân tích đề chưa cấu hình khóa AI (503).",
      { ok: true, hasKey: false, cachedProblems: 0 },
    );
    expect(svcInfo?.title).toBe("Dịch vụ phân tích đề hiện chưa sẵn sàng");

    // Forgot password view: phân biệt rõ trạng thái đang kiểm tra, chưa khả dụng (không nhắc SMTP, không render form giả/vô hiệu) và khả dụng (§6)
    const forgotCheckingHtml = renderToString(
      <AuthPageView mode="forgot" initialEmailRecoveryAvailable={null} />,
    );
    expect(forgotCheckingHtml).toContain('id="forgot-checking-state"');
    expect(forgotCheckingHtml).not.toContain('id="forgot-email-input"');
    expect(forgotCheckingHtml).toContain('id="btn-forgot-to-login"');

    const forgotUnavailableHtml = renderToString(
      <AuthPageView mode="forgot" initialEmailRecoveryAvailable={false} />,
    );
    expect(forgotUnavailableHtml).not.toContain('id="btn-goto-reset-from-forgot"');
    expect(forgotUnavailableHtml).toContain('id="forgot-unavailable-note"');
    expect(forgotUnavailableHtml).toContain('id="btn-forgot-to-login"');
    expect(forgotUnavailableHtml).not.toContain("SMTP");
    expect(forgotUnavailableHtml).not.toContain('id="form-forgot"');
    expect(forgotUnavailableHtml).not.toContain('id="forgot-email-input"');
    expect(forgotUnavailableHtml).not.toContain('id="btn-forgot-submit"');

    const forgotAvailableHtml = renderToString(
      <AuthPageView mode="forgot" initialEmailRecoveryAvailable={true} />,
    );
    expect(forgotAvailableHtml).not.toContain('id="forgot-unavailable-note"');
    expect(forgotAvailableHtml).toContain('id="form-forgot"');
    expect(forgotAvailableHtml).toContain('id="forgot-email-input"');
    expect(forgotAvailableHtml).toContain('id="btn-forgot-submit"');
    expect(forgotAvailableHtml).not.toContain("auth-step-progress");
    expect(forgotAvailableHtml).not.toContain("data-forgot-progress-step");
    expect(forgotAvailableHtml).not.toContain('id="btn-forgot-have-token"');
    expect(forgotAvailableHtml).not.toMatch(
      /<input[^>]*id="forgot-email-input"[^>]*disabled=""/,
    );

    // LibraryView đã làm sạch thuật ngữ nội bộ Workspace V6.2 (§5, §11)
    const libHtml = renderToString(<LibraryView />);
    expect(libHtml).toContain('id="library-cards-grid"');
    expect(libHtml).toContain(
      "Khám phá các bài toán hình học không gian qua mô hình 3D tương tác và từng bước dựng hình.",
    );
    expect(libHtml).not.toContain("Workspace V6.2");
  });
});


describe("Auth Reset Token & TopNav Account Popover Parity", () => {
  beforeEach(() => {
    useAppStore.getState().reset();
    useAuthStore.setState({
      user: null,
      resolved: true,
      busy: false,
      error: null,
      authGate: null,
    });
    syncStoreForSSR();
  });

  afterEach(() => {
    vi.restoreAllMocks();
    useAuthStore.setState({ user: null });
    syncStoreForSSR();
  });

  it("6. #view-reset hiển thị điều hướng khôi phục khi thiếu liên kết, giữ form mật khẩu khi có token và useAuthStore gửi đúng resetToken tới /api/auth/reset-password", async () => {
    const resetMissingHtml = renderToString(<AuthPageView mode="reset" />);
    expect(resetMissingHtml).toContain('id="reset-missing-link-box"');
    expect(resetMissingHtml).toContain('id="btn-reset-goto-forgot"');
    expect(resetMissingHtml).not.toContain('id="reset-token-input"');

    const resetLinkHtml = renderToString(
      <AuthPageView mode="reset" initialResetToken="tok-link-test" />,
    );
    expect(resetLinkHtml).toContain('id="reset-valid-box"');
    expect(resetLinkHtml).toContain('id="reset-pw-input"');
    expect(resetLinkHtml).toContain('id="reset-pw-confirm-input"');
    expect(resetLinkHtml).not.toContain('id="reset-token-input"');

    const fetchMock = vi.fn().mockImplementation(async (url: string, init?: RequestInit) => {
      if (url === "/api/auth/forgot-password") {
        return new Response(
          JSON.stringify({
            ok: true,
            smtpConfigured: false,
            deliveryStatus: "BLOCKED_EXTERNAL_CONFIGURATION",
            message: "Môi trường máy chủ hiện chưa cấu hình dịch vụ gửi email (SMTP).",
          }),
          { status: 200, headers: { "Content-Type": "application/json" } },
        );
      }
      if (url === "/api/auth/reset-password") {
        const parsed = JSON.parse(String(init?.body || "{}"));
        expect(parsed.token).toBe("tok-v28-secret");
        expect(parsed.newPassword).toBe("mat-khau-moi-12345");
        return new Response(JSON.stringify({ ok: true, updated: true }), {
          status: 200,
          headers: { "Content-Type": "application/json" },
        });
      }
      throw new Error(`Unexpected URL: ${url}`);
    });
    vi.stubGlobal("fetch", fetchMock);

    const forgotRes = await useAuthStore
      .getState()
      .requestPasswordReset("hocsinh@truong.edu.vn");
    expect(forgotRes.ok).toBe(true);
    expect(forgotRes.smtpConfigured).toBe(false);
    expect((forgotRes as any).deliveryStatus).toBe("BLOCKED_EXTERNAL_CONFIGURATION");

    const resetRes = await (useAuthStore.getState().resetPassword as any)(
      "tok-v28-secret",
      "mat-khau-moi-12345",
      "hocsinh@truong.edu.vn",
    );
    expect(resetRes.ok).toBe(true);
    expect(resetRes.updated).toBe(true);
  });


  it("15. Targeted Parity Correction — Header sản phẩm hiển thị [Avatar] [Tên] [Chevron] trên desktop cho cả 3 vai trò và thu gọn sang [Avatar tròn] khi viewport hẹp hoặc thiếu chỗ", () => {
    const roles: Array<{
      id: number;
      email: string;
      displayName: string;
      role: "student" | "teacher" | "admin";
      expectAdminMenuItem: boolean;
    }> = [
      {
        id: 3,
        email: "hocsinh@axo.edu.vn",
        displayName: "Trần Minh Khoa",
        role: "student",
        expectAdminMenuItem: false,
      },
      {
        id: 2,
        email: "giaovien@axo.edu.vn",
        displayName: "Nguyễn Thị Lan",
        role: "teacher",
        expectAdminMenuItem: false,
      },
      {
        id: 1,
        email: "admin@axo.edu.vn",
        displayName: "Quản trị viên",
        role: "admin",
        expectAdminMenuItem: true,
      },
    ];

    for (const r of roles) {
      useAuthStore.setState({
        user: {
          id: r.id,
          email: r.email,
          displayName: r.displayName,
          role: r.role,
          mustChangePassword: false,
        },
        resolved: true,
      });
      syncStoreForSSR();

      const closedHtml = renderToString(<TopNavAccount initialOpen={false} />);
      expect(closedHtml, `role=${r.role} không được ép cứng is-compact-account`).not.toContain(
        "is-compact-account",
      );
      expect(closedHtml).toContain('id="header-user-avatar"');
      expect(closedHtml).toContain('id="header-user-name"');
      expect(closedHtml).toContain(r.displayName);
      expect(closedHtml).toContain("user-caret-svg");

      const openHtml = renderToString(<TopNavAccount initialOpen={true} />);
      expect(openHtml).toContain('id="account-popover"');
      expect(openHtml).toContain("Hạn mức AI hôm nay");
      expect(openHtml).toContain('id="btn-acc-open-settings"');
      expect(openHtml).not.toContain('id="btn-acc-open-history"');
      expect(openHtml).toContain('id="btn-acc-logout"');
      if (r.expectAdminMenuItem) {
        expect(openHtml).toContain('id="btn-acc-open-admin"');
        expect(openHtml).toContain("Bảng điều khiển Quản trị");
      } else {
        expect(openHtml).not.toContain('id="btn-acc-open-admin"');
      }
    }

    // Kiểm tra logic quyết định responsive compact dựa trên ngưỡng 720px và va chạm thực tế trên Header
    expect(HEADER_COMPACT_BREAKPOINT_PX).toBe(720);
    for (const wideViewport of [1440, 1366, 1024, 820, 745]) {
      expect(
        shouldUseCompactHeaderAccount({
          viewportWidth: wideViewport,
          navRight: 520,
          navWidth: 265,
          rightClusterLeft: 560,
          rightClusterWidth: 210,
          nameScrollWidth: 112,
          nameClientWidth: 112,
        }),
        `viewport=${wideViewport} đủ không gian phải giữ đầy đủ tên + chevron`,
      ).toBe(false);
    }
    for (const narrowViewport of [720, 656, 600, 390, 360]) {
      expect(
        shouldUseCompactHeaderAccount({
          viewportWidth: narrowViewport,
          navRight: 240,
          navWidth: 140,
          rightClusterLeft: 320,
          rightClusterWidth: 74,
        }),
        `viewport=${narrowViewport} hẹp phải chuyển sang avatar compact`,
      ).toBe(true);
    }
    // Va chạm giữa capsule điều hướng và cụm phải trên màn > 720px vẫn thu gọn an toàn
    expect(
      shouldUseCompactHeaderAccount({
        viewportWidth: 820,
        navRight: 545,
        navWidth: 265,
        rightClusterLeft: 552,
        rightClusterWidth: 250,
      }),
    ).toBe(true);
    // Tên dài bị xén vượt quá max-width cũng tự thu gọn an toàn
    expect(
      shouldUseCompactHeaderAccount({
        viewportWidth: 900,
        navRight: 520,
        navWidth: 265,
        rightClusterLeft: 620,
        rightClusterWidth: 260,
        nameScrollWidth: 215,
        nameClientWidth: 190,
      }),
    ).toBe(true);

    // Kiểm tra CSS đảm bảo kiểu desktop pill 32px + avatar 24px + compact circle + focus-visible
    const css = readFileSync(new URL("../styles/global.css", import.meta.url), "utf8");
    expect(css).toMatch(/\.user-profile-btn\s*\{[^}]*height:\s*32px;[^}]*padding:\s*3px 10px 3px 5px;/s);
    expect(css).toMatch(/\.user-avatar-dot\s*\{[^}]*width:\s*24px;[^}]*height:\s*24px;/s);
    expect(css).toMatch(/\.user-profile-btn:focus-visible\s*\{[^}]*outline:\s*2px solid var\(--primary\);/s);
    expect(css).toContain("@media (max-width: 720px)");
  });

  it("8a. FG-01: AccountSettingsModal mở nút nhập mã /verify-email không tự gửi mail, ẩn với admin/đã xác minh và reset verifyNote", async () => {
    const accModalSrc = readFileSync(new URL("./AccountSettingsModal.tsx", import.meta.url), "utf8").replace(/\r\n/g, "\n");
    const { AccountSettingsModal } = await import("./AuthGate");
    const fetchSpy = vi.fn(async (_input: RequestInfo | URL) => new Response(JSON.stringify({ items: [] }), { status: 200 }));
    vi.stubGlobal("fetch", fetchSpy);

    useAuthStore.setState({
      user: {
        id: 21,
        email: "hocsinh@example.edu.vn",
        displayName: "Học sinh Test",
        role: "student",
        mustChangePassword: false,
        emailVerified: false,
      },
      resolved: true,
    });
    useAppStore.getState().openAccountModal("profile");
    syncStoreForSSR();
    const unverifiedModalHtml = renderToString(<AccountSettingsModal />);
    expect(unverifiedModalHtml).toContain('id="btn-acc-resend-verification"');
    expect(unverifiedModalHtml).toContain('id="btn-acc-open-verify-email"');
    expect(fetchSpy.mock.calls.filter(([url]) => String(url).includes("/api/auth/"))).toHaveLength(0);

    // Tài khoản đã xác minh ẩn nút xác minh
    useAuthStore.setState({
      user: {
        id: 21,
        email: "hocsinh@example.edu.vn",
        displayName: "Học sinh Test",
        role: "student",
        mustChangePassword: false,
        emailVerified: true,
      },
      resolved: true,
    });
    syncStoreForSSR();
    const verifiedModalHtml = renderToString(<AccountSettingsModal />);
    expect(verifiedModalHtml).toContain('id="acc-settings-email-verified"');
    expect(verifiedModalHtml).not.toContain('id="btn-acc-open-verify-email"');

    // Admin không hiển thị luồng xác minh email người dùng
    useAuthStore.setState({
      user: {
        id: 1,
        email: "admin@example.edu.vn",
        displayName: "Quản trị viên",
        role: "admin",
        mustChangePassword: false,
        emailVerified: false,
      },
      resolved: true,
    });
    syncStoreForSSR();
    const adminModalHtml = renderToString(<AccountSettingsModal />);
    expect(adminModalHtml).not.toContain('id="acc-settings-email-verify"');
    expect(adminModalHtml).not.toContain('id="btn-acc-open-verify-email"');

    expect(accModalSrc).toContain("setVerifyNote(\"\");");
    expect(accModalSrc).toContain("setVerifySending(false);");
    expect(accModalSrc).toContain("}, [open, user?.id]);");
    expect(accModalSrc).toContain("closeAccountModal();\n                              setView(\"verify\");");
  });

  it("8b. FG-02: AuthGateModal hỗ trợ Escape, xóa password/teacherCode khi đổi tab, link Quên mật khẩu và điều hướng verify/reset/admin đúng RBAC", async () => {
    const authGateSrc = readFileSync(new URL("./AuthGateModal.tsx", import.meta.url), "utf8").replace(/\r\n/g, "\n");
    useAuthStore.setState({ authGate: "login", user: null });
    syncStoreForSSR();
    const gateLoginHtml = renderToString(<AuthGate />);
    expect(gateLoginHtml).toContain('id="btn-auth-gate-forgot"');
    expect(gateLoginHtml).toContain("Quên mật khẩu?");

    useAuthStore.setState({ authGate: "register", user: null });
    syncStoreForSSR();
    const gateRegHtml = renderToString(<AuthGate />);
    expect(gateRegHtml).not.toContain('id="btn-auth-gate-forgot"');

    // Kiểm tra hành vi auth store cập nhật verification status & user flags mà AuthGateModal đọc
    const jsonRes = (body: unknown, status = 200) =>
      new Response(JSON.stringify(body), { status, headers: { "Content-Type": "application/json" } });
    const fetchSpy = vi.fn(async (input: RequestInfo | URL) => {
      const url = String(input);
      if (url.endsWith("/api/auth/register")) {
        return jsonRes({
          user: { id: 31, email: "sv@test.edu.vn", displayName: "SV", role: "student", mustChangePassword: false, emailVerified: false },
          entitlement: { tier: "student_free", aiCallsUsedToday: 0, aiCallsDailyLimit: 15, remainingAiCalls: 15 },
          verification: { status: "pending" },
        });
      }
      if (url.endsWith("/api/auth/login")) {
        return jsonRes({
          user: { id: 32, email: "gv@test.edu.vn", displayName: "GV", role: "teacher", mustChangePassword: true, emailVerified: true },
          entitlement: { tier: "teacher_pro", aiCallsUsedToday: 0, aiCallsDailyLimit: 80, remainingAiCalls: 80 },
        });
      }
      return jsonRes({ items: [] });
    });
    vi.stubGlobal("fetch", fetchSpy);

    const syntheticInput = "fixture-cred-8ch";
    const regOk = await useAuthStore.getState().register({ email: "sv@test.edu.vn", displayName: "SV", password: syntheticInput });
    expect(regOk).toBe(true);
    expect(useAuthStore.getState().lastVerificationStatus).toBe("pending");

    const loginOk = await useAuthStore.getState().login("gv@test.edu.vn", syntheticInput);
    expect(loginOk).toBe(true);
    expect(useAuthStore.getState().user?.mustChangePassword).toBe(true);

    expect(authGateSrc).toContain('if (e.key === "Escape")');
    expect(authGateSrc).toContain("setPassword(\"\");\n    setTeacherCode(\"\");");
    expect(authGateSrc).toContain("role: role === \"admin\" ? \"student\" : role");
    expect(authGateSrc).toContain("if (curUser.mustChangePassword)");
    expect(authGateSrc).toContain('useAppStore.getState().setView("reset")');
    expect(authGateSrc).toContain('verStatus === "queued" || verStatus === "pending"');
    expect(authGateSrc).toContain('useAppStore.getState().setView("verify")');
    expect(authGateSrc).toContain('if (curUser.role === "admin")');
    expect(authGateSrc).toContain('useAppStore.getState().setView("admin")');
  });

  it("8c. FG-03: clearServerHistory và HistoryView đồng bộ xóa toàn bộ có khóa đồng thời, giữ dữ liệu local và báo lỗi khi HTTP/network thất bại", async () => {
    const histViewSrc = readFileSync(new URL("./HistoryView.tsx", import.meta.url), "utf8").replace(/\r\n/g, "\n");
    const { clearServerHistory, fetchServerHistory, historyStore } = await import("../state/history");

    const fetchSpy = vi
      .fn()
      .mockResolvedValueOnce(new Response("{}", { status: 503 }))
      .mockRejectedValueOnce(new TypeError("network timeout"))
      .mockResolvedValueOnce(new Response(JSON.stringify({ ok: true, deleted: 2 }), { status: 200 }))
      .mockResolvedValueOnce(new Response(JSON.stringify({ items: [] }), { status: 200 }))
      .mockRejectedValueOnce(new TypeError("offline during verify"));
    vi.stubGlobal("fetch", fetchSpy);

    expect(await clearServerHistory()).toBe(false);
    expect(await clearServerHistory()).toBe(false);
    expect(await clearServerHistory()).toBe(true);
    expect(await fetchServerHistory()).toEqual([]);
    expect(await fetchServerHistory()).toBeNull();
    expect(fetchSpy).toHaveBeenCalledTimes(5);

    // UI nút Xóa tất cả disable khi trống và bật khi có mục
    useAppStore.setState({ history: [] });
    syncStoreForSSR();
    const emptyHtml = renderToString(<HistoryView />);
    expect(emptyHtml).toMatch(/id="btn-history-clear-init"[^>]*disabled/);

    historyStore.clear();
    expect(histViewSrc).toContain("if (clearingAll) return;");
    expect(histViewSrc).toContain("ok = await clearServerHistory().catch(() => false);");
    expect(histViewSrc).toContain("if (!ok) {");
    expect(histViewSrc).toContain("const refreshed = await fetchServerHistory().catch(() => null);");
    expect(histViewSrc).toContain("if (refreshed === null) {");
    expect(histViewSrc).toContain("if (refreshed.length > 0) {");
    expect(histViewSrc).toContain("Chưa xác nhận được trạng thái xóa trên máy chủ do lỗi kết nối");
    expect(histViewSrc).toContain("Không thể xóa toàn bộ lịch sử trên máy chủ. Vui lòng thử lại.");
    expect(histViewSrc).toContain("historyStore.clear();");
    expect(histViewSrc).toContain('id="history-delete-error-banner"');
    expect(histViewSrc).toContain("disabled={history.length === 0 || clearingAll}");
  });

  it("8d. FG-04: logout fail-closed khi server/mạng lỗi (không tạo trạng thái đăng xuất giả), dọn sạch đích/draft khi thành công và /account có quick actions", async () => {
    const topNavSrc = readFileSync(new URL("./TopNav.tsx", import.meta.url), "utf8").replace(/\r\n/g, "\n");
    const leftSidebarSrc = readFileSync(new URL("./LeftSidebar.tsx", import.meta.url), "utf8").replace(/\r\n/g, "\n");
    const adminSrc = readFileSync(new URL("./AdminWorkspaceView.tsx", import.meta.url), "utf8").replace(/\r\n/g, "\n");
    const appSrc = readFileSync(new URL("../App.tsx", import.meta.url), "utf8").replace(/\r\n/g, "\n");

    const studentUser = {
      id: 41,
      email: "hocsinh@example.edu.vn",
      displayName: "Học sinh",
      role: "student" as const,
      mustChangePassword: false,
      emailVerified: true,
    };
    const jsonRes = (body: unknown, status = 200) =>
      new Response(JSON.stringify(body), { status, headers: { "Content-Type": "application/json" } });

    // Case 1: POST /api/auth/logout HTTP 500 + /api/auth/me vẫn trả user -> trả false & GIỮ user
    vi.stubGlobal(
      "fetch",
      vi.fn(async (input: RequestInfo | URL) => {
        const url = String(input);
        if (url.endsWith("/api/auth/logout")) return jsonRes({ detail: "ERROR" }, 500);
        if (url.endsWith("/api/auth/me")) return jsonRes({ user: studentUser });
        return jsonRes({ items: [] });
      }),
    );
    useAuthStore.setState({ user: studentUser, resolved: true });
    expect(await useAuthStore.getState().logout()).toBe(false);
    expect(useAuthStore.getState().user?.id).toBe(41);

    // Case 2: POST /api/auth/logout lỗi mạng + /api/auth/me lỗi mạng -> trả false & GIỮ user
    vi.stubGlobal(
      "fetch",
      vi.fn().mockRejectedValue(new TypeError("offline")),
    );
    expect(await useAuthStore.getState().logout()).toBe(false);
    expect(useAuthStore.getState().user?.id).toBe(41);

    // Case 3: POST /api/auth/logout HTTP 200 + /api/auth/me { user: null } -> trả true & xóa user
    vi.stubGlobal(
      "fetch",
      vi.fn(async (input: RequestInfo | URL) => {
        const url = String(input);
        if (url.endsWith("/api/auth/logout")) return jsonRes({ ok: true }, 200);
        if (url.endsWith("/api/auth/me")) return jsonRes({ user: null });
        return jsonRes({ items: [] });
      }),
    );
    expect(await useAuthStore.getState().logout()).toBe(true);
    expect(useAuthStore.getState().user).toBeNull();

    // Case 4: Session đã hết hạn (POST /api/auth/logout 401) + /api/auth/me { user: null } -> trả true & đồng bộ logged out
    vi.stubGlobal(
      "fetch",
      vi.fn(async (input: RequestInfo | URL) => {
        const url = String(input);
        if (url.endsWith("/api/auth/logout")) return jsonRes({ detail: "UNAUTHORIZED" }, 401);
        if (url.endsWith("/api/auth/me")) return jsonRes({ user: null });
        return jsonRes({ items: [] });
      }),
    );
    useAuthStore.setState({ user: studentUser, resolved: true });
    expect(await useAuthStore.getState().logout()).toBe(true);
    expect(useAuthStore.getState().user).toBeNull();

    // Cổng dọn dẹp ở TopNav, LeftSidebar, AdminWorkspaceView đều báo lỗi toast khi !ok và chỉ dọn khi ok
    for (const [label, src] of [
      ["TopNav.tsx", topNavSrc],
      ["LeftSidebar.tsx", leftSidebarSrc],
      ["AdminWorkspaceView.tsx", adminSrc],
    ] as const) {
      expect(src, label).toContain("void logout().then((ok) => {");
      expect(src, label).toContain('id: "auth-logout-failed"');
      expect(src, label).toContain('tone: "error"');
      expect(src, label).toContain('title: "Không thể đăng xuất"');
    }
    expect(topNavSrc).toContain('import("./ProblemInput")');
    expect(adminSrc).toContain('import("./landing/landing-geometry-data")');
    expect(adminSrc).toContain('import("./ProblemInput")');

    // /account page quick actions
    expect(appSrc).toContain('id="btn-account-page-open-settings"');
    expect(appSrc).toContain('id="btn-account-page-verify"');
    expect(appSrc).toContain('id="btn-account-page-go-home"');
  });

  it("clears draft/active state, closes last tab to entered home, and wipes Account A state including attachments on Account B switch", () => {
    vi.stubGlobal(
      "fetch",
      vi.fn(async () => new Response(JSON.stringify({ items: [] }), { status: 200 })),
    );

    const draftClearedSpy = vi.fn();
    const unregisterDraftClear = registerDraftAttachmentsClearHandler(draftClearedSpy);
    try {
      const sample = publicCatalog()[0]!;
      useAuthStore.setState({
        user: {
          id: 101,
          email: "account.a@example.test",
          displayName: "User A",
          role: "student",
          mustChangePassword: false,
          emailVerified: true,
        },
        resolved: true,
      });

      useAppStore.getState().loadEnvelope(sample.envelope, sample.id);
      expect(useAppStore.getState().active).not.toBeNull();
      const firstSimTabId = useAppStore.getState().activeTabId!;

      // Switching to draft tab clears previous simulation pointers
      useAppStore.getState().openDraftWorkspaceTab();
      useAppStore.getState().activateWorkspaceTab("tab-draft-new");
      expect(useAppStore.getState().active).toBeNull();
      expect(useAppStore.getState().activeSampleId).toBeNull();
      expect(useAppStore.getState().activeHistoryId).toBeNull();

      // Re-activate sim tab, close both tabs -> last close returns to entered home (guestEnteredApp: true)
      useAppStore.getState().activateWorkspaceTab(firstSimTabId);
      useAppStore.getState().closeWorkspaceTab(firstSimTabId);
      useAppStore.getState().closeWorkspaceTab("tab-draft-new");
      expect(useAppStore.getState().view).toBe("home");
      expect(useAppStore.getState().guestEnteredApp).toBe(true);

      // Account A -> Account B switch wipes workspace, library, shared viewer, and registered draft attachments
      useAppStore.getState().loadEnvelope(sample.envelope, sample.id);
      useAppStore.setState({
        libraryTabOpen: true,
        activeShareId: "stale-share-id",
        leftRailSearchQuery: "secret query",
        leftRailSearchOpen: true,
      });
      draftClearedSpy.mockClear();
      useAuthStore.setState({
        user: {
          id: 202,
          email: "account.b@example.test",
          displayName: "User B",
          role: "teacher",
          mustChangePassword: false,
          emailVerified: true,
        },
        resolved: true,
      });

      const afterSwitch = useAppStore.getState();
      expect(afterSwitch.view).toBe("home");
      expect(afterSwitch.workspaceTabs).toEqual([]);
      expect(afterSwitch.active).toBeNull();
      expect(afterSwitch.activeShareId).toBeNull();
      expect(afterSwitch.libraryTabOpen).toBe(false);
      expect(afterSwitch.leftRailSearchOpen).toBe(false);
      expect(afterSwitch.leftRailSearchQuery).toBe("");
      expect(draftClearedSpy).toHaveBeenCalledTimes(1);
    } finally {
      unregisterDraftClear();
    }
  });

});
