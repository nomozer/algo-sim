export interface OgRenderBrand {
  readonly name: string;
  readonly slug?: string;
  readonly tagline?: string;
  readonly descriptionSummary?: string;
  readonly ogImageAltSummary?: string;
  readonly accentColor: string;
  readonly logoAssetPath?: string;
  readonly ogLogoViewBox?: string;
  readonly ogLogoWidth?: number;
  readonly ogLogoHeight?: number;
  readonly ogHeadlineLines: readonly string[];
  readonly ogHeadlineAccent: string;
}

export interface OgRenderInputs {
  readonly brand: OgRenderBrand;
  readonly displayDomain: string;
  readonly logoMarkup: string;
}

export interface OgImageSyncResult {
  readonly ok: true;
  readonly brandName: string;
  readonly brandSlug: string;
  readonly displayDomain: string;
  readonly width: number;
  readonly height: number;
  readonly imageBytes: number;
  readonly imageSha256: string;
  readonly renderHtmlSha256: string;
}

export declare const DEFAULT_FRONTEND_DIR: string;
export declare const EXPECTED_OG_WIDTH: number;
export declare const EXPECTED_OG_HEIGHT: number;
export declare const OG_LOCK_SCHEMA_VERSION: string;
export declare const DEFAULT_OG_LOCK_REL: string;

export function parsePngDimensions(pngBytes: Uint8Array): {
  readonly width: number;
  readonly height: number;
};

export function resolveOgRenderInputs(options?: {
  readonly brandPath?: string;
  readonly siteUrl?: string;
  readonly allowPreviewDomain?: boolean;
  readonly env?: Record<string, string | undefined>;
  readonly frontendDir?: string;
}): OgRenderInputs;

export function buildOgHtml(inputs: OgRenderInputs): string;

export function verifyOgImageSync(options?: {
  readonly siteUrl?: string;
  readonly brandPath?: string;
  readonly ogImagePath?: string;
  readonly lockPath?: string;
  readonly allowPreviewDomain?: boolean;
  readonly env?: Record<string, string | undefined>;
  readonly frontendDir?: string;
}): OgImageSyncResult;

export function generateOgImage(options?: {
  readonly siteUrl?: string;
  readonly brandPath?: string;
  readonly outPath?: string;
  readonly lockPath?: string;
  readonly allowPreviewDomain?: boolean;
  readonly frontendDir?: string;
}): Promise<{
  readonly outPath: string;
  readonly lockPath: string | null;
  readonly displayDomain: string;
  readonly brandName: string;
  readonly imageBytes: number;
  readonly imageSha256: string;
}>;
