import { readFileSync, readdirSync } from "node:fs";
import { join } from "node:path";
import { describe, expect, it } from "vitest";
import { renderToString } from "react-dom/server";
import {
  NHAN_GIAI_DOAN,
  NHAN_LOAI_VAN_DE,
  UnsupportedNotice,
} from "./SimulationWorkspace";

/**
 * (PRODUCT_RESPONSE_CONTRACT_ALIGNMENT) BỀ MẶT TỪ CHỐI PHẢI NÓI ĐỦ VÀ NÓI THẬT.
 *
 * `THESIS_DRAFT §1.6/§3.9` hứa một *"từ chối có cấu trúc — nêu giai đoạn dừng,
 * loại thất bại, mã lỗi"*. Lượt đo cuối giao `n1` với `stage_reached = null` và
 * `error_code = null`, và màn hình không hiện một chữ nào về giai đoạn dừng.
 *
 * Hai luật chia đôi trách nhiệm, và bộ test này khoá cả hai:
 *
 *   BACKEND sở hữu PHÂN LOẠI — `stage_reached`, `failure_category`,
 *     `error_code`. Frontend không được suy ra chúng, và tuyệt đối không được
 *     đoán chúng bằng cách dò chữ trong `reason`/`learner_reason`.
 *   FRONTEND sở hữu CÁCH NÓI — bảng nhãn tiếng Việt. Khoá kĩ thuật vào, tên
 *     tiếng Việt ra; đúng cách dùng mà `ui-hygiene.test.ts` cho phép.
 *
 * Fixture đọc từ `docs/evaluation/…/product-ui-result-rendering/fixtures` —
 * phản hồi THẬT của lượt đo cuối, dựng lại 0 lượt gọi. Không dựng envelope giả
 * cho hai ca trung tâm: một bề mặt xanh trên envelope tự bịa không chứng minh
 * gì về sản phẩm.
 */

const FIXTURES = join(
  __dirname,
  "..",
  "..",
  "..",
  "tests", "fixtures", "geometry", "probes", "product-ui-result-rendering",
  "fixtures",
);

type Envelope = {
  status: string;
  reason: string;
  learner_reason?: string;
  failure_category?: string;
  error_code?: string;
  stage_reached?: string;
  refusal_cause?: "SOURCE" | "CONSTRUCTION" | "UNKNOWN";
  reason_code?: string;
};

function docFixture(id: string): Envelope {
  return JSON.parse(readFileSync(join(FIXTURES, `${id}.json`), "utf8")).envelope;
}

function html(unsupported: Partial<Envelope> & { reason: string }): string {
  return renderToString(
    <UnsupportedNotice unsupported={unsupported} />,
  ).replace(/<!--.*?-->/g, "");
}

const N1 = "n1_khoi_tron_xoay_tong_quat";
const N2 = "n2_khoi_ghep_bu_can_boolean";

describe("hai ca âm của lượt đo cuối hiện đủ bốn sự thật", () => {
  it.each([N1, N2])("%s — envelope mang đủ trường cấu trúc", (id) => {
    const e = docFixture(id);
    expect(e.status).toBe("unsupported");
    expect(e.stage_reached, "giai đoạn dừng").toBeTruthy();
    expect(e.error_code, "mã lỗi").toBeTruthy();
    expect(e.failure_category).toBeTruthy();
    expect(e.learner_reason).toBeTruthy();
  });

  it.each([N1, N2])("%s — màn hình hiện giai đoạn và loại vấn đề", (id) => {
    const out = html(docFixture(id));
    expect(out).toContain("Dừng ở bước");
    expect(out).toContain("Loại vấn đề");
    expect(out).not.toContain("Không xác định được từ phản hồi cũ");
  });

  it.each([N1, N2])("%s — KHÔNG lộ mã kĩ thuật ra màn hình", (id) => {
    const e = docFixture(id);
    const out = html(e);
    expect(out).not.toContain(e.error_code!);
    expect(out).not.toContain(e.stage_reached!);
    expect(out).not.toContain(e.failure_category!);
  });

  it("n2 — tiêu đề và lý do KHÔNG nói hai kết luận khác nhau", () => {
    const out = html(docFixture(N2));
    // Ngoài bao đóng: không được vừa nói "ngoài các phép dựng" vừa khuyên
    // "diễn đạt lại đề" — viết lại không tạo ra một phép dựng chưa tồn tại.
    expect(out).toContain("ngoài các phép dựng");
    expect(out).not.toContain("diễn đạt lại");
  });

  it("n1 — không hứa hệ mô phỏng được dạng bài này", () => {
    const out = html(docFixture(N1));
    expect(out).not.toContain("Dạng bài này hệ có mô phỏng");
  });
});

describe("envelope CŨ thiếu trường vẫn render an toàn", () => {
  it("thiếu cả stage lẫn code → nói KHÔNG XÁC ĐỊNH, không đoán", () => {
    const out = html({
      reason: "Bài này chưa có mô phỏng phù hợp trong danh mục.",
      learner_reason: "Hệ chưa dựng được mô phỏng cho đề này.",
    });
    // HFOI-F6: thiếu trường xảy ra cả ở envelope cũ LẪN envelope từ chối của preview ⇒ không gọi là "phản hồi cũ".
    expect(out).toContain("Không xác định được");
    expect(out).not.toContain("phản hồi cũ");
    expect(out).toContain("Dừng ở bước");
  });

  it("mã lạ (backend mới hơn FE) → nhãn trung tính, KHÔNG in mã thô", () => {
    const out = html({
      reason: "x",
      learner_reason: "y",
      stage_reached: "mot_giai_doan_chua_co_nhan",
      error_code: "mot_ma_chua_co_nhan",
    });
    expect(out).not.toContain("mot_giai_doan_chua_co_nhan");
    expect(out).not.toContain("mot_ma_chua_co_nhan");
    // Mã MỚI hơn frontend — gọi nó là "phản hồi cũ" là nói sai (HFOI-F6).
    expect(out).toContain("Không xác định được");
    expect(out).not.toContain("phản hồi cũ");
  });

  it("không có learner_reason lẫn reason → vẫn có một câu tử tế", () => {
    const out = html({ reason: undefined as unknown as string });
    expect(out).toContain("chưa được kiểm chứng");
  });
});

describe("ca dương KHÔNG bao giờ đi qua bề mặt từ chối", () => {
  it("mọi fixture dương đều status ok và không có trường từ chối", () => {
    const duong = readdirSync(FIXTURES).filter((f) => f.startsWith("p"));
    expect(duong.length).toBe(7);
    for (const f of duong) {
      const e = docFixture(f.replace(/\.json$/, ""));
      expect(e.status, f).toBe("ok");
      expect(e.learner_reason, f).toBeUndefined();
    }
  });
});

/**
 * §9.7 — GUARD KIẾN TRÚC. Thay bảng tra bằng phép DÒ CHUỖI phải làm test này
 * đỏ. Không có nó, một bản vá "tiện tay" kiểu `reason.includes("phủ")` sẽ xanh
 * hết và dựng lại đúng thẩm quyền phân loại thứ hai mà `error_codes.py` tồn
 * tại để thay.
 */
describe("frontend KHÔNG suy phân loại từ chuỗi", () => {
  const src = readFileSync(join(__dirname, "SimulationWorkspace.tsx"), "utf8");
  const than = src.slice(src.indexOf("export function UnsupportedNotice"));

  it("không dò chuỗi trên reason/learner_reason", () => {
    const toi: string[] = [];
    for (const m of than.matchAll(
      /\b(reason|learner_reason)\b\s*[?.]*\s*\.\s*(includes|match|indexOf|startsWith|endsWith|search|test)\b/g,
    )) {
      toi.push(m[0]);
    }
    // Cả chiều ngược lại: regex/`test()` lấy `reason` làm đối số.
    for (const m of than.matchAll(/\.test\(\s*[a-zA-Z_.]*reason/g)) toi.push(m[0]);
    expect(toi, `phân loại phải đọc TRƯỜNG, không đọc văn xuôi:\n${toi.join("\n")}`)
      .toEqual([]);
  });

  it("mỗi nhánh phân loại đều so bằng === trên một trường có cấu trúc", () => {
    const truong = ["failure_category", "error_code", "stage_reached"];
    for (const t of truong) {
      const dung = than.includes(`unsupported.${t}`);
      if (!dung) continue;
      // Chỉ chấp nhận so sánh hằng hoặc tra bảng — không toán tử chuỗi nào.
      const xau = new RegExp(
        `unsupported\\.${t}\\s*\\.\\s*(includes|match|indexOf|search|slice|replace)`,
      );
      expect(xau.test(than), `${t} bị xử lý như văn xuôi`).toBe(false);
    }
  });
});

/* W17 §15.3 — câu gợi ý đọc `refusal_cause` (backend sở hữu). Đề hợp lệ (CONSTRUCTION) hay chưa rõ
   (UNKNOWN) thì KHÔNG bảo học sinh viết lại đề; chỉ SOURCE mới mời sửa dữ kiện trong đề. */
describe("gợi ý theo nguyên nhân từ chối", () => {
  const BAO_SUA_DE = ["diễn đạt lại", "kiểm tra lại đề", "đối chiếu lại các số liệu trong đề", "sửa đề", "nêu rõ hình"];
  const the = (refusal_cause?: Envelope["refusal_cause"]) => html({
    reason: "NON_POSITIVE_LENGTH", learner_reason: "…", failure_category: "geometry_generation_failed",
    error_code: "semantic_program_invalid", stage_reached: "semantic_analyze", refusal_cause,
  });

  it.each(["UNKNOWN", undefined] as const)("%s — không bảo sửa đề, gợi ý gửi lại có điều kiện", (nn) => {
    const out = the(nn);
    expect(BAO_SUA_DE.filter((c) => out.includes(c))).toEqual([]);
    expect(out).toContain("gửi lại");
  });

  /* Lượt trình duyệt T7: lời backend của SOURCE/CONSTRUCTION đã nói nguyên nhân VÀ việc nên làm
     ("…đề không cần sửa — em có thể gửi lại…"); câu gợi ý cũ nhắc lại y ý ấy ngay bên dưới. Luật
     của thẻ (nhánh ngoài bao đóng): gợi ý phải nói THỨ KHÁC `learner_reason` — không có gì khác để
     nói thì không có gợi ý. */
  it.each(["SOURCE", "CONSTRUCTION"] as const)("%s — không có câu gợi ý nhắc lại lời backend", (nn) => {
    const out = the(nn);
    expect(out).toContain("…");
    expect(out).not.toContain('class="notes"');
  });

  it("CONSTRUCTION ở cổng nguồn — loại vấn đề nói hệ dựng lệch đề, không nói dữ kiện thiếu nguồn", () => {
    const the2 = (refusal_cause: Envelope["refusal_cause"]) => html({
      reason: "CONSTRUCTION_NOT_TEXT_BOUND", learner_reason: "…", failure_category: "geometry_generation_failed",
      error_code: "input_not_grounded", stage_reached: "assumption", refusal_cause,
    });
    expect(the2("CONSTRUCTION")).toContain("hệ dựng lệch với đề bài");
    expect(the2("CONSTRUCTION")).not.toContain(NHAN_LOAI_VAN_DE.input_not_grounded);
    expect(the2("SOURCE")).toContain(NHAN_LOAI_VAN_DE.input_not_grounded);
  });
});

/* W18 §16.4 — chặng `construction_binding` (phép dựng điểm ↔ quan hệ của đề). CHƯA ĐỐI CHIẾU được
   (nguyên nhân UNKNOWN) là giới hạn của hệ: loại vấn đề không được nói "dữ kiện không truy được về đề
   bài" — câu ấy quy lỗi cho đề. Phân nhánh bằng `stage_reached` (trường có cấu trúc), không dò chữ. */
describe("đối chiếu phép dựng điểm với đề", () => {
  const the = (refusal_cause: Envelope["refusal_cause"]) => html({
    reason: "…", learner_reason: "…", failure_category: "geometry_generation_failed",
    error_code: "input_not_grounded", stage_reached: "construction_binding", refusal_cause,
  });

  it("chặng có nhãn tiếng Việt", () => {
    expect(NHAN_GIAI_DOAN.construction_binding).toBeTruthy();
    expect(the("UNKNOWN")).toContain(NHAN_GIAI_DOAN.construction_binding);
  });

  it("chưa đối chiếu — loại vấn đề nói giới hạn của hệ, không quy cho dữ kiện của đề", () => {
    const out = the("UNKNOWN");
    expect(out).toContain("hệ chưa đối chiếu được phép dựng với đề");
    expect(out).not.toContain(NHAN_LOAI_VAN_DE.input_not_grounded);
  });

  it("lệch — loại vấn đề vẫn nói hệ dựng lệch đề", () => {
    expect(the("CONSTRUCTION")).toContain("hệ dựng lệch với đề bài");
  });
});

/* W20 §17 (thẻ sửa ở cuboid-final-review) — điểm đề định nghĩa bằng quan hệ mà chương trình ĐẶT BẰNG TOẠ
   ĐỘ: toạ độ có thể đúng, hệ chỉ CHƯA KIỂM CHỨNG được, nên nhãn không được nói "hệ dựng lệch với đề bài"
   (câu ấy chỉ dành cho ca lệch đã chứng minh). Phân nhánh bằng `reason_code` (trường có cấu trúc), không
   dò chữ, và mã máy không bao giờ lên màn hình. */
describe("điểm đặt bằng toạ độ thay vì dựng từ quan hệ", () => {
  const the = (reason_code: string, refusal_cause: Envelope["refusal_cause"]) => html({
    reason: "…", learner_reason: "…", failure_category: "geometry_generation_failed",
    error_code: "input_not_grounded", stage_reached: "construction_binding", refusal_cause, reason_code,
  });

  it("nhãn nói chưa kiểm chứng được phép dựng — không nói dựng lệch, không lộ mã, không gợi ý gửi lại", () => {
    const out = the("CONSTRUCTION_REPLACED_BY_COORDINATES", "CONSTRUCTION");
    expect(out).toContain("chưa kiểm chứng được phép dựng");
    expect(out).not.toContain("hệ dựng lệch với đề bài");
    expect(out).not.toContain(NHAN_LOAI_VAN_DE.input_not_grounded);
    expect(out).not.toContain("CONSTRUCTION_REPLACED_BY_COORDINATES");
    expect(out).not.toContain('class="notes"');
    expect(out).toContain(NHAN_GIAI_DOAN.construction_binding);
  });

  it("đối chứng — ca lệch đã chứng minh giữ nhãn dựng lệch", () => {
    const out = the("CONSTRUCTION_NOT_TEXT_BOUND", "CONSTRUCTION");
    expect(out).toContain("hệ dựng lệch với đề bài");
    expect(out).not.toContain("chưa kiểm chứng được phép dựng");
  });

  it("đối chứng — ca chưa đối chiếu được giữ nhãn của nó", () => {
    const out = the("CONSTRUCTION_BINDING_UNVERIFIED", "UNKNOWN");
    expect(out).toContain("hệ chưa đối chiếu được phép dựng với đề");
    expect(out).not.toContain("chưa kiểm chứng được phép dựng");
  });
});

describe("bảng nhãn phủ hết thứ fixture thật mang tới", () => {
  it("mọi stage/code trong 9 fixture đều có nhãn", () => {
    const thieu: string[] = [];
    for (const f of readdirSync(FIXTURES)) {
      const e = docFixture(f.replace(/\.json$/, ""));
      if (e.status !== "unsupported") continue;
      if (e.stage_reached && !NHAN_GIAI_DOAN[e.stage_reached]) {
        thieu.push(`giai đoạn ${e.stage_reached}`);
      }
      const khoa = e.error_code ?? e.failure_category;
      if (khoa && !NHAN_LOAI_VAN_DE[khoa]) thieu.push(`loại ${khoa}`);
    }
    expect(thieu, `bảng nhãn thiếu:\n${thieu.join("\n")}`).toEqual([]);
  });
});
