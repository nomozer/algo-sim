/**
 * W17 · §15.4 — SỐ ĐO TRÊN HÌNH: hợp đồng gắn đối tượng do backend sở hữu.
 *
 * Frontend chỉ đọc `annotation` (kind · category · subject_ids · anchor) mà backend phát cho
 * một đại lượng, và luật khả dụng của lớp lời giải (`solutionAt`). Nó không bao giờ suy chủ thể
 * từ tên biến (`AB_length`) và không tự tính giá trị.
 */
import { describe, expect, it, vi } from "vitest";
import advancedSamplesRaw from "../../../data/advanced-geometry-samples.json";
import geometrySamplesRaw from "../../../data/geometry-samples.json";
import {
  attachHybridViewToScene, certifiedCuttingPlaneDistanceGivens, certifiedHybridGivenDimensions, formatValueWithSymbolicUnit,
  ghiChuGiaTriDung, phanTichToanHocCuaCanh, registerExactSceneOrigin, registerExplorationOriginScene,
  resolveSceneLengthUnit, type Scene3D,
} from "./scene3d-model";
import { canonicalizeExplorationOverrides, evaluateExplorationScene, updateSubEntitiesIncremental } from "./scene3d-exploration";
import { buildPedagogicalConstructionPlan, resolveStepVisualRoles } from "./scene3d-semantic-policy";
import { withSubEntities } from "./scene3d-subentities";
import { MAU_VAI_TRO } from "./scene3d-roles";
import { mauNhanChung, theoDoiVungChe } from "./scene3d-view";
import {
  annotationsAt, annotationAnchor, DEFAULT_ANNOTATION_VIEW, givenQuantitiesSummary, NEO_TOI_DA, placeAnnotationLabels, projectionWitnessesAt,
  witnessesShown,
} from "./scene3d-annotations";

/** W18: "Hiện tất cả" — cùng tập nhãn khả dụng mà W17 hiện khi cả hai công tắc bật. */
const TAT_CA = { showAll: true };

const P = (id: string, xyz: [string, string, string]) => ({
  id, label: `Điểm ${id}`, notation: id, type: "point3", render: "marker",
  origin: "free", producer: null, depends: [], xyz,
});

/** Lăng trụ thu nhỏ: AB = 3 (đề cho, có annotation), XY_length (đề cho, KHÔNG annotation —
 *  tên biến nói "đoạn XY" nhưng backend không gắn được), diện tích đáy (đo), thể tích (kết quả). */
const canh = (): Scene3D => ({
  free_objects: ["A", "B", "C", "AB_length", "XY_length"],
  objects: [
    P("A", ["0", "0", "0"]), P("B", ["3", "0", "0"]), P("C", ["0", "4", "0"]), P("D", ["0", "0", "5"]),
    { id: "day_ABC", label: "Đáy ABC", notation: "ABC", type: "polygon3", render: "mesh",
      origin: "derived", producer: "construct_polygon", depends: ["A", "B", "C"], vertex_ids: ["A", "B", "C"] },
    { id: "khoi", label: "Khối ABCD", notation: "ABCD", type: "solid", render: "mesh",
      origin: "derived", producer: "construct_solid", depends: ["A", "B", "C", "D"],
      vertex_ids: ["A", "B", "C", "D"], vertices: [], faces: [] },
    { id: "AB_length", label: "AB", notation: "AB", type: "quantity", render: "readout", origin: "free",
      producer: null, depends: [], value: "3", exact: { kind: "rational", value: "3" },
      annotation: { kind: "length", category: "measurement", subject_ids: ["A", "B"], anchor: "segment" } },
    { id: "XY_length", label: "XY", notation: "XY", type: "quantity", render: "readout", origin: "free",
      producer: null, depends: [], value: "7", exact: { kind: "rational", value: "7" } },
    { id: "dien_tich", label: "Diện tích ABC", notation: "S(ABC)", type: "quantity", render: "readout",
      origin: "derived", producer: "measure.area", depends: ["day_ABC"], value: "6",
      exact: { kind: "rational", value: "6" },
      annotation: { kind: "area", category: "measurement", subject_ids: ["day_ABC"], anchor: "region" } },
    { id: "the_tich", label: "Thể tích ABCD", notation: "V(ABCD)", type: "quantity", render: "readout",
      origin: "derived", producer: "measure.volume", depends: ["khoi", "dien_tich"], value: "10",
      exact: { kind: "rational", value: "10" },
      annotation: { kind: "volume", category: "result", subject_ids: ["khoi"], anchor: "solid" } },
  ],
  events: [
    { step_index: 0, action: "INIT", object: null, depends: [], explanation: "Dữ kiện.",
      semantic_kind: "EXPLANATION" },
    { step_index: 1, action: "CREATE", object: "day_ABC", depends: ["A", "B", "C"], explanation: "Đáy.",
      semantic_kind: "GEOMETRY_CONSTRUCTION" },
    { step_index: 2, action: "CREATE", object: "khoi", depends: ["day_ABC", "D"], explanation: "Khối.",
      semantic_kind: "GEOMETRY_CONSTRUCTION" },
    { step_index: 3, action: "MEASURE", object: "dien_tich", depends: ["day_ABC"], explanation: "Diện tích.",
      semantic_kind: "MEASUREMENT" },
    { step_index: 4, action: "MEASURE", object: "the_tich", depends: ["khoi"], explanation: "Thể tích.",
      semantic_kind: "MEASUREMENT" },
    { step_index: 5, action: "MEASURE", object: "the_tich", depends: ["khoi"], explanation: "Kết luận.",
      semantic_kind: "FINAL_RESULT" },
  ],
} as unknown as Scene3D);

const ids = (xs: { id: string }[]) => xs.map((x) => x.id).sort();
const CUOI = 5;

describe("số đo trên hình (§15.4)", () => {
  it("ẩn chữ đáp án không xoá annotation nguồn dùng dựng nhân chứng; không sửa payload", () => {
    const scene = canh();
    const before = JSON.stringify(scene);
    const view = { showAll: true, hiddenIds: new Set(["the_tich"]) };
    expect(annotationsAt(scene, CUOI, view, "the_tich")).toEqual(annotationsAt(scene, CUOI, TAT_CA, "the_tich"));
    expect(JSON.stringify(scene)).toBe(before);
  });
  it("chỉ đại lượng CÓ annotation của backend mới có nhãn — không suy từ tên biến", () => {
    const a = annotationsAt(canh(), CUOI, TAT_CA, null);
    expect(ids(a)).toEqual(["AB_length", "dien_tich", "the_tich"]);
    expect(a.map((x) => x.id)).not.toContain("XY_length");
  });

  it("chữ nhãn = ký hiệu = giá trị của payload; đơn vị chỉ khi payload có", () => {
    const a = annotationsAt(canh(), CUOI, TAT_CA, null);
    const chu = Object.fromEntries(a.map((x) => [x.id, x.text]));
    expect(chu).toEqual({ AB_length: "AB = 3", dien_tich: "S(ABC) = 6", the_tich: "V(ABCD) = 10" });
  });

  it("không lộ trước: tiến rồi lùi, nhãn chỉ có từ bước đại lượng khả dụng và chủ thể có mặt", () => {
    const theoBuoc = [0, 1, 2, 3, 4, 5].map((k) => ids(annotationsAt(canh(), k, TAT_CA, null)));
    const lui = [5, 4, 3, 2, 1, 0].map((k) => ids(annotationsAt(canh(), k, TAT_CA, null)));
    expect(theoBuoc.slice().reverse()).toEqual(lui);
    for (const [k, a] of theoBuoc.entries()) {
      if (k < 3) expect(a).not.toContain("dien_tich");
      if (k < 5) expect(a).not.toContain("the_tich");
    }
    expect(theoBuoc[5]).toContain("the_tich");
  });

  it("dữ kiện có từ đầu nhưng chủ thể chưa dựng ⇒ chưa có nhãn (tiêm lỗi FE3, W17 Task 7)", () => {
    const s = canh();
    s.free_objects = [...s.free_objects, "AD_length"];
    (s.objects as unknown as object[]).push({ id: "AD_length", label: "AD", notation: "AD", type: "quantity",
      render: "readout", origin: "free", producer: null, depends: [], value: "5", exact: { kind: "rational", value: "5" },
      annotation: { kind: "length", category: "measurement", subject_ids: ["A", "D"], anchor: "segment" } });
    (s.events[2] as unknown as { objects?: string[] }).objects = ["D"];
    // W2 · A: chỗ bám của nhãn AD là CẠNH AD của khối dựng ở bước 2 (backend phát `edge_ownership` cho khối);
    // điểm D có mặt thôi chưa đủ.
    (s.objects.find((o) => o.id === "khoi") as unknown as { edge_ownership: object[] }).edge_ownership = [
      { edge_id: "khoi::edge:A-D", endpoint_ids: ["A", "D"], adjacent_surface_ids: [] }];
    expect([0, 1, 2, 3].map((k) => annotationsAt(s, k, TAT_CA, null)
      .some((x) => x.id === "AD_length"))).toEqual([false, false, true, true]);
  });

  it("chọn chủ thể thì nhãn liên quan được ưu tiên", () => {
    const thuong = annotationsAt(canh(), CUOI, TAT_CA, null);
    const chon = annotationsAt(canh(), CUOI, TAT_CA, "day_ABC");
    const uu = (xs: { id: string; priority: number }[], id: string) => xs.find((x) => x.id === id)!.priority;
    expect(uu(chon, "dien_tich")).toBeGreaterThan(uu(thuong, "dien_tich"));
    expect(uu(chon, "AB_length")).toBe(uu(thuong, "AB_length"));
  });

  it("cặp điểm–đường: neo ở ĐIỂM của cặp — không tự dựng chân đường vuông góc ở phía trình bày", () => {
    // `scene3d.test.tsx` (5D): suy luận hình học (chân đường cao, giao tuyến, góc) CẤM ở frontend,
    // kể cả để đặt nhãn. "d(S, BD)" đứng cạnh S; vật không phải điểm thì không có neo ở đây.
    const s = canh();
    s.objects.push({ id: "BD", label: "Đường thẳng BD", notation: "BD", type: "line3", render: "line",
      origin: "derived", producer: "line_through", depends: ["B", "D"],
      point: ["3", "0", "0"], direction: ["-3", "0", "5"] } as never);
    expect(annotationAnchor(s, { anchor: "pair", subject_ids: ["BD", "C"] })).toEqual([0, 4, 0]);
    expect(annotationAnchor(s, { anchor: "pair", subject_ids: ["BD", "day_ABC"] })).toBeNull();
  });

  it("điểm neo: trung điểm đoạn, trọng tâm miền, trọng tâm khối — chỉ từ chủ thể backend chỉ", () => {
    const s = canh();
    const [ab, dt, v] = ["AB_length", "dien_tich", "the_tich"].map(
      (id) => annotationAnchor(s, annotationsAt(s, CUOI, TAT_CA, null).find((x) => x.id === id)!));
    expect(ab).toEqual([1.5, 0, 0]);
    expect(dt).toEqual([1, 4 / 3, 0]);
    expect(v).toEqual([0.75, 1, 1.25]);
  });
});

/* W18 · §16.5 — NHÃN TẬP TRUNG (thay U-W17-1). Mặc định: dữ kiện đề cho (`role = given`) khả dụng ở
 * bước đang xem. Chọn một đại lượng: nó + chuỗi số của nó (`tangNhanManh`: dữ kiện số, trung gian).
 * Chọn một vật: đại lượng có chủ thể là vật ấy. "Hiện tất cả": mọi nhãn khả dụng. Luật khả dụng và
 * "không lộ trước" giữ nguyên ở mọi chế độ. §16.6: `same_as` không có nhãn thứ hai. §16.7: nhân chứng. */
const canh18 = (): Scene3D => {
  const s = canh();
  const theoId = new Map(s.objects.map((o) => [o.id, o as unknown as Record<string, unknown>]));
  const vai = { AB_length: "given", dien_tich: "intermediate", the_tich: "result" } as const;
  for (const [id, r] of Object.entries(vai)) {
    const o = theoId.get(id)!;
    o.annotation = { ...(o.annotation as object), role: r };
  }
  theoId.get("dien_tich")!.dependency_edges = [{ source_id: "AB_length", relation: "numerical" }];
  theoId.get("the_tich")!.dependency_edges = [{ source_id: "dien_tich", relation: "numerical" }];
  theoId.get("dien_tich")!.depends = ["day_ABC", "AB_length"];
  (s.objects as unknown as object[]).push(
    // h đo lại đúng đoạn AB (cùng chủ thể với dữ kiện): backend gộp bằng `same_as`.
    { id: "h", label: "Chiều cao", notation: "h", type: "quantity", render: "readout", origin: "derived",
      producer: "measure.distance", depends: ["A", "B"], value: "3", exact: { kind: "rational", value: "3" },
      annotation: { kind: "length", category: "measurement", role: "intermediate", subject_ids: ["A", "B"],
        anchor: "segment", same_as: "AB_length" } },
    { id: "BD", label: "Đường thẳng BD", notation: "BD", type: "line3", render: "line", origin: "derived",
      producer: "construct_line", depends: ["B", "D"], point: ["3", "0", "0"], direction: ["-3", "0", "5"] },
    // d(C, BD): nhân chứng do backend phát — chân CHÍNH XÁC, frontend chỉ vẽ.
    { id: "d_C_BD", label: "Khoảng cách giữa C và BD", notation: "d(C, BD)", type: "quantity", render: "readout",
      origin: "derived", producer: "measure.distance", depends: ["C", "BD"], value: "4",
      exact: { kind: "rational", value: "4" },
      annotation: { kind: "distance", category: "measurement", role: "intermediate", subject_ids: ["C", "BD"],
        anchor: "witness", witness: { from: "C", foot: ["75/34", "0", "45/34"], on: "BD",
          marker: { u: ["-3", "0", "5"], v: ["-75/34", "4", "-45/34"] } } } },
  );
  s.events.push(
    { step_index: 6, action: "CREATE", object: "BD", depends: ["B", "D"], explanation: "Đường BD.",
      semantic_kind: "GEOMETRY_CONSTRUCTION" },
    { step_index: 7, action: "MEASURE", object: "h", depends: ["A", "B"], explanation: "h.",
      semantic_kind: "MEASUREMENT" },
    { step_index: 8, action: "MEASURE", object: "d_C_BD", depends: ["C", "BD"], explanation: "d.",
      semantic_kind: "MEASUREMENT" },
  );
  return s;
};
const CUOI18 = 8;

describe("nhãn tập trung (§16.5–16.7)", () => {
  it("mặc định chỉ dữ kiện đề cho — không đáp số, không đại lượng trung gian", () => {
    expect(DEFAULT_ANNOTATION_VIEW).toEqual({ showAll: false });
    expect(ids(annotationsAt(canh18(), CUOI18, DEFAULT_ANNOTATION_VIEW, null))).toEqual(["AB_length"]);
  });

  it("Hiện tất cả: mọi nhãn khả dụng; đáp số vẫn chỉ từ bước kết luận", () => {
    expect(ids(annotationsAt(canh18(), CUOI18, TAT_CA, null))).toEqual(["AB_length", "d_C_BD", "dien_tich", "the_tich"]);
    expect(ids(annotationsAt(canh18(), 4, TAT_CA, null))).not.toContain("the_tich");
  });

  it("chọn một đại lượng: nó và chuỗi số của nó (dữ kiện số, trung gian) — không hơn", () => {
    const a = annotationsAt(canh18(), CUOI18, DEFAULT_ANNOTATION_VIEW, "the_tich");
    expect(ids(a)).toEqual(["AB_length", "dien_tich", "the_tich"]);
    expect(a.find((x) => x.id === "the_tich")!.related).toBe(true);
    // chọn trước bước kết luận: đáp số vẫn chưa được lộ
    expect(ids(annotationsAt(canh18(), 4, DEFAULT_ANNOTATION_VIEW, "the_tich"))).not.toContain("the_tich");
  });

  it("chọn một vật: các đại lượng có chủ thể là vật ấy", () => {
    expect(ids(annotationsAt(canh18(), CUOI18, DEFAULT_ANNOTATION_VIEW, "day_ABC"))).toEqual(["AB_length", "dien_tich"]);
  });

  it("same_as: không có nhãn thứ hai; chọn nó là đưa nhãn của dữ kiện lên", () => {
    expect(ids(annotationsAt(canh18(), CUOI18, TAT_CA, null))).not.toContain("h");
    const a = annotationsAt(canh18(), CUOI18, DEFAULT_ANNOTATION_VIEW, "h");
    expect(ids(a)).toEqual(["AB_length"]);
    expect(a[0].related).toBe(true);
  });

  it("envelope v109 không có `role`: suy từ category và origin (dữ kiện vẫn hiện mặc định)", () => {
    const a = annotationsAt(canh(), CUOI, DEFAULT_ANNOTATION_VIEW, null);
    expect(ids(a)).toEqual(["AB_length"]);
  });

  it("nhân chứng: neo ở trung điểm đoạn từ điểm tới CHÂN backend phát", () => {
    const s = canh18();
    const d = annotationsAt(s, CUOI18, TAT_CA, null).find((x) => x.id === "d_C_BD")!;
    const p = annotationAnchor(s, d)!;
    [75 / 68, 2, 45 / 68].forEach((v, i) => expect(p[i]).toBeCloseTo(v, 12));
  });

  it("nhân chứng chỉ được vẽ khi nhãn khoảng cách của nó đang hiện", () => {
    const s = canh18();
    expect(witnessesShown(s, annotationsAt(s, CUOI18, DEFAULT_ANNOTATION_VIEW, null))).toEqual([]);
    const w = witnessesShown(s, annotationsAt(s, CUOI18, DEFAULT_ANNOTATION_VIEW, "d_C_BD"));
    expect(w.map((x) => x.id)).toEqual(["d_C_BD"]);
    expect(w[0].vai).toBe("khoang_cach");
    expect(w[0].from).toEqual([0, 4, 0]);
    [75 / 34, 0, 45 / 34].forEach((v, i) => expect(w[0].foot[i]).toBeCloseTo(v, 12));
    expect(w[0].u).toEqual([-3, 0, 5]);
  });
});

/* §15.5 — luật HỘP NHÃN mà bộ đo trình duyệt kiểm: trong khung, không đè nhãn điểm/nút điều khiển,
 * điểm gần nhất của hộp cách điểm neo chiếu ≤ 24 px. Hàm thuần: vị trí px vào, hộp ra. */
describe("đặt nhãn số đo (§15.5)", () => {
  const KHUNG = { w: 400, h: 300 };
  const n = (id: string, ax: number, ay: number, priority = 1) => ({ id, ax, ay, w: 60, h: 18, priority });
  const gan = (r: { x: number; y: number; w: number; h: number }, ax: number, ay: number) =>
    Math.hypot(Math.max(r.x - ax, 0, ax - r.x - r.w), Math.max(r.y - ay, 0, ay - r.y - r.h));

  it("khung trống ⇒ nhãn nằm ngay TRÊN điểm neo", () => {
    expect(placeAnnotationLabels([n("a", 200, 150)], [], KHUNG).get("a")).toEqual({ x: 170, y: 126, w: 60, h: 18 });
  });

  it("chỗ trên đã có nhãn điểm ⇒ xuống dưới, không đè", () => {
    const r = placeAnnotationLabels([n("a", 200, 150)], [{ x: 160, y: 120, w: 80, h: 26 }], KHUNG).get("a")!;
    expect(r.y).toBe(156);
  });

  it("điểm neo sát mép ⇒ hộp kẹp vào trong khung mà vẫn gần neo", () => {
    const r = placeAnnotationLabels([n("a", 4, 150)], [], KHUNG).get("a")!;
    expect(r.x).toBeGreaterThanOrEqual(0);
    expect(gan(r, 4, 150)).toBeLessThanOrEqual(NEO_TOI_DA);
  });

  it("bốn phía đã kín ⇒ thử bốn góc (lượt trình duyệt T7: S(ABC) kẹp giữa AB = 3 và AC = 4 bị ẩn)", () => {
    const hai = [{ x: 135, y: 135, w: 50, h: 18 }, { x: 215, y: 140, w: 50, h: 20 }];
    const r = placeAnnotationLabels([n("a", 200, 150)], hai, KHUNG).get("a");
    expect(r).toEqual({ x: 134, y: 156, w: 60, h: 18 });
    expect(gan(r!, 200, 150)).toBeLessThanOrEqual(NEO_TOI_DA);
  });

  it("tám chỗ sát neo đều chạm ⇒ lùi ra vòng xa hơn, vẫn ≤ 24 px (lượt xác nhận T7: S(ABC) chạm AB = 3 nửa px)", () => {
    const n85 = { id: "a", ax: 200, ay: 150, w: 85, h: 20, priority: 1 };
    const hai = [{ x: 110, y: 136, w: 52, h: 20.5 }, { x: 230, y: 140, w: 52, h: 20 }];
    const r = placeAnnotationLabels([n85], hai, KHUNG).get("a");
    expect(r).toEqual({ x: 157.5, y: 162, w: 85, h: 20 });
    expect(gan(r!, 200, 150)).toBe(12);
  });

  it("không còn chỗ trong 24 px ⇒ ẩn — nhãn không bao giờ trôi xa vật nó gọi tên", () => {
    expect(placeAnnotationLabels([n("a", 200, 150)], [{ x: 0, y: 0, w: 400, h: 300 }], KHUNG).size).toBe(0);
  });

  it("điểm neo ngoài khung ⇒ không đặt", () => {
    expect(placeAnnotationLabels([n("a", -10, 150), n("b", 200, 320)], [], KHUNG).size).toBe(0);
  });

  it("ưu tiên cao đặt trước; nhãn sau tránh nhãn trước", () => {
    const m = placeAnnotationLabels([n("thap", 200, 150, 1), n("cao", 200, 150, 5)], [], KHUNG);
    expect(m.get("cao")!.y).toBe(126);
    expect(m.get("thap")!.y).toBe(156);
  });
});

/* Review I1 — điểm dựng bằng hình chiếu vuông góc mang đoạn vuông góc PHỤ + ký hiệu tại CHÂN do backend phát
 * (`perpendicular_witness`). Hiện đúng khi điểm chiếu đã có mặt ở bước đang xem (bất biến #31). */
describe("nhân chứng hình chiếu (review I1)", () => {
  const canhChieu = (): Scene3D => ({
    free_objects: ["A", "B", "C", "S"],
    objects: [
      P("A", ["0", "0", "0"]), P("B", ["1", "0", "0"]), P("C", ["0", "1", "0"]), P("S", ["0", "0", "1"]),
      // K = hình chiếu CHÍNH XÁC của A lên (BCS): x + y + z = 1 ⇒ (1/3, 1/3, 1/3); `u` = B − K nằm trong mặt phẳng.
      // (Bản trước dùng K = (3/8, 3/8, 1/4): thuộc mặt phẳng nhưng AK không ⊥ nó, và u·v ≠ 0 — cổng
      // `scene3d-witness-gate` nay từ chối đúng nhân chứng sai ấy.)
      { ...P("K", ["1/3", "1/3", "1/3"]), origin: "derived", producer: "construct_point", depends: ["A"],
        perpendicular_witness: { from: "A", foot: ["1/3", "1/3", "1/3"], on: "derived_K_plane",
          marker: { u: ["2/3", "-1/3", "-1/3"], v: ["-1/3", "-1/3", "-1/3"] } } },
    ],
  } as unknown as Scene3D);

  it("điểm chiếu chưa có mặt ở bước này ⇒ không vẽ đoạn vuông góc", () => {
    expect(projectionWitnessesAt(canhChieu(), new Set(["A", "B", "C", "S"]))).toEqual([]);
  });

  it("ẩn điểm gốc hoặc chân thì không để lại nhân chứng của điểm đã ẩn", () => {
    expect(projectionWitnessesAt(canhChieu(), new Set(["B", "C", "S", "K"]))).toEqual([]);
    expect(projectionWitnessesAt(canhChieu(), new Set(["A", "B", "C", "S"]))).toEqual([]);
  });

  it("đoạn vuông góc của hình chiếu là ĐƯỜNG PHỤ, không mang xanh 'đang xét' (W12) — chỉ nhân chứng khoảng cách mới mang", () => {
    const [w] = projectionWitnessesAt(canhChieu(), new Set(["A", "B", "C", "S", "K"]));
    expect(w.vai).toBe("hinh_chieu");
    expect(mauNhanChung("hinh_chieu")).not.toBe(MAU_VAI_TRO.dich);
    expect(mauNhanChung("hinh_chieu")).not.toBe(MAU_VAI_TRO.moi_dung);
    expect(mauNhanChung("khoang_cach")).toBe(MAU_VAI_TRO.dich);
  });

  it("điểm chiếu có mặt ⇒ đoạn từ điểm gốc tới chân, ký hiệu dựng tại CHÍNH chân backend phát", () => {
    const [w, ...con] = projectionWitnessesAt(canhChieu(), new Set(["A", "B", "C", "S", "K"]));
    expect(con).toEqual([]);
    expect(w.id).toBe("perpendicular:K");
    expect(w.from).toEqual([0, 0, 0]);
    expect(w.foot).toEqual([1 / 3, 1 / 3, 1 / 3]);
    expect(w.u).toEqual([2 / 3, -1 / 3, -1 / 3]);
    expect(w.v).toEqual([-1 / 3, -1 / 3, -1 / 3]);
  });

  it("đại lượng khoảng cách neo vào đoạn nhân chứng hình chiếu (d(A, K)) hiện nhãn khi điểm chiếu K và đoạn vuông góc đã có mặt", () => {
    const s = canhChieu();
    s.objects.push({
      id: "d_A_K", label: "Khoảng cách giữa A và K", notation: "d(A, K)", type: "quantity", render: "readout",
      origin: "derived", producer: "measure.distance", depends: ["A", "K"], value: "√3/3",
      exact: { kind: "radical", coefficient: "1/3", radicand: 3 },
      annotation: { kind: "length", category: "result", role: "result", subject_ids: ["A", "K"], anchor: "segment" },
    } as never);
    s.events = [
      { step_index: 0, action: "INIT", object: null, depends: [], explanation: "Đầu.", semantic_kind: "EXPLANATION" },
      { step_index: 1, action: "CREATE", object: "K", depends: ["A"], explanation: "Dựng K.", semantic_kind: "GEOMETRY_CONSTRUCTION" },
      { step_index: 2, action: "MEASURE", object: "d_A_K", depends: ["A", "K"], explanation: "Kết luận.", semantic_kind: "FINAL_RESULT" },
    ];
    // Bước 0 (K chưa dựng): chưa hiện
    expect(annotationsAt(s, 0, TAT_CA, "d_A_K")).toEqual([]);
    // Bước 2 (K đã dựng kèm perpendicular_witness từ A, và d_A_K đã kết luận): hiện nhãn d(A, K) = √3/3
    const a = annotationsAt(s, 2, DEFAULT_ANNOTATION_VIEW, "d_A_K");
    expect(a.map((x) => x.id)).toEqual(["d_A_K"]);
    expect(a[0].text).toBe("d(A, K) = √3/3");
  });

  it("đại lượng khoảng cách kết quả có witness trên mặt phẳng (không có point3 chân riêng) hiện đoạn vuông góc ở bước kết luận", () => {
    const s: Scene3D = {
      free_objects: ["A", "B", "S"],
      objects: [
        P("A", ["0", "0", "0"]), P("B", ["1", "0", "0"]), P("S", ["0", "0", "1"]),
        { ...P("M", ["1/2", "1/2", "1/2"]), origin: "derived" },
        { id: "mp_SAB", label: "Mặt phẳng (SAB)", type: "plane3", render: "surface", origin: "derived", depends: ["S", "A", "B"] },
        {
          id: "kq_q", label: "Khoảng cách từ M đến (SAB)", notation: "d(M, (SAB))", type: "quantity", render: "readout",
          origin: "derived", producer: "measure.distance", depends: ["M", "mp_SAB"], value: "1",
          annotation: {
            kind: "distance", category: "result", role: "result", subject_ids: ["M", "mp_SAB"], anchor: "witness",
            witness: { from: "M", foot: ["1/2", "0", "1/2"], on: "mp_SAB", marker: { u: ["-1/2", "0", "1/2"], v: ["0", "1/2", "0"] } },
          },
        },
      ],
      events: [
        { step_index: 0, action: "INIT", object: null, depends: [], explanation: "Đầu.", semantic_kind: "EXPLANATION" },
        { step_index: 1, action: "CREATE", object: "mp_SAB", depends: ["S", "A", "B"], explanation: "Mặt phẳng.", semantic_kind: "GEOMETRY_CONSTRUCTION" },
        { step_index: 2, action: "MEASURE", object: "kq_q", depends: ["M", "mp_SAB"], explanation: "Kết luận.", semantic_kind: "FINAL_RESULT" },
      ],
    } as unknown as Scene3D;
    const present = new Set(["A", "B", "S", "M", "mp_SAB", "kq_q"]);
    expect(projectionWitnessesAt(s, present, 1)).toEqual([]);
    const [w] = projectionWitnessesAt(s, present, 2);
    expect(w.id).toBe("perpendicular:kq_q");
    expect(w.vai).toBe("hinh_chieu");
    expect(w.from).toEqual([0.5, 0.5, 0.5]);
    expect(w.foot).toEqual([0.5, 0, 0.5]);
  });

  it("P2-5: nhãn số đo neo tại trung điểm đoạn nhân chứng dốc đứng tránh đè lên chính đoạn nét đứt MH khi có hộp cản dọc đoạn", () => {
    const tx = 200, ty = 150, fx = 200, fy = 230;
    const mx = (tx + fx) / 2, my = (ty + fy) / 2;
    const d = Math.hypot(fx - tx, fy - ty);
    const ux = ((fx - tx) / d) * 10, uy = ((fy - ty) / d) * 10;
    const chan = [
      { x: fx - 8, y: fy - 8, w: 16, h: 16 },
      { x: mx + ux - 2, y: my + uy - 2, w: 4, h: 4 },
      { x: mx - ux - 2, y: my - uy - 2, w: 4, h: 4 },
    ];
    const dat = placeAnnotationLabels(
      [{ id: "d_M_H", ax: mx, ay: my, w: 96, h: 22, priority: 12 }],
      chan,
      { w: 600, h: 400 },
    );
    const r = dat.get("d_M_H");
    expect(r).toBeDefined();
    // Hộp nhãn phải nằm lệch sang bên phải hoặc bên trái đoạn đứng x = 200, không cắt qua x = 200
    expect(r!.x >= 206 || r!.x + r!.w <= 194).toBe(true);
  });

  it("BC ⊥ (SAB): chữ '⊥'/'90°' của một đại lượng KHÔNG đủ để vẽ dấu — cần nhân chứng backend, và có nó thì đúng 1 dấu tại B ở bước kết luận", () => {
    const s: Scene3D = {
      free_objects: ["A", "B", "C", "D", "S"],
      objects: [
        P("A", ["0", "0", "0"]),
        P("B", ["4", "0", "0"]),
        P("C", ["4", "3", "0"]),
        P("D", ["0", "3", "0"]),
        P("S", ["0", "0", "4"]),
        {
          id: "sab", label: "Mặt phẳng (SAB)", notation: "(SAB)", type: "plane3", render: "surface",
          origin: "derived", producer: "plane_through", depends: ["S", "A", "B"],
          point: ["0", "0", "0"], normal: ["0", "-1", "0"],
        },
        {
          id: "bc", label: "Cạnh BC", notation: "BC", type: "segment3", render: "segment",
          origin: "derived", producer: "segment", depends: ["B", "C"],
          endpoints: [["4", "0", "0"], ["4", "3", "0"]],
        },
        {
          id: "kl", label: "BC ⊥ (SAB)", notation: "BC ⊥ (SAB)", render: "non_visual",
          origin: "derived", producer: "perpendicular_check", depends: ["bc", "sab"], value: "90°",
        } as never,
      ],
      events: [
        { step_index: 0, action: "INIT", object: null, depends: ["A", "B", "C", "D", "S"], explanation: "Đầu." },
        { step_index: 1, action: "CREATE", object: "sab", depends: ["S", "A", "B"], explanation: "Xét (SAB)." },
        { step_index: 2, action: "CREATE", object: "bc", depends: ["B", "C"], explanation: "Xét BC." },
        { step_index: 3, action: "MEASURE", object: "kl", depends: ["bc", "sab"], explanation: "Kết luận BC ⊥ (SAB)." },
      ],
    } as unknown as Scene3D;
    const presentStep1 = new Set(["A", "B", "C", "D", "S", "sab"]);
    const presentStep2 = new Set(["A", "B", "C", "D", "S", "sab", "bc"]);
    const presentStep3 = new Set(["A", "B", "C", "D", "S", "sab", "bc", "kl"]);
    // Bước 1 (chưa dựng BC) và Bước 2 (mới dựng BC, chưa tới bước kết luận BC ⊥ (SAB)): chưa sinh ký hiệu góc vuông
    expect(projectionWitnessesAt(s, presentStep1, 1)).toEqual([]);
    expect(projectionWitnessesAt(s, presentStep2, 2)).toEqual([]);
    // Owner 2026-10-26: frontend KHÔNG tự suy quan hệ từ chữ/giá trị — trước bản này nhánh `tuDuongMp` dựng dấu ở đây.
    expect(projectionWitnessesAt(s, presentStep3, 3)).toEqual([]);
    // Với nhân chứng BACKEND của phép đo (`quantity_annotations._goc_vuong`): đúng 1 dấu tại B, cạnh tới A và C.
    const co = structuredClone(s);
    co.events[3] = { ...co.events[3], semantic_kind: "FINAL_RESULT" } as never;
    Object.assign(co.objects.find((o) => o.id === "kl")!, {
      type: "quantity", render: "readout", display_group: ["target"],
      annotation: { kind: "angle", category: "result", role: "result", subject_ids: ["bc", "sab"], anchor: "witness",
        witness: { from: "C", foot: ["4", "0", "0"], on: "sab", relation: "line_perpendicular_plane",
          marker: { u: ["-4", "0", "0"], v: ["0", "3", "0"], u_to: "A" } } },
    });
    expect(projectionWitnessesAt(co, presentStep2, 2)).toEqual([]);
    const ws = projectionWitnessesAt(co, presentStep3, 3);
    expect(ws).toHaveLength(1);
    const [w] = ws;
    expect(w.foot).toEqual([4, 0, 0]);
    expect(w.uTo).toEqual([0, 0, 0]);
    expect(w.from).toEqual([4, 3, 0]);
  });

  it("không dùng phép chiếu đại số để giả tạo hướng vuông góc và không phát sinh dấu góc vuông giả cho đường nằm trong mặt phẳng, đường nghiêng, quan hệ chưa chứng nhận hoặc hình suy biến", () => {
    // 1. Phản ví dụ chiếu Gram-Schmidt: điểm S_lech = (0, 2, 4) khiến BS_lech = (-4, 2, 4) KHÔNG vuông góc với BC = (0, 3, 0).
    // Nếu dùng phép chiếu lên mặt phẳng vuông góc với BC sẽ tự tạo hướng (-4, 0, 4) và sinh dấu góc vuông giả.
    const canhLech: Scene3D = {
      free_objects: ["A", "B", "C", "S_lech"],
      objects: [
        P("A", ["0", "0", "0"]),
        P("B", ["4", "0", "0"]),
        P("C", ["4", "3", "0"]),
        P("S_lech", ["0", "2", "4"]),
        {
          id: "sab", label: "(SAB)", type: "plane3", render: "surface",
          origin: "derived", producer: "plane_through", depends: ["S_lech", "A", "B"],
          point: ["0", "0", "0"], normal: ["0", "-1", "0"],
        },
        {
          id: "bc", label: "BC", type: "line3", render: "line",
          origin: "derived", producer: "construct_line", depends: ["B", "C"],
          point: ["4", "0", "0"], direction: ["0", "3", "0"],
        },
        {
          id: "kl", label: "cos²(BC, (SAB))", type: "quantity", render: "readout",
          origin: "derived", producer: "measure.angle_cos_sq", depends: ["bc", "sab"], value: "0",
        },
      ],
      events: [
        { step_index: 0, action: "MEASURE", object: "kl", depends: ["bc", "sab"], explanation: "Kết luận." },
      ],
    } as unknown as Scene3D;
    expect(projectionWitnessesAt(canhLech, new Set(["A", "B", "C", "S_lech", "sab", "bc", "kl"]), 0)).toEqual([]);

    // 2. Đường nằm trong mặt phẳng (AB nằm trong (SAB)) và đường nghiêng (SC không vuông góc với (SAB)): không sinh dấu góc vuông
    const canhNghieng: Scene3D = {
      free_objects: ["A", "B", "C", "S"],
      objects: [
        P("A", ["0", "0", "0"]),
        P("B", ["2", "0", "0"]),
        P("C", ["2", "2", "0"]),
        P("S", ["0", "0", "4"]),
        {
          id: "sab", label: "(SAB)", type: "plane3", render: "surface",
          origin: "derived", producer: "construct_plane", depends: ["A", "B", "S"],
          point: ["0", "0", "4"], normal: ["0", "-8", "0"],
        },
        {
          id: "ab", label: "AB", type: "line3", render: "line",
          origin: "derived", producer: "construct_line", depends: ["A", "B"],
          point: ["0", "0", "0"], direction: ["2", "0", "0"],
        },
        {
          id: "sc", label: "SC", type: "line3", render: "line",
          origin: "derived", producer: "construct_line", depends: ["S", "C"],
          point: ["0", "0", "4"], direction: ["2", "2", "-4"],
        },
        {
          id: "goc_sc", label: "cos²(SC, (SAB))", type: "quantity", render: "readout",
          origin: "derived", producer: "measure.angle_cos_sq", depends: ["sc", "sab"], value: "1/6",
        },
      ],
      events: [
        { step_index: 0, action: "MEASURE", object: "goc_sc", depends: ["sc", "sab"], explanation: "Góc." },
      ],
    } as unknown as Scene3D;
    expect(projectionWitnessesAt(canhNghieng, new Set(["A", "B", "C", "S", "sab", "ab", "sc", "goc_sc"]), 0)).toEqual([]);

    // 3. Quan hệ chưa được chứng nhận (BC ⊥ (SAB) về tọa độ nhưng bài toán không có kết luận/chứng chỉ vuông góc giữa BC và (SAB))
    const canhChuaChungNhan: Scene3D = {
      free_objects: ["A", "B", "C", "S"],
      objects: [
        P("A", ["0", "0", "0"]),
        P("B", ["2", "0", "0"]),
        P("C", ["2", "2", "0"]),
        P("S", ["0", "0", "4"]),
        {
          id: "sab", label: "(SAB)", type: "plane3", render: "surface",
          origin: "derived", producer: "construct_plane", depends: ["A", "B", "S"],
          point: ["0", "0", "4"], normal: ["0", "-8", "0"],
        },
        {
          id: "bc", label: "BC", type: "line3", render: "line",
          origin: "derived", producer: "construct_line", depends: ["B", "C"],
          point: ["2", "0", "0"], direction: ["0", "2", "0"],
        },
      ],
      events: [
        { step_index: 0, action: "CREATE", object: "bc", depends: ["B", "C"], explanation: "Dựng BC." },
      ],
    } as unknown as Scene3D;
    expect(projectionWitnessesAt(canhChuaChungNhan, new Set(["A", "B", "C", "S", "sab", "bc"]), 0)).toEqual([]);

    // 4. Hình học suy biến: 3 điểm xác định mặt phẳng thẳng hàng (A, B, M cùng nằm trên trục Ox)
    const canhSuyBien: Scene3D = {
      free_objects: ["A", "B", "M", "C"],
      objects: [
        P("A", ["0", "0", "0"]),
        P("B", ["2", "0", "0"]),
        P("M", ["1", "0", "0"]),
        P("C", ["2", "2", "0"]),
        {
          id: "sab_suy_bien", label: "(ABM)", type: "plane3", render: "surface",
          origin: "derived", producer: "construct_plane", depends: ["A", "B", "M"],
          point: ["0", "0", "0"], normal: ["0", "-1", "0"],
        },
        {
          id: "bc", label: "BC", type: "line3", render: "line",
          origin: "derived", producer: "construct_line", depends: ["B", "C"],
          point: ["2", "0", "0"], direction: ["0", "2", "0"],
        },
        {
          id: "kl", label: "BC ⊥ (ABM)", type: "quantity", render: "readout",
          origin: "derived", producer: "perpendicular_check", depends: ["bc", "sab_suy_bien"], value: "90°",
        },
      ],
      events: [
        { step_index: 0, action: "MEASURE", object: "kl", depends: ["bc", "sab_suy_bien"], explanation: "Kết luận." },
      ],
    } as unknown as Scene3D;
    expect(projectionWitnessesAt(canhSuyBien, new Set(["A", "B", "M", "C", "sab_suy_bien", "bc", "kl"]), 0)).toEqual([]);
  });

  it("không sinh trùng đoạn hình chiếu phụ từ `perpendicular_witness` gắn trên `segment3` (đã có `perp_marker` của đoạn)", () => {
    const canh: Scene3D = {
      free_objects: ["A", "B", "C", "S"],
      objects: [
        P("A", ["0", "0", "0"]),
        P("B", ["1", "0", "0"]),
        P("C", ["0", "1", "0"]),
        P("S", ["0", "0", "1"]),
        {
          id: "day_ABC", label: "Đáy ABC", type: "polygon3", render: "surface",
          origin: "derived", producer: "construct_polygon", depends: ["A", "B", "C"],
          vertex_ids: ["A", "B", "C"], vertices: [["0", "0", "0"], ["1", "0", "0"], ["0", "1", "0"]],
          formation_roles: ["CONSTRUCT_BASE"],
        },
        {
          id: "canh_ben_S_A", label: "Cạnh bên SA", type: "segment3", render: "line",
          origin: "derived", producer: "construct_segment", depends: ["S", "A"],
          endpoint_ids: ["S", "A"], endpoints: [["0", "0", "1"], ["0", "0", "0"]],
          perpendicular_witness: {
            from: "S", foot: ["0", "0", "0"], on: "day_ABC",
            marker: { u: ["1", "0", "0"], v: ["0", "0", "1"] },
          },
        },
      ],
      events: [],
    } as unknown as Scene3D;
    expect(projectionWitnessesAt(canh, new Set(["A", "B", "C", "S", "day_ABC", "canh_ben_S_A"]))).toEqual([]);
  });

  it("hiển thị đầy đủ R, h, d trên cùng một hình trụ/mặt cầu mà không bị đụng khoá dedupKey neo solid", () => {
    const cylScene: Scene3D = {
      free_objects: [],
      objects: [
        {
          id: "cyl_main", label: "Hình trụ", notation: "Hình trụ", type: "curved_solid", curved_kind: "cylinder",
          render: "curved_solid", origin: "given", producer: null, depends: [],
          anchor: ["0", "0", "0"], apex_or_top: ["0", "0", "8"], radius_sq: "25",
        },
        {
          id: "pl_P", label: "(P)", notation: "(P)", type: "plane3", render: "surface",
          origin: "given", producer: null, depends: [], point: ["3", "0", "0"], normal: ["1", "0", "0"],
        },
      ],
      events: [{ step_index: 0, action: "INIT", object: "cyl_main", objects: ["cyl_main", "pl_P"], depends: [], explanation: "Dựng hình trụ." }],
    } as unknown as Scene3D;
    attachHybridViewToScene(cylScene, {
      source_provenance: [
        { id: "f1", fn: "curved_solid", verified: true, args: { kind: "cylinder", radius: "5a", height: "8a" }, quotes: ["bán kính đáy R = 5a, chiều cao h = 8a"] },
        { id: "f2", fn: "curved_section", verified: true, args: { plane: "P", distance: "3a" }, quotes: ["cách trục một khoảng bằng 3a"] },
      ],
    });

    const analysis = phanTichToanHocCuaCanh(cylScene);
    const texts = analysis.givenDimensions.map((x) => `${x.notation} = ${x.valueDisplay}`);
    expect(texts).toContain("R = 5a");
    expect(texts).toContain("h = 8a");
    expect(texts.some((t) => t.includes("3a"))).toBe(true);

    // Solid-anchor annotations for R, h, d must not collide under dedupKey when given quantities exist
    const cylWithQuantities: Scene3D = {
      ...cylScene,
      free_objects: ["cyl_main", "pl_P", "q_R", "q_h", "q_d"],
      objects: [
        ...cylScene.objects,
        {
          id: "q_R", label: "Bán kính đáy", notation: "R", type: "quantity", render: "readout",
          origin: "free", producer: null, depends: ["cyl_main"], value: "5a",
          annotation: { kind: "length", category: "measurement", role: "given", subject_ids: ["cyl_main"], anchor: "solid" },
        },
        {
          id: "q_h", label: "Chiều cao", notation: "h", type: "quantity", render: "readout",
          origin: "free", producer: null, depends: ["cyl_main"], value: "8a",
          annotation: { kind: "length", category: "measurement", role: "given", subject_ids: ["cyl_main"], anchor: "solid" },
        },
        {
          id: "q_d", label: "Khoảng cách tới trục", notation: "d(OO', (P))", type: "quantity", render: "readout",
          origin: "free", producer: null, depends: ["cyl_main", "pl_P"], value: "3a",
          annotation: { kind: "distance", category: "measurement", role: "given", subject_ids: ["cyl_main"], anchor: "solid" },
        },
      ],
      events: [{ step_index: 0, action: "INIT", object: null, depends: [], explanation: "Dựng hình trụ." }],
    } as unknown as Scene3D;
    const anns = annotationsAt(cylWithQuantities, 0, { showAll: true }, null);
    expect(anns.map((a) => a.text)).toEqual(expect.arrayContaining(["R = 5a", "h = 8a", "d(OO', (P)) = 3a"]));
  });

  it("chuẩn hoá length_unit dạng chuỗi DC ('a'), giữ ký hiệu đại số trên mặt cầu và ưu tiên '2a' hơn số chuẩn hoá", () => {
    const dcSphere = {
      length_unit: "a",
      free_objects: ["K", "sph_main", "pl_Q", "csec_1"],
      objects: [
        P("K", ["0", "0", "0"]),
        P("H", ["0", "0", "6"]),
        {
          id: "sph_main", label: "Mặt cầu (S)", notation: "(S)", type: "curved_solid", curved_kind: "ball",
          render: "mesh", origin: "given", producer: null, depends: ["K"], anchor: ["0", "0", "0"], radius_sq: "100",
        },
        {
          id: "pl_Q", label: "Mặt phẳng (Q)", notation: "(Q)", type: "plane3", render: "surface",
          origin: "given", producer: null, depends: [], point: ["0", "0", "6"], normal: ["0", "0", "1"],
        },
        {
          id: "csec_1", label: "Đường tròn (C)", notation: "(C)", type: "circle3", render: "curve",
          origin: "derived", producer: null, depends: ["sph_main", "pl_Q"], center: ["0", "0", "6"], normal: ["0", "0", "1"], radius_sq: "64",
        },
      ],
      events: [{ step_index: 0, action: "INIT", object: "sph_main", objects: ["K", "H", "sph_main", "pl_Q", "csec_1"], depends: [], explanation: "Dựng mặt cầu." }],
    } as unknown as Scene3D;
    attachHybridViewToScene(dcSphere, {
      source_provenance: [
        { id: "f1", fn: "curved_solid", verified: true, args: { kind: "ball", radius: "10a" }, quotes: ["bán kính 10a"] },
        { id: "f2", fn: "vertex_angle", verified: true, args: { a: "K", vertex: "H", b: "K", value: "60°" }, quotes: ["60°"] },
      ],
    });

    expect(resolveSceneLengthUnit(dcSphere)?.symbol).toBe("a");
    expect(formatValueWithSymbolicUnit("3/2", "a")).toBe("3a/2");
    expect(formatValueWithSymbolicUnit("√3/2", "a")).toBe("a√3/2");
    expect(ghiChuGiaTriDung(dcSphere, "6", "distance")).toContain("a = 1");
    expect(ghiChuGiaTriDung(dcSphere, "6a", "distance")).toBe("");

    const dists = certifiedCuttingPlaneDistanceGivens(dcSphere);
    expect(dists).toHaveLength(1);
    expect(dists[0].notation).toBe("d(K, (Q))");
    expect(dists[0].valueDisplay).toBe("6a");

    const analysis = phanTichToanHocCuaCanh(dcSphere);
    expect(analysis.lengthUnit).toBe("a");
    const radItem = analysis.givenDimensions.find((x) => x.notation === "R");
    expect(radItem?.label).toBe("Bán kính mặt cầu");
    expect(radItem?.valueDisplay).toBe("10a");
    expect(analysis.givenDimensions.filter((x) => x.notation === "d(K, (Q))")).toHaveLength(1);
    expect(analysis.givenDimensions.find((x) => x.notation === "d(K, (Q))")?.valueDisplay).toBe("6a");
  });

  it("preserves exact source radius variable r vs R in certifiedHybridGivenDimensions", () => {
    const makeCone = (quote: string, radius: string) => {
      const sc = {
        free_objects: ["O", "K", "csolid_main"],
        length_unit: "a",
        objects: [
          { id: "O", label: "O", notation: "O", type: "point3", render: "point_marker", origin: "given", producer: null, depends: [], xyz: ["0", "0", "0"] },
          { id: "K", label: "K", notation: "K", type: "point3", render: "point_marker", origin: "given", producer: null, depends: [], xyz: ["0", "0", "8"] },
          { id: "circle_base_bottom", label: "(O)", notation: "(O)", type: "circle3", render: "circle", origin: "given", producer: null, depends: ["O"], center: ["0", "0", "0"], normal: ["0", "0", "1"], radius_sq: "16", surface_role: "BASE_REGION" },
          { id: "csolid_main", label: "Hình nón", type: "curved_solid", curved_kind: "cone", render: "curved_solid", origin: "given", producer: null, depends: ["O", "K"], anchor: ["0", "0", "0"], apex_or_top: ["0", "0", "8"], radius_sq: "16", height_sq: "64" },
        ],
        events: [{ step_index: 0, action: "INIT", object: "csolid_main", objects: ["O", "K", "circle_base_bottom", "csolid_main"], depends: [], explanation: "Dựng hình nón." }],
      } as unknown as Scene3D;
      attachHybridViewToScene(sc, {
        source_provenance: [
          { id: "s1", fn: "curved_solid", verified: true, args: { kind: "cone", top: "K", radius, height: "8a" }, quotes: [quote] },
        ],
      });
      return phanTichToanHocCuaCanh(sc);
    };

    const lowerR = makeCone("Cho hình nón đỉnh K có chiều cao h = 8a và bán kính đáy r = 4a", "4a");
    expect(lowerR.givenDimensions.find((x) => x.label === "Bán kính đáy")?.notation).toBe("r");
    expect(lowerR.givenDimensions.find((x) => x.label === "Bán kính đáy")?.valueDisplay).toBe("4a");

    const upperR = makeCone("Cho hình nón đỉnh K có chiều cao h = 8a và bán kính đáy R = 6a", "6a");
    expect(upperR.givenDimensions.find((x) => x.label === "Bán kính đáy")?.notation).toBe("R");
    expect(upperR.givenDimensions.find((x) => x.label === "Bán kính đáy")?.valueDisplay).toBe("6a");
  });

  it("hides stale given dimension labels on 3D canvas when exploration drag alters that edge while keeping unchanged edges and Study Dock givens intact", () => {
    const sample = (advancedSamplesRaw as unknown as {
      samples: Array<{ id: string; envelope: { scene3d: Scene3D; hybrid?: Record<string, unknown> } }>;
    }).samples.find((s) => s.id === "chop-mat-cau-ngoai-tiep");
    expect(sample).toBeTruthy();
    const baseRaw = structuredClone(sample!.envelope.scene3d);
    const hybridMeta = sample!.envelope.hybrid ?? {
      source_provenance: [
        { id: "sp1", fn: "regular_polygon", verified: true, args: { vertices: ["A", "B", "C", "D"], side: "4" }, quotes: ["đáy ABCD là hình vuông cạnh 4"] },
        { id: "sp2", fn: "segment_length", verified: true, args: { segment: ["S", "A"], value: "4" }, quotes: ["SA = 4"] },
      ],
    };
    attachHybridViewToScene(baseRaw, hybridMeta as Parameters<typeof attachHybridViewToScene>[1]);
    const origDisp = withSubEntities(baseRaw);
    attachHybridViewToScene(origDisp, hybridMeta as Parameters<typeof attachHybridViewToScene>[1]);

    // Baseline unmodified scene shows both AB = 4 and SA = 4 on canvas
    const lastStep = (origDisp.events?.length ?? 1) - 1;
    const baseTexts = annotationsAt(origDisp, lastStep, DEFAULT_ANNOTATION_VIEW, null).map((a) => a.text);
    expect(baseTexts).toContain("AB = 4");
    expect(baseTexts).toContain("SA = 4");

    // Drag base corner B outward (|AB| changes from 4 -> 5.5, |SA| stays 4)
    const ovBase = canonicalizeExplorationOverrides(baseRaw, {}, "B", 5.5);
    const dragBase = evaluateExplorationScene(baseRaw, ovBase);
    expect(dragBase.ok).toBe(true);
    expect(dragBase.scene).toBeTruthy();

    // Test incremental fast path used by ExplorationScene3DHost during live drag
    const inc = updateSubEntitiesIncremental(origDisp, dragBase.scene!, dragBase.dirtyIds ?? new Set(), baseRaw);
    expect(inc).not.toBeNull();
    registerExactSceneOrigin(inc!.scene, dragBase.scene!);
    attachHybridViewToScene(inc!.scene, hybridMeta as Parameters<typeof attachHybridViewToScene>[1]);

    const afterDragBaseTexts = annotationsAt(inc!.scene, lastStep, DEFAULT_ANNOTATION_VIEW, null).map((a) => a.text);
    expect(afterDragBaseTexts).not.toContain("AB = 4");
    expect(afterDragBaseTexts).toContain("SA = 4");

    // Original Study Dock given summary (computed from unmodified origDisp) preserves original problem givens verbatim
    const dockTexts = givenQuantitiesSummary(origDisp, lastStep).map((g) => g.text);
    expect(dockTexts).toContain("AB = 4");
    expect(dockTexts).toContain("SA = 4");

    // Drag apex S upward (|SA| changes from 4 -> 6, |AB| stays 4)
    const ovApex = canonicalizeExplorationOverrides(baseRaw, {}, "S", 6);
    const dragApex = evaluateExplorationScene(baseRaw, ovApex);
    expect(dragApex.ok).toBe(true);
    const rebuiltApex = registerExactSceneOrigin(withSubEntities(dragApex.scene!), dragApex.scene!);
    attachHybridViewToScene(rebuiltApex, hybridMeta as Parameters<typeof attachHybridViewToScene>[1]);
    const afterDragApexTexts = annotationsAt(rebuiltApex, lastStep, DEFAULT_ANNOTATION_VIEW, null).map((a) => a.text);
    expect(afterDragApexTexts).toContain("AB = 4");
    expect(afterDragApexTexts).not.toContain("SA = 4");

    // Reset / non-pollution: original unmodified scene still restores both AB = 4 and SA = 4 cleanly
    const restoredTexts = annotationsAt(origDisp, lastStep, DEFAULT_ANNOTATION_VIEW, null).map((a) => a.text);
    expect(restoredTexts).toContain("AB = 4");
    expect(restoredTexts).toContain("SA = 4");

    // Fail-closed on corrupted/negative non-Euclidean chart_metric (must NOT mask NaN/negative sq as finite 0)
    const badMetricScene = structuredClone(dragBase.scene!);
    badMetricScene.chart_metric = [
      ["-1", "0", "0"],
      ["0", "-1", "0"],
      ["0", "0", "-1"],
    ];
    const badMetricDisp = registerExactSceneOrigin(withSubEntities(badMetricScene), badMetricScene);
    attachHybridViewToScene(badMetricDisp, hybridMeta as Parameters<typeof attachHybridViewToScene>[1]);
    registerExplorationOriginScene(badMetricDisp, baseRaw);
    const badMetricTexts = annotationsAt(badMetricDisp, lastStep, DEFAULT_ANNOTATION_VIEW, null).map((a) => a.text);
    expect(badMetricTexts).not.toContain("AB = 4");
    expect(badMetricTexts).not.toContain("SA = 4");
  });
});

describe("số đo đề cho: một nguồn cho thanh bên và hình, không biến mất giữa chừng", () => {
  /** Nón/trụ của một đề mới: engine đặt tên tâm, đỉnh; đề chỉ cho số đo. */
  const curvedScene = (kind: "cone" | "cylinder", provenance: Record<string, unknown>[], extra: unknown[] = []): Scene3D => {
    const top = kind === "cone" ? "S" : "O'";
    const axis = kind === "cone" ? "SO" : "OO'";
    const sc = {
      free_objects: [],
      objects: [
        { ...P("O", ["0", "0", "0"]), origin: "given" },
        { ...P(top, ["0", "0", "4"]), origin: "given" },
        { id: "circle_base_bottom", label: "Đường tròn đáy", notation: "(O)", type: "circle3", render: "circle", origin: "given", producer: null, depends: ["O"], center: ["0", "0", "0"], normal: ["0", "0", "1"], radius_sq: "9", surface_role: "BASE_REGION" },
        { id: "axis", label: `Trục ${axis}`, notation: axis, type: "segment3", render: "segment", origin: "given", producer: null, depends: ["O", top], endpoint_ids: ["O", top], endpoints: [["0", "0", "0"], ["0", "0", "4"]] },
        { id: "csolid_main", label: "Khối", notation: "Khối", type: "curved_solid", curved_kind: kind, render: "curved_solid", origin: "given", producer: null, depends: ["O", top], anchor: ["0", "0", "0"], apex_or_top: ["0", "0", "4"], radius_sq: "9", height_sq: "16" },
        ...extra,
      ],
      events: [
        { step_index: 0, action: "INIT", object: null, objects: ["O", top], depends: [], explanation: "" },
        { step_index: 1, action: "CREATE", object: "circle_base_bottom", depends: ["O"], explanation: "" },
        { step_index: 2, action: "CREATE", object: "axis", depends: ["O", top], explanation: "" },
        { step_index: 3, action: "CREATE", object: "csolid_main", depends: ["O", top], explanation: "" },
        ...extra.map((o, i) => ({ step_index: 4 + i, action: "CREATE", object: (o as { id: string }).id, depends: [], explanation: "" })),
      ],
    } as unknown as Scene3D;
    attachHybridViewToScene(sc, { source_provenance: provenance } as Parameters<typeof attachHybridViewToScene>[1]);
    return sc;
  };
  const onCanvas = (sc: Scene3D, step: number) => annotationsAt(sc, step, DEFAULT_ANNOTATION_VIEW, null).map((a) => a.text).sort();
  const curved = (kind: string, radius: string, height: string, quote: string) =>
    ({ id: "s1", fn: "curved_solid", verified: true, args: { kind, center: null, top: null, radius, height }, quotes: [quote] });

  it("nón và trụ của đề mới: chiều cao nằm trên trục, bán kính nằm trên đáy, ở mọi bước sau khi dựng", () => {
    for (const [kind, h] of [["cone", "SO = 4"], ["cylinder", "OO' = 4"]] as const) {
      const sc = curvedScene(kind, [curved(kind, "3", "4", "có bán kính đáy bằng 3 và chiều cao bằng 4")]);
      expect(onCanvas(sc, 1)).toEqual(["R = 3"]);
      for (const step of [2, 3]) {
        expect(onCanvas(sc, step), `${kind} bước ${step}`).toEqual(["R = 3", h].sort());
        const dock = givenQuantitiesSummary(sc, step);
        expect(dock.map((g) => g.text).sort()).toEqual(["R = 3", h].sort());
        expect(dock.every((g) => g.status === "on_canvas")).toBe(true);
      }
    }
  });

  it("dùng đúng ký hiệu của đề khi đề đặt tên bán kính và chiều cao", () => {
    const sc = curvedScene("cone", [curved("cone", "3a", "4a", "có bán kính đáy r = 3a và chiều cao h = 4a")]);
    expect(onCanvas(sc, 3)).toEqual(["h = 4a", "r = 3a"]);
    expect(givenQuantitiesSummary(sc, 3).map((g) => g.text).sort()).toEqual(["h = 4a", "r = 3a"]);
  });

  it("khoảng cách từ trục đến mặt phẳng cắt nằm trên đoạn vuông góc đã dựng", () => {
    const sc = curvedScene(
      "cylinder",
      [
        curved("cylinder", "3", "4", "bán kính đáy bằng 3 và chiều cao bằng 4"),
        { id: "td", fn: "curved_section", verified: true, args: { kind: "parallel_to_axis_at_distance", plane: "α", distance: "2" }, quotes: ["cách trục một khoảng bằng 2"] },
      ],
      [
        { id: "pl_α", label: "(α)", notation: "(α)", type: "plane3", render: "surface", origin: "given", producer: null, depends: [], point: ["2", "0", "0"], normal: ["1", "0", "0"] },
        { ...P("H", ["2", "0", "0"]), origin: "derived", producer: "foot" },
        { id: "OH", label: "OH", notation: "OH", type: "segment3", render: "segment", origin: "derived", producer: "seg", depends: ["O", "H"], endpoint_ids: ["O", "H"], endpoints: [["0", "0", "0"], ["2", "0", "0"]], perpendicular_witness: { from: "O", foot: ["2", "0", "0"], foot_id: "H", on: "pl_α", marker: { u: ["0", "1", "0"], v: ["1", "0", "0"] } } },
      ],
    );
    expect(onCanvas(sc, 6)).toContain("d(OO', (α)) = 2");
    expect(givenQuantitiesSummary(sc, 6).filter((g) => g.text.includes("(α)")).map((g) => `${g.text}|${g.status}`)).toEqual(["d(OO', (α)) = 2|on_canvas"]);
  });

  it("\"chiều cao bằng 4\" chỉ ghi trên đường cao, không ghi trên đường vuông góc do Planner dựng trước đó", () => {
    const seg = (id: string, a: string, b: string, extra: Record<string, unknown>) =>
      ({ id, label: id, notation: id, type: "segment3", render: "segment", origin: "derived", producer: null, depends: [a, b], endpoint_ids: [a, b], ...extra });
    const scene = (altitude: Record<string, unknown> | null): Scene3D => {
      const sc = {
        free_objects: [],
        objects: [
          P("A", ["0", "0", "0"]), P("M", ["3", "3", "0"]), P("O", ["2", "2", "0"]), P("S", ["2", "2", "4"]),
          { id: "chop", label: "S.ABC", type: "solid", render: "mesh", origin: "given", producer: null, depends: [], vertices: [], faces: [] },
          seg("AM", "A", "M", { perpendicular_witness: { from: "A", foot_id: "M", rule: "dynamic_planner_orthogonal_projection" } }),
          ...(altitude ? [seg("SO", "S", "O", altitude)] : []),
        ],
        events: [],
      } as unknown as Scene3D;
      attachHybridViewToScene(sc, {
        source_provenance: [{ id: "h", fn: "height", verified: true, args: { value: "4" }, quotes: ["chiều cao bằng 4"] }],
      } as Parameters<typeof attachHybridViewToScene>[1]);
      return sc;
    };
    const given = (sc: Scene3D) => certifiedHybridGivenDimensions(sc).map((g) => `${g.notation} = ${g.valueDisplay}`);
    expect(given(scene({ formation_roles: ["CONSTRUCT_HEIGHT"] }))).toEqual(["SO = 4"]);
    expect(given(scene({ perpendicular_witness: { from: "S", foot_id: "O", rule: "given_solid_altitude" } }))).toEqual(["SO = 4"]);
    expect(given(scene(null))).toEqual(["h = 4"]);
  });

  it("22 bài thư viện: nhãn dữ kiện đã lên hình thì còn trên hình tới bước cuối", () => {
    const all = [...(advancedSamplesRaw as unknown as { samples: LibSample[] }).samples, ...(geometrySamplesRaw as unknown as { samples: LibSample[] }).samples];
    expect(all).toHaveLength(22);
    const lost: string[] = [];
    for (const s of all) {
      const plan = buildPedagogicalConstructionPlan(withSubEntities(structuredClone(s.envelope.scene3d)));
      const seen = new Set<string>();
      plan.steps.forEach((st, i) => {
        const roles = resolveStepVisualRoles(plan.scene, st.anchor, { auxiliaryShown: false, selectedId: null });
        const hidden = new Set([...roles].filter(([, r]) => !r.visible).map(([id]) => id));
        const now = new Set(annotationsAt(plan.scene, st.anchor, DEFAULT_ANNOTATION_VIEW, null, hidden).filter((a) => a.role === "given").map((a) => a.text));
        for (const t of seen) if (!now.has(t)) lost.push(`${s.id} bước ${i + 1}: ${t}`);
        for (const t of now) seen.add(t);
      });
    }
    expect(lost).toEqual([]);
  });

  it("22 bài thư viện: mọi độ dài nêu ở câu dữ kiện đều có nhãn trên hình ở bước cuối, tắt nhãn thì vẫn còn trong đề", () => {
    const missing: string[] = [];
    for (const s of [...(advancedSamplesRaw as unknown as { samples: LibSample[] }).samples, ...(geometrySamplesRaw as unknown as { samples: LibSample[] }).samples]) {
      const premise = s.problemText.split(/\. /u)[0]!;
      const stated = new Set([...premise.matchAll(/(?:=|bằng|cạnh|bán kính)\s+(√?[1-9]\d*)(?![\d;/])/gu)].map((m) => m[1]!));
      if (s.id !== "oxyz-giao-diem-duong-mat") expect(stated.size, s.id).toBeGreaterThan(0); // đề cho toạ độ, không cho độ dài
      const raw = structuredClone(s.envelope.scene3d);
      const sub = registerExactSceneOrigin(withSubEntities(raw), raw);
      const plan = buildPedagogicalConstructionPlan(sub);
      const last = plan.steps.at(-1)!.anchor;
      const labels = (hideGiven: boolean) => annotationsAt(plan.scene, last, { ...DEFAULT_ANNOTATION_VIEW, hideGiven }, null)
        .filter((a) => a.role === "given").map((a) => a.text);
      const values = new Set(labels(false).map((t) => t.split(" = ")[1]));
      const dock = new Set(givenQuantitiesSummary(plan.scene, last).map((g) => g.text.split(" = ")[1]));
      expect(labels(true), s.id).toEqual([]);
      for (const v of stated) if (!values.has(v) || !dock.has(v)) missing.push(`${s.id}: ${v}`);
    }
    expect(missing).toEqual([]);
  });
});

describe("nhãn được xếp lại khi lớp phủ đổi cỡ hoặc bị kéo đi", () => {
  it("bảng «Hiển thị» mở rồi đóng, thanh công cụ bị kéo: mỗi lần đều gọi lại; gỡ thì thôi", () => {
    const fired: Record<string, () => void> = {};
    const watched: Record<string, unknown[]> = { size: [], move: [] };
    const observer = (kind: "size" | "move") => class {
      constructor(cb: () => void) { fired[kind] = cb; }
      observe(el: unknown) { watched[kind].push(el); }
      disconnect() { watched[kind] = []; }
    };
    vi.stubGlobal("ResizeObserver", observer("size"));
    vi.stubGlobal("MutationObserver", observer("move"));
    try {
      const toolbar = {}, playback = {};
      const relayout = vi.fn();
      const stop = theoDoiVungChe({ querySelectorAll: () => [toolbar, playback] } as unknown as ParentNode, relayout);
      expect(watched).toEqual({ size: [toolbar, playback], move: [toolbar, playback] });
      fired.size(); fired.move();
      expect(relayout).toHaveBeenCalledTimes(2);
      stop();
      expect(watched).toEqual({ size: [], move: [] });
    } finally { vi.unstubAllGlobals(); }
  });
});

interface LibSample { id: string; problemText: string; envelope: { scene3d: Scene3D } }
