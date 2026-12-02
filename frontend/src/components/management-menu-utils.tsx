import type { KeyboardEvent as ReactKeyboardEvent, RefObject } from "react";

export type ScopedMenuShortcutKey = "p" | "r" | "s" | "i" | "delete";

export type ScopedMenuShortcutMap = Partial<Record<ScopedMenuShortcutKey, (() => void) | undefined>>;

function hasBlockingModalOpen(menuEl: HTMLElement | null): boolean {
  if (typeof document === "undefined") return false;
  const dialogs = document.querySelectorAll<HTMLElement>('[role="dialog"][aria-modal="true"]');
  for (const dialog of dialogs) {
    if (!menuEl || !dialog.contains(menuEl)) {
      return true;
    }
  }
  return false;
}

export function handleManagementMenuKeyDown(
  e: ReactKeyboardEvent<HTMLElement>,
  options: {
    menuRef: RefObject<HTMLElement | null>;
    onClose: () => void;
    restoreFocusEl?: HTMLElement | null;
    shortcuts?: ScopedMenuShortcutMap;
  },
): void {
  const { menuRef, onClose, restoreFocusEl, shortcuts } = options;

  // Never intercept Vietnamese IME composition or OS/browser shortcut chords
  if (e.nativeEvent?.isComposing || e.keyCode === 229) return;
  if (e.metaKey || e.ctrlKey || e.altKey) return;

  const target = e.target as HTMLElement | null;
  if (
    target &&
    (target instanceof HTMLInputElement ||
      target instanceof HTMLTextAreaElement ||
      target instanceof HTMLSelectElement ||
      target.isContentEditable)
  ) {
    return;
  }

  if (e.key === "Escape") {
    e.preventDefault();
    e.stopPropagation();
    onClose();
    if (typeof requestAnimationFrame === "function") {
      requestAnimationFrame(() => restoreFocusEl?.focus());
    } else {
      restoreFocusEl?.focus();
    }
    return;
  }

  const menuEl = menuRef.current;
  if (!menuEl) return;

  const items = Array.from(
    menuEl.querySelectorAll<HTMLButtonElement>('[role="menuitem"]:not(:disabled)'),
  );
  if (items.length === 0) return;

  const activeEl = typeof document !== "undefined" ? document.activeElement : null;
  const focusInsideMenu = Boolean(activeEl && menuEl.contains(activeEl));

  if (e.key === "ArrowDown") {
    e.preventDefault();
    const curIdx = items.indexOf(activeEl as HTMLButtonElement);
    items[(curIdx + 1) % items.length]?.focus();
    return;
  }
  if (e.key === "ArrowUp") {
    e.preventDefault();
    const curIdx = items.indexOf(activeEl as HTMLButtonElement);
    items[(curIdx - 1 + items.length) % items.length]?.focus();
    return;
  }
  if (e.key === "Home") {
    e.preventDefault();
    items[0]?.focus();
    return;
  }
  if (e.key === "End") {
    e.preventDefault();
    items[items.length - 1]?.focus();
    return;
  }
  if (e.key === "Tab") {
    onClose();
    return;
  }

  // Strictly menu-scoped single-key shortcuts (P/R/S/I/Delete only while menu owns focus, no repeat, no blocking modal)
  if (!focusInsideMenu || e.repeat || hasBlockingModalOpen(menuEl)) return;
  if (e.key === "Delete") {
    if (e.shiftKey) return;
    const handler = shortcuts?.delete;
    if (handler) {
      e.preventDefault();
      e.stopPropagation();
      handler();
    }
    return;
  }
  const lower = e.key.length === 1 ? e.key.toLowerCase() : "";
  if (lower === "p" || lower === "r" || lower === "s" || lower === "i") {
    const handler = shortcuts?.[lower];
    if (handler) {
      e.preventDefault();
      e.stopPropagation();
      handler();
    }
  }
}

export function IconPinAction({ pinned = false }: { pinned?: boolean }) {
  return (
    <svg
      viewBox="0 0 16 16"
      fill={pinned ? "currentColor" : "none"}
      fillOpacity={pinned ? 0.16 : 0}
      stroke="currentColor"
      strokeWidth="1.5"
      strokeLinecap="round"
      strokeLinejoin="round"
      aria-hidden="true"
    >
      <path d="M9.5 2.5l4 4-1.5 1.5-2.5-.5-2.5 2.5.5 2.5-1.5 1.5-3-3-3 3M6.5 9.5l-3-3 1.5-1.5 2.5.5 2.5-2.5-.5-2.5z" />
    </svg>
  );
}

export function IconRenameAction() {
  return (
    <svg
      viewBox="0 0 16 16"
      fill="none"
      stroke="currentColor"
      strokeWidth="1.5"
      strokeLinecap="round"
      strokeLinejoin="round"
      aria-hidden="true"
    >
      <path d="M11.2 2.5l2.3 2.3-8.3 8.3-3 .7.7-3 8.3-8.3z" />
    </svg>
  );
}

export function IconBookmarkAction({
  saved = false,
  solid = false,
}: {
  saved?: boolean;
  solid?: boolean;
}) {
  return (
    <svg
      viewBox="0 0 16 16"
      fill={saved || solid ? "currentColor" : "none"}
      fillOpacity={solid ? 1 : saved ? 0.18 : 0}
      stroke="currentColor"
      strokeWidth="1.5"
      strokeLinecap="round"
      strokeLinejoin="round"
      aria-hidden="true"
    >
      <path d="M4 2.5h8a1 1 0 0 1 1 1v10.2l-5-3.1-5 3.1V3.5a1 1 0 0 1 1-1z" />
    </svg>
  );
}

export function IconTrashAction() {
  return (
    <svg
      viewBox="0 0 16 16"
      fill="none"
      stroke="currentColor"
      strokeWidth="1.5"
      strokeLinecap="round"
      strokeLinejoin="round"
      aria-hidden="true"
    >
      <path d="M3 4.2h10M6.2 4.2V2.8h3.6v1.4M4.3 4.2l.6 9a1.2 1.2 0 0 0 1.2 1.1h3.8a1.2 1.2 0 0 0 1.2-1.1l.6-9" />
    </svg>
  );
}
