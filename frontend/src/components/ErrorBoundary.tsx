import { Component, type ErrorInfo, type ReactNode } from "react";

/**
 * CHẶN NGOẠI LỆ BẤT NGỜ — phòng thủ theo chiều sâu, không phải vá một lỗ đang chảy.
 *
 * ─── VÌ SAO CẦN, DÙ CHƯA CÓ LỖI NÀO ĐO ĐƯỢC ──────────────────────────────
 *
 * Trước bản này kho **không có một error boundary nào**, nên cả năm miền —
 * `HOME`, `WORKSPACE`, `SCENE3D`, `INSPECTOR`, `PLAYBACK` — chung **một số
 * phận**: một lần ném ở bất kỳ đâu là React gỡ trọn cây và người dùng nhìn một
 * trang trắng, không còn cả thanh điều hướng để đi tiếp.
 *
 * Bốn dạng envelope hỏng đã đo đều đi qua êm (`certify-refusal-surface` 21/21),
 * nên đây **không** phải bản vá cho một lỗi đang xảy ra. Nó là lưới cuối cho
 * lớp lỗi mà không phép kiểm dữ liệu nào bắt được: một bất biến bị phá trong
 * lúc dựng hình.
 *
 * ─── ĐIỀU NÓ KHÔNG BẮT — PHẢI NÓI RA ────────────────────────────────────
 *
 * React error boundary bắt ngoại lệ trong **render**, **lifecycle** và
 * **constructor** của cây con. Nó **KHÔNG** bắt:
 *
 *   · ngoại lệ trong trình xử lý sự kiện (`onClick`…);
 *   · promise bị từ chối mà không ai bắt;
 *   · `setTimeout` / `requestAnimationFrame` — kể cả vòng vẽ của Three.js;
 *   · lỗi ném từ chính fallback này.
 *
 * Nói *"đã chặn mọi lỗi frontend"* sau khi thêm boundary là sai.
 * `docs/REACT_ERROR_BOUNDARY_HARDENING.md` phân loại từng lớp còn hở.
 *
 * ─── LỖI MIỀN KHÔNG ĐI QUA ĐÂY ──────────────────────────────────────────
 *
 * Đề ngoài phạm vi, xuất xứ không đủ, chương trình không dựng được — tất cả là
 * **kết quả hợp lệ của sản phẩm**, có bề mặt từ chối riêng và **không ném**.
 * Chúng phải tiếp tục không chạm tới component này; định tuyến một lời từ chối
 * qua `throw` để boundary lo là biến một câu trả lời thành một sự cố.
 */

interface Props {
  children: ReactNode;
  /**
   * Đổi giá trị này ⇒ **quên lỗi cũ và dựng lại**.
   *
   * Không có nó thì `hasError` dính vĩnh viễn: người dùng mở một bài khác,
   * cây con mới hoàn toàn, nhưng boundary vẫn nhớ lỗi của bài trước và tiếp
   * tục hiện fallback. Đây đúng lớp lỗi mà bản vá trạng thái-sót
   * (`Bước 10/6`) đã dạy một lần — trạng thái sống lâu hơn thứ sinh ra nó.
   */
  resetKey?: string;
  /** Nhãn miền, chỉ để ghi log — không hiện cho người học. */
  mien: string;
  /** Tín hiệu thông báo lên shell ngoài để khôi phục thanh điều hướng khi chế độ tập trung bị vỡ. */
  onCatch?: (loi: Error) => void;
  /** Tín hiệu thông báo lên shell ngoài khi boundary tự phục hồi (HMR) hoặc thử lại thành công. */
  onRecover?: () => void;
  /** Chạy trước mỗi lần tự phục hồi hoặc thử lại (vd: xoá cache lazy chunk lỗi). */
  onBeforeRetry?: () => void;
  /** Xác định lỗi có khả năng tự phục hồi hay không (mặc định true). */
  isRecoverable?: (loi: Error) => boolean;
  /** Số lần tự động thử khôi phục tối đa (mặc định 0 — tắt với boundary cấp trang). */
  autoRetryMax?: number;
  /** Độ trễ trước khi tự động thử khôi phục (ms). */
  autoRetryDelayMs?: number;
  /** Độ trễ trước khi hiện trạng thái đang khôi phục nhẹ (ms, mặc định 260ms). */
  recoveringIndicatorDelayMs?: number;
  /**
   * Giao diện thay thế. Nhận `thuLai` để dựng nút phục hồi.
   *
   * ⚠️ Fallback **không được đọc dữ liệu có thể đã gây ra lỗi** — không
   * `scene.objects`, không vật đang chọn, không khung hiện tại. Nó dựng từ chữ
   * tĩnh và một callback, nếu không thì lỗi lặp vô hạn ngay trong lưới cuối.
   */
  fallback: (
    thuLai: () => void,
    meta: {
      readonly canRetry: boolean;
      readonly retryCount: number;
      readonly isAutoRetrying: boolean;
      readonly showRecoveringIndicator: boolean;
    },
  ) => ReactNode;
}

interface State {
  hong: boolean;
  /** Khoá đã thấy ở lần dựng trước — để phát hiện đổi bài. */
  khoa?: string;
  /** Số lần đã thử phục hồi thủ công trên cùng một `resetKey` (có trần để chống vòng lặp crash). */
  soLanThuLai?: number;
  /** Số lần đã tự phục hồi theo tín hiệu cập nhật mã (Vite HMR) trên cùng một `resetKey`. */
  hmrEpoch?: number;
  /** Chỉ bật khi quá trình tự khôi phục vượt ngưỡng trễ cho phép. */
  hienDangKhoiPhuc?: boolean;
}

export interface ErrorBoundaryRecoverySignal {
  readonly kind: "hmr_update" | "route_change";
  readonly isDocumentHidden?: boolean;
  readonly nextResetKey?: string;
}

const MAX_HMR_AUTO_RECOVERIES = 2;

export class ErrorBoundary extends Component<Props, State> {
  state: State = { hong: false, soLanThuLai: 0, hmrEpoch: 0 };
  private _mounted = false;
  private _autoRetryTimer: ReturnType<typeof setTimeout> | null = null;
  private _recoveringTimer: ReturnType<typeof setTimeout> | null = null;
  private _lastError: Error | null = null;

  private _clearAutoRetryTimer(): void {
    if (this._autoRetryTimer !== null) {
      clearTimeout(this._autoRetryTimer);
      this._autoRetryTimer = null;
    }
  }

  private _clearRecoveringTimer(): void {
    if (this._recoveringTimer !== null) {
      clearTimeout(this._recoveringTimer);
      this._recoveringTimer = null;
    }
  }

  private readonly _onViteAfterUpdate = (): void => {
    if (!this._mounted) return;
    const hidden = typeof document !== "undefined" && document.visibilityState === "hidden";
    const next = ErrorBoundary.deriveRecoveryFromSignal(this.state, {
      kind: "hmr_update",
      isDocumentHidden: hidden,
    });
    if (next) {
      this.setState(next, () => {
        this.props.onRecover?.();
      });
    }
  };

  static getDerivedStateFromError(): Partial<State> {
    return { hong: true };
  }

  /**
   * ĐỔI KHOÁ ⇒ QUÊN LỖI, và làm ở đây chứ không ở `componentDidUpdate`:
   * `getDerivedStateFromProps` chạy **trước** khi dựng lại, nên cây con mới
   * không bao giờ bị fallback của bài cũ chặn mất một nhịp.
   */
  static getDerivedStateFromProps(p: Props, s: State): Partial<State> | null {
    if (p.resetKey !== s.khoa) {
      return { hong: false, khoa: p.resetKey, soLanThuLai: 0, hmrEpoch: 0 };
    }
    return null;
  }

  /**
   * Chuyển trạng thái phục hồi có điều kiện (tín hiệu HMR trong dev hoặc đổi đường dẫn hợp lệ):
   * - Không bao giờ chạy khi tab đang ẩn (`isDocumentHidden === true`).
   * - Giới hạn nghiêm ngặt `MAX_HMR_AUTO_RECOVERIES` trên cùng một `resetKey` để tránh vòng lặp remount vô hạn.
   */
  static deriveRecoveryFromSignal(
    current: State,
    signal: ErrorBoundaryRecoverySignal,
  ): State | null {
    if (!current.hong) return null;
    if (signal.isDocumentHidden) return null;
    if (signal.kind === "route_change") {
      if (signal.nextResetKey !== undefined && signal.nextResetKey !== current.khoa) {
        return {
          ...current,
          hong: false,
          khoa: signal.nextResetKey,
          soLanThuLai: 0,
          hmrEpoch: 0,
        };
      }
      return null;
    }
    if (signal.kind === "hmr_update") {
      const hmrCount = current.hmrEpoch ?? 0;
      if (hmrCount >= MAX_HMR_AUTO_RECOVERIES) return null;
      return {
        ...current,
        hong: false,
        hmrEpoch: hmrCount + 1,
      };
    }
    return null;
  }

  override componentDidMount(): void {
    this._mounted = true;
    const hot = (import.meta as unknown as {
      hot?: {
        on?: (event: string, cb: () => void) => void;
      };
    }).hot;
    hot?.on?.("vite:afterUpdate", this._onViteAfterUpdate);
  }

  override componentDidUpdate(prevProps: Props): void {
    if (prevProps.resetKey !== this.props.resetKey || !this.state.hong) {
      this._clearAutoRetryTimer();
      this._clearRecoveringTimer();
      if (!this.state.hong && this.state.hienDangKhoiPhuc) {
        this.setState({ hienDangKhoiPhuc: false });
      }
    }
  }

  override componentWillUnmount(): void {
    this._mounted = false;
    this._clearAutoRetryTimer();
    this._clearRecoveringTimer();
    const hot = (import.meta as unknown as {
      hot?: {
        off?: (event: string, cb: () => void) => void;
      };
    }).hot;
    hot?.off?.("vite:afterUpdate", this._onViteAfterUpdate);
  }

  componentDidCatch(loi: Error, tin: ErrorInfo): void {
    this._lastError = loi;
    /* GIỮ QUAN SÁT ĐƯỢC. Nuốt im lặng thì boundary biến một trang trắng thành
     * một lỗi không ai biết — tệ hơn, vì trang trắng ít ra còn kêu.
     *
     * `console.error` chứ không phải một tầng telemetry: kho không có nơi thu
     * log, và dựng một cái chỉ cho chỗ này là thêm hạ tầng cho một dòng. Không
     * gửi gì ra ngoài. */
    // eslint-disable-next-line no-console
    console.error(`[ErrorBoundary:${this.props.mien}]`, loi, tin.componentStack);
    this.props.onCatch?.(loi);

    const autoRetryMax = this.props.autoRetryMax ?? 0;
    const retryCount = this.state.soLanThuLai ?? 0;
    const hidden = typeof document !== "undefined" && document.visibilityState === "hidden";
    const recoverable = this.props.isRecoverable ? this.props.isRecoverable(loi) : true;
    if (autoRetryMax > 0 && retryCount < autoRetryMax && recoverable && !hidden && this._autoRetryTimer === null) {
      const expectedKhoa = this.props.resetKey;
      const baseDelay = Math.max(0, this.props.autoRetryDelayMs ?? 180);
      const delay = retryCount > 0 ? Math.min(2000, baseDelay * Math.pow(2, retryCount)) : baseDelay;
      const indicatorDelay = Math.max(0, this.props.recoveringIndicatorDelayMs ?? 260);
      if (delay > indicatorDelay && this._recoveringTimer === null) {
        this._recoveringTimer = setTimeout(() => {
          this._recoveringTimer = null;
          if (this._mounted && this.state.hong && this.props.resetKey === expectedKhoa) {
            this.setState({ hienDangKhoiPhuc: true });
          }
        }, indicatorDelay);
      }
      this._autoRetryTimer = setTimeout(() => {
        this._autoRetryTimer = null;
        this._clearRecoveringTimer();
        const hiddenNow = typeof document !== "undefined" && document.visibilityState === "hidden";
        if (!this._mounted || !this.state.hong || this.props.resetKey !== expectedKhoa || hiddenNow) {
          return;
        }
        this.props.onBeforeRetry?.();
        this.setState(
          (prev) => ({
            hong: false,
            soLanThuLai: (prev.soLanThuLai ?? 0) + 1,
            hienDangKhoiPhuc: false,
          }),
          () => {
            this.props.onRecover?.();
          },
        );
      }, delay);
    }
  }

  render(): ReactNode {
    if (!this.state.hong) return this.props.children;
    const retryCount = this.state.soLanThuLai ?? 0;
    const maxAuto = this.props.autoRetryMax ?? 0;
    const recoverable = this._lastError && this.props.isRecoverable ? this.props.isRecoverable(this._lastError) : true;
    const canRetry = recoverable && retryCount < Math.max(1, maxAuto);
    const isAutoRetrying =
      recoverable &&
      maxAuto > 0 &&
      retryCount < maxAuto &&
      (typeof document === "undefined" || document.visibilityState !== "hidden");
    const showRecoveringIndicator = Boolean(isAutoRetrying && this.state.hienDangKhoiPhuc);
    return this.props.fallback(
      () => {
        this._clearAutoRetryTimer();
        this._clearRecoveringTimer();
        this.props.onBeforeRetry?.();
        this.setState({ hong: false, soLanThuLai: retryCount + 1, hienDangKhoiPhuc: false }, () => {
          this.props.onRecover?.();
        });
      },
      { canRetry, retryCount, isAutoRetrying, showRecoveringIndicator },
    );
  }
}

/**
 * Giao diện thay thế dùng chung — **chữ tĩnh và một nút**, không hơn.
 *
 * Không hiện vết ngăn xếp, không hiện tên component, không hiện định danh máy:
 * người học không đọc được chúng, và chúng là đúng loại chữ mà
 * `ui-hygiene` cấm lọt lên bề mặt. Người phát triển đọc chúng ở bảng điều
 * khiển, nơi `componentDidCatch` vừa ghi.
 */
export function ErrorFallback(
  { loiNhan, hanhDong, onHanhDong }: {
    loiNhan: string;
    hanhDong: string;
    onHanhDong: () => void;
  },
) {
  return (
    <div className="loi-chan" role="alert">
      <p className="loi-chan-nhan">{loiNhan}</p>
      <button type="button" className="btn-primary" onClick={onHanhDong}>
        {hanhDong}
      </button>
    </div>
  );
}
