import {
  BRAND_DESCRIPTION,
  BRAND_NAME,
  HOME_TITLE,
  createBrandProfile,
  pageTitle,
} from "../branding";
import { resolveSampleMetaByRouteToken } from "../data/sample-catalog-meta";
import type { AppView, RouteFailureState } from "../state/store";
import { getPublicSiteOrigin, parsePublicSiteOrigin } from "./site-config";

export const SITE_ORIGIN = getPublicSiteOrigin();
export const DEFAULT_SEO_DESCRIPTION = BRAND_DESCRIPTION;
export const DEFAULT_OG_IMAGE = SITE_ORIGIN ? `${SITE_ORIGIN}/og-image.png` : "";

export interface DocumentSeoMetadata {
  readonly title: string;
  readonly description: string;
  readonly canonicalUrl: string | null;
  readonly robots: "index, follow" | "noindex, nofollow";
  readonly ogType: "website" | "article";
  readonly ogImage: string;
  readonly siteName?: string;
}

function buildPrivatePageTitles(brandName: string): Readonly<Partial<Record<AppView, string>>> {
  return {
    home: "",
    landing: `Giới thiệu ${brandName}`,
    library: "Thư viện",
    history: "Lịch sử",
    account: "Tài khoản",
    admin: "Trung tâm quản trị",
    verify: "Xác minh email",
    activate: "Kích hoạt tài khoản",
    login: "Đăng nhập",
    register: "Đăng ký",
    forgot: "Quên mật khẩu",
    reset: "Đặt lại mật khẩu",
    shared: "Mô phỏng chia sẻ",
    not_found: "Không tìm thấy trang",
  };
}

function buildPrivateDescriptions(brandName: string): Readonly<Partial<Record<AppView, string>>> {
  return {
    library:
      `Thư viện bài mẫu mô phỏng hình học không gian 3D ${brandName} — khám phá hình chóp, lăng trụ, mặt cầu, hình nón, hình trụ và tọa độ Oxyz.`,
    login: `Đăng nhập tài khoản ${brandName} để tiếp tục học tập và lưu lịch sử mô phỏng hình học 3D.`,
    register: `Đăng ký tài khoản ${brandName} cho học sinh và giáo viên.`,
    forgot: `Khôi phục quyền truy cập tài khoản ${brandName} bằng mã xác minh qua email.`,
    reset: `Đặt lại mật khẩu mới cho tài khoản ${brandName}.`,
    verify: `Xác minh địa chỉ email cho tài khoản ${brandName}.`,
    activate: `Kích hoạt tài khoản giáo viên trên ${brandName}.`,
    account: `Quản lý thông tin hồ sơ và bảo mật tài khoản ${brandName}.`,
    history: `Xem lại lịch sử các bài toán hình học không gian 3D đã phân tích trên ${brandName}.`,
    admin: `Trung tâm quản trị hệ thống ${brandName}.`,
    shared: `Xem bản mô phỏng hình học không gian 3D được chia sẻ từ ${brandName}.`,
    not_found: `Đường dẫn không tồn tại hoặc không còn khả dụng trên ${brandName}.`,
  };
}

const PRIVATE_PAGE_TITLES = buildPrivatePageTitles(BRAND_NAME);
const PRIVATE_DESCRIPTIONS = buildPrivateDescriptions(BRAND_NAME);

function summarizeMetaDescription(raw: string | null | undefined, maxLen = 160): string {
  const normalized = String(raw ?? "").replace(/\s+/g, " ").trim();
  if (!normalized) return DEFAULT_SEO_DESCRIPTION;
  if (normalized.length <= maxLen) return normalized;
  const sliced = normalized.slice(0, maxLen - 1);
  const lastSpace = sliced.lastIndexOf(" ");
  const trimmed = lastSpace >= 80 ? sliced.slice(0, lastSpace) : sliced;
  return `${trimmed.replace(/[.,;:!?-]+$/, "")}…`;
}

export function resolveDocumentSeoMetadata(input: {
  readonly view: AppView;
  readonly isLandingPage?: boolean;
  readonly activeSampleId?: string | null;
  readonly loadingSampleId?: string | null;
  readonly isDraftWorkspaceTab?: boolean;
  readonly routeFailure?: RouteFailureState | null;
  readonly effectiveAuthView?: AppView | null;
  readonly isAdminPage?: boolean;
  readonly siteOrigin?: string | null;
  readonly brandName?: string | null;
}): DocumentSeoMetadata {
  const {
    view,
    isLandingPage = false,
    activeSampleId = null,
    loadingSampleId = null,
    isDraftWorkspaceTab = false,
    routeFailure = null,
    effectiveAuthView = null,
    isAdminPage = false,
  } = input;
  const activeBrand =
    input.brandName && input.brandName.trim()
      ? createBrandProfile({ name: input.brandName })
      : null;
  const brandName = activeBrand ? activeBrand.name : BRAND_NAME;
  const formatPageTitle = activeBrand ? activeBrand.pageTitle : pageTitle;
  const homeTitle = activeBrand ? activeBrand.homeTitle : HOME_TITLE;
  const defaultDesc = activeBrand ? activeBrand.description : DEFAULT_SEO_DESCRIPTION;
  const pageTitles = activeBrand ? buildPrivatePageTitles(brandName) : PRIVATE_PAGE_TITLES;
  const descriptions = activeBrand ? buildPrivateDescriptions(brandName) : PRIVATE_DESCRIPTIONS;
  const origin =
    input.siteOrigin !== undefined
      ? (parsePublicSiteOrigin(input.siteOrigin) ?? "")
      : getPublicSiteOrigin();
  const ogImage = origin ? `${origin}/og-image.png` : "";

  if (routeFailure !== null || view === "not_found") {
    return {
      title: formatPageTitle(pageTitles.not_found),
      description: descriptions.not_found ?? defaultDesc,
      canonicalUrl: null,
      robots: "noindex, nofollow",
      ogType: "website",
      ogImage,
      siteName: brandName,
    };
  }

  if (effectiveAuthView !== null) {
    return {
      title: formatPageTitle(pageTitles[effectiveAuthView] ?? null),
      description: descriptions[effectiveAuthView] ?? defaultDesc,
      canonicalUrl: null,
      robots: "noindex, nofollow",
      ogType: "website",
      ogImage,
      siteName: brandName,
    };
  }

  if (isAdminPage || view === "admin") {
    return {
      title: formatPageTitle(pageTitles.admin),
      description: descriptions.admin ?? defaultDesc,
      canonicalUrl: null,
      robots: "noindex, nofollow",
      ogType: "website",
      ogImage,
      siteName: brandName,
    };
  }

  if (isLandingPage || view === "landing") {
    return {
      title: homeTitle,
      description: defaultDesc,
      canonicalUrl: origin ? `${origin}/` : null,
      robots: "index, follow",
      ogType: "website",
      ogImage,
      siteName: brandName,
    };
  }

  if (view === "library") {
    return {
      title: formatPageTitle(pageTitles.library),
      description: descriptions.library ?? defaultDesc,
      canonicalUrl: origin ? `${origin}/library` : null,
      robots: "index, follow",
      ogType: "website",
      ogImage,
      siteName: brandName,
    };
  }

  if (view === "workspace") {
    const sampleToken = isDraftWorkspaceTab ? null : (activeSampleId ?? loadingSampleId);
    const meta = sampleToken ? resolveSampleMetaByRouteToken(sampleToken) : undefined;
    if (meta && meta.visibility === "public") {
      return {
        title: formatPageTitle(meta.title),
        description: summarizeMetaDescription(meta.description || meta.problemText) || defaultDesc,
        canonicalUrl: origin ? `${origin}/simulation/${meta.slug}` : null,
        robots: "index, follow",
        ogType: "article",
        ogImage,
        siteName: brandName,
      };
    }
    return {
      title: formatPageTitle("Mô phỏng hình học 3D"),
      description: defaultDesc,
      canonicalUrl: null,
      robots: "noindex, nofollow",
      ogType: "website",
      ogImage,
      siteName: brandName,
    };
  }

  const label = pageTitles[view] ?? null;
  return {
    title: label ? formatPageTitle(label) : homeTitle,
    description: descriptions[view] ?? defaultDesc,
    canonicalUrl: null,
    robots: "noindex, nofollow",
    ogType: "website",
    ogImage,
    siteName: brandName,
  };
}

function upsertMeta(attr: "name" | "property", key: string, content: string): void {
  if (typeof document === "undefined" || !document.head) return;
  let el = document.querySelector<HTMLMetaElement>(`meta[${attr}="${key}"]`);
  if (!el) {
    el = document.createElement("meta");
    el.setAttribute(attr, key);
    document.head.appendChild(el);
  }
  if (el.getAttribute("content") !== content) {
    el.setAttribute("content", content);
  }
}

function syncCanonicalLink(canonicalUrl: string | null): void {
  if (typeof document === "undefined" || !document.head) return;
  const existing = document.querySelector<HTMLLinkElement>('link[rel="canonical"]');
  if (!canonicalUrl) {
    existing?.remove();
    return;
  }
  const link = existing ?? document.createElement("link");
  if (!existing) {
    link.setAttribute("rel", "canonical");
    document.head.appendChild(link);
  }
  if (link.getAttribute("href") !== canonicalUrl) {
    link.setAttribute("href", canonicalUrl);
  }
}

function removeMeta(attr: "name" | "property", key: string): void {
  if (typeof document === "undefined" || !document.head) return;
  document.querySelector<HTMLMetaElement>(`meta[${attr}="${key}"]`)?.remove();
}

export function applyDocumentSeoMetadata(meta: DocumentSeoMetadata): void {
  if (typeof document === "undefined") return;
  if (document.title !== meta.title) {
    document.title = meta.title;
  }
  upsertMeta("name", "description", meta.description);
  upsertMeta("name", "robots", meta.robots);
  syncCanonicalLink(meta.canonicalUrl);

  upsertMeta("property", "og:type", meta.ogType);
  upsertMeta("property", "og:locale", "vi_VN");
  upsertMeta("property", "og:site_name", meta.siteName || BRAND_NAME);
  upsertMeta("property", "og:title", meta.title);
  upsertMeta("property", "og:description", meta.description);
  const resolvedOrigin = meta.ogImage
    ? meta.ogImage.replace(/\/og-image\.png$/, "")
    : getPublicSiteOrigin();
  const ogUrl = meta.canonicalUrl ?? (resolvedOrigin ? `${resolvedOrigin}/` : null);
  if (ogUrl) {
    upsertMeta("property", "og:url", ogUrl);
  } else {
    removeMeta("property", "og:url");
  }
  if (meta.ogImage) {
    upsertMeta("property", "og:image", meta.ogImage);
    upsertMeta("name", "twitter:image", meta.ogImage);
  } else {
    removeMeta("property", "og:image");
    removeMeta("name", "twitter:image");
  }

  upsertMeta("name", "twitter:card", "summary_large_image");
  upsertMeta("name", "twitter:title", meta.title);
  upsertMeta("name", "twitter:description", meta.description);
}
