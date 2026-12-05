import {
  publicCatalogMeta,
  resolveSampleMetaByRouteToken,
} from "../../../../data/sample-catalog-meta";

const PUBLIC_SAMPLE_SVG_PATHS: Readonly<Record<string, string>> = Object.freeze(
  Object.fromEntries(
    publicCatalogMeta().map((m) => [
      m.id,
      `/assets/library/samples/${encodeURIComponent(m.slug)}.svg`,
    ]),
  ),
);

export function publicSampleThumbnailUrl(sampleId: string | null | undefined): string | null {
  if (!sampleId) return null;
  if (PUBLIC_SAMPLE_SVG_PATHS[sampleId]) return PUBLIC_SAMPLE_SVG_PATHS[sampleId]!;
  const resolved = resolveSampleMetaByRouteToken(sampleId);
  return resolved ? (PUBLIC_SAMPLE_SVG_PATHS[resolved.id] ?? null) : null;
}

export function allPublicSampleThumbnailPaths(): Readonly<Record<string, string>> {
  return PUBLIC_SAMPLE_SVG_PATHS;
}
