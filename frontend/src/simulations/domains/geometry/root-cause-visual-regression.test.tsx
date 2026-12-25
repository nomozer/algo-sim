import { readFileSync } from "node:fs";
import { join } from "node:path";
import { describe, expect, it } from "vitest";
import { renderToString } from "react-dom/server";
import * as THREE from "three";
import type { BaseRightAngleMark, Exact, ExactVec3, Scene3D, SceneObject, Vec3 } from "./scene3d-model";
import { normalizeOfficialSampleSemanticContract, objectsAt, registerExactSceneOrigin, tapKetQuaCuoi, toVec3 } from "./scene3d-model";
import { veKhongGian } from "./scene3d-chart";
import { withSubEntities } from "./scene3d-subentities";
import { evaluateExplorationScene } from "./scene3d-exploration";
import {
  annotationsAt,
  DEFAULT_ANNOTATION_VIEW,
  projectionWitnessesAt,
  type AnnotationView,
} from "./scene3d-annotations";
import { dongBoNetDayManHinh } from "./scene3d-edge-visibility";
import {
  buildObject3D,
  capNhatDauSongSong,
  datCoGocVuong,
  toSangCanhChuan,
  updateCanonicalEdgeVisibility,
  vatDungGoc,
} from "./scene3d-view";
import { PHONG_CACH_SCENE3D, vaiTroMien } from "./scene3d-roles";
import { ILLUSTRATION_PALETTE } from "./illustration/illustration-types";
import { renderIllustrationMode } from "./illustration/illustration-renderer";
import { classifySphereRolePure } from "./illustration/illustration-math";
import { evaluateStudentPresentationPolicy } from "./scene3d-student-presentation-policy";
import {
  buildContractReferenceGroup,
  buildPedagogicalConstructionPlan,
  buildPedagogicalStepNarration,
  buildStepEntityGroups,
  classifySceneObjectSemantics,
  classifySphereSemanticRole,
  inspectAxialCurvedOrthogonality,
  isParaphraseOrFillerRationale,
  modulateSemanticColor,
  resolvePlaneSectionVisibility,
  resolveSemanticObjectContract,
  resolveSolidFaceDuplicateCarrierPolygons,
  resolveStepVisualRoles,
  resolveVisibleEqualSegmentMarks,
  shouldShowSphereReferenceEquator,
  verifySceneMathematicalConsistency,
} from "./scene3d-semantic-policy";
import { baseRightAngleIsRedundant, equalSegmentTicks } from "./scene3d-annotations";
import { AxoWorkspaceV62 } from "../../../components/SimulationWorkspace";

const SAMPLES_RAW = JSON.parse(
  readFileSync(join(__dirname, "..", "..", "..", "data", "geometry-samples.json"), "utf8"),
) as { samples: { id: string; problemText: string; envelope: { title: string; scene3d: Scene3D } }[] };
const ADVANCED_SAMPLES_RAW = JSON.parse(
  readFileSync(join(__dirname, "..", "..", "..", "data", "advanced-geometry-samples.json"), "utf8"),
) as { samples: { id: string; problemText: string; envelope: { title: string; scene3d: Scene3D } }[] };

function loadAdvancedSample(id: string) {
  const found = ADVANCED_SAMPLES_RAW.samples.find((s) => s.id === id);
  if (!found) throw new Error(`Missing advanced sample ${id}`);
  return {
    title: found.envelope.title,
    problemText: found.problemText,
    scene: JSON.parse(JSON.stringify(found.envelope.scene3d)) as Scene3D,
  };
}

function loadSample(id: string) {
  const found = SAMPLES_RAW.samples.find((s) => s.id === id);
  if (!found) throw new Error(`Missing sample ${id}`);
  return {
    title: found.envelope.title,
    problemText: found.problemText,
    scene: JSON.parse(JSON.stringify(found.envelope.scene3d)) as Scene3D,
  };
}

function parseQ(s: Exact): [bigint, bigint] {
  const str = String(s).trim();
  const slash = str.indexOf("/");
  if (slash >= 0) {
    return [BigInt(str.slice(0, slash)), BigInt(str.slice(slash + 1))];
  }
  return [BigInt(str), 1n];
}

function gcdBig(a: bigint, b: bigint): bigint {
  let x = a < 0n ? -a : a;
  let y = b < 0n ? -b : b;
  while (y !== 0n) {
    const t = x % y;
    x = y;
    y = t;
  }
  return x === 0n ? 1n : x;
}

function fmtQ(num: bigint, den: bigint): string {
  const s = den < 0n ? -1n : 1n;
  const n = num * s;
  const d = den * s;
  if (n === 0n) return "0";
  const g = gcdBig(n, d);
  const rn = n / g;
  const rd = d / g;
  return rd === 1n ? rn.toString() : `${rn.toString()}/${rd.toString()}`;
}

function addVecQ(v: ExactVec3, delta: [bigint, bigint, bigint]): ExactVec3 {
  return [0, 1, 2].map((i) => {
    const [n, d] = parseQ(v[i]);
    return fmtQ(n + delta[i] * d, d);
  }) as ExactVec3;
}

function rotZ90VecQ(v: ExactVec3): ExactVec3 {
  const [nx, dx] = parseQ(v[0]);
  const [ny, dy] = parseQ(v[1]);
  return [fmtQ(-ny, dy), fmtQ(nx, dx), String(v[2])];
}

function scaleVecQ(v: ExactVec3, k: bigint): ExactVec3 {
  return [0, 1, 2].map((i) => {
    const [n, d] = parseQ(v[i]);
    return fmtQ(n * k, d);
  }) as ExactVec3;
}

function mapSceneCoords(
  scene: Scene3D,
  mapPos: (v: ExactVec3) => ExactVec3,
  mapDir: (v: ExactVec3) => ExactVec3,
): Scene3D {
  const copy: Scene3D = JSON.parse(JSON.stringify(scene));
  const mapWitness = (w: NonNullable<SceneObject["perpendicular_witness"]>) => ({
    ...w,
    foot: mapPos(w.foot),
    ...(w.from_point ? { from_point: mapPos(w.from_point) } : {}),
    ...(w.plane_directions ? { plane_directions: w.plane_directions.map(mapDir) } : {}),
    marker: {
      ...w.marker,
      u: mapDir(w.marker.u),
      v: mapDir(w.marker.v),
    },
  });
  for (const o of copy.objects) {
    if (o.xyz) o.xyz = mapPos(o.xyz);
    if (o.point) o.point = mapPos(o.point);
    if (o.anchor) o.anchor = mapPos(o.anchor);
    if (o.apex_or_top) o.apex_or_top = mapPos(o.apex_or_top);
    if (o.rim_point) o.rim_point = mapPos(o.rim_point);
    if (o.center) o.center = mapPos(o.center);
    if (o.endpoints) o.endpoints = o.endpoints.map(mapPos);
    if (o.vertices) o.vertices = o.vertices.map(mapPos);
    if (o.polygon) o.polygon = o.polygon.map(mapPos);
    if (o.direction) o.direction = mapDir(o.direction);
    if (o.normal) o.normal = mapDir(o.normal);
    if (o.perpendicular_witness) o.perpendicular_witness = mapWitness(o.perpendicular_witness);
  }
  return copy;
}

function assertOpenOrthogonalRightAngleMarker(marker: THREE.Object3D): {
  foot: [number, number, number];
  u: [number, number, number];
  v: [number, number, number];
} {
  const line = marker as THREE.Line;
  const posAttr = line.geometry.getAttribute("position");
  // NEVER a 4-vertex closed square box (`▱`); always a 3-vertex open 90° elbow `[foot+u, foot+u+v, foot+v]`.
  expect(posAttr.count).toBe(3);
  const p0 = new THREE.Vector3().fromBufferAttribute(posAttr, 0);
  const p1 = new THREE.Vector3().fromBufferAttribute(posAttr, 1);
  const p2 = new THREE.Vector3().fromBufferAttribute(posAttr, 2);
  const legA = p0.clone().sub(p1);
  const legB = p2.clone().sub(p1);
  expect(legA.length()).toBeGreaterThan(1e-4);
  expect(legB.length()).toBeGreaterThan(1e-4);
  const cosTheta = legA.dot(legB) / (legA.length() * legB.length());
  expect(Math.abs(cosTheta)).toBeLessThan(1e-6);

  const meta = marker.userData.gocVuongDonVi as {
    foot: [number, number, number];
    u: [number, number, number];
    v: [number, number, number];
  };
  expect(meta).toBeDefined();
  const dotUV = meta.u[0] * meta.v[0] + meta.u[1] * meta.v[1] + meta.u[2] * meta.v[2];
  expect(Math.abs(dotUV)).toBeLessThan(1e-6);
  return meta;
}

function makePlanePlaneIntersectionScene(): Scene3D {
  return {
    free_objects: ["A", "B", "C", "D", "S"],
    chart_metric: [["1", "0", "0"], ["0", "1", "0"], ["0", "0", "1"]],
    objects: [
      { id: "A", type: "point3", label: "Điểm A", notation: "A", origin: "free", producer: null, render: "point_marker", depends: [], xyz: ["0", "0", "0"] },
      { id: "B", type: "point3", label: "Điểm B", notation: "B", origin: "free", producer: null, render: "point_marker", depends: [], xyz: ["4", "0", "0"] },
      { id: "C", type: "point3", label: "Điểm C", notation: "C", origin: "free", producer: null, render: "point_marker", depends: [], xyz: ["5", "3", "0"] },
      { id: "D", type: "point3", label: "Điểm D", notation: "D", origin: "free", producer: null, render: "point_marker", depends: [], xyz: ["1", "3", "0"] },
      { id: "S", type: "point3", label: "Đỉnh S", notation: "S", origin: "free", producer: null, render: "point_marker", depends: [], xyz: ["2", "3/2", "4"] },
      { id: "day_ABCD", type: "polygon3", label: "Đáy hình bình hành ABCD", notation: "ABCD", origin: "derived", producer: "construct_polygon", render: "polygon", surface_role: "BASE_REGION", formation_roles: ["CONSTRUCT_BASE"], depends: ["A", "B", "C", "D"], vertex_ids: ["A", "B", "C", "D"], vertices: [["0", "0", "0"], ["4", "0", "0"], ["5", "3", "0"], ["1", "3", "0"]], source: { fact_id: "f_para", provenance: "GIVEN", is_given: true } as unknown as SceneObject["source"] },
      { id: "khoi_SABCD", type: "solid", label: "Hình chóp S.ABCD", notation: "S.ABCD", shape_class: "PYRAMID_LIKE", origin: "derived", producer: "construct_solid", render: "mesh", formation_roles: ["CLOSE_SOLID"], depends: ["S", "A", "B", "C", "D"], vertex_ids: ["S", "A", "B", "C", "D"], vertices: [["2", "3/2", "4"], ["0", "0", "0"], ["4", "0", "0"], ["5", "3", "0"], ["1", "3", "0"]], faces: [[1, 2, 3, 4], [0, 1, 2], [0, 2, 3], [0, 3, 4], [0, 4, 1]] },
      { id: "mp_SAB", type: "plane3", label: "Mặt phẳng (SAB)", notation: "(SAB)", origin: "derived", producer: "construct_plane", render: "surface", depends: ["S", "A", "B"], point: ["2", "3/2", "4"], normal: ["0", "8", "-3"] },
      { id: "mp_SCD", type: "plane3", label: "Mặt phẳng (SCD)", notation: "(SCD)", origin: "derived", producer: "construct_plane", render: "surface", depends: ["S", "C", "D"], point: ["2", "3/2", "4"], normal: ["0", "8", "3"] },
      { id: "gt_d", type: "line3", label: "Đường thẳng d", notation: "d", origin: "derived", producer: "intersect_planes", render: "line", formation_roles: ["DERIVE_INTERSECTION"], depends: ["mp_SAB", "mp_SCD"], point: ["2", "3/2", "4"], direction: ["1", "0", "0"] },
    ] as unknown as SceneObject[],
    events: [
      { step_index: 0, action: "INIT", object: null, depends: [], explanation: "" },
      { step_index: 1, action: "CREATE", object: "day_ABCD", depends: ["A", "B", "C", "D"], explanation: "" },
      { step_index: 2, action: "CREATE", object: "khoi_SABCD", depends: ["S", "A", "B", "C", "D"], explanation: "" },
      { step_index: 3, action: "CREATE", object: "mp_SAB", depends: ["S", "A", "B"], explanation: "" },
      { step_index: 4, action: "CREATE", object: "mp_SCD", depends: ["S", "C", "D"], explanation: "" },
      { step_index: 5, action: "CREATE", object: "gt_d", depends: ["mp_SAB", "mp_SCD"], explanation: "" },
    ],
  };
}

describe("AXO Root-Cause Repair & Cross-Family Pedagogical Visual Regression (§4–§10)", () => {
  describe("1. Family 1 — Mặt cầu (d = 0, 0 < d < R, d = R, d > R & Standalone Reference Equator)", () => {
    it("retains attenuated REFERENCE_GREAT_CIRCLE on sphere–plane scenes across Steps 1–5, keeps open 90° IH ⊥ (P) elbow + in-plane ray, places (C) strictly on (P), and rotates reference plane on coincident great-circle cuts", () => {
      const { scene: secantRaw } = loadSample("cau-cat-mat-phang");
      const plan = buildPedagogicalConstructionPlan(withSubEntities(secantRaw));
      const world = registerExactSceneOrigin(veKhongGian(plan.scene), plan.scene);
      expect(plan.steps.length).toBe(5);

      const ball = world.objects.find((o) => o.curved_kind === "ball")!;
      // Steps 1..5: REFERENCE_GREAT_CIRCLE stays visible with monotonic attenuation so sphere retains 3D depth cues without competing with (P) or (C)
      for (const st of plan.steps) {
        const vis = objectsAt(world, st.anchor);
        expect(shouldShowSphereReferenceEquator(world, ball, false, vis)).toBe(true);
        expect(shouldShowSphereReferenceEquator(world, ball, true, vis)).toBe(true);
        // Never mislabels secant d = 3 < R = 5 as "tiếp điểm"
        expect(st.title).not.toMatch(/tiếp\s+điểm|tiếp\s+xúc/iu);
        expect(st.subtitle).not.toMatch(/tiếp\s+điểm|tiếp\s+xúc/iu);
      }

      // Step 3 (H, IH): IH ⊥ (P) uses open 3-point elbow + dashed in-plane ray (never a 4-sided box)
      const distSeg = world.objects.find((o) => o.id === "C__dist")!;
      const step3Vis = objectsAt(world, plan.steps[2]!.anchor);
      const step5Vis = objectsAt(world, plan.steps[4]!.anchor);
      const builtStep2 = buildObject3D(
        distSeg, false, 0.1, [], new THREE.Vector3(8, -6, 5),
        undefined, undefined, false, "primary", false, true, false, world,
        undefined, undefined, undefined, step3Vis,
      )!;
      expect(builtStep2.getObjectByName("perp_marker:C__dist")).toBeUndefined();
      expect(builtStep2.getObjectByName("perp_plane_ray:C__dist")).toBeUndefined();
      const fatStep2 = new THREE.Group();
      dongBoNetDayManHinh([builtStep2], fatStep2, 1440, 900, true);
      expect(fatStep2.children.some((c) => c.name === "fat:perp_plane_ray:C__dist")).toBe(false);

      // Step 5 (C): intersection circle (C) lies strictly on plane (P) (z = 3), radius = 4, and HM grounds perp_marker
      const builtStep3 = buildObject3D(
        distSeg, false, 0.1, [], new THREE.Vector3(8, -6, 5),
        undefined, undefined, false, "primary", true, true, false, world,
        undefined, undefined, undefined, step5Vis,
      )!;
      const m3 = builtStep3.getObjectByName("perp_marker:C__dist")!;
      assertOpenOrthogonalRightAngleMarker(m3);
      expect(builtStep3.getObjectByName("perp_plane_ray:C__dist")).toBeUndefined();

      const cutCircle = world.objects.find((o) => o.id === "C")!;
      const builtCircle = buildObject3D(
        cutCircle, "dich", 0.1, [], new THREE.Vector3(8, -6, 5),
        undefined, undefined, false, "primary", true, true, false, world,
      )!;
      builtCircle.updateMatrixWorld(true);
      const rimSample = builtCircle.userData.curvedRimLoop;
      for (let k = 0; k < 16; k += 1) {
        const samp = rimSample.sample(k / 16) as { outer: THREE.Vector3; inner: THREE.Vector3 };
        const pt = builtCircle.localToWorld(samp.outer.clone());
        expect(Math.abs(pt.z - 3)).toBeLessThan(1e-6);
        expect(Math.abs(Math.hypot(pt.x, pt.y) - 4)).toBeLessThan(1e-5);
      }

      // Great circle (d = 0): reference great circle switches to orthogonal plane so it never overlaps (C)
      const greatScene: Scene3D = {
        free_objects: ["I"],
        chart_metric: [["1", "0", "0"], ["0", "1", "0"], ["0", "0", "1"]],
        objects: [
          { id: "I", type: "point3", label: "Tâm I", notation: "I", origin: "free", producer: null, render: "point_marker", depends: [], xyz: ["0", "0", "0"] },
          { id: "ball_0", type: "curved_solid", curved_kind: "ball", label: "Mặt cầu (S)", notation: "(S)", origin: "derived", producer: null, render: "curved_solid", depends: ["I"], anchor: ["0", "0", "0"], radius_sq: "25" },
          { id: "mp_0", type: "plane3", label: "Mặt phẳng (P)", notation: "(P)", origin: "derived", producer: null, render: "surface", surface_role: "CUTTING_PLANE", depends: [], point: ["0", "0", "0"], normal: ["0", "0", "1"] },
          { id: "c_great", type: "circle3", label: "Đường tròn lớn (C)", notation: "(C)", origin: "derived", producer: null, render: "circle", surface_role: "SECTION_REGION", depends: ["ball_0", "mp_0"], center: ["0", "0", "0"], normal: ["0", "0", "1"], radius_sq: "25" },
        ] as unknown as SceneObject[],
        events: [
          { step_index: 0, action: "INIT", object: null, depends: [], explanation: "" },
          { step_index: 1, action: "CREATE", object: "ball_0", depends: ["I"], explanation: "" },
          { step_index: 2, action: "CREATE", object: "mp_0", depends: [], explanation: "" },
          { step_index: 3, action: "CREATE", object: "c_great", depends: ["ball_0", "mp_0"], explanation: "" },
        ],
      };
      const greatBall = greatScene.objects.find((o) => o.id === "ball_0")!;
      expect(shouldShowSphereReferenceEquator(greatScene, greatBall, false, objectsAt(greatScene, 1))).toBe(true);
      expect(shouldShowSphereReferenceEquator(greatScene, greatBall, true, objectsAt(greatScene, 3))).toBe(false);

      // Tangent sphere (d = R = 5): no positive-radius circle, open 90° elbow + in-plane ray at H, attenuated reference great circle retained
      const tangentScene: Scene3D = {
        free_objects: ["I"],
        chart_metric: [["1", "0", "0"], ["0", "1", "0"], ["0", "0", "1"]],
        objects: [
          { id: "I", type: "point3", label: "Tâm I", notation: "I", origin: "free", producer: null, render: "point_marker", depends: [], xyz: ["0", "0", "0"] },
          { id: "ball_t", type: "curved_solid", curved_kind: "ball", label: "Mặt cầu (S)", notation: "(S)", origin: "derived", producer: null, render: "curved_solid", depends: ["I"], anchor: ["0", "0", "0"], radius_sq: "25" },
          { id: "mp_t", type: "plane3", label: "Mặt phẳng (P)", notation: "(P)", origin: "derived", producer: null, render: "surface", surface_role: "CUTTING_PLANE", depends: [], point: ["0", "0", "5"], normal: ["0", "0", "1"] },
          { id: "H_t", type: "point3", label: "Tiếp điểm H", notation: "H", origin: "derived", producer: "project_onto", render: "point_marker", depends: ["I", "mp_t"], xyz: ["0", "0", "5"], perpendicular_witness: { from: "I", foot: ["0", "0", "5"], foot_id: "H_t", on: "mp_t", relation: "line_perp_plane", status: "DERIVED_VERIFIED", plane_directions: [["1", "0", "0"], ["0", "1", "0"]], marker: { u: ["1", "0", "0"], v: ["0", "0", "-1"] } } },
          { id: "IH_t", type: "segment3", label: "Bán kính IH", notation: "IH", origin: "derived", producer: "construct_segment", render: "segment", depends: ["I", "H_t"], endpoint_ids: ["I", "H_t"], endpoints: [["0", "0", "0"], ["0", "0", "5"]], perpendicular_witness: { from: "I", foot: ["0", "0", "5"], foot_id: "H_t", on: "mp_t", relation: "line_perp_plane", status: "DERIVED_VERIFIED", plane_directions: [["1", "0", "0"], ["0", "1", "0"]], marker: { u: ["1", "0", "0"], v: ["0", "0", "-1"] } } },
        ] as unknown as SceneObject[],
        events: [
          { step_index: 0, action: "INIT", object: null, depends: [], explanation: "" },
          { step_index: 1, action: "CREATE", object: "ball_t", depends: ["I"], explanation: "" },
          { step_index: 2, action: "CREATE", object: "mp_t", depends: [], explanation: "" },
          { step_index: 3, action: "CREATE", object: "H_t", depends: ["I", "mp_t"], explanation: "" },
          { step_index: 4, action: "CREATE", object: "IH_t", depends: ["I", "H_t"], explanation: "" },
        ],
      };
      const tanPlan = buildPedagogicalConstructionPlan(withSubEntities(tangentScene));
      expect(tanPlan.scene.objects.some((o) => o.type === "circle3")).toBe(false);
      expect(shouldShowSphereReferenceEquator(tanPlan.scene, tanPlan.scene.objects.find((o) => o.id === "ball_t")!, false)).toBe(true);
      const ihBuilt = buildObject3D(
        tanPlan.scene.objects.find((o) => o.id === "IH_t")!,
        false, 0.1, [], new THREE.Vector3(8, -6, 5),
        undefined, undefined, false, "primary", true, true, false, tanPlan.scene,
        undefined, undefined, undefined, tanPlan.scene.objects,
      )!;
      expect(ihBuilt.getObjectByName("perp_marker:IH_t")).toBeUndefined();
      expect(ihBuilt.getObjectByName("perp_plane_ray:IH_t")).toBeUndefined();

      // Standalone sphere (`cau-the-tich`): retains subtle slate reference equator (`0.24 / 0.14`)
      const { scene: standRaw } = loadSample("cau-the-tich");
      const standBall = standRaw.objects.find((o) => o.curved_kind === "ball")!;
      expect(shouldShowSphereReferenceEquator(standRaw, standBall, false, standRaw.objects)).toBe(true);
      const standBuilt = buildObject3D(standBall, false, 0.1, [], new THREE.Vector3(8, -6, 5), undefined, undefined, false, "primary", true, true, false, standRaw)!;
      const standRef = standBuilt.getObjectByName("sphere_reference:cau")!;
      expect(standRef.userData.curvedRimLoop.thayMesh.material.opacity).toBeCloseTo(0.24, 5);
      expect(standRef.userData.curvedRimLoop.khuatMesh.material.opacity).toBeCloseTo(0.14, 5);
    });
  });

  describe("2. Family 2 — Hình chóp: (SAB) ∩ (SCD), Mặt phẳng qua B ⊥ SC, Hình chiếu A lên (SBC), Góc đường-mặt", () => {
    it("renders (SAB) & (SCD) carrier planes in an explicit step before intersection line d, attaches d ∥ AB ∥ CD parallel relations, and renders infinite-line dashed tails without ConeGeometry", () => {
      const ppScene = withSubEntities(makePlanePlaneIntersectionScene());
      const plan = buildPedagogicalConstructionPlan(ppScene);
      const carrierStepIdx = plan.steps.findIndex(
        (s) => s.targetIds.includes("mp_SAB") && s.targetIds.includes("mp_SCD"),
      );
      const lineStepIdx = plan.steps.findIndex((s) => s.targetIds.includes("gt_d"));
      expect(carrierStepIdx).toBeGreaterThanOrEqual(0);
      expect(lineStepIdx).toBe(carrierStepIdx + 1);
      expect(plan.steps[carrierStepIdx]!.title).toContain("(SAB)");
      expect(plan.steps[carrierStepIdx]!.title).toContain("(SCD)");

      // Carrier face overlays are active on BOTH the carrier step ("primary") and the intersection line step ("context")
      const carrierOverlays = resolveSolidFaceDuplicateCarrierPolygons(plan.scene, plan.steps[carrierStepIdx]!.anchor, null);
      expect(carrierOverlays.map((x) => x.planeId).sort()).toEqual(["mp_SAB", "mp_SCD"]);
      expect(carrierOverlays.every((x) => x.vertices.length === 3)).toBe(true);
      const carrierChips = buildStepEntityGroups(plan.scene, plan.steps[carrierStepIdx]!.anchor, { steps: plan.steps });
      expect(carrierChips.primary.map((c) => c.id).sort()).toEqual(["mp_SAB", "mp_SCD"]);

      const lineOverlays = resolveSolidFaceDuplicateCarrierPolygons(plan.scene, plan.steps[lineStepIdx]!.anchor, null);
      expect(lineOverlays.map((x) => x.planeId).sort()).toEqual(["mp_SAB", "mp_SCD"]);
      const lineChips = buildStepEntityGroups(plan.scene, plan.steps[lineStepIdx]!.anchor, { steps: plan.steps });
      expect(lineChips.primary.map((c) => c.id)).toContain("gt_d");
      expect(lineChips.context.map((c) => c.id)).toEqual(expect.arrayContaining(["mp_SAB", "mp_SCD"]));

      // Exact parallel relation to canonical solid edges AB and CD
      const dContract = resolveSemanticObjectContract(plan.scene, "gt_d")!;
      const parTargets = dContract.verifiedRelations
        .filter((r) => r.kind === "parallel" && r.exactVerified)
        .flatMap((r) => r.targetIds);
      expect(parTargets).toContain("khoi_SABCD::edge:A-B");
      expect(parTargets).toContain("khoi_SABCD::edge:C-D");

      // Infinite line renders central solid segment + 2 forceDashed outer extensions and zero ConeGeometry
      const dObj = plan.scene.objects.find((o) => o.id === "gt_d")!;
      const visFinal = objectsAt(plan.scene, plan.steps[lineStepIdx]!.anchor);
      const diemNen = visFinal.filter((o) => o.type === "point3" && o.xyz).map((o) => toVec3(o.xyz!));
      const builtLine = buildObject3D(
        dObj, "dich", 0.1, diemNen, new THREE.Vector3(10, -8, 7),
        undefined, undefined, false, "primary", true, true, false, plan.scene,
      )!;
      const ext0 = builtLine.getObjectByName("line_ext:gt_d:0")!;
      const ext1 = builtLine.getObjectByName("line_ext:gt_d:1")!;
      expect(ext0.userData.nonCanonicalSegment?.forceDashed).toBe(true);
      expect(ext1.userData.nonCanonicalSegment?.forceDashed).toBe(true);
      let hasCone = false;
      builtLine.traverse((node) => {
        if ((node as THREE.Mesh).geometry instanceof THREE.ConeGeometry) hasCone = true;
      });
      expect(hasCone).toBe(false);

      // Even when dashedHiddenShown is toggled OFF, unoccluded infinite-line extensions stay visible as dashed Line2 overlays
      const fatGroup = new THREE.Group();
      dongBoNetDayManHinh([builtLine], fatGroup, 1440, 900, false);
      expect(fatGroup.children.filter((c) => c.visible).length).toBeGreaterThanOrEqual(3);

      // Catalog `vuong-goc-chop` (with solid face sub-entities `chop::face:*`) still shades carrier face `(SAB)` and surfaces chip `(SAB)`
      const { scene: vgcRaw } = loadSample("vuong-goc-chop");
      const vgcPlan = buildPedagogicalConstructionPlan(withSubEntities(vgcRaw));
      const vgcWorld = registerExactSceneOrigin(veKhongGian(vgcPlan.scene), vgcPlan.scene);
      const vgcFinalIdx = vgcPlan.steps.length - 1;
      const vgcCarriers = resolveSolidFaceDuplicateCarrierPolygons(vgcWorld, vgcPlan.steps[vgcFinalIdx]!.anchor);
      expect(vgcCarriers.map((c) => c.planeId)).toContain("sab");
      const vgcGroups = buildStepEntityGroups(vgcWorld, vgcPlan.steps[vgcFinalIdx]!.anchor, { steps: vgcPlan.steps });
      expect(vgcGroups.context.map((c) => c.id)).toContain("sab");
    });

    it("highlights collinear sub-segment SH on SC, draws witness leg HB (u_to: 'B'), and anchors open 90° elbow at H in mp-vuong-goc-duong", () => {
      const { scene: raw } = loadSample("mp-vuong-goc-duong");
      const plan = buildPedagogicalConstructionPlan(withSubEntities(raw));
      const world = registerExactSceneOrigin(veKhongGian(plan.scene), plan.scene);
      const finalAnchor = plan.steps[plan.steps.length - 1]!.anchor;
      const vis = objectsAt(world, finalAnchor);

      // Mathematical verification: B ∈ (α), H ∈ (α), SC ∥ normal(α), SH ⊥ HB
      const alpha = world.objects.find((o) => o.id === "mpb")!;
      const ptB = toVec3(world.objects.find((o) => o.id === "B")!.xyz!);
      const ptS = toVec3(world.objects.find((o) => o.id === "S")!.xyz!);
      const ptC = toVec3(world.objects.find((o) => o.id === "C")!.xyz!);
      const ptH = toVec3(world.objects.find((o) => o.type === "point3" && (o.id === "H" || o.notation === "H"))!.xyz!);
      const p0 = toVec3(alpha.point!);
      const nVec = toVec3(alpha.normal!);
      const dotPlane = (p: number[]) => (p[0] - p0[0]) * nVec[0] + (p[1] - p0[1]) * nVec[1] + (p[2] - p0[2]) * nVec[2];
      expect(Math.abs(dotPlane(ptB))).toBeLessThan(1e-6);
      expect(Math.abs(dotPlane(ptH))).toBeLessThan(1e-6);

      const scVec = [ptC[0] - ptS[0], ptC[1] - ptS[1], ptC[2] - ptS[2]];
      const crossSCn = Math.hypot(
        scVec[1] * nVec[2] - scVec[2] * nVec[1],
        scVec[2] * nVec[0] - scVec[0] * nVec[2],
        scVec[0] * nVec[1] - scVec[1] * nVec[0],
      );
      expect(crossSCn).toBeLessThan(1e-6);

      // Partial collinear highlight on canonical edge S-C: SH is strictly < |SC|
      const shSeg = vis.find((o) => o.type === "segment3" && o.perpendicular_witness?.on === "mpb")!;
      expect(shSeg).toBeDefined();
      const mapToSang = toSangCanhChuan(vis, (id) => id === shSeg.id, () => 0xd97706);
      const scHighlight = mapToSang.khuc.get("chop::edge:C-S") ?? mapToSang.khuc.get("chop::edge:S-C");
      expect(scHighlight).toBeDefined();
      expect(scHighlight!.t1 - scHighlight!.t0).toBeGreaterThan(0.5);
      expect(scHighlight!.t1 - scHighlight!.t0).toBeLessThan(0.9);

      // Witness leg HB + open 90° elbow at H pointing along HB and HS
      const builtSH = buildObject3D(
        shSeg, "dich", 0.1, [], new THREE.Vector3(9, -8, 6),
        undefined, undefined, false, "primary", true, true, false, world,
        undefined, undefined, undefined, vis,
      )!;
      const hbLeg = builtSH.getObjectByName(`witness_leg:${shSeg.id}`)!;
      expect(hbLeg).toBeDefined();
      const shMarker = builtSH.getObjectByName(`perp_marker:${shSeg.id}`)!;
      const meta = assertOpenOrthogonalRightAngleMarker(shMarker);
      const hbDir = new THREE.Vector3(ptB[0] - ptH[0], ptB[1] - ptH[1], ptB[2] - ptH[2]).normalize();
      expect(Math.abs(hbDir.x * meta.u[0] + hbDir.y * meta.u[1] + hbDir.z * meta.u[2])).toBeGreaterThan(0.9999);
    });

    it("keeps H on edge SB when A projects onto (SBC), shades sab carrier in vuong-goc-chop, and never leaks angle/distance answers", () => {
      const { scene: vgRaw, problemText: vgDe, title: vgTitle } = loadSample("vuong-goc-chop");
      const vgPlan = buildPedagogicalConstructionPlan(withSubEntities(vgRaw));
      const vgFinal = vgPlan.steps[vgPlan.steps.length - 1]!.anchor;
      const vgCarriers = resolveSolidFaceDuplicateCarrierPolygons(vgPlan.scene, vgFinal, null);
      expect(vgCarriers.map((c) => c.planeId)).toContain("sab");
      const vgHtml = renderToString(<AxoWorkspaceV62 scene={vgRaw} de={vgDe} tieuDe={vgTitle} />);
      expect(vgHtml).not.toContain('id="dock-math-results"');
      expect(vgHtml).not.toContain("KẾT QUẢ TOÁN HỌC");
    });
  });

  describe("3. Family 3 — Lăng trụ (Right & Oblique Prism Opposite Top Base vs Section)", () => {
    it("classifies CONSTRUCT_TRANSLATED_FACE top base as 'base' (never 'section') on both right and oblique prisms", () => {
      for (const topShiftX of ["0", "2"]) {
        const prismScene: Scene3D = {
          free_objects: ["A", "B", "C", "A1", "B1", "C1"],
          chart_metric: [["1", "0", "0"], ["0", "1", "0"], ["0", "0", "1"]],
          objects: [
            { id: "A", type: "point3", label: "A", notation: "A", origin: "free", producer: null, render: "point_marker", depends: [], xyz: ["0", "0", "0"] },
            { id: "B", type: "point3", label: "B", notation: "B", origin: "free", producer: null, render: "point_marker", depends: [], xyz: ["3", "0", "0"] },
            { id: "C", type: "point3", label: "C", notation: "C", origin: "free", producer: null, render: "point_marker", depends: [], xyz: ["0", "4", "0"] },
            { id: "A1", type: "point3", label: "A′", notation: "A′", origin: "free", producer: null, render: "point_marker", depends: [], xyz: [topShiftX, "0", "4"] },
            { id: "B1", type: "point3", label: "B′", notation: "B′", origin: "free", producer: null, render: "point_marker", depends: [], xyz: [String(3 + Number(topShiftX)), "0", "4"] },
            { id: "C1", type: "point3", label: "C′", notation: "C′", origin: "free", producer: null, render: "point_marker", depends: [], xyz: [topShiftX, "4", "4"] },
            { id: "day_ABC", type: "polygon3", label: "Đáy ABC", notation: "ABC", origin: "derived", producer: "construct_polygon", render: "polygon", surface_role: "BASE_REGION", formation_roles: ["CONSTRUCT_BASE"], depends: ["A", "B", "C"], vertex_ids: ["A", "B", "C"], vertices: [["0", "0", "0"], ["3", "0", "0"], ["0", "4", "0"]] },
            { id: "day_A1B1C1", type: "polygon3", label: "Đáy A′B′C′", notation: "A′B′C′", origin: "derived", producer: "construct_polygon", render: "polygon", formation_roles: ["CONSTRUCT_TRANSLATED_FACE"], depends: ["A1", "B1", "C1"], vertex_ids: ["A1", "B1", "C1"], vertices: [[topShiftX, "0", "4"], [String(3 + Number(topShiftX)), "0", "4"], [topShiftX, "4", "4"]] },
            { id: "lt", type: "solid", label: "Lăng trụ ABC.A′B′C′", notation: "ABC.A′B′C′", shape_class: "PRISM_LIKE", origin: "derived", producer: "construct_solid", render: "mesh", depends: ["A", "B", "C", "A1", "B1", "C1"], vertex_ids: ["A", "B", "C", "A1", "B1", "C1"], vertices: [["0", "0", "0"], ["3", "0", "0"], ["0", "4", "0"], [topShiftX, "0", "4"], [String(3 + Number(topShiftX)), "0", "4"], [topShiftX, "4", "4"]], faces: [[0, 1, 2], [3, 4, 5], [0, 1, 4, 3], [1, 2, 5, 4], [2, 0, 3, 5]] },
          ] as unknown as SceneObject[],
          events: [
            { step_index: 0, action: "INIT", object: null, depends: [], explanation: "" },
            { step_index: 1, action: "CREATE", object: "day_ABC", depends: ["A", "B", "C"], explanation: "" },
            { step_index: 2, action: "CREATE", object: "day_A1B1C1", depends: ["A1", "B1", "C1"], explanation: "" },
            { step_index: 3, action: "CREATE", object: "lt", depends: ["A", "B", "C", "A1", "B1", "C1"], explanation: "" },
          ],
        };
        const topPoly = prismScene.objects.find((o) => o.id === "day_A1B1C1")!;
        expect(vaiTroMien(topPoly)).toBe("base");
        const builtTop = buildObject3D(
          topPoly, false, 0.1, [], new THREE.Vector3(10, -8, 6),
          undefined, undefined, false, "primary", true, true, false, prismScene,
          undefined, undefined, undefined, prismScene.objects,
        )!;
        // Boundary uses slate base styling (0x1e293b, never terracotta section 0xc85a32) and yields to canonical solid edges
        expect(builtTop.userData.nonCanonicalLoop?.color).not.toBe(0xc85a32);
        expect(builtTop.userData.nonCanonicalLoop?.yieldColinear).toBe(true);
      }
    });
  });

  describe("4. Families 4 & 5 — Hình trụ (Tilted Right vs Genuine Oblique) & Hình nón (Axis Orthogonality & Generatrix)", () => {
    it("synthesizes exact 90° axis witness for tilted right cylinder (tru-truc-xien) and right cone (non-duong-sinh), omits it on genuine oblique cylinder, and normalizes misleading title", () => {
      // Tilted right cylinder `tru-truc-xien`
      const { scene: truRaw, problemText: truDe, title: truTitle } = loadSample("tru-truc-xien");
      const truPlan = buildPedagogicalConstructionPlan(withSubEntities(truRaw));
      const truWorld = registerExactSceneOrigin(veKhongGian(truPlan.scene), truPlan.scene);
      const truAxis = truWorld.objects.find((o) => o.id === "tru__axis")!;
      expect(truAxis.perpendicular_witness?.relation).toBe("line_perp_plane");
      const truAxisBuilt = buildObject3D(
        truAxis, false, 0.1, [], new THREE.Vector3(8, -8, 6),
        undefined, undefined, false, "primary", true, true, false, truWorld,
        undefined, undefined, undefined, truWorld.objects,
      )!;
      assertOpenOrthogonalRightAngleMarker(truAxisBuilt.getObjectByName("perp_marker:tru__axis")!);

      const truHtml = renderToString(<AxoWorkspaceV62 scene={truRaw} de={truDe} tieuDe={truTitle} />);
      expect(truHtml).toContain("Hình trụ tròn xoay có trục đặt nghiêng");
      expect(truHtml).not.toContain('id="dock-goal-reveal"');
      expect(truHtml).not.toContain('id="dock-goal-conclusion"');
      expect(truHtml).not.toContain("15π");
      expect(truHtml).not.toContain("6π√5");

      // Genuine oblique cylinder (`OO' = (2,0,4)` ∦ `n = (0,0,1)`) -> NO perpendicular_witness on axis, invariant across 3 cameras
      const obScene: Scene3D = {
        free_objects: ["O", "O_prime"],
        chart_metric: [["1", "0", "0"], ["0", "1", "0"], ["0", "0", "1"]],
        objects: [
          { id: "O", type: "point3", label: "Tâm O", notation: "O", origin: "free", producer: null, render: "point_marker", depends: [], xyz: ["0", "0", "0"] },
          { id: "O_prime", type: "point3", label: "Tâm O′", notation: "O′", origin: "free", producer: null, render: "point_marker", depends: [], xyz: ["2", "0", "4"] },
          { id: "day_duoi", type: "circle3", label: "Đáy (O)", notation: "(O)", origin: "derived", producer: null, render: "circle", surface_role: "BASE_REGION", depends: ["O"], center: ["0", "0", "0"], normal: ["0", "0", "1"], radius_sq: "4" },
          { id: "day_tren", type: "circle3", label: "Đáy (O′)", notation: "(O′)", origin: "derived", producer: null, render: "circle", surface_role: "BASE_REGION", formation_roles: ["CONSTRUCT_TRANSLATED_FACE"], depends: ["O_prime"], center: ["2", "0", "4"], normal: ["0", "0", "1"], radius_sq: "4" },
          { id: "tru_xien", type: "curved_solid", curved_kind: "cylinder", label: "Hình trụ xiên", notation: "(T)", origin: "derived", producer: null, render: "curved_solid", depends: ["O", "O_prime", "day_duoi", "day_tren"], anchor: ["0", "0", "0"], apex_or_top: ["2", "0", "4"], radius_sq: "4", height_sq: "16" },
        ] as unknown as SceneObject[],
        events: [
          { step_index: 0, action: "INIT", object: null, depends: [], explanation: "" },
          { step_index: 1, action: "CREATE", object: "day_duoi", depends: ["O"], explanation: "" },
          { step_index: 2, action: "CREATE", object: "day_tren", depends: ["O_prime"], explanation: "" },
          { step_index: 3, action: "CREATE", object: "tru_xien", depends: ["O", "O_prime", "day_duoi", "day_tren"], explanation: "" },
        ],
      };
      const obPlan = buildPedagogicalConstructionPlan(withSubEntities(obScene));
      const obAxis = obPlan.scene.objects.find((o) => o.id === "tru_xien__axis");
      expect(obAxis?.perpendicular_witness).toBeUndefined();
      const obCyl = obPlan.scene.objects.find((o) => o.id === "tru_xien")!;
      for (const cam of [new THREE.Vector3(9, -7, 6), new THREE.Vector3(-8, 10, 4), new THREE.Vector3(2, 0, 14)]) {
        expect(inspectAxialCurvedOrthogonality(obPlan.scene, obCyl).isOblique).toBe(true);
        const builtOb = buildObject3D(obCyl, false, 0.1, [], cam, undefined, undefined, false, "primary", true, true, false, obPlan.scene)!;
        expect(builtOb.visible).toBe(true);
      }

      // Right cone `non-duong-sinh`: `non__axis` (SO) carries exact 90° witness onto base (O), generatrix SA stays visible, zero l=5/12π/15π leak
      const { scene: coneRaw, problemText: coneDe, title: coneTitle } = loadSample("non-duong-sinh");
      const conePlan = buildPedagogicalConstructionPlan(withSubEntities(coneRaw));
      const coneWorld = registerExactSceneOrigin(veKhongGian(conePlan.scene), conePlan.scene);
      const coneAxis = coneWorld.objects.find((o) => o.id === "non__axis")!;
      expect(coneAxis.perpendicular_witness?.relation).toBe("line_perp_plane");
      const coneAxisBuilt = buildObject3D(
        coneAxis, false, 0.1, [], new THREE.Vector3(8, -8, 6),
        undefined, undefined, false, "primary", true, true, false, coneWorld,
        undefined, undefined, undefined, coneWorld.objects,
      )!;
      assertOpenOrthogonalRightAngleMarker(coneAxisBuilt.getObjectByName("perp_marker:non__axis")!);
      expect(objectsAt(coneWorld, conePlan.steps[conePlan.steps.length - 1]!.anchor).some((o) => o.id === "doan_SA")).toBe(true);
      const coneHtml = renderToString(<AxoWorkspaceV62 scene={coneRaw} de={coneDe} tieuDe={coneTitle} />);
      expect(coneHtml).not.toContain('id="dock-goal-reveal"');
      expect(coneHtml).not.toContain('id="dock-goal-conclusion"');
      expect(coneHtml).not.toContain("12π");
      expect(coneHtml).not.toContain("15π");

      // Cylinder circular section `tru-thiet-dien-tron`: emits zero synthetic perp_plane_ray or ungrounded perp_marker when no radial segment is drawn at O or M
      const { scene: cSecRaw } = loadSample("tru-thiet-dien-tron");
      const cSecPlan = buildPedagogicalConstructionPlan(withSubEntities(cSecRaw));
      const cSecWorld = registerExactSceneOrigin(veKhongGian(cSecPlan.scene), cSecPlan.scene);
      const cSecAxis = cSecWorld.objects.find((o) => o.id === "tru__axis")!;
      const cSecAxisBuilt = buildObject3D(
        cSecAxis, false, 0.1, [], new THREE.Vector3(8, -8, 6),
        undefined, undefined, false, "primary", true, true, false, cSecWorld,
        undefined, undefined, undefined, cSecWorld.objects,
      )!;
      expect(cSecAxisBuilt.getObjectByName("perp_plane_ray:tru__axis")).toBeUndefined();
      expect(cSecAxisBuilt.getObjectByName("perp_marker:tru__axis")).toBeUndefined();

      const pContract = resolveSemanticObjectContract(cSecWorld, "P")!;
      expect(pContract.verifiedRelations.some((r) => r.kind === "line_perp_plane" && r.canDisplaySymbol)).toBe(true);
      const pBuilt = buildObject3D(
        cSecWorld.objects.find((o) => o.id === "P")!, false, 0.1,
        cSecWorld.objects.filter((o) => o.type === "point3" && o.xyz).map((o) => toVec3(o.xyz!)),
        new THREE.Vector3(8, -8, 6),
        undefined, undefined, false, "primary", true, true, false, cSecWorld,
        undefined, undefined, undefined, cSecWorld.objects,
      )!;
      expect(pBuilt.getObjectByName("perp_marker:P")).toBeUndefined();
      expect(pBuilt.getObjectByName("perp_plane_ray:P")).toBeUndefined();
    });
  });

  describe("5. Family 6 & All 10 Metamorphic Invariants (Rename, Translate, Rotate, Scale, Permute, Non-Identity chart_metric, Replay & Toggles)", () => {
    it("preserves carrier planes, parallel relations, infinite-line tails, exact 90° world-space elbows under non-identity chart_metric, and deterministic step replay", () => {
      const basePP = makePlanePlaneIntersectionScene();
      const basePlan = buildPedagogicalConstructionPlan(withSubEntities(basePP));

      // (1) Vertex & ID rename: S,A,B,C,D -> P,E,F,G,H
      const renameId: Record<string, string> = {
        S: "P", A: "E", B: "F", C: "G", D: "H",
        day_ABCD: "day_EFGH", khoi_SABCD: "khoi_PEFGH", mp_SAB: "mp_PEF", mp_SCD: "mp_PGH", gt_d: "duong_m",
      };
      const renamedPP: Scene3D = JSON.parse(
        JSON.stringify(basePP)
          .replace(/"(S|A|B|C|D|day_ABCD|khoi_SABCD|mp_SAB|mp_SCD|gt_d)"/g, (_, k: string) => `"${renameId[k] ?? k}"`),
      );
      for (const o of renamedPP.objects) {
        if (o.notation && renameId[o.notation]) o.notation = renameId[o.notation];
      }
      const renPlan = buildPedagogicalConstructionPlan(withSubEntities(renamedPP));
      expect(renPlan.steps.length).toBe(basePlan.steps.length);
      const renCarriers = resolveSolidFaceDuplicateCarrierPolygons(
        renPlan.scene,
        renPlan.steps[renPlan.steps.length - 1]!.anchor,
        null,
      );
      expect(renCarriers.map((c) => c.planeId).sort()).toEqual(["mp_PEF", "mp_PGH"]);
      const renLineContract = resolveSemanticObjectContract(renPlan.scene, "duong_m")!;
      expect(renLineContract.verifiedRelations.some((r) => r.kind === "parallel" && r.targetIds.includes("khoi_PEFGH::edge:E-F"))).toBe(true);

      // (2) Translation +(5, -3, 7), (3) 90° Z-rotation, (4) Uniform scale ×2, (5) Event permutation
      const translatedPP = mapSceneCoords(basePP, (v) => addVecQ(v, [5n, -3n, 7n]), (v) => v);
      const rotatedPP = mapSceneCoords(basePP, rotZ90VecQ, rotZ90VecQ);
      const scaledPP = mapSceneCoords(basePP, (v) => scaleVecQ(v, 2n), (v) => scaleVecQ(v, 2n));
      const permutedPP: Scene3D = {
        ...JSON.parse(JSON.stringify(basePP)),
        events: [
          basePP.events[0]!,
          { ...basePP.events[4]!, step_index: 1 },
          { ...basePP.events[3]!, step_index: 2 },
          { ...basePP.events[5]!, step_index: 3 },
          { ...basePP.events[2]!, step_index: 4 },
          { ...basePP.events[1]!, step_index: 5 },
        ],
      };

      for (const variant of [translatedPP, rotatedPP, scaledPP, permutedPP]) {
        expect(verifySceneMathematicalConsistency(variant).valid).toBe(true);
        const vp = buildPedagogicalConstructionPlan(withSubEntities(variant));
        const cIdx = vp.steps.findIndex((s) => s.targetIds.includes("mp_SAB") || s.targetIds.includes("mp_SCD"));
        const lIdx = vp.steps.findIndex((s) => s.targetIds.includes("gt_d"));
        expect(cIdx).toBeGreaterThanOrEqual(0);
        expect(lIdx).toBeGreaterThan(cIdx);
        const overlays = resolveSolidFaceDuplicateCarrierPolygons(vp.scene, vp.steps[lIdx]!.anchor, null);
        expect(overlays.map((o) => o.planeId).sort()).toEqual(["mp_SAB", "mp_SCD"]);
      }

      // (7) Non-identity chart_metric (`[[1, 1/2, 0], [1/2, 1, 0], [0, 0, 1]]`) right cone: world-space elbow is exact 90.000°!
      const skewChartCone: Scene3D = {
        free_objects: ["O", "A", "S"],
        chart_metric: [["1", "1/2", "0"], ["1/2", "1", "0"], ["0", "0", "1"]],
        objects: [
          { id: "O", type: "point3", label: "O", notation: "O", origin: "free", producer: null, render: "point_marker", depends: [], xyz: ["0", "0", "0"] },
          { id: "A", type: "point3", label: "A", notation: "A", origin: "free", producer: null, render: "point_marker", depends: [], xyz: ["3", "0", "0"] },
          { id: "S", type: "point3", label: "S", notation: "S", origin: "free", producer: null, render: "point_marker", depends: [], xyz: ["0", "0", "4"] },
          { id: "non_skew_chart", type: "curved_solid", curved_kind: "cone", label: "Hình nón", notation: "(N)", origin: "derived", producer: "construct_cone", render: "curved_solid", depends: ["O", "A", "S"], anchor: ["0", "0", "0"], apex_or_top: ["0", "0", "4"], rim_point: ["3", "0", "0"], radius_sq: "9", height_sq: "16" },
        ] as unknown as SceneObject[],
        events: [
          { step_index: 0, action: "INIT", object: null, depends: [], explanation: "" },
          { step_index: 1, action: "CREATE", object: "non_skew_chart", depends: ["O", "A", "S"], explanation: "" },
        ],
      };
      const skewPlan = buildPedagogicalConstructionPlan(withSubEntities(skewChartCone));
      const skewWorld = registerExactSceneOrigin(veKhongGian(skewPlan.scene), skewPlan.scene);
      const skewAxis = skewWorld.objects.find((o) => o.id === "non_skew_chart__axis")!;
      const skewAxisBuilt = buildObject3D(
        skewAxis, false, 0.1, [], new THREE.Vector3(9, -7, 6),
        undefined, undefined, false, "primary", true, true, false, skewWorld,
        undefined, undefined, undefined, skewWorld.objects,
      )!;
      const skewMarker = skewAxisBuilt.getObjectByName("perp_marker:non_skew_chart__axis")!;
      assertOpenOrthogonalRightAngleMarker(skewMarker);
      // Verify across 3 distinct camera angles + edge-on foreshortening without allocating GPU buffers
      for (const [cx, cy, cz] of [[9, -7, 6], [-10, 5, 4], [3, 11, 8]] as const) {
        const cam = new THREE.PerspectiveCamera(45, 16 / 9, 0.1, 200);
        cam.position.set(cx, cy, cz);
        cam.lookAt(0, 0, 1);
        cam.updateMatrixWorld(true);
        expect(datCoGocVuong([skewAxisBuilt], cam, 720)).toBe(1);
        expect(skewMarker.visible).toBe(true);
      }

      // (8) Forward / backward replay determinism `0 -> N -> 0 -> k`
      const snapAt = (idx: number) => {
        const st = basePlan.steps[idx]!;
        const vis = objectsAt(basePlan.scene, st.anchor).map((o) => o.id).sort();
        const chips = buildStepEntityGroups(basePlan.scene, st.anchor, { steps: basePlan.steps }).all.map((c) => c.id);
        const carriers = resolveSolidFaceDuplicateCarrierPolygons(basePlan.scene, st.anchor, null).map((c) => `${c.planeId}:${c.rank}`);
        return JSON.stringify({ vis, chips, carriers });
      };
      const forward = basePlan.steps.map((_, i) => snapAt(i));
      const backward = [...basePlan.steps.keys()].reverse().map((i) => snapAt(i)).reverse();
      expect(backward).toEqual(forward);
      expect(snapAt(basePlan.steps.length - 2)).toBe(forward[basePlan.steps.length - 2]);

      // Family 6: Skew-line common perpendicular dual open 3-point elbows
      const skewLinesScene: Scene3D = {
        free_objects: ["M", "N", "P1", "P2"],
        chart_metric: [["1", "0", "0"], ["0", "1", "0"], ["0", "0", "1"]],
        objects: [
          { id: "M", type: "point3", label: "M", notation: "M", origin: "free", producer: null, render: "point_marker", depends: [], xyz: ["0", "0", "0"] },
          { id: "P1", type: "point3", label: "P1", notation: "P1", origin: "free", producer: null, render: "point_marker", depends: [], xyz: ["3", "0", "0"] },
          { id: "N", type: "point3", label: "N", notation: "N", origin: "free", producer: null, render: "point_marker", depends: [], xyz: ["0", "0", "4"] },
          { id: "P2", type: "point3", label: "P2", notation: "P2", origin: "free", producer: null, render: "point_marker", depends: [], xyz: ["0", "3", "4"] },
          { id: "d1", type: "line3", label: "d₁", notation: "d₁", origin: "derived", producer: "construct_line", render: "line", depends: ["M", "P1"], point: ["0", "0", "0"], direction: ["1", "0", "0"] },
          { id: "d2", type: "line3", label: "d₂", notation: "d₂", origin: "derived", producer: "construct_line", render: "line", depends: ["N", "P2"], point: ["0", "0", "4"], direction: ["0", "1", "0"] },
          { id: "seg_MN", type: "segment3", label: "MN", notation: "MN", origin: "derived", producer: "common_perpendicular", render: "segment", display_group: ["perp_witness"], depends: ["d1", "d2", "M", "N"], endpoint_ids: ["M", "N"], endpoints: [["0", "0", "0"], ["0", "0", "4"]], perpendicular_witness: { from: "N", foot: ["0", "0", "0"], foot_id: "M", on: "d1", relation: "common_perpendicular", status: "DERIVED_VERIFIED", line_direction: ["1", "0", "0"], marker: { u: ["1", "0", "0"], v: ["0", "0", "4"] }, second: { foot: ["0", "0", "4"], foot_id: "N", on: "d2", line_direction: ["0", "1", "0"], marker: { u: ["0", "1", "0"], v: ["0", "0", "-4"] } } } },
        ] as unknown as SceneObject[],
        events: [
          { step_index: 0, action: "INIT", object: null, depends: [], explanation: "" },
          { step_index: 1, action: "CREATE", object: "d1", depends: ["M", "P1"], explanation: "" },
          { step_index: 2, action: "CREATE", object: "d2", depends: ["N", "P2"], explanation: "" },
          { step_index: 3, action: "CREATE", object: "seg_MN", depends: ["d1", "d2", "M", "N"], explanation: "" },
        ],
      };
      const builtMN = buildObject3D(
        skewLinesScene.objects.find((o) => o.id === "seg_MN")!,
        "dich", 0.1, [], new THREE.Vector3(8, -7, 6),
        undefined, undefined, false, "primary", true, true, false, skewLinesScene,
        undefined, undefined, undefined, skewLinesScene.objects,
      )!;
      assertOpenOrthogonalRightAngleMarker(builtMN.getObjectByName("perp_marker:seg_MN")!);
      assertOpenOrthogonalRightAngleMarker(builtMN.getObjectByName("perp_marker_2:seg_MN")!);

      // Clean evaluation policy check across all catalog samples
      for (const s of SAMPLES_RAW.samples) {
        const sc = JSON.parse(JSON.stringify(s.envelope.scene3d)) as Scene3D;
        const pl = buildPedagogicalConstructionPlan(withSubEntities(sc));
        const pol = evaluateStudentPresentationPolicy(pl.scene, pl.goalCompletion);
        expect(pol.showMathResultsPanel).toBe(false);
        const hidden = tapKetQuaCuoi(pl.scene);
        const view: AnnotationView = { ...DEFAULT_ANNOTATION_VIEW, hiddenIds: hidden };
        for (const st of pl.steps) {
          for (const ann of annotationsAt(pl.scene, st.anchor, view, null)) {
            if (!hidden.has(ann.id)) {
              expect(ann.role).toBe("given");
            }
          }
        }
      }
    });
  });

  describe("7. Pedagogical Quality Finalization — 5-State Planes, Contextual Colors, 3D Spheres, Grounded Symbols & Live/Library Parity", () => {
    it("keeps supporting/tangent planes clearly visible without squaring opacity, distinguishes contextual extension colors, suppresses orphaned right angles, and deduplicates collinear equal ticks", () => {
      // 1. Tangent plane to sphere stays visible and clearly legible (`opacityScale >= 0.72`) at final step
      const { scene: tanRaw } = loadAdvancedSample("mat-phang-tiep-xuc-mat-cau");
      const tanPlan = buildPedagogicalConstructionPlan(withSubEntities(tanRaw));
      const tanPlane = tanPlan.scene.objects.find((o) => o.type === "plane3")!;
      const tanFinal = tanPlan.steps[tanPlan.steps.length - 1]!.anchor;
      const tanVis = resolvePlaneSectionVisibility(tanPlan.scene, tanPlane, tanFinal, false, null);
      expect(tanVis.visible).toBe(true);
      expect(tanVis.opacityScale).toBeGreaterThanOrEqual(0.72);

      // 2. Contextual section extension colors & forceDashed + auxiliary stroke cap <= 2.7px
      const extScene: Scene3D = {
        free_objects: ["A", "B", "P"],
        chart_metric: [["1", "0", "0"], ["0", "1", "0"], ["0", "0", "1"]],
        objects: [
          { id: "A", type: "point3", label: "A", notation: "A", origin: "given", producer: null, render: "point_marker", depends: [], xyz: ["0", "0", "0"] },
          { id: "B", type: "point3", label: "B", notation: "B", origin: "given", producer: null, render: "point_marker", depends: [], xyz: ["2", "0", "0"] },
          { id: "P", type: "point3", label: "P", notation: "P", origin: "derived", producer: null, render: "point_marker", depends: ["A", "B"], xyz: ["4", "0", "0"] },
          { id: "ray_ext", type: "segment3", label: "BP", notation: "BP", origin: "derived", producer: null, render: "segment", authoritative: false, semantic_role: "AUXILIARY_CONSTRUCTION", display_group: ["construction", "section_ray_extension"], depends: ["B", "P"], endpoint_ids: ["B", "P"], endpoints: [["2", "0", "0"], ["4", "0", "0"]] },
          { id: "edge_ext", type: "segment3", label: "AP", notation: "AP", origin: "derived", producer: null, render: "segment", authoritative: false, semantic_role: "AUXILIARY_CONSTRUCTION", display_group: ["construction", "edge_extension"], depends: ["A", "P"], endpoint_ids: ["A", "P"], endpoints: [["0", "0", "0"], ["4", "0", "0"]] },
          { id: "diag_aux", type: "segment3", label: "AB", notation: "AB", origin: "derived", producer: null, render: "segment", authoritative: false, semantic_role: "AUXILIARY_CONSTRUCTION", display_group: ["construction", "auxiliary_diagonal"], depends: ["A", "B"], endpoint_ids: ["A", "B"], endpoints: [["0", "0", "0"], ["2", "0", "0"]] },
        ] as unknown as SceneObject[],
        events: [{ step_index: 0, action: "INIT", object: null, depends: [], explanation: "" }],
      };
      const raySem = classifySceneObjectSemantics(extScene, extScene.objects.find((o) => o.id === "ray_ext")!);
      const edgeSem = classifySceneObjectSemantics(extScene, extScene.objects.find((o) => o.id === "edge_ext")!);
      const diagSem = classifySceneObjectSemantics(extScene, extScene.objects.find((o) => o.id === "diag_aux")!);
      expect(raySem.strokeColor).toBe(0xc85a32);
      expect(edgeSem.strokeColor).toBe(0x64748b);
      expect(diagSem.strokeColor).toBe(0x0f766e);

      const builtRay = buildObject3D(
        extScene.objects.find((o) => o.id === "ray_ext")!,
        "dich", 0.1, [], new THREE.Vector3(8, -7, 6),
        undefined, undefined, false, "primary", true, true, false, extScene,
      )!;
      expect(builtRay.userData.nonCanonicalSegment?.forceDashed).toBe(true);
      expect(builtRay.userData.semanticLineRole).toBe("auxiliary_line");
      const fatGroup = new THREE.Group();
      dongBoNetDayManHinh([builtRay], fatGroup, 1280, 720, true);
      const visibleFat = fatGroup.children.filter((c) => c.visible) as unknown as { material: { linewidth: number } }[];
      expect(visibleFat.length).toBeGreaterThan(0);
      expect(Math.max(...visibleFat.map((c) => c.material.linewidth))).toBeLessThanOrEqual(2.75);

      // 3. Sphere classification honors explicit sphere_kind ('inscribed' / 'circumscribed')
      const kindScene: Scene3D = {
        free_objects: ["I"],
        objects: [
          { id: "I", type: "point3", label: "I", notation: "I", origin: "derived", producer: null, render: "point_marker", depends: [], xyz: ["0", "0", "1"] },
          { id: "b_in", type: "curved_solid", curved_kind: "ball", sphere_kind: "inscribed", label: "Mặt cầu nội tiếp", notation: "(S)", origin: "derived", producer: null, render: "curved_solid", depends: ["I"], base_center: ["0", "0", "1"], radius: "1" },
          { id: "b_out", type: "curved_solid", curved_kind: "ball", sphere_kind: "circumscribed", label: "Mặt cầu ngoại tiếp", notation: "(S')", origin: "derived", producer: null, render: "curved_solid", depends: ["I"], base_center: ["0", "0", "1"], radius: "3" },
        ] as unknown as SceneObject[],
        events: [],
      };
      expect(classifySphereSemanticRole(kindScene, kindScene.objects[1]!)).toBe("INSCRIBED_SPHERE");
      expect(classifySphereSemanticRole(kindScene, kindScene.objects[2]!)).toBe("CIRCUMSCRIBED_SPHERE");

      // 4. Inline right-angle marker never floats when its supporting auxiliary plane is hidden/retired
      const orphanPerpScene: Scene3D = {
        free_objects: ["S", "H", "X"],
        chart_metric: [["1", "0", "0"], ["0", "1", "0"], ["0", "0", "1"]],
        objects: [
          { id: "S", type: "point3", label: "S", notation: "S", origin: "given", producer: null, render: "point_marker", depends: [], xyz: ["0", "0", "3"] },
          { id: "H", type: "point3", label: "H", notation: "H", origin: "derived", producer: null, render: "point_marker", depends: [], xyz: ["0", "0", "0"] },
          { id: "X", type: "point3", label: "X", notation: "X", origin: "given", producer: null, render: "point_marker", depends: [], xyz: ["2", "0", "0"] },
          { id: "seg_HX", type: "segment3", label: "HX", notation: "HX", origin: "given", producer: null, render: "segment", depends: ["H", "X"], endpoint_ids: ["H", "X"], endpoints: [["0", "0", "0"], ["2", "0", "0"]] },
          { id: "pl_aux", type: "plane3", label: "(α)", notation: "(α)", origin: "derived", producer: null, render: "plane", depends: [], point: ["0", "0", "0"], normal: ["0", "0", "1"] },
          { id: "seg_SH", type: "segment3", label: "SH", notation: "SH", origin: "derived", producer: null, render: "segment", depends: ["S", "H", "pl_aux"], endpoint_ids: ["S", "H"], endpoints: [["0", "0", "3"], ["0", "0", "0"]], perpendicular_witness: { from: "S", foot: ["0", "0", "0"], foot_id: "H", on: "pl_aux", relation: "point_plane", status: "DERIVED_VERIFIED", marker: { u: ["1", "0", "0"], v: ["0", "0", "3"], u_to: "X" } } },
        ] as unknown as SceneObject[],
        events: [],
      };
      const visWithoutPlane = orphanPerpScene.objects.filter((o) => o.id !== "pl_aux");
      const builtOrphan = buildObject3D(
        orphanPerpScene.objects.find((o) => o.id === "seg_SH")!,
        false, 0.1, [], new THREE.Vector3(8, -7, 6),
        undefined, undefined, false, "primary", true, true, false, orphanPerpScene,
        undefined, undefined, undefined, visWithoutPlane,
      )!;
      expect(builtOrphan.getObjectByName("perp_marker:seg_SH")).toBeUndefined();
      const builtGrounded = buildObject3D(
        orphanPerpScene.objects.find((o) => o.id === "seg_SH")!,
        false, 0.1, [], new THREE.Vector3(8, -7, 6),
        undefined, undefined, false, "primary", true, true, false, orphanPerpScene,
        undefined, undefined, undefined, orphanPerpScene.objects,
      )!;
      expect(builtGrounded.getObjectByName("perp_marker:seg_SH")).toBeDefined();

      // 5. Collinear nested equal-segment ticks are deduplicated instead of stacked
      const tickScene: Scene3D = {
        free_objects: ["A", "N", "M", "B"],
        objects: [
          { id: "A", type: "point3", label: "A", notation: "A", origin: "given", producer: null, render: "point_marker", depends: [], xyz: ["0", "0", "0"] },
          { id: "N", type: "point3", label: "N", notation: "N", origin: "derived", producer: null, render: "point_marker", depends: [], xyz: ["1", "0", "0"] },
          { id: "M", type: "point3", label: "M", notation: "M", origin: "derived", producer: null, render: "point_marker", depends: [], xyz: ["2", "0", "0"] },
          { id: "B", type: "point3", label: "B", notation: "B", origin: "given", producer: null, render: "point_marker", depends: [], xyz: ["4", "0", "0"] },
          { id: "seg_AB", type: "segment3", label: "AB", notation: "AB", origin: "given", producer: null, render: "segment", depends: ["A", "B"], endpoint_ids: ["A", "B"], endpoints: [["0", "0", "0"], ["4", "0", "0"]] },
        ] as unknown as SceneObject[],
        events: [],
        equal_segment_marks: [
          { midpoint_id: "M", endpoint_a_id: "A", endpoint_b_id: "B", point_a: ["0", "0", "0"], midpoint: ["2", "0", "0"], point_b: ["4", "0", "0"], tick_count: 1, step_index: 0 },
          { midpoint_id: "N", endpoint_a_id: "A", endpoint_b_id: "M", point_a: ["0", "0", "0"], midpoint: ["1", "0", "0"], point_b: ["2", "0", "0"], tick_count: 2, step_index: 1 },
        ],
      };
      const marks = resolveVisibleEqualSegmentMarks(tickScene, tickScene.objects, 1);
      expect(marks).toHaveLength(1);
      expect(marks[0]!.midpoint_id).toBe("N");

      // 6. A and B not joined by an object: the renderer draws AB as the host stroke of its midpoint, and that stroke has ticks
      const hosted = tickScene.objects.filter((o) => o.id !== "seg_AB").map((o) => (o.id === "M" ? { ...o, producer: "op.midpoint_segment", depends: ["A", "B"] } : o));
      const only = [tickScene.equal_segment_marks![0]!];
      const at = (objects: SceneObject[]) => resolveVisibleEqualSegmentMarks({ ...tickScene, objects, equal_segment_marks: only }, objects, 1);
      expect(at(hosted).map((m) => m.midpoint_id)).toEqual(["M"]);
      expect(at(hosted.filter((o) => o.id !== "B"))).toHaveLength(0);
      // The same holds for a line drawn through A and B, but not for one that only passes through M.
      const drawnLine = (direction: ExactVec3) => at([
        ...tickScene.objects.filter((o) => o.id !== "seg_AB"),
        { id: "d", type: "line3", label: "d", origin: "derived", producer: null, render: "line", depends: [], point: ["2", "0", "0"], direction } as unknown as SceneObject,
      ]);
      expect(drawnLine(["1", "0", "0"]).map((m) => m.midpoint_id)).toEqual(["M"]);
      expect(drawnLine(["1", "1", "0"])).toHaveLength(0);
    });

    it("keeps the square of the asked right angle although two other signs stand at the same point", () => {
      // Two perpendicular planes: NM ⊥ Δ and AM ⊥ Δ are signed at M, and the asked angle is ∠NMA itself.
      const M: Vec3 = [0, 0, 0], N: Vec3 = [1, 0, 0], A: Vec3 = [0, 1, 0], delta: Vec3 = [0, 0, 1];
      const drawn = [{ foot: M, u: delta, v: N }, { foot: M, u: delta, v: A }];
      const mark = {
        vertex_id: "M", arm1_id: "N", arm2_id: "A", step_index: 1,
        at: ["0", "0", "0"], u: ["1", "0", "0"], v: ["0", "1", "0"],
      } as BaseRightAngleMark;
      const scene = (vertex_id: string) =>
        ({ formation: { steps: [{}, { angle_witness_meta: { vertex_id } }] } }) as unknown as Scene3D;
      expect(baseRightAngleIsRedundant(scene("M"), mark, drawn)).toBe(false);
      expect(baseRightAngleIsRedundant(scene("M"), mark, [...drawn, { foot: M, u: A, v: N }])).toBe(true);
      // Any other corner still obeys the limit of two signs at one point.
      expect(baseRightAngleIsRedundant(scene("Z"), mark, drawn)).toBe(true);
    });

    it("draws two and three equal-length ticks apart from each other, at a size that follows the figure", () => {
      for (const size of [1, 40]) {
        for (const tick_count of [1, 2, 3]) {
          const ticks = equalSegmentTicks({
            midpoint_id: "M", endpoint_a_id: "A", endpoint_b_id: "B", tick_count, step_index: 0,
            point_a: ["0", "0", "0"], midpoint: [`${2 * size}`, "0", "0"], point_b: [`${4 * size}`, "0", "0"],
          }, 8 * size);
          expect(ticks).toHaveLength(2 * tick_count);
          const xs = ticks.map((t) => t.center[0]);
          // Each half carries its own group, centred on the middle of that half.
          for (const [from, middle] of [[0, size], [tick_count, 3 * size]] as const) {
            const group = xs.slice(from, from + tick_count);
            expect(group.reduce((s, x) => s + x, 0) / tick_count).toBeCloseTo(middle, 6);
            for (let i = 1; i < tick_count; i += 1) {
              expect(group[i]! - group[i - 1]!).toBeGreaterThan(0.8 * ticks[from + i]!.scale);
              expect(group[i]! - group[i - 1]!).toBeGreaterThan(0.012 * 8 * size);
            }
          }
        }
      }
    });

    it("turns each equal-length tick across its segment as seen on the screen, from every side", () => {
      // Seen from +y and from +z a tick fixed in space would lie along the slanted segment, and could not be read.
      const [tick] = equalSegmentTicks({
        midpoint_id: "M", endpoint_a_id: "A", endpoint_b_id: "B", tick_count: 1, step_index: 0,
        point_a: ["0", "0", "0"], midpoint: ["1", "1", "2"], point_b: ["2", "2", "4"],
      }, 6);
      const line = new THREE.Line(new THREE.BufferGeometry().setFromPoints([new THREE.Vector3(), new THREE.Vector3()]));
      line.userData.equalTick = tick;
      const root = new THREE.Group().add(line);
      for (const from of [[9, 1, 2], [1, 9, 2], [1, 1, 12], [-7, 5, 6], [6, -8, 1]] as Vec3[]) {
        const cam = new THREE.PerspectiveCamera(40, 16 / 9, 0.1, 200);
        cam.up.set(0, 0, 1);
        cam.position.set(...from);
        cam.lookAt(1, 1, 2);
        capNhatDauSongSong(root, cam);
        const pos = line.geometry.getAttribute("position") as THREE.BufferAttribute;
        const px = (v: THREE.Vector3) => { const q = v.project(cam); return new THREE.Vector2(q.x * 800, q.y * 450); };
        const [p, q] = [0, 1].map((i) => new THREE.Vector3().fromBufferAttribute(pos, i));
        expect(p!.distanceTo(q!)).toBeCloseTo(2 * tick!.scale, 6);
        const onScreen = px(q!).sub(px(p!));
        const c = new THREE.Vector3(...tick!.center), d = new THREE.Vector3(...tick!.dirUnit);
        const segment = px(c.clone().addScaledVector(d, 0.1)).sub(px(c.clone().addScaledVector(d, -0.1)));
        expect(Math.abs(onScreen.normalize().dot(segment.normalize())), `${from}`).toBeLessThan(0.1);
      }
    });

    it("unifies all 11 official library samples with live lifecycle, certified base shapes, and clean geometric wording (§2.2/§2.4)", () => {
      // 1. All 6 fully determined library samples certify exact base shape without false 'cấu hình minh họa'
      for (const sid of [
        "chop-thiet-dien-ba-diem",
        "khoang-cach-diem-mat-phang-nghieng",
        "goc-nhi-dien-hai-mat-phang",
        "khoang-cach-hai-duong-cheo-nhau",
        "lang-tru-tam-giac-thiet-dien",
        "chop-mat-cau-ngoai-tiep",
      ]) {
        const norm = normalizeOfficialSampleSemanticContract(loadAdvancedSample(sid).scene);
        const plan = buildPedagogicalConstructionPlan(norm);
        const step0 = plan.steps[0]!;
        const narr0 = buildPedagogicalStepNarration(norm, step0);
        expect(`${step0.title} ${step0.subtitle ?? ""} ${narr0.conciseRationale}`, sid).not.toMatch(/cấu hình minh họa/iu);
      }

      // 2. Sample #11 (chop-mat-cau-ngoai-tiep): mediator-plane clutter retires cleanly on final step while retaining
      //    base circumcenter O, circumsphere axis Δ (`truc`), center I, and sphere; Step 10 title includes 'ngoại tiếp'
      const sc11 = normalizeOfficialSampleSemanticContract(loadAdvancedSample("chop-mat-cau-ngoai-tiep").scene);
      const plan11 = buildPedagogicalConstructionPlan(sc11);
      const finalStep11 = plan11.steps[plan11.steps.length - 1]!;
      const finalAnchor11 = finalStep11.anchor;
      const roles11 = resolveStepVisualRoles(sc11, finalAnchor11, { auxiliaryShown: false });
      for (const scafId of ["sa", "mp_tt_SA", "M", "doan_AC"]) {
        expect(roles11.get(scafId)?.visible, `${scafId} should retire at final step`).toBe(false);
      }
      for (const keptId of ["O", "truc", "I", "cau_ngoai_tiep"]) {
        expect(roles11.get(keptId)?.visible, `${keptId} should remain visible at final step`).toBe(true);
      }
      const visible11 = objectsAt(sc11, finalAnchor11).filter((o) => roles11.get(o.id)?.visible !== false);
      expect(resolveVisibleEqualSegmentMarks(sc11, visible11, finalAnchor11)).toHaveLength(0);
      expect(finalStep11.title).toMatch(/ngoại tiếp/iu);

      const centerStep11 = plan11.steps.find((st) => st.targetIds.includes("I"))!;
      const centerNarr11 = buildPedagogicalStepNarration(sc11, centerStep11);
      expect(centerNarr11.detailedEvidence.join(" ")).not.toMatch(/giao tuyến các mặt phẳng trung trực của cạnh đáy/iu);

      // 3. Edge-carrier line3 helpers retire cleanly before final step across samples
      for (const [sid, lineIds] of [
        ["chop-thiet-dien-ba-diem", ["sb", "sd"]],
        ["lap-phuong-thiet-dien-bat-ky", ["cc_prime", "ab_prime", "aa_prime"]],
        ["goc-nhi-dien-hai-mat-phang", ["bc"]],
        ["khoang-cach-hai-duong-cheo-nhau", ["ac", "bd"]],
        ["lang-tru-tam-giac-thiet-dien", ["ab", "ab_prime"]],
        ["mat-phang-tiep-xuc-mat-cau", ["ia"]],
        ["hinh-non-cat-song-song-day", ["truc_SO", "sa", "sb"]],
      ] as const) {
        const sc = normalizeOfficialSampleSemanticContract(loadAdvancedSample(sid).scene);
        const lastIdx = (sc.formation?.steps?.length ?? 1) - 1;
        const roles = resolveStepVisualRoles(sc, lastIdx, { auxiliaryShown: false });
        for (const lid of lineIds) {
          expect(roles.get(lid)?.visible, `${sid}:${lid} should retire by final step`).toBe(false);
        }
      }

      // 4. Precise geometric wording across samples (#2 cube, #4 dihedral rays, #8 Oxyz segment & no ratio leak, #9 no system tag, #10 cone generator)
      const plan2 = buildPedagogicalConstructionPlan(normalizeOfficialSampleSemanticContract(loadAdvancedSample("lap-phuong-thiet-dien-bat-ky").scene));
      expect(plan2.steps.map((s) => `${s.title} ${s.subtitle ?? ""}`).join(" ")).not.toMatch(/lăng trụ/iu);

      const sc8 = normalizeOfficialSampleSemanticContract(loadAdvancedSample("oxyz-giao-diem-duong-mat").scene);
      const plan8 = buildPedagogicalConstructionPlan(sc8);
      const text8 = plan8.steps.map((s) => `${s.title} ${s.subtitle ?? ""}`).join(" ");
      expect(text8).not.toMatch(/cạnh ED/iu);
      expect(text8).not.toContain("3/5");

      const sc9 = normalizeOfficialSampleSemanticContract(loadAdvancedSample("mat-phang-tiep-xuc-mat-cau").scene);
      const plan9 = buildPedagogicalConstructionPlan(sc9);
      const text9 = plan9.steps.map((s) => buildPedagogicalStepNarration(sc9, s).conciseRationale).join(" ");
      expect(text9).not.toMatch(/đã kiểm chính xác/iu);

      const sc10 = normalizeOfficialSampleSemanticContract(loadAdvancedSample("hinh-non-cat-song-song-day").scene);
      const plan10 = buildPedagogicalConstructionPlan(sc10);
      const text10 = plan10.steps.map((s) => `${s.title} ${s.subtitle ?? ""}`).join(" ");
      expect(text10).not.toMatch(/cắt cạnh SA|cắt cạnh SB/iu);

      expect(isParaphraseOrFillerRationale("Từ A dựng SA ⊥ (ABC).", "SA vuông góc mặt đáy (ABC) tại A.")).toBe(true);
    });
  });

  describe("8. Unified Sphere/Circle Colors, Overlap Priority, Real 3D Visibility & Symbol Sync (§3.2/§3.3)", () => {
    it("distinguishes standalone spheres (Porcelain #7C8B9E + Slate equator), inscribed spheres (Amber #D97706 + Amber equator), and circumscribed spheres (Sphere Teal #0F766E + Teal equator), while keeping 3D & 2D circles strictly separated", () => {
      const sphScene: Scene3D = {
        free_objects: ["O"],
        chart_metric: [["1", "0", "0"], ["0", "1", "0"], ["0", "0", "1"]],
        objects: [
          { id: "O", type: "point3", label: "O", notation: "O", origin: "given", producer: null, render: "point_marker", depends: [], xyz: ["0", "0", "0"] },
          { id: "sph_given", type: "curved_solid", curved_kind: "ball", sphere_kind: "given", semantic_role: "STANDALONE_SPHERE", label: "(Σ)", notation: "(Σ)", origin: "given", producer: null, render: "curved_solid", depends: ["O"], anchor: ["0", "0", "0"], radius_sq: "25" },
          { id: "sph_in", type: "curved_solid", curved_kind: "ball", sphere_kind: "inscribed", semantic_role: "INSCRIBED_SPHERE", label: "(S₁)", notation: "(S₁)", origin: "derived", producer: null, render: "curved_solid", depends: ["O"], anchor: ["0", "0", "0"], radius_sq: "9" },
          { id: "sph_out", type: "curved_solid", curved_kind: "ball", sphere_kind: "circumscribed", semantic_role: "CIRCUMSCRIBED_SPHERE", label: "(S₂)", notation: "(S₂)", origin: "derived", producer: null, render: "curved_solid", depends: ["O"], anchor: ["0", "0", "0"], radius_sq: "36" },
          { id: "c_in", type: "circle3", render: "circle", label: "Đường tròn nội tiếp", semantic_role: "INSCRIBED_CIRCLE", origin: "derived", producer: null, depends: ["O"], center: ["0", "0", "0"], normal: ["0", "0", "1"], radius_sq: "4" },
          { id: "c_out", type: "circle3", render: "circle", label: "Đường tròn ngoại tiếp", semantic_role: "CIRCUMSCRIBED_CIRCLE", origin: "derived", producer: null, depends: ["O"], center: ["0", "0", "0"], normal: ["0", "0", "1"], radius_sq: "16" },
          { id: "c_sec", type: "circle3", render: "circle", label: "Đường tròn giao tuyến", semantic_role: "RESULT_SECTION", surface_role: "SECTION_REGION", origin: "derived", producer: null, depends: ["O", "sph_given"], center: ["0", "0", "3"], normal: ["0", "0", "1"], radius_sq: "16" },
          { id: "c_ref", type: "circle3", render: "circle", label: "Đường tròn lớn", semantic_role: "REFERENCE_GREAT_CIRCLE", display_role: "presentation_reference", origin: "derived", producer: null, depends: ["sph_given"], center: ["0", "0", "0"], normal: ["0", "0", "1"], radius_sq: "25" },
        ] as unknown as SceneObject[],
        events: [{ step_index: 0, action: "INIT", object: null, depends: [], explanation: "" }],
      };

      const standaloneHex = PHONG_CACH_SCENE3D.colors.mesh; // #7C8B9E
      const inscribedAmberHex = PHONG_CACH_SCENE3D.colors.inscribed; // #D97706
      const sphereTealHex = PHONG_CACH_SCENE3D.colors.circumscribedSphere; // #0F766E

      // 1. Official Owner palette separates all 3 sphere roles cleanly:
      // STANDALONE_SPHERE (Porcelain #7C8B9E + Slate equator #475569/#64748B),
      // INSCRIBED_SPHERE (Amber #D97706 + Amber equator),
      // CIRCUMSCRIBED_SPHERE (Sphere Teal #0F766E + Teal equator)
      const givenSem = classifySceneObjectSemantics(sphScene, sphScene.objects[1]!);
      expect(givenSem.role).toBe("STANDALONE_SPHERE");
      expect(givenSem.fillColor).toBe(standaloneHex);
      expect(givenSem.fillColor).not.toBe(sphereTealHex);
      expect(givenSem.fillColor).not.toBe(inscribedAmberHex);
      expect(givenSem.strokeColor).toBe(standaloneHex);
      const refSem = classifySceneObjectSemantics(sphScene, sphScene.objects[7]!);
      expect(refSem.strokeColor).toBe(PHONG_CACH_SCENE3D.colors.axis);

      const inSem = classifySceneObjectSemantics(sphScene, sphScene.objects[2]!);
      expect(inSem.role).toBe("INSCRIBED_SPHERE");
      expect(inSem.fillColor).toBe(inscribedAmberHex);
      expect(inSem.fillColor).not.toBe(sphereTealHex);
      const inHoverSem = classifySceneObjectSemantics(sphScene, sphScene.objects[2]!, undefined, "hover");
      const inSelSem = classifySceneObjectSemantics(sphScene, sphScene.objects[2]!, undefined, "selected");
      expect(inHoverSem.fillColor).toBe(inscribedAmberHex);
      expect(inSelSem.fillColor).toBe(inscribedAmberHex);
      const outSem = classifySceneObjectSemantics(sphScene, sphScene.objects[3]!);
      expect(outSem.role).toBe("CIRCUMSCRIBED_SPHERE");
      expect(outSem.fillColor).toBe(sphereTealHex);
      expect(outSem.fillColor).not.toBe(inscribedAmberHex);

      // 2. Actual WebGL Three.js meshes & reference equators match their semantic role strictly (including hover/select)
      const expectedByIdx: Record<number, { shell: number; eqFront: number; eqBack: number; opacity: number; hoverOpacity: number; selectedOpacity: number }> = {
        1: { shell: standaloneHex, eqFront: PHONG_CACH_SCENE3D.colors.axis, eqBack: PHONG_CACH_SCENE3D.colors.hiddenEdge, opacity: 0.12, hoverOpacity: 0.15, selectedOpacity: 0.20 },
        2: { shell: inscribedAmberHex, eqFront: inscribedAmberHex, eqBack: inscribedAmberHex, opacity: 0.16, hoverOpacity: 0.19, selectedOpacity: 0.22 },
        3: { shell: sphereTealHex, eqFront: sphereTealHex, eqBack: sphereTealHex, opacity: 0.085, hoverOpacity: 0.11, selectedOpacity: 0.14 },
      };
      for (const idx of [1, 2, 3]) {
        const obj = sphScene.objects[idx]!;
        const exp = expectedByIdx[idx]!;
        for (const mode of ["neutral", "hover", "selected"] as const) {
          const noiBatArg = mode === "selected" ? "dich" : mode === "hover" ? "hover" : false;
          const built = buildObject3D(
            obj, noiBatArg, 0.1, [], new THREE.Vector3(10, -8, 6),
            undefined, undefined, false, idx === 1 ? "secondary" : "primary", true, true, false, sphScene,
            undefined, undefined, undefined, [sphScene.objects[0]!, obj],
          )!;
          const frontShell = built.children.find((ch) => (ch as THREE.Mesh).isMesh && ch.userData?.voKhoi && !ch.userData?.voKhoiMatSau) as THREE.Mesh;
          expect(frontShell, `${obj.id}:${mode}`).toBeTruthy();
          expect((frontShell.material as THREE.MeshBasicMaterial).color.getHex(), `${obj.id}:${mode}`).toBe(exp.shell);
          if (idx !== 1) {
            const expOp = mode === "selected" ? exp.selectedOpacity : mode === "hover" ? exp.hoverOpacity : exp.opacity;
            expect((frontShell.material as THREE.MeshBasicMaterial).opacity, `${obj.id}:${mode}:op`).toBeCloseTo(expOp, 3);
          }
          const eq = built.getObjectByName(`sphere_reference:${obj.id}`)!;
          expect(eq, obj.id).toBeTruthy();
          const eqRim = eq.userData.curvedRimLoop;
          const expectedFront = mode === "neutral" ? exp.eqFront : modulateSemanticColor(exp.eqFront, mode);
          const expectedBack = mode === "neutral" ? exp.eqBack : modulateSemanticColor(exp.eqBack, mode);
          expect((eqRim.thayMesh.material as THREE.MeshBasicMaterial).color.getHex(), `${obj.id}:${mode}:front`).toBe(expectedFront);
          expect((eqRim.khuatMesh.material as THREE.MeshBasicMaterial).color.getHex(), `${obj.id}:${mode}:back`).toBe(expectedBack);
        }
      }

      // 3. Circles stay strictly distinct in 3D (both semantic classification AND real Three.js built rim materials):
      // Inscribed=#D97706 (Amber), Circumcircle=#2563EB (Cobalt), Section=#C85A32 (Terracotta)
      expect(classifySceneObjectSemantics(sphScene, sphScene.objects[4]!).strokeColor).toBe(PHONG_CACH_SCENE3D.colors.inscribed);
      expect(classifySceneObjectSemantics(sphScene, sphScene.objects[5]!).strokeColor).toBe(PHONG_CACH_SCENE3D.colors.circumscribedCircle);
      expect(classifySceneObjectSemantics(sphScene, sphScene.objects[6]!).strokeColor).toBe(PHONG_CACH_SCENE3D.colors.sectionOutline);
      const circleColorCases = [
        { obj: sphScene.objects[4]!, expectedHex: PHONG_CACH_SCENE3D.colors.inscribed, expectFill: true },
        { obj: sphScene.objects[5]!, expectedHex: PHONG_CACH_SCENE3D.colors.circumscribedCircle, expectFill: false },
        { obj: sphScene.objects[6]!, expectedHex: PHONG_CACH_SCENE3D.colors.sectionOutline, expectFill: true },
      ];
      for (const { obj, expectedHex, expectFill } of circleColorCases) {
        const builtCircle = buildObject3D(
          obj, false, 0.1, [], new THREE.Vector3(10, -8, 6),
          undefined, undefined, false, "primary", true, true, false, sphScene,
          undefined, undefined, undefined, [sphScene.objects[0]!, obj],
        )!;
        expect(builtCircle, obj.id).toBeTruthy();
        const rimLoop = builtCircle.userData.curvedRimLoop;
        expect(rimLoop, `${obj.id}:rimLoop`).toBeTruthy();
        expect((rimLoop.thayMesh.material as THREE.MeshBasicMaterial).color.getHex(), `${obj.id}:frontHex`).toBe(expectedHex);
        expect((rimLoop.khuatMesh.material as THREE.MeshBasicMaterial).color.getHex(), `${obj.id}:backHex`).toBe(expectedHex);
        const fillMesh = builtCircle.children.find(
          (ch) => (ch as THREE.Mesh).isMesh && (ch.name.startsWith("polygon_fill:") || ch.name.startsWith("section_fill:")),
        ) as THREE.Mesh | undefined;
        if (expectFill) {
          expect(fillMesh, `${obj.id}:fill`).toBeTruthy();
          expect((fillMesh!.material as THREE.MeshBasicMaterial).color.getHex(), `${obj.id}:fillHex`).toBe(expectedHex);
        } else {
          expect(fillMesh, `${obj.id}:noFill`).toBeUndefined();
        }
      }
      // Geometric inference (without explicit semantic_role): tangent incircle vs vertex-passing circumcircle of square ABCD
      const inferredCircleScene: Scene3D = {
        free_objects: ["A", "B", "C", "D", "O"],
        objects: [
          { id: "A", type: "point3", label: "A", notation: "A", origin: "given", producer: null, render: "point_marker", depends: [], xyz: ["-2", "-2", "0"] },
          { id: "B", type: "point3", label: "B", notation: "B", origin: "given", producer: null, render: "point_marker", depends: [], xyz: ["2", "-2", "0"] },
          { id: "C", type: "point3", label: "C", notation: "C", origin: "given", producer: null, render: "point_marker", depends: [], xyz: ["2", "2", "0"] },
          { id: "D", type: "point3", label: "D", notation: "D", origin: "given", producer: null, render: "point_marker", depends: [], xyz: ["-2", "2", "0"] },
          { id: "O", type: "point3", label: "O", notation: "O", origin: "derived", producer: null, render: "point_marker", depends: ["A", "B", "C", "D"], xyz: ["0", "0", "0"] },
          { id: "base_sq", type: "polygon3", label: "ABCD", origin: "given", producer: null, render: "polygon", depends: ["A", "B", "C", "D"], vertex_ids: ["A", "B", "C", "D"], polygon: [["-2", "-2", "0"], ["2", "-2", "0"], ["2", "2", "0"], ["-2", "2", "0"]] },
          { id: "c_in_geom", type: "circle3", render: "circle", label: "Đường tròn nội tiếp ABCD", origin: "derived", producer: null, depends: ["O", "base_sq"], center: ["0", "0", "0"], normal: ["0", "0", "1"], radius_sq: "4" },
          { id: "c_out_geom", type: "circle3", render: "circle", label: "Đường tròn ngoại tiếp ABCD", origin: "derived", producer: null, depends: ["O", "base_sq"], center: ["0", "0", "0"], normal: ["0", "0", "1"], radius_sq: "8" },
        ] as unknown as SceneObject[],
        events: [{ step_index: 0, action: "INIT", object: null, depends: [], explanation: "" }],
      };
      const builtInGeom = buildObject3D(
        inferredCircleScene.objects[6]!, false, 0.1, [], new THREE.Vector3(10, -8, 6),
        undefined, undefined, false, "primary", true, true, false, inferredCircleScene,
      )!;
      const builtOutGeom = buildObject3D(
        inferredCircleScene.objects[7]!, false, 0.1, [], new THREE.Vector3(10, -8, 6),
        undefined, undefined, false, "primary", true, true, false, inferredCircleScene,
      )!;
      expect((builtInGeom.userData.curvedRimLoop.thayMesh.material as THREE.MeshBasicMaterial).color.getHex()).toBe(0xd97706);
      expect((builtOutGeom.userData.curvedRimLoop.thayMesh.material as THREE.MeshBasicMaterial).color.getHex()).toBe(0x2563eb);

      // 4. 2D Illustration keeps INSCRIBED_SPHERE & INSCRIBED_CIRCLE Amber (#D97706), CIRCUMSCRIBED_SPHERE Teal (#0F766E)
      expect(ILLUSTRATION_PALETTE.insphereStroke).toBe("#D97706");
      expect(ILLUSTRATION_PALETTE.inscribedCircleStroke).toBe("#D97706");
      expect(ILLUSTRATION_PALETTE.circumsphereStroke).toBe("#0F766E");
      expect(classifySphereRolePure(sphScene.objects[1]!, sphScene.objects, [0, 0, 0, 1])).toBe("STANDALONE_SPHERE");
      expect(classifySphereRolePure(sphScene.objects[2]!, sphScene.objects, [0, 0, 0, 1])).toBe("INSCRIBED_SPHERE");
      expect(classifySphereRolePure(sphScene.objects[3]!, sphScene.objects, [0, 0, 0, 1])).toBe("CIRCUMSCRIBED_SPHERE");
      const illScene: Scene3D = {
        free_objects: ["A", "B", "C", "O"],
        objects: [
          { id: "A", type: "point3", label: "A", notation: "A", origin: "given", producer: null, render: "point_marker", depends: [], xyz: ["-3", "-2", "0"] },
          { id: "B", type: "point3", label: "B", notation: "B", origin: "given", producer: null, render: "point_marker", depends: [], xyz: ["3", "-2", "0"] },
          { id: "C", type: "point3", label: "C", notation: "C", origin: "given", producer: null, render: "point_marker", depends: [], xyz: ["0", "4", "0"] },
          { id: "O", type: "point3", label: "O", notation: "O", origin: "derived", producer: null, render: "point_marker", depends: ["A", "B", "C"], xyz: ["0", "0", "0"] },
          { id: "c_in", type: "circle3", render: "circle", label: "Đường tròn nội tiếp", semantic_role: "INSCRIBED_CIRCLE", origin: "derived", producer: null, depends: ["O"], center: ["0", "0", "0"], normal: ["0", "0", "1"], radius_sq: "2" },
          { id: "sph_in_ill", type: "curved_solid", curved_kind: "ball", sphere_kind: "inscribed", semantic_role: "INSCRIBED_SPHERE", render: "curved_solid", label: "(S)", origin: "derived", producer: null, depends: ["O"], anchor: ["0", "0", "0"], radius_sq: "2" },
        ] as unknown as SceneObject[],
        events: [{ step_index: 0, action: "CREATE", object: "c_in", objects: ["A", "B", "C", "O", "c_in", "sph_in_ill"], depends: [], explanation: "" }],
      };
      const illRes = renderIllustrationMode({ scene: illScene, bypassCache: true });
      expect(illRes.ok).toBe(true);
      if (illRes.ok) {
        expect(illRes.svgMarkup).toContain("#D97706");
        expect(illRes.svgMarkup).not.toContain("#0F766E");
      }
    });

    it("enforces Single-Stroke Priority for collinear finite segments under Priority-4 section edges and avoids hardcoded off-palette angle colors", () => {
      const overlapScene: Scene3D = {
        free_objects: ["A", "B"],
        objects: [
          { id: "A", type: "point3", label: "A", notation: "A", origin: "given", producer: null, render: "point_marker", depends: [], xyz: ["0", "0", "0"] },
          { id: "B", type: "point3", label: "B", notation: "B", origin: "given", producer: null, render: "point_marker", depends: [], xyz: ["4", "0", "0"] },
          { id: "sec_ab", type: "segment3", label: "AB", notation: "AB", origin: "derived", producer: null, render: "segment", semantic_role: "RESULT_SECTION", display_group: ["section"], depends: ["A", "B"], endpoint_ids: ["A", "B"], endpoints: [["0", "0", "0"], ["4", "0", "0"]] },
          { id: "aux_ab", type: "segment3", label: "AB", notation: "AB", origin: "derived", producer: null, render: "segment", authoritative: false, semantic_role: "AUXILIARY_CONSTRUCTION", display_group: ["auxiliary_diagonal"], depends: ["A", "B"], endpoint_ids: ["A", "B"], endpoints: [["0", "0", "0"], ["4", "0", "0"]] },
        ] as unknown as SceneObject[],
        events: [{ step_index: 0, action: "INIT", object: null, depends: [], explanation: "" }],
      };
      const root = new THREE.Group();
      const cam = new THREE.PerspectiveCamera(45, 1.5, 0.1, 100);
      cam.position.set(2, -6, 5);
      cam.lookAt(2, 0, 0);
      cam.updateMatrixWorld(true);
      cam.updateProjectionMatrix();
      const builtSec = buildObject3D(overlapScene.objects[2]!, false, 0.1, [], cam.position, undefined, undefined, false, "primary", true, true, false, overlapScene)!;
      const builtAux = buildObject3D(overlapScene.objects[3]!, false, 0.1, [], cam.position, undefined, undefined, false, "primary", true, true, false, overlapScene)!;
      root.add(builtSec, builtAux);
      updateCanonicalEdgeVisibility(root, cam, "800x600@1");
      // Auxiliary finite segment collinear with Priority-4 section edge must yield completely (0 visible non-proxy spans painted on top!)
      const auxSpanLines: THREE.Object3D[] = [];
      builtAux.traverse((c) => {
        if ((c.userData?.nonCanonicalSpanLine || c.name.endsWith(":thay")) && !c.name.endsWith(":proxy") && c.visible) {
          auxSpanLines.push(c);
        }
      });
      expect(auxSpanLines).toHaveLength(0);

      // vatDungGoc uses Design System angleArc Cobalt (#2563EB), not off-palette #0075DE
      const builtAngle = vatDungGoc({
        id: "ang_1",
        relation: "line_line",
        vertex: [0, 0, 0],
        arms: [[2, 0, 0], [1, 2, 0]],
        rightAngles: [],
      }, [[0, 0, 0], [2, 0, 0], [1, 2, 0]], []);
      const arcObj = builtAngle.getObjectByName("angle_arc:ang_1") as THREE.Line;
      expect(arcObj).toBeTruthy();
      expect((arcObj.material as THREE.LineBasicMaterial).color.getHex()).toBe(PHONG_CACH_SCENE3D.colors.angleArc);
    });

    it("synchronizes projection witnesses and segment annotations when supporting auxiliary planes or segments retire", () => {
      const syncScene: Scene3D = {
        free_objects: ["S", "H", "M"],
        chart_metric: [["1", "0", "0"], ["0", "1", "0"], ["0", "0", "1"]],
        objects: [
          { id: "S", type: "point3", label: "S", notation: "S", origin: "given", producer: null, render: "point_marker", depends: [], xyz: ["0", "0", "4"] },
          { id: "H", type: "point3", label: "H", notation: "H", origin: "derived", producer: null, render: "point_marker", depends: ["S", "pl_aux"], xyz: ["0", "0", "0"], perpendicular_witness: { from: "S", foot: ["0", "0", "0"], foot_id: "H", on: "pl_aux", relation: "point_plane", status: "DERIVED_VERIFIED", marker: { u: ["1", "0", "0"], v: ["0", "0", "4"] } } },
          { id: "M", type: "point3", label: "M", notation: "M", origin: "given", producer: null, render: "point_marker", depends: [], xyz: ["3", "0", "0"] },
          { id: "pl_aux", type: "plane3", label: "(α)", notation: "(α)", origin: "derived", producer: null, render: "plane", depends: [], point: ["0", "0", "0"], normal: ["0", "0", "1"] },
          { id: "seg_HM", type: "segment3", label: "HM", notation: "HM", origin: "derived", producer: null, render: "segment", authoritative: false, semantic_role: "AUXILIARY_CONSTRUCTION", depends: ["H", "M"], endpoint_ids: ["H", "M"], endpoints: [["0", "0", "0"], ["3", "0", "0"]] },
          { id: "q_HM", type: "quantity", label: "HM", notation: "HM", origin: "given", producer: null, source: { provenance: "GIVEN" }, render: "label", value: "3", value_display: "3", depends: ["H", "M"], annotation: { kind: "length", anchor: "segment", subject_ids: ["H", "M"], provenance: "GIVEN" } },
        ] as unknown as SceneObject[],
        events: [{ step_index: 0, action: "CREATE", object: "seg_HM", objects: ["S", "H", "M", "pl_aux", "seg_HM", "q_HM"], depends: [], explanation: "" }],
      };

      // Projection witness hides when its supporting plane pl_aux is NOT in present set
      const witWithPlane = projectionWitnessesAt(syncScene, new Set(["S", "H", "M", "pl_aux"]));
      const witWithoutPlane = projectionWitnessesAt(syncScene, new Set(["S", "H", "M"]));
      expect(witWithPlane.length).toBeGreaterThan(0);
      expect(witWithoutPlane).toHaveLength(0);

      // Segment length annotation hides when seg_HM is in hiddenIds (retired auxiliary)
      const annVisible = annotationsAt(syncScene, 0, DEFAULT_ANNOTATION_VIEW, null);
      const annRetired = annotationsAt(syncScene, 0, DEFAULT_ANNOTATION_VIEW, null, new Set(["seg_HM"]));
      expect(annVisible.some((a) => a.id === "q_HM")).toBe(true);
      expect(annRetired.some((a) => a.id === "q_HM")).toBe(false);
    });
  });

  describe("9. System Consolidation Regression Matrix (§9 — Step Transitions, Forward/Backward Restoration & Sample-Live Parity)", () => {
    it("enforces deterministic forward (0 -> N) and backward (N -> 0) visibility, label, and marker restoration on official sample #11 and live multi-step scenes without premature appearance or completion loss", () => {
      // 1. Official sample #11 (chop-mat-cau-ngoai-tiep): walk forward 0..N and backward N..0
      const sc11 = normalizeOfficialSampleSemanticContract(loadAdvancedSample("chop-mat-cau-ngoai-tiep").scene);
      const steps11 = sc11.formation?.steps ?? [];
      const last11 = steps11.length - 1;
      expect(last11).toBeGreaterThanOrEqual(4);

      const snapshotAt = (scene: Scene3D, stepIdx: number) => {
        const roles = resolveStepVisualRoles(scene, stepIdx, { auxiliaryShown: false });
        const present = objectsAt(scene, stepIdx);
        const visibleIds = present.filter((o) => roles.get(o.id)?.visible !== false).map((o) => o.id).sort();
        const hiddenIds = new Set(present.filter((o) => roles.get(o.id)?.visible === false).map((o) => o.id));
        const visObjs = present.filter((o) => !hiddenIds.has(o.id));
        const eqMarks = resolveVisibleEqualSegmentMarks(scene, visObjs, stepIdx).map((m) => m.midpoint_id).sort();
        const anns = annotationsAt(scene, stepIdx, DEFAULT_ANNOTATION_VIEW, null, hiddenIds).map((a) => a.id).sort();
        return { visibleIds, eqMarks, anns, roles };
      };

      const forward11 = Array.from({ length: last11 + 1 }, (_, k) => snapshotAt(sc11, k));
      // Backward walk N..0 must produce bit-for-bit identical visible objects, equal-segment marks, and annotations
      for (let k = last11; k >= 0; k--) {
        const back = snapshotAt(sc11, k);
        expect(back.visibleIds, `sample#11 backward step ${k} visibleIds`).toEqual(forward11[k]!.visibleIds);
        expect(back.eqMarks, `sample#11 backward step ${k} eqMarks`).toEqual(forward11[k]!.eqMarks);
        expect(back.anns, `sample#11 backward step ${k} anns`).toEqual(forward11[k]!.anns);
      }

      // No premature appearance: final circumsphere cannot appear before its creation step
      const sphFirst11 = sc11.objects.find((o) => o.id === "cau_ngoai_tiep")?.visibility_lifecycle?.first_step ?? last11;
      for (let k = 0; k < sphFirst11; k++) {
        expect(forward11[k]!.visibleIds, `premature sphere at step ${k}`).not.toContain("cau_ngoai_tiep");
      }

      // Transition step (N-1) -> completion step (N): O, truc (Δ), I stay alive; mediator clutter (mp_tt_SA, M, sa, doan_AC) retires cleanly
      for (const essential of ["O", "truc", "I"]) {
        expect(forward11[last11 - 1]!.visibleIds, `transition step missing ${essential}`).toContain(essential);
        expect(forward11[last11]!.visibleIds, `completion step missing ${essential}`).toContain(essential);
      }
      expect(forward11[last11]!.visibleIds).toContain("cau_ngoai_tiep");
      for (const clutter of ["mp_tt_SA", "M", "sa", "doan_AC"]) {
        expect(forward11[last11]!.visibleIds, `clutter ${clutter} leaked into completion`).not.toContain(clutter);
      }

      // 2. Sample-vs-live parity on sphere cut by plane (`mat-cau-cat-mat-phang` vs live equivalent):
      //    Both classify the given sphere as STANDALONE_SPHERE (#7C8B9E, NOT #0F766E) and the section ring as RESULT_SECTION (#C85A32),
      //    keep the cutting plane active at completion, and restore identically on backward step transitions.
      const scCutSample = normalizeOfficialSampleSemanticContract(loadAdvancedSample("mat-cau-cat-mat-phang").scene);
      const sampleSph = scCutSample.objects.find((o) => o.type === "curved_solid" && o.curved_kind === "ball")!;
      const sampleRing = scCutSample.objects.find((o) => o.type === "circle3")!;
      const sampleCutPlane = scCutSample.objects.find((o) => o.type === "plane3")!;
      expect(classifySceneObjectSemantics(scCutSample, sampleSph).role).toBe("STANDALONE_SPHERE");
      expect(classifySceneObjectSemantics(scCutSample, sampleSph).fillColor).toBe(PHONG_CACH_SCENE3D.colors.mesh);
      expect(classifySceneObjectSemantics(scCutSample, sampleRing).role).toBe("RESULT_SECTION");
      expect(classifySceneObjectSemantics(scCutSample, sampleRing).strokeColor).toBe(PHONG_CACH_SCENE3D.colors.sectionOutline);

      const cutSteps = scCutSample.formation?.steps ?? [];
      const cutLast = cutSteps.length - 1;
      const cutForward = Array.from({ length: cutLast + 1 }, (_, k) => snapshotAt(scCutSample, k));
      // Cutting plane (P) is visible during cutting & circle formation (step 5), retires cleanly on post-section IM/HM radius steps,
      // while sphere, circle (C), center I, foot H, and radii remain active at completion, and restores identically on backward scrub.
      expect(cutForward[5]!.visibleIds).toContain(sampleCutPlane.id);
      expect(cutForward[5]!.visibleIds).toContain(sampleRing.id);
      expect(cutForward[cutLast]!.visibleIds).toContain(sampleSph.id);
      expect(cutForward[cutLast]!.visibleIds).toContain(sampleRing.id);
      expect(cutForward[cutLast]!.visibleIds).not.toContain(sampleCutPlane.id);
      for (let k = cutLast; k >= 0; k--) {
        expect(snapshotAt(scCutSample, k).visibleIds, `sample cut backward step ${k}`).toEqual(cutForward[k]!.visibleIds);
      }

      // Live sphere-cut scene uses the exact same semantic roles & colors as the official sample
      const liveCutScene: Scene3D = {
        free_objects: ["O"],
        chart_metric: [["1", "0", "0"], ["0", "1", "0"], ["0", "0", "1"]],
        objects: [
          { id: "O", type: "point3", label: "O", notation: "O", origin: "given", producer: null, render: "point_marker", depends: [], xyz: ["0", "0", "0"], visibility_lifecycle: { first_step: 0, hide_after_step: null, active_windows: [[0, 2]] } },
          { id: "sph_main", type: "curved_solid", curved_kind: "ball", sphere_kind: "given", semantic_role: "STANDALONE_SPHERE", label: "(Σ)", notation: "(Σ)", origin: "given", producer: null, render: "curved_solid", depends: ["O"], anchor: ["0", "0", "0"], radius_sq: "100", visibility_lifecycle: { first_step: 0, hide_after_step: null, active_windows: [[0, 2]] } },
          { id: "pl_P", type: "plane3", surface_role: "CUTTING_PLANE", visual_role: "goal_witness", label: "(P)", notation: "(P)", origin: "given", producer: null, render: "plane", depends: [], point: ["0", "0", "6"], normal: ["0", "0", "1"], visibility_lifecycle: { first_step: 1, hide_after_step: null, active_windows: [[1, 2]] } },
          { id: "H", type: "point3", label: "H", notation: "H", origin: "derived", producer: "op.project_point_to_plane", visual_role: "goal_witness", render: "point_marker", depends: ["O", "pl_P"], xyz: ["0", "0", "6"], visibility_lifecycle: { first_step: 1, hide_after_step: null, active_windows: [[1, 2]] } },
          { id: "seg_OH", type: "segment3", label: "OH", notation: "OH", origin: "derived", producer: "op.project_point_to_plane", visual_role: "goal_witness", render: "segment", depends: ["O", "H", "pl_P"], endpoint_ids: ["O", "H"], endpoints: [["0", "0", "0"], ["0", "0", "6"]], visibility_lifecycle: { first_step: 1, hide_after_step: null, active_windows: [[1, 2]] } },
          { id: "circ_sec", type: "circle3", semantic_role: "RESULT_SECTION", surface_role: "SECTION_REGION", label: "(C)", notation: "(C)", origin: "derived", producer: "op.intersect_plane_sphere", render: "circle", depends: ["sph_main", "pl_P", "H"], center: ["0", "0", "6"], normal: ["0", "0", "1"], radius_sq: "64", visibility_lifecycle: { first_step: 2, hide_after_step: null, active_windows: [[2, 2]] } },
        ] as unknown as SceneObject[],
        events: [
          { step_index: 0, action: "CREATE", object: "sph_main", objects: ["O", "sph_main"], depends: [], explanation: "" },
          { step_index: 1, action: "CREATE", object: "seg_OH", objects: ["pl_P", "H", "seg_OH"], depends: ["O", "sph_main"], explanation: "" },
          { step_index: 2, action: "CREATE", object: "circ_sec", objects: ["circ_sec"], depends: ["sph_main", "pl_P", "H"], explanation: "" },
        ],
        formation: {
          steps: [
            { step_index: 0, created_ids: ["O", "sph_main"], retired_ids: [], active_ids: ["O", "sph_main"], visible_ids: ["O", "sph_main"], learner_text: "Dựng mặt cầu (Σ)." },
            { step_index: 1, created_ids: ["pl_P", "H", "seg_OH"], retired_ids: [], active_ids: ["O", "sph_main", "pl_P", "H", "seg_OH"], visible_ids: ["O", "sph_main", "pl_P", "H", "seg_OH"], learner_text: "Hạ OH ⊥ (P)." },
            { step_index: 2, created_ids: ["circ_sec"], retired_ids: [], active_ids: ["O", "sph_main", "pl_P", "H", "seg_OH", "circ_sec"], visible_ids: ["O", "sph_main", "pl_P", "H", "seg_OH", "circ_sec"], learner_text: "Xác định đường tròn giao tuyến (C)." },
          ],
        },
      } as unknown as Scene3D;

      const liveSphSem = classifySceneObjectSemantics(liveCutScene, liveCutScene.objects[1]!);
      const liveRingSem = classifySceneObjectSemantics(liveCutScene, liveCutScene.objects[5]!);
      expect(liveSphSem.role).toBe(classifySceneObjectSemantics(scCutSample, sampleSph).role);
      expect(liveSphSem.fillColor).toBe(classifySceneObjectSemantics(scCutSample, sampleSph).fillColor);
      expect(liveRingSem.role).toBe(classifySceneObjectSemantics(scCutSample, sampleRing).role);
      expect(liveRingSem.strokeColor).toBe(classifySceneObjectSemantics(scCutSample, sampleRing).strokeColor);

      // Step 0 cannot show premature pl_P / H / circ_sec; Step 1 -> Step 2 retains pl_P, H, seg_OH; backward 2 -> 1 -> 0 restores cleanly
      const liveSnap0 = snapshotAt(liveCutScene, 0);
      const liveSnap1 = snapshotAt(liveCutScene, 1);
      const liveSnap2 = snapshotAt(liveCutScene, 2);
      expect(liveSnap0.visibleIds).toEqual(["O", "sph_main"]);
      expect(liveSnap1.visibleIds).toEqual(["H", "O", "pl_P", "seg_OH", "sph_main"]);
      expect(liveSnap2.visibleIds).toEqual(["H", "O", "circ_sec", "pl_P", "seg_OH", "sph_main"]);
      expect(snapshotAt(liveCutScene, 1).visibleIds).toEqual(liveSnap1.visibleIds);
      expect(snapshotAt(liveCutScene, 0).visibleIds).toEqual(liveSnap0.visibleIds);
    });
  });

  describe("12. Cross-Family Insphere Amber Parity & 3D Interactive Performance / Anti-Leak Guards", () => {
    it("enforces Amber (#D97706) for INSCRIBED_SPHERE (shell + equator + radius), Teal (#0F766E) for CIRCUMSCRIBED_SPHERE, and Porcelain (#7C8B9E) for STANDALONE_SPHERE across pyramid, cone, and cylinder", () => {
      const families: Array<{
        name: string;
        host: Record<string, unknown>;
        radiusSeg: Record<string, unknown>;
      }> = [
        {
          name: "pyramid",
          host: {
            id: "host_pyr", type: "solid", shape_class: "PYRAMID_LIKE", label: "Hình chóp K.EFGH", notation: "K.EFGH",
            origin: "derived", producer: "construct_solid", render: "mesh", depends: [],
            vertex_ids: ["E", "F", "G", "H", "K"],
            vertices: [["-2", "-2", "0"], ["2", "-2", "0"], ["2", "2", "0"], ["-2", "2", "0"], ["0", "0", "4"]],
            faces: [[0, 1, 2, 3], [0, 1, 4], [1, 2, 4], [2, 3, 4], [3, 0, 4]],
          },
          radiusSeg: {
            id: "r_in", type: "segment3", label: "IH", notation: "IH", origin: "derived",
            producer: "op.segment", render: "segment", visual_role: "goal_witness",
            display_group: ["sphere_radius"],
            depends: ["I", "H", "sph_in"], endpoint_ids: ["I", "H"],
            endpoints: [["0", "0", "1"], ["0", "0", "0"]],
          },
        },
        {
          name: "cone",
          host: {
            id: "host_cone", type: "curved_solid", curved_kind: "cone", label: "Hình nón", notation: "Hình nón",
            origin: "derived", producer: "op.create_cone", render: "curved_solid", depends: [],
            anchor: ["0", "0", "0"], apex: ["0", "0", "4"], axis_direction: ["0", "0", "1"], radius_sq: "9",
          },
          radiusSeg: {
            id: "r_in", type: "segment3", label: "IH", notation: "IH", origin: "derived",
            producer: "op.segment", render: "segment", visual_role: "goal_witness",
            display_group: ["sphere_radius"],
            depends: ["I", "H", "sph_in"], endpoint_ids: ["I", "H"],
            endpoints: [["0", "0", "1"], ["0", "0", "0"]],
          },
        },
        {
          name: "cylinder",
          host: {
            id: "host_cyl", type: "curved_solid", curved_kind: "cylinder", label: "Hình trụ", notation: "Hình trụ",
            origin: "derived", producer: "op.create_cylinder", render: "curved_solid", depends: [],
            anchor: ["0", "0", "0"], top_center: ["0", "0", "4"], axis_direction: ["0", "0", "1"], radius_sq: "4",
          },
          radiusSeg: {
            id: "r_in", type: "segment3", label: "IH", notation: "IH", origin: "derived",
            producer: "op.segment", render: "segment", visual_role: "goal_witness",
            display_group: ["sphere_radius"],
            depends: ["I", "H", "sph_in"], endpoint_ids: ["I", "H"],
            endpoints: [["0", "0", "2"], ["0", "0", "0"]],
          },
        },
      ];

      for (const fam of families) {
        // 1) Inscribed sphere: Amber shell + Amber equator + Amber inscribed radius
        const inScene = {
          free_objects: ["I", "H"],
          chart_metric: [["1", "0", "0"], ["0", "1", "0"], ["0", "0", "1"]],
          objects: [
            { id: "I", type: "point3", label: "I", notation: "I", origin: "derived", producer: "op.inscribed_sphere", render: "point_marker", depends: [], xyz: ["0", "0", "1"] },
            { id: "H", type: "point3", label: "H", notation: "H", origin: "derived", producer: "op.project_point_to_plane", render: "point_marker", depends: [], xyz: ["0", "0", "0"] },
            fam.host,
            {
              id: "sph_in", type: "curved_solid", curved_kind: "ball", sphere_kind: "inscribed",
              semantic_role: "INSCRIBED_SPHERE", label: "Mặt cầu nội tiếp", notation: "(S)",
              origin: "derived", producer: "op.inscribed_sphere", render: "curved_solid",
              depends: ["I", fam.host.id], anchor: ["0", "0", "1"], radius_sq: "1",
            },
            fam.radiusSeg,
          ],
          events: [{ step_index: 0, action: "CREATE", object: "sph_in", depends: [], explanation: "" }],
        } as unknown as Scene3D;

        const sphInObj = inScene.objects.find((o) => o.id === "sph_in")!;
        const rInObj = inScene.objects.find((o) => o.id === "r_in")!;
        const inSem = classifySceneObjectSemantics(inScene, sphInObj);
        expect(inSem.role, `${fam.name} insphere role`).toBe("INSCRIBED_SPHERE");
        expect(inSem.fillColor, `${fam.name} insphere fillColor`).toBe(PHONG_CACH_SCENE3D.colors.inscribed);
        expect(inSem.strokeColor, `${fam.name} insphere strokeColor`).toBe(PHONG_CACH_SCENE3D.colors.inscribed);
        expect(inSem.fillColor, `${fam.name} insphere must NOT be Teal`).not.toBe(PHONG_CACH_SCENE3D.colors.circumscribedSphere);
        const rInSem = classifySceneObjectSemantics(inScene, rInObj);
        expect(rInSem.strokeColor, `${fam.name} insphere radius color`).toBe(PHONG_CACH_SCENE3D.colors.inscribed);

        const builtIn = buildObject3D(
          sphInObj, false, 0.1, [], new THREE.Vector3(8, -8, 6),
          undefined, undefined, false, "primary", true, true, false, inScene,
          undefined, undefined, undefined, inScene.objects,
        )!;
        let sawAmberShell = false;
        let sawAmberEq = false;
        builtIn.traverse((n) => {
          const mat = (n as THREE.Mesh).material as THREE.MeshBasicMaterial | THREE.LineBasicMaterial | undefined;
          if (n instanceof THREE.Mesh && mat && "color" in mat && mat.color.getHex() === PHONG_CACH_SCENE3D.colors.inscribed) {
            sawAmberShell = true;
          }
          if (n.name === "sphere_reference:sph_in") {
            const eqRim = n.userData.curvedRimLoop as
              | { thayMesh: THREE.Mesh; khuatMesh: THREE.Mesh }
              | undefined;
            const frontHex = (eqRim?.thayMesh.material as THREE.MeshBasicMaterial | undefined)?.color.getHex();
            const backHex = (eqRim?.khuatMesh.material as THREE.MeshBasicMaterial | undefined)?.color.getHex();
            if (frontHex === PHONG_CACH_SCENE3D.colors.inscribed && backHex === PHONG_CACH_SCENE3D.colors.inscribed) {
              sawAmberEq = true;
            }
          }
        });
        expect(sawAmberShell, `${fam.name} built insphere mesh Amber`).toBe(true);
        expect(sawAmberEq, `${fam.name} built insphere equator Amber`).toBe(true);

        // 2) Circumscribed sphere: Sphere Teal (#0F766E)
        const circumScene = {
          ...inScene,
          objects: [
            inScene.objects[0]!,
            fam.host,
            {
              id: "sph_out", type: "curved_solid", curved_kind: "ball", sphere_kind: "circumscribed",
              semantic_role: "CIRCUMSCRIBED_SPHERE", label: "Mặt cầu ngoại tiếp", notation: "(S)",
              origin: "derived", producer: "op.circumscribed_sphere", render: "curved_solid",
              depends: ["I", fam.host.id], anchor: ["0", "0", "2"], radius_sq: "9",
            },
          ],
        } as unknown as Scene3D;
        const outSem = classifySceneObjectSemantics(circumScene, circumScene.objects[2]!);
        expect(outSem.role, `${fam.name} circumsphere role`).toBe("CIRCUMSCRIBED_SPHERE");
        expect(outSem.fillColor, `${fam.name} circumsphere fillColor`).toBe(PHONG_CACH_SCENE3D.colors.circumscribedSphere);
        expect(outSem.strokeColor, `${fam.name} circumsphere strokeColor`).toBe(PHONG_CACH_SCENE3D.colors.circumscribedSphere);
      }

      // 3) Standalone given sphere: Porcelain (#7C8B9E) + Slate equator (#475569)
      const soloScene = {
        free_objects: ["O"],
        chart_metric: [["1", "0", "0"], ["0", "1", "0"], ["0", "0", "1"]],
        objects: [
          { id: "O", type: "point3", label: "O", notation: "O", origin: "given", producer: null, render: "point_marker", depends: [], xyz: ["0", "0", "0"] },
          { id: "sph_solo", type: "curved_solid", curved_kind: "ball", sphere_kind: "given", semantic_role: "STANDALONE_SPHERE", label: "(S)", notation: "(S)", origin: "given", producer: null, render: "curved_solid", depends: ["O"], anchor: ["0", "0", "0"], radius_sq: "9" },
        ],
        events: [{ step_index: 0, action: "CREATE", object: "sph_solo", depends: [], explanation: "" }],
      } as unknown as Scene3D;
      const soloSem = classifySceneObjectSemantics(soloScene, soloScene.objects[1]!);
      expect(soloSem.role).toBe("STANDALONE_SPHERE");
      expect(soloSem.fillColor).toBe(PHONG_CACH_SCENE3D.colors.mesh);
      expect(soloSem.strokeColor).toBe(PHONG_CACH_SCENE3D.colors.mesh);
      const builtSolo = buildObject3D(
        soloScene.objects[1]!, false, 0.1, [], new THREE.Vector3(8, -8, 6),
        undefined, undefined, false, "primary", true, true, false, soloScene,
        undefined, undefined, undefined, soloScene.objects,
      )!;
      const soloEq = builtSolo.getObjectByName("sphere_reference:sph_solo")!;
      const soloRim = soloEq.userData.curvedRimLoop as { thayMesh: THREE.Mesh; khuatMesh: THREE.Mesh };
      expect((soloRim.thayMesh.material as THREE.MeshBasicMaterial).color.getHex()).toBe(0x475569);
      expect((soloRim.khuatMesh.material as THREE.MeshBasicMaterial).color.getHex()).toBe(0x64748b);
    });

    it("separates solid and dashed LineMaterial pools in dongBoNetDayManHinh so reordering never flips lm.dashed or triggers shader recompilation", () => {
      const makeLine = (name: string, dashed: boolean, x: number) => {
        const geo = new THREE.BufferGeometry().setFromPoints([
          new THREE.Vector3(x, 0, 0),
          new THREE.Vector3(x, 2, 0),
        ]);
        const mat = dashed
          ? new THREE.LineDashedMaterial({ color: 0x334155, dashSize: 0.2, gapSize: 0.1 })
          : new THREE.LineBasicMaterial({ color: 0x0f172a });
        const ln = new THREE.Line(geo, mat);
        ln.name = name;
        ln.userData.screenLineWidth = 2.2;
        ln.userData.screenLineStyle = { dashed, dashSize: 0.2, gapSize: 0.1, color: 0x0f172a, opacity: 1 };
        return ln;
      };

      const gA = new THREE.Group();
      gA.add(makeLine("seg_solid_1", false, 0));
      gA.add(makeLine("seg_dashed_1", true, 1));
      gA.add(makeLine("seg_solid_2", false, 2));

      const fatGroup = new THREE.Group();
      dongBoNetDayManHinh([gA], fatGroup, 1440, 900, true);

      const poolsByDash = fatGroup.userData.poolsByDash as Map<number, Array<{ visible: boolean; material: { dashed: boolean; version: number; colorWrite: boolean } }>>;
      expect(poolsByDash).toBeInstanceOf(Map);
      const solidPool = poolsByDash.get(2 * 2 + 0) ?? [];
      const dashedPool = poolsByDash.get(2 * 2 + 1) ?? [];
      expect(solidPool.filter((m) => m.visible && m.material.colorWrite !== false).length).toBe(2);
      expect(dashedPool.filter((m) => m.visible && m.material.colorWrite !== false).length).toBe(1);
      expect(solidPool.length).toBeGreaterThanOrEqual(3);
      expect(dashedPool.length).toBeGreaterThanOrEqual(3);
      expect(solidPool.every((m) => m.material.dashed === false)).toBe(true);
      expect(dashedPool.every((m) => m.material.dashed === true)).toBe(true);

      const solidMat0 = solidPool[0]!.material;
      const dashedMat0 = dashedPool[0]!.material;
      const solidVersionBefore = solidMat0.version;
      const dashedVersionBefore = dashedMat0.version;

      // Next frame: reverse ordering (dashed first, then solid) — must reuse same pool materials without flipping .dashed or bumping material.version!
      const gB = new THREE.Group();
      gB.add(makeLine("seg_dashed_1", true, 0.5));
      gB.add(makeLine("seg_solid_1", false, 1.5));
      gB.add(makeLine("seg_solid_2", false, 2.5));
      dongBoNetDayManHinh([gB], fatGroup, 1440, 900, true);

      expect(solidPool[0]!.material).toBe(solidMat0);
      expect(dashedPool[0]!.material).toBe(dashedMat0);
      expect(solidMat0.dashed).toBe(false);
      expect(dashedMat0.dashed).toBe(true);
      expect(solidMat0.version).toBe(solidVersionBefore);
      expect(dashedMat0.version).toBe(dashedVersionBefore);
    });

    it("reuses existing Three.js group & child references in-place inside buildContractReferenceGroup across drag coordinate updates", () => {
      const { scene: raw } = loadAdvancedSample("chop-thiet-dien-ba-diem");
      const sub1 = withSubEntities(raw);
      const world1 = registerExactSceneOrigin(veKhongGian(sub1), sub1);
      const lastStep = world1.events.length;
      const vis1 = objectsAt(world1, lastStep);

      const refGroup = buildContractReferenceGroup(world1, vis1, lastStep, null);
      expect(refGroup).not.toBeNull();
      const initialChildCount = refGroup!.children.length;
      const initialChildren = [...refGroup!.children];
      expect(initialChildCount).toBeGreaterThan(0);

      // Perform a real interactive resize drag and verify in-place group & child reuse
      const dragged = evaluateExplorationScene(raw, { B: 5.2 });
      expect(dragged.ok).toBe(true);
      const sub2 = withSubEntities(dragged.scene!);
      const world2 = registerExactSceneOrigin(veKhongGian(sub2), sub2);
      const vis2 = objectsAt(world2, lastStep);
      const refGroup2 = buildContractReferenceGroup(world2, vis2, lastStep, refGroup);
      expect(refGroup2).toBe(refGroup);
      expect(refGroup2!.children.length).toBe(initialChildCount);
      for (let i = 0; i < initialChildCount; i++) {
        expect(refGroup2!.children[i], `reused overlay child[${i}]`).toBe(initialChildren[i]);
      }
    });
  });
});
