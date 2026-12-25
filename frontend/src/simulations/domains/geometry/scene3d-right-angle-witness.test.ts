/**
 * Owner P0 (2026-10-26): "ký hiệu góc vuông có cảm giác nằm trên mặt phẳng hoặc không neo rõ ràng tại chân vuông góc"
 * — cảnh `mp-vuong-goc-duong` (mặt phẳng qua B ⊥ SC, khoảng cách S → mặt phẳng ấy).
 *
 * Chuỗi Backend → envelope → cổng nhân chứng → renderer, kiểm trên bài mẫu THẬT (sinh bởi
 * `build_geometry_samples.py`), cộng sáu lỗi tiêm mà mỗi lỗi phải bị bắt.
 */
import * as THREE from "three";
import { describe, expect, it } from "vitest";

import { GEOMETRY_SAMPLES, geometrySampleById } from "../../../data/geometry-samples";
import { type WitnessShown, annotationAnchor, projectionWitnessesAt, witnessesShown } from "./scene3d-annotations";
import lineperpPlaneAxisFixture from "./__fixtures__/line-perpendicular-plane-axis.fixture.json";
import lineperpPlaneFixture from "./__fixtures__/line-perpendicular-plane-witness.fixture.json";
import { type Scene3D, type SceneObject, type Vec3, objectsAt, toVec3 } from "./scene3d-model";
import {
  buildObject3D, chonDauChungNhan, coDoanTheoHuongCoDau, datCoGocVuong, dauChungNhanDaCoChu, dauGocVuong, doanDaVe, doanNhuongCanh, mienCanhTuDo,
  trungDauDuongMatPhang, vatNhanChung,
} from "./scene3d-view";
import { resolveCertifiedRightAngleMarkers, resolveStudentObjectPresentation, resolveVisibleEqualSegmentMarks, vienMatPhangDangVe } from "./scene3d-semantic-policy";
import { nhanChungVuongGocHopLe } from "./scene3d-witness-gate";

const canh = (id: string): Scene3D =>
  structuredClone((geometrySampleById(id)!.envelope as unknown as { scene3d: Scene3D }).scene3d);
/** Toạ độ đi qua bộ đệm GPU Float32 (~1e-7 tương đối): so tới 5 chữ số — lệch neo tiêm ở ④ lớn hơn 1e-3. */
const SO = 5;
const tatCa = (s: Scene3D) => new Set(s.objects.map((o) => o.id));
const buocCuoi = (s: Scene3D) => s.events.length - 1;
const nhanChungKetQua = (s: Scene3D) => projectionWitnessesAt(s, tatCa(s), buocCuoi(s));

const tru = (a: Vec3, b: Vec3): Vec3 => [a[0] - b[0], a[1] - b[1], a[2] - b[2]];
const vh = (a: Vec3, b: Vec3) => a[0] * b[0] + a[1] * b[1] + a[2] * b[2];
const dai = (a: Vec3) => Math.hypot(...a);
const cungPhuong = (a: Vec3, b: Vec3) => Math.abs(vh(a, b)) / (dai(a) * dai(b));

/** Ô vuông của dấu (đỉnh `foot+s·u`, `foot+s(u+v)`, `foot+s·v`) ở toạ độ THẾ GIỚI sau `datCoGocVuong`. */
function dinhDau(nhom: THREE.Group): Vec3[] {
  const goc = nhom.children.find((x) => x.userData?.gocVuongDonVi) as THREE.Line;
  goc.updateMatrixWorld(true);
  const p = goc.geometry.getAttribute("position");
  return [0, 1, 2].map((i) => new THREE.Vector3().fromBufferAttribute(p, i).applyMatrix4(goc.matrixWorld).toArray() as Vec3);
}
/** Chân mà ô vuông THỰC SỰ neo vào: p(1,0) + p(0,1) − p(1,1). Không phụ thuộc cỡ dấu. */
const chanNgamDinh = ([p0, p1, p2]: Vec3[]): Vec3 => [p0[0] + p2[0] - p1[0], p0[1] + p2[1] - p1[1], p0[2] + p2[2] - p1[2]];

function camera(pos: Vec3): THREE.PerspectiveCamera {
  const c = new THREE.PerspectiveCamera(50, 16 / 9, 0.1, 200);
  c.position.set(...pos);
  c.lookAt(1, 1, 1);
  c.updateMatrixWorld(true);
  return c;
}

describe("P0 ký hiệu vuông góc — mp-vuong-goc-duong (thật)", () => {
  const s = canh("mp-vuong-goc-duong");
  const theoId = new Map(s.objects.map((o) => [o.id, o]));

  it("mặt phẳng dựng ra có TÊN, mặt đáy giữ tên khai (ABCD), bước dựng không lộ repr nội bộ", () => {
    expect(theoId.get("mpb")?.notation).toBe("(α)");
    expect(theoId.get("day")?.notation).toBe("(ABCD)");
    expect(JSON.stringify(s.events)).not.toMatch(/Plane3\(|Fraction\(|Vec3\(/);
    const buoc = s.events.find((e) => e.object === "mpb")!;
    expect(buoc.semantic_kind).toBe("GEOMETRY_CONSTRUCTION");
    expect(buoc.learner_text).toBe("Gọi (α) là mặt phẳng qua B và vuông góc với SC.");
  });

  it("đúng MỘT nhân chứng; chân H chính xác, thuộc (α) và SC; cạnh trong mặt phẳng chĩa tới B", () => {
    const ws = nhanChungKetQua(s);
    expect(ws).toHaveLength(1);
    const [w] = ws;
    expect(w.foot).toEqual([5 / 3, 5 / 3, 2 / 3]);
    const mp = theoId.get("mpb")!;
    expect(Math.abs(vh(toVec3(mp.normal!), tru(w.foot, toVec3(mp.point!))))).toBeLessThan(1e-12);
    expect(w.uTo).toEqual(toVec3(theoId.get("B")!.xyz!));
    expect(cungPhuong(tru(w.from, w.foot), toVec3(mp.normal!))).toBeCloseTo(1, 12);
  });

  it("dấu neo ĐÚNG chân H (không lệch), cạnh dọc HS và HB, và đoạn chứng minh HB được vẽ", () => {
    const [w] = nhanChungKetQua(s);
    const nhom = vatNhanChung(w, [], undefined, false, doanDaVe(s.objects));
    datCoGocVuong([nhom], camera([8, -6, 5]), 720);
    const d = dinhDau(nhom);
    chanNgamDinh(d).forEach((x, i) => expect(x).toBeCloseTo(w.foot[i], SO));
    expect(cungPhuong(tru(d[0], w.foot), tru(w.uTo!, w.foot))).toBeCloseTo(1, SO);
    expect(cungPhuong(tru(d[2], w.foot), tru(w.from, w.foot))).toBeCloseTo(1, SO);
    const leg = nhom.children.find((x) => x.name === `witness_leg:${w.id}`) as THREE.Line;
    expect(leg).toBeDefined();
    const p = leg.geometry.getAttribute("position");
    expect([p.getX(1), p.getY(1), p.getZ(1)]).toEqual(w.uTo);
  });
});

describe("P0 lỗi tiêm — mỗi lỗi phải bị bắt", () => {
  const s = canh("mp-vuong-goc-duong");
  const [goc] = nhanChungKetQua(s);
  const hopLe = (w: WitnessShown) => nhanChungVuongGocHopLe(s, w, "mpb");

  it("đối chứng: nhân chứng thật qua cổng", () => expect(hopLe(goc)).toBe(true));

  it("① chân SAI (trượt trong mặt phẳng): bị từ chối", () => {
    const lech = tru(goc.uTo!, goc.foot).map((x) => x * 0.1) as Vec3;
    expect(hopLe({ ...goc, foot: [goc.foot[0] + lech[0], goc.foot[1] + lech[1], goc.foot[2] + lech[2]] })).toBe(false);
  });

  it("② chân KHÔNG thuộc mặt phẳng (dù v vẫn chĩa về S): bị từ chối", () => {
    const foot: Vec3 = [goc.foot[0], goc.foot[1], goc.foot[2] + 0.05];
    expect(hopLe({ ...goc, foot, v: tru(goc.from, foot), uTo: undefined })).toBe(false);
  });

  it("③ quan hệ KHÔNG vuông góc (u lệch khỏi mặt phẳng / khỏi ⊥ v): bị từ chối", () => {
    expect(hopLe({ ...goc, u: [goc.u[0], goc.u[1], goc.u[2] + 0.02], uTo: undefined })).toBe(false);
    expect(hopLe({ ...goc, uTo: [goc.uTo![0] + 0.02, goc.uTo![1], goc.uTo![2]] })).toBe(false);
    // Envelope tiêm thẳng: cảnh bị sửa chân ⇒ projectionWitnessesAt không trả nhân chứng nào để vẽ.
    const hong = canh("mp-vuong-goc-duong");
    const kc = hong.objects.find((o) => o.id === "kc")!;
    kc.annotation!.witness!.foot = ["2", "5/3", "2/3"];
    expect(nhanChungKetQua(hong)).toEqual([]);
  });

  it("④ renderer dịch neo: phép đo chân ngầm định bắt được độ lệch", () => {
    const nhom = vatNhanChung(goc, [], undefined, false, doanDaVe(s.objects));
    datCoGocVuong([nhom], camera([8, -6, 5]), 720);
    const dauVe = nhom.children.find((x) => x.userData?.gocVuongDonVi)!;
    dauVe.position.x += 0.01;                     // lỗi tiêm: lệch neo một chút trong toạ độ thế giới
    const chan = chanNgamDinh(dinhDau(nhom));
    expect(dai(tru(chan, goc.foot))).toBeGreaterThan(5e-3);
  });

  it("⑤ cùng một quan hệ vẽ hai lần ⇒ chỉ MỘT dấu hiện", () => {
    const root = new THREE.Group();
    root.add(vatNhanChung(goc, [], undefined, false), vatNhanChung({ ...goc, id: `${goc.id}:b` }, [], undefined, false));
    expect(datCoGocVuong([root], camera([8, -6, 5]), 720)).toBe(1);
  });

  it("⑥ xoay camera quanh hình: dấu giữ nguyên chân và hai phương THẾ GIỚI (không trôi, không lật)", () => {
    const nhom = vatNhanChung(goc, [], undefined, false, doanDaVe(s.objects));
    const tam = new THREE.Vector3(1, 1, 1);
    let ban: Vec3[] | null = null;
    for (const t of [0, 0.7, 1.6, 2.5, 3.3, 4.4, 5.6]) {
      const c = camera([1 + 9 * Math.cos(t), 1 + 9 * Math.sin(t), 4]);
      datCoGocVuong([nhom], c, 720, tam);
      const d = dinhDau(nhom);
      chanNgamDinh(d).forEach((x, i) => expect(x).toBeCloseTo(goc.foot[i], SO));
      const huong = [tru(d[0], goc.foot), tru(d[2], goc.foot)];
      expect(vh(huong[0], tru(goc.uTo!, goc.foot))).toBeGreaterThan(0);
      expect(vh(huong[1], tru(goc.from, goc.foot))).toBeGreaterThan(0);
      if (ban) d.forEach((p, i) => p.forEach((x, k) => expect(x).toBeCloseTo(ban![i][k], SO)));
      ban = d;
    }
  });
});

describe("G1 — BC ⊥ (SAB) (vuong-goc-chop thật): dấu từ phép đo cos² = 0, không từ suy luận frontend", () => {
  const s = canh("vuong-goc-chop");
  const goc = s.objects.find((o) => o.id === "goc")!;
  const pt = (id: string) => toVec3(s.objects.find((o) => o.id === id)!.xyz!);

  it("gắn nhân chứng góc vuông đã kiểm chứng và ẩn số đo trong đề mẫu", () => {
    expect(goc.value).toBeUndefined();
    expect(goc.measured_quantity?.certified_relation).toBe("perpendicular_line_plane");
    expect(goc.annotation?.kind).toBe("angle");
    expect(goc.annotation?.witness?.relation).toBe("line_perpendicular_plane");
    expect(s.diagnostics ?? []).toEqual([]);
  });

  it("đúng một dấu tại B, ở bước kết luận; hai cạnh nằm trên BC và trên (SAB); không vẽ thêm nét chồng cạnh", () => {
    expect(projectionWitnessesAt(s, tatCa(s), buocCuoi(s) - 1)).toEqual([]);
    const ws = nhanChungKetQua(s);
    expect(ws).toHaveLength(1);
    const [w] = ws;
    expect(w.foot).toEqual(pt("B"));
    expect(w.from).toEqual(pt("C"));
    expect(nhanChungVuongGocHopLe(s, w, "sab")).toBe(true);
    const nhom = vatNhanChung(w, [], undefined, false, doanDaVe(s.objects));
    // BC và cạnh tới uTo đều là cạnh của khối ⇒ chỉ còn ô vuông và chấm chân, không nét đứt nào chồng lên chúng.
    expect(nhom.children.filter((x) => (x as THREE.Line).isLine && !x.userData?.gocVuongDonVi)).toHaveLength(0);
  });
});

describe("đoạn chứng minh không vẽ chồng lên cạnh đã có", () => {
  it("the-tich-chop: chiều cao SA mang chứng chỉ vuông góc tại A, không sinh trùng nhân chứng thứ hai; AB là cạnh đáy ⇒ không vẽ đoạn chứng minh thứ hai", () => {
    const s = canh("the-tich-chop");
    const sa = s.objects.find((o) => o.id === "chieu_cao_SA")!;
    expect(sa.perpendicular_witness?.can_present_as_proven).toBe(true);
    expect(toVec3(sa.perpendicular_witness!.foot)).toEqual(toVec3(s.objects.find((o) => o.id === "A")!.xyz!));
    expect(nhanChungKetQua(s)).toEqual([]);
    const w: WitnessShown = {
      id: "chieu_cao_SA",
      vai: "hinh_chieu",
      from: toVec3(s.objects.find((o) => o.id === "S")!.xyz!),
      foot: toVec3(sa.perpendicular_witness!.foot),
      u: toVec3(sa.perpendicular_witness!.marker.u),
      v: toVec3(sa.perpendicular_witness!.marker.v),
      uTo: toVec3(s.objects.find((o) => o.id === "B")!.xyz!),
    };
    const nhom = vatNhanChung(w, [], undefined, false, doanDaVe(s.objects));
    expect(nhom.children.some((x) => x.name.startsWith("witness_leg:"))).toBe(false);
  });
});

describe("khoảng cách hai đường chéo nhau: đoạn vuông góc chung do backend phát", () => {
  // Chóp S(0,0,2), đáy vuông cạnh 1. AB (trục x) và SD chéo nhau; kiểm tay: P = A, Q = (0, 4/5, 2/5);
  // điểm có tên gần Q nhất trên SD là D (|QD|² = 1/5 < |QS|² = 16/5); (D − Q)·(P − Q) = −4/25 + 4/25 = 0.
  const pt = (id: string, xyz: string[]) => ({ id, type: "point3", label: id, notation: id, xyz });
  const w = {
    relation: "common_perpendicular", from: "sd", from_point: ["0", "4/5", "2/5"], foot: ["0", "0", "0"], on: "ab",
    marker: { u: ["1", "0", "0"], v: ["0", "4/5", "2/5"], u_to: "B" },
    second: { foot: ["0", "4/5", "2/5"], on: "sd", marker: { u: ["0", "1/5", "-2/5"], v: ["0", "-4/5", "-2/5"], u_to: "D" } },
  };
  const canhCo = (_w: unknown) => ({
    objects: [pt("A", ["0", "0", "0"]), pt("B", ["1", "0", "0"]), pt("D", ["0", "1", "0"]), pt("S", ["0", "0", "2"]),
      { id: "ab", type: "line3", label: "AB", point: ["0", "0", "0"], direction: ["1", "0", "0"] },
      { id: "sd", type: "line3", label: "SD", point: ["0", "0", "2"], direction: ["0", "1", "-2"] }],
    events: [], free_objects: [],
  }) as unknown as Scene3D;
  const muc = (witness: unknown) => [{ id: "d", kind: "distance", role: "result", subject_ids: ["ab", "sd"],
    anchor: "witness", witness, text: "", priority: 1, related: true }] as Parameters<typeof witnessesShown>[1];

  it("hai dấu vuông góc, mỗi chân một dấu; đoạn PQ chỉ vẽ một lần", () => {
    const ws = witnessesShown(canhCo(w), muc(w));
    expect(ws).toHaveLength(2);
    expect([ws[0].foot, ws[0].from, ws[0].uTo]).toEqual([[0, 0, 0], [0, 0.8, 0.4], [1, 0, 0]]);
    expect([ws[1].foot, ws[1].from, ws[1].uTo]).toEqual([[0, 0.8, 0.4], [0, 0, 0], [0, 1, 0]]);
    expect([ws[0].khongVeDoan, ws[1].khongVeDoan]).toEqual([undefined, true]);
    const nhom = vatNhanChung(ws[1], [], undefined, false, []);
    expect(nhom.children.some((x) => x.name.startsWith("witness_leg:"))).toBe(true);
    expect(nhom.children.filter((x) => (x as THREE.Line).isLine && !x.name && !x.userData?.gocVuongDonVi)).toHaveLength(0);
  });

  it("nhãn neo ở trung điểm PQ", () => {
    expect(annotationAnchor(canhCo(w), { anchor: "witness", subject_ids: ["ab", "sd"], witness: w as never }))
      .toEqual([0, 0.4, 0.2]);
  });

  it("dấu thứ hai sai ⇒ không vẽ cả cặp (fail-closed)", () => {
    const sai = { ...w, second: { ...w.second, marker: { ...w.second.marker, v: ["0", "1", "0"] } } };
    expect(witnessesShown(canhCo(sai), muc(sai))).toEqual([]);
  });
});

describe("dấu ⊥ trên cạnh khối thay cho đường thẳng đã ẩn", () => {
  // SB ⊥ BC tại B: `BC` chỉ có mặt như một CẠNH của khối; đường thẳng mang nó là vật phụ không vẽ, không ghi hai đầu mút.
  const canhThayDuong = (direction: [string, string, string]): Scene3D => ({
    objects: [
      { id: "A", type: "point3", xyz: ["0", "0", "0"] }, { id: "B", type: "point3", xyz: ["1", "0", "0"] },
      { id: "C", type: "point3", xyz: ["1", "1", "0"] }, { id: "S", type: "point3", xyz: ["0", "0", "1"] },
      { id: "khoi", type: "solid", vertex_ids: ["A", "B", "C", "S"], faces: [[0, 1, 2], [0, 1, 3], [1, 2, 3], [2, 0, 3]] },
      { id: "duong_phu", type: "line3", visual_role: "superseded_math_helper", depends: [], point: ["1", "0", "0"], direction },
      {
        id: "SB", type: "segment3", endpoint_ids: ["S", "B"], depends: ["S", "B"],
        perpendicular_witness: {
          from: "S", foot_id: "B", foot: ["1", "0", "0"], on: "duong_phu", status: "PROVEN",
          marker: { u: ["0", "1", "0"], v: ["-1", "0", "1"] },
        },
      },
    ],
    events: [],
  }) as unknown as Scene3D;
  const dau = (s: Scene3D, bo: string[] = []) =>
    resolveCertifiedRightAngleMarkers(s, s.objects.filter((o) => o.id !== "duong_phu" && !bo.includes(o.id))).map((m) => m.id);

  it("cạnh nằm đúng trên đường thẳng ấy đang được vẽ: có dấu", () => {
    expect(dau(canhThayDuong(["0", "1", "0"]))).toEqual(["perp:SB:1"]);
  });

  it("không có nét nào trên đường thẳng ấy: không có dấu", () => {
    expect(dau(canhThayDuong(["0", "1", "0"]), ["khoi"])).toEqual([]);
    expect(dau(canhThayDuong(["0", "1", "5"]))).toEqual([]);
  });
});

describe("biên của mặt phẳng đang vẽ là một nét như mọi nét khác", () => {
  // S.ABCD với mặt phẳng (SBD): BD chỉ có mặt như cạnh tím của mặt phẳng, M là trung điểm của nó.
  const diem: Record<string, string[]> = { A: ["0", "0", "0"], B: ["1", "0", "0"], C: ["1", "1", "0"], D: ["0", "1", "0"], S: ["0", "0", "1"], M: ["1/2", "1/2", "0"] };
  const khoi = ["A", "B", "C", "D", "S"];
  const s = {
    objects: [
      ...Object.entries(diem).map(([id, xyz]) => ({ id, type: "point3", notation: id, xyz, depends: [] })),
      { id: "khoi", type: "solid", depends: khoi, vertex_ids: khoi, vertices: khoi.map((x) => diem[x]), faces: [[0, 1, 2, 3], [4, 0, 1], [4, 1, 2], [4, 2, 3], [4, 3, 0]] },
      { id: "SBD", type: "plane3", notation: "(SBD)", depends: ["S", "B", "D"], point: diem.S, normal: ["1", "1", "1"] },
    ],
    events: [],
    equal_segment_marks: [{ midpoint_id: "M", endpoint_a_id: "B", endpoint_b_id: "D", point_a: diem.B, midpoint: diem.M, point_b: diem.D, tick_count: 1, step_index: 0 }],
  } as unknown as Scene3D;
  const khongMatPhang = s.objects.filter((o) => o.type !== "plane3");
  const BD = (vien: [Vec3, Vec3][]) => vien.filter((d) => d.every((p) => Math.abs(p[0] + p[1] - 1) < 1e-9 && Math.abs(p[2]) < 1e-9));

  it("cho ra đúng cạnh BD khi (SBD) đang vẽ, và không gì khi nó ẩn", () => {
    expect(BD(vienMatPhangDangVe(s, s.objects))).toHaveLength(1);
    expect(vienMatPhangDangVe(s, khongMatPhang)).toEqual([]);
  });

  it("vạch bằng nhau của hai nửa BM, MD nằm được trên biên ấy", () => {
    const dau = (hien: SceneObject[]) => resolveVisibleEqualSegmentMarks(s, hien, 0, vienMatPhangDangVe(s, hien)).map((m) => m.midpoint_id);
    expect(dau(s.objects)).toEqual(["M"]);
    expect(dau(khongMatPhang)).toEqual([]);
  });
});

describe("chấm chân không chồng lên một điểm có tên", () => {
  const s = canh("vuong-goc-chop");
  const w = nhanChungKetQua(s)[0]!;
  const chams = (nhom: THREE.Group) => nhom.children.filter((x) => (x as THREE.Mesh).isMesh);

  it("chân ≡ đỉnh B đã vẽ ⇒ không có chấm chân thứ hai (B không bị tô thành điểm dẫn xuất)", () => {
    const B = toVec3(s.objects.find((o) => o.id === "B")!.xyz!);
    expect(chams(vatNhanChung(w, [], undefined, false, doanDaVe(s.objects), [B]))).toHaveLength(0);
  });

  it("chân không trùng điểm có tên nào ⇒ chấm chân vẫn đánh dấu chân", () => {
    expect(chams(vatNhanChung(w, [], undefined, false, doanDaVe(s.objects), []))).toHaveLength(1);
  });
});

describe("dedup góc vuông đồng phẳng vs vuông góc, min_step, và doanNhuongCanh cho given", () => {
  const mkPt = (id: string, xyz: [string, string, string]): Scene3D["objects"][number] => ({
    id, label: id, notation: id, type: "point3", render: "point_marker", origin: "given", producer: null, depends: [], xyz,
  });

  it("chỉ kích hoạt chứng chỉ đoạn có min_step đúng bước dựng và từ chối trước bước đó", () => {
    const scene = {
      objects: [
        mkPt("A", ["0", "0", "0"]),
        mkPt("B", ["1", "0", "0"]),
        mkPt("C", ["0", "1", "0"]),
        mkPt("S", ["0", "0", "2"]),
        {
          id: "seg_S_A",
          type: "segment3",
          render: "segment",
          origin: "given",
          producer: null,
          depends: ["S", "A"],
          endpoint_ids: ["S", "A"],
          point_a: ["0", "0", "2"],
          point_b: ["0", "0", "0"],
          perpendicular_witness: {
            certificate: "exact-gram-line-plane-orthogonality/1",
            status: "PROVEN",
            can_present_as_proven: true,
            from: "S",
            foot_id: "A",
            foot: ["0", "0", "0"],
            on: "base",
            min_step: 2,
            marker: { u: ["1", "0", "0"], v: ["0", "0", "1"] },
          },
        },
      ],
      events: [],
      free_objects: [],
    } as unknown as Scene3D;

    expect(resolveCertifiedRightAngleMarkers(scene, scene.objects, { stepIndex: 1 })).toHaveLength(0);
    const active = resolveCertifiedRightAngleMarkers(scene, scene.objects, { stepIndex: 2 });
    expect(active).toHaveLength(1);
    expect(active[0]!.footId).toBe("A");
  });

  it("gộp hai dấu đồng phẳng cùng chân nhưng giữ nguyên dấu ở mặt phẳng trực giao (cùng đỉnh)", () => {
    const scene = {
      objects: [
        mkPt("A", ["0", "0", "0"]),
        mkPt("B", ["1", "0", "0"]),
        mkPt("D", ["0", "1", "0"]),
        mkPt("S", ["0", "0", "2"]),
        {
          id: "seg_1",
          type: "segment3",
          render: "segment",
          origin: "derived",
          producer: "op.test",
          depends: ["S", "A"],
          endpoint_ids: ["S", "A"],
          point_a: ["0", "0", "2"],
          point_b: ["0", "0", "0"],
          perpendicular_witness: {
            certificate: "exact-gram-line-plane-orthogonality/1",
            status: "PROVEN",
            can_present_as_proven: true,
            from: "S",
            foot_id: "A",
            foot: ["0", "0", "0"],
            on: "ab",
            marker: { u: ["1", "0", "0"], v: ["0", "0", "1"] },
          },
        },
        {
          id: "seg_2",
          type: "segment3",
          render: "segment",
          origin: "derived",
          producer: "op.test",
          depends: ["S", "A"],
          endpoint_ids: ["S", "A"],
          point_a: ["0", "0", "2"],
          point_b: ["0", "0", "0"],
          perpendicular_witness: {
            certificate: "exact-gram-line-plane-orthogonality/1",
            status: "PROVEN",
            can_present_as_proven: true,
            from: "S",
            foot_id: "A",
            foot: ["0", "0", "0"],
            on: "ab",
            marker: { u: ["-1", "0", "0"], v: ["0", "0", "1"] },
          },
        },
        {
          id: "seg_base",
          type: "segment3",
          render: "segment",
          origin: "given",
          producer: null,
          depends: ["A", "D"],
          endpoint_ids: ["A", "D"],
          point_a: ["0", "0", "0"],
          point_b: ["0", "1", "0"],
          perpendicular_witness: {
            certificate: "exact-gram-line-plane-orthogonality/1",
            status: "PROVEN",
            can_present_as_proven: true,
            from: "D",
            foot_id: "A",
            foot: ["0", "0", "0"],
            on: "ab",
            marker: { u: ["1", "0", "0"], v: ["0", "1", "0"] },
          },
        },
      ],
      events: [],
      free_objects: [],
    } as unknown as Scene3D;

    const markers = resolveCertifiedRightAngleMarkers(scene, scene.objects);
    expect(markers.length).toBeGreaterThanOrEqual(2);
  });

  it("doanNhuongCanh nhận biết cạnh khối origin='given' thiếu boundary_edge_ids theo vị trí và không nhường khi tách khối", () => {
    const objs = [
      {
        id: "solid_main",
        type: "solid",
        render: "mesh",
        origin: "given",
        producer: null,
        depends: ["A", "B", "C"],
        vertex_ids: ["A", "B", "C"],
        vertices: [["0", "0", "0"], ["1", "0", "0"], ["0", "1", "0"]],
        faces: [[0, 1, 2]],
      },
      {
        id: "edge_given_A_B",
        type: "segment3",
        render: "segment",
        origin: "given",
        producer: null,
        depends: ["A", "B"],
        endpoint_ids: ["A", "B"],
        point_a: ["0", "0", "0"],
        point_b: ["1", "0", "0"],
      },
    ] as unknown as Scene3D["objects"];

    expect(doanNhuongCanh(objs, () => "same").has("edge_given_A_B")).toBe(true);
    expect(doanNhuongCanh(objs, (id) => id).has("edge_given_A_B")).toBe(false);
  });
});


describe("đường ⊥ mặt phẳng (SO ⊥ (ABC), cạnh trong mặt phẳng chỉ là phương): một ký hiệu, không thành vạch kéo dài SO", () => {
  const scene = structuredClone(lineperpPlaneFixture.scene3d) as unknown as Scene3D;
  const doanSO = (k: number) => objectsAt(scene, k).find((o) => o.id === "seg_S_O")!;
  const certSO = (k: number) =>
    resolveCertifiedRightAngleMarkers(scene, objectsAt(scene, k), { stepIndex: k }).filter((m) => m.sourceObjectId === "seg_S_O");
  const dungDoan = (k: number) => buildObject3D(doanSO(k), false, 0.18, [], undefined, undefined, undefined, false, "primary",
    true, true, false, scene, undefined, undefined, undefined, objectsAt(scene, k), k)!;
  const kCoAO = scene.events.findIndex((_, k) => objectsAt(scene, k).some((o) => o.id === "seg_A_O"));

  it("khi đoạn đã tự vẽ dấu (cạnh dọc OA), lớp chứng nhận không vẽ dấu thứ hai cho cùng nhân chứng", () => {
    expect(kCoAO).toBeGreaterThan(0);
    const cert = certSO(kCoAO);
    expect(cert.map((m) => m.id)).toEqual(["perp:seg_S_O:1"]);
    const doan = dungDoan(kCoAO);
    const inline: { foot: Vec3; u: Vec3; v: Vec3 }[] = [];
    doan.traverse((n) => { const g = n.userData?.gocVuongDonVi; if (g) inline.push({ foot: g.foot, u: g.u, v: g.v }); });
    expect(inline).toHaveLength(1);
    expect(chonDauChungNhan(cert, inline, dauChungNhanDaCoChu([doan]))).toEqual([]);
  });

  it("trước khi có nét qua O trong mặt phẳng: dấu chứng nhận mang cạnh TỰ DO; có nét dọc cạnh ⇒ cạnh cố định", () => {
    const k = kCoAO - 1;
    expect(dauChungNhanDaCoChu([dungDoan(k)]).has("perp:seg_S_O:1")).toBe(false);
    const [m] = certSO(k);
    expect(m.planeDirections).toBeDefined();
    expect(mienCanhTuDo(m, doanDaVe(objectsAt(scene, k)))).toEqual(m.planeDirections);
    const quaChanDocU: [Vec3, Vec3] = [
      [m.foot[0] - m.rayU[0], m.foot[1] - m.rayU[1], m.foot[2] - m.rayU[2]],
      [m.foot[0] + m.rayU[0], m.foot[1] + m.rayU[1], m.foot[2] + m.rayU[2]],
    ];
    expect(mienCanhTuDo(m, [quaChanDocU])).toBeUndefined();
  });

  it("nhìn gần cạnh-trên: cạnh tự do xoay trong mặt phẳng cho ô vuông mở; chân, cạnh v và quan hệ ⊥ giữ nguyên", () => {
    const [m] = certSO(kCoAO - 1);
    const dau = dauGocVuong(m.foot, m.rayU, m.rayV, 0.2, 0.3, 0x0f766e);
    const d = dau.userData.gocVuongDonVi as { u: Vec3; v: Vec3; mienU?: [Vec3, Vec3] };
    d.mienU = mienCanhTuDo(m, doanDaVe(objectsAt(scene, kCoAO - 1)));
    const nhom = new THREE.Group();
    nhom.add(dau);
    const cam = new THREE.PerspectiveCamera(50, 16 / 9, 0.1, 200);
    // Tia nhìn gần nằm trong mặt phẳng (rayU, rayV): ô vuông gốc bẹp thành một vạch dọc SO.
    cam.position.set(m.foot[0] + 6 * m.rayU[0], m.foot[1] + 6 * m.rayU[1] + 0.25, m.foot[2] + 1.5);
    cam.lookAt(...m.foot);
    cam.updateMatrixWorld(true);
    const moCua = (u: Vec3) => {
      const r = new THREE.Vector3(...m.foot).sub(cam.position).normalize();
      const n = new THREE.Vector3(...u).cross(new THREE.Vector3(...m.rayV)).normalize();
      return Math.abs(r.dot(n));
    };
    expect(moCua(m.rayU)).toBeLessThan(0.1);
    datCoGocVuong([nhom], cam, 720);
    expect(dau.visible).toBe(true);
    expect(moCua(d.u)).toBeGreaterThan(0.5);
    expect(d.v).toEqual(m.rayV);
    expect(Math.abs(vh(d.u, m.rayV))).toBeLessThan(1e-9);
    chanNgamDinh(dinhDau(nhom)).forEach((x, i) => expect(x).toBeCloseTo(m.foot[i], SO));
    const daChon = [...d.u];
    datCoGocVuong([nhom], cam, 720);
    expect(d.u).toEqual(daChon);
  });
});


describe("cổng bền: một ký hiệu cho mỗi (chân, quan hệ đường ⊥ mặt phẳng) ở MỌI bước", () => {
  type DauCo = { foot: Vec3; u: Vec3; v: Vec3 };
  /** Đúng đường của view: dấu nội tuyến của mọi đoạn mang nhân chứng, rồi `chonDauChungNhan` cho lớp chứng nhận. */
  const dauTaiBuoc = (scene: Scene3D, k: number) => {
    const vis = objectsAt(scene, k);
    const built = vis.filter((o) => o.type === "segment3" && (o.perpendicular_witness ?? o.annotation?.witness))
      .flatMap((o) => buildObject3D(o, false, 0.18, [], undefined, undefined, undefined, false, "primary", true, true, false,
        scene, undefined, undefined, undefined, vis, k) ?? []);
    const inline: DauCo[] = [];
    for (const b of built) b.traverse((n) => { const g = n.userData?.gocVuongDonVi; if (g) inline.push({ foot: g.foot, u: g.u, v: g.v }); });
    const kept = chonDauChungNhan(resolveCertifiedRightAngleMarkers(scene, vis, { stepIndex: k }), inline, dauChungNhanDaCoChu(built));
    return { inline, kept };
  };
  const trungTaiBuoc = (scene: Scene3D, k: number) => {
    const { inline, kept } = dauTaiBuoc(scene, k);
    return kept.filter((m, i) => trungDauDuongMatPhang(m, [...inline,
      ...kept.filter((_, j) => j !== i).map((x) => ({ foot: x.foot, u: x.rayU, v: x.rayV }))])).map((m) => `${k}:${m.id}`);
  };
  const canh: [string, Scene3D][] = [
    ["SO ⊥ đáy (đoạn)", structuredClone(lineperpPlaneFixture.scene3d) as unknown as Scene3D],
    ["MO và trục Δ ⊥ đáy", structuredClone(lineperpPlaneAxisFixture.scene3d) as unknown as Scene3D],
    ...GEOMETRY_SAMPLES.flatMap((m): [string, Scene3D][] => {
      const sc = (m.envelope as unknown as { scene3d?: Scene3D }).scene3d;
      return sc?.events ? [[m.id, structuredClone(sc)]] : [];
    }),
  ];

  it.each(canh)("%s", (_ten, scene) => {
    expect(scene.events.flatMap((_, k) => trungTaiBuoc(scene, k))).toEqual([]);
  });

  it("trục Δ và đoạn MO cùng ⊥ đáy tại O: từ bước dựng Δ trở đi, O mang đúng MỘT dấu cho quan hệ ấy", () => {
    const scene = structuredClone(lineperpPlaneAxisFixture.scene3d) as unknown as Scene3D;
    const kTruc = scene.events.findIndex((_, k) => objectsAt(scene, k).some((o) => o.type === "line3" && o.perpendicular_witness));
    expect(kTruc).toBeGreaterThan(0);
    for (let k = kTruc; k < scene.events.length; k++) {
      const cert = resolveCertifiedRightAngleMarkers(scene, objectsAt(scene, k), { stepIndex: k })
        .filter((m) => m.planeDirections && cungPhuong(m.rayV, [0, 0, 1]) > 0.995);
      expect(cert.length, `bước ${k}: Δ và MO đều được chứng nhận`).toBeGreaterThanOrEqual(2);
      const chanO = cert[0].foot;
      const { inline, kept } = dauTaiBuoc(scene, k);
      const daVe = [...inline, ...kept.map((m) => ({ foot: m.foot, u: m.rayU, v: m.rayV }))]
        .filter((d) => dai(tru(d.foot, chanO)) < 1e-9 && cungPhuong(d.v, [0, 0, 1]) > 0.995);
      expect(daVe, `bước ${k}`).toHaveLength(1);
    }
  });

  it("hai dấu không đồng phẳng cùng chân trên cạnh chung hướng +u tự đảo cánh bướm -u; nhiều dấu thẳng đứng cùng góc giữ đúng 1 dấu", () => {
    // 1. Butterfly -u flip: AM ⊥ BD và A'M ⊥ BD cùng chân M = (1, 1, 0), cùng u = (1, 0, 0), v khác phương
    const m1 = dauGocVuong([1, 1, 0], [1, 0, 0], [0, 1, 0], 0.2, 0.3, 0x0f766e);
    const m2 = dauGocVuong([1, 1, 0], [1, 0, 0], [0, 0.6, 0.8], 0.2, 0.3, 0x0f766e);
    const rootB = new THREE.Group();
    rootB.add(m1, m2);
    const cam = new THREE.PerspectiveCamera(45, 16 / 9, 0.1, 200);
    cam.position.set(6, -6, 5);
    cam.lookAt(1, 1, 0);
    cam.updateMatrixWorld(true);
    expect(datCoGocVuong([rootB], cam, 720)).toBe(2);
    const d1 = m1.userData.gocVuongDonVi as { u: Vec3 };
    const d2 = m2.userData.gocVuongDonVi as { u: Vec3 };
    // Hai vector u phải ngược chiều nhau (tích vô hướng ≈ -1) để không đè cạnh nhau tại chân M
    expect(d1.u[0] * d2.u[0] + d1.u[1] * d2.u[1] + d1.u[2] * d2.u[2]).toBeLessThan(-0.98);

    // 2. Hai dấu thẳng đứng cùng góc A = (0, 0, 0) (SA ⊥ AB và SA ⊥ AD) chỉ giữ đúng 1 dấu đại diện
    const v1 = dauGocVuong([0, 0, 0], [1, 0, 0], [0, 0, 1], 0.2, 0.3, 0x0f766e);
    const v2 = dauGocVuong([0, 0, 0], [0, 1, 0], [0, 0, 1], 0.2, 0.3, 0x0f766e);
    const rootV = new THREE.Group();
    rootV.add(v1, v2);
    expect(datCoGocVuong([rootV], cam, 720)).toBe(1);
  });

  it("chân tại đầu mút cạnh (không có nét tiếp tục theo -u): tuyệt đối không lật cánh bướm ra khoảng trống và giữ đủ cả hai dấu nhị diện", () => {
    // 1. Kiểm tra trực tiếp helper định hướng có dấu tại đầu mút vs nội điểm vs điểm nối hai đoạn thẳng hàng
    const canhYZ: [Vec3, Vec3] = [[5, 0, 0], [5, 7, 0]];
    expect(coDoanTheoHuongCoDau([5, 0, 0], [0, 1, 0], [canhYZ])).toBe(true);
    expect(coDoanTheoHuongCoDau([5, 0, 0], [0, -1, 0], [canhYZ])).toBe(false);
    expect(coDoanTheoHuongCoDau([5, 3.5, 0], [0, 1, 0], [canhYZ])).toBe(true);
    expect(coDoanTheoHuongCoDau([5, 3.5, 0], [0, -1, 0], [canhYZ])).toBe(true);
    expect(
      coDoanTheoHuongCoDau([5, 3.5, 0], [0, -1, 0], [[[5, 0, 0], [5, 3.5, 0]], [[5, 3.5, 0], [5, 7, 0]]]),
    ).toBe(true);

    // 2. Hình chóp tổng quát P.XYZ vuông tại Y (X=(0,0,0), Y=(5,0,0), Z=(5,7,0), P=(0,0,5)):
    //    hai tia nhị diện YX ⊥ YZ và YP ⊥ YZ cùng gặp tại ĐẦU MÚT Y của cạnh YZ.
    const ex3 = (x: number, y: number, z: number): [string, string, string] => [String(x), String(y), String(z)];
    const pt = (id: string, xyz: [string, string, string]): SceneObject => ({
      id, type: "point3", render: "point_marker", producer: "given", label: `Điểm ${id}`, notation: id, role: "Điểm",
      depends: [], display_group: ["given"], xyz, origin: "given",
    });
    const lnYZ: SceneObject = {
      id: "ln_Y_Z", type: "line3", render: "line", producer: "given", label: "YZ", notation: "YZ", role: "YZ",
      depends: ["Y", "Z"], display_group: ["given", "edge_line_ref"],
      point: ex3(5, 0, 0), direction: ex3(0, 7, 0), origin: "given",
    };
    const segYZ: SceneObject = {
      id: "edge_Y_Z", type: "segment3", render: "segment", producer: "given", label: "Cạnh YZ", notation: "YZ", role: "Cạnh YZ",
      depends: ["Y", "Z"], display_group: ["given", "edge"],
      endpoints: [ex3(5, 0, 0), ex3(5, 7, 0)], endpoint_ids: ["Y", "Z"], origin: "given",
    };
    const makePair = (onTarget: string) => {
      const segXY: SceneObject = {
        id: "edge_X_Y", type: "segment3", render: "segment", producer: "given", label: "Cạnh XY", notation: "XY", role: "Cạnh XY",
        depends: ["X", "Y"], display_group: ["given", "edge"],
        endpoints: [ex3(0, 0, 0), ex3(5, 0, 0)], endpoint_ids: ["X", "Y"], origin: "given",
        perpendicular_witness: {
          from: "X", foot_id: "Y", foot: ex3(5, 0, 0), on: onTarget,
          relation: "line_perp_line", rule: "dihedral_ray_perp_edge",
          marker: { u: ex3(0, 7, 0), v: ex3(-5, 0, 0) },
          certificate: "exact-gram-line-plane-orthogonality/1", status: "PROVEN",
          can_present_as_proven: true, min_step: 3,
        },
      };
      // Cố ý đảo ngược dấu marker.u = [0, -7, 0] để kiểm tra cả cơ chế kéo cạnh về đúng chiều dương +YZ
      const segPY: SceneObject = {
        id: "edge_P_Y", type: "segment3", render: "segment", producer: "given", label: "Cạnh PY", notation: "PY", role: "Cạnh PY",
        depends: ["P", "Y"], display_group: ["given", "edge"],
        endpoints: [ex3(0, 0, 5), ex3(5, 0, 0)], endpoint_ids: ["P", "Y"], origin: "given",
        perpendicular_witness: {
          from: "P", foot_id: "Y", foot: ex3(5, 0, 0), on: onTarget,
          relation: "line_perp_line", rule: "dihedral_ray_perp_edge",
          marker: { u: ex3(0, -7, 0), v: ex3(-5, 0, 5) },
          certificate: "exact-gram-line-plane-orthogonality/1", status: "PROVEN",
          can_present_as_proven: true, min_step: 3,
        },
      };
      return { segXY, segPY };
    };
    const cam = new THREE.PerspectiveCamera(45, 16 / 9, 0.1, 200);
    cam.position.set(14, -4, 9);
    cam.lookAt(3, 2, 1.5);
    cam.updateMatrixWorld(true);

    // 2a. Đường nội tuyến `buildObject3D` (`on = edge_Y_Z` đang hiển thị trực tiếp)
    const { segXY: inXY, segPY: inPY } = makePair("edge_Y_Z");
    const visInline: SceneObject[] = [
      pt("X", ex3(0, 0, 0)), pt("Y", ex3(5, 0, 0)), pt("Z", ex3(5, 7, 0)), pt("P", ex3(0, 0, 5)),
      segYZ, inXY, inPY,
    ];
    const sceneInline: Scene3D = {
      objects: [...visInline, lnYZ],
      events: [{ step_index: 3, action: "CREATE", object: "edge_P_Y", depends: [], explanation: "", semantic_kind: "GEOMETRY_CONSTRUCTION" }],
      free_objects: [],
      formation: { steps: [] },
    };
    const rootInline = new THREE.Group();
    rootInline.add(
      buildObject3D(inXY, false, 0.18, [[0, 0, 0], [5, 0, 0], [5, 7, 0], [0, 0, 5]], undefined, undefined, undefined, false,
        "primary", true, true, false, sceneInline, undefined, undefined, undefined, visInline, 3)!,
      buildObject3D(inPY, false, 0.18, [[0, 0, 0], [5, 0, 0], [5, 7, 0], [0, 0, 5]], undefined, undefined, undefined, false,
        "primary", true, true, false, sceneInline, undefined, undefined, undefined, visInline, 3)!,
    );
    expect(datCoGocVuong([rootInline], cam, 720)).toBe(2);
    const inlineMarkers: { u: Vec3; canFlipU?: boolean; visible: boolean }[] = [];
    rootInline.traverse((node) => {
      const gv = node.userData?.gocVuongDonVi as { u: Vec3; canFlipU?: boolean } | undefined;
      if (gv) inlineMarkers.push({ u: gv.u, canFlipU: gv.canFlipU, visible: node.visible });
    });
    expect(inlineMarkers).toHaveLength(2);
    for (const mk of inlineMarkers) {
      expect(mk.visible).toBe(true);
      expect(mk.canFlipU).toBe(false);
      expect(mk.u[1]).toBeGreaterThan(0.99);
    }

    // 2b. Đường lớp chứng nhận (`on = ln_Y_Z` bị thay thế bởi `edge_Y_Z` — giống hệt ca nhị diện tại đỉnh B)
    const { segXY: certXY, segPY: certPY } = makePair("ln_Y_Z");
    const visCert: SceneObject[] = [
      pt("X", ex3(0, 0, 0)), pt("Y", ex3(5, 0, 0)), pt("Z", ex3(5, 7, 0)), pt("P", ex3(0, 0, 5)),
      segYZ, certXY, certPY,
    ];
    const sceneCert: Scene3D = {
      objects: [...visCert, lnYZ],
      events: [{ step_index: 3, action: "CREATE", object: "edge_P_Y", depends: [], explanation: "", semantic_kind: "GEOMETRY_CONSTRUCTION" }],
      free_objects: [],
      formation: { steps: [] },
    };
    const doanVis = doanDaVe(visCert);
    const certSpecs = chonDauChungNhan(resolveCertifiedRightAngleMarkers(sceneCert, visCert, { stepIndex: 3 }), [], new Set());
    expect(certSpecs).toHaveLength(2);
    const rootCert = new THREE.Group();
    for (const m of certSpecs) {
      const hasPos = coDoanTheoHuongCoDau(m.foot, m.rayU, doanVis);
      const hasNeg = coDoanTheoHuongCoDau(m.foot, [-m.rayU[0], -m.rayU[1], -m.rayU[2]], doanVis);
      const uGrounded: Vec3 = (!hasPos && hasNeg) ? [-m.rayU[0], -m.rayU[1], -m.rayU[2]] : m.rayU;
      const line = dauGocVuong(m.foot, uGrounded, m.rayV, 0.2, 0.4, 0x0f766e);
      (line.userData.gocVuongDonVi as { canFlipU?: boolean }).canFlipU = hasPos && hasNeg;
      rootCert.add(line);
    }
    expect(datCoGocVuong([rootCert], cam, 720)).toBe(2);
    rootCert.traverse((node) => {
      const gv = node.userData?.gocVuongDonVi as { u: Vec3; canFlipU?: boolean } | undefined;
      if (gv) {
        expect(node.visible).toBe(true);
        expect(gv.canFlipU).toBe(false);
        expect(gv.u[1]).toBeGreaterThan(0.99);
      }
    });

    // 3. Tooltip cho quan hệ đường ⊥ đường không bọc dấu ngoặc mặt phẳng `(YZ)`
    const tip = resolveStudentObjectPresentation(sceneCert, certXY.id);
    expect(tip?.description).toContain("XY ⊥ YZ");
    expect(tip?.description).not.toContain("(YZ)");
  });
});
