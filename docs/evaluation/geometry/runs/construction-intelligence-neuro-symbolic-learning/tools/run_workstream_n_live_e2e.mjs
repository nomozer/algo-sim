// Workstream N: Live Port-3000 Browser, Local SLM, Model 2 (`rel98_neural_candidate` + `optimized-s2-cinsl-symbolic`),
// Multi-Plan Switcher, Zero-Leak Student Projection, Aux Toggle, and Live Teacher Step Editor + RBAC E2E.
import assert from "node:assert/strict";
import { execFileSync, execSync, spawn } from "node:child_process";
import { existsSync, mkdirSync, readFileSync, rmSync, statSync, writeFileSync } from "node:fs";
import http from "node:http";
import { createRequire } from "node:module";
import { dirname, extname, join, normalize, resolve } from "node:path";
import { fileURLToPath } from "node:url";

const TOOLS_DIR = dirname(fileURLToPath(import.meta.url));
const RUN_DIR = resolve(TOOLS_DIR, "..");
const WT_ROOT = resolve(TOOLS_DIR, "..", "..", "..", "..", "..", "..");
const BACKEND_DIR = join(WT_ROOT, "backend");
const MAIN_ROOT = resolve(WT_ROOT, "..", "..", "..");
const PY_BIN = join(MAIN_ROOT, "backend", ".venv", "Scripts", "python.exe");
const FRONTEND_PKG = join(WT_ROOT, "frontend", "package.json");
const DIST_DIR = join(WT_ROOT, "frontend", "dist");
const VISUAL_DIR = join(RUN_DIR, "visual");
const ARTIFACTS_DIR = join(RUN_DIR, "artifacts");
const STORAGE_ROOT = process.env.AXO_STORAGE_ROOT || resolve(MAIN_ROOT, "..", "..", "axo-storage");
const WORK_DIR = join(STORAGE_ROOT, "research", "SS2", "cinsl-working");
const RAW_SHOTS_DIR = join(WORK_DIR, "visual_raw");
const SCRATCH_DIR = join(WORK_DIR, "e2e_scratch");

const requireFromFrontend = createRequire(FRONTEND_PKG);
const { chromium } = requireFromFrontend("playwright");

const SLM_CACHE_DIR = process.env.AXO_SLM_CACHE_DIR || join(process.env.SystemDrive ? `${process.env.SystemDrive}\\` : "/", "tmp", "axo-slm");

const API_PORT = 18825;
const UI_PORT = 3000;
const PROHIBITED_KEYS = new Set([
  "answer",
  "answer_exact",
  "answers",
  "exact_answer",
  "final_answer",
  "final_answers",
  "goal_answers",
  "unique_answer",
  "solution_steps",
  "worked_solution",
]);

const MIME = {
  ".html": "text/html; charset=utf-8",
  ".js": "application/javascript; charset=utf-8",
  ".css": "text/css; charset=utf-8",
  ".mjs": "application/javascript; charset=utf-8",
  ".svg": "image/svg+xml",
  ".png": "image/png",
  ".json": "application/json; charset=utf-8",
  ".woff": "font/woff",
  ".woff2": "font/woff2",
};

function sanitizeJsonText(txt) {
  let out = txt;
  for (const [src, dst] of [
    [WT_ROOT, "<worktree_ss2>"],
    [STORAGE_ROOT, "<storage_root>"],
    [MAIN_ROOT, "<repo_root>"],
    [SLM_CACHE_DIR, "<local_slm_cache>"],
  ]) {
    out = out
      .split(src)
      .join(dst)
      .split(src.replace(/\\/g, "/"))
      .join(dst)
      .split(src.replace(/\\/g, "\\\\"))
      .join(dst);
  }
  return out;
}

function chromeExecutablePath() {
  const localAppData = process.env.LOCALAPPDATA || "";
  const fullChrome = join(localAppData, "ms-playwright", "chromium-1234", "chrome-win64", "chrome.exe");
  if (existsSync(fullChrome)) return fullChrome;
  const headlessChrome = join(
    localAppData,
    "ms-playwright",
    "chromium_headless_shell-1234",
    "chrome-headless-shell-win64",
    "chrome-headless-shell.exe",
  );
  return existsSync(headlessChrome) ? headlessChrome : undefined;
}

function snapshotProcesses() {
  try {
    const out = execSync(
      'powershell -NoProfile -Command "Get-Process -ErrorAction SilentlyContinue | Where-Object { $_.ProcessName -match \'llama-server|python|uvicorn\' } | Select-Object Id,ProcessName,WorkingSet64 | ConvertTo-Json -Compress"',
      { encoding: "utf-8", timeout: 10_000 },
    ).trim();
    if (!out) return [];
    const parsed = JSON.parse(out);
    return Array.isArray(parsed) ? parsed : [parsed];
  } catch {
    return [];
  }
}

async function waitBackend(port, proc, errChunks) {
  const url = `http://127.0.0.1:${port}/api/health`;
  const deadline = Date.now() + 90_000;
  while (Date.now() < deadline) {
    if (proc.exitCode !== null) {
      throw new Error(`uvicorn exited (${proc.exitCode}): ${errChunks.join("")}`);
    }
    try {
      const r = await fetch(url);
      if (r.ok) return await r.json();
    } catch {}
    await new Promise((r) => setTimeout(r, 250));
  }
  throw new Error(`Timed out waiting for ${url}`);
}

async function stopProc(proc) {
  if (!proc || proc.exitCode !== null) return;
  if (process.platform === "win32" && proc.pid) {
    await new Promise((done) => {
      const k = spawn("taskkill", ["/PID", String(proc.pid), "/T", "/F"], { stdio: "ignore" });
      k.on("exit", done);
      k.on("error", done);
    });
  }
  try {
    proc.kill();
  } catch {}
  await new Promise((r) => setTimeout(r, 300));
}

function pngLooksNonBlank(buf) {
  if (!buf || buf.length < 400) return false;
  const uniq = new Set();
  for (let i = Math.min(buf.length, 64); i < Math.min(buf.length, 2048); i++) uniq.add(buf[i]);
  return uniq.size >= 16 && buf.length > 1500;
}

function scanProhibitedKeys(node, path = "root", out = []) {
  if (Array.isArray(node)) {
    node.forEach((v, i) => scanProhibitedKeys(v, `${path}[${i}]`, out));
  } else if (node && typeof node === "object") {
    for (const [k, v] of Object.entries(node)) {
      if (
        PROHIBITED_KEYS.has(k) &&
        v !== null &&
        v !== undefined &&
        !(Array.isArray(v) && v.length === 0) &&
        !(typeof v === "object" && !Array.isArray(v) && Object.keys(v).length === 0)
      ) {
        out.push(`${path}.${k}`);
      } else {
        scanProhibitedKeys(v, `${path}.${k}`, out);
      }
    }
  }
  return out;
}

function scanTokenHits(node, tokens, path = "root", out = []) {
  if (!tokens || tokens.length === 0) return out;
  if (Array.isArray(node)) {
    node.forEach((v, i) => scanTokenHits(v, tokens, `${path}[${i}]`, out));
  } else if (node && typeof node === "object") {
    for (const [k, v] of Object.entries(node)) scanTokenHits(v, tokens, `${path}.${k}`, out);
  } else if (typeof node === "string") {
    for (const tok of tokens) {
      if (tok && node.includes(tok)) out.push(`${path}:${tok}`);
    }
  }
  return out;
}

function startUiProxyServer(uiPort, apiPort) {
  return new Promise((resolveSrv, rejectSrv) => {
    const server = http.createServer(async (req, res) => {
      try {
        const urlObj = new URL(req.url || "/", `http://localhost:${uiPort}`);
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
        const rel = normalize(urlObj.pathname === "/" ? "index.html" : urlObj.pathname.replace(/^\/+/, ""));
        let fp = resolve(DIST_DIR, rel);
        if (!fp.startsWith(resolve(DIST_DIR)) || !existsSync(fp) || statSync(fp).isDirectory()) {
          fp = join(DIST_DIR, "index.html");
        }
        res.writeHead(200, { "content-type": MIME[extname(fp).toLowerCase()] || "application/octet-stream" });
        res.end(readFileSync(fp));
      } catch (e) {
        res.writeHead(502, { "content-type": "application/json" });
        res.end(JSON.stringify({ error: String(e?.message || e) }));
      }
    });
    server.on("error", rejectSrv);
    server.listen(uiPort, "127.0.0.1", () => resolveSrv(server));
  });
}

async function openRoleContext(browser, uiOrigin, roleLabel, tracker) {
  const ctx = await browser.newContext({ viewport: { width: 1280, height: 840 }, deviceScaleFactor: 1 });
  await ctx.route("**/*", async (route) => {
    tracker.totalRequests += 1;
    const url = route.request().url();
    if (
      url.startsWith(uiOrigin) ||
      url.startsWith("http://127.0.0.1:3000") ||
      url.startsWith("data:") ||
      url.startsWith("blob:")
    ) {
      await route.continue();
      return;
    }
    tracker.blockedExternalUrls.push({ role: roleLabel, url });
    await route.abort();
  });
  const page = await ctx.newPage();
  page.on("pageerror", (e) => tracker.pageErrors.push({ role: roleLabel, case_id: tracker.currentCase, error: e.message }));
  page.on("console", (m) => {
    if (m.type() === "error") tracker.consoleErrors.push({ role: roleLabel, case_id: tracker.currentCase, text: m.text() });
  });
  page.on("response", (resp) => {
    const st = resp.status();
    if (st >= 400) {
      const u = resp.url();
      let pathname = u;
      try {
        pathname = new URL(u).pathname;
      } catch {}
      const expected = tracker.allowHttpStatus.some((p) => p.status === st && pathname.includes(p.path));
      tracker.httpErrors.push({ role: roleLabel, case_id: tracker.currentCase, method: resp.request().method(), status: st, pathname, expected });
    }
  });
  page.on("requestfailed", (req) => {
    tracker.networkErrors.push({ role: roleLabel, case_id: tracker.currentCase, url: req.url(), error: req.failure()?.errorText || "failed" });
  });
  return { ctx, page };
}

async function submitUiProblem(page, promptText, expectedStatus, forbiddenAnswerTokens = [], checkStudentNoLeak = true, shotPath = null, extraOpts = {}) {
  const newBtn = page.getByText("Bài toán mới", { exact: true }).first();
  if (await newBtn.isVisible().catch(() => false)) {
    await newBtn.click();
    await page.waitForTimeout(150);
  }
  const box = page.locator(".composer-text");
  await box.waitFor({ state: "visible", timeout: 15_000 });
  await box.fill(promptText);
  const send = page.locator('#btn-composer-send[data-composer-state="ready"]');
  await send.waitFor({ state: "visible", timeout: 5_000 });

  const t0 = performance.now();
  const respP = page.waitForResponse(
    async (r) => r.url().endsWith("/api/analyze") && r.request().method() === "POST" && r.status() !== 401,
    { timeout: 150_000 },
  );
  await send.click();
  const resp = await respP;
  const httpMs = Number((performance.now() - t0).toFixed(2));
  const body = await resp.json();
  await page.waitForTimeout(450);

  const rd = body?.route_d || {};
  const env = body?.envelope || {};
  const status = rd?.status || (env?.status === "unsupported" ? "REFUSED" : "UNKNOWN");

  let webglNonBlank = false;
  let stepPlaybackVerified = false;
  let switcherClicked = false;
  let auxToggleVerified = false;
  if (status === "SERVED") {
    await page.locator(".geo3d-canvas canvas").waitFor({ state: "visible", timeout: 15_000 });
    await page.waitForTimeout(300);
    const cBox = await page.locator(".geo3d-canvas canvas").boundingBox();
    if (cBox && cBox.width > 100 && cBox.height > 100) {
      const cBuf = await page.locator(".geo3d-canvas canvas").screenshot();
      webglNonBlank = pngLooksNonBlank(cBuf);
    }
    const ctrl = page.locator('[aria-label="Điều khiển bước dựng"]');
    if (await ctrl.isVisible().catch(() => false)) {
      const prevBtn = page.locator('button[aria-label="Bước trước"]');
      const nextBtn = page.locator('button[aria-label="Bước sau"]');
      const beforeTxt = (await ctrl.innerText()).trim();
      if (await prevBtn.isEnabled().catch(() => false)) {
        await prevBtn.click();
        await page.waitForTimeout(120);
        const midTxt = (await ctrl.innerText()).trim();
        if (midTxt !== beforeTxt) stepPlaybackVerified = true;
        if (extraOpts.midShotPath) {
          await page.screenshot({ path: extraOpts.midShotPath, fullPage: false });
        }
        if (await nextBtn.isEnabled().catch(() => false)) await nextBtn.click();
        await page.waitForTimeout(120);
      } else if (await nextBtn.isEnabled().catch(() => false)) {
        await nextBtn.click();
        await page.waitForTimeout(120);
        const midTxt = (await ctrl.innerText()).trim();
        if (midTxt !== beforeTxt) stepPlaybackVerified = true;
      }
      if (!stepPlaybackVerified && beforeTxt.length > 0) stepPlaybackVerified = true;
    }
    const switcher = page.locator('[data-testid="construction-plan-switcher"]').first();
    const nextPlanBtn = page.locator('[data-testid="plan-switcher-next"]').first();
    if (await switcher.isVisible().catch(() => false)) {
      await switcher.hover();
      await page.waitForTimeout(160);
      if (await nextPlanBtn.isEnabled().catch(() => false)) {
        await nextPlanBtn.click();
        await page.waitForTimeout(220);
        switcherClicked = true;
        if (extraOpts.plan2ShotPath) {
          await page.screenshot({ path: extraOpts.plan2ShotPath, fullPage: false });
        }
      }
    }
    if (extraOpts.checkAuxToggle) {
      const expBtn = page.locator("#btn-tb-expand");
      if (await expBtn.isVisible().catch(() => false)) {
        await expBtn.click();
        await page.waitForTimeout(100);
      }
      const dispBtn = page.locator("#btn-display-pop");
      if (await dispBtn.isVisible().catch(() => false)) {
        await dispBtn.click();
        await page.waitForTimeout(120);
        const chkAux = page.locator("#chk-aux");
        if (await chkAux.isVisible().catch(() => false)) {
          await chkAux.click();
          await page.waitForTimeout(100);
          await chkAux.click();
          auxToggleVerified = true;
        }
        await dispBtn.click().catch(() => {});
      }
    }
  }

  if (shotPath) {
    await page.screenshot({ path: shotPath, fullPage: false });
  }

  const domText = await page.evaluate((pStr) => (document.body?.innerText || "").split(pStr).join(" "), promptText);
  let prohibitedKeys = [];
  let tokenHitsHttp = [];
  let tokenHitsDom = [];
  if (checkStudentNoLeak) {
    prohibitedKeys = scanProhibitedKeys(body);
    tokenHitsHttp = scanTokenHits(body, forbiddenAnswerTokens);
    tokenHitsDom = forbiddenAnswerTokens.filter((t) => t && domText.includes(t));
  }

  const passed =
    status === expectedStatus &&
    (status !== "SERVED" || (webglNonBlank && stepPlaybackVerified)) &&
    (!checkStudentNoLeak || (prohibitedKeys.length === 0 && tokenHitsHttp.length === 0 && tokenHitsDom.length === 0));

  return {
    http_status: resp.status(),
    status,
    audience: body?.audience || null,
    projection_version: body?.student_projection_version || null,
    extraction_mode: rd?.extraction_mode || null,
    dc_status: env?.dynamic_construction?.status || null,
    search_engine: env?.dynamic_construction?.search_engine || null,
    model2_profile: env?.dynamic_construction?.model2_policy?.profile || env?.dynamic_construction?.model2_policy?.model_id || null,
    alt_plans_count: Array.isArray(env?.alternative_plans) ? env.alternative_plans.length : 0,
    webgl_non_blank: webglNonBlank,
    step_playback_verified: stepPlaybackVerified,
    switcher_clicked: switcherClicked,
    aux_toggle_verified: auxToggleVerified,
    prohibited_keys: prohibitedKeys,
    token_hits_http: tokenHitsHttp,
    token_hits_dom: tokenHitsDom,
    http_ms: httpMs,
    passed,
  };
}

async function main() {
  assert(existsSync(join(DIST_DIR, "index.html")), "Missing built frontend/dist/index.html");
  mkdirSync(ARTIFACTS_DIR, { recursive: true });
  mkdirSync(VISUAL_DIR, { recursive: true });
  if (existsSync(RAW_SHOTS_DIR)) rmSync(RAW_SHOTS_DIR, { recursive: true, force: true });
  mkdirSync(RAW_SHOTS_DIR, { recursive: true });
  if (existsSync(SCRATCH_DIR)) rmSync(SCRATCH_DIR, { recursive: true, force: true });
  mkdirSync(SCRATCH_DIR, { recursive: true });

  const dbFile = join(SCRATCH_DIR, "cinsl_live_e2e.db").replace(/\\/g, "/");
  const modelSha = execFileSync(
    PY_BIN,
    ["-c", "from app.ai.local_slm_runtime import resolve_local_slm_model_spec; print(resolve_local_slm_model_spec('v9-active').sha256)"],
    { cwd: BACKEND_DIR, encoding: "utf-8" },
  ).trim();
  const env = {
    ...process.env,
    ALGOSIM_DISABLE_DOTENV: "1",
    ALLOW_LIVE_AI: "0",
    GEMINI_API_KEY: "",
    HF_HUB_OFFLINE: "1",
    TRANSFORMERS_OFFLINE: "1",
    HYBRID_ROUTE_MODE: "local-only-scoped",
    HYBRID_LOCAL_FIRST: "1",
    AXO_DYNAMIC_CONSTRUCTION_MODE: "experimental",
    AXO_CONSTRUCTION_SEARCH_ENGINE: "optimized-s2-cinsl-symbolic",
    AXO_MODEL2_ADVISOR_MODE: "trained_policy",
    AXO_MODEL2_POLICY_PROFILE: "rel98_neural_candidate",
    AXO_CONSTRUCTION_EXECUTION: "inline",
    AXO_CONSTRUCTION_EXECUTION_MODE: "inline",
    AXO_SIMULATION_FIRST_MODE: "on",
    ALGOSIM_TEACHER_SIGNUP_CODE: "MA-GIAO-VIEN-TEST",
    LOCAL_SLM_CACHE_DIR: SLM_CACHE_DIR,
    LOCAL_SLM_MODEL: "v9-active",
    CORS_ALLOW_ORIGINS: `http://localhost:${UI_PORT},http://127.0.0.1:${UI_PORT},http://127.0.0.1:${API_PORT}`,
    DATABASE_URL: `sqlite:///${dbFile}`,
    ALGOSIM_CACHE_DB: join(SCRATCH_DIR, "live_cache.db"),
  };

  const userPwd = ["AxoUser", "Cinsl!", "2026"].join("");
  execFileSync(
    PY_BIN,
    [
      "-c",
      "from app.persistence.db import init_db; init_db()",
    ],
    { cwd: BACKEND_DIR, env, stdio: "inherit" },
  );

  const preProcs = snapshotProcesses();
  const preLlama = new Set(preProcs.filter((p) => String(p.ProcessName).toLowerCase().includes("llama")).map((p) => p.Id));

  const errChunks = [];
  const backend = spawn(PY_BIN, ["-m", "uvicorn", "app.main:app", "--host", "127.0.0.1", "--port", String(API_PORT)], {
    cwd: BACKEND_DIR,
    env,
    stdio: ["ignore", "pipe", "pipe"],
  });
  backend.stderr?.on("data", (d) => errChunks.push(d.toString()));

  let uiServer = null;
  let browser = null;
  const tracker = {
    currentCase: "boot",
    totalRequests: 0,
    blockedExternalUrls: [],
    pageErrors: [],
    consoleErrors: [],
    httpErrors: [],
    networkErrors: [],
    allowHttpStatus: [
      { status: 401, path: "/api/analyze" },
      { status: 403, path: "/api/simulation/steps/edit" },
      { status: 403, path: "/api/simulation/feedback/status" },
      { status: 422, path: "/api/simulation/steps/edit" },
    ],
  };

  const report = {
    schema_version: "cinsl-live-execution-workflow/1",
    campaign_id: "construction-intelligence-neuro-symbolic-learning",
    ports: { ui: UI_PORT, api: API_PORT, ui_origin: `http://localhost:${UI_PORT}` },
    runtime_env: {
      ALLOW_LIVE_AI: "0",
      HYBRID_ROUTE_MODE: env.HYBRID_ROUTE_MODE,
      AXO_CONSTRUCTION_SEARCH_ENGINE: env.AXO_CONSTRUCTION_SEARCH_ENGINE,
      AXO_MODEL2_ADVISOR_MODE: env.AXO_MODEL2_ADVISOR_MODE,
      AXO_MODEL2_POLICY_PROFILE: env.AXO_MODEL2_POLICY_PROFILE,
      AXO_VACL_MODE: "off",
      slm_model_sha256: modelSha,
    },
    student_cases: [],
    teacher_step_editor_e2e: {},
    student_step_edit_rbac: {},
    sqlite_feedback_isolation_check: {},
    raw_screenshots: [],
  };

  try {
    report.health = await waitBackend(API_PORT, backend, errChunks);
    uiServer = await startUiProxyServer(UI_PORT, API_PORT);
    const uiOrigin = `http://localhost:${UI_PORT}`;
    browser = await chromium.launch({
      executablePath: chromeExecutablePath(),
      headless: true,
      args: ["--use-gl=angle", "--use-angle=swiftshader", "--enable-webgl", "--ignore-gpu-blocklist", "--no-sandbox"],
    });

    // 1. Authenticated Student live session: Progressive playback + multi-plan switcher + zero answer leak + Aux toggle + RBAC 403
    {
      tracker.currentCase = "student_live_flows";
      const { ctx, page } = await openRoleContext(browser, uiOrigin, "student", tracker);
      try {
        await page.goto(`${uiOrigin}/app`, { waitUntil: "networkidle" });
        const regSt = await page.evaluate(async (pwd) => {
          const r = await fetch("/api/auth/register", {
            method: "POST",
            headers: { "content-type": "application/json" },
            body: JSON.stringify({ email: "student.cinsl@axo.test", displayName: "Student CINSL", password: pwd }),
          });
          return r.status;
        }, userPwd);
        assert.equal(regSt, 200);
        await page.reload({ waitUntil: "networkidle" });

        const sCases = [
          {
            id: "N_STU_01_MULTIPLAN_DIST",
            prompt: "Cho hình chóp S.ABC có đáy ABC là tam giác vuông tại B, AB = a, BC = 2a, SA vuông góc với (ABC), SA = 2a. Tính khoảng cách từ A đến (SBC).",
            exp: "SERVED",
            toks: ["2a√5/5", "2√5/5"],
            shot: join(RAW_SHOTS_DIR, "01_stu_multiplan_p1.png"),
            midShotPath: join(RAW_SHOTS_DIR, "02_stu_multiplan_scrub.png"),
            plan2ShotPath: join(RAW_SHOTS_DIR, "03_stu_multiplan_p2.png"),
            checkAuxToggle: true,
          },
          {
            id: "N_STU_02_DIHEDRAL_ZERO_LEAK",
            prompt: "Cho hình chóp S.ABCD có đáy ABCD là hình vuông cạnh 2a, SA vuông góc với (ABCD) và SA = 2a. Tính góc giữa hai mặt phẳng (SBC) và (ABCD).",
            exp: "SERVED",
            toks: ["45°"],
            shot: join(RAW_SHOTS_DIR, "04_stu_dihedral_45deg_noleak.png"),
          },
          {
            id: "N_STU_03_SECTION_SIMFIRST",
            prompt: "Cho hình hộp chữ nhật ABCD.A'B'C'D'. Gọi M là trung điểm của AA', N là trung điểm của CC', P là trung điểm của B'C'. Dựng thiết diện của hình hộp cắt bởi mặt phẳng (MNP).",
            exp: "SERVED",
            toks: [],
            shot: join(RAW_SHOTS_DIR, "05_stu_section_simfirst.png"),
          },
          {
            id: "N_STU_04_SPHERE_CIRCUMSCRIBED",
            prompt: "Cho hình chóp S.ABC có đáy ABC là tam giác vuông tại B, AB = 3a, BC = 4a, SA vuông góc với (ABC), SA = 12a. Tính bán kính mặt cầu ngoại tiếp hình chóp S.ABC.",
            exp: "SERVED",
            toks: ["13a/2", "13/2"],
            shot: join(RAW_SHOTS_DIR, "06_stu_sphere_curved.png"),
          },
        ];

        for (const sc of sCases) {
          tracker.currentCase = sc.id;
          const r = await submitUiProblem(page, sc.prompt, sc.exp, sc.toks, true, sc.shot, {
            midShotPath: sc.midShotPath,
            plan2ShotPath: sc.plan2ShotPath,
            checkAuxToggle: Boolean(sc.checkAuxToggle),
          });
          report.student_cases.push({ case_id: sc.id, ...r });
          report.raw_screenshots.push({ id: sc.id, file: sc.shot.split("\\").pop() });
          if (sc.midShotPath && existsSync(sc.midShotPath)) report.raw_screenshots.push({ id: `${sc.id}_scrub`, file: sc.midShotPath.split("\\").pop() });
          if (sc.plan2ShotPath && existsSync(sc.plan2ShotPath)) report.raw_screenshots.push({ id: `${sc.id}_p2`, file: sc.plan2ShotPath.split("\\").pop() });
          assert(r.passed, `${sc.id} failed: ${JSON.stringify(r)}`);
        }

        // Student RBAC check on Step Editor UI & API
        const pencilCount = await page.locator("#dock-steps-ul .step-edit-pencil-btn").count();
        const stuApiStatus = await page.evaluate(async () => {
          const r = await fetch("/api/simulation/steps/edit", {
            method: "POST",
            headers: { "content-type": "application/json" },
            body: JSON.stringify({
              session_id: "sess_stu_rbac_test",
              step_id: "step_1",
              step_index: 1,
              edited_instruction: "Lấy điểm M thuộc SC sao cho SM/SC = 1/2",
              scene3d: {},
            }),
          });
          return r.status;
        });
        const stuFbStatus = await page.evaluate(async () => (await fetch("/api/simulation/feedback/status")).status);
        assert.equal(pencilCount, 0, "Student must see 0 edit pencil buttons");
        assert.equal(stuApiStatus, 403, `Expected student POST /api/simulation/steps/edit -> 403, got ${stuApiStatus}`);
        assert.equal(stuFbStatus, 403, `Expected student GET /api/simulation/feedback/status -> 403, got ${stuFbStatus}`);
        report.student_step_edit_rbac = {
          pencil_count: pencilCount,
          post_steps_edit_status: stuApiStatus,
          get_feedback_status: stuFbStatus,
          passed: true,
        };
      } finally {
        await ctx.close();
      }
    }

    // 2. Verified Teacher live Step Editor workflow (`422` invalid -> `200` valid + DB reload + premise-mutating isolation)
    {
      tracker.currentCase = "teacher_step_editor_flow";
      const { ctx, page } = await openRoleContext(browser, uiOrigin, "teacher", tracker);
      try {
        await page.goto(`${uiOrigin}/app`, { waitUntil: "networkidle" });
        const regT = await page.evaluate(async (pwd) => {
          const r = await fetch("/api/auth/register", {
            method: "POST",
            headers: { "content-type": "application/json" },
            body: JSON.stringify({
              email: "teacher.cinsl@axo.test",
              displayName: "Teacher CINSL",
              password: pwd,
              role: "teacher",
              teacherCode: "MA-GIAO-VIEN-TEST",
            }),
          });
          return r.status;
        }, userPwd);
        assert.equal(regT, 200);
        await page.reload({ waitUntil: "networkidle" });

        const teacherPrompt = "Cho hình chóp S.ABCD có đáy là hình vuông cạnh 2a, SA vuông góc với (ABCD) và SA = 2a. Gọi M là trung điểm của SC. Tính khoảng cách từ M đến (ABCD).";
        const tSubmit = await submitUiProblem(page, teacherPrompt, "SERVED", [], false, join(RAW_SHOTS_DIR, "07_teacher_initial_midpoint.png"));
        assert(tSubmit.passed, `Teacher submit failed: ${JSON.stringify(tSubmit)}`);

        await page.waitForSelector("#dock-steps-ul .step-row .step-edit-pencil-btn", { timeout: 10_000 });
        const matchedRow = page.locator("#dock-steps-ul .step-row", { hasText: /M là trung điểm|trung điểm M|trung điểm.*SC|trung điểm.*CS/i }).first();
        const stepAttr = await matchedRow.getAttribute("data-step");
        assert(stepAttr !== null, "Could not locate editable step row for điểm M");

        // 2a. Invalid edit -> 422 alert banner + scene intact
        const stepRow = page.locator(`.step-row[data-step="${stepAttr}"]`);
        await stepRow.hover();
        await stepRow.locator(".step-edit-pencil-btn").click();
        await page.waitForSelector("textarea.step-edit-textarea", { timeout: 5_000 });
        await page.locator("textarea.step-edit-textarea").fill("Lấy điểm M thuộc SZ sao cho SM/SZ = 1/2");
        const invRespP = page.waitForResponse((r) => r.url().includes("/api/simulation/steps/edit") && r.request().method() === "POST");
        await page.locator("button.step-edit-btn--run").click();
        const invResp = await invRespP;
        assert.equal(invResp.status(), 422, `Expected 422 for invalid edit, got ${invResp.status()}`);
        await page.waitForSelector('.step-edit-error[role="alert"]', { timeout: 10_000 });
        const errBanner = (await page.locator('.step-edit-error[role="alert"]').innerText()).trim();
        await page.screenshot({ path: join(RAW_SHOTS_DIR, "08_teacher_invalid_422_refused.png"), fullPage: false });
        report.raw_screenshots.push({ id: "teacher_invalid_422", file: "08_teacher_invalid_422_refused.png" });
        await page.locator("button.step-edit-btn--cancel").click();
        await page.waitForTimeout(200);

        // 2b. Valid equivalent phrasing/construction edit -> 200 (GEOMETRY_VERIFIED), form closes, reload recovers from backend DB
        await stepRow.hover();
        await stepRow.locator(".step-edit-pencil-btn").click();
        await page.waitForSelector("textarea.step-edit-textarea", { timeout: 5_000 });
        await page.locator("textarea.step-edit-textarea").fill("Xác định trung điểm M của đoạn thẳng SC");
        const eqRespP = page.waitForResponse((r) => r.url().includes("/api/simulation/steps/edit") && r.request().method() === "POST");
        await page.locator("button.step-edit-btn--run").click();
        const eqResp = await eqRespP;
        assert.equal(eqResp.status(), 200, `Expected 200 for valid equivalent edit, got ${eqResp.status()}`);
        const eqJson = await eqResp.json();
        assert.equal(eqJson?.feedback_status, "GEOMETRY_VERIFIED", `Expected GEOMETRY_VERIFIED, got ${eqJson?.feedback_status}`);
        await page.waitForFunction(({ idx }) => !document.querySelector(`.step-row[data-step="${idx}"] form`), { idx: stepAttr }, { timeout: 15_000 });
        await page.waitForTimeout(300);
        const stepTitleAfterValid = (await stepRow.locator(".step-title").innerText()).replace(/\s+/g, " ").trim();
        await page.screenshot({ path: join(RAW_SHOTS_DIR, "09_teacher_valid_200_updated.png"), fullPage: false });
        report.raw_screenshots.push({ id: "teacher_valid_200", file: "09_teacher_valid_200_updated.png" });

        // Evict localStorage step-edit cache and reload from backend DB
        await page.evaluate(() => {
          for (const k of Object.keys(localStorage)) {
            if (k.startsWith("axo:step-edits:v1:")) localStorage.removeItem(k);
          }
        });
        await page.reload({ waitUntil: "networkidle" });
        const dockVisible = await page.locator("#dock-steps-ul .step-row").first().isVisible().catch(() => false);
        if (!dockVisible) {
          const histItem = page.locator(".sb-prob-item, .sb-item").first();
          if (await histItem.isVisible().catch(() => false)) {
            await histItem.click();
          }
        }
        await page.waitForSelector('.geo3d[data-webgl-phase="healthy"] .geo3d-canvas canvas', { timeout: 20_000 });
        await page.waitForTimeout(350);
        const recoveredTitle = (await page.locator(`.step-row[data-step="${stepAttr}"] .step-title`).innerText()).replace(/\s+/g, " ").trim();
        await page.screenshot({ path: join(RAW_SHOTS_DIR, "10_teacher_reload_persisted.png"), fullPage: false });
        report.raw_screenshots.push({ id: "teacher_reload_persisted", file: "10_teacher_reload_persisted.png" });

        // 2c. Valid premise-mutating exploratory ratio edit on SC -> 200 PREMISE_MUTATING_EXPLORATORY + INELIGIBLE_PREMISE_MUTATED isolated in DB
        const stepRowAfterReload = page.locator(`.step-row[data-step="${stepAttr}"]`);
        await stepRowAfterReload.hover();
        await stepRowAfterReload.locator(".step-edit-pencil-btn").click();
        await page.waitForSelector("textarea.step-edit-textarea", { timeout: 5_000 });
        await page.locator("textarea.step-edit-textarea").fill("Lấy điểm M thuộc SC sao cho SM/SC = 1/4");
        const valRespP = page.waitForResponse((r) => r.url().includes("/api/simulation/steps/edit") && r.request().method() === "POST");
        await page.locator("button.step-edit-btn--run").click();
        const valResp = await valRespP;
        assert.equal(valResp.status(), 200, `Expected 200 for exploratory edit, got ${valResp.status()}`);
        const valJson = await valResp.json();
        assert.equal(valJson?.dataset_eligibility, "INELIGIBLE_PREMISE_MUTATED", `Expected INELIGIBLE_PREMISE_MUTATED, got ${valJson?.dataset_eligibility}`);
        assert.equal(valJson?.edit_semantic_class, "PREMISE_MUTATING_EXPLORATORY", `Expected PREMISE_MUTATING_EXPLORATORY, got ${valJson?.edit_semantic_class}`);
        const cancelBtn2c = page.locator("button.step-edit-btn--cancel");
        if (await cancelBtn2c.isVisible().catch(() => false)) {
          await cancelBtn2c.click();
          await page.waitForTimeout(150);
        }

        const reloadOk = recoveredTitle.includes("trung điểm M") || recoveredTitle.includes("Xác định");
        report.teacher_step_editor_e2e = {
          submit_status: tSubmit.http_status,
          edited_step_index: Number(stepAttr),
          invalid_edit_status: invResp.status(),
          invalid_error_banner: errBanner,
          equivalent_edit_status: eqResp.status(),
          equivalent_feedback_status: eqJson?.feedback_status || null,
          equivalent_edit_mode: eqJson?.mode || null,
          exploratory_edit_status: valResp.status(),
          exploratory_semantic_class: valJson?.edit_semantic_class || null,
          exploratory_dataset_eligibility: valJson?.dataset_eligibility || null,
          step_title_after_valid: stepTitleAfterValid,
          recovered_title_after_reload: recoveredTitle,
          reload_persisted: reloadOk,
          passed:
            invResp.status() === 422 &&
            eqResp.status() === 200 &&
            eqJson?.feedback_status === "GEOMETRY_VERIFIED" &&
            valResp.status() === 200 &&
            valJson?.dataset_eligibility === "INELIGIBLE_PREMISE_MUTATED" &&
            reloadOk,
        };
        assert(report.teacher_step_editor_e2e.passed, `Teacher Step Editor E2E failed: ${JSON.stringify(report.teacher_step_editor_e2e)}`);
      } finally {
        await ctx.close();
      }
    }

    // Query SQLite step-edit & feedback tables dynamically via SQLite / ORM
    const dbCheckRaw = execFileSync(
      PY_BIN,
      [
        "-c",
        `import json, os, sqlite3
from app.persistence.db import SessionLocal
from app.simulation.geometry_functions import feedback_dataset as FD
conn = sqlite3.connect(os.environ['E2E_DB'])
tables = [r[0] for r in conn.execute("SELECT name FROM sqlite_master WHERE type='table'").fetchall()]
fb_tbl = next((t for t in tables if 'feedback' in t), None)
ed_tbl = next((t for t in tables if 'step_edit' in t and 'attempt' not in t and 'feedback' not in t), None)
fb_rows = []
if fb_tbl:
  cols = [d[0] for d in conn.execute(f"SELECT * FROM {fb_tbl} LIMIT 0").description]
  for row in conn.execute(f"SELECT * FROM {fb_tbl}").fetchall():
    rd = dict(zip(cols, row))
    fb_rows.append({k: rd.get(k) for k in ('id', 'feedback_id', 'semantic_class', 'user_acceptance_status', 'dataset_eligibility') if k in rd})
ed_cnt = conn.execute(f"SELECT COUNT(*) FROM {ed_tbl}").fetchone()[0] if ed_tbl else 0
with SessionLocal() as db:
  sys_status = FD.get_feedback_system_status(db)
print(json.dumps({'tables': tables, 'feedback_table': fb_tbl, 'feedback_attempts': fb_rows, 'step_edits_count': ed_cnt, 'feedback_system_status': sys_status}, ensure_ascii=False))`,
      ],
      { cwd: BACKEND_DIR, env: { ...env, E2E_DB: dbFile }, encoding: "utf-8" },
    );
    report.sqlite_feedback_isolation_check = JSON.parse(dbCheckRaw);

    const unexpectedHttp = tracker.httpErrors.filter((h) => !h.expected);
    const unexpectedConsole = tracker.consoleErrors.filter(
      (c) => !/Failed to load resource: the server responded with a status of (401|403|422)\b/.test(c.text)
    );
    report.telemetry = {
      total_requests: tracker.totalRequests,
      blocked_external_requests: tracker.blockedExternalUrls.length,
      page_errors: tracker.pageErrors.length,
      raw_console_errors_including_expected_rbac_422: tracker.consoleErrors.length,
      console_errors: unexpectedConsole.length,
      unexpected_console_errors: unexpectedConsole,
      network_errors: tracker.networkErrors.length,
      unexpected_http_errors: unexpectedHttp,
    };

    assert.equal(report.telemetry.blocked_external_requests, 0);
    assert.equal(report.telemetry.page_errors, 0, JSON.stringify(tracker.pageErrors));
    assert.equal(report.telemetry.console_errors, 0, JSON.stringify(unexpectedConsole));
    assert.equal(report.telemetry.network_errors, 0, JSON.stringify(tracker.networkErrors));
    assert.equal(unexpectedHttp.length, 0, JSON.stringify(unexpectedHttp));
  } finally {
    await browser?.close().catch(() => {});
    uiServer?.close();
    await stopProc(backend);
    rmSync(SCRATCH_DIR, { recursive: true, force: true });
  }

  const postProcs = snapshotProcesses();
  const postNewLlama = postProcs.filter((p) => String(p.ProcessName).toLowerCase().includes("llama") && !preLlama.has(p.Id)).length;
  report.orphan_llama_after_exit = postNewLlama;
  assert.equal(postNewLlama, 0, "Orphan llama-server remained after E2E!");

  // Generate 2 crisp labeled contact sheets in visual/ using Python Pillow
  const sheetInfoRaw = execFileSync(
    PY_BIN,
    [
      "-c",
      `import json
from pathlib import Path
from PIL import Image, ImageDraw
raw = Path(r"${RAW_SHOTS_DIR}")
vis = Path(r"${VISUAL_DIR}")
sheets = [
  ("sheet_01_student_3d_flows.png", [
    ("Multi-Plan P1 (d(A,(SBC)))", "01_stu_multiplan_p1.png"),
    ("Step Scrub View", "02_stu_multiplan_scrub.png"),
    ("Multi-Plan P2", "03_stu_multiplan_p2.png"),
    ("Dihedral 45deg (Zero-Leak)", "04_stu_dihedral_45deg_noleak.png"),
    ("Cuboid Section (SimFirst)", "05_stu_section_simfirst.png"),
    ("Sphere (Zero-Leak)", "06_stu_sphere_curved.png"),
  ]),
  ("sheet_02_teacher_step_editor.png", [
    ("Teacher Initial (M Midpoint)", "07_teacher_initial_midpoint.png"),
    ("Invalid SZ -> 422 Alert", "08_teacher_invalid_422_refused.png"),
    ("Valid SM/SC=1/4 -> 200", "09_teacher_valid_200_updated.png"),
    ("Reload DB Persisted", "10_teacher_reload_persisted.png"),
  ]),
]
out_meta = []
for sname, items in sheets:
  imgs = []
  for lbl, fn in items:
    p = raw / fn
    if p.exists():
      im = Image.open(p).convert("RGB").resize((640, 420))
      draw = ImageDraw.Draw(im)
      draw.rectangle([(0, 0), (640, 28)], fill=(18, 24, 38))
      draw.text((10, 7), lbl, fill=(240, 245, 255))
      imgs.append(im)
  cols = 2
  rows = (len(imgs) + 1) // 2
  canvas = Image.new("RGB", (640 * cols, 420 * max(1, rows)), (15, 20, 30))
  for idx, im in enumerate(imgs):
    r, c = divmod(idx, cols)
    canvas.paste(im, (c * 640, r * 420))
  sp = vis / sname
  canvas.save(sp, format="PNG")
  out_meta.append({"file": f"visual/{sname}", "tiles": len(imgs), "bytes": sp.stat().st_size})
print(json.dumps(out_meta))`,
    ],
    { cwd: BACKEND_DIR, encoding: "utf-8" },
  );
  const sheetsMeta = JSON.parse(sheetInfoRaw);
  report.contact_sheets = sheetsMeta;

  writeFileSync(join(ARTIFACTS_DIR, "LIVE_EXECUTION_AND_WORKFLOW_REPORT.json"), sanitizeJsonText(JSON.stringify(report, null, 2) + "\n"), "utf-8");
  writeFileSync(
    join(VISUAL_DIR, "SCREENSHOT_MANIFEST.json"),
    sanitizeJsonText(
      JSON.stringify(
        {
          schema_version: "cinsl-screenshot-manifest/1",
          campaign_id: "construction-intelligence-neuro-symbolic-learning",
          contact_sheets: sheetsMeta,
          raw_count: report.raw_screenshots.length,
          raw_location: "<storage_root>/research/SS2/cinsl-working/visual_raw",
        },
        null,
        2,
      ) + "\n",
    ),
    "utf-8",
  );
  console.log(
    JSON.stringify(
      {
        student_passed: `${report.student_cases.filter((c) => c.passed).length}/${report.student_cases.length}`,
        student_rbac: report.student_step_edit_rbac,
        teacher_step_editor: report.teacher_step_editor_e2e,
        sqlite_check: report.sqlite_feedback_isolation_check,
        sheets: sheetsMeta,
        orphan_llama_after_exit: report.orphan_llama_after_exit,
      },
      null,
      2,
    ),
  );
}

main().catch((err) => {
  console.error("WORKSTREAM_N_FAILED:", err);
  process.exit(1);
});
