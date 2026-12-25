import { readFileSync } from "node:fs";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { renderToString } from "react-dom/server";
import { HomeView } from "./HomeView";
import {
  ProblemInput,
  describeHomeRefusal,
  runComposerSubmit,
} from "./ProblemInput";
import {
  AdminWorkspaceView,
  buildAdminAnalyticsChartModel,
  formatAdminLatency,
} from "./AdminWorkspaceView";
import { AuthPageView } from "./AuthPageView";
import { ToastContainer, TopNav, TopNavAccount, useToastStore } from "./TopNav";
import { starterEntries } from "../data/offline-catalog";
import { registerAllSimulations } from "../simulations";
import { __resetHistoryForTest, historyStore } from "../state/history";
import { useAppStore } from "../state/store";
import { useAuthStore } from "../state/auth";

registerAllSimulations();

function syncStoreForSSR() {
  Object.assign(useAppStore.getInitialState(), useAppStore.getState());
  Object.assign(useAuthStore.getInitialState(), useAuthStore.getState());
  Object.assign(useToastStore.getInitialState(), useToastStore.getState());
}

describe("Workspace Composer Refusal, Toast Deduplication & Submit State Machine", () => {
  beforeEach(() => {
    __resetHistoryForTest();
    useAppStore.getState().reset();
    useAuthStore.setState({
      user: null,
      resolved: true,
      busy: false,
      error: null,
    });
    useToastStore.getState().clearToasts();
    syncStoreForSSR();
  });

  afterEach(() => {
    useToastStore.getState().clearToasts();
    useAppStore.getState().reset();
    syncStoreForSSR();
  });

  it("1. Phản hồi đề ngoài phạm vi phát đúng 1 Toast gọn (không render #home-composer-refusal dưới ô nhập), đổi AlgoSim → Axo và giữ nguyên store diagnostics + đề đã nhập", async () => {
    const rawUnsupported = {
      status: "unsupported" as const,
      failure_category: "out_of_scope",
      error_code: "OUT_OF_SCOPE",
      reason_code: "not_geometry",
      refusal_cause: "SOURCE" as const,
      reason: "internal_out_of_scope_trace",
      learner_reason:
        "Đề bài không thuộc phạm vi hình học không gian mà AlgoSim đang hỗ trợ.",
    };
    const prompt = "Cân bằng phương trình Fe + O2 -> Fe3O4";
    useAppStore.getState().setProblemText(prompt);

    await runComposerSubmit({
      canSubmit: true,
      lockRef: { current: false },
      problemText: prompt,
      attachment: null,
      health: { ok: true, hasKey: true, cachedProblems: 6 },
      analyzeFn: async () => rawUnsupported,
    });
    syncStoreForSSR();

    const homeHtml = renderToString(<HomeView />);
    expect(homeHtml).not.toContain('id="home-composer-refusal"');
    expect(homeHtml).not.toContain("composer-refusal-wrap");

    expect(useToastStore.getState().toasts).toHaveLength(1);
    const toastHtml = renderToString(<ToastContainer />);
    expect(toastHtml).toContain("Đề bài chưa được hỗ trợ");
    expect(toastHtml).toContain(
      "Đề bài không thuộc phạm vi hình học không gian mà Axo đang hỗ trợ.",
    );
    expect(toastHtml).toContain("Bạn có thể thử các bài về thiết diện, khoảng cách, góc hoặc thể tích.");
    expect(toastHtml).not.toContain("Không xác định được");
    expect(toastHtml).not.toContain("AlgoSim");
    expect(toastHtml).not.toContain("internal_out_of_scope_trace");

    // Gửi lặp lại cùng lỗi cập nhật đúng 1 Toast, không spam chồng nhiều Toast
    await runComposerSubmit({
      canSubmit: true,
      lockRef: { current: false },
      problemText: prompt,
      attachment: null,
      health: { ok: true, hasKey: true, cachedProblems: 6 },
      analyzeFn: async () => rawUnsupported,
    });
    expect(useToastStore.getState().toasts).toHaveLength(1);

    // Raw diagnostics trong store và văn bản đã nhập phải giữ nguyên 100%
    expect(useAppStore.getState().unsupported).toEqual(rawUnsupported);
    expect(useAppStore.getState().problemText).toBe(prompt);
  });

  it("2. Phản hồi thiếu dữ kiện (MISSING_INFORMATION / SOURCE) có tiêu đề đúng bản chất và hướng dẫn bổ sung dữ kiện trên ô nhập", () => {
    const view = describeHomeRefusal({
      status: "unsupported",
      failure_category: "insufficient_specification",
      error_code: "GIVEN_VALUE_NOT_IN_SOURCE",
      refusal_cause: "SOURCE",
      reason: "missing_height",
      learner_reason: "Đề bài chưa cho đủ kích thước chiều cao để dựng hình duy nhất.",
    });
    expect(view.title).toBe("Đề bài chưa đủ dữ kiện để dựng hình");
    expect(view.body).toBe(
      "Đề bài chưa cho đủ kích thước chiều cao để dựng hình duy nhất.",
    );
    expect(view.hint).toContain("bổ sung dữ kiện");
  });

  it("3. useToastStore.showToast chống hiển thị trùng cho cùng sự kiện nhưng giữ nguyên hai lỗi độc lập", () => {
    useToastStore.getState().showToast({
      tone: "info",
      title: "Chưa thể dựng hình",
      description:
        "Dịch vụ phân tích đề hiện chưa sẵn sàng. Em vẫn có thể mở các mô hình mẫu bên dưới.",
      durationMs: 0,
    });
    useToastStore.getState().showToast({
      tone: "info",
      title: "Chưa thể dựng hình",
      description:
        "Dịch vụ phân tích đề hiện chưa sẵn sàng. Em vẫn có thể mở các mô hình mẫu bên dưới.",
      durationMs: 0,
    });
    expect(useToastStore.getState().toasts).toHaveLength(1);

    // Một lỗi độc lập khác (vd đính kèm tệp PDF) không bị nuốt mất
    useToastStore.getState().showToast({
      tone: "error",
      title: "Chưa hỗ trợ tệp PDF",
      description: "Vui lòng chọn ảnh PNG, JPEG, WEBP hoặc tệp DOCX.",
      durationMs: 0,
    });
    expect(useToastStore.getState().toasts).toHaveLength(2);
  });

  it("4. Máy trạng thái IDLE → SUBMITTING → ERROR / UNSUPPORTED / SUCCESS + RETRY: chặn nhấn nhiều lần liên tiếp và giữ nguyên đề bài khi lỗi mạng", async () => {
    const lockRef = { current: false };
    let resolveAnalyze!: (val: any) => void;
    const analyzeSpy = vi.fn(
      () =>
        new Promise((resolve) => {
          resolveAnalyze = resolve;
        }),
    );

    useAppStore.getState().setProblemText("Cho hình chóp S.ABCD có SA vuông góc đáy.");

    // Nhấn nút liên tiếp 3 lần khi request đầu đang bay
    const p1 = runComposerSubmit({
      canSubmit: true,
      lockRef,
      problemText: useAppStore.getState().problemText,
      attachment: null,
      health: { ok: true, hasKey: false, cachedProblems: 0 },
      analyzeFn: analyzeSpy as any,
    });
    const p2 = runComposerSubmit({
      canSubmit: true,
      lockRef,
      problemText: useAppStore.getState().problemText,
      attachment: null,
      health: { ok: true, hasKey: false, cachedProblems: 0 },
      analyzeFn: analyzeSpy as any,
    });
    const p3 = runComposerSubmit({
      canSubmit: true,
      lockRef,
      problemText: useAppStore.getState().problemText,
      attachment: null,
      health: { ok: true, hasKey: false, cachedProblems: 0 },
      analyzeFn: analyzeSpy as any,
    });

    expect(useAppStore.getState().analyzing).toBe(true);
    expect(analyzeSpy).toHaveBeenCalledTimes(1);

    // Kết thúc bằng UNSUPPORTED -> phát đúng 1 Toast từ chối gọn (#composer-refusal), giữ nguyên problemText
    resolveAnalyze({
      status: "unsupported",
      failure_category: "capability_gap",
      error_code: "UNSUPPORTED",
      reason: "Chưa hỗ trợ phép dựng này.",
    });
    await Promise.all([p1, p2, p3]);

    expect(useAppStore.getState().analyzing).toBe(false);
    expect(useAppStore.getState().unsupported?.failure_category).toBe("capability_gap");
    expect(useToastStore.getState().toasts).toHaveLength(1);
    expect(useToastStore.getState().toasts[0]?.id).toBe("composer-refusal");
    expect(useToastStore.getState().toasts[0]?.title).toBe("Axo chưa hỗ trợ phép dựng này");

    // Tiếp theo thử gửi lại gặp lỗi mạng -> theo quyết định Task 1 §6.2: chỉ hiện 1 Toast góc màn hình, KHÔNG tạo #home-composer-error hay nút Thử lại dưới ô nhập
    const failSpy = vi.fn().mockRejectedValue(
      new Error("Không kết nối được máy chủ phân tích."),
    );
    await runComposerSubmit({
      canSubmit: true,
      lockRef,
      problemText: useAppStore.getState().problemText,
      attachment: null,
      health: null,
      analyzeFn: failSpy as any,
    });
    await runComposerSubmit({
      canSubmit: true,
      lockRef,
      problemText: useAppStore.getState().problemText,
      attachment: null,
      health: null,
      analyzeFn: failSpy as any,
    });

    expect(useAppStore.getState().problemText).toBe(
      "Cho hình chóp S.ABCD có SA vuông góc đáy.",
    );
    expect(useAppStore.getState().unsupported).toBeNull();
    expect(useToastStore.getState().toasts).toHaveLength(1);
    expect(useToastStore.getState().toasts[0]?.title).toBe("Không kết nối được máy chủ");

    // Một lỗi độc lập khác xảy ra đồng thời không bị gộp nhầm hoặc ghi đè (§6.3)
    const aiDownSpy = vi.fn().mockRejectedValue(
      new Error("Dịch vụ phân tích đề chưa cấu hình khóa AI (503)."),
    );
    await runComposerSubmit({
      canSubmit: true,
      lockRef,
      problemText: useAppStore.getState().problemText,
      attachment: null,
      health: { ok: true, hasKey: false, cachedProblems: 0 },
      analyzeFn: aiDownSpy as any,
    });
    expect(useToastStore.getState().toasts).toHaveLength(2);
    expect(useToastStore.getState().toasts[1]?.title).toBe(
      "Dịch vụ phân tích đề hiện chưa sẵn sàng",
    );

    syncStoreForSSR();
    const errHtml = renderToString(<ProblemInput />);
    expect(errHtml).not.toContain('id="home-composer-error"');
    expect(errHtml).not.toContain('id="btn-composer-retry"');
    expect(errHtml).not.toContain("docker compose");

    // RETRY thành công -> mở đúng Workspace, xóa lỗi, chỉ ghi 1 phiên lịch sử
    const sample = starterEntries()[0]!;
    const okSpy = vi.fn().mockResolvedValue(sample.envelope);
    await runComposerSubmit({
      canSubmit: true,
      lockRef,
      problemText: useAppStore.getState().problemText,
      attachment: null,
      health: { ok: true, hasKey: true, cachedProblems: 1 },
      analyzeFn: okSpy as any,
    });

    expect(useAppStore.getState().view).toBe("workspace");
    expect(useAppStore.getState().analysisError).toBeNull();
    expect(historyStore.list()).toHaveLength(1);
  });

});

describe("Admin Workspace Overview, RBAC, Analytics & Sidebar Brand Controls", () => {
  beforeEach(() => {
    useAppStore.getState().reset();
    useAuthStore.setState({
      user: null,
      resolved: true,
      busy: false,
      error: null,
    });
    syncStoreForSSR();
  });

  afterEach(() => {
    vi.restoreAllMocks();
    useAuthStore.setState({ user: null });
    syncStoreForSSR();
  });


  it("7. AdminWorkspaceView chặn khách/học sinh truy cập shell quản trị, hiển thị trung thực 'Chưa đo' cho token và có nút xuất CSV ở Tài khoản & Nhật ký", () => {
    // Khách không thấy #admin-shell
    const guestAdminHtml = renderToString(<AdminWorkspaceView />);
    expect(guestAdminHtml).toContain('id="view-admin-denied"');
    expect(guestAdminHtml).not.toContain('id="admin-shell"');

    // Học sinh không thấy #admin-shell
    useAuthStore.setState({
      user: {
        id: 2,
        email: "hs@truong.edu.vn",
        displayName: "Học sinh",
        role: "student",
        mustChangePassword: false,
      },
      resolved: true,
    });
    syncStoreForSSR();
    const stuAdminHtml = renderToString(<AdminWorkspaceView />);
    expect(stuAdminHtml).toContain('id="view-admin-denied"');
    expect(stuAdminHtml).not.toContain('id="admin-shell"');

    // Quản trị viên thấy đầy đủ 4 phân hệ, trung thực "Chưa đo" và có nút xuất CSV thật
    useAuthStore.setState({
      user: {
        id: 1,
        email: "admin@axo.edu.vn",
        displayName: "Quản trị viên",
        role: "admin",
        mustChangePassword: false,
      },
      resolved: true,
    });
    syncStoreForSSR();

    const emptyLoadedOverview = {
      dbConnected: true,
      analysesToday: 0,
      totalAnalyses: 0,
      succeededRequests: 0,
      analyses7d: 0,
    };
    const overviewHtml = renderToString(
      <AdminWorkspaceView
        initialTab="overview"
        initialUsersFixture={[]}
        initialOverviewFixture={emptyLoadedOverview}
      />,
    );
    expect(overviewHtml).toContain('id="admin-shell"');
    expect(overviewHtml).toContain("Trạng thái hệ thống");
    expect(overviewHtml).toContain("0/0 yêu cầu");
    expect(overviewHtml).not.toContain("0 tok");
    expect(overviewHtml).not.toContain("Ngân sách tháng (VND)");
    expect(overviewHtml).not.toContain("3.000.000");
    expect(overviewHtml).toContain('aria-hidden="true"');

    const analyticsHtml = renderToString(
      <AdminWorkspaceView
        initialTab="analytics"
        initialUsersFixture={[]}
        initialOverviewFixture={emptyLoadedOverview}
      />,
    );
    expect(analyticsHtml).toContain("Chưa có dữ liệu");
    expect(analyticsHtml).toContain("Chưa có hoạt động phân tích trong 7 ngày qua.");
    expect(analyticsHtml).not.toContain("0%");
    expect(analyticsHtml).not.toContain("Chi phí (VND)");
    expect(analyticsHtml).not.toContain("Ngân sách &amp; chi phí (VND)");

    const accountsHtml = renderToString(<AdminWorkspaceView initialTab="accounts" />);
    expect(accountsHtml).toContain('id="btn-admin-export-users"');
    expect(accountsHtml).toContain("Xuất CSV");
    expect(accountsHtml).toContain('class="sort-arrow"');
    expect(accountsHtml).toContain('aria-sort=');
    expect(accountsHtml).not.toContain('id="admin-page-nav-group"');
    expect(accountsHtml).not.toContain('id="btn-page-prev"');
    expect(accountsHtml).not.toContain('id="btn-page-next"');

    const auditHtml = renderToString(<AdminWorkspaceView initialTab="audit" />);
    expect(auditHtml).toContain('id="btn-admin-export-audit"');
    expect(auditHtml).toContain("Xuất nhật ký CSV");
    expect(auditHtml).toContain('id="admin-audit-meta-row"');
    expect(auditHtml).toContain('class="sort-arrow"');

    // Header sản phẩm trên desktop hiển thị đầy đủ [Avatar] [Tên người dùng] [Chevron], không hardcode .is-compact-account
    useAuthStore.setState({
      user: {
        id: 3,
        email: "hocsinh@axo.edu.vn",
        displayName: "Trần Minh Khoa",
        role: "student",
        mustChangePassword: false,
      },
      resolved: true,
    });
    syncStoreForSSR();
    const desktopHeaderHtml = renderToString(<TopNavAccount initialOpen={false} />);
    expect(desktopHeaderHtml).not.toContain("is-compact-account");
    expect(desktopHeaderHtml).toContain("user-avatar-dot");
    expect(desktopHeaderHtml).toContain("user-name-txt");
    expect(desktopHeaderHtml).toContain("Trần Minh Khoa");
    expect(desktopHeaderHtml).toContain("user-caret-svg");

    // Auth forms sử dụng placeholder trung tính, không dùng tên người giả định
    const loginViewHtml = renderToString(<AuthPageView mode="login" />);
    expect(loginViewHtml).toContain('placeholder="Nhập email hoặc tên đăng nhập"');
    expect(loginViewHtml).toContain('placeholder="Nhập mật khẩu"');
    expect(loginViewHtml).not.toContain("ten@truong.edu.vn");

    const regViewHtml = renderToString(<AuthPageView mode="register" />);
    expect(regViewHtml).toContain('placeholder="Nhập tên của bạn"');
    expect(regViewHtml).toContain('placeholder="Nhập địa chỉ email"');
    expect(regViewHtml).toContain('placeholder="Tạo mật khẩu"');
    expect(regViewHtml).toContain('placeholder="Nhập lại mật khẩu"');
    expect(regViewHtml).not.toContain("Nguyễn Minh Anh");
  });


  it("16. Reference Restoration — Admin Tổng quan giữ lưới 6 thẻ & Thống kê khôi phục đúng 3 KPI + biểu đồ cột ghép + bảng chi tiết V2.7 dưới biểu đồ", () => {
    useAuthStore.setState({
      user: {
        id: 1,
        email: "admin@axo.edu.vn",
        displayName: "Quản trị viên",
        role: "admin",
        mustChangePassword: false,
      },
      resolved: true,
    });
    syncStoreForSSR();

    // 1. Trạng thái rỗng đã tải thật từ máy chủ (0 lượt phân tích): Overview 4 KPI cards gọn gàng, Analytics 4 KPI cards gồm Token tiêu thụ (7 ngày)
    const emptyLoadedFixture = {
      dbConnected: true,
      analysesToday: 0,
      totalAnalyses: 0,
      succeededRequests: 0,
      analyses7d: 0,
    };
    const emptyOverviewHtml = renderToString(
      <AdminWorkspaceView
        initialTab="overview"
        initialUsersFixture={[]}
        initialOverviewFixture={emptyLoadedFixture}
      />,
    );
    expect((emptyOverviewHtml.match(/class="admin-kpi-card"/g) ?? []).length).toBe(4);
    expect(emptyOverviewHtml).toContain('id="admin-overview-kpi-grid"');
    expect(emptyOverviewHtml).toContain('id="btn-admin-account-menu"');
    expect(emptyOverviewHtml).toContain("0/0 yêu cầu");
    expect(emptyOverviewHtml).toContain("Trạng thái hệ thống");
    expect(emptyOverviewHtml).not.toContain("Ngân sách tháng (VND)");
    expect(emptyOverviewHtml).not.toContain("req/phút");

    const emptyAnalyticsHtml = renderToString(
      <AdminWorkspaceView
        initialTab="analytics"
        initialUsersFixture={[]}
        initialOverviewFixture={emptyLoadedFixture}
      />,
    );
    expect(emptyAnalyticsHtml).not.toContain('id="admin-analytics-config-strip"');
    expect(emptyAnalyticsHtml).not.toContain("Model cấu hình");
    expect(emptyAnalyticsHtml).not.toContain("Hạn mức vai trò");
    expect(emptyAnalyticsHtml).toContain('id="admin-analytics-kpi-grid"');
    expect((emptyAnalyticsHtml.match(/class="admin-kpi-card"/g) ?? []).length).toBe(4);
    expect(emptyAnalyticsHtml).toContain("Tổng yêu cầu (7 ngày)");
    expect(emptyAnalyticsHtml).toContain("Tỷ lệ xử lý thành công");
    expect(emptyAnalyticsHtml).toContain("Thời gian phản hồi TB");
    expect(emptyAnalyticsHtml).toContain("Token tiêu thụ (7 ngày)");
    expect((emptyAnalyticsHtml.match(/Chưa có dữ liệu/g) ?? []).length).toBe(1);
    expect(emptyAnalyticsHtml).not.toContain("Kiểm chứng tất định");
    expect(emptyAnalyticsHtml).not.toContain("Usage metadata");
    expect(emptyAnalyticsHtml).not.toContain("usage metadata");
    expect(emptyAnalyticsHtml).not.toContain("model configured");
    expect(emptyAnalyticsHtml).not.toContain("response latency");
    expect(emptyAnalyticsHtml).not.toContain("0/0");
    expect(emptyAnalyticsHtml).not.toContain("0%");
    expect(emptyAnalyticsHtml).not.toContain("Dựng hình hợp lệ");
    expect(emptyAnalyticsHtml).not.toContain("#0075DE");
    expect(emptyAnalyticsHtml).not.toContain("#C85A32");
    expect(emptyAnalyticsHtml).not.toContain('id="admin-analytics-table"');
    expect(emptyAnalyticsHtml).toContain('id="admin-analytics-chart-frame"');
    expect(
      (emptyAnalyticsHtml.match(/Chưa có hoạt động phân tích trong 7 ngày qua\./g) ?? []).length,
    ).toBe(1);

    // 2. Trạng thái có dữ liệu telemetry qua test fixture cô lập (không sửa DB trình diễn)
    const populatedAnalyticsHtml = renderToString(
      <AdminWorkspaceView
        initialTab="analytics"
        initialOverviewFixture={{
          configuredModelId: "gemini-2.5-flash",
          aiServiceConfigured: true,
          totalAnalyses: 48,
          analysesToday: 7,
          analyses7d: 42,
          succeededRequests: 43,
          succeeded7d: 38,
          refused7d: 3,
          failed7d: 1,
          cached7d: 6,
          avgLatencyMs: 1250,
          avgLatency7dMs: 825,
          tokensMeasured: true,
          inputTokens7d: 39800,
          outputTokens7d: 18900,
          thoughtsTokens7d: 5500,
          totalTokens7d: 64200,
          dailyBreakdown: [
            {
              dateIso: "2026-10-30",
              dateLabel: "30/10/2026",
              totalRequests: 18,
              succeededRequests: 17,
              refusedRequests: 1,
              failedRequests: 0,
              avgLatencyMs: 790,
              tokensMeasured: true,
              inputTokens: 16400,
              outputTokens: 7800,
              thoughtsTokens: 2200,
              totalTokens: 26400,
            },
            {
              dateIso: "2026-10-29",
              dateLabel: "29/10/2026",
              totalRequests: 24,
              succeededRequests: 21,
              refusedRequests: 2,
              failedRequests: 1,
              avgLatencyMs: 851,
              tokensMeasured: true,
              inputTokens: 23400,
              outputTokens: 11100,
              thoughtsTokens: 3300,
              totalTokens: 37800,
            },
          ],
          roleQuotaSummary: {
            student: { count: 1, usedToday: 3, dailyLimitDefault: 15 },
            teacher: { count: 1, usedToday: 4, dailyLimitDefault: 80 },
            admin: { count: 1, usedToday: 0, dailyLimitDefault: 500 },
          },
        }}
      />,
    );
    expect(populatedAnalyticsHtml).not.toContain('id="admin-analytics-config-strip"');
    expect(populatedAnalyticsHtml).not.toContain("gemini-2.5-flash");
    expect((populatedAnalyticsHtml.match(/class="admin-kpi-card"/g) ?? []).length).toBe(4);
    expect(populatedAnalyticsHtml).not.toContain("Kiểm chứng tất định");
    expect(populatedAnalyticsHtml).toContain(">42</div>");
    expect(populatedAnalyticsHtml).toContain("6 lượt phục vụ từ bộ nhớ đệm");
    expect(populatedAnalyticsHtml).toContain(">90,5%</div>");
    expect(populatedAnalyticsHtml).toContain(">825 ms</div>");
    expect(populatedAnalyticsHtml).toContain("64.200 tokens");
    expect(populatedAnalyticsHtml).not.toContain("(38/42)");
    expect(populatedAnalyticsHtml).not.toContain('id="admin-analytics-failed-note"');
    expect(populatedAnalyticsHtml).not.toContain("Chi phí (VND)");
    expect(populatedAnalyticsHtml).toContain(
      "Biểu đồ yêu cầu phân tích theo ngày (7 ngày qua)",
    );
    expect(populatedAnalyticsHtml).toContain('id="admin-analytics-bar-chart"');
    expect(populatedAnalyticsHtml).toContain("Xử lý thành công");
    expect(populatedAnalyticsHtml).toContain("Từ chối an toàn");
    expect(populatedAnalyticsHtml).toContain("Lỗi xử lý");
    expect(populatedAnalyticsHtml).toContain('class="admin-chart-bar is-failed"');
    expect(populatedAnalyticsHtml).not.toContain("#0075DE");
    expect(populatedAnalyticsHtml).not.toContain("#C85A32");
    expect(populatedAnalyticsHtml).not.toContain("Dựng hình hợp lệ");
    // Bảng chi tiết nằm dưới biểu đồ 3 cột, hiển thị token & tách riêng lỗi xử lý khỏi từ chối
    expect(populatedAnalyticsHtml).toContain('id="admin-analytics-table"');
    expect(populatedAnalyticsHtml.indexOf('id="admin-analytics-bar-chart"')).toBeLessThan(
      populatedAnalyticsHtml.indexOf('id="admin-analytics-table"'),
    );
    expect(populatedAnalyticsHtml).toContain("Token tiêu thụ");
    expect(populatedAnalyticsHtml).toContain("37.800 tokens");
    expect(populatedAnalyticsHtml).toContain("21 thành công · 2 từ chối · 1 lỗi xử lý");
    expect(
      populatedAnalyticsHtml,
    ).toContain("29/10/2026: Tổng 24 yêu cầu, 21 xử lý thành công, 2 từ chối an toàn, 1 lỗi xử lý");
    expect(populatedAnalyticsHtml).not.toContain("Chưa có hoạt động phân tích trong 7 ngày qua.");
  });

  it("17. buildAdminAnalyticsChartModel & formatAdminLatency — trục Y bắt đầu từ 0, sắp xếp 7 ngày tăng dần và tính đủ 3 chuỗi thành công/từ chối/lỗi xử lý", () => {
    expect(formatAdminLatency(null)).toBeNull();
    expect(formatAdminLatency(825)).toBe("825 ms");
    expect(formatAdminLatency(1250)).toBe("1,25 giây");

    const emptyModel = buildAdminAnalyticsChartModel([], 0);
    expect(emptyModel.hasActivity).toBe(false);
    expect(emptyModel.yTicks[emptyModel.yTicks.length - 1]).toBe(0);

    const activeModel = buildAdminAnalyticsChartModel(
      [
        {
          dateIso: "2026-10-30",
          dateLabel: "30/10/2026",
          totalRequests: 18,
          succeededRequests: 17,
          refusedRequests: 1,
          failedRequests: 0,
          avgLatencyMs: 790,
          tokensMeasured: true,
          inputTokens: 16400,
          outputTokens: 7800,
          thoughtsTokens: 2200,
          totalTokens: 26400,
        },
        {
          dateIso: "2026-10-29",
          dateLabel: "29/10/2026",
          totalRequests: 24,
          succeededRequests: 21,
          refusedRequests: 2,
          failedRequests: 1,
          avgLatencyMs: 851,
          tokensMeasured: true,
          inputTokens: 23400,
          outputTokens: 11100,
          thoughtsTokens: 3300,
          totalTokens: 37800,
        },
      ],
      42,
    );
    expect(activeModel.hasActivity).toBe(true);
    expect(activeModel.days).toHaveLength(7);
    expect(activeModel.days[0].dateIso).toBe("2026-10-24");
    expect(activeModel.days[5].dateIso).toBe("2026-10-29");
    expect(activeModel.days[6].dateIso).toBe("2026-10-30");
    // Trục số bắt đầu từ 0 và maxTick >= 21
    expect(activeModel.yTicks[activeModel.yTicks.length - 1]).toBe(0);
    expect(activeModel.maxTick).toBeGreaterThanOrEqual(21);
    // Không gộp failedRequests (1) vào refusedRequests (2) và có chiều cao cột riêng
    expect(activeModel.days[5].refusedRequests).toBe(2);
    expect(activeModel.days[5].failedRequests).toBe(1);
    expect(activeModel.days[5].totalRequests).toBe(24);
    expect(activeModel.days[5].refusedHeightPct).toBeCloseTo((2 / activeModel.maxTick) * 100, 1);
    expect(activeModel.days[5].failedHeightPct).toBeCloseTo((1 / activeModel.maxTick) * 100, 1);
    expect(activeModel.days[6].failedHeightPct).toBe(0);
  });

  it("18. Admin Sidebar Brand Visual Parity — khớp viewBox 0 0 547 547, 24x24, khoảng đệm 12px 10px, typography 15px/10.8px, nút thu gọn 34x34 và không ảnh hưởng Header Public/Workspace", () => {
    useAuthStore.setState({
      user: {
        id: 1,
        email: "admin@axo.edu.vn",
        displayName: "Quản trị viên",
        role: "admin",
        mustChangePassword: false,
      },
      resolved: true,
    });
    syncStoreForSSR();

    const adminHtml = renderToString(<AdminWorkspaceView />);
    const sbBrandMatch = adminHtml.match(
      /<button[^>]*id="btn-admin-sb-brand"[^>]*>([\s\S]*?)<\/button>/,
    );
    expect(sbBrandMatch).not.toBeNull();
    const sbBrandInner = sbBrandMatch![1];

    // SVG trong Sidebar Admin dùng viewBox="0 0 547 547" của HTML V2.7 và không gắn .axo-logo-svg của Header
    expect(sbBrandInner).toContain('viewBox="0 0 547 547"');
    expect(sbBrandInner).toContain('role="img"');
    expect(sbBrandInner).toContain('aria-label="Axo logo"');
    expect(sbBrandInner).not.toContain("axo-logo-svg");
    expect(sbBrandInner).toContain('<span class="admin-sb-brand-title">Axo</span>');
    expect(sbBrandInner).toContain('<span class="admin-sb-brand-sub">Quản trị</span>');
    expect(sbBrandInner).toContain('id="admin-sb-brand-tooltip"');
    expect(sbBrandInner).toContain("Mở rộng thanh bên");

    // Nút thu gọn Sidebar có aria-expanded="true" khi đang mở rộng
    expect(adminHtml).toMatch(/id="btn-admin-sidebar-collapse"[^>]*aria-expanded="true"/);

    // Header Public giữ nguyên .axo-logo-svg viewBox="16 56 516 434"
    const appHtml = renderToString(<TopNav />);
    expect(appHtml).toContain('class="axo-logo-svg"');
    expect(appHtml).toContain('viewBox="16 56 516 434"');

    // Kiểm tra hợp đồng CSS gốc của Admin Sidebar Brand theo HTML V2.7
    const css = readFileSync(new URL("../styles/global.css", import.meta.url), "utf8");
    expect(css).not.toContain(".admin-sidebar .axo-logo-svg");
    expect(css).toMatch(/\.admin-sidebar\s*\{[^}]*width:\s*236px;[^}]*padding:\s*12px 10px;/s);
    expect(css).toMatch(
      /\.admin-sb-brand\s*\{[^}]*display:\s*inline-flex;[^}]*gap:\s*9px;[^}]*padding:\s*4px 6px;/s,
    );
    expect(css).toMatch(/\.sb-logo-default\s*\{[^}]*width:\s*24px;[^}]*height:\s*24px;/s);
    expect(css).toMatch(/\.sb-logo-default svg\s*\{[^}]*width:\s*24px;[^}]*height:\s*24px;/s);
    expect(css).toMatch(/\.admin-sb-brand-text\s*\{[^}]*line-height:\s*1\.15;/s);
    expect(css).toMatch(
      /\.admin-sb-brand-title\s*\{[^}]*font-size:\s*15px;[^}]*font-weight:\s*700;/s,
    );
    expect(css).toMatch(
      /\.admin-sb-brand-sub\s*\{[^}]*font-size:\s*10\.8px;[^}]*font-weight:\s*500;/s,
    );
    expect(css).toMatch(/\.btn-sb-collapse\s*\{[^}]*width:\s*34px;[^}]*height:\s*34px;/s);
    expect(css).toMatch(/\.btn-sb-collapse svg\s*\{[^}]*width:\s*18px;[^}]*height:\s*18px;/s);
  });
});
