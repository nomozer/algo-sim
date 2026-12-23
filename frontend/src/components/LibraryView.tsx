import { memo, useEffect, useMemo, useRef, useState } from "react";
import {
  geometryShapeLabel,
  getCachedSampleEnvelope,
  LIBRARY_CATEGORY_ORDER,
  problemTextForSample,
  publicCatalogMeta,
  sampleMetaById,
  resolveSampleMetaByRouteToken,
  type LibraryCategory,
  type SampleCatalogMeta,
} from "../data/sample-catalog-meta";
import { preloadSampleGroup } from "../data/sample-loader";
import type { SimulationEnvelope } from "../simulations/types";
import { useAuthStore } from "../state/auth";
import { triggerAuthRouteRedirect } from "../state/auth-navigation-context";
import { historyStore, refreshServerHistoryItem } from "../state/history";
import { docPhanHoiPhanTich } from "../llm/client";
import {
  usePersonalLibraryStore,
  type SavedSimulationItem,
} from "../state/library";
import { resolveEffectiveWorkspaceTabs, useAppStore } from "../state/store";
import { findMatchingOpenSimulationTab } from "../state/workspace-tab-identity";
import { publicSampleThumbnailUrl } from "../simulations/domains/geometry/thumbnail/sample-thumbnail-assets";
import { IllustrationSurface } from "../simulations/domains/geometry/illustration/IllustrationSurface";
import {
  abortInFlightLibraryIllustrations,
  useLibraryIllustrationStore,
  type SavedIllustrationBatchRequestItem,
} from "../simulations/domains/geometry/illustration/library-illustration-client";
import { resolveSavedItemIllustrationScene } from "../simulations/domains/geometry/illustration/saved-illustration-resolver";
import { CatalogSamplePreview } from "./CatalogSamplePreview";

function SampleCardThumbnail({
  sampleId,
  category,
}: {
  readonly sampleId: string;
  readonly category: string;
}) {
  const staticUrl = publicSampleThumbnailUrl(sampleId);
  const [imgError, setImgError] = useState(false);

  if (staticUrl && !imgError) {
    return (
      <img
        className="lib-card-thumb-img"
        src={staticUrl}
        srcSet={`${staticUrl}#library-frame`}
        alt=""
        loading="lazy"
        decoding="async"
        onError={() => setImgError(true)}
      />
    );
  }
  return <CatalogSamplePreview sampleId={sampleId} category={category} />;
}

const SavedCardThumbnailSlot = memo(function SavedCardThumbnailSlot({
  item,
  isAvailable,
  sampleMeta,
  authUserId,
  storeHistory,
  effectiveWorkspaceTabs,
  sharedViewerRecord,
}: {
  readonly item: SavedSimulationItem;
  readonly isAvailable: boolean;
  readonly sampleMeta: SampleCatalogMeta | null | undefined;
  readonly authUserId: number | null;
  readonly storeHistory: ReturnType<typeof useAppStore.getState>["history"];
  readonly effectiveWorkspaceTabs: ReturnType<typeof resolveEffectiveWorkspaceTabs>["tabs"];
  readonly sharedViewerRecord: ReturnType<typeof useAppStore.getState>["sharedViewerRecord"];
}) {
  const batchEntry = useLibraryIllustrationStore((s) => s.entries[item.id] ?? null);
  const illResolution =
    isAvailable && !sampleMeta && item.sourceKind !== "public_sample"
      ? resolveSavedItemIllustrationScene(item, {
          authUserId,
          historyItems: storeHistory,
          workspaceTabs: effectiveWorkspaceTabs,
          sharedViewerRecord,
          batchEntry,
        })
      : null;
  const effectiveIllScene = illResolution?.scene ?? null;
  const illState = !isAvailable
    ? "fallback"
    : sampleMeta
      ? "static-svg"
      : effectiveIllScene
        ? "svg-illustration"
        : batchEntry?.status === "loading"
          ? "loading"
          : "fallback";

  return (
    <div
      className="lib-card-thumb"
      data-illustration-state={illState}
      style={{ contain: "layout paint style" }}
      aria-hidden="true"
    >
      {!isAvailable ? (
        <div className="lib-card-unavailable-thumb">
          <IconUnlink size={32} strokeWidth={1.6} />
        </div>
      ) : sampleMeta ? (
        <SampleCardThumbnail
          sampleId={sampleMeta.id}
          category={geometryShapeLabel(sampleMeta.id)}
        />
      ) : illResolution ? (
        <IllustrationSurface
          scene={effectiveIllScene}
          solidFamily={item.solidFamily}
          sourceKind={item.sourceKind}
          sourceId={illResolution.sourceId}
          revisionKey={illResolution.revisionKey}
          userId={authUserId}
          ariaLabel={item.title}
          deferColdRender
        />
      ) : (
        <div className="lib-card-saved-thumb">
          <GeometryFamilyIcon
            family={normalizeGeometryFamily(item.solidFamily ?? "")}
            size={34}
          />
        </div>
      )}
    </div>
  );
});
import { IconLibrary, IconUnlink } from "./icons";
import { IconBookmarkAction } from "./management-menu-utils";
import { useToastStore } from "./TopNav";
import { WorkspaceTabBar } from "./WorkspaceTabBar";
import { GeometryFamilyIcon, normalizeGeometryFamily } from "./geometry2d/family-icons";

/**
 * Thư viện mô phỏng Axo V2.7 (Phase B — Full UI Replacement, P5).
 *
 * Chuyển nguyên vẹn cấu trúc `#view-library` từ `axo-unified-ui-v2-7-composer-validation-divider-review.html`:
 * - `.page-container#view-library`
 * - `.page-head-block`: tiêu đề `Thư viện mô phỏng`, `#library-count-readout`, mô tả phụ
 * - `.lib-toolbar`: `.lib-search-wrap` (`#library-search-input`, `#btn-library-search-clear`) +
 *   `.lib-cat-dropdown-wrap` (`#btn-library-category-dropdown`, `#library-category-menu`)
 * - `.lib-cards-grid` (`#library-cards-grid`): lưới `.lib-card` với SVG thumbnail đầy đủ chi tiết,
 *   nhãn loại hình, tiêu đề, đề bài và chân thẻ `{stepCount} bước dựng 3D` + `Mở mô phỏng →`.
 */

const SAVED_CARDS_MOUNT_SLICE = 12;

const PROBLEM_CATALOG_ORDER: readonly string[] = [
  "chop-thiet-dien-ba-diem",
  "lap-phuong-thiet-dien-bat-ky",
  "khoang-cach-diem-mat-phang-nghieng",
  "goc-nhi-dien-hai-mat-phang",
  "khoang-cach-hai-duong-cheo-nhau",
  "lang-tru-tam-giac-thiet-dien",
  "mat-cau-cat-mat-phang",
  "oxyz-giao-diem-duong-mat",
  "mat-phang-tiep-xuc-mat-cau",
  "hinh-non-cat-song-song-day",
  "chop-mat-cau-ngoai-tiep",
  "thiet-dien-chop",
  "cau-cat-mat-phang",
  "tru-thiet-dien-tron",
  "non-thiet-dien-truc",
  "mat-cheo-sac",
  "vuong-goc-chop",
  "mp-vuong-goc-duong",
  "the-tich-chop",
  "cau-the-tich",
  "tru-truc-xien",
  "non-duong-sinh",
];

export function LibraryView({
  initialSearch,
  initialCategory,
  initialCategoryMenuOpen = false,
  initialTab,
}: {
  initialSearch?: string;
  initialCategory?: LibraryCategory;
  initialCategoryMenuOpen?: boolean;
  initialTab?: "samples" | "saved";
} = {}) {
  const openSampleById = useAppStore((s) => s.openSampleById);
  const activateWorkspaceTab = useAppStore((s) => s.activateWorkspaceTab);
  const loadEnvelope = useAppStore((s) => s.loadEnvelope);
  const goToStep = useAppStore((s) => s.goToStep);
  const setVisualMode = useAppStore((s) => s.setVisualMode);
  const openSharedSnapshot = useAppStore((s) => s.openSharedSnapshot);
  const libraryTabOpen = useAppStore((s) => s.libraryTabOpen);
  const libraryUiState = useAppStore((s) => s.libraryUiState);
  const setLibraryUiState = useAppStore((s) => s.setLibraryUiState);
  const workspaceTabs = useAppStore((s) => s.workspaceTabs);
  const activeTabId = useAppStore((s) => s.activeTabId);
  const activeSim = useAppStore((s) => s.active);
  const activeSampleId = useAppStore((s) => s.activeSampleId);
  const activeHistoryId = useAppStore((s) => s.activeHistoryId);
  const storeHistory = useAppStore((s) => s.history);
  const sharedViewerRecord = useAppStore((s) => s.sharedViewerRecord);

  const authUser = useAuthStore((s) => s.user);
  const authUnreachable = useAuthStore((s) => s.unreachable);
  const savedItems = usePersonalLibraryStore((s) => s.items);
  const savedStatus = usePersonalLibraryStore((s) => s.status);
  const savedHasFetched = usePersonalLibraryStore((s) => s.hasFetched);
  const savedErrorMessage = usePersonalLibraryStore((s) => s.errorMessage);
  const fetchSavedLibrary = usePersonalLibraryStore((s) => s.fetchSavedLibrary);
  const unsaveById = usePersonalLibraryStore((s) => s.unsaveById);
  const openSavedSimulation = usePersonalLibraryStore((s) => s.openSavedSimulation);
  const setPendingAuthSave = usePersonalLibraryStore((s) => s.setPendingAuthSave);
  const pendingLibraryKeys = usePersonalLibraryStore((s) => s.pendingKeys);

  const effectiveWorkspaceTabs = useMemo(
    () =>
      resolveEffectiveWorkspaceTabs({
        workspaceTabs,
        activeTabId,
        active: activeSim,
        activeSampleId,
        activeHistoryId,
      }).tabs,
    [workspaceTabs, activeTabId, activeSim, activeSampleId, activeHistoryId],
  );

  const [controlledTab, setControlledTab] = useState<"samples" | "saved">(() =>
    initialTab === "saved" ? "saved" : "samples",
  );
  const activeLibTab: "samples" | "saved" =
    initialTab !== undefined
      ? controlledTab
      : libraryUiState.activeTab === "saved"
        ? "saved"
        : "samples";
  const setActiveLibTab = (next: "samples" | "saved") => {
    if (initialTab !== undefined) {
      setControlledTab(next);
    }
    setLibraryUiState({ activeTab: next });
    if (
      typeof window !== "undefined" &&
      window.location.pathname === "/library" &&
      typeof window.history?.replaceState === "function"
    ) {
      const sp = new URLSearchParams(window.location.search);
      if (next === "samples") sp.delete("tab");
      else sp.set("tab", next);
      const nextSearch = sp.toString();
      const nextUrl = `${window.location.pathname}${nextSearch ? `?${nextSearch}` : ""}${window.location.hash}`;
      if (`${window.location.pathname}${window.location.search}${window.location.hash}` !== nextUrl) {
        try {
          window.history.replaceState(window.history.state, "", nextUrl);
        } catch {
          /* ignore */
        }
      }
    }
  };
  const [openingSavedId, setOpeningSavedId] = useState<number | null>(null);
  const [mountedSavedLimit, setMountedSavedLimit] = useState<number>(SAVED_CARDS_MOUNT_SLICE);
  const [query, setQueryState] = useState<string>(
    initialSearch !== undefined ? initialSearch : libraryUiState.search,
  );
  const [savedQuery, setSavedQuery] = useState<string>("");
  const [activeCat, setActiveCatState] = useState<LibraryCategory>(
    initialCategory !== undefined
      ? initialCategory
      : ((libraryUiState.category || "all") as LibraryCategory),
  );
  const [menuOpen, setMenuOpen] = useState(initialCategoryMenuOpen);
  const dropdownWrapRef = useRef<HTMLDivElement>(null);
  const categoryBtnRef = useRef<HTMLButtonElement>(null);
  const categoryMenuRef = useRef<HTMLDivElement>(null);
  const pendingMenuFocusIndexRef = useRef<number | null>(null);

  useEffect(() => {
    if (!menuOpen || pendingMenuFocusIndexRef.current === null) return;
    const idx = pendingMenuFocusIndexRef.current;
    pendingMenuFocusIndexRef.current = null;
    const items = categoryMenuRef.current?.querySelectorAll<HTMLButtonElement>('[role="option"]');
    items?.[idx]?.focus();
  }, [menuOpen]);
  const containerRef = useRef<HTMLDivElement>(null);
  const samplesTabRef = useRef<HTMLButtonElement>(null);
  const savedTabRef = useRef<HTMLButtonElement>(null);
  const pendingTabFocusRef = useRef<"samples" | "saved" | null>(null);

  useEffect(() => {
    if (pendingTabFocusRef.current === activeLibTab) {
      pendingTabFocusRef.current = null;
      const target = activeLibTab === "samples" ? samplesTabRef.current : savedTabRef.current;
      target?.focus();
    }
  }, [activeLibTab]);

  useEffect(() => {
    if (initialSearch === undefined && query !== libraryUiState.search) {
      setQueryState(libraryUiState.search);
    }
  }, [initialSearch, libraryUiState.search]);

  useEffect(() => {
    if (initialCategory === undefined) {
      const nextCat = (libraryUiState.category || "all") as LibraryCategory;
      if (activeCat !== nextCat) {
        setActiveCatState(nextCat);
      }
    }
  }, [initialCategory, libraryUiState.category]);

  useEffect(() => {
    const el = containerRef.current;
    if (!el || typeof window === "undefined") return;
    const savedTop = useAppStore.getState().libraryUiState.scrollTop;
    const scrollParent = el.closest(".app-single") as HTMLElement | null;
    const applySavedScroll = () => {
      if (savedTop <= 0 || useAppStore.getState().view !== "library") return;
      el.scrollTop = savedTop;
      if (scrollParent) {
        scrollParent.scrollTop = savedTop;
      }
      if (
        el.scrollHeight <= el.clientHeight &&
        document.documentElement.scrollHeight > window.innerHeight
      ) {
        try {
          window.scrollTo(0, savedTop);
        } catch {
          /* bỏ qua trong jsdom nếu scrollTo chưa được cài */
        }
      }
    };
    applySavedScroll();
    const rafId =
      savedTop > 0 && typeof window.requestAnimationFrame === "function"
        ? window.requestAnimationFrame(applySavedScroll)
        : 0;

    const onParentScroll = () => {
      if (useAppStore.getState().view !== "library" || !el.isConnected || el.offsetParent === null) {
        return;
      }
      if (scrollParent && scrollParent.scrollTop !== useAppStore.getState().libraryUiState.scrollTop) {
        setLibraryUiState({ scrollTop: scrollParent.scrollTop });
      }
    };
    const onWindowScroll = () => {
      if (useAppStore.getState().view !== "library" || !el.isConnected || el.offsetParent === null) {
        return;
      }
      if (el.scrollHeight <= el.clientHeight) {
        setLibraryUiState({ scrollTop: window.scrollY || document.documentElement.scrollTop || 0 });
      }
    };
    scrollParent?.addEventListener("scroll", onParentScroll, { passive: true });
    window.addEventListener("scroll", onWindowScroll, { passive: true });
    return () => {
      if (rafId !== 0 && typeof window.cancelAnimationFrame === "function") {
        window.cancelAnimationFrame(rafId);
      }
      scrollParent?.removeEventListener("scroll", onParentScroll);
      window.removeEventListener("scroll", onWindowScroll);
    };
  }, [setLibraryUiState]);

  const setQuery = (next: string) => {
    setQueryState(next);
    setLibraryUiState({ search: next });
  };

  const setActiveCat = (next: LibraryCategory) => {
    setActiveCatState(next);
    setLibraryUiState({ category: next });
  };

  const entries = useMemo(() => {
    const raw = publicCatalogMeta();
    return [...raw].sort((a, b) => {
      const ia = PROBLEM_CATALOG_ORDER.indexOf(a.id);
      const ib = PROBLEM_CATALOG_ORDER.indexOf(b.id);
      return (ia === -1 ? 999 : ia) - (ib === -1 ? 999 : ib);
    });
  }, []);

  useEffect(() => {
    if (!menuOpen) return;
    const onPointerDown = (e: MouseEvent) => {
      if (
        dropdownWrapRef.current &&
        e.target instanceof Node &&
        !dropdownWrapRef.current.contains(e.target)
      ) {
        setMenuOpen(false);
      }
    };
    const onKeyDown = (e: KeyboardEvent) => {
      if (e.key === "Escape") {
        setMenuOpen(false);
        requestAnimationFrame(() => categoryBtnRef.current?.focus());
      }
    };
    document.addEventListener("mousedown", onPointerDown);
    document.addEventListener("keydown", onKeyDown);
    return () => {
      document.removeEventListener("mousedown", onPointerDown);
      document.removeEventListener("keydown", onKeyDown);
    };
  }, [menuOpen]);

  const trimmedQuery = query.trim();
  const normalizedQuery = trimmedQuery.toLowerCase();
  const trimmedSavedQuery = savedQuery.trim();
  const normalizedSavedQuery = trimmedSavedQuery.toLowerCase();

  const countForCategory = useMemo(() => {
    const counts = new Map<LibraryCategory, number>();
    let totalMatches = 0;
    for (const entry of entries) {
      if (normalizedQuery) {
        const cat = geometryShapeLabel(entry.id);
        const desc = problemTextForSample(entry.id);
        const haystack = `${entry.title} ${desc} ${cat}`.toLowerCase();
        if (!haystack.includes(normalizedQuery)) continue;
      }
      totalMatches += 1;
      const cat = geometryShapeLabel(entry.id) as Exclude<LibraryCategory, "all">;
      counts.set(cat, (counts.get(cat) ?? 0) + 1);
    }
    counts.set("all", totalMatches);
    return (cat: LibraryCategory): number => counts.get(cat) ?? 0;
  }, [entries, normalizedQuery]);

  const filtered = useMemo(() => {
    return entries.filter((entry) => {
      const catMatch =
        activeCat === "all" || geometryShapeLabel(entry.id) === activeCat;
      if (!catMatch) return false;
      if (!normalizedQuery) return true;
      const cat = geometryShapeLabel(entry.id);
      const desc = problemTextForSample(entry.id);
      const haystack = `${entry.title} ${desc} ${cat}`.toLowerCase();
      return haystack.includes(normalizedQuery);
    });
  }, [entries, activeCat, normalizedQuery]);

  useEffect(() => {
    if (activeLibTab === "saved" && authUser && savedStatus !== "loading") {
      void fetchSavedLibrary({ silent: savedStatus === "ready" });
    }
  }, [activeLibTab, authUser?.id]);

  useEffect(() => {
    return () => {
      abortInFlightLibraryIllustrations();
    };
  }, [authUser?.id]);

  useEffect(() => {
    if (activeLibTab !== "saved") {
      abortInFlightLibraryIllustrations();
      return;
    }
    const uid = authUser?.id ?? null;
    if (!uid || savedItems.length === 0) return;

    const illStore = useLibraryIllustrationStore.getState();
    const requests: SavedIllustrationBatchRequestItem[] = [];

    for (const item of savedItems) {
      if (item.availability !== "available" || !item.canOpen) continue;
      if (item.sourceKind === "public_sample") continue;
      if (item.illustrationRevision === null) continue;

      const existingBatch = illStore.entries[item.id] ?? null;
      const fastRes = resolveSavedItemIllustrationScene(item, {
        authUserId: uid,
        historyItems: storeHistory,
        workspaceTabs: effectiveWorkspaceTabs,
        sharedViewerRecord,
        batchEntry: existingBatch,
      });
      if (fastRes.scene) continue;

      requests.push({
        savedId: item.id,
        expectedRevision: item.illustrationRevision,
      });
    }

    if (requests.length > 0) {
      void illStore.requestIllustrations(uid, requests);
    }
  }, [activeLibTab, authUser?.id, savedItems, storeHistory]);

  const activeCatName = activeCat === "all" ? "Tất cả" : activeCat;

  const filteredSavedItems = useMemo(() => {
    if (!normalizedSavedQuery) return savedItems;
    return savedItems.filter((item) => {
      if (item.availability !== "available") return false;
      const sourceLabel =
        item.sourceKind === "shared_link"
          ? "được chia sẻ"
          : item.sourceKind === "public_sample"
            ? "bài mẫu"
            : "cá nhân";
      return `${item.title} ${sourceLabel}`.toLowerCase().includes(normalizedSavedQuery);
    });
  }, [savedItems, normalizedSavedQuery]);

  useEffect(() => {
    if (activeLibTab !== "saved") {
      if (mountedSavedLimit !== SAVED_CARDS_MOUNT_SLICE) {
        setMountedSavedLimit(SAVED_CARDS_MOUNT_SLICE);
      }
      return;
    }
    if (typeof window === "undefined" || typeof window.requestAnimationFrame !== "function") {
      return;
    }
    if (mountedSavedLimit < filteredSavedItems.length) {
      const rafId = window.requestAnimationFrame(() => {
        setMountedSavedLimit((n) =>
          Math.min(filteredSavedItems.length, n + SAVED_CARDS_MOUNT_SLICE),
        );
      });
      return () => {
        window.cancelAnimationFrame(rafId);
      };
    }
  }, [activeLibTab, filteredSavedItems.length, mountedSavedLimit]);

  const canPaceSavedMount =
    typeof window !== "undefined" && typeof window.requestAnimationFrame === "function";
  const visibleSavedItems =
    canPaceSavedMount && filteredSavedItems.length > mountedSavedLimit
      ? filteredSavedItems.slice(0, mountedSavedLimit)
      : filteredSavedItems;

  const showLibraryToolbar =
    activeLibTab === "samples" ||
    (Boolean(authUser) && savedStatus === "ready" && savedItems.length > 0);
  const activeQuery = activeLibTab === "saved" ? savedQuery : query;
  const activeTrimmedQuery = activeLibTab === "saved" ? trimmedSavedQuery : trimmedQuery;
  const setActiveQuery = activeLibTab === "saved" ? setSavedQuery : setQuery;

  const handleLibraryTabKeyDown = (e: React.KeyboardEvent<HTMLDivElement>) => {
    if (
      e.key !== "ArrowLeft" &&
      e.key !== "ArrowRight" &&
      e.key !== "Home" &&
      e.key !== "End"
    ) {
      return;
    }
    e.preventDefault();
    let nextTab: "samples" | "saved" = activeLibTab;
    if (e.key === "Home") {
      nextTab = "samples";
    } else if (e.key === "End") {
      nextTab = "saved";
    } else {
      nextTab = activeLibTab === "samples" ? "saved" : "samples";
    }
    if (nextTab === activeLibTab) {
      if (nextTab === "samples") samplesTabRef.current?.focus();
      else savedTabRef.current?.focus();
      return;
    }
    pendingTabFocusRef.current = nextTab;
    setActiveLibTab(nextTab);
  };

  const handleOpenSavedItem = async (item: SavedSimulationItem) => {
    if (!item.canOpen || item.availability !== "available" || openingSavedId === item.id) return;
    if (item.sourceKind === "public_sample") {
      const sampleMeta =
        (item.sampleId ? sampleMetaById(item.sampleId) : null) ??
        (item.sourceRef ? resolveSampleMetaByRouteToken(item.sourceRef) : null);
      if (sampleMeta) {
        openSample(sampleMeta);
        return;
      }
    }
    setOpeningSavedId(item.id);
    try {
      const out = await openSavedSimulation(item.id);
      if (!out.ok) {
        useToastStore.getState().showToast({
          id: "lib-open-saved-error",
          tone: out.status === "revoked" || out.status === "deleted" ? "warning" : "error",
          title:
            out.status === "revoked" || out.status === "deleted"
              ? "Mô phỏng không còn khả dụng"
              : "Không thể mở mô phỏng đã lưu",
          description: out.errorMessage,
          durationMs: 4000,
        });
        return;
      }
      if (out.status === "shared_link" && out.shareId) {
        void openSharedSnapshot(out.shareId);
        return;
      }
      if (out.status === "public_sample" && (out.sampleId || out.slug)) {
        const meta =
          (out.sampleId ? sampleMetaById(out.sampleId) : null) ??
          (out.slug ? resolveSampleMetaByRouteToken(out.slug) : null);
        if (meta) openSample(meta);
        return;
      }
      if (out.status === "personal_history" && out.historyItem) {
        let h = out.historyItem;
        let openEnv = h.envelope as unknown as SimulationEnvelope;
        let upgradedFromRefresh = false;
        const inVisibleHistory = historyStore.list().some((x) => x.id === h.id);
        if (h.refreshEligible === true) {
          const refRes = await refreshServerHistoryItem(h.id);
          if (refRes.ok && refRes.status === "refreshed") {
            let upgraded: SimulationEnvelope | null = null;
            if (refRes.rawAnalyzePayload) {
              const parsed = docPhanHoiPhanTich(refRes.rawAnalyzePayload);
              if (parsed && typeof parsed === "object" && "simulation_id" in parsed) {
                upgraded = parsed as SimulationEnvelope;
              }
            }
            if (!upgraded && refRes.item?.envelope) {
              upgraded = refRes.item.envelope;
            }
            if (upgraded) {
              openEnv = upgraded;
              upgradedFromRefresh = true;
              if (refRes.item) {
                h = {
                  ...h,
                  title: refRes.item.title || h.title,
                  simulationId: upgraded.simulation_id,
                  lastCursor: typeof refRes.item.lastCursor === "number" ? refRes.item.lastCursor : h.lastCursor,
                  cacheVersion: refRes.item.cacheVersion ?? null,
                  policyVersion: refRes.item.policyVersion ?? null,
                  refreshEligible: false,
                  protectedReason: null,
                };
              }
              if (inVisibleHistory) {
                historyStore.updateInPlace?.(h.id, {
                  envelope: upgraded,
                  title: h.title,
                  simulationId: upgraded.simulation_id,
                  lastCursor: h.lastCursor,
                  cacheVersion: h.cacheVersion ?? null,
                  policyVersion: h.policyVersion ?? null,
                  refreshEligible: false,
                  protectedReason: null,
                });
                useAppStore.setState({ history: historyStore.list() });
              }
            }
          }
        }
        loadEnvelope(
          openEnv,
          h.sampleId ?? undefined,
          h.originalInput ?? undefined,
          h.id,
          {
            skipHistoryRecord: !inVisibleHistory,
            savedItemId: item.id,
            initialStepIndex: typeof h.lastCursor === "number" ? h.lastCursor : null,
            forceReplaceExistingTab: upgradedFromRefresh,
          },
        );
        if (useAppStore.getState().active) {
          const domain = h.domain || (h.envelope as { domain?: string } | undefined)?.domain;
          if (domain !== "geometry" && typeof h.lastCursor === "number" && h.lastCursor > 0) {
            goToStep(h.lastCursor);
          }
          if (h.visualMode) {
            setVisualMode(h.visualMode);
          }
        }
      }
    } finally {
      setOpeningSavedId((prev) => (prev === item.id ? null : prev));
    }
  };

  const handleUnsaveCard = async (
    item: SavedSimulationItem,
    idx: number,
    listBefore: readonly SavedSimulationItem[],
    viaKeyboard: boolean,
  ) => {
    const out = await unsaveById(item.id);
    if (out.ok && typeof document !== "undefined") {
      if (viaKeyboard) {
        const remaining = listBefore.filter((x) => x.id !== item.id);
        const nextCandidate = remaining[Math.min(idx, remaining.length - 1)] ?? null;
        window.requestAnimationFrame(() => {
          if (nextCandidate) {
            const nextBtn =
              document.getElementById(`btn-lib-open-${nextCandidate.id}`) ??
              document.getElementById(`btn-lib-unsave-${nextCandidate.id}`);
            nextBtn?.focus();
            return;
          }
          const fallbackTarget =
            document.getElementById("btn-lib-saved-clear-search") ??
            document.getElementById("lib-tab-saved");
          fallbackTarget?.focus();
        });
      }
      return;
    }
    if (out.toastTitle) {
      useToastStore.getState().showToast({
        id: "lib-unsave-toast",
        tone: out.toastTone ?? "error",
        title: out.toastTitle,
        description: out.toastDescription,
      });
    }
  };

  const openSample = (entry: SampleCatalogMeta) => {
    const state = useAppStore.getState();
    const { tabs: effectiveTabs } = resolveEffectiveWorkspaceTabs({
      workspaceTabs: state.workspaceTabs,
      activeTabId: state.activeTabId,
      active: state.active,
      activeSampleId: state.activeSampleId,
      activeHistoryId: state.activeHistoryId,
    });
    const existingTab = findMatchingOpenSimulationTab(effectiveTabs, {
      tabId: `tab-sample-${entry.id}`,
      sampleId: entry.id,
      title: entry.title,
      problemStatement: entry.problemText || null,
      envelope: getCachedSampleEnvelope(entry.id),
    });
    if (existingTab) {
      activateWorkspaceTab(existingTab.id);
      return;
    }
    void openSampleById(entry.id);
  };

  return (
    <>
      {libraryTabOpen ? <WorkspaceTabBar /> : null}
      <div
        ref={containerRef}
        className="page-container"
        id="view-library"
        onScroll={(e) => {
          if (useAppStore.getState().view === "library") {
            setLibraryUiState({ scrollTop: e.currentTarget.scrollTop });
          }
        }}
      >
      <div className="page-head-block">
        <div className="page-head-row">
          <h1 className="page-main-title">Thư viện mô phỏng</h1>
        </div>
        <p className="page-sub-desc">
          Khám phá các bài toán hình học không gian qua mô hình 3D tương tác và từng bước dựng hình.
        </p>
      </div>

      <div
        className="lib-tabs-bar"
        role="tablist"
        aria-label="Phân loại thư viện mô phỏng"
        onKeyDown={handleLibraryTabKeyDown}
      >
        <button
          ref={samplesTabRef}
          type="button"
          id="lib-tab-samples"
          role="tab"
          tabIndex={activeLibTab === "samples" ? 0 : -1}
          aria-selected={activeLibTab === "samples"}
          aria-controls="library-samples-panel"
          className={`lib-tab-btn${activeLibTab === "samples" ? " is-active" : ""}`}
          onClick={() => setActiveLibTab("samples")}
        >
          <span>Bài mẫu</span>
          <span className="lib-tab-count">{entries.length}</span>
        </button>
        <button
          ref={savedTabRef}
          type="button"
          id="lib-tab-saved"
          role="tab"
          tabIndex={activeLibTab === "saved" ? 0 : -1}
          aria-selected={activeLibTab === "saved"}
          aria-controls="library-saved-panel"
          className={`lib-tab-btn${activeLibTab === "saved" ? " is-active" : ""}`}
          onClick={() => setActiveLibTab("saved")}
        >
          <span>Đã lưu</span>
          {authUser && savedStatus === "ready" && (
            <span className="lib-tab-count" id="lib-saved-count">{savedItems.length}</span>
          )}
        </button>
      </div>

      {showLibraryToolbar && (
      <div className="lib-toolbar">
        <div className="lib-search-wrap">
          <svg
            className="lib-search-icon"
            viewBox="0 0 24 24"
            fill="none"
            stroke="currentColor"
            strokeWidth="2"
            aria-hidden="true"
          >
            <circle cx="11" cy="11" r="7" />
            <path d="M21 21l-4.3-4.3" />
          </svg>
          <input
            type="search"
            id="library-search-input"
            className="lib-search-input"
            placeholder={
              activeLibTab === "saved" ? "Tìm mô phỏng đã lưu..." : "Tìm bài mô phỏng..."
            }
            aria-label={
              activeLibTab === "saved" ? "Tìm kiếm mô phỏng đã lưu" : "Tìm kiếm bài mô phỏng"
            }
            value={activeQuery}
            onChange={(e) => setActiveQuery(e.target.value)}
          />
          <button
            type="button"
            className={`lib-search-clear${activeTrimmedQuery ? " visible" : ""}`}
            id="btn-library-search-clear"
            title="Xóa từ khóa tìm kiếm"
            aria-label="Xóa từ khóa tìm kiếm"
            onClick={() => setActiveQuery("")}
          >
            ×
          </button>
        </div>

        {activeLibTab === "samples" && (
          <div
            className={`lib-cat-dropdown-wrap${menuOpen ? " is-open" : ""}`}
            id="library-category-dropdown-wrap"
            ref={dropdownWrapRef}
          >
          <button
            ref={categoryBtnRef}
            type="button"
            className={`btn-lib-cat-dropdown lib-cat-dropdown-btn${menuOpen ? " is-open" : ""}`}
            id="btn-library-category-dropdown"
            aria-haspopup="listbox"
            aria-expanded={menuOpen}
            aria-controls="library-category-menu"
            onClick={() => setMenuOpen((v) => !v)}
            onKeyDown={(e) => {
              if (e.key === "ArrowDown" || e.key === "ArrowUp") {
                e.preventDefault();
                const targetIdx =
                  e.key === "ArrowUp"
                    ? LIBRARY_CATEGORY_ORDER.length - 1
                    : Math.max(0, LIBRARY_CATEGORY_ORDER.indexOf(activeCat));
                if (!menuOpen) {
                  pendingMenuFocusIndexRef.current = targetIdx;
                  setMenuOpen(true);
                } else {
                  const items = categoryMenuRef.current?.querySelectorAll<HTMLButtonElement>('[role="option"]');
                  items?.[targetIdx]?.focus();
                }
              }
            }}
          >
            <span className="btn-lib-cat-left lib-cat-btn-label" id="library-category-btn-label">
              {activeCat !== "all" ? (
                <GeometryFamilyIcon
                  family={normalizeGeometryFamily(activeCat)}
                  size={16}
                  className="btn-lib-cat-family-icon"
                />
              ) : (
                <svg viewBox="0 0 24 24" aria-hidden="true">
                  <polygon points="22 3 2 3 10 12.46 10 19 14 21 14 12.46 22 3" />
                </svg>
              )}
              <strong id="library-category-selected-label">{activeCatName}</strong>
            </span>
            <svg
              className="btn-lib-cat-caret lib-cat-caret"
              viewBox="0 0 24 24"
              fill="none"
              stroke="currentColor"
              strokeWidth="2"
              aria-hidden="true"
            >
              <polyline points="6 9 12 15 18 9" />
            </svg>
          </button>

          <div
            ref={categoryMenuRef}
            className={`lib-cat-dropdown-menu${menuOpen ? " open" : ""}`}
            id="library-category-menu"
            role="listbox"
            aria-label="Lọc theo loại hình học"
            onKeyDown={(e) => {
              const items = Array.from(
                categoryMenuRef.current?.querySelectorAll<HTMLButtonElement>('[role="option"]') ?? [],
              );
              if (items.length === 0) return;
              const currentIdx = items.findIndex((el) => el === document.activeElement);
              if (e.key === "ArrowDown") {
                e.preventDefault();
                items[(currentIdx + 1) % items.length]?.focus();
              } else if (e.key === "ArrowUp") {
                e.preventDefault();
                items[(currentIdx - 1 + items.length) % items.length]?.focus();
              } else if (e.key === "Home") {
                e.preventDefault();
                items[0]?.focus();
              } else if (e.key === "End") {
                e.preventDefault();
                items[items.length - 1]?.focus();
              } else if (e.key === "Escape") {
                e.preventDefault();
                e.stopPropagation();
                setMenuOpen(false);
                categoryBtnRef.current?.focus();
              }
            }}
          >
            {LIBRARY_CATEGORY_ORDER.map((cat) => {
              const isSelected = activeCat === cat;
              const label = cat === "all" ? "Tất cả" : cat;
              const count = countForCategory(cat);
              return (
                <button
                  key={cat}
                  type="button"
                  role="option"
                  aria-selected={isSelected}
                  tabIndex={menuOpen ? 0 : -1}
                  className={`lib-cat-menu-item${isSelected ? " active" : ""}`}
                  data-lib-cat={cat}
                  onClick={() => {
                    setActiveCat(cat);
                    setMenuOpen(false);
                    requestAnimationFrame(() => categoryBtnRef.current?.focus());
                  }}
                >
                  <span className="lib-cat-menu-item-left">
                    <span className="lib-cat-menu-check" aria-hidden="true">
                      <svg
                        viewBox="0 0 16 16"
                        width="12"
                        height="12"
                        fill="none"
                        stroke="currentColor"
                        strokeWidth="2.2"
                        strokeLinecap="round"
                        strokeLinejoin="round"
                      >
                        <polyline points="3 8.5 6.5 12 13 4.5" />
                      </svg>
                    </span>
                    {cat !== "all" ? (
                      <GeometryFamilyIcon
                        family={normalizeGeometryFamily(cat)}
                        size={15}
                        className="lib-cat-menu-family-icon"
                      />
                    ) : null}
                    <span>{label}</span>
                  </span>
                  <span className="lib-cat-menu-count">{count}</span>
                </button>
              );
            })}
          </div>
        </div>
        )}
      </div>
      )}

      {activeLibTab === "samples" ? (
        <div id="library-samples-panel" role="tabpanel" aria-labelledby="lib-tab-samples">
          <div className="lib-filter-meta-row" id="library-filter-meta-row">
            <span className="lib-filter-count page-sub-desc" id="library-count-readout">
              {`${filtered.length} bài mô phỏng phù hợp`}
            </span>
            {activeCat !== "all" ? (
              <button
                type="button"
                className="btn-lib-filter-clear"
                id="btn-library-filter-clear"
                aria-label={`Bỏ lọc ${activeCatName}`}
                onClick={() => setActiveCat("all")}
              >
                <span>{`Bỏ lọc: ${activeCatName}`}</span>
                <span aria-hidden="true">×</span>
              </button>
            ) : null}
          </div>

          <div className="lib-cards-grid" id="library-cards-grid">
            {filtered.length === 0 ? (
              <div className="lib-empty-state">
                {trimmedQuery ? (
                  <>Không tìm thấy bài mô phỏng nào khớp từ khóa &ldquo;{trimmedQuery}&rdquo;.</>
                ) : (
                  "Chưa có bài mô phỏng nào trong nhóm hình này."
                )}
              </div>
            ) : (
              filtered.map((entry) => {
                const cat = geometryShapeLabel(entry.id);
                const desc =
                  problemTextForSample(entry.id) ||
                  entry.description ||
                  entry.title;
                const stepCount = entry.stepCount;
                return (
                  <article
                    key={entry.id}
                    className="lib-card"
                    data-lib-prob={entry.id}
                    data-canonical-slug={entry.slug}
                    role="button"
                    tabIndex={0}
                    aria-label={`Mở mô phỏng ${entry.title}`}
                    onMouseEnter={() => preloadSampleGroup(entry.id)}
                    onFocus={() => preloadSampleGroup(entry.id)}
                    onClick={() => openSample(entry)}
                    onKeyDown={(e) => {
                      if (e.key === "Enter" || e.key === " ") {
                        e.preventDefault();
                        openSample(entry);
                      }
                    }}
                  >
                    <div className="lib-card-thumb" aria-hidden="true">
                      <SampleCardThumbnail sampleId={entry.id} category={cat} />
                    </div>
                    <span className="lib-card-cat">{cat}</span>
                    <h3 className="lib-card-title">{entry.title}</h3>
                    <p className="lib-card-desc">{desc}</p>
                    <div className="lib-card-foot">
                      <span>{stepCount} bước dựng 3D</span>
                      <span>Mở mô phỏng →</span>
                    </div>
                  </article>
                );
              })
            )}
          </div>
        </div>
      ) : (
        <div id="library-saved-panel" role="tabpanel" aria-labelledby="lib-tab-saved">
          {!authUser && authUnreachable ? (
            <div className="lib-saved-state-box" id="library-saved-offline" role="alert">
              <span className="axo-local-error-icon" aria-hidden="true">
                <IconLibrary size={28} strokeWidth={1.65} />
              </span>
              <h2 className="lib-saved-state-title">Không kết nối được máy chủ</h2>
              <p className="lib-saved-state-desc">
                Axo chưa kiểm tra được phiên đăng nhập nên chưa mở được danh sách đã lưu. Bài mẫu vẫn xem được.
              </p>
              <button
                type="button"
                id="btn-lib-saved-retry"
                className="axo-global-error-btn axo-global-error-btn-primary"
                onClick={() => void useAuthStore.getState().refresh()}
              >
                Thử lại
              </button>
            </div>
          ) : !authUser ? (
            <div className="lib-saved-state-box" id="library-saved-guest">
              <div className="lib-saved-state-icon" aria-hidden="true">
                <IconBookmarkAction />
              </div>
              <h2 className="lib-saved-state-title">Chưa có mô phỏng đã lưu</h2>
              <p className="lib-saved-state-desc">
                Đăng nhập để lưu những mô phỏng bạn muốn xem lại và ôn tập đồng bộ trên mọi thiết bị.
              </p>
              <button
                type="button"
                id="btn-lib-saved-login"
                className="lib-saved-state-btn"
                onClick={() => {
                  setPendingAuthSave(null);
                  setLibraryUiState({ activeTab: "saved" });
                  triggerAuthRouteRedirect("login", {
                    kind: "library",
                    libraryTab: "saved",
                  });
                }}
              >
                Đăng nhập
              </button>
            </div>
          ) : savedStatus === "loading" || (savedStatus === "idle" && !savedHasFetched) ? (
            <div className="lib-saved-state-box" id="library-saved-loading" role="status" aria-live="polite">
              <span className="axo-viewer-recovery-spinner lib-saved-spinner" aria-hidden="true" />
              <p className="lib-saved-state-desc">Đang tải danh sách mô phỏng đã lưu…</p>
            </div>
          ) : savedStatus === "unavailable" ? (
            <div className="lib-saved-state-box" id="library-saved-unavailable" role="status">
              <span className="axo-local-error-icon" aria-hidden="true">
                <IconLibrary size={28} strokeWidth={1.65} />
              </span>
              <h2 className="lib-saved-state-title">Thư viện đã lưu tạm thời chưa khả dụng</h2>
              <p className="lib-saved-state-desc">
                {savedErrorMessage ?? "Máy chủ hiện tại chưa bật lưu trữ thư viện cá nhân."}
              </p>
              <button
                type="button"
                id="btn-lib-saved-retry"
                className="axo-global-error-btn axo-global-error-btn-primary"
                onClick={() => void fetchSavedLibrary()}
              >
                Thử lại
              </button>
            </div>
          ) : savedStatus === "error" ? (
            <div className="lib-saved-state-box" id="library-saved-error" role="alert">
              <span className="axo-local-error-icon" aria-hidden="true">
                <IconLibrary size={28} strokeWidth={1.65} />
              </span>
              <h2 className="lib-saved-state-title">Không thể tải thư viện</h2>
              <p className="lib-saved-state-desc">
                {savedErrorMessage ?? "Đã xảy ra sự cố khi tải thư viện mô phỏng."}
              </p>
              <button
                type="button"
                id="btn-lib-saved-retry"
                className="axo-global-error-btn axo-global-error-btn-primary"
                onClick={() => void fetchSavedLibrary()}
              >
                Thử lại
              </button>
            </div>
          ) : savedItems.length === 0 ? (
            <div className="lib-saved-state-box" id="library-saved-empty">
              <div className="lib-saved-state-icon" aria-hidden="true">
                <IconBookmarkAction />
              </div>
              <h2 className="lib-saved-state-title">Chưa có mô phỏng đã lưu</h2>
              <p className="lib-saved-state-desc">
                Lưu những mô phỏng bạn muốn xem lại và ôn tập.
              </p>
            </div>
          ) : filteredSavedItems.length === 0 ? (
            <div className="lib-empty-state" id="library-saved-search-empty">
              <p className="lib-empty-text">
                Không tìm thấy mô phỏng đã lưu nào khớp từ khóa &ldquo;{trimmedSavedQuery}&rdquo;.
              </p>
              <div className="lib-empty-actions">
                <button
                  type="button"
                  id="btn-lib-saved-clear-search"
                  className="lib-card-unsave-btn"
                  onClick={() => setSavedQuery("")}
                >
                  Xóa tìm kiếm
                </button>
              </div>
            </div>
          ) : (
            <div className="lib-cards-grid" id="library-saved-grid">
              {visibleSavedItems.map((item, idx) => {
                const isAvailable = item.availability === "available" && item.canOpen;
                const isBusy =
                  openingSavedId === item.id || Boolean(pendingLibraryKeys[`id:${item.id}`]);
                const sampleMeta =
                  isAvailable && item.sourceKind === "public_sample"
                    ? (item.sampleId ? sampleMetaById(item.sampleId) : null) ??
                      (item.sourceRef ? resolveSampleMetaByRouteToken(item.sourceRef) : null)
                    : null;
                const sourceLabel = !isAvailable
                  ? "Không khả dụng"
                  : item.sourceKind === "shared_link"
                    ? "Được chia sẻ"
                    : item.sourceKind === "public_sample"
                      ? sampleMeta
                        ? geometryShapeLabel(sampleMeta.id)
                        : "Bài mẫu"
                      : "Cá nhân";
                const descText = !isAvailable
                  ? item.availability === "revoked"
                    ? "Liên kết này không còn khả dụng."
                    : "Mô phỏng gốc không còn tồn tại."
                  : item.sourceKind === "shared_link"
                    ? "Mô phỏng chỉ xem được chia sẻ — mở lại các bước dựng 3D để ôn tập."
                    : item.sourceKind === "public_sample" && sampleMeta
                      ? problemTextForSample(sampleMeta.id) || sampleMeta.description || sampleMeta.title
                      : "Bài toán cá nhân đã lưu từ không gian làm việc của bạn.";
                const unavailableFootLabel = "Không còn khả dụng";

                return (
                  <article
                    key={item.id}
                    className={`lib-card lib-card-saved${!isAvailable ? " is-unavailable" : ""}`}
                    data-saved-id={item.id}
                    data-saved-kind={item.sourceKind}
                    data-saved-availability={item.availability}
                  >
                    {isAvailable && (
                      <button
                        type="button"
                        id={`btn-lib-open-${item.id}`}
                        className="lib-card-open-trigger"
                        aria-label={`Mở ${item.title}`}
                        disabled={isBusy}
                        onClick={() => void handleOpenSavedItem(item)}
                      />
                    )}
                    <div className="lib-card-thumb-wrap">
                      <SavedCardThumbnailSlot
                        item={item}
                        isAvailable={isAvailable}
                        sampleMeta={sampleMeta}
                        authUserId={authUser?.id ?? null}
                        storeHistory={storeHistory}
                        effectiveWorkspaceTabs={effectiveWorkspaceTabs}
                        sharedViewerRecord={sharedViewerRecord}
                      />
                      <button
                        type="button"
                        id={`btn-lib-unsave-${item.id}`}
                        className="lib-card-bookmark-btn"
                        title="Bỏ lưu"
                        aria-label={`Bỏ lưu ${item.title}`}
                        aria-pressed={true}
                        data-saved-bookmark=""
                        disabled={isBusy}
                        onClick={(e) => {
                          e.stopPropagation();
                          void handleUnsaveCard(
                            item,
                            idx,
                            filteredSavedItems,
                            e.detail === 0,
                          );
                        }}
                      >
                        <IconBookmarkAction saved={true} solid={true} />
                      </button>
                    </div>
                    <span className="lib-card-cat">{sourceLabel}</span>
                    <h3 className="lib-card-title">{item.title}</h3>
                    <p className="lib-card-desc">{descText}</p>
                    <div className="lib-card-foot">
                      {isAvailable ? (
                        <>
                          <span>
                            {item.stepCount > 0 ? `${item.stepCount} bước dựng 3D` : "Mô phỏng 3D"}
                          </span>
                          <span className="lib-card-open-cta">Mở →</span>
                        </>
                      ) : (
                        <span className="lib-card-unavailable-status">{unavailableFootLabel}</span>
                      )}
                    </div>
                  </article>
                );
              })}
            </div>
          )}
        </div>
      )}
    </div>
    </>
  );
}
