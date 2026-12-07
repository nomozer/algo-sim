import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { GEOMETRY_SAMPLES } from "../data/geometry-samples";
import { fetchHealth, resetHealthCache } from "../llm/client";
import { veKhongGian } from "../simulations/domains/geometry/scene3d-chart";
import { problemContextOfScene } from "../simulations/domains/geometry/scene3d-metadata";
import { geometryStepCount, type Scene3D } from "../simulations/domains/geometry/scene3d-model";
import {
  attachProblemContextToScene,
  geometryStepCountLite,
  kiemChartMetricCholesky,
} from "../simulations/domains/geometry/scene3d-validate";
import { useAuthStore } from "./auth";
import { createHistoryStore, PROBLEM_DRAFT_STORAGE_KEY, type StorageLike } from "./history";
import { useAppStore } from "./store";

function makeMemoryStorage(): StorageLike & { store: Map<string, string> } {
  const store = new Map<string, string>();
  return {
    store,
    get length() {
      return store.size;
    },
    key: (i) => Array.from(store.keys())[i] ?? null,
    getItem: (k) => store.get(k) ?? null,
    setItem: (k, v) => {
      store.set(k, v);
    },
    removeItem: (k) => {
      store.delete(k);
    },
  };
}

function makeMinimalScene(chartMetric?: Scene3D["chart_metric"]): Scene3D {
  return {
    objects: [
      {
        id: "A",
        type: "point3",
        label: "A",
        render: "point",
        origin: "given",
        producer: null,
        depends: [],
        xyz: ["0", "0", "0"],
      },
    ],
    free_objects: ["A"],
    events: [{ step_index: 0, text: "Dựng điểm A", objects: ["A"], depends: [] }],
    ...(chartMetric !== undefined ? { chart_metric: chartMetric } : {}),
  } as unknown as Scene3D;
}

describe("Product completion Step 2 reliability & parity invariants", () => {
  beforeEach(() => {
    vi.useFakeTimers();
    resetHealthCache();
  });

  afterEach(() => {
    vi.unstubAllGlobals();
    vi.useRealTimers();
    resetHealthCache();
  });

  it("keeps geometryStepCountLite 100% parity with geometryStepCount across all geometry samples", () => {
    expect(GEOMETRY_SAMPLES.length).toBeGreaterThanOrEqual(22);
    for (const s of GEOMETRY_SAMPLES) {
      const scene = (s.envelope as { scene3d?: Scene3D }).scene3d;
      if (!scene) continue;
      expect(geometryStepCountLite(scene)).toBe(geometryStepCount(scene));
    }
  });

  it("matches veKhongGian validation for valid & invalid chart_metric in kiemChartMetricCholesky", () => {
    const spdScene = makeMinimalScene([
      ["1", "1/2", "0"],
      ["1/2", "1", "0"],
      ["0", "0", "2"],
    ]);
    expect(() => kiemChartMetricCholesky(spdScene)).not.toThrow();
    expect(() => veKhongGian(spdScene)).not.toThrow();

    const nonSpdScene = makeMinimalScene([
      ["1", "2", "0"],
      ["2", "1", "0"],
      ["0", "0", "1"],
    ]);
    expect(() => kiemChartMetricCholesky(nonSpdScene)).toThrow();
    expect(() => veKhongGian(nonSpdScene)).toThrow();
  });

  it("shares the WeakMap problem context seamlessly between scene3d-validate and scene3d-metadata", () => {
    const scene = makeMinimalScene();
    attachProblemContextToScene(scene, { title: "Hình chóp S.ABC", statement: "Đáy ABC đều" });
    expect(problemContextOfScene(scene)).toEqual({
      title: "Hình chóp S.ABC",
      statement: "Đáy ABC đều",
    });
  });

  it("preserves debounced drafts across flush, pagehide, beforeunload, visibilitychange, and clears cleanly on logout/reset", () => {
    const ls = makeMemoryStorage();
    const ss = makeMemoryStorage();
    const winListeners = new Map<string, Set<() => void>>();
    const docListeners = new Map<string, Set<() => void>>();
    const fakeDoc: {
      visibilityState: string;
      addEventListener: (ev: string, fn: () => void) => void;
    } = {
      visibilityState: "visible",
      addEventListener: (ev, fn) => {
        if (!docListeners.has(ev)) docListeners.set(ev, new Set());
        docListeners.get(ev)!.add(fn);
      },
    };
    vi.stubGlobal("sessionStorage", ss);
    vi.stubGlobal("document", fakeDoc);
    vi.stubGlobal("window", {
      addEventListener: (ev: string, fn: () => void) => {
        if (!winListeners.has(ev)) winListeners.set(ev, new Set());
        winListeners.get(ev)!.add(fn);
      },
      sessionStorage: ss,
      localStorage: ls,
    });

    const hs = createHistoryStore(ls);

    const text = "Cho hình chóp S.ABCD có đáy là hình vuông";
    hs.writeDraftText(text);
    // Immediate synchronous read via pendingDraftMirror before 250ms timer fires
    expect(hs.readDraftText()).toBe(text);
    expect(ls.getItem(PROBLEM_DRAFT_STORAGE_KEY)).toBeNull();

    // Flush via visibilitychange hidden
    fakeDoc.visibilityState = "hidden";
    for (const fn of docListeners.get("visibilitychange") ?? []) fn();
    expect(ls.getItem(PROBLEM_DRAFT_STORAGE_KEY)).toBe(text);
    expect(ss.getItem(PROBLEM_DRAFT_STORAGE_KEY)).toBe(text);

    // Flush via beforeunload
    const text2 = "Cho lăng trụ đứng ABC.A'B'C'";
    hs.writeDraftText(text2);
    for (const fn of winListeners.get("beforeunload") ?? []) fn();
    expect(ls.getItem(PROBLEM_DRAFT_STORAGE_KEY)).toBe(text2);

    // Flush via pagehide
    const text3 = "Cho khối nón đỉnh S bán kính R";
    hs.writeDraftText(text3);
    for (const fn of winListeners.get("pagehide") ?? []) fn();
    expect(ls.getItem(PROBLEM_DRAFT_STORAGE_KEY)).toBe(text3);

    // Flush explicitly on ProblemInput unmount / route switch
    const text4 = "Cho mặt cầu tâm O bán kính R";
    hs.writeDraftText(text4);
    hs.flushDraftText?.();
    expect(ls.getItem(PROBLEM_DRAFT_STORAGE_KEY)).toBe(text4);

    // Account logout / clearDraftText wipes both mirror & storage
    hs.clearDraftText();
    useAppStore.getState().reset();
    expect(hs.readDraftText()).toBe("");
    expect(ls.getItem(PROBLEM_DRAFT_STORAGE_KEY)).toBeNull();
    expect(ss.getItem(PROBLEM_DRAFT_STORAGE_KEY)).toBeNull();
  });

  it("invalidates /api/health cache on outages, supports recovery & concurrent consumer aborts, and clears on logout", async () => {
    let calls = 0;
    let mode: "ok" | "down" | "netfail" = "ok";
    vi.stubGlobal(
      "fetch",
      vi.fn(async (input: RequestInfo | URL) => {
        const url = typeof input === "string" ? input : String(input);
        if (url.includes("/api/auth/logout")) {
          return new Response(JSON.stringify({ ok: true }), { status: 200 });
        }
        if (url.includes("/api/auth/me")) {
          return new Response(
            JSON.stringify({
              user: null,
              entitlement: {
                canRunSimulation: true,
                canPersistHistory: false,
                canEditConstructionSteps: false,
                trialsLeft: 1,
              },
            }),
            { status: 200 },
          );
        }
        calls += 1;
        if (mode === "netfail") throw new TypeError("NetworkError");
        if (mode === "down") return new Response("unavailable", { status: 503 });
        return new Response(
          JSON.stringify({
            ok: true,
            hasKey: false,
            cachedProblems: calls,
            aiAvailable: true,
            maintenanceMode: false,
          }),
          { status: 200, headers: { "Content-Type": "application/json" } },
        );
      }),
    );

    // 1. Initial healthy read cached within 30s TTL
    const h1 = await fetchHealth();
    expect(h1?.ok).toBe(true);
    const h1Cached = await fetchHealth();
    expect(h1Cached?.cachedProblems).toBe(1);
    expect(calls).toBe(1);

    // 2. TTL expires -> backend returns 503 -> cache cleared immediately (no stale cache served)
    vi.advanceTimersByTime(31_000);
    mode = "down";
    expect(await fetchHealth()).toBeNull();

    // 3. Backend recovers -> null was NOT cached, so immediate retry sees ok=true without waiting 30s
    mode = "ok";
    const recovered = await fetchHealth();
    expect(recovered?.ok).toBe(true);
    expect(calls).toBe(3);

    // 4. Logout clears cached health even inside 30s TTL window
    await useAuthStore.getState().logout();
    const afterLogout = await fetchHealth();
    expect(afterLogout?.cachedProblems).toBe(4);

    // 5. Concurrent consumers sharing in-flight request: one aborting does not fail the other
    vi.advanceTimersByTime(31_000);
    const ac1 = new AbortController();
    const ac2 = new AbortController();
    const p1 = fetchHealth(false, ac1.signal);
    const p2 = fetchHealth(false, ac2.signal);
    ac1.abort();
    expect(await p1).toBeNull();
    expect((await p2)?.ok).toBe(true);
  });
});
