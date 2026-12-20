import { readFileSync } from "node:fs";
import { resolve } from "node:path";
import { describe, expect, it } from "vitest";
import {
  docPhanHoiHybrid,
  hybridViewCua,
  kiemHybridView,
} from "../simulations/domains/geometry/hybrid-preview-adapter";

/**
 * Internal `route_d.source_goal_completion` contract guard: constructions without a unique numeric answer
 * preserve validated internal metadata (`numeric_answer_shown = false`, `NOT_ANSWERED`), reject tampered
 * records claiming an answer was shown, and render normally without a top-of-canvas warning banner.
 */
const rows = JSON.parse(readFileSync(resolve(__dirname, "../../../tests/fixtures/geometry/integration/hybrid-disabled-integration/results/adapter4-consumer-after-review/adapter4-frontend-fixtures.json"), "utf8")).fixtures;
const base = () => structuredClone({ ...rows[0], schema_version: rows[0].route_d.schema_version });
const SGC = {
  schema_version: "source-goal-completion/1", source_goal_fully_satisfied: false, numeric_answer_shown: false,
  goals: [{ goal_id: "q1", source_request: "TRIGONOMETRIC_VALUE_OF_ANGLE", function: "cos",
    simulation_objective: "ANGLE_CONSTRUCTED_AND_VERIFIED", state: "GOAL_VISUALIZATION_READY", numeric_source_goal: "NOT_ANSWERED",
    value_defined: true }],
};

describe("numeric source goal not answered metadata contract", () => {
  it("results without the record keep source_goal_completion undefined", () => {
    const r = docPhanHoiHybrid(base());
    if (!r.ok) throw new Error(r.reason);
    expect(hybridViewCua(r.envelope)?.source_goal_completion).toBeUndefined();
  });

  it("keeps the record validated on the view without forging numeric answers", () => {
    const raw = base();
    raw.route_d.source_goal_completion = structuredClone(SGC);
    const r = docPhanHoiHybrid(raw);
    if (!r.ok) throw new Error(r.reason);
    const view = hybridViewCua(r.envelope)!;
    expect(kiemHybridView(view, raw.envelope.scene3d)).toBeNull();
    expect(view.source_goal_completion).toMatchObject({
      source_goal_fully_satisfied: false,
      numeric_answer_shown: false,
    });
  });

  it.each([
    ["claims the goal satisfied", (c: any) => { c.source_goal_fully_satisfied = true; }],
    ["claims a number shown", (c: any) => { c.numeric_answer_shown = true; }],
    ["claims the number answered", (c: any) => { c.goals[0].numeric_source_goal = "ANSWERED"; }],
    ["unknown function", (c: any) => { c.goals[0].function = "arccos"; }],
    ["no goals", (c: any) => { c.goals = []; }],
  ])("rejects a malformed or self-promoted record: %s", (_, mutate) => {
    const raw = base();
    raw.route_d.source_goal_completion = structuredClone(SGC);
    (mutate as (c: any) => void)(raw.route_d.source_goal_completion);
    expect(docPhanHoiHybrid(raw).ok).toBe(false);
  });

  it("re-validates a stored view: a record promoted to answered afterwards is rejected", () => {
    const raw = base();
    raw.route_d.source_goal_completion = structuredClone(SGC);
    const r = docPhanHoiHybrid(raw);
    if (!r.ok) throw new Error(r.reason);
    const view = structuredClone(hybridViewCua(r.envelope)) as any;
    view.source_goal_completion.numeric_source_goal = "ANSWERED";
    view.source_goal_completion.goals[0].numeric_source_goal = "ANSWERED";
    expect(kiemHybridView(view, raw.envelope.scene3d)).not.toBeNull();
  });

  it("accepts SIMULATION_FIRST_ILLUSTRATIVE + NOT_ANSWERED geometry goals and removes top-of-canvas banner markup from SimulationWorkspace", () => {
    const raw = base();
    raw.route_d.scene_configuration = { unique: false, kind: "SIMULATION_FIRST_ILLUSTRATIVE", realization_mode: "illustrative_construction_only",
      numeric_answer_determined: false, free_parameter: "illustrative_parameters", free_for: ["AB"], source_length_supplied: false,
      scale_origin: "INTERNAL_CONSTRUCTION_CONVENTION", invariance_certificate: null };
    raw.route_d.source_goal_completion = { schema_version: "source-goal-completion/1", source_goal_fully_satisfied: false,
      numeric_answer_shown: false, goals: [{ goal_id: "q1", source_request: "ask_distance_point_plane", function: "ask_distance_point_plane",
        simulation_objective: "GEOMETRIC_TARGET_CONSTRUCTED_AND_VERIFIED", state: "GOAL_VISUALIZATION_READY", numeric_source_goal: "NOT_ANSWERED" }] };
    const r = docPhanHoiHybrid(raw);
    if (!r.ok) throw new Error(r.reason);
    const view = hybridViewCua(r.envelope)!;
    expect(kiemHybridView(view, raw.envelope.scene3d)).toBeNull();
    expect(view.scene_configuration?.kind).toBe("SIMULATION_FIRST_ILLUSTRATIVE");
    expect(view.source_goal_completion?.numeric_answer_shown).toBe(false);

    const wsSrc = readFileSync(resolve(__dirname, "./SimulationWorkspace.tsx"), "utf8");
    const cssSrc = readFileSync(resolve(__dirname, "../styles/global.css"), "utf8");
    expect(wsSrc).not.toContain("stage-notes");
    expect(wsSrc).not.toContain("stage-illustrative-note");
    expect(wsSrc).not.toContain("stage-numeric-goal-note");
    expect(cssSrc).not.toContain(".stage-notes");
    expect(cssSrc).not.toContain(".stage-illustrative-note");
  });
});
