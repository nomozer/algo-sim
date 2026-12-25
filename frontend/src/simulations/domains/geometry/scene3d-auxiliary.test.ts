/**
 * regular-square-pyramid-w02 · D — hình phụ trên fixture THẬT của bộ đo (không dựng tay): đường AC, BD và mặt phẳng
 * qua A, B, C của chóp đều; đối chứng: đường BD của thiết diện (đề gọi tên, chỉ để đo) và mặt cắt (α) không ẩn.
 */
import { readFileSync } from "node:fs";
import { join } from "node:path";
import { describe, expect, it } from "vitest";
import type { Scene3D } from "./scene3d-model";
import { anchorOfGeometryStep, geometryStepCount } from "./scene3d-model";
import { withSubEntities } from "./scene3d-subentities";
import {
  auxiliaryHiddenAt,
  auxiliaryObjects,
} from "./scene3d-auxiliary";

const W1 = join(__dirname, "../../../../tests/fixtures/solids/regular-square-pyramid-base/inputs/fixtures");
const canh = (ten: string): Scene3D =>
  JSON.parse(readFileSync(join(W1, `${ten}.json`), "utf8")).envelope.scene3d as Scene3D;
const buocCuaVat = (s: Scene3D, id: string) =>
  s.formation!.steps.findIndex((st) => st.visible_ids.includes(id));

describe("hình phụ", () => {
  const s = canh("regular_square_pyramid_positive");

  it("AC, BD là hình phụ DỰNG (xong khi có O); mặt phẳng qua A, B, C là hình phụ ĐO", () => {
    const p = auxiliaryObjects(s);
    expect(p.get("AC")).toEqual({ loai: "dung", xongTai: buocCuaVat(s, "O") });
    expect(p.get("BD")?.loai).toBe("dung");
    expect(p.get("mp_day")).toEqual({ loai: "do", xongTai: -1 });
    expect(p.has("O")).toBe(false);          // điểm không bao giờ là hình phụ bị ẩn
  });

  it("đường phụ hiện tới khi O có, rồi ẩn khỏi cảnh trung tính; mặt phẳng đo ẩn ở mọi bước", () => {
    const o = buocCuaVat(s, "O");
    expect(auxiliaryHiddenAt(s, o, false, null)).toEqual(new Set(["mp_day"]));
    expect(auxiliaryHiddenAt(s, o + 1, false, null)).toEqual(new Set(["AC", "BD", "mp_day"]));
    const cuoi = anchorOfGeometryStep(s, geometryStepCount(s) - 1);
    expect(auxiliaryHiddenAt(s, cuoi, false, null)).toEqual(new Set(["AC", "BD", "mp_day"]));
  });

  it("công tắc «Hình phụ» hiện tất cả; chọn hình phụ hay vật dựa trên nó cũng hiện nó", () => {
    const cuoi = anchorOfGeometryStep(s, geometryStepCount(s) - 1);
    expect(auxiliaryHiddenAt(s, cuoi, true, null).size).toBe(0);
    expect(auxiliaryHiddenAt(s, cuoi, false, "mp_day").has("mp_day")).toBe(false);
    expect(auxiliaryHiddenAt(s, cuoi, false, "chieu_cao_SO").has("mp_day")).toBe(false);
    expect(auxiliaryHiddenAt(s, cuoi, false, "O")).toEqual(new Set(["mp_day"]));
  });

  it("đối chứng: đường đề gọi tên chỉ để đo và mặt cắt không ẩn", () => {
    const t = canh("cross_section_positive");
    expect(auxiliaryObjects(t).has("BD")).toBe(false);
    expect(auxiliaryObjects(t).has("alpha_plane")).toBe(false);
    for (const ho of ["triangular_pyramid_positive", "triangular_prism_positive", "cuboid_positive"]) {
      expect(auxiliaryObjects(canh(ho)).size).toBe(0);
    }
  });

  it("FINDING-B2: đường thẳng mang chân đường vuông góc (`gt_g`, `derived_H_line`) KHÔNG tự ẩn ở bước cuối khi `aux=0`, còn hai mặt phẳng dựng giao tuyến (`mp1_gt_g`, `mp2_gt_g`) ẩn sau khi có `gt_g`", () => {
    const rb = JSON.parse(readFileSync(
      join(__dirname, "../../../../tests/fixtures/planning/source-bound-result-planning/visual/scenes.json"),
      "utf8",
    )) as { id: string; scene: Scene3D }[];
    const dlp = rb.find((x) => x.id === "derived-line-pyramid")!.scene;
    const cuoiDlp = anchorOfGeometryStep(dlp, geometryStepCount(dlp) - 1);
    const anDlp = auxiliaryHiddenAt(dlp, cuoiDlp, false, null);
    expect(anDlp.has("gt_g")).toBe(false);
    expect(anDlp.has("mp1_gt_g")).toBe(true);
    expect(anDlp.has("mp2_gt_g")).toBe(true);

    const gd = JSON.parse(readFileSync(
      join(__dirname, "../../../../tests/fixtures/planning/goal-section-planning/visual/scenes.json"),
      "utf8",
    )) as { id: string; scene: Scene3D }[];
    const foot = gd.find((x) => x.id === "aux-foot-S-to-BD")!.scene;
    const cuoiFoot = anchorOfGeometryStep(foot, geometryStepCount(foot) - 1);
    expect(auxiliaryHiddenAt(foot, cuoiFoot, false, null).has("derived_H_line")).toBe(false);
  });

  it("W2: điểm tịnh tiến phụ ngoài khối (`H`, `H1` trong `two-line-prism`) hiện tới khi dựng xong mặt cắt `(P)` rồi ẩn ở bước cuối khi `aux=0`", () => {
    const seq = JSON.parse(readFileSync(
      join(__dirname, "../../../../tests/fixtures/presentation/construction-sequencing/visual/scenes.json"),
      "utf8",
    )) as { id: string; scene: Scene3D }[];
    const tlp = seq.find((x) => x.id === "two-line-prism")!.scene;
    const buocMp = buocCuaVat(tlp, "mp_td_q");
    const phu = auxiliaryObjects(tlp);
    expect(phu.get("H")).toEqual({ loai: "dung", xongTai: buocMp });
    expect(phu.get("H1")).toEqual({ loai: "dung", xongTai: buocMp });
    expect(phu.has("M")).toBe(false);
    expect(auxiliaryHiddenAt(tlp, buocMp, false, null).has("H")).toBe(false);
    expect(auxiliaryHiddenAt(tlp, buocMp, false, null).has("H1")).toBe(false);
    const cuoi = anchorOfGeometryStep(tlp, geometryStepCount(tlp) - 1);
    expect(auxiliaryHiddenAt(tlp, cuoi, false, null).has("H")).toBe(true);
    expect(auxiliaryHiddenAt(tlp, cuoi, false, null).has("H1")).toBe(true);
    expect(auxiliaryHiddenAt(tlp, cuoi, true, null).has("H")).toBe(false);
    expect(auxiliaryHiddenAt(tlp, cuoi, false, "mp_td_q").has("H")).toBe(false);
    const tlpSub = withSubEntities(tlp);
    expect(auxiliaryHiddenAt(tlpSub, cuoi, false, null).has("H")).toBe(true);
    expect(auxiliaryHiddenAt(tlpSub, cuoi, false, null).has("H1")).toBe(true);
  });
});



/* sphere-sample-source-authority — mặt phẳng ĐỀ ĐẶT TÊN cắt khối cong là mặt cắt (backend `CONSTRUCT_CUTTING_OBJECT`),
 * không phải hình phụ: đường tròn giao nằm trên nó nên nó phải còn ở cảnh cuối. Đọc bài mẫu THẬT. */
describe("mặt phẳng cắt khối cong", () => {
  const mau = (id: string): Scene3D => JSON.parse(readFileSync(join(__dirname, "../../../data/geometry-samples.json"), "utf8"))
    .samples.find((x: { id: string }) => x.id === id).envelope.scene3d as Scene3D;

  /* Owner 2026-10-26: "Dựng mặt phẳng qua B và vuông góc với SC" — `mpb` is NEW geometry (through B, ⊥ line SC), not a
   * face or diagonal plane of the drawn solid; the distance kc is measured TO it. It was hidden at every step as a
   * "measurement-only" plane, so the learner never saw the plane the problem asks to construct. */
  it("mp-vuong-goc-duong: a plane not spanned by the solid's points is not a hidden measurement plane", () => {
    const s = mau("mp-vuong-goc-duong");
    const cuoi = s.formation!.steps.length - 1;
    expect(s.objects.find((o) => o.id === "mpb")!.depends).toEqual(["B", "sc"]);
    expect(auxiliaryObjects(s).has("mpb")).toBe(false);
    expect(auxiliaryHiddenAt(s, cuoi, false, null).has("mpb")).toBe(false);
  });

  it.each(["cau-cat-mat-phang", "tru-thiet-dien-tron"])("%s: (P) không bị ẩn ở bước cuối", (id) => {
    const s = mau(id);
    const cuoi = s.formation!.steps.length - 1;
    expect(auxiliaryObjects(s).has("P")).toBe(false);
    expect(auxiliaryHiddenAt(s, cuoi, false, null).has("P")).toBe(false);
  });

  it("mặt cầu: chỉ tâm I là điểm — không còn điểm bố cục do hệ bịa", () => {
    expect(mau("cau-cat-mat-phang").objects.filter((o) => o.type === "point3").map((o) => o.id)).toEqual(["I"]);
  });
});

describe("G7 — envelope cũ (không formation_roles): luật ẩn mặt phẳng đo không đọc TÊN vật", () => {
  const diem = (id: string, xyz: string[]) => ({ id, type: "point3", xyz, origin: "free", depends: [] });
  const legacy = (idMp: string, qua: string[]): Scene3D => ({
    free_objects: ["A", "B", "C", "D", "S"],
    objects: [
      diem("A", ["0", "0", "0"]), diem("B", ["2", "0", "0"]), diem("C", ["2", "2", "0"]), diem("D", ["0", "2", "0"]),
      diem("S", ["0", "0", "4"]),
      { id: "chop", type: "solid", origin: "derived", depends: ["A", "B", "C", "D", "S"], vertex_ids: ["A", "B", "C", "D", "S"],
        faces: [[0, 1, 2, 3], [0, 1, 4], [1, 2, 4], [2, 3, 4], [3, 0, 4]] },
      { id: idMp, type: "plane3", origin: "derived", depends: qua, point: ["0", "0", "0"], normal: ["0", "0", "1"] },
      { id: "d", type: "quantity", render: "readout", origin: "derived", depends: ["S", idMp], value: "4" },
    ],
    events: [],
  } as unknown as Scene3D);

  it("mặt phẳng qua ba đỉnh của MỘT mặt khối (đáy) mà chỉ đại lượng dựa vào ⇒ ẩn, dù id là gì", () => {
    for (const id of ["day", "mat_day", "p7"]) {
      expect(auxiliaryObjects(legacy(id, ["A", "B", "C"])).get(id)).toEqual({ loai: "do", xongTai: -1 });
    }
  });

  it("mặt phẳng chéo (S, A, C — không phải một mặt khối) có đại lượng dựa vào ⇒ không ẩn, dù id là `day`", () => {
    for (const id of ["day", "mp_cheo"]) expect(auxiliaryObjects(legacy(id, ["S", "A", "C"])).has(id)).toBe(false);
  });
});
