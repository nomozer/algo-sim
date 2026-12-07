/**
 * scene3d-metadata.ts — Helper siêu nhẹ không phụ thuộc `three` cho metadata, ngữ cảnh đề bài,
 * chuẩn hoá tiêu đề khối tròn xoay và đại số hữu tỉ Q^3 trên Scene3D.
 *
 * Phần thuần không cần `exactSceneOriginOf`/`derivedSceneParentOf` đã chuyển sang `scene3d-validate.ts`
 * và được re-export tại đây để entry bundle không kéo `scene3d-model.ts`.
 */
import {
  derivedSceneParentOf,
  exactSceneOriginOf,
  isSceneWorldTransformed,
  type Scene3D,
  type SceneObject,
} from "./scene3d-model";
import {
  _problemContextByScene,
  attachProblemContextToScene,
  fAdd,
  fDiv,
  fEq,
  fIsZero,
  fMul,
  fSub,
  hasUncertifiedObjectSource,
  inspectAxialCurvedOrthogonalityRaw,
  metricDot,
  normFrac,
  normalizeCylinderEnvelopeTitle,
  parseExactFrac,
  parseFracVec3,
  UNCERTIFIED_SOURCE_TOKENS,
  vAdd,
  vCross,
  vIsZero,
  vParallel,
  vScaleFrac,
  vSub,
  type AxialCurvedOrthogonality,
  type Frac,
  type FracVec3,
} from "./scene3d-validate";

export {
  attachProblemContextToScene,
  fAdd,
  fDiv,
  fEq,
  fIsZero,
  fMul,
  fSub,
  hasUncertifiedObjectSource,
  metricDot,
  normFrac,
  normalizeCylinderEnvelopeTitle,
  parseExactFrac,
  parseFracVec3,
  UNCERTIFIED_SOURCE_TOKENS,
  vAdd,
  vCross,
  vIsZero,
  vParallel,
  vScaleFrac,
  vSub,
  type AxialCurvedOrthogonality,
  type Frac,
  type FracVec3,
};

export function problemContextOfScene(
  scene: Pick<Scene3D, "objects">,
): { title?: string | null; statement?: string | null } | undefined {
  let cur: Pick<Scene3D, "objects"> | undefined = scene;
  const seen = new Set<object>();
  while (cur && !seen.has(cur as object)) {
    seen.add(cur as object);
    const direct = _problemContextByScene.get(cur as object);
    if (direct) return direct;
    const ex = exactSceneOriginOf(cur);
    if (ex !== cur) {
      const exHit = _problemContextByScene.get(ex as object);
      if (exHit) return exHit;
      const exParent = derivedSceneParentOf(ex);
      if (exParent && !seen.has(exParent as object)) {
        cur = exParent;
        continue;
      }
    }
    cur = derivedSceneParentOf(cur);
  }
  return undefined;
}

/**
 * Kiểm chứng chính xác trên ℚ³ xem khối có trục (`cylinder` / `cone`) là khối tròn xoay trục vuông góc mặt đáy
 * hay khối trụ xiên (`OO′` không vuông góc mặt đáy), giải quyết xuyên suốt `exactSceneOriginOf`.
 */
export function inspectAxialCurvedOrthogonality(
  scene: Pick<Scene3D, "objects" | "chart_metric">,
  cs: SceneObject,
): AxialCurvedOrthogonality {
  const exactScene = exactSceneOriginOf(scene);
  const gMetric = isSceneWorldTransformed(exactScene) ? undefined : exactScene.chart_metric;
  return inspectAxialCurvedOrthogonalityRaw(exactScene, cs, gMetric);
}
