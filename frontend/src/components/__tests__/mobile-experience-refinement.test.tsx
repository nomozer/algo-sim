import { readFileSync } from "node:fs";
import { describe, expect, it } from "vitest";
import { renderToString } from "react-dom/server";
import { HomeView, shouldDockComposerAtBottom } from "../HomeView";
import {
  computeCompactCameraSheetSize,
  detectTrackTorchSupport,
  resolveCameraSheetSnap,
} from "../PhotoCameraView";
import { computePlusPopoverPosition, ProblemInput } from "../ProblemInput";
import { resolveUploadMenuCapabilities } from "../ScreenCaptureDialog";
import { registerAllSimulations } from "../../simulations";

registerAllSimulations();

describe("Mobile Experience & Section Layout Refinement — Unit & Contract Verification", () => {
  it("1. shouldDockComposerAtBottom neos Composer xuong day tren mobile/iPad, giu desktop & laptop cam ung can giua", () => {
    const iphoneSig = {
      userAgent:
        "Mozilla/5.0 (iPhone; CPU iPhone OS 17_4 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.4 Mobile/15E148 Safari/604.1",
      platform: "iPhone",
      maxTouchPoints: 5,
      anyCoarsePointer: true,
    };
    const ipadDesktopUaSig = {
      userAgent:
        "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.4 Safari/605.1.15",
      platform: "MacIntel",
      maxTouchPoints: 5,
      anyCoarsePointer: true,
    };
    const windowsTouchLaptopSig = {
      userAgent:
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36",
      platform: "Win32",
      userAgentDataPlatform: "Windows",
      userAgentDataMobile: false,
      maxTouchPoints: 10,
      anyCoarsePointer: true,
    };
    const desktopSig = {
      userAgent:
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36",
      platform: "Win32",
      userAgentDataPlatform: "Windows",
      userAgentDataMobile: false,
      maxTouchPoints: 0,
      anyCoarsePointer: false,
    };

    expect(shouldDockComposerAtBottom({ width: 390, height: 844 }, iphoneSig)).toBe(true);
    expect(shouldDockComposerAtBottom({ width: 844, height: 390 }, iphoneSig)).toBe(true);
    expect(shouldDockComposerAtBottom({ width: 768, height: 1024 }, ipadDesktopUaSig)).toBe(true);
    expect(shouldDockComposerAtBottom({ width: 1024, height: 768 }, ipadDesktopUaSig)).toBe(true);
    expect(shouldDockComposerAtBottom({ width: 507, height: 1024 }, ipadDesktopUaSig)).toBe(true);

    // Desktop & wide non-phone laptops remain centered
    expect(shouldDockComposerAtBottom({ width: 1440, height: 900 }, desktopSig)).toBe(false);
    expect(shouldDockComposerAtBottom({ width: 1280, height: 720 }, windowsTouchLaptopSig)).toBe(false);
    expect(shouldDockComposerAtBottom({ width: 1024, height: 768 }, desktopSig)).toBe(false);
  });

  it("2. Adaptive Attachment Menu tach Chup anh / Chon anh / Chon tep tren Mobile & iPad, bao toan Desktop & xu ly Desktop-site mode", () => {
    const mobileDesktopSiteCaps = resolveUploadMenuCapabilities({
      deviceSignals: {
        userAgent:
          "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.4 Safari/605.1.15",
        platform: "MacIntel",
        maxTouchPoints: 0,
        anyCoarsePointer: true,
      },
      viewportWidth: 390,
      primaryCoarsePointer: true,
      hasDisplayMedia: false,
      hasUserMedia: true,
    });
    // Wait: MacIntel maxTouchPoints=0 desktop UA with strict primaryCoarsePointer & touch capability >=1:
    // Verify touch fallback requires maxTouchPoints > 0 so regular Mac desktop never switches accidentally
    expect(mobileDesktopSiteCaps.deviceKind).toBe("desktop");

    const touchMobileDesktopSiteCaps = resolveUploadMenuCapabilities({
      deviceSignals: {
        userAgent:
          "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36",
        platform: "Linux x86_64",
        maxTouchPoints: 5,
        anyCoarsePointer: true,
      },
      viewportWidth: 390,
      primaryCoarsePointer: true,
      hasDisplayMedia: false,
      hasUserMedia: true,
    });
    expect(touchMobileDesktopSiteCaps.deviceKind).toBe("phone");
    expect(touchMobileDesktopSiteCaps.separatePhotoAndFile).toBe(true);
    expect(touchMobileDesktopSiteCaps.showCamera).toBe(true);
    expect(touchMobileDesktopSiteCaps.showPhotoPicker).toBe(true);
    expect(touchMobileDesktopSiteCaps.showUploadFile).toBe(true);

    const mobileHtml = renderToString(
      <ProblemInput
        initialPlusMenuOpen
        deviceSignals={{
          userAgent:
            "Mozilla/5.0 (iPhone; CPU iPhone OS 17_4 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.4 Mobile/15E148 Safari/604.1",
          platform: "iPhone",
          maxTouchPoints: 5,
        }}
      />,
    );
    expect(mobileHtml).toContain('id="menu-item-camera"');
    expect(mobileHtml).toContain('id="menu-item-upload-photo"');
    expect(mobileHtml).toContain('id="menu-item-upload-file"');
    expect(mobileHtml).toContain('id="home-photo-input"');
    expect(mobileHtml).toContain('accept="image/png,image/jpeg,image/webp"');
    expect(mobileHtml).toContain('accept=".png,.jpg,.jpeg,.webp,.pdf,.docx"');
    expect(mobileHtml.indexOf('id="menu-item-camera"')).toBeLessThan(
      mobileHtml.indexOf('id="menu-item-upload-photo"'),
    );
    expect(mobileHtml.indexOf('id="menu-item-upload-photo"')).toBeLessThan(
      mobileHtml.indexOf('id="menu-item-upload-file"'),
    );

    const desktopHtml = renderToString(
      <ProblemInput
        initialPlusMenuOpen
        deviceSignals={{
          userAgent:
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36",
          platform: "Win32",
          maxTouchPoints: 0,
        }}
      />,
    );
    expect(desktopHtml).not.toContain('id="menu-item-upload-photo"');
    expect(desktopHtml).not.toContain('id="menu-item-camera"');
    expect(desktopHtml).toContain("Tải tệp từ thiết bị");
    expect(desktopHtml).toContain("Chụp màn hình");

    // Windows 2-in-1 / touch laptop in Firefox (navigator.userAgentData absent => userAgentDataMobile undefined)
    // in tablet/narrow mode <= 820px MUST remain desktop and NEVER expose webcam camera entry.
    const winTouchLaptopFirefox = resolveUploadMenuCapabilities({
      deviceSignals: {
        userAgent: "Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:126.0) Gecko/20100101 Firefox/126.0",
        platform: "Win32",
        maxTouchPoints: 10,
        anyCoarsePointer: true,
        userAgentDataMobile: undefined,
      },
      viewportWidth: 600,
      primaryCoarsePointer: true,
      hasDisplayMedia: true,
      hasUserMedia: true,
    });
    expect(winTouchLaptopFirefox.deviceKind).toBe("desktop");
    expect(winTouchLaptopFirefox.showCamera).toBe(false);
    expect(winTouchLaptopFirefox.showScreenCapture).toBe(true);

    // ChromeOS touch laptop <= 820px must stay desktop as well
    const chromeOsTouchLaptop = resolveUploadMenuCapabilities({
      deviceSignals: {
        userAgent:
          "Mozilla/5.0 (X11; CrOS x86_64 14541.0.0) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36",
        platform: "Linux x86_64",
        maxTouchPoints: 10,
        anyCoarsePointer: true,
        userAgentDataMobile: undefined,
      },
      viewportWidth: 720,
      primaryCoarsePointer: true,
      hasDisplayMedia: true,
      hasUserMedia: true,
    });
    expect(chromeOsTouchLaptop.deviceKind).toBe("desktop");
    expect(chromeOsTouchLaptop.showCamera).toBe(false);
    expect(chromeOsTouchLaptop.showScreenCapture).toBe(true);

    // macOS laptop at narrow 600px stays desktop; iPad Desktop Safari + Split View stays tablet
    const macLaptopNarrow = resolveUploadMenuCapabilities({
      deviceSignals: {
        userAgent: "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/605.1.15 Safari/605.1.15",
        platform: "MacIntel",
        maxTouchPoints: 0,
        anyCoarsePointer: false,
      },
      viewportWidth: 600,
      primaryCoarsePointer: false,
      hasDisplayMedia: true,
      hasUserMedia: true,
    });
    expect(macLaptopNarrow.deviceKind).toBe("desktop");
    expect(macLaptopNarrow.showCamera).toBe(false);

    const ipadSplitView = resolveUploadMenuCapabilities({
      deviceSignals: {
        userAgent: "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/605.1.15 Safari/605.1.15",
        platform: "MacIntel",
        maxTouchPoints: 5,
        anyCoarsePointer: true,
      },
      viewportWidth: 507,
      primaryCoarsePointer: true,
      hasDisplayMedia: false,
      hasUserMedia: true,
    });
    expect(ipadSplitView.deviceKind).toBe("tablet");
    expect(ipadSplitView.showCamera).toBe(true);
    expect(ipadSplitView.separatePhotoAndFile).toBe(true);
  });

  it("3. resolveCameraSheetSnap & detectTrackTorchSupport an toan: vuot xuong tu compact khong dong may anh, torch chi bat khi track ho tro that", () => {
    // Compact -> swipe up -> Expanded
    expect(resolveCameraSheetSnap("compact", -60, -0.1)).toBe("expanded");
    expect(resolveCameraSheetSnap("compact", -18, -0.5)).toBe("expanded");
    // Compact -> small jitter or downward drag -> stays compact (NEVER closes)
    expect(resolveCameraSheetSnap("compact", -10, -0.05)).toBe("compact");
    expect(resolveCameraSheetSnap("compact", 120, 0.8)).toBe("compact");

    // Expanded -> swipe down -> Compact
    expect(resolveCameraSheetSnap("expanded", 64, 0.1)).toBe("compact");
    expect(resolveCameraSheetSnap("expanded", 16, 0.45)).toBe("compact");
    // Expanded -> upward/small jitter -> stays expanded
    expect(resolveCameraSheetSnap("expanded", -20, -0.2)).toBe("expanded");

    // Torch capability detection
    expect(detectTrackTorchSupport(null)).toBe(false);
    expect(detectTrackTorchSupport(undefined)).toBe(false);
    expect(detectTrackTorchSupport({ getCapabilities: () => ({} as MediaTrackCapabilities) })).toBe(false);
    expect(
      detectTrackTorchSupport({
        getCapabilities: () => ({ torch: false } as unknown as MediaTrackCapabilities),
      }),
    ).toBe(false);
    expect(
      detectTrackTorchSupport({
        getCapabilities: () => {
          throw new Error("Unsupported");
        },
      }),
    ).toBe(false);
    expect(
      detectTrackTorchSupport({
        getCapabilities: () => ({ torch: true } as unknown as MediaTrackCapabilities),
      }),
    ).toBe(true);
  });

  it("4. HomeView SSR giu dung heading slot doc lap & thuoc tinh dock mac dinh an toan", () => {
    const html = renderToString(<HomeView />);
    expect(html).toContain('id="view-home"');
    expect(html).toContain('class="home-hero-heading-slot"');
    expect(html).toContain("Em muốn dựng hình nào?");
    expect(html).toContain('data-composer-dock="center"');
  });

  it("5. Landing CSS khoi phuc dung mau section va spacing goc, sua chieu cao Hero chong lo section sau ma khong them divider hoac hex tho", () => {
    const landingCss = readFileSync(
      new URL("../landing/landing.css", import.meta.url),
      "utf-8",
    );
    expect(landingCss).toContain("html:has(.axo-v14-root)");
    expect(landingCss).toContain("body:has(.axo-v14-root)");
    expect(landingCss).toMatch(/\.axo-about\s*\{[^}]*background-color:\s*var\(--axo-sp-paper-soft\);/s);
    expect(landingCss).not.toMatch(/\.axo-about\s*\{[^}]*border-top:/s);
    expect(landingCss).not.toMatch(/\.axo-how\s*\{[^}]*border-top:/s);
    expect(landingCss).toMatch(/\.axo-samples\s*\{[^}]*background-color:\s*var\(--axo-sp-paper-gallery\);/s);
    expect(landingCss).not.toMatch(/\.axo-samples\s*\{[^}]*border-top:/s);
    expect(landingCss).toMatch(/\.axo-v14-hero\s*\{[^}]*min-height:\s*calc\(100svh - 72px\);/s);
    expect(landingCss).toMatch(/@media \(max-width:\s*920px\)[\s\S]*\.axo-v14-hero\s*\{[^}]*min-height:\s*calc\(100svh - 68px\);/s);
    expect(landingCss).toMatch(/@media \(max-height:\s*560px\)[\s\S]*\.axo-v14-hero\s*\{[^}]*min-height:\s*auto;/s);
    expect(landingCss).not.toMatch(/:\s*[^;]*#[0-9a-fA-F]{3,8}\b/);
  });

  it("6. computeCompactCameraSheetSize thich ung ty le 4:3, 3:4, 16:9, 9:16 tren phone & iPad, khong ep khung doc cung 500px cho stream ngang", () => {
    const streams = [
      { width: 960, height: 720 },
      { width: 720, height: 960 },
      { width: 1280, height: 720 },
      { width: 720, height: 1280 },
    ];

    for (const s of streams) {
      const phonePortrait = computeCompactCameraSheetSize({ width: 390, height: 844 }, s);
      expect(phonePortrait.mode).toBe("phone-portrait");
      expect(phonePortrait.widthPx).toBe(366);
      expect(phonePortrait.heightPx).toBeGreaterThanOrEqual(340);
      expect(phonePortrait.heightPx).toBeLessThanOrEqual(560);

      const phoneLandscape = computeCompactCameraSheetSize({ width: 844, height: 390 }, s);
      expect(phoneLandscape.mode).toBe("phone-landscape");
      expect(phoneLandscape.widthPx).toBeLessThanOrEqual(820);
      expect(phoneLandscape.heightPx).toBeGreaterThanOrEqual(240);
      expect(phoneLandscape.heightPx).toBeLessThanOrEqual(400);

      const ipadPortrait = computeCompactCameraSheetSize({ width: 768, height: 1024 }, s);
      expect(ipadPortrait.mode).toBe("tablet");
      expect(ipadPortrait.widthPx).toBeGreaterThanOrEqual(360);
      expect(ipadPortrait.widthPx).toBeLessThanOrEqual(736);
      expect(ipadPortrait.heightPx).toBeGreaterThanOrEqual(340);
      expect(ipadPortrait.heightPx).toBeLessThanOrEqual(620);

      const ipadLandscape = computeCompactCameraSheetSize({ width: 1024, height: 768 }, s);
      expect(ipadLandscape.mode).toBe("tablet");
      expect(ipadLandscape.widthPx).toBeLessThanOrEqual(992);
      expect(ipadLandscape.heightPx).toBeLessThanOrEqual(507);
    }

    // Stream ngang 4:3 va 16:9 tren iPad 768x1024 giu dang ngang khop luong thay vi khoa 500x620
    const ipad43 = computeCompactCameraSheetSize({ width: 768, height: 1024 }, { width: 960, height: 720 });
    expect(ipad43.widthPx).toBeGreaterThan(ipad43.heightPx);
    const ipad169 = computeCompactCameraSheetSize({ width: 768, height: 1024 }, { width: 1280, height: 720 });
    expect(ipad169.widthPx / ipad169.heightPx).toBeCloseTo(16 / 9, 1);
  });

  it("7. computePlusPopoverPosition neo truc tiep phia tren nut + / x (~8px), khong troi len mep tren Composer khi Composer docked bottom", () => {
    const scenarios = [
      // Mobile empty composer: box top ~ 710, + trigger top ~ 780
      { trigger: { top: 780, bottom: 816, left: 26, right: 62, width: 36, height: 36 }, vw: 390, vh: 844 },
      // Mobile long text composer: box top ~ 520, + trigger still near bottom ~ 780
      { trigger: { top: 780, bottom: 816, left: 26, right: 62, width: 36, height: 36 }, vw: 390, vh: 844 },
      // Mobile keyboard open: VisualViewport height ~ 440, + trigger top ~ 378
      { trigger: { top: 378, bottom: 414, left: 26, right: 62, width: 36, height: 36 }, vw: 390, vh: 440 },
    ];

    const menuWidth = 224;
    const menuHeight = 148;
    for (const sc of scenarios) {
      const pos = computePlusPopoverPosition({
        triggerRect: sc.trigger,
        menuWidth,
        menuHeight,
        viewportWidth: sc.vw,
        viewportHeight: sc.vh,
        preferredPlacement: "top",
      });
      expect(pos.placement).toBe("top");
      expect(pos.left).toBe(sc.trigger.left);
      expect(pos.top + menuHeight).toBe(sc.trigger.top - 8);
    }

    // Fallback an toan khi khoang phia tren qua chat (khong cat khoi viewport)
    const tightPos = computePlusPopoverPosition({
      triggerRect: { top: 110, bottom: 146, left: 26, right: 62, width: 36, height: 36 },
      menuWidth,
      menuHeight,
      viewportWidth: 844,
      viewportHeight: 360,
      preferredPlacement: "top",
    });
    expect(tightPos.top).toBeGreaterThanOrEqual(12);
    expect(tightPos.top + menuHeight).toBeLessThanOrEqual(360 - 12);
  });
});
