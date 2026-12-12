import { useEffect, useRef, type RefObject } from "react";

const FOCUSABLE_SELECTOR = [
  "a[href]",
  "button:not([disabled])",
  'input:not([disabled]):not([type="hidden"])',
  "select:not([disabled])",
  "textarea:not([disabled])",
  '[tabindex]:not([tabindex="-1"])',
].join(", ");

function isFocusableVisible(el: HTMLElement): boolean {
  let cur: HTMLElement | null = el;
  const hasComputedStyle = typeof window !== "undefined" && typeof window.getComputedStyle === "function";
  while (cur && cur !== document.documentElement) {
    if (cur.hidden || cur.getAttribute("aria-hidden") === "true") return false;
    if (hasComputedStyle) {
      const style = window.getComputedStyle(cur);
      if (style.display === "none" || style.visibility === "hidden") return false;
    }
    cur = cur.parentElement;
  }
  return true;
}

export function getFocusableElements(container: HTMLElement | null): HTMLElement[] {
  if (!container) return [];
  return Array.from(container.querySelectorAll<HTMLElement>(FOCUSABLE_SELECTOR)).filter(
    isFocusableVisible,
  );
}

export interface UseDialogFocusTrapOptions {
  readonly open: boolean;
  readonly containerRef: RefObject<HTMLElement | null>;
  readonly onClose?: () => void;
  readonly initialFocusRef?: RefObject<HTMLElement | null>;
  readonly restoreFocusRef?: RefObject<HTMLElement | null>;
  readonly autoFocus?: boolean;
  readonly restoreFocus?: boolean;
  readonly closeOnEscape?: boolean;
  readonly stopEscapePropagation?: boolean;
}

/**
 * Shared WCAG 2.2 AA dialog / modal drawer focus trap hook:
 * - Captures trigger element before opening and restores focus when closing.
 * - Moves initial focus inside the dialog cleanly on open.
 * - Traps Tab / Shift+Tab within visible focusable descendants.
 * - Optionally closes on Escape with stopPropagation so nested modals don't cascade.
 */
export function useDialogFocusTrap(options: UseDialogFocusTrapOptions): void {
  const {
    open,
    containerRef,
    onClose,
    initialFocusRef,
    restoreFocusRef,
    autoFocus = true,
    restoreFocus = true,
    closeOnEscape = true,
    stopEscapePropagation = true,
  } = options;

  const wasOpenRef = useRef(false);
  const previousFocusRef = useRef<HTMLElement | null>(null);
  const onCloseRef = useRef(onClose);
  const initialFocusRefHolder = useRef(initialFocusRef);
  const restoreFocusRefHolder = useRef(restoreFocusRef);
  onCloseRef.current = onClose;
  initialFocusRefHolder.current = initialFocusRef;
  restoreFocusRefHolder.current = restoreFocusRef;

  useEffect(() => {
    if (typeof document === "undefined") return;

    if (open && !wasOpenRef.current) {
      wasOpenRef.current = true;
      const active = document.activeElement;
      previousFocusRef.current = active instanceof HTMLElement ? active : null;

      if (autoFocus) {
        const focusTarget = () => {
          const container = containerRef.current;
          if (!container) return;
          if (container.contains(document.activeElement) && document.activeElement !== container) {
            return;
          }
          const explicit = initialFocusRefHolder.current?.current;
          if (explicit && isFocusableVisible(explicit)) {
            explicit.focus();
            return;
          }
          const focusables = getFocusableElements(container);
          if (focusables.length > 0) {
            focusables[0]!.focus();
            return;
          }
          if (!container.hasAttribute("tabindex")) {
            container.setAttribute("tabindex", "-1");
          }
          container.focus();
        };

        focusTarget();
        if (typeof window !== "undefined" && typeof window.requestAnimationFrame === "function") {
          const rafId = window.requestAnimationFrame(() => focusTarget());
          return () => window.cancelAnimationFrame(rafId);
        }
      }
      return undefined;
    }

    if (!open && wasOpenRef.current) {
      wasOpenRef.current = false;
      const explicitRestore = restoreFocusRefHolder.current?.current ?? null;
      const prev = explicitRestore ?? previousFocusRef.current;
      previousFocusRef.current = null;
      if (restoreFocus && prev && prev.isConnected) {
        prev.focus();
        if (typeof window !== "undefined" && typeof window.requestAnimationFrame === "function") {
          window.requestAnimationFrame(() => {
            if (prev.isConnected) prev.focus();
          });
        }
      }
    }
    return undefined;
  }, [open, autoFocus, restoreFocus, containerRef]);

  useEffect(() => {
    if (!open || typeof window === "undefined") return;

    const handleKeyDown = (e: KeyboardEvent) => {
      if (e.key === "Escape") {
        if (!closeOnEscape || !onCloseRef.current) return;
        e.preventDefault();
        if (stopEscapePropagation) {
          e.stopPropagation();
        }
        onCloseRef.current();
        return;
      }

      if (e.key !== "Tab") return;
      const container = containerRef.current;
      if (!container) return;
      const focusables = getFocusableElements(container);
      if (focusables.length === 0) {
        e.preventDefault();
        if (!container.hasAttribute("tabindex")) {
          container.setAttribute("tabindex", "-1");
        }
        container.focus();
        return;
      }

      const first = focusables[0]!;
      const last = focusables[focusables.length - 1]!;
      const active = document.activeElement as HTMLElement | null;
      const inside = Boolean(active && container.contains(active));

      if (e.shiftKey) {
        if (!inside || active === first) {
          e.preventDefault();
          last.focus();
        }
      } else if (!inside || active === last) {
        e.preventDefault();
        first.focus();
      }
    };

    window.addEventListener("keydown", handleKeyDown, true);
    return () => window.removeEventListener("keydown", handleKeyDown, true);
  }, [open, closeOnEscape, stopEscapePropagation, containerRef]);
}
