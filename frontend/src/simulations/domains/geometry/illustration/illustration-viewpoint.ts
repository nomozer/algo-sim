import { huongTuGoc, danhGiaGocNhin, type Diem3 } from "../scene3d-camera";
import { toNumber, toVec3, type Scene3D, type SceneObject, type Vec3 } from "../scene3d-model";
import { kyHieu } from "../scene3d-presentation";
import { vaiTroMien } from "../scene3d-roles";
import {
  cross3,
  dot3,
  isExplicitOxyzScenePure,
  len3,
  norm3,
  projectOrtho,
  buildOrthoBasis,
  rotateByQuat,
  sub3,
  type CurvedVolume,
  type OrthoBasis,
  type Quat4,
} from "./illustration-math";
import type { IllustrationViewpoint } from "./illustration-types";

export function canonicalSegKey3(a: Vec3, b: Vec3): string {
  const ka = a.map((v) => v.toFixed(4)).join(",");
  const kb = b.map((v) => v.toFixed(4)).join(",");
  return ka <= kb ? `${ka}|${kb}` : `${kb}|${ka}`;
}

function pointKey3(a: Vec3): string {
  return a.map((v) => v.toFixed(4)).join("|");
}

export interface SemanticTargetSummary {
  readonly resultQuantityIds: ReadonlySet<string>;
  readonly goalDepIds: ReadonlySet<string>;
  readonly targetDistanceSegments: readonly (readonly [Vec3, Vec3])[];
  readonly targetDistanceSegKeys: ReadonlySet<string>;
  readonly targetSkewSegments: readonly (readonly [Vec3, Vec3])[];
  readonly targetSkewSegKeys: ReadonlySet<string>;
  readonly targetEndpointKeys: ReadonlySet<string>;
  readonly targetAngleIds: ReadonlySet<string>;
  readonly hasExplicitTargetGoal: boolean;
}

function resolveObjectEndpoints3(
  obj: SceneObject,
  byId: ReadonlyMap<string, SceneObject>,
  quat: Quat4,
): readonly [Vec3, Vec3] | null {
  if (obj.type === "segment3") {
    const pa = obj.point_a ?? obj.endpoints?.[0];
    const pb = obj.point_b ?? obj.endpoints?.[1];
    if (pa && pb) {
      return [rotateByQuat(toVec3(pa), quat), rotateByQuat(toVec3(pb), quat)];
    }
    const ids = obj.endpoint_ids ?? obj.depends ?? [];
    const pts = ids
      .map((id) => byId.get(id))
      .filter((x): x is SceneObject => Boolean(x && x.type === "point3" && x.xyz));
    if (pts.length >= 2) {
      return [rotateByQuat(toVec3(pts[0]!.xyz!), quat), rotateByQuat(toVec3(pts[1]!.xyz!), quat)];
    }
    return null;
  }
  if (obj.type === "line3") {
    const ids = obj.endpoint_ids ?? obj.depends ?? [];
    const pts = ids
      .map((id) => byId.get(id))
      .filter((x): x is SceneObject => Boolean(x && x.type === "point3" && x.xyz));
    if (pts.length >= 2) {
      return [rotateByQuat(toVec3(pts[0]!.xyz!), quat), rotateByQuat(toVec3(pts[1]!.xyz!), quat)];
    }
  }
  return null;
}

/**
 * Shared pure semantic extractor (§5, §8, §9): distinguishes primary mathematical targets
 * (distance segments, common perpendiculars, skew/studied lines, result angles, sections)
 * from intermediate perpendicularity verification checks and auxiliary construction edges.
 */
export function extractSemanticTargets(
  scene: Scene3D,
  visibleObjects: readonly SceneObject[],
  quat: Quat4,
): SemanticTargetSummary {
  const byId = new Map(scene.objects.map((o) => [o.id, o]));
  const finalEventObjects = new Set(
    (scene.events ?? [])
      .filter((e) => e.semantic_kind === "FINAL_RESULT" && e.object)
      .map((e) => e.object as string),
  );

  const explicitTargetQuantities = scene.objects.filter(
    (o) =>
      o.type === "quantity"
      && ((o.display_group ?? []).includes("target")
        || o.annotation?.role === "result"
        || o.annotation?.category === "result"),
  );
  const resultQuantities =
    explicitTargetQuantities.length > 0
      ? explicitTargetQuantities
      : scene.objects.filter(
          (o) =>
            o.type === "quantity"
            && (finalEventObjects.has(o.id)
              || (!(o.display_group ?? []).includes("given")
                && o.annotation?.role !== "intermediate"
                && (o.annotation?.category as string | undefined) !== "intermediate"
                && (o.depends?.length ?? 0) > 0)),
        );

  const resultQuantityIds = new Set(resultQuantities.map((o) => o.id));
  const goalDepIds = new Set<string>();
  for (const q of resultQuantities) {
    for (const dep of q.depends ?? []) {
      goalDepIds.add(dep);
    }
  }

  const targetDistanceSegments: Array<readonly [Vec3, Vec3]> = [];
  const targetDistanceSegKeys = new Set<string>();
  const targetSkewSegments: Array<readonly [Vec3, Vec3]> = [];
  const targetSkewSegKeys = new Set<string>();
  const targetEndpointKeys = new Set<string>();

  const addDistanceSeg = (pa: Vec3, pb: Vec3) => {
    if (!(len3(sub3(pb, pa)) > 1e-6)) return;
    const key = canonicalSegKey3(pa, pb);
    if (!targetDistanceSegKeys.has(key)) {
      targetDistanceSegKeys.add(key);
      targetDistanceSegments.push([pa, pb]);
    }
    targetEndpointKeys.add(pointKey3(pa));
    targetEndpointKeys.add(pointKey3(pb));
  };

  const addSkewSeg = (pa: Vec3, pb: Vec3) => {
    if (!(len3(sub3(pb, pa)) > 1e-6)) return;
    const key = canonicalSegKey3(pa, pb);
    if (!targetSkewSegKeys.has(key)) {
      targetSkewSegKeys.add(key);
      targetSkewSegments.push([pa, pb]);
    }
    targetEndpointKeys.add(pointKey3(pa));
    targetEndpointKeys.add(pointKey3(pb));
  };

  for (const q of resultQuantities) {
    const ann = q.annotation;
    if (ann) {
      if ((ann.kind === "length" || ann.kind === "distance") && (ann.subject_ids?.length ?? 0) >= 2) {
        const subObjs = ann.subject_ids.map((id) => byId.get(id)).filter((x): x is SceneObject => Boolean(x));
        const subPts = subObjs.filter((x) => x.type === "point3" && x.xyz);
        if (subPts.length === 2 && subObjs.length === 2) {
          addDistanceSeg(rotateByQuat(toVec3(subPts[0]!.xyz!), quat), rotateByQuat(toVec3(subPts[1]!.xyz!), quat));
        }
        const subLines = subObjs.filter((x) => x.type === "line3" || x.type === "segment3");
        if (ann.kind === "distance" && subLines.length >= 2) {
          for (const ln of subLines) {
            const pair = resolveObjectEndpoints3(ln, byId, quat);
            if (pair) addSkewSeg(pair[0], pair[1]);
          }
        }
      }
      const w = ann.witness;
      if (w?.foot) {
        const foot = rotateByQuat(toVec3(w.foot), quat);
        const rawFrom = w.from_point ?? byId.get(w.from)?.xyz;
        if (rawFrom) {
          addDistanceSeg(rotateByQuat(toVec3(rawFrom), quat), foot);
        }
      }
    }
  }

  for (const o of visibleObjects) {
    if (o.type === "line3" && (goalDepIds.has(o.id) || (o.display_group ?? []).includes("target"))) {
      const pair = resolveObjectEndpoints3(o, byId, quat);
      if (pair) {
        const k = canonicalSegKey3(pair[0], pair[1]);
        if (!targetDistanceSegKeys.has(k)) {
          addSkewSeg(pair[0], pair[1]);
        }
      }
    } else if (
      o.type === "segment3"
      && ((o.display_group ?? []).includes("target") || goalDepIds.has(o.id))
    ) {
      const pair = resolveObjectEndpoints3(o, byId, quat);
      if (pair) {
        const k = canonicalSegKey3(pair[0], pair[1]);
        if (!targetSkewSegKeys.has(k)) {
          addDistanceSeg(pair[0], pair[1]);
        }
      }
    }
  }

  const hasExplicitTargetGoal =
    resultQuantities.length > 0
    || visibleObjects.some((o) => o.type === "section" || (o.type === "polygon3" && vaiTroMien(o) === "section"));

  const targetAngleIds = new Set<string>();
  for (const o of scene.objects) {
    if (o.type !== "quantity" || !o.angle_construction) continue;
    if (resultQuantityIds.has(o.id) || (o.display_group ?? []).includes("target") || !hasExplicitTargetGoal) {
      targetAngleIds.add(o.id);
    }
  }

  return {
    resultQuantityIds,
    goalDepIds,
    targetDistanceSegments,
    targetDistanceSegKeys,
    targetSkewSegments,
    targetSkewSegKeys,
    targetEndpointKeys,
    targetAngleIds,
    hasExplicitTargetGoal,
  };
}

export interface ViewpointGeometryContext {
  readonly corePoints: Vec3[];
  readonly namedPoints: Vec3[];
  readonly edges: [number, number][];
  readonly faces: number[][];
  readonly focusNormals: Vec3[];
  readonly baseNormals: Vec3[];
  readonly focusSegments: readonly (readonly [Vec3, Vec3])[];
  readonly targetSegments: readonly (readonly [Vec3, Vec3])[];
  readonly curvedVolumes: readonly CurvedVolume[];
  readonly isPureBallOnly: boolean;
  readonly isOxyz: boolean;
  readonly oxyzAxes: readonly [Vec3, Vec3, Vec3];
  readonly nonAxisNamedPoints: readonly Vec3[];
}

const MAX_VIEWPOINT_CANDIDATES = 36;

export function buildViewpointContext(
  visibleObjects: readonly SceneObject[],
  quat: Quat4,
  curvedVolumes: readonly CurvedVolume[],
  scene: Scene3D,
  rawVisible: readonly SceneObject[] = visibleObjects,
  conicBounds: readonly Vec3[] = [],
): ViewpointGeometryContext {
  const semantics = extractSemanticTargets(scene, visibleObjects, quat);
  const goalDepIds = semantics.goalDepIds;
  const pts: Vec3[] = [];
  const edges: [number, number][] = [];
  const faces: number[][] = [];
  const edgeKeys = new Set<string>();
  const ptIdxMap = new Map<string, number>();

  const addPt = (p: Vec3): number => {
    const key = p.map((x) => x.toFixed(6)).join(",");
    const hit = ptIdxMap.get(key);
    if (hit !== undefined) return hit;
    const idx = pts.length;
    pts.push(p);
    ptIdxMap.set(key, idx);
    return idx;
  };
  const addEdge = (a: number, b: number) => {
    if (a === b) return;
    const lo = a < b ? a : b;
    const hi = a < b ? b : a;
    const key = `${lo}-${hi}`;
    if (!edgeKeys.has(key)) {
      edgeKeys.add(key);
      edges.push([lo, hi]);
    }
  };

  for (const o of visibleObjects) {
    if (o.type === "solid" && o.vertices && o.faces) {
      const mapped = o.vertices.map((v) => addPt(rotateByQuat(toVec3(v), quat)));
      for (const f of o.faces) {
        if (f.length < 3) continue;
        const mf = f.map((vi) => mapped[vi]).filter((idx) => idx !== undefined);
        if (mf.length >= 3) {
          faces.push(mf);
          for (let i = 0; i < mf.length; i += 1) {
            addEdge(mf[i]!, mf[(i + 1) % mf.length]!);
          }
        }
      }
    } else if (
      (o.type === "section" || (o.type === "polygon3" && (!o.parent || vaiTroMien(o) === "base")))
      && (o.polygon || o.vertices)
    ) {
      const poly = (o.polygon ?? o.vertices)!;
      const mp = poly.map((v) => addPt(rotateByQuat(toVec3(v), quat)));
      if (mp.length >= 3 && o.closed !== false) faces.push(mp);
      for (let i = 1; i < mp.length; i += 1) addEdge(mp[i - 1]!, mp[i]!);
      if (mp.length >= 3 && o.closed !== false) addEdge(mp[mp.length - 1]!, mp[0]!);
    } else if (o.type === "segment3") {
      const pa = o.point_a ?? o.endpoints?.[0];
      const pb = o.point_b ?? o.endpoints?.[1];
      if (pa && pb) {
        addEdge(addPt(rotateByQuat(toVec3(pa), quat)), addPt(rotateByQuat(toVec3(pb), quat)));
      }
    } else if (o.type === "point3" && o.xyz) {
      addPt(rotateByQuat(toVec3(o.xyz), quat));
    }
  }

  for (const cv of curvedVolumes) {
    addPt(cv.anchor);
    if (cv.top) addPt(cv.top);
    const axis = cv.top ? norm3(sub3(cv.top, cv.anchor)) : ([0, 0, 1] as Vec3);
    const [e1, e2] = (() => {
      const ref: Vec3 = Math.abs(axis[2]) < 0.85 ? [0, 0, 1] : [1, 0, 0];
      const u = norm3(cross3(ref, axis));
      const v = norm3(cross3(axis, u));
      return [u, v] as const;
    })();
    if (cv.kind === "ball") {
      for (const s of [-1, 1]) {
        addPt([cv.anchor[0] + s * cv.radius, cv.anchor[1], cv.anchor[2]]);
        addPt([cv.anchor[0], cv.anchor[1] + s * cv.radius, cv.anchor[2]]);
        addPt([cv.anchor[0], cv.anchor[1], cv.anchor[2] + s * cv.radius]);
      }
    } else {
      for (const sign of [-1, 1]) {
        addPt([cv.anchor[0] + sign * cv.radius * e1[0], cv.anchor[1] + sign * cv.radius * e1[1], cv.anchor[2] + sign * cv.radius * e1[2]]);
        addPt([cv.anchor[0] + sign * cv.radius * e2[0], cv.anchor[1] + sign * cv.radius * e2[1], cv.anchor[2] + sign * cv.radius * e2[2]]);
      }
    }
  }
  if (pts.length < 2) {
    for (const point of conicBounds) addPt(point);
  }

  const namedPoints: Vec3[] = [];
  const nonAxisNamedPoints: Vec3[] = [];
  const isOxyz = isExplicitOxyzScenePure(scene, rawVisible);
  const oxyzAxes: readonly [Vec3, Vec3, Vec3] = [
    norm3(rotateByQuat([1, 0, 0], quat)),
    norm3(rotateByQuat([0, 1, 0], quat)),
    norm3(rotateByQuat([0, 0, 1], quat)),
  ];
  for (const o of visibleObjects) {
    if (o.type === "point3" && o.xyz && kyHieu(o)) {
      const rawP = toVec3(o.xyz);
      const rotP = rotateByQuat(rawP, quat);
      namedPoints.push(rotP);
      if (isOxyz) {
        const nzCount =
          (Math.abs(rawP[0]) > 1e-4 ? 1 : 0)
          + (Math.abs(rawP[1]) > 1e-4 ? 1 : 0)
          + (Math.abs(rawP[2]) > 1e-4 ? 1 : 0);
        if (nzCount >= 2) {
          nonAxisNamedPoints.push(rotP);
        }
      }
    }
  }

  const byId = new Map(scene.objects.map((o) => [o.id, o]));
  const focusNormals: Vec3[] = [];
  const baseNormals: Vec3[] = [];
  const focusSegments: [Vec3, Vec3][] = [];

  for (const o of visibleObjects) {
    if (o.type === "section" && (o.polygon?.length ?? 0) >= 3) {
      const poly = o.polygon!;
      const p0 = rotateByQuat(toVec3(poly[0]!), quat);
      const p1 = rotateByQuat(toVec3(poly[1]!), quat);
      const p2 = rotateByQuat(toVec3(poly[2]!), quat);
      const n = norm3(cross3(sub3(p1, p0), sub3(p2, p0)));
      if (len3(n) > 0.5) focusNormals.push(n);
    } else if (o.type === "polygon3" && (!o.parent || vaiTroMien(o) === "base") && ((o.polygon ?? o.vertices)?.length ?? 0) >= 3) {
      const poly = (o.polygon ?? o.vertices)!;
      const p0 = rotateByQuat(toVec3(poly[0]!), quat);
      const p1 = rotateByQuat(toVec3(poly[1]!), quat);
      const p2 = rotateByQuat(toVec3(poly[2]!), quat);
      const n = norm3(cross3(sub3(p1, p0), sub3(p2, p0)));
      if (len3(n) > 0.5) {
        if (vaiTroMien(o) === "base") baseNormals.push(n);
        else focusNormals.push(n);
      }
    } else if (o.type === "plane3" && o.normal) {
      const n = norm3(rotateByQuat(toVec3(o.normal), quat));
      if (
        len3(n) > 0.5
        && (o.surface_role === "SECTION_REGION"
          || o.surface_role === "CUTTING_PLANE"
          || (o.display_group ?? []).includes("target")
          || goalDepIds.has(o.id))
      ) {
        focusNormals.push(n);
      }
    } else if ((o.type === "circle3" || o.type === "ellipse3") && o.normal) {
      const n = norm3(rotateByQuat(toVec3(o.normal), quat));
      if (len3(n) > 0.5) focusNormals.push(n);
    } else if (
      o.type === "segment3"
      && ((o.display_group ?? []).includes("target") || goalDepIds.has(o.id))
    ) {
      const pa = o.point_a ?? o.endpoints?.[0];
      const pb = o.point_b ?? o.endpoints?.[1];
      if (pa && pb) {
        focusSegments.push([rotateByQuat(toVec3(pa), quat), rotateByQuat(toVec3(pb), quat)]);
      }
    } else if (o.type === "line3" && (goalDepIds.has(o.id) || (o.display_group ?? []).includes("target"))) {
      const pDeps = (o.depends ?? [])
        .map((id) => byId.get(id))
        .filter((x): x is SceneObject => Boolean(x && x.type === "point3" && x.xyz));
      if (pDeps.length >= 2) {
        focusSegments.push([
          rotateByQuat(toVec3(pDeps[0]!.xyz!), quat),
          rotateByQuat(toVec3(pDeps[1]!.xyz!), quat),
        ]);
      }
    }
  }

  // Fallback base normal from lowest-z face of visible solids when explicit base polygon3 is absent
  if (baseNormals.length === 0) {
    for (const o of visibleObjects) {
      if (o.type !== "solid" || !o.vertices || !o.faces) continue;
      const verts = o.vertices.map((v) => rotateByQuat(toVec3(v), quat));
      let minZ = Infinity;
      let baseN: Vec3 | null = null;
      for (const f of o.faces) {
        if (f.length < 3) continue;
        const fPts = f.map((idx) => verts[idx]).filter((v): v is Vec3 => Boolean(v));
        if (fPts.length < 3) continue;
        const avgZ = fPts.reduce((acc, v) => acc + v[2], 0) / fPts.length;
        if (avgZ < minZ) {
          const n = norm3(cross3(sub3(fPts[1]!, fPts[0]!), sub3(fPts[2]!, fPts[0]!)));
          if (len3(n) > 0.5) {
            minZ = avgZ;
            baseN = n;
          }
        }
      }
      if (baseN) baseNormals.push(baseN);
    }
  }

  for (const o of scene.objects) {
    const w = o.perpendicular_witness ?? o.annotation?.witness;
    if (w?.foot) {
      const foot = rotateByQuat(toVec3(w.foot), quat);
      const rawFrom = w.from_point ?? byId.get(w.from)?.xyz;
      const fromPt = rawFrom ? rotateByQuat(toVec3(rawFrom), quat) : undefined;
      if (fromPt) {
        focusSegments.push([fromPt, foot]);
      }
      if (w.on) {
        const plObj = byId.get(w.on);
        if (plObj?.type === "plane3" && plObj.normal) {
          const n = norm3(rotateByQuat(toVec3(plObj.normal), quat));
          if (len3(n) > 0.5) focusNormals.push(n);
        }
      }
    }
    if (o.altitude_construction) {
      const a = o.altitude_construction;
      focusSegments.push([
        rotateByQuat(toVec3(a.from), quat),
        rotateByQuat(toVec3(a.foot), quat),
      ]);
    }
    if (o.angle_construction && semantics.targetAngleIds.has(o.id)) {
      const g = o.angle_construction;
      const v = rotateByQuat(toVec3(g.vertex), quat);
      const a0 = rotateByQuat(toVec3(g.arms[0].to), quat);
      const a1 = rotateByQuat(toVec3(g.arms[1].to), quat);
      const n = norm3(cross3(sub3(a0, v), sub3(a1, v)));
      if (len3(n) > 0.5) focusNormals.push(n);
    }
  }

  const targetSegments: Array<readonly [Vec3, Vec3]> = [
    ...semantics.targetDistanceSegments,
    ...semantics.targetSkewSegments,
  ];
  if (targetSegments.length === 0 && focusSegments.length > 0) {
    for (const seg of focusSegments) {
      targetSegments.push(seg);
    }
  }

  // Deduplicate nearly identical normals
  const dedupeNormals = (raw: Vec3[]): Vec3[] => {
    const out: Vec3[] = [];
    for (const n of raw) {
      if (!out.some((m) => Math.abs(dot3(m, n)) > 0.995)) {
        out.push(n);
      }
    }
    return out;
  };

  const uniqueFocusNormals = dedupeNormals(focusNormals);
  const uniqueBaseNormals = dedupeNormals(baseNormals);

  const hasPolySolid = visibleObjects.some((o) => o.type === "solid");
  const isPureBallOnly =
    !hasPolySolid
    && curvedVolumes.length > 0
    && curvedVolumes.every((cv) => cv.kind === "ball")
    && focusNormals.length === 0
    && focusSegments.length === 0;

  return {
    corePoints: pts,
    namedPoints,
    edges,
    faces,
    focusNormals: uniqueFocusNormals,
    baseNormals: uniqueBaseNormals,
    focusSegments,
    targetSegments,
    curvedVolumes,
    isPureBallOnly,
    isOxyz,
    oxyzAxes,
    nonAxisNamedPoints,
  };
}

function buildBoundedCandidateList(ctx: ViewpointGeometryContext): Array<{ az: number; el: number; dir: Vec3 }> {
  const candidates: Array<{ az: number; el: number; dir: Vec3 }> = [];
  const azList = [18, 48, 78, 108, 138, 168, 198, 228, 258, 288, 318, 348];
  const curvedNonBall = ctx.curvedVolumes.filter((cv) => cv.kind === "cone" || cv.kind === "cylinder");
  const elevations = curvedNonBall.length > 0 ? [20, 26] : [18, 26];

  for (const el of elevations) {
    for (const az of azList) {
      candidates.push({ az, el, dir: huongTuGoc(az, el) });
    }
  }

  // Add up to 8 upward axis-orthogonal candidates around primary cone/cylinder when curved non-ball solids exist
  if (curvedNonBall.length > 0 && curvedNonBall[0]!.top) {
    const cv = curvedNonBall[0]!;
    const rawAxis = norm3(sub3(cv.top!, cv.anchor));
    const u = rawAxis[2] < 0 ? ([-rawAxis[0], -rawAxis[1], -rawAxis[2]] as Vec3) : rawAxis;
    const ref: Vec3 = Math.abs(u[2]) < 0.85 ? [0, 0, 1] : [1, 0, 0];
    const e1 = norm3(cross3(ref, u));
    const e2 = norm3(cross3(u, e1));
    const tilt = cv.kind === "cone" ? 0.30 : 0.34;
    for (let k = 0; k < 8 && candidates.length < MAX_VIEWPOINT_CANDIDATES - 4; k += 1) {
      const phi = (k * 45 * Math.PI) / 180;
      const c = Math.cos(phi);
      const s = Math.sin(phi);
      const dir = norm3([
        e1[0] * c + e2[0] * s + u[0] * tilt,
        e1[1] * c + e2[1] * s + u[1] * tilt,
        e1[2] * c + e2[2] * s + u[2] * tilt,
      ]);
      const safeDir: Vec3 = dir[2] < 0.14 ? norm3([dir[0], dir[1], 0.22]) : dir;
      const az = Math.round((Math.atan2(safeDir[1], safeDir[0]) * 180) / Math.PI);
      const el = Math.round((Math.asin(Math.max(-1, Math.min(1, safeDir[2]))) * 180) / Math.PI);
      candidates.push({ az, el, dir: safeDir });
    }
  } else {
    // 4 elevated oblique candidates (32 deg) within <= 36 bound for clearer polyhedral base separation
    for (const az of [28, 118, 208, 298]) {
      if (candidates.length >= MAX_VIEWPOINT_CANDIDATES - 4) break;
      candidates.push({ az, el: 32, dir: huongTuGoc(az, 32) });
    }
  }

  // Add 4 oblique 16° views (22° for Oxyz textbook framing) within strict <= 36 bound
  const lowEl = ctx.isOxyz ? 22 : 16;
  const lowAzs = ctx.isOxyz ? [34, 124, 214, 304] : [32, 122, 212, 302];
  for (const az of lowAzs) {
    if (candidates.length >= MAX_VIEWPOINT_CANDIDATES) break;
    candidates.push({ az, el: lowEl, dir: huongTuGoc(az, lowEl) });
  }

  return candidates.slice(0, MAX_VIEWPOINT_CANDIDATES);
}

function evaluateCurvedForDirection(
  curvedVolumes: readonly CurvedVolume[],
  dir: Vec3,
  basis: OrthoBasis,
): { minProtrusion: number | null; penalty: number } {
  const nonBall = curvedVolumes.filter((cv) => cv.kind === "cone" || cv.kind === "cylinder");
  if (nonBall.length === 0) return { minProtrusion: null, penalty: 0 };

  let minProt = Infinity;
  let penalty = 0;
  for (const cv of nonBall) {
    if (!cv.top) continue;
    const ax = sub3(cv.top, cv.anchor);
    const axLen = len3(ax);
    if (!(axLen > 1e-6)) continue;
    const rawU = norm3(ax);
    const u = rawU[2] < 0 ? ([-rawU[0], -rawU[1], -rawU[2]] as Vec3) : rawU;
    const dotVal = dot3(dir, u);
    const cosAxial = Math.abs(dotVal);
    const sinAxial = Math.sqrt(Math.max(0, 1 - cosAxial * cosAxial));
    const towardBase = -dotVal;
    const prot = (axLen * sinAxial - cv.radius * cosAxial) / Math.max(cv.radius, axLen, 1e-6);
    if (prot < minProt) minProt = prot;

    if (cv.kind === "cone") {
      // Cone should show graceful side profile + clear base/section ellipses (cosAxial ~ 0.18-0.40)
      if (cosAxial > 0.40) penalty += (cosAxial - 0.40) * 9.0;
      if (cosAxial < 0.18) penalty += (0.18 - cosAxial) * 5.5;
      if (towardBase > 0.08) penalty += (towardBase - 0.08) * 6.5;
      if (prot < 0.28) penalty += (0.28 - prot) * 5.5;
    } else {
      // Cylinder needs visible barrel height AND crisp elliptical end caps (cosAxial ~ 0.22-0.38)
      if (cosAxial > 0.38) penalty += (cosAxial - 0.38) * 8.0;
      if (cosAxial < 0.19) penalty += (0.19 - cosAxial) * 5.0;
      const heightRatio = (axLen * sinAxial) / Math.max(cv.radius, 1e-6);
      if (heightRatio < 0.85) penalty += (0.85 - heightRatio) * 3.5;
    }

    // Preserve visible screen-plane oblique tilt when world axis tilts significantly off +Z
    const worldHorizFrac = Math.hypot(rawU[0], rawU[1]);
    if (worldHorizFrac >= 0.28) {
      if (dir[2] < 0.08) {
        penalty += (0.08 - dir[2]) * 8.0;
      }
      const projU = dot3(rawU, basis.right);
      const projV = -dot3(rawU, basis.up);
      const projLen = Math.hypot(projU, projV);
      const screenHorizFrac = Math.abs(projU) / Math.max(projLen, 1e-6);
      if (screenHorizFrac < 0.55 * worldHorizFrac) {
        penalty += (0.55 * worldHorizFrac - screenHorizFrac) * 10.0;
      }
    }
  }
  return {
    minProtrusion: Number.isFinite(minProt) ? minProt : null,
    penalty,
  };
}

/**
 * Deterministic, bounded 2D-projection viewpoint selector (`<= 36` candidates, 0 renders).
 * Prioritizes mathematical readability (open focus planes, unforeshortened goal/altitude
 * segments, open polyhedral bases, curved silhouette clarity) followed by balanced density.
 * Never uses sample IDs, problem titles, or infinite search.
 */
export function selectAdaptiveViewpoint(ctx: ViewpointGeometryContext): IllustrationViewpoint {
  if (ctx.isPureBallOnly || ctx.corePoints.length < 2) {
    const dir = huongTuGoc(22, 22);
    return {
      dir,
      azimuthDeg: 22,
      elevationDeg: 22,
      candidateCount: 1,
      score: 1,
      metrics: {
        dienTichBao: 1,
        khoangDinhMin: 1,
        khoangDinhCanhMin: 1,
        doSau: 1,
        matNghiengMin: 1,
        minFocusOpen: 1,
        minBaseOpen: 1,
        minSegForeshorten: 1,
        minCurvedProtrusion: null,
        aspectFit: 1,
      },
    };
  }

  const candidates = buildBoundedCandidateList(ctx);
  const idealAspect = 148 / 89; // Match isotropic usable frame inside 180x110

  const hasPoly = ctx.edges.length > 0 && ctx.corePoints.length >= 3;
  const polyQuals = hasPoly
    ? candidates.map((c) => danhGiaGocNhin(ctx.corePoints as Diem3[], ctx.edges, ctx.faces, c.dir as Diem3))
    : null;
  const maxHullArea = polyQuals ? Math.max(1e-6, ...polyQuals.map((q) => q.dienTichBao)) : 1;
  const maxDepth = polyQuals ? Math.max(1e-6, ...polyQuals.map((q) => q.doSau)) : 1;

  // Textbook oblique reference ~24° az, 22° el for gentle deterministic tie-breaker only
  const prefDir = huongTuGoc(24, 22);
  const hasCurvedNonBall = ctx.curvedVolumes.some((cv) => cv.kind === "cone" || cv.kind === "cylinder");

  let best: IllustrationViewpoint | null = null;
  for (let i = 0; i < candidates.length; i += 1) {
    const cand = candidates[i]!;
    const basis = buildOrthoBasis(cand.dir);
    const q = polyQuals ? polyQuals[i]! : {
      dienTichBao: 1,
      khoangDinhMin: 1,
      khoangDinhCanhMin: 1,
      doSau: 1,
      matNghiengMin: 1,
    };

    // Named point minimum separation (prevents label crowding)
    let minNamedSep = 1;
    if (ctx.namedPoints.length >= 2) {
      let minD = Infinity;
      let maxR = 0;
      const projNamed = ctx.namedPoints.map((p) => projectOrtho(p, basis));
      const meanU = projNamed.reduce((s, p) => s + p.u, 0) / projNamed.length;
      const meanV = projNamed.reduce((s, p) => s + p.v, 0) / projNamed.length;
      for (let a = 0; a < projNamed.length; a += 1) {
        const ra = Math.hypot(projNamed[a]!.u - meanU, projNamed[a]!.v - meanV);
        if (ra > maxR) maxR = ra;
        for (let b = a + 1; b < projNamed.length; b += 1) {
          const d3 = len3(sub3(ctx.namedPoints[a]!, ctx.namedPoints[b]!));
          if (d3 < 1e-4) continue; // Physically coincident vertices (e.g. A === H)
          const d2 = Math.hypot(projNamed[a]!.u - projNamed[b]!.u, projNamed[a]!.v - projNamed[b]!.v);
          if (d2 < minD) minD = d2;
        }
      }
      if (Number.isFinite(minD) && maxR > 1e-6) {
        minNamedSep = Math.min(1, minD / maxR / 0.36);
      }
    }

    // Focus plane / section / target plane / circle openness
    let minFocusOpen = 1;
    if (ctx.focusNormals.length > 0) {
      minFocusOpen = Math.min(...ctx.focusNormals.map((n) => Math.abs(dot3(n, basis.dir))));
    }

    // Polyhedral base openness (clear readable base polygon without flattening into a line or pancake)
    let minBaseOpen = 1;
    if (ctx.baseNormals.length > 0) {
      minBaseOpen = Math.min(...ctx.baseNormals.map((n) => Math.abs(dot3(n, basis.dir))));
    }

    // Goal / perpendicular / skew segment foreshortening guard
    let minSegForeshorten = 1;
    for (const [sa, sb] of ctx.focusSegments) {
      const len3d = len3(sub3(sb, sa));
      if (!(len3d > 1e-6)) continue;
      const pa = projectOrtho(sa, basis);
      const pb = projectOrtho(sb, basis);
      const len2d = Math.hypot(pb.u - pa.u, pb.v - pa.v);
      minSegForeshorten = Math.min(minSegForeshorten, len2d / len3d);
    }

    let minTargetSegForeshorten = 1;
    for (const [sa, sb] of ctx.targetSegments) {
      const len3d = len3(sub3(sb, sa));
      if (!(len3d > 1e-6)) continue;
      const pa = projectOrtho(sa, basis);
      const pb = projectOrtho(sb, basis);
      const len2d = Math.hypot(pb.u - pa.u, pb.v - pa.v);
      minTargetSegForeshorten = Math.min(minTargetSegForeshorten, len2d / len3d);
    }
    const effectiveSegForeshorten = ctx.targetSegments.length > 0 ? minTargetSegForeshorten : minSegForeshorten;

    // Framing aspect fit inside isotropic 180x110 (never stretches axes)
    const allProj = ctx.corePoints.map((p) => projectOrtho(p, basis));
    const spanU = Math.max(...allProj.map((p) => p.u)) - Math.min(...allProj.map((p) => p.u));
    const spanV = Math.max(...allProj.map((p) => p.v)) - Math.min(...allProj.map((p) => p.v));
    const aspect = spanV > 1e-6 ? spanU / spanV : 1;
    const aspectFit = Math.min(aspect / idealAspect, idealAspect / Math.max(aspect, 1e-6));

    // Curved geometry check
    const curvedEval = evaluateCurvedForDirection(ctx.curvedVolumes, basis.dir, basis);

    // Oxyz axis tripod clarity & non-axis separation from +Oz
    let oxyzPenalty = 0;
    let oxyzBonus = 0;
    if (ctx.isOxyz) {
      const ax2d = ctx.oxyzAxes.map((ax) => {
        const pr = projectOrtho(ax, basis);
        return [pr.u, pr.v] as const;
      });
      for (const [au, av] of ax2d) {
        const pLen = Math.hypot(au, av);
        if (pLen < 0.48) {
          oxyzPenalty += (0.48 - pLen) * 16.0;
        }
      }
      for (let a = 0; a < 3; a += 1) {
        for (let b = a + 1; b < 3; b += 1) {
          const la = Math.hypot(ax2d[a]![0], ax2d[a]![1]);
          const lb = Math.hypot(ax2d[b]![0], ax2d[b]![1]);
          if (la > 1e-6 && lb > 1e-6) {
            const cosA = Math.max(-1, Math.min(1, (ax2d[a]![0] * ax2d[b]![0] + ax2d[a]![1] * ax2d[b]![1]) / (la * lb)));
            const deg = (Math.acos(cosA) * 180) / Math.PI;
            if (deg < 28) {
              oxyzPenalty += (28 - deg) * 0.25;
            }
          }
        }
      }
      if (ctx.nonAxisNamedPoints.length > 0 && ax2d[2]) {
        const zLen = Math.hypot(ax2d[2][0], ax2d[2][1]);
        const maxSpan = Math.max(spanU, spanV, 1e-6);
        if (zLen > 1e-6) {
          const zu = ax2d[2][0] / zLen;
          const zv = ax2d[2][1] / zLen;
          let minClearance = Infinity;
          for (const pt of ctx.nonAxisNamedPoints) {
            const pr = projectOrtho(pt, basis);
            const perp = Math.abs(pr.u * zv - pr.v * zu) / maxSpan;
            if (perp < minClearance) minClearance = perp;
          }
          if (minClearance < 0.12) {
            oxyzPenalty += (0.12 - minClearance) * 12.0;
          }
        }
      }
      if (basis.dir[0] > 0.25 && basis.dir[1] > 0.25 && basis.dir[2] > 0.20) {
        oxyzBonus += 1.45;
      }
    }

    // Guards against flat/edge-on math features & downward viewpoints
    const downwardPenalty = basis.dir[2] < 0.12 ? (0.12 - basis.dir[2]) * 14.0 : 0;
    const flatFacePenalty = hasPoly && q.matNghiengMin < 0.21 ? (0.21 - q.matNghiengMin) * 15.0 : 0;
    const focusEdgeOnPenalty = minFocusOpen < 0.30 ? (0.30 - minFocusOpen) * 13.0 : 0;
    const foreshortenPenalty = effectiveSegForeshorten < 0.52 ? (0.52 - effectiveSegForeshorten) * 14.0 : 0;
    const flatBasePenalty =
      ctx.baseNormals.length > 0 && minBaseOpen < 0.22
        ? (0.22 - minBaseOpen) * 11
        : ctx.baseNormals.length > 0 && minBaseOpen > 0.68
          ? (minBaseOpen - 0.68) * 3.5
          : 0;

    // Prioritize balanced mathematical structure, target readability, then natural framing density
    const areaScore = (q.dienTichBao / maxHullArea) * 2.15;
    const depthScore = (q.doSau / maxDepth) * 0.9;
    const vertSepScore = Math.min(0.45, q.khoangDinhMin) * 2.4;
    const vertEdgeScore = Math.min(0.32, q.khoangDinhCanhMin) * 2.8;
    const faceClarityScore = hasPoly ? Math.min(0.45, q.matNghiengMin) * 2.1 : 0;
    const focusOpenCap = hasCurvedNonBall ? 0.42 : ctx.targetSegments.length > 0 ? 0.60 : 0.85;
    const focusOpenScore = Math.min(focusOpenCap, minFocusOpen) * 2.35;
    const baseOpenScore = ctx.baseNormals.length > 0 ? Math.min(0.52, minBaseOpen) * 1.45 : 0.7;
    const aspectScore = aspectFit * 1.15;
    const namedSepScore = minNamedSep * 1.25;
    const segReadabilityScore = Math.min(0.88, effectiveSegForeshorten) * (ctx.targetSegments.length > 0 ? 2.4 : 0.65);
    const textbookTieBreaker = 0.28 * Math.max(0, dot3(basis.dir, norm3(prefDir)));

    const totalScore =
      areaScore
      + depthScore
      + vertSepScore
      + vertEdgeScore
      + faceClarityScore
      + focusOpenScore
      + baseOpenScore
      + aspectScore
      + namedSepScore
      + segReadabilityScore
      + textbookTieBreaker
      + oxyzBonus
      - downwardPenalty
      - flatFacePenalty
      - focusEdgeOnPenalty
      - foreshortenPenalty
      - flatBasePenalty
      - oxyzPenalty
      - curvedEval.penalty;

    if (!best || totalScore > best.score) {
      best = {
        dir: basis.dir,
        azimuthDeg: cand.az,
        elevationDeg: cand.el,
        candidateCount: candidates.length,
        score: totalScore,
        metrics: {
          dienTichBao: q.dienTichBao,
          khoangDinhMin: q.khoangDinhMin,
          khoangDinhCanhMin: q.khoangDinhCanhMin,
          doSau: q.doSau,
          matNghiengMin: q.matNghiengMin,
          minFocusOpen,
          minBaseOpen,
          minSegForeshorten: effectiveSegForeshorten,
          minCurvedProtrusion: curvedEval.minProtrusion,
          aspectFit,
        },
      };
    }
  }

  return best!;
}

/** Exact helper for computing curved extent points in world frame when radius_sq is present without vertices. */
export function exactRadiusFromObject(o: Pick<SceneObject, "radius_sq" | "rim_point" | "anchor">, quat: Quat4): number {
  if (o.radius_sq !== undefined && o.radius_sq !== null) {
    const r = Math.sqrt(Math.max(0, toNumber(o.radius_sq)));
    if (r > 1e-6) return r;
  }
  if (o.rim_point && o.anchor) {
    return len3(sub3(rotateByQuat(toVec3(o.rim_point), quat), rotateByQuat(toVec3(o.anchor), quat)));
  }
  return 0;
}
