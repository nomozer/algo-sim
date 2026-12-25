import fs from "node:fs";
import path from "node:path";
import { describe, expect, it } from "vitest";
import { renderToString } from "react-dom/server";
import * as THREE from "three";
import samplesData from "../../../data/geometry-samples.json";
import advancedSamplesData from "../../../data/advanced-geometry-samples.json";
import circumFixture from "./scene3d-circumsphere-fixture.json";
import sphereFoundationFixture from "./scene3d-sphere-foundation-fixture.json";
import inCircumFixtures from "./scene3d-inscribed-circumscribed-fixtures.json";
import supplementalArchetypes from "./scene3d-regression-archetypes-fixtures.json";
import { OrbitControls } from "three/examples/jsm/controls/OrbitControls.js";
import {
  anchorOfGeometryStep,
  attachHybridViewToScene,
  certifiedHybridGivenDimensions,
  diemHuuHan,
  geometryStepCount,
  geometryTimeline,
  isObjectActiveAtStepByContract,
  moRongDaGiacMatPhang,
  daGiacMatPhang,
  objectsAt,
  toNumber,
  toVec3,
  type Scene3D,
  type SceneObject,
} from "./scene3d-model";
import { kyHieuDiem } from "./scene3d-presentation";
import { DICH_CANH_PX, DICH_DIEM_PX } from "./pick-target";
import { PHONG_CACH_SCENE3D } from "./scene3d-roles";
import { chonHuongNhin } from "./scene3d-camera";
import { auxiliaryHiddenAt, implicitMidpointHostSegmentsAt } from "./scene3d-auxiliary";
import { diemTaiDinhThietDien, entitiesPresentAt, withSubEntities } from "./scene3d-subentities";
import { dongBoNetDayManHinh } from "./scene3d-edge-visibility";
import {
  buildObject3D,
  chonCuThe,
  datCoDauDinh,
  datKhungNhin,
  dungTrucOxyzSuPham,
  toSangCanhChuan,
  updateCanonicalEdgeVisibility,
  vatDungGoc,
} from "./scene3d-view";
import { veKhongGian } from "./scene3d-chart";
import { AxoWorkspaceV62 } from "../../../components/SimulationWorkspace";
import { angleConstructionsAt } from "./scene3d-angle-construction";
import {
  buildContractReferenceGroup,
  buildPedagogicalConstructionPlan,
  buildVerifiedObjectTooltip,
  cauTrucSuPham,
  classifyCircleSemanticRole,
  classifySceneObjectSemantics,
  classifySphereSemanticRole,
  compactPlaneAnchorPoints,
  computeStepHighlightTargets,
  formatCycleNotation,
  isCertifiedGivenSceneObject,
  isCertifiedPerpendicularLinearObject,
  isPrimarySpatialLine,
  buildPedagogicalStepNarration,
  isStudiedSpatialLineOrSegment,
  modulateSemanticColor,
  pedagogicalStepList,
  planeSolidEdgeIntersections,
  resolveAdaptivePlaneVisualization,
  resolveCertifiedRightAngleMarkers,
  resolveEffectiveHiddenAux,
  resolveLineDisplaySpan,
  resolvePlaneSectionVisibility,
  resolveSolidFaceDuplicateCarrierPolygons,
  resolveSphereReferenceGreatCirclePolicy,
  resolveStepVisualRoles,
  resolveVerifiedAngleArcs,
  shouldShowSphereReferenceEquator,
  ungroundedFreePointIdsAt,
} from "./scene3d-semantic-policy";

type SampleItem = {
  id: string;
  title: string;
  envelope: {
    description: string;
    scene3d: Scene3D;
  };
};

const SAMPLES = ((samplesData as unknown as { samples?: SampleItem[]; items?: SampleItem[] }).samples
  ?? (samplesData as unknown as { items?: SampleItem[] }).items
  ?? []) as SampleItem[];

function sampleById(id: string): SampleItem {
  const found = SAMPLES.find((s) => s.id === id);
  if (!found) throw new Error(`Missing geometry sample: ${id}`);
  return found;
}

function sceneOf(id: string): Scene3D {
  return structuredClone(sampleById(id).envelope.scene3d);
}

function hslDeg(hex: number): { h: number; s: number; l: number } {
  const out = { h: 0, s: 0, l: 0 };
  new THREE.Color(hex).getHSL(out, THREE.SRGBColorSpace);
  return { h: out.h * 360, s: out.s, l: out.l };
}

function hueDistanceDeg(aHex: number, bHex: number): number {
  const a = hslDeg(aHex);
  const b = hslDeg(bHex);
  if (a.s < 0.05 && b.s < 0.05) return 0;
  const diff = Math.abs(a.h - b.h) % 360;
  return diff > 180 ? 360 - diff : diff;
}

describe("Scene3D Semantic Visualization Policy — Standardized Roles & HTML Reference Palette", () => {
  it("keeps the Owner palette on the one colour source the renderer reads", () => {
    expect(PHONG_CACH_SCENE3D.colors).toMatchObject({
      canh: 0x1e293b,
      hiddenEdge: 0x64748b,
      mesh: 0x7c8b9e,
      polygon: 0xc85a32,
      sectionOutline: 0xc85a32,
      surface: 0x6d28d9,
      inscribed: 0xd97706,
      circumscribedCircle: 0x2563eb,
      circumscribedSphere: 0x0f766e,
      line: 0x0f766e,
    });
  });

  it("classifies unseen synthetic scenes purely from verified geometric contract without ID or label hardcoding, and preserves semantic hue on hover & selection", () => {
    const syntheticScene: Scene3D = {
      free_objects: ["v_alpha", "v_beta", "v_gamma", "v_apex"],
      objects: [
        { id: "v_alpha", label: "P1", notation: "X1", type: "point3", render: "point_marker", origin: "free", depends: [], xyz: ["0", "0", "0"] },
        { id: "v_beta", label: "P2", notation: "X2", type: "point3", render: "point_marker", origin: "free", depends: [], xyz: ["4", "0", "0"] },
        { id: "v_gamma", label: "P3", notation: "X3", type: "point3", render: "point_marker", origin: "free", depends: [], xyz: ["0", "4", "0"] },
        { id: "v_apex", label: "P4", notation: "X4", type: "point3", render: "point_marker", origin: "free", depends: [], xyz: ["0", "0", "5"] },
        {
          id: "mystery_body_99",
          label: "Khối bất kỳ",
          type: "solid",
          render: "mesh",
          origin: "derived",
          depends: ["v_alpha", "v_beta", "v_gamma", "v_apex"],
          vertex_ids: ["v_alpha", "v_beta", "v_gamma", "v_apex"],
          vertices: [["0", "0", "0"], ["4", "0", "0"], ["0", "4", "0"], ["0", "0", "5"]],
          faces: [[0, 1, 2], [0, 1, 3], [1, 2, 3], [2, 0, 3]],
        },
        {
          id: "ref_tri_helper",
          label: "Tam giác phụ giải thích",
          type: "polygon3",
          render: "polygon",
          origin: "derived",
          surface_role: "AUXILIARY_SURFACE",
          formation_roles: ["CONSTRUCT_AUXILIARY_GEOMETRY"],
          display_group: ["construction"],
          depends: ["v_alpha", "v_beta", "v_apex"],
          polygon: [["0", "0", "0"], ["4", "0", "0"], ["0", "0", "5"]],
        },
        {
          id: "cut_plane_z2",
          label: "Mặt cắt ngang",
          type: "plane3",
          render: "surface",
          origin: "derived",
          surface_role: "CUTTING_PLANE",
          formation_roles: ["CONSTRUCT_CUTTING_OBJECT"],
          depends: [],
          point: ["0", "0", "2"],
          normal: ["0", "0", "1"],
        },
        {
          id: "true_cut_poly",
          label: "Thiết diện kết quả",
          type: "section",
          render: "polygon",
          origin: "derived",
          surface_role: "SECTION_REGION",
          formation_roles: ["PRODUCE_SECTION_RESULT"],
          display_group: ["construction", "target"],
          depends: ["mystery_body_99", "cut_plane_z2"],
          polygon: [["0", "0", "2"], ["12/5", "0", "2"], ["0", "12/5", "2"]],
          closed: true,
          fill_visible: true,
        },
      ] as unknown as SceneObject[],
      events: [
        { step_index: 0, action: "CREATE", object: "mystery_body_99", depends: [], explanation: "" },
        { step_index: 1, action: "CREATE", object: "ref_tri_helper", depends: [], explanation: "" },
        { step_index: 2, action: "CREATE", object: "cut_plane_z2", depends: [], explanation: "" },
        { step_index: 3, action: "CREATE", object: "true_cut_poly", depends: [], explanation: "" },
      ],
    };

    const helperSem = classifySceneObjectSemantics(syntheticScene, syntheticScene.objects[5], 3, null);
    const resultSem = classifySceneObjectSemantics(syntheticScene, syntheticScene.objects[7], 3, null);
    expect(resultSem.role).toBe("RESULT_SECTION");
    expect(resultSem.fillColor).toBe(0xc85a32);
    expect(helperSem.epistemicStatus).toBe("auxiliary");
    expect(helperSem.fillColor).toBe(0x0f766e);

    const coneScene = sceneOf("non-thiet-dien-truc");
    const td = coneScene.objects.find((o) => o.id === "td")!;
    const tdSem = classifySceneObjectSemantics(coneScene, td, coneScene.events.length - 1, null);
    expect(tdSem.role).toBe("RESULT_SECTION");
    expect(tdSem.epistemicStatus).toBe("constructed_result");
    expect(tdSem.fillColor).toBe(0xc85a32);
    expect(tdSem.strokeColor).toBe(0xc85a32);

    // Hovering or selecting SAB MUST preserve its RESULT_SECTION terracotta hue (never turning teal 0x0f766e or cobalt 0x2563eb)
    const tdHover = classifySceneObjectSemantics(coneScene, td, coneScene.events.length - 1, null, "td");
    expect(tdHover.role).toBe("RESULT_SECTION");
    expect(tdHover.fillColor).toBe(0xc85a32);
    expect(tdHover.strokeColor).not.toBe(0x0f766e);
    expect(tdHover.strokeColor).not.toBe(0x2563eb);
    expect(hueDistanceDeg(tdHover.strokeColor, 0xc85a32)).toBeLessThan(2);

    const tdSelected = classifySceneObjectSemantics(coneScene, td, coneScene.events.length - 1, "td", null);
    expect(tdSelected.role).toBe("RESULT_SECTION");
    expect(tdSelected.fillColor).toBe(0xc85a32);
    expect(tdSelected.strokeColor).not.toBe(0x0f766e);
    expect(tdSelected.strokeColor).not.toBe(0x2563eb);
    expect(hueDistanceDeg(tdSelected.strokeColor, 0xc85a32)).toBeLessThan(2);
  });

  it("preserves semantic mathematical hue on hover, click/selection, and background context across all colored geometric roles", () => {
    const paletteRoles = [0xc85a32, 0xd97706, 0x2563eb, 0x6d28d9, 0x0f766e, 0x1e293b];
    for (const baseHex of paletteRoles) {
      for (const state of ["neutral", "hover", "selected", "context"] as const) {
        const modulated = modulateSemanticColor(baseHex, state);
        expect(hueDistanceDeg(modulated, baseHex)).toBeLessThan(2);
      }
    }
  });
});

describe("Inscribed & Circumscribed Circles and Spheres — 5 Distinct Sphere Roles & Contextual Circle Occlusion", () => {
  it("classifies and renders base inscribed (#D97706) and circumscribed (#2563EB) circles with exact camera occlusion and zero fake spheres", () => {
    const circleScene = structuredClone(inCircumFixtures.base_circles_square_pyramid.scene3d) as unknown as Scene3D;
    const chop = circleScene.objects.find((o) => o.id === "chop")!;
    const cIn = circleScene.objects.find((o) => o.id === "c_in")!;
    const cOut = circleScene.objects.find((o) => o.id === "c_out")!;
    const pts = circleScene.objects.filter((o) => o.xyz).map((o) => toVec3(o.xyz!));

    expect(classifyCircleSemanticRole(circleScene, cIn)).toBe("INSCRIBED_CIRCLE");
    expect(classifyCircleSemanticRole(circleScene, cOut)).toBe("CIRCUMSCRIBED_CIRCLE");

    const root = new THREE.Group();
    const builtSolid = buildObject3D(chop, false, undefined, pts, undefined, undefined, undefined, false, "primary", true, true, false, circleScene)!;
    const builtIn = buildObject3D(cIn, false, undefined, pts, undefined, undefined, undefined, false, "primary", true, true, false, circleScene)!;
    const builtOut = buildObject3D(cOut, false, undefined, pts, undefined, undefined, undefined, false, "primary", true, true, false, circleScene)!;
    root.add(builtSolid, builtIn, builtOut);

    // Neither circle spawns any sphere geometry or silhouette
    let hasSphereGeo = false;
    for (const node of [builtIn, builtOut]) {
      node.traverse((ch) => {
        if (ch.name.startsWith("sphere_silhouette:") || ch.name.startsWith("sphere_reference:")) hasSphereGeo = true;
      });
    }
    expect(hasSphereGeo).toBe(false);

    // Inscribed circle has amber #D97706 stroke & subtle 0.08 fill; Circumscribed circle has cobalt #2563EB stroke & NO fill
    const inRim = builtIn.userData.curvedRimLoop;
    const outRim = builtOut.userData.curvedRimLoop;
    expect((inRim.thayMesh.material as THREE.MeshBasicMaterial).color.getHex()).toBe(0xd97706);
    const inFill = builtIn.children.find((c) => c.name.endsWith(":c_in")) as THREE.Mesh | undefined;
    expect(inFill).toBeDefined();
    expect((inFill!.material as THREE.MeshBasicMaterial).color.getHex()).toBe(0xd97706);
    expect((inFill!.material as THREE.MeshBasicMaterial).opacity).toBeCloseTo(0.08, 3);

    expect((outRim.thayMesh.material as THREE.MeshBasicMaterial).color.getHex()).toBe(0x2563eb);
    const outFill = builtOut.children.find((c) => c.name.endsWith(":c_out"));
    expect(outFill).toBeUndefined();

    // Camera ABOVE pyramid (z = 6): inscribed circle on bottom base is occluded (dashed), while circumscribed circle has BOTH visible outer arcs and hidden inner arcs!
    const camAbove = new THREE.PerspectiveCamera(45, 16 / 10, 0.1, 200);
    camAbove.up.set(0, 0, 1);
    camAbove.position.set(7, -6, 5);
    camAbove.lookAt(0, 0, 1);
    camAbove.updateMatrixWorld();
    updateCanonicalEdgeVisibility(root, camAbove);

    expect(inRim.thayNet.geometry.drawRange.count).toBe(0);
    expect(inRim.khuatNet.geometry.drawRange.count).toBeGreaterThan(0);
    expect(outRim.thayNet.geometry.drawRange.count).toBeGreaterThan(0);
    expect(outRim.khuatNet.geometry.drawRange.count).toBeGreaterThan(0);

    // Camera BELOW pyramid base (z = -6): base faces camera directly -> inscribed circle becomes visible solid!
    const camBelow = new THREE.PerspectiveCamera(45, 16 / 10, 0.1, 200);
    camBelow.up.set(0, 0, 1);
    camBelow.position.set(5, -5, -6);
    camBelow.lookAt(0, 0, 0);
    camBelow.updateMatrixWorld();
    updateCanonicalEdgeVisibility(root, camBelow);

    expect(inRim.thayNet.geometry.drawRange.count).toBeGreaterThan(0);
    expect(inRim.khuatNet.geometry.drawRange.count).toBe(0);

    // Hover & selection preserve amber (#D97706) and cobalt (#2563EB) hues
    const builtInHover = buildObject3D(cIn, "hover", undefined, pts, undefined, undefined, undefined, false, "primary", true, true, false, circleScene)!;
    const builtOutSel = buildObject3D(cOut, "dich", undefined, pts, undefined, undefined, undefined, false, "primary", true, true, false, circleScene)!;
    expect(hueDistanceDeg((builtInHover.userData.curvedRimLoop.thayMesh.material as THREE.MeshBasicMaterial).color.getHex(), 0xd97706)).toBeLessThan(2);
    expect(hueDistanceDeg((builtOutSel.userData.curvedRimLoop.thayMesh.material as THREE.MeshBasicMaterial).color.getHex(), 0x2563eb)).toBeLessThan(2);
  });

  it("distinguishes all 5 sphere-related roles: standalone sphere, inscribed sphere, circumscribed sphere, non-authoritative equator, and plane-sphere section circle", () => {
    // 1 & 4. Standalone sphere (cau-the-tich): neutral Porcelain shell #7C8B9E (opacity 0.12 for standalone solid), NO artificial black silhouette stroke, + non-authoritative slate equator
    const standaloneScene = sceneOf("cau-the-tich");
    const standaloneBall = standaloneScene.objects.find((o) => o.id === "cau")!;
    expect(classifySphereSemanticRole(standaloneScene, standaloneBall)).toBe("STANDALONE_SPHERE");
    const builtStandalone = buildObject3D(standaloneBall, false, undefined, [], undefined, undefined, undefined, false, "primary", true, true, false, standaloneScene)!;
    expect(builtStandalone.getObjectByName("sphere_silhouette:cau")).toBeUndefined();
    const shellStandalone = builtStandalone.children.find((c) => (c as THREE.Mesh).isMesh && c.userData?.voKhoi) as THREE.Mesh;
    expect((shellStandalone.material as THREE.MeshBasicMaterial).color.getHex()).toBe(0x7c8b9e);
    expect((shellStandalone.material as THREE.MeshBasicMaterial).opacity).toBeCloseTo(0.12, 3);
    const eqStandalone = builtStandalone.getObjectByName("sphere_reference:cau")!;
    expect(eqStandalone).toBeDefined();
    expect(eqStandalone.userData.presentationReference?.authoritative).toBe(false);
    expect(standaloneScene.free_objects).not.toContain("sphere_reference:cau");

    // 2. Inscribed sphere (insphere_square_pyramid): official Amber #D97706 (distinct from circumsphere teal #0F766E),
    // NO black silhouette, real 3D front-solid / back-dashed amber equator
    const inSphereScene = structuredClone(inCircumFixtures.insphere_square_pyramid.scene3d) as unknown as Scene3D;
    const chopIn = inSphereScene.objects.find((o) => o.id === "chop")!;
    const cauNoi = inSphereScene.objects.find((o) => o.id === "cau_noi")!;
    expect(classifySphereSemanticRole(inSphereScene, cauNoi)).toBe("INSCRIBED_SPHERE");

    const rootIn = new THREE.Group();
    const builtChopIn = buildObject3D(chopIn, false, undefined, [], undefined, undefined, undefined, false, "primary", true, true, false, inSphereScene)!;
    const builtCauNoi = buildObject3D(cauNoi, false, undefined, [], undefined, undefined, undefined, false, "primary", true, true, false, inSphereScene)!;
    rootIn.add(builtChopIn, builtCauNoi);

    expect(builtCauNoi.getObjectByName("sphere_silhouette:cau_noi")).toBeUndefined();
    const shellIn = builtCauNoi.children.find((c) => (c as THREE.Mesh).isMesh && c.userData?.voKhoi) as THREE.Mesh;
    expect((shellIn.material as THREE.MeshBasicMaterial).color.getHex()).toBe(0xd97706);
    expect((shellIn.material as THREE.MeshBasicMaterial).opacity).toBeCloseTo(0.16, 2);

    const cam = new THREE.PerspectiveCamera(45, 16 / 10, 0.1, 200);
    cam.up.set(0, 0, 1);
    cam.position.set(8, -7, 5);
    cam.lookAt(0, 0, 1.5);
    cam.updateMatrixWorld();
    updateCanonicalEdgeVisibility(rootIn, cam);

    const eqIn = builtCauNoi.getObjectByName("sphere_reference:cau_noi")!;
    expect(eqIn).toBeDefined();
    const eqInRim = eqIn.userData.curvedRimLoop;
    expect((eqInRim.thayMesh.material as THREE.MeshBasicMaterial).color.getHex()).toBe(0xd97706);
    expect((eqInRim.khuatMesh.material as THREE.MeshBasicMaterial).color.getHex()).toBe(0xd97706);
    expect(eqInRim.visibilityMode).not.toBe("all_dashed");
    expect(eqInRim.selfOccludingSphere).toBeDefined();
    // Inside the enclosing square pyramid, real 3D occlusion hides the interior equator behind pyramid faces;
    expect(eqInRim.khuatNet.geometry.drawRange.count).toBeGreaterThan(0);
    // When inspected without an enclosing solid, real 3D self-occlusion splits front-solid / back-dashed:
    const soloInRoot = new THREE.Group();
    const builtCauNoiSolo = buildObject3D(cauNoi, false, undefined, [], undefined, undefined, undefined, false, "primary", true, true, false, inSphereScene)!;
    soloInRoot.add(builtCauNoiSolo);
    updateCanonicalEdgeVisibility(soloInRoot, cam);
    const soloEqRim = builtCauNoiSolo.getObjectByName("sphere_reference:cau_noi")!.userData.curvedRimLoop;
    expect(soloEqRim.thayNet.geometry.drawRange.count).toBeGreaterThan(0);
    expect(soloEqRim.khuatNet.geometry.drawRange.count).toBeGreaterThan(0);

    // 3. Circumscribed sphere (scene3d-circumsphere-fixture.json): teal shell #0F766E, NO black silhouette, front-solid/back-dashed teal equator, non-occluding so OABC has visible edges
    const circumScene = structuredClone(circumFixture) as unknown as Scene3D;
    const oabc = circumScene.objects.find((o) => o.id === "OABC")!;
    const circumBall = circumScene.objects.find((o) => o.id === "circumsphere")!;
    expect(classifySphereSemanticRole(circumScene, circumBall)).toBe("CIRCUMSCRIBED_SPHERE");

    const rootOut = new THREE.Group();
    const builtCircum = buildObject3D(circumBall, false, undefined, [], undefined, undefined, undefined, false, "primary", true, true, false, circumScene)!;
    const builtOabc = buildObject3D(oabc, false, undefined, [], undefined, undefined, undefined, false, "primary", true, true, false, circumScene)!;
    // Add circumsphere FIRST to prove non-occlusion does not depend on object array order!
    rootOut.add(builtCircum, builtOabc);

    expect(builtCircum.getObjectByName("sphere_silhouette:circumsphere")).toBeUndefined();
    const shellOut = builtCircum.children.find((c) => (c as THREE.Mesh).isMesh && c.userData?.voKhoi) as THREE.Mesh;
    expect((shellOut.material as THREE.MeshBasicMaterial).color.getHex()).toBe(0x0f766e);
    expect((shellOut.material as THREE.MeshBasicMaterial).opacity).toBeCloseTo(0.085, 2);

    const auditOut = updateCanonicalEdgeVisibility(rootOut, cam);
    expect(auditOut.visible_edge_ids.length).toBeGreaterThan(0);
    const eqOut = builtCircum.getObjectByName("sphere_reference:circumsphere")!;
    const eqOutRim = eqOut.userData.curvedRimLoop;
    expect((eqOutRim.thayMesh.material as THREE.MeshBasicMaterial).color.getHex()).toBe(0x0f766e);
    expect(eqOutRim.thayNet.geometry.drawRange.count).toBeGreaterThan(0);
    expect(eqOutRim.khuatNet.geometry.drawRange.count).toBeGreaterThan(0);

    // 5. Plane-sphere intersection circle (cau-cat-mat-phang): RESULT_SECTION terracotta #C85A32
    const sphereCutScene = sceneOf("cau-cat-mat-phang");
    const cutCircle = sphereCutScene.objects.find((o) => o.id === "C")!;
    expect(classifyCircleSemanticRole(sphereCutScene, cutCircle)).toBe("RESULT_SECTION");
    const builtCut = buildObject3D(cutCircle, false, undefined, [], undefined, undefined, undefined, false, "primary", true, true, false, sphereCutScene)!;
    const cutFill = builtCut.getObjectByName("section_fill:C") as THREE.Mesh;
    expect((cutFill.material as THREE.MeshBasicMaterial).color.getHex()).toBe(0xc85a32);
    expect((builtCut.userData.curvedRimLoop.thayMesh.material as THREE.MeshBasicMaterial).color.getHex()).toBe(0xc85a32);
  });

  it("renders a two-pass 3D volumetric sphere shell with deterministic renderOrder and camera-space grazing shader while leaving cones/cylinders untouched", () => {
    const standaloneScene = sceneOf("cau-the-tich");
    const standaloneBall = standaloneScene.objects.find((o) => o.id === "cau")!;
    const builtStandalone = buildObject3D(standaloneBall, false, undefined, [], undefined, undefined, undefined, false, "primary", true, true, false, standaloneScene)!;

    const shellsStandalone = builtStandalone.children.filter((c) => (c as THREE.Mesh).isMesh && c.userData?.voKhoi) as THREE.Mesh[];
    expect(shellsStandalone).toHaveLength(2);
    const [frontSt, backSt] = shellsStandalone;
    const frontMat = frontSt.material as THREE.MeshBasicMaterial;
    const backMat = backSt.material as THREE.MeshBasicMaterial;
    expect(frontMat.side).toBe(THREE.FrontSide);
    expect(backMat.side).toBe(THREE.BackSide);
    expect(backSt.userData.voKhoiMatSau).toBe(true);
    expect(frontMat.color.getHex()).toBe(0x7c8b9e);
    expect(backMat.color.getHex()).toBe(0x7c8b9e);
    expect(frontMat.opacity).toBeCloseTo(0.12, 3);
    expect(backSt.userData.baseShellOpacity).toBeCloseTo(0.12 * PHONG_CACH_SCENE3D.opacity.shellBackRatio, 3);
    expect(frontMat.depthWrite).toBe(false);
    expect(frontMat.depthTest).toBe(false);
    expect(backMat.depthWrite).toBe(false);
    expect(backMat.depthTest).toBe(false);
    expect(backSt.renderOrder).toBe(-1);
    expect(frontSt.renderOrder).toBe(0);
    expect(frontMat.customProgramCacheKey()).toBe("axo-sphere-airy-front-v2");
    expect(backMat.customProgramCacheKey()).toBe("axo-sphere-airy-back-v2");

    const mockShader = {
      uniforms: {},
      vertexShader: "#include <common>\nvoid main() {\n#include <beginnormal_vertex>\n#include <defaultnormal_vertex>\n#include <begin_vertex>\n#include <project_vertex>\n}",
      fragmentShader: "#include <common>\nvoid main() {\nvec4 diffuseColor = vec4(diffuse, opacity);\nvec3 outgoingLight = diffuseColor.rgb;\n#include <opaque_fragment>\n}",
    };
    frontMat.onBeforeCompile(mockShader as any, {} as any);
    expect(mockShader.vertexShader).toContain("vSphereViewNormal");
    expect(mockShader.fragmentShader).toContain("vSphereViewDir");
    // Must NEVER apply directional key-light / wrap shadow darkening that turns the sphere dark grey/heavy
    expect(mockShader.fragmentShader).not.toContain("spKey");
    expect(mockShader.fragmentShader).not.toContain("spShade");
    expect(mockShader.fragmentShader).not.toContain("spCrescent");
    expect(mockShader.fragmentShader).not.toContain("outgoingLight *=");
    expect(mockShader.fragmentShader).toContain("0.28");

    const mockBackShader = {
      uniforms: {},
      vertexShader: "#include <common>\nvoid main() {\n#include <beginnormal_vertex>\n#include <defaultnormal_vertex>\n#include <begin_vertex>\n#include <project_vertex>\n}",
      fragmentShader: "#include <common>\nvoid main() {\nvec4 diffuseColor = vec4(diffuse, opacity);\nvec3 outgoingLight = diffuseColor.rgb;\n#include <opaque_fragment>\n}",
    };
    backMat.onBeforeCompile(mockBackShader as any, {} as any);
    expect(mockBackShader.fragmentShader).not.toContain("outgoingLight *=");
    expect(mockBackShader.fragmentShader).toContain("0.20");

    // Selection gently increases shell opacity (0.12 -> 0.20) while preserving exact #7C8B9E neutral Porcelain shell color, and deselect restores 0.12
    const builtSelected = buildObject3D(standaloneBall, "dich", undefined, [], undefined, undefined, undefined, false, "primary", true, true, false, standaloneScene)!;
    const selFront = builtSelected.children.find((c) => (c as THREE.Mesh).isMesh && c.userData?.voKhoi && !c.userData?.voKhoiMatSau) as THREE.Mesh;
    expect((selFront.material as THREE.MeshBasicMaterial).color.getHex()).toBe(0x7c8b9e);
    expect((selFront.material as THREE.MeshBasicMaterial).opacity).toBeCloseTo(0.20, 3);
    const builtRestored = buildObject3D(standaloneBall, false, undefined, [], undefined, undefined, undefined, false, "primary", true, true, false, standaloneScene)!;
    const resFront = builtRestored.children.find((c) => (c as THREE.Mesh).isMesh && c.userData?.voKhoi && !c.userData?.voKhoiMatSau) as THREE.Mesh;
    expect((resFront.material as THREE.MeshBasicMaterial).opacity).toBeCloseTo(0.12, 3);

    // 3D reference equator screen width stays crisp (> 2.0px @720p) yet strictly thinner than auxiliary and solid edge
    const eqFatGroup = new THREE.Group();
    dongBoNetDayManHinh([builtStandalone], eqFatGroup, 1280, 720, true);
    const eqVisibleLine = eqFatGroup.children.find((c) => c.visible && c.name.includes("sphere_reference:") && c.name.endsWith(":thay")) as unknown as {
      material: { linewidth: number };
    };
    expect(eqVisibleLine.material.linewidth).toBeGreaterThan(2.0);
    expect(eqVisibleLine.material.linewidth).toBeLessThan(PHONG_CACH_SCENE3D.fatPx.auxiliary);

    // Inscribed & circumscribed spheres use deterministic non-conflicting renderOrders behind sections (7) and lines (8)
    const inSphereScene = structuredClone(inCircumFixtures.insphere_square_pyramid.scene3d) as unknown as Scene3D;
    const cauNoi = inSphereScene.objects.find((o) => o.id === "cau_noi")!;
    const shellsIn = buildObject3D(cauNoi, false, undefined, [], undefined, undefined, undefined, false, "primary", true, true, false, inSphereScene)!
      .children.filter((c) => (c as THREE.Mesh).isMesh && c.userData?.voKhoi) as THREE.Mesh[];
    expect(shellsIn).toHaveLength(2);
    expect(shellsIn[1].renderOrder).toBeCloseTo(-0.6, 5);
    expect(shellsIn[0].renderOrder).toBeCloseTo(-0.4, 5);

    const circumScene = structuredClone(circumFixture) as unknown as Scene3D;
    const circumBall = circumScene.objects.find((o) => o.id === "circumsphere")!;
    const shellsOut = buildObject3D(circumBall, false, undefined, [], undefined, undefined, undefined, false, "primary", true, true, false, circumScene)!
      .children.filter((c) => (c as THREE.Mesh).isMesh && c.userData?.voKhoi) as THREE.Mesh[];
    expect(shellsOut).toHaveLength(2);
    expect(shellsOut[1].renderOrder).toBeCloseTo(-1.5, 5);
    expect(shellsOut[0].renderOrder).toBeCloseTo(0.5, 5);

    // Non-sphere curved solids (cone) stay untouched: 1 DoubleSide shell + dynamic curved_silhouette
    const coneScene = sceneOf("non-thiet-dien-truc");
    const coneObj = coneScene.objects.find((o) => o.id === "non")!;
    const builtCone = buildObject3D(coneObj, false, undefined, [], undefined, undefined, undefined, false, "primary", true, true, false, coneScene)!;
    const coneShells = builtCone.children.filter((c) => (c as THREE.Mesh).isMesh && c.userData?.voKhoi) as THREE.Mesh[];
    expect(coneShells).toHaveLength(1);
    expect((coneShells[0].material as THREE.MeshBasicMaterial).side).toBe(THREE.DoubleSide);
    expect(builtCone.getObjectByName("curved_silhouette:non")).toBeDefined();
  });

  it("handles degenerate or incomplete circle/sphere inputs safely without fabricating geometry", () => {
    const emptyScene: Scene3D = { free_objects: [], objects: [], events: [] };
    const zeroRadiusCircle: SceneObject = {
      id: "bad_c",
      label: "Degenerate circle",
      type: "circle3",
      render: "circle",
      origin: "derived",
      producer: null,
      depends: [],
      center: ["0", "0", "0"],
      normal: ["0", "0", "1"],
      radius_sq: "0",
    };
    const missingCenterCircle: SceneObject = {
      id: "no_center",
      label: "Missing center",
      type: "circle3",
      render: "circle",
      origin: "derived",
      producer: null,
      depends: [],
      normal: ["0", "0", "1"],
      radius_sq: "4",
    };
    expect(buildObject3D(zeroRadiusCircle, false, undefined, [], undefined, undefined, undefined, false, "primary", true, true, false, emptyScene)).toBeNull();
    expect(buildObject3D(missingCenterCircle, false, undefined, [], undefined, undefined, undefined, false, "primary", true, true, false, emptyScene)).toBeNull();
  });
});

describe("Unified Semantic Plane & Section Default Policy (3-Mode UI Removed)", () => {
  it("distinguishes construction-tool planes, spatial-relation sphere planes, mandatory studied planes, and duplicate base planes under one unified default policy", () => {
    // 1. Pyramid cut by (MNP): cutting plane visible during construction (0.92) and subtly retained at completed final frame (0.68, matching HTML V2.7) while spotlighting section
    const chop = sceneOf("thiet-dien-chop");
    const mpChop = chop.objects.find((o) => o.id === "mp")!;
    const mpCreateStep = chop.formation!.steps.findIndex((s) => s.visible_ids.includes("mp"));
    const chopFinalStep = chop.formation!.steps.length - 1;

    const createDecision = resolvePlaneSectionVisibility(chop, mpChop, mpCreateStep, false, null);
    const finalDecision = resolvePlaneSectionVisibility(chop, mpChop, chopFinalStep, false, null);
    expect(createDecision.visible).toBe(true);
    expect(createDecision.opacityScale).toBe(1);
    expect(finalDecision.visible).toBe(false);
    expect(finalDecision.opacityScale).toBe(0);
    expect(resolvePlaneSectionVisibility(chop, mpChop, chopFinalStep, true, null).visible).toBe(true);
    expect(resolvePlaneSectionVisibility(chop, mpChop, chopFinalStep, false, "mp").opacityScale).toBe(1);

    // 2. Sphere cut by plane (cau-cat-mat-phang): softens plane (P) to SUPPORT when circle C is completed
    const sphereCut = sceneOf("cau-cat-mat-phang");
    const mpSphere = sphereCut.objects.find((o) => o.id === "P")!;
    const sphereFinal = sphereCut.formation!.steps.length - 1;
    const spherePlaneDecision = resolvePlaneSectionVisibility(sphereCut, mpSphere, sphereFinal, false, null);
    expect(spherePlaneDecision.visible).toBe(true);
    expect(spherePlaneDecision.opacityScale).toBeLessThan(0.5);

    // 3. Mandatory studied plane (mp-vuong-goc-duong): mpb = (α) stays visible while duplicate solid base `day = (ABCD)` hides!
    const mpPerp = sceneOf("mp-vuong-goc-duong");
    const mpb = mpPerp.objects.find((o) => o.id === "mpb")!;
    const day = mpPerp.objects.find((o) => o.id === "day")!;
    const perpFinal = mpPerp.formation!.steps.length - 1;
    expect(resolvePlaneSectionVisibility(mpPerp, mpb, perpFinal, false, null).visible).toBe(true);
    expect(resolvePlaneSectionVisibility(mpPerp, day, perpFinal, false, null).visible).toBe(false);

    const compactPts = compactPlaneAnchorPoints(mpPerp, mpb, mpPerp.objects);
    expect(compactPts.length).toBeGreaterThanOrEqual(3);
    const spanCompact = Math.max(
      ...compactPts.flatMap((a) => compactPts.map((b) => Math.hypot(a[0] - b[0], a[1] - b[1], a[2] - b[2]))),
    );
    expect(spanCompact).toBeLessThan(4.3);
  });

  it("removes the 3-mode plane/section selector from AxoWorkspaceV62 while preserving all V2.7 display toggles", () => {
    const sample = sampleById("thiet-dien-chop");
    const scene = withSubEntities(veKhongGian(sample.envelope.scene3d));
    const finalAnchor = anchorOfGeometryStep(scene, Math.max(0, geometryStepCount(scene) - 1));
    const html = renderToString(
      <AxoWorkspaceV62
        scene={scene}
        de={sample.envelope.description}
        tieuDe={sample.title}
        initialStep={finalAnchor}
      />,
    );
    expect(html).not.toContain('id="tb-plane-section-mode"');
    expect(html).not.toContain('id="btn-ps-mode-auto"');
    expect(html).not.toContain('id="btn-ps-mode-plane"');
    expect(html).not.toContain('id="btn-ps-mode-section"');
    for (const id of ["chk-shell", "chk-labels", "chk-plane", "chk-section", "chk-aux", "chk-axes", "chk-grid", "btn-reset-display-opts"]) {
      expect(html).toContain(`id="${id}"`);
    }
    expect(html).toMatch(/id="chk-aux"(?![^>]*checked)/);
  });
});

describe("Pedagogical Camera Selection & Focus Surface Openness", () => {
  it("opens axial cone section SAB broadside (|n·d| >= 0.72) instead of near-edge-on baseline (0.33)", () => {
    const cone = sceneOf("non-thiet-dien-truc");
    const ct = cauTrucSuPham(cone.objects);
    const dir = new THREE.Vector3(...chonHuongNhin(ct.diem, ct.canh, ct.mat, ct.tuyChon)).normalize();
    const openness = Math.abs(dir.y);
    expect(openness).toBeGreaterThanOrEqual(0.72);
  });

  it("opens diagonal pyramid section (SAC) in mat-cheo-sac (|n·d| >= 0.55) instead of foreshortened sliver", () => {
    const diag = sceneOf("mat-cheo-sac");
    const ct = cauTrucSuPham(diag.objects);
    const dir = new THREE.Vector3(...chonHuongNhin(ct.diem, ct.canh, ct.mat, ct.tuyChon)).normalize();
    const nSAC = new THREE.Vector3(1, -1, 0).normalize();
    expect(Math.abs(dir.dot(nSAC))).toBeGreaterThanOrEqual(0.55);
  });

  it("orients cone generator scene non-duong-sinh so S-O-A profile triangle is wide open (|n·d| >= 0.65)", () => {
    const gen = sceneOf("non-duong-sinh");
    const ct = cauTrucSuPham(gen.objects);
    const dir = new THREE.Vector3(...chonHuongNhin(ct.diem, ct.canh, ct.mat, ct.tuyChon)).normalize();
    expect(Math.abs(dir.y)).toBeGreaterThanOrEqual(0.65);
  });

  it("prevents perspective grazing on prism/cuboid top caps and oblique cylinder caps", () => {
    const fixDir = path.resolve(
      __dirname,
      "../../../../tests/fixtures/rendering/visual-closure-readiness/visual/final-inputs/fixtures",
    );
    const prismScene = JSON.parse(fs.readFileSync(path.join(fixDir, "triangular_prism_positive.json"), "utf8")).envelope
      .scene3d as Scene3D;
    const cuboidScene = JSON.parse(fs.readFileSync(path.join(fixDir, "cuboid_positive.json"), "utf8")).envelope
      .scene3d as Scene3D;
    for (const sc of [prismScene, cuboidScene]) {
      const ct = cauTrucSuPham(sc.objects);
      const dir = new THREE.Vector3(...chonHuongNhin(ct.diem, ct.canh, ct.mat, ct.tuyChon)).normalize();
      expect(dir.z).toBeGreaterThanOrEqual(0.40);
    }
    const obliqueCyl = sceneOf("tru-truc-xien");
    const ctCyl = cauTrucSuPham(obliqueCyl.objects);
    const dirCyl = new THREE.Vector3(...chonHuongNhin(ctCyl.diem, ctCyl.canh, ctCyl.mat, ctCyl.tuyChon)).normalize();
    expect(ctCyl.tuyChon.capDayTru?.length).toBe(1);
    const [c0, c1] = ctCyl.tuyChon.capDayTru![0];
    const axis = new THREE.Vector3(c1[0] - c0[0], c1[1] - c0[1], c1[2] - c0[2]).normalize();
    expect(Math.abs(dirCyl.dot(axis))).toBeGreaterThanOrEqual(0.25);
  });
});

describe("Curved Reference Geometry, Section Vertex Badges, Hover/Selection Stroke Hierarchy & GIVEN Preservation", () => {
  it("marks vertices of section-role polygon3 (non-thiet-dien-truc SAB) without marking parent solid faces or mutating GIVEN origins", () => {
    const cone = sceneOf("non-thiet-dien-truc");
    const freeBefore = cone.objects.filter((o) => o.origin === "free").map((o) => o.id);
    const coneSectionVerts = diemTaiDinhThietDien(cone);
    expect([...coneSectionVerts].sort()).toEqual(["A", "B", "S"]);
    expect(cone.objects.filter((o) => o.origin === "free").map((o) => o.id)).toEqual(freeBefore);

    const circum = circumFixture as unknown as Scene3D;
    expect([...diemTaiDinhThietDien(circum)]).toEqual([]);
  });

  it("builds contract-grounded non-authoritative cone/sphere/circle references without mutating scene data or inventing right angles", () => {
    const coneGen = sceneOf("non-duong-sinh");
    const snapshotBefore = JSON.stringify(coneGen);
    const refGroup = buildContractReferenceGroup(coneGen, coneGen.objects, coneGen.events.length - 1);
    expect(refGroup).not.toBeNull();

    const names: string[] = [];
    let hasFakePerp = false;
    refGroup!.traverse((node) => {
      if (node.name) names.push(node.name);
      if (node.userData?.gocVuongDonVi || node.userData?.perpMarker) hasFakePerp = true;
    });
    expect(names.some((n) => n.startsWith("curved_axis:"))).toBe(true);
    expect(names.some((n) => n.startsWith("curved_radius:"))).toBe(true);
    // `doan_SA` is already an authoritative segment in `non-duong-sinh`, so `buildContractReferenceGroup` avoids duplicating it;
    // when no segment covers S-A, `quantity_span:l` provides the fallback reference segment.
    expect(names.some((n) => n.startsWith("quantity_span:"))).toBe(false);
    const withoutDoanSa = coneGen.objects.filter((o) => o.id !== "doan_SA");
    const fallbackGroup = buildContractReferenceGroup({ objects: withoutDoanSa }, withoutDoanSa, coneGen.events.length - 1)!;
    const fallbackNames: string[] = [];
    fallbackGroup.traverse((node) => {
      if (node.name) fallbackNames.push(node.name);
    });
    expect(fallbackNames.some((n) => n.startsWith("quantity_span:"))).toBe(true);
    expect(hasFakePerp).toBe(false);
    expect(JSON.stringify(coneGen)).toBe(snapshotBefore);
  });

  it("enforces stroke width hierarchy (selected section > hovered section > neutral section > solid edge > auxiliary line) without semantic recoloring", () => {
    const chop = sceneOf("thiet-dien-chop");
    const solid = chop.objects.find((o) => o.type === "solid")!;
    const sec = chop.objects.find((o) => o.type === "section")!;
    const auxLine: SceneObject = {
      id: "helper_l",
      label: "d",
      type: "line3",
      render: "line",
      origin: "derived",
      producer: "construct_line",
      formation_roles: ["CONSTRUCT_AUXILIARY_GEOMETRY"],
      display_group: ["construction"],
      depends: ["A", "C"],
      point: ["0", "0", "0"],
      direction: ["1", "1", "0"],
    };
    const pts = chop.objects.filter((o) => o.xyz).map((o) => toVec3(o.xyz!));

    const measureSectionWidthAndColor = (emphasis: false | "hover" | "dich") => {
      const root = new THREE.Group();
      root.add(
        buildObject3D(solid, false, undefined, pts)!,
        buildObject3D(sec, emphasis, undefined, pts)!,
        buildObject3D(auxLine, false, undefined, pts)!,
      );
      const fatGroup = new THREE.Group();
      dongBoNetDayManHinh([root], fatGroup, 1440, 900, true);
      const fatSec = fatGroup.children.find((c) => c.visible && c.name.includes(`polygon_border:${sec.id}:thay`)) as unknown as {
        material: { linewidth: number; color: THREE.Color };
      };
      const fatSolid = fatGroup.children.find(
        (c) =>
          c.visible
          && !c.name.includes(sec.id)
          && !c.name.includes("helper_l")
          && (c as unknown as { material?: { dashed?: boolean } }).material?.dashed !== true,
      ) as unknown as {
        material: { linewidth: number };
      };
      const fatAux = fatGroup.children.find((c) => c.visible && c.name.includes("line:helper_l:thay")) as unknown as {
        material: { linewidth: number };
      };
      return {
        secWidth: fatSec.material.linewidth,
        secHex: fatSec.material.color.getHex(),
        solidWidth: fatSolid.material.linewidth,
        auxWidth: fatAux.material.linewidth,
      };
    };

    const neutral = measureSectionWidthAndColor(false);
    const hovered = measureSectionWidthAndColor("hover");
    const selected = measureSectionWidthAndColor("dich");

    expect(selected.secWidth).toBeGreaterThan(hovered.secWidth);
    expect(hovered.secWidth).toBeGreaterThan(neutral.secWidth);
    expect(neutral.secWidth).toBeGreaterThan(neutral.solidWidth);
    expect(neutral.solidWidth).toBeGreaterThan(neutral.auxWidth);

    // Zero semantic color swap across neutral, hover, and selected!
    expect(hueDistanceDeg(neutral.secHex, 0xc85a32)).toBeLessThan(2);
    expect(hueDistanceDeg(hovered.secHex, 0xc85a32)).toBeLessThan(2);
    expect(hueDistanceDeg(selected.secHex, 0xc85a32)).toBeLessThan(2);
  });

  it("preserves projection carrier line3 (construct_point.project_onto) when auxiliary toggle is OFF while hiding pure helper lines", () => {
    const projScene: Scene3D = {
      free_objects: ["A", "B", "D", "S"],
      objects: [
        { id: "A", label: "A", type: "point3", render: "point_marker", origin: "free", depends: [], xyz: ["0", "0", "0"] },
        { id: "B", label: "B", type: "point3", render: "point_marker", origin: "free", depends: [], xyz: ["6", "0", "0"] },
        { id: "D", label: "D", type: "point3", render: "point_marker", origin: "free", depends: [], xyz: ["0", "6", "0"] },
        { id: "S", label: "S", type: "point3", render: "point_marker", origin: "free", depends: [], xyz: ["0", "0", "6"] },
        {
          id: "BD",
          label: "Đường thẳng BD",
          type: "line3",
          render: "line",
          origin: "derived",
          producer: "construct_line",
          formation_roles: ["CONSTRUCT_AUXILIARY_GEOMETRY"],
          display_group: ["construction"],
          depends: ["B", "D"],
          point: ["6", "0", "0"],
          direction: ["-6", "6", "0"],
        },
        {
          id: "H",
          label: "Hình chiếu H",
          type: "point3",
          render: "point_marker",
          origin: "derived",
          producer: "construct_point.project_onto",
          formation_roles: ["CONSTRUCT_AUXILIARY_GEOMETRY"],
          display_group: ["construction", "target"],
          depends: ["BD", "S"],
          xyz: ["3", "3", "0"],
        },
        {
          id: "helper_line",
          label: "Đường dựng phụ",
          type: "line3",
          render: "line",
          origin: "derived",
          producer: "construct_line",
          formation_roles: ["CONSTRUCT_AUXILIARY_GEOMETRY"],
          display_group: ["construction"],
          depends: ["A", "B"],
          point: ["0", "0", "0"],
          direction: ["6", "0", "0"],
        },
        {
          id: "M",
          label: "Điểm dựng từ đường phụ",
          type: "point3",
          render: "point_marker",
          origin: "derived",
          producer: "construct_point.intersect",
          display_group: ["construction"],
          depends: ["helper_line"],
          xyz: ["3", "0", "0"],
        },
      ] as unknown as SceneObject[],
      events: [
        { step_index: 0, action: "INIT", object: null, objects: ["A", "B", "D", "S"], depends: [], explanation: "" },
        { step_index: 1, action: "CREATE", object: "BD", depends: ["B", "D"], explanation: "" },
        { step_index: 2, action: "CREATE", object: "H", depends: ["BD", "S"], explanation: "" },
        { step_index: 3, action: "CREATE", object: "helper_line", depends: ["A", "B"], explanation: "" },
        { step_index: 4, action: "CREATE", object: "M", depends: ["helper_line"], explanation: "" },
        { step_index: 5, action: "CREATE", object: "H", depends: ["H", "S"], explanation: "" },
      ],
    };
    const hiddenFinal = auxiliaryHiddenAt(projScene, 5, false, null);
    expect(hiddenFinal.has("BD")).toBe(false);
    expect(hiddenFinal.has("helper_line")).toBe(true);
  });
});

describe("Regression: Cutting Plane Full-Penetration Across Solid Bounds (§5 & §12)", () => {
  it("pierces all 4 lateral edges of thiet-dien-chop at intermediate step BEFORE Q exists so illustrative plane never stops short", () => {
    const chop = sceneOf("thiet-dien-chop");
    const mpChop = chop.objects.find((o) => o.id === "mp")!;
    const mpCreateStep = chop.formation!.steps.findIndex((s) => s.visible_ids.includes("mp"));
    const visibleIds = new Set(chop.formation!.steps[mpCreateStep].visible_ids);
    expect(visibleIds.has("Q")).toBe(false);

    const visibleAtCreate = chop.objects.filter((o) => visibleIds.has(o.id));
    const pierces = planeSolidEdgeIntersections(mpChop, visibleAtCreate);
    expect(pierces.length).toBeGreaterThanOrEqual(4);

    const anchorPool = [
      ...visibleAtCreate.flatMap((o) => (o.xyz ? [toVec3(o.xyz)] : o.vertices ? o.vertices.map(toVec3) : [])),
      ...pierces,
    ];
    const p0 = toVec3(mpChop.point!);
    const n = toVec3(mpChop.normal!);
    const corePoly = daGiacMatPhang(p0, n, anchorPool);
    const extPoly = moRongDaGiacMatPhang(p0, n, anchorPool, corePoly);
    expect(extPoly).not.toBeNull();
    expect(extPoly!.length).toBeGreaterThanOrEqual(4);

    // Every pierced solid edge point (including Q on SD) must lie strictly inside the extended illustrative plane patch,
    // and the horizontal cutting plane patch on S.ABCD (base 2x2) must extend outside the pyramid's footprint like matphang.html!
    const cx = extPoly!.reduce((s, p) => s + p[0], 0) / extPoly!.length;
    const cy = extPoly!.reduce((s, p) => s + p[1], 0) / extPoly!.length;
    const cz = extPoly!.reduce((s, p) => s + p[2], 0) / extPoly!.length;
    const patchRadius = Math.max(...extPoly!.map((p) => Math.hypot(p[0] - cx, p[1] - cy, p[2] - cz)));
    for (const pt of pierces) {
      expect(Math.hypot(pt[0] - cx, pt[1] - cy, pt[2] - cz)).toBeLessThan(patchRadius);
    }
    const extXs = extPoly!.map((p) => p[0]);
    const extYs = extPoly!.map((p) => p[1]);
    expect(Math.max(...extXs) - Math.min(...extXs)).toBeGreaterThan(2.05);
    expect(Math.max(...extYs) - Math.min(...extYs)).toBeGreaterThan(2.05);
  });

  it("sizes cutting plane across full curved-solid diameter for oblique cylinder, horizontal cylinder, and sphere cuts at intermediate & final steps", () => {
    // 1. Oblique cylinder cut (p6_thiet_dien_elip_cua_hinh_tru: R = 5)
    const p6Path = path.resolve(
      __dirname,
      "../../../../tests/fixtures/probes/product-ui-result-rendering/fixtures/p6_thiet_dien_elip_cua_hinh_tru.json",
    );
    const p6Scene = JSON.parse(fs.readFileSync(p6Path, "utf8")).envelope.scene3d as Scene3D;
    const p6Plane = p6Scene.objects.find((o) => o.type === "plane3")!;
    const p6Cyl = p6Scene.objects.find((o) => o.type === "curved_solid")!;
    const p6R = Math.sqrt(toNumber(p6Cyl.radius_sq!));
    const p6MidObjs = objectsAt(p6Scene, 2); // intermediate step before ellipse is constructed
    for (const pool of [p6MidObjs, p6Scene.objects]) {
      const anchors = compactPlaneAnchorPoints(p6Scene, p6Plane, pool);
      expect(anchors.length).toBeGreaterThanOrEqual(4);
      const xs = anchors.map((p) => p[0]);
      const ys = anchors.map((p) => p[1]);
      expect(Math.min(...xs)).toBeLessThan(-p6R);
      expect(Math.max(...xs)).toBeGreaterThan(p6R);
      expect(Math.min(...ys)).toBeLessThan(-p6R);
      expect(Math.max(...ys)).toBeGreaterThan(p6R);
    }

    // 2. Perpendicular cylinder cut (tru-thiet-dien-tron) & sphere cut (cau-cat-mat-phang)
    for (const sampleId of ["tru-thiet-dien-tron", "cau-cat-mat-phang"] as const) {
      const sc = sceneOf(sampleId);
      const pl = sc.objects.find((o) => o.type === "plane3")!;
      const cs = sc.objects.find((o) => o.type === "curved_solid")!;
      const r = Math.sqrt(toNumber(cs.radius_sq!));
      const secCircle = sc.objects.find((o) => o.type === "circle3" && o.radius_sq);
      const rEff = cs.curved_kind === "ball" && secCircle?.radius_sq
        ? Math.sqrt(toNumber(secCircle.radius_sq))
        : r;
      const anchors = compactPlaneAnchorPoints(sc, pl, sc.objects);
      expect(anchors.length).toBeGreaterThanOrEqual(4);
      const xs = anchors.map((p) => p[0]);
      const ys = anchors.map((p) => p[1]);
      // Plane cleanly penetrates past cut circle diameter (>= 2 * rEff * 1.05) while staying compact so it never overflows viewport
      expect(Math.max(...xs) - Math.min(...xs)).toBeGreaterThan(2 * rEff * 1.05);
      expect(Math.max(...ys) - Math.min(...ys)).toBeGreaterThan(2 * rEff * 1.05);
      if (cs.curved_kind === "ball") {
        expect(Math.max(...xs) - Math.min(...xs)).toBeLessThanOrEqual(2 * r * 1.04);
      }
    }
  });
});

describe("matphang.html Sphere Visual Parity: No Artificial Outer Stroke & 3D Reference Equator (§3)", () => {
  it("renders standalone and off-center plane-cut spheres with translucent shell + 3D reference equator and NO extra sphere_silhouette stroke, suppressing equator only when an explicit horizontal great circle coincides with it", () => {
    const standalone = sceneOf("cau-the-tich");
    const ballStandalone = standalone.objects.find((o) => o.type === "curved_solid" && o.curved_kind === "ball")!;
    expect(shouldShowSphereReferenceEquator(standalone, ballStandalone, false, standalone.objects)).toBe(true);
    expect(shouldShowSphereReferenceEquator(standalone, ballStandalone, true, standalone.objects)).toBe(true);

    const builtStandalone = buildObject3D(
      ballStandalone,
      false,
      undefined,
      [],
      undefined,
      undefined,
      undefined,
      false,
      "primary",
      false,
      shouldShowSphereReferenceEquator(standalone, ballStandalone, false, standalone.objects),
      false,
      standalone,
    )!;
    const childNames: string[] = [];
    let hasVoKhoi = false;
    builtStandalone.traverse((n) => {
      if (n.name) childNames.push(n.name);
      if ((n as THREE.Mesh).isMesh && n.userData?.voKhoi) hasVoKhoi = true;
    });
    expect(hasVoKhoi).toBe(true);
    expect(childNames.some((n) => n.startsWith("sphere_silhouette:"))).toBe(false);
    expect(childNames.some((n) => n.startsWith("sphere_reference:"))).toBe(true);

    // Off-center plane-cut sphere (cau-cat-mat-phang: center I=(0,0,0), R=5; section C at z=3, r=4):
    // matches matphang.html `mat_cau` Step 4 -> keeps horizontal slate equator at z=0 alongside terracotta section at z=3!
    const sphereCut = sceneOf("cau-cat-mat-phang");
    const ballCut = sphereCut.objects.find((o) => o.type === "curved_solid" && o.curved_kind === "ball")!;
    expect(shouldShowSphereReferenceEquator(sphereCut, ballCut, false, sphereCut.objects)).toBe(true);
    expect(shouldShowSphereReferenceEquator(sphereCut, ballCut, true, sphereCut.objects)).toBe(true);

    // Coincident horizontal great-circle cut (explicit circle3 at exact sphere center & horizontal normal):
    // switches reference great circle to an orthogonal plane so two circles never overlap on the exact same 3D curve!
    const greatCircleCut: Scene3D = {
      ...sphereCut,
      objects: sphereCut.objects.map((o) =>
        o.type === "circle3"
          ? { ...o, center: ["0", "0", "0"], normal: ["0", "0", "1"], radius_sq: "25" }
          : o,
      ),
    };
    const ballGreatCut = greatCircleCut.objects.find((o) => o.type === "curved_solid" && o.curved_kind === "ball")!;
    expect(shouldShowSphereReferenceEquator(greatCircleCut, ballGreatCut, false, greatCircleCut.objects)).toBe(false);

    const insphereScene = (inCircumFixtures as unknown as { insphere_square_pyramid: { scene3d: Scene3D } })
      .insphere_square_pyramid.scene3d;
    const inBall = insphereScene.objects.find((o) => o.type === "curved_solid" && o.curved_kind === "ball")!;
    expect(shouldShowSphereReferenceEquator(insphereScene, inBall, false, insphereScene.objects)).toBe(true);

    const circumScene = circumFixture as unknown as Scene3D;
    const circumBall = circumScene.objects.find((o) => o.type === "curved_solid" && o.curved_kind === "ball")!;
    expect(shouldShowSphereReferenceEquator(circumScene, circumBall, false, circumScene.objects)).toBe(true);
  });
});

describe("Independent Step Highlight vs Selection Highlight & Semantic Hue Preservation (§8 & §12)", () => {
  it("separates Step Highlight transient entrance pulse from neutral steady state and respects reduced-motion (pulse = 0)", () => {
    const chop = sceneOf("thiet-dien-chop");
    const tl = geometryTimeline(chop);
    expect(tl.length).toBeGreaterThanOrEqual(4);

    // Step 1 (gIdx === 0) has no transient entrance targets
    const s0 = computeStepHighlightTargets(chop, tl[0].anchor);
    expect(s0.newIds.size).toBe(0);
    expect(s0.depIds.size).toBe(0);

    // Mid step where mp is created highlights mp as new and M, N, P as direct dependencies
    const mpGIdx = tl.findIndex((g) => objectsAt(chop, g.anchor).some((o) => o.id === "mp"));
    expect(mpGIdx).toBeGreaterThan(0);
    const sMid = computeStepHighlightTargets(chop, tl[mpGIdx].anchor);
    expect(sMid.newIds.has("mp")).toBe(true);
    for (const id of sMid.newIds) {
      expect(sMid.depIds.has(id)).toBe(false);
    }

    // Verify transient screen-space pulse boosts width on new > dep > neutral and settles to exact 1.00x at pulse = 0
    const sec = chop.objects.find((o) => o.type === "section")!;
    const pts = chop.objects.filter((o) => o.xyz).map((o) => toVec3(o.xyz!));
    const measureAtPulse = (role: "new" | "dep" | undefined, pulse: number) => {
      const root = new THREE.Group();
      const built = buildObject3D(sec, false, undefined, pts)!;
      if (role) built.userData.stepHighlightRole = role;
      root.add(built);
      const fatGroup = new THREE.Group();
      dongBoNetDayManHinh([root], fatGroup, 1440, 900, true, pulse);
      const line = fatGroup.children.find((c) => c.visible && c.name.includes(`polygon_border:${sec.id}:thay`)) as unknown as {
        material: { linewidth: number; color: THREE.Color };
      };
      return { width: line.material.linewidth, hex: line.material.color.getHex() };
    };

    const steady = measureAtPulse(undefined, 0);
    const pulseNew = measureAtPulse("new", 1);
    const pulseDep = measureAtPulse("dep", 1);
    const settledAfter650ms = measureAtPulse("new", 0);
    const sectionHex = PHONG_CACH_SCENE3D.colors.polygon;

    expect(pulseNew.width / steady.width).toBeCloseTo(1.24, 2);
    expect(pulseDep.width / steady.width).toBeCloseTo(1.11, 2);
    expect(settledAfter650ms.width).toBeCloseTo(steady.width, 6);
    expect(hueDistanceDeg(pulseNew.hex, sectionHex)).toBeLessThan(1.5);
  });

  it("preserves semantic hue (|Δhue| < 1.5°), keeps selection width ratio in [1.2, 1.4], and keeps hidden lines dashed", () => {
    const { polygon, surface, line, inscribed, circumscribedCircle } = PHONG_CACH_SCENE3D.colors;
    const roleHexes = [polygon, surface, line, inscribed, circumscribedCircle];
    for (const baseHex of roleHexes) {
      expect(hueDistanceDeg(modulateSemanticColor(baseHex, "hover"), baseHex)).toBeLessThan(1.5);
      expect(hueDistanceDeg(modulateSemanticColor(baseHex, "selected"), baseHex)).toBeLessThan(1.5);
    }

    const chop = sceneOf("thiet-dien-chop");
    const solid = chop.objects.find((o) => o.type === "solid")!;
    const sec = chop.objects.find((o) => o.type === "section")!;
    const pts = chop.objects.filter((o) => o.xyz).map((o) => toVec3(o.xyz!));

    const run = (emp: false | "dich") => {
      const root = new THREE.Group();
      root.add(buildObject3D(solid, false, undefined, pts)!, buildObject3D(sec, emp, undefined, pts)!);
      const cam = new THREE.PerspectiveCamera(50, 1440 / 900, 0.1, 200);
      cam.up.set(0, 0, 1);
      cam.position.set(10, -11, 8);
      cam.lookAt(2, 2, 2);
      cam.updateMatrixWorld();
      updateCanonicalEdgeVisibility(root, cam, "1440x900@1");
      const fatGroup = new THREE.Group();
      dongBoNetDayManHinh([root], fatGroup, 1440, 900, true, 0);
      const secSpans = fatGroup.children.filter((c) => c.visible && c.name.includes(sec.id)) as unknown as {
        material: { linewidth: number; dashed: boolean };
      }[];
      const thay = secSpans.find((c) => !c.material.dashed)!;
      const khuat = secSpans.find((c) => c.material.dashed)!;
      return { thayW: thay.material.linewidth, khuatDashed: Boolean(khuat?.material.dashed) };
    };

    const n = run(false);
    const s = run("dich");
    const ratio = s.thayW / n.thayW;
    expect(ratio).toBeGreaterThanOrEqual(1.2);
    expect(ratio).toBeLessThanOrEqual(1.4);
    expect(s.khuatDashed).toBe(true);
  });
});

describe("Curve Hit-Testing Proxies, Overlap Priority & Camera Zoom Clamping (§8 & §9)", () => {
  it("attaches raycastable curve pick-rings on circle3 & ellipse3 without breaking datCoDauDinh and prioritizes specific hits", () => {
    expect(DICH_CANH_PX).toBe(10);
    expect(DICH_CANH_PX).toBeLessThan(DICH_DIEM_PX);
    expect(
      chonCuThe(
        ["solid_S", "mp_alpha", "face_ABCD", "circle_C", "seg_MN", "pt_M"],
        (id) =>
          ({
            solid_S: "solid",
            mp_alpha: "plane3",
            face_ABCD: "face",
            circle_C: "circle3",
            seg_MN: "segment3",
            pt_M: "point3",
          })[id],
      ),
    ).toBe("pt_M");
    expect(
      chonCuThe(["solid_S", "mp_alpha", "circle_C"], (id) => ({ solid_S: "curved_solid", mp_alpha: "plane3", circle_C: "circle3" })[id]),
    ).toBe("circle_C");

    const sphereCut = sceneOf("cau-cat-mat-phang");
    const circleC = sphereCut.objects.find((o) => o.id === "C")!;
    const builtCircle = buildObject3D(circleC, false, undefined, [], undefined, undefined, undefined, false, "primary", false, true, false, sphereCut)!;
    const names: string[] = [];
    builtCircle.traverse((n) => {
      if (n.name) names.push(n.name);
    });
    expect(names).toContain("circle:C:proxy");

    // datCoDauDinh must run cleanly over root containing circle:C:proxy without throwing on non-SphereGeometry
    const root = new THREE.Group();
    root.add(builtCircle);
    const cam = new THREE.PerspectiveCamera(50, 1.6, 0.1, 200);
    cam.position.set(8, 8, 6);
    cam.lookAt(0, 0, 0);
    cam.updateMatrixWorld();
    expect(() => datCoDauDinh(root, cam, 1280, 800, 0.5)).not.toThrow();
  });

  it("clamps OrbitControls minDistance and maxDistance proportionally to fitted camera distance in datKhungNhin", () => {
    const cam = new THREE.PerspectiveCamera(50, 1.5, 0.1, 200);
    cam.up.set(0, 0, 1);
    const docStub = { addEventListener() {}, removeEventListener() {} };
    const domStub = {
      style: {},
      ownerDocument: docStub,
      addEventListener() {},
      removeEventListener() {},
      getRootNode() {
        return docStub;
      },
    } as unknown as HTMLElement;
    const controls = new OrbitControls(cam, domStub);
    datKhungNhin(cam, controls, { viTri: [10, 0, 0], nhinVao: [0, 0, 0] });
    expect(controls.minDistance).toBeCloseTo(4.2, 5);
    expect(controls.maxDistance).toBeCloseTo(28, 5);
    controls.dispose();
  });
});

describe("Supplemental Regression Archetypes #9 (Multi-Layer Aux) & #10 (Coincident Elements) (§12)", () => {
  it("validates dependency-respecting steps, GIVEN purity, aux retirement, and coincident point label deduplication", () => {
    const archMap = supplementalArchetypes as unknown as Record<string, { scene3d: Scene3D }>;
    const multiAux = withSubEntities(veKhongGian(structuredClone(archMap.multi_layer_aux_pyramid.scene3d)));
    const coinc = withSubEntities(veKhongGian(structuredClone(archMap.coincident_elements_pyramid.scene3d)));

    for (const sc of [multiAux, coinc]) {
      // GIVEN purity: no auxiliary helper in free_objects or origin="free"
      for (const o of sc.objects) {
        if ((o.formation_roles ?? []).includes("CONSTRUCT_AUXILIARY_GEOMETRY")) {
          expect(o.origin).not.toBe("free");
          expect(sc.free_objects).not.toContain(o.id);
        }
      }
      // Every timeline step respects dependencies: all object depends exist at or before object appearance
      const tl = geometryTimeline(sc);
      expect(tl.length).toBeGreaterThanOrEqual(4);
      for (const g of tl) {
        const present = entitiesPresentAt(sc, g.anchor, objectsAt);
        for (const o of objectsAt(sc, g.anchor)) {
          for (const d of o.depends ?? []) {
            expect(present.has(d)).toBe(true);
          }
        }
      }
    }

    // Archetype #9: auxiliary diagonals AC & BD and cutting plane P_cut auto-retire at final closed section step (restorable via Hình phụ)
    const finalMulti = multiAux.events.length - 1;
    const hiddenAux = auxiliaryHiddenAt(multiAux, finalMulti, false, null);
    expect(hiddenAux.has("AC")).toBe(true);
    expect(hiddenAux.has("BD")).toBe(true);
    const pCut = multiAux.objects.find((o) => o.id === "P_cut")!;
    const cutVis = resolvePlaneSectionVisibility(multiAux, pCut, finalMulti, false, null);
    expect(cutVis.visible).toBe(false);
    expect(resolvePlaneSectionVisibility(multiAux, pCut, finalMulti, true, null).visible).toBe(true);

    // Archetype #10: coincident points H and O at (0,0,0) merge cleanly into one label without duplicate clutter
    const finalCoincPts = objectsAt(coinc, coinc.events.length - 1).filter((o) => o.type === "point3" && !o.id.includes("::"));
    const labelMap = kyHieuDiem(finalCoincPts);
    const mergedLabels = [...labelMap.values()];
    expect(mergedLabels.some((txt) => txt.includes("≡"))).toBe(true);
    expect(labelMap.has("H") && labelMap.has("O")).toBe(false);
  });
});

describe("Semantic Line, Segment, Intersection, Altitude & Vector Distinction (§3.3 & §3.4)", () => {
  it("distinguishes finite segment3, infinite primary/given line3, plane-plane intersection line3, altitude witness segment3, auxiliary line3, non_visual vector3, and directed Oxyz axes", () => {
    const anchorPts: [number, number, number][] = [
      [0, 0, 0],
      [4, 0, 0],
      [0, 4, 0],
      [0, 0, 4],
    ];

    // 1. Plane-plane intersection line (`CONSTRUCT_INTERSECTION`): terracotta #C85A32, extended, full prominence, yields colinear canonical segment cleanly
    const interLine: SceneObject = {
      id: "gt_d",
      label: "Δ",
      type: "line3",
      render: "line",
      origin: "derived",
      producer: "intersect_plane_plane",
      formation_roles: ["CONSTRUCT_INTERSECTION"],
      display_group: ["construction", "target"],
      depends: ["alpha", "beta"],
      point: ["0", "0", "0"],
      direction: ["4", "0", "0"],
    };
    const interSem = classifySceneObjectSemantics({ objects: [interLine] } as unknown as Scene3D, interLine, 0);
    expect(interSem.role).toBe("RESULT_SECTION");
    expect(interSem.strokeColor).toBe(0xc85a32);

    const builtInter = buildObject3D(interLine, false, undefined, anchorPts)!;
    expect(builtInter.userData.voHan).toBe(true);
    expect(builtInter.userData.nonCanonicalSegment.yieldColinear).toBe(true);
    const interThay = builtInter.getObjectByName("line:gt_d:thay") as THREE.Line;
    const interMat = interThay.material as THREE.LineBasicMaterial;
    expect(hueDistanceDeg(interMat.color.getHex(), 0xc85a32)).toBeLessThan(2);
    expect(interMat.opacity).toBeGreaterThanOrEqual(0.9);
    const interPos = interThay.geometry.getAttribute("position") as THREE.BufferAttribute;
    const interLen = new THREE.Vector3().fromBufferAttribute(interPos, 0).distanceTo(
      new THREE.Vector3().fromBufferAttribute(interPos, 1),
    );
    expect(interLen).toBeGreaterThan(4.2); // Infinite line extends past [0,0,0]..[4,0,0]

    // 2. Given / target spatial line3 (e.g. `bc` in `vuong-goc-chop`): cobalt #2563EB, extended, NOT crushed to 0.42 opacity
    const vgScene = sceneOf("vuong-goc-chop");
    const bcLine = vgScene.objects.find((o) => o.id === "bc")!;
    const bcSem = classifySceneObjectSemantics(vgScene, bcLine, vgScene.events.length - 1);
    expect(bcSem.role).toBe("BOUNDARY_AND_INTERSECTION");
    expect(bcSem.strokeColor).toBe(0x2563eb);
    const vgPts = vgScene.objects.filter((o) => o.xyz).map((o) => toVec3(o.xyz!));
    const builtBc = buildObject3D(bcLine, false, undefined, vgPts, undefined, undefined, undefined, false, "primary", true, true, false, vgScene)!;
    expect(builtBc.userData.voHan).toBe(true);
    const bcThay = builtBc.getObjectByName("line:bc:thay") as THREE.Line;
    const bcMat = bcThay.material as THREE.LineBasicMaterial;
    expect(hueDistanceDeg(bcMat.color.getHex(), 0x2563eb)).toBeLessThan(2);
    expect(bcMat.opacity).toBeGreaterThanOrEqual(0.85);
    const builtBcSel = buildObject3D(bcLine, "dich", undefined, vgPts, undefined, undefined, undefined, false, "primary", true, true, false, vgScene)!;
    const bcSelMat = (builtBcSel.getObjectByName("line:bc:thay") as THREE.Line).material as THREE.LineBasicMaterial;
    expect(hueDistanceDeg(bcSelMat.color.getHex(), 0x2563eb)).toBeLessThan(2);

    // 3. Finite altitude / perpendicular witness segment3 (`SO` in `insphere_square_pyramid`): teal #0F766E, exact endpoints, certified right-angle marker, zero arrowheads
    const inSphereScene = (inCircumFixtures as unknown as { insphere_square_pyramid: { scene3d: Scene3D } }).insphere_square_pyramid.scene3d;
    const shSeg = inSphereScene.objects.find((o) => o.id === "SO")!;
    const shSem = classifySceneObjectSemantics(inSphereScene, shSeg, inSphereScene.events.length - 1);
    expect(shSem.role).toBe("CERTIFIED_RELATION_MARKER");
    expect(shSem.strokeColor).toBe(0x0f766e);
    const inPts = inSphereScene.objects.filter((o) => o.xyz).map((o) => toVec3(o.xyz!));
    const builtSh = buildObject3D(shSeg, false, undefined, inPts, undefined, undefined, undefined, false, "primary", true, true, false, inSphereScene)!;
    expect(builtSh.userData.voHan).toBe(false);
    const shThay = builtSh.getObjectByName("segment:SO:thay") as THREE.Line;
    const shPos = shThay.geometry.getAttribute("position") as THREE.BufferAttribute;
    const shLen = new THREE.Vector3().fromBufferAttribute(shPos, 0).distanceTo(
      new THREE.Vector3().fromBufferAttribute(shPos, 1),
    );
    const expectedShLen = new THREE.Vector3(...toVec3(shSeg.point_a!)).distanceTo(new THREE.Vector3(...toVec3(shSeg.point_b!)));
    expect(shLen).toBeCloseTo(expectedShLen, 6); // Finite segment stops strictly at endpoints
    let hasPerpMarker = false;
    let hasConeArrow = false;
    builtSh.traverse((n) => {
      if (n.name.startsWith("perp_marker:")) hasPerpMarker = true;
      if ((n as THREE.Mesh).isMesh && (n as THREE.Mesh).geometry instanceof THREE.ConeGeometry) hasConeArrow = true;
    });
    expect(hasPerpMarker).toBe(true);
    expect(hasConeArrow).toBe(false);

    // 4. Auxiliary construction line3 keeps teal #0F766E & `auxiliary_line` width < solid edge, subtly attenuated in neutral state (`<= 0.5`) and full opacity when selected
    const auxLine: SceneObject = {
      id: "aux_bd",
      label: "BD",
      type: "line3",
      render: "line",
      origin: "derived",
      producer: "construct_line",
      formation_roles: ["CONSTRUCT_AUXILIARY_GEOMETRY"],
      display_group: ["construction"],
      depends: ["B", "D"],
      point: ["4", "0", "0"],
      direction: ["-4", "4", "0"],
    };
    const builtAux = buildObject3D(auxLine, false, undefined, anchorPts)!;
    expect(builtAux.userData.semanticLineRole).toBe("auxiliary_line");
    const auxMat = (builtAux.getObjectByName("line:aux_bd:thay") as THREE.Line).material as THREE.LineBasicMaterial;
    expect(hueDistanceDeg(auxMat.color.getHex(), 0x0f766e)).toBeLessThan(2);
    expect(auxMat.opacity).toBeCloseTo(PHONG_CACH_SCENE3D.opacity.auxiliary, 3);
    expect(auxMat.opacity).toBeLessThan(bcMat.opacity);

    // Fat-line screen width hierarchy: intersection line (section tier) > primary line (edge tier) > auxiliary line
    const lineRoot = new THREE.Group();
    lineRoot.add(builtInter, builtBc, builtAux);
    const fatLines = new THREE.Group();
    dongBoNetDayManHinh([lineRoot], fatLines, 1440, 900, true);
    const wInter = (fatLines.children.find((c) => c.name.includes("line:gt_d:thay")) as unknown as { material: { linewidth: number } }).material.linewidth;
    const wBc = (fatLines.children.find((c) => c.name.includes("line:bc:thay")) as unknown as { material: { linewidth: number } }).material.linewidth;
    const wAux = (fatLines.children.find((c) => c.name.includes("line:aux_bd:thay")) as unknown as { material: { linewidth: number } }).material.linewidth;
    expect(wInter).toBeGreaterThan(wBc);
    expect(wBc).toBeGreaterThan(wAux);

    // 5. Free vector3 (`render: "non_visual"`) never fabricates a 3D mesh, while directed Oxyz axes carry explicit ConeGeometry arrowheads
    const freeVec: SceneObject = {
      id: "v_ab",
      label: "u",
      type: "vector3",
      render: "non_visual",
      origin: "derived",
      producer: "construct_vector",
      depends: [],
    };
    expect(buildObject3D(freeVec, false, undefined, anchorPts)).toBeNull();

    const oxyz = dungTrucOxyzSuPham(anchorPts);
    const arrowTips: string[] = [];
    oxyz.traverse((n) => {
      if ((n as THREE.Mesh).isMesh && n.name.endsWith(":mui")) arrowTips.push(n.name);
    });
    expect(arrowTips).toEqual(["truc:Ox:mui", "truc:Oy:mui", "truc:Oz:mui"]);
  });
});

describe("Unified Visual, Pedagogical & Interaction Repair (§2–§5, §7)", () => {
  it("renders default semantic colors at default open without requiring hover or click (purple cutting plane 0.085/0.85, terracotta section #C85A32, teal certified height SA #0F766E)", () => {
    const sample = sampleById("thiet-dien-chop");
    const scene = withSubEntities(veKhongGian(sample.envelope.scene3d));
    const defaultHtml = renderToString(
      <AxoWorkspaceV62 scene={scene} de={sample.envelope.description} tieuDe={sample.title} />,
    );
    // Opens on the completed final pedagogical step by default so the full figure & semantic colors are immediately legible
    expect(defaultHtml).toContain("Bước 10/10");
    expect(defaultHtml).toContain("Dựng các giao tuyến và hoàn thiện thiết diện (MNPQ)");
    expect(defaultHtml).toContain("Thiết diện (MNPQ)");
    expect(defaultHtml).not.toContain("Thiết diện (NMQP)");

    // Cutting plane `mp` has matphang.html reference fill 0.085 (#6D28D9) and visible border 0.85 (2.7px) at default state
    const mp = scene.objects.find((o) => o.id === "mp")!;
    const anchorPts = scene.objects.filter((o) => o.xyz).map((o) => toVec3(o.xyz!));
    const builtMp = buildObject3D(
      mp,
      false,
      undefined,
      anchorPts,
      undefined,
      undefined,
      undefined,
      false,
      "primary",
      true,
      true,
      false,
      scene,
    )!;
    const mpSheet = (builtMp.getObjectByName("plane_sheet:mp") ?? builtMp) as THREE.Mesh;
    const mpFillMat = mpSheet.material as THREE.MeshBasicMaterial;
    const mpBorder = builtMp.getObjectByName("plane_border:mp") as THREE.Line;
    const mpBorderMat = mpBorder.material as THREE.LineBasicMaterial;
    expect(mpFillMat.color.getHex()).toBe(0x6d28d9);
    expect(mpFillMat.opacity).toBeCloseTo(0.085, 3);
    expect(mpBorderMat.color.getHex()).toBe(0x6d28d9);
    expect(mpBorderMat.opacity).toBeCloseTo(0.85, 2);

    // Hover on cutting plane subtly boosts stroke/fill without shifting hue to blue or cyan
    const hoveredMp = buildObject3D(
      mp,
      "hover",
      undefined,
      anchorPts,
      undefined,
      undefined,
      undefined,
      false,
      "primary",
      true,
      true,
      false,
      scene,
    )!;
    const hovBorderMat = (hoveredMp.getObjectByName("plane_border:mp") as THREE.Line).material as THREE.LineBasicMaterial;
    expect(hueDistanceDeg(hovBorderMat.color.getHex(), 0x6d28d9)).toBeLessThan(2);
    expect(hovBorderMat.opacity).toBeGreaterThan(mpBorderMat.opacity);

    // Certified height SA (`chieu_cao_SA` -> `chop::edge:A-S`) renders in #0F766E teal on canonical solid edges at default open
    const solid = scene.objects.find((o) => o.id === "chop")!;
    const defaultEdgeColors = new Map<string, number>([["chop::edge:A-S", 0x0f766e]]);
    const builtSolid = buildObject3D(
      solid,
      false,
      undefined,
      anchorPts,
      undefined,
      undefined,
      undefined,
      false,
      "primary",
      true,
      true,
      false,
      scene,
      defaultEdgeColors,
    )!;
    let saEdgeMatColor: number | null = null;
    let bcEdgeMatColor: number | null = null;
    builtSolid.traverse((node) => {
      const ce = node.userData?.canonicalEdge as { id: string } | undefined;
      if (ce?.id === "chop::edge:A-S") {
        const line = node.children.find((c) => (c as THREE.Line).isLine) as THREE.Line;
        saEdgeMatColor = (line.material as THREE.LineBasicMaterial).color.getHex();
      } else if (ce?.id === "chop::edge:B-C") {
        const line = node.children.find((c) => (c as THREE.Line).isLine) as THREE.Line;
        bcEdgeMatColor = (line.material as THREE.LineBasicMaterial).color.getHex();
      }
    });
    expect(saEdgeMatColor).toBe(0x0f766e);
    expect(bcEdgeMatColor).toBe(PHONG_CACH_SCENE3D.colors.canh);
  });

  it("constructs dependency-grounded pedagogical steps without floating future points and provides verified mathematical tooltips", () => {
    const sample = sampleById("thiet-dien-chop");
    const scene = withSubEntities(veKhongGian(sample.envelope.scene3d));
    const steps = pedagogicalStepList(scene);

    expect(steps).toHaveLength(10);
    // Raw legacy `thiet-dien-chop` in `geometry-samples.json` lacks base shape provenance (`day_ABCD.label = "Đáy ABCD"`), so Step 1 honestly avoids fabricating "hình vuông" (§3.2)
    expect(steps[0].title).toBe("Dựng mặt đáy ABCD");
    expect(steps[1].title).toBe("Dựng đường cao SA ⊥ (ABCD) tại A");
    expect(steps[2].title).toBe("Dựng các cạnh bên SB, SC, SD");
    expect(steps[3].title).toBe("Hoàn thiện hình chóp S.ABCD");
    expect(steps[7].title).toBe("Dựng mặt phẳng cắt (MNP)");
    expect(steps[7].subtitle).toContain("song song với mặt đáy (ABCD)");
    expect(steps[8].title).toBe("Xác định giao điểm Q = SD ∩ (MNP)");
    expect(steps[8].subtitle).toContain("SQ = QD");
    expect(steps[9].title).toBe("Dựng các giao tuyến và hoàn thiện thiết diện (MNPQ)");

    // Step 1 (`anchor = 1`): apex S is ungrounded and must NOT float prematurely before Step 2 (`SA ⊥ (ABCD)`)
    const ungroundedStep1 = ungroundedFreePointIdsAt(scene, steps[0].anchor);
    expect(ungroundedStep1.has("S")).toBe(true);
    expect(ungroundedFreePointIdsAt(scene, steps[1].anchor).has("S")).toBe(false);

    // Canonical cycle notation orders out-of-order polygon traversal `(N, M, Q, P)` into `(MNPQ)`
    expect(formatCycleNotation(["N", "M", "Q", "P"], ["M", "N", "P", "Q"])).toBe("(MNPQ)");

    // Verified mathematical tooltips provide meaningful mathematical facts and return null for bare unannotated edges
    const finalAnchor = steps[steps.length - 1].anchor;
    const tipM = buildVerifiedObjectTooltip(scene, "M", finalAnchor);
    expect(tipM).not.toBeNull();
    expect(tipM!.body).toContain("Trung điểm của SA");
    expect(tipM!.body).toContain("SM = MA");

    const tipQ = buildVerifiedObjectTooltip(scene, "Q", finalAnchor);
    expect(tipQ).not.toBeNull();
    expect(tipQ!.body).toContain("SD");
    expect(tipQ!.body).toContain("(MNP)");
    expect(tipQ!.body).toContain("SQ = QD");

    const tipMp = buildVerifiedObjectTooltip(scene, "mp", finalAnchor);
    expect(tipMp).not.toBeNull();
    expect(tipMp!.body).toContain("M, N, P");
    expect(tipMp!.body).toContain("(ABCD)");

    const tipSa = buildVerifiedObjectTooltip(scene, "chieu_cao_SA", finalAnchor);
    expect(tipSa).not.toBeNull();
    expect(tipSa!.body).toContain("Vuông góc");
    expect(tipSa!.body).toContain("ABCD");

    const tipSec = buildVerifiedObjectTooltip(scene, "thiet_dien", finalAnchor);
    expect(tipSec).not.toBeNull();
    expect(tipSec!.header).toBe("Thiết diện (MNPQ)");
    expect(tipSec!.body).toContain("MN ∥ AB");
    expect(tipSec!.body).not.toContain("hình vuông");

    const certRaw = structuredClone(sample.envelope.scene3d);
    certRaw.objects.find((o) => o.id === "day_ABCD")!.label = "Đáy ABCD là hình vuông";
    const certScene = withSubEntities(veKhongGian(certRaw));
    expect(buildVerifiedObjectTooltip(certScene, "thiet_dien", finalAnchor)?.body).toContain("hình vuông");

    // Bare solid edge without special height/witness relation returns null instead of merely repeating "Cạnh BC"
    expect(buildVerifiedObjectTooltip(scene, "chop::edge:B-C", finalAnchor)).toBeNull();

    // Non-cutting studied planes & hidden duplicate base planes across families
    const mpPerpSteps = pedagogicalStepList(withSubEntities(veKhongGian(sampleById("mp-vuong-goc-duong").envelope.scene3d)));
    expect(mpPerpSteps[mpPerpSteps.length - 1].title).toBe("Dựng mặt phẳng (α)");
    expect(mpPerpSteps.some((s) => s.title.includes("(ABCD)") && s.title.includes("mặt phẳng cắt"))).toBe(false);

    const volSteps = pedagogicalStepList(withSubEntities(veKhongGian(sampleById("the-tich-chop").envelope.scene3d)));
    expect(volSteps.map((s) => s.title)).toEqual([
      "Dựng mặt đáy ABCD",
      "Dựng đường cao SA ⊥ (ABCD) tại A",
      "Dựng các cạnh bên SB, SC, SD",
      "Hoàn thiện hình chóp S.ABCD",
    ]);
    expect(volSteps).toHaveLength(4);
    expect(volSteps.some((s) => /^Tính /u.test(s.title))).toBe(false);
    expect(volSteps.some((s) => s.title.includes("mặt phẳng cắt"))).toBe(false);

    const obliqueCylSteps = pedagogicalStepList(withSubEntities(veKhongGian(sampleById("tru-truc-xien").envelope.scene3d)));
    expect(obliqueCylSteps.map((s) => s.title)).toEqual([
      "Dựng hình trụ trục OO′",
    ]);
    const obliqueCylFullSteps = buildPedagogicalConstructionPlan(
      withSubEntities(veKhongGian(sampleById("tru-truc-xien").envelope.scene3d)),
    ).steps;
    expect(obliqueCylFullSteps.map((s) => s.title)).toEqual([
      "Dựng đường tròn đáy tâm O, bán kính OA của hình trụ",
      "Xác định tâm O′, dựng trục OO′ và đường tròn đáy tâm O′ của hình trụ",
      "Hoàn thiện mặt xung quanh hình trụ trục OO′",
    ]);

    const cylSecSteps = pedagogicalStepList(withSubEntities(veKhongGian(sampleById("tru-thiet-dien-tron").envelope.scene3d)));
    expect(cylSecSteps[cylSecSteps.length - 1].title).toBe("Dựng đường tròn thiết diện giao của hình trụ và (α)");
  });

  it("SVPR & C170 parity: origin='given', AUXILIARY_PLANE bounded patch, formation.steps angle timing & strict Section 0-2 arc gating", () => {
    const auxScene = {
      objects: [
        { id: "A", label: "A", notation: "A", type: "point3", render: "point_marker", origin: "given", producer: null, depends: [], xyz: ["0", "0", "0"], source: { provenance: "GIVEN_OBJECT" } },
        { id: "B", label: "B", notation: "B", type: "point3", render: "point_marker", origin: "given", producer: null, depends: [], xyz: ["2", "0", "0"], source: { provenance: "GIVEN_OBJECT" } },
        { id: "C", label: "C", notation: "C", type: "point3", render: "point_marker", origin: "given", producer: null, depends: [], xyz: ["0", "2", "0"], source: { provenance: "GIVEN_OBJECT" } },
        { id: "S", label: "S", notation: "S", type: "point3", render: "point_marker", origin: "given", producer: null, depends: [], xyz: ["0", "0", "2"], source: { provenance: "GIVEN_OBJECT" } },
        { id: "ln_SB", label: "SB", type: "line3", render: "line", origin: "given", producer: null, depends: ["S", "B"], point: ["0", "0", "2"], direction: ["2", "0", "-2"] },
        { id: "M", label: "M", notation: "M", type: "point3", render: "point_marker", origin: "derived", producer: "op.project_point_to_plane", depends: ["ln_SB", "pl_base"], xyz: ["1", "0", "0"] },
        { id: "seg_AM", label: "AM", type: "segment3", render: "segment", origin: "derived", producer: "angle_witness", depends: ["A", "M"], endpoint_ids: ["A", "M"], point_a: ["0", "0", "0"], point_b: ["1", "0", "0"], perpendicular_witness: { certificate: "exact", status: "PROVEN", can_present_as_proven: true, from: "B", foot_id: "M", foot: ["1", "0", "0"], on: "pl_base", marker: { u: ["1", "0", "0"], v: ["0", "1", "0"] } } },
        { id: "pl_base", label: "(ABC)", type: "plane3", render: "surface", origin: "given", producer: null, depends: [], point: ["0", "0", "0"], normal: ["0", "0", "1"] },
        { id: "pl_aux", label: "(SAM)", type: "plane3", render: "surface", origin: "derived", producer: "perp_face_altitude_witness", surface_role: "AUXILIARY_PLANE", polygon: [["0", "0", "0"], ["0", "0", "2"], ["1", "0", "0"]], point: ["0", "0", "0"], normal: ["0", "1", "0"], depends: ["S", "A", "M"] },
        {
          id: "kq_1",
          label: "Kết quả",
          type: "quantity",
          render: "readout",
          origin: "derived",
          producer: "goal.angle_line_plane",
          depends: ["ln_SB", "pl_base"],
          angle_construction: {
            schema: "angle-construction/1",
            relation: "line_plane",
            angle_domain: "[0°, 90°]",
            vertex: ["2", "0", "0"],
            vertex_id: "B",
            arms: [
              { to: ["0", "0", "2"], to_id: "S" },
              { to: ["0", "0", "0"], to_id: "A" },
            ],
            perpendicular: {
              from: ["0", "0", "2"],
              foot: ["0", "0", "0"],
              on: "pl_base",
              u: ["1", "0", "0"],
              v: ["0", "0", "1"],
            },
          },
        },
      ],
      events: [
        { step_index: 0, action: "INIT", object: "A", objects: ["A", "B", "C", "pl_base"], depends: [], explanation: "Base" },
        { step_index: 1, action: "CREATE", object: "S", objects: ["S", "ln_SB", "M", "seg_AM", "pl_aux"], depends: ["A", "B"], explanation: "Aux" },
        { step_index: 2, action: "HIGHLIGHT", object: "A", objects: ["B", "S", "A"], depends: ["ln_SB", "pl_base"], explanation: "Angle" },
      ],
      free_objects: [],
      formation: {
        steps: [
          { step_index: 0, step_id: "s0", created_ids: ["A", "B", "C", "pl_base"], visible_ids: ["A", "B", "C", "pl_base"], readout_ids: [], presentation_role: "CONSTRUCTION" },
          { step_index: 1, step_id: "s1", created_ids: ["S", "ln_SB", "M", "seg_AM", "pl_aux"], visible_ids: ["A", "B", "C", "S", "ln_SB", "M", "seg_AM", "pl_base", "pl_aux"], readout_ids: [], presentation_role: "CONSTRUCTION" },
          { step_index: 2, step_id: "s2", created_ids: ["kq_1"], visible_ids: ["A", "B", "C", "S", "ln_SB", "M", "seg_AM", "pl_base", "pl_aux"], readout_ids: ["kq_1"], presentation_role: "OBSERVATION", semantic_kind: "FINAL_RESULT" },
        ],
      },
    } as unknown as Scene3D;

    expect(isCertifiedGivenSceneObject(auxScene, auxScene.objects[0])).toBe(true);
    const auxObj = auxScene.objects.find((o) => o.id === "pl_aux")!;
    expect(classifySceneObjectSemantics(auxScene, auxObj).role).toBe("AUXILIARY_CONSTRUCTION");
    const adaptive = resolveAdaptivePlaneVisualization(auxScene, auxObj, auxScene.objects);
    expect(adaptive.mode).toBe("MINIMAL_GEOMETRY");
    expect(adaptive.reason).toBe("bounded_auxiliary_plane");
    expect(adaptive.patchVertices).toHaveLength(3);

    // Strict Section 0-2 gating: angle constructions & arcs stay hidden on step 0/1 until observation step 2
    expect(angleConstructionsAt(auxScene, 1, new Set(auxScene.objects.map((o) => o.id)))).toHaveLength(0);
    expect(resolveVerifiedAngleArcs(auxScene, auxScene.objects, { stepIndex: 1 })).toHaveLength(0);
    expect(angleConstructionsAt(auxScene, 2, new Set(auxScene.objects.map((o) => o.id))).length).toBeGreaterThanOrEqual(1);

    // C168/C169 backward compatibility on legacy sample without new optional fields
    const legacy = sceneOf(SAMPLES[0]!.id);
    expect(() => resolveCertifiedRightAngleMarkers(legacy, legacy.objects, { stepIndex: 0 })).not.toThrow();
    expect(() => resolveVerifiedAngleArcs(legacy, legacy.objects, { stepIndex: 0 })).not.toThrow();
  });

  it("SVPR Step 2: AUXILIARY_PLANE stays visible on solid faces, sphere references restrain opacity, multi-lateral prism edges stay neutral, edge_line_ref clamps, 90° arcs suppress, and non-section samples carry zero CUTTING_PLANE", () => {
    // 1. AUXILIARY_PLANE coinciding with a solid face is not hidden by isHiddenSolidFace
    const auxFaceScene = {
      free_objects: ["A", "B", "C"],
      objects: [
        { id: "A", type: "point3", origin: "free", depends: [], xyz: ["0", "0", "0"] },
        { id: "B", type: "point3", origin: "free", depends: [], xyz: ["2", "0", "0"] },
        { id: "C", type: "point3", origin: "free", depends: [], xyz: ["0", "2", "0"] },
        {
          id: "pl_aux_face",
          type: "plane3",
          origin: "derived",
          depends: ["A", "B", "C"],
          point: ["0", "0", "0"],
          normal: ["0", "0", "1"],
          coincides_with_solid_face: true,
          surface_role: "AUXILIARY_PLANE",
        },
        { id: "pl_solid_face", type: "plane3", origin: "derived", depends: ["A", "B", "C"], point: ["0", "0", "0"], normal: ["0", "0", "1"], coincides_with_solid_face: true, surface_role: "SOLID_FACE" },
      ],
      events: [{ action: "CREATE", object: "pl_aux_face", step_index: 0 }, { action: "CREATE", object: "pl_solid_face", step_index: 0 }],
    } as unknown as Scene3D;
    const hid = auxiliaryHiddenAt(auxFaceScene, 0, false, null);
    expect(hid.has("pl_aux_face")).toBe(false);
    expect(hid.has("pl_solid_face")).toBe(true);

    // 2. Inscribed/Circumscribed sphere reference great circles use restrained opacity/stroke
    for (const sphScene of [
      inCircumFixtures.insphere_square_pyramid.scene3d as unknown as Scene3D,
      circumFixture as unknown as Scene3D,
    ]) {
      const ball = sphScene.objects.find((o) => o.type === "curved_solid" && o.curved_kind === "ball");
      expect(ball).toBeDefined();
      const refPol = resolveSphereReferenceGreatCirclePolicy(sphScene, ball!);
      expect(refPol.frontOpacity).toBeLessThanOrEqual(0.5);
      expect(refPol.hiddenOpacity).toBeLessThanOrEqual(0.25);
    }

    // 3. Multi-lateral right prism edges do not flood teal while single pyramid perpendicular edge does
    const prismScene = {
      objects: [
        { id: "A", type: "point3", xyz: ["0", "0", "0"] },
        { id: "A'", type: "point3", xyz: ["0", "0", "2"] },
        { id: "B", type: "point3", xyz: ["2", "0", "0"] },
        { id: "B'", type: "point3", xyz: ["2", "0", "2"] },
        { id: "day", type: "polygon3", normal: ["0", "0", "1"], point: ["0", "0", "0"] },
        { id: "AA'", type: "segment3", depends: ["A", "A'"], formation_roles: ["CONSTRUCT_LATERAL_BOUNDARY", "CONSTRUCT_HEIGHT"], perpendicular_witness: { on: "day", foot: ["0", "0", "0"] } },
        { id: "BB'", type: "segment3", depends: ["B", "B'"], formation_roles: ["CONSTRUCT_LATERAL_BOUNDARY", "CONSTRUCT_HEIGHT"], perpendicular_witness: { on: "day", foot: ["2", "0", "0"] } },
      ],
    } as unknown as Scene3D;
    expect(isCertifiedPerpendicularLinearObject(prismScene, prismScene.objects[5]!)).toBe(false);
    expect(isCertifiedPerpendicularLinearObject(prismScene, prismScene.objects[6]!)).toBe(false);

    // 4. edge_line_ref clamps to defining segment endpoints when no collinear point extends outside
    const spanScene = {
      free_objects: ["A", "B"],
      objects: [
        { id: "A", type: "point3", origin: "free", depends: [], xyz: ["0", "0", "0"] },
        { id: "B", type: "point3", origin: "free", depends: [], xyz: ["2", "0", "0"] },
        { id: "edge_line_AB", type: "line3", origin: "derived", display_group: ["edge_line_ref"], depends: ["A", "B"], point: ["0", "0", "0"], direction: ["1", "0", "0"] },
      ],
    } as unknown as Scene3D;
    expect(resolveLineDisplaySpan(spanScene, spanScene.objects[2]!).mode).toBe("clamped_segment");

    // 5. vatDungGoc suppresses curved angle_arc when orthogonal (90°) and draws it for non-90° angles
    const grp90 = vatDungGoc({
      id: "ang90",
      relation: "line_line",
      vertex: [0, 0, 0],
      arms: [[1, 0, 0], [0, 1, 0]],
      rightAngles: [],
    });
    expect(grp90.children.some((ch) => ch.userData?.angle_arc === true)).toBe(false);
    expect(grp90.children.length).toBeGreaterThan(0);

    const grp60 = vatDungGoc({
      id: "ang60",
      relation: "line_line",
      vertex: [0, 0, 0],
      arms: [[1, 0, 0], [0.5, Math.sqrt(3) / 2, 0]],
      rightAngles: [],
    });
    expect(grp60.children.some((ch) => ch.userData?.angle_arc === true)).toBe(true);

    // 6. Official catalog non-section samples have zero CUTTING_PLANE tags, while genuine sections preserve theirs
    const advList = (advancedSamplesData as unknown as { samples: SampleItem[] }).samples;
    const allSamples = [...advList, ...SAMPLES];
    const nonSectionSamples = new Set([
      "khoang-cach-diem-mat-phang-nghieng",
      "goc-nhi-dien-hai-mat-phang",
      "khoang-cach-hai-duong-cheo-nhau",
      "oxyz-giao-diem-duong-mat",
      "mat-phang-tiep-xuc-mat-cau",
      "chop-mat-cau-ngoai-tiep",
      "vuong-goc-chop",
      "mp-vuong-goc-duong",
      "the-tich-chop",
    ]);
    for (const s of allSamples) {
      const objs = (s.envelope as unknown as { scene3d?: Scene3D })?.scene3d?.objects ?? [];
      if (nonSectionSamples.has(s.id)) {
        expect(objs.filter((o) => o.surface_role === "CUTTING_PLANE"), s.id).toHaveLength(0);
      }
      if (s.id === "chop-thiet-dien-ba-diem") {
        expect(objs.find((o) => o.id === "day")?.surface_role).toBe("SOLID_FACE");
        expect(objs.find((o) => o.id === "mp_MNP")?.surface_role).toBe("CUTTING_PLANE");
      }
    }

    // 7. Coplanar AUXILIARY_PLANE coinciding with solid face is NEVER treated as duplicate-hidden face,
    //    and two-point derived skew carrier / deps-empty edge_line_ref clamp cleanly inside solid while target lines stay infinite
    const auxSkewScene = {
      free_objects: ["S", "A", "B", "C", "B'"],
      events: [
        { step_index: 0, action: "INIT", object: null, depends: [], explanation: "Init" },
        { step_index: 1, action: "CREATE", object: "plane_aux_S_A_B", depends: ["S", "A", "B"], explanation: "Aux plane" },
        { step_index: 2, action: "CREATE", object: "dt_skew", depends: ["B", "C"], explanation: "Skew line" },
        { step_index: 3, action: "HIGHLIGHT", object: "seg_A_B", depends: ["A", "B"], explanation: "Common perp" },
      ],
      formation: {
        steps: [
          { step_index: 0, visible_ids: ["S", "A", "B", "C", "B'", "solid_main", "seg_A_B", "edge_ref_SB"], created_ids: ["S", "A", "B", "C", "B'", "solid_main", "seg_A_B", "edge_ref_SB"], focus_ids: ["solid_main"] },
          { step_index: 1, visible_ids: ["S", "A", "B", "C", "B'", "solid_main", "seg_A_B", "edge_ref_SB", "plane_aux_S_A_B"], created_ids: ["plane_aux_S_A_B"], focus_ids: ["plane_aux_S_A_B"] },
          { step_index: 2, visible_ids: ["S", "A", "B", "C", "B'", "solid_main", "seg_A_B", "edge_ref_SB", "plane_aux_S_A_B", "dt_skew"], created_ids: ["dt_skew"], focus_ids: ["dt_skew"] },
          { step_index: 3, visible_ids: ["S", "A", "B", "C", "B'", "solid_main", "seg_A_B", "edge_ref_SB", "plane_aux_S_A_B", "dt_skew"], created_ids: [], focus_ids: ["seg_A_B"] },
        ],
      },
      diagnostics: { dynamic_planner_used: true },
      objects: [
        { id: "S", type: "point3", origin: "free", xyz: ["0", "0", "2"] },
        { id: "A", type: "point3", origin: "free", xyz: ["0", "0", "0"] },
        { id: "B", type: "point3", origin: "free", xyz: ["2", "0", "0"] },
        { id: "C", type: "point3", origin: "free", xyz: ["0", "2", "0"] },
        { id: "B'", type: "point3", origin: "free", xyz: ["2", "0", "2"] },
        { id: "solid_main", type: "solid", origin: "given", vertex_ids: ["S", "A", "B", "C"], vertices: [["0", "0", "2"], ["0", "0", "0"], ["2", "0", "0"], ["0", "2", "0"]], faces: [[0, 1, 2], [0, 2, 3], [0, 3, 1], [1, 3, 2]] },
        {
          id: "seg_A_B",
          type: "segment3",
          origin: "given",
          depends: ["A", "B"],
          endpoint_ids: ["A", "B"],
          point_a: ["0", "0", "0"],
          point_b: ["2", "0", "0"],
          display_group: ["given", "target", "perp_witness"],
          formation_roles: ["CONSTRUCT_BASE"],
          perpendicular_witness: {
            relation: "common_perpendicular",
            from: "B",
            foot_id: "A",
            foot: ["0", "0", "0"],
            on: "edge_ref_SB",
            marker: { u: ["0", "0", "2"], v: ["2", "0", "0"] },
            second: { foot_id: "B", foot: ["2", "0", "0"], on: "dt_skew", marker: { u: ["-2", "2", "0"], v: ["-2", "0", "0"] } },
            can_present_as_proven: true,
            min_step: 3,
          },
        },
        { id: "edge_ref_SB", type: "line3", origin: "given", display_group: ["given", "edge_line_ref"], depends: [], point: ["0", "0", "0"], direction: ["0", "0", "2"] },
        { id: "dt_skew", type: "line3", origin: "derived", display_group: ["construction"], depends: ["B", "C"], point: ["2", "0", "0"], direction: ["-2", "2", "0"] },
        {
          id: "plane_aux_S_A_B",
          type: "plane3",
          render: "surface",
          origin: "derived",
          authoritative: false,
          surface_role: "AUXILIARY_PLANE",
          depends: ["S", "A", "B"],
          vertex_ids: ["S", "A", "B"],
          polygon: [["0", "0", "2"], ["0", "0", "0"], ["2", "0", "0"]],
          point: ["0", "0", "0"],
          normal: ["0", "1", "0"],
        },
      ],
    } as unknown as Scene3D;
    const rolesAux = resolveStepVisualRoles(auxSkewScene, 1, { auxiliaryShown: false, selectedId: null });
    expect(rolesAux.get("plane_aux_S_A_B")?.visible).toBe(true);
    expect(rolesAux.get("plane_aux_S_A_B")?.role).toBe("PRIMARY");
    expect(resolveLineDisplaySpan(auxSkewScene, auxSkewScene.objects.find((o) => o.id === "dt_skew")!).mode).toBe("clamped_segment");
    expect(resolveLineDisplaySpan(auxSkewScene, auxSkewScene.objects.find((o) => o.id === "edge_ref_SB")!).mode).toBe("clamped_segment");
    expect(classifySceneObjectSemantics(auxSkewScene, auxSkewScene.objects.find((o) => o.id === "seg_A_B")!, 0).role).toBe("BOUNDARY_AND_INTERSECTION");
    expect(classifySceneObjectSemantics(auxSkewScene, auxSkewScene.objects.find((o) => o.id === "seg_A_B")!, 3).role).toBe("CERTIFIED_RELATION_MARKER");
    // The renderer's stroke reads the same gate: a reused base edge is not painted as the witness before `min_step`.
    const segAB = { ...auxSkewScene.objects.find((o) => o.id === "seg_A_B")!, render: "segment" as const };
    const strokeAt = (step: number) => {
      let color: number | undefined;
      buildObject3D(
        segAB, false, undefined, [], undefined, undefined, undefined, undefined, undefined, undefined, undefined, undefined,
        auxSkewScene, undefined, undefined, undefined, undefined, step,
      )!.traverse((n) => { color ??= n.userData.nonCanonicalSegment?.color; });
      return color;
    };
    expect(strokeAt(0)).toBe(classifySceneObjectSemantics(auxSkewScene, segAB, 0).strokeColor);
    expect(strokeAt(0)).not.toBe(PHONG_CACH_SCENE3D.colors.line);
    expect(strokeAt(3)).toBe(PHONG_CACH_SCENE3D.colors.line);
    // A lateral edge known to be perpendicular from the start is the answer only from the step that reads it off.
    segAB.perpendicular_witness = { ...segAB.perpendicular_witness!, min_step: 1, goal_step: 3 };
    expect(strokeAt(1)).not.toBe(PHONG_CACH_SCENE3D.colors.line);
    expect(strokeAt(3)).toBe(PHONG_CACH_SCENE3D.colors.line);
  });

  it("emits dashed diagonal host segments for midpoints of uncovered vertex pairs in both 3D contract references and auxiliary helpers", () => {
    const midpointDiagScene = {
      objects: [
        { id: "A", type: "point3", origin: "given", xyz: ["0", "0", "0"] },
        { id: "B", type: "point3", origin: "given", xyz: ["4", "0", "0"] },
        { id: "C", type: "point3", origin: "given", xyz: ["4", "4", "0"] },
        { id: "D", type: "point3", origin: "given", xyz: ["0", "4", "0"] },
        { id: "S", type: "point3", origin: "given", xyz: ["0", "0", "4"] },
        {
          id: "solid_main",
          type: "solid",
          origin: "given",
          vertex_ids: ["A", "B", "C", "D", "S"],
          vertices: [["0", "0", "0"], ["4", "0", "0"], ["4", "4", "0"], ["0", "4", "0"], ["0", "0", "4"]],
          faces: [[0, 3, 2, 1], [0, 1, 4], [1, 2, 4], [2, 3, 4], [3, 0, 4]],
        },
        {
          id: "O",
          type: "point3",
          origin: "derived",
          producer: "construct_point.midpoint",
          depends: ["A", "C"],
          xyz: ["2", "2", "0"],
        },
        {
          id: "M",
          type: "point3",
          origin: "derived",
          producer: "construct_point.midpoint",
          depends: ["A", "B"],
          xyz: ["2", "0", "0"],
        },
      ],
      events: [],
    } as unknown as Scene3D;

    const hosts = implicitMidpointHostSegmentsAt(midpointDiagScene.objects);
    expect(hosts.map((h) => `${h.pointId}:${h.aId}-${h.bId}`)).toEqual(["O:A-C"]);

    const refGroup = buildContractReferenceGroup(midpointDiagScene, midpointDiagScene.objects, 0);
    expect(refGroup).not.toBeNull();
    const names = refGroup!.children.map((ch) => ch.name);
    expect(names).toContain("midpoint_host:O");
    expect(names).not.toContain("midpoint_host:M");
  });

  it("đường tròn lớn của bước dựng nền mặt cầu không bị coi là thiết diện: bán kính tham chiếu còn hiện", () => {
    // Cảnh thật đã phục vụ (C176 live, mặt cầu cắt bởi mặt phẳng): bước "Dựng đường tròn lớn … chứa bán kính IX".
    const plan = buildPedagogicalConstructionPlan(withSubEntities(structuredClone(sphereFoundationFixture) as unknown as Scene3D));
    const gcStep = plan.steps.find((s) => s.targetIds.includes("sph_main__great_circle"))!;
    const roles = resolveStepVisualRoles(plan.scene, gcStep.anchor, { auxiliaryShown: false, selectedId: null });
    expect(roles.get("sph_main__great_circle")?.visible).toBe(true);
    expect(roles.get("sph_main__radius")?.visible).toBe(true);
    expect(roles.get("sph_main__ref_pt")?.visible).toBe(true);
    // Thiết diện thật (C) vẫn khép điểm tham chiếu như trước.
    const secStep = plan.steps.find((s) => s.targetIds.includes("circ_sec"))!;
    const rolesSec = resolveStepVisualRoles(plan.scene, secStep.anchor, { auxiliaryShown: false, selectedId: null });
    expect(rolesSec.get("sph_main__ref_pt")?.visible).toBe(false);
  });
});

describe("a joined segment stops at its two named ends", () => {
  const P = (id: string, xyz: string[], origin = "given", depends: string[] = []) => ({ id, type: "point3", origin, depends, xyz }) as unknown as SceneObject;
  const co = { id: "ln_C_O", type: "line3", render: "line", origin: "derived", depends: ["C", "O"], point: ["4", "4", "0"], direction: ["-2", "-2", "0"] } as unknown as SceneObject;
  const solid = { id: "solid_main", type: "solid", origin: "given", depends: ["A", "B", "C", "S"], vertices: [["0", "0", "0"], ["4", "0", "0"], ["4", "4", "0"], ["2", "2", "5"]], faces: [[0, 1, 2]] } as unknown as SceneObject;
  const objects = [P("A", ["0", "0", "0"]), P("B", ["4", "0", "0"]), P("C", ["4", "4", "0"]), P("S", ["2", "2", "5"]), P("O", ["2", "2", "0"], "derived"), solid, co];

  it("is not pulled out to a vertex that happens to lie on the same line", () => {
    expect(resolveLineDisplaySpan({ objects }, co).mode).toBe("clamped_segment");
  });

  it("still reaches a foot constructed on its extension", () => {
    const span = resolveLineDisplaySpan({ objects: [...objects, P("K", ["1", "1", "0"], "derived", ["ln_C_O"])] }, co);
    expect(span.mode).toBe("extended_ray");
    expect(span.tRange?.[1]).toBeCloseTo(1.5);
  });
});

describe("studied-line colour follows the step that gives the line its role", () => {
  const ev = (step_index: number, object: string) =>
    ({ step_index, action: "create", object, depends: [], explanation: "" }) as unknown as Scene3D["events"][number];
  const scene: Scene3D = {
    free_objects: [],
    objects: [
      { id: "S", type: "point3", value: ["0", "0", "2"] },
      { id: "C", type: "point3", value: ["1", "1", "0"] },
      { id: "A", type: "point3", value: ["0", "0", "0"] },
      { id: "B", type: "point3", value: ["1", "0", "0"] },
      { id: "edge_S_C", type: "segment3", endpoint_ids: ["S", "C"], depends: ["S", "C"], formation_roles: ["CONSTRUCT_LATERAL_BOUNDARY"] },
      { id: "plane_base", type: "plane3", depends: ["A", "B", "C"], point: ["0", "0", "0"], normal: ["0", "0", "1"] },
      { id: "target_line", type: "line3", depends: ["S", "C"], display_group: ["target"], point: ["0", "0", "2"], direction: ["1", "1", "-2"] },
      { id: "angle_q", type: "quantity", value: "60", depends: ["target_line", "plane_base"], annotation: { kind: "angle" } },
    ] as SceneObject[],
    events: [ev(0, "S"), ev(0, "C"), ev(0, "A"), ev(0, "B"), ev(1, "edge_S_C"), ev(1, "plane_base"), ev(2, "target_line"), ev(3, "angle_q")],
  };
  const edge = scene.objects.find((o) => o.id === "edge_S_C")!;

  it("keeps a lateral edge structural until its target line and angle are on screen", () => {
    expect(isStudiedSpatialLineOrSegment(scene, edge, objectsAt(scene, 1))).toBe(false);
    expect(isStudiedSpatialLineOrSegment(scene, edge, objectsAt(scene, 3))).toBe(true);
    expect(classifySceneObjectSemantics(scene, edge, 1).strokeColor)
      .not.toBe(classifySceneObjectSemantics(scene, edge, 3).strokeColor);
  });

  it("colours a line built for the goal from its own creation step (the goal is stated by the problem)", () => {
    const line = scene.objects.find((o) => o.id === "target_line")!;
    const ownLine = { ...line, display_group: ["construction"] };
    const s2 = { ...scene, objects: scene.objects.map((o) => (o.id === line.id ? ownLine : o)) };
    expect(isStudiedSpatialLineOrSegment(s2, ownLine, objectsAt(s2, 2))).toBe(true);
  });

  it("keeps a given edge in edge ink until the angle that uses it is on screen", () => {
    const given = { ...edge, origin: "given" } as SceneObject;
    const s3 = {
      ...scene,
      objects: scene.objects
        .filter((o) => o.id !== "target_line")
        .map((o) => (o.id === "edge_S_C" ? given : o.id === "angle_q" ? { ...o, depends: ["edge_S_C", "plane_base"] } : o)),
      events: scene.events.filter((e) => e.object !== "target_line"),
    } as Scene3D;
    // Like a served scene: formation steps list what is drawn, and a quantity is never drawn.
    const drawn = [["S", "C", "A", "B"], ["S", "C", "A", "B", "edge_S_C", "plane_base"]];
    const served = {
      ...s3,
      objects: s3.objects.map((o) => (o.id === "angle_q"
        ? { ...o, visibility_lifecycle: { first_step: 3, hide_after_step: null, active_steps: [3], active_windows: [[3, 3]], reappear_steps: [] } } : o)),
      formation: { steps: [0, 1, 1, 1].map((k, step_index) => ({ step_index, visible_ids: drawn[k] })) },
    } as unknown as Scene3D;
    expect(isStudiedSpatialLineOrSegment(served, given, objectsAt(served, 2), 2)).toBe(false);
    expect(isStudiedSpatialLineOrSegment(served, given, objectsAt(served, 3), 3)).toBe(true);
    expect(classifySceneObjectSemantics(served, given, 2).strokeColor)
      .not.toBe(classifySceneObjectSemantics(served, given, 3).strokeColor);
  });
});

describe("an angle between two planes studies no carrier edge (LA_06: AB in [S, BC, A])", () => {
  const P = (id: string, xyz: string[]) => ({ id, type: "point3", origin: "given", depends: [], xyz }) as unknown as SceneObject;
  const ab = { id: "edge_A_B", type: "segment3", origin: "given", depends: ["A", "B"], endpoint_ids: ["A", "B"], display_group: ["given", "edge"] } as unknown as SceneObject;
  const sceneFor = (goalKind: string) => ({
    objects: [P("A", ["0", "0", "0"]), P("B", ["2", "0", "0"]), P("C", ["2", "2", "0"]), P("S", ["1", "1", "2"]), ab,
      { id: "q", type: "quantity", origin: "derived", value: "60", depends: ["edge_A_B", "S", "B", "C", "A"], annotation: { kind: "angle", role: "result", goal_kind: goalKind } }],
    events: [],
  }) as unknown as Scene3D;

  it("leaves the carrier edge in edge ink for a plane–plane angle", () => {
    expect(isStudiedSpatialLineOrSegment(sceneFor("angle_plane_plane"), ab)).toBe(false);
    expect(isStudiedSpatialLineOrSegment(sceneFor("dihedral_angle"), ab)).toBe(false);
  });

  it("still studies a line an angle between lines or a line and a plane is measured on", () => {
    expect(isStudiedSpatialLineOrSegment(sceneFor("angle_line_plane"), ab)).toBe(true);
  });
});

describe("two edges of the solid whose distance is asked are the studied lines", () => {
  const P = (id: string, xyz: string[]) => ({ id, type: "point3", origin: "given", depends: [], xyz }) as unknown as SceneObject;
  const E = (a: string, b: string, origin = "given") => ({ id: `edge_${a}_${b}`, type: "segment3", origin, depends: [a, b], endpoint_ids: [a, b] }) as unknown as SceneObject;
  const goal = (goalKind: string) => ({
    id: "q", type: "quantity", origin: "derived", value: "2", depends: ["edge_A_B", "edge_C_G", "edge_B_C", "A", "B", "C", "G"],
    annotation: { kind: "distance", role: "result", goal_kind: goalKind },
    visibility_lifecycle: { first_step: 2, hide_after_step: null, active_steps: [2], active_windows: [[2, 2]], reappear_steps: [] },
  }) as unknown as SceneObject;
  const [ab, cg, bc, other] = [E("A", "B"), E("C", "G"), E("B", "C", "derived"), E("A", "G")];
  const sceneFor = (goalKind: string) => ({
    objects: [P("A", ["0", "0", "0"]), P("B", ["2", "0", "0"]), P("C", ["2", "2", "0"]), P("G", ["2", "2", "2"]), ab, cg, bc, other, goal(goalKind)],
    events: [],
  }) as unknown as Scene3D;
  const studied = (kind: string, o: SceneObject, step: number) => {
    const s = sceneFor(kind);
    return isStudiedSpatialLineOrSegment(s, o, s.objects.filter((x) => x.type !== "quantity"), step);
  };

  it("marks both edges at the step that answers the question, not while the solid is being built", () => {
    for (const edge of [ab, cg]) {
      expect(studied("distance_skew_lines", edge, 1)).toBe(false);
      expect(studied("distance_skew_lines", edge, 2)).toBe(true);
    }
  });

  it("does not wait for a line of the question that this construction never draws", () => {
    const line = { id: "ln_A_B", type: "line3", origin: "given", depends: [], point: ["0", "0", "0"], direction: ["1", "0", "0"] } as unknown as SceneObject;
    const angle = { ...goal("angle_lines"), depends: ["ln_A_B", "edge_C_G"], annotation: { kind: "angle", role: "result", goal_kind: "angle_lines" } } as unknown as SceneObject;
    const base = sceneFor("angle_lines");
    const s = { ...base, objects: [...base.objects.filter((o) => o.id !== "q"), line, angle] } as Scene3D;
    const drawn = s.objects.filter((x) => x.type !== "quantity" && x.id !== "ln_A_B");
    expect(isStudiedSpatialLineOrSegment(s, ab, drawn, 1)).toBe(false);
    expect(isStudiedSpatialLineOrSegment(s, ab, drawn, 2)).toBe(true);
    expect(isStudiedSpatialLineOrSegment(s, other, drawn, 2)).toBe(false);
  });

  it("leaves the measured segment, every other edge and every other distance alone", () => {
    expect(studied("distance_skew_lines", bc, 2)).toBe(false);
    expect(studied("distance_skew_lines", other, 2)).toBe(false);
    expect(studied("distance_point_plane", ab, 2)).toBe(false);
  });
});

describe("explanation evidence stays inside its own step", () => {
  // A construction step followed by a result step of another goal: the coarser timeline merges the two events.
  const P = (id: string, xyz: string[]) => ({ id, type: "point3", producer: "given", depends: [], xyz, origin: "free" }) as unknown as SceneObject;
  const fsteps = [
    { step_index: 0, semantic_kind: "GEOMETRY_CONSTRUCTION", created_ids: ["A", "B", "C", "S"], learner_text: "Dựng tứ diện S.ABC có SA ⊥ (ABC).", pedagogical_category: "given" },
    { step_index: 1, semantic_kind: "GEOMETRY_CONSTRUCTION", created_ids: ["H", "seg_A_H"], learner_text: "Trong (SAB), kẻ AH ⊥ SB tại H.", justification_text: "Vì BC ⊥ AB và BC ⊥ SA nên BC ⊥ (SAB), suy ra BC ⊥ AH.", pedagogical_category: "constructed" },
    { step_index: 2, semantic_kind: "FINAL_RESULT", created_ids: ["q"], learner_text: "Khối tứ diện có thể tích được xác định.", justification_text: "Vì mặt cầu ngoại tiếp có tâm cách đều bốn đỉnh nên bán kính bằng khoảng cách từ tâm tới S.", pedagogical_category: "derived" },
  ].map((st, i, all) => ({ step_id: `pstep_${i}`, visible_ids: all.slice(0, i + 1).flatMap((x) => x.created_ids), focus_ids: st.created_ids, highlighted_ids: [], readout_ids: [], depends_on: [], active_goal_groups: ["q"], ...st }));
  const merged = {
    free_objects: ["A", "B", "C", "S"],
    objects: [P("A", ["0", "0", "0"]), P("B", ["2", "0", "0"]), P("C", ["2", "2", "0"]), P("S", ["0", "0", "2"]),
      { id: "H", type: "point3", producer: "op.project_point_to_line", depends: ["A", "S", "B"], xyz: ["1", "0", "1"], origin: "derived" },
      { id: "seg_A_H", type: "segment3", producer: "op.project_point_to_line", depends: ["A", "H"], endpoint_ids: ["A", "H"], origin: "derived" },
      { id: "q", type: "quantity", producer: "measure", depends: ["seg_A_H"], value: "√2", origin: "derived" }] as SceneObject[],
    formation: { steps: fsteps },
    events: fsteps.map((st) => ({ step_index: st.step_index, action: st.step_index ? "CREATE" : "INIT", object: st.created_ids[0], objects: st.created_ids, depends: [], explanation: st.learner_text, learner_text: st.learner_text, justification_text: st.justification_text })),
    diagnostics: { dynamic_planner_used: true },
  } as unknown as Scene3D;

  it("never quotes a justification that only a neighbouring step carries", () => {
    expect(geometryTimeline(merged).map((g) => [g.start, g.end])).toEqual([[0, 0], [1, 2]]);
    const all = [{ id: "merged-timeline-group", envelope: { scene3d: merged } } as unknown as SampleItem,
      ...(advancedSamplesData as unknown as { samples: SampleItem[] }).samples, ...SAMPLES];
    let checked = 0;
    for (const sample of all) {
      const scene = sample.envelope?.scene3d;
      if (!scene?.events?.length) continue;
      const own = (lo: number, hi: number) =>
        new Set(scene.events.filter((e) => e.step_index >= lo && e.step_index <= hi).map((e) => e.justification_text?.trim()).filter(Boolean));
      for (const st of pedagogicalStepList(scene)) {
        const mine = own(st.startAnchor, st.anchor);
        const others = [...own(-Infinity, st.startAnchor - 1), ...own(st.anchor + 1, Infinity)].filter((t) => !mine.has(t));
        const ev = buildPedagogicalStepNarration(scene, st).detailedEvidence;
        checked += ev.length;
        expect(ev.filter((x) => others.includes(x.trim())), `${sample.id} step ${st.index + 1}`).toEqual([]);
      }
    }
    expect(checked).toBeGreaterThan(0);
  });
});

describe("an intersection point found off the drawn cutting-plane triangle is tied to it by a coplanar guide", () => {
  // Regular-pyramid frame (Gram [[16,-8,0],[-8,16,0],[0,0,16]]): world coordinates are rounded, so incidence must not
  // be tested exactly on them; H = TO ∩ (MI1J1) comes from `section.edge_intersection` (no line object in depends).
  const P = (id: string, xyz: string[], extra: Partial<SceneObject> = {}) =>
    ({ id, type: "point3", label: id, notation: id, render: "point_marker", origin: "given", producer: null, depends: [], xyz, ...extra }) as unknown as SceneObject;
  const objects = [
    P("M", ["0", "0", "0"]), P("N", ["1", "0", "0"]), P("O", ["1", "1", "0"]), P("P", ["0", "1", "0"]), P("T", ["0", "0", "1"]),
    { id: "solid_main", type: "solid", label: "Hình chóp", render: "mesh", origin: "given", producer: null, depends: ["T", "M", "N", "O", "P"],
      vertex_ids: ["T", "M", "N", "O", "P"], vertices: [["0", "0", "1"], ["0", "0", "0"], ["1", "0", "0"], ["1", "1", "0"], ["0", "1", "0"]],
      faces: [[1, 2, 3, 4], [0, 1, 2], [0, 2, 3], [0, 3, 4], [0, 4, 1]] } as unknown as SceneObject,
    P("I1", ["1/2", "0", "1/2"], { origin: "derived", producer: "op.midpoint_segment", depends: ["T", "N"] } as Partial<SceneObject>),
    P("J1", ["0", "1/2", "1/2"], { origin: "derived", producer: "op.midpoint_segment", depends: ["T", "P"] } as Partial<SceneObject>),
    { id: "mp_target", type: "plane3", label: "(MI1J1)", render: "surface", origin: "derived", producer: "op.plane_through_three_points",
      depends: ["M", "I1", "J1"], point: ["0", "0", "0"], normal: ["-1/4", "-1/4", "1/4"], surface_role: "CUTTING_PLANE" } as unknown as SceneObject,
    P("H", ["1/3", "1/3", "2/3"], { origin: "derived", producer: "section.edge_intersection", depends: ["solid_main", "mp_target"] } as Partial<SceneObject>),
  ];
  const at = (id: string) => (id === "H" ? 2 : id === "mp_target" ? 1 : 0);
  const raw = {
    free_objects: [], objects, chart_metric: [["16", "-8", "0"], ["-8", "16", "0"], ["0", "0", "16"]],
    events: objects.map((o) => ({ step_index: at(o.id), action: at(o.id) ? "CREATE" : "INIT", object: o.id, objects: [o.id], depends: [], explanation: "" })),
  } as unknown as Scene3D;

  it("does not synthesize premature face-coplanar coplanar_guide edges (H-I1 / H-J1 come from explicit backend section.face_trace steps)", () => {
    const scene = veKhongGian(raw);
    const names = (buildContractReferenceGroup(scene, objectsAt(scene, 2), 2)?.children ?? []).map((c) => c.name);
    expect(names).not.toContain("coplanar_guide:H:I1");
    expect(names).not.toContain("coplanar_guide:H:J1");
  });
});

describe("a projection foot that falls outside the face of its plane is tied to that plane by a coplanar guide", () => {
  // Parallelogram base with an obtuse angle at B: the foot of A on (SBC) lies off triangle SBC (as for a rhombus with
  // ∠BAD = 60°). The foot of D on the same plane lies on the face and needs no guide.
  const P = (id: string, xyz: string[], extra: Partial<SceneObject> = {}) =>
    ({ id, type: "point3", label: id, notation: id, render: "point_marker", origin: "given", producer: null, depends: [], xyz, ...extra }) as unknown as SceneObject;
  const foot = (id: string, from: string, xyz: string[]) =>
    P(id, xyz, { origin: "derived", producer: "op.project_point_to_plane", depends: [from, "mat_SBC"] } as Partial<SceneObject>);
  const objects = [
    P("A", ["0", "0", "0"]), P("B", ["1", "0", "0"]), P("C", ["2", "1", "0"]), P("D", ["1", "1", "0"]), P("S", ["0", "0", "1"]),
    { id: "solid_main", type: "solid", label: "Hình chóp", render: "mesh", origin: "given", producer: null, depends: ["S", "A", "B", "C", "D"],
      vertex_ids: ["S", "A", "B", "C", "D"], vertices: [["0", "0", "1"], ["0", "0", "0"], ["1", "0", "0"], ["2", "1", "0"], ["1", "1", "0"]],
      faces: [[1, 2, 3, 4], [0, 1, 2], [0, 2, 3], [0, 3, 4], [0, 4, 1]] } as unknown as SceneObject,
    { id: "mat_SBC", type: "plane3", label: "(SBC)", render: "surface", origin: "given", producer: null, depends: [],
      point: ["0", "0", "1"], normal: ["1", "-1", "1"] } as unknown as SceneObject,
    foot("H", "A", ["1/3", "-1/3", "1/3"]),
    foot("K", "D", ["4/3", "2/3", "1/3"]),
  ];
  const at = (id: string) => (id === "H" || id === "K" ? 2 : id === "mat_SBC" ? 1 : 0);
  const raw = {
    free_objects: [], objects,
    events: objects.map((o) => ({ step_index: at(o.id), action: at(o.id) ? "CREATE" : "INIT", object: o.id, objects: [o.id], depends: [], explanation: "" })),
  } as unknown as Scene3D;

  it("guides H (off the face) to a point of (SBC) and leaves K (on the face) alone", () => {
    const scene = veKhongGian(raw);
    const names = (buildContractReferenceGroup(scene, objectsAt(scene, 2), 2)?.children ?? []).map((c) => c.name);
    expect(names.some((n) => n.startsWith("coplanar_guide:H:"))).toBe(true);
    expect(names.some((n) => n.startsWith("coplanar_guide:K:"))).toBe(false);
  });
});

describe("non-orthogonal chart_metric perpendicular certification, edge_line_ref coloring, and unified auxiliary lifecycle", () => {
  it("certifies perpendicular segments and right-angle markers after Cholesky world transform on a 60° rhombus chart", () => {
    // Rhombus ABCD with ∠BAD = 60° (Gram [[4,2,0],[2,4,0],[0,0,4]]), SA ⊥ (ABCD), M = proj(A, BC) = (1, -1/2, 0).
    // Vector AM = (1, -1/2, 0), BC = (0, 1, 0): Gram dot = 4*0 + 2*(1*1 + 0) + 4*(-1/2*1) = 0 (orthogonal in exact chart!).
    const P = (id: string, xyz: string[], extra: Partial<SceneObject> = {}) =>
      ({ id, type: "point3", label: id, notation: id, render: "point_marker", origin: "given", producer: null, depends: [], xyz, ...extra }) as unknown as SceneObject;
    const raw = {
      free_objects: [],
      chart_metric: [["4", "2", "0"], ["2", "4", "0"], ["0", "0", "4"]],
      objects: [
        P("A", ["0", "0", "0"]), P("B", ["1", "0", "0"]), P("C", ["1", "1", "0"]), P("D", ["0", "1", "0"]), P("S", ["0", "0", "1"]),
        P("M", ["1", "-1/2", "0"], { origin: "derived", depends: ["A", "ln_B_C"] }),
        {
          id: "solid_main", type: "solid", label: "S.ABCD", render: "mesh", origin: "given", producer: null,
          depends: ["S", "A", "B", "C", "D"], vertex_ids: ["S", "A", "B", "C", "D"],
          vertices: [["0", "0", "1"], ["0", "0", "0"], ["1", "0", "0"], ["1", "1", "0"], ["0", "1", "0"]],
          faces: [[1, 2, 3, 4], [0, 1, 2], [0, 2, 3], [0, 3, 4], [0, 4, 1]],
        } as unknown as SceneObject,
        {
          id: "ln_B_C", type: "line3", label: "BC", notation: "BC", render: "line", origin: "given", producer: null,
          depends: ["B", "C"], point: ["1", "0", "0"], direction: ["0", "1", "0"],
          display_group: ["given", "edge_line_ref"], visual_role: "construction_helper",
        } as unknown as SceneObject,
        {
          id: "seg_A_M", type: "segment3", label: "AM", notation: "AM", render: "line", origin: "derived", producer: null,
          depends: ["A", "M"], endpoint_ids: ["A", "M"], endpoints: [["0", "0", "0"], ["1", "-1/2", "0"]],
          display_group: ["construction"],
          perpendicular_witness: {
            status: "PROVEN",
            from: "A",
            foot: ["1", "-1/2", "0"],
            foot_id: "M",
            on: "ln_B_C",
            marker: { u: ["0", "1", "0"], v: ["-1", "1/2", "0"] },
          },
        } as unknown as SceneObject,
      ],
      events: [
        { step_index: 0, action: "INIT", object: "solid_main", objects: ["A", "B", "C", "D", "S", "solid_main", "ln_B_C"], depends: [], explanation: "Dựng hình" },
        { step_index: 1, action: "CREATE", object: "seg_A_M", objects: ["M", "seg_A_M"], depends: ["A", "ln_B_C"], explanation: "Hạ AM ⊥ BC" },
      ],
    } as unknown as Scene3D;

    const worldScene = veKhongGian(raw);
    const segAM = worldScene.objects.find((o) => o.id === "seg_A_M")!;
    const lnBC = worldScene.objects.find((o) => o.id === "ln_B_C")!;

    expect(isCertifiedPerpendicularLinearObject(worldScene, segAM)).toBe(true);
    expect(classifySceneObjectSemantics(worldScene, segAM).strokeColor).toBe(PHONG_CACH_SCENE3D.colors.line);
    const markers = resolveCertifiedRightAngleMarkers(worldScene, worldScene.objects);
    expect(markers.some((m) => m.footId === "M")).toBe(true);

    // Carrier edge_line_ref is never promoted to primary Cobalt spatial line unless it is a goal target
    expect(isPrimarySpatialLine(lnBC, worldScene)).toBe(false);
    expect(classifySceneObjectSemantics(worldScene, lnBC).strokeColor).not.toBe(0x2563eb);
  });

  it("enforces reappear_steps precedence and keeps superseded_math_helper & SOLID_FACE_DUPLICATE_PLANE hidden under auxiliaryShown", () => {
    const P = (id: string, xyz: string[]) =>
      ({ id, type: "point3", label: id, notation: id, render: "point_marker", origin: "given", producer: null, depends: [], xyz }) as unknown as SceneObject;
    const scene = veKhongGian({
      free_objects: [],
      objects: [
        P("A", ["0", "0", "0"]), P("B", ["2", "0", "0"]), P("C", ["2", "2", "0"]), P("D", ["0", "2", "0"]), P("S", ["0", "0", "2"]),
        {
          id: "solid_main", type: "solid", label: "S.ABCD", render: "mesh", origin: "given", producer: null,
          depends: ["S", "A", "B", "C", "D"], vertex_ids: ["S", "A", "B", "C", "D"],
          vertices: [["0", "0", "2"], ["0", "0", "0"], ["2", "0", "0"], ["2", "2", "0"], ["0", "2", "0"]],
          faces: [[1, 2, 3, 4], [0, 1, 2], [0, 2, 3], [0, 3, 4], [0, 4, 1]],
        } as unknown as SceneObject,
        {
          id: "day_ABCD", type: "plane3", label: "(ABCD)", notation: "(ABCD)", render: "surface", origin: "given", producer: null,
          depends: ["A", "B", "C"], point: ["0", "0", "0"], normal: ["0", "0", "1"],
          coincides_with_solid_face: true, visual_role: "solid_face_plane",
        } as unknown as SceneObject,
        {
          id: "ln_sup", type: "line3", label: "d", notation: "d", render: "line", origin: "derived", producer: null,
          depends: ["S", "A"], point: ["0", "0", "0"], direction: ["0", "0", "1"],
          visual_role: "superseded_math_helper",
        } as unknown as SceneObject,
        {
          id: "aux_reappear", type: "segment3", label: "AC", notation: "AC", render: "line", origin: "derived", producer: null,
          depends: ["A", "C"], endpoint_ids: ["A", "C"], endpoints: [["0", "0", "0"], ["2", "2", "0"]],
          visual_role: "construction_helper",
          visibility_lifecycle: { first_step: 1, hide_after_step: 1, active_windows: [[1, 1]], reappear_steps: [3], goal_group_ids: ["q1"] },
        } as unknown as SceneObject,
      ],
      events: [
        { step_index: 0, action: "INIT", object: "solid_main", objects: ["A", "B", "C", "D", "S", "solid_main", "day_ABCD"], depends: [], explanation: "Dựng hình" },
        { step_index: 1, action: "CREATE", object: "aux_reappear", objects: ["aux_reappear", "ln_sup"], depends: ["A", "C"], explanation: "Dựng AC" },
        { step_index: 2, action: "CREATE", object: null, objects: [], depends: [], explanation: "Bước trung gian" },
        { step_index: 3, action: "CREATE", object: null, objects: [], depends: ["aux_reappear"], explanation: "Tái sử dụng AC" },
      ],
      formation: {
        steps: [
          { step_index: 0, step_id: "s0", created_ids: ["A", "B", "C", "D", "S", "solid_main", "day_ABCD"], visible_ids: ["A", "B", "C", "D", "S", "solid_main", "day_ABCD"] },
          { step_index: 1, step_id: "s1", created_ids: ["aux_reappear", "ln_sup"], visible_ids: ["A", "B", "C", "D", "S", "solid_main", "day_ABCD", "aux_reappear", "ln_sup"] },
          { step_index: 2, step_id: "s2", created_ids: [], retired_ids: ["aux_reappear"], visible_ids: ["A", "B", "C", "D", "S", "solid_main", "day_ABCD", "ln_sup"] },
          { step_index: 3, step_id: "s3", created_ids: [], reappear_ids: ["aux_reappear"], visible_ids: ["A", "B", "C", "D", "S", "solid_main", "day_ABCD", "ln_sup", "aux_reappear"] },
        ],
      },
    } as unknown as Scene3D);

    const auxObj = scene.objects.find((o) => o.id === "aux_reappear")!;
    expect(isObjectActiveAtStepByContract(scene, auxObj, 1)).toBe(true);
    expect(isObjectActiveAtStepByContract(scene, auxObj, 2)).toBe(false);
    expect(isObjectActiveAtStepByContract(scene, auxObj, 3)).toBe(true);

    // superseded_math_helper stays hidden even when auxiliaryShown = true (unless directly selected)
    expect(auxiliaryHiddenAt(scene, 1, true, null).has("ln_sup")).toBe(true);
    expect(resolveStepVisualRoles(scene, 1, { auxiliaryShown: true, selectedId: null }).get("ln_sup")?.visible).toBe(false);
    expect(resolveStepVisualRoles(scene, 1, { auxiliaryShown: true, selectedId: "ln_sup" }).get("ln_sup")?.visible).toBe(true);

    // SOLID_FACE_DUPLICATE_PLANE stays hidden even when auxiliaryShown = true (only direct selection reveals it)
    const dayObj = scene.objects.find((o) => o.id === "day_ABCD")!;
    expect(resolvePlaneSectionVisibility(scene, dayObj, 1, true, null).visible).toBe(false);
    expect(resolvePlaneSectionVisibility(scene, dayObj, 1, false, "day_ABCD").visible).toBe(true);

    // Shared resolveEffectiveHiddenAux respects contract retirement cleanly
    const hiddenAt2 = auxiliaryHiddenAt(scene, 2, false, null);
    const rolesAt2 = resolveStepVisualRoles(scene, 2, { auxiliaryShown: false, selectedId: null });
    expect(resolveEffectiveHiddenAux(scene, 2, hiddenAt2, rolesAt2).has("aux_reappear")).toBe(true);
    const hiddenAt3 = auxiliaryHiddenAt(scene, 3, false, null);
    const rolesAt3 = resolveStepVisualRoles(scene, 3, { auxiliaryShown: false, selectedId: null });
    expect(resolveEffectiveHiddenAux(scene, 3, hiddenAt3, rolesAt3).has("aux_reappear")).toBe(false);
  });

  it("reads certified_given_dimensions on canonical library samples through the unified given pipeline and keeps active solid-face carriers tinted via reused_ids", () => {
    const sample3 = (advancedSamplesData as unknown as { samples: { id: string; envelope: { scene3d: Scene3D } }[] })
      .samples.find((s) => s.id === "khoang-cach-diem-mat-phang-nghieng")!;
    const sc3 = sample3.envelope.scene3d;
    const givenDims = certifiedHybridGivenDimensions(sc3);
    expect(givenDims.map((d) => `${d.notation}=${d.valueDisplay}`)).toEqual(["AB=3", "BC=4", "SA=6"]);
    expect(sc3.base_right_angles?.length).toBe(1);
    expect(sc3.base_right_angles?.[0]?.vertex_id).toBe("B");

    const sample6 = (advancedSamplesData as unknown as { samples: { id: string; envelope: { scene3d: Scene3D } }[] })
      .samples.find((s) => s.id === "lang-tru-tam-giac-thiet-dien")!;
    expect(sample6.envelope.scene3d.base_right_angles?.length).toBe(1);
    expect(sample6.envelope.scene3d.equal_segment_marks?.length).toBeGreaterThanOrEqual(3);

    // Bounded solid-face carrier stays tinted during the following step that reuses it ("Trong (SAB), kẻ AH ⊥ SB")
    const faceScene: Scene3D = {
      free_objects: ["A", "B", "C", "S"],
      objects: [
        { id: "A", type: "point3", render: "point_marker", label: "A", origin: "given", producer: null, depends: [], xyz: ["0", "0", "0"] },
        { id: "B", type: "point3", render: "point_marker", label: "B", origin: "given", producer: null, depends: [], xyz: ["3", "0", "0"] },
        { id: "C", type: "point3", render: "point_marker", label: "C", origin: "given", producer: null, depends: [], xyz: ["3", "4", "0"] },
        { id: "S", type: "point3", render: "point_marker", label: "S", origin: "given", producer: null, depends: [], xyz: ["0", "0", "6"] },
        {
          id: "solid_main",
          type: "solid",
          render: "mesh",
          label: "S.ABC",
          origin: "given",
          producer: null,
          depends: ["A", "B", "C", "S"],
          vertex_ids: ["A", "B", "C", "S"],
          vertices: [["0", "0", "0"], ["3", "0", "0"], ["3", "4", "0"], ["0", "0", "6"]],
          faces: [[0, 1, 2], [0, 1, 3], [1, 2, 3], [2, 0, 3]],
        },
        {
          id: "base_poly_ABC",
          type: "polygon3",
          render: "polygon",
          label: "(ABC)",
          origin: "given",
          producer: null,
          depends: ["A", "B", "C"],
          surface_role: "BASE_REGION",
          vertex_ids: ["A", "B", "C"],
          vertices: [["0", "0", "0"], ["3", "0", "0"], ["3", "4", "0"]],
        },
        {
          id: "plane_aux_S_A_B",
          type: "plane3",
          render: "surface",
          label: "Mặt bên (SAB)",
          notation: "(SAB)",
          origin: "derived",
          producer: "perp_face_altitude_witness",
          depends: ["S", "A", "B"],
          surface_role: "SOLID_FACE",
          visual_role: "solid_face_plane",
          coincides_with_solid_face: true,
          point: ["0", "0", "0"],
          normal: ["0", "1", "0"],
          visibility_lifecycle: { first_step: 1, hide_after_step: null, active_steps: [1, 2], active_windows: [[1, 2]] },
        },
      ],
      events: [
        { step_index: 0, action: "CREATE", object: "solid_main", objects: ["A", "B", "C", "S", "base_poly_ABC", "solid_main"], depends: [], explanation: "Dựng S.ABC." },
        { step_index: 1, action: "CREATE", object: "plane_aux_S_A_B", objects: ["plane_aux_S_A_B"], depends: ["S", "A", "B"], explanation: "Xét mặt (SAB)." },
        { step_index: 2, action: "STEP", object: "A", objects: ["A"], depends: ["plane_aux_S_A_B"], explanation: "Trong (SAB), kẻ AH ⊥ SB." },
      ],
      formation: {
        steps: [
          { step_index: 0, visible_ids: ["A", "B", "C", "S", "base_poly_ABC", "solid_main"], focus_ids: ["solid_main"], created_ids: ["A", "B", "C", "S", "base_poly_ABC", "solid_main"], readout_ids: [], learner_text: "Dựng S.ABC." },
          { step_index: 1, visible_ids: ["A", "B", "C", "S", "base_poly_ABC", "solid_main", "plane_aux_S_A_B"], focus_ids: ["plane_aux_S_A_B"], created_ids: ["plane_aux_S_A_B"], readout_ids: [], learner_text: "Xét mặt (SAB)." },
          { step_index: 2, visible_ids: ["A", "B", "C", "S", "base_poly_ABC", "solid_main", "plane_aux_S_A_B"], focus_ids: ["A"], created_ids: [], reused_ids: ["plane_aux_S_A_B"], readout_ids: [], learner_text: "Trong (SAB), kẻ AH ⊥ SB." },
        ],
      },
    };
    const overlaysAt2 = resolveSolidFaceDuplicateCarrierPolygons(faceScene, 2, null);
    expect(overlaysAt2.some((ov) => ov.planeId === "plane_aux_S_A_B")).toBe(true);
  });

  it("retires extended cutting planes on post-section curved-solid radius/triangle steps while preserving tangent planes and perpendicular markers at the foot", () => {
    const advSamples = (advancedSamplesData as unknown as { samples: SampleItem[] }).samples;
    const sceneAny = (id: string): Scene3D => {
      const found = advSamples.find((s) => s.id === id);
      if (!found) throw new Error(`Missing advanced geometry sample: ${id}`);
      return veKhongGian(found.envelope.scene3d);
    };

    // 1. Sphere secant sample (`mat-cau-cat-mat-phang`): (P) visible while cutting & forming (C), retires on IM/HM radius steps, restores on backward scrub / aux / select
    const sphereSec = sceneAny("mat-cau-cat-mat-phang");
    const mpSphere = sphereSec.objects.find((o) => o.id === "mp_P")!;
    const circleStep = sphereSec.events.find((e) => e.object === "C")!.step_index;
    const finalStep = sphereSec.events[sphereSec.events.length - 1]!.step_index;

    const atCircle = resolvePlaneSectionVisibility(sphereSec, mpSphere, circleStep, false, null);
    expect(atCircle.visible).toBe(true);
    expect(atCircle.lifecycleStage).toBe("attenuated_support");

    const atFinal = resolvePlaneSectionVisibility(sphereSec, mpSphere, finalStep, false, null);
    expect(atFinal.visible).toBe(false);
    expect(atFinal.lifecycleStage).toBe("retired_scaffold");
    expect(atFinal.showPlaneLabel).toBe(false);

    // Restorable via auxiliary toggle, direct selection, or scrubbing back to circle creation step
    expect(resolvePlaneSectionVisibility(sphereSec, mpSphere, finalStep, true, null).visible).toBe(true);
    expect(resolvePlaneSectionVisibility(sphereSec, mpSphere, finalStep, false, "mp_P").visible).toBe(true);
    expect(resolvePlaneSectionVisibility(sphereSec, mpSphere, circleStep, false, null).visible).toBe(true);

    // Perpendicular witness on IH ⊥ (P) stays rendered when (P) retires because section circle (C) grounds the foot H
    const ihObj = sphereSec.objects.find((o) => o.id === "doan_IH")!;
    const visibleWithoutPlane = objectsAt(sphereSec, finalStep).filter((o) => o.id !== "mp_P");
    const builtIH = buildObject3D(
      ihObj,
      false,
      undefined,
      diemHuuHan(visibleWithoutPlane),
      undefined,
      undefined,
      undefined,
      false,
      "primary",
      true,
      true,
      false,
      sphereSec,
      new Map(),
      new Set(),
      undefined,
      visibleWithoutPlane,
      finalStep,
    )!;
    expect(builtIH).toBeTruthy();
    let hasPerpMarker = false;
    builtIH.traverse((node) => {
      if (node.name === "perp_marker:doan_IH") hasPerpMarker = true;
    });
    expect(hasPerpMarker).toBe(true);

    // 2. Cone parallel cut (`hinh-non-cat-song-song-day`): (P) visible up to circle (C), retires on post-section IM/IN steps
    const coneSec = sceneAny("hinh-non-cat-song-song-day");
    const mpCone = coneSec.objects.find((o) => o.id === "mp_P")!;
    const coneCircleStep = coneSec.events.find((e) => e.object === "C")!.step_index;
    const coneFinalStep = coneSec.events[coneSec.events.length - 1]!.step_index;
    expect(resolvePlaneSectionVisibility(coneSec, mpCone, coneCircleStep, false, null).visible).toBe(true);
    const coneFinalVis = resolvePlaneSectionVisibility(coneSec, mpCone, coneFinalStep, false, null);
    expect(coneFinalVis.visible).toBe(false);
    expect(coneFinalVis.lifecycleStage).toBe("retired_scaffold");
    expect(resolvePlaneSectionVisibility(coneSec, mpCone, coneFinalStep, true, null).visible).toBe(true);

    // 3. Negative control: sphere tangent plane (`mat-phang-tiep-xuc-mat-cau`) stays visible at final step (no section circle!)
    const sphereTan = sceneAny("mat-phang-tiep-xuc-mat-cau");
    const mpTan = sphereTan.objects.find((o) => o.id === "mp_tiep_dien")!;
    const tanFinalStep = sphereTan.events[sphereTan.events.length - 1]!.step_index;
    const tanFinalVis = resolvePlaneSectionVisibility(sphereTan, mpTan, tanFinalStep, false, null);
    expect(tanFinalVis.visible).toBe(true);
  });

  it("paints collinear circumscribed sphere radius end-to-end on its canonical solid edge, boosts active section extension readability, and opens angle-witness triangle camera framing", () => {
    // 1. Collinear circumscribed sphere radius MS on edge SC -> exact [0, 0.5] sub-span colored in circumscribedSphere Teal
    const radScene: Scene3D = {
      free_objects: ["A", "B", "C", "S"],
      objects: [
        { id: "A", type: "point3", render: "point_marker", label: "A", origin: "given", producer: null, depends: [], xyz: ["0", "0", "0"] },
        { id: "B", type: "point3", render: "point_marker", label: "B", origin: "given", producer: null, depends: [], xyz: ["3", "0", "0"] },
        { id: "C", type: "point3", render: "point_marker", label: "C", origin: "given", producer: null, depends: [], xyz: ["3", "4", "0"] },
        { id: "S", type: "point3", render: "point_marker", label: "S", origin: "given", producer: null, depends: [], xyz: ["0", "0", "5"] },
        { id: "M", type: "point3", render: "point_marker", label: "M", origin: "derived", producer: "op.midpoint_segment", depends: ["S", "C"], xyz: ["3/2", "2", "5/2"] },
        {
          id: "solid_main",
          type: "solid",
          render: "mesh",
          label: "S.ABC",
          origin: "given",
          producer: null,
          depends: ["A", "B", "C", "S"],
          vertex_ids: ["A", "B", "C", "S"],
          vertices: [["0", "0", "0"], ["3", "0", "0"], ["3", "4", "0"], ["0", "0", "5"]],
          faces: [[0, 1, 2], [0, 1, 3], [1, 2, 3], [2, 0, 3]],
        },
        {
          id: "seg_circ_radius_sph_out",
          type: "segment3",
          render: "segment",
          label: "MS",
          origin: "derived",
          producer: "circumscribed_sphere_radius_witness",
          depends: ["M", "S"],
          endpoint_ids: ["M", "S"],
          endpoints: [["3/2", "2", "5/2"], ["0", "0", "5"]],
          display_group: ["construction", "sphere_radius"],
        },
        {
          id: "seg_ins_radius",
          type: "segment3",
          render: "segment",
          label: "IH",
          origin: "derived",
          producer: "inscribed_sphere_radius_witness",
          depends: ["A", "M"],
          endpoint_ids: ["A", "M"],
          endpoints: [["0", "0", "0"], ["3/2", "2", "5/2"]],
          display_group: ["construction", "sphere_radius", "inscribed"],
        },
      ],
      events: [
        { step_index: 0, action: "CREATE", object: "solid_main", objects: ["A", "B", "C", "S", "solid_main"], depends: [], explanation: "Dựng S.ABC." },
        { step_index: 1, action: "CREATE", object: "seg_circ_radius_sph_out", objects: ["M", "seg_circ_radius_sph_out", "seg_ins_radius"], depends: ["S", "C"], explanation: "Dựng bán kính MS." },
      ],
    };
    const circSem = classifySceneObjectSemantics(radScene, radScene.objects.find((o) => o.id === "seg_circ_radius_sph_out")!, 1);
    expect(circSem.strokeColor).toBe(PHONG_CACH_SCENE3D.colors.circumscribedSphere);
    const insSem = classifySceneObjectSemantics(radScene, radScene.objects.find((o) => o.id === "seg_ins_radius")!, 1);
    expect(insSem.strokeColor).toBe(PHONG_CACH_SCENE3D.colors.inscribed);

    const { khuc } = toSangCanhChuan(
      radScene.objects,
      (id) => id === "seg_circ_radius_sph_out",
      () => circSem.strokeColor,
    );
    const scEntry = [...khuc.entries()].find(([edgeId]) => edgeId.includes("solid_main::edge:"));
    expect(scEntry).toBeDefined();
    expect(Math.abs((scEntry![1].t1 - scEntry![1].t0) - 0.5)).toBeLessThan(1e-3);
    expect(scEntry![1].mau).toBe(PHONG_CACH_SCENE3D.colors.circumscribedSphere);

    // 2. Active step-created section_ray_extension and edge_extension stay crisp (>= 0.85 opacityScale) during their construction step
    const extScene: Scene3D = {
      free_objects: ["V", "G", "W"],
      objects: [
        { id: "V", type: "point3", render: "point_marker", label: "V", origin: "given", producer: null, depends: [], xyz: ["1", "1/2", "0"] },
        { id: "G", type: "point3", render: "point_marker", label: "G", origin: "given", producer: null, depends: [], xyz: ["1", "1", "0"] },
        { id: "W", type: "point3", render: "point_marker", label: "W", origin: "given", producer: null, depends: [], xyz: ["1", "1", "1/2"] },
        { id: "K", type: "point3", render: "point_marker", label: "K", origin: "derived", producer: "section.edge_intersection", depends: ["V", "W"], xyz: ["1/2", "1", "1"] },
        { id: "P", type: "point3", render: "point_marker", label: "P", origin: "derived", authoritative: false, producer: "section_aux_construction", depends: ["V", "G"], xyz: ["3/2", "1", "0"], display_group: ["construction", "auxiliary"], formation_roles: ["CONSTRUCT_AUXILIARY_GEOMETRY"] },
        { id: "seg_vp", type: "segment3", render: "segment", label: "VP", origin: "derived", authoritative: false, semantic_role: "AUXILIARY_CONSTRUCTION", producer: "section_aux_construction", depends: ["V", "P"], endpoint_ids: ["V", "P"], endpoints: [["1", "1/2", "0"], ["3/2", "1", "0"]], display_group: ["construction", "auxiliary", "section_ray_extension"], formation_roles: ["CONSTRUCT_AUXILIARY_GEOMETRY"] },
        { id: "seg_gp", type: "segment3", render: "segment", label: "GP", origin: "derived", authoritative: false, semantic_role: "AUXILIARY_CONSTRUCTION", producer: "section_aux_construction", depends: ["G", "P"], endpoint_ids: ["G", "P"], endpoints: [["1", "1", "0"], ["3/2", "1", "0"]], display_group: ["construction", "auxiliary", "edge_extension"], formation_roles: ["CONSTRUCT_AUXILIARY_GEOMETRY"] },
      ],
      events: [
        { step_index: 0, action: "INIT", object: "V", objects: ["V", "G", "W"], depends: [], explanation: "Khởi tạo." },
        { step_index: 1, action: "CREATE", object: "K", objects: ["P", "K", "seg_vp", "seg_gp"], depends: ["V", "G", "W"], explanation: "Kéo dài cắt tại P, nối WP cắt tại K." },
      ],
      formation: {
        steps: [
          { step_index: 0, visible_ids: ["V", "G", "W"], focus_ids: ["V", "G", "W"], created_ids: ["V", "G", "W"], readout_ids: [], learner_text: "Khởi tạo." },
          { step_index: 1, visible_ids: ["V", "G", "W", "P", "K", "seg_vp", "seg_gp"], focus_ids: ["P", "K", "seg_vp", "seg_gp"], created_ids: ["P", "K", "seg_vp", "seg_gp"], readout_ids: [], learner_text: "Kéo dài cắt tại P, nối WP cắt tại K." },
        ],
      },
    };
    const extRoles = resolveStepVisualRoles(extScene, 1, { auxiliaryShown: false, selectedId: null });
    expect(extRoles.get("seg_vp")?.opacityScale).toBeGreaterThanOrEqual(0.85);
    expect(extRoles.get("seg_gp")?.opacityScale).toBeGreaterThanOrEqual(0.85);

    // 3. Regular square pyramid line-plane angle (∠TKO): cauTrucSuPham adds (TKO) normal so chonHuongNhin opens ∠TKO >= 0.55
    const pyrAngScene: Scene3D = {
      free_objects: ["K", "L", "M", "N", "O", "T"],
      objects: [
        { id: "K", type: "point3", render: "point_marker", label: "K", origin: "given", producer: null, depends: [], xyz: ["0", "0", "0"] },
        { id: "L", type: "point3", render: "point_marker", label: "L", origin: "given", producer: null, depends: [], xyz: ["4", "0", "0"] },
        { id: "M", type: "point3", render: "point_marker", label: "M", origin: "given", producer: null, depends: [], xyz: ["4", "4", "0"] },
        { id: "N", type: "point3", render: "point_marker", label: "N", origin: "given", producer: null, depends: [], xyz: ["0", "4", "0"] },
        { id: "O", type: "point3", render: "point_marker", label: "O", origin: "derived", producer: null, depends: ["K", "M"], xyz: ["2", "2", "0"] },
        { id: "T", type: "point3", render: "point_marker", label: "T", origin: "given", producer: null, depends: [], xyz: ["2", "2", "26/5"] },
        {
          id: "solid_main",
          type: "solid",
          render: "mesh",
          label: "T.KLMN",
          origin: "given",
          producer: null,
          depends: ["K", "L", "M", "N", "T"],
          vertex_ids: ["K", "L", "M", "N", "T"],
          vertices: [["0", "0", "0"], ["4", "0", "0"], ["4", "4", "0"], ["0", "4", "0"], ["2", "2", "26/5"]],
          faces: [[0, 1, 2, 3], [0, 1, 4], [1, 2, 4], [2, 3, 4], [3, 0, 4]],
        },
      ],
      events: [
        { step_index: 0, action: "CREATE", object: "solid_main", objects: ["K", "L", "M", "N", "O", "T", "solid_main"], depends: [], explanation: "Dựng T.KLMN." },
      ],
      formation: {
        steps: [
          {
            step_index: 0,
            visible_ids: ["K", "L", "M", "N", "O", "T", "solid_main"],
            focus_ids: ["K", "T", "O"],
            created_ids: ["K", "L", "M", "N", "O", "T", "solid_main"],
            readout_ids: [],
            learner_text: "Xác định góc ∠TKO.",
            angle_witness_meta: {
              goal_kind: "angle_line_plane",
              vertex_id: "K",
              tip1_id: "T",
              tip2_id: "O",
            } as unknown as Record<string, unknown>,
          },
        ],
      },
    };
    const ctAng = cauTrucSuPham(pyrAngScene.objects, undefined, pyrAngScene);
    const dirAng = chonHuongNhin(ctAng.diem, ctAng.canh, ctAng.mat, ctAng.tuyChon);
    const nTKO: [number, number, number] = [-Math.SQRT1_2, Math.SQRT1_2, 0];
    const openTKO = Math.abs(nTKO[0] * dirAng[0] + nTKO[1] * dirAng[1] + nTKO[2] * dirAng[2]);
    expect(openTKO).toBeGreaterThanOrEqual(0.55);
  });

  it("uses curved-solid axial wording instead of polyhedron vertex/bisector prose for cylinder and cone circumspheres", () => {
    for (const hostKind of ["cylinder", "cone"] as const) {
      const sc: Scene3D = {
        free_objects: [],
        objects: [
          {
            id: "khoi_host",
            type: "curved_solid",
            curved_kind: hostKind,
            render: "curved_solid",
            label: hostKind === "cylinder" ? "Hình trụ" : "Hình nón",
            origin: "derived",
            producer: `construct_curved_solid.${hostKind}`,
            depends: [],
            anchor: ["0", "0", "0"],
            apex_or_top: ["0", "0", "8"],
            radius_sq: "9",
            height_sq: "64",
          },
          {
            id: "khoi_cong_sph",
            type: "curved_solid",
            curved_kind: "ball",
            render: "curved_solid",
            label: hostKind === "cylinder" ? "Mặt cầu ngoại tiếp hình trụ" : "Mặt cầu ngoại tiếp hình nón",
            semantic_role: "CIRCUMSCRIBED_SPHERE",
            origin: "derived",
            producer: "construct_curved_solid.ball",
            depends: ["khoi_host"],
            anchor: ["0", "0", "4"],
            apex_or_top: null,
            radius_sq: "25",
            height_sq: "0",
          },
        ],
        events: [
          { step_index: 0, action: "CREATE", object: "khoi_host", objects: ["khoi_host"], depends: [], explanation: "" },
          { step_index: 1, action: "CREATE", object: "khoi_cong_sph", objects: ["khoi_cong_sph"], depends: ["khoi_host"], explanation: "" },
        ],
        formation: {
          steps: [
            { step_index: 0, visible_ids: ["khoi_host"], focus_ids: ["khoi_host"], created_ids: ["khoi_host"], readout_ids: [], learner_text: "" },
            { step_index: 1, visible_ids: ["khoi_host", "khoi_cong_sph"], focus_ids: ["khoi_cong_sph"], created_ids: ["khoi_cong_sph"], readout_ids: [], learner_text: "" },
          ],
        },
      };
      const steps = buildPedagogicalConstructionPlan(sc).steps;
      const allText = steps.map((s) => `${s.title} ${s.subtitle ?? ""} ${s.premise ?? ""}`).join(" ").toLowerCase();
      expect(allText).not.toContain("cách đều các đỉnh");
      expect(allText).not.toContain("cách đều mọi đỉnh");
      expect(allText).not.toContain("mặt phẳng trung trực");
      expect(allText).toContain(hostKind === "cylinder" ? "trung điểm trục" : "trục hình nón");
    }
  });

  it("certifies cube and regular-pyramid bases from source_provenance without spurious illustrative wording", () => {
    const cubeScene: Scene3D = {
      free_objects: ["A", "B", "C", "D"],
      objects: [
        { id: "A", type: "point3", render: "point_marker", label: "A", notation: "A", origin: "given", producer: null, depends: [], xyz: ["0", "0", "0"] },
        { id: "B", type: "point3", render: "point_marker", label: "B", notation: "B", origin: "given", producer: null, depends: [], xyz: ["4", "0", "0"] },
        { id: "C", type: "point3", render: "point_marker", label: "C", notation: "C", origin: "given", producer: null, depends: [], xyz: ["4", "4", "0"] },
        { id: "D", type: "point3", render: "point_marker", label: "D", notation: "D", origin: "given", producer: null, depends: [], xyz: ["0", "4", "0"] },
        {
          id: "day_ABCD",
          type: "polygon3",
          render: "polygon",
          label: "Đáy ABCD",
          notation: "ABCD",
          origin: "given",
          producer: null,
          surface_role: "BASE_REGION",
          formation_roles: ["CONSTRUCT_BASE"],
          depends: ["A", "B", "C", "D"],
          vertex_ids: ["A", "B", "C", "D"],
          vertices: [["0", "0", "0"], ["4", "0", "0"], ["4", "4", "0"], ["0", "4", "0"]],
        },
      ],
      events: [{ step_index: 0, action: "CREATE", object: "day_ABCD", objects: ["A", "B", "C", "D", "day_ABCD"], depends: [], explanation: "" }],
    };
    attachHybridViewToScene(cubeScene, {
      source_provenance: [
        { id: "s1", fn: "cube", verified: true, args: { bottom: ["A", "B", "C", "D"], top: ["A'", "B'", "C'", "D'"], side: "4a" }, quotes: ["Cho hình lập phương ABCD.A'B'C'D' cạnh 4a"] },
      ],
    });
    const plan = buildPedagogicalConstructionPlan(cubeScene);
    const step0 = plan.steps[0]!;
    expect(`${step0.title} ${step0.subtitle ?? ""}`).not.toMatch(/cấu hình minh họa/iu);
    expect(step0.title.toLowerCase()).toContain("hình vuông");
  });

  it("renders collinear inscribed sphere radius IO in semantic amber as a priority overlay over altitude KO", () => {
    const sc: Scene3D = {
      free_objects: ["O", "K", "I", "edge_given_K_O", "seg_circ_radius_sph_in"],
      objects: [
        { id: "O", type: "point3", render: "point_marker", label: "O", notation: "O", origin: "given", producer: null, depends: [], xyz: ["0", "0", "0"] },
        { id: "K", type: "point3", render: "point_marker", label: "K", notation: "K", origin: "given", producer: null, depends: [], xyz: ["0", "0", "12"] },
        { id: "I", type: "point3", render: "point_marker", label: "I", notation: "I", origin: "derived", producer: "op.inscribed_sphere_polyhedron", depends: ["K", "O"], xyz: ["0", "0", "10/3"] },
        {
          id: "edge_given_K_O",
          type: "segment3",
          render: "segment",
          label: "KO",
          notation: "KO",
          origin: "given",
          producer: null,
          depends: ["K", "O"],
          endpoint_ids: ["K", "O"],
          point_a: ["0", "0", "12"],
          point_b: ["0", "0", "0"],
          formation_roles: ["CONSTRUCT_HEIGHT"],
          perpendicular_witness: {
            from: "K",
            foot_id: "O",
            foot: ["0", "0", "0"],
            on: "base_poly",
            relation: "line_perp_plane",
            marker: { u: ["1", "0", "0"], v: ["0", "0", "12"] },
          },
        },
        {
          id: "seg_circ_radius_sph_in",
          type: "segment3",
          render: "segment",
          label: "Bán kính IO",
          notation: "IO",
          origin: "derived",
          producer: "inscribed_sphere_radius_witness",
          display_group: ["construction", "sphere_radius", "inscribed"],
          formation_roles: ["CONSTRUCT_AUXILIARY_GEOMETRY"],
          depends: ["I", "O"],
          endpoint_ids: ["I", "O"],
          point_a: ["0", "0", "10/3"],
          point_b: ["0", "0", "0"],
          perpendicular_witness: {
            from: "I",
            foot_id: "O",
            foot: ["0", "0", "0"],
            on: "base_poly",
            relation: "line_perp_plane",
            marker: { u: ["1", "0", "0"], v: ["0", "0", "10/3"] },
          },
        },
      ],
      events: [
        { step_index: 0, action: "CREATE", object: "edge_given_K_O", objects: ["O", "K", "edge_given_K_O"], depends: [], explanation: "" },
        { step_index: 1, action: "CREATE", object: "seg_circ_radius_sph_in", objects: ["I", "seg_circ_radius_sph_in"], depends: ["edge_given_K_O"], explanation: "" },
      ],
    };
    const pts = diemHuuHan(sc.objects);
    const ioObj = sc.objects.find((o) => o.id === "seg_circ_radius_sph_in")!;
    const koObj = sc.objects.find((o) => o.id === "edge_given_K_O")!;
    const builtIO = buildObject3D(ioObj, false, undefined, pts, undefined, undefined, undefined, false, "primary", true, true, false, sc, undefined, undefined, undefined, sc.objects, 1);
    const builtKO = buildObject3D(koObj, false, undefined, pts, undefined, undefined, undefined, false, "primary", true, true, false, sc, undefined, undefined, undefined, sc.objects, 1);
    expect(builtIO).toBeTruthy();
    expect(builtKO).toBeTruthy();
    const findSegNode = (g: THREE.Object3D): THREE.Object3D | undefined => {
      let found: THREE.Object3D | undefined;
      g.traverse((n) => {
        if (!found && n.userData?.nonCanonicalSegment) found = n;
      });
      return found;
    };
    const segIO = findSegNode(builtIO!);
    const segKO = findSegNode(builtKO!);
    expect(segIO).toBeTruthy();
    expect(segKO).toBeTruthy();
    expect(segIO!.userData.nonCanonicalSegment.isPriorityOverlay).toBe(true);
    expect(segIO!.userData.nonCanonicalSegment.color).toBe(PHONG_CACH_SCENE3D.colors.inscribed);
    expect(segIO!.userData.nonCanonicalSegment.color).not.toBe(PHONG_CACH_SCENE3D.colors.circumscribedSphere);
    expect(segIO!.userData.semanticLineRole).toBe("perpendicular_witness");
    expect(segKO!.userData.nonCanonicalSegment.isPriorityOverlay).toBe(false);
    // Verify collinear priority subtraction trims KO to [K -> I] with zero overlap on [I -> O]
    const root = new THREE.Group();
    root.add(builtKO!, builtIO!);
    const cam = new THREE.PerspectiveCamera(45, 1, 0.1, 100);
    cam.position.set(12, 12, 10);
    cam.lookAt(0, 0, 4);
    updateCanonicalEdgeVisibility(root, cam);
    const koSpans = segKO!.children.filter((c) => c.userData?.nonCanonicalSpanLine && !c.name.endsWith(":proxy"));
    expect(koSpans.length).toBeGreaterThanOrEqual(1);
    const allKoZs = koSpans.flatMap((c) => {
      const pos = (c as THREE.Line).geometry.getAttribute("position") as THREE.BufferAttribute;
      return [pos.getZ(0), pos.getZ(1)];
    });
    expect(Math.min(...allKoZs)).toBeGreaterThanOrEqual(10 / 3 - 1e-3);
    expect(Math.max(...allKoZs)).toBeCloseTo(12, 2);
  });

  it("root-cause invariants: semantic sphere colors (inscribed amber #D97706 vs circumscribed teal #0F766E vs standalone porcelain #7C8B9E), non-hardcoded reference/aux visibility, and bounded cutting planes", () => {
    // 1. Official Owner palette: INSCRIBED_SPHERE & INSCRIBED_CIRCLE use Amber (#D97706), distinct from CIRCUMSCRIBED_SPHERE Teal (#0F766E)
    const insSphereScene: Scene3D = {
      free_objects: ["O", "K"],
      objects: [
        { id: "O", type: "point3", render: "point_marker", label: "O", origin: "given", producer: null, depends: [], xyz: ["0", "0", "0"] },
        { id: "K", type: "point3", render: "point_marker", label: "K", origin: "given", producer: null, depends: [], xyz: ["0", "0", "4"] },
        { id: "I", type: "point3", render: "point_marker", label: "I", origin: "derived", producer: "op.inscribed_sphere_cone", depends: ["O", "K"], xyz: ["0", "0", "3/2"] },
        { id: "A", type: "point3", render: "point_marker", label: "A", origin: "derived", producer: "cone_insphere_basis_witness", depends: ["csolid_main"], xyz: ["9/5", "12/5", "0"] },
        { id: "csolid_main", type: "curved_solid", render: "curved_solid", curved_kind: "cone", label: "Hình nón", origin: "given", producer: null, depends: ["O", "K"], anchor: ["0", "0", "0"], apex_or_top: ["0", "0", "4"], radius_sq: "9", height_sq: "16" },
        { id: "sph_in", type: "curved_solid", render: "curved_solid", curved_kind: "ball", sphere_kind: "inscribed", semantic_role: "INSCRIBED_SPHERE", label: "(S)", origin: "derived", producer: "op.inscribed_sphere_cone", depends: ["I", "csolid_main"], anchor: ["0", "0", "3/2"], radius_sq: "9/4", display_group: ["construction", "inscribed"] },
        { id: "seg_cone_ins_ka_sph_in", type: "segment3", render: "segment", label: "KA", notation: "KA", origin: "derived", authoritative: false, producer: "cone_insphere_basis_witness", depends: ["K", "A"], endpoint_ids: ["K", "A"], point_a: ["0", "0", "4"], point_b: ["9/5", "12/5", "0"], display_group: ["construction", "inscribed_sphere_basis"], formation_roles: ["CONSTRUCT_AUXILIARY_GEOMETRY"] },
        { id: "seg_cone_ins_ai_sph_in", type: "segment3", render: "segment", label: "AI", notation: "AI", origin: "derived", authoritative: false, producer: "cone_insphere_basis_witness", depends: ["A", "I"], endpoint_ids: ["A", "I"], point_a: ["9/5", "12/5", "0"], point_b: ["0", "0", "3/2"], display_group: ["construction", "inscribed_sphere_basis"], formation_roles: ["CONSTRUCT_AUXILIARY_GEOMETRY"] },
        { id: "seg_ih", type: "segment3", render: "segment", label: "IH", notation: "IH", origin: "derived", authoritative: false, producer: "inscribed_sphere_radius_witness", depends: ["I", "A"], endpoint_ids: ["I", "A"], point_a: ["0", "0", "3/2"], point_b: ["18/25", "24/25", "12/5"], display_group: ["construction", "sphere_radius", "inscribed"], formation_roles: ["CONSTRUCT_AUXILIARY_GEOMETRY"] },
      ],
      events: [
        { step_index: 0, action: "INIT", object: "csolid_main", objects: ["O", "K", "csolid_main"], depends: [], explanation: "Dựng hình nón." },
        { step_index: 1, action: "CREATE", object: "sph_in", objects: ["A", "I", "seg_cone_ins_ka_sph_in", "seg_cone_ins_ai_sph_in", "seg_ih", "sph_in"], depends: ["csolid_main"], explanation: "Dựng mặt cầu nội tiếp." },
      ],
    };
    const sphInSem = classifySceneObjectSemantics(insSphereScene, insSphereScene.objects.find((o) => o.id === "sph_in")!, 1);
    expect(sphInSem.fillColor).toBe(PHONG_CACH_SCENE3D.colors.inscribed);
    expect(sphInSem.fillColor).not.toBe(PHONG_CACH_SCENE3D.colors.circumscribedSphere);
    const ihSem = classifySceneObjectSemantics(insSphereScene, insSphereScene.objects.find((o) => o.id === "seg_ih")!, 1);
    expect(ihSem.strokeColor).toBe(PHONG_CACH_SCENE3D.colors.inscribed);
    // Finite construction segments (generatrix KA, bisector AI) must NOT fall through to washed-out hiddenEdge gray
    const aiSem = classifySceneObjectSemantics(insSphereScene, insSphereScene.objects.find((o) => o.id === "seg_cone_ins_ai_sph_in")!, 1);
    expect(aiSem.strokeColor).not.toBe(PHONG_CACH_SCENE3D.colors.hiddenEdge);

    // 2. Inscribed sphere 3D mesh & equator use official Amber (#D97706, NOT Teal #0F766E, NOT forced all_dashed)
    const ptsIns = diemHuuHan(insSphereScene.objects);
    const builtSphIn = buildObject3D(insSphereScene.objects.find((o) => o.id === "sph_in")!, false, undefined, ptsIns, undefined, undefined, undefined, false, "primary", true, true, false, insSphereScene, undefined, undefined, undefined, insSphereScene.objects, 1);
    expect(builtSphIn).toBeTruthy();
    const shellMeshes: THREE.Mesh[] = [];
    builtSphIn!.traverse((n) => {
      if ((n as THREE.Mesh).isMesh && n.userData?.voKhoi) shellMeshes.push(n as THREE.Mesh);
    });
    expect(shellMeshes.length).toBeGreaterThanOrEqual(1);
    for (const m of shellMeshes) {
      expect((m.material as THREE.MeshBasicMaterial).color.getHex()).toBe(PHONG_CACH_SCENE3D.colors.inscribed);
    }
    const eqNode = builtSphIn!.getObjectByName("sphere_reference:sph_in");
    expect(eqNode).toBeTruthy();
    expect(eqNode?.userData?.curvedRimLoop?.visibilityMode).not.toBe("all_dashed");

    // 3. Multi-angle 3D visibility: front generatrix KA at (9/5, 12/5) is VISIBLE from default front cam (8, 3, 6) and HIDDEN from opposite back cam (-8, -3, 6)
    const builtCone = buildObject3D(insSphereScene.objects.find((o) => o.id === "csolid_main")!, false, undefined, ptsIns, undefined, undefined, undefined, false, "primary", true, true, false, insSphereScene, undefined, undefined, undefined, insSphereScene.objects, 1);
    const builtKA = buildObject3D(insSphereScene.objects.find((o) => o.id === "seg_cone_ins_ka_sph_in")!, false, undefined, ptsIns, undefined, undefined, undefined, false, "primary", true, true, false, insSphereScene, undefined, undefined, undefined, insSphereScene.objects, 1);
    const sceneGrp = new THREE.Group();
    sceneGrp.add(builtCone!, builtKA!);
    const frontCam = new THREE.PerspectiveCamera(45, 1, 0.1, 100);
    frontCam.position.set(16, 6, 12);
    frontCam.lookAt(0, 0, 2);
    updateCanonicalEdgeVisibility(sceneGrp, frontCam);
    const kaLinesFront: THREE.Object3D[] = [];
    builtKA!.traverse((n) => { if (n.userData?.nonCanonicalSpanLine && n.visible) kaLinesFront.push(n); });
    expect(kaLinesFront.some((n) => n.userData.hidden === false)).toBe(true);

    const backCam = new THREE.PerspectiveCamera(45, 1, 0.1, 100);
    backCam.position.set(-16, -6, 12);
    backCam.lookAt(0, 0, 2);
    updateCanonicalEdgeVisibility(sceneGrp, backCam);
    const kaLinesBack: THREE.Object3D[] = [];
    builtKA!.traverse((n) => { if (n.userData?.nonCanonicalSpanLine && n.visible) kaLinesBack.push(n); });
    expect(kaLinesBack.some((n) => n.userData.hidden === true)).toBe(true);

    // 4. buildContractReferenceGroup: curved_axis registers nonCanonicalSegment (not hardcoded alwaysDashed)
    // AND spheres that already have an explicit sphere_radius segment do NOT spawn extra curved_radius spokes
    const refGroup = buildContractReferenceGroup(insSphereScene, insSphereScene.objects, 0.12);
    expect(refGroup).not.toBeNull();
    const axisRef = refGroup!.getObjectByName("curved_axis:csolid_main");
    expect(axisRef).toBeTruthy();
    expect(axisRef?.userData?.nonCanonicalSegment).toBeTruthy();
    expect(axisRef?.userData?.nonCanonicalSegment?.forceDashed).not.toBe(true);
    const spuriousSpokes = refGroup!.children.filter((c) => c.name.startsWith("curved_radius:sph_in:"));
    expect(spuriousSpokes).toHaveLength(0);

    // 5. Cutting plane compact bounds: sphere secant (R=10, d=6 => rCut=8) max corner distance <= 1.38*R (was 1.63*R)
    // AND narrow cylinder parallel cut (R=5, d=4 => halfSpan=3) half-width <= 1.05*R (was >= 1.115*R)
    const sphCutScene: Scene3D = {
      free_objects: ["O"],
      objects: [
        { id: "O", type: "point3", render: "point_marker", label: "O", origin: "given", producer: null, depends: [], xyz: ["0", "0", "0"] },
        { id: "sph_main", type: "curved_solid", render: "curved_solid", curved_kind: "ball", sphere_kind: "given", semantic_role: "STANDALONE_SPHERE", label: "(Σ)", origin: "given", producer: null, depends: ["O"], anchor: ["0", "0", "0"], radius_sq: "100" },
        { id: "pl_P", type: "plane3", render: "surface", surface_role: "CUTTING_PLANE", label: "(P)", origin: "given", producer: null, depends: ["sph_main"], point: ["0", "0", "6"], normal: ["0", "0", "1"] },
      ],
      events: [
        { step_index: 0, action: "INIT", object: "sph_main", objects: ["O", "sph_main"], depends: [], explanation: "" },
        { step_index: 1, action: "CREATE", object: "pl_P", objects: ["pl_P"], depends: ["sph_main"], explanation: "" },
      ],
    };
    const sphPlanePts = compactPlaneAnchorPoints(sphCutScene, sphCutScene.objects[2]!, sphCutScene.objects);
    expect(sphPlanePts.length).toBe(4);
    const maxSphPlaneR = Math.max(...sphPlanePts.map((p) => Math.hypot(p[0], p[1])));
    expect(maxSphPlaneR).toBeLessThanOrEqual(13.8);

    const cylCutScene: Scene3D = {
      free_objects: ["O", "O'"],
      objects: [
        { id: "O", type: "point3", render: "point_marker", label: "O", origin: "given", producer: null, depends: [], xyz: ["0", "0", "0"] },
        { id: "O'", type: "point3", render: "point_marker", label: "O'", origin: "given", producer: null, depends: [], xyz: ["0", "0", "8"] },
        { id: "csolid_main", type: "curved_solid", render: "curved_solid", curved_kind: "cylinder", label: "Hình trụ", origin: "given", producer: null, depends: ["O", "O'"], anchor: ["0", "0", "0"], apex_or_top: ["0", "0", "8"], radius_sq: "25", height_sq: "64" },
        { id: "pl_P", type: "plane3", render: "surface", surface_role: "CUTTING_PLANE", label: "(P)", origin: "given", producer: null, depends: ["csolid_main"], point: ["4", "0", "0"], normal: ["1", "0", "0"] },
      ],
      events: [
        { step_index: 0, action: "INIT", object: "csolid_main", objects: ["O", "O'", "csolid_main"], depends: [], explanation: "" },
        { step_index: 1, action: "CREATE", object: "pl_P", objects: ["pl_P"], depends: ["csolid_main"], explanation: "" },
      ],
    };
    const cylPlanePts = compactPlaneAnchorPoints(cylCutScene, cylCutScene.objects[3]!, cylCutScene.objects);
    expect(cylPlanePts.length).toBeGreaterThanOrEqual(4);
    const ys = cylPlanePts.map((p) => p[1]);
    const halfChordWidth = (Math.max(...ys) - Math.min(...ys)) * 0.5;
    expect(halfChordWidth).toBeLessThanOrEqual(5.0); // chord half-span = 3 -> compact collar well below R=5 (was 5.575!)
  });
});
