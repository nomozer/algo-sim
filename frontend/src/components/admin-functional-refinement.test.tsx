import { readFileSync } from "node:fs";
import { beforeEach, describe, expect, it } from "vitest";
import { renderToString } from "react-dom/server";
import {
  AdminWorkspaceView,
  buildBulkErrorCsvContent,
  computeFloatingMenuPosition,
  foldAdminSearchText,
  formatActivationInviteLabel,
  getBulkConfirmModalSpec,
  getConfirmModalSpec,
  resolveAdminDataLoadState,
  resolveAdminDotsActionScope,
  sanitizeCsvFormulaCell,
  type AdminUserItem,
} from "./AdminWorkspaceView";
import { useAuthStore } from "../state/auth";
import { useAppStore } from "../state/store";
import { ToastContainer, useToastStore } from "./TopNav";

function makeSampleUsers(): AdminUserItem[] {
  return [
    {
      id: 1,
      name: "Quản trị Hệ thống",
      email: "admin@example.test",
      username: "admin",
      emailVerified: true,
      role: "admin",
      status: "active",
      school: "Hệ thống Axo",
      joinedAt: "28/11/2026",
      joinedTs: 1764288000000,
      dailyLimit: 500,
      tokenCap: 500000,
      usedToday: 0,
      tokensToday: "Chưa đo token",
    },
    {
      id: 2,
      name: "Phạm Gia Hân",
      email: "user.han99@example.test",
      username: null,
      emailVerified: false,
      role: "student",
      status: "pending_activation",
      school: "THPT Bùi Thị Xuân",
      joinedAt: "27/11/2026",
      joinedTs: 1764201600000,
      dailyLimit: 15,
      tokenCap: 45000,
      usedToday: 3,
      tokensToday: "Chưa đo token",
    },
    {
      id: 3,
      name: "Nguyễn Văn Khôi",
      email: "khoi@example.test",
      username: null,
      emailVerified: true,
      role: "student",
      status: "active",
      school: "THPT Chu Văn An",
      joinedAt: "26/11/2026",
      joinedTs: 1764115200000,
      dailyLimit: 15,
      tokenCap: 45000,
      usedToday: 2,
      tokensToday: "Chưa đo token",
    },
  ];
}

describe("AdminWorkspaceView — Functional Refinement & Honesty Gates", () => {
  beforeEach(() => {
    useAppStore.getState().reset();
    useAuthStore.setState({
      user: {
        id: 1,
        email: "admin@example.test",
        displayName: "Quản trị Hệ thống",
        role: "admin",
        mustChangePassword: false,
      },
      resolved: true,
      busy: false,
      error: null,
    });
    Object.assign(useAppStore.getInitialState(), useAppStore.getState());
    Object.assign(useAuthStore.getInitialState(), useAuthStore.getState());
  });

  it("folds Vietnamese diacritics and letter đ/Đ cleanly for search matching", () => {
    expect(foldAdminSearchText("Phạm Gia Hân · Đặng")).toBe("pham gia han · dang");
    expect(foldAdminSearchText("Nguyễn Văn Khôi")).toContain("van khoi");
  });

  it("renders action-specific #admin-confirm-modal copy across all 6 action types", () => {
    const target = makeSampleUsers()[1];
    const specs = (
      ["grant_teacher", "revert_student", "lock", "unlock", "delete_account", "reset_password"] as const
    ).map((t) => getConfirmModalSpec(t, target));

    expect(new Set(specs.map((s) => s.title)).size).toBe(6);
    expect(specs[4].title).toBe("Xóa tài khoản?");
    expect(specs[4].policyNote).toContain("vĩnh viễn");
    expect(specs[4].policyNote).toContain("lớp học");
    expect(specs[4].confirmLabel).toBe("Xóa tài khoản");
    // Reset password copy must be honest: logs request and does NOT claim an email is sent
    expect(specs[5].confirmLabel).toBe("Ghi nhận yêu cầu");
    expect(specs[5].desc).toContain("không tự gửi email đặt lại mật khẩu");
  });

  it("enforces framed 2-control Header (no caret), 4-card aligned Overview, honest analysesToday/system health, simplified Hạn mức sử dụng, merged Accounts usage, and shared Toast", () => {
    const html = renderToString(
      <AdminWorkspaceView
        initialTab="overview"
        initialUsersFixture={makeSampleUsers()}
        initialOverviewFixture={{
          analysesToday: 1,
          totalAnalyses: 2,
          succeededRequests: 1,
          analyses7d: 2,
          dbConnected: true,
          databaseDialect: "postgresql",
        }}
      />,
    );
    // Header has ONLY Bell + Avatar (no manual refresh button, no chevron caret on Avatar)
    expect(html).not.toContain('id="btn-admin-refresh"');
    expect(html).toContain('id="btn-admin-notif-bell"');
    expect(html).toContain('id="btn-admin-account-menu"');
    expect(html).not.toContain('class="admin-hdr-caret"');
    // Private dark Admin toast is completely removed in favor of shared Light-Mode ToastContainer
    expect(html).not.toContain('id="admin-action-toast"');
    // Avatar dropdown uses restrained role pill instead of loud terracotta chip
    expect(html).toContain('class="admin-acc-role-pill"');
    // Overview has strictly 4 KPI cards with concise titles and zero decorative badges or hardcoded req/phút
    expect((html.match(/class="admin-kpi-card"/g) ?? []).length).toBe(4);
    expect(html).toContain("Tổng tài khoản");
    expect(html).toContain("Yêu cầu chờ duyệt");
    expect(html).toContain("Lượt phân tích hôm nay");
    expect(html).toContain("Trạng thái hệ thống");
    expect(html).not.toContain("req/phút");
    expect(html).not.toContain("Đang quản lý");
    expect(html).not.toContain("Đang bảo vệ");
    expect(html).not.toContain("Đã ghi nhận");
    // Tổng usedToday của users là 5, nhưng analysesToday từ server là 1 -> không bị ép lên 5 và không lặp đơn vị "lượt"
    expect(html).toContain('<span>Lượt phân tích hôm nay</span></div><div class="admin-kpi-val">1</div>');
    expect(html).not.toContain(">1 lượt<");
    expect(html).not.toContain(">5 lượt<");
    // aiServiceConfigured === null -> Chưa xác định thay vì Hoạt động giả
    expect(html).toContain("Chưa xác định");
    expect(html).toContain("CSDL: PostgreSQL");
    // System Settings tab simplified to enforced "Hạn mức sử dụng" and honest "Trạng thái dịch vụ"
    expect(html).toContain("Hạn mức sử dụng");
    expect(html).not.toContain("Hạn mức và chi phí");
    expect(html).toContain('id="inp-q-student-req"');
    expect(html).toContain('id="inp-q-teacher-req"');
    expect(html).not.toContain('id="inp-q-student-tok"');
    expect(html).not.toContain('id="inp-q-student-rate"');
    expect(html).not.toContain('id="inp-q-budget-vnd"');
    expect(html).not.toContain('id="btn-q-autocutoff-trigger"');
    expect(html).toContain("Trạng thái dịch vụ");
    expect(html).not.toContain('class="service-status-banner"');

    // Local-only mode must render honestly without mislabeling as "AI đang tắt"
    const localOnlyHtml = renderToString(
      <AdminWorkspaceView
        initialTab="overview"
        initialUsersFixture={makeSampleUsers()}
        initialOverviewFixture={{
          dbConnected: true,
          databaseDialect: "postgresql",
          allowLiveAi: false,
          aiServiceConfigured: false,
          runtimeDiagnostics: {
            hybridRouteMode: "local-only",
            localOnlyMode: true,
            localParserAvailable: true,
            localParserVersion: "typed-fact-local-parser/2",
            localSlmProvisioned: true,
            localSlmLoaded: false,
            engineVersion: "geometry-function-engine/24",
          },
        }}
      />,
    );
    expect(localOnlyHtml).toContain("Hoạt động (Cục bộ)");
    expect(localOnlyHtml).not.toContain("AI đang tắt");

    const accountsHtml = renderToString(
      <AdminWorkspaceView initialTab="accounts" initialUsersFixture={makeSampleUsers()} />,
    );
    expect(accountsHtml).toContain("Đã xác minh email");
    expect(accountsHtml).toContain("Chưa xác minh email");
    expect(accountsHtml).toContain('placeholder="Tìm kiếm tài khoản..."');
    // Accounts has square checkboxes (Admin protected/disabled), filter active/count hooks, and merged usage column
    expect(accountsHtml).toContain('id="chk-select-all-accounts"');
    expect(accountsHtml).toContain('class="admin-square-checkbox"');
    expect(accountsHtml).toContain('data-account-checkbox-id="1" disabled=""');
    expect(accountsHtml).toContain("Sử dụng hôm nay");
    expect(accountsHtml).not.toContain("Hạn mức AI / ngày");
    expect(accountsHtml).not.toContain("Chưa đo token");
  });

  it("computes exact live-measured floating row menu placement for downward, upward flip, short viewport, and narrow mobile bounds", () => {
    // 1. Top row on 1440x900 opens downward, right-aligned to trigger, exact 6px gap
    const topPos = computeFloatingMenuPosition(
      { top: 220, bottom: 248, left: 1350, right: 1380 },
      { width: 274, height: 226 },
      { width: 1440, height: 900 },
      { gap: 6, margin: 12, headerClearance: 56 },
    );
    expect(topPos.flippedUp).toBe(false);
    expect(topPos.top).toBe(254); // 248 + 6
    expect(topPos.left).toBe(1106); // 1380 - 274

    // 2. Last row on short 1366x680 flips upward using REAL measured menu height (exact 6px gap, zero 74px drift)
    const bottomPos = computeFloatingMenuPosition(
      { top: 618, bottom: 646, left: 1300, right: 1330 },
      { width: 274, height: 227 },
      { width: 1366, height: 680 },
      { gap: 6, margin: 12, headerClearance: 56 },
    );
    expect(bottomPos.flippedUp).toBe(true);
    expect(bottomPos.top + 227).toBe(612); // 618 - 6 = exact 6px above trigger!
    expect(bottomPos.top).toBeGreaterThanOrEqual(68);

    // 3. Narrow 320px viewport clamps left >= margin and never overflows right edge
    const narrowPos = computeFloatingMenuPosition(
      { top: 300, bottom: 328, left: 260, right: 290 },
      { width: 274, height: 220 },
      { width: 320, height: 680 },
      { gap: 6, margin: 12, headerClearance: 56 },
    );
    expect(narrowPos.left).toBeGreaterThanOrEqual(12);
    expect(narrowPos.left + 274).toBeLessThanOrEqual(320 - 12);
  });

  it("resolves single vs bulk row menu targets, mixed eligibility, Admin exclusion, and bulk confirmation specs accurately", () => {
    const sample = makeSampleUsers();
    const adminU = sample[0];
    const studentA = sample[1];
    const studentB = sample[2];
    const lockedC: AdminUserItem = {
      ...studentB,
      id: 4,
      name: "Trần Bị Khóa",
      email: "locked@example.test",
      status: "locked",
    };
    const unselectedD: AdminUserItem = {
      ...studentB,
      id: 5,
      name: "Lê Chưa Chọn",
      email: "unselected@example.test",
      role: "teacher",
      status: "verified",
    };

    // Case A: no selection -> single row scope
    const scopeA = resolveAdminDotsActionScope(studentA, []);
    expect(scopeA.isBulkContext).toBe(false);
    expect(scopeA.bulkTargets.map((u) => u.id)).toEqual([studentA.id]);

    // Case B: multi selection + opening menu on a selected row -> bulk scope excluding Admin + mixed eligibility
    const scopeB = resolveAdminDotsActionScope(studentB, [adminU, studentA, studentB, lockedC]);
    expect(scopeB.isBulkContext).toBe(true);
    expect(scopeB.bulkTargets.map((u) => u.id)).toEqual([studentA.id, studentB.id, lockedC.id]);
    expect(scopeB.eligibleLock.map((u) => u.id)).toEqual([studentA.id, studentB.id]);
    expect(scopeB.eligibleUnlock.map((u) => u.id)).toEqual([lockedC.id]);
    expect(scopeB.eligibleDelete.length).toBe(3);

    // Case C: multi selection + opening menu on an UNSELECTED row -> strictly single target D!
    const scopeC = resolveAdminDotsActionScope(unselectedD, [studentA, studentB, lockedC]);
    expect(scopeC.isBulkContext).toBe(false);
    expect(scopeC.bulkTargets.map((u) => u.id)).toEqual([unselectedD.id]);

    // Bulk confirmation specs include counts, role breakdown, and skipped note
    const lockSpec = getBulkConfirmModalSpec("lock", scopeB.eligibleLock, 1);
    expect(lockSpec.title).toBe("Khóa 2 tài khoản?");
    expect(lockSpec.confirmLabel).toBe("Khóa 2 tài khoản");
    expect(lockSpec.skippedNote).toContain("1 tài khoản đã khóa");

    const delSpec = getBulkConfirmModalSpec("delete_account", [studentA, unselectedD], 0);
    expect(delSpec.title).toBe("Xóa 2 tài khoản?");
    expect(delSpec.desc).toBe("");
    expect(delSpec.policyNote).toContain("không thể khôi phục");
    expect(delSpec.policyNote).toContain("lớp học");
    expect(delSpec.policyNote).not.toContain("siêu dữ liệu hồ sơ");
  });

  it("enforces shared modal/button tokens, simplified Delete & Quota modals, unified Details actions, and dynamic non-hardcoded runtime diagnostics", () => {
    const src = readFileSync(
      new URL("./AdminWorkspaceView.tsx", import.meta.url),
      "utf8",
    ).replace(/\r\n/g, "\n");
    const css = readFileSync(
      new URL("../styles/global.css", import.meta.url),
      "utf8",
    ).replace(/\r\n/g, "\n");
    expect(src).not.toContain("fallback to local update in offline preview");
    expect(src).not.toContain("fallback in offline preview");
    expect(src).not.toContain("ignore in offline preview");
    expect(src).not.toContain("admin@axo.edu.vn");
    expect(src).toContain('id="admin-load-error-banner"');
    expect(src).toContain('id="btn-admin-retry-overview"');
    expect(src).toContain('id="btn-admin-empty-reset"');
    expect(src).toContain('id="detail-user-email-verified"');
    expect(src).toContain('className="service-info-list"');
    expect(src).not.toContain('className="service-status-banner"');
    expect(src).not.toContain('className="admin-hdr-caret"');
    expect(src).toContain('id="btn-admin-notif-view-all"');
    expect(src).toContain("has-active-filters");
    expect(src).toContain("filter-active-badge show");
    expect(src).toContain('"/api/admin/users/bulk"');
    expect(src).toContain('dotsTargetUser.role !== "admin"');
    expect(src).toContain("useToastStore.getState().showToast");
    expect(src).not.toContain('id="admin-action-toast"');
    expect(src).not.toContain("gemini-2.5-flash");
    const shellBaseCss = readFileSync(
      new URL("../styles/shell-base.css", import.meta.url),
      "utf8",
    ).replace(/\r\n/g, "\n");
    const accModalSrc = readFileSync(
      new URL("./AccountSettingsModal.tsx", import.meta.url),
      "utf8",
    ).replace(/\r\n/g, "\n");
    // Delete refinement + strict design preservation for Quota & Details & Account Settings & Search/Filter & Toast
    expect(src).not.toContain("Phạm vi đối tượng");
    expect(src).not.toContain("siêu dữ liệu hồ sơ");
    expect(src).toContain('id="btn-modal-user-bump-10"');
    expect(src).toContain('id="btn-modal-reset-user-quota"');
    expect(src).not.toContain('id="chk-quota-inherit-default"');
    // Desktop Account Details preserves inline buttons at unified 36px; mobile <= 680px keeps compact Thao tác popover
    expect(src).toContain("user-detail-foot-left-desktop");
    expect(src).toContain("user-detail-foot-mobile-menu");
    expect(src).toContain('id="btn-detail-adjust-quota"');
    expect(src).toContain('id="btn-detail-toggle-lock"');
    expect(src).toContain('id="btn-detail-reset-pw"');
    expect(src).toContain('id="btn-detail-mobile-actions"');
    // Account Settings: #btn-submit-acc-pw preserves neutral btn-admin-sm color at 36px height
    expect(accModalSrc).toMatch(/className="btn-admin-sm"\s+id="btn-submit-acc-pw"/);
    expect(css).toContain(".account-settings-dialog .acc-modal-actions-row .btn-admin-sm");
    expect(css).toContain(".account-settings-dialog .auth-input");
    // Search & Filter parity: min-height overrides .auth-input 44px
    expect(css).toMatch(/\.admin-accounts-search-col \.auth-input\s*\{[^}]*min-height:\s*var\(--axo-btn-md-h\)/);
    // Shared Toast CSS lives solely in shell-base.css (eagerly imported in main.tsx) with zero duplication in global.css
    expect(css).not.toMatch(/^\.axo-toast-stack\s*\{/m);
    expect(css).not.toMatch(/^\.axo-composer-toast\s*\{/m);
    expect(shellBaseCss).toMatch(/\.axo-composer-toast\s*\{[^}]*align-items:\s*flex-start/);
    expect(shellBaseCss).toMatch(/\.axo-composer-toast-desc\s*\{[^}]*overflow-wrap:\s*anywhere/);
    expect(shellBaseCss).toContain("z-index: 320;");
    // Honest static module presence wording (no false live health probe claim)
    expect(src).toContain("Có sẵn mô-đun");
    // Dynamic model name changes when fixture changes (zero frontend hardcoding)
    expect(src).toContain("rt?.externalAiModel ?? overviewStats.configuredModelId");
    // Honest CSV download error handling: never claim success if Blob/URL creation throws
    expect(src).toContain("Không thể tạo hoặc tải tệp mẫu CSV trên trình duyệt này.");
    expect(src).toContain("Không thể tạo hoặc tải tệp danh sách lỗi CSV trên trình duyệt này.");
    // Shared modal body flex-column layout & normalized button token height
    expect(css).toContain(".axo-modal-dialog .btn-auth-primary");
    expect(css).toContain("height: var(--axo-btn-md-h);");
    expect(css).toContain("gap: var(--axo-modal-gap);");
    expect(src).toContain("defaultRoleLimit =\n              detailUser.role === \"admin\"\n                ? 500");
  });

  it("verifies shared ToastContainer & useToastStore across all 4 tones, deduplication, cap-3 stacking, aria-atomic, and live roles", () => {
    const store = useToastStore.getState();
    store.clearToasts();

    const id1 = store.showToast({ tone: "info", title: "Thông tin tải tệp CSV dài axo-danh-sach-tai-khoan-2026-11-28.csv", durationMs: 0 });
    const id1Dup = store.showToast({ tone: "info", title: "Thông tin tải tệp CSV dài axo-danh-sach-tai-khoan-2026-11-28.csv", durationMs: 0 });
    expect(id1Dup).toBe(id1);
    expect(useToastStore.getState().toasts.length).toBe(1);

    store.showToast({ tone: "success", title: "Đã lưu hạn mức", durationMs: 0 });
    store.showToast({ tone: "warning", title: "Có 1 dòng lỗi", durationMs: 0 });
    store.showToast({ tone: "error", title: "Không thể xóa tài khoản", description: "Ràng buộc dữ liệu lớp học", durationMs: 0 });
    // Cap at 3 most recent stacked toasts
    const stacked = useToastStore.getState().toasts;
    expect(stacked.length).toBe(3);
    expect(stacked.map((t) => t.tone)).toEqual(["success", "warning", "error"]);

    // Sync Zustand SSR initial snapshot before renderToString (React 19 useSyncExternalStore getServerSnapshot)
    const prevInitToasts = useToastStore.getInitialState().toasts;
    try {
      Object.assign(useToastStore.getInitialState(), useToastStore.getState());
      const html = renderToString(<ToastContainer />);
      expect(html).toContain('aria-live="polite"');
      expect(html).toContain('aria-atomic="true"');
      expect(html).toContain('data-toast-tone="success" role="status"');
      expect(html).toContain('data-toast-tone="warning" role="status"');
      expect(html).toContain('data-toast-tone="error" role="alert"');
      expect(html).toContain("axo-composer-toast-close");
    } finally {
      Object.assign(useToastStore.getInitialState(), { toasts: prevInitToasts });
    }

    store.dismissToast(stacked[0].id);
    expect(useToastStore.getState().toasts.length).toBe(2);
    store.clearToasts();
    expect(useToastStore.getState().toasts.length).toBe(0);
  });

  it("renders persistent Notification controls (unread badge separated from Overview KPI) and explicit activation invite controls", () => {
    const sample = makeSampleUsers();
    sample.push({
      id: 9,
      name: "Cô Hoa Chờ Duyệt",
      email: "hoa.pending@example.test",
      role: "student",
      status: "pending_teacher",
      school: "THPT Lê Quý Đôn",
      joinedAt: "28/11/2026",
      joinedTs: 1764288000000,
      dailyLimit: 15,
      tokenCap: 45000,
      usedToday: 0,
      tokensToday: "Chưa đo token",
    });

    const html = renderToString(
      <AdminWorkspaceView
        initialTab="overview"
        initialUsersFixture={sample}
        initialOverviewFixture={{
          notifications: {
            items: [],
            unreadCount: 0,
            visibleCount: 0,
            totalPendingCount: 1,
          },
        }}
      />,
    );
    // Overview KPI still shows real pendingTeacherCount (1) even when notification was read/dismissed
    expect(html).toContain("Yêu cầu chờ duyệt");
    expect(html).toContain('<div class="admin-kpi-val">1</div>');
    expect(html).toContain("admin-kpi-inline-link");
    // Unread Bell badge is hidden when unreadCount === 0
    expect(html).not.toContain('id="admin-notif-badge"');
    // Footer keeps "Xem tất cả yêu cầu" even when items are dismissed
    expect(html).toContain('id="btn-admin-notif-view-all"');
    // No "dismiss all" control anywhere
    expect(html).not.toContain("Xóa tất cả thông báo");

    // Honest activation invite labels
    expect(formatActivationInviteLabel(undefined)).toBe("Chưa gửi");
    expect(formatActivationInviteLabel("not_sent")).toBe("Chưa gửi");
    expect(formatActivationInviteLabel("accepted")).toBe("Nhà cung cấp đã chấp nhận gửi");
    expect(formatActivationInviteLabel("failed")).toBe("Gửi thất bại");
    expect(formatActivationInviteLabel("activated")).toBe("Đã kích hoạt");

    // Bulk dots scope strictly filters eligibleActivation === pending_activation
    const scope = resolveAdminDotsActionScope(sample[1], sample);
    expect(scope.eligibleActivation.map((u) => u.id)).toEqual([2]);

    // Honest CSV download initiation wording + explicit activation buttons + SR unread semantics
    const src = readFileSync(new URL("./AdminWorkspaceView.tsx", import.meta.url), "utf8").replace(/\r\n/g, "\n");
    const css = readFileSync(new URL("../styles/global.css", import.meta.url), "utf8").replace(/\r\n/g, "\n");
    expect(src).toContain("Đã bắt đầu tải xuống tệp");
    expect(src).toContain('id="btn-bulk-result-send-activation"');
    expect(src).toContain('id="btn-detail-send-activation"');
    expect(src).toContain('id="btn-admin-notif-mark-all-read"');
    expect(src).toContain('item.isRead ? "Đã đọc: " : "Chưa đọc: "');
    // Unread notification row uses neutral surface + blue dot (no fixed blue row tint)
    expect(css).toContain(".admin-notif-row.is-unread {\n  background: var(--surface);");
    expect(css).not.toContain(".admin-notif-row.is-unread {\n  background: var(--accent-sky-tint);");
  });

  it("neutralizes CSV formula cells and merges client validation + server-rejected rows sorted by rowNum", () => {
    expect(sanitizeCsvFormulaCell("=CMD|'/C calc'!A0")).toBe("\"'=CMD|'/C calc'!A0\"");
    expect(sanitizeCsvFormulaCell("+SUM(1,2)")).toBe("\"'+SUM(1,2)\"");
    expect(sanitizeCsvFormulaCell("-2+3")).toBe("\"'-2+3\"");
    expect(sanitizeCsvFormulaCell("@SUM(A1)")).toBe("\"'@SUM(A1)\"");
    expect(sanitizeCsvFormulaCell("\tmalicious")).toBe("\"'\tmalicious\"");
    expect(sanitizeCsvFormulaCell('Normal "Text"')).toBe('"Normal ""Text"""');

    const csv = buildBulkErrorCsvContent([
      {
        rowNum: 5,
        rawName: "Server Rejected",
        rawEmail: "dup@example.test",
        rawSchool: "THPT B",
        reason: "=HTTP_409_EMAIL_EXISTS",
      },
      {
        rowNum: 2,
        rawName: "=1+1",
        rawEmail: "bad-email",
        rawSchool: "+THPT A",
        reason: "Email không hợp lệ",
      },
    ]);
    const lines = csv.split("\r\n");
    expect(lines).toHaveLength(3);
    expect(lines[1]).toContain('2,"\'=1+1","bad-email","\'+THPT A","Email không hợp lệ"');
    expect(lines[2]).toContain('5,"Server Rejected","dup@example.test","THPT B","\'=HTTP_409_EMAIL_EXISTS"');
  });

  it("distinguishes all 5 Admin Dashboard states (§6): loading, ready with real 0 accounts, query_failed, disconnected, service_unavailable — never renders fake 0 while unavailable", () => {
    // 1. State classifier matrix
    expect(
      resolveAdminDataLoadState({
        overviewLoaded: false,
        overviewLoading: true,
        overviewError: null,
        overviewFailureKind: null,
        dbConnected: null,
      }),
    ).toMatchObject({ state: "loading", isInitialLoading: true, dataUnavailable: true });

    expect(
      resolveAdminDataLoadState({
        overviewLoaded: true,
        overviewLoading: false,
        overviewError: null,
        overviewFailureKind: null,
        dbConnected: true,
      }),
    ).toMatchObject({ state: "ready", isInitialLoading: false, dataUnavailable: false });

    expect(
      resolveAdminDataLoadState({
        overviewLoaded: false,
        overviewLoading: false,
        overviewError: "Không thể kết nối tới máy chủ quản trị.",
        overviewFailureKind: "disconnected",
        dbConnected: null,
      }),
    ).toMatchObject({
      state: "disconnected",
      dataUnavailable: true,
      bannerTitle: "Mất kết nối tới máy chủ quản trị",
    });

    expect(
      resolveAdminDataLoadState({
        overviewLoaded: false,
        overviewLoading: false,
        overviewError: "Dịch vụ tạm gián đoạn.",
        overviewFailureKind: "service_unavailable",
        dbConnected: null,
      }),
    ).toMatchObject({
      state: "service_unavailable",
      dataUnavailable: true,
      bannerTitle: "Dịch vụ quản trị tạm thời không khả dụng",
    });

    expect(
      resolveAdminDataLoadState({
        overviewLoaded: false,
        overviewLoading: false,
        overviewError: "Lỗi truy vấn CSDL.",
        overviewFailureKind: "query_failed",
        dbConnected: null,
      }),
    ).toMatchObject({
      state: "query_failed",
      dataUnavailable: true,
      bannerTitle: "Truy vấn dữ liệu quản trị thất bại",
    });

    expect(
      resolveAdminDataLoadState({
        overviewLoaded: true,
        overviewLoading: false,
        overviewError: null,
        overviewFailureKind: null,
        dbConnected: false,
      }),
    ).toMatchObject({
      state: "query_failed",
      bannerTitle: "Truy vấn cơ sở dữ liệu gặp lỗi",
    });

    // 2. Initial loading render (no fixture): ZERO fake "0" KPIs or "(0)" links; shows loading banner & "—"
    const loadingOverviewHtml = renderToString(<AdminWorkspaceView initialTab="overview" />).replace(
      /<!--.*?-->/g,
      "",
    );
    expect(loadingOverviewHtml).toContain('data-admin-load-state="loading"');
    expect(loadingOverviewHtml).toContain('id="admin-loading-banner"');
    expect(loadingOverviewHtml).toContain("Đang tải dữ liệu quản trị từ máy chủ...");
    expect(loadingOverviewHtml).toContain("Xem tất cả tài khoản (—)");
    expect(loadingOverviewHtml).not.toContain("Xem tất cả tài khoản (0)");
    expect(loadingOverviewHtml).not.toContain('<div class="admin-kpi-val">0</div>');
    expect(loadingOverviewHtml).not.toContain("Chưa cài đặt trọng số mô hình cục bộ trên máy chủ");
    expect(loadingOverviewHtml).toContain('id="settings-quota-loading"');

    // 3. Successful query with REAL 0 accounts: explicitly shows real 0 + truthful empty copy (not filter-mismatch copy)
    const zeroAccountsOverviewHtml = renderToString(
      <AdminWorkspaceView
        initialTab="overview"
        initialUsersFixture={[]}
        initialOverviewFixture={{
          dbConnected: true,
          databaseDialect: "sqlite",
          analysesToday: 0,
          totalAnalyses: 0,
          succeededRequests: 0,
          analyses7d: 0,
          runtimeDiagnostics: {
            hybridRouteMode: "local-only-scoped",
            localOnlyMode: true,
            localParserAvailable: true,
            localSlmProvisioned: true,
            localSlmLoaded: true,
            localSlmModel: "qwen3-0.6b-axo-v9-q4_k_m",
            engineVersion: "geometry-function-engine/24",
          },
        }}
      />,
    ).replace(/<!--.*?-->/g, "");
    expect(zeroAccountsOverviewHtml).toContain('data-admin-load-state="ready"');
    expect(zeroAccountsOverviewHtml).toContain('<div class="admin-kpi-val">0</div>');
    expect(zeroAccountsOverviewHtml).toContain("Xem tất cả tài khoản (0)");

    const zeroAccountsTabHtml = renderToString(
      <AdminWorkspaceView
        initialTab="accounts"
        initialUsersFixture={[]}
        initialOverviewFixture={{ dbConnected: true, databaseDialect: "sqlite" }}
      />,
    ).replace(/<!--.*?-->/g, "");
    expect(zeroAccountsTabHtml).toContain("Chưa có tài khoản nào trong hệ thống.");
    expect(zeroAccountsTabHtml).not.toContain("Không tìm thấy tài khoản nào phù hợp với bộ lọc hiện tại.");

    // 4. Local-only mode with unprovisioned SLM does NOT falsely claim "Hoạt động (Cục bộ)"
    const missingSlmHtml = renderToString(
      <AdminWorkspaceView
        initialTab="overview"
        initialUsersFixture={makeSampleUsers()}
        initialOverviewFixture={{
          dbConnected: true,
          databaseDialect: "sqlite",
          localSlmReady: false,
          runtimeDiagnostics: {
            hybridRouteMode: "local-only-scoped",
            localOnlyMode: true,
            localParserAvailable: true,
            localSlmProvisioned: false,
            localSlmLoaded: false,
            engineVersion: "geometry-function-engine/24",
          },
        }}
      />,
    ).replace(/<!--.*?-->/g, "");
    expect(missingSlmHtml).toContain("Thiếu mô hình đọc đề");
    expect(missingSlmHtml).not.toContain("Hoạt động (Cục bộ)");
  });
});
