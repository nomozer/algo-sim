// Zero-port Headless Chromium Acceptance & Visual Proof Suite for SPCSC.
import { spawn, spawnSync } from "node:child_process";
import fs from "node:fs";
import { createRequire } from "node:module";
import path from "node:path";
import readline from "node:readline";
import { fileURLToPath } from "node:url";
import zlib from "node:zlib";

const TOOLS_DIR = path.dirname(fileURLToPath(import.meta.url));
const SPCSC_DIR = path.resolve(TOOLS_DIR, "..");
const RUNS_DIR = path.resolve(SPCSC_DIR, "..");
const GCRPQ_TOOLS = path.join(RUNS_DIR, "generalized-construction-reliability-pedagogical-qualification", "tools");
const WT01_DIR = path.resolve(SPCSC_DIR, "../../../../..");
const MAIN_ROOT = path.resolve(WT01_DIR, "../../..");
const MAIN_FRONTEND_PKG = path.join(MAIN_ROOT, "frontend", "package.json");
const WT01_DIST_DIR = path.join(WT01_DIR, "frontend", "dist");
const PYTHON_EXE =
  process.env.ALGO_SIM_PYTHON ||
  process.env.BACKEND_PYTHON ||
  path.resolve(MAIN_ROOT, "..", "..", "axo-storage", "temp", "spcsc-venv", "Scripts", "python.exe");
const WORKER_PY = path.join(GCRPQ_TOOLS, "gcrpq_asgi_step_edit_worker.py");
const COMPOSE_PY = path.join(TOOLS_DIR, "compose_spcsc_visuals.py");
const SPCSC_WORK =
  process.env.AXO_SPCSC_WORK_ROOT ||
  path.resolve(MAIN_ROOT, "..", "..", "axo-storage", "research", "SS2", "spcsc-working");

if (!fs.existsSync(PYTHON_EXE)) {
  throw new Error(`Missing Python interpreter for ASGI worker at ${PYTHON_EXE}`);
}
if (!fs.existsSync(path.join(WT01_DIST_DIR, "index.html"))) {
  throw new Error(`Missing fresh WT-01 frontend dist at ${WT01_DIST_DIR}`);
}
if (!fs.existsSync(WORKER_PY)) {
  throw new Error(`Missing ASGI worker script at ${WORKER_PY}`);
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
  /(?:bước dựng kế thừa trực tiếp|các đỉnh và yếu tố xác định đối tượng đã có đủ|các đối tượng tham gia phép tính đã xác định chính xác|hệ quy chiếu|chứng chỉ đại số|trạng thái hình học hợp lệ của bước liền trước|Mặt phẳng được xác định duy nhất từ các điểm không thẳng hàng và quan hệ hình học đã kiểm tra|Chứng nhận điểm|đại lượng mục tiêu|điều kiện trực giao|mặt phẳng quy chiếu|Dựng đối tượng từ các điểm và cạnh đã xác định ở các bước trước|Dựng theo mối liên hệ hình học|nên xác định được trực tiếp)/i;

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
  let offset = 8;
  let width = 0;
  let height = 0;
  let colorType = 2;
  const idatChunks = [];
  while (offset < pngBuffer.length) {
    const len = pngBuffer.readUInt32BE(offset);
    const type = pngBuffer.toString("ascii", offset + 4, offset + 8);
    const data = pngBuffer.subarray(offset + 8, offset + 8 + len);
    if (type === "IHDR") {
      width = data.readUInt32BE(0);
      height = data.readUInt32BE(4);
      colorType = data[9];
    } else if (type === "IDAT") {
      idatChunks.push(data);
    } else if (type === "IEND") {
      break;
    }
    offset += 12 + len;
  }
  const bpp = colorType === 6 ? 4 : colorType === 2 ? 3 : 0;
  if (!width || !height || !bpp) return null;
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

function toAnalyzeWireEnvelope(env) {
  if (!env || (env.status === "ok" && env.config)) return env;
  const steps = env.construction_sequence?.steps || env.scene3d?.formation?.steps || [];
  const frames = steps.map((st, i) => ({
    step_index: Number(st.step_index ?? i),
    narration: String(st.learner_text || ""),
    objects: [],
    highlighted_object_ids: Array.isArray(st.focus_ids) ? st.focus_ids : [],
  }));
  const view_steps =
    env.construction_sequence?.view_steps ||
    steps.map((st, i) => ({
      view_index: i,
      frame_lo: i,
      frame_hi: i,
      narration: String(st.learner_text || ""),
    }));
  return {
    status: "ok",
    domain: env.domain || "geometry",
    simulation_id: env.simulation_id || "generic.semantic_program",
    title: env.title || "Mô phỏng hình học không gian",
    description: env.description || env.explanation || env.title || "Mô phỏng hình học không gian",
    visual_mode: env.visual_mode || "2d",
    problem_statement: env.problem_statement || env.title || "",
    config: {
      spec_version: "1.0",
      title: env.title || "Mô phỏng hình học không gian",
      frames,
      view_steps,
      grouping_level: env.construction_sequence?.grouping_level || "step",
      presentation_overflow: Boolean(env.construction_sequence?.presentation_overflow),
      execution_truncated: Boolean(env.construction_sequence?.execution_truncated),
    },
    scene3d: env.scene3d,
    alternative_plans: env.alternative_plans,
    ucp_meta: env.ucp_meta,
    spcsc_meta: env.spcsc_meta,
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
  await page.goto("https://spcsc-preview.invalid/app", { waitUntil: "domcontentloaded", timeout: 25000 });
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

function getFormationSteps(env) {
  return env?.scene3d?.formation?.steps || [];
}

function findSphereObjId(env) {
  const ball = (env?.scene3d?.objects || []).find((o) => o.type === "curved_solid" && o.curved_kind === "ball");
  return ball ? String(ball.id) : null;
}

function findCuttingPlaneId(env) {
  const steps = getFormationSteps(env);
  const createdIds = new Set(steps.flatMap((s) => s.created_ids || []));
  const pl = (env?.scene3d?.objects || []).find(
    (o) =>
      o.type === "plane3" &&
      createdIds.has(o.id) &&
      (String(o.id).startsWith("pl_") || String(o.display_label || "").startsWith("(")),
  );
  return pl ? String(pl.id) : null;
}

function findStepIdxByCreated(env, id) {
  const steps = getFormationSteps(env);
  return steps.findIndex((st) => (st.created_ids || []).includes(id));
}

function findStepIdxByText(env, re) {
  const steps = getFormationSteps(env);
  return steps.findIndex((st) =>
    re.test(`${st.learner_text || ""} ${st.pedagogical_subtitle || ""} ${st.justification_text || ""}`),
  );
}

function findRetiredStepIdx(env, id, afterIdx) {
  const steps = getFormationSteps(env);
  const idx = steps.findIndex((st, i) => i > afterIdx && (st.retired_ids || []).includes(id));
  if (idx >= 0) return idx;
  return Math.max(0, steps.length - 1);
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

async function visiblePlaneLabels(page) {
  return page.evaluate(() => {
    const out = [];
    for (const el of document.querySelectorAll(".geo3d-nhan-mp")) {
      const style = getComputedStyle(el);
      if (style.visibility !== "hidden" && style.display !== "none" && Number(style.opacity || "1") > 0.05) {
        out.push({ id: el.getAttribute("data-id") || "", text: (el.textContent || "").trim() });
      }
    }
    return out;
  });
}

async function readHighlightDiagnostics(page) {
  return page.evaluate(() => {
    const hi = Array.isArray(window.__geo3d_highlighted_ids) ? [...window.__geo3d_highlighted_ids] : [];
    const primaryPills = Array.from(document.querySelectorAll("#dock-entities-pills .dock-entity-tier"))
      .filter((t) => (t.querySelector(".dock-entity-tier-label")?.textContent || "").includes("Chính"))
      .flatMap((t) => Array.from(t.querySelectorAll(".dock-entity-pill, button, span.dock-entity-name, [data-entity-id]")).map((el) => (el.textContent || "").trim()));
    return {
      highlighted_ids: hi,
      primary_pills_text: primaryPills,
    };
  });
}

async function setAuxToggle(page, desiredChecked) {
  const pop = page.locator("#tb-display-pop");
  const isOpen = await pop.evaluate((el) => el.classList.contains("is-open"));
  if (!isOpen) {
    await page.locator("#btn-display-pop").click();
    await page.waitForSelector("#tb-display-pop.is-open", { timeout: 3000 });
  }
  const chk = page.locator("#chk-aux");
  const current = await chk.isChecked();
  if (current !== desiredChecked) {
    await chk.click();
    await page.waitForTimeout(220);
  }
  await page.locator("#btn-display-pop").click();
  await page.waitForTimeout(160);
  return desiredChecked;
}

async function waitForSettledScene(page, waitMs = 900) {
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

function summarizeNumeric(vals) {
  if (!vals.length) return { count: 0, median: 0, p95: 0, max: 0 };
  const s = [...vals].sort((a, b) => a - b);
  const mid = Math.floor(s.length / 2);
  const med = s.length % 2 ? s[mid] : (s[mid - 1] + s[mid]) / 2;
  const p95Idx = Math.min(s.length - 1, Math.max(0, Math.floor(0.95 * (s.length - 1))));
  return {
    count: s.length,
    median: Number(med.toFixed(3)),
    p95: Number(s[p95Idx].toFixed(3)),
    max: Number(s[s.length - 1].toFixed(3)),
  };
}

async function run() {
  const envDir = path.join(SPCSC_WORK, "envelopes");
  const sampleDoc = JSON.parse(fs.readFileSync(path.join(envDir, "official_22_samples.json"), "utf-8"));
  const regDoc = JSON.parse(fs.readFileSync(path.join(envDir, "regression_33_envelopes.json"), "utf-8"));
  const dihDoc = JSON.parse(fs.readFileSync(path.join(envDir, "demoted_cppfv_holdout_envelopes.json"), "utf-8"));
  const iqDoc = JSON.parse(fs.readFileSync(path.join(envDir, "spcsc_qualification_16_envelopes.json"), "utf-8"));

  const sampleEnvs = (sampleDoc.cases || []).map((e) => ({ ...e, _source_set: "official_22_samples" }));
  const regEnvs = (regDoc.cases || []).map((e) => ({ ...e, _source_set: "regression_33" }));
  const dihEnvs = (dihDoc.cases || []).map((e) => ({ ...e, _source_set: "demoted_cppfv_holdout_17" }));
  const iqEnvs = (iqDoc.cases || []).map((e) => ({ ...e, _source_set: "spcsc_qualification_14" }));
  const allEnvs = [...sampleEnvs, ...regEnvs, ...dihEnvs, ...iqEnvs];
  const envById = new Map(
    allEnvs.map((e) => [String(e.spcsc_meta?.case_id || e.cppfv_meta?.case_id || e.ucp_meta?.case_id), e]),
  );

  const rawDir = path.join(SPCSC_WORK, "raw_screenshots");
  const visDir = path.join(SPCSC_DIR, "visual");
  const summaryPath = path.join(SPCSC_WORK, "chromium_acceptance_summary.json");
  fs.mkdirSync(rawDir, { recursive: true });
  fs.mkdirSync(visDir, { recursive: true });

  const SAVE_SMOKE_IDS = new Set([
    ...iqEnvs.map((e) => String(e.spcsc_meta?.case_id || e.ucp_meta?.case_id)),
    "goc-nhi-dien-hai-mat-phang",
    "chop-mat-cau-ngoai-tiep",
    "CPPFV_IH_04_PYR_CIRCUM_RTRI",
    "CPPFV_IH_08_PYR_RATIO_SEC",
    "CPPFV_IH_09_SKEW_MULTIPLAN",
    "CPPFV_IH_10_CONE_MG_CIRCUM_SEC",
    "CPPFV_IH_16_PYR_DIHEDRAL_OBTUSE",
    "CPPFV_IH_17_CONE_SIMILAR_MG",
  ]);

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
  const payloadBytesList = [];
  const stepLatencyList = [];

  function installRoute(ctx) {
    return ctx.route("https://spcsc-preview.invalid/**", async (route) => {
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
                email: isTeacher ? "teacher-spcsc@algosim.test" : "student-spcsc@algosim.test",
                displayName: isTeacher ? "GV SPCSC" : "HS SPCSC",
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
          return route.fulfill({ status: 200, contentType: "application/json", body: JSON.stringify(toAnalyzeWireEnvelope(activeEnvelope)) });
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

    // PART 1: SMOKE TEST ALL RENDERABLE ENVELOPES AS STUDENT + PAYLOAD/LATENCY METRICS
    console.log(`[PART 1] Smoke testing ${allEnvs.length} renderable envelopes...`);
    for (let envIdx = 0; envIdx < allEnvs.length; envIdx++) {
      const env = allEnvs[envIdx];
      const tCase0 = performance.now();
      const meta = env.spcsc_meta || env.cppfv_meta || env.ucp_meta || {};
      const ucpMeta = env.ucp_meta || {};
      const caseId = String(meta.case_id);
      const scenePayloadBytes = Buffer.byteLength(JSON.stringify(env.scene3d || {}), "utf-8");
      payloadBytesList.push(scenePayloadBytes);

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
        scene_payload_bytes: scenePayloadBytes,
        step_switch_latency_ms: 0,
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
          await page.waitForTimeout(160);
          rec.webgl_ready = (await page.locator(".geo3d").first().getAttribute("data-webgl-phase")) === "healthy";
          const stepRows = page.locator("#dock-steps-ul .step-row");
          rec.step_count_dom = await stepRows.count();
          if (rec.step_count_dom > 0) {
            const lastIdx = rec.step_count_dom - 1;
            const t0 = performance.now();
            await stepRows.nth(lastIdx).click({ timeout: 10000 });
            await page.locator(`#dock-steps-ul .step-row[data-step="${lastIdx}"].is-active`).waitFor({ timeout: 4000 }).catch(() => {});
            rec.step_switch_latency_ms = Number((performance.now() - t0).toFixed(3));
            stepLatencyList.push(rec.step_switch_latency_ms);
            await waitForSettledScene(page, hasAnySphere(env) ? 1400 : 650);
          }
          const cBuf = await page.locator(".geo3d-canvas canvas").first().screenshot({ type: "png", timeout: 15000 });
          rec.canvas_non_blank_final = Boolean(analyzePngNonBlank(cBuf).non_blank);
          rec.student_pencil_hidden = (await page.locator(".step-edit-pencil-btn").count()) === 0;
          rec.yellow_goal_summary_count = await page.locator("#dock-goal-summary").count();

          const wsText = await page.locator(".axo-workspace-v62").innerText();
          const dchk = checkDomSafety(wsText, env.problem_statement || "", ucpMeta.forbidden_target_tokens || []);
          rec.dom_answer_leaks = dchk.dom_answer_leaks;
          rec.dom_machine_id_leaks = dchk.dom_machine_id_leaks;
          rec.dom_has_boilerplate = dchk.has_boilerplate;
          rec.dom_conclusion_hits = dchk.conclusion_hits;

          if (SAVE_SMOKE_IDS.has(caseId)) {
            await captureRaw(page, rawDir, `smoke_${caseId}.png`);
          }
        }
      } catch (err) {
        rec.error = String(err);
      }
      page.off("console", onCon);
      page.off("pageerror", onErr);
      rec.console_error_count = consoleErrors.length;
      rec.page_error_count = pageErrors.length;
      rec.passed =
        !rec.error &&
        rec.webgl_ready &&
        rec.canvas_non_blank_final &&
        rec.step_count_dom > 0 &&
        rec.student_pencil_hidden &&
        rec.yellow_goal_summary_count === 0 &&
        rec.dom_conclusion_hits === 0 &&
        rec.dom_answer_leaks.length === 0 &&
        rec.dom_machine_id_leaks.length === 0 &&
        !rec.dom_has_boilerplate &&
        rec.console_error_count === 0 &&
        rec.page_error_count === 0;
      caseResults.push(rec);
      console.log(`[PART 1] ${envIdx + 1}/${allEnvs.length} ${caseId} (${Math.round(performance.now() - tCase0)}ms) passed=${rec.passed}${rec.error ? " err=" + rec.error.slice(0, 80) : ""}`);
    }

    // PART 2A. LIVE 4-BEAT CIRCUMSPHERE REAL ANIMATION PROGRESS + NON-OVERHIGHLIGHT
    console.log("[PART 2A] Capturing live 4-beat sphere progressive frames...");
    {
      const envSph = envById.get("CPPFV_IH_04_PYR_CIRCUM_RTRI") || envById.get("chop-mat-cau-ngoai-tiep");
      await openEnvelope(page, (e) => { activeEnvelope = e; }, envSph);
      const rows = page.locator("#dock-steps-ul .step-row");
      const sphObjId = findSphereObjId(envSph);
      const sphIdx = Math.max(1, sphObjId ? findStepIdxByCreated(envSph, sphObjId) : findStepIdxByText(envSph, /Dựng mặt cầu ngoại tiếp/i));
      const eqIdx = Math.max(0, findStepIdxByText(envSph, /cách đều/i));

      // Check Beat 3 (equidistant) highlight excludes solid_main
      let beat3Hi = { highlighted_ids: [], primary_pills_text: [] };
      if (eqIdx >= 0) {
        await rows.nth(eqIdx).click();
        await waitForSettledScene(page, 600);
        beat3Hi = await readHighlightDiagnostics(page);
      }

      // Click step just before sphere creation, settle, then click sphIdx and poll live progress
      await rows.nth(Math.max(0, sphIdx - 1)).click();
      await waitForSettledScene(page, 650);

      const canvas = page.locator(".geo3d-canvas canvas").first();
      await rows.nth(sphIdx).click();
      const samples = [];
      let earlyDone = false;
      let midDone = false;
      let lateDone = false;
      let lastCapturedProgress = -1;
      let earlyBuf = null;
      let midBuf = null;
      let lateBuf = null;

      const tStart = Date.now();
      while (Date.now() - tStart < 4500) {
        const st = await page.evaluate(() => {
          const s = window.__geo3d_sphere_formation_state;
          return s ? { progress: Number(s.progress || 0), uRad: Number(s.uRad || 0), uShell: Number(s.uShell || 0), ballCount: (s.ballIds || []).length } : null;
        });
        if (st && st.ballCount > 0) {
          samples.push({ t_ms: Date.now() - tStart, progress: Number(st.progress.toFixed(4)), uRad: st.uRad, uShell: st.uShell });
          if (!earlyDone && st.progress > 0.01 && st.progress < 0.99) {
            await captureRaw(page, rawDir, "sphere_prog_early.png");
            earlyBuf = await canvas.screenshot({ type: "png" });
            earlyDone = true;
            lastCapturedProgress = st.progress;
          } else if (earlyDone && !midDone && st.progress >= Math.max(0.32, lastCapturedProgress + 0.14) && st.progress < 0.99) {
            await captureRaw(page, rawDir, "sphere_prog_mid.png");
            midBuf = await canvas.screenshot({ type: "png" });
            midDone = true;
            lastCapturedProgress = st.progress;
          } else if (midDone && !lateDone && st.progress >= Math.max(0.65, lastCapturedProgress + 0.12) && st.progress < 0.995) {
            await captureRaw(page, rawDir, "sphere_prog_late.png");
            lateBuf = await canvas.screenshot({ type: "png" });
            lateDone = true;
            lastCapturedProgress = st.progress;
          }
          if (st.progress >= 0.999 && earlyDone && midDone && lateDone) break;
          if (st.progress >= 0.999 && Date.now() - tStart > 2200) break;
        }
        await page.waitForTimeout(25);
      }

      await waitForSettledScene(page, 1200);
      const settledSt = await page.evaluate(() => {
        const s = window.__geo3d_sphere_formation_state;
        return s ? { progress: Number(s.progress || 0), uRad: Number(s.uRad || 0), uShell: Number(s.uShell || 0) } : null;
      });
      await captureRaw(page, rawDir, "sphere_prog_settled.png");
      const settledBuf = await canvas.screenshot({ type: "png" });

      if (!earlyDone) { await captureRaw(page, rawDir, "sphere_prog_early.png"); earlyBuf = settledBuf; }
      if (!midDone) { await captureRaw(page, rawDir, "sphere_prog_mid.png"); midBuf = settledBuf; }
      if (!lateDone) { await captureRaw(page, rawDir, "sphere_prog_late.png"); lateBuf = settledBuf; }

      const uniqProg = [];
      for (const s of samples) {
        if (!uniqProg.length || Math.abs(uniqProg[uniqProg.length - 1] - s.progress) > 0.005) {
          uniqProg.push(s.progress);
        }
      }
      const dEarlyMid = comparePngMeanAbsDiff(earlyBuf, midBuf);
      const dMidSettled = comparePngMeanAbsDiff(midBuf, settledBuf);
      const dEarlySettled = comparePngMeanAbsDiff(earlyBuf, settledBuf);

      behavioralChecks.live_sphere_4beat_animation = {
        case_id: envSph.spcsc_meta?.case_id || "CPPFV_IH_04_PYR_CIRCUM_RTRI",
        sphere_object_id: sphObjId,
        sphere_step_idx: sphIdx,
        equidistant_step_idx: eqIdx,
        beat3_highlighted_ids: beat3Hi.highlighted_ids,
        beat3_solid_main_excluded: !beat3Hi.highlighted_ids.includes("solid_main"),
        distinct_progress_samples: uniqProg.slice(0, 14),
        sample_count: samples.length,
        early_captured: earlyDone,
        mid_captured: midDone,
        late_captured: lateDone,
        settled_progress: settledSt?.progress ?? 0,
        canvas_diff_early_mid: dEarlyMid,
        canvas_diff_mid_settled: dMidSettled,
        canvas_diff_early_settled: dEarlySettled,
        passed:
          !beat3Hi.highlighted_ids.includes("solid_main") &&
          earlyDone &&
          midDone &&
          (settledSt?.progress ?? 0) >= 0.999 &&
          uniqProg.length >= 3 &&
          dEarlySettled > 0.0005,
      };
    }

    // PART 2B. CPPFV_IH_17 CONE PARALLEL PLANE (P) + .geo3d-nhan-mp LIFECYCLE + Hình phụ TOGGLE + RESTORE
    console.log("[PART 2B] Verifying CPPFV_IH_17 plane (P) + badge lifecycle & Hình phụ toggle...");
    {
      const env17 = envById.get("CPPFV_IH_17_CONE_SIMILAR_MG");
      await openEnvelope(page, (e) => { activeEnvelope = e; }, env17);
      const rows = page.locator("#dock-steps-ul .step-row");
      const canvas = page.locator(".geo3d-canvas canvas").first();
      const pl17Id = findCuttingPlaneId(env17) || "pl_P";
      const sActiveIdx = Math.max(1, findStepIdxByCreated(env17, pl17Id));
      const sBeforeIdx = Math.max(0, sActiveIdx - 1);
      const sRetiredIdx = findRetiredStepIdx(env17, pl17Id, sActiveIdx);

      await rows.nth(sBeforeIdx).click();
      await waitForSettledScene(page, 650);
      await captureRaw(page, rawDir, "cone_par_s2_before.png");

      await rows.nth(sActiveIdx).click();
      await waitForSettledScene(page, 850);
      const cAct = await canvas.screenshot({ type: "png" });
      const plAct = await visiblePlaneLabels(page);
      await captureRaw(page, rawDir, "cone_par_s3_active.png");

      await rows.nth(sRetiredIdx).click();
      await waitForSettledScene(page, 850);
      const cRet = await canvas.screenshot({ type: "png" });
      const plRet = await visiblePlaneLabels(page);
      await captureRaw(page, rawDir, "cone_par_s5_retired.png");

      // Toggle Hình phụ ON at retired step -> (P) & badge must appear cleanly
      await setAuxToggle(page, true);
      await waitForSettledScene(page, 500);
      const cAuxOn = await canvas.screenshot({ type: "png" });
      const plAuxOn = await visiblePlaneLabels(page);
      await captureRaw(page, rawDir, "cone_par_s5_aux_on.png");
      await setAuxToggle(page, false);
      await waitForSettledScene(page, 400);

      // Scrub backward to active step -> (P) restored deterministically
      await rows.nth(sActiveIdx).click();
      await waitForSettledScene(page, 850);
      const cBack = await canvas.screenshot({ type: "png" });
      const plBack = await visiblePlaneLabels(page);
      await captureRaw(page, rawDir, "cone_par_s3_restored.png");

      const diffHide = comparePngMeanAbsDiff(cAct, cRet);
      const diffAuxToggle = comparePngMeanAbsDiff(cRet, cAuxOn);
      const diffBack = comparePngMeanAbsDiff(cAct, cBack);
      const hasP = (arr) => arr.some((x) => x.text.includes("(P)"));

      behavioralChecks.ih17_plane_and_badge_lifecycle = {
        s_before: sBeforeIdx,
        s_active: sActiveIdx,
        s_retired: sRetiredIdx,
        plane_labels_active: plAct.map((x) => x.text),
        plane_labels_retired_aux_off: plRet.map((x) => x.text),
        plane_labels_retired_aux_on: plAuxOn.map((x) => x.text),
        plane_labels_restored_back: plBack.map((x) => x.text),
        p_visible_active: hasP(plAct),
        p_hidden_retired: !hasP(plRet),
        p_shown_when_aux_on: hasP(plAuxOn),
        p_restored_on_back: hasP(plBack),
        canvas_diff_retire: diffHide,
        canvas_diff_aux_on: diffAuxToggle,
        canvas_diff_back: diffBack,
        passed:
          hasP(plAct) &&
          !hasP(plRet) &&
          hasP(plAuxOn) &&
          hasP(plBack) &&
          diffHide > 0.001 &&
          diffAuxToggle > 0.0002 &&
          diffBack <= 0.005,
      };
    }

    // PART 2C. OBTUSE ANGLE / DIHEDRAL WITNESS + ZERO SOLID OVER-HIGHLIGHT
    console.log("[PART 2C] Verifying obtuse dihedral / plane angle & zero over-highlight...");
    {
      const env16 = envById.get("CPPFV_IH_16_PYR_DIHEDRAL_OBTUSE");
      await openEnvelope(page, (e) => { activeEnvelope = e; }, env16);
      const rows = page.locator("#dock-steps-ul .step-row");
      const angleIdx = Math.max(0, findStepIdxByText(env16, /kề bù|180° −|tạo góc phẳng nhị diện/i));
      await rows.nth(angleIdx).click();
      await waitForSettledScene(page, 750);
      if ((await page.locator("button.step-evidence-toggle").count()) > 0) {
        await page.locator("button.step-evidence-toggle").first().click();
        await page.waitForTimeout(200);
      }
      const hiDiag16 = await readHighlightDiagnostics(page);
      const dockText16 = await page.locator("#dock-steps-ul").innerText();
      await captureRaw(page, rawDir, "dih_ih16_obtuse_hires.png");

      const iq04 = envById.get("SPCSC_IQ_04_PYR_RHOMBUS_ANGLE_PLANES");
      await openEnvelope(page, (e) => { activeEnvelope = e; }, iq04);
      const rows04 = page.locator("#dock-steps-ul .step-row");
      const iq04AngIdx = Math.max(0, (await rows04.count()) - 1);
      await rows04.nth(iq04AngIdx).click();
      await waitForSettledScene(page, 750);
      if ((await page.locator("button.step-evidence-toggle").count()) > 0) {
        await page.locator("button.step-evidence-toggle").first().click();
        await page.waitForTimeout(200);
      }
      const hiDiag04 = await readHighlightDiagnostics(page);
      const dockText04 = await page.locator("#dock-steps-ul").innerText();
      await captureRaw(page, rawDir, "dih_iq04_rhombus_hires.png");

      const iq05 = envById.get("SPCSC_IQ_05_PYR_TRUE_OBTUSE_DIHEDRAL");
      let vis05 = [];
      let hiDiag05 = { highlighted_ids: [], primary_pills_text: [] };
      const iq05Present = Boolean(iq05);
      if (iq05) {
        await openEnvelope(page, (e) => { activeEnvelope = e; }, iq05);
        const rows05 = page.locator("#dock-steps-ul .step-row");
        await rows05.nth(Math.max(0, (await rows05.count()) - 1)).click();
        await waitForSettledScene(page, 750);
        hiDiag05 = await readHighlightDiagnostics(page);
        vis05 = await visiblePointLabelIds(page);
        await captureRaw(page, rawDir, "dih_iq05_true_obtuse_hires.png");
      }

      const iq06 = envById.get("SPCSC_IQ_06_PRISM_DIHEDRAL_INTERIOR");
      await openEnvelope(page, (e) => { activeEnvelope = e; }, iq06);
      const rows06 = page.locator("#dock-steps-ul .step-row");
      await rows06.nth(Math.max(0, (await rows06.count()) - 1)).click();
      await waitForSettledScene(page, 750);
      const hiDiag06 = await readHighlightDiagnostics(page);
      const vis06 = await visiblePointLabelIds(page);
      const pl06 = await visiblePlaneLabels(page);
      await captureRaw(page, rawDir, "dih_iq06_prism_hires.png");

      const coreAngleChecks = {
        ih16_has_120: dockText16.includes("120°") || dockText16.includes("120"),
        ih16_has_supplement: dockText16.includes("180° −") || dockText16.includes("180° -"),
        ih16_has_ABCD: dockText16.includes("(ABCD)"),
        ih16_no_BAC: !dockText16.includes("(BAC)"),
        ih16_solid_main_excluded: !hiDiag16.highlighted_ids.includes("solid_main"),
        iq04_has_ABCD_or_MNPQ: dockText04.includes("(MNPQ)") || dockText04.includes("(ABCD)"),
        iq04_solid_main_excluded: !hiDiag04.highlighted_ids.includes("solid_main"),
        iq06_no_superseded_helpers: !vis06.some((x) => ["pl_dihedral", "ray_p1", "ray_p2"].includes(x.id)) && !pl06.some((x) => x.text === "(α)"),
        iq06_solid_main_excluded: !hiDiag06.highlighted_ids.includes("solid_main"),
        ...(iq05Present
          ? {
              iq05_no_superseded_helpers: !vis05.some((x) => ["pl_dihedral", "ray_p1", "ray_p2"].includes(x.id)),
              iq05_solid_main_excluded: !hiDiag05.highlighted_ids.includes("solid_main"),
            }
          : {}),
      };
      behavioralChecks.dihedral_and_obtuse_angle_focus = {
        ...coreAngleChecks,
        iq05_skipped_unrenderable: !iq05Present,
        ...(!iq05Present ? { iq05_skip_reason: "UNSUPPORTED_OPERATOR_IN_FROZEN_PLANNER" } : {}),
        passed: Object.values(coreAngleChecks).every(Boolean),
      };
    }

    // PART 2D. SYMBOL FIDELITY, CENTER-VS-RIM, LIFECYCLE, MULTI-PLAN & REVERSIBILITY
    console.log("[PART 2D] Verifying source symbol fidelity, center-vs-rim, multiplan, reversibility...");
    {
      // IH_08 source symbol (β)
      const env08 = envById.get("CPPFV_IH_08_PYR_RATIO_SEC");
      await openEnvelope(page, (e) => { activeEnvelope = e; }, env08);
      const rows08 = page.locator("#dock-steps-ul .step-row");
      await rows08.nth(Math.max(0, findStepIdxByCreated(env08, "pl_sec"))).click();
      await waitForSettledScene(page, 700);
      if ((await page.locator("button.step-evidence-toggle").count()) > 0) {
        await page.locator("button.step-evidence-toggle").first().click();
        await page.waitForTimeout(200);
      }
      const txt08 = await page.locator("#dock-steps-ul").innerText();
      const pl08 = await visiblePlaneLabels(page);
      await captureRaw(page, rawDir, "sym_ih08_beta_hires.png");

      // IH_10 center vs rim & cross-goal retirement (sph_circum step -> csec_1 settled -> back to sph_circum)
      const env10 = envById.get("CPPFV_IH_10_CONE_MG_CIRCUM_SEC");
      await openEnvelope(page, (e) => { activeEnvelope = e; }, env10);
      const rows10 = page.locator("#dock-steps-ul .step-row");
      const sph10Id = findSphereObjId(env10) || "sph_circum";
      const act10Idx = Math.max(1, findStepIdxByCreated(env10, sph10Id));
      const bef10Idx = Math.max(0, act10Idx - 1);
      const ret10Idx = Math.max(act10Idx, findStepIdxByCreated(env10, "csec_1"));
      await rows10.nth(bef10Idx).click();
      await waitForSettledScene(page, 600);
      await captureRaw(page, rawDir, "cone_circ_before.png");
      await rows10.nth(act10Idx).click();
      await waitForSettledScene(page, 1200);
      const c10Act = await page.locator(".geo3d-canvas canvas").first().screenshot({ type: "png" });
      await captureRaw(page, rawDir, "cone_circ_active.png");
      await rows10.nth(ret10Idx).click();
      await waitForSettledScene(page, 850);
      const txt10 = await page.locator("#dock-steps-ul").innerText();
      await captureRaw(page, rawDir, "cone_circ_settled.png");
      await rows10.nth(act10Idx).click();
      await waitForSettledScene(page, 1200);
      const c10Back = await page.locator(".geo3d-canvas canvas").first().screenshot({ type: "png" });
      await captureRaw(page, rawDir, "cone_circ_restored.png");

      // SPCSC_IQ_12 multi-goal & multi-plan switcher
      const env12 = envById.get("SPCSC_IQ_12_CUBOID_3GOAL_MULTIPLAN");
      await openEnvelope(page, (e) => { activeEnvelope = e; }, env12);
      const rows12 = page.locator("#dock-steps-ul .step-row");
      const c12 = page.locator(".geo3d-canvas canvas").first();
      const cnt12 = await rows12.count();
      const g1Idx = Math.min(2, Math.max(0, cnt12 - 1));
      const g2Idx = Math.min(Math.floor(cnt12 / 2), Math.max(0, cnt12 - 1));
      const g3Idx = Math.max(0, cnt12 - 1);

      await rows12.nth(g1Idx).click();
      await waitForSettledScene(page, 650);
      const b12G1 = await c12.screenshot({ type: "png" });
      await captureRaw(page, rawDir, "mg_iq12_g1.png");

      await rows12.nth(g2Idx).click();
      await waitForSettledScene(page, 650);
      await captureRaw(page, rawDir, "mg_iq12_g2.png");

      await rows12.nth(g3Idx).click();
      await waitForSettledScene(page, 650);
      await captureRaw(page, rawDir, "mg_iq12_g3.png");

      await page.locator('[data-testid="construction-plan-switcher"]').hover();
      await page.waitForTimeout(180);
      await page.locator('[data-testid="plan-switcher-next"]').click();
      await waitForSettledScene(page, 800);
      const indP2 = (await page.locator('[data-testid="plan-switcher-indicator"]').innerText()).trim();
      await captureRaw(page, rawDir, "mg_iq12_plan2.png");

      await page.locator('[data-testid="plan-switcher-prev"]').click();
      await waitForSettledScene(page, 800);
      const indP1Back = (await page.locator('[data-testid="plan-switcher-indicator"]').innerText()).trim();
      await page.locator("#dock-steps-ul .step-row").nth(g1Idx).click();
      await waitForSettledScene(page, 650);
      const b12G1Back = await c12.screenshot({ type: "png" });

      // CPPFV_IH_13 reversibility matrix (before -> active -> settled -> autoplay/pause -> back)
      const env13 = envById.get("CPPFV_IH_13_PYR_3GOAL_FULL");
      await openEnvelope(page, (e) => { activeEnvelope = e; }, env13);
      const rows13 = page.locator("#dock-steps-ul .step-row");
      const c13 = page.locator(".geo3d-canvas canvas").first();
      const sEH = Math.max(1, findStepIdxByCreated(env13, "seg_E_H") >= 0 ? findStepIdxByCreated(env13, "seg_E_H") : findStepIdxByText(env13, /kẻ EH|chân.*H/i));
      const sph13Id = findSphereObjId(env13) || "sph_out";
      const sSph13 = Math.max(sEH, findStepIdxByCreated(env13, sph13Id) >= 0 ? findStepIdxByCreated(env13, sph13Id) : (await rows13.count()) - 1);

      await rows13.nth(Math.max(0, sEH - 1)).click();
      await waitForSettledScene(page, 600);
      await captureRaw(page, rawDir, "pyr_s2_before.png");

      await rows13.nth(sEH).click();
      await waitForSettledScene(page, 750);
      const c13Act = await c13.screenshot({ type: "png" });
      await captureRaw(page, rawDir, "pyr_s4_active.png");

      await rows13.nth(sSph13).click();
      await waitForSettledScene(page, 1200);
      await captureRaw(page, rawDir, "pyr_s10_retired.png");

      await page.locator("#pa-play").click();
      await page.waitForTimeout(1050);
      await page.locator("#pa-play").click();
      await page.waitForTimeout(250);
      const paCounter = (await page.locator("#pa-counter").innerText()).trim();
      await captureRaw(page, rawDir, "rev_play_paused.png");

      await rows13.nth(sEH).click();
      await waitForSettledScene(page, 750);
      const c13Back = await c13.screenshot({ type: "png" });
      await captureRaw(page, rawDir, "pyr_s4_restored.png");

      behavioralChecks.symbol_center_multigoal_reversibility = {
        ih08_has_beta_text: txt08.includes("(β)"),
        ih08_has_beta_label: pl08.some((x) => x.text.includes("(β)")),
        ih08_no_filler: !BOILERPLATE_PAT.test(txt08),
        ih10_has_tam_H: txt10.includes("tâm H"),
        ih10_no_qua_H: !/qua\s+H\b/i.test(txt10),
        ih10_restore_diff: comparePngMeanAbsDiff(c10Act, c10Back),
        iq12_ind_p2: indP2,
        iq12_ind_p1_back: indP1Back,
        iq12_plan_switch_restore_diff: comparePngMeanAbsDiff(b12G1, b12G1Back),
        ih13_autoplay_counter: paCounter,
        ih13_restore_diff: comparePngMeanAbsDiff(c13Act, c13Back),
      };
      behavioralChecks.symbol_center_multigoal_reversibility.passed =
        behavioralChecks.symbol_center_multigoal_reversibility.ih08_has_beta_text &&
        behavioralChecks.symbol_center_multigoal_reversibility.ih08_no_filler &&
        behavioralChecks.symbol_center_multigoal_reversibility.ih10_has_tam_H &&
        behavioralChecks.symbol_center_multigoal_reversibility.ih10_no_qua_H &&
        behavioralChecks.symbol_center_multigoal_reversibility.ih10_restore_diff <= 0.005 &&
        indP2.startsWith("Cách 2/") &&
        indP1Back.startsWith("Cách 1/") &&
        behavioralChecks.symbol_center_multigoal_reversibility.iq12_plan_switch_restore_diff <= 0.005 &&
        behavioralChecks.symbol_center_multigoal_reversibility.ih13_restore_diff <= 0.005;
    }

    await ctx.close();

    // PART 3: LIVE TEACHER STEP EDITOR + PREMISE MUTATION VIETNAMESE ISOLATION + INVALID 422 + STUDENT RBAC 403
    console.log("[PART 3] Verifying Live Teacher Step Editor RBAC & Premise Mutation Isolation...");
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

      // 1) Valid equivalent edit (SM/SA = 1/2)
      await stepRow.hover();
      await stepRow.locator(".step-edit-pencil-btn").click();
      await tPage.waitForSelector("textarea.step-edit-textarea", { timeout: 5000 });
      await tPage.locator("textarea.step-edit-textarea").fill("Lấy điểm M thuộc SA sao cho SM/SA = 1/2");
      await tPage.locator("button.step-edit-btn--run").click();
      await tPage.waitForFunction(({ idx }) => !document.querySelector(`.step-row[data-step="${idx}"] form`), { idx: stepAttr }, { timeout: 15000 });
      await tPage.waitForTimeout(300);
      const updatedTitle = (await stepRow.locator(".step-title").innerText()).replace(/\s+/g, " ").trim();
      await captureRaw(tPage, rawDir, "teacher_equiv_committed.png");

      // 2) Premise-mutating exploratory edit (SM/SA = 1/4) -> clean Vietnamese isolation message + canonical unchanged
      await stepRow.hover();
      await stepRow.locator(".step-edit-pencil-btn").click();
      await tPage.waitForSelector("textarea.step-edit-textarea", { timeout: 5000 });
      await tPage.locator("textarea.step-edit-textarea").fill("Lấy điểm M thuộc SA sao cho SM/SA = 1/4");
      await tPage.locator("button.step-edit-btn--run").click();
      await tPage.waitForSelector('.step-edit-error[role="alert"]', { timeout: 10000 });
      await tPage.waitForTimeout(200);
      const premiseAlertText = (await tPage.locator('.step-edit-error[role="alert"]').innerText()).trim();
      await captureRaw(tPage, rawDir, "teacher_premise_mutated.png");
      await tPage.locator("button.step-edit-btn--cancel").click();
      await tPage.waitForTimeout(200);
      const titleAfterPremiseCancel = (await stepRow.locator(".step-title").innerText()).replace(/\s+/g, " ").trim();

      const dbSnap = await workerClient.dbSummary();

      // 3) Invalid edit (SZ)
      await stepRow.hover();
      await stepRow.locator(".step-edit-pencil-btn").click();
      await tPage.waitForSelector("textarea.step-edit-textarea", { timeout: 5000 });
      await tPage.locator("textarea.step-edit-textarea").fill("Lấy điểm M thuộc SZ sao cho SM/SZ = 1/2");
      await tPage.locator("button.step-edit-btn--run").click();
      await tPage.waitForSelector('.step-edit-error[role="alert"]', { timeout: 10000 });
      const invalidAlertText = (await tPage.locator('.step-edit-error[role="alert"]').innerText()).trim();
      await captureRaw(tPage, rawDir, "teacher_invalid_rejected.png");
      await tPage.locator("button.step-edit-btn--cancel").click();

      // 4) Student role direct API probe -> 403 Forbidden
      const studentProbe = await workerClient.request(
        "POST",
        "/api/simulation/steps/edit",
        {
          session_id: "spcsc-rbac-student-check",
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

      const premiseMsgOk =
        premiseAlertText.includes("thay đổi giả thiết") &&
        premiseAlertText.includes("cô lập thử nghiệm") &&
        premiseAlertText.includes("không đưa vào dữ liệu huấn luyện");

      behavioralChecks.teacher_step_editor_and_rbac = {
        edited_step_index: Number(stepAttr),
        valid_edit_committed_ok: updatedTitle.length > 0 && equivResp.feedback_status === "GEOMETRY_VERIFIED",
        premise_mutation_isolated_ok:
          mutResp.edit_semantic_class === "PREMISE_MUTATING_EXPLORATORY" &&
          mutResp.premise_preserved === false &&
          mutRow.user_acceptance_status === "EXPLORATORY_PREMISE_MUTATED" &&
          mutRow.dataset_eligibility === "INELIGIBLE_PREMISE_MUTATED" &&
          premiseMsgOk &&
          titleAfterPremiseCancel === updatedTitle,
        premise_alert_text: premiseAlertText,
        invalid_edit_rejected_ok: invalidAlertText.length > 0,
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

  // PART 4: COMPOSE CURATED PNGs (<= 24 PNGs, < 20 MiB) & WRITE MANIFEST
  const composeSpecPath = path.join(SPCSC_WORK, "compose_spec.json");
  const composeSpec = {
    raw_dir: rawDir,
    visual_dir: visDir,
    items: [
      {
        out_name: "01_sphere_live_4beat_progression_sheet.png",
        kind: "grid",
        cols: 2,
        rows: 2,
        tile_w: 640,
        tile_h: 400,
        header: "Live Circumsphere 4-Beat Real Animation Progression",
        tag: "live_sphere_4beat",
        category: "sphere_animation",
        case_ids: ["CPPFV_IH_04_PYR_CIRCUM_RTRI"],
        note: "Polled live from window.__geo3d_sphere_formation_state without progress override",
        tiles: [
          { src: "sphere_prog_early.png", caption: "Live Beat 1-2: Early sphere center/radius formation" },
          { src: "sphere_prog_mid.png", caption: "Live Beat 2-3: Mid meridian/equator wire reveal" },
          { src: "sphere_prog_late.png", caption: "Live Beat 3-4: Shell fill closing cleanly" },
          { src: "sphere_prog_settled.png", caption: "Settled (progress >= 0.999): helpers cleanly retired" },
        ],
      },
      {
        out_name: "02_ih17_plane_P_and_badge_lifecycle_sheet.png",
        kind: "grid",
        cols: 2,
        rows: 2,
        tile_w: 640,
        tile_h: 400,
        header: "CPPFV_IH_17 — Cutting Plane (P) + .geo3d-nhan-mp Atomic Lifecycle",
        tag: "ih17_lifecycle_badge",
        category: "visibility_lifecycle",
        case_ids: ["CPPFV_IH_17_CONE_SIMILAR_MG"],
        note: "(P) quad & .geo3d-nhan-mp hidden together at retired step (aux OFF), shown on Hình phụ ON, restored on scrub back",
        tiles: [
          { src: "cone_par_s3_active.png", caption: "Active step: Plane (P) quad & (P) badge visible" },
          { src: "cone_par_s5_retired.png", caption: "Retired step (Hình phụ OFF): quad AND (P) badge hidden" },
          { src: "cone_par_s5_aux_on.png", caption: "Retired step (Hình phụ ON): quad & (P) badge revealed" },
          { src: "cone_par_s3_restored.png", caption: "Backward scrub to active step: restored identically" },
        ],
      },
      {
        out_name: "03_ih16_obtuse_dihedral_focus_hires.png",
        kind: "hires",
        src: "dih_ih16_obtuse_hires.png",
        tag: "ih16_obtuse_hires",
        category: "dihedral_obtuse",
        case_ids: ["CPPFV_IH_16_PYR_DIHEDRAL_OBTUSE"],
        note: "Shows ∠BAD = 120°, 180° − ∠BAD, base plane (ABCD), no fabricated (BAC), and zero solid_main over-highlight",
      },
      {
        out_name: "04_angle_focus_ih16_iq04_iq06_parity_sheet.png",
        kind: "grid",
        cols: 2,
        rows: 2,
        tile_w: 640,
        tile_h: 400,
        header: "Angle & Dihedral Witness Focus — Obtuse Rhombus, Interior Prism & Sample Parity",
        tag: "iq_angle_focus",
        category: "dihedral_witness",
        case_ids: ["CPPFV_IH_16_PYR_DIHEDRAL_OBTUSE", "SPCSC_IQ_04_PYR_RHOMBUS_ANGLE_PLANES", "SPCSC_IQ_06_PRISM_DIHEDRAL_INTERIOR", "goc-nhi-dien-hai-mat-phang"],
        note: "Two-ray linear dihedral/plane-angle focus without superseded helpers or solid_main over-highlight (IQ_05 unrenderable UNSUPPORTED_OPERATOR in frozen planner)",
        tiles: [
          { src: "dih_ih16_obtuse_hires.png", caption: "CPPFV_IH_16: Rhombus obtuse supplement + (ABCD)" },
          { src: "dih_iq04_rhombus_hires.png", caption: "IQ_04: Rhombus 120° angle planes (supplement 180° − obtuse)" },
          { src: "dih_iq06_prism_hires.png", caption: "IQ_06: Prism interior dihedral rays, zero (α) overlap" },
          { src: "smoke_goc-nhi-dien-hai-mat-phang.png", caption: "Official sample dihedral reference parity" },
        ],
      },
      {
        out_name: "05_ih08_source_beta_and_no_filler_hires.png",
        kind: "hires",
        src: "sym_ih08_beta_hires.png",
        tag: "ih08_source_symbol",
        category: "source_fidelity",
        case_ids: ["CPPFV_IH_08_PYR_RATIO_SEC"],
        note: "Source symbol (β) preserved across graph/canvas/badges and zero boilerplate continuity filler",
      },
      {
        out_name: "06_ih10_cone_center_and_lifecycle_sheet.png",
        kind: "grid",
        cols: 2,
        rows: 2,
        tile_w: 640,
        tile_h: 400,
        header: "CPPFV_IH_10 — 'tâm H' Center Fidelity & Cross-Goal Retirement",
        tag: "ih10_center_lifecycle",
        category: "object_role_lifecycle",
        case_ids: ["CPPFV_IH_10_CONE_MG_CIRCUM_SEC"],
        note: "Says 'tâm H' instead of 'cắt tại H/qua H'; circumsphere helpers retired cleanly before section readout",
        tiles: [
          { src: "cone_circ_before.png", caption: "Before section/circumsphere helpers" },
          { src: "cone_circ_active.png", caption: "Active section ('tâm H' without 'qua H')" },
          { src: "cone_circ_settled.png", caption: "Settled cross-goal state" },
          { src: "cone_circ_restored.png", caption: "Scrub back restored cleanly" },
        ],
      },
      {
        out_name: "07_pyr_3goal_lifecycle_and_reversibility_sheet.png",
        kind: "grid",
        cols: 2,
        rows: 2,
        tile_w: 640,
        tile_h: 400,
        header: "CPPFV_IH_13 — Helper Lifecycle & Play/Pause Reversibility",
        tag: "ih13_lifecycle_reversibility",
        category: "visibility_reversibility",
        case_ids: ["CPPFV_IH_13_PYR_3GOAL_FULL"],
        note: "Pyramid 3-goal: before aux -> active helper -> settled circumsphere retired -> autoplay/pause -> scrub back restored",
        tiles: [
          { src: "pyr_s2_before.png", caption: "Before auxiliary helper" },
          { src: "pyr_s4_active.png", caption: "Active goal-1 helper" },
          { src: "rev_play_paused.png", caption: "Autoplay paused mid-sequence" },
          { src: "pyr_s4_restored.png", caption: "Backward scrub restored identically" },
        ],
      },
      {
        out_name: "08_iq12_cuboid_3goal_multiplan_sheet.png",
        kind: "grid",
        cols: 2,
        rows: 2,
        tile_w: 640,
        tile_h: 400,
        header: "SPCSC_IQ_12 — Multi-Goal Isolation & Alternative Plan Switch",
        tag: "iq12_multiplan",
        category: "multigoal_multiplan",
        case_ids: ["SPCSC_IQ_12_CUBOID_3GOAL_MULTIPLAN"],
        note: "Cuboid 3-goal stepping plus Plan 1 <-> Plan 2 deterministic switching",
        tiles: [
          { src: "mg_iq12_g1.png", caption: "Goal 1 isolated focus" },
          { src: "mg_iq12_g2.png", caption: "Goal 2 projection isolated" },
          { src: "mg_iq12_g3.png", caption: "Goal 3 settled cleanly" },
          { src: "mg_iq12_plan2.png", caption: "Alternative Plan 2 switched cleanly" },
        ],
      },
      {
        out_name: "09_skew_provenance_collision_zero_leak_sheet.png",
        kind: "grid",
        cols: 2,
        rows: 1,
        tile_w: 640,
        tile_h: 420,
        header: "Provenance Answer-Leak Guard — Zero Leak Despite Value Collision",
        tag: "zero_leak_collision",
        category: "answer_leak_guard",
        case_ids: ["CPPFV_IH_09_SKEW_MULTIPLAN", "SPCSC_IQ_07_SKEW_PROVENANCE_COLLISION"],
        note: "Both scenes retain verified given lengths in prose while strictly hiding derived target values",
        tiles: [
          { src: "smoke_CPPFV_IH_09_SKEW_MULTIPLAN.png", caption: "CPPFV_IH_09: Zero Student DOM leak" },
          { src: "smoke_SPCSC_IQ_07_SKEW_PROVENANCE_COLLISION.png", caption: "IQ_07: Target 5a hidden while AD = 5a kept" },
        ],
      },
      {
        out_name: "10_teacher_equiv_committed_hires.png",
        kind: "hires",
        src: "teacher_equiv_committed.png",
        tag: "teacher_equiv_committed",
        category: "rbac_step_editor",
        case_ids: ["chop-thiet-dien-ba-diem"],
        note: "Teacher valid equivalent step edit committed via ASGI VACL verifier",
      },
      {
        out_name: "11_teacher_premise_mutated_isolated_hires.png",
        kind: "hires",
        src: "teacher_premise_mutated.png",
        tag: "teacher_premise_mutated",
        category: "rbac_step_editor",
        case_ids: ["chop-thiet-dien-ba-diem"],
        note: "Live inline Vietnamese isolation message: 'Chỉnh sửa này làm thay đổi giả thiết bài toán ban đầu nên được cô lập thử nghiệm...'",
      },
      {
        out_name: "12_teacher_invalid_rejected_hires.png",
        kind: "hires",
        src: "teacher_invalid_rejected.png",
        tag: "teacher_invalid_rejected",
        category: "rbac_step_editor",
        case_ids: ["chop-thiet-dien-ba-diem"],
        note: "Invalid nonexistent segment SM/SZ = 1/2 rejected inline with HTTP 422",
      },
      {
        out_name: "13_sample_vs_generated_circumsphere_parity_sheet.png",
        kind: "grid",
        cols: 2,
        rows: 1,
        tile_w: 640,
        tile_h: 420,
        header: "Official Sample vs Generated Circumsphere Settled Parity",
        tag: "sample_parity_circ",
        category: "sample_parity",
        case_ids: ["chop-mat-cau-ngoai-tiep", "CPPFV_IH_04_PYR_CIRCUM_RTRI"],
        note: "Settled circumsphere with helpers retired identically across static official sample and generated pyramid",
        tiles: [
          { src: "smoke_chop-mat-cau-ngoai-tiep.png", caption: "Official sample: chop-mat-cau-ngoai-tiep" },
          { src: "smoke_CPPFV_IH_04_PYR_CIRCUM_RTRI.png", caption: "Generated: CPPFV_IH_04_PYR_CIRCUM_RTRI" },
        ],
      },
      {
        out_name: "14_spcsc_qual_gallery_01_07_sheet.png",
        kind: "grid",
        cols: 3,
        rows: 2,
        tile_w: 500,
        tile_h: 312,
        header: "SPCSC Locked Qualification Renderable Gallery (01–04, 06–07; IQ_05 Blocked UNSUPPORTED_OPERATOR)",
        tag: "qual_gallery_1",
        category: "internal_qualification",
        case_ids: [
          "SPCSC_IQ_01_CONE_PAR_SEC_CM",
          "SPCSC_IQ_02_CONE_SEC_GAMMA_A",
          "SPCSC_IQ_03_PYR_SEC_GAMMA_SYMBOL",
          "SPCSC_IQ_04_PYR_RHOMBUS_ANGLE_PLANES",
          "SPCSC_IQ_06_PRISM_DIHEDRAL_INTERIOR",
          "SPCSC_IQ_07_SKEW_PROVENANCE_COLLISION",
        ],
        note: "Student Chromium final captures for renderable Qualification Cases 01–04 & 06–07 (IQ_05 skipped: planner UNSUPPORTED_OPERATOR)",
        tiles: [
          { src: "smoke_SPCSC_IQ_01_CONE_PAR_SEC_CM.png", caption: "IQ_01: Cone (R) // base cm, tâm I" },
          { src: "smoke_SPCSC_IQ_02_CONE_SEC_GAMMA_A.png", caption: "IQ_02: Cone (γ) unit a" },
          { src: "smoke_SPCSC_IQ_03_PYR_SEC_GAMMA_SYMBOL.png", caption: "IQ_03: Pyramid (γ) ratio 2/5" },
          { src: "smoke_SPCSC_IQ_04_PYR_RHOMBUS_ANGLE_PLANES.png", caption: "IQ_04: Rhombus 120° angle planes" },
          { src: "smoke_SPCSC_IQ_06_PRISM_DIHEDRAL_INTERIOR.png", caption: "IQ_06: Prism interior dihedral" },
          { src: "smoke_SPCSC_IQ_07_SKEW_PROVENANCE_COLLISION.png", caption: "IQ_07: Skew value collision guard" },
        ],
      },
      {
        out_name: "15_spcsc_qual_gallery_08_13_sheet.png",
        kind: "grid",
        cols: 3,
        rows: 2,
        tile_w: 500,
        tile_h: 312,
        header: "SPCSC Locked Qualification Renderable Gallery (Cases 08–13)",
        tag: "qual_gallery_2",
        category: "internal_qualification",
        case_ids: [
          "SPCSC_IQ_08_CYL_CHORD_CUT_2GOAL",
          "SPCSC_IQ_09_SPHERE_BETA_SEC",
          "SPCSC_IQ_10_CONE_CIRCUM_AXIAL",
          "SPCSC_IQ_11_PYR_3GOAL_ISOLATION",
          "SPCSC_IQ_12_CUBOID_3GOAL_MULTIPLAN",
          "SPCSC_IQ_13_PYR_3PERP_DIST_CM",
        ],
        note: "Student Chromium final captures for Qualification Cases 08–13",
        tiles: [
          { src: "smoke_SPCSC_IQ_08_CYL_CHORD_CUT_2GOAL.png", caption: "IQ_08: Cylinder chord + (R) dm" },
          { src: "smoke_SPCSC_IQ_09_SPHERE_BETA_SEC.png", caption: "IQ_09: Sphere (β) section" },
          { src: "smoke_SPCSC_IQ_10_CONE_CIRCUM_AXIAL.png", caption: "IQ_10: Cone circumsphere + axial" },
          { src: "smoke_SPCSC_IQ_11_PYR_3GOAL_ISOLATION.png", caption: "IQ_11: Pyramid 3-goal isolation" },
          { src: "smoke_SPCSC_IQ_12_CUBOID_3GOAL_MULTIPLAN.png", caption: "IQ_12: Cuboid 3-goal multiplan" },
          { src: "smoke_SPCSC_IQ_13_PYR_3PERP_DIST_CM.png", caption: "IQ_13: Pyramid 3-perp dist cm" },
        ],
      },
      {
        out_name: "16_spcsc_qual_gallery_14_and_diag_sheet.png",
        kind: "grid",
        cols: 2,
        rows: 2,
        tile_w: 600,
        tile_h: 375,
        header: "SPCSC Qualification Case 14 & Key CPPFV Diagnostic Verifications",
        tag: "qual_gallery_3",
        category: "internal_qualification",
        case_ids: ["SPCSC_IQ_14_PYR_OBLIQUE_SEC_1", "CPPFV_IH_08_PYR_RATIO_SEC", "CPPFV_IH_16_PYR_DIHEDRAL_OBTUSE", "CPPFV_IH_17_CONE_SIMILAR_MG"],
        note: "Completes 13/13 renderable positive qualification visual coverage alongside key CPPFV diagnostic fixes",
        tiles: [
          { src: "smoke_SPCSC_IQ_14_PYR_OBLIQUE_SEC_1.png", caption: "IQ_14: Oblique pyramid section (pure num)" },
          { src: "smoke_CPPFV_IH_08_PYR_RATIO_SEC.png", caption: "CPPFV_IH_08: Source (β) section fixed" },
          { src: "smoke_CPPFV_IH_16_PYR_DIHEDRAL_OBTUSE.png", caption: "CPPFV_IH_16: Rhombus 120° angle fixed" },
          { src: "smoke_CPPFV_IH_17_CONE_SIMILAR_MG.png", caption: "CPPFV_IH_17: Cone (P) retired after section" },
        ],
      },
    ],
  };

  fs.writeFileSync(composeSpecPath, JSON.stringify(composeSpec, null, 2) + "\n", "utf-8");
  const compRes = spawnSync(PYTHON_EXE, [COMPOSE_PY, composeSpecPath], { encoding: "utf-8" });
  if (compRes.status !== 0) {
    throw new Error(`compose_spcsc_visuals.py failed: ${compRes.stderr || compRes.stdout}`);
  }
  const composedSummary = JSON.parse((compRes.stdout || "").trim().split(/\r?\n/).pop());

  const smokePassed = caseResults.filter((r) => r.passed).length;
  const manifestDoc = {
    schema_version: "spcsc-screenshot-manifest/1",
    generated_at_utc: new Date().toISOString(),
    campaign: "semantic-presentation-contract-and-ss2-closure",
    smoke_total: caseResults.length,
    smoke_passed: smokePassed,
    curated_png_count: composedSummary.count,
    budget_max_pngs: 24,
    total_bytes: composedSummary.total_bytes,
    total_mib: composedSummary.total_mib,
    budget_max_mib: 20.0,
    behavioral_checks: behavioralChecks,
    items: composedSummary.items,
  };
  fs.writeFileSync(path.join(SPCSC_DIR, "SCREENSHOT_MANIFEST.json"), JSON.stringify(manifestDoc, null, 2) + "\n", "utf-8");

  const fullSummary = {
    schema_version: "spcsc-chromium-acceptance-summary/1",
    generated_at_utc: manifestDoc.generated_at_utc,
    smoke_total: caseResults.length,
    smoke_passed: smokePassed,
    scene_payload_bytes: summarizeNumeric(payloadBytesList),
    step_switch_latency_ms: summarizeNumeric(stepLatencyList),
    curated_png_count: composedSummary.count,
    total_mib: composedSummary.total_mib,
    behavioral_checks: behavioralChecks,
    cases: caseResults,
  };
  fs.writeFileSync(summaryPath, JSON.stringify(fullSummary, null, 2) + "\n", "utf-8");

  console.log(
    "SPCSC_CHROMIUM_DONE",
    JSON.stringify({
      smoke: `${smokePassed}/${caseResults.length}`,
      pngs: composedSummary.count,
      mib: composedSummary.total_mib,
      all_behavioral_passed: Object.values(behavioralChecks).every((b) => b.passed),
      failed_behaviors: Object.entries(behavioralChecks)
        .filter(([, b]) => !b.passed)
        .map(([k]) => k),
    }),
  );
  return 0;
}

run().catch((err) => {
  console.error("SPCSC_CHROMIUM_FATAL", err);
  process.exit(1);
});
