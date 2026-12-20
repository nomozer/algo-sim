import { execFileSync } from "node:child_process";
import { existsSync, readFileSync } from "node:fs";
import { availableParallelism } from "node:os";
import { isAbsolute, resolve } from "node:path";
import { loadEnv, type Plugin } from "vite";
import { defineConfig } from "vitest/config";
import react from "@vitejs/plugin-react";
import { verifyOgImageSync } from "./scripts/generate-og-image.mjs";
import {
  parsePublicSiteOrigin,
  renderPublicIndexHtml,
} from "./src/utils/public-origin-policy.mjs";

const ROBOTS_DISALLOW_PATHS = [
  "/app",
  "/workspace",
  "/login",
  "/register",
  "/forgot",
  "/forgot-password",
  "/reset",
  "/reset-password",
  "/verify-email",
  "/activate",
  "/admin",
  "/account",
  "/history",
  "/s/",
  "/share/",
  "/api/",
] as const;

interface BrandBuildConfig {
  readonly name: string;
  readonly slug: string;
  readonly tagline: string;
  readonly descriptionSummary: string;
  readonly ogImageAltSummary: string;
}

function resolveBrandBuildConfig(): { readonly brandPath: string; readonly config: BrandBuildConfig } {
  const overridePath = (process.env.BRAND_CONFIG_PATH ?? "").trim();
  const brandPath = overridePath
    ? (isAbsolute(overridePath) ? overridePath : resolve(__dirname, overridePath))
    : resolve(__dirname, "src/brand.json");
  const parsed = JSON.parse(readFileSync(brandPath, "utf8")) as Partial<BrandBuildConfig>;
  for (const field of ["name", "slug", "tagline", "descriptionSummary", "ogImageAltSummary"] as const) {
    if (typeof parsed[field] !== "string" || !parsed[field]!.trim()) {
      throw new Error(`Invalid brand config at ${brandPath}: missing "${field}".`);
    }
  }
  return { brandPath, config: parsed as BrandBuildConfig };
}

function resolveViteSiteOrigin(
  command: "build" | "serve",
  mode: string,
): { readonly siteOrigin: string; readonly disallowPreviewHosts: boolean } {
  const hasProcessOverride = Object.prototype.hasOwnProperty.call(
    process.env,
    "VITE_PUBLIC_SITE_URL",
  );
  if (mode === "test") {
    if (hasProcessOverride) {
      const raw = (process.env.VITE_PUBLIC_SITE_URL ?? "").trim();
      if (!raw) return { siteOrigin: "", disallowPreviewHosts: false };
      const parsed = parsePublicSiteOrigin(raw);
      if (!parsed) {
        throw new Error(`Invalid VITE_PUBLIC_SITE_URL="${raw}" for test run.`);
      }
      return { siteOrigin: parsed, disallowPreviewHosts: false };
    }
    const prodEnv = loadEnv("production", __dirname, "VITE_");
    return {
      siteOrigin: parsePublicSiteOrigin(prodEnv.VITE_PUBLIC_SITE_URL) ?? "",
      disallowPreviewHosts: false,
    };
  }

  const envVars = loadEnv(mode, __dirname, "VITE_");
  const raw = hasProcessOverride
    ? process.env.VITE_PUBLIC_SITE_URL
    : envVars.VITE_PUBLIC_SITE_URL;
  const trimmed = typeof raw === "string" ? raw.trim() : "";

  if (command === "build") {
    const isProductionBuild = mode !== "development";
    const disallowPreviewHosts =
      isProductionBuild &&
      (process.env.VERCEL_ENV === "production" ||
        (process.env.VERCEL_ENV !== "preview" &&
          process.env.ALLOW_PREVIEW_PUBLIC_SITE_URL !== "1"));
    const parsed = parsePublicSiteOrigin(trimmed, {
      requireHttps: isProductionBuild,
      disallowLocalhost: isProductionBuild,
      disallowPreviewHosts,
    });
    if (!parsed) {
      throw new Error(
        `Build aborted: VITE_PUBLIC_SITE_URL="${trimmed}" is missing or invalid ` +
          `(production build requires non-loopback https:// origin with no path/query/hash${disallowPreviewHosts ? " and no preview host" : ""}).`,
      );
    }
    return { siteOrigin: parsed, disallowPreviewHosts };
  }

  if (trimmed !== "") {
    const parsed = parsePublicSiteOrigin(trimmed);
    if (!parsed) {
      throw new Error(`Invalid VITE_PUBLIC_SITE_URL="${trimmed}".`);
    }
    return { siteOrigin: parsed, disallowPreviewHosts: false };
  }
  return { siteOrigin: "http://localhost:3000", disallowPreviewHosts: false };
}

function extractPublicSampleSlugs(): string[] {
  const catalogPath = resolve(__dirname, "src/data/sample-catalog-meta.ts");
  const text = readFileSync(catalogPath, "utf8");
  const match = /export const ALL_SAMPLE_META[^=]*=\s*Object\.freeze\((\[[\s\S]*?\])\);/.exec(text);
  if (!match?.[1]) {
    throw new Error("Could not extract ALL_SAMPLE_META for sitemap.xml generation.");
  }
  const entries = JSON.parse(match[1]) as Array<{ slug?: string; visibility?: string }>;
  const slugs = entries
    .filter((entry) => entry.visibility === "public" && typeof entry.slug === "string")
    .map((entry) => entry.slug!);
  if (slugs.length === 0) {
    throw new Error("No public samples found for sitemap.xml generation.");
  }
  return slugs;
}

function buildRobotsTxt(siteOrigin: string): string {
  const lines = [
    "User-agent: *",
    "Allow: /",
    "Allow: /library",
    "Allow: /simulation/",
    ...ROBOTS_DISALLOW_PATHS.map((p) => `Disallow: ${p}`),
  ];
  if (siteOrigin) {
    lines.push("", `Sitemap: ${siteOrigin}/sitemap.xml`);
  }
  return `${lines.join("\n")}\n`;
}

function buildSitemapXml(siteOrigin: string, publicSlugs: readonly string[]): string {
  const locs = [
    `${siteOrigin}/`,
    `${siteOrigin}/library`,
    ...publicSlugs.map((slug) => `${siteOrigin}/simulation/${slug}`),
  ];
  const urls = locs.map((loc) => `  <url>\n    <loc>${loc}</loc>\n  </url>`).join("\n");
  return `<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n${urls}\n</urlset>\n`;
}

const FALLBACK_CACHE_VERSION = "181";

function readGitValue(args: readonly string[], envFallback: string | undefined): string {
  const fromEnv = (envFallback ?? "").trim();
  if (fromEnv) {
    return fromEnv;
  }
  try {
    const out = execFileSync("git", args, {
      cwd: resolve(__dirname, ".."),
      encoding: "utf8",
      timeout: 3000,
      stdio: ["ignore", "pipe", "ignore"],
    }).trim();
    if (out) {
      return out;
    }
  } catch {
    // Vercel or source archives may omit .git metadata
  }
  return "unknown";
}

function resolveCacheVersion(): string {
  const fromEnv = (process.env.VITE_CACHE_VERSION ?? "").trim();
  if (fromEnv) {
    return fromEnv;
  }
  const mainPyFile = resolve(__dirname, "../backend/app/main.py");
  if (existsSync(mainPyFile)) {
    try {
      const content = readFileSync(mainPyFile, "utf8");
      const match = content.match(/^CACHE_VERSION\s*=\s*["']([^"']+)["']/m);
      if (match?.[1]) {
        return match[1];
      }
    } catch {
      // Fallback below when backend source is unavailable
    }
  }
  return FALLBACK_CACHE_VERSION;
}

function resolveAppVersion(): string {
  try {
    const pkg = JSON.parse(readFileSync(resolve(__dirname, "package.json"), "utf8")) as {
      version?: string;
    };
    return pkg.version ?? "0.0.0";
  } catch {
    return "0.0.0";
  }
}

function buildBuildProvenanceJson(testHooks: boolean): string {
  const payload = {
    schema_version: "frontend-build-provenance/1",
    git_sha: readGitValue(["rev-parse", "HEAD"], process.env.VERCEL_GIT_COMMIT_SHA),
    branch: readGitValue(["rev-parse", "--abbrev-ref", "HEAD"], process.env.VERCEL_GIT_COMMIT_REF),
    cache_version: resolveCacheVersion(),
    app_version: resolveAppVersion(),
    built_at_utc: new Date().toISOString(),
    // Whether `window.__ALGO_SIM_STORE__` is exposed; browser scripts check it (`scripts/test-hooks-dist.mjs`).
    test_hooks: testHooks,
  };
  return `${JSON.stringify(payload, null, 2)}\n`;
}

function publicSeoAssetsPlugin(
  siteOrigin: string,
  brand: BrandBuildConfig,
  options: {
    readonly brandPath: string;
    readonly enforceOgSync: boolean;
    readonly allowPreviewDomain: boolean;
    readonly testHooks: boolean;
  },
): Plugin {
  const publicSlugs = extractPublicSampleSlugs();
  return {
    name: "public-seo-assets",
    buildStart() {
      if (options.enforceOgSync) {
        verifyOgImageSync({
          siteUrl: siteOrigin,
          brandPath: options.brandPath,
          allowPreviewDomain: options.allowPreviewDomain,
          frontendDir: __dirname,
        });
      }
    },
    transformIndexHtml(html) {
      return renderPublicIndexHtml(html, { siteOrigin, brand });
    },
    generateBundle() {
      this.emitFile({
        type: "asset",
        fileName: "robots.txt",
        source: buildRobotsTxt(siteOrigin),
      });
      this.emitFile({
        type: "asset",
        fileName: "sitemap.xml",
        source: buildSitemapXml(siteOrigin, publicSlugs),
      });
      this.emitFile({
        type: "asset",
        fileName: "build-provenance.json",
        source: buildBuildProvenanceJson(options.testHooks),
      });
    },
    configureServer(server) {
      server.middlewares.use((req, res, next) => {
        const urlPath = (req.url ?? "").split("?", 1)[0];
        if (urlPath === "/robots.txt") {
          res.statusCode = 200;
          res.setHeader("Content-Type", "text/plain; charset=utf-8");
          res.end(buildRobotsTxt(siteOrigin));
          return;
        }
        if (urlPath === "/sitemap.xml") {
          res.statusCode = 200;
          res.setHeader("Content-Type", "application/xml; charset=utf-8");
          res.end(buildSitemapXml(siteOrigin, publicSlugs));
          return;
        }
        if (urlPath === "/build-provenance.json") {
          res.statusCode = 200;
          res.setHeader("Content-Type", "application/json; charset=utf-8");
          res.end(buildBuildProvenanceJson(options.testHooks));
          return;
        }
        next();
      });
    },
  };
}

export default defineConfig(({ command, mode }) => {
  const { siteOrigin: publicSiteOrigin, disallowPreviewHosts } = resolveViteSiteOrigin(command, mode);
  const { brandPath, config: brandConfig } = resolveBrandBuildConfig();
  const enforceOgSync = command === "build" && mode !== "development";
  const testHooks = mode !== "production" || process.env.VITE_ENABLE_TEST_HOOKS === "1";

  return {
    define: {
      __AXO_DEV_DIAGNOSTICS__: JSON.stringify(testHooks),
      __PUBLIC_SITE_ORIGIN__: JSON.stringify(publicSiteOrigin),
      __BRAND_CONFIG__: JSON.stringify(brandConfig),
    },
    plugins: [
      react(),
      publicSeoAssetsPlugin(publicSiteOrigin, brandConfig, {
        brandPath,
        enforceOgSync,
        allowPreviewDomain: !disallowPreviewHosts,
        testHooks,
      }),
    ],
    /* Cache tối ưu dependency (và kết quả vitest) của RIÊNG checkout này, không phải `node_modules/.vite` mặc định.
     * Các worktree/clone dùng chung `node_modules` gốc qua junction, nên cache mặc định dễ gây xung đột quyền
     * giữa các session (`EPERM ... unlink node_modules/.vite/deps/chunk-*.js`). Tách riêng `cacheDir: ".vite-cache"`
     * giúp mỗi checkout giữ cache độc lập. Gitignore: `.vite-cache/`. */
    cacheDir: ".vite-cache",
    build: {
      rollupOptions: {
        output: {
          manualChunks(id) {
            if (id.includes("node_modules/three")) return "vendor-three";
            if (id.includes("advanced-geometry-samples.json")) return "geometry-samples-public";
            if (id.includes("geometry-samples.json")) return "geometry-samples-legacy";
            return undefined;
          },
        },
      },
    },
    server: {
      port: 3000,
      /* W4B-2D §0 — MỘT CỔNG DUY NHẤT, HỎNG THÌ KÊU TO.
       *
       * Mặc định của Vite là nhảy sang 3001/3002/… khi 3000 bận. Với dev thường
       * thì tiện; với kho này thì đó là một nguồn BẰNG CHỨNG SAI đã ship hai lần:
       * `scripts/capture-*.mjs` đều mặc định `--port 3000`, nên khi Vite lặng lẽ
       * nhảy cổng, runner vẫn chụp được ảnh — của một server CŨ đang giữ 3000.
       * Hai artifact phải gỡ vì đúng lỗi đó: `0a71268` (poisoned server) và
       * `7ce27e3` (wrong port). Cùng họ với anti-pattern #14 (ARCHITECTURE_MAP §8):
       * một bản soát "SẠCH" đo nhầm trang.
       *
       * `strictPort` biến lỗi im lặng đó thành lỗi khởi động: 3000 bận ⇒ Vite
       * thoát, người chạy biết ngay phải dọn process cũ. Hạ tầng dev thuần —
       * không đụng build production, không đụng hành vi sản phẩm.
       */
      strictPort: true,
      proxy: {
        // Chuyển tiếp API sang backend (docker compose up -d, cổng 8000)
        "/api": "http://localhost:8000",
      },
    },
    test: {
      // M7.14T: guard offline — mọi fetch trong test đều ném lỗi (0 network call)
      setupFiles: ["./src/test-setup.ts"],
      // Tranh chấp CPU, không phải test chậm: mặc định vitest 4 mở (luồng logic − 1) fork; trên máy 12 luồng/16 GiB,
      // hai test hình học nặng (chạy riêng ~1.3 s) lên 2.5–6.5 s và vượt 5 s ở bộ đầy đủ. Với số worker = nửa số luồng
      // (≈ số nhân vật lý) chúng còn 1.4–1.9 s mà tổng thời gian bộ không tăng đáng kể (đo: axo-data-identity-test-hardening).
      maxWorkers: Math.min(2, Math.max(1, Math.floor(availableParallelism() / 2))),
    },
  };
});
