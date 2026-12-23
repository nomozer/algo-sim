/**
 * regular-square-pyramid-w05 — CHẾ ĐỘ TẬP TRUNG của xưởng 3D. **0 mạng, 0 LLM, 0 WebGL.**
 *
 * Mở một mô phỏng 3D ⇒ không gian lấp trang: thanh trên toàn cục (đăng nhập/đăng ký, điều hướng) không dựng; đường ra
 * về đúng trang trước, và mọi đại lượng của cảnh vẫn chọn được. Không có jsdom: kiểm qua hàm thuần và cấu trúc mã.
 */
import { describe, expect, it, beforeEach } from "vitest";
import { readFileSync } from "node:fs";
import { fileURLToPath } from "node:url";
import type { Scene3D } from "./scene3d-model";
import { coherentFormula, geometryAnchor, objectsAt, quantityChoices } from "./scene3d-model";
import { withSubEntities } from "./scene3d-subentities";
import { useAppStore } from "../../../state/store";
import { registerAllSimulations } from "../../index";
import geometrySamples from "../../../data/geometry-samples.json";

const FIXTURES = fileURLToPath(new URL(
  "../../../../tests/fixtures/presentation/pedagogical-polish/inputs/fixtures/", import.meta.url));
const FAMILIES = ["triangular_pyramid", "triangular_prism", "rectangular_pyramid",
  "cuboid", "cube", "cross_section"] as const;
const canh = (f: string): Scene3D =>
  JSON.parse(readFileSync(`${FIXTURES}${f}_positive.json`, "utf8")).envelope.scene3d;
const SRC = (p: string) => readFileSync(fileURLToPath(new URL(p, import.meta.url)), "utf8")
  .replace(/\/\*[\s\S]*?\*\//g, "").replace(/^\s*\/\/.*$/gm, "");

describe("C · vỏ: không thanh trên toàn cục khi cảnh 3D", () => {
  it("App không dựng `nav-bar` khi `canvasFirst`; gốc mang lớp chế độ tập trung", () => {
    const app = SRC("../../../App.tsx");
    expect(app).toMatch(/\{!canvasFirst && (!isLandingPage && )?\(\s*<header className="nav-bar">/);
    expect(app).toMatch(/canvasFirst \? " la-tap-trung" : ""/);
  });

});

describe("C2 · đường ra về đúng trang trước", () => {
  const env = (geometrySamples as { samples: { envelope: unknown }[] }).samples[0].envelope;
  beforeEach(() => {
    registerAllSimulations();
    useAppStore.getState().reset();
  });

  it("vào từ Thư viện ⇒ quay lại về Thư viện, rời bài (active/bài giao dọn)", () => {
    useAppStore.getState().setView("library");
    useAppStore.getState().loadEnvelope(env as never);
    expect(useAppStore.getState().view).toBe("workspace");
    expect(useAppStore.getState().returnView).toBe("library");
    useAppStore.getState().roiXuong();
    const s = useAppStore.getState();
    expect(s.view).toBe("library");
    expect(s.active).toBeNull();
  });

  it("đổi bài TRONG xưởng không ghi đè trang trước; mặc định là trang chủ", () => {
    useAppStore.getState().setView("history");
    useAppStore.getState().loadEnvelope(env as never);
    useAppStore.getState().loadEnvelope(env as never);
    expect(useAppStore.getState().returnView).toBe("history");
    useAppStore.getState().reset();
    useAppStore.getState().loadEnvelope(env as never);
    expect(useAppStore.getState().returnView).toBe("home");
  });

  it("SimulationWorkspace truyền nút quay lại + tên bài vào xưởng (tên trang tiếng Việt, không định danh)", () => {
    const ws = SRC("../../../components/SimulationWorkspace.tsx");
    expect(ws).toMatch(/quayLai=\{\{ nhan: TEN_TRANG\[(returnView|returnTargetView)\]/);
    expect(ws).toMatch(/onClick: (roiXuong|handleReturnFromWorkspace)/);
    expect(ws).toMatch(/tieuDe=\{active\.envelope\.title/);
  });
});

describe("E · không còn thẻ lời giải lặp dưới mô phỏng", () => {

  it.each(FAMILIES)("%s: mọi đại lượng có công thức vẫn chọn được ở «Đại lượng» (ô soi mang công thức)", (f) => {
    const s = withSubEntities(canh(f));
    const cuoi = geometryAnchor(s, s.events.length - 1);
    const q = quantityChoices(s, cuoi);
    const chon = new Set([...q.results, ...q.steps, ...q.givens]);
    const coMat = new Set(objectsAt(s, cuoi).map((o) => o.id));
    const coCongThuc = s.objects.filter((o) => coMat.has(o.id) && coherentFormula(s, o)?.references.length);
    // Thiết diện không có đại lượng tính: phép kiểm rỗng ở họ ấy, các họ đo đều có công thức.
    if (f !== "cross_section") expect(coCongThuc.length).toBeGreaterThan(0);
    for (const o of coCongThuc) {
      const goc = o.annotation?.same_as && chon.has(o.annotation.same_as) ? o.annotation.same_as : o.id;
      expect(chon, o.id).toContain(goc);
    }
  });
});
