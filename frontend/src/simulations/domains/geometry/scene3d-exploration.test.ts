import { describe, expect, it } from "vitest";
import rawSamples from "../../../data/advanced-geometry-samples.json";
import {
  hopLeScene3D,
  toNumber,
  toVec3,
  type Scene3D,
  type SceneObject,
} from "./scene3d-model";
import {
  analyzeSceneExplorationCapabilities,
  commitExplorationTransaction,
  createExplorationHistory,
  evaluateExplorationScene,
  explorationTopologySignature,
  numToExact,
  redoExploration,
  restoreExplorationOriginal,
  summarizeSceneCapabilities,
  summarizeSceneClassifications,
  undoExploration,
  updateSubEntitiesIncremental,
  vec3ToExact,
} from "./scene3d-exploration";
import { withSubEntities } from "./scene3d-subentities";
import coreSamplesRaw from "../../../data/geometry-samples.json";
import frozenCircumsphere from "./__fixtures__/circumsphere-three-bisector-planes.fixture.json";

interface SampleItem {
  id: string;
  envelope: {
    scene3d: Scene3D;
  };
}

const SAMPLES = (rawSamples as unknown as { samples?: SampleItem[] }).samples ?? (rawSamples as unknown as SampleItem[]);
const CORE_SAMPLES = (coreSamplesRaw as unknown as { samples?: SampleItem[] }).samples ?? (coreSamplesRaw as unknown as SampleItem[]);

function bySampleId(id: string): Scene3D {
  const found = SAMPLES.find((s) => s.id === id) ?? CORE_SAMPLES.find((s) => s.id === id);
  if (!found) throw new Error(`Missing canonical sample ${id}`);
  return found.envelope.scene3d;
}

describe("generic DAG exploration engine across canonical samples", () => {
  it("emits canonical rational strings compatible with toNumber() and fails closed on non-finite values", () => {
    const inputs = [0, -0, 1e-12, 1, -7, 0.5, 1 / 3, -2.375, 4.125];
    for (const v of inputs) {
      const ex = numToExact(v, 1000);
      expect(ex).toMatch(/^-?\d+(?:\/\d+)?$/);
      expect(toNumber(ex)).toBeCloseTo(Math.abs(v) < 1e-9 ? 0 : v, 2);
    }
    expect(vec3ToExact([0.5, -1.25, 0])).toEqual(["1/2", "-5/4", "0"]);
    expect(() => numToExact(Number.NaN)).toThrow();
    expect(() => numToExact(Number.POSITIVE_INFINITY)).toThrow();
  });

  it("discovers generic capabilities across all 11 canonical samples without hardcoding vertex or sample names", () => {
    expect(SAMPLES.length).toBe(11);

    const expectedKeyModes: Record<string, Record<string, string>> = {
      "chop-thiet-dien-ba-diem": { S: "slide_along_altitude", M: "slide_on_segment", N: "slide_on_segment", P: "slide_on_segment", B: "scale_solid_dimension", O: "selection_only", A: "selection_only" },
      "lap-phuong-thiet-dien-bat-ky": { M: "slide_on_segment", N: "slide_on_segment", P: "slide_on_segment", A: "selection_only", C_prime: "scale_solid_dimension" },
      "khoang-cach-diem-mat-phang-nghieng": { S: "slide_along_altitude", A: "selection_only", B: "scale_solid_dimension", C: "scale_solid_dimension" },
      "goc-nhi-dien-hai-mat-phang": { S: "slide_along_altitude", A: "selection_only", B: "scale_solid_dimension", C: "scale_solid_dimension" },
      "khoang-cach-hai-duong-cheo-nhau": { S: "slide_along_altitude", Q: "selection_only", C: "scale_solid_dimension", A: "selection_only" },
      "lang-tru-tam-giac-thiet-dien": { N: "slide_on_segment", P: "slide_on_segment", Q: "slide_on_segment", A: "selection_only", B: "scale_solid_dimension", B_prime: "slide_prism_height" },
      "mat-cau-cat-mat-phang": { mp_P: "translate_plane_normal", I: "translate_sphere_center", M: "selection_only", cau: "selection_only" },
      "oxyz-giao-diem-duong-mat": { A: "slide_along_axis", B: "slide_along_axis", C: "slide_along_axis", O: "selection_only" },
      "mat-phang-tiep-xuc-mat-cau": { B: "drag_on_plane", C: "drag_on_plane", I: "translate_sphere_center", A: "scale_curved_radius", cau: "selection_only" },
      "hinh-non-cat-song-song-day": { I: "slide_on_segment", mp_P: "translate_plane_normal", O: "selection_only", S: "slide_curved_height", A: "scale_curved_radius", non: "selection_only" },
      "chop-mat-cau-ngoai-tiep": { S: "slide_along_altitude", B: "scale_solid_dimension", O: "selection_only", M: "selection_only", I: "selection_only", A: "selection_only" },
    };

    for (const s of SAMPLES) {
      const caps = summarizeSceneCapabilities(s.envelope.scene3d);
      const cls = summarizeSceneClassifications(s.envelope.scene3d);
      const expected = expectedKeyModes[s.id]!;
      expect(expected, `Missing expectation map for ${s.id}`).toBeDefined();
      for (const [objId, mode] of Object.entries(expected)) {
        expect(caps[objId], `${s.id} -> ${objId}`).toBe(mode);
      }
      // Every object in scene receives an explicit capability & classification entry
      for (const obj of s.envelope.scene3d.objects) {
        expect(caps[obj.id], `${s.id} -> ${obj.id}`).toBeDefined();
        expect(cls[obj.id], `${s.id} -> cls ${obj.id}`).toBeDefined();
      }
    }

    // O and Q diagonal centers are explicitly classified as DEPENDENT_REACTIVE
    expect(summarizeSceneClassifications(bySampleId("chop-thiet-dien-ba-diem")).O).toBe("DEPENDENT_REACTIVE");
    expect(summarizeSceneClassifications(bySampleId("khoang-cach-hai-duong-cheo-nhau")).Q).toBe("DEPENDENT_REACTIVE");
    expect(summarizeSceneClassifications(bySampleId("chop-mat-cau-ngoai-tiep")).O).toBe("DEPENDENT_REACTIVE");

    // Certified right circular cylinder supports height/plane slicing; oblique cylinder fails closed
    const rightCylCaps = summarizeSceneCapabilities(bySampleId("tru-thiet-dien-tron"));
    expect(rightCylCaps.O_prime).toBe("slide_curved_height");
    expect(rightCylCaps.P).toBe("translate_plane_normal");
    const tiltedRightCaps = summarizeSceneCapabilities(bySampleId("tru-truc-xien"));
    expect(tiltedRightCaps.O_prime).toBe("slide_curved_height");

    const obliqueCylScene: Scene3D = {
      events: [],
      free_objects: ["O", "O_prime", "A"],
      objects: [
        { id: "O", type: "point3", origin: "free", xyz: ["0", "0", "0"] } as SceneObject,
        { id: "O_prime", type: "point3", origin: "free", xyz: ["2", "0", "4"] } as SceneObject,
        { id: "A", type: "point3", origin: "free", xyz: ["2", "0", "0"] } as SceneObject,
        { id: "tru", type: "curved_solid", origin: "derived", curved_kind: "cylinder", anchor: ["0", "0", "0"], rim_point: ["2", "0", "0"], apex_or_top: ["2", "0", "4"], depends: ["O", "O_prime", "A"] } as SceneObject,
      ],
    };
    const obCaps = summarizeSceneCapabilities(obliqueCylScene);
    expect(Object.values(obCaps).every((m) => m === "selection_only")).toBe(true);
    expect(summarizeSceneClassifications(obliqueCylScene).O_prime).toBe("UNSUPPORTED_CAPABILITY");
  });

  it("evaluates edits immutably across all 11 canonical families, propagates DAG dependents, and strips stale measurements", () => {
    const testEdits: {
      sampleId: string;
      editId: string;
      computeNext: (base: Scene3D) => number | [number, number, number];
      verify: (base: Scene3D, next: Scene3D) => void;
    }[] = [
      {
        sampleId: "chop-thiet-dien-ba-diem",
        editId: "M",
        computeNext: (base) => {
          const cap = analyzeSceneExplorationCapabilities(base).get("M")!;
          if (cap.mode !== "slide_on_segment") throw new Error("expected slide_on_segment");
          return Math.min(cap.tMax, cap.initialValue + 0.15);
        },
        verify: (_base, next) => {
          const sec = next.objects.find((o) => o.id === "thiet_dien");
          const sTd = next.objects.find((o) => o.id === "S_td");
          expect(sec?.polygon?.length).toBeGreaterThanOrEqual(3);
          expect(sTd?.annotation).toBeUndefined();
          expect(sTd?.measured_quantity).toBeUndefined();
        },
      },
      {
        sampleId: "lap-phuong-thiet-dien-bat-ky",
        editId: "M",
        computeNext: (base) => {
          const cap = analyzeSceneExplorationCapabilities(base).get("M")!;
          if (cap.mode !== "slide_on_segment") throw new Error("expected slide_on_segment");
          return Math.max(cap.tMin, Math.min(cap.tMax, 0.25));
        },
        verify: (base, next) => {
          const mOrig = toVec3(base.objects.find((o) => o.id === "M")!.xyz!);
          const mNext = toVec3(next.objects.find((o) => o.id === "M")!.xyz!);
          expect(Math.hypot(mNext[0] - mOrig[0], mNext[1] - mOrig[1], mNext[2] - mOrig[2])).toBeGreaterThan(0.05);
          const sec = next.objects.find((o) => o.id === "thiet_dien");
          expect(sec?.polygon?.length).toBeGreaterThanOrEqual(3);
        },
      },
      {
        sampleId: "khoang-cach-diem-mat-phang-nghieng",
        editId: "S",
        computeNext: (base) => {
          const cap = analyzeSceneExplorationCapabilities(base).get("S")!;
          if (cap.mode !== "slide_along_altitude") throw new Error("expected slide_along_altitude");
          return cap.initialValue + 1.2;
        },
        verify: (base, next) => {
          const hOrig = toVec3(base.objects.find((o) => o.id === "H")!.xyz!);
          const hNextObj = next.objects.find((o) => o.id === "H")!;
          const hNext = toVec3(hNextObj.xyz!);
          expect(Math.hypot(hNext[0] - hOrig[0], hNext[1] - hOrig[1], hNext[2] - hOrig[2])).toBeGreaterThan(0.05);
          const segAh = next.objects.find((o) => o.id === "doan_AH")!;
          expect(segAh.point_b).toEqual(hNextObj.xyz);
          const saSeg = next.objects.find((o) => o.id === "chieu_cao_SA")!;
          expect(saSeg.perpendicular_witness?.marker?.v).toBeDefined();
        },
      },
      {
        sampleId: "goc-nhi-dien-hai-mat-phang",
        editId: "S",
        computeNext: (base) => {
          const cap = analyzeSceneExplorationCapabilities(base).get("S")!;
          if (cap.mode !== "slide_along_altitude") throw new Error("expected slide_along_altitude");
          return cap.initialValue + 0.9;
        },
        verify: (base, next) => {
          const sOrig = toVec3(base.objects.find((o) => o.id === "S")!.xyz!);
          const sNext = toVec3(next.objects.find((o) => o.id === "S")!.xyz!);
          expect(Math.abs(sNext[2] - sOrig[2])).toBeGreaterThan(0.5);
          expect(next.objects.find((o) => o.id === "cos_nhi_dien")?.annotation).toBeUndefined();
        },
      },
      {
        sampleId: "khoang-cach-hai-duong-cheo-nhau",
        editId: "C",
        computeNext: (base) => {
          const cap = analyzeSceneExplorationCapabilities(base).get("C")!;
          if (cap.mode !== "scale_solid_dimension") throw new Error("expected scale_solid_dimension");
          return cap.initialValue + 1.5;
        },
        verify: (base, next) => {
          // Reactive diagonal center Q moves automatically with base resize of (A, C)
          const qOrig = toVec3(base.objects.find((o) => o.id === "Q")!.xyz!);
          const qNext = toVec3(next.objects.find((o) => o.id === "Q")!.xyz!);
          expect(Math.hypot(qNext[0] - qOrig[0], qNext[1] - qOrig[1], qNext[2] - qOrig[2])).toBeGreaterThan(0.1);
        },
      },
      {
        sampleId: "lang-tru-tam-giac-thiet-dien",
        editId: "N",
        computeNext: (base) => {
          const cap = analyzeSceneExplorationCapabilities(base).get("N")!;
          if (cap.mode !== "slide_on_segment") throw new Error("expected slide_on_segment");
          return Math.max(cap.tMin, Math.min(cap.tMax, 0.3));
        },
        verify: (_base, next) => {
          const sec = next.objects.find((o) => o.id === "thiet_dien");
          expect(sec?.polygon?.length).toBeGreaterThanOrEqual(3);
        },
      },
      {
        sampleId: "mat-cau-cat-mat-phang",
        editId: "mp_P",
        computeNext: (base) => {
          const cap = analyzeSceneExplorationCapabilities(base).get("mp_P")!;
          if (cap.mode !== "translate_plane_normal") throw new Error("expected translate_plane_normal");
          return Math.max(cap.minVal, Math.min(cap.maxVal, cap.initialValue * 0.6));
        },
        verify: (base, next) => {
          const cOrig = toNumber(base.objects.find((o) => o.id === "C")!.radius_sq!);
          const cNext = toNumber(next.objects.find((o) => o.id === "C")!.radius_sq!);
          expect(Math.abs(cNext - cOrig)).toBeGreaterThan(0.1);
        },
      },
      {
        sampleId: "oxyz-giao-diem-duong-mat",
        editId: "A",
        computeNext: (base) => {
          const cap = analyzeSceneExplorationCapabilities(base).get("A")!;
          if (cap.mode !== "slide_along_axis") throw new Error("expected slide_along_axis");
          return Math.min(cap.maxVal, cap.initialValue + 1.0);
        },
        verify: (base, next) => {
          const mpOrig = toVec3(base.objects.find((o) => o.id === "mp_P")!.normal!);
          const mpNext = toVec3(next.objects.find((o) => o.id === "mp_P")!.normal!);
          expect(Math.hypot(mpNext[0] - mpOrig[0], mpNext[1] - mpOrig[1], mpNext[2] - mpOrig[2])).toBeGreaterThan(0.01);
        },
      },
      {
        sampleId: "mat-phang-tiep-xuc-mat-cau",
        editId: "B",
        computeNext: (base) => {
          const cap = analyzeSceneExplorationCapabilities(base).get("B")!;
          if (cap.mode !== "drag_on_plane") throw new Error("expected drag_on_plane");
          return [
            cap.initialPoint[0] + cap.uAxis[0] * 0.8,
            cap.initialPoint[1] + cap.uAxis[1] * 0.8,
            cap.initialPoint[2] + cap.uAxis[2] * 0.8,
          ];
        },
        verify: (base, next) => {
          const bOrig = toVec3(base.objects.find((o) => o.id === "B")!.xyz!);
          const bNext = toVec3(next.objects.find((o) => o.id === "B")!.xyz!);
          expect(Math.hypot(bNext[0] - bOrig[0], bNext[1] - bOrig[1], bNext[2] - bOrig[2])).toBeGreaterThan(0.5);
        },
      },
      {
        sampleId: "hinh-non-cat-song-song-day",
        editId: "I",
        computeNext: (base) => {
          const cap = analyzeSceneExplorationCapabilities(base).get("I")!;
          if (cap.mode !== "slide_on_segment") throw new Error("expected slide_on_segment");
          return Math.max(cap.tMin, Math.min(cap.tMax, cap.initialValue - 0.15));
        },
        verify: (base, next) => {
          const cOrig = toNumber(base.objects.find((o) => o.id === "C")!.radius_sq!);
          const cNext = toNumber(next.objects.find((o) => o.id === "C")!.radius_sq!);
          expect(Math.abs(cNext - cOrig)).toBeGreaterThan(0.1);
        },
      },
      {
        sampleId: "chop-mat-cau-ngoai-tiep",
        editId: "S",
        computeNext: (base) => {
          const cap = analyzeSceneExplorationCapabilities(base).get("S")!;
          if (cap.mode !== "slide_along_altitude") throw new Error("expected slide_along_altitude");
          return cap.initialValue + 1.5;
        },
        verify: (base, next) => {
          const ballOrig = base.objects.find((o) => o.id === "cau_ngoai_tiep")!;
          const ballNext = next.objects.find((o) => o.id === "cau_ngoai_tiep")!;
          expect(toNumber(ballNext.radius_sq!)).toBeGreaterThan(toNumber(ballOrig.radius_sq!));
          const iNext = toVec3(next.objects.find((o) => o.id === "I")!.xyz!);
          const aNext = toVec3(ballNext.anchor!);
          expect(Math.hypot(iNext[0] - aNext[0], iNext[1] - aNext[1], iNext[2] - aNext[2])).toBeLessThan(1e-2);
        },
      },
      {
        // Resizing the base moves O: the axis Δ is recomputed through the new O, ⊥ (ABCD), and I = Δ ∩ (α) stays
        // equidistant from every vertex.
        sampleId: "chop-mat-cau-ngoai-tiep",
        editId: "B",
        computeNext: (base) => {
          const cap = analyzeSceneExplorationCapabilities(base).get("B")!;
          if (cap.mode !== "scale_solid_dimension") throw new Error("expected scale_solid_dimension");
          return cap.initialValue * 1.5;
        },
        verify: (base, next) => {
          const get = (id: string) => next.objects.find((o) => o.id === id)!;
          const axis = get("truc");
          const o = toVec3(get("O").xyz!);
          expect(axis.point && toVec3(axis.point)).toEqual(o);
          const dir = toVec3(axis.direction!);
          const n = toVec3(get("day").normal!);
          const cross = [dir[1] * n[2] - dir[2] * n[1], dir[2] * n[0] - dir[0] * n[2], dir[0] * n[1] - dir[1] * n[0]];
          expect(Math.hypot(...cross)).toBeLessThan(1e-9);
          const i = toVec3(get("I").xyz!);
          const d = (id: string) => { const p = toVec3(get(id).xyz!); return Math.hypot(p[0] - i[0], p[1] - i[1], p[2] - i[2]); };
          for (const v of ["A", "B", "C", "D"]) expect(d(v)).toBeCloseTo(d("S"), 9);
          expect(toVec3(get("B").xyz!)).not.toEqual(toVec3(base.objects.find((x) => x.id === "B")!.xyz!));
        },
      },
    ];

    for (const item of testEdits) {
      const base = bySampleId(item.sampleId);
      const snapshotBefore = JSON.stringify(base);
      const nextVal = item.computeNext(base);
      const res = evaluateExplorationScene(base, { [item.editId]: nextVal });
      expect(res.ok, `${item.sampleId}: ${res.reason}`).toBe(true);
      expect(res.scene).toBeDefined();
      expect(hopLeScene3D(res.scene!)).toBe(true);
      expect(JSON.stringify(base)).toBe(snapshotBefore);
      item.verify(base, res.scene!);
    }
  });

  it("fails closed on degenerate or non-finite configurations and leaves selection-only objects immutable", () => {
    const sphereBase = bySampleId("mat-cau-cat-mat-phang");
    const nonFinite = evaluateExplorationScene(sphereBase, { mp_P: Number.NaN });
    expect(nonFinite.ok).toBe(false);

    const degenerateScene: Scene3D = {
      events: [],
      free_objects: ["A", "B"],
      objects: [
        { id: "A", type: "point3", origin: "free", xyz: ["0", "0", "0"] } as SceneObject,
        { id: "B", type: "point3", origin: "free", xyz: ["0", "0", "0"] } as SceneObject,
        { id: "M", type: "point3", origin: "derived", producer: "construct_point.midpoint", depends: ["A", "B"], xyz: ["0", "0", "0"] } as SceneObject,
      ],
    };
    expect(evaluateExplorationScene(degenerateScene, { M: 0.5 }).ok).toBe(false);

    // Rejects selection-only overrides fail-closed without mutating base scene
    const selOnlyRes = evaluateExplorationScene(sphereBase, { cau: 99 });
    expect(selOnlyRes.ok).toBe(false);

    // Non-positive-t or external divide_segment (B on non-thiet-dien-truc) preserves t=2
    const coneAxisBase = bySampleId("non-thiet-dien-truc");
    const coneRes = evaluateExplorationScene(coneAxisBase, { A: 5 });
    expect(coneRes.ok).toBe(true);
    const coneB = toVec3(coneRes.scene!.objects.find((o) => o.id === "B")!.xyz!);
    expect(coneB[0]).toBeCloseTo(-5, 3);

    // Stripped midpoint label when sliding M away from 0.5 & WeakMap/incremental signature checks
    const tdBase = bySampleId("chop-thiet-dien-ba-diem");
    const tdMod = evaluateExplorationScene(tdBase, { M: 0.28 });
    expect(tdMod.ok).toBe(true);
    const mLabel = tdMod.scene!.objects.find((o) => o.id === "M")!.label ?? "";
    expect(/trung\s*điểm/iu.test(mLabel)).toBe(false);
    const tdSub = withSubEntities(tdBase);
    expect(explorationTopologySignature(tdSub)).toBe(explorationTopologySignature(tdBase));
    expect(updateSubEntitiesIncremental(tdSub, tdMod.scene!, tdMod.dirtyIds!)).not.toBeNull();
  });

  it("manages 1-drag = 1-transaction undo/redo/restore history cleanly", () => {
    const s0 = createExplorationHistory();
    expect(s0.isModified).toBe(false);
    expect(s0.past.length).toBe(0);

    // No-op change ignores duplicate state
    const s1 = commitExplorationTransaction(s0, "M", 0.65);
    expect(s1.isModified).toBe(true);
    expect(s1.past.length).toBe(1);
    expect(commitExplorationTransaction(s1, "M", 0.65)).toBe(s1);

    const s2 = commitExplorationTransaction(s1, "N", 0.4);
    expect(s2.past.length).toBe(2);
    expect(s2.future.length).toBe(0);

    const u1 = undoExploration(s2);
    expect(u1.present).toEqual({ M: 0.65 });
    expect(u1.future.length).toBe(1);
    expect(u1.isModified).toBe(true);

    const u2 = undoExploration(u1);
    expect(u2.present).toEqual({});
    expect(u2.isModified).toBe(false);
    expect(u2.future.length).toBe(2);
    expect(undoExploration(u2)).toBe(u2);

    const r1 = redoExploration(u2);
    expect(r1.present).toEqual({ M: 0.65 });
    expect(r1.isModified).toBe(true);

    // New edit clears future stack
    const s3 = commitExplorationTransaction(r1, "S", 5.5);
    expect(s3.future.length).toBe(0);

    const restored = restoreExplorationOriginal();
    expect(restored).toEqual(createExplorationHistory());
  });

  it("enforces semantic center/bisector/foot locks (O, Q, M, non-O names) and keeps axial curve sliders (I, M) editable with live witnesses", async () => {
    const {
      verifySceneMathematicalConsistency,
      resolveCertifiedRightAngleMarkers,
      inheritTopologyPreservingPolicyCaches,
      buildPedagogicalConstructionPlan,
      getSemanticConstructionContract,
    } = await import("./scene3d-semantic-policy");

    // 1. Point O in chop-thiet-dien-ba-diem & chop-mat-cau-ngoai-tiep is a dependent diagonal center, never an independent slider
    for (const id of ["chop-thiet-dien-ba-diem", "chop-mat-cau-ngoai-tiep"]) {
      const sc = bySampleId(id);
      const oCap = analyzeSceneExplorationCapabilities(sc).get("O");
      expect(oCap?.mode, `${id} -> O`).toBe("selection_only");
      if (oCap && oCap.mode === "selection_only") {
        expect(oCap.classification).toBe("DEPENDENT_REACTIVE");
        expect(oCap.reason).toBe("polygon_diagonal_center");
      }
      expect(evaluateExplorationScene(sc, { O: 0.25 }).ok).toBe(false);
    }

    // Resizing S / B on chop-mat-cau-ngoai-tiep updates bisector midpoint M, O, circumcenter I without contradiction.
    // C178: the library sample keeps one mediator plane (of SA); the three-plane midpoints M_AB/M_AD are still locked
    // on the frozen pre-C178 copy, which live problems can still produce.
    const frozenCaps = analyzeSceneExplorationCapabilities(structuredClone(frozenCircumsphere.sample.envelope.scene3d) as unknown as Scene3D);
    for (const bid of ["M", "M_AB", "M_AD"]) {
      expect(frozenCaps.get(bid)?.mode, `frozen -> ${bid}`).toBe("selection_only");
    }
    const circSc = bySampleId("chop-mat-cau-ngoai-tiep");
    const circCaps = analyzeSceneExplorationCapabilities(circSc);
    for (const bid of ["M", "I"]) {
      expect(circCaps.get(bid)?.mode).toBe("selection_only");
    }
    const circMoved = evaluateExplorationScene(circSc, { S: 6.5 });
    expect(circMoved.ok).toBe(true);
    const circObjs = new Map(circMoved.scene!.objects.map((o) => [o.id, o]));
    const sNew = toVec3(circObjs.get("S")!.xyz!);
    const aNew = toVec3(circObjs.get("A")!.xyz!);
    const cNew = toVec3(circObjs.get("C")!.xyz!);
    const oNew = toVec3(circObjs.get("O")!.xyz!);
    const mNew = toVec3(circObjs.get("M")!.xyz!);
    expect(Math.hypot(oNew[0] - (aNew[0] + cNew[0]) / 2, oNew[1] - (aNew[1] + cNew[1]) / 2, oNew[2] - (aNew[2] + cNew[2]) / 2)).toBeLessThan(1e-5);
    expect(Math.hypot(mNew[0] - (sNew[0] + aNew[0]) / 2, mNew[1] - (sNew[1] + aNew[1]) / 2, mNew[2] - (sNew[2] + aNew[2]) / 2)).toBeLessThan(1e-5);
    // I = SC ∩ (α) stays the midpoint of SC (circumcentre) after resizing.
    const iNew = toVec3(circObjs.get("I")!.xyz!);
    expect(Math.hypot(iNew[0] - (sNew[0] + cNew[0]) / 2, iNew[1] - (sNew[1] + cNew[1]) / 2, iNew[2] - (sNew[2] + cNew[2]) / 2)).toBeLessThan(1e-5);
    expect(verifySceneMathematicalConsistency(circMoved.scene!).valid).toBe(true);

    // 2. Non-"O" renamed diagonal center + perpendicular bisector must receive identical semantic locks (no name hardcoding)
    const renamedSquare = {
      ...bySampleId("chop-mat-cau-ngoai-tiep"),
      objects: bySampleId("chop-mat-cau-ngoai-tiep").objects.map((o) => {
        const rename = (s: string | undefined) => (s === "O" ? "G_diag" : s === "M" ? "P_bis" : s);
        const clone = structuredClone(o) as any;
        clone.id = rename(clone.id);
        if (Array.isArray(clone.depends)) clone.depends = clone.depends.map(rename);
        if (Array.isArray(clone.vertex_ids)) clone.vertex_ids = clone.vertex_ids.map(rename);
        return clone;
      }),
    };
    const renamedCaps = analyzeSceneExplorationCapabilities(renamedSquare);
    expect(renamedCaps.get("G_diag")).toMatchObject({ mode: "selection_only", classification: "DEPENDENT_REACTIVE", reason: "polygon_diagonal_center" });
    expect(renamedCaps.get("P_bis")).toMatchObject({ mode: "selection_only", classification: "DEPENDENT_REACTIVE", reason: "perpendicular_bisector_midpoint" });

    // 3. Axial curve sliders I (hinh-non-cat-song-song-day) and M (tru-thiet-dien-tron) stay slide_on_segment & preserve perpendicular witness
    const coneSc = bySampleId("hinh-non-cat-song-song-day");
    expect(analyzeSceneExplorationCapabilities(coneSc).get("I")?.mode).toBe("slide_on_segment");
    const coneSlid = evaluateExplorationScene(coneSc, { I: 0.28 });
    expect(coneSlid.ok).toBe(true);
    const coneWitnessObj = coneSlid.scene!.objects.find((o) => o.id === "goc_SO_IM")!;
    expect(coneWitnessObj.perpendicular_witness).toBeDefined();
    expect(verifySceneMathematicalConsistency(coneSlid.scene!).valid).toBe(true);
    expect(analyzeSceneExplorationCapabilities(bySampleId("tru-thiet-dien-tron")).get("M")?.mode).toBe("slide_on_segment");

    // 4. Point Q in khoang-cach-hai-duong-cheo-nhau is locked (foot of common perpendicular), and resizing S updates P, Q, & witnesses
    const skewSc = bySampleId("khoang-cach-hai-duong-cheo-nhau");
    const skewCaps = analyzeSceneExplorationCapabilities(skewSc);
    expect(skewCaps.get("Q")?.mode).toBe("selection_only");
    expect(skewCaps.get("P")?.mode).toBe("selection_only");
    const skewResized = evaluateExplorationScene(skewSc, { S: 6.2 });
    expect(skewResized.ok).toBe(true);
    const skObjs = new Map(skewResized.scene!.objects.map((o) => [o.id, o]));
    const pPt = toVec3(skObjs.get("P")!.xyz!);
    const qPt = toVec3(skObjs.get("Q")!.xyz!);
    const sPt = toVec3(skObjs.get("S")!.xyz!);
    const cPt = toVec3(skObjs.get("C")!.xyz!);
    const bPt = toVec3(skObjs.get("B")!.xyz!);
    const dPt = toVec3(skObjs.get("D")!.xyz!);
    const pq = [pPt[0] - qPt[0], pPt[1] - qPt[1], pPt[2] - qPt[2]];
    const scVec = [cPt[0] - sPt[0], cPt[1] - sPt[1], cPt[2] - sPt[2]];
    const bdVec = [dPt[0] - bPt[0], dPt[1] - bPt[1], dPt[2] - bPt[2]];
    expect(Math.abs(pq[0] * scVec[0] + pq[1] * scVec[1] + pq[2] * scVec[2])).toBeLessThan(1e-6);
    expect(Math.abs(pq[0] * bdVec[0] + pq[1] * bdVec[1] + pq[2] * bdVec[2])).toBeLessThan(1e-6);
    const kcObj = skObjs.get("kc_SC_BD")!;
    expect(kcObj.exact).toBeUndefined();
    expect(kcObj.value).toBeUndefined();
    expect(kcObj.perpendicular_witness).toBeDefined();
    expect(skObjs.get("goc_PQ_SC")!.perpendicular_witness).toBeDefined();
    expect(skObjs.get("goc_PQ_BD")!.perpendicular_witness).toBeDefined();
    expect(verifySceneMathematicalConsistency(skewResized.scene!).valid).toBe(true);

    // 5. Broken orthogonality strips perpendicular_witness, strips exact/value, drops right-angle marker & prevents incremental resurrection
    const baseF = {
      display_role: "visual_owner" as const,
      dependency_edges: [],
      parent: null,
      display_group: ["given"],
      visual_transform: { translate: [0, 0, 0] as [number, number, number], scale: 1 },
      formation_roles: [],
      computational_depends: [],
      visible_prerequisites: [],
      occludes_edges: false,
    };
    const tdBaseShell = bySampleId("chop-thiet-dien-ba-diem");
    const tiltedScene: Scene3D = {
      ...structuredClone(tdBaseShell),
      events: [{ step_index: 0, action: "INIT" as const, object: null, depends: [], explanation: "init", objects: ["A", "B", "M", "ab", "Z", "az", "goc_AB_AZ"] }],
      free_objects: ["A", "B", "Z"],
      objects: [
        { ...baseF, id: "A", type: "point3", render: "point_marker", origin: "free", producer: null, depends: [], xyz: ["0", "0", "0"], label: "A" } as unknown as SceneObject,
        { ...baseF, id: "B", type: "point3", render: "point_marker", origin: "free", producer: null, depends: [], xyz: ["4", "0", "0"], label: "B" } as unknown as SceneObject,
        { ...baseF, id: "M", type: "point3", render: "point_marker", origin: "derived", producer: "construct_point.midpoint", depends: ["A", "B"], xyz: ["2", "0", "0"], label: "M" } as unknown as SceneObject,
        { ...baseF, id: "ab", type: "segment3", render: "segment", origin: "derived", producer: "construct_segment", depends: ["A", "B"], endpoint_ids: ["A", "B"], point_a: ["0", "0", "0"], point_b: ["4", "0", "0"], endpoints: [["0", "0", "0"], ["4", "0", "0"]], label: "AB" } as unknown as SceneObject,
        { ...baseF, id: "Z", type: "point3", render: "point_marker", origin: "free", producer: null, depends: [], xyz: ["0", "3", "0"], label: "Z" } as unknown as SceneObject,
        {
          ...baseF,
          id: "az",
          type: "segment3",
          render: "segment",
          origin: "derived",
          producer: "construct_segment",
          depends: ["A", "Z"],
          endpoint_ids: ["A", "Z"],
          point_a: ["0", "0", "0"],
          point_b: ["0", "3", "0"],
          endpoints: [["0", "0", "0"], ["0", "3", "0"]],
          label: "AZ",
          perpendicular_witness: { relation: "line_perpendicular_line", from: "Z", foot: ["0", "0", "0"], on: "ab", marker: { u: ["1", "0", "0"], v: ["0", "1", "0"] } },
        } as unknown as SceneObject,
        {
          ...baseF,
          id: "goc_AB_AZ",
          type: "quantity",
          render: "readout",
          display_role: "measurement",
          origin: "derived",
          producer: "measure.angle_cos_sq",
          depends: ["ab", "az"],
          exact: "0",
          value: "0",
          label: "cos²(AB, AZ)",
          perpendicular_witness: { relation: "line_perpendicular_line", from: "Z", foot: ["0", "0", "0"], on: "ab", marker: { u: ["1", "0", "0"], v: ["0", "1", "0"] } },
        } as unknown as SceneObject,
      ],
    };
    const origSub = withSubEntities(tiltedScene);
    const brokenEval = evaluateExplorationScene(tiltedScene, { Z: [1.5, 3, 0] });
    expect(brokenEval.ok).toBe(true);
    const brokenAz = brokenEval.scene!.objects.find((o) => o.id === "az")!;
    const brokenQty = brokenEval.scene!.objects.find((o) => o.id === "goc_AB_AZ")!;
    expect(brokenAz.perpendicular_witness).toBeUndefined();
    expect(brokenQty.perpendicular_witness).toBeUndefined();
    expect(brokenQty.exact).toBeUndefined();
    expect(brokenQty.value).toBeUndefined();
    expect(verifySceneMathematicalConsistency(brokenEval.scene!).valid).toBe(true);
    expect(resolveCertifiedRightAngleMarkers(brokenEval.scene!, brokenEval.scene!.objects)).toEqual([]);
    expect(updateSubEntitiesIncremental(origSub, brokenEval.scene!, brokenEval.dirtyIds!, tiltedScene)).toBeNull();
    expect(withSubEntities(brokenEval.scene!).objects.find((o) => o.id === "az")!.perpendicular_witness).toBeUndefined();

    // 6. Semantic cache safety: _pedPlanCache shared when topo matches, _semanticContractCache NOT copied onto mutated scene
    const tdBase = bySampleId("chop-thiet-dien-ba-diem");
    const tdSub = withSubEntities(tdBase);
    const basePlan = buildPedagogicalConstructionPlan(tdSub);
    const baseContract = getSemanticConstructionContract(tdSub);
    const tdMoved = evaluateExplorationScene(tdBase, { M: 0.25 });
    expect(tdMoved.ok).toBe(true);
    const movedSub = updateSubEntitiesIncremental(tdSub, tdMoved.scene!, tdMoved.dirtyIds!, tdBase)!.scene;
    inheritTopologyPreservingPolicyCaches(movedSub, tdSub);
    expect(buildPedagogicalConstructionPlan(movedSub).steps).toBe(basePlan.steps);
    expect(getSemanticConstructionContract(movedSub)).not.toBe(baseContract);

    // 7. Cube "đều" sanitization & skew intersect_line_line fail-closed
    const cubeBase = bySampleId("lap-phuong-thiet-dien-bat-ky");
    const cubeMoved = evaluateExplorationScene(cubeBase, { M: 0.12 });
    expect(cubeMoved.ok).toBe(true);
    const secMoved = cubeMoved.scene!.objects.find((o) => o.type === "section");
    if (secMoved?.label) {
      expect(/đều/iu.test(secMoved.label)).toBe(false);
    }

    const skewLineScene: Scene3D = {
      ...structuredClone(tdBaseShell),
      events: [{ step_index: 0, action: "INIT" as const, object: null, depends: [], explanation: "init", objects: ["A", "B", "C", "D", "l1", "l2", "X"] }],
      free_objects: ["A", "B", "C", "D"],
      objects: [
        { ...baseF, id: "A", type: "point3", render: "point_marker", origin: "free", producer: null, depends: [], xyz: ["0", "0", "0"], label: "A" } as unknown as SceneObject,
        { ...baseF, id: "B", type: "point3", render: "point_marker", origin: "free", producer: null, depends: [], xyz: ["2", "0", "0"], label: "B" } as unknown as SceneObject,
        { ...baseF, id: "C", type: "point3", render: "point_marker", origin: "free", producer: null, depends: [], xyz: ["1", "-1", "-1"], label: "C" } as unknown as SceneObject,
        { ...baseF, id: "D", type: "point3", render: "point_marker", origin: "free", producer: null, depends: [], xyz: ["1", "1", "1"], label: "D" } as unknown as SceneObject,
        { ...baseF, id: "l1", type: "line3", render: "line", origin: "derived", producer: "construct_line.two_points", depends: ["A", "B"], point: ["0", "0", "0"], direction: ["2", "0", "0"], label: "l1" } as SceneObject,
        { ...baseF, id: "l2", type: "line3", render: "line", origin: "derived", producer: "construct_line.two_points", depends: ["C", "D"], point: ["1", "-1", "-1"], direction: ["0", "2", "2"], label: "l2" } as SceneObject,
        { ...baseF, id: "X", type: "point3", render: "point_marker", origin: "derived", producer: "construct_point.intersect_line_line", depends: ["l1", "l2"], xyz: ["1", "0", "0"], label: "X" } as SceneObject,
      ],
    };
    const skewFail = evaluateExplorationScene(skewLineScene, { D: [2, 3, 1] });
    expect(skewFail.ok).toBe(false);
    expect(skewFail.reason).toContain("skew_lines");
  });
});
