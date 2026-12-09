import defaultBrandJson from "./brand.json";

export interface BrandConfig {
  readonly name: string;
  readonly slug: string;
  readonly tagline: string;
  readonly descriptionSummary: string;
  readonly ogImageAltSummary: string;
  readonly ogHeadlineLines?: readonly string[];
  readonly ogHeadlineAccent?: string;
  readonly accentColor?: string;
  readonly logoAssetPath?: string;
  readonly faviconSvg?: string;
  readonly favicon32?: string;
  readonly favicon16?: string;
  readonly ogImagePath?: string;
}

declare const __BRAND_CONFIG__: Partial<BrandConfig> | undefined;

export interface BrandProfile {
  readonly config: BrandConfig;
  readonly name: string;
  readonly slug: string;
  readonly tagline: string;
  readonly description: string;
  readonly ogImageAlt: string;
  readonly homeTitle: string;
  readonly exportStem: string;
  readonly adminEmail: string;
  readonly pageTitle: (page: string | null | undefined) => string;
  readonly displayBrand: (text: string) => string;
  readonly exportFilename: (suffix: string) => string;
}

function normalizeBrandSlug(raw: string | undefined, fallbackName: string): string {
  const source = (raw ?? fallbackName).trim().toLowerCase();
  const ascii = source
    .normalize("NFD")
    .replace(/[\u0300-\u036f]/g, "")
    .replace(/[^a-z0-9]+/g, "-")
    .replace(/^-+|-+$/g, "");
  return ascii || "app";
}

export function createBrandProfile(override?: Partial<BrandConfig>): BrandProfile {
  const merged: BrandConfig = {
    ...defaultBrandJson,
    ...(override ?? {}),
  };
  const name = merged.name.trim() || defaultBrandJson.name;
  const slug = normalizeBrandSlug(merged.slug, name);
  const tagline = merged.tagline.trim() || defaultBrandJson.tagline;
  const descSummary = merged.descriptionSummary.trim() || defaultBrandJson.descriptionSummary;
  const ogAltSummary = merged.ogImageAltSummary.trim() || defaultBrandJson.ogImageAltSummary;
  const homeTitle = `${name} — ${tagline}`;
  const description = `${name} — ${descSummary}`;
  const ogImageAlt = `${name} — ${ogAltSummary}`;
  const exportStem = `${slug}-simulation`;

  const pageTitle = (page: string | null | undefined): string =>
    page ? `${page} | ${name}` : homeTitle;

  const displayBrand = (text: string): string => text.replace(/\bAlgoSim\b/g, name);

  const exportFilename = (suffix: string): string =>
    `${slug}-${suffix.replace(/^-+/, "")}`;

  return {
    config: { ...merged, name, slug, tagline, descriptionSummary: descSummary, ogImageAltSummary: ogAltSummary },
    name,
    slug,
    tagline,
    description,
    ogImageAlt,
    homeTitle,
    exportStem,
    adminEmail: `admin@${slug}.edu.vn`,
    pageTitle,
    displayBrand,
    exportFilename,
  };
}

const activeBrandOverride: Partial<BrandConfig> | undefined =
  typeof __BRAND_CONFIG__ === "object" && __BRAND_CONFIG__ !== null
    ? __BRAND_CONFIG__
    : undefined;

export const BRAND_PROFILE: BrandProfile = createBrandProfile(activeBrandOverride);
export const BRAND_CONFIG: BrandConfig = BRAND_PROFILE.config;

/**
 * Authoritative display identity for user-facing copy, metadata, and downloads.
 * Compatibility-sensitive technical identifiers (`algosim.*` storage keys,
 * cookie `algosim_session`, `X-Axo-Client-Session`, CSS classes) stay stable.
 */
export const BRAND_NAME = BRAND_PROFILE.name;
export const BRAND_SLUG = BRAND_PROFILE.slug;
export const BRAND_TAGLINE = BRAND_PROFILE.tagline;
export const BRAND_DESCRIPTION = BRAND_PROFILE.description;
export const BRAND_OG_IMAGE_ALT = BRAND_PROFILE.ogImageAlt;
export const HOME_TITLE = BRAND_PROFILE.homeTitle;
export const BRAND_EXPORT_STEM = BRAND_PROFILE.exportStem;

export function brandExportFilename(suffix: string): string {
  return BRAND_PROFILE.exportFilename(suffix);
}

/** Browser tab title: "<page> | <Brand>", or the home title for the home page. */
export function pageTitle(page: string | null | undefined): string {
  return BRAND_PROFILE.pageTitle(page);
}

/** Learner-facing copy that may still carry the historical pre-release product name. */
export function displayBrand(text: string): string {
  return BRAND_PROFILE.displayBrand(text);
}
