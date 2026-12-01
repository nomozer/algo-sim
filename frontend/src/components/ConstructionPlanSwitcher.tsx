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

  return (
    <div
      data-testid="construction-plan-switcher"
      role="group"
      aria-label="Chọn cách dựng hình"
      style={{
        display: "inline-flex",
        alignItems: "center",
        flexWrap: "wrap",
        gap: compact ? "6px" : "8px",
      }}
    >
      <span
        style={{ fontSize: "12px", fontWeight: 600, opacity: 0.85 }}
      >
        Cách dựng:
      </span>
      {plans.map((plan, idx) => {
        const active = idx === activePlanIndex;
        const stepsCount =
          plan.scene3d.formation?.steps?.length
          ?? plan.presentation_step_graph?.steps.length
          ?? plan.step_count
          ?? plan.scene3d.events.length;
        const auxCount = plan.auxiliary_count ?? plan.scene3d.objects.filter((o) => o.display_group?.includes("auxiliary")).length;
        const diag = plan.scene3d.diagnostics;
        const diagMethod = diag && !Array.isArray(diag) ? diag.method_label : undefined;
        const methodLabel = (plan.method_label ?? diagMethod)?.trim();
        const baseTitle = plan.label || `Cách ${plan.rank}`;
        return (
          <button
            key={plan.proof_graph_id || `plan-${plan.rank}-${idx}`}
            type="button"
            data-testid={`plan-option-${idx}`}
            aria-pressed={active}
            title={methodLabel ? `${baseTitle}: ${methodLabel}` : baseTitle}
            className={`geo3d-menu-nut${active ? " is-active" : ""}`}
            onClick={() => onSelectPlan(idx)}
            onKeyDown={(e) => {
              let nextIdx: number | null = null;
              if (e.key === "ArrowRight") nextIdx = (idx + 1) % plans.length;
              else if (e.key === "ArrowLeft") nextIdx = (idx - 1 + plans.length) % plans.length;
              else if (e.key === "Home") nextIdx = 0;
              else if (e.key === "End") nextIdx = plans.length - 1;
              if (nextIdx === null) return;
              e.preventDefault();
              onSelectPlan(nextIdx);
              const nextBtn = e.currentTarget.parentElement?.querySelector<HTMLButtonElement>(
                `[data-testid="plan-option-${nextIdx}"]`,
              );
              nextBtn?.focus();
            }}
            style={{
              padding: compact ? "3px 8px" : "4px 10px",
              fontSize: "12px",
              borderRadius: "999px",
              border: active ? "1px solid currentColor" : "1px solid rgba(148,163,184,0.45)",
              fontWeight: active ? 700 : 500,
              cursor: "pointer",
              maxWidth: "100%",
              whiteSpace: compact ? "normal" : "nowrap",
              textAlign: "left",
              lineHeight: 1.3,
            }}
          >
            {`${baseTitle}${methodLabel ? ` (${methodLabel})` : ""} · ${stepsCount} bước · ${auxCount} phụ`}
          </button>
        );
      })}
    </div>
  );
}
