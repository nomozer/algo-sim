import { describe, expect, it } from "vitest";
import { auxiliaryHiddenAt } from "./scene3d-auxiliary";
import type { Scene3D, SceneEvent, SceneObject } from "./scene3d-model";
import {
  buildPedagogicalConstructionPlan,
  buildStepEntityGroups,
  computeStepHighlightTargets,
  isParaphraseOrFillerRationale,
  resolvePlaneSectionVisibility,
} from "./scene3d-semantic-policy";

const GIVEN_ORIGIN = "given" as unknown as SceneObject["origin"];

function makeCurvedConeRetiredPlaneScene(): { scene: Scene3D; plP: SceneObject } {
  const plP: SceneObject = {
    id: "pl_P",
    type: "plane3",
    label: "Mặt phẳng (P)",
    notation: "(P)",
    display_label: "(P)",
    render: "surface",
    origin: GIVEN_ORIGIN,
    producer: null,
    depends: [],
    surface_role: "CUTTING_PLANE",
    formation_roles: ["CONSTRUCT_CUTTING_OBJECT"],
    point: ["0", "0", "4"],
    normal: ["0", "0", "1"],
    visual_role: "auxiliary_plane",
    visibility_lifecycle: {
      first_step: 3,
      hide_after_step: 4,
      active_steps: [3, 4],
      reappear_steps: [],
      goal_group_ids: ["q1"],
      lifecycle_reason: "retire_after_cut",
    },
  };
  const objects: SceneObject[] = [
    { id: "O", type: "point3", label: "Điểm O", render: "point_marker", origin: GIVEN_ORIGIN, producer: null, depends: [], xyz: ["0", "0", "0"] },
    { id: "S", type: "point3", label: "Điểm S", render: "point_marker", origin: GIVEN_ORIGIN, producer: null, depends: [], xyz: ["0", "0", "9"] },
    { id: "csolid_main", type: "curved_solid", label: "Hình nón", render: "curved_solid", curved_kind: "cone", origin: GIVEN_ORIGIN, producer: null, depends: ["O", "S"], anchor: ["0", "0", "0"], apex_or_top: ["0", "0", "9"], visual_role: "primary_solid" },
    plP,
    { id: "csec_1", type: "circle3", label: "Đường tròn thiết diện", render: "circle", origin: "derived", producer: "op.curved_solid_plane_section", depends: ["csolid_main", "pl_P"], center: ["0", "0", "4"], normal: ["0", "0", "1"] },
    { id: "kn", type: "curved_solid", label: "Hình nón nhỏ", render: "curved_solid", curved_kind: "cone", origin: "derived", producer: "op.cone_frustum", depends: ["csec_1", "S"], anchor: ["0", "0", "4"], apex_or_top: ["0", "0", "9"], visual_role: "goal_witness" },
    { id: "kq_goal", type: "quantity", label: "Kết quả", render: "readout", origin: "derived", producer: "goal.volume", depends: ["csolid_main", "csec_1", "kn", "pl_P"] },
  ];
  const steps = [
    { step_index: 0, step_id: "pstep_0", visible_ids: ["O"], created_ids: ["O"], focus_ids: ["O"], readout_ids: [], retired_ids: [], learner_text: "Dựng đáy tâm O." },
    { step_index: 1, step_id: "pstep_1", visible_ids: ["O", "S"], created_ids: ["S"], focus_ids: ["S"], readout_ids: [], retired_ids: [], learner_text: "Dựng đỉnh S." },
    { step_index: 2, step_id: "pstep_2", visible_ids: ["O", "S", "csolid_main"], created_ids: ["csolid_main"], focus_ids: ["csolid_main"], readout_ids: [], retired_ids: [], learner_text: "Hoàn thiện hình nón." },
    { step_index: 3, step_id: "pstep_3", visible_ids: ["O", "S", "csolid_main", "pl_P"], created_ids: ["pl_P"], focus_ids: ["pl_P"], readout_ids: [], retired_ids: [], learner_text: "Dựng mặt phẳng (P) ∥ đáy." },
    { step_index: 4, step_id: "pstep_4", visible_ids: ["O", "S", "csolid_main", "pl_P", "csec_1"], created_ids: ["csec_1"], focus_ids: ["csec_1"], readout_ids: [], retired_ids: [], learner_text: "Mặt phẳng (P) cắt hình nón theo thiết diện." },
    {
      step_index: 5,
      step_id: "pstep_5",
      visible_ids: ["O", "S", "csolid_main", "pl_P", "csec_1", "kn", "kq_goal"],
      created_ids: ["kn", "kq_goal"],
      readout_ids: ["kq_goal"],
      focus_ids: ["kn"],
      retired_ids: ["pl_P"],
      pedagogical_subtitle: undefined,
      step_summary: {
        what: "Xác định nón nhỏ.",
        validity: "Dựng đối tượng từ các điểm và cạnh đã xác định ở các bước trước.",
        next_use: "Bước dựng kế thừa trực tiếp từ trạng thái liền trước.",
        result: "Kết quả = 100",
      },
      learner_text: "Xác định khối nón nhỏ đồng dạng giới hạn bởi thiết diện song song đáy.",
    },
  ];
  const scene: Scene3D = {
    free_objects: ["O", "S"],
    objects,
    events: steps.map((st, idx) => ({
      step_index: idx,
      action: idx === 0 ? "INIT" : "CREATE",
      object: st.created_ids[0],
      objects: st.created_ids,
      depends: [],
      explanation: st.learner_text,
      learner_text: st.learner_text,
    })),
    formation: { steps },
    diagnostics: { dynamic_planner_used: true } as unknown as Scene3D["diagnostics"],
  };
  return { scene, plP };
}

function makeDihedralHighlightScene(): Scene3D {
  const objects: SceneObject[] = [
    { id: "A", type: "point3", label: "Điểm A", render: "point_marker", origin: GIVEN_ORIGIN, producer: null, depends: [], xyz: ["0", "0", "0"] },
    { id: "B", type: "point3", label: "Điểm B", render: "point_marker", origin: GIVEN_ORIGIN, producer: null, depends: [], xyz: ["4", "0", "0"] },
    { id: "D", type: "point3", label: "Điểm D", render: "point_marker", origin: GIVEN_ORIGIN, producer: null, depends: [], xyz: ["-2", "3", "0"] },
    { id: "S", type: "point3", label: "Điểm S", render: "point_marker", origin: GIVEN_ORIGIN, producer: null, depends: [], xyz: ["0", "0", "5"] },
    { id: "solid_main", type: "solid", label: "S.ABCD", render: "mesh", origin: GIVEN_ORIGIN, producer: null, depends: ["A", "B", "D", "S"], vertex_ids: ["A", "B", "D", "S"], vertices: [["0", "0", "0"], ["4", "0", "0"], ["-2", "3", "0"], ["0", "0", "5"]], faces: [[0, 1, 2], [3, 0, 1], [3, 1, 2], [3, 2, 0]], visual_role: "primary_solid" },
    { id: "ln_S_A", type: "line3", label: "SA", render: "line", origin: "derived", producer: "op.intersection_planes", depends: ["S", "A"], point: ["0", "0", "0"], direction: ["0", "0", "1"] },
    { id: "seg_A_B", type: "segment3", label: "AB", render: "segment", origin: "derived", producer: "dihedral_linear_angle_witness", depends: ["A", "B"], endpoint_ids: ["A", "B"] },
    { id: "seg_D_A", type: "segment3", label: "AD", render: "segment", origin: "derived", producer: "dihedral_linear_angle_witness", depends: ["D", "A"], endpoint_ids: ["D", "A"] },
  ];
  const steps = [
    { step_index: 0, step_id: "pstep_0", visible_ids: ["A", "B", "D"], created_ids: ["A", "B", "D"], focus_ids: ["A", "B", "D"], readout_ids: [], learner_text: "Dựng hình thoi đáy." },
    { step_index: 1, step_id: "pstep_1", visible_ids: ["A", "B", "D", "S", "solid_main"], created_ids: ["S", "solid_main"], focus_ids: ["solid_main"], readout_ids: [], learner_text: "Hoàn thiện hình chóp S.ABCD." },
    { step_index: 2, step_id: "pstep_2", visible_ids: ["A", "B", "D", "S", "solid_main", "ln_S_A", "seg_A_B", "seg_D_A"], created_ids: ["ln_S_A", "seg_A_B", "seg_D_A"], focus_ids: ["ln_S_A"], readout_ids: [], learner_text: "Xác định giao tuyến SA." },
    {
      step_index: 3,
      step_id: "pstep_3",
      visible_ids: ["A", "B", "D", "S", "solid_main", "ln_S_A", "seg_A_B", "seg_D_A"],
      created_ids: [],
      readout_ids: [],
      depends_on: ["S", "solid_main"],
      focus_ids: ["A", "ln_S_A", "seg_A_B", "seg_D_A", "B", "D"],
      highlighted_ids: ["A", "ln_S_A", "seg_A_B", "seg_D_A", "B", "D"],
      learner_text: "Tại A trên giao tuyến SA, xét hai tia AB và AD cùng vuông góc SA, tạo góc ∠BAD.",
    },
  ];
  return {
    free_objects: ["A", "B", "D", "S"],
    objects,
    events: [
      { step_index: 0, action: "INIT", object: "A", objects: ["A", "B", "D"], depends: [], explanation: steps[0].learner_text, learner_text: steps[0].learner_text },
      { step_index: 1, action: "CREATE", object: "solid_main", objects: ["S", "solid_main"], depends: ["A", "B", "D"], explanation: steps[1].learner_text, learner_text: steps[1].learner_text },
      { step_index: 2, action: "CREATE", object: "ln_S_A", objects: ["ln_S_A", "seg_A_B", "seg_D_A"], depends: ["A", "B", "D", "S"], explanation: steps[2].learner_text, learner_text: steps[2].learner_text },
      { step_index: 3, action: "HIGHLIGHT" as unknown as SceneEvent["action"], object: "ln_S_A", objects: ["A", "ln_S_A", "seg_A_B", "seg_D_A", "B", "D"], depends: ["S", "solid_main"], explanation: steps[3].learner_text, learner_text: steps[3].learner_text },
    ],
    formation: { steps },
    diagnostics: { dynamic_planner_used: true } as unknown as Scene3D["diagnostics"],
  };
}

describe("SPCSC Frontend Semantic Contract, Retired Lifecycle & Highlight Isolation", () => {
  it("prevents quantity `kq_goal` depends from keeping retired plane `pl_P` active on IH_17 step 5 and hides `(P)` label until restored", () => {
    const { scene, plP } = makeCurvedConeRetiredPlaneScene();
    expect(auxiliaryHiddenAt(scene, 4, false, null).has("pl_P")).toBe(false);
    expect(auxiliaryHiddenAt(scene, 5, false, null).has("pl_P")).toBe(true);

    const visAt4 = resolvePlaneSectionVisibility(scene, plP, 4, false, null);
    expect(visAt4.visible).toBe(true);
    expect(visAt4.showPlaneLabel).toBe(true);

    const visAt5Default = resolvePlaneSectionVisibility(scene, plP, 5, false, null);
    expect(visAt5Default.visible).toBe(false);
    expect(visAt5Default.showPlaneLabel).toBe(false);
    expect(visAt5Default.lifecycleStage).toBe("retired_scaffold");

    const visAt5AuxOn = resolvePlaneSectionVisibility(scene, plP, 5, true, null);
    expect(visAt5AuxOn.visible).toBe(true);
    expect(visAt5AuxOn.showPlaneLabel).toBe(true);

    const visAt5Selected = resolvePlaneSectionVisibility(scene, plP, 5, false, "pl_P");
    expect(visAt5Selected.visible).toBe(true);
    expect(visAt5Selected.showPlaneLabel).toBe(true);
  });

  it("keeps dynamic HIGHLIGHT step focused only on angle rays/edge/vertex and never pulls `solid_main` into highlight or entity dock", () => {
    const scene = makeDihedralHighlightScene();
    const hl = computeStepHighlightTargets(scene, 3);
    expect(hl.newIds.has("solid_main")).toBe(false);
    expect(hl.depIds.has("solid_main")).toBe(false);
    expect(hl.newIds.has("seg_A_B")).toBe(true);
    expect(hl.newIds.has("seg_D_A")).toBe(true);
    expect(hl.newIds.has("ln_S_A")).toBe(true);

    const groups = buildStepEntityGroups(scene, 3, { selectedId: null });
    expect([...groups.primary, ...groups.context].some((o) => o.id === "solid_main")).toBe(false);
  });

  it("honors empty `pedagogical_subtitle` on dynamic scenes (no `step_summary` filler fallback) and strips continuity filler phrases", () => {
    const { scene } = makeCurvedConeRetiredPlaneScene();
    const plan = buildPedagogicalConstructionPlan(scene);
    const step5 = plan.steps.find((s) => s.index === 5 || s.anchor === 5);
    expect(step5).toBeDefined();
    expect(step5?.narration?.conciseRationale).toBe("");
    expect(step5?.subtitle).toBe("");

    expect(
      isParaphraseOrFillerRationale("Dựng đoạn thẳng.", "Dựng đối tượng từ các điểm và cạnh đã xác định ở các bước trước."),
    ).toBe(true);
    expect(
      isParaphraseOrFillerRationale("Dựng đoạn thẳng.", "Bước dựng kế thừa trạng thái hợp lệ."),
    ).toBe(true);
  });
});
