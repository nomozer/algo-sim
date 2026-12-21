import {
  auxiliaryHiddenAt,
  auxiliaryObjects,
  implicitMidpointHostSegmentsAt,
  measurementOnlyLinesAt,
  ungroundedFreePointIdsAt,
} from "../scene3d-auxiliary";
import {
  DEFAULT_ANNOTATION_VIEW,
  annotationsAt,
  isCoplanarOrRedundantRightAngleMarker,
  projectionWitnessesAt,
  resolveVisibleEqualSegmentMarks,
  witnessesShown,
  type WitnessShown,
} from "../scene3d-annotations";
import {
  altitudeConstructionsAt,
  angleArcPoints,
  angleConstructionsAt,
  type AngleConstructionShown,
} from "../scene3d-angle-construction";
import { veKhongGian } from "../scene3d-chart";
import {
  doanDuongThang,
  diemNeoDuongThang,
  hopLeScene3D,
  isObjectActiveAtStepByContract,
  measurementOnlyPlanes,
  objectsAt,
  toNumber,
  toVec3,
  vatThietDienTaiBuoc,
  type Scene3D,
  type SceneObject,
  type Vec3,
} from "../scene3d-model";
import { kyHieu, kyHieuDiem, veTrenKhung } from "../scene3d-presentation";
import { vaiTroKhoi, vaiTroMien } from "../scene3d-roles";
import { diemTaiDinhThietDien, laDiemPhuDungMatPhang } from "../scene3d-subentities";
import {
  computeIllustrationFingerprint,
  resolveIllustrationState,
} from "./illustration-identity";
import {
  adaptiveLabelSizing,
  formatGroundedPlaneLabel,
  formatGroundedPointLabel,
  placeIllustrationLabels,
  type LabelCandidateInput,
} from "./illustration-labels";
import {
  add3,
  buildDisplayUpQuat,
  buildOrthoBasis,
  cross3,
  dot3,
  extractCurvedVolume,
  finite3,
  isExplicitOxyzScenePure,
  len3,
  norm3,
  orthonormalTangentBasis,
  projectOrtho,
  rotateByQuat,
  safeVec3,
  scale3,
  sub3,
  type CurvedVolume,
  type Quat4,
} from "./illustration-math";
import {
  buildOrthoTriangles,
  classifySegmentSpansOrtho,
  computeCurvedSilhouetteGenerators,
  sampleAndClassifyLoop,
} from "./illustration-occlusion";
import {
  ILLUSTRATION_PALETTE,
  ILLUSTRATION_PIPELINE_VERSION,
  ILLUSTRATION_VIEWBOX_H,
  ILLUSTRATION_VIEWBOX_W,
  type IllustrationModeOptions,
  type IllustrationModeResult,
  type IllustrationPrimitive,
  type IllustrationQualityDiagnostic,
  type IllustrationRejectReason,
  type IllustrationScenePlan,
  type SvgCircleItem,
  type SvgLineItem,
  type SvgPathItem,
  type SvgPolygonItem,
  type SvgPolylineItem,
  type SvgVertexDotItem,
} from "./illustration-types";
import {
  buildViewpointContext,
  canonicalSegKey3,
  extractSemanticTargets,
  selectAdaptiveViewpoint,
} from "./illustration-viewpoint";

function round2(n: number): number {
  return Number(n.toFixed(2));
}

// Strip XML-illegal control characters and escape every XML metacharacter against SVG injection.
const XML_CONTROL_CHARS_RE = /[\u0000-\u0008\u000B\u000C\u000E-\u001F\u007F]/g;

export function escapeXml(str: string): string {
  return str
    .replace(XML_CONTROL_CHARS_RE, "")
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;")
    .replace(/'/g, "&#39;");
}

function pointsToAttr(pts: readonly (readonly [number, number])[]): string {
  return pts.map(([x, y]) => `${round2(x)},${round2(y)}`).join(" ");
}

function pathFromPts(pts: readonly (readonly [number, number])[], closed = false): string {
  if (pts.length === 0) return "";
  const cmds = pts.map(([x, y], i) => `${i === 0 ? "M" : "L"} ${round2(x)} ${round2(y)}`);
  if (closed) cmds.push("Z");
  return cmds.join(" ");
}

export function serializeIllustrationSvg(plan: IllustrationScenePlan): string {
  const rows: string[] = [
    `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 ${plan.width} ${plan.height}" width="${plan.width}" height="${plan.height}" fill="none" role="img" aria-label="${escapeXml(plan.ariaLabel)}">`,
  ];

  for (const p of plan.primitives) {
    if (p.kind === "polygon") {
      const attrs = [
        `points="${pointsToAttr(p.points)}"`,
        `fill="${escapeXml(p.fill)}"`,
        p.stroke ? `stroke="${escapeXml(p.stroke)}"` : `stroke="none"`,
        `stroke-width="${p.strokeWidth ?? 1}"`,
        `stroke-linejoin="round"`,
        p.strokeDasharray ? `stroke-dasharray="${escapeXml(p.strokeDasharray)}"` : "",
        p.strokeOpacity !== undefined ? `stroke-opacity="${p.strokeOpacity}"` : "",
      ].filter(Boolean);
      rows.push(`  <polygon ${attrs.join(" ")} />`);
    } else if (p.kind === "circle") {
      const attrs = [
        `cx="${round2(p.cx)}"`,
        `cy="${round2(p.cy)}"`,
        `r="${round2(p.r)}"`,
        `fill="${escapeXml(p.fill)}"`,
        `stroke="${escapeXml(p.stroke)}"`,
        `stroke-width="${p.strokeWidth}"`,
        p.strokeOpacity !== undefined ? `stroke-opacity="${p.strokeOpacity}"` : "",
      ].filter(Boolean);
      rows.push(`  <circle ${attrs.join(" ")} />`);
    } else if (p.kind === "path") {
      const attrs = [
        `d="${escapeXml(p.d)}"`,
        `fill="${escapeXml(p.fill ?? "none")}"`,
        `stroke="${escapeXml(p.stroke)}"`,
        `stroke-width="${p.strokeWidth}"`,
        `stroke-linecap="round"`,
        `stroke-linejoin="round"`,
        p.strokeDasharray ? `stroke-dasharray="${escapeXml(p.strokeDasharray)}"` : "",
        p.strokeOpacity !== undefined ? `stroke-opacity="${p.strokeOpacity}"` : "",
      ].filter(Boolean);
      rows.push(`  <path ${attrs.join(" ")} />`);
    } else if (p.kind === "line") {
      const attrs = [
        `x1="${round2(p.x1)}"`,
        `y1="${round2(p.y1)}"`,
        `x2="${round2(p.x2)}"`,
        `y2="${round2(p.y2)}"`,
        `stroke="${escapeXml(p.stroke)}"`,
        `stroke-width="${p.strokeWidth}"`,
        `stroke-linecap="round"`,
        p.strokeDasharray ? `stroke-dasharray="${escapeXml(p.strokeDasharray)}"` : "",
        p.strokeOpacity !== undefined ? `stroke-opacity="${p.strokeOpacity}"` : "",
      ].filter(Boolean);
      rows.push(`  <line ${attrs.join(" ")} />`);
    } else if (p.kind === "polyline") {
      const attrs = [
        `points="${pointsToAttr(p.points)}"`,
        `fill="none"`,
        `stroke="${escapeXml(p.stroke)}"`,
        `stroke-width="${p.strokeWidth}"`,
        `stroke-linecap="round"`,
        `stroke-linejoin="round"`,
        p.strokeOpacity !== undefined ? `stroke-opacity="${p.strokeOpacity}"` : "",
      ].filter(Boolean);
      rows.push(`  <polyline ${attrs.join(" ")} />`);
    } else if (p.kind === "dot") {
      rows.push(
        `  <circle cx="${round2(p.cx)}" cy="${round2(p.cy)}" r="${round2(p.r)}" fill="${escapeXml(p.fill)}" stroke="${ILLUSTRATION_PALETTE.haloStroke}" stroke-width="0.8" />`,
      );
    } else if (p.kind === "label") {
      const styleAttr = p.fontStyle === "italic" ? ` font-style="italic"` : "";
      const textContent = p.subscript
        ? `${escapeXml(p.text)}<tspan font-size="${round2(p.fontSize * 0.72)}" dy="1.8">${escapeXml(p.subscript)}</tspan>`
        : escapeXml(p.text);
      rows.push(
        `  <text x="${round2(p.x)}" y="${round2(p.y)}" font-family="${ILLUSTRATION_PALETTE.fontFamily}" font-size="${p.fontSize}" font-weight="${p.fontWeight}"${styleAttr} fill="${escapeXml(p.fill)}" text-anchor="middle" dominant-baseline="central" paint-order="stroke" stroke="${ILLUSTRATION_PALETTE.haloStroke}" stroke-width="2.5" stroke-linejoin="round">${textContent}</text>`,
      );
    }
  }
  rows.push("</svg>");
  return rows.join("\n");
}

function segKey(a: Vec3, b: Vec3): string {
  const ka = a.map((v) => v.toFixed(4)).join(",");
  const kb = b.map((v) => v.toFixed(4)).join(",");
  return ka <= kb ? `${ka}|${kb}` : `${kb}|${ka}`;
}

function isPointOnPolyEdge(p: Vec3, a: Vec3, b: Vec3, tol: number): boolean {
  const ab = sub3(b, a);
  const lenSq = dot3(ab, ab);
  if (!(lenSq > 1e-12)) return false;
  const t = dot3(sub3(p, a), ab) / lenSq;
  if (t < -1e-4 || t > 1 + 1e-4) return false;
  const proj = add3(a, scale3(ab, t));
  return len3(sub3(p, proj)) <= tol;
}

function segmentMatchesAny(
  a: Vec3,
  b: Vec3,
  refs: readonly (readonly [Vec3, Vec3])[],
): boolean {
  const tol = 1e-3 * Math.max(1, len3(sub3(b, a)));
  return refs.some(([ra, rb]) => isPointOnPolyEdge(a, ra, rb, tol) && isPointOnPolyEdge(b, ra, rb, tol));
}

function conicBoundingPoints(visibleObjects: readonly SceneObject[], quat: Quat4): Vec3[] {
  const points: Vec3[] = [];
  for (const o of visibleObjects) {
    if (o.type === "circle3" && o.center && o.normal && o.radius_sq) {
      const c = safeVec3(o.center, quat);
      const n = safeVec3(o.normal, quat);
      const r = Math.sqrt(Math.max(0, toNumber(o.radius_sq)));
      if (c && n && r > 1e-6) {
        const [e1, e2] = orthonormalTangentBasis(n);
        for (let k = 0; k < 8; k += 1) {
          const th = (k * Math.PI) / 4;
          points.push(add3(c, add3(scale3(e1, r * Math.cos(th)), scale3(e2, r * Math.sin(th)))));
        }
      }
    } else if (o.type === "ellipse3" && o.center && o.major_dir && o.minor_dir) {
      const c = safeVec3(o.center, quat);
      const m1 = safeVec3(o.major_dir, quat);
      const m2 = safeVec3(o.minor_dir, quat);
      const a = Math.sqrt(Math.max(0, toNumber(o.semi_major_sq ?? "0")));
      const b = Math.sqrt(Math.max(0, toNumber(o.semi_minor_sq ?? "0")));
      if (c && m1 && m2 && a > 1e-6 && b > 1e-6) {
        const u1 = norm3(m1);
        const u2 = norm3(m2);
        for (let k = 0; k < 8; k += 1) {
          const th = (k * Math.PI) / 4;
          points.push(add3(c, add3(scale3(u1, a * Math.cos(th)), scale3(u2, b * Math.sin(th)))));
        }
      }
    }
  }
  return points;
}

function computeClippedPlaneQuad(
  plane: SceneObject,
  visibleObjects: readonly SceneObject[],
  quat: Quat4,
  solidVertices3: readonly Vec3[],
  coreCenter: Vec3,
  coreRadius: number,
  basisDir: Vec3,
  isConicCuttingPlane = false,
): { readonly poly: Vec3[]; readonly show: boolean } {
  const ptRaw = plane.point ? safeVec3(plane.point, quat) : null;
  const nRaw = plane.normal ? safeVec3(plane.normal, quat) : null;
  if (!ptRaw || !nRaw || len3(nRaw) < 1e-9) return { poly: [], show: false };
  const n = norm3(nRaw);

  if (Math.abs(dot3(n, basisDir)) < 0.08) return { poly: [], show: false };

  const allRelevant: Vec3[] = [...solidVertices3];
  for (const o of visibleObjects) {
    if (o.type === "point3" && o.xyz) {
      const p = safeVec3(o.xyz, quat);
      if (p) allRelevant.push(p);
    } else if (o.type === "section" && o.polygon) {
      for (const v of o.polygon) {
        const p = safeVec3(v, quat);
        if (p) allRelevant.push(p);
      }
    } else if (o.type === "circle3" && o.center) {
      const c = safeVec3(o.center, quat);
      const r = o.radius_sq ? Math.sqrt(Math.max(0, toNumber(o.radius_sq))) : 0;
      if (c) {
        allRelevant.push(c);
        if (r > 0 && o.normal) {
          const cn = norm3(safeVec3(o.normal, quat) ?? [0, 0, 1]);
          const [u1, u2] = orthonormalTangentBasis(cn);
          allRelevant.push(add3(c, scale3(u1, r)), add3(c, scale3(u1, -r)));
          allRelevant.push(add3(c, scale3(u2, r)), add3(c, scale3(u2, -r)));
        }
      }
    } else if (o.type === "ellipse3" && o.center && o.major_dir && o.minor_dir) {
      const c = safeVec3(o.center, quat);
      const md = norm3(safeVec3(o.major_dir, quat) ?? [1, 0, 0]);
      const nd = norm3(safeVec3(o.minor_dir, quat) ?? [0, 1, 0]);
      const a = Math.sqrt(Math.max(0, toNumber(o.semi_major_sq ?? "0")));
      const b = Math.sqrt(Math.max(0, toNumber(o.semi_minor_sq ?? "0")));
      if (c && a > 0 && b > 0) {
        allRelevant.push(
          add3(c, scale3(md, a)),
          add3(c, scale3(md, -a)),
          add3(c, scale3(nd, b)),
          add3(c, scale3(nd, -b)),
        );
      }
    }
  }
  const ptsForBounds = allRelevant.length > 0 ? allRelevant : [coreCenter];

  const onPlaneTol = Math.max(coreRadius, 1) * 1e-3;
  const onPlanePts = ptsForBounds.filter((p) => Math.abs(dot3(sub3(p, ptRaw), n)) <= onPlaneTol);
  const seedPts = onPlanePts.length >= 3 ? onPlanePts : ptsForBounds;

  const [e1, e2] = orthonormalTangentBasis(n);
  let uAxis = e1;
  let vAxis = e2;
  const horiz = cross3(n, [0, 0, 1]);
  if (len3(horiz) > 1e-4) {
    uAxis = norm3(horiz);
    vAxis = norm3(cross3(n, uAxis));
  }

  let loU = Infinity;
  let hiU = -Infinity;
  let loV = Infinity;
  let hiV = -Infinity;
  for (const p of seedPts) {
    const rel = sub3(p, ptRaw);
    const proj = sub3(rel, scale3(n, dot3(rel, n)));
    const u = dot3(proj, uAxis);
    const v = dot3(proj, vAxis);
    if (u < loU) loU = u;
    if (u > hiU) hiU = u;
    if (v < loV) loV = v;
    if (v > hiV) hiV = v;
  }

  const rawSpanU = hiU - loU;
  const rawSpanV = hiV - loV;
  const compactConic = isConicCuttingPlane && onPlanePts.length >= 4 && Math.max(rawSpanU, rawSpanV) > 1e-4;
  const maxHalf = compactConic
    ? Math.max(coreRadius * 0.92, Math.max(rawSpanU, rawSpanV) * 0.5 + 0.35)
    : Math.max(coreRadius * 1.15, 0.8);
  const minHalf = compactConic
    ? Math.max(Math.max(rawSpanU, rawSpanV) * 0.5 + Math.min(coreRadius * 0.14, 0.4), coreRadius * 0.32, 0.35)
    : Math.max(coreRadius * 0.56, 0.5);
  const pad = compactConic
    ? Math.max(0.16, Math.min(Math.max(rawSpanU, rawSpanV) * 0.16, coreRadius * 0.14))
    : Math.max(0.24, Math.min(coreRadius * 0.2, 0.65));

  const midU = (loU + hiU) / 2;
  const midV = (loV + hiV) / 2;
  const halfU = Math.min(maxHalf, Math.max(minHalf, rawSpanU / 2 + pad));
  const halfV = Math.min(maxHalf * 0.9, Math.max(minHalf * 0.85, rawSpanV / 2 + pad));

  const centerOnPlane = add3(ptRaw, add3(scale3(uAxis, midU), scale3(vAxis, midV)));
  if (len3(sub3(centerOnPlane, coreCenter)) > Math.max(coreRadius * 2.2, 3.0)) {
    return { poly: [], show: false };
  }

  const corners: Vec3[] = [
    add3(centerOnPlane, add3(scale3(uAxis, -halfU), scale3(vAxis, -halfV))),
    add3(centerOnPlane, add3(scale3(uAxis, halfU), scale3(vAxis, -halfV))),
    add3(centerOnPlane, add3(scale3(uAxis, halfU), scale3(vAxis, halfV))),
    add3(centerOnPlane, add3(scale3(uAxis, -halfU), scale3(vAxis, halfV))),
  ];
  return { poly: corners, show: true };
}

function findMatchingSolidFace(
  plane: SceneObject,
  solid: SceneObject,
  byId: ReadonlyMap<string, SceneObject>,
  quat: Quat4,
): Vec3[] | null {
  if (!solid.faces || !solid.vertices) return null;
  const rotVerts = solid.vertices.map((v) => rotateByQuat(toVec3(v), quat));
  const pDeps = (plane.depends ?? []).filter((id) => byId.get(id)?.type === "point3");
  if (pDeps.length >= 3 && solid.vertex_ids) {
    const depSet = new Set(pDeps);
    for (const face of solid.faces) {
      const fIds = face.map((i) => solid.vertex_ids![i]).filter(Boolean);
      const fPts = face.map((i) => rotVerts[i]).filter((v): v is Vec3 => Boolean(v));
      if (fPts.length >= 3 && (pDeps.every((id) => fIds.includes(id)) || fIds.every((id) => depSet.has(id)))) {
        return fPts;
      }
    }
  }
  if (!plane.point || !plane.normal) return null;
  const pt = rotateByQuat(toVec3(plane.point), quat);
  const n = norm3(rotateByQuat(toVec3(plane.normal), quat));
  if (len3(n) < 0.5) return null;
  const tol = 1e-4 * Math.max(1, len3(sub3(rotVerts[0]!, rotVerts[1] ?? rotVerts[0]!)));
  for (const face of solid.faces) {
    const fPts = face.map((i) => rotVerts[i]).filter((v): v is Vec3 => Boolean(v));
    if (fPts.length >= 3 && fPts.every((v) => Math.abs(dot3(sub3(v, pt), n)) <= tol)) {
      return fPts;
    }
  }
  return null;
}

function samePlaneSignature(
  a: SceneObject,
  b: SceneObject,
  quat: Quat4,
): boolean {
  if (!a.point || !a.normal || !b.point || !b.normal) return false;
  const na = norm3(rotateByQuat(toVec3(a.normal), quat));
  const nb = norm3(rotateByQuat(toVec3(b.normal), quat));
  if (Math.abs(dot3(na, nb)) < 0.995) return false;
  const pa = rotateByQuat(toVec3(a.point), quat);
  const pb = rotateByQuat(toVec3(b.point), quat);
  return Math.abs(dot3(sub3(pa, pb), na)) < 1e-3;
}

function isPlaneRetiredOrSolidDuplicate(
  scene: Scene3D,
  pl: SceneObject,
  step: number,
): boolean {
  if (pl.type !== "plane3") return false;
  if (pl.surface_role === "AUXILIARY_PLANE") {
    return isObjectActiveAtStepByContract(scene, pl, step) === false;
  }
  if (
    pl.coincides_with_solid_face === true
    || pl.visual_role === "solid_face_plane"
    || pl.surface_role === "SOLID_FACE"
  ) {
    return true;
  }
  const lc = pl.visibility_lifecycle as
    | {
        hide_after_step?: number | null;
        reappear_steps?: number[];
        lifecycle_reason?: string;
      }
    | undefined;
  if (lc?.lifecycle_reason === "retired_after_solid_face_reference") {
    return true;
  }
  const contractActive = isObjectActiveAtStepByContract(scene, pl, step);
  if (contractActive === false) {
    return true;
  }
  if (contractActive === true) {
    return false;
  }
  const reappear = new Set((lc?.reappear_steps ?? []).map((x) => Number(x)));
  const ha = lc?.hide_after_step;
  if (typeof ha === "number" && ha >= 0 && step > ha && !reappear.has(step)) {
    return true;
  }
  if (!reappear.has(step)) {
    for (const fst of scene.formation?.steps ?? []) {
      const si = typeof fst.step_index === "number" ? fst.step_index : -1;
      if (si <= step && (fst.retired_ids ?? []).includes(pl.id)) {
        return true;
      }
    }
  }
  return false;
}

function buildBoundedCuttingSheetPoly(
  pl: SceneObject,
  visibleObjects: readonly SceneObject[],
  quat: Quat4,
  solidVerts3: readonly Vec3[],
  coreCenter3: Vec3,
  coreRadius3: number,
  basisDir: Vec3,
  byId: ReadonlyMap<string, SceneObject>,
): Vec3[] | null {
  if (Array.isArray(pl.polygon) && pl.polygon.length >= 3) {
    const pts = pl.polygon.map((v) => safeVec3(v, quat)).filter((x): x is Vec3 => Boolean(x));
    if (pts.length >= 3) return pts;
  }
  const isCuttingSheet =
    pl.surface_role === "CUTTING_PLANE"
    || (pl.formation_roles ?? []).includes("CONSTRUCT_CUTTING_OBJECT");
  if (!isCuttingSheet) {
    const depPts: Vec3[] = [];
    const seenKeys = new Set<string>();
    const visSet = new Set(visibleObjects.map((x) => x.id));
    for (const depId of pl.depends ?? []) {
      if (!visSet.has(depId)) continue;
      const depObj = byId.get(depId);
      if (!depObj || depObj.type !== "point3" || !depObj.xyz) continue;
      const p3 = safeVec3(depObj.xyz, quat);
      if (!p3) continue;
      const key = p3.map((c) => c.toFixed(4)).join("|");
      if (!seenKeys.has(key)) {
        seenKeys.add(key);
        depPts.push(p3);
      }
    }
    if (depPts.length >= 3) {
      const p0 = depPts[0]!;
      const p1 = depPts[1]!;
      const rawN = pl.normal ? safeVec3(pl.normal, quat) : cross3(sub3(p1, p0), sub3(depPts[2]!, p0));
      const nLen = rawN ? len3(rawN) : 0;
      if (rawN && nLen > 1e-6) {
        const n = norm3(rawN);
        const areaCheck = depPts.slice(2).some((pk) => len3(cross3(sub3(p1, p0), sub3(pk, p0))) > 1e-5);
        if (areaCheck) {
          const [uAxis, vAxis] = orthonormalTangentBasis(n);
          const cx = depPts.reduce((s, p) => s + p[0], 0) / depPts.length;
          const cy = depPts.reduce((s, p) => s + p[1], 0) / depPts.length;
          const cz = depPts.reduce((s, p) => s + p[2], 0) / depPts.length;
          const center: Vec3 = [cx, cy, cz];
          const sorted = [...depPts].sort((a, b) => {
            const da = sub3(a, center);
            const db = sub3(b, center);
            return Math.atan2(dot3(da, vAxis), dot3(da, uAxis)) - Math.atan2(dot3(db, vAxis), dot3(db, uAxis));
          });
          return sorted;
        }
      }
    }
  }
  const clipped = computeClippedPlaneQuad(
    pl,
    visibleObjects,
    quat,
    solidVerts3,
    coreCenter3,
    coreRadius3,
    basisDir,
    false,
  );
  return clipped.show && clipped.poly.length >= 3 ? clipped.poly : null;
}

function resolveLinearEndpointsWorld(
  obj: SceneObject,
  byId: ReadonlyMap<string, SceneObject>,
): readonly [Vec3, Vec3] | null {
  if (obj.type === "segment3") {
    const pa = obj.point_a ?? obj.endpoints?.[0];
    const pb = obj.point_b ?? obj.endpoints?.[1];
    if (pa && pb) return [toVec3(pa), toVec3(pb)];
    const pts = (obj.endpoint_ids ?? obj.depends ?? [])
      .map((id) => byId.get(id))
      .filter((x): x is SceneObject => Boolean(x && x.type === "point3" && x.xyz));
    if (pts.length >= 2) return [toVec3(pts[0]!.xyz!), toVec3(pts[1]!.xyz!)];
    return null;
  }
  if (obj.type === "line3") {
    if (obj.point && obj.direction) {
      const p0 = toVec3(obj.point);
      const d = toVec3(obj.direction);
      if (len3(d) > 1e-8) return [p0, add3(p0, d)];
    }
    const pts = (obj.endpoint_ids ?? obj.depends ?? [])
      .map((id) => byId.get(id))
      .filter((x): x is SceneObject => Boolean(x && x.type === "point3" && x.xyz));
    if (pts.length >= 2) return [toVec3(pts[0]!.xyz!), toVec3(pts[1]!.xyz!)];
  }
  return null;
}

function pointOnWorldLine(p: Vec3, a: Vec3, b: Vec3): boolean {
  const ab = sub3(b, a);
  const lenAb = len3(ab);
  if (!(lenAb > 1e-7)) return false;
  return len3(cross3(sub3(p, a), ab)) <= 1e-4 * Math.max(1, lenAb) * Math.max(1, len3(sub3(p, a)));
}

function planePointAndNormalWorld(
  plObj: SceneObject,
): { readonly p0: Vec3; readonly n: Vec3 } | null {
  if (plObj.point && plObj.normal) {
    const n = toVec3(plObj.normal);
    const l = len3(n);
    if (l > 1e-8) return { p0: toVec3(plObj.point), n: norm3(n) };
  }
  const verts = plObj.polygon ?? plObj.vertices ?? [];
  if (verts.length >= 3) {
    const v0 = toVec3(verts[0]!);
    const v1 = toVec3(verts[1]!);
    const v2 = toVec3(verts[2]!);
    const n = cross3(sub3(v1, v0), sub3(v2, v0));
    if (len3(n) > 1e-8) return { p0: v0, n: norm3(n) };
  }
  return null;
}

function supplementalWitnessAnglesAt(
  scene: Scene3D,
  step: number,
  rawVisible: readonly SceneObject[],
  presentIds: ReadonlySet<string>,
  byId: ReadonlyMap<string, SceneObject>,
  existingAngles: readonly AngleConstructionShown[],
  targetAngleIds: ReadonlySet<string>,
): AngleConstructionShown[] {
  const out: AngleConstructionShown[] = [];
  const coveredVertices = new Set<string>(
    existingAngles.map((a) => a.vertex.map((c) => c.toFixed(4)).join("|")),
  );
  const pushCandidate = (
    id: string,
    relation: AngleConstructionShown["relation"],
    v: Vec3,
    armA: Vec3,
    armB: Vec3,
    acuteOnly: boolean,
  ) => {
    const d0 = sub3(armA, v);
    let d1 = sub3(armB, v);
    const l0 = len3(d0);
    const l1 = len3(d1);
    if (!(l0 > 1e-5 && l1 > 1e-5)) return;
    let cosT = dot3(d0, d1) / (l0 * l1);
    let bEnd = armB;
    if (acuteOnly && cosT < -1e-6) {
      d1 = scale3(d1, -1);
      bEnd = add3(v, d1);
      cosT = -cosT;
    }
    if (Math.abs(cosT) > 0.996 || Math.abs(cosT) < 0.025) return;
    const vk = v.map((c) => c.toFixed(4)).join("|");
    if (coveredVertices.has(vk)) return;
    coveredVertices.add(vk);
    out.push({ id, relation, vertex: v, arms: [armA, bEnd], rightAngles: [] });
  };

  // 1) Explicit structural witness metadata on formation steps up to `step`
  const fSteps = scene.formation?.steps ?? [];
  for (let i = fSteps.length - 1; i >= 0; i -= 1) {
    const fst = fSteps[i];
    if (!fst) continue;
    const sIdx = typeof fst.step_index === "number" ? fst.step_index : i;
    if (sIdx > step) continue;
    const meta = fst.angle_witness_meta;
    if (!meta || meta.arc_expected === false) continue;
    const vId = meta.vertex_id ?? meta.apex_id ?? meta.foot_id;
    if (!vId || !presentIds.has(vId)) continue;
    const vPt = byId.get(vId);
    if (!vPt?.xyz) continue;

    const resolveTip = (rayId: string | undefined, tipId: string | undefined): Vec3 | null => {
      if (tipId && presentIds.has(tipId)) {
        const tp = byId.get(tipId);
        if (tp?.xyz) return toVec3(tp.xyz);
      }
      if (rayId && presentIds.has(rayId)) {
        const ro = byId.get(rayId);
        if (ro) {
          const eps = ro.endpoint_ids ?? ro.depends ?? [];
          if (eps.length >= 2 && (eps[0] === vId || eps[1] === vId)) {
            const otherId = eps[0] === vId ? eps[1] : eps[0];
            if (otherId && presentIds.has(otherId)) {
              const op = byId.get(otherId);
              if (op?.xyz) return toVec3(op.xyz);
            }
          }
        }
      }
      return null;
    };

    const a0 = resolveTip(meta.ray1_id, meta.tip1_id);
    const a1 = resolveTip(meta.ray2_id, meta.tip2_id);
    if (!a0 || !a1) continue;
    const gk = String(meta.goal_kind ?? "");
    const rel: AngleConstructionShown["relation"] =
      gk === "angle_line_plane"
        ? "line_plane"
        : gk === "dihedral_angle" || gk === "angle_plane_plane"
          ? "plane_plane"
          : "line_line";
    pushCandidate(
      meta.goal_id ?? `angle_meta:${sIdx}`,
      rel,
      toVec3(vPt.xyz),
      a0,
      a1,
      rel !== "plane_plane" && !meta.is_obtuse,
    );
  }

  // 2) Active target angle quantities on dynamic planner scenes (`annotation.kind === "angle"`)
  const qtyStepMap = new Map<string, number>();
  for (let i = 0; i < fSteps.length; i += 1) {
    const fst = fSteps[i];
    if (!fst) continue;
    const sIdx = typeof fst.step_index === "number" ? fst.step_index : i;
    for (const rid of [...(fst.readout_ids ?? []), ...(fst.created_ids ?? [])]) {
      if (rid && !qtyStepMap.has(rid)) qtyStepMap.set(rid, sIdx);
    }
  }
  for (const ev of scene.events ?? []) {
    if (ev.object && (ev.semantic_kind === "FINAL_RESULT" || ev.action === "MEASURE" || ev.action === "READOUT") && !qtyStepMap.has(ev.object)) {
      qtyStepMap.set(ev.object, ev.step_index);
    }
  }

  for (const q of scene.objects) {
    if (q.type !== "quantity" || q.value === "0") continue;
    if (!targetAngleIds.has(q.id) && q.annotation?.kind !== "angle") continue;
    const qStep = qtyStepMap.get(q.id);
    if (qStep !== undefined && qStep > step) continue;
    const isAngleLike =
      q.annotation?.kind === "angle"
      || /cos|sin|tan|góc/iu.test(`${q.notation ?? ""} ${q.label ?? ""} ${q.role ?? ""}`);
    if (!isAngleLike) continue;

    const depIds = [...new Set([...(q.depends ?? []), ...(q.annotation?.subject_ids ?? [])])];
    const depObjs = depIds.map((id) => byId.get(id)).filter((x): x is SceneObject => Boolean(x));

    // 2A. Line-plane angle witness (vertex = l ∩ P, projection foot H ∈ P with V-H ⟂ H-vertex)
    const onePlane = depObjs.find((d) => (d.type === "plane3" || d.type === "polygon3") && presentIds.has(d.id));
    const oneLine = depObjs.find((d) => {
      if ((d.type !== "line3" && d.type !== "segment3") || !presentIds.has(d.id)) return false;
      if (!onePlane) return true;
      const pl = planePointAndNormalWorld(onePlane);
      const lin = resolveLinearEndpointsWorld(d, byId);
      if (!pl || !lin) return false;
      const dir = sub3(lin[1], lin[0]);
      const dLen = len3(dir);
      // Skip the perpendicular altitude itself when searching for the inclined studied line
      return dLen > 1e-7 && Math.abs(dot3(dir, pl.n)) / dLen < 0.999;
    });

    if (oneLine && onePlane) {
      const pl = planePointAndNormalWorld(onePlane);
      const lin = resolveLinearEndpointsWorld(oneLine, byId);
      if (pl && lin) {
        const interPt = rawVisible.find((p) => {
          if (p.type !== "point3" || !p.xyz) return false;
          const pv = toVec3(p.xyz);
          return pointOnWorldLine(pv, lin[0], lin[1]) && Math.abs(dot3(sub3(pv, pl.p0), pl.n)) <= 1e-3;
        });
        if (interPt?.xyz) {
          const vPos = toVec3(interPt.xyz);
          for (const seg of rawVisible) {
            if (seg.type !== "segment3") continue;
            const eps = seg.endpoint_ids ?? seg.depends ?? [];
            if (eps.length < 2 || (eps[0] !== interPt.id && eps[1] !== interPt.id)) continue;
            const footId = eps[0] === interPt.id ? eps[1] : eps[0];
            if (!footId || !presentIds.has(footId)) continue;
            const footPt = byId.get(footId);
            if (!footPt?.xyz) continue;
            const fPos = toVec3(footPt.xyz);
            if (Math.abs(dot3(sub3(fPos, pl.p0), pl.n)) > 1e-3 || len3(sub3(vPos, fPos)) < 1e-5) continue;
            const topPt = rawVisible.find((cand) => {
              if (cand.type !== "point3" || !cand.xyz || cand.id === interPt.id || cand.id === footId) return false;
              const tPos = toVec3(cand.xyz);
              if (!pointOnWorldLine(tPos, lin[0], lin[1])) return false;
              const tf = sub3(tPos, fPos);
              const vf = sub3(vPos, fPos);
              const ltf = len3(tf);
              const lvf = len3(vf);
              return ltf > 1e-5 && lvf > 1e-5 && Math.abs(dot3(tf, vf)) <= 1e-3 * ltf * lvf;
            });
            if (topPt?.xyz) {
              pushCandidate(`qty_lp:${q.id}`, "line_plane", vPos, toVec3(topPt.xyz), fPos, true);
              break;
            }
          }
        }
      }
    }

    // 2B. Two intersecting lines
    const twoLines = depObjs.filter((d) => (d.type === "line3" || d.type === "segment3") && presentIds.has(d.id));
    if (twoLines.length === 2) {
      const l0 = resolveLinearEndpointsWorld(twoLines[0]!, byId);
      const l1 = resolveLinearEndpointsWorld(twoLines[1]!, byId);
      if (l0 && l1) {
        const vPt = rawVisible.find((p) => {
          if (p.type !== "point3" || !p.xyz) return false;
          const pv = toVec3(p.xyz);
          return pointOnWorldLine(pv, l0[0], l0[1]) && pointOnWorldLine(pv, l1[0], l1[1]);
        });
        if (vPt?.xyz) {
          const vw = toVec3(vPt.xyz);
          const pickTip = (ep: readonly [Vec3, Vec3]): Vec3 =>
            len3(sub3(ep[1], vw)) >= len3(sub3(ep[0], vw)) ? ep[1] : ep[0];
          pushCandidate(`qty_ll:${q.id}`, "line_line", vw, pickTip(l0), pickTip(l1), true);
        }
      }
    }
  }

  return out;
}

function emptyFailResult(
  reason: IllustrationRejectReason,
  corePointCount = 0,
): IllustrationModeResult {
  const validProjection = reason === "ok";
  return {
    ok: false,
    reason,
    diagnostic: {
      pipelineVersion: ILLUSTRATION_PIPELINE_VERSION,
      passed: false,
      reason,
      corePointCount,
      coreSpanX: 0,
      coreSpanY: 0,
      fillRatioX: 0,
      fillRatioY: 0,
      outOfFrameCount: 0,
      overlapCount: 0,
      crowdedLabelCount: 0,
      minLabelGapPx: null,
      labelPointCollisionCount: 0,
      labelEdgeCollisionCount: 0,
      labelAxisCollisionCount: 0,
      bookmarkCollisionCount: 0,
      mathematicalFidelity: {
        passed: false,
        validProjection,
        finiteCoordinates: reason !== "non_finite_projection",
        zeroFabricatedSections: true,
        sourcePreserved: true,
      },
      visualQuality: {
        passed: false,
        fillRatioX: 0,
        fillRatioY: 0,
        outOfFrameCount: 0,
        overlapCount: 0,
        crowdedLabelCount: 0,
        minLabelGapPx: null,
        labelPointCollisionCount: 0,
        labelEdgeCollisionCount: 0,
        labelAxisCollisionCount: 0,
        bookmarkCollisionCount: 0,
      },
      semanticReadability: {
        passed: false,
        hasExplicitTarget: false,
        targetSegmentCount: 0,
        minTargetSegmentPx: null,
        minTargetSegmentForeshorten: null,
        minFocusPlaneOpen: null,
        curvedSilhouetteClear: false,
        auxiliaryClutterRatio: 1,
        fillAreaRatio: 0,
        maxFillRatio: 0,
        labelReadabilityClean: false,
        elevationPositive: false,
      },
    },
  };
}

/**
 * Core pure-presentation `Illustration Mode` pipeline (`svg-illustration/2`):
 * `Scene3D -> veKhongGian -> canonical final step -> adaptive 2D-scored orthographic viewpoint ->
 * exact 3D hidden-edge/curved-contour visibility -> unified label-aware framing & formatting ->
 * Informative Mathematical Illustration SVG`.
 */
export function renderIllustrationMode(options: IllustrationModeOptions): IllustrationModeResult {
  try {
    return renderIllustrationModeInner(options);
  } catch {
    return emptyFailResult("invalid_scene");
  }
}

function renderIllustrationModeInner(options: IllustrationModeOptions): IllustrationModeResult {
  const tStart = typeof performance !== "undefined" ? performance.now() : Date.now();
  const rawScene = options.scene;
  if (!rawScene || !hopLeScene3D(rawScene)) {
    return emptyFailResult("invalid_scene");
  }

  let scene: Scene3D;
  try {
    scene = veKhongGian(rawScene);
  } catch {
    return emptyFailResult("invalid_scene");
  }

  const renderState = resolveIllustrationState(scene, options.stepIndex);
  const step = renderState.renderStepIndex;
  const fingerprint = computeIllustrationFingerprint(scene, step);
  const progress = new Map(
    (scene.formation?.steps[step]?.geometry_progress ?? []).map((item) => [item.object_id, item]),
  );
  const ungrounded = ungroundedFreePointIdsAt(scene, step);
  const rawVisible = objectsAt(scene, step).flatMap((object) => {
    if (ungrounded.has(object.id)) return [];
    const visible = vatThietDienTaiBuoc(object, progress.get(object.id));
    return visible ? [visible] : [];
  });
  const hiddenAux = auxiliaryHiddenAt(scene, step, false, null);
  const measPlanes = measurementOnlyPlanes(scene);
  const measLines = measurementOnlyLinesAt(scene, step);
  const auxMap = auxiliaryObjects(scene);
  const byId = new Map(scene.objects.map((o) => [o.id, o]));
  const quat = buildDisplayUpQuat(rawVisible);

  // Collect all IDs referenced by any measured object for visibility preservation
  const goalDepIds = new Set<string>();
  for (const o of scene.objects) {
    if (o.type === "quantity") {
      for (const dep of o.depends ?? []) {
        goalDepIds.add(dep);
      }
    }
  }

  const visibleSolids = rawVisible.filter(
    (o) =>
      o.type === "solid"
      && !hiddenAux.has(o.id)
      && !o.is_unused_auxiliary
      && o.authoritative !== false,
  );
  const visibleSections = rawVisible.filter(
    (o) =>
      (o.type === "section" || (o.type === "polygon3" && vaiTroMien(o) === "section" && !o.parent))
      && !hiddenAux.has(o.id),
  );
  const hasExplicitSection = visibleSections.length > 0;

  const coordInterceptPolygons = rawVisible.filter(
    (o) =>
      o.type === "polygon3"
      && !o.parent
      && o.surface_role === "AUXILIARY_SURFACE"
      && !(o.formation_roles ?? []).includes("PRODUCE_SECTION_RESULT")
      && visibleSolids.length === 0
      && rawVisible.some((pl) => pl.type === "plane3"),
  );
  const coordInterceptIds = new Set(coordInterceptPolygons.map((o) => o.id));

  const isTargetPlaneObj = (pl: SceneObject) =>
    (pl.display_group ?? []).includes("target")
    || goalDepIds.has(pl.id)
    || scene.objects.some(
      (ref) =>
        (ref.type === "quantity" || ref.type === "segment3" || ref.type === "point3")
        && ((ref.display_group ?? []).includes("target") || Boolean(ref.perpendicular_witness) || goalDepIds.has(ref.id))
        && ((ref.depends ?? []).includes(pl.id)
          || ref.perpendicular_witness?.on === pl.id
          || ref.annotation?.witness?.on === pl.id),
    );

  const visibleObjects = rawVisible.filter((o) => {
    if (!veTrenKhung(o)) {
      return false;
    }
    if (o.is_unused_auxiliary) {
      const keepExplicitPointWitness =
        o.type === "point3"
        && Boolean(o.notation)
        && !hiddenAux.has(o.id)
        && (isObjectActiveAtStepByContract(scene, o, step) === true || o.visual_role === "goal_witness");
      if (!keepExplicitPointWitness) return false;
    }
    if (o.type === "vector3") return false;
    if (hiddenAux.has(o.id)) {
      if ((o.display_group ?? []).includes("sphere_foundation_ref")) {
        return true;
      }
      if (
        o.type === "plane3"
        && !isPlaneRetiredOrSolidDuplicate(scene, o, step)
        && ((o.display_group ?? []).includes("target")
          || goalDepIds.has(o.id)
          || o.surface_role === "AUXILIARY_PLANE"
          || o.surface_role === "CUTTING_PLANE"
          || (o.formation_roles ?? []).includes("CONSTRUCT_CUTTING_OBJECT"))
      ) {
        return true;
      }
      if (o.type === "ellipse3" || (o.type === "circle3" && o.surface_role !== "BASE_REGION")) {
        return true;
      }
      if (
        o.type === "plane3"
        && !isPlaneRetiredOrSolidDuplicate(scene, o, step)
        && rawVisible.some(
          (x) =>
            (x.type === "ellipse3" || (x.type === "circle3" && x.surface_role !== "BASE_REGION"))
            && (x.depends ?? []).includes(o.id),
        )
      ) {
        return true;
      }
      if (o.type === "segment3" && auxMap.get(o.id)?.loai === "dung") {
        const eps = [...(o.endpoint_ids ?? []), ...(o.depends ?? [])]
          .map((id) => byId.get(id))
          .filter((x): x is SceneObject => Boolean(x && x.type === "point3"));
        if (!eps.some((pt) => laDiemPhuDungMatPhang(scene, pt, byId))) {
          return true;
        }
      }
      return false;
    }
    if (o.type === "plane3") {
      if (measPlanes.has(o.id)) return false;
      if (isPlaneRetiredOrSolidDuplicate(scene, o, step)) return false;
      if (o.surface_role === "AUXILIARY_PLANE" && Array.isArray(o.polygon) && o.polygon.length >= 3) return true;
      const isTargetPlane = isTargetPlaneObj(o);
      const dupFace = visibleSolids.some((s) => findMatchingSolidFace(o, s, byId, quat) !== null);
      if (dupFace && !isTargetPlane) return false;
      return true;
    }
    if (o.type === "line3") {
      if (measLines.has(o.id)) return false;
      const isTarget =
        (o.display_group ?? []).includes("target")
        || goalDepIds.has(o.id)
        || Boolean(o.perpendicular_witness);
      const isBoundaryOrInter =
        o.semantic_role === "BOUNDARY_AND_INTERSECTION"
        || (o.depends ?? []).filter((id) => byId.get(id)?.type === "plane3").length >= 2;
      if (!isTarget && isObjectActiveAtStepByContract(scene, o, step) === false) {
        return false;
      }
      const deps = (o.depends ?? []).filter((id) => byId.get(id)?.type === "point3");
      const matchesSegment =
        deps.length === 2
        && rawVisible.some(
          (s) =>
            s.type === "segment3"
            && deps.every((d) => (s.endpoint_ids ?? s.depends ?? []).includes(d)),
        );
      const matchesSolidEdge =
        deps.length === 2
        && visibleSolids.some((sol) => {
          const vids = sol.vertex_ids ?? [];
          return (sol.faces ?? []).some((f) =>
            f.some((vi, idx) => {
              const aId = vids[vi];
              const bId = vids[f[(idx + 1) % f.length]!];
              return (
                aId && bId
                && ((aId === deps[0] && bId === deps[1]) || (aId === deps[1] && bId === deps[0]))
              );
            }),
          );
        });
      if (!isTarget && (matchesSegment || matchesSolidEdge)) {
        return false;
      }
      const hasSolidOrCurved = visibleSolids.length > 0 || rawVisible.some((s) => s.type === "curved_solid");
      if (hasSolidOrCurved && !isTarget && !isBoundaryOrInter) {
        return false;
      }
      return true;
    }
    if (o.type === "polygon3" && !o.parent && vaiTroMien(o) !== "base" && vaiTroMien(o) !== "section") {
      if (coordInterceptIds.has(o.id)) return true;
      if (hasExplicitSection && visibleSolids.length > 0 && !(o.display_group ?? []).includes("target")) {
        return false;
      }
    }
    return true;
  });

  const vaiKhoiMap = vaiTroKhoi(scene);
  const curvedVolumes: CurvedVolume[] = [];
  for (const o of visibleObjects) {
    if (o.type === "curved_solid") {
      const cv = extractCurvedVolume(o, visibleObjects, quat, vaiKhoiMap.get(o.id) !== "secondary");
      if (cv) curvedVolumes.push(cv);
    }
  }

  const conicBounds = conicBoundingPoints(visibleObjects, quat);
  const viewpointCtx = buildViewpointContext(visibleObjects, quat, curvedVolumes, scene, rawVisible, conicBounds);
  if (viewpointCtx.corePoints.length < 2) {
    return emptyFailResult("empty_framing", viewpointCtx.corePoints.length);
  }
  const viewpoint = selectAdaptiveViewpoint(viewpointCtx);
  const basis = buildOrthoBasis([...viewpoint.dir]);
  const semantics = extractSemanticTargets(scene, visibleObjects, quat);

  const isOxyz = isExplicitOxyzScenePure(scene, rawVisible);
  const presentIds = new Set(rawVisible.map((o) => o.id));
  const pedAnnotations = annotationsAt(scene, step, { ...DEFAULT_ANNOTATION_VIEW, showAll: true }, null);
  const allWitnesses: WitnessShown[] = [];
  const witnessKeySet = new Set<string>();
  const minStepHiddenWitnessKeys = new Set<string>();
  for (const so of scene.objects) {
    const sw = so.perpendicular_witness ?? so.annotation?.witness;
    if (sw && typeof sw.min_step === "number" && step < sw.min_step && sw.from && sw.foot) {
      minStepHiddenWitnessKeys.add(`${sw.from}|${sw.foot.join(",")}`);
    }
  }
  for (const w of [
    ...witnessesShown(scene, pedAnnotations),
    ...projectionWitnessesAt(scene, presentIds, step),
  ]) {
    const footKey = `${w.id.replace(/^perpendicular:/, "")}|${w.foot.join(",")}`;
    const rawFromObj = byId.get(w.id.replace(/^perpendicular:/, ""));
    const rawW = rawFromObj?.perpendicular_witness ?? rawFromObj?.annotation?.witness;
    if (rawW && typeof rawW.min_step === "number" && step < rawW.min_step) {
      continue;
    }
    if (minStepHiddenWitnessKeys.has(footKey)) continue;
    const k = `${canonicalSegKey3(w.from, w.foot)}|${w.khongVeDoan ? 1 : 0}|${w.id}`;
    if (!witnessKeySet.has(k)) {
      witnessKeySet.add(k);
      allWitnesses.push(w);
    }
  }
  const altitudes = altitudeConstructionsAt(scene, step, presentIds);
  const explicitAngles = angleConstructionsAt(scene, step, presentIds).filter((ang) =>
    semantics.targetAngleIds.has(ang.id),
  );
  const angles = [
    ...explicitAngles,
    ...supplementalWitnessAnglesAt(scene, step, rawVisible, presentIds, byId, explicitAngles, semantics.targetAngleIds),
  ];
  const hasAngleFocus = angles.length > 0;

  // Core points for bounding calculation (rotated into display frame)
  const corePts3: Vec3[] = [];
  const solidVerts3: Vec3[] = [];
  for (const o of visibleObjects) {
    if (o.type === "solid" && o.vertices) {
      for (const v of o.vertices) {
        const p = safeVec3(v, quat);
        if (p) {
          corePts3.push(p);
          solidVerts3.push(p);
        }
      }
    } else if ((o.type === "section" || o.type === "polygon3") && (o.polygon || o.vertices)) {
      for (const v of (o.polygon ?? o.vertices)!) {
        const p = safeVec3(v, quat);
        if (p) corePts3.push(p);
      }
    } else if (o.type === "segment3") {
      const pa = safeVec3(o.point_a ?? o.endpoints?.[0], quat);
      const pb = safeVec3(o.point_b ?? o.endpoints?.[1], quat);
      if (pa && pb) {
        corePts3.push(pa, pb);
      }
    } else if (o.type === "point3" && o.xyz && !laDiemPhuDungMatPhang(scene, o, byId)) {
      const p = safeVec3(o.xyz, quat);
      if (p) corePts3.push(p);
    }
  }

  for (const cv of curvedVolumes) {
    if (cv.kind === "ball") {
      corePts3.push(add3(cv.anchor, scale3(basis.right, cv.radius)));
      corePts3.push(add3(cv.anchor, scale3(basis.right, -cv.radius)));
      corePts3.push(add3(cv.anchor, scale3(basis.up, cv.radius)));
      corePts3.push(add3(cv.anchor, scale3(basis.up, -cv.radius)));
      continue;
    }
    if (cv.top) {
      const axis = norm3(sub3(cv.top, cv.anchor));
      const [b1, b2] = cv.capBasis ?? orthonormalTangentBasis(axis);
      for (let k = 0; k < 16; k += 1) {
        const th = (k * Math.PI) / 8;
        const off = add3(scale3(b1, cv.radius * Math.cos(th)), scale3(b2, cv.radius * Math.sin(th)));
        corePts3.push(add3(cv.anchor, off));
        if (cv.kind === "cylinder") {
          corePts3.push(add3(cv.top, off));
        }
      }
      if (cv.kind === "cone") {
        corePts3.push(cv.top);
      }
    }
  }

  corePts3.push(...conicBounds);

  for (const w of allWitnesses) {
    corePts3.push(rotateByQuat(w.from, quat), rotateByQuat(w.foot, quat));
  }
  for (const alt of altitudes) {
    corePts3.push(rotateByQuat(alt.from, quat), rotateByQuat(alt.foot, quat));
  }

  if (corePts3.length < 2 || !corePts3.every(finite3)) {
    return emptyFailResult("non_finite_projection", corePts3.length);
  }

  let minX3 = Infinity;
  let minY3 = Infinity;
  let minZ3 = Infinity;
  let maxX3 = -Infinity;
  let maxY3 = -Infinity;
  let maxZ3 = -Infinity;
  for (const p of corePts3) {
    if (p[0] < minX3) minX3 = p[0];
    if (p[1] < minY3) minY3 = p[1];
    if (p[2] < minZ3) minZ3 = p[2];
    if (p[0] > maxX3) maxX3 = p[0];
    if (p[1] > maxY3) maxY3 = p[1];
    if (p[2] > maxZ3) maxZ3 = p[2];
  }
  const coreCenter3: Vec3 = [(minX3 + maxX3) / 2, (minY3 + maxY3) / 2, (minZ3 + maxZ3) / 2];
  const coreRadius3 = Math.max(
    0.5,
    Math.hypot(maxX3 - minX3, maxY3 - minY3, maxZ3 - minZ3) / 2,
  );

  // Explicit Oxyz coordinate axes extent with positive-tip clearance past any on-axis vertex
  const axisSegments3: Array<{ readonly axis: "x" | "y" | "z"; readonly a: Vec3; readonly b: Vec3 }> = [];
  if (isOxyz) {
    let onAxisMaxX = 0;
    let onAxisMaxY = 0;
    let onAxisMaxZ = 0;
    const axisProx = Math.max(0.25, coreRadius3 * 0.25);
    for (const o of visibleObjects) {
      if (o.type === "point3" && o.xyz && kyHieu(o)) {
        const [px, py, pz] = toVec3(o.xyz);
        if (px > 0 && Math.hypot(py, pz) < axisProx && px > onAxisMaxX) onAxisMaxX = px;
        if (py > 0 && Math.hypot(px, pz) < axisProx && py > onAxisMaxY) onAxisMaxY = py;
        if (pz > 0 && Math.hypot(px, py) < axisProx && pz > onAxisMaxZ) onAxisMaxZ = pz;
      }
    }
    const baseTipPad = Math.max(0.55, coreRadius3 * 0.18);
    const vertexTipPad = Math.max(0.85, coreRadius3 * 0.26);
    const posExtX = Math.max(1.5, maxX3 + baseTipPad, onAxisMaxX > 0 ? onAxisMaxX + vertexTipPad : 0);
    const posExtY = Math.max(1.5, maxY3 + baseTipPad, onAxisMaxY > 0 ? onAxisMaxY + vertexTipPad : 0);
    const posExtZ = Math.max(1.5, maxZ3 + baseTipPad, onAxisMaxZ > 0 ? onAxisMaxZ + vertexTipPad : 0);
    const negExtX = Math.min(0, minX3 - Math.max(0.25, coreRadius3 * 0.08));
    const negExtY = Math.min(0, minY3 - Math.max(0.25, coreRadius3 * 0.08));
    const negExtZ = Math.min(0, minZ3 - Math.max(0.25, coreRadius3 * 0.08));
    axisSegments3.push(
      { axis: "x", a: rotateByQuat([negExtX, 0, 0], quat), b: rotateByQuat([posExtX, 0, 0], quat) },
      { axis: "y", a: rotateByQuat([0, negExtY, 0], quat), b: rotateByQuat([0, posExtY, 0], quat) },
      { axis: "z", a: rotateByQuat([0, 0, negExtZ], quat), b: rotateByQuat([0, 0, posExtZ], quat) },
    );
    for (const ax of axisSegments3) {
      corePts3.push(ax.a, ax.b);
    }
  }

  // Decide which plane3 sheets to render & clip cleanly
  const planesToDraw: Array<{
    readonly obj: SceneObject;
    readonly poly3: Vec3[];
    readonly drawSheet: boolean;
    readonly isTargetPlane: boolean;
    readonly hasConicOnPlane: boolean;
    readonly isAuxiliaryPlane?: boolean;
  }> = [];
  const planeObjects = visibleObjects.filter((o) => o.type === "plane3");
  for (let pi = 0; pi < planeObjects.length; pi += 1) {
    const pl = planeObjects[pi]!;
    if (isPlaneRetiredOrSolidDuplicate(scene, pl, step)) {
      continue;
    }
    if (pl.surface_role === "AUXILIARY_PLANE" && Array.isArray(pl.polygon) && pl.polygon.length >= 3) {
      planesToDraw.push({
        obj: pl,
        poly3: pl.polygon.map((v) => rotateByQuat(toVec3(v), quat)),
        drawSheet: true,
        isTargetPlane: false,
        hasConicOnPlane: false,
        isAuxiliaryPlane: true,
      });
      continue;
    }
    if (planeObjects.slice(0, pi).some((prev) => samePlaneSignature(pl, prev, quat))) {
      continue;
    }
    const isCurvedCapPlane =
      curvedVolumes.some((cv) => cv.kind === "cone" || cv.kind === "cylinder")
      && (pl.coincides_with_solid_face === true || pl.visual_role === "solid_face_plane" || pl.surface_role === "SOLID_FACE");
    const isBaseRef =
      pl.surface_role === "SOLID_FACE"
      || pl.surface_role === "BASE_REGION"
      || pl.visual_role === "solid_face_plane"
      || pl.coincides_with_solid_face === true
      || (pl.formation_roles ?? []).includes("CONSTRUCT_BASE")
      || (pl.formation_roles ?? []).includes("CONSTRUCT_TRANSLATED_FACE")
      || (curvedVolumes.some((cv) => cv.kind === "cone" || cv.kind === "cylinder")
        && pl.surface_role === "CUTTING_PLANE"
        && pl.point
        && curvedVolumes.some((cv) => len3(sub3(safeVec3(pl.point, quat) ?? [0, 0, 0], cv.anchor)) < 1e-3 && !cv.isPrimary));
    if (isCurvedCapPlane || (isBaseRef && planeObjects.length > 1)) continue;

    const isTargetPl = isTargetPlaneObj(pl);

    // 1. If a plane3 matches a solid face & is target-studied, shade that exact solid face polygon + badge
    const matchedFace = visibleSolids
      .map((s) => findMatchingSolidFace(pl, s, byId, quat))
      .find((f) => f !== null);
    if (matchedFace) {
      planesToDraw.push({
        obj: pl,
        poly3: matchedFace,
        drawSheet: true,
        isTargetPlane: isTargetPl,
        hasConicOnPlane: false,
      });
      continue;
    }

    // 2. If an explicit polyhedral section is already rendered for this cutting plane, keep badge only
    const drivesPolySection = visibleSections.some(
      (sec) => sec.type === "section" && (sec.depends ?? []).includes(pl.id),
    );
    if (drivesPolySection) {
      const sec = visibleSections.find((s) => s.type === "section" && (s.depends ?? []).includes(pl.id));
      if (sec?.polygon?.length) {
        planesToDraw.push({
          obj: pl,
          poly3: sec.polygon.map((v) => rotateByQuat(toVec3(v), quat)),
          drawSheet: false,
          isTargetPlane: isTargetPl,
          hasConicOnPlane: false,
        });
      }
      continue;
    }

    // 3. In Oxyz/no-solid scene where an intercept polygon3 sits on this plane, let that polygon be the plane sheet
    const interceptMatch = coordInterceptPolygons.find((poly) => {
      const polyPts = poly.polygon ?? poly.vertices;
      if (!polyPts || polyPts.length < 3) return false;
      const plPt = pl.point ? safeVec3(pl.point, quat) : null;
      const plN = pl.normal ? safeVec3(pl.normal, quat) : null;
      if (!plPt || !plN || len3(plN) < 1e-6) return false;
      const n = norm3(plN);
      return polyPts.every((v) => Math.abs(dot3(sub3(rotateByQuat(toVec3(v), quat), plPt), n)) < 1e-3);
    });
    if (interceptMatch) {
      const interceptPts = (interceptMatch.polygon ?? interceptMatch.vertices)!;
      planesToDraw.push({
        obj: pl,
        poly3: interceptPts.map((v) => rotateByQuat(toVec3(v), quat)),
        drawSheet: false,
        isTargetPlane: isTargetPl,
        hasConicOnPlane: false,
      });
      continue;
    }

    // 4. In scenes with solid polyhedra, render active CUTTING_PLANE / AUXILIARY_PLANE bounded sheets,
    // while suppressing arbitrary unbounded rectangular sheets unless driving a conic.
    const hasConicOnPlane = visibleObjects.some(
      (x) => (x.type === "circle3" || x.type === "ellipse3") && (x.depends ?? []).includes(pl.id),
    );
    const isCuttingOrAuxRole =
      pl.surface_role === "CUTTING_PLANE"
      || pl.surface_role === "AUXILIARY_PLANE"
      || (pl.formation_roles ?? []).includes("CONSTRUCT_CUTTING_OBJECT");
    if (visibleSolids.length > 0 && !hasConicOnPlane) {
      if (isCuttingOrAuxRole) {
        const cuttingPoly = buildBoundedCuttingSheetPoly(
          pl,
          visibleObjects,
          quat,
          solidVerts3,
          coreCenter3,
          coreRadius3,
          basis.dir,
          byId,
        );
        if (cuttingPoly) {
          planesToDraw.push({
            obj: pl,
            poly3: cuttingPoly,
            drawSheet: true,
            isTargetPlane: isTargetPl,
            hasConicOnPlane: false,
            isAuxiliaryPlane: pl.surface_role === "AUXILIARY_PLANE",
          });
        }
      }
      continue;
    }
    if (curvedVolumes.length > 0 && planeObjects.length >= 3 && !isTargetPl && !hasConicOnPlane) {
      continue;
    }

    const clipped = computeClippedPlaneQuad(
      pl,
      visibleObjects,
      quat,
      solidVerts3,
      coreCenter3,
      coreRadius3,
      basis.dir,
      hasConicOnPlane,
    );
    if (clipped.show) {
      planesToDraw.push({
        obj: pl,
        poly3: clipped.poly,
        drawSheet: true,
        isTargetPlane: isTargetPl,
        hasConicOnPlane,
      });
    }
  }

  const neoPts3 = diemNeoDuongThang(rawVisible, "").map((p) => rotateByQuat(p, quat));
  const segEndpointsList: Array<[Vec3, Vec3]> = visibleObjects
    .filter((o) => o.type === "segment3")
    .map((o) => {
      const a = safeVec3(o.point_a ?? o.endpoints?.[0], quat);
      const b = safeVec3(o.point_b ?? o.endpoints?.[1], quat);
      return a && b ? ([a, b] as [Vec3, Vec3]) : null;
    })
    .filter((x): x is [Vec3, Vec3] => Boolean(x));

  const clampSpanToCore = (a3: Vec3, b3: Vec3): [Vec3, Vec3] => {
    const ab = sub3(b3, a3);
    const abLen = len3(ab);
    if (!(abLen > 1e-8)) return [a3, b3];
    const dir = scale3(ab, 1 / abLen);
    const tCenter = dot3(sub3(coreCenter3, a3), dir);
    const maxHalf = Math.max(coreRadius3 * 1.25, abLen * 0.5);
    const tLo = Math.max(0, tCenter - maxHalf);
    const tHi = Math.min(abLen, tCenter + maxHalf);
    if (tHi <= tLo + 1e-6) return [a3, b3];
    return [add3(a3, scale3(dir, tLo)), add3(a3, scale3(dir, tHi))];
  };

  const linesToDraw: Array<{ readonly obj: SceneObject; readonly a3: Vec3; readonly b3: Vec3 }> = [];
  for (const o of visibleObjects) {
    if (o.type !== "line3" || !o.point || !o.direction) continue;
    const pL = safeVec3(o.point, quat);
    const dL = safeVec3(o.direction, quat);
    if (!pL || !dL || len3(dL) < 1e-8) continue;
    const rawSpan = doanDuongThang(pL, dL, neoPts3.length > 0 ? neoPts3 : corePts3);
    if (!rawSpan) continue;
    const span = clampSpanToCore(rawSpan[0], rawSpan[1]);
    const matchesSeg = segEndpointsList.some(
      ([sa, sb]) =>
        (len3(sub3(span[0], sa)) < 0.35 && len3(sub3(span[1], sb)) < 0.35)
        || (len3(sub3(span[0], sb)) < 0.35 && len3(sub3(span[1], sa)) < 0.35),
    );
    if (matchesSeg) continue;
    linesToDraw.push({ obj: o, a3: span[0], b3: span[1] });
  }

  const coreProjected = corePts3.map((p) => projectOrtho(p, basis));
  let minU = Infinity;
  let maxU = -Infinity;
  let minV = Infinity;
  let maxV = -Infinity;
  for (const pt of coreProjected) {
    if (pt.u < minU) minU = pt.u;
    if (pt.u > maxU) maxU = pt.u;
    if (pt.v < minV) minV = pt.v;
    if (pt.v > maxV) maxV = pt.v;
  }

  for (const { poly3, drawSheet, isTargetPlane } of planesToDraw) {
    if (!drawSheet) continue;
    if (!isTargetPlane && visibleSolids.length > 0) continue;
    for (const p of poly3) {
      const pr = projectOrtho(p, basis);
      const uPadCap = (maxU - minU) * 0.12;
      const vPadCap = (maxV - minV) * 0.12;
      if (pr.u < minU && minU - pr.u < uPadCap) minU = pr.u;
      if (pr.u > maxU && pr.u - maxU < uPadCap) maxU = pr.u;
      if (pr.v < minV && minV - pr.v < vPadCap) minV = pr.v;
      if (pr.v > maxV && pr.v - maxV < vPadCap) maxV = pr.v;
    }
  }

  const spanU = maxU - minU;
  const spanV = maxV - minV;
  if (!Number.isFinite(spanU) || !Number.isFinite(spanV) || (spanU < 1e-6 && spanV < 1e-6)) {
    return emptyFailResult("degenerate_bounds", corePts3.length);
  }

  // Strictly isotropic scale (`scaleX === scaleY`), clean usable framing inside 180x110
  const usableW = 152;
  const usableH = 92;
  const baseScale = Math.min(
    usableW / Math.max(spanU, 1e-5),
    usableH / Math.max(spanV, 1e-5),
  );
  if (!Number.isFinite(baseScale) || baseScale <= 0) {
    return emptyFailResult("non_finite_projection", corePts3.length);
  }

  const midU = (minU + maxU) / 2;
  const midV = (minV + maxV) / 2;
  const orthoTriangles = buildOrthoTriangles(visibleSolids, quat, basis);

  const rawPointObjs = visibleObjects.filter(
    (o) =>
      o.type === "point3"
      && o.xyz
      && !laDiemPhuDungMatPhang(scene, o, byId)
      && (o.semantic_role !== "AUXILIARY_CONSTRUCTION"
        || o.origin === "free"
        || o.origin === "given"
        || Boolean(o.perpendicular_witness)
        || goalDepIds.has(o.id)),
  );
  const rotatedPointObjs = rawPointObjs.map((o) => ({
    ...o,
    _rotXyz: rotateByQuat(toVec3(o.xyz!), quat),
  }));
  const mergedLabelById = kyHieuDiem(rotatedPointObjs, (o) =>
    o._rotXyz.map((c) => c.toFixed(4)).join("|"),
  );
  const validSinglePointNotations = new Set<string>();
  for (const o of scene.objects) {
    if (o.type === "point3") {
      const k = kyHieu(o);
      if (k && !k.includes("_")) validSinglePointNotations.add(k);
    }
  }

  const sectionVertexIds = diemTaiDinhThietDien(scene);
  const witnessCoords3: Vec3[] = [
    ...allWitnesses.flatMap((w) => [rotateByQuat(w.from, quat), rotateByQuat(w.foot, quat)]),
    ...altitudes.flatMap((a) => [rotateByQuat(a.from, quat), rotateByQuat(a.foot, quat)]),
  ];
  const primaryCount = new Set(mergedLabelById.values()).size;
  const sizes = adaptiveLabelSizing(primaryCount);
  const pointOriginByCoord = new Map<string, "free" | "derived">();
  for (const o of rawPointObjs) {
    if (o.xyz) {
      const ck = rotateByQuat(toVec3(o.xyz), quat).map((c) => c.toFixed(4)).join("|");
      const effOrigin = o.origin === "free" || o.origin === "given" ? "free" : "derived";
      if (effOrigin === "free" || !pointOriginByCoord.has(ck)) {
        pointOriginByCoord.set(ck, effOrigin);
      }
    }
  }

  // Hoist 3D geometry/occlusion classification outside `buildScaledScene` so Pass 2 is nearly free.
  const hasBasePolyObj = visibleObjects.some((p) => p.type === "polygon3" && vaiTroMien(p) === "base");
  const preWashesBasePolys: Vec3[][] = [];
  for (const o of visibleObjects) {
    if (o.type === "polygon3" && vaiTroMien(o) === "base" && (o.polygon ?? o.vertices)?.length) {
      preWashesBasePolys.push((o.polygon ?? o.vertices)!.map((v) => rotateByQuat(toVec3(v), quat)));
    }
  }
  if (!hasBasePolyObj) {
    for (const s of visibleSolids) {
      if (!s.faces || !s.vertices) continue;
      const verts = s.vertices.map((v) => rotateByQuat(toVec3(v), quat));
      let minAvgZ = Infinity;
      let lowestFace: Vec3[] | null = null;
      for (const f of s.faces) {
        const fPts = f.map((i) => verts[i]).filter((v): v is Vec3 => Boolean(v));
        if (fPts.length < 3) continue;
        const avgZ = fPts.reduce((acc, p) => acc + p[2], 0) / fPts.length;
        if (avgZ < minAvgZ) {
          minAvgZ = avgZ;
          lowestFace = fPts;
        }
      }
      if (lowestFace) preWashesBasePolys.push(lowestFace);
    }
  }

  // Canonical solid edges & precomputed 3D occlusion spans
  interface CanonicalEdge3 {
    readonly id: string;
    readonly a: Vec3;
    readonly b: Vec3;
    readonly adjacentSurfaceIds: Set<string>;
    readonly isSecondary: boolean;
  }
  const canonicalEdges = new Map<string, CanonicalEdge3>();
  const allSolidRefs3: Array<[Vec3, Vec3]> = [];
  for (const s of visibleSolids) {
    if (!s.vertices || !s.vertex_ids || !s.faces) continue;
    const verts = s.vertices.map((v) => rotateByQuat(toVec3(v), quat));
    const idxById = new Map(s.vertex_ids.map((id, i) => [id, i]));
    const isSec = vaiKhoiMap.get(s.id) === "secondary";
    const registerEdge = (eId: string, a3: Vec3, b3: Vec3, surfId?: string) => {
      const key = segKey(a3, b3);
      allSolidRefs3.push([a3, b3]);
      const existing = canonicalEdges.get(key);
      if (existing) {
        if (surfId) existing.adjacentSurfaceIds.add(surfId);
      } else {
        canonicalEdges.set(key, {
          id: eId,
          a: a3,
          b: b3,
          adjacentSurfaceIds: new Set(surfId ? [surfId] : []),
          isSecondary: isSec,
        });
      }
    };
    if (s.edge_ownership?.length) {
      for (const eo of s.edge_ownership) {
        const ia = idxById.get(eo.endpoint_ids[0]);
        const ib = idxById.get(eo.endpoint_ids[1]);
        if (ia === undefined || ib === undefined) continue;
        registerEdge(eo.edge_id, verts[ia]!, verts[ib]!);
        const entry = canonicalEdges.get(segKey(verts[ia]!, verts[ib]!));
        if (entry) {
          for (const sid of eo.adjacent_surface_ids) entry.adjacentSurfaceIds.add(sid);
        }
      }
    } else {
      s.faces.forEach((f, fi) => {
        const sid = `${s.id}::face:${fi}`;
        for (let i = 0; i < f.length; i += 1) {
          const ia = f[i]!;
          const ib = f[(i + 1) % f.length]!;
          if (verts[ia] && verts[ib]) {
            registerEdge(`${s.id}::e:${ia}-${ib}`, verts[ia]!, verts[ib]!, sid);
          }
        }
      });
    }
  }

  const preSolidEdges = Array.from(canonicalEdges.values()).map((edge) => {
    const excluded = new Set(edge.adjacentSurfaceIds);
    for (const tri of orthoTriangles) {
      if (excluded.has(tri.surfaceId)) continue;
      const da = Math.abs(dot3(tri.normal, sub3(edge.a, tri.a3)));
      const db = Math.abs(dot3(tri.normal, sub3(edge.b, tri.a3)));
      if (da <= 1e-4 && db <= 1e-4) excluded.add(tri.surfaceId);
    }
    const prA = projectOrtho(edge.a, basis);
    const prB = projectOrtho(edge.b, basis);
    const pxLen = Math.hypot(prB.u - prA.u, prB.v - prA.v) * baseScale;
    const spans = classifySegmentSpansOrtho(
      edge.a,
      edge.b,
      basis,
      orthoTriangles,
      curvedVolumes,
      excluded,
      { sampleCount: Math.ceil(pxLen * 1.4) },
    );
    return { edge, spans };
  });

  // Curved solids 3D loops & silhouette generators precomputed once
  const multipleNestedBallsWithSolid =
    visibleSolids.length > 0 && curvedVolumes.filter((cv) => cv.kind === "ball").length >= 2;
  const densePolyAndBall =
    visibleSolids.length > 0 && viewpointCtx.namedPoints.length >= 6 && curvedVolumes.some((cv) => cv.kind === "ball");
  const drawnBaseCircleKeys: Array<{ center: Vec3; normal: Vec3; r: number }> = [];

  type PreCurvedEntry =
    | {
        readonly kind: "ball";
        readonly cv: CurvedVolume;
        readonly fill: string;
        readonly stroke: string;
        readonly strokeWidth: number;
        readonly eqRuns: ReturnType<typeof sampleAndClassifyLoop>["runs"] | null;
      }
    | {
        readonly kind: "cone_or_cyl";
        readonly cv: CurvedVolume;
        readonly bodyPts3: Vec3[] | null;
        readonly caps: Array<{
          readonly isBase: boolean;
          readonly poly3: readonly Vec3[];
          readonly drawRim: boolean;
          readonly runs: ReturnType<typeof sampleAndClassifyLoop>["runs"];
        }>;
        readonly genSpans: Array<{
          readonly ga: Vec3;
          readonly gb: Vec3;
          readonly spans: ReturnType<typeof classifySegmentSpansOrtho>;
        }>;
      };

  const preCurvedEntries: PreCurvedEntry[] = [];
  for (const cv of curvedVolumes) {
    if (cv.kind === "ball") {
      const fill =
        cv.sphereRole === "CIRCUMSCRIBED_SPHERE"
          ? ILLUSTRATION_PALETTE.circumsphereFill
          : cv.sphereRole === "INSCRIBED_SPHERE"
            ? ILLUSTRATION_PALETTE.insphereFill
            : ILLUSTRATION_PALETTE.sphereFillStandalone;
      const stroke =
        cv.sphereRole === "CIRCUMSCRIBED_SPHERE"
          ? ILLUSTRATION_PALETTE.circumsphereStroke
          : cv.sphereRole === "INSCRIBED_SPHERE"
            ? ILLUSTRATION_PALETTE.insphereStroke
            : ILLUSTRATION_PALETTE.sphereStrokeStandalone;
      const strokeWidth = cv.sphereRole === "STANDALONE_SPHERE" ? 1.55 : 1.4;
      const eq =
        !multipleNestedBallsWithSolid && !densePolyAndBall
          ? sampleAndClassifyLoop(
              (th) => [
                cv.anchor[0] + cv.radius * Math.cos(th),
                cv.anchor[1] + cv.radius * Math.sin(th),
                cv.anchor[2],
              ],
              basis,
              [],
              [cv],
              new Set(),
              { parentVol: cv, steps: 64 },
            )
          : null;
      preCurvedEntries.push({
        kind: "ball",
        cv,
        fill,
        stroke,
        strokeWidth,
        eqRuns: eq ? eq.runs : null,
      });
      continue;
    }

    if (!cv.top) continue;
    const axis = norm3(sub3(cv.top, cv.anchor));
    const [b1, b2] = cv.capBasis ?? orthonormalTangentBasis(axis);
    const gens = computeCurvedSilhouetteGenerators(cv, basis.dir);
    const bodyPts3: Vec3[] | null = gens.length === 2 ? [gens[0]![0], gens[0]![1], gens[1]![1], gens[1]![0]] : null;

    const loopCenters: Vec3[] = cv.kind === "cylinder" ? [cv.anchor, cv.top] : [cv.anchor];
    const hasExplicitSectionCircleHere = (c: Vec3) =>
      visibleObjects.some(
        (obj) =>
          obj.type === "circle3"
          && (obj.surface_role === "SECTION_REGION" || (obj.display_group ?? []).includes("target"))
          && obj.center
          && len3(sub3(rotateByQuat(toVec3(obj.center), quat), c)) < 1e-3,
      );

    const caps: Array<{
      readonly isBase: boolean;
      readonly poly3: readonly Vec3[];
      readonly drawRim: boolean;
      readonly runs: ReturnType<typeof sampleAndClassifyLoop>["runs"];
    }> = [];

    for (let li = 0; li < loopCenters.length; li += 1) {
      const c = loopCenters[li]!;
      drawnBaseCircleKeys.push({ center: c, normal: axis, r: cv.radius });
      const capOutward = cv.capBasis ? norm3(cross3(cv.capBasis[0], cv.capBasis[1])) : axis;
      const capDirSign = dot3(capOutward, axis) >= 0 ? 1 : -1;
      const outwardCapNormal = li === 0 ? scale3(capOutward, -capDirSign) : scale3(capOutward, capDirSign);
      const loop = sampleAndClassifyLoop(
        (th) => add3(c, add3(scale3(b1, cv.radius * Math.cos(th)), scale3(b2, cv.radius * Math.sin(th)))),
        basis,
        orthoTriangles,
        curvedVolumes,
        new Set(),
        { parentVol: cv, parentCapOutwardNormal: outwardCapNormal, steps: 64 },
      );
      caps.push({
        isBase: li === 0,
        poly3: loop.polygon,
        drawRim: !hasExplicitSectionCircleHere(c),
        runs: loop.runs,
      });
    }

    const genSpans = gens.map(([ga, gb]) => ({
      ga,
      gb,
      spans: classifySegmentSpansOrtho(
        ga,
        gb,
        basis,
        orthoTriangles,
        curvedVolumes,
        new Set(),
        { excludeVolumeId: cv.id, sampleCount: 32 },
      ),
    }));

    preCurvedEntries.push({
      kind: "cone_or_cyl",
      cv,
      bodyPts3,
      caps,
      genSpans,
    });
  }

  // Precomputed sections, circles, ellipses
  const sectionEdgeRefs3: Array<[Vec3, Vec3]> = [];
  const preSections: Array<{
    readonly rawPoly: Vec3[];
    readonly isCoordIntercept: boolean;
    readonly strokeHex: string;
    readonly fillRgba: string;
    readonly fillVisible: boolean;
    readonly edgeSpans: Array<{ readonly a: Vec3; readonly b: Vec3; readonly spans: ReturnType<typeof classifySegmentSpansOrtho> }>;
    readonly parallelEdgePairs: readonly [Vec3, Vec3][];
  }> = [];
  const preConicLoops: Array<{
    readonly fillColor: string;
    readonly strokeHex: string;
    readonly visW: number;
    readonly hidW: number;
    readonly fillVisible: boolean;
    readonly poly3: readonly Vec3[];
    readonly runs: ReturnType<typeof sampleAndClassifyLoop>["runs"];
  }> = [];

  for (const o of visibleObjects) {
    if (
      (o.type === "section" || (o.type === "polygon3" && !o.parent && vaiTroMien(o) !== "base"))
      && (o.polygon || o.vertices)?.length
    ) {
      const rawPoly = (o.polygon ?? o.vertices)!.map((v) => rotateByQuat(toVec3(v), quat));
      if (rawPoly.length < (o.closed === false ? 2 : 3)) continue;
      const role = vaiTroMien(o);
      const isCoordIntercept = coordInterceptIds.has(o.id);
      const isSection = role === "section" || o.type === "section";
      const strokeHex = isCoordIntercept
        ? ILLUSTRATION_PALETTE.planeLabel
        : isSection
          ? ILLUSTRATION_PALETTE.sectionStroke
          : ILLUSTRATION_PALETTE.targetStroke;
      const fillRgba = isCoordIntercept
        ? ILLUSTRATION_PALETTE.planeFill
        : isSection
          ? ILLUSTRATION_PALETTE.sectionFill
          : "rgba(37, 99, 235, 0.14)";
      const edgeSpans: Array<{ readonly a: Vec3; readonly b: Vec3; readonly spans: ReturnType<typeof classifySegmentSpansOrtho> }> = [];
      if (!isCoordIntercept) {
        const edgeCount = o.closed === false ? rawPoly.length - 1 : rawPoly.length;
        for (let i = 0; i < edgeCount; i += 1) {
          const a = rawPoly[i]!;
          const b = rawPoly[(i + 1) % rawPoly.length]!;
          sectionEdgeRefs3.push([a, b]);
          edgeSpans.push({
            a,
            b,
            spans: classifySegmentSpansOrtho(a, b, basis, orthoTriangles, curvedVolumes, new Set(), {
              checkContainingBackface: true,
              sampleCount: 36,
            }),
          });
        }
      }
      const parallelEdgePairs: [Vec3, Vec3][] = [];
      if (o.type === "section" && o.closed !== false && o.steps?.length) {
        for (const st of o.steps) {
          if (st.parallel_face_edge && st.a && st.b) {
            parallelEdgePairs.push([rotateByQuat(toVec3(st.a), quat), rotateByQuat(toVec3(st.b), quat)]);
          }
        }
      }
      preSections.push({
        rawPoly,
        isCoordIntercept,
        strokeHex,
        fillRgba,
        fillVisible: o.closed !== false && o.fill_visible !== false,
        edgeSpans,
        parallelEdgePairs,
      });
    } else if (o.type === "circle3" && o.center && o.normal && o.radius_sq) {
      const c = safeVec3(o.center, quat);
      const n = safeVec3(o.normal, quat);
      const r = Math.sqrt(Math.max(0, toNumber(o.radius_sq)));
      if (!c || !n || !(r > 1e-6)) continue;

      const isSection =
        o.surface_role === "SECTION_REGION"
        || (o.formation_roles ?? []).includes("PRODUCE_SECTION_RESULT");
      const isRefCircle =
        o.display_role === "presentation_reference"
        || o.semantic_role === "REFERENCE_EQUATOR"
        || o.semantic_role === "REFERENCE_GREAT_CIRCLE";
      const isBaseRegion = o.surface_role === "BASE_REGION" && !isSection && !isRefCircle;
      const isCircumCircle = o.semantic_role === "CIRCUMSCRIBED_CIRCLE";
      const isInCircle = o.semantic_role === "INSCRIBED_CIRCLE";
      const isBaseOfCurved =
        o.surface_role === "BASE_REGION"
        && drawnBaseCircleKeys.some(
          (k) =>
            len3(sub3(k.center, c)) < 1e-3
            && Math.abs(k.r - r) < 1e-3
            && Math.abs(dot3(norm3(k.normal), norm3(n))) > 0.99,
        );
      if (isBaseOfCurved && !isSection && !(o.display_group ?? []).includes("target") && !goalDepIds.has(o.id)) {
        continue;
      }

      const [e1, e2] = orthonormalTangentBasis(n);
      const parentCurved = curvedVolumes.find((cv) => (o.depends ?? []).includes(cv.id));
      const loop = sampleAndClassifyLoop(
        (th) => add3(c, add3(scale3(e1, r * Math.cos(th)), scale3(e2, r * Math.sin(th)))),
        basis,
        orthoTriangles,
        curvedVolumes,
        new Set(),
        { parentVol: parentCurved, excludeVolumeId: parentCurved?.id, steps: 64 },
      );
      const strokeHex = isRefCircle
        ? (parentCurved?.sphereRole === "INSCRIBED_SPHERE"
            ? ILLUSTRATION_PALETTE.insphereStroke
            : parentCurved?.sphereRole === "CIRCUMSCRIBED_SPHERE"
              ? ILLUSTRATION_PALETTE.circumsphereStroke
              : ILLUSTRATION_PALETTE.axisStroke)
        : isBaseRegion
          ? ILLUSTRATION_PALETTE.edgeSolid
          : isCircumCircle
            ? ILLUSTRATION_PALETTE.targetStroke
            : isInCircle
              ? ILLUSTRATION_PALETTE.inscribedCircleStroke
              : ILLUSTRATION_PALETTE.sectionStroke;
      const fillColor = isRefCircle || isCircumCircle
        ? "none"
        : isBaseRegion
          ? ILLUSTRATION_PALETTE.shellFillBase
          : isInCircle
            ? ILLUSTRATION_PALETTE.inscribedCircleFill
            : ILLUSTRATION_PALETTE.sectionFill;
      preConicLoops.push({
        fillColor,
        strokeHex,
        visW: isSection ? 2.0 : 1.55,
        hidW: 1.4,
        fillVisible: o.fill_visible !== false,
        poly3: loop.polygon,
        runs: loop.runs,
      });
    } else if (o.type === "ellipse3" && o.center && o.major_dir && o.minor_dir) {
      const c = safeVec3(o.center, quat);
      const m1 = safeVec3(o.major_dir, quat);
      const m2 = safeVec3(o.minor_dir, quat);
      const a = Math.sqrt(Math.max(0, toNumber(o.semi_major_sq ?? "0")));
      const b = Math.sqrt(Math.max(0, toNumber(o.semi_minor_sq ?? "0")));
      if (!c || !m1 || !m2 || !(a > 1e-6) || !(b > 1e-6)) continue;
      const u1 = norm3(m1);
      const u2 = norm3(m2);
      const parentCurved = curvedVolumes.find((cv) => (o.depends ?? []).includes(cv.id));
      const loop = sampleAndClassifyLoop(
        (th) => add3(c, add3(scale3(u1, a * Math.cos(th)), scale3(u2, b * Math.sin(th)))),
        basis,
        orthoTriangles,
        curvedVolumes,
        new Set(),
        { parentVol: parentCurved, excludeVolumeId: parentCurved?.id, steps: 64 },
      );
      preConicLoops.push({
        fillColor: ILLUSTRATION_PALETTE.sectionFill,
        strokeHex: ILLUSTRATION_PALETTE.sectionStroke,
        visW: 2.0,
        hidW: 1.4,
        fillVisible: o.fill_visible !== false,
        poly3: loop.polygon,
        runs: loop.runs,
      });
    }
  }

  // Precomputed 4-tier segment3, line3, witness, altitude, and angle line spans
  interface PreLineSpanItem {
    readonly a3: Vec3;
    readonly b3: Vec3;
    readonly color: string;
    readonly visW: number;
    readonly hidW: number;
    readonly targetLayer: "witness" | "solid";
    readonly strokeOpacity?: number;
    readonly forceDashed?: boolean;
    readonly spans: ReturnType<typeof classifySegmentSpansOrtho> | null;
  }
  const preLineItems: PreLineSpanItem[] = [];
  const witnessVaiBySegKey = new Map<string, WitnessShown["vai"]>();
  for (const w of allWitnesses) {
    if (w.khongVeDoan) continue;
    const wk = segKey(rotateByQuat(w.from, quat), rotateByQuat(w.foot, quat));
    if (!witnessVaiBySegKey.has(wk) || semantics.resultQuantityIds.has(w.id)) {
      witnessVaiBySegKey.set(wk, w.vai);
    }
  }

  const pushClassifiedSpan = (
    a3: Vec3,
    b3: Vec3,
    color: string,
    visW: number,
    hidW: number,
    targetLayer: "witness" | "solid",
    opts: { forceDashed?: boolean; strokeOpacity?: number } = {},
  ) => {
    const spans = opts.forceDashed
      ? null
      : classifySegmentSpansOrtho(a3, b3, basis, orthoTriangles, curvedVolumes, new Set(), {
          checkContainingBackface: true,
          sampleCount: 32,
        });
    preLineItems.push({
      a3,
      b3,
      color,
      visW,
      hidW,
      targetLayer,
      strokeOpacity: opts.strokeOpacity,
      forceDashed: opts.forceDashed,
      spans,
    });
  };

  const drawnSegmentKeys = new Set<string>();
  const goalEndpointCoords3: Vec3[] = [];
  let totalSemanticLines = 0;
  let auxTier4Lines = 0;
  const curvedAxisKeys = new Set<string>();
  for (const cv of curvedVolumes) {
    if (cv.top) {
      curvedAxisKeys.add(canonicalSegKey3(cv.anchor, cv.top));
    }
  }

  const isSolidsOrCurved = visibleSolids.length > 0 || curvedVolumes.length > 0;
  const latPerpSegmentsCount = visibleObjects.filter(
    (x) =>
      x.type === "segment3"
      && ((x.formation_roles ?? []).includes("CONSTRUCT_LATERAL_BOUNDARY") || Boolean(x.boundary_edge_ids?.length))
      && ((x.formation_roles ?? []).includes("CONSTRUCT_HEIGHT") || Boolean(x.perpendicular_witness)),
  ).length;
  for (const o of visibleObjects) {
    if (o.type !== "segment3") continue;
    const pa = safeVec3(o.point_a ?? o.endpoints?.[0], quat);
    const pb = safeVec3(o.point_b ?? o.endpoints?.[1], quat);
    if (!pa || !pb || len3(sub3(pb, pa)) < 1e-6) continue;
    const k = segKey(pa, pb);
    if (drawnSegmentKeys.has(k)) continue;
    drawnSegmentKeys.add(k);

    const witnessVai = witnessVaiBySegKey.get(k);
    const isDistTarget =
      semantics.targetDistanceSegKeys.has(k)
      || (semantics.goalDepIds.has(o.id) && Boolean(o.perpendicular_witness))
      || (witnessVai === "khoang_cach" && !semantics.hasExplicitTargetGoal);
    const isSkewTarget = semantics.targetSkewSegKeys.has(k);
    const isExplicitTarget =
      isDistTarget
      || isSkewTarget
      || (o.display_group ?? []).includes("target")
      || semantics.goalDepIds.has(o.id);
    const isCurvedAxis = curvedAxisKeys.has(k);
    const isLatBoundary =
      (o.formation_roles ?? []).includes("CONSTRUCT_LATERAL_BOUNDARY")
      || Boolean(o.boundary_edge_ids?.length);
    const isPerp =
      !(isLatBoundary && latPerpSegmentsCount > 1 && !isExplicitTarget)
      && (
        Boolean(o.perpendicular_witness)
        || Boolean(witnessVai)
        || isCurvedAxis
        || /truc|altitude|_perp/i.test(o.id)
      );
    const coincidesSolid = segmentMatchesAny(pa, pb, allSolidRefs3);
    const coincidesSection = segmentMatchesAny(pa, pb, sectionEdgeRefs3);

    if (coincidesSection) continue;
    if (coincidesSolid && !isExplicitTarget) continue;

    if (isExplicitTarget || isPerp) {
      goalEndpointCoords3.push(pa, pb);
    }

    const freeFreeInNoSolid =
      !isSolidsOrCurved
      && pointOriginByCoord.get(pa.map((c) => c.toFixed(4)).join("|")) === "free"
      && pointOriginByCoord.get(pb.map((c) => c.toFixed(4)).join("|")) === "free";

    const isSecondaryAux =
      !isExplicitTarget
      && !isPerp
      && !freeFreeInNoSolid
      && ((o.formation_roles ?? []).includes("CONSTRUCT_AUXILIARY_GEOMETRY")
        || o.semantic_role === "AUXILIARY_CONSTRUCTION");

    totalSemanticLines += 1;
    if (isSecondaryAux) auxTier4Lines += 1;

    const isSectionTrace =
      (o.display_group ?? []).includes("section_trace")
      || o.semantic_role === "RESULT_SECTION"
      || (o.formation_roles ?? []).includes("CONSTRUCT_INTERSECTION");
    const isSphereRadius = (o.display_group ?? []).includes("sphere_radius");
    const isInscribedSphereRadius = isSphereRadius && (
      o.semantic_role === "INSCRIBED_SPHERE"
      || (o.display_group ?? []).includes("inscribed")
      || (o.display_group ?? []).includes("inscribed_sphere_basis")
      || curvedVolumes.some(
        (cv) =>
          cv.kind === "ball"
          && cv.sphereRole === "INSCRIBED_SPHERE"
          && ((o.depends ?? []).includes(cv.id)
            || ((byId.get(cv.id)?.depends ?? []).includes(o.id))
            || (o.endpoint_ids ?? []).some((ep) => (byId.get(cv.id)?.depends ?? []).includes(ep))),
      )
    );

    const color = isSectionTrace || isDistTarget
      ? ILLUSTRATION_PALETTE.sectionStroke
      : isInscribedSphereRadius
        ? ILLUSTRATION_PALETTE.insphereStroke
        : isSphereRadius
          ? ILLUSTRATION_PALETTE.altitudeStroke
        : isSkewTarget
          ? ILLUSTRATION_PALETTE.targetStroke
          : isExplicitTarget
            ? o.semantic_role === "BOUNDARY_AND_INTERSECTION"
              ? ILLUSTRATION_PALETTE.sectionStroke
              : ILLUSTRATION_PALETTE.targetStroke
            : isPerp
              ? ILLUSTRATION_PALETTE.altitudeStroke
              : isSecondaryAux
                ? ILLUSTRATION_PALETTE.auxiliaryStroke
                : ILLUSTRATION_PALETTE.edgeSolid;
    const visW = isSectionTrace || isDistTarget ? 2.1 : isExplicitTarget ? 1.95 : isPerp ? 1.35 : isSecondaryAux ? 0.95 : 1.45;
    const hidW = isSectionTrace || isDistTarget ? 1.75 : isExplicitTarget ? 1.55 : isPerp ? 1.15 : isSecondaryAux ? 0.9 : 1.2;
    const strokeOpacity = isSectionTrace || isDistTarget || isExplicitTarget ? 0.95 : isPerp ? 0.80 : isSecondaryAux ? 0.62 : undefined;

    pushClassifiedSpan(
      pa,
      pb,
      color,
      visW,
      hidW,
      isExplicitTarget || isPerp ? "witness" : "solid",
      { strokeOpacity },
    );
  }

  for (const { obj, a3, b3 } of linesToDraw) {
    const k = segKey(a3, b3);
    const isDistTarget = semantics.targetDistanceSegKeys.has(k);
    const isSkewTarget = semantics.targetSkewSegKeys.has(k);
    const isPrimaryAtStep = Boolean(
      scene.formation?.steps?.find((fs) => fs.step_index === step)?.created_ids?.includes(obj.id)
      || scene.events?.[step]?.object === obj.id,
    );
    const isTarget =
      isDistTarget
      || isSkewTarget
      || (obj.display_group ?? []).includes("target")
      || semantics.goalDepIds.has(obj.id)
      || isPrimaryAtStep;
    const isSkewOrInter = isSkewTarget || obj.semantic_role === "BOUNDARY_AND_INTERSECTION";
    totalSemanticLines += 1;
    const color = isDistTarget
      ? ILLUSTRATION_PALETTE.sectionStroke
      : isTarget || isSkewOrInter
        ? ILLUSTRATION_PALETTE.targetStroke
        : ILLUSTRATION_PALETTE.altitudeStroke;
    pushClassifiedSpan(a3, b3, color, isTarget || isSkewOrInter ? 1.95 : 1.35, 1.3, "witness", { strokeOpacity: 0.92 });
  }

  for (const mh of implicitMidpointHostSegmentsAt(rawVisible)) {
    const pa = rotateByQuat(mh.a, quat);
    const pb = rotateByQuat(mh.b, quat);
    const k = segKey(pa, pb);
    if (drawnSegmentKeys.has(k) || segmentMatchesAny(pa, pb, [...allSolidRefs3, ...sectionEdgeRefs3])) {
      continue;
    }
    drawnSegmentKeys.add(k);
    pushClassifiedSpan(pa, pb, ILLUSTRATION_PALETTE.auxiliaryStroke, 1.0, 0.9, "witness", {
      forceDashed: true,
      strokeOpacity: 0.72,
    });
  }

  const witnessSegKeys = new Set<string>(drawnSegmentKeys);
  const preRightAngles: Array<{ readonly at3: Vec3; readonly u: Vec3; readonly v: Vec3; readonly color: string }> = [];

  for (const w of allWitnesses) {
    const from3 = rotateByQuat(w.from, quat);
    const foot3 = rotateByQuat(w.foot, quat);
    const k = segKey(from3, foot3);
    const isResult = semantics.resultQuantityIds.has(w.id) || semantics.targetDistanceSegKeys.has(k);
    if (isResult) goalEndpointCoords3.push(from3, foot3);
    if (!w.khongVeDoan && !witnessSegKeys.has(k) && !segmentMatchesAny(from3, foot3, [...allSolidRefs3, ...sectionEdgeRefs3])) {
      witnessSegKeys.add(k);
      totalSemanticLines += 1;
      pushClassifiedSpan(
        from3,
        foot3,
        isResult ? ILLUSTRATION_PALETTE.sectionStroke : ILLUSTRATION_PALETTE.altitudeStroke,
        isResult ? 2.1 : 1.35,
        isResult ? 1.75 : 1.15,
        "witness",
        { strokeOpacity: isResult ? 0.95 : 0.80 },
      );
    }
    preRightAngles.push({
      at3: foot3,
      u: rotateByQuat(w.u, quat),
      v: rotateByQuat(w.v, quat),
      color: isResult ? ILLUSTRATION_PALETTE.sectionStroke : ILLUSTRATION_PALETTE.altitudeStroke,
    });
  }

  for (const alt of altitudes) {
    const from3 = rotateByQuat(alt.from, quat);
    const foot3 = rotateByQuat(alt.foot, quat);
    const k = segKey(from3, foot3);
    if (!witnessSegKeys.has(k) && !segmentMatchesAny(from3, foot3, allSolidRefs3)) {
      witnessSegKeys.add(k);
      totalSemanticLines += 1;
      pushClassifiedSpan(from3, foot3, ILLUSTRATION_PALETTE.altitudeStroke, 1.35, 1.15, "witness", { strokeOpacity: 0.80 });
    }
    preRightAngles.push({
      at3: foot3,
      u: rotateByQuat(alt.u, quat),
      v: rotateByQuat(alt.v, quat),
      color: ILLUSTRATION_PALETTE.altitudeStroke,
    });
  }

  for (const o of visibleObjects) {
    if (o.type !== "segment3") continue;
    const isLatBoundary =
      (o.formation_roles ?? []).includes("CONSTRUCT_LATERAL_BOUNDARY")
      || Boolean(o.boundary_edge_ids?.length);
    if (isLatBoundary && latPerpSegmentsCount > 1 && !semantics.goalDepIds.has(o.id)) continue;
    const sw = o.perpendicular_witness ?? o.annotation?.witness;
    if (!sw?.foot || !sw.marker?.u || !sw.marker?.v) continue;
    if (typeof sw.min_step === "number" && step < sw.min_step) continue;
    const isProvenOrVerified =
      sw.status === "PROVEN"
      || sw.status === "ENGINE_VERIFIED"
      || sw.can_present_as_proven === true;
    if (!isProvenOrVerified && typeof sw.min_step !== "number" && !semantics.goalDepIds.has(o.id)) continue;
    preRightAngles.push({
      at3: rotateByQuat(toVec3(sw.foot), quat),
      u: rotateByQuat(toVec3(sw.marker.u), quat),
      v: rotateByQuat(toVec3(sw.marker.v), quat),
      color: semantics.goalDepIds.has(o.id) ? ILLUSTRATION_PALETTE.sectionStroke : ILLUSTRATION_PALETTE.altitudeStroke,
    });
  }

  for (const bra of scene.base_right_angles ?? []) {
    if (bra.step_index > step || !presentIds.has(bra.vertex_id)) continue;
    preRightAngles.push({
      at3: rotateByQuat(toVec3(bra.at), quat),
      u: rotateByQuat(toVec3(bra.u), quat),
      v: rotateByQuat(toVec3(bra.v), quat),
      color: ILLUSTRATION_PALETTE.altitudeStroke,
    });
  }
  // Stated base angles (`góc BAD bằng 60°`): a Cobalt arc (`matphang.html` addAngleArc3D), never a target fill.
  const givenBaseAngles = (scene.base_given_angles ?? [])
    .filter((ga) => ga.step_index <= step && presentIds.has(ga.vertex_id))
    .map((ga) => {
      const at = toVec3(ga.at);
      return {
        v3: rotateByQuat(at, quat),
        a0: rotateByQuat(add3(at, toVec3(ga.u)), quat),
        a1: rotateByQuat(add3(at, toVec3(ga.v)), quat),
        degrees: ga.degrees,
      };
    });

  const rotatedAngles = angles.map((ang) => {
    const v3 = rotateByQuat(ang.vertex, quat);
    const a0 = rotateByQuat(ang.arms[0], quat);
    const a1 = rotateByQuat(ang.arms[1], quat);
    const k0 = segKey(v3, a0);
    const k1 = segKey(v3, a1);
    if (!witnessSegKeys.has(k0) && !segmentMatchesAny(v3, a0, allSolidRefs3)) {
      witnessSegKeys.add(k0);
      totalSemanticLines += 1;
      pushClassifiedSpan(v3, a0, ILLUSTRATION_PALETTE.targetStroke, 1.75, 1.3, "witness", { strokeOpacity: 0.92 });
    }
    if (!witnessSegKeys.has(k1) && !segmentMatchesAny(v3, a1, allSolidRefs3)) {
      witnessSegKeys.add(k1);
      totalSemanticLines += 1;
      pushClassifiedSpan(
        v3,
        a1,
        ILLUSTRATION_PALETTE.targetStroke,
        1.75,
        1.3,
        "witness",
        { forceDashed: Boolean(ang.parallelHelper), strokeOpacity: 0.88 },
      );
    }
    if (ang.perpendicular) {
      const pf = rotateByQuat(ang.perpendicular[0], quat);
      const pfoot = rotateByQuat(ang.perpendicular[1], quat);
      const kp = segKey(pf, pfoot);
      if (!witnessSegKeys.has(kp) && !segmentMatchesAny(pf, pfoot, allSolidRefs3)) {
        witnessSegKeys.add(kp);
        totalSemanticLines += 1;
        pushClassifiedSpan(pf, pfoot, ILLUSTRATION_PALETTE.altitudeStroke, 1.35, 1.15, "witness", { forceDashed: true, strokeOpacity: 0.80 });
      }
    }
    for (const rm of ang.rightAngles) {
      preRightAngles.push({
        at3: rotateByQuat(rm.at, quat),
        u: rotateByQuat(rm.u, quat),
        v: rotateByQuat(rm.v, quat),
        color: ILLUSTRATION_PALETTE.altitudeStroke,
      });
    }
    return { v3, a0, a1 };
  });

  const buildScaledScene = (scale: number, centerX: number, centerY: number) => {
    const toPx = (p3: Vec3): [number, number] => {
      const pr = projectOrtho(p3, basis);
      return [centerX + (pr.u - midU) * scale, centerY + (pr.v - midV) * scale];
    };

    const coreScreenPts = corePts3.map(toPx);
    let sxMin = Infinity;
    let sxMax = -Infinity;
    let syMin = Infinity;
    let syMax = -Infinity;
    let outOfFrameCore = 0;
    for (const [x, y] of coreScreenPts) {
      if (!Number.isFinite(x) || !Number.isFinite(y)) {
        return { failReason: "non_finite_projection" as const };
      }
      if (x < sxMin) sxMin = x;
      if (x > sxMax) sxMax = x;
      if (y < syMin) syMin = y;
      if (y > syMax) syMax = y;
      if (x < 2.2 || x > ILLUSTRATION_VIEWBOX_W - 2.2 || y < 2.2 || y > ILLUSTRATION_VIEWBOX_H - 2.2) {
        outOfFrameCore += 1;
      }
    }
    const coreSpanX = sxMax - sxMin;
    const coreSpanY = syMax - syMin;
    if (Math.max(coreSpanX, coreSpanY) < 28 || Math.min(coreSpanX, coreSpanY) < 10) {
      return { failReason: "degenerate_bounds" as const };
    }
    if (outOfFrameCore > 0) {
      return { failReason: "out_of_frame" as const };
    }

    const layerWashes: Array<SvgPolygonItem | SvgCircleItem> = [];
    const layerPlanes: Array<SvgPolygonItem | SvgLineItem> = [];
    const layerHidden: Array<SvgLineItem | SvgPathItem> = [];
    const layerSectionFills: Array<SvgPolygonItem | SvgPathItem> = [];
    const layerSectionHidden: Array<SvgLineItem | SvgPathItem> = [];
    const layerSolidVisible: Array<SvgLineItem | SvgPathItem | SvgCircleItem> = [];
    const layerSectionVisible: Array<SvgLineItem | SvgPathItem> = [];
    const layerWitnesses: Array<SvgLineItem | SvgPolygonItem | SvgPathItem | SvgPolylineItem> = [];
    const obstacleSegments2d: Array<[number, number, number, number]> = [];
    const axisSegments2d: Array<[number, number, number, number]> = [];
    const rightAngleCenters2d: Array<[number, number]> = [];
    const angleArcPoints2d: Array<[number, number]> = [];

    // 1. Subtle solid base washes
    for (const poly3 of preWashesBasePolys) {
      layerWashes.push({
        kind: "polygon",
        points: poly3.map(toPx),
        fill: ILLUSTRATION_PALETTE.shellFillBase,
        ...(visibleSolids.length === 0 ? { stroke: ILLUSTRATION_PALETTE.edgeSolid, strokeWidth: 1.3 } : {}),
      });
    }

    // 2. Cutting / studied / auxiliary planes
    for (const { obj, poly3, drawSheet, isTargetPlane, hasConicOnPlane, isAuxiliaryPlane } of planesToDraw) {
      if (!drawSheet) continue;
      const pts2 = poly3.map(toPx);
      const isSecondaryConicSheet = hasConicOnPlane && !isTargetPlane;
      const isCuttingSheet = obj.surface_role === "CUTTING_PLANE" && visibleSolids.length > 0 && !hasConicOnPlane;
      layerPlanes.push({
        kind: "polygon",
        points: pts2,
        fill: isAuxiliaryPlane
          ? "rgba(15, 118, 110, 0.09)"
          : isCuttingSheet
            ? "rgba(109, 40, 217, 0.09)"
            : isTargetPlane
              ? ILLUSTRATION_PALETTE.planeTargetFill
              : isSecondaryConicSheet
                ? "rgba(109, 40, 217, 0.068)"
                : ILLUSTRATION_PALETTE.planeFill,
        stroke: isAuxiliaryPlane
          ? "rgba(15, 118, 110, 0.52)"
          : isCuttingSheet
            ? "rgba(109, 40, 217, 0.58)"
            : isTargetPlane
              ? ILLUSTRATION_PALETTE.planeTargetStroke
              : isSecondaryConicSheet
                ? "rgba(109, 40, 217, 0.36)"
                : ILLUSTRATION_PALETTE.planeStroke,
        strokeWidth: isAuxiliaryPlane || isCuttingSheet ? 0.95 : isTargetPlane ? 1.15 : isSecondaryConicSheet ? 0.85 : 1.0,
        ...(isAuxiliaryPlane || isCuttingSheet ? { strokeDasharray: "4,3" } : {}),
      });
    }

    // 3. Canonical solid edges (projected from hoisted 3D spans)
    const auxDimmedOpacity = hasAngleFocus ? 0.62 : 0.72;
    for (const { edge, spans } of preSolidEdges) {
      const pA = toPx(edge.a);
      const pB = toPx(edge.b);
      obstacleSegments2d.push([pA[0], pA[1], pB[0], pB[1]]);
      const ab = sub3(edge.b, edge.a);
      for (const sp of spans) {
        const sA = toPx(add3(edge.a, scale3(ab, sp.t0)));
        const sB = toPx(add3(edge.a, scale3(ab, sp.t1)));
        if (sp.visibility === "HIDDEN") {
          layerHidden.push({
            kind: "line",
            x1: sA[0],
            y1: sA[1],
            x2: sB[0],
            y2: sB[1],
            stroke: ILLUSTRATION_PALETTE.edgeHidden,
            strokeWidth: edge.isSecondary ? 1.05 : 1.2,
            strokeDasharray: "3.2,2.4",
            strokeOpacity: auxDimmedOpacity,
          });
        } else {
          layerSolidVisible.push({
            kind: "line",
            x1: sA[0],
            y1: sA[1],
            x2: sB[0],
            y2: sB[1],
            stroke: ILLUSTRATION_PALETTE.edgeSolid,
            strokeWidth: edge.isSecondary ? 1.25 : 1.5,
          });
        }
      }
    }

    // 4. Curved solids (projected from hoisted 3D loops/generators)
    for (const entry of preCurvedEntries) {
      if (entry.kind === "ball") {
        const [cx, cy] = toPx(entry.cv.anchor);
        const rPx = entry.cv.radius * scale;
        layerWashes.push({
          kind: "circle",
          cx,
          cy,
          r: rPx,
          fill: entry.fill,
          stroke: "none",
          strokeWidth: 0,
        });
        layerSolidVisible.push({
          kind: "circle",
          cx,
          cy,
          r: rPx,
          fill: "none",
          stroke: entry.stroke,
          strokeWidth: entry.strokeWidth,
          strokeOpacity: entry.cv.sphereRole === "STANDALONE_SPHERE" ? 0.95 : 0.9,
        });
        if (entry.eqRuns) {
          for (const run of entry.eqRuns) {
            const d = pathFromPts(run.points.map(toPx), false);
            if (run.visibility === "HIDDEN") {
              layerHidden.push({
                kind: "path",
                d,
                stroke: entry.stroke,
                strokeWidth: 1.0,
                strokeDasharray: "2.8,2.2",
                strokeOpacity: 0.55,
              });
            } else {
              layerSolidVisible.push({
                kind: "path",
                d,
                stroke: entry.stroke,
                strokeWidth: 1.05,
                strokeOpacity: 0.65,
              });
            }
          }
        }
        continue;
      }

      if (entry.bodyPts3) {
        layerWashes.push({
          kind: "polygon",
          points: entry.bodyPts3.map(toPx),
          fill: "rgba(148, 163, 184, 0.085)",
        });
      }
      for (const cap of entry.caps) {
        if (cap.isBase) {
          layerWashes.push({
            kind: "polygon",
            points: cap.poly3.map(toPx),
            fill: "rgba(148, 163, 184, 0.14)",
          });
        }
        if (cap.drawRim) {
          for (const run of cap.runs) {
            const d = pathFromPts(run.points.map(toPx), false);
            if (run.visibility === "HIDDEN") {
              layerHidden.push({
                kind: "path",
                d,
                stroke: ILLUSTRATION_PALETTE.edgeHidden,
                strokeWidth: 1.15,
                strokeDasharray: "3.2,2.4",
                strokeOpacity: 0.72,
              });
            } else {
              layerSolidVisible.push({
                kind: "path",
                d,
                stroke: ILLUSTRATION_PALETTE.edgeSolid,
                strokeWidth: 1.45,
              });
            }
          }
        }
      }
      for (const { ga, gb, spans } of entry.genSpans) {
        const pA = toPx(ga);
        const pB = toPx(gb);
        obstacleSegments2d.push([pA[0], pA[1], pB[0], pB[1]]);
        const ab = sub3(gb, ga);
        for (const sp of spans) {
          const sA = toPx(add3(ga, scale3(ab, sp.t0)));
          const sB = toPx(add3(ga, scale3(ab, sp.t1)));
          if (sp.visibility === "HIDDEN") {
            layerHidden.push({
              kind: "line",
              x1: sA[0],
              y1: sA[1],
              x2: sB[0],
              y2: sB[1],
              stroke: ILLUSTRATION_PALETTE.edgeHidden,
              strokeWidth: 1.15,
              strokeDasharray: "3.2,2.4",
              strokeOpacity: 0.72,
            });
          } else {
            layerSolidVisible.push({
              kind: "line",
              x1: sA[0],
              y1: sA[1],
              x2: sB[0],
              y2: sB[1],
              stroke: ILLUSTRATION_PALETTE.edgeSolid,
              strokeWidth: 1.5,
            });
          }
        }
      }
    }

    // 5. Section polygons, circles & ellipses
    for (const sec of preSections) {
      if (sec.isCoordIntercept) {
        layerPlanes.push({
          kind: "polygon",
          points: sec.rawPoly.map(toPx),
          fill: sec.fillRgba,
          stroke: ILLUSTRATION_PALETTE.planeStroke,
          strokeWidth: 1.0,
        });
        continue;
      }
      if (sec.fillVisible) {
        layerSectionFills.push({
          kind: "polygon",
          points: sec.rawPoly.map(toPx),
          fill: sec.fillRgba,
        });
      }
      for (const { a, b, spans } of sec.edgeSpans) {
        const pA = toPx(a);
        const pB = toPx(b);
        obstacleSegments2d.push([pA[0], pA[1], pB[0], pB[1]]);
        const ab = sub3(b, a);
        for (const sp of spans) {
          const sA = toPx(add3(a, scale3(ab, sp.t0)));
          const sB = toPx(add3(a, scale3(ab, sp.t1)));
          if (sp.visibility === "HIDDEN") {
            layerSectionHidden.push({
              kind: "line",
              x1: sA[0],
              y1: sA[1],
              x2: sB[0],
              y2: sB[1],
              stroke: sec.strokeHex,
              strokeWidth: 1.45,
              strokeDasharray: "3,2.2",
              strokeOpacity: 0.85,
            });
          } else {
            layerSectionVisible.push({
              kind: "line",
              x1: sA[0],
              y1: sA[1],
              x2: sB[0],
              y2: sB[1],
              stroke: sec.strokeHex,
              strokeWidth: 2.0,
            });
          }
        }
      }
      if (sec.parallelEdgePairs.length > 0) {
        const parallelPairs = new Set<string>();
        for (const [a, b] of sec.parallelEdgePairs) {
          const pA = toPx(a);
          const pB = toPx(b);
          const dx = pB[0] - pA[0];
          const dy = pB[1] - pA[1];
          const dl = Math.hypot(dx, dy);
          if (dl > 12) {
            const ux = dx / dl;
            const uy = dy / dl;
            const px = -uy;
            const py = ux;
            const mx = (pA[0] + pB[0]) / 2;
            const my = (pA[1] + pB[1]) / 2;
            const key = `${Math.round(mx)}:${Math.round(my)}`;
            if (!parallelPairs.has(key)) {
              parallelPairs.add(key);
              layerWitnesses.push({
                kind: "polyline",
                points: [
                  [mx - ux * 2.2 + px * 2.1, my - uy * 2.2 + py * 2.1],
                  [mx + ux * 1.4, my + uy * 1.4],
                  [mx - ux * 2.2 - px * 2.1, my - uy * 2.2 - py * 2.1],
                ],
                stroke: sec.strokeHex,
                strokeWidth: 1.25,
              });
            }
          }
        }
      }
    }

    for (const conic of preConicLoops) {
      if (conic.fillColor !== "none" && conic.fillVisible) {
        layerSectionFills.push({
          kind: "polygon",
          points: conic.poly3.map(toPx),
          fill: conic.fillColor,
        });
      }
      for (const run of conic.runs) {
        const d = pathFromPts(run.points.map(toPx), false);
        if (run.visibility === "HIDDEN") {
          layerSectionHidden.push({
            kind: "path",
            d,
            stroke: conic.strokeHex,
            strokeWidth: conic.hidW,
            strokeDasharray: "3,2.2",
            strokeOpacity: 0.85,
          });
        } else {
          layerSectionVisible.push({
            kind: "path",
            d,
            stroke: conic.strokeHex,
            strokeWidth: conic.visW,
          });
        }
      }
    }

    // 6. Precomputed 4-tier segment3, line3, witness, altitude, and angle arms
    for (const item of preLineItems) {
      const pA = toPx(item.a3);
      const pB = toPx(item.b3);
      obstacleSegments2d.push([pA[0], pA[1], pB[0], pB[1]]);
      if (item.forceDashed || !item.spans) {
        layerHidden.push({
          kind: "line",
          x1: pA[0],
          y1: pA[1],
          x2: pB[0],
          y2: pB[1],
          stroke: item.color,
          strokeWidth: item.hidW,
          strokeDasharray: "3,2.2",
          strokeOpacity: item.strokeOpacity ?? 0.82,
        });
        continue;
      }
      const ab = sub3(item.b3, item.a3);
      for (const sp of item.spans) {
        const sA = toPx(add3(item.a3, scale3(ab, sp.t0)));
        const sB = toPx(add3(item.a3, scale3(ab, sp.t1)));
        if (sp.visibility === "HIDDEN") {
          (item.targetLayer === "witness" ? layerWitnesses : layerHidden).push({
            kind: "line",
            x1: sA[0],
            y1: sA[1],
            x2: sB[0],
            y2: sB[1],
            stroke: item.color,
            strokeWidth: item.hidW,
            strokeDasharray: "3,2.2",
            strokeOpacity: item.strokeOpacity !== undefined ? Math.max(0.55, item.strokeOpacity * 0.9) : 0.85,
          });
        } else {
          (item.targetLayer === "witness" ? layerWitnesses : layerSolidVisible).push({
            kind: "line",
            x1: sA[0],
            y1: sA[1],
            x2: sB[0],
            y2: sB[1],
            stroke: item.color,
            strokeWidth: item.visW,
            ...(item.strokeOpacity !== undefined ? { strokeOpacity: item.strokeOpacity } : {}),
          });
        }
      }
    }

    // 7. Right-angle markers, angle arcs & Oxyz coordinate axes
    const drawnRightAngles: { foot: Vec3; u: Vec3; v: Vec3 }[] = [];
    const drawRightAngleMark = (at3: Vec3, uRaw: Vec3, vRaw: Vec3, color: string) => {
      const legWorld = Math.max(0.08, Math.min(coreRadius3 * 0.16, 4.8 / scale));
      const uN = norm3(uRaw);
      const vN = norm3(vRaw);
      if (len3(uN) < 0.5 || len3(vN) < 0.5) return;
      if (Math.abs(dot3(uN, vN)) > 0.08) return;
      if (isCoplanarOrRedundantRightAngleMarker(at3, uN, vN, drawnRightAngles)) return;
      drawnRightAngles.push({ foot: at3, u: uN, v: vN });
      const p0 = add3(at3, scale3(uN, legWorld));
      const p1 = add3(p0, scale3(vN, legWorld));
      const p2 = add3(at3, scale3(vN, legWorld));
      const sAt = toPx(at3);
      const s0 = toPx(p0);
      const s1 = toPx(p1);
      const s2 = toPx(p2);
      const legPx = Math.min(
        Math.hypot(s0[0] - sAt[0], s0[1] - sAt[1]),
        Math.hypot(s2[0] - sAt[0], s2[1] - sAt[1]),
      );
      if (legPx < 1.5) return;
      rightAngleCenters2d.push(s1);
      layerWitnesses.push({
        kind: "polyline",
        points: [s0, s1, s2],
        stroke: color,
        strokeWidth: 1.25,
      });
    };

    for (const ra of preRightAngles) {
      drawRightAngleMark(ra.at3, ra.u, ra.v, ra.color);
    }

    for (const esm of resolveVisibleEqualSegmentMarks(scene, visibleObjects, step)) {
      const pA = toPx(rotateByQuat(toVec3(esm.point_a), quat));
      const pM = toPx(rotateByQuat(toVec3(esm.midpoint), quat));
      const pB = toPx(rotateByQuat(toVec3(esm.point_b), quat));
      const dx = pB[0] - pA[0];
      const dy = pB[1] - pA[1];
      const dLen = Math.hypot(dx, dy);
      if (!(dLen > 3)) continue;
      const ux = dx / dLen;
      const uy = dy / dLen;
      const nx = -uy;
      const ny = ux;
      const tickCount = Math.min(3, Math.max(1, Math.round(esm.tick_count || 1)));
      const halfTick = 2.6;
      const spacing = 2.1;
      for (const mid2 of [
        [(pA[0] + pM[0]) * 0.5, (pA[1] + pM[1]) * 0.5] as const,
        [(pM[0] + pB[0]) * 0.5, (pM[1] + pB[1]) * 0.5] as const,
      ]) {
        for (let ti = 0; ti < tickCount; ti += 1) {
          const offset = (ti - (tickCount - 1) * 0.5) * spacing;
          const cx = mid2[0] + ux * offset;
          const cy = mid2[1] + uy * offset;
          layerWitnesses.push({
            kind: "line",
            x1: cx - nx * halfTick,
            y1: cy - ny * halfTick,
            x2: cx + nx * halfTick,
            y2: cy + ny * halfTick,
            stroke: ILLUSTRATION_PALETTE.edgeSolid,
            strokeWidth: 1.1,
          });
        }
      }
    }

    for (const { v3, a0, a1 } of rotatedAngles) {
      const d0 = sub3(a0, v3);
      const d1 = sub3(a1, v3);
      const l0 = len3(d0);
      const l1 = len3(d1);
      if (l0 > 1e-6 && l1 > 1e-6 && Math.abs((d0[0] * d1[0] + d0[1] * d1[1] + d0[2] * d1[2]) / (l0 * l1)) < 1e-4) {
        drawRightAngleMark(v3, d0, d1, ILLUSTRATION_PALETTE.targetStroke);
        continue;
      }
      const minArm = Math.min(len3(sub3(a0, v3)), len3(sub3(a1, v3)));
      const arcR = Math.min(minArm * 0.38, Math.max(coreRadius3 * 0.28, 11.5 / scale));
      if (arcR > 1e-4) {
        const arcPts3 = angleArcPoints({ vertex: v3, arms: [a0, a1] }, arcR, 18);
        if (arcPts3.length >= 2) {
          const sV = toPx(v3);
          const sArc = arcPts3.map(toPx);
          for (let ai = 0; ai < sArc.length; ai += 4) {
            angleArcPoints2d.push(sArc[ai]!);
          }
          layerWitnesses.push({
            kind: "polygon",
            points: [sV, ...sArc],
            fill: ILLUSTRATION_PALETTE.angleArcFill,
          });
          layerWitnesses.push({
            kind: "path",
            d: pathFromPts(sArc, false),
            stroke: ILLUSTRATION_PALETTE.targetStroke,
            strokeWidth: 1.75,
          });
        }
      }
    }

    const givenAngleLabelCandidates: LabelCandidateInput[] = [];
    for (let gaIdx = 0; gaIdx < givenBaseAngles.length; gaIdx += 1) {
      const { v3, a0, a1, degrees } = givenBaseAngles[gaIdx]!;
      const arcR = Math.min(len3(sub3(a0, v3)), len3(sub3(a1, v3))) * 0.2;
      const sArc = arcR > 1e-4 ? angleArcPoints({ vertex: v3, arms: [a0, a1] }, arcR, 18).map(toPx) : [];
      if (sArc.length >= 2) {
        layerWitnesses.push({ kind: "path", d: pathFromPts(sArc, false), stroke: ILLUSTRATION_PALETTE.targetStroke, strokeWidth: 1.2 });
        if (typeof degrees === "number" && Number.isFinite(degrees)) {
          const sV = toPx(v3);
          const sMid = sArc[Math.floor(sArc.length / 2)]!;
          const dx = sMid[0] - sV[0];
          const dy = sMid[1] - sV[1];
          const dLen = Math.hypot(dx, dy);
          const off = dLen > 1e-3 ? 11 / dLen : 0;
          givenAngleLabelCandidates.push({
            id: `base_given_angle:${gaIdx}:${degrees}`,
            category: "math_symbol",
            text: `${degrees}°`,
            x: sMid[0] + dx * off,
            y: sMid[1] + dy * off,
            priority: 2.35,
            fill: ILLUSTRATION_PALETTE.targetStroke,
            fontWeight: 700,
            isAccent: true,
          });
        }
      }
    }

    // Oxyz coordinate axes
    const axisLabelCandidates: LabelCandidateInput[] = [];
    for (const ax of axisSegments3) {
      const sA = toPx(ax.a);
      const sB = toPx(ax.b);
      axisSegments2d.push([sA[0], sA[1], sB[0], sB[1]]);
      layerWitnesses.push({
        kind: "line",
        x1: sA[0],
        y1: sA[1],
        x2: sB[0],
        y2: sB[1],
        stroke: ILLUSTRATION_PALETTE.axisStroke,
        strokeWidth: 1.15,
        strokeOpacity: 0.72,
      });
      const dx = sB[0] - sA[0];
      const dy = sB[1] - sA[1];
      const dl = Math.hypot(dx, dy);
      if (dl > 8) {
        const ux = dx / dl;
        const uy = dy / dl;
        const px = -uy;
        const py = ux;
        const wing1: [number, number] = [sB[0] - ux * 4.2 + px * 2.2, sB[1] - uy * 4.2 + py * 2.2];
        const wing2: [number, number] = [sB[0] - ux * 4.2 - px * 2.2, sB[1] - uy * 4.2 - py * 2.2];
        axisSegments2d.push([wing1[0], wing1[1], sB[0], sB[1]], [sB[0], sB[1], wing2[0], wing2[1]]);
        layerWitnesses.push({
          kind: "polyline",
          points: [wing1, [sB[0], sB[1]], wing2],
          stroke: ILLUSTRATION_PALETTE.axisStroke,
          strokeWidth: 1.15,
          strokeOpacity: 0.82,
        });
        axisLabelCandidates.push({
          id: `axis:${ax.axis}`,
          category: "axis",
          text: ax.axis,
          x: sB[0],
          y: sB[1],
          priority: 2.70,
          fill: ILLUSTRATION_PALETTE.axisStroke,
          fontWeight: 600,
          isAccent: false,
          isAxisLabel: true,
          axisDir2d: [ux, uy],
        });
      }
    }

    // 8. Vertex dots + Grounded Merged Point Label Candidates
    const layerDots: SvgVertexDotItem[] = [];
    const dotCenters2d: Array<[number, number, number]> = [];
    const labelCandidates: LabelCandidateInput[] = [...axisLabelCandidates, ...givenAngleLabelCandidates];
    const seenCoordDot = new Set<string>();
    const seenMergedLabel = new Set<string>();

    for (const ptObj of rotatedPointObjs) {
      const p3 = ptObj._rotXyz;
      const coordKey = p3.map((c) => c.toFixed(4)).join("|");
      const [cx, cy] = toPx(p3);
      const mergedText = mergedLabelById.get(ptObj.id);
      const isSectionVert = sectionVertexIds.has(ptObj.id);
      const isGoalEndpoint =
        semantics.targetEndpointKeys.has(coordKey)
        || goalEndpointCoords3.some((gp) => len3(sub3(gp, p3)) < 1e-4);
      const isTarget = (ptObj.display_group ?? []).includes("target") || isSectionVert || isGoalEndpoint;
      const isWitnessPt =
        Boolean(ptObj.perpendicular_witness)
        || witnessCoords3.some((wp) => len3(sub3(wp, p3)) < 1e-4);

      if (!seenCoordDot.has(coordKey)) {
        seenCoordDot.add(coordKey);
        const rDot = isTarget || isWitnessPt ? sizes.accentDotRadius : sizes.dotRadius;
        const dotFill = isSectionVert
          ? ILLUSTRATION_PALETTE.sectionStroke
          : isWitnessPt && !isTarget
            ? ILLUSTRATION_PALETTE.altitudeStroke
            : isTarget
              ? ILLUSTRATION_PALETTE.targetStroke
              : ILLUSTRATION_PALETTE.edgeSolid;
        layerDots.push({
          kind: "dot",
          cx,
          cy,
          r: rDot,
          fill: dotFill,
        });
        dotCenters2d.push([cx, cy, rDot]);
      }

      if (mergedText && !seenMergedLabel.has(coordKey)) {
        seenMergedLabel.add(coordKey);
        const formatted = formatGroundedPointLabel(mergedText, validSinglePointNotations);
        if (!formatted) continue;

        const priority =
          isSectionVert
            ? 4.35
            : isTarget || isWitnessPt
              ? 4.10
              : ptObj.origin === "free" || ptObj.origin === "given"
                ? 3.35
                : 2.15;
        const fillColor = isSectionVert
          ? ILLUSTRATION_PALETTE.sectionStroke
          : isWitnessPt && !isTarget
            ? ILLUSTRATION_PALETTE.altitudeStroke
            : ptObj.origin === "derived" && (ptObj.semantic_role === "BOUNDARY_AND_INTERSECTION" || isTarget)
              ? ILLUSTRATION_PALETTE.sectionStroke
              : ILLUSTRATION_PALETTE.edgeSolid;
        const category = isSectionVert
          ? "intersection"
          : formatted.subscript
            ? "math_symbol"
            : "point";
        labelCandidates.push({
          id: `pt:${ptObj.id}`,
          category,
          text: formatted.text,
          ...(formatted.subscript ? { subscript: formatted.subscript } : {}),
          x: cx,
          y: cy,
          priority,
          fill: fillColor,
          fontWeight: isSectionVert || isWitnessPt || isTarget ? 700 : 600,
          isAccent: isSectionVert || isWitnessPt || isTarget,
        });
      }
    }

    // Studied cutting/target plane badges with grounded formatting (`mat_SBC -> (SBC)`)
    for (const { obj, poly3, drawSheet, isTargetPlane } of planesToDraw) {
      const badge = formatGroundedPlaneLabel(obj, scene.objects, quat);
      if (!badge || poly3.length === 0) continue;
      const isFaceMatched = visibleSolids.some((s) => findMatchingSolidFace(obj, s, byId, quat) !== null);
      let anchorPt: [number, number] | null = null;
      let useFreeRadius = false;
      if (isFaceMatched) {
        const pts2 = poly3.map(toPx);
        const mx = pts2.reduce((a, p) => a + p[0], 0) / pts2.length;
        const my = pts2.reduce((a, p) => a + p[1], 0) / pts2.length;
        anchorPt = [mx, my];
        useFreeRadius = true;
      } else if (!drawSheet) {
        let bestScore = -Infinity;
        for (const c3 of poly3) {
          const [px, py] = toPx(c3);
          const distCore = Math.hypot(px - centerX, py - centerY);
          const bmPenalty = px > 140 && py < 30 ? 90 : 0;
          const edgePenalty = px < 14 || px > 166 || py < 12 || py > 98 ? 70 : 0;
          const sc = distCore - bmPenalty - edgePenalty;
          if (sc > bestScore) {
            bestScore = sc;
            anchorPt = [px, py];
          }
        }
        useFreeRadius = true;
      } else {
        let bestScore = -Infinity;
        for (const c3 of poly3) {
          const [px, py] = toPx(c3);
          const distCore = Math.hypot(px - centerX, py - centerY);
          const bmPenalty = px > 142 && py < 30 ? 80 : 0;
          const edgePenalty = px < 12 || px > 168 || py < 10 || py > 100 ? 60 : 0;
          const sc = distCore - bmPenalty - edgePenalty;
          if (sc > bestScore) {
            bestScore = sc;
            anchorPt = [px, py];
          }
        }
      }
      if (anchorPt) {
        labelCandidates.push({
          id: `plane:${obj.id}`,
          category: "plane",
          text: badge,
          x: anchorPt[0],
          y: anchorPt[1],
          priority: isTargetPlane ? 2.85 : 2.45,
          fill: ILLUSTRATION_PALETTE.planeLabel,
          fontWeight: 600,
          isAccent: isTargetPlane,
          isCornerBadge: !useFreeRadius,
        });
      }
    }

    const placedLabelsSummary = placeIllustrationLabels(
      labelCandidates,
      {
        segments: obstacleSegments2d,
        axisSegments: axisSegments2d,
        dotCenters: dotCenters2d,
        rightAngleCenters: rightAngleCenters2d,
        angleArcPoints: angleArcPoints2d,
        centroidX: (sxMin + sxMax) / 2,
        centroidY: (syMin + syMax) / 2,
      },
      sizes,
    );

    const primitives: IllustrationPrimitive[] = [
      ...layerWashes,
      ...layerPlanes,
      ...layerHidden,
      ...layerSectionFills,
      ...layerSectionHidden,
      ...layerSolidVisible,
      ...layerSectionVisible,
      ...layerWitnesses,
      ...layerDots,
      ...placedLabelsSummary.labels,
    ];

    // Combined bounding box including geometry + placed labels for visual centering refinement
    let visMinX = sxMin;
    let visMaxX = sxMax;
    let visMinY = syMin;
    let visMaxY = syMax;
    for (const box of placedLabelsSummary.labelBoxes) {
      if (box.left < visMinX) visMinX = box.left;
      if (box.right > visMaxX) visMaxX = box.right;
      if (box.top < visMinY) visMinY = box.top;
      if (box.bottom > visMaxY) visMaxY = box.bottom;
    }

    return {
      failReason: null,
      primitives,
      placedLabelsSummary,
      coreSpanX,
      coreSpanY,
      usedScale: scale,
      visBounds: { visMinX, visMaxX, visMinY, visMaxY },
    };
  };

  // Pass 1 at optimal usable frame
  let curScale = baseScale;
  let curCenterX = 89;
  let curCenterY = 55;
  let built = buildScaledScene(curScale, curCenterX, curCenterY);
  if (built.failReason) {
    return emptyFailResult(built.failReason, corePts3.length);
  }

  // Pass 2 bounded visual-balance adjustment when labels trigger clipping, bookmark overlap,
  // crowding, or uneven visual margins (strictly isotropic, deterministic)
  const { placedLabelsSummary: p1, visBounds } = built;
  const leftMargin = visBounds.visMinX - 5;
  const rightMargin = ILLUSTRATION_VIEWBOX_W - 5 - visBounds.visMaxX;
  const topMargin = visBounds.visMinY - 4.5;
  const bottomMargin = ILLUSTRATION_VIEWBOX_H - 4.5 - visBounds.visMaxY;
  const horizImbalance = Math.abs(leftMargin - rightMargin);
  const vertImbalance = Math.abs(topMargin - bottomMargin);
  const needsScaleBackoff =
    p1.outOfFrameCount > 0 || p1.bookmarkCollisionCount > 0 || p1.crowdedLabelCount > 0;

  if (needsScaleBackoff || horizImbalance > 9 || vertImbalance > 6) {
    const nextScale = needsScaleBackoff ? curScale * 0.91 : curScale;
    const desiredShiftX = (leftMargin - rightMargin) * -0.45;
    const desiredShiftY = (topMargin - bottomMargin) * -0.45;
    const boundedShiftX = Math.max(-8, Math.min(8, desiredShiftX));
    const boundedShiftY = Math.max(-5, Math.min(5, desiredShiftY));
    const pass2 = buildScaledScene(nextScale, curCenterX + boundedShiftX, curCenterY + boundedShiftY);
    if (!pass2.failReason) {
      const p2 = pass2.placedLabelsSummary;
      const p1Pen = p1.outOfFrameCount * 20 + p1.bookmarkCollisionCount * 15 + p1.severeOverlapCount * 15 + p1.crowdedLabelCount * 6 + p1.labelAxisCollisionCount * 6;
      const p2Pen = p2.outOfFrameCount * 20 + p2.bookmarkCollisionCount * 15 + p2.severeOverlapCount * 15 + p2.crowdedLabelCount * 6 + p2.labelAxisCollisionCount * 6;
      if (p2Pen <= p1Pen) {
        built = pass2;
      }
    }
  }

  const { placedLabelsSummary: finalLabels, primitives, coreSpanX, coreSpanY, usedScale } = built;
  const fillRatioX = Number((coreSpanX / ILLUSTRATION_VIEWBOX_W).toFixed(3));
  const fillRatioY = Number((coreSpanY / ILLUSTRATION_VIEWBOX_H).toFixed(3));

  const visualPassed =
    finalLabels.outOfFrameCount === 0
    && finalLabels.severeOverlapCount === 0
    && finalLabels.crowdedLabelCount === 0
    && finalLabels.labelPointCollisionCount === 0
    && finalLabels.labelAxisCollisionCount === 0
    && finalLabels.bookmarkCollisionCount === 0;

  // Semantic Readability Evaluation (§12 — distinct from raw bounding box / visualQuality)
  const targetSegList = [...semantics.targetDistanceSegments, ...semantics.targetSkewSegments];
  let minTargetSegmentPx: number | null = null;
  let minTargetSegmentForeshorten: number | null = null;
  for (const [ta, tb] of targetSegList) {
    const l3 = len3(sub3(tb, ta));
    if (!(l3 > 1e-6)) continue;
    const pa = projectOrtho(ta, basis);
    const pb = projectOrtho(tb, basis);
    const l2World = Math.hypot(pb.u - pa.u, pb.v - pa.v);
    const l2Px = l2World * usedScale;
    const fRatio = l2World / l3;
    minTargetSegmentPx = minTargetSegmentPx === null ? l2Px : Math.min(minTargetSegmentPx, l2Px);
    minTargetSegmentForeshorten =
      minTargetSegmentForeshorten === null ? fRatio : Math.min(minTargetSegmentForeshorten, fRatio);
  }
  const minFocusPlaneOpen =
    viewpointCtx.focusNormals.length > 0 ? Number(viewpoint.metrics.minFocusOpen.toFixed(3)) : null;
  const curvedSilhouetteClear =
    viewpoint.metrics.minCurvedProtrusion === null || viewpoint.metrics.minCurvedProtrusion >= 0.25;
  const auxiliaryClutterRatio = Number((auxTier4Lines / Math.max(1, totalSemanticLines)).toFixed(3));
  const fillAreaRatio = Number((fillRatioX * fillRatioY).toFixed(3));
  const maxFillRatio = Number(Math.max(fillRatioX, fillRatioY).toFixed(3));
  const elevationPositive = viewpoint.elevationDeg > 0;
  const targetSegmentsVisible =
    targetSegList.length === 0
    || ((minTargetSegmentPx ?? 0) >= 12 && (minTargetSegmentForeshorten ?? 0) >= 0.35);
  const focusOpenOk = minFocusPlaneOpen === null || minFocusPlaneOpen >= 0.22;
  const semanticPassed =
    visualPassed
    && elevationPositive
    && curvedSilhouetteClear
    && targetSegmentsVisible
    && focusOpenOk
    && maxFillRatio >= 0.58
    && fillAreaRatio >= 0.19;

  const diagnostic: IllustrationQualityDiagnostic = {
    pipelineVersion: ILLUSTRATION_PIPELINE_VERSION,
    passed: visualPassed && semanticPassed,
    reason: "ok",
    corePointCount: corePts3.length,
    coreSpanX: round2(coreSpanX),
    coreSpanY: round2(coreSpanY),
    fillRatioX,
    fillRatioY,
    outOfFrameCount: finalLabels.outOfFrameCount,
    overlapCount: finalLabels.severeOverlapCount,
    crowdedLabelCount: finalLabels.crowdedLabelCount,
    minLabelGapPx: finalLabels.minLabelGapPx,
    labelPointCollisionCount: finalLabels.labelPointCollisionCount,
    labelEdgeCollisionCount: finalLabels.labelEdgeCollisionCount,
    labelAxisCollisionCount: finalLabels.labelAxisCollisionCount,
    bookmarkCollisionCount: finalLabels.bookmarkCollisionCount,
    mathematicalFidelity: {
      passed: true,
      validProjection: true,
      finiteCoordinates: true,
      zeroFabricatedSections: true,
      sourcePreserved: true,
    },
    visualQuality: {
      passed: visualPassed,
      fillRatioX,
      fillRatioY,
      outOfFrameCount: finalLabels.outOfFrameCount,
      overlapCount: finalLabels.severeOverlapCount,
      crowdedLabelCount: finalLabels.crowdedLabelCount,
      minLabelGapPx: finalLabels.minLabelGapPx,
      labelPointCollisionCount: finalLabels.labelPointCollisionCount,
      labelEdgeCollisionCount: finalLabels.labelEdgeCollisionCount,
      labelAxisCollisionCount: finalLabels.labelAxisCollisionCount,
      bookmarkCollisionCount: finalLabels.bookmarkCollisionCount,
    },
    semanticReadability: {
      passed: semanticPassed,
      hasExplicitTarget: semantics.hasExplicitTargetGoal,
      targetSegmentCount: targetSegList.length,
      minTargetSegmentPx: minTargetSegmentPx === null ? null : round2(minTargetSegmentPx),
      minTargetSegmentForeshorten:
        minTargetSegmentForeshorten === null ? null : Number(minTargetSegmentForeshorten.toFixed(3)),
      minFocusPlaneOpen,
      curvedSilhouetteClear,
      auxiliaryClutterRatio,
      fillAreaRatio,
      maxFillRatio,
      labelReadabilityClean: visualPassed,
      elevationPositive,
    },
  };

  const plan: IllustrationScenePlan = {
    width: ILLUSTRATION_VIEWBOX_W,
    height: ILLUSTRATION_VIEWBOX_H,
    ariaLabel: options.ariaLabel ?? "Hình minh họa mô phỏng hình học không gian",
    primitives,
    viewpoint,
    diagnostic,
  };

  const svgMarkup = serializeIllustrationSvg(plan);
  const tEnd = typeof performance !== "undefined" ? performance.now() : Date.now();

  return {
    ok: true,
    plan,
    svgMarkup,
    fingerprint,
    viewpoint,
    diagnostic,
    renderState,
    renderMs: Number(Math.max(0, tEnd - tStart).toFixed(3)),
  };
}
