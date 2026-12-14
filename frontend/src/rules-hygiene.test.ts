import { readFileSync } from "node:fs";
import { join } from "node:path";
import { describe, expect, it } from "vitest";

/**
 * VỆ SINH docs/RULES.md — con trỏ hiện hành, Graphify và 9 quy tắc kỹ thuật bền vững.
 */

const DOCS = join(__dirname, "..", "..", "docs");

describe("docs/RULES.md — con trỏ hiện hành & 9 quy tắc kỹ thuật bền vững", () => {
  const rules = readFileSync(join(DOCS, "RULES.md"), "utf-8");

  it("không còn tuyên bố kiến trúc cũ (Pyodide / llm_script / ba nguồn trace)", () => {
    expect(rules).not.toContain("Pyodide");
    expect(rules).not.toContain("llm_script");
    expect(rules).not.toContain("ba nguồn trace");
    expect(rules).not.toContain("Vẽ tự do");
  });

  it("nêu đúng thứ tự đọc tài liệu sống chuẩn tắc + CODE THẮNG, TEST THẮNG", () => {
    for (const doc of [
      "README.md",
      "architecture/overview.md",
      "development/testing.md",
      "frontend/design-system.md",
      "evaluation/results.md",
      "OPEN_ISSUES.md",
    ]) {
      expect(rules).toContain(doc);
    }
    expect(rules.toUpperCase()).toContain("CODE THẮNG, TEST THẮNG");
  });

  it("mã hóa 9 quy tắc kỹ thuật bền vững & Graphify", () => {
    for (const rule of [
      "Root Cause First",
      "Example Generalization",
      "No Case-Specific Patching",
      "Unified Geometry Presentation",
      "Step-aware Rendering",
      "Preserve Semantic Context",
      "Reuse First",
      "Active Cleanup",
      "Live Evidence",
      "Graphify",
    ]) {
      expect(rules).toContain(rule);
    }
  });
});
