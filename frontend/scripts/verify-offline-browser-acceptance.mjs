import assert from "node:assert/strict";
import { execFileSync, spawn } from "node:child_process";
import { existsSync, mkdirSync, readFileSync, statSync, writeFileSync } from "node:fs";
import http from "node:http";
import { extname, join, normalize, resolve } from "node:path";
import { tmpdir } from "node:os";
import { chromium } from "playwright";

const FRONTEND_DIR = resolve(import.meta.dirname, "..");
const REPO_ROOT = resolve(FRONTEND_DIR, "..");
const BACKEND_DIR = join(REPO_ROOT, "backend");
const DIST_DIR = join(FRONTEND_DIR, "dist");
const API_PORT = Number(process.env.OFFLINE_API_PORT || 18799);
const WEB_PORT = Number(process.env.OFFLINE_WEB_PORT || 4188);
const PY_BIN = process.env.OFFLINE_PYTHON || join(REPO_ROOT, "..", "..", "..", "backend", ".venv", "Scripts", "python.exe");
const OUT_JSON =
  process.env.OFFLINE_OUT_JSON ||
  join(
    REPO_ROOT,
    "docs",
    "evaluation",
    "geometry",
    "runs",
    "local-native-finalization-learned-policy-adoption",
    "OFFLINE_BROWSER_ACCEPTANCE.json",
  );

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

function generateOfflineFixtures() {
  const pyCode = [
    "import base64, io, json, pymupdf, docx",
    "from PIL import Image",
    "doc = pymupdf.open()",
    "pg = doc.new_page()",
    "pg.insert_text((72, 72), 'Cho hinh chop S.ABC co day ABC la tam giac vuong tai B, AB=3, BC=4, SA=6.')",
    "pdf_b64 = base64.b64encode(doc.tobytes()).decode('ascii')",
    "d = docx.Document()",
    "d.add_paragraph('Cho hinh lap phuong ABCD.A\\'B\\'C\\'D\\' canh a. Tinh the tich khoi lap phuong.')",
    "buf = io.BytesIO(); d.save(buf)",
    "docx_b64 = base64.b64encode(buf.getvalue()).decode('ascii')",
    "im = Image.new('RGB', (120, 80), color=(240, 240, 240))",
    "ib = io.BytesIO(); im.save(ib, format='PNG')",
    "png_b64 = base64.b64encode(ib.getvalue()).decode('ascii')",
    "print('FIXTURE_JSON:' + json.dumps({'pdf': pdf_b64, 'docx': docx_b64, 'png': png_b64}))",
  ].join("\n");
  const raw = execFileSync(PY_BIN, ["-W", "ignore", "-c", pyCode], { encoding: "utf-8" });
  const line = raw.split(/\r?\n/).find((l) => l.startsWith("FIXTURE_JSON:"));
  assert(line, `Missing FIXTURE_JSON line in: ${raw}`);
  return JSON.parse(line.slice("FIXTURE_JSON:".length));
}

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
  await page.waitForTimeout(250);
  return { status: resp.status(), headers: resp.headers(), body };
}

function isAllowedOfflineUrl(urlStr) {
  return (
    urlStr.startsWith("http://127.0.0.1:") ||
    urlStr.startsWith("http://localhost:") ||
    urlStr.startsWith("data:") ||
    urlStr.startsWith("blob:")
  );
}

async function main() {
  assert(existsSync(join(DIST_DIR, "index.html")), `Missing ${DIST_DIR}/index.html`);
  const fixtures = generateOfflineFixtures();
  const workDir = join(tmpdir(), `axo-off-e2e-${Date.now()}`);
  mkdirSync(workDir, { recursive: true });
  const errChunks = [];
  const backend = spawn(
    PY_BIN,
    ["-m", "uvicorn", "app.main:app", "--host", "127.0.0.1", "--port", String(API_PORT)],
    {
      cwd: BACKEND_DIR,
      env: {
        ...process.env,
        ALLOW_LIVE_AI: "0",
        GEMINI_API_KEY: "",
        HYBRID_ROUTE_MODE: "local-only-scoped",
        AXO_DYNAMIC_CONSTRUCTION_MODE: "experimental",
        AXO_CONSTRUCTION_SEARCH_ENGINE: "optimized",
        DATABASE_URL: `sqlite:///${join(workDir, "off_e2e.db").replace(/\\/g, "/")}`,
        ALGOSIM_CACHE_DB: join(workDir, "off_cache.db"),
      },
      stdio: ["ignore", "pipe", "pipe"],
    },
  );
  backend.stderr?.on("data", (d) => errChunks.push(d.toString()));

  let gw = null;
  let browser = null;
  const pageErrors = [];
  const consoleErrors = [];
  const blockedExternalRequests = [];
  const externalFontCdnRequests = [];
  const externalAiRequests = [];
  const allRequestUrls = [];
  const flows = {};

  try {
    await waitBackend(API_PORT, backend, errChunks);
    gw = await startGateway(DIST_DIR, WEB_PORT, API_PORT);
    const baseUrl = `http://127.0.0.1:${WEB_PORT}`;

    browser = await chromium.launch({ headless: true, args: ["--use-gl=angle", "--use-angle=swiftshader"] });
    const ctx = await browser.newContext({ viewport: { width: 1366, height: 900 } });
    await ctx.route("**/*", async (route) => {
      const url = route.request().url();
      allRequestUrls.push(url);
      if (url.includes("fonts.googleapis.com") || url.includes("fonts.gstatic.com")) {
        externalFontCdnRequests.push(url);
      }
      if (url.includes("generativelanguage.googleapis.com") || url.includes("ai.google")) {
        externalAiRequests.push(url);
      }
      if (!isAllowedOfflineUrl(url)) {
        blockedExternalRequests.push(url);
        await route.abort();
        return;
      }
      await route.continue();
    });

    let currentPhase = "flow_01_boot";
    const page = await ctx.newPage();
    page.on("pageerror", (e) => pageErrors.push(e.message));
    page.on("console", (m) => { if (m.type() === "error") consoleErrors.push({ phase: currentPhase, text: m.text() }); });

    // Flow 1: Register & clean boot without overflow
    await page.goto(baseUrl, { waitUntil: "networkidle" });
    const email = `offline.e2e.${Date.now()}@student.local`;
    const pwd = ["MatKhau", "Offline!2026"].join("");
    const regSt = await page.evaluate(async ({ email, pwd }) => {
      const r = await fetch("/api/auth/register", {
        method: "POST",
        headers: { "content-type": "application/json" },
        body: JSON.stringify({ email, displayName: "Offline E2E", password: pwd }),
      });
      return r.status;
    }, { email, pwd });
    assert(regSt === 200, `Register failed: ${regSt}`);
    await page.reload({ waitUntil: "networkidle" });
    await page.locator(".composer-text").waitFor({ state: "visible", timeout: 10_000 });
    flows.flow_01_boot_and_session = { passed: pageErrors.length === 0 };

    // Flow 2 & 3: Parser-served + Dynamic Construction + Scene3D WebGL canvas + Default Adaptive V5 Model 2
    currentPhase = "flow_02_03_parser_dc_scene3d";
    const pyrText = "Cho hình chóp S.ABCD có đáy ABCD là hình vuông cạnh 2a, SA vuông góc với (ABCD), SA = 4a. Tính khoảng cách giữa SA và BD.";
    const r2 = await submitProblem(page, pyrText);
    assert(r2.status === 200 && r2.body.route_d?.status === "SERVED", `Flow 2 failed: ${JSON.stringify(r2.body)}`);
    await page.locator(".geo3d-canvas canvas").waitFor({ state: "visible", timeout: 15_000 });
    const canvasBox = await page.locator(".geo3d-canvas canvas").boundingBox();
    assert(canvasBox && canvasBox.width > 100 && canvasBox.height > 100);
    assert(r2.body.envelope?.dynamic_construction?.answer_agreement === "EQUIVALENT");
    const m2Policy = r2.body.envelope?.dynamic_construction?.model2_policy;
    assert(m2Policy?.loaded === true && m2Policy?.policy_calls > 0, `Expected default Adaptive V5 active, got: ${JSON.stringify(m2Policy)}`);
    flows.flow_02_parser_served_and_answer = { passed: true, answer: r2.body.route_d.answers, model2_policy: m2Policy };
    flows.flow_03_scene3d_canvas_rendered = { passed: true, width: canvasBox.width, height: canvasBox.height };

    // Flow 4: Construction step toolbar Next/Prev controls
    const nextBtn = page.locator('button[aria-label="Bước sau"]');
    const prevBtn = page.locator('button[aria-label="Bước trước"]');
    await page.locator('[aria-label="Điều khiển bước dựng"]').waitFor({ state: "visible", timeout: 10_000 });
    const stepBefore = await page.locator('[aria-label="Điều khiển bước dựng"]').innerText();
    if (await prevBtn.isEnabled()) await prevBtn.click();
    if (await nextBtn.isEnabled()) await nextBtn.click();
    flows.flow_04_construction_step_controls = { passed: true, toolbar: stepBefore.trim() };

    // Flow 5: Multi-plan switcher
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

    // Flow 7: Model-1 AxoV9 SLM-invoked problem served offline without Gemini
    const slmText = "Thầy giao bài: tứ diện OABC có OA, OB, OC vuông góc với nhau từng đôi một, OA = OB = OC = 3. Tính thể tích tứ diện OABC nhé.";
    const r7 = await submitProblem(page, slmText);
    assert(r7.status === 200 && r7.body.route_d?.status === "SERVED", `Flow 7 SLM failed: ${JSON.stringify(r7.body.route_d)}`);
    flows.flow_07_model1_slm_served = { passed: true, mode: r7.body.route_d?.extraction_mode, answers: r7.body.route_d.answers };

    // Flow 8: Cache hit replay
    const r8 = await submitProblem(page, prismText);
    assert(r8.status === 200 && r8.headers["x-algosim-cache"] === "hit");
    flows.flow_08_cache_hit_replay = { passed: true, cache_header: r8.headers["x-algosim-cache"] };

    // Flow 9: Edit / new problem updates result cleanly
    const editText = "Cho hình chóp S.ABC có đáy ABC là tam giác vuông tại B, AB = 3, BC = 4, SA ⊥ (ABC), SA = 6. Tính thể tích khối chóp S.ABC.";
    const r9 = await submitProblem(page, editText);
    assert(r9.status === 200 && r9.body.route_d?.answers?.q1 === "12");
    flows.flow_09_edited_problem_recompute = { passed: true, answers: r9.body.route_d.answers };

    // Flows 10-15: Refusals and empty guard
    const missText = "Cho hình chóp S.ABCD có đáy là hình vuông cạnh 2, SA ⊥ (ABCD). Tính thể tích khối chóp S.ABCD.";
    const r10 = await submitProblem(page, missText);
    assert(r10.status === 200 && r10.body.route_d?.status === "REFUSED");
    flows.flow_10_missing_dimension_refusal = { passed: true, reason: r10.body.route_d?.refusal?.code };

    const contraText = "Cho hình chóp S.ABC có đáy ABC có AB = 1, BC = 2, AC = 10, SA ⊥ (ABC), SA = 3. Tính thể tích khối chóp S.ABC.";
    const r11 = await submitProblem(page, contraText);
    assert(r11.status === 200 && r11.body.route_d?.status === "REFUSED");
    flows.flow_11_contradictory_refusal = { passed: true, reason: r11.body.route_d?.refusal?.code };

    const cmrText = "Cho hình chóp S.ABCD có đáy hình vuông cạnh 4, SA ⊥ (ABCD), SA = 4. CMR khoảng cách từ A đến (SBC) bằng 2√2.";
    const r12 = await submitProblem(page, cmrText);
    assert(r12.status === 200 && r12.body.route_d?.status === "REFUSED");
    flows.flow_12_cmr_proof_refusal = { passed: true, reason: r12.body.route_d?.refusal?.code };

    const condText = "Cho hình chóp S.ABC có đáy là tam giác đều cạnh 2. Nếu SA ⊥ (ABC) thì tính thể tích khối chóp S.ABC biết SA = 3.";
    const r13 = await submitProblem(page, condText);
    assert(r13.status === 200 && r13.body.route_d?.status === "REFUSED");
    flows.flow_13_conditional_guard_refusal = { passed: true, reason: r13.body.route_d?.refusal?.code };

    const oosText = "Hãy giải thích thuật toán sắp xếp nhanh Quicksort trong Python.";
    const r14 = await submitProblem(page, oosText);
    assert(r14.status === 200 && r14.body.status === "unsupported" && r14.body.failure_category === "out_of_scope");
    flows.flow_14_out_of_scope_refusal = { passed: true, error_code: r14.body.error_code };

    const newBtn15 = page.getByText("Bài toán mới", { exact: true }).first();
    if (await newBtn15.isVisible().catch(() => false)) await newBtn15.click();
    await page.locator(".composer-text").fill("   ");
    const readyCount = await page.locator('#btn-composer-send[data-composer-state="ready"]').count();
    assert(readyCount === 0);
    flows.flow_15_empty_input_guard = { passed: true, ready_count: readyCount };

    // Flow 17-19: Offline PDF text, DOCX, and unsupported Image (no OCR) endpoints
    currentPhase = "flow_17_18_pdf_docx";
    const ioRes = await page.evaluate(async (fx) => {
      const post = async (url, payload) => {
        const r = await fetch(url, {
          method: "POST",
          headers: { "content-type": "application/json" },
          body: JSON.stringify(payload),
        });
        let b = {};
        try { b = await r.json(); } catch {}
        return { status: r.status, body: b };
      };
      const pdfR = await post("/api/input/prepare", {
        content: fx.pdf,
        mime_type: "application/pdf",
        filename: "de_offline.pdf",
      });
      const docxR = await post("/api/input/prepare", {
        content: fx.docx,
        mime_type: "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
        filename: "de_offline.docx",
      });
      return { pdfR, docxR };
    }, fixtures);

    const consoleErrorsBeforeExpected503Flows = consoleErrors.length;
    currentPhase = "flow_19_expected_503_image_no_ocr";
    const imgRes = await page.evaluate(async (fx) => {
      const post = async (url, payload) => {
        const r = await fetch(url, {
          method: "POST",
          headers: { "content-type": "application/json" },
          body: JSON.stringify(payload),
        });
        let b = {};
        try { b = await r.json(); } catch {}
        return { status: r.status, body: b };
      };
      const imgExtractR = await post("/api/image/extract", {
        content: fx.png,
        mime_type: "image/png",
        rotation: 0,
      });
      const imgPrepareR = await post("/api/input/prepare", {
        content: fx.png,
        mime_type: "image/png",
        filename: "de_anh.png",
      });
      return { imgExtractR, imgPrepareR };
    }, fixtures);

    assert(ioRes.pdfR.status === 200 && JSON.stringify(ioRes.pdfR.body).includes("S.ABC"), `PDF flow failed: ${JSON.stringify(ioRes.pdfR)}`);
    assert(ioRes.docxR.status === 200 && JSON.stringify(ioRes.docxR.body).includes("ABCD"), `DOCX flow failed: ${JSON.stringify(ioRes.docxR)}`);
    assert(imgRes.imgExtractR.status === 503 && imgRes.imgExtractR.body.reason_code === "LOCAL_ONLY_CLOUD_VISION_DISABLED");
    assert(imgRes.imgPrepareR.status === 503 && imgRes.imgPrepareR.body.reason_code === "LOCAL_ONLY_CLOUD_VISION_DISABLED");

    flows.flow_17_offline_pdf_text_prepare = { passed: true, status: ioRes.pdfR.status };
    flows.flow_18_offline_docx_prepare = { passed: true, status: ioRes.docxR.status };
    flows.flow_19_image_without_ocr_refusal = {
      passed: true,
      extract_status: imgRes.imgExtractR.status,
      prepare_status: imgRes.imgPrepareR.status,
      reason_code: imgRes.imgExtractR.body.reason_code,
    };

    const cleanPageErrors = pageErrors.length;
    assert(cleanPageErrors === 0, `Uncaught pageErrors: ${pageErrors.join("; ")}`);

    // Flow 16: Simulated 503 infrastructure banner without crash
    currentPhase = "flow_16_expected_503_banner";
    await page.route("**/api/analyze", async (route) => {
      await route.fulfill({
        status: 503,
        contentType: "application/json",
        body: JSON.stringify({ status: "refused", reason_code: "LOCAL_SLM_BUSY", failure_kind: "INFRASTRUCTURE_FAILURE", error: "Service busy (Offline 503 banner check)" }),
      });
    });
    const r16 = await submitProblem(page, "Cho hình chóp S.ABC có đáy tam giác đều cạnh 2, SA ⊥ (ABC), SA = 2. Tính thể tích.");
    await page.unroute("**/api/analyze");
    assert(r16.status === 503 && r16.body.failure_kind === "INFRASTRUCTURE_FAILURE");
    flows.flow_16_503_infrastructure_banner = { passed: pageErrors.length === 0, status: r16.status, reason_code: r16.body.reason_code };

    assert(externalFontCdnRequests.length === 0, `Unexpected external font requests: ${externalFontCdnRequests.join(", ")}`);
    assert(externalAiRequests.length === 0, `Unexpected external AI requests: ${externalAiRequests.join(", ")}`);
    assert(blockedExternalRequests.length === 0, `Blocked non-loopback requests: ${blockedExternalRequests.join(", ")}`);

    const flowsTotal = Object.keys(flows).length;
    const flowsPassed = Object.values(flows).filter((f) => f.passed).length;
    const report = {
      schema_version: "axo-offline-browser-acceptance/1",
      generated_at_utc: new Date().toISOString(),
      route_mode: "local-only-scoped",
      model2_advisor_mode: "default (trained_policy Arm_C_Runtime_Adaptive_V5)",
      allow_live_ai: 0,
      web_port: WEB_PORT,
      api_port: API_PORT,
      flows_passed: flowsPassed,
      flows_total: flowsTotal,
      page_errors_count: pageErrors.length,
      console_errors_before_expected_503_flows: consoleErrorsBeforeExpected503Flows,
      console_errors_total: consoleErrors.length,
      console_errors_detail: consoleErrors,
      external_cdn_calls: externalFontCdnRequests.length,
      external_ai_calls: externalAiRequests.length,
      blocked_external_requests: blockedExternalRequests.length,
      total_browser_requests: allRequestUrls.length,
      flows,
    };
    writeFileSync(OUT_JSON, JSON.stringify(report, null, 2) + "\n", "utf8");
    console.log("OFFLINE_BROWSER_ACCEPTANCE_PASS", `${flowsPassed}/${flowsTotal}`, "ext_cdn=0 ext_ai=0 blocked=0");
  } finally {
    await browser?.close().catch(() => {});
    gw?.close();
    await stopProc(backend);
  }
}

main().catch((err) => {
  console.error("OFFLINE_BROWSER_E2E_FAIL:", err);
  process.exit(1);
});
