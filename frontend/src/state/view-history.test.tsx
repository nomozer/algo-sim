import { beforeEach, describe, expect, it } from "vitest";
import App from "../App";
import { renderReadyHtml } from "../test-source";
import { registerAllSimulations } from "../simulations";
import type { SimulationEnvelope } from "../simulations/types";
import { reconcileHistoryItemInBackground, useAppStore } from "./store";
import { __resetHistoryForTest, historyStore } from "./history";
import { offlineCatalog } from "../data/offline-catalog";

/**
 * M9-UX1 — Home/Workspace/History là ba MẶT TRÌNH BÀY trên cùng một store:
 * - view là presentation state (như visualMode) — không đụng engine;
 * - lịch sử là DỮ LIỆU BỀN, tách khỏi runtime: goHome/reset không phá lịch sử;
 * - MỞ LẠI TỪ LỊCH SỬ KHÔNG GỌI AI: dùng envelope đã validate + module.init
 *   (test-setup chặn fetch → bất kỳ lệnh gọi /api nào cũng nổ ngay).
 */

registerAllSimulations();

/* Fixture HÌNH HỌC lấy từ danh mục offline — envelope SINH RA từ kernel, không
 * viết tay. Bản trước dựng một config mạng viết tay; nó là fixture chứ không
 * phải bất biến, và bất biến ở đây (view là trạng thái trình bày · lịch sử bền
 * · mở lại KHÔNG gọi AI) không biết môn nào.
 */
function envelope(): SimulationEnvelope {
  const e = offlineCatalog().find((c) => c.id === "thiet-dien-chop");
  if (!e) throw new Error("danh mục offline không có thiet-dien-chop");
  return e.envelope;
}

beforeEach(() => {
  __resetHistoryForTest();
  useAppStore.getState().reset();
});

describe("view — Home là mặc định, workspace khi có mô phỏng", () => {
  it("(1) khởi đầu: view = home, không có mô phỏng", () => {
    expect(useAppStore.getState().view).toBe("home");
    expect(useAppStore.getState().active).toBeNull();
  });

  it("(6) loadEnvelope → vào workspace", () => {
    useAppStore.getState().loadEnvelope(envelope());
    expect(useAppStore.getState().view).toBe("workspace");
    expect(useAppStore.getState().active).not.toBeNull();
  });

  it("(10) goHome: về home, active dọn sạch nhưng LỊCH SỬ còn nguyên", () => {
    useAppStore.getState().loadEnvelope(envelope());
    useAppStore.getState().goHome();
    const s = useAppStore.getState();
    expect(s.view).toBe("home");
    expect(s.active).toBeNull();
    expect(s.history).toHaveLength(1);
    expect(s.history[0].title).toBe(envelope().title);
  });

  it("reset() (dùng nội bộ) cũng KHÔNG xoá lịch sử bền", () => {
    useAppStore.getState().loadEnvelope(envelope());
    useAppStore.getState().reset();
    expect(useAppStore.getState().history).toHaveLength(1);
  });
});

describe("(9) MỞ LẠI TỪ LỊCH SỬ — zero-AI, khôi phục tiến độ", () => {
  it("luồng đầy đủ: load → bước 2 → 3D → goHome → reopen → đúng bài, đúng bước, đúng mode, 0 fetch", () => {
    const store = () => useAppStore.getState();

    // (1)-(4) nạp bài (tương đương sau khi AI đã phân tích MỘT lần) → có history
    store().loadEnvelope(envelope(), undefined, "Minh họa đường đi gói tin từ máy tính đến máy chủ");
    expect(store().history).toHaveLength(1);
    expect(store().history[0].originalInput).toContain("máy chủ");

    // (5) học tới bước 2 + chuyển 3D — tiến độ trình bày được ghi lại
    store().nextStep();
    store().nextStep();
    store().setVisualMode("3d");

    // (6) về Home — active bị dọn, lịch sử giữ tiến độ
    store().goHome();
    expect(store().history[0].lastCursor).toBe(2);
    expect(store().history[0].visualMode).toBe("3d");

    // (7)(8) mở lại từ lịch sử — KHÔNG /api/analyze (fetch guard sẽ nổ nếu có)
    store().reopenFromHistory(store().history[0].id);
    const s = store();
    expect(s.view).toBe("workspace");
    expect(s.active!.moduleId).toBe("generic.semantic_program");
    // (14)(15) dùng đúng dữ liệu đã validate — config như cũ, title như cũ
    expect(s.active!.envelope.title).toBe(envelope().title);
    // (16)(17) khôi phục cursor + visual mode.
    //
    // `route` là trường của state MẠNG; nó là chi tiết của một môn đã gỡ, nên
    // phép kiểm ấy đi cùng nó. Thứ bất biến THẬT ở đây — con trỏ bước được khôi
    // phục đúng vị trí đã lưu — không phụ thuộc môn, và vẫn được kiểm.
    expect((s.active!.state as { cursor: number }).cursor).toBe(2);
    expect(s.visualMode).toBe("3d");
  });

  it("(12) mở lại không nhân bản item lịch sử", () => {
    const store = () => useAppStore.getState();
    store().loadEnvelope(envelope());
    store().goHome();
    store().reopenFromHistory(store().history[0].id);
    store().goHome();
    expect(store().history).toHaveLength(1);
  });

  it("id không tồn tại → no-op an toàn, ở lại home", () => {
    useAppStore.getState().goHome();
    useAppStore.getState().reopenFromHistory("khong-ton-tai");
    expect(useAppStore.getState().view).toBe("home");
    expect(useAppStore.getState().active).toBeNull();
  });

  it("bài mẫu lỗi thời trong lịch sử khách (vd bản 6 bước cũ có HC) tự nâng cấp tại chỗ sang bản chuẩn 5 bước mà không cần gọi live AI và không ghi đè bài giáo viên chỉnh sửa", async () => {
    const store = () => useAppStore.getState();
    const canonicalEntry = offlineCatalog().find(
      (c) => c.id === "khoang-cach-diem-mat-phang-nghieng",
    )!;
    const stale6StepEnv = JSON.parse(JSON.stringify(canonicalEntry.envelope)) as SimulationEnvelope & {
      scene3d: { objects: Array<Record<string, unknown>>; events: Array<Record<string, unknown>> };
    };
    stale6StepEnv.problem_statement = canonicalEntry.envelope.description ?? canonicalEntry.envelope.problem_statement;
    // Inject synthetic obsolete HC segment simulating pre-fix 6-step snapshot
    stale6StepEnv.scene3d.objects.push({
      id: "seg_HC_legacy",
      type: "segment",
      label: "HC",
      from: "H",
      to: "C",
    });

    const staleRec = historyStore.record(stale6StepEnv, null, "h_legacy_6step_dist");
    historyStore.rename(staleRec.id, "Bài khoảng cách em lưu");
    historyStore.setPinned(staleRec.id, true);
    const createdAtBefore = historyStore.list()[0]!.createdAt;
    useAppStore.setState({ history: historyStore.list() });

    // Reopen from history -> immediately reconciles to canonical verified sample without live AI call
    store().reopenFromHistory(staleRec.id);
    await reconcileHistoryItemInBackground(staleRec.id);

    const upgradedList = historyStore.list();
    expect(upgradedList).toHaveLength(1);
    expect(upgradedList[0]!.id).toBe(staleRec.id);
    expect(upgradedList[0]!.createdAt).toBe(createdAtBefore);
    expect(upgradedList[0]!.title).toBe("Bài khoảng cách em lưu");
    expect(upgradedList[0]!.pinned).toBe(true);
    expect(upgradedList[0]!.sampleId).toBe("khoang-cach-diem-mat-phang-nghieng");
    expect(upgradedList[0]!.policyVersion).toMatch(/^sample:khoang-cach-diem-mat-phang-nghieng:/);
    expect(store().activeHistoryId).toBe(staleRec.id);

    // Reopening a legacy sample row with an unrelated custom/legacy ID must NEVER mint a duplicate historyIdOf row
    const legacyAltId = "h_legacy_cold_reopen_sample3";
    const altRec = historyStore.record(stale6StepEnv, null, legacyAltId);
    historyStore.updateInPlace?.(altRec.id, { cacheVersion: "166", policyVersion: "166:route-d" });
    useAppStore.setState({ history: historyStore.list() });
    const countBeforeReopen = historyStore.list().length;
    store().reopenFromHistory(legacyAltId);
    await reconcileHistoryItemInBackground(legacyAltId);
    expect(historyStore.list()).toHaveLength(countBeforeReopen);
    const altAfter = historyStore.list().find((x) => x.id === legacyAltId)!;
    expect(altAfter.sampleId).toBe("khoang-cach-diem-mat-phang-nghieng");
    expect(altAfter.policyVersion).toMatch(/^sample:khoang-cach-diem-mat-phang-nghieng:/);
    expect(
      ((altAfter.envelope as { scene3d?: { objects?: Array<{ id?: string }> } }).scene3d?.objects ?? []).some(
        (o) => o.id === "seg_HC_legacy",
      ),
    ).toBe(false);

    const activeObjs = (
      (store().active?.envelope as { scene3d?: { objects?: Array<{ id?: string; label?: string }> } })
        ?.scene3d?.objects ?? []
    );
    expect(activeObjs.some((o) => o.id === "seg_HC_legacy" || o.label === "HC")).toBe(false);

    // Teacher-protected copy must NEVER be overwritten
    const protRec = historyStore.record(stale6StepEnv, null, "h_teacher_protected_sample");
    historyStore.updateInPlace?.(protRec.id, { protectedReason: "TEACHER_STEP_EDITS" });
    await reconcileHistoryItemInBackground(protRec.id);
    const protAfter = historyStore.list().find((x) => x.id === protRec.id)!;
    const protObjs = (
      (protAfter.envelope as { scene3d?: { objects?: Array<{ id?: string }> } })?.scene3d?.objects ?? []
    );
    expect(protObjs.some((o) => o.id === "seg_HC_legacy")).toBe(true);
  });
});

/* describe "(23)(24) state tạm KHÔNG rơi vào lịch sử" GỠ 2026-08-21 (Task 10b):
   test duy nhất bên trong đi qua `submitPrediction`, thứ W13 đã gỡ. Vế "what-if
   không đổi lịch sử đã lưu" KHÔNG mất — `workspace-lifecycle.test.ts` khoá việc
   đổi chế độ/dựng lại không đụng bản ghi, và `apply` của từng miền là chủ sở
   hữu duy nhất của thao tác học sinh. */

describe("App SSR — Home sạch (không giả inspector/timeline rỗng)", () => {
  it("(1)-(5) trạng thái đầu: hero + composer là hành động chính; không player-controls, không panel Quan sát", async () => {
    const html = await renderReadyHtml(<App />);
    expect(html).toContain("Em muốn dựng hình nào?");
    expect(html).toContain("Phân tích");
    expect(html).toContain('id="left-sidebar"');
    expect(html).not.toContain("Gợi ý khám phá");
    expect(html).not.toContain("player-controls");
    expect(html).not.toContain("panel-right"); // không inspector rỗng
    expect(html).not.toContain("Tua đến bước"); // không timeline rỗng
  });
});
