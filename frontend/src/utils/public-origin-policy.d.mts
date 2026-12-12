export interface ParsePublicSiteOriginOptions {
  readonly requireHttps?: boolean;
  readonly disallowLocalhost?: boolean;
  readonly disallowPreviewHosts?: boolean;
}

export interface IndexHtmlBrandInput {
  readonly name: string;
  readonly tagline: string;
  readonly descriptionSummary: string;
  readonly ogImageAltSummary: string;
}

export function isLocalOrLoopbackHostname(hostname: string): boolean;
export function isKnownPreviewHostname(hostname: string): boolean;
export function parsePublicSiteOrigin(
  raw: string | null | undefined,
  options?: ParsePublicSiteOriginOptions,
): string | null;
export function extractDisplayDomain(
  raw: string | null | undefined,
  options?: ParsePublicSiteOriginOptions,
): string | null;
export function escapeHtmlAttr(value: string): string;
export function renderPublicIndexHtml(
  html: string,
  params: { readonly siteOrigin: string; readonly brand: IndexHtmlBrandInput },
): string;
