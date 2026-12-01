import { PDFDocument, rgb, type PDFFont, type PDFPage } from "pdf-lib";
import fontkit from "@pdf-lib/fontkit";
import { sanitizeExportFilename, triggerBrowserDownload } from "./simulation-export";

export interface SimulationPdfStepItem {
  readonly stepNumber: number;
  readonly title: string;
  readonly description?: string;
  readonly evidence?: readonly string[];
}

export interface SimulationPdfObjectGroup {
  readonly heading: string;
  readonly items: readonly string[];
}

export interface SimulationPdfExportInput {
  readonly title: string;
  readonly problemStatement: string;
  readonly imageBytes: Uint8Array;
  readonly imageWidth?: number;
  readonly imageHeight?: number;
  readonly steps: readonly SimulationPdfStepItem[];
  readonly objectGroups?: readonly SimulationPdfObjectGroup[];
  readonly readOnlyShared?: boolean;
  readonly fontBuffers?: {
    readonly regular: ArrayBuffer;
    readonly bold: ArrayBuffer;
  };
}

export interface GeneratedSimulationPdfResult {
  readonly bytes: Uint8Array;
  readonly blob: Blob;
  readonly filename: string;
  readonly pageCount: number;
}

const A4_WIDTH = 595.28;
const A4_HEIGHT = 841.89;
const MARGIN_X = 44;
const MARGIN_TOP = 44;
const MARGIN_BOTTOM = 48;
const CONTENT_WIDTH = A4_WIDTH - MARGIN_X * 2;

const COLOR_BG = rgb(1, 1, 1);
const COLOR_INK = rgb(0.11, 0.106, 0.102);
const COLOR_SECONDARY = rgb(0.28, 0.275, 0.255);
const COLOR_MUTED = rgb(0.45, 0.44, 0.41);
const COLOR_HAIRLINE = rgb(0.88, 0.87, 0.84);
const COLOR_SURFACE = rgb(0.978, 0.976, 0.968);
const COLOR_ACCENT = rgb(0.17, 0.47, 0.36);

let cachedFontBuffersPromise: Promise<{ regular: ArrayBuffer; bold: ArrayBuffer }> | null = null;

async function loadBundledFonts(): Promise<{ regular: ArrayBuffer; bold: ArrayBuffer }> {
  if (!cachedFontBuffersPromise) {
    cachedFontBuffersPromise = (async () => {
      const [regRes, boldRes] = await Promise.all([
        fetch("/fonts/DejaVuSans.ttf"),
        fetch("/fonts/DejaVuSans-Bold.ttf"),
      ]);
      if (!regRes.ok || !boldRes.ok) {
        throw new Error("Không thể tải bộ phông chữ tiếng Việt để xuất tài liệu PDF.");
      }
      const [regular, bold] = await Promise.all([regRes.arrayBuffer(), boldRes.arrayBuffer()]);
      return { regular, bold };
    })().catch((err) => {
      cachedFontBuffersPromise = null;
      throw err;
    });
  }
  return cachedFontBuffersPromise;
}

const SUBSCRIPT_DIGITS: Record<string, string> = {
  "0": "₀",
  "1": "₁",
  "2": "₂",
  "3": "₃",
  "4": "₄",
  "5": "₅",
  "6": "₆",
  "7": "₇",
  "8": "₈",
  "9": "₉",
};

const SUPERSCRIPT_MAP: Record<string, string> = {
  "0": "⁰",
  "1": "¹",
  "2": "²",
  "3": "³",
  "4": "⁴",
  "5": "⁵",
  "6": "⁶",
  "7": "⁷",
  "8": "⁸",
  "9": "⁹",
  n: "ⁿ",
};

function readBalancedBraces(src: string, openIdx: number): [string, number] | null {
  if (src[openIdx] !== "{") return null;
  let depth = 0;
  for (let i = openIdx; i < src.length; i += 1) {
    if (src[i] === "{") depth += 1;
    else if (src[i] === "}") {
      depth -= 1;
      if (depth === 0) {
        return [src.slice(openIdx + 1, i), i + 1];
      }
    }
  }
  return null;
}

function replaceLatexFractions(src: string): string {
  let out = src;
  let guard = 0;
  while (guard < 16) {
    guard += 1;
    const match = /\\d?frac\s*\{/.exec(out);
    if (!match) break;
    const numOpenIdx = match.index + match[0].length - 1;
    const numRes = readBalancedBraces(out, numOpenIdx);
    if (!numRes) break;
    const [num, afterNumIdx] = numRes;
    let denOpenIdx = afterNumIdx;
    while (denOpenIdx < out.length && /\s/.test(out[denOpenIdx]!)) denOpenIdx += 1;
    const denRes = readBalancedBraces(out, denOpenIdx);
    if (!denRes) break;
    const [den, afterDenIdx] = denRes;
    const replacement = `(${num})/(${den})`;
    out = out.slice(0, match.index) + replacement + out.slice(afterDenIdx);
  }
  return out;
}

/**
 * Chuyển biểu thức LaTeX sang Unicode dễ đọc giữ nguyên dấu tiếng Việt và ký hiệu hình học (`⊥ ∥ ∠ √ ² ³ °`).
 */
export function normalizeMathForPdfText(raw: string): string {
  if (!raw) return "";
  let s = raw
    .replace(/\r\n/g, "\n")
    .replace(/\\\(|\\\)|\\\[|\\\]/g, "")
    .replace(/\$\$/g, "")
    .replace(/\$/g, "");

  s = replaceLatexFractions(s);

  s = s
    .replace(/\\(?:text|mathrm|mathbf|mathit|operatorname|widetilde|overline)\{([^{}]+)\}/g, "$1")
    .replace(/\\widehat\{([^{}]+)\}/g, "∠$1")
    .replace(/\\hat\{([^{}]+)\}/g, "∠$1")
    .replace(/\\sqrt\[([^\]]+)\]\{([^{}]+)\}/g, "$1√($2)")
    .replace(/\\sqrt\{([^{}]+)\}/g, "√($1)")
    .replace(/\\sqrt\s*/g, "√")
    .replace(/\^\{\\circ\}|\^\\circ/g, "°")
    .replace(/\\circ\b/g, "°")
    .replace(/\\degree\b/g, "°")
    .replace(/\^\{([0-9n])\}/g, (_, ch: string) => SUPERSCRIPT_MAP[ch] ?? `^${ch}`)
    .replace(/\^([0-9n])/g, (_, ch: string) => SUPERSCRIPT_MAP[ch] ?? `^${ch}`)
    .replace(/_\{([0-9]+)\}/g, (_, digits: string) =>
      digits
        .split("")
        .map((d) => SUBSCRIPT_DIGITS[d] ?? d)
        .join(""),
    )
    .replace(/_([0-9])/g, (_, d: string) => SUBSCRIPT_DIGITS[d] ?? `_${d}`)
    .replace(/\\perp\b/g, "⊥")
    .replace(/\\parallel\b/g, "∥")
    .replace(/\\angle\b/g, "∠")
    .replace(/\\measuredangle\b/g, "∠")
    .replace(/\\triangle\b/g, "△")
    .replace(/\\Delta\b/g, "Δ")
    .replace(/\\cdot\b/g, "·")
    .replace(/\\times\b/g, "×")
    .replace(/\\div\b/g, "÷")
    .replace(/\\pm\b/g, "±")
    .replace(/\\leq?\b/g, "≤")
    .replace(/\\geq?\b/g, "≥")
    .replace(/\\neq?\b/g, "≠")
    .replace(/\\approx\b/g, "≈")
    .replace(/\\equiv\b/g, "≡")
    .replace(/\\in\b/g, "∈")
    .replace(/\\notin\b/g, "∉")
    .replace(/\\subset\b/g, "⊂")
    .replace(/\\cap\b/g, "∩")
    .replace(/\\cup\b/g, "∪")
    .replace(/\\Rightarrow\b/g, "⇒")
    .replace(/\\Leftrightarrow\b/g, "⇔")
    .replace(/\\rightarrow\b|\\to\b/g, "→")
    .replace(/\\pi\b/g, "π")
    .replace(/\\alpha\b/g, "α")
    .replace(/\\beta\b/g, "β")
    .replace(/\\gamma\b/g, "γ")
    .replace(/\\theta\b/g, "θ")
    .replace(/\\phi\b|\\varphi\b/g, "φ")
    .replace(/\\omega\b/g, "ω")
    .replace(/\\left|\\right/g, "")
    .replace(/\\[,;:! ]/g, " ")
    .replace(/[{}]/g, "");

  return s
    .split("\n")
    .map((line) => line.replace(/[ \t]{2,}/g, " ").trim())
    .join("\n")
    .replace(/\n{3,}/g, "\n\n")
    .trim();
}

function createFontSanitizer(font: PDFFont): (text: string) => string {
  const supportCache = new Map<string, string>();
  return (input: string) => {
    let out = "";
    for (const ch of input) {
      if (ch === "\n" || ch === "\t") {
        out += ch === "\t" ? " " : "\n";
        continue;
      }
      const cached = supportCache.get(ch);
      if (cached !== undefined) {
        out += cached;
        continue;
      }
      let safe = "";
      try {
        font.encodeText(ch);
        safe = ch;
      } catch {
        safe = ch.charCodeAt(0) < 32 ? "" : " ";
      }
      supportCache.set(ch, safe);
      out += safe;
    }
    return out;
  };
}

function wrapTextToLines(
  rawText: string,
  font: PDFFont,
  fontSize: number,
  maxWidth: number,
  sanitize: (t: string) => string,
): string[] {
  const cleaned = sanitize(rawText);
  if (!cleaned) return [];
  const paragraphs = cleaned.split("\n");
  const lines: string[] = [];

  for (const para of paragraphs) {
    const trimmed = para.trim();
    if (!trimmed) {
      if (lines.length > 0 && lines[lines.length - 1] !== "") {
        lines.push("");
      }
      continue;
    }
    const words = trimmed.split(/\s+/);
    let currentLine = "";

    for (const word of words) {
      const candidate = currentLine ? `${currentLine} ${word}` : word;
      if (font.widthOfTextAtSize(candidate, fontSize) <= maxWidth) {
        currentLine = candidate;
        continue;
      }
      if (currentLine) {
        lines.push(currentLine);
        currentLine = "";
      }
      if (font.widthOfTextAtSize(word, fontSize) <= maxWidth) {
        currentLine = word;
        continue;
      }
      // Ngắt token dài quá 1 dòng
      let slice = "";
      for (const ch of word) {
        const nextSlice = slice + ch;
        if (slice && font.widthOfTextAtSize(nextSlice, fontSize) > maxWidth) {
          lines.push(slice);
          slice = ch;
        } else {
          slice = nextSlice;
        }
      }
      currentLine = slice;
    }
    if (currentLine) {
      lines.push(currentLine);
    }
  }

  return lines;
}

export async function buildSimulationPdfBytes(
  input: SimulationPdfExportInput,
): Promise<GeneratedSimulationPdfResult> {
  const fonts = input.fontBuffers ?? (await loadBundledFonts());
  const pdfDoc = await PDFDocument.create();
  pdfDoc.registerFontkit(fontkit);

  const regularFont = await pdfDoc.embedFont(fonts.regular, { subset: true });
  const boldFont = await pdfDoc.embedFont(fonts.bold, { subset: true });
  const sanitizeRegular = createFontSanitizer(regularFont);
  const sanitizeBold = createFontSanitizer(boldFont);

  const safeTitle = normalizeMathForPdfText(input.title || "Mô phỏng hình học 3D");
  pdfDoc.setTitle(sanitizeRegular(safeTitle) || "Mo phong hinh hoc 3D");
  pdfDoc.setCreator("Axo · Mô phỏng Hình học 3D");

  const embeddedImage = await pdfDoc.embedPng(input.imageBytes);

  let page: PDFPage = pdfDoc.addPage([A4_WIDTH, A4_HEIGHT]);
  page.drawRectangle({ x: 0, y: 0, width: A4_WIDTH, height: A4_HEIGHT, color: COLOR_BG });
  let cursorY = A4_HEIGHT - MARGIN_TOP;

  const newPage = () => {
    page = pdfDoc.addPage([A4_WIDTH, A4_HEIGHT]);
    page.drawRectangle({ x: 0, y: 0, width: A4_WIDTH, height: A4_HEIGHT, color: COLOR_BG });
    cursorY = A4_HEIGHT - MARGIN_TOP;
  };

  const ensureSpace = (neededPt: number) => {
    if (cursorY - neededPt < MARGIN_BOTTOM) {
      newPage();
    }
  };

  const drawLines = (
    lines: readonly string[],
    opts: {
      readonly font: PDFFont;
      readonly size: number;
      readonly lineHeight: number;
      readonly x: number;
      readonly color: ReturnType<typeof rgb>;
    },
  ) => {
    for (const line of lines) {
      if (line === "") {
        cursorY -= opts.lineHeight * 0.55;
        continue;
      }
      ensureSpace(opts.lineHeight);
      page.drawText(line, {
        x: opts.x,
        y: cursorY - opts.size,
        size: opts.size,
        font: opts.font,
        color: opts.color,
      });
      cursorY -= opts.lineHeight;
    }
  };

  const drawSectionHeading = (label: string, minBodyReservePt = 34) => {
    const clean = sanitizeBold(label);
    ensureSpace(22 + minBodyReservePt);
    cursorY -= 6;
    page.drawText(clean, {
      x: MARGIN_X,
      y: cursorY - 12,
      size: 12,
      font: boldFont,
      color: COLOR_INK,
    });
    cursorY -= 16;
    page.drawLine({
      start: { x: MARGIN_X, y: cursorY },
      end: { x: A4_WIDTH - MARGIN_X, y: cursorY },
      thickness: 0.75,
      color: COLOR_HAIRLINE,
    });
    cursorY -= 10;
  };

  // ── 1. HEADER & TITLE ───────────────────────────────────────────────────────
  const kickerText = sanitizeBold(
    input.readOnlyShared
      ? "AXO · HÌNH HỌC KHÔNG GIAN 3D · BẢN CHIA SẺ CHỈ XEM"
      : "AXO · HÌNH HỌC KHÔNG GIAN 3D",
  );
  page.drawText(kickerText, {
    x: MARGIN_X,
    y: cursorY - 8.5,
    size: 8.5,
    font: boldFont,
    color: COLOR_ACCENT,
  });
  cursorY -= 16;

  const titleLines = wrapTextToLines(safeTitle, boldFont, 17, CONTENT_WIDTH, sanitizeBold);
  drawLines(titleLines, {
    font: boldFont,
    size: 17,
    lineHeight: 22,
    x: MARGIN_X,
    color: COLOR_INK,
  });

  const dateStr = new Date().toLocaleDateString("vi-VN");
  const metaLine = sanitizeRegular(`Ngày xuất tài liệu: ${dateStr}`);
  ensureSpace(16);
  page.drawText(metaLine, {
    x: MARGIN_X,
    y: cursorY - 9,
    size: 9,
    font: regularFont,
    color: COLOR_MUTED,
  });
  cursorY -= 14;
  page.drawLine({
    start: { x: MARGIN_X, y: cursorY },
    end: { x: A4_WIDTH - MARGIN_X, y: cursorY },
    thickness: 1,
    color: COLOR_HAIRLINE,
  });
  cursorY -= 14;

  // ── 2. ĐỀ BÀI ──────────────────────────────────────────────────────────────
  const cleanProblem = normalizeMathForPdfText(input.problemStatement);
  if (cleanProblem) {
    drawSectionHeading("Đề bài", 24);
    const probLines = wrapTextToLines(
      cleanProblem,
      regularFont,
      10.5,
      CONTENT_WIDTH,
      sanitizeRegular,
    );
    drawLines(probLines, {
      font: regularFont,
      size: 10.5,
      lineHeight: 15.5,
      x: MARGIN_X,
      color: COLOR_SECONDARY,
    });
    cursorY -= 8;
  }

  // ── 3. HÌNH MINH HỌA HOÀN CHỈNH ────────────────────────────────────────────
  const natW = Math.max(1, input.imageWidth || embeddedImage.width || 1200);
  const natH = Math.max(1, input.imageHeight || embeddedImage.height || 800);
  const maxImgW = CONTENT_WIDTH - 16;
  const maxImgH = 290;
  const imgScale = Math.min(maxImgW / natW, maxImgH / natH, 1);
  const drawW = Math.round(natW * imgScale);
  const drawH = Math.round(natH * imgScale);
  const boxH = drawH + 16;

  drawSectionHeading("Hình minh họa 3D hoàn chỉnh", boxH + 18);
  ensureSpace(boxH + 18);

  page.drawRectangle({
    x: MARGIN_X,
    y: cursorY - boxH,
    width: CONTENT_WIDTH,
    height: boxH,
    color: COLOR_SURFACE,
    borderColor: COLOR_HAIRLINE,
    borderWidth: 0.85,
  });
  page.drawImage(embeddedImage, {
    x: MARGIN_X + (CONTENT_WIDTH - drawW) / 2,
    y: cursorY - boxH + 8,
    width: drawW,
    height: drawH,
  });
  cursorY -= boxH + 6;

  const captionText = sanitizeRegular(
    "Minh họa trạng thái dựng hình hoàn chỉnh tại bước cuối cùng.",
  );
  page.drawText(captionText, {
    x: MARGIN_X,
    y: cursorY - 8.5,
    size: 8.5,
    font: regularFont,
    color: COLOR_MUTED,
  });
  cursorY -= 16;

  // ── 4. CÁC BƯỚC DỰNG HÌNH ──────────────────────────────────────────────────
  if (input.steps.length > 0) {
    drawSectionHeading(`Các bước dựng hình (${input.steps.length} bước)`, 38);
    for (const step of input.steps) {
      const stepHeaderRaw = `Bước ${step.stepNumber}. ${normalizeMathForPdfText(step.title)}`;
      const stepHeaderLines = wrapTextToLines(
        stepHeaderRaw,
        boldFont,
        10.5,
        CONTENT_WIDTH,
        sanitizeBold,
      );
      const descRaw = step.description ? normalizeMathForPdfText(step.description) : "";
      const descLines = descRaw
        ? wrapTextToLines(descRaw, regularFont, 9.8, CONTENT_WIDTH - 12, sanitizeRegular)
        : [];
      const evidenceLinesList = (step.evidence ?? [])
        .map((ev) => normalizeMathForPdfText(ev))
        .filter(Boolean)
        .map((ev) => wrapTextToLines(`• ${ev}`, regularFont, 9.3, CONTENT_WIDTH - 16, sanitizeRegular));

      const minStepBlock =
        stepHeaderLines.length * 14.5 + (descLines.length > 0 ? 14 : 0) + 6;
      ensureSpace(Math.min(minStepBlock, 84));

      drawLines(stepHeaderLines, {
        font: boldFont,
        size: 10.5,
        lineHeight: 14.5,
        x: MARGIN_X,
        color: COLOR_INK,
      });

      if (descLines.length > 0) {
        drawLines(descLines, {
          font: regularFont,
          size: 9.8,
          lineHeight: 14,
          x: MARGIN_X + 12,
          color: COLOR_SECONDARY,
        });
      }

      for (const evLines of evidenceLinesList) {
        drawLines(evLines, {
          font: regularFont,
          size: 9.3,
          lineHeight: 13.2,
          x: MARGIN_X + 16,
          color: COLOR_MUTED,
        });
      }
      cursorY -= 7;
    }
  }

  // ── 5. ĐỐI TƯỢNG & NHẬN XÉT ĐÃ XÁC THỰC ──────────────────────────────────
  const validGroups = (input.objectGroups ?? []).filter((g) => g.items.length > 0);
  if (validGroups.length > 0) {
    drawSectionHeading("Đối tượng và nhận xét hình học", 36);
    for (const grp of validGroups) {
      const grpHeadingLines = wrapTextToLines(
        normalizeMathForPdfText(grp.heading),
        boldFont,
        9.8,
        CONTENT_WIDTH,
        sanitizeBold,
      );
      ensureSpace(grpHeadingLines.length * 14 + 16);
      drawLines(grpHeadingLines, {
        font: boldFont,
        size: 9.8,
        lineHeight: 14,
        x: MARGIN_X,
        color: COLOR_INK,
      });
      for (const item of grp.items) {
        const cleanItem = normalizeMathForPdfText(item);
        if (!cleanItem) continue;
        const itemLines = wrapTextToLines(
          `• ${cleanItem}`,
          regularFont,
          9.4,
          CONTENT_WIDTH - 12,
          sanitizeRegular,
        );
        drawLines(itemLines, {
          font: regularFont,
          size: 9.4,
          lineHeight: 13.5,
          x: MARGIN_X + 12,
          color: COLOR_SECONDARY,
        });
      }
      cursorY -= 5;
    }
  }

  // ── 6. FOOTER TRANG X / Y ───────────────────────────────────────────────────
  const pages = pdfDoc.getPages();
  const totalPages = pages.length;
  for (let idx = 0; idx < totalPages; idx += 1) {
    const p = pages[idx]!;
    p.drawLine({
      start: { x: MARGIN_X, y: MARGIN_BOTTOM - 16 },
      end: { x: A4_WIDTH - MARGIN_X, y: MARGIN_BOTTOM - 16 },
      thickness: 0.6,
      color: COLOR_HAIRLINE,
    });
    const leftFooter = sanitizeRegular("Axo · Tài liệu mô phỏng Hình học không gian 3D");
    p.drawText(leftFooter, {
      x: MARGIN_X,
      y: MARGIN_BOTTOM - 28,
      size: 8,
      font: regularFont,
      color: COLOR_MUTED,
    });
    const rightFooter = sanitizeRegular(`Trang ${idx + 1} / ${totalPages}`);
    const rightWidth = regularFont.widthOfTextAtSize(rightFooter, 8);
    p.drawText(rightFooter, {
      x: A4_WIDTH - MARGIN_X - rightWidth,
      y: MARGIN_BOTTOM - 28,
      size: 8,
      font: regularFont,
      color: COLOR_MUTED,
    });
  }

  const bytes = await pdfDoc.save();
  const byteCopy = new Uint8Array(bytes.byteLength);
  byteCopy.set(bytes);
  const blob = new Blob([byteCopy.buffer], { type: "application/pdf" });
  const filename = sanitizeExportFilename(input.title, "pdf");
  return {
    bytes,
    blob,
    filename,
    pageCount: totalPages,
  };
}

export async function exportSimulationPdf(
  input: SimulationPdfExportInput,
): Promise<GeneratedSimulationPdfResult> {
  const result = await buildSimulationPdfBytes(input);
  triggerBrowserDownload(result.blob, result.filename);
  return result;
}
