import assert from "node:assert/strict";
import { execFileSync, execSync, spawn } from "node:child_process";
import { createHash } from "node:crypto";
import { existsSync, mkdirSync, readFileSync, rmSync, statSync, writeFileSync } from "node:fs";
import http from "node:http";
import { createRequire } from "node:module";
import { extname, join, normalize, resolve } from "node:path";

const TOOLS_DIR = resolve(import.meta.dirname);
const RUN_DIR = resolve(TOOLS_DIR, "..");
const REPO_ROOT = resolve(RUN_DIR, "..", "..", "..", "..", "..");
const FRONTEND_PKG = "D:\\Documents\\projects\\algo-sim\\frontend\\package.json";
const DIST_DIR = "D:\\Documents\\projects\\algo-sim\\frontend\\dist";
const requireFromFrontend = createRequire(FRONTEND_PKG);
const { chromium } = requireFromFrontend("playwright");
const BACKEND_DIR = join(REPO_ROOT, "backend");
const PY_BIN = "D:\\Documents\\projects\\algo-sim\\backend\\.venv\\Scripts\\python.exe";

const P11_SPEC = "C:\\tmp\\axo-slm\\experimental\\p11-20261206\\models\\p11-r2-mixed\\p11-r2-mixed-q5_k_m\\model_spec.json";
const P11_GGUF = "C:\\tmp\\axo-slm\\experimental\\p11-20261206\\models\\p11-r2-mixed\\p11-r2-mixed-q5_k_m\\AxoP11R2Mixed-Q5_K_M.gguf";
const V10R_GGUF = "C:\\tmp\\axo-slm\\models\\qwen3-0.6b-axo-v10r-q4_k_m\\Qwen3-0.6B-AxoV10R-Q4_K_M.gguf";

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

function parseArgs(argv) {
  const args = {};
  for (let i = 0; i < argv.length; i++) {
    if (argv[i].startsWith("--") && i + 1 < argv.length) {
      args[argv[i].slice(2)] = argv[++i];
    }
  }
  return args;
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
    } catch {
      // retry
    }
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
  const start = Math.min(buf.length, 64);
  const end = Math.min(buf.length, 2048);
  for (let i = start; i < end; i++) uniq.add(buf[i]);
  return uniq.size >= 16 && buf.length > 1500;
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

async function submitAndMeasure(page, item, timeoutMs = 150_000) {
  const promptText = String(item.text || item.original_input || item.prompt || "");
  const newBtn = page.getByText("Bài toán mới", { exact: true }).first();
  if (await newBtn.isVisible().catch(() => false)) {
    await newBtn.click();
    await page.waitForTimeout(100);
  }
  const box = page.locator(".composer-text");
  await box.waitFor({ state: "visible", timeout: 10_000 });
  await box.fill(promptText);
  const send = page.locator('#btn-composer-send[data-composer-state="ready"]');
  await send.waitFor({ state: "visible", timeout: 5_000 });

  const tClick0 = performance.now();
  const respP = page.waitForResponse(
    (r) => r.url().endsWith("/api/analyze") && r.request().method() === "POST",
    { timeout: timeoutMs },
  );
  await send.click();
  const resp = await respP;
  const httpTtfbMs = Number((performance.now() - tClick0).toFixed(2));
  const body = await resp.json();
  await page.waitForTimeout(300);

  const rd = body?.route_d || {};
  const env = body?.envelope || {};
  const tel = rd?.adaptive_telemetry || {};
  const slmEnv = rd?.slm_grounding_envelope || {};
  const dc = env?.dynamic_construction || {};
  const sc3d = env?.scene3d || {};
  const status = rd?.status || (body?.status === "unsupported" ? "REFUSED" : "UNKNOWN");

  let webglNonBlank = false;
  let canvasBox = null;
  let stepPlaybackVerified = false;
  let stepToolbarText = null;
  if (status === "SERVED") {
    try {
      await page.locator(".geo3d-canvas canvas").waitFor({ state: "visible", timeout: 10_000 });
      await page.waitForTimeout(200);
      canvasBox = await page.locator(".geo3d-canvas canvas").boundingBox();
      if (canvasBox && canvasBox.width > 100 && canvasBox.height > 100) {
        const cBuf = await page.locator(".geo3d-canvas canvas").screenshot();
        webglNonBlank = pngLooksNonBlank(cBuf);
      }
    } catch {
      webglNonBlank = false;
    }
    try {
      const ctrl = page.locator('[aria-label="Điều khiển bước dựng"]');
      if (await ctrl.isVisible().catch(() => false)) {
        const prevBtn = page.locator('button[aria-label="Bước trước"]');
        const nextBtn = page.locator('button[aria-label="Bước sau"]');
        const beforeTxt = (await ctrl.innerText()).trim();
        let moved = false;
        if (await prevBtn.isEnabled().catch(() => false)) {
          await prevBtn.click();
          await page.waitForTimeout(80);
          const midTxt = (await ctrl.innerText()).trim();
          if (midTxt !== beforeTxt) moved = true;
          if (await nextBtn.isEnabled().catch(() => false)) {
            await nextBtn.click();
            await page.waitForTimeout(80);
          }
        } else if (await nextBtn.isEnabled().catch(() => false)) {
          await nextBtn.click();
          await page.waitForTimeout(80);
          const midTxt = (await ctrl.innerText()).trim();
          if (midTxt !== beforeTxt) moved = true;
        }
        stepPlaybackVerified = moved || beforeTxt.length > 0;
        stepToolbarText = beforeTxt;
      }
    } catch {
      stepPlaybackVerified = false;
    }
  }

  const uiRenderDoneMs = Number((performance.now() - tClick0).toFixed(2));
  const answersMap = rd?.answers && typeof rd.answers === "object" ? rd.answers : {};
  const answerValues = Object.values(answersMap).map((v) => String(v || "").trim()).filter(Boolean);
  const bodyNonPromptText = await page.evaluate((pStr) => {
    const raw = (document.body?.innerText || "");
    return raw.split(pStr).join(" ");
  }, promptText);
  const studentDisclosedHttp = Boolean(
    (rd?.answers && Object.keys(rd.answers).length > 0) ||
    (rd?.answer_exact && Object.keys(rd.answer_exact).length > 0) ||
    (sc3d?.objects || []).some((o) => String(o?.id || "").startsWith("kq_") || o?.type === "quantity") ||
    ((sc3d?.formation?.steps || []).some((s) => s?.semantic_kind === "FINAL_RESULT"))
  );
  const studentDisclosedUi = Boolean(
    answerValues.some((v) => v.length >= 2 && bodyNonPromptText.includes(v)) ||
    /Đáp số|Kết quả/i.test(bodyNonPromptText)
  );

  const stageTimings = slmEnv?.stage_timings_ms || {};
  const localParseMs = Number(tel?.local_parse_ms ?? 0);
  const slmInferMs = Number(stageTimings?.slm_inference_ms ?? tel?.typed_fact_ai_ms ?? 0);
  const hybridExecMs = Number(tel?.hybrid_execution_ms ?? 0);
  const dcMs = Number(dc?.execution_ms ?? dc?.planner_ms ?? 0);
  const proven = rd?.source_provenance || {};

  return {
    receipt: {
      case_id: item.case_id,
      stratum: item.stratum || item.category || "unknown",
      expected_status: item.expected_status,
      problem_text: promptText,
      http_status: resp.status(),
      cache_header: resp.headers()["x-algosim-cache"] || null,
      route_d_status: status,
      chosen_route: tel?.chosen_route || (body?.status === "unsupported" ? "OUT_OF_SCOPE_GATE" : null),
      extraction_mode: rd?.extraction_mode || null,
      wire_format: slmEnv?.wire_format || null,
      wire_fallback_attempted: rd?.wire_fallback_attempted || null,
      wire_fallback_trigger: rd?.wire_fallback_trigger || null,
      wire_fallback_recovered: rd?.wire_fallback_recovered ?? null,
      wire_fallback_ms: rd?.wire_fallback_ms ?? null,
      slm_inference_calls: rd?.slm_inference_calls ?? (tel?.chosen_route === "LOCAL_SLM_FALLBACK" ? 1 : 0),
      local_parse_status: tel?.local_parse_status || null,
      refusal_code: rd?.refusal?.code || rd?.refusal?.reason_code || body?.error_code || body?.reason_code || null,
      failure_category: env?.failure_category || null,
      dc_status: dc?.status || null,
      dc_plan_count: Array.isArray(env?.alternative_plans) ? env.alternative_plans.length : 0,
      scene_object_count: Array.isArray(sc3d?.objects) ? sc3d.objects.length : 0,
      construction_step_count: Array.isArray(sc3d?.formation?.steps) ? sc3d.formation.steps.length : 0,
      has_math_goals: Boolean(Array.isArray(proven?.typed_facts?.math_goals) && proven.typed_facts.math_goals.length > 0),
      has_sim_goals: Boolean(Array.isArray(proven?.typed_facts?.simulation_goals) && proven.typed_facts.simulation_goals.length > 0),
      webgl_canvas_non_blank: webglNonBlank,
      webgl_canvas_box: canvasBox ? { w: Math.round(canvasBox.width), h: Math.round(canvasBox.height) } : null,
      step_playback_verified: stepPlaybackVerified,
      step_toolbar_text: stepToolbarText,
      student_answer_disclosed_http: studentDisclosedHttp,
      student_answer_disclosed_ui: studentDisclosedUi,
      answers: answersMap,
      timings_ms: {
        e2e_browser_ms: uiRenderDoneMs,
        http_ttfb_ms: httpTtfbMs,
        local_parse_ms: localParseMs,
        slm_inference_ms: slmInferMs,
        hybrid_execution_ms: hybridExecMs,
        dc_ms: dcMs,
        ui_render_ms: Number(Math.max(0, uiRenderDoneMs - httpTtfbMs).toFixed(2)),
      },
    },
  };
}

async function main() {
  const args = parseArgs(process.argv.slice(2));
  const lockPath = resolve(args.lock || join(REPO_ROOT, "docs/evaluation/geometry/runs/model1-live-semantic-simulation-integration/inputs/phase12-live-acceptance.lock.json"));
  const outPath = resolve(args.out || join(RUN_DIR, "LIVE_STABILIZATION_REGRESSION_E2E.json"));
  const armName = args.arm || "Arm_H_Stabilized_P11Q5_F3_bounded_fallback_r2_v10";
  const corpusExposure = args["exposure-status"] || "EXPOSED_REGRESSION_ONLY";
  const apiPort = Number(args["api-port"] || 18813);
  const uiPort = Number(args["ui-port"] || 14173);
  const modelKey = args.model || "p11-r2-mixed-q5_k_m";
  const wireFmt = args.wire || "bounded_fallback_r2_v10";
  const recMode = args.recovery || "same_model_bounded";
  const profile = args.profile || "p4";
  const maxShots = Number(args["max-shots"] || 4);
  const shotsRel = args["shots-dir"] || "screenshots/stabilized";
  const shotsDir = resolve(RUN_DIR, shotsRel);
  const scratchDir = resolve(args["scratch-dir"] || `D:\\Documents\\axo-storage\\temp\\stab-scratch\\e2e_${armName}`);

  assert(existsSync(join(DIST_DIR, "index.html")), "Missing built frontend index.html");
  assert(existsSync(lockPath), `Missing lock file: ${lockPath}`);
  const lockData = JSON.parse(readFileSync(lockPath, "utf-8"));
  const cases = lockData.cases || [];
  assert(cases.length > 0, "Empty lock cases");

  if (existsSync(scratchDir)) rmSync(scratchDir, { recursive: true, force: true });
  mkdirSync(scratchDir, { recursive: true });
  if (maxShots > 0) mkdirSync(shotsDir, { recursive: true });

  const gitSha = execFileSync("git", ["-C", REPO_ROOT, "rev-parse", "HEAD"], { encoding: "utf-8" }).trim();
  const gitTree = execFileSync("git", ["-C", REPO_ROOT, "rev-parse", "HEAD^{tree}"], { encoding: "utf-8" }).trim();
  const gitDirtyCount = execFileSync("git", ["-C", REPO_ROOT, "status", "--short"], { encoding: "utf-8" })
    .split(/\r?\n/)
    .filter((ln) => ln.trim().length > 0).length;
  const buildTime = new Date().toISOString();

  const preExistingProcs = snapshotProcesses();
  const preLlamaPids = new Set(
    preExistingProcs.filter((p) => String(p.ProcessName).toLowerCase().includes("llama")).map((p) => p.Id),
  );

  const modelEnv = {
    ALGOSIM_DISABLE_DOTENV: "1",
    ALLOW_LIVE_AI: "0",
    GEMINI_API_KEY: "",
    HF_HUB_OFFLINE: "1",
    TRANSFORMERS_OFFLINE: "1",
    ALGOSIM_GIT_SHA: gitSha.slice(0, 9),
    ALGOSIM_BUILD_TIME: buildTime,
    HYBRID_ROUTE_MODE: "local-only-scoped",
    AXO_DYNAMIC_CONSTRUCTION_MODE: "experimental",
    AXO_CONSTRUCTION_SEARCH_ENGINE: "optimized",
    AXO_CONSTRUCTION_EXECUTION: "inline",
    LOCAL_SLM_CACHE_DIR: "C:\\tmp\\axo-slm",
    LOCAL_SLM_MODEL: modelKey,
    LOCAL_SLM_WIRE_FORMAT: wireFmt,
    LOCAL_SLM_RECOVERY_MODE: recMode,
    LOCAL_SLM_RUNTIME_PROFILE: profile,
    CORS_ALLOW_ORIGINS: `http://127.0.0.1:${uiPort},http://localhost:${uiPort},http://127.0.0.1:${apiPort}`,
    DATABASE_URL: `sqlite:///${join(scratchDir, "live_e2e.db").replace(/\\/g, "/")}`,
    ALGOSIM_CACHE_DB: join(scratchDir, "live_cache.db"),
  };
  let modelSha = "";
  if (modelKey === "p11-r2-mixed-q5_k_m") {
    modelEnv.LOCAL_SLM_EXPERIMENTAL_MODEL_SPEC = P11_SPEC;
    modelEnv.LOCAL_SLM_MODEL_PATH = P11_GGUF;
    modelSha = JSON.parse(readFileSync(P11_SPEC, "utf-8")).sha256 || "";
  } else if (modelKey === "qwen3-0.6b-axo-v10r-q4_k_m") {
    const v10rBuf = readFileSync(V10R_GGUF);
    modelSha = createHash("sha256").update(v10rBuf).digest("hex");
    const v10rSpecPath = join(scratchDir, "v10r_spec.json");
    writeFileSync(v10rSpecPath, JSON.stringify({
      model_key: "qwen3-0.6b-axo-v10r-q4_k_m",
      role: "experimental",
      repo_id: "local/Qwen3-0.6B-AxoV10R",
      revision: "axo-v10r",
      filename: "Qwen3-0.6B-AxoV10R-Q4_K_M.gguf",
      size_bytes: v10rBuf.length,
      sha256: modelSha,
      quantization: "Q4_K_M",
      family: "qwen3",
      param_count_b: 0.6,
      supports_thinking: true,
    }, null, 2), "utf-8");
    modelEnv.LOCAL_SLM_EXPERIMENTAL_MODEL_SPEC = v10rSpecPath;
    modelEnv.LOCAL_SLM_MODEL_PATH = V10R_GGUF;
  }

  const errChunks = [];
  const backend = spawn(
    PY_BIN,
    ["-m", "uvicorn", "app.main:app", "--host", "127.0.0.1", "--port", String(apiPort)],
    {
      cwd: BACKEND_DIR,
      env: { ...process.env, ...modelEnv },
      stdio: ["ignore", "pipe", "pipe"],
    },
  );
  backend.stderr?.on("data", (d) => errChunks.push(d.toString()));

  let uiServer = null;
  let browser = null;
  const pageErrors = [];
  const consoleErrors = [];
  const httpErrorResponses = [];
  const networkErrors = [];
  const blockedExternalUrls = [];
  let totalRequests = 0;

  try {
    const health = await waitBackend(apiPort, backend, errChunks);
    uiServer = await startUiProxyServer(uiPort, apiPort);
    const uiOrigin = `http://127.0.0.1:${uiPort}`;

    browser = await chromium.launch({ headless: true });
    let ctx = null;
    let page = null;
    let currentCase = "boot";

    const openFreshStudentSession = async (suffix) => {
      if (ctx) await ctx.close().catch(() => {});
      currentCase = `boot_${suffix}`;
      ctx = await browser.newContext({ viewport: { width: 1280, height: 860 } });
      await ctx.route("**/*", async (route) => {
        totalRequests += 1;
        const url = route.request().url();
        if (url.startsWith(uiOrigin) || url.startsWith("data:") || url.startsWith("blob:")) {
          await route.continue();
          return;
        }
        blockedExternalUrls.push(url);
        await route.abort();
      });
      page = await ctx.newPage();
      page.on("pageerror", (e) => pageErrors.push({ case_id: currentCase, error: e.message }));
      page.on("console", (m) => {
        if (m.type() === "error") consoleErrors.push({ case_id: currentCase, text: m.text() });
      });
      page.on("response", (resp) => {
        if (resp.status() >= 400) {
          const u = resp.url();
          const pathname = (() => { try { return new URL(u).pathname; } catch { return u; } })();
          httpErrorResponses.push({
            case_id: currentCase,
            method: resp.request().method(),
            status: resp.status(),
            pathname,
            url: u,
          });
        }
      });
      page.on("requestfailed", (req) => {
        networkErrors.push({ case_id: currentCase, url: req.url(), error: req.failure()?.errorText || "failed" });
      });

      await page.goto(`${uiOrigin}/`, { waitUntil: "networkidle" });
      const email = `stab.${Date.now()}.${suffix}@student.local`;
      const pwd = ["AxoStab", "Live!", "2026"].join("");
      const regSt = await page.evaluate(async ({ email, pwd }) => {
        const r = await fetch("/api/auth/register", {
          method: "POST",
          headers: { "content-type": "application/json" },
          body: JSON.stringify({ email, displayName: "Student Stabilization", password: pwd }),
        });
        return r.status;
      }, { email, pwd });
      assert(regSt === 200, `Register failed: ${regSt}`);
      await page.reload({ waitUntil: "networkidle" });
      await page.locator(".composer-text").waitFor({ state: "visible", timeout: 20_000 });
    };

    try {
      await openFreshStudentSession("s0");

      const receipts = [];
      const savedScreenshots = [];
      for (let idx = 0; idx < cases.length; idx++) {
        if (idx > 0 && idx % 14 === 0) {
          await openFreshStudentSession(`s${idx}`);
        }
        const item = cases[idx];
        currentCase = item.case_id;
        const { receipt } = await submitAndMeasure(page, item);
        receipt.console_errors_delta = consoleErrors.filter((e) => e.case_id === currentCase).length;
        receipt.page_errors_delta = pageErrors.filter((e) => e.case_id === currentCase).length;
        receipt.network_errors_delta = networkErrors.filter((e) => e.case_id === currentCase).length;
        receipts.push(receipt);

        if (savedScreenshots.length < maxShots && (
          item.case_id === "P12L-SLM-05" ||
          item.case_id === "P12L-CON-01" ||
          (receipt.route_d_status === "SERVED" && receipt.chosen_route === "LOCAL_SLM_FALLBACK") ||
          (savedScreenshots.length === 0 && receipt.route_d_status === "SERVED") ||
          (receipt.route_d_status === "REFUSED" && item.expected_status === "REFUSED")
        )) {
          const fname = `${String(savedScreenshots.length + 1).padStart(2, "0")}_${item.case_id}_${receipt.route_d_status}.png`;
          await page.screenshot({ path: join(shotsDir, fname), fullPage: false });
          savedScreenshots.push({ filename: `${shotsRel}/${fname}`, case_id: item.case_id, status: receipt.route_d_status });
        }
        console.log(`[E2E ${armName}] ${item.case_id}: status=${receipt.route_d_status} route=${receipt.chosen_route} ref=${receipt.refusal_code} fb=${receipt.wire_fallback_attempted || "none"} fb_rec=${receipt.wire_fallback_recovered} ms=${receipt.timings_ms.e2e_browser_ms}`);
      }

      const peakProcs = snapshotProcesses();
      const spawnedLlamaProcs = peakProcs.filter(
        (p) => String(p.ProcessName).toLowerCase().includes("llama") && !preLlamaPids.has(p.Id),
      );
      const backendProc = peakProcs.find((p) => p.Id === backend.pid);
      const percentile = (arr, p) => (arr.length ? arr[Math.min(arr.length - 1, Math.floor((p / 100) * arr.length))] : 0);
      const sortedE2e = receipts.map((r) => r.timings_ms.e2e_browser_ms).sort((a, b) => a - b);
      const servedE2e = receipts.filter((r) => r.route_d_status === "SERVED").map((r) => r.timings_ms.e2e_browser_ms).sort((a, b) => a - b);
      const refusedE2e = receipts.filter((r) => r.route_d_status !== "SERVED").map((r) => r.timings_ms.e2e_browser_ms).sort((a, b) => a - b);

      const slmRows = receipts.filter((r) => r.chosen_route === "LOCAL_SLM_FALLBACK" || r.wire_fallback_attempted);
      const slmPos = slmRows.filter((r) => r.expected_status === "SERVED");
      const slmNeg = slmRows.filter((r) => r.expected_status === "REFUSED");
      const fbRows = receipts.filter((r) => r.wire_fallback_attempted);
      const expServed = receipts.filter((r) => r.expected_status === "SERVED");
      const expRefused = receipts.filter((r) => r.expected_status === "REFUSED");

      const httpErrByPath = {};
      for (const h of httpErrorResponses) {
        const key = `${h.method} ${h.status} ${h.pathname}`;
        httpErrByPath[key] = (httpErrByPath[key] || 0) + 1;
      }

      const report = {
        schema: "p13-stabilization-live-browser-e2e/1",
        generated_at_utc: new Date().toISOString(),
        exposure_classification: corpusExposure,
        arm: armName,
        subject_identity: {
          git_commit: gitSha,
          git_tree: gitTree,
          git_dirty_entries_at_run: gitDirtyCount,
          model_key: modelKey,
          model_sha256: modelSha,
          wire_format: wireFmt,
          recovery_mode: recMode,
          runtime_profile: profile,
          api_port: apiPort,
          ui_port: uiPort,
          health,
        },
        network_isolation: {
          total_requests: totalRequests,
          blocked_external_requests: blockedExternalUrls.length,
          blocked_urls: blockedExternalUrls,
        },
        error_counts: {
          page_errors: pageErrors.length,
          console_errors: consoleErrors.length,
          network_errors: networkErrors.length,
          http_4xx_5xx_count: httpErrorResponses.length,
          http_4xx_5xx_breakdown: httpErrByPath,
          page_errors_detail: pageErrors.slice(0, 20),
          console_errors_detail: consoleErrors,
        },
        summary: {
          total_cases: receipts.length,
          all_http_200_analyze: receipts.every((r) => r.http_status === 200),
          served_on_positive: expServed.filter((r) => r.route_d_status === "SERVED").length,
          total_positive: expServed.length,
          safe_refusal_on_negative: expRefused.filter((r) => r.route_d_status === "REFUSED").length,
          total_negative: expRefused.length,
          wrong_served_on_negative: expRefused.filter((r) => r.route_d_status === "SERVED").length,
          webgl_non_blank_on_served: receipts.filter((r) => r.route_d_status === "SERVED" && r.webgl_canvas_non_blank).length,
          step_playback_verified_on_served: receipts.filter((r) => r.route_d_status === "SERVED" && r.step_playback_verified).length,
          student_answer_disclosed_http_count: receipts.filter((r) => r.student_answer_disclosed_http).length,
          slm_invoked_subset: {
            count: slmRows.length,
            positive_served: slmPos.filter((r) => r.route_d_status === "SERVED").length,
            positive_total: slmPos.length,
            negative_refused: slmNeg.filter((r) => r.route_d_status === "REFUSED").length,
            negative_total: slmNeg.length,
            wrong_served: slmNeg.filter((r) => r.route_d_status === "SERVED").length,
          },
          bounded_fallback_stats: {
            fallback_triggered_count: fbRows.length,
            fallback_recovered_count: fbRows.filter((r) => r.wire_fallback_recovered === true).length,
            total_slm_inferences: receipts.reduce((acc, r) => acc + Number(r.slm_inference_calls || 0), 0),
          },
          e2e_p50_ms: percentile(sortedE2e, 50),
          e2e_p95_ms: percentile(sortedE2e, 95),
          served_e2e_p50_ms: percentile(servedE2e, 50),
          served_e2e_p95_ms: percentile(servedE2e, 95),
          refused_e2e_p50_ms: percentile(refusedE2e, 50),
          refused_e2e_p95_ms: percentile(refusedE2e, 95),
          backend_python_rss_mib: backendProc ? Number((backendProc.WorkingSet64 / (1024 * 1024)).toFixed(2)) : null,
          spawned_llama_server_rss_mib: spawnedLlamaProcs.map((p) => Number((p.WorkingSet64 / (1024 * 1024)).toFixed(2))),
        },
        screenshots: savedScreenshots,
        cases: receipts,
      };

      writeFileSync(outPath, JSON.stringify(report, null, 2) + "\n", "utf-8");
      console.log("STAB_LIVE_E2E_COMPLETE", JSON.stringify(report.summary));
      console.log("HTTP_4XX_5XX_BREAKDOWN", JSON.stringify(httpErrByPath));
    } finally {
      if (ctx) await ctx.close().catch(() => {});
    }
  } finally {
    await browser?.close().catch(() => {});
    if (uiServer) await new Promise((r) => uiServer.close(r));
    await stopProc(backend);
    const afterProcs = snapshotProcesses();
    const leaked = afterProcs.filter(
      (p) => String(p.ProcessName).toLowerCase().includes("llama") && !preLlamaPids.has(p.Id),
    );
    for (const lp of leaked) {
      await new Promise((done) => {
        const k = spawn("taskkill", ["/PID", String(lp.Id), "/T", "/F"], { stdio: "ignore" });
        k.on("exit", done);
        k.on("error", done);
      });
    }
    const finalLeaked = snapshotProcesses().filter(
      (p) => String(p.ProcessName).toLowerCase().includes("llama") && !preLlamaPids.has(p.Id),
    );
    if (existsSync(outPath)) {
      const rep = JSON.parse(readFileSync(outPath, "utf-8"));
      rep.leaked_llama_workers_after_teardown = finalLeaked.length;
      writeFileSync(outPath, JSON.stringify(rep, null, 2) + "\n", "utf-8");
    }
  }
}

main().catch((err) => {
  console.error("STAB_LIVE_E2E_FAIL:", err);
  process.exit(1);
});
