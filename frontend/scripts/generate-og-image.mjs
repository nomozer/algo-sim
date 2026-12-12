import { createHash } from "node:crypto";
import { createRequire } from "node:module";
import { copyFileSync, existsSync, mkdirSync, readFileSync, writeFileSync } from "node:fs";
import { dirname, isAbsolute, relative, resolve } from "node:path";
import { fileURLToPath, pathToFileURL } from "node:url";
import { loadEnv } from "vite";
import {
  escapeHtmlAttr,
  extractDisplayDomain,
  parsePublicSiteOrigin,
} from "../src/utils/public-origin-policy.mjs";

const __dirname = dirname(fileURLToPath(import.meta.url));
export const DEFAULT_FRONTEND_DIR = resolve(__dirname, "..");
export const EXPECTED_OG_WIDTH = 1200;
export const EXPECTED_OG_HEIGHT = 630;
export const OG_LOCK_SCHEMA_VERSION = "og-image-lock/1";
export const DEFAULT_OG_LOCK_REL = "scripts/og-image.lock.json";
const PNG_SIGNATURE = Buffer.from([0x89, 0x50, 0x4e, 0x47, 0x0d, 0x0a, 0x1a, 0x0a]);

function sha256Hex(data) {
  return createHash("sha256").update(data).digest("hex");
}

function normalizeLf(text) {
  return String(text ?? "").replace(/\r\n/g, "\n").replace(/\r/g, "\n");
}

function normalizeBrandSlug(raw, fallbackName) {
  const source = String(raw ?? fallbackName ?? "").trim().toLowerCase();
  const ascii = source
    .normalize("NFD")
    .replace(/[\u0300-\u036f]/g, "")
    .replace(/[^a-z0-9]+/g, "-")
    .replace(/^-+|-+$/g, "");
  return ascii || "app";
}

export function parsePngDimensions(pngBytes) {
  const buf = Buffer.isBuffer(pngBytes) ? pngBytes : Buffer.from(pngBytes);
  if (buf.length < 24 || !buf.subarray(0, 8).equals(PNG_SIGNATURE)) {
    throw new Error("Invalid PNG file: missing PNG signature.");
  }
  if (buf.subarray(12, 16).toString("ascii") !== "IHDR") {
    throw new Error("Invalid PNG file: missing IHDR chunk.");
  }
  return {
    width: buf.readUInt32BE(16),
    height: buf.readUInt32BE(20),
  };
}

function parseCliArgs(argv) {
  const opts = {
    siteUrl: undefined,
    brandPath: undefined,
    outPath: undefined,
    lockPath: undefined,
    allowPreviewDomain: false,
    checkOnly: false,
  };
  for (let i = 0; i < argv.length; i += 1) {
    const arg = argv[i];
    if (arg === "--site-url" && i + 1 < argv.length) {
      opts.siteUrl = argv[++i];
    } else if (arg === "--brand" && i + 1 < argv.length) {
      opts.brandPath = argv[++i];
    } else if (arg === "--out" && i + 1 < argv.length) {
      opts.outPath = argv[++i];
    } else if (arg === "--lock" && i + 1 < argv.length) {
      opts.lockPath = argv[++i];
    } else if (arg === "--allow-preview-domain") {
      opts.allowPreviewDomain = true;
    } else if (arg === "--check") {
      opts.checkOnly = true;
    }
  }
  return opts;
}

function sanitizeHexColor(raw, fallback = "#0075de") {
  const val = String(raw ?? "").trim();
  return /^#[0-9a-fA-F]{6}$/.test(val) ? val.toLowerCase() : fallback;
}

function formatLogoSvgMarkup(rawSvg, brand) {
  const w = Number.isFinite(Number(brand.ogLogoWidth)) && Number(brand.ogLogoWidth) > 0
    ? Number(brand.ogLogoWidth)
    : 52;
  const h = Number.isFinite(Number(brand.ogLogoHeight)) && Number(brand.ogLogoHeight) > 0
    ? Number(brand.ogLogoHeight)
    : 44;
  const trimmed = normalizeLf(rawSvg).trim();
  const openTagMatch = /^<svg\b([^>]*)>/i.exec(trimmed);
  if (!openTagMatch) {
    throw new Error("Invalid SVG logo asset: missing opening <svg> element.");
  }
  let attrs = openTagMatch[1] ?? "";
  attrs = attrs
    .replace(/\b(width|height|aria-hidden|focusable)\s*=\s*(?:"[^"]*"|'[^']*')/gi, "")
    .trim();
  if (typeof brand.ogLogoViewBox === "string" && brand.ogLogoViewBox.trim()) {
    attrs = attrs.replace(/\bviewBox\s*=\s*(?:"[^"]*"|'[^']*')/gi, "").trim();
    attrs = `${attrs} viewBox="${escapeHtmlAttr(brand.ogLogoViewBox.trim())}"`.trim();
  }
  const newOpen = `<svg ${attrs} width="${w}" height="${h}" aria-hidden="true">`.replace(/\s+/g, " ");
  return newOpen + trimmed.slice(openTagMatch[0].length);
}

/**
 * Resolves and validates brand config + public domain for deterministic OG generation.
 * Rejects missing/invalid origins, `http://`, localhost/loopback, and (unless opted in)
 * ephemeral preview hosts so `localhost` or stale staging domains never leak into OG assets.
 */
export function resolveOgRenderInputs({
  brandPath,
  siteUrl,
  allowPreviewDomain = false,
  env = process.env,
  frontendDir = DEFAULT_FRONTEND_DIR,
} = {}) {
  const requestedBrand = (brandPath ?? env.BRAND_CONFIG_PATH ?? "").trim();
  const resolvedBrandPath = requestedBrand
    ? (isAbsolute(requestedBrand) ? requestedBrand : resolve(frontendDir, requestedBrand))
    : resolve(frontendDir, "src/brand.json");
  const brand = JSON.parse(readFileSync(resolvedBrandPath, "utf8"));
  const name = typeof brand.name === "string" ? brand.name.trim() : "";
  if (!name) {
    throw new Error(`Invalid brand config (${resolvedBrandPath}): missing "name".`);
  }

  let rawSiteUrl;
  if (siteUrl !== undefined) {
    rawSiteUrl = String(siteUrl);
  } else if (Object.prototype.hasOwnProperty.call(env, "VITE_PUBLIC_SITE_URL")) {
    rawSiteUrl = String(env.VITE_PUBLIC_SITE_URL ?? "");
  } else {
    const prodEnv = loadEnv("production", frontendDir, "VITE_");
    rawSiteUrl = String(prodEnv.VITE_PUBLIC_SITE_URL ?? "");
  }

  const displayDomain = extractDisplayDomain(rawSiteUrl, {
    requireHttps: true,
    disallowLocalhost: true,
    disallowPreviewHosts: !allowPreviewDomain,
  });
  if (!displayDomain) {
    throw new Error(
      `Refusing to generate OG image: VITE_PUBLIC_SITE_URL="${rawSiteUrl}" is missing or invalid ` +
        `(requires non-loopback https:// origin${allowPreviewDomain ? "" : " and non-preview host"}).`,
    );
  }

  const logoRel = typeof brand.logoAssetPath === "string" && brand.logoAssetPath.trim()
    ? brand.logoAssetPath.trim()
    : "public/favicon.svg";
  const resolvedLogoPath = isAbsolute(logoRel) ? logoRel : resolve(frontendDir, logoRel);
  const logoMarkup = formatLogoSvgMarkup(readFileSync(resolvedLogoPath, "utf8"), brand);

  return {
    brand: {
      ...brand,
      name,
      accentColor: sanitizeHexColor(brand.accentColor, "#0075de"),
      ogHeadlineLines:
        Array.isArray(brand.ogHeadlineLines) && brand.ogHeadlineLines.length > 0
          ? brand.ogHeadlineLines.map((l) => String(l))
          : ["Mô phỏng hình học", "không gian"],
      ogHeadlineAccent:
        typeof brand.ogHeadlineAccent === "string" ? brand.ogHeadlineAccent : "3D",
    },
    displayDomain,
    logoMarkup,
  };
}

function domainFontSizePx(domain) {
  if (domain.length > 44) return 16;
  if (domain.length > 32) return 18;
  return 22;
}

export function buildOgHtml({ brand, displayDomain, logoMarkup }) {
  const accent = sanitizeHexColor(brand.accentColor, "#0075de");
  const lines = brand.ogHeadlineLines.map((line) => escapeHtmlAttr(line));
  const headlineBody =
    lines.length > 1
      ? `${lines[0]}<br />\n          ${lines.slice(1).join(" ")}`
      : (lines[0] ?? "");
  const accentSpan = brand.ogHeadlineAccent
    ? ` <span class="accent">${escapeHtmlAttr(brand.ogHeadlineAccent)}</span>`
    : "";
  const domainPx = domainFontSizePx(displayDomain);

  return normalizeLf(`<!doctype html>
<html lang="vi">
  <head>
    <meta charset="UTF-8" />
    <style>
      * {
        box-sizing: border-box;
        margin: 0;
        padding: 0;
      }
      html,
      body {
        width: 1200px;
        height: 630px;
        overflow: hidden;
        background: #ffffff;
        color: #000000;
        font-family: "Inter", "Segoe UI", -apple-system, BlinkMacSystemFont, Helvetica, Arial, sans-serif;
        -webkit-font-smoothing: antialiased;
        text-rendering: geometricPrecision;
      }
      .canvas {
        width: 1200px;
        height: 630px;
        position: relative;
        overflow: hidden;
        background: #ffffff;
      }
      .editorial {
        position: relative;
        z-index: 2;
        width: 580px;
        height: 630px;
        padding: 78px 0 74px 88px;
      }
      .brand-lockup {
        display: inline-flex;
        align-items: center;
        gap: 14px;
      }
      .brand-wordmark {
        font-size: 46px;
        font-weight: 700;
        line-height: 1;
        letter-spacing: -0.03em;
        color: #000000;
      }
      .brand-rule {
        margin-top: 64px;
        width: 56px;
        height: 4px;
        background: ${accent};
        border-radius: 2px;
      }
      .headline {
        margin-top: 28px;
        font-size: 50px;
        font-weight: 700;
        line-height: 1.18;
        letter-spacing: -0.028em;
        color: #000000;
        white-space: nowrap;
      }
      .headline .accent {
        color: ${accent};
      }
      .domain {
        position: absolute;
        left: 88px;
        bottom: 76px;
        max-width: 480px;
        font-size: ${domainPx}px;
        font-weight: 600;
        line-height: 1.2;
        letter-spacing: 0.005em;
        color: #31302e;
        white-space: nowrap;
        overflow: hidden;
        text-overflow: ellipsis;
      }
      .geometry-stage {
        position: absolute;
        left: 585px;
        top: -54px;
        width: 820px;
        height: 740px;
        z-index: 1;
        pointer-events: none;
      }
      .geometry-stage svg {
        display: block;
        width: 820px;
        height: 740px;
      }
      .geo-face-soft {
        fill: #f6f5f4;
        fill-opacity: 0.80;
      }
      .geo-face-tint {
        fill: #dcebfa;
        fill-opacity: 0.56;
      }
      .geo-face-tint-strong {
        fill: #dcebfa;
        fill-opacity: 0.84;
      }
      .geo-edge-hidden {
        stroke: #a39e98;
        stroke-width: 1.3;
        stroke-dasharray: 4.5 4;
        stroke-linecap: round;
        fill: none;
      }
      .geo-edge-main {
        stroke: #000000;
        stroke-width: 1.75;
        stroke-opacity: 0.90;
        stroke-linecap: round;
        stroke-linejoin: round;
        fill: none;
      }
      .geo-accent-main {
        stroke: ${accent};
        stroke-width: 2.35;
        stroke-linecap: round;
        stroke-linejoin: round;
        fill: none;
      }
      .geo-vertex {
        fill: #005bab;
      }
    </style>
  </head>
  <body>
    <main class="canvas">
      <div class="editorial">
        <div class="brand-lockup">
          ${logoMarkup}
          <span class="brand-wordmark">${escapeHtmlAttr(brand.name)}</span>
        </div>

        <div class="brand-rule"></div>

        <h1 class="headline">
          ${headlineBody}${accentSpan}
        </h1>

        <div class="domain">${escapeHtmlAttr(displayDomain)}</div>
      </div>

      <div class="geometry-stage" aria-hidden="true">
        <svg viewBox="54 42 372 336" fill="none">
          <path
            class="geo-face-soft"
            d="M265.9 342.4 L272.3 361.0 L352.0 294.0 L394.8 234.1 L341.6 263.9 Z M128.0 126.0 L85.2 185.9 L107.4 294.2 L163.9 301.1 L176.7 197.1 Z M265.9 342.4 L163.9 301.1 L107.4 294.2 L174.3 331.2 L272.3 361.0 Z M341.6 263.9 L394.8 234.1 L372.6 125.8 L305.7 88.8 L286.5 174.2 Z"
          />
          <path
            class="geo-face-tint"
            d="M305.7 88.8 L207.7 59.0 L128.0 126.0 L176.7 197.1 L286.5 174.2 Z"
          />
          <path
            class="geo-face-tint-strong"
            d="M176.7 197.1 L163.9 301.1 L265.9 342.4 L341.6 263.9 L286.5 174.2 Z"
          />
          <path
            class="geo-edge-hidden"
            d="M193.5 245.8 L174.3 331.2 M193.5 245.8 L138.4 156.1 M193.5 245.8 L303.3 222.9 M214.1 77.6 L138.4 156.1 M214.1 77.6 L207.7 59.0 M214.1 77.6 L316.1 118.9 M352.0 294.0 L303.3 222.9 M372.6 125.8 L316.1 118.9 M138.4 156.1 L85.2 185.9 M303.3 222.9 L316.1 118.9"
          />
          <path
            class="geo-edge-main"
            d="M352.0 294.0 L394.8 234.1 M352.0 294.0 L272.3 361.0 M372.6 125.8 L394.8 234.1 M372.6 125.8 L305.7 88.8 M107.4 294.2 L174.3 331.2 M107.4 294.2 L163.9 301.1 M107.4 294.2 L85.2 185.9 M128.0 126.0 L207.7 59.0 M128.0 126.0 L85.2 185.9 M128.0 126.0 L176.7 197.1 M265.9 342.4 L272.3 361.0 M286.5 174.2 L305.7 88.8 M174.3 331.2 L272.3 361.0 M207.7 59.0 L305.7 88.8 M394.8 234.1 L341.6 263.9"
          />
          <path
            class="geo-accent-main"
            d="M265.9 342.4 L163.9 301.1 M265.9 342.4 L341.6 263.9 M286.5 174.2 L341.6 263.9 M286.5 174.2 L176.7 197.1 M163.9 301.1 L176.7 197.1"
          />
          <path
            class="geo-vertex"
            d="M176.7 194.1 L179.7 197.1 L176.7 200.1 L173.7 197.1 Z M163.9 298.1 L166.9 301.1 L163.9 304.1 L160.9 301.1 Z M265.9 339.4 L268.9 342.4 L265.9 345.4 L262.9 342.4 Z M341.6 260.9 L344.6 263.9 L341.6 266.9 L338.6 263.9 Z M286.5 171.2 L289.5 174.2 L286.5 177.2 L283.5 174.2 Z"
          />
        </svg>
      </div>
    </main>
  </body>
</html>`);
}

function resolveOgSpec({
  brandPath,
  siteUrl,
  allowPreviewDomain = false,
  env = process.env,
  frontendDir = DEFAULT_FRONTEND_DIR,
} = {}) {
  const inputs = resolveOgRenderInputs({ brandPath, siteUrl, allowPreviewDomain, env, frontendDir });
  const html = buildOgHtml(inputs);
  const brandSlug = normalizeBrandSlug(inputs.brand.slug, inputs.brand.name);
  const resolvedBrandConfigHash = sha256Hex(
    JSON.stringify({
      name: inputs.brand.name,
      slug: brandSlug,
      accentColor: inputs.brand.accentColor,
      ogHeadlineLines: inputs.brand.ogHeadlineLines,
      ogHeadlineAccent: inputs.brand.ogHeadlineAccent,
      ogLogoViewBox: inputs.brand.ogLogoViewBox ?? null,
      ogLogoWidth: inputs.brand.ogLogoWidth ?? null,
      ogLogoHeight: inputs.brand.ogLogoHeight ?? null,
    }),
  );
  const logoRelRaw = typeof inputs.brand.logoAssetPath === "string" && inputs.brand.logoAssetPath.trim()
    ? inputs.brand.logoAssetPath.trim()
    : "public/favicon.svg";
  const resolvedLogoPath = isAbsolute(logoRelRaw) ? logoRelRaw : resolve(frontendDir, logoRelRaw);
  const logoRel = isAbsolute(logoRelRaw)
    ? relative(frontendDir, resolvedLogoPath).replace(/\\/g, "/")
    : logoRelRaw.replace(/\\/g, "/");

  return {
    inputs,
    html,
    brandSlug,
    brandConfigSha256: resolvedBrandConfigHash,
    logoSha256: sha256Hex(inputs.logoMarkup),
    logoRel,
    renderHtmlSha256: sha256Hex(html),
  };
}

function buildLockPayload(spec, imageBytes, imageSha256, dims) {
  return {
    schemaVersion: OG_LOCK_SCHEMA_VERSION,
    brandName: spec.inputs.brand.name,
    brandSlug: spec.brandSlug,
    displayDomain: spec.inputs.displayDomain,
    width: dims.width,
    height: dims.height,
    imageBytes,
    imageSha256,
    renderHtmlSha256: spec.renderHtmlSha256,
    brandConfigSha256: spec.brandConfigSha256,
    logoSha256: spec.logoSha256,
    generatorScript: "scripts/generate-og-image.mjs",
  };
}

function formatRegenHint(siteUrl, allowPreviewDomain) {
  const normalizedOrigin = siteUrl ? parsePublicSiteOrigin(siteUrl, {
    requireHttps: true,
    disallowLocalhost: true,
    disallowPreviewHosts: !allowPreviewDomain,
  }) : null;
  const previewFlag = allowPreviewDomain ? " -- --allow-preview-domain" : "";
  if (normalizedOrigin) {
    return `VITE_PUBLIC_SITE_URL=${normalizedOrigin} npm --prefix frontend run og:generate${previewFlag}`;
  }
  return `npm --prefix frontend run og:generate${previewFlag}`;
}

/**
 * Lightweight, zero-Chromium verification that the generated OG PNG matches
 * current brand config, logo SVG, resolved domain, PNG 1200x630 header, and lockfile.
 */
export function verifyOgImageSync({
  siteUrl,
  brandPath,
  ogImagePath,
  lockPath,
  allowPreviewDomain = false,
  env = process.env,
  frontendDir = DEFAULT_FRONTEND_DIR,
} = {}) {
  const defaultOgPath = resolve(frontendDir, "public/og-image.png");
  const resolvedOgPath = ogImagePath
    ? (isAbsolute(ogImagePath) ? ogImagePath : resolve(frontendDir, ogImagePath))
    : defaultOgPath;
  const resolvedLockPath = lockPath
    ? (isAbsolute(lockPath) ? lockPath : resolve(frontendDir, lockPath))
    : resolve(frontendDir, DEFAULT_OG_LOCK_REL);

  const spec = resolveOgSpec({ brandPath, siteUrl, allowPreviewDomain, env, frontendDir });
  const regenHint = formatRegenHint(siteUrl, allowPreviewDomain);

  if (!existsSync(resolvedOgPath)) {
    throw new Error(
      `Open Graph image sync check failed: missing OG image at "${relative(frontendDir, resolvedOgPath) || "public/og-image.png"}". Regenerate with: ${regenHint}`,
    );
  }
  const pngBytes = readFileSync(resolvedOgPath);
  const dims = parsePngDimensions(pngBytes);
  if (dims.width !== EXPECTED_OG_WIDTH || dims.height !== EXPECTED_OG_HEIGHT) {
    throw new Error(
      `Open Graph image sync check failed: expected ${EXPECTED_OG_WIDTH}x${EXPECTED_OG_HEIGHT} px PNG, found ${dims.width}x${dims.height}. Regenerate with: ${regenHint}`,
    );
  }
  const actualImageSha256 = sha256Hex(pngBytes);

  if (!existsSync(resolvedLockPath)) {
    throw new Error(
      `Open Graph image sync check failed: missing lock metadata at "${relative(frontendDir, resolvedLockPath) || DEFAULT_OG_LOCK_REL}". Regenerate with: ${regenHint}`,
    );
  }
  let lock;
  try {
    lock = JSON.parse(readFileSync(resolvedLockPath, "utf8"));
  } catch (err) {
    throw new Error(
      `Open Graph image sync check failed: invalid JSON in "${relative(frontendDir, resolvedLockPath) || DEFAULT_OG_LOCK_REL}" (${err instanceof Error ? err.message : String(err)}). Regenerate with: ${regenHint}`,
    );
  }
  if (lock?.schemaVersion !== OG_LOCK_SCHEMA_VERSION) {
    throw new Error(
      `Open Graph image sync check failed: unsupported lock schema "${String(lock?.schemaVersion ?? "")}". Regenerate with: ${regenHint}`,
    );
  }
  if (lock.imageSha256 !== actualImageSha256 || lock.imageBytes !== pngBytes.length) {
    throw new Error(
      `Open Graph image sync check failed: PNG bytes/hash at "${relative(frontendDir, resolvedOgPath) || "public/og-image.png"}" do not match lock metadata (possible manual overwrite or stale alt-brand/domain test output). Regenerate with: ${regenHint}`,
    );
  }

  const reasons = [];
  if (lock.displayDomain !== spec.inputs.displayDomain) {
    reasons.push(
      `domain mismatch (OG image shows "${String(lock.displayDomain ?? "")}", current configuration resolves to "${spec.inputs.displayDomain}")`,
    );
  }
  if (lock.brandName !== spec.inputs.brand.name || lock.brandSlug !== spec.brandSlug || lock.brandConfigSha256 !== spec.brandConfigSha256) {
    reasons.push(
      `brand configuration mismatch (OG image was generated for "${String(lock.brandName ?? "")}" / "${String(lock.brandSlug ?? "")}", current config is "${spec.inputs.brand.name}" / "${spec.brandSlug}")`,
    );
  }
  if (lock.logoSha256 !== spec.logoSha256) {
    reasons.push(
      `logo SVG asset ("${spec.logoRel}") changed since OG image was generated`,
    );
  }
  if (reasons.length === 0 && lock.renderHtmlSha256 !== spec.renderHtmlSha256) {
    reasons.push("OG render template in scripts/generate-og-image.mjs changed since OG image was generated");
  }

  if (reasons.length > 0) {
    throw new Error(
      `Open Graph image sync check failed:\n- ${reasons.join("\n- ")}\nRegenerate with: ${regenHint}`,
    );
  }

  return {
    ok: true,
    brandName: spec.inputs.brand.name,
    brandSlug: spec.brandSlug,
    displayDomain: spec.inputs.displayDomain,
    width: dims.width,
    height: dims.height,
    imageBytes: pngBytes.length,
    imageSha256: actualImageSha256,
    renderHtmlSha256: spec.renderHtmlSha256,
  };
}

export async function generateOgImage({
  siteUrl,
  brandPath,
  outPath,
  lockPath,
  allowPreviewDomain = false,
  frontendDir = DEFAULT_FRONTEND_DIR,
} = {}) {
  const spec = resolveOgSpec({ brandPath, siteUrl, allowPreviewDomain, frontendDir });
  const defaultOut = resolve(frontendDir, "public/og-image.png");
  const resolvedOut = outPath
    ? (isAbsolute(outPath) ? outPath : resolve(process.cwd(), outPath))
    : defaultOut;
  mkdirSync(dirname(resolvedOut), { recursive: true });

  const require = createRequire(resolve(frontendDir, "package.json"));
  const { chromium } = require("playwright");
  const browser = await chromium.launch({ headless: true });
  try {
    const context = await browser.newContext({
      viewport: { width: EXPECTED_OG_WIDTH, height: EXPECTED_OG_HEIGHT },
      deviceScaleFactor: 1,
    });
    const page = await context.newPage();
    await page.setContent(spec.html, { waitUntil: "load" });
    await page.evaluate(() => document.fonts?.ready);
    await page.screenshot({ path: resolvedOut, type: "png" });
  } finally {
    await browser.close();
  }

  const pngBytes = readFileSync(resolvedOut);
  const dims = parsePngDimensions(pngBytes);
  if (dims.width !== EXPECTED_OG_WIDTH || dims.height !== EXPECTED_OG_HEIGHT) {
    throw new Error(`Generated OG PNG has unexpected dimensions ${dims.width}x${dims.height}`);
  }
  const imageSha256 = sha256Hex(pngBytes);

  const isDefaultPublicOut =
    process.platform === "win32"
      ? resolvedOut.toLowerCase() === defaultOut.toLowerCase()
      : resolvedOut === defaultOut;
  let writtenLockPath = null;
  if (lockPath !== undefined || isDefaultPublicOut) {
    const resolvedLockPath = lockPath
      ? (isAbsolute(lockPath) ? lockPath : resolve(process.cwd(), lockPath))
      : resolve(frontendDir, DEFAULT_OG_LOCK_REL);
    mkdirSync(dirname(resolvedLockPath), { recursive: true });
    const payload = buildLockPayload(spec, pngBytes.length, imageSha256, dims);
    writeFileSync(resolvedLockPath, JSON.stringify(payload, null, 2) + "\n", "utf8");
    writtenLockPath = resolvedLockPath;
  }

  return {
    outPath: resolvedOut,
    lockPath: writtenLockPath,
    displayDomain: spec.inputs.displayDomain,
    brandName: spec.inputs.brand.name,
    imageBytes: pngBytes.length,
    imageSha256,
  };
}

const isEntrypoint =
  typeof process !== "undefined" &&
  process.argv[1] &&
  pathToFileURL(resolve(process.argv[1])).href === import.meta.url;

if (isEntrypoint) {
  const cli = parseCliArgs(process.argv.slice(2));
  if (cli.checkOnly) {
    const verified = verifyOgImageSync({
      siteUrl: cli.siteUrl,
      brandPath: cli.brandPath,
      ogImagePath: cli.outPath,
      lockPath: cli.lockPath,
      allowPreviewDomain: cli.allowPreviewDomain,
    });
    console.log("OG_IMAGE_SYNC_OK", verified);
  } else {
    const res = await generateOgImage(cli);
    // Optionally sync dist copy when dist exists without forcing full rebuild in quick asset updates.
    if (!cli.outPath) {
      const distOg = resolve(DEFAULT_FRONTEND_DIR, "dist/og-image.png");
      try {
        copyFileSync(res.outPath, distOg);
      } catch {
        // dist may not exist yet before build
      }
    }
    console.log("OG_IMAGE_GENERATED", res);
  }
}
