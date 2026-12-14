import { existsSync, readFileSync } from "node:fs";
import { join } from "node:path";
import { fileURLToPath } from "node:url";
import { describe, expect, it } from "vitest";

/**
 * SYNC-LOCK — Neo điều hướng mã nguồn bằng Graphify + docs/architecture/overview.md
 * (thay cho docs/CODE_INDEX.md thủ công đã được dọn trong system-finalization).
 */

const SRC = fileURLToPath(new URL(".", import.meta.url));
const FRONTEND = join(SRC, "..");
const ROOT = join(FRONTEND, "..");

describe("sync-lock · Graphify config & canonical navigation docs", () => {
  it("keeps .graphifyignore and gitignore rules protecting build/data dirs", () => {
    const gitignore = readFileSync(join(ROOT, ".gitignore"), "utf-8");
    expect(gitignore).toContain("graphify-out/");
    expect(gitignore).toContain(".graphifyignore");

    const giPath = join(ROOT, ".graphifyignore");
    expect(existsSync(giPath), ".graphifyignore must exist at repo root").toBe(true);
    const ignoreText = readFileSync(giPath, "utf-8");
    for (const excluded of ["node_modules", ".venv", "docs/evaluation"]) {
      expect(ignoreText).toContain(excluded);
    }
  });

  it("canonical architecture overview and docs hub exist and reference core geometry runtime modules", () => {
    const overview = readFileSync(join(ROOT, "docs", "architecture", "overview.md"), "utf-8");
    const docsReadme = readFileSync(join(ROOT, "docs", "README.md"), "utf-8");
    expect(docsReadme).toContain("architecture/overview.md");
    expect(overview).toContain("scene3d-view.tsx");
    expect(overview).toContain("illustration-renderer.ts");
    expect(overview).toContain("presentation_adapter.py");
  });
});
