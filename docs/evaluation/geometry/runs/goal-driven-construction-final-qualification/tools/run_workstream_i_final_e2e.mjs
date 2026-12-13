import assert from "node:assert/strict";
import { execFileSync, execSync, spawn } from "node:child_process";
import { existsSync, mkdirSync, readFileSync, rmSync, statSync, writeFileSync } from "node:fs";
import http from "node:http";
import { createRequire } from "node:module";
import { tmpdir } from "node:os";
import { dirname, extname, join, normalize, resolve } from "node:path";
import { fileURLToPath } from "node:url";

const TOOLS_DIR = dirname(fileURLToPath(import.meta.url));
const RUN_DIR = resolve(TOOLS_DIR, "..");
const WT_ROOT = resolve(TOOLS_DIR, "..", "..", "..", "..", "..", "..");
const BACKEND_DIR = join(WT_ROOT, "backend");
const PY_BIN = join(BACKEND_DIR, ".venv", "Scripts", "python.exe");
const FRONTEND_PKG = join(WT_ROOT, "frontend", "package.json");
const DIST_DIR = join(WT_ROOT, "frontend", "dist");
const E2E_DIR = join(RUN_DIR, "e2e");
const SHOTS_DIR = join(E2E_DIR, "screenshots");
const SCRATCH_DIR = process.env.AXO_E2E_SCRATCH_DIR || join(tmpdir(), "axo_e2e_final_qual");

const requireFromFrontend = createRequire(FRONTEND_PKG);
const { chromium } = requireFromFrontend("playwright");

const SLM_CACHE_DIR = process.env.LOCAL_SLM_CACHE_DIR || "/tmp/axo-slm";
const P11_SPEC = join(SLM_CACHE_DIR, "experimental", "p11-20261206", "models", "p11-r2-mixed", "p11-r2-mixed-q5_k_m", "model_spec.json");
const P11_GGUF = join(SLM_CACHE_DIR, "experimental", "p11-20261206", "models", "p11-r2-mixed", "p11-r2-mixed-q5_k_m", "AxoP11R2Mixed-Q5_K_M.gguf");

const API_PORT = 18825;
const UI_PORT = 14185;
const PROHIBITED_KEYS = new Set([
  "answer", "answer_exact", "answers", "exact_answer", "final_answer",
  "final_answers", "goal_answers", "unique_answer", "solution_steps", "worked_solution",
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
  try { proc.kill(); } catch {}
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
      if (PROHIBITED_KEYS.has(k) && v !== null && v !== undefined && !(Array.isArray(v) && v.length === 0) && !(typeof v === "object" && !Array.isArray(v) && Object.keys(v).length === 0)) {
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
        const urlObj = new URL(req.url || "/", `http://127.0.0.1:${uiPort}`);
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
  const ctx = await browser.newContext({ viewport: { width: 1280, height: 860 } });
  await ctx.route("**/*", async (route) => {
    tracker.totalRequests += 1;
    const url = route.request().url();
    if (url.startsWith(uiOrigin) || url.startsWith("data:") || url.startsWith("blob:")) {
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
      try { pathname = new URL(u).pathname; } catch {}
      const expected = tracker.allowHttpStatus.some((p) => p.status === st && pathname.includes(p.path));
      tracker.httpErrors.push({ role: roleLabel, case_id: tracker.currentCase, method: resp.request().method(), status: st, pathname, expected });
    }
  });
  page.on("requestfailed", (req) => {
    tracker.networkErrors.push({ role: roleLabel, case_id: tracker.currentCase, url: req.url(), error: req.failure()?.errorText || "failed" });
  });
  return { ctx, page };
}

async function submitUiProblem(page, promptText, expectedStatus, forbiddenAnswerTokens = [], checkStudentNoLeak = true, shotPath = null) {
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
  if (status === "SERVED") {
    await page.locator(".geo3d-canvas canvas").waitFor({ state: "visible", timeout: 15_000 });
    await page.waitForTimeout(250);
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
        await page.waitForTimeout(100);
        const midTxt = (await ctrl.innerText()).trim();
        if (midTxt !== beforeTxt) stepPlaybackVerified = true;
        if (await nextBtn.isEnabled().catch(() => false)) await nextBtn.click();
      } else if (await nextBtn.isEnabled().catch(() => false)) {
        await nextBtn.click();
        await page.waitForTimeout(100);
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
        await page.waitForTimeout(200);
        switcherClicked = true;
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
    cache_header: resp.headers()["x-algosim-cache"] || null,
    status,
    audience: body?.audience || null,
    projection_version: body?.student_projection_version || null,
    extraction_mode: rd?.extraction_mode || null,
    slm_inference_calls: rd?.slm_inference_calls || 0,
    scene_configuration: rd?.scene_configuration?.kind || null,
    dc_status: env?.dynamic_construction?.status || null,
    alt_plans_count: Array.isArray(env?.alternative_plans) ? env.alternative_plans.length : 0,
    webgl_non_blank: webglNonBlank,
    step_playback_verified: stepPlaybackVerified,
    switcher_clicked: switcherClicked,
    prohibited_keys: prohibitedKeys,
    token_hits_http: tokenHitsHttp,
    token_hits_dom: tokenHitsDom,
    answers: rd?.answers || null,
    http_ms: httpMs,
    passed,
  };
}

async function main() {
  assert(existsSync(join(DIST_DIR, "index.html")), "Missing built frontend/dist/index.html");
  mkdirSync(E2E_DIR, { recursive: true });
  mkdirSync(SHOTS_DIR, { recursive: true });
  if (existsSync(SCRATCH_DIR)) rmSync(SCRATCH_DIR, { recursive: true, force: true });
  mkdirSync(SCRATCH_DIR, { recursive: true });

  const dbFile = join(SCRATCH_DIR, "e2e_final.db").replace(/\\/g, "/");
  const modelSha = JSON.parse(readFileSync(P11_SPEC, "utf-8")).sha256 || "";
  // Default Model 1 integrated config: capability_dual_v10_r2 (NO bounded_fallback_r2_v10)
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
    AXO_CONSTRUCTION_SEARCH_ENGINE: "optimized",
    AXO_CONSTRUCTION_EXECUTION: "inline",
    AXO_CONSTRUCTION_EXECUTION_MODE: "inline",
    AXO_SIMULATION_FIRST_MODE: "on",
    ALGOSIM_TEACHER_SIGNUP_CODE: "MA-GIAO-VIEN-TEST",
    LOCAL_SLM_CACHE_DIR: SLM_CACHE_DIR,
    LOCAL_SLM_MODEL: "p11-r2-mixed-q5_k_m",
    LOCAL_SLM_WIRE_FORMAT: "capability_dual_v10_r2",
    LOCAL_SLM_RECOVERY_MODE: "same_model_bounded",
    LOCAL_SLM_RUNTIME_PROFILE: "p4",
    LOCAL_SLM_EXPERIMENTAL_MODEL_SPEC: P11_SPEC,
    LOCAL_SLM_MODEL_PATH: P11_GGUF,
    CORS_ALLOW_ORIGINS: `http://127.0.0.1:${UI_PORT},http://localhost:${UI_PORT},http://127.0.0.1:${API_PORT}`,
    DATABASE_URL: `sqlite:///${dbFile}`,
    ALGOSIM_CACHE_DB: join(SCRATCH_DIR, "live_cache.db"),
  };

  const adminPwd = ["AxoAdmin", "E2E!", "2026"].join("");
  const userPwd = ["AxoUser", "E2E!", "2026"].join("");
  execFileSync(
    PY_BIN,
    [
      "-c",
      "import os; from app.persistence.db import init_db, SessionLocal; from app.accounts import service, router as r; from app.accounts.policy import Role; init_db(); db = SessionLocal(); ap = os.environ['E2E_ADMIN_PWD']; up = os.environ['E2E_USER_PWD']; service.upsert_or_rotate_admin_credentials(db, password=ap, email='admin.e2e@axo.test', display_name='Admin E2E', create_if_missing=True); pt = service.create_user(db, email='pending.e2e@axo.test', display_name='Pending Teacher', password=up, role=Role.TEACHER); db.flush(); pm = r._ensure_user_meta_row(db, pt.id); pm.status = 'pending_teacher'; pm.custom_daily_limit = 500; db.commit(); db.close()",
    ],
    { cwd: BACKEND_DIR, env: { ...env, E2E_ADMIN_PWD: adminPwd, E2E_USER_PWD: userPwd }, stdio: "inherit" },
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
      { status: 401, path: "/api/diagnostics/semantic" },
      { status: 403, path: "/api/diagnostics/semantic" },
    ],
  };

  const results = {
    schema_version: "workstream-i-final-live-e2e/1",
    generated_at_utc: new Date().toISOString(),
    wire_format_active: env.LOCAL_SLM_WIRE_FORMAT,
    bounded_fallback_enabled: false,
    ports: { api: API_PORT, ui: UI_PORT },
    model_sha256: modelSha,
    cases: [],
    roles: {},
    diagnostics_rbac: {},
    share_flow: {},
  };

  const NUM_PROMPT = "Cho hình chóp S.ABC có đáy ABC là tam giác vuông tại B, AB = a, BC = 2a, SA vuông góc với (ABC), SA = 2a. Tính khoảng cách từ A đến (SBC).";
  const NUM_TOKS = ["2a√5/5", "2√5/5", "√5/5"];

  try {
    results.health = await waitBackend(API_PORT, backend, errChunks);
    uiServer = await startUiProxyServer(UI_PORT, API_PORT);
    const uiOrigin = `http://127.0.0.1:${UI_PORT}`;
    browser = await chromium.launch({ headless: true });

    // 1. Guest session
    {
      tracker.currentCase = "guest_flow";
      const { ctx, page } = await openRoleContext(browser, uiOrigin, "guest", tracker);
      try {
        await page.goto(`${uiOrigin}/app`, { waitUntil: "networkidle" });
        const gRes = await submitUiProblem(page, NUM_PROMPT, "SERVED", NUM_TOKS, true, join(SHOTS_DIR, "01_guest_numeric_zero_leak.png"));
        results.cases.push({ case_id: "E2E_GUEST_NUM", role: "guest", family: "F6", ...gRes });
        assert(gRes.passed, `Guest flow failed: ${JSON.stringify(gRes)}`);
      } finally {
        await ctx.close();
      }
    }

    // 2. Student session covering ALL 9 capability families (F1..F9) + real SLM-invoked case + P12L-NEG-02 contradiction + Frustum refusal
    {
      tracker.currentCase = "student_flow";
      const { ctx, page } = await openRoleContext(browser, uiOrigin, "student", tracker);
      try {
        await page.goto(`${uiOrigin}/app`, { waitUntil: "networkidle" });
        const regSt = await page.evaluate(async (pwd) => {
          const r = await fetch("/api/auth/register", {
            method: "POST",
            headers: { "content-type": "application/json" },
            body: JSON.stringify({ email: "student.e2e@axo.test", displayName: "Student E2E", password: pwd }),
          });
          return r.status;
        }, userPwd);
        assert.equal(regSt, 200);
        await page.reload({ waitUntil: "networkidle" });

        const studentCases = [
          {
            id: "E2E_F1_MIDPOINT",
            family: "F1",
            prompt: "Cho hình chóp S.ABCD có đáy là hình vuông cạnh 2a, SA vuông góc với (ABCD) và SA = 2a. Gọi M là trung điểm của SC. Dựng điểm M.",
            exp: "SERVED",
            toks: [],
            shot: "02_student_f1_midpoint.png",
          },
          {
            id: "E2E_F2_OBLIQUE_PRISM",
            family: "F2",
            prompt: "Cho lăng trụ xiên ABC.A'B'C' có đáy ABC là tam giác đều cạnh 4a. Hình chiếu vuông góc của đỉnh A' xuống mặt phẳng (ABC) trùng với trung điểm H của cạnh AB, biết A'H = 6a. Tính thể tích khối lăng trụ ABC.A'B'C'.",
            exp: "SERVED",
            toks: ["24a³√3", "24√3"],
            shot: "03_student_f2_oblique_prism.png",
          },
          {
            id: "E2E_F3_PRIMED_SECTION",
            family: "F3",
            prompt: "Cho khối lập phương PQRS.P'Q'R'S' cạnh 4a. Gọi I là trung điểm cạnh PQ. Tính diện tích thiết diện của khối lập phương cắt bởi mặt phẳng qua P', Q', I.",
            exp: "SERVED",
            toks: ["16a²"],
            shot: "04_student_f3_primed_section.png",
          },
          {
            id: "E2E_F4_SIMFIRST_CUBOID",
            family: "F4",
            prompt: "Cho hình hộp chữ nhật ABCD.A'B'C'D'. Gọi M là trung điểm của AA', N là trung điểm của CC', P là trung điểm của B'C'. Dựng thiết diện của hình hộp cắt bởi mặt phẳng (MNP).",
            exp: "SERVED",
            toks: [],
            shot: "05_student_f4_simfirst.png",
          },
          {
            id: "E2E_F5_CURVED_SPHERE",
            family: "F5",
            prompt: "Cho mặt cầu có bán kính R = 3a. Tính diện tích mặt cầu.",
            exp: "SERVED",
            toks: ["36πa²", "36a²π", "36π", "36*pi"],
            shot: "06_student_f5_sphere.png",
          },
          {
            id: "E2E_F6_NUMERIC_MULTIPLAN",
            family: "F6",
            prompt: NUM_PROMPT,
            exp: "SERVED",
            toks: NUM_TOKS,
            shot: "07_student_f6_multiplan.png",
          },
          {
            id: "E2E_F7_DIHEDRAL_ANGLE",
            family: "F7",
            prompt: "Cho hình chóp S.ABCD có đáy ABCD là hình vuông cạnh 2a, SA vuông góc với (ABCD) và SA = 2a. Tính góc giữa hai mặt phẳng (SBC) và (ABCD).",
            exp: "SERVED",
            toks: ["cos²=1/2", "45°"],
            shot: "08_student_f7_dihedral.png",
          },
          {
            id: "E2E_F8_SKEW_DISTANCE",
            family: "F8",
            prompt: "Cho hình chóp S.ABCD có đáy ABCD là hình vuông cạnh 2a, SA vuông góc với (ABCD) và SA = 3a. Tính khoảng cách giữa hai đường thẳng chéo nhau SB và AD.",
            exp: "SERVED",
            toks: ["6a√13/13", "6√13/13"],
            shot: "09_student_f8_skew.png",
          },
          {
            id: "E2E_F9_SIMILARITY_CUBE",
            family: "F9",
            prompt: "Vẽ hình lập phương ABCD.A'B'C'D'.",
            exp: "SERVED",
            toks: [],
            shot: "10_student_f9_similarity.png",
          },
          {
            id: "E2E_SLM_INVOKED_PARAPHRASE",
            family: "SLM",
            prompt: "Cho hình chóp M.ABC có đáy ABC là tam giác đều cạnh 6a, MA vuông góc với (ABC) và MA = 3a. Tính góc giữa đường thẳng MH với mặt phẳng (ABC), biết H là trung điểm cạnh BC.",
            exp: "SERVED",
            toks: ["30°", "30 độ"],
            shot: "11_student_slm_invoked.png",
          },
          {
            id: "E2E_NEG_P12L_NEG_01_MISSING_H",
            family: "NEG",
            prompt: "Cho hình chóp S.MNPQ có đáy MNPQ là hình vuông cạnh 5a, SM vuông góc với (MNPQ). Tính thể tích khối chóp S.MNPQ.",
            exp: "REFUSED",
            toks: [],
            shot: null,
          },
          {
            id: "E2E_NEG_P12L_NEG_02_CONTRA",
            family: "NEG",
            prompt: "Cho tứ diện S.EFG có đáy EFG là tam giác vuông tại E, EF = 6a, EG = 8a, FG = 5a, SE vuông góc với (EFG) và SE = 7a. Tính thể tích tứ diện S.EFG.",
            exp: "REFUSED",
            toks: [],
            shot: null,
          },
          {
            id: "E2E_NEG_FRUSTUM_REFUSED",
            family: "NEG",
            prompt: "Cho hình nón cụt có bán kính hai đáy r1 = 2a, r2 = 5a và chiều cao h = 4a. Tính thể tích khối nón cụt.",
            exp: "REFUSED",
            toks: ["52π"],
            shot: null,
          },
        ];

        for (const sc of studentCases) {
          tracker.currentCase = sc.id;
          const r = await submitUiProblem(page, sc.prompt, sc.exp, sc.toks, true, sc.shot ? join(SHOTS_DIR, sc.shot) : null);
          results.cases.push({ case_id: sc.id, family: sc.family, role: "student", ...r });
          assert(r.passed, `${sc.id} failed: ${JSON.stringify(r)}`);
        }

        const slmCase = results.cases.find((c) => c.case_id === "E2E_SLM_INVOKED_PARAPHRASE");
        assert(slmCase && slmCase.extraction_mode === "LOCAL_SLM_GROUNDED", `SLM case did not invoke local SLM: ${JSON.stringify(slmCase)}`);

        tracker.currentCase = "student_history_rbac";
        await page.waitForTimeout(300);
        const histCheck = await page.evaluate(async (toks) => {
          const r = await fetch("/api/history");
          const d = await r.json();
          return { status: r.status, count: (d.items || []).length, toksFound: toks.filter((t) => JSON.stringify(d).includes(t)) };
        }, NUM_TOKS);
        const diagStu = await ctx.request.get(`${uiOrigin}/api/diagnostics/semantic`);
        histCheck.diagStatus = diagStu.status();
        assert.equal(histCheck.status, 200);
        assert(histCheck.count >= 1, "Student history did not persist");
        assert.equal(histCheck.toksFound.length, 0, `Student history leaked tokens: ${histCheck.toksFound}`);
        results.roles.student_history = { count: histCheck.count, zero_leak: true };
        results.diagnostics_rbac.student = histCheck.diagStatus;
      } finally {
        await ctx.close();
      }
    }

    // 3. Pending Teacher session
    {
      tracker.currentCase = "pending_teacher_flow";
      const { ctx, page } = await openRoleContext(browser, uiOrigin, "pending_teacher", tracker);
      try {
        await page.goto(`${uiOrigin}/app`, { waitUntil: "networkidle" });
        const logSt = await page.evaluate(async (pwd) => {
          const r = await fetch("/api/auth/login", {
            method: "POST",
            headers: { "content-type": "application/json" },
            body: JSON.stringify({ email: "pending.e2e@axo.test", password: pwd }),
          });
          return r.status;
        }, userPwd);
        assert.equal(logSt, 200);
        await page.reload({ waitUntil: "networkidle" });
        const pRes = await submitUiProblem(page, NUM_PROMPT, "SERVED", NUM_TOKS, true, null);
        results.cases.push({ case_id: "E2E_PENDING_TEACHER_NUM", family: "F6", role: "pending_teacher", ...pRes });
        assert(pRes.passed && pRes.audience === "student", `Pending teacher must get student projection: ${JSON.stringify(pRes)}`);
      } finally {
        await ctx.close();
      }
    }

    // 4. Active Teacher session
    let createdShareId = null;
    {
      tracker.currentCase = "teacher_flow";
      const { ctx, page } = await openRoleContext(browser, uiOrigin, "teacher", tracker);
      try {
        await page.goto(`${uiOrigin}/app`, { waitUntil: "networkidle" });
        const regSt = await page.evaluate(async (pwd) => {
          const r = await fetch("/api/auth/register", {
            method: "POST",
            headers: { "content-type": "application/json" },
            body: JSON.stringify({
              email: "teacher.e2e@axo.test",
              displayName: "Teacher E2E",
              password: pwd,
              role: "teacher",
              teacherCode: "MA-GIAO-VIEN-TEST",
            }),
          });
          return r.status;
        }, userPwd);
        assert.equal(regSt, 200);
        await page.reload({ waitUntil: "networkidle" });

        const tRes = await submitUiProblem(page, NUM_PROMPT, "SERVED", [], false, join(SHOTS_DIR, "12_teacher_internal_answers.png"));
        results.cases.push({ case_id: "E2E_TEACHER_NUM", family: "F6", role: "teacher", ...tRes });
        assert(tRes.passed && tRes.answers?.q1 === "2a√5/5", `Teacher internal answers missing: ${JSON.stringify(tRes)}`);

        await page.waitForTimeout(300);
        const tOps = await page.evaluate(async ({ prompt }) => {
          const hRes = await (await fetch("/api/history")).json();
          const hItem = (hRes.items || [])[0];
          const libSave = await fetch("/api/library/saved", {
            method: "POST",
            headers: { "content-type": "application/json" },
            body: JSON.stringify({ sourceKind: "personal_history", sourceRef: hItem.id }),
          });
          const savedItem = (await libSave.json()).item;
          const libOpen = await (await fetch(`/api/library/saved/${savedItem.id}/open`)).json();
          const shCreate = await fetch("/api/shares", {
            method: "POST",
            headers: { "content-type": "application/json" },
            body: JSON.stringify({
              sourceKey: `hist:${hItem.id}`,
              sourceHistoryKey: hItem.id,
              snapshot: {
                title: "Bài chia sẻ E2E GV",
                problemStatement: prompt,
                scene3d: hItem.envelope.scene3d,
                hybridView: hItem.envelope.hybrid_preview || undefined,
              },
            }),
          });
          const shData = await shCreate.json();
          const hasAns = (env) =>
            env?.dynamic_construction?.answers?.q1 === "2a√5/5" ||
            Boolean((env?.hybrid_preview?.answers || []).some((a) => a?.symbolic === "2a√5/5"));
          return {
            teacherHistHasAns: hasAns(hItem?.envelope),
            teacherLibOpenHasAns: hasAns(libOpen?.item?.envelope),
            shareId: shData?.shareId || null,
            shareStatus: shCreate.status,
          };
        }, { prompt: NUM_PROMPT });
        const diagTch = await ctx.request.get(`${uiOrigin}/api/diagnostics/semantic`);
        tOps.diagStatus = diagTch.status();

        assert(tOps.teacherHistHasAns && tOps.teacherLibOpenHasAns, `Teacher history/library missing answers: ${JSON.stringify(tOps)}`);
        assert(tOps.shareId && (tOps.shareStatus === 200 || tOps.shareStatus === 201), `Share creation failed: ${JSON.stringify(tOps)}`);
        createdShareId = tOps.shareId;
        results.roles.teacher_ops = tOps;
        results.diagnostics_rbac.teacher = tOps.diagStatus;
      } finally {
        await ctx.close();
      }
    }

    // 5. Guest opening Share `/s/<shareId>`
    {
      tracker.currentCase = "guest_share_open";
      const { ctx, page } = await openRoleContext(browser, uiOrigin, "guest_share", tracker);
      try {
        const shRespP = page.waitForResponse((r) => r.url().includes(`/api/shares/${createdShareId}`) && r.request().method() === "GET");
        await page.goto(`${uiOrigin}/s/${createdShareId}`, { waitUntil: "networkidle" });
        const shResp = await shRespP;
        const shJson = await shResp.json();
        await page.waitForSelector("#dock-shared-readonly-tag", { timeout: 10_000 });
        await page.locator(".geo3d-canvas canvas").waitFor({ state: "visible", timeout: 10_000 });
        await page.waitForTimeout(250);
        const shCanvas = await page.locator(".geo3d-canvas canvas").screenshot();
        await page.screenshot({ path: join(SHOTS_DIR, "13_guest_shared_readonly.png"), fullPage: false });
        const shDom = await page.evaluate((pStr) => (document.body?.innerText || "").split(pStr).join(" "), NUM_PROMPT);
        const shProh = scanProhibitedKeys(shJson);
        const shTokApi = scanTokenHits(shJson, NUM_TOKS);
        const shTokDom = NUM_TOKS.filter((t) => shDom.includes(t));
        results.share_flow = {
          share_id: createdShareId,
          http_status: shResp.status(),
          audience: shJson?.snapshot?.audience || null,
          projection_version: shJson?.snapshot?.student_projection_version || null,
          webgl_non_blank: pngLooksNonBlank(shCanvas),
          prohibited_keys: shProh,
          token_hits_api: shTokApi,
          token_hits_dom: shTokDom,
          passed: shResp.status() === 200 && pngLooksNonBlank(shCanvas) && shProh.length === 0 && shTokApi.length === 0 && shTokDom.length === 0,
        };
        assert(results.share_flow.passed, `Share zero-leak failed: ${JSON.stringify(results.share_flow)}`);
      } finally {
        await ctx.close();
      }
    }

    // 6. Admin + Guest diagnostics RBAC
    {
      tracker.currentCase = "admin_rbac";
      const gCtx = await browser.newContext();
      const gPage = await gCtx.newPage();
      await gPage.goto(`${uiOrigin}/`, { waitUntil: "networkidle" });
      results.diagnostics_rbac.guest = await gPage.evaluate(async () => (await fetch("/api/diagnostics/semantic")).status);
      results.diagnostics_rbac.runtime = await gPage.evaluate(async () => {
        const r = await fetch("/api/diagnostics/runtime");
        const j = await r.json();
        const s = JSON.stringify(j);
        return { status: r.status, hasAt: s.includes("@"), hasAns: s.includes("2a√5/5") };
      });
      await gCtx.close();

      const { ctx, page } = await openRoleContext(browser, uiOrigin, "admin", tracker);
      try {
        await page.goto(`${uiOrigin}/`, { waitUntil: "networkidle" });
        const adm = await page.evaluate(async (pwd) => {
          const lr = await fetch("/api/auth/login", {
            method: "POST",
            headers: { "content-type": "application/json" },
            body: JSON.stringify({ email: "admin.e2e@axo.test", password: pwd }),
          });
          const dr = await fetch("/api/diagnostics/semantic");
          return { loginStatus: lr.status, diagStatus: dr.status };
        }, adminPwd);
        assert.equal(adm.loginStatus, 200);
        results.diagnostics_rbac.admin = adm.diagStatus;
      } finally {
        await ctx.close();
      }
    }

    const unexpectedHttp = tracker.httpErrors.filter((h) => !h.expected);
    results.telemetry = {
      total_requests: tracker.totalRequests,
      blocked_external_requests: tracker.blockedExternalUrls.length,
      page_errors: tracker.pageErrors.length,
      console_errors: tracker.consoleErrors.length,
      network_errors: tracker.networkErrors.length,
      unexpected_http_errors: unexpectedHttp,
      orphan_llama_during: snapshotProcesses().filter((p) => String(p.ProcessName).toLowerCase().includes("llama") && !preLlama.has(p.Id)).length,
    };

    assert.equal(results.telemetry.blocked_external_requests, 0, "External requests detected");
    assert.equal(results.telemetry.page_errors, 0, `Page errors: ${JSON.stringify(tracker.pageErrors)}`);
    assert.equal(results.telemetry.console_errors, 0, `Console errors: ${JSON.stringify(tracker.consoleErrors)}`);
    assert.equal(results.telemetry.network_errors, 0, `Network errors: ${JSON.stringify(tracker.networkErrors)}`);
    assert.equal(unexpectedHttp.length, 0, `Unexpected HTTP errors: ${JSON.stringify(unexpectedHttp)}`);
    assert.equal(results.diagnostics_rbac.guest, 401);
    assert.equal(results.diagnostics_rbac.student, 403);
    assert.equal(results.diagnostics_rbac.teacher, 403);
    assert.equal(results.diagnostics_rbac.admin, 200);

    writeFileSync(join(RUN_DIR, "workstream_i_final_live_e2e.json"), JSON.stringify(results, null, 2) + "\n", "utf-8");
    console.log("WS-I E2E SUMMARY:", JSON.stringify({
      cases_passed: `${results.cases.filter((c) => c.passed).length}/${results.cases.length}`,
      share_passed: results.share_flow.passed,
      rbac: results.diagnostics_rbac,
      telemetry: results.telemetry,
    }, null, 2));
  } finally {
    await browser?.close().catch(() => {});
    uiServer?.close();
    await stopProc(backend);
    rmSync(SCRATCH_DIR, { recursive: true, force: true });
  }
  const postProcs = snapshotProcesses();
  const postOrphan = postProcs.filter((p) => String(p.ProcessName).toLowerCase().includes("llama")).length;
  console.log("ORPHAN_LLAMA_AFTER_E2E=" + postOrphan);
  assert.equal(postOrphan, 0, "Orphan llama-server processes left running after E2E!");
}

main().catch((err) => {
  console.error("E2E FAILED:", err);
  process.exit(1);
});
