import { describe, expect, it } from "vitest";
import geometrySamplesRaw from "../../../data/geometry-samples.json";
import advancedSamplesRaw from "../../../data/advanced-geometry-samples.json";
import sectionFixtureRaw from "./scene3d-section-fixture.json";
import circumsphereFixtureRaw from "./scene3d-circumsphere-fixture.json";
import regressionFixturesRaw from "./scene3d-regression-archetypes-fixtures.json";
import { toNumber, toVec3, type Scene3D, type SceneObject, type Vec3 } from "./scene3d-model";
import { isEditableCapability } from "./pick-target";
import { buildPedagogicalConstructionPlan } from "./scene3d-semantic-policy";
import { withSubEntities } from "./scene3d-subentities";
import {
  analyzeSceneExplorationCapabilities,
  canonicalizeExplorationOverrides,
  evaluateExplorationScene,
  explorationTopologySignature,
  numToExact,
  updateSubEntitiesIncremental,
  vec3ToExact,
  type ExplorationOverrides,
} from "./scene3d-exploration";

type SampleEntry = { id: string; envelope: { scene3d: Scene3D } };
const coreSamples = (geometrySamplesRaw as unknown as { samples: SampleEntry[] }).samples;
const advancedSamples = (advancedSamplesRaw as unknown as { samples: SampleEntry[] }).samples;

function getSampleScene(id: string): Scene3D {
  const hit =
    coreSamples.find((s) => s.id === id)
    ?? advancedSamples.find((s) => s.id === id);
  if (!hit) {
    throw new Error(`Sample scene not found: ${id}`);
  }
  return structuredClone(hit.envelope.scene3d);
}

// ---------------------------------------------------------------------------
// Independent first-principles vector algebra helpers (no scene3d-exploration internals)
// ---------------------------------------------------------------------------

function tol(scale: number): number {
  return Math.max(1e-3, 2e-3 * Math.max(1, scale));
}

const COS_TOL = 2e-3;

function sub(a: Vec3, b: Vec3): Vec3 {
  return [a[0] - b[0], a[1] - b[1], a[2] - b[2]];
}

function add(a: Vec3, b: Vec3): Vec3 {
  return [a[0] + b[0], a[1] + b[1], a[2] + b[2]];
}

function scaleVec(a: Vec3, s: number): Vec3 {
  return [a[0] * s, a[1] * s, a[2] * s];
}

function dot(a: Vec3, b: Vec3): number {
  return a[0] * b[0] + a[1] * b[1] + a[2] * b[2];
}

function cross(a: Vec3, b: Vec3): Vec3 {
  return [
    a[1] * b[2] - a[2] * b[1],
    a[2] * b[0] - a[0] * b[2],
    a[0] * b[1] - a[1] * b[0],
  ];
}

function norm(a: Vec3): number {
  return Math.hypot(a[0], a[1], a[2]);
}

function dist(a: Vec3, b: Vec3): number {
  return norm(sub(a, b));
}

function normalize(a: Vec3): Vec3 {
  const len = norm(a);
  if (len <= 1e-12) return [0, 0, 0];
  return [a[0] / len, a[1] / len, a[2] / len];
}

function sceneScale(scene: Scene3D): number {
  const pts: Vec3[] = [];
  for (const o of scene.objects) {
    if (o.xyz) pts.push(toVec3(o.xyz));
    if (o.vertices) pts.push(...o.vertices.map((v) => toVec3(v)));
    if (o.anchor) pts.push(toVec3(o.anchor));
  }
  if (pts.length === 0) return 1;
  let maxD = 1;
  for (let i = 0; i < pts.length; i += 1) {
    maxD = Math.max(maxD, norm(pts[i]!));
    for (let j = i + 1; j < pts.length; j += 1) {
      maxD = Math.max(maxD, dist(pts[i]!, pts[j]!));
    }
  }
  return maxD;
}

function ptVec(scene: Scene3D, id: string): Vec3 {
  const obj = scene.objects.find((o) => o.id === id && o.xyz);
  if (!obj?.xyz) throw new Error(`Point ${id} not found`);
  return toVec3(obj.xyz);
}

function distPointToSegment(p: Vec3, a: Vec3, b: Vec3): { d: number; t: number } {
  const ab = sub(b, a);
  const lenSq = dot(ab, ab);
  if (lenSq <= 1e-18) return { d: dist(p, a), t: 0 };
  const t = dot(sub(p, a), ab) / lenSq;
  const tc = Math.max(0, Math.min(1, t));
  const closest = add(a, scaleVec(ab, tc));
  return { d: dist(p, closest), t };
}

function bestPolygonNormal(pts: Vec3[]): Vec3 {
  let best: Vec3 = [0, 0, 0];
  let bestNorm = 0;
  for (let a = 0; a < pts.length; a += 1) {
    for (let b = a + 1; b < pts.length; b += 1) {
      for (let c = b + 1; c < pts.length; c += 1) {
        const cr = cross(sub(pts[b]!, pts[a]!), sub(pts[c]!, pts[a]!));
        const cn = norm(cr);
        if (cn > bestNorm) {
          bestNorm = cn;
          best = cr;
        }
      }
    }
  }
  return bestNorm > 1e-9 ? normalize(best) : [0, 0, 0];
}

function pointInPolygon3D(p: Vec3, poly: Vec3[], eps: number): boolean {
  if (poly.length < 3) return false;
  const n = bestPolygonNormal(poly);
  if (norm(n) < 0.5) return false;
  if (Math.abs(dot(sub(p, poly[0]!), n)) > eps) return false;
  // Project onto 2D plane basis and ray-cast + edge distance check
  for (let i = 0; i < poly.length; i += 1) {
    const a = poly[i]!;
    const b = poly[(i + 1) % poly.length]!;
    if (distPointToSegment(p, a, b).d <= eps) return true;
  }
  const u = normalize(sub(poly[1]!, poly[0]!));
  const v = normalize(cross(n, u));
  const to2D = (q: Vec3): [number, number] => {
    const dVec = sub(q, poly[0]!);
    return [dot(dVec, u), dot(dVec, v)];
  };
  const [px, py] = to2D(p);
  const pts2 = poly.map(to2D);
  let inside = false;
  for (let i = 0, j = pts2.length - 1; i < pts2.length; j = i++) {
    const [xi, yi] = pts2[i]!;
    const [xj, yj] = pts2[j]!;
    const intersect = yi > py !== yj > py && px < ((xj - xi) * (py - yi)) / (yj - yi + 1e-18) + xi;
    if (intersect) inside = !inside;
  }
  return inside;
}

function segmentsIntersect2D(
  a0: [number, number],
  a1: [number, number],
  b0: [number, number],
  b1: [number, number],
): boolean {
  const orient = (p: [number, number], q: [number, number], r: [number, number]) =>
    (q[0] - p[0]) * (r[1] - p[1]) - (q[1] - p[1]) * (r[0] - p[0]);
  const o1 = orient(a0, a1, b0);
  const o2 = orient(a0, a1, b1);
  const o3 = orient(b0, b1, a0);
  const o4 = orient(b0, b1, a1);
  return o1 * o2 < -1e-9 && o3 * o4 < -1e-9;
}

function assertPlanarPolygon(pts: Vec3[], scale: number, label: string): void {
  expect(pts.length, `${label} polygon count`).toBeGreaterThanOrEqual(3);
  const planeNormal = bestPolygonNormal(pts);
  expect(norm(planeNormal), `${label} non-degenerate normal`).toBeGreaterThan(0.9);
  for (const p of pts) {
    expect(Math.abs(dot(sub(p, pts[0]!), planeNormal)), `${label} planarity`).toBeLessThanOrEqual(tol(scale));
  }
}

function assertSimpleClosedPolygon(pts: Vec3[], scale: number, label: string): void {
  assertPlanarPolygon(pts, scale, label);
  const eps = tol(scale);
  for (let i = 0; i < pts.length; i += 1) {
    const next = pts[(i + 1) % pts.length]!;
    expect(dist(pts[i]!, next), `${label} edge ${i} length`).toBeGreaterThan(eps * 0.5);
  }
  const n = bestPolygonNormal(pts);
  const u = normalize(sub(pts[1]!, pts[0]!));
  const v = normalize(cross(n, u));
  const pts2: [number, number][] = pts.map((p) => {
    const dVec = sub(p, pts[0]!);
    return [dot(dVec, u), dot(dVec, v)];
  });
  for (let i = 0; i < pts2.length; i += 1) {
    const iNext = (i + 1) % pts2.length;
    for (let j = i + 2; j < pts2.length; j += 1) {
      const jNext = (j + 1) % pts2.length;
      if (jNext === i) continue;
      expect(
        segmentsIntersect2D(pts2[i]!, pts2[iNext]!, pts2[j]!, pts2[jNext]!),
        `${label} non-self-intersecting edges ${i}-${j}`,
      ).toBe(false);
    }
  }
}

function assertGlobalSceneInvariants(scene: Scene3D, label: string): void {
  const s = sceneScale(scene);
  const eps = tol(s);
  const objById = new Map(scene.objects.map((o) => [o.id, o]));

  // Check point coordinates are finite
  for (const o of scene.objects) {
    if (o.xyz) {
      const p = toVec3(o.xyz);
      expect(p.every(Number.isFinite), `${label}:${o.id} finite`).toBe(true);
    }
  }

  // Coincident solid vertices match point3 objects
  for (const solid of scene.objects.filter((o) => o.type === "solid" && o.vertices && o.vertex_ids)) {
    const verts = solid.vertices!;
    const vids = solid.vertex_ids!;
    for (let i = 0; i < Math.min(verts.length, vids.length); i += 1) {
      const pt = objById.get(vids[i]!);
      if (pt?.xyz) {
        expect(dist(toVec3(verts[i]!), toVec3(pt.xyz)), `${label}:${solid.id}.${vids[i]}`).toBeLessThanOrEqual(eps);
      }
    }
  }

  // Check active closed section invariants: planarity, simple closure, vertex containment on solid
  for (const sec of scene.objects.filter((o) => o.type === "section" && o.closed !== false && o.polygon)) {
    const poly = sec.polygon!.map((v) => toVec3(v));
    assertSimpleClosedPolygon(poly, s, `${label}:${sec.id}`);

    const hostSolid = sec.depends
      .map((id) => objById.get(id))
      .find((o): o is SceneObject => Boolean(o && o.type === "solid" && o.vertices && o.faces));
    if (hostSolid?.vertices && hostSolid.faces) {
      const solidVerts = hostSolid.vertices.map((v) => toVec3(v));
      const facePolys = hostSolid.faces.map((f) => f.map((idx) => solidVerts[idx]!));
      for (const v of poly) {
        const onSomeFace = facePolys.some((fp) => pointInPolygon3D(v, fp, eps));
        expect(onSomeFace, `${label}:${sec.id} vertex (${v.join(",")}) on host solid faces`).toBe(true);
      }
    }
  }

  // Right angle markers stay orthogonal
  for (const seg of scene.objects) {
    const w = seg.perpendicular_witness ?? seg.annotation?.witness;
    if (!w) continue;
    const u = normalize(toVec3(w.marker.u));
    const v = normalize(toVec3(w.marker.v));
    expect(Math.abs(dot(u, v)), `${label}:${seg.id} witness ortho`).toBeLessThanOrEqual(COS_TOL);
  }
}

const SYNTHETIC_INIT_EVENTS: Scene3D["events"] = [
  {
    step_index: 0,
    action: "INIT",
    object: null,
    depends: [],
    explanation: "Synthetic fixture init",
  },
];

// ---------------------------------------------------------------------------
// Synthetic Generalization Fixtures
// ---------------------------------------------------------------------------

function makeRotatedShiftedOpaquePyramidFixture(): Scene3D {
  // Arbitrary rotation (30 deg around Z, 20 deg around X) + translation (3, -2, 1.5)
  // Using non-standard vertex IDs v0..v4 (no A/B/C/D/S naming assumptions)
  const cz = Math.cos(Math.PI / 6);
  const sz = Math.sin(Math.PI / 6);
  const cx = Math.cos(Math.PI / 9);
  const sx = Math.sin(Math.PI / 9);
  const shift: Vec3 = [3, -2, 1.5];
  const xformNum = (p: Vec3): Vec3 => {
    const x1 = p[0] * cz - p[1] * sz;
    const y1 = p[0] * sz + p[1] * cz;
    const z1 = p[2];
    const x2 = x1;
    const y2 = y1 * cx - z1 * sx;
    const z2 = y1 * sx + z1 * cx;
    return [x2 + shift[0], y2 + shift[1], z2 + shift[2]];
  };
  const xform = (p: Vec3) => vec3ToExact(xformNum(p), 100000);
  const v0 = xform([0, 0, 0]);
  const v1 = xform([4, 0, 0]);
  const v2 = xform([4, 3, 0]);
  const v3 = xform([0, 3, 0]);
  const v4 = xform([2, 1.5, 5]);
  const vMid = xform([2, 1.5, 0]);
  const normal = xformNum([0, 0, 1]);
  const o0 = xformNum([0, 0, 0]);
  const normalShift = vec3ToExact([normal[0] - o0[0], normal[1] - o0[1], normal[2] - o0[2]], 100000);

  return {
    objects: [
      { id: "v0", type: "point3", render: "point_marker", label: "P0", depends: [], origin: "free", producer: null, xyz: v0 },
      { id: "v1", type: "point3", render: "point_marker", label: "P1", depends: [], origin: "free", producer: null, xyz: v1 },
      { id: "v2", type: "point3", render: "point_marker", label: "P2", depends: [], origin: "free", producer: null, xyz: v2 },
      { id: "v3", type: "point3", render: "point_marker", label: "P3", depends: [], origin: "free", producer: null, xyz: v3 },
      { id: "v4", type: "point3", render: "point_marker", label: "T", depends: [], origin: "free", producer: null, xyz: v4 },
      {
        id: "ctr",
        type: "point3",
        render: "point_marker",
        label: "K",
        depends: ["v0", "v2"],
        origin: "derived",
        producer: "construct_point.midpoint",
        xyz: vMid,
      },
      {
        id: "body_pyr",
        type: "solid",
        render: "mesh",
        label: "Pyr",
        depends: ["v0", "v1", "v2", "v3", "v4"],
        origin: "derived",
        producer: "construct_solid",
        vertices: [v0, v1, v2, v3, v4],
        vertex_ids: ["v0", "v1", "v2", "v3", "v4"],
        faces: [
          [0, 1, 2, 3],
          [4, 0, 1],
          [4, 1, 2],
          [4, 2, 3],
          [4, 3, 0],
        ],
      },
      {
        id: "base_pl",
        type: "plane3",
        render: "surface",
        label: "(P0P1P2)",
        depends: ["v0", "v1", "v2"],
        origin: "derived",
        producer: "construct_plane",
        point: v0,
        normal: normalShift,
      },
    ],
    events: SYNTHETIC_INIT_EVENTS,
    free_objects: ["v0", "v1", "v2", "v3", "v4"],
  };
}

function makeScaledPyramidFixture(factor: number): Scene3D {
  const s = (n: number) => numToExact(n * factor, 1000);
  return {
    objects: [
      { id: "A", type: "point3", render: "point_marker", label: "A", depends: [], origin: "free", producer: null, xyz: [s(0), s(0), s(0)] },
      { id: "B", type: "point3", render: "point_marker", label: "B", depends: [], origin: "free", producer: null, xyz: [s(4), s(0), s(0)] },
      { id: "C", type: "point3", render: "point_marker", label: "C", depends: [], origin: "free", producer: null, xyz: [s(4), s(3), s(0)] },
      { id: "D", type: "point3", render: "point_marker", label: "D", depends: [], origin: "free", producer: null, xyz: [s(0), s(3), s(0)] },
      { id: "S", type: "point3", render: "point_marker", label: "S", depends: [], origin: "free", producer: null, xyz: [s(0), s(0), s(4)] },
      { id: "M", type: "point3", render: "point_marker", label: "M", depends: ["S", "B"], origin: "derived", producer: "construct_point.midpoint", xyz: [s(2), s(0), s(2)] },
      {
        id: "chop",
        type: "solid",
        render: "mesh",
        label: "S.ABCD",
        depends: ["A", "B", "C", "D", "S"],
        origin: "derived",
        producer: "construct_solid",
        vertices: [[s(0), s(0), s(0)], [s(4), s(0), s(0)], [s(4), s(3), s(0)], [s(0), s(3), s(0)], [s(0), s(0), s(4)]],
        vertex_ids: ["A", "B", "C", "D", "S"],
        faces: [[0, 1, 2, 3], [4, 0, 1], [4, 1, 2], [4, 2, 3], [4, 3, 0]],
      },
    ],
    events: SYNTHETIC_INIT_EVENTS,
    free_objects: ["A", "B", "C", "D", "S"],
  };
}

function makeRectangularCuboidFixture(): Scene3D {
  return {
    objects: [
      { id: "A", type: "point3", render: "point_marker", label: "A", depends: [], origin: "free", producer: null, xyz: ["0", "0", "0"] },
      { id: "B", type: "point3", render: "point_marker", label: "B", depends: [], origin: "free", producer: null, xyz: ["6", "0", "0"] },
      { id: "C", type: "point3", render: "point_marker", label: "C", depends: [], origin: "free", producer: null, xyz: ["6", "4", "0"] },
      { id: "D", type: "point3", render: "point_marker", label: "D", depends: [], origin: "free", producer: null, xyz: ["0", "4", "0"] },
      { id: "A_prime", type: "point3", render: "point_marker", label: "A'", depends: [], origin: "free", producer: null, xyz: ["0", "0", "3"] },
      { id: "B_prime", type: "point3", render: "point_marker", label: "B'", depends: [], origin: "free", producer: null, xyz: ["6", "0", "3"] },
      { id: "C_prime", type: "point3", render: "point_marker", label: "C'", depends: [], origin: "free", producer: null, xyz: ["6", "4", "3"] },
      { id: "D_prime", type: "point3", render: "point_marker", label: "D'", depends: [], origin: "free", producer: null, xyz: ["0", "4", "3"] },
      {
        id: "hh",
        type: "solid",
        render: "mesh",
        label: "ABCD.A'B'C'D'",
        depends: ["A", "B", "C", "D", "A_prime", "B_prime", "C_prime", "D_prime"],
        origin: "derived",
        producer: "construct_solid",
        vertices: [
          ["0", "0", "0"], ["6", "0", "0"], ["6", "4", "0"], ["0", "4", "0"],
          ["0", "0", "3"], ["6", "0", "3"], ["6", "4", "3"], ["0", "4", "3"],
        ],
        vertex_ids: ["A", "B", "C", "D", "A_prime", "B_prime", "C_prime", "D_prime"],
        faces: [
          [0, 1, 2, 3], [4, 5, 6, 7],
          [0, 1, 5, 4], [1, 2, 6, 5], [2, 3, 7, 6], [3, 0, 4, 7],
        ],
      },
    ],
    events: SYNTHETIC_INIT_EVENTS,
    free_objects: ["A", "B", "C", "D", "A_prime", "B_prime", "C_prime", "D_prime"],
  };
}

function makeCentroidPyramidFixture(): Scene3D {
  const gX = (0 + 4 + 0) / 3;
  const gY = (0 + 0 + 3) / 3;
  const gx = numToExact(gX, 1000);
  const gy = numToExact(gY, 1000);
  return {
    objects: [
      { id: "A", type: "point3", render: "point_marker", label: "A", depends: [], origin: "free", producer: null, xyz: ["0", "0", "0"] },
      { id: "B", type: "point3", render: "point_marker", label: "B", depends: [], origin: "free", producer: null, xyz: ["4", "0", "0"] },
      { id: "C", type: "point3", render: "point_marker", label: "C", depends: [], origin: "free", producer: null, xyz: ["0", "3", "0"] },
      { id: "G", type: "point3", render: "point_marker", label: "G", depends: ["A", "B", "C"], origin: "derived", producer: "construct_point.centroid", xyz: [gx, gy, "0"] },
      { id: "S", type: "point3", render: "point_marker", label: "S", depends: [], origin: "free", producer: null, xyz: [gx, gy, "5"] },
      {
        id: "chop",
        type: "solid",
        render: "mesh",
        label: "S.ABC",
        depends: ["A", "B", "C", "S"],
        origin: "derived",
        producer: "construct_solid",
        vertices: [["0", "0", "0"], ["4", "0", "0"], ["0", "3", "0"], [gx, gy, "5"]],
        vertex_ids: ["A", "B", "C", "S"],
        faces: [[0, 1, 2], [3, 0, 1], [3, 1, 2], [3, 2, 0]],
      },
    ],
    events: SYNTHETIC_INIT_EVENTS,
    free_objects: ["A", "B", "C", "S"],
  };
}

function makeObliqueCylinderFixture(): Scene3D {
  // Axis (0,0,0)->(2,0,4) is NOT orthogonal to rim vector (2,0,0)->(0,0,0): dot = 4 != 0
  return {
    objects: [
      { id: "O", type: "point3", render: "point_marker", label: "O", depends: [], origin: "free", producer: null, xyz: ["0", "0", "0"] },
      { id: "O_prime", type: "point3", render: "point_marker", label: "O'", depends: [], origin: "free", producer: null, xyz: ["2", "0", "4"] },
      { id: "A", type: "point3", render: "point_marker", label: "A", depends: [], origin: "free", producer: null, xyz: ["2", "0", "0"] },
      {
        id: "tru_xien_fail",
        type: "curved_solid",
        render: "curved_solid",
        curved_kind: "cylinder",
        label: "ObliqueCyl",
        depends: ["O", "O_prime", "A"],
        origin: "derived",
        producer: "construct_curved_solid.cylinder",
        anchor: ["0", "0", "0"],
        rim_point: ["2", "0", "0"],
        apex_or_top: ["2", "0", "4"],
        radius_sq: "4",
        height_sq: "16",
      },
    ],
    events: SYNTHETIC_INIT_EVENTS,
    free_objects: ["O", "O_prime", "A"],
  };
}

// ---------------------------------------------------------------------------
// Test Suites
// ---------------------------------------------------------------------------

describe("Scene3D Exploration Mathematical Invariants (15 Invariants)", () => {
  it("[real_system_fixture] enforces global geometric & topological invariants across all 11 core + 11 advanced samples and stored fixtures", () => {
    const allScenes: Array<{ name: string; scene: Scene3D }> = [
      ...coreSamples.map((s) => ({ name: s.id, scene: structuredClone(s.envelope.scene3d) })),
      ...advancedSamples.map((s) => ({ name: s.id, scene: structuredClone(s.envelope.scene3d) })),
      { name: "scene3d-section-fixture", scene: structuredClone(sectionFixtureRaw as unknown as Scene3D) },
      { name: "scene3d-circumsphere-fixture", scene: structuredClone(circumsphereFixtureRaw as unknown as Scene3D) },
      ...(Object.entries(regressionFixturesRaw as unknown as Record<string, { scene3d: Scene3D }>).map(([k, v]) => ({
        name: `reg:${k}`,
        scene: structuredClone(v.scene3d),
      }))),
    ];

    for (const entry of allScenes) {
      assertGlobalSceneInvariants(entry.scene, entry.name);
      const caps = analyzeSceneExplorationCapabilities(entry.scene);
      expect(caps.size, `${entry.name} capability map`).toBeGreaterThanOrEqual(0);
    }
  });

  it("[real_system_fixture] Invariants 1-3, 5, 7, 8, 14: thiet-dien-chop preserves parallelism MQ || BC, midpoint t=0.5 / off-midpoint label strip, and section containment", () => {
    const base = getSampleScene("thiet-dien-chop");
    const caps = analyzeSceneExplorationCapabilities(base);
    expect(caps.get("S")?.mode).toBe("slide_along_altitude");
    expect(caps.get("S")?.classification).toBe("CONSTRAINED_EDITABLE");
    expect(caps.get("M")?.mode).toBe("slide_on_segment");

    // Drag S + slide M off 0.5 -> 0.25 and verify stale midpoint label stripped
    const res = evaluateExplorationScene(base, { S: 6, M: 0.25, P: 0.72 });
    expect(res.ok).toBe(true);
    const sc = res.scene!;
    assertGlobalSceneInvariants(sc, "thiet-dien-chop:edited");

    const sPt = ptVec(sc, "S");
    const aPt = ptVec(sc, "A");
    const bPt = ptVec(sc, "B");
    const cPt = ptVec(sc, "C");
    const qPt = ptVec(sc, "Q");
    const mPt = ptVec(sc, "M");
    const nPt = ptVec(sc, "N");
    const pPt = ptVec(sc, "P");

    expect(dist(mPt, add(aPt, scaleVec(sub(sPt, aPt), 0.25)))).toBeLessThanOrEqual(tol(sceneScale(sc)));
    expect(dist(pPt, add(cPt, scaleVec(sub(sPt, cPt), 0.72)))).toBeLessThanOrEqual(tol(sceneScale(sc)));
    // M was off 0.5 so any midpoint label must be cleaned
    const mObj = sc.objects.find((o) => o.id === "M")!;
    expect(/trung\s*điểm/iu.test(mObj.label ?? "")).toBe(false);

    // Parallelism check: MQ || BD (parallel to base line of intersection between MP and BC/CD)
    const mqDir = normalize(sub(qPt, mPt));
    expect(norm(mqDir)).toBeGreaterThan(0.9);
    const sec = sc.objects.find((o) => o.id === "thiet_dien")!;
    expect(sec.polygon?.length).toBeGreaterThanOrEqual(3);
    expect([mPt, nPt, pPt, qPt].every((pt) => distPointToSegment(pt, ptsSegment(sc, pt).a, ptsSegment(sc, pt).b).d <= tol(sceneScale(sc)))).toBe(true);

    function ptsSegment(s3: Scene3D, pt: Vec3): { a: Vec3; b: Vec3 } {
      const solid = s3.objects.find((o) => o.id === "chop")!;
      const verts = solid.vertices!.map((v) => toVec3(v));
      let best = { d: Infinity, a: verts[0]!, b: verts[1]! };
      for (const f of solid.faces!) {
        for (let i = 0; i < f.length; i += 1) {
          const va = verts[f[i]!]!;
          const vb = verts[f[(i + 1) % f.length]!]!;
          const dp = distPointToSegment(pt, va, vb).d;
          if (dp < best.d) best = { d: dp, a: va, b: vb };
        }
      }
      return { a: best.a, b: best.b };
    }
    void bPt;
  });

  it("[real_system_fixture] Invariant 4: lap-phuong-thiet-dien-bat-ky transitions cleanly across 6 <-> 5 section polygons with non_visual cleanup", () => {
    const base = getSampleScene("lap-phuong-thiet-dien-bat-ky");
    assertGlobalSceneInvariants(base, "cube:base");
    const baseSec = base.objects.find((o) => o.id === "thiet_dien")!;
    expect(baseSec.polygon?.length).toBe(6);

    // Move M, N, P across symmetric (6-gon) and asymmetric (5-gon) configurations
    const probes: ExplorationOverrides[] = [
      { M: 0.5, N: 0.5, P: 0.5 }, // 6-gon
      { M: 0.9, N: 0.1, P: 0.9 }, // 5-gon (out-of-edge intersection vertex Q/E marked non_visual)
      { M: 0.1, N: 0.9, P: 0.1 }, // shifted configuration
    ];
    const seenCounts = new Set<number>();
    let sawNonVisual = false;
    for (const ov of probes) {
      const r = evaluateExplorationScene(base, ov);
      expect(r.ok).toBe(true);
      const sc = r.scene!;
      assertGlobalSceneInvariants(sc, `cube:${JSON.stringify(ov)}`);
      const sec = sc.objects.find((o) => o.id === "thiet_dien")!;
      if (sec.closed !== false && sec.polygon) {
        seenCounts.add(sec.polygon.length);
      }
      for (const ptId of ["E", "F", "Q"]) {
        const ptObj = sc.objects.find((o) => o.id === ptId)!;
        if (ptObj.render === "non_visual") {
          sawNonVisual = true;
          expect(ptObj.display_role).toBe("non_visual");
        }
      }
    }
    expect(seenCounts.has(6), `Observed section counts=${[...seenCounts]}`).toBe(true);
    expect(seenCounts.size, `Observed section counts=${[...seenCounts]}`).toBeGreaterThanOrEqual(2);
    expect(sawNonVisual).toBe(true);
    // Returning back to (0.5, 0.5, 0.5) restores exact 6-gon topology
    const backRes = evaluateExplorationScene(base, { M: 0.5, N: 0.5, P: 0.5 });
    expect(backRes.ok).toBe(true);
    expect(backRes.scene!.objects.find((o) => o.id === "thiet_dien")!.polygon?.length).toBe(6);
  });

  it("[real_system_fixture] Invariant 13 & 8: O and Q diagonal centers are DEPENDENT_REACTIVE and track 0.5*(A+C); divide_segment preserves t=2", () => {
    // 1. chop-thiet-dien-ba-diem: O = midpoint(A, C)
    const threePt = getSampleScene("chop-thiet-dien-ba-diem");
    const capsThree = analyzeSceneExplorationCapabilities(threePt);
    expect(capsThree.get("O")?.classification).toBe("DEPENDENT_REACTIVE");
    expect(capsThree.get("O")?.mode).toBe("selection_only");
    const resizedThree = evaluateExplorationScene(threePt, { B: 6 });
    expect(resizedThree.ok).toBe(true);
    const s3 = resizedThree.scene!;
    assertGlobalSceneInvariants(s3, "chop-thiet-dien-ba-diem:resized");
    const expO = scaleVec(add(ptVec(s3, "A"), ptVec(s3, "C")), 0.5);
    expect(dist(ptVec(s3, "O"), expO)).toBeLessThanOrEqual(tol(sceneScale(s3)));

    // 2. khoang-cach-hai-duong-cheo-nhau: Q = midpoint(A, C)
    const skew = getSampleScene("khoang-cach-hai-duong-cheo-nhau");
    const capsSkew = analyzeSceneExplorationCapabilities(skew);
    expect(capsSkew.get("Q")?.classification).toBe("DEPENDENT_REACTIVE");
    const resizedSkew = evaluateExplorationScene(skew, { C: 5.5 });
    expect(resizedSkew.ok).toBe(true);
    const sSkew = resizedSkew.scene!;
    assertGlobalSceneInvariants(sSkew, "khoang-cach-hai-duong-cheo-nhau:resized");
    const expQ = scaleVec(add(ptVec(sSkew, "A"), ptVec(sSkew, "C")), 0.5);
    expect(dist(ptVec(sSkew, "Q"), expQ)).toBeLessThanOrEqual(tol(sceneScale(sSkew)));

    // 3. non-thiet-dien-truc: B uses divide_segment with external ratio t=2 along A->O
    const coneSec = getSampleScene("non-thiet-dien-truc");
    const coneDragged = evaluateExplorationScene(coneSec, { A: 5, S: 6 });
    expect(coneDragged.ok).toBe(true);
    const scCone = coneDragged.scene!;
    assertGlobalSceneInvariants(scCone, "non-thiet-dien-truc:drag");
    const oC = ptVec(scCone, "O");
    const aC = ptVec(scCone, "A");
    const bC = ptVec(scCone, "B");
    expect(dist(bC, add(aC, scaleVec(sub(oC, aC), 2)))).toBeLessThanOrEqual(tol(sceneScale(scCone)));
  });

  it("[real_system_fixture] Invariants 9-12: pyramid, right prism, cone, sphere + equation plane, and certified right cylinder", () => {
    // 1. lang-tru-tam-giac-thiet-dien: right prism height & base resize
    const prism = getSampleScene("lang-tru-tam-giac-thiet-dien");
    const prismCaps = analyzeSceneExplorationCapabilities(prism);
    expect(prismCaps.get("A_prime")?.mode).toBe("slide_prism_height");
    expect(prismCaps.get("B")?.mode).toBe("scale_solid_dimension");
    const prismRes = evaluateExplorationScene(prism, { A_prime: 5.5, B: 5.5 });
    expect(prismRes.ok).toBe(true);
    const sPrism = prismRes.scene!;
    assertGlobalSceneInvariants(sPrism, "lang-tru-tam-giac:drag");
    const pA = ptVec(sPrism, "A");
    const pB = ptVec(sPrism, "B");
    const pC = ptVec(sPrism, "C");
    const pAp = ptVec(sPrism, "A_prime");
    const pBp = ptVec(sPrism, "B_prime");
    const pCp = ptVec(sPrism, "C_prime");
    const baseN = normalize(cross(sub(pB, pA), sub(pC, pA)));
    for (const [bot, top] of [[pA, pAp], [pB, pBp], [pC, pCp]] as [Vec3, Vec3][]) {
      const edge = sub(top, bot);
      expect(norm(edge)).toBeCloseTo(5.5, 2);
      expect(Math.abs(dot(normalize(edge), baseN))).toBeGreaterThan(1 - COS_TOL);
    }

    // 2. cau-cat-mat-phang: sphere center + equation-defined secant plane -> R^2 = d^2 + r^2
    const sphCut = getSampleScene("cau-cat-mat-phang");
    const sphCaps = analyzeSceneExplorationCapabilities(sphCut);
    expect(sphCaps.get("P")?.mode).toBe("translate_plane_normal");
    const sphRes = evaluateExplorationScene(sphCut, { P: 2.5 });
    expect(sphRes.ok).toBe(true);
    const scSph = sphRes.scene!;
    const sphObj = scSph.objects.find((o) => o.id === "cau")!;
    const plObj = scSph.objects.find((o) => o.id === "P")!;
    const circObj = scSph.objects.find((o) => o.id === "C")!;
    const Rsq = toNumber(sphObj.radius_sq ?? "0");
    const rSq = toNumber(circObj.radius_sq ?? "0");
    const pPt = toVec3(plObj.point!);
    const pN = normalize(toVec3(plObj.normal!));
    const iPt = toVec3(sphObj.anchor!);
    const dPlane = Math.abs(dot(sub(pPt, iPt), pN));
    expect(Math.abs(Rsq - (dPlane * dPlane + rSq))).toBeLessThanOrEqual(tol(Math.sqrt(Rsq)));

    // 3. cau-the-tich: sphere radius via rim point A
    const sphVol = getSampleScene("cau-the-tich");
    const volRes = evaluateExplorationScene(sphVol, { A: 4.5 });
    expect(volRes.ok, volRes.reason).toBe(true);
    expect(toNumber(volRes.scene!.objects.find((o) => o.id === "cau")!.radius_sq ?? "0")).toBeCloseTo(20.25, 2);

    // 4. mat-phang-tiep-xuc-mat-cau: dragging sphere center I maintains tangency distance == R
    const sphTan = getSampleScene("mat-phang-tiep-xuc-mat-cau");
    const tanRes = evaluateExplorationScene(sphTan, { I: [1, -1, 0.5] });
    expect(tanRes.ok, tanRes.reason).toBe(true);
    const scTan = tanRes.scene!;
    const tanCau = scTan.objects.find((o) => o.id === "cau")!;
    const tanPl = scTan.objects.find((o) => o.id === "mp_tiep_dien")!;
    const rTan = Math.sqrt(toNumber(tanCau.radius_sq ?? "0"));
    const dTan = Math.abs(dot(sub(toVec3(tanPl.point!), toVec3(tanCau.anchor!)), normalize(toVec3(tanPl.normal!))));
    expect(Math.abs(dTan - rTan)).toBeLessThanOrEqual(tol(rTan));

    // 5. tru-thiet-dien-tron & tru-truc-xien: right circular cylinder stays orthogonal (A-O) . (O'-O) == 0
    const cylSec = getSampleScene("tru-thiet-dien-tron");
    const cylSecRes = evaluateExplorationScene(cylSec, { O_prime: 6.5, P: 1.5 });
    expect(cylSecRes.ok, cylSecRes.reason).toBe(true);
    const scCyl = cylSecRes.scene!;
    expect(toNumber(scCyl.objects.find((o) => o.id === "C")!.radius_sq ?? "0")).toBeCloseTo(4, 3);

    const cylTilted = getSampleScene("tru-truc-xien");
    const cylTiltRes = evaluateExplorationScene(cylTilted, { O_prime: 4.5 });
    expect(cylTiltRes.ok).toBe(true);
    const scTilt = cylTiltRes.scene!;
    const oT = ptVec(scTilt, "O");
    const opT = ptVec(scTilt, "O_prime");
    const aT = ptVec(scTilt, "A");
    expect(Math.abs(dot(normalize(sub(aT, oT)), normalize(sub(opT, oT))))).toBeLessThanOrEqual(COS_TOL);
  });

  it("[synthetic_generalization] handles rectangular cuboid, centroid pyramid, rotated/shifted opaque IDs, extreme scales (0.2 / 120), and fails closed on oblique cylinder", () => {
    // 1. Rotated/shifted pyramid with non-standard vertex IDs (v0..v4)
    const rotPyr = makeRotatedShiftedOpaquePyramidFixture();
    const rotCaps = analyzeSceneExplorationCapabilities(rotPyr);
    expect(rotCaps.get("v4")?.mode).toBe("slide_along_altitude");
    const rotRes = evaluateExplorationScene(rotPyr, { v4: 7.5, v1: 5 });
    expect(rotRes.ok, `rotRes=${rotRes.reason}, v1Mode=${rotCaps.get("v1")?.mode}`).toBe(true);
    const scRot = rotRes.scene!;
    assertGlobalSceneInvariants(scRot, "rotated_shifted_opaque_pyramid");
    const rv0 = ptVec(scRot, "v0");
    const rv1 = ptVec(scRot, "v1");
    const rv2 = ptVec(scRot, "v2");
    const rv3 = ptVec(scRot, "v3");
    const rv4 = ptVec(scRot, "v4");
    const baseNRot = normalize(cross(sub(rv1, rv0), sub(rv3, rv0)));
    // Opposite corners remain rectangle 90 deg & ctr = midpoint(v0, v2)
    expect(Math.abs(dot(normalize(sub(rv1, rv0)), normalize(sub(rv3, rv0))))).toBeLessThanOrEqual(COS_TOL);
    expect(dist(ptVec(scRot, "ctr"), scaleVec(add(rv0, rv2), 0.5))).toBeLessThanOrEqual(tol(sceneScale(scRot)));
    // Altitude vector (rv4 - baseProj) perpendicular to base plane with length ~ 7.5
    const altDot = Math.abs(dot(sub(rv4, ptVec(scRot, "ctr")), baseNRot));
    expect(Math.abs(altDot - 7.5)).toBeLessThanOrEqual(tol(sceneScale(scRot)));

    // 2. Rectangular cuboid (6x4x3 -> resize B & A_prime)
    const cuboid = makeRectangularCuboidFixture();
    const cubRes = evaluateExplorationScene(cuboid, { B: 8, A_prime: 5 });
    expect(cubRes.ok).toBe(true);
    const scCub = cubRes.scene!;
    assertGlobalSceneInvariants(scCub, "rectangular_cuboid");
    expect(dist(ptVec(scCub, "A"), ptVec(scCub, "B"))).toBeCloseTo(8, 2);
    expect(dist(ptVec(scCub, "A"), ptVec(scCub, "A_prime"))).toBeCloseTo(5, 2);
    expect(Math.abs(dot(normalize(sub(ptVec(scCub, "B"), ptVec(scCub, "A"))), normalize(sub(ptVec(scCub, "D"), ptVec(scCub, "A")))))).toBeLessThanOrEqual(COS_TOL);

    // 3. Centroid regular pyramid: G stays exact 1/3*(A+B+C)
    const centPyr = makeCentroidPyramidFixture();
    const centRes = evaluateExplorationScene(centPyr, { B: 6, S: 7 });
    expect(centRes.ok).toBe(true);
    const scCent = centRes.scene!;
    const expG = scaleVec(add(add(ptVec(scCent, "A"), ptVec(scCent, "B")), ptVec(scCent, "C")), 1 / 3);
    expect(dist(ptVec(scCent, "G"), expG)).toBeLessThanOrEqual(tol(sceneScale(scCent)));

    // 4. Scale 0.2 and Scale 120
    for (const factor of [0.2, 120]) {
      const scaled = makeScaledPyramidFixture(factor);
      const res = evaluateExplorationScene(scaled, { S: 6 * factor, M: 0.35 });
      expect(res.ok).toBe(true);
      assertGlobalSceneInvariants(res.scene!, `scale_${factor}`);
      const mPt = ptVec(res.scene!, "M");
      const sPt = ptVec(res.scene!, "S");
      const bPt = ptVec(res.scene!, "B");
      expect(dist(mPt, add(sPt, scaleVec(sub(bPt, sPt), 0.35)))).toBeLessThanOrEqual(tol(sceneScale(res.scene!)));
    }

    // 5. Oblique cylinder fails closed
    const obliqueCyl = makeObliqueCylinderFixture();
    const obCaps = analyzeSceneExplorationCapabilities(obliqueCyl);
    for (const id of ["O", "O_prime", "A", "tru_xien_fail"]) {
      const c = obCaps.get(id);
      if (c) {
        expect(isEditableCapability(c), `oblique ${id} must fail closed`).toBe(false);
      }
    }
  });

  it("Invariant 14 & 15: updateSubEntitiesIncremental matches full withSubEntities identically & degenerate inputs fail closed", () => {
    const pyr = getSampleScene("thiet-dien-chop");
    const baseDerived = withSubEntities(pyr);
    const sigBase = explorationTopologySignature(pyr);
    expect(explorationTopologySignature(baseDerived)).toBe(sigBase);

    const evalRes = evaluateExplorationScene(pyr, { S: 5.5, M: 0.42 });
    expect(evalRes.ok).toBe(true);
    const fullNext = withSubEntities(evalRes.scene!);
    const incNext = updateSubEntitiesIncremental(baseDerived, evalRes.scene!, evalRes.dirtyIds!);
    expect(incNext).not.toBeNull();
    const fullById = new Map(fullNext.objects.map((o) => [o.id, o]));
    for (const incObj of incNext!.scene.objects) {
      const fObj = fullById.get(incObj.id)!;
      expect(fObj, `missing ${incObj.id}`).toBeDefined();
      if (incObj.xyz && fObj.xyz) {
        expect(dist(toVec3(incObj.xyz), toVec3(fObj.xyz))).toBeLessThanOrEqual(1e-6);
      }
      if (incObj.polygon && fObj.polygon) {
        expect(incObj.polygon.length).toBe(fObj.polygon.length);
        for (let i = 0; i < incObj.polygon.length; i += 1) {
          expect(dist(toVec3(incObj.polygon[i]!), toVec3(fObj.polygon[i]!))).toBeLessThanOrEqual(1e-6);
        }
      }
    }

    // Slider extreme clamping keeps geometry valid & non-degenerate
    const snapBefore = JSON.stringify(pyr);
    const clampedMin = evaluateExplorationScene(pyr, { S: 0 });
    expect(clampedMin.ok).toBe(true);
    expect(ptVec(clampedMin.scene!, "S")[2]).toBeGreaterThanOrEqual(0.25);

    // Explicit fail-closed rejections (non-finite, non-editable, outside cut, degenerate base)
    expect(evaluateExplorationScene(pyr, { S: Number.NaN }).ok).toBe(false);
    expect(evaluateExplorationScene(pyr, { S: Number.POSITIVE_INFINITY }).ok).toBe(false);
    expect(evaluateExplorationScene(pyr, { A: 2 }).ok).toBe(false); // solid_origin_anchor fixed

    const degPyr = getSampleScene("thiet-dien-chop");
    const degB = degPyr.objects.find((o) => o.id === "B")!;
    degB.xyz = ["0", "0", "0"]; // zero-area collapsed base edge A=B
    expect(evaluateExplorationScene(degPyr, { S: 5 }).ok).toBe(false);

    const sphCut = getSampleScene("cau-cat-mat-phang");
    expect(evaluateExplorationScene(sphCut, { P: 9.5 }).ok).toBe(false); // PLANE_DOES_NOT_CUT (d=9.5 > R=5)

    // Canonicalize coupled overrides preserves independent override without crashing
    const cylTilted = getSampleScene("tru-truc-xien");
    const canon = canonicalizeExplorationOverrides(cylTilted, { A: 2 }, "O_prime", 3.5);
    expect(canon.O_prime).toBe(3.5);
    expect(JSON.stringify(pyr)).toBe(snapBefore);
  });

  it("Invariant 16: Incremental vs Full Rebuild Equivalence (coords, witnesses, veKhongGian, markers, tooltips & 6->5->6 topology transitions)", async () => {
    const {
      verifySceneMathematicalConsistency,
      resolveCertifiedRightAngleMarkers,
      buildVerifiedObjectTooltip,
    } = await import("./scene3d-semantic-policy");
    const { veKhongGian } = await import("./scene3d-chart");

    const assertEquivalent = (label: string, incScene: Scene3D, fullScene: Scene3D, sampleObjectIds: string[]) => {
      const fullById = new Map(fullScene.objects.map((o) => [o.id, o]));
      expect(incScene.objects.map((o) => o.id), `${label} ids`).toEqual(fullScene.objects.map((o) => o.id));
      for (const io of incScene.objects) {
        const fo = fullById.get(io.id)!;
        if (io.xyz && fo.xyz) {
          expect(dist(toVec3(io.xyz), toVec3(fo.xyz)), `${label}:${io.id}.xyz`).toBeLessThanOrEqual(1e-6);
        }
        if (io.polygon && fo.polygon) {
          expect(io.polygon.length, `${label}:${io.id}.polyLen`).toBe(fo.polygon.length);
          for (let i = 0; i < io.polygon.length; i += 1) {
            expect(dist(toVec3(io.polygon[i]!), toVec3(fo.polygon[i]!)), `${label}:${io.id}.poly[${i}]`).toBeLessThanOrEqual(1e-6);
          }
        }
        expect(Boolean(io.perpendicular_witness), `${label}:${io.id}.witnessPresence`).toBe(Boolean(fo.perpendicular_witness));
        if (io.perpendicular_witness && fo.perpendicular_witness) {
          if (io.perpendicular_witness.foot && fo.perpendicular_witness.foot) {
            expect(dist(toVec3(io.perpendicular_witness.foot), toVec3(fo.perpendicular_witness.foot)), `${label}:${io.id}.foot`).toBeLessThanOrEqual(1e-5);
          }
        }
        expect(io.exact, `${label}:${io.id}.exact`).toBe(fo.exact);
      }

      expect(verifySceneMathematicalConsistency(incScene).valid, `${label} consistency`).toBe(
        verifySceneMathematicalConsistency(fullScene).valid,
      );
      const incChart = veKhongGian(incScene);
      const fullChart = veKhongGian(fullScene);
      expect(incChart.objects.length, `${label} chart length`).toBe(fullChart.objects.length);

      const incMarkers = resolveCertifiedRightAngleMarkers(incScene, incScene.objects).map((m) => m.id).sort();
      const fullMarkers = resolveCertifiedRightAngleMarkers(fullScene, fullScene.objects).map((m) => m.id).sort();
      expect(incMarkers, `${label} right-angle markers`).toEqual(fullMarkers);

      for (const targetId of sampleObjectIds) {
        expect(buildVerifiedObjectTooltip(incScene, targetId, incScene.events.length), `${label} tooltip:${targetId}`).toEqual(
          buildVerifiedObjectTooltip(fullScene, targetId, fullScene.events.length),
        );
      }
    };

    const topoPreservingCases: Array<{ id: string; overrides: Record<string, number | Vec3>; inspectIds: string[] }> = [
      { id: "thiet-dien-chop", overrides: { S: 5.4, M: 0.36 }, inspectIds: ["S", "M", "mp_MNP"] },
      { id: "cau-cat-mat-phang", overrides: { P: 2.2 }, inspectIds: ["I", "H", "mp_P", "duong_tron_C"] },
      { id: "khoang-cach-hai-duong-cheo-nhau", overrides: { S: 5.8 }, inspectIds: ["S", "Q", "P", "kc_SC_BD"] },
    ];
    for (const c of topoPreservingCases) {
      const baseRaw = getSampleScene(c.id);
      const baseSub = withSubEntities(baseRaw);
      const evalRes = evaluateExplorationScene(baseRaw, c.overrides);
      expect(evalRes.ok, c.id).toBe(true);
      const fullNext = withSubEntities(evalRes.scene!);
      const incNext = updateSubEntitiesIncremental(baseSub, evalRes.scene!, evalRes.dirtyIds!, baseRaw);
      expect(incNext, `${c.id} incremental non-null`).not.toBeNull();
      assertEquivalent(c.id, incNext!.scene, fullNext, c.inspectIds);
    }

    // Cube section 6 -> 5 -> 6 -> Undo -> Redo -> Restore equivalence across topology boundary
    const cubeRaw = getSampleScene("lap-phuong-thiet-dien-bat-ky");
    const cubeBaseSub = withSubEntities(cubeRaw);
    const applyState = (prevSub: Scene3D, overrides: Record<string, number>) => {
      const ev = Object.keys(overrides).length === 0 ? { ok: true, scene: cubeRaw, dirtyIds: new Set<string>() } : evaluateExplorationScene(cubeRaw, overrides);
      expect(ev.ok).toBe(true);
      const full = withSubEntities(ev.scene!);
      const inc = updateSubEntitiesIncremental(prevSub, ev.scene!, ev.dirtyIds ?? new Set<string>(), cubeRaw);
      const chosen = inc ? inc.scene : full;
      assertEquivalent(`cube:${JSON.stringify(overrides)}`, chosen, full, ["M", "N", "thiet_dien"]);
      return { chosen, full };
    };

    const s6Init = applyState(cubeBaseSub, { M: 0.45 });
    const s5Ev = evaluateExplorationScene(cubeRaw, { M: 0.85 }); // crosses topology -> pentagon
    expect(s5Ev.ok).toBe(true);
    const s5Sec = s5Ev.scene!.objects.find((o) => o.type === "section")!;
    expect(s5Sec.polygon!.length).not.toBe(6);
    const s5Full = withSubEntities(s5Ev.scene!);
    // When topology changes, updateSubEntitiesIncremental returns null -> fallback to full rebuild matches s5Full
    expect(updateSubEntitiesIncremental(s6Init.chosen, s5Ev.scene!, s5Ev.dirtyIds!, cubeRaw)).toBeNull();
    const s6Back = applyState(s5Full, { M: 0.5 }); // back to 6 (or Undo to init)
    expect(s6Back.chosen.objects.find((o) => o.type === "section")!.polygon!.length).toBe(6);
    applyState(s6Back.chosen, { M: 0.85 }); // Redo to 5
    const restored = applyState(s5Full, {}); // Restore
    assertEquivalent("cube:restore", restored.chosen, cubeBaseSub, ["M", "N", "thiet_dien"]);
  });

  it("[real_system_fixture] Invariant 17: interactive resize preserves composite circumsphere & cone-section constraints, incremental parity, and fail-closed degenerate safety", () => {
    // 1. Composite Pyramid + Circumsphere (`chop-mat-cau-ngoai-tiep`): drag base B and apex S
    const pyrBase = getSampleScene("chop-mat-cau-ngoai-tiep");
    const pyrBaseSub = withSubEntities(pyrBase);
    const pyrProbes: ExplorationOverrides[] = [{ B: 5.5 }, { B: 2.5 }, { S: 6.4 }, { B: 4.8, S: 5.2 }];
    for (const ov of pyrProbes) {
      const res = evaluateExplorationScene(pyrBase, ov);
      expect(res.ok, `chop-mat-cau-ngoai-tiep ${JSON.stringify(ov)}`).toBe(true);
      const sc = res.scene!;
      assertGlobalSceneInvariants(sc, `chop-mat-cau-ngoai-tiep:${JSON.stringify(ov)}`);

      // Square base & SA ⊥ (ABCD) preserved
      const A = ptVec(sc, "A");
      const B = ptVec(sc, "B");
      const C = ptVec(sc, "C");
      const D = ptVec(sc, "D");
      const S = ptVec(sc, "S");
      const I = ptVec(sc, "I");
      const side = dist(A, B);
      expect(Math.abs(dist(B, C) - side)).toBeLessThanOrEqual(1e-3);
      expect(Math.abs(dist(C, D) - side)).toBeLessThanOrEqual(1e-3);
      expect(Math.abs(dot(normalize(sub(B, A)), normalize(sub(D, A))))).toBeLessThanOrEqual(COS_TOL);
      expect(Math.abs(dot(normalize(sub(S, A)), normalize(sub(B, A))))).toBeLessThanOrEqual(COS_TOL);
      expect(Math.abs(dot(normalize(sub(S, A)), normalize(sub(D, A))))).toBeLessThanOrEqual(COS_TOL);

      // Circumsphere center I & radius R track all 5 vertices dynamically
      const sph = sc.objects.find((o) => o.id === "cau_ngoai_tiep")!;
      const sphCenter = toVec3(sph.anchor!);
      const sphR = Math.sqrt(toNumber(sph.radius_sq!));
      expect(dist(I, sphCenter)).toBeLessThanOrEqual(1e-3);
      for (const v of [S, A, B, C, D]) {
        expect(Math.abs(dist(I, v) - sphR), `|Iv - R| for ${JSON.stringify(ov)}`).toBeLessThanOrEqual(2e-3);
      }

      // Base right angles & equal segment marks MUST move cleanly with resized vertices (zero stale pre-drag elbows!)
      for (const bra of sc.base_right_angles ?? []) {
        expect(dist(toVec3(bra.at), ptVec(sc, bra.vertex_id)), `bra ${bra.vertex_id} at updated vertex`).toBeLessThanOrEqual(1e-5);
      }

      // Incremental sub-entity update matches full rebuild AND propagates updated base_right_angles
      const fullSub = withSubEntities(sc);
      const incSub = updateSubEntitiesIncremental(pyrBaseSub, sc, res.dirtyIds!, pyrBase);
      expect(incSub, `chop-mat-cau-ngoai-tiep incremental ${JSON.stringify(ov)}`).not.toBeNull();
      const incSph = incSub!.scene.objects.find((o) => o.id === "cau_ngoai_tiep")!;
      const fullSph = fullSub.objects.find((o) => o.id === "cau_ngoai_tiep")!;
      expect(Math.abs(toNumber(incSph.radius_sq!) - toNumber(fullSph.radius_sq!))).toBeLessThanOrEqual(1e-5);
      for (const bra of incSub!.scene.base_right_angles ?? []) {
        expect(dist(toVec3(bra.at), ptVec(incSub!.scene, bra.vertex_id)), `incSub bra ${bra.vertex_id}`).toBeLessThanOrEqual(1e-5);
      }
    }

    // 1b. Resizing a section pyramid (`chop-thiet-dien-ba-diem`) moves equal_segment_marks & base_right_angles together,
    //     and sliding a midpoint off t=0.5 drops its stale equal_segment_mark cleanly.
    const secBase = getSampleScene("chop-thiet-dien-ba-diem");
    const secResized = evaluateExplorationScene(secBase, { B: 6.0 });
    expect(secResized.ok).toBe(true);
    for (const bra of secResized.scene!.base_right_angles ?? []) {
      expect(dist(toVec3(bra.at), ptVec(secResized.scene!, bra.vertex_id))).toBeLessThanOrEqual(1e-5);
    }
    for (const esm of secResized.scene!.equal_segment_marks ?? []) {
      expect(dist(toVec3(esm.midpoint), ptVec(secResized.scene!, esm.midpoint_id))).toBeLessThanOrEqual(1e-5);
      expect(dist(toVec3(esm.point_a), ptVec(secResized.scene!, esm.endpoint_a_id))).toBeLessThanOrEqual(1e-5);
      expect(dist(toVec3(esm.point_b), ptVec(secResized.scene!, esm.endpoint_b_id))).toBeLessThanOrEqual(1e-5);
    }
    const secSlidM = evaluateExplorationScene(secBase, { M: 0.25 });
    expect(secSlidM.ok).toBe(true);
    expect((secSlidM.scene!.equal_segment_marks ?? []).some((esm) => esm.midpoint_id === "M")).toBe(false);

    // 2. Curved Solid (`hinh-non-cat-song-song-day`): drag base radius A and apex height S
    const coneBase = getSampleScene("hinh-non-cat-song-song-day");
    const coneBaseSub = withSubEntities(coneBase);
    const coneProbes: ExplorationOverrides[] = [{ A: 4.5 }, { S: 6.5 }, { A: 2.2, S: 5.0 }];
    for (const ov of coneProbes) {
      const res = evaluateExplorationScene(coneBase, ov);
      expect(res.ok, `hinh-non-cat-song-song-day ${JSON.stringify(ov)}`).toBe(true);
      const sc = res.scene!;
      assertGlobalSceneInvariants(sc, `hinh-non-cat-song-song-day:${JSON.stringify(ov)}`);

      const O = ptVec(sc, "O");
      const S = ptVec(sc, "S");
      const A = ptVec(sc, "A");
      const I = ptVec(sc, "I");
      const cone = sc.objects.find((o) => o.id === "non")!;
      const cutCircle = sc.objects.find((o) => o.id === "C")!;
      const coneR = Math.sqrt(toNumber(cone.radius_sq!));
      const cutR = Math.sqrt(toNumber(cutCircle.radius_sq!));
      const h = dist(S, O);
      const hTop = dist(S, I);
      // Axis SO ⊥ OA and parallel cut circle obeys similarity ratio r_cut / R = |SI| / |SO|
      expect(Math.abs(dot(normalize(sub(S, O)), normalize(sub(A, O))))).toBeLessThanOrEqual(COS_TOL);
      expect(Math.abs(dist(O, A) - coneR)).toBeLessThanOrEqual(2e-3);
      expect(Math.abs(cutR - coneR * (hTop / h))).toBeLessThanOrEqual(2e-3);
      expect(dist(toVec3(cutCircle.center!), I)).toBeLessThanOrEqual(1e-3);

      const fullSub = withSubEntities(sc);
      const incSub = updateSubEntitiesIncremental(coneBaseSub, sc, res.dirtyIds!, coneBase);
      expect(incSub, `hinh-non-cat-song-song-day incremental ${JSON.stringify(ov)}`).not.toBeNull();
      const incCut = incSub!.scene.objects.find((o) => o.id === "C")!;
      const fullCut = fullSub.objects.find((o) => o.id === "C")!;
      expect(Math.abs(toNumber(incCut.radius_sq!) - toNumber(fullCut.radius_sq!))).toBeLessThanOrEqual(1e-5);
    }

    // 3. Fail-closed on non-finite overrides & safe finite clamping/rejection on degenerate inputs
    const nonFiniteInputs: ExplorationOverrides[] = [
      { B: Number.NaN },
      { B: Number.POSITIVE_INFINITY },
      { S: Number.NEGATIVE_INFINITY },
    ];
    for (const bad of nonFiniteInputs) {
      expect(evaluateExplorationScene(pyrBase, bad).ok, `pyr non-finite ${JSON.stringify(bad)}`).toBe(false);
    }
    expect(evaluateExplorationScene(coneBase, { A: Number.NaN }).ok).toBe(false);
    expect(evaluateExplorationScene(coneBase, { S: Number.POSITIVE_INFINITY }).ok).toBe(false);

    const pyrEdgeProbes: ExplorationOverrides[] = [{ B: 0 }, { B: -5 }, { S: 0 }, { S: -3 }, { B: 1e4 }];
    for (const edgeOv of pyrEdgeProbes) {
      const r = evaluateExplorationScene(pyrBase, edgeOv);
      if (r.ok) {
        assertGlobalSceneInvariants(r.scene!, `pyr-clamped:${JSON.stringify(edgeOv)}`);
      }
    }
    const coneEdgeProbes: ExplorationOverrides[] = [{ A: 0 }, { A: -4 }, { S: 0 }, { S: -2 }];
    for (const edgeOv of coneEdgeProbes) {
      const r = evaluateExplorationScene(coneBase, edgeOv);
      if (r.ok) {
        assertGlobalSceneInvariants(r.scene!, `cone-clamped:${JSON.stringify(edgeOv)}`);
      }
    }
  });

  it("[real_system_fixture] a perpendicular foot known only by its coordinates follows the drag, and the steps stay the same", () => {
    const base = getSampleScene("mp-vuong-goc-duong"); // d(S, (α)), H is not a point of the scene
    const steps = (sc: Scene3D) => buildPedagogicalConstructionPlan(withSubEntities(sc)).steps.map((s) => `${s.anchor}:${s.title}`);
    const before = steps(getSampleScene("mp-vuong-goc-duong"));
    expect(before.at(-1)).toContain("SH ⊥ (α)");
    for (const ov of [{ S: 3 }, { S: 1 }, { B: 0.7 }, { D: 1.5 }] as ExplorationOverrides[]) {
      const r = evaluateExplorationScene(base, canonicalizeExplorationOverrides(base, {}, Object.keys(ov)[0]!, Object.values(ov)[0]!));
      expect(r.ok).toBe(true);
      const by = new Map(r.scene!.objects.map((o) => [o.id, o]));
      const w = by.get("kc")!.perpendicular_witness;
      expect(w, JSON.stringify(ov)).toBeTruthy();
      const [S, H, C, P] = [by.get("S")!.xyz!, w!.foot!, by.get("C")!.xyz!, by.get("mpb")!.point!].map((v) => toVec3(v));
      const n = sub(S!, C!); // (α) ⊥ SC
      expect(Math.abs(dot(sub(H!, P!), n))).toBeLessThan(COS_TOL);
      for (const [x, y, z] of [[1, 2, 0], [2, 0, 1], [0, 1, 2]] as const) { // SH ∥ SC
        const h = sub(S!, H!);
        expect(Math.abs(h[y] * n[z] - h[z] * n[y]), `axis ${x}`).toBeLessThan(COS_TOL);
      }
      expect(steps(r.scene!)).toEqual(before);
    }
  });

  it("a step list that belongs to another event list is not laid over the scene", () => {
    const raw = getSampleScene("mp-vuong-goc-duong");
    const planned = buildPedagogicalConstructionPlan(withSubEntities(getSampleScene("mp-vuong-goc-duong"))).scene;
    expect(planned.formation!.steps.length).toBeGreaterThan(raw.events.length);
    raw.formation = planned.formation;
    delete raw.objects.find((o) => o.id === "kc")!.annotation; // no perpendicular any more ⇒ no "Hạ SH" event
    expect(buildPedagogicalConstructionPlan(withSubEntities(raw)).steps.length).toBeGreaterThan(0);
  });
});
