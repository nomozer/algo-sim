import { createHash } from "node:crypto";
import { existsSync, readdirSync, readFileSync } from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";
import { describe, expect, it } from "vitest";
import { publicCatalogMeta } from "../../../../data/sample-catalog-meta";
import {
  allPublicSampleThumbnailPaths,
  publicSampleThumbnailUrl,
} from "./sample-thumbnail-assets";

const THIS_DIR = fileURLToPath(new URL(".", import.meta.url));
const FRONTEND_DIR = path.resolve(THIS_DIR, "../../../../..");
const PUBLIC_SAMPLES_DIR = path.join(FRONTEND_DIR, "public/assets/library/samples");

const EXPECTED_CURATED_SHA256: Record<string, string> = {
  "pyramid-three-point-section.svg":
    "b03c976c8ee12fee50323ff27ea513ac0cde763fb395798961f5a7db16dc0976",
  "cube-hexagonal-plane-section.svg":
    "c019784a910bd77baf057adaf3becb0acb91214adee9569c6fa8a242b6ef34a2",
  "point-to-inclined-plane-distance.svg":
    "e380abe481b04eab74639b2c42cbcd3042a77cd9acaabbf170a05dde0c501a46",
  "skew-lines-common-perpendicular.svg":
    "f87e4394437c20b85df951cd070d9ac559ef4a24b3d999eb2ed8cf6a66c9c7ea",
  "triangular-prism-plane-section.svg":
    "924db482da389d07a63b50174944aaa2275be67c25166b73004b74e18f764b5b",
  "oxyz-line-plane-intersection.svg":
    "9ea9f6dc792e40f96af41aaabd22eda58af69074802b8dece436e04c25243f14",
  "sphere-tangent-plane-contact.svg":
    "f2dec6cae9353989806092741f6c1ae05ce1d447143d5d040d2ee5eff362625b",
  "pyramid-circumscribed-sphere.svg":
    "bf687afe79915e067809cf8f63a9229fea6b9abeb9d7272459801c2467ea4ffb",
};

const TEMPLATE_EXPORTED_SLUGS = [
  "dihedral-angle-between-planes.svg",
  "sphere-secant-plane-intersection.svg",
  "cone-parallel-base-section.svg",
];

describe("Group A Official Static Sample Illustrations (.svg)", () => {
  it("maps all 11 curated catalog samples to static .svg paths without Three.js or WebGL", () => {
    const meta = publicCatalogMeta();
    expect(meta).toHaveLength(11);
    const paths = allPublicSampleThumbnailPaths();
    expect(Object.keys(paths)).toHaveLength(11);

    for (const m of meta) {
      const url = publicSampleThumbnailUrl(m.id);
      expect(url).toBe(`/assets/library/samples/${encodeURIComponent(m.slug)}.svg`);
      expect(publicSampleThumbnailUrl(m.slug)).toBe(url);
    }
    expect(publicSampleThumbnailUrl(null)).toBeNull();
    expect(publicSampleThumbnailUrl("non-existent-sample")).toBeNull();

    const modSrc = readFileSync(path.join(THIS_DIR, "sample-thumbnail-assets.ts"), "utf8");
    expect(modSrc).not.toMatch(/\bthree\b/i);
    expect(modSrc).not.toMatch(/WebGL/i);
    expect(modSrc).not.toContain(".webp");
  });

  it("ships strictly the 11 verified static .svg files in public/assets/library/samples/", () => {
    expect(existsSync(PUBLIC_SAMPLES_DIR)).toBe(true);
    const files = readdirSync(PUBLIC_SAMPLES_DIR).sort();
    const expectedFiles = publicCatalogMeta()
      .map((m) => `${m.slug}.svg`)
      .sort();
    expect(files).toEqual(expectedFiles);

    for (const file of files) {
      const bytes = readFileSync(path.join(PUBLIC_SAMPLES_DIR, file));
      expect(bytes.includes(0x0d), `${file} must use LF line endings`).toBe(false);
      const raw = bytes.toString("utf8");
      expect(raw).toContain("<svg ");
      expect(raw).toContain('viewBox="0 0 180 110"');
      expect(raw).not.toContain("&#x27;");
      expect(raw).not.toContain("var(--");
    }

    for (const [fname, expectedHash] of Object.entries(EXPECTED_CURATED_SHA256)) {
      const actualHash = createHash("sha256")
        .update(readFileSync(path.join(PUBLIC_SAMPLES_DIR, fname)))
        .digest("hex");
      expect(actualHash, `SHA-256 mismatch for ${fname}`).toBe(expectedHash);
    }

    for (const fname of TEMPLATE_EXPORTED_SLUGS) {
      const raw = readFileSync(path.join(PUBLIC_SAMPLES_DIR, fname), "utf8");
      expect(raw).toContain('data-thumb-fallback="false"');
      expect(raw).toContain('data-thumb-mode="verified"');
    }
  });
});
