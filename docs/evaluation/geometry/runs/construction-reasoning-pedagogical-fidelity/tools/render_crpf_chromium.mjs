// Zero-port Headless Chromium Acceptance & Visual Proof Suite for CRPF.
import { spawn } from "node:child_process";
import crypto from "node:crypto";
import fs from "node:fs";
import { createRequire } from "node:module";
import path from "node:path";
import readline from "node:readline";
import { fileURLToPath } from "node:url";
import zlib from "node:zlib";

const TOOLS_DIR = path.dirname(fileURLToPath(import.meta.url));
const CRPF_DIR = path.resolve(TOOLS_DIR, "..");
const WT01_DIR = path.resolve(CRPF_DIR, "../../../../..");
const MAIN_ROOT = path.resolve(WT01_DIR, "../../..");
const MAIN_FRONTEND_PKG = path.join(MAIN_ROOT, "frontend", "package.json");
const WT01_DIST_DIR = path.join(WT01_DIR, "frontend", "dist");
const PYTHON_EXE = path.join(MAIN_ROOT, "backend", ".venv", "Scripts", "python.exe");
const WORKER_PY = path.join(TOOLS_DIR, "crpf_asgi_step_edit_worker.py");
const CRPF_WORK =
  process.env.AXO_CRPF_WORK_ROOT ||
  path.resolve(MAIN_ROOT, "..", "..", "axo-storage", "research", "SS2", "crpf-working");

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
  const localAppData = process.env.LOCALAPATA || process.env.LOCALAPPDATA || "";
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
  request(method, urlPath, body = null, headers = {}, role = "teacher") {
    const id = this.nextId++;
    return new Promise((resolve, reject) => {
      this.pending.set(id, { resolve, reject });
      this.proc.stdin.write(JSON.stringify({ id, method, path: urlPath, body, headers, role }) + "\n");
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
  await page.goto("https://crpf-preview.invalid/app", { waitUntil: "domcontentloaded", timeout: 25000 });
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
  return 0;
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
  const inPath = path.join(CRPF_WORK, "crpf_envelopes.json");
  const workAllDir = path.join(CRPF_WORK, "screenshots", "all");
  const proofDir = path.join(CRPF_DIR, "screenshots");
  const outJson = path.join(CRPF_WORK, "crpf_chromium_report.json");
  fs.mkdirSync(workAllDir, { recursive: true });
  fs.mkdirSync(proofDir, { recursive: true });

  const inDoc = JSON.parse(fs.readFileSync(inPath, "utf-8"));
  const genEnvs = inDoc.generated_envelopes || [];
  const sampleEnvs = inDoc.sample_envelopes || [];
  const extEnvs = inDoc.generalization_envelopes || [];
  const allEnvs = [...genEnvs, ...extEnvs, ...sampleEnvs];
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
    const rel = path.relative(CRPF_DIR, filePath).replace(/\\/g, "/");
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
    return ctx.route("https://crpf-preview.invalid/**", async (route) => {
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
                email: isTeacher ? "teacher-crpf@algosim.test" : "student-crpf@algosim.test",
                displayName: isTeacher ? "GV CRPF" : "HS CRPF",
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
    // PART 1: RENDER ALL 55 CASES (21 UCPFSQ + 12 GENERALIZATION + 22 SAMPLES) AS STUDENT
    const ctx = await browser.newContext({ viewport: { width: 1280, height: 800 }, deviceScaleFactor: 1, ignoreHTTPSErrors: true });
    await installRoute(ctx);
    const page = await ctx.newPage();

    const curatedFinalMap = {
      P75_01_dpp_rect_pyr: ["crpf_01_p75_01_final.png", "P75_01 rectangular pyramid final"],
      P75_12_alp_rtri_pyr: ["crpf_02_p75_12_final.png", "P75_12 right triangle pyramid line-plane angle"],
      P75_17_dih_sq_pyr: ["crpf_03_p75_17_final.png", "P75_17 square pyramid dihedral angle"],
      S2_17_prism_eqtri23_dihedral_ApBC_ABC: ["crpf_04_s2_17_final.png", "S2_17 prism dihedral"],
      P75_07_skew_sq_pyr: ["crpf_05_p75_07_plan1.png", "P75_07 skew lines Plan 1"],
      CRPF_GEN_06_CONE_PAR_SEC_RENAMED: ["crpf_06_gen06_cone_renamed_final.png", "CRPF_GEN_06 renamed cone center P"],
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
        source_set: meta.is_reference_sample ? "official_sample_22" : (caseId.startsWith("CRPF_GEN_") ? "crpf_generalization_12" : "ucpfsq_21"),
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
          await page.waitForTimeout(250);
          rec.webgl_ready = (await page.locator(".geo3d").first().getAttribute("data-webgl-phase")) === "healthy";
          const stepRows = page.locator("#dock-steps-ul .step-row");
          rec.step_count_dom = await stepRows.count();
          if (rec.step_count_dom > 0) {
            await stepRows.nth(rec.step_count_dom - 1).click();
            await waitForSettledScene(page, hasAnySphere(env) ? 1550 : 850);
          }
          const cBuf = await page.locator(".geo3d-canvas canvas").first().screenshot({ type: "png" });
          rec.canvas_non_blank_final = Boolean(analyzePngNonBlank(cBuf).non_blank);
          rec.student_pencil_hidden = (await page.locator(".step-edit-pencil-btn").count()) === 0;
          rec.yellow_goal_summary_count = await page.locator("#dock-goal-summary").count();

          const wsText = await page.locator(".axo-workspace-v62").innerText();
          const dchk = checkDomSafety(wsText, env.problem_statement || "", meta.forbidden_target_tokens || []);
          rec.dom_answer_leaks = dchk.dom_answer_leaks;
          rec.dom_machine_id_leaks = dchk.dom_machine_id_leaks;
          rec.dom_has_boilerplate = dchk.has_boilerplate;

          const outAllPath = path.join(workAllDir, `${caseId}.png`);
          await page.screenshot({ path: outAllPath, type: "png" });
          if (curatedFinalMap[caseId]) {
            const [cname, cnote] = curatedFinalMap[caseId];
            const cp = path.join(proofDir, cname);
            fs.copyFileSync(outAllPath, cp);
            recordCurated(cp, `final_${caseId}`, caseId, cnote, rec.step_count_dom - 1);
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

    // PART 2: STEP-BY-STEP PROOFS (CONE, CYLINDER, S2_19, 3-PERP, DIHEDRAL, MULTIPLAN, SKEW INTER-FOOT, SPHERE 4-BEAT)
    // A. CPSEQ_CURVED_CONE_1 point provenance step-by-step (dynamically resolve step indices)
    {
      const env = envById.get("CPSEQ_CURVED_CONE_1");
      const coneSteps = env?.scene3d?.formation?.steps || [];
      const findIdx = (pred) => coneSteps.findIndex((st) => pred(st.created_ids || []));
      const solidIdx = findIdx((c) => c.includes("csolid_main"));
      const abcIdx = findIdx((c) => c.includes("A") && c.includes("B") && c.includes("C"));
      const plqIdx = findIdx((c) => c.includes("pl_Q"));
      const csecIdx = findIdx((c) => c.includes("csec_1"));
      const sphIdx = findSphereStepIndex(env);
      await openEnvelope(page, (e) => { activeEnvelope = e; }, env);
      const stepRows = page.locator("#dock-steps-ul .step-row");
      const visByStep = {};
      for (const [idx, tag] of [
        [0, "cone_s0_base"],
        [solidIdx, "cone_s2_solid"],
        [abcIdx, "cone_s3_abc_after_cone"],
        [plqIdx, "cone_s4_plq"],
        [csecIdx, "cone_s5_csec_mnk"],
        [sphIdx, "cone_sph_circum_settled"],
      ]) {
        await stepRows.nth(idx).click();
        await waitForSettledScene(page, idx === sphIdx ? 1650 : 800);
        const fp = path.join(proofDir, `proof_${tag}.png`);
        await page.screenshot({ path: fp, type: "png" });
        recordCurated(fp, tag, "CPSEQ_CURVED_CONE_1", `Cone step ${idx} (${tag})`, idx);
        visByStep[idx] = (await visiblePointLabelIds(page)).map((x) => x.id);
      }
      const noPrematureABC = [0, solidIdx].every((i) => !["A", "B", "C"].some((k) => visByStep[i].includes(k)));
      const abcReleased = ["A", "B", "C"].every((k) => visByStep[abcIdx].includes(k));
      const noPrematureMNK = [0, solidIdx, abcIdx, plqIdx].every((i) => !["M", "N", "K"].some((k) => visByStep[i].includes(k)));
      const mnkWithSection = ["M", "N", "K"].every((k) => visByStep[csecIdx].includes(k));
      proofChecks.cone_provenance = {
        indices: { solidIdx, abcIdx, plqIdx, csecIdx, sphIdx },
        no_premature_abc_before_released: noPrematureABC,
        abc_released_after_cone: abcReleased && abcIdx > solidIdx,
        no_premature_mnk_before_csec: noPrematureMNK,
        mnk_released_with_csec: mnkWithSection && csecIdx > plqIdx,
        passed: noPrematureABC && abcReleased && abcIdx > solidIdx && noPrematureMNK && mnkWithSection && csecIdx > plqIdx,
      };
    }

    // B. CPSEQ_CURVED_CYL_1 point provenance step-by-step
    {
      const env = envById.get("CPSEQ_CURVED_CYL_1");
      await openEnvelope(page, (e) => { activeEnvelope = e; }, env);
      const stepRows = page.locator("#dock-steps-ul .step-row");
      const visByStep = {};
      for (const [idx, tag] of [
        [2, "cyl_s2_solid"],
        [3, "cyl_s3_d_after_solid"],
        [4, "cyl_s4_abc_pl"],
        [6, "cyl_s6_chord_perp_oh"],
      ]) {
        await stepRows.nth(idx).click();
        await waitForSettledScene(page, 850);
        const fp = path.join(proofDir, `proof_${tag}.png`);
        await page.screenshot({ path: fp, type: "png" });
        recordCurated(fp, tag, "CPSEQ_CURVED_CYL_1", `Cylinder step ${idx} (${tag})`, idx);
        visByStep[idx] = (await visiblePointLabelIds(page)).map((x) => x.id);
      }
      const noPreD = !visByStep[2].includes("D") && !["A", "B", "C"].some((k) => visByStep[2].includes(k));
      const dAt3 = visByStep[3].includes("D") && !["A", "B", "C"].some((k) => visByStep[3].includes(k));
      const abcAt4 = ["A", "B", "C"].every((k) => visByStep[4].includes(k));
      proofChecks.cyl_provenance = {
        no_premature_at_s2: noPreD,
        d_only_at_s3: dAt3,
        abc_at_s4: abcAt4,
        passed: noPreD && dAt3 && abcAt4,
      };
    }

    // C. S2_19 sequential traces (H -> K -> I)
    {
      const env = envById.get("S2_19_rightsq24_parallel_sec_M");
      await openEnvelope(page, (e) => { activeEnvelope = e; }, env);
      const stepRows = page.locator("#dock-steps-ul .step-row");
      const visByStep = {};
      for (const [idx, tag] of [
        [4, "s219_s4_pl_alpha"],
        [5, "s219_s5_trace_mh"],
        [6, "s219_s6_trace_hk"],
        [7, "s219_s7_trace_ki"],
      ]) {
        await stepRows.nth(idx).click();
        await waitForSettledScene(page, 850);
        const fp = path.join(proofDir, `proof_${tag}.png`);
        await page.screenshot({ path: fp, type: "png" });
        recordCurated(fp, tag, "S2_19_rightsq24_parallel_sec_M", `S2_19 sequential trace step ${idx}`, idx);
        visByStep[idx] = (await visiblePointLabelIds(page)).map((x) => x.text);
      }
      const seqOk =
        !visByStep[4].includes("H") &&
        visByStep[5].includes("H") && !visByStep[5].includes("K") && !visByStep[5].includes("I") &&
        visByStep[6].includes("K") && !visByStep[6].includes("I") &&
        visByStep[7].includes("I");
      proofChecks.s219_sequential_traces = { seq_labels: visByStep, passed: seqOk };
    }

    // D. CRPF_GEN_09_OBLIQUE_FOOT_INTERIOR (interior foot M then AH ⊥ SM)
    {
      const env = envById.get("CRPF_GEN_09_OBLIQUE_FOOT_INTERIOR");
      await openEnvelope(page, (e) => { activeEnvelope = e; }, env);
      const stepRows = page.locator("#dock-steps-ul .step-row");
      for (const [idx, tag] of [[3, "gen09_s3_interior_foot_m"], [4, "gen09_s4_ah_perp_sm"]]) {
        await stepRows.nth(idx).click();
        await waitForSettledScene(page, 850);
        const fp = path.join(proofDir, `proof_${tag}.png`);
        await page.screenshot({ path: fp, type: "png" });
        recordCurated(fp, tag, "CRPF_GEN_09_OBLIQUE_FOOT_INTERIOR", `Interior foot 3-perp step ${idx}`, idx);
      }
    }

    // E. P75_01 2-step 3-perps, P75_17 dihedral rays, P75_07 Plan 2 switch, CGVIS_REF_S2 drawer
    {
      const env01 = envById.get("P75_01_dpp_rect_pyr");
      await openEnvelope(page, (e) => { activeEnvelope = e; }, env01);
      const rows01 = page.locator("#dock-steps-ul .step-row");
      await rows01.nth(3).click();
      await waitForSettledScene(page, 800);
      const fp01 = path.join(proofDir, "proof_p75_01_s3_3perp_step1.png");
      await page.screenshot({ path: fp01, type: "png" });
      recordCurated(fp01, "p75_01_s3_3perp_step1", "P75_01_dpp_rect_pyr", "P75_01 Step 3: auxiliary plane (KEF) 3-perp step 1", 3);

      const env17 = envById.get("P75_17_dih_sq_pyr");
      await openEnvelope(page, (e) => { activeEnvelope = e; }, env17);
      const rows17 = page.locator("#dock-steps-ul .step-row");
      await rows17.nth(3).click();
      await waitForSettledScene(page, 800);
      const fp17 = path.join(proofDir, "proof_p75_17_s3_dihedral_rays.png");
      await page.screenshot({ path: fp17, type: "png" });
      recordCurated(fp17, "p75_17_s3_dihedral_rays", "P75_17_dih_sq_pyr", "P75_17 Step 3: outward dihedral rays tia FT & tia FE", 3);

      const env07 = envById.get("P75_07_skew_sq_pyr");
      await openEnvelope(page, (e) => { activeEnvelope = e; }, env07);
      await waitForSettledScene(page, 700);
      await page.locator('[data-testid="construction-plan-switcher"]').hover();
      await page.waitForTimeout(200);
      await page.locator('[data-testid="plan-switcher-next"]').click();
      await waitForSettledScene(page, 850);
      const ind07 = (await page.locator('[data-testid="plan-switcher-indicator"]').innerText()).trim();
      const fp07 = path.join(proofDir, "proof_p75_07_plan2_switched.png");
      await page.screenshot({ path: fp07, type: "png" });
      recordCurated(fp07, "p75_07_plan2_switched", "P75_07_skew_sq_pyr", `P75_07 switched to ${ind07}`, 0);
      proofChecks.p75_07_switcher = { indicator_after_next: ind07, switched_ok: ind07.startsWith("Cách 2/") };

      const envS2 = envById.get("CGVIS_REF_S2_CONSTRAINED_SECTION");
      await openEnvelope(page, (e) => { activeEnvelope = e; }, envS2);
      const s2Row = page.locator("#dock-steps-ul .step-row", { hasText: /song song với JK|nối MH/i }).first();
      await s2Row.click();
      await waitForSettledScene(page, 850);
      const s2Toggle = page.locator("[data-step-evidence-toggle]").first();
      if ((await s2Toggle.count()) >= 1) {
        await s2Toggle.click();
        await page.waitForTimeout(250);
      }
      const fpS2 = path.join(proofDir, "proof_cgvis_s2_trace_drawer.png");
      await page.screenshot({ path: fpS2, type: "png" });
      recordCurated(fpS2, "cgvis_s2_trace_drawer", "CGVIS_REF_S2_CONSTRAINED_SECTION", "CGVIS_REF_S2 parallel trace MH with theorem drawer expanded", 7);
    }

    // F. WORKSTREAM G2: 4-BEAT SPHERE FORMATION + REAL WALL-CLOCK PLAYBACK + REVERSIBLE AUX HIDING
    const sphereTimelineProofs = {};
    for (const cid of ["SEC_SPHERE_AT_DIST", "P75_47_mg_rtri", "CPSEQ_CURVED_CONE_1"]) {
      const env = envById.get(cid);
      const sphIdx = findSphereStepIndex(env);
      await openEnvelope(page, (e) => { activeEnvelope = e; }, env);
      const rows = page.locator("#dock-steps-ul .step-row");

      // Wall-clock real-time trigger BEFORE manual scrub override
      const wallSamples = [];
      if (cid === "SEC_SPHERE_AT_DIST") {
        // SimulationWorkspace opens on final step (idx=3). Click step 0 once (jump 3->0), wait briefly, then click step 0 again to bump replayNonce for clean t=0 wall-clock formation!
        await rows.nth(0).click();
        await page.waitForTimeout(300);
        await rows.nth(0).click();
        for (const waitDelta of [90, 360, 460, 750]) {
          await page.waitForTimeout(waitDelta);
          const st = await page.evaluate(() => window.__geo3d_sphere_formation_state || null);
          wallSamples.push(st);
          if (waitDelta === 360) {
            const mp = path.join(proofDir, `sphere_${cid}_wallclock_mid.png`);
            await page.screenshot({ path: mp, type: "png" });
            recordCurated(mp, `sphere_${cid}_wallclock_mid`, cid, `${cid} natural wall-clock mid-formation`, sphIdx);
          }
        }
        await waitForSettledScene(page, 900);
        wallSamples.push(await page.evaluate(() => window.__geo3d_sphere_formation_state || null));
      } else {
        await rows.nth(Math.max(0, sphIdx - 1)).click();
        await waitForSettledScene(page, 600);
        await rows.nth(sphIdx).click(); // Forward step triggers SPHERE_FORMATION_DURATION_MS!
        for (const waitDelta of [90, 360, 460, 750]) {
          await page.waitForTimeout(waitDelta);
          const st = await page.evaluate(() => window.__geo3d_sphere_formation_state || null);
          wallSamples.push(st);
          if (waitDelta === 360) {
            const mp = path.join(proofDir, `sphere_${cid}_wallclock_mid.png`);
            await page.screenshot({ path: mp, type: "png" });
            recordCurated(mp, `sphere_${cid}_wallclock_mid`, cid, `${cid} forward-step natural wall-clock mid-formation`, sphIdx);
          }
        }
        wallSamples.push(await page.evaluate(() => window.__geo3d_sphere_formation_state || null));
      }

      // Controlled 4-beat proof (p = 0.10, 0.38, 0.74, 1.00) on that exact step
      const beatStates = {};
      const beatBufs = {};
      let beat1Labels = [];
      for (const [bKey, pVal] of [["b1_p010", 0.10], ["b2_p038", 0.38], ["b3_p074", 0.74], ["b4_p100", 1.00]]) {
        await page.evaluate((p) => { window.__geo3d_set_sphere_formation_progress?.(p); }, pVal);
        await page.waitForTimeout(160);
        beatStates[bKey] = await page.evaluate(() => window.__geo3d_sphere_formation_state || null);
        if (bKey === "b1_p010") {
          beat1Labels = (await visiblePointLabelIds(page)).map((x) => x.id);
        }
        const bp = path.join(proofDir, `sphere_${cid}_${bKey}.png`);
        await page.screenshot({ path: bp, type: "png" });
        beatBufs[bKey] = await page.locator(".geo3d-canvas canvas").first().screenshot({ type: "png" });
        recordCurated(bp, `sphere_${cid}_${bKey}`, cid, `${cid} Step ${sphIdx} beat ${bKey} (p=${pVal})`, sphIdx);
      }
      await page.evaluate(() => { window.__geo3d_set_sphere_formation_progress?.(null); });

      const d12 = comparePngMeanAbsDiff(beatBufs.b1_p010, beatBufs.b2_p038);
      const d23 = comparePngMeanAbsDiff(beatBufs.b2_p038, beatBufs.b3_p074);
      const d34 = comparePngMeanAbsDiff(beatBufs.b3_p074, beatBufs.b4_p100);
      const beatsOk =
        beatStates.b1_p010?.uRad === 0 && beatStates.b1_p010?.uShell === 0 &&
        beatStates.b2_p038?.uRad > 0 && beatStates.b2_p038?.uShell === 0 &&
        beatStates.b3_p074?.uShell > 0 && beatStates.b3_p074?.uShell < 1 &&
        beatStates.b4_p100?.uShell === 1 &&
        d12 > 0.0001 && d23 > 0.0002 && d34 > 0.0001;

      const existingVertexKeepOk =
        cid === "P75_47_mg_rtri" ? beat1Labels.includes("K") :
        cid === "CPSEQ_CURVED_CONE_1" ? beat1Labels.includes("S") : true;

      const wallProgs = wallSamples.map((s) => s?.progress ?? -1);
      const wallRealtimeOk =
        wallProgs.some((p) => p >= 0 && p < 0.99) &&
        wallProgs[wallProgs.length - 1] >= 0.99 &&
        wallProgs.every((p, idx) => idx === 0 || p >= wallProgs[idx - 1]);

      // Reversible aux hiding check on P75_47_mg_rtri (sphIdx-1 -> sphIdx settled -> sphIdx-1)
      let revCheck = null;
      if (cid === "P75_47_mg_rtri" && sphIdx >= 1) {
        const canvasLoc = page.locator(".geo3d-canvas canvas").first();
        await rows.nth(sphIdx - 1).click();
        await waitForSettledScene(page, 900);
        const bufPre = await canvasLoc.screenshot({ type: "png" });
        await rows.nth(sphIdx).click();
        await waitForSettledScene(page, 1650);
        const bufSph = await canvasLoc.screenshot({ type: "png" });
        await rows.nth(sphIdx - 1).click();
        await waitForSettledScene(page, 900);
        const bufBack = await canvasLoc.screenshot({ type: "png" });
        const dRestore = comparePngMeanAbsDiff(bufPre, bufBack);
        const dForward = comparePngMeanAbsDiff(bufPre, bufSph);
        revCheck = { diff_forward: dForward, diff_restored: dRestore, reversible_ok: dForward > 0.002 && dRestore <= 0.005 };
      }

      sphereTimelineProofs[cid] = {
        sphere_step_index: sphIdx,
        beats_state: beatStates,
        pixel_diffs: { b1_to_b2: d12, b2_to_b3: d23, b3_to_b4: d34 },
        beat1_visible_labels: beat1Labels,
        existing_vertex_kept_in_beat1: existingVertexKeepOk,
        wall_clock_progresses: wallProgs,
        wall_clock_realtime_ok: wallRealtimeOk,
        beats_ok: beatsOk,
        reversible_hiding: revCheck,
        passed: beatsOk && existingVertexKeepOk && wallRealtimeOk && (revCheck ? revCheck.reversible_ok : true),
      };
    }
    proofChecks.sphere_formation_g2 = sphereTimelineProofs;

    // Sample reversible hiding (chop-mat-cau-ngoai-tiep)
    {
      const env = envById.get("chop-mat-cau-ngoai-tiep");
      await openEnvelope(page, (e) => { activeEnvelope = e; }, env);
      const stepRows = page.locator("#dock-steps-ul .step-row");
      const canvasLoc = page.locator(".geo3d-canvas canvas").first();

      await stepRows.nth(13).click();
      await waitForSettledScene(page, 900);
      const p14a = path.join(proofDir, "proof_sample_circ_s14_shown.png");
      await page.screenshot({ path: p14a, type: "png" });
      const buf14a = await canvasLoc.screenshot({ type: "png" });
      recordCurated(p14a, "sample_circ_s14_shown", "chop-mat-cau-ngoai-tiep", "Sample circumsphere Step 14 auxiliary shown", 13);

      await stepRows.nth(14).click();
      await waitForSettledScene(page, 1650);
      const p15 = path.join(proofDir, "proof_sample_circ_s15_hidden.png");
      await page.screenshot({ path: p15, type: "png" });
      const buf15 = await canvasLoc.screenshot({ type: "png" });
      recordCurated(p15, "sample_circ_s15_hidden", "chop-mat-cau-ngoai-tiep", "Sample circumsphere Step 15 settled aux hidden", 14);

      await stepRows.nth(13).click();
      await waitForSettledScene(page, 900);
      const p14b = path.join(proofDir, "proof_sample_circ_s14_restored.png");
      await page.screenshot({ path: p14b, type: "png" });
      const buf14b = await canvasLoc.screenshot({ type: "png" });
      recordCurated(p14b, "sample_circ_s14_restored", "chop-mat-cau-ngoai-tiep", "Sample circumsphere Step 14 auxiliary restored", 13);

      const dF = comparePngMeanAbsDiff(buf14a, buf15);
      const dR = comparePngMeanAbsDiff(buf14a, buf14b);
      proofChecks.sample_reversible_hiding = { diff_forward: dF, diff_restored: dR, reversible_ok: dF > 0.002 && dR <= 0.005 };
    }

    await ctx.close();

    // PART 3: LIVE TEACHER STEP EDITOR + STUDENT RBAC CHECK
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

      await stepRow.hover();
      await stepRow.locator(".step-edit-pencil-btn").click();
      await tPage.waitForSelector("textarea.step-edit-textarea", { timeout: 5000 });
      await tPage.locator("textarea.step-edit-textarea").fill("Lấy điểm M thuộc SA sao cho SM/SA = 1/4");
      await tPage.locator("button.step-edit-btn--run").click();
      await tPage.waitForFunction(({ idx }) => !document.querySelector(`.step-row[data-step="${idx}"] form`), { idx: stepAttr }, { timeout: 15000 });
      await tPage.waitForTimeout(350);
      const updatedTitle = (await stepRow.locator(".step-title").innerText()).replace(/\s+/g, " ").trim();
      const tp2 = path.join(proofDir, "proof_teacher_editor_valid.png");
      await tPage.screenshot({ path: tp2, type: "png" });
      recordCurated(tp2, "teacher_editor_valid", "chop-thiet-dien-ba-diem", "Teacher valid edit committed live", Number(stepAttr));

      await stepRow.hover();
      await stepRow.locator(".step-edit-pencil-btn").click();
      await tPage.waitForSelector("textarea.step-edit-textarea", { timeout: 5000 });
      await tPage.locator("textarea.step-edit-textarea").fill("Lấy điểm M thuộc SZ sao cho SM/SZ = 1/2");
      await tPage.locator("button.step-edit-btn--run").click();
      await tPage.waitForSelector('.step-edit-error[role="alert"]', { timeout: 10000 });
      const errAlertText = (await tPage.locator('.step-edit-error[role="alert"]').innerText()).trim();
      const tp3 = path.join(proofDir, "proof_teacher_editor_invalid.png");
      await tPage.screenshot({ path: tp3, type: "png" });
      recordCurated(tp3, "teacher_editor_invalid", "chop-thiet-dien-ba-diem", "Teacher invalid edit rejected inline", Number(stepAttr));
      await tPage.locator("button.step-edit-btn--cancel").click();

      // Verify student RBAC HTTP 403 rejection directly against WT-01 step-edit API using exact StepEditRequest schema
      const studentProbe = await workerClient.request(
        "POST",
        "/api/simulation/steps/edit",
        {
          session_id: "crpf-rbac-student-check",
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
      proofChecks.teacher_step_editor_and_rbac = {
        edited_step_index: Number(stepAttr),
        valid_edit_committed_ok: updatedTitle.includes("1/4") || updatedTitle.includes("Lấy điểm M"),
        invalid_edit_rejected_ok: errAlertText.length > 0,
        student_api_forbidden_status: studentProbe.status,
        student_rbac_403_ok: studentProbe.status === 403,
        console_error_count: unexpectedTConErr.length,
        expected_invalid_edit_http_logs: tConErr.length - unexpectedTConErr.length,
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

  const g2AllOk = Object.values(proofChecks.sphere_formation_g2 || {}).every((v) => Boolean(v?.passed));
  const proofsOk =
    Boolean(proofChecks.cone_provenance?.passed) &&
    Boolean(proofChecks.cyl_provenance?.passed) &&
    Boolean(proofChecks.s219_sequential_traces?.passed) &&
    Boolean(proofChecks.p75_07_switcher?.switched_ok) &&
    Boolean(proofChecks.sample_reversible_hiding?.reversible_ok) &&
    g2AllOk &&
    Boolean(proofChecks.teacher_step_editor_and_rbac?.valid_edit_committed_ok) &&
    Boolean(proofChecks.teacher_step_editor_and_rbac?.invalid_edit_rejected_ok) &&
    Boolean(proofChecks.teacher_step_editor_and_rbac?.student_rbac_403_ok);

  const report = {
    schema_version: "crpf-chromium-report/1",
    generated_at_utc: new Date().toISOString(),
    served_dist_dir: WT01_DIST_DIR,
    zero_ports_opened: true,
    cases_count: caseResults.length,
    generated_count: genEnvs.length,
    generalization_count: extEnvs.length,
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
    `CRPF_CHROMIUM_DONE cases=${report.cases_count} webgl=${report.webgl_ready_count}/${report.cases_count} allCasesOk=${allCasesOk} proofsOk=${proofsOk} curated=${curatedProofs.length}`,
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
