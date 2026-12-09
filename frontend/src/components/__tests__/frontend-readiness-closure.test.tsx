import { execFileSync } from "node:child_process";
import { existsSync, mkdtempSync, readFileSync, rmSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { resolve } from "node:path";
import { renderToString } from "react-dom/server";
import { afterEach, beforeEach, describe, expect, it } from "vitest";
import { ALL_SAMPLE_META } from "../../data/sample-catalog-meta";
import { registerAllSimulations } from "../../simulations";
import { useAuthStore, type AuthUser } from "../../state/auth";
import { useAppStore } from "../../state/store";
import {
  DEFAULT_OG_IMAGE,
  SITE_ORIGIN,
  applyDocumentSeoMetadata,
  resolveDocumentSeoMetadata,
} from "../../utils/seo-metadata";
import {
  extractDisplayDomain,
  getPublicSiteOrigin,
  isKnownPreviewHostname,
  isLocalOrLoopbackHostname,
  parsePublicSiteOrigin,
  resolvePublicSiteOrigin,
} from "../../utils/site-config";
import {
  buildOgHtml,
  parsePngDimensions,
  resolveOgRenderInputs,
  verifyOgImageSync,
} from "../../../scripts/generate-og-image.mjs";
import { buildPublicLibraryShareUrl, buildShareLinkUrl } from "../../state/sharing";
import { AccountSettingsModal } from "../AccountSettingsModal";
import { AdminWorkspaceView } from "../AdminWorkspaceView";
import { HomeView } from "../HomeView";
import { LandingView } from "../LandingView";
import { LibraryView } from "../LibraryView";
import { PhotoCameraView } from "../PhotoCameraView";
import { TEN_TRANG } from "../TopNav";

registerAllSimulations();

const FRONTEND_DIR = resolve(__dirname, "../../..");

const ADMIN_USER: AuthUser = {
  id: 1,
  email: "admin-seo-a11y@example.test",
  username: "admin",
  displayName: "Admin Axo",
  role: "admin",
  mustChangePassword: false,
  school: "Axo",
  emailVerified: true,
};

const STUDENT_USER: AuthUser = {
  id: 22,
  email: "student-seo-a11y@example.test",
  username: null,
  displayName: "Học sinh B",
  role: "student",
  mustChangePassword: false,
  school: "THPT Test",
  emailVerified: true,
};

function makeHeadDocumentStub() {
  const createdElements: Array<{
    tagName: string;
    attrs: Record<string, string>;
    remove: () => void;
    setAttribute: (k: string, v: string) => void;
    getAttribute: (k: string) => string | null;
  }> = [];

  const makeEl = (tagName: string) => {
    const attrs: Record<string, string> = {};
    const node = {
      tagName: tagName.toUpperCase(),
      attrs,
      setAttribute(k: string, v: string) {
        attrs[k] = v;
      },
      getAttribute(k: string) {
        return k in attrs ? attrs[k]! : null;
      },
      remove() {
        const idx = createdElements.indexOf(node);
        if (idx >= 0) createdElements.splice(idx, 1);
      },
    };
    return node;
  };

  const doc = {
    title: "",
    head: {
      appendChild(node: ReturnType<typeof makeEl>) {
        createdElements.push(node);
      },
    },
    createElement(tag: string) {
      return makeEl(tag);
    },
    querySelector(selector: string) {
      const mMeta = /^meta\[(name|property)="([^"]+)"\]$/.exec(selector);
      if (mMeta) {
        const [, attr, key] = mMeta;
        return createdElements.find((n) => n.tagName === "META" && n.attrs[attr] === key) ?? null;
      }
      if (selector === 'link[rel="canonical"]') {
        return createdElements.find((n) => n.tagName === "LINK" && n.attrs.rel === "canonical") ?? null;
      }
      return null;
    },
  };
  return { doc, createdElements };
}

describe("Frontend Readiness Closure — SEO metadata, public assets & A11Y contracts", () => {
  const prevDoc = (globalThis as { document?: unknown }).document;

  beforeEach(() => {
    useAppStore.setState({
      view: "landing",
      activeSampleId: null,
      loadingSampleId: null,
      activeHistoryId: null,
      routeFailure: null,
      accountModalOpen: false,
      accountModalTab: "profile",
    });
    useAuthStore.setState({ user: null, resolved: true });
  });

  afterEach(() => {
    (globalThis as { document?: unknown }).document = prevDoc;
    useAuthStore.setState({ user: null, resolved: true });
    Object.assign(useAuthStore.getInitialState(), useAuthStore.getState());
    useAppStore.setState({
      view: "landing",
      activeSampleId: null,
      loadingSampleId: null,
      activeHistoryId: null,
      routeFailure: null,
      accountModalOpen: false,
      accountModalTab: "profile",
    });
    Object.assign(useAppStore.getInitialState(), useAppStore.getState());
  });

  it("uses neutral placeholders in index.html, removes static public robots/sitemap, keeps 1200x630 og-image.png, and emits configured dist SEO assets", () => {
    const html = readFileSync(resolve(FRONTEND_DIR, "index.html"), "utf8");
    expect(html).toContain("<title>%BRAND_HOME_TITLE%</title>");
    expect(html).toContain('content="%BRAND_DESCRIPTION%"');
    expect(html).toContain('<link rel="canonical" href="%PUBLIC_SITE_URL%/" />');
    expect(html).toContain('<meta property="og:url" content="%PUBLIC_SITE_URL%/" />');
    expect(html).toContain('<meta property="og:image" content="%PUBLIC_SITE_URL%/og-image.png" />');
    expect(html).toContain('<meta name="twitter:card" content="summary_large_image" />');
    expect(html).toContain('<meta name="twitter:image" content="%PUBLIC_SITE_URL%/og-image.png" />');
    expect(html).not.toContain("hoclieu.tech");

    const envExample = readFileSync(resolve(FRONTEND_DIR, ".env.example"), "utf8");
    expect(envExample).toContain("VITE_PUBLIC_SITE_URL=http://localhost:3000");
    const envProd = readFileSync(resolve(FRONTEND_DIR, ".env.production"), "utf8");
    expect(envProd).toContain("VITE_PUBLIC_SITE_URL=https://hoclieu.tech");

    expect(existsSync(resolve(FRONTEND_DIR, "public/robots.txt"))).toBe(false);
    expect(existsSync(resolve(FRONTEND_DIR, "public/sitemap.xml"))).toBe(false);

    const distDir = resolve(FRONTEND_DIR, "dist");
    if (existsSync(resolve(distDir, "robots.txt")) && existsSync(resolve(distDir, "sitemap.xml")) && SITE_ORIGIN) {
      const robots = readFileSync(resolve(distDir, "robots.txt"), "utf8");
      expect(robots).toContain(`Sitemap: ${SITE_ORIGIN}/sitemap.xml`);
      for (const dis of [
        "/app",
        "/workspace",
        "/login",
        "/register",
        "/forgot",
        "/reset",
        "/verify-email",
        "/activate",
        "/admin",
        "/account",
        "/history",
        "/s/",
        "/share/",
        "/api/",
      ]) {
        expect(robots).toContain(`Disallow: ${dis}`);
      }

      const sitemap = readFileSync(resolve(distDir, "sitemap.xml"), "utf8");
      const locs = [...sitemap.matchAll(/<loc>([^<]+)<\/loc>/g)].map((m) => m[1]!);
      const publicSamples = ALL_SAMPLE_META.filter((s) => s.visibility === "public");
      expect(publicSamples).toHaveLength(11);
      const expectedLocs = [
        `${SITE_ORIGIN}/`,
        `${SITE_ORIGIN}/library`,
        ...publicSamples.map((s) => `${SITE_ORIGIN}/simulation/${s.slug}`),
      ];
      expect(locs).toEqual(expectedLocs);

      for (const internalSample of ALL_SAMPLE_META.filter((s) => s.visibility !== "public")) {
        expect(sitemap).not.toContain(internalSample.slug);
        expect(sitemap).not.toContain(internalSample.id);
      }
      expect(sitemap).not.toMatch(/\/(app|workspace|login|register|admin|account|history|s\/|share\/)/);
    }

    const ogPath = resolve(FRONTEND_DIR, "public/og-image.png");
    expect(existsSync(ogPath)).toBe(true);
    const buf = readFileSync(ogPath);
    const dims = parsePngDimensions(buf);
    expect(dims.width).toBe(1200);
    expect(dims.height).toBe(630);
    if (existsSync(resolve(distDir, "og-image.png"))) {
      const distOgBuf = readFileSync(resolve(distDir, "og-image.png"));
      expect(distOgBuf.equals(buf)).toBe(true);
    }
    if (existsSync(resolve(distDir, "index.html")) && SITE_ORIGIN) {
      const distHtml = readFileSync(resolve(distDir, "index.html"), "utf8");
      expect(distHtml).toContain("<title>Axo — Mô phỏng tương tác</title>");
      expect(distHtml).toContain("Axo — Mô phỏng hình học không gian 3D tương tác");
      expect(distHtml).toContain(`content="${SITE_ORIGIN}/og-image.png"`);
      expect(distHtml).toContain('href="/favicon.svg"');
    }
  });

  it("validates public site origins fail-closed and generates portable SEO & share URLs without hardcoded legacy domain leakage", () => {
    expect(parsePublicSiteOrigin("https://axo.example/")).toBe("https://axo.example");
    expect(parsePublicSiteOrigin("HTTPS://Axo.Example:8443/")).toBe("https://axo.example:8443");
    expect(parsePublicSiteOrigin("http://localhost:3000/")).toBe("http://localhost:3000");

    // Production policy checks: reject http://, localhost/loopback, and ephemeral preview hosts
    expect(
      parsePublicSiteOrigin("http://axo.example", { requireHttps: true, disallowLocalhost: true }),
    ).toBeNull();
    for (const localUrl of [
      "https://localhost:3000",
      "https://sub.localhost",
      "https://127.0.0.1:3000",
      "https://[::1]:3000",
      "https://demo.local",
    ]) {
      expect(
        parsePublicSiteOrigin(localUrl, { requireHttps: true, disallowLocalhost: true }),
        `must reject loopback/local origin ${localUrl} in production mode`,
      ).toBeNull();
    }
    expect(isLocalOrLoopbackHostname("[::1]")).toBe(true);
    expect(isLocalOrLoopbackHostname("127.0.0.2")).toBe(true);
    expect(isKnownPreviewHostname("axo-preview.vercel.app")).toBe(true);
    expect(
      parsePublicSiteOrigin("https://axo-preview.vercel.app", {
        requireHttps: true,
        disallowLocalhost: true,
        disallowPreviewHosts: true,
      }),
    ).toBeNull();
    expect(
      extractDisplayDomain("HTTPS://Axo.Example:8443/", { requireHttps: true, disallowLocalhost: true }),
    ).toBe("axo.example");

    for (const bad of [
      "",
      "   ",
      "axo.example",
      "javascript:alert(1)",
      "https://axo.example/subpath",
      "https://axo.example//",
      "https://axo.example?x=1",
      "https://axo.example#frag",
      "https://user:pass@axo.example",
      "https://axo..example",
      "https://.axo.example",
      "https://axo.example.",
    ]) {
      expect(parsePublicSiteOrigin(bad), `must reject invalid origin ${bad}`).toBeNull();
    }

    expect(() => resolvePublicSiteOrigin({ raw: "", requireConfigured: true })).toThrow();
    expect(() => resolvePublicSiteOrigin({ raw: "https://axo.example/bad", requireConfigured: true })).toThrow();
    expect(resolvePublicSiteOrigin({ raw: "" })).toBe("");
    expect(resolvePublicSiteOrigin({ raw: "https://axo.example/" })).toBe("https://axo.example");

    const altPublicMeta = resolveDocumentSeoMetadata({
      view: "workspace",
      activeSampleId: "chop-thiet-dien-ba-diem",
      siteOrigin: "https://axo.example/",
    });
    expect(altPublicMeta.robots).toBe("index, follow");
    expect(altPublicMeta.canonicalUrl).toBe("https://axo.example/simulation/pyramid-three-point-section");
    expect(altPublicMeta.ogImage).toBe("https://axo.example/og-image.png");
    expect(JSON.stringify(altPublicMeta)).not.toContain("hoclieu.tech");

    const { doc: altDoc } = makeHeadDocumentStub();
    (globalThis as { document?: unknown }).document = altDoc;
    applyDocumentSeoMetadata(altPublicMeta);
    expect(altDoc.querySelector('link[rel="canonical"]')?.getAttribute("href")).toBe(
      "https://axo.example/simulation/pyramid-three-point-section",
    );
    expect(altDoc.querySelector('meta[property="og:url"]')?.getAttribute("content")).toBe(
      "https://axo.example/simulation/pyramid-three-point-section",
    );
    expect(altDoc.querySelector('meta[property="og:image"]')?.getAttribute("content")).toBe(
      "https://axo.example/og-image.png",
    );
    expect(altDoc.querySelector('meta[name="twitter:image"]')?.getAttribute("content")).toBe(
      "https://axo.example/og-image.png",
    );

    const emptyOriginMeta = resolveDocumentSeoMetadata({
      view: "landing",
      isLandingPage: true,
      siteOrigin: "",
    });
    expect(emptyOriginMeta.canonicalUrl).toBeNull();
    expect(emptyOriginMeta.ogImage).toBe("");
    applyDocumentSeoMetadata(emptyOriginMeta);
    expect(altDoc.querySelector('link[rel="canonical"]')).toBeNull();
    expect(altDoc.querySelector('meta[property="og:image"]')).toBeNull();
    expect(altDoc.querySelector('meta[name="twitter:image"]')).toBeNull();

    const originPrefix = getPublicSiteOrigin();
    expect(buildPublicLibraryShareUrl("chop-thiet-dien-ba-diem")).toBe(
      `${originPrefix}/simulation/pyramid-three-point-section`,
    );
    expect(buildShareLinkUrl("shareAbc")).toBe(`${originPrefix}/s/shareAbc`);
  });

  it("completes TEN_TRANG and resolves index vs noindex/canonical accurately across public, auth, private, internal_fixture & 404 routes", () => {
    expect(TEN_TRANG.login).toBe("Đăng nhập");
    expect(TEN_TRANG.register).toBe("Đăng ký");
    expect(TEN_TRANG.forgot).toBe("Quên mật khẩu");
    expect(TEN_TRANG.reset).toBe("Đặt lại mật khẩu");
    expect(TEN_TRANG.shared).toBe("Mô phỏng chia sẻ");
    expect(TEN_TRANG.not_found).toBe("Không tìm thấy trang");

    const expectedOrigin = SITE_ORIGIN;
    const landingMeta = resolveDocumentSeoMetadata({ view: "home", isLandingPage: true });
    expect(landingMeta).toMatchObject({
      title: "Axo — Mô phỏng tương tác",
      canonicalUrl: expectedOrigin ? `${expectedOrigin}/` : null,
      robots: "index, follow",
      ogImage: DEFAULT_OG_IMAGE,
    });

    const libraryMeta = resolveDocumentSeoMetadata({ view: "library" });
    expect(libraryMeta).toMatchObject({
      title: "Thư viện | Axo",
      canonicalUrl: expectedOrigin ? `${expectedOrigin}/library` : null,
      robots: "index, follow",
    });

    const publicMeta = resolveDocumentSeoMetadata({
      view: "workspace",
      activeSampleId: "chop-thiet-dien-ba-diem",
    });
    expect(publicMeta.robots).toBe("index, follow");
    expect(publicMeta.canonicalUrl).toBe(
      expectedOrigin ? `${expectedOrigin}/simulation/pyramid-three-point-section` : null,
    );
    expect(publicMeta.title).toContain("Thiết diện hình chóp S.ABCD cắt bởi mặt phẳng (MNP) | Axo");
    expect(publicMeta.description.length).toBeGreaterThan(20);
    expect(publicMeta.description.length).toBeLessThanOrEqual(160);

    const altBrandMeta = resolveDocumentSeoMetadata({
      view: "workspace",
      activeSampleId: "chop-thiet-dien-ba-diem",
      siteOrigin: "https://geolab.example",
      brandName: "GeoLab",
    });
    expect(altBrandMeta.title).toContain("| GeoLab");
    expect(altBrandMeta.canonicalUrl).toBe("https://geolab.example/simulation/pyramid-three-point-section");
    expect(altBrandMeta.siteName).toBe("GeoLab");
    expect(JSON.stringify(altBrandMeta)).not.toContain("Axo");
    expect(JSON.stringify(altBrandMeta)).not.toContain("hoclieu.tech");

    const internalFixtureMeta = resolveDocumentSeoMetadata({
      view: "workspace",
      activeSampleId: "thiet-dien-chop",
    });
    expect(internalFixtureMeta.robots).toBe("noindex, nofollow");
    expect(internalFixtureMeta.canonicalUrl).toBeNull();

    for (const view of ["home", "login", "register", "forgot", "reset", "verify", "activate", "account", "admin", "history", "shared", "not_found"] as const) {
      const m = resolveDocumentSeoMetadata({ view, isLandingPage: false });
      expect(m.robots, `view=${view} must be noindex, nofollow`).toBe("noindex, nofollow");
      expect(m.canonicalUrl, `view=${view} must omit canonical`).toBeNull();
    }

    const { doc } = makeHeadDocumentStub();
    (globalThis as { document?: unknown }).document = doc;
    applyDocumentSeoMetadata(publicMeta);
    expect(doc.title).toBe(publicMeta.title);
    expect(doc.querySelector('meta[name="robots"]')?.getAttribute("content")).toBe("index, follow");
    expect(doc.querySelector('link[rel="canonical"]')?.getAttribute("href") ?? null).toBe(
      publicMeta.canonicalUrl,
    );

    applyDocumentSeoMetadata(resolveDocumentSeoMetadata({ view: "login" }));
    expect(doc.querySelector('meta[name="robots"]')?.getAttribute("content")).toBe("noindex, nofollow");
    expect(doc.querySelector('link[rel="canonical"]')).toBeNull();
  });

  it("generates dynamic OG HTML from brand & site configuration while rejecting invalid/localhost/preview URLs fail-closed", () => {
    const defaultInputs = resolveOgRenderInputs({ env: {} });
    expect(defaultInputs.brand.name).toBe("Axo");
    expect(defaultInputs.displayDomain).toBe("hoclieu.tech");
    const defaultHtml = buildOgHtml(defaultInputs);
    expect(defaultHtml).toContain('<div class="domain">hoclieu.tech</div>');
    expect(defaultHtml).toContain("font-size: 22px;");
    expect(defaultHtml).toContain('<span class="brand-wordmark">Axo</span>');

    const altDomainInputs = resolveOgRenderInputs({ siteUrl: "https://axo.example/" });
    expect(altDomainInputs.displayDomain).toBe("axo.example");
    const altDomainHtml = buildOgHtml(altDomainInputs);
    expect(altDomainHtml).toContain('<div class="domain">axo.example</div>');
    expect(altDomainHtml).not.toContain("hoclieu.tech");

    const longDomainInputs = resolveOgRenderInputs({
      siteUrl: "https://geometry-simulation-portal.education.example.org",
    });
    const longHtml = buildOgHtml(longDomainInputs);
    expect(longHtml).toContain("geometry-simulation-portal.education.example.org");
    expect(longHtml).toContain("font-size: 16px;");

    const altBrandHtml = buildOgHtml({
      brand: {
        name: "GeoLab",
        accentColor: "#0f766e",
        ogHeadlineLines: ["Khám phá hình học", "trực quan"],
        ogHeadlineAccent: "3D",
      },
      displayDomain: "geolab.example",
      logoMarkup: '<svg viewBox="0 0 24 24" width="52" height="44" aria-hidden="true"><circle cx="12" cy="12" r="9"/></svg>',
    });
    expect(altBrandHtml).toContain('<span class="brand-wordmark">GeoLab</span>');
    expect(altBrandHtml).toContain('<div class="domain">geolab.example</div>');
    expect(altBrandHtml).toContain("#0f766e");
    expect(altBrandHtml).not.toContain("Axo");
    expect(altBrandHtml).not.toContain("hoclieu.tech");

    for (const badSiteUrl of [
      "",
      "http://hoclieu.tech",
      "http://localhost:3000",
      "https://localhost:3000",
      "https://127.0.0.1:3000",
      "https://[::1]:3000",
      "https://axo-preview.vercel.app",
      "javascript:alert(1)",
    ]) {
      expect(
        () => resolveOgRenderInputs({ siteUrl: badSiteUrl }),
        `OG generator must reject ${badSiteUrl}`,
      ).toThrow();
    }

    const previewAllowed = resolveOgRenderInputs({
      siteUrl: "https://axo-preview.vercel.app",
      allowPreviewDomain: true,
    });
    expect(previewAllowed.displayDomain).toBe("axo-preview.vercel.app");

    // Pre-build/pre-release Open Graph synchronization guard (zero Chromium calls)
    const liveSync = verifyOgImageSync({ frontendDir: FRONTEND_DIR });
    expect(liveSync.ok).toBe(true);
    expect(liveSync.brandName).toBe("Axo");
    expect(liveSync.displayDomain).toBe("hoclieu.tech");
    expect(liveSync.width).toBe(1200);
    expect(liveSync.height).toBe(630);

    // Mismatch cases caught cleanly: domain override, alt brand, modified logo SVG, manual PNG overwrite, wrong PNG dims, missing lock
    expect(() =>
      verifyOgImageSync({ frontendDir: FRONTEND_DIR, siteUrl: "https://axo.example" }),
    ).toThrow(/domain mismatch.*axo\.example.*og:generate/is);

    const scratchDir = mkdtempSync(resolve(tmpdir(), "axo-og-sync-test-"));
    try {
      const altLogoPath = resolve(scratchDir, "alt-logo.svg");
      const altBrandPath = resolve(scratchDir, "alt-brand.json");
      const altBrandPayload = {
        ...JSON.parse(readFileSync(resolve(FRONTEND_DIR, "src/brand.json"), "utf8")),
        name: "GeoLab",
        slug: "geolab",
        logoAssetPath: altLogoPath,
      };
      writeFileSync(altLogoPath, '<svg viewBox="0 0 24 24"><rect width="20" height="20"/></svg>', "utf8");
      writeFileSync(altBrandPath, JSON.stringify(altBrandPayload), "utf8");
      expect(() =>
        verifyOgImageSync({ frontendDir: FRONTEND_DIR, brandPath: altBrandPath }),
      ).toThrow(/brand configuration mismatch.*logo SVG asset.*og:generate/is);

      // Update ONLY logo SVG while keeping locked brand/domain metadata in isolated copy
      const copyLockPath = resolve(scratchDir, "og-image.lock.json");
      const origLock = JSON.parse(readFileSync(resolve(FRONTEND_DIR, "scripts/og-image.lock.json"), "utf8"));
      writeFileSync(copyLockPath, JSON.stringify(origLock), "utf8");
      const modBrandPayload = {
        ...JSON.parse(readFileSync(resolve(FRONTEND_DIR, "src/brand.json"), "utf8")),
        logoAssetPath: altLogoPath,
      };
      const modBrandPath = resolve(scratchDir, "mod-logo-brand.json");
      writeFileSync(modBrandPath, JSON.stringify(modBrandPayload), "utf8");
      expect(() =>
        verifyOgImageSync({
          frontendDir: FRONTEND_DIR,
          brandPath: modBrandPath,
          lockPath: copyLockPath,
        }),
      ).toThrow(/logo SVG asset.*changed.*og:generate/is);

      // Manual PNG overwrite (valid 1200x630 header with different byte payload)
      const spoofedPng = Buffer.from(readFileSync(resolve(FRONTEND_DIR, "public/og-image.png")));
      spoofedPng[spoofedPng.length - 1] ^= 0xff;
      const spoofedPngPath = resolve(scratchDir, "spoofed.png");
      writeFileSync(spoofedPngPath, spoofedPng);
      expect(() =>
        verifyOgImageSync({
          frontendDir: FRONTEND_DIR,
          ogImagePath: spoofedPngPath,
        }),
      ).toThrow(/do not match lock metadata.*og:generate/is);

      // Wrong PNG dimensions (800x600)
      const wrongDimsPng = Buffer.from(readFileSync(resolve(FRONTEND_DIR, "public/og-image.png")));
      wrongDimsPng.writeUInt32BE(800, 16);
      wrongDimsPng.writeUInt32BE(600, 20);
      const wrongDimsPath = resolve(scratchDir, "wrong-dims.png");
      writeFileSync(wrongDimsPath, wrongDimsPng);
      expect(() =>
        verifyOgImageSync({
          frontendDir: FRONTEND_DIR,
          ogImagePath: wrongDimsPath,
        }),
      ).toThrow(/expected 1200x630 px PNG, found 800x600/i);

      // Missing lockfile
      expect(() =>
        verifyOgImageSync({
          frontendDir: FRONTEND_DIR,
          lockPath: resolve(scratchDir, "missing.lock.json"),
        }),
      ).toThrow(/missing lock metadata.*og:generate/is);

      // Cross-OS line-ending parity: pure LF assets (Linux/Vercel checkout) match CRLF Windows lock hashes
      const lfBrandPath = resolve(scratchDir, "lf-brand.json");
      const lfSvgPath = resolve(scratchDir, "lf-favicon.svg");
      const crlfSvgPath = resolve(scratchDir, "crlf-favicon.svg");
      const rawSvgLf = readFileSync(resolve(FRONTEND_DIR, "public/favicon.svg"), "utf8").replace(/\r\n/g, "\n");
      writeFileSync(lfSvgPath, rawSvgLf, "utf8");
      writeFileSync(crlfSvgPath, rawSvgLf.replace(/\n/g, "\r\n"), "utf8");
      const baseBrand = JSON.parse(readFileSync(resolve(FRONTEND_DIR, "src/brand.json"), "utf8"));
      writeFileSync(lfBrandPath, JSON.stringify({ ...baseBrand, logoAssetPath: lfSvgPath }), "utf8");
      const lfSync = verifyOgImageSync({
        frontendDir: FRONTEND_DIR,
        brandPath: lfBrandPath,
        lockPath: resolve(FRONTEND_DIR, "scripts/og-image.lock.json"),
      });
      const crlfBrandPath = resolve(scratchDir, "crlf-brand.json");
      writeFileSync(crlfBrandPath, JSON.stringify({ ...baseBrand, logoAssetPath: crlfSvgPath }), "utf8");
      const crlfSync = verifyOgImageSync({
        frontendDir: FRONTEND_DIR,
        brandPath: crlfBrandPath,
        lockPath: resolve(FRONTEND_DIR, "scripts/og-image.lock.json"),
      });
      expect(lfSync.renderHtmlSha256).toBe(crlfSync.renderHtmlSha256);
    } finally {
      rmSync(scratchDir, { recursive: true, force: true });
    }
  });

  it("enforces fail-closed OG/preview guards and builds cleanly under VERCEL_ENV=production", () => {
    const scratchDir = mkdtempSync(resolve(tmpdir(), "axo-vite-vercel-test-"));
    try {
      // Real Vite production build under VERCEL_ENV=production succeeds when synced
      const vercelProdOut = resolve(scratchDir, "dist-vercel-prod");
      execFileSync(
        process.execPath,
        ["./node_modules/vite/bin/vite.js", "build", "--outDir", vercelProdOut],
        {
          cwd: FRONTEND_DIR,
          env: { ...process.env, VERCEL: "1", VERCEL_ENV: "production" },
          stdio: "pipe",
        },
      );
      expect(readFileSync(resolve(vercelProdOut, "index.html"), "utf8")).toContain(
        '<link rel="canonical" href="https://hoclieu.tech/" />',
      );

      // Real Vite production build refuses mismatched VITE_PUBLIC_SITE_URL when public/og-image.png targets hoclieu.tech
      const mismatchOut = resolve(scratchDir, "dist-mismatch");
      expect(() =>
        execFileSync(
          process.execPath,
          ["./node_modules/vite/bin/vite.js", "build", "--outDir", mismatchOut],
          {
            cwd: FRONTEND_DIR,
            env: { ...process.env, VITE_PUBLIC_SITE_URL: "https://axo.example" },
            stdio: "pipe",
          },
        ),
      ).toThrow();
      // Local production build also rejects ephemeral preview host fail-closed
      expect(() =>
        execFileSync(
          process.execPath,
          ["./node_modules/vite/bin/vite.js", "build", "--outDir", mismatchOut],
          {
            cwd: FRONTEND_DIR,
            env: { ...process.env, VITE_PUBLIC_SITE_URL: "https://axo-preview.vercel.app" },
            stdio: "pipe",
          },
        ),
      ).toThrow();
    } finally {
      rmSync(scratchDir, { recursive: true, force: true });
    }
  }, 60000);

  it("removes nested <main>, preserves valid interactive roles, adds ARIA labels & preserves approved UI contracts", () => {
    const landingHtml = renderToString(<LandingView />);
    expect((landingHtml.match(/<main\b/g) ?? []).length).toBe(1);
    expect(landingHtml).toContain('id="landing-main"');
    expect(landingHtml).toContain('tabindex="-1"');
    expect(landingHtml).not.toContain('<button[^>]*role="listitem"');
    expect(landingHtml).not.toMatch(/role="listitem"/);

    const homeHtml = renderToString(<HomeView />);
    expect(homeHtml).not.toMatch(/<main\b/);
    expect(homeHtml).not.toContain("composer-server-status-notice");

    const libHtml = renderToString(<LibraryView />);
    expect(libHtml).toContain('aria-label="Mở mô phỏng Thiết diện hình chóp S.ABCD cắt bởi mặt phẳng (MNP)"');
    expect(libHtml).not.toContain('role="banner"');

    useAuthStore.setState({ user: STUDENT_USER, resolved: true });
    Object.assign(useAuthStore.getInitialState(), useAuthStore.getState());
    useAppStore.setState({ accountModalOpen: true, accountModalTab: "profile" });
    Object.assign(useAppStore.getInitialState(), useAppStore.getState());
    const accHtml = renderToString(<AccountSettingsModal />);
    expect(accHtml).toContain('aria-controls="menu-acc-student-grade"');
    expect(accHtml).toContain('role="combobox"');
    expect(accHtml).toContain('role="listbox"');

    useAuthStore.setState({ user: ADMIN_USER, resolved: true });
    Object.assign(useAuthStore.getInitialState(), useAuthStore.getState());
    const adminHtml = renderToString(<AdminWorkspaceView />);
    expect(adminHtml).toContain('id="inp-q-student-req"');
    expect(adminHtml).toContain('aria-label="Số lượt phân tích mỗi ngày cho Học sinh"');
    expect(adminHtml).toContain('id="inp-q-teacher-req"');
    expect(adminHtml).toContain('aria-label="Số lượt phân tích mỗi ngày cho Giáo viên"');
    expect(adminHtml).toContain('id="tab-btn-sys-quotas"');

    const camHtml = renderToString(
      <PhotoCameraView
        onCapture={() => {}}
        onPickFile={() => {}}
        onNativeCamera={() => {}}
        onRequestClose={() => {}}
        photos={[]}
      />,
    );
    expect(camHtml).not.toContain('role="dialog" aria-label="Khay ảnh đã chụp"');
  });

  it("maintains App single-<main>, skip-link, keyboard-focusable sidebar row, Workspace SR h1/controls, and CSS hit-target/contrast rules", () => {
    const appSrc = readFileSync(resolve(FRONTEND_DIR, "src/App.tsx"), "utf8");
    expect(appSrc).toContain('className="axo-skip-link"');
    expect(appSrc).toContain('id="axo-main-content"');
    expect(appSrc).toContain("applyDocumentSeoMetadata(");

    const sidebarSrc = readFileSync(resolve(FRONTEND_DIR, "src/components/LeftSidebar.tsx"), "utf8");
    expect(sidebarSrc).toContain('role="listitem"');
    expect(sidebarSrc).toContain("tabIndex={0}");
    expect(sidebarSrc).toContain("useDialogFocusTrap");

    const wsSrc = readFileSync(resolve(FRONTEND_DIR, "src/components/SimulationWorkspace.tsx"), "utf8");
    expect(wsSrc).toContain('<h1 className="sr-only">{problemTitleText}</h1>');
    expect(wsSrc).toContain('aria-controls={`ws-step-evidence-${b.index}`}');
    expect(wsSrc).not.toMatch(/<main\b/);

    const sceneSrc = readFileSync(
      resolve(FRONTEND_DIR, "src/simulations/domains/geometry/scene3d-view.tsx"),
      "utf8",
    );
    expect(sceneSrc).toContain('aria-label="Khung mô hình hình học không gian 3D"');

    const shellCss = readFileSync(resolve(FRONTEND_DIR, "src/styles/shell-base.css"), "utf8");
    expect(shellCss).toContain(".axo-skip-link");
    expect(shellCss).toContain(".axo-composer-toast-close::after");

    const globalCss = readFileSync(resolve(FRONTEND_DIR, "src/styles/global.css"), "utf8");
    expect(globalCss).toContain(".ws-tab-close-btn::after");
    expect(globalCss).toContain(".sb-search-box:focus-within");
    expect(globalCss).toContain("color: var(--accent-orange-deep)");
    expect(globalCss).toContain("color: var(--accent-green-deep)");
    expect(globalCss).not.toMatch(/(?:^|[;{}\s])color:\s*var\(\s*--accent-(?:orange|green)\s*\)/);
  });
});
