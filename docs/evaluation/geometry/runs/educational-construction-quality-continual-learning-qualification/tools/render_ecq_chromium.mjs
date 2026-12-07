// Zero-port Headless Chromium Renderer for ECQCLQ (Before Baseline & Per-Step Visual Acceptance)
import fs from "node:fs";
import path from "node:path";
import crypto from "node:crypto";
import zlib from "node:zlib";
import { createRequire } from "node:module";
import { fileURLToPath } from "node:url";

const TOOLS_DIR = path.dirname(fileURLToPath(import.meta.url));
const ECQ_DIR = path.resolve(TOOLS_DIR, "..");
const WT01_DIR = path.resolve(ECQ_DIR, "../../../../..");
const MAIN_ROOT = path.resolve(WT01_DIR, "../../..");
const MAIN_FRONTEND_PKG = path.join(MAIN_ROOT, "frontend", "package.json");
const MAIN_DIST_DIR = path.join(MAIN_ROOT, "frontend", "dist");
const ECQ_WORK = process.env.AXO_ECQ_WORK_ROOT || path.resolve(MAIN_ROOT, "..", "..", "axo-storage", "research", "SS2", "ecq-working");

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
  ".webp": "image/webp",
  ".jpg": "image/jpeg",
  ".woff": "font/woff",
  ".woff2": "font/woff2",
  ".ttf": "font/ttf",
};

function parseArgs() {
  const args = process.argv.slice(2);
  let mode = "acceptance";
  for (let i = 0; i < args.length; i++) {
    if (args[i] === "--mode" && args[i + 1]) mode = args[++i];
  }
  return { mode };
}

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
    return { valid_png: true, width, height, byte_len: pngBuffer.length, non_blank: pngBuffer.length > 5000, unique_rgb_samples: -1 };
  }
  const raw = zlib.inflateSync(Buffer.concat(idatChunks));
  const stride = width * bpp;
  const recon = Buffer.alloc(height * stride);
  const paeth = (a, b, c) => {
    const p = a + b - c;
    const pa = Math.abs(p - a), pb = Math.abs(p - b), pc = Math.abs(p - c);
    return pa <= pb && pa <= pc ? a : pb <= pc ? b : c;
  };
  for (let y = 0; y < height; y++) {
    const inOff = y * (stride + 1);
    const f = raw[inOff];
    const outOff = y * stride;
    for (let x = 0; x < stride; x++) {
      const val = raw[inOff + 1 + x];
      const left = x >= bpp ? recon[outOff + x - bpp] : 0;
      const up = y > 0 ? recon[outOff - stride + x] : 0;
      const upLeft = x >= bpp && y > 0 ? recon[outOff - stride + x - bpp] : 0;
      let res = val;
      if (f === 1) res = (val + left) & 0xff;
      else if (f === 2) res = (val + up) & 0xff;
      else if (f === 3) res = (val + ((left + up) >> 1)) & 0xff;
      else if (f === 4) res = (val + paeth(left, up, upLeft)) & 0xff;
      recon[outOff + x] = res;
    }
  }
  const seen = new Set();
  const yStep = Math.max(1, Math.floor(height / 20));
  const xStep = Math.max(1, Math.floor(width / 28));
  let minLum = 255, maxLum = 0;
  for (let y = 0; y < height; y += yStep) {
    for (let x = 0; x < width; x += xStep) {
      const idx = y * stride + x * bpp;
      const r = recon[idx], g = recon[idx + 1], b = recon[idx + 2];
      seen.add((r << 16) | (g << 8) | b);
      const lum = Math.round(0.299 * r + 0.587 * g + 0.114 * b);
      if (lum < minLum) minLum = lum;
      if (lum > maxLum) maxLum = lum;
    }
  }
  return {
    valid_png: true,
    width,
    height,
    byte_len: pngBuffer.length,
    unique_rgb_samples: seen.size,
    lum_range: maxLum - minLum,
    non_blank: seen.size >= 8 && maxLum - minLum >= 12,
  };
}

function resolveDistFile(pathname) {
  let rel = decodeURIComponent(pathname || "/").replace(/^\/+/, "");
  if (!rel || rel === "app") rel = "index.html";
  const normalized = path.normalize(path.join(MAIN_DIST_DIR, rel));
  if (!normalized.startsWith(path.normalize(MAIN_DIST_DIR))) return null;
  if (fs.existsSync(normalized) && fs.statSync(normalized).isFile()) return normalized;
  if (!rel.startsWith("assets/") && !rel.startsWith("fonts/")) return path.join(MAIN_DIST_DIR, "index.html");
  return null;
}

function checkDomSafety(visibleText, problemStatement, targetTokens) {
  const lowerVis = visibleText.toLowerCase();
  const leaks = [];
  for (const lbl of ["kết quả cuối cùng:", "đáp số:", "final_answer", "answer_exact"]) {
    if (lowerVis.includes(lbl)) leaks.push(`explicit:${lbl}`);
  }
  const probLower = (problemStatement || "").toLowerCase();
  for (const tok of targetTokens || []) {
    const s = String(tok || "").trim();
    if (s.length < 3 && /^[0-9/.\-]+$/.test(s)) continue;
    if (probLower.includes(s.toLowerCase())) continue;
    if ((s.includes("sqrt(") || s.includes("\\sqrt") || s.includes("/")) && visibleText.includes(s)) {
      leaks.push(`expr:${s}`);
    }
  }
  const machineMatches = visibleText.match(/\b(?:circ_sec|csolid_main|solid_main|sph_main|csec_\d+|S_ax|T_ax)\b/g) || [];
  return { dom_answer_leaks: leaks, dom_machine_id_leaks: Array.from(new Set(machineMatches)) };
}

function sha256File(fp) {
  return crypto.createHash("sha256").update(fs.readFileSync(fp)).digest("hex");
}

async function run() {
  const { mode } = parseArgs();
  const isBefore = mode === "before";
  const inPath = isBefore ? path.join(ECQ_WORK, "before_envelopes.json") : path.join(ECQ_WORK, "after_envelopes.json");
  const shotsRoot = isBefore ? path.join(ECQ_WORK, "before_screenshots") : path.join(ECQ_DIR, "screenshots");
  const outJson = isBefore ? path.join(ECQ_WORK, "before_chromium_report.json") : path.join(ECQ_WORK, "after_chromium_report.json");
  fs.mkdirSync(shotsRoot, { recursive: true });

  const inputDoc = JSON.parse(fs.readFileSync(inPath, "utf-8"));
  const envelopes = inputDoc.preview_envelopes || [];

  const execPath = chromeExecutablePath();
  const browser = await chromium.launch({
    executablePath: execPath,
    headless: true,
    args: ["--use-gl=angle", "--use-angle=swiftshader", "--enable-webgl", "--ignore-gpu-blocklist", "--no-sandbox"],
  });

  let activeEnvelope = null;
  const caseResults = [];
  const manifestEntries = [];

  try {
    const context = await browser.newContext({
      viewport: { width: 1120, height: 700 },
      deviceScaleFactor: 1,
      ignoreHTTPSErrors: true,
    });
    await context.route("https://ecq-preview.invalid/**", async (route) => {
      const req = route.request();
      const pathname = new URL(req.url()).pathname;
      if (pathname.startsWith("/api/")) {
        if (pathname === "/api/health") {
          return route.fulfill({ status: 200, contentType: "application/json", body: JSON.stringify({ ok: true, status: "ok" }) });
        }
        if (pathname === "/api/auth/me") {
          return route.fulfill({
            status: 200,
            contentType: "application/json",
            body: JSON.stringify({
              user: { id: 101, email: "student-ecq@algosim.test", displayName: "HS ECQ", role: "student", mustChangePassword: false, status: "verified", emailVerified: true },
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
      const meta = env.ecq_meta || env.svaf_meta || {};
      const caseId = String(meta.case_id || `case_${idx + 1}`);
      activeEnvelope = env;

      const consoleErrors = [];
      const pageErrors = [];
      const onConsole = (m) => { if (m.type() === "error") consoleErrors.push(m.text()); };
      const onPageError = (e) => pageErrors.push(String(e));
      page.on("console", onConsole);
      page.on("pageerror", onPageError);

      const caseShots = [];
      let rec = {
        case_id: caseId,
        family_bucket: meta.family_bucket || "",
        is_reference_sample: Boolean(meta.is_reference_sample),
        webgl_ready: false,
        canvas_non_blank_final: false,
        step_count_dom: 0,
        steps_captured: 0,
        per_step_hashes_distinct_from_step0: null,
        student_pencil_hidden: false,
        multiplan_switch_ok: null,
        dom_answer_leaks: [],
        dom_machine_id_leaks: [],
        console_error_count: 0,
        page_error_count: 0,
        screenshots: caseShots,
        error: null,
      };

      try {
        await page.goto("https://ecq-preview.invalid/app", { waitUntil: "domcontentloaded", timeout: 25000 });
        const ta = page.locator('textarea[aria-label="Đề bài hình học không gian"]');
        await ta.waitFor({ state: "visible", timeout: 15000 });
        await ta.fill(env.problem_statement || env.title || "Bài toán hình học không gian");
        await page.locator("#btn-composer-send").click();
        await page.waitForSelector('.geo3d[data-webgl-phase="healthy"] .geo3d-canvas canvas, .axo-viewer-recovery-title', { timeout: 25000 });

        const recoveryCount = await page.locator(".axo-viewer-recovery-title").count();
        if (recoveryCount > 0) {
          rec.error = `viewer_recovery:${await page.locator(".axo-viewer-recovery-title").first().innerText()}`;
        } else {
          await page.waitForTimeout(300);
          rec.webgl_ready = (await page.locator(".geo3d").first().getAttribute("data-webgl-phase")) === "healthy";
          const canvasLoc = page.locator(".geo3d-canvas canvas").first();
          const stepRows = page.locator("#dock-steps-ul .step-row");
          rec.step_count_dom = await stepRows.count();
          rec.student_pencil_hidden = (await page.locator(".step-edit-pencil-btn").count()) === 0;

          const caseDir = isBefore ? shotsRoot : path.join(shotsRoot, caseId);
          fs.mkdirSync(caseDir, { recursive: true });

          const indicesToCapture = [];
          if (isBefore) {
            indicesToCapture.push(0);
            if (rec.step_count_dom > 1) indicesToCapture.push(rec.step_count_dom - 1);
          } else {
            for (let s = 0; s < rec.step_count_dom; s++) indicesToCapture.push(s);
          }

          const stepCanvasHashes = [];
          for (const s of indicesToCapture) {
            await stepRows.nth(s).click();
            await page.waitForTimeout(180);
            const stText = (await stepRows.nth(s).innerText()).replace(/\s+/g, " ").trim();
            const cBuf = await canvasLoc.screenshot({ type: "png" });
            const cHash = crypto.createHash("sha256").update(cBuf).digest("hex").slice(0, 16);
            stepCanvasHashes.push(cHash);

            const fname = isBefore
              ? `${caseId}_before_${s === 0 ? "step00" : "final"}.png`
              : `step_${String(s).padStart(2, "0")}.png`;
            const fpath = path.join(caseDir, fname);
            await page.screenshot({ path: fpath, type: "png", fullPage: false });
            const rel = isBefore ? `before_screenshots/${fname}` : `screenshots/${caseId}/${fname}`;
            const sha = sha256File(fpath);
            const sz = fs.statSync(fpath).size;
            const entry = {
              case_id: caseId,
              family_bucket: meta.family_bucket || "",
              is_reference_sample: Boolean(meta.is_reference_sample),
              step_index: s,
              step_label: stText.slice(0, 140),
              file: rel,
              sha256: sha,
              bytes: sz,
              canvas_hash16: cHash,
            };
            caseShots.push(entry);
            manifestEntries.push(entry);
            if (s === rec.step_count_dom - 1) {
              const pCheck = analyzePngNonBlank(cBuf);
              rec.canvas_non_blank_final = Boolean(pCheck.non_blank);
              rec.canvas_stats_final = pCheck;
            }
          }
          rec.steps_captured = caseShots.length;
          if (stepCanvasHashes.length >= 2) {
            rec.per_step_hashes_distinct_from_step0 = stepCanvasHashes.some((h) => h !== stepCanvasHashes[0]);
          }

          if (!isBefore && (env.alternative_plans || []).length >= 2) {
            const opt1 = page.locator('[data-testid="plan-option-1"]');
            if ((await opt1.count()) > 0) {
              await opt1.click();
              await page.waitForTimeout(220);
              rec.multiplan_switch_ok = (await page.locator("#dock-steps-ul .step-row").count()) > 0;
              await page.locator('[data-testid="plan-option-0"]').click();
              await page.waitForTimeout(180);
            }
          }

          const wsText = await page.locator(".axo-workspace-v62").innerText();
          const dchk = checkDomSafety(wsText, env.problem_statement || "", meta.forbidden_target_tokens || []);
          rec.dom_answer_leaks = dchk.dom_answer_leaks;
          rec.dom_machine_id_leaks = dchk.dom_machine_id_leaks;
        }
      } catch (err) {
        rec.error = String(err && err.stack ? err.stack : err).slice(0, 500);
      } finally {
        page.off("console", onConsole);
        page.off("pageerror", onPageError);
      }
      rec.console_error_count = consoleErrors.length;
      rec.page_error_count = pageErrors.length;
      caseResults.push(rec);
    }

    await context.close();
  } finally {
    await browser.close();
  }

  const report = {
    schema_version: isBefore ? "ecq-before-chromium/1" : "ecq-after-chromium/1",
    generated_at_utc: new Date().toISOString(),
    zero_ports_opened: true,
    cases_count: caseResults.length,
    total_screenshots: manifestEntries.length,
    webgl_ready_count: caseResults.filter((r) => r.webgl_ready).length,
    canvas_non_blank_count: caseResults.filter((r) => r.canvas_non_blank_final).length,
    zero_console_errors: caseResults.every((r) => r.console_error_count === 0),
    zero_page_errors: caseResults.every((r) => r.page_error_count === 0),
    cases: caseResults,
    manifest_entries: manifestEntries,
  };
  fs.writeFileSync(outJson, JSON.stringify(report, null, 2) + "\n", "utf-8");
  console.log(`ECQ_CHROMIUM_${mode.toUpperCase()}_DONE cases=${report.cases_count} shots=${report.total_screenshots} webgl_ok=${report.webgl_ready_count}/${report.cases_count}`);
  if (report.webgl_ready_count !== report.cases_count) process.exit(1);
}

run().catch((err) => {
  console.error(err);
  process.exit(1);
});
