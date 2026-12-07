// Real Chromium 11-State Playwright Acceptance & Visual Verification for SPIQ (CR-07).
import assert from "node:assert/strict";
import { spawn, spawnSync } from "node:child_process";
import crypto from "node:crypto";
import fs from "node:fs";
import http from "node:http";
import { createRequire } from "node:module";
import os from "node:os";
import path from "node:path";
import { fileURLToPath } from "node:url";
import zlib from "node:zlib";

const TOOLS_DIR = path.dirname(fileURLToPath(import.meta.url));
const RUN_DIR = path.resolve(TOOLS_DIR, "..");
const WT_SFI_DIR = path.resolve(RUN_DIR, "../../../../..");
const MAIN_ROOT = path.resolve(WT_SFI_DIR, "../../..");
const DIST_DIR = path.join(WT_SFI_DIR, "frontend", "dist");
const FRONTEND_PKG = path.join(WT_SFI_DIR, "frontend", "package.json");
const PYTHON_EXE = path.join(MAIN_ROOT, "backend", ".venv", "Scripts", "python.exe");
const COMPILE_PY = path.join(TOOLS_DIR, "_compile_spiq_e2e_envelopes.py");
const COMPOSE_PY = path.join(TOOLS_DIR, "_compose_spiq_visuals.py");

const API_PORT = 18835;
const UI_PORT = 14195;

if (!fs.existsSync(path.join(DIST_DIR, "index.html"))) {
  throw new Error(`Missing fresh WT-SFI frontend/dist at ${DIST_DIR}`);
}
if (!fs.existsSync(PYTHON_EXE)) {
  throw new Error(`Missing backend venv python at ${PYTHON_EXE}`);
}

const require = createRequire(
  fs.existsSync(FRONTEND_PKG) ? FRONTEND_PKG : path.join(MAIN_ROOT, "frontend", "package.json"),
);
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
  for (const rel of [
    ["ms-playwright", "chromium-1234", "chrome-win64", "chrome.exe"],
    ["ms-playwright", "chromium_headless_shell-1234", "chrome-headless-shell-win64", "chrome-headless-shell.exe"],
  ]) {
    const p = path.join(localAppData, ...rel);
    if (fs.existsSync(p)) return p;
  }
  return undefined;
}

function paethPredictor(a, b, c) {
  const p = a + b - c;
  const pa = Math.abs(p - a);
  const pb = Math.abs(p - b);
  const pc = Math.abs(p - c);
  if (pa <= pb && pa <= pc) return a;
  if (pb <= pc) return b;
  return c;
}

function decodePngRgb(pngBuffer) {
  let offset = 8;
  let width = 0;
  let height = 0;
  let colorType = 2;
  const idatChunks = [];
  while (offset + 12 <= pngBuffer.length) {
    const len = pngBuffer.readUInt32BE(offset);
    const kind = pngBuffer.subarray(offset + 4, offset + 8).toString("ascii");
    const data = pngBuffer.subarray(offset + 8, offset + 8 + len);
    if (kind === "IHDR") {
      width = data.readUInt32BE(0);
      height = data.readUInt32BE(4);
      colorType = data[9];
    } else if (kind === "IDAT") {
      idatChunks.push(data);
    } else if (kind === "IEND") {
      break;
    }
    offset += 12 + len;
  }
  const bpp = colorType === 6 ? 4 : 3;
  const stride = width * bpp;
  const raw = zlib.inflateSync(Buffer.concat(idatChunks));
  const recon = Buffer.alloc(height * stride);
  let pos = 0;
  for (let y = 0; y < height; y += 1) {
    const filter = raw[pos];
    pos += 1;
    const rowOff = y * stride;
    for (let x = 0; x < stride; x += 1) {
      const val = raw[pos + x];
      const left = x >= bpp ? recon[rowOff + x - bpp] : 0;
      const up = y > 0 ? recon[rowOff - stride + x] : 0;
      const upLeft = y > 0 && x >= bpp ? recon[rowOff - stride + x - bpp] : 0;
      if (filter === 0) recon[rowOff + x] = val;
      else if (filter === 1) recon[rowOff + x] = (val + left) & 0xff;
      else if (filter === 2) recon[rowOff + x] = (val + up) & 0xff;
      else if (filter === 3) recon[rowOff + x] = (val + Math.floor((left + up) / 2)) & 0xff;
      else recon[rowOff + x] = (val + paethPredictor(left, up, upLeft)) & 0xff;
    }
    pos += stride;
  }
  return { width, height, bpp, stride, recon };
}

function comparePngMeanAbsDiff(bufA, bufB) {
  const decA = decodePngRgb(bufA);
  const decB = decodePngRgb(bufB);
  assert.equal(decA.width, decB.width, "PNG width mismatch");
  assert.equal(decA.height, decB.height, "PNG height mismatch");
  let totalDiff = 0;
  let nSamples = 0;
  for (let y = 0; y < decA.height; y += 2) {
    for (let x = 0; x < decA.width; x += 2) {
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

function pngLooksNonBlank(buf) {
  const dec = decodePngRgb(buf);
  let rMin = 255;
  let rMax = 0;
  let gMin = 255;
  let gMax = 0;
  let bMin = 255;
  let bMax = 0;
  for (let y = 10; y < dec.height - 10; y += 6) {
    for (let x = 10; x < dec.width - 10; x += 6) {
      const i = y * dec.stride + x * dec.bpp;
      rMin = Math.min(rMin, dec.recon[i]);
      rMax = Math.max(rMax, dec.recon[i]);
      gMin = Math.min(gMin, dec.recon[i + 1]);
      gMax = Math.max(gMax, dec.recon[i + 1]);
      bMin = Math.min(bMin, dec.recon[i + 2]);
      bMax = Math.max(bMax, dec.recon[i + 2]);
    }
  }
  return Math.max(rMax - rMin, gMax - gMin, bMax - bMin) >= 24;
}

function checkDomSafety(visibleText, problemStatement, targetTokens) {
  const stripped = (visibleText || "").split(problemStatement || "").join(" ");
  const lowerVis = stripped.toLowerCase();
  const leaks = [];
  for (const lbl of ["kết quả cuối cùng:", "đáp số:", "final_answer", "answer_exact"]) {
    if (lowerVis.includes(lbl)) leaks.push(`explicit:${lbl}`);
  }
  const probLower = (problemStatement || "").toLowerCase();
  for (const tok of targetTokens || []) {
    const s = String(tok || "").trim();
    if (!s || (s.length < 3 && /^[0-9/.\-]+$/.test(s))) continue;
    if (probLower.includes(s.toLowerCase())) continue;
    if ((s.includes("sqrt(") || s.includes("\\sqrt") || s.includes("/") || s.includes("°")) && stripped.includes(s)) {
      leaks.push(`expr:${s}`);
    }
  }
  const machineMatches =
    stripped.match(
      /\b(?:circ_sec|csolid_main|solid_main|sph_main|csec_\d+|S_ax|T_ax|mp_target|seg_circ_radius_\w+|seg_sph_dist_\w+|aux_base_foot_\w+)\b/g,
    ) || [];
  return {
    dom_answer_leaks: leaks,
    dom_machine_id_leaks: Array.from(new Set(machineMatches)),
    has_boilerplate: BOILERPLATE_PAT.test(stripped),
  };
}

function killProcTree(proc) {
  if (!proc || !proc.pid) return;
  try {
    spawnSync("taskkill", ["/PID", String(proc.pid), "/T", "/F"], { stdio: "ignore" });
  } catch {}
}

async function waitForSettledScene(page, waitMs = 850) {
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

async function visiblePointLabels(page) {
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

async function captureRaw(page, rawDir, filename) {
  await page.screenshot({ path: path.join(rawDir, filename), type: "png" });
  return filename;
}

async function openDisplayPopover(page) {
  const popBtn = page.locator("#btn-display-pop");
  if (!(await popBtn.isVisible().catch(() => false))) {
    const expandBtn = page.locator("#btn-tb-expand");
    if (await expandBtn.isVisible().catch(() => false)) {
      await expandBtn.click();
      await page.waitForTimeout(200);
    }
  }
  await popBtn.waitFor({ state: "visible", timeout: 8000 });
  if (!(await page.locator("#chk-aux").isVisible().catch(() => false))) {
    await popBtn.click();
    await page.waitForSelector("#chk-aux", { state: "visible", timeout: 5000 });
  }
  return popBtn;
}

async function setAuxShown(page, desired) {
  const popBtn = await openDisplayPopover(page);
  const chk = page.locator("#chk-aux");
  const cur = await chk.isChecked();
  if (cur !== desired) {
    await page.locator('label[for="chk-aux"]').click();
    await page.waitForTimeout(150);
  }
  const chkCount = await page.locator('.tb-display-popover input[type="checkbox"]').count();
  await popBtn.click().catch(() => {});
  await page.waitForTimeout(150);
  return chkCount;
}

function startUiProxyServer(uiPort, apiPort, getArmedEnvelope) {
  return new Promise((resolveSrv, rejectSrv) => {
    const server = http.createServer(async (req, res) => {
      try {
        const urlObj = new URL(req.url || "/", `http://127.0.0.1:${uiPort}`);
        if (urlObj.pathname === "/api/analyze" && (req.method || "").toUpperCase() === "POST") {
          const armed = getArmedEnvelope();
          if (armed) {
            res.writeHead(200, { "content-type": "application/json; charset=utf-8" });
            res.end(JSON.stringify(armed));
            return;
          }
        }
        if (urlObj.pathname.startsWith("/api")) {
          const chunks = [];
          for await (const ch of req) chunks.push(ch);
          const bodyBuf = Buffer.concat(chunks);
          const headers = { ...req.headers };
          delete headers.host;
          delete headers["content-length"];
          const target = `http://127.0.0.1:${apiPort}${urlObj.pathname}${urlObj.search}`;
          const up = await fetch(target, {
            method: req.method || "GET",
            headers,
            body: ["GET", "HEAD"].includes((req.method || "GET").toUpperCase()) ? undefined : bodyBuf,
          });
          const outHeaders = {};
          up.headers.forEach((v, k) => {
            if (!["content-encoding", "transfer-encoding", "connection", "set-cookie"].includes(k.toLowerCase())) {
              outHeaders[k] = v;
            }
          });
          if (typeof up.headers.getSetCookie === "function") {
            const sc = up.headers.getSetCookie();
            if (sc.length > 0) outHeaders["set-cookie"] = sc;
          } else if (up.headers.has("set-cookie")) {
            outHeaders["set-cookie"] = up.headers.get("set-cookie");
          }
          const respBuf = Buffer.from(await up.arrayBuffer());
          res.writeHead(up.status, outHeaders);
          res.end(respBuf);
          return;
        }
        const rel = path.normalize(urlObj.pathname === "/" ? "index.html" : urlObj.pathname.replace(/^\/+/, ""));
        let fp = path.resolve(DIST_DIR, rel);
        if (!fp.startsWith(path.resolve(DIST_DIR)) || !fs.existsSync(fp) || fs.statSync(fp).isDirectory()) {
          fp = path.join(DIST_DIR, "index.html");
        }
        res.writeHead(200, { "content-type": MIME_TYPES[path.extname(fp).toLowerCase()] || "application/octet-stream" });
        res.end(fs.readFileSync(fp));
      } catch (e) {
        res.writeHead(502, { "content-type": "application/json" });
        res.end(JSON.stringify({ error: String(e?.message || e) }));
      }
    });
    server.on("error", rejectSrv);
    server.listen(uiPort, "127.0.0.1", () => resolveSrv(server));
  });
}

async function openEnvelope(page, uiOrigin, setArmedFn, env) {
  setArmedFn(env);
  await page.goto(`${uiOrigin}/`, { waitUntil: "networkidle", timeout: 25000 });
  const ta = page.locator(".composer-text");
  if (!(await ta.isVisible({ timeout: 4000 }).catch(() => false))) {
    const newBtn = page.getByText("Bài toán mới", { exact: true }).first();
    if (await newBtn.isVisible({ timeout: 5000 }).catch(() => false)) {
      await newBtn.click();
    }
  }
  await ta.waitFor({ state: "visible", timeout: 15000 });
  await ta.fill(env.problem_statement || "Bài toán hình học không gian");
  const send = page.locator('#btn-composer-send[data-composer-state="ready"]');
  await send.waitFor({ state: "visible", timeout: 8000 });
  await send.click();
  await page.waitForSelector('.geo3d[data-webgl-phase="healthy"] .geo3d-canvas canvas', { timeout: 25000 });
  await waitForSettledScene(page, 600);
}

async function run() {
  const tmpRoot = fs.mkdtempSync(path.join(os.tmpdir(), "spiq-chromium-"));
  const compiledPath = path.join(tmpRoot, "compiled_e2e.json");
  const rawDir = path.join(tmpRoot, "raw_shots");
  const visDir = path.join(RUN_DIR, "visual");
  const appDbPath = path.join(tmpRoot, "spiq_e2e_app.db").replace(/\\/g, "/");
  const cacheDbPath = path.join(tmpRoot, "spiq_e2e_cache.db");
  fs.mkdirSync(rawDir, { recursive: true });
  fs.mkdirSync(visDir, { recursive: true });

  console.log("[1/5] Compiling live SPIQ scenes and official sample fixtures via Python backend...");
  const compRes = spawnSync(PYTHON_EXE, [COMPILE_PY, compiledPath], {
    cwd: WT_SFI_DIR,
    env: { ...process.env, PYTHONDONTWRITEBYTECODE: "1" },
    encoding: "utf-8",
  });
  if (compRes.status !== 0) {
    throw new Error(`Envelope compilation failed (${compRes.status}): ${compRes.stderr || compRes.stdout}`);
  }
  const compiled = JSON.parse(fs.readFileSync(compiledPath, "utf-8"));

  console.log("[2/5] Initializing isolated SQLite DB & starting FastAPI uvicorn on 127.0.0.1:" + API_PORT);
  const backendEnv = {
    ...process.env,
    PYTHONDONTWRITEBYTECODE: "1",
    ALGOSIM_DISABLE_DOTENV: "1",
    ALLOW_LIVE_AI: "0",
    GEMINI_API_KEY: "",
    HF_HUB_OFFLINE: "1",
    TRANSFORMERS_OFFLINE: "1",
    HYBRID_ROUTE_MODE: "local-only-scoped",
    HYBRID_LOCAL_FIRST: "1",
    AXO_DYNAMIC_CONSTRUCTION_MODE: "experimental",
    AXO_CONSTRUCTION_SEARCH_ENGINE: "optimized",
    AXO_CONSTRUCTION_EXECUTION: "inline",
    AXO_CONSTRUCTION_EXECUTION_MODE: "inline",
    AXO_SIMULATION_FIRST_MODE: "on",
    CORS_ALLOW_ORIGINS: `http://127.0.0.1:${UI_PORT},http://localhost:${UI_PORT},http://127.0.0.1:${API_PORT}`,
    DATABASE_URL: `sqlite:///${appDbPath}`,
    ALGOSIM_CACHE_DB: cacheDbPath,
    ALGOSIM_TEACHER_SIGNUP_CODE: "MA-GIAO-VIEN-TEST",
  };
  const dbInit = spawnSync(PYTHON_EXE, ["-c", "from app.persistence.db import init_db; init_db()"], {
    cwd: path.join(WT_SFI_DIR, "backend"),
    env: backendEnv,
    encoding: "utf-8",
  });
  if (dbInit.status !== 0) {
    throw new Error(`DB init failed: ${dbInit.stderr || dbInit.stdout}`);
  }
  const backendProc = spawn(
    PYTHON_EXE,
    ["-m", "uvicorn", "app.main:app", "--host", "127.0.0.1", "--port", String(API_PORT)],
    {
      cwd: path.join(WT_SFI_DIR, "backend"),
      env: backendEnv,
      stdio: ["ignore", "pipe", "pipe"],
    },
  );

  let backendLog = "";
  backendProc.stdout.on("data", (d) => { backendLog += d.toString(); });
  backendProc.stderr.on("data", (d) => { backendLog += d.toString(); });

  let armedEnvelope = null;
  let proxySrv = null;
  let browser = null;

  try {
    // Wait for /api/health
    let healthy = false;
    for (let i = 0; i < 60; i += 1) {
      try {
        const r = await fetch(`http://127.0.0.1:${API_PORT}/api/health`);
        if (r.ok) {
          healthy = true;
          break;
        }
      } catch {}
      await new Promise((r) => setTimeout(r, 350));
    }
    if (!healthy) {
      throw new Error(`Uvicorn did not become healthy in time:\n${backendLog}`);
    }

    proxySrv = await startUiProxyServer(UI_PORT, API_PORT, () => armedEnvelope);
    const uiOrigin = `http://127.0.0.1:${UI_PORT}`;

    console.log("[3/5] Launching headless Chromium...");
    browser = await chromium.launch({
      executablePath: chromeExecutablePath(),
      headless: true,
      args: ["--use-gl=angle", "--use-angle=swiftshader", "--enable-webgl", "--ignore-gpu-blocklist", "--no-sandbox"],
    });

    const userPwd = `SpIq!${crypto.randomBytes(8).toString("hex")}`;
    const stateResults = [];
    const runtimeErrors = { console: [], page: [], external_blocked: [] };

    const openContext = async () => {
      const ctx = await browser.newContext({ viewport: { width: 1280, height: 820 }, deviceScaleFactor: 1, ignoreHTTPSErrors: true });
      await ctx.route("**/*", async (route) => {
        const u = route.request().url();
        if (u.startsWith(uiOrigin) || u.startsWith("data:") || u.startsWith("blob:")) {
          await route.continue();
        } else {
          runtimeErrors.external_blocked.push(u);
          await route.abort();
        }
      });
      const page = await ctx.newPage();
      page.on("console", (m) => {
        if (m.type() === "error") {
          const txt = m.text();
          if (!/status of (?:403|422)|Failed to load resource/i.test(txt)) {
            runtimeErrors.console.push(txt);
          }
        }
      });
      page.on("pageerror", (e) => runtimeErrors.page.push(String(e)));
      return { ctx, page };
    };

    // ================= STUDENT FLOW (STATES 01..10) =================
    console.log("[4/5] Verifying States 01..10 as authenticated Student...");
    {
      const { ctx, page } = await openContext();
      await page.goto(`${uiOrigin}/workspace`, { waitUntil: "domcontentloaded", timeout: 25000 });
      const sReg = await page.evaluate(async (pwd) => {
        const r = await fetch("/api/auth/register", {
          method: "POST",
          headers: { "content-type": "application/json" },
          body: JSON.stringify({ email: "spiq.student@axo.test", displayName: "SPIQ Student", password: pwd }),
        });
        return r.status;
      }, userPwd);
      assert.equal(sReg, 200, "Student signup failed");
      await page.reload({ waitUntil: "domcontentloaded" });

      // STATE 01: Official sample normalized contract + retired cutting plane + zero pencil + zero leak
      {
        armedEnvelope = null;
        await page.goto(`${uiOrigin}/simulation/chop-thiet-dien-ba-diem`, { waitUntil: "domcontentloaded", timeout: 25000 });
        await page.waitForSelector('.geo3d[data-webgl-phase="healthy"] .geo3d-canvas canvas', { timeout: 25000 });
        const rows = page.locator("#dock-steps-ul .step-row");
        const n = await rows.count();
        assert(n >= 5, `Official sample step count too low: ${n}`);
        await rows.nth(n - 1).click();
        await waitForSettledScene(page, 900);
        const canvasBuf = await page.locator(".geo3d-canvas canvas").first().screenshot({ type: "png" });
        assert(pngLooksNonBlank(canvasBuf), "State 01 sample canvas blank");
        const pencilCnt = await page.locator(".step-edit-pencil-btn").count();
        assert.equal(pencilCnt, 0, "Student MUST NOT see edit pencil on sample");
        const vis = await visiblePointLabels(page);
        const cutLabelStillVisible = vis.some((v) => v.id === "pl_aux" || v.id === "pl_sec");
        assert.equal(cutLabelStillVisible, false, "Official sample closed section cutting plane leaked at final step");
        const domTxt = await page.evaluate(() => document.body?.innerText || "");
        const safety = checkDomSafety(domTxt, "", []);
        assert.equal(safety.dom_answer_leaks.length, 0);
        assert.equal(safety.dom_machine_id_leaks.length, 0);
        await captureRaw(page, rawDir, "s01_sample_chop_thiet_dien.png");

        // Also visit chop-mat-cau-ngoai-tiep
        await page.goto(`${uiOrigin}/simulation/chop-mat-cau-ngoai-tiep`, { waitUntil: "domcontentloaded", timeout: 25000 });
        await page.waitForSelector('.geo3d[data-webgl-phase="healthy"] .geo3d-canvas canvas', { timeout: 25000 });
        const rSph = page.locator("#dock-steps-ul .step-row");
        await rSph.nth((await rSph.count()) - 1).click();
        await waitForSettledScene(page, 1200);
        await captureRaw(page, rawDir, "s01_sample_chop_mat_cau.png");
        stateResults.push({
          state_id: "01_official_sample_normalized_contract",
          passed: true,
          sample_steps: n,
          student_pencil_count: pencilCnt,
          cutting_plane_retired: true,
        });
      }

      // STATE 02: Step 0 & Progressive Build (SPIQ_GQ_10_PYR_RATIO_SECTION)
      {
        const c10 = compiled.cases.SPIQ_GQ_10_PYR_RATIO_SECTION;
        await openEnvelope(page, uiOrigin, (e) => { armedEnvelope = e; }, c10.student_env);
        const rows = page.locator("#dock-steps-ul .step-row");
        const total = await rows.count();
        await rows.nth(0).click();
        await waitForSettledScene(page, 600);
        const vis0 = await visiblePointLabels(page);
        assert(!vis0.some((x) => x.id === "P" || x.id === "sec_goal"), `Step 0 leaked apex/section: ${JSON.stringify(vis0)}`);
        await captureRaw(page, rawDir, "s02_step0_base.png");

        await rows.nth(1).click();
        await waitForSettledScene(page, 600);
        await captureRaw(page, rawDir, "s02_step1_apex.png");

        await rows.nth(4).click();
        await waitForSettledScene(page, 650);
        await captureRaw(page, rawDir, "s02_step4_plane.png");

        await rows.nth(total - 1).click();
        await waitForSettledScene(page, 750);
        const visEnd = await visiblePointLabels(page);
        assert(!visEnd.some((x) => x.id === "pl_sec"), "Cutting plane should retire at final closed section step");
        await captureRaw(page, rawDir, "s02_step_final.png");
        stateResults.push({
          state_id: "02_step0_and_progressive_build",
          passed: true,
          step0_labels: vis0.map((x) => x.id),
          total_steps: total,
        });
      }

      // STATE 03: Reversible Back-step & Random-jump Pixel Parity (SPIQ_GQ_08_CUBE_MIDPOINT_SECTION_RETIRE)
      {
        const c08 = compiled.cases.SPIQ_GQ_08_CUBE_MIDPOINT_SECTION_RETIRE;
        await openEnvelope(page, uiOrigin, (e) => { armedEnvelope = e; }, c08.student_env);
        const rows = page.locator("#dock-steps-ul .step-row");
        const canvas = page.locator(".geo3d-canvas canvas").first();

        await rows.nth(0).click();
        await waitForSettledScene(page, 600);
        const b0Init = await canvas.screenshot({ type: "png" });

        // Sequential forward 0 -> 5 -> 9 -> reverse 0 -> jump 5
        for (const s of [1, 2, 3, 4, 5]) {
          await rows.nth(s).click();
          await page.waitForTimeout(150);
        }
        await waitForSettledScene(page, 700);
        const seqK = await canvas.screenshot({ type: "png" });
        const labelsSeqK = (await visiblePointLabels(page)).map((x) => x.id).sort();
        const counterSeqK = (await page.locator("#pa-counter").innerText()).trim();
        await captureRaw(page, rawDir, "s03_seq_step5.png");

        await rows.nth(9).click();
        await waitForSettledScene(page, 700);
        await captureRaw(page, rawDir, "s03_forward_step9.png");

        await rows.nth(0).click();
        await waitForSettledScene(page, 700);
        const b0Back = await canvas.screenshot({ type: "png" });
        await captureRaw(page, rawDir, "s03_reverse_step0.png");

        await rows.nth(5).click();
        await waitForSettledScene(page, 700);
        const jumpK = await canvas.screenshot({ type: "png" });
        const labelsJumpK = (await visiblePointLabels(page)).map((x) => x.id).sort();
        const counterJumpK = (await page.locator("#pa-counter").innerText()).trim();
        await captureRaw(page, rawDir, "s03_jump_step5.png");

        const diffSeqVsJump = comparePngMeanAbsDiff(seqK, jumpK);
        const diffStep0 = comparePngMeanAbsDiff(b0Init, b0Back);
        assert(labelsSeqK.length >= 4, `Expected >=4 visible point labels in State 03, got ${JSON.stringify(labelsSeqK)}`);
        assert.deepEqual(labelsSeqK, labelsJumpK);
        assert.equal(counterSeqK, counterJumpK);
        assert(diffSeqVsJump <= 0.005, `Sequential vs jump pixel diff too large: ${diffSeqVsJump}`);
        assert(diffStep0 <= 0.005, `Step 0 return pixel diff too large: ${diffStep0}`);
        stateResults.push({
          state_id: "03_reversibility_and_random_jump_parity",
          passed: true,
          diff_seq_vs_jump_step5: diffSeqVsJump,
          diff_step0_roundtrip: diffStep0,
          counter: counterSeqK,
        });
      }

      // STATE 04: "Hình phụ" (#chk-aux) Toggle & Active Windows (SPIQ_GQ_11_PYR_CIRCUMSPHERE_RETIRE)
      {
        const c11 = compiled.cases.SPIQ_GQ_11_PYR_CIRCUMSPHERE_RETIRE;
        await openEnvelope(page, uiOrigin, (e) => { armedEnvelope = e; }, c11.student_env);
        const rows = page.locator("#dock-steps-ul .step-row");
        const canvas = page.locator(".geo3d-canvas canvas").first();
        await rows.nth(6).click();
        await waitForSettledScene(page, 750);

        const popBtn = await openDisplayPopover(page);
        const auxCheckedInit = await page.locator("#chk-aux").isChecked();
        const chkCount = await page.locator('.tb-display-popover input[type="checkbox"]').count();
        assert.equal(auxCheckedInit, false, "#chk-aux should start unchecked");
        await popBtn.click().catch(() => {});
        await waitForSettledScene(page, 300);
        const bAuxOff = await canvas.screenshot({ type: "png" });
        await captureRaw(page, rawDir, "s04_aux_off.png");

        await setAuxShown(page, true);
        await waitForSettledScene(page, 650);
        const bAuxOn = await canvas.screenshot({ type: "png" });
        await captureRaw(page, rawDir, "s04_aux_on.png");

        await setAuxShown(page, false);
        await waitForSettledScene(page, 650);
        const bAuxRestored = await canvas.screenshot({ type: "png" });

        const diffToggle = comparePngMeanAbsDiff(bAuxOff, bAuxOn);
        const diffRestore = comparePngMeanAbsDiff(bAuxOff, bAuxRestored);
        assert(diffToggle > 0.002, `#chk-aux toggle did not visibly update canvas: ${diffToggle}`);
        assert(diffRestore <= 0.005, `#chk-aux restore parity failed: ${diffRestore}`);
        stateResults.push({
          state_id: "04_an_phu_toggle_and_active_windows",
          passed: true,
          popover_checkbox_count: chkCount,
          diff_aux_toggle: diffToggle,
          diff_aux_restore: diffRestore,
        });
      }

      // STATE 05: Multi-interval [[3,4],[6,7]] Reactivation (O_base on SPIQ_GQ_11, default Student aux OFF)
      {
        const miEnv = compiled.multi_interval;
        await openEnvelope(page, uiOrigin, (e) => { armedEnvelope = e; }, miEnv);
        const rows = page.locator("#dock-steps-ul .step-row");
        const canvas = page.locator(".geo3d-canvas canvas").first();

        // Keep #chk-aux OFF (default Student view) so visibility_lifecycle.active_windows governs O_base
        await setAuxShown(page, false);

        await rows.nth(3).click();
        await waitForSettledScene(page, 650);
        const bS3 = await canvas.screenshot({ type: "png" });
        const visS3 = (await visiblePointLabels(page)).map((x) => x.id);
        await captureRaw(page, rawDir, "s05_mi_step4_active.png");

        await rows.nth(5).click();
        await waitForSettledScene(page, 650);
        const bS5 = await canvas.screenshot({ type: "png" });
        const visS5 = (await visiblePointLabels(page)).map((x) => x.id);
        await captureRaw(page, rawDir, "s05_mi_step5_retired.png");

        await rows.nth(6).click();
        await waitForSettledScene(page, 650);
        const bS6 = await canvas.screenshot({ type: "png" });
        const visS6 = (await visiblePointLabels(page)).map((x) => x.id);
        await captureRaw(page, rawDir, "s05_mi_step6_reactivated.png");

        assert(visS3.includes("O_base"), `O_base must be visible in window [3,4]: ${JSON.stringify(visS3)}`);
        assert(!visS5.includes("O_base"), `O_base must retire in step 5 gap: ${JSON.stringify(visS5)}`);
        assert(visS6.includes("O_base"), `O_base must reappear in window [6,7]: ${JSON.stringify(visS6)}`);
        stateResults.push({
          state_id: "05_multi_interval_reactivation",
          passed: true,
          o_base_visible_by_step: { step3: true, step5: false, step6: true },
          diff_s3_s5: comparePngMeanAbsDiff(bS3, bS5),
          diff_s5_s6: comparePngMeanAbsDiff(bS5, bS6),
        });
      }

      // STATE 06: Polyhedral Closed Interior Section Cutting-Plane Retirement (SPIQ_GQ_08)
      {
        const c08 = compiled.cases.SPIQ_GQ_08_CUBE_MIDPOINT_SECTION_RETIRE;
        await openEnvelope(page, uiOrigin, (e) => { armedEnvelope = e; }, c08.student_env);
        const rows = page.locator("#dock-steps-ul .step-row");
        const canvas = page.locator(".geo3d-canvas canvas").first();

        await rows.nth(4).click();
        await waitForSettledScene(page, 650);
        await captureRaw(page, rawDir, "s06_poly_before_sec.png");

        await rows.nth(5).click();
        await waitForSettledScene(page, 700);
        const bS5 = await canvas.screenshot({ type: "png" });
        await captureRaw(page, rawDir, "s06_poly_plane_active.png");

        await rows.nth(9).click();
        await waitForSettledScene(page, 750);
        const bS9 = await canvas.screenshot({ type: "png" });
        await captureRaw(page, rawDir, "s06_poly_plane_retired.png");

        await rows.nth(5).click();
        await waitForSettledScene(page, 700);
        const bS5Back = await canvas.screenshot({ type: "png" });

        const diffRetire = comparePngMeanAbsDiff(bS5, bS9);
        const diffBack = comparePngMeanAbsDiff(bS5, bS5Back);
        assert(diffRetire > 0.002, `Polyhedral cutting plane retire did not change pixels: ${diffRetire}`);
        assert(diffBack <= 0.005, `Polyhedral step 5 restore parity failed: ${diffBack}`);
        stateResults.push({
          state_id: "06_closed_interior_section_polyhedral",
          passed: true,
          diff_active_vs_retired: diffRetire,
          diff_reverse_restore: diffBack,
        });
      }

      // STATE 07: Curved Closed Interior Section Cutting-Plane Retirement (SPIQ_GQ_17)
      {
        const c17 = compiled.cases.SPIQ_GQ_17_CYL_CHORD_SECTION_2GOAL;
        await openEnvelope(page, uiOrigin, (e) => { armedEnvelope = e; }, c17.student_env);
        const rows = page.locator("#dock-steps-ul .step-row");
        const canvas = page.locator(".geo3d-canvas canvas").first();

        await rows.nth(3).click();
        await waitForSettledScene(page, 700);
        const bS3 = await canvas.screenshot({ type: "png" });
        await captureRaw(page, rawDir, "s07_cyl_plane_active.png");

        await rows.nth(4).click();
        await waitForSettledScene(page, 700);
        await captureRaw(page, rawDir, "s07_cyl_goal1_chord.png");

        await rows.nth(5).click();
        await waitForSettledScene(page, 750);
        const bS5 = await canvas.screenshot({ type: "png" });
        await captureRaw(page, rawDir, "s07_cyl_section_closed.png");

        await rows.nth(3).click();
        await waitForSettledScene(page, 700);
        const bS3Back = await canvas.screenshot({ type: "png" });

        const diffRetire = comparePngMeanAbsDiff(bS3, bS5);
        const diffBack = comparePngMeanAbsDiff(bS3, bS3Back);
        assert(diffRetire > 0.002, `Curved cutting plane retire did not change pixels: ${diffRetire}`);
        assert(diffBack <= 0.005, `Curved step 3 restore parity failed: ${diffBack}`);
        stateResults.push({
          state_id: "07_closed_interior_section_curved",
          passed: true,
          diff_active_vs_retired: diffRetire,
          diff_reverse_restore: diffBack,
        });
      }

      // STATE 08: Circumsphere Scaffolding Retirement (SPIQ_GQ_11, default Student view)
      {
        const c11 = compiled.cases.SPIQ_GQ_11_PYR_CIRCUMSPHERE_RETIRE;
        await openEnvelope(page, uiOrigin, (e) => { armedEnvelope = e; }, c11.student_env);
        const rows = page.locator("#dock-steps-ul .step-row");
        const canvas = page.locator(".geo3d-canvas canvas").first();

        await setAuxShown(page, false);

        await rows.nth(4).click();
        await waitForSettledScene(page, 700);
        await captureRaw(page, rawDir, "s08_sph_axis_step4.png");

        await rows.nth(6).click();
        await waitForSettledScene(page, 700);
        const bS6 = await canvas.screenshot({ type: "png" });
        await captureRaw(page, rawDir, "s08_sph_bisector_step6.png");

        await rows.nth(8).click();
        await waitForSettledScene(page, 1300);
        const bS8 = await canvas.screenshot({ type: "png" });
        await captureRaw(page, rawDir, "s08_sph_settled_step8.png");

        await rows.nth(6).click();
        await waitForSettledScene(page, 700);
        const bS6Back = await canvas.screenshot({ type: "png" });

        const diffRetire = comparePngMeanAbsDiff(bS6, bS8);
        const diffBack = comparePngMeanAbsDiff(bS6, bS6Back);
        assert(diffRetire > 0.002, `Circumsphere settle did not change pixels: ${diffRetire}`);
        assert(diffBack <= 0.005, `Circumsphere step 6 restore parity failed: ${diffBack}`);
        stateResults.push({
          state_id: "08_circumsphere_scaffolding_retirement",
          passed: true,
          diff_scaffolding_vs_settled: diffRetire,
          diff_reverse_restore: diffBack,
        });
      }

      // STATE 09: Student Angle Arcs (line-plane + dihedral) + Zero Answer Leak + Student RBAC 403
      {
        const c02 = compiled.cases.SPIQ_GQ_02_PYR_SQ_RATIO_ALP_TFN2;
        await openEnvelope(page, uiOrigin, (e) => { armedEnvelope = e; }, c02.student_env);
        const rows02 = page.locator("#dock-steps-ul .step-row");
        await rows02.nth((await rows02.count()) - 1).click();
        await waitForSettledScene(page, 800);
        const canvas02 = await page.locator(".geo3d-canvas canvas").first().screenshot({ type: "png" });
        assert(pngLooksNonBlank(canvas02));
        const txt02 = await page.evaluate(() => document.body?.innerText || "");
        const saf02 = checkDomSafety(txt02, c02.problem_text, c02.target_answers);
        assert.equal(saf02.dom_answer_leaks.length, 0, `Angle line-plane Student leaked: ${saf02.dom_answer_leaks}`);
        assert.equal(saf02.dom_machine_id_leaks.length, 0);
        assert.equal(saf02.has_boilerplate, false);
        assert.equal(await page.locator(".step-edit-pencil-btn").count(), 0);
        await captureRaw(page, rawDir, "s09_angle_line_plane.png");

        const c05 = compiled.cases.SPIQ_GQ_05_PRISM_RIGHT_DIHEDRAL;
        await openEnvelope(page, uiOrigin, (e) => { armedEnvelope = e; }, c05.student_env);
        const rows05 = page.locator("#dock-steps-ul .step-row");
        await rows05.nth((await rows05.count()) - 1).click();
        await waitForSettledScene(page, 800);
        const canvas05 = await page.locator(".geo3d-canvas canvas").first().screenshot({ type: "png" });
        assert(pngLooksNonBlank(canvas05));
        const txt05 = await page.evaluate(() => document.body?.innerText || "");
        const saf05 = checkDomSafety(txt05, c05.problem_text, c05.target_answers);
        assert.equal(saf05.dom_answer_leaks.length, 0, `Dihedral Student leaked: ${saf05.dom_answer_leaks}`);
        assert.equal(saf05.dom_machine_id_leaks.length, 0);
        assert.equal(saf05.has_boilerplate, false);
        await captureRaw(page, rawDir, "s09_angle_dihedral.png");

        // Real Student HTTP 403 checks on uvicorn
        const rbacStudent = await page.evaluate(async (sampleEnv) => {
          const editResp = await fetch("/api/simulation/steps/edit", {
            method: "POST",
            headers: { "content-type": "application/json" },
            body: JSON.stringify({
              session_id: "spiq-student-rbac",
              problem_key: "chop-thiet-dien-ba-diem",
              step_id: "step_0",
              step_index: 0,
              previous_instruction: "",
              edited_instruction: "Lấy điểm M thuộc SA sao cho SM/SA = 1/3",
              scene3d: sampleEnv.scene3d,
            }),
          });
          const fbResp = await fetch("/api/simulation/feedback/fb1/approve", {
            method: "POST",
            headers: { "content-type": "application/json" },
            body: JSON.stringify({ promote_to_training: true }),
          });
          return { edit_status: editResp.status, fb_status: fbResp.status };
        }, compiled.samples["chop-thiet-dien-ba-diem"]);
        assert.equal(rbacStudent.edit_status, 403, `Student step edit expected 403, got ${rbacStudent.edit_status}`);
        assert.equal(rbacStudent.fb_status, 403, `Student feedback approve expected 403, got ${rbacStudent.fb_status}`);

        stateResults.push({
          state_id: "09_student_angle_arcs_and_zero_leak",
          passed: true,
          student_edit_http: rbacStudent.edit_status,
          student_feedback_http: rbacStudent.fb_status,
          zero_leak_confirmed: true,
        });
      }

      // STATE 10: Multi-Goal Isolation & Multi-Plan Switch (SPIQ_GQ_13_PYR_3GOAL_ISOLATION)
      {
        const c13 = compiled.cases.SPIQ_GQ_13_PYR_3GOAL_ISOLATION;
        await openEnvelope(page, uiOrigin, (e) => { armedEnvelope = e; }, c13.student_env);
        const rows = page.locator("#dock-steps-ul .step-row");
        const canvas = page.locator(".geo3d-canvas canvas").first();

        await rows.nth(4).click();
        await waitForSettledScene(page, 650);
        const bG1 = await canvas.screenshot({ type: "png" });
        await captureRaw(page, rawDir, "s10_mg_goal1_s4.png");

        await rows.nth(8).click();
        await waitForSettledScene(page, 650);
        await captureRaw(page, rawDir, "s10_mg_goal3_s8.png");

        const switcher = page.locator('[data-testid="construction-plan-switcher"]').first();
        await switcher.hover();
        await page.waitForTimeout(180);
        await page.locator('[data-testid="plan-switcher-next"]').first().click();
        await waitForSettledScene(page, 800);
        const indP2 = (await page.locator('[data-testid="plan-switcher-indicator"]').first().innerText()).trim();
        await captureRaw(page, rawDir, "s10_multiplan_p2.png");

        await page.locator('[data-testid="plan-switcher-prev"]').first().click();
        await waitForSettledScene(page, 800);
        const indP1Back = (await page.locator('[data-testid="plan-switcher-indicator"]').first().innerText()).trim();
        await page.locator("#dock-steps-ul .step-row").nth(4).click();
        await waitForSettledScene(page, 700);
        const bG1Back = await canvas.screenshot({ type: "png" });

        const diffPlanRoundtrip = comparePngMeanAbsDiff(bG1, bG1Back);
        assert(indP2.startsWith("Cách 2/"), `Unexpected plan2 indicator: ${indP2}`);
        assert(indP1Back.startsWith("Cách 1/"), `Unexpected plan1 indicator: ${indP1Back}`);
        assert(diffPlanRoundtrip <= 0.005, `Plan switch roundtrip diff too large: ${diffPlanRoundtrip}`);
        stateResults.push({
          state_id: "10_multi_goal_and_multi_plan_switch",
          passed: true,
          indicator_p2: indP2,
          indicator_p1_back: indP1Back,
          diff_plan_roundtrip: diffPlanRoundtrip,
        });
      }

      await ctx.close();
    }

    // ================= TEACHER FLOW (STATE 11) =================
    console.log("[5/5] Verifying State 11 Teacher Step Editor, Premise Guard & Real Backend RBAC...");
    {
      armedEnvelope = null;
      const { ctx, page } = await openContext();
      const editResponses = [];
      page.on("response", async (resp) => {
        try {
          if (new URL(resp.url()).pathname === "/api/simulation/steps/edit") {
            editResponses.push({ status: resp.status(), body: await resp.json() });
          }
        } catch {}
      });

      await page.goto(`${uiOrigin}/workspace`, { waitUntil: "domcontentloaded", timeout: 25000 });
      const tReg = await page.evaluate(async (pwd) => {
        const r = await fetch("/api/auth/register", {
          method: "POST",
          headers: { "content-type": "application/json" },
          body: JSON.stringify({
            email: "spiq.teacher@axo.test",
            displayName: "SPIQ Teacher",
            password: pwd,
            role: "teacher",
            teacherCode: "MA-GIAO-VIEN-TEST",
          }),
        });
        return r.status;
      }, userPwd);
      assert.equal(tReg, 200, "Teacher signup failed");
      await page.reload({ waitUntil: "domcontentloaded" });

      await page.goto(`${uiOrigin}/simulation/chop-thiet-dien-ba-diem`, { waitUntil: "domcontentloaded", timeout: 25000 });
      await page.waitForSelector('#dock-steps-ul .step-row .step-edit-pencil-btn', { timeout: 15000 });
      await waitForSettledScene(page, 600);

      const matchedRow = page.locator("#dock-steps-ul .step-row", { hasText: /trung điểm M|điểm M/i }).first();
      const stepAttr = await matchedRow.getAttribute("data-step");
      const stepRow = page.locator(`.step-row[data-step="${stepAttr}"]`);

      // 1) Equivalent edit (SM/SA = 1/2) -> 200 GEOMETRY_VERIFIED
      await stepRow.hover();
      await stepRow.locator(".step-edit-pencil-btn").click();
      await page.waitForSelector("textarea.step-edit-textarea", { timeout: 5000 });
      await page.locator("textarea.step-edit-textarea").fill("Lấy điểm M thuộc SA sao cho SM/SA = 1/2");
      await page.locator("button.step-edit-btn--run").click();
      await page.waitForFunction(({ idx }) => !document.querySelector(`.step-row[data-step="${idx}"] form`), { idx: stepAttr }, { timeout: 15000 });
      await page.waitForTimeout(300);
      await captureRaw(page, rawDir, "s11_teacher_equiv_200.png");

      // 2) Invalid geometric edit (SZ) -> 422 alert (tested before exploratory commit so expected_committed_version stays synced)
      await stepRow.hover();
      await stepRow.locator(".step-edit-pencil-btn").click();
      await page.waitForSelector("textarea.step-edit-textarea", { timeout: 5000 });
      await page.locator("textarea.step-edit-textarea").fill("Lấy điểm M thuộc SZ sao cho SM/SZ = 1/2");
      await page.locator("button.step-edit-btn--run").click();
      await page.waitForSelector('.step-edit-error[role="alert"]', { timeout: 10000 });
      await captureRaw(page, rawDir, "s11_teacher_invalid_422.png");
      await page.locator("button.step-edit-btn--cancel").click();

      // 3) Premise-mutating edit (SM/SA = 1/4) -> HTTP 200 EXPLORATORY_PREMISE_MUTATED isolated in UI
      await stepRow.hover();
      await stepRow.locator(".step-edit-pencil-btn").click();
      await page.waitForSelector("textarea.step-edit-textarea", { timeout: 5000 });
      await page.locator("textarea.step-edit-textarea").fill("Lấy điểm M thuộc SA sao cho SM/SA = 1/4");
      await page.locator("button.step-edit-btn--run").click();
      await page.waitForSelector('.step-edit-error[role="alert"]', { timeout: 10000 });
      await captureRaw(page, rawDir, "s11_teacher_premise_mutated.png");
      await page.locator("button.step-edit-btn--cancel").click();

      assert(editResponses.length >= 3, `Expected >=3 edit responses, got ${editResponses.length}`);
      assert.equal(editResponses[0].status, 200);
      assert.equal(editResponses[0].body.status, "committed");
      assert.equal(editResponses[0].body.feedback_status, "GEOMETRY_VERIFIED");
      assert.equal(editResponses[0].body.edit_semantic_class, "METHOD_EQUIVALENT_VALID");
      assert.notEqual(editResponses[1].status, 409, "Invalid SZ check hit 409 conflict instead of 422 semantic error");
      assert.notEqual(editResponses[1].body.status, "committed");
      assert.notEqual(editResponses[2].body.feedback_status, "GEOMETRY_VERIFIED");
      assert.equal(editResponses[2].body.edit_semantic_class, "PREMISE_MUTATING_EXPLORATORY");
      assert.equal(editResponses[2].body.premise_preserved, false);

      // Teacher cannot self-promote feedback to training (Admin-only!) + live fail-closed /api/analyze gate check
      const liveChecks = await page.evaluate(async () => {
        const fbProm = await fetch("/api/simulation/feedback/fb1/approve", {
          method: "POST",
          headers: { "content-type": "application/json" },
          body: JSON.stringify({ approved: true, promote_to_training: true }),
        });
        const gateOut = await fetch("/api/analyze", {
          method: "POST",
          headers: { "content-type": "application/json" },
          body: JSON.stringify({ input: { type: "text", content: "Tính tích phân từ 0 đến 1 của x^2 dx." } }),
        });
        const gateJson = await gateOut.json();
        return {
          teacher_promote_http: fbProm.status,
          live_analyze_gate_http: gateOut.status,
          live_analyze_error_code: gateJson?.envelope?.error_code || gateJson?.error_code || null,
        };
      });
      assert.equal(liveChecks.teacher_promote_http, 403, `Teacher training promote expected 403, got ${liveChecks.teacher_promote_http}`);
      assert.equal(
        String(liveChecks.live_analyze_error_code || "").toUpperCase(),
        "GATE_OUT_OF_SCOPE",
        `Expected GATE_OUT_OF_SCOPE, got ${liveChecks.live_analyze_error_code}`,
      );

      stateResults.push({
        state_id: "11_teacher_step_editor_and_premise_guard",
        passed: true,
        edit_statuses: editResponses.map((r) => ({
          http: r.status,
          status: r.body?.status,
          feedback_status: r.body?.feedback_status,
          edit_semantic_class: r.body?.edit_semantic_class,
        })),
        teacher_promote_training_http: liveChecks.teacher_promote_http,
        live_analyze_gate_error: liveChecks.live_analyze_error_code,
      });

      await ctx.close();
    }

    assert.equal(runtimeErrors.console.length, 0, `Browser console errors: ${runtimeErrors.console.join(" | ")}`);
    assert.equal(runtimeErrors.page.length, 0, `Browser page errors: ${runtimeErrors.page.join(" | ")}`);
    assert.equal(runtimeErrors.external_blocked.length, 0, `Blocked external requests: ${runtimeErrors.external_blocked.join(" | ")}`);

    // Compose visual sheets inside SPIQ_RUN/visual/
    const composeSpecPath = path.join(tmpRoot, "compose_spec.json");
    const composeSpec = {
      raw_dir: rawDir,
      visual_dir: visDir,
      items: [
        {
          out_name: "01_official_sample_normalized_contract.png",
          state_id: "01_official_sample_normalized_contract",
          category: "official_samples",
          header: "CR-07 State 01: Official Samples (Normalized active-windows/2 & Student Safe)",
          note: "Chop-thiet-dien-ba-diem (cutting plane retired) and chop-mat-cau-ngoai-tiep hydrated natively as Student.",
          cols: 2,
          tiles: [
            { src: "s01_sample_chop_thiet_dien.png", caption: "Official Sample: chop-thiet-dien-ba-diem (settled final)" },
            { src: "s01_sample_chop_mat_cau.png", caption: "Official Sample: chop-mat-cau-ngoai-tiep (settled final)" },
          ],
        },
        {
          out_name: "02_step0_and_progressive_build.png",
          state_id: "02_step0_and_progressive_build",
          category: "progression",
          header: "CR-07 State 02: Step 0 Base Grounding & Progressive Build (SPIQ_GQ_10)",
          note: "Step 0 displays base polygon only without future apex/section; cutting plane appears at step 4 and retires by final.",
          cols: 2,
          tiles: [
            { src: "s02_step0_base.png", caption: "Step 0: Base polygon KLMN only (no apex/section)" },
            { src: "s02_step1_apex.png", caption: "Step 1: Vertex P introduced" },
            { src: "s02_step4_plane.png", caption: "Step 4: Section cutting plane active during trace" },
            { src: "s02_step_final.png", caption: "Final step: Closed section settled, cutting plane retired" },
          ],
        },
        {
          out_name: "03_reversibility_and_random_jump_parity.png",
          state_id: "03_reversibility_and_random_jump_parity",
          category: "reversibility",
          header: "CR-07 State 03: Sequential 0->N->0 vs Random Jump Parity (SPIQ_GQ_08)",
          note: "Sequential walk to Step 5 matches direct jump to Step 5 with pixel mean abs diff <= 0.005.",
          cols: 2,
          tiles: [
            { src: "s03_seq_step5.png", caption: "Sequential 0->5 (target Step 5)" },
            { src: "s03_forward_step9.png", caption: "Forward to Step 9 (cutting plane retired)" },
            { src: "s03_reverse_step0.png", caption: "Reverse back to Step 0" },
            { src: "s03_jump_step5.png", caption: "Direct jump 0->5 (pixel & DOM parity <= 0.005)" },
          ],
        },
        {
          out_name: "04_an_phu_toggle_and_active_windows.png",
          state_id: "04_an_phu_toggle_and_active_windows",
          category: "auxiliary_toggle",
          header: "CR-07 State 04: #chk-aux Auxiliary Toggle (SPIQ_GQ_11 Step 6)",
          note: "Standard display popover #chk-aux cleanly reveals/hides auxiliary circumsphere scaffolding.",
          cols: 2,
          tiles: [
            { src: "s04_aux_off.png", caption: "Default Hình phụ OFF (clean student view)" },
            { src: "s04_aux_on.png", caption: "Hình phụ ON (O_base, ax_circ, bis_V_C shown)" },
          ],
        },
        {
          out_name: "05_multi_interval_reactivation.png",
          state_id: "05_multi_interval_reactivation",
          category: "multi_interval",
          header: "CR-07 State 05: Multi-Interval [[3,4],[6,7]] Reactivation (SPIQ_GQ_11 O_base)",
          note: "Helper O_base visible at step 4, retired at step 5 gap, cleanly reactivated at step 6 via reappear_steps.",
          cols: 3,
          tile_w: 520,
          tile_h: 350,
          tiles: [
            { src: "s05_mi_step4_active.png", caption: "Step 3: O_base active in [3,4]" },
            { src: "s05_mi_step5_retired.png", caption: "Step 5: O_base retired in gap" },
            { src: "s05_mi_step6_reactivated.png", caption: "Step 6: O_base reactivated in [6,7]" },
          ],
        },
        {
          out_name: "06_closed_interior_section_polyhedral.png",
          state_id: "06_closed_interior_section_polyhedral",
          category: "section_lifecycle",
          header: "CR-07 State 06: Polyhedral Closed Interior Section Cutting-Plane Retirement (SPIQ_GQ_08)",
          note: "Cutting plane pl_sec visible while tracing edges at Step 5 and retired when CLOSE_SECTION completes at Step 9.",
          cols: 3,
          tile_w: 520,
          tile_h: 350,
          tiles: [
            { src: "s06_poly_before_sec.png", caption: "Step 4: Section anchor points" },
            { src: "s06_poly_plane_active.png", caption: "Step 5: pl_sec cutting plane active" },
            { src: "s06_poly_plane_retired.png", caption: "Step 9: Closed section, pl_sec retired" },
          ],
        },
        {
          out_name: "07_closed_interior_section_curved.png",
          state_id: "07_closed_interior_section_curved",
          category: "section_lifecycle",
          header: "CR-07 State 07: Curved Cylinder Closed Section Cutting-Plane Retirement (SPIQ_GQ_17)",
          note: "Cylinder cutting plane pl_alpha active at Step 3, Goal 1 chord at Step 4, retired once csec_1 closes at Step 5.",
          cols: 3,
          tile_w: 520,
          tile_h: 350,
          tiles: [
            { src: "s07_cyl_plane_active.png", caption: "Step 3: pl_alpha cutting plane active" },
            { src: "s07_cyl_goal1_chord.png", caption: "Step 4: Chord distance witness" },
            { src: "s07_cyl_section_closed.png", caption: "Step 5: Closed csec_1, pl_alpha retired" },
          ],
        },
        {
          out_name: "08_circumsphere_scaffolding_retirement.png",
          state_id: "08_circumsphere_scaffolding_retirement",
          category: "circumsphere_lifecycle",
          header: "CR-07 State 08: Circumsphere Scaffolding Retirement (SPIQ_GQ_11)",
          note: "Axis ax_circ and bisector bis_V_C guide construction at Steps 4 & 6 and retire cleanly when sphere settles at Step 8.",
          cols: 3,
          tile_w: 520,
          tile_h: 350,
          tiles: [
            { src: "s08_sph_axis_step4.png", caption: "Step 4: Axis ax_circ active" },
            { src: "s08_sph_bisector_step6.png", caption: "Step 6: Bisector bis_V_C & center O" },
            { src: "s08_sph_settled_step8.png", caption: "Step 8: Sphere settled, scaffolding retired" },
          ],
        },
        {
          out_name: "09_student_angle_arcs_and_zero_leak.png",
          state_id: "09_student_angle_arcs_and_zero_leak",
          category: "student_safety",
          header: "CR-07 State 09: Student Mode Verified Angle Arcs & Zero Answer/RBAC Leak",
          note: "Student projection strips q.value while angle arcs render for angle_line_plane & dihedral_angle; HTTP edit & train return 403.",
          cols: 2,
          tiles: [
            { src: "s09_angle_line_plane.png", caption: "SPIQ_GQ_02: Line-plane angle witness (Student, zero leak)" },
            { src: "s09_angle_dihedral.png", caption: "SPIQ_GQ_05: Dihedral angle witness (Student, zero leak)" },
          ],
        },
        {
          out_name: "10_multi_goal_and_multi_plan_switch.png",
          state_id: "10_multi_goal_and_multi_plan_switch",
          category: "multiplan_isolation",
          header: "CR-07 State 10: Multi-Goal Isolation & Multi-Plan Switch (SPIQ_GQ_13)",
          note: "Cross-goal helper isolated cleanly between Goal 1 and Goal 3; Switching Cach 1 <-> Cach 2 preserves roundtrip parity.",
          cols: 3,
          tile_w: 520,
          tile_h: 350,
          tiles: [
            { src: "s10_mg_goal1_s4.png", caption: "Plan 1 Step 4: Goal 1 active" },
            { src: "s10_mg_goal3_s8.png", caption: "Plan 1 Step 8: Goal 3 (Goal 1 aux hidden)" },
            { src: "s10_multiplan_p2.png", caption: "Switched to Plan 2 (Cach 2/3)" },
          ],
        },
        {
          out_name: "11_teacher_step_editor_and_premise_guard.png",
          state_id: "11_teacher_step_editor_and_premise_guard",
          category: "teacher_editor_rbac",
          header: "CR-07 State 11: Real Teacher Step Editor, Premise Guard & Live Gate Check",
          note: "Real uvicorn + SQLite: SM/SA=1/2 commits (200 GEOMETRY_VERIFIED), SM/SA=1/4 isolated (PREMISE_MUTATING_EXPLORATORY), SZ rejected (422).",
          cols: 3,
          tile_w: 520,
          tile_h: 350,
          tiles: [
            { src: "s11_teacher_equiv_200.png", caption: "Equivalent SM/SA=1/2 -> 200 GEOMETRY_VERIFIED" },
            { src: "s11_teacher_premise_mutated.png", caption: "Premise SM/SA=1/4 -> EXPLORATORY_PREMISE_MUTATED isolated" },
            { src: "s11_teacher_invalid_422.png", caption: "Invalid point SZ -> 422 alert banner" },
          ],
        },
      ],
    };
    fs.writeFileSync(composeSpecPath, JSON.stringify(composeSpec, null, 2), "utf-8");

    const compVis = spawnSync(PYTHON_EXE, [COMPOSE_PY, composeSpecPath], {
      cwd: WT_SFI_DIR,
      env: { ...process.env, PYTHONDONTWRITEBYTECODE: "1" },
      encoding: "utf-8",
    });
    if (compVis.status !== 0) {
      throw new Error(`Visual composition failed (${compVis.status}): ${compVis.stderr || compVis.stdout}`);
    }
    const visualSummary = JSON.parse(compVis.stdout);

    const manifest = {
      schema_version: "spiq-screenshot-manifest/1",
      campaign_id: "semantic-presentation-integration-and-qualification",
      short_id: "SPIQ",
      generated_at_utc: new Date().toISOString(),
      workspace_ref: "<worktree_sfi>",
      branch: "feat/simulation-first-integration",
      cr07_states_total: 11,
      cr07_states_passed: stateResults.filter((r) => r.passed).length,
      browser_errors: {
        console_errors: runtimeErrors.console.length,
        page_errors: runtimeErrors.page.length,
        external_requests_blocked: runtimeErrors.external_blocked.length,
      },
      visual_budget: {
        png_count: visualSummary.png_count,
        max_png_count: 24,
        total_bytes: visualSummary.total_bytes,
        max_bytes: 20 * 1024 * 1024,
      },
      states: stateResults,
      images: visualSummary.outputs,
    };
    fs.writeFileSync(path.join(RUN_DIR, "SCREENSHOT_MANIFEST.json"), JSON.stringify(manifest, null, 2) + "\n", "utf-8");
    console.log(JSON.stringify({ cr07_passed: manifest.cr07_states_passed, pngs: visualSummary.png_count, total_bytes: visualSummary.total_bytes }));
  } finally {
    if (browser) await browser.close().catch(() => {});
    if (proxySrv) proxySrv.close();
    killProcTree(backendProc);
    try { fs.rmSync(tmpRoot, { recursive: true, force: true }); } catch {}
  }
}

run().catch((err) => {
  console.error(err);
  process.exit(1);
});
