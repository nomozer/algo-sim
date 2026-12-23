import { afterEach, describe, expect, it, vi } from "vitest";
import { readFileSync } from "node:fs";
import { join } from "node:path";
import {
  PLAYBACK_INTERVAL_MS,
  focusAt,
  geometryStepList,
  numericalBasis,
  isFirstStep,
  isLastStep,
  nextStep,
  prefersReducedMotion,
  prevStep,
  quantityChoices,
  type Scene3D,
} from "./scene3d-model";
import { quantitySources } from "./scene3d-annotations";
import { directDependencies } from "./interaction-state";

/**
 * PHASE 5E — phát lại quá trình dựng.
 *
 * Ranh giới trung tâm, và nó kiểm được: **playback chỉ phát ra một số nguyên**.
 * Người học điều khiển THỜI GIAN và GÓC NHÌN; nội dung toán học thì không.
 */

function scene(): Scene3D {
  return {
    free_objects: ["A", "B"],
    objects: [
      { id: "A", label: "A", type: "point3", render: "point_marker",
        origin: "free", producer: null, depends: [], xyz: ["0", "0", "0"] },
      { id: "B", label: "B", type: "point3", render: "point_marker",
        origin: "free", producer: null, depends: [], xyz: ["1", "0", "0"] },
      { id: "M", label: "M", type: "point3", render: "point_marker",
        origin: "derived", producer: "construct_point.midpoint",
        depends: ["A", "B"], xyz: ["1/2", "0", "0"] },
    ],
    events: [
      { step_index: 0, action: "INIT", object: null, depends: [],
        explanation: "Khởi tạo dữ kiện đề cho." },
      { step_index: 1, action: "CREATE", object: "M", depends: ["A", "B"],
        explanation: "Dựng điểm M là trung điểm AB." },
    ],
  };
}

afterEach(() => {
  vi.unstubAllGlobals();
});

// ══ ĐIỀU HƯỚNG BƯỚC — hàm thuần ═════════════════════════════════════════
describe("(5E) điều hướng bước", () => {
  const s = scene();

  it("tiến/lùi và kẹp ở hai đầu", () => {
    expect(nextStep(s, 0)).toBe(1);
    expect(nextStep(s, 1)).toBe(1);
    expect(prevStep(s, 1)).toBe(0);
    expect(prevStep(s, 0)).toBe(0);
  });

  it("biết đâu là đầu, đâu là cuối", () => {
    expect(isFirstStep(s, 0)).toBe(true);
    expect(isLastStep(s, 1)).toBe(true);
    expect(isLastStep(s, 0)).toBe(false);
  });

  it("cảnh RỖNG không làm vỡ điều hướng", () => {
    const rong: Scene3D = { objects: [], events: [], free_objects: [] };
    expect(nextStep(rong, 0)).toBe(0);
    expect(isLastStep(rong, 0)).toBe(true);
  });

  it("nêu đúng đối tượng đang dựng và thứ nó dựa trên", () => {
    expect(focusAt(s, 1)).toEqual({ created: "M", depends: ["A", "B"] });
    expect(focusAt(s, 0)).toEqual({ created: null, depends: [] });
  });
});

// ══ GIẢM CHUYỂN ĐỘNG — lỗ mà CSS không phủ được ═════════════════════════
describe("(5E) tôn trọng giảm chuyển động ở tầng JS", () => {
  it("SSR (không có window) ⇒ false, không tự suy diễn", () => {
    // Không suy diễn sở thích của một người chưa có mặt.
    expect(prefersReducedMotion()).toBe(false);
  });

  it("matchMedia báo reduce ⇒ true", () => {
    vi.stubGlobal("window", {
      matchMedia: (q: string) => ({ matches: q.includes("reduce") }),
    });
    expect(prefersReducedMotion()).toBe(true);
  });

  it("matchMedia ném lỗi ⇒ false, KHÔNG làm vỡ giao diện", () => {
    vi.stubGlobal("window", {
      matchMedia: () => { throw new Error("không hỗ trợ"); },
    });
    expect(prefersReducedMotion()).toBe(false);
  });
});

// ══ VỎ ĐIỀU KHIỂN ═══════════════════════════════════════════════════════
describe("(5E) vỏ điều khiển", () => {

  /* ── (G1) DẢI TIÊU ĐIỂM TRA NGƯỢC SANG SIÊU DỮ LIỆU ───────────────────
   *
   * `focusAt` trả **id** — đúng, vì trace nói bằng id. Nhưng dải này là bề mặt
   * học sinh, và in id thẳng ra là cách `Đang dựng the_tich_sabcd` /
   * `Dựa trên S_ABCD` lên tới màn hình
   * (`GEOMETRY_ARCHITECTURE_EXPRESSIVENESS_AUDIT §4`).
   *
   * Cảnh dưới đây dựng đúng hình dạng ấy: id là tên biến IR, còn tên đọc được
   * và ký hiệu nằm ở `label`/`notation` do backend phát. */

  it("nguồn số của một đại lượng (ô soi «Tính trực tiếp từ») tra id sang KÝ HIỆU, không in id IR (payload thật)", () => {
    // W05: thẻ lời giải (nơi dòng «Dựa trên:» từng sống) đã gỡ; nguồn số đọc ở ô soi khi chọn đại lượng, cùng
    // `quantitySources` và cùng cách gọi ngắn `reference`/`display_label` như ô soi (`ten` của xưởng).
    const that: Scene3D = JSON.parse(readFileSync(join(__dirname,
      "../../../../tests/fixtures/presentation/pedagogical-polish/inputs/fixtures/rectangular_pyramid_positive.json"),
      "utf8")).envelope.scene3d;
    const theoId = new Map(that.objects.map((o) => [o.id, o]));
    const ten = (id: string) => {
      const o = theoId.get(id);
      return o?.reference?.trim() || o?.display_label?.trim() || o?.label?.trim() || "";
    };
    const q = quantityChoices(that, that.events.length - 1);
    const ds = [...q.results, ...q.steps].flatMap((id) => quantitySources(that, id).inputs.map(ten));
    expect(ds.length).toBeGreaterThan(0);
    for (const d of ds) expect(d).not.toMatch(/_/);
  });

  /* W17 · nhãn nhóm cạnh: một câu lệnh NHÓM (`construct_segment` có `items`) có biến
   * đích KHÔNG phải vật của cảnh. Bản W16 rơi về "— (dữ kiện đề cho)" cho mọi tên rỗng,
   * nên bước "Dựng các cạnh bên AD, BE, CF" tự nhận là dữ kiện đề cho. Tên hành động lấy
   * từ `display_label` do backend phát; câu "dữ kiện đề cho" chỉ thuộc bước INIT.
   * Như payload thật (lăng trụ), sự kiện nhóm đưa các đoạn con lên khung (`objects`) — không có
   * chúng, bước nhóm không đổi hình và dòng thời gian gộp nó vào INIT (Task 4 ruling). */
  const canhNhom = (): Scene3D => ({
    free_objects: ["A", "D"],
    objects: [
      { id: "A", label: "Điểm A", notation: "A", type: "point3", render: "point_marker",
        origin: "free", producer: null, depends: [], xyz: ["0", "0", "0"] },
      { id: "D", label: "Điểm D", notation: "D", type: "point3", render: "point_marker",
        origin: "free", producer: null, depends: [], xyz: ["0", "0", "5"] },
      { id: "AD", label: "Cạnh AD", notation: "AD", type: "segment3", render: "segment",
        origin: "derived", producer: "construct_segment", depends: ["A", "D"],
        point_a: ["0", "0", "0"], point_b: ["0", "0", "5"] },
    ],
    events: [
      { step_index: 0, action: "INIT", object: null, depends: [],
        explanation: "Dữ kiện đề cho: AD = 5.", semantic_kind: "EXPLANATION" },
      { step_index: 1, action: "CREATE", object: "canh_ben", objects: ["AD"], depends: ["A", "D"],
        explanation: "Dựng các cạnh bên AD.", display_label: "Các cạnh bên AD",
        semantic_kind: "GEOMETRY_CONSTRUCTION" },
    ],
  });

  it("bước INIT vẫn nói đúng là dữ kiện đề cho", () => {
    expect(geometryStepList(canhNhom())[0].label.toLowerCase()).toContain("dữ kiện đề cho");
  });

  /* w11 (review W10-H3): bước đo thể tích "Dựa trên" ĐÚNG các đại lượng số
   * trực tiếp — diện tích đáy và chiều cao, theo thứ tự chữ công thức — không
   * phải khối (ngữ cảnh cấu trúc). Bước không có nguồn số giữ phụ thuộc hình. */
  const canhTheTich = (): Scene3D => ({
    free_objects: ["khoi", "SA_length"],
    objects: [
      { id: "khoi", label: "Hình chóp S.ABC", notation: "S.ABC", reference: "S.ABC",
        type: "solid", render: "mesh", origin: "derived", producer: null,
        depends: [], vertices: [], faces: [] },
      { id: "SA_length", label: "SA", notation: "SA", reference: "SA", type: "quantity",
        render: "readout", origin: "free", producer: null, depends: [], value: "5" },
      { id: "dt", label: "Diện tích ABC", notation: "S(ABC)", reference: "S(ABC)",
        type: "quantity", render: "readout", origin: "derived", producer: "measure.area",
        depends: ["khoi"], value: "6" },
      { id: "tt", label: "Thể tích S.ABC", notation: "V(S.ABC)", reference: "V(S.ABC)",
        type: "quantity", render: "readout", origin: "derived", producer: "measure.volume",
        depends: ["SA_length", "dt", "khoi"], value: "10",
        dependency_edges: [
          { source_id: "SA_length", relation: "numerical" },
          { source_id: "dt", relation: "numerical" },
          { source_id: "khoi", relation: "structural" }],
        formula: { text: "V = 1/3 × S(ABC) × SA = 10", references: [
          { entity_id: "dt", display_label: "S(ABC)", relation: "numerical" },
          { entity_id: "SA_length", display_label: "SA", relation: "numerical" }] } },
    ],
    events: [
      { step_index: 0, action: "INIT", object: null, depends: [], explanation: "" },
      { step_index: 1, action: "MEASURE", object: "dt", depends: ["khoi"], explanation: "" },
      { step_index: 2, action: "MEASURE", object: "tt",
        depends: ["khoi", "dt", "SA_length"], explanation: "" },
    ],
  });
  it("nguồn số của bước thể tích là S(ABC), SA — không kèm khối", () => {
    const s = canhTheTich();
    expect(numericalBasis(s, s.objects.find((o) => o.id === "tt"))).toEqual(["dt", "SA_length"]);
  });

  it("bước không có nguồn số vẫn còn phụ thuộc hình học (ô soi «Dựa trên» đọc nó)", () => {
    const s = canhTheTich();
    expect(numericalBasis(s, s.objects.find((o) => o.id === "dt"))).toEqual([]);
    expect(directDependencies(s, "dt")).toEqual(["khoi"]);
  });

  it("nhịp phát đủ chậm để đọc lời kể", () => {
    expect(PLAYBACK_INTERVAL_MS).toBeGreaterThanOrEqual(1000);
  });
});
