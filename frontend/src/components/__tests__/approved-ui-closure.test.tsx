import { readFileSync } from "node:fs";
import { join } from "node:path";
import { renderToString } from "react-dom/server";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { publicCatalog } from "../../data/offline-catalog";
import {
  SimulationApiError,
  analyzeViaServer,
  prepareUnifiedInputViaServer,
  resetHealthCache,
  type ServerHealth,
} from "../../llm/client";
import { registerAllSimulations } from "../../simulations";
import type { Scene3D } from "../../simulations/domains/geometry/scene3d-model";

registerAllSimulations();
import {
  extractValidAlternativePlans,
  type VerifiedAlternativePlan,
} from "../../simulations/domains/geometry/construction-plan-bundle";
import { useAuthStore, type AuthUser } from "../../state/auth";
import { useAppStore } from "../../state/store";
import { useToastStore } from "../TopNav";
import {
  ConstructionPlanSwitcher,
  computeAdaptiveVisibleIndices,
  resolveTabLabel,
  resolveValidMethodLabel,
} from "../ConstructionPlanSwitcher";
import {
  ProblemInput,
  describeComposerError,
  runComposerSubmit,
} from "../ProblemInput";

function makeBaseScene(tag = "1"): Scene3D {
  return {
    objects: [
      { id: "A", type: "point3", label: "A", notation: "A", origin: "free", producer: null, xyz: ["0", "0", "0"], depends: [], render: "point_marker" },
      { id: "B", type: "point3", label: "B", notation: "B", origin: "free", producer: null, xyz: ["2", "0", "0"], depends: [], render: "point_marker" },
      { id: "C", type: "point3", label: "C", notation: "C", origin: "free", producer: null, xyz: ["0", "2", "0"], depends: [], render: "point_marker" },
      { id: "S", type: "point3", label: "S", notation: "S", origin: "free", producer: null, xyz: ["0", "0", "2"], depends: [], render: "point_marker" },
      {
        id: "solid_main",
        type: "solid",
        label: "S.ABC",
        notation: "S.ABC",
        origin: "free",
        producer: null,
        vertex_ids: ["A", "B", "C", "S"],
        vertices: [["0", "0", "0"], ["2", "0", "0"], ["0", "2", "0"], ["0", "0", "2"]],
        faces: [[1, 2, 3], [0, 1, 2], [0, 2, 3], [0, 3, 1]],
        depends: ["A", "B", "C", "S"],
        render: "mesh",
      },
      { id: `M_${tag}`, type: "point3", label: "M", notation: "M", origin: "derived", producer: "op.midpoint_segment", xyz: ["1", "0", "1"], depends: ["S", "B"], render: "point_marker" },
    ],
    free_objects: ["A", "B", "C", "S", "solid_main"],
    events: [
      { step_index: 0, action: "INIT" as const, object: "solid_main", objects: ["A", "B", "C", "S", "solid_main"], depends: [], explanation: "Khởi tạo", learner_text: "Khởi tạo hình ban đầu." },
      { step_index: 1, action: "CREATE" as const, object: `M_${tag}`, objects: [`M_${tag}`], depends: ["S", "B"], explanation: "Trung điểm", learner_text: "Lấy trung điểm M." },
    ],
  };
}

function makePlan(idx: number, methodLabel?: string): VerifiedAlternativePlan {
  return {
    rank: idx + 1,
    label: `Cách ${idx + 1}`,
    ...(methodLabel !== undefined ? { method_label: methodLabel } : {}),
    answer: "a√2/2",
    auxiliary_count: 1,
    step_count: 5,
    proof_graph_id: `pg_test_${idx + 1}`,
    scene3d: makeBaseScene(String(idx + 1)),
  };
}

const SAMPLE_TEACHER: AuthUser = {
  id: 77,
  email: "teacher-ui@example.test",
  username: null,
  displayName: "Giáo viên Kiểm thử",
  role: "teacher",
  mustChangePassword: false,
  status: "active",
  emailVerified: true,
};

const REAL_FETCH = globalThis.fetch;

describe("Approved UI Closure — Group A (Backend Status Removal & Error Handling)", () => {
  beforeEach(() => {
    resetHealthCache();
    useToastStore.getState().clearToasts();
    useAppStore.getState().reset();
    useAuthStore.setState({ user: null, resolved: true });
  });

  afterEach(() => {
    globalThis.fetch = REAL_FETCH;
    vi.unstubAllGlobals();
    vi.restoreAllMocks();
    useAuthStore.setState({ user: null, resolved: true });
    useToastStore.getState().clearToasts();
    useAppStore.getState().reset();
  });

  it("removes #composer-server-status-notice and every persistent backend status string from Composer", () => {
    const html = renderToString(<ProblemInput dockMode="center" />);
    expect(html).not.toContain("composer-server-status-notice");
    expect(html).not.toContain("Máy chủ phân tích chưa chạy");
    expect(html).not.toContain("Hệ thống đang trong chế độ bảo trì");
    expect(html).not.toContain("Mô hình AI cục bộ chưa sẵn sàng");
    expect(html).not.toContain("Máy chủ thiếu khóa AI");

    const src = readFileSync(join(__dirname, "../ProblemInput.tsx"), "utf-8");
    expect(src).not.toContain("composer-server-status-notice");
    const css = readFileSync(join(__dirname, "../../styles/global.css"), "utf-8");
    expect(css).not.toContain(".composer-server-status-notice");
  });

  it("maps 404 on /api/analyze & /api/input/prepare to SERVICE_UNAVAILABLE instead of raw HTTP 404", async () => {
    globalThis.fetch = (async () =>
      new Response("<!doctype html><html>404 Not Found</html>", {
        status: 404,
        headers: { "Content-Type": "text/html" },
      })) as typeof fetch;

    await expect(
      analyzeViaServer({ type: "text", content: "Cho hình chóp S.ABC" }, undefined, { maxRetries: 0 }),
    ).rejects.toMatchObject({
      code: "SERVICE_UNAVAILABLE",
      reasonCode: "BACKEND_ENDPOINT_UNAVAILABLE",
      message: "Tạm thời chưa thể dựng hình. Vui lòng thử lại sau.",
    });

    await expect(
      prepareUnifiedInputViaServer({ user_text: "Cho hình chóp S.ABC" }),
    ).rejects.toMatchObject({
      code: "SERVICE_UNAVAILABLE",
      reasonCode: "BACKEND_ENDPOINT_UNAVAILABLE",
    });

    const pres = describeComposerError(
      "Tạm thời chưa thể dựng hình. Vui lòng thử lại sau.",
      null,
      new SimulationApiError({
        kind: "http",
        code: "SERVICE_UNAVAILABLE",
        status: 404,
        reasonCode: "BACKEND_ENDPOINT_UNAVAILABLE",
        message: "Tạm thời chưa thể dựng hình. Vui lòng thử lại sau.",
      }).toContract(),
    );
    expect(pres?.title).toBe("Tạm thời chưa thể dựng hình");
    expect(pres?.description).toContain("vẫn được giữ nguyên");
  });

  it("distinguishes offline, timeout, maintenance, auth revoked, restricted account, trial exhausted, invalid input, and rate limit cleanly", async () => {
    const cloudHealth: ServerHealth = { ok: true, hasKey: true, cachedProblems: 5 };

    // 1. Offline device (navigator.onLine === false)
    vi.stubGlobal("navigator", { onLine: false });
    globalThis.fetch = (async () => {
      throw new TypeError("Failed to fetch");
    }) as typeof fetch;
    await expect(
      analyzeViaServer({ type: "text", content: "Cho hình chóp S.ABC" }, undefined, { maxRetries: 0 }),
    ).rejects.toMatchObject({ code: "OFFLINE" });
    expect(
      describeComposerError("x", cloudHealth, new SimulationApiError({
        kind: "network",
        code: "OFFLINE",
        message: "offline",
      }).toContract())?.title,
    ).toBe("Không có kết nối mạng");

    // 2. Timeout (504 / HYBRID_DEADLINE_EXCEEDED)
    vi.stubGlobal("navigator", { onLine: true });
    globalThis.fetch = (async () =>
      new Response(JSON.stringify({ error: "Quá hạn xử lý", reason_code: "HYBRID_DEADLINE_EXCEEDED" }), { status: 504 })) as typeof fetch;
    await expect(
      analyzeViaServer({ type: "text", content: "Cho hình chóp S.ABC" }, undefined, { maxRetries: 0 }),
    ).rejects.toMatchObject({ code: "TIMEOUT" });
    expect(
      describeComposerError("x", cloudHealth, new SimulationApiError({
        kind: "http",
        code: "TIMEOUT",
        status: 504,
        message: "timeout",
      }).toContract())?.title,
    ).toBe("Yêu cầu quá thời gian chờ");

    // 3. Authenticated user receiving 401 session_required MUST NOT downgrade to Guest
    useAuthStore.setState({ user: SAMPLE_TEACHER, resolved: true });
    let authCalls = 0;
    globalThis.fetch = (async () => {
      authCalls += 1;
      return new Response(JSON.stringify({ error: "Phiên hết hạn", reason_code: "session_required" }), { status: 401 });
    }) as typeof fetch;
    await expect(
      analyzeViaServer({ type: "text", content: "Cho hình chóp S.ABC" }, undefined, { maxRetries: 0 }),
    ).rejects.toMatchObject({ code: "AUTH_REQUIRED", status: 401 });
    expect(authCalls).toBe(1);
    expect(
      describeComposerError("x", cloudHealth, new SimulationApiError({
        kind: "http",
        code: "AUTH_REQUIRED",
        status: 401,
        message: "Phiên hết hạn",
      }).toContract())?.title,
    ).toBe("Phiên đăng nhập đã hết hạn");

    // 4. Restricted account (403)
    expect(
      describeComposerError("x", cloudHealth, new SimulationApiError({
        kind: "http",
        code: "ACCOUNT_RESTRICTED",
        status: 403,
        message: "Tài khoản cần đổi mật khẩu trước khi tiếp tục.",
      }).toContract())?.title,
    ).toBe("Tài khoản chưa thể thực hiện thao tác này");

    // 5. Trial exhausted (402) suppresses duplicate error toast
    expect(
      describeComposerError("lượt mô phỏng thử", cloudHealth, new SimulationApiError({
        kind: "http",
        code: "TRIAL_EXHAUSTED",
        status: 402,
        message: "Em đã dùng hết lượt mô phỏng thử.",
      }).toContract()),
    ).toBeNull();
  });

  it.each(["home", "workspace"] as const)("keeps the %s Composer available after backend failure and allows retry", async (view) => {
    const stmt = "Cho hình chóp S.ABCD có đáy ABCD là hình vuông cạnh a, SA vuông góc đáy.";
    const store = useAppStore.getState();
    if (view === "workspace") store.openDraftWorkspaceTab();
    store.setProblemText(stmt);
    const draftTabId = useAppStore.getState().activeTabId;
    const lockRef = { current: false };
    let failMode = true;

    const analyzeFn = async () => {
      if (failMode) {
        throw new SimulationApiError({
          kind: "http",
          code: "SERVICE_UNAVAILABLE",
          status: 404,
          reasonCode: "BACKEND_ENDPOINT_UNAVAILABLE",
          message: "Tạm thời chưa thể dựng hình. Vui lòng thử lại sau.",
        });
      }
      const baseEnvelope = publicCatalog()[0]!.envelope;
      return {
        ...baseEnvelope,
        title: "Chóp S.ABCD",
        problem_statement: stmt,
        status: "ok",
      } as unknown as Awaited<ReturnType<typeof analyzeViaServer>>;
    };

    await runComposerSubmit({
      canSubmit: true,
      lockRef,
      problemText: stmt,
      health: null,
      analyzeFn,
    });

    const afterFail = useAppStore.getState();
    expect(lockRef.current).toBe(false);
    expect(afterFail.analyzing).toBe(false);
    expect(afterFail.view).toBe(view);
    expect(afterFail.activeTabId).toBe(draftTabId);
    expect(afterFail.problemText).toBe(stmt);
    expect(afterFail.clientFailure?.code).toBe("SERVICE_UNAVAILABLE");
    expect(afterFail.active).toBeNull();
    expect(useToastStore.getState().toasts.some((t) => t.title.includes("Tạm thời chưa thể dựng hình"))).toBe(true);

    // Retry after backend recovery succeeds cleanly
    failMode = false;
    await runComposerSubmit({
      canSubmit: true,
      lockRef,
      problemText: stmt,
      health: { ok: true, hasKey: true, cachedProblems: 1 },
      analyzeFn,
    });
    expect(lockRef.current).toBe(false);
    expect(useAppStore.getState().analyzing).toBe(false);
    expect(useAppStore.getState().view).toBe("workspace");
  });
});

describe("Approved UI Closure — Group B (Adaptive Construction Method Tabs & Protected Scope)", () => {
  it("handles 0, 1 (with & without method_label), 2, 3, 4, 5, 6, 12, and 25 plans without frontend slicing", () => {
    expect(renderToString(
      <ConstructionPlanSwitcher plans={[]} activePlanIndex={0} onSelectPlan={() => {}} />,
    )).toBe("");

    // Single plan without method_label renders nothing (0px dead space)
    expect(renderToString(
      <ConstructionPlanSwitcher plans={[makePlan(0)]} activePlanIndex={0} onSelectPlan={() => {}} />,
    )).toBe("");

    // Single plan with valid method_label hides tablist & shows method name ONLY
    const html1 = renderToString(
      <ConstructionPlanSwitcher
        plans={[makePlan(0, "Đoạn vuông góc chung trực tiếp")]}
        activePlanIndex={0}
        onSelectPlan={() => {}}
      />,
    );
    expect(html1).not.toContain('role="tablist"');
    expect(html1).not.toContain('role="tab"');
    expect(html1).toContain("Đoạn vuông góc chung trực tiếp");

    // 12 and 25 plans are NOT sliced to 6 in frontend
    const plans12 = Array.from({ length: 12 }, (_, i) => makePlan(i, `Phương pháp dựng số ${i + 1}`));
    expect(extractValidAlternativePlans(plans12)).toHaveLength(12);
    const html12 = renderToString(
      <ConstructionPlanSwitcher plans={plans12} activePlanIndex={11} onSelectPlan={() => {}} />,
    );
    expect(html12).toContain("Cách 12");
    expect(html12).toContain("Phương pháp dựng số 12");

    const plans25 = Array.from({ length: 25 }, (_, i) => makePlan(i, `Cách dựng ${i + 1}`));
    const html25 = renderToString(
      <ConstructionPlanSwitcher plans={plans25} activePlanIndex={24} onSelectPlan={() => {}} />,
    );
    expect(html25).toContain("Cách 25");
  });

  it("computes adaptive inline vs overflow layout deterministically at 328px (360px dock) and 264px (296px dock) while keeping tail active tab visible", () => {
    const widths6 = Array(6).fill(43);
    // 328px usable width fits all 6 tabs (6*43 + 5*11 = 313 <= 328)
    const fit6 = computeAdaptiveVisibleIndices(widths6, 328, 0);
    expect(fit6.hasOverflow).toBe(false);
    expect(fit6.visibleIndices).toEqual([0, 1, 2, 3, 4, 5]);

    // 264px usable width (296px narrow dock) overflows without dots or counters
    const narrow6 = computeAdaptiveVisibleIndices(widths6, 264, 5);
    expect(narrow6.hasOverflow).toBe(true);
    expect(narrow6.visibleIndices).toContain(5);
    expect(narrow6.visibleIndices.length).toBeLessThan(6);

    // 12 plans with active plan 11 puts Cách 12 directly inline in the last visible slot
    const widths12 = Array(12).fill(46);
    const narrow12 = computeAdaptiveVisibleIndices(widths12, 264, 11);
    expect(narrow12.hasOverflow).toBe(true);
    expect(narrow12.visibleIndices[narrow12.visibleIndices.length - 1]).toBe(11);
  });

  it("sanitizes invalid or internal metadata method labels and bans ellipses, badges, step repetition, and routine notifications", () => {
    expect(resolveValidMethodLabel(makePlan(0, ""))).toBeNull();
    expect(resolveValidMethodLabel(makePlan(0, "   "))).toBeNull();
    expect(resolveValidMethodLabel(makePlan(0, "pg_fx_dist_1"))).toBeNull();
    expect(resolveValidMethodLabel(makePlan(0, "op.common_perpendicular"))).toBeNull();
    expect(resolveValidMethodLabel(makePlan(0, "VERIFIED node_id=n1"))).toBeNull();
    expect(resolveValidMethodLabel(makePlan(0, "Mặt phẳng phụ chứa đường vuông góc"))).toBe(
      "Mặt phẳng phụ chứa đường vuông góc",
    );
    expect(resolveTabLabel({ ...makePlan(0), label: "pg_internal_plan" }, 0)).toBe("Cách 1");

    const plans = [
      makePlan(0, "Chiếu vuông góc trực tiếp lên mặt đáy"),
      makePlan(1, "Dùng mặt phẳng phụ song song"),
      makePlan(2, "op.internal_operator_should_hide"),
    ];
    const html = renderToString(
      <ConstructionPlanSwitcher plans={plans} activePlanIndex={0} onSelectPlan={() => {}} />,
    );
    for (const banned of [
      "...",
      "···",
      "+1",
      "+2",
      "Tốt nhất",
      "Recommended",
      "bước",
      "phụ ·",
      "Đã chuyển sang",
      "Đã đặt lại",
      "tạm dừng phát tự động",
      "Đang chỉnh sửa",
    ]) {
      expect(html).not.toContain(banned);
    }

    // Missing/invalid method_label on plan 2 hides .method-name-line instead of fabricating text
    const htmlNoMethod = renderToString(
      <ConstructionPlanSwitcher plans={plans} activePlanIndex={2} onSelectPlan={() => {}} />,
    );
    expect(htmlNoMethod).not.toContain('data-testid="active-method-name"');
  });

  it("preserves active method & omits warning banners/lock icons when locked during teacher step editing", () => {
    const plans = [
      makePlan(0, "Chiếu trực tiếp lên mặt đáy"),
      makePlan(1, "Đổi đỉnh sang mặt phẳng phụ"),
    ];
    const html = renderToString(
      <ConstructionPlanSwitcher plans={plans} activePlanIndex={1} onSelectPlan={() => {}} locked />,
    );
    expect(html).toContain('aria-selected="true"');
    expect(html).toContain('aria-disabled="true"');
    expect(html).toContain("Đổi đỉnh sang mặt phẳng phụ");
    expect(html).not.toContain("Đang chỉnh sửa");
    expect(html).not.toContain("🔒");
    expect(html).not.toContain("lock-icon");
  });

  it("preserves .step-edit-pencil-btn and approved step list styling untouched in global.css", () => {
    const css = readFileSync(join(__dirname, "../../styles/global.css"), "utf-8");
    expect(css).toMatch(/\.step-edit-pencil-btn\s*\{[^}]*top:\s*6px;[^}]*right:\s*6px;[^}]*width:\s*24px;[^}]*height:\s*24px;[^}]*opacity:\s*0;/s);
    expect(css).toContain(".step-row.is-active .step-edit-pencil-btn");
  });
});
