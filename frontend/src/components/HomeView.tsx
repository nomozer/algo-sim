import { useEffect, useRef, useState } from "react";
import {
  classifyCameraDevice,
  readBrowserCameraDeviceSignals,
  type CameraDeviceSignals,
} from "./PhotoCameraView";
import { ProblemInput } from "./ProblemInput";

/**
 * Quyết định neo Composer xuống đáy viewport trên Mobile & iPad (Claude-style Mobile Web),
 * giữ nguyên bố cục căn giữa cho Desktop và Laptop (kể cả laptop màn hình cảm ứng).
 */
export function shouldDockComposerAtBottom(
  viewport: { width: number; height: number },
  sig: CameraDeviceSignals,
): boolean {
  const kind = classifyCameraDevice(sig);
  if (kind === "phone" || kind === "tablet") return true;
  const { width: w, height: h } = viewport;
  if (w > 0 && w <= 767) return true;
  if (w > 0 && w <= 1024 && h > w) return true;
  if (kind === "desktop" && sig.userAgentDataMobile === false) {
    return false;
  }
  const hasTouchOrCoarse = (sig.maxTouchPoints ?? 0) > 0 || Boolean(sig.anyCoarsePointer);
  if (w > 0 && w <= 1024 && hasTouchOrCoarse) {
    return true;
  }
  return false;
}

function readViewportSize(): { width: number; height: number } {
  if (typeof window === "undefined") return { width: 0, height: 0 };
  const vv = window.visualViewport;
  return {
    width: Math.round(vv?.width ?? window.innerWidth),
    height: Math.round(vv?.height ?? window.innerHeight),
  };
}

export function HomeView() {
  const mainRef = useRef<HTMLDivElement>(null);
  const [dockBottom, setDockBottom] = useState<boolean>(() => {
    if (typeof window === "undefined") return false;
    return shouldDockComposerAtBottom(readViewportSize(), readBrowserCameraDeviceSignals());
  });
  const [keyboardOpen, setKeyboardOpen] = useState(false);

  useEffect(() => {
    if (typeof window === "undefined") return;
    let rafId = 0;

    const syncViewportMetrics = () => {
      rafId = 0;
      const vv = window.visualViewport;
      const vvWidth = Math.round(vv?.width ?? window.innerWidth);
      const vvHeight = Math.round(vv?.height ?? window.innerHeight);
      const vvOffsetTop = Math.round(vv?.offsetTop ?? 0);
      const kbInset = Math.max(0, Math.round(window.innerHeight - (vvHeight + vvOffsetTop)));
      const nextDock = shouldDockComposerAtBottom(
        { width: vvWidth, height: vvHeight },
        readBrowserCameraDeviceSignals(),
      );
      setDockBottom(nextDock);
      setKeyboardOpen(nextDock && kbInset > 100);

      const el = mainRef.current;
      if (!el) return;
      if (!nextDock) {
        el.style.removeProperty("--axo-home-avail-h");
        el.style.removeProperty("--axo-kb-inset");
        return;
      }
      const rect = el.getBoundingClientRect();
      const visibleTop = rect ? Math.max(0, Math.min(88, Math.round(rect.top))) : 0;
      const availH = Math.max(220, vvHeight - visibleTop);
      el.style.setProperty("--axo-home-avail-h", `${availH}px`);
      el.style.setProperty("--axo-kb-inset", `${kbInset}px`);
    };

    const scheduleSync = () => {
      if (rafId) window.cancelAnimationFrame(rafId);
      rafId = window.requestAnimationFrame(syncViewportMetrics);
    };

    syncViewportMetrics();
    window.addEventListener("resize", scheduleSync);
    window.addEventListener("orientationchange", scheduleSync);
    const vv = window.visualViewport;
    vv?.addEventListener("resize", scheduleSync);
    vv?.addEventListener("scroll", scheduleSync);

    return () => {
      if (rafId) window.cancelAnimationFrame(rafId);
      window.removeEventListener("resize", scheduleSync);
      window.removeEventListener("orientationchange", scheduleSync);
      vv?.removeEventListener("resize", scheduleSync);
      vv?.removeEventListener("scroll", scheduleSync);
    };
  }, []);

  const dockMode = dockBottom ? "bottom" : "center";

  return (
    <div
      ref={mainRef}
      className="home-container is-minimal-home"
      id="view-home"
      aria-label="Màn hình nhập đề toán"
      data-composer-dock={dockMode}
      data-keyboard-open={keyboardOpen ? "true" : "false"}
    >
      <div className="home-hero">
        <div className="home-hero-heading-slot">
          <h1 className="hero-title home-hero-title">Em muốn dựng hình nào?</h1>
        </div>

        <div className="home-composer" aria-label="Khung nhập đề toán">
          <ProblemInput dockMode={dockMode} />
        </div>
      </div>
    </div>
  );
}
