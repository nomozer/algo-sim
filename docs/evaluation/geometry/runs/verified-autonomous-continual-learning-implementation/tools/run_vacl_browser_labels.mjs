// VACL Workstream I6: Zero-port Headless Chromium Visual Label Verification against real Axo Frontend dist.
import fs from "node:fs";
import path from "node:path";
import zlib from "node:zlib";
import { createRequire } from "node:module";
import { fileURLToPath } from "node:url";

const TOOLS_DIR = path.dirname(fileURLToPath(import.meta.url));
const VACL_DIR = path.resolve(TOOLS_DIR, "..");
const WT01_DIR = path.resolve(VACL_DIR, "../../../../..");
const MAIN_ROOT = path.resolve(WT01_DIR, "../../..");
const MAIN_FRONTEND_PKG = path.join(MAIN_ROOT, "frontend", "package.json");
const MAIN_DIST_DIR = path.join(MAIN_ROOT, "frontend", "dist");
const VACL_WORK = process.env.AXO_VACL_WORK_ROOT || path.resolve(MAIN_ROOT, "..", "..", "axo-storage", "research", "SS2", "vacl-working");
const ENVELOPES_PATH = path.join(VACL_WORK, "visual_envelopes.json");
const PY_RECEIPT_PATH = path.join(VACL_WORK, "visual_python_receipt.json");
const SCREENSHOTS_DIR = path.join(VACL_DIR, "screenshots");
const OUT_REPORT_PATH = path.join(VACL_DIR, "raw", "visual_label_verification.json");

const require = createRequire(MAIN_FRONTEND_PKG);
const { chromium } = require("playwright");

const MIME_TYPES = {
  ".html": "text/html; charset=utf-8",
  ".js": "application/javascript; charset=utf-8",
  ".mjs": "application/javascript; charset=utf-8",
  ".css": "text/css; charset=utf-8",
  ".json": "application/json; charset=utf-8",
  ".svg": "image/svg+xml",
  ".png": "image/png",
  ".jpg": "image/jpeg",
  ".jpeg": "image/jpeg",
  ".woff": "font/woff",
  ".woff2": "font/woff2",
  ".ttf": "font/ttf",
  ".ico": "image/x-icon",
};

function chromeExecutablePath() {
  const localAppData = process.env.LOCALAPPDATA || "";
  const fullChrome = path.join(localAppData, "ms-playwright", "chromium-1234", "chrome-win64", "chrome.exe");
  if (fs.existsSync(fullChrome)) return fullChrome;
  const headlessChrome = path.join(
    localAppData,
    "ms-playwright",
    "chromium_headless_shell-1234",
    "chrome-headless-shell-win64",
    "chrome-headless-shell.exe",
  );
  if (fs.existsSync(headlessChrome)) return headlessChrome;
  return undefined;
}

function analyzePngNonBlank(pngBuffer) {
  const sig = "89504e470d0a1a0a";
  if (pngBuffer.subarray(0, 8).toString("hex") !== sig) {
    return { valid_png: false, byte_len: pngBuffer.length, non_blank: false, unique_rgb_samples: 0 };
  }
  let pos = 8, width = 0, height = 0, bitDepth = 8, colorType = 6;
  const idatChunks = [];
  while (pos + 8 <= pngBuffer.length) {
    const len = pngBuffer.readUInt32BE(pos);
    const typ = pngBuffer.subarray(pos + 4, pos + 8).toString("ascii");
    const data = pngBuffer.subarray(pos + 8, pos + 8 + len);
    if (typ === "IHDR") {
      width = data.readUInt32BE(0);
      height = data.readUInt32BE(4);
      bitDepth = data[8];
      colorType = data[9];
    } else if (typ === "IDAT") {
      idatChunks.push(data);
    } else if (typ === "IEND") {
      break;
    }
    pos += 12 + len;
  }
  const bpp = colorType === 6 ? 4 : colorType === 2 ? 3 : 4;
  if (!width || !height || bitDepth !== 8 || (colorType !== 2 && colorType !== 6)) {
    return { valid_png: true, width, height, byte_len: pngBuffer.length, non_blank: pngBuffer.length > 6000, unique_rgb_samples: -1 };
  }
  const raw = zlib.inflateSync(Buffer.concat(idatChunks));
  const stride = width * bpp;
  const recon = Buffer.alloc(height * stride);
  const paeth = (a, b, c) => {
    const p = a + b - c;
    const pa = Math.abs(p - a), pb = Math.abs(p - b), pc = Math.abs(p - c);
    return pa <= pb && pa <= pc ? a : pb <= pc ? b : c;
  };
  let ptr = 0;
  for (let y = 0; y < height; y++) {
    const f = raw[ptr++];
    const rowOff = y * stride, prevOff = (y - 1) * stride;
    for (let x = 0; x < stride; x++) {
      const v = raw[ptr++], left = x >= bpp ? recon[rowOff + x - bpp] : 0;
      const up = y > 0 ? recon[prevOff + x] : 0;
      const ul = y > 0 && x >= bpp ? recon[prevOff + x - bpp] : 0;
      let val = v;
      if (f === 1) val = (v + left) & 0xff;
      else if (f === 2) val = (v + up) & 0xff;
      else if (f === 3) val = (v + ((left + up) >> 1)) & 0xff;
      else if (f === 4) val = (v + paeth(left, up, ul)) & 0xff;
      recon[rowOff + x] = val;
    }
  }
  const seen = new Set();
  for (let y = 0; y < height; y += 8) {
    for (let x = 0; x < width; x += 8) {
      const off = y * stride + x * bpp;
      seen.add((recon[off] << 16) | (recon[off + 1] << 8) | recon[off + 2]);
      if (seen.size >= 64) break;
    }
    if (seen.size >= 64) break;
  }
  return { valid_png: true, width, height, byte_len: pngBuffer.length, non_blank: seen.size >= 8, unique_rgb_samples: seen.size };
}

function resolveDistFile(pathname) {
  let rel = decodeURIComponent(pathname || "/").replace(/^\/+/, "");
  if (!rel || rel === "app") rel = "index.html";
  const candidate = path.normalize(path.join(MAIN_DIST_DIR, rel));
  if (!candidate.startsWith(path.normalize(MAIN_DIST_DIR))) return null;
  if (fs.existsSync(candidate) && fs.statSync(candidate).isFile()) return candidate;
  if (!rel.startsWith("assets/") && !rel.startsWith("fonts/")) return path.join(MAIN_DIST_DIR, "index.html");
  return null;
}

async function run() {
  fs.mkdirSync(SCREENSHOTS_DIR, { recursive: true });
  fs.mkdirSync(path.dirname(OUT_REPORT_PATH), { recursive: true });

  const pyReceipt = JSON.parse(fs.readFileSync(PY_RECEIPT_PATH, "utf-8"));
  const envDoc = JSON.parse(fs.readFileSync(ENVELOPES_PATH, "utf-8"));
  const envelopes = envDoc.preview_envelopes || [];

  const execPath = chromeExecutablePath();
  const browser = await chromium.launch({
    executablePath: execPath,
    headless: true,
    args: ["--use-gl=angle", "--use-angle=swiftshader", "--enable-webgl", "--ignore-gpu-blocklist", "--no-sandbox"],
  });

  let activeEnvelope = null;
  const browserResults = [];
  const forbiddenLabelRegex = /\b(S_ax|Op|csec_1|pl_P)\b/;

  try {
    const context = await browser.newContext({ viewport: { width: 1280, height: 800 }, deviceScaleFactor: 1, ignoreHTTPSErrors: true });
    await context.route("https://vacl-preview.invalid/**", async (route) => {
      const req = route.request();
      const pathname = new URL(req.url()).pathname;
      if (pathname.startsWith("/api/")) {
        if (pathname === "/api/health") return route.fulfill({ status: 200, contentType: "application/json", body: JSON.stringify({ ok: true, status: "ok" }) });
        if (pathname === "/api/auth/me") {
          return route.fulfill({
            status: 200,
            contentType: "application/json",
            body: JSON.stringify({
              user: { id: 102, email: "student-vacl@algosim.test", displayName: "HS VACL", role: "student", mustChangePassword: false, status: "verified", emailVerified: true },
              entitlement: { canRunSimulation: true, canPersistHistory: true, canEditConstructionSteps: false, trialsLeft: null },
            }),
          });
        }
        if (pathname === "/api/analyze" && req.method() === "POST") {
          return route.fulfill({ status: 200, contentType: "application/json", body: JSON.stringify(activeEnvelope) });
        }
        return route.fulfill({ status: 200, contentType: "application/json", body: JSON.stringify({ items: [], ok: true }) });
      }
      const fp = resolveDistFile(pathname);
      if (!fp) return route.fulfill({ status: 404, body: "Not found" });
      return route.fulfill({ status: 200, contentType: MIME_TYPES[path.extname(fp).toLowerCase()] || "application/octet-stream", body: fs.readFileSync(fp) });
    });

    const page = await context.newPage();
    for (let idx = 0; idx < envelopes.length; idx++) {
      const env = envelopes[idx];
      const caseId = env.svaf_meta?.case_id || `case_${idx + 1}`;
      activeEnvelope = env;
      const consoleErrors = [];
      const pageErrors = [];
      const onC = (m) => { if (m.type() === "error") consoleErrors.push(m.text()); };
      const onP = (e) => pageErrors.push(String(e));
      page.on("console", onC);
      page.on("pageerror", onP);

      const rec = { case_id: caseId, webgl_ready: false, canvas_non_blank: false, step_count: 0, dom_forbidden_label_hits: [], student_pencil_hidden: false, screenshot_relpath: null, console_error_count: 0, page_error_count: 0, passed: false };
      try {
        await page.goto("https://vacl-preview.invalid/app", { waitUntil: "domcontentloaded", timeout: 25000 });
        const ta = page.locator('textarea[aria-label="Đề bài hình học không gian"]');
        await ta.waitFor({ state: "visible", timeout: 15000 });
        await ta.fill(env.problem_statement || env.title || "Bài toán");
        await page.locator("#btn-composer-send").click();
        await page.waitForSelector('.geo3d[data-webgl-phase="healthy"] .geo3d-canvas canvas', { timeout: 20000 });
        await page.waitForTimeout(350);

        rec.webgl_ready = (await page.locator(".geo3d").first().getAttribute("data-webgl-phase")) === "healthy";
        const canvasLoc = page.locator(".geo3d-canvas canvas").first();
        const pngStats = analyzePngNonBlank(await canvasLoc.screenshot({ type: "png" }));
        rec.canvas_non_blank = Boolean(pngStats.non_blank);
        rec.step_count = await page.locator("#dock-steps-ul .step-row").count();
        rec.student_pencil_hidden = (await page.locator(".step-edit-pencil-btn").count()) === 0;

        const wsText = await page.locator(".axo-workspace-v62").innerText();
        const match = wsText.match(forbiddenLabelRegex);
        if (match) rec.dom_forbidden_label_hits = Array.from(new Set(match));

        const fname = `vacl_fix_${String(idx + 1).padStart(2, "0")}_${caseId}.png`;
        const fpath = path.join(SCREENSHOTS_DIR, fname);
        await page.screenshot({ path: fpath, type: "png", fullPage: false });
        rec.screenshot_relpath = `screenshots/${fname}`;
        rec.screenshot_bytes = fs.statSync(fpath).size;
      } finally {
        page.off("console", onC);
        page.off("pageerror", onP);
      }
      rec.console_error_count = consoleErrors.length;
      rec.page_error_count = pageErrors.length;
      rec.passed = Boolean(
        rec.webgl_ready &&
        rec.canvas_non_blank &&
        rec.step_count > 0 &&
        rec.student_pencil_hidden &&
        rec.dom_forbidden_label_hits.length === 0 &&
        rec.console_error_count === 0 &&
        rec.page_error_count === 0
      );
      browserResults.push(rec);
    }
    await context.close();
  } finally {
    await browser.close();
  }

  const allBrowserOk = browserResults.length === envelopes.length && browserResults.every((r) => r.passed);
  const outDoc = {
    schema_version: "vacl-visual-label-verification/1",
    generated_at_utc: new Date().toISOString(),
    zero_ports_opened: true,
    python_verification: pyReceipt,
    browser_verification: {
      cases_rendered: browserResults.length,
      all_passed: allBrowserOk,
      cases: browserResults,
    },
    all_visual_label_fixes_verified: Boolean(pyReceipt.all_python_label_checks_passed && allBrowserOk),
  };
  fs.writeFileSync(OUT_REPORT_PATH, JSON.stringify(outDoc, null, 2) + "\n", "utf-8");
  console.log(`VACL_VISUAL_BROWSER_OK=${outDoc.all_visual_label_fixes_verified} rendered=${browserResults.length}`);
  if (!outDoc.all_visual_label_fixes_verified) process.exit(1);
}

run().catch((e) => { console.error(e); process.exit(1); });
