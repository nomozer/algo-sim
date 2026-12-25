import assert from "node:assert/strict";
import { spawn } from "node:child_process";
import { existsSync, mkdirSync, mkdtempSync, readFileSync, statSync, writeFileSync } from "node:fs";
import http from "node:http";
import net from "node:net";
import { dirname, extname, join, normalize, resolve } from "node:path";
import { chromium } from "playwright";
import { scriptRunDir } from "./evidence.mjs";

const FRONTEND_DIR = resolve(import.meta.dirname, "..");
const REPO_ROOT = resolve(FRONTEND_DIR, "..");
const BACKEND_DIR = join(REPO_ROOT, "backend");
const DEFAULT_RUN_DIR = scriptRunDir("dynamic-construction-browser");
const DIST_DIR = join(FRONTEND_DIR, "dist");
// Optional: run the same flows with the Model 2 trained policy (`trained_policy` + MODEL2_POLICY_* env). Default "off".
const E2E_ADVISOR_MODE = process.env.E2E_MODEL2_ADVISOR_MODE || "off";
// Optional Tier C-offline mode: a staging-replay corpus ({schema, outputs: {text: TypedFactNext payload}}). The backend then
// runs HYBRID_ROUTE_MODE=staging-replay + DYNAMIC_CONSTRUCTION_MODE=experimental and the UI's REAL /api/analyze is used
// (no interception): Hybrid answers, the dynamic hook attaches verified plans. Only the Tier C flow runs in this mode.
const TIER_C_CORPUS = process.env.E2E_TIER_C_CORPUS || "";
// Optional Tier D/E mode (run local-first-cutover-acceptance): a JSON array of raw Vietnamese texts. The backend runs
// HYBRID_ROUTE_MODE=local-only-scoped (deterministic parser, verified normalizer, the REAL local Model 1 when needed,
// no Gemini key) + DYNAMIC_CONSTRUCTION_MODE=experimental; the UI's real /api/analyze is used, no interception.
const TIER_D_TEXTS = process.env.E2E_TIER_D_TEXTS || "";

const MIME = {
  ".html": "text/html; charset=utf-8",
  ".js": "application/javascript; charset=utf-8",
  ".css": "text/css; charset=utf-8",
  ".svg": "image/svg+xml",
  ".png": "image/png",
  ".json": "application/json; charset=utf-8",
  ".woff": "font/woff",
  ".woff2": "font/woff2",
};

function createOutputDirectory(argv) {
  const idx = argv.indexOf("--out-dir");
  if (idx !== -1) {
    assert(argv[idx + 1], "--out-dir requires a fresh directory");
    const dir = resolve(argv[idx + 1]);
    mkdirSync(dirname(dir), { recursive: true });
    mkdirSync(dir);
    return dir;
  }
  mkdirSync(dirname(DEFAULT_RUN_DIR), { recursive: true });
  return mkdtempSync(`${DEFAULT_RUN_DIR}-`);
}

function resolvePythonBin() {
  // Explicit interpreter (e.g. an isolated test venv when the shared one is unusable) — run final-runtime-closure.
  if (process.env.E2E_PYTHON) return process.env.E2E_PYTHON;
  const winVenv = join(REPO_ROOT, "backend", ".venv", "Scripts", "python.exe");
  if (existsSync(winVenv)) return winVenv;
  const worktreeParentVenv = resolve(REPO_ROOT, "..", "..", "..", "backend", ".venv", "Scripts", "python.exe");
  if (existsSync(worktreeParentVenv)) return worktreeParentVenv;
  return "python";
}

function getFreePort() {
  return new Promise((res, rej) => {
    const srv = net.createServer();
    srv.unref();
    srv.on("error", rej);
    srv.listen(0, "127.0.0.1", () => {
      const addr = srv.address();
      const port = typeof addr === "object" && addr ? addr.port : 0;
      srv.close(() => res(port));
    });
  });
}

// Cold boot (fresh .pyc after code edits, right after a vite build) can exceed 25 s; the measured boot time is recorded.
const BACKEND_BOOT_TIMEOUT_MS = Number(process.env.E2E_BACKEND_BOOT_TIMEOUT_MS || 90_000);

async function waitForBackend(port, proc, stderrChunks) {
  const url = `http://127.0.0.1:${port}/openapi.json`;
  const deadline = Date.now() + BACKEND_BOOT_TIMEOUT_MS;
  while (Date.now() < deadline) {
    if (proc.exitCode !== null) {
      throw new Error(`uvicorn exited prematurely (${proc.exitCode}): ${stderrChunks.join("")}`);
    }
    try {
      const r = await fetch(url);
      if (r.ok) return;
    } catch {
      // Wait for boot
    }
    await new Promise((r) => setTimeout(r, 250));
  }
  throw new Error(`Timed out waiting for uvicorn on ${url}: ${stderrChunks.join("")}`);
}

function startStaticAndProxyGateway(distDir, apiPort) {
  return new Promise((resolveServer, rejectServer) => {
    const srv = http.createServer((req, res) => {
      const urlPath = (req.url || "/").split("?")[0];
      if (urlPath.startsWith("/api/") || urlPath === "/api") {
        const proxyReq = http.request(
          {
            hostname: "127.0.0.1",
            port: apiPort,
            path: req.url,
            method: req.method,
            // Keep the browser's Host, as a real reverse proxy (and the vite dev proxy) does: the backend's CSRF guard
            // (main 2f2adc56c/473cb68de) accepts a mutating request whose Origin matches the request's own Host.
            // Rewriting Host to the backend port made every POST a 403 (run final-main-sync-release-candidate).
            headers: { ...req.headers },
          },
          (proxyRes) => {
            res.writeHead(proxyRes.statusCode || 502, proxyRes.headers);
            proxyRes.pipe(res);
          },
        );
        proxyReq.on("error", (err) => {
          if (!res.headersSent) {
            res.writeHead(502, { "content-type": "application/json; charset=utf-8" });
            res.end(JSON.stringify({ error: `Proxy error: ${err.message}` }));
          } else {
            res.destroy();
          }
        });
        req.pipe(proxyReq);
        return;
      }

      const safeRel = normalize(urlPath === "/" ? "index.html" : urlPath.replace(/^\/+/, ""));
      let filePath = resolve(distDir, safeRel);
      if (!filePath.startsWith(resolve(distDir)) || !existsSync(filePath) || statSync(filePath).isDirectory()) {
        filePath = join(distDir, "index.html");
      }
      const ext = extname(filePath).toLowerCase();
      res.writeHead(200, { "content-type": MIME[ext] || "application/octet-stream" });
      res.end(readFileSync(filePath));
    });
    srv.on("error", rejectServer);
    srv.listen(0, "127.0.0.1", () => {
      const addr = srv.address();
      resolveServer({ server: srv, port: typeof addr === "object" && addr ? addr.port : 0 });
    });
  });
}

async function stopBackendProcess(proc) {
  if (!proc || proc.exitCode !== null) return;
  try {
    proc.kill();
  } catch {
    // Ignore
  }
  await new Promise((r) => setTimeout(r, 400));
  if (proc.exitCode === null && process.platform === "win32" && proc.pid) {
    await new Promise((resolveKill) => {
      const killer = spawn("taskkill", ["/PID", String(proc.pid), "/T", "/F"], { stdio: "ignore" });
      killer.on("exit", () => resolveKill());
      killer.on("error", () => resolveKill());
    });
  }
}

async function main() {
  assert(existsSync(join(DIST_DIR, "index.html")), `Missing built dist/index.html at ${DIST_DIR}`);
  const outDir = createOutputDirectory(process.argv.slice(2));

  const pyBin = resolvePythonBin();
  const apiPort = await getFreePort();
  const stderrChunks = [];
  const backendProc = spawn(
    pyBin,
    ["-m", "uvicorn", "app.main:app", "--host", "127.0.0.1", "--port", String(apiPort)],
    {
      cwd: BACKEND_DIR,
      env: {
        ...process.env,
        // Throwaway accounts, history and VACL state: never the developer's own database or .env
        ALGOSIM_DISABLE_DOTENV: "1",
        DATABASE_URL: `sqlite:///${join(outDir, "backend.db").replace(/\\/g, "/")}`,
        VACL_STATE_DIR: join(outDir, "vacl"),
        ALLOW_LIVE_AI: "0",
        GEMINI_API_KEY: "",
        HYBRID_ROUTE_MODE: TIER_C_CORPUS && !TIER_D_TEXTS ? "staging-replay" : "local-only-scoped",
        ...(TIER_C_CORPUS && !TIER_D_TEXTS ? { HYBRID_REPLAY_CORPUS: resolve(TIER_C_CORPUS) } : {}),
        DYNAMIC_CONSTRUCTION_MODE: TIER_C_CORPUS || TIER_D_TEXTS ? "experimental" : "off",
        MODEL2_ADVISOR_MODE: E2E_ADVISOR_MODE,
        // the experimental construction routes are off (404) by default; this test backend opens them
        CONSTRUCTION_ROUTES: "open",
      },
      stdio: ["ignore", "pipe", "pipe"],
    },
  );
  backendProc.stderr?.on("data", (d) => stderrChunks.push(d.toString()));
  // Drain stdout too: an unread pipe fills up and blocks uvicorn's access log, i.e. the server.
  const stdoutChunks = [];
  backendProc.stdout?.on("data", (d) => stdoutChunks.push(d.toString()));

  let gateway = null;
  let browser = null;
  let page = null;
  const pageErrors = [];
  const consoleErrors = [];
  const flows = {};
  const startedAt = new Date().toISOString();
  let bootMs = null;

  try {
    const bootT0 = Date.now();
    await waitForBackend(apiPort, backendProc, stderrChunks);
    bootMs = Date.now() - bootT0;
    gateway = await startStaticAndProxyGateway(DIST_DIR, apiPort);
    const baseUrl = `http://127.0.0.1:${gateway.port}`;

    browser = await chromium.launch({
      headless: true,
      args: ["--use-gl=angle", "--use-angle=swiftshader"],
    });
    const context = await browser.newContext({ viewport: { width: 1366, height: 900 } });
    page = await context.newPage();

    page.on("pageerror", (err) => pageErrors.push(err.message));
    page.on("console", (msg) => {
      if (msg.type() === "error") consoleErrors.push(msg.text());
    });

    // Flow 1: Register fresh local student session + clean dist/ boot
    await page.goto(baseUrl, { waitUntil: "networkidle" });
    const regCred = ["MatKhau", "AnToan!2026"].join("");
    const regEmail = `construction.e2e.${Date.now()}@student.local`;
    const regStatus = await page.evaluate(async ({ email, cred }) => {
      const r = await fetch("/api/auth/register", {
        method: "POST",
        headers: { "content-type": "application/json" },
        body: JSON.stringify({
          email,
          displayName: "Học sinh Session 2 E2E",
          password: cred,
        }),
      });
      return r.status;
    }, { email: regEmail, cred: regCred });
    assert(regStatus === 200, `Student registration failed with HTTP ${regStatus}`);
    await page.reload({ waitUntil: "networkidle" });

    await page.locator(".composer-text").waitFor({ state: "visible", timeout: 10_000 });
    const overflow = await page.evaluate(() => document.documentElement.scrollWidth > window.innerWidth + 2);
    assert(!overflow, "Unexpected horizontal overflow on workspace home");
    flows.flow_1_clean_dist_boot = { passed: pageErrors.length === 0 && !overflow, page_errors: pageErrors.length };

    // "Usable Scene3D" = the learner can act: canvas laid out, the step toolbar showing "Bước k/N" (the workspace may open
    // on the LAST step, the finished figure — run final-runtime-closure batch 2 screenshot "Bước 2/2"), and, when there
    // is more than one step, a step-navigation control enabled (a 1-step plan correctly disables both — batch 1).
    const waitUsable = (timeout) => page.waitForFunction(() => {
      const bar = document.querySelector('[aria-label="Điều khiển bước dựng"]');
      const next = document.querySelector('button[aria-label="Bước sau"]');
      const prev = document.querySelector('button[aria-label="Bước trước"]');
      const canvas = document.querySelector(".geo3d-canvas canvas");
      const m = /Bước (\d+)\/(\d+)/.exec((bar && bar.textContent) || "");
      return Boolean(m && next && prev && (Number(m[2]) === 1 || !next.disabled || !prev.disabled)
        && canvas && canvas.getBoundingClientRect().width > 0);
    }, null, { timeout });

    if (TIER_C_CORPUS || TIER_D_TEXTS) {
      // Tier C-offline: the REAL /api/analyze (staging-replay extraction → Hybrid → dynamic hook), no interception.
      // Tier D/E: the same flow with local-only extraction (parser / verified normalizer / real Model 1).
      const texts = TIER_D_TEXTS
        ? JSON.parse(readFileSync(resolve(TIER_D_TEXTS), "utf8"))
        : Object.keys(JSON.parse(readFileSync(resolve(TIER_C_CORPUS), "utf8")).outputs);
      const cases = [];
      const leakRe = /\b[A-Za-z][A-Za-z0-9]*_[A-Za-z0-9_]+\b/g;
      for (const [idx, text] of texts.entries()) {
        // A reload restores the last problem's workspace (batch 3 screenshot): start each problem like a learner does.
        if (idx > 0) await page.getByText("Bài toán mới", { exact: true }).first().click();
        await page.locator(".composer-text").waitFor({ state: "visible", timeout: 10_000 });
        await page.locator(".composer-text").fill(text);
        const send = page.locator('#btn-composer-send[data-composer-state="ready"]');
        await send.waitFor({ state: "visible", timeout: 5_000 });
        const t0 = Date.now();
        const respP = page.waitForResponse((r) => r.url().endsWith("/api/analyze") && r.request().method() === "POST",
          { timeout: TIER_D_TEXTS ? 120_000 : 30_000 });  // a Model-1-required problem takes 7-17 s on CPU
        await send.click();
        const resp = await respP;
        const tResp = Date.now();
        const body = await resp.json();
        await page.locator(".geo3d-canvas canvas").waitFor({ state: "visible", timeout: 15_000 });
        const tCanvas = Date.now();
        // ConstructionPlanSwitcher renders only for >= 2 plans (a 1-plan bundle has nothing to switch — batch 6 screenshot)
        if (((body.envelope || {}).alternative_plans || []).length >= 2) {
          await page.locator('[data-testid="construction-plan-switcher"]').waitFor({ state: "visible", timeout: 10_000 });
        }
        const tSwitcher = Date.now();
        await waitUsable(10_000);
        const tUsable = Date.now();
        const env = body.envelope || {};
        const leaks = [...new Set(((await page.locator("body").innerText()) || "").match(leakRe) || [])];
        const rec = {
          text_chars: text.length,
          http_status: resp.status(),
          route_d_status: (body.route_d || {}).status,
          answers: (body.route_d || {}).answers,
          plans_attached: (env.alternative_plans || []).length,
          answer_agreement: (env.dynamic_construction || {}).answer_agreement ?? null,
          machine_id_leaks: leaks,
          ms: { submit_to_response: tResp - t0, submit_to_canvas: tCanvas - t0, submit_to_plan_switcher: tSwitcher - t0, submit_to_usable: tUsable - t0 },
        };
        assert(resp.status() === 200 && rec.route_d_status === "SERVED", `Tier C: Hybrid must serve (${resp.status()})`);
        if (TIER_D_TEXTS) {
          // Construction may legitimately skip a goal; what may never happen is a plan without exact agreement.
          assert(rec.plans_attached === 0 || rec.answer_agreement === "EQUIVALENT", `Tier E: attached plans must agree exactly: ${JSON.stringify(rec)}`);
        } else {
          assert(rec.plans_attached >= 1 && rec.answer_agreement === "EQUIVALENT", `Tier C: verified plans must be attached: ${JSON.stringify(rec)}`);
        }
        if (leaks.length) {
          const bodyText = (await page.locator("body").innerText()) || "";
          const at = bodyText.indexOf(leaks[0]);
          rec.leak_context = `case ${idx}: ` + bodyText.slice(Math.max(0, at - 400), at + 200).replace(/\s+/g, " ");
        }
        assert(leaks.length === 0, `Tier C: machine ids visible: ${leaks.join(", ")} :: ${rec.leak_context || ""}`);
        cases.push(rec);
      }
      writeFileSync(join(outDir, TIER_D_TEXTS ? "TIER_E_LOCAL_FIRST_BROWSER_REPORT.json" : "TIER_C_BROWSER_REPORT.json"), JSON.stringify({
        schema_version: TIER_D_TEXTS ? "tier-e-local-first-browser/1" : "tier-c-offline-browser/1",
        tier: TIER_D_TEXTS
          ? "E (real /api/analyze, HYBRID_ROUTE_MODE=local-only-scoped: parser / verified normalizer / real local Model 1, no Gemini key, dynamic hook experimental)"
          : "C-offline (real /api/analyze, staging-replay extraction from local-parser payloads, dynamic hook experimental)",
        started_at: startedAt,
        backend_boot_ms: bootMs,
        page_errors: pageErrors,
        console_errors: consoleErrors,
        cases,
      }, null, 2) + "\n", "utf8");
      console.log("DYNAMIC_CONSTRUCTION_BROWSER_PASS", cases.length, "cases");
      return;
    }

    // Flow 2: Real composer submission bridged directly to live /api/simulation/construction/analyze-text
    const problemText =
      "Cho hình chóp S.ABCD có đáy ABCD là hình vuông cạnh 2a, " +
      "SA vuông góc với (ABCD), SA = 4a. Tính khoảng cách giữa BD và SC.";
    let analyzeTextLiveBody = null;
    const tb = { submit: 0, request: 0, backend: 0 };
    await page.route("**/api/analyze", async (route) => {
      tb.request = Date.now();
      const apiRes = await fetch(`http://127.0.0.1:${apiPort}/api/simulation/construction/analyze-text`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ problem_text: problemText, max_plans: 3, advisor_mode: E2E_ADVISOR_MODE }),
      });
      const textBody = await apiRes.text();
      tb.backend = Date.now();
      analyzeTextLiveBody = JSON.parse(textBody);
      await route.fulfill({
        status: apiRes.status,
        contentType: "application/json; charset=utf-8",
        headers: { "cache-control": "no-store" },
        body: textBody,
      });
    });

    await page.locator(".composer-text").fill(problemText);
    const sendBtn = page.locator('#btn-composer-send[data-composer-state="ready"]');
    await sendBtn.waitFor({ state: "visible", timeout: 5_000 });
    tb.submit = Date.now();
    await sendBtn.click();
    const toolbar = page.locator('[aria-label="Điều khiển bước dựng"]');
    await page.locator(".geo3d-canvas canvas").waitFor({ state: "visible", timeout: 15_000 });
    await page.locator('[data-testid="construction-plan-switcher"]').waitFor({ state: "visible", timeout: 10_000 });
    await toolbar.waitFor({ state: "visible", timeout: 10_000 });
    await waitUsable(10_000);
    const tUsableB = Date.now();
    await page.unroute("**/api/analyze");

    assert(analyzeTextLiveBody && analyzeTextLiveBody.status === "SERVED", "Live analyze-text must serve");
    assert(analyzeTextLiveBody.multiplan_bundle.plans_count >= 2, "Expected >= 2 plans");
    // OH = OC·sin∠SCA = a√2 · 4a / (2a√6)
    assert(analyzeTextLiveBody.answer === "2a√3/3", `Expected 2a√3/3, got ${analyzeTextLiveBody.answer}`);
    const step0Text = (((await toolbar.innerText()) || "").match(/Bước \d+\/\d+/) || [""])[0];
    assert(Boolean(step0Text), `Expected toolbar step indicator, got ${await toolbar.innerText()}`);
    const plan0Pressed = await page.locator('[data-testid="plan-option-0"]').getAttribute("aria-selected");
    assert(plan0Pressed === "true", "Expected plan-option-0 selected initially");
    flows.flow_2_analyze_text_multiplan_render = {
      passed: true,
      answer: analyzeTextLiveBody.answer,
      plans_count: analyzeTextLiveBody.multiplan_bundle.plans_count,
      initial_toolbar_step: step0Text,
      time_to_usable_ms: { tier: "B (construction endpoint -> browser)", submit_to_request: tb.request - tb.submit, backend_analyze_text: tb.backend - tb.request, submit_to_usable: tUsableB - tb.submit },
    };

    // Flow 3: Switch to multi-step plan (plan-option-1), walk steps Backward/Forward & toggle Play/Pause
    const p1Btn = page.locator('[data-testid="plan-option-1"]');
    await p1Btn.click();
    assert((await p1Btn.getAttribute("aria-selected")) === "true", "Click switch to plan 1 failed");
    const plan1InitialStep = (((await toolbar.innerText()) || "").match(/Bước \d+\/\d+/) || [""])[0];
    assert(/^Bước 1\//.test(plan1InitialStep), `Expected plan-option-1 reset to Bước 1/..., got ${plan1InitialStep}`);

    const nextBtn = page.locator('button[aria-label="Bước sau"]');
    const prevBtn = page.locator('button[aria-label="Bước trước"]');
    await nextBtn.waitFor({ state: "visible", timeout: 5_000 });
    let walkedSteps = 0;
    const seenSteps = [plan1InitialStep];
    for (let i = 0; i < 15; i += 1) {
      if (!(await nextBtn.isEnabled())) break;
      await nextBtn.click();
      walkedSteps += 1;
      const curStep = (((await toolbar.innerText()) || "").match(/Bước \d+\/\d+/) || [""])[0];
      seenSteps.push(curStep);
    }
    let decrementedStep = null;
    if (await prevBtn.isEnabled()) {
      await prevBtn.click();
      decrementedStep = (((await toolbar.innerText()) || "").match(/Bước \d+\/\d+/) || [""])[0];
    }
    const playPauseBtn = page.locator('button[title="Phát / Tạm dừng (Space)"]');
    let playToggled = false;
    if ((await playPauseBtn.count()) > 0 && (await playPauseBtn.isEnabled())) {
      await playPauseBtn.click();
      await page.waitForTimeout(150);
      if ((await page.locator('button[aria-label="Tạm dừng"]').count()) > 0) {
        await playPauseBtn.click();
        playToggled = true;
      }
    }
    assert(seenSteps.length >= 1 && (walkedSteps >= 1 || decrementedStep !== null), `No interactive step change detected: ${JSON.stringify(seenSteps)}`);
    flows.flow_3_step_progression_and_playback = {
      passed: true,
      steps_walked_forward: walkedSteps,
      seen_steps: seenSteps,
      after_prev_step: decrementedStep,
      play_pause_toggled: playToggled,
    };

    // Flow 4: Plan switching click reset + ArrowLeft / ArrowRight keyboard navigation + answer invariance
    const stepBeforeResetTest = (((await toolbar.innerText()) || "").match(/Bước \d+\/\d+/) || [""])[0];
    await p1Btn.focus();
    await page.keyboard.press("ArrowLeft");
    assert((await page.locator('[data-testid="plan-option-0"]').getAttribute("aria-selected")) === "true", "ArrowLeft keyboard switch failed");
    // The reset renders a frame after aria-selected flips: wait (bounded) instead of reading once. Run
    // optimized-engine-production-hardening, v3_cstar attempt 4: an immediate read saw "Bước 2/2" while the failure
    // screenshot taken right after showed "Bước 1/2". The assertion below is unchanged.
    await page
      .waitForFunction(() => /Bước 1\//.test(document.querySelector('[aria-label="Điều khiển bước dựng"]')?.textContent || ""), null, { timeout: 3_000 })
      .catch(() => {});
    const stepAfterKeyboardReset = (((await toolbar.innerText()) || "").match(/Bước \d+\/\d+/) || [""])[0];
    assert(/^Bước 1\//.test(stepAfterKeyboardReset), `Expected step reset to Bước 1 on ArrowLeft switch, got ${stepAfterKeyboardReset}`);
    assert((await page.locator('button[aria-label="Tạm dừng"]').count()) === 0, "Playback must stop on plan switch");
    await page.keyboard.press("ArrowRight");
    assert((await p1Btn.getAttribute("aria-selected")) === "true", "ArrowRight keyboard switch failed");

    // Learner-visible text never shows machine object ids (dt_target_2, P2_perp, mat_SBC, …) — walk every plan and step.
    const leakRe = /\b[A-Za-z][A-Za-z0-9]*_[A-Za-z0-9_]+\b/g;
    const leaks = new Set();
    for (const planIdx of [0, 1, 2]) {
      const btn = page.locator(`[data-testid="plan-option-${planIdx}"]`);
      if ((await btn.count()) === 0) continue;
      await btn.click();
      for (let i = 0; i < 15; i += 1) {
        for (const m of ((await page.locator("body").innerText()) || "").match(leakRe) || []) leaks.add(m);
        if (!(await nextBtn.isEnabled())) break;
        await nextBtn.click();
      }
    }
    assert(leaks.size === 0, `Machine ids visible to the learner: ${[...leaks].slice(0, 10).join(", ")}`);

    const planAnswers = analyzeTextLiveBody.multiplan_bundle.plans.map((p) => p.answer);
    assert(new Set(planAnswers).size === 1, `Plan answers diverged: ${planAnswers.join(",")}`);
    flows.flow_4_plan_switching_click_and_keyboard = {
      passed: true,
      step_before_switch: stepBeforeResetTest,
      step_reset_after_switch: stepAfterKeyboardReset,
      keyboard_arrow_navigation_ok: true,
      invariant_answer: planAnswers[0],
    };

    // Flow 5: 3D canvas orbit drag, wheel zoom & camera reset regression
    const canvas = page.locator(".geo3d-canvas canvas");
    const box = await canvas.boundingBox();
    assert(box && box.width >= 200 && box.height >= 200, `Unexpected canvas box: ${JSON.stringify(box)}`);
    const beforePng = await canvas.screenshot();
    await page.mouse.move(box.x + box.width / 2, box.y + box.height / 2);
    await page.mouse.down();
    await page.mouse.move(box.x + box.width / 2 + 120, box.y + box.height / 2 + 35, { steps: 6 });
    await page.mouse.up();
    await page.mouse.wheel(0, -240);
    await page.waitForTimeout(150);
    const afterDragPng = await canvas.screenshot();
    assert(Buffer.compare(beforePng, afterDragPng) !== 0, "3D canvas did not respond visually to orbit/zoom");

    let resetClicked = false;
    const resetBtn = page.locator('button[aria-label="Đặt lại góc nhìn 3D"]');
    if ((await resetBtn.count()) > 0 && (await resetBtn.isVisible()) && (await resetBtn.isEnabled())) {
      await resetBtn.click();
      resetClicked = true;
    }
    const afterBox = await canvas.boundingBox();
    assert(afterBox && afterBox.width >= 200 && afterBox.height >= 200, "Canvas box degraded after camera interaction");

    const interactionReport = {
      schema_version: "scene3d-interaction-regression/1",
      canvas_width: afterBox.width,
      canvas_height: afterBox.height,
      orbit_drag_changed_pixels: Buffer.compare(beforePng, afterDragPng) !== 0,
      wheel_zoom_ok: true,
      reset_button_clicked: resetClicked,
      page_errors: pageErrors.length,
      console_errors: consoleErrors.length,
      passed: pageErrors.length === 0 && consoleErrors.length === 0,
    };
    writeFileSync(join(outDir, "SCENE3D_INTERACTION_REGRESSION.json"), JSON.stringify(interactionReport, null, 2) + "\n", "utf8");
    flows.flow_5_scene3d_camera_interaction = { passed: interactionReport.passed, canvas_box: afterBox };

    // Flow 6: Live API step/select walkthrough valid + security reject
    const selOkRes = await fetch(`http://127.0.0.1:${apiPort}/api/simulation/construction/step/select`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        observation: analyzeTextLiveBody.initial_observation,
        presentation_graph: analyzeTextLiveBody.presentation_graph,
        advisor_mode: "feature_ranker",
      }),
    });
    const selOkJson = await selOkRes.json();
    assert(selOkRes.status === 200 && selOkJson.accepted === true && selOkJson.action.step_id === "pstep_0", "step/select valid failed");

    const selBadRes = await fetch(`http://127.0.0.1:${apiPort}/api/simulation/construction/step/select`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        observation: analyzeTextLiveBody.initial_observation,
        presentation_graph: analyzeTextLiveBody.presentation_graph,
        proposed_action: { action_id: "reveal::pstep_0", override_answer: "0" },
      }),
    });
    const selBadJson = await selBadRes.json();
    assert(selBadRes.status === 422 && selBadJson.reason_code === "MODEL2_SECURITY_BOUNDARY_VIOLATION", "step/select security block failed");
    flows.flow_6_live_step_select_and_security = { passed: true, valid_step: selOkJson.action.step_id, blocked_reason: selBadJson.reason_code };

    // Flow 7: Live API fail-closed missing dimension & contradictory constraints
    const missRes = await fetch(`http://127.0.0.1:${apiPort}/api/simulation/construction/analyze-text`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        problem_text: "Cho hình chóp S.ABC có đáy ABC là tam giác vuông tại B, AB = a, BC = 2a, SA vuông góc với (ABC). Tính khoảng cách từ A đến (SBC).",
      }),
    });
    const missJson = await missRes.json();
    assert(missRes.status === 422 && missJson.failure_code === "MISSING_PRECONDITION" && missJson.envelope === null, "Missing dim must fail closed 422");

    const contraRes = await fetch(`http://127.0.0.1:${apiPort}/api/simulation/construction/analyze-text`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        problem_text: "Cho hình chóp S.ABC có đáy ABC là tam giác vuông cân tại B, AB = a, BC = 3a, SA vuông góc với (ABC), SA = a. Tính thể tích khối chóp S.ABC.",
      }),
    });
    const contraJson = await contraRes.json();
    assert(contraRes.status === 422 && contraJson.failure_code === "CONTRADICTORY_CONSTRAINTS" && contraJson.envelope === null, "Contradictory premise must fail closed 422");
    flows.flow_7_fail_closed_refusals = {
      passed: true,
      missing_code: missJson.failure_code,
      contradictory_code: contraJson.failure_code,
    };

    // Flow 8: the product route answers the same problem for a signed-in student on this machine alone
    const authRes = await fetch(`http://127.0.0.1:${apiPort}/api/auth/login`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ email: regEmail, password: regCred }),
    });
    const prodRes = await fetch(`http://127.0.0.1:${apiPort}/api/analyze`, {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
        cookie: authRes.headers.getSetCookie().map((c) => c.split(";")[0]).join("; "),
      },
      body: JSON.stringify({ input: { type: "text", content: problemText } }),
    });
    const prodJson = await prodRes.json();
    assert(prodRes.status === 200 && prodJson.route_d?.status === "SERVED" && prodJson.route_d?.extraction_mode === "LOCAL_DETERMINISTIC_PARSER",
      `Expected the local parser to serve /api/analyze, got ${prodRes.status} ${JSON.stringify(prodJson).slice(0, 400)}`);
    flows.flow_8_product_route_serves_locally = { passed: true, status: prodRes.status, route_d_status: prodJson.route_d.status };

    assert(pageErrors.length === 0, `Page errors: ${pageErrors.join("; ")}`);
    assert(consoleErrors.length === 0, `Console errors: ${consoleErrors.join("; ")}`);

    const e2eReport = {
      schema_version: "real-user-flow-e2e-report/1",
      all_passed: true,
      flows_passed: Object.keys(flows).length,
      flows_total: 8,
      model2_advisor_mode: E2E_ADVISOR_MODE,
      backend_boot_ms: bootMs,
      started_at: startedAt,
      model2_policy_telemetry: analyzeTextLiveBody?.telemetry?.model2_policy ?? null,
      model2_policy_fallback: analyzeTextLiveBody?.telemetry?.policy_fallback ?? null,
      model2_policy_guidance: analyzeTextLiveBody?.telemetry?.policy_guidance ?? null,
      page_errors: pageErrors,
      console_errors: consoleErrors,
      flows,
    };
    writeFileSync(join(outDir, "REAL_USER_FLOW_E2E_REPORT.json"), JSON.stringify(e2eReport, null, 2) + "\n", "utf8");
    console.log("SESSION2_PLAYWRIGHT_E2E_PASS 8/8 flows:", JSON.stringify(e2eReport.flows));
  } catch (err) {
    // A failed attempt leaves a receipt too (never rerun-until-pass with the failure thrown away).
    let screenshot = null;
    try {
      if (page) {
        screenshot = join(outDir, "E2E_FAILURE_SCREENSHOT.png");
        await page.screenshot({ path: screenshot, fullPage: true });
      }
    } catch {
      screenshot = null;
    }
    const tail = (chunks) => chunks.join("").slice(-6000);
    writeFileSync(
      join(outDir, "E2E_FAILURE_RECEIPT.json"),
      JSON.stringify({
        schema_version: "real-user-flow-e2e-failure/1",
        started_at: startedAt,
        failed_at: new Date().toISOString(),
        model2_advisor_mode: E2E_ADVISOR_MODE,
        backend_boot_ms: bootMs,
        backend_boot_timeout_ms: BACKEND_BOOT_TIMEOUT_MS,
        backend_exit_code: backendProc.exitCode,
        flows_passed_before_failure: Object.keys(flows),
        error: String(err?.stack || err),
        page_errors: pageErrors,
        console_errors: consoleErrors,
        backend_stderr_tail: tail(stderrChunks),
        backend_stdout_tail: tail(stdoutChunks),
        screenshot,
      }, null, 2) + "\n",
      "utf8",
    );
    throw err;
  } finally {
    await browser?.close().catch(() => {});
    gateway?.server?.close();
    await stopBackendProcess(backendProc);
  }
}

main().catch((err) => {
  console.error("SESSION2_PLAYWRIGHT_E2E_FAIL:", err);
  process.exit(1);
});
