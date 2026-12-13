// Zero-port Headless Chromium Acceptance & Visual Proof Suite for GCRPQ.
import { spawn } from "node:child_process";
import crypto from "node:crypto";
import fs from "node:fs";
import { createRequire } from "node:module";
import path from "node:path";
import readline from "node:readline";
import { fileURLToPath } from "node:url";
import zlib from "node:zlib";

const TOOLS_DIR = path.dirname(fileURLToPath(import.meta.url));
const GCRPQ_DIR = path.resolve(TOOLS_DIR, "..");
const WT01_DIR = path.resolve(GCRPQ_DIR, "../../../../..");
const MAIN_ROOT = path.resolve(WT01_DIR, "../../..");
const MAIN_FRONTEND_PKG = path.join(MAIN_ROOT, "frontend", "package.json");
const WT01_DIST_DIR = path.join(WT01_DIR, "frontend", "dist");
const PYTHON_EXE = path.join(MAIN_ROOT, "backend", ".venv", "Scripts", "python.exe");
const WORKER_PY = path.join(TOOLS_DIR, "gcrpq_asgi_step_edit_worker.py");
const GCRPQ_WORK =
  process.env.AXO_GCRPQ_WORK_ROOT ||
  path.resolve(MAIN_ROOT, "..", "..", "axo-storage", "research", "SS2", "gcrpq-working");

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

function sha256File(fp) {
  return crypto.createHash("sha256").update(fs.readFileSync(fp)).digest("hex");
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
  await page.goto("https://gcrpq-preview.invalid/app", { waitUntil: "domcontentloaded", timeout: 25000 });
  const ta = page.locator('textarea[aria-label="Đề bài hình học không gian"]');
  await ta.waitFor({ state: "visible", timeout: 15000 });
  await ta.fill(env.problem_statement || env.title || "Bài toán hình học không gian");
  await page.locator("#btn-composer-send").click();
  await page.waitForSelector('.geo3d[data-webgl-phase="healthy"] .geo3d-canvas canvas, .axo-viewer-recovery-title', {
    timeout: 25000,
  });
}

function findSphereStepIndex(env) {
  const steps = env?.scene3d?.formation?.steps || [];
  const objs = env?.scene3d?.objects || [];
  const ballIds = new Set(objs.filter((o) => o.type === "curved_solid" && o.curved_kind === "ball").map((o) => o.id));
  for (let i = 0; i < steps.length; i++) {
    const cr = steps[i].created_ids || [];
    if (cr.some((id) => ballIds.has(id) || id === "sph_main" || id === "sph_circum")) return i;
  }
  return Math.max(0, steps.length - 1);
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
  await page.waitForFunction(
    () => {
      const st = window.__geo3d_sphere_formation_state;
      return !st || st.ballIds.length === 0 || st.progress >= 0.999;
    },
    null,
    { timeout: 3500 },
  ).catch(() => {});
  await page.waitForTimeout(120);
}

async function run() {
  const envDir = path.join(GCRPQ_WORK, "envelopes");
  const regDoc = JSON.parse(fs.readFileSync(path.join(envDir, "regression_33_envelopes.json"), "utf-8"));
  const blindDoc = JSON.parse(fs.readFileSync(path.join(envDir, "blind_envelopes.json"), "utf-8"));
  const sampleDoc = JSON.parse(fs.readFileSync(path.join(envDir, "official_22_samples.json"), "utf-8"));

  const regEnvs = (regDoc.cases || []).map((e) => ({ ...e, _source_set: "regression_33" }));
  const blindEnvs = (blindDoc.cases || []).map((e) => ({ ...e, _source_set: "blind_14_positive" }));
  const sampleEnvs = (sampleDoc.cases || []).map((e) => ({ ...e, _source_set: "official_sample_22" }));
  const allEnvs = [...regEnvs, ...blindEnvs, ...sampleEnvs];
  const envById = new Map(allEnvs.map((e) => [String(e.gcrpq_meta?.case_id || e.ucp_meta?.case_id), e]));

  const workAllDir = path.join(GCRPQ_WORK, "screenshots", "all");
  const proofDir = path.join(GCRPQ_DIR, "screenshots");
  const outJson = path.join(GCRPQ_WORK, "gcrpq_chromium_report.json");
  fs.mkdirSync(workAllDir, { recursive: true });
  fs.mkdirSync(proofDir, { recursive: true });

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
    const rel = path.relative(GCRPQ_DIR, filePath).replace(/\\/g, "/");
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
    return ctx.route("https://gcrpq-preview.invalid/**", async (route) => {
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
                email: isTeacher ? "teacher-gcrpq@algosim.test" : "student-gcrpq@algosim.test",
                displayName: isTeacher ? "GV GCRPQ" : "HS GCRPQ",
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
    // PART 1: RENDER ALL 69 CASES (33 REGRESSION + 14 BLIND POSITIVE + 22 SAMPLES) AS STUDENT
    const ctx = await browser.newContext({ viewport: { width: 1280, height: 800 }, deviceScaleFactor: 1, ignoreHTTPSErrors: true });
    await installRoute(ctx);
    const page = await ctx.newPage();

    const curatedFinalMap = {
      CPSEQ_CURVED_CYL_1: ["gcrpq_01_cyl_final_no_orphan_no_a.png", "CPSEQ_CURVED_CYL_1 final dimensionless without orphan D"],
      CRPF_GEN_07_CYL_AXIAL_RENAMED: ["gcrpq_02_gen07_cyl_final_no_z.png", "CRPF_GEN_07 dimensionless cylinder without orphan Z"],
      CPSEQ_CURVED_CONE_1: ["gcrpq_03_cone_circumsphere_final.png", "CPSEQ_CURVED_CONE_1 bisector witness + settled circumsphere"],
      S2_17_prism_eqtri23_dihedral_ApBC_ABC: ["gcrpq_04_s2_17_dihedral_final.png", "S2_17 prism dihedral with ray witness"],
      P75_01_dpp_rect_pyr: ["gcrpq_05_p75_01_folded_final.png", "P75_01 folded trailing readout without conclusion header"],
      GCRPQ_BLIND_01_RECT_PYR_NUM: ["gcrpq_06_blind_01_rect_pyr_num.png", "Blind 01 numeric pyramid final"],
      GCRPQ_BLIND_02_ISO_FOOT_CM: ["gcrpq_07_blind_02_iso_foot_cm.png", "Blind 02 isosceles cm unit preserved"],
      GCRPQ_BLIND_05_PRISM_DIHEDRAL_NUM: ["gcrpq_08_blind_05_prism_dihedral_num.png", "Blind 05 numeric prism dihedral witness"],
      GCRPQ_BLIND_11_CONE_MG_NUM: ["gcrpq_09_blind_11_cone_mg_num.png", "Blind 11 multi-goal cone circumsphere"],
      GCRPQ_BLIND_09_CYL_NUM_NO_ORPHAN: ["gcrpq_10_blind_09_cyl_unfolded_step.png", "Blind 09 honest finding: clean cylinder, unfolded 2nd goal"],
    };

    for (const env of allEnvs) {
      const meta = env.gcrpq_meta || env.ucp_meta || {};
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
        family_bucket: meta.family_bucket || ucpMeta.family_bucket || "",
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
        visible_point_labels_final: [],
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
          await page.waitForTimeout(220);
          rec.webgl_ready = (await page.locator(".geo3d").first().getAttribute("data-webgl-phase")) === "healthy";
          const stepRows = page.locator("#dock-steps-ul .step-row");
          rec.step_count_dom = await stepRows.count();
          if (rec.step_count_dom > 0) {
            await stepRows.nth(rec.step_count_dom - 1).click();
            await waitForSettledScene(page, hasAnySphere(env) ? 1450 : 750);
          }
          const cBuf = await page.locator(".geo3d-canvas canvas").first().screenshot({ type: "png" });
          rec.canvas_non_blank_final = Boolean(analyzePngNonBlank(cBuf).non_blank);
          rec.student_pencil_hidden = (await page.locator(".step-edit-pencil-btn").count()) === 0;
          rec.yellow_goal_summary_count = await page.locator("#dock-goal-summary").count();
          rec.visible_point_labels_final = (await visiblePointLabelIds(page)).map((x) => x.id);

          const wsText = await page.locator(".axo-workspace-v62").innerText();
          const dchk = checkDomSafety(wsText, env.problem_statement || "", ucpMeta.forbidden_target_tokens || []);
          rec.dom_answer_leaks = dchk.dom_answer_leaks;
          rec.dom_machine_id_leaks = dchk.dom_machine_id_leaks;
          rec.dom_has_boilerplate = dchk.has_boilerplate;
          rec.dom_conclusion_hits = dchk.conclusion_hits;

          const outAllPath = path.join(workAllDir, `${caseId}.png`);
          await page.screenshot({ path: outAllPath, type: "png" });
          if (curatedFinalMap[caseId]) {
            const [cname, cnote] = curatedFinalMap[caseId];
            const cp = path.join(proofDir, cname);
            fs.copyFileSync(outAllPath, cp);
            recordCurated(cp, `final_${caseId}`, caseId, cnote, Math.max(0, rec.step_count_dom - 1));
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
      if (rec.error || rec.console_error_count > 0 || rec.page_error_count > 0) {
        console.error(`[CASE_ERR] ${caseId}:`, rec.error, consoleErrors.slice(0, 3), pageErrors.slice(0, 3));
        if (caseResults.length === 0 && rec.error) {
          throw new Error(`First case ${caseId} failed fast: ${rec.error}`);
        }
      }
      caseResults.push(rec);
    }

    // PART 2: GCRPQ TARGETED ROOT-CAUSE PROOFS (CYlINDER NO ORPHAN/NO a, CONE BISECTOR, S2_17 DIHEDRAL, MULTIPLAN, REVERSIBLE HIDING)
    // A. Cylinder orphan & unit proof (CPSEQ_CURVED_CYL_1 & CRPF_GEN_07_CYL_AXIAL_RENAMED)
    {
      const env = envById.get("CPSEQ_CURVED_CYL_1");
      await openEnvelope(page, (e) => { activeEnvelope = e; }, env);
      const rows = page.locator("#dock-steps-ul .step-row");
      const n = await rows.count();
      const idxList = Array.from(new Set([0, Math.min(2, n - 1), Math.max(0, n - 2), n - 1]));
      let dSeenAnywhere = false;
      let spuriousUnitA = false;
      for (const idx of idxList) {
        await rows.nth(idx).click();
        await waitForSettledScene(page, 750);
        const vis = (await visiblePointLabelIds(page)).map((x) => x.id);
        if (vis.includes("D")) dSeenAnywhere = true;
        const txt = await page.locator(".axo-workspace-v62").innerText();
        if (/\b(?:5|8|12)a\b/i.test(txt)) spuriousUnitA = true;
        const tag = idx === 0 ? "cyl_s0_base" : idx === n - 1 ? "cyl_s_final" : `cyl_s${idx}`;
        const fp = path.join(proofDir, `proof_${tag}.png`);
        await page.screenshot({ path: fp, type: "png" });
        recordCurated(fp, tag, "CPSEQ_CURVED_CYL_1", `Cylinder step ${idx}: dimensionless & orphan D excluded`, idx);
      }
      const env7 = envById.get("CRPF_GEN_07_CYL_AXIAL_RENAMED");
      const r7 = caseResults.find((r) => r.case_id === "CRPF_GEN_07_CYL_AXIAL_RENAMED");
      const zSeen = (r7?.visible_point_labels_final || []).includes("Z");
      proofChecks.cylinder_orphan_and_unit = {
        cyl1_d_seen_anywhere: dSeenAnywhere,
        cyl1_spurious_a_seen: spuriousUnitA,
        gen07_z_seen: zSeen,
        passed: !dSeenAnywhere && !spuriousUnitA && !zSeen && Boolean(env7),
      };
    }

    // B. Cone bisector witness step (CPSEQ_CURVED_CONE_1) & S2_17 dihedral step
    {
      const envCone = envById.get("CPSEQ_CURVED_CONE_1");
      const sphIdx = findSphereStepIndex(envCone);
      await openEnvelope(page, (e) => { activeEnvelope = e; }, envCone);
      const rowsC = page.locator("#dock-steps-ul .step-row");
      const preSph = Math.max(0, sphIdx - 1);
      await rowsC.nth(preSph).click();
      await waitForSettledScene(page, 800);
      const fpBis = path.join(proofDir, "proof_cone_bisector_witness.png");
      await page.screenshot({ path: fpBis, type: "png" });
      recordCurated(fpBis, "cone_bisector_witness", "CPSEQ_CURVED_CONE_1", `Cone step ${preSph} bisector witness`, preSph);
      const coneText = await page.locator(".axo-workspace-v62").innerText();
      proofChecks.cone_bisector_and_unit = {
        sph_idx: sphIdx,
        has_spurious_unit_a: /\b[0-9]+a\b/.test(coneText),
        passed: !/\b[0-9]+a\b/.test(coneText),
      };

      const envS217 = envById.get("S2_17_prism_eqtri23_dihedral_ApBC_ABC");
      const s2Steps = envS217?.scene3d?.formation?.steps || [];
      const dihIdx = Math.max(0, s2Steps.findIndex((s) => /tia\s+[A-Z]/i.test(String(s.learner_text || ""))));
      await openEnvelope(page, (e) => { activeEnvelope = e; }, envS217);
      const rowsS2 = page.locator("#dock-steps-ul .step-row");
      await rowsS2.nth(dihIdx).click();
      await waitForSettledScene(page, 800);
      const fpS2 = path.join(proofDir, "proof_s2_17_dihedral_step.png");
      await page.screenshot({ path: fpS2, type: "png" });
      recordCurated(fpS2, "s2_17_dihedral_step", "S2_17_prism_eqtri23_dihedral_ApBC_ABC", `S2_17 dihedral step ${dihIdx}`, dihIdx);
      const s2Txt = (await page.locator("#dock-steps-ul").innerText()) || "";
      proofChecks.s2_17_dihedral = {
        dih_idx: dihIdx,
        has_tia_ray: /tia\s+/i.test(s2Txt),
        has_conclusion_label: s2Txt.includes("Kết luận mục tiêu"),
        passed: /tia\s+/i.test(s2Txt) && !s2Txt.includes("Kết luận mục tiêu"),
      };
    }

    // C. Multi-plan switching (P75_07_skew_sq_pyr) & Reversible auxiliary hiding (P75_47 & chop-mat-cau-ngoai-tiep)
    {
      const env07 = envById.get("P75_07_skew_sq_pyr");
      await openEnvelope(page, (e) => { activeEnvelope = e; }, env07);
      await waitForSettledScene(page, 700);
      await page.locator('[data-testid="construction-plan-switcher"]').hover();
      await page.waitForTimeout(200);
      await page.locator('[data-testid="plan-switcher-next"]').click();
      await waitForSettledScene(page, 800);
      const ind07 = (await page.locator('[data-testid="plan-switcher-indicator"]').innerText()).trim();
      const fp07 = path.join(proofDir, "proof_p75_07_plan2_switched.png");
      await page.screenshot({ path: fp07, type: "png" });
      recordCurated(fp07, "p75_07_plan2_switched", "P75_07_skew_sq_pyr", `Multi-plan switched to ${ind07}`, 0);
      proofChecks.p75_07_switcher = { indicator_after_next: ind07, switched_ok: ind07.startsWith("Cách 2/") };

      const env47 = envById.get("P75_47_mg_rtri");
      const sph47 = findSphereStepIndex(env47);
      await openEnvelope(page, (e) => { activeEnvelope = e; }, env47);
      const r47 = page.locator("#dock-steps-ul .step-row");
      const c47 = page.locator(".geo3d-canvas canvas").first();
      await r47.nth(Math.max(0, sph47 - 1)).click();
      await waitForSettledScene(page, 850);
      const bPre47 = await c47.screenshot({ type: "png" });
      const p47a = path.join(proofDir, "proof_p75_47_pre_sphere.png");
      await page.screenshot({ path: p47a, type: "png" });
      recordCurated(p47a, "p75_47_pre_sphere", "P75_47_mg_rtri", "P75_47 step before circumsphere", sph47 - 1);

      await r47.nth(sph47).click();
      await waitForSettledScene(page, 1550);
      const bSph47 = await c47.screenshot({ type: "png" });
      const p47b = path.join(proofDir, "proof_p75_47_sphere_settled_aux_hidden.png");
      await page.screenshot({ path: p47b, type: "png" });
      recordCurated(p47b, "p75_47_sphere_settled", "P75_47_mg_rtri", "P75_47 sphere settled with auxiliary hidden", sph47);

      await r47.nth(Math.max(0, sph47 - 1)).click();
      await waitForSettledScene(page, 850);
      const bBack47 = await c47.screenshot({ type: "png" });
      const p47c = path.join(proofDir, "proof_p75_47_restored.png");
      await page.screenshot({ path: p47c, type: "png" });
      recordCurated(p47c, "p75_47_restored", "P75_47_mg_rtri", "P75_47 stepped backward — aux restored", sph47 - 1);
      const dF47 = comparePngMeanAbsDiff(bPre47, bSph47);
      const dR47 = comparePngMeanAbsDiff(bPre47, bBack47);
      proofChecks.p75_47_reversible_hiding = { diff_forward: dF47, diff_restored: dR47, reversible_ok: dF47 > 0.002 && dR47 <= 0.005 };

      const envSamp = envById.get("chop-mat-cau-ngoai-tiep");
      await openEnvelope(page, (e) => { activeEnvelope = e; }, envSamp);
      const rS = page.locator("#dock-steps-ul .step-row");
      const cS = page.locator(".geo3d-canvas canvas").first();
      await rS.nth(13).click();
      await waitForSettledScene(page, 850);
      const b14a = await cS.screenshot({ type: "png" });
      const p14a = path.join(proofDir, "proof_sample_circ_s14_shown.png");
      await page.screenshot({ path: p14a, type: "png" });
      recordCurated(p14a, "sample_circ_s14_shown", "chop-mat-cau-ngoai-tiep", "Sample circumsphere step 14 aux shown", 13);

      await rS.nth(14).click();
      await waitForSettledScene(page, 1550);
      const b15 = await cS.screenshot({ type: "png" });
      const p15 = path.join(proofDir, "proof_sample_circ_s15_hidden.png");
      await page.screenshot({ path: p15, type: "png" });
      recordCurated(p15, "sample_circ_s15_hidden", "chop-mat-cau-ngoai-tiep", "Sample circumsphere step 15 settled aux hidden", 14);

      await rS.nth(13).click();
      await waitForSettledScene(page, 850);
      const b14b = await cS.screenshot({ type: "png" });
      const p14b = path.join(proofDir, "proof_sample_circ_s14_restored.png");
      await page.screenshot({ path: p14b, type: "png" });
      recordCurated(p14b, "sample_circ_s14_restored", "chop-mat-cau-ngoai-tiep", "Sample circumsphere step 14 restored", 13);
      const dFS = comparePngMeanAbsDiff(b14a, b15);
      const dRS = comparePngMeanAbsDiff(b14a, b14b);
      proofChecks.sample_reversible_hiding = { diff_forward: dFS, diff_restored: dRS, reversible_ok: dFS > 0.002 && dRS <= 0.005 };
    }

    // D. P75_01 step 3 + Blind 05 dihedral step + Blind 11 cone bisector step
    {
      const env01 = envById.get("P75_01_dpp_rect_pyr");
      await openEnvelope(page, (e) => { activeEnvelope = e; }, env01);
      await page.locator("#dock-steps-ul .step-row").nth(3).click();
      await waitForSettledScene(page, 750);
      const fp01 = path.join(proofDir, "proof_p75_01_step3.png");
      await page.screenshot({ path: fp01, type: "png" });
      recordCurated(fp01, "p75_01_step3", "P75_01_dpp_rect_pyr", "P75_01 Step 3 auxiliary plane (KEF)", 3);

      const envB05 = envById.get("GCRPQ_BLIND_05_PRISM_DIHEDRAL_NUM");
      const b05Steps = envB05?.scene3d?.formation?.steps || [];
      const b05Dih = Math.max(0, b05Steps.findIndex((s) => /tia\s+[A-Z]/i.test(String(s.learner_text || ""))));
      await openEnvelope(page, (e) => { activeEnvelope = e; }, envB05);
      await page.locator("#dock-steps-ul .step-row").nth(b05Dih).click();
      await waitForSettledScene(page, 750);
      const fpB05 = path.join(proofDir, "proof_blind_05_dihedral_step.png");
      await page.screenshot({ path: fpB05, type: "png" });
      recordCurated(fpB05, "blind_05_dihedral_step", "GCRPQ_BLIND_05_PRISM_DIHEDRAL_NUM", `Blind 05 dihedral witness step ${b05Dih}`, b05Dih);

      const envB11 = envById.get("GCRPQ_BLIND_11_CONE_MG_NUM");
      const sph11 = findSphereStepIndex(envB11);
      await openEnvelope(page, (e) => { activeEnvelope = e; }, envB11);
      await page.locator("#dock-steps-ul .step-row").nth(Math.max(0, sph11 - 1)).click();
      await waitForSettledScene(page, 750);
      const fpB11 = path.join(proofDir, "proof_blind_11_bisector_step.png");
      await page.screenshot({ path: fpB11, type: "png" });
      recordCurated(fpB11, "blind_11_bisector_step", "GCRPQ_BLIND_11_CONE_MG_NUM", `Blind 11 cone bisector step ${sph11 - 1}`, sph11 - 1);
    }

    await ctx.close();

    // PART 3: LIVE TEACHER PREMISE-MUTATION + SQLITE ELIGIBILITY + STUDENT RBAC 403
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
      await tPage.waitForTimeout(300);

      const matchedRow = tPage.locator("#dock-steps-ul .step-row", { hasText: /trung điểm M|điểm M/i }).first();
      const stepAttr = await matchedRow.getAttribute("data-step");
      const stepRow = tPage.locator(`.step-row[data-step="${stepAttr}"]`);

      // 1) Equivalent premise-preserving edit (SM/SA = 1/2): backend returns GEOMETRY_VERIFIED and UI commits live
      await stepRow.hover();
      await stepRow.locator(".step-edit-pencil-btn").click();
      await tPage.waitForSelector("textarea.step-edit-textarea", { timeout: 5000 });
      await tPage.locator("textarea.step-edit-textarea").fill("Lấy điểm M thuộc SA sao cho SM/SA = 1/2");
      await tPage.locator("button.step-edit-btn--run").click();
      await tPage.waitForFunction(({ idx }) => !document.querySelector(`.step-row[data-step="${idx}"] form`), { idx: stepAttr }, { timeout: 15000 });
      await tPage.waitForTimeout(300);
      const updatedTitle = (await stepRow.locator(".step-title").innerText()).replace(/\s+/g, " ").trim();
      const tpEquiv = path.join(proofDir, "proof_teacher_equivalent_committed.png");
      await tPage.screenshot({ path: tpEquiv, type: "png" });
      recordCurated(tpEquiv, "teacher_equivalent_committed", "chop-thiet-dien-ba-diem", "Live Teacher equivalent correction (SM/SA=1/2) committed in UI", Number(stepAttr));

      // 2) Premise-mutating edit (SM/SA = 1/4): backend commits exploratory response with INELIGIBLE_PREMISE_MUTATED in SQLite; frontend preserves original premise UI
      await stepRow.hover();
      await stepRow.locator(".step-edit-pencil-btn").click();
      await tPage.waitForSelector("textarea.step-edit-textarea", { timeout: 5000 });
      await tPage.locator("textarea.step-edit-textarea").fill("Lấy điểm M thuộc SA sao cho SM/SA = 1/4");
      await tPage.locator("button.step-edit-btn--run").click();
      await tPage.waitForSelector('.step-edit-error[role="alert"]', { timeout: 10000 });
      const mutAlertText = (await tPage.locator('.step-edit-error[role="alert"]').innerText()).trim();
      await tPage.waitForTimeout(250);
      const tpMut = path.join(proofDir, "proof_teacher_premise_mutation.png");
      await tPage.screenshot({ path: tpMut, type: "png" });
      recordCurated(tpMut, "teacher_premise_mutation", "chop-thiet-dien-ba-diem", "Live Teacher premise mutation (M mid -> SM/SA=1/4) persisted INELIGIBLE_PREMISE_MUTATED in DB while UI preserves original premise", Number(stepAttr));
      await tPage.locator("button.step-edit-btn--cancel").click();

      const dbSnap = await workerClient.dbSummary();

      // 3) Invalid geometric edit (SZ): backend HTTP 422 rejected inline
      await stepRow.hover();
      await stepRow.locator(".step-edit-pencil-btn").click();
      await tPage.waitForSelector("textarea.step-edit-textarea", { timeout: 5000 });
      await tPage.locator("textarea.step-edit-textarea").fill("Lấy điểm M thuộc SZ sao cho SM/SZ = 1/2");
      await tPage.locator("button.step-edit-btn--run").click();
      await tPage.waitForSelector('.step-edit-error[role="alert"]', { timeout: 10000 });
      const errAlertText = (await tPage.locator('.step-edit-error[role="alert"]').innerText()).trim();
      const tpInv = path.join(proofDir, "proof_teacher_invalid_rejected.png");
      await tPage.screenshot({ path: tpInv, type: "png" });
      recordCurated(tpInv, "teacher_invalid_rejected", "chop-thiet-dien-ba-diem", "Teacher invalid edit rejected inline", Number(stepAttr));
      await tPage.locator("button.step-edit-btn--cancel").click();

      const studentProbe = await workerClient.request(
        "POST",
        "/api/simulation/steps/edit",
        {
          session_id: "gcrpq-rbac-student-check",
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
      proofChecks.teacher_step_editor_and_rbac = {
        edited_step_index: Number(stepAttr),
        valid_edit_committed_ok: updatedTitle.length > 0 && equivResp.feedback_status === "GEOMETRY_VERIFIED",
        equiv_edit_semantic_class: equivResp.edit_semantic_class || null,
        equiv_premise_preserved: equivResp.premise_preserved ?? null,
        http_edit_semantic_class: mutResp.edit_semantic_class || null,
        http_feedback_status: mutResp.feedback_status || mutRow.user_acceptance_status || null,
        http_premise_preserved: mutResp.premise_preserved ?? null,
        http_dataset_eligibility: mutResp.dataset_eligibility || mutRow.dataset_eligibility || null,
        frontend_premise_preservation_alert: mutAlertText,
        sqlite_feedback_count: dbSnap.feedback_count || 0,
        sqlite_row_mutated: mutRow,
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
        r.dom_conclusion_hits === 0 &&
        r.console_error_count === 0 &&
        r.page_error_count === 0 &&
        !r.dom_has_boilerplate &&
        r.dom_answer_leaks.length === 0 &&
        r.dom_machine_id_leaks.length === 0,
    );

  const proofsOk =
    Boolean(proofChecks.cylinder_orphan_and_unit?.passed) &&
    Boolean(proofChecks.cone_bisector_and_unit?.passed) &&
    Boolean(proofChecks.s2_17_dihedral?.passed) &&
    Boolean(proofChecks.p75_07_switcher?.switched_ok) &&
    Boolean(proofChecks.p75_47_reversible_hiding?.reversible_ok) &&
    Boolean(proofChecks.sample_reversible_hiding?.reversible_ok) &&
    Boolean(proofChecks.teacher_step_editor_and_rbac?.valid_edit_committed_ok) &&
    Boolean(proofChecks.teacher_step_editor_and_rbac?.premise_mutation_isolated_ok) &&
    Boolean(proofChecks.teacher_step_editor_and_rbac?.invalid_edit_rejected_ok) &&
    Boolean(proofChecks.teacher_step_editor_and_rbac?.student_rbac_403_ok);

  const report = {
    schema_version: "gcrpq-chromium-report/1",
    generated_at_utc: new Date().toISOString(),
    served_dist_rel: "<WT01>/frontend/dist",
    zero_ports_opened: true,
    cases_count: caseResults.length,
    regression_count: regEnvs.length,
    blind_positive_count: blindEnvs.length,
    samples_count: sampleEnvs.length,
    webgl_ready_count: caseResults.filter((r) => r.webgl_ready).length,
    canvas_non_blank_count: caseResults.filter((r) => r.canvas_non_blank_final).length,
    student_pencil_hidden_all: caseResults.every((r) => r.student_pencil_hidden),
    yellow_goal_summary_absent_all: caseResults.every((r) => r.yellow_goal_summary_count === 0),
    zero_conclusion_labels_dom: caseResults.every((r) => r.dom_conclusion_hits === 0),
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
    `GCRPQ_CHROMIUM_DONE cases=${report.cases_count} webgl=${report.webgl_ready_count}/${report.cases_count} allCasesOk=${allCasesOk} proofsOk=${proofsOk} curated=${curatedProofs.length}`,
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
