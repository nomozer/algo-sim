import { renderToString } from "react-dom/server";
import { describe, expect, it } from "vitest";
import { ConstructionPlanSwitcher } from "../../../components/ConstructionPlanSwitcher";
import { WorkspaceTabBar } from "../../../components/WorkspaceTabBar";
import type { Scene3D } from "./scene3d-model";
import { isDynamicPlannerScene } from "./scene3d-model";
import { buildPedagogicalConstructionPlan, pedagogicalStepList } from "./scene3d-semantic-policy";
import { withSubEntities } from "./scene3d-subentities";
import type { VerifiedAlternativePlan } from "./construction-plan-bundle";
import fixtures from "./__fixtures__/multiplan-scene3d-fixtures.json";

const RAW_FIXTURES = fixtures as unknown as {
  dist_point_plane: { plans: VerifiedAlternativePlan[] };
  skew_lines: { plans: VerifiedAlternativePlan[] };
};

function makeSyntheticDynamicScene(stepCount = 6, withDynamicFlag = true): Scene3D {
  return {
    objects: [
      { id: "A", type: "point3", label: "A", notation: "A", origin: "free", producer: null, xyz: ["0", "0", "0"], depends: [], render: "point_marker" },
      { id: "B", type: "point3", label: "B", notation: "B", origin: "free", producer: null, xyz: ["2", "0", "0"], depends: [], render: "point_marker" },
      { id: "C", type: "point3", label: "C", notation: "C", origin: "free", producer: null, xyz: ["0", "2", "0"], depends: [], render: "point_marker" },
      { id: "S", type: "point3", label: "S", notation: "S", origin: "free", producer: null, xyz: ["0", "0", "2"], depends: [], render: "point_marker" },
      {
        id: "solid_main",
        type: "solid",
        label: "Hình chóp S.ABC",
        notation: "S.ABC",
        origin: "free",
        producer: null,
        vertex_ids: ["A", "B", "C", "S"],
        vertices: [["0", "0", "0"], ["2", "0", "0"], ["0", "2", "0"], ["0", "0", "2"]],
        faces: [[1, 2, 3], [0, 1, 2], [0, 2, 3], [0, 3, 1]],
        depends: ["A", "B", "C", "S"],
        render: "mesh",
      },
      { id: "M_pt", type: "point3", label: "M", notation: "M", origin: "derived", producer: "op.midpoint_segment", xyz: ["1", "0", "1"], depends: ["S", "B"], render: "point_marker" },
      { id: "pl_cut", type: "plane3", label: "(α)", notation: "(α)", origin: "derived", producer: "op.plane_through_point_parallel_plane", point: ["1", "0", "1"], normal: ["0", "0", "1"], depends: ["M_pt", "solid_main"], render: "surface" },
      { id: "H_pt", type: "point3", label: "H", notation: "H", origin: "derived", producer: "op.project_point_to_plane", display_group: ["auxiliary"], xyz: ["1", "0", "0"], depends: ["M_pt"], render: "point_marker" },
      { id: "seg_MH", type: "segment3", label: "MH", notation: "MH", origin: "derived", producer: "op.project_point_to_plane", display_group: ["auxiliary"], point_a: ["1", "0", "1"], point_b: ["1", "0", "0"], endpoints: [["1", "0", "1"], ["1", "0", "0"]], endpoint_ids: ["M_pt", "H_pt"], depends: ["M_pt", "H_pt"], render: "segment" },
      {
        id: "kq_goal",
        type: "quantity",
        label: "Kết quả",
        notation: "Kết quả",
        origin: "derived",
        producer: "goal_eval",
        depends: ["seg_MH"],
        render: "readout",
        value: "1",
        exact: { kind: "rational", value: "1" },
      },
    ],
    events: [
      { step_index: 0, action: "INIT" as const, object: "solid_main", objects: ["A", "B", "C", "S", "solid_main"], depends: [], explanation: "Khởi tạo hình ban đầu.", learner_text: "Khởi tạo các điểm và khối ban đầu." },
      { step_index: 1, action: "CREATE" as const, object: "M_pt", objects: ["M_pt"], depends: ["S", "B"], explanation: "Lấy M là trung điểm SB.", learner_text: "Lấy M là trung điểm SB." },
      { step_index: 2, action: "CREATE" as const, object: "pl_cut", objects: ["pl_cut"], depends: ["M_pt"], explanation: "Dựng mặt phẳng phụ (α).", learner_text: "Qua M dựng mặt phẳng (α) song song đáy." },
      { step_index: 3, action: "STEP" as const, object: "M_pt", objects: ["M_pt"], depends: ["M_pt"], explanation: "Kiểm chứng điều kiện trực giao.", learner_text: "Kiểm chứng hình chiếu của M xuống mặt phẳng đáy." },
      { step_index: 4, action: "CREATE" as const, object: "H_pt", objects: ["H_pt", "seg_MH"], depends: ["M_pt"], explanation: "Hạ đoạn vuông góc MH.", learner_text: "Từ M hạ đường vuông góc tới đáy tại H." },
      { step_index: 5, action: "MEASURE" as const, object: "kq_goal", objects: ["kq_goal"], depends: ["seg_MH"], explanation: "Kết quả: a", learner_text: "Xác định giá trị đại lượng mục tiêu: a" },
    ].slice(0, stepCount),
    free_objects: [],
    diagnostics: withDynamicFlag
      ? {
          dynamic_planner_used: true,
          source_proof_graph_id: "pg_dyn_auth",
          source_presentation_graph_id: "pres_pg_dyn_auth",
          method_label: "Mặt phẳng phụ & hình chiếu",
        }
      : [],
    formation: {
      steps: [
        { step_index: 0, step_id: "pstep_0", visible_ids: ["A", "B", "C", "S", "solid_main"], focus_ids: ["solid_main"], readout_ids: [], created_ids: ["A", "B", "C", "S", "solid_main"], reused_ids: [], learner_text: "Khởi tạo các điểm và khối ban đầu." },
        { step_index: 1, step_id: "pstep_1", visible_ids: ["A", "B", "C", "S", "solid_main", "M_pt"], focus_ids: ["M_pt"], readout_ids: [], created_ids: ["M_pt"], reused_ids: ["S", "B"], learner_text: "Lấy M là trung điểm SB." },
        { step_index: 2, step_id: "pstep_2", visible_ids: ["A", "B", "C", "S", "solid_main", "M_pt", "pl_cut"], focus_ids: ["pl_cut"], readout_ids: [], created_ids: ["pl_cut"], reused_ids: ["M_pt"], learner_text: "Qua M dựng mặt phẳng (α) song song đáy." },
        { step_index: 3, step_id: "pstep_3", visible_ids: ["A", "B", "C", "S", "solid_main", "M_pt", "pl_cut"], focus_ids: ["M_pt"], readout_ids: [], created_ids: [], reused_ids: ["M_pt"], highlighted_ids: ["M_pt"], learner_text: "Kiểm chứng hình chiếu của M xuống mặt phẳng đáy." },
        { step_index: 4, step_id: "pstep_4", visible_ids: ["A", "B", "C", "S", "solid_main", "M_pt", "pl_cut", "H_pt", "seg_MH"], focus_ids: ["H_pt", "seg_MH"], readout_ids: [], created_ids: ["H_pt", "seg_MH"], reused_ids: ["M_pt"], learner_text: "Từ M hạ đường vuông góc tới đáy tại H." },
        { step_index: 5, step_id: "pstep_5", visible_ids: ["A", "B", "C", "S", "solid_main", "M_pt", "pl_cut", "H_pt", "seg_MH"], focus_ids: ["kq_goal"], readout_ids: ["kq_goal"], created_ids: ["kq_goal"], reused_ids: ["seg_MH"], semantic_kind: "FINAL_RESULT" as const, learner_text: "Xác định giá trị đại lượng mục tiêu: a" },
      ].slice(0, stepCount),
    },
  };
}

describe("Session 2 Presentation Authority, Plan Switcher Sync & Mobile Trigger", () => {
  it("treats dynamic formation.steps as single authority 1:1 (zero Bước 1/1 collapse, even after withSubEntities)", () => {
    const rawDyn = makeSyntheticDynamicScene(6, true);
    expect(isDynamicPlannerScene(rawDyn)).toBe(true);

    const withSubs = withSubEntities(rawDyn);
    const plan = buildPedagogicalConstructionPlan(withSubs);
    expect(plan.reordered).toBe(false);
    expect(plan.steps).toHaveLength(6);
    expect(pedagogicalStepList(withSubs)).toHaveLength(6);

    for (let i = 0; i < 6; i++) {
      expect(plan.steps[i]!.index).toBe(i);
      expect(plan.steps[i]!.anchor).toBe(i);
      expect(plan.steps[i]!.title).toBe(rawDyn.formation!.steps[i]!.learner_text);
      if (i > 0) {
        expect(plan.steps[i]!.visibleIds.length).toBeGreaterThanOrEqual(plan.steps[i - 1]!.visibleIds.length);
      }
    }
    expect(plan.goalCompletion.status).toBe("reached");
  });

  it("renders authoritative 1:1 steps for backend multiplan fixtures while keeping Legacy pipeline untouched", () => {
    for (const planItem of RAW_FIXTURES.dist_point_plane.plans) {
      const dynScene: Scene3D = {
        ...planItem.scene3d,
        diagnostics: {
          dynamic_planner_used: true,
          method_label: "Hình chiếu vuông góc",
        },
      };
      const built = buildPedagogicalConstructionPlan(withSubEntities(dynScene));
      expect(built.steps.length).toBe(dynScene.formation!.steps.length);
      expect(built.goalCompletion.status).toBe("reached");
    }

    const legacyScene = makeSyntheticDynamicScene(6, false);
    expect(isDynamicPlannerScene(legacyScene)).toBe(false);
    const legacyPlan = buildPedagogicalConstructionPlan(withSubEntities(legacyScene));
    expect(legacyPlan.steps.length).toBeGreaterThan(0);
    expect(legacyPlan.steps.length).toBeLessThanOrEqual(legacyScene.events.length);
  });

  it("synchronizes ConstructionPlanSwitcher Adaptive Tabs with method_label without repeating redundant step/aux counts", () => {
    const dyn0 = makeSyntheticDynamicScene(6, true);
    const dyn1 = makeSyntheticDynamicScene(4, true);
    expect(buildPedagogicalConstructionPlan(withSubEntities(dyn0)).steps).toHaveLength(6);
    expect(buildPedagogicalConstructionPlan(withSubEntities(dyn1)).steps).toHaveLength(4);
    const plans: VerifiedAlternativePlan[] = [
      {
        rank: 1,
        label: "Cách 1",
        method_label: "Mặt phẳng phụ & hình chiếu",
        answer: "a",
        auxiliary_count: 2,
        step_count: 99,
        proof_graph_id: "pg_1",
        scene3d: dyn0,
      },
      {
        rank: 2,
        label: "Cách 2",
        method_label: "Đoạn vuông góc chung trực tiếp",
        answer: "a",
        auxiliary_count: 1,
        step_count: 4,
        proof_graph_id: "pg_2",
        scene3d: dyn1,
      },
    ];
    const html = renderToString(
      <ConstructionPlanSwitcher plans={plans} activePlanIndex={0} onSelectPlan={() => {}} compact />,
    );
    expect(html).toContain("Cách 1");
    expect(html).toContain("Cách 2");
    expect(html).toContain("Mặt phẳng phụ &amp; hình chiếu");
    expect(html).not.toContain("6 bước");
    expect(html).not.toContain("4 bước");
    expect(html).not.toContain("99 bước");
    expect(html).not.toContain("2 phụ");
    expect(html).not.toContain("1 phụ");
  });

  it("exposes accessible 'Bài toán mới' trigger in WorkspaceTabBar even on mobile viewports", () => {
    const html = renderToString(<WorkspaceTabBar fallbackTitle="Hình học 3D" />);
    expect(html).toContain('id="btn-header-change-prob"');
    expect(html).toContain('aria-label="Bài toán mới"');
  });
});
