// Zero-port Headless Chromium Acceptance & Visual Proof Suite for CPPFV.
import { spawn, spawnSync } from "node:child_process";
import fs from "node:fs";
import { createRequire } from "node:module";
import path from "node:path";
import readline from "node:readline";
import { fileURLToPath } from "node:url";
import zlib from "node:zlib";

const TOOLS_DIR = path.dirname(fileURLToPath(import.meta.url));
const CPPFV_DIR = path.resolve(TOOLS_DIR, "..");
const RUNS_DIR = path.resolve(CPPFV_DIR, "..");
const GCRPQ_TOOLS = path.join(RUNS_DIR, "generalized-construction-reliability-pedagogical-qualification", "tools");
const WT01_DIR = path.resolve(CPPFV_DIR, "../../../../..");
const MAIN_ROOT = path.resolve(WT01_DIR, "../../..");
const MAIN_FRONTEND_PKG = path.join(MAIN_ROOT, "frontend", "package.json");
const WT01_DIST_DIR = path.join(WT01_DIR, "frontend", "dist");
const PYTHON_EXE = path.join(MAIN_ROOT, "backend", ".venv", "Scripts", "python.exe");
const WORKER_PY = path.join(GCRPQ_TOOLS, "gcrpq_asgi_step_edit_worker.py");
const COMPOSE_PY = path.join(TOOLS_DIR, "compose_cppfv_visuals.py");
const CPPFV_WORK =
  process.env.AXO_CPPFV_WORK_ROOT ||
  path.resolve(MAIN_ROOT, "..", "..", "axo-storage", "research", "SS2", "cppfv-working");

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

const BOILERPLATE_PAT =
  /(?:bước dựng kế thừa trực tiếp|các đỉnh và yếu tố xác định đối tượng đã có đủ|các đối tượng tham gia phép tính đã xác định chính xác|hệ quy chiếu|chứng chỉ đại số|trạng thái hình học hợp lệ của bước liền trước|Mặt phẳng được xác định duy nhất từ các điểm không thẳng hàng và quan hệ hình học đã kiểm tra|Chứng nhận điểm|đại lượng mục tiêu|điều kiện trực giao|mặt phẳng quy chiếu)/i;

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
      const upLeft = y > 0 && x >= bpp ? recon[outOff - stride + x - bpp] : 0;
      let rec = val;
      if (f === 1) rec = (val + left) & 0xff;
      else if (f === 2) rec = (val + up) & 0xff;
      else if (f === 3) rec = (val + ((left + up) >> 1)) & 0xff;
      else if (f === 4) rec = (val + paeth(left, up, upLeft)) & 0xff;
      recon[outOff + x] = rec;
    }
  }
  return { width, height, bpp, stride, recon };
}

function analyzePngNonBlank(pngBuffer) {
  const dec = decodePngRgb(pngBuffer);
  if (!dec) return { non_blank: false, reason: "invalid_png" };
  let nonBgCount = 0;
  let sampleCount = 0;
  const stepY = Math.max(1, Math.floor(dec.height / 60));
  const stepX = Math.max(1, Math.floor(dec.width / 60));
  for (let y = 0; y < dec.height; y += stepY) {
    for (let x = 0; x < dec.width; x += stepX) {
      const idx = y * dec.stride + x * dec.bpp;
      const r = dec.recon[idx];
      const g = dec.recon[idx + 1];
      const b = dec.recon[idx + 2];
      sampleCount++;
      if (r < 245 || g < 245 || b < 245) nonBgCount++;
    }
  }
  return { non_blank: nonBgCount >= 18, non_bg_samples: nonBgCount, total_samples: sampleCount };
}

function comparePngMeanAbsDiff(bufA, bufB) {
  const decA = decodePngRgb(bufA);
  const decB = decodePngRgb(bufB);
  if (!decA || !decB || decA.width !== decB.width || decA.height !== decB.height) return -1;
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
  const machineMatches =
    visibleText.match(
      /\b(?:circ_sec|csolid_main|solid_main|sph_main|csec_\d+|S_ax|T_ax|mp_target|seg_circ_radius_\w+|seg_sph_dist_\w+|aux_base_foot_\w+)\b/g,
    ) || [];
  return {
    dom_answer_leaks: leaks,
    dom_machine_id_leaks: Array.from(new Set(machineMatches)),
    has_boilerplate: BOILERPLATE_PAT.test(visibleText),
    conclusion_hits: visibleText.includes("Kết luận mục tiêu") ? 1 : 0,
  };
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
  request(method, urlPath, body = null, headers = {}, role = "teacher") {
    const id = this.nextId++;
    return new Promise((resolve, reject) => {
      this.pending.set(id, { resolve, reject });
      this.proc.stdin.write(JSON.stringify({ id, method, path: urlPath, body, headers, role }) + "\n");
    });
  }
  dbSummary() {
    const id = this.nextId++;
    return new Promise((resolve, reject) => {
      this.pending.set(id, { resolve, reject });
      this.proc.stdin.write(JSON.stringify({ id, cmd: "db_summary" }) + "\n");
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
  await page.goto("https://cppfv-preview.invalid/app", { waitUntil: "domcontentloaded", timeout: 25000 });
  const ta = page.locator('textarea[aria-label="Đề bài hình học không gian"]');
  await ta.waitFor({ state: "visible", timeout: 15000 });
  await ta.fill(env.problem_statement || env.title || "Bài toán hình học không gian");
  await page.locator("#btn-composer-send").click();
  await page.waitForSelector('.geo3d[data-webgl-phase="healthy"] .geo3d-canvas canvas, .axo-viewer-recovery-title', {
    timeout: 25000,
  });
}

function hasAnySphere(env) {
  return (env?.scene3d?.objects || []).some((o) => o.type === "curved_solid" && o.curved_kind === "ball");
}

async function visiblePointLabelIds(page) {
  return page.evaluate(() => {
    const out = [];
    for (const el of document.querySelectorAll(".geo3d-label[data-id]")) {
      const style = getComputedStyle(el);
      if (style.visibility !== "hidden" && style.display !== "none" && Number(style.opacity || "1") > 0.05) {
        out.push({ id: el.getAttribute("data-id"), text: (el.textContent || "").trim() });
      }
    }
    return out;
  });
}

async function waitForSettledScene(page, waitMs = 950) {
  await page.waitForTimeout(waitMs);
  await page
    .waitForFunction(
      () => {
        const st = window.__geo3d_sphere_formation_state;
        return !st || st.ballIds.length === 0 || st.progress >= 0.999;
      },
      null,
      { timeout: 3500 },
    )
    .catch(() => {});
  await page.waitForTimeout(120);
}

async function captureRaw(page, rawDir, filename) {
  const out = path.join(rawDir, filename);
  await page.screenshot({ path: out, type: "png" });
  return filename;
}

async function run() {
  const envDir = path.join(CPPFV_WORK, "envelopes");
  const sampleDoc = JSON.parse(fs.readFileSync(path.join(envDir, "official_22_samples.json"), "utf-8"));
  const regDoc = JSON.parse(fs.readFileSync(path.join(envDir, "regression_33_envelopes.json"), "utf-8"));
  const diagDoc = JSON.parse(fs.readFileSync(path.join(envDir, "diagnostic_old_blind_envelopes.json"), "utf-8"));
  const ihDoc = JSON.parse(fs.readFileSync(path.join(envDir, "internal_holdout_envelopes.json"), "utf-8"));

  const sampleEnvs = (sampleDoc.cases || []).map((e) => ({ ...e, _source_set: "official_22_samples" }));
  const regEnvs = (regDoc.cases || []).map((e) => ({ ...e, _source_set: "regression_33" }));
  const diagEnvs = (diagDoc.cases || []).map((e) => ({ ...e, _source_set: "diagnostic_old_blind_14" }));
  const ihEnvs = (ihDoc.cases || []).map((e) => ({ ...e, _source_set: "internal_holdout_17" }));
  const allEnvs = [...sampleEnvs, ...regEnvs, ...diagEnvs, ...ihEnvs];
  const envById = new Map(allEnvs.map((e) => [String(e.cppfv_meta?.case_id || e.ucp_meta?.case_id || e.gcrpq_meta?.case_id), e]));

  const rawDir = path.join(CPPFV_WORK, "screenshots", "raw");
  const visDir = path.join(CPPFV_DIR, "visual");
  const summaryPath = path.join(CPPFV_WORK, "chromium_acceptance_summary.json");
  fs.mkdirSync(rawDir, { recursive: true });
  fs.mkdirSync(visDir, { recursive: true });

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
  const behavioralChecks = {};

  function installRoute(ctx) {
    return ctx.route("https://cppfv-preview.invalid/**", async (route) => {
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
                email: isTeacher ? "teacher-cppfv@algosim.test" : "student-cppfv@algosim.test",
                displayName: isTeacher ? "GV CPPFV" : "HS CPPFV",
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
          const wr = await workerClient.request(req.method(), p + url.search, postData, req.headers(), authRole);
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
    const ctx = await browser.newContext({ viewport: { width: 1280, height: 800 }, deviceScaleFactor: 1, ignoreHTTPSErrors: true });
    await installRoute(ctx);
    const page = await ctx.newPage();

    // PART 1: SMOKE TEST ALL 86 RENDERABLE ENVELOPES AS STUDENT
    console.log(`[PART 1] Smoke testing ${allEnvs.length} renderable envelopes...`);
    for (const env of allEnvs) {
      const meta = env.cppfv_meta || env.ucp_meta || {};
      const ucpMeta = env.ucp_meta || {};
      const caseId = String(meta.case_id);
      const consoleErrors = [];
      const pageErrors = [];
      const onCon = (m) => { if (m.type() === "error") consoleErrors.push(m.text()); };
      const onErr = (e) => pageErrors.push(String(e));
      page.on("console", onCon);
      page.on("pageerror", onErr);

      const rec = {
        case_id: caseId,
        source_set: env._source_set,
        is_reference_sample: Boolean(ucpMeta.is_reference_sample),
        webgl_ready: false,
        canvas_non_blank_final: false,
        step_count_dom: 0,
        student_pencil_hidden: false,
        yellow_goal_summary_count: -1,
        dom_conclusion_hits: 0,
        dom_answer_leaks: [],
        dom_machine_id_leaks: [],
        dom_has_boilerplate: false,
        console_error_count: 0,
        page_error_count: 0,
        error: null,
      };

      try {
        await openEnvelope(page, (e) => { activeEnvelope = e; }, env);
        const recovery = await page.locator(".axo-viewer-recovery-title").count();
        if (recovery > 0) {
          rec.error = `viewer_recovery:${await page.locator(".axo-viewer-recovery-title").first().innerText()}`;
        } else {
          await page.waitForTimeout(180);
          rec.webgl_ready = (await page.locator(".geo3d").first().getAttribute("data-webgl-phase")) === "healthy";
          const stepRows = page.locator("#dock-steps-ul .step-row");
          rec.step_count_dom = await stepRows.count();
          if (rec.step_count_dom > 0) {
            await stepRows.nth(rec.step_count_dom - 1).click();
            await waitForSettledScene(page, hasAnySphere(env) ? 1400 : 700);
          }
          const cBuf = await page.locator(".geo3d-canvas canvas").first().screenshot({ type: "png" });
          rec.canvas_non_blank_final = Boolean(analyzePngNonBlank(cBuf).non_blank);
          rec.student_pencil_hidden = (await page.locator(".step-edit-pencil-btn").count()) === 0;
          rec.yellow_goal_summary_count = await page.locator("#dock-goal-summary").count();

          const wsText = await page.locator(".axo-workspace-v62").innerText();
          const dchk = checkDomSafety(wsText, env.problem_statement || "", ucpMeta.forbidden_target_tokens || []);
          rec.dom_answer_leaks = dchk.dom_answer_leaks;
          rec.dom_machine_id_leaks = dchk.dom_machine_id_leaks;
          rec.dom_has_boilerplate = dchk.has_boilerplate;
          rec.dom_conclusion_hits = dchk.conclusion_hits;

          await captureRaw(page, rawDir, `smoke_${caseId}.png`);
        }
      } catch (err) {
        rec.error = String(err && err.stack ? err.stack : err).slice(0, 500);
      } finally {
        page.off("console", onCon);
        page.off("pageerror", onErr);
      }
      rec.console_error_count = consoleErrors.length;
      rec.page_error_count = pageErrors.length;
      if (rec.error || rec.console_error_count > 0 || rec.page_error_count > 0) {
        console.error(`[CASE_ERR] ${caseId}:`, rec.error, consoleErrors.slice(0, 2), pageErrors.slice(0, 2));
        if (caseResults.length === 0 && rec.error) throw new Error(`Fast-fail on first case: ${rec.error}`);
      }
      caseResults.push(rec);
    }

    // PART 2: DEEP LIFECYCLE, REVERSIBILITY, MULTI-GOAL/MULTI-PLAN, DIHEDRAL & 3-TIER PROOFS
    console.log("[PART 2] Running behavioral proofs & capturing raw stages...");

    // 2A.1 Pyramid 3-goal + circumsphere + reversibility (random jump, autoplay/pause/resume, forward/backward)
    {
      const env13 = envById.get("CPPFV_IH_13_PYR_3GOAL_FULL");
      await openEnvelope(page, (e) => { activeEnvelope = e; }, env13);
      const rows = page.locator("#dock-steps-ul .step-row");
      const canvas = page.locator(".geo3d-canvas canvas").first();

      // Forward step-by-step to step 2 (before aux)
      await rows.nth(0).click();
      await waitForSettledScene(page, 600);
      await captureRaw(page, rawDir, "rev_s0_fwd.png");
      await rows.nth(1).click();
      await waitForSettledScene(page, 500);
      await rows.nth(2).click();
      await waitForSettledScene(page, 700);
      await captureRaw(page, rawDir, "pyr_s2_before.png");

      // Step 4 active aux (H_E, seg_E_H)
      await rows.nth(4).click();
      await waitForSettledScene(page, 850);
      const cPyrS4Direct = await canvas.screenshot({ type: "png" });
      const visPyrS4 = (await visiblePointLabelIds(page)).map((x) => x.id);
      await captureRaw(page, rawDir, "pyr_s4_active.png");

      // Random jump to Step 10 (circumsphere settled; H_E retired)
      await rows.nth(10).click();
      await waitForSettledScene(page, 1500);
      const cPyrS10 = await canvas.screenshot({ type: "png" });
      const visPyrS10 = (await visiblePointLabelIds(page)).map((x) => x.id);
      await captureRaw(page, rawDir, "pyr_s10_retired.png");
      await captureRaw(page, rawDir, "rev_jump_s10.png");

      // Backward scrub to Step 4 -> verify H_E restored & canvas identical to direct Step 4
      await rows.nth(4).click();
      await waitForSettledScene(page, 850);
      const cPyrS4Back = await canvas.screenshot({ type: "png" });
      const visPyrS4Back = (await visiblePointLabelIds(page)).map((x) => x.id);
      await captureRaw(page, rawDir, "pyr_s4_restored.png");
      await captureRaw(page, rawDir, "rev_back_s4.png");

      // Autoplay -> Pause -> Resume test from Step 0
      await rows.nth(0).click();
      await waitForSettledScene(page, 400);
      const stepBeforePlay = (await page.locator("#pa-counter").innerText()).trim();
      await page.locator("#pa-play").click();
      await page.waitForTimeout(1600);
      await page.locator("#pa-play").click(); // Pause
      await page.waitForTimeout(250);
      const stepAfterPause = (await page.locator("#pa-counter").innerText()).trim();
      await captureRaw(page, rawDir, "rev_play_paused.png");

      const diffFwd = comparePngMeanAbsDiff(cPyrS4Direct, cPyrS10);
      const diffBack = comparePngMeanAbsDiff(cPyrS4Direct, cPyrS4Back);
      behavioralChecks.pyr_13_lifecycle_and_reversibility = {
        h_e_visible_at_s4: visPyrS4.includes("H_E"),
        h_e_hidden_at_s10: !visPyrS10.includes("H_E"),
        h_e_restored_on_back: visPyrS4Back.includes("H_E"),
        canvas_diff_forward: diffFwd,
        canvas_diff_backward_vs_direct: diffBack,
        autoplay_step_before: stepBeforePlay,
        autoplay_step_after_pause: stepAfterPause,
        passed: visPyrS4.includes("H_E") && !visPyrS10.includes("H_E") && visPyrS4Back.includes("H_E") && diffFwd > 0.002 && diffBack <= 0.005,
      };
    }

    // 2A.2 Cylinder cutting plane + chord helper lifecycle (CPPFV_IH_11_CYL_3GOAL)
    {
      const env11 = envById.get("CPPFV_IH_11_CYL_3GOAL");
      await openEnvelope(page, (e) => { activeEnvelope = e; }, env11);
      const rows = page.locator("#dock-steps-ul .step-row");
      const canvas = page.locator(".geo3d-canvas canvas").first();

      await rows.nth(2).click();
      await waitForSettledScene(page, 700);
      await captureRaw(page, rawDir, "cyl_s2_before.png");

      await rows.nth(4).click();
      await waitForSettledScene(page, 850);
      const cCylS4 = await canvas.screenshot({ type: "png" });
      const visCylS4 = (await visiblePointLabelIds(page)).map((x) => x.id);
      await captureRaw(page, rawDir, "cyl_s4_active.png");

      await rows.nth(6).click();
      await waitForSettledScene(page, 850);
      const cCylS6 = await canvas.screenshot({ type: "png" });
      const visCylS6 = (await visiblePointLabelIds(page)).map((x) => x.id);
      await captureRaw(page, rawDir, "cyl_s6_retired.png");

      await rows.nth(4).click();
      await waitForSettledScene(page, 850);
      const cCylS4Back = await canvas.screenshot({ type: "png" });
      const visCylS4Back = (await visiblePointLabelIds(page)).map((x) => x.id);
      await captureRaw(page, rawDir, "cyl_s4_restored.png");

      const diffF = comparePngMeanAbsDiff(cCylS4, cCylS6);
      const diffB = comparePngMeanAbsDiff(cCylS4, cCylS4Back);
      behavioralChecks.cyl_11_lifecycle = {
        k_visible_at_s4: visCylS4.includes("H_H"),
        k_hidden_at_s6: !visCylS6.includes("H_H"),
        k_restored_on_back: visCylS4Back.includes("H_H"),
        canvas_diff_forward: diffF,
        canvas_diff_backward: diffB,
        passed: visCylS4.includes("H_H") && !visCylS6.includes("H_H") && visCylS4Back.includes("H_H") && diffF > 0.002 && diffB <= 0.005,
      };
    }

    // 2A.3 Cone circumsphere + cross-goal (CPPFV_IH_10) & Cone parallel section (CPPFV_IH_17)
    {
      const env10 = envById.get("CPPFV_IH_10_CONE_MG_CIRCUM_SEC");
      await openEnvelope(page, (e) => { activeEnvelope = e; }, env10);
      const rows10 = page.locator("#dock-steps-ul .step-row");
      const c10 = page.locator(".geo3d-canvas canvas").first();

      await rows10.nth(3).click();
      await waitForSettledScene(page, 700);
      await captureRaw(page, rawDir, "cone_circ_s3_before.png");

      await rows10.nth(4).click();
      await waitForSettledScene(page, 1450);
      const b10S4 = await c10.screenshot({ type: "png" });
      await captureRaw(page, rawDir, "cone_circ_s4_active.png");

      await rows10.nth(6).click();
      await waitForSettledScene(page, 900);
      const b10S6 = await c10.screenshot({ type: "png" });
      await captureRaw(page, rawDir, "cone_circ_s6_retired.png");

      await rows10.nth(4).click();
      await waitForSettledScene(page, 1450);
      const b10S4Back = await c10.screenshot({ type: "png" });
      await captureRaw(page, rawDir, "cone_circ_s4_restored.png");

      behavioralChecks.cone_10_lifecycle = {
        diff_fwd: comparePngMeanAbsDiff(b10S4, b10S6),
        diff_back: comparePngMeanAbsDiff(b10S4, b10S4Back),
        passed: comparePngMeanAbsDiff(b10S4, b10S6) > 0.002 && comparePngMeanAbsDiff(b10S4, b10S4Back) <= 0.005,
      };

      const env17 = envById.get("CPPFV_IH_17_CONE_SIMILAR_MG");
      await openEnvelope(page, (e) => { activeEnvelope = e; }, env17);
      const rows17 = page.locator("#dock-steps-ul .step-row");
      const c17 = page.locator(".geo3d-canvas canvas").first();

      await rows17.nth(2).click();
      await waitForSettledScene(page, 700);
      await captureRaw(page, rawDir, "cone_par_s2_before.png");

      await rows17.nth(3).click();
      await waitForSettledScene(page, 850);
      const b17S3 = await c17.screenshot({ type: "png" });
      await captureRaw(page, rawDir, "cone_par_s3_active.png");

      await rows17.nth(5).click();
      await waitForSettledScene(page, 850);
      const b17S5 = await c17.screenshot({ type: "png" });
      await captureRaw(page, rawDir, "cone_par_s5_retired.png");

      await rows17.nth(3).click();
      await waitForSettledScene(page, 850);
      const b17S3Back = await c17.screenshot({ type: "png" });
      await captureRaw(page, rawDir, "cone_par_s3_restored.png");

      behavioralChecks.cone_17_cutting_plane_lifecycle = {
        diff_fwd: comparePngMeanAbsDiff(b17S3, b17S5),
        diff_back: comparePngMeanAbsDiff(b17S3, b17S3Back),
        passed: comparePngMeanAbsDiff(b17S3, b17S5) > 0.002 && comparePngMeanAbsDiff(b17S3, b17S3Back) <= 0.005,
      };
    }

    // 2B. Dihedral finite rays & M perpendicular witness without (alpha)/d/d' overlap
    {
      for (const [cid, outName] of [
        ["S2_17_prism_eqtri23_dihedral_ApBC_ABC", "dih_s2_17_hires.png"],
        ["CPPFV_IH_05_PRISM_DIHEDRAL", "dih_ih05_hires.png"],
        ["CPPFV_IH_16_PYR_DIHEDRAL_OBTUSE", "dih_ih16_obtuse_hires.png"],
      ]) {
        const env = envById.get(cid);
        await openEnvelope(page, (e) => { activeEnvelope = e; }, env);
        const rows = page.locator("#dock-steps-ul .step-row");
        const n = await rows.count();
        await rows.nth(Math.max(0, n - 1)).click();
        await waitForSettledScene(page, 850);
        const vis = await visiblePointLabelIds(page);
        const labelTexts = vis.map((x) => x.text);
        const hasOverlap = vis.some((x) => ["pl_dihedral", "ray_p1", "ray_p2"].includes(x.id)) || labelTexts.includes("(α)");
        await captureRaw(page, rawDir, outName);
        behavioralChecks[`dihedral_${cid}`] = {
          visible_labels: labelTexts,
          superseded_or_alpha_overlap_seen: hasOverlap,
          passed: !hasOverlap,
        };
      }
    }

    // 2C. Multi-goal & Multi-plan switch (CPPFV_IH_14_CUBOID_3GOAL)
    {
      const env14 = envById.get("CPPFV_IH_14_CUBOID_3GOAL");
      await openEnvelope(page, (e) => { activeEnvelope = e; }, env14);
      const rows14 = page.locator("#dock-steps-ul .step-row");
      const c14 = page.locator(".geo3d-canvas canvas").first();
      await rows14.nth(3).click();
      await waitForSettledScene(page, 700);
      const b14G1 = await c14.screenshot({ type: "png" });
      await captureRaw(page, rawDir, "mg_14_g1_s3.png");

      await rows14.nth(6).click();
      await waitForSettledScene(page, 700);
      await captureRaw(page, rawDir, "mg_14_g2_s6.png");

      await rows14.nth(7).click();
      await waitForSettledScene(page, 700);
      await captureRaw(page, rawDir, "mg_14_g3_s7.png");

      await page.locator('[data-testid="construction-plan-switcher"]').hover();
      await page.waitForTimeout(200);
      await page.locator('[data-testid="plan-switcher-next"]').click();
      await waitForSettledScene(page, 800);
      const indP2 = (await page.locator('[data-testid="plan-switcher-indicator"]').innerText()).trim();
      await captureRaw(page, rawDir, "mg_14_plan2.png");

      await page.locator('[data-testid="plan-switcher-prev"]').click();
      await waitForSettledScene(page, 800);
      const indP1Back = (await page.locator('[data-testid="plan-switcher-indicator"]').innerText()).trim();
      const rBack = page.locator("#dock-steps-ul .step-row");
      await rBack.nth(3).click();
      await waitForSettledScene(page, 700);
      const b14G1Back = await c14.screenshot({ type: "png" });

      behavioralChecks.multigoal_multiplan_14 = {
        indicator_p2: indP2,
        indicator_p1_back: indP1Back,
        plan1_g1_diff_after_switch: comparePngMeanAbsDiff(b14G1, b14G1Back),
        passed: indP2.startsWith("Cách 2/") && indP1Back.startsWith("Cách 1/") && comparePngMeanAbsDiff(b14G1, b14G1Back) <= 0.005,
      };
    }

    // 2D. 3-tier language + "Xem giải thích" collapse/expand + Official Sample circumsphere settled step
    {
      const env04 = envById.get("CPPFV_IH_04_PYR_CIRCUM_RTRI");
      await openEnvelope(page, (e) => { activeEnvelope = e; }, env04);
      const rows04 = page.locator("#dock-steps-ul .step-row");
      await rows04.nth(5).click();
      await waitForSettledScene(page, 700);
      const toggleOnSimple = await page.locator("button.step-evidence-toggle").count();
      await captureRaw(page, rawDir, "tier_ih04_s5_simple.png");

      await rows04.nth(6).click();
      await waitForSettledScene(page, 750);
      const toggleBeforeClick = (await page.locator("button.step-evidence-toggle").first().innerText()).trim();
      await page.locator("button.step-evidence-toggle").first().click();
      await page.waitForTimeout(250);
      const toggleAfterClick = (await page.locator("button.step-evidence-toggle").first().innerText()).trim();
      const drawerCount = await page.locator(".step-evidence-drawer").count();
      await captureRaw(page, rawDir, "tier_ih04_s6_expanded.png");

      const env08 = envById.get("CPPFV_IH_08_PYR_RATIO_SEC");
      await openEnvelope(page, (e) => { activeEnvelope = e; }, env08);
      const rows08 = page.locator("#dock-steps-ul .step-row");
      await rows08.nth(4).click();
      await waitForSettledScene(page, 750);
      if ((await page.locator("button.step-evidence-toggle").count()) > 0) {
        await page.locator("button.step-evidence-toggle").first().click();
        await page.waitForTimeout(250);
      }
      await captureRaw(page, rawDir, "tier_ih08_expanded.png");

      // Official sample circumsphere settled (chop-mat-cau-ngoai-tiep sphere row)
      const envSamp = envById.get("chop-mat-cau-ngoai-tiep");
      await openEnvelope(page, (e) => { activeEnvelope = e; }, envSamp);
      const rowsS = page.locator("#dock-steps-ul .step-row");
      const sphSampRow = page.locator("#dock-steps-ul .step-row", { hasText: /Dựng \(S\)/i });
      if ((await sphSampRow.count()) > 0) {
        await sphSampRow.first().click();
      } else {
        const sCount = await rowsS.count();
        await rowsS.nth(Math.max(0, sCount - 3)).click();
      }
      await waitForSettledScene(page, 1450);
      await captureRaw(page, rawDir, "sample_circ_settled.png");

      behavioralChecks.three_tier_language_ui = {
        simple_step_no_toggle: toggleOnSimple === 0,
        substantive_step_toggle_initial: toggleBeforeClick,
        substantive_step_toggle_expanded: toggleAfterClick,
        drawer_count: drawerCount,
        passed: toggleOnSimple === 0 && toggleBeforeClick === "Xem giải thích" && toggleAfterClick === "Thu gọn" && drawerCount > 0,
      };
    }

    await ctx.close();

    // PART 3: LIVE TEACHER STEP EDITOR + PREMISE MUTATION + INVALID 422 + STUDENT RBAC 403
    console.log("[PART 3] Verifying Teacher/Student Step Editor RBAC & VACL safety...");
    {
      workerClient = new AsgiWorkerClient();
      await workerClient.waitReady();
      authRole = "teacher";
      const tCtx = await browser.newContext({ viewport: { width: 1280, height: 800 }, deviceScaleFactor: 1, ignoreHTTPSErrors: true });
      await installRoute(tCtx);
      const tPage = await tCtx.newPage();
      const tConErr = [];
      const tPageErr = [];
      const capturedEditResponses = [];
      tPage.on("console", (m) => { if (m.type() === "error") tConErr.push(m.text()); });
      tPage.on("pageerror", (e) => tPageErr.push(String(e)));
      tPage.on("response", async (resp) => {
        try {
          if (new URL(resp.url()).pathname === "/api/simulation/steps/edit") {
            capturedEditResponses.push({ status: resp.status(), body: await resp.json() });
          }
        } catch {}
      });

      const envSample = envById.get("chop-thiet-dien-ba-diem");
      await openEnvelope(tPage, (e) => { activeEnvelope = e; }, envSample);
      await tPage.waitForSelector("#dock-steps-ul .step-row .step-edit-pencil-btn", { timeout: 10000 });
      await tPage.waitForTimeout(250);

      const matchedRow = tPage.locator("#dock-steps-ul .step-row", { hasText: /trung điểm M|điểm M/i }).first();
      const stepAttr = await matchedRow.getAttribute("data-step");
      const stepRow = tPage.locator(`.step-row[data-step="${stepAttr}"]`);

      // 1) Equivalent premise-preserving edit (SM/SA = 1/2)
      await stepRow.hover();
      await stepRow.locator(".step-edit-pencil-btn").click();
      await tPage.waitForSelector("textarea.step-edit-textarea", { timeout: 5000 });
      await tPage.locator("textarea.step-edit-textarea").fill("Lấy điểm M thuộc SA sao cho SM/SA = 1/2");
      await tPage.locator("button.step-edit-btn--run").click();
      await tPage.waitForFunction(({ idx }) => !document.querySelector(`.step-row[data-step="${idx}"] form`), { idx: stepAttr }, { timeout: 15000 });
      await tPage.waitForTimeout(300);
      const updatedTitle = (await stepRow.locator(".step-title").innerText()).replace(/\s+/g, " ").trim();
      await captureRaw(tPage, rawDir, "teacher_equiv_committed.png");

      // 2) Premise-mutating edit (SM/SA = 1/4)
      await stepRow.hover();
      await stepRow.locator(".step-edit-pencil-btn").click();
      await tPage.waitForSelector("textarea.step-edit-textarea", { timeout: 5000 });
      await tPage.locator("textarea.step-edit-textarea").fill("Lấy điểm M thuộc SA sao cho SM/SA = 1/4");
      await tPage.locator("button.step-edit-btn--run").click();
      await tPage.waitForSelector('.step-edit-error[role="alert"]', { timeout: 10000 });
      await tPage.waitForTimeout(200);
      await captureRaw(tPage, rawDir, "teacher_premise_mutated.png");
      await tPage.locator("button.step-edit-btn--cancel").click();

      const dbSnap = await workerClient.dbSummary();

      // 3) Invalid geometric edit (SZ)
      await stepRow.hover();
      await stepRow.locator(".step-edit-pencil-btn").click();
      await tPage.waitForSelector("textarea.step-edit-textarea", { timeout: 5000 });
      await tPage.locator("textarea.step-edit-textarea").fill("Lấy điểm M thuộc SZ sao cho SM/SZ = 1/2");
      await tPage.locator("button.step-edit-btn--run").click();
      await tPage.waitForSelector('.step-edit-error[role="alert"]', { timeout: 10000 });
      const errAlertText = (await tPage.locator('.step-edit-error[role="alert"]').innerText()).trim();
      await captureRaw(tPage, rawDir, "teacher_invalid_rejected.png");
      await tPage.locator("button.step-edit-btn--cancel").click();

      const studentProbe = await workerClient.request(
        "POST",
        "/api/simulation/steps/edit",
        {
          session_id: "cppfv-rbac-student-check",
          problem_key: "chop-thiet-dien-ba-diem",
          step_id: "step_0",
          step_index: 0,
          previous_instruction: "",
          edited_instruction: "Lấy điểm M thuộc SA sao cho SM/SA = 1/3",
          scene3d: envSample.scene3d,
        },
        {},
        "student",
      );

      await tCtx.close();
      const unexpectedTConErr = tConErr.filter((txt) => !/400|422|Failed to load resource/i.test(txt));
      const equivResp = capturedEditResponses.find((r) => r.body?.edit_semantic_class === "METHOD_EQUIVALENT_VALID")?.body || {};
      const mutResp = capturedEditResponses.find((r) => r.body?.edit_semantic_class === "PREMISE_MUTATING_EXPLORATORY")?.body || {};
      const mutRow = (dbSnap.feedback_rows || []).find((r) => String(r.corrected_step || "").includes("1/4")) || {};
      behavioralChecks.teacher_step_editor_and_rbac = {
        edited_step_index: Number(stepAttr),
        valid_edit_committed_ok: updatedTitle.length > 0 && equivResp.feedback_status === "GEOMETRY_VERIFIED",
        premise_mutation_isolated_ok:
          mutResp.edit_semantic_class === "PREMISE_MUTATING_EXPLORATORY" &&
          mutResp.premise_preserved === false &&
          mutRow.user_acceptance_status === "EXPLORATORY_PREMISE_MUTATED" &&
          mutRow.dataset_eligibility === "INELIGIBLE_PREMISE_MUTATED",
        invalid_edit_rejected_ok: errAlertText.length > 0,
        student_api_forbidden_status: studentProbe.status,
        student_rbac_403_ok: studentProbe.status === 403,
        console_error_count: unexpectedTConErr.length,
        page_error_count: tPageErr.length,
      };
      behavioralChecks.teacher_step_editor_and_rbac.passed =
        behavioralChecks.teacher_step_editor_and_rbac.valid_edit_committed_ok &&
        behavioralChecks.teacher_step_editor_and_rbac.premise_mutation_isolated_ok &&
        behavioralChecks.teacher_step_editor_and_rbac.invalid_edit_rejected_ok &&
        behavioralChecks.teacher_step_editor_and_rbac.student_rbac_403_ok &&
        unexpectedTConErr.length === 0 &&
        tPageErr.length === 0;
    }
  } finally {
    if (workerClient) await workerClient.close();
    await browser.close();
  }

  // PART 4: COMPOSE 19 CURATED PNGs (<=24, <20 MiB) & WRITE MANIFEST
  const composeSpecPath = path.join(CPPFV_WORK, "compose_spec.json");
  const composeSpec = {
    raw_dir: rawDir,
    visual_dir: visDir,
    items: [
      {
        out_name: "01_lifecycle_pyramid_3goal_sheet.png",
        kind: "grid",
        cols: 2,
        rows: 2,
        header: "CPPFV_IH_13_PYR_3GOAL_FULL — Auxiliary Lifecycle & Reversibility",
        tag: "lifecycle_pyramid",
        category: "lifecycle_reversibility",
        case_ids: ["CPPFV_IH_13_PYR_3GOAL_FULL"],
        note: "Pyramid 3-goal: (a) before aux s2, (b) active EH helper s4, (c) circumsphere s10 helpers retired, (d) back s4 restored",
        tiles: [
          { src: "pyr_s2_before.png", caption: "Step 2: Before auxiliary helper (solid closed)" },
          { src: "pyr_s4_active.png", caption: "Step 4: Active helper EH ⊥ KF (q1)" },
          { src: "pyr_s10_retired.png", caption: "Step 10: Circumsphere settled — q1/axis helpers retired" },
          { src: "pyr_s4_restored.png", caption: "Backward scrub -> Step 4: EH restored identically" },
        ],
      },
      {
        out_name: "02_lifecycle_cylinder_cutting_sheet.png",
        kind: "grid",
        cols: 2,
        rows: 2,
        header: "CPPFV_IH_11_CYL_3GOAL — Cutting Plane & Chord Helper Lifecycle",
        tag: "lifecycle_cylinder",
        category: "lifecycle_reversibility",
        case_ids: ["CPPFV_IH_11_CYL_3GOAL"],
        note: "Cylinder 3-goal: (a) closed s2, (b) active (PQR)+HK s4, (c) s6 pl_sec & HK retired, (d) back s4 restored",
        tiles: [
          { src: "cyl_s2_before.png", caption: "Step 2: Before cutting plane & chord helper" },
          { src: "cyl_s4_active.png", caption: "Step 4: Active cutting plane (PQR) + chord helper HK" },
          { src: "cyl_s6_retired.png", caption: "Step 6: Cutting plane & HK retired on q3 readout" },
          { src: "cyl_s4_restored.png", caption: "Backward scrub -> Step 4: (PQR) & HK restored" },
        ],
      },
      {
        out_name: "03_lifecycle_cone_circ_sec_sheet.png",
        kind: "grid",
        cols: 2,
        rows: 2,
        header: "CPPFV_IH_10_CONE_MG_CIRCUM_SEC — Cone Circumsphere & Cross-Goal Retirement",
        tag: "lifecycle_cone_circ",
        category: "lifecycle_reversibility",
        case_ids: ["CPPFV_IH_10_CONE_MG_CIRCUM_SEC"],
        note: "Cone circumsphere + section: before -> active bisector/radius helpers -> retired for q2 section -> restored",
        tiles: [
          { src: "cone_circ_s3_before.png", caption: "Step 3: Before circumsphere helpers" },
          { src: "cone_circ_s4_active.png", caption: "Step 4: Active circumsphere & generatrix/bisector helpers" },
          { src: "cone_circ_s6_retired.png", caption: "Step 6: q2 section active — circumsphere helpers retired" },
          { src: "cone_circ_s4_restored.png", caption: "Backward scrub -> Step 4: Helpers restored" },
        ],
      },
      {
        out_name: "04_lifecycle_cone_parallel_sec_sheet.png",
        kind: "grid",
        cols: 2,
        rows: 2,
        header: "CPPFV_IH_17_CONE_SIMILAR_MG — Cutting Plane (P) Lifecycle",
        tag: "lifecycle_cone_par",
        category: "lifecycle_reversibility",
        case_ids: ["CPPFV_IH_17_CONE_SIMILAR_MG"],
        note: "Cone parallel section: before -> (P) active -> (P) retired after section/similar cone -> restored on scrub back",
        tiles: [
          { src: "cone_par_s2_before.png", caption: "Step 2: Closed cone before cutting plane (P)" },
          { src: "cone_par_s3_active.png", caption: "Step 3: Active cutting plane (P) // đáy" },
          { src: "cone_par_s5_retired.png", caption: "Step 5: Extended plane (P) retired after section formed" },
          { src: "cone_par_s3_restored.png", caption: "Backward scrub -> Step 3: Cutting plane (P) restored" },
        ],
      },
      {
        out_name: "05_dihedral_s2_17_prism_hires.png",
        kind: "hires",
        src: "dih_s2_17_hires.png",
        tag: "dihedral_s2_17",
        category: "dihedral_witness",
        case_ids: ["S2_17_prism_eqtri23_dihedral_ApBC_ABC"],
        note: "S2_17 Step 4: finite rays MA', MA with M right-angle markers; pl_dihedral/ray_p1/ray_p2 suppressed cleanly",
      },
      {
        out_name: "06_dihedral_ih05_prism_hires.png",
        kind: "hires",
        src: "dih_ih05_hires.png",
        tag: "dihedral_ih05",
        category: "dihedral_witness",
        case_ids: ["CPPFV_IH_05_PRISM_DIHEDRAL"],
        note: "CPPFV_IH_05 Step 4: prism dihedral rays HM', HM with H right-angle witness, zero (alpha)/d/d' overlap",
      },
      {
        out_name: "07_dihedral_ih16_obtuse_pyr_hires.png",
        kind: "hires",
        src: "dih_ih16_obtuse_hires.png",
        tag: "dihedral_ih16",
        category: "dihedral_witness",
        case_ids: ["CPPFV_IH_16_PYR_DIHEDRAL_OBTUSE"],
        note: "CPPFV_IH_16 Step 4: rhombus pyramid dihedral angle [(SAB),(SDA)]",
      },
      {
        out_name: "08_multigoal_multiplan_cuboid_sheet.png",
        kind: "grid",
        cols: 2,
        rows: 2,
        header: "CPPFV_IH_14_CUBOID_3GOAL — Multi-Goal Isolation & Multi-Plan Switch",
        tag: "multigoal_multiplan",
        category: "multigoal_multiplan",
        case_ids: ["CPPFV_IH_14_CUBOID_3GOAL"],
        note: "3-goal cuboid: Goal 1 (MP'), Goal 2 (proj MP), Goal 3 (MM'), and Plan 2 switch indicator Cách 2/3",
        tiles: [
          { src: "mg_14_g1_s3.png", caption: "Goal 1 (Step 3): Segment MP'" },
          { src: "mg_14_g2_s6.png", caption: "Goal 2 (Step 6): Projection MP on (MNPQ)" },
          { src: "mg_14_g3_s7.png", caption: "Goal 3 (Step 7): Height MM' + q2 helpers retired" },
          { src: "mg_14_plan2.png", caption: "Switched to Plan 2 (Cách 2/3) cleanly" },
        ],
      },
      {
        out_name: "09_3tier_language_collapsed_vs_expanded_sheet.png",
        kind: "grid",
        cols: 2,
        rows: 1,
        header: "CPPFV_IH_04_PYR_CIRCUM_RTRI — Selective Cấp 3 Trigger & Non-Paraphrase",
        tag: "three_tier_language",
        category: "language_policy",
        case_ids: ["CPPFV_IH_04_PYR_CIRCUM_RTRI"],
        note: "Left: Step 5 midpoint has no unnecessary 'Xem giải thích'. Right: Step 6 bisector has Cấp 2 + expanded Cấp 3 drawer.",
        tiles: [
          { src: "tier_ih04_s5_simple.png", caption: "Step 5 (Simple): Concise Cấp 1 — no unnecessary 'Xem giải thích'" },
          { src: "tier_ih04_s6_expanded.png", caption: "Step 6 (Substantive): Cấp 1 + Cấp 2 + Cấp 3 'Xem giải thích' expanded" },
        ],
      },
      {
        out_name: "10_3tier_language_ih08_ratio_sec_expanded.png",
        kind: "hires",
        src: "tier_ih08_expanded.png",
        tag: "three_tier_ih08",
        category: "language_policy",
        case_ids: ["CPPFV_IH_08_PYR_RATIO_SEC"],
        note: "CPPFV_IH_08 ratio section with Cấp 3 'Xem giải thích' expanded and clean non-boilerplate copy",
      },
      {
        out_name: "11_sample_vs_generated_dihedral_parity_sheet.png",
        kind: "grid",
        cols: 2,
        rows: 1,
        header: "Official Sample vs Generated Dihedral Presentation Parity",
        tag: "parity_dihedral",
        category: "sample_parity",
        case_ids: ["goc-nhi-dien-hai-mat-phang", "CPPFV_IH_03_PYR_DIHEDRAL_ACUTE"],
        note: "Visual & UI contract parity between static official dihedral sample and dynamically generated holdout dihedral",
        tiles: [
          { src: "smoke_goc-nhi-dien-hai-mat-phang.png", caption: "Official Sample: goc-nhi-dien-hai-mat-phang" },
          { src: "smoke_CPPFV_IH_03_PYR_DIHEDRAL_ACUTE.png", caption: "Generated Holdout: CPPFV_IH_03_PYR_DIHEDRAL_ACUTE" },
        ],
      },
      {
        out_name: "12_sample_vs_generated_circumsphere_parity_sheet.png",
        kind: "grid",
        cols: 2,
        rows: 1,
        header: "Official Sample vs Generated Circumsphere Presentation Parity",
        tag: "parity_circumsphere",
        category: "sample_parity",
        case_ids: ["chop-mat-cau-ngoai-tiep", "CPPFV_IH_04_PYR_CIRCUM_RTRI"],
        note: "Settled circumsphere with auxiliary planes/axes hidden identically across sample and generated scenes",
        tiles: [
          { src: "sample_circ_settled.png", caption: "Official Sample: chop-mat-cau-ngoai-tiep (settled)" },
          { src: "smoke_CPPFV_IH_04_PYR_CIRCUM_RTRI.png", caption: "Generated Holdout: CPPFV_IH_04_PYR_CIRCUM_RTRI (settled)" },
        ],
      },
      {
        out_name: "13_reversibility_random_jump_autoplay_proof.png",
        kind: "grid",
        cols: 2,
        rows: 2,
        header: "Reversibility Matrix: Forward -> Jump -> Autoplay/Pause -> Back",
        tag: "reversibility_matrix",
        category: "lifecycle_reversibility",
        case_ids: ["CPPFV_IH_13_PYR_3GOAL_FULL"],
        note: "Deterministic state after forward stepping, jump to s10, autoplay+pause, and backward scrub to s4",
        tiles: [
          { src: "rev_s0_fwd.png", caption: "Forward playback start: Step 0 base triangle" },
          { src: "rev_play_paused.png", caption: "Autoplay -> Paused mid-sequence cleanly" },
          { src: "rev_jump_s10.png", caption: "Random jump -> Step 10 settled sphere" },
          { src: "rev_back_s4.png", caption: "Scrub backward -> Step 4 (pixel-consistent with direct s4)" },
        ],
      },
      {
        out_name: "14_teacher_editor_equiv_committed_hires.png",
        kind: "hires",
        src: "teacher_equiv_committed.png",
        tag: "teacher_equiv",
        category: "rbac_step_editor",
        case_ids: ["chop-thiet-dien-ba-diem"],
        note: "Live Teacher Step Editor: equivalent edit SM/SA = 1/2 verified (GEOMETRY_VERIFIED) and committed in UI",
      },
      {
        out_name: "15_teacher_premise_mutation_isolated_hires.png",
        kind: "hires",
        src: "teacher_premise_mutated.png",
        tag: "teacher_premise_mutated",
        category: "rbac_step_editor",
        case_ids: ["chop-thiet-dien-ba-diem"],
        note: "Live Teacher Step Editor: premise-mutating SM/SA = 1/4 isolated (INELIGIBLE_PREMISE_MUTATED), original premise preserved",
      },
      {
        out_name: "16_teacher_invalid_rejected_hires.png",
        kind: "hires",
        src: "teacher_invalid_rejected.png",
        tag: "teacher_invalid",
        category: "rbac_step_editor",
        case_ids: ["chop-thiet-dien-ba-diem"],
        note: "Live Teacher Step Editor: invalid instruction SZ rejected inline with HTTP 422 alert",
      },
      {
        out_name: "17_holdout_gallery_part1_sheet.png",
        kind: "grid",
        cols: 3,
        rows: 2,
        tile_w: 500,
        tile_h: 312,
        header: "Internal Holdout Visual Gallery (Cases 01–06)",
        tag: "holdout_gallery_1",
        category: "internal_holdout",
        case_ids: [
          "CPPFV_IH_01_OBLIQUE_PYR_DPP",
          "CPPFV_IH_02_PYR_ALP_RATIO",
          "CPPFV_IH_03_PYR_DIHEDRAL_ACUTE",
          "CPPFV_IH_04_PYR_CIRCUM_RTRI",
          "CPPFV_IH_05_PRISM_DIHEDRAL",
          "CPPFV_IH_06_PRISM_OBLIQUE_SEC",
        ],
        note: "Final-step Browser captures of Holdout cases 01-06 as Student",
        tiles: [
          { src: "smoke_CPPFV_IH_01_OBLIQUE_PYR_DPP.png", caption: "IH_01: Oblique pyramid d(P,plane)" },
          { src: "smoke_CPPFV_IH_02_PYR_ALP_RATIO.png", caption: "IH_02: Ratio line-plane angle" },
          { src: "smoke_CPPFV_IH_03_PYR_DIHEDRAL_ACUTE.png", caption: "IH_03: Acute dihedral" },
          { src: "smoke_CPPFV_IH_04_PYR_CIRCUM_RTRI.png", caption: "IH_04: Circumsphere (right triangle)" },
          { src: "smoke_CPPFV_IH_05_PRISM_DIHEDRAL.png", caption: "IH_05: Prism dihedral" },
          { src: "smoke_CPPFV_IH_06_PRISM_OBLIQUE_SEC.png", caption: "IH_06: Oblique prism section" },
        ],
      },
      {
        out_name: "18_holdout_gallery_part2_sheet.png",
        kind: "grid",
        cols: 3,
        rows: 2,
        tile_w: 500,
        tile_h: 312,
        header: "Internal Holdout Visual Gallery (Cases 07–12)",
        tag: "holdout_gallery_2",
        category: "internal_holdout",
        case_ids: [
          "CPPFV_IH_07_CUBE_PAR_SEC",
          "CPPFV_IH_08_PYR_RATIO_SEC",
          "CPPFV_IH_09_SKEW_MULTIPLAN",
          "CPPFV_IH_10_CONE_MG_CIRCUM_SEC",
          "CPPFV_IH_11_CYL_3GOAL",
          "CPPFV_IH_12_SPHERE_MG",
        ],
        note: "Final-step Browser captures of Holdout cases 07-12 as Student",
        tiles: [
          { src: "smoke_CPPFV_IH_07_CUBE_PAR_SEC.png", caption: "IH_07: Cube parallel section" },
          { src: "smoke_CPPFV_IH_08_PYR_RATIO_SEC.png", caption: "IH_08: Pyramid ratio section" },
          { src: "smoke_CPPFV_IH_09_SKEW_MULTIPLAN.png", caption: "IH_09: Skew multi-plan (0 UI leak)" },
          { src: "smoke_CPPFV_IH_10_CONE_MG_CIRCUM_SEC.png", caption: "IH_10: Cone circumsphere + sec" },
          { src: "smoke_CPPFV_IH_11_CYL_3GOAL.png", caption: "IH_11: Cylinder 3-goal" },
          { src: "smoke_CPPFV_IH_12_SPHERE_MG.png", caption: "IH_12: Sphere multi-goal" },
        ],
      },
      {
        out_name: "19_holdout_gallery_part3_sheet.png",
        kind: "grid",
        cols: 3,
        rows: 2,
        tile_w: 500,
        tile_h: 312,
        header: "Internal Holdout Visual Gallery (Cases 13–17 & Reg Dihedral)",
        tag: "holdout_gallery_3",
        category: "internal_holdout",
        case_ids: [
          "CPPFV_IH_13_PYR_3GOAL_FULL",
          "CPPFV_IH_14_CUBOID_3GOAL",
          "CPPFV_IH_15_SHARED_AUX_REUSE",
          "CPPFV_IH_16_PYR_DIHEDRAL_OBTUSE",
          "CPPFV_IH_17_CONE_SIMILAR_MG",
          "S2_17_prism_eqtri23_dihedral_ApBC_ABC",
        ],
        note: "Final-step Browser captures of Holdout cases 13-17 + S2_17 dihedral reference",
        tiles: [
          { src: "smoke_CPPFV_IH_13_PYR_3GOAL_FULL.png", caption: "IH_13: Pyramid 3-goal full" },
          { src: "smoke_CPPFV_IH_14_CUBOID_3GOAL.png", caption: "IH_14: Cuboid 3-goal" },
          { src: "smoke_CPPFV_IH_15_SHARED_AUX_REUSE.png", caption: "IH_15: Shared aux reuse" },
          { src: "smoke_CPPFV_IH_16_PYR_DIHEDRAL_OBTUSE.png", caption: "IH_16: Obtuse dihedral" },
          { src: "smoke_CPPFV_IH_17_CONE_SIMILAR_MG.png", caption: "IH_17: Cone similar + sec" },
          { src: "smoke_S2_17_prism_eqtri23_dihedral_ApBC_ABC.png", caption: "S2_17: Prism dihedral ref" },
        ],
      },
    ],
  };
  fs.writeFileSync(composeSpecPath, JSON.stringify(composeSpec, null, 2) + "\n", "utf-8");

  const compRes = spawnSync(PYTHON_EXE, [COMPOSE_PY, composeSpecPath], { encoding: "utf-8" });
  if (compRes.status !== 0) {
    throw new Error(`compose_cppfv_visuals.py failed (${compRes.status}): ${compRes.stderr}`);
  }
  const composed = JSON.parse(compRes.stdout.trim());

  const allCasesOk =
    caseResults.length === allEnvs.length &&
    caseResults.every(
      (r) =>
        r.webgl_ready &&
        r.canvas_non_blank_final &&
        r.student_pencil_hidden &&
        r.yellow_goal_summary_count === 0 &&
        r.dom_conclusion_hits === 0 &&
        r.console_error_count === 0 &&
        r.page_error_count === 0 &&
        !r.dom_has_boilerplate &&
        r.dom_answer_leaks.length === 0 &&
        r.dom_machine_id_leaks.length === 0,
    );
  const allBehaviorsOk = Object.values(behavioralChecks).every((v) => v && v.passed === true);

  const manifest = {
    schema_version: "cppfv-screenshot-manifest/1",
    generated_at_utc: new Date().toISOString(),
    served_dist_rel: "<WT01>/frontend/dist",
    zero_ports_opened: true,
    smoke_total_cases: caseResults.length,
    smoke_all_passed: allCasesOk,
    behavioral_checks_passed: allBehaviorsOk,
    visual_png_count: composed.count,
    visual_total_bytes: composed.total_bytes,
    visual_total_mib: composed.total_mib,
    within_budget: composed.count <= 24 && composed.total_bytes < 20 * 1024 * 1024,
    screenshots: composed.items,
  };
  fs.writeFileSync(path.join(CPPFV_DIR, "SCREENSHOT_MANIFEST.json"), JSON.stringify(manifest, null, 2) + "\n", "utf-8");

  const fullSummary = {
    schema_version: "cppfv-chromium-acceptance/1",
    generated_at_utc: manifest.generated_at_utc,
    served_dist_rel: "<WT01>/frontend/dist",
    zero_ports_opened: true,
    cases_count: caseResults.length,
    counts_by_pool: {
      official_22_samples: sampleEnvs.length,
      regression_33: regEnvs.length,
      diagnostic_old_blind_14: diagEnvs.length,
      internal_holdout_17: ihEnvs.length,
    },
    webgl_ready_count: caseResults.filter((r) => r.webgl_ready).length,
    canvas_non_blank_count: caseResults.filter((r) => r.canvas_non_blank_final).length,
    student_pencil_hidden_all: caseResults.every((r) => r.student_pencil_hidden),
    yellow_goal_summary_absent_all: caseResults.every((r) => r.yellow_goal_summary_count === 0),
    zero_conclusion_labels_dom: caseResults.every((r) => r.dom_conclusion_hits === 0),
    zero_console_errors: caseResults.every((r) => r.console_error_count === 0),
    zero_page_errors: caseResults.every((r) => r.page_error_count === 0),
    all_cases_passed: allCasesOk,
    all_behaviors_passed: allBehaviorsOk,
    behavioral_checks: behavioralChecks,
    visual_budget: { count: composed.count, total_mib: composed.total_mib, within_budget: manifest.within_budget },
    cases: caseResults,
  };
  fs.writeFileSync(summaryPath, JSON.stringify(fullSummary, null, 2) + "\n", "utf-8");

  console.log(
    `CPPFV_CHROMIUM_DONE cases=${caseResults.length} allCasesOk=${allCasesOk} allBehaviorsOk=${allBehaviorsOk} visualPngs=${composed.count} totalMiB=${composed.total_mib}`,
  );
  if (!allCasesOk || !allBehaviorsOk || !manifest.within_budget) {
    console.error("BEHAVIORAL SUMMARY:", JSON.stringify(behavioralChecks, null, 2));
    process.exit(1);
  }
}

run().catch((err) => {
  console.error(err);
  process.exit(1);
});
