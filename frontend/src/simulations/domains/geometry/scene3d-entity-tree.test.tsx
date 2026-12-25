/**
 * KHỐI THĂM DÒ — cây, ô soi, chọn hai chiều. **0 mạng, 0 LLM, 0 WebGL.**
 *
 * ─── VÌ SAO KHÔNG DÙNG `fireEvent` ──────────────────────────────────────
 *
 * Kho này **không có** `@testing-library/react`, không có jsdom: mọi test
 * component đi qua `renderToString`. §11 của chỉ thị nói thẳng — đừng cài cả
 * một bộ hạ tầng test chỉ để tick vài ca. Nên phần "quyết định" được TÁCH RA
 * thành hàm thuần (`semanticTree`, `entitiesPresentAt`, `select`, `isolate`,
 * `visualTransformOf`) và kiểm thẳng ở đó, còn ở đây kiểm CẤU TRÚC đã dựng
 * ra và các ràng buộc đọc được từ mã nguồn.
 *
 * Phần duy nhất không kiểm tự động được: bấm chuột thật vào một mặt trong
 * khung 3D (cần WebGL + raycast). Nó khai là MANUAL_UI_DEMO, không tính là
 * test tự động.
 */
import { describe, expect, it } from "vitest";
import { readFileSync } from "node:fs";
import type { Scene3D } from "./scene3d-model";
import { objectsAt, quantityChoices } from "./scene3d-model";
import { hasHiddenByDefault, quantitySources } from "./scene3d-annotations";
import {
  entitiesPresentAt,
  faceId,
  withSubEntities,
} from "./scene3d-subentities";
import {
  hide,
  isolate,
  reset,
  select,
  selectableIds,
  semanticTree,
  taoTrangThai,
} from "./interaction-state";

const CANH: Scene3D = {
  objects: [
    { id: "A", label: "A", type: "point3", render: "point_marker", origin: "free",
      producer: null, depends: [], xyz: ["0", "0", "0"], parent: "chop",
      display_group: ["given"], source: { assumption: "chọn A làm gốc" } },
    { id: "B", label: "B", type: "point3", render: "point_marker", origin: "free",
      producer: null, depends: [], xyz: ["1", "0", "0"], parent: "chop",
      display_group: ["given"], source: { fact_id: "ab_length" } },
    { id: "C", label: "C", type: "point3", render: "point_marker", origin: "free",
      producer: null, depends: [], xyz: ["0", "1", "0"], parent: "chop",
      display_group: ["given"], source: {} },
    { id: "S", label: "S", type: "point3", render: "point_marker", origin: "free",
      producer: null, depends: [], xyz: ["0", "0", "1"], parent: "chop",
      display_group: ["given"], source: {} },
    { id: "chop", label: "S.ABC", type: "solid", render: "mesh", origin: "derived",
      producer: "construct_solid", depends: ["A", "B", "C", "S"],
      vertices: [["0", "0", "0"], ["1", "0", "0"], ["0", "1", "0"], ["0", "0", "1"]],
      vertex_ids: ["A", "B", "C", "S"],
      faces: [[0, 1, 2], [0, 1, 3], [1, 2, 3], [0, 2, 3]],
      parent: null, display_group: ["solid"], source: {} },
    { id: "V", label: "V", type: "quantity", render: "readout", origin: "derived",
      producer: "measure.volume", depends: ["chop"], value: "1/6",
      parent: null, display_group: ["measurement"], source: {} },
  ],
  events: [
    { step_index: 0, action: "INIT", object: null, depends: [], explanation: "Đặt hệ trục." },
    { step_index: 1, action: "CREATE", object: "chop", depends: ["A", "B", "C", "S"], explanation: "Dựng khối." },
    { step_index: 2, action: "MEASURE", object: "V", depends: ["chop"], explanation: "Đo thể tích." },
  ],
  free_objects: ["A", "B", "C", "S"],
};
const day = () => withSubEntities(CANH);

// ══ CÂY PHÂN RÃ — nay là NGĂN KÉO GỌI THEO NHU CẦU ════════════════════
//
// Bản trước đòi cây có mặt trong HTML ngay từ đầu. Wave xưởng đổi điều đó có
// chủ đích: cây là bảng gọi ra khi cần, nên mặc định nó KHÔNG dựng — đó là
// cách khung 3D lấy lại phần màn hình mà một sidebar luôn mở đang chiếm.
//
// Nội dung cây vẫn phải đúng, nên phép kiểm chuyển sang `semanticTree` —
// hàm THUẦN mà chính component gọi. Kiểm ở đó là kiểm cùng một sự thật, chỉ
// không phải qua một cú bấm mà `renderToString` không làm được.
describe("cây phân rã: dữ liệu đủ, nhưng gọi ra mới hiện", () => {
  const cay = () => semanticTree(day());

  /* W17 · §15.4 / U-W17-1: hai công tắc nằm trong THANH CHIP có sẵn (không thêm nút nổi
   * che hình), là nút bật/tắt thật (`aria-pressed`), và BẬT mặc định. Cảnh của test mang nhãn
   * của cả hai loại — DESIGN_BRIEF §3.2: không có gì để bật thì công tắc VẮNG MẶT (Task 6). */
  const CANH_CO_SO_DO: Scene3D = {
    ...CANH,
    free_objects: ["A", "B", "C", "S", "AB_length"],
    objects: [
      ...CANH.objects.map((o) => (o.id === "V" ? { ...o, annotation: {
        kind: "volume" as const, category: "result" as const, subject_ids: ["chop"], anchor: "solid" as const } } : o)),
      { id: "AB_length", label: "AB", notation: "AB", type: "quantity", render: "readout", origin: "free",
        producer: null, depends: [], value: "1", parent: null, display_group: ["given", "measurement"],
        source: {}, annotation: { kind: "length", category: "measurement", subject_ids: ["A", "B"],
          anchor: "segment" } },
    ],
  };

  /* W18 · §16.5 (thay U-W17-1): MỘT công tắc «Hiện tất cả», TẮT mặc định — mặc định hình chỉ mang
   * tên điểm và dữ kiện đề cho; đáp số và trung gian hiện khi chọn. Công tắc chỉ có mặt khi có nhãn
   * mà mặc định đang ẩn (DESIGN_BRIEF §3.2). */

  it("chỉ có dữ kiện (mặc định đã hiện hết) hoặc không có nhãn ⇒ không có công tắc", () => {
    const chiDuKien: Scene3D = { ...CANH_CO_SO_DO,
      objects: CANH_CO_SO_DO.objects.map((o) => (o.id === "V" ? { ...o, annotation: undefined } : o)) };
    expect(hasHiddenByDefault(withSubEntities(chiDuKien))).toBe(false);
    expect(hasHiddenByDefault(day())).toBe(false);
  });

  it("cây có đủ hạng mục Điểm, Cạnh, Mặt", () => {
    const nhan = new Set<string>();
    const di = (ns: ReturnType<typeof semanticTree>) => {
      for (const n of ns) { nhan.add(n.label); di(n.children); }
    };
    di(cay());
    for (const t of ["Điểm", "Cạnh", "Mặt"]) expect(nhan.has(t)).toBe(true);
  });

  it("bốn mặt và sáu cạnh là thực thể RIÊNG, chọn được từng cái", () => {
    const ids = selectableIds(cay());
    // 4 điểm + 1 khối + 1 đại lượng + 4 mặt + 6 cạnh = 16
    expect(ids).toHaveLength(16);
    expect(new Set(ids).size).toBe(16);
  });

  it("KHÔNG dựng hạng mục rỗng", () => {
    const nhan: string[] = [];
    const di = (ns: ReturnType<typeof semanticTree>) => {
      for (const n of ns) { nhan.push(n.label); di(n.children); }
    };
    di(cay());
    expect(nhan).not.toContain("Thiết diện");
  });

  it("cây và cảnh dày khớp nhau: mọi thực thể có đúng một nút", () => {
    const ids = day().objects.map((o) => o.id);
    expect(new Set(ids).size).toBe(ids.length);
    expect(selectableIds(cay()).sort()).toEqual([...ids].sort());
  });
});

// ══ MỘT THẨM QUYỀN CHỌN ══════════════════════════════════════════════
describe("một thẩm quyền chọn", () => {

  it("chọn là phép THUẦN — đổi id thì id cũ thôi được chọn", () => {
    const a = select(taoTrangThai(), "A");
    const b = select(a, faceId("chop", 1));
    expect(a.selected_id).toBe("A");
    expect(b.selected_id).toBe("chop::face:1");
  });
});

// ══ PHÁT LẠI — mặt có mặt cùng lúc với khối cha ══════════════════════
describe("bước dựng quyết định cái gì bấm được", () => {
  it("bước 0: khối và mặt của nó CHƯA có", () => {
    const co = entitiesPresentAt(day(), 0, objectsAt);
    expect(co.has("A")).toBe(true);
    expect(co.has("chop")).toBe(false);
    expect(co.has(faceId("chop", 0))).toBe(false);
  });

  it("bước 1: khối và MỌI mặt/cạnh của nó cùng có", () => {
    const co = entitiesPresentAt(day(), 1, objectsAt);
    expect(co.has("chop")).toBe(true);
    for (let i = 0; i < 4; i++) expect(co.has(faceId("chop", i))).toBe(true);
  });

  it("KHÔNG có timeline thứ hai: mặt không tự sinh sự kiện", () => {
    const ev = day().events;
    expect(ev).toHaveLength(CANH.events.length);
    expect(ev.some((e) => e.object?.includes("::"))).toBe(false);
  });
});

// ══ Ô SOI — đủ trả lời "vật này ở đâu ra" ════════════════════════════
describe("ô soi", () => {
  it("mặt biết cha và các đỉnh của nó", () => {
    const m = day().objects.find((o) => o.id === faceId("chop", 1))!;
    expect(m.parent).toBe("chop");
    expect(m.depends).toEqual(["A", "B", "S"]);
    expect(m.producer).toContain("face[1]");
  });

  it("điểm giữ được dữ kiện và giả thiết của đề", () => {
    const b = day().objects.find((o) => o.id === "B")!;
    expect(b.source!.fact_id).toBe("ab_length");
    const a = day().objects.find((o) => o.id === "A")!;
    expect(a.source!.assumption).toContain("gốc");
  });
});

// ══ THAO TÁC XEM KHÔNG ĐỔI DỮ LIỆU ═══════════════════════════════════
describe("thao tác xem là phép thuần trên trạng thái nhìn", () => {
  it("cô lập rồi về mặc định ⇒ đúng trạng thái đầu", () => {
    let s = select(taoTrangThai(), faceId("chop", 1));
    s = isolate(s, [faceId("chop", 1), "A", "B", "S"]);
    s = hide(s, "C");
    expect(reset()).toEqual(taoTrangThai());
  });

  it("dựng cây hai lần cho cùng kết quả (tất định)", () => {
    expect(semanticTree(day())).toEqual(semanticTree(day()));
  });
});

/* ══ W18 · §16.6 — MỘT NƠI GIẢI THÍCH ══════════════════════════════════════════════════════
 * Ô soi là bảng chi tiết của vật đang chọn (công thức, dữ kiện số, phụ thuộc). Lời giải đầy đủ thu
 * gọn mặc định; khi nó mở thì ô soi bỏ khối công thức — không hai bản sao cùng lúc. Mục Kết quả
 * (luôn hiện) chỉ mang `ký hiệu = giá trị` khi lời giải thu gọn. `same_as`: một dòng. */
const P18 = (id: string, xyz: [string, string, string]) => ({
  id, label: id, notation: id, type: "point3", render: "point_marker", origin: "free", producer: null,
  depends: [], xyz, parent: null, display_group: ["given"], source: {} });
const CANH_LG = {
  objects: [
    P18("A", ["0", "0", "0"]), P18("B", ["3", "0", "0"]), P18("C", ["0", "4", "0"]), P18("D", ["0", "0", "5"]),
    { id: "khoi", label: "Khối ABCD", notation: "ABCD", type: "solid", render: "mesh", origin: "derived",
      producer: "construct_solid", depends: ["A", "B", "C", "D"], vertex_ids: ["A", "B", "C", "D"],
      vertices: [["0", "0", "0"], ["3", "0", "0"], ["0", "4", "0"], ["0", "0", "5"]],
      faces: [[0, 1, 2], [0, 1, 3], [1, 2, 3], [0, 2, 3]], parent: null, display_group: ["solid"], source: {} },
    { id: "AB_length", label: "AB", notation: "AB", type: "quantity", render: "readout", origin: "free",
      producer: null, depends: [], value: "3", exact: { kind: "rational", value: "3" }, parent: null,
      display_group: ["given"], source: {},
      annotation: { kind: "length", category: "measurement", role: "given", subject_ids: ["A", "B"], anchor: "segment" } },
    { id: "h", label: "Chiều cao", notation: "h", type: "quantity", render: "readout", origin: "derived",
      producer: "measure.distance", depends: ["A", "B"], value: "3", exact: { kind: "rational", value: "3" },
      parent: null, display_group: ["measurement"], source: {},
      annotation: { kind: "length", category: "measurement", role: "intermediate", subject_ids: ["A", "B"],
        anchor: "segment", same_as: "AB_length" } },
    { id: "V", label: "Thể tích ABCD", notation: "V", type: "quantity", render: "readout", origin: "derived",
      producer: "measure.volume", depends: ["khoi", "AB_length"], value: "10", exact: { kind: "rational", value: "10" },
      parent: null, display_group: ["target"], source: {},
      dependency_edges: [{ source_id: "AB_length", relation: "numerical" }],
      formula: { text: "V = 10/3 · AB = 10", references: [{ entity_id: "AB_length", display_label: "AB" }] },
      annotation: { kind: "volume", category: "result", role: "result", subject_ids: ["khoi"], anchor: "solid" } },
  ],
  events: [
    { step_index: 0, action: "INIT", object: null, depends: [], explanation: "Dữ kiện.", semantic_kind: "EXPLANATION" },
    { step_index: 1, action: "CREATE", object: "khoi", depends: ["A", "B", "C", "D"], explanation: "Dựng khối.",
      semantic_kind: "GEOMETRY_CONSTRUCTION" },
    { step_index: 2, action: "MEASURE", object: "h", depends: ["A", "B"], explanation: "Đo h.", semantic_kind: "MEASUREMENT" },
    { step_index: 3, action: "MEASURE", object: "V", depends: ["khoi"], explanation: "Tính V.", semantic_kind: "MEASUREMENT" },
    { step_index: 4, action: "MEASURE", object: "V", depends: ["khoi"], explanation: "Kết luận.", semantic_kind: "FINAL_RESULT" },
  ],
  free_objects: ["A", "B", "C", "D", "AB_length"],
} as unknown as Scene3D;

describe("một nơi giải thích (§16.6)", () => {
  /* W05 · E: thẻ lời giải dưới mô phỏng ĐÃ GỠ — hai ca "thu gọn mặc định" / "mở ⇒ công thức về lời giải" nói về nó
     và đi cùng nó. Bất biến còn lại: ô soi là nơi DUY NHẤT mang công thức (`scene3d-focus-mode.test.tsx`), và
     `same_as` không đẻ mục thứ hai ở bảng «Đại lượng». */
  it("same_as: đại lượng đo lại đúng dữ kiện không có mục thứ hai ở «Đại lượng»", () => {
    const q = quantityChoices(CANH_LG, 4);
    const moi = [...q.results, ...q.steps, ...q.givens];
    expect(moi).toContain("AB_length");
    expect(moi).not.toContain("h");
  });

  it("nguồn của một đại lượng (cho ô soi): dữ kiện số trong chuỗi và đầu vào trực tiếp — do backend phát", () => {
    expect(quantitySources(CANH_LG, "V")).toEqual({ givens: ["AB_length"], inputs: ["AB_length"] });
    expect(quantitySources(CANH_LG, "AB_length")).toEqual({ givens: [], inputs: [] });
  });

  it("nhãn số đo bấm được: lớp nhãn không còn aria-hidden, mỗi nhãn là role=button có tabIndex, nghe bằng listener (không JSX onClick)", () => {
    const view = readFileSync(new URL("./scene3d-view.tsx", import.meta.url), "utf8");
    const lop = view.slice(view.indexOf('className="geo3d-so-do-lop"'), view.indexOf("</div>", view.indexOf('className="geo3d-so-do-lop"')));
    expect(lop).not.toContain('aria-hidden="true"');
    expect(lop).toContain('role="button"');
    expect(lop).toContain("tabIndex={0}");
    expect(view).toMatch(/addEventListener\("keydown"/);
  });
});
