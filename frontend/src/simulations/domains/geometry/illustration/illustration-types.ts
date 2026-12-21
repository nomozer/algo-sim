import type { Scene3D } from "../scene3d-model";
import type { IllustrationRenderableState } from "./illustration-identity";

export const ILLUSTRATION_PIPELINE_VERSION = "svg-illustration/2";
export const ILLUSTRATION_PRESENTATION_REVISION = "2.1";
export const ILLUSTRATION_VIEWBOX_W = 180;
export const ILLUSTRATION_VIEWBOX_H = 110;

export type IllustrationLabelCategory =
  | "point"
  | "axis"
  | "plane"
  | "line"
  | "solid"
  | "intersection"
  | "math_symbol";

/**
 * Shared `Informative Mathematical Illustration` palette aligned with the
 * 11 official published SVGs and `GEO2D_TOKENS`.
 */
export const ILLUSTRATION_PALETTE = {
  bgSoft: "#F6F5F4",
  edgeSolid: "#1E293B",
  edgeHidden: "#64748B",
  shellFillPrimary: "rgba(148, 163, 184, 0.10)",
  shellFillBase: "rgba(148, 163, 184, 0.16)",
  shellFillSecondary: "rgba(98, 174, 240, 0.08)",
  sphereStrokeStandalone: "#334155",
  sphereFillStandalone: "rgba(148, 163, 184, 0.09)",
  circumsphereStroke: "#0F766E",
  circumsphereFill: "rgba(15, 118, 110, 0.06)",
  insphereStroke: "#0F766E",
  insphereFill: "rgba(15, 118, 110, 0.08)",
  inscribedCircleStroke: "#D97706",
  inscribedCircleFill: "rgba(217, 119, 6, 0.08)",
  sectionStroke: "#C85A32",
  sectionFill: "rgba(200, 90, 50, 0.24)",
  planeStroke: "rgba(109, 40, 217, 0.54)",
  planeFill: "rgba(109, 40, 217, 0.105)",
  planeTargetStroke: "rgba(109, 40, 217, 0.66)",
  planeTargetFill: "rgba(109, 40, 217, 0.145)",
  planeLabel: "#6D28D9",
  altitudeStroke: "#0F766E",
  targetStroke: "#2563EB",
  angleArcFill: "rgba(37, 99, 235, 0.22)",
  auxiliaryStroke: "#64748B",
  axisStroke: "#475569",
  axisHighlight: "#0F766E",
  haloStroke: "#F6F5F4",
  fontFamily: "Inter, system-ui, sans-serif",
} as const;

export type IllustrationRejectReason =
  | "ok"
  | "invalid_scene"
  | "empty_framing"
  | "degenerate_bounds"
  | "out_of_frame"
  | "degenerate_curved_projection"
  | "non_finite_projection";

export interface IllustrationViewpointMetrics {
  readonly dienTichBao: number;
  readonly khoangDinhMin: number;
  readonly khoangDinhCanhMin: number;
  readonly doSau: number;
  readonly matNghiengMin: number;
  readonly minFocusOpen: number;
  readonly minBaseOpen: number;
  readonly minSegForeshorten: number;
  readonly minCurvedProtrusion: number | null;
  readonly aspectFit: number;
}

export interface IllustrationViewpoint {
  readonly dir: readonly [number, number, number];
  readonly azimuthDeg: number;
  readonly elevationDeg: number;
  readonly candidateCount: number;
  readonly score: number;
  readonly metrics: IllustrationViewpointMetrics;
}

export interface IllustrationQualityDiagnostic {
  readonly pipelineVersion: string;
  readonly passed: boolean;
  readonly reason: IllustrationRejectReason;
  readonly corePointCount: number;
  readonly coreSpanX: number;
  readonly coreSpanY: number;
  readonly fillRatioX: number;
  readonly fillRatioY: number;
  readonly outOfFrameCount: number;
  readonly overlapCount: number;
  readonly crowdedLabelCount: number;
  readonly minLabelGapPx: number | null;
  readonly labelPointCollisionCount: number;
  readonly labelEdgeCollisionCount: number;
  readonly labelAxisCollisionCount: number;
  readonly bookmarkCollisionCount: number;
  readonly mathematicalFidelity: {
    readonly passed: boolean;
    readonly validProjection: boolean;
    readonly finiteCoordinates: boolean;
    readonly zeroFabricatedSections: boolean;
    readonly sourcePreserved: boolean;
  };
  readonly visualQuality: {
    readonly passed: boolean;
    readonly fillRatioX: number;
    readonly fillRatioY: number;
    readonly outOfFrameCount: number;
    readonly overlapCount: number;
    readonly crowdedLabelCount: number;
    readonly minLabelGapPx: number | null;
    readonly labelPointCollisionCount: number;
    readonly labelEdgeCollisionCount: number;
    readonly labelAxisCollisionCount: number;
    readonly bookmarkCollisionCount: number;
  };
  readonly semanticReadability: {
    readonly passed: boolean;
    readonly hasExplicitTarget: boolean;
    readonly targetSegmentCount: number;
    readonly minTargetSegmentPx: number | null;
    readonly minTargetSegmentForeshorten: number | null;
    readonly minFocusPlaneOpen: number | null;
    readonly curvedSilhouetteClear: boolean;
    readonly auxiliaryClutterRatio: number;
    readonly fillAreaRatio: number;
    readonly maxFillRatio: number;
    readonly labelReadabilityClean: boolean;
    readonly elevationPositive: boolean;
  };
}

export interface SvgPolygonItem {
  readonly kind: "polygon";
  readonly points: readonly (readonly [number, number])[];
  readonly fill: string;
  readonly stroke?: string;
  readonly strokeWidth?: number;
  readonly strokeDasharray?: string;
  readonly strokeOpacity?: number;
}

export interface SvgCircleItem {
  readonly kind: "circle";
  readonly cx: number;
  readonly cy: number;
  readonly r: number;
  readonly fill: string;
  readonly stroke: string;
  readonly strokeWidth: number;
  readonly strokeOpacity?: number;
}

export interface SvgPathItem {
  readonly kind: "path";
  readonly d: string;
  readonly fill?: string;
  readonly stroke: string;
  readonly strokeWidth: number;
  readonly strokeDasharray?: string;
  readonly strokeOpacity?: number;
}

export interface SvgLineItem {
  readonly kind: "line";
  readonly x1: number;
  readonly y1: number;
  readonly x2: number;
  readonly y2: number;
  readonly stroke: string;
  readonly strokeWidth: number;
  readonly strokeDasharray?: string;
  readonly strokeOpacity?: number;
}

export interface SvgPolylineItem {
  readonly kind: "polyline";
  readonly points: readonly (readonly [number, number])[];
  readonly stroke: string;
  readonly strokeWidth: number;
  readonly strokeOpacity?: number;
}

export interface SvgVertexDotItem {
  readonly kind: "dot";
  readonly cx: number;
  readonly cy: number;
  readonly r: number;
  readonly fill: string;
}

export interface SvgLabelItem {
  readonly kind: "label";
  readonly id: string;
  readonly category?: IllustrationLabelCategory;
  readonly text: string;
  readonly subscript?: string;
  readonly x: number;
  readonly y: number;
  readonly fontSize: number;
  readonly fontWeight: number;
  readonly fontStyle?: "italic" | "normal";
  readonly fill: string;
}

export type IllustrationPrimitive =
  | SvgPolygonItem
  | SvgCircleItem
  | SvgPathItem
  | SvgLineItem
  | SvgPolylineItem
  | SvgVertexDotItem
  | SvgLabelItem;

export interface IllustrationScenePlan {
  readonly width: number;
  readonly height: number;
  readonly ariaLabel: string;
  readonly primitives: readonly IllustrationPrimitive[];
  readonly viewpoint: IllustrationViewpoint;
  readonly diagnostic: IllustrationQualityDiagnostic;
}

export type IllustrationModeResult =
  | {
      readonly ok: true;
      readonly plan: IllustrationScenePlan;
      readonly svgMarkup: string;
      readonly fingerprint: string;
      readonly viewpoint: IllustrationViewpoint;
      readonly diagnostic: IllustrationQualityDiagnostic;
      readonly renderState: IllustrationRenderableState;
      readonly renderMs: number;
    }
  | {
      readonly ok: false;
      readonly reason: IllustrationRejectReason;
      readonly diagnostic: IllustrationQualityDiagnostic;
    };

export interface IllustrationModeOptions {
  readonly scene: Scene3D | null | undefined;
  readonly stepIndex?: number;
  readonly sourceKind?: "public_sample" | "personal_history" | "shared_link" | "workspace";
  readonly sourceId?: string;
  readonly revisionKey?: string | null;
  readonly userId?: number | null;
  readonly ariaLabel?: string;
  readonly bypassCache?: boolean;
}
