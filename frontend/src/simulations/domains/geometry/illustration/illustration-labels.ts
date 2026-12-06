import { toVec3, type SceneObject, type Vec3 } from "../scene3d-model";
import { kyHieu } from "../scene3d-presentation";
import {
  cross3,
  dot3,
  len3,
  norm3,
  rotateByQuat,
  sub3,
  type Quat4,
} from "./illustration-math";
import {
  ILLUSTRATION_PALETTE,
  ILLUSTRATION_VIEWBOX_H,
  ILLUSTRATION_VIEWBOX_W,
  type IllustrationLabelCategory,
  type SvgLabelItem,
} from "./illustration-types";

export const MIN_LABEL_CLEARANCE_PX = 2.0;

export interface LabelCandidateInput {
  readonly id: string;
  readonly category: IllustrationLabelCategory;
  readonly text: string;
  readonly subscript?: string;
  readonly x: number;
  readonly y: number;
  readonly priority: number;
  readonly fill: string;
  readonly fontWeight: number;
  readonly isAccent: boolean;
  readonly isCornerBadge?: boolean;
  readonly isAxisLabel?: boolean;
  readonly axisDir2d?: readonly [number, number];
}

export interface LabelPlacementObstacles {
  readonly segments: readonly (readonly [number, number, number, number])[];
  readonly axisSegments: readonly (readonly [number, number, number, number])[];
  readonly dotCenters: readonly (readonly [number, number, number])[];
  readonly rightAngleCenters: readonly (readonly [number, number])[];
  readonly angleArcPoints?: readonly (readonly [number, number])[];
  readonly centroidX: number;
  readonly centroidY: number;
}

export interface LabelBox {
  readonly left: number;
  readonly top: number;
  readonly right: number;
  readonly bottom: number;
}

/**
 * Top-right bookmark button `.lib-card-bookmark-btn` sits at top:8px right:8px (30x30px)
 * inside `.lib-card-thumb` (~260-320px x 116px) -> guard top-right corner in 180x110 viewBox.
 */
const BOOKMARK_EXCLUSION: LabelBox = {
  left: 145,
  top: 0,
  right: ILLUSTRATION_VIEWBOX_W,
  bottom: 28,
};

export function estimateLabelBox(
  text: string,
  cx: number,
  cy: number,
  fontSize: number,
  subscript?: string,
): LabelBox {
  const effectiveLen = text.length + (subscript ? subscript.length * 0.72 : 0);
  const halfW = Math.max(fontSize * 0.44, (effectiveLen * fontSize * 0.58) / 2);
  const halfH = fontSize * (subscript ? 0.62 : 0.55);
  return {
    left: cx - halfW,
    top: cy - halfH,
    right: cx + halfW,
    bottom: cy + halfH,
  };
}

export function rectsOverlapArea(a: LabelBox, b: LabelBox, pad = 0): number {
  const ix = Math.min(a.right + pad, b.right + pad) - Math.max(a.left - pad, b.left - pad);
  const iy = Math.min(a.bottom + pad, b.bottom + pad) - Math.max(a.top - pad, b.top - pad);
  return ix > 0 && iy > 0 ? ix * iy : 0;
}

export function rectEdgeGap(a: LabelBox, b: LabelBox): number {
  const dx = Math.max(0, a.left - b.right, b.left - a.right);
  const dy = Math.max(0, a.top - b.bottom, b.top - a.bottom);
  return Math.hypot(dx, dy);
}

function segmentIntersectsRect(x1: number, y1: number, x2: number, y2: number, r: LabelBox, pad = 0.8): boolean {
  const loX = r.left - pad;
  const hiX = r.right + pad;
  const loY = r.top - pad;
  const hiY = r.bottom + pad;
  // Quick bbox reject
  if (Math.max(x1, x2) < loX || Math.min(x1, x2) > hiX || Math.max(y1, y2) < loY || Math.min(y1, y2) > hiY) {
    return false;
  }
  const steps = Math.max(8, Math.min(20, Math.ceil(Math.hypot(x2 - x1, y2 - y1) / 3)));
  for (let i = 0; i <= steps; i += 1) {
    const t = i / steps;
    const x = x1 + (x2 - x1) * t;
    const y = y1 + (y2 - y1) * t;
    if (x >= loX && x <= hiX && y >= loY && y <= hiY) return true;
  }
  return false;
}

function pointInsideRect(px: number, py: number, pr: number, r: LabelBox): boolean {
  return px + pr >= r.left && px - pr <= r.right && py + pr >= r.top && py - pr <= r.bottom;
}

export interface AdaptiveLabelSizes {
  readonly pointFontSize: number;
  readonly accentFontSize: number;
  readonly badgeFontSize: number;
  readonly baseOffsetPx: number;
  readonly dotRadius: number;
  readonly accentDotRadius: number;
}

export function adaptiveLabelSizing(pointLabelCount: number): AdaptiveLabelSizes {
  if (pointLabelCount >= 12) {
    return {
      pointFontSize: 7.4,
      accentFontSize: 7.9,
      badgeFontSize: 7.4,
      baseOffsetPx: 7.5,
      dotRadius: 1.65,
      accentDotRadius: 2.05,
    };
  }
  if (pointLabelCount >= 8) {
    return {
      pointFontSize: 7.9,
      accentFontSize: 8.3,
      badgeFontSize: 7.8,
      baseOffsetPx: 7.8,
      dotRadius: 1.8,
      accentDotRadius: 2.2,
    };
  }
  return {
    pointFontSize: 8.4,
    accentFontSize: 8.6,
    badgeFontSize: 8.2,
    baseOffsetPx: 8.2,
    dotRadius: 1.95,
    accentDotRadius: 2.35,
  };
}

/**
 * Grounded plane notation formatter (§8):
 * Only rewrites technical prefixes (`mat_SBC` -> `(SBC)`) when EVERY point token maps
 * to an existing non-collinear vertex lying geometrically on that plane in the source Scene3D.
 * Never invents point names, never mutates `Scene3D`, and safely omits ungrounded technical IDs.
 */
export function formatGroundedPlaneLabel(
  planeObj: SceneObject,
  allObjects: readonly SceneObject[],
  quat: Quat4,
): string | null {
  const raw = kyHieu(planeObj);
  if (!raw) return null;

  // Clean existing mathematical notations: `(P)`, `(SBC)`, `(A'BC)`, `α`, `(α)`, etc.
  if (/^(?:\([A-Za-zα-ωΑ-Ω0-9'′]+\)|[α-ωΑ-Ω])$/u.test(raw)) {
    return raw;
  }

  const techMatch = raw.match(/^(?:mat|mp|plane)_([A-Za-z0-9'′]+)$/i);
  if (techMatch) {
    const suffix = techMatch[1]!;
    const tokens = suffix.match(/[A-Z][0-9]*['′]?/g);
    if (!tokens || tokens.join("") !== suffix || tokens.length < 3) {
      return null;
    }
    const uniqueTokens = [...new Set(tokens)];
    if (uniqueTokens.length < 3) return null;

    const matchedPts: Vec3[] = [];
    for (const tok of uniqueTokens) {
      const candidates = allObjects.filter(
        (o) => o.type === "point3" && o.xyz && kyHieu(o) === tok,
      );
      if (candidates.length !== 1) return null;
      matchedPts.push(rotateByQuat(toVec3(candidates[0]!.xyz!), quat));
    }

    // Verify points are non-collinear and lie on `planeObj` when plane geometry is present
    const v1 = sub3(matchedPts[1]!, matchedPts[0]!);
    const v2 = sub3(matchedPts[2]!, matchedPts[0]!);
    if (len3(cross3(v1, v2)) <= 1e-6) return null;

    if (planeObj.point && planeObj.normal) {
      const plPt = rotateByQuat(toVec3(planeObj.point), quat);
      const plN = norm3(rotateByQuat(toVec3(planeObj.normal), quat));
      if (len3(plN) < 0.5) return null;
      const scaleRef = Math.max(1, len3(v1), len3(v2));
      const tol = 1e-3 * scaleRef;
      const allOnPlane = matchedPts.every((p) => Math.abs(dot3(sub3(p, plPt), plN)) <= tol);
      if (!allOnPlane) return null;
    }

    return `(${tokens.join("")})`;
  }

  // Any remaining raw underscore technical identifier is suppressed cleanly rather than printed verbatim
  if (raw.includes("_")) {
    return null;
  }

  return raw;
}

/**
 * Grounded point label formatter (§8):
 * Preserves merged coincident labels (`A ≡ H`), converts grounded subscript notation like
 * `H_A` ONLY when base point `A` exists in the scene, and suppresses non-student technical
 * suffixes like `P1_perp` / `P2_perp` safely without fabricating labels or renaming vertices.
 */
export function formatGroundedPointLabel(
  rawMerged: string,
  validSinglePointNotations: ReadonlySet<string>,
): { readonly text: string; readonly subscript?: string } | null {
  const parts = rawMerged
    .split(" ≡ ")
    .map((p) => p.trim())
    .filter(Boolean);
  if (parts.length === 0) return null;

  const isRawTech = (p: string) =>
    /_(?:perp|aux|tmp|helper|internal|proj|foot|mid|inter|deriv)\b/i.test(p);

  if (parts.length === 1) {
    const single = parts[0]!;
    if (!single.includes("_")) return { text: single };
    if (isRawTech(single)) return null;
    const subMatch = single.match(/^([A-Z]['′]?)_([A-Z][0-9]*['′]?)$/);
    if (subMatch && validSinglePointNotations.has(subMatch[2]!)) {
      return { text: subMatch[1]!, subscript: subMatch[2]! };
    }
    return null;
  }

  const kept: string[] = [];
  for (const p of parts) {
    if (!p.includes("_")) {
      kept.push(p);
      continue;
    }
    if (isRawTech(p)) continue;
    const subMatch = p.match(/^([A-Z]['′]?)_([A-Z][0-9]*['′]?)$/);
    if (subMatch && validSinglePointNotations.has(subMatch[2]!)) {
      kept.push(`${subMatch[1]!}${subMatch[2]!}`);
    }
  }
  if (kept.length === 0) return null;
  return { text: [...new Set(kept)].join(" ≡ ") };
}

export interface PlacedLabelsSummary {
  readonly labels: readonly SvgLabelItem[];
  readonly labelBoxes: readonly LabelBox[];
  readonly outOfFrameCount: number;
  readonly severeOverlapCount: number;
  readonly crowdedLabelCount: number;
  readonly minLabelGapPx: number | null;
  readonly labelPointCollisionCount: number;
  readonly labelEdgeCollisionCount: number;
  readonly labelAxisCollisionCount: number;
  readonly bookmarkCollisionCount: number;
}

export function placeIllustrationLabels(
  candidates: readonly LabelCandidateInput[],
  obstacles: LabelPlacementObstacles,
  sizes: AdaptiveLabelSizes,
): PlacedLabelsSummary {
  const sorted = [...candidates].sort((a, b) => b.priority - a.priority || a.id.localeCompare(b.id));
  const placed: { rect: LabelBox; item: LabelCandidateInput }[] = [];
  const labels: SvgLabelItem[] = [];

  const anglesRad: number[] = [];
  for (let i = 0; i < 16; i += 1) {
    anglesRad.push((i * Math.PI * 2) / 16);
  }
  const badgeAngles = [0, 1, -1, 2, -2, 3, -3, 4].map((k) => (k * Math.PI) / 4);

  for (const cand of sorted) {
    const fontSize = cand.isCornerBadge
      ? sizes.badgeFontSize
      : cand.isAccent
        ? sizes.accentFontSize
        : sizes.pointFontSize;
    const outDx = cand.x - obstacles.centroidX;
    const outDy = cand.y - obstacles.centroidY;
    const outLen = Math.hypot(outDx, outDy);
    const ux = outLen > 1e-4 ? outDx / outLen : 0;
    const uy = outLen > 1e-4 ? outDy / outLen : -1;

    const radii = cand.isCornerBadge
      ? [0, 5.5, 9.5, 13.5]
      : cand.isAxisLabel
        ? [5.4, 8.2, 11.2]
        : cand.category === "plane" && cand.text.length >= 4
          ? [sizes.baseOffsetPx, sizes.baseOffsetPx + 3.6, sizes.baseOffsetPx + 7.5, sizes.baseOffsetPx + 11.5, sizes.baseOffsetPx + 15.5]
          : [sizes.baseOffsetPx, sizes.baseOffsetPx + 2.8, sizes.baseOffsetPx + 5.4];

    let bestCost = Infinity;
    let bestX = cand.x;
    let bestY = cand.y;
    let bestRect = estimateLabelBox(cand.text, cand.x, cand.y, fontSize, cand.subscript);

    const candidateAngles = cand.isCornerBadge
      ? badgeAngles.map((delta) => Math.atan2(uy, ux) + delta)
      : anglesRad;

    for (const rDist of radii) {
      for (const ang of candidateAngles) {
        if (rDist === 0 && ang !== candidateAngles[0]) continue;
        const cx = rDist === 0 ? cand.x : cand.x + Math.cos(ang) * rDist;
        const cy = rDist === 0 ? cand.y : cand.y + Math.sin(ang) * rDist;
        const rect = estimateLabelBox(cand.text, cx, cy, fontSize, cand.subscript);

        let cost = 0;

        // 1. Out-of-viewBox margin guard
        const margin = 3.2;
        if (rect.left < margin) cost += 220 + (margin - rect.left) * 200;
        if (rect.right > ILLUSTRATION_VIEWBOX_W - margin) {
          cost += 220 + (rect.right - (ILLUSTRATION_VIEWBOX_W - margin)) * 200;
        }
        if (rect.top < margin) cost += 220 + (margin - rect.top) * 200;
        if (rect.bottom > ILLUSTRATION_VIEWBOX_H - margin) {
          cost += 220 + (rect.bottom - (ILLUSTRATION_VIEWBOX_H - margin)) * 200;
        }

        // 2. Bookmark top-right zone avoidance
        const bmArea = rectsOverlapArea(rect, BOOKMARK_EXCLUSION, 1.0);
        if (bmArea > 0) cost += 340 + bmArea * 50;

        // 3. Unified label-to-label collision AND minimum spacing clearance across ALL categories
        for (const prev of placed) {
          const ov = rectsOverlapArea(rect, prev.rect, 0);
          if (ov > 0) {
            cost += 650 + ov * 100;
          } else {
            const gap = rectEdgeGap(rect, prev.rect);
            if (gap < MIN_LABEL_CLEARANCE_PX + 0.6) {
              const deficit = MIN_LABEL_CLEARANCE_PX + 0.6 - gap;
              cost += 340 * (deficit / (MIN_LABEL_CLEARANCE_PX + 0.6)) + deficit * 90;
            }
          }
        }

        // 4. Axis line/arrowhead collision avoidance
        for (const [ax1, ay1, ax2, ay2] of obstacles.axisSegments) {
          if (segmentIntersectsRect(ax1, ay1, ax2, ay2, rect, 1.05)) {
            cost += cand.isAxisLabel ? 55 : 120;
          }
        }

        // 5. Vertex dot & right-angle marker avoidance (check ALL dots including own dot)
        for (const [dx, dy, dr] of obstacles.dotCenters) {
          const isSelf = Math.hypot(dx - cand.x, dy - cand.y) < 0.5;
          if (!isSelf && pointInsideRect(dx, dy, dr + 0.7, rect)) {
            cost += 280;
          } else if (isSelf && pointInsideRect(dx, dy, dr + 0.35, rect)) {
            cost += 240;
          }
        }
        for (const [rx, ry] of obstacles.rightAngleCenters) {
          if (pointInsideRect(rx, ry, 2.8, rect)) {
            cost += 75;
          }
        }
        if (obstacles.angleArcPoints) {
          for (const [ax, ay] of obstacles.angleArcPoints) {
            if (pointInsideRect(ax, ay, 1.6, rect)) {
              cost += 70;
              break;
            }
          }
        }

        // 6. Edge crossing avoidance
        for (const [sx1, sy1, sx2, sy2] of obstacles.segments) {
          if (segmentIntersectsRect(sx1, sy1, sx2, sy2, rect, 0.75)) {
            cost += 26;
          }
        }

        // 7. Directional preference
        if (rDist > 0) {
          const dirX = Math.cos(ang);
          const dirY = Math.sin(ang);
          if (cand.isAxisLabel && cand.axisDir2d) {
            // Place axis label near the tip or slightly beside the tip, avoiding backing over an on-axis vertex
            const axDot = dirX * cand.axisDir2d[0] + dirY * cand.axisDir2d[1];
            if (axDot < -0.15) cost += 26 * (-axDot);
            cost += (rDist - radii[0]!) * 1.4;
          } else {
            const alignOut = dirX * ux + dirY * uy;
            cost += (1 - alignOut) * 6;
            cost += (rDist - radii[0]!) * 1.9;
          }
        }

        if (cost < bestCost) {
          bestCost = cost;
          bestX = cx;
          bestY = cy;
          bestRect = rect;
        }
      }
    }

    // Only drop extreme low-priority non-accent labels in overly dense >=15-label scenes if unavoidable
    const severeOverlap = placed.some((prev) => {
      const ov = rectsOverlapArea(bestRect, prev.rect, 0);
      const minA = Math.min(
        (bestRect.right - bestRect.left) * (bestRect.bottom - bestRect.top),
        (prev.rect.right - prev.rect.left) * (prev.rect.bottom - prev.rect.top),
      );
      return minA > 0 && ov / minA > 0.25;
    });
    if (severeOverlap && candidates.length >= 15 && cand.priority < 2.0 && !cand.isAccent && !cand.isAxisLabel) {
      continue;
    }

    placed.push({ rect: bestRect, item: cand });
    labels.push({
      kind: "label",
      id: cand.id,
      category: cand.category,
      text: cand.text,
      ...(cand.subscript ? { subscript: cand.subscript } : {}),
      x: Number(bestX.toFixed(2)),
      y: Number(bestY.toFixed(2)),
      fontSize,
      fontWeight: cand.fontWeight,
      fontStyle: cand.isCornerBadge || cand.isAxisLabel ? "italic" : "normal",
      fill: cand.fill || ILLUSTRATION_PALETTE.edgeSolid,
    });
  }

  let outOfFrameCount = 0;
  let bookmarkCollisionCount = 0;
  let severeOverlapCount = 0;
  let crowdedLabelCount = 0;
  let minLabelGapPx: number | null = null;
  let labelPointCollisionCount = 0;
  let labelEdgeCollisionCount = 0;
  let labelAxisCollisionCount = 0;

  for (let i = 0; i < placed.length; i += 1) {
    const { rect: r, item } = placed[i]!;
    if (
      r.left < 1.5
      || r.right > ILLUSTRATION_VIEWBOX_W - 1.5
      || r.top < 1.5
      || r.bottom > ILLUSTRATION_VIEWBOX_H - 1.5
    ) {
      outOfFrameCount += 1;
    }
    if (rectsOverlapArea(r, BOOKMARK_EXCLUSION, 0) > 1.0) {
      bookmarkCollisionCount += 1;
    }
    if (obstacles.dotCenters.some(([dx, dy, dr]) => pointInsideRect(dx, dy, dr + 0.15, r))) {
      labelPointCollisionCount += 1;
    }
    if (obstacles.segments.some(([sx1, sy1, sx2, sy2]) => segmentIntersectsRect(sx1, sy1, sx2, sy2, r, 0.3))) {
      labelEdgeCollisionCount += 1;
    }
    // Check axis segments (skip self axis tip endpoint segment when distance to own tip is only the label's small anchor offset)
    const hitAxis = obstacles.axisSegments.some(([ax1, ay1, ax2, ay2]) => {
      if (!segmentIntersectsRect(ax1, ay1, ax2, ay2, r, 0.35)) return false;
      if (item.isAxisLabel) {
        // An axis letter near its own tip may sit just outside the arrowhead; only flag if it overlaps the shaft body away from tip
        return segmentIntersectsRect(ax1, ay1, ax2, ay2, r, -0.15);
      }
      return true;
    });
    if (hitAxis) {
      labelAxisCollisionCount += 1;
    }

    for (let j = i + 1; j < placed.length; j += 1) {
      const rOther = placed[j]!.rect;
      const ov = rectsOverlapArea(r, rOther, 0);
      const minA = Math.min(
        (r.right - r.left) * (r.bottom - r.top),
        (rOther.right - rOther.left) * (rOther.bottom - rOther.top),
      );
      if (ov > 0.25 || (minA > 0 && ov / minA > 0.05)) {
        severeOverlapCount += 1;
        minLabelGapPx = minLabelGapPx === null ? 0 : Math.min(minLabelGapPx, 0);
      } else {
        const gap = rectEdgeGap(r, rOther);
        minLabelGapPx = minLabelGapPx === null ? gap : Math.min(minLabelGapPx, gap);
        if (gap < MIN_LABEL_CLEARANCE_PX) {
          crowdedLabelCount += 1;
        }
      }
    }
  }

  return {
    labels,
    labelBoxes: placed.map((p) => p.rect),
    outOfFrameCount,
    severeOverlapCount,
    crowdedLabelCount,
    minLabelGapPx: minLabelGapPx === null ? null : Number(minLabelGapPx.toFixed(2)),
    labelPointCollisionCount,
    labelEdgeCollisionCount,
    labelAxisCollisionCount,
    bookmarkCollisionCount,
  };
}
