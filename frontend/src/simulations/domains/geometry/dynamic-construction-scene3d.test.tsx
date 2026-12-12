import { describe, expect, it } from "vitest";
import { renderToString } from "react-dom/server";
import { readFileSync } from "node:fs";
import { join } from "node:path";
import type { Scene3D } from "./scene3d-model";
import { geometryStepList, hopLeScene3D, objectsAt } from "./scene3d-model";
import { veKhongGian } from "./scene3d-chart";
import { entitiesPresentAt, withSubEntities } from "./scene3d-subentities";
import { Scene3DExplorer } from "./Scene3DExplorer";
import { ConstructionPlanSwitcher } from "../../../components/ConstructionPlanSwitcher";
import {
  extractValidAlternativePlans,
  hasInternalLeakToken,
  validatePlanSwitchInvariant,
  type VerifiedAlternativePlan,
  type VerifiedMultiPlanBundle,
} from "./construction-plan-bundle";
import fixtures from "./__fixtures__/multiplan-scene3d-fixtures.json";

const RAW_FIXTURES = fixtures as unknown as {
  dist_point_plane: VerifiedMultiPlanBundle;
  skew_lines: VerifiedMultiPlanBundle;
};

describe("AXO SESSION 2 — Dynamic Construction Planner Multi-Plan Scene3D Integration", () => {
  it("loads backend-verified multi-plan fixtures with cumulative visibility and zero leak tokens", () => {
    const bundles = [RAW_FIXTURES.dist_point_plane, RAW_FIXTURES.skew_lines];
    expect(RAW_FIXTURES.dist_point_plane.plans.length).toBeGreaterThanOrEqual(2);
    expect(RAW_FIXTURES.skew_lines.plans.length).toBeGreaterThanOrEqual(2);

    for (const bundle of bundles) {
      const validPlans = extractValidAlternativePlans(bundle);
      expect(validPlans.length).toBe(bundle.plans.length);

      for (let i = 0; i < validPlans.length; i++) {
        const plan = validPlans[i];
        expect(hopLeScene3D(plan.scene3d)).toBe(true);
        const spaced = veKhongGian(plan.scene3d);
        const day = withSubEntities(spaced);
        const steps = geometryStepList(day);
        expect(steps.length).toBeGreaterThan(0);

        let prevCount = 0;
        for (const s of steps) {
          const present = entitiesPresentAt(day, s.anchor, objectsAt);
          expect(present.size).toBeGreaterThanOrEqual(prevCount);
          prevCount = present.size;
        }

        const presSteps = plan.presentation_step_graph?.steps ?? [];
        for (const ps of presSteps) {
          expect(hasInternalLeakToken(ps.learner_text)).toBe(false);
        }

        if (i > 0) {
          const inv = validatePlanSwitchInvariant(validPlans[0], plan);
          expect(inv.valid).toBe(true);
          expect(inv.reason).toBeNull();
        }
      }
    }
  });

  it("renders ConstructionPlanSwitcher inside Scene3DExplorer ONLY when >= 2 verified plans exist", () => {
    const bundle = RAW_FIXTURES.dist_point_plane;
    const htmlMulti = renderToString(
      <Scene3DExplorer scene={bundle.plans[0].scene3d as Scene3D} alternativePlans={bundle.plans} />,
    );
    expect(htmlMulti).toContain('data-testid="construction-plan-switcher"');
    expect(htmlMulti).toContain('data-testid="plan-option-0"');
    expect(htmlMulti).toContain('data-testid="plan-option-1"');
    expect(htmlMulti).toContain("Cách 1");
    expect(htmlMulti).toContain("Cách 2");
    expect(hasInternalLeakToken(htmlMulti)).toBe(false);

    const htmlSingle = renderToString(
      <Scene3DExplorer scene={bundle.plans[0].scene3d as Scene3D} alternativePlans={[bundle.plans[0]]} />,
    );
    expect(htmlSingle).not.toContain('data-testid="construction-plan-switcher"');

    const htmlSwitcherSingle = renderToString(
      <ConstructionPlanSwitcher plans={[bundle.plans[0]]} activePlanIndex={0} onSelectPlan={() => {}} />,
    );
    expect(htmlSwitcherSingle).toBe("");
  });

  it("filters corrupted or answer-mismatched alternative plans fail-closed", () => {
    const bundle = RAW_FIXTURES.skew_lines;
    const tampered: VerifiedAlternativePlan[] = [
      bundle.plans[0],
      { ...bundle.plans[1], answer: "9999a" },
      { ...bundle.plans[2], scene3d: { ...bundle.plans[2].scene3d, objects: [] } },
    ];
    const filtered = extractValidAlternativePlans(tampered);
    expect(filtered.length).toBe(1);
    expect(filtered[0].rank).toBe(bundle.plans[0].rank);
  });

  it("allows student-projected multi-plan switching without answers and rejects tampered student bundles", () => {
    const bundle = RAW_FIXTURES.skew_lines;
    const stripAns = (p: any) => {
      const { answer: _a, answers: _as, ...rest } = p;
      return { ...rest, audience: "student" as const, student_projection_version: "student-construction-bundle/1" };
    };
    const studentBundle: VerifiedMultiPlanBundle = {
      ...bundle,
      audience: "student",
      student_projection_version: "student-construction-bundle/1",
      plans: bundle.plans.map(stripAns),
      multiplan_validation: { valid: true, answer_parity_verified: true },
    };
    const valid = extractValidAlternativePlans(studentBundle);
    expect(valid.length).toBe(bundle.plans.length);
    expect(validatePlanSwitchInvariant(valid[0], valid[1])).toEqual({ valid: true, reason: null });

    const tamperedAnswer = {
      ...studentBundle,
      plans: [{ ...valid[0], answer: "4a" }, ...valid.slice(1)],
    };
    expect(extractValidAlternativePlans(tamperedAnswer)).toEqual([]);

    const badParity: VerifiedMultiPlanBundle = {
      ...studentBundle,
      multiplan_validation: { valid: false, answer_parity_verified: false },
    };
    expect(extractValidAlternativePlans(badParity)).toEqual([]);
  });

  it("preserves single InteractionState authority in Scene3DExplorer and mounts switcher in SimulationWorkspace", () => {
    const explorerSrc = readFileSync(join(__dirname, "Scene3DExplorer.tsx"), "utf-8");
    const cleanExplorer = explorerSrc
      .replace(/\/\*[\s\S]*?\*\//g, "")
      .replace(/^\s*\/\/.*$/gm, "");
    expect((cleanExplorer.match(/useState<InteractionState>/g) ?? []).length).toBe(1);
    expect((cleanExplorer.match(/selected_id:/g) ?? []).length).toBe(0);

    const workspaceSrc = readFileSync(join(__dirname, "../../../components/SimulationWorkspace.tsx"), "utf-8");
    expect(workspaceSrc).toContain("ConstructionPlanSwitcher");
    expect(workspaceSrc).toContain("extractValidAlternativePlans");

    const switcherSrc = readFileSync(join(__dirname, "../../../components/ConstructionPlanSwitcher.tsx"), "utf-8");
    expect(switcherSrc).toContain("ArrowRight");
    expect(switcherSrc).toContain("ArrowLeft");
    expect(switcherSrc).toContain("Home");
    expect(switcherSrc).toContain("End");
    expect(switcherSrc).toContain('role="tablist"');
    expect(switcherSrc).toContain('role="tab"');
    expect(switcherSrc).toContain("aria-selected={active}");
  });
});
