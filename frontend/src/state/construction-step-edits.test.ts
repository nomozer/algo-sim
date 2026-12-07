import { describe, expect, it, vi, beforeEach, afterEach } from "vitest";
import type { Scene3D } from "../simulations/domains/geometry/scene3d-model";
import {
  loadCachedStepEditState,
  saveCachedStepEditState,
  submitConstructionStepEdit,
} from "./construction-step-edits";

function makeMinimalValidScene(): Scene3D {
  return {
    free_objects: ["A", "B", "C", "S"],
    objects: [
      { id: "A", type: "point3", origin: "free", label: "Điểm A", render: "point_marker", producer: "given", depends: [], xyz: ["0", "0", "0"] },
      { id: "B", type: "point3", origin: "free", label: "Điểm B", render: "point_marker", producer: "given", depends: [], xyz: ["1", "0", "0"] },
      { id: "C", type: "point3", origin: "free", label: "Điểm C", render: "point_marker", producer: "given", depends: [], xyz: ["0", "1", "0"] },
      { id: "S", type: "point3", origin: "free", label: "Điểm S", render: "point_marker", producer: "given", depends: [], xyz: ["0", "0", "1"] },
    ],
    events: [
      { step_index: 0, action: "INIT", object: "A", objects: ["A", "B", "C", "S"], depends: [], explanation: "Dựng hình chóp.", learner_text: "Dựng hình chóp." },
    ],
    formation: {
      steps: [
        {
          step_index: 0,
          step_id: "pstep_0",
          visible_ids: ["A", "B", "C", "S"],
          readout_ids: [],
          focus_ids: ["A", "B", "C", "S"],
          created_ids: ["A", "B", "C", "S"],
          learner_text: "Dựng hình chóp.",
        },
      ],
    },
  };
}

describe("Teacher Step Editor premise-mutation isolation & verified rollback", () => {
  const sessionId = "se-spcsc-premise-isolation-test";
  const problemKey = "spcsc-test-pyramid";
  const memStore = new Map<string, string>();

  beforeEach(() => {
    memStore.clear();
    vi.stubGlobal("window", {
      localStorage: {
        getItem: (k: string) => memStore.get(k) ?? null,
        setItem: (k: string, v: string) => { memStore.set(k, String(v)); },
        removeItem: (k: string) => { memStore.delete(k); },
        clear: () => { memStore.clear(); },
      },
    });
  });

  afterEach(() => {
    vi.unstubAllGlobals();
    vi.restoreAllMocks();
    memStore.clear();
  });

  it("returns PREMISE_MUTATED_ISOLATED and preserves canonical snapshot when server classifies PREMISE_MUTATING_EXPLORATORY", async () => {
    const canonicalScene = makeMinimalValidScene();
    saveCachedStepEditState(sessionId, {
      sessionId,
      problemKey,
      versionNumber: 3,
      latestClientSeq: 2,
      committedScene: canonicalScene,
      stepOverrides: { pstep_0: "Dựng hình chóp." },
      dependencySummary: null,
      revisions: [],
      feedbackItems: [],
      updatedAt: 1000,
    });

    vi.stubGlobal(
      "fetch",
      vi.fn(async () => ({
        ok: true,
        status: 200,
        json: async () => ({
          status: "committed",
          edit_semantic_class: "PREMISE_MUTATING_EXPLORATORY",
          feedback_status: "EXPLORATORY_PREMISE_MUTATED",
          dataset_eligibility: "REJECTED_PREMISE_MUTATED",
          latest_client_seq: 3,
          scene3d: canonicalScene,
          validation_result: { change_classification: "PREMISE_MUTATING_EXPLORATORY" },
        }),
      })),
    );

    const res = await submitConstructionStepEdit({
      sessionId,
      problemKey,
      stepId: "pstep_0",
      stepIndex: 0,
      previousInstruction: "Dựng hình chóp.",
      editedInstruction: "Thay SA = 2a thành SA = 99a.",
      targetIds: ["S"],
      absorbedIds: [],
      scene3d: canonicalScene,
      expectedCommittedVersion: 3,
    });

    expect(res.status).toBe("rolled_back");
    if (res.status === "rolled_back") {
      expect(res.error_code).toBe("PREMISE_MUTATED_ISOLATED");
      expect(res.failed_stage).toBe("premise_guard");
      expect(res.draft_preserved).toBe(true);
      expect(res.learner_error).toContain("thay đổi giả thiết");
      expect(res.learner_error).toContain("cô lập thử nghiệm");
      expect(res.learner_error).toContain("không đưa vào dữ liệu huấn luyện");
    }
    // Canonical snapshot version must remain untouched at 3
    const snap = loadCachedStepEditState(sessionId);
    expect(snap?.versionNumber).toBe(3);
    expect(snap?.stepOverrides.pstep_0).toBe("Dựng hình chóp.");
  });

  it("also returns PREMISE_MUTATED_ISOLATED cleanly on non-200 HTTP refusal carrying EXPLORATORY_PREMISE_MUTATED", async () => {
    const canonicalScene = makeMinimalValidScene();
    vi.stubGlobal(
      "fetch",
      vi.fn(async () => ({
        ok: false,
        status: 422,
        json: async () => ({
          error_code: "PREMISE_MUTATED_ISOLATED",
          feedback_status: "EXPLORATORY_PREMISE_MUTATED",
          latest_client_seq: 4,
        }),
      })),
    );

    const res = await submitConstructionStepEdit({
      sessionId,
      problemKey,
      stepId: "pstep_0",
      stepIndex: 0,
      previousInstruction: "Dựng hình chóp.",
      editedInstruction: "Đổi đáy hình vuông thành tam giác.",
      targetIds: ["A"],
      absorbedIds: [],
      scene3d: canonicalScene,
    });

    expect(res.status).toBe("rolled_back");
    if (res.status === "rolled_back") {
      expect(res.error_code).toBe("PREMISE_MUTATED_ISOLATED");
      expect(res.draft_preserved).toBe(true);
    }
  });
});
