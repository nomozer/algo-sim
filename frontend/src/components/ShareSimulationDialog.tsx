import { useEffect, useMemo, useRef, useState } from "react";
import type { HybridPreviewView } from "../simulations/domains/geometry/hybrid-preview-adapter";
import type {
  RouteDSimulationSummary,
  Scene3D,
} from "../simulations/domains/geometry/scene3d-model";
import type { SceneCameraPose } from "../simulations/domains/geometry/scene3d-view";
import { useAuthStore } from "../state/auth";
import { triggerAuthRouteRedirect } from "../state/auth-navigation-context";
import { usePersonalLibraryStore } from "../state/library";
import {
  buildClientSnapshotPayload,
  buildPublicLibraryShareUrl,
  buildShareLinkUrl,
  buildShareSourceKey,
  createSimulationShare,
  fetchShareState,
  revokeSimulationShare,
  type OwnerShareState,
} from "../state/sharing";
import { IconCheck, IconClose, IconCopy } from "./icons";
import { useToastStore } from "./TopNav";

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
  readonly stepOverrides?: Record<string, string>;
  readonly currentStepIndex: number;
  readonly displayedStepCount?: number;
  readonly cameraPose: SceneCameraPose | null;
  readonly readOnlyShared?: boolean;
  readonly sharedShareId?: string | null;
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
  stepOverrides,
  currentStepIndex,
  displayedStepCount,
  cameraPose,
  readOnlyShared = false,
  sharedShareId = null,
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
        title,
        problemStatement,
      }),
    [activeSampleId, activeHistoryId, hasActiveEditedScene, title, problemStatement],
  );

  const [loadingState, setLoadingState] = useState(false);
  const [mutating, setMutating] = useState(false);
  const [confirmingRevoke, setConfirmingRevoke] = useState(false);
  const [shareState, setShareState] = useState<OwnerShareState | null>(null);
  const [backendUnavailable, setBackendUnavailable] = useState<string | null>(null);
  const [feedback, setFeedback] = useState<{ kind: "info" | "error"; message: string } | null>(
    null,
  );
  const [copiedNow, setCopiedNow] = useState(false);

  const closeBtnRef = useRef<HTMLButtonElement>(null);
  const linkInputRef = useRef<HTMLInputElement>(null);
  const reqSeqRef = useRef(0);

  const handleClose = (restoreKeyboardFocus = false) => {
    setConfirmingRevoke(false);
    setFeedback(null);
    setCopiedNow(false);
    onClose();
    if (restoreKeyboardFocus && returnFocusEl) {
      requestAnimationFrame(() => returnFocusEl.focus());
    }
  };

  useEffect(() => {
    if (!open) {
      setConfirmingRevoke(false);
      setFeedback(null);
      setCopiedNow(false);
      return;
    }
    if (openedByKeyboard) {
      requestAnimationFrame(() => closeBtnRef.current?.focus());
    }

    if (readOnlyShared || isPublicLibraryDirect || !authUser) {
      setLoadingState(false);
      setBackendUnavailable(null);
      return;
    }

    const seq = ++reqSeqRef.current;
    setLoadingState(true);
    setBackendUnavailable(null);
    setFeedback(null);
    void fetchShareState(sourceKey).then((res) => {
      if (seq !== reqSeqRef.current) return;
      setLoadingState(false);
      if (res.ok) {
        setShareState(res.data);
        setBackendUnavailable(null);
      } else if (res.kind === "unavailable") {
        setShareState(null);
        setBackendUnavailable(res.message);
      } else {
        setShareState(null);
        setFeedback({ kind: "error", message: res.message });
      }
    });
  }, [open, readOnlyShared, isPublicLibraryDirect, authUser?.id, sourceKey]);

  if (!open) return null;

  const activeShareUrl = shareState?.shareId ? buildShareLinkUrl(shareState.shareId) : "";

  const handleCopy = async (urlToCopy: string) => {
    setCopiedNow(false);
    const res = await copyShareUrlWithFallback(urlToCopy, linkInputRef.current);
    if (res.status === "copied") {
      setCopiedNow(true);
      setFeedback({ kind: "info", message: res.message });
      useToastStore.getState().showToast({
        id: "ws-share-feedback",
        tone: "success",
        title: "Đã sao chép liên kết",
        durationMs: 3600,
      });
    } else {
      setCopiedNow(false);
      setFeedback({ kind: "info", message: res.message });
    }
  };

  const handleCreateShare = async () => {
    if (mutating || !authUser) return;
    setMutating(true);
    setFeedback(null);
    setCopiedNow(false);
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
      if (res.ok) {
        setShareState(res.data);
        setBackendUnavailable(null);
        setConfirmingRevoke(false);
        const createdUrl = res.data.shareId ? buildShareLinkUrl(res.data.shareId) : "";
        useToastStore.getState().showToast({
          id: "ws-share-feedback",
          tone: "success",
          title: "Đã bật chia sẻ mô phỏng",
          action: createdUrl
            ? {
                label: "Sao chép",
                onClick: () => {
                  void handleCopy(createdUrl);
                },
              }
            : undefined,
        });
      } else if (res.kind === "unavailable") {
        setBackendUnavailable(res.message);
      } else {
        setFeedback({ kind: "error", message: res.message });
      }
    } finally {
      setMutating(false);
    }
  };

  const handleConfirmRevoke = async () => {
    if (mutating || !shareState?.shareId) return;
    const targetShareId = shareState.shareId;
    setMutating(true);
    setFeedback(null);
    setCopiedNow(false);
    try {
      const res = await revokeSimulationShare(targetShareId);
      if (res.ok) {
        setShareState(res.data);
        setConfirmingRevoke(false);
        void usePersonalLibraryStore.getState().fetchSavedLibrary({ silent: true });
        setFeedback({
          kind: "info",
          message: "Đã thu hồi liên kết cũ. Liên kết trước đây không còn truy cập được.",
        });
        useToastStore.getState().showToast({
          id: "ws-share-feedback",
          tone: "info",
          title: "Đã tắt chia sẻ mô phỏng",
          durationMs: 3200,
        });
      } else {
        setFeedback({ kind: "error", message: res.message });
      }
    } finally {
      setMutating(false);
    }
  };

  return (
    <div
      className="ws-share-dialog-backdrop"
      id="ws-share-dialog-backdrop"
      data-che-khung=""
      onClick={(e) => {
        if (e.target === e.currentTarget) handleClose(false);
      }}
    >
      <div
        id="ws-share-dialog"
        className="ws-share-dialog"
        role="dialog"
        aria-modal="true"
        aria-labelledby="ws-share-dialog-title"
      >
        <div className="ws-share-dialog-head">
          <h2 id="ws-share-dialog-title" className="ws-share-dialog-title">
            Chia sẻ mô phỏng
          </h2>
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

        <div className="ws-share-dialog-body">
          {readOnlyShared && sharedShareId ? (
            <>
              <div className="ws-share-status-card">
                <span className="ws-share-status-badge">
                  Bất kỳ ai có liên kết · Chỉ xem
                </span>
                <p className="ws-share-status-desc">
                  Đây là bản mô phỏng chỉ xem được chia sẻ từ liên kết này.
                </p>
              </div>
              <div className="ws-share-link-row">
                <input
                  ref={linkInputRef}
                  id="ws-share-link-input"
                  className="ws-share-link-input"
                  type="text"
                  readOnly
                  aria-label="Liên kết chia sẻ mô phỏng"
                  value={readonlySharedUrl}
                  onFocus={(e) => e.currentTarget.select()}
                />
                <button
                  type="button"
                  id="btn-share-copy-link"
                  className="ws-share-primary-btn"
                  onClick={() => void handleCopy(readonlySharedUrl)}
                >
                  {copiedNow ? <IconCheck size={15} /> : <IconCopy size={15} />}
                  <span>Sao chép liên kết</span>
                </button>
              </div>
            </>
          ) : isPublicLibraryDirect ? (
            <>
              <div className="ws-share-status-card">
                <span className="ws-share-status-badge">
                  Bài mẫu công khai trong Thư viện · Chỉ xem
                </span>
                <p className="ws-share-status-desc">
                  Bài mô phỏng này đã công khai sẵn trong Thư viện 3D. Em có thể sao chép trực tiếp đường dẫn ổn định để chia sẻ.
                </p>
              </div>
              <div className="ws-share-link-row">
                <input
                  ref={linkInputRef}
                  id="ws-share-link-input"
                  className="ws-share-link-input"
                  type="text"
                  readOnly
                  aria-label="Liên kết bài mẫu trong Thư viện"
                  value={publicLibraryUrl}
                  onFocus={(e) => e.currentTarget.select()}
                />
                <button
                  type="button"
                  id="btn-share-copy-link"
                  className="ws-share-primary-btn"
                  onClick={() => void handleCopy(publicLibraryUrl)}
                >
                  {copiedNow ? <IconCheck size={15} /> : <IconCopy size={15} />}
                  <span>Sao chép liên kết</span>
                </button>
              </div>
            </>
          ) : !authUser ? (
            <>
              <div className="ws-share-status-card">
                <span className="ws-share-status-badge">Riêng tư</span>
                <p className="ws-share-status-desc">
                  Mô phỏng cá nhân mặc định là riêng tư. Đăng nhập để tạo liên kết chỉ xem có chủ sở hữu và có thể thu hồi bất kỳ lúc nào.
                </p>
              </div>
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
          ) : loadingState ? (
            <div className="ws-share-status-card" role="status" aria-live="polite">
              <span className="ws-share-status-badge">Đang kiểm tra trạng thái chia sẻ…</span>
              <p className="ws-share-status-desc">
                Hệ thống đang đồng bộ trạng thái từ máy chủ, chưa tự động tạo liên kết công khai.
              </p>
            </div>
          ) : backendUnavailable ? (
            <div className="ws-share-status-card" id="ws-share-unavailable-state">
              <span className="ws-share-status-badge">Chưa khả dụng trên môi trường này</span>
              <p className="ws-share-status-desc">{backendUnavailable}</p>
            </div>
          ) : shareState?.accessState === "public_link" && activeShareUrl ? (
            <>
              <div className="ws-share-status-card">
                <span className="ws-share-status-badge" id="ws-share-access-state">
                  Bất kỳ ai có liên kết
                </span>
                <p className="ws-share-status-desc">
                  Quyền: <strong>Chỉ xem</strong>. Người nhận chỉ có thể quan sát hình 3D và các bước dựng theo bản chụp tại thời điểm tạo liên kết.
                </p>
              </div>

              <div className="ws-share-link-row">
                <input
                  ref={linkInputRef}
                  id="ws-share-link-input"
                  className="ws-share-link-input"
                  type="text"
                  readOnly
                  aria-label="Liên kết chia sẻ chỉ xem"
                  value={activeShareUrl}
                  onFocus={(e) => e.currentTarget.select()}
                />
                <button
                  type="button"
                  id="btn-share-copy-link"
                  className="ws-share-primary-btn"
                  disabled={mutating}
                  onClick={() => void handleCopy(activeShareUrl)}
                >
                  {copiedNow ? <IconCheck size={15} /> : <IconCopy size={15} />}
                  <span>Sao chép liên kết</span>
                </button>
              </div>

              {!confirmingRevoke ? (
                <div className="ws-share-actions-row">
                  <button
                    type="button"
                    id="btn-share-revoke-init"
                    className="ws-share-danger-btn"
                    disabled={mutating}
                    onClick={() => setConfirmingRevoke(true)}
                  >
                    Thu hồi liên kết
                  </button>
                </div>
              ) : (
                <div className="ws-share-status-card" id="ws-share-revoke-confirm-box">
                  <p className="ws-share-status-desc">
                    Xác nhận thu hồi liên kết này? Đường dẫn hiện tại sẽ ngừng hoạt động ngay lập tức và không ảnh hưởng mô phỏng gốc của bạn.
                  </p>
                  <div className="ws-share-actions-row">
                    <button
                      type="button"
                      id="btn-share-revoke-cancel"
                      className="ws-share-secondary-btn"
                      disabled={mutating}
                      onClick={() => setConfirmingRevoke(false)}
                    >
                      Hủy
                    </button>
                    <button
                      type="button"
                      id="btn-share-revoke-confirm"
                      className="ws-share-danger-btn"
                      disabled={mutating}
                      onClick={() => void handleConfirmRevoke()}
                    >
                      {mutating ? "Đang thu hồi…" : "Xác nhận thu hồi"}
                    </button>
                  </div>
                </div>
              )}
            </>
          ) : (
            <>
              <div className="ws-share-status-card">
                <span className="ws-share-status-badge" id="ws-share-access-state">
                  Riêng tư
                </span>
                <p className="ws-share-status-desc">
                  Hiện chỉ bạn mới truy cập được mô phỏng này. Bật quyền chia sẻ để tạo liên kết cho phép <strong>bất kỳ ai có liên kết — chỉ xem</strong>.
                </p>
              </div>
              <div className="ws-share-actions-row">
                <button
                  type="button"
                  id="btn-share-create"
                  className="ws-share-primary-btn"
                  disabled={mutating}
                  onClick={() => void handleCreateShare()}
                >
                  {mutating ? "Đang tạo liên kết…" : "Bật chia sẻ · Tạo liên kết chỉ xem"}
                </button>
              </div>
            </>
          )}

          {feedback && (
            <p
              id="ws-share-feedback"
              className={`ws-share-feedback-note${feedback.kind === "error" ? " is-error" : ""}`}
              role="status"
              aria-live="polite"
            >
              {feedback.message}
            </p>
          )}
        </div>
      </div>
    </div>
  );
}
