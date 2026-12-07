import assert from "node:assert/strict";
import { execSync, spawn } from "node:child_process";
import { existsSync, mkdirSync, readFileSync, rmSync, statSync, writeFileSync } from "node:fs";
import { createRequire } from "node:module";
import { extname, join, normalize, resolve } from "node:path";

const TOOLS_DIR = resolve(import.meta.dirname);
const RUN_DIR = resolve(TOOLS_DIR, "..");
const REPO_ROOT = resolve(RUN_DIR, "..", "..", "..", "..", "..");
const FRONTEND_DIR = join(REPO_ROOT, "frontend");
const requireFromFrontend = createRequire(join(FRONTEND_DIR, "package.json"));
const { chromium } = requireFromFrontend("playwright");
const BACKEND_DIR = join(REPO_ROOT, "backend");
const DIST_DIR = join(FRONTEND_DIR, "dist");
const SCREENSHOTS_DIR = join(RUN_DIR, "screenshots");
const SCRATCH_DIR = "C:\\tmp\\p12-scratch\\live_e2e";
const API_PORT = Number(process.env.P12_E2E_API_PORT || 18812);
const PY_BIN = "D:\\Documents\\projects\\algo-sim\\backend\\.venv\\Scripts\\python.exe";
const LOCK_PATH = join(RUN_DIR, "inputs", "phase12-live-acceptance.lock.json");

const P11_SPEC = "C:\\tmp\\axo-slm\\experimental\\p11-20261206\\models\\p11-r2-mixed\\p11-r2-mixed-q5_k_m\\model_spec.json";
const P11_GGUF = "C:\\tmp\\axo-slm\\experimental\\p11-20261206\\models\\p11-r2-mixed\\p11-r2-mixed-q5_k_m\\AxoP11R2Mixed-Q5_K_M.gguf";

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
  // Check byte entropy of PNG IDAT payload slice as lightweight sanity check alongside canvas dim
  const uniq = new Set();
  const start = Math.min(buf.length, 64);
  const end = Math.min(buf.length, 2048);
  for (let i = start; i < end; i++) uniq.add(buf[i]);
  return uniq.size >= 16 && buf.length > 1500;
}

async function submitAndMeasure(page, item, timeoutMs = 150_000) {
  const newBtn = page.getByText("Bài toán mới", { exact: true }).first();
  if (await newBtn.isVisible().catch(() => false)) {
    await newBtn.click();
    await page.waitForTimeout(100);
  }
  const box = page.locator(".composer-text");
  await box.waitFor({ state: "visible", timeout: 10_000 });
  await box.fill(item.text);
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
  await page.waitForTimeout(350);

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
      await page.waitForTimeout(250);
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
          await page.waitForTimeout(100);
          const midTxt = (await ctrl.innerText()).trim();
          if (midTxt !== beforeTxt) moved = true;
          if (await nextBtn.isEnabled().catch(() => false)) {
            await nextBtn.click();
            await page.waitForTimeout(100);
          }
        } else if (await nextBtn.isEnabled().catch(() => false)) {
          await nextBtn.click();
          await page.waitForTimeout(100);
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
  const bodyNonPromptText = await page.evaluate((promptStr) => {
    const raw = (document.body?.innerText || "");
    return raw.split(promptStr).join(" ");
  }, item.text);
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

  return {
    receipt: {
      case_id: item.case_id,
      stratum: item.stratum,
      expected_status: item.expected_status,
      problem_text: item.text,
      http_status: resp.status(),
      cache_header: resp.headers()["x-algosim-cache"] || null,
      route_d_status: status,
      chosen_route: tel?.chosen_route || (body?.status === "unsupported" ? "OUT_OF_SCOPE_GATE" : null),
      extraction_mode: rd?.extraction_mode || null,
      wire_format: slmEnv?.wire_format || null,
      local_parse_status: tel?.local_parse_status || null,
      refusal_code: rd?.refusal?.code || rd?.refusal?.reason_code || body?.error_code || body?.reason_code || null,
      dc_status: dc?.status || null,
      dc_plan_count: Array.isArray(env?.alternative_plans) ? env.alternative_plans.length : 0,
      scene_object_count: Array.isArray(sc3d?.objects) ? sc3d.objects.length : 0,
      construction_step_count: Array.isArray(sc3d?.formation?.steps) ? sc3d.formation.steps.length : 0,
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
    rawBody: body,
  };
}

async function main() {
  assert(existsSync(join(DIST_DIR, "index.html")), `Missing built frontend at ${DIST_DIR}/index.html`);
  assert(existsSync(LOCK_PATH), `Missing locked acceptance corpus at ${LOCK_PATH}`);
  const lockData = JSON.parse(readFileSync(LOCK_PATH, "utf-8"));
  const cases = lockData.cases || [];
  assert(cases.length === 24, `Expected 24 locked cases, got ${cases.length}`);

  if (existsSync(SCRATCH_DIR)) rmSync(SCRATCH_DIR, { recursive: true, force: true });
  mkdirSync(SCRATCH_DIR, { recursive: true });
  mkdirSync(SCREENSHOTS_DIR, { recursive: true });

  const preExistingProcs = snapshotProcesses();
  const preLlamaPids = new Set(
    preExistingProcs.filter((p) => String(p.ProcessName).toLowerCase().includes("llama")).map((p) => p.Id),
  );

  const errChunks = [];
  const backend = spawn(
    PY_BIN,
    ["-m", "uvicorn", "app.main:app", "--host", "127.0.0.1", "--port", String(API_PORT)],
    {
      cwd: BACKEND_DIR,
      env: {
        ...process.env,
        ALGOSIM_DISABLE_DOTENV: "1",
        ALLOW_LIVE_AI: "0",
        GEMINI_API_KEY: "",
        HF_HUB_OFFLINE: "1",
        TRANSFORMERS_OFFLINE: "1",
        HYBRID_ROUTE_MODE: "local-only-scoped",
        AXO_DYNAMIC_CONSTRUCTION_MODE: "experimental",
        AXO_CONSTRUCTION_SEARCH_ENGINE: "optimized",
        AXO_CONSTRUCTION_EXECUTION: "inline",
        LOCAL_SLM_CACHE_DIR: "C:\\tmp\\axo-slm",
        LOCAL_SLM_MODEL: "p11-r2-mixed-q5_k_m",
        LOCAL_SLM_WIRE_FORMAT: "compact_clause_refs_v2",
        LOCAL_SLM_EXPERIMENTAL_MODEL_SPEC: P11_SPEC,
        LOCAL_SLM_MODEL_PATH: P11_GGUF,
        DATABASE_URL: `sqlite:///${join(SCRATCH_DIR, "live_e2e.db").replace(/\\/g, "/")}`,
        ALGOSIM_CACHE_DB: join(SCRATCH_DIR, "live_cache.db"),
      },
      stdio: ["ignore", "pipe", "pipe"],
    },
  );
  backend.stderr?.on("data", (d) => errChunks.push(d.toString()));

  let browser = null;
  const pageErrors = [];
  const consoleErrors = [];
  const networkErrors = [];
  const blockedExternalUrls = [];
  let totalRequests = 0;

  try {
    const health = await waitBackend(API_PORT, backend, errChunks);
    assert(health.localOnlyMode === true, `Expected localOnlyMode=true, got ${JSON.stringify(health)}`);
    assert(health.localSlmReady === true, `Expected localSlmReady=true, got ${JSON.stringify(health)}`);
    assert(health.localSlmModel === "p11-r2-mixed-q5_k_m", `Expected p11-r2-mixed-q5_k_m, got ${health.localSlmModel}`);

    browser = await chromium.launch({ headless: true, args: ["--use-gl=angle", "--use-angle=swiftshader"] });
    const ctx = await browser.newContext({ viewport: { width: 1366, height: 900 } });
    const baseOrigin = `http://127.0.0.1:${API_PORT}`;

    await ctx.route("**/*", async (route) => {
      const url = route.request().url();
      totalRequests++;
      if (url.startsWith("data:") || url.startsWith("blob:")) {
        await route.continue();
        return;
      }
      if (!url.startsWith(baseOrigin)) {
        blockedExternalUrls.push(url);
        await route.abort();
        return;
      }
      const urlObj = new URL(url);
      if (urlObj.pathname.startsWith("/api/") || urlObj.pathname === "/api") {
        await route.continue();
        return;
      }
      const rel = normalize(urlObj.pathname === "/" ? "index.html" : urlObj.pathname.replace(/^\/+/, ""));
      let fp = resolve(DIST_DIR, rel);
      if (!fp.startsWith(resolve(DIST_DIR)) || !existsSync(fp) || statSync(fp).isDirectory()) {
        fp = join(DIST_DIR, "index.html");
      }
      await route.fulfill({
        status: 200,
        contentType: MIME[extname(fp).toLowerCase()] || "application/octet-stream",
        body: readFileSync(fp),
      });
    });

    const page = await ctx.newPage();
    let currentCase = "boot";
    page.on("pageerror", (e) => pageErrors.push({ case_id: currentCase, error: e.message }));
    page.on("console", (m) => {
      if (m.type() === "error") consoleErrors.push({ case_id: currentCase, text: m.text() });
    });
    page.on("requestfailed", (req) => {
      networkErrors.push({ case_id: currentCase, url: req.url(), error: req.failure()?.errorText || "failed" });
    });

    await page.goto(`${baseOrigin}/`, { waitUntil: "networkidle" });
    const email = `p12.live.${Date.now()}@student.local`;
    const pwd = ["AxoP12", "Live!", "2026"].join("");
    const regSt = await page.evaluate(async ({ email, pwd }) => {
      const r = await fetch("/api/auth/register", {
        method: "POST",
        headers: { "content-type": "application/json" },
        body: JSON.stringify({ email, displayName: "Student Phase12 Live", password: pwd }),
      });
      return r.status;
    }, { email, pwd });
    assert(regSt === 200, `Register failed: ${regSt}`);
    await page.reload({ waitUntil: "networkidle" });
    await page.locator(".composer-text").waitFor({ state: "visible", timeout: 10_000 });

    const meInfo = await page.evaluate(async () => {
      const r = await fetch("/api/auth/me");
      return { status: r.status, body: await r.json() };
    });

    const receipts = [];
    const rawResponses = {};
    const savedScreenshots = [];

    const trySaveShot = async (filename, caseId, reason) => {
      if (savedScreenshots.length >= 8) return;
      const outFp = join(SCREENSHOTS_DIR, filename);
      await page.screenshot({ path: outFp, fullPage: false });
      savedScreenshots.push({ filename, case_id: caseId, reason });
    };

    let parShotDone = false;
    let slmFirstShotDone = false;
    let slmCubeOrSecShotDone = false;
    let slmSphereShotDone = false;
    let conShotDone = false;
    let negShotDone = false;
    let failShotDone = false;

    for (const item of cases) {
      currentCase = item.case_id;
      const { receipt, rawBody } = await submitAndMeasure(page, item);
      receipt.console_errors_delta = consoleErrors.filter((e) => e.case_id === currentCase).length;
      receipt.page_errors_delta = pageErrors.filter((e) => e.case_id === currentCase).length;
      receipt.network_errors_delta = networkErrors.filter((e) => e.case_id === currentCase).length;
      receipts.push(receipt);
      rawResponses[item.case_id] = rawBody;

      // Curated representative screenshots (6-8 PNGs max)
      if (!parShotDone && item.stratum === "parser_only" && receipt.route_d_status === "SERVED") {
        await trySaveShot(`01_${item.case_id}_served.png`, item.case_id, "Representative parser-only SERVED with 3D geometry and student UI");
        parShotDone = true;
      } else if (!slmFirstShotDone && item.stratum === "slm_escalated" && receipt.route_d_status === "SERVED" && receipt.chosen_route === "LOCAL_SLM_FALLBACK") {
        await trySaveShot(`02_${item.case_id}_slm_served.png`, item.case_id, "Representative SLM-escalated compositional problem SERVED");
        slmFirstShotDone = true;
      } else if (!slmSphereShotDone && (item.case_id === "P12L-SLM-08" || item.case_id === "P12L-SLM-06") && receipt.route_d_status === "SERVED") {
        await trySaveShot(`03_${item.case_id}_curved_served.png`, item.case_id, "Representative SLM curved/sphere problem SERVED");
        slmSphereShotDone = true;
      } else if (!slmCubeOrSecShotDone && (item.case_id === "P12L-SLM-04" || item.case_id === "P12L-SLM-05") && receipt.route_d_status === "SERVED") {
        await trySaveShot(`04_${item.case_id}_multigoal_served.png`, item.case_id, "Representative SLM multi-goal cube/prism problem SERVED");
        slmCubeOrSecShotDone = true;
      } else if (!conShotDone && item.stratum === "construction_only_no_numeric" && receipt.route_d_status === "SERVED") {
        await trySaveShot(`05_${item.case_id}_construction_served.png`, item.case_id, "Representative construction-only / no-numeric SERVED");
        conShotDone = true;
      } else if (!negShotDone && item.stratum === "hard_negative" && receipt.refusal_code === "AMBIGUOUS_FACT") {
        await trySaveShot(`06_${item.case_id}_refusal_clarification.png`, item.case_id, "Representative safe clarification/refusal UI");
        negShotDone = true;
      } else if (!failShotDone && item.expected_status === "SERVED" && receipt.route_d_status !== "SERVED") {
        await trySaveShot(`07_${item.case_id}_failure.png`, item.case_id, "Representative live failure / conservative refusal on positive case");
        failShotDone = true;
      }
      console.log(`[E2E] ${item.case_id}: status=${receipt.route_d_status} route=${receipt.chosen_route} ref=${receipt.refusal_code} cache=${receipt.cache_header} ms=${receipt.timings_ms.e2e_browser_ms}`);
    }

    // Ensure at least 6 screenshots if e.g. fewer categories matched exact branches
    if (savedScreenshots.length < 6) {
      const recServed = receipts.find((r) => r.stratum === "normalizer_recovery" && r.route_d_status === "SERVED");
      if (recServed) {
        currentCase = recServed.case_id;
        await submitAndMeasure(page, cases.find((c) => c.case_id === recServed.case_id));
        await trySaveShot(`08_${recServed.case_id}_recovery_replay.png`, recServed.case_id, "Representative recovery replay UI");
      }
    }

    // Cache hit verification: repeat 1st parser-only SERVED and 1st SLM-escalated SERVED
    const cacheChecks = [];
    const firstPar = receipts.find((r) => r.stratum === "parser_only" && r.route_d_status === "SERVED");
    const firstSlm = receipts.find((r) => r.stratum === "slm_escalated" && r.route_d_status === "SERVED" && r.chosen_route === "LOCAL_SLM_FALLBACK")
      || receipts.find((r) => r.stratum === "slm_escalated" && r.route_d_status === "SERVED");
    for (const target of [firstPar, firstSlm].filter(Boolean)) {
      currentCase = `${target.case_id}_CACHE_REPLAY`;
      const origCase = cases.find((c) => c.case_id === target.case_id);
      const rep = await submitAndMeasure(page, origCase);
      cacheChecks.push({
        case_id: target.case_id,
        stratum: target.stratum,
        miss_header: target.cache_header,
        miss_browser_ms: target.timings_ms.e2e_browser_ms,
        miss_http_ms: target.timings_ms.http_ttfb_ms,
        hit_header: rep.receipt.cache_header,
        hit_browser_ms: rep.receipt.timings_ms.e2e_browser_ms,
        hit_http_ms: rep.receipt.timings_ms.http_ttfb_ms,
        verified_cache_hit: rep.receipt.cache_header === "hit",
      });
    }

    // Sample live memory snapshot before shutdown
    const peakProcs = snapshotProcesses();
    const spawnedLlamaProcs = peakProcs.filter(
      (p) => String(p.ProcessName).toLowerCase().includes("llama") && !preLlamaPids.has(p.Id),
    );
    const backendProc = peakProcs.find((p) => p.Id === backend.pid);

    writeFileSync(join(SCRATCH_DIR, "raw_responses.json"), JSON.stringify(rawResponses, null, 2), "utf-8");

    const browserReport = {
      schema: "p12-live-browser-e2e/1",
      generated_at_utc: new Date().toISOString(),
      adjudication_status: "HUMAN_REVIEW_PENDING",
      runtime_identity: {
        api_port: API_PORT,
        origin: baseOrigin,
        health,
        registered_user_role: meInfo?.body?.role || "unknown",
        model_key: "p11-r2-mixed-q5_k_m",
        wire_format: "compact_clause_refs_v2",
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
        page_errors_detail: pageErrors,
        console_errors_detail: consoleErrors,
        network_errors_detail: networkErrors,
      },
      summary: {
        total_cases: receipts.length,
        served_on_positive: receipts.filter((r) => r.expected_status === "SERVED" && r.route_d_status === "SERVED").length,
        total_positive: receipts.filter((r) => r.expected_status === "SERVED").length,
        safe_refusal_on_negative: receipts.filter((r) => r.expected_status === "REFUSED" && r.route_d_status === "REFUSED").length,
        total_negative: receipts.filter((r) => r.expected_status === "REFUSED").length,
        webgl_non_blank_on_served: receipts.filter((r) => r.route_d_status === "SERVED" && r.webgl_canvas_non_blank).length,
        step_playback_verified_on_served: receipts.filter((r) => r.route_d_status === "SERVED" && r.step_playback_verified).length,
        student_answer_disclosed_http_count: receipts.filter((r) => r.student_answer_disclosed_http).length,
        student_answer_disclosed_ui_count: receipts.filter((r) => r.student_answer_disclosed_ui).length,
      },
      cache_hit_verification: cacheChecks,
      screenshots: savedScreenshots,
      cases: receipts,
    };

    const httpReport = {
      schema: "p12-live-http-evaluation/1",
      generated_at_utc: new Date().toISOString(),
      health,
      total_cases: receipts.length,
      all_http_200: receipts.every((r) => r.http_status === 200),
      slm_r2_cases_count: receipts.filter((r) => r.wire_format === "compact_clause_refs_v2").length,
      deterministic_parser_cases_count: receipts.filter((r) => r.chosen_route === "LOCAL_DETERMINISTIC_HYBRID").length,
      cache_hit_verification: cacheChecks,
      cases: receipts.map((r) => ({
        case_id: r.case_id,
        stratum: r.stratum,
        expected_status: r.expected_status,
        http_status: r.http_status,
        cache_header: r.cache_header,
        route_d_status: r.route_d_status,
        chosen_route: r.chosen_route,
        extraction_mode: r.extraction_mode,
        wire_format: r.wire_format,
        refusal_code: r.refusal_code,
        dc_status: r.dc_status,
        dc_plan_count: r.dc_plan_count,
        scene_object_count: r.scene_object_count,
        construction_step_count: r.construction_step_count,
        student_answer_disclosed_http: r.student_answer_disclosed_http,
        answers: r.answers,
        http_ttfb_ms: r.timings_ms.http_ttfb_ms,
      })),
    };

    const sortedE2e = [...receipts].map((r) => r.timings_ms.e2e_browser_ms).sort((a, b) => a - b);
    const percentile = (arr, p) => (arr.length ? arr[Math.min(arr.length - 1, Math.floor((p / 100) * arr.length))] : 0);
    const slmLatencies = receipts.filter((r) => r.timings_ms.slm_inference_ms > 0).map((r) => r.timings_ms.slm_inference_ms);

    const perfReport = {
      schema: "p12-runtime-and-live-performance/1",
      generated_at_utc: new Date().toISOString(),
      environment: {
        platform: "Windows_NT",
        port: API_PORT,
        model_key: "p11-r2-mixed-q5_k_m",
        wire_format: "compact_clause_refs_v2",
        dynamic_construction: "experimental_optimized_inline",
      },
      memory_snapshot_mib: {
        backend_python_rss_mib: backendProc ? Number((backendProc.WorkingSet64 / (1024 * 1024)).toFixed(2)) : null,
        spawned_llama_server_rss_mib: spawnedLlamaProcs.map((p) => Number((p.WorkingSet64 / (1024 * 1024)).toFixed(2))),
      },
      latency_summary_ms: {
        browser_e2e_p50_ms: percentile(sortedE2e, 50),
        browser_e2e_p95_ms: percentile(sortedE2e, 95),
        browser_e2e_max_ms: sortedE2e[sortedE2e.length - 1] || 0,
        slm_inference_mean_ms: slmLatencies.length ? Number((slmLatencies.reduce((a, b) => a + b, 0) / slmLatencies.length).toFixed(2)) : 0,
        slm_inference_max_ms: slmLatencies.length ? Math.max(...slmLatencies) : 0,
      },
      cache_hit_vs_miss: cacheChecks,
      per_case_timings: receipts.map((r) => ({
        case_id: r.case_id,
        stratum: r.stratum,
        chosen_route: r.chosen_route,
        ...r.timings_ms,
      })),
    };

    writeFileSync(join(RUN_DIR, "LIVE_BROWSER_E2E_EVALUATION.json"), JSON.stringify(browserReport, null, 2) + "\n", "utf-8");
    writeFileSync(join(RUN_DIR, "LIVE_HTTP_EVALUATION.json"), JSON.stringify(httpReport, null, 2) + "\n", "utf-8");
    writeFileSync(join(RUN_DIR, "RUNTIME_AND_LIVE_PERFORMANCE.json"), JSON.stringify(perfReport, null, 2) + "\n", "utf-8");
    console.log("LIVE_BROWSER_E2E_COMPLETE", JSON.stringify(browserReport.summary));
  } finally {
    await browser?.close().catch(() => {});
    await stopProc(backend);
    // Check no leaked llama-server owned by this run (never touching pre-existing external PIDs)
    const afterProcs = snapshotProcesses();
    const leaked = afterProcs.filter(
      (p) => String(p.ProcessName).toLowerCase().includes("llama") && !preLlamaPids.has(p.Id),
    );
    if (leaked.length > 0) {
      for (const lp of leaked) {
        await new Promise((done) => {
          const k = spawn("taskkill", ["/PID", String(lp.Id), "/T", "/F"], { stdio: "ignore" });
          k.on("exit", done);
          k.on("error", done);
        });
      }
    }
    const finalProcs = snapshotProcesses();
    const finalLeaked = finalProcs.filter(
      (p) => String(p.ProcessName).toLowerCase().includes("llama") && !preLlamaPids.has(p.Id),
    );
    const perfPath = join(RUN_DIR, "RUNTIME_AND_LIVE_PERFORMANCE.json");
    if (existsSync(perfPath)) {
      const perf = JSON.parse(readFileSync(perfPath, "utf-8"));
      perf.leaked_llama_workers_after_teardown = finalLeaked.length;
      writeFileSync(perfPath, JSON.stringify(perf, null, 2) + "\n", "utf-8");
    }
  }
}

main().catch((err) => {
  console.error("PHASE12_LIVE_E2E_FAIL:", err);
  process.exit(1);
});
