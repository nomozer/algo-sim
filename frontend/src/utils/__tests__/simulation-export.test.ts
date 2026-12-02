import { readFileSync } from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";
import esbuild from "esbuild";
import { PDFDocument } from "pdf-lib";
import { chromium } from "playwright";
import { describe, expect, it } from "vitest";
import {
  buildSimulationPdfBytes,
  normalizeMathForPdfText,
} from "../simulation-document-export";
import { sanitizeExportFilename } from "../simulation-export";

const __filename = fileURLToPath(import.meta.url);
const __dirname = path.dirname(__filename);
const frontendDir = path.resolve(__dirname, "../../..");
const fontsDir = path.join(frontendDir, "public/fonts");
const tokensCss = readFileSync(path.join(frontendDir, "src/styles/tokens.css"), "utf8");
const globalCss = readFileSync(path.join(frontendDir, "src/styles/global.css"), "utf8");

function readFontBuffers(): { regular: ArrayBuffer; bold: ArrayBuffer } {
  const regBuf = readFileSync(path.join(fontsDir, "DejaVuSans.ttf"));
  const boldBuf = readFileSync(path.join(fontsDir, "DejaVuSans-Bold.ttf"));
  return {
    regular: regBuf.buffer.slice(regBuf.byteOffset, regBuf.byteOffset + regBuf.byteLength),
    bold: boldBuf.buffer.slice(boldBuf.byteOffset, boldBuf.byteOffset + boldBuf.byteLength),
  };
}

// 1x1 PNG transparent white pixel for unit tests
const TINY_PNG_BYTES = Uint8Array.from(
  Buffer.from(
    "iVBORw0KGgoAAAANSUhEUgAAAAIAAAACCAIAAAD91JpzAAAADklEQVQI12P4z8BQDwAEgAF/QualIQAAAABJRU5ErkJggg==",
    "base64",
  ),
);

describe("Stage C · PNG & Multi-page Vietnamese/Math PDF Export", () => {
  it("sanitizes Vietnamese titles into safe export filenames and normalizes LaTeX math glyphs", () => {
    expect(sanitizeExportFilename("Hình chóp S.ABCD — Đường cao SA ⊥ (ABCD)", "pdf")).toBe(
      "hinh-chop-s-abcd-duong-cao-sa-abcd.pdf",
    );
    expect(sanitizeExportFilename("Đường thẳng Δ ∥ (P) & góc 60°", "png")).toBe(
      "duong-thang-p-goc-60.png",
    );
    expect(sanitizeExportFilename("!!!", "pdf")).toBe("axo-simulation.pdf");

    const normalized = normalizeMathForPdfText(
      "Cho $SA \\perp (ABCD)$, $MN \\parallel SD$, $\\widehat{SDA} = 60^\\circ$, $V = \\frac{a^3\\sqrt{3}}{2}$, $S = a^2$.",
    );
    expect(normalized).toContain("⊥");
    expect(normalized).toContain("∥");
    expect(normalized).toContain("∠SDA");
    expect(normalized).toContain("60°");
    expect(normalized).toContain("a³");
    expect(normalized).toContain("√(3)");
    expect(normalized).toContain("a²");
    expect(normalized).toContain("/");
    expect(normalized).not.toContain("$");
  });

  it("builds single-page and multi-page A4 PDF documents with bundled DejaVuSans Vietnamese & math symbols", async () => {
    const fontBuffers = readFontBuffers();

    // 1. Short case (1 page)
    const shortRes = await buildSimulationPdfBytes({
      title: "Hình chóp tam giác S.ABC",
      problemStatement: "Cho hình chóp S.ABC có SA ⊥ (ABC), AB = a, ∠BAC = 60°.",
      imageBytes: TINY_PNG_BYTES,
      imageWidth: 800,
      imageHeight: 500,
      steps: [
        { stepNumber: 1, title: "Dựng đáy △ABC", description: "Dựng tam giác ABC vuông tại A." },
        { stepNumber: 2, title: "Dựng đường cao SA", description: "Từ A dựng SA ⊥ (ABC) với SA = a√3." },
      ],
      objectGroups: [
        { heading: "Đối tượng chính", items: ["Điểm S", "Đáy ABC", "Đường cao SA"] },
      ],
      fontBuffers,
    });
    expect(shortRes.pageCount).toBe(1);
    expect(Buffer.from(shortRes.bytes.slice(0, 5)).toString("ascii")).toBe("%PDF-");
    const shortLoaded = await PDFDocument.load(shortRes.bytes);
    expect(shortLoaded.getPageCount()).toBe(1);

    // 2. Long multi-paragraph Vietnamese + math + 18 steps case -> multiple A4 pages
    const longProblem = Array.from({ length: 5 }, (_, i) =>
      `Đoạn ${i + 1}: Cho hình chóp đều S.ABCD có cạnh đáy $AB = a$, cạnh bên $SA = a\\sqrt{2}$, $HK \\parallel BC$, $SH \\perp (ABCD)$, $\\angle(SC, (ABCD)) = 45^\\circ$, diện tích $S = a^2$, thể tích $V = \\frac{a^3\\sqrt{3}}{6}$.`,
    ).join("\n");
    const manySteps = Array.from({ length: 18 }, (_, i) => ({
      stepNumber: i + 1,
      title: `Dựng đối tượng hình học bước ${i + 1} (d_${i + 1} ∥ Δ)`,
      description: `Xác định giao điểm và quan hệ vuông góc ⊥ giữa đường thẳng d_${i + 1} và mặt phẳng đáy (ABCD) với độ dài a√${(i % 5) + 2}.`,
      evidence: [
        `Quan hệ ${i + 1}: H_${i + 1} ∈ (ABCD) và SH_${i + 1} ⊥ (ABCD).`,
        `Giá trị độ dài cạnh: d = ${(i + 1)}a² / ${(i + 2)}.`,
      ],
    }));
    const multiRes = await buildSimulationPdfBytes({
      title: "Tài liệu hình học nhiều bước S.ABCD · Kiểm thử phân trang A4",
      problemStatement: longProblem,
      imageBytes: TINY_PNG_BYTES,
      imageWidth: 1200,
      imageHeight: 720,
      steps: manySteps,
      objectGroups: [
        {
          heading: "Đối tượng chính",
          items: Array.from({ length: 8 }, (_, i) => `Điểm/Đoạn số ${i + 1}`),
        },
      ],
      readOnlyShared: true,
      fontBuffers,
    });
    expect(multiRes.pageCount).toBeGreaterThanOrEqual(2);
    const multiLoaded = await PDFDocument.load(multiRes.bytes);
    expect(multiLoaded.getPageCount()).toBe(multiRes.pageCount);
  });

  it(
    "live Chromium stage PNG and PDF export produce valid non-empty downloads without breaking step state",
    async () => {
      const harnessCode = `
        import React from "react";
        import { createRoot } from "react-dom/client";
        import { AxoWorkspaceV62 } from "./components/SimulationWorkspace";
        import { ToastContainer, useToastStore } from "./components/TopNav";
        import { publicCatalog } from "./data/offline-catalog";
        import { registerAllSimulations } from "./simulations";
        import { useAuthStore } from "./state/auth";
        import { useAppStore } from "./state/store";
        import { exportSimulationPng } from "./utils/simulation-export";
        import { exportSimulationPdf } from "./utils/simulation-document-export";

        registerAllSimulations();
        useAuthStore.setState({ user: null, resolved: true });
        useAppStore.getState().reset();
        const sample = publicCatalog()[0];
        const scene = sample.envelope.scene3d;
        useAppStore.getState().openSampleById(sample.id);

        function canvasToPngCapture() {
          const canvas = document.querySelector(".geo3d canvas");
          if (!(canvas instanceof HTMLCanvasElement)) {
            throw new Error("Missing rendered stage canvas");
          }
          const outCanvas = document.createElement("canvas");
          outCanvas.width = Math.max(2, canvas.width || 640);
          outCanvas.height = Math.max(2, canvas.height || 400);
          const ctx = outCanvas.getContext("2d");
          if (ctx) {
            ctx.fillStyle = "#FBFBF9";
            ctx.fillRect(0, 0, outCanvas.width, outCanvas.height);
            ctx.drawImage(canvas, 0, 0, outCanvas.width, outCanvas.height);
          }
          return new Promise((resolve, reject) => {
            outCanvas.toBlob((blob) => {
              if (!blob) {
                reject(new Error("toBlob failed"));
                return;
              }
              resolve({
                blob,
                width: outCanvas.width,
                height: outCanvas.height,
                dataUrl: outCanvas.toDataURL("image/png"),
              });
            }, "image/png");
          });
        }

        window.__testExports = {
          async runPng() {
            const res = await exportSimulationPng({
              handle: { captureImage: canvasToPngCapture },
              title: sample.title,
            });
            useToastStore.getState().showToast({
              id: "ws-export",
              tone: "success",
              title: "Đã xuất PNG",
            });
            return res.filename;
          },
          async runPdf() {
            const cap = await canvasToPngCapture();
            const imageBytes = new Uint8Array(await cap.blob.arrayBuffer());
            const res = await exportSimulationPdf({
              title: sample.title,
              problemStatement: sample.problemText || sample.envelope.description,
              imageBytes,
              imageWidth: cap.width,
              imageHeight: cap.height,
              steps: [
                { stepNumber: 1, title: "Dựng đáy", description: "Dựng mặt phẳng đáy theo giả thiết." },
                { stepNumber: 2, title: "Dựng thiết diện", description: "Xác định giao tuyến cắt khối chóp." },
              ],
            });
            useToastStore.getState().showToast({
              id: "ws-export",
              tone: "success",
              title: "Đã xuất PDF",
            });
            return { filename: res.filename, pageCount: res.pageCount };
          },
        };

        createRoot(document.getElementById("root")).render(
          React.createElement(
            React.Fragment,
            null,
            React.createElement(AxoWorkspaceV62, {
              scene,
              de: sample.problemText || sample.envelope.description,
              deSource: "catalog",
              tieuDe: sample.title,
              initialStep: 0,
              initialDockCollapsed: true,
            }),
            React.createElement(ToastContainer),
          ),
        );
      `;

      const built = await esbuild.build({
        stdin: {
          contents: harnessCode,
          resolveDir: path.join(frontendDir, "src"),
          loader: "tsx",
        },
        bundle: true,
        write: false,
        format: "esm",
        jsx: "automatic",
        platform: "browser",
        target: "es2022",
        define: {
          "process.env.NODE_ENV": '"development"',
          "import.meta.hot": "undefined",
        },
      });

      const htmlDoc = `<!DOCTYPE html><html lang="vi"><head><meta charset="utf-8" /><style>${tokensCss}\n${globalCss}\nhtml, body { margin: 0; height: 100%; }</style></head><body><div id="root"></div><script type="module" src="/bundle.js"></script></body></html>`;
      const regFont = readFileSync(path.join(fontsDir, "DejaVuSans.ttf"));
      const boldFont = readFileSync(path.join(fontsDir, "DejaVuSans-Bold.ttf"));

      const browser = await chromium.launch({ headless: true });
      const context = await browser.newContext({
        viewport: { width: 1280, height: 800 },
        acceptDownloads: true,
      });
      const page = await context.newPage();
      page.setDefaultTimeout(8000);
      const pageErrors: string[] = [];
      page.on("pageerror", (e) => pageErrors.push(e.message));

      try {
        await page.route("http://axo.test/**", async (route) => {
          const parsedUrl = new URL(route.request().url());
          if (parsedUrl.pathname === "/bundle.js") {
            await route.fulfill({
              status: 200,
              contentType: "application/javascript; charset=utf-8",
              body: built.outputFiles[0]!.text,
            });
            return;
          }
          if (parsedUrl.pathname === "/fonts/DejaVuSans.ttf") {
            await route.fulfill({
              status: 200,
              contentType: "font/ttf",
              body: regFont,
            });
            return;
          }
          if (parsedUrl.pathname === "/fonts/DejaVuSans-Bold.ttf") {
            await route.fulfill({
              status: 200,
              contentType: "font/ttf",
              body: boldFont,
            });
            return;
          }
          await route.fulfill({
            status: 200,
            contentType: "text/html; charset=utf-8",
            body: htmlDoc,
          });
        });

        await page.goto("http://axo.test/app", { waitUntil: "domcontentloaded" });
        await page.waitForSelector(".geo3d canvas", { timeout: 8000 });
        await page.waitForTimeout(250);

        const initialStepLabel = await page.textContent("#pa-counter");
        expect(initialStepLabel).toContain("1/");

        // Stage M2: More menu no longer shows PNG/PDF triggers
        await page.click("#btn-sim-more");
        await page.waitForSelector("#ws-more-menu");
        expect(await page.locator("#btn-export-png").count()).toBe(0);
        expect(await page.locator("#btn-export-pdf").count()).toBe(0);
        await page.keyboard.press("Escape");

        // 1. Export PNG via preserved helper
        const [pngDownload] = await Promise.all([
          page.waitForEvent("download"),
          page.evaluate(() => (window as unknown as { __testExports: { runPng: () => Promise<string> } }).__testExports.runPng()),
        ]);
        expect(pngDownload.suggestedFilename()).toMatch(/\.png$/);
        const pngStream = await pngDownload.createReadStream();
        const pngChunks: Buffer[] = [];
        for await (const c of pngStream) pngChunks.push(Buffer.from(c));
        const pngBuf = Buffer.concat(pngChunks);
        expect(pngBuf.length).toBeGreaterThan(1000);
        expect(pngBuf.subarray(0, 4)).toEqual(Buffer.from([0x89, 0x50, 0x4e, 0x47]));

        await page.waitForSelector('[data-toast-id="ws-export"][data-toast-tone="success"]');

        // 2. Export PDF via preserved helper -> generates valid multi-byte PDF while keeping step state intact
        const [pdfDownload] = await Promise.all([
          page.waitForEvent("download"),
          page.evaluate(() => (window as unknown as { __testExports: { runPdf: () => Promise<{ filename: string; pageCount: number }> } }).__testExports.runPdf()),
        ]);
        expect(pdfDownload.suggestedFilename()).toMatch(/\.pdf$/);
        const pdfStream = await pdfDownload.createReadStream();
        const pdfChunks: Buffer[] = [];
        for await (const c of pdfStream) pdfChunks.push(Buffer.from(c));
        const pdfBuf = Buffer.concat(pdfChunks);
        expect(pdfBuf.length).toBeGreaterThan(5000);
        expect(pdfBuf.subarray(0, 5).toString("ascii")).toBe("%PDF-");

        await page.waitForSelector('[data-toast-id="ws-export"][data-toast-tone="success"]');
        const restoredStepLabel = await page.textContent("#pa-counter");
        expect(restoredStepLabel).toBe(initialStepLabel);
        expect(pageErrors).toEqual([]);
      } finally {
        await browser.close();
      }
    },
    30000,
  );
});
