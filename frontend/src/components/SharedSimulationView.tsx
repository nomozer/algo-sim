import { useEffect } from "react";
import { normalizeCylinderEnvelopeTitle } from "../simulations/domains/geometry/scene3d-validate";
import { useAppStore } from "../state/store";
import { AxoErrorExperience } from "./AxoErrorExperience";
import { AxoWorkspaceV62 } from "./SimulationWorkspace";

export function SharedSimulationView() {
  const status = useAppStore((s) => s.sharedViewerStatus);
  const record = useAppStore((s) => s.sharedViewerRecord);
  const errorMsg = useAppStore((s) => s.sharedViewerError);
  const activeShareId = useAppStore((s) => s.activeShareId);
  const openSharedSnapshot = useAppStore((s) => s.openSharedSnapshot);
  const hasInAppNavigation = useAppStore((s) => s.hasInAppNavigation);
  const escapeFromError = useAppStore((s) => s.escapeFromError);
  const goHome = useAppStore((s) => s.goHome);
  const openLibrary = useAppStore((s) => s.openLibrary);

  useEffect(() => {
    if (typeof document === "undefined") return undefined;
    let meta = document.querySelector<HTMLMetaElement>('meta[name="robots"]');
    const created = !meta;
    const prevContent = meta?.getAttribute("content") ?? null;
    if (!meta) {
      meta = document.createElement("meta");
      meta.setAttribute("name", "robots");
      document.head.appendChild(meta);
    }
    meta.setAttribute("content", "noindex, nofollow");
    return () => {
      if (!meta) return;
      if (created) {
        meta.remove();
      } else if (prevContent !== null) {
        meta.setAttribute("content", prevContent);
      } else {
        meta.removeAttribute("content");
      }
    };
  }, []);

  if (status === "idle" || status === "loading") {
    return (
      <div
        className="route-loading"
        id="ws-shared-loading"
        role="status"
        aria-live="polite"
        aria-label="Đang tải mô phỏng được chia sẻ"
      >
        <div className="route-loading-card">
          <span className="route-loading-dot" aria-hidden="true" />
          <span>Đang tải mô phỏng chia sẻ…</span>
        </div>
      </div>
    );
  }

  if (status !== "ready" || !record) {
    const errorKind =
      status === "unavailable"
        ? "network_failure"
        : status === "unsupported_schema" || status === "invalid_snapshot"
          ? "unsupported_simulation"
          : "not_found";

    const isUnavailableLink = status === "revoked" || status === "not_found";
    const title = isUnavailableLink
      ? "Liên kết này không còn khả dụng."
      : status === "unsupported_schema"
        ? "Phiên bản mô phỏng chia sẻ chưa tương thích"
        : status === "unavailable"
          ? "Chưa thể tải liên kết chia sẻ từ máy chủ"
          : "Dữ liệu mô phỏng chia sẻ không hợp lệ";

    const detail = isUnavailableLink
      ? "Liên kết mô phỏng không tồn tại hoặc không còn khả dụng."
      : errorMsg ?? "Không thể mở mô phỏng được chia sẻ lúc này.";

    return (
      <AxoErrorExperience
        kind={errorKind}
        variant="page"
        title={title}
        detail={detail}
        hasBackHistory={hasInAppNavigation}
        onBack={() => escapeFromError()}
        onGoHome={() => goHome()}
        onOpenLibrary={() => openLibrary()}
        onSecondaryRetry={
          status === "unavailable" && activeShareId
            ? () => void openSharedSnapshot(activeShareId, { replaceHistory: true })
            : undefined
        }
      />
    );
  }

  const snap = record.snapshot;
  const stepIdx = snap.presentation?.stepIndex;
  const initialPedStepIdx =
    typeof stepIdx === "number" && Number.isInteger(stepIdx) && stepIdx >= 0 ? stepIdx : null;

  return (
    <AxoWorkspaceV62
      scene={snap.scene3d}
      de={snap.problemStatement}
      deSource={snap.problemStatement.trim() ? "learner" : "missing"}
      tieuDe={normalizeCylinderEnvelopeTitle(
        snap.title || record.title,
        snap.scene3d,
        snap.problemStatement,
      )}
      hybrid={snap.hybridView ?? null}
      routeDSimulation={snap.routeDSimulation ?? null}
      alternativePlans={snap.alternativePlans ?? null}
      initialPedagogicalStepIndex={initialPedStepIdx}
      readOnlyShared={true}
      sharedMeta={{
        shareId: record.shareId,
        stepOverrides: snap.stepOverrides,
        cameraPose: snap.presentation?.cameraPose ?? null,
      }}
    />
  );
}
