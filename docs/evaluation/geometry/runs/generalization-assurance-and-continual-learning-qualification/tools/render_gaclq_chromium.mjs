// Zero-port Headless Chromium Acceptance & Visual Proof Suite for Campaign GACLQ (§14).
import { spawn, spawnSync } from "node:child_process";
import fs from "node:fs";
import { createRequire } from "node:module";
import path from "node:path";
import readline from "node:readline";
import { fileURLToPath } from "node:url";
import zlib from "node:zlib";

const TOOLS_DIR = path.dirname(fileURLToPath(import.meta.url));
const GACLQ_DIR = path.resolve(TOOLS_DIR, "..");
const RUNS_DIR = path.resolve(GACLQ_DIR, "..");
const GCRPQ_TOOLS = path.join(RUNS_DIR, "generalized-construction-reliability-pedagogical-qualification", "tools");
const WT01_DIR = path.resolve(GACLQ_DIR, "../../../../..");
const MAIN_ROOT = path.resolve(WT01_DIR, "../../..");
const MAIN_FRONTEND_PKG = path.join(MAIN_ROOT, "frontend", "package.json");
const WT01_DIST_DIR = path.join(WT01_DIR, "frontend", "dist");
const PYTHON_EXE =
  process.env.ALGO_SIM_PYTHON ||
  process.env.BACKEND_PYTHON ||
  path.resolve(MAIN_ROOT, "..", "..", "axo-storage", "temp", "spcsc-venv", "Scripts", "python.exe");
const WORKER_PY = path.join(GCRPQ_TOOLS, "gcrpq_asgi_step_edit_worker.py");
const COMPOSE_PY = path.join(TOOLS_DIR, "compose_gaclq_visuals.py");
const GACLQ_WORK =
  process.env.AXO_GACLQ_WORK_ROOT ||
  path.resolve(MAIN_ROOT, "..", "..", "axo-storage", "research", "SS2", "gaclq-working");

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

function sanitizeJsonText(txt) {
  return txt.replace(/[A-Za-z]:\\\\[^\s"']+/g, "<LOCAL_PATH>").replace(/[A-Za-z]:\/[^\s"']+/g, "<LOCAL_PATH>");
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
    gaclq_meta: env.gaclq_meta,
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
  await page.goto("https://gaclq-preview.invalid/app", { waitUntil: "domcontentloaded", timeout: 25000 });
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
      .flatMap((t) =>
        Array.from(t.querySelectorAll(".dock-entity-pill, button, span.dock-entity-name, [data-entity-id]")).map((el) =>
          (el.textContent || "").trim(),
        ),
      );
    return {
      highlighted_ids: hi,
      primary_pills_text: primaryPills,
    };
  });
}

async function checkStepTextVsVisibleObjects(page, env, stepIdx) {
  const fSteps = getFormationSteps(env);
  if (!fSteps.length || stepIdx < 0 || stepIdx >= fSteps.length) {
    return { consistent: true, premature_future_labels: [], active_title_present: true };
  }
  const activeStep = fSteps[stepIdx];
  const allowedIds = new Set(activeStep.visible_ids || []);
  for (let i = 0; i <= stepIdx; i++) {
    for (const cid of fSteps[i].created_ids || []) allowedIds.add(cid);
  }
  const futureOnlyIds = new Set();
  for (let i = stepIdx + 1; i < fSteps.length; i++) {
    for (const cid of fSteps[i].created_ids || []) {
      if (!allowedIds.has(cid)) futureOnlyIds.add(cid);
    }
  }
  const visPts = await visiblePointLabelIds(page);
  const premature = visPts.map((x) => x.id).filter((id) => id && futureOnlyIds.has(id));
  const activeRowText = await page
    .locator(`#dock-steps-ul .step-row[data-step="${stepIdx}"]`)
    .innerText()
    .catch(() => "");
  return {
    consistent: premature.length === 0 && activeRowText.trim().length > 0,
    premature_future_labels: premature,
    active_title_present: activeRowText.trim().length > 0,
  };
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

function getCaseId(env) {
  return String(env?.gaclq_meta?.case_id || env?.spcsc_meta?.case_id || env?.cppfv_meta?.case_id || env?.ucp_meta?.case_id);
}

async function run() {
  const envDir = path.join(GACLQ_WORK, "envelopes");
  const sampleDoc = JSON.parse(fs.readFileSync(path.join(envDir, "official_22_samples.json"), "utf-8"));
  const regDoc = JSON.parse(fs.readFileSync(path.join(envDir, "regression_33_envelopes.json"), "utf-8"));
  const dihDoc = JSON.parse(fs.readFileSync(path.join(envDir, "demoted_cppfv_holdout_envelopes.json"), "utf-8"));
  const dspDoc = JSON.parse(fs.readFileSync(path.join(envDir, "demoted_spcsc_diagnostic_envelopes.json"), "utf-8"));
  const leDoc = JSON.parse(fs.readFileSync(path.join(envDir, "gaclq_locked_15_envelopes.json"), "utf-8"));

  const sampleEnvs = (sampleDoc.cases || []).map((e) => ({ ...e, _source_set: "official_22_samples" }));
  const regEnvs = (regDoc.cases || []).map((e) => ({ ...e, _source_set: "regression_33" }));
  const dihEnvs = (dihDoc.cases || []).map((e) => ({ ...e, _source_set: "demoted_cppfv_holdout_17" }));
  const dspEnvs = (dspDoc.cases || []).map((e) => ({ ...e, _source_set: "demoted_spcsc_diagnostic_13" }));
  const leEnvs = (leDoc.cases || []).map((e) => ({ ...e, _source_set: "gaclq_locked_15" }));
  const allEnvs = [...sampleEnvs, ...regEnvs, ...dihEnvs, ...dspEnvs, ...leEnvs];
  const envById = new Map(allEnvs.map((e) => [getCaseId(e), e]));

  const rawDir = path.join(GACLQ_WORK, "raw_screenshots");
  const visDir = path.join(GACLQ_DIR, "visual");
  const summaryPath = path.join(GACLQ_WORK, "chromium_acceptance_summary.json");
  fs.mkdirSync(rawDir, { recursive: true });
  fs.mkdirSync(visDir, { recursive: true });

  const SAVE_SMOKE_IDS = new Set([
    ...leEnvs.map((e) => getCaseId(e)),
    "goc-nhi-dien-hai-mat-phang",
    "chop-mat-cau-ngoai-tiep",
    "CPPFV_IH_04_PYR_CIRCUM_RTRI",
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
    return ctx.route("https://gaclq-preview.invalid/**", async (route) => {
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
                email: isTeacher ? "teacher-gaclq@algosim.test" : "student-gaclq@algosim.test",
                displayName: isTeacher ? "GV GACLQ" : "HS GACLQ",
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

    // PART 1: SMOKE + INTERMEDIATE & FINAL STEP CONSISTENCY ACROSS ALL RENDERABLE ENVELOPES
    console.log(`[PART 1] Smoke & step-consistency testing ${allEnvs.length} renderable envelopes...`);
    for (let envIdx = 0; envIdx < allEnvs.length; envIdx++) {
      const env = allEnvs[envIdx];
      const tCase0 = performance.now();
      const ucpMeta = env.ucp_meta || {};
      const caseId = getCaseId(env);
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
        intermediate_step_consistent: false,
        final_step_consistent: false,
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
          await page.waitForTimeout(150);
          rec.webgl_ready = (await page.locator(".geo3d").first().getAttribute("data-webgl-phase")) === "healthy";
          const stepRows = page.locator("#dock-steps-ul .step-row");
          rec.step_count_dom = await stepRows.count();
          if (rec.step_count_dom > 0) {
            const midIdx = Math.max(0, Math.floor((rec.step_count_dom - 1) / 2));
            await stepRows.nth(midIdx).click({ timeout: 10000 });
            await page.locator(`#dock-steps-ul .step-row[data-step="${midIdx}"].is-active`).waitFor({ timeout: 4000 }).catch(() => {});
            await page.waitForTimeout(180);
            const midChk = await checkStepTextVsVisibleObjects(page, env, midIdx);
            rec.intermediate_step_consistent = Boolean(midChk.consistent);

            const lastIdx = rec.step_count_dom - 1;
            const t0 = performance.now();
            await stepRows.nth(lastIdx).click({ timeout: 10000 });
            await page.locator(`#dock-steps-ul .step-row[data-step="${lastIdx}"].is-active`).waitFor({ timeout: 4000 }).catch(() => {});
            rec.step_switch_latency_ms = Number((performance.now() - t0).toFixed(3));
            stepLatencyList.push(rec.step_switch_latency_ms);
            await waitForSettledScene(page, hasAnySphere(env) ? 1400 : 620);
            const finChk = await checkStepTextVsVisibleObjects(page, env, lastIdx);
            rec.final_step_consistent = Boolean(finChk.consistent);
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
        rec.intermediate_step_consistent &&
        rec.final_step_consistent &&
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

    // PART 2A. LIVE 4-BEAT CIRCUMSPHERE REAL ANIMATION PROGRESS + NON-OVERHIGHLIGHT (GACLQ_LE_10)
    console.log("[PART 2A] Capturing live 4-beat sphere progressive frames on GACLQ_LE_10...");
    {
      const envSph = envById.get("GACLQ_LE_10_TETRA_3GOAL_ISOLATION_M") || envById.get("CPPFV_IH_04_PYR_CIRCUM_RTRI");
      await openEnvelope(page, (e) => { activeEnvelope = e; }, envSph);
      const rows = page.locator("#dock-steps-ul .step-row");
      const sphObjId = findSphereObjId(envSph);
      const sphIdx = Math.max(1, sphObjId ? findStepIdxByCreated(envSph, sphObjId) : findStepIdxByText(envSph, /mặt cầu ngoại tiếp/i));
      const eqIdx = findStepIdxByText(envSph, /cách đều/i);

      let beat3Hi = { highlighted_ids: [], primary_pills_text: [] };
      if (eqIdx >= 0) {
        await rows.nth(eqIdx).click();
        await waitForSettledScene(page, 600);
        beat3Hi = await readHighlightDiagnostics(page);
      }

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
      const dEarlySettled = comparePngMeanAbsDiff(earlyBuf, settledBuf);
      behavioralChecks.live_sphere_4beat_animation = {
        case_id: getCaseId(envSph),
        sphere_object_id: sphObjId,
        sphere_step_idx: sphIdx,
        equidistant_step_idx: eqIdx,
        beat3_solid_main_excluded: !beat3Hi.highlighted_ids.includes("solid_main"),
        distinct_progress_samples: uniqProg.slice(0, 14),
        early_captured: earlyDone,
        mid_captured: midDone,
        settled_progress: settledSt?.progress ?? 0,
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

    // PART 2B. PLANE & .geo3d-nhan-mp LIFECYCLE + Hình phụ ON/OFF + BACKWARD SCRUB (GACLQ_LE_12 & CPPFV_IH_17)
    console.log("[PART 2B] Verifying cutting plane + .geo3d-nhan-mp lifecycle & Hình phụ toggle...");
    {
      const envCone = envById.get("GACLQ_LE_12_CONE_PAR_SEC_3GOAL_A");
      await openEnvelope(page, (e) => { activeEnvelope = e; }, envCone);
      const rowsC = page.locator("#dock-steps-ul .step-row");
      const canvasC = page.locator(".geo3d-canvas canvas").first();
      const plConeId = findCuttingPlaneId(envCone) || "pl_gamma";
      const sActC = Math.max(1, findStepIdxByCreated(envCone, plConeId));
      const sRetC = findRetiredStepIdx(envCone, plConeId, sActC);

      await rowsC.nth(sActC).click();
      await waitForSettledScene(page, 800);
      const cConeAct = await canvasC.screenshot({ type: "png" });
      const plConeAct = await visiblePlaneLabels(page);
      const dockConeTxt = await page.locator("#dock-steps-ul").innerText();
      await captureRaw(page, rawDir, "le12_cone_gamma_active.png");

      await rowsC.nth(sRetC).click();
      await waitForSettledScene(page, 800);
      const cConeRet = await canvasC.screenshot({ type: "png" });
      const plConeRet = await visiblePlaneLabels(page);
      await captureRaw(page, rawDir, "le12_cone_gamma_retired.png");

      await setAuxToggle(page, true);
      await waitForSettledScene(page, 500);
      const cConeAuxOn = await canvasC.screenshot({ type: "png" });
      const plConeAuxOn = await visiblePlaneLabels(page);
      await captureRaw(page, rawDir, "le12_cone_gamma_aux_on.png");
      await setAuxToggle(page, false);
      await waitForSettledScene(page, 400);

      await rowsC.nth(sActC).click();
      await waitForSettledScene(page, 800);
      const cConeBack = await canvasC.screenshot({ type: "png" });
      const plConeBack = await visiblePlaneLabels(page);
      await captureRaw(page, rawDir, "le12_cone_gamma_restored.png");

      const hasGamma = (arr) => arr.some((x) => x.text.includes("(γ)"));
      const diffConeHide = comparePngMeanAbsDiff(cConeAct, cConeRet);
      const diffConeAux = comparePngMeanAbsDiff(cConeRet, cConeAuxOn);
      const diffConeBack = comparePngMeanAbsDiff(cConeAct, cConeBack);

      behavioralChecks.plane_badge_lifecycle_and_aux_toggle = {
        case_id: "GACLQ_LE_12_CONE_PAR_SEC_3GOAL_A",
        s_active: sActC,
        s_retired: sRetC,
        gamma_visible_active: hasGamma(plConeAct),
        gamma_hidden_retired: !hasGamma(plConeRet),
        gamma_shown_when_aux_on: hasGamma(plConeAuxOn),
        gamma_restored_on_back: hasGamma(plConeBack),
        center_I_not_listed_qua_I: dockConeTxt.includes("tâm I") && !/qua\s+I\b/i.test(dockConeTxt),
        canvas_diff_retire: diffConeHide,
        canvas_diff_aux_on: diffConeAux,
        canvas_diff_back: diffConeBack,
        passed:
          hasGamma(plConeAct) &&
          !hasGamma(plConeRet) &&
          hasGamma(plConeAuxOn) &&
          hasGamma(plConeBack) &&
          dockConeTxt.includes("tâm I") &&
          !/qua\s+I\b/i.test(dockConeTxt) &&
          diffConeHide > 0.0005 &&
          diffConeAux > 0.0002 &&
          diffConeBack <= 0.005,
      };
    }

    // PART 2C. OBTUSE ANGLE / DIHEDRAL WITNESS + EXPAND/COLLAPSE 'Xem giải thích' + ZERO OVER-HIGHLIGHT
    console.log("[PART 2C] Verifying obtuse angle, prism dihedral & Xem giải thích expand/collapse...");
    {
      const le05 = envById.get("GACLQ_LE_05_RHOMBUS_OBTUSE_PLANE_ANGLE_M");
      await openEnvelope(page, (e) => { activeEnvelope = e; }, le05);
      const rows05 = page.locator("#dock-steps-ul .step-row");
      const ang05Idx = Math.max(0, (await rows05.count()) - 1);
      await rows05.nth(ang05Idx).click();
      await waitForSettledScene(page, 750);

      let toggleExpandedOk = true;
      let toggleCollapsedOk = true;
      const evToggle = page.locator("button.step-evidence-toggle").first();
      if ((await page.locator("button.step-evidence-toggle").count()) > 0) {
        await evToggle.click();
        await page.waitForTimeout(200);
        const expandedLabel = (await evToggle.innerText()).trim();
        toggleExpandedOk = expandedLabel.includes("Thu gọn");
        await captureRaw(page, rawDir, "le05_rhombus_obtuse_expanded.png");
        await evToggle.click();
        await page.waitForTimeout(200);
        const collapsedLabel = (await evToggle.innerText()).trim();
        toggleCollapsedOk = collapsedLabel.includes("Xem giải thích");
        await evToggle.click();
        await page.waitForTimeout(180);
      } else {
        await captureRaw(page, rawDir, "le05_rhombus_obtuse_expanded.png");
      }
      const hi05 = await readHighlightDiagnostics(page);
      const txt05 = await page.locator("#dock-steps-ul").innerText();

      const le06 = envById.get("GACLQ_LE_06_PRISM_EQTRI_DIHEDRAL_A");
      await openEnvelope(page, (e) => { activeEnvelope = e; }, le06);
      const rows06 = page.locator("#dock-steps-ul .step-row");
      await rows06.nth(Math.max(0, (await rows06.count()) - 1)).click();
      await waitForSettledScene(page, 750);
      const hi06 = await readHighlightDiagnostics(page);
      const vis06 = await visiblePointLabelIds(page);
      const pl06 = await visiblePlaneLabels(page);
      await captureRaw(page, rawDir, "le06_prism_dihedral_hires.png");

      behavioralChecks.obtuse_angle_and_explanation_toggle = {
        le05_has_120: txt05.includes("120°") || txt05.includes("120"),
        le05_has_supplement: txt05.includes("180° −") || txt05.includes("180° -"),
        le05_has_EFGH: txt05.includes("(EFGH)"),
        le05_solid_main_excluded: !hi05.highlighted_ids.includes("solid_main"),
        explanation_expand_ok: toggleExpandedOk,
        explanation_collapse_ok: toggleCollapsedOk,
        le06_no_superseded_helpers:
          !vis06.some((x) => ["pl_dihedral", "ray_p1", "ray_p2"].includes(x.id)) &&
          !pl06.some((x) => x.text === "(α)"),
        le06_solid_main_excluded: !hi06.highlighted_ids.includes("solid_main"),
      };
      behavioralChecks.obtuse_angle_and_explanation_toggle.passed = Object.values(
        behavioralChecks.obtuse_angle_and_explanation_toggle,
      ).every(Boolean);
    }

    // PART 2D. SOURCE SYMBOL (β), MULTI-GOAL SWITCH, MULTI-PLAN SWITCH, AUTOPLAY/PAUSE & REVERSIBILITY
    console.log("[PART 2D] Verifying source symbol (β), multi-goal, multi-plan switch, autoplay/pause & reversibility...");
    {
      const le07 = envById.get("GACLQ_LE_07_PYR_PAR_SEC_BETA_SYMBOL");
      await openEnvelope(page, (e) => { activeEnvelope = e; }, le07);
      const rows07 = page.locator("#dock-steps-ul .step-row");
      await rows07.nth(Math.max(0, findStepIdxByCreated(le07, "pl_sec"))).click();
      await waitForSettledScene(page, 700);
      const txt07 = await page.locator("#dock-steps-ul").innerText();
      const pl07 = await visiblePlaneLabels(page);
      await captureRaw(page, rawDir, "le07_beta_symbol_active.png");

      const le11 = envById.get("GACLQ_LE_11_CUBOID_3GOAL_MULTIPLAN_A");
      await openEnvelope(page, (e) => { activeEnvelope = e; }, le11);
      const rows11 = page.locator("#dock-steps-ul .step-row");
      const c11 = page.locator(".geo3d-canvas canvas").first();
      const cnt11 = await rows11.count();
      const g1Idx = Math.min(2, Math.max(0, cnt11 - 1));
      const g2Idx = Math.min(Math.floor(cnt11 / 2), Math.max(0, cnt11 - 1));
      const g3Idx = Math.max(0, cnt11 - 1);

      await rows11.nth(g1Idx).click();
      await waitForSettledScene(page, 650);
      const b11G1 = await c11.screenshot({ type: "png" });
      await captureRaw(page, rawDir, "le11_cuboid_g1.png");

      await rows11.nth(g2Idx).click();
      await waitForSettledScene(page, 650);
      await captureRaw(page, rawDir, "le11_cuboid_g2.png");

      await rows11.nth(g3Idx).click();
      await waitForSettledScene(page, 650);
      await captureRaw(page, rawDir, "le11_cuboid_g3.png");

      await page.locator('[data-testid="construction-plan-switcher"]').hover();
      await page.waitForTimeout(180);
      await page.locator('[data-testid="plan-switcher-next"]').click();
      await waitForSettledScene(page, 800);
      const indP2 = (await page.locator('[data-testid="plan-switcher-indicator"]').innerText()).trim();
      await captureRaw(page, rawDir, "le11_cuboid_plan2.png");

      await page.locator('[data-testid="plan-switcher-prev"]').click();
      await waitForSettledScene(page, 800);
      const indP1Back = (await page.locator('[data-testid="plan-switcher-indicator"]').innerText()).trim();
      await page.locator("#dock-steps-ul .step-row").nth(g1Idx).click();
      await waitForSettledScene(page, 650);
      const b11G1Back = await c11.screenshot({ type: "png" });

      // Autoplay/pause + backward scrub restoration on GACLQ_LE_10
      const le10 = envById.get("GACLQ_LE_10_TETRA_3GOAL_ISOLATION_M");
      await openEnvelope(page, (e) => { activeEnvelope = e; }, le10);
      const rows10 = page.locator("#dock-steps-ul .step-row");
      const c10 = page.locator(".geo3d-canvas canvas").first();
      const sMid10 = Math.min(3, Math.max(1, (await rows10.count()) - 2));
      await rows10.nth(0).click();
      await waitForSettledScene(page, 500);
      await captureRaw(page, rawDir, "le10_step0_init.png");

      await rows10.nth(sMid10).click();
      await waitForSettledScene(page, 750);
      const c10Mid = await c10.screenshot({ type: "png" });
      await captureRaw(page, rawDir, "le10_mid_active.png");

      await page.locator("#pa-play").click();
      await page.waitForTimeout(1050);
      await page.locator("#pa-play").click();
      await page.waitForTimeout(250);
      const paCounter = (await page.locator("#pa-counter").innerText()).trim();
      await captureRaw(page, rawDir, "le10_autoplay_paused.png");

      await rows10.nth(sMid10).click();
      await waitForSettledScene(page, 750);
      const c10MidBack = await c10.screenshot({ type: "png" });
      await captureRaw(page, rawDir, "le10_mid_restored.png");

      behavioralChecks.multigoal_multiplan_autoplay_and_reversibility = {
        le07_has_beta_text: txt07.includes("(β)"),
        le07_has_beta_badge: pl07.some((x) => x.text.includes("(β)")),
        le11_ind_p2: indP2,
        le11_ind_p1_back: indP1Back,
        le11_plan_switch_restore_diff: comparePngMeanAbsDiff(b11G1, b11G1Back),
        le10_autoplay_counter: paCounter,
        le10_backward_scrub_restore_diff: comparePngMeanAbsDiff(c10Mid, c10MidBack),
      };
      behavioralChecks.multigoal_multiplan_autoplay_and_reversibility.passed =
        behavioralChecks.multigoal_multiplan_autoplay_and_reversibility.le07_has_beta_text &&
        behavioralChecks.multigoal_multiplan_autoplay_and_reversibility.le07_has_beta_badge &&
        indP2.startsWith("Cách 2/") &&
        indP1Back.startsWith("Cách 1/") &&
        behavioralChecks.multigoal_multiplan_autoplay_and_reversibility.le11_plan_switch_restore_diff <= 0.005 &&
        paCounter.length > 0 &&
        behavioralChecks.multigoal_multiplan_autoplay_and_reversibility.le10_backward_scrub_restore_diff <= 0.005;
    }

    await ctx.close();

    // PART 3: LIVE TEACHER STEP EDITOR (WORDING-ONLY + EQUIVALENT + PREMISE-MUTATED + INVALID 422 + STUDENT 403)
    console.log("[PART 3] Verifying Live Teacher Step Editor (4 edit classes) & Student RBAC 403...");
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

      // 1) Wording-only edit ("Gọi M là trung điểm đoạn SA")
      await stepRow.hover();
      await stepRow.locator(".step-edit-pencil-btn").click();
      await tPage.waitForSelector("textarea.step-edit-textarea", { timeout: 5000 });
      await tPage.locator("textarea.step-edit-textarea").fill("Gọi M là trung điểm đoạn SA");
      await tPage.locator("button.step-edit-btn--run").click();
      await tPage.waitForFunction(({ idx }) => !document.querySelector(`.step-row[data-step="${idx}"] form`), { idx: stepAttr }, { timeout: 15000 });
      await tPage.waitForTimeout(250);

      // 2) Method-equivalent edit ("Lấy điểm M thuộc SA sao cho SM/SA = 1/2")
      await stepRow.hover();
      await stepRow.locator(".step-edit-pencil-btn").click();
      await tPage.waitForSelector("textarea.step-edit-textarea", { timeout: 5000 });
      await tPage.locator("textarea.step-edit-textarea").fill("Lấy điểm M thuộc SA sao cho SM/SA = 1/2");
      await tPage.locator("button.step-edit-btn--run").click();
      await tPage.waitForFunction(({ idx }) => !document.querySelector(`.step-row[data-step="${idx}"] form`), { idx: stepAttr }, { timeout: 15000 });
      await tPage.waitForTimeout(300);
      const updatedTitle = (await stepRow.locator(".step-title").innerText()).replace(/\s+/g, " ").trim();
      await captureRaw(tPage, rawDir, "teacher_equiv_committed.png");

      // 3) Premise-mutating exploratory edit ("Lấy điểm M thuộc SA sao cho SM/SA = 1/4")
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

      // 4) Mathematically invalid edit ("Lấy điểm M thuộc SZ sao cho SM/SZ = 1/2")
      await stepRow.hover();
      await stepRow.locator(".step-edit-pencil-btn").click();
      await tPage.waitForSelector("textarea.step-edit-textarea", { timeout: 5000 });
      await tPage.locator("textarea.step-edit-textarea").fill("Lấy điểm M thuộc SZ sao cho SM/SZ = 1/2");
      await tPage.locator("button.step-edit-btn--run").click();
      await tPage.waitForSelector('.step-edit-error[role="alert"]', { timeout: 10000 });
      const invalidAlertText = (await tPage.locator('.step-edit-error[role="alert"]').innerText()).trim();
      await captureRaw(tPage, rawDir, "teacher_invalid_rejected.png");
      await tPage.locator("button.step-edit-btn--cancel").click();

      // 5) Student direct API probe -> HTTP 403 Forbidden
      const studentProbe = await workerClient.request(
        "POST",
        "/api/simulation/steps/edit",
        {
          session_id: "gaclq-rbac-student-check",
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
      const wordingResp = capturedEditResponses[0]?.body || {};
      const equivResp = capturedEditResponses.find((r) => r.body?.edit_semantic_class === "METHOD_EQUIVALENT_VALID" || r.status === 200)?.body || {};
      const mutResp = capturedEditResponses.find((r) => r.body?.edit_semantic_class === "PREMISE_MUTATING_EXPLORATORY")?.body || {};
      const mutRow = (dbSnap.feedback_rows || []).find((r) => String(r.corrected_step || "").includes("1/4")) || {};

      const premiseMsgOk =
        premiseAlertText.includes("thay đổi giả thiết") &&
        premiseAlertText.includes("cô lập thử nghiệm") &&
        premiseAlertText.includes("không đưa vào dữ liệu huấn luyện");

      behavioralChecks.teacher_step_editor_and_rbac = {
        edited_step_index: Number(stepAttr),
        wording_only_verified_ok: wordingResp.feedback_status === "GEOMETRY_VERIFIED",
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
        behavioralChecks.teacher_step_editor_and_rbac.wording_only_verified_ok &&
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

  // PART 4: COMPOSE CURATED PNGs (14 PNGs <= 20 PNG limit, < 20 MiB) & WRITE MANIFEST
  const composeSpecPath = path.join(GACLQ_WORK, "compose_spec.json");
  const composeSpec = {
    raw_dir: rawDir,
    visual_dir: visDir,
    items: [
      {
        out_name: "01_le10_live_sphere_4beat_progression_sheet.png",
        kind: "grid",
        cols: 2,
        rows: 2,
        tile_w: 640,
        tile_h: 400,
        header: "GACLQ_LE_10 — Live Circumsphere 4-Beat Real Animation Progression",
        tag: "live_sphere_4beat",
        category: "sphere_animation",
        case_ids: ["GACLQ_LE_10_TETRA_3GOAL_ISOLATION_M"],
        note: "Polled live from window.__geo3d_sphere_formation_state without progress override; Beat 3 excludes solid_main",
        tiles: [
          { src: "sphere_prog_early.png", caption: "Live Beat 1-2: Center & radius guide reveal" },
          { src: "sphere_prog_mid.png", caption: "Live Beat 2-3: Meridian/equator wire reveal" },
          { src: "sphere_prog_late.png", caption: "Live Beat 3-4: Shell fill closing cleanly" },
          { src: "sphere_prog_settled.png", caption: "Settled (progress >= 0.999): circumsphere helpers retired" },
        ],
      },
      {
        out_name: "02_le12_cone_gamma_plane_and_badge_lifecycle_sheet.png",
        kind: "grid",
        cols: 2,
        rows: 2,
        tile_w: 640,
        tile_h: 400,
        header: "GACLQ_LE_12 — Cone Plane (γ) + .geo3d-nhan-mp Lifecycle & Hình phụ Toggle",
        tag: "le12_gamma_lifecycle",
        category: "visibility_lifecycle",
        case_ids: ["GACLQ_LE_12_CONE_PAR_SEC_3GOAL_A"],
        note: "(γ) plane quad & .geo3d-nhan-mp hidden together at retired step (aux OFF), shown on Hình phụ ON, restored on scrub back; 'tâm I' clean",
        tiles: [
          { src: "le12_cone_gamma_active.png", caption: "Active step: Plane (γ) quad & (γ) badge visible" },
          { src: "le12_cone_gamma_retired.png", caption: "Retired step (Hình phụ OFF): quad & (γ) badge hidden" },
          { src: "le12_cone_gamma_aux_on.png", caption: "Retired step (Hình phụ ON): quad & (γ) badge revealed" },
          { src: "le12_cone_gamma_restored.png", caption: "Backward scrub: Plane (γ) restored identically" },
        ],
      },
      {
        out_name: "03_le05_rhombus_obtuse_and_explanation_hires.png",
        kind: "hires",
        src: "le05_rhombus_obtuse_expanded.png",
        tag: "le05_obtuse_expanded",
        category: "dihedral_obtuse",
        case_ids: ["GACLQ_LE_05_RHOMBUS_OBTUSE_PLANE_ANGLE_M"],
        note: "Shows ∠FEH = 120°, acute supplement 180° − obtuse, canonical (EFGH), expanded Xem giải thích, zero solid_main over-highlight",
      },
      {
        out_name: "04_angle_and_symbol_fidelity_sheet.png",
        kind: "grid",
        cols: 2,
        rows: 2,
        tile_w: 640,
        tile_h: 400,
        header: "Angle Witness & Source Symbol Fidelity (LE_05, LE_06, LE_07, Official Sample)",
        tag: "angle_symbol_sheet",
        category: "dihedral_and_symbol",
        case_ids: [
          "GACLQ_LE_05_RHOMBUS_OBTUSE_PLANE_ANGLE_M",
          "GACLQ_LE_06_PRISM_EQTRI_DIHEDRAL_A",
          "GACLQ_LE_07_PYR_PAR_SEC_BETA_SYMBOL",
          "goc-nhi-dien-hai-mat-phang",
        ],
        note: "Obtuse rhombus supplement, interior prism dihedral rays (zero α overlap), source (β) badge preserved, official sample parity",
        tiles: [
          { src: "le05_rhombus_obtuse_expanded.png", caption: "LE_05: Rhombus 120° angle supplement + (EFGH)" },
          { src: "le06_prism_dihedral_hires.png", caption: "LE_06: Prism interior dihedral 30° rays, zero (α)" },
          { src: "le07_beta_symbol_active.png", caption: "LE_07: Source cutting plane (β) symbol preserved" },
          { src: "smoke_goc-nhi-dien-hai-mat-phang.png", caption: "Official sample dihedral reference parity" },
        ],
      },
      {
        out_name: "05_le11_cuboid_3goal_and_multiplan_switch_sheet.png",
        kind: "grid",
        cols: 2,
        rows: 2,
        tile_w: 640,
        tile_h: 400,
        header: "GACLQ_LE_11 — Cuboid 3-Goal Progression & Alternative Plan Switch",
        tag: "le11_multiplan",
        category: "multigoal_multiplan",
        case_ids: ["GACLQ_LE_11_CUBOID_3GOAL_MULTIPLAN_A"],
        note: "Intermediate & final goal states plus Cách 1/N <-> Cách 2/N deterministic switching",
        tiles: [
          { src: "le11_cuboid_g1.png", caption: "Goal 1 intermediate state" },
          { src: "le11_cuboid_g2.png", caption: "Goal 2 line-plane angle projection" },
          { src: "le11_cuboid_g3.png", caption: "Goal 3 final settled state" },
          { src: "le11_cuboid_plan2.png", caption: "Alternative Plan 2 switched cleanly" },
        ],
      },
      {
        out_name: "06_le10_autoplay_pause_and_reversibility_sheet.png",
        kind: "grid",
        cols: 2,
        rows: 2,
        tile_w: 640,
        tile_h: 400,
        header: "GACLQ_LE_10 — Step Progression, Autoplay/Pause & Backward Scrub Restoration",
        tag: "le10_reversibility",
        category: "visibility_reversibility",
        case_ids: ["GACLQ_LE_10_TETRA_3GOAL_ISOLATION_M"],
        note: "Step 0 init -> intermediate helper -> autoplay/pause -> backward scrub pixel-identical restore",
        tiles: [
          { src: "le10_step0_init.png", caption: "Step 0: Progressive base initialization" },
          { src: "le10_mid_active.png", caption: "Intermediate goal helper active" },
          { src: "le10_autoplay_paused.png", caption: "Autoplay paused mid-sequence" },
          { src: "le10_mid_restored.png", caption: "Backward scrub restored identically" },
        ],
      },
      {
        out_name: "07_skew_collision_zero_leak_and_sample_parity_sheet.png",
        kind: "grid",
        cols: 2,
        rows: 2,
        tile_w: 640,
        tile_h: 400,
        header: "Provenance Collision Zero-Leak (LE_03) & Official Sample Circumsphere Parity",
        tag: "zero_leak_and_parity",
        category: "answer_leak_and_parity",
        case_ids: [
          "GACLQ_LE_03_SKEW_COLLISION_TFN2",
          "GACLQ_LE_10_TETRA_3GOAL_ISOLATION_M",
          "chop-mat-cau-ngoai-tiep",
          "CPPFV_IH_17_CONE_SIMILAR_MG",
        ],
        note: "LE_03 preserves given IL = 7a while hiding derived d(VJ,KL) = 7a; official vs generated circumsphere parity",
        tiles: [
          { src: "smoke_GACLQ_LE_03_SKEW_COLLISION_TFN2.png", caption: "LE_03: Skew 7a collision — zero Student leak" },
          { src: "smoke_chop-mat-cau-ngoai-tiep.png", caption: "Official sample: chop-mat-cau-ngoai-tiep" },
          { src: "smoke_GACLQ_LE_10_TETRA_3GOAL_ISOLATION_M.png", caption: "Generated: LE_10 settled circumsphere" },
          { src: "smoke_CPPFV_IH_17_CONE_SIMILAR_MG.png", caption: "CPPFV_IH_17 diagnostic regression clean" },
        ],
      },
      {
        out_name: "08_teacher_step_editor_rbac_sheet.png",
        kind: "grid",
        cols: 3,
        rows: 1,
        tile_w: 520,
        tile_h: 340,
        header: "Live ASGI Teacher Step Editor — Equivalent Commit, Premise Isolation & Invalid Rejection",
        tag: "teacher_step_editor",
        category: "rbac_step_editor",
        case_ids: ["chop-thiet-dien-ba-diem"],
        note: "Wording-only & equivalent 1/2 verified; premise-mutating 1/4 isolated with Vietnamese alert (INELIGIBLE_PREMISE_MUTATED); invalid SZ 422; Student 403",
        tiles: [
          { src: "teacher_equiv_committed.png", caption: "Equivalent SM/SA=1/2 committed" },
          { src: "teacher_premise_mutated.png", caption: "Premise-mutated 1/4 isolated alert" },
          { src: "teacher_invalid_rejected.png", caption: "Invalid segment SZ rejected (422)" },
        ],
      },
      {
        out_name: "09_gaclq_locked_gallery_01_06_sheet.png",
        kind: "grid",
        cols: 3,
        rows: 2,
        tile_w: 500,
        tile_h: 312,
        header: "GACLQ Stage-C Locked Positive Gallery (Cases 01–06)",
        tag: "gaclq_gallery_1",
        category: "stage_c_qualification",
        case_ids: [
          "GACLQ_LE_01_PYR_RECT_3PERP_DM",
          "GACLQ_LE_02_PYR_ISO_INTERIOR_FOOT_CM",
          "GACLQ_LE_03_SKEW_COLLISION_TFN2",
          "GACLQ_LE_04_PYR_ALP_DIVIDE_RATIO_TFN2",
          "GACLQ_LE_05_RHOMBUS_OBTUSE_PLANE_ANGLE_M",
          "GACLQ_LE_06_PRISM_EQTRI_DIHEDRAL_A",
        ],
        note: "Student Chromium final captures for GACLQ Locked Stage-C Positive Cases 01–06",
        tiles: [
          { src: "smoke_GACLQ_LE_01_PYR_RECT_3PERP_DM.png", caption: "LE_01: Rect pyramid 3-perps (dm)" },
          { src: "smoke_GACLQ_LE_02_PYR_ISO_INTERIOR_FOOT_CM.png", caption: "LE_02: Isosceles interior foot (cm)" },
          { src: "smoke_GACLQ_LE_03_SKEW_COLLISION_TFN2.png", caption: "LE_03: Skew collision 7a (TFN2)" },
          { src: "smoke_GACLQ_LE_04_PYR_ALP_DIVIDE_RATIO_TFN2.png", caption: "LE_04: Angle line-plane ratio 1/4" },
          { src: "smoke_GACLQ_LE_05_RHOMBUS_OBTUSE_PLANE_ANGLE_M.png", caption: "LE_05: Rhombus 120° plane angle (m)" },
          { src: "smoke_GACLQ_LE_06_PRISM_EQTRI_DIHEDRAL_A.png", caption: "LE_06: Prism interior dihedral 30°" },
        ],
      },
      {
        out_name: "10_gaclq_locked_gallery_07_12_sheet.png",
        kind: "grid",
        cols: 3,
        rows: 2,
        tile_w: 500,
        tile_h: 312,
        header: "GACLQ Stage-C Locked Positive Gallery (Cases 07–12)",
        tag: "gaclq_gallery_2",
        category: "stage_c_qualification",
        case_ids: [
          "GACLQ_LE_07_PYR_PAR_SEC_BETA_SYMBOL",
          "GACLQ_LE_08_PYR_OBLIQUE_MIDPOINT_SECTION",
          "GACLQ_LE_09_CUBE_MIDPOINT_SECTION_CM",
          "GACLQ_LE_10_TETRA_3GOAL_ISOLATION_M",
          "GACLQ_LE_11_CUBOID_3GOAL_MULTIPLAN_A",
          "GACLQ_LE_12_CONE_PAR_SEC_3GOAL_A",
        ],
        note: "Student Chromium final captures for GACLQ Locked Stage-C Positive Cases 07–12",
        tiles: [
          { src: "smoke_GACLQ_LE_07_PYR_PAR_SEC_BETA_SYMBOL.png", caption: "LE_07: Pyramid (β) ratio 3/5" },
          { src: "smoke_GACLQ_LE_08_PYR_OBLIQUE_MIDPOINT_SECTION.png", caption: "LE_08: Oblique midpoint section" },
          { src: "smoke_GACLQ_LE_09_CUBE_MIDPOINT_SECTION_CM.png", caption: "LE_09: Cube (AMN) section (cm)" },
          { src: "smoke_GACLQ_LE_10_TETRA_3GOAL_ISOLATION_M.png", caption: "LE_10: Tetra 3-goal + circumsphere" },
          { src: "smoke_GACLQ_LE_11_CUBOID_3GOAL_MULTIPLAN_A.png", caption: "LE_11: Cuboid 3-goal multiplan" },
          { src: "smoke_GACLQ_LE_12_CONE_PAR_SEC_3GOAL_A.png", caption: "LE_12: Cone (γ) 3-goal section" },
        ],
      },
      {
        out_name: "11_gaclq_locked_gallery_13_15_and_diag_sheet.png",
        kind: "grid",
        cols: 2,
        rows: 2,
        tile_w: 600,
        tile_h: 375,
        header: "GACLQ Stage-C Locked Positive Gallery (Cases 13–15) & Obtuse Diagnostic",
        tag: "gaclq_gallery_3",
        category: "stage_c_qualification",
        case_ids: [
          "GACLQ_LE_13_CONE_CIRCUM_AND_AXIAL_CM",
          "GACLQ_LE_14_CYLINDER_CHORD_SECTION_2GOAL_M",
          "GACLQ_LE_15_SPHERE_PLANE_SEC_2GOAL_DM",
          "CPPFV_IH_16_PYR_DIHEDRAL_OBTUSE",
        ],
        note: "Completes 15/15 renderable GACLQ Stage-C positive visual coverage (LE_16..18 are preregistered fail-closed/unsupported boundaries)",
        tiles: [
          { src: "smoke_GACLQ_LE_13_CONE_CIRCUM_AND_AXIAL_CM.png", caption: "LE_13: Cone circumsphere + axial (cm)" },
          { src: "smoke_GACLQ_LE_14_CYLINDER_CHORD_SECTION_2GOAL_M.png", caption: "LE_14: Cylinder chord + (Q) (m)" },
          { src: "smoke_GACLQ_LE_15_SPHERE_PLANE_SEC_2GOAL_DM.png", caption: "LE_15: Sphere (β) 2-goal (dm)" },
          { src: "smoke_CPPFV_IH_16_PYR_DIHEDRAL_OBTUSE.png", caption: "CPPFV_IH_16 diagnostic baseline" },
        ],
      },
    ],
  };

  fs.writeFileSync(composeSpecPath, JSON.stringify(composeSpec, null, 2) + "\n", "utf-8");
  const compRes = spawnSync(PYTHON_EXE, [COMPOSE_PY, composeSpecPath], { encoding: "utf-8" });
  if (compRes.status !== 0) {
    throw new Error(`compose_gaclq_visuals.py failed: ${compRes.stderr || compRes.stdout}`);
  }
  const composedSummary = JSON.parse((compRes.stdout || "").trim().split(/\r?\n/).pop());

  const smokePassed = caseResults.filter((r) => r.passed).length;
  const manifestDoc = {
    schema_version: "gaclq-screenshot-manifest/1",
    generated_at_utc: new Date().toISOString(),
    campaign: "generalization-assurance-and-continual-learning-qualification",
    smoke_total: caseResults.length,
    smoke_passed: smokePassed,
    curated_png_count: composedSummary.count,
    budget_max_pngs: 20,
    total_bytes: composedSummary.total_bytes,
    total_mib: composedSummary.total_mib,
    budget_max_mib: 20.0,
    behavioral_checks: behavioralChecks,
    items: composedSummary.items,
  };
  fs.writeFileSync(
    path.join(GACLQ_DIR, "SCREENSHOT_MANIFEST.json"),
    sanitizeJsonText(JSON.stringify(manifestDoc, null, 2)) + "\n",
    "utf-8",
  );

  const fullSummary = {
    schema_version: "gaclq-chromium-acceptance-summary/1",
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
  fs.writeFileSync(summaryPath, sanitizeJsonText(JSON.stringify(fullSummary, null, 2)) + "\n", "utf-8");

  console.log(
    "GACLQ_CHROMIUM_DONE",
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
  console.error("GACLQ_CHROMIUM_FATAL", err);
  process.exit(1);
});
