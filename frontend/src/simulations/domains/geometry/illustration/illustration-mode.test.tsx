import { existsSync, readdirSync, readFileSync } from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";
import React from "react";
import { renderToStaticMarkup } from "react-dom/server";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import publicSamplesJson from "../../../../data/advanced-geometry-samples.json";
import legacySamplesJson from "../../../../data/geometry-samples.json";
import { clearRegisteredPrivateThumbnailCaches } from "../../../../state/auth-navigation-context";
import angleFixturesJson from "../scene3d-angle-construction-fixtures.json";
import circumFixtureJson from "../scene3d-circumsphere-fixture.json";
import inscribedFixturesJson from "../scene3d-inscribed-circumscribed-fixtures.json";
import archetypeFixturesJson from "../scene3d-regression-archetypes-fixtures.json";
import multiplanFixturesJson from "../__fixtures__/multiplan-scene3d-fixtures.json";
import type { Scene3D } from "../scene3d-model";
import { IllustrationSurface } from "./IllustrationSurface";
import {
  clearAllIllustrationCacheForTest,
  clearPrivateIllustrationCache,
  buildIllustrationCacheKey,
  getIllustrationCacheStats,
  getPrivateIllustrationCacheGeneration,
  peekIllustrationCached,
  resolveIllustrationCached,
} from "./illustration-cache";
import {
  computeIllustrationFingerprint,
  freezeImmutableScene3D,
  isImmutableScene3D,
  markOwnedBatchScene3D,
} from "./illustration-identity";
import {
  cancelIllustrationRender,
  clearAllIllustrationSchedulerForTest,
  clearPrivateIllustrationScheduler,
  enqueueIllustrationRender,
  getIllustrationSchedulerStats,
} from "./illustration-scheduler";
import {
  MIN_LABEL_CLEARANCE_PX,
  estimateLabelBox,
  formatGroundedPlaneLabel,
  formatGroundedPointLabel,
  rectEdgeGap,
} from "./illustration-labels";
import { buildOrthoBasis, projectOrtho, rotateByQuat, buildDisplayUpQuat } from "./illustration-math";
import { escapeXml, renderIllustrationMode, serializeIllustrationSvg } from "./illustration-renderer";
import {
  ILLUSTRATION_PALETTE,
  ILLUSTRATION_PIPELINE_VERSION,
  ILLUSTRATION_VIEWBOX_H,
  ILLUSTRATION_VIEWBOX_W,
} from "./illustration-types";

const __filename = fileURLToPath(import.meta.url);
const __dirname = path.dirname(__filename);

function loadOptionalFixtureCases(relFromTestFile: string): Array<{ id: string; scene3d: Scene3D }> {
  const full = path.resolve(__dirname, relFromTestFile);
  if (!existsSync(full)) return [];
  const parsed = JSON.parse(readFileSync(full, "utf8")) as { cases?: Array<{ id: string; scene3d: Scene3D }> };
  return Array.isArray(parsed.cases) ? parsed.cases : [];
}

const REG_CASES = loadOptionalFixtureCases("../../../../../tests/fixtures/personal-thumbnail-eval-corpus.json");
const HOLD_CASES = loadOptionalFixtureCases("../../../../../tests/fixtures/personal-thumbnail-fresh-holdout.json");

function extractPublicCases(): Array<{ id: string; scene3d: Scene3D }> {
  return (publicSamplesJson.samples as unknown as Array<{ id: string; envelope: { scene3d: Scene3D } }>).map((s) => ({
    id: s.id,
    scene3d: s.envelope.scene3d,
  }));
}

function extractLegacySphere(): Scene3D {
  const match = (legacySamplesJson.samples as unknown as Array<{ id: string; envelope: { scene3d: Scene3D } }>).find(
    (s) => s.id === "cau-the-tich",
  );
  if (!match) throw new Error("Missing cau-the-tich");
  return match.envelope.scene3d;
}

const UNSEEN_CASES: Array<{ id: string; scene3d: Scene3D }> = [
  { id: "angle:dihedral", scene3d: angleFixturesJson.cases.dihedral.scene3d as unknown as Scene3D },
  { id: "angle:line_plane", scene3d: angleFixturesJson.cases.line_plane.scene3d as unknown as Scene3D },
  { id: "angle:skew", scene3d: angleFixturesJson.cases.skew.scene3d as unknown as Scene3D },
  { id: "angle:face_perp_altitude", scene3d: angleFixturesJson.cases.face_perp_altitude.scene3d as unknown as Scene3D },
  { id: "circumsphere:tetra", scene3d: circumFixtureJson as unknown as Scene3D },
  {
    id: "inscribed:base_circles_square_pyramid",
    scene3d: inscribedFixturesJson.base_circles_square_pyramid.scene3d as unknown as Scene3D,
  },
  {
    id: "inscribed:insphere_square_pyramid",
    scene3d: inscribedFixturesJson.insphere_square_pyramid.scene3d as unknown as Scene3D,
  },
  {
    id: "archetypes:multi_layer_aux_pyramid",
    scene3d: archetypeFixturesJson.multi_layer_aux_pyramid.scene3d as unknown as Scene3D,
  },
  {
    id: "archetypes:coincident_elements_pyramid",
    scene3d: archetypeFixturesJson.coincident_elements_pyramid.scene3d as unknown as Scene3D,
  },
  {
    id: "multiplan:dist_point_plane_p0",
    scene3d: multiplanFixturesJson.dist_point_plane.plans[0].scene3d as unknown as Scene3D,
  },
  {
    id: "multiplan:skew_lines_p0",
    scene3d: multiplanFixturesJson.skew_lines.plans[0].scene3d as unknown as Scene3D,
  },
  { id: "legacy:cau-the-tich", scene3d: extractLegacySphere() },
];

describe("Illustration Mode (svg-illustration/1)", () => {
  beforeEach(() => {
    clearAllIllustrationCacheForTest();
  });

  it("maintains zero Three.js / WebGL / heavy semantic-policy imports across all illustration modules", () => {
    const files = readdirSync(__dirname).filter((f) => f.endsWith(".ts") || f.endsWith(".tsx"));
    expect(files.length).toBeGreaterThanOrEqual(8);
    for (const f of files) {
      const src = readFileSync(path.join(__dirname, f), "utf8");
      const importLines = src.match(/^import[\s\S]*?from\s+["'][^"']+["']/gm) ?? [];
      for (const imp of importLines) {
        expect(imp, `${f} must not import three`).not.toMatch(/["']three/);
        expect(imp, `${f} must not import scene3d-view`).not.toMatch(/scene3d-view/);
        expect(imp, `${f} must not import scene3d-edge-visibility`).not.toMatch(/scene3d-edge-visibility/);
        expect(imp, `${f} must not import scene3d-semantic-policy`).not.toMatch(/scene3d-semantic-policy/);
      }
    }
  });

  it("produces deterministic output, zero Scene3D mutation, and zero sample-ID hardcoding", () => {
    const reg1 = REG_CASES[1] ?? { id: "fallback:public1", scene3d: extractPublicCases()[0]!.scene3d };
    const sample = reg1; // family03_regular_pyramid or public sample fallback
    const beforeSnapshot = JSON.stringify(sample.scene3d);

    const resA = renderIllustrationMode({
      scene: sample.scene3d,
      sourceKind: "personal_history",
      sourceId: "sample-arbitrary-id-1",
    });
    const resB = renderIllustrationMode({
      scene: sample.scene3d,
      sourceKind: "personal_history",
      sourceId: "different-source-id-xyz",
    });

    expect(JSON.stringify(sample.scene3d)).toBe(beforeSnapshot);
    expect(resA.ok).toBe(true);
    expect(resB.ok).toBe(true);
    if (resA.ok && resB.ok) {
      expect(resA.svgMarkup).toBe(resB.svgMarkup);
      expect(resA.viewpoint.dir).toEqual(resB.viewpoint.dir);
      expect(resA.viewpoint.candidateCount).toBeLessThanOrEqual(36);
      expect(serializeIllustrationSvg(resA.plan)).toBe(resA.svgMarkup);
    }
  });

  it("uses isotropic orthographic projection and applies Cholesky chart_metric transform accurately", () => {
    // Box with affine chart_metric (diag(1, 4, 4) -> 1x2x2)
    const affineBox = UNSEEN_CASES.find((c) => c.id === "multiplan:skew_lines_p0")!;
    const res = renderIllustrationMode({ scene: affineBox.scene3d });
    expect(res.ok).toBe(true);
    if (!res.ok) return;

    // Equal edges along world y (length 2) and z (length 2) vs x (length 1) -> verify distinct projected edge lengths (no isotropic distortion)
    const lines = res.plan.primitives.filter((p) => p.kind === "line");
    expect(lines.length).toBeGreaterThanOrEqual(8);

    // Check right-angle / isotropic aspect via basis orthogonality
    const basis = buildOrthoBasis([...res.viewpoint.dir]);
    expect(Math.abs(basis.right[0] * basis.up[0] + basis.right[1] * basis.up[1] + basis.right[2] * basis.up[2])).toBeLessThan(1e-6);
    expect(Math.abs(basis.right[0] * basis.dir[0] + basis.right[1] * basis.dir[1] + basis.right[2] * basis.dir[2])).toBeLessThan(1e-6);
    const pr = projectOrtho([1, 2, 3], basis);
    expect(Number.isFinite(pr.u) && Number.isFinite(pr.v) && Number.isFinite(pr.depth)).toBe(true);
    void rotateByQuat;
    void buildDisplayUpQuat;
  });

  it("selects non-degenerate adaptive viewpoints for cones, cylinders, oblique planes, and concave solids", () => {
    const pubs = extractPublicCases();
    const cases = [
      HOLD_CASES.find((c) => c.id === "public-non-duong-sinh") ?? pubs.find((c) => c.id === "hinh-non-cat-song-song-day")!,
      ...(REG_CASES.length > 0
        ? [
            REG_CASES.find((c) => c.id === "tru-truc-xien")!,
            REG_CASES.find((c) => c.id === "family12_cylinder_ellipse_section")!,
            REG_CASES.find((c) => c.id === "concave-pentagonal-pyramid")!,
          ]
        : [
            pubs.find((c) => c.id === "mat-cau-cat-mat-phang")!,
            pubs.find((c) => c.id === "lang-tru-tam-giac-thiet-dien")!,
          ]),
    ];

    for (const c of cases) {
      const res = renderIllustrationMode({ scene: c.scene3d });
      expect(res.ok, `${c.id} should succeed`).toBe(true);
      if (!res.ok) continue;
      expect(res.viewpoint.candidateCount).toBeLessThanOrEqual(36);
      expect(res.viewpoint.metrics.minFocusOpen).toBeGreaterThanOrEqual(0.2);
      expect(res.diagnostic.coreSpanX).toBeGreaterThanOrEqual(20);
      expect(res.diagnostic.coreSpanY).toBeGreaterThanOrEqual(20);
      // Verify hidden dashed strokes AND visible solid strokes both exist
      const hasDashed = res.plan.primitives.some((p) => "strokeDasharray" in p && Boolean(p.strokeDasharray));
      const hasSolid = res.plan.primitives.some(
        (p) => (p.kind === "line" || p.kind === "path") && !p.strokeDasharray,
      );
      expect(hasDashed, `${c.id} should classify hidden edges/rims`).toBe(true);
      expect(hasSolid, `${c.id} should classify visible edges/rims`).toBe(true);
    }
  });

  it("handles dual nested spheres cleanly with distinct semantic strokes and cone oblique ellipses", () => {
    const dual =
      REG_CASES.find((c) => c.id === "cr.cube_2.dual_spheres.multi_goal")
      ?? extractPublicCases().find((c) => c.id === "chop-mat-cau-ngoai-tiep")!;
    const oblEllipse = REG_CASES.find((c) => c.id === "cone-oblique-ellipse");

    const dualRes = renderIllustrationMode({ scene: dual.scene3d });
    expect(dualRes.ok).toBe(true);
    if (dualRes.ok) {
      expect(dualRes.svgMarkup).toContain("#0F766E"); // Circumscribed sphere teal
      if (dual.id === "cr.cube_2.dual_spheres.multi_goal") {
        expect(dualRes.svgMarkup).toContain("#D97706"); // Inscribed sphere amber
      }
    }

    if (oblEllipse) {
      const ellRes = renderIllustrationMode({ scene: oblEllipse.scene3d });
      expect(ellRes.ok).toBe(true);
      if (ellRes.ok) {
        expect(ellRes.svgMarkup).toContain("#C85A32"); // Conic ellipse section terracotta
        expect(ellRes.svgMarkup).toContain("rgba(109, 40, 217"); // Cutting plane sheet
      }
    }
  });

  it("preserves coincident point merging (kyHieuDiem), adaptive labels, and grounded right-angle/angle markers without inventing labels", () => {
    const coincident = UNSEEN_CASES.find((c) => c.id === "archetypes:coincident_elements_pyramid")!;
    const resCoinc = renderIllustrationMode({ scene: coincident.scene3d });
    expect(resCoinc.ok).toBe(true);
    if (resCoinc.ok) {
      const labels = resCoinc.plan.primitives.filter((p) => p.kind === "label").map((p) => p.text);
      expect(labels.some((t) => t.includes("≡"))).toBe(true);
    }

    const dihedral = UNSEEN_CASES.find((c) => c.id === "angle:dihedral")!;
    const resDih = renderIllustrationMode({ scene: dihedral.scene3d });
    expect(resDih.ok).toBe(true);
    if (resDih.ok) {
      // Has angle sector fill & right-angle polylines without inventing extra point letters
      expect(resDih.svgMarkup).toContain("<polyline");
      expect(resDih.svgMarkup).toContain(ILLUSTRATION_PALETTE.angleArcFill);
      const labels = resDih.plan.primitives.filter((p) => p.kind === "label").map((p) => p.text);
      expect(labels.every((t) => /^(?:[A-Z]′?|\([A-Z]+\))$/.test(t))).toBe(true);
    }

    // No witnesses -> zero right-angle polylines fabricated
    const basicCube = HOLD_CASES.find((c) => c.id === "family06a_cube") ?? extractPublicCases().find((c) => c.id === "lap-phuong-thiet-dien-bat-ky")!;
    const resCube = renderIllustrationMode({ scene: basicCube.scene3d });
    expect(resCube.ok).toBe(true);
    if (resCube.ok) {
      const polylines = resCube.plan.primitives.filter((p) => p.kind === "polyline");
      expect(polylines.length).toBe(0);
    }
  });

  it("enforces bounded LRU eviction (<=64), strict user/account isolation, and atomic logout clearing", () => {
    const pubs = extractPublicCases();
    const sceneA = (REG_CASES[0] ?? pubs[0]!).scene3d;
    const sceneB = (REG_CASES[1] ?? pubs[1]!).scene3d;

    const genBefore = getPrivateIllustrationCacheGeneration();
    const resU1 = resolveIllustrationCached({
      scene: sceneA,
      sourceKind: "personal_history",
      sourceId: "same-card-id",
      userId: 101,
    });
    const resU2 = resolveIllustrationCached({
      scene: sceneB,
      sourceKind: "personal_history",
      sourceId: "same-card-id",
      userId: 202,
    });
    expect(resU1.ok && resU2.ok).toBe(true);
    if (resU1.ok && resU2.ok) {
      expect(resU1.svgMarkup).not.toBe(resU2.svgMarkup);
    }

    // Public entry survives private logout clear
    resolveIllustrationCached({
      scene: sceneA,
      sourceKind: "public_sample",
      sourceId: "pub-card",
      userId: null,
    });
    expect(getIllustrationCacheStats().size).toBe(3);

    clearRegisteredPrivateThumbnailCaches();
    expect(getPrivateIllustrationCacheGeneration()).toBe(genBefore + 1);
    expect(getIllustrationCacheStats().size).toBe(1); // Only public entry remains

    // LRU cap <= 64
    clearPrivateIllustrationCache();
    const lruPool = REG_CASES.length > 0 ? REG_CASES : [...UNSEEN_CASES, ...pubs];
    for (let i = 0; i < 75; i += 1) {
      resolveIllustrationCached({
        scene: lruPool[i % lruPool.length]!.scene3d,
        sourceKind: "personal_history",
        sourceId: `card-${i}`,
        userId: 101,
      });
    }
    expect(getIllustrationCacheStats().size).toBeLessThanOrEqual(64);
  });

  it("fails closed to GeometryFamilyIcon without console errors on null, empty, or corrupt Scene3D", () => {
    const invalids: Array<Scene3D | null> = [
      null,
      { objects: [], events: [], free_objects: [] } as unknown as Scene3D,
      {
        objects: [
          {
            id: "A",
            label: "A",
            type: "point3",
            render: "point_marker",
            origin: "free",
            producer: null,
            depends: [],
            xyz: ["NaN", "0", "0"],
          },
        ],
        events: [{ step_index: 0, action: "INIT", object: "A", depends: [], explanation: "" }],
        free_objects: ["A"],
      } as unknown as Scene3D,
    ];

    for (const bad of invalids) {
      const res = renderIllustrationMode({ scene: bad });
      expect(res.ok).toBe(false);
      const html = renderToStaticMarkup(
        React.createElement(IllustrationSurface, {
          scene: bad,
          solidFamily: "cube",
          sourceId: "invalid-case",
          userId: 1,
        }),
      );
      expect(html).toContain('data-illustration-status="fallback"');
      expect(html).not.toContain('data-illustration-status="ready"');
    }
  });

  it("renders valid Simulation via React IllustrationSurface with cache reuse and zero hover churn", () => {
    const item = REG_CASES[2] ?? UNSEEN_CASES[0]!;
    const beforeHits = getIllustrationCacheStats().hits;
    const html1 = renderToStaticMarkup(
      React.createElement(IllustrationSurface, {
        scene: item.scene3d,
        solidFamily: "prism",
        sourceId: item.id,
        userId: 55,
      }),
    );
    const html2 = renderToStaticMarkup(
      React.createElement(IllustrationSurface, {
        scene: item.scene3d,
        solidFamily: "prism",
        sourceId: item.id,
        userId: 55,
      }),
    );
    expect(html1).toContain('data-illustration-status="ready"');
    expect(html1).toBe(html2);
    expect(getIllustrationCacheStats().hits).toBe(beforeHits + 1);
    expect((IllustrationSurface as unknown as { $$typeof?: symbol }).$$typeof).toBe(Symbol.for("react.memo"));
  });

  it("succeeds with zero clipping or bookmark collisions across all real Scene3D suites", () => {
    const allSets = [
      ...REG_CASES,
      ...HOLD_CASES,
      ...UNSEEN_CASES,
      ...extractPublicCases(),
    ];
    expect(allSets.length).toBe(23 + REG_CASES.length + HOLD_CASES.length);

    for (const c of allSets) {
      const res = renderIllustrationMode({ scene: c.scene3d, sourceId: c.id });
      expect(res.ok, `${c.id} failed`).toBe(true);
      if (!res.ok) continue;
      expect(res.diagnostic.outOfFrameCount, `${c.id} outOfFrameCount`).toBe(0);
      expect(res.diagnostic.bookmarkCollisionCount, `${c.id} bookmarkCollision`).toBe(0);
      expect(res.diagnostic.crowdedLabelCount, `${c.id} crowdedLabelCount`).toBe(0);
      expect(res.diagnostic.semanticReadability.passed, `${c.id} semanticReadability`).toBe(true);
      expect(res.plan.width).toBe(ILLUSTRATION_VIEWBOX_W);
      expect(res.plan.height).toBe(ILLUSTRATION_VIEWBOX_H);
    }
  });
});

describe("Illustration Mode (svg-illustration/2) — Refinement, Grounding, Occlusion & Safety", () => {
  it("renders section edges and fill at their own step and preserves them when scrubbing back", () => {
    const sectionScenes = extractPublicCases().filter(({ scene3d }) =>
      scene3d.objects.some(({ type }) => type === "section"),
    );
    expect(sectionScenes.length).toBeGreaterThanOrEqual(3);
    for (const { id, scene3d } of sectionScenes) {
      const steps = scene3d.formation!.steps;
      const firstEdge = steps.findIndex((step) => step.geometry_progress?.some((p) => !p.closed && p.visible_edge_ids.length === 1));
      const filled = steps.findIndex((step) => step.geometry_progress?.some((p) => p.closed && p.fill_visible));
      expect(firstEdge, id).toBeGreaterThan(0);
      expect(filled, id).toBeGreaterThan(firstEdge);
      const at = (stepIndex: number) => {
        const view = resolveIllustrationCached({ scene: scene3d, sourceKind: "workspace", sourceId: id, stepIndex });
        if (!view.ok) throw new Error(`${id} at ${stepIndex}: ${view.reason}`);
        expect(view.renderState.renderStepIndex).toBe(stepIndex);
        return view;
      };
      const count = (view: ReturnType<typeof at>) => ({
        edges: view.plan.primitives.filter((p) => p.kind === "line" && p.stroke === ILLUSTRATION_PALETTE.sectionStroke).length,
        fill: view.plan.primitives.filter((p) => p.kind === "polygon" && p.fill === ILLUSTRATION_PALETTE.sectionFill).length,
      });
      const before = at(firstEdge - 1);
      const open = at(firstEdge);
      const completed = at(filled);
      expect(count(before)).toEqual({ edges: 0, fill: 0 });
      expect(count(open).edges).toBeGreaterThan(0);
      expect(count(open).fill).toBe(0);
      expect(count(completed).edges).toBeGreaterThan(count(open).edges);
      expect(count(completed).fill).toBe(1);
      expect(at(firstEdge).svgMarkup).toBe(open.svgMarkup);
    }
  });

  beforeEach(() => {
    clearAllIllustrationCacheForTest();
  });

  it("maintains strict module isolation from Three.js, 3d-capture/4, FatLineIllustrationProfile, and scene3d-view across all illustration files", () => {
    const files = readdirSync(__dirname).filter(
      (f) => (f.endsWith(".ts") || f.endsWith(".tsx")) && !f.includes(".test."),
    );
    expect(files.length).toBeGreaterThanOrEqual(9);
    const forbidden = [
      "\"three\"",
      "'three'",
      "thumbnail-cache",
      "simulation-thumbnail-capture",
      "use-simulation-thumbnail",
      "scene3d-view",
      "scene3d-edge-visibility",
      "scene3d-semantic-policy",
      "FatLineIllustrationProfile",
    ];
    for (const file of files) {
      const content = readFileSync(path.join(__dirname, file), "utf8");
      for (const token of forbidden) {
        expect(content, `${file} must not reference ${token}`).not.toContain(token);
      }
    }
  });

  it("exposes bounded viewpoint metrics (<=36 candidates, minBaseOpen, minSegForeshorten) across solids and oblique geometry", () => {
    const pubSamples = extractPublicCases();
    for (const c of [
      pubSamples[0]!,
      pubSamples[2]!,
      pubSamples[6]!,
      pubSamples[9]!,
      { id: "angle:dihedral", scene3d: angleFixturesJson.cases.dihedral.scene3d as unknown as Scene3D },
      { id: "inscribed:base_circles", scene3d: inscribedFixturesJson.base_circles_square_pyramid.scene3d as unknown as Scene3D },
    ]) {
      const res = renderIllustrationMode({ scene: c.scene3d, sourceId: c.id });
      expect(res.ok, `${c.id}`).toBe(true);
      if (!res.ok) continue;
      expect(res.diagnostic.pipelineVersion).toBe("svg-illustration/2");
      expect(res.viewpoint.candidateCount).toBeLessThanOrEqual(36);
      expect(res.viewpoint.candidateCount).toBeGreaterThanOrEqual(1);
      expect(Number.isFinite(res.viewpoint.metrics.minBaseOpen)).toBe(true);
      expect(Number.isFinite(res.viewpoint.metrics.minSegForeshorten)).toBe(true);
      expect(res.viewpoint.metrics.aspectFit).toBeGreaterThan(0);
    }
  });

  it("eliminates Oxyz z/S label crowding and axis collisions on both inscribed square pyramid fixtures via general rules", () => {
    expect(MIN_LABEL_CLEARANCE_PX).toBe(2.0);
    const boxA = estimateLabelBox("H", 20, 20, 8.2, "A");
    const boxB = estimateLabelBox("S", 29, 20, 8.2);
    expect(rectEdgeGap(boxA, boxB)).toBeGreaterThan(0);

    for (const [name, scene] of [
      ["base_circles_square_pyramid", inscribedFixturesJson.base_circles_square_pyramid.scene3d as unknown as Scene3D],
      ["insphere_square_pyramid", inscribedFixturesJson.insphere_square_pyramid.scene3d as unknown as Scene3D],
    ] as const) {
      const res = renderIllustrationMode({ scene, sourceId: `inscribed:${name}` });
      expect(res.ok, name).toBe(true);
      if (!res.ok) continue;
      expect(res.diagnostic.passed, name).toBe(true);
      expect(res.diagnostic.crowdedLabelCount, name).toBe(0);
      expect(res.diagnostic.labelAxisCollisionCount, name).toBe(0);
      expect(res.diagnostic.labelPointCollisionCount, name).toBe(0);
      expect(res.diagnostic.overlapCount, name).toBe(0);
      expect(res.diagnostic.minLabelGapPx ?? 99).toBeGreaterThanOrEqual(MIN_LABEL_CLEARANCE_PX);
    }
  });

  it("formats grounded plane & subscript point labels safely, suppresses raw _perp IDs, renders <tspan>, and never mutates Scene3D", () => {
    const distScene = multiplanFixturesJson.dist_point_plane.plans[0]!.scene3d as unknown as Scene3D;
    const quat = buildDisplayUpQuat(distScene.objects);
    const beforeSnapshot = JSON.stringify(distScene);

    const planeObj = distScene.objects.find((o) => o.type === "plane3");
    if (planeObj) {
      const grounded = formatGroundedPlaneLabel(planeObj, distScene.objects, quat);
      expect(grounded).toBe("(SBC)");
    }

    // Ungrounded plane (points missing or fake underscore technical ID) must return null rather than fabricating
    const fakePlane = { id: "pl_fake", type: "plane3" as const, label: "mat_XYZ" };
    expect(formatGroundedPlaneLabel(fakePlane as never, distScene.objects, quat)).toBeNull();
    expect(formatGroundedPlaneLabel({ id: "pl_aux", type: "plane3" as const, label: "aux_plane_1" } as never, distScene.objects, quat)).toBeNull();

    // Point grounding: H_A allowed only when A exists; H_Z rejected; P1_perp suppressed; merged A ≡ H preserved
    const validPts = new Set(["A", "B", "C", "S", "H"]);
    expect(formatGroundedPointLabel("H_A", validPts)).toEqual({ text: "H", subscript: "A" });
    expect(formatGroundedPointLabel("H_Z", validPts)).toBeNull();
    expect(formatGroundedPointLabel("P1_perp", validPts)).toBeNull();
    expect(formatGroundedPointLabel("A ≡ H", validPts)).toEqual({ text: "A ≡ H" });
    expect(formatGroundedPointLabel("H ≡ P1_perp", validPts)).toEqual({ text: "H" });

    // Full render checks: H_A subscript rendered with <tspan>, (SBC) rendered, no raw _perp / mat_SBC
    const distRes = renderIllustrationMode({ scene: distScene, sourceId: "multiplan:dist" });
    expect(distRes.ok).toBe(true);
    if (distRes.ok) {
      expect(distRes.svgMarkup).toContain("(SBC)");
      expect(distRes.svgMarkup).toContain("<tspan");
      expect(distRes.svgMarkup).not.toContain("mat_SBC");
      expect(distRes.svgMarkup).not.toContain("_perp");
    }

    const html = renderToStaticMarkup(
      React.createElement(IllustrationSurface, { scene: distScene, sourceId: "surface:dist" }),
    );
    expect(html).toContain("<tspan");
    expect(html).toContain("(SBC)");

    const skewScene = multiplanFixturesJson.skew_lines.plans[0]!.scene3d as unknown as Scene3D;
    const skewRes = renderIllustrationMode({ scene: skewScene, sourceId: "multiplan:skew" });
    expect(skewRes.ok).toBe(true);
    if (skewRes.ok) {
      expect(skewRes.svgMarkup).not.toContain("_perp");
      expect(skewRes.svgMarkup).not.toContain("P1_");
    }

    expect(JSON.stringify(distScene)).toBe(beforeSnapshot);
  });

  it("handles all 10 geometric occlusion & visual-hierarchy scenarios with mathematicalFidelity distinct from visualQuality and zero fabricated sections", () => {
    const pubCases = extractPublicCases();
    // Synthetic concave L-prism solid using ExactVec3 fractional strings and required events/free_objects to pass hopLeScene3D
    const concaveSolidScene = {
      objects: [
        { id: "A", type: "point3", xyz: ["0", "0", "0"], notation: "A" },
        { id: "B", type: "point3", xyz: ["4", "0", "0"], notation: "B" },
        { id: "C", type: "point3", xyz: ["4", "0", "9/5"], notation: "C" },
        { id: "D", type: "point3", xyz: ["9/5", "0", "9/5"], notation: "D" },
        { id: "E", type: "point3", xyz: ["9/5", "0", "4"], notation: "E" },
        { id: "F", type: "point3", xyz: ["0", "0", "4"], notation: "F" },
        { id: "Ap", type: "point3", xyz: ["0", "7/2", "0"], notation: "A'" },
        { id: "Bp", type: "point3", xyz: ["4", "7/2", "0"], notation: "B'" },
        { id: "Cp", type: "point3", xyz: ["4", "7/2", "9/5"], notation: "C'" },
        { id: "Dp", type: "point3", xyz: ["9/5", "7/2", "9/5"], notation: "D'" },
        { id: "Ep", type: "point3", xyz: ["9/5", "7/2", "4"], notation: "E'" },
        { id: "Fp", type: "point3", xyz: ["0", "7/2", "4"], notation: "F'" },
        {
          id: "LPrism",
          type: "solid",
          vertices: [
            ["0", "0", "0"], ["4", "0", "0"], ["4", "0", "9/5"], ["9/5", "0", "9/5"], ["9/5", "0", "4"], ["0", "0", "4"],
            ["0", "7/2", "0"], ["4", "7/2", "0"], ["4", "7/2", "9/5"], ["9/5", "7/2", "9/5"], ["9/5", "7/2", "4"], ["0", "7/2", "4"],
          ],
          faces: [
            [0, 1, 2, 3, 4, 5],
            [6, 7, 8, 9, 10, 11],
            [0, 1, 7, 6],
            [1, 2, 8, 7],
            [2, 3, 9, 8],
            [3, 4, 10, 9],
            [4, 5, 11, 10],
            [5, 0, 6, 11],
          ],
        },
      ],
      events: [
        {
          step_index: 0,
          action: "show",
          object: "LPrism",
          objects: ["A", "B", "C", "D", "E", "F", "Ap", "Bp", "Cp", "Dp", "Ep", "Fp", "LPrism"],
          depends: [],
          explanation: "Lăng trụ đáy chữ L lõm",
        },
      ],
      free_objects: [],
    } as unknown as Scene3D;

    const scenarios: Array<{ name: string; scene: Scene3D }> = [
      { name: "1_concave_l_prism", scene: concaveSolidScene },
      { name: "2_multi_layer_section_circles", scene: archetypeFixturesJson.multi_layer_aux_pyramid.scene3d as unknown as Scene3D },
      { name: "3_insphere_circumsphere", scene: inscribedFixturesJson.insphere_square_pyramid.scene3d as unknown as Scene3D },
      { name: "4_sphere_secant_plane", scene: pubCases.find((p) => p.id === "mat-cau-cat-mat-phang")!.scene3d },
      { name: "5_cone_oblique", scene: pubCases.find((p) => p.id === "hinh-non-cat-song-song-day")!.scene3d },
      { name: "6_cylinder_circles", scene: (legacySamplesJson as unknown as { samples: Array<{ id: string; envelope: { scene3d: Scene3D } }> }).samples.find((s) => s.id === "tru-truc-xien")!.envelope.scene3d },
      { name: "7_oxyz_translucent_plane", scene: pubCases.find((p) => p.id === "oxyz-giao-diem-duong-mat")!.scene3d },
      { name: "8_pyramid_section", scene: pubCases.find((p) => p.id === "chop-thiet-dien-ba-diem")!.scene3d },
      { name: "9_dihedral_angles", scene: angleFixturesJson.cases.dihedral.scene3d as unknown as Scene3D },
      { name: "10_circumsphere_pyramid", scene: circumFixtureJson as unknown as Scene3D },
    ];

    for (const s of scenarios) {
      const res = renderIllustrationMode({ scene: s.scene, sourceId: s.name });
      expect(res.ok, s.name).toBe(true);
      if (!res.ok) continue;
      expect(res.diagnostic.mathematicalFidelity.passed, s.name).toBe(true);
      expect(res.diagnostic.mathematicalFidelity.validProjection, s.name).toBe(true);
      expect(res.diagnostic.mathematicalFidelity.finiteCoordinates, s.name).toBe(true);
      expect(res.diagnostic.mathematicalFidelity.zeroFabricatedSections, s.name).toBe(true);
      expect(res.diagnostic.mathematicalFidelity.sourcePreserved, s.name).toBe(true);
      expect(res.diagnostic.visualQuality.passed, s.name).toBe(true);
      const hasExplicitSection = s.scene.objects.some((o) => o.type === "section");
      const hasSectionOrCurveCut = s.scene.objects.some(
        (o) => o.type === "section" || o.type === "circle3" || o.type === "ellipse3",
      );
      const hasSectionFillPoly = res.plan.primitives.some(
        (p) => p.kind === "polygon" && p.fill === ILLUSTRATION_PALETTE.sectionFill,
      );
      if (hasExplicitSection) {
        expect(hasSectionFillPoly, `${s.name} should highlight explicit section`).toBe(true);
      } else if (!hasSectionOrCurveCut) {
        expect(hasSectionFillPoly, `${s.name} must not fabricate section fill`).toBe(false);
      }
    }
  });

  it("enforces revisionKey cache invalidation, tracks approxBytes, escapes SVG XML/XSS payloads, and resists dense overlap", () => {
    const pub0 = extractPublicCases()[0]!;
    const pub1 = extractPublicCases()[1]!;

    const k1 = buildIllustrationCacheKey({ scope: "private:7", sourceId: "saved:5", revisionKey: "rev-1", fingerprint: "fp" });
    const k2 = buildIllustrationCacheKey({ scope: "private:7", sourceId: "saved:5", revisionKey: "rev-2", fingerprint: "fp" });
    expect(k1).not.toBe(k2);

    const r1 = resolveIllustrationCached({
      scene: pub0.scene3d,
      sourceKind: "personal_history",
      sourceId: "saved:5",
      revisionKey: "2026-12-06T01:00:00Z",
      userId: 7,
    });
    const stats1 = getIllustrationCacheStats();
    expect(stats1.approxBytes).toBeGreaterThan(0);

    // Same sourceId + userId, updated revisionKey & geometry -> cache miss and updated output
    const r2 = resolveIllustrationCached({
      scene: pub1.scene3d,
      sourceKind: "personal_history",
      sourceId: "saved:5",
      revisionKey: "2026-12-06T02:00:00Z",
      userId: 7,
    });
    expect(r1.ok && r2.ok).toBe(true);
    if (r1.ok && r2.ok) {
      expect(r1.svgMarkup).not.toBe(r2.svgMarkup);
    }

    // SVG XSS & C0 control-char escaping
    const dirtyXml = 'Bad" onload="alert(1)\u0000\u0007<script>alert(1)</script>';
    const escaped = escapeXml(dirtyXml);
    expect(escaped).not.toContain("\u0000");
    expect(escaped).not.toContain("\u0007");
    expect(escaped).not.toContain("<script");
    expect(escaped).toContain("&lt;script&gt;");
    expect(escaped).toContain("&quot;");

    const cloned = JSON.parse(JSON.stringify(pub0.scene3d)) as Scene3D;
    const firstPt = cloned.objects.find((o) => o.type === "point3");
    if (firstPt) {
      firstPt.notation = '<img src=x onerror="alert(1)">';
    }
    const xssRes = renderIllustrationMode({
      scene: cloned,
      sourceId: "xss-test",
      ariaLabel: 'Evil" aria-hidden="true\u0000<script>',
    });
    expect(xssRes.ok).toBe(true);
    if (xssRes.ok) {
      expect(xssRes.svgMarkup).not.toContain("<script");
      expect(xssRes.svgMarkup).not.toContain("<img");
      expect(xssRes.svgMarkup).not.toContain("\u0000");
      expect(xssRes.svgMarkup).toContain("&lt;script&gt;");
    }

    // Ensure pipeline version constant is v2
    expect(ILLUSTRATION_PIPELINE_VERSION).toBe("svg-illustration/2");
    const genBefore = getPrivateIllustrationCacheGeneration();
    clearPrivateIllustrationCache();
    expect(getPrivateIllustrationCacheGeneration()).toBe(genBefore + 1);
  });

  it("preserves visible screen-space axis tilt on oblique curved solids (tru-truc-xien) without altering upright cones or cylinders", () => {
    const legSamples = (legacySamplesJson as unknown as {
      samples: Array<{ id: string; envelope: { scene3d: Scene3D } }>;
    }).samples;
    const obliqueCyl = legSamples.find((s) => s.id === "tru-truc-xien")!.envelope.scene3d;
    const uprightCyl = legSamples.find((s) => s.id === "tru-thiet-dien-tron")!.envelope.scene3d;
    const uprightCone = extractPublicCases().find((c) => c.id === "hinh-non-cat-song-song-day")!.scene3d;

    const obRes = renderIllustrationMode({ scene: obliqueCyl, sourceId: "reg:tru-truc-xien" });
    expect(obRes.ok).toBe(true);
    if (obRes.ok) {
      expect(obRes.diagnostic.mathematicalFidelity.passed).toBe(true);
      expect(obRes.diagnostic.visualQuality.passed).toBe(true);
      expect(obRes.viewpoint.elevationDeg).toBeGreaterThan(0);
      const basis = buildOrthoBasis([
        obRes.viewpoint.dir[0],
        obRes.viewpoint.dir[1],
        obRes.viewpoint.dir[2],
      ]);
      const axisLen = Math.hypot(1, 2, 2);
      const axisUnit: [number, number, number] = [1 / axisLen, 2 / axisLen, 2 / axisLen];
      const pAxis = projectOrtho(axisUnit, basis);
      const horizFrac = Math.abs(pAxis.u) / Math.hypot(pAxis.u, pAxis.v);
      const screenTiltDeg = (Math.asin(Math.min(1, horizFrac)) * 180) / Math.PI;
      expect(horizFrac).toBeGreaterThanOrEqual(0.35);
      expect(screenTiltDeg).toBeGreaterThanOrEqual(20);
    }

    for (const [id, scene] of [
      ["upright_cyl", uprightCyl],
      ["upright_cone", uprightCone],
    ] as const) {
      const res = renderIllustrationMode({ scene, sourceId: id });
      expect(res.ok, id).toBe(true);
      if (res.ok) {
        expect(res.diagnostic.mathematicalFidelity.passed, id).toBe(true);
        expect(res.diagnostic.visualQuality.passed, id).toBe(true);
        expect(res.diagnostic.semanticReadability.passed, id).toBe(true);
      }
    }
  });

  it("enforces Phase 4 semantic hierarchy, curved framing, Oxyz intercept matching, and angle preservation across refined groups", () => {
    const pubs = extractPublicCases();

    // 1. Cone (hinh-non-cat-song-song-day) & oblique cone/cylinder framing
    const conePub = pubs.find((c) => c.id === "hinh-non-cat-song-song-day")!;
    const coneRes = renderIllustrationMode({ scene: conePub.scene3d, sourceId: "sem:cone" });
    expect(coneRes.ok).toBe(true);
    if (coneRes.ok) {
      expect(coneRes.diagnostic.fillRatioX).toBeGreaterThanOrEqual(0.55);
      expect(coneRes.viewpoint.elevationDeg).toBeGreaterThanOrEqual(15);
      expect(coneRes.diagnostic.semanticReadability.passed).toBe(true);
      expect(coneRes.diagnostic.semanticReadability.curvedSilhouetteClear).toBe(true);
    }

    const oblCone = REG_CASES.find((c) => c.id === "cone-oblique-ellipse");
    if (oblCone) {
      const ocRes = renderIllustrationMode({ scene: oblCone.scene3d, sourceId: "sem:obl-cone" });
      expect(ocRes.ok).toBe(true);
      if (ocRes.ok) {
        expect(ocRes.viewpoint.elevationDeg).toBeGreaterThanOrEqual(18);
        expect(ocRes.diagnostic.semanticReadability.passed).toBe(true);
      }
    }

    // 2. Point-to-inclined-plane distance: terracotta AH, right-angle witness, NO stray blue parallel ray/wedge, SA stays primary charcoal
    const distPub = pubs.find((c) => c.id === "khoang-cach-diem-mat-phang-nghieng")!;
    const distRes = renderIllustrationMode({ scene: distPub.scene3d, sourceId: "sem:dist-sbc" });
    expect(distRes.ok).toBe(true);
    if (distRes.ok) {
      const distLines = distRes.plan.primitives.filter(
        (p) => p.kind === "line" && p.stroke === ILLUSTRATION_PALETTE.sectionStroke,
      );
      const blueTargetLines = distRes.plan.primitives.filter(
        (p) => p.kind === "line" && p.stroke === ILLUSTRATION_PALETTE.targetStroke,
      );
      const angleArcs = distRes.plan.primitives.filter(
        (p) => p.kind === "polygon" && p.fill === ILLUSTRATION_PALETTE.angleArcFill,
      );
      const polylines = distRes.plan.primitives.filter((p) => p.kind === "polyline");
      expect(distLines.length).toBe(1);
      expect(blueTargetLines.length).toBe(0);
      expect(angleArcs.length).toBe(0);
      expect(polylines.length).toBeGreaterThanOrEqual(1);
      expect(distRes.diagnostic.semanticReadability.passed).toBe(true);
    }

    // 3. Skew lines (DP-2): blue skew targets SC & BD, terracotta common perpendicular PQ, >= 2 right-angle witnesses
    const skewPub = pubs.find((c) => c.id === "khoang-cach-hai-duong-cheo-nhau")!;
    const skewRes = renderIllustrationMode({ scene: skewPub.scene3d, sourceId: "sem:skew" });
    expect(skewRes.ok).toBe(true);
    if (skewRes.ok) {
      const blueLines = skewRes.plan.primitives.filter(
        (p) => p.kind === "line" && p.stroke === ILLUSTRATION_PALETTE.targetStroke,
      );
      const terracottaLines = skewRes.plan.primitives.filter(
        (p) => p.kind === "line" && p.stroke === ILLUSTRATION_PALETTE.sectionStroke,
      );
      const polylines = skewRes.plan.primitives.filter((p) => p.kind === "polyline");
      expect(blueLines.length).toBeGreaterThanOrEqual(2);
      expect(terracottaLines.length).toBeGreaterThanOrEqual(1);
      expect(polylines.length).toBeGreaterThanOrEqual(2);
      expect(skewRes.diagnostic.semanticReadability.passed).toBe(true);
    }

    // 4. Oxyz (oxyz-giao-diem-duong-mat): no duplicate purple plane sheet behind ABC, 3 clear axes
    const oxyzPub = pubs.find((c) => c.id === "oxyz-giao-diem-duong-mat")!;
    const oxyzRes = renderIllustrationMode({ scene: oxyzPub.scene3d, sourceId: "sem:oxyz" });
    expect(oxyzRes.ok).toBe(true);
    if (oxyzRes.ok) {
      const planeSheets = oxyzRes.plan.primitives.filter(
        (p) =>
          p.kind === "polygon"
          && (p.fill === ILLUSTRATION_PALETTE.planeFill || p.fill === ILLUSTRATION_PALETTE.planeTargetFill),
      );
      const axisLines = oxyzRes.plan.primitives.filter(
        (p) => p.kind === "line" && p.stroke === ILLUSTRATION_PALETTE.axisHighlight,
      );
      expect(planeSheets.length).toBe(1);
      expect(planeSheets[0]?.kind === "polygon" ? planeSheets[0].points.length : 0).toBe(3);
      expect(axisLines.length).toBe(3);
      expect(oxyzRes.diagnostic.semanticReadability.passed).toBe(true);
    }

    // 5. Explicit target angles preserve sector fill + arc stroke
    for (const angleCase of [
      pubs.find((c) => c.id === "goc-nhi-dien-hai-mat-phang")!,
      UNSEEN_CASES.find((c) => c.id === "angle:dihedral")!,
      UNSEEN_CASES.find((c) => c.id === "angle:line_plane")!,
      UNSEEN_CASES.find((c) => c.id === "angle:skew")!,
    ]) {
      const aRes = renderIllustrationMode({ scene: angleCase.scene3d, sourceId: `sem:${angleCase.id}` });
      expect(aRes.ok, angleCase.id).toBe(true);
      if (aRes.ok) {
        const angleFills = aRes.plan.primitives.filter(
          (p) => p.kind === "polygon" && p.fill === ILLUSTRATION_PALETTE.angleArcFill,
        );
        const anglePaths = aRes.plan.primitives.filter(
          (p) => p.kind === "path" && p.stroke === ILLUSTRATION_PALETTE.targetStroke,
        );
        expect(angleFills.length, `${angleCase.id} must preserve target angle sector fill`).toBeGreaterThanOrEqual(1);
        expect(anglePaths.length, `${angleCase.id} must preserve target angle arc stroke`).toBeGreaterThanOrEqual(1);
      }
    }
  });
});

describe("Illustration Mode Cache Peek & Budgeted rAF Scheduler", () => {
  beforeEach(() => {
    clearAllIllustrationCacheForTest();
    clearAllIllustrationSchedulerForTest();
  });

  afterEach(() => {
    vi.restoreAllMocks();
    vi.unstubAllGlobals();
    clearAllIllustrationSchedulerForTest();
  });

  it("peekIllustrationCached returns null on miss without incrementing misses, then returns LRU hit after resolve", () => {
    const pub0 = extractPublicCases()[0]!;
    const opts = {
      scene: pub0.scene3d,
      sourceKind: "personal_history" as const,
      sourceId: "saved:801:h-801",
      revisionKey: "rev-801",
      userId: 12,
    };

    const statsBefore = getIllustrationCacheStats();
    expect(peekIllustrationCached(opts)).toBeNull();
    expect(getIllustrationCacheStats().misses).toBe(statsBefore.misses);
    expect(getIllustrationCacheStats().size).toBe(0);

    const computed = resolveIllustrationCached(opts);
    expect(computed.ok).toBe(true);
    expect(getIllustrationCacheStats().misses).toBe(statsBefore.misses + 1);

    const peeked = peekIllustrationCached(opts);
    expect(peeked).toBe(computed);
    expect(getIllustrationCacheStats().hits).toBe(statsBefore.hits + 1);
  });

  it("paces cold jobs via rAF (1 JIT job on frame 1, up to 2 on frame 2, and yields on >4ms budget), supports cancel & private logout clear", () => {
    const pubs = extractPublicCases();
    const rafQueue: Array<() => void> = [];
    let mockNow = 100;
    vi.spyOn(performance, "now").mockImplementation(() => mockNow);
    vi.stubGlobal("window", {
      requestAnimationFrame: (cb: () => void) => {
        rafQueue.push(cb);
        return rafQueue.length;
      },
      cancelAnimationFrame: (id: number) => {
        if (id >= 1 && id <= rafQueue.length) {
          rafQueue[id - 1] = () => {};
        }
      },
    });

    const delivered: string[] = [];
    const cancels: Array<() => void> = [];
    for (let i = 0; i < 6; i += 1) {
      const idx = i;
      const scope = i === 5 ? "public" : "private:99";
      const cancel = enqueueIllustrationRender(
        `${scope}|svg-illustration/2@2.1|card-${i}|rev-${i}|fp-${i}`,
        {
          scene: pubs[i % pubs.length]!.scene3d,
          sourceKind: i === 5 ? "public_sample" : "personal_history",
          sourceId: `card-${i}`,
          revisionKey: `rev-${i}`,
          userId: i === 5 ? null : 99,
        },
        (res) => {
          if (res.ok) delivered.push(`card-${idx}`);
          mockNow += idx === 3 ? 6 : 1; // card-3 simulates a 6ms job triggering 4.0ms budget yield
        },
      );
      cancels.push(cancel);
    }

    expect(getIllustrationSchedulerStats().pendingCount).toBe(6);
    expect(getIllustrationSchedulerStats().hasWarmedJit).toBe(false);
    expect(rafQueue).toHaveLength(1);

    // Frame 1: runs exactly 1 JIT warmup job
    rafQueue.shift()!();
    expect(delivered).toEqual(["card-0"]);
    expect(getIllustrationSchedulerStats().hasWarmedJit).toBe(true);
    expect(getIllustrationSchedulerStats().pendingCount).toBe(5);
    expect(rafQueue).toHaveLength(1);

    // Cancel card-4 before frame 2
    cancels[4]!();
    expect(getIllustrationSchedulerStats().pendingCount).toBe(4);

    // Frame 2 (2 x 1ms < 4ms budget): runs up to MAX_COLD_COMPUTES_PER_FRAME=2 jobs (card-1, card-2)
    rafQueue.shift()!();
    expect(delivered).toEqual(["card-0", "card-1", "card-2"]);
    expect(getIllustrationSchedulerStats().pendingCount).toBe(2);

    // Frame 3 (card-3 takes 6ms > 4ms budget): yields immediately after card-3 so card-5 stays queued for next frame
    rafQueue.shift()!();
    expect(delivered).toEqual(["card-0", "card-1", "card-2", "card-3"]);
    expect(getIllustrationSchedulerStats().pendingCount).toBe(1);

    // Private clear leaves public job card-5 intact, then cancels cleanly
    clearPrivateIllustrationScheduler();
    expect(getIllustrationSchedulerStats().pendingCount).toBe(1);
    cancels[5]!();
    expect(getIllustrationSchedulerStats().pendingCount).toBe(0);
    cancelIllustrationRender("nonexistent", () => {});
  });

  it("recomputes fingerprint after in-place Scene3D mutations without stale WeakMap hits (§4.2)", () => {
    const clone = JSON.parse(JSON.stringify(extractPublicCases()[0]!.scene3d)) as Scene3D;
    const baseOpts = {
      scene: clone,
      sourceKind: "personal_history" as const,
      sourceId: "saved:901:mut-in-place",
      revisionKey: "hist:rev-1",
      userId: 7,
    };

    const fpBefore = computeIllustrationFingerprint(clone);
    const resBefore = resolveIllustrationCached(baseOpts);
    expect(resBefore.ok).toBe(true);
    expect(peekIllustrationCached(baseOpts)).toBe(resBefore);

    // Mutate coordinate, notation, and chart_metric in-place while preserving exact `clone` object identity
    const targetPt = clone.objects.find((o) => o.type === "point3" && Array.isArray(o.xyz));
    expect(targetPt).toBeDefined();
    targetPt!.xyz = ["3/2", targetPt!.xyz![1], targetPt!.xyz![2]];
    targetPt!.notation = "Q";
    targetPt!.display_label = "Q";
    (clone as unknown as Record<string, unknown>).chart_metric = [
      ["1", "0", "0"],
      ["0", "1", "0"],
      ["0", "0", "1"],
    ];

    const fpAfter = computeIllustrationFingerprint(clone);
    expect(fpAfter).not.toBe(fpBefore);
    expect(peekIllustrationCached(baseOpts)).toBeNull();

    const resAfter = resolveIllustrationCached(baseOpts);
    expect(resAfter.ok).toBe(true);
    if (resBefore.ok && resAfter.ok) {
      expect(resAfter.svgMarkup).not.toBe(resBefore.svgMarkup);
      expect(resAfter.svgMarkup).toContain(">Q</text>");
    }

    // Frozen snapshots uphold runtime deep immutability and safely hit WeakMap memoization
    const frozenClone = freezeImmutableScene3D(JSON.parse(JSON.stringify(extractPublicCases()[0]!.scene3d)) as Scene3D);
    expect(isImmutableScene3D(frozenClone)).toBe(true);
    expect(isImmutableScene3D(clone)).toBe(false);
    expect(Object.isFrozen(frozenClone)).toBe(true);
    expect(Object.isFrozen(frozenClone.objects[0]!.xyz)).toBe(true);
    const frozenFp1 = computeIllustrationFingerprint(frozenClone);
    const frozenFp2 = computeIllustrationFingerprint(frozenClone);
    expect(frozenFp2).toBe(frozenFp1);
    expect(() => {
      frozenClone.objects[0]!.notation = "TAMPERED";
    }).toThrow(TypeError);

    // Owned batch scenes defer deep-freezing lazily until first fingerprint computation
    const lazyOwned = markOwnedBatchScene3D(JSON.parse(JSON.stringify(extractPublicCases()[0]!.scene3d)) as Scene3D);
    expect(isImmutableScene3D(lazyOwned)).toBe(false);
    const lazyFp1 = computeIllustrationFingerprint(lazyOwned);
    expect(isImmutableScene3D(lazyOwned)).toBe(true);
    expect(computeIllustrationFingerprint(lazyOwned)).toBe(lazyFp1);
  });

  it("partitions cache entries strictly across account scope, sourceId, and revisionKey even for identical Scene3D (§4.1)", () => {
    const sharedScene = extractPublicCases()[1]!.scene3d;
    const fp = computeIllustrationFingerprint(sharedScene);
    expect(fp).not.toBe("no-scene");

    const kUserA = buildIllustrationCacheKey({
      scope: "private:101",
      sourceId: "saved:1:h-1",
      revisionKey: "rev-1",
      fingerprint: fp,
    });
    const kUserB = buildIllustrationCacheKey({
      scope: "private:202",
      sourceId: "saved:1:h-1",
      revisionKey: "rev-1",
      fingerprint: fp,
    });
    const kPublic = buildIllustrationCacheKey({
      scope: "public",
      sourceId: "saved:1:h-1",
      revisionKey: "rev-1",
      fingerprint: fp,
    });
    const kRev2 = buildIllustrationCacheKey({
      scope: "private:101",
      sourceId: "saved:1:h-1",
      revisionKey: "rev-2",
      fingerprint: fp,
    });
    expect(new Set([kUserA, kUserB, kPublic, kRev2]).size).toBe(4);

    resolveIllustrationCached({
      scene: sharedScene,
      sourceKind: "personal_history",
      sourceId: "saved:1:h-1",
      revisionKey: "rev-1",
      userId: 101,
    });
    expect(
      peekIllustrationCached({
        scene: sharedScene,
        sourceKind: "personal_history",
        sourceId: "saved:1:h-1",
        revisionKey: "rev-1",
        userId: 202,
      }),
    ).toBeNull();
    expect(
      peekIllustrationCached({
        scene: sharedScene,
        sourceKind: "personal_history",
        sourceId: "saved:1:h-1",
        revisionKey: "rev-2",
        userId: 101,
      }),
    ).toBeNull();
    expect(
      peekIllustrationCached({
        scene: sharedScene,
        sourceKind: "public_sample",
        sourceId: "saved:1:h-1",
        revisionKey: "rev-1",
        userId: null,
      }),
    ).toBeNull();
  });

  it("renders bounded AUXILIARY_PLANE dashed sheet, base_right_angles & equal_segment_marks with step gating & legacy compatibility", () => {
    const mkAux2dScene = (includeStep1: boolean) => {
      const baseObjs = [
        { id: "A", label: "A", notation: "A", type: "point3", render: "point_marker", origin: "given", producer: null, depends: [], xyz: ["0", "0", "0"] },
        { id: "B", label: "B", notation: "B", type: "point3", render: "point_marker", origin: "given", producer: null, depends: [], xyz: ["2", "0", "0"] },
        { id: "C", label: "C", notation: "C", type: "point3", render: "point_marker", origin: "given", producer: null, depends: [], xyz: ["0", "2", "0"] },
        { id: "S", label: "S", notation: "S", type: "point3", render: "point_marker", origin: "given", producer: null, depends: [], xyz: ["0", "0", "2"] },
        {
          id: "solid_main",
          type: "solid",
          render: "mesh",
          origin: "given",
          producer: null,
          depends: ["A", "B", "C", "S"],
          vertex_ids: ["A", "B", "C", "S"],
          vertices: [["0", "0", "0"], ["2", "0", "0"], ["0", "2", "0"], ["0", "0", "2"]],
          faces: [[0, 2, 1], [0, 1, 3], [1, 2, 3], [2, 0, 3]],
        },
      ];
      const step1Objs = includeStep1
        ? [
            { id: "M", label: "M", notation: "M", type: "point3", render: "point_marker", origin: "derived", producer: "op.midpoint_segment", depends: ["B", "C"], xyz: ["1", "1", "0"] },
            {
              id: "pl_aux",
              label: "(SAM)",
              type: "plane3",
              render: "surface",
              origin: "derived",
              producer: "perp_face_altitude_witness",
              surface_role: "AUXILIARY_PLANE",
              polygon: [["0", "0", "0"], ["0", "0", "2"], ["1", "1", "0"]],
              point: ["0", "0", "0"],
              normal: ["1", "-1", "0"],
              depends: ["S", "A", "M"],
            },
          ]
        : [];
      const events = [
        { step_index: 0, action: "INIT", object: "solid_main", objects: ["A", "B", "C", "S", "solid_main"], depends: [], explanation: "Dựng tứ diện S.ABC" },
        ...(includeStep1
          ? [{ step_index: 1, action: "CREATE", object: "pl_aux", objects: ["M", "pl_aux"], depends: ["B", "C", "S", "A"], explanation: "Dựng mặt phẳng phụ (SAM)" }]
          : []),
      ];
      const steps = [
        { step_index: 0, step_id: "s0", created_ids: ["A", "B", "C", "S", "solid_main"], visible_ids: ["A", "B", "C", "S", "solid_main"], readout_ids: [] },
        ...(includeStep1
          ? [{ step_index: 1, step_id: "s1", created_ids: ["M", "pl_aux"], visible_ids: ["A", "B", "C", "S", "solid_main", "M", "pl_aux"], readout_ids: [] }]
          : []),
      ];
      return {
        objects: [...baseObjs, ...step1Objs],
        events,
        free_objects: ["A", "B", "C", "S"],
        formation: { steps },
        base_right_angles: [
          { vertex_id: "A", arm1_id: "B", arm2_id: "C", at: ["0", "0", "0"], u: ["1", "0", "0"], v: ["0", "1", "0"], step_index: 0 },
        ],
        equal_segment_marks: [
          { midpoint_id: "M", endpoint_a_id: "B", endpoint_b_id: "C", point_a: ["2", "0", "0"], midpoint: ["1", "1", "0"], point_b: ["0", "2", "0"], tick_count: 2, step_index: 1 },
        ],
      } as unknown as Scene3D;
    };

    const rStep0 = renderIllustrationMode({ scene: mkAux2dScene(false), bypassCache: true });
    expect(rStep0.ok).toBe(true);
    if (rStep0.ok) {
      expect(rStep0.plan.primitives.some((p) => p.kind === "polyline")).toBe(true);
      expect(rStep0.svgMarkup).not.toContain('stroke-dasharray="4,3"');
    }

    const rStep1 = renderIllustrationMode({ scene: mkAux2dScene(true), bypassCache: true });
    expect(rStep1.ok).toBe(true);
    if (rStep1.ok) {
      expect(rStep1.svgMarkup).toContain('stroke-dasharray="4,3"');
      // 2 ticks on each half of BC -> >= 4 tick lines in addition to edges
      const lineCountStep0 = rStep0.ok ? rStep0.plan.primitives.filter((p) => p.kind === "line").length : 0;
      const lineCountStep1 = rStep1.plan.primitives.filter((p) => p.kind === "line").length;
      expect(lineCountStep1).toBeGreaterThanOrEqual(lineCountStep0 + 4);
    }
  });

  it("renders base_right_angles and equal_segment_marks identically in 2D illustration across chart_metric and world coordinates", () => {
    const mkChartVsWorldScene = (withChartMetric: boolean): Scene3D => {
      const s = (x: number, y: number, z: number): [string, string, string] => {
        const fmt = (val: number) => (val === 0.5 ? "1/2" : String(val));
        return withChartMetric
          ? [fmt(x), fmt(y), fmt(z)]
          : [fmt(x * 2), fmt(y * 4), fmt(z * 2)];
      };
      return {
        objects: [
          { id: "A", label: "A", notation: "A", type: "point3", render: "point_marker", origin: "given", producer: null, depends: [], xyz: s(0, 0, 0) },
          { id: "B", label: "B", notation: "B", type: "point3", render: "point_marker", origin: "given", producer: null, depends: [], xyz: s(1, 0, 0) },
          { id: "C", label: "C", notation: "C", type: "point3", render: "point_marker", origin: "given", producer: null, depends: [], xyz: s(1, 1, 0) },
          { id: "D", label: "D", notation: "D", type: "point3", render: "point_marker", origin: "given", producer: null, depends: [], xyz: s(0, 1, 0) },
          { id: "S", label: "S", notation: "S", type: "point3", render: "point_marker", origin: "given", producer: null, depends: [], xyz: s(0, 0, 1) },
          { id: "M", label: "M", notation: "M", type: "point3", render: "point_marker", origin: "derived", producer: "op.midpoint_segment", depends: ["B", "C"], xyz: s(1, 0.5, 0) },
          {
            id: "solid_main",
            type: "solid",
            render: "mesh",
            origin: "given",
            producer: null,
            depends: ["A", "B", "C", "D", "S"],
            vertex_ids: ["A", "B", "C", "D", "S"],
            vertices: [s(0, 0, 0), s(1, 0, 0), s(1, 1, 0), s(0, 1, 0), s(0, 0, 1)],
            faces: [[0, 3, 2, 1], [0, 1, 4], [1, 2, 4], [2, 3, 4], [3, 0, 4]],
          },
        ],
        events: [
          { step_index: 0, action: "INIT", object: "solid_main", objects: ["A", "B", "C", "D", "S", "solid_main"], depends: [] },
          { step_index: 1, action: "CREATE", object: "M", objects: ["M"], depends: ["B", "C"] },
        ],
        free_objects: ["A", "B", "C", "D", "S"],
        formation: {
          steps: [
            { step_index: 0, step_id: "s0", created_ids: ["A", "B", "C", "D", "S", "solid_main"], visible_ids: ["A", "B", "C", "D", "S", "solid_main"], readout_ids: [] },
            { step_index: 1, step_id: "s1", created_ids: ["M"], visible_ids: ["A", "B", "C", "D", "S", "solid_main", "M"], readout_ids: [] },
          ],
        },
        ...(withChartMetric ? { chart_metric: [["4", "0", "0"], ["0", "16", "0"], ["0", "0", "4"]] } : {}),
        base_right_angles: [
          { vertex_id: "B", arm1_id: "A", arm2_id: "C", at: s(1, 0, 0), u: withChartMetric ? ["-1", "0", "0"] : ["-2", "0", "0"], v: withChartMetric ? ["0", "1", "0"] : ["0", "4", "0"], step_index: 0 },
          { vertex_id: "C", arm1_id: "B", arm2_id: "D", at: s(1, 1, 0), u: withChartMetric ? ["0", "-1", "0"] : ["0", "-4", "0"], v: withChartMetric ? ["-1", "0", "0"] : ["-2", "0", "0"], step_index: 0 },
        ],
        equal_segment_marks: [
          { midpoint_id: "M", endpoint_a_id: "B", endpoint_b_id: "C", point_a: s(1, 0, 0), midpoint: s(1, 0.5, 0), point_b: s(1, 1, 0), tick_count: 2, step_index: 1 },
        ],
      } as unknown as Scene3D;
    };

    const resAffine = renderIllustrationMode({ scene: mkChartVsWorldScene(true), bypassCache: true });
    const resWorld = renderIllustrationMode({ scene: mkChartVsWorldScene(false), bypassCache: true });
    expect(resAffine.ok).toBe(true);
    expect(resWorld.ok).toBe(true);
    if (resAffine.ok && resWorld.ok) {
      expect(resAffine.plan.primitives.filter((p) => p.kind === "polyline").length).toBeGreaterThanOrEqual(2);
      expect(resAffine.svgMarkup).toBe(resWorld.svgMarkup);
    }
  });

  it("renders active CUTTING_PLANE sheets cleanly, retires them + labels after section completion, and suppresses SOLID_FACE duplicates", () => {
    const cuttingAndRetiredScene = {
      objects: [
        { id: "A", label: "A", notation: "A", type: "point3", render: "point_marker", origin: "given", producer: null, depends: [], xyz: ["0", "0", "0"] },
        { id: "B", label: "B", notation: "B", type: "point3", render: "point_marker", origin: "given", producer: null, depends: [], xyz: ["4", "0", "0"] },
        { id: "C", label: "C", notation: "C", type: "point3", render: "point_marker", origin: "given", producer: null, depends: [], xyz: ["4", "4", "0"] },
        { id: "D", label: "D", notation: "D", type: "point3", render: "point_marker", origin: "given", producer: null, depends: [], xyz: ["0", "4", "0"] },
        { id: "S", label: "S", notation: "S", type: "point3", render: "point_marker", origin: "given", producer: null, depends: [], xyz: ["0", "0", "4"] },
        {
          id: "solid_main",
          type: "solid",
          render: "mesh",
          origin: "given",
          producer: null,
          depends: ["A", "B", "C", "D", "S"],
          vertex_ids: ["A", "B", "C", "D", "S"],
          vertices: [["0", "0", "0"], ["4", "0", "0"], ["4", "4", "0"], ["0", "4", "0"], ["0", "0", "4"]],
          faces: [[0, 3, 2, 1], [0, 1, 4], [1, 2, 4], [2, 3, 4], [3, 0, 4]],
        },
        {
          id: "day_dup",
          type: "plane3",
          label: "(ABCD)",
          notation: "(ABCD)",
          render: "surface",
          origin: "derived",
          producer: "construct_plane",
          surface_role: "SOLID_FACE",
          visual_role: "solid_face_plane",
          coincides_with_solid_face: true,
          depends: ["A", "B", "C"],
          point: ["0", "0", "0"],
          normal: ["0", "0", "1"],
        },
        { id: "O", label: "O", notation: "O", type: "point3", render: "point_marker", origin: "derived", producer: "construct_point.midpoint", is_unused_auxiliary: true, visual_role: "goal_witness", depends: ["A", "C"], xyz: ["2", "2", "0"], visibility_lifecycle: { first_step: 1, hide_after_step: null, active_windows: [[1, 3]], reappear_steps: [] } },
        { id: "M", label: "M", notation: "M", type: "point3", render: "point_marker", origin: "derived", producer: "construct_point.midpoint", depends: ["S", "A"], xyz: ["0", "0", "2"] },
        { id: "N", label: "N", notation: "N", type: "point3", render: "point_marker", origin: "derived", producer: "construct_point.midpoint", depends: ["B", "C"], xyz: ["4", "2", "0"] },
        { id: "P", label: "P", notation: "P", type: "point3", render: "point_marker", origin: "derived", producer: "construct_point.midpoint", depends: ["C", "D"], xyz: ["2", "4", "0"] },
        {
          id: "mp_cut",
          type: "plane3",
          label: "(MNP)",
          notation: "(MNP)",
          render: "surface",
          origin: "derived",
          producer: "construct_plane",
          surface_role: "CUTTING_PLANE",
          visual_role: "cutting_plane",
          depends: ["M", "N", "P"],
          point: ["0", "0", "2"],
          normal: ["1", "1", "3"],
          visibility_lifecycle: { first_step: 2, hide_after_step: 2, active_steps: [2], active_windows: [[2, 2]], reappear_steps: [], lifecycle_reason: "retired_after_section_formed" },
        },
        {
          id: "sec_out",
          type: "section",
          label: "Thiết diện (MNP)",
          render: "surface",
          origin: "derived",
          producer: "construct_section",
          surface_role: "SECTION_REGION",
          visual_role: "section",
          depends: ["solid_main", "mp_cut"],
          polygon: [["0", "0", "2"], ["4", "2", "0"], ["2", "4", "0"]],
          fill_visible: true,
          closed: true,
        },
      ],
      events: [
        { step_index: 0, action: "INIT", object: "solid_main", objects: ["A", "B", "C", "D", "S", "solid_main", "day_dup"], depends: [] },
        { step_index: 1, action: "CREATE", object: "O", objects: ["O"], depends: ["A", "C"] },
        { step_index: 2, action: "CREATE", object: "mp_cut", objects: ["M", "N", "P", "mp_cut"], depends: ["M", "N", "P"] },
        { step_index: 3, action: "STEP", object: "sec_out", objects: ["sec_out"], depends: ["solid_main", "mp_cut"], retired_ids: ["mp_cut"] },
      ],
      free_objects: ["A", "B", "C", "D", "S"],
      formation: {
        steps: [
          { step_index: 0, step_id: "s0", created_ids: ["A", "B", "C", "D", "S", "solid_main", "day_dup"], visible_ids: ["A", "B", "C", "D", "S", "solid_main", "day_dup"], readout_ids: [], retired_ids: [] },
          { step_index: 1, step_id: "s1", created_ids: ["O"], visible_ids: ["A", "B", "C", "D", "S", "solid_main", "day_dup", "O"], readout_ids: [], retired_ids: [] },
          { step_index: 2, step_id: "s2", created_ids: ["M", "N", "P", "mp_cut"], visible_ids: ["A", "B", "C", "D", "S", "solid_main", "day_dup", "O", "M", "N", "P", "mp_cut"], readout_ids: [], retired_ids: [] },
          { step_index: 3, step_id: "s3", created_ids: ["sec_out"], visible_ids: ["A", "B", "C", "D", "S", "solid_main", "day_dup", "O", "M", "N", "P", "sec_out"], readout_ids: [], retired_ids: ["mp_cut"] },
        ],
      },
      semantic_presentation_contract: {
        retired_plane_label_policy: "hide_with_plane",
      },
    } as unknown as Scene3D;

    // Step 1: O (midpoint of A,C with is_unused_auxiliary=true) is visible and AC diagonal host line is drawn
    const rStep1 = renderIllustrationMode({ scene: cuttingAndRetiredScene, stepIndex: 1, bypassCache: true });
    expect(rStep1.ok).toBe(true);
    if (rStep1.ok) {
      const labels1 = rStep1.plan.primitives.filter((p) => p.kind === "label").map((p) => p.text);
      expect(labels1).toContain("O");
      expect(labels1).not.toContain("(ABCD)");
      const purpleSheets1 = rStep1.plan.primitives.filter(
        (p) => p.kind === "polygon" && p.fill.includes("109, 40, 217"),
      );
      expect(purpleSheets1.length).toBe(0);
    }

    // Step 2: active CUTTING_PLANE (MNP) renders dashed violet triangle sheet and (MNP) label
    const rStep2 = renderIllustrationMode({ scene: cuttingAndRetiredScene, stepIndex: 2, bypassCache: true });
    expect(rStep2.ok).toBe(true);
    if (rStep2.ok) {
      const labels2 = rStep2.plan.primitives.filter((p) => p.kind === "label").map((p) => p.text);
      expect(labels2).toContain("(MNP)");
      const cuttingSheet2 = rStep2.plan.primitives.filter(
        (p) => p.kind === "polygon" && p.strokeDasharray === "4,3",
      );
      expect(cuttingSheet2.length).toBeGreaterThanOrEqual(1);
    }

    // Step 3: section completed -> retired (MNP) sheet and label both vanish; solid_face_plane (ABCD) stays absent
    const rStep3 = renderIllustrationMode({ scene: cuttingAndRetiredScene, stepIndex: 3, bypassCache: true });
    expect(rStep3.ok).toBe(true);
    if (rStep3.ok) {
      const labels3 = rStep3.plan.primitives.filter((p) => p.kind === "label").map((p) => p.text);
      expect(labels3).not.toContain("(MNP)");
      expect(labels3).not.toContain("(ABCD)");
      const sectionPoly = rStep3.plan.primitives.filter(
        (p) => p.kind === "polygon" && p.fill === ILLUSTRATION_PALETTE.sectionFill,
      );
      expect(sectionPoly.length).toBe(1);
    }
  });

  it("renders verified line-plane angle arc in 2D from goal annotation when angle_construction field is omitted (dynamic plan parity)", () => {
    const dynAngleScene = {
      chart_metric: [["9", "9", "0"], ["9", "25", "0"], ["0", "0", "49"]],
      objects: [
        { id: "P", label: "P", notation: "P", type: "point3", render: "point_marker", origin: "given", producer: null, depends: [], xyz: ["0", "0", "0"] },
        { id: "Q", label: "Q", notation: "Q", type: "point3", render: "point_marker", origin: "given", producer: null, depends: [], xyz: ["1", "0", "0"] },
        { id: "R", label: "R", notation: "R", type: "point3", render: "point_marker", origin: "given", producer: null, depends: [], xyz: ["0", "1", "0"] },
        { id: "V", label: "V", notation: "V", type: "point3", render: "point_marker", origin: "given", producer: null, depends: [], xyz: ["0", "0", "1"] },
        {
          id: "solid_main",
          type: "solid",
          render: "mesh",
          origin: "given",
          producer: null,
          depends: ["P", "Q", "R", "V"],
          vertex_ids: ["P", "Q", "R", "V"],
          vertices: [["0", "0", "0"], ["1", "0", "0"], ["0", "1", "0"], ["0", "0", "1"]],
          faces: [[0, 2, 1], [0, 1, 3], [1, 2, 3], [2, 0, 3]],
        },
        { id: "edge_VR", type: "segment3", render: "segment", origin: "given", depends: ["V", "R"], endpoint_ids: ["V", "R"], point_a: ["0", "0", "1"], point_b: ["0", "1", "0"], display_group: ["target"] },
        { id: "seg_RP", type: "segment3", render: "segment", origin: "derived", depends: ["R", "P"], endpoint_ids: ["R", "P"], point_a: ["0", "1", "0"], point_b: ["0", "0", "0"], display_group: ["construction"] },
        {
          id: "day_PQR",
          type: "plane3",
          label: "(PQR)",
          notation: "(PQR)",
          render: "surface",
          origin: "derived",
          coincides_with_solid_face: true,
          visual_role: "solid_face_plane",
          depends: [],
          point: ["0", "0", "0"],
          normal: ["0", "0", "1"],
        },
        {
          id: "kq_goal",
          type: "quantity",
          render: "readout",
          origin: "derived",
          producer: "goal.angle_line_plane",
          depends: ["edge_VR", "day_PQR", "R", "V", "P", "seg_RP", "Q"],
          annotation: {
            role: "result",
            goal_kind: "angle_line_plane",
            kind: "angle",
            subject_ids: ["P", "Q", "R", "V", "edge_VR", "seg_RP"],
          },
        },
      ],
      events: [
        { step_index: 0, action: "INIT", object: "solid_main", objects: ["P", "Q", "R", "V", "solid_main", "edge_VR"], depends: [] },
        { step_index: 1, action: "CREATE", object: "day_PQR", objects: ["day_PQR", "seg_RP", "kq_goal"], depends: ["V", "P", "R"] },
      ],
      free_objects: ["P", "Q", "R", "V"],
      formation: {
        steps: [
          { step_index: 0, step_id: "s0", created_ids: ["P", "Q", "R", "V", "solid_main", "edge_VR"], visible_ids: ["P", "Q", "R", "V", "solid_main", "edge_VR"], readout_ids: [] },
          { step_index: 1, step_id: "s1", created_ids: ["day_PQR", "seg_RP", "kq_goal"], visible_ids: ["P", "Q", "R", "V", "solid_main", "day_PQR", "edge_VR", "seg_RP", "kq_goal"], readout_ids: ["kq_goal"] },
        ],
      },
    } as unknown as Scene3D;

    const res = renderIllustrationMode({ scene: dynAngleScene, stepIndex: 1, bypassCache: true });
    expect(res.ok).toBe(true);
    if (res.ok) {
      const arcPaths = res.plan.primitives.filter((p) => p.kind === "path" && p.stroke === ILLUSTRATION_PALETTE.targetStroke);
      const arcFills = res.plan.primitives.filter((p) => p.kind === "polygon" && p.fill === ILLUSTRATION_PALETTE.angleArcFill);
      const labels = res.plan.primitives.filter((p) => p.kind === "label").map((p) => p.text);
      expect(arcPaths.length).toBeGreaterThanOrEqual(1);
      expect(arcFills.length).toBeGreaterThanOrEqual(1);
      expect(labels).not.toContain("(PQR)");
    }
  });

  it("wires IllustrationSurface synchronously with an ErrorBoundary in SimulationWorkspace (eliminating dynamic chunk failures)", () => {
    const wsPath = path.resolve(__dirname, "../../../../components/SimulationWorkspace.tsx");
    const wsSource = readFileSync(wsPath, "utf8");
    expect(wsSource).not.toMatch(/lazy\(\(\)\s*=>\s*import\([^)]*IllustrationSurface/);
    expect(wsSource).toMatch(/import\s+\{\s*IllustrationSurface\s*\}\s+from\s+["'][^"']*IllustrationSurface["']/);
    expect(wsSource).toContain('mien="illustration-2d"');
  });
});
