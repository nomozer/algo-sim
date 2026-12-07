/**
 * ĐÍCH BẤM — to hơn thứ nhìn thấy, và **chỉ** để bấm.
 *
 * ─── VÌ SAO TÁCH KHỎI KÍCH THƯỚC NHÌN ───────────────────────────────────
 *
 * Demo tay đo bằng lưới 625 điểm ảnh: mặt trúng 26 lần, đường thẳng 10, đa
 * giác 7 — còn **điểm 0 và cạnh 0**. Cơ chế chọn không hỏng (đường thẳng `SA`
 * cũng là `THREE.Line` mà trúng 10 lần); cái hỏng là ĐÍCH BẤM: chấm đánh dấu
 * bán kính `0.09` và cạnh là nét 1px.
 *
 * Cách sửa sai sẽ là phóng to chấm cho dễ bấm. Nhưng chấm to thì hình xấu đi
 * và một điểm bắt đầu trông như một quả cầu — hệ đang dạy hình học, không
 * được đổi thứ học sinh NHÌN THẤY chỉ để chuột dễ hơn. Nên hai đại lượng tách
 * hẳn: **cỡ nhìn** giữ nguyên, **cỡ bấm** rộng ra và vô hình.
 *
 * ⚠️ Không đại lượng nào ở đây đi vào `GeometryState`, kernel, checker hay
 * phép đo. Chúng chỉ trả lời *"con trỏ có đủ gần vật này không"*.
 *
 * ─── VÌ SAO PHỤ THUỘC CAMERA ───────────────────────────────────────────
 *
 * `Raycaster` đo ngưỡng trong KHÔNG GIAN THẾ GIỚI, còn ngón tay người dùng đo
 * bằng ĐIỂM ẢNH. Một ngưỡng cố định vừa tay ở góc nhìn mặc định sẽ thành hạt
 * bụi khi phóng to và thành cả một vùng khi thu nhỏ. Nên ngưỡng dẫn từ khoảng
 * cách camera: xa thì rộng ra, gần thì hẹp lại, và vùng bấm theo điểm ảnh gần
 * như không đổi.
 */

/** Bán kính HÌNH HỌC của lưới chấm. Cỡ thật trên màn hình do `DAU_DINH_PX`
 *  quyết mỗi khung (w11) — hằng này chỉ còn là đơn vị gốc của phép co giãn. */
export const BAN_KINH_NHIN = 0.09;

/**
 * CHẤM ĐỈNH theo ĐIỂM ẢNH CSS (đường kính) — MỘT token cho mọi họ bài (w11,
 * review W10-H5: chấm hơi to). Bán kính thế giới cố định cho chấm to/nhỏ theo
 * cỡ hình và camera; token px thì đứng yên khi xoay, phóng và đổi màn hình.
 * Tính theo px CSS nên màn hình dày điểm (DPR 2) không làm chấm to ra.
 */
export const DAU_DINH_PX = { thuong: 6, hep: 7.5, chon: 9 } as const;
/** Khung hẹp hơn mức này dùng cỡ màn hình nhỏ — cùng mốc `48rem` của CSS. */
export const KHUNG_HEP_PX = 768;
/** Vùng bấm của điểm trên màn hình hẹp (bán kính px) — ngón tay, không chuột. */
export const DICH_DIEM_HEP_PX = 16;

export function coDauDinhPx(chon: boolean, rongKhungPx: number): number {
  if (chon) return DAU_DINH_PX.chon;
  return rongKhungPx < KHUNG_HEP_PX ? DAU_DINH_PX.hep : DAU_DINH_PX.thuong;
}

/** Bán kính VÙNG BẤM của điểm, px CSS — luôn rộng hơn chấm lớn nhất. */
export function banKinhBamPx(rongKhungPx: number): number {
  return rongKhungPx < KHUNG_HEP_PX ? DICH_DIEM_HEP_PX : DICH_DIEM_PX;
}

/** Đơn vị thế giới ứng với MỘT px CSS ở độ sâu `sau` của camera phối cảnh. */
export function donViMoiPx(sau: number, fovDo: number, caoKhungPx: number): number {
  return (2 * Math.max(sau, 1e-6) * Math.tan((fovDo * Math.PI) / 360)) / Math.max(caoKhungPx, 1);
}

/**
 * Vùng bấm quy ra ĐIỂM ẢNH, ở góc nhìn mặc định.
 *
 * `12px` cho điểm và `8px` cho cạnh — nằm trong khoảng mà một ngón tay hay
 * một con chuột với tay được, và vẫn đủ nhỏ để hai đỉnh cạnh nhau không nuốt
 * lẫn nhau. Không cố đúng từng điểm ảnh: `Raycaster` làm việc ở không gian
 * thế giới nên đây là phép quy đổi xấp xỉ, và nó chỉ cần đúng cỡ.
 */
export const DICH_DIEM_PX = 12;
export const DICH_CANH_PX = 10;

/**
 * Khoảng camera → thế giới, ở góc nhìn mặc định của khung hình học.
 *
 * `cam.position` khởi tạo ở `(6, 5, 8)` nhìn về gốc, tức `|cam| ≈ 11.2`, và
 * khung cao 549px với FOV 50°. Một điểm ảnh khi ấy ứng với khoảng
 * `2·|cam|·tan(25°) / 549 ≈ 0.019` đơn vị thế giới. Hằng số dưới đây là con
 * số ấy, viết ra để đọc lại được thay vì một số ma.
 */
export const DON_VI_MOI_PX = 0.019;

/**
 * Ngưỡng bấm theo khoảng cách camera — giữ vùng bấm gần như không đổi trên
 * màn hình khi phóng to / thu nhỏ.
 *
 * `khoangCam` là `|cam.position|` (camera luôn nhìn về gốc), nên phép này
 * **không** dùng `distanceTo` — vốn bị guard cấm trong tầng view vì nó là một
 * phép đo hình học. Ở đây đại lượng vào là một độ dài vector của CAMERA, và
 * đại lượng ra chỉ dùng cho `Raycaster`.
 *
 * Fail-safe: đầu vào không hữu hạn hoặc ≤ 0 ⇒ trả ngưỡng mặc định. Một
 * `NaN` lọt vào `params.Line.threshold` làm raycast im lặng không trúng gì —
 * và một cổng không bao giờ trúng đọc y hệt một cổng không có lỗi.
 */
/** `|(6,5,8)|` — vị trí camera lúc khởi tạo. MỘT nguồn, không hai. */
export const KHOANG_CAM_MAC_DINH = Math.hypot(6, 5, 8);

export function nguongBam(px: number, khoangCam: number): number {
  // Cả HAI đầu vào đều fail-safe. Chỉ chốt `khoangCam` là bỏ sót một nửa: một
  // `px` hỏng cũng cho `NaN`, và `NaN` trong `params.Line.threshold` làm
  // raycast im lặng không trúng gì.
  const d = Number.isFinite(khoangCam) && khoangCam > 0
    ? khoangCam
    : KHOANG_CAM_MAC_DINH;
  const v = Number.isFinite(px) && px > 0 ? px : DICH_CANH_PX;
  return (v * DON_VI_MOI_PX * d) / KHOANG_CAM_MAC_DINH;
}

/** Bán kính hình cầu VÔ HÌNH bọc quanh một điểm, chỉ để bắt con trỏ. */
export function banKinhBamDiem(khoangCam: number): number {
  return Math.max(BAN_KINH_NHIN, nguongBam(DICH_DIEM_PX, khoangCam));
}

/** Ngưỡng bấm của một đoạn thẳng. */
export function nguongBamCanh(khoangCam: number): number {
  return nguongBam(DICH_CANH_PX, khoangCam);
}

/**
 * Hạng CỤ THỂ của một vật khi tia trúng nhiều lớp. Nhỏ hơn = cụ thể hơn.
 *
 *     điểm → cạnh → mặt → (vật khác) → khối
 *
 * Khối xếp cuối vì nó **chứa** mọi thứ kia: bấm vào mặt SAB mà nhận cả hình
 * chóp là câu trả lời đúng về mặt hình học nhưng vô dụng với người đang học.
 */
export const HANG_CU_THE: Record<string, number> = {
  point3: 0, edge: 1, segment3: 1, line3: 1, circle3: 2, ellipse3: 2, section: 2, polygon3: 2, face: 3, plane3: 4,
  quantity: 4, solid: 5, curved_solid: 5, cylinder: 5, cone: 5, sphere: 5,
};

export function hangCuThe(loai: string | undefined): number {
  return HANG_CU_THE[loai ?? ""] ?? 4;
}

export type PickVec3 = [number, number, number];

export interface AdaptivePickRadii {
  pointPx: number;
  edgePx: number;
  circlePx: number;
  dragThresholdPx: number;
}

/** Screen-space hit radii and drag thresholds per input modality (visual sizes never change). */
export function computeAdaptivePickRadiiPx(pointerType: string, viewportWidth: number): AdaptivePickRadii {
  const normalized = pointerType.toLowerCase();
  if (normalized === "touch") {
    return {
      pointPx: 26,
      edgePx: 20,
      circlePx: 22,
      dragThresholdPx: viewportWidth > 0 && viewportWidth < 480 ? 8 : 8,
    };
  }
  if (normalized === "pen") {
    return { pointPx: 18, edgePx: 13, circlePx: 14, dragThresholdPx: 5 };
  }
  return { pointPx: 14, edgePx: 10, circlePx: 11, dragThresholdPx: 4 };
}

export function projectNdcToCanvasPx(ndcX: number, ndcY: number, width: number, height: number): [number, number] {
  const w = width > 0 ? width : 1;
  const h = height > 0 ? height : 1;
  return [((ndcX + 1) * 0.5) * w, ((1 - ndcY) * 0.5) * h];
}

export function screenDistPointToSegmentSq(
  px: number,
  py: number,
  ax: number,
  ay: number,
  bx: number,
  by: number,
): { distSq: number; t: number } {
  const abx = bx - ax;
  const aby = by - ay;
  const lenSq = abx * abx + aby * aby;
  if (!(lenSq > 1e-9)) {
    const dx = px - ax;
    const dy = py - ay;
    return { distSq: dx * dx + dy * dy, t: 0 };
  }
  const t = Math.max(0, Math.min(1, ((px - ax) * abx + (py - ay) * aby) / lenSq));
  const cx = ax + abx * t;
  const cy = ay + aby * t;
  const dx = px - cx;
  const dy = py - cy;
  return { distSq: dx * dx + dy * dy, t };
}

export interface SmartPickCandidate {
  id: string;
  type: string;
  screenDistPx: number;
  hitRadiusPx: number;
  depthNdc: number;
  isHiddenEdge?: boolean;
  isManipulable?: boolean;
  parentSolidId?: string | null;
}

/** Deterministic multi-factor ranking shared between hover preview and tap selection. */
export function rankSmartPickCandidates(
  candidates: readonly SmartPickCandidate[],
  opts?: { selectedId?: string | null },
): SmartPickCandidate[] {
  if (candidates.length === 0) return [];
  const childSolidOwners = new Set<string>();
  for (const c of candidates) {
    if (c.parentSolidId) {
      childSolidOwners.add(c.parentSolidId);
    } else {
      const idx = c.id.indexOf("::");
      if (idx > 0) childSolidOwners.add(c.id.slice(0, idx));
    }
  }
  const dedup = new Map<string, SmartPickCandidate>();
  for (const c of candidates) {
    if (!c.id) continue;
    const prev = dedup.get(c.id);
    if (!prev || c.screenDistPx < prev.screenDistPx || (c.screenDistPx === prev.screenDistPx && c.depthNdc < prev.depthNdc)) {
      dedup.set(c.id, c);
    }
  }
  const list = [...dedup.values()];
  const selectedId = opts?.selectedId ?? null;
  const scoreOf = (c: SmartPickCandidate): number => {
    const rad = Math.max(1, c.hitRadiusPx);
    const norm = Math.max(0, c.screenDistPx / rad);
    const manipBonus = c.isManipulable ? 0.05 : 0;
    const selectedBonus = selectedId && c.id === selectedId ? 0.03 : 0;
    const depthTerm = Number.isFinite(c.depthNdc) ? Math.max(-1, Math.min(1, c.depthNdc)) * 0.25 : 0;
    return norm + depthTerm - manipBonus - selectedBonus;
  };
  list.sort((a, b) => {
    const aDemoted = (hangCuThe(a.type) >= 5 && childSolidOwners.has(a.id)) ? 1 : 0;
    const bDemoted = (hangCuThe(b.type) >= 5 && childSolidOwners.has(b.id)) ? 1 : 0;
    if (aDemoted !== bDemoted) return aDemoted - bDemoted;
    const tierDiff = hangCuThe(a.type) - hangCuThe(b.type);
    if (tierDiff !== 0) return tierDiff;
    const aHidden = a.isHiddenEdge ? 1 : 0;
    const bHidden = b.isHiddenEdge ? 1 : 0;
    if (aHidden !== bHidden) return aHidden - bHidden;
    const scoreDiff = scoreOf(a) - scoreOf(b);
    if (Math.abs(scoreDiff) > 1e-6) return scoreDiff;
    return a.id.localeCompare(b.id);
  });
  return list;
}

export interface RepeatTapCycleState {
  lastClientX: number;
  lastClientY: number;
  lastTimestampMs: number;
  candidates: string[];
  index: number;
}

/** Cycles cleanly through co-located candidates when tapping repeatedly at the same spot without popups. */
export function resolveRepeatTapCycle(
  prev: RepeatTapCycleState | null,
  clientX: number,
  clientY: number,
  nowMs: number,
  rankedIds: readonly string[],
  maxRadiusPx = 14,
  windowMs = 1800,
  opts?: { minCycleIntervalMs?: number; preserveIdOnFastTap?: string | null },
): { selectedId: string | null; nextState: RepeatTapCycleState | null; cycled: boolean } {
  if (rankedIds.length === 0) {
    return { selectedId: null, nextState: null, cycled: false };
  }
  const dt = prev !== null ? nowMs - prev.lastTimestampMs : -1;
  const sameSpot =
    prev !== null
    && Math.hypot(clientX - prev.lastClientX, clientY - prev.lastClientY) <= maxRadiusPx
    && dt >= 0
    && dt <= windowMs;
  const minCycleMs = opts?.minCycleIntervalMs ?? 0;
  if (sameSpot && minCycleMs > 0 && dt < minCycleMs) {
    const keepId =
      opts?.preserveIdOnFastTap && rankedIds.includes(opts.preserveIdOnFastTap)
        ? opts.preserveIdOnFastTap
        : prev.candidates[prev.index] ?? rankedIds[0]!;
    return {
      selectedId: keepId,
      nextState: {
        lastClientX: clientX,
        lastClientY: clientY,
        lastTimestampMs: nowMs,
        candidates: [...prev.candidates],
        index: Math.max(0, prev.candidates.indexOf(keepId)),
      },
      cycled: false,
    };
  }
  if (sameSpot && rankedIds.length >= 2 && prev.candidates.length >= 2) {
    const prevSet = new Set(prev.candidates);
    const sameNeighborhood =
      prev.candidates.length === rankedIds.length && rankedIds.every((id) => prevSet.has(id));
    if (sameNeighborhood) {
      const nextIndex = (prev.index + 1) % prev.candidates.length;
      const selectedId = prev.candidates[nextIndex] ?? rankedIds[0]!;
      return {
        selectedId,
        nextState: {
          lastClientX: clientX,
          lastClientY: clientY,
          lastTimestampMs: nowMs,
          candidates: [...prev.candidates],
          index: nextIndex,
        },
        cycled: true,
      };
    }
  }
  const first = rankedIds[0]!;
  return {
    selectedId: first,
    nextState: {
      lastClientX: clientX,
      lastClientY: clientY,
      lastTimestampMs: nowMs,
      candidates: [...rankedIds],
      index: 0,
    },
    cycled: false,
  };
}

export type CapabilityClassification =
  | "DIRECTLY_EDITABLE"
  | "CONSTRAINED_EDITABLE"
  | "DEPENDENT_REACTIVE"
  | "FIXED_BY_DEFINITION"
  | "SELECTION_ONLY"
  | "UNSUPPORTED_CAPABILITY";

export type DirectManipulationCapability =
  | {
      mode: "slide_on_segment";
      classification?: CapabilityClassification;
      origin: PickVec3;
      axisUnit: PickVec3;
      length: number;
      tMin: number;
      tMax: number;
      initialValue: number;
      segmentPoints?: [PickVec3, PickVec3];
    }
  | {
      mode: "slide_along_altitude";
      classification?: CapabilityClassification;
      foot: PickVec3;
      axisUnit: PickVec3;
      minVal: number;
      maxVal: number;
      initialValue: number;
    }
  | {
      mode: "translate_plane_normal";
      classification?: CapabilityClassification;
      anchor: PickVec3;
      axisUnit: PickVec3;
      minVal: number;
      maxVal: number;
      initialValue: number;
      delegatePointId?: string;
    }
  | {
      mode: "slide_along_axis";
      classification?: CapabilityClassification;
      axisUnit: PickVec3;
      minVal: number;
      maxVal: number;
      initialValue: number;
    }
  | {
      mode: "drag_on_plane";
      classification?: CapabilityClassification;
      planePoint: PickVec3;
      planeNormal: PickVec3;
      uAxis: PickVec3;
      vAxis: PickVec3;
      initialPoint: PickVec3;
      maxRadius: number;
    }
  | {
      mode: "scale_solid_dimension";
      classification?: CapabilityClassification;
      scaleKind: "uniform_base" | "uniform_cube" | "rect_leg" | "tri_right_leg" | "prism_base";
      anchor: PickVec3;
      axisUnit: PickVec3;
      minVal: number;
      maxVal: number;
      initialValue: number;
      memberIds: string[];
      extraMemberIds?: string[];
    }
  | {
      mode: "slide_prism_height";
      classification?: CapabilityClassification;
      anchor: PickVec3;
      axisUnit: PickVec3;
      minVal: number;
      maxVal: number;
      initialValue: number;
      topMemberIds: string[];
    }
  | {
      mode: "scale_curved_radius";
      classification?: CapabilityClassification;
      curvedId: string;
      anchor: PickVec3;
      axisUnit: PickVec3;
      minVal: number;
      maxVal: number;
      initialValue: number;
    }
  | {
      mode: "slide_curved_height";
      classification?: CapabilityClassification;
      curvedId: string;
      anchor: PickVec3;
      axisUnit: PickVec3;
      minVal: number;
      maxVal: number;
      initialValue: number;
    }
  | {
      mode: "translate_sphere_center";
      classification?: CapabilityClassification;
      curvedId: string;
      planePoint: PickVec3;
      planeNormal: PickVec3;
      uAxis: PickVec3;
      vAxis: PickVec3;
      initialPoint: PickVec3;
      maxRadius: number;
    }
  | {
      mode: "selection_only";
      classification?: CapabilityClassification;
      reason: string;
    };

export function capabilityClassificationOf(
  cap: DirectManipulationCapability | null | undefined,
): CapabilityClassification {
  if (!cap) return "SELECTION_ONLY";
  if (cap.classification) return cap.classification;
  if (cap.mode === "selection_only") {
    return cap.reason.includes("unsupported") ? "UNSUPPORTED_CAPABILITY" : "SELECTION_ONLY";
  }
  if (cap.mode === "drag_on_plane" || cap.mode === "translate_sphere_center") {
    return "DIRECTLY_EDITABLE";
  }
  return "CONSTRAINED_EDITABLE";
}

export function isEditableCapability(
  cap: DirectManipulationCapability | null | undefined,
): cap is Exclude<DirectManipulationCapability, { mode: "selection_only" }> {
  return Boolean(cap && cap.mode !== "selection_only");
}

/** Projects a 2D pointer delta onto a 1D world axis while guarding against near-end-on grazing angles. */
export function computeConstrainedScreenDelta1D(
  startScreenPx: readonly [number, number],
  axisTipScreenPx: readonly [number, number],
  pointerDeltaPx: readonly [number, number],
  minAxisScreenPx = 12,
): { ok: boolean; deltaWorld: number; grazing: boolean } {
  const vx = axisTipScreenPx[0] - startScreenPx[0];
  const vy = axisTipScreenPx[1] - startScreenPx[1];
  const lenSq = vx * vx + vy * vy;
  const len = Math.sqrt(lenSq);
  if (!Number.isFinite(len) || len < minAxisScreenPx) {
    return { ok: false, deltaWorld: 0, grazing: true };
  }
  const deltaWorld = (pointerDeltaPx[0] * vx + pointerDeltaPx[1] * vy) / lenSq;
  if (!Number.isFinite(deltaWorld)) {
    return { ok: false, deltaWorld: 0, grazing: true };
  }
  return { ok: true, deltaWorld, grazing: false };
}

/** Ray-plane intersection for 2D direct drag with explicit shallow-angle grazing guard. */
export function computeDragPlaneIntersection(
  rayOrigin: PickVec3,
  rayDir: PickVec3,
  planePoint: PickVec3,
  planeNormal: PickVec3,
  minCosAngle = 0.14,
): { ok: boolean; point: PickVec3; grazing: boolean } {
  const dLen = Math.hypot(rayDir[0], rayDir[1], rayDir[2]);
  const nLen = Math.hypot(planeNormal[0], planeNormal[1], planeNormal[2]);
  if (!(dLen > 1e-9) || !(nLen > 1e-9)) {
    return { ok: false, point: [planePoint[0], planePoint[1], planePoint[2]], grazing: true };
  }
  const dx = rayDir[0] / dLen, dy = rayDir[1] / dLen, dz = rayDir[2] / dLen;
  const nx = planeNormal[0] / nLen, ny = planeNormal[1] / nLen, nz = planeNormal[2] / nLen;
  const denom = dx * nx + dy * ny + dz * nz;
  if (!Number.isFinite(denom) || Math.abs(denom) < minCosAngle) {
    return { ok: false, point: [planePoint[0], planePoint[1], planePoint[2]], grazing: true };
  }
  const num =
    (planePoint[0] - rayOrigin[0]) * nx
    + (planePoint[1] - rayOrigin[1]) * ny
    + (planePoint[2] - rayOrigin[2]) * nz;
  const t = num / denom;
  if (!Number.isFinite(t) || t <= 1e-4) {
    return { ok: false, point: [planePoint[0], planePoint[1], planePoint[2]], grazing: true };
  }
  const point: PickVec3 = [rayOrigin[0] + dx * t, rayOrigin[1] + dy * t, rayOrigin[2] + dz * t];
  if (!Number.isFinite(point[0]) || !Number.isFinite(point[1]) || !Number.isFinite(point[2])) {
    return { ok: false, point: [planePoint[0], planePoint[1], planePoint[2]], grazing: true };
  }
  return { ok: true, point, grazing: false };
}

export const HINT_AUTO_HIDE_MS = 2500;

export interface HintLabelBox {
  id?: string;
  x: number;
  y: number;
  w: number;
  h: number;
}

export interface HintEdgeSegment {
  ax: number;
  ay: number;
  bx: number;
  by: number;
}

export interface HintObstacleRect {
  left: number;
  top: number;
  width: number;
  height: number;
}

export interface ContextualHintPlacementContext {
  viewportWidth: number;
  viewportHeight: number;
  targetId?: string;
  labelBoxes?: readonly HintLabelBox[];
  edgeSegments?: readonly HintEdgeSegment[];
  obstacleRects?: readonly HintObstacleRect[];
  canMoveNeg?: boolean;
  canMovePos?: boolean;
}

export interface ContextualHintGeometry {
  visible: boolean;
  kind: "hidden" | "rail_1d" | "glide_2d";
  grazing: boolean;
  center: [number, number] | null;
  radiusPx: number;
  paths: string[];
}

function fmtHintPt(x: number, y: number): string {
  return `${Math.round(x * 10) / 10} ${Math.round(y * 10) / 10}`;
}

function appendHintArrow(
  paths: string[],
  cx: number,
  cy: number,
  ux: number,
  uy: number,
  halfLen: number,
  headSize: number,
  canNeg = true,
  canPos = true,
): void {
  const px = -uy;
  const py = ux;
  if (!canNeg && !canPos) return;
  if (canNeg && canPos) {
    const x1 = cx - ux * halfLen;
    const y1 = cy - uy * halfLen;
    const x2 = cx + ux * halfLen;
    const y2 = cy + uy * halfLen;
    paths.push(`M ${fmtHintPt(x1, y1)} L ${fmtHintPt(x2, y2)}`);
    paths.push(
      `M ${fmtHintPt(x2 - ux * headSize + px * (headSize * 0.65), y2 - uy * headSize + py * (headSize * 0.65))} `
      + `L ${fmtHintPt(x2, y2)} `
      + `L ${fmtHintPt(x2 - ux * headSize - px * (headSize * 0.65), y2 - uy * headSize - py * (headSize * 0.65))}`,
    );
    paths.push(
      `M ${fmtHintPt(x1 + ux * headSize + px * (headSize * 0.65), y1 + uy * headSize + py * (headSize * 0.65))} `
      + `L ${fmtHintPt(x1, y1)} `
      + `L ${fmtHintPt(x1 + ux * headSize - px * (headSize * 0.65), y1 + uy * headSize - py * (headSize * 0.65))}`,
    );
    return;
  }
  const dir = canPos ? 1 : -1;
  const dx = ux * dir;
  const dy = uy * dir;
  const x1 = cx - dx * (halfLen * 0.25);
  const y1 = cy - dy * (halfLen * 0.25);
  const x2 = cx + dx * halfLen;
  const y2 = cy + dy * halfLen;
  paths.push(`M ${fmtHintPt(x1, y1)} L ${fmtHintPt(x2, y2)}`);
  paths.push(
    `M ${fmtHintPt(x2 - dx * headSize + px * (headSize * 0.68), y2 - dy * headSize + py * (headSize * 0.68))} `
    + `L ${fmtHintPt(x2, y2)} `
    + `L ${fmtHintPt(x2 - dx * headSize - px * (headSize * 0.68), y2 - dy * headSize - py * (headSize * 0.68))}`,
  );
  // Crisp limit stop bar at blocked end
  const tickHalf = 3.2;
  paths.push(
    `M ${fmtHintPt(x1 - px * tickHalf, y1 - py * tickHalf)} L ${fmtHintPt(x1 + px * tickHalf, y1 + py * tickHalf)}`,
  );
}

function appendOpenPlanarAxis(
  paths: string[],
  cx: number,
  cy: number,
  ux: number,
  uy: number,
  innerGap: number,
  outerLen: number,
  headSize: number,
): void {
  const px = -uy;
  const py = ux;
  for (const sgn of [1, -1]) {
    const dx = ux * sgn;
    const dy = uy * sgn;
    const x1 = cx + dx * innerGap;
    const y1 = cy + dy * innerGap;
    const x2 = cx + dx * outerLen;
    const y2 = cy + dy * outerLen;
    paths.push(`M ${fmtHintPt(x1, y1)} L ${fmtHintPt(x2, y2)}`);
    paths.push(
      `M ${fmtHintPt(x2 - dx * headSize + px * (headSize * 0.65), y2 - dy * headSize + py * (headSize * 0.65))} `
      + `L ${fmtHintPt(x2, y2)} `
      + `L ${fmtHintPt(x2 - dx * headSize - px * (headSize * 0.65), y2 - dy * headSize - py * (headSize * 0.65))}`,
    );
  }
}

function pointRectDistSq(px: number, py: number, rx: number, ry: number, rw: number, rh: number): number {
  const cx = Math.max(rx, Math.min(px, rx + rw));
  const cy = Math.max(ry, Math.min(py, ry + rh));
  const dx = px - cx;
  const dy = py - cy;
  return dx * dx + dy * dy;
}

function scoreHintCandidate(
  samples: readonly [number, number][],
  cx: number,
  cy: number,
  ax: number,
  ay: number,
  ctx: ContextualHintPlacementContext,
  isTouch: boolean,
  anchorDistTarget: number,
): number {
  let cost = 0;
  const w = Math.max(100, ctx.viewportWidth || 1000);
  const h = Math.max(100, ctx.viewportHeight || 700);
  const margin = 14;

  for (const [sx, sy] of samples) {
    if (sx < margin) cost += 6000 + (margin - sx) * 200;
    if (sx > w - margin) cost += 6000 + (sx - (w - margin)) * 200;
    if (sy < margin) cost += 6000 + (margin - sy) * 200;
    if (sy > h - margin) cost += 6000 + (sy - (h - margin)) * 200;

    if (ctx.obstacleRects) {
      for (const ob of ctx.obstacleRects) {
        const dSq = pointRectDistSq(sx, sy, ob.left, ob.top, ob.width, ob.height);
        if (dSq < 36) cost += (6 - Math.sqrt(dSq)) * 450 + 2500;
      }
    }

    if (ctx.labelBoxes) {
      for (const lb of ctx.labelBoxes) {
        const pad = lb.id && lb.id === ctx.targetId ? 7 : 5;
        const dSq = pointRectDistSq(sx, sy, lb.x - pad, lb.y - pad, lb.w + pad * 2, lb.h + pad * 2);
        if (dSq === 0) {
          cost += lb.id === ctx.targetId ? 5500 : 4200;
        } else if (dSq < 36) {
          cost += (6 - Math.sqrt(dSq)) * 220;
        }
      }
    }

    if (ctx.edgeSegments) {
      let minEdgeDist = Infinity;
      for (const seg of ctx.edgeSegments) {
        const { distSq } = screenDistPointToSegmentSq(sx, sy, seg.ax, seg.ay, seg.bx, seg.by);
        if (distSq < minEdgeDist) minEdgeDist = distSq;
      }
      const d = Math.sqrt(minEdgeDist);
      if (d < 8) cost += (8 - d) * (8 - d) * 38;
    }

    const distToVertex = Math.hypot(sx - ax, sy - ay);
    if (distToVertex < 8) {
      cost += (8 - distToVertex) * 320;
    }
  }

  const centerDist = Math.hypot(cx - ax, cy - ay);
  cost += Math.abs(centerDist - anchorDistTarget) * 14;
  if (isTouch && cy > ay + 4) {
    cost += 420;
  }
  return cost;
}

/** Builds clean screen-space SVG paths for 1D directional rails or 2D planar glide indicators. */
export function computeContextualHintGeometry(
  projectedAnchorPx: readonly [number, number] | null,
  projectedAxisTipPx: readonly [number, number] | null,
  projectedUAxisTipPx: readonly [number, number] | null,
  projectedVAxisTipPx: readonly [number, number] | null,
  mode: DirectManipulationCapability["mode"],
  pointerType: string,
  ctx?: ContextualHintPlacementContext,
): ContextualHintGeometry {
  if (mode === "selection_only" || !projectedAnchorPx) {
    return { visible: false, kind: "hidden", grazing: false, center: null, radiusPx: 0, paths: [] };
  }
  const [ax, ay] = projectedAnchorPx;
  if (!Number.isFinite(ax) || !Number.isFinite(ay)) {
    return { visible: false, kind: "hidden", grazing: false, center: null, radiusPx: 0, paths: [] };
  }
  const isTouch = pointerType.toLowerCase() === "touch";
  const paths: string[] = [];

  if (mode === "drag_on_plane" || mode === "translate_sphere_center") {
    const uVec = projectedUAxisTipPx
      ? [projectedUAxisTipPx[0] - ax, projectedUAxisTipPx[1] - ay] as const
      : null;
    const vVec = projectedVAxisTipPx
      ? [projectedVAxisTipPx[0] - ax, projectedVAxisTipPx[1] - ay] as const
      : null;
    const uLen = uVec ? Math.hypot(uVec[0], uVec[1]) : 0;
    const vLen = vVec ? Math.hypot(vVec[0], vVec[1]) : 0;
    const uUnit = uVec && uLen >= 10 ? [uVec[0] / uLen, uVec[1] / uLen] as const : null;
    const vUnit = vVec && vLen >= 10 ? [vVec[0] / vLen, vVec[1] / vLen] as const : null;
    if (!uUnit && !vUnit) {
      return { visible: false, kind: "hidden", grazing: true, center: null, radiusPx: 0, paths: [] };
    }

    if (!ctx) {
      const cy = ay + (isTouch ? -22 : 0);
      if (uUnit) appendHintArrow(paths, ax, cy, uUnit[0], uUnit[1], 22, 4.2);
      if (vUnit) appendHintArrow(paths, ax, cy, vUnit[0], vUnit[1], 22, 4.2);
      return { visible: true, kind: "glide_2d", grazing: false, center: [ax, cy], radiusPx: 15, paths };
    }

    const rOuter = isTouch ? 20 : 18.5;
    const rInner = 6.5;
    const headSize = isTouch ? 5.2 : 4.6;
    const candidates: [number, number][] = isTouch
      ? [[0, -24], [22, -16], [-22, -16], [24, 0], [-24, 0], [0, 22]]
      : [[0, 0], [18, -14], [-18, -14], [18, 14], [-18, 14], [0, -22], [0, 22]];

    let bestCenter: [number, number] = [ax + candidates[0]![0], ay + candidates[0]![1]];
    let bestScore = Infinity;
    for (const [ox, oy] of candidates) {
      const cx = ax + ox;
      const cy = ay + oy;
      const pts: [number, number][] = [[cx, cy]];
      if (uUnit) {
        pts.push([cx + uUnit[0] * rOuter, cy + uUnit[1] * rOuter], [cx - uUnit[0] * rOuter, cy - uUnit[1] * rOuter]);
      }
      if (vUnit) {
        pts.push([cx + vUnit[0] * rOuter, cy + vUnit[1] * rOuter], [cx - vUnit[0] * rOuter, cy - vUnit[1] * rOuter]);
      }
      const sc = scoreHintCandidate(pts, cx, cy, ax, ay, ctx, isTouch, isTouch ? 22 : 0);
      if (sc < bestScore) {
        bestScore = sc;
        bestCenter = [cx, cy];
      }
    }

    if (uUnit) appendOpenPlanarAxis(paths, bestCenter[0], bestCenter[1], uUnit[0], uUnit[1], rInner, rOuter, headSize);
    if (vUnit) appendOpenPlanarAxis(paths, bestCenter[0], bestCenter[1], vUnit[0], vUnit[1], rInner, rOuter, headSize);
    return { visible: true, kind: "glide_2d", grazing: false, center: bestCenter, radiusPx: 0, paths };
  }

  if (!projectedAxisTipPx) {
    return { visible: false, kind: "hidden", grazing: true, center: null, radiusPx: 0, paths: [] };
  }
  const dx = projectedAxisTipPx[0] - ax;
  const dy = projectedAxisTipPx[1] - ay;
  const len = Math.hypot(dx, dy);
  if (!Number.isFinite(len) || len < 12) {
    return { visible: false, kind: "hidden", grazing: true, center: null, radiusPx: 0, paths: [] };
  }
  const ux = dx / len;
  const uy = dy / len;
  const canNeg = ctx?.canMoveNeg ?? true;
  const canPos = ctx?.canMovePos ?? true;
  if (!canNeg && !canPos) {
    return { visible: false, kind: "hidden", grazing: false, center: null, radiusPx: 0, paths: [] };
  }

  if (!ctx) {
    const cy = ay + (isTouch ? -22 : 0);
    appendHintArrow(paths, ax, cy, ux, uy, 22, 4.5, canNeg, canPos);
    return { visible: true, kind: "rail_1d", grazing: false, center: [ax, cy], radiusPx: 4, paths };
  }

  const narrowVp = Math.min(ctx.viewportWidth || 999, ctx.viewportHeight || 999) <= 360;
  const halfLen = narrowVp ? 18 : isTouch ? 21 : 19.5;
  const headSize = isTouch ? 5.6 : 5.2;
  const nx = -uy;
  const ny = ux;
  const latOffsets = isTouch ? [22, -22, 16, -16, 28, -28] : [16, -16, 21, -21, 12, -12];
  const tanOffsets = isTouch ? [-12, 0, 12, -20] : [0, 12, -12, 20, -20];

  let bestCenter: [number, number] = [ax + nx * 16, ay + ny * 16];
  let bestScore = Infinity;
  for (const dLat of latOffsets) {
    for (const dTan of tanOffsets) {
      let cx = ax + nx * dLat + ux * dTan;
      let cy = ay + ny * dLat + uy * dTan;
      if (isTouch && ny * dLat + uy * dTan > -4 && Math.abs(dLat) < 20) {
        cy -= 8;
      }
      const dirSignStart = canNeg ? -halfLen : -halfLen * 0.25;
      const dirSignEnd = canPos ? halfLen : halfLen * 0.25;
      const pts: [number, number][] = [];
      for (let i = 0; i <= 4; i += 1) {
        const s = dirSignStart + ((dirSignEnd - dirSignStart) * i) / 4;
        pts.push([cx + ux * s, cy + uy * s]);
      }
      const sc = scoreHintCandidate(pts, cx, cy, ax, ay, ctx, isTouch, isTouch ? 23 : 17);
      if (sc < bestScore) {
        bestScore = sc;
        bestCenter = [cx, cy];
      }
    }
  }

  appendHintArrow(paths, bestCenter[0], bestCenter[1], ux, uy, halfLen, headSize, canNeg, canPos);
  return { visible: true, kind: "rail_1d", grazing: false, center: bestCenter, radiusPx: 0, paths };
}


