import fs from "node:fs";
import { createRequire } from "node:module";
import path from "node:path";

const WT2 = path.resolve(path.dirname(new URL(import.meta.url).pathname.replace(/^\/([A-Za-z]:)/, "$1")), "../../../../../..");
const requireFromFrontend = createRequire(path.join(WT2, "frontend/package.json"));
const { chromium } = requireFromFrontend("playwright");
const RUN_DIR = path.join(WT2, "docs/evaluation/geometry/runs/dynamic-construction-quality-closure");
const SCREENSHOTS_DIR = path.join(RUN_DIR, "screenshots");
const DIST_DIR = path.join(WT2, "frontend/dist");
const CASES_FILE = "D:\\tmp\\axo-session2-browser-cases.json";

fs.mkdirSync(SCREENSHOTS_DIR, { recursive: true });

const MIME = {
  ".html": "text/html; charset=utf-8",
  ".js": "application/javascript; charset=utf-8",
  ".mjs": "application/javascript; charset=utf-8",
  ".css": "text/css; charset=utf-8",
  ".svg": "image/svg+xml",
  ".png": "image/png",
  ".json": "application/json; charset=utf-8",
  ".woff2": "font/woff2",
};

const MACHINE_ID_RE = /\b[A-Za-z][A-Za-z0-9]*_[A-Za-z0-9_]+\b/;
const DOUBLED_NOUNS = ["tâm tâm", "trung điểm trung điểm", "mặt phẳng mặt phẳng", "giao tuyến giao tuyến"];

async function run() {
  const cases = JSON.parse(fs.readFileSync(CASES_FILE, "utf-8"));
  const caseMap = new Map(cases.map((c) => [c.problem_text.trim(), c]));

  const browser = await chromium.launch({
    headless: true,
    args: ["--use-gl=angle", "--use-angle=swiftshader", "--enable-unsafe-swiftshader"],
  });

  const caseResults = [];
  const syncRows = [];
  const viewportResults = [];

  try {
    const context = await browser.newContext({ viewport: { width: 1920, height: 1080 } });
    const page = await context.newPage();

    let currentMockResponse = null;
    const pageErrors = [];
    const consoleErrors = [];
    page.on("pageerror", (e) => pageErrors.push(String(e)));
    page.on("console", (msg) => {
      if (msg.type() === "error") consoleErrors.push(msg.text());
    });

    await page.route("http://axo.local/**", async (route) => {
      const req = route.request();
      const urlObj = new URL(req.url());
      const pathname = urlObj.pathname;

      if (pathname === "/api/auth/me" || pathname.startsWith("/api/auth/")) {
        await route.fulfill({ status: 200, contentType: "application/json", body: '{"user":null}' });
        return;
      }
      if (pathname === "/api/health") {
        await route.fulfill({ status: 200, contentType: "application/json", body: '{"ok":true,"hasKey":false}' });
        return;
      }
      if (pathname === "/api/analyze") {
        if (currentMockResponse) {
          await route.fulfill({ status: 200, contentType: "application/json", body: JSON.stringify(currentMockResponse) });
        } else {
          await route.fulfill({ status: 400, contentType: "application/json", body: '{"error":"no mock"}' });
        }
        return;
      }

      const rel = pathname === "/" || pathname === "/app" ? "index.html" : pathname.replace(/^\/+/, "");
      let filePath = path.join(DIST_DIR, rel);
      if (!fs.existsSync(filePath) || fs.statSync(filePath).isDirectory()) {
        filePath = path.join(DIST_DIR, "index.html");
      }
      const ext = path.extname(filePath).toLowerCase();
      await route.fulfill({
        status: 200,
        contentType: MIME[ext] || "application/octet-stream",
        body: fs.readFileSync(filePath),
      });
    });

    await page.goto("http://axo.local/app", { waitUntil: "domcontentloaded" });

    for (let idx = 0; idx < cases.length; idx++) {
      const c = cases[idx];
      currentMockResponse = c.response;
      pageErrors.length = 0;
      consoleErrors.length = 0;

      // Ensure we are on composer (click + / new problem if already in workspace)
      const hasAddBtn = await page.locator("#btn-header-change-prob").count();
      if (idx > 0 && hasAddBtn > 0) {
        await page.locator("#btn-header-change-prob").click();
      }
      await page.waitForSelector("#composer-input, #home-problem-input", { timeout: 10000 });
      const input = page.locator("#composer-input, #home-problem-input").first();
      await input.fill(c.problem_text);
      await page.locator("#btn-composer-send").click();

      await page.waitForSelector("#ws-dock", { timeout: 15000 });
      await page.waitForSelector(".geo3d-canvas canvas", { timeout: 15000 });
      await page.waitForTimeout(250);

      const expectedPlans = c.response.envelope?.alternative_plans || [];
      const planChecks = [];
      const loopCount = Math.max(1, Math.min(expectedPlans.length, 3));

      for (let pIdx = 0; pIdx < loopCount; pIdx++) {
        if (expectedPlans.length >= 2) {
          const opt = page.locator(`[data-testid="plan-option-${pIdx}"]`);
          await opt.waitFor({ state: "visible", timeout: 5000 });
          await opt.click();
          await page.waitForTimeout(150);
        }

        const expectedPlan = expectedPlans[pIdx];
        const expectedSteps = expectedPlan?.scene3d?.formation?.steps?.length ?? 0;

        // Read badge text, stepper counter, dock step count, canvas box
        const metrics = await page.evaluate((pi) => {
          const badge = document.querySelector(`[data-testid="plan-option-${pi}"]`)?.textContent || "";
          const paText = document.querySelector("#playback-pa-box")?.textContent || "";
          const dockSteps = Array.from(document.querySelectorAll("#dock-steps-ul li")).map((li) => li.textContent || "");
          const canvas = document.querySelector(".geo3d-canvas canvas");
          const cRect = canvas ? canvas.getBoundingClientRect() : null;
          return { badge, paText, dockSteps, canvasW: cRect?.width || 0, canvasH: cRect?.height || 0 };
        }, pIdx);

        const paMatch = metrics.paText.match(/Bước\s+\d+\/(\d+)/);
        const paTotal = paMatch ? Number(paMatch[1]) : -1;
        const badgeMatch = metrics.badge.match(/(\d+)\s+bước/);
        const badgeSteps = badgeMatch ? Number(badgeMatch[1]) : expectedSteps;
        const delta = Math.abs(expectedSteps - paTotal) + Math.abs(badgeSteps - paTotal) + Math.abs(metrics.dockSteps.length - expectedSteps);

        const stepTextJoined = metrics.dockSteps.join("\n");
        const hasMachineLeak = MACHINE_ID_RE.test(stepTextJoined);
        const hasDoubledNoun = DOUBLED_NOUNS.some((bad) => stepTextJoined.toLowerCase().includes(bad));

        // Step through one next step button if possible
        const nextBtn = page.locator('button[aria-label="Bước sau"]');
        if (await nextBtn.isEnabled().catch(() => false)) {
          await nextBtn.click();
          await page.waitForTimeout(100);
        }

        planChecks.push({
          plan_index: pIdx,
          method_label: expectedPlan?.method_label || null,
          badge_text: metrics.badge.trim(),
          expected_steps: expectedSteps,
          stepper_total: paTotal,
          dock_steps_count: metrics.dockSteps.length,
          badge_steps: badgeSteps,
          delta,
          canvas_size: [Math.round(metrics.canvasW), Math.round(metrics.canvasH)],
          machine_leak: hasMachineLeak,
          doubled_noun: hasDoubledNoun,
        });
        syncRows.push({
          case_id: c.id,
          plan_index: pIdx,
          expected_steps: expectedSteps,
          badge_steps: badgeSteps,
          stepper_total: paTotal,
          dock_steps_count: metrics.dockSteps.length,
          delta,
        });
      }

      if (c.id === "cs_rect") {
        await page.screenshot({ path: path.join(SCREENSHOTS_DIR, "case_cs_rect_1920x1080.png") });
      } else if (c.id === "sec_mnp") {
        await page.screenshot({ path: path.join(SCREENSHOTS_DIR, "case_sec_mnp_1920x1080.png") });
      } else if (c.id === "dihedral_perp") {
        await page.screenshot({ path: path.join(SCREENSHOTS_DIR, "case_dihedral_1920x1080.png") });
      }

      const ok = pageErrors.length === 0
        && consoleErrors.length === 0
        && planChecks.every((pc) => pc.delta === 0 && pc.canvas_size[0] > 100 && pc.canvas_size[1] > 100 && !pc.machine_leak && !pc.doubled_noun);

      caseResults.push({
        id: c.id,
        passed: ok,
        page_errors: [...pageErrors],
        console_errors: [...consoleErrors],
        plans: planChecks,
      });
    }

    // Responsive viewports: 1366x768, 768x1024, 390x844
    currentMockResponse = cases[0].response; // cs_rect (3 plans with Switcher)
    for (const vp of [
      { name: "desktop_1366x768", width: 1366, height: 768 },
      { name: "tablet_768x1024", width: 768, height: 1024 },
      { name: "mobile_390x844", width: 390, height: 844 },
    ]) {
      const vpCtx = await browser.newContext({ viewport: { width: vp.width, height: vp.height } });
      const vpPage = await vpCtx.newPage();
      const vpPageErrors = [];
      vpPage.on("pageerror", (e) => vpPageErrors.push(String(e)));

      await vpPage.route("http://axo.local/**", async (route) => {
        const pathname = new URL(route.request().url()).pathname;
        if (pathname.startsWith("/api/auth/")) {
          await route.fulfill({ status: 200, contentType: "application/json", body: '{"user":null}' });
          return;
        }
        if (pathname === "/api/health") {
          await route.fulfill({ status: 200, contentType: "application/json", body: '{"ok":true,"hasKey":false}' });
          return;
        }
        if (pathname === "/api/analyze") {
          await route.fulfill({ status: 200, contentType: "application/json", body: JSON.stringify(currentMockResponse) });
          return;
        }
        const rel = pathname === "/" || pathname === "/app" ? "index.html" : pathname.replace(/^\/+/, "");
        let filePath = path.join(DIST_DIR, rel);
        if (!fs.existsSync(filePath) || fs.statSync(filePath).isDirectory()) {
          filePath = path.join(DIST_DIR, "index.html");
        }
        const ext = path.extname(filePath).toLowerCase();
        await route.fulfill({ status: 200, contentType: MIME[ext] || "application/octet-stream", body: fs.readFileSync(filePath) });
      });

      await vpPage.goto("http://axo.local/app", { waitUntil: "domcontentloaded" });
      await vpPage.waitForSelector("#composer-input, #home-problem-input", { timeout: 10000 });
      await vpPage.locator("#composer-input, #home-problem-input").first().fill(cases[0].problem_text);
      await vpPage.locator("#btn-composer-send").click();
      await vpPage.waitForSelector(".geo3d-canvas canvas", { timeout: 15000 });
      await vpPage.waitForTimeout(300);

      await vpPage.screenshot({ path: path.join(SCREENSHOTS_DIR, `${vp.name}.png`) });

      const newProbBtn = vpPage.locator('#btn-header-change-prob[aria-label="Bài toán mới"]');
      const btnBox = await newProbBtn.boundingBox();
      const switcherBox = await vpPage.locator('[data-testid="construction-plan-switcher"]').boundingBox();
      const docMetrics = await vpPage.evaluate(() => ({
        scrollWidth: document.documentElement.scrollWidth,
        innerWidth: window.innerWidth,
      }));

      let mobileTapOpened = false;
      if (btnBox && btnBox.width >= 24 && btnBox.height >= 24 && btnBox.x >= 0 && btnBox.x + btnBox.width <= vp.width) {
        await newProbBtn.click();
        await vpPage.waitForSelector("#composer-input, #home-problem-input", { timeout: 5000 });
        mobileTapOpened = (await vpPage.locator("#composer-input, #home-problem-input").count()) > 0;
        if (vp.name === "mobile_390x844") {
          await vpPage.screenshot({ path: path.join(SCREENSHOTS_DIR, "mobile_390x844_new_problem_opened.png") });
        }
      }

      viewportResults.push({
        viewport: vp.name,
        width: vp.width,
        height: vp.height,
        page_errors: vpPageErrors,
        new_problem_btn_box: btnBox,
        new_problem_tap_target_ge_32: Boolean(btnBox && btnBox.width >= 32 && btnBox.height >= 32),
        new_problem_tap_opened_composer: mobileTapOpened,
        switcher_visible: Boolean(switcherBox && switcherBox.width > 0 && switcherBox.height > 0),
        horizontal_overflow_px: Math.max(0, docMetrics.scrollWidth - docMetrics.innerWidth),
      });
      await vpCtx.close();
    }
  } finally {
    await browser.close();
  }

  const allCasesPassed = caseResults.every((c) => c.passed);
  const allSyncZero = syncRows.every((r) => r.delta === 0);
  const mobileRow = viewportResults.find((v) => v.viewport === "mobile_390x844");
  const mobileOk = Boolean(
    mobileRow
      && mobileRow.page_errors.length === 0
      && mobileRow.new_problem_tap_target_ge_32
      && mobileRow.new_problem_tap_opened_composer,
  );

  const browserReport = {
    schema_version: "frontend-browser-acceptance/1",
    execution_mode: "ZERO_PORT_OFFLINE_PLAYWRIGHT_MOCKED_API",
    not_live_http_product_acceptance: true,
    total_cases: caseResults.length,
    passed_cases: caseResults.filter((c) => c.passed).length,
    failed_cases: caseResults.filter((c) => !c.passed).map((c) => c.id),
    all_cases_passed: allCasesPassed,
    mobile_390x844_acceptance: mobileOk ? "PASS" : "FAIL",
    viewports: viewportResults,
    cases: caseResults,
  };

  const syncReport = {
    schema_version: "step-scene3d-synchronization/1",
    total_checked_plans: syncRows.length,
    zero_delta_count: syncRows.filter((r) => r.delta === 0).length,
    max_delta: syncRows.reduce((m, r) => Math.max(m, r.delta), 0),
    all_zero_delta: allSyncZero,
    rows: syncRows,
  };

  fs.writeFileSync(path.join(RUN_DIR, "FRONTEND_BROWSER_ACCEPTANCE.json"), JSON.stringify(browserReport, null, 2), "utf-8");
  fs.writeFileSync(path.join(RUN_DIR, "STEP_SCENE3D_SYNCHRONIZATION_REPORT.json"), JSON.stringify(syncReport, null, 2), "utf-8");
  console.log(`BROWSER_ACCEPTANCE passed=${browserReport.passed_cases}/${browserReport.total_cases} max_delta=${syncReport.max_delta} mobile=${browserReport.mobile_390x844_acceptance}`);
  if (!allCasesPassed || !allSyncZero || !mobileOk) {
    process.exitCode = 1;
  }
}

run().catch((err) => {
  console.error(err);
  process.exit(1);
});
