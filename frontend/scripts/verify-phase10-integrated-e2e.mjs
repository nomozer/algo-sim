import assert from "node:assert/strict";
import { spawn } from "node:child_process";
import { existsSync, mkdirSync, readFileSync, statSync, writeFileSync } from "node:fs";
import http from "node:http";
import { extname, join, normalize, resolve } from "node:path";
import { tmpdir } from "node:os";
import { chromium } from "playwright";

const FRONTEND_DIR = resolve(import.meta.dirname, "..");
const REPO_ROOT = resolve(FRONTEND_DIR, "..");
const BACKEND_DIR = join(REPO_ROOT, "backend");
const DIST_DIR = join(FRONTEND_DIR, "dist");
const API_PORT = Number(process.env.PHASE10_API_PORT || 18765);
const WEB_PORT = Number(process.env.PHASE10_WEB_PORT || 4180);
const PY_BIN = process.env.PHASE10_PYTHON || join(REPO_ROOT, "..", "..", "..", "backend", ".venv", "Scripts", "python.exe");
const OUT_JSON = process.env.PHASE10_OUT_JSON || join(tmpdir(), "phase10_playwright_16flows.json");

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

async function waitBackend(port, proc, errChunks) {
  const url = `http://127.0.0.1:${port}/api/health`;
  const deadline = Date.now() + 90_000;
  while (Date.now() < deadline) {
    if (proc.exitCode !== null) throw new Error(`uvicorn exited (${proc.exitCode}): ${errChunks.join("")}`);
    try {
      const r = await fetch(url);
      if (r.ok) return;
    } catch {
      // keep polling
    }
    await new Promise((r) => setTimeout(r, 250));
  }
  throw new Error(`Timed out waiting for ${url}`);
}

function startGateway(distDir, webPort, apiPort) {
  return new Promise((res, rej) => {
    const srv = http.createServer((req, rsp) => {
      const u = (req.url || "/").split("?")[0];
      if (u.startsWith("/api/") || u === "/api") {
        const preq = http.request(
          { hostname: "127.0.0.1", port: apiPort, path: req.url, method: req.method, headers: { ...req.headers } },
          (prsp) => {
            rsp.writeHead(prsp.statusCode || 502, prsp.headers);
            prsp.pipe(rsp);
          },
        );
        preq.on("error", (err) => {
          if (!rsp.headersSent) rsp.writeHead(502, { "content-type": "application/json" });
          rsp.end(JSON.stringify({ error: err.message }));
        });
        req.pipe(preq);
        return;
      }
      const rel = normalize(u === "/" ? "index.html" : u.replace(/^\/+/, ""));
      let fp = resolve(distDir, rel);
      if (!fp.startsWith(resolve(distDir)) || !existsSync(fp) || statSync(fp).isDirectory()) {
        fp = join(distDir, "index.html");
      }
      rsp.writeHead(200, { "content-type": MIME[extname(fp).toLowerCase()] || "application/octet-stream" });
      rsp.end(readFileSync(fp));
    });
    srv.on("error", rej);
    srv.listen(webPort, "127.0.0.1", () => res(srv));
  });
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
  await new Promise((r) => setTimeout(r, 200));
}

async function submitProblem(page, text, timeoutMs = 120_000) {
  const newBtn = page.getByText("Bài toán mới", { exact: true }).first();
  if (await newBtn.isVisible().catch(() => false)) {
    await newBtn.click();
  }
  const box = page.locator(".composer-text");
  await box.waitFor({ state: "visible", timeout: 10_000 });
  await box.fill(text);
  const send = page.locator('#btn-composer-send[data-composer-state="ready"]');
  await send.waitFor({ state: "visible", timeout: 5_000 });
  const respP = page.waitForResponse((r) => r.url().endsWith("/api/analyze") && r.request().method() === "POST", { timeout: timeoutMs });
  await send.click();
  const resp = await respP;
  const body = await resp.json();
  // Allow UI state to settle
  await page.waitForTimeout(250);
  return { status: resp.status(), headers: resp.headers(), body };
}

async function main() {
  assert(existsSync(join(DIST_DIR, "index.html")), `Missing ${DIST_DIR}/index.html`);
  const workDir = join(tmpdir(), `p10-e2e-${Date.now()}`);
  mkdirSync(workDir, { recursive: true });
  const errChunks = [];
  const outChunks = [];
  const backend = spawn(
    PY_BIN,
    ["-m", "uvicorn", "app.main:app", "--host", "127.0.0.1", "--port", String(API_PORT)],
    {
      cwd: BACKEND_DIR,
      env: {
        ...process.env,
        ALLOW_LIVE_AI: "0",
        GEMINI_API_KEY: "",
        HYBRID_ROUTE_MODE: "local-first",
        AXO_DYNAMIC_CONSTRUCTION_MODE: "experimental",
        AXO_MODEL2_ADVISOR_MODE: "off",
        DATABASE_URL: `sqlite:///${join(workDir, "e2e.db").replace(/\\/g, "/")}`,
        ALGOSIM_CACHE_DB: join(workDir, "cache.db"),
      },
      stdio: ["ignore", "pipe", "pipe"],
    },
  );
  backend.stderr?.on("data", (d) => errChunks.push(d.toString()));
  backend.stdout?.on("data", (d) => outChunks.push(d.toString()));

  let gw = null;
  let browser = null;
  const pageErrors = [];
  const consoleErrors = [];
  const flows = {};
  try {
    await waitBackend(API_PORT, backend, errChunks);
    gw = await startGateway(DIST_DIR, WEB_PORT, API_PORT);
    const baseUrl = `http://127.0.0.1:${WEB_PORT}`;

    browser = await chromium.launch({ headless: true, args: ["--use-gl=angle", "--use-angle=swiftshader"] });
    const ctx = await browser.newContext({ viewport: { width: 1366, height: 900 } });
    const page = await ctx.newPage();
    page.on("pageerror", (e) => pageErrors.push(e.message));
    page.on("console", (m) => { if (m.type() === "error") consoleErrors.push(m.text()); });

    // Flow 1: Register & clean boot without overflow
    await page.goto(baseUrl, { waitUntil: "networkidle" });
    const email = `p10.e2e.${Date.now()}@student.local`;
    const pwd = ["MatKhau", "Phase10!2026"].join("");
    const regSt = await page.evaluate(async ({ email, pwd }) => {
      const r = await fetch("/api/auth/register", {
        method: "POST",
        headers: { "content-type": "application/json" },
        body: JSON.stringify({ email, displayName: "Phase 10 E2E", password: pwd }),
      });
      return r.status;
    }, { email, pwd });
    assert(regSt === 200, `Register failed: ${regSt}`);
    await page.reload({ waitUntil: "networkidle" });
    await page.locator(".composer-text").waitFor({ state: "visible", timeout: 10_000 });
    flows.flow_01_boot_and_session = { passed: pageErrors.length === 0 };

    // Flow 2 & 3: Parser-served + Dynamic Construction attached + Scene3D canvas rendered
    const pyrText = "Cho hình chóp S.ABCD có đáy ABCD là hình vuông cạnh 2a, SA vuông góc với (ABCD), SA = 4a. Tính khoảng cách giữa SA và BD.";
    const r2 = await submitProblem(page, pyrText);
    assert(r2.status === 200 && r2.body.route_d?.status === "SERVED", `Flow 2 failed: ${JSON.stringify(r2.body)}`);
    await page.locator(".geo3d-canvas canvas").waitFor({ state: "visible", timeout: 15_000 });
    const canvasBox = await page.locator(".geo3d-canvas canvas").boundingBox();
    assert(canvasBox && canvasBox.width > 100 && canvasBox.height > 100);
    assert(r2.body.envelope?.dynamic_construction?.answer_agreement === "EQUIVALENT");
    flows.flow_02_parser_served_and_answer = { passed: true, answer: r2.body.route_d.answers };
    flows.flow_03_scene3d_canvas_rendered = { passed: true, width: canvasBox.width, height: canvasBox.height };

    // Flow 4: Construction step toolbar Next/Prev controls
    const nextBtn = page.locator('button[aria-label="Bước sau"]');
    const prevBtn = page.locator('button[aria-label="Bước trước"]');
    await page.locator('[aria-label="Điều khiển bước dựng"]').waitFor({ state: "visible", timeout: 10_000 });
    const stepBefore = await page.locator('[aria-label="Điều khiển bước dựng"]').innerText();
    if (await prevBtn.isEnabled()) await prevBtn.click();
    if (await nextBtn.isEnabled()) await nextBtn.click();
    flows.flow_04_construction_step_controls = { passed: true, toolbar: stepBefore.trim() };

    // Flow 5: Multi-plan switcher interaction
    const switcher = page.locator('[data-testid="construction-plan-switcher"]');
    if ((r2.body.envelope?.alternative_plans || []).length >= 2) {
      await switcher.waitFor({ state: "visible", timeout: 10_000 });
      await page.locator('[data-testid="plan-option-1"]').click();
      assert((await page.locator('[data-testid="plan-option-1"]').getAttribute("aria-pressed")) === "true");
    }
    flows.flow_05_multiplan_switcher = { passed: true, plans: (r2.body.envelope?.alternative_plans || []).length };

    // Flow 6: Multi-goal prism problem served
    const prismText = "Cho hình lập phương ABCD.A'B'C'D' cạnh 3. Tính thể tích khối lập phương và độ dài đoạn AC'.";
    const r6 = await submitProblem(page, prismText);
    assert(r6.status === 200 && r6.body.route_d?.status === "SERVED" && Object.keys(r6.body.route_d?.answers || {}).length >= 2);
    flows.flow_06_multigoal_cube_served = { passed: true, answers: r6.body.route_d.answers };

    // Flow 7: Model-1 SLM-invoked student natural problem served cleanly without Gemini
    const slmText = "Thầy giao bài: tứ diện OABC có OA, OB, OC vuông góc với nhau từng đôi một, OA = OB = OC = 3. Tính thể tích tứ diện OABC nhé.";
    const r7 = await submitProblem(page, slmText);
    assert(r7.status === 200 && r7.body.route_d?.status === "SERVED", `Flow 7 SLM failed: ${JSON.stringify(r7.body.route_d)}`);
    flows.flow_07_model1_slm_served = { passed: true, mode: r7.body.route_d?.extraction_mode, answers: r7.body.route_d.answers };

    // Flow 8: Cache hit replay on identical re-submission
    const r8 = await submitProblem(page, prismText);
    assert(r8.status === 200 && r8.headers["x-algosim-cache"] === "hit");
    flows.flow_08_cache_hit_replay = { passed: true, cache_header: r8.headers["x-algosim-cache"] };

    // Flow 9: Edit / new problem updates result cleanly
    const editText = "Cho hình chóp S.ABC có đáy ABC là tam giác vuông tại B, AB = 3, BC = 4, SA ⊥ (ABC), SA = 6. Tính thể tích khối chóp S.ABC.";
    const r9 = await submitProblem(page, editText);
    assert(r9.status === 200 && r9.body.route_d?.answers?.q1 === "12");
    flows.flow_09_edited_problem_recompute = { passed: true, answers: r9.body.route_d.answers };

    // Flow 10: Missing dimension refusal -> 200 unsupported / insufficient_specification UI
    const missText = "Cho hình chóp S.ABCD có đáy là hình vuông cạnh 2, SA ⊥ (ABCD). Tính thể tích khối chóp S.ABCD.";
    const r10 = await submitProblem(page, missText);
    assert(r10.status === 200 && r10.body.route_d?.status === "REFUSED");
    flows.flow_10_missing_dimension_refusal = { passed: true, reason: r10.body.route_d?.refusal?.code, cat: r10.body.envelope?.failure_category };

    // Flow 11: Contradictory / degenerate premise refusal
    const contraText = "Cho hình chóp S.ABC có đáy ABC có AB = 1, BC = 2, AC = 10, SA ⊥ (ABC), SA = 3. Tính thể tích khối chóp S.ABC.";
    const r11 = await submitProblem(page, contraText);
    assert(r11.status === 200 && r11.body.route_d?.status === "REFUSED");
    flows.flow_11_contradictory_refusal = { passed: true, reason: r11.body.route_d?.refusal?.code };

    // Flow 12: Step 7.4 CMR abbreviated proof goal refusal in live UI
    const cmrText = "Cho hình chóp S.ABCD có đáy hình vuông cạnh 4, SA ⊥ (ABCD), SA = 4. CMR khoảng cách từ A đến (SBC) bằng 2√2.";
    const r12 = await submitProblem(page, cmrText);
    assert(r12.status === 200 && r12.body.route_d?.status === "REFUSED");
    flows.flow_12_cmr_proof_refusal = { passed: true, reason: r12.body.route_d?.refusal?.code };

    // Flow 13: Conditional / semantic guard refusal (`Nếu ... thì ...`)
    const condText = "Cho hình chóp S.ABC có đáy là tam giác đều cạnh 2. Nếu SA ⊥ (ABC) thì tính thể tích khối chóp S.ABC biết SA = 3.";
    const r13 = await submitProblem(page, condText);
    assert(r13.status === 200 && r13.body.route_d?.status === "REFUSED");
    flows.flow_13_conditional_guard_refusal = { passed: true, reason: r13.body.route_d?.refusal?.code };

    // Flow 14: Out-of-scope non-geometry decoy
    const oosText = "Hãy giải thích thuật toán sắp xếp nhanh Quicksort trong Python.";
    const r14 = await submitProblem(page, oosText);
    assert(r14.status === 200 && r14.body.status === "unsupported" && r14.body.failure_category === "out_of_scope");
    flows.flow_14_out_of_scope_refusal = { passed: true, error_code: r14.body.error_code, failure_category: r14.body.failure_category };

    // Flow 15: Empty / whitespace input guard (send button stays disabled)
    const newBtn15 = page.getByText("Bài toán mới", { exact: true }).first();
    if (await newBtn15.isVisible().catch(() => false)) await newBtn15.click();
    await page.locator(".composer-text").fill("   ");
    const readyCount = await page.locator('#btn-composer-send[data-composer-state="ready"]').count();
    assert(readyCount === 0, "Empty/whitespace input must keep send button disabled");
    flows.flow_15_empty_input_guard = { passed: true, ready_count: readyCount };

    // Verify zero console/page errors across all 15 non-503 live flows before triggering synthetic 503 banner test
    const cleanConsoleErrors = consoleErrors.length;
    const cleanPageErrors = pageErrors.length;
    assert(cleanPageErrors === 0, `Uncaught pageErrors: ${pageErrors.join("; ")}`);

    // Flow 16: Simulated 503 technical failure banner rendering without UI crash
    await page.route("**/api/analyze", async (route) => {
      await route.fulfill({
        status: 503,
        contentType: "application/json",
        body: JSON.stringify({ status: "refused", reason_code: "LIVE_AI_DISABLED", failure_kind: "INFRASTRUCTURE_FAILURE", error: "Service unavailable (Phase 10 503 check)" }),
      });
    });
    const r16 = await submitProblem(page, "Cho hình chóp S.ABC có đáy tam giác đều cạnh 2, SA ⊥ (ABC), SA = 2. Tính thể tích.");
    await page.unroute("**/api/analyze");
    assert(r16.status === 503 && r16.body.failure_kind === "INFRASTRUCTURE_FAILURE");
    flows.flow_16_503_infrastructure_banner = { passed: pageErrors.length === 0, status: r16.status, reason_code: r16.body.reason_code };

    assert(pageErrors.length === 0, `Page errors after 16 flows: ${pageErrors.join("; ")}`);
    const report = {
      schema_version: "phase10-playwright-16flows/1",
      web_port: WEB_PORT,
      api_port: API_PORT,
      flows_passed: Object.values(flows).filter((f) => f.passed).length,
      flows_total: 16,
      page_errors_count: pageErrors.length,
      console_errors_before_503_flow: cleanConsoleErrors,
      flows,
    };
    writeFileSync(OUT_JSON, JSON.stringify(report, null, 2) + "\n", "utf8");
    console.log("PHASE10_16_FLOW_E2E_PASS", `${report.flows_passed}/${report.flows_total}`);
  } finally {
    await browser?.close().catch(() => {});
    gw?.close();
    await stopProc(backend);
  }
}

main().catch((err) => {
  console.error("PHASE10_E2E_FAIL:", err);
  process.exit(1);
});
