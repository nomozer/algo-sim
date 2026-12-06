import type { KeyboardEvent } from "react";
import type { VerifiedAlternativePlan } from "../simulations/domains/geometry/construction-plan-bundle";

export interface ConstructionPlanSwitcherProps {
  plans: VerifiedAlternativePlan[];
  activePlanIndex: number;
  onSelectPlan: (index: number) => void;
  compact?: boolean;
}

export function ConstructionPlanSwitcher({
  plans,
  activePlanIndex,
  onSelectPlan,
  compact = false,
}: ConstructionPlanSwitcherProps) {
  if (!plans || plans.length < 2) {
    return null;
  }

  const total = plans.length;
  const safeIdx = Math.max(0, Math.min(total - 1, activePlanIndex));
  const activePlan = plans[safeIdx];
  const diag = activePlan?.scene3d?.diagnostics;
  const diagMethod = diag && !Array.isArray(diag) ? diag.method_label : undefined;
  const methodLabel = (activePlan?.method_label ?? diagMethod)?.trim();
  const baseTitle = activePlan?.label || `Cách ${activePlan?.rank ?? safeIdx + 1}`;
  const tooltip = methodLabel ? `${baseTitle}: ${methodLabel}` : baseTitle;

  const selectWrapped = (next: number) => {
    onSelectPlan(((next % total) + total) % total);
  };

  const handleKeyDown = (e: KeyboardEvent<HTMLElement>) => {
    let nextIdx: number | null = null;
    if (e.key === "ArrowRight") nextIdx = (safeIdx + 1) % total;
    else if (e.key === "ArrowLeft") nextIdx = (safeIdx - 1 + total) % total;
    else if (e.key === "Home") nextIdx = 0;
    else if (e.key === "End") nextIdx = total - 1;
    if (nextIdx === null) return;
    e.preventDefault();
    onSelectPlan(nextIdx);
  };

  return (
    <div
      data-testid="construction-plan-switcher"
      data-compact={compact ? "true" : "false"}
      className="dock-plan-nav"
      role="group"
      aria-label="Chọn cách dựng hình"
      title={tooltip}
      tabIndex={0}
      onKeyDown={handleKeyDown}
    >
      <button
        type="button"
        data-testid="plan-switcher-prev"
        className="dock-plan-nav-btn"
        aria-label="Cách dựng trước"
        onClick={() => selectWrapped(safeIdx - 1)}
      >
        ‹
      </button>
      <span
        data-testid="plan-switcher-indicator"
        className="dock-plan-nav-label"
        aria-live="polite"
      >
        {`Cách ${safeIdx + 1}/${total}`}
      </span>
      <button
        type="button"
        data-testid="plan-switcher-next"
        className="dock-plan-nav-btn"
        aria-label="Cách dựng sau"
        onClick={() => selectWrapped(safeIdx + 1)}
      >
        ›
      </button>
    </div>
  );
}
