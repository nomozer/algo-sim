import React, { useEffect, useMemo, useRef, useState } from "react";
import { GeometryFamilyIcon, normalizeGeometryFamily } from "../../../../components/geometry2d/family-icons";
import type { Scene3D } from "../scene3d-model";
import {
  peekIllustrationCachedIfMemoized,
  resolveIllustrationCached,
} from "./illustration-cache";
import {
  getIllustrationSceneRefId,
  resolveIllustrationScope,
} from "./illustration-identity";
import { renderIllustrationMode } from "./illustration-renderer";
import {
  enqueueIllustrationRender,
  enqueueWarmIllustrationReveal,
  tryClaimSyncWarmMountSlot,
} from "./illustration-scheduler";
import { ILLUSTRATION_PALETTE, type IllustrationModeResult } from "./illustration-types";

export interface IllustrationSurfaceProps {
  readonly scene?: Scene3D | null;
  readonly stepIndex?: number;
  readonly solidFamily?: string | null;
  readonly sourceKind?: "public_sample" | "personal_history" | "shared_link" | "workspace";
  readonly sourceId?: string;
  readonly revisionKey?: string | null;
  readonly userId?: number | null;
  readonly ariaLabel?: string;
  readonly className?: string;
  readonly deferColdRender?: boolean;
}

/**
 * Pure presentation component rendering adaptive `Informative Mathematical Illustration`
 * vector output directly from `Scene3D`, with zero WebGL contexts, zero Scene3D mutation,
 * zero hover re-renders, zero synchronous hashing on mount/tab-switch when `deferColdRender` is enabled,
 * and safe `GeometryFamilyIcon` fallback when Scene3D is absent or invalid.
 */
export const IllustrationSurface = React.memo(function IllustrationSurface({
  scene,
  stepIndex,
  solidFamily,
  sourceKind = "personal_history",
  sourceId = "inline",
  revisionKey = null,
  userId = null,
  ariaLabel,
  className,
  deferColdRender = false,
}: IllustrationSurfaceProps) {
  const canDeferBrowser =
    deferColdRender
    && typeof window !== "undefined"
    && typeof window.requestAnimationFrame === "function";

  const queueKey = useMemo(() => {
    if (!canDeferBrowser || !scene) {
      return null;
    }
    const scope = resolveIllustrationScope(sourceKind, userId);
    return `${scope}|${sourceId}|${revisionKey ?? ""}|ref:${getIllustrationSceneRefId(scene)}|step:${stepIndex ?? "final"}`;
  }, [canDeferBrowser, scene, sourceKind, sourceId, revisionKey, userId, stepIndex]);

  const warmProbe = useMemo(() => {
    const opts = {
      scene,
      stepIndex,
      sourceKind,
      sourceId,
      revisionKey,
      userId,
      ariaLabel,
    };
    if (!scene) {
      return { mode: "sync" as const, result: renderIllustrationMode(opts) };
    }
    if (!canDeferBrowser) {
      return { mode: "sync" as const, result: resolveIllustrationCached(opts) };
    }
    const warmHit = peekIllustrationCachedIfMemoized(opts);
    return warmHit
      ? { mode: "warm" as const, result: warmHit }
      : { mode: "cold" as const, result: null };
  }, [scene, stepIndex, sourceKind, sourceId, revisionKey, userId, ariaLabel, canDeferBrowser]);

  const [asyncEntry, setAsyncEntry] = useState<{
    readonly key: string;
    readonly result: IllustrationModeResult;
  } | null>(null);
  const syncWarmClaimRef = useRef<{ readonly key: string; readonly allowed: boolean } | null>(null);

  let syncResult: IllustrationModeResult | null = null;
  let needsWarmReveal = false;
  if (warmProbe.mode === "sync") {
    syncResult = warmProbe.result;
  } else if (warmProbe.mode === "warm" && queueKey) {
    if (asyncEntry?.key === queueKey) {
      syncResult = asyncEntry.result;
    } else {
      if (syncWarmClaimRef.current?.key !== queueKey) {
        syncWarmClaimRef.current = {
          key: queueKey,
          allowed: tryClaimSyncWarmMountSlot(),
        };
      }
      if (syncWarmClaimRef.current.allowed) {
        syncResult = warmProbe.result;
      } else {
        needsWarmReveal = true;
      }
    }
  }

  useEffect(() => {
    if (!canDeferBrowser || !scene || !queueKey) {
      return;
    }
    if (warmProbe.mode === "warm") {
      if (!needsWarmReveal) {
        return;
      }
      let active = true;
      const cancel = enqueueWarmIllustrationReveal(queueKey, () => {
        if (active) {
          setAsyncEntry({ key: queueKey, result: warmProbe.result });
        }
      });
      return () => {
        active = false;
        cancel();
      };
    }
    if (warmProbe.mode !== "cold" || asyncEntry?.key === queueKey) {
      return;
    }
    let active = true;
    const cancel = enqueueIllustrationRender(
      queueKey,
      {
        scene,
        stepIndex,
        sourceKind,
        sourceId,
        revisionKey,
        userId,
        ariaLabel,
      },
      (res) => {
        if (active) {
          setAsyncEntry({ key: queueKey, result: res });
        }
      },
    );
    return () => {
      active = false;
      cancel();
    };
  }, [
    canDeferBrowser,
    scene,
    stepIndex,
    queueKey,
    warmProbe,
    needsWarmReveal,
    asyncEntry,
    sourceKind,
    sourceId,
    revisionKey,
    userId,
    ariaLabel,
  ]);

  const result = syncResult ?? (queueKey && asyncEntry?.key === queueKey ? asyncEntry.result : null);

  if (result === null) {
    return (
      <div className={className ?? "lib-card-saved-thumb"} data-illustration-status="pending">
        <GeometryFamilyIcon family={normalizeGeometryFamily(solidFamily ?? "")} size={34} />
      </div>
    );
  }

  if (!result.ok) {
    if (sourceKind === "workspace") {
      return <div className="empty-state" role="status">Chưa có minh họa 2D ở bước này.</div>;
    }
    return (
      <div className={className ?? "lib-card-saved-thumb"} data-illustration-status="fallback">
        <GeometryFamilyIcon family={normalizeGeometryFamily(solidFamily ?? "")} size={34} />
      </div>
    );
  }

  const { plan } = result;
  return (
    <svg
      xmlns="http://www.w3.org/2000/svg"
      viewBox={`0 0 ${plan.width} ${plan.height}`}
      width={plan.width}
      height={plan.height}
      fill="none"
      role="img"
      aria-label={plan.ariaLabel}
      className={className ?? "lib-card-thumb-svg"}
      data-illustration-status="ready"
    >
      {plan.primitives.map((p, idx) => {
        if (p.kind === "polygon") {
          return (
            <polygon
              key={idx}
              points={p.points.map(([x, y]) => `${Number(x.toFixed(2))},${Number(y.toFixed(2))}`).join(" ")}
              fill={p.fill}
              stroke={p.stroke ?? "none"}
              strokeWidth={p.strokeWidth ?? 1}
              strokeLinejoin="round"
              strokeDasharray={p.strokeDasharray}
              strokeOpacity={p.strokeOpacity}
            />
          );
        }
        if (p.kind === "circle") {
          return (
            <circle
              key={idx}
              cx={Number(p.cx.toFixed(2))}
              cy={Number(p.cy.toFixed(2))}
              r={Number(p.r.toFixed(2))}
              fill={p.fill}
              stroke={p.stroke}
              strokeWidth={p.strokeWidth}
              strokeOpacity={p.strokeOpacity}
            />
          );
        }
        if (p.kind === "path") {
          return (
            <path
              key={idx}
              d={p.d}
              fill={p.fill ?? "none"}
              stroke={p.stroke}
              strokeWidth={p.strokeWidth}
              strokeLinecap="round"
              strokeLinejoin="round"
              strokeDasharray={p.strokeDasharray}
              strokeOpacity={p.strokeOpacity}
            />
          );
        }
        if (p.kind === "line") {
          return (
            <line
              key={idx}
              x1={Number(p.x1.toFixed(2))}
              y1={Number(p.y1.toFixed(2))}
              x2={Number(p.x2.toFixed(2))}
              y2={Number(p.y2.toFixed(2))}
              stroke={p.stroke}
              strokeWidth={p.strokeWidth}
              strokeLinecap="round"
              strokeDasharray={p.strokeDasharray}
              strokeOpacity={p.strokeOpacity}
            />
          );
        }
        if (p.kind === "polyline") {
          return (
            <polyline
              key={idx}
              points={p.points.map(([x, y]) => `${Number(x.toFixed(2))},${Number(y.toFixed(2))}`).join(" ")}
              fill="none"
              stroke={p.stroke}
              strokeWidth={p.strokeWidth}
              strokeLinecap="round"
              strokeLinejoin="round"
              strokeOpacity={p.strokeOpacity}
            />
          );
        }
        if (p.kind === "dot") {
          return (
            <circle
              key={idx}
              cx={Number(p.cx.toFixed(2))}
              cy={Number(p.cy.toFixed(2))}
              r={Number(p.r.toFixed(2))}
              fill={p.fill}
              stroke={ILLUSTRATION_PALETTE.haloStroke}
              strokeWidth={0.8}
            />
          );
        }
        return (
          <text
            key={idx}
            x={Number(p.x.toFixed(2))}
            y={Number(p.y.toFixed(2))}
            fontFamily={ILLUSTRATION_PALETTE.fontFamily}
            fontSize={p.fontSize}
            fontWeight={p.fontWeight}
            fontStyle={p.fontStyle}
            fill={p.fill}
            textAnchor="middle"
            dominantBaseline="central"
            paintOrder="stroke"
            stroke={ILLUSTRATION_PALETTE.haloStroke}
            strokeWidth={2.5}
            strokeLinejoin="round"
          >
            {p.text}
            {p.subscript ? (
              <tspan fontSize={Number((p.fontSize * 0.72).toFixed(2))} dy={1.8}>
                {p.subscript}
              </tspan>
            ) : null}
          </text>
        );
      })}
    </svg>
  );
});
