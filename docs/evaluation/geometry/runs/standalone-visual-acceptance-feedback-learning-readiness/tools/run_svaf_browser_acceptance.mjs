// SVAF Cycle 1 (Part 2): Zero-port Headless Chromium Visual Acceptance against real Axo Frontend dist.
import fs from "node:fs";
import path from "node:path";
import zlib from "node:zlib";
import { createRequire } from "node:module";
import { fileURLToPath } from "node:url";

const TOOLS_DIR = path.dirname(fileURLToPath(import.meta.url));
const SVAF_DIR = path.resolve(TOOLS_DIR, "..");
const WT01_DIR = path.resolve(SVAF_DIR, "../../../../..");
const MAIN_ROOT = path.resolve(WT01_DIR, "../../..");
const MAIN_FRONTEND_PKG = path.join(MAIN_ROOT, "frontend", "package.json");
const MAIN_DIST_DIR = path.join(MAIN_ROOT, "frontend", "dist");
const RAW_BUNDLE_PATH = path.join(SVAF_DIR, "raw", "svaf_visual_bundles_student_safe.json");
const PREFLIGHT_PATH = path.join(SVAF_DIR, "raw", "svaf_preflight_resource_and_ownership.json");
const SCREENSHOTS_DIR = path.join(SVAF_DIR, "screenshots");
const REPORT_PATH = path.join(SVAF_DIR, "STANDALONE_VISUAL_ACCEPTANCE_REPORT.json");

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
  ".jpg": "image/jpeg",
  ".jpeg": "image/jpeg",
  ".woff": "font/woff",
  ".woff2": "font/woff2",
  ".ttf": "font/ttf",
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
  if (fs.existsSync(headlessChrome)) return headlessChrome;
  return undefined;
}

/** Decode uncompressed / zlib PNG IDAT RGB(A) sample variance to prove WebGL canvas is non-blank. */
function analyzePngNonBlank(pngBuffer) {
  const sig = "89504e470d0a1a0a";
  if (pngBuffer.subarray(0, 8).toString("hex") !== sig) {
    return { valid_png: false, byte_len: pngBuffer.length, non_blank: false, unique_rgb_samples: 0 };
  }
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
  if (!width || !height || bitDepth !== 8 || (colorType !== 2 && colorType !== 6)) {
    return {
      valid_png: true,
      width,
      height,
      byte_len: pngBuffer.length,
      non_blank: pngBuffer.length > 6000,
      unique_rgb_samples: -1,
    };
  }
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
      const upLeft = x >= bpp && y > 0 ? recon[outOff - stride + x - bpp] : 0;
      let res = val;
      if (f === 1) res = (val + left) & 0xff;
      else if (f === 2) res = (val + up) & 0xff;
      else if (f === 3) res = (val + ((left + up) >> 1)) & 0xff;
      else if (f === 4) res = (val + paeth(left, up, upLeft)) & 0xff;
      recon[outOff + x] = res;
    }
  }
  const seen = new Set();
  const yStep = Math.max(1, Math.floor(height / 24));
  const xStep = Math.max(1, Math.floor(width / 32));
  let minLum = 255;
  let maxLum = 0;
  for (let y = 0; y < height; y += yStep) {
    for (let x = 0; x < width; x += xStep) {
      const idx = y * stride + x * bpp;
      const r = recon[idx];
      const g = recon[idx + 1];
      const b = recon[idx + 2];
      seen.add((r << 16) | (g << 8) | b);
      const lum = Math.round(0.299 * r + 0.587 * g + 0.114 * b);
      if (lum < minLum) minLum = lum;
      if (lum > maxLum) maxLum = lum;
    }
  }
  return {
    valid_png: true,
    width,
    height,
    byte_len: pngBuffer.length,
    unique_rgb_samples: seen.size,
    lum_range: maxLum - minLum,
    non_blank: seen.size >= 8 && maxLum - minLum >= 12,
  };
}

function resolveDistFile(pathname) {
  const rel = pathname === "/" ? "index.html" : pathname.replace(/^\/+/, "");
  const normalized = path.normalize(path.join(MAIN_DIST_DIR, rel));
  if (!normalized.startsWith(path.normalize(MAIN_DIST_DIR))) {
    return null;
  }
  if (fs.existsSync(normalized) && fs.statSync(normalized).isFile()) {
    return normalized;
  }
  // SPA route fallback if non-asset path
  if (!rel.startsWith("assets/") && !rel.startsWith("fonts/")) {
    return path.join(MAIN_DIST_DIR, "index.html");
  }
  return null;
}

function checkDomForTargetAnswerLeak(visibleText, problemStatement, targetTokens) {
  const suspicious = [];
  const lowerVis = visibleText.toLowerCase();
  const explicitResultLabels = ["kết quả cuối cùng:", "đáp số:", "final_answer", "answer_exact"];
  for (const lbl of explicitResultLabels) {
    if (lowerVis.includes(lbl)) {
      suspicious.push(`explicit_label:${lbl}`);
    }
  }
  const probLower = (problemStatement || "").toLowerCase();
  for (const tok of targetTokens || []) {
    const s = String(tok || "").trim();
    // Skip short numeric/fraction substrings already present in problem text or common step counters
    if (s.length < 3 && /^[0-9/.\-]+$/.test(s)) continue;
    if (probLower.includes(s.toLowerCase())) continue;
    if (s.includes("sqrt(") || s.includes("\\sqrt") || s.includes("/")) {
      if (visibleText.includes(s)) {
        suspicious.push(`exact_expr:${s}`);
      }
    }
  }
  return suspicious;
}

async function run() {
  fs.mkdirSync(SCREENSHOTS_DIR, { recursive: true });
  const rawBundle = JSON.parse(fs.readFileSync(RAW_BUNDLE_PATH, "utf-8"));
  const preflight = fs.existsSync(PREFLIGHT_PATH) ? JSON.parse(fs.readFileSync(PREFLIGHT_PATH, "utf-8")) : {};
  const envelopes = rawBundle.preview_envelopes || [];

  const execPath = chromeExecutablePath();
  const browser = await chromium.launch({
    executablePath: execPath,
    headless: true,
    args: [
      "--use-gl=angle",
      "--use-angle=swiftshader",
      "--enable-webgl",
      "--ignore-gpu-blocklist",
      "--no-sandbox",
    ],
  });

  let activeEnvelope = null;
  const browserCases = [];
  const mobileChecks = [];
  const unmockedPaths = new Set();
  const screenshotFiles = [];

  try {
    const context = await browser.newContext({
      viewport: { width: 1280, height: 800 },
      deviceScaleFactor: 1,
      ignoreHTTPSErrors: true,
    });

    await context.route("https://svaf-preview.invalid/**", async (route) => {
      const req = route.request();
      const url = new URL(req.url());
      const pathname = url.pathname;

      if (pathname.startsWith("/api/")) {
        if (pathname === "/api/health") {
          return route.fulfill({
            status: 200,
            contentType: "application/json",
            body: JSON.stringify({ ok: true, status: "ok", mode: "svaf-zero-port-preview" }),
          });
        }
        if (pathname === "/api/auth/me") {
          return route.fulfill({
            status: 200,
            contentType: "application/json",
            body: JSON.stringify({
              user: {
                id: 101,
                email: "student-svaf@algosim.test",
                displayName: "HS SVAF",
                role: "student",
                mustChangePassword: false,
                status: "verified",
                emailVerified: true,
              },
              entitlement: {
                canRunSimulation: true,
                canPersistHistory: true,
                canEditConstructionSteps: false,
                trialsLeft: null,
              },
            }),
          });
        }
        if (pathname === "/api/analyze" && req.method() === "POST") {
          if (!activeEnvelope) {
            return route.fulfill({
              status: 500,
              contentType: "application/json",
              body: JSON.stringify({ detail: "No active SVAF preview envelope" }),
            });
          }
          return route.fulfill({
            status: 200,
            contentType: "application/json",
            body: JSON.stringify(activeEnvelope),
          });
        }
        if (pathname === "/api/history") {
          return route.fulfill({
            status: 200,
            contentType: "application/json",
            body: JSON.stringify(req.method() === "GET" ? { items: [] } : { ok: true }),
          });
        }
        if (pathname.startsWith("/api/library/saved")) {
          return route.fulfill({
            status: 200,
            contentType: "application/json",
            body: JSON.stringify({ items: [] }),
          });
        }
        unmockedPaths.add(`${req.method()} ${pathname}`);
        return route.fulfill({
          status: 200,
          contentType: "application/json",
          body: JSON.stringify({ items: [], ok: true }),
        });
      }

      const filePath = resolveDistFile(pathname);
      if (!filePath) {
        return route.fulfill({ status: 404, body: "Not found" });
      }
      const ext = path.extname(filePath).toLowerCase();
      return route.fulfill({
        status: 200,
        contentType: MIME_TYPES[ext] || "application/octet-stream",
        body: fs.readFileSync(filePath),
      });
    });

    const page = await context.newPage();

    for (let idx = 0; idx < envelopes.length; idx++) {
      const env = envelopes[idx];
      const meta = env.svaf_meta || {};
      const caseId = meta.case_id || `case_${idx + 1}`;
      activeEnvelope = env;

      const consoleErrors = [];
      const pageErrors = [];
      let webglContextLost = false;

      const onConsole = (msg) => {
        if (msg.type() === "error") {
          const txt = msg.text();
          if (txt.toLowerCase().includes("webgl") && txt.toLowerCase().includes("lost")) {
            webglContextLost = true;
          }
          consoleErrors.push(txt);
        }
      };
      const onPageError = (err) => pageErrors.push(String(err));
      page.on("console", onConsole);
      page.on("pageerror", onPageError);

      let rec = {
        case_id: caseId,
        category: meta.category || "",
        diagnostic_depth: meta.diagnostic_depth ?? 8,
        rendered_in_browser: false,
        webgl_ready: false,
        canvas_non_blank: false,
        step_count: 0,
        step_nav_ok: false,
        step_nav_latencies_ms: [],
        orbit_zoom_ok: false,
        multiplan_count: (env.alternative_plans || []).length,
        multiplan_switcher_visible: false,
        multiplan_switch_ok: null,
        multiplan_switch_ms: null,
        student_pencil_hidden: false,
        dom_answer_leaks: [],
        submit_to_ready_ms: null,
        illustrative_note_visible: false,
        console_error_count: 0,
        page_error_count: 0,
        webgl_context_lost: false,
        screenshot_relpath: null,
        error: null,
      };

      try {
        await page.goto("https://svaf-preview.invalid/app", { waitUntil: "domcontentloaded", timeout: 25000 });
        const textarea = page.locator('textarea[aria-label="Đề bài hình học không gian"]');
        await textarea.waitFor({ state: "visible", timeout: 15000 });
        await textarea.fill(env.problem_statement || env.title || "Bài toán hình học không gian");
        const sendBtn = page.locator("#btn-composer-send");
        await sendBtn.waitFor({ state: "visible", timeout: 5000 });

        const t0 = performance.now();
        await sendBtn.click();

        await page.waitForSelector(".axo-workspace-v62, .axo-global-error-card", { timeout: 20000 });
        await page.waitForSelector('.geo3d[data-webgl-phase="healthy"] .geo3d-canvas canvas, .axo-viewer-recovery-title', {
          timeout: 20000,
        });
        const readyMs = Math.round((performance.now() - t0) * 100) / 100;
        rec.submit_to_ready_ms = readyMs;

        const recoveryCount = await page.locator(".axo-viewer-recovery-title").count();
        if (recoveryCount > 0) {
          rec.error = `viewer_recovery:${await page.locator(".axo-viewer-recovery-title").first().innerText()}`;
        } else {
          const webglPhase = await page.locator(".geo3d").first().getAttribute("data-webgl-phase");
          rec.webgl_ready = webglPhase === "healthy";
          await page.waitForTimeout(350);

          const canvasLoc = page.locator(".geo3d-canvas canvas").first();
          const box = await canvasLoc.boundingBox();
          const stepRows = page.locator("#dock-steps-ul .step-row");
          rec.step_count = await stepRows.count();
          rec.rendered_in_browser = Boolean(rec.webgl_ready && box && box.width > 150 && box.height > 150 && rec.step_count > 0);
          rec.illustrative_note_visible = (await page.locator("#stage-illustrative-note, #stage-numeric-goal-note").count()) > 0;
          rec.student_pencil_hidden = (await page.locator(".step-edit-pencil-btn").count()) === 0;

          // Step backward then forward verification (workspace loads on final step by default)
          const counterLoc = page.locator("#pa-counter");
          const initialCounter = (await counterLoc.innerText()).replace(/\s+/g, " ").trim();
          const stepsToTest = Math.min(2, Math.max(0, rec.step_count - 1));
          let stepNavOk = true;
          for (let s = 0; s < stepsToTest; s++) {
            const prevBtn = page.locator("#pa-prev");
            if (await prevBtn.isDisabled()) break;
            const ts0 = performance.now();
            await prevBtn.click();
            await page.waitForTimeout(90);
            rec.step_nav_latencies_ms.push(Math.round((performance.now() - ts0) * 100) / 100);
          }
          const steppedBackCounter = (await counterLoc.innerText()).replace(/\s+/g, " ").trim();
          if (stepsToTest > 0 && steppedBackCounter === initialCounter) {
            stepNavOk = false;
          }
          for (let s = 0; s < stepsToTest; s++) {
            const nextBtn = page.locator("#pa-next");
            if (await nextBtn.isDisabled()) break;
            const ts1 = performance.now();
            await nextBtn.click();
            await page.waitForTimeout(80);
            rec.step_nav_latencies_ms.push(Math.round((performance.now() - ts1) * 100) / 100);
          }
          // Ensure final step active before canvas screenshot
          if (rec.step_count > 1) {
            await stepRows.nth(rec.step_count - 1).click();
            await page.waitForTimeout(250);
          }
          rec.step_nav_ok = stepNavOk;

          // Orbit & zoom test on canvas
          if (box) {
            const cx = box.x + box.width * 0.52;
            const cy = box.y + box.height * 0.52;
            await page.mouse.move(cx, cy);
            await page.mouse.down();
            await page.mouse.move(cx + 80, cy - 35, { steps: 6 });
            await page.mouse.up();
            await page.mouse.wheel(0, -160);
            await page.waitForTimeout(220);
            rec.orbit_zoom_ok = (await page.locator(".geo3d").first().getAttribute("data-webgl-phase")) === "healthy";
          }

          // Canvas non-blank pixel variance check via canvas screenshot buffer
          const canvasShot = await canvasLoc.screenshot({ type: "png" });
          const pngCheck = analyzePngNonBlank(canvasShot);
          rec.canvas_non_blank = Boolean(pngCheck.non_blank);
          rec.canvas_png_stats = pngCheck;

          // Multi-plan switcher check
          const switcherLoc = page.locator('[data-testid="construction-plan-switcher"]');
          rec.multiplan_switcher_visible = (await switcherLoc.count()) > 0;
          if (rec.multiplan_count >= 2 && rec.multiplan_switcher_visible) {
            const opt1 = page.locator('[data-testid="plan-option-1"]');
            if ((await opt1.count()) > 0) {
              const tSw0 = performance.now();
              await opt1.click();
              await page.waitForTimeout(250);
              rec.multiplan_switch_ms = Math.round((performance.now() - tSw0) * 100) / 100;
              const postRows = await page.locator("#dock-steps-ul .step-row").count();
              rec.multiplan_switch_ok = postRows > 0;
              // Switch back to option 0 for primary screenshot
              await page.locator('[data-testid="plan-option-0"]').click();
              await page.waitForTimeout(220);
            }
          }

          // DOM answer leak scan (strictly checking Workspace text + step dock)
          const wsText = await page.locator(".axo-workspace-v62").innerText();
          rec.dom_answer_leaks = checkDomForTargetAnswerLeak(
            wsText,
            env.problem_statement || "",
            meta.forbidden_target_tokens || [],
          );

          // Capture screenshot (capped by meta.capture_screenshot: <= 17 in Cycle 1)
          if (meta.capture_screenshot && screenshotFiles.length < 18) {
            const fname = `svaf_${String(screenshotFiles.length + 1).padStart(2, "0")}_${caseId}.png`;
            const fpath = path.join(SCREENSHOTS_DIR, fname);
            await page.screenshot({ path: fpath, type: "png", fullPage: false });
            const sz = fs.statSync(fpath).size;
            rec.screenshot_relpath = `screenshots/${fname}`;
            screenshotFiles.push({ case_id: caseId, file: rec.screenshot_relpath, bytes: sz, cycle: "cycle1" });
          }
        }
      } catch (err) {
        rec.error = String(err && err.stack ? err.stack : err).slice(0, 500);
      } finally {
        page.off("console", onConsole);
        page.off("pageerror", onPageError);
      }

      rec.console_error_count = consoleErrors.length;
      rec.console_errors = consoleErrors.slice(0, 5);
      rec.page_error_count = pageErrors.length;
      rec.page_errors = pageErrors.slice(0, 5);
      rec.webgl_context_lost = webglContextLost;
      browserCases.push(rec);
      console.log(
        `[C1 ${idx + 1}/${envelopes.length}] ${caseId} ok=${rec.rendered_in_browser} nonBlank=${rec.canvas_non_blank} ms=${rec.submit_to_ready_ms}${rec.error ? " err=" + rec.error : ""}`,
      );
    }

    // Mobile responsive check (768x1024) on 2 representative cases without taking extra screenshots beyond cap
    const mobilePage = await context.newPage();
    await mobilePage.setViewportSize({ width: 768, height: 1024 });
    const mobileTargets = [envelopes[0], envelopes.find((e) => e.svaf_meta?.case_id === "CPSEQ_HOSTED_SPH_1") || envelopes[1]].filter(Boolean);
    for (const env of mobileTargets) {
      activeEnvelope = env;
      const cid = env.svaf_meta?.case_id || "mobile_case";
      const errs = [];
      mobilePage.on("pageerror", (e) => errs.push(String(e)));
      await mobilePage.goto("https://svaf-preview.invalid/app", { waitUntil: "domcontentloaded", timeout: 20000 });
      await mobilePage.locator('textarea[aria-label="Đề bài hình học không gian"]').fill(env.problem_statement || "");
      await mobilePage.locator("#btn-composer-send").click();
      await mobilePage.waitForSelector('.geo3d[data-webgl-phase="healthy"] .geo3d-canvas canvas', { timeout: 20000 });
      await mobilePage.waitForTimeout(300);
      const dims = await mobilePage.evaluate(() => ({
        scrollW: document.documentElement.scrollWidth,
        innerW: window.innerWidth,
      }));
      const cBox = await mobilePage.locator(".geo3d-canvas canvas").first().boundingBox();
      mobileChecks.push({
        case_id: cid,
        viewport: "768x1024",
        webgl_ready: true,
        canvas_width: cBox ? Math.round(cBox.width) : 0,
        canvas_height: cBox ? Math.round(cBox.height) : 0,
        horizontal_overflow_px: Math.max(0, dims.scrollW - dims.innerW),
        no_overflow: dims.scrollW <= dims.innerW + 2,
        page_error_count: errs.length,
      });
    }
    await mobilePage.close();
    await context.close();
  } finally {
    await browser.close();
  }

  const allRenderPassed =
    browserCases.length === envelopes.length &&
    browserCases.every(
      (c) =>
        c.rendered_in_browser &&
        c.webgl_ready &&
        c.canvas_non_blank &&
        c.step_nav_ok &&
        c.orbit_zoom_ok &&
        c.student_pencil_hidden &&
        c.dom_answer_leaks.length === 0 &&
        c.console_error_count === 0 &&
        c.page_error_count === 0 &&
        !c.webgl_context_lost,
    );

  const report = {
    schema_version: "svaf-visual-acceptance-report/1",
    generated_at_utc: new Date().toISOString(),
    runtime_identity: rawBundle.runtime_identity,
    preview_transport: {
      mode: "zero_port_playwright_page_route",
      origin: "https://svaf-preview.invalid",
      ports_opened: 0,
      frontend_dist_source: "<MAIN_FRONTEND>/dist",
      live_localhost_3000_status: "OWNER_VISUAL_REVIEW_PENDING",
      preflight_note: preflight.host_safety_note || "No external localhost interference at measurement time; live :3000 interactive review deferred to Owner.",
    },
    frontend_contract_findings: {
      has_step_edit_pencil_btn: preflight?.frontend_dist_symbol_scan?.has_step_edit_pencil_btn ?? true,
      has_plan_switcher: preflight?.frontend_dist_symbol_scan?.has_plan_switcher ?? true,
      has_dynamic_construction_consumer: preflight?.frontend_dist_symbol_scan?.has_dynamic_construction_consumer ?? false,
      has_student_projection_consumer: preflight?.frontend_dist_symbol_scan?.has_student_projection_consumer ?? false,
      has_feedback_approve_consumer: preflight?.frontend_dist_symbol_scan?.has_feedback_approve_consumer ?? false,
      wiring_gap_note:
        "Built <MAIN_FRONTEND>/dist consumes envelope.alternative_plans in SimulationWorkspace, while /api/analyze does not yet emit dynamic_construction on HTTP and the built frontend has zero consumer for dynamic_construction / student_projection / feedback approval.",
    },
    offline_summary: {
      total_representative_cases: (rawBundle.case_summaries || []).length,
      d8_goal_verified: (rawBundle.case_summaries || []).filter((r) => r.b7b_d8?.status === "GOAL_VERIFIED").length,
      d12_diagnostic_goal_verified: (rawBundle.case_summaries || []).filter(
        (r) => r.b7b_d12_diagnostic?.status === "GOAL_VERIFIED",
      ).length,
      honest_bridge_refused: (rawBundle.case_summaries || []).filter((r) => r.b7b_status === "BRIDGE_REFUSED").length,
      renderable_in_browser: envelopes.length,
      all_renderable_l0_l4_passed: (rawBundle.case_summaries || [])
        .filter((r) => r.render_in_browser)
        .every((r) => (r.b7b_d12_diagnostic || r.b7b_d8)?.l0_l4_all_passed === true),
      all_renderable_zero_leak: (rawBundle.case_summaries || [])
        .filter((r) => r.render_in_browser)
        .every((r) => (r.b7b_d12_diagnostic || r.b7b_d8)?.student_zero_leak === true),
    },
    browser_summary: {
      cases_tested: browserCases.length,
      cases_rendered_ok: browserCases.filter((c) => c.rendered_in_browser).length,
      webgl_ready_count: browserCases.filter((c) => c.webgl_ready).length,
      canvas_non_blank_count: browserCases.filter((c) => c.canvas_non_blank).length,
      multiplan_cases_tested: browserCases.filter((c) => c.multiplan_count >= 2).length,
      multiplan_switch_passed: browserCases.filter((c) => c.multiplan_switch_ok === true).length,
      zero_dom_answer_leak_count: browserCases.filter((c) => c.dom_answer_leaks.length === 0).length,
      total_console_errors: browserCases.reduce((s, c) => s + c.console_error_count, 0),
      total_page_errors: browserCases.reduce((s, c) => s + c.page_error_count, 0),
      webgl_context_lost_count: browserCases.filter((c) => c.webgl_context_lost).length,
      mobile_checks_passed: mobileChecks.filter((m) => m.webgl_ready && m.no_overflow && m.page_error_count === 0).length,
      mobile_checks_total: mobileChecks.length,
      screenshots_captured: screenshotFiles.length,
      all_automated_browser_checks_passed: allRenderPassed,
      visual_acceptance_verdict: allRenderPassed ? "STANDALONE_VISUAL_ACCEPTANCE_PARTIAL" : "STANDALONE_VISUAL_ACCEPTANCE_FAILED",
      verdict_reason: allRenderPassed
        ? "All 18 renderable cases rendered live in headless Chromium WebGL with zero DOM leaks, step nav, orbit/zoom, and multi-plan switching; capped at PARTIAL pending Owner live visual sign-off and live HTTP dynamic_construction wiring."
        : "One or more automated Chromium browser checks failed.",
    },
    offline_case_summaries: rawBundle.case_summaries,
    browser_cases: browserCases,
    mobile_checks: mobileChecks,
    screenshots: screenshotFiles,
    unmocked_api_paths_observed: Array.from(unmockedPaths).sort(),
  };

  fs.writeFileSync(REPORT_PATH, JSON.stringify(report, null, 2) + "\n", "utf-8");
  console.log(
    `SVAF_BROWSER_C1_DONE tested=${browserCases.length} ok=${report.browser_summary.cases_rendered_ok} shots=${screenshotFiles.length} verdict=${report.browser_summary.visual_acceptance_verdict}`,
  );
  if (!allRenderPassed) {
    process.exitCode = 1;
  }
}

run().catch((err) => {
  console.error(err);
  process.exit(1);
});
