// SVAF Cycle 2 (Part 2): Zero-port Headless Chromium Teacher Step Editor Live Acceptance + Backend Persistence Check.
import { spawn } from "node:child_process";
import fs from "node:fs";
import path from "node:path";
import readline from "node:readline";
import { createRequire } from "node:module";
import { fileURLToPath } from "node:url";

const TOOLS_DIR = path.dirname(fileURLToPath(import.meta.url));
const SVAF_DIR = path.resolve(TOOLS_DIR, "..");
const WT01_DIR = path.resolve(SVAF_DIR, "../../../../..");
const MAIN_ROOT = path.resolve(WT01_DIR, "../../..");
const MAIN_FRONTEND_PKG = path.join(MAIN_ROOT, "frontend", "package.json");
const MAIN_DIST_DIR = path.join(MAIN_ROOT, "frontend", "dist");
const PYTHON_EXE = path.join(MAIN_ROOT, "backend", ".venv", "Scripts", "python.exe");
const WORKER_PY = path.join(TOOLS_DIR, "svaf_asgi_step_edit_worker.py");
const SAMPLES_JSON = path.join(WT01_DIR, "frontend", "src", "data", "advanced-geometry-samples.json");
const SCREENSHOTS_DIR = path.join(SVAF_DIR, "screenshots");
const REPORT_OUT = path.join(SVAF_DIR, "raw", "svaf_cycle2_step_editor_browser.json");

const require = createRequire(MAIN_FRONTEND_PKG);
const { chromium } = require("playwright");

const MIME_TYPES = {
  ".html": "text/html; charset=utf-8",
  ".js": "application/javascript; charset=utf-8",
  ".css": "text/css; charset=utf-8",
  ".json": "application/json; charset=utf-8",
  ".svg": "image/svg+xml",
  ".png": "image/png",
  ".woff2": "font/woff2",
  ".ico": "image/x-icon",
};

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

function resolveDistFile(pathname) {
  const rel = pathname === "/" ? "index.html" : pathname.replace(/^\/+/, "");
  const normalized = path.normalize(path.join(MAIN_DIST_DIR, rel));
  if (!normalized.startsWith(path.normalize(MAIN_DIST_DIR))) return null;
  if (fs.existsSync(normalized) && fs.statSync(normalized).isFile()) return normalized;
  if (!rel.startsWith("assets/") && !rel.startsWith("fonts/")) {
    return path.join(MAIN_DIST_DIR, "index.html");
  }
  return null;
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
      for (const [, p] of this.pending) {
        p.reject(new Error(`Worker exited (${code}): ${stderrBuf}`));
      }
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
      const id = msg.id;
      const entry = this.pending.get(id);
      if (entry) {
        this.pending.delete(id);
        entry.resolve(msg);
      }
    });
  }

  async waitReady() {
    return this.readyPromise;
  }

  request(method, urlPath, body = null, headers = {}) {
    const id = this.nextId++;
    return new Promise((resolve, reject) => {
      this.pending.set(id, { resolve, reject });
      this.proc.stdin.write(JSON.stringify({ id, method, path: urlPath, body, headers }) + "\n");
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

function buildConfigForScene(title, scene3d) {
  const steps = (scene3d.formation && scene3d.formation.steps) || [];
  const frames = steps.map((st, idx) => ({
    step_index: idx,
    narration: st.learner_text || st.title || `Bước ${idx + 1}`,
    objects: [],
    highlighted_object_ids: st.target_ids || [],
  }));
  const viewSteps = steps.map((st, idx) => ({
    view_index: idx,
    frame_lo: idx,
    frame_hi: idx,
    narration: st.learner_text || st.title || `Bước ${idx + 1}`,
  }));
  return {
    spec_version: "1.0",
    title,
    frames,
    view_steps: viewSteps,
    grouping_level: "step",
    presentation_overflow: false,
    execution_truncated: false,
  };
}

async function run() {
  fs.mkdirSync(SCREENSHOTS_DIR, { recursive: true });
  const rawSamples = JSON.parse(fs.readFileSync(SAMPLES_JSON, "utf-8"));
  const items = Array.isArray(rawSamples) ? rawSamples : rawSamples.samples || [];
  const sample = items.find((x) => x && x.id === "chop-thiet-dien-ba-diem");
  if (!sample) throw new Error("Missing sample chop-thiet-dien-ba-diem");

  const sceneCopy = JSON.parse(JSON.stringify(sample.envelope.scene3d));
  delete sceneCopy.answers;
  const probStmt = sample.problem_statement || sample.prompt || "Cho hình chóp S.ABCD có đáy ABCD là hình vuông. Xác định thiết diện cắt bởi (BMN).";
  const envelope = {
    status: "ok",
    simulation_id: "generic.semantic_program",
    domain: "geometry",
    visual_mode: "2d",
    title: sample.title || "Thiết diện hình chóp",
    description: "Kiểm thử Step Editor trực tiếp trên giao diện Axo.",
    problem_statement: probStmt,
    config: buildConfigForScene(sample.title || "Thiết diện hình chóp", sceneCopy),
    scene3d: sceneCopy,
  };

  // Find approximate target step index for logging; actual click uses rendered DOM data-step
  const steps = (sceneCopy.formation && sceneCopy.formation.steps) || [];
  const mIdx = steps.findIndex(
    (st) =>
      st.step_id === "M" ||
      (st.target_ids || []).includes("M") ||
      (st.focus_ids || []).includes("M") ||
      /trung điểm M/i.test(st.learner_text || st.title || ""),
  );

  const worker = new AsgiWorkerClient();
  await worker.waitReady();

  const browser = await chromium.launch({
    executablePath: chromeExecutablePath(),
    headless: true,
    args: ["--use-gl=angle", "--use-angle=swiftshader", "--enable-webgl", "--ignore-gpu-blocklist", "--no-sandbox"],
  });

  const shots = [];
  const consoleErrors = [];
  const pageErrors = [];
  const apiEvents = [];
  let result = {
    schema_version: "svaf-cycle2-step-editor-browser/1",
    generated_at_utc: new Date().toISOString(),
    sample_id: "chop-thiet-dien-ba-diem",
    step_count: steps.length,
    edited_step_index: mIdx,
    teacher_pencil_visible: false,
    valid_edit_committed_in_ui: false,
    valid_edit_step_text_updated: false,
    invalid_edit_rejected_in_ui: false,
    invalid_edit_error_banner: null,
    scene_preserved_after_invalid_edit: false,
    reload_backend_recovery_verified: false,
    recovered_step_text_after_reload: null,
    console_error_count: 0,
    page_error_count: 0,
    screenshots: shots,
    api_events: apiEvents,
  };

  const sessionIdsObserved = [];
  const savedHistoryById = new Map();

  try {
    const context = await browser.newContext({
      viewport: { width: 1280, height: 800 },
      deviceScaleFactor: 1,
      ignoreHTTPSErrors: true,
    });
    await context.route("https://svaf-preview.invalid/**", async (route) => {
      const req = route.request();
      const url = new URL(req.url());
      const p = url.pathname;
      if (p.startsWith("/api/")) {
        if (p === "/api/health") {
          return route.fulfill({ status: 200, contentType: "application/json", body: JSON.stringify({ ok: true }) });
        }
        if (p === "/api/auth/me") {
          return route.fulfill({
            status: 200,
            contentType: "application/json",
            body: JSON.stringify({
              user: {
                id: 88,
                email: "teacher-svaf@algosim.test",
                displayName: "GV SVAF",
                role: "teacher",
                mustChangePassword: false,
                status: "verified",
                emailVerified: true,
              },
              entitlement: {
                canRunSimulation: true,
                canPersistHistory: true,
                canEditConstructionSteps: true,
                trialsLeft: null,
              },
            }),
          });
        }
        if (p === "/api/analyze" && req.method() === "POST") {
          return route.fulfill({ status: 200, contentType: "application/json", body: JSON.stringify(envelope) });
        }
        if (p.startsWith("/api/simulation/")) {
          const postData = req.postData() ? JSON.parse(req.postData()) : null;
          const wr = await worker.request(req.method(), p + url.search, postData, req.headers());
          apiEvents.push({ method: req.method(), path: p, status: wr.status });
          if (p.includes("/sessions/") && p.endsWith("/state")) {
            sessionIdsObserved.push(p.split("/")[4]);
          }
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
        if (p.startsWith("/api/history/")) {
          return route.fulfill({ status: 200, contentType: "application/json", body: JSON.stringify({ ok: true }) });
        }
        if (p.startsWith("/api/library/saved")) {
          return route.fulfill({ status: 200, contentType: "application/json", body: JSON.stringify({ items: [] }) });
        }
        return route.fulfill({ status: 200, contentType: "application/json", body: JSON.stringify({ items: [], ok: true }) });
      }
      const fpath = resolveDistFile(p);
      if (!fpath) return route.fulfill({ status: 404, body: "Not found" });
      const ext = path.extname(fpath).toLowerCase();
      return route.fulfill({ status: 200, contentType: MIME_TYPES[ext] || "application/octet-stream", body: fs.readFileSync(fpath) });
    });

    const page = await context.newPage();
    page.on("console", (msg) => {
      if (msg.type() === "error") consoleErrors.push(msg.text());
    });
    page.on("pageerror", (err) => pageErrors.push(String(err)));

    await page.goto("https://svaf-preview.invalid/app", { waitUntil: "domcontentloaded", timeout: 25000 });
    await page.locator('textarea[aria-label="Đề bài hình học không gian"]').fill(probStmt);
    await page.locator("#btn-composer-send").click();
    await page.waitForSelector('.geo3d[data-webgl-phase="healthy"] .geo3d-canvas canvas', { timeout: 20000 });
    await page.waitForSelector("#dock-steps-ul .step-row .step-edit-pencil-btn", { timeout: 10000 });
    await page.waitForTimeout(350);
    result.teacher_pencil_visible = true;

    const matchedRow = page.locator("#dock-steps-ul .step-row", { hasText: /trung điểm M|điểm M/i }).first();
    const stepAttr = await matchedRow.getAttribute("data-step");
    if (stepAttr === null) throw new Error("Could not locate rendered step row for điểm M");
    result.edited_step_index = Number(stepAttr);

    // Shot 1: Teacher mode initial view with edit pencil buttons
    const shot1Name = "svaf_c2_01_teacher_step_editor_ready.png";
    const shot1Path = path.join(SCREENSHOTS_DIR, shot1Name);
    await page.screenshot({ path: shot1Path, type: "png" });
    shots.push({ case_id: "STEP_EDIT_INITIAL", file: `screenshots/${shot1Name}`, bytes: fs.statSync(shot1Path).size, cycle: "cycle2" });

    // Hover row first to reveal pencil button (.step-row:hover .step-edit-pencil-btn -> pointer-events: auto)
    const stepRow = page.locator(`.step-row[data-step="${stepAttr}"]`);
    await stepRow.hover();
    await stepRow.locator(".step-edit-pencil-btn").click();
    await page.waitForSelector("textarea.step-edit-textarea", { timeout: 5000 });
    const validText = "Lấy điểm M thuộc SA sao cho SM/SA = 1/4";
    await page.locator("textarea.step-edit-textarea").fill(validText);
    await page.locator("button.step-edit-btn--run").click();

    await page.waitForFunction(
      ({ idx }) => {
        const form = document.querySelector(`.step-row[data-step="${idx}"] form`);
        return !form;
      },
      { idx: stepAttr },
      { timeout: 15000 },
    );
    await page.waitForTimeout(350);
    const stepTitleAfterValid = (await stepRow.locator(".step-title").innerText()).replace(/\s+/g, " ").trim();
    result.valid_edit_committed_in_ui = true;
    result.valid_edit_step_text_updated = stepTitleAfterValid.includes("1/4") || stepTitleAfterValid.includes("Lấy điểm M");
    result.step_title_after_valid = stepTitleAfterValid;

    // Shot 2: Valid edit committed + rebuilt scene
    const shot2Name = "svaf_c2_02_valid_edit_committed.png";
    const shot2Path = path.join(SCREENSHOTS_DIR, shot2Name);
    await page.screenshot({ path: shot2Path, type: "png" });
    shots.push({ case_id: "STEP_EDIT_VALID", file: `screenshots/${shot2Name}`, bytes: fs.statSync(shot2Path).size, cycle: "cycle2" });

    // Perform INVALID edit (missing dependency SZ) -> expect 422 inline alert banner & scene intact
    await stepRow.hover();
    await stepRow.locator(".step-edit-pencil-btn").click();
    await page.waitForSelector("textarea.step-edit-textarea", { timeout: 5000 });
    await page.locator("textarea.step-edit-textarea").fill("Lấy điểm M thuộc SZ sao cho SM/SZ = 1/2");
    await page.locator("button.step-edit-btn--run").click();
    await page.waitForSelector('.step-edit-error[role="alert"]', { timeout: 10000 });
    await page.waitForTimeout(250);
    result.invalid_edit_rejected_in_ui = true;
    result.invalid_edit_error_banner = (await page.locator('.step-edit-error[role="alert"]').innerText()).trim();
    result.scene_preserved_after_invalid_edit =
      (await page.locator(".geo3d").first().getAttribute("data-webgl-phase")) === "healthy";

    // Shot 3: Invalid edit error alert & preserved scene
    const shot3Name = "svaf_c2_03_invalid_edit_rejected.png";
    const shot3Path = path.join(SCREENSHOTS_DIR, shot3Name);
    await page.screenshot({ path: shot3Path, type: "png" });
    shots.push({ case_id: "STEP_EDIT_INVALID", file: `screenshots/${shot3Name}`, bytes: fs.statSync(shot3Path).size, cycle: "cycle2" });

    // Cancel edit & evict ONLY axo:step-edits:v1:* localStorage cache (preserving history tab route),
    // then reload /simulation/<id> so only backend GET /sessions/{id}/state can restore the edited step & scene.
    await page.locator("button.step-edit-btn--cancel").click();
    await page.waitForTimeout(250);
    const evictedKeys = await page.evaluate(() => {
      const removed = [];
      for (const k of Object.keys(localStorage)) {
        if (k.startsWith("axo:step-edits:v1:")) {
          localStorage.removeItem(k);
          removed.push(k);
        }
      }
      return removed;
    });
    result.evicted_step_edit_cache_keys = evictedKeys;
    await page.reload({ waitUntil: "domcontentloaded", timeout: 25000 });
    await page.waitForSelector('.geo3d[data-webgl-phase="healthy"] .geo3d-canvas canvas', { timeout: 20000 });
    await page.waitForFunction(
      ({ idx }) => {
        const el = document.querySelector(`.step-row[data-step="${idx}"] .step-title`);
        return Boolean(el && /1\/4/.test(el.textContent || ""));
      },
      { idx: stepAttr },
      { timeout: 10000 },
    );
    await page.waitForTimeout(300);
    const recoveredText = (await page.locator(`.step-row[data-step="${stepAttr}"] .step-title`).innerText()).replace(/\s+/g, " ").trim();
    result.recovered_step_text_after_reload = recoveredText;
    result.session_ids_observed = sessionIdsObserved;
    result.same_session_id_across_reload = sessionIdsObserved.length >= 2 && sessionIdsObserved[0] === sessionIdsObserved[sessionIdsObserved.length - 1];
    result.reload_backend_recovery_verified = Boolean(
      (recoveredText.includes("1/4") || recoveredText.includes("Lấy điểm M")) && result.same_session_id_across_reload,
    );

    // Shot 4: Post-reload persistence recovery from backend DB
    const shot4Name = "svaf_c2_04_reload_persistence_recovered.png";
    const shot4Path = path.join(SCREENSHOTS_DIR, shot4Name);
    await page.screenshot({ path: shot4Path, type: "png" });
    shots.push({ case_id: "STEP_EDIT_RELOAD", file: `screenshots/${shot4Name}`, bytes: fs.statSync(shot4Path).size, cycle: "cycle2" });

    result.console_error_count = consoleErrors.length;
    result.console_errors = consoleErrors.slice(0, 5);
    result.page_error_count = pageErrors.length;
    result.page_errors = pageErrors.slice(0, 5);
    await context.close();
  } finally {
    await browser.close();
    await worker.close();
  }

  fs.mkdirSync(path.dirname(REPORT_OUT), { recursive: true });
  fs.writeFileSync(REPORT_OUT, JSON.stringify(result, null, 2) + "\n", "utf-8");
  console.log(
    `SVAF_BROWSER_C2_DONE pencil=${result.teacher_pencil_visible} valid=${result.valid_edit_committed_in_ui} invalid=${result.invalid_edit_rejected_in_ui} reload=${result.reload_backend_recovery_verified}`,
  );
  if (
    !result.teacher_pencil_visible ||
    !result.valid_edit_committed_in_ui ||
    !result.invalid_edit_rejected_in_ui ||
    !result.reload_backend_recovery_verified
  ) {
    process.exitCode = 1;
  }
}

run().catch((err) => {
  console.error(err);
  process.exit(1);
});
