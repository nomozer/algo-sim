/** Cây thành phần theo bước dựng và tỉ lệ khung hình của cảnh. */
import { readFileSync } from "node:fs";
import { fileURLToPath } from "node:url";
import { describe, expect, it } from "vitest";
import type { Scene3D } from "./scene3d-model";
import { tiLeKhungHinh } from "./scene3d-view";
import { anchorOfGeometryStep, objectsAt } from "./scene3d-model";
import { groupKeysOf, selectableIds, semanticTree, treeAt, type TreeNode } from "./interaction-state";
import { entitiesPresentAt, withSubEntities } from "./scene3d-subentities";


/* Yêu cầu 5 — «Thành phần» là lối phụ: nhóm thu gọn mặc định, giữ trong bài, nhóm chứa vật đang chọn tự mở; nội
   dung theo bước dựng, KHÔNG lộ vật tương lai (bản trước hiện tên vật chưa dựng ở dạng mờ — vẫn là lộ trước). */
describe("cây thành phần theo bước", () => {
  const day = withSubEntities(RSP); // đúng cảnh xưởng dựng cây (mặt, cạnh sinh thêm)
  const cay = semanticTree(day);
  const ids = (ns: readonly TreeNode[]): string[] => ns.flatMap((n) => [n.isCategory ? `#${n.label}` : n.id, ...ids(n.children)]);

  it("chỉ vật đã có ở bước; nhóm rỗng biến mất", () => {
    const co = entitiesPresentAt(day, anchorOfGeometryStep(day, 1), objectsAt);
    const loc = treeAt(cay, co);
    const thay = ids(loc).filter((x) => !x.startsWith("#"));
    expect(thay.length).toBeGreaterThan(0);
    expect(thay.every((x) => co.has(x))).toBe(true);
    const tatCa = selectableIds(cay);
    expect(tatCa.filter((x) => !co.has(x)).some((x) => thay.includes(x))).toBe(false);
    // …và mọi vật đã có đều hiện — kể cả khi vật cha (khối chưa khép) chưa có: điểm S…D thuộc khối S.ABCD
    // nhưng có trước nó (probe W4 trình duyệt bắt: cây bước 2 thiếu S, A, B, C, D, đáy).
    expect(tatCa.filter((x) => co.has(x)).sort()).toEqual([...thay].sort());
    expect(co.has("khoi_chop")).toBe(false);
    expect(thay).toContain("S");
    const nhomRong = (ns: readonly TreeNode[]): boolean =>
      ns.some((n) => (n.isCategory && n.children.length === 0) || nhomRong(n.children));
    expect(nhomRong(loc)).toBe(false);
    // ở bước cuối mọi vật chọn được đều có mặt
    const cuoi = entitiesPresentAt(day, day.events.length - 1, objectsAt);
    expect(selectableIds(treeAt(cay, cuoi))).toEqual(tatCa.filter((x) => cuoi.has(x)));
  });

  it("khoá nhóm duy nhất theo đường đi; vật đang chọn ⇒ đúng các nhóm trên đường tới nó", () => {
    const keys = (ns: readonly TreeNode[], p = ""): string[] =>
      ns.flatMap((n) => [...(n.isCategory ? [`${p}/${n.id}`] : []), ...keys(n.children, `${p}/${n.id}`)]);
    const k = keys(cay);
    expect(new Set(k).size).toBe(k.length);
    const mot = selectableIds(cay)[selectableIds(cay).length - 1];
    const nhom = groupKeysOf(cay, mot);
    expect(nhom.length).toBeGreaterThan(0);
    expect(nhom.every((x) => k.includes(x))).toBe(true);
    expect(groupKeysOf(cay, "khong-co")).toEqual([]);
  });
});

/* Yêu cầu 4 — canvas lấy phần chiều cao còn lại, thanh phát sát đáy vùng mô phỏng; «Bước n/N» trong thanh; mô tả
   đầy đủ của bước ở bảng «Các bước dựng», không thành dòng dài dưới thanh. */
const RSP: Scene3D = JSON.parse(readFileSync(fileURLToPath(new URL(
  "../../../../tests/fixtures/solids/regular-square-pyramid-section/inputs/fixtures/regular_square_pyramid_positive.json",
  import.meta.url)), "utf8")).envelope.scene3d;

/* mobile-canvas-fit (D5): khổ hẹp — canvas cao vừa hình. Đo trước sửa (390×844): canvas 519 px, hình lấp 53 % chiều
   cao, dải trắng 107 + 137 px; mở «Các bước dựng» cuộn trang 338 px và hình rời khỏi khung nhìn. */
describe("D5 · khổ hẹp: canvas cao vừa hình", () => {

  it("tỉ lệ hình chỉ theo CẢNH (cùng hướng nhìn + phép xoay hiển thị với khung nhìn): bước, lựa chọn, bảng không đổi nó", () => {
    const r = tiLeKhungHinh(RSP.objects);
    expect(r).not.toBeNull();
    expect(r!).toBeGreaterThan(0);
    expect(tiLeKhungHinh(RSP.objects)).toBe(r);
    // Cảnh không cạnh (khung cũ ôm mặt cầu bao) ⇒ không tỉ lệ ⇒ trình phát giữ chiều cao khả dụng.
    expect(tiLeKhungHinh(RSP.objects.filter((o) => o.type === "point3"))).toBeNull();
  });

});
