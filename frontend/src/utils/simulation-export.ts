import { BRAND_EXPORT_STEM } from "../branding";
import type { Scene3DExportHandle } from "../simulations/domains/geometry/scene3d-view";

export interface ExportedPngResult {
  readonly blob: Blob;
  readonly filename: string;
  readonly width: number;
  readonly height: number;
  readonly dataUrl: string;
}

/**
 * Chuẩn hóa tiêu đề mô phỏng thành tên tệp an toàn trên Windows/macOS/Linux (ASCII lowercase slug).
 */
export function sanitizeExportFilename(title: string, ext: "png" | "pdf"): string {
  const normalized = (title || "")
    .replace(/đ/g, "d")
    .replace(/Đ/g, "D")
    .normalize("NFD")
    .replace(/[\u0300-\u036f]/g, "")
    .toLowerCase()
    .replace(/[^a-z0-9]+/g, "-")
    .replace(/^-+|-+$/g, "")
    .slice(0, 64)
    .replace(/-+$/g, "");

  const stem = normalized || BRAND_EXPORT_STEM;
  return `${stem}.${ext}`;
}

export function triggerBrowserDownload(blob: Blob, filename: string): void {
  if (typeof document === "undefined" || typeof URL === "undefined") {
    return;
  }
  const url = URL.createObjectURL(blob);
  const anchor = document.createElement("a");
  anchor.href = url;
  anchor.download = filename;
  anchor.rel = "noopener";
  anchor.style.display = "none";
  document.body.appendChild(anchor);
  try {
    anchor.click();
  } finally {
    anchor.remove();
    window.setTimeout(() => {
      try {
        URL.revokeObjectURL(url);
      } catch {
        /* ignore object URL cleanup failures */
      }
    }, 1000);
  }
}

export async function exportSimulationPng(params: {
  readonly handle: Scene3DExportHandle;
  readonly title: string;
  readonly backgroundColor?: string;
  readonly maxDimension?: number;
}): Promise<ExportedPngResult> {
  const capture = await params.handle.captureImage({
    backgroundColor: params.backgroundColor ?? "#FBFBF9",
    maxDimension: params.maxDimension ?? 2048,
  });
  const filename = sanitizeExportFilename(params.title, "png");
  triggerBrowserDownload(capture.blob, filename);
  return {
    blob: capture.blob,
    filename,
    width: capture.width,
    height: capture.height,
    dataUrl: capture.dataUrl,
  };
}
