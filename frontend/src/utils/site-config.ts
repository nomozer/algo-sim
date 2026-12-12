import {
  extractDisplayDomain,
  isKnownPreviewHostname,
  isLocalOrLoopbackHostname,
  parsePublicSiteOrigin,
  type ParsePublicSiteOriginOptions,
} from "./public-origin-policy.mjs";

export {
  extractDisplayDomain,
  isKnownPreviewHostname,
  isLocalOrLoopbackHostname,
  parsePublicSiteOrigin,
  type ParsePublicSiteOriginOptions,
};

declare const __PUBLIC_SITE_ORIGIN__: string | undefined;

export interface ResolvePublicSiteOriginOptions extends ParsePublicSiteOriginOptions {
  readonly raw?: string | null;
  readonly requireConfigured?: boolean;
  readonly fallback?: string;
}

/**
 * Resolves a validated public site origin without falling back to any hardcoded
 * legacy production domain when configuration is missing or invalid.
 */
export function resolvePublicSiteOrigin(options: ResolvePublicSiteOriginOptions = {}): string {
  const {
    raw,
    requireConfigured = false,
    fallback,
    requireHttps = false,
    disallowLocalhost = false,
    disallowPreviewHosts = false,
  } = options;
  const policy = { requireHttps, disallowLocalhost, disallowPreviewHosts };
  const trimmed = typeof raw === "string" ? raw.trim() : "";
  if (trimmed !== "") {
    const parsed = parsePublicSiteOrigin(trimmed, policy);
    if (!parsed) {
      throw new Error(
        `Invalid public site URL: "${trimmed}" (expected valid ${requireHttps ? "https://" : "http(s)://"} origin without path/query/hash).`,
      );
    }
    return parsed;
  }
  if (fallback !== undefined && fallback !== "") {
    const parsedFallback = parsePublicSiteOrigin(fallback, policy);
    if (!parsedFallback) {
      throw new Error(`Invalid fallback public site URL: "${fallback}".`);
    }
    return parsedFallback;
  }
  if (requireConfigured) {
    throw new Error("Missing required VITE_PUBLIC_SITE_URL configuration.");
  }
  return "";
}

/**
 * Returns the configured public origin for the current build/runtime (`""` if unconfigured).
 */
export function getPublicSiteOrigin(): string {
  if (typeof __PUBLIC_SITE_ORIGIN__ === "string" && __PUBLIC_SITE_ORIGIN__.trim() !== "") {
    return parsePublicSiteOrigin(__PUBLIC_SITE_ORIGIN__) ?? "";
  }
  try {
    const metaEnv = (import.meta as ImportMeta & { env?: Record<string, unknown> }).env;
    const raw = typeof metaEnv?.VITE_PUBLIC_SITE_URL === "string" ? metaEnv.VITE_PUBLIC_SITE_URL : "";
    return parsePublicSiteOrigin(raw) ?? "";
  } catch {
    return "";
  }
}
