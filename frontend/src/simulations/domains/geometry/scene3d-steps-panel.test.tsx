/**
 * regular-square-pyramid-w01 — chín chỉnh sửa giao diện đã chốt (ROADMAP §0.1), phần kiểm được không cần WebGL.
 * **0 mạng, 0 LLM.** Quyết định nằm ở hàm thuần nên kiểm thẳng trên hàm.
 */
import { describe, expect, it } from "vitest";
import { readFileSync } from "node:fs";
import { fileURLToPath } from "node:url";
import type { Scene3D } from "./scene3d-model";
import {
  anchorOfGeometryStep,
  geometryStepCount,
  geometryStepList,
  objectsAt,
  quantityChoices,
} from "./scene3d-model";
import { auxiliaryHiddenAt } from "./scene3d-auxiliary";

const CANH: Scene3D = JSON.parse(readFileSync(fileURLToPath(new URL(
  "../../../../tests/fixtures/presentation/pedagogical-polish/inputs/fixtures/rectangular_pyramid_positive.json",
  import.meta.url)), "utf8")).envelope.scene3d;
const CUOI = anchorOfGeometryStep(CANH, geometryStepCount(CANH) - 1);
// Checkout Windows (CRLF) phải cho cùng kết quả: so mẫu nhiều dòng trên "\n".

describe("§0.1-2 · mọi kết quả qua nút chọn đại lượng + một ô chi tiết", () => {
  it("danh sách đại lượng ở bước: kết quả trước, rồi đại lượng trung gian, rồi dữ kiện; không trùng", () => {
    const c = quantityChoices(CANH, CUOI);
    expect(c.results.length).toBeGreaterThan(0);
    const moi = [...c.results, ...c.steps, ...c.givens];
    expect(new Set(moi).size).toBe(moi.length);
    for (const id of moi) expect(CANH.objects.find((o) => o.id === id)?.type).toBe("quantity");
  });

  it("bước đầu (chưa tính gì) không có kết quả để chọn", () => {
    expect(quantityChoices(CANH, 0).results).toEqual([]);
  });
});

describe("§0.1-3/4/5 · «Các bước dựng»", () => {
  it("danh sách = đúng các bước DỰNG (không bước tính), mỗi bước một nhãn và một neo", () => {
    const ds = geometryStepList(CANH);
    expect(ds.length).toBe(geometryStepCount(CANH));
    ds.forEach((b, k) => {
      expect(b.index).toBe(k);
      expect(b.anchor).toBe(anchorOfGeometryStep(CANH, k));
      expect(b.label.trim().length).toBeGreaterThan(0);
    });
  });

});

/* regular-square-pyramid-w03 · H-W2-4. W2 mở một bước dựng cho «Mặt phẳng qua A, B, C» — mặt phẳng chỉ làm toán hạng
 * của chiều cao, ẩn mặc định — nên bước ấy KHÔNG đổi hình khi hình phụ tắt (bất biến W12), và W2 nới ba cổng để nó
 * qua. Thay chú thích «hình phụ, đang ẩn» bằng gốc: mặt phẳng chỉ để đo không mở bước dựng. */
describe("mặt phẳng phụ chỉ để đo không mở bước dựng", () => {
  const RSP: Scene3D = JSON.parse(readFileSync(fileURLToPath(new URL(
    "../../../../tests/fixtures/solids/regular-square-pyramid-metric/inputs/fixtures/regular_square_pyramid_positive.json",
    import.meta.url)), "utf8")).envelope.scene3d;
  const hinhTrungTinh = (sc: Scene3D, g: number) => {
    const k = anchorOfGeometryStep(sc, g);
    const an = auxiliaryHiddenAt(sc, k, false, null);
    return JSON.stringify(objectsAt(sc, k)
      .filter((o) => o.render !== "readout" && o.render !== "non_visual" && !an.has(o.id)).map((o) => o.id).sort());
  };

  it("mọi bước dựng sau bước 0 đổi hình trung tính (hình phụ tắt, không chọn gì)", () => {
    const tinh = Array.from({ length: geometryStepCount(RSP) }, (_, g) => g)
      .filter((g) => g > 0 && hinhTrungTinh(RSP, g) === hinhTrungTinh(RSP, g - 1));
    expect(tinh).toEqual([]);
  });
});
