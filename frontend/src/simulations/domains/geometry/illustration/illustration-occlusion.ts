import { chiaTamGiac } from "../polygon-triangulate";
import { toVec3, type SceneObject, type Vec3 } from "../scene3d-model";
import {
  add3,
  cross3,
  dot3,
  finite3,
  len3,
  norm3,
  projectOrtho,
  rotateByQuat,
  scale3,
  sub3,
  type CurvedVolume,
  type OrthoBasis,
  type Quat4,
} from "./illustration-math";

export interface OrthoTriangle {
  readonly surfaceId: string;
  readonly a3: Vec3;
  readonly b3: Vec3;
  readonly c3: Vec3;
  readonly normal: Vec3;
  readonly au: number;
  readonly av: number;
  readonly az: number;
  readonly bu: number;
  readonly bv: number;
  readonly bz: number;
  readonly cu: number;
  readonly cv: number;
  readonly cz: number;
  readonly minU: number;
  readonly maxU: number;
  readonly minV: number;
  readonly maxV: number;
  readonly denom2: number;
  readonly frontFacing: boolean;
}

export interface VisibilitySpan {
  readonly t0: number;
  readonly t1: number;
  readonly visibility: "VISIBLE" | "HIDDEN";
}

export function buildOrthoTriangles(
  solids: readonly SceneObject[],
  quat: Quat4,
  basis: OrthoBasis,
): OrthoTriangle[] {
  const triangles: OrthoTriangle[] = [];
  for (const solid of solids) {
    if (solid.type !== "solid" || !solid.vertices || !solid.faces) continue;
    const verts = solid.vertices.map((v) => rotateByQuat(toVec3(v), quat));
    if (verts.length === 0 || !verts.every(finite3)) continue;

    let cx = 0;
    let cy = 0;
    let cz = 0;
    for (const v of verts) {
      cx += v[0];
      cy += v[1];
      cz += v[2];
    }
    const centroid: Vec3 = [cx / verts.length, cy / verts.length, cz / verts.length];

    solid.faces.forEach((face, faceIndex) => {
      const surfaceId = `${solid.id}::face:${faceIndex}`;
      const policy = solid.surfaces?.find((s) => s.surface_id === surfaceId);
      if (policy && (policy.surface_role !== "SOLID_FACE" || !policy.occludes_edges)) return;
      const pts = face.map((idx) => verts[idx]).filter((p): p is Vec3 => Boolean(p));
      if (pts.length < 3) return;

      for (const [ia, ib, ic] of chiaTamGiac(pts)) {
        const a3 = pts[ia]!;
        const b3 = pts[ib]!;
        const c3 = pts[ic]!;
        let normal = norm3(cross3(sub3(b3, a3), sub3(c3, a3)));
        if (len3(normal) < 0.5) continue;
        if (dot3(normal, sub3(a3, centroid)) < 0) {
          normal = [-normal[0], -normal[1], -normal[2]];
        }
        const pa = projectOrtho(a3, basis);
        const pb = projectOrtho(b3, basis);
        const pc = projectOrtho(c3, basis);
        const denom2 = (pb.u - pa.u) * (pc.v - pa.v) - (pc.u - pa.u) * (pb.v - pa.v);
        if (Math.abs(denom2) < 1e-12) continue; // Edge-on triangle cannot occlude interior rays
        triangles.push({
          surfaceId,
          a3,
          b3,
          c3,
          normal,
          au: pa.u,
          av: pa.v,
          az: pa.depth,
          bu: pb.u,
          bv: pb.v,
          bz: pb.depth,
          cu: pc.u,
          cv: pc.v,
          cz: pc.depth,
          minU: Math.min(pa.u, pb.u, pc.u),
          maxU: Math.max(pa.u, pb.u, pc.u),
          minV: Math.min(pa.v, pb.v, pc.v),
          maxV: Math.max(pa.v, pb.v, pc.v),
          denom2,
          frontFacing: dot3(normal, basis.dir) > 1e-6,
        });
      }
    });
  }
  return triangles;
}

export function pointInOrthoTriangleDepth(
  u: number,
  v: number,
  t: OrthoTriangle,
  epsUv = 1e-6,
): number | null {
  if (u < t.minU - epsUv || u > t.maxU + epsUv || v < t.minV - epsUv || v > t.maxV + epsUv) {
    return null;
  }
  const du = u - t.au;
  const dv = v - t.av;
  const bu = t.bu - t.au;
  const bv = t.bv - t.av;
  const cu = t.cu - t.au;
  const cv = t.cv - t.av;
  const w1 = (du * cv - dv * cu) / t.denom2;
  const w2 = (bu * dv - bv * du) / t.denom2;
  const w0 = 1 - w1 - w2;
  if (w0 < -epsUv || w1 < -epsUv || w2 < -epsUv) return null;
  return w0 * t.az + w1 * t.bz + w2 * t.cz;
}

function closestDistPointToTriPlane(p: Vec3, t: OrthoTriangle): number {
  return Math.abs(dot3(sub3(p, t.a3), t.normal));
}

export function pointIsOccludedByCurvedOrtho(
  p: Vec3,
  dir: Vec3,
  volumes: readonly CurvedVolume[],
  excludeVolumeId?: string,
): boolean {
  for (const vol of volumes) {
    if (excludeVolumeId && vol.id === excludeVolumeId) continue;
    // Circumscribed transparent spheres never hide geometry enclosed inside them
    if (vol.kind === "ball" && vol.sphereRole === "CIRCUMSCRIBED_SPHERE") continue;
    const r = vol.radius;
    if (!(r > 1e-6)) continue;

    if (vol.kind === "ball") {
      const rel = sub3(p, vol.anchor);
      const tProj = -dot3(rel, dir);
      // Point is on the front half or outside in front of the sphere center
      if (tProj <= 1e-5 * r) continue;
      const distSqFromOrigin = dot3(rel, rel);
      const perpSq = distSqFromOrigin - tProj * tProj;
      const onSurfaceBias = Math.abs(distSqFromOrigin - r * r) < r * r * 2e-5;
      if (perpSq < r * r - (onSurfaceBias ? r * r * 2e-5 : r * r * 1e-7)) {
        return true;
      }
      continue;
    }

    if (!vol.top || !(vol.height > 1e-6)) continue;
    if (vol.kind === "cylinder" && vol.capBasis) {
      const [u1, u2] = vol.capBasis;
      const dVec = sub3(vol.top, vol.anchor);
      const capN = cross3(u1, u2);
      const denom = dot3(capN, dVec);
      if (Math.abs(denom) > 1e-8) {
        const rel = sub3(p, vol.anchor);
        const s0 = dot3(rel, capN) / denom;
        const ds = dot3(dir, capN) / denom;
        let tLo = 0;
        let tHi = Infinity;
        if (Math.abs(ds) < 1e-12) {
          if (s0 <= 0 || s0 >= 1) continue;
        } else {
          const tA = -s0 / ds;
          const tB = (1 - s0) / ds;
          tLo = Math.max(0, Math.min(tA, tB));
          tHi = Math.max(tA, tB);
        }
        if (!(tHi > tLo + 1e-6)) continue;
        const pCap = sub3(rel, scale3(dVec, s0));
        const dCap = sub3(dir, scale3(dVec, ds));
        const px = dot3(pCap, u1);
        const py = dot3(pCap, u2);
        const dx = dot3(dCap, u1);
        const dy = dot3(dCap, u2);
        const qa = dx * dx + dy * dy;
        const qb = 2 * (px * dx + py * dy);
        const at = (t: number) => (px + dx * t) ** 2 + (py + dy * t) ** 2 - r * r;
        let minVal = Math.min(at(tLo), Number.isFinite(tHi) ? at(tHi) : at(tLo));
        if (qa > 1e-12) {
          const tOpt = Math.max(tLo, Math.min(tHi, -qb / (2 * qa)));
          if (Number.isFinite(tOpt)) minVal = Math.min(minVal, at(tOpt));
        }
        const bias = tLo === 0 && at(0) < 0 && at(0) > -r * r * 2e-5 ? at(0) : 0;
        if (minVal - bias < -r * r * 1e-7) return true;
        continue;
      }
    }

    const axis = norm3(sub3(vol.top, vol.anchor));
    const rel = sub3(p, vol.anchor);
    const z0 = dot3(rel, axis);
    const dz = dot3(dir, axis);
    let tLo = 0;
    let tHi = Infinity;
    if (Math.abs(dz) < 1e-12) {
      if (z0 <= 0 || z0 >= vol.height) continue;
    } else {
      const tA = -z0 / dz;
      const tB = (vol.height - z0) / dz;
      tLo = Math.max(0, Math.min(tA, tB));
      tHi = Math.max(tA, tB);
    }
    if (!(tHi > tLo + 1e-6)) continue;

    const pPerp = sub3(rel, scale3(axis, z0));
    const dPerp = sub3(dir, scale3(axis, dz));
    const r0 = vol.kind === "cone" ? r * (1 - z0 / vol.height) : r;
    const dr = vol.kind === "cone" ? (-r * dz) / vol.height : 0;
    const qa = dot3(dPerp, dPerp) - dr * dr;
    const qb = 2 * (dot3(pPerp, dPerp) - r0 * dr);
    const at = (t: number) => {
      const v = add3(pPerp, scale3(dPerp, t));
      return dot3(v, v) - (r0 + dr * t) ** 2;
    };
    let minVal = Math.min(at(tLo), Number.isFinite(tHi) ? at(tHi) : at(tLo));
    if (qa > 1e-12) {
      const tOpt = Math.max(tLo, Math.min(tHi, -qb / (2 * qa)));
      if (Number.isFinite(tOpt)) minVal = Math.min(minVal, at(tOpt));
    }
    const bias = tLo === 0 && at(0) < 0 && at(0) > -r * r * 2e-5 ? at(0) : 0;
    if (minVal - bias < -r * r * 1e-7) return true;
  }
  return false;
}

export function pointIsHiddenOrtho(
  p: Vec3,
  basis: OrthoBasis,
  triangles: readonly OrthoTriangle[],
  curvedVolumes: readonly CurvedVolume[],
  excludedSurfaces: ReadonlySet<string>,
  options: {
    readonly checkContainingBackface?: boolean;
    readonly excludeVolumeId?: string;
    readonly depthTol?: number;
  } = {},
): boolean {
  const proj = projectOrtho(p, basis);
  const depthTol = options.depthTol ?? 1e-4;
  const uvTol = 1e-5;
  const onFaceTol = 1e-4;
  let onAnyContainingTri = false;
  let anyContainingFront = false;

  for (const t of triangles) {
    if (excludedSurfaces.has(t.surfaceId)) continue;
    const triZ = pointInOrthoTriangleDepth(proj.u, proj.v, t, uvTol);
    if (triZ === null) continue;
    if (options.checkContainingBackface && closestDistPointToTriPlane(p, t) <= onFaceTol && Math.abs(triZ - proj.depth) <= onFaceTol) {
      onAnyContainingTri = true;
      if (t.frontFacing) anyContainingFront = true;
      continue;
    }
    if (triZ > proj.depth + depthTol) {
      return true;
    }
  }
  if (options.checkContainingBackface && onAnyContainingTri && !anyContainingFront) {
    return true;
  }
  if (pointIsOccludedByCurvedOrtho(p, basis.dir, curvedVolumes, options.excludeVolumeId)) {
    return true;
  }
  return false;
}

export function classifySegmentSpansOrtho(
  a: Vec3,
  b: Vec3,
  basis: OrthoBasis,
  triangles: readonly OrthoTriangle[],
  curvedVolumes: readonly CurvedVolume[],
  excludedSurfaces: ReadonlySet<string>,
  options: {
    readonly checkContainingBackface?: boolean;
    readonly excludeVolumeId?: string;
    readonly sampleCount?: number;
  } = {},
): VisibilitySpan[] {
  const n = Math.max(14, Math.min(32, Math.ceil((options.sampleCount ?? 24) * 0.55)));
  const ab = sub3(b, a);
  const len = len3(ab);
  if (!(len > 1e-8)) return [];
  const scaleTol = Math.max(1e-4, len * 1e-4);

  const testT = (t: number): boolean => {
    const p = add3(a, scale3(ab, t));
    return pointIsHiddenOrtho(p, basis, triangles, curvedVolumes, excludedSurfaces, {
      checkContainingBackface: options.checkContainingBackface,
      excludeVolumeId: options.excludeVolumeId,
      depthTol: scaleTol,
    });
  };

  const states: boolean[] = [];
  for (let i = 0; i < n; i += 1) {
    states.push(testT((i + 0.5) / n));
  }

  // Refine transition boundaries with 4 binary steps for crisp sub-pixel precision at low cost
  const spans: VisibilitySpan[] = [];
  let startT = 0;
  let curState = states[0]!;
  for (let i = 1; i < n; i += 1) {
    if (states[i] === curState) continue;
    let lo = (i - 0.5) / n;
    let hi = (i + 0.5) / n;
    for (let step = 0; step < 4; step += 1) {
      const mid = (lo + hi) / 2;
      if (testT(mid) === curState) {
        lo = mid;
      } else {
        hi = mid;
      }
    }
    const splitT = (lo + hi) / 2;
    spans.push({
      t0: startT,
      t1: splitT,
      visibility: curState ? "HIDDEN" : "VISIBLE",
    });
    startT = splitT;
    curState = states[i]!;
  }
  spans.push({
    t0: startT,
    t1: 1,
    visibility: curState ? "HIDDEN" : "VISIBLE",
  });
  return spans;
}

export function computeCurvedSilhouetteGenerators(
  vol: CurvedVolume,
  dir: Vec3,
): readonly [Vec3, Vec3][] {
  if (vol.kind === "ball" || !vol.top || !(vol.height > 1e-6)) return [];
  const r = vol.radius;

  if (vol.kind === "cylinder" && vol.capBasis) {
    const [u1, u2] = vol.capBasis;
    const dVec = sub3(vol.top, vol.anchor);
    const A = -dot3(cross3(u1, dVec), dir);
    const B = dot3(cross3(u2, dVec), dir);
    if (Math.hypot(A, B) <= 1e-9) return [];
    const theta0 = Math.atan2(-B, A); // A*sin(t) + B*cos(t) = 0 -> tan(t) = -B/A
    const out: [Vec3, Vec3][] = [];
    for (const theta of [theta0, theta0 + Math.PI]) {
      const offset = add3(scale3(u1, r * Math.cos(theta)), scale3(u2, r * Math.sin(theta)));
      out.push([add3(vol.anchor, offset), add3(vol.top, offset)]);
    }
    return out;
  }

  const axis = norm3(sub3(vol.top, vol.anchor));
  const cosAxial = dot3(dir, axis);
  const sinSq = Math.max(0, 1 - cosAxial * cosAxial);
  const sinAxial = Math.sqrt(sinSq);
  if (sinAxial < 1e-5) return [];

  const radial = norm3(sub3(dir, scale3(axis, cosAxial)));
  const across = norm3(cross3(axis, radial));

  let cosTheta = 0;
  if (vol.kind === "cone") {
    cosTheta = -((r / vol.height) * cosAxial) / sinAxial;
    if (Math.abs(cosTheta) >= 1 - 1e-6) return [];
  }
  const sinTheta = Math.sqrt(Math.max(0, 1 - cosTheta * cosTheta));
  const gens: [Vec3, Vec3][] = [];
  for (const sign of [-1, 1]) {
    const u = add3(scale3(radial, cosTheta), scale3(across, sign * sinTheta));
    const pBase = add3(vol.anchor, scale3(u, r));
    const pTop = vol.kind === "cone" ? vol.top : add3(vol.top, scale3(u, r));
    gens.push([pBase, pTop]);
  }
  return gens;
}

export interface ClassifiedCurveSegment {
  readonly points: readonly Vec3[];
  readonly visibility: "VISIBLE" | "HIDDEN";
}

export function analyticSurfaceNormalOnCurvedVolume(
  vol: CurvedVolume,
  p: Vec3,
): Vec3 | null {
  if (vol.kind === "ball") {
    const rel = sub3(p, vol.anchor);
    return len3(rel) > 1e-6 ? norm3(rel) : null;
  }
  if (!vol.top || !(vol.height > 1e-6)) return null;
  if (vol.kind === "cylinder") {
    if (vol.capBasis) {
      const [u1, u2] = vol.capBasis;
      const dVec = sub3(vol.top, vol.anchor);
      const capN = norm3(cross3(u1, u2));
      const rel = sub3(p, vol.anchor);
      const denom = dot3(capN, dVec);
      if (Math.abs(denom) > 1e-8) {
        const s = dot3(rel, capN) / denom;
        const axisPt = add3(vol.anchor, scale3(dVec, s));
        const rad = sub3(p, axisPt);
        if (len3(rad) > 1e-6) {
          // Lateral outward normal orthogonal to tangent and dVec
          const tan = cross3(capN, rad);
          const lat = norm3(cross3(tan, dVec));
          if (dot3(lat, rad) < 0) return [-lat[0], -lat[1], -lat[2]];
          return lat;
        }
      }
    }
    const axis = norm3(sub3(vol.top, vol.anchor));
    const rel = sub3(p, vol.anchor);
    const perp = sub3(rel, scale3(axis, dot3(rel, axis)));
    return len3(perp) > 1e-6 ? norm3(perp) : null;
  }
  // Right cone: normal = e_r + (R / H) * axis
  const axis = norm3(sub3(vol.top, vol.anchor));
  const rel = sub3(p, vol.anchor);
  const z = dot3(rel, axis);
  const perp = sub3(rel, scale3(axis, z));
  if (len3(perp) <= 1e-6) return null;
  const er = norm3(perp);
  return norm3(add3(er, scale3(axis, vol.radius / vol.height)));
}

export function sampleAndClassifyLoop(
  pointAtTheta: (theta: number) => Vec3,
  basis: OrthoBasis,
  triangles: readonly OrthoTriangle[],
  curvedVolumes: readonly CurvedVolume[],
  excludedSurfaces: ReadonlySet<string>,
  options: {
    readonly excludeVolumeId?: string;
    readonly parentVol?: CurvedVolume;
    readonly parentCapOutwardNormal?: Vec3;
    readonly steps?: number;
  } = {},
): { readonly polygon: readonly Vec3[]; readonly runs: readonly ClassifiedCurveSegment[] } {
  const steps = options.steps ?? 64;
  const polygon: Vec3[] = [];
  const edgeHidden: boolean[] = [];

  // For cylinder/cone caps: if the cap itself faces the viewer, only external occluders can hide it;
  // if the cap faces away from the viewer, the back arc (where lateral surface normal faces away) is hidden.
  const capFrontFacing =
    options.parentCapOutwardNormal !== undefined
      ? dot3(norm3(options.parentCapOutwardNormal), basis.dir) > 1e-4
      : null;

  for (let i = 0; i < steps; i += 1) {
    const t0 = (i / steps) * Math.PI * 2;
    const tMid = ((i + 0.5) / steps) * Math.PI * 2;
    polygon.push(pointAtTheta(t0));
    const pMid = pointAtTheta(tMid);

    let hidden = false;
    if (options.parentVol) {
      if (capFrontFacing === false) {
        const latN = analyticSurfaceNormalOnCurvedVolume(options.parentVol, pMid);
        if (latN && dot3(latN, basis.dir) < -1e-4) {
          hidden = true;
        }
      } else if (capFrontFacing === null) {
        // General conic curve (circle3/ellipse3 on ball/cone/cylinder)
        const surfN = analyticSurfaceNormalOnCurvedVolume(options.parentVol, pMid);
        if (surfN && dot3(surfN, basis.dir) < -1e-4) {
          hidden = true;
        }
      }
    }

    if (!hidden) {
      hidden = pointIsHiddenOrtho(pMid, basis, triangles, curvedVolumes, excludedSurfaces, {
        excludeVolumeId: options.excludeVolumeId ?? options.parentVol?.id,
        depthTol: 1e-3,
      });
    }
    edgeHidden.push(hidden);
  }

  const runs: ClassifiedCurveSegment[] = [];
  if (edgeHidden.length === 0) return { polygon, runs };

  // Merge circularly so we start at a state transition if mixed
  let startIdx = 0;
  const hasMix = edgeHidden.some((h) => h !== edgeHidden[0]);
  if (hasMix) {
    for (let i = 0; i < steps; i += 1) {
      if (edgeHidden[i] !== edgeHidden[(i - 1 + steps) % steps]) {
        startIdx = i;
        break;
      }
    }
  }

  let curStart = startIdx;
  let curState = edgeHidden[startIdx]!;
  for (let offset = 1; offset <= steps; offset += 1) {
    const idx = (startIdx + offset) % steps;
    if (offset < steps && edgeHidden[idx] === curState) continue;
    const pts: Vec3[] = [];
    const segLen = offset - ((curStart - startIdx + steps) % steps);
    for (let k = 0; k <= segLen; k += 1) {
      pts.push(polygon[(curStart + k) % steps]!);
    }
    runs.push({
      points: pts,
      visibility: curState ? "HIDDEN" : "VISIBLE",
    });
    if (offset < steps) {
      curStart = idx;
      curState = edgeHidden[idx]!;
    }
  }

  return { polygon, runs };
}
