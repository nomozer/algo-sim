import { useEffect, useMemo, useRef, useState } from "react";
import { createPortal } from "react-dom";
import type { HybridPreviewView } from "../simulations/domains/geometry/hybrid-preview-adapter";
import type {
  RouteDSimulationSummary,
  Scene3D,
} from "../simulations/domains/geometry/scene3d-model";
import type { SceneCameraPose } from "../simulations/domains/geometry/scene3d-view";
import { publicSampleThumbnailUrl } from "../simulations/domains/geometry/thumbnail/sample-thumbnail-assets";
import { useAuthStore } from "../state/auth";
import { triggerAuthRouteRedirect } from "../state/auth-navigation-context";
import {
  buildClientSnapshotPayload,
  buildPublicLibraryShareUrl,
  buildShareLinkUrl,
  buildShareSourceKey,
  createSimulationShare,
  type ShareApiErrorKind,
} from "../state/sharing";
import { IconCheck, IconClose, IconCopy, IconLibrary, IconShare2 } from "./icons";

export interface ShareSimulationDialogProps {
  readonly open: boolean;
  readonly openedByKeyboard?: boolean;
  readonly onClose: () => void;
  readonly returnFocusEl?: HTMLButtonElement | null;
  readonly title: string;
  readonly problemStatement: string;
  readonly scene: Scene3D;
  readonly hybrid?: HybridPreviewView | null;
  readonly routeDSimulation?: RouteDSimulationSummary | null;
  readonly activeSampleId: string | null;
  readonly activeHistoryId: string | null;
  readonly hasActiveEditedScene: boolean;
  readonly editSessionId: string | null;
  readonly editVersion?: number;
  readonly stepOverrides?: Record<string, string>;
  readonly currentStepIndex: number;
  readonly displayedStepCount?: number;
  readonly cameraPose: SceneCameraPose | null;
  readonly readOnlyShared?: boolean;
  readonly sharedShareId?: string | null;
  readonly portalToBody?: boolean;
}

function computeSceneRevisionSignature(scene: Scene3D): string {
  const payload = JSON.stringify({
    objects: scene.objects?.map((o) => ({
      id: o.id,
      type: o.type,
      label: o.label,
      render: o.render,
      xyz: (o as { xyz?: unknown }).xyz ?? null,
    })) ?? [],
    eventsCount: scene.events?.length ?? 0,
    stepsCount: scene.formation?.steps?.length ?? 0,
  });
  let h = 2166136261;
  for (let i = 0; i < payload.length; i += 1) {
    h ^= payload.charCodeAt(i);
    h = Math.imul(h, 16777619);
  }
  return (h >>> 0).toString(36);
}

async function copyShareUrlWithFallback(
  url: string,
  inputEl: HTMLInputElement | null,
): Promise<{ status: "copied" | "manual"; message: string }> {
  if (typeof navigator !== "undefined" && navigator.clipboard?.writeText) {
    try {
      await navigator.clipboard.writeText(url);
      return { status: "copied", message: "Đã sao chép liên kết chia sẻ." };
    } catch {
      /* fallback below */
    }
  }
  if (inputEl) {
    try {
      inputEl.focus();
      inputEl.select();
    } catch {
      /* ignore focus error */
    }
  }
  return {
    status: "manual",
    message:
      "Không thể tự động truy cập bộ nhớ tạm — hãy sao chép thủ công liên kết đã được chọn bên trên.",
  };
}

export function ShareSimulationDialog({
  open,
  openedByKeyboard = false,
  onClose,
  returnFocusEl,
  title,
  problemStatement,
  scene,
  hybrid = null,
  routeDSimulation = null,
  activeSampleId,
  activeHistoryId,
  hasActiveEditedScene,
  editSessionId,
  editVersion,
  stepOverrides,
  currentStepIndex,
  displayedStepCount,
  cameraPose,
  readOnlyShared = false,
  sharedShareId = null,
  portalToBody,
}: ShareSimulationDialogProps) {
  const authUser = useAuthStore((s) => s.user);

  const isPublicLibraryDirect = Boolean(
    !readOnlyShared && activeSampleId && !hasActiveEditedScene,
  );
  const publicLibraryUrl = useMemo(
    () => (activeSampleId ? buildPublicLibraryShareUrl(activeSampleId) : ""),
    [activeSampleId],
  );
  const readonlySharedUrl = useMemo(
    () => (sharedShareId ? buildShareLinkUrl(sharedShareId) : ""),
    [sharedShareId],
  );
  const sourceKey = useMemo(
    () =>
      buildShareSourceKey({
        activeSampleId,
        activeHistoryId,
        hasActiveEditedScene,
        editVersion,
        title,
        problemStatement,
      }),
    [activeSampleId, activeHistoryId, hasActiveEditedScene, editVersion, title, problemStatement],
  );

  const roundedCamKey = cameraPose
    ? `${cameraPose.position.map((v) => Number(v.toFixed(3))).join(",")}|${cameraPose.target.map((v) => Number(v.toFixed(3))).join(",")}`
    : "";
  const sceneSignature = useMemo(() => computeSceneRevisionSignature(scene), [scene]);
  const overridesKey = useMemo(
    () => (stepOverrides ? JSON.stringify(stepOverrides) : ""),
    [stepOverrides],
  );
  const subjectRevisionKey = useMemo(
    () =>
      [
        authUser?.id ?? "guest",
        sourceKey,
        activeSampleId ?? "",
        activeHistoryId ?? "",
        hasActiveEditedScene ? "1" : "0",
        editVersion ?? 0,
        title.trim(),
        problemStatement.trim(),
        currentStepIndex,
        roundedCamKey,
        sceneSignature,
        overridesKey,
      ].join("::"),
    [
      authUser?.id,
      sourceKey,
      activeSampleId,
      activeHistoryId,
      hasActiveEditedScene,
      editVersion,
      title,
      problemStatement,
      currentStepIndex,
      roundedCamKey,
      sceneSignature,
      overridesKey,
    ],
  );

  const staticThumbUrl = publicSampleThumbnailUrl(isPublicLibraryDirect ? activeSampleId : null);
  const [thumbImgError, setThumbImgError] = useState(false);
  useEffect(() => {
    setThumbImgError(false);
  }, [staticThumbUrl]);

  const [createdShare, setCreatedShare] = useState<{
    readonly key: string;
    readonly url: string;
  } | null>(null);
  const [mutating, setMutating] = useState(false);
  const [copyState, setCopyState] = useState<"idle" | "copied">("idle");
  const [manualCopyNote, setManualCopyNote] = useState<string | null>(null);
  const [errorState, setErrorState] = useState<{
    readonly kind: ShareApiErrorKind;
    readonly message: string;
  } | null>(null);

  const dialogRef = useRef<HTMLDivElement>(null);
  const closeBtnRef = useRef<HTMLButtonElement>(null);
  const linkInputRef = useRef<HTMLInputElement>(null);
  const reqSeqRef = useRef(0);
  const inFlightCopyRef = useRef(false);
  const copyTimerRef = useRef<number | null>(null);
  const activeUserIdRef = useRef<number | null>(authUser?.id ?? null);
  activeUserIdRef.current = authUser?.id ?? null;

  const clearCopyTimer = () => {
    if (copyTimerRef.current !== null && typeof window !== "undefined") {
      window.clearTimeout(copyTimerRef.current);
      copyTimerRef.current = null;
    }
  };

  const resetDialogEphemeralState = () => {
    clearCopyTimer();
    reqSeqRef.current += 1;
    inFlightCopyRef.current = false;
    setMutating(false);
    setCopyState("idle");
    setManualCopyNote(null);
    setErrorState(null);
    setCreatedShare(null);
  };

  const handleClose = (restoreKeyboardFocus = false) => {
    resetDialogEphemeralState();
    onClose();
    if (restoreKeyboardFocus && returnFocusEl) {
      requestAnimationFrame(() => returnFocusEl.focus());
    }
  };

  useEffect(() => () => clearCopyTimer(), []);

  useEffect(() => {
    if (!open) {
      resetDialogEphemeralState();
      return;
    }
    if (openedByKeyboard) {
      requestAnimationFrame(() => closeBtnRef.current?.focus());
    } else {
      requestAnimationFrame(() => dialogRef.current?.focus());
    }
  }, [open, openedByKeyboard]);

  useEffect(() => {
    clearCopyTimer();
    reqSeqRef.current += 1;
    inFlightCopyRef.current = false;
    setMutating(false);
    setCopyState("idle");
    setManualCopyNote(null);
    setErrorState(null);
    setCreatedShare((cur) => (cur && cur.key === subjectRevisionKey ? cur : null));
  }, [subjectRevisionKey]);

  useEffect(() => {
    if (!open || typeof window === "undefined") return;
    const onKeyDown = (e: KeyboardEvent) => {
      if (e.key === "Escape") {
        e.preventDefault();
        e.stopPropagation();
        handleClose(true);
        return;
      }
      if (e.key === "Tab" && dialogRef.current) {
        const focusables = Array.from(
          dialogRef.current.querySelectorAll<HTMLElement>(
            'button:not([disabled]), input:not([disabled]), a[href], [tabindex]:not([tabindex="-1"])',
          ),
        );
        if (focusables.length === 0) return;
        const first = focusables[0];
        const last = focusables[focusables.length - 1];
        if (e.shiftKey) {
          if (document.activeElement === first || !dialogRef.current.contains(document.activeElement)) {
            e.preventDefault();
            last.focus();
          }
        } else if (document.activeElement === last || !dialogRef.current.contains(document.activeElement)) {
          e.preventDefault();
          first.focus();
        }
      }
    };
    window.addEventListener("keydown", onKeyDown);
    return () => window.removeEventListener("keydown", onKeyDown);
  }, [open]);

  if (!open) return null;

  const isGuestBlocked = !readOnlyShared && !isPublicLibraryDirect && !authUser;
  const resolvedPersonalUrl =
    createdShare && createdShare.key === subjectRevisionKey ? createdShare.url : "";
  const displayedUrl =
    readOnlyShared && sharedShareId
      ? readonlySharedUrl
      : isPublicLibraryDirect
        ? publicLibraryUrl
        : resolvedPersonalUrl;

  const applyCopyToClipboard = async (urlToCopy: string) => {
    clearCopyTimer();
    const copyRes = await copyShareUrlWithFallback(urlToCopy, linkInputRef.current);
    if (copyRes.status === "copied") {
      setManualCopyNote(null);
      setCopyState("copied");
      if (typeof window !== "undefined") {
        copyTimerRef.current = window.setTimeout(() => {
          copyTimerRef.current = null;
          setCopyState("idle");
        }, 2000);
      }
    } else {
      setCopyState("idle");
      setManualCopyNote(copyRes.message);
    }
  };

  const handlePrimaryCopyClick = async () => {
    if (inFlightCopyRef.current || mutating) return;

    if (readOnlyShared && sharedShareId) {
      await applyCopyToClipboard(readonlySharedUrl);
      return;
    }
    if (isPublicLibraryDirect && activeSampleId) {
      await applyCopyToClipboard(publicLibraryUrl);
      return;
    }
    if (!authUser) return;

    if (resolvedPersonalUrl) {
      await applyCopyToClipboard(resolvedPersonalUrl);
      return;
    }

    inFlightCopyRef.current = true;
    const seq = ++reqSeqRef.current;
    const startUserId = authUser.id;
    const startKey = subjectRevisionKey;
    setMutating(true);
    setErrorState(null);
    setManualCopyNote(null);

    try {
      const snapshot = buildClientSnapshotPayload({
        title,
        problemStatement,
        scene3d: scene,
        stepCount: displayedStepCount,
        hybridView: hybrid,
        routeDSimulation,
        stepOverrides,
        stepIndex: currentStepIndex,
        cameraPose,
        sourceSampleId: activeSampleId,
      });
      const res = await createSimulationShare({
        sourceKey,
        sourceHistoryKey: activeHistoryId,
        sourceSampleId: activeSampleId,
        editSessionId: hasActiveEditedScene ? editSessionId : null,
        snapshot,
      });
      if (seq !== reqSeqRef.current || activeUserIdRef.current !== startUserId) {
        return;
      }
      if (!res.ok || !res.data.shareId) {
        setErrorState({
          kind: res.ok ? "http_error" : res.kind,
          message: res.ok
            ? "Không thể tạo liên kết chia sẻ lúc này. Vui lòng thử lại."
            : res.message,
        });
        return;
      }
      const nextUrl = buildShareLinkUrl(res.data.shareId);
      setCreatedShare({ key: startKey, url: nextUrl });
      await applyCopyToClipboard(nextUrl);
    } finally {
      inFlightCopyRef.current = false;
      if (seq === reqSeqRef.current) {
        setMutating(false);
      }
    }
  };

  const displayTitle = title.trim() || "Mô phỏng hình học 3D";
  const shouldPortal =
    typeof document !== "undefined" && (portalToBody ?? !document.fullscreenElement);

  const dialogTree = (
    <div
      className={`ws-share-dialog-backdrop${shouldPortal ? " is-portal-fixed" : ""}`}
      id="ws-share-dialog-backdrop"
      data-che-khung=""
      onClick={(e) => {
        if (e.target === e.currentTarget) handleClose(false);
      }}
    >
      <div
        ref={dialogRef}
        id="ws-share-dialog"
        className="ws-share-dialog"
        role="dialog"
        aria-modal="true"
        aria-labelledby="ws-share-dialog-title"
        tabIndex={-1}
      >
        <div className="ws-share-dialog-head">
          <div className="ws-share-dialog-title-wrap">
            <span className="ws-share-dialog-icon" aria-hidden="true">
              <IconShare2 size={17} strokeWidth={1.9} />
            </span>
            <h2 id="ws-share-dialog-title" className="ws-share-dialog-title">
              Chia sẻ mô phỏng
            </h2>
          </div>
          <button
            ref={closeBtnRef}
            type="button"
            id="btn-share-dialog-close"
            className="ws-share-dialog-close"
            aria-label="Đóng hộp thoại chia sẻ"
            onClick={(e) => handleClose(e.detail === 0)}
          >
            <IconClose size={16} strokeWidth={1.9} />
          </button>
        </div>

        <div className="ws-share-summary">
          <div className="ws-share-thumb" aria-hidden="true">
            {staticThumbUrl && !thumbImgError ? (
              <img
                className="ws-share-thumb-img"
                src={staticThumbUrl}
                alt=""
                decoding="async"
                onError={() => setThumbImgError(true)}
              />
            ) : (
              <IconLibrary size={20} strokeWidth={1.65} />
            )}
          </div>
          <p className="ws-share-summary-title">{displayTitle}</p>
        </div>

        <div className="ws-share-dialog-body">
          {isGuestBlocked ? (
            <>
              <p className="ws-share-status-desc">
                Đăng nhập để tạo liên kết chỉ xem cho mô phỏng cá nhân này và chia sẻ với người khác.
              </p>
              <div className="ws-share-actions-row">
                <button
                  type="button"
                  id="btn-share-open-auth-gate"
                  className="ws-share-primary-btn"
                  onClick={() => {
                    onClose();
                    triggerAuthRouteRedirect("login", { openShareDialog: true });
                  }}
                >
                  Đăng nhập để chia sẻ
                </button>
              </div>
            </>
          ) : (
            <>
              <p className="ws-share-status-desc" id="ws-share-privacy-note">
                {isPublicLibraryDirect
                  ? "Bất kỳ ai có liên kết đều có thể xem mô phỏng mẫu công khai này ở chế độ chỉ đọc."
                  : "Bất kỳ ai có liên kết đều có thể xem mô phỏng này ở chế độ chỉ đọc. Liên kết đã tạo không thu hồi từ giao diện."}
              </p>

              <div className="ws-share-link-row">
                <input
                  ref={linkInputRef}
                  id="ws-share-link-input"
                  className="ws-share-link-input"
                  type="text"
                  readOnly
                  aria-label="Liên kết chia sẻ mô phỏng"
                  value={displayedUrl}
                  placeholder="Liên kết sẽ được tạo khi bạn sao chép"
                  onFocus={(e) => {
                    if (e.currentTarget.value) e.currentTarget.select();
                  }}
                  onClick={(e) => {
                    if (e.currentTarget.value) e.currentTarget.select();
                  }}
                />
                <button
                  type="button"
                  id="btn-share-copy-link"
                  className={`ws-share-primary-btn ws-share-copy-btn${copyState === "copied" ? " is-copied" : ""}`}
                  disabled={mutating}
                  onClick={() => void handlePrimaryCopyClick()}
                >
                  <span className="ws-share-copy-label-stack">
                    <span className="ws-share-copy-sizer" aria-hidden="true">
                      <IconCopy size={15} />
                      <span>Sao chép liên kết</span>
                    </span>
                    <span className="ws-share-copy-visible">
                      {copyState === "copied" ? <IconCheck size={15} /> : <IconCopy size={15} />}
                      <span>
                        {mutating
                          ? "Đang tạo..."
                          : copyState === "copied"
                            ? "Đã sao chép"
                            : "Sao chép liên kết"}
                      </span>
                    </span>
                  </span>
                </button>
              </div>

              <span className="ws-share-sr-live" role="status" aria-live="polite">
                {copyState === "copied" ? "Đã sao chép liên kết" : ""}
              </span>

              {manualCopyNote && (
                <p
                  id="ws-share-feedback"
                  className="ws-share-feedback-note"
                  role="status"
                  aria-live="polite"
                >
                  {manualCopyNote}
                </p>
              )}

              {errorState && (
                <>
                  <p
                    id="ws-share-feedback"
                    className="ws-share-feedback-note is-error"
                    role="alert"
                  >
                    {errorState.message}
                  </p>
                  {errorState.kind === "unauthorized" && (
                    <div className="ws-share-actions-row">
                      <button
                        type="button"
                        id="btn-share-relogin"
                        className="ws-share-primary-btn"
                        onClick={() => {
                          onClose();
                          triggerAuthRouteRedirect("login", { openShareDialog: true });
                        }}
                      >
                        Đăng nhập lại
                      </button>
                    </div>
                  )}
                </>
              )}
            </>
          )}
        </div>
      </div>
    </div>
  );

  if (shouldPortal) {
    return createPortal(dialogTree, document.body);
  }
  return dialogTree;
}
