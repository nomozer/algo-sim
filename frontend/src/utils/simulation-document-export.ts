import { BRAND_NAME } from "../branding";
import { PDFDocument, rgb, type PDFFont, type PDFPage } from "pdf-lib";
import fontkit from "@pdf-lib/fontkit";
import { hienBieuThucDaiLuong, type Scene3D } from "../simulations/domains/geometry/scene3d-model";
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

export interface SimulationPdfVerifiedResult {
  readonly id: string;
  readonly label: string;
  readonly expression: string;
  readonly quantityKind?: string;
}

export interface SimulationPdfExportInput {
  readonly title: string;
  readonly problemStatement: string;
  readonly imageBytes: Uint8Array;
  readonly imageWidth?: number;
  readonly imageHeight?: number;
  readonly steps: readonly SimulationPdfStepItem[];
  readonly objectGroups?: readonly SimulationPdfObjectGroup[];
  readonly verifiedResults?: readonly SimulationPdfVerifiedResult[];
  readonly scopeNote?: string;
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

/**
 * Trích xuất các đại lượng số học đã được nhân hình học chứng thực từ `Scene3D`.
 * Tự động loại bỏ nhân chứng kiểm tra vuông góc nội bộ (`angle_cos_sq == 0`),
 * đối tượng phụ không mang tính khẳng định, và mọi chuỗi rò rỉ vector.
 */
export function extractVerifiedPdfQuantities(
  scene: Scene3D | null | undefined,
): SimulationPdfVerifiedResult[] {
  if (!scene) return [];
  const results: SimulationPdfVerifiedResult[] = [];
  const seenIds = new Set<string>();
  const seenDisplayKeys = new Set<string>();

  const tryPushQuantity = (candidate: {
    id: string;
    label?: string | null;
    display_label?: string | null;
    notation?: string | null;
    reference?: string | null;
    producer?: string | null;
    semantic_role?: string | null;
    display_role?: string | null;
    authoritative?: boolean | null;
    perpendicular_witness?: unknown;
    symbolic?: string | null;
    exact?: Scene3D["objects"][number]["exact"];
    value?: string | null;
    measured_quantity?: Scene3D["objects"][number]["measured_quantity"];
  }) => {
    if (!candidate.id || seenIds.has(candidate.id)) return;
    if (candidate.authoritative === false) return;
    if (candidate.semantic_role === "AUXILIARY_CONSTRUCTION") return;
    if (candidate.display_role === "witness") return;
    if (candidate.perpendicular_witness) return;

    const mq = candidate.measured_quantity;
    const kind = mq?.quantity_kind ?? "";
    const producer = candidate.producer ?? mq?.producer ?? "";
    const rawVal =
      mq?.value !== undefined && mq?.value !== null
        ? String(mq.value).trim()
        : typeof candidate.value === "string"
          ? candidate.value.trim()
          : "";

    // Loại bỏ nhân chứng vuông góc nội bộ (`measure.angle_cos_sq` có giá trị `"0"`).
    if (
      (producer === "measure.angle_cos_sq" || kind === "angle_cos_sq") &&
      (rawVal === "0" || rawVal === "0.0")
    ) {
      return;
    }

    const formattedRaw = hienBieuThucDaiLuong({
      symbolic: candidate.symbolic ?? undefined,
      value: candidate.value ?? undefined,
      exact: candidate.exact,
      measured_quantity: candidate.measured_quantity,
    });
    if (!formattedRaw) return;
    const formattedVal = normalizeMathForPdfText(formattedRaw);
    if (!formattedVal || formattedVal === "?") return;

    const rawLabel = (
      candidate.display_label ||
      candidate.label ||
      candidate.notation ||
      candidate.reference ||
      candidate.id
    )
      .replace(/\s*\(chỉ đọc\)\s*/gi, "")
      .trim();
    const label = normalizeMathForPdfText(rawLabel) || normalizeMathForPdfText(candidate.id);
    const cleanNotation = normalizeMathForPdfText(
      (candidate.notation || "").replace(/\s*\(chỉ đọc\)\s*/gi, "").trim(),
    );
    const expression =
      cleanNotation && !label.includes(cleanNotation)
        ? `${cleanNotation} = ${formattedVal}`
        : formattedVal;

    const dedupKey = `${label.toLowerCase()}|${expression.toLowerCase()}`;
    if (seenDisplayKeys.has(dedupKey)) return;

    seenIds.add(candidate.id);
    seenDisplayKeys.add(dedupKey);
    results.push({
      id: candidate.id,
      label,
      expression,
      ...(kind ? { quantityKind: kind } : {}),
    });
  };

  for (const obj of scene.objects ?? []) {
    const isQuantity =
      obj.type === "quantity" ||
      (Boolean(obj.measured_quantity) && Boolean(obj.producer?.startsWith("measure.")));
    if (!isQuantity) continue;
    tryPushQuantity(obj);
  }

  for (const ev of scene.events ?? []) {
    if (ev.action !== "MEASURE" || !ev.measured_quantity) continue;
    const id = ev.object || ev.measured_quantity.subject_ids?.[0] || "";
    if (!id || seenIds.has(id)) continue;
    tryPushQuantity({
      id,
      display_label: ev.display_label,
      label: ev.display_label || ev.explanation,
      producer: ev.measured_quantity.producer,
      measured_quantity: ev.measured_quantity,
      value:
        ev.measured_quantity.value !== undefined && ev.measured_quantity.value !== null
          ? String(ev.measured_quantity.value)
          : undefined,
      exact: ev.measured_quantity.exact ?? undefined,
    });
  }

  return results;
}

/**
 * Khử trùng lặp bằng chứng trong mỗi bước dựng hình, gom gọn các dòng giao tuyến
 * đơn lẻ bị lặp lại khi đã có câu tổng hợp `"Giao tuyến trên từng mặt: ..."`.
 */
export function deduplicateStepEvidence(evidence: readonly string[] | undefined): string[] {
  if (!evidence || evidence.length === 0) return [];
  const normalized: string[] = [];
  const seen = new Set<string>();
  let comprehensiveFacesBody = "";

  for (const raw of evidence) {
    const clean = normalizeMathForPdfText(raw).replace(/\s+/g, " ").trim();
    if (!clean) continue;
    const key = clean.toLowerCase();
    if (seen.has(key)) continue;
    seen.add(key);
    normalized.push(clean);
    const summaryMatch = /^Giao tuyến trên từng mặt:\s*(.+)$/iu.exec(clean);
    if (summaryMatch?.[1]) {
      comprehensiveFacesBody = summaryMatch[1].toLowerCase();
    }
  }

  if (!comprehensiveFacesBody) return normalized;

  return normalized.filter((item) => {
    if (/^Giao tuyến trên từng mặt:/iu.test(item)) return true;
    const perFaceMatch = /^(?:Giao tuyến (?:với|trên)|Trên) mặt\s+([^:]+):\s*(.+)$/iu.exec(item);
    if (perFaceMatch) {
      const faceToken = perFaceMatch[1]!.replace(/^[()]+|[()]+$/g, "").trim().toLowerCase();
      const segToken = perFaceMatch[2]!.replace(/[.\s]+$/g, "").trim().toLowerCase();
      if (faceToken && segToken && comprehensiveFacesBody.includes(faceToken) && comprehensiveFacesBody.includes(segToken)) {
        return false;
      }
    }
    const proceduralFaceMatch = /^Trên mặt\s+\(?([^,)]+)\)?,\s*nối\s+(\S+)\s+với\s+([^.\s]+)\.?$/iu.exec(item);
    if (proceduralFaceMatch) {
      const faceToken = proceduralFaceMatch[1]!.trim().toLowerCase();
      const p1 = proceduralFaceMatch[2]!.trim().toLowerCase();
      const p2 = proceduralFaceMatch[3]!.trim().toLowerCase();
      const hasSeg =
        comprehensiveFacesBody.includes(`${p1}${p2}`)
        || comprehensiveFacesBody.includes(`${p2}${p1}`);
      if (faceToken && hasSeg && comprehensiveFacesBody.includes(faceToken)) {
        return false;
      }
    }
    return true;
  });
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
  pdfDoc.setCreator(`${BRAND_NAME} · Mô phỏng Hình học 3D`);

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
  const upperBrand = BRAND_NAME.toUpperCase();
  const kickerText = sanitizeBold(
    input.readOnlyShared
      ? `${upperBrand} · HÌNH HỌC KHÔNG GIAN 3D · BẢN CHIA SẺ CHỈ XEM`
      : `${upperBrand} · HÌNH HỌC KHÔNG GIAN 3D`,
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
  const framePad = 10;
  const maxImgW = CONTENT_WIDTH - framePad * 2;
  const maxImgH = 300;
  const imgScale = Math.min(maxImgW / natW, maxImgH / natH, 1);
  const drawW = Math.round(natW * imgScale);
  const drawH = Math.round(natH * imgScale);
  const boxH = drawH + framePad * 2;

  drawSectionHeading("Hình minh họa 3D hoàn chỉnh", boxH + 18);
  ensureSpace(boxH + 18);

  page.drawRectangle({
    x: MARGIN_X,
    y: cursorY - boxH,
    width: CONTENT_WIDTH,
    height: boxH,
    color: COLOR_BG,
    borderColor: COLOR_HAIRLINE,
    borderWidth: 0.75,
  });
  page.drawImage(embeddedImage, {
    x: MARGIN_X + (CONTENT_WIDTH - drawW) / 2,
    y: cursorY - boxH + framePad,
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
    drawSectionHeading(`Các bước dựng hình (${input.steps.length} bước)`, 48);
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
      const dedupedEvidence = deduplicateStepEvidence(step.evidence);
      const evidenceLinesList = dedupedEvidence.map((ev) =>
        wrapTextToLines(`• ${ev}`, regularFont, 9.3, CONTENT_WIDTH - 16, sanitizeRegular),
      );

      const minStepBlock =
        stepHeaderLines.length * 14.5 + (descLines.length > 0 ? 14 : 0) + 6;
      const totalStepHeight =
        stepHeaderLines.length * 14.5
        + descLines.length * 14
        + evidenceLinesList.reduce((sum, lines) => sum + lines.length * 13.2, 0)
        + 8;
      ensureSpace(totalStepHeight <= 135 ? totalStepHeight : Math.min(minStepBlock, 84));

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

  // ── 4B. ĐẠI LƯỢNG ĐÃ XÁC THỰC & PHẠM VI TÀI LIỆU ───────────────────────────
  const verifiedResults = (input.verifiedResults ?? []).filter(
    (r) => Boolean(r.expression?.trim()),
  );
  if (verifiedResults.length > 0) {
    drawSectionHeading("Đại lượng đã xác thực từ mô phỏng", 40);
    for (const vr of verifiedResults) {
      const cleanLabel = normalizeMathForPdfText(vr.label);
      const cleanExpr = normalizeMathForPdfText(vr.expression);
      const lineRaw =
        cleanLabel && !cleanExpr.startsWith(cleanLabel)
          ? `• ${cleanLabel}: ${cleanExpr}`
          : `• ${cleanExpr}`;
      const vrLines = wrapTextToLines(
        lineRaw,
        regularFont,
        9.8,
        CONTENT_WIDTH - 10,
        sanitizeRegular,
      );
      ensureSpace(vrLines.length * 14.2 + 4);
      drawLines(vrLines, {
        font: regularFont,
        size: 9.8,
        lineHeight: 14.2,
        x: MARGIN_X + 8,
        color: COLOR_INK,
      });
    }
    const scopeText = normalizeMathForPdfText(
      input.scopeNote
        || "Lưu ý phạm vi: Bảng tổng hợp chỉ liệt kê các đại lượng số học đã được nhân hình học chính xác của phiên mô phỏng này xác nhận.",
    );
    if (scopeText) {
      cursorY -= 3;
      const scopeLines = wrapTextToLines(
        scopeText,
        regularFont,
        8.8,
        CONTENT_WIDTH,
        sanitizeRegular,
      );
      ensureSpace(scopeLines.length * 12.8 + 6);
      drawLines(scopeLines, {
        font: regularFont,
        size: 8.8,
        lineHeight: 12.8,
        x: MARGIN_X,
        color: COLOR_MUTED,
      });
      cursorY -= 4;
    }
  } else {
    const scopeText = normalizeMathForPdfText(
      input.scopeNote
        || "Phạm vi tài liệu: Phiên mô phỏng này tập trung trình bày dựng hình và quan hệ hình học; không có phép đo số học phát sinh từ đề bài.",
    );
    if (scopeText) {
      cursorY -= 4;
      const scopeLines = wrapTextToLines(
        scopeText,
        regularFont,
        8.8,
        CONTENT_WIDTH,
        sanitizeRegular,
      );
      ensureSpace(scopeLines.length * 12.8 + 8);
      drawLines(scopeLines, {
        font: regularFont,
        size: 8.8,
        lineHeight: 12.8,
        x: MARGIN_X,
        color: COLOR_MUTED,
      });
      cursorY -= 6;
    }
  }

  // ── 5. ĐỐI TƯỢNG & NHẬN XÉT ĐÃ XÁC THỰC ──────────────────────────────────
  const validGroups = (input.objectGroups ?? [])
    .map((g) => {
      const seenItem = new Set<string>();
      const uniqueItems: string[] = [];
      for (const raw of g.items) {
        const cleanItem = normalizeMathForPdfText(raw).replace(/\s+/g, " ").trim();
        if (!cleanItem) continue;
        const key = cleanItem.toLowerCase();
        if (seenItem.has(key)) continue;
        seenItem.add(key);
        uniqueItems.push(cleanItem);
      }
      return { heading: g.heading, items: uniqueItems };
    })
    .filter((g) => g.items.length > 0);
  if (validGroups.length > 0) {
    drawSectionHeading("Đối tượng và nhận xét hình học", 44);
    for (const grp of validGroups) {
      const grpHeadingLines = wrapTextToLines(
        normalizeMathForPdfText(grp.heading),
        boldFont,
        9.8,
        CONTENT_WIDTH,
        sanitizeBold,
      );
      const wrappedItems = grp.items.map((cleanItem) =>
        wrapTextToLines(
          `• ${cleanItem}`,
          regularFont,
          9.4,
          CONTENT_WIDTH - 12,
          sanitizeRegular,
        ),
      );
      const headingH = grpHeadingLines.length * 14;
      const itemsH = wrappedItems.reduce((sum, ls) => sum + ls.length * 13.5, 0);
      const totalGroupHeight = headingH + itemsH + 6;
      ensureSpace(totalGroupHeight <= 145 ? totalGroupHeight : headingH + 28);
      drawLines(grpHeadingLines, {
        font: boldFont,
        size: 9.8,
        lineHeight: 14,
        x: MARGIN_X,
        color: COLOR_INK,
      });
      for (const itemLines of wrappedItems) {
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
    const leftFooter = sanitizeRegular(`${BRAND_NAME} · Tài liệu mô phỏng Hình học không gian 3D`);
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
