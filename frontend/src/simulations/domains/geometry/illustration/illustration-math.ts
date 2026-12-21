import {
  dayVaDinhChop,
  toNumber,
  toVec3,
  type ExactVec3,
  type Scene3D,
  type SceneObject,
  type Vec3,
} from "../scene3d-model";
import { huongLenHienThi } from "../scene3d-camera";

export type Quat4 = readonly [number, number, number, number]; // [x, y, z, w]

export const IDENTITY_QUAT: Quat4 = [0, 0, 0, 1];

export function sub3(a: Vec3, b: Vec3): Vec3 {
  return [a[0] - b[0], a[1] - b[1], a[2] - b[2]];
}

export function add3(a: Vec3, b: Vec3): Vec3 {
  return [a[0] + b[0], a[1] + b[1], a[2] + b[2]];
}

export function scale3(a: Vec3, s: number): Vec3 {
  return [a[0] * s, a[1] * s, a[2] * s];
}

export function dot3(a: Vec3, b: Vec3): number {
  return a[0] * b[0] + a[1] * b[1] + a[2] * b[2];
}

export function cross3(a: Vec3, b: Vec3): Vec3 {
  return [
    a[1] * b[2] - a[2] * b[1],
    a[2] * b[0] - a[0] * b[2],
    a[0] * b[1] - a[1] * b[0],
  ];
}

export function len3(a: Vec3): number {
  return Math.hypot(a[0], a[1], a[2]);
}

export function norm3(a: Vec3): Vec3 {
  const l = len3(a);
  return l > 1e-12 ? [a[0] / l, a[1] / l, a[2] / l] : [0, 0, 0];
}

export function finite3(a: Vec3): boolean {
  return Number.isFinite(a[0]) && Number.isFinite(a[1]) && Number.isFinite(a[2]);
}

/**
 * Quaternion aligning unit vector `from` to `[0, 0, 1]` (matching THREE.Quaternion.setFromUnitVectors).
 */
export function quatFromUnitVectorToZ(rawFrom: Vec3): Quat4 {
  const u = norm3(rawFrom);
  if (len3(u) < 0.5) return IDENTITY_QUAT;
  const r = u[2] + 1;
  let x: number;
  let y: number;
  let z: number;
  let w: number;
  if (r < 1e-7) {
    w = 0;
    if (Math.abs(u[0]) > Math.abs(u[2])) {
      x = -u[1];
      y = u[0];
      z = 0;
    } else {
      x = 0;
      y = -u[2];
      z = u[1];
    }
  } else {
    // cross(u, [0, 0, 1]) = [u[1], -u[0], 0]
    x = u[1];
    y = -u[0];
    z = 0;
    w = r;
  }
  const n = Math.hypot(x, y, z, w);
  if (!(n > 1e-12)) return IDENTITY_QUAT;
  return [x / n, y / n, z / n, w / n];
}

export function rotateByQuat(v: Vec3, q: Quat4): Vec3 {
  if (q === IDENTITY_QUAT || (q[0] === 0 && q[1] === 0 && q[2] === 0)) {
    return v;
  }
  const [qx, qy, qz, qw] = q;
  const [vx, vy, vz] = v;
  const tx = 2 * (qy * vz - qz * vy);
  const ty = 2 * (qz * vx - qx * vz);
  const tz = 2 * (qx * vy - qy * vx);
  return [
    vx + qw * tx + (qy * tz - qz * ty),
    vy + qw * ty + (qz * tx - qx * tz),
    vz + qw * tz + (qx * ty - qy * tx),
  ];
}

export function buildDisplayUpQuat(objects: SceneObject[]): Quat4 {
  const dc = dayVaDinhChop(objects);
  const up = dc ? huongLenHienThi(dc.day, dc.dinh) : null;
  return up ? quatFromUnitVectorToZ(up) : IDENTITY_QUAT;
}

export interface OrthoBasis {
  readonly dir: Vec3;
  readonly right: Vec3;
  readonly up: Vec3;
}

export function buildOrthoBasis(rawDir: Vec3): OrthoBasis {
  const dir = norm3(rawDir);
  const fallbackUp: Vec3 = Math.abs(dir[2]) > 0.999 ? [0, 1, 0] : [0, 0, 1];
  const right = norm3(cross3(fallbackUp, dir));
  const up = norm3(cross3(dir, right));
  return { dir, right, up };
}

export function projectOrtho(p: Vec3, basis: OrthoBasis): { u: number; v: number; depth: number } {
  return {
    u: dot3(p, basis.right),
    v: -dot3(p, basis.up),
    depth: dot3(p, basis.dir),
  };
}

export function orthonormalTangentBasis(rawNormal: Vec3): [Vec3, Vec3] {
  const n = norm3(rawNormal);
  const ref: Vec3 = Math.abs(n[2]) < 0.85 ? [0, 0, 1] : [1, 0, 0];
  const e1 = norm3(cross3(ref, n));
  const e2 = norm3(cross3(n, e1));
  return [e1, e2];
}

export type SphereSemanticRole =
  | "STANDALONE_SPHERE"
  | "CIRCUMSCRIBED_SPHERE"
  | "INSCRIBED_SPHERE";

export interface CurvedVolume {
  readonly id: string;
  readonly kind: "ball" | "cylinder" | "cone";
  readonly anchor: Vec3;
  readonly top: Vec3 | null;
  readonly radius: number;
  readonly height: number;
  readonly capBasis?: readonly [Vec3, Vec3];
  readonly sphereRole: SphereSemanticRole;
  readonly isPrimary: boolean;
}

export function classifySphereRolePure(
  o: SceneObject,
  allObjects: readonly SceneObject[],
  quat: Quat4,
): SphereSemanticRole {
  if (o.semantic_role === "CIRCUMSCRIBED_SPHERE") return "CIRCUMSCRIBED_SPHERE";
  if (o.semantic_role === "INSCRIBED_SPHERE") return "INSCRIBED_SPHERE";
  if (o.semantic_role === "STANDALONE_SPHERE") return "STANDALONE_SPHERE";
  const sphereKind = (o as { sphere_kind?: string }).sphere_kind;
  if (sphereKind === "inscribed") return "INSCRIBED_SPHERE";
  if (sphereKind === "circumscribed") return "CIRCUMSCRIBED_SPHERE";
  if (sphereKind === "given") return "STANDALONE_SPHERE";

  // Geometric inference from host solid vertices/curved geometry when semantic metadata is absent
  const hasDerivedLineage =
    o.origin === "derived"
    || (o.depends?.length ?? 0) > 0
    || /\b(ngoại|nội)\s+tiếp\b/iu.test(`${o.label ?? ""} ${o.role ?? ""}`);
  if (!hasDerivedLineage) return "STANDALONE_SPHERE";

  if (o.anchor && (o.radius_sq !== undefined || o.rim_point)) {
    const center = rotateByQuat(toVec3(o.anchor), quat);
    const rSq = o.radius_sq !== undefined ? Math.max(0, toNumber(o.radius_sq)) : -1;
    const r = rSq > 1e-12
      ? Math.sqrt(rSq)
      : o.rim_point
        ? len3(sub3(rotateByQuat(toVec3(o.rim_point), quat), center))
        : 0;
    const solids = allObjects.filter((s) => s.type === "solid" && s.vertices && s.vertices.length >= 4);
    if (solids.length > 0 && r > 1e-6) {
      let maxDist = 0;
      let minVertDist = Infinity;
      for (const s of solids) {
        for (const vRaw of s.vertices!) {
          const d = len3(sub3(rotateByQuat(toVec3(vRaw), quat), center));
          if (d > maxDist) maxDist = d;
          if (d < minVertDist) minVertDist = d;
        }
      }
      if (Math.abs(maxDist - r) <= r * 0.04 && Math.abs(minVertDist - r) <= r * 0.04) {
        return "CIRCUMSCRIBED_SPHERE";
      }
      if (r < minVertDist * 0.96) {
        return "INSCRIBED_SPHERE";
      }
    }
    const curvedHosts = allObjects.filter(
      (s) => s.id !== o.id && s.type === "curved_solid" && (s.curved_kind === "cone" || s.curved_kind === "cylinder") && s.anchor,
    );
    if (curvedHosts.length > 0 && r > 1e-6) {
      if (/\bnội\s+tiếp\b/iu.test(`${o.label ?? ""} ${o.role ?? ""}`)) return "INSCRIBED_SPHERE";
      if (/\bngoại\s+tiếp\b/iu.test(`${o.label ?? ""} ${o.role ?? ""}`)) return "CIRCUMSCRIBED_SPHERE";
    }
  }
  return "STANDALONE_SPHERE";
}

export function extractCurvedVolume(
  o: SceneObject,
  visibleObjects: readonly SceneObject[],
  quat: Quat4,
  isPrimary: boolean,
): CurvedVolume | null {
  if (o.type !== "curved_solid" || !o.curved_kind || !o.anchor) return null;
  if (o.curved_kind !== "ball" && o.curved_kind !== "cylinder" && o.curved_kind !== "cone") {
    return null;
  }
  const kind = o.curved_kind;
  const anchor = rotateByQuat(toVec3(o.anchor), quat);
  if (!finite3(anchor)) return null;

  let radius = 0;
  if (o.radius_sq !== undefined && o.radius_sq !== null) {
    radius = Math.sqrt(Math.max(0, toNumber(o.radius_sq)));
  }
  if (!(radius > 1e-6) && o.rim_point) {
    radius = len3(sub3(rotateByQuat(toVec3(o.rim_point), quat), anchor));
  }
  if (!(radius > 1e-6) || !Number.isFinite(radius)) return null;

  if (o.curved_kind === "ball") {
    return {
      id: o.id,
      kind: "ball",
      anchor,
      top: null,
      radius,
      height: 0,
      sphereRole: classifySphereRolePure(o, visibleObjects, quat),
      isPrimary,
    };
  }

  let height = o.height_sq !== undefined && o.height_sq !== null
    ? Math.sqrt(Math.max(0, toNumber(o.height_sq)))
    : 0;
  let top: Vec3 | null = null;
  if (o.apex_or_top) {
    top = rotateByQuat(toVec3(o.apex_or_top), quat);
    const axisLen = len3(sub3(top, anchor));
    if (axisLen > 1e-6) height = axisLen;
  } else if (height > 1e-6) {
    top = rotateByQuat([toNumber(o.anchor[0]), toNumber(o.anchor[1]), toNumber(o.anchor[2]) + height], quat);
  }
  if (!top || !finite3(top) || !(height > 1e-6)) return null;

  let capBasis: [Vec3, Vec3] | undefined;
  if (o.curved_kind === "cylinder") {
    const baseCircle = visibleObjects.find((cand) => {
      if (cand.type !== "circle3" || cand.surface_role !== "BASE_REGION" || !cand.center || !cand.normal) {
        return false;
      }
      const cc = rotateByQuat(toVec3(cand.center), quat);
      return len3(sub3(cc, anchor)) <= 1e-4 || len3(sub3(cc, top!)) <= 1e-4;
    });
    if (baseCircle?.normal) {
      const capNormal = norm3(rotateByQuat(toVec3(baseCircle.normal), quat));
      const dHat = norm3(sub3(top, anchor));
      if (len3(cross3(dHat, capNormal)) > 1e-4) {
        capBasis = orthonormalTangentBasis(capNormal);
      }
    }
  }

  return {
    id: o.id,
    kind,
    anchor,
    top,
    radius,
    height,
    capBasis,
    sphereRole: "STANDALONE_SPHERE",
    isPrimary,
  };
}

export function isExplicitOxyzScenePure(
  scene: Scene3D & { coordinate_frame?: string },
  visibleObjects: readonly SceneObject[],
): boolean {
  if (typeof scene.coordinate_frame === "string" && /oxyz|cartesian/i.test(scene.coordinate_frame)) {
    return true;
  }
  const hasExplicitAxisObj = visibleObjects.some(
    (o) =>
      (o.type as string) === "axes"
      || /^(?:truc[:_](?:Ox|Oy|Oz|O)|axis[:_](?:x|y|z))$/i.test(o.id),
  );
  if (hasExplicitAxisObj) return true;

  // Never trigger Oxyz axes when the scene contains a solid polyhedron, cone, or cylinder
  // whose base center happens to be named O=(0,0,0).
  const hasSolidOrConeOrCylinder = visibleObjects.some(
    (o) =>
      o.type === "solid"
      || (o.type === "curved_solid" && (o.curved_kind === "cone" || o.curved_kind === "cylinder")),
  );
  if (hasSolidOrConeOrCylinder) return false;

  const hasOriginPoint = visibleObjects.some(
    (o) =>
      o.type === "point3"
      && (o.notation ?? "").trim() === "O"
      && o.xyz
      && len3(toVec3(o.xyz)) <= 1e-6,
  );
  if (!hasOriginPoint) return false;

  // Require >= 2 axis-intercept points on distinct coordinate axes OR explicit Oxyz wording in events/labels
  let axisBits = 0;
  for (const o of visibleObjects) {
    if (o.type !== "point3" || !o.xyz) continue;
    const [x, y, z] = toVec3(o.xyz);
    const nz = [Math.abs(x) > 1e-6, Math.abs(y) > 1e-6, Math.abs(z) > 1e-6];
    const count = (nz[0] ? 1 : 0) + (nz[1] ? 1 : 0) + (nz[2] ? 1 : 0);
    if (count === 1) {
      if (nz[0]) axisBits |= 1;
      if (nz[1]) axisBits |= 2;
      if (nz[2]) axisBits |= 4;
    }
  }
  const distinctAxesCount = (axisBits & 1 ? 1 : 0) + (axisBits & 2 ? 1 : 0) + (axisBits & 4 ? 1 : 0);
  if (distinctAxesCount >= 2) return true;

  const oxyzRegex = /\bOxyz\b|hệ trục|trục tọa độ/i;
  return (
    visibleObjects.some((o) => oxyzRegex.test(`${o.label ?? ""} ${o.notation ?? ""}`))
    || (scene.events ?? []).some((e) => oxyzRegex.test(`${e.explanation ?? ""} ${e.learner_text ?? ""}`))
  );
}

export function safeVec3(v: ExactVec3 | undefined | null, quat: Quat4): Vec3 | null {
  if (!v) return null;
  const p = rotateByQuat(toVec3(v), quat);
  return finite3(p) ? p : null;
}
