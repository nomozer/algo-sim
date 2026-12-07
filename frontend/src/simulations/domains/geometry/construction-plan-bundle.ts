/**
 * Verified multi-plan bundle adapter & invariants for `Scene3DExplorer` and `AxoWorkspaceV62`.
 * Mirrors `backend/app/simulation/construction/presentation_adapter.py`.
 */
import type { Scene3D } from "./scene3d-model";

export interface VerifiedPresentationStep {
  step_id: string;
  step_index: number;
  construction_graph_refs: string[];
  object_ids: string[];
  action_type:
    | "INIT_GIVEN"
    | "CONSTRUCT_AUXILIARY"
    | "CONSTRUCT_DERIVED"
    | "ESTABLISH_RELATION"
    | "MEASURE_GOAL";
  prerequisite_steps: string[];
  visual_emphasis: string[];
  learner_text: string;
}

export interface VerifiedPresentationStepGraph {
  schema_version: string;
  graph_id: string;
  source_proof_graph_id: string;
  steps: VerifiedPresentationStep[];
}

export interface VerifiedAlternativePlan {
  rank: number;
  label: string;
  method_label?: string;
  answer?: string;
  answers?: Record<string, string>;
  audience?: "student" | "internal";
  student_projection_version?: string;
  auxiliary_count?: number;
  step_count?: number;
  proof_graph_id: string;
  presentation_step_graph?: VerifiedPresentationStepGraph;
  scene3d: Scene3D;
}

export interface VerifiedMultiPlanBundle {
  active_plan_index: number;
  plans_count: number;
  plans: VerifiedAlternativePlan[];
  audience?: "student" | "internal";
  student_projection_version?: string;
  multiplan_validation?: {
    valid: boolean;
    unique_answer?: string | null;
    answer_parity_verified?: boolean;
    issues?: string[];
  };
}

const INTERNAL_PROOF_LEAK_TOKENS = [
  "VERIFIED",
  "UNVERIFIED",
  "node_id",
  "schema_version",
  "n_step_",
  "n_goal_",
  "op.",
];

export function hasInternalLeakToken(text: string): boolean {
  return INTERNAL_PROOF_LEAK_TOKENS.some((tok) => text.includes(tok));
}

export function isValidVerifiedPlan(plan: VerifiedAlternativePlan | null | undefined): plan is VerifiedAlternativePlan {
  if (!plan || !plan.scene3d || !Array.isArray(plan.scene3d.objects) || plan.scene3d.objects.length === 0) {
    return false;
  }
  if (!Array.isArray(plan.scene3d.events) || plan.scene3d.events.length === 0) {
    return false;
  }
  const pres = plan.presentation_step_graph;
  if (pres) {
    if (!Array.isArray(pres.steps) || pres.steps.length === 0) {
      return false;
    }
    for (const s of pres.steps) {
      if (hasInternalLeakToken(s.learner_text ?? "")) {
        return false;
      }
    }
  }
  return true;
}

export function extractValidAlternativePlans(
  input: VerifiedAlternativePlan[] | VerifiedMultiPlanBundle | null | undefined,
): VerifiedAlternativePlan[] {
  if (!input) return [];
  const bundleMeta = Array.isArray(input) ? null : input;
  const raw = Array.isArray(input) ? input : input.plans;
  if (!Array.isArray(raw)) return [];
  const valid = raw.filter(isValidVerifiedPlan);
  const isStudentBundle =
    bundleMeta?.audience === "student" ||
    bundleMeta?.student_projection_version === "student-construction-bundle/1" ||
    valid.some((p) => p.audience === "student" || p.student_projection_version === "student-construction-bundle/1");
  if (isStudentBundle) {
    if (bundleMeta?.multiplan_validation?.answer_parity_verified === false) {
      return [];
    }
    if (
      valid.some(
        (p) =>
          (typeof p.answer === "string" && p.answer.trim().length > 0) ||
          (p.answers && Object.keys(p.answers).length > 0),
      )
    ) {
      return [];
    }
    return valid;
  }
  if (valid.length < 2) return valid;
  // Require unique mathematical answer parity across switchable verified plans
  const ans0 = valid[0].answer;
  if (valid.some((p) => p.answer !== ans0)) {
    return [valid[0]];
  }
  return valid;
}

export function validatePlanSwitchInvariant(
  prevPlan: VerifiedAlternativePlan,
  nextPlan: VerifiedAlternativePlan,
): { valid: boolean; reason: string | null } {
  const isStudentSwitch =
    prevPlan.audience === "student" ||
    nextPlan.audience === "student" ||
    prevPlan.student_projection_version === "student-construction-bundle/1" ||
    nextPlan.student_projection_version === "student-construction-bundle/1";
  if (isStudentSwitch) {
    if (
      (typeof prevPlan.answer === "string" && prevPlan.answer.trim().length > 0) ||
      (typeof nextPlan.answer === "string" && nextPlan.answer.trim().length > 0)
    ) {
      return { valid: false, reason: "Student plan cannot disclose answer." };
    }
  } else if (prevPlan.answer !== nextPlan.answer) {
    return { valid: false, reason: "Alternative plan answer mismatch." };
  }
  const isGivenCore = (o: Scene3D["objects"][number]) =>
    (String(o.origin) === "given" || o.origin === "free" || Boolean(o.display_group?.includes("given"))) &&
    (o.type === "point3" || o.type === "solid");
  const prevGiven = new Set(prevPlan.scene3d.objects.filter(isGivenCore).map((o) => o.id));
  const nextGiven = new Set(nextPlan.scene3d.objects.filter(isGivenCore).map((o) => o.id));
  for (const gid of prevGiven) {
    if (!nextGiven.has(gid)) {
      return { valid: false, reason: `Missing given object '${gid}' after plan switch.` };
    }
  }
  return { valid: true, reason: null };
}
