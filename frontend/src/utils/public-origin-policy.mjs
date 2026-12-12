const LOCAL_DEV_SUFFIXES = [".localhost", ".local", ".invalid"];
const KNOWN_PREVIEW_SUFFIXES = [
  ".vercel.app",
  ".vercel.dev",
  ".netlify.app",
  ".pages.dev",
  ".ngrok-free.app",
  ".ngrok.io",
  ".trycloudflare.com",
  ".loca.lt",
];

/**
 * Checks whether a hostname targets localhost, loopback, or local-only TLD space.
 * @param {string} hostname
 * @returns {boolean}
 */
export function isLocalOrLoopbackHostname(hostname) {
  const h = String(hostname ?? "").trim().toLowerCase().replace(/^\[|\]$/g, "");
  if (!h) return true;
  if (h === "localhost" || h === "0.0.0.0" || h === "::1" || h === "::") return true;
  if (h.startsWith("::ffff:7f")) return true;
  if (/^127(?:\.\d{1,3}){3}$/.test(h)) return true;
  return LOCAL_DEV_SUFFIXES.some((suffix) => h.endsWith(suffix));
}

/**
 * Checks whether a hostname belongs to ephemeral deployment preview / tunnel providers.
 * @param {string} hostname
 * @returns {boolean}
 */
export function isKnownPreviewHostname(hostname) {
  const h = String(hostname ?? "").trim().toLowerCase().replace(/^\[|\]$/g, "");
  if (!h) return false;
  return KNOWN_PREVIEW_SUFFIXES.some((suffix) => h === suffix.slice(1) || h.endsWith(suffix));
}

/**
 * Parses and normalizes an `http://` or `https://` public site origin.
 * Rejects empty values, userinfo (`user@host`), paths (`/subpath`, `//`),
 * query strings, hashes, whitespace, backslashes, malformed hostnames,
 * and optional production constraints (`requireHttps`, `disallowLocalhost`, `disallowPreviewHosts`).
 *
 * @param {string | null | undefined} raw
 * @param {{ requireHttps?: boolean; disallowLocalhost?: boolean; disallowPreviewHosts?: boolean }} [options]
 * @returns {string | null}
 */
export function parsePublicSiteOrigin(raw, options = {}) {
  if (typeof raw !== "string") return null;
  let val = raw.trim();
  if (
    val.length >= 2 &&
    val[0] === val[val.length - 1] &&
    (val[0] === '"' || val[0] === "'")
  ) {
    val = val.slice(1, -1).trim();
  }
  if (!val || /\s|\\/.test(val) || !/^https?:\/\//i.test(val) || val.includes("@")) {
    return null;
  }
  const normalizedInput = val.endsWith("/") ? val.slice(0, -1) : val;
  if (!normalizedInput || normalizedInput.endsWith("/")) {
    return null;
  }
  try {
    const parsed = new URL(normalizedInput);
    if (parsed.protocol !== "http:" && parsed.protocol !== "https:") return null;
    if (options.requireHttps && parsed.protocol !== "https:") return null;
    if (parsed.username !== "" || parsed.password !== "") return null;
    if (
      !parsed.hostname ||
      parsed.hostname.includes("..") ||
      parsed.hostname.startsWith(".") ||
      parsed.hostname.endsWith(".")
    ) {
      return null;
    }
    if (options.disallowLocalhost && isLocalOrLoopbackHostname(parsed.hostname)) return null;
    if (options.disallowPreviewHosts && isKnownPreviewHostname(parsed.hostname)) return null;
    if (parsed.pathname !== "/" && parsed.pathname !== "") return null;
    if (parsed.search !== "" || parsed.hash !== "") return null;
    return parsed.origin.toLowerCase();
  } catch {
    return null;
  }
}

/**
 * Extracts validated ASCII hostname (without scheme, port, or path) from a public site URL.
 * @param {string | null | undefined} raw
 * @param {{ requireHttps?: boolean; disallowLocalhost?: boolean; disallowPreviewHosts?: boolean }} [options]
 * @returns {string | null}
 */
export function extractDisplayDomain(raw, options = {}) {
  const origin = parsePublicSiteOrigin(raw, options);
  if (!origin) return null;
  try {
    return new URL(origin).hostname.toLowerCase();
  } catch {
    return null;
  }
}

/**
 * Escapes HTML attribute / text metacharacters for safe build-time HTML substitution.
 * @param {string} value
 * @returns {string}
 */
export function escapeHtmlAttr(value) {
  return String(value ?? "")
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;")
    .replace(/'/g, "&#39;");
}

/**
 * Replaces neutral build-time URL & brand placeholders in `frontend/index.html`.
 * @param {string} html
 * @param {{
 *   siteOrigin: string;
 *   brand: {
 *     name: string;
 *     tagline: string;
 *     descriptionSummary: string;
 *     ogImageAltSummary: string;
 *   };
 * }} params
 * @returns {string}
 */
export function renderPublicIndexHtml(html, { siteOrigin, brand }) {
  const name = String(brand?.name ?? "").trim();
  const tagline = String(brand?.tagline ?? "").trim();
  const descriptionSummary = String(brand?.descriptionSummary ?? "").trim();
  const ogImageAltSummary = String(brand?.ogImageAltSummary ?? "").trim();
  const homeTitle = tagline ? `${name} — ${tagline}` : name;
  const description = descriptionSummary ? `${name} — ${descriptionSummary}` : name;
  const ogImageAlt = ogImageAltSummary ? `${name} — ${ogImageAltSummary}` : name;

  return String(html)
    .replace(/%PUBLIC_SITE_URL%/g, escapeHtmlAttr(siteOrigin))
    .replace(/%BRAND_HOME_TITLE%/g, escapeHtmlAttr(homeTitle))
    .replace(/%BRAND_DESCRIPTION%/g, escapeHtmlAttr(description))
    .replace(/%BRAND_OG_IMAGE_ALT%/g, escapeHtmlAttr(ogImageAlt))
    .replace(/%BRAND_NAME%/g, escapeHtmlAttr(name));
}
