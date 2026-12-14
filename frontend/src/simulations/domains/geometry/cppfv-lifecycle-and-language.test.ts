import { describe, expect, it } from "vitest";
import geometrySamplesData from "../../../data/geometry-samples.json";
import advancedGeometrySamplesData from "../../../data/advanced-geometry-samples.json";
import { auxiliaryHiddenAt } from "./scene3d-auxiliary";
import type { Scene3D, SceneObject } from "./scene3d-model";
import {
  buildPedagogicalConstructionPlan,
  buildPedagogicalStepNarration,
  isParaphraseOrFillerRationale,
  isSubstantiveJustification,
  resolveStepVisualRoles,
  verifyVisualContinuity,
} from "./scene3d-semantic-policy";

function makeBaseCubeScene(extraObjects: SceneObject[], extraSteps: NonNullable<Scene3D["formation"]>["steps"]): Scene3D {
  const pts: SceneObject[] = [
    { id: "A", type: "point3", label: "Điểm A", render: "point_marker", producer: "given", depends: [], xyz: ["0", "0", "0"], origin: "free", visual_role: "goal_witness", visibility_lifecycle: { first_step: 0, hide_after_step: null, active_steps: [0], reappear_steps: [], goal_group_ids: ["q1", "q2"], lifecycle_reason: "persistent_active" } },
    { id: "B", type: "point3", label: "Điểm B", render: "point_marker", producer: "given", depends: [], xyz: ["2", "0", "0"], origin: "free", visual_role: "goal_witness", visibility_lifecycle: { first_step: 0, hide_after_step: null, active_steps: [0], reappear_steps: [], goal_group_ids: ["q1", "q2"], lifecycle_reason: "persistent_active" } },
    { id: "C", type: "point3", label: "Điểm C", render: "point_marker", producer: "given", depends: [], xyz: ["2", "2", "0"], origin: "free", visual_role: "goal_witness", visibility_lifecycle: { first_step: 0, hide_after_step: null, active_steps: [0], reappear_steps: [], goal_group_ids: ["q1", "q2"], lifecycle_reason: "persistent_active" } },
    { id: "D", type: "point3", label: "Điểm D", render: "point_marker", producer: "given", depends: [], xyz: ["0", "2", "0"], origin: "free", visual_role: "goal_witness", visibility_lifecycle: { first_step: 0, hide_after_step: null, active_steps: [0], reappear_steps: [], goal_group_ids: ["q1", "q2"], lifecycle_reason: "persistent_active" } },
    { id: "S", type: "point3", label: "Điểm S", render: "point_marker", producer: "given", depends: [], xyz: ["0", "0", "2"], origin: "free", visual_role: "goal_witness", visibility_lifecycle: { first_step: 0, hide_after_step: null, active_steps: [0], reappear_steps: [], goal_group_ids: ["q1", "q2"], lifecycle_reason: "persistent_active" } },
    {
      id: "solid_main",
      type: "solid",
      label: "Hình chóp S.ABCD",
      render: "mesh",
      producer: "given",
      depends: ["A", "B", "C", "D", "S"],
      origin: "free",
      vertex_ids: ["A", "B", "C", "D", "S"],
      vertices: [["0", "0", "0"], ["2", "0", "0"], ["2", "2", "0"], ["0", "2", "0"], ["0", "0", "2"]],
      faces: [[0, 3, 2, 1], [4, 0, 1], [4, 1, 2], [4, 2, 3], [4, 3, 0]],
      visual_role: "primary_solid",
      visibility_lifecycle: { first_step: 0, hide_after_step: null, active_steps: [0], reappear_steps: [], goal_group_ids: ["q1", "q2"], lifecycle_reason: "persistent_active" },
    },
  ];
  const step0 = {
    step_index: 0,
    step_id: "pstep_0",
    visible_ids: ["A", "B", "C", "D", "S", "solid_main"],
    focus_ids: ["solid_main"],
    readout_ids: [],
    created_ids: ["A", "B", "C", "D", "S", "solid_main"],
    active_goal_groups: ["q1", "q2"],
    pedagogical_category: "given" as const,
    learner_text: "Dựng hình chóp S.ABCD có SA ⊥ đáy.",
  };
  const ev0 = {
    step_index: 0,
    action: "INIT" as const,
    object: "solid_main",
    objects: ["A", "B", "C", "D", "S", "solid_main"],
    depends: [] as string[],
    explanation: step0.learner_text,
    learner_text: step0.learner_text,
  };
  return {
    free_objects: ["A", "B", "C", "D", "S"],
    objects: [...pts, ...extraObjects],
    events: [
      ev0,
      ...extraSteps.map((st) => ({
        step_index: st.step_index,
        action: "CREATE" as const,
        object: st.created_ids?.[0] ?? null,
        objects: st.created_ids ?? [],
        depends: st.depends_on ?? [],
        explanation: st.learner_text,
        learner_text: st.learner_text,
        pedagogical_subtitle: st.pedagogical_subtitle ?? undefined,
        justification_text: st.justification_text ?? undefined,
      })),
    ],
    formation: { steps: [step0, ...extraSteps] },
    diagnostics: { dynamic_planner_used: true } as unknown as Scene3D["diagnostics"],
  };
}

describe("CPPFV Auxiliary Lifecycle, Determinism & 3-Tier Copy Policy", () => {
  it("hides superseded_math_helper even on creation step & handles cross-goal retirement and reappear_steps reversibly", () => {
    const supPlane: SceneObject = {
      id: "pl_dihedral",
      type: "plane3",
      label: "Mặt phẳng nhị diện",
      render: "surface",
      producer: "op.construct_dihedral_linear_angle",
      depends: ["A", "B"],
      point: ["0", "0", "0"],
      normal: ["0", "1", "0"],
      origin: "derived",
      authoritative: false,
      visual_role: "superseded_math_helper",
      visibility_lifecycle: {
        first_step: 1,
        hide_after_step: -1,
        active_steps: [1],
        reappear_steps: [],
        goal_group_ids: ["q1"],
        lifecycle_reason: "superseded_by_finite_witness",
      },
    };
    const auxSeg: SceneObject = {
      id: "seg_q1_helper",
      type: "segment3",
      label: "Đoạn AC",
      render: "segment",
      producer: "aux",
      endpoint_ids: ["A", "C"],
      endpoints: [["0", "0", "0"], ["2", "2", "0"]],
      depends: ["A", "C"],
      origin: "derived",
      authoritative: false,
      display_group: ["construction", "auxiliary"],
      visual_role: "construction_helper",
      visibility_lifecycle: {
        first_step: 1,
        hide_after_step: 1,
        active_steps: [1, 3],
        reappear_steps: [3],
        goal_group_ids: ["q1"],
        lifecycle_reason: "retired_after_goal_group",
      },
    };
    const scene = makeBaseCubeScene([supPlane, auxSeg], [
      {
        step_index: 1,
        step_id: "pstep_1",
        visible_ids: ["A", "B", "C", "D", "S", "solid_main", "pl_dihedral", "seg_q1_helper"],
        focus_ids: ["seg_q1_helper"],
        readout_ids: [],
        created_ids: ["pl_dihedral", "seg_q1_helper"],
        active_goal_groups: ["q1"],
        pedagogical_category: "auxiliary",
        learner_text: "Nối AC để hoàn thành câu 1.",
      },
      {
        step_index: 2,
        step_id: "pstep_2",
        visible_ids: ["A", "B", "C", "D", "S", "solid_main", "pl_dihedral", "seg_q1_helper"],
        focus_ids: ["S", "B"],
        readout_ids: [],
        created_ids: [],
        highlighted_ids: ["S", "B"],
        retired_ids: ["seg_q1_helper"],
        active_goal_groups: ["q2"],
        pedagogical_category: "derived",
        learner_text: "Xét câu 2 trên mặt bên.",
      },
      {
        step_index: 3,
        step_id: "pstep_3",
        visible_ids: ["A", "B", "C", "D", "S", "solid_main", "pl_dihedral", "seg_q1_helper"],
        focus_ids: ["seg_q1_helper"],
        readout_ids: [],
        created_ids: [],
        depends_on: ["seg_q1_helper"],
        highlighted_ids: ["seg_q1_helper"],
        active_goal_groups: ["q2"],
        pedagogical_category: "derived",
        learner_text: "Dùng lại AC cho bước tiếp theo của câu 2.",
      },
    ]);

    // Step 1: supPlane hidden, seg_q1_helper visible
    expect(auxiliaryHiddenAt(scene, 1, false, null).has("pl_dihedral")).toBe(true);
    expect(auxiliaryHiddenAt(scene, 1, false, null).has("seg_q1_helper")).toBe(false);

    // Step 2: cross-goal retired seg_q1_helper is hidden
    expect(auxiliaryHiddenAt(scene, 2, false, null).has("seg_q1_helper")).toBe(true);
    const roles2 = resolveStepVisualRoles(scene, 2, { auxiliaryShown: false, selectedId: null });
    expect(roles2.get("seg_q1_helper")?.visible).toBe(false);
    expect(roles2.get("pl_dihedral")?.visible).toBe(false);

    // Step 3: reappear_steps=[3] restores seg_q1_helper cleanly while supPlane stays hidden
    expect(auxiliaryHiddenAt(scene, 3, false, null).has("seg_q1_helper")).toBe(false);
    expect(auxiliaryHiddenAt(scene, 3, false, null).has("pl_dihedral")).toBe(true);

    // Scrub backward to Step 1 -> deterministic, coordinates untouched
    const roles1AfterBack = resolveStepVisualRoles(scene, 1, { auxiliaryShown: false, selectedId: null });
    expect(roles1AfterBack.get("seg_q1_helper")?.visible).toBe(true);
    expect(roles1AfterBack.get("pl_dihedral")?.visible).toBe(false);
    expect(scene.objects.find((o) => o.id === "S")?.xyz).toEqual(["0", "0", "2"]);
  });

  it("enforces 3-tier copy filters and unified official sample narration cleanly", () => {
    expect(isParaphraseOrFillerRationale("Dựng trung điểm M của BC.", "Xác định trung điểm của đoạn thẳng phục vụ các bước dựng tiếp theo.")).toBe(true);
    expect(isParaphraseOrFillerRationale("Hạ AH ⊥ SM tại H.", "AH ⊥ (SBC) tại H.")).toBe(false);
    expect(isSubstantiveJustification("Hạ AH ⊥ SM.", "AH ⊥ (SBC).", "Trung điểm đoạn thẳng.")).toBe(false);
    expect(
      isSubstantiveJustification(
        "Hạ AH ⊥ SM.",
        "AH ⊥ (SBC).",
        "Vì BC ⊥ (SAM) nên AH ⊥ BC, kết hợp AH ⊥ SM suy ra AH ⊥ (SBC).",
      ),
    ).toBe(true);

    const dynamicScene = makeBaseCubeScene([], [
      {
        step_index: 1,
        step_id: "pstep_1",
        visible_ids: ["A", "B", "C", "D", "S", "solid_main"],
        focus_ids: ["S", "A"],
        readout_ids: [],
        created_ids: [],
        highlighted_ids: ["S", "A"],
        pedagogical_category: "derived",
        learner_text: "Xác định đường cao SA.",
        pedagogical_subtitle: "Làm mặt phẳng chuẩn để dựng hình.",
        justification_text: "Đoạn thẳng.",
      },
    ]);
    const plan = buildPedagogicalConstructionPlan(dynamicScene);
    const st1 = plan.steps[1]!;
    expect(st1.subtitle).toBe("");
    expect(st1.narration?.conciseRationale).toBe("");
    expect(st1.narration?.detailedEvidence).toEqual([]);

    // Audit all 22 official sample envelopes through the unified frontend narration policy
    const rawGroups = [
      ...(geometrySamplesData as { samples: Array<{ id: string; envelope: Record<string, unknown> }> }).samples,
      ...(advancedGeometrySamplesData as { samples: Array<{ id: string; envelope: Record<string, unknown> }> }).samples,
    ];
    expect(rawGroups.length).toBe(22);
    for (const sample of rawGroups) {
      const env = sample.envelope;
      const sc = (env.scene3d ?? env.scene) as Scene3D;
      const pPlan = buildPedagogicalConstructionPlan(sc);
      expect(pPlan.steps.length).toBeGreaterThan(0);
      for (const st of pPlan.steps) {
        const nar = buildPedagogicalStepNarration(sc, st);
        expect(nar.actionTitle.trim().length).toBeGreaterThan(0);
        if (nar.conciseRationale) {
          expect(isParaphraseOrFillerRationale(nar.actionTitle, nar.conciseRationale)).toBe(false);
        }
      }
      const cont = verifyVisualContinuity(sc);
      expect(cont.dimensions.pedagogical).toBe(true);
    }

    // Selective "Xem giải thích" gating: trivial setup / solid closing / plain midpoint omit detailedEvidence;
    // theorem / C-4 / deductive / sphere steps preserve detailedEvidence.
    const selectiveScene = makeBaseCubeScene(
      [
        {
          id: "M_mid",
          type: "point3",
          label: "Trung điểm M của AB",
          render: "point_marker",
          origin: "derived",
          producer: "op.midpoint",
          depends: ["A", "B"],
          xyz: ["1", "0", "0"],
        },
        {
          id: "seg_ded",
          type: "segment3",
          label: "SH",
          render: "segment",
          origin: "derived",
          producer: "op.perpendicular",
          depends: ["S", "M_mid"],
          endpoint_ids: ["S", "M_mid"],
        },
      ],
      [
        {
          step_index: 1,
          step_id: "pstep_close",
          visible_ids: ["A", "B", "C", "D", "S", "solid_main"],
          created_ids: ["solid_main"],
          focus_ids: ["solid_main"],
          readout_ids: [],
          formation_roles: ["CLOSE_SOLID"],
          pedagogical_category: "given",
          learner_text: "Hoàn thiện hình chóp S.ABCD.",
          justification_text: "Vì đáy ABCD vuông nên các mặt bên khép kín thành hình chóp S.ABCD.",
        },
        {
          step_index: 2,
          step_id: "pstep_mid",
          visible_ids: ["A", "B", "C", "D", "S", "solid_main", "M_mid"],
          created_ids: ["M_mid"],
          focus_ids: ["M_mid"],
          readout_ids: [],
          pedagogical_category: "constructed",
          learner_text: "Lấy M là trung điểm cạnh AB.",
          justification_text: "Vì M là trung điểm nên AM = MB trên đoạn AB.",
        },
        {
          step_index: 3,
          step_id: "pstep_ded",
          visible_ids: ["A", "B", "C", "D", "S", "solid_main", "M_mid", "seg_ded"],
          created_ids: ["seg_ded"],
          focus_ids: ["seg_ded"],
          readout_ids: [],
          pedagogical_category: "derived",
          learner_text: "Kẻ SH vuông góc mặt bên.",
          justification_text: "Vì AB ⊥ (SMO) nên SH ⊥ AB, suy ra góc nhị diện bằng ∠SMO.",
        },
      ],
    );
    const selPlan = buildPedagogicalConstructionPlan(selectiveScene);
    const narClose = buildPedagogicalStepNarration(selPlan.scene, selPlan.steps[1]!);
    const narMid = buildPedagogicalStepNarration(selPlan.scene, selPlan.steps[2]!);
    const narDed = buildPedagogicalStepNarration(selPlan.scene, selPlan.steps[3]!);
    expect(narClose.detailedEvidence).toEqual([]);
    expect(narMid.detailedEvidence).toEqual([]);
    expect(narDed.detailedEvidence.length).toBeGreaterThanOrEqual(1);
  });
});
