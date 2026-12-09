import { existsSync, readFileSync } from "node:fs";
import { fileURLToPath } from "node:url";
import { renderToString } from "react-dom/server";
import { describe, expect, it } from "vitest";
import brandConfig from "./brand.json";
import {
  BRAND_EXPORT_STEM,
  BRAND_NAME,
  brandExportFilename,
  createBrandProfile,
  displayBrand,
  pageTitle,
} from "./branding";
import { TEN_TRANG } from "./components/TopNav";
import { UnsupportedNotice } from "./components/SimulationWorkspace";
import { renderPublicIndexHtml } from "./utils/public-origin-policy.mjs";

const read = (p: string) => readFileSync(new URL(p, import.meta.url), "utf8");
const paths = (svg: string) => [...svg.matchAll(/\bd="([^"]+)"/g)].map((m) => m[1].replace(/\s+/g, " ").trim());

describe("Axo branding & portability", () => {
  it("index.html uses neutral placeholders, links the favicon, and renders cleanly for both default Axo and alternative brands", () => {
    const html = read("../index.html");
    expect(html).toMatch(/<link rel="icon" type="image\/svg\+xml" href="\/favicon\.svg" \/>/);
    expect(html).toContain("<title>%BRAND_HOME_TITLE%</title>");
    expect(html).toContain('<meta property="og:site_name" content="%BRAND_NAME%" />');
    expect(html).toContain('<link rel="canonical" href="%PUBLIC_SITE_URL%/" />');
    expect(html).not.toContain("AlgoSim");
    expect(html).not.toContain("hoclieu.tech");
    expect(html).not.toContain('href="data:,"');

    const renderedDefault = renderPublicIndexHtml(html, {
      siteOrigin: "https://hoclieu.tech",
      brand: brandConfig,
    });
    expect(renderedDefault).toContain(`<title>${pageTitle(null)}</title>`);
    expect(renderedDefault).toContain('<meta property="og:site_name" content="Axo" />');
    expect(renderedDefault).toContain('<link rel="canonical" href="https://hoclieu.tech/" />');
    expect(renderedDefault).not.toMatch(/%[A-Z0-9_]+%/);

    const altBrand = createBrandProfile({
      name: "GeoLab",
      slug: "geolab",
      tagline: "Hình học trực quan",
      descriptionSummary: "Khám phá mô hình hình học 3D tương tác.",
      ogImageAltSummary: "Mô hình 3D GeoLab",
    });
    const renderedAlt = renderPublicIndexHtml(html, {
      siteOrigin: "https://geolab.example",
      brand: altBrand.config,
    });
    expect(renderedAlt).toContain("<title>GeoLab — Hình học trực quan</title>");
    expect(renderedAlt).toContain('<meta property="og:site_name" content="GeoLab" />');
    expect(renderedAlt).toContain('<link rel="canonical" href="https://geolab.example/" />');
    expect(renderedAlt).not.toContain("Axo");
    expect(renderedAlt).not.toContain("hoclieu.tech");

    const distIndex = fileURLToPath(new URL("../dist/index.html", import.meta.url));
    if (existsSync(distIndex)) {
      const builtHtml = readFileSync(distIndex, "utf8");
      expect(builtHtml).toContain(`<title>${pageTitle(null)}</title>`);
      expect(builtHtml).not.toMatch(/%PUBLIC_SITE_URL%|%BRAND_[A-Z_]+%/);
    }
  });

  it("the favicon is the header's brand mark, not another icon", () => {
    const favicon = read("../public/favicon.svg");
    const icons = read("./components/icons.tsx");
    const mark = icons.slice(icons.indexOf("AxoMarkGeometry"), icons.indexOf("export const IconAxoLogo"));
    expect(paths(favicon)).toEqual(paths(mark));
    expect(favicon).toContain('transform="translate(18.0 59.5)"');
    expect(mark).toContain('transform="translate(18.0 59.5)"');
  });

  it("every page title and export stem uses authoritative brand config and supports alternative brand profiles", () => {
    expect(BRAND_NAME).toBe("Axo");
    expect(BRAND_EXPORT_STEM).toBe("axo-simulation");
    expect(brandExportFilename("danh-sach.csv")).toBe("axo-danh-sach.csv");
    expect(pageTitle(null)).toBe("Axo — Mô phỏng tương tác");
    expect(pageTitle(TEN_TRANG.library)).toBe("Thư viện | Axo");
    expect(pageTitle(TEN_TRANG.history)).toBe("Lịch sử | Axo");
    expect(pageTitle("Mô phỏng hình học 3D")).toBe("Mô phỏng hình học 3D | Axo");

    const alt = createBrandProfile({ name: "GeoLab", slug: "geolab" });
    expect(alt.pageTitle(null)).toBe("GeoLab — Mô phỏng tương tác");
    expect(alt.pageTitle("Thư viện")).toBe("Thư viện | GeoLab");
    expect(alt.exportFilename("danh-sach.csv")).toBe("geolab-danh-sach.csv");
    expect(alt.displayBrand("AlgoSim chưa hỗ trợ.")).toBe("GeoLab chưa hỗ trợ.");
  });

  it("learner-facing copy uses display brand even when the server still writes the old name", () => {
    expect(displayBrand("AlgoSim chưa tạo được mô phỏng.")).toBe("Axo chưa tạo được mô phỏng.");
    const html = (u: Parameters<typeof UnsupportedNotice>[0]["unsupported"]) =>
      renderToString(<UnsupportedNotice unsupported={u} />);
    expect(html({
      reason: "x",
      learner_reason: "Các dữ kiện mâu thuẫn nhau. AlgoSim dừng lại thay vì dựng một hình sai.",
      failure_category: "geometry_generation_failed",
    })).not.toContain("AlgoSim");
    expect(html({ reason: "x", failure_category: "out_of_scope" })).not.toContain("AlgoSim");
    expect(html({ reason: "AlgoSim chưa hỗ trợ." })).not.toContain("AlgoSim");
  });
});
