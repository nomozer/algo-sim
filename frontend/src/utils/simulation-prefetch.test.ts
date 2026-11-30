import { beforeEach, describe, expect, it, vi } from "vitest";
import {
  getSimulationPrefetchMetricsForTests,
  loadSimulationControlsModule,
  loadSimulationWorkspaceModule,
  prefetchSimulationWorkspaceChunks,
  resetSimulationPrefetchForTests,
} from "./simulation-prefetch";

vi.mock("../components/SimulationWorkspace", () => ({
  SimulationWorkspace: () => null,
}));
vi.mock("../components/SimulationControls", () => ({
  SimulationControls: () => null,
}));

describe("simulation-prefetch (Phase D.2 P9)", () => {
  beforeEach(() => {
    resetSimulationPrefetchForTests();
  });

  it("stays completely idle until explicitly invoked on submit (zero eager load)", () => {
    const m = getSimulationPrefetchMetricsForTests();
    expect(m.prefetchCalls).toBe(0);
    expect(m.hasWorkspacePromise).toBe(false);
    expect(m.hasControlsPromise).toBe(false);
  });

  it("is idempotent and reuses the exact same module promise across prefetch and React.lazy loader", async () => {
    prefetchSimulationWorkspaceChunks();
    const p1 = loadSimulationWorkspaceModule();
    const c1 = loadSimulationControlsModule();

    prefetchSimulationWorkspaceChunks();
    const p2 = loadSimulationWorkspaceModule();
    const c2 = loadSimulationControlsModule();

    expect(p1).toBe(p2);
    expect(c1).toBe(c2);
    const [wsMod, ctrlMod] = await Promise.all([p1, c1]);
    expect(typeof wsMod.SimulationWorkspace).toBe("function");
    expect(typeof ctrlMod.SimulationControls).toBe("function");
  });

  it("triggers prefetch non-blockingly when runComposerSubmit dispatches analyze", async () => {
    const { runComposerSubmit } = await import("../components/ProblemInput");
    const lockRef = { current: false };
    let sawPrefetchBeforeAnalyze = false;
    const analyzeFn = vi.fn(async () => {
      sawPrefetchBeforeAnalyze = getSimulationPrefetchMetricsForTests().prefetchCalls === 1;
      return {
        status: "unsupported" as const,
        reason: "Thiếu dữ kiện",
        reason_code: "MISSING_DIMENSION",
      };
    });

    await runComposerSubmit({
      canSubmit: true,
      lockRef,
      problemText: "Cho hình chóp S.ABCD có đáy hình vuông cạnh 2. Tính thể tích.",
      health: { status: "ok", has_api_key: false, local_first: true } as never,
      analyzeFn,
    });

    expect(analyzeFn).toHaveBeenCalledTimes(1);
    expect(sawPrefetchBeforeAnalyze).toBe(true);
    expect(getSimulationPrefetchMetricsForTests().hasWorkspacePromise).toBe(true);
    expect(getSimulationPrefetchMetricsForTests().hasControlsPromise).toBe(true);
  });
});
