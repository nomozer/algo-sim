import { describe, expect, it } from "vitest";
import * as THREE from "three";
import { buildObject3D, updateCanonicalEdgeVisibility } from "./scene3d-view";
import { dongBoNetDayManHinh, heSoNetTheoKhung } from "./scene3d-edge-visibility";
import { PHONG_CACH_SCENE3D } from "./scene3d-roles";
import type { SceneObject } from "./scene3d-model";

const cylinder: SceneObject = {
  id: "body", label: "Cylinder", type: "curved_solid", render: "curved_solid",
  origin: "derived", producer: "construct_curved_solid", depends: [],
  curved_kind: "cylinder", anchor: ["0", "0", "0"], apex_or_top: ["0", "0", "8"],
  radius_sq: "4", height_sq: "64",
};
const ellipse: SceneObject = {
  id: "cut", label: "Cut", type: "ellipse3", render: "ellipse", origin: "derived",
  producer: "intersect_plane_curved_ellipse", depends: ["body", "plane"], surface_role: "SECTION_REGION",
  center: ["0", "0", "4"], normal: ["-1", "0", "1"],
  major_dir: ["1", "0", "1"], minor_dir: ["0", "1", "0"], semi_major_sq: "8", semi_minor_sq: "4",
};
const cameraAt = (p: THREE.Vector3) => {
  const camera = new THREE.PerspectiveCamera(45, 1.6, 0.1, 100);
  camera.position.copy(p); camera.lookAt(0, 0, 4); camera.updateMatrixWorld(true);
  return camera;
};

describe("curved-rim visibility at the true curve transition", () => {
  it("splits an ellipse at cylinder tangency instead of colouring the entire midpoint chord", () => {
    const root = new THREE.Group();
    root.add(buildObject3D(cylinder, false)!, buildObject3D(ellipse, false)!);
    const camera = cameraAt(new THREE.Vector3(10, 3, 9));
    updateCanonicalEdgeVisibility(root, camera, "1440x900@1");
    const rimNode = root.getObjectByName("ellipse:cut")!;
    const rim = rimNode.userData.curvedRimLoop;
    const positions = rim.thayNet.geometry.getAttribute("position") as THREE.BufferAttribute;
    // Independent cylinder surface-normal oracle: n(theta)·(eye - p(theta)) = 0.
    const phi = Math.atan2(3, 10), alpha = Math.acos(2 / Math.hypot(10, 3));
    for (const theta of [phi - alpha, phi + alpha]) {
      const tangent = new THREE.Vector3(2 * Math.cos(theta), 2 * Math.sin(theta), 2 * Math.cos(theta));
      let distance = Infinity;
      for (let i = 0; i < rim.thayNet.geometry.drawRange.count; i++) {
        distance = Math.min(distance, tangent.distanceTo(new THREE.Vector3().fromBufferAttribute(positions, i)));
      }
      expect(distance).toBeLessThan(2e-4);
    }
  });

  it("keeps geometry and GPU buffers stable across opposite, axial and grazing cameras", () => {
    const root = new THREE.Group();
    root.rotation.set(0.3, -0.2, 0.1);
    root.position.set(2, -1, 3);
    root.add(buildObject3D(cylinder, false)!, buildObject3D(ellipse, "dich")!);
    root.updateMatrixWorld(true);
    const original = JSON.stringify([cylinder, ellipse]);
    const rim = root.getObjectByName("ellipse:cut")!.userData.curvedRimLoop;
    let geometry: THREE.BufferGeometry | undefined;
    let buffer: ArrayLike<number> | undefined;
    for (const position of [[10, 3, 9], [-10, -3, 9], [0, 0, 20], [10, 0.0001, 4], [10, 3, -5]]) {
      const eye = new THREE.Vector3(...position).applyMatrix4(root.matrixWorld);
      updateCanonicalEdgeVisibility(root, cameraAt(eye), "390x844@2");
      const g = rim.thayNet.geometry as THREE.BufferGeometry;
      geometry ??= g; buffer ??= g.getAttribute("position").array;
      expect(g).toBe(geometry);
      expect(g.getAttribute("position").array).toBe(buffer);
      expect(g.drawRange.count).toBeLessThanOrEqual(g.getAttribute("position").count);
    }
    expect(JSON.stringify([cylinder, ellipse])).toBe(original);
  });
});

describe("standalone sphere presentation reference", () => {
  it("retains a tiny visible arc between regular probes near a tangent view", () => {
    const sphere: SceneObject = { ...cylinder, id: "sphere", curved_kind: "ball", height_sq: "0", apex_or_top: undefined };
    const root = buildObject3D(sphere, false)!;
    const angle = Math.PI / 384, radial = 2.00001;
    updateCanonicalEdgeVisibility(root, cameraAt(new THREE.Vector3(radial * Math.cos(angle), radial * Math.sin(angle), 4)));
    const rim = root.getObjectByName("sphere_reference:sphere")!.userData.curvedRimLoop;
    expect(rim.thayNet.geometry.drawRange.count).toBeGreaterThan(0);
  });

  it("invalidates reference visibility when its transform changes with a fixed camera", () => {
    const sphere: SceneObject = { ...cylinder, id: "sphere", curved_kind: "ball", height_sq: "0", apex_or_top: undefined };
    const root = buildObject3D(sphere, false)!;
    const camera = cameraAt(new THREE.Vector3(8, 3, 6));
    const reference = root.getObjectByName("sphere_reference:sphere")!;
    updateCanonicalEdgeVisibility(root, camera);
    const before = reference.userData.curvedRimFlagSig;
    root.rotation.z = Math.PI;
    updateCanonicalEdgeVisibility(root, camera);
    expect(reference.userData.curvedRimFlagSig).not.toBe(before);
  });

  it("shows one 3D reference circle without changing scene data and updates front/back under orbit", () => {
    const sphere: SceneObject = { ...cylinder, id: "sphere", curved_kind: "ball", height_sq: "0", apex_or_top: undefined };
    const source = JSON.stringify(sphere);
    const root = buildObject3D(sphere, false)!;
    const reference = root.getObjectByName("sphere_reference:sphere");
    expect(reference).toBeDefined();
    expect(reference!.userData.presentationReference).toEqual({ role: "REFERENCE_GREAT_CIRCLE", source_object_id: "sphere", authoritative: false });
    const signatures: string[] = [];
    for (const eye of [new THREE.Vector3(8, 3, 6), new THREE.Vector3(-8, -3, 6)]) {
      updateCanonicalEdgeVisibility(root, cameraAt(eye), "1440x900@1");
      const rim = reference!.userData.curvedRimLoop;
      expect(rim.thayNet.geometry.drawRange.count).toBeGreaterThan(0);
      expect(rim.khuatNet.geometry.drawRange.count).toBeGreaterThan(0);
      signatures.push(reference!.userData.curvedRimFlagSig);
    }
    expect(signatures[0]).not.toBe(signatures[1]);
    expect(JSON.stringify(sphere)).toBe(source);
    expect(reference!.getObjectByName("section_fill:sphere")).toBeUndefined();
  });

  it.each([[1440, 900], [390, 844]])("omits artificial sphere_silhouette stroke per matphang.html while keeping translucent 3D shell and screen-width edges at %i px", (width, height) => {
    const sphere: SceneObject = { ...cylinder, id: "sphere", curved_kind: "ball", height_sq: "0", apex_or_top: undefined };
    const root = new THREE.Group();
    const builtSphere = buildObject3D(sphere, false)!;
    root.add(builtSphere);
    updateCanonicalEdgeVisibility(root, cameraAt(new THREE.Vector3(8, 3, 6)), "1440x900@1");
    expect(root.getObjectByName("sphere_silhouette:sphere")).toBeUndefined();
    const shell = builtSphere.children.find((c) => (c as THREE.Mesh).isMesh && c.userData?.voKhoi) as THREE.Mesh;
    expect(shell).toBeDefined();
    expect((shell.material as THREE.MeshBasicMaterial).opacity).toBeCloseTo(0.12, 3);
    const edge = new THREE.Line(new THREE.BufferGeometry().setFromPoints([new THREE.Vector3(), new THREE.Vector3(1, 0, 0)]), new THREE.LineBasicMaterial());
    edge.name = "comparison_edge";
    root.add(edge);
    const fat = new THREE.Group();
    dongBoNetDayManHinh([root], fat, width, height);
    expect(fat.getObjectByName("fat:sphere_silhouette:sphere")).toBeUndefined();
    const normal = fat.getObjectByName("fat:comparison_edge") as unknown as { material: { linewidth: number } };
    expect(normal.material.linewidth).toBe(Number((PHONG_CACH_SCENE3D.fatPx.edge * heSoNetTheoKhung(height)).toFixed(2)));
  });

  it("keeps the reference equator subordinate to a real rim but gives its visible arc more contrast than its hidden arc", () => {
    const sphere: SceneObject = { ...cylinder, id: "sphere", curved_kind: "ball", height_sq: "0", apex_or_top: undefined };
    const reference = buildObject3D(sphere, false)!.getObjectByName("sphere_reference:sphere")!;
    const real = buildObject3D({ ...sphere, type: "circle3", render: "circle", center: sphere.anchor, normal: ["0", "0", "1"],
      surface_role: "BASE_REGION", fill_visible: false }, false)!;
    const be = (o: THREE.Object3D) => { const s = o.userData.curvedRimLoop.sample(0); return s.outer.distanceTo(s.inner); };
    expect(be(reference)).toBeGreaterThan(be(real) * 0.7);
    expect(be(reference)).toBeLessThan(be(real) * 0.8);
    const visible = reference.userData.curvedRimLoop.thayMesh.material as THREE.MeshBasicMaterial;
    const hidden = reference.userData.curvedRimLoop.khuatMesh.material as THREE.MeshBasicMaterial;
    // Unified Sphere Teal (#0F766E) syncs visible & hidden reference equator hue while giving visible arc stronger opacity than hidden arc.
    expect(visible.color.getHex()).toBe(PHONG_CACH_SCENE3D.colors.circumscribedSphere);
    expect(hidden.color.getHex()).toBe(PHONG_CACH_SCENE3D.colors.circumscribedSphere);
    expect(visible.opacity).toBeGreaterThan(hidden.opacity);
  });

  it("can suppress the reference for a coincident great-circle cut while keeping the 3D sphere shell and no extra silhouette stroke", () => {
    const sphere: SceneObject = { ...cylinder, id: "sphere", curved_kind: "ball", height_sq: "0", apex_or_top: undefined };
    const root = buildObject3D(sphere, false, undefined, [], undefined, undefined, undefined, false, "primary", true, false)!;
    expect(root.getObjectByName("sphere_reference:sphere")).toBeUndefined();
    expect(root.getObjectByName("sphere_silhouette:sphere")).toBeUndefined();
    const shell = root.children.find((c) => (c as THREE.Mesh).isMesh && c.userData?.voKhoi);
    expect(shell).toBeDefined();
  });
});
