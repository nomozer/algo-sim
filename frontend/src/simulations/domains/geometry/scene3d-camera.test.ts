import { describe, expect, it } from "vitest";
import { readFileSync } from "node:fs";
import { fileURLToPath } from "node:url";
import * as THREE from "three";
import {
  chonHuongNhin, danhGiaGocNhin, datNguong, doLuoiGocNhin, doRoDoanDung, hopBaoCuaDiem, huongLenHienThi, khungGocVuong,
  khungNhinSuPham, khungNhinVua, type Diem3, type KhungNhin, tiLeHinhChieu,
} from "./scene3d-camera";
import { cauTrucGocNhin, type Scene3D, type SceneObject } from "./scene3d-model";
import { cauTrucSuPham } from "./scene3d-semantic-policy";

/**
 * GÓC NHÌN SƯ PHẠM trên sáu family đo (w10).
 *
 * Cảnh lấy nguyên từ fixture đã đóng băng của lượt cross-family — toạ độ hình
 * học của w10 không đổi, chỉ lớp trình bày đổi. Kích thước khung là khung vẽ
 * THẬT mà trình duyệt đo ở w09: desktop 1318×464, mobile 340×418, fov 50°.
 *
 * Ngưỡng điểm ảnh gắn với NHÃN ĐIỂM (`.geo3d-label`: chữ 13px × 1.2 + đệm 2px
 * ≈ 18px cao): hai đỉnh cách nhau ít hơn hai nhãn thì nhãn chồng nhau; một đỉnh
 * cách cạnh khác ít hơn một nhãn thì nhãn nằm lên cạnh.
 */
const FIXTURES = fileURLToPath(new URL(
  "../../../../tests/fixtures/rendering/"
  + "cross-family-hidden-line-occlusion/inputs/fixtures/",
  import.meta.url));
const FAMILIES = ["triangular_pyramid", "triangular_prism", "rectangular_pyramid",
  "cuboid", "cube", "cross_section"] as const;
const KHUNG = { desktop: [1318, 464], mobile: [340, 418] } as const;
const FOV = 50;
const NHAN_PX = 18;

const canh = (f: string): Scene3D =>
  JSON.parse(readFileSync(`${FIXTURES}${f}_positive.json`, "utf8")).envelope.scene3d;

/** Chiếu bằng CHÍNH camera three.js mà renderer dùng (Z-up, lookAt). */
function doDiemAnh(kn: KhungNhin, w: number, h: number, f: string) {
  const { diem, canh: ds } = cauTrucGocNhin(canh(f).objects);
  const cam = new THREE.PerspectiveCamera(FOV, w / h, 0.1, 1000);
  cam.up.set(0, 0, 1);
  cam.position.set(...kn.viTri);
  cam.lookAt(...kn.nhinVao);
  cam.updateMatrixWorld();
  const px = diem.map((p) => {
    const v = new THREE.Vector3(...p).project(cam);
    return [(v.x + 1) / 2 * w, (1 - v.y) / 2 * h];
  });
  const xs = px.map((p) => p[0]);
  const ys = px.map((p) => p[1]);
  const lap = Math.max((Math.max(...xs) - Math.min(...xs)) / w, (Math.max(...ys) - Math.min(...ys)) / h);
  let dinh = Infinity;
  for (let i = 0; i < px.length; i++) {
    for (let j = i + 1; j < px.length; j++) {
      dinh = Math.min(dinh, Math.hypot(px[i][0] - px[j][0], px[i][1] - px[j][1]));
    }
  }
  const tren3 = (i: number, a: number, b: number) => {
    const A = new THREE.Vector3(...diem[a]);
    const B = new THREE.Vector3(...diem[b]);
    return new THREE.Line3(A, B).closestPointToPoint(new THREE.Vector3(...diem[i]), true, new THREE.Vector3())
      .distanceTo(new THREE.Vector3(...diem[i])) < 1e-6;
  };
  let dinhCanh = Infinity;
  for (let i = 0; i < px.length; i++) {
    for (const [a, b] of ds) {
      if (a === i || b === i || tren3(i, a, b)) continue;
      const l = new THREE.Line3(new THREE.Vector3(px[a][0], px[a][1], 0), new THREE.Vector3(px[b][0], px[b][1], 0));
      const p = new THREE.Vector3(px[i][0], px[i][1], 0);
      dinhCanh = Math.min(dinhCanh, l.closestPointToPoint(p, true, new THREE.Vector3()).distanceTo(p));
    }
  }
  const trongKhung = px.every(([x, y]) => x >= 0 && x <= w && y >= 0 && y <= h);
  return { lap, dinh, dinhCanh, trongKhung };
}

describe("góc nhìn sư phạm — sáu family", () => {
  it("cấu trúc cảnh: đỉnh khử trùng, cạnh và mặt lấy từ topology", () => {
    const s = cauTrucGocNhin(canh("rectangular_pyramid").objects);
    expect([s.diem.length, s.canh.length, s.mat.length]).toEqual([5, 8, 5]);
    const t = cauTrucGocNhin(canh("cross_section").objects);
    // 5 đỉnh chóp + 4 đỉnh thiết diện; tứ giác thiết diện là một mặt nữa
    expect(t.diem.length).toBe(9);
    expect(t.mat.length).toBe(6);
  });

  it.each(FAMILIES)("%s: hướng chọn đạt đủ ngưỡng", (f) => {
    const { diem, canh: ds, mat } = cauTrucGocNhin(canh(f).objects);
    const { tran } = doLuoiGocNhin(diem, ds, mat);
    expect(datNguong(danhGiaGocNhin(diem, ds, mat, chonHuongNhin(diem, ds, mat)), tran)).toBe(true);
  });

  it.each(FAMILIES.flatMap((f) => (["desktop", "mobile"] as const).map((k) => [f, k] as const)))(
    "%s @ %s: hình lấp 55–80% khung, nhãn không chồng nhãn, không nằm lên cạnh",
    (f, k) => {
      const [w, h] = KHUNG[k];
      const { diem, canh: ds, mat } = cauTrucGocNhin(canh(f).objects);
      const r = doDiemAnh(khungNhinSuPham(diem, ds, mat, FOV, w / h)!, w, h, f);
      expect(r.trongKhung).toBe(true);
      expect(r.lap).toBeGreaterThanOrEqual(0.55);
      expect(r.lap).toBeLessThanOrEqual(0.8);
      expect(r.dinh).toBeGreaterThanOrEqual(2 * NHAN_PX);
      expect(r.dinhCanh).toBeGreaterThanOrEqual(NHAN_PX);
    },
  );

  /* Hai khuyết tật của ảnh w09 mà bộ chọn mới phải sửa — khoá để không quay lại. */
  it("khung cũ (mặt cầu bao, hướng cố định): hình chóp chỉ choán < 55% khung mobile", () => {
    const { diem } = cauTrucGocNhin(canh("rectangular_pyramid").objects);
    const [w, h] = KHUNG.mobile;
    expect(doDiemAnh(khungNhinVua(hopBaoCuaDiem(diem), FOV, w / h)!, w, h, "rectangular_pyramid").lap)
      .toBeLessThan(0.55);
  });

  it("khung cũ: nhãn thiết diện nằm lên cạnh (< 1 nhãn) — khung mới thì không", () => {
    const { diem, canh: ds, mat } = cauTrucGocNhin(canh("cross_section").objects);
    const [w, h] = KHUNG.desktop;
    expect(doDiemAnh(khungNhinVua(hopBaoCuaDiem(diem), FOV, w / h)!, w, h, "cross_section").dinhCanh)
      .toBeLessThan(NHAN_PX);
    expect(doDiemAnh(khungNhinSuPham(diem, ds, mat, FOV, w / h)!, w, h, "cross_section").dinhCanh)
      .toBeGreaterThanOrEqual(NHAN_PX);
  });

  it("cảnh không có cạnh nào (chỉ điểm/khối cong) giữ hướng mặc định cũ", () => {
    const diem: [number, number, number][] = [[0, 0, 0], [0, 0, 4], [3, 0, 0]];
    const cu = khungNhinVua(hopBaoCuaDiem(diem), FOV, 2)!;
    const moi = khungNhinSuPham(diem, [], [], FOV, 2)!;
    const huong = (k: KhungNhin) => new THREE.Vector3(...k.viTri).sub(new THREE.Vector3(...k.nhinVao)).normalize();
    expect(huong(moi).angleTo(huong(cu))).toBeLessThan(1e-9);
  });
});

describe("hướng lên trình bày (regular-triangular-pyramid-w01)", () => {
  it("đáy NGANG (mọi họ trước) ⇒ null: không xoay, hình không đổi một điểm ảnh", () => {
    expect(huongLenHienThi([[0, 0, 0], [4, 0, 0], [4, 4, 0], [0, 4, 0]], [2, 2, 3])).toBeNull();
    expect(huongLenHienThi([[0, 0, 0], [3, 0, 0], [0, 4, 0]], [0, 0, 5])).toBeNull();
  });

  it("đáy nghiêng x+y+z=3 ⇒ pháp tuyến đơn vị (1,1,1)/√3 quay về phía đỉnh, bất kể thứ tự đỉnh đáy", () => {
    const day: [number, number, number][] = [[3, 0, 0], [0, 3, 0], [0, 0, 3]];
    const k = 1 / Math.sqrt(3);
    for (const d of [day, [...day].reverse()]) {
      const n = huongLenHienThi(d, [2, 2, 2])!;
      n.forEach((x) => expect(x).toBeCloseTo(k, 12));
    }
    huongLenHienThi(day, [0, 0, 0])!.forEach((x) => expect(x).toBeCloseTo(-k, 12));
  });

  it("đáy suy biến ⇒ null", () => {
    expect(huongLenHienThi([[0, 0, 0], [1, 1, 1], [2, 2, 2]], [0, 0, 5])).toBeNull();
  });

  it("ký hiệu góc vuông: đoạn thẳng đứng ⇒ đúng x̂, ẑ, ŷ (ký hiệu cũ); đoạn nghiêng ⇒ khung trực chuẩn theo đoạn", () => {
    expect(khungGocVuong([2, 2, 0], [2, 2, 3])).toEqual({ e1: [1, 0, 0], d: [0, 0, 1], e2: [0, 1, 0] });
    const k = khungGocVuong([1, 1, 1], [2, 2, 2])!;
    const tich = (a: number[], b: number[]) => a[0] * b[0] + a[1] * b[1] + a[2] * b[2];
    for (const [a, b] of [[k.e1, k.d], [k.e1, k.e2], [k.d, k.e2]]) expect(tich(a, b)).toBeCloseTo(0, 12);
    for (const u of [k.e1, k.d, k.e2]) expect(tich(u, u)).toBeCloseTo(1, 12);
    expect(khungGocVuong([1, 1, 1], [1, 1, 1])).toBeNull();
  });
});

describe("tỉ lệ hình chiếu cao/rộng (mobile-canvas-fit, D5)", () => {
  // Hình chữ nhật trong mặt Oxz: rộng 2 theo x, cao 1 theo z (z-up như camera).
  const chuNhat: [number, number, number][] = [[0, 0, 0], [2, 0, 0], [2, 0, 1], [0, 0, 1]];

  it("nhìn thẳng góc mặt phẳng hình: cao/rộng đúng bằng tỉ lệ thật, không phụ thuộc chiều nhìn", () => {
    expect(tiLeHinhChieu(chuNhat, [0, 1, 0])).toBeCloseTo(0.5, 12);
    expect(tiLeHinhChieu(chuNhat, [0, -1, 0])).toBeCloseTo(0.5, 12);
    expect(tiLeHinhChieu(chuNhat.map(([x, y, z]) => [z, y, x]), [0, 1, 0])).toBeCloseTo(2, 12);
  });

  it("cùng cơ sở phải/lên với khung nhìn: phép tịnh tiến và co giãn đều không đổi tỉ lệ", () => {
    const d: [number, number, number] = [8, 3, 6];
    const goc = tiLeHinhChieu(chuNhat, d)!;
    expect(tiLeHinhChieu(chuNhat.map(([x, y, z]) => [3 * x + 5, 3 * y - 1, 3 * z + 2]), d)).toBeCloseTo(goc, 12);
  });

  it("hình chiếu suy biến ⇒ null (nơi gọi giữ chiều cao khả dụng cũ)", () => {
    expect(tiLeHinhChieu([[0, 0, 0]], [0, 1, 0])).toBeNull();
    expect(tiLeHinhChieu([[0, 0, 0], [0, 0, 1]], [0, 1, 0])).toBeNull();
  });

  it("chân vuông góc ngoài khối vẫn nằm trong tập điểm căn khung và không kéo camera xoay lệch khỏi góc nhìn sách giáo khoa khi góc chuẩn đã đạt ngưỡng", () => {
    const objects: Scene3D["objects"] = [
      { id: "S", type: "point3", label: "S", render: "point_marker", origin: "free", producer: null, depends: [], xyz: ["0", "0", "1"] },
      { id: "A", type: "point3", label: "A", render: "point_marker", origin: "free", producer: null, depends: [], xyz: ["0", "0", "0"] },
      { id: "B", type: "point3", label: "B", render: "point_marker", origin: "free", producer: null, depends: [], xyz: ["1", "0", "0"] },
      { id: "C", type: "point3", label: "C", render: "point_marker", origin: "free", producer: null, depends: [], xyz: ["0", "1", "0"] },
      {
        id: "k_1", type: "solid", label: "S.ABC", render: "mesh", origin: "derived", producer: "construct_solid",
        depends: ["A", "B", "C", "S"],
        vertices: [["0", "0", "0"], ["1", "0", "0"], ["0", "1", "0"], ["0", "0", "1"]],
        faces: [[0, 1, 2], [0, 1, 3], [1, 2, 3], [2, 0, 3]],
      },
      { id: "M", type: "point3", label: "M", render: "point_marker", origin: "derived", producer: "midpoint", depends: ["A", "B"], xyz: ["1/2", "0", "0"] },
      { id: "N", type: "point3", label: "N", render: "point_marker", origin: "derived", producer: "midpoint", depends: ["S", "C"], xyz: ["0", "1/2", "1/2"] },
      {
        id: "H", type: "point3", label: "H", render: "point_marker", origin: "derived", producer: "project", depends: ["M", "d_AN"],
        xyz: ["0", "-1/5", "2/5"],
        perpendicular_witness: {
          from: "M", foot: ["0", "-1/5", "2/5"], on: "d_AN",
          marker: { u: ["0", "1/2", "1/2"], v: ["-1/2", "-1/5", "2/5"] },
        },
      },
      {
        id: "kq", type: "quantity", label: "d", render: "readout", origin: "derived", producer: "distance", depends: ["M", "d_AN"],
        annotation: {
          kind: "length", role: "result", category: "result", subject_ids: ["M", "H"], anchor: "segment",
          witness: {
            from: "M", foot: ["0", "-1/4", "3/8"], on: "d_AN",
            marker: { u: ["0", "1/2", "1/2"], v: ["-1/2", "-1/4", "3/8"] },
          },
        },
      },
    ];
    const { diem, canh: ds, mat } = cauTrucGocNhin(objects);
    expect(diem).toContainEqual([0, -0.25, 0.375]);
    const huong = chonHuongNhin(diem, ds, mat);
    const pv = Math.atan2(huong[1], huong[0]) * 180 / Math.PI;
    expect(pv).toBeGreaterThanOrEqual(15);
    expect(pv).toBeLessThanOrEqual(45);
  });

  it("mat-phang-tiep-xuc-mat-cau: cauTrucSuPham ghi nhận matTiepDienCau (không đẩy mặt tiếp diện vào matTrongTam) và chonHuongNhin chọn góc nhìn nghiêng tiếp tuyến đưa A sát vành cầu, B và C nằm ngoài đĩa cầu", () => {
    const objects: Scene3D["objects"] = [
      { id: "I", type: "point3", label: "I", render: "point_marker", origin: "free", producer: null, depends: [], xyz: ["0", "0", "0"] },
      { id: "A", type: "point3", label: "A", render: "point_marker", origin: "free", producer: null, depends: [], xyz: ["3", "0", "4"] },
      { id: "B", type: "point3", label: "B", render: "point_marker", origin: "free", producer: null, depends: [], xyz: ["3", "4", "4"] },
      { id: "C", type: "point3", label: "C", render: "point_marker", origin: "free", producer: null, depends: [], xyz: ["-1", "0", "7"] },
      {
        id: "cau_S",
        type: "curved_solid",
        label: "(S)",
        render: "mesh",
        origin: "derived",
        producer: "sphere_from_center_point",
        depends: ["I", "A"],
        curved_kind: "ball",
        anchor: ["0", "0", "0"],
        radius_sq: "25",
        rim_point: ["3", "0", "4"],
      },
      {
        id: "doan_IA",
        type: "segment3",
        label: "IA",
        render: "segment",
        origin: "derived",
        producer: "segment",
        depends: ["I", "A"],
        endpoints: [["0", "0", "0"], ["3", "0", "4"]],
      },
      {
        id: "mp_tiep_dien",
        type: "plane3",
        label: "(P)",
        render: "surface",
        origin: "derived",
        producer: "plane_from_points",
        depends: ["A", "B", "C"],
        point: ["3", "0", "4"],
        normal: ["3", "0", "4"],
      },
    ];
    const ct = cauTrucSuPham(objects);
    expect(ct.canh.length).toBeGreaterThan(0);
    expect(ct.tuyChon.matTrongTam ?? []).toHaveLength(0);
    expect(ct.tuyChon.matTiepDienCau).toBeDefined();
    expect(ct.tuyChon.matTiepDienCau).toHaveLength(1);

    const huong = chonHuongNhin(ct.diem, ct.canh, ct.mat, ct.tuyChon);
    const dLen = Math.hypot(...huong);
    const d: [number, number, number] = [huong[0] / dLen, huong[1] / dLen, huong[2] / dLen];
    const rProj = (p: [number, number, number]) => {
      const pd = p[0] * d[0] + p[1] * d[1] + p[2] * d[2];
      return Math.sqrt(Math.max(0, p[0] * p[0] + p[1] * p[1] + p[2] * p[2] - pd * pd));
    };
    const R = 5;
    expect(Math.abs(d[0])).toBeGreaterThanOrEqual(0.30);
    expect(Math.abs(d[1])).toBeGreaterThanOrEqual(0.30);
    expect(rProj([3, 0, 4])).toBeGreaterThanOrEqual(0.82 * R);
    expect(rProj([3, 4, 4])).toBeGreaterThanOrEqual(0.98 * R);
    expect(rProj([-1, 0, 7])).toBeGreaterThanOrEqual(0.98 * R);
  });

  it("chóp đáy ngang chọn góc ngẩng tự nhiên (không chúc đỉnh 40°), tứ diện nội tiếp không ép dẹt cạnh đáy, trụ đứng không quá dốc", () => {
    // 1. Hình chóp tứ giác đều S.ABCD: mặt đáy ngang không ép góc ngẩng lên trần lưới 40°
    const pyrPts: Diem3[] = [[0, 0, 0], [4, 0, 0], [4, 4, 0], [0, 4, 0], [2, 2, 5]];
    const pyrEdges: [number, number][] = [[0, 1], [1, 2], [2, 3], [3, 0], [4, 0], [4, 1], [4, 2], [4, 3]];
    const pyrFaces = [[0, 1, 2, 3], [4, 0, 1], [4, 1, 2], [4, 2, 3], [4, 3, 0]];
    const dPyr = chonHuongNhin(pyrPts, pyrEdges, pyrFaces, { matTrongTam: [[0, 0, 1]] });
    const elevPyr = (Math.asin(dPyr[2]) * 180) / Math.PI;
    expect(elevPyr).toBeGreaterThanOrEqual(20);
    expect(elevPyr).toBeLessThanOrEqual(32);

    // 2. Tứ diện đều có nhân chứng nội tiếp phụ (inscribed_sphere_basis) không bị kéo nhìn dọc cạnh đáy AB
    const tetObjs: SceneObject[] = [
      { id: "A", type: "point3", label: "A", render: "point_marker", origin: "given", producer: null, depends: [], xyz: ["0", "0", "0"] },
      { id: "B", type: "point3", label: "B", render: "point_marker", origin: "given", producer: null, depends: [], xyz: ["2", "0", "0"] },
      { id: "C", type: "point3", label: "C", render: "point_marker", origin: "given", producer: null, depends: [], xyz: ["1", "2", "0"] },
      { id: "S", type: "point3", label: "S", render: "point_marker", origin: "given", producer: null, depends: [], xyz: ["1", "2/3", "2"] },
      { id: "M", type: "point3", label: "M", render: "point_marker", origin: "derived", producer: null, depends: ["A", "B"], xyz: ["1", "0", "0"] },
      { id: "I", type: "point3", label: "I", render: "point_marker", origin: "derived", producer: null, depends: [], xyz: ["1", "2/3", "1/2"] },
      {
        id: "solid_main", type: "solid", label: "S.ABC", render: "mesh", origin: "given", producer: null, depends: ["A", "B", "C", "S"],
        vertices: [["0", "0", "0"], ["2", "0", "0"], ["1", "2", "0"], ["1", "2/3", "2"]],
        vertex_ids: ["A", "B", "C", "S"],
        faces: [[0, 1, 2], [3, 0, 1], [3, 1, 2], [3, 2, 0]],
      },
      {
        id: "seg_ins_ih", type: "segment3", label: "IH", render: "segment", origin: "derived", authoritative: false,
        display_group: ["construction", "sphere_radius"], producer: null, depends: ["I", "M"],
        endpoints: [["1", "2/3", "1/2"], ["1", "1/5", "3/5"]],
        perpendicular_witness: {
          relation: "line_perp_line", from: "I", foot_id: "H", foot: ["1", "1/5", "3/5"], on: "M",
          marker: { at: ["1", "1/5", "3/5"], u: ["0", "0", "1"], v: ["0", "1", "0"] },
        } as any,
      },
    ];
    const ctTet = cauTrucSuPham(tetObjs);
    const dTet = chonHuongNhin(ctTet.diem, ctTet.canh, ctTet.mat, ctTet.tuyChon);
    const qTet = danhGiaGocNhin(ctTet.diem, ctTet.canh, ctTet.mat, dTet);
    expect(qTet.tiLeCoCanhMin ?? 1).toBeGreaterThanOrEqual(0.28);

    // 3. Hình trụ đứng chọn góc ngẩng tự nhiên ≤ 28° (moTruc ≤ 0.46) để trục và thiết diện dọc không bị bẹt
    const cylObjs: SceneObject[] = [
      { id: "O", type: "point3", label: "O", render: "point_marker", origin: "given", producer: null, depends: [], xyz: ["0", "0", "0"] },
      { id: "Op", type: "point3", label: "O'", render: "point_marker", origin: "given", producer: null, depends: [], xyz: ["0", "0", "8"] },
      {
        id: "csolid_main", type: "curved_solid", curved_kind: "cylinder", label: "Hình trụ", render: "mesh",
        origin: "given", producer: null, depends: ["O", "Op"], anchor: ["0", "0", "0"], apex_or_top: ["0", "0", "8"], radius_sq: "25", height_sq: "64",
      },
    ];
    const ctCyl = cauTrucSuPham(cylObjs);
    const dCyl = chonHuongNhin(ctCyl.diem, ctCyl.canh, ctCyl.mat, ctCyl.tuyChon);
    expect(dCyl[2]).toBeGreaterThanOrEqual(0.25);
    expect(dCyl[2]).toBeLessThanOrEqual(0.46);
  });

  it("chóp có cạnh bên vuông góc với đáy: qua phối cảnh, A không nằm đè lên SB như một điểm của cạnh ấy", () => {
    // d(A, (SBD)) và góc của SD với (SAC): góc nhìn cũ đạt ngưỡng ở phép chiếu song song mà camera thật thấy S, A, B thẳng hàng.
    const [A, B, C, D, S]: Diem3[] = [[0, 0, 0], [1, 0, 0], [1, 1, 0], [0, 1, 0], [0, 0, 1]];
    const canh: [number, number][] = [[0, 1], [1, 2], [2, 3], [0, 3], [0, 4], [1, 4], [2, 4], [3, 4]];
    const mat = [[0, 1, 2, 3], [4, 0, 1], [4, 1, 2], [4, 2, 3], [4, 3, 0]];
    const [r3, r2] = [1 / Math.sqrt(3), 1 / Math.sqrt(2)];
    for (const [phu, matPhu, matTrongTam] of [
      [[[1 / 3, 1 / 3, 1 / 3], [0.5, 0.5, 0]], [[1, 3, 4], [0, 2, 4]], [[0, 0, 1], [r3, r3, r3], [r2, -r2, 0]]],
      [[[0.5, 0.5, 0]], [[0, 2, 4]], [[0, 0, 1], [r2, -r2, 0], [-r3, -r3, -r3]]],
    ] as [Diem3[], number[][], Diem3[]][]) {
      const diem = [A, B, C, D, S, ...phu];
      const huong = chonHuongNhin(diem, canh, [...mat, ...matPhu], { matTrongTam });
      const kn = khungNhinSuPham(diem, [], [], FOV, 1.3, huong)!;
      const cam = new THREE.PerspectiveCamera(FOV, 1.3, 0.01, 100);
      cam.up.set(0, 0, 1);
      cam.position.set(...kn.viTri);
      cam.lookAt(...kn.nhinVao);
      cam.updateMatrixWorld();
      const [a, b, s] = [A, B, S].map((p) => {
        const v = new THREE.Vector3(...p).project(cam);
        return new THREE.Vector2(v.x * 1.3, v.y);
      });
      const sb = b.clone().sub(s);
      const goc = Math.abs(sb.cross(a.clone().sub(s))) / sb.length() / a.distanceTo(s);
      expect(goc).toBeGreaterThan(Math.sin((4 * Math.PI) / 180));
    }
  });

  it("góc nhìn mặc định không để hai đoạn dựng thêm đè lên nhau hay một đoạn co thành điểm", () => {
    const diem: Diem3[] = [[0, 0, 0], [4, 0, 0], [4, 4, 0], [0, 4, 0], [2, 2, 5]];
    const canhChop: [number, number][] = [[0, 1], [1, 2], [2, 3], [3, 0], [4, 0], [4, 1], [4, 2], [4, 3]];
    const mat = [[0, 1, 2, 3], [4, 0, 1], [4, 1, 2], [4, 2, 3], [4, 3, 0]];
    const cu = chonHuongNhin(diem, canhChop, mat);
    // Hai đoạn chung đầu mút chỉ lệch nhau dọc hướng nhìn cũ, và một đoạn chạy đúng dọc hướng ấy.
    const ngang: Diem3 = [-cu[1], cu[0], 0];
    const o: Diem3 = [2, 2, 1];
    const cam = (h: Diem3) => khungNhinSuPham(diem, [], [], 40, 1.25, h, { tiLeDoc: 0.67 })!.viTri;
    const tia = cam(cu).map((x, i) => (x - o[i]) / 10) as Diem3;
    const [dauNgang, dauLech] = [ngang, [ngang[0] + tia[0], ngang[1] + tia[1], ngang[2] + tia[2]]].map((v) => [o[0] + v[0], o[1] + v[1], o[2] + v[2]]);
    for (const doanDung of [{ doan: [], goc: [[o, dauNgang, dauLech]] }, { doan: [cu], goc: [] }] as { doan: Diem3[]; goc: [Diem3, Diem3, Diem3][] }[]) {
      const truoc = doRoDoanDung(cu, cam(cu), doanDung);
      expect(Math.min(truoc.sinGocMin, truoc.tiLeCoMin)).toBeLessThan(0.02);
      const moi = chonHuongNhin(diem, canhChop, mat, { doanDung });
      const sau = doRoDoanDung(moi, cam(moi), doanDung);
      expect(sau.sinGocMin).toBeGreaterThan(Math.sin((10 * Math.PI) / 180) * 0.99);
      expect(sau.tiLeCoMin).toBeGreaterThan(0.29);
    }
  });

  it("góc nhìn mặc định không để một điểm dựng thêm nằm lên cạnh không chứa nó", () => {
    const diem: Diem3[] = [[0, 0, 0], [4, 0, 0], [4, 4, 0], [0, 4, 0], [2, 2, 5]];
    const canhChop: [number, number][] = [[0, 1], [1, 2], [2, 3], [3, 0], [4, 0], [4, 1], [4, 2], [4, 3]];
    const mat = [[0, 1, 2, 3], [4, 0, 1], [4, 1, 2], [4, 2, 3], [4, 3, 0]];
    const cu = chonHuongNhin(diem, canhChop, mat);
    const cam = (h: Diem3) => khungNhinSuPham(diem, [], [], 40, 1.25, h, { tiLeDoc: 0.67 })!.viTri;
    // Điểm nằm trước cạnh SA đúng theo tia nhìn cũ: trên màn hình nó trông như một điểm của SA.
    const giua: Diem3 = [1, 1, 2.5];
    const truoc = cam(cu).map((x, i) => giua[i] + (x - giua[i]) / 8) as Diem3;
    const doanDung = { doan: [], goc: [], ho: [[truoc, diem[4], diem[0]]] as [Diem3, Diem3, Diem3][] };
    expect(doRoDoanDung(cu, cam(cu), doanDung).khoangHoMin).toBeLessThan(0.01);
    const moi = chonHuongNhin(diem, canhChop, mat, { doanDung });
    // Ít nhất một nhãn điểm: 0.03 chiều cao khung.
    expect(doRoDoanDung(moi, cam(moi), doanDung).khoangHoMin).toBeGreaterThan(0.03);
  });

  it("cauTrucSuPham đo khoảng hở của điểm dựng thêm với cạnh không chứa nó, và của đỉnh với đoạn dựng thêm", () => {
    const P = (id: string, xyz: string[], origin = "given") => ({ id, type: "point3", render: "point_marker", origin, depends: [], xyz }) as unknown as SceneObject;
    const D = (a: string, b: string, origin: string) =>
      ({ id: `seg_${a}${b}`, type: "segment3", render: "segment", origin, depends: [a, b], endpoint_ids: [a, b] }) as unknown as SceneObject;
    const objects = [
      P("A", ["0", "0", "0"]), P("B", ["4", "0", "0"]), P("C", ["0", "4", "0"]), P("M", ["2", "0", "0"], "derived"),
      D("A", "B", "given"), D("B", "C", "given"), D("C", "M", "derived"),
    ];
    // M–BC, A–CM, B–CM; M nằm trên AB và là đầu mút của CM nên không tính.
    expect(cauTrucSuPham(objects).tuyChon.doanDung!.ho).toHaveLength(3);
  });

  it("góc nhìn mặc định không để hai nhãn số đo của đề chồng lên nhau", () => {
    const P = (id: string, xyz: string[], origin = "given") =>
      ({ id, type: "point3", render: "point_marker", origin, depends: [], xyz, notation: id, label: `Điểm ${id}` }) as unknown as SceneObject;
    const D = (a: string, b: string, origin = "given") =>
      ({ id: `seg_${a}${b}`, type: "segment3", render: "segment", origin, depends: [a, b], endpoint_ids: [a, b], label: `Đoạn ${a}${b}` }) as unknown as SceneObject;
    const objects = [
      P("A", ["0", "0", "0"]), P("B", ["4", "0", "0"]), P("C", ["4", "4", "0"]), P("D", ["0", "4", "0"]),
      P("O", ["2", "2", "0"]), P("S", ["2", "2", "4"]), P("I", ["2", "2", "1"], "derived"),
      D("A", "B"), D("B", "C"), D("C", "D"), D("D", "A"), D("S", "A"), D("S", "B"), D("S", "C"), D("S", "D"), D("S", "O"),
      D("I", "A", "derived"),
    ];
    const kich = (a: string, b: string) => ({ id: `g_${a}${b}`, subjectIds: [a, b], notation: `${a}${b}`, label: `Độ dài ${a}${b}`, valueDisplay: "4" });
    const scene = {
      objects, events: [{ step_index: 0, objects: objects.map((o) => o.id) }], certified_given_dimensions: [kich("A", "B"), kich("S", "O")],
    } as unknown as Scene3D;
    const ct = cauTrucSuPham(objects, undefined, scene);
    const doanDung = ct.tuyChon.doanDung!;
    expect(doanDung.nhan).toEqual([[2, 0, 0], [2, 2, 2]]);
    const cam = (h: Diem3) => khungNhinSuPham(ct.diem, [], [], 40, 1.25, h, { tiLeDoc: 0.67 })!.viTri;
    // Nhìn chính diện từ phía CD: trung điểm AB nằm ngay dưới trung điểm SO.
    const chinhDien: Diem3 = [0, 0.77, 0.64];
    expect(doRoDoanDung(chinhDien, cam(chinhDien), doanDung).khoangNhanMin).toBeLessThan(0.045);
    const moi = chonHuongNhin(ct.diem, ct.canh, ct.mat, ct.tuyChon);
    expect(doRoDoanDung(moi, cam(moi), doanDung).khoangNhanMin).toBeGreaterThan(0.048);
  });

  describe("khối chóp S.ABCD đáy vuông, SA ⊥ đáy", () => {
    const A: Diem3 = [0, 0, 0], B: Diem3 = [4, 0, 0], C: Diem3 = [4, 4, 0], D: Diem3 = [0, 4, 0], S: Diem3 = [0, 0, 4];
    const canh: [number, number][] = [[0, 1], [1, 2], [2, 3], [0, 3], [0, 4], [1, 4], [2, 4], [3, 4]];

    it("một đoạn đang vẽ không phải cạnh khối thì không bị che sau cạnh bên", () => {
      const diem = [A, B, C, D, S], mat = [[0, 1, 2, 3], [4, 0, 1], [4, 1, 2], [4, 2, 3], [4, 3, 0]];
      const cam = (h: Diem3) => khungNhinSuPham(diem, [], [], 40, 1.25, h, { tiLeDoc: 0.67 })!.viTri;
      // X nằm đúng sau trung điểm SC theo tia nhìn mặc định: nhìn như cũ thì SX đè lên SC.
      const mat0 = cam(chonHuongNhin(diem, canh, mat)), giua: Diem3 = [2, 2, 2];
      const tia = giua.map((x, i) => x - mat0[i]!), X = giua.map((x, i) => x + tia[i]! / Math.hypot(...tia)) as Diem3;
      const gocVe: [Diem3, Diem3, Diem3][] = [[S, X, C]];
      const huong = chonHuongNhin(diem, canh, mat, { gocVe });
      expect(doRoDoanDung(huong, cam(huong), { doan: [], goc: gocVe }).sinGocMin).toBeGreaterThan(Math.sin((5 * Math.PI) / 180));
    });

    it("đáy không hiện chính diện: không cạnh đáy nào song song với khung hình", () => {
      // Khoảng cách từ A đến (SBD): K là trung điểm SD, H là chân đường vuông góc.
      const K: Diem3 = [0, 2, 2], H: Diem3 = [1.333, 1.333, 1.333];
      const huong = chonHuongNhin([A, B, C, D, S, K, H], canh, [[0, 1, 2, 3]], {
        matTrongTam: [[0, 0, 1], [0, 0.707, -0.707]],
        doanDung: { doan: [], goc: [[B, K, A], [B, K, S], [A, H, D]], ho: [[K, S, A], [K, S, C]] },
      });
      const lech = Math.min(Math.abs(huong[0]), Math.abs(huong[1])) / Math.hypot(huong[0], huong[1]);
      expect(lech).toBeGreaterThan(Math.sin((8 * Math.PI) / 180));
    });
  });

  it("cauTrucSuPham đưa đoạn dựng thêm và các cặp đoạn chung đầu mút cho việc chọn góc nhìn, bỏ cạnh trùng", () => {
    const P = (id: string, xyz: string[]) => ({ id, type: "point3", render: "point_marker", origin: "given", depends: [], xyz }) as unknown as SceneObject;
    const D = (a: string, b: string, origin: string) =>
      ({ id: `seg_${origin}_${a}${b}`, type: "segment3", render: "segment", origin, depends: [a, b], endpoint_ids: [a, b] }) as unknown as SceneObject;
    const objects = [
      P("S", ["0", "0", "4"]), P("O", ["0", "0", "0"]), P("M", ["2", "0", "0"]), P("H", ["8/5", "0", "4/5"]),
      D("S", "O", "given"), D("O", "M", "derived"), D("O", "H", "derived"), D("S", "O", "derived"),
    ];
    const doanDung = cauTrucSuPham(objects).tuyChon.doanDung!;
    expect(doanDung.doan).toHaveLength(2);
    // OM–SO, OM–OH, OH–SO, OH–OM; đoạn dựng trùng cạnh SO có sẵn không tính.
    expect(doanDung.goc.length).toBeGreaterThanOrEqual(3);
    expect(cauTrucSuPham(objects.slice(0, 5)).tuyChon.doanDung).toBeUndefined();
    // Hai đoạn của đề chung đầu mút S (đường cao và một đoạn khác): không phải đoạn dựng, nhưng cũng không được chập.
    expect(cauTrucSuPham([...objects.slice(0, 5), D("S", "M", "given")]).tuyChon.gocVe).toContainEqual([[0, 0, 4], [0, 0, 0], [2, 0, 0]]);
    // Đường thẳng của đề đi qua hai đỉnh (BC') cũng là một nét nối hai đỉnh ấy: không được nằm đè lên cạnh kề nó.
    const duong = { id: "dt_SM", type: "line3", render: "line", origin: "derived", depends: ["S", "M"], point: ["0", "0", "4"], direction: ["1", "0", "-2"] } as unknown as SceneObject;
    const coDuong = cauTrucSuPham([...objects.slice(0, 5), duong]).tuyChon.doanDung!;
    expect(coDuong.doan).toHaveLength(1);
    expect(coDuong.goc).toHaveLength(1);
  });
});

