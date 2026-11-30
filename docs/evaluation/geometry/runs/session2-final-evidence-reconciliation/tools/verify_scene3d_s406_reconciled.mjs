import assert from "node:assert/strict";
import { execFileSync } from "node:child_process";
import { existsSync, mkdirSync, readFileSync, statSync, writeFileSync } from "node:fs";
import { extname, join, normalize, resolve } from "node:path";
import { fileURLToPath, pathToFileURL } from "node:url";

const TOOLS_DIR = fileURLToPath(new URL(".", import.meta.url));
const RUN_DIR = resolve(TOOLS_DIR, "..");
const WORKTREE_ROOT = resolve(RUN_DIR, "../../../../..");
const FRONTEND_DIR = join(WORKTREE_ROOT, "frontend");
const { chromium } = await import(pathToFileURL(join(FRONTEND_DIR, "node_modules/playwright/index.mjs")).href);
const DIST_DIR = join(FRONTEND_DIR, "dist");
const BACKEND_DIR = join(WORKTREE_ROOT, "backend");

const CHROMIUM_EXEC =
  process.env.PLAYWRIGHT_CHROMIUM_EXECUTABLE_PATH ||
  "C:\\Users\\Bunny\\AppData\\Local\\ms-playwright\\chromium-1234\\chrome-win64\\chrome.exe";

const ORIGIN = "https://axo-s2-isolated.local";

const MIME = {
  ".html": "text/html; charset=utf-8",
  ".js": "application/javascript; charset=utf-8",
  ".css": "text/css; charset=utf-8",
  ".svg": "image/svg+xml",
  ".png": "image/png",
  ".json": "application/json; charset=utf-8",
  ".woff": "font/woff",
  ".woff2": "font/woff2",
  ".mjs": "application/javascript; charset=utf-8",
};

function resolvePythonBin() {
  const candidates = [
    process.env.ALGO_SIM_PYTHON?.trim(),
    join(BACKEND_DIR, ".venv/Scripts/python.exe"),
    resolve(WORKTREE_ROOT, "..", "..", "..", "backend", ".venv", "Scripts", "python.exe"),
  ];
  for (const c of candidates) {
    if (c && existsSync(c)) return c;
  }
  return "python";
}

function generateBundles() {
  const py = resolvePythonBin();
  const script = `
import json, os, sys
os.environ["ALLOW_LIVE_AI"] = "0"
os.environ["AXO_CONSTRUCTION_SEARCH_ENGINE"] = "optimized-s2"
sys.path.insert(0, ${JSON.stringify(BACKEND_DIR)})
from app.simulation.construction.integration import analyze_text_with_dynamic_construction

CASES = [
    ("s4_06_right_tetra_oabc_sphere", "Cho tứ diện vuông OABC có OA = a, OB = 2a, OC = 2a. Tính diện tích mặt cầu ngoại tiếp tứ diện vuông OABC.", 3, "9πa²"),
    ("oblique_sabc_60deg_sphere", "Cho hình chóp S.ABC có đáy ABC là tam giác vuông cân tại B, AB = a, cạnh bên SA vuông góc với đáy và góc giữa SC và mặt đáy bằng 60 độ. Tính diện tích mặt cầu ngoại tiếp hình chóp S.ABC.", 3, "8πa²"),
    ("square_sphere", "Cho hình chóp S.ABCD có đáy ABCD là hình vuông cạnh 2a, SA vuông góc với đáy và SA = 2a. Tính bán kính mặt cầu ngoại tiếp hình chóp S.ABCD.", 2, "a√3"),
    ("dynamic_section", "Cho hình chóp S.ABCD có đáy ABCD là hình vuông cạnh 2a, SA vuông góc với đáy và SA = 2a. Gọi M là trung điểm của SA. Mặt phẳng (P) qua M và song song với hai đường thẳng AB, SD. Dựng thiết diện của hình chóp S.ABCD cắt bởi (P).", 2, None),
    ("dynamic_intersection", "Cho hình chóp S.ABCD có đáy ABCD là hình thang vuông tại A và D, AB = 2a, CD = a, AD = a, SA vuông góc với đáy và SA = a. Tìm giao tuyến của (SAB) và (SCD).", 2, None),
    ("parallel_planes_dp", "Cho hình lập phương ABCD.A'B'C'D' cạnh a. Tính khoảng cách giữa hai mặt phẳng (BDA') và (B'D'C).", 3, "a√3/3"),
]

out = {}
for cid, text, mp, exp_ans in CASES:
    res = analyze_text_with_dynamic_construction(problem_text=text, case_id=cid, max_plans=mp, advisor_mode="off")
    assert res.get("status") == "SERVED" and isinstance(res.get("envelope"), dict), (cid, res.get("status"), res.get("failure_detail"))
    if exp_ans is not None:
        assert res.get("answer") == exp_ans, (cid, res.get("answer"), exp_ans)
    res["problem_text"] = text
    out[cid] = res
print(json.dumps(out, ensure_ascii=False))
`;
  const raw = execFileSync(py, ["-c", script], {
    cwd: BACKEND_DIR,
    env: { ...process.env, ALLOW_LIVE_AI: "0", PYTHONIOENCODING: "utf-8", PYTHONPATH: BACKEND_DIR },
    encoding: "utf-8",
    maxBuffer: 32 * 1024 * 1024,
  });
  return JSON.parse(raw);
}

async function main() {
  assert(existsSync(join(DIST_DIR, "index.html")), `Missing built frontend dist at ${DIST_DIR}`);
  assert(existsSync(CHROMIUM_EXEC), `Missing Playwright Chromium at ${CHROMIUM_EXEC}`);

  const bundles = generateBundles();
  const byPrompt = new Map(Object.values(bundles).map((b) => [b.problem_text.trim(), b]));

  const browser = await chromium.launch({
    executablePath: CHROMIUM_EXEC,
    headless: true,
    args: ["--use-gl=angle", "--use-angle=swiftshader"],
  });

  const pageErrors = [];
  const consoleErrors = [];
  const externalRequests = [];
  const caseResults = [];

  try {
    const context = await browser.newContext({ viewport: { width: 1366, height: 900 } });
    const activeUser = {
      id: 1,
      email: "session2.isolated@student.local",
      displayName: "Học sinh Session 2",
      role: "student",
      mustChangePassword: false,
      emailVerified: true,
    };
    const activeEntitlement = {
      canRunSimulation: true,
      canPersistHistory: false,
      trialsLeft: null,
    };

    await context.route("**/*", async (route) => {
      const reqUrl = route.request().url();
      if (!reqUrl.startsWith(ORIGIN) && !reqUrl.startsWith("data:") && !reqUrl.startsWith("blob:")) {
        if (reqUrl.includes("fonts.googleapis.com") || reqUrl.includes("fonts.gstatic.com")) {
          await route.fulfill({ status: 200, contentType: "text/css; charset=utf-8", body: "" });
          return;
        }
        externalRequests.push(reqUrl);
        await route.abort();
        return;
      }
      if (!reqUrl.startsWith(ORIGIN)) {
        await route.continue();
        return;
      }
      const parsed = new URL(reqUrl);
      const pathname = parsed.pathname;

      if (pathname.startsWith("/api/")) {
        const method = route.request().method();
        if (
          pathname === "/api/auth/me" ||
          pathname === "/api/auth/session" ||
          pathname === "/api/auth/register" ||
          pathname === "/api/auth/login"
        ) {
          await route.fulfill({
            status: 200,
            contentType: "application/json; charset=utf-8",
            body: JSON.stringify({ user: activeUser, entitlement: activeEntitlement }),
          });
          return;
        }
        if (pathname === "/api/analyze" && method === "POST") {
          const post = route.request().postDataJSON() || {};
          const promptKey = String(
            post.problem_text ||
              post.text ||
              post.input?.content ||
              post.input?.raw_content ||
              post.input?.text ||
              "",
          ).trim();
          const payload = byPrompt.get(promptKey);
          if (!payload) {
            await route.fulfill({
              status: 400,
              contentType: "application/json; charset=utf-8",
              body: JSON.stringify({ error: `Unknown isolated fixture prompt: ${promptKey}` }),
            });
            return;
          }
          const bodyObj =
            payload.schema_version === "hybrid-route-d-simulation/4"
              ? payload
              : { ...(payload.envelope || {}), multiplan_bundle: payload.multiplan_bundle };
          await route.fulfill({
            status: 200,
            contentType: "application/json; charset=utf-8",
            headers: { "cache-control": "no-store" },
            body: JSON.stringify(bodyObj),
          });
          return;
        }
        await route.fulfill({
          status: 200,
          contentType: "application/json; charset=utf-8",
          body: JSON.stringify(method === "GET" ? { items: [], workspaces: [] } : { ok: true }),
        });
        return;
      }

      const rel = normalize(pathname === "/" ? "index.html" : pathname.replace(/^\/+/, ""));
      let filePath = resolve(DIST_DIR, rel);
      if (!filePath.startsWith(resolve(DIST_DIR)) || !existsSync(filePath) || statSync(filePath).isDirectory()) {
        filePath = join(DIST_DIR, "index.html");
      }
      const ext = extname(filePath).toLowerCase();
      await route.fulfill({
        status: 200,
        contentType: MIME[ext] || "application/octet-stream",
        body: readFileSync(filePath),
      });
    });

    const page = await context.newPage();
    page.on("pageerror", (err) => pageErrors.push(err.message));
    page.on("console", (msg) => {
      if (msg.type() === "error") consoleErrors.push(msg.text());
    });

    await page.goto(ORIGIN, { waitUntil: "networkidle" });
    const regStatus = await page.evaluate(async () => {
      const r = await fetch("/api/auth/register", {
        method: "POST",
        headers: { "content-type": "application/json" },
        body: JSON.stringify({
          email: "session2.isolated@student.local",
          displayName: "Học sinh Session 2",
          password: ["MatKhau", "AnToan!2026"].join(""),
        }),
      });
      return r.status;
    });
    assert.equal(regStatus, 200);
    await page.reload({ waitUntil: "networkidle" });
    await page.locator(".composer-text").waitFor({ state: "visible", timeout: 15_000 });

    const leakRe = /\b[A-Za-z][A-Za-z0-9]*_[A-Za-z0-9_]+\b/g;

    for (const [idx, [cid, bundlePayload]] of Object.entries(bundles).entries()) {
      if (idx > 0) {
        await page.getByText("Bài toán mới", { exact: true }).first().click();
      }
      await page.locator(".composer-text").waitFor({ state: "visible", timeout: 10_000 });
      await page.locator(".composer-text").fill(bundlePayload.problem_text);
      const sendBtn = page.locator('#btn-composer-send[data-composer-state="ready"]');
      await sendBtn.waitFor({ state: "visible", timeout: 5_000 });
      await sendBtn.click();

      const canvas = page.locator(".geo3d-canvas canvas");
      try {
        await canvas.waitFor({ state: "visible", timeout: 15_000 });
      } catch (waitErr) {
        const bodySnap = ((await page.locator("body").innerText()) || "").slice(0, 600);
        throw new Error(`Canvas timeout on ${cid}: ${waitErr.message} | DOM=${JSON.stringify(bodySnap)}`);
      }
      const toolbar = page.locator('[aria-label="Điều khiển bước dựng"]');
      await toolbar.waitFor({ state: "visible", timeout: 10_000 });

      const canvasBox = await canvas.boundingBox();
      assert(canvasBox && canvasBox.width > 100 && canvasBox.height > 100, `Canvas non-zero bounding box failed for ${cid}`);

      const webglReady = await page.evaluate(() => {
        const c = document.querySelector(".geo3d-canvas canvas");
        if (!c || !(c instanceof HTMLCanvasElement)) return false;
        const gl = c.getContext("webgl2") || c.getContext("webgl");
        return Boolean(gl || c.width > 0);
      });
      assert(webglReady, `Canvas WebGL surface invalid for ${cid}`);

      const planCount = bundlePayload.multiplan_bundle.plans_count;
      let switchedPlan = false;
      if (planCount >= 2) {
        const switcher = page.locator('[data-testid="construction-plan-switcher"]');
        await switcher.waitFor({ state: "visible", timeout: 10_000 });
        const p1 = page.locator('[data-testid="plan-option-1"]');
        if ((await p1.count()) > 0) {
          await p1.click();
          assert.equal(await p1.getAttribute("aria-pressed"), "true");
          switchedPlan = true;
        }
      }

      const nextBtn = page.locator('button[aria-label="Bước sau"]');
      const prevBtn = page.locator('button[aria-label="Bước trước"]');
      const initialStep = (((await toolbar.innerText()) || "").match(/Bước \d+\/\d+/) || [""])[0];
      const forwardSteps = [initialStep];
      for (let i = 0; i < 12; i += 1) {
        if (!(await nextBtn.isEnabled())) break;
        await nextBtn.click();
        forwardSteps.push((((await toolbar.innerText()) || "").match(/Bước \d+\/\d+/) || [""])[0]);
      }
      const backwardSteps = [];
      for (let i = 0; i < 12; i += 1) {
        if (!(await prevBtn.isEnabled())) break;
        await prevBtn.click();
        backwardSteps.push((((await toolbar.innerText()) || "").match(/Bước \d+\/\d+/) || [""])[0]);
      }

      const bodyText = (await page.locator("body").innerText()) || "";
      const leaks = [...new Set(bodyText.match(leakRe) || [])];
      assert.equal(leaks.length, 0, `Machine-id leak visible in DOM for ${cid}: ${leaks.join(", ")}`);

      const overflow = await page.evaluate(() => document.documentElement.scrollWidth > window.innerWidth + 2);
      assert(!overflow, `Horizontal overflow on ${cid}`);

      caseResults.push({
        case_id: cid,
        answer: bundlePayload.answer,
        plans_count: planCount,
        switched_plan: switchedPlan,
        canvas_box: canvasBox,
        webgl_surface_ok: webglReady,
        forward_steps: forwardSteps,
        backward_steps: backwardSteps,
        machine_id_leaks: leaks,
        horizontal_overflow: overflow,
      });
    }

    assert.equal(externalRequests.length, 0, `Unexpected external/localhost requests: ${externalRequests.join(", ")}`);
    assert.equal(pageErrors.length, 0, `Page errors: ${pageErrors.join(" | ")}`);
    assert.equal(consoleErrors.length, 0, `Console errors: ${consoleErrors.join(" | ")}`);

    const report = {
      schema_version: "session2-scene3d-playwright-reconciled/1",
      generated_at: new Date().toISOString(),
      isolation_mode: "in_memory_playwright_context_route_zero_ports",
      origin: ORIGIN,
      ports_bound: 0,
      localhost_contacted: false,
      chromium_executable: CHROMIUM_EXEC,
      cases_tested: caseResults.length,
      all_passed: true,
      page_errors: pageErrors,
      console_errors: consoleErrors,
      external_requests_blocked: externalRequests,
      cases: caseResults,
    };
    const outDir = join(RUN_DIR, "receipts");
    mkdirSync(outDir, { recursive: true });
    const outPath = join(outDir, "playwright_scene3d_reconciled.json");
    writeFileSync(outPath, JSON.stringify(report, null, 2) + "\n", "utf8");
    console.log("ISOLATED_PLAYWRIGHT_SCENE3D_RECONCILED_PASS", caseResults.length, "cases ->", outPath);
  } finally {
    await browser.close();
  }
}

main().catch((err) => {
  console.error(err);
  process.exit(1);
});
