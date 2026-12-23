import type { ComponentType } from "react";
import type {
  AlternateRepresentationStatus,
  SimulationModule,
  VisualMode,
  WorkspaceProps,
} from "./types";

/**
 * Chọn renderer theo visual mode (M8) — DẪN XUẤT TỪ HỢP ĐỒNG MODULE, không
 * switch-case theo simulation_id (anti-pattern #2: cấm hard-code theo tên bài).
 *
 * Quy tắc:
 * - `renderers[mode]` nếu module khai; riêng "2d" mặc định là `Workspace`
 *   (mọi module hiện có tự động giữ nguyên hành vi — tương thích ngược).
 * - Một mode chỉ KHẢ DỤNG khi module vừa TUYÊN BỐ (`supportedVisualModes`)
 *   vừa CÓ renderer thật — thiếu một trong hai là không có toggle (không
 *   quảng bá affordance rỗng, cùng triết lý EditPolicy M7.14D.1).
 *
 * visualMode là TRẠNG THÁI TRÌNH BÀY (presentation), sống ở store cạnh
 * leftOpen/rightOpen — không bao giờ nằm trong engine state hay SimulationSpec,
 * không do LLM chọn. Đổi mode chỉ đổi component vẽ, không đụng state/timeline.
 */

export function rendererFor<C, S>(
  module: SimulationModule<C, S>,
  mode: VisualMode,
): ComponentType<WorkspaceProps<C, S>> | undefined {
  const declared = module.renderers?.[mode];
  if (declared) return declared;
  return mode === "2d" ? module.Workspace : undefined;
}

/** Các mode thật sự dùng được của module — nguồn duy nhất cho UI toggle. */
export function availableVisualModes<C, S>(module: SimulationModule<C, S>): VisualMode[] {
  const seen = new Set<VisualMode>();
  const out: VisualMode[] = [];
  for (const mode of module.supportedVisualModes) {
    if (!seen.has(mode) && rendererFor(module, mode) !== undefined) {
      seen.add(mode);
      out.push(mode);
    }
  }
  return out;
}

/* ── W4B-2V: CHẾ ĐỘ HỖ TRỢ ≠ BIỂU DIỄN CHÍNH CỦA HỌC SINH ───────────────────
 *
 * Sai lầm đang sửa: hễ một target có hai renderer là UI bày `[2D] [3D]`. Đó là
 * đem một CHI TIẾT CÀI ĐẶT lên làm QUYẾT ĐỊNH CỦA HỌC SINH — mà học sinh chưa
 * hiểu cơ chế thì lấy gì để chọn? Hệ phải tự quyết biểu diễn chính.
 *
 * Công tắc đổi cách xem chỉ được bày khi biểu diễn thay thế có LÝ DO SƯ PHẠM
 * riêng, không phải khi nó *tồn tại*.
 */

/** Biểu diễn học sinh thấy ở luồng bình thường. Khai thiếu ⇒ suy an toàn. */
export function primaryRepresentationOf<C, S>(module: SimulationModule<C, S>): VisualMode {
  const declared = module.representation?.primary;
  const modes = availableVisualModes(module);
  // Khai một mode không dựng được thì lời khai đó vô nghĩa — rơi về mode thật.
  if (declared && modes.includes(declared)) return declared;
  return modes[0] ?? "2d";
}

/** Vị thế của biểu diễn thay thế. Một mode ⇒ không có gì để thay thế. */
export function alternateStatusOf<C, S>(
  module: SimulationModule<C, S>,
): AlternateRepresentationStatus {
  if (availableVisualModes(module).length < 2) return "NO_ALTERNATE_NEEDED";
  return module.representation?.alternate ?? "NO_ALTERNATE_NEEDED";
}

/**
 * Các mode ĐƯỢC BÀY CHO HỌC SINH — nguồn duy nhất cho công tắc đổi cách xem.
 *
 * Rỗng ⇒ không dựng công tắc. Khác hẳn `availableVisualModes` (năng lực kỹ
 * thuật): một target có thể dựng được 3D mà vẫn không bày nó ra.
 */
export function learnerFacingModes<C, S>(module: SimulationModule<C, S>): VisualMode[] {
  return alternateStatusOf(module) === "NO_ALTERNATE_NEEDED"
    ? []
    : availableVisualModes(module);
}

/**
 * Mode hiệu lực khi render.
 *
 * W4B-2V: chỗ rơi về KHÔNG còn là hằng số `"2d"` mà là **biểu diễn chính** của
 * chính module. Trước đây một target có primary = 3D vẫn mở ra ở 2D vì store
 * khởi tạo `visualMode: "2d"` — tức lời khai vị thế biểu diễn bị vô hiệu ngay
 * ở lần render đầu. Lựa chọn của học sinh vẫn thắng khi module đáp ứng được.
 */
export function effectiveVisualMode<C, S>(
  module: SimulationModule<C, S>,
  requested: VisualMode,
): VisualMode {
  const modes = availableVisualModes(module);
  if (modes.includes(requested) && learnerFacingModes(module).length > 0) return requested;
  return primaryRepresentationOf(module);
}
