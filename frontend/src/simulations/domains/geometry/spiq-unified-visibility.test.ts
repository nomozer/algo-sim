import { describe, expect, it } from "vitest";
import { loadLegacySamplePayloads, loadPublicSamplePayloads } from "../../../data/sample-loader";
import { renderIllustrationMode } from "./illustration/illustration-renderer";
import { resolveVisibleEqualSegmentMarks } from "./scene3d-annotations";
import { auxiliaryHiddenAt } from "./scene3d-auxiliary";
import {
  attachHybridViewToScene,
  certifiedHybridGivenDimensions,
  normalizeSceneSemanticContract,
  objectsAt,
  stepCount,
  type Scene3D,
  type SceneObject,
} from "./scene3d-model";
import {
  buildPedagogicalConstructionPlan,
  isObjectActiveAtStepByContract,
  normalizeOfficialSampleSemanticContract,
  resolvePlaneSectionVisibility,
  resolveStepVisualRoles,
  resolveVerifiedAngleArcs,
} from "./scene3d-semantic-policy";

function buildMultiIntervalReversibleScene(): Scene3D {
  return {
    free_objects: ["A", "B", "C", "H"],
    semantic_presentation_contract: {
      schema_version: "semantic-presentation-contract/1",
      lifecycle_schema: "active-windows/2",
      authoritative_pedagogy: true,
    },
    objects: [
      {
        id: "A",
        label: "A",
        type: "point3",
        origin: "free",
        render: "point_marker",
        producer: null,
        depends: [],
        xyz: ["0", "0", "0"],
        visibility_lifecycle: {
          first_step: 0,
          hide_after_step: null,
          active_windows: [[0, 4]],
          reappear_steps: [],
          pedagogical_role: "direct_goal_witness",
        },
      },
      {
        id: "B",
        label: "B",
        type: "point3",
        origin: "free",
        render: "point_marker",
        producer: null,
        depends: [],
        xyz: ["2", "0", "0"],
        visibility_lifecycle: {
          first_step: 0,
          hide_after_step: null,
          active_windows: [[0, 4]],
          reappear_steps: [],
          pedagogical_role: "direct_goal_witness",
        },
      },
      {
        id: "C",
        label: "C",
        type: "point3",
        origin: "free",
        render: "point_marker",
        producer: null,
        depends: [],
        xyz: ["0", "2", "0"],
        visibility_lifecycle: {
          first_step: 0,
          hide_after_step: null,
          active_windows: [[0, 4]],
          reappear_steps: [],
          pedagogical_role: "direct_goal_witness",
        },
      },
      {
        id: "H",
        label: "H",
        type: "point3",
        origin: "derived",
        render: "point_marker",
        producer: "op.midpoint",
        visual_role: "construction",
        depends: ["A", "B", "C"],
        xyz: ["1", "1", "0"],
        visibility_lifecycle: {
          first_step: 1,
          hide_after_step: 1,
          active_windows: [
            [1, 1],
            [3, 4],
          ],
          reappear_steps: [3, 4],
          pedagogical_role: "scaffolding_helper",
        },
      },
      {
        id: "pl_aux",
        label: "(P)",
        type: "plane3",
        origin: "derived",
        render: "surface",
        producer: "op.plane_from_points",
        visual_role: "cutting_plane",
        depends: ["A", "B", "H"],
        point: ["0", "0", "0"],
        normal: ["0", "0", "1"],
        visibility_lifecycle: {
          first_step: 1,
          hide_after_step: 2,
          active_windows: [[1, 2]],
          reappear_steps: [],
          pedagogical_role: "cutting_plane",
        },
      },
      {
        id: "sec_closed",
        label: "TD",
        type: "section",
        origin: "derived",
        render: "polygon",
        producer: "op.polyhedron_plane_section",
        visual_role: "section",
        depends: ["pl_aux"],
        closed: true,
        polygon: [
          ["0", "0", "0"],
          ["2", "0", "0"],
          ["0", "2", "0"],
        ],
        visibility_lifecycle: {
          first_step: 3,
          hide_after_step: null,
          active_windows: [[3, 4]],
          reappear_steps: [],
          pedagogical_role: "section_witness",
        },
      },
    ],
    events: [
      { action: "CREATE", object: "A", step_index: 0, depends: [], explanation: "A" },
      { action: "CREATE", object: "B", step_index: 0, depends: [], explanation: "B" },
      { action: "CREATE", object: "C", step_index: 0, depends: [], explanation: "C" },
      { action: "CREATE", object: "H", step_index: 1, depends: ["A", "B"], explanation: "H" },
      { action: "CREATE", object: "pl_aux", step_index: 1, depends: ["A", "B", "H"], explanation: "P" },
      { action: "CREATE", object: "sec_closed", step_index: 3, depends: ["pl_aux"], explanation: "TD" },
    ],
    formation: {
      steps: [
        { step_index: 0, visible_ids: ["A", "B", "C"], created_ids: ["A", "B", "C"], readout_ids: [], focus_ids: ["A", "B", "C"], learner_text: "Dựng tam giác ABC." },
        { step_index: 1, visible_ids: ["A", "B", "C", "H", "pl_aux"], created_ids: ["H", "pl_aux"], readout_ids: [], focus_ids: ["H", "pl_aux"], learner_text: "Dựng hình phụ H và (P)." },
        { step_index: 2, visible_ids: ["A", "B", "C", "pl_aux"], retired_ids: ["H"], readout_ids: [], focus_ids: ["pl_aux"], learner_text: "Ẩn H ở bước trung gian." },
        { step_index: 3, visible_ids: ["A", "B", "C", "H", "sec_closed"], retired_ids: ["pl_aux"], reappear_ids: ["H"], readout_ids: [], focus_ids: ["H", "sec_closed"], formation_roles: ["CLOSE_SECTION"], learner_text: "Khép thiết diện và dùng lại H." },
        { step_index: 4, visible_ids: ["A", "B", "C", "H", "sec_closed"], readout_ids: [], focus_ids: ["sec_closed"], learner_text: "Hoàn thiện bước cuối." },
      ],
    },
  };
}

function visibleStateSignature(scene: Scene3D, step: number, showAux: boolean): string {
  const active = objectsAt(scene, step);
  const hidden = auxiliaryHiddenAt(scene, step, showAux, null);
  return active
    .filter((o) => {
      if (hidden.has(o.id)) return false;
      if (o.type === "plane3") {
        return resolvePlaneSectionVisibility(scene, o, step, showAux, null).visible;
      }
      return true;
    })
    .map((o) => o.id)
    .sort()
    .join(",");
}

function buildStudentAngleScene(goalKind: "angle_line_plane" | "angle_plane_plane", invalidMeta = false): Scene3D {
  return {
    free_objects: ["K", "B", "C"],
    chart_metric: [
      ["1", "0", "0"],
      ["0", "1", "0"],
      ["0", "0", "1"],
    ],
    semantic_presentation_contract: {
      schema_version: "semantic-presentation-contract/1",
      lifecycle_schema: "active-windows/2",
      authoritative_pedagogy: true,
    },
    objects: [
      { id: "K", label: "K", type: "point3", origin: "free", render: "point_marker", producer: null, depends: [], xyz: ["0", "0", "0"] },
      { id: "B", label: "B", type: "point3", origin: "free", render: "point_marker", producer: null, depends: [], xyz: ["2", "0", "0"] },
      { id: "C", label: "C", type: "point3", origin: "derived", render: "point_marker", producer: "op.point", xyz: ["2", "0", "2"], depends: ["B"] },
      {
        id: "seg_r1",
        label: "KC",
        type: "segment3",
        origin: "derived",
        render: "segment",
        producer: "op.segment",
        depends: ["K", "C"],
        endpoint_ids: ["K", "C"],
        point_a: ["0", "0", "0"],
        point_b: ["2", "0", "2"],
      },
      {
        id: "seg_r2",
        label: "KB",
        type: "segment3",
        origin: "derived",
        render: "segment",
        producer: "op.segment",
        depends: ["K", "B"],
        endpoint_ids: ["K", "B"],
        point_a: ["0", "0", "0"],
        point_b: ["2", "0", "0"],
      },
      {
        // Student projection strips q.value and answer prose!
        id: "kq_goal",
        label: "Góc cần tìm",
        type: "quantity",
        origin: "derived",
        render: "readout",
        producer: "op.angle",
        depends: ["K", "B", "C"],
        annotation: { kind: "angle", subject_ids: ["seg_r1", "seg_r2"], anchor: "witness" },
      },
    ],
    events: [
      { action: "CREATE", object: "K", step_index: 0, depends: [], explanation: "K" },
      { action: "CREATE", object: "B", step_index: 0, depends: [], explanation: "B" },
      { action: "CREATE", object: "C", step_index: 0, depends: ["B"], explanation: "C" },
      { action: "CREATE", object: "seg_r1", step_index: 1, depends: ["K", "C"], explanation: "KC" },
      { action: "CREATE", object: "seg_r2", step_index: 1, depends: ["K", "B"], explanation: "KB" },
    ],
    formation: {
      steps: [
        { step_index: 0, visible_ids: ["K", "B", "C"], readout_ids: [], focus_ids: ["K", "B", "C"], learner_text: "Xác định các điểm." },
        {
          step_index: 1,
          visible_ids: ["K", "B", "C", "seg_r1", "seg_r2"],
          readout_ids: ["kq_goal"],
          focus_ids: ["seg_r1", "seg_r2"],
          learner_text: "Quan sát góc giữa hai tia KC và KB tại K.",
          angle_witness_meta: {
            goal_id: "n_goal_1",
            goal_kind: goalKind,
            arc_expected: true,
            is_obtuse: false,
            vertex_id: "K",
            apex_id: "K",
            foot_id: "K",
            ray1_id: "seg_r1",
            ray2_id: "seg_r2",
            tip1_id: invalidMeta ? "K" : "C",
            tip2_id: invalidMeta ? "K" : "B",
          },
        },
      ],
    },
  };
}

describe("SPIQ Unified Frontend Visibility & Student Angle Witness", () => {
  it("keeps named intersections active at their reordered construction event", async () => {
    const samples = [
      ...(await loadPublicSamplePayloads()).values(),
      ...(await loadLegacySamplePayloads()).values(),
    ];
    const observations: string[] = [];
    const hidden: string[] = [];
    for (const sample of samples) {
      const scene = (sample.envelope as unknown as { scene3d: Scene3D }).scene3d;
      const plan = buildPedagogicalConstructionPlan(scene);
      for (const step of plan.steps) {
        for (const id of step.targetIds) {
          const point = plan.scene.objects.find((obj) => obj.id === id);
          if (point?.type !== "point3" || !point.notation || !point.visibility_lifecycle
            || point.construction_lineage?.mode !== "algebraic_line_plane_intersection") continue;
          const visible = resolveStepVisualRoles(plan.scene, step.anchor).get(id)?.visible;
          const ref = `${sample.id}/${id}@${step.anchor}`;
          observations.push(ref);
          if (!visible) hidden.push(ref);
          if (step.startAnchor > 0 && point.visibility_lifecycle.first_step >= step.startAnchor) {
            expect(isObjectActiveAtStepByContract(plan.scene, point, step.startAnchor - 1), ref).toBe(false);
          }
        }
      }
    }
    expect(observations.length).toBeGreaterThan(0);
    expect(hidden).toEqual([]);
  });

  it("enforces multi-interval active_windows, hide_after_step, and superseded helper rules", () => {
    const sc = buildMultiIntervalReversibleScene();
    const byId = new Map(sc.objects.map((o) => [o.id, o]));
    const h = byId.get("H") as SceneObject;
    expect(isObjectActiveAtStepByContract(sc, h, 0)).toBe(false);
    expect(isObjectActiveAtStepByContract(sc, h, 1)).toBe(true);
    expect(isObjectActiveAtStepByContract(sc, h, 2)).toBe(false);
    expect(isObjectActiveAtStepByContract(sc, h, 3)).toBe(true);
    expect(isObjectActiveAtStepByContract(sc, h, 4)).toBe(true);

    const superseded: SceneObject = {
      ...h,
      id: "sup",
      visual_role: "superseded_math_helper",
      visibility_lifecycle: { first_step: 0, hide_after_step: null, active_windows: [[0, 4]], reappear_steps: [] },
    };
    expect(isObjectActiveAtStepByContract(sc, superseded, 1)).toBe(false);
  });

  it("guarantees stateless reversibility across 0->N->0, random jumps, and anPhu toggle", () => {
    const sc = buildMultiIntervalReversibleScene();
    const total = stepCount(sc);
    expect(total).toBe(5);

    const expectedAuxOn: string[] = [];
    const expectedAuxOff: string[] = [];
    for (let s = 0; s < total; s += 1) {
      expectedAuxOn.push(visibleStateSignature(sc, s, true));
      expectedAuxOff.push(visibleStateSignature(sc, s, false));
    }

    // Forward -> backward -> random jumps
    const jumpSeq = [0, 1, 2, 3, 4, 3, 2, 1, 0, 4, 2, 0, 3, 1];
    for (const s of jumpSeq) {
      expect(visibleStateSignature(sc, s, true)).toBe(expectedAuxOn[s]);
      expect(visibleStateSignature(sc, s, false)).toBe(expectedAuxOff[s]);
    }
    // Cutting plane pl_aux is visible at steps 1-2 (with aux shown) and retired once sec_closed closes at step 3
    expect(expectedAuxOn[1]).toContain("pl_aux");
    expect(expectedAuxOn[3]).not.toContain("pl_aux");
    // Shared H retires at step 2 and cleanly reappears at step 3
    expect(expectedAuxOn[2]).not.toContain("H");
    expect(expectedAuxOn[3]).toContain("H");
  });

  it("renders verified angle_line_plane and angle_plane_plane arcs from angle_witness_meta even in Student mode with stripped q.value", () => {
    const expectedKind = {
      angle_line_plane: "line_plane",
      angle_plane_plane: "dihedral",
    } as const;
    for (const kind of ["angle_line_plane", "angle_plane_plane"] as const) {
      const sc = buildStudentAngleScene(kind, false);
      const vis = objectsAt(sc, 1);
      const arcs = resolveVerifiedAngleArcs(sc, vis, { stepIndex: 1 });
      expect(arcs.length).toBe(1);
      expect(arcs[0]?.vertexId).toBe("K");
      expect(arcs[0]?.kind).toBe(expectedKind[kind]);
    }

    // Fail-closed when angle_witness_meta rays degenerate to vertex K == tip
    const invalidSc = buildStudentAngleScene("angle_line_plane", true);
    const arcsBad = resolveVerifiedAngleArcs(invalidSc, objectsAt(invalidSc, 1), { stepIndex: 1 });
    expect(arcsBad.length).toBe(0);
  });

  it("hydrates and normalizes all 22 official samples to active-windows/2 and retires closed interior section cutting planes", async () => {
    const pub = await loadPublicSamplePayloads();
    const leg = await loadLegacySamplePayloads();
    const allSamples = new Map([...pub.entries(), ...leg.entries()]);
    expect(allSamples.size).toBe(22);

    const closedInteriorSectionSlugs = new Set([
      "thiet-dien-chop",
      "mat-cheo-sac",
      "chop-thiet-dien-ba-diem",
      "lap-phuong-thiet-dien-bat-ky",
      "lang-tru-tam-giac-thiet-dien",
    ]);

    for (const [id, rec] of allSamples.entries()) {
      const sc = normalizeOfficialSampleSemanticContract((rec.envelope as unknown as { scene3d: Scene3D }).scene3d);
      expect(sc.semantic_presentation_contract?.lifecycle_schema).toBe("active-windows/2");
      expect(sc.semantic_presentation_contract?.authoritative_pedagogy).toBe(true);

      const n = stepCount(sc);
      if (closedInteriorSectionSlugs.has(id) && n > 0) {
        const lastIdx = n - 1;
        const cutPlanes = sc.objects.filter((o) => o.visual_role === "cutting_plane");
        expect(cutPlanes.length).toBeGreaterThan(0);
        for (const cp of cutPlanes) {
          expect(isObjectActiveAtStepByContract(sc, cp, lastIdx)).toBe(false);
        }
      }
    }
  });

  it("keeps persistent objects visible when step-split expands formation.steps beyond final active_window", () => {
    const base = buildMultiIntervalReversibleScene();
    const expanded: Scene3D = {
      ...base,
      formation: {
        steps: [
          ...(base.formation?.steps ?? []),
          {
            step_index: 5,
            visible_ids: ["A", "B", "C", "H", "sec_closed"],
            focus_ids: ["sec_closed"],
            readout_ids: [],
            retired_ids: [],
            learner_text: "Bước 6: Quan sát thiết diện.",
          },
        ],
      },
    };
    const byId = new Map(expanded.objects.map((o) => [o.id, o]));
    // A has hide_after_step: null, active_windows: [[0, 4]] -> persists to step 5
    expect(isObjectActiveAtStepByContract(expanded, byId.get("A") as SceneObject, 5)).toBe(true);
    // pl_aux has hide_after_step: 2, active_windows: [[1, 2]] -> remains retired at step 5
    expect(isObjectActiveAtStepByContract(expanded, byId.get("pl_aux") as SceneObject, 5)).toBe(false);
  });

  it("enforces C173 unified parity: curved cap suppression (3D+2D), floating tick suppression, retired non-plane hiding, hybrid height/radius givens & non-mutating normalization", () => {
    const capScene: Scene3D = {
      free_objects: ["O", "S"],
      objects: [
        { id: "O", type: "point3", label: "O", origin: "free", render: "point_marker", depends: [], xyz: ["0", "0", "0"] },
        { id: "S", type: "point3", label: "S", origin: "free", render: "point_marker", depends: [], xyz: ["0", "0", "6"] },
        { id: "M", type: "point3", label: "M", origin: "derived", render: "point_marker", depends: ["O", "S"], xyz: ["0", "0", "3"] },
        { id: "cone_main", type: "curved_solid", curved_kind: "cone", label: "Hình nón", origin: "free", render: "curved_solid", depends: ["O", "S"], anchor: ["0", "0", "0"], apex_or_top: ["0", "0", "6"], radius_sq: "9", height_sq: "36" },
        { id: "pl_cap_base", type: "plane3", label: "(O)", notation: "(O)", origin: "free", render: "surface", depends: [], surface_role: "CUTTING_PLANE", formation_roles: ["CONSTRUCT_CUTTING_OBJECT"], point: ["0", "0", "0"], normal: ["0", "0", "1"] },
        { id: "seg_axis", type: "segment3", label: "SO", origin: "derived", render: "segment", depends: ["S", "O"], endpoint_ids: ["S", "O"], formation_roles: ["CONSTRUCT_HEIGHT"] },
        {
          id: "circ_great_helper",
          type: "circle3",
          label: "Vòng tròn lớn phụ",
          origin: "derived",
          render: "circle",
          depends: ["cone_main"],
          center: ["0", "0", "3"],
          normal: ["1", "0", "0"],
          radius_sq: "9",
          visual_role: "construction_helper",
          visibility_lifecycle: { first_step: 1, hide_after_step: 1, active_windows: [[1, 1]], reappear_steps: [] },
        },
      ],
      equal_segment_marks: [
        { step_index: 2, midpoint_id: "M", point_a: ["0", "0", "0"], midpoint: ["0", "0", "3"], point_b: ["0", "0", "6"] },
      ],
      events: [
        { step_index: 0, action: "INIT", object: "O", objects: ["O", "S", "pl_cap_base"], depends: [], explanation: "Dựng nón." },
        { step_index: 1, action: "CREATE", object: "cone_main", objects: ["cone_main", "circ_great_helper"], depends: ["O", "S"], explanation: "Hoàn thiện nón." },
        { step_index: 2, action: "CREATE", object: "M", objects: ["M"], depends: ["O", "S"], explanation: "Trung điểm M." },
        { step_index: 3, action: "CREATE", object: "seg_axis", objects: ["seg_axis"], depends: ["S", "O"], explanation: "Nối SO." },
      ],
      formation: {
        steps: [
          { step_index: 0, step_id: "s0", visible_ids: ["O", "S", "pl_cap_base"], created_ids: ["O", "S"], focus_ids: ["O"], readout_ids: [], retired_ids: [] },
          { step_index: 1, step_id: "s1", visible_ids: ["O", "S", "pl_cap_base", "cone_main", "circ_great_helper"], created_ids: ["cone_main", "circ_great_helper"], focus_ids: ["cone_main"], readout_ids: [], retired_ids: [] },
          { step_index: 2, step_id: "s2", visible_ids: ["O", "S", "pl_cap_base", "cone_main", "M"], created_ids: ["M"], focus_ids: ["M"], readout_ids: [], retired_ids: ["circ_great_helper"] },
          { step_index: 3, step_id: "s3", visible_ids: ["O", "S", "pl_cap_base", "cone_main", "M", "seg_axis"], created_ids: ["seg_axis"], focus_ids: ["seg_axis"], readout_ids: [], retired_ids: [] },
        ],
      },
      hybrid_view: {
        source_program: [
          { id: "f1", fn: "curved_solid", args: { kind: "cone", radius: "3a", height: "6a" } },
        ],
      },
    } as unknown as Scene3D;

    const snapBefore = JSON.stringify(capScene);
    const norm = normalizeSceneSemanticContract(capScene);
    // Must not mutate input scene objects in place
    expect(JSON.stringify(capScene)).toBe(snapBefore);
    expect(norm).not.toBe(capScene);
    const normCap = norm.objects.find((o) => o.id === "pl_cap_base")!;
    expect(normCap.coincides_with_solid_face).toBe(true);
    expect(normCap.visual_role).toBe("solid_face_plane");

    // 3D cap plane suppressed
    const capVis = resolvePlaneSectionVisibility(norm, normCap, 3, false, null);
    expect(capVis.subRole).toBe("SOLID_FACE_DUPLICATE_PLANE");
    expect(capVis.visible).toBe(false);

    // 2D cap plane suppressed (only the 2 slate solid silhouette/base washes exist, zero plane-sheet polygons and zero "(O)" badge)
    const ill2d = renderIllustrationMode({ scene: norm, sourceKind: "workspace", sourceId: "c173-cap" });
    expect(ill2d.ok).toBe(true);
    if (ill2d.ok) {
      const planeSheetPolys = ill2d.plan.primitives.filter((p) => p.kind === "polygon" && Boolean(p.stroke));
      expect(planeSheetPolys).toHaveLength(0);
      expect(ill2d.svgMarkup).not.toContain(">(O)<");
    }

    // Fault injection: if cap plane flag & surface_role were corrupted on a non-curved scene? Here normCap retains geometric check too;
    // test retired non-plane helper hides at step 2
    const rolesAt2 = resolveStepVisualRoles(norm, 2, { auxiliaryShown: false, selectedId: null });
    expect(rolesAt2.get("circ_great_circle_nonexistent")).toBeUndefined();
    expect(rolesAt2.get("circ_great_helper")?.visible).toBe(false);

    // Equal segment mark suppressed at step 2 (carrier segment SO not created until step 3) and visible at step 3
    expect(resolveVisibleEqualSegmentMarks(norm, objectsAt(norm, 2), 2)).toHaveLength(0);
    expect(resolveVisibleEqualSegmentMarks(norm, objectsAt(norm, 3), 3)).toHaveLength(1);

    // Hybrid givens include radius R = 3a & height SO = 6a via attachHybridViewToScene source_provenance
    attachHybridViewToScene(norm, {
      source_provenance: [
        { id: "f1", fn: "curved_solid", verified: true, args: { kind: "cone", radius: "3a", height: "6a" } },
      ],
    } as never);
    const hybridDims = certifiedHybridGivenDimensions(norm);
    expect(hybridDims.some((d) => d.notation === "R" && d.valueDisplay === "3a")).toBe(true);
    expect(hybridDims.some((d) => d.valueDisplay === "6a")).toBe(true);
  });
});
