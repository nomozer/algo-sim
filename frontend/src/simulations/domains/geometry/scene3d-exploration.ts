/**
 * Pure DAG-driven direct manipulation capability analyzer, immutable exact-rational
 * evaluator, incremental subgraph updater, and single-drag undo/redo stack for Scene3D.
 *
 * Boundary rules:
 * - Zero Three.js or React imports.
 * - Zero hardcoded sample IDs, vertex names, or per-problem branches.
 * - Zero mutations to the authoritative original Scene3D object.
 * - Emits only canonical integer/fraction strings compatible with `toNumber()`.
 */

import {
  explorationOriginSceneOf,
  hopLeScene3D,
  registerExplorationOriginScene,
  toNumber,
  toVec3,
  type Exact,
  type ExactVec3,
  type Scene3D,
  type SceneObject,
  type Vec3,
} from "./scene3d-model";
import {
  fAdd,
  fDiv,
  fIsZero,
  fMul,
  fSub,
  inspectAxialCurvedOrthogonalityRaw,
  metricDot,
  normFrac,
  vAdd as fvAdd,
  vCross as fvCross,
  vIsZero,
  vParallel,
  vScaleFrac,
  vSub as fvSub,
  type Frac,
  type FracVec3,
} from "./scene3d-validate";
import { isSubEntity } from "./scene3d-subentities";
import type { CapabilityClassification, DirectManipulationCapability } from "./pick-target";

export type ExplorationOverrides = Record<string, number | Vec3>;

export interface ExplorationHistoryState {
  past: ExplorationOverrides[];
  present: ExplorationOverrides;
  future: ExplorationOverrides[];
  isModified: boolean;
}

export interface ExplorationEvalResult {
  ok: boolean;
  scene?: Scene3D;
  dirtyIds?: Set<string>;
  reason?: string;
}

const EPS = 1e-6;
const COPLANAR_EPS = 1e-3;
const ORTHO_COS_EPS = 2e-3;
const MAX_EXACT_BIG = 1_000_000_000n;
const STRICT_RATIONAL_RE = /^\s*(-?\d+)(?:\/(\d+))?\s*$/;

function tryParseStrictFrac(s: Exact | undefined | null): Frac | null {
  if (typeof s !== "string") return null;
  const m = STRICT_RATIONAL_RE.exec(s);
  if (!m) return null;
  const den = m[2] === undefined ? 1n : BigInt(m[2]);
  if (den === 0n) return null;
  return normFrac(BigInt(m[1]), den);
}

function safeFracVec3(v: ExactVec3 | undefined | null): FracVec3 | null {
  if (!v || v.length !== 3) return null;
  const f0 = tryParseStrictFrac(v[0]);
  const f1 = tryParseStrictFrac(v[1]);
  const f2 = tryParseStrictFrac(v[2]);
  return f0 && f1 && f2 ? [f0, f1, f2] : null;
}

function fracToNumber(f: Frac): number {
  return Number(f[0]) / Number(f[1]);
}

function fracVecToFloat(v: FracVec3): Vec3 {
  return [fracToNumber(v[0]), fracToNumber(v[1]), fracToNumber(v[2])];
}

function fracToExact(f: Frac): Exact {
  const r = normFrac(f[0], f[1]);
  if (r[0] === 0n) return "0";
  const absN = r[0] < 0n ? -r[0] : r[0];
  if (absN <= MAX_EXACT_BIG && r[1] <= MAX_EXACT_BIG) {
    return r[1] === 1n ? r[0].toString() : `${r[0].toString()}/${r[1].toString()}`;
  }
  return numToExact(Number(r[0]) / Number(r[1]), 10000);
}

function fracVecToExact(v: FracVec3): ExactVec3 {
  return [fracToExact(v[0]), fracToExact(v[1]), fracToExact(v[2])];
}

function plainDotFrac(a: FracVec3, b: FracVec3): Frac {
  return fAdd(fAdd(fMul(a[0], b[0]), fMul(a[1], b[1])), fMul(a[2], b[2]));
}

function covectorFromTangent(d: FracVec3, chartMetric?: Exact[][]): FracVec3 {
  if (!chartMetric || chartMetric.length !== 3) return d;
  const out: Frac[] = [];
  for (let i = 0; i < 3; i += 1) {
    let acc: Frac = [0n, 1n];
    for (let j = 0; j < 3; j += 1) {
      const gij = tryParseStrictFrac(chartMetric[i]?.[j] ?? "0") ?? [0n, 1n];
      acc = fAdd(acc, fMul(gij, d[j]));
    }
    out.push(acc);
  }
  return [out[0]!, out[1]!, out[2]!];
}

/** Tangent direction perpendicular (in the chart metric G) to a plane with covector normal n: d ∝ G⁻¹·n, taken as
 *  adj(G)·n so it stays rational (det G > 0 only rescales). Mirrors backend `metric.normal_vector`. */
function tangentFromCovector(n: FracVec3, chartMetric?: Exact[][]): FracVec3 {
  if (!chartMetric || chartMetric.length !== 3) return n;
  const g = (i: number, j: number): Frac => tryParseStrictFrac(chartMetric[i]?.[j] ?? "0") ?? [0n, 1n];
  const cof = (i: number, j: number): Frac => {
    const r = [0, 1, 2].filter((x) => x !== i);
    const c = [0, 1, 2].filter((x) => x !== j);
    const m = fSub(fMul(g(r[0]!, c[0]!), g(r[1]!, c[1]!)), fMul(g(r[0]!, c[1]!), g(r[1]!, c[0]!)));
    return (i + j) % 2 === 0 ? m : fMul([-1n, 1n], m);
  };
  // adj(G)[i][j] = cof(j, i); G symmetric ⇒ cof(j, i) = cof(i, j).
  const row = (i: number): Frac => fAdd(fAdd(fMul(cof(0, i), n[0]), fMul(cof(1, i), n[1])), fMul(cof(2, i), n[2]));
  return [row(0), row(1), row(2)];
}

function findRationalPlaneBasis(nVec: FracVec3): [FracVec3, FracVec3] | null {
  if (vIsZero(nVec)) return null;
  const axes: FracVec3[] = [
    [[1n, 1n], [0n, 1n], [0n, 1n]],
    [[0n, 1n], [1n, 1n], [0n, 1n]],
    [[0n, 1n], [0n, 1n], [1n, 1n]],
  ];
  for (const ax of axes) {
    const t1 = fvCross(ax, nVec);
    if (!vIsZero(t1)) {
      const t2 = fvCross(nVec, t1);
      if (!vIsZero(t2)) return [t1, t2];
    }
  }
  return null;
}

function projectPointOntoPlaneFrac(
  pt: FracVec3,
  p0: FracVec3,
  nVec: FracVec3,
  chartMetric?: Exact[][],
): FracVec3 | null {
  const basis = findRationalPlaneBasis(nVec);
  if (!basis) return null;
  const [u1, u2] = basis;
  const g11 = metricDot(u1, u1, chartMetric);
  const g12 = metricDot(u1, u2, chartMetric);
  const g22 = metricDot(u2, u2, chartMetric);
  const det = fSub(fMul(g11, g22), fMul(g12, g12));
  if (det[0] <= 0n) return null;
  const w = fvSub(pt, p0);
  const b1 = metricDot(w, u1, chartMetric);
  const b2 = metricDot(w, u2, chartMetric);
  const alpha = fDiv(fSub(fMul(b1, g22), fMul(b2, g12)), det);
  const beta = fDiv(fSub(fMul(g11, b2), fMul(g12, b1)), det);
  return fvAdd(p0, fvAdd(vScaleFrac(alpha, u1), vScaleFrac(beta, u2)));
}

function projectPointOntoLineFrac(
  pt: FracVec3,
  lPt: FracVec3,
  lDir: FracVec3,
  chartMetric?: Exact[][],
): FracVec3 | null {
  const denom = metricDot(lDir, lDir, chartMetric);
  if (denom[0] <= 0n) return null;
  const t = fDiv(metricDot(fvSub(pt, lPt), lDir, chartMetric), denom);
  return fvAdd(lPt, vScaleFrac(t, lDir));
}

function linePlaneIntersectFrac(
  lPt: FracVec3,
  lDir: FracVec3,
  pPt: FracVec3,
  pNorm: FracVec3,
): FracVec3 | null {
  const denom = plainDotFrac(lDir, pNorm);
  if (fIsZero(denom)) return null;
  const t = fDiv(plainDotFrac(fvSub(pPt, lPt), pNorm), denom);
  return fvAdd(lPt, vScaleFrac(t, lDir));
}

function safeLinearSpec(
  o: SceneObject | undefined,
  byId: ReadonlyMap<string, SceneObject>,
): { originF: Vec3; dirF: Vec3; originEx: FracVec3 | null; dirEx: FracVec3 | null } | null {
  if (!o) return null;
  if (o.point && o.direction) {
    const pF = safeVec3(o.point);
    const dF = safeVec3(o.direction);
    if (!pF || !dF || vLen(dF) <= 1e-7) return null;
    return {
      originF: pF,
      dirF: dF,
      originEx: safeFracVec3(o.point),
      dirEx: safeFracVec3(o.direction),
    };
  }
  const pa = o.point_a ?? o.endpoints?.[0];
  const pb = o.point_b ?? o.endpoints?.[1];
  if (pa && pb) {
    const aF = safeVec3(pa);
    const bF = safeVec3(pb);
    if (aF && bF) {
      const dF = vSub(bF, aF);
      if (vLen(dF) > 1e-7) {
        const aEx = safeFracVec3(pa);
        const bEx = safeFracVec3(pb);
        return {
          originF: aF,
          dirF: dF,
          originEx: aEx,
          dirEx: aEx && bEx ? fvSub(bEx, aEx) : null,
        };
      }
    }
  }
  const epIds = (o.endpoint_ids && o.endpoint_ids.length >= 2 ? o.endpoint_ids : o.depends ?? [])
    .filter((d) => byId.get(d)?.type === "point3");
  if (epIds.length >= 2) {
    const pt0 = byId.get(epIds[0]!);
    const pt1 = byId.get(epIds[1]!);
    const aF = safeVec3(pt0?.xyz);
    const bF = safeVec3(pt1?.xyz);
    if (aF && bF) {
      const dF = vSub(bF, aF);
      if (vLen(dF) > 1e-7) {
        const aEx = safeFracVec3(pt0?.xyz);
        const bEx = safeFracVec3(pt1?.xyz);
        return {
          originF: aF,
          dirF: dF,
          originEx: aEx,
          dirEx: aEx && bEx ? fvSub(bEx, aEx) : null,
        };
      }
    }
  }
  return null;
}

function sanitizeVariantPointLabel(origLabel: string | undefined, notation: string | undefined): string | undefined {
  const sym = notation?.trim();
  if (sym) return sym;
  if (!origLabel) return undefined;
  if (/trung\s*điểm/iu.test(origLabel)) {
    return "Điểm trên cạnh";
  }
  return origLabel;
}

function neutralSectionPolygonLabel(vertexCount: number): string {
  switch (vertexCount) {
    case 3:
      return "Thiết diện tam giác";
    case 4:
      return "Thiết diện tứ giác";
    case 5:
      return "Thiết diện ngũ giác";
    case 6:
      return "Thiết diện lục giác";
    default:
      return "Thiết diện đa giác";
  }
}

function gcdInt(a: number, b: number): number {
  let x = Math.abs(Math.trunc(a));
  let y = Math.abs(Math.trunc(b));
  while (y !== 0) {
    const t = x % y;
    x = y;
    y = t;
  }
  return x || 1;
}

/** Converts a finite float into a canonical exact rational string (`p` or `p/q`). */
export function numToExact(x: number, maxDenom = 1000): Exact {
  if (!Number.isFinite(x)) {
    throw new Error(`Non-finite exploration scalar: ${String(x)}`);
  }
  if (Math.abs(x) < 1e-9) return "0";
  const denom = Math.max(1, Math.trunc(maxDenom));
  const scaled = Math.round(x * denom);
  if (scaled === 0) return "0";
  const g = gcdInt(scaled, denom);
  const p = scaled / g;
  const q = denom / g;
  return q === 1 ? String(p) : `${p}/${q}`;
}

export function vec3ToExact(v: readonly [number, number, number], maxDenom = 1000): ExactVec3 {
  return [numToExact(v[0], maxDenom), numToExact(v[1], maxDenom), numToExact(v[2], maxDenom)];
}

function vAdd(a: Vec3, b: Vec3): Vec3 {
  return [a[0] + b[0], a[1] + b[1], a[2] + b[2]];
}

function vSub(a: Vec3, b: Vec3): Vec3 {
  return [a[0] - b[0], a[1] - b[1], a[2] - b[2]];
}

function vScale(a: Vec3, s: number): Vec3 {
  return [a[0] * s, a[1] * s, a[2] * s];
}

function vDot(a: Vec3, b: Vec3): number {
  return a[0] * b[0] + a[1] * b[1] + a[2] * b[2];
}

function vCross(a: Vec3, b: Vec3): Vec3 {
  return [
    a[1] * b[2] - a[2] * b[1],
    a[2] * b[0] - a[0] * b[2],
    a[0] * b[1] - a[1] * b[0],
  ];
}

function vLen(a: Vec3): number {
  return Math.hypot(a[0], a[1], a[2]);
}

function vNorm(a: Vec3): Vec3 | null {
  const len = vLen(a);
  if (!(len > 1e-9) || !Number.isFinite(len)) return null;
  return [a[0] / len, a[1] / len, a[2] / len];
}

function vDist(a: Vec3, b: Vec3): number {
  return Math.hypot(a[0] - b[0], a[1] - b[1], a[2] - b[2]);
}

function orthonormalBasis(normalUnit: Vec3): [Vec3, Vec3] {
  const helper: Vec3 = Math.abs(normalUnit[2]) < 0.9 ? [0, 0, 1] : [1, 0, 0];
  const u = vNorm(vCross(helper, normalUnit)) ?? [1, 0, 0];
  const v = vNorm(vCross(normalUnit, u)) ?? [0, 1, 0];
  return [u, v];
}

function hasOpToken(obj: SceneObject, token: string): boolean {
  const raw = obj.producer ?? "";
  if (raw.length > 0 && raw.split(".").includes(token)) return true;
  const lineage = obj.construction_lineage as { mode?: string; producer?: string } | undefined;
  const lp = lineage?.producer ?? "";
  return lp.length > 0 && lp.split(".").includes(token);
}

function safeVec3(v: ExactVec3 | undefined | null): Vec3 | null {
  if (!v) return null;
  try {
    const out = toVec3(v);
    return Number.isFinite(out[0]) && Number.isFinite(out[1]) && Number.isFinite(out[2]) ? out : null;
  } catch {
    return null;
  }
}

function safeNum(v: Exact | undefined | null): number | null {
  if (v === undefined || v === null) return null;
  try {
    const n = toNumber(v);
    return Number.isFinite(n) ? n : null;
  } catch {
    return null;
  }
}

function buildDownstreamAdjacency(scene: Scene3D): Map<string, string[]> {
  const adj = new Map<string, string[]>();
  for (const obj of scene.objects) {
    for (const dep of [...(obj.depends ?? []), ...(obj.endpoint_ids ?? [])]) {
      if (!adj.has(dep)) adj.set(dep, []);
      const list = adj.get(dep)!;
      if (!list.includes(obj.id)) list.push(obj.id);
    }
  }
  return adj;
}

function collectDownstreamSet(startId: string, adj: ReadonlyMap<string, string[]>): Set<string> {
  const out = new Set<string>();
  const q = [startId];
  while (q.length > 0) {
    const cur = q.shift()!;
    for (const nxt of adj.get(cur) ?? []) {
      if (!out.has(nxt)) {
        out.add(nxt);
        q.push(nxt);
      }
    }
  }
  return out;
}

function projectPointToPlane(p: Vec3, planePt: Vec3, planeNormUnit: Vec3): Vec3 {
  const d = vDot(vSub(p, planePt), planeNormUnit);
  return vSub(p, vScale(planeNormUnit, d));
}

function projectPointToLine(p: Vec3, linePt: Vec3, lineDirUnit: Vec3): Vec3 {
  const t = vDot(vSub(p, linePt), lineDirUnit);
  return vAdd(linePt, vScale(lineDirUnit, t));
}

function linePlaneIntersect(linePt: Vec3, lineDir: Vec3, planePt: Vec3, planeNorm: Vec3): Vec3 | null {
  const denom = vDot(lineDir, planeNorm);
  if (!Number.isFinite(denom) || Math.abs(denom) <= 1e-7) return null;
  const t = vDot(vSub(planePt, linePt), planeNorm) / denom;
  if (!Number.isFinite(t)) return null;
  return vAdd(linePt, vScale(lineDir, t));
}

function isPolygonDiagonalPair(idA: string, idB: string, scene: Scene3D): boolean {
  if (!idA || !idB || idA === idB) return false;
  const rings: string[][] = [];
  for (const o of scene.objects) {
    if (o.type === "polygon3") {
      const rawPolyIds = o.vertex_ids && o.vertex_ids.length >= 4
        ? o.vertex_ids
        : (o.depends ?? []).filter((d) => scene.objects.some((x) => x.id === d && x.type === "point3"));
      if (rawPolyIds.length >= 4) rings.push(rawPolyIds);
    } else if (o.type === "solid" && o.vertex_ids && o.faces) {
      for (const f of o.faces) {
        if (f.length >= 4) {
          const ring = f.map((idx) => o.vertex_ids![idx]).filter((id): id is string => Boolean(id));
          if (ring.length >= 4) rings.push(ring);
        }
      }
    }
  }
  for (const ring of rings) {
    const ia = ring.indexOf(idA);
    const ib = ring.indexOf(idB);
    if (ia >= 0 && ib >= 0) {
      const n = ring.length;
      if ((ia + 1) % n !== ib && (ib + 1) % n !== ia) {
        return true;
      }
    }
  }
  return false;
}

function isCurvedDiameterPair(
  idA: string,
  idB: string,
  scene: Scene3D,
  byId: ReadonlyMap<string, SceneObject>,
): boolean {
  const pA = safeVec3(byId.get(idA)?.xyz);
  const pB = safeVec3(byId.get(idB)?.xyz);
  if (!pA || !pB) return false;
  const seg = vSub(pB, pA);
  const diam = vLen(seg);
  const segDir = vNorm(seg);
  if (!segDir || !(diam > 1e-4)) return false;
  const mid = vScale(vAdd(pA, pB), 0.5);
  const halfR = diam * 0.5;
  const tol = Math.max(1e-3, halfR * 1e-3);

  // Exclude axial segment (center, top) of a cone/cylinder so axial slider midpoints remain editable
  for (const o of scene.objects) {
    if (o.type !== "curved_solid" || (o.curved_kind !== "cone" && o.curved_kind !== "cylinder")) continue;
    const anch = safeVec3(o.anchor);
    const top = safeVec3(o.apex_or_top);
    if (anch && top) {
      const axMatches =
        (vDist(pA, anch) <= tol && vDist(pB, top) <= tol)
        || (vDist(pA, top) <= tol && vDist(pB, anch) <= tol);
      if (axMatches) return false;
    }
  }

  for (const o of scene.objects) {
    if (o.type === "circle3") {
      const c = safeVec3(o.center);
      const n = safeVec3(o.normal);
      const nUnit = n ? vNorm(n) : null;
      const rSq = safeNum(o.radius_sq);
      if (c && nUnit && rSq !== null && rSq > 1e-6) {
        const r = Math.sqrt(rSq);
        if (vDist(mid, c) <= tol && Math.abs(halfR - r) <= tol && Math.abs(vDot(segDir, nUnit)) <= 1e-3) {
          return true;
        }
      }
    } else if (o.type === "curved_solid" && o.curved_kind === "ball") {
      const c = safeVec3(o.anchor);
      const rSq = safeNum(o.radius_sq);
      if (c && rSq !== null && rSq > 1e-6) {
        const r = Math.sqrt(rSq);
        if (vDist(mid, c) <= tol && Math.abs(halfR - r) <= tol) {
          return true;
        }
      }
    }
  }
  return false;
}

interface PyramidBaseDescriptor {
  kind: "pyramid";
  solidId: string;
  apexId: string;
  baseIds: string[];
  anchorId: string | null;
  anchorPt: Vec3;
  isCentroidAnchored: boolean;
  foot: Vec3;
  axisUnit: Vec3;
  height0: number;
  baseShape: "square" | "rectangle" | "right_triangle" | "general";
}

interface PrismSolidDescriptor {
  kind: "cube" | "prism";
  solidId: string;
  baseIds: string[];
  topIds: string[];
  anchorId: string;
  anchorPt: Vec3;
  hUnit: Vec3;
  height0: number;
  baseShape: "square" | "rectangle" | "right_triangle" | "general";
}

type SolidDescriptor = PyramidBaseDescriptor | PrismSolidDescriptor;

interface CurvedSolidDescriptor {
  id: string;
  kind: "ball" | "cone" | "cylinder";
  supported: boolean;
  unsupportedReason?: string;
  centerId: string | null;
  centerPt: Vec3;
  topId: string | null;
  topPt: Vec3 | null;
  axisUnit: Vec3 | null;
  height0: number;
  radius0: number;
  rimMemberIds: string[];
  secantPlaneIds: string[];
  tangentPlaneIds: string[];
  tangentFreePointIds: string[];
}

interface SpherePlaneTranslationInfo {
  planeId: string;
  ballId: string;
  center: Vec3;
  radius: number;
  freeCirclePointIds: string[];
  anchor: Vec3;
  axisUnit: Vec3;
  offset0: number;
  isEquationPlane: boolean;
}

function polyNormal(pts: Vec3[]): Vec3 | null {
  if (pts.length < 3) return null;
  const p0 = pts[0]!;
  for (let a = 1; a < pts.length - 1; a += 1) {
    for (let b = a + 1; b < pts.length; b += 1) {
      const n = vNorm(vCross(vSub(pts[a]!, p0), vSub(pts[b]!, p0)));
      if (n) {
        const coplanar = pts.every((pt) => Math.abs(vDot(vSub(pt, p0), n)) <= COPLANAR_EPS);
        if (coplanar) return n;
      }
    }
  }
  return null;
}

function classifyPolygonAnglesAndLengths(
  pts: Vec3[],
): {
  isSquare: boolean;
  isRectangle: boolean;
  rightCornerIndices: number[];
  edgeLengths: number[];
} {
  const m = pts.length;
  const edgeVecs: Vec3[] = [];
  const edgeUnits: Vec3[] = [];
  const edgeLengths: number[] = [];
  for (let i = 0; i < m; i += 1) {
    const v = vSub(pts[(i + 1) % m]!, pts[i]!);
    const l = vLen(v);
    const u = vNorm(v);
    if (!u || !(l > 1e-4)) {
      return { isSquare: false, isRectangle: false, rightCornerIndices: [], edgeLengths: [] };
    }
    edgeVecs.push(v);
    edgeUnits.push(u);
    edgeLengths.push(l);
  }
  const rightCornerIndices: number[] = [];
  for (let i = 0; i < m; i += 1) {
    const prevUnit = edgeUnits[(i + m - 1) % m]!;
    const nextUnit = edgeUnits[i]!;
    if (Math.abs(vDot(prevUnit, nextUnit)) <= ORTHO_COS_EPS) {
      rightCornerIndices.push(i);
    }
  }
  if (m === 4 && rightCornerIndices.length === 4) {
    const maxL = Math.max(...edgeLengths);
    const tol = Math.max(1e-3, 2e-3 * maxL);
    const oppEqual =
      Math.abs(edgeLengths[0]! - edgeLengths[2]!) <= tol
      && Math.abs(edgeLengths[1]! - edgeLengths[3]!) <= tol;
    if (oppEqual) {
      const allEqual = Math.abs(edgeLengths[0]! - edgeLengths[1]!) <= tol;
      return { isSquare: allEqual, isRectangle: !allEqual, rightCornerIndices, edgeLengths };
    }
  }
  return { isSquare: false, isRectangle: false, rightCornerIndices, edgeLengths };
}

function detectSolidDescriptor(
  solid: SceneObject,
  scene: Scene3D,
  byId: ReadonlyMap<string, SceneObject>,
): {
  descriptor: SolidDescriptor | null;
  caps: Map<string, DirectManipulationCapability>;
} {
  const caps = new Map<string, DirectManipulationCapability>();
  if (solid.type !== "solid") return { descriptor: null, caps };
  const rawVids = solid.vertex_ids ?? solid.depends ?? [];
  const uniqueIds = rawVids.filter((id, idx) => rawVids.indexOf(id) === idx);
  if (uniqueIds.length < 4) return { descriptor: null, caps };

  const resolved: { id: string; o: SceneObject; p: Vec3 }[] = [];
  for (const id of uniqueIds) {
    const o = byId.get(id);
    const p = o?.type === "point3" ? safeVec3(o.xyz) : null;
    if (!o || !p) return { descriptor: null, caps };
    resolved.push({ id, o, p });
  }
  const indexById = new Map(resolved.map((r, i) => [r.id, i]));
  const hasAllFreeVerts = resolved.every((r) => r.o.origin === "free");

  // 1) Try Right Prism / Cube / Cuboid (even vertex count n = 2*m, m >= 3)
  if (hasAllFreeVerts && resolved.length >= 6 && resolved.length % 2 === 0 && (solid.faces?.length ?? 0) >= 5) {
    const m = resolved.length / 2;
    const candidateFaces = (solid.faces ?? []).filter((f) => f.length === m);
    for (let i = 0; i < candidateFaces.length; i += 1) {
      const f1 = candidateFaces[i]!;
      const f1Set = new Set(f1);
      for (let j = i + 1; j < candidateFaces.length; j += 1) {
        const f2 = candidateFaces[j]!;
        if (f2.some((idx) => f1Set.has(idx))) continue;
        const pts1 = f1.map((idx) => resolved[idx]!.p);
        const pts2 = f2.map((idx) => resolved[idx]!.p);
        const n1 = polyNormal(pts1);
        const n2 = polyNormal(pts2);
        if (!n1 || !n2 || Math.abs(vDot(n1, n2)) < 1 - ORTHO_COS_EPS) continue;

        // Match vertices between f1 and f2 by lateral edges in solid.faces or nearest orthogonal projection
        const matchedF2Indices: number[] = [];
        const used2 = new Set<number>();
        let validMatch = true;
        let expectedShift: Vec3 | null = null;
        for (const idx1 of f1) {
          const p1 = resolved[idx1]!.p;
          let bestIdx2 = -1;
          let bestErr = Infinity;
          for (const idx2 of f2) {
            if (used2.has(idx2)) continue;
            const p2 = resolved[idx2]!.p;
            const dVec = vSub(p2, p1);
            const hLen = vLen(dVec);
            const dUnit = vNorm(dVec);
            if (!dUnit || Math.abs(Math.abs(vDot(dUnit, n1)) - 1) > ORTHO_COS_EPS) continue;
            if (!expectedShift) {
              bestIdx2 = idx2;
              bestErr = 0;
              break;
            }
            const err = vDist(dVec, expectedShift);
            if (err < bestErr) {
              bestErr = err;
              bestIdx2 = idx2;
            }
            if (hLen <= COPLANAR_EPS) validMatch = false;
          }
          if (bestIdx2 < 0 || (expectedShift && bestErr > COPLANAR_EPS * 2)) {
            validMatch = false;
            break;
          }
          if (!expectedShift) expectedShift = vSub(resolved[bestIdx2]!.p, p1);
          used2.add(bestIdx2);
          matchedF2Indices.push(bestIdx2);
        }
        if (!validMatch || !expectedShift) continue;
        const height0 = vLen(expectedShift);
        if (!(height0 > COPLANAR_EPS)) continue;

        // Pick base face B (contains origin or lower average z)
        const f1HasOrigin = f1.some((idx) => vLen(resolved[idx]!.p) <= 1e-4);
        const f2HasOrigin = matchedF2Indices.some((idx) => vLen(resolved[idx]!.p) <= 1e-4);
        const avgZ1 = pts1.reduce((s, p) => s + p[2], 0) / m;
        const avgZ2 = pts2.reduce((s, p) => s + p[2], 0) / m;
        const f1IsBase = f1HasOrigin ? true : f2HasOrigin ? false : avgZ1 <= avgZ2;
        const baseIndices = f1IsBase ? f1 : matchedF2Indices;
        const topIndices = f1IsBase ? matchedF2Indices : f1;
        const baseItems = baseIndices.map((idx) => resolved[idx]!);
        const topItems = topIndices.map((idx) => resolved[idx]!);
        const hUnit = vNorm(vSub(topItems[0]!.p, baseItems[0]!.p));
        if (!hUnit) continue;

        const baseIds = baseItems.map((x) => x.id);
        const topIds = topItems.map((x) => x.id);
        const origIdx = baseItems.findIndex((x) => vLen(x.p) <= 1e-4);
        const anchorIdx = origIdx >= 0 ? origIdx : 0;
        const anchorItem = baseItems[anchorIdx]!;
        const anchorPt = anchorItem.p;

        const polyClass = classifyPolygonAnglesAndLengths(baseItems.map((x) => x.p));
        const isCube =
          polyClass.isSquare
          && polyClass.edgeLengths.length === 4
          && Math.abs(height0 - polyClass.edgeLengths[0]!) <= Math.max(1e-3, 2e-3 * height0);

        caps.set(anchorItem.id, {
          mode: "selection_only",
          classification: "FIXED_BY_DEFINITION",
          reason: "solid_origin_anchor",
        });

        if (isCube) {
          const allIds = [...baseIds, ...topIds];
          for (const item of [...baseItems, ...topItems]) {
            if (item.id === anchorItem.id) continue;
            const vec = vSub(item.p, anchorPt);
            const init = vLen(vec);
            const dir = vNorm(vec);
            if (!dir) continue;
            caps.set(item.id, {
              mode: "scale_solid_dimension",
              classification: "CONSTRAINED_EDITABLE",
              scaleKind: "uniform_cube",
              anchor: anchorPt,
              axisUnit: dir,
              minVal: Math.max(0.5, init * 0.4),
              maxVal: init * 2.2,
              initialValue: init,
              memberIds: allIds,
            });
          }
          return {
            descriptor: {
              kind: "cube",
              solidId: solid.id,
              baseIds,
              topIds,
              anchorId: anchorItem.id,
              anchorPt,
              hUnit,
              height0,
              baseShape: "square",
            },
            caps,
          };
        }

        // Right prism / cuboid: top vertices change height H
        for (let k = 0; k < m; k += 1) {
          const bItem = baseItems[k]!;
          const tItem = topItems[k]!;
          caps.set(tItem.id, {
            mode: "slide_prism_height",
            classification: "CONSTRAINED_EDITABLE",
            anchor: bItem.p,
            axisUnit: hUnit,
            minVal: Math.max(0.4, height0 * 0.35),
            maxVal: height0 * 2.2,
            initialValue: height0,
            topMemberIds: topIds,
          });
        }

        const baseShape: PrismSolidDescriptor["baseShape"] = polyClass.isSquare
          ? "square"
          : polyClass.isRectangle
            ? "rectangle"
            : polyClass.rightCornerIndices.length > 0
              ? "right_triangle"
              : "general";

        if (m === 4 && (polyClass.isSquare || polyClass.isRectangle)) {
          const iNext = (anchorIdx + 1) % 4;
          const iOpp = (anchorIdx + 2) % 4;
          const iPrev = (anchorIdx + 3) % 4;
          const bNext = baseItems[iNext]!;
          const bOpp = baseItems[iOpp]!;
          const bPrev = baseItems[iPrev]!;
          const uVec = vSub(bNext.p, anchorPt);
          const wVec = vSub(bPrev.p, anchorPt);
          const dVec = vSub(bOpp.p, anchorPt);
          const uDir = vNorm(uVec);
          const wDir = vNorm(wVec);
          const dDir = vNorm(dVec);
          if (uDir) {
            const init = vLen(uVec);
            caps.set(bNext.id, {
              mode: "scale_solid_dimension",
              classification: "CONSTRAINED_EDITABLE",
              scaleKind: "prism_base",
              anchor: anchorPt,
              axisUnit: uDir,
              minVal: Math.max(0.4, init * 0.35),
              maxVal: init * 2.2,
              initialValue: init,
              memberIds: [bNext.id, bOpp.id, topItems[iNext]!.id, topItems[iOpp]!.id],
            });
          }
          if (wDir) {
            const init = vLen(wVec);
            caps.set(bPrev.id, {
              mode: "scale_solid_dimension",
              classification: "CONSTRAINED_EDITABLE",
              scaleKind: "prism_base",
              anchor: anchorPt,
              axisUnit: wDir,
              minVal: Math.max(0.4, init * 0.35),
              maxVal: init * 2.2,
              initialValue: init,
              memberIds: [bPrev.id, bOpp.id, topItems[iPrev]!.id, topItems[iOpp]!.id],
            });
          }
          if (dDir) {
            const init = vLen(dVec);
            caps.set(bOpp.id, {
              mode: "scale_solid_dimension",
              classification: "CONSTRAINED_EDITABLE",
              scaleKind: "uniform_base",
              anchor: anchorPt,
              axisUnit: dDir,
              minVal: Math.max(0.5, init * 0.35),
              maxVal: init * 2.2,
              initialValue: init,
              memberIds: baseIds,
              extraMemberIds: topIds,
            });
          }
        } else if (m === 3 && polyClass.rightCornerIndices.includes(anchorIdx)) {
          for (let k = 0; k < 3; k += 1) {
            if (k === anchorIdx) continue;
            const vec = vSub(baseItems[k]!.p, anchorPt);
            const init = vLen(vec);
            const dir = vNorm(vec);
            if (!dir) continue;
            caps.set(baseItems[k]!.id, {
              mode: "scale_solid_dimension",
              classification: "CONSTRAINED_EDITABLE",
              scaleKind: "prism_base",
              anchor: anchorPt,
              axisUnit: dir,
              minVal: Math.max(0.4, init * 0.35),
              maxVal: init * 2.2,
              initialValue: init,
              memberIds: [baseItems[k]!.id, topItems[k]!.id],
            });
          }
        } else if (m === 3 && polyClass.rightCornerIndices.length === 1) {
          const rIdx = polyClass.rightCornerIndices[0]!;
          const oIdx = [0, 1, 2].find((k) => k !== anchorIdx && k !== rIdx)!;
          const bR = baseItems[rIdx]!;
          const bO = baseItems[oIdx]!;
          const rVec = vSub(bR.p, anchorPt);
          const oVec = vSub(bO.p, bR.p);
          const rDir = vNorm(rVec);
          const oDir = vNorm(oVec);
          if (rDir) {
            const init = vLen(rVec);
            caps.set(bR.id, {
              mode: "scale_solid_dimension",
              classification: "CONSTRAINED_EDITABLE",
              scaleKind: "prism_base",
              anchor: anchorPt,
              axisUnit: rDir,
              minVal: Math.max(0.4, init * 0.35),
              maxVal: init * 2.2,
              initialValue: init,
              memberIds: [bR.id, bO.id, topItems[rIdx]!.id, topItems[oIdx]!.id],
            });
          }
          if (oDir) {
            const init = vLen(oVec);
            caps.set(bO.id, {
              mode: "scale_solid_dimension",
              classification: "CONSTRAINED_EDITABLE",
              scaleKind: "prism_base",
              anchor: bR.p,
              axisUnit: oDir,
              minVal: Math.max(0.4, init * 0.35),
              maxVal: init * 2.2,
              initialValue: init,
              memberIds: [bO.id, topItems[oIdx]!.id],
            });
          }
        } else {
          for (let k = 0; k < m; k += 1) {
            if (k === anchorIdx) continue;
            const vec = vSub(baseItems[k]!.p, anchorPt);
            const init = vLen(vec);
            const dir = vNorm(vec);
            if (!dir) continue;
            caps.set(baseItems[k]!.id, {
              mode: "scale_solid_dimension",
              classification: "CONSTRAINED_EDITABLE",
              scaleKind: "uniform_base",
              anchor: anchorPt,
              axisUnit: dir,
              minVal: Math.max(0.4, init * 0.35),
              maxVal: init * 2.2,
              initialValue: init,
              memberIds: baseIds,
              extraMemberIds: topIds,
            });
          }
        }

        return {
          descriptor: {
            kind: "prism",
            solidId: solid.id,
            baseIds,
            topIds,
            anchorId: anchorItem.id,
            anchorPt,
            hUnit,
            height0,
            baseShape,
          },
          caps,
        };
      }
    }
  }

  // 2) Try Pyramid (4 <= n <= 7 vertices)
  if (resolved.length > 7) return { descriptor: null, caps };
  const baseIdHints = new Set<string>();
  for (const o of scene.objects) {
    if (
      (o.type === "polygon3" && (o.surface_role === "BASE_REGION" || (o.display_group ?? []).includes("base")))
      || (o.type === "plane3" && (o.surface_role === "BASE_REGION" || (o.display_group ?? []).includes("base")))
    ) {
      for (const d of [...(o.vertex_ids ?? []), ...(o.depends ?? [])]) {
        baseIdHints.add(d);
      }
    }
  }

  const apexCandidates: {
    apexIdx: number;
    apexId: string;
    baseIndices: number[];
    baseOrigin: Vec3;
    foot: Vec3;
    axisUnit: Vec3;
    height0: number;
    score: number;
  }[] = [];

  for (let i = 0; i < resolved.length; i += 1) {
    const cand = resolved[i]!;
    if (cand.o.origin !== "free") continue;
    const baseIdxsRaw = resolved.map((_, idx) => idx).filter((idx) => idx !== i);
    if (baseIdxsRaw.length < 3) continue;
    const baseFace = (solid.faces ?? []).find(
      (f) => f.length === baseIdxsRaw.length && !f.includes(i),
    );
    const orderedBaseIdxs = baseFace ?? baseIdxsRaw;
    const baseItems = orderedBaseIdxs.map((idx) => resolved[idx]!);
    const baseNormal = polyNormal(baseItems.map((x) => x.p));
    if (!baseNormal) continue;
    const b0 = baseItems[0]!.p;
    const signedH = vDot(vSub(cand.p, b0), baseNormal);
    if (Math.abs(signedH) <= COPLANAR_EPS) continue;
    const axisUnit: Vec3 = signedH >= 0 ? baseNormal : vScale(baseNormal, -1);
    const height0 = Math.abs(signedH);
    const rawFoot = projectPointToPlane(cand.p, b0, axisUnit);
    const matchedBase = baseItems.find((bp) => vDist(bp.p, rawFoot) <= COPLANAR_EPS);
    const foot = matchedBase ? matchedBase.p : rawFoot;
    const baseNotApexHint =
      !baseIdHints.has(cand.id) && baseItems.every((bp) => baseIdHints.size === 0 || baseIdHints.has(bp.id));
    const isHorizontalBase = Math.abs(axisUnit[2]) > 0.99;
    const isHigherZ =
      cand.p[2] > b0[2] + COPLANAR_EPS
      && baseItems.every((bp) => Math.abs(bp.p[2] - b0[2]) <= COPLANAR_EPS);
    const score =
      (baseItems.length >= 4 ? 10 : 0)
      + (baseNotApexHint ? 8 : 0)
      + (isHorizontalBase ? 4 : 0)
      + (isHigherZ ? 2 : 0);
    apexCandidates.push({
      apexIdx: i,
      apexId: cand.id,
      baseIndices: orderedBaseIdxs,
      baseOrigin: b0,
      foot,
      axisUnit,
      height0,
      score,
    });
  }

  if (apexCandidates.length === 0) return { descriptor: null, caps };
  apexCandidates.sort((a, b) => b.score - a.score);
  const top = apexCandidates[0]!;
  caps.set(top.apexId, {
    mode: "slide_along_altitude",
    classification: "CONSTRAINED_EDITABLE",
    foot: top.foot,
    axisUnit: top.axisUnit,
    minVal: Math.max(0.25, top.height0 * 0.25),
    maxVal: top.height0 * 2.2,
    initialValue: top.height0,
  });

  if (!hasAllFreeVerts) {
    return {
      descriptor: {
        kind: "pyramid",
        solidId: solid.id,
        apexId: top.apexId,
        baseIds: top.baseIndices.map((idx) => resolved[idx]!.id),
        anchorId: null,
        anchorPt: top.foot,
        isCentroidAnchored: false,
        foot: top.foot,
        axisUnit: top.axisUnit,
        height0: top.height0,
        baseShape: "general",
      },
      caps,
    };
  }

  const baseItems = top.baseIndices.map((idx) => resolved[idx]!);
  const baseIds = baseItems.map((b) => b.id);
  const m = baseItems.length;
  const centroid: Vec3 = [
    baseItems.reduce((s, b) => s + b.p[0], 0) / m,
    baseItems.reduce((s, b) => s + b.p[1], 0) / m,
    baseItems.reduce((s, b) => s + b.p[2], 0) / m,
  ];
  const footVertexIdx = baseItems.findIndex((b) => vDist(b.p, top.foot) <= COPLANAR_EPS);
  const isFootCentroid = footVertexIdx < 0 && vDist(centroid, top.foot) <= COPLANAR_EPS;

  // Check if any perpendicular_witness or segment/projection pins S horizontally to an edge point other than vertex/centroid
  const footIsArbitraryNonVertexNonCentroid = footVertexIdx < 0 && !isFootCentroid;

  let anchorIdx = -1;
  let anchorId: string | null = null;
  let anchorPt: Vec3 = centroid;
  let isCentroidAnchored = false;

  if (footVertexIdx >= 0) {
    anchorIdx = footVertexIdx;
    anchorId = baseItems[footVertexIdx]!.id;
    anchorPt = baseItems[footVertexIdx]!.p;
  } else if (isFootCentroid) {
    isCentroidAnchored = true;
    anchorPt = centroid;
  } else {
    const origIdx = baseItems.findIndex((b) => vLen(b.p) <= 1e-4);
    anchorIdx = origIdx >= 0 ? origIdx : 0;
    anchorId = baseItems[anchorIdx]!.id;
    anchorPt = baseItems[anchorIdx]!.p;
  }

  if (anchorId) {
    caps.set(anchorId, {
      mode: "selection_only",
      classification: "FIXED_BY_DEFINITION",
      reason: "solid_origin_anchor",
    });
  }

  // If foot is an arbitrary point inside base or on edge (not corner, not centroid), anchor scaling at foot so S stays ⊥ base
  if (footIsArbitraryNonVertexNonCentroid) {
    anchorIdx = -1;
    anchorId = null;
    anchorPt = top.foot;
  }

  const polyClass = classifyPolygonAnglesAndLengths(baseItems.map((x) => x.p));
  const baseShape: PyramidBaseDescriptor["baseShape"] = polyClass.isSquare
    ? "square"
    : polyClass.isRectangle
      ? "rectangle"
      : polyClass.rightCornerIndices.length > 0
        ? "right_triangle"
        : "general";

  if (m === 4 && polyClass.isRectangle && anchorIdx >= 0) {
    const iNext = (anchorIdx + 1) % 4;
    const iOpp = (anchorIdx + 2) % 4;
    const iPrev = (anchorIdx + 3) % 4;
    const bNext = baseItems[iNext]!;
    const bOpp = baseItems[iOpp]!;
    const bPrev = baseItems[iPrev]!;
    const uVec = vSub(bNext.p, anchorPt);
    const wVec = vSub(bPrev.p, anchorPt);
    const dVec = vSub(bOpp.p, anchorPt);
    const uDir = vNorm(uVec);
    const wDir = vNorm(wVec);
    const dDir = vNorm(dVec);
    if (uDir) {
      const init = vLen(uVec);
      caps.set(bNext.id, {
        mode: "scale_solid_dimension",
        classification: "CONSTRAINED_EDITABLE",
        scaleKind: "rect_leg",
        anchor: anchorPt,
        axisUnit: uDir,
        minVal: Math.max(0.4, init * 0.35),
        maxVal: init * 2.2,
        initialValue: init,
        memberIds: [bNext.id, bOpp.id],
      });
    }
    if (wDir) {
      const init = vLen(wVec);
      caps.set(bPrev.id, {
        mode: "scale_solid_dimension",
        classification: "CONSTRAINED_EDITABLE",
        scaleKind: "rect_leg",
        anchor: anchorPt,
        axisUnit: wDir,
        minVal: Math.max(0.4, init * 0.35),
        maxVal: init * 2.2,
        initialValue: init,
        memberIds: [bPrev.id, bOpp.id],
      });
    }
    if (dDir) {
      const init = vLen(dVec);
      caps.set(bOpp.id, {
        mode: "scale_solid_dimension",
        classification: "CONSTRAINED_EDITABLE",
        scaleKind: "uniform_base",
        anchor: anchorPt,
        axisUnit: dDir,
        minVal: Math.max(0.5, init * 0.35),
        maxVal: init * 2.2,
        initialValue: init,
        memberIds: baseIds,
      });
    }
  } else if (m === 3 && polyClass.rightCornerIndices.length === 1 && anchorIdx >= 0) {
    const rIdx = polyClass.rightCornerIndices[0]!;
    if (rIdx === anchorIdx) {
      for (let k = 0; k < 3; k += 1) {
        if (k === anchorIdx) continue;
        const b = baseItems[k]!;
        const vec = vSub(b.p, anchorPt);
        const init = vLen(vec);
        const dir = vNorm(vec);
        if (!dir) continue;
        caps.set(b.id, {
          mode: "scale_solid_dimension",
          classification: "CONSTRAINED_EDITABLE",
          scaleKind: "tri_right_leg",
          anchor: anchorPt,
          axisUnit: dir,
          minVal: Math.max(0.4, init * 0.35),
          maxVal: init * 2.2,
          initialValue: init,
          memberIds: [b.id],
        });
      }
    } else {
      const oIdx = [0, 1, 2].find((k) => k !== anchorIdx && k !== rIdx)!;
      const bR = baseItems[rIdx]!;
      const bO = baseItems[oIdx]!;
      const rVec = vSub(bR.p, anchorPt);
      const oVec = vSub(bO.p, bR.p);
      const rDir = vNorm(rVec);
      const oDir = vNorm(oVec);
      if (rDir) {
        const init = vLen(rVec);
        caps.set(bR.id, {
          mode: "scale_solid_dimension",
          classification: "CONSTRAINED_EDITABLE",
          scaleKind: "tri_right_leg",
          anchor: anchorPt,
          axisUnit: rDir,
          minVal: Math.max(0.4, init * 0.35),
          maxVal: init * 2.2,
          initialValue: init,
          memberIds: [bR.id, bO.id],
        });
      }
      if (oDir) {
        const init = vLen(oVec);
        caps.set(bO.id, {
          mode: "scale_solid_dimension",
          classification: "CONSTRAINED_EDITABLE",
          scaleKind: "tri_right_leg",
          anchor: bR.p,
          axisUnit: oDir,
          minVal: Math.max(0.4, init * 0.35),
          maxVal: init * 2.2,
          initialValue: init,
          memberIds: [bO.id],
        });
      }
    }
  } else {
    for (const b of baseItems) {
      if (b.id === anchorId) continue;
      const vec = vSub(b.p, anchorPt);
      const init = vLen(vec);
      const dir = vNorm(vec);
      if (!dir) continue;
      caps.set(b.id, {
        mode: "scale_solid_dimension",
        classification: "CONSTRAINED_EDITABLE",
        scaleKind: "uniform_base",
        anchor: anchorPt,
        axisUnit: dir,
        minVal: Math.max(0.4, init * 0.35),
        maxVal: init * 2.2,
        initialValue: init,
        memberIds: baseIds,
      });
    }
  }

  void indexById;
  return {
    descriptor: {
      kind: "pyramid",
      solidId: solid.id,
      apexId: top.apexId,
      baseIds,
      anchorId,
      anchorPt,
      isCentroidAnchored,
      foot: top.foot,
      axisUnit: top.axisUnit,
      height0: top.height0,
      baseShape,
    },
    caps,
  };
}

function detectSpherePlaneTranslation(
  planeObj: SceneObject,
  scene: Scene3D,
  byId: ReadonlyMap<string, SceneObject>,
): SpherePlaneTranslationInfo | null {
  if (planeObj.type !== "plane3") return null;
  const pPt = safeVec3(planeObj.point);
  const pNorm = safeVec3(planeObj.normal);
  const axisUnit = pNorm ? vNorm(pNorm) : null;
  if (!pPt || !axisUnit) return null;

  const secCircle = scene.objects.find(
    (c) =>
      c.type === "circle3"
      && (c.depends ?? []).includes(planeObj.id)
      && (c.depends ?? []).some((d) => {
        const b = byId.get(d);
        return b?.type === "curved_solid" && b.curved_kind === "ball";
      }),
  );
  if (!secCircle) return null;
  const ballId = (secCircle.depends ?? []).find((d) => {
    const b = byId.get(d);
    return b?.type === "curved_solid" && b.curved_kind === "ball";
  });
  const ball = ballId ? byId.get(ballId) : undefined;
  const ballCenter = ball ? safeVec3(ball.anchor) : null;
  const rSq = ball ? safeNum(ball.radius_sq) : null;
  if (!ball || !ballCenter || rSq === null || !(rSq > 1e-6)) return null;
  const radius = Math.sqrt(rSq);

  const ptDeps = (planeObj.depends ?? [])
    .map((id) => byId.get(id))
    .filter((o): o is SceneObject => Boolean(o && o.type === "point3"));

  if (ptDeps.length === 0 && (planeObj.depends ?? []).length === 0) {
    const anchor = projectPointToPlane(ballCenter, pPt, axisUnit);
    const offset0 = vDot(vSub(anchor, ballCenter), axisUnit);
    if (Math.abs(offset0) >= radius - 1e-3) return null;
    return {
      planeId: planeObj.id,
      ballId: ball.id,
      center: ballCenter,
      radius,
      freeCirclePointIds: [],
      anchor,
      axisUnit,
      offset0,
      isEquationPlane: true,
    };
  }

  if (ptDeps.length < 3 || ptDeps.some((p) => p.origin !== "free")) return null;
  const allOnSphereAndPlane = ptDeps.every((p) => {
    const v = safeVec3(p.xyz);
    if (!v) return false;
    const onSphere = Math.abs(vDist(v, ballCenter) - radius) <= 1.5e-2;
    const onPlane = Math.abs(vDot(vSub(v, pPt), axisUnit)) <= 1.5e-2;
    return onSphere && onPlane;
  });
  if (!allOnSphereAndPlane) return null;

  const anchor = projectPointToPlane(ballCenter, pPt, axisUnit);
  const offset0 = vDot(vSub(anchor, ballCenter), axisUnit);
  return {
    planeId: planeObj.id,
    ballId: ball.id,
    center: ballCenter,
    radius,
    freeCirclePointIds: ptDeps.map((p) => p.id),
    anchor,
    axisUnit,
    offset0,
    isEquationPlane: false,
  };
}

function sceneBoundingRadius(scene: Scene3D): number {
  let maxDist = 4;
  for (const o of scene.objects) {
    if (o.type === "point3") {
      const p = safeVec3(o.xyz);
      if (p) maxDist = Math.max(maxDist, vLen(p));
    }
  }
  return Math.max(4, maxDist);
}

interface CompiledExplorationPlan {
  validBase: boolean;
  capabilities: Map<string, DirectManipulationCapability>;
  origById: Map<string, SceneObject>;
  adj: Map<string, string[]>;
  topoOrder: string[];
  origTParams: Map<string, number>;
  origTRationals: Map<string, Frac>;
  solidDescriptors: Map<string, SolidDescriptor>;
  solidCapsByVertex: Map<string, DirectManipulationCapability>;
  curvedDescriptors: Map<string, CurvedSolidDescriptor>;
  sphereSecantInfoByPlane: Map<string, SpherePlaneTranslationInfo>;
  sphereSecantInfoByBall: Map<string, SpherePlaneTranslationInfo>;
  pointHostPlaneId: Map<string, string>;
  sectionEdgePointToSolidPlane: Map<string, { solidId: string; planeId: string; v1Id: string; v2Id: string }>;
}

const _compiledPlanCache = new WeakMap<Scene3D, CompiledExplorationPlan>();

function compileExplorationPlan(scene: Scene3D): CompiledExplorationPlan {
  const cached = _compiledPlanCache.get(scene);
  if (cached) return cached;

  const validBase = hopLeScene3D(scene);
  const capabilities = new Map<string, DirectManipulationCapability>();
  const origById = new Map(scene.objects.map((o) => [o.id, o]));
  const adj = buildDownstreamAdjacency(scene);

  // Collect axial pairs (anchorPt, topPt) for cone/cylinder so axial slice sliders aren't mistaken for bisector midpoints
  const curvedAxialPairs: [Vec3, Vec3][] = [];
  for (const o of scene.objects) {
    if (o.type === "curved_solid" && (o.curved_kind === "cone" || o.curved_kind === "cylinder")) {
      const a = safeVec3(o.anchor);
      const t = safeVec3(o.apex_or_top);
      if (a && t) curvedAxialPairs.push([a, t]);
    }
  }

  // 1) Identify perpendicular feet (by ID and coordinates), perpendicular bisectors, sphere secant points, and plane sole anchors
  const perpendicularBisectorMidpointIds = new Set<string>();
  const perpendicularFootAnchorIds = new Set<string>();
  const sphereSectionCirclePointIds = new Set<string>();
  const perpPlaneSoleAnchorIds = new Set<string>();
  const sphereSecantInfoByPlane = new Map<string, SpherePlaneTranslationInfo>();
  const sphereSecantInfoByBall = new Map<string, SpherePlaneTranslationInfo>();

  const derivedPoints = scene.objects
    .filter((pt) => pt.type === "point3" && pt.origin === "derived")
    .map((pt) => ({ id: pt.id, p: safeVec3(pt.xyz) }))
    .filter((entry): entry is { id: string; p: Vec3 } => Boolean(entry.p));

  const isDownstreamOf = (rootId: string, nodeId: string | undefined): boolean => {
    if (!nodeId) return false;
    return collectDownstreamSet(rootId, adj).has(nodeId);
  };
  const perpPlaneIdsByPoint = new Map<string, string[]>();
  for (const o of scene.objects) {
    if (o.type === "plane3" && hasOpToken(o, "plane_perpendicular_to_line")) {
      for (const depId of o.depends ?? []) {
        if (origById.get(depId)?.type === "point3") {
          const list = perpPlaneIdsByPoint.get(depId) ?? [];
          list.push(o.id);
          perpPlaneIdsByPoint.set(depId, list);
        }
      }
    }
  }

  const recordWitnessFootAnchor = (w: SceneObject["perpendicular_witness"] | undefined) => {
    if (!w) return;
    if (w.foot_id) perpendicularFootAnchorIds.add(w.foot_id);
    if (w.second?.foot_id) perpendicularFootAnchorIds.add(w.second.foot_id);
    const footSpecs: Array<{ rawFoot: ExactVec3 | undefined; targetOnId?: string; sourceFromId?: string }> = [
      { rawFoot: w.foot, targetOnId: w.on, sourceFromId: w.from },
      { rawFoot: w.second?.foot, targetOnId: w.second?.on ?? w.from, sourceFromId: w.on },
    ];
    for (const { rawFoot, targetOnId, sourceFromId } of footSpecs) {
      const fPt = safeVec3(rawFoot);
      if (!fPt) continue;
      for (const dp of derivedPoints) {
        if (vDist(dp.p, fPt) > 1e-3) continue;
        // Skip coordinate lock when targetOnId or a perp-plane host of sourceFromId is strictly downstream of dp.id (e.g. axial plane slider I -> mp_P -> M -> im).
        const perpPlanes = perpPlaneIdsByPoint.get(dp.id) ?? [];
        const sourceThroughPerpPlane =
          sourceFromId !== undefined && perpPlanes.some((plId) => plId === sourceFromId || isDownstreamOf(plId, sourceFromId));
        if (isDownstreamOf(dp.id, targetOnId) || sourceThroughPerpPlane) continue;
        perpendicularFootAnchorIds.add(dp.id);
      }
    }
  };

  for (const o of scene.objects) {
    recordWitnessFootAnchor(o.perpendicular_witness);
    recordWitnessFootAnchor(o.annotation?.witness);
    if (o.type === "point3" && o.origin === "derived" && (o.perpendicular_witness || o.annotation?.witness)) {
      perpendicularFootAnchorIds.add(o.id);
    }
    if (o.type === "plane3") {
      const secInfo = detectSpherePlaneTranslation(o, scene, origById);
      if (secInfo) {
        sphereSecantInfoByPlane.set(o.id, secInfo);
        sphereSecantInfoByBall.set(secInfo.ballId, secInfo);
        for (const pid of secInfo.freeCirclePointIds) sphereSectionCirclePointIds.add(pid);
      }
      if (hasOpToken(o, "plane_perpendicular_to_line")) {
        const ptId = (o.depends ?? []).find((d) => origById.get(d)?.type === "point3");
        const lnId = (o.depends ?? []).find((d) => origById.get(d)?.type === "line3");
        if (ptId) {
          perpPlaneSoleAnchorIds.add(ptId);
          const ptObj = origById.get(ptId);
          const lnObj = lnId ? origById.get(lnId) : undefined;
          const ptDeps = (ptObj?.depends ?? []).filter((d) => origById.get(d)?.type === "point3");
          if (ptObj?.origin === "derived" && hasOpToken(ptObj, "midpoint") && ptDeps.length === 2 && lnObj) {
            const pa = safeVec3(origById.get(ptDeps[0]!)?.xyz);
            const pb = safeVec3(origById.get(ptDeps[1]!)?.xyz);
            const lnSpec = safeLinearSpec(lnObj, origById);
            if (pa && pb && lnSpec) {
              const segDir = vNorm(vSub(pb, pa));
              const lnDir = vNorm(lnSpec.dirF);
              const isCurvedAxis = curvedAxialPairs.some(
                ([ca, ct]) =>
                  (vDist(pa, ca) <= 1e-3 && vDist(pb, ct) <= 1e-3)
                  || (vDist(pa, ct) <= 1e-3 && vDist(pb, ca) <= 1e-3),
              );
              const distMidToLine = vLen(vCross(vSub(vScale(vAdd(pa, pb), 0.5), lnSpec.originF), lnDir ?? [1, 0, 0]));
              if (
                !isCurvedAxis
                && segDir
                && lnDir
                && vLen(vCross(segDir, lnDir)) <= 1e-3
                && distMidToLine <= 1e-3
              ) {
                perpendicularBisectorMidpointIds.add(ptId);
              }
            }
          }
        }
      }
    }
  }

  // 2) Analyze Solids (Pyramids, Cubes, Right Prisms)
  const solidDescriptors = new Map<string, SolidDescriptor>();
  const solidCapsByVertex = new Map<string, DirectManipulationCapability>();
  const solidMemberIds = new Set<string>();
  const hasPolySolid = scene.objects.some((o) => o.type === "solid");

  for (const o of scene.objects) {
    if (o.type !== "solid") continue;
    for (const vid of o.vertex_ids ?? o.depends ?? []) solidMemberIds.add(vid);
    const { descriptor, caps } = detectSolidDescriptor(o, scene, origById);
    if (descriptor) {
      solidDescriptors.set(o.id, descriptor);
    }
    for (const [vid, cap] of caps.entries()) {
      // Do not overwrite an apex capability or earlier stronger editability unnecessarily
      if (!solidCapsByVertex.has(vid)) {
        solidCapsByVertex.set(vid, cap);
      }
    }
  }

  // 3) Identify Curved Solids (Standalone Sphere, Right Cone, Certified Right Cylinder; Oblique fail-closed)
  const curvedDescriptors = new Map<string, CurvedSolidDescriptor>();
  const curvedMemberIds = new Set<string>();
  const curvedCapsByPoint = new Map<string, DirectManipulationCapability>();

  for (const cs of scene.objects) {
    if (cs.type !== "curved_solid") continue;
    for (const dep of cs.depends ?? []) {
      const depObj = origById.get(dep);
      if (depObj?.type === "point3") curvedMemberIds.add(depObj.id);
    }

    const anchorPt = safeVec3(cs.anchor);
    const topPt = safeVec3(cs.apex_or_top);
    const rSq = safeNum(cs.radius_sq);
    const hSq = safeNum(cs.height_sq);
    const radius0 = rSq !== null && rSq > 1e-6 ? Math.sqrt(rSq) : 0;

    if (cs.curved_kind === "ball") {
      if (!anchorPt || !(radius0 > 1e-3) || hasPolySolid) {
        // Circumscribed or inscribed sphere on a polyhedron updates reactively with the polyhedron
        curvedDescriptors.set(cs.id, {
          id: cs.id,
          kind: "ball",
          supported: false,
          unsupportedReason: hasPolySolid ? "dependent_polyhedron_sphere" : "unsupported_curved_solid",
          centerId: null,
          centerPt: anchorPt ?? [0, 0, 0],
          topId: null,
          topPt: null,
          axisUnit: null,
          height0: 0,
          radius0,
          rimMemberIds: [],
          secantPlaneIds: [],
          tangentPlaneIds: [],
          tangentFreePointIds: [],
        });
        continue;
      }

      const ptDeps = (cs.depends ?? [])
        .map((id) => origById.get(id))
        .filter((o): o is SceneObject => Boolean(o && o.type === "point3"));
      const centerPtObj =
        ptDeps.find((pt) => {
          const p = safeVec3(pt.xyz);
          return p && vDist(p, anchorPt) <= 1e-4;
        })
        ?? scene.objects.find((pt) => {
          if (pt.type !== "point3") return false;
          const p = safeVec3(pt.xyz);
          return p && vDist(p, anchorPt) <= 1e-4 && (cs.depends ?? []).includes(pt.id);
        });
      const centerId = centerPtObj?.id ?? null;

      // Rim points: either in depends (not centerId) or free isolated point at dist R0 from center
      const rimMemberIds: string[] = [];
      for (const pt of ptDeps) {
        if (pt.id === centerId || pt.origin !== "free") continue;
        const p = safeVec3(pt.xyz);
        if (p && Math.abs(vDist(p, anchorPt) - radius0) <= 1.5e-2) {
          rimMemberIds.push(pt.id);
          curvedMemberIds.add(pt.id);
        }
      }
      if (rimMemberIds.length === 0) {
        for (const o of scene.objects) {
          if (o.type !== "point3" || o.origin !== "free" || o.id === centerId) continue;
          if (sphereSectionCirclePointIds.has(o.id)) continue;
          if ((adj.get(o.id)?.length ?? 0) > 0) continue;
          const p = safeVec3(o.xyz);
          if (p && Math.abs(vDist(p, anchorPt) - radius0) <= 1.5e-2) {
            rimMemberIds.push(o.id);
            curvedMemberIds.add(o.id);
          }
        }
      }

      const secInfo = sphereSecantInfoByBall.get(cs.id);
      const secantPlaneIds = secInfo ? [secInfo.planeId] : [];
      const minSecantRadius = secInfo ? Math.abs(secInfo.offset0) + 0.35 : 0.4;

      for (const rid of rimMemberIds) {
        const rObj = origById.get(rid)!;
        const rPt = safeVec3(rObj.xyz)!;
        const dir = vNorm(vSub(rPt, anchorPt));
        if (!dir) continue;
        curvedCapsByPoint.set(rid, {
          mode: "scale_curved_radius",
          classification: "CONSTRAINED_EDITABLE",
          curvedId: cs.id,
          anchor: anchorPt,
          axisUnit: dir,
          minVal: Math.max(0.4, minSecantRadius, radius0 * 0.35),
          maxVal: radius0 * 2.1,
          initialValue: radius0,
        });
      }

      // Find tangent plane defined perpendicular to radius line through rim point
      const tangentPlaneIds: string[] = [];
      const tangentFreePointIds: string[] = [];
      for (const pl of scene.objects) {
        if (pl.type !== "plane3" || !hasOpToken(pl, "plane_perpendicular_to_line")) continue;
        const depPts = (pl.depends ?? []).filter((d) => rimMemberIds.includes(d));
        if (depPts.length > 0) {
          tangentPlaneIds.push(pl.id);
          const pPt = safeVec3(pl.point);
          const pNorm = safeVec3(pl.normal);
          const nUnit = pNorm ? vNorm(pNorm) : null;
          if (pPt && nUnit) {
            for (const o of scene.objects) {
              if (
                o.type === "point3"
                && o.origin === "free"
                && o.id !== centerId
                && !rimMemberIds.includes(o.id)
              ) {
                const pv = safeVec3(o.xyz);
                if (pv && Math.abs(vDot(vSub(pv, pPt), nUnit)) <= 1e-3) {
                  tangentFreePointIds.push(o.id);
                }
              }
            }
          }
        }
      }

      if (centerId && centerPtObj?.origin === "free") {
        let dragPlaneNormal: Vec3 = [0, 0, 1];
        let uAxis: Vec3 = [1, 0, 0];
        let vAxis: Vec3 = [0, 1, 0];
        if (secInfo) {
          const [uB, vB] = orthonormalBasis(secInfo.axisUnit);
          dragPlaneNormal = uB;
          uAxis = vB;
          vAxis = secInfo.axisUnit;
        }
        curvedCapsByPoint.set(centerId, {
          mode: "translate_sphere_center",
          classification: "DIRECTLY_EDITABLE",
          curvedId: cs.id,
          planePoint: anchorPt,
          planeNormal: dragPlaneNormal,
          uAxis,
          vAxis,
          initialPoint: anchorPt,
          maxRadius: Math.max(3, radius0 * 1.15),
        });
      }

      curvedDescriptors.set(cs.id, {
        id: cs.id,
        kind: "ball",
        supported: true,
        centerId,
        centerPt: anchorPt,
        topId: null,
        topPt: null,
        axisUnit: null,
        height0: 0,
        radius0,
        rimMemberIds,
        secantPlaneIds,
        tangentPlaneIds,
        tangentFreePointIds,
      });
      continue;
    }

    if (cs.curved_kind === "cone" || cs.curved_kind === "cylinder") {
      const ortho = inspectAxialCurvedOrthogonalityRaw(scene, cs);
      const axisVec = anchorPt && topPt ? vSub(topPt, anchorPt) : null;
      const height0 = axisVec ? vLen(axisVec) : (hSq !== null && hSq > 1e-6 ? Math.sqrt(hSq) : 0);
      const axisUnit = axisVec ? vNorm(axisVec) : null;
      const isRightValid =
        ortho.isRightCertified
        && !ortho.isOblique
        && Boolean(anchorPt)
        && Boolean(topPt)
        && Boolean(axisUnit)
        && height0 > 1e-3
        && radius0 > 1e-3;

      const ptDeps = (cs.depends ?? [])
        .map((id) => origById.get(id))
        .filter((o): o is SceneObject => Boolean(o && o.type === "point3"));
      const centerObj = anchorPt
        ? ptDeps.find((p) => {
            const v = safeVec3(p.xyz);
            return v && vDist(v, anchorPt) <= 1e-4;
          })
        : undefined;
      const topObj = topPt
        ? ptDeps.find((p) => {
            const v = safeVec3(p.xyz);
            return v && vDist(v, topPt) <= 1e-4;
          })
        : undefined;

      if (!isRightValid || !anchorPt || !topPt || !axisUnit) {
        const reason = ortho.isOblique ? "unsupported_oblique_cylinder" : "unsupported_curved_solid";
        curvedDescriptors.set(cs.id, {
          id: cs.id,
          kind: cs.curved_kind,
          supported: false,
          unsupportedReason: reason,
          centerId: centerObj?.id ?? null,
          centerPt: anchorPt ?? [0, 0, 0],
          topId: topObj?.id ?? null,
          topPt,
          axisUnit,
          height0,
          radius0,
          rimMemberIds: [],
          secantPlaneIds: [],
          tangentPlaneIds: [],
          tangentFreePointIds: [],
        });
        for (const p of ptDeps) {
          curvedCapsByPoint.set(p.id, {
            mode: "selection_only",
            classification: "UNSUPPORTED_CAPABILITY",
            reason,
          });
        }
        continue;
      }

      if (centerObj) {
        curvedCapsByPoint.set(centerObj.id, {
          mode: "selection_only",
          classification: "FIXED_BY_DEFINITION",
          reason: "curved_center_anchor",
        });
      }
      if (topObj && topObj.origin === "free") {
        curvedCapsByPoint.set(topObj.id, {
          mode: "slide_curved_height",
          classification: "CONSTRAINED_EDITABLE",
          curvedId: cs.id,
          anchor: anchorPt,
          axisUnit,
          minVal: Math.max(0.6, height0 * 0.35),
          maxVal: height0 * 2.2,
          initialValue: height0,
        });
      }

      // Collect rim points: direct deps on base circle OR other free points on base circle
      const rimMemberIds: string[] = [];
      for (const o of scene.objects) {
        if (o.type !== "point3" || o.origin !== "free") continue;
        if (o.id === centerObj?.id || o.id === topObj?.id) continue;
        const p = safeVec3(o.xyz);
        if (!p) continue;
        const rel = vSub(p, anchorPt);
        const onBasePlane = Math.abs(vDot(rel, axisUnit)) <= 1e-2;
        const onBaseCircle = Math.abs(vLen(rel) - radius0) <= 1.5e-2;
        if (onBasePlane && onBaseCircle) {
          const dir = vNorm(rel);
          if (!dir) continue;
          rimMemberIds.push(o.id);
          curvedMemberIds.add(o.id);
          curvedCapsByPoint.set(o.id, {
            mode: "scale_curved_radius",
            classification: "CONSTRAINED_EDITABLE",
            curvedId: cs.id,
            anchor: anchorPt,
            axisUnit: dir,
            minVal: Math.max(0.4, radius0 * 0.35),
            maxVal: radius0 * 2.1,
            initialValue: radius0,
          });
        }
      }

      curvedDescriptors.set(cs.id, {
        id: cs.id,
        kind: cs.curved_kind,
        supported: true,
        centerId: centerObj?.id ?? null,
        centerPt: anchorPt,
        topId: topObj?.id ?? null,
        topPt,
        axisUnit,
        height0,
        radius0,
        rimMemberIds,
        secantPlaneIds: [],
        tangentPlaneIds: [],
        tangentFreePointIds: [],
      });
    }
  }

  // 4) Original segment parameter ratios & section edge intersection metadata
  const origTParams = new Map<string, number>();
  const origTRationals = new Map<string, Frac>();
  const sectionEdgePointToSolidPlane = new Map<string, { solidId: string; planeId: string; v1Id: string; v2Id: string }>();

  const sectionSolidsAndPlanes = scene.objects
    .filter((o) => o.type === "section")
    .map((sec) => {
      const solidObj = (sec.depends ?? []).map((d) => origById.get(d)).find((x) => x?.type === "solid");
      const planeObj = (sec.depends ?? []).map((d) => origById.get(d)).find((x) => x?.type === "plane3");
      return solidObj && planeObj ? { solidObj, planeObj } : null;
    })
    .filter((x): x is { solidObj: SceneObject; planeObj: SceneObject } => Boolean(x));

  const pointHostPlaneId = new Map<string, string>();
  const hasFreeOrigin = scene.objects.some((o) => {
    if (o.type !== "point3" || o.origin !== "free") return false;
    const p = safeVec3(o.xyz);
    return p !== null && vLen(p) <= 1e-4;
  });
  const boundingR = sceneBoundingRadius(scene);

  for (const o of scene.objects) {
    if (o.type === "point3" && o.origin === "derived") {
      if (hasOpToken(o, "midpoint") || hasOpToken(o, "ratio") || hasOpToken(o, "on_segment") || hasOpToken(o, "divide_segment")) {
        const ptDeps = (o.depends ?? [])
          .map((id) => origById.get(id))
          .filter((d): d is SceneObject => Boolean(d && d.type === "point3"));
        if (ptDeps.length === 2) {
          const p1 = safeVec3(ptDeps[0]!.xyz);
          const p2 = safeVec3(ptDeps[1]!.xyz);
          const p = safeVec3(o.xyz);
          if (p1 && p2 && p) {
            const seg = vSub(p2, p1);
            const lenSq = vDot(seg, seg);
            const length = Math.sqrt(lenSq);
            const axisUnit = vNorm(seg);
            if (axisUnit && length > 1e-4) {
              const tOrig = vDot(vSub(p, p1), seg) / lenSq;
              origTParams.set(o.id, tOrig);

              const p1Ex = safeFracVec3(ptDeps[0]!.xyz);
              const p2Ex = safeFracVec3(ptDeps[1]!.xyz);
              const pEx = safeFracVec3(o.xyz);
              if (p1Ex && p2Ex && pEx) {
                const segEx = fvSub(p2Ex, p1Ex);
                if (hasOpToken(o, "midpoint") && vIsZero(fvSub(fvAdd(p1Ex, p2Ex), vScaleFrac([2n, 1n], pEx)))) {
                  origTRationals.set(o.id, [1n, 2n]);
                } else {
                  let bestAxis = 0;
                  let bestMag = -1;
                  for (let k = 0; k < 3; k += 1) {
                    const mag = Math.abs(fracToNumber(segEx[k]));
                    if (mag > bestMag) {
                      bestMag = mag;
                      bestAxis = k;
                    }
                  }
                  if (!fIsZero(segEx[bestAxis])) {
                    const candT = fDiv(fSub(pEx[bestAxis], p1Ex[bestAxis]), segEx[bestAxis]);
                    if (vIsZero(fvSub(pEx, fvAdd(p1Ex, vScaleFrac(candT, segEx))))) {
                      origTRationals.set(o.id, candT);
                    }
                  }
                }
              }

              if (perpendicularFootAnchorIds.has(o.id)) {
                capabilities.set(o.id, {
                  mode: "selection_only",
                  classification: "DEPENDENT_REACTIVE",
                  reason: "perpendicular_foot_anchor",
                });
                continue;
              }
              if (perpendicularBisectorMidpointIds.has(o.id)) {
                capabilities.set(o.id, {
                  mode: "selection_only",
                  classification: "DEPENDENT_REACTIVE",
                  reason: "perpendicular_bisector_midpoint",
                });
                continue;
              }
              if (isPolygonDiagonalPair(ptDeps[0]!.id, ptDeps[1]!.id, scene)) {
                capabilities.set(o.id, {
                  mode: "selection_only",
                  classification: "DEPENDENT_REACTIVE",
                  reason: "polygon_diagonal_center",
                });
                continue;
              }
              if (isCurvedDiameterPair(ptDeps[0]!.id, ptDeps[1]!.id, scene, origById)) {
                capabilities.set(o.id, {
                  mode: "selection_only",
                  classification: "DEPENDENT_REACTIVE",
                  reason: "circle_or_sphere_diameter_center",
                });
                continue;
              }
              if (!(tOrig > 0.02 && tOrig < 0.98) || hasOpToken(o, "divide_segment") && (tOrig <= 0.02 || tOrig >= 0.98)) {
                capabilities.set(o.id, {
                  mode: "selection_only",
                  classification: "DEPENDENT_REACTIVE",
                  reason: "external_ratio_point",
                });
                continue;
              }
              // Check if parent curved solid is unsupported
              const onUnsupportedCurved = [...curvedDescriptors.values()].some(
                (cd) => !cd.supported && (cd.centerId === ptDeps[0]!.id || cd.centerId === ptDeps[1]!.id || cd.topId === ptDeps[0]!.id || cd.topId === ptDeps[1]!.id),
              );
              if (onUnsupportedCurved) {
                capabilities.set(o.id, {
                  mode: "selection_only",
                  classification: "UNSUPPORTED_CAPABILITY",
                  reason: "unsupported_oblique_cylinder",
                });
                continue;
              }

              const tClamped = Math.max(0.08, Math.min(0.92, tOrig));
              capabilities.set(o.id, {
                mode: "slide_on_segment",
                classification: "CONSTRAINED_EDITABLE",
                origin: p1,
                axisUnit,
                length,
                tMin: 0.08,
                tMax: 0.92,
                initialValue: tClamped,
                segmentPoints: [p1, p2],
              });
              continue;
            }
          }
        }
      }

      if (hasOpToken(o, "intersect_line_plane") && sectionSolidsAndPlanes.length > 0) {
        const deps = (o.depends ?? []).map((d) => origById.get(d));
        const lineObj = deps.find((d) => d?.type === "line3");
        const planeObj = deps.find((d) => d?.type === "plane3");
        if (lineObj && planeObj) {
          const lPtIds = (lineObj.depends ?? []).filter((d) => origById.get(d)?.type === "point3");
          const matchingSec = lPtIds.length === 2
            ? sectionSolidsAndPlanes.find((sp) => {
                if (sp.planeObj.id !== planeObj.id) return false;
                const vids = sp.solidObj.vertex_ids ?? [];
                return vids.includes(lPtIds[0]!) && vids.includes(lPtIds[1]!);
              })
            : undefined;
          if (matchingSec) {
            sectionEdgePointToSolidPlane.set(o.id, {
              solidId: matchingSec.solidObj.id,
              planeId: planeObj.id,
              v1Id: lPtIds[0]!,
              v2Id: lPtIds[1]!,
            });
          }
        }
      }

      capabilities.set(o.id, {
        mode: "selection_only",
        classification: "DEPENDENT_REACTIVE",
        reason: perpendicularFootAnchorIds.has(o.id) ? "perpendicular_foot_anchor" : "derived_constrained_point",
      });
      continue;
    }

    if (o.type === "point3" && o.origin === "free") {
      const p = safeVec3(o.xyz);
      if (!p) {
        capabilities.set(o.id, {
          mode: "selection_only",
          classification: "UNSUPPORTED_CAPABILITY",
          reason: "invalid_point",
        });
        continue;
      }

      const curvedCap = curvedCapsByPoint.get(o.id);
      if (curvedCap) {
        capabilities.set(o.id, curvedCap);
        continue;
      }

      const solidCap = solidCapsByVertex.get(o.id);
      if (solidCap) {
        capabilities.set(o.id, solidCap);
        continue;
      }

      if (vLen(p) <= 1e-4 && !solidMemberIds.has(o.id) && !curvedMemberIds.has(o.id)) {
        capabilities.set(o.id, {
          mode: "selection_only",
          classification: "FIXED_BY_DEFINITION",
          reason: "coordinate_origin",
        });
        continue;
      }
      if (solidMemberIds.has(o.id) || curvedMemberIds.has(o.id)) {
        capabilities.set(o.id, {
          mode: "selection_only",
          classification: "FIXED_BY_DEFINITION",
          reason: "solid_or_curved_anchor_vertex",
        });
        continue;
      }
      if (sphereSectionCirclePointIds.has(o.id)) {
        capabilities.set(o.id, {
          mode: "selection_only",
          classification: "DEPENDENT_REACTIVE",
          reason: "sphere_section_defining_point",
        });
        continue;
      }
      if (hasFreeOrigin) {
        const nonZeroAxes = [0, 1, 2].filter((idx) => Math.abs(p[idx]!) > 1e-3);
        const dn = collectDownstreamSet(o.id, adj);
        const feedsPlaneOrPoly = [...dn].some((id) => {
          const d = origById.get(id);
          return d && (d.type === "plane3" || d.type === "polygon3");
        });
        if (nonZeroAxes.length === 1 && feedsPlaneOrPoly) {
          const axIdx = nonZeroAxes[0]!;
          const c0 = p[axIdx]!;
          const sign = c0 >= 0 ? 1 : -1;
          const axisUnit: Vec3 = [
            axIdx === 0 ? sign : 0,
            axIdx === 1 ? sign : 0,
            axIdx === 2 ? sign : 0,
          ];
          const mag = Math.abs(c0);
          capabilities.set(o.id, {
            mode: "slide_along_axis",
            classification: "CONSTRAINED_EDITABLE",
            axisUnit,
            minVal: Math.max(0.25, mag * 0.25),
            maxVal: mag * 2.2,
            initialValue: mag,
          });
          continue;
        }
      }
      const dsOfPt = collectDownstreamSet(o.id, adj);
      const hostPlane = scene.objects.find((pl) => {
        if (pl.type !== "plane3" || dsOfPt.has(pl.id)) return false;
        const plPt = safeVec3(pl.point);
        const plNorm = safeVec3(pl.normal);
        const nUnit = plNorm ? vNorm(plNorm) : null;
        if (!plPt || !nUnit) return false;
        return Math.abs(vDot(vSub(p, plPt), nUnit)) <= 1e-3;
      });
      if (hostPlane && !perpPlaneSoleAnchorIds.has(o.id)) {
        pointHostPlaneId.set(o.id, hostPlane.id);
        const plNorm = vNorm(safeVec3(hostPlane.normal)!)!;
        const [uAxis, vAxis] = orthonormalBasis(plNorm);
        capabilities.set(o.id, {
          mode: "drag_on_plane",
          classification: "DIRECTLY_EDITABLE",
          planePoint: p,
          planeNormal: plNorm,
          uAxis,
          vAxis,
          initialPoint: p,
          maxRadius: Math.max(3, boundingR * 0.85),
        });
        continue;
      }
      if (!perpPlaneSoleAnchorIds.has(o.id) && (adj.get(o.id)?.length ?? 0) > 0) {
        capabilities.set(o.id, {
          mode: "drag_on_plane",
          classification: "DIRECTLY_EDITABLE",
          planePoint: p,
          planeNormal: [0, 0, 1],
          uAxis: [1, 0, 0],
          vAxis: [0, 1, 0],
          initialPoint: p,
          maxRadius: Math.max(3, boundingR * 0.9),
        });
        continue;
      }
      capabilities.set(o.id, {
        mode: "selection_only",
        classification: "FIXED_BY_DEFINITION",
        reason: "plane_anchor_point",
      });
      continue;
    }

    if (o.type === "plane3") {
      if (hasOpToken(o, "plane_perpendicular_to_line")) {
        const ptId = (o.depends ?? []).find((d) => origById.get(d)?.type === "point3");
        const lnId = (o.depends ?? []).find((d) => origById.get(d)?.type === "line3");
        const ptCap = ptId ? capabilities.get(ptId) : undefined;
        const lnObj = lnId ? origById.get(lnId) : undefined;
        const lnDepUnsupported = (lnObj?.depends ?? []).some((d) => {
          const dc = capabilities.get(d);
          return dc?.mode === "selection_only" && dc.classification === "UNSUPPORTED_CAPABILITY";
        });
        if (lnDepUnsupported || (ptCap?.mode === "selection_only" && ptCap.classification === "UNSUPPORTED_CAPABILITY")) {
          capabilities.set(o.id, {
            mode: "selection_only",
            classification: "UNSUPPORTED_CAPABILITY",
            reason: "unsupported_oblique_cut",
          });
          continue;
        }
        if (ptId && ptCap && ptCap.mode === "slide_on_segment") {
          const anchor = safeVec3(o.point) ?? ptCap.origin;
          capabilities.set(o.id, {
            mode: "translate_plane_normal",
            classification: "CONSTRAINED_EDITABLE",
            anchor,
            axisUnit: ptCap.axisUnit,
            minVal: ptCap.tMin,
            maxVal: ptCap.tMax,
            initialValue: ptCap.initialValue,
            delegatePointId: ptId,
          });
          continue;
        }
      }
      const secInfo = sphereSecantInfoByPlane.get(o.id);
      if (secInfo) {
        const rLim = secInfo.radius * 0.88;
        capabilities.set(o.id, {
          mode: "translate_plane_normal",
          classification: "CONSTRAINED_EDITABLE",
          anchor: secInfo.anchor,
          axisUnit: secInfo.axisUnit,
          minVal: -rLim,
          maxVal: rLim,
          initialValue: secInfo.offset0,
        });
        continue;
      }
      // Check if an axial cut plane on a cylinder is oblique
      const secCircle = scene.objects.find((c) => c.type === "circle3" && (c.depends ?? []).includes(o.id));
      const secCurved = secCircle
        ? (secCircle.depends ?? []).map((d) => origById.get(d)).find((x) => x?.type === "curved_solid")
        : undefined;
      if (secCurved && secCurved.curved_kind === "cylinder") {
        const desc = curvedDescriptors.get(secCurved.id);
        const nPlane = safeVec3(o.normal);
        const nUnit = nPlane ? vNorm(nPlane) : null;
        if (!desc?.supported || !desc.axisUnit || !nUnit || Math.abs(Math.abs(vDot(nUnit, desc.axisUnit)) - 1) > 1e-2) {
          capabilities.set(o.id, {
            mode: "selection_only",
            classification: "UNSUPPORTED_CAPABILITY",
            reason: "unsupported_oblique_cut",
          });
          continue;
        }
      }
      capabilities.set(o.id, {
        mode: "selection_only",
        classification: "DEPENDENT_REACTIVE",
        reason: "derived_plane",
      });
      continue;
    }

    const isDerivedReactive = o.origin === "derived" && (
      o.type === "section"
      || o.type === "circle3"
      || o.type === "ellipse3"
      || o.type === "line3"
      || o.type === "segment3"
      || o.type === "polygon3"
    );
    capabilities.set(o.id, {
      mode: "selection_only",
      classification: isDerivedReactive ? "DEPENDENT_REACTIVE" : "SELECTION_ONLY",
      reason: `type_${o.type}`,
    });
  }

  // Fail-closed guard: downgrade editable handles whose downstream DAG crosses an unsupported constraint
  // (e.g. project_onto / intersect_line_plane targeting a solid instead of plane3/line3, or derived plane3 without evaluatable dependencies)
  const unsupportedDownstreamIds = new Set<string>();
  for (const o of scene.objects) {
    if (o.type === "point3" && o.origin === "derived" && hasOpToken(o, "project_onto")) {
      const hasValidTarget = (o.depends ?? []).some((d) => {
        const dep = origById.get(d);
        return dep && (dep.type === "plane3" || dep.type === "line3");
      });
      if (!hasValidTarget) {
        unsupportedDownstreamIds.add(o.id);
      }
    } else if (o.type === "point3" && o.origin === "derived" && hasOpToken(o, "intersect_line_plane")) {
      const hasLine = (o.depends ?? []).some((d) => origById.get(d)?.type === "line3");
      const hasPlane = (o.depends ?? []).some((d) => origById.get(d)?.type === "plane3");
      if (!hasLine || !hasPlane) {
        unsupportedDownstreamIds.add(o.id);
      }
    } else if (
      o.type === "plane3"
      && o.origin === "derived"
      && (o.depends ?? []).length > 0
      && !hasOpToken(o, "plane_perpendicular_to_line")
      && !sphereSecantInfoByPlane.has(o.id)
      && (o.depends ?? []).filter((d) => origById.get(d)?.type === "point3").length < 3
    ) {
      unsupportedDownstreamIds.add(o.id);
    }
  }
  if (unsupportedDownstreamIds.size > 0) {
    for (const [hid, cap] of capabilities.entries()) {
      if (cap.mode === "selection_only") continue;
      const ds = collectDownstreamSet(hid, adj);
      if (unsupportedDownstreamIds.has(hid) || [...ds].some((d) => unsupportedDownstreamIds.has(d))) {
        capabilities.set(hid, {
          mode: "selection_only",
          classification: "UNSUPPORTED_CAPABILITY",
          reason: "unsupported_downstream_constraint",
        });
      }
    }
  }

  // Topological order over objects (respecting non-ancestor host planes for coplanar point projection)
  const visited = new Set<string>();
  const topoOrder: string[] = [];
  const visiting = new Set<string>();
  const visit = (id: string) => {
    if (visited.has(id) || visiting.has(id)) return;
    visiting.add(id);
    const obj = origById.get(id);
    if (obj) {
      for (const dep of [...(obj.depends ?? []), ...(obj.endpoint_ids ?? [])]) {
        if (origById.has(dep)) visit(dep);
      }
      const hostPlId = pointHostPlaneId.get(id);
      if (hostPlId && origById.has(hostPlId) && !collectDownstreamSet(id, adj).has(hostPlId)) {
        visit(hostPlId);
      }
    }
    visiting.delete(id);
    visited.add(id);
    topoOrder.push(id);
  };
  for (const o of scene.objects) visit(o.id);

  const plan: CompiledExplorationPlan = {
    validBase,
    capabilities,
    origById,
    adj,
    topoOrder,
    origTParams,
    origTRationals,
    solidDescriptors,
    solidCapsByVertex,
    curvedDescriptors,
    sphereSecantInfoByPlane,
    sphereSecantInfoByBall,
    pointHostPlaneId,
    sectionEdgePointToSolidPlane,
  };
  _compiledPlanCache.set(scene, plan);
  return plan;
}

/**
 * Classifies every object in `scene` with an honest geometric manipulation mode,
 * explicit `CapabilityClassification`, or fail-closed `UNSUPPORTED_CAPABILITY`.
 * Never hardcodes sample IDs or vertex labels.
 */
export function analyzeSceneExplorationCapabilities(scene: Scene3D): Map<string, DirectManipulationCapability> {
  return compileExplorationPlan(scene).capabilities;
}

export function isExplorationOverridesEmpty(overrides: ExplorationOverrides | null | undefined): boolean {
  return !overrides || Object.keys(overrides).length === 0;
}

/**
 * Canonicalizes coupled exploration overrides so editing a sibling vertex in the same
 * single-DOF group (e.g. `uniform_base`, `uniform_cube`, `slide_prism_height`, `scale_curved_radius`,
 * or delegated plane/segment pair) replaces obsolete sibling keys rather than compounding them.
 */
export function canonicalizeExplorationOverrides(
  scene: Scene3D,
  prevOverrides: ExplorationOverrides,
  objectId: string,
  value: number | Vec3,
): ExplorationOverrides {
  const caps = analyzeSceneExplorationCapabilities(scene);
  const targetCap = caps.get(objectId);
  const next: ExplorationOverrides = { ...prevOverrides };
  const cleanVal = Array.isArray(value) ? ([value[0], value[1], value[2]] as Vec3) : value;

  if (targetCap) {
    if (targetCap.mode === "translate_plane_normal" && targetCap.delegatePointId) {
      delete next[objectId];
      next[targetCap.delegatePointId] = cleanVal;
      return next;
    }
    if (targetCap.mode === "scale_curved_radius") {
      for (const k of Object.keys(next)) {
        const c = caps.get(k);
        if (c && c.mode === "scale_curved_radius" && c.curvedId === targetCap.curvedId && k !== objectId) {
          delete next[k];
        }
      }
    } else if (targetCap.mode === "slide_prism_height") {
      for (const k of Object.keys(next)) {
        const c = caps.get(k);
        if (
          c
          && c.mode === "slide_prism_height"
          && c.topMemberIds.some((id) => targetCap.topMemberIds.includes(id))
          && k !== objectId
        ) {
          delete next[k];
        }
      }
    } else if (
      targetCap.mode === "scale_solid_dimension"
      && (targetCap.scaleKind === "uniform_base" || targetCap.scaleKind === "uniform_cube")
    ) {
      const targetMembers = new Set(targetCap.memberIds);
      for (const k of Object.keys(next)) {
        if (k === objectId) continue;
        const c = caps.get(k);
        if (c && c.mode === "scale_solid_dimension" && c.memberIds.some((id) => targetMembers.has(id))) {
          delete next[k];
        }
      }
    } else if (
      targetCap.mode === "scale_solid_dimension"
      && (targetCap.scaleKind === "rect_leg" || targetCap.scaleKind === "prism_base")
    ) {
      for (const k of Object.keys(next)) {
        if (k === objectId) continue;
        const c = caps.get(k);
        if (
          c
          && c.mode === "scale_solid_dimension"
          && c.scaleKind === "uniform_base"
          && c.memberIds.includes(objectId)
        ) {
          delete next[k];
        }
      }
    }
  }

  next[objectId] = cleanVal;
  return next;
}

function sliceConvexSolidByPlane(
  solid: SceneObject,
  planePt: Vec3,
  planeNormRaw: Vec3,
  exactPlane?: { point: FracVec3; normal: FracVec3 },
): { polygon: ExactVec3[]; steps: { face_index: number | null; a: ExactVec3; b: ExactVec3 }[] } | null {
  const planeNorm = vNorm(planeNormRaw);
  const rawVerts = (solid.vertices ?? []).map(safeVec3);
  if (!planeNorm || rawVerts.some((x) => !x) || rawVerts.length < 4 || !(solid.faces && solid.faces.length >= 4)) {
    return null;
  }
  const verts = rawVerts as Vec3[];
  const exactVerts = exactPlane ? (solid.vertices ?? []).map(safeFracVec3) : [];
  const canExactVerts = Boolean(exactPlane && exactVerts.length === verts.length && exactVerts.every((x) => x !== null));
  const signed = verts.map((v) => vDot(vSub(v, planePt), planeNorm));

  const seenEdges = new Set<string>();
  const intersections: { f: Vec3; ex: ExactVec3 }[] = [];
  const pushUnique = (fPt: Vec3, exPt: ExactVec3) => {
    if (!intersections.some((item) => vDist(item.f, fPt) <= 1e-4)) {
      intersections.push({ f: fPt, ex: exPt });
    }
  };

  for (const face of solid.faces) {
    for (let i = 0; i < face.length; i += 1) {
      const i0 = face[i]!;
      const i1 = face[(i + 1) % face.length]!;
      const key = i0 < i1 ? `${i0}|${i1}` : `${i1}|${i0}`;
      if (seenEdges.has(key)) continue;
      seenEdges.add(key);
      const d0 = signed[i0]!;
      const d1 = signed[i1]!;
      const v0 = verts[i0]!;
      const v1 = verts[i1]!;
      const v0Ex = canExactVerts ? exactVerts[i0]! : null;
      const v1Ex = canExactVerts ? exactVerts[i1]! : null;
      if (Math.abs(d0) <= 1e-5) {
        pushUnique(v0, solid.vertices![i0]!);
      }
      if (Math.abs(d1) <= 1e-5) {
        pushUnique(v1, solid.vertices![i1]!);
      }
      if ((d0 > 1e-5 && d1 < -1e-5) || (d0 < -1e-5 && d1 > 1e-5)) {
        if (exactPlane && v0Ex && v1Ex) {
          const d0Ex = plainDotFrac(fvSub(v0Ex, exactPlane.point), exactPlane.normal);
          const d1Ex = plainDotFrac(fvSub(v1Ex, exactPlane.point), exactPlane.normal);
          const denom = fSub(d0Ex, d1Ex);
          if (!fIsZero(denom)) {
            const tEx = fDiv(d0Ex, denom);
            const ptEx = fvAdd(v0Ex, vScaleFrac(tEx, fvSub(v1Ex, v0Ex)));
            pushUnique(fracVecToFloat(ptEx), fracVecToExact(ptEx));
            continue;
          }
        }
        const t = d0 / (d0 - d1);
        const fPt = vAdd(v0, vScale(vSub(v1, v0), t));
        pushUnique(fPt, vec3ToExact(fPt));
      }
    }
  }

  if (intersections.length < 3) return null;

  const centroid: Vec3 = [
    intersections.reduce((s, item) => s + item.f[0], 0) / intersections.length,
    intersections.reduce((s, item) => s + item.f[1], 0) / intersections.length,
    intersections.reduce((s, item) => s + item.f[2], 0) / intersections.length,
  ];
  const [uAxis, vAxis] = orthonormalBasis(planeNorm);
  const ordered = [...intersections].sort((a, b) => {
    const da = vSub(a.f, centroid);
    const db = vSub(b.f, centroid);
    const angA = Math.atan2(vDot(da, vAxis), vDot(da, uAxis));
    const angB = Math.atan2(vDot(db, vAxis), vDot(db, uAxis));
    return angA - angB;
  });

  const faceNormals = solid.faces.map((face) => {
    const pts = face.map((idx) => verts[idx]!);
    if (pts.length < 3) return null;
    const fn = vCross(vSub(pts[1]!, pts[0]!), vSub(pts[2]!, pts[0]!));
    return { p0: pts[0]!, n: vNorm(fn) };
  });

  const steps: { face_index: number | null; a: ExactVec3; b: ExactVec3 }[] = [];
  for (let i = 0; i < ordered.length; i += 1) {
    const a = ordered[i]!;
    const b = ordered[(i + 1) % ordered.length]!;
    if (vDist(a.f, b.f) <= 1e-5) continue;
    let bestFaceIdx: number | null = null;
    for (let f = 0; f < faceNormals.length; f += 1) {
      const fm = faceNormals[f];
      if (!fm?.n) continue;
      if (Math.abs(vDot(vSub(a.f, fm.p0), fm.n)) <= 1e-3 && Math.abs(vDot(vSub(b.f, fm.p0), fm.n)) <= 1e-3) {
        bestFaceIdx = f;
        break;
      }
    }
    steps.push({ face_index: bestFaceIdx, a: a.ex, b: b.ex });
  }
  if (steps.length < 3) return null;
  return { polygon: ordered.map((x) => x.ex), steps };
}

function metricDotFloat(a: Vec3, b: Vec3, chartMetric?: Exact[][]): number {
  if (!chartMetric || chartMetric.length !== 3) return vDot(a, b);
  let acc = 0;
  for (let i = 0; i < 3; i += 1) {
    for (let j = 0; j < 3; j += 1) {
      const gij = safeNum(chartMetric[i]?.[j] ?? "0") ?? 0;
      acc += a[i]! * gij * b[j]!;
    }
  }
  return acc;
}

function findMatchingOrigPointId(
  targetPt: Vec3 | null,
  origById: ReadonlyMap<string, SceneObject>,
): string | null {
  if (!targetPt) return null;
  let bestId: string | null = null;
  let bestDist = 1e-3;
  for (const cand of origById.values()) {
    if (cand.type !== "point3" || !cand.xyz) continue;
    const p = safeVec3(cand.xyz);
    if (!p) continue;
    const d = vDist(p, targetPt);
    if (d <= bestDist) {
      bestDist = d;
      bestId = cand.id;
    }
  }
  return bestId;
}

type WitnessWithPlaneExtras = NonNullable<SceneObject["perpendicular_witness"]> & {
  plane_vertex_ids?: string[];
  line_direction?: ExactVec3;
};

function resolvePlaneSpanFromWitness(
  w: WitnessWithPlaneExtras,
  evalById: ReadonlyMap<string, SceneObject>,
): { p0F: Vec3; nF: Vec3; p0Ex: FracVec3 | null; nEx: FracVec3 | null; spanF: Vec3[]; spanEx: FracVec3[] } | null {
  const onObj = w.on ? evalById.get(w.on) : undefined;
  if (onObj?.type === "plane3" && onObj.point && onObj.normal) {
    const p0F = safeVec3(onObj.point);
    const nF = safeVec3(onObj.normal);
    if (!p0F || !nF || !(vLen(nF) > 1e-7)) return null;
    const p0Ex = safeFracVec3(onObj.point);
    const nEx = safeFracVec3(onObj.normal);
    const basisEx = nEx ? findRationalPlaneBasis(nEx) : null;
    const [b0F, b1F] = orthonormalBasis(vNorm(nF)!);
    return {
      p0F,
      nF,
      p0Ex,
      nEx,
      spanF: basisEx ? [fracVecToFloat(basisEx[0]), fracVecToFloat(basisEx[1])] : [b0F, b1F],
      spanEx: basisEx ? [basisEx[0], basisEx[1]] : [],
    };
  }
  const polySrcIds =
    onObj && (onObj.type === "polygon3" || onObj.type === "section")
      ? (onObj.vertex_ids?.length ? onObj.vertex_ids : onObj.depends ?? [])
      : (w.plane_vertex_ids ?? []);
  const ptsF: Vec3[] = [];
  const ptsEx: FracVec3[] = [];
  if (onObj && (onObj.type === "polygon3" || onObj.type === "section") && (onObj.polygon || onObj.vertices)) {
    for (const v of onObj.polygon ?? onObj.vertices ?? []) {
      const f = safeVec3(v);
      const ex = safeFracVec3(v);
      if (f) ptsF.push(f);
      if (ex) ptsEx.push(ex);
    }
  } else {
    for (const vid of polySrcIds) {
      const pt = evalById.get(vid);
      if (!pt || pt.type !== "point3" || !pt.xyz) continue;
      const f = safeVec3(pt.xyz);
      const ex = safeFracVec3(pt.xyz);
      if (f) ptsF.push(f);
      if (ex) ptsEx.push(ex);
    }
  }
  if (ptsF.length >= 3) {
    const nRaw = polyNormal(ptsF);
    if (nRaw) {
      const spanF: Vec3[] = [];
      for (let k = 1; k < ptsF.length; k += 1) {
        const d = vSub(ptsF[k]!, ptsF[0]!);
        if (vLen(d) > 1e-6) spanF.push(d);
      }
      let nEx: FracVec3 | null = null;
      const spanEx: FracVec3[] = [];
      if (ptsEx.length === ptsF.length) {
        for (let k = 1; k < ptsEx.length; k += 1) {
          const d = fvSub(ptsEx[k]!, ptsEx[0]!);
          if (!vIsZero(d)) spanEx.push(d);
        }
        if (spanEx.length >= 2) {
          for (let a = 0; a < spanEx.length && !nEx; a += 1) {
            for (let b = a + 1; b < spanEx.length && !nEx; b += 1) {
              const c = fvCross(spanEx[a]!, spanEx[b]!);
              if (!vIsZero(c)) nEx = c;
            }
          }
        }
      }
      if (spanF.length >= 1) {
        return {
          p0F: ptsF[0]!,
          nF: nRaw,
          p0Ex: ptsEx.length === ptsF.length ? ptsEx[0]! : null,
          nEx,
          spanF,
          spanEx,
        };
      }
    }
  }
  if (w.plane_directions && w.plane_directions.length >= 2) {
    const spanF = w.plane_directions.map(safeVec3).filter((v): v is Vec3 => Boolean(v && vLen(v) > 1e-6));
    const spanEx = w.plane_directions.map(safeFracVec3).filter((v): v is FracVec3 => Boolean(v && !vIsZero(v)));
    if (spanF.length >= 2) {
      const nRaw = vCross(spanF[0]!, spanF[1]!);
      if (vLen(nRaw) > 1e-7) {
        return {
          p0F: safeVec3(w.foot) ?? [0, 0, 0],
          nF: nRaw,
          p0Ex: safeFracVec3(w.foot),
          nEx: spanEx.length >= 2 ? fvCross(spanEx[0]!, spanEx[1]!) : null,
          spanF,
          spanEx: spanEx.length === spanF.length ? spanEx : [],
        };
      }
    }
  }
  return null;
}

function reconcilePerpendicularWitness(
  orig: SceneObject,
  evalById: ReadonlyMap<string, SceneObject>,
  origById: ReadonlyMap<string, SceneObject>,
  chartMetric?: Exact[][],
  fallbackFrom?: Vec3 | null,
  fallbackFoot?: Vec3 | null,
): NonNullable<SceneObject["perpendicular_witness"]> | undefined {
  const w = (orig.perpendicular_witness ?? orig.annotation?.witness) as WitnessWithPlaneExtras | undefined;
  if (!w) return undefined;

  if (w.relation === "common_perpendicular") {
    const l1Obj = w.on ? evalById.get(w.on) : undefined;
    const l2Id = w.second?.on ?? w.from;
    const l2Obj = l2Id ? evalById.get(l2Id) : undefined;
    const l1 = safeLinearSpec(l1Obj, evalById);
    const l2 = safeLinearSpec(l2Obj, evalById);
    if (!l1 || !l2) return undefined;

    // Closest pair between two skew lines in Euclidean or `chartMetric` inner product
    const aF = metricDotFloat(l1.dirF, l1.dirF, chartMetric);
    const bF = metricDotFloat(l1.dirF, l2.dirF, chartMetric);
    const cF = metricDotFloat(l2.dirF, l2.dirF, chartMetric);
    const w0F = vSub(l1.originF, l2.originF);
    const dF = metricDotFloat(l1.dirF, w0F, chartMetric);
    const eF = metricDotFloat(l2.dirF, w0F, chartMetric);
    const denomF = aF * cF - bF * bF;
    if (!(Math.abs(denomF) > 1e-8) || !Number.isFinite(denomF)) return undefined;
    const sF = (bF * eF - cF * dF) / denomF;
    const tF = (aF * eF - bF * dF) / denomF;
    let foot1F = vAdd(l1.originF, vScale(l1.dirF, sF));
    let foot2F = vAdd(l2.originF, vScale(l2.dirF, tF));
    if (vDist(foot1F, foot2F) <= 1e-5) return undefined;

    let foot1ExVec: FracVec3 | null = null;
    let foot2ExVec: FracVec3 | null = null;
    if (l1.originEx && l1.dirEx && l2.originEx && l2.dirEx) {
      const aEx = metricDot(l1.dirEx, l1.dirEx, chartMetric);
      const bEx = metricDot(l1.dirEx, l2.dirEx, chartMetric);
      const cEx = metricDot(l2.dirEx, l2.dirEx, chartMetric);
      const w0Ex = fvSub(l1.originEx, l2.originEx);
      const dEx = metricDot(l1.dirEx, w0Ex, chartMetric);
      const eEx = metricDot(l2.dirEx, w0Ex, chartMetric);
      const denomEx = fSub(fMul(aEx, cEx), fMul(bEx, bEx));
      if (!fIsZero(denomEx)) {
        const sEx = fDiv(fSub(fMul(bEx, eEx), fMul(cEx, dEx)), denomEx);
        const tEx = fDiv(fSub(fMul(aEx, eEx), fMul(bEx, dEx)), denomEx);
        foot1ExVec = fvAdd(l1.originEx, vScaleFrac(sEx, l1.dirEx));
        foot2ExVec = fvAdd(l2.originEx, vScaleFrac(tEx, l2.dirEx));
        foot1F = fracVecToFloat(foot1ExVec);
        foot2F = fracVecToFloat(foot2ExVec);
      }
    }

    // If original explicit derived points existed at w.foot / w.second.foot, verify they still agree with c1 / c2
    const scale = Math.max(1, vLen(l1.dirF), vLen(l2.dirF));
    const foot1Id = w.foot_id ?? findMatchingOrigPointId(safeVec3(w.foot), origById);
    const foot2Id = w.second?.foot_id ?? findMatchingOrigPointId(safeVec3(w.second?.foot ?? w.from_point), origById);
    if (foot1Id) {
      const liveF1 = safeVec3(evalById.get(foot1Id)?.xyz);
      if (!liveF1 || vDist(liveF1, foot1F) > 1e-3 * scale) return undefined;
      const liveF1Ex = safeFracVec3(evalById.get(foot1Id)?.xyz);
      if (liveF1Ex) foot1ExVec = liveF1Ex;
    }
    if (foot2Id) {
      const liveF2 = safeVec3(evalById.get(foot2Id)?.xyz);
      if (!liveF2 || vDist(liveF2, foot2F) > 1e-3 * scale) return undefined;
      const liveF2Ex = safeFracVec3(evalById.get(foot2Id)?.xyz);
      if (liveF2Ex) foot2ExVec = liveF2Ex;
    }

    const v1F = vSub(foot2F, foot1F);
    const v2F = vSub(foot1F, foot2F);
    const orientAlongLine = (
      baseF: Vec3,
      dirF: Vec3,
      dirEx: FracVec3 | null,
      footF: Vec3,
      footEx: FracVec3 | null,
      uToId?: string,
    ): { uF: Vec3; uEx: FracVec3 | null } | null => {
      let uF = dirF;
      let uEx = dirEx;
      const uToObj = uToId ? evalById.get(uToId) : undefined;
      const uToF = safeVec3(uToObj?.xyz);
      if (uToF && vDist(uToF, footF) > 1e-5) {
        const diffF = vSub(uToF, footF);
        const uToEx = safeFracVec3(uToObj?.xyz);
        if (Math.abs(metricDotFloat(diffF, dirF, chartMetric)) > 1e-6) {
          uF = diffF;
          if (uToEx && footEx) uEx = fvSub(uToEx, footEx);
        } else if (vDot(diffF, dirF) < 0) {
          uF = vScale(dirF, -1);
          if (dirEx) uEx = vScaleFrac([-1n, 1n], dirEx);
        }
      } else {
        void baseF;
      }
      if (vLen(uF) <= 1e-7) return null;
      return { uF, uEx };
    };

    const o1 = orientAlongLine(l1.originF, l1.dirF, l1.dirEx, foot1F, foot1ExVec, w.marker?.u_to);
    const o2 = orientAlongLine(l2.originF, l2.dirF, l2.dirEx, foot2F, foot2ExVec, w.second?.marker?.u_to);
    if (!o1 || !o2) return undefined;

    const v1Ex = foot1ExVec && foot2ExVec ? fvSub(foot2ExVec, foot1ExVec) : null;
    const v2Ex = foot1ExVec && foot2ExVec ? fvSub(foot1ExVec, foot2ExVec) : null;
    const n1 = Math.sqrt(Math.max(1e-12, metricDotFloat(o1.uF, o1.uF, chartMetric) * metricDotFloat(v1F, v1F, chartMetric)));
    const n2 = Math.sqrt(Math.max(1e-12, metricDotFloat(o2.uF, o2.uF, chartMetric) * metricDotFloat(v2F, v2F, chartMetric)));
    if (Math.abs(metricDotFloat(o1.uF, v1F, chartMetric)) / n1 > 1e-3) return undefined;
    if (Math.abs(metricDotFloat(o2.uF, v2F, chartMetric)) / n2 > 1e-3) return undefined;
    if (o1.uEx && v1Ex && !fIsZero(metricDot(o1.uEx, v1Ex, chartMetric))) return undefined;
    if (o2.uEx && v2Ex && !fIsZero(metricDot(o2.uEx, v2Ex, chartMetric))) return undefined;

    const nextFoot1Exact = foot1ExVec ? fracVecToExact(foot1ExVec) : vec3ToExact(foot1F);
    const nextFoot2Exact = foot2ExVec ? fracVecToExact(foot2ExVec) : vec3ToExact(foot2F);
    return {
      ...w,
      foot: nextFoot1Exact,
      ...(w.from_point ? { from_point: nextFoot2Exact } : {}),
      marker: {
        ...w.marker,
        u: o1.uEx ? fracVecToExact(o1.uEx) : vec3ToExact(o1.uF),
        v: v1Ex ? fracVecToExact(v1Ex) : vec3ToExact(v1F),
      },
      ...(w.second
        ? {
            second: {
              ...w.second,
              foot: nextFoot2Exact,
              marker: {
                ...w.second.marker,
                u: o2.uEx ? fracVecToExact(o2.uEx) : vec3ToExact(o2.uF),
                v: v2Ex ? fracVecToExact(v2Ex) : vec3ToExact(v2F),
              },
            },
          }
        : {}),
    };
  }

  const onObj = w.on ? evalById.get(w.on) : undefined;
  const isPlaneRelation =
    onObj?.type === "plane3"
    || w.relation === "line_perpendicular_plane"
    || w.relation === "line_perp_plane"
    || Boolean(w.plane_directions && w.plane_directions.length >= 2)
    || Boolean(w.plane_vertex_ids && w.plane_vertex_ids.length >= 3);

  const fromId = w.from && evalById.get(w.from)?.type === "point3" ? w.from : null;
  const fromObj = fromId ? evalById.get(fromId) : undefined;
  const fromF = safeVec3(fromObj?.xyz) ?? fallbackFrom ?? null;
  const fromEx = safeFracVec3(fromObj?.xyz) ?? (fallbackFrom ? safeFracVec3(vec3ToExact(fallbackFrom)) : null);

  const resolvedFootId = w.foot_id ?? findMatchingOrigPointId(safeVec3(w.foot), origById);
  const footObj = resolvedFootId ? evalById.get(resolvedFootId) : undefined;
  // A foot known only by its coordinates is not a point of the scene: project again on the moved plane.
  const planeP0 = onObj?.type === "plane3" ? safeFracVec3(onObj.point) : null;
  const planeN = onObj?.type === "plane3" ? safeFracVec3(onObj.normal) : null;
  const projectedFoot = !footObj && !fallbackFoot && fromEx && planeP0 && planeN
    ? projectPointOntoPlaneFrac(fromEx, planeP0, planeN, chartMetric)
    : null;
  const footEx = safeFracVec3(footObj?.xyz) ?? projectedFoot ?? (fallbackFoot ? safeFracVec3(vec3ToExact(fallbackFoot)) : null);
  const footF = safeVec3(footObj?.xyz) ?? (projectedFoot ? fracVecToFloat(projectedFoot) : fallbackFoot ?? null);
  if (!fromF || !footF || vDist(fromF, footF) <= 1e-5) return undefined;

  const vF = vSub(fromF, footF);
  const vEx = fromEx && footEx ? fvSub(fromEx, footEx) : null;

  if (isPlaneRelation) {
    const planeSpec = resolvePlaneSpanFromWitness(w, evalById);
    if (!planeSpec) return undefined;
    // Foot must lie on plane and drop vector must be orthogonal to all spanning vectors of the plane
    const scale = Math.max(1, vLen(vF), ...planeSpec.spanF.map(vLen));
    const footPlaneErr = Math.abs(vDot(vSub(footF, planeSpec.p0F), planeSpec.nF)) / Math.max(1e-9, vLen(planeSpec.nF));
    if (footPlaneErr > 1e-3 * scale) return undefined;
    const vNormSq = metricDotFloat(vF, vF, chartMetric);
    for (const sp of planeSpec.spanF) {
      const denom = Math.sqrt(Math.max(1e-12, vNormSq * metricDotFloat(sp, sp, chartMetric)));
      if (Math.abs(metricDotFloat(vF, sp, chartMetric)) / denom > 1e-3) {
        return undefined;
      }
    }
    if (vEx && planeSpec.spanEx.length >= 1) {
      for (const spEx of planeSpec.spanEx) {
        if (!fIsZero(metricDot(vEx, spEx, chartMetric))) return undefined;
      }
    }

    let uF: Vec3 | null = null;
    let uEx: FracVec3 | null = null;
    const uToObj = w.marker?.u_to ? evalById.get(w.marker.u_to) : undefined;
    const uToF = safeVec3(uToObj?.xyz);
    if (uToF && vDist(uToF, footF) > 1e-5) {
      const candF = vSub(uToF, footF);
      const denom = Math.sqrt(Math.max(1e-12, vNormSq * metricDotFloat(candF, candF, chartMetric)));
      if (Math.abs(metricDotFloat(vF, candF, chartMetric)) / denom <= 1e-3) {
        const uToEx = safeFracVec3(uToObj?.xyz);
        if (!vEx || !uToEx || !footEx || fIsZero(metricDot(vEx, fvSub(uToEx, footEx), chartMetric))) {
          uF = candF;
          if (uToEx && footEx) uEx = fvSub(uToEx, footEx);
        }
      }
    }
    if (!uF) {
      uF = planeSpec.spanF[0] ?? null;
      uEx = planeSpec.spanEx[0] ?? null;
      if (!chartMetric && uF && vDot(uF, vSub(footF, planeSpec.p0F)) < 0 && planeSpec.spanF.length > 1) {
        void 0;
      }
    }
    if (!uF || vLen(uF) <= 1e-7) return undefined;
    if (vEx && uEx && !fIsZero(metricDot(uEx, vEx, chartMetric))) return undefined;

    const lineDir = orig.type === "segment3"
      ? (() => {
          const epIds = (orig.endpoint_ids?.length === 2 ? orig.endpoint_ids : orig.depends ?? [])
            .filter((d) => evalById.get(d)?.type === "point3");
          if (epIds.length >= 2) {
            const pa = safeFracVec3(evalById.get(epIds[0]!)?.xyz);
            const pb = safeFracVec3(evalById.get(epIds[1]!)?.xyz);
            if (pa && pb && !vIsZero(fvSub(pb, pa))) return fracVecToExact(fvSub(pb, pa));
          }
          return vEx ? fracVecToExact(vEx) : vec3ToExact(vF);
        })()
      : undefined;

    return {
      ...w,
      foot: footEx ? fracVecToExact(footEx) : vec3ToExact(footF),
      ...(w.line_direction && lineDir ? { line_direction: lineDir } : {}),
      ...(w.plane_directions
        ? {
            plane_directions:
              planeSpec.spanEx.length >= 2
                ? planeSpec.spanEx.slice(0, 2).map(fracVecToExact)
                : planeSpec.spanF.slice(0, 2).map((s) => vec3ToExact(s)),
          }
        : {}),
      marker: {
        ...w.marker,
        u: uEx ? fracVecToExact(uEx) : vec3ToExact(uF),
        v: vEx ? fracVecToExact(vEx) : vec3ToExact(vF),
      },
    } as NonNullable<SceneObject["perpendicular_witness"]>;
  }

  // line_perpendicular_line
  const carrierObj = w.on ? evalById.get(w.on) : undefined;
  const carrier = safeLinearSpec(carrierObj, evalById);
  if (!carrier) return undefined;
  const carNorm = vNorm(carrier.dirF);
  if (!carNorm) return undefined;
  const scale = Math.max(1, vLen(vF), vLen(carrier.dirF));
  const distToLine = vLen(vCross(vSub(footF, carrier.originF), carNorm));
  if (distToLine > 1e-3 * scale) return undefined;
  const denom = Math.sqrt(Math.max(1e-12, metricDotFloat(vF, vF, chartMetric) * metricDotFloat(carrier.dirF, carrier.dirF, chartMetric)));
  if (Math.abs(metricDotFloat(vF, carrier.dirF, chartMetric)) / denom > 1e-3) return undefined;

  let uF = carrier.dirF;
  let uEx = carrier.dirEx;
  const uToObj = w.marker?.u_to ? evalById.get(w.marker.u_to) : undefined;
  const uToF = safeVec3(uToObj?.xyz);
  if (uToF && vDist(uToF, footF) > 1e-5) {
    const diffF = vSub(uToF, footF);
    const uToEx = safeFracVec3(uToObj?.xyz);
    if (vDot(diffF, carrier.dirF) < 0) {
      uF = vScale(carrier.dirF, -1);
      if (carrier.dirEx) uEx = vScaleFrac([-1n, 1n], carrier.dirEx);
    }
    if (uToEx && footEx && !vIsZero(fvSub(uToEx, footEx)) && vParallel(fvSub(uToEx, footEx), carrier.dirEx ?? fvSub(uToEx, footEx))) {
      uF = diffF;
      uEx = fvSub(uToEx, footEx);
    }
  }
  if (vEx && uEx && !fIsZero(metricDot(uEx, vEx, chartMetric))) return undefined;

  return {
    ...w,
    foot: footEx ? fracVecToExact(footEx) : vec3ToExact(footF),
    marker: {
      ...w.marker,
      u: uEx ? fracVecToExact(uEx) : vec3ToExact(uF),
      v: vEx ? fracVecToExact(vEx) : vec3ToExact(vF),
    },
  };
}

function planePlaneIntersect(
  p1: Vec3,
  n1Raw: Vec3,
  p2: Vec3,
  n2Raw: Vec3,
  exact1?: { point: FracVec3; normal: FracVec3 } | null,
  exact2?: { point: FracVec3; normal: FracVec3 } | null,
): { point: ExactVec3; direction: ExactVec3; pointF: Vec3; directionF: Vec3 } | null {
  if (exact1 && exact2) {
    const dirEx = fvCross(exact1.normal, exact2.normal);
    const dLenSqEx = plainDotFrac(dirEx, dirEx);
    if (!fIsZero(dLenSqEx)) {
      const d1Ex = plainDotFrac(exact1.normal, exact1.point);
      const d2Ex = plainDotFrac(exact2.normal, exact2.point);
      const numVec = fvCross(
        fvSub(vScaleFrac(d1Ex, exact2.normal), vScaleFrac(d2Ex, exact1.normal)),
        dirEx,
      );
      const invLenSq: Frac = fDiv([1n, 1n], dLenSqEx);
      const ptEx = vScaleFrac(invLenSq, numVec);
      return {
        point: fracVecToExact(ptEx),
        direction: fracVecToExact(dirEx),
        pointF: fracVecToFloat(ptEx),
        directionF: fracVecToFloat(dirEx),
      };
    }
  }
  const n1 = vNorm(n1Raw);
  const n2 = vNorm(n2Raw);
  if (!n1 || !n2) return null;
  const dir = vCross(n1, n2);
  const dLenSq = vDot(dir, dir);
  if (!(dLenSq > 1e-8)) return null;
  const d1 = vDot(n1, p1);
  const d2 = vDot(n2, p2);
  const term1 = vCross(vSub(vScale(n2, d1), vScale(n1, d2)), dir);
  const pt = vScale(term1, 1 / dLenSq);
  if (!Number.isFinite(pt[0]) || !Number.isFinite(pt[1]) || !Number.isFinite(pt[2])) return null;
  return { point: vec3ToExact(pt), direction: vec3ToExact(dir), pointF: pt, directionF: dir };
}

/**
 * Evaluates a mutated Scene3D immutably from `baseRawScene` + `overrides` using the compiled
 * WeakMap DAG plan and dirty-subgraph propagation.
 * Fail-closed: returns `{ ok: false, reason }` if any constraint becomes invalid or degenerate.
 */
export function evaluateExplorationScene(
  baseRawScene: Scene3D,
  overrides: ExplorationOverrides,
): ExplorationEvalResult {
  const plan = compileExplorationPlan(baseRawScene);
  if (!plan.validBase) {
    return { ok: false, reason: "invalid_base_scene" };
  }
  if (isExplorationOverridesEmpty(overrides)) {
    return { ok: true, scene: baseRawScene, dirtyIds: new Set() };
  }

  const { capabilities, origById, topoOrder, origTParams, origTRationals, solidDescriptors, curvedDescriptors, pointHostPlaneId } = plan;

  // Validate all override values upfront for NaN / Infinity
  for (const val of Object.values(overrides)) {
    if (typeof val === "number") {
      if (!Number.isFinite(val)) return { ok: false, reason: "non_finite_override" };
    } else if (Array.isArray(val)) {
      if (val.length !== 3 || !val.every(Number.isFinite)) return { ok: false, reason: "non_finite_override_vec" };
    } else {
      return { ok: false, reason: "invalid_override_type" };
    }
  }

  // Resolve delegated overrides & verify unsupported/non-editable guards
  const resolvedOverrides: Record<string, number | Vec3> = {};
  for (const [k, val] of Object.entries(overrides)) {
    const cap = capabilities.get(k);
    if (!cap) return { ok: false, reason: `unknown_object_${k}` };
    if (cap.mode === "selection_only") {
      return { ok: false, reason: cap.reason || `non_editable_${k}` };
    }
    if (cap.mode === "translate_plane_normal" && cap.delegatePointId) {
      resolvedOverrides[cap.delegatePointId] = val;
    } else {
      resolvedOverrides[k] = val;
    }
  }

  const evalById = new Map<string, SceneObject>(origById);
  const dirtyIds = new Set<string>(Object.keys(resolvedOverrides));
  const syntheticPointOverrides = new Map<string, Vec3>();
  const syntheticPlaneOverrides = new Map<string, { point: Vec3; normal: Vec3 }>();
  const outOfEdgePointIds = new Set<string>();

  // ── A) Pre-pass: Coupled Solid Resize (uniform_base / uniform_cube / rect_leg / tri_right_leg / prism_base / prism height)
  const solidVertexWorking = new Map<string, Vec3>();
  for (const [k, val] of Object.entries(resolvedOverrides)) {
    const cap = capabilities.get(k);
    if (!cap || cap.mode !== "scale_solid_dimension" || typeof val !== "number") continue;
    if (cap.scaleKind !== "uniform_base" && cap.scaleKind !== "uniform_cube") continue;
    const clampedV = Math.max(cap.minVal, Math.min(cap.maxVal, val));
    if (!Number.isFinite(clampedV) || !(cap.initialValue > 1e-6)) {
      return { ok: false, reason: `degenerate_solid_scale_${k}` };
    }
    const ratio = clampedV / cap.initialValue;
    // Detect prism hUnit if extraMemberIds present
    let hUnitForExtras: Vec3 | null = null;
    if (cap.extraMemberIds && cap.extraMemberIds.length > 0) {
      for (const sd of solidDescriptors.values()) {
        if (sd.kind !== "pyramid" && sd.baseIds.includes(k)) {
          hUnitForExtras = sd.hUnit;
          break;
        }
      }
    }
    for (const mid of cap.memberIds) {
      const mOrig = safeVec3(origById.get(mid)?.xyz);
      if (!mOrig) continue;
      solidVertexWorking.set(mid, vAdd(cap.anchor, vScale(vSub(mOrig, cap.anchor), ratio)));
    }
    if (cap.extraMemberIds && hUnitForExtras) {
      for (const mid of cap.extraMemberIds) {
        const mOrig = safeVec3(origById.get(mid)?.xyz);
        if (!mOrig) continue;
        const rel = vSub(mOrig, cap.anchor);
        const hComp = vScale(hUnitForExtras, vDot(rel, hUnitForExtras));
        const horiz = vSub(rel, hComp);
        solidVertexWorking.set(mid, vAdd(cap.anchor, vAdd(hComp, vScale(horiz, ratio))));
      }
    }
  }

  for (const [k, val] of Object.entries(resolvedOverrides)) {
    const cap = capabilities.get(k);
    if (!cap || cap.mode !== "scale_solid_dimension" || typeof val !== "number") continue;
    if (cap.scaleKind !== "rect_leg" && cap.scaleKind !== "tri_right_leg" && cap.scaleKind !== "prism_base") continue;
    const clampedV = Math.max(cap.minVal, Math.min(cap.maxVal, val));
    if (!Number.isFinite(clampedV)) return { ok: false, reason: `degenerate_solid_leg_${k}` };
    const delta = vScale(cap.axisUnit, clampedV - cap.initialValue);
    for (const mid of cap.memberIds) {
      const cur = solidVertexWorking.get(mid) ?? safeVec3(origById.get(mid)?.xyz);
      if (!cur) continue;
      solidVertexWorking.set(mid, vAdd(cur, delta));
    }
  }

  for (const [k, val] of Object.entries(resolvedOverrides)) {
    const cap = capabilities.get(k);
    if (!cap || cap.mode !== "slide_prism_height" || typeof val !== "number") continue;
    const clampedH = Math.max(cap.minVal, Math.min(cap.maxVal, val));
    if (!Number.isFinite(clampedH)) return { ok: false, reason: `degenerate_prism_height_${k}` };
    const deltaH = vScale(cap.axisUnit, clampedH - cap.initialValue);
    for (const tid of cap.topMemberIds) {
      const cur = solidVertexWorking.get(tid) ?? safeVec3(origById.get(tid)?.xyz);
      if (!cur) continue;
      solidVertexWorking.set(tid, vAdd(cur, deltaH));
    }
  }

  for (const [vid, pos] of solidVertexWorking.entries()) {
    syntheticPointOverrides.set(vid, pos);
    dirtyIds.add(vid);
  }

  // ── B) Pre-pass: Curved Solids (Sphere Center + Radius + Secant Plane + Tangent Plane, Cone, Right Cylinder)
  for (const desc of curvedDescriptors.values()) {
    if (!desc.supported) continue;

    if (desc.kind === "ball") {
      let nextCenter = desc.centerPt;
      let nextRadius = desc.radius0;
      let centerMoved = false;
      let radiusChanged = false;

      if (desc.centerId && Array.isArray(resolvedOverrides[desc.centerId])) {
        const rawCenter = resolvedOverrides[desc.centerId] as Vec3;
        const cCap = capabilities.get(desc.centerId);
        if (cCap && cCap.mode === "translate_sphere_center") {
          const projected = projectPointToPlane(rawCenter, cCap.planePoint, cCap.planeNormal);
          const off = vSub(projected, cCap.initialPoint);
          const dist = vLen(off);
          nextCenter = dist > cCap.maxRadius ? vAdd(cCap.initialPoint, vScale(off, cCap.maxRadius / dist)) : projected;
          centerMoved = vDist(nextCenter, desc.centerPt) > 1e-7;
        }
      }

      for (const rid of desc.rimMemberIds) {
        const val = resolvedOverrides[rid];
        if (typeof val === "number") {
          const rCap = capabilities.get(rid);
          if (rCap && rCap.mode === "scale_curved_radius") {
            const clampedR = Math.max(rCap.minVal, Math.min(rCap.maxVal, val));
            if (!(clampedR > 1e-4)) return { ok: false, reason: `degenerate_radius_${rid}` };
            nextRadius = clampedR;
            radiusChanged = Math.abs(nextRadius - desc.radius0) > 1e-7;
          }
        }
      }

      if (centerMoved || radiusChanged) {
        if (centerMoved && desc.centerId) {
          syntheticPointOverrides.set(desc.centerId, nextCenter);
          dirtyIds.add(desc.centerId);
        }

        // Track rim delta for tangent plane propagation
        let primaryRimDelta: Vec3 | null = null;
        for (const rid of desc.rimMemberIds) {
          const rOrig = safeVec3(origById.get(rid)?.xyz);
          if (!rOrig) continue;
          const rDir = vNorm(vSub(rOrig, desc.centerPt));
          if (!rDir) continue;
          const nextRim = vAdd(nextCenter, vScale(rDir, nextRadius));
          syntheticPointOverrides.set(rid, nextRim);
          dirtyIds.add(rid);
          if (!primaryRimDelta) primaryRimDelta = vSub(nextRim, rOrig);
        }

        // Shift free points lying on a tangent plane (when not directly overridden; overridden ones project onto live plane)
        if (primaryRimDelta && desc.tangentPlaneIds.length > 0) {
          for (const tPid of desc.tangentFreePointIds) {
            if (resolvedOverrides[tPid] !== undefined) {
              dirtyIds.add(tPid);
              continue;
            }
            const tOrig = safeVec3(origById.get(tPid)?.xyz);
            if (!tOrig) continue;
            syntheticPointOverrides.set(tPid, vAdd(tOrig, primaryRimDelta));
            dirtyIds.add(tPid);
          }
        }

        // Reconcile any secant plane & its free circle points with new sphere center/radius
        for (const spId of desc.secantPlaneIds) {
          const secInfo = plan.sphereSecantInfoByPlane.get(spId);
          if (!secInfo) continue;
          const planeOverride = resolvedOverrides[spId];
          const d0 = typeof planeOverride === "number" ? planeOverride : secInfo.offset0;
          const curPlanePt =
            typeof planeOverride === "number"
              ? vAdd(desc.centerPt, vScale(secInfo.axisUnit, d0))
              : secInfo.anchor;
          const newFoot = projectPointToPlane(nextCenter, curPlanePt, secInfo.axisUnit);
          const distFromCenter = vDist(newFoot, nextCenter);
          const newRSq = nextRadius * nextRadius - distFromCenter * distFromCenter;
          if (!(newRSq > 1e-4)) {
            return { ok: false, reason: `degenerate_secant_circle_${spId}` };
          }
          const newR = Math.sqrt(newRSq);
          for (const fid of secInfo.freeCirclePointIds) {
            const oldV = safeVec3(origById.get(fid)?.xyz);
            if (!oldV) return { ok: false, reason: "missing_circle_point" };
            const rel = vSub(oldV, secInfo.anchor);
            const planar = vSub(rel, vScale(secInfo.axisUnit, vDot(rel, secInfo.axisUnit)));
            const dir = vNorm(planar);
            if (!dir) return { ok: false, reason: "degenerate_circle_point_dir" };
            syntheticPointOverrides.set(fid, vAdd(newFoot, vScale(dir, newR)));
            dirtyIds.add(fid);
          }
        }
        dirtyIds.add(desc.id);
      }
      continue;
    }

    if ((desc.kind === "cone" || desc.kind === "cylinder") && desc.axisUnit) {
      let nextHeight = desc.height0;
      let nextRadius = desc.radius0;
      let changed = false;

      if (desc.topId && typeof resolvedOverrides[desc.topId] === "number") {
        const hCap = capabilities.get(desc.topId);
        const rawH = resolvedOverrides[desc.topId] as number;
        if (hCap && hCap.mode === "slide_curved_height") {
          nextHeight = Math.max(hCap.minVal, Math.min(hCap.maxVal, rawH));
          if (!(nextHeight > 1e-3)) return { ok: false, reason: `degenerate_curved_height_${desc.id}` };
          changed = true;
        }
      }
      for (const rid of desc.rimMemberIds) {
        if (typeof resolvedOverrides[rid] === "number") {
          const rCap = capabilities.get(rid);
          const rawR = resolvedOverrides[rid] as number;
          if (rCap && rCap.mode === "scale_curved_radius") {
            nextRadius = Math.max(rCap.minVal, Math.min(rCap.maxVal, rawR));
            if (!(nextRadius > 1e-3)) return { ok: false, reason: `degenerate_curved_radius_${desc.id}` };
            changed = true;
          }
        }
      }

      if (changed) {
        if (desc.topId) {
          syntheticPointOverrides.set(desc.topId, vAdd(desc.centerPt, vScale(desc.axisUnit, nextHeight)));
          dirtyIds.add(desc.topId);
        }
        for (const rid of desc.rimMemberIds) {
          const rOrig = safeVec3(origById.get(rid)?.xyz);
          if (!rOrig) continue;
          const rDir = vNorm(vSub(rOrig, desc.centerPt));
          if (!rDir) continue;
          syntheticPointOverrides.set(rid, vAdd(desc.centerPt, vScale(rDir, nextRadius)));
          dirtyIds.add(rid);
        }
        dirtyIds.add(desc.id);
      }
    }
  }

  // ── C) Pre-pass: Direct Sphere-Secant Plane Translation (both 3-point & equation-defined planes)
  for (const [planeId, val] of Object.entries(resolvedOverrides)) {
    const planeObj = origById.get(planeId);
    if (!planeObj || planeObj.type !== "plane3" || typeof val !== "number") continue;
    const cap = capabilities.get(planeId);
    if (!cap || cap.mode !== "translate_plane_normal" || cap.delegatePointId) continue;
    const secInfo = plan.sphereSecantInfoByPlane.get(planeId);
    if (!secInfo) {
      return { ok: false, reason: "unsupported_plane_translation" };
    }
    const ballDesc = curvedDescriptors.get(secInfo.ballId);
    const liveCenter =
      (ballDesc?.centerId ? syntheticPointOverrides.get(ballDesc.centerId) : undefined) ?? secInfo.center;
    const liveRadius = (() => {
      if (ballDesc?.rimMemberIds.length) {
        const firstRim = syntheticPointOverrides.get(ballDesc.rimMemberIds[0]!);
        if (firstRim) return vDist(firstRim, liveCenter);
      }
      return secInfo.radius;
    })();
    if (!(Math.abs(val) < liveRadius - 1e-3)) {
      return { ok: false, reason: "degenerate_secant_circle" };
    }
    const clampedD = Math.max(cap.minVal, Math.min(cap.maxVal, val));
    if (!Number.isFinite(clampedD)) return { ok: false, reason: "non_finite_plane_offset" };
    const newCenter = vAdd(liveCenter, vScale(secInfo.axisUnit, clampedD));
    const newRSq = liveRadius * liveRadius - clampedD * clampedD;
    if (!(newRSq > 1e-4)) return { ok: false, reason: "degenerate_secant_circle" };
    const newR = Math.sqrt(newRSq);

    if (secInfo.isEquationPlane) {
      const oldN = safeVec3(planeObj.normal) ?? secInfo.axisUnit;
      syntheticPlaneOverrides.set(planeId, { point: newCenter, normal: oldN });
      dirtyIds.add(planeId);
    } else {
      for (const fid of secInfo.freeCirclePointIds) {
        const fObj = origById.get(fid);
        const oldV = fObj ? safeVec3(fObj.xyz) : null;
        if (!oldV) return { ok: false, reason: "missing_circle_point" };
        const rel = vSub(oldV, secInfo.anchor);
        const planar = vSub(rel, vScale(secInfo.axisUnit, vDot(rel, secInfo.axisUnit)));
        const dir = vNorm(planar);
        if (!dir) return { ok: false, reason: "degenerate_circle_point_dir" };
        syntheticPointOverrides.set(fid, vAdd(newCenter, vScale(dir, newR)));
        dirtyIds.add(fid);
      }
    }
  }

  const getPt = (id: string): Vec3 | null => {
    const o = evalById.get(id);
    return o?.type === "point3" ? safeVec3(o.xyz) : null;
  };

  // Propagate dirty flags strictly forward through the DAG, evaluate only dirty nodes
  for (const id of topoOrder) {
    const orig = origById.get(id);
    if (!orig) continue;
    const cap = capabilities.get(id);
    const directVal = resolvedOverrides[id];
    const hasUpstreamDirty =
      (orig.depends ?? []).some((d) => dirtyIds.has(d))
      || (orig.endpoint_ids ?? []).some((d) => dirtyIds.has(d))
      || (pointHostPlaneId.has(id) && dirtyIds.has(pointHostPlaneId.get(id)!));

    if (!dirtyIds.has(id) && !hasUpstreamDirty && !syntheticPointOverrides.has(id) && !syntheticPlaneOverrides.has(id)) {
      continue;
    }

    if (orig.type === "point3") {
      let nextPos: Vec3 | null = null;
      let nextExactPos: ExactVec3 | null = null;
      let isOutOfEdgeSectionPt = false;
      let variantMovedOffMidpoint = false;

      if (syntheticPointOverrides.has(id)) {
        nextPos = syntheticPointOverrides.get(id)!;
      } else if (orig.origin === "free" && directVal !== undefined && cap && cap.mode !== "selection_only") {
        if (cap.mode === "slide_along_altitude" && typeof directVal === "number") {
          const h = Math.max(cap.minVal, Math.min(cap.maxVal, directVal));
          nextPos = vAdd(cap.foot, vScale(cap.axisUnit, h));
        } else if (cap.mode === "slide_along_axis" && typeof directVal === "number") {
          const d = Math.max(cap.minVal, Math.min(cap.maxVal, directVal));
          nextPos = vScale(cap.axisUnit, d);
        } else if (cap.mode === "drag_on_plane" && Array.isArray(directVal)) {
          const hostId = pointHostPlaneId.get(id);
          const hostPlane = hostId ? evalById.get(hostId) : undefined;
          const livePlanePt = (hostPlane?.point ? safeVec3(hostPlane.point) : null) ?? cap.planePoint;
          const livePlaneNormRaw = (hostPlane?.normal ? safeVec3(hostPlane.normal) : null) ?? cap.planeNormal;
          const livePlaneNorm = vNorm(livePlaneNormRaw) ?? cap.planeNormal;
          const raw = projectPointToPlane(directVal, livePlanePt, livePlaneNorm);
          const off = vSub(raw, projectPointToPlane(cap.initialPoint, livePlanePt, livePlaneNorm));
          const dist = vLen(off);
          const centerOnPlane = projectPointToPlane(cap.initialPoint, livePlanePt, livePlaneNorm);
          nextPos = dist > cap.maxRadius
            ? vAdd(centerOnPlane, vScale(off, cap.maxRadius / dist))
            : raw;
        }
      } else if (orig.origin === "derived") {
        if (hasOpToken(orig, "midpoint") || hasOpToken(orig, "ratio") || hasOpToken(orig, "on_segment") || hasOpToken(orig, "divide_segment")) {
          const ptDepIds = (orig.depends ?? []).filter((d) => evalById.get(d)?.type === "point3");
          if (ptDepIds.length === 2) {
            const p1Raw = evalById.get(ptDepIds[0]!)?.xyz;
            const p2Raw = evalById.get(ptDepIds[1]!)?.xyz;
            const p1 = getPt(ptDepIds[0]!);
            const p2 = getPt(ptDepIds[1]!);
            if (!p1 || !p2 || vDist(p1, p2) <= 1e-5) {
              return { ok: false, reason: `degenerate_segment_${id}` };
            }
            const origT = origTParams.get(id) ?? 0.5;
            const tRaw = typeof directVal === "number"
              ? Math.max(0.08, Math.min(0.92, directVal))
              : origT;
            if (typeof directVal === "number" && Math.abs(tRaw - 0.5) > 1e-3 && hasOpToken(orig, "midpoint")) {
              variantMovedOffMidpoint = true;
            }
            const p1Ex = safeFracVec3(p1Raw);
            const p2Ex = safeFracVec3(p2Raw);
            const tEx = typeof directVal === "number"
              ? tryParseStrictFrac(numToExact(tRaw, 1000))
              : (origTRationals.get(id) ?? (hasOpToken(orig, "midpoint") ? ([1n, 2n] as Frac) : null));
            if (p1Ex && p2Ex && tEx) {
              const exPt = fvAdd(p1Ex, vScaleFrac(tEx, fvSub(p2Ex, p1Ex)));
              nextExactPos = fracVecToExact(exPt);
              nextPos = fracVecToFloat(exPt);
            } else {
              nextPos = vAdd(p1, vScale(vSub(p2, p1), tRaw));
            }
          }
        } else if (hasOpToken(orig, "project_onto")) {
          const deps = orig.depends ?? [];
          const srcPtObj = deps.map((d) => evalById.get(d)).find((o) => o?.type === "point3");
          const targetObj = deps.map((d) => evalById.get(d)).find((o) => o && (o.type === "plane3" || o.type === "line3"));
          const srcPt = srcPtObj ? safeVec3(srcPtObj.xyz) : null;
          if (!srcPt || !targetObj) return { ok: false, reason: `invalid_project_${id}` };
          const srcEx = safeFracVec3(srcPtObj?.xyz);
          if (targetObj.type === "plane3") {
            const plPt = safeVec3(targetObj.point);
            const plNorm = safeVec3(targetObj.normal);
            const nUnit = plNorm ? vNorm(plNorm) : null;
            if (!plPt || !nUnit) return { ok: false, reason: `invalid_plane_${targetObj.id}` };
            const plPtEx = safeFracVec3(targetObj.point);
            const plNormEx = safeFracVec3(targetObj.normal);
            const exProj = srcEx && plPtEx && plNormEx
              ? projectPointOntoPlaneFrac(srcEx, plPtEx, plNormEx, baseRawScene.chart_metric)
              : null;
            if (exProj) {
              nextExactPos = fracVecToExact(exProj);
              nextPos = fracVecToFloat(exProj);
            } else {
              nextPos = projectPointToPlane(srcPt, plPt, nUnit);
            }
          } else {
            const linSpec = safeLinearSpec(targetObj, evalById);
            const dUnit = linSpec ? vNorm(linSpec.dirF) : null;
            if (!linSpec || !dUnit) return { ok: false, reason: `invalid_line_${targetObj.id}` };
            const exProj = srcEx && linSpec.originEx && linSpec.dirEx
              ? projectPointOntoLineFrac(srcEx, linSpec.originEx, linSpec.dirEx, baseRawScene.chart_metric)
              : null;
            if (exProj) {
              nextExactPos = fracVecToExact(exProj);
              nextPos = fracVecToFloat(exProj);
            } else {
              nextPos = projectPointToLine(srcPt, linSpec.originF, dUnit);
            }
          }
        } else if (hasOpToken(orig, "intersect_line_plane")) {
          const deps = orig.depends ?? [];
          const lineObj = deps.map((d) => evalById.get(d)).find((o) => o?.type === "line3");
          const planeObj = deps.map((d) => evalById.get(d)).find((o) => o?.type === "plane3");
          const linSpec = safeLinearSpec(lineObj, evalById);
          const pPt = planeObj ? safeVec3(planeObj.point) : null;
          const pNorm = planeObj ? safeVec3(planeObj.normal) : null;
          if (!linSpec || !pPt || !pNorm) return { ok: false, reason: `invalid_ilp_${id}` };
          const pPtEx = safeFracVec3(planeObj?.point);
          const pNormEx = safeFracVec3(planeObj?.normal);
          const exHit = linSpec.originEx && linSpec.dirEx && pPtEx && pNormEx
            ? linePlaneIntersectFrac(linSpec.originEx, linSpec.dirEx, pPtEx, pNormEx)
            : null;
          const rawHit = exHit ? fracVecToFloat(exHit) : linePlaneIntersect(linSpec.originF, linSpec.dirF, pPt, pNorm);
          const rawHitExact = exHit ? fracVecToExact(exHit) : (rawHit ? vec3ToExact(rawHit) : null);
          const secEdgeInfo = plan.sectionEdgePointToSolidPlane.get(id);
          if (secEdgeInfo) {
            const v1 = getPt(secEdgeInfo.v1Id);
            const v2 = getPt(secEdgeInfo.v2Id);
            if (!rawHit || !v1 || !v2) {
              isOutOfEdgeSectionPt = true;
              nextPos = safeVec3(orig.xyz) ?? v1 ?? [0, 0, 0];
            } else {
              const edgeVec = vSub(v2, v1);
              const eLenSq = vDot(edgeVec, edgeVec);
              const tEdge = eLenSq > 1e-8 ? vDot(vSub(rawHit, v1), edgeVec) / eLenSq : -1;
              if (tEdge < -1e-4 || tEdge > 1 + 1e-4) {
                isOutOfEdgeSectionPt = true;
                nextPos = rawHit;
                nextExactPos = rawHitExact;
              } else {
                nextPos = rawHit;
                nextExactPos = rawHitExact;
              }
            }
          } else {
            nextPos = rawHit;
            nextExactPos = rawHitExact;
          }
        } else if (hasOpToken(orig, "intersect_line_line")) {
          const lines = (orig.depends ?? [])
            .map((d) => evalById.get(d))
            .filter((o): o is SceneObject => Boolean(o && o.type === "line3"));
          if (lines.length === 2) {
            const l0 = safeLinearSpec(lines[0]!, evalById);
            const l1 = safeLinearSpec(lines[1]!, evalById);
            if (l0 && l1) {
              const nF = vCross(l0.dirF, l1.dirF);
              const nLen = vLen(nF);
              if (nLen <= 1e-7) return { ok: false, reason: `parallel_lines_${id}` };
              const skewDist = Math.abs(vDot(vSub(l1.originF, l0.originF), nF)) / nLen;
              if (skewDist > COPLANAR_EPS) {
                return { ok: false, reason: `skew_lines_${id}` };
              }
              if (l0.originEx && l0.dirEx && l1.originEx && l1.dirEx) {
                const nEx = fvCross(l0.dirEx, l1.dirEx);
                const nSqEx = plainDotFrac(nEx, nEx);
                if (!fIsZero(nSqEx) && fIsZero(plainDotFrac(fvSub(l1.originEx, l0.originEx), nEx))) {
                  const tEx = fDiv(plainDotFrac(fvCross(fvSub(l1.originEx, l0.originEx), l1.dirEx), nEx), nSqEx);
                  const ptEx = fvAdd(l0.originEx, vScaleFrac(tEx, l0.dirEx));
                  nextExactPos = fracVecToExact(ptEx);
                  nextPos = fracVecToFloat(ptEx);
                }
              }
              if (!nextPos) {
                const t = vDot(vCross(vSub(l1.originF, l0.originF), l1.dirF), nF) / (nLen * nLen);
                nextPos = vAdd(l0.originF, vScale(l0.dirF, t));
              }
            }
          }
        } else if (hasOpToken(orig, "centroid")) {
          const ptIds = (orig.depends ?? []).filter((d) => evalById.get(d)?.type === "point3");
          const pts = ptIds.map((d) => getPt(d)).filter((p): p is Vec3 => Boolean(p));
          if (pts.length >= 2) {
            const exPts = ptIds.map((d) => safeFracVec3(evalById.get(d)?.xyz));
            if (exPts.every((x): x is FracVec3 => x !== null)) {
              let sumEx: FracVec3 = [[0n, 1n], [0n, 1n], [0n, 1n]];
              for (const ep of exPts) sumEx = fvAdd(sumEx, ep);
              const invN: Frac = [1n, BigInt(exPts.length)];
              const avgEx = vScaleFrac(invN, sumEx);
              nextExactPos = fracVecToExact(avgEx);
              nextPos = fracVecToFloat(avgEx);
            } else {
              nextPos = [
                pts.reduce((s, p) => s + p[0], 0) / pts.length,
                pts.reduce((s, p) => s + p[1], 0) / pts.length,
                pts.reduce((s, p) => s + p[2], 0) / pts.length,
              ];
            }
          }
        }
      }

      if (!nextPos || !nextPos.every(Number.isFinite)) {
        return { ok: false, reason: `point_eval_failed_${id}` };
      }

      const nextObj: SceneObject = { ...orig, xyz: nextExactPos ?? vec3ToExact(nextPos) };
      if (isOutOfEdgeSectionPt) {
        outOfEdgePointIds.add(id);
        nextObj.render = "non_visual";
        nextObj.display_role = "non_visual";
        delete nextObj.perpendicular_witness;
        nextObj.source = { ...(orig.source as Record<string, unknown> | undefined), exploratory_variant: true } as SceneObject["source"];
      }
      evalById.set(id, nextObj);
      if (!isOutOfEdgeSectionPt && (orig.perpendicular_witness || orig.annotation?.witness)) {
        const wFromId = orig.perpendicular_witness?.from ?? orig.annotation?.witness?.from;
        const wFromF = wFromId ? getPt(wFromId) : null;
        const reconciled = reconcilePerpendicularWitness(
          orig,
          evalById,
          origById,
          baseRawScene.chart_metric,
          wFromF,
          nextPos,
        );
        if (reconciled) {
          const updated: SceneObject = { ...nextObj, perpendicular_witness: reconciled };
          if (orig.annotation?.witness) {
            const { witness: _drop, ...restAnn } = orig.annotation;
            updated.annotation = Object.keys(restAnn).length > 0 ? { ...restAnn, witness: reconciled } : undefined;
            if (!updated.annotation) delete updated.annotation;
          }
          evalById.set(id, updated);
        } else {
          const stripped = { ...nextObj };
          delete stripped.perpendicular_witness;
          if (orig.annotation?.witness) {
            const { witness: _drop, ...restAnn } = orig.annotation;
            if (Object.keys(restAnn).length > 0) stripped.annotation = restAnn;
            else delete stripped.annotation;
          }
          evalById.set(id, stripped);
        }
      }
      if (variantMovedOffMidpoint) {
        const latest = { ...evalById.get(id)! };
        latest.producer = "construct_point.on_segment";
        if (orig.construction_lineage && typeof orig.construction_lineage === "object") {
          latest.construction_lineage = {
            mode: "direct_euclidean_primitive",
            producer: "construct_point.on_segment",
          };
        }
        const cleanedLabel = sanitizeVariantPointLabel(orig.label, orig.notation ?? undefined);
        if (cleanedLabel !== undefined) latest.label = cleanedLabel;
        if (orig.display_label && /trung\s*điểm/iu.test(orig.display_label)) {
          latest.display_label = cleanedLabel ?? orig.notation?.trim() ?? "Điểm trên cạnh";
        }
        if (orig.role && /trung\s*điểm/iu.test(orig.role)) {
          latest.role = "Điểm trên đoạn thẳng";
        }
        if (orig.source) {
          const srcObj = { ...(orig.source as Record<string, unknown>), exploratory_variant: true } as Record<string, unknown>;
          if (typeof srcObj.instruction === "string" && /\.midpoint$/u.test(srcObj.instruction)) {
            srcObj.instruction = "construct_point.on_segment";
          }
          latest.source = srcObj as SceneObject["source"];
        }
        evalById.set(id, latest);
      }
      dirtyIds.add(id);
      continue;
    }

    if (orig.type === "line3") {
      if (hasOpToken(orig, "line_perpendicular_to_plane")) {
        const ptId = (orig.depends ?? []).find((d) => evalById.get(d)?.type === "point3");
        const plObj = (orig.depends ?? []).map((d) => evalById.get(d)).find((o) => o?.type === "plane3");
        const ptEx = safeFracVec3(ptId ? evalById.get(ptId)?.xyz : undefined);
        const nEx = safeFracVec3(plObj?.normal);
        if (!ptEx || !nEx || vIsZero(nEx)) return { ok: false, reason: `degenerate_perp_line_${id}` };
        let dirEx = tangentFromCovector(nEx, baseRawScene.chart_metric);
        const oldDir = safeVec3(orig.direction);
        if (oldDir && vDot(fracVecToFloat(dirEx), oldDir) < 0) dirEx = vScaleFrac([-1n, 1n], dirEx);
        evalById.set(id, { ...orig, point: fracVecToExact(ptEx), direction: fracVecToExact(dirEx) });
        dirtyIds.add(id);
        continue;
      }
      if (hasOpToken(orig, "intersect_plane_plane")) {
        const planes = (orig.depends ?? [])
          .map((d) => evalById.get(d))
          .filter((o): o is SceneObject => Boolean(o && o.type === "plane3"));
        if (planes.length === 2) {
          const p1 = safeVec3(planes[0]!.point), n1 = safeVec3(planes[0]!.normal);
          const p2 = safeVec3(planes[1]!.point), n2 = safeVec3(planes[1]!.normal);
          const p1Ex = safeFracVec3(planes[0]!.point), n1Ex = safeFracVec3(planes[0]!.normal);
          const p2Ex = safeFracVec3(planes[1]!.point), n2Ex = safeFracVec3(planes[1]!.normal);
          const hit = p1 && n1 && p2 && n2
            ? planePlaneIntersect(
                p1,
                n1,
                p2,
                n2,
                p1Ex && n1Ex ? { point: p1Ex, normal: n1Ex } : null,
                p2Ex && n2Ex ? { point: p2Ex, normal: n2Ex } : null,
              )
            : null;
          if (!hit) return { ok: false, reason: `parallel_planes_${id}` };
          evalById.set(id, { ...orig, point: hit.point, direction: hit.direction });
          dirtyIds.add(id);
          continue;
        }
      }
      const ptDepIds = (orig.depends ?? []).filter((d) => evalById.get(d)?.type === "point3");
      if (ptDepIds.length >= 2) {
        const p1 = getPt(ptDepIds[0]!);
        const p2 = getPt(ptDepIds[1]!);
        if (!p1 || !p2 || vDist(p1, p2) <= 1e-5) return { ok: false, reason: `degenerate_line_${id}` };
        const p1Ex = safeFracVec3(evalById.get(ptDepIds[0]!)?.xyz);
        const p2Ex = safeFracVec3(evalById.get(ptDepIds[1]!)?.xyz);
        const oldPt = safeVec3(orig.point);
        const oldDir = safeVec3(orig.direction);
        let dirF = vSub(p2, p1);
        const flip = Boolean(oldDir && vDot(dirF, oldDir) < 0);
        if (flip) dirF = vScale(dirF, -1);
        const useP2Anchor = Boolean(oldPt && vDist(oldPt, p2) < vDist(oldPt, p1));
        let ptExact = useP2Anchor ? p2Ex : p1Ex;
        let dirExact = p1Ex && p2Ex
          ? (flip ? fvSub(p1Ex, p2Ex) : fvSub(p2Ex, p1Ex))
          : null;
        if (!ptExact || !dirExact) {
          ptExact = null;
          dirExact = null;
        }
        const anchorPtF = useP2Anchor ? p2 : p1;
        evalById.set(id, {
          ...orig,
          point: ptExact ? fracVecToExact(ptExact) : vec3ToExact(anchorPtF),
          direction: dirExact ? fracVecToExact(dirExact) : vec3ToExact(dirF),
        });
        dirtyIds.add(id);
        continue;
      }
      return { ok: false, reason: `unsupported_line_${id}` };
    }

    if (orig.type === "segment3") {
      const epIds = (orig.endpoint_ids?.length === 2 ? orig.endpoint_ids : orig.depends ?? [])
        .filter((d) => evalById.get(d)?.type === "point3");
      if (epIds.length >= 2) {
        const hasOutOfEdgeEp = epIds.some((eid) => outOfEdgePointIds.has(eid));
        const pa = getPt(epIds[0]!);
        const pb = getPt(epIds[1]!);
        if (!pa || !pb || vDist(pa, pb) <= 1e-5) return { ok: false, reason: `degenerate_seg_${id}` };
        const paEx = evalById.get(epIds[0]!)?.xyz;
        const pbEx = evalById.get(epIds[1]!)?.xyz;
        const ptAExact = safeFracVec3(paEx) ? paEx! : vec3ToExact(pa);
        const ptBExact = safeFracVec3(pbEx) ? pbEx! : vec3ToExact(pb);
        const nextSeg: SceneObject = {
          ...orig,
          point_a: orig.point_a ? ptAExact : undefined,
          point_b: orig.point_b ? ptBExact : undefined,
          endpoints: orig.endpoints ? [ptAExact, ptBExact] : undefined,
        };
        if (hasOutOfEdgeEp) {
          nextSeg.render = "non_visual";
          nextSeg.display_role = "non_visual";
          delete nextSeg.perpendicular_witness;
        }
        evalById.set(id, nextSeg);
        if (!hasOutOfEdgeEp && (orig.perpendicular_witness || orig.annotation?.witness)) {
          const w = orig.perpendicular_witness ?? orig.annotation?.witness;
          const fallbackFromPt = w?.from === epIds[1] ? pb : pa;
          const fallbackFootPt = w?.foot_id === epIds[0] ? pa : pb;
          const reconciled = reconcilePerpendicularWitness(
            orig,
            evalById,
            origById,
            baseRawScene.chart_metric,
            fallbackFromPt,
            fallbackFootPt,
          );
          if (reconciled) {
            const updatedSeg: SceneObject = { ...nextSeg, perpendicular_witness: reconciled };
            if (orig.annotation?.witness) {
              const { witness: _drop, ...restAnn } = orig.annotation;
              updatedSeg.annotation = Object.keys(restAnn).length > 0 ? { ...restAnn, witness: reconciled } : undefined;
              if (!updatedSeg.annotation) delete updatedSeg.annotation;
            }
            evalById.set(id, updatedSeg);
          } else {
            const stripped = { ...nextSeg };
            delete stripped.perpendicular_witness;
            if (orig.annotation?.witness) {
              const { witness: _drop, ...restAnn } = orig.annotation;
              if (Object.keys(restAnn).length > 0) stripped.annotation = restAnn;
              else delete stripped.annotation;
            }
            evalById.set(id, stripped);
          }
        }
        dirtyIds.add(id);
        continue;
      }
    }

    if (orig.type === "plane3") {
      if (syntheticPlaneOverrides.has(id)) {
        const sp = syntheticPlaneOverrides.get(id)!;
        evalById.set(id, { ...orig, point: vec3ToExact(sp.point), normal: vec3ToExact(sp.normal) });
        dirtyIds.add(id);
        continue;
      }
      if (hasOpToken(orig, "plane_perpendicular_to_line")) {
        const ptId = (orig.depends ?? []).find((d) => evalById.get(d)?.type === "point3");
        const lnId = (orig.depends ?? []).find((d) => evalById.get(d)?.type === "line3");
        const ptObj = ptId ? evalById.get(ptId) : undefined;
        const lnObj = lnId ? evalById.get(lnId) : undefined;
        const pt = getPt(ptId ?? "");
        const linSpec = safeLinearSpec(lnObj, evalById);
        const oldN = safeVec3(orig.normal);
        if (!pt || !linSpec) return { ok: false, reason: `degenerate_perp_plane_${id}` };
        const ptEx = safeFracVec3(ptObj?.xyz);
        if (ptEx && linSpec.dirEx) {
          let nextNEx = covectorFromTangent(linSpec.dirEx, baseRawScene.chart_metric);
          const nextNF = fracVecToFloat(nextNEx);
          if (oldN && vDot(nextNF, oldN) < 0) nextNEx = vScaleFrac([-1n, 1n], nextNEx);
          evalById.set(id, { ...orig, point: fracVecToExact(ptEx), normal: fracVecToExact(nextNEx) });
        } else {
          let nextN = linSpec.dirF;
          if (oldN && vDot(nextN, oldN) < 0) nextN = vScale(nextN, -1);
          evalById.set(id, { ...orig, point: vec3ToExact(pt), normal: vec3ToExact(nextN) });
        }
        dirtyIds.add(id);
        continue;
      }
      const ptDepIds = (orig.depends ?? []).filter((d) => evalById.get(d)?.type === "point3");
      if (ptDepIds.length >= 3) {
        const p0 = getPt(ptDepIds[0]!);
        const p1 = getPt(ptDepIds[1]!);
        const p2 = getPt(ptDepIds[2]!);
        if (!p0 || !p1 || !p2) return { ok: false, reason: `missing_plane_pts_${id}` };
        let nextN = vCross(vSub(p1, p0), vSub(p2, p0));
        if (!(vLen(nextN) > 1e-5)) return { ok: false, reason: `collinear_plane_pts_${id}` };
        const oldN = safeVec3(orig.normal);
        const p0Ex = safeFracVec3(evalById.get(ptDepIds[0]!)?.xyz);
        const p1Ex = safeFracVec3(evalById.get(ptDepIds[1]!)?.xyz);
        const p2Ex = safeFracVec3(evalById.get(ptDepIds[2]!)?.xyz);
        if (p0Ex && p1Ex && p2Ex) {
          let nEx = fvCross(fvSub(p1Ex, p0Ex), fvSub(p2Ex, p0Ex));
          if (!vIsZero(nEx)) {
            if (oldN && vDot(fracVecToFloat(nEx), oldN) < 0) nEx = vScaleFrac([-1n, 1n], nEx);
            evalById.set(id, { ...orig, point: fracVecToExact(p0Ex), normal: fracVecToExact(nEx) });
            dirtyIds.add(id);
            continue;
          }
        }
        if (oldN && vDot(nextN, oldN) < 0) nextN = vScale(nextN, -1);
        evalById.set(id, { ...orig, point: vec3ToExact(p0), normal: vec3ToExact(nextN) });
        dirtyIds.add(id);
        continue;
      }
      return { ok: false, reason: `unsupported_plane_${id}` };
    }

    if (orig.type === "polygon3") {
      const ptIds = (orig.vertex_ids && orig.vertex_ids.length >= 3 ? orig.vertex_ids : orig.depends ?? [])
        .filter((d) => evalById.get(d)?.type === "point3");
      if (ptIds.length >= 3) {
        const nextPts = ptIds.map((pid) => evalById.get(pid)?.xyz);
        if (nextPts.some((x) => !x)) return { ok: false, reason: `missing_poly_pt_${id}` };
        const nextEx = nextPts as ExactVec3[];
        evalById.set(id, {
          ...orig,
          ...(orig.polygon ? { polygon: nextEx } : {}),
          ...(orig.vertices ? { vertices: nextEx } : {}),
        });
        dirtyIds.add(id);
        continue;
      }
    }

    if (orig.type === "solid") {
      const vids = orig.vertex_ids ?? orig.depends ?? [];
      const nextVerts = vids.map((vid) => evalById.get(vid)?.xyz);
      if (nextVerts.length < 4 || nextVerts.some((x) => !x)) {
        return { ok: false, reason: `missing_solid_vert_${id}` };
      }
      evalById.set(id, { ...orig, vertices: nextVerts as ExactVec3[] });
      dirtyIds.add(id);
      continue;
    }

    if (orig.type === "section") {
      const solidObj = (orig.depends ?? []).map((d) => evalById.get(d)).find((o) => o?.type === "solid");
      const planeObj = (orig.depends ?? []).map((d) => evalById.get(d)).find((o) => o?.type === "plane3");
      const pPt = planeObj ? safeVec3(planeObj.point) : null;
      const pNorm = planeObj ? safeVec3(planeObj.normal) : null;
      if (!solidObj || !pPt || !pNorm) return { ok: false, reason: `invalid_section_inputs_${id}` };
      const pPtEx = safeFracVec3(planeObj?.point);
      const pNormEx = safeFracVec3(planeObj?.normal);
      const sliced = sliceConvexSolidByPlane(
        solidObj,
        pPt,
        pNorm,
        pPtEx && pNormEx ? { point: pPtEx, normal: pNormEx } : undefined,
      );
      if (!sliced) return { ok: false, reason: `degenerate_section_${id}` };
      const topologyChanged =
        sliced.polygon.length !== (orig.polygon?.length ?? 0)
        || outOfEdgePointIds.size > 0;
      const hasRegularQualifier = /đều/iu.test(orig.label ?? "");
      const nextSec: SceneObject = {
        ...orig,
        polygon: sliced.polygon,
        steps: sliced.steps,
        ...(topologyChanged || hasRegularQualifier ? { label: neutralSectionPolygonLabel(sliced.polygon.length) } : {}),
      };
      delete nextSec.ordered_vertex_ids;
      delete nextSec.ordered_vertex_symbols;
      delete nextSec.ordered_boundary_edges;
      delete nextSec.endpoint_entities;
      delete nextSec.vertex_sources;
      delete nextSec.section_edge_coordinate_hashes;
      evalById.set(id, nextSec);
      dirtyIds.add(id);
      continue;
    }

    if (orig.type === "curved_solid") {
      const desc = curvedDescriptors.get(id);
      if (orig.curved_kind === "ball") {
        const depPts = (orig.depends ?? []).filter((d) => evalById.get(d)?.type === "point3").map(getPt);
        const origCenter = safeVec3(orig.anchor);
        const origPtDeps = (orig.depends ?? []).filter((d) => origById.get(d)?.type === "point3");
        let nextCenter = origCenter;
        let nextR2 = safeNum(orig.radius_sq);
        let nextRimExact: ExactVec3 | undefined = orig.rim_point;
        let nextCenterExact: FracVec3 | null = safeFracVec3(orig.anchor);
        let nextR2Exact: Frac | null = tryParseStrictFrac(orig.radius_sq);
        if (desc?.supported && desc.centerId) {
          const liveCObj = evalById.get(desc.centerId);
          const liveC = getPt(desc.centerId);
          if (liveC) nextCenter = liveC;
          const liveCEx = safeFracVec3(liveCObj?.xyz);
          if (liveCEx) nextCenterExact = liveCEx;
          if (desc.rimMemberIds.length > 0) {
            const liveRimObj = evalById.get(desc.rimMemberIds[0]!);
            const liveRim = getPt(desc.rimMemberIds[0]!);
            if (liveRim && nextCenter) {
              const d = vDist(liveRim, nextCenter);
              nextR2 = d * d;
              const liveRimEx = safeFracVec3(liveRimObj?.xyz);
              if (liveRimEx && nextCenterExact) {
                const diffEx = fvSub(liveRimEx, nextCenterExact);
                nextR2Exact = metricDot(diffEx, diffEx, baseRawScene.chart_metric);
                if (orig.rim_point) nextRimExact = fracVecToExact(liveRimEx);
              } else if (orig.rim_point) {
                nextRimExact = vec3ToExact(liveRim);
              }
            }
          }
        } else if (origPtDeps.length >= 2) {
          const anchorDepIdx = origCenter
            ? origPtDeps.findIndex((did) => {
                const p = safeVec3(origById.get(did)?.xyz);
                return p && vDist(p, origCenter) <= 1e-4;
              })
            : 0;
          const cIdx = anchorDepIdx >= 0 ? anchorDepIdx : 0;
          const rIdx = cIdx === 0 ? 1 : 0;
          const cId = origPtDeps[cIdx]!;
          const rId = origPtDeps[rIdx]!;
          const cPt = depPts[cIdx] ?? null;
          const rimPt = depPts[rIdx] ?? null;
          if (cPt && rimPt) {
            nextCenter = cPt;
            const d = vDist(rimPt, cPt);
            nextR2 = d * d;
            const cEx = safeFracVec3(evalById.get(cId)?.xyz);
            const rEx = safeFracVec3(evalById.get(rId)?.xyz);
            if (cEx && rEx) {
              nextCenterExact = cEx;
              const diffEx = fvSub(rEx, cEx);
              nextR2Exact = metricDot(diffEx, diffEx, baseRawScene.chart_metric);
              if (orig.rim_point) nextRimExact = fracVecToExact(rEx);
            } else {
              nextCenterExact = null;
              nextR2Exact = null;
              if (orig.rim_point) nextRimExact = vec3ToExact(rimPt);
            }
          }
        } else if (origPtDeps.length === 1 && depPts[0]) {
          nextCenter = depPts[0];
          nextCenterExact = safeFracVec3(evalById.get(origPtDeps[0]!)?.xyz);
        }
        if (!nextCenter || nextR2 === null || !(nextR2 > 1e-5)) {
          return { ok: false, reason: `degenerate_ball_${id}` };
        }
        const anchorStr = nextCenterExact ? fracVecToExact(nextCenterExact) : vec3ToExact(nextCenter);
        evalById.set(id, {
          ...orig,
          anchor: anchorStr,
          radius_sq: nextR2Exact ? fracToExact(nextR2Exact) : numToExact(nextR2, 1000),
          ...(orig.center ? { center: anchorStr } : {}),
          ...(nextRimExact ? { rim_point: nextRimExact } : {}),
        });
        dirtyIds.add(id);
        continue;
      }

      if (orig.curved_kind === "cone" || orig.curved_kind === "cylinder") {
        if (desc && !desc.supported) {
          return { ok: false, reason: desc.unsupportedReason ?? `unsupported_curved_${id}` };
        }
        const pAObj = desc?.centerId ? evalById.get(desc.centerId) : undefined;
        const pTObj = desc?.topId ? evalById.get(desc.topId) : undefined;
        const pRObj = desc && desc.rimMemberIds.length > 0 ? evalById.get(desc.rimMemberIds[0]!) : undefined;
        const pA = (desc?.centerId ? getPt(desc.centerId) : null) ?? safeVec3(orig.anchor);
        const pT = (desc?.topId ? getPt(desc.topId) : null) ?? safeVec3(orig.apex_or_top);
        const pR = pRObj ? safeVec3(pRObj.xyz) : safeVec3(orig.rim_point);
        if (!pA || !pT) return { ok: false, reason: `degenerate_${orig.curved_kind}_${id}` };
        const axVec = vSub(pT, pA);
        const h2 = vDot(axVec, axVec);
        const r2 = pR ? vDist(pR, pA) ** 2 : safeNum(orig.radius_sq);
        if (!(h2 > 1e-4) || r2 === null || !(r2 > 1e-4)) {
          return { ok: false, reason: `degenerate_${orig.curved_kind}_${id}` };
        }
        if (pR) {
          const rVec = vSub(pR, pA);
          const cosOrtho = Math.abs(vDot(rVec, axVec)) / (vLen(rVec) * Math.sqrt(h2));
          if (cosOrtho > ORTHO_COS_EPS) {
            return { ok: false, reason: `non_orthogonal_${orig.curved_kind}_${id}` };
          }
        }
        const pAEx = (pAObj ? safeFracVec3(pAObj.xyz) : null) ?? safeFracVec3(orig.anchor);
        const pTEx = (pTObj ? safeFracVec3(pTObj.xyz) : null) ?? safeFracVec3(orig.apex_or_top);
        const pREx = (pRObj ? safeFracVec3(pRObj.xyz) : null) ?? safeFracVec3(orig.rim_point);
        const axEx = pAEx && pTEx ? fvSub(pTEx, pAEx) : null;
        const h2Ex = axEx ? metricDot(axEx, axEx, baseRawScene.chart_metric) : null;
        const r2Ex = pREx && pAEx
          ? metricDot(fvSub(pREx, pAEx), fvSub(pREx, pAEx), baseRawScene.chart_metric)
          : tryParseStrictFrac(orig.radius_sq);
        evalById.set(id, {
          ...orig,
          anchor: pAEx ? fracVecToExact(pAEx) : vec3ToExact(pA),
          apex_or_top: pTEx ? fracVecToExact(pTEx) : vec3ToExact(pT),
          ...(pR ? { rim_point: pREx ? fracVecToExact(pREx) : vec3ToExact(pR) } : {}),
          height_sq: h2Ex ? fracToExact(h2Ex) : numToExact(h2, 1000),
          radius_sq: r2Ex ? fracToExact(r2Ex) : numToExact(r2, 1000),
        });
        dirtyIds.add(id);
        continue;
      }
    }

    if (orig.type === "circle3") {
      const planeObj = (orig.depends ?? []).map((d) => evalById.get(d)).find((o) => o?.type === "plane3");
      const curvedObj = (orig.depends ?? []).map((d) => evalById.get(d)).find((o) => o?.type === "curved_solid");
      if (planeObj && curvedObj) {
        const pPt = safeVec3(planeObj.point);
        const pNorm = safeVec3(planeObj.normal);
        const nUnit = pNorm ? vNorm(pNorm) : null;
        if (!pPt || !nUnit) return { ok: false, reason: `invalid_circle_plane_${id}` };

        const p0Ex = safeFracVec3(planeObj.point);
        const nEx = safeFracVec3(planeObj.normal);

        if (curvedObj.curved_kind === "ball") {
          const c = safeVec3(curvedObj.anchor);
          const R2 = safeNum(curvedObj.radius_sq);
          if (!c || R2 === null) return { ok: false, reason: `invalid_ball_${curvedObj.id}` };
          const foot = projectPointToPlane(c, pPt, nUnit);
          const distSq = vDist(foot, c) ** 2;
          const r2 = R2 - distSq;
          if (!(r2 > 1e-4)) return { ok: false, reason: `circle_no_intersection_${id}` };

          const cEx = safeFracVec3(curvedObj.anchor);
          const R2Ex = tryParseStrictFrac(curvedObj.radius_sq);
          let footEx = cEx && p0Ex && nEx ? projectPointOntoPlaneFrac(cEx, p0Ex, nEx, baseRawScene.chart_metric) : null;
          let r2Ex: Frac | null = null;
          if (footEx && cEx && R2Ex) {
            const ihEx = fvSub(footEx, cEx);
            const d2Ex = metricDot(ihEx, ihEx, baseRawScene.chart_metric);
            r2Ex = fSub(R2Ex, d2Ex);
            if (r2Ex[0] <= 0n) footEx = null;
          }
          let outNormEx: FracVec3 | null = nEx;
          const oldN = safeVec3(orig.normal);
          if (outNormEx && oldN && vDot(fracVecToFloat(outNormEx), oldN) < 0) {
            outNormEx = vScaleFrac([-1n, 1n], outNormEx);
          }
          const outNormF = oldN && vDot(nUnit, oldN) < 0 ? vScale(nUnit, -1) : nUnit;
          evalById.set(id, {
            ...orig,
            center: footEx ? fracVecToExact(footEx) : vec3ToExact(foot),
            normal: outNormEx ? fracVecToExact(outNormEx) : vec3ToExact(outNormF),
            radius_sq: footEx && r2Ex ? fracToExact(r2Ex) : numToExact(r2, 1000),
          });
          dirtyIds.add(id);
          continue;
        }

        if (curvedObj.curved_kind === "cone" || curvedObj.curved_kind === "cylinder") {
          const cBase = safeVec3(curvedObj.anchor);
          const apex = safeVec3(curvedObj.apex_or_top);
          const R2 = safeNum(curvedObj.radius_sq);
          const H2 = safeNum(curvedObj.height_sq);
          const axis = cBase && apex ? vNorm(vSub(apex, cBase)) : null;
          if (!cBase || !apex || !axis || R2 === null || H2 === null) return { ok: false, reason: `invalid_curved_${id}` };
          if (Math.abs(Math.abs(vDot(nUnit, axis)) - 1) > 1e-2) {
            return {
              ok: false,
              reason: curvedObj.curved_kind === "cylinder"
                ? `non_perpendicular_cylinder_slice_${id}`
                : `non_parallel_cone_slice_${id}`,
            };
          }
          const H = Math.sqrt(H2);
          const R = Math.sqrt(R2);
          const hCut = vDot(vSub(pPt, cBase), axis);
          const fracApex = (H - hCut) / H;
          if (!(fracApex > 0.04 && fracApex < 0.96)) {
            return { ok: false, reason: `${curvedObj.curved_kind}_cut_out_of_bounds_${id}` };
          }
          const cutCenter = vAdd(cBase, vScale(axis, hCut));
          const rCutSq = curvedObj.curved_kind === "cylinder" ? R2 : (R * fracApex) ** 2;
          const nextNormal = vDot(axis, safeVec3(orig.normal) ?? axis) >= 0 ? axis : vScale(axis, -1);

          const cBaseEx = safeFracVec3(curvedObj.anchor);
          const apexEx = safeFracVec3(curvedObj.apex_or_top);
          const R2Ex = tryParseStrictFrac(curvedObj.radius_sq);
          let cutCenterEx: FracVec3 | null = null;
          let rCutSqEx: Frac | null = null;
          let nextNormalEx: FracVec3 | null = null;
          if (cBaseEx && apexEx && R2Ex && p0Ex && nEx) {
            const axEx = fvSub(apexEx, cBaseEx);
            const hit = linePlaneIntersectFrac(cBaseEx, axEx, p0Ex, nEx);
            if (hit) {
              cutCenterEx = hit;
              if (curvedObj.curved_kind === "cylinder") {
                rCutSqEx = R2Ex;
              } else {
                const soEx = fvSub(cBaseEx, apexEx);
                const shEx = fvSub(hit, apexEx);
                const so2Ex = metricDot(soEx, soEx, baseRawScene.chart_metric);
                const sh2Ex = metricDot(shEx, shEx, baseRawScene.chart_metric);
                if (so2Ex[0] > 0n && sh2Ex[0] > 0n) {
                  rCutSqEx = fDiv(fMul(R2Ex, sh2Ex), so2Ex);
                }
              }
              const oldN = safeVec3(orig.normal);
              nextNormalEx = oldN && vDot(fracVecToFloat(axEx), oldN) < 0 ? vScaleFrac([-1n, 1n], axEx) : axEx;
              // Canonicalize simple single-axis vectors to unit +/-1 so orientation matches [0, 0, 1]
              const nzCount = nextNormalEx.filter((c) => !fIsZero(c)).length;
              if (nzCount === 1) {
                const [nx0, nx1, nx2] = nextNormalEx.map((c): Frac => (fIsZero(c) ? [0n, 1n] : c[0] > 0n ? [1n, 1n] : [-1n, 1n]));
                nextNormalEx = [nx0!, nx1!, nx2!];
              }
            }
          }
          evalById.set(id, {
            ...orig,
            center: cutCenterEx ? fracVecToExact(cutCenterEx) : vec3ToExact(cutCenter),
            normal: nextNormalEx ? fracVecToExact(nextNormalEx) : vec3ToExact(nextNormal),
            radius_sq: rCutSqEx ? fracToExact(rCutSqEx) : numToExact(rCutSq, 1000),
          });
          dirtyIds.add(id);
          continue;
        }
      }
    }

    if (orig.type === "quantity") {
      const nextQty: SceneObject = { ...orig };
      delete nextQty.annotation;
      delete nextQty.measured_quantity;
      delete nextQty.angle_construction;
      delete nextQty.altitude_construction;
      delete nextQty.exact;

      if (orig.perpendicular_witness || orig.annotation?.witness) {
        const reconciled = reconcilePerpendicularWitness(orig, evalById, origById, baseRawScene.chart_metric);
        if (reconciled) {
          nextQty.perpendicular_witness = reconciled;
          if (!(orig.value === "0" && hasOpToken(orig, "angle_cos_sq"))) {
            delete nextQty.value;
          }
        } else {
          delete nextQty.perpendicular_witness;
          delete nextQty.value;
        }
      } else if (orig.value === "0" && hasOpToken(orig, "angle_cos_sq")) {
        const linDeps = (orig.depends ?? [])
          .map((d) => safeLinearSpec(evalById.get(d), evalById))
          .filter((x): x is NonNullable<ReturnType<typeof safeLinearSpec>> => x !== null);
        const stillPerp =
          linDeps.length === 2
          && (linDeps[0]!.dirEx && linDeps[1]!.dirEx
            ? fIsZero(metricDot(linDeps[0]!.dirEx, linDeps[1]!.dirEx, baseRawScene.chart_metric))
            : Math.abs(metricDotFloat(linDeps[0]!.dirF, linDeps[1]!.dirF, baseRawScene.chart_metric))
                / Math.sqrt(Math.max(1e-12, metricDotFloat(linDeps[0]!.dirF, linDeps[0]!.dirF, baseRawScene.chart_metric) * metricDotFloat(linDeps[1]!.dirF, linDeps[1]!.dirF, baseRawScene.chart_metric)))
              <= 1e-3);
        if (!stillPerp) {
          delete nextQty.value;
        }
      } else {
        delete nextQty.value;
      }

      evalById.set(id, nextQty);
      dirtyIds.add(id);
      continue;
    }
  }

  // Strip auxiliary angle/altitude witness payloads on non-quantity objects whose vertices moved
  for (const [id, obj] of evalById.entries()) {
    if (dirtyIds.has(id) && obj.type !== "quantity" && (obj.angle_construction || obj.altitude_construction)) {
      const clone = { ...obj };
      delete clone.angle_construction;
      delete clone.altitude_construction;
      evalById.set(id, clone);
    }
  }

  const recomputeBaseAngleMark = <T extends NonNullable<Scene3D["base_right_angles"]>[number]>(
    mark: T,
    expectedCos: number | null,
  ): T | null => {
    if (!dirtyIds.has(mark.vertex_id) && !dirtyIds.has(mark.arm1_id) && !dirtyIds.has(mark.arm2_id)) {
      return mark;
    }
    const vObj = evalById.get(mark.vertex_id);
    const a1Obj = evalById.get(mark.arm1_id);
    const a2Obj = evalById.get(mark.arm2_id);
    const pV = safeVec3(vObj?.xyz);
    const p1 = safeVec3(a1Obj?.xyz);
    const p2 = safeVec3(a2Obj?.xyz);
    if (!pV || !p1 || !p2 || !vObj?.xyz || !a1Obj?.xyz || !a2Obj?.xyz) return mark;
    const d1 = vSub(p1, pV);
    const d2 = vSub(p2, pV);
    const l1 = vLen(d1);
    const l2 = vLen(d2);
    if (!(l1 > 1e-6 && l2 > 1e-6)) return null;
    if (expectedCos !== null && !baseRawScene.chart_metric) {
      const cosVal = vDot(d1, d2) / (l1 * l2);
      if (Math.abs(cosVal - expectedCos) > 5e-3) return null;
    }
    const vEx = safeFracVec3(vObj.xyz);
    const a1Ex = safeFracVec3(a1Obj.xyz);
    const a2Ex = safeFracVec3(a2Obj.xyz);
    const uExact = vEx && a1Ex ? fracVecToExact(fvSub(a1Ex, vEx)) : vec3ToExact(d1);
    const vExact = vEx && a2Ex ? fracVecToExact(fvSub(a2Ex, vEx)) : vec3ToExact(d2);
    return {
      ...mark,
      at: vObj.xyz,
      u: uExact,
      v: vExact,
    };
  };

  const nextBaseRightAngles = baseRawScene.base_right_angles
    ? baseRawScene.base_right_angles
        .map((bra) => recomputeBaseAngleMark(bra, 0))
        .filter((bra): bra is NonNullable<typeof bra> => bra !== null)
    : undefined;

  const nextBaseGivenAngles = baseRawScene.base_given_angles
    ? baseRawScene.base_given_angles
        .map((bga) => recomputeBaseAngleMark(bga, Math.cos((bga.degrees * Math.PI) / 180)))
        .filter((bga): bga is NonNullable<typeof bga> => bga !== null)
    : undefined;

  const nextEqualSegmentMarks = baseRawScene.equal_segment_marks
    ? baseRawScene.equal_segment_marks
        .map((esm) => {
          if (
            !dirtyIds.has(esm.midpoint_id)
            && !dirtyIds.has(esm.endpoint_a_id)
            && !dirtyIds.has(esm.endpoint_b_id)
          ) {
            return esm;
          }
          const mObj = evalById.get(esm.midpoint_id);
          const aObj = evalById.get(esm.endpoint_a_id);
          const bObj = evalById.get(esm.endpoint_b_id);
          const pA = safeVec3(aObj?.xyz);
          const pM = safeVec3(mObj?.xyz);
          const pB = safeVec3(bObj?.xyz);
          if (!pA || !pM || !pB || !aObj?.xyz || !mObj?.xyz || !bObj?.xyz) return esm;
          const spanLen = vDist(pA, pB);
          if (!(spanLen > 1e-6)) return null;
          const trueMid: Vec3 = [
            (pA[0] + pB[0]) * 0.5,
            (pA[1] + pB[1]) * 0.5,
            (pA[2] + pB[2]) * 0.5,
          ];
          if (vDist(pM, trueMid) > 2e-3 * Math.max(1, spanLen)) {
            return null;
          }
          return {
            ...esm,
            point_a: aObj.xyz,
            midpoint: mObj.xyz,
            point_b: bObj.xyz,
          };
        })
        .filter((esm): esm is NonNullable<typeof esm> => esm !== null)
    : undefined;

  const nextScene: Scene3D = {
    ...baseRawScene,
    objects: baseRawScene.objects.map((o) => evalById.get(o.id) ?? o),
    ...(nextBaseRightAngles !== undefined ? { base_right_angles: nextBaseRightAngles } : {}),
    ...(nextBaseGivenAngles !== undefined ? { base_given_angles: nextBaseGivenAngles } : {}),
    ...(nextEqualSegmentMarks !== undefined ? { equal_segment_marks: nextEqualSegmentMarks } : {}),
  };

  if (!hopLeScene3D(nextScene)) {
    return { ok: false, reason: "invalid_evaluated_scene" };
  }

  registerExplorationOriginScene(nextScene, baseRawScene);
  return { ok: true, scene: nextScene, dirtyIds };
}

/**
 * Compact deterministic structural topology signature used to skip full
 * `withSubEntities` / `veKhongGian` and Three.js `buildObject3D` teardown
 * during topology-preserving exploration frames.
 */
function isDerivedSubEntity(o: SceneObject): boolean {
  return (
    isSubEntity(o.id)
    || Boolean(o.parent && /\.(?:vertex|edge)\[\d+\]$|\.face$/.test(o.producer ?? ""))
  );
}

function semanticTopologySignatureFromObjects(objs: readonly SceneObject[]): string {
  return objs
    .map((o) => {
      const polyLen = o.type === "section" ? (o.polygon?.length ?? 0) : o.type === "polygon3" ? ((o.polygon ?? o.vertices)?.length ?? 0) : 0;
      const facesLen = o.type === "solid" ? (o.faces?.length ?? 0) : 0;
      const pw = (o.perpendicular_witness || o.annotation?.witness) ? "1" : "0";
      return `${o.id}:${o.type}:${o.render}:${o.display_role ?? ""}:${polyLen}:${facesLen}:${o.closed === false ? 0 : 1}:${pw}`;
    })
    .join("|");
}

export function explorationTopologySignature(scene: Scene3D): string {
  return semanticTopologySignatureFromObjects(scene.objects.filter((o) => !isDerivedSubEntity(o)));
}

/**
 * Incrementally patches an already-derived display `Scene3D` (with sub-entities)
 * when topology is unchanged, reusing immutable object identities and returning `null`
 * whenever a chart transform or topology change requires full derivation.
 */
export function updateSubEntitiesIncremental(
  prevRendered: Scene3D,
  nextEval: Scene3D,
  dirtyIds: ReadonlySet<string>,
  origRawScene?: Scene3D,
): { scene: Scene3D; expandedDirtyIds: Set<string> } | null {
  if (nextEval.chart_metric) return null;
  const origRawById = origRawScene ? new Map(origRawScene.objects.map((o) => [o.id, o])) : null;
  const nextEvalById = new Map(nextEval.objects.map((o) => [o.id, o]));
  const isSyntheticFoundationObject = (o: SceneObject): boolean => {
    if (isDerivedSubEntity(o) || nextEvalById.has(o.id)) return false;
    if (o.type === "segment3") {
      if (o.id.endsWith("__radius") || o.endpoint_ids?.length === 2) return true;
      return (o.depends ?? []).filter((d) => nextEvalById.get(d)?.type === "point3").length >= 2;
    }
    if (o.type === "polygon3") {
      if ((o.vertex_ids?.length ?? 0) >= 3) return true;
      return (o.depends ?? []).filter((d) => nextEvalById.get(d)?.type === "point3").length >= 3;
    }
    return false;
  };
  const prevCommon = prevRendered.objects.filter((o) => !isDerivedSubEntity(o) && !isSyntheticFoundationObject(o));
  const nextCommon = nextEval.objects.filter((o) => !isDerivedSubEntity(o));
  if (prevCommon.length !== nextCommon.length) {
    return null;
  }
  const topoKeyNoWitness = (o: SceneObject): string => {
    const polyLen = o.type === "section" ? (o.polygon?.length ?? 0) : o.type === "polygon3" ? ((o.polygon ?? o.vertices)?.length ?? 0) : 0;
    const facesLen = o.type === "solid" ? (o.faces?.length ?? 0) : 0;
    return `${o.id}:${o.type}:${o.render}:${o.display_role ?? ""}:${polyLen}:${facesLen}:${o.closed === false ? 0 : 1}`;
  };
  for (let i = 0; i < prevCommon.length; i += 1) {
    const pObj = prevCommon[i]!;
    const nObj = nextCommon[i]!;
    if (topoKeyNoWitness(pObj) !== topoKeyNoWitness(nObj)) {
      return null;
    }
    if (!(pObj.perpendicular_witness || pObj.annotation?.witness) && (nObj.perpendicular_witness || nObj.annotation?.witness)) {
      return null;
    }
  }

  const updateWitnessForIncremental = (
    w: NonNullable<SceneObject["perpendicular_witness"]>,
  ): NonNullable<SceneObject["perpendicular_witness"]> | null => {
    const footPt = w.foot_id ? nextEvalById.get(w.foot_id) : undefined;
    const fromPt = w.from ? nextEvalById.get(w.from) : undefined;
    const nextFoot = footPt?.xyz ?? w.foot;
    let nextMarker = w.marker;
    if (nextMarker && footPt?.xyz && fromPt?.xyz) {
      const vUnit = vNorm(vSub(toVec3(fromPt.xyz), toVec3(footPt.xyz)));
      if (!vUnit) return null;
      const uToPt = nextMarker.u_to ? nextEvalById.get(nextMarker.u_to) : undefined;
      let uUnit: Vec3 | null = uToPt?.xyz
        ? vNorm(vSub(toVec3(uToPt.xyz), toVec3(footPt.xyz)))
        : null;
      if (!uUnit && nextMarker.u) {
        uUnit = vNorm(toVec3(nextMarker.u));
        if (uUnit && w.on) {
          const onPl = nextEvalById.get(w.on);
          const plNorm = onPl?.normal ? vNorm(toVec3(onPl.normal)) : null;
          if (plNorm) {
            const proj = vSub(uUnit, vScale(plNorm, vDot(uUnit, plNorm)));
            const pNorm = vNorm(proj);
            if (pNorm) uUnit = pNorm;
          }
        }
      }
      if (!uUnit || Math.abs(vDot(uUnit, vUnit)) > 1e-3) return null;
      nextMarker = {
        ...nextMarker,
        u: vec3ToExact(uUnit, 10000),
        v: vec3ToExact(vUnit, 10000),
      };
    }
    return {
      ...w,
      ...(nextFoot ? { foot: nextFoot } : {}),
      ...(nextMarker ? { marker: nextMarker } : {}),
    };
  };

  const expandedDirtyIds = new Set<string>(dirtyIds);
  const patchedObjects: SceneObject[] = [];

  for (const prevObj of prevRendered.objects) {
    if (isSyntheticFoundationObject(prevObj)) {
      if (prevObj.type === "segment3") {
        const epIds =
          prevObj.endpoint_ids?.length === 2
            ? prevObj.endpoint_ids
            : (prevObj.depends ?? []).filter((d) => nextEvalById.get(d)?.type === "point3").slice(0, 2);
        if (epIds.length < 2) return null;
        const ptA = nextEvalById.get(epIds[0]!);
        const ptB = nextEvalById.get(epIds[1]!);
        if (!ptA?.xyz || !ptB?.xyz) return null;
        const needsUpdate =
          dirtyIds.has(epIds[0]!)
          || dirtyIds.has(epIds[1]!)
          || Boolean(prevObj.parent && dirtyIds.has(prevObj.parent))
          || Boolean(prevObj.perpendicular_witness?.foot_id && dirtyIds.has(prevObj.perpendicular_witness.foot_id))
          || Boolean(prevObj.perpendicular_witness?.from && dirtyIds.has(prevObj.perpendicular_witness.from));
        if (!needsUpdate) {
          patchedObjects.push(prevObj);
          continue;
        }
        let nextWitness = prevObj.perpendicular_witness;
        if (nextWitness) {
          const updatedW = updateWitnessForIncremental(nextWitness);
          if (!updatedW) return null;
          nextWitness = updatedW;
        }
        expandedDirtyIds.add(prevObj.id);
        patchedObjects.push({
          ...prevObj,
          point_a: ptA.xyz,
          point_b: ptB.xyz,
          ...(prevObj.endpoints ? { endpoints: [ptA.xyz, ptB.xyz] } : {}),
          ...(nextWitness ? { perpendicular_witness: nextWitness } : {}),
        });
        continue;
      }
      if (prevObj.type === "polygon3") {
        const vIds = prevObj.vertex_ids?.length
          ? prevObj.vertex_ids
          : (prevObj.depends ?? []).filter((d) => nextEvalById.get(d)?.type === "point3");
        if (vIds.length < 3) return null;
        if (!vIds.some((vid) => dirtyIds.has(vid))) {
          patchedObjects.push(prevObj);
          continue;
        }
        const pts: ExactVec3[] = [];
        for (const vid of vIds) {
          const pt = nextEvalById.get(vid)?.xyz;
          if (!pt) return null;
          pts.push(pt);
        }
        expandedDirtyIds.add(prevObj.id);
        patchedObjects.push({
          ...prevObj,
          ...(prevObj.polygon ? { polygon: pts } : {}),
          ...(prevObj.vertices ? { vertices: pts } : {}),
        });
        continue;
      }
      return null;
    }

    if (!isDerivedSubEntity(prevObj)) {
      const nextSemantic = nextEvalById.get(prevObj.id);
      if (!nextSemantic) return null;
      if ((prevObj.perpendicular_witness || prevObj.annotation?.witness) && !(nextSemantic.perpendicular_witness || nextSemantic.annotation?.witness) && nextSemantic.display_role !== "non_visual") {
        // Never resurrect a witness that existed on the original raw scene and was intentionally invalidated
        const rawOrigObj = origRawById?.get(prevObj.id);
        if (rawOrigObj && (rawOrigObj.perpendicular_witness || rawOrigObj.annotation?.witness)) {
          return null;
        }
        const carriedReconciled = reconcilePerpendicularWitness(
          prevObj,
          nextEvalById,
          origRawById ?? nextEvalById,
          nextEval.chart_metric,
        );
        if (!carriedReconciled) return null;
        patchedObjects.push({ ...nextSemantic, perpendicular_witness: carriedReconciled });
        continue;
      }
      patchedObjects.push(nextSemantic);
      continue;
    }

    const parentId = prevObj.parent;
    if (!parentId || !dirtyIds.has(parentId)) {
      patchedObjects.push(prevObj);
      continue;
    }

    const parentObj = nextEvalById.get(parentId);
    if (!parentObj) return null;

    if (parentObj.type === "solid") {
      if (prevObj.type === "face" || prevObj.type === "edge") {
        const vertexIds = (prevObj as SceneObject & { vertex_ids?: string[] }).vertex_ids ?? [];
        if (vertexIds.length === 0) return null;
        const solidVids = parentObj.vertex_ids ?? [];
        const solidVerts = parentObj.vertices ?? [];
        const nextPoly: ExactVec3[] = [];
        for (const vid of vertexIds) {
          const sIdx = solidVids.indexOf(vid);
          const v = sIdx >= 0 ? solidVerts[sIdx] : nextEvalById.get(vid)?.xyz;
          if (!v) return null;
          nextPoly.push(v);
        }
        expandedDirtyIds.add(prevObj.id);
        patchedObjects.push({ ...prevObj, polygon: nextPoly });
        continue;
      }
      patchedObjects.push(prevObj);
      continue;
    }

    if (parentObj.type === "section") {
      const poly = parentObj.polygon;
      if (!poly || poly.length < 3) return null;
      const vMatch = /::vertex:(\d+)$/.exec(prevObj.id) ?? /\.vertex\[(\d+)\]$/.exec(prevObj.producer ?? "");
      if (vMatch && prevObj.type === "point3") {
        const idx = Number(vMatch[1]);
        const v = poly[idx];
        if (!v) return null;
        expandedDirtyIds.add(prevObj.id);
        patchedObjects.push({ ...prevObj, xyz: v, polygon: [v] });
        continue;
      }
      const bEdgeIdx = parentObj.boundary_edge_ids ? parentObj.boundary_edge_ids.indexOf(prevObj.id) : -1;
      const eMatch = /::edge:(\d+)$/.exec(prevObj.id) ?? /\.edge\[(\d+)\]$/.exec(prevObj.producer ?? "");
      const edgeIdx = eMatch ? Number(eMatch[1]) : bEdgeIdx;
      if (prevObj.type === "edge" && edgeIdx >= 0) {
        const st = parentObj.steps?.[edgeIdx];
        const a = st?.a ?? poly[edgeIdx];
        const b = st?.b ?? poly[(edgeIdx + 1) % poly.length];
        if (!a || !b) return null;
        expandedDirtyIds.add(prevObj.id);
        patchedObjects.push({ ...prevObj, polygon: [a, b] });
        continue;
      }
      if (prevObj.type === "face" || prevObj.id.endsWith("::face:0") || (prevObj.producer ?? "").endsWith(".face")) {
        expandedDirtyIds.add(prevObj.id);
        patchedObjects.push({ ...prevObj, polygon: [...poly] });
        continue;
      }
      return null;
    }

    patchedObjects.push(prevObj);
  }

  const patchedScene: Scene3D = {
    ...prevRendered,
    objects: patchedObjects,
    ...(nextEval.base_right_angles !== undefined ? { base_right_angles: nextEval.base_right_angles } : {}),
    ...(nextEval.base_given_angles !== undefined ? { base_given_angles: nextEval.base_given_angles } : {}),
    ...(nextEval.equal_segment_marks !== undefined ? { equal_segment_marks: nextEval.equal_segment_marks } : {}),
  };
  const expOrig = explorationOriginSceneOf(nextEval) ?? origRawScene ?? null;
  if (expOrig) {
    registerExplorationOriginScene(patchedScene, expOrig);
  }
  return {
    scene: patchedScene,
    expandedDirtyIds,
  };
}

export function createExplorationHistory(): ExplorationHistoryState {
  return {
    past: [],
    present: {},
    future: [],
    isModified: false,
  };
}

function overridesEqual(a: ExplorationOverrides, b: ExplorationOverrides): boolean {
  const keysA = Object.keys(a);
  const keysB = Object.keys(b);
  if (keysA.length !== keysB.length) return false;
  for (const k of keysA) {
    const va = a[k];
    const vb = b[k];
    if (va === undefined || vb === undefined) return false;
    if (typeof va === "number" && typeof vb === "number") {
      if (Math.abs(va - vb) > EPS) return false;
    } else if (Array.isArray(va) && Array.isArray(vb)) {
      if (Math.abs(va[0] - vb[0]) > EPS || Math.abs(va[1] - vb[1]) > EPS || Math.abs(va[2] - vb[2]) > EPS) {
        return false;
      }
    } else {
      return false;
    }
  }
  return true;
}

export function commitExplorationTransaction(
  state: ExplorationHistoryState,
  objectId: string,
  value: number | Vec3,
  maxPast = 50,
  sceneForCanonicalize?: Scene3D,
): ExplorationHistoryState {
  const cleanVal = Array.isArray(value) ? ([value[0], value[1], value[2]] as Vec3) : value;
  const nextPresent: ExplorationOverrides = sceneForCanonicalize
    ? canonicalizeExplorationOverrides(sceneForCanonicalize, state.present, objectId, cleanVal)
    : { ...state.present, [objectId]: cleanVal };
  if (overridesEqual(state.present, nextPresent)) {
    return state;
  }
  const nextPast = [...state.past, state.present];
  const cappedPast = nextPast.length > maxPast ? nextPast.slice(nextPast.length - maxPast) : nextPast;
  return {
    past: cappedPast,
    present: nextPresent,
    future: [],
    isModified: !isExplorationOverridesEmpty(nextPresent),
  };
}

export function undoExploration(state: ExplorationHistoryState): ExplorationHistoryState {
  if (state.past.length === 0) return state;
  const previous = state.past[state.past.length - 1]!;
  return {
    past: state.past.slice(0, -1),
    present: previous,
    future: [state.present, ...state.future],
    isModified: !isExplorationOverridesEmpty(previous),
  };
}

export function redoExploration(state: ExplorationHistoryState): ExplorationHistoryState {
  if (state.future.length === 0) return state;
  const next = state.future[0]!;
  return {
    past: [...state.past, state.present],
    present: next,
    future: state.future.slice(1),
    isModified: !isExplorationOverridesEmpty(next),
  };
}

export function restoreExplorationOriginal(): ExplorationHistoryState {
  return createExplorationHistory();
}

export function summarizeSceneCapabilities(
  scene: Scene3D,
): Record<string, DirectManipulationCapability["mode"]> {
  const map = analyzeSceneExplorationCapabilities(scene);
  const out: Record<string, DirectManipulationCapability["mode"]> = {};
  for (const [id, cap] of map.entries()) {
    out[id] = cap.mode;
  }
  return out;
}

export function summarizeSceneClassifications(
  scene: Scene3D,
): Record<string, CapabilityClassification> {
  const map = analyzeSceneExplorationCapabilities(scene);
  const out: Record<string, CapabilityClassification> = {};
  for (const [id, cap] of map.entries()) {
    out[id] = cap.classification ?? (cap.mode === "selection_only" ? "SELECTION_ONLY" : "CONSTRAINED_EDITABLE");
  }
  return out;
}
