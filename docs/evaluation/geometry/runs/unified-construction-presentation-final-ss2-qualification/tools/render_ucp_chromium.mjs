// Zero-port Headless Chromium Acceptance & Curated Visual Proof Suite for UCPFSQ.
import { spawn } from "node:child_process";
import crypto from "node:crypto";
import fs from "node:fs";
import { createRequire } from "node:module";
import path from "node:path";
import readline from "node:readline";
import { fileURLToPath } from "node:url";
import zlib from "node:zlib";

const TOOLS_DIR = path.dirname(fileURLToPath(import.meta.url));
const UCP_DIR = path.resolve(TOOLS_DIR, "..");
const WT01_DIR = path.resolve(UCP_DIR, "../../../../..");
const MAIN_ROOT = path.resolve(WT01_DIR, "../../..");
const MAIN_FRONTEND_PKG = path.join(MAIN_ROOT, "frontend", "package.json");
const WT01_DIST_DIR = path.join(WT01_DIR, "frontend", "dist");
const PYTHON_EXE = path.join(MAIN_ROOT, "backend", ".venv", "Scripts", "python.exe");
const WORKER_PY = path.join(TOOLS_DIR, "ucp_asgi_step_edit_worker.py");
const UCP_WORK = process.env.AXO_UCP_WORK_ROOT || path.resolve(MAIN_ROOT, "..", "..", "axo-storage", "research", "SS2", "ucp-working");

if (!fs.existsSync(path.join(WT01_DIST_DIR, "index.html"))) {
  throw new Error(`Missing fresh WT-01 frontend dist at ${WT01_DIST_DIR}`);
}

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
  ".ico": "image/x-icon",
};

const BOILERPLATE_PAT = /(?:bước dựng kế thừa trực tiếp|các đỉnh và yếu tố xác định đối tượng đã có đủ|các đối tượng tham gia phép tính đã xác định chính xác|hệ quy chiếu|chứng chỉ đại số|trạng thái hình học hợp lệ của bước liền trước|Mặt phẳng được xác định duy nhất từ các điểm không thẳng hàng và quan hệ hình học đã kiểm tra)/i;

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
  return fs.existsSync(headlessChrome) ? headlessChrome : undefined;
}

function decodePngRgb(pngBuffer) {
  const sig = "89504e470d0a1a0a";
  if (pngBuffer.subarray(0, 8).toString("hex") !== sig) return null;
  let pos = 8;
  let width = 0;
  let height = 0;
  let bitDepth = 8;
  let colorType = 6;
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
  if (!width || !height || bitDepth !== 8 || (colorType !== 2 && colorType !== 6)) return null;
  const raw = zlib.inflateSync(Buffer.concat(idatChunks));
  const stride = width * bpp;
  const recon = Buffer.alloc(height * stride);
  const paeth = (a, b, c) => {
    const p = a + b - c;
    const pa = Math.abs(p - a);
    const pb = Math.abs(p - b);
    const pc = Math.abs(p - c);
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
  return { width, height, bpp, stride, recon };
}

function analyzePngNonBlank(pngBuffer) {
  const dec = decodePngRgb(pngBuffer);
  if (!dec) {
    return { valid_png: false, byte_len: pngBuffer.length, non_blank: false, unique_rgb_samples: 0 };
  }
  const { width, height, bpp, stride, recon } = dec;
  const seen = new Set();
  const yStep = Math.max(1, Math.floor(height / 20));
  const xStep = Math.max(1, Math.floor(width / 28));
  let minLum = 255;
  let maxLum = 0;
  for (let y = 0; y < height; y += yStep) {
    for (let x = 0; x < width; x += xStep) {
      const idx = y * stride + x * bpp;
      const r = recon[idx];
      const g = recon[idx + 1];
      const b = recon[idx + 2];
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

function comparePngMeanAbsDiff(bufA, bufB) {
  const decA = decodePngRgb(bufA);
  const decB = decodePngRgb(bufB);
  if (!decA || !decB || decA.width !== decB.width || decA.height !== decB.height) return 1.0;
  let totalDiff = 0;
  let nSamples = 0;
  const stepY = Math.max(1, Math.floor(decA.height / 80));
  const stepX = Math.max(1, Math.floor(decA.width / 80));
  for (let y = 0; y < decA.height; y += stepY) {
    for (let x = 0; x < decA.width; x += stepX) {
      const iA = y * decA.stride + x * decA.bpp;
      const iB = y * decB.stride + x * decB.bpp;
      totalDiff +=
        Math.abs(decA.recon[iA] - decB.recon[iB]) +
        Math.abs(decA.recon[iA + 1] - decB.recon[iB + 1]) +
        Math.abs(decA.recon[iA + 2] - decB.recon[iB + 2]);
      nSamples += 3 * 255;
    }
  }
  return Number((totalDiff / Math.max(1, nSamples)).toFixed(6));
}

function resolveDistFile(pathname) {
  let rel = decodeURIComponent(pathname || "/").replace(/^\/+/, "");
  if (!rel || rel === "app") rel = "index.html";
  const normalized = path.normalize(path.join(WT01_DIST_DIR, rel));
  if (!normalized.startsWith(path.normalize(WT01_DIST_DIR))) return null;
  if (fs.existsSync(normalized) && fs.statSync(normalized).isFile()) return normalized;
  if (!rel.startsWith("assets/") && !rel.startsWith("fonts/")) return path.join(WT01_DIST_DIR, "index.html");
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
  const machineMatches = visibleText.match(/\b(?:circ_sec|csolid_main|solid_main|sph_main|csec_\d+|S_ax|T_ax|mp_target|seg_circ_radius_\w+|seg_sph_dist_\w+)\b/g) || [];
  return {
    dom_answer_leaks: leaks,
    dom_machine_id_leaks: Array.from(new Set(machineMatches)),
    has_boilerplate: BOILERPLATE_PAT.test(visibleText),
  };
}

function sha256File(fp) {
  return crypto.createHash("sha256").update(fs.readFileSync(fp)).digest("hex");
}

function sha256Buf16(buf) {
  return crypto.createHash("sha256").update(buf).digest("hex").slice(0, 16);
}

class AsgiWorkerClient {
  constructor() {
    this.proc = spawn(PYTHON_EXE, [WORKER_PY], {
      env: {
        ...process.env,
        ALLOW_LIVE_AI: "0",
        ALGOSIM_DISABLE_DOTENV: "1",
        GEMINI_API_KEY: "",
        PYTHONDONTWRITEBYTECODE: "1",
      },
      stdio: ["pipe", "pipe", "pipe"],
    });
    this.rl = readline.createInterface({ input: this.proc.stdout });
    this.pending = new Map();
    this.nextId = 1;
    this.readyPromise = new Promise((resolve, reject) => {
      this._resolveReady = resolve;
      this._rejectReady = reject;
    });
    let stderrBuf = "";
    this.proc.stderr.on("data", (d) => {
      stderrBuf += d.toString();
    });
    this.proc.on("exit", (code) => {
      if (this._rejectReady) this._rejectReady(new Error(`Worker exited early (${code}): ${stderrBuf}`));
      for (const [, p] of this.pending) p.reject(new Error(`Worker exited (${code}): ${stderrBuf}`));
      this.pending.clear();
    });
    this.rl.on("line", (line) => {
      if (!line.trim()) return;
      const msg = JSON.parse(line);
      if (msg.ready) {
        const r = this._resolveReady;
        this._resolveReady = null;
        this._rejectReady = null;
        if (r) r();
        return;
      }
      const entry = this.pending.get(msg.id);
      if (entry) {
        this.pending.delete(msg.id);
        entry.resolve(msg);
      }
    });
  }
  async waitReady() {
    return this.readyPromise;
  }
  request(method, urlPath, body = null, headers = {}) {
    const id = this.nextId++;
    return new Promise((resolve, reject) => {
      this.pending.set(id, { resolve, reject });
      this.proc.stdin.write(JSON.stringify({ id, method, path: urlPath, body, headers }) + "\n");
    });
  }
  async close() {
    try {
      this.proc.stdin.write(JSON.stringify({ cmd: "quit" }) + "\n");
    } catch {}
    await new Promise((r) => setTimeout(r, 250));
    if (!this.proc.killed) this.proc.kill();
  }
}

async function openEnvelope(page, setActiveFn, env) {
  setActiveFn(env);
  await page.goto("https://ucp-preview.invalid/app", { waitUntil: "domcontentloaded", timeout: 25000 });
  const ta = page.locator('textarea[aria-label="Đề bài hình học không gian"]');
  await ta.waitFor({ state: "visible", timeout: 15000 });
  await ta.fill(env.problem_statement || env.title || "Bài toán hình học không gian");
  await page.locator("#btn-composer-send").click();
  await page.waitForSelector('.geo3d[data-webgl-phase="healthy"] .geo3d-canvas canvas, .axo-viewer-recovery-title', { timeout: 25000 });
}

async function run() {
  const inPath = path.join(UCP_WORK, "ucp_envelopes.json");
  const workAllDir = path.join(UCP_WORK, "screenshots", "all");
  const proofDir = path.join(UCP_DIR, "screenshots");
  const outJson = path.join(UCP_WORK, "ucp_chromium_report.json");
  fs.mkdirSync(workAllDir, { recursive: true });
  fs.mkdirSync(proofDir, { recursive: true });

  const inDoc = JSON.parse(fs.readFileSync(inPath, "utf-8"));
  const genEnvs = inDoc.generated_envelopes || [];
  const sampleEnvs = inDoc.sample_envelopes || [];
  const allEnvs = [...genEnvs, ...sampleEnvs];
  const envById = new Map(allEnvs.map((e) => [String(e.ucp_meta?.case_id), e]));

  const browser = await chromium.launch({
    executablePath: chromeExecutablePath(),
    headless: true,
    args: ["--use-gl=angle", "--use-angle=swiftshader", "--enable-webgl", "--ignore-gpu-blocklist", "--no-sandbox"],
  });

  let activeEnvelope = null;
  let authRole = "student";
  let workerClient = null;
  const savedHistoryById = new Map();
  const caseResults = [];
  const curatedProofs = [];
  const proofChecks = {};

  function recordCurated(filePath, tag, caseId, note, stepIndex = null) {
    const rel = path.relative(UCP_DIR, filePath).replace(/\\/g, "/");
    curatedProofs.push({
      tag,
      case_id: caseId,
      step_index: stepIndex,
      note,
      file: rel,
      sha256: sha256File(filePath),
      bytes: fs.statSync(filePath).size,
    });
  }

  function installRoute(ctx) {
    return ctx.route("https://ucp-preview.invalid/**", async (route) => {
      const req = route.request();
      const url = new URL(req.url());
      const p = url.pathname;
      if (p.startsWith("/api/")) {
        if (p === "/api/health") {
          return route.fulfill({ status: 200, contentType: "application/json", body: JSON.stringify({ ok: true, status: "ok" }) });
        }
        if (p === "/api/auth/me") {
          const isTeacher = authRole === "teacher";
          return route.fulfill({
            status: 200,
            contentType: "application/json",
            body: JSON.stringify({
              user: {
                id: isTeacher ? 88 : 101,
                email: isTeacher ? "teacher-ucp@algosim.test" : "student-ucp@algosim.test",
                displayName: isTeacher ? "GV UCPFSQ" : "HS UCPFSQ",
                role: authRole,
                mustChangePassword: false,
                status: "verified",
                emailVerified: true,
              },
              entitlement: {
                canRunSimulation: true,
                canPersistHistory: true,
                canEditConstructionSteps: isTeacher,
                trialsLeft: null,
              },
            }),
          });
        }
        if (p === "/api/analyze" && req.method() === "POST") {
          return route.fulfill({ status: 200, contentType: "application/json", body: JSON.stringify(activeEnvelope) });
        }
        if (p.startsWith("/api/simulation/") && workerClient) {
          const postData = req.postData() ? JSON.parse(req.postData()) : null;
          const wr = await workerClient.request(req.method(), p + url.search, postData, req.headers());
          return route.fulfill({ status: wr.status, contentType: wr.content_type || "application/json", body: wr.body_text });
        }
        if (p === "/api/history") {
          if (req.method() === "POST" && req.postData()) {
            const item = JSON.parse(req.postData());
            const nowIso = new Date().toISOString();
            savedHistoryById.set(item.id, {
              id: item.id,
              title: item.title,
              simulationId: item.simulationId || "generic.semantic_program",
              domain: item.domain || "geometry",
              envelope: item.envelope,
              originalInput: item.originalInput ?? null,
              lastCursor: item.lastCursor ?? 0,
              stepCount: item.stepCount ?? 0,
              visualMode: item.visualMode || "3d",
              createdAt: nowIso,
              updatedAt: nowIso,
              lastViewedAt: nowIso,
            });
            return route.fulfill({ status: 200, contentType: "application/json", body: JSON.stringify({ ok: true, id: item.id }) });
          }
          return route.fulfill({
            status: 200,
            contentType: "application/json",
            body: JSON.stringify(req.method() === "GET" ? { items: Array.from(savedHistoryById.values()) } : { ok: true }),
          });
        }
        return route.fulfill({ status: 200, contentType: "application/json", body: JSON.stringify({ items: [], ok: true }) });
      }
      const fp = resolveDistFile(p);
      if (!fp) return route.fulfill({ status: 404, body: "Not found" });
      return route.fulfill({
        status: 200,
        contentType: MIME_TYPES[path.extname(fp).toLowerCase()] || "application/octet-stream",
        body: fs.readFileSync(fp),
      });
    });
  }

  try {
    // -------------------------------------------------------------------------
    // PART 1: ALL 43 CASES (21 GENERATED + 22 SAMPLES) AS STUDENT (1280x800)
    // -------------------------------------------------------------------------
    const ctx = await browser.newContext({ viewport: { width: 1280, height: 800 }, deviceScaleFactor: 1, ignoreHTTPSErrors: true });
    await installRoute(ctx);
    const page = await ctx.newPage();

    const pyrCuratedMap = {
      P75_01_dpp_rect_pyr: ["proof_01_p75_01_upright.png", "Upright rectangular-base pyramid E.FGHK style K.EFGH (apex above base)"],
      P75_31_proj_sq_foot: ["proof_02_p75_31_k_efgh.png", "Pyramid K.EFGH square base upright + title shows K.EFGH"],
      P75_12_alp_rtri_pyr: ["proof_03_p75_12_upright.png", "Upright pyramid line-plane angle"],
      P75_17_dih_sq_pyr: ["proof_04_p75_17_upright.png", "Upright square pyramid dihedral angle"],
      P75_07_skew_sq_pyr: ["proof_05_p75_07_upright.png", "Upright square pyramid skew common perpendicular"],
      P75_02_dpp_rtri_pyr: ["proof_06_p75_02_upright.png", "Upright right-triangle pyramid multi-strategy"],
    };

    for (const env of allEnvs) {
      const meta = env.ucp_meta || {};
      const caseId = String(meta.case_id);
      const consoleErrors = [];
      const pageErrors = [];
      const onCon = (m) => { if (m.type() === "error") consoleErrors.push(m.text()); };
      const onErr = (e) => pageErrors.push(String(e));
      page.on("console", onCon);
      page.on("pageerror", onErr);

      const rec = {
        case_id: caseId,
        family_bucket: meta.family_bucket || "",
        is_reference_sample: Boolean(meta.is_reference_sample),
        webgl_ready: false,
        canvas_non_blank_final: false,
        step_count_dom: 0,
        student_pencil_hidden: false,
        yellow_goal_summary_count: -1,
        dom_answer_leaks: [],
        dom_machine_id_leaks: [],
        dom_has_boilerplate: false,
        console_error_count: 0,
        page_error_count: 0,
        final_png_rel: `screenshots/all/${caseId}.png`,
        error: null,
      };

      try {
        await openEnvelope(page, (e) => { activeEnvelope = e; }, env);
        const recovery = await page.locator(".axo-viewer-recovery-title").count();
        if (recovery > 0) {
          rec.error = `viewer_recovery:${await page.locator(".axo-viewer-recovery-title").first().innerText()}`;
        } else {
          await page.waitForTimeout(300);
          rec.webgl_ready = (await page.locator(".geo3d").first().getAttribute("data-webgl-phase")) === "healthy";
          const stepRows = page.locator("#dock-steps-ul .step-row");
          rec.step_count_dom = await stepRows.count();
          if (rec.step_count_dom > 0) {
            await stepRows.nth(rec.step_count_dom - 1).click();
            await page.waitForTimeout(900);
          }
          const cBuf = await page.locator(".geo3d-canvas canvas").first().screenshot({ type: "png" });
          const pChk = analyzePngNonBlank(cBuf);
          rec.canvas_non_blank_final = Boolean(pChk.non_blank);
          rec.student_pencil_hidden = (await page.locator(".step-edit-pencil-btn").count()) === 0;
          rec.yellow_goal_summary_count = await page.locator("#dock-goal-summary").count();

          const wsText = await page.locator(".axo-workspace-v62").innerText();
          const dchk = checkDomSafety(wsText, env.problem_statement || "", meta.forbidden_target_tokens || []);
          rec.dom_answer_leaks = dchk.dom_answer_leaks;
          rec.dom_machine_id_leaks = dchk.dom_machine_id_leaks;
          rec.dom_has_boilerplate = dchk.has_boilerplate;

          const outAllPath = path.join(workAllDir, `${caseId}.png`);
          await page.screenshot({ path: outAllPath, type: "png" });

          if (pyrCuratedMap[caseId]) {
            const [cname, cnote] = pyrCuratedMap[caseId];
            const cp = path.join(proofDir, cname);
            fs.copyFileSync(outAllPath, cp);
            recordCurated(cp, `pyramid_${caseId}`, caseId, cnote, rec.step_count_dom - 1);
          }

          if (caseId === "P75_31_proj_sq_foot") {
            proofChecks.p75_31_k_efgh_title_ok = wsText.includes("K.EFGH") && !wsText.includes("S.ABCD");
          }
        }
      } catch (err) {
        rec.error = String(err && err.stack ? err.stack : err).slice(0, 500);
      } finally {
        page.off("console", onCon);
        page.off("pageerror", onErr);
      }
      rec.console_error_count = consoleErrors.length;
      rec.page_error_count = pageErrors.length;
      caseResults.push(rec);
    }

    // -------------------------------------------------------------------------
    // PART 2: DEDICATED CURATED PROOFS (SPHERE, REVERSIBLE HIDING, CONE Q, S2, SWITCHER)
    // -------------------------------------------------------------------------

    // Proof A: Standalone sphere single-step formation + OHM witness (SEC_SPHERE_AT_DIST)
    {
      const env = envById.get("SEC_SPHERE_AT_DIST");
      await openEnvelope(page, (e) => { activeEnvelope = e; }, env);
      await page.waitForTimeout(400);
      const stepRows = page.locator("#dock-steps-ul .step-row");
      const step0ToggleCount = await page.locator("[data-step-evidence-toggle]").count();
      await stepRows.nth(0).click(); // active Step 0 replayNonce -> triggers 1350ms sphere formation
      await page.waitForTimeout(480);
      const midP = path.join(proofDir, "proof_07_sphere_standalone_mid.png");
      await page.screenshot({ path: midP, type: "png" });
      recordCurated(midP, "sphere_standalone_mid", "SEC_SPHERE_AT_DIST", "Standalone sphere Step 0 mid-formation (~480ms): center + radius + expanding shell", 0);

      await page.waitForTimeout(1200);
      const finP = path.join(proofDir, "proof_08_sphere_standalone_final.png");
      await page.screenshot({ path: finP, type: "png" });
      recordCurated(finP, "sphere_standalone_final", "SEC_SPHERE_AT_DIST", "Standalone sphere Step 0 settled with radius witness", 0);

      await stepRows.nth(2).click();
      await page.waitForTimeout(900);
      const ohmHasToggle = (await page.locator("[data-step-evidence-toggle]").count()) >= 1;
      if (ohmHasToggle) {
        await page.locator("[data-step-evidence-toggle]").first().click();
        await page.waitForTimeout(250);
      }
      const ohmP = path.join(proofDir, "proof_09_sec_sphere_ohm_witness.png");
      await page.screenshot({ path: ohmP, type: "png" });
      recordCurated(ohmP, "sec_sphere_ohm_witness", "SEC_SPHERE_AT_DIST", "SEC_SPHERE_AT_DIST Step 2: OH perpendicular + M rim + right triangle OHM", 2);
      proofChecks.standalone_sphere = { step0_toggle_count: step0ToggleCount, ohm_step2_has_evidence_toggle: ohmHasToggle };
    }

    // Proof B: Sample chop-mat-cau-ngoai-tiep reversible hiding (Buoc 14 idx=13 -> Buoc 15 idx=14 -> Back Buoc 14 idx=13)
    {
      const env = envById.get("chop-mat-cau-ngoai-tiep");
      await openEnvelope(page, (e) => { activeEnvelope = e; }, env);
      await page.waitForTimeout(400);
      const stepRows = page.locator("#dock-steps-ul .step-row");
      const canvasLoc = page.locator(".geo3d-canvas canvas").first();

      await stepRows.nth(13).click();
      await page.waitForTimeout(900);
      const p14a = path.join(proofDir, "proof_10_sample_circ_step14_shown.png");
      await page.screenshot({ path: p14a, type: "png" });
      const buf14a = await canvasLoc.screenshot({ type: "png" });
      const h14a = sha256Buf16(buf14a);
      recordCurated(p14a, "sample_circ_step14_shown", "chop-mat-cau-ngoai-tiep", "Sample circumsphere Step 14 (idx=13): auxiliary bisector planes & axis shown", 13);

      await stepRows.nth(14).click();
      await page.waitForTimeout(1600);
      const p15 = path.join(proofDir, "proof_11_sample_circ_step15_hidden.png");
      await page.screenshot({ path: p15, type: "png" });
      const buf15 = await canvasLoc.screenshot({ type: "png" });
      const h15 = sha256Buf16(buf15);
      recordCurated(p15, "sample_circ_step15_hidden", "chop-mat-cau-ngoai-tiep", "Sample circumsphere Step 15 (idx=14): auxiliary planes hidden after sphere completes", 14);

      await stepRows.nth(13).click();
      await page.waitForTimeout(900);
      const p14b = path.join(proofDir, "proof_12_sample_circ_step14_restored.png");
      await page.screenshot({ path: p14b, type: "png" });
      const buf14b = await canvasLoc.screenshot({ type: "png" });
      const h14b = sha256Buf16(buf14b);
      recordCurated(p14b, "sample_circ_step14_restored", "chop-mat-cau-ngoai-tiep", "Sample circumsphere backward scrub to Step 14 (idx=13): auxiliary planes restored", 13);

      const diff14 = comparePngMeanAbsDiff(buf14a, buf14b);
      const diff14vs15 = comparePngMeanAbsDiff(buf14a, buf15);
      proofChecks.sample_reversible_hiding = {
        h14_before: h14a,
        h15_hidden: h15,
        h14_after: h14b,
        changed_on_step15: h14a !== h15 && diff14vs15 > 0.002,
        restored_exact_hash: h14a === h14b,
        restored_mean_pixel_diff: diff14,
        reversible_ok: h14a !== h15 && (h14a === h14b || diff14 <= 0.005),
      };
    }

    // Proof C: Generated circumsphere P75_47_mg_rtri reversible hiding & single-step formation
    {
      const env = envById.get("P75_47_mg_rtri");
      await openEnvelope(page, (e) => { activeEnvelope = e; }, env);
      await page.waitForTimeout(400);
      const stepRows = page.locator("#dock-steps-ul .step-row");
      const canvasLoc = page.locator(".geo3d-canvas canvas").first();

      await stepRows.nth(8).click();
      await page.waitForTimeout(900);
      const p8a = path.join(proofDir, "proof_13_p75_47_step8_shown.png");
      await page.screenshot({ path: p8a, type: "png" });
      const buf8a = await canvasLoc.screenshot({ type: "png" });
      const h8a = sha256Buf16(buf8a);
      recordCurated(p8a, "p75_47_step8_shown", "P75_47_mg_rtri", "P75_47_mg_rtri idx=8 (before sphere): bisector plane & axis shown", 8);

      // Play from idx=8 to capture idx=9 mid-formation (~480ms after active row moves to data-step="9")
      await page.locator("#pa-play").click();
      await page.waitForSelector('.step-row[data-step="9"].is-active', { timeout: 5000 });
      await page.waitForTimeout(450);
      const p9m = path.join(proofDir, "proof_14_p75_47_step9_mid.png");
      await page.screenshot({ path: p9m, type: "png" });
      recordCurated(p9m, "p75_47_step9_mid", "P75_47_mg_rtri", "P75_47_mg_rtri idx=9 mid-formation via playback: radius + forming circumsphere", 9);

      // Pause/click idx=9 settled
      await stepRows.nth(9).click();
      await page.waitForTimeout(900);
      const p9 = path.join(proofDir, "proof_15_p75_47_step9_hidden.png");
      await page.screenshot({ path: p9, type: "png" });
      const buf9 = await canvasLoc.screenshot({ type: "png" });
      const h9 = sha256Buf16(buf9);
      recordCurated(p9, "p75_47_step9_hidden", "P75_47_mg_rtri", "P75_47_mg_rtri idx=9 settled: circumsphere + radius shown, axis & bisector hidden", 9);

      // Back to idx=8
      await stepRows.nth(8).click();
      await page.waitForTimeout(900);
      const p8b = path.join(proofDir, "proof_16_p75_47_step8_restored.png");
      await page.screenshot({ path: p8b, type: "png" });
      const buf8b = await canvasLoc.screenshot({ type: "png" });
      const h8b = sha256Buf16(buf8b);
      recordCurated(p8b, "p75_47_step8_restored", "P75_47_mg_rtri", "P75_47_mg_rtri backward to idx=8: axis & bisector restored", 8);

      const diff8 = comparePngMeanAbsDiff(buf8a, buf8b);
      const diff8vs9 = comparePngMeanAbsDiff(buf8a, buf9);
      proofChecks.generated_reversible_hiding = {
        h8_before: h8a,
        h9_hidden: h9,
        h8_after: h8b,
        changed_on_step9: h8a !== h9 && diff8vs9 > 0.002,
        restored_exact_hash: h8a === h8b,
        restored_mean_pixel_diff: diff8,
        reversible_ok: h8a !== h9 && (h8a === h8b || diff8 <= 0.005),
      };
    }

    // Proof D: Cone axial plane (Q) + axial triangle SAB + selective Xem giai thich (CGVIS_REF_C3_CONE_AXIAL_AND_VOL)
    {
      const env = envById.get("CGVIS_REF_C3_CONE_AXIAL_AND_VOL");
      await openEnvelope(page, (e) => { activeEnvelope = e; }, env);
      await page.waitForTimeout(400);
      const stepRows = page.locator("#dock-steps-ul .step-row");
      const step0ToggleCount = await page.locator("[data-step-evidence-toggle]").count();

      const qRow = page.locator("#dock-steps-ul .step-row", { hasText: /\(Q\)|tam giác cân SAB/i }).first();
      await qRow.click();
      await page.waitForTimeout(900);
      const qcP = path.join(proofDir, "proof_17_cone_axial_q_collapsed.png");
      await page.screenshot({ path: qcP, type: "png" });
      recordCurated(qcP, "cone_axial_q_collapsed", "CGVIS_REF_C3_CONE_AXIAL_AND_VOL", "Cone axial plane (Q) + triangle SAB, selective drawer collapsed", 3);

      const hasToggle = (await page.locator("[data-step-evidence-toggle]").count()) >= 1;
      let drawerText = "";
      if (hasToggle) {
        await page.locator("[data-step-evidence-toggle]").first().click();
        await page.waitForTimeout(250);
        drawerText = (await page.locator(".step-evidence-drawer").first().innerText()).trim();
      }
      const qeP = path.join(proofDir, "proof_18_cone_axial_q_expanded.png");
      await page.screenshot({ path: qeP, type: "png" });
      recordCurated(qeP, "cone_axial_q_expanded", "CGVIS_REF_C3_CONE_AXIAL_AND_VOL", "Cone axial plane (Q) explanation drawer expanded with clean theorem rationale", 3);
      proofChecks.cone_axial_q = {
        step0_toggle_count: step0ToggleCount,
        step3_has_evidence_toggle: hasToggle,
        drawer_non_empty: drawerText.length > 0,
        drawer_zero_boilerplate: !BOILERPLATE_PAT.test(drawerText),
      };
    }

    // Proof E: Constrained parallel section CGVIS_REF_S2_CONSTRAINED_SECTION (D.JKLP)
    {
      const env = envById.get("CGVIS_REF_S2_CONSTRAINED_SECTION");
      await openEnvelope(page, (e) => { activeEnvelope = e; }, env);
      await page.waitForTimeout(400);
      const s7Row = page.locator("#dock-steps-ul .step-row", { hasText: /song song với JK|nối MH/i }).first();
      await s7Row.click();
      await page.waitForTimeout(900);
      const p7 = path.join(proofDir, "proof_19_s2_step7_parallel_mh.png");
      await page.screenshot({ path: p7, type: "png" });
      recordCurated(p7, "s2_step7_parallel_mh", "CGVIS_REF_S2_CONSTRAINED_SECTION", "Constrained section Step 7: parallel trace MH on (DLP)", 7);

      const s7HasToggle = (await page.locator("[data-step-evidence-toggle]").count()) >= 1;
      let s7Drawer = "";
      if (s7HasToggle) {
        await page.locator("[data-step-evidence-toggle]").first().click();
        await page.waitForTimeout(250);
        s7Drawer = (await page.locator(".step-evidence-drawer").first().innerText()).trim();
      }
      const p7e = path.join(proofDir, "proof_20_s2_step7_explained.png");
      await page.screenshot({ path: p7e, type: "png" });
      recordCurated(p7e, "s2_step7_explained", "CGVIS_REF_S2_CONSTRAINED_SECTION", "Constrained section Step 7 parallel-trace theorem explanation expanded", 7);

      const sLast = page.locator("#dock-steps-ul .step-row").last();
      await sLast.click();
      await page.waitForTimeout(900);
      const p9 = path.join(proofDir, "proof_21_s2_step9_closed_jkmh.png");
      await page.screenshot({ path: p9, type: "png" });
      recordCurated(p9, "s2_step9_closed_jkmh", "CGVIS_REF_S2_CONSTRAINED_SECTION", "Constrained section Step 9: closed section JKMH", 9);

      proofChecks.constrained_section_s2 = {
        step7_has_evidence_toggle: s7HasToggle,
        step7_drawer_text: s7Drawer,
        step7_zero_boilerplate: !BOILERPLATE_PAT.test(s7Drawer),
      };
    }

    // Proof F: Compact inline multi-plan switcher (Desktop 1280x800 + Mobile 390x844)
    {
      const env = envById.get("P75_17_dih_sq_pyr");
      await openEnvelope(page, (e) => { activeEnvelope = e; }, env);
      await page.waitForTimeout(400);

      const switcher = page.locator('.dock-sec-head [data-testid="construction-plan-switcher"]');
      const ind = page.locator('[data-testid="plan-switcher-indicator"]');
      const prevBtn = page.locator('[data-testid="plan-switcher-prev"]');
      const nextBtn = page.locator('[data-testid="plan-switcher-next"]');

      const inlineInHeader = (await switcher.count()) === 1;
      const defaultIndicator = (await ind.innerText()).trim();
      const boxBefore = await switcher.boundingBox();
      const indBefore = await ind.boundingBox();
      const opDefaultPrev = await prevBtn.evaluate((el) => getComputedStyle(el).opacity);
      const opDefaultNext = await nextBtn.evaluate((el) => getComputedStyle(el).opacity);

      const swDef = path.join(proofDir, "proof_22_switcher_desktop_default.png");
      await page.screenshot({ path: swDef, type: "png" });
      recordCurated(swDef, "switcher_desktop_default", "P75_17_dih_sq_pyr", "Inline compact switcher default state inside .dock-sec-head (Cach 1/3, arrows hidden)", 0);

      await switcher.hover();
      await page.waitForTimeout(250);
      const boxHover = await switcher.boundingBox();
      const indHover = await ind.boundingBox();
      const opHoverPrev = await prevBtn.evaluate((el) => getComputedStyle(el).opacity);
      const opHoverNext = await nextBtn.evaluate((el) => getComputedStyle(el).opacity);

      const swHov = path.join(proofDir, "proof_23_switcher_desktop_hover.png");
      await page.screenshot({ path: swHov, type: "png" });
      recordCurated(swHov, "switcher_desktop_hover", "P75_17_dih_sq_pyr", "Inline compact switcher hover: arrows revealed with zero layout shift", 0);

      await nextBtn.click();
      await page.waitForTimeout(350);
      const afterNextIndicator = (await ind.innerText()).trim();
      const swP2 = path.join(proofDir, "proof_24_switcher_desktop_plan2.png");
      await page.screenshot({ path: swP2, type: "png" });
      recordCurated(swP2, "switcher_desktop_plan2", "P75_17_dih_sq_pyr", "Inline compact switcher switched to Cach 2/3", 0);

      await switcher.focus();
      await page.keyboard.press("ArrowLeft");
      await page.waitForTimeout(250);
      const afterKeyIndicator = (await ind.innerText()).trim();

      proofChecks.desktop_inline_switcher = {
        inline_in_dock_sec_head: inlineInHeader,
        default_indicator: defaultIndicator,
        after_next_indicator: afterNextIndicator,
        after_arrow_left_indicator: afterKeyIndicator,
        default_arrow_opacity: [opDefaultPrev, opDefaultNext],
        hover_arrow_opacity: [opHoverPrev, opHoverNext],
        delta_width: Number((boxHover.width - boxBefore.width).toFixed(3)),
        delta_x: Number((boxHover.x - boxBefore.x).toFixed(3)),
        delta_ind_x: Number((indHover.x - indBefore.x).toFixed(3)),
        zero_layout_shift: Math.abs(boxHover.width - boxBefore.width) < 0.01 && Math.abs(indHover.x - indBefore.x) < 0.01,
      };
    }

    await ctx.close();

    // Mobile context 390x844 (touch / coarse media query)
    {
      const mobCtx = await browser.newContext({
        viewport: { width: 390, height: 844 },
        deviceScaleFactor: 1,
        hasTouch: true,
        isMobile: true,
        ignoreHTTPSErrors: true,
      });
      await installRoute(mobCtx);
      const mPage = await mobCtx.newPage();
      const env = envById.get("P75_17_dih_sq_pyr");
      await openEnvelope(mPage, (e) => { activeEnvelope = e; }, env);
      await mPage.waitForTimeout(450);

      const mPrev = mPage.locator('[data-testid="plan-switcher-prev"]');
      const mNext = mPage.locator('[data-testid="plan-switcher-next"]');
      await mPrev.scrollIntoViewIfNeeded();
      const mOpPrev = await mPrev.evaluate((el) => getComputedStyle(el).opacity);
      const mOpNext = await mNext.evaluate((el) => getComputedStyle(el).opacity);
      const mBoxPrev = await mPrev.boundingBox();
      const mBoxNext = await mNext.boundingBox();
      const mYellow = await mPage.locator("#dock-goal-summary").count();

      const mobP = path.join(proofDir, "proof_25_switcher_mobile.png");
      await mPage.screenshot({ path: mobP, type: "png" });
      recordCurated(mobP, "switcher_mobile", "P75_17_dih_sq_pyr", "Mobile 390x844 switcher arrows always visible (>=24x24px, opacity=1, zero yellow goal box)", 0);
      proofChecks.mobile_inline_switcher = {
        arrow_opacity_without_hover: [mOpPrev, mOpNext],
        prev_box: mBoxPrev ? { width: mBoxPrev.width, height: mBoxPrev.height } : null,
        next_box: mBoxNext ? { width: mBoxNext.width, height: mBoxNext.height } : null,
        yellow_goal_summary_count: mYellow,
        always_visible_ok: mOpPrev === "1" && mOpNext === "1" && mBoxPrev && mBoxPrev.width >= 24 && mBoxPrev.height >= 24,
      };
      await mobCtx.close();
    }

    // -------------------------------------------------------------------------
    // PART 3: LIVE TEACHER STEP EDITOR FLOW (0-PORT WORKER ON WT-01 BACKEND)
    // -------------------------------------------------------------------------
    {
      workerClient = new AsgiWorkerClient();
      await workerClient.waitReady();
      authRole = "teacher";
      const tCtx = await browser.newContext({ viewport: { width: 1280, height: 800 }, deviceScaleFactor: 1, ignoreHTTPSErrors: true });
      await installRoute(tCtx);
      const tPage = await tCtx.newPage();

      const tConErr = [];
      const tPageErr = [];
      tPage.on("console", (m) => { if (m.type() === "error") tConErr.push(m.text()); });
      tPage.on("pageerror", (e) => tPageErr.push(String(e)));

      const envSample = envById.get("chop-thiet-dien-ba-diem");
      await openEnvelope(tPage, (e) => { activeEnvelope = e; }, envSample);
      await tPage.waitForSelector("#dock-steps-ul .step-row .step-edit-pencil-btn", { timeout: 10000 });
      await tPage.waitForTimeout(350);

      const matchedRow = tPage.locator("#dock-steps-ul .step-row", { hasText: /trung điểm M|điểm M/i }).first();
      const stepAttr = await matchedRow.getAttribute("data-step");
      const stepRow = tPage.locator(`.step-row[data-step="${stepAttr}"]`);

      const tp1 = path.join(proofDir, "proof_26_teacher_editor_ready.png");
      await tPage.screenshot({ path: tp1, type: "png" });
      recordCurated(tp1, "teacher_editor_ready", "chop-thiet-dien-ba-diem", "Teacher mode: edit pencil buttons visible on editable steps", Number(stepAttr));

      await stepRow.hover();
      await stepRow.locator(".step-edit-pencil-btn").click();
      await tPage.waitForSelector("textarea.step-edit-textarea", { timeout: 5000 });
      await tPage.locator("textarea.step-edit-textarea").fill("Lấy điểm M thuộc SA sao cho SM/SA = 1/4");
      await tPage.locator("button.step-edit-btn--run").click();
      await tPage.waitForFunction(({ idx }) => !document.querySelector(`.step-row[data-step="${idx}"] form`), { idx: stepAttr }, { timeout: 15000 });
      await tPage.waitForTimeout(350);

      const updatedTitle = (await stepRow.locator(".step-title").innerText()).replace(/\s+/g, " ").trim();
      const tp2 = path.join(proofDir, "proof_27_teacher_editor_valid.png");
      await tPage.screenshot({ path: tp2, type: "png" });
      recordCurated(tp2, "teacher_editor_valid", "chop-thiet-dien-ba-diem", "Teacher valid edit committed cleanly & scene rebuilt", Number(stepAttr));

      await stepRow.hover();
      await stepRow.locator(".step-edit-pencil-btn").click();
      await tPage.waitForSelector("textarea.step-edit-textarea", { timeout: 5000 });
      await tPage.locator("textarea.step-edit-textarea").fill("Lấy điểm M thuộc SZ sao cho SM/SZ = 1/2");
      await tPage.locator("button.step-edit-btn--run").click();
      await tPage.waitForSelector('.step-edit-error[role="alert"]', { timeout: 10000 });
      await tPage.waitForTimeout(250);

      const errAlertText = (await tPage.locator('.step-edit-error[role="alert"]').innerText()).trim();
      const webglStillHealthy = (await tPage.locator(".geo3d").first().getAttribute("data-webgl-phase")) === "healthy";
      const tp3 = path.join(proofDir, "proof_28_teacher_editor_invalid.png");
      await tPage.screenshot({ path: tp3, type: "png" });
      recordCurated(tp3, "teacher_editor_invalid", "chop-thiet-dien-ba-diem", "Teacher invalid edit rejected inline with scene preserved", Number(stepAttr));

      await tPage.locator("button.step-edit-btn--cancel").click();
      await tCtx.close();

      proofChecks.teacher_step_editor = {
        sample_id: "chop-thiet-dien-ba-diem",
        edited_step_index: Number(stepAttr),
        teacher_pencil_visible: true,
        valid_edit_updated_title: updatedTitle,
        valid_edit_committed_ok: updatedTitle.includes("1/4") || updatedTitle.includes("Lấy điểm M"),
        invalid_edit_error_banner: errAlertText,
        invalid_edit_rejected_ok: errAlertText.length > 0 && webglStillHealthy,
        console_error_count: tConErr.length,
        page_error_count: tPageErr.length,
      };
    }
  } finally {
    if (workerClient) await workerClient.close();
    await browser.close();
  }

  const allCasesOk =
    caseResults.length === allEnvs.length &&
    caseResults.every(
      (r) =>
        r.webgl_ready &&
        r.canvas_non_blank_final &&
        r.student_pencil_hidden &&
        r.yellow_goal_summary_count === 0 &&
        r.console_error_count === 0 &&
        r.page_error_count === 0 &&
        !r.dom_has_boilerplate &&
        r.dom_answer_leaks.length === 0 &&
        r.dom_machine_id_leaks.length === 0,
    );

  const proofsOk =
    Boolean(proofChecks.p75_31_k_efgh_title_ok) &&
    proofChecks.standalone_sphere?.step0_toggle_count === 0 &&
    Boolean(proofChecks.sample_reversible_hiding?.reversible_ok) &&
    Boolean(proofChecks.generated_reversible_hiding?.reversible_ok) &&
    proofChecks.cone_axial_q?.step0_toggle_count === 0 &&
    Boolean(proofChecks.cone_axial_q?.drawer_zero_boilerplate) &&
    Boolean(proofChecks.constrained_section_s2?.step7_zero_boilerplate) &&
    Boolean(proofChecks.desktop_inline_switcher?.inline_in_dock_sec_head) &&
    Boolean(proofChecks.desktop_inline_switcher?.zero_layout_shift) &&
    proofChecks.desktop_inline_switcher?.default_arrow_opacity?.[0] === "0" &&
    proofChecks.desktop_inline_switcher?.hover_arrow_opacity?.[0] === "1" &&
    Boolean(proofChecks.mobile_inline_switcher?.always_visible_ok) &&
    Boolean(proofChecks.teacher_step_editor?.valid_edit_committed_ok) &&
    Boolean(proofChecks.teacher_step_editor?.invalid_edit_rejected_ok);

  const report = {
    schema_version: "ucp-chromium-report/1",
    generated_at_utc: new Date().toISOString(),
    served_dist_dir: WT01_DIST_DIR,
    zero_ports_opened: true,
    cases_count: caseResults.length,
    generated_count: genEnvs.length,
    samples_count: sampleEnvs.length,
    webgl_ready_count: caseResults.filter((r) => r.webgl_ready).length,
    canvas_non_blank_count: caseResults.filter((r) => r.canvas_non_blank_final).length,
    student_pencil_hidden_all: caseResults.every((r) => r.student_pencil_hidden),
    yellow_goal_summary_absent_all: caseResults.every((r) => r.yellow_goal_summary_count === 0),
    zero_console_errors: caseResults.every((r) => r.console_error_count === 0),
    zero_page_errors: caseResults.every((r) => r.page_error_count === 0),
    all_cases_passed: allCasesOk,
    all_proofs_passed: proofsOk,
    cases: caseResults,
    proof_checks: proofChecks,
    curated_proof_screenshots: curatedProofs,
  };
  fs.writeFileSync(outJson, JSON.stringify(report, null, 2) + "\n", "utf-8");
  console.log(
    `UCP_CHROMIUM_DONE cases=${report.cases_count} webgl=${report.webgl_ready_count}/${report.cases_count} allCasesOk=${allCasesOk} proofsOk=${proofsOk} curated=${curatedProofs.length}`,
  );
  if (!allCasesOk || !proofsOk) {
    console.error("PROOF CHECK SUMMARY:", JSON.stringify(proofChecks, null, 2));
    process.exit(1);
  }
}

run().catch((err) => {
  console.error(err);
  process.exit(1);
});
