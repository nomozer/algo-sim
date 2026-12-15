import {
  anchorOfGeometryStep,
  clampStep,
  geometryStepCount,
  geometryStepOf,
  stepCount,
  type Scene3D,
} from "../scene3d-model";
import {
  ILLUSTRATION_PIPELINE_VERSION,
  ILLUSTRATION_PRESENTATION_REVISION,
} from "./illustration-types";

export interface IllustrationRenderableState {
  readonly renderStepIndex: number;
  readonly geometryStepNumber: number;
  readonly geometryStepCount: number;
  readonly rawEventCount: number;
}

/**
 * Resolve the chosen raw construction anchor, defaulting to the completed geometry for thumbnails.
 */
export function resolveIllustrationState(
  scene: Scene3D | null | undefined,
  stepIndex?: number,
): IllustrationRenderableState {
  if (!scene) {
    return {
      renderStepIndex: 0,
      geometryStepNumber: 0,
      geometryStepCount: 0,
      rawEventCount: 0,
    };
  }
  const rawEventCount = stepCount(scene);
  const gCount = geometryStepCount(scene);
  const requested = typeof stepIndex === "number" && Number.isFinite(stepIndex)
    ? clampStep(scene, stepIndex)
    : undefined;
  if (gCount <= 0) {
    const fallbackStep = requested ?? Math.max(0, rawEventCount - 1);
    return {
      renderStepIndex: fallbackStep,
      geometryStepNumber: rawEventCount > 0 ? 1 : 0,
      geometryStepCount: rawEventCount > 0 ? 1 : 0,
      rawEventCount,
    };
  }
  const renderStepIndex = requested ?? anchorOfGeometryStep(scene, gCount - 1);
  const geometryStepNumber = geometryStepOf(scene, renderStepIndex) + 1;
  return {
    renderStepIndex,
    geometryStepNumber,
    geometryStepCount: gCount,
    rawEventCount,
  };
}

interface HashState {
  h1: number;
  h2: number;
  idx: number;
}

function feedCode(st: HashState, code: number): void {
  st.h1 ^= code;
  st.h1 = Math.imul(st.h1, 0x01000193);
  st.h2 ^= code + st.idx;
  st.h2 = Math.imul(st.h2, 0x85ebca6b);
  st.idx += 1;
}

function feedStr(st: HashState, s: string): void {
  feedCode(st, 0x201);
  feedCode(st, s.length);
  for (let i = 0; i < s.length; i += 1) {
    feedCode(st, s.charCodeAt(i));
  }
}

function feedVal(st: HashState, v: unknown): void {
  if (v === null) {
    feedCode(st, 0x101);
    return;
  }
  if (v === undefined) {
    feedCode(st, 0x102);
    return;
  }
  const t = typeof v;
  if (t === "string") {
    feedStr(st, v as string);
    return;
  }
  if (t === "number") {
    feedStr(st, String(v));
    return;
  }
  if (t === "boolean") {
    feedCode(st, v ? 0x203 : 0x204);
    return;
  }
  if (Array.isArray(v)) {
    feedCode(st, 0x300 + v.length);
    for (let i = 0; i < v.length; i += 1) {
      feedVal(st, v[i]);
    }
    return;
  }
  if (t === "object") {
    const rec = v as Record<string, unknown>;
    const keys = Object.keys(rec);
    feedCode(st, 0x400 + keys.length);
    for (let i = 0; i < keys.length; i += 1) {
      const k = keys[i]!;
      feedStr(st, k);
      feedVal(st, rec[k]);
    }
  }
}

const DEFAULT_FINGERPRINT_VERSION = `${ILLUSTRATION_PIPELINE_VERSION}@${ILLUSTRATION_PRESENTATION_REVISION}`;
const ownedBatchScenes = new WeakSet<Scene3D>();
const immutableScenes = new WeakSet<Scene3D>();
const sceneFingerprintMemo = new WeakMap<Scene3D, Map<string, string>>();
const sceneRefIds = new WeakMap<Scene3D, number>();
let nextSceneRefId = 1;

function deepFreezeValue(val: unknown, visited: Set<unknown>): void {
  if (val === null || (typeof val !== "object" && typeof val !== "function")) {
    return;
  }
  if (visited.has(val) || Object.isFrozen(val)) {
    return;
  }
  visited.add(val);
  if (Array.isArray(val)) {
    for (let i = 0; i < val.length; i += 1) {
      deepFreezeValue(val[i], visited);
    }
  } else {
    const rec = val as Record<string, unknown>;
    const keys = Object.keys(rec);
    for (let i = 0; i < keys.length; i += 1) {
      deepFreezeValue(rec[keys[i]!], visited);
    }
  }
  Object.freeze(val);
}

/**
 * O(1) marker tagging an authoritative batch-fetched `Scene3D` so deep-freezing can happen
 * lazily per frame inside the scheduler rather than freezing 24-100 scenes at once on receipt.
 */
export function markOwnedBatchScene3D<T extends Scene3D>(scene: T): T {
  ownedBatchScenes.add(scene);
  return scene;
}

export function getIllustrationSceneRefId(scene: Scene3D): number {
  const existing = sceneRefIds.get(scene);
  if (existing !== undefined) {
    return existing;
  }
  const id = nextSceneRefId;
  nextSceneRefId += 1;
  sceneRefIds.set(scene, id);
  return id;
}

/**
 * Recursively freezes an authoritative `Scene3D` snapshot so in-place mutations are prevented at
 * runtime and WeakMap fingerprint memoization can safely return O(1) hits without stale risk.
 */
export function freezeImmutableScene3D<T extends Scene3D>(scene: T): T {
  if (immutableScenes.has(scene)) {
    return scene;
  }
  deepFreezeValue(scene, new Set<unknown>());
  immutableScenes.add(scene);
  return scene;
}

export function isImmutableScene3D(scene: Scene3D | null | undefined): boolean {
  return Boolean(scene && immutableScenes.has(scene));
}

/**
 * O(1) lookup of an already-memoized fingerprint for a deeply-frozen immutable `Scene3D`.
 * Returns `null` without hashing for mutable or cold-unhashed scenes.
 */
export function getMemoizedIllustrationFingerprint(
  scene: Scene3D | null | undefined,
  renderStepIndex?: number,
  pipelineVersion = DEFAULT_FINGERPRINT_VERSION,
): string | null {
  if (!scene || !immutableScenes.has(scene)) {
    return null;
  }
  const resolvedStep =
    typeof renderStepIndex === "number"
      ? renderStepIndex
      : resolveIllustrationState(scene).renderStepIndex;
  return sceneFingerprintMemo.get(scene)?.get(`${pipelineVersion}|${resolvedStep}`) ?? null;
}

/**
 * Zero-allocation deterministic structural & presentation fingerprint of a `Scene3D` at its
 * final renderable step, scoped strictly by the Illustration Mode pipeline + presentation revision.
 * WeakMap memoization is gated strictly on deeply-frozen immutable snapshots (`freezeImmutableScene3D`);
 * mutable scenes always recompute fresh so in-place mutations never yield stale cache hits.
 * Completely independent from WebGL `3d-capture/4` and research `CACHE_VERSION`.
 */
export function computeIllustrationFingerprint(
  scene: Scene3D | null | undefined,
  renderStepIndex?: number,
  pipelineVersion = DEFAULT_FINGERPRINT_VERSION,
): string {
  if (!scene) return "no-scene";
  if (ownedBatchScenes.has(scene) && !immutableScenes.has(scene)) {
    freezeImmutableScene3D(scene);
  }
  const resolvedStep =
    typeof renderStepIndex === "number"
      ? renderStepIndex
      : resolveIllustrationState(scene).renderStepIndex;
  const isImmutable = immutableScenes.has(scene);
  const memoKey = `${pipelineVersion}|${resolvedStep}`;
  let sceneMap = isImmutable ? sceneFingerprintMemo.get(scene) : undefined;
  if (isImmutable) {
    const memoHit = sceneMap?.get(memoKey);
    if (memoHit !== undefined) {
      return memoHit;
    }
  }

  const st: HashState = { h1: 0x811c9dc5, h2: 0x9e3779b9, idx: 0 };
  feedVal(st, pipelineVersion);
  feedVal(st, resolvedStep);
  feedVal(st, (scene as { coordinate_frame?: string }).coordinate_frame ?? null);
  feedVal(st, (scene as { chart_metric?: unknown }).chart_metric ?? null);
  feedVal(st, scene.events?.length ?? 0);

  feedCode(st, 0x500 + scene.objects.length);
  for (let i = 0; i < scene.objects.length; i += 1) {
    const o = scene.objects[i]!;
    const oRec = o as unknown as Record<string, unknown>;
    feedVal(st, o.id);
    feedVal(st, o.type);
    feedVal(st, o.render);
    feedVal(st, o.xyz);
    feedVal(st, o.point_a);
    feedVal(st, o.point_b);
    feedVal(st, o.endpoints);
    feedVal(st, oRec.endpoint_ids ?? null);
    feedVal(st, o.point);
    feedVal(st, oRec.center ?? null);
    feedVal(st, oRec.rim_point ?? null);
    feedVal(st, o.normal);
    feedVal(st, o.direction);
    feedVal(st, o.polygon);
    feedVal(st, o.vertices);
    feedVal(st, o.faces);
    feedVal(st, o.anchor);
    feedVal(st, o.apex_or_top ?? null);
    feedVal(st, o.radius_sq ?? null);
    feedVal(st, o.height_sq ?? null);
    feedVal(st, o.semi_major_sq ?? null);
    feedVal(st, o.semi_minor_sq ?? null);
    feedVal(st, o.major_dir ?? null);
    feedVal(st, o.minor_dir ?? null);
    feedVal(st, o.curved_kind ?? null);
    feedVal(st, o.display_label ?? o.label ?? null);
    feedVal(st, o.notation ?? null);
    feedVal(st, o.origin ?? null);
    feedVal(st, o.fill_visible ?? null);
    feedVal(st, o.semantic_role ?? null);
    feedVal(st, o.surface_role ?? null);
    feedVal(st, o.display_group ?? null);
    feedVal(st, o.depends ?? null);
    feedVal(st, oRec.closed ?? null);
    feedVal(st, oRec.is_unused_auxiliary ?? null);
    feedVal(st, oRec.perpendicular_witness ?? null);
    feedVal(st, oRec.altitude_construction ?? null);
    feedVal(st, oRec.angle_construction ?? null);
    feedVal(st, oRec.annotation ?? null);
  }

  const steps = scene.formation?.steps ?? [];
  feedCode(st, 0x600 + steps.length);
  for (let i = 0; i < steps.length; i += 1) {
    const f = steps[i]!;
    feedVal(st, f.step_index);
    feedVal(st, f.visible_ids);
    feedVal(st, f.focus_ids);
    feedVal(st, f.highlighted_ids);
    feedVal(st, f.geometry_progress);
  }

  const computed = `${(st.h1 >>> 0).toString(36)}-${(st.h2 >>> 0).toString(36)}`;
  if (isImmutable) {
    if (!sceneMap) {
      sceneMap = new Map();
      sceneFingerprintMemo.set(scene, sceneMap);
    }
    sceneMap.set(memoKey, computed);
  }
  return computed;
}

/**
 * Pure cache scope resolver isolating public catalog entries from per-account private entries.
 */
export function resolveIllustrationScope(
  sourceKind: "public_sample" | "personal_history" | "shared_link" | "workspace",
  userId?: number | null,
): "public" | `private:${string}` {
  if (sourceKind === "public_sample") return "public";
  return typeof userId === "number" && Number.isInteger(userId) && Number.isFinite(userId)
    ? `private:${userId}`
    : "private:anon";
}
