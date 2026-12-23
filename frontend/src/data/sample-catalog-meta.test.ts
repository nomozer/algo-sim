import { createHash } from "node:crypto";
import { describe, expect, it } from "vitest";
import advancedSamplesRaw from "./advanced-geometry-samples.json";
import { GEOMETRY_SAMPLES } from "./geometry-samples";
import { offlineCatalog, publicCatalog } from "./offline-catalog";
import {
  ALL_SAMPLE_META,
  canonicalSlugForSampleId,
  configHashOf,
  discoverableCatalogMeta,
  problemTextForSample,
  publicCatalogMeta,
  resolveGeometrySampleIdMeta,
  resolveSampleMetaByRouteToken,
  sampleMetaByHistoryId,
  sampleMetaById,
  starterMetaEntries,
  stepCountOfEnvelopeLite,
} from "./sample-catalog-meta";
import { loadSampleById } from "./sample-loader";
import { resolveGeometrySolidFamily } from "../components/family-icons";
import { resolveGeometryIllustration } from "../components/geometry2d/__tests__/scene-illustration-oracle";
import type { Scene3D } from "../simulations/domains/geometry/scene3d-model";
import { buildPedagogicalConstructionPlan } from "../simulations/domains/geometry/scene3d-semantic-policy";
import { withSubEntities } from "../simulations/domains/geometry/scene3d-subentities";

describe("sample-catalog-meta & on-demand sample-loader parity", () => {
  it("preserves all 22 geometry samples, 11 public entries, and 4 starter entries with exact metadata", () => {
    const fullOffline = offlineCatalog();
    const fullPublic = publicCatalog();
    expect(ALL_SAMPLE_META).toHaveLength(fullOffline.length);
    expect(publicCatalogMeta()).toHaveLength(fullPublic.length);
    expect(discoverableCatalogMeta().length).toBe(11);
    expect(starterMetaEntries()).toHaveLength(4);

    for (const fullEntry of fullOffline) {
      const meta = sampleMetaById(fullEntry.id);
      expect(meta, `missing meta for ${fullEntry.id}`).toBeDefined();
      expect(meta!.slug).toBe(fullEntry.slug);
      expect(canonicalSlugForSampleId(fullEntry.id)).toBe(fullEntry.slug);
      expect(resolveSampleMetaByRouteToken(fullEntry.slug)?.id).toBe(fullEntry.id);
      expect(resolveSampleMetaByRouteToken(fullEntry.id)?.id).toBe(fullEntry.id);
      expect(meta!.title).toBe(fullEntry.title);
      expect(meta!.visibility).toBe(fullEntry.visibility);
      expect(meta!.configHash).toBe(configHashOf(fullEntry.envelope));
      expect(resolveGeometrySampleIdMeta({ envelope: fullEntry.envelope })).toBe(fullEntry.id);
      expect(sampleMetaByHistoryId(meta!.historyId)?.id).toBe(fullEntry.id);
      if (meta!.previousHistoryId) {
        expect(sampleMetaByHistoryId(meta!.previousHistoryId)?.id).toBe(fullEntry.id);
      }

      const raw = GEOMETRY_SAMPLES.find((s) => s.id === fullEntry.id)!;
      expect(problemTextForSample(fullEntry.id)).toBe(raw.problemText);
      const scene3d = (fullEntry.envelope as unknown as { scene3d: Scene3D }).scene3d;
      expect(meta!.stepCount).toBe(buildPedagogicalConstructionPlan(withSubEntities(scene3d)).steps.length);
      expect(stepCountOfEnvelopeLite(fullEntry.envelope)).toBe(meta!.stepCount);
      expect(meta!.solidFamily).toBe(
        resolveGeometrySolidFamily({
          envelope: fullEntry.envelope,
          sampleId: fullEntry.id,
          problemStatement: raw.problemText,
          title: fullEntry.title,
        }),
      );

      const sc = (fullEntry.envelope as unknown as { scene3d?: Scene3D }).scene3d ?? null;
      const expectedIll = resolveGeometryIllustration({
        sampleId: fullEntry.id,
        category: fullEntry.slug,
        scene3d: sc,
      });
      expect(meta!.illustration.templateId).toBe(expectedIll.templateId);
      expect(meta!.illustration.family).toBe(expectedIll.family);
      expect(meta!.illustration.mode).toBe(expectedIll.mode);
    }
  });

  it("loads public and legacy sample payloads on demand via sample-loader", async () => {
    const pub = await loadSampleById("pyramid-circumscribed-sphere");
    expect(pub?.id).toBe("chop-mat-cau-ngoai-tiep");
    expect((pub?.envelope as { scene3d?: unknown })?.scene3d).toBeDefined();

    const leg = await loadSampleById("cau-cat-mat-phang");
    expect(leg?.id).toBe("cau-cat-mat-phang");
    expect((leg?.envelope as { scene3d?: unknown })?.scene3d).toBeDefined();
  });
});

// ── The 11 accepted library samples are a reference, not build output ─────────────────────────────────────────────
// Accepted baseline: `advanced-geometry-samples.json` as of C177 (last content change 2b7790b58, thumbnails 64cd61b9c).
// The digest covers what the owner accepted — problem text, title, objects and their geometry, events, construction
// steps and when each object appears. It deliberately leaves out symbol data (`base_right_angles`,
// `equal_segment_marks`, `perpendicular_witness`, …): adding a missing symbol or fixing its colour is allowed, changing
// the construction is not. A failure here means a sample was regenerated or rewritten: restore it, do not re-pin.
// Re-pinned in C178 (Owner-requested construction-quality pass): five samples changed by single builder edits, all
// other samples byte-identical — distance (AH drawn with its projection), dihedral (AH before (SAH)), skew (Q = AC ∩ BD),
// sphere∩plane (no extra HC), circumsphere (one mediator plane of SA through M, centre I = SC ∩ (α), no invented X).
// Re-pinned once more (Owner brief "Construction Intelligence & System Consolidation" §5.1): only the circumsphere
// sample — axis Δ through the base centre O ⊥ (ABCD) first, then (α) of SA, centre I = Δ ∩ (α), then the sphere; no OI
// renamed the axis after I. All other samples unchanged.
// Re-pinned once more (Owner brief "Final System Review" §5): only the tangent-plane sample — the segment IB and its
// length served no part of the problem (IA ⊥ AB, IA ⊥ AC, d(I, (P)) = IA = R) and are gone. All other samples unchanged.

const ACCEPTED_SAMPLE_CONSTRUCTION_DIGEST: Record<string, string> = {
  "chop-thiet-dien-ba-diem": "66d51fb6e1f1fde8",
  "lap-phuong-thiet-dien-bat-ky": "bce14865f8247359",
  "khoang-cach-diem-mat-phang-nghieng": "cdb2ecf2c1069211",
  "goc-nhi-dien-hai-mat-phang": "5f49dfcf2363117d",
  "khoang-cach-hai-duong-cheo-nhau": "03bf3cb58a851ab8",
  "lang-tru-tam-giac-thiet-dien": "ba3115614f14ce1b",
  "mat-cau-cat-mat-phang": "17c902d340792e6f",
  "oxyz-giao-diem-duong-mat": "d906b3eeaae30a11",
  "mat-phang-tiep-xuc-mat-cau": "52d9ef061a088d72",
  "hinh-non-cat-song-song-day": "110bd160d77754b9",
  "chop-mat-cau-ngoai-tiep": "84817218fa8a0eca",
};

function sampleConstructionDigest(sample: { problemText: string; envelope: unknown }): string {
  const pick = (o: Record<string, unknown>, ks: string[]) =>
    Object.fromEntries(ks.filter((k) => o[k] !== undefined).map((k) => [k, o[k]]));
  const env = sample.envelope as { title?: string; scene3d: { objects: Record<string, unknown>[]; events: Record<string, unknown>[]; formation?: { steps?: Record<string, unknown>[] } } };
  const sc = env.scene3d;
  const sig = {
    problemText: sample.problemText,
    title: env.title,
    objects: sc.objects.map((o) => pick(o, ["id", "type", "label", "origin", "producer", "depends", "xyz", "point_a", "point_b", "vertices", "vertex_ids", "polygon", "point", "normal", "faces"])),
    events: sc.events.map((e) => pick(e, ["step_index", "action", "object", "objects", "depends", "explanation", "learner_text"])),
    steps: (sc.formation?.steps ?? []).map((st) => pick(st, ["step_index", "visible_ids", "focus_ids", "readout_ids", "retired_ids", "learner_text", "formation_roles"])),
  };
  return createHash("sha256").update(JSON.stringify(sig)).digest("hex").slice(0, 16);
}

describe("accepted library samples are preserved", () => {
  const samples = (advancedSamplesRaw as unknown as { samples: { id: string; problemText: string; envelope: unknown }[] }).samples;

  it("keeps exactly the 11 accepted samples, in order, with their construction unchanged", () => {
    expect(samples.map((s) => s.id)).toEqual(Object.keys(ACCEPTED_SAMPLE_CONSTRUCTION_DIGEST));
    for (const s of samples) expect(sampleConstructionDigest(s), s.id).toBe(ACCEPTED_SAMPLE_CONSTRUCTION_DIGEST[s.id]);
  });

  it("fault injection: reordering one step or editing one step text breaks the lock; a symbol-only edit does not", () => {
    const s = structuredClone(samples[0]!) as { problemText: string; envelope: { scene3d: { events: { explanation?: string }[]; base_right_angles?: unknown[] } } };
    const base = sampleConstructionDigest(s);
    s.envelope.scene3d.base_right_angles = [{ vertex_id: "X" }];
    expect(sampleConstructionDigest(s)).toBe(base);
    const reordered = structuredClone(s);
    reordered.envelope.scene3d.events.reverse();
    expect(sampleConstructionDigest(reordered)).not.toBe(base);
    const retext = structuredClone(s);
    retext.envelope.scene3d.events[1]!.explanation = "khác";
    expect(sampleConstructionDigest(retext)).not.toBe(base);
  });
});
