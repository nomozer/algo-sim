/**
 * frontend-impact-context.mjs — SO ĐỒ SỞ HỮU & BÁN KÍNH ẢNH HƯỞNG TRƯỚC KHI SỬA `frontend/src`.
 *
 * Khi sửa module dưới `frontend/src/**` (`.ts` · `.tsx` · `.css`), guard không chặn luồng
 * làm việc (luôn exit 0) mà cung cấp ngữ cảnh sở hữu từ các tài liệu sống chuẩn tắc
 * (`docs/architecture/overview.md`, `docs/frontend/design-system.md`), trạng thái chỉ mục
 * `graphify-out/graph.json`, và bán kính ảnh hưởng thực tế của các lớp CSS trong bản vá.
 */
import { existsSync, readFileSync, readdirSync, statSync } from "node:fs";
import { dirname, join, relative, resolve } from "node:path";
import { fileURLToPath } from "node:url";

/* `.claude/hooks/` → gốc kho. Bám vào vị trí script chứ KHÔNG bám `cwd`. */
const ROOT = resolve(dirname(fileURLToPath(import.meta.url)), "..", "..");
const SRC = join(ROOT, "frontend", "src");
const LIVING_REFS = [
  { label: "docs/architecture/overview.md", path: join(ROOT, "docs", "architecture", "overview.md") },
  { label: "docs/frontend/design-system.md", path: join(ROOT, "docs", "frontend", "design-system.md") },
  { label: "docs/README.md", path: join(ROOT, "docs", "README.md") },
];
const GRAPH_PATH = join(ROOT, "graphify-out", "graph.json");

/** Mọi file nguồn dưới `frontend/src`, đọc một lượt (≈224 file, ≈3 MB). */
function walk(dir, out = []) {
  for (const name of readdirSync(dir)) {
    if (name === "node_modules" || name.startsWith(".")) continue;
    const p = join(dir, name);
    if (statSync(p).isDirectory()) walk(p, out);
    else if (/\.(ts|tsx|css)$/.test(name)) out.push(p);
  }
  return out;
}

/** Thoát escape regex cho token lớp CSS (chỉ chữ/số/gạch nối nên rất hẹp). */
const esc = (t) => t.replace(/[^\w]/g, (c) => `\\${c}`);

/* ⚠ KHÔNG dùng `process.exit()` trong file này. Trên Windows `process.stdout`
   nối vào PIPE là kênh BẤT ĐỒNG BỘ; `exit()` ngay sau `write()` vứt luôn phần
   chưa kịp đẩy, và hook "chạy xong, im lặng" — đúng kiểu hỏng khó thấy nhất
   (đã mắc đúng lần chạy thử đầu tiên). Thân guard nằm gọn trong `main()` trả về
   chuỗi, ghi một lần ở cuối, rồi để tiến trình tự kết thúc. */
function main() {
  const raw = readFileSync(0, "utf8");
  let input;
  try { input = JSON.parse(raw); } catch { return null; }

  const toolInput = input?.tool_input ?? {};
  const filePath = toolInput.file_path;
  if (typeof filePath !== "string" || !filePath) return null;

  const rel = relative(ROOT, resolve(filePath)).split("\\").join("/");
  if (!rel.startsWith("frontend/src/")) return null;
  if (!/\.(ts|tsx|css)$/.test(rel)) return null;

  const base = rel.slice(rel.lastIndexOf("/") + 1);

  /* ── 1. Tài liệu sống nói gì về file / miền này + Graphify ─────────────── */

  const docMatches = [];
  for (const ref of LIVING_REFS) {
    try {
      const hits = readFileSync(ref.path, "utf8")
        .split(/\r?\n/)
        .filter((l) => l.includes(rel) || l.includes(base))
        .map((l) => l.trim())
        .filter(Boolean)
        .slice(0, 4);
      if (hits.length) {
        docMatches.push({ label: ref.label, hits });
      }
    } catch {
      // Tài liệu sống tùy chọn; không chặn Edit/Write nếu một file chưa tải.
    }
  }
  const hasGraphify = existsSync(GRAPH_PATH);

  /* ── 2. Bán kính ảnh hưởng của các lớp CSS trong bản vá ────────────────── */

  /* Payload = toàn bộ `tool_input`: phủ được `old_string`/`new_string` của Edit,
     `content` của Write, và cả mảng `edits` nếu công cụ đổi hình dạng sau này. */
  const payload = JSON.stringify(toolInput).slice(0, 60000);

  /* Ứng viên: token có gạch nối (`workspace-card`, `dag-legend`) hoặc token
     đứng sau dấu chấm. Bộ lọc "phải có định nghĩa trong một file .css" ở dưới
     mới là thứ quyết định, nên ở đây cứ bắt rộng — nhận bừa một từ tiếng Anh
     cũng bị loại ngay sau đó. */
  const candidates = new Set();
  for (const m of payload.matchAll(/\.?([a-zA-Z][a-zA-Z0-9]*(?:-[a-zA-Z0-9]+)+)/g)) candidates.add(m[1]);
  for (const m of payload.matchAll(/\.([a-zA-Z][a-zA-Z0-9_]*)[\s,{:>.]/g)) candidates.add(m[1]);

  let rows = [];
  let scanned = 0;
  if (candidates.size) {
    const files = walk(SRC).map((p) => ({
      rel: relative(ROOT, p).split("\\").join("/"),
      text: readFileSync(p, "utf8"),
    }));
    scanned = files.length;

    for (const token of candidates) {
      /* Chỉ giữ token THẬT SỰ là một lớp CSS có định nghĩa — bộ lọc này là thứ
         giữ báo cáo còn đọc được thay vì phun ra mọi chuỗi kebab trong bản vá. */
      const defRe = new RegExp(`\\.${esc(token)}(?![\\w-])`);
      const defs = files.filter((f) => f.rel.endsWith(".css") && defRe.test(f.text));
      if (!defs.length) continue;

      const useRe = new RegExp(`(?<![\\w-])${esc(token)}(?![\\w-])`);
      const users = files.filter((f) => !f.rel.endsWith(".css") && useRe.test(f.text));
      rows.push({ token, defs: defs.length, users });
    }
    /* Sắp theo độ dùng chung giảm dần: thứ nguy hiểm nhất phải nằm dòng đầu. */
    rows.sort((a, b) => b.users.length - a.users.length);
    rows = rows.slice(0, 12);
  }

  /* ── 3. Báo cáo ────────────────────────────────────────────────────────── */

  const L = [`── LIVING ARCHITECTURE GUARD · ${rel} ──`];

  if (docMatches.length) {
    L.push("Tài liệu sống tham chiếu file này:");
    for (const dm of docMatches) {
      L.push(`  [${dm.label}]`);
      for (const h of dm.hits) L.push(`    ${h}`);
    }
  } else {
    L.push("Lưu ý: dùng Graphify (`graphify-out/graph.json`) và `docs/architecture/overview.md` + `docs/frontend/design-system.md` để xác minh sở hữu trước khi sửa.");
  }
  if (hasGraphify) {
    L.push("Graphify index sẵn sàng tại `graphify-out/graph.json` (`graphify explain` / `graphify query`).");
  }

  const shared = rows.filter((r) => r.users.length > 1);
  if (rows.length) {
    L.push(`Bán kính ảnh hưởng (quét ${scanned} file dưới frontend/src):`);
    for (const r of rows) {
      const names = r.users.map((u) => u.rel.slice(u.rel.lastIndexOf("/") + 1));
      const shown = names.slice(0, 4).join(", ") + (names.length > 4 ? `, +${names.length - 4}` : "");
      const flag = r.users.length > 1 ? "  ⚠ DÙNG CHUNG" : "";
      L.push(`  .${r.token} → ${r.users.length} module dùng${names.length ? ` (${shown})` : ""} · ${r.defs} file CSS định nghĩa${flag}`);
    }
  }

  if (shared.length) {
    L.push(`⚠ ${shared.length} lớp DÙNG CHUNG bởi nhiều module: nêu rõ bán kính ảnh hưởng TRƯỚC khi sửa,`);
    L.push("  và sau khi sửa chạy `npx vitest related <file>`, `npm run build` và cổng kiểm chứng liên quan.");
  }

  return L.join("\n");
}

let context = null;
try { context = main(); } catch (e) {
  /* Guard hỏng thì nói ra, KHÔNG im lặng và KHÔNG chặn. */
  context = `── LIVING ARCHITECTURE GUARD LỖI ── ${String(e?.message ?? e)}\nTra docs/architecture/overview.md và docs/frontend/design-system.md trước khi sửa.`;
}

if (context) {
  process.stdout.write(JSON.stringify({
    hookSpecificOutput: { hookEventName: "PreToolUse", additionalContext: context },
  }));
}
