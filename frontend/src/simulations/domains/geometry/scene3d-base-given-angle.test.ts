/**
 * `base_given_angles` — a base angle the source states (`góc BAD bằng 60°`), emitted by the backend only after a Gram
 * check — must reach both renderers as the same angle the problem states, on a skewed chart too.
 */
import { describe, expect, it } from "vitest";
import { veKhongGian } from "./scene3d-chart";
import { toVec3, type Scene3D } from "./scene3d-model";
import { renderIllustrationMode } from "./illustration/illustration-renderer";
import { ILLUSTRATION_PALETTE } from "./illustration/illustration-types";

// Rhombus ABCD, side 2, ∠BAD = 60°, in the chart A=0, B=e1, D=e2 with Gram [[4,2,0],[2,4,0],[0,0,4]]; apex S over A.
const G = [["4", "2", "0"], ["2", "4", "0"], ["0", "0", "4"]];
const pt = (id: string, xyz: [string, string, string]) => ({
  id, label: id, notation: id, type: "point3", render: "point_marker", origin: "given", producer: null, depends: [], xyz,
});
const rhombusScene = (withMark: boolean, markStep = 0): Scene3D =>
  ({
    objects: [
      pt("A", ["0", "0", "0"]), pt("B", ["1", "0", "0"]), pt("C", ["1", "1", "0"]), pt("D", ["0", "1", "0"]), pt("S", ["0", "0", "1"]),
      {
        id: "solid_main", type: "solid", render: "mesh", origin: "given", producer: null,
        depends: ["A", "B", "C", "D", "S"], vertex_ids: ["A", "B", "C", "D", "S"],
        vertices: [["0", "0", "0"], ["1", "0", "0"], ["1", "1", "0"], ["0", "1", "0"], ["0", "0", "1"]],
        faces: [[0, 3, 2, 1], [0, 1, 4], [1, 2, 4], [2, 3, 4], [3, 0, 4]],
      },
    ],
    events: [{ step_index: 0, action: "INIT", object: "solid_main", objects: ["A", "B", "C", "D", "S", "solid_main"], depends: [], explanation: "Dựng hình" }],
    free_objects: [],
    formation: {
      steps: [{
        step_index: 0, step_id: "s0", formation_roles: ["CONSTRUCT_BASE"], readout_ids: [],
        created_ids: ["A", "B", "C", "D", "S", "solid_main"], visible_ids: ["A", "B", "C", "D", "S", "solid_main"],
      }],
    },
    chart_metric: G,
    ...(withMark
      ? { base_given_angles: [{ vertex_id: "A", arm1_id: "D", arm2_id: "B", at: ["0", "0", "0"], u: ["0", "1", "0"], v: ["1", "0", "0"], degrees: 60, step_index: markStep }] }
      : {}),
  }) as unknown as Scene3D;

describe("base_given_angles", () => {
  it("survives the chart map as the stated 60° in world coordinates, idempotently", () => {
    const w = veKhongGian(rhombusScene(true));
    const g = w.base_given_angles![0]!;
    const [u, v] = [toVec3(g.u), toVec3(g.v)];
    const cos = (u[0] * v[0] + u[1] * v[1] + u[2] * v[2]) / (Math.hypot(...u) * Math.hypot(...v));
    expect(cos).toBeCloseTo(0.5, 9);
    expect(toVec3(g.at)).toEqual(toVec3(w.objects.find((o) => o.id === "A")!.xyz!));
    expect(g.degrees).toBe(60);
    expect(veKhongGian(w).base_given_angles).toEqual(w.base_given_angles);
  });

  it("draws one extra premise arc in 2D only when the mark exists and its step is reached", () => {
    const paths = (scene: Scene3D) => {
      const r = renderIllustrationMode({ scene, bypassCache: true });
      expect(r.ok ? "ok" : JSON.stringify(r)).toBe("ok");
      return r.ok ? r.plan.primitives.filter((p) => p.kind === "path").length : -1;
    };
    const without = paths(rhombusScene(false));
    expect(paths(rhombusScene(true))).toBe(without + 1);
    // `matphang.html`: an angle arc is Cobalt, never the edge ink.
    const cobalt = (scene: Scene3D) => {
      const r = renderIllustrationMode({ scene, bypassCache: true });
      return r.ok ? r.plan.primitives.filter((p) => p.kind === "path" && "stroke" in p && p.stroke === ILLUSTRATION_PALETTE.targetStroke).length : -1;
    };
    expect(cobalt(rhombusScene(true))).toBe(cobalt(rhombusScene(false)) + 1);
    // Fault injection: a mark gated to a later step must not show at step 0.
    expect(paths(rhombusScene(true, 5))).toBe(without);

    // 2D illustration also emits the collision-avoiding "60°" degree label only when active at the current step.
    const hasDegLabel = (scene: Scene3D) => {
      const r = renderIllustrationMode({ scene, bypassCache: true });
      return r.ok ? r.plan.primitives.some((p) => p.kind === "label" && p.text === "60°") : false;
    };
    expect(hasDegLabel(rhombusScene(true, 0))).toBe(true);
    expect(hasDegLabel(rhombusScene(false))).toBe(false);
    expect(hasDegLabel(rhombusScene(true, 5))).toBe(false);
  });
});
