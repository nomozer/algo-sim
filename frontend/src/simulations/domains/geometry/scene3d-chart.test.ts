import { describe, expect, it } from "vitest";
import { ChartMetricError, maTranKhung, maTranKhung4, veKhongGian } from "./scene3d-chart";
import { nhanChungDoanHopLe } from "./scene3d-witness-gate";
import { hopLeChartMetric } from "./scene3d-model";
import type { Scene3D } from "./scene3d-model";
import { toVec3 } from "./scene3d-model";

/** Khung "trục" của chóp tam giác đều cạnh đáy 6, chiều cao 4 (backend `exact-dimensions`): A=0, B=(6,0,0),
 *  C=(0,6,0), S=(2,2,4); metric khung G = [[1,½,0],[½,1,0],[0,0,1]]. */
const G = [["1", "1/2", "0"], ["1/2", "1", "0"], ["0", "0", "1"]];
const canh = (o: Partial<Scene3D> = {}): Scene3D => ({
  objects: [
    { id: "A", label: "A", type: "point3", render: "point_marker", origin: "free", producer: null, depends: [], xyz: ["0", "0", "0"] },
    { id: "B", label: "B", type: "point3", render: "point_marker", origin: "free", producer: null, depends: [], xyz: ["6", "0", "0"] },
    { id: "C", label: "C", type: "point3", render: "point_marker", origin: "free", producer: null, depends: [], xyz: ["0", "6", "0"] },
    { id: "S", label: "S", type: "point3", render: "point_marker", origin: "free", producer: null, depends: [], xyz: ["2", "2", "4"] },
    { id: "mp", label: "(ABC)", type: "plane3", render: "surface", origin: "derived", producer: "construct_plane", depends: [],
      point: ["0", "0", "0"], normal: ["0", "0", "1"] },
  ],
  events: [], free_objects: [], ...o,
});
const d = (p: number[], q: number[]) => Math.hypot(p[0] - q[0], p[1] - q[1], p[2] - q[2]);

describe("khung → không gian", () => {
  it("không metric ⇒ CHÍNH cảnh ấy (mọi họ khác không đổi một byte)", () => {
    const c = canh();
    expect(veKhongGian(c)).toBe(c);
    expect(maTranKhung(c)).toBeNull();
    expect(maTranKhung4(c)).toBeNull();
  });

  it("Tᵀ·T = G và hình thế giới có đúng các độ dài của đề", () => {
    const w = veKhongGian(canh({ chart_metric: G }));
    const P = Object.fromEntries(w.objects.filter((o) => o.xyz).map((o) => [o.id, toVec3(o.xyz!)]));
    for (const [p, q] of [["A", "B"], ["B", "C"], ["C", "A"]]) expect(d(P[p], P[q])).toBeCloseTo(6, 6);
    for (const p of ["A", "B", "C"]) expect(d(P.S, P[p])).toBeCloseTo(Math.sqrt(28), 6);
  });

  it("pháp tuyến đi theo T⁻ᵀ: vẫn vuông góc với đáy trong không gian", () => {
    const w = veKhongGian(canh({ chart_metric: G }));
    const P = Object.fromEntries(w.objects.filter((o) => o.xyz).map((o) => [o.id, toVec3(o.xyz!)]));
    const n = toVec3(w.objects.find((o) => o.id === "mp")!.normal!);
    for (const q of ["B", "C"]) {
      const u = [P[q][0] - P.A[0], P[q][1] - P.A[1], P[q][2] - P.A[2]];
      expect(n[0] * u[0] + n[1] * u[1] + n[2] * u[2]).toBeCloseTo(0, 6);
    }
  });

  it("FINDING-B1: biến đổi cả `perpendicular_witness` (chân H và hai phương ký hiệu góc vuông) sang không gian thế giới và lũy đẳng khi gọi lặp", () => {
    const c = canh({
      chart_metric: G,
      objects: [
        ...canh().objects,
        {
          id: "H", label: "H", type: "point3", render: "point_marker", origin: "derived",
          producer: "construct_point.project_onto", depends: ["S", "mp"],
          xyz: ["2", "2", "0"],
          perpendicular_witness: {
            from: "S", on: "mp",
            foot: ["2", "2", "0"],
            marker: { u: ["1", "0", "0"], v: ["0", "0", "1"] },
          },
        },
      ],
    });
    const w = veKhongGian(c);
    const h = w.objects.find((o) => o.id === "H")!;
    const hXyz = toVec3(h.xyz!);
    const foot = toVec3(h.perpendicular_witness!.foot);
    expect(d(hXyz, foot)).toBeLessThan(1e-6);
    const u = toVec3(h.perpendicular_witness!.marker.u);
    const v = toVec3(h.perpendicular_witness!.marker.v);
    expect(Math.hypot(...u)).toBeCloseTo(1, 6);
    expect(Math.hypot(...v)).toBeCloseTo(1, 6);
    expect(u[0] * v[0] + u[1] * v[1] + u[2] * v[2]).toBeCloseTo(0, 6);
    // Gọi lặp `veKhongGian(veKhongGian(c))` không biến đổi lần hai
    const w2 = veKhongGian(w);
    expect(toVec3(w2.objects.find((o) => o.id === "H")!.xyz!)).toEqual(hXyz);
    expect(toVec3(w2.objects.find((o) => o.id === "H")!.perpendicular_witness!.foot)).toEqual(foot);
  });

  it("F2: từ chối chart_metric không đối xứng xác định dương 3×3 bằng ChartMetricError, không bao giờ phát NaN/Infinity", () => {
    expect(hopLeChartMetric(G)).toBe(true);
    expect(hopLeChartMetric(undefined)).toBe(true);
    for (const bad of [
      [["1", "0", "0"], ["0", "-1", "0"], ["0", "0", "1"]],
      [["1", "2", "0"], ["0", "1", "0"], ["0", "0", "1"]],
      [["0", "0", "0"], ["0", "1", "0"], ["0", "0", "1"]],
      [["1", "2", "0"], ["2", "1", "0"], ["0", "0", "1"]],
      [["1", "0"], ["0", "1"]],
    ]) {
      expect(hopLeChartMetric(bad)).toBe(false);
      expect(() => maTranKhung(canh({ chart_metric: bad }))).toThrow(ChartMetricError);
      expect(() => veKhongGian(canh({ chart_metric: bad }))).toThrow(ChartMetricError);
    }
  });

  it("biến đổi `base_right_angles`, `equal_segment_marks` và `plane_directions` trên metric tỉ lệ và xiên, giữ bất biến lũy đẳng", () => {
    const gScaled = [["4", "0", "0"], ["0", "16", "0"], ["0", "0", "4"]];
    const scaledScene: Scene3D = {
      objects: [
        { id: "A", label: "A", type: "point3", render: "point_marker", origin: "free", producer: null, depends: [], xyz: ["0", "0", "0"] },
        { id: "B", label: "B", type: "point3", render: "point_marker", origin: "free", producer: null, depends: [], xyz: ["1", "0", "0"] },
        { id: "C", label: "C", type: "point3", render: "point_marker", origin: "free", producer: null, depends: [], xyz: ["1", "1", "0"] },
        { id: "D", label: "D", type: "point3", render: "point_marker", origin: "free", producer: null, depends: [], xyz: ["0", "1", "0"] },
        { id: "M", label: "M", type: "point3", render: "point_marker", origin: "derived", producer: "op.midpoint_segment", depends: ["B", "C"], xyz: ["1", "1/2", "0"] },
      ],
      events: [{ step_index: 0, action: "INIT", object: "A", objects: ["A", "B", "C", "D"], depends: [], explanation: "Dựng đáy" }],
      free_objects: ["A", "B", "C", "D"],
      chart_metric: gScaled,
      base_right_angles: [
        { vertex_id: "B", arm1_id: "A", arm2_id: "C", at: ["1", "0", "0"], u: ["-1", "0", "0"], v: ["0", "1", "0"], step_index: 0 },
      ],
      equal_segment_marks: [
        { midpoint_id: "M", endpoint_a_id: "B", endpoint_b_id: "C", point_a: ["1", "0", "0"], midpoint: ["1", "1/2", "0"], point_b: ["1", "1", "0"], tick_count: 1, step_index: 0 },
      ],
    };
    const wScaled = veKhongGian(scaledScene);
    const pB = toVec3(wScaled.objects.find((o) => o.id === "B")!.xyz!);
    const pC = toVec3(wScaled.objects.find((o) => o.id === "C")!.xyz!);
    const pM = toVec3(wScaled.objects.find((o) => o.id === "M")!.xyz!);
    expect(pB).toEqual([2, 0, 0]);
    expect(pC).toEqual([2, 4, 0]);
    expect(pM).toEqual([2, 2, 0]);

    const braScaled = wScaled.base_right_angles![0]!;
    expect(toVec3(braScaled.at)).toEqual(pB);
    expect(toVec3(braScaled.u)).toEqual([-2, 0, 0]);
    expect(toVec3(braScaled.v)).toEqual([0, 4, 0]);

    const esmScaled = wScaled.equal_segment_marks![0]!;
    expect(toVec3(esmScaled.point_a)).toEqual(pB);
    expect(toVec3(esmScaled.midpoint)).toEqual(pM);
    expect(toVec3(esmScaled.point_b)).toEqual(pC);

    // Lũy đẳng khi gọi lặp
    const wScaledAgain = veKhongGian(wScaled);
    expect(wScaledAgain.base_right_angles).toEqual(wScaled.base_right_angles);
    expect(wScaledAgain.equal_segment_marks).toEqual(wScaled.equal_segment_marks);

    // Metric xiên (khung G): bảo toàn trực giao giữa hai cạnh góc vuông, khớp trung điểm và kiểm witness đoạn với plane_directions
    const gOblique = [["1", "1/2", "0"], ["1/2", "1", "0"], ["0", "0", "1"]];
    const obliqueScene = canh({
      chart_metric: gOblique,
      objects: [
        ...canh().objects,
        { id: "N", label: "N", type: "point3", render: "point_marker", origin: "derived", producer: "op.midpoint_segment", depends: ["B", "C"], xyz: ["3", "3", "0"] },
        {
          id: "SA", label: "SA", type: "segment3", render: "segment", origin: "given", producer: null, depends: ["S", "A"],
          point_a: ["2", "2", "4"], point_b: ["2", "2", "0"],
          perpendicular_witness: {
            from: "S", on: "mp",
            foot: ["2", "2", "0"],
            marker: { u: ["1", "0", "0"], v: ["0", "0", "1"] },
            plane_directions: [["1", "0", "0"], ["0", "1", "0"]],
          },
        },
      ],
      base_right_angles: [
        // G(u, v) = (2,-1,0)^T G (0,1,0) = 2*(1/2) - 1 = 0 trên metric xiên!
        { vertex_id: "A", arm1_id: "B", arm2_id: "C", at: ["0", "0", "0"], u: ["2", "-1", "0"], v: ["0", "1", "0"], step_index: 0 },
      ],
      equal_segment_marks: [
        { midpoint_id: "N", endpoint_a_id: "B", endpoint_b_id: "C", point_a: ["6", "0", "0"], midpoint: ["3", "3", "0"], point_b: ["0", "6", "0"], tick_count: 2, step_index: 0 },
      ],
    });
    const wOblique = veKhongGian(obliqueScene);
    const braOblique = wOblique.base_right_angles![0]!;
    const uOb = toVec3(braOblique.u);
    const vOb = toVec3(braOblique.v);
    expect(uOb[0] * vOb[0] + uOb[1] * vOb[1] + uOb[2] * vOb[2]).toBeCloseTo(0, 6);
    const esmOb = wOblique.equal_segment_marks![0]!;
    const obA = toVec3(esmOb.point_a);
    const obM = toVec3(esmOb.midpoint);
    const obB = toVec3(esmOb.point_b);
    expect(obM[0]).toBeCloseTo((obA[0] + obB[0]) * 0.5, 6);
    expect(obM[1]).toBeCloseTo((obA[1] + obB[1]) * 0.5, 6);
    expect(obM[2]).toBeCloseTo((obA[2] + obB[2]) * 0.5, 6);
    const segSa = wOblique.objects.find((o) => o.id === "SA")!;
    expect(
      nhanChungDoanHopLe(segSa.perpendicular_witness!, toVec3(segSa.point_a!), toVec3(segSa.point_b!)),
    ).toBe(true);
  });
});

