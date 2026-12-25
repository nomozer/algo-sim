import { afterEach, describe, expect, it, vi } from "vitest";
import {
  createHistoryStore,
  fromServerHistoryDto,
  HISTORY_ITEM_KEY_PREFIX,
  HISTORY_MAX_ITEMS,
  HISTORY_SCHEMA_VERSION,
  historyIdOf,
  memoryStorage,
  newAttemptId,
  refreshLocalGuestHistoryItem,
  refreshServerHistoryItem,
  touchServerHistory,
  upsertServerHistory,
  type StorageLike,
} from "./history";
import { sampleMetaById } from "../data/sample-catalog-meta";
import { resolveCanonicalPublicSampleIdForHistoryItem } from "./workspace-tab-identity";
import type { SimulationEnvelope } from "../simulations/types";
import { normalizeCylinderEnvelopeTitle } from "../simulations/domains/geometry/scene3d-validate";

/**
 * M9-UX1 — LỊCH SỬ HỌC CỤC BỘ (localStorage), tách khỏi runtime state.
 *
 * Mục đích sản phẩm: học trên lớp → đóng trình duyệt → mở lại đúng mô phỏng
 * ĐÃ VALIDATE mà KHÔNG tốn thêm một lượt gọi AI nào. Vì vậy thứ được lưu là
 * envelope đã qua server-side validation (hợp đồng JSON an toàn) — không phải
 * đề gốc để chạy lại pipeline.
 *
 * Chính sách: schema có version; entry hỏng/bản cũ bị bỏ qua êm; tối đa
 * HISTORY_MAX_ITEMS (evict theo lastViewedAt cũ nhất); CHỈ lưu các trường
 * whitelist — không key/secret, không blob, không state tạm (prediction/
 * branch/camera).
 */

const fakeStorage = memoryStorage;
const LEGACY_KEY = "algosim.history.v1";
const itemRaws = (storage: StorageLike & { raw: Map<string, string> }) =>
  [...storage.raw.entries()].filter(([k]) => k.startsWith(HISTORY_ITEM_KEY_PREFIX)).map(([, v]) => v);

function envelope(id: string, config: unknown, title = "Bài mẫu"): SimulationEnvelope {
  return {
    status: "ok",
    simulation_id: id,
    domain: id.split(".")[0] as SimulationEnvelope["domain"],
    visual_mode: "2d",
    title,
    description: null,
    config,
    notes: null,
  };
}

const NET_CONFIG = {
  nodes: [
    { id: "pc", type: "client" },
    { id: "srv", type: "server" },
  ],
  links: [["pc", "srv"]],
  source: "pc",
  destination: "srv",
  notes: null,
};

describe("a full localStorage (a solved problem weighs up to 200 KB)", () => {
  /** Same limit as a browser: a write beyond the quota throws and changes nothing. */
  const smallStorage = (quota: number) => {
    const s = memoryStorage(), write = s.setItem;
    s.setItem = (k, v) => {
      const used = [...s.raw].reduce((n, [key, value]) => n + (key === k ? 0 : key.length + value.length), 0);
      if (used + k.length + v.length > quota) throw new DOMException("full", "QuotaExceededError");
      write(k, v);
    };
    return s;
  };
  const heavy = (n: number) => envelope("network.packet_routing", { ...NET_CONFIG, notes: "x".repeat(200_000) }, `Bài ${n}`);
  const ids = (s: ReturnType<typeof createHistoryStore>) => s.list().map((x) => x.id);

  for (const [name, quota] of [["the history budget (Safari: 2.6 million characters)", 2_600_000], ["the browser quota", 1_000_000]] as const) {
    it(`${name}: the newest problems survive a reload, none is lost before it`, () => {
      const storage = smallStorage(quota);
      const store = createHistoryStore(storage);
      const added = Array.from({ length: HISTORY_MAX_ITEMS }, (_, i) => store.record(heavy(i), `đề ${i}`, `bai-${i}`).id);
      expect(ids(store)).toEqual([...added].reverse());
      const reloaded = ids(createHistoryStore(storage));
      expect(reloaded.length).toBeGreaterThan(3);
      expect(reloaded).toEqual([...added].reverse().slice(0, reloaded.length));
      expect(() => storage.setItem("algosim.draft.v1", "đề đang gõ")).not.toThrow();
      if (quota > 2_000_000) expect(() => storage.setItem("algosim.open_tabs", "x".repeat(300_000))).not.toThrow();
    });
  }

  it("the newest problem is written even when the server's clock runs ahead of this device", () => {
    const storage = smallStorage(1_000_000);
    const store = createHistoryStore(storage);
    const ahead = createHistoryStore(memoryStorage());
    for (let i = 0; i < 8; i++) ahead.record(heavy(i), `đề ${i}`, `cu-${i}`);
    store.replaceAll?.(ahead.list().map((x) => ({ ...x, lastViewedAt: x.lastViewedAt + 3_600_000 })));
    store.record(heavy(9), "đề vừa giải", "vua-giai");
    expect(ids(createHistoryStore(storage))).toContain("vua-giai");
  });

  it("a problem deleted in another tab does not come back from this tab's memory", () => {
    const storage = smallStorage(1_000_000);
    const [here, there] = [createHistoryStore(storage), createHistoryStore(storage)];
    const writes: [string, string][] = [];
    const server = createHistoryStore(memoryStorage());
    for (let i = 0; i < 8; i++) server.record(heavy(i), `đề ${i}`, `bai-${i}`);
    for (const tab of [here, there]) tab.replaceAll?.(server.list());
    expect(ids(createHistoryStore(storage)), "only in memory").not.toContain("bai-0");
    const set = storage.setItem;
    storage.setItem = (k, v) => { set(k, v); writes.push([k, v]); };
    here.remove("bai-0");
    for (const [k, v] of writes) there.forgetRemoved?.(k, v); // what the browser's `storage` event carries
    expect(ids(there)).not.toContain("bai-0");
    expect(ids(there)).toContain("bai-1");
  });

  it("the list of the server replaces a full local one: its newest problem is kept, removed ones are gone", () => {
    const storage = smallStorage(5_200_000);
    const store = createHistoryStore(storage);
    for (let i = 0; i < HISTORY_MAX_ITEMS; i++) store.record(heavy(i), `đề ${i}`, `cu-${i}`);
    const other = createHistoryStore(memoryStorage());
    for (let i = 0; i < HISTORY_MAX_ITEMS; i++) other.record(heavy(i), `đề ${i}`, `moi-${i}`);
    store.replaceAll?.(other.list());
    expect(ids(store)).toEqual(ids(other));
    expect(ids(createHistoryStore(storage))[0]).toBe(`moi-${HISTORY_MAX_ITEMS - 1}`);
    const asked = ids(store);
    store.record(heavy(99), "đề vừa giải", "vua-giai");
    store.replaceAll?.(other.list(), asked);
    expect(ids(store), "solved while the list was on its way").toContain("vua-giai");
    store.remove("moi-0");
    expect(ids(store)).not.toContain("moi-0");
    store.clear();
    expect(ids(store)).toEqual([]);
  });
});

describe("record + list", () => {
  it("(11) mô phỏng validate thành công → tạo history item đủ trường", () => {
    const store = createHistoryStore(fakeStorage());
    const item = store.record(envelope("network.packet_routing", NET_CONFIG), "đề gốc của em");

    const all = store.list();
    expect(all).toHaveLength(1);
    expect(all[0].id).toBe(item.id);
    expect(all[0].title).toBe("Bài mẫu");
    expect(all[0].simulationId).toBe("network.packet_routing");
    expect(all[0].originalInput).toBe("đề gốc của em");
    expect(all[0].schemaVersion).toBe(HISTORY_SCHEMA_VERSION);
    expect(all[0].envelope.config).toEqual(NET_CONFIG);
    expect(all[0].lastViewedAt).toBeGreaterThan(0);
  });

  it("(12) cùng envelope mở lại → KHÔNG nhân bản, chỉ touch lastViewedAt", () => {
    const store = createHistoryStore(fakeStorage());
    const a = store.record(envelope("network.packet_routing", NET_CONFIG), null);
    const b = store.record(envelope("network.packet_routing", NET_CONFIG), null);
    expect(b.id).toBe(a.id);
    expect(store.list()).toHaveLength(1);
    // id tất định từ simulation_id + config
    expect(historyIdOf(envelope("network.packet_routing", NET_CONFIG))).toBe(a.id);
  });

  it("config khác → item khác (không gộp nhầm hai bài)", () => {
    const store = createHistoryStore(fakeStorage());
    store.record(envelope("logic.and_gate", { inputA: 0, inputB: 0 }), null);
    store.record(envelope("logic.and_gate", { inputA: 1, inputB: 0 }), null);
    expect(store.list()).toHaveLength(2);
  });
});

describe("touch — tiến độ trình bày an toàn", () => {
  it("(16)(17) lưu lastCursor + visualMode; cập nhật được nhiều lần", () => {
    const store = createHistoryStore(fakeStorage());
    const item = store.record(envelope("network.packet_routing", NET_CONFIG), null);
    store.touch(item.id, { lastCursor: 2, visualMode: "3d" });
    const got = store.list()[0];
    expect(got.lastCursor).toBe(2);
    expect(got.visualMode).toBe("3d");
  });
});

describe("(18)(19) chống hỏng — corrupt & schema cũ bị bỏ qua êm", () => {
  it("JSON rác (khoá cũ lẫn khoá bản ghi) → list() = [] (không ném)", () => {
    const storage = fakeStorage();
    const store = createHistoryStore(storage);
    storage.setItem(LEGACY_KEY, "{không phải json");
    storage.setItem(`${HISTORY_ITEM_KEY_PREFIX}x`, "{không phải json");
    expect(() => store.list()).not.toThrow();
    expect(store.list()).toEqual([]);
  });

  it("entry thiếu trường / schemaVersion lạ → bị lọc, entry tốt giữ nguyên", () => {
    const storage = fakeStorage();
    const store = createHistoryStore(storage);
    const good = store.record(envelope("network.packet_routing", NET_CONFIG), null);
    storage.setItem(`${HISTORY_ITEM_KEY_PREFIX}x`, JSON.stringify({ id: "x", schemaVersion: 999, title: "bản tương lai" }));
    storage.setItem(`${HISTORY_ITEM_KEY_PREFIX}y`, JSON.stringify({ hoàn: "toàn rác" }));

    const listed = store.list();
    expect(listed).toHaveLength(1);
    expect(listed[0].id).toBe(good.id);
  });
});

describe("(20)(21) xóa + hạn mức", () => {
  it("remove xóa đúng item; clear xóa hết", () => {
    const store = createHistoryStore(fakeStorage());
    const a = store.record(envelope("logic.and_gate", { inputA: 0, inputB: 0 }), null);
    store.record(envelope("logic.and_gate", { inputA: 1, inputB: 1 }), null);
    store.remove(a.id);
    expect(store.list()).toHaveLength(1);
    store.clear();
    expect(store.list()).toEqual([]);
  });

  it(`quá ${HISTORY_MAX_ITEMS} item → evict item xem lâu nhất`, () => {
    const store = createHistoryStore(fakeStorage());
    for (let i = 0; i < HISTORY_MAX_ITEMS + 3; i++) {
      store.record(envelope("logic.and_gate", { inputA: 0, inputB: 0, i }), null);
    }
    expect(store.list().length).toBe(HISTORY_MAX_ITEMS);
    // item đầu tiên (cũ nhất) đã bị evict
    expect(store.list().some((x) => (x.envelope.config as { i?: number }).i === 0)).toBe(false);
  });
});

describe("(22)(23)(24)(25) whitelist — không secret, không state tạm", () => {
  it("chuỗi persist chỉ chứa các trường whitelist; không api_key/prediction/branch/camera", () => {
    const storage = fakeStorage();
    const store = createHistoryStore(storage);
    // kẻ gọi cẩu thả đưa thừa trường vào envelope-like object → phải bị lọc
    const env = {
      ...envelope("network.packet_routing", NET_CONFIG),
      api_key: "LEAK",
      analysis: { roles: ["x"] },
    } as SimulationEnvelope & { api_key: string };
    store.record(env, null);
    store.touch(store.list()[0].id, { lastCursor: 1, visualMode: "2d" });

    const raws = itemRaws(storage);
    expect(raws).toHaveLength(1);
    const raw = raws[0];
    expect(raw).not.toContain("LEAK");
    expect(raw).not.toContain("api_key");
    for (const forbidden of ["prediction", "branch", "camera", "webgl"]) {
      expect(raw.toLowerCase()).not.toContain(forbidden);
    }
    const item = JSON.parse(raw);
    expect(Object.keys(item).sort()).toEqual(
      [
        "id",
        "schemaVersion",
        "title",
        "simulationId",
        "domain",
        "envelope",
        "originalInput",
        "createdAt",
        "updatedAt",
        "lastViewedAt",
        "lastCursor",
        "visualMode",
      ].sort(),
    );
  });
});

describe("(26) sống sót qua reload (instance mới, cùng storage)", () => {
  it("store mới đọc lại được item + tiến độ", () => {
    const storage = fakeStorage();
    const first = createHistoryStore(storage);
    const item = first.record(envelope("network.packet_routing", NET_CONFIG), "đề");
    first.touch(item.id, { lastCursor: 3, visualMode: "3d" });

    const reloaded = createHistoryStore(storage);
    const got = reloaded.list()[0];
    expect(got.id).toBe(item.id);
    expect(got.lastCursor).toBe(3);
    expect(got.visualMode).toBe("3d");
    expect(got.envelope.simulation_id).toBe("network.packet_routing");
  });
});

describe("khoá cũ một-mảng → khoá từng bản ghi", () => {
  it("bản ghi trong khoá cũ được chuyển sang, giữ nguyên trường, khoá cũ bị xoá", () => {
    const storage = fakeStorage();
    const old = createHistoryStore(storage).record(envelope("network.packet_routing", NET_CONFIG), "đề cũ");
    const legacy = [{ ...old, id: "hcu", lastCursor: 4 }];
    storage.raw.clear();
    storage.setItem(LEGACY_KEY, JSON.stringify(legacy));
    const got = createHistoryStore(storage).list();
    expect(got.map((x) => [x.id, x.lastCursor, x.originalInput])).toEqual([["hcu", 4, "đề cũ"]]);
    expect(storage.getItem(LEGACY_KEY)).toBeNull();
    expect(storage.getItem(`${HISTORY_ITEM_KEY_PREFIX}hcu`)).not.toBeNull();
  });
});

describe("hai tab, localStorage thấy nhau TRỄ (bản sao từng renderer)", () => {
  /** Mỗi tab đọc bản sao riêng chỉ đồng bộ khi `sync()`; ghi thì đi thẳng vào kho chung (như Chromium). */
  function tabView(shared: ReturnType<typeof memoryStorage>) {
    let copy = new Map(shared.raw);
    const view: StorageLike & { sync(): void } = {
      getItem: (k) => copy.get(k) ?? null,
      setItem: (k, v) => { copy.set(k, v); shared.raw.set(k, v); },
      removeItem: (k) => { copy.delete(k); shared.raw.delete(k); },
      key: (i) => [...copy.keys()][i] ?? null,
      get length() { return copy.size; },
      sync: () => { copy = new Map(shared.raw); },
    };
    return view;
  }

  it("hai tab ghi hai lần gửi gần như cùng lúc ⇒ không mất bản ghi nào", () => {
    const shared = memoryStorage();
    const [va, vb] = [tabView(shared), tabView(shared)];
    const [a, b] = [createHistoryStore(va), createHistoryStore(vb)];
    const [idA, idB] = [newAttemptId(), newAttemptId()];
    a.record(envelope("network.packet_routing", NET_CONFIG), "đề A", idA);
    b.record(envelope("logic.and_gate", { inputA: 1 }), "đề B", idB);    // B chưa thấy bản ghi của A
    b.touch(idB, { lastCursor: 2 });
    a.touch(idA, { lastCursor: 3 });                                      // A chưa thấy bản ghi của B
    va.sync(); vb.sync();
    for (const s of [a, b]) {
      expect(s.list().map((x) => [x.id, x.lastCursor]).sort()).toEqual([[idA, 3], [idB, 2]].sort());
    }
  });
});

describe("upsertServerHistory / touchServerHistory serialization", () => {
  afterEach(() => {
    vi.restoreAllMocks();
  });

  it("defers PATCH /api/history/:id until in-flight POST /api/history resolves OK", async () => {
    const calls: Array<{ url: string; method: string }> = [];
    let releasePost!: (ok: boolean) => void;
    vi.spyOn(globalThis, "fetch").mockImplementation((input, init) => {
      const url = typeof input === "string" ? input : input.toString();
      const method = (init?.method ?? "GET").toUpperCase();
      calls.push({ url, method });
      if (url === "/api/history" && method === "POST") {
        return new Promise<Response>((resolve) => {
          releasePost = (ok) => resolve(new Response("{}", { status: ok ? 200 : 500 }));
        });
      }
      return Promise.resolve(new Response("{}", { status: 200 }));
    });

    const item = createHistoryStore(memoryStorage()).record(envelope("network.packet_routing", NET_CONFIG), "đề");
    const up = upsertServerHistory(item, { stepCount: 4 });
    const touch = touchServerHistory(item.id, { stepCount: 5, lastCursor: 1 });
    await Promise.resolve();
    expect(calls).toEqual([{ url: "/api/history", method: "POST" }]);

    releasePost(true);
    expect(await up).toBe(true);
    await touch;
    expect(calls).toEqual([
      { url: "/api/history", method: "POST" },
      { url: `/api/history/${encodeURIComponent(item.id)}`, method: "PATCH" },
    ]);
  });

  it("skips PATCH /api/history/:id when in-flight POST /api/history fails", async () => {
    const calls: string[] = [];
    let releasePost!: () => void;
    vi.spyOn(globalThis, "fetch").mockImplementation((_input, init) => {
      calls.push((init?.method ?? "GET").toUpperCase());
      return new Promise<Response>((resolve) => {
        releasePost = () => resolve(new Response("{}", { status: 500 }));
      });
    });

    const item = createHistoryStore(memoryStorage()).record(envelope("network.packet_routing", NET_CONFIG), "đề");
    const up = upsertServerHistory(item);
    const touch = touchServerHistory(item.id, { stepCount: 3 });
    releasePost();
    expect(await up).toBe(false);
    await touch;
    expect(calls).toEqual(["POST"]);
  });
});

describe("normalizeCylinderEnvelopeTitle readable geometry titles (Defect #5)", () => {
  it("replaces generic source-call title with concise Vietnamese problem title and falls back safely", () => {
    const generic = "Dựng hình từ lời gọi hàm có nguồn";
    const tPyrDist = normalizeCylinderEnvelopeTitle(
      generic,
      null,
      "Cho hình chóp S.ABC có SA vuông góc với mặt phẳng đáy (ABC), SA = 3, AB = 4, BC = 5. Tính khoảng cách từ A đến mặt phẳng (SBC).",
    );
    expect(tPyrDist).not.toBe(generic);
    expect(tPyrDist).toContain("S.ABC");
    expect(tPyrDist.toLowerCase()).toContain("khoảng cách");
    expect(tPyrDist.length).toBeLessThanOrEqual(68);

    const tSkew = normalizeCylinderEnvelopeTitle(
      generic,
      null,
      "Cho hình chóp S.ABCD có đáy ABCD là hình vuông cạnh 2, SA = 2. Tính khoảng cách giữa hai đường thẳng chéo nhau SA và BD.",
    );
    expect(tSkew).not.toBe(generic);
    expect(tSkew).toContain("S.ABCD");
    expect(tSkew.length).toBeLessThanOrEqual(68);

    const tSphere = normalizeCylinderEnvelopeTitle(
      generic,
      null,
      "Cho hình cầu có bán kính R = 3. Tính thể tích khối cầu đó.",
    );
    expect(tSphere).not.toBe(generic);
    expect(tSphere.toLowerCase()).toContain("hình cầu");

    const tNoStmt = normalizeCylinderEnvelopeTitle(generic, null, null);
    expect(tNoStmt).toBe("Mô phỏng hình học 3D");

    // A dot inside solid notation or a decimal is not a sentence end; a real sentence end still is.
    const notation: Array<[string, string]> = [
      ["Cho hình chóp S.ABCD có đáy ABCD là hình vuông cạnh 2, SA vuông góc với đáy và SA = 4. Tính thể tích khối chóp S.ABCD.",
        "Hình chóp S.ABCD — Thể tích khối chóp S.ABCD"],
      ["Cho lăng trụ ABC.A'B'C' có đáy là tam giác đều cạnh a. Tính thể tích khối lăng trụ ABC.A'B'C'.",
        "Lăng trụ ABC.A'B'C' — Thể tích khối lăng trụ ABC.A'B'C'"],
      ["Cho hình cầu có bán kính R = 2.5. Tính diện tích mặt cầu có bán kính 2.5. Vẽ hình minh họa.",
        "Hình cầu — Diện tích mặt cầu có bán kính 2.5"],
    ];
    for (const [stmt, expected] of notation) {
      expect(normalizeCylinderEnvelopeTitle(generic, null, stmt)).toBe(expected);
    }

    const store = createHistoryStore(memoryStorage());
    const rec = store.record(
      envelope("generic.semantic_program", {}, generic),
      "Cho hình chóp S.ABCD có đáy ABCD là hình vuông cạnh 2. Tính thể tích khối chóp S.ABCD.",
    );
    expect(rec.title).not.toBe(generic);
    expect(rec.envelope.title).toBe(rec.title);

    const prismStmt =
      "Cho hình lăng trụ đứng tam giác ABC.A'B'C' có đáy là tam giác đều cạnh a. Tính chiều cao.";
    const prismRec = store.record(envelope("generic.semantic_program", {}, generic), prismStmt);
    expect(prismRec.title).toBe(
      "Hình lăng trụ đứng tam giác ABC.A'B'C' — Chiều cao",
    );
    expect(
      normalizeCylinderEnvelopeTitle(
        generic,
        null,
        "Cho hình lăng trụ tam giác đều ABC.ĐEF có cạnh đáy 2. Tính thể tích.",
      ),
    ).toBe("Hình lăng trụ tam giác đều ABC.ĐEF — Thể tích");
  });
});

describe("Safe lazy refresh for outdated historical simulations (§VIII)", () => {
  it("preserves server version/protection metadata, updates in place without duplicating or altering createdAt/customTitle/pinned, and single-flights refreshServerHistoryItem", async () => {
    const store = createHistoryStore(memoryStorage());
    const legacyDto = fromServerHistoryDto({
      id: "legacy_s_01",
      title: "Bài chóp cũ",
      simulationId: "network.packet_routing",
      domain: "geometry",
      envelope: envelope("network.packet_routing", NET_CONFIG, "Bài chóp cũ"),
      originalInput: "Cho hình chóp S.ABCD có đáy là hình vuông cạnh 2a.",
      lastCursor: 4,
      stepCount: 5,
      visualMode: "3d",
      cacheVersion: "166",
      policyVersion: "166:route-d",
      refreshEligible: true,
      protectedReason: null,
      createdAt: "2025-10-01T10:00:00.000Z",
      updatedAt: "2025-10-01T10:00:00.000Z",
      lastViewedAt: "2025-10-01T10:00:00.000Z",
    })!;
    expect(legacyDto.refreshEligible).toBe(true);
    expect(legacyDto.cacheVersion).toBe("166");
    expect(legacyDto.protectedReason).toBeNull();

    store.replaceAll?.([legacyDto]);
    // Verify refreshEligible/cacheVersion/policyVersion survive localStorage put() -> list() round-trip!
    const roundTripped = store.list().find((x) => x.id === "legacy_s_01")!;
    expect(roundTripped.refreshEligible).toBe(true);
    expect(roundTripped.cacheVersion).toBe("166");
    expect(roundTripped.policyVersion).toBe("166:route-d");
    store.setPinned("legacy_s_01", true);
    store.rename("legacy_s_01", "Tên em tự đặt");
    const before = store.list().find((x) => x.id === "legacy_s_01")!;
    const updated = store.updateInPlace?.("legacy_s_01", {
      envelope: envelope("network.packet_routing", { ...NET_CONFIG, ttl: 9 }, "Tiêu đề mới"),
      lastCursor: 3,
      cacheVersion: "181",
      policyVersion: "181:route-d",
      refreshEligible: false,
      protectedReason: null,
    })!;
    expect(store.list()).toHaveLength(1);
    expect(updated.createdAt).toBe(before.createdAt);
    expect(updated.title).toBe("Tên em tự đặt");
    expect(updated.pinned).toBe(true);
    expect(updated.originalInput).toBe(before.originalInput);
    expect(updated.cacheVersion).toBe("181");
    expect(updated.refreshEligible).toBe(false);

    let fetchCount = 0;
    const fetchSpy = vi.spyOn(globalThis, "fetch").mockImplementation(async (input) => {
      fetchCount += 1;
      const url = typeof input === "string" ? input : input.toString();
      expect(url).toBe("/api/history/legacy_s_01/refresh");
      return new Response(
        JSON.stringify({
          status: "skipped",
          reason: "TEACHER_STEP_EDITS",
          item: {
            id: "legacy_s_01",
            title: "Bài chóp cũ",
            simulationId: "network.packet_routing",
            domain: "geometry",
            envelope: envelope("network.packet_routing", NET_CONFIG, "Bài chóp cũ"),
            originalInput: "Cho hình chóp S.ABCD có đáy là hình vuông cạnh 2a.",
            cacheVersion: "166",
            policyVersion: "166:route-d",
            refreshEligible: false,
            protectedReason: "TEACHER_STEP_EDITS",
          },
        }),
        { status: 200 },
      );
    });
    const [r1, r2] = await Promise.all([
      refreshServerHistoryItem("legacy_s_01"),
      refreshServerHistoryItem("legacy_s_01"),
    ]);
    expect(fetchCount).toBe(1);
    expect(r1.ok).toBe(true);
    expect(r1.status).toBe("skipped");
    expect(r1.reason).toBe("TEACHER_STEP_EDITS");
    expect(r2).toEqual(r1);
    fetchSpy.mockRestore();
  });

  it("identifies legacy public sample copies even with old hash IDs while keeping live learner submissions distinct, and single-flights guest local refresh", async () => {
    const legacySampleEnv: SimulationEnvelope = {
      ...envelope("generic.semantic_program", { spec_version: "1.0" }, "Khoảng cách từ điểm A đến mặt phẳng nghiêng (SBC)"),
      domain: "geometry",
      problem_statement:
        "Cho hình chóp S.ABC có đáy ABC là tam giác vuông tại B, cạnh AB = 3, BC = 4, cạnh bên SA vuông góc với mặt phẳng đáy (ABC) và SA = 6. Xác định hình chiếu vuông góc H của A lên mặt phẳng (SBC) và tính khoảng cách d(A, (SBC)).",
    };
    expect(
      resolveCanonicalPublicSampleIdForHistoryItem({
        id: "h_old_6step_hash",
        sampleId: null,
        title: legacySampleEnv.title,
        originalInput: null,
        envelope: legacySampleEnv,
      }),
    ).toBe("khoang-cach-diem-mat-phang-nghieng");

    // Live learner submission with explicit originalInput or `a...` attempt key must NOT be treated as a catalog sample
    expect(
      resolveCanonicalPublicSampleIdForHistoryItem({
        id: "a1234567890abcdef1234567890abcdef",
        sampleId: null,
        title: legacySampleEnv.title,
        originalInput: legacySampleEnv.problem_statement ?? null,
        envelope: legacySampleEnv,
      }),
    ).toBeNull();

    // A saved copy of an unlisted sample is that sample when the row says so (own id or bundle key), so it gets the
    // current bundled scene too; a learner's own submission of the same wording stays the learner's.
    const coneText = sampleMetaById("non-thiet-dien-truc")!.problemText;
    const cone = { title: "Thiết diện qua trục của hình nón", envelope: { ...envelope("generic.semantic_program", { spec_version: "1.0" }, "Thiết diện qua trục của hình nón"), problem_statement: coneText } };
    expect(resolveCanonicalPublicSampleIdForHistoryItem({ ...cone, id: "h_other", sampleId: "non-thiet-dien-truc", originalInput: null })).toBe("non-thiet-dien-truc");
    expect(resolveCanonicalPublicSampleIdForHistoryItem({ ...cone, id: "hzcl43p", sampleId: null, originalInput: null })).toBe("non-thiet-dien-truc");
    expect(resolveCanonicalPublicSampleIdForHistoryItem({ ...cone, id: "hzcl43p", sampleId: null, originalInput: coneText })).toBeNull();
    const reworded = { ...cone, envelope: { ...cone.envelope, problem_statement: "Hình nón của em, em viết đề khác." } };
    expect(resolveCanonicalPublicSampleIdForHistoryItem({ ...reworded, id: "hzcl43p", sampleId: null, originalInput: null })).toBeNull();

    // sampleId persists cleanly across put() -> list() -> updateInPlace()
    const store = createHistoryStore(memoryStorage());
    const rec = store.record(legacySampleEnv, null, "h_old_6step_hash");
    store.updateInPlace?.(rec.id, { sampleId: "khoang-cach-diem-mat-phang-nghieng" });
    expect(store.list()[0]?.sampleId).toBe("khoang-cach-diem-mat-phang-nghieng");

    // Concurrent guest local refreshes single-flight to a single POST /api/history/refresh-local
    let guestFetchCount = 0;
    const fetchSpy = vi.spyOn(globalThis, "fetch").mockImplementation(async (input) => {
      guestFetchCount += 1;
      const url = typeof input === "string" ? input : input.toString();
      expect(url).toBe("/api/history/refresh-local");
      return new Response(
        JSON.stringify({
          status: "refreshed",
          cacheState: "hit",
          cacheVersion: "181",
          policyVersion: "181:route-d:dyn:newhash12345",
          envelope: legacySampleEnv,
        }),
        { status: 200 },
      );
    });
    const guestItem = {
      id: "a_guest_01",
      simulationId: "generic.semantic_program",
      originalInput: "Cho tứ diện đều S.ABC cạnh 6a. Tính bán kính mặt cầu nội tiếp tứ diện.",
      cacheVersion: "181",
      policyVersion: "181:route-d:dyn:000000000000",
    };
    const [g1, g2] = await Promise.all([
      refreshLocalGuestHistoryItem(guestItem),
      refreshLocalGuestHistoryItem(guestItem),
    ]);
    expect(guestFetchCount).toBe(1);
    expect(g1.ok).toBe(true);
    expect(g1.status).toBe("refreshed");
    expect(g1.policyVersion).toBe("181:route-d:dyn:newhash12345");
    expect(g2).toEqual(g1);
    fetchSpy.mockRestore();
  });
});

