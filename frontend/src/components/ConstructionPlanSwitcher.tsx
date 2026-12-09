import { useEffect, useId, useLayoutEffect, useMemo, useRef, useState } from "react";
import { IconCheck } from "./icons";
import {
  hasInternalLeakToken,
  type VerifiedAlternativePlan,
} from "../simulations/domains/geometry/construction-plan-bundle";

export interface ConstructionPlanSwitcherProps {
  plans: VerifiedAlternativePlan[];
  activePlanIndex: number;
  onSelectPlan: (index: number) => void;
  compact?: boolean;
  locked?: boolean;
}

const useIsomorphicLayoutEffect = typeof window !== "undefined" ? useLayoutEffect : useEffect;

const RAW_INTERNAL_METHOD_RE = /^(?:pg_|plan_|op\.|method_|n_step_|n_goal_)[A-Za-z0-9_.-]*$/i;
const SNAKE_ID_RE = /^[a-z0-9]+_[a-z0-9_]+$/;
const CLEAN_TAB_LABEL_RE = /^Cách\s+\d+$/i;

export function resolveTabLabel(plan: VerifiedAlternativePlan, idx: number): string {
  const raw = typeof plan.label === "string" ? plan.label.trim() : "";
  if (raw && CLEAN_TAB_LABEL_RE.test(raw) && !hasInternalLeakToken(raw)) {
    return raw;
  }
  return `Cách ${idx + 1}`;
}

export function resolveValidMethodLabel(
  plan: VerifiedAlternativePlan | null | undefined,
): string | null {
  if (!plan) return null;
  const diag = plan.scene3d?.diagnostics;
  const diagMethod = diag && !Array.isArray(diag) ? diag.method_label : undefined;
  const raw = typeof plan.method_label === "string" ? plan.method_label : diagMethod;
  if (typeof raw !== "string") return null;
  const trimmed = raw.trim();
  if (!trimmed) return null;
  if (hasInternalLeakToken(trimmed)) return null;
  if (RAW_INTERNAL_METHOD_RE.test(trimmed) || SNAKE_ID_RE.test(trimmed)) return null;
  return trimmed;
}

export function computeAdaptiveVisibleIndices(
  tabWidths: readonly number[],
  rowWidth: number,
  activeIndex: number,
  gapPx = 11,
  triggerReserve = 36,
): { visibleIndices: number[]; hasOverflow: boolean } {
  const count = tabWidths.length;
  if (count < 2) {
    return { visibleIndices: [], hasOverflow: false };
  }
  const safeActive = Math.max(0, Math.min(count - 1, activeIndex));
  if (!Number.isFinite(rowWidth) || rowWidth <= 0) {
    return {
      visibleIndices: tabWidths.map((_, i) => i),
      hasOverflow: false,
    };
  }
  const widths = tabWidths.map((w) => (Number.isFinite(w) && w > 0 ? Math.ceil(w) : 44));
  const totalInline = widths.reduce((sum, w) => sum + w, 0) + gapPx * (count - 1);
  if (totalInline <= rowWidth) {
    return {
      visibleIndices: widths.map((_, i) => i),
      hasOverflow: false,
    };
  }

  const avail = Math.max(72, rowWidth - triggerReserve);
  const visibleIndices: number[] = [];
  let used = 0;
  for (let i = 0; i < count; i++) {
    const need = widths[i]! + (visibleIndices.length > 0 ? gapPx : 0);
    if (used + need <= avail || visibleIndices.length === 0) {
      visibleIndices.push(i);
      used += need;
    } else {
      break;
    }
  }

  // Keep active method directly visible inline without ellipsis or hidden-count badges.
  if (!visibleIndices.includes(safeActive)) {
    const activeW = widths[safeActive]!;
    while (visibleIndices.length > 0) {
      const nextNeed = activeW + (visibleIndices.length > 0 ? gapPx : 0);
      if (used + nextNeed <= avail) break;
      const dropped = visibleIndices.pop()!;
      used -= widths[dropped]! + (visibleIndices.length > 0 ? gapPx : 0);
    }
    visibleIndices.push(safeActive);
  }

  return { visibleIndices, hasOverflow: true };
}

export function ConstructionPlanSwitcher({
  plans,
  activePlanIndex,
  onSelectPlan,
  compact = false,
  locked = false,
}: ConstructionPlanSwitcherProps) {
  const safePlans = plans ?? [];
  const total = safePlans.length;
  const safeActiveIdx = total > 0 ? Math.max(0, Math.min(total - 1, activePlanIndex)) : 0;
  const activePlan = total > 0 ? safePlans[safeActiveIdx] : null;
  const activeMethodLabel = resolveValidMethodLabel(activePlan);

  const tabsRowRef = useRef<HTMLDivElement>(null);
  const tablistRef = useRef<HTMLDivElement>(null);
  const probeRef = useRef<HTMLSpanElement>(null);
  const overflowWrapRef = useRef<HTMLDivElement>(null);
  const overflowBtnRef = useRef<HTMLButtonElement>(null);
  const menuRef = useRef<HTMLDivElement>(null);
  const menuId = useId();

  const [menuOpen, setMenuOpen] = useState(false);
  const [openUpward, setOpenUpward] = useState(false);
  const [menuRightOffset, setMenuRightOffset] = useState<number | null>(null);
  const [layout, setLayout] = useState<{ visibleIndices: number[]; hasOverflow: boolean }>(() => ({
    visibleIndices: safePlans.map((_, idx) => idx),
    hasOverflow: false,
  }));

  const tabMeta = useMemo(
    () =>
      safePlans.map((plan, idx) => ({
        key: plan.proof_graph_id || `plan-${plan.rank}-${idx}`,
        tabLabel: resolveTabLabel(plan, idx),
        methodLabel: resolveValidMethodLabel(plan),
      })),
    [safePlans],
  );

  const metaSignature = useMemo(
    () => `${tabMeta.map((m) => m.tabLabel).join("|")}::${safeActiveIdx}`,
    [tabMeta, safeActiveIdx],
  );

  const recomputeLayout = () => {
    const rowEl = tabsRowRef.current;
    if (!rowEl || tabMeta.length < 2) {
      setLayout({ visibleIndices: tabMeta.map((_, idx) => idx), hasOverflow: false });
      return;
    }
    const rowWidth = rowEl.clientWidth;
    if (rowWidth <= 0) {
      setLayout({ visibleIndices: tabMeta.map((_, idx) => idx), hasOverflow: false });
      return;
    }
    const probeEl = probeRef.current;
    const widths = tabMeta.map((m) => {
      if (probeEl) {
        probeEl.textContent = m.tabLabel;
        const measured = Math.ceil(probeEl.getBoundingClientRect().width);
        if (measured > 0) return measured;
      }
      return Math.ceil(m.tabLabel.length * 7.6 + 4);
    });
    const next = computeAdaptiveVisibleIndices(widths, rowWidth, safeActiveIdx);
    setLayout((prev) =>
      prev.hasOverflow === next.hasOverflow &&
      prev.visibleIndices.length === next.visibleIndices.length &&
      prev.visibleIndices.every((v, i) => v === next.visibleIndices[i])
        ? prev
        : next,
    );
  };

  useIsomorphicLayoutEffect(() => {
    recomputeLayout();
  }, [metaSignature]);

  useEffect(() => {
    const rowEl = tabsRowRef.current;
    if (!rowEl || typeof ResizeObserver === "undefined") return undefined;
    const ro = new ResizeObserver(() => recomputeLayout());
    ro.observe(rowEl);
    return () => ro.disconnect();
  }, [metaSignature]);

  useEffect(() => {
    if (locked || !layout.hasOverflow) {
      setMenuOpen(false);
    }
  }, [locked, layout.hasOverflow]);

  useIsomorphicLayoutEffect(() => {
    if (!menuOpen) {
      setOpenUpward(false);
      setMenuRightOffset(null);
      return;
    }
    const menuEl = menuRef.current;
    const btnEl = overflowBtnRef.current;
    if (!menuEl || !btnEl || typeof window === "undefined") return;

    const menuRect = menuEl.getBoundingClientRect();
    const btnRect = btnEl.getBoundingClientRect();
    const shouldFlipUp =
      menuRect.bottom > window.innerHeight - 8 && btnRect.top > menuRect.height + 12;
    setOpenUpward(shouldFlipUp);

    const overflowLeft = menuRect.left < 8 ? Math.max(-240, Math.round(menuRect.left - 8)) : null;
    setMenuRightOffset(overflowLeft);

    const activeItem =
      menuEl.querySelector<HTMLButtonElement>('[aria-checked="true"]') ??
      menuEl.querySelector<HTMLButtonElement>('[role="menuitemradio"]');
    activeItem?.focus({ preventScroll: true });
  }, [menuOpen]);

  useEffect(() => {
    if (!menuOpen || typeof document === "undefined") return undefined;
    const onDocPointerDown = (e: Event) => {
      const target = e.target as Node | null;
      if (target && overflowWrapRef.current?.contains(target)) return;
      setMenuOpen(false);
    };
    document.addEventListener("pointerdown", onDocPointerDown);
    return () => document.removeEventListener("pointerdown", onDocPointerDown);
  }, [menuOpen]);

  if (total === 0) {
    return null;
  }

  if (total === 1) {
    if (!activeMethodLabel) {
      return null;
    }
    return (
      <div
        className="construction-method-selector is-single-plan"
        data-testid="construction-plan-switcher"
        data-compact={compact ? "true" : "false"}
      >
        <p
          className="method-name-line"
          data-testid="active-method-name"
          title={activeMethodLabel}
        >
          {activeMethodLabel}
        </p>
      </div>
    );
  }

  const closeMenu = (restoreFocus = false) => {
    setMenuOpen(false);
    if (restoreFocus) {
      overflowBtnRef.current?.focus({ preventScroll: true });
    }
  };

  const handleSelectPlan = (idx: number, source: "tab" | "keyboard" | "menu") => {
    if (locked || idx < 0 || idx >= total) return;
    if (source === "menu") {
      setMenuOpen(false);
    } else if (menuOpen) {
      setMenuOpen(false);
    }
    if (idx !== safeActiveIdx) {
      onSelectPlan(idx);
    }
    if (source === "keyboard" && typeof window !== "undefined") {
      window.requestAnimationFrame(() => {
        tablistRef.current
          ?.querySelector<HTMLButtonElement>('[role="tab"][aria-selected="true"]')
          ?.focus({ preventScroll: true });
      });
    } else if (source === "menu" && typeof window !== "undefined") {
      window.requestAnimationFrame(() => {
        const trigger = overflowBtnRef.current;
        if (trigger) {
          trigger.focus({ preventScroll: true });
        } else {
          tablistRef.current
            ?.querySelector<HTMLButtonElement>('[role="tab"][aria-selected="true"]')
            ?.focus({ preventScroll: true });
        }
      });
    }
  };

  const visibleIndices =
    layout.visibleIndices.length > 0 ? layout.visibleIndices : tabMeta.map((_, idx) => idx);

  return (
    <div
      className="construction-method-selector"
      data-testid="construction-plan-switcher"
      data-compact={compact ? "true" : "false"}
    >
      <div className="method-tabs-row" ref={tabsRowRef}>
        <span className="method-tab-measure-probe" ref={probeRef} aria-hidden="true" />
        <div
          className="method-tablist"
          ref={tablistRef}
          role="tablist"
          aria-label="Chọn cách dựng hình"
        >
          {visibleIndices.map((planIdx) => {
            const meta = tabMeta[planIdx]!;
            const active = planIdx === safeActiveIdx;
            const titleText = meta.methodLabel
              ? `${meta.tabLabel}: ${meta.methodLabel}`
              : meta.tabLabel;
            return (
              <button
                key={meta.key}
                type="button"
                role="tab"
                data-testid={`plan-option-${planIdx}`}
                data-label={meta.tabLabel}
                aria-selected={active}
                tabIndex={active ? 0 : -1}
                disabled={locked}
                aria-disabled={locked || undefined}
                title={titleText}
                className={`method-tab${active ? " is-active" : ""}`}
                onClick={() => handleSelectPlan(planIdx, "tab")}
                onKeyDown={(e) => {
                  if (locked) return;
                  let nextIdx: number | null = null;
                  if (e.key === "ArrowRight") nextIdx = (planIdx + 1) % total;
                  else if (e.key === "ArrowLeft") nextIdx = (planIdx - 1 + total) % total;
                  else if (e.key === "Home") nextIdx = 0;
                  else if (e.key === "End") nextIdx = total - 1;
                  if (nextIdx === null) return;
                  e.preventDefault();
                  handleSelectPlan(nextIdx, "keyboard");
                }}
              >
                {meta.tabLabel}
              </button>
            );
          })}
        </div>

        {layout.hasOverflow && (
          <div className="method-overflow-wrap" ref={overflowWrapRef}>
            <button
              ref={overflowBtnRef}
              type="button"
              className="method-overflow-btn"
              data-testid="plan-overflow-trigger"
              aria-label="Xem tất cả cách dựng hình"
              aria-haspopup="menu"
              aria-expanded={menuOpen}
              aria-controls={menuOpen ? menuId : undefined}
              disabled={locked}
              aria-disabled={locked || undefined}
              onClick={() => {
                if (locked) return;
                setMenuOpen((prev) => !prev);
              }}
              onKeyDown={(e) => {
                if (locked) return;
                if (e.key === "ArrowDown" && !menuOpen) {
                  e.preventDefault();
                  setMenuOpen(true);
                } else if (e.key === "Escape" && menuOpen) {
                  e.preventDefault();
                  closeMenu(true);
                }
              }}
            >
              <svg
                width="14"
                height="14"
                viewBox="0 0 15 15"
                fill="none"
                aria-hidden="true"
              >
                <path
                  d="M3.5 5.75L7.5 9.75L11.5 5.75"
                  stroke="currentColor"
                  strokeWidth="1.6"
                  strokeLinecap="round"
                  strokeLinejoin="round"
                />
              </svg>
            </button>

            {menuOpen && !locked && (
              <div
                id={menuId}
                ref={menuRef}
                className={`method-overflow-menu${openUpward ? " open-upward" : ""}`}
                style={menuRightOffset !== null ? { right: `${menuRightOffset}px` } : undefined}
                role="menu"
                aria-label="Tất cả cách dựng hình"
                onKeyDown={(e) => {
                  const items = Array.from(
                    menuRef.current?.querySelectorAll<HTMLButtonElement>('[role="menuitemradio"]') ??
                      [],
                  );
                  if (items.length === 0) return;
                  const cur = items.indexOf(document.activeElement as HTMLButtonElement);
                  if (e.key === "Escape") {
                    e.preventDefault();
                    closeMenu(true);
                  } else if (e.key === "ArrowDown") {
                    e.preventDefault();
                    items[(cur + 1) % items.length]?.focus({ preventScroll: true });
                  } else if (e.key === "ArrowUp") {
                    e.preventDefault();
                    items[(cur - 1 + items.length) % items.length]?.focus({ preventScroll: true });
                  } else if (e.key === "Home") {
                    e.preventDefault();
                    items[0]?.focus({ preventScroll: true });
                  } else if (e.key === "End") {
                    e.preventDefault();
                    items[items.length - 1]?.focus({ preventScroll: true });
                  } else if (e.key === "Tab") {
                    setMenuOpen(false);
                  }
                }}
              >
                {tabMeta.map((meta, idx) => {
                  const selected = idx === safeActiveIdx;
                  return (
                    <button
                      key={meta.key}
                      type="button"
                      role="menuitemradio"
                      aria-checked={selected}
                      data-testid={`plan-menu-option-${idx}`}
                      className="method-overflow-item"
                      onClick={() => handleSelectPlan(idx, "menu")}
                    >
                      <span className="method-overflow-text">
                        <span>{meta.tabLabel}</span>
                        {meta.methodLabel && (
                          <span className="method-overflow-sub">{meta.methodLabel}</span>
                        )}
                      </span>
                      <span className="method-overflow-check" aria-hidden="true">
                        {selected ? <IconCheck size={14} strokeWidth={2.2} /> : null}
                      </span>
                    </button>
                  );
                })}
              </div>
            )}
          </div>
        )}
      </div>

      {activeMethodLabel && (
        <p
          className="method-name-line"
          data-testid="active-method-name"
          title={activeMethodLabel}
        >
          {activeMethodLabel}
        </p>
      )}
    </div>
  );
}
